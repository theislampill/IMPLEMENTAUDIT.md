"""Bounded stdio transport over a process already held by the source owner."""
import copy
import hashlib
import json
import math
import queue
import subprocess
import threading
import time


MAX_FRAME = 256 * 1024
MAX_WIRE_PREFIX = 2 * 1024 * 1024


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate native field")
        result[key] = value
    return result


def _invalid_constant(_value):
    raise ValueError("nonfinite native value")


class OwnedStdioLoop:
    """The sole sender and reader. The existing ledger owns protocol admission."""

    def __init__(self, process, source_owner, *, emit, mode, selected_thread_id=None, native_module=None):
        if (type(process) is not subprocess.Popen or process.poll() is not None
                or process.stdin is None or process.stdout is None
                or process.stdin.closed or process.stdout.closed or process.text_mode
                or mode != "strict" or native_module is not None or not callable(emit)):
            raise ValueError("strict live owner pipes required")
        self.process, self.source_owner, self.emit = process, source_owner, emit
        self._input, self._output = process.stdin, process.stdout
        self.messages = queue.Queue(maxsize=1)
        self.ledger = source_owner.OwnedStdioQuiescenceV1(
            self.messages, selected_thread_id=selected_thread_id, native_process=process)
        self._state_lock = threading.RLock()
        self._condition = threading.Condition(self._state_lock)
        self._arm_lock = threading.RLock()
        self._send_lock = threading.Lock()
        self._outgoing = queue.Queue(maxsize=1)
        self._failure = None
        self._closing = False
        self._inbound = False
        self._raw_epoch = 0
        self._wire = hashlib.sha256()
        self._wire_bytes = 0
        self._ordinal = 0
        self._request_id = 0
        self._request = None
        self._reply = None
        self._written = False
        self._actual_initialize = None
        self._actual_initialized = None
        self._actual_start = None
        self._actual_resume = None
        self._window_override = False
        self._actual_read = None
        self._live_producer = None
        self._retired_intervals = []
        self._transfer_stage = "CAPTURE"
        self.native_state = None
        self._usage_binding = None
        self._next_rotation = None
        self._rotation_observation_fence = None
        self._reader = threading.Thread(target=self._receive, daemon=True)
        self._writer = threading.Thread(target=self._send, daemon=True)
        self._reader.start()
        self._writer.start()

    @staticmethod
    def _budget(deadline):
        if type(deadline) not in (int, float) or not math.isfinite(deadline):
            raise ValueError("fixed monotonic deadline required")
        remaining = deadline - time.monotonic()
        if not 0 < remaining <= 30:
            raise TimeoutError("owned stdio deadline unavailable")
        return remaining

    def _check(self):
        if (self._failure is not None or self._closing or self.process.poll() is not None
                or self.process.stdin is not self._input or self.process.stdout is not self._output
                or self._input.closed or self._output.closed):
            raise ValueError("owned stdio process, pipes or interval unavailable")

    def _record_failure(self, error):
        with self._condition:
            if self._failure is None:
                self._failure = error
                if self.native_state is not None:
                    self.native_state.invalidate("owned stdio failed")
                try:
                    self.ledger.disconnect()
                except self.source_owner.QuiescenceRefusal:
                    pass
                finally:
                    try:
                        if self._live_producer is not None:
                            self._live_producer.cancel_now()
                    finally:
                        self._condition.notify_all()

    def _receive(self):
        try:
            while first := self._output.read(1):
                with self._condition:
                    self._check()
                    self._inbound = True
                    self._raw_epoch += 1
                    with self.ledger._lock:
                        self.ledger._fence = None
                        self.ledger._poison_all()
                    if self._rotation_observation_fence is not None:
                        self.native_state.invalidate("ingress after rotation read fence")
                raw = first + (self._output.readline(MAX_FRAME) if first != b"\n" else b"")
                received_wall = time.time_ns() // 1_000_000
                received_monotonic = time.monotonic_ns()
                if len(raw) > MAX_FRAME or not raw.endswith(b"\n"):
                    raise ValueError("native response frame exceeds its bound or is incomplete")
                message = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields,
                                     parse_constant=_invalid_constant)
                with self._condition:
                    self._check()
                    self._wire_bytes += len(raw)
                    if self._wire_bytes > MAX_WIRE_PREFIX:
                        raise ValueError("native response prefix exceeds its bound")
                    self._wire.update(raw)
                    self._ordinal += 1
                    self._admit_record(message, received_wall, received_monotonic)
                    if "id" in message:
                        self._receive_reply(message, raw)
                    self._inbound = False
                    self._condition.notify_all()
            raise EOFError("owned native stdout closed")
        except Exception as error:
            self._record_failure(error)

    def _admit_record(self, message, received_wall, received_monotonic):
        state = self.native_state
        method = message.get("method") if type(message) is dict else None
        if state is None or method not in {
                "rawResponse/completed", "thread/tokenUsage/updated", "turn/completed"}:
            self.ledger.after_record(message)
            if method == "turn/started" and self._next_rotation is not None:
                params = message["params"]
                self._bind_nominated_turn(params["threadId"], params["turn"]["id"])
            return
        ledger_record = message
        params = message.get("params")
        if (method == "rawResponse/completed" and type(params) is dict
                and "usageMetadata" in params and params["usageMetadata"] is None):
            ledger_record = dict(message, params=dict(params))
            del ledger_record["params"]["usageMetadata"]
        self.ledger.after_record(ledger_record)
        state.observe(message, received_at_unix_ms=received_wall,
                      received_monotonic_ns=received_monotonic)

    def _receive_reply(self, message, raw):
        if self._request is None or self._reply is not None or message["id"] != self._request["id"]:
            raise ValueError("native reply has no exact owned request")
        method, result = self._request["method"], message["result"]
        if method == "initialize":
            self._actual_initialize = {"sent": self._request, "reply": message}
        elif method == "thread/start":
            self._actual_start = (copy.deepcopy(self._request["params"]), copy.deepcopy(result), hashlib.sha256(raw).hexdigest())
        elif method == "thread/resume":
            self._actual_resume = copy.deepcopy(result)
            self._window_resume_sha256 = hashlib.sha256(raw).hexdigest()
            if self._transfer_stage == "SELECTED_NEEDS_RESUME":
                self._transfer_stage = "SELECTED_RESUMED"
            elif self._transfer_stage == "FRESH_NEEDS_RESUME":
                self._transfer_stage = "FRESH_RESUMED"
        elif method == "thread/read":
            self._actual_read = (result, hashlib.sha256(raw).hexdigest(), self._ordinal, self._raw_epoch)
        elif method == "turn/start" and self._next_rotation is not None:
            self._bind_nominated_turn(self._request["params"]["threadId"], result["turn"]["id"])
            self._next_rotation = None
        self._reply = result

    def _bind_nominated_turn(self, thread, turn):
        params, nomination, state_type = self._next_rotation
        if (self._request is None or self._request["method"] != "turn/start"
                or self._request["params"] != params or thread != nomination["thread_id"]
                or (self._usage_binding is not None and self._usage_binding != (thread, turn))):
            raise ValueError("actual turn differs from the nominated observation request")
        if self.native_state is None:
            self.native_state = state_type(dict(nomination, turn_id=turn))
            self._usage_binding = (thread, turn)

    def _send(self):
        try:
            while (raw := self._outgoing.get()) is not None:
                with self._condition:
                    self._check()
                if self._input.write(raw) != len(raw):
                    raise OSError("native frame write was incomplete")
                self._input.flush()
                with self._condition:
                    self._written = True
                    self._condition.notify_all()
        except Exception as error:
            self._record_failure(error)

    def _exchange(self, method, params, deadline, reply):
        if not self._send_lock.acquire(timeout=self._budget(deadline)):
            raise TimeoutError("owned stdio sender is already occupied")
        try:
            with self._condition:
                self._check()
                self._budget(deadline)
                request = {"method": method}
                if reply:
                    self._request_id += 1
                    request.update(id=self._request_id, params=copy.deepcopy(params))
                elif method != "initialized" or params:
                    raise ValueError("only the initialization notification is supported")
                raw = (json.dumps(request, separators=(",", ":"), allow_nan=False) + "\n").encode()
                if len(raw) > MAX_FRAME:
                    raise ValueError("native request exceeds its bound")
                if self._next_rotation is not None and (method != "turn/start" or not reply
                                                        or request["params"] != self._next_rotation[0]):
                    raise ValueError("outgoing request differs from the nominated observation")
                if self.native_state is not None:
                    if method != "thread/read" or self._rotation_observation_fence is not None:
                        self.native_state.invalidate("outgoing request advanced rotation observation")
                self.ledger.before_send(request)
                if method == "turn/start" and self._actual_start is not None:
                    turn = request["params"]
                    if (set(turn) - {"model", "threadId", "input"}
                            or "model" in turn and turn["model"] != self._actual_start[1].get("model")):
                        self._window_override = True
                self._request, self._reply, self._written = request, None, False
                self._outgoing.put_nowait(raw)
                while not self._written or reply and self._reply is None:
                    self._condition.wait(self._budget(deadline))
                    self._check()
                self._budget(deadline)
                if not reply:
                    self._actual_initialized = request
                result = copy.deepcopy(self._reply)
                self._request, self._reply = None, None
                return result
        except Exception as error:
            self._record_failure(error)
            raise
        finally:
            self._send_lock.release()

    def call(self, method, params, deadline):
        return self._exchange(method, params, deadline, reply=True)

    def notify(self, method, params, deadline):
        self._exchange(method, params, deadline, reply=False)

    def wait_terminal(self, turn_id, deadline):
        if not isinstance(turn_id, str) or not turn_id:
            raise ValueError("an actual turn identity is required")
        with self._condition:
            self._check()
            try:
                while self.ledger._last_completed != turn_id:
                    self._condition.wait(self._budget(deadline))
                    self._check()
                self._budget(deadline)
            except Exception as error:
                self._record_failure(error)
                raise

    def arm_rotation_observation_v1(self, state):
        """Observe one already-started turn through this loop's sole reader."""
        with self._state_lock, self.ledger._lock:
            self._check()
            binding = state._binding
            if (self._usage_binding is not None or self._next_rotation is not None
                    or self._inbound or self._request is not None
                    or self.ledger._lifecycle or self._actual_start is None
                    or self._actual_start[0].get("experimentalRawEvents") is not True
                    or binding["thread_id"] != self.ledger._thread
                    or binding["turn_id"] not in self.ledger._turns
                    or state._revision != 0):
                raise ValueError("owned rotation observation requires a fresh state and the exact active turn")
            self.native_state = state
            self._usage_binding = (binding["thread_id"], binding["turn_id"])

    @staticmethod
    def window_config_digest_v2(config, canonical):
        """R2 default collaboration profile. Used for acquisition and resume."""
        common = {"activePermissionProfile", "approvalPolicy", "approvalsReviewer", "cwd",
                  "disabledPluginIds", "instructionSources", "model", "modelProvider",
                  "multiAgentMode", "reasoningEffort", "runtimeWorkspaceRoots", "sandbox", "serviceTier"}
        if type(config) is not dict or set(config) - common:
            raise ValueError("unknown effective window configuration")
        return hashlib.sha256(canonical({"schema": "codex.window.default.v2", "common": config})).hexdigest()

    def verify_selected_window_v2(self, params, binding, path, canonical):
        """Match the held selection to both original and resumed physical replies."""
        with self._state_lock, self.ledger._lock:
            thread = self.ledger._thread
            if (self._transfer_stage not in {"SELECTED_RESUMED", "FRESH_RESUMED", "OPEN_VERIFIED"}
                    or self._window_override or self._actual_start is None
                    or self._actual_start[0].get("experimentalRawEvents") is not True
                    or thread != binding["thread_id"] or type(params) is not dict
                    or set(params) != {"model", "threadId", "input"}
                    or params["threadId"] != thread or params["model"] != binding["host"]["model"]):
                raise ValueError("window requires unchanged selected transport and model")
            for reply in (self._actual_start[1], self._actual_resume):
                if (type(reply) is not dict or type(reply.get("thread")) is not dict
                        or reply["thread"].get("id") != thread or reply["thread"].get("path") != path
                        or reply.get("model") != params["model"]
                        or not {"modelProvider", "cwd", "sandbox", "approvalPolicy", "approvalsReviewer"} <= reply.keys()):
                    raise ValueError("window thread or model changed")
                config = {k:v for k,v in reply.items() if k != "thread"}
                if reply is self._actual_resume:
                    collaboration = config.pop("collaborationMode", None)
                    approved = {"mode": "default", "settings": {"model": params["model"],
                                "reasoning_effort": config.get("reasoningEffort"), "developer_instructions": None}}
                    if (canonical(collaboration) != canonical(approved)
                            or config.pop("initialTurnsPage", None) is not None):
                        raise ValueError("unapproved resume collaboration or page")
                    for key in ("turnsBackwardsCursor", "itemsBackwardsCursor"):
                        cursor = config.pop(key, None)
                        if cursor is not None and (type(cursor) is not str or not cursor):
                            raise ValueError("unexpected resume cursor")
                if self.window_config_digest_v2(config, canonical) != binding["host"]["effective_config_sha256"]:
                    raise ValueError("window effective configuration changed")

    def arm_next_rotation_observation_v1(self, params, nomination, state_type):
        """Retain the exact next request without sending it or selecting a turn ID."""
        with self._state_lock, self.ledger._lock:
            self._assert_interval_transferable()
            if (self._usage_binding is not None or self.ledger._lifecycle or self._actual_start is None
                    or self._actual_start[0].get("experimentalRawEvents") is not True
                    or type(params) is not dict or type(nomination) is not dict
                    or "turn_id" in nomination or nomination.get("thread_id") != self.ledger._thread
                    or params.get("threadId") != self.ledger._thread):
                raise ValueError("owned next-turn observation requires an exact nominated request")
            self._next_rotation = (copy.deepcopy(params), copy.deepcopy(nomination), state_type)

    def rotation_observation_fence_v1(self, state):
        with self._state_lock, self.ledger._lock:
            self._assert_interval_transferable(allow_rotation_observation=True)
            if (self.native_state is not state or self._rotation_observation_fence is not None
                    or self._actual_read is None or self._actual_read[3] != self._raw_epoch):
                raise self.source_owner.QuiescenceRefusal("no new owned rotation read fence")
            binding = state._binding
            state._verify(binding["subject"], binding["source_bytes"], binding["source_tokens"])
            fence = self.ledger.acquire()
            if self._usage_binding != (fence.thread_id, fence.turn_id):
                raise self.source_owner.QuiescenceRefusal("rotation read fence and observed turn differ")
            self._rotation_observation_fence = fence
            return fence

    def bind_rotation_reservation_v1(self, state, fence, reservation):
        with self._state_lock, self.ledger._lock:
            self._assert_interval_transferable(allow_rotation_observation=True)
            if self.native_state is not state or self._rotation_observation_fence is not fence:
                raise self.source_owner.QuiescenceRefusal("rotation reservation has a foreign read fence")
            fence.verify()
            self.ledger.acquire(reservation)

    def release_rotation_reservation_v1(self, reservation):
        with self._state_lock, self.ledger._lock:
            if reservation in self.ledger._reservations:
                self.ledger._reservations.remove(reservation)

    def _assert_interval_transferable(self, *, allow_rotation_observation=False):
        self._check()
        if (self._inbound or self._request is not None or self.ledger._pending
                or self.ledger._turns or self.ledger._items or not self.messages.empty()
                or self._next_rotation is not None
                or self.native_state is not None and not allow_rotation_observation):
            raise ValueError("owned interval has outstanding transport work")

    def live_acquisition_facts_v1(self):
        with self._state_lock:
            self._assert_interval_transferable()
            if self._actual_start is None or self._actual_read is None:
                raise ValueError("actual thread start and closing read required")
            params, started, start_hash = self._actual_start
            read, read_hash, ordinal, epoch = self._actual_read
            thread = started["thread"]
            source = thread.get("path")
            if (not isinstance(source, str) or not source or epoch != self._raw_epoch
                    or read["thread"].get("path") != source or read["thread"]["id"] != thread["id"]):
                raise ValueError("closing native source changed or is unavailable")
            return {"thread_id": thread["id"], "source_path": source, "thread_start": copy.deepcopy(params),
                    "effective_config": {key: copy.deepcopy(value) for key, value in started.items()
                                         if key != "thread"},
                    "thread_start_response_sha256": start_hash, "thread_read_response_sha256": read_hash,
                    "read_frame_ordinal": ordinal, "wire_prefix_sha256": self._wire.hexdigest(),
                    "wire_prefix_bytes": self._wire_bytes}

    def close(self, deadline):
        cancellation_error = None
        with self._condition:
            try:
                self._record_failure(ValueError("owned stdio interval closed"))
            except Exception as error:
                cancellation_error = error
            finally:
                self._closing = True
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(min(2, self._budget(deadline) / 2))
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(self._budget(deadline))
        try:
            self._outgoing.put_nowait(None)
        except queue.Full:
            pass
        for thread in (self._reader, self._writer):
            thread.join(self._budget(deadline))
            if thread.is_alive():
                raise TimeoutError("owned stdio worker did not stop")
        self._input.close()
        self._output.close()
        if cancellation_error is not None:
            raise cancellation_error
