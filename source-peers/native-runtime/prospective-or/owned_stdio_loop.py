"""Bounded stdio transport over a process already held by the source owner."""
import copy
import contextlib
import hashlib
import json
import math
import os
import queue
import subprocess
import threading
import time


MAX_FRAME = 256 * 1024
MAX_WIRE_PREFIX = 2 * 1024 * 1024


def _pipe_state(descriptor):
    """("EOF", 0) when no write end remains, else ("DATA"|"EMPTY", bytes readable now); never blocks."""
    if os.name == "nt":
        import ctypes
        import msvcrt
        from ctypes import wintypes
        peek = ctypes.WinDLL("kernel32", use_last_error=True).PeekNamedPipe
        peek.argtypes = (wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
                         ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p)
        peek.restype = wintypes.BOOL
        available = wintypes.DWORD()
        if not peek(msvcrt.get_osfhandle(descriptor), None, 0, None, ctypes.byref(available), None):
            error = ctypes.get_last_error()
            if error == 109:  # ERROR_BROKEN_PIPE: every write end is closed.
                return "EOF", 0
            raise OSError(error, "PeekNamedPipe failed")
        return ("DATA" if available.value else "EMPTY"), available.value
    import select
    readable, _, _ = select.select([descriptor], [], [], 0)
    return ("DATA", 65536) if readable else ("EMPTY", 0)  # POSIX: EOF is a zero-byte read of a readable end.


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

    EOF_DRAIN_MAX_BYTES = 1024 * 1024  # Bytes drained after close while waiting for EOF.

    def __init__(self, process, source_owner, *, emit, mode, selected_thread_id=None, native_module=None,
                 observation_profile=None, start_workers=True):
        if (type(process) is not subprocess.Popen or process.poll() is not None
                or process.stdin is None or process.stdout is None
                or process.stdin.closed or process.stdout.closed or process.text_mode
                or mode != "strict" or native_module is not None or not callable(emit)):
            raise ValueError("strict live owner pipes required")
        self.process, self.source_owner, self.emit = process, source_owner, emit
        self._input, self._output = process.stdin, process.stdout
        self.messages = queue.Queue(maxsize=1)
        self.ledger = source_owner.OwnedStdioQuiescenceV1(
            self.messages, selected_thread_id=selected_thread_id, native_process=process,
            **({} if observation_profile is None else {"observation_profile": observation_profile}))
        self._state_lock = threading.RLock()
        self._condition = threading.Condition(self._state_lock)
        self._arm_lock = threading.RLock()
        self._send_lock = threading.Lock()
        self._outgoing = queue.Queue(maxsize=1)
        self._failure = None
        self._closing = False
        self._eof = None  # Who observed EOF on the read end ("reader" or "shutdown"); never a worker failure.
        self._bytes_after_close = 0
        self._eof_probe_error = None
        self._abandoned = False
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
        self._dg18_maintenance = None
        self._retired_intervals = []
        self._transfer_stage = "CAPTURE"
        self.native_state = None
        self._usage_binding = None
        self._next_rotation = None
        self._rotation_observation_fence = None
        self._eof_at = None              # Monotonic instant EOF was observed; admitted only by its cutoff.
        self._finalize_deadline = None
        self._stop_requested = False     # Sticky; set by request_stop_v1 (close() and every finalizer).
        self._pending_streams = []       # Streams a still-live worker releases on its own exit path.
        self._worker_done = set()        # Workers past their exit-path release (set under the state lock).
        self._release_errors = []        # A failed stream close; that stream stays owned (and pending).
        # One closer per stream: OPEN -> CLAIMED (under the state lock) -> CLOSED, or FAILED (retryable). A
        # claimed or failed release stays in _pending_streams (outstanding) until the close is verified.
        self._stream_release = {"stdin": "OPEN", "stdout": "OPEN"}
        self._close_cutoff = None        # close()'s own deadline: the readback cutoff until a finalizer sets one.
        self._eof_rejected = False       # Sticky: close() saw this EOF at or after its cutoff and rejected it.
        self._workers = {"reader": "NOT_STARTED", "writer": "NOT_STARTED"}
        self._reader = threading.Thread(target=self._receive, daemon=True)
        self._writer = threading.Thread(target=self._send, daemon=True)
        if start_workers:
            self.start_workers_v1()

    def start_workers_v1(self):
        """Start the reader, then the writer. A custody owner binds this loop BEFORE calling it, so a failure or
        interrupt between the two starts leaves an owner that knows exactly which worker may touch which stream."""
        for name, thread in (("reader", self._reader), ("writer", self._writer)):
            with self._state_lock:
                if self._stop_requested:
                    raise ValueError("owned stdio stop requested before worker start")
                self._workers[name] = "STARTING"
            try:
                thread.start()
            except Exception:
                self._workers[name] = "START_FAILED"      # Thread.start() raised before the thread ran.
                raise
            except BaseException:
                self._workers[name] = "STARTED" if thread.ident is not None else "START_UNCONFIRMED"
                raise
            self._workers[name] = "STARTED"

    def _may_touch(self, name):
        """True while the named worker may still use its stream (an unconfirmed start counts as live)."""
        state, thread = self._workers[name], self._reader if name == "reader" else self._writer
        if name in self._worker_done:  # Past its exit-path release: alive or not, it never touches again.
            return False
        if state in ("NOT_STARTED", "START_FAILED"):
            return False
        if state == "START_UNCONFIRMED" and thread.ident is None:
            return True
        return thread.is_alive()

    def _join(self, name, timeout):
        if self._workers[name] in ("STARTED", "STARTING", "START_UNCONFIRMED"):
            try:
                (self._reader if name == "reader" else self._writer).join(max(0.0, timeout))
            except RuntimeError:  # Never started after all.
                pass

    def request_stop_v1(self):
        """Sticky, idempotent stop that needs no close(): refuse further work and wake a parked writer.

        Returns (never raises) a failure recorded while cancelling; close() re-raises it as before."""
        cancellation_error = None
        try:
            with self._condition:
                self._stop_requested = True
                try:
                    self._record_failure(ValueError("owned stdio interval closed"))
                except Exception as error:
                    cancellation_error = error
                finally:
                    self._closing = True
        finally:
            # The wake happens even if the cancellation callback raised an interrupt (which then propagates).
            try:
                self._outgoing.put_nowait(None)  # A full queue holds a frame the writer will take and refuse.
            except queue.Full:
                pass
        return cancellation_error

    def _release_on_exit_v1(self, name):
        """A worker's last step: from here it never touches its stream again. Under the state lock it marks
        itself done (so a finalizer that runs later releases the stream itself) and, if a finalizer already
        handed it the stream, releases it; pending is cleared only after the close succeeded."""
        stream = "stdout" if name == "reader" else "stdin"
        with self._state_lock:
            self._worker_done.add(name)
            if stream not in self._pending_streams:
                return
            claimed = self._claim_release_v1(stream)
        if claimed:
            self._close_stream_v1(stream)

    def _stream_v1(self, stream):
        return self._output if stream == "stdout" else self._input

    def _claim_release_v1(self, stream):
        """Caller holds the state lock. Reserve the single closer of `stream`: True only for the caller that
        must now close it (outside the lock). A release claimed by another closer, or already closed, is not
        claimed again; while claimed it stays outstanding (pending)."""
        state = self._stream_release[stream]
        if state == "CLAIMED":
            if stream not in self._pending_streams:
                self._pending_streams.append(stream)
            return False
        if self._stream_v1(stream).closed:
            self._stream_release[stream] = "CLOSED"
            if stream in self._pending_streams:
                self._pending_streams.remove(stream)
            return False
        self._stream_release[stream] = "CLAIMED"
        if stream not in self._pending_streams:
            self._pending_streams.append(stream)  # Outstanding until the close is verified.
        return True

    def _close_stream_v1(self, stream, *, reraise=False):
        """Close a stream this caller claimed. Only a verified close clears pending and (read end without EOF)
        marks it abandoned; a failed close stays outstanding (FAILED, retryable by its owner)."""
        handle = self._stream_v1(stream)
        try:
            handle.close()
        except BaseException as error:
            with self._state_lock:
                self._stream_release[stream] = "FAILED"
                self._release_errors.append(stream + ":" + repr(error)[:200])
            if reraise or not isinstance(error, (OSError, ValueError)):
                raise
            return False
        with self._state_lock:
            if not handle.closed:  # close() returned but the stream is still open: not released.
                self._stream_release[stream] = "FAILED"
                self._release_errors.append(stream + ":CLOSE_RETURNED_OPEN")
                return False
            self._stream_release[stream] = "CLOSED"
            if stream in self._pending_streams:
                self._pending_streams.remove(stream)
            if stream == "stdout" and self._eof is None:
                self._abandoned = True
        return True

    def _release_stream_v1(self, stream, *, reraise=False):
        with self._state_lock:
            claimed = self._claim_release_v1(stream)
        return self._close_stream_v1(stream, reraise=reraise) if claimed else None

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
                    if self._dg18_maintenance is not None:
                        self._dg18_maintenance.raw_ingress_v1()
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
                    if self._dg18_maintenance is not None:
                        self._dg18_maintenance.record_v1(message)
                    if "id" in message:
                        self._receive_reply(message, raw)
                    self._inbound = False
                    self._condition.notify_all()
            self._eof_at = time.monotonic()
            self._eof = "reader"
            raise EOFError("owned native stdout closed")
        except Exception as error:
            self._record_failure(error)
        finally:
            self._release_on_exit_v1("reader")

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
        health_record = (message if getattr(self.ledger, "_observation_profile", None) is None
                         else self.ledger.native_observation_record_v1(message))
        state.observe(health_record, received_at_unix_ms=received_wall,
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
            elif self._transfer_stage == "POST_D_NEEDS_RESUME":
                self._transfer_stage = "POST_D_RESUMED"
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
                    if self._dg18_maintenance is not None:
                        self._dg18_maintenance.begin_write_v1(raw)
                if self._input.write(raw) != len(raw):
                    raise OSError("native frame write was incomplete")
                self._input.flush()
                with self._condition:
                    self._written = True
                    self._condition.notify_all()
        except Exception as error:
            self._record_failure(error)
        finally:
            self._release_on_exit_v1("writer")

    def _exchange(self, method, params, deadline, reply):
        if not self._send_lock.acquire(timeout=self._budget(deadline)):
            raise TimeoutError("owned stdio sender is already occupied")
        try:
            with contextlib.ExitStack() as request_scope:
                # CAP reads and durable spend run outside the raw-ingress lock.
                # The actual selected producer installs the gate automatically;
                # direct call()/notify() cannot skip it by omitting a driver flag.
                self._budget(deadline)
                selector = getattr(self._live_producer, "dg18_maintenance_gate_v1", None)
                gate = selector(deadline=deadline) if callable(selector) else None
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
                    if gate is not None:
                        gate.prepare_request_v1(request, raw)
                if gate is not None:
                    held_request = request_scope.enter_context(gate.hold_request_v1(deadline))
                    deadline = min(deadline, held_request.deadline)
                elif callable(selector):
                    # A hold that appeared during request preparation is a refusal,
                    # never a late, implicitly entitled health admission.
                    if selector(deadline=deadline) is not None:
                        raise ValueError("DG18_MAINTENANCE_HOLD_APPEARED_BEFORE_QUEUE")
                with self._condition:
                    self._check()
                    self._budget(deadline)
                    if gate is not None:
                        gate.queue_v1(request, raw)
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
            if (self._transfer_stage not in {"SELECTED_RESUMED", "FRESH_RESUMED", "OPEN_VERIFIED", "POST_D_RESUMED"}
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
        with self._state_lock:  # Kept: an EOF this close() rejects stays rejected for every later readback.
            self._close_cutoff = deadline if self._close_cutoff is None else min(self._close_cutoff, deadline)
        cancellation_error = self.request_stop_v1()
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(min(2, self._budget(deadline) / 2))
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(self._budget(deadline))
        for name in ("reader", "writer"):  # Only a started worker is joined.
            self._join(name, self._budget(deadline))
            if self._may_touch(name):
                raise TimeoutError("owned stdio worker did not stop")
        self._release_stream_v1("stdin", reraise=True)
        # A stopped reader is not EOF (late data also stops it); the read end is released only on EOF.
        if self._await_eof_v1(deadline, wait=False):
            self._release_stream_v1("stdout", reraise=True)
        evidence = self.eof_evidence_v1(deadline)
        if evidence["eof_observed"] and not evidence["eof_by_cutoff"]:
            with self._state_lock:
                self._eof_rejected = True  # The same EOF is never admitted by a later readback.
        if cancellation_error is not None:
            raise cancellation_error
        # Reports whether this owner still holds an open read end; EOF counts only strictly before `deadline`.
        return self.eof_evidence_v1(deadline)

    def _await_eof_v1(self, deadline, *, wait=True):
        """EOF observed on the read end, only after both workers stopped, only before `deadline`."""
        if self._eof is not None:
            return True
        if self._may_touch("reader") or self._output.closed:
            self._eof_probe_error = "WORKER_ALIVE_OR_READ_END_CLOSED"
            return False
        try:
            descriptor = self._output.fileno()
            while True:
                if time.monotonic() >= deadline:
                    self._eof_probe_error = "DEADLINE"
                    return False
                state, available = _pipe_state(descriptor)
                if time.monotonic() >= deadline:  # Never admitted after the deadline.
                    self._eof_probe_error = "DEADLINE"
                    return False
                if state == "EOF":
                    self._eof_at = time.monotonic()
                    self._eof = "shutdown"
                    return True
                if state == "DATA":
                    budget = self.EOF_DRAIN_MAX_BYTES - self._bytes_after_close
                    if budget <= 0:
                        self._eof_probe_error = "DRAIN_BOUND"
                        return False
                    data = os.read(descriptor, min(available, budget, 65536))
                    if not data:
                        self._eof_at = time.monotonic()
                        self._eof = "shutdown"
                        return True
                    self._bytes_after_close += len(data)
                    continue
                if not wait:
                    self._eof_probe_error = "NO_EOF_YET"
                    return False
                time.sleep(max(0.0, min(0.02, deadline - time.monotonic())))
        except (OSError, ValueError) as error:
            self._eof_probe_error = repr(error)[:200]
            return False

    def shutdown_v1(self, deadline):
        """Bounded completion of close(): join, release the write end, observe EOF, then release the read end.

        Every step is skipped once `deadline` has passed; the read end stays owned until EOF is observed.
        """
        for name in ("reader", "writer"):  # Only a started worker is joined; an unstarted one never touches.
            if time.monotonic() >= deadline:
                break
            self._join(name, deadline - time.monotonic())
        if (not self._may_touch("writer") and not self._input.closed
                and time.monotonic() < deadline):
            self._release_stream_v1("stdin")
        if not self._may_touch("reader") and time.monotonic() < deadline:
            if self._await_eof_v1(deadline) and not self._output.closed:
                self._release_stream_v1("stdout")
        elif self._eof is None:
            self._eof_probe_error = "DEADLINE_OR_WORKER_ALIVE"
        return self.eof_evidence_v1(deadline if self._finalize_deadline is None
                                    else min(deadline, self._finalize_deadline))

    def finalize_v1(self, deadline):
        """Idempotent bounded finalizer: stop, shutdown_v1, then release every stream no worker can touch.

        A stream whose worker is still live at `deadline` is never closed under it (a blocked buffered read
        holds the stream lock); it is recorded pending and the worker releases it on its own exit path. The
        read end released without EOF is marked abandoned; EOF admits only if observed by `deadline`."""
        with self._state_lock:
            if self._finalize_deadline is None:
                self._finalize_deadline = deadline
        self.request_stop_v1()
        self.shutdown_v1(deadline)
        for name, stream, label in (("writer", self._input, "stdin"), ("reader", self._output, "stdout")):
            # Decided under the state lock the worker's exit path also takes: either the worker is still live
            # and the stream is handed to it (pending), or it is done and this finalizer releases the stream.
            with self._state_lock:
                if stream.closed and self._stream_release[label] != "CLAIMED":
                    self._stream_release[label] = "CLOSED"
                    if label in self._pending_streams:
                        self._pending_streams.remove(label)
                    continue
                if self._may_touch(name):
                    if label not in self._pending_streams:
                        self._pending_streams.append(label)
                    continue
                claimed = self._claim_release_v1(label)  # One closer; a claimed release stays outstanding.
            if claimed:
                self._close_stream_v1(label)  # Abandoned/pending change only after a verified close.
        with self._state_lock:
            if self._pending_streams:  # Gave up (a join can return early): later EOF is never within budget.
                self._finalize_deadline = min(self._finalize_deadline, time.monotonic())
        return self.eof_evidence_v1()

    def eof_evidence_v1(self, cutoff=None):
        if cutoff is None:  # The finalizer's cutoff, else close()'s own; never unbounded.
            cutoff = self._finalize_deadline if self._finalize_deadline is not None else self._close_cutoff
        observed = self._eof is not None
        # Strictly before: time.monotonic() can tick at 15.6 ms (GetTickCount64), so a same-tick EOF is unordered.
        # Without any cutoff an EOF is observed but never reported within budget, and an EOF close() rejected
        # stays rejected whatever later cutoff is applied.
        by_cutoff = (observed and cutoff is not None and self._eof_at is not None and self._eof_at < cutoff
                     and not self._eof_rejected)
        with self._state_lock:
            pending = list(self._pending_streams)
            workers = dict(self._workers)
            release_errors = list(self._release_errors)
        return {"eof_observed": observed, "by": self._eof, "eof_by_cutoff": by_cutoff, "cutoff_monotonic": cutoff,
                "observed_monotonic": self._eof_at,
                "bytes_after_close": self._bytes_after_close, "read_end_open": not self._output.closed,
                "abandoned": self._abandoned, "release_pending": bool(pending), "pending_streams": pending,
                "reader_started": workers["reader"] not in ("NOT_STARTED", "START_FAILED"),
                "writer_started": workers["writer"] not in ("NOT_STARTED", "START_FAILED"),
                "workers": workers, "release_errors": release_errors,
                "probe_error": None if observed else self._eof_probe_error}
