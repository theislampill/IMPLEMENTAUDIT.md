"""Unselected, one-turn raw usage/window observer on a supplied retained connection."""
from dataclasses import dataclass, field
import hashlib
from pathlib import Path
import time
from types import MappingProxyType, ModuleType

from producer_metadata_connection import ProducerMetadataConnection, _check_read_state
from retained_connection import FrameReceipt, Observation, _fields, _require
from single_turn_connection import _identifier, _int64, _shape


def _canonical_checks():
    path = Path(__file__).resolve().parents[3] / "skills/implementaudit/scripts/canonical_rotation_inputs.py"
    source = path.read_bytes()
    if len(source) != 27931 or hashlib.sha256(source).hexdigest() != (
            "33c9ae520aa7c9695a03a6849e8eb8a919449f2c6af36ac0bf757eb901ba91e3"):
        raise ImportError("canonical rotation input source changed")
    module = ModuleType("canonical_rotation_inputs")
    exec(compile(source, str(path), "exec"), module.__dict__)
    return module.parse_exact_usage_v1, module.validate_reported_window_v1, module.configured_headroom_bp_v1


_parse_usage, _validate_window, _headroom = _canonical_checks()
_BUDGET = 258400
_MAX_AGE_MS = 30000
_PHASES = (None, "commentary", "partial_answer", "final_answer")
_RUST_WHITE_SPACE = "\t\n\v\f\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"
_ITEM_CLOCKS = ("startedAtMs", "completedAtMs")
_COUNTERS = set("inputTokens outputTokens totalTokens cachedInputTokens cacheWriteInputTokens reasoningOutputTokens".split())
_COLLECTION = {"item/started", "item/completed", "rawResponseItem/completed", "item/agentMessage/delta"}


@dataclass(frozen=True)
class RawCutoffObservation(Observation):
    """Usage and provenance at the designated metadata reply. Only current() checks liveness."""
    turn_id: str
    root_turn_id: str | None
    response_id: str
    model: str
    provider: str
    usage: MappingProxyType
    reported_window: int
    headroom_bp: int
    terminal_view: str
    records: tuple
    kind = "RAW_CUTOFF_INPUT_COMPATIBLE"
    policy_id = "R0039-CONFIGURED-HEADROOM-v1"
    semantics = "CONFIGURED_OPERATIONAL_HEADROOM_EXACT_USAGE_AT_CUTOFF"
    configured_budget = _BUDGET
    maximum_age_ms = _MAX_AGE_MS

    @property
    def cutoff(self):
        """The designated read reply on the retained stdout stream."""
        return self.records[-1][1]


def _merge_clocks(known, obj, keys):
    for key in keys:
        value = obj.get(key)
        if value is not None:
            _require(_int64(value) and known.get(key, value) == value, "invalid or conflicting lifecycle clock")
            known[key] = value


def _validate_raw_item(item):
    _require(type(item) is dict and type(item.get("role")) is str
             and (item.get("id") is None or type(item["id"]) is str), "invalid raw item identity or role")
    if item.get("type") == "additional_tools":
        _require(_shape(item, "type role tools", "id") and type(item["tools"]) is list,
                 "unsupported raw tool declaration")
        return
    _require(_shape(item, "type role content", "id status phase encrypted_content internal_chat_message_metadata_passthrough")
             and item["type"] == "message" and type(item["content"]) is list
             and (item.get("status") is None or type(item["status"]) is str)
             and item.get("phase") in _PHASES and item.get("encrypted_content") is None
             and item.get("internal_chat_message_metadata_passthrough") is None, "unsupported raw message")
    for part in item["content"]:
        _require(type(part) is dict and type(part.get("text")) is str, "invalid raw text")
        if part.get("type") == "input_text":
            _require(_fields(part, "type text"), "unsupported raw input text")
        else:
            _require(_shape(part, "type text", "annotations logprobs") and part["type"] == "output_text"
                     and all(part.get(k) is None or type(part[k]) is list for k in ("annotations", "logprobs")),
                     "unsupported raw output text")


def _valid_counters(obj):
    return (type(obj) is dict and _COUNTERS - {"cacheWriteInputTokens"} <= obj.keys() <= _COUNTERS
            and all(_int64(v) and v >= 0 for v in obj.values()))


@dataclass
class _Item:
    kind: str
    clocks: dict = field(default_factory=dict)
    completed: bool = False


