"""Observation of one explicitly supplied turn on the existing retained connection."""
from dataclasses import dataclass, field
import json
import time

from retained_connection import Observation, RetainedConnection, _fields, _number, _require, _unique


def _check_scalar_strings(value):
    """Validate decoded JSON strings, including escaped characters and member names."""
    if type(value) is str:
        value.encode("utf-8")
    elif type(value) is list:
        for item in value:
            _check_scalar_strings(item)
    elif type(value) is dict:
        for key, item in value.items():
            key.encode("utf-8")
            _check_scalar_strings(item)


def _shape(obj, required, optional=""):
    return (type(obj) is dict and set(required.split()) <= obj.keys()
            and obj.keys() <= set((required + " " + optional).split()))


def _int64(value):
    return type(value) is int and -(2**63) <= value < 2**63


def _thread_clocks(thread):
    _require(_int64(thread["createdAt"]) and _int64(thread["updatedAt"]), "thread clocks outside int64")


def _identifier(value):
    _require(type(value) is str and value, "nonempty string identity required")
    return value


def _request_id(value):
    _require(type(value) is str or _int64(value), "unsupported server request ID")
    return value


@dataclass(frozen=True)
class TurnObservation(Observation):
    """Revocable association of received records, sampled at the designated read reply."""
    turn_id: str
    items: tuple
    hooks: tuple
    server_requests: tuple