@dataclass
class _Turn:
    text: str
    limit: int
    turn_id: str | None = None
    root_id: str | None = None
    written: bool = False
    replied: bool = False
    started: bool = False
    reading: bool = False
    finished_read: bool = False
    terminal_view: str | None = None
    clocks: dict = field(default_factory=dict)
    items: dict = field(default_factory=dict)
    user_id: str | None = None
    selected: dict | None = None
    exact: dict | None = None
    raw_receipt: FrameReceipt | None = None
    window: dict | None = None
    records: list = field(default_factory=list)

    def bind(self, ident):
        _require(self.written, "turn request has not been completely written")
        _identifier(ident)
        _require(self.turn_id in (None, ident), "conflicting turn identity")
        self.turn_id = ident

    def turn_record(self, obj, record):
        _require(_shape(obj, "id items status", "itemsView error rootTurnId startedAt completedAt durationMs")
                 and type(obj["items"]) is list and obj.get("error") is None, "unsupported turn fields")
        self.bind(obj["id"])
        if obj.get("rootTurnId") is not None:
            root = _identifier(obj["rootTurnId"])
            _require(self.root_id in (None, root), "conflicting root turn ID")
            self.root_id = root
        _merge_clocks(self.clocks, obj, ("startedAt", "completedAt", "durationMs"))
        if record in ("started", "replied"):
            _require(not getattr(self, record) and obj["status"] == "inProgress" and obj["items"] == []
                     and obj.get("itemsView", "full") in ("notLoaded", "full")
                     and obj.get("completedAt") is None and obj.get("durationMs") is None,
                     "unexpected running turn or duplicate turn record")
            setattr(self, record, True)
            return
        _require(self.started and self.exact is not None and self.terminal_view is None
                 and obj["status"] == "completed" and all(item.completed for item in self.items.values()),
                 "successful turn after raw usage with all items completed required")
        if self.selected is None:
            _require(obj.get("itemsView") == "notLoaded" and not obj["items"], "empty notLoaded terminal required")
        else:
            _require(obj.get("itemsView") == "summary" and len(obj["items"]) == 1
                     and type(obj["items"][0]) is dict, "eligible terminal summary required")
            summary = obj["items"][0]
            _require({k: v for k, v in summary.items() if k not in _ITEM_CLOCKS} == self.selected,
                     "terminal summary disagrees with selected agent item")
            _merge_clocks(self.items[self.selected["id"]].clocks, summary, _ITEM_CLOCKS)
        # Under the reader's lock, independent of the reply, idle status and window.
        self.terminal_view = obj["itemsView"]

    def typed_item(self, params, starting):
        clock = "startedAtMs" if starting else "completedAtMs"
        _require(_shape(params, f"threadId turnId item {clock}", "" if starting else "contentTokenCount")
                 and _int64(params[clock]), "unsupported typed item envelope")
        count = params.get("contentTokenCount")
        _require(count is None or (type(count) is int and 0 <= count < 2**64), "invalid content token count")
        item = params["item"]
        _require(type(item) is dict, "invalid typed item")
        ident = _identifier(item.get("id"))
        kind = item.get("type")
        if kind == "userMessage":
            _require(_shape(item, "type id content", "clientId startedAtMs completedAtMs")
                     and (item.get("clientId") is None or type(item["clientId"]) is str)
                     and type(item["content"]) is list and len(item["content"]) == 1, "unsupported user message")
            part = item["content"][0]
            _require(_shape(part, "text type", "text_elements") and part["type"] == "text"
                     and part["text"] == self.text and part.get("text_elements", []) == [],
                     "user item does not match supplied text")
            _require(self.user_id in (None, ident), "second user item")
            self.user_id = ident
        else:
            _require(kind == "agentMessage" and _shape(item, "type id text",
                     "startedAtMs completedAtMs phase moderation memoryCitation delivery questions")
                     and type(item["text"]) is str and item.get("phase") in _PHASES
                     and all(item.get(k) is None for k in ("moderation", "memoryCitation", "delivery", "questions")),
                     "unsupported agent item")
        if starting:
            _require(ident not in self.items and len(self.items) < self.limit, "reused item or identity ceiling exceeded")
            state = self.items[ident] = _Item(kind)
        else:
            state = self.items.get(ident)
            _require(state and not state.completed and state.kind == kind, "unmatched item completion")
            state.completed = True
        _merge_clocks(state.clocks, params, (clock,))
        _merge_clocks(state.clocks, item, _ITEM_CLOCKS)
        if not starting and kind == "agentMessage" and item.get("phase") in (None, "final_answer"):
            if item["text"].strip(_RUST_WHITE_SPACE):
                self.selected = {k: v for k, v in item.items() if k not in _ITEM_CLOCKS}

    def collect(self, method, params):
        _require(self.terminal_view is None, "turn item collection closed")
        self.bind(params.get("turnId"))
        if method == "rawResponseItem/completed":
            _require(_fields(params, "threadId turnId item"), "unsupported raw item envelope")
            _validate_raw_item(params["item"])
        elif method == "item/agentMessage/delta":
            _require(_fields(params, "threadId turnId itemId delta") and type(params["delta"]) is str,
                     "unsupported text delta")
            state = self.items.get(_identifier(params["itemId"]))
            _require(state and state.kind == "agentMessage" and not state.completed, "delta without running agent item")
        else:
            self.typed_item(params, method == "item/started")

    def raw_usage(self, message, thread_id, receipt):
        _require(self.exact is None, "duplicate raw completion")
        params = message["params"]
        self.bind(params.get("turnId"))
        meta = params.get("usageMetadata")
        _require(meta is None or (_shape(meta, "", "amount metadata")
                 and (meta.get("amount") is None or type(meta["amount"]) is str)), "unsupported usage metadata")
        self.exact = _parse_usage(message, thread_id, self.turn_id, receipt.wall_ms, receipt.epoch)
        self.raw_receipt = receipt

    def check_window(self, thread_id, cutoff_epoch):
        window_check_context = {"thread_id": thread_id, "turn_id": self.turn_id,
                                "budget_policy": {"configured_usable_tokens": _BUDGET}}
        _validate_window(self.window, window_check_context, self.exact, cutoff_epoch)

    def reported_window(self, params, thread_id, receipt):
        self.bind(params.get("turnId"))
        _require(self.exact is not None and self.window is None and _fields(params, "threadId turnId tokenUsage"),
                 "duplicate or unbound reported window")
        usage = params["tokenUsage"]
        _require(_fields(usage, "last total modelContextWindow") and _valid_counters(usage["last"])
                 and _valid_counters(usage["total"]), "invalid reported usage counters")
        self.window = {"schema": "implementaudit.native-reported-window.v1", "thread_id": thread_id,
                       "turn_id": self.turn_id, "model_context_window": usage["modelContextWindow"],
                       "received_at_unix_ms": receipt.wall_ms, "received_monotonic_ns": receipt.monotonic_ns,
                       "stream_revision": receipt.epoch}
        self.check_window(thread_id, receipt.epoch)

    def ready(self, status):
        return self.replied and self.terminal_view is not None and self.window is not None and status == "idle"

    def fresh(self):
        raw = self.raw_receipt
        wall, mono = time.time_ns() // 1000000, time.monotonic_ns()
        cutoff = self.records[-1][1]
        _require(0 <= wall - raw.wall_ms <= _MAX_AGE_MS and
                 0 <= mono - raw.monotonic_ns <= _MAX_AGE_MS * 1000000 and
                 wall >= cutoff.wall_ms and mono >= cutoff.monotonic_ns,
                 "stale, future or reordered cutoff clocks")


class RawCutoffConnection(ProducerMetadataConnection):
    def __init__(self, process, workspace, **limits):
        self._turn = None
        self._status = "idle"  # The validated allocation thread is idle.
        self._last_mono = None
        super().__init__(process, workspace, **limits)

    def _initialize_params(self):
        return dict(super()._initialize_params(), capabilities={"experimentalApi": True})

    def _start_params(self):
        return dict(super()._start_params(), experimentalRawEvents=True)

    def _write(self):
        req = self._pending
        if req and req.method == "turn/start" and req.written == 0:
            _require(len(req.raw) <= self._capture_limit - self._total, "insufficient capture for turn request")
        super()._write()
        if req and req.method == "turn/start" and req.written == len(req.raw):
            self._turn.written = True

    def _record_status(self, params):
        _require(_fields(params, "threadId status"), "unsupported thread status fields")
        status = params["status"]
        if status == {"type": "idle"}:
            self._status = "idle"
        else:
            _require((self._turn is None or not (self._turn.reading or self._turn.finished_read))
                     and _fields(status, "type activeFlags")
                     and status["type"] == "active" and type(status["activeFlags"]) is list
                     and all(v in ("waitingOnApproval", "waitingOnUserInput") for v in status["activeFlags"]),
                     "unsupported or conflicting thread status")
            self._status = "active"
        self._status_events += 1

    def _check_chunk_clocks(self, wall_ms, mono_ns):
        _require(0 <= wall_ms <= time.time_ns() // 1000000 and 0 <= mono_ns <= time.monotonic_ns()
                 and (self._last_mono is None or self._last_mono <= mono_ns), "invalid or reordered ingress clocks")
        self._last_mono = mono_ns

    def _handle_notification(self, obj, emission, receipt):
        turn = self._turn
        method, params = obj["method"], obj["params"]
        _require(type(method) is str and type(params) is dict and params.get("threadId") == self._identity.thread_id,
                 "unmatched notification thread")
        if method == "thread/status/changed":
            self._record_status(params)
        elif method == "thread/readState/changed":
            _require(_fields(params, "threadId readState") and type(params["readState"]) is dict,
                     "invalid read state notification")
            _check_read_state(params["readState"])
        else:
            _require(turn is not None and turn.written, "lifecycle outside written turn")
            if method in _COLLECTION:
                turn.collect(method, params)
            elif method in ("turn/started", "turn/completed"):
                _require(_fields(params, "threadId turn"), "unsupported turn notification")
                turn.turn_record(params["turn"], "started" if method == "turn/started" else "completed")
            elif method == "rawResponse/completed":
                if emission is not None:
                    obj["emittedAtMs"] = emission
                turn.raw_usage(obj, self._identity.thread_id, receipt)
            elif method == "thread/tokenUsage/updated":
                # The notification metadata and both counter sets have the canonical consumer's domains.
                _require(emission is None or emission >= 0, "invalid window emission timestamp")
                turn.reported_window(params, self._identity.thread_id, receipt)
            else:
                raise ValueError("unsupported server method")

    def _finish_designated_read(self, req, thread, receipt):
        turn = self._turn
        _require(turn.ready(self._status), "conflicting designated read")
        turn.check_window(self._identity.thread_id, receipt.epoch)
        _require(all(prior.wall_ms <= receipt.wall_ms for _, prior in turn.records),
                 "future receipt at designated cutoff")
        turn.fresh()
        exact = turn.exact
        req.answer = self._latest = RawCutoffObservation(
            self, receipt.epoch, req.answer.identity, turn.turn_id, turn.root_id, exact["response_id"],
            thread["model"], thread["modelProvider"], MappingProxyType(exact["usage"].copy()),
            turn.window["model_context_window"], _headroom(exact["usage"]["totalTokens"], _BUDGET),
            turn.terminal_view, tuple(turn.records))
        turn.finished_read = True
        turn.reading = False

    def _deliver_frame(self, frame, receipt):
        obj, emission = self._decode_frame(frame)
        turn, req = self._turn, self._pending
        notification = _fields(obj, "method params")
        if turn and not turn.finished_read:
            _require(len(turn.records) < 16 * turn.limit, "turn record ceiling exceeded")
        if not self._allocated:
            self._dispatch_metadata(obj)
            return
        if notification:
            method = obj["method"]
            self._handle_notification(obj, emission, receipt)
        elif req and req.method == "turn/start":
            _require(_fields(obj, "id result") and type(obj["id"]) is int and obj["id"] == req.number
                     and turn.written and _fields(obj["result"], "turn"), "unmatched turn reply")
            method = "turn/start reply"
            turn.turn_record(obj["result"]["turn"], "replied")
            req.answer = req.done = True
        else:
            self._dispatch_metadata(obj)
            method = "thread/read reply"
        if turn and not turn.finished_read:
            turn.records.append((method, receipt))
            if not notification and req.method == "thread/read" and turn.reading:
                self._finish_designated_read(req, obj["result"]["thread"], receipt)

    def _current(self, token):
        with self._condition:
            if not super()._current(token):
                return False
            if isinstance(token, RawCutoffObservation):
                try:
                    self._turn.fresh()
                except ValueError as exc:
                    self._fail(exc)
                    return False
            return True

    def observe_turn(self, text):
        """Send one explicit text turn and associate it with its observed raw usage and read cutoff."""
        with self._condition:
            self._guard()
            try:
                _require(self._allocated and not self._busy and self._turn is None, "turn unavailable")
                _require(type(text) is str and 0 < len(text) <= min(16384, self._frame_limit // 6),
                         "turn text outside caller limits")
                text.encode("utf-8")
                self._busy = True
                self._deadline = min(self._expires, time.monotonic() + self._budget)
                turn = self._turn = _Turn(text, self._request_limit)
                self._exchange("turn/start", {"threadId": self._identity.thread_id,
                                             "input": [{"type": "text", "text": text}]})
                while not turn.ready(self._status):
                    self._guard()
                    self._condition.wait(max(0, self._deadline - time.monotonic()))
                self._guard()
                turn.reading = True
                result = self._exchange("thread/read", {"threadId": self._identity.thread_id, "includeTurns": False})
                self._busy = False
                _require(result.current(), self._first_failure or "designated cutoff already invalidated")
                self._deadline = None
                return result
            except BaseException as exc:
                self._fail(exc)
                raise