@dataclass
class _Ledger:
    limit: int
    turn_id: str | None = None
    root_id: str | None = None
    written: bool = False
    replied: bool = False
    started: bool = False
    completed: bool = False
    reading: bool = False
    status: str = "idle"  # The allocation itself admits only an idle thread.
    items: dict = field(default_factory=dict)
    hooks: dict = field(default_factory=dict)
    requests: dict = field(default_factory=dict)

    def bind(self, value):
        ident = _identifier(value)
        _require(self.written, "turn request has not been completely written")
        _require(self.turn_id is None or ident == self.turn_id, "conflicting turn identity")
        self.turn_id = ident

    def turn(self, turn, record):
        _require(_shape(turn, "id items status",
                        "error itemsView rootTurnId completedAt durationMs startedAt"), "unsupported turn fields")
        self.bind(turn["id"])
        terminal = record == "completed"
        _require(turn["items"] == [] and turn.get("error") is None, "unsupported turn items or error")
        _require(turn["status"] == ("completed" if terminal else "inProgress"), "unsupported turn status")
        _require(turn.get("itemsView", "full") in ("full", "summary", "notLoaded"), "invalid turn items view")
        for key in ("completedAt", "durationMs", "startedAt"):
            _require(turn.get(key) is None or _int64(turn[key]), "invalid turn clock")
        _require(terminal or (turn.get("completedAt") is None and turn.get("durationMs") is None),
                 "terminal metadata on running turn")
        if turn.get("rootTurnId") is not None:
            root = _identifier(turn["rootTurnId"])
            _require(self.root_id is None or root == self.root_id, "conflicting root turn ID")
            self.root_id = root
        _require(not getattr(self, record), "duplicate turn record")
        _require(not terminal or self.started, "turn completed without observed start")
        setattr(self, record, True)

    def room(self):
        _require(not self.completed and not self.reading, "new work after completed turn")
        _require(len(self.items) + len(self.hooks) + len(self.requests) < self.limit,
                 "observed lifecycle identity ceiling exceeded")

    def transition(self, records, ident, descriptor, starting):
        if starting:
            self.room()
            _require(ident not in records, "duplicate or reused lifecycle ID")
            records[ident] = (descriptor, "running")
        else:
            _require(records.get(ident) == (descriptor, "running"), "unmatched lifecycle completion")
            records[ident] = (descriptor, "completed")

    def item(self, params, starting):
        clock = "startedAtMs" if starting else "completedAtMs"
        _require(_shape(params, f"item threadId turnId {clock}", "" if starting else "contentTokenCount")
                 and _int64(params[clock]), "unsupported item event fields")
        count = params.get("contentTokenCount")
        _require(count is None or (type(count) is int and 0 <= count < 2**64), "invalid content token count")
        self.bind(params["turnId"])
        item = params["item"]
        _require(type(item) is dict, "invalid item payload")
        kind = item.get("type")
        if kind == "fileChange":
            _require(_fields(item, "type id changes status") and type(item["changes"]) is list
                     and item["status"] == ("inProgress" if starting else "completed"), "unsupported file change")
        elif kind == "agentMessage":
            _require(_fields(item, "type id text") and type(item["text"]) is str, "unsupported agent message")
        else:
            raise ValueError("unsupported item type")
        self.transition(self.items, _identifier(item["id"]), kind, starting)

    def hook(self, params, starting):
        _require(_fields(params, "threadId turnId run"), "unbound hook")
        self.bind(params["turnId"])
        run = params["run"]
        _require(_shape(run, "displayOrder entries eventName executionMode handlerType id scope sourcePath startedAt status",
                        "completedAt durationMs statusMessage"), "unsupported hook fields")
        _require(run["scope"] == "turn" and run["eventName"] == "userPromptSubmit"
                 and run["executionMode"] == "sync" and run["handlerType"] == "command"
                 and type(run["sourcePath"]) is str and _int64(run["startedAt"]) and _int64(run["displayOrder"])
                 and run["entries"] == [] and run["status"] == ("running" if starting else "completed"),
                 "unsupported hook run")
        for key in ("completedAt", "durationMs"):
            _require(run.get(key) is None or (not starting and _int64(run[key])), "invalid hook terminal clock")
        _require(run.get("statusMessage") is None or type(run["statusMessage"]) is str, "invalid hook message")
        descriptor = (run["sourcePath"], run["startedAt"], run["displayOrder"])
        self.transition(self.hooks, _identifier(run["id"]), descriptor, starting)

    def server_request(self, obj):
        method, params = obj["method"], obj["params"]
        _require(method == "item/fileChange/requestApproval"
                 and _shape(params, "threadId turnId itemId startedAtMs", "reason grantRoot")
                 and _int64(params["startedAtMs"]), "unsupported server request")
        self.bind(params["turnId"])
        for key in ("reason", "grantRoot"):
            _require(params.get(key) is None or type(params[key]) is str, "invalid approval request metadata")
        number = _request_id(obj["id"])
        item = _identifier(params["itemId"])
        self.room()
        _require(number not in self.requests and self.items.get(item) == ("fileChange", "running"),
                 "reused server request ID or missing active file change")
        self.requests[number] = (method, item, "pending")

    def resolve(self, params):
        _require(_fields(params, "threadId requestId"), "unsupported resolution fields")
        number = _request_id(params["requestId"])
        previous = self.requests.get(number)
        _require(previous is not None and previous[2] == "pending", "unmatched server request resolution")
        self.requests[number] = (previous[0], previous[1], "resolved")

    def ready(self):
        return (self.replied and self.started and self.completed and self.status == "idle"
                and all(state == "completed" for _, state in self.items.values())
                and all(state == "completed" for _, state in self.hooks.values())
                and all(state == "resolved" for _, _, state in self.requests.values()))

    def association(self, connection, metadata):
        return TurnObservation(connection, metadata._epoch, metadata.identity, self.turn_id,
                               tuple((k, *v) for k, v in self.items.items()),
                               tuple((k, v[1]) for k, v in self.hooks.items()),
                               tuple((k, *v) for k, v in self.requests.items()))


class SingleTurnConnection(RetainedConnection):
    def __init__(self, process, workspace, **limits):
        self._turn = None  # The inherited constructor starts the sole reader.
        super().__init__(process, workspace, **limits)

    def _write(self):
        req = self._pending
        if req and req.method == "turn/start" and req.written == 0:
            _require(len(req.raw) <= self._capture_limit - self._total, "insufficient capture for turn request")
        super()._write()
        if req and req.method == "turn/start" and req.written == len(req.raw):
            self._turn.written = True

    def _frame(self, frame):
        # The inherited _read already retained the exact bytes, advanced the epoch,
        # and enforced the frame budget. Use its exact strict JSON decoding rules.
        _require(b"\r" not in frame, "expected LF framing")
        obj = json.loads(frame.decode("utf-8"), object_pairs_hook=_unique,
                         parse_float=_number, parse_constant=_number)
        _require(type(obj) is dict, "expected object envelope")
        _check_scalar_strings(obj)
        if "jsonrpc" in obj:
            _require(obj.pop("jsonrpc") == "2.0", "unsupported RPC version")
        timed = "emittedAtMs" in obj
        if timed:
            _require(_fields(obj, "method params emittedAtMs") and _int64(obj.pop("emittedAtMs")),
                     "invalid notification timestamp")
        if not self._allocated:
            # Preserve both halves of the inherited allocation join. Only this
            # legacy dispatch copy omits a valid timestamp; the captured frame does not.
            super()._frame(json.dumps(obj, separators=(",", ":")).encode() if timed else frame)
            return
        if _fields(obj, "id result") or _fields(obj, "id error"):
            self._reply(obj, self._pending)
            return
        _require(_fields(obj, "method params") or _fields(obj, "id method params"), "unsupported server envelope")
        params = obj["params"]
        _require(type(params) is dict and params.get("threadId") == self._identity.thread_id,
                 "unmatched lifecycle thread")
        ledger = self._turn
        method = obj["method"]
        if method == "thread/status/changed" and "id" not in obj:
            if ledger is None or not ledger.written:
                super()._notification(obj, self._pending)
                return
            _require(_fields(params, "threadId status"), "unsupported thread status fields")
            status = params["status"]
            if status == {"type": "idle"}:
                ledger.status = "idle"
            else:
                _require(not ledger.reading and _fields(status, "type activeFlags") and status["type"] == "active"
                         and type(status["activeFlags"]) is list
                         and all(x in ("waitingOnApproval", "waitingOnUserInput") for x in status["activeFlags"]),
                         "unsupported or conflicting thread status")
                ledger.status = "active"
            self._status_events += 1
            return
        _require(ledger is not None and ledger.written, "lifecycle outside written turn")
        if "id" in obj:
            ledger.server_request(obj)
        elif method in ("turn/started", "turn/completed"):
            _require(_fields(params, "threadId turn"), "unsupported turn notification fields")
            ledger.turn(params["turn"], "started" if method == "turn/started" else "completed")
        elif method in ("item/started", "item/completed"):
            ledger.item(params, method == "item/started")
        elif method in ("hook/started", "hook/completed"):
            ledger.hook(params, method == "hook/started")
        elif method == "serverRequest/resolved":
            ledger.resolve(params)
        else:
            raise ValueError("unsupported server method")

    def _notification(self, obj, req):
        super()._notification(obj, req)
        if obj["method"] == "thread/started":
            _thread_clocks(obj["params"]["thread"])

    def _reply(self, obj, req):
        if req is not None and req.method == "turn/start":
            _require(type(obj["id"]) is int and obj["id"] == req.number and req.written == len(req.raw)
                     and req.answer is None and _fields(obj.get("result"), "turn"), "unmatched turn reply")
            self._turn.turn(obj["result"]["turn"], "replied")
            req.answer = req.done = True
            return
        super()._reply(obj, req)
        if req.method in ("thread/start", "thread/read"):
            _thread_clocks(obj["result"]["thread"])
        if req.method == "thread/read" and self._turn is not None and self._turn.reading:
            _require(self._turn.ready(), "conflicting lifecycle at designated read reply")
            req.answer = self._latest = self._turn.association(self, req.answer)
            self._turn.reading = False

    def observe_turn(self, text):
        """Send one explicit text turn and observe its joined records and designated metadata reply."""
        with self._condition:
            self._guard()
            try:
                _require(self._allocated and not self._busy and self._turn is None, "turn unavailable")
                _require(type(text) is str and 0 < len(text) <= min(16384, self._frame_limit // 6),
                         "turn text outside caller limits")
                self._busy = True
                self._deadline = min(self._expires, time.monotonic() + self._budget)
                text.encode("utf-8")  # Reject unpaired surrogates before JSON ASCII escaping.
                ledger = self._turn = _Ledger(self._request_limit)
                self._exchange("turn/start", {"threadId": self._identity.thread_id,
                                              "input": [{"type": "text", "text": text}]})
                while not ledger.ready():
                    self._guard()
                    self._condition.wait(max(0, self._deadline - time.monotonic()))
                # Holding the same condition across this transition and request registration
                # reserves the sole designated read. Ordinary reads never enter this branch.
                ledger.reading = True
                result = self._exchange("thread/read", {"threadId": self._identity.thread_id, "includeTurns": False})
                self._deadline = None
                self._busy = False
                return result
            except BaseException as exc:
                self._fail(exc)
                raise
