"""Unselected Linux observer for one exclusively supplied, already running child."""
from dataclasses import dataclass
import io
import json
import math
import os
import select
import signal
import stat
import subprocess
import threading
import time
import weakref


_adopted = weakref.WeakSet()
_adoption_lock = threading.Lock()


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _fields(value, keys):
    return type(value) is dict and value.keys() == set(keys.split())


def _unique(pairs):
    obj = {}
    for key, value in pairs:
        _require(key not in obj, "duplicate JSON member")
        obj[key] = value
    return obj


def _number(text):
    value = float(text)
    _require(math.isfinite(value), "nonfinite JSON number")
    return value


def _absolute(value):
    return type(value) is str and value.startswith("/") and "\0" not in value


def _duration(value, ceiling):
    _require(type(value) in (int, float) and 0 < value <= ceiling, "duration out of bounds")
    return value


@dataclass(frozen=True)
class ThreadIdentity:
    thread_id: str
    session_id: str
    path_state: str
    path: str | None


def _thread(obj, workspace):
    required = "cliVersion createdAt cwd ephemeral id modelProvider preview projectId sessionId source status turns updatedAt"
    _require(type(obj) is dict and obj.keys() - {"path"} == set(required.split()),
             "unsupported thread fields")
    _require(all(type(obj[k]) is str for k in ("cliVersion", "modelProvider", "preview", "id", "sessionId"))
             and obj["id"] and obj["sessionId"], "invalid thread strings")
    _require(obj["projectId"] is None or type(obj["projectId"]) is str, "invalid project ID")
    _require(all(type(obj[k]) is int for k in ("createdAt", "updatedAt")), "invalid thread clocks")
    _require(obj["cwd"] == workspace and obj["ephemeral"] is False, "thread workspace or persistence changed")
    _require(obj["source"] in ("cli", "vscode", "exec", "appServer", "unknown"), "unsupported thread source")
    _require(obj["status"] == {"type": "idle"} and obj["turns"] == [], "unsupported thread state")
    path = obj.get("path")
    _require(path is None or _absolute(path), "invalid reported path")
    state = "absent" if "path" not in obj else "null" if path is None else "string"
    return ThreadIdentity(obj["id"], obj["sessionId"], state, path)


def _allocation(obj, workspace):
    _require(_fields(obj, "thread cwd model modelProvider approvalPolicy approvalsReviewer sandbox"),
             "unsupported allocation fields")
    _require(obj["cwd"] == workspace and obj["approvalPolicy"] == "never", "allocation policy or workspace changed")
    sandbox = obj["sandbox"]
    _require(type(sandbox) is dict and sandbox.keys() <= {"type", "networkAccess"}
             and sandbox.get("type") == "readOnly" and sandbox.get("networkAccess", False) is False,
             "unsupported allocation sandbox")
    _require(all(type(obj[k]) is str for k in ("model", "modelProvider"))
             and obj["approvalsReviewer"] in ("user", "auto_review", "guardian_subagent"),
             "unsupported allocation descriptors")
    return _thread(obj["thread"], workspace)


def _pipe_key(fd):
    info = os.fstat(fd)
    _require(stat.S_ISFIFO(info.st_mode), "expected original anonymous pipe")
    return info.st_dev, info.st_ino


@dataclass
class _Request:
    method: str
    number: int | None
    raw: bytes
    written: int = 0
    answer: object = None
    announced: ThreadIdentity | None = None
    done: bool = False


@dataclass(frozen=True)
class FrameReceipt:
    """Half-open stdout byte span, completion-chunk clocks and serialized epoch."""
    start: int
    stop: int
    wall_ms: int
    monotonic_ns: int
    epoch: int


@dataclass(frozen=True)
class Observation:
    """A revocable observation of one read reply. It grants no authority."""
    _connection: object
    _epoch: int
    identity: ThreadIdentity

    def current(self):
        return self._connection._current(self)


@dataclass(frozen=True)
class Cleanup:
    reaped: bool
    returncode: int | None
    actions: tuple
    uncertainties: tuple


class RetainedConnection:
    _names = ("stdin", "stdout", "stderr")
    _tick = .015

    def __init__(self, process, workspace, *, frame_limit=256*1024, capture_limit=2*1024*1024,
                 request_limit=64, request_seconds=5, lifetime_seconds=120, cleanup_seconds=1):
        _require(type(process) is subprocess.Popen and not process.text_mode
                 and process.returncode is None, "live exact binary Popen required")
        _require(_absolute(workspace) and len(workspace) <= 4096, "bounded absolute workspace required")
        for size, ceiling in ((frame_limit, 1024*1024), (capture_limit, 8*1024*1024), (request_limit, 1024)):
            _require(type(size) is int and 0 < size <= ceiling, "size out of bounds")
        self._budget = _duration(request_seconds, 30)
        self._stop_budget = _duration(cleanup_seconds, 5)
        self._expires = time.monotonic() + _duration(lifetime_seconds, 600)
        self._workspace = workspace
        self._frame_limit, self._capture_limit, self._request_limit = frame_limit, capture_limit, request_limit
        self._condition = threading.Condition()
        self._close_lock = threading.Lock()
        self._process, self._pid = process, process.pid
        self._pipes = {name: getattr(process, name) for name in self._names}
        self._fds = {}
        self._keys = {}
        self._original_fds = {}
        self._pidfd = None
        self._epoch = self._last_id = self._total = 0
        self._first_failure = self._identity = self._pending = self._deadline = None
        self._latest = self._cleanup = None
        self._busy = self._closing = self._allocated = False
        self._partial = bytearray()
        self._raw = {name: bytearray() for name in self._names}
        self._seen = dict.fromkeys(self._names, 0)
        self._status_events = 0
        self._eof = {"stdout": False, "stderr": False}
        self._cleanup_bytes = {"stdout": 0, "stderr": 0}

        _require(all(hasattr(os, name) for name in ("pidfd_open", "P_PIDFD", "waitid", "WNOWAIT"))
                 and hasattr(signal, "pidfd_send_signal"), "Linux child pidfd support required")
        with _adoption_lock:
            _require(process not in _adopted, "process already adopted")
            _adopted.add(process)
        original_blocking = {}
        try:
            self._pidfd = os.pidfd_open(self._pid)
            _require(self._waitid(os.WNOWAIT) is None, "child already exited")
            for name, pipe in self._pipes.items():
                _require(type(pipe) is io.FileIO and not pipe.closed
                         and pipe.mode == ("wb" if name == "stdin" else "rb"), "unbuffered binary pipes required")
                fd = pipe.fileno()
                link = os.readlink(f"/proc/self/fd/{fd}")
                _require(link.startswith("pipe:["), "anonymous parent pipe required")
                key = _pipe_key(fd)
                _require(link == f"pipe:[{key[1]}]" and key not in self._keys.values(),
                         "separate anonymous parent pipes required")
                self._keys[name], self._original_fds[name] = key, fd
                self._fds[name] = os.dup(fd)
                original_blocking[name] = os.get_blocking(fd)
                os.set_blocking(self._fds[name], False)
            self._verify_handles()
            # poll() releases the GIL and disallows concurrent calls on one poller.
            self._pump_poll = select.poll()
            self._check_poll = select.poll()
            for poller in (self._pump_poll, self._check_poll):
                for fd in (self._fds["stdout"], self._fds["stderr"], self._pidfd):
                    poller.register(fd, select.POLLIN)
                # ERR/HUP/NVAL are always reported, even with an empty interest mask.
                poller.register(self._fds["stdin"], 0)
            self._verify_peer()
            self._reader = threading.Thread(target=self._pump, daemon=True)
            self._reader.start()
        except BaseException:
            for name, fd in self._fds.items():
                if name in original_blocking:
                    os.set_blocking(fd, original_blocking[name])
                os.close(fd)
            if self._pidfd is not None:
                os.close(self._pidfd)
            with _adoption_lock:
                _adopted.discard(process)
            raise

    def _waitid(self, extra=0):
        return os.waitid(os.P_PIDFD, self._pidfd, os.WEXITED | os.WNOHANG | extra)

    def _verify_handles(self):
        _require(self._process.pid == self._pid and self._process.returncode is None, "process identity changed")
        for name, pipe in self._pipes.items():
            _require(getattr(self._process, name) is pipe and not pipe.closed
                     and pipe.fileno() == self._original_fds[name]
                     and _pipe_key(pipe.fileno()) == self._keys[name]
                     and not os.get_blocking(self._fds[name]), "original pipe identity changed")

    def _verify_peer(self):
        _require(self._waitid(os.WNOWAIT) is None, "child exited before release")
        for number, name in enumerate(self._names):
            try:
                # Sample procfs itself. Following a replaced descriptor could
                # enter the peer's filesystem while the observer holds its lock.
                inode = self._keys[name][1]
                link = os.readlink(f"/proc/{self._pid}/fd/{number}")
                _require(link == f"pipe:[{inode}]", f"child {name} endpoint changed")
                with open(f"/proc/{self._pid}/fdinfo/{number}", "rb", buffering=0) as info:
                    fields = dict(line.split(b":", 1) for line in info.read(1024).splitlines())
                mode = int(fields[b"flags"], 8) & (os.O_ACCMODE | os.O_PATH)
                _require(int(fields[b"ino"]) == inode and
                         mode == (os.O_RDONLY if number == 0 else os.O_WRONLY),
                         f"child {name} endpoint mode or identity changed")
            except (KeyError, OSError) as exc:
                raise ValueError(f"child {name} endpoint unavailable") from exc
        _require(all(fd != self._fds["stdin"] for fd, _ in self._check_poll.poll(0)),
                 "child stdin disconnected")

    def _fail(self, error):
        if self._first_failure is None:
            self._first_failure = str(error)[:240] or type(error).__name__
            self._epoch += 1
            self._condition.notify_all()

    def _guard(self):
        if self._first_failure or self._closing:
            raise ValueError(self._first_failure or "interval closed")
        try:
            self._verify_handles()
            self._verify_peer()
            now = time.monotonic()
            _require(now < self._expires and (self._deadline is None or now < self._deadline),
                     "observation deadline expired")
        except (OSError, ValueError) as exc:
            self._fail(exc)
            raise ValueError(self._first_failure) from exc

    def _retain(self, name, chunk):
        self._seen[name] += len(chunk)
        part = chunk[:self._capture_limit - self._total]
        self._raw[name].extend(part)
        self._total += len(part)
        return len(part) == len(chunk)

    def _notification(self, obj, req):
        method, params = obj["method"], obj["params"]
        if method == "thread/started":
            _require(req is not None and req.method == "thread/start" and req.written == len(req.raw)
                     and req.announced is None and _fields(params, "thread"), "unexpected allocation announcement")
            req.announced = _thread(params["thread"], self._workspace)
        elif method == "thread/status/changed":
            _require(self._allocated and _fields(params, "threadId status")
                     and params["threadId"] == self._identity.thread_id
                     and params["status"] == {"type": "idle"}, "unsupported status announcement")
            self._status_events += 1
        else:
            raise ValueError("unsupported server method")

    def _reply(self, obj, req):
        _require(req is not None and req.number is not None and type(obj["id"]) is int
                 and obj["id"] == req.number and req.written == len(req.raw)
                 and req.answer is None, "unmatched or duplicate reply")
        _require("result" in obj, "server error reply")
        result = obj["result"]
        if req.method == "initialize":
            _require(_fields(result, "codexHome platformFamily platformOs userAgent")
                     and all(type(v) is str for v in result.values()) and _absolute(result["codexHome"]),
                     "unsupported initialization result")
            req.answer = True
        elif req.method == "thread/start":
            req.answer = _allocation(result, self._workspace)
        else:
            _require(_fields(result, "thread"), "unsupported thread read result")
            identity = _thread(result["thread"], self._workspace)
            _require(identity == self._identity, "thread, session or path identity changed")
            req.answer = self._latest = Observation(self, self._epoch, identity)
        req.done = req.method != "thread/start"

    def _frame(self, frame):
        _require(b"\r" not in frame, "expected LF framing")
        obj = json.loads(frame.decode("utf-8"), object_pairs_hook=_unique,
                         parse_float=_number, parse_constant=_number)
        _require(type(obj) is dict, "expected object envelope")
        if "jsonrpc" in obj:
            _require(obj.pop("jsonrpc") == "2.0", "unsupported RPC version")
        req = self._pending
        if _fields(obj, "method params"):
            self._notification(obj, req)
        elif _fields(obj, "id result") or _fields(obj, "id error"):
            self._reply(obj, req)
        else:
            raise ValueError("unsupported server envelope")
        if req and req.method == "thread/start" and req.answer is not None and req.announced is not None:
            _require(req.answer == req.announced, "allocation announcement disagrees")
            self._identity = req.answer
            self._allocated = req.done = True

    def _check_chunk_clocks(self, wall_ms, mono_ns):
        """Profiles using receipt times may check each retained stdout chunk, including partials."""

    def _deliver_frame(self, frame, receipt):
        self._frame(frame)

    def _read(self, name):
        try:
            data = os.read(self._fds[name], 8192)
        except BlockingIOError:
            return
        wall_ms, mono_ns = time.time_ns() // 1000000, time.monotonic_ns()
        self._epoch += 1
        if not data:
            self._eof[name] = True
            raise ValueError("partial EOF" if name == "stdout" and self._partial else f"{name} EOF")
        _require(self._retain(name, data), "cumulative capture ceiling exceeded")
        _require(name == "stdout", "diagnostic bytes observed")
        self._check_chunk_clocks(wall_ms, mono_ns)
        start = 0
        while start < len(data):
            self._epoch += 1
            end = data.find(b"\n", start)
            stop = len(data) if end == -1 else end
            _require(len(self._partial) + stop - start + 1 <= self._frame_limit, "frame ceiling exceeded")
            self._partial.extend(data[start:stop])
            if end == -1:
                break
            frame = bytes(self._partial)
            self._partial.clear()
            stop_offset = len(self._raw[name]) - len(data) + end + 1
            receipt = FrameReceipt(stop_offset - len(frame) - 1, stop_offset, wall_ms, mono_ns, self._epoch)
            self._deliver_frame(frame, receipt)
            start = end + 1

    def _write(self):
        req = self._pending
        if req is None or req.written == len(req.raw):
            return
        _require(not self._partial, "incomplete input before send")
        try:
            count = os.write(self._fds["stdin"], memoryview(req.raw)[req.written:])
        except BlockingIOError:
            return
        _require(count > 0, "write made no progress")
        start = req.written
        req.written += count
        _require(self._retain("stdin", req.raw[start:req.written]), "cumulative capture ceiling exceeded")
        if req.number is None and req.written == len(req.raw):
            req.done = True

    def _pump(self):
        while True:
            with self._condition:
                if self._closing or self._first_failure:
                    return
                try:
                    self._guard()
                    self._read("stdout")
                    self._read("stderr")
                    self._write()
                    self._condition.notify_all()
                    ready = self._pump_poll.poll(0)
                    # Yield the lock even with queued input, but service a backlog promptly.
                    delay = min(self._tick, .001) if ready else self._tick
                    end = self._deadline if self._deadline is not None else self._expires
                    delay = min(delay, end - time.monotonic())
                    if delay > 0:
                        self._condition.wait(delay)
                except Exception as exc:
                    # Keep the detecting transition and its failure under one lock.
                    self._fail(exc)
                    return

    def _exchange(self, method, params=None):
        number = None
        obj = {"method": method}
        if params is not None:
            self._last_id += 1
            number = self._last_id
            _require(number <= self._request_limit, "request ceiling exceeded")
            obj.update(id=number, params=params)
        raw = (json.dumps(obj, separators=(",", ":")) + "\n").encode()
        _require(len(raw) <= self._frame_limit, "outgoing frame ceiling exceeded")
        self._guard()
        _require(not self._partial, "incomplete inbound frame")
        self._epoch += 1
        req = self._pending = _Request(method, number, raw)
        self._condition.notify_all()
        while not req.done:
            self._guard()
            self._condition.wait(max(0, self._deadline - time.monotonic()))
        self._guard()
        self._pending = None
        return req.answer

    def _initialize_params(self):
        return {"clientInfo": {"name": "dg18_retained_observer", "version": "1"}}

    def _start_params(self):
        return {"cwd": self._workspace, "approvalPolicy": "never", "sandbox": "read-only"}

    def _operation(self, allocate):
        with self._condition:
            self._guard()
            try:
                _require(not self._busy, "request already outstanding")
                _require(allocate != self._allocated, "request out of sequence")
                _require(not self._partial, "incomplete inbound frame")
                self._busy = True
                self._deadline = min(self._expires, time.monotonic() + self._budget)
                if allocate:
                    self._exchange("initialize", self._initialize_params())
                    self._exchange("initialized")
                    result = self._exchange("thread/start", self._start_params())
                else:
                    result = self._exchange("thread/read", {"threadId": self._identity.thread_id,
                                                            "includeTurns": False})
                self._busy = False
                self._deadline = None
                return result
            except BaseException as exc:
                self._fail(exc)
                raise

    def allocate(self):
        return self._operation(True)

    def read_thread(self):
        return self._operation(False)

    def _current(self, token):
        with self._condition:
            try:
                self._guard()
            except ValueError:
                return False
            try:
                if self._check_poll.poll(0):
                    self._epoch += 1
            except OSError as exc:
                self._fail(exc)
                return False
            return (token is self._latest and token._epoch == self._epoch and not self._partial
                    and not self._busy)

    def snapshot(self):
        with self._condition:
            try:
                self._guard()
            except ValueError:
                pass
            req = self._pending
            send_state = None
            if req:
                send_state = "written" if req.written == len(req.raw) else "writing"
            return dict(pid=self._pid, identity=self._identity, first_failure=self._first_failure,
                        pending=req.method if req else None, partial_bytes=len(self._partial),
                        pending_written=req.written if req else 0, pending_bytes=len(req.raw) if req else 0,
                        capture_scope="observed prefix", eof_seen=dict(self._eof),
                        cleanup_bytes=dict(self._cleanup_bytes),
                        send_state=send_state,
                        awaiting_reply=bool(req and req.number is not None and req.answer is None),
                        awaiting_announcement=bool(req and req.method == "thread/start" and req.announced is None),
                        status_events=self._status_events, epoch=self._epoch,
                        raw={k: bytes(v) for k, v in self._raw.items()}, seen=dict(self._seen),
                        retained_all_seen=sum(self._seen.values()) == self._total,
                        source="UNBOUND", census="UNBOUND", terminal="UNBOUND", completed_turn="UNBOUND",
                        closing=self._closing, cleanup=self._cleanup)

    def _reap(self, deadline, actions, issues):
        watchdog = select.poll()
        watchdog.register(self._pidfd, select.POLLIN)
        for sig, end in ((signal.SIGTERM, (time.monotonic()+deadline)/2), (signal.SIGKILL, deadline)):
            status = self._waitid()
            if status is None:
                try:
                    signal.pidfd_send_signal(self._pidfd, sig)
                    actions.append(sig.name)
                except ProcessLookupError:
                    pass
                watchdog.poll(max(0, math.ceil((end-time.monotonic())*1000)))
                status = self._waitid()
            if status is not None:
                if not actions:
                    with self._condition:
                        self._fail("child exited before release signal")
                rc = status.si_status if status.si_code == os.CLD_EXITED else -status.si_status
                self._process.returncode = rc
                return rc
        issues.append("child reaping unconfirmed")
        return None

    def _collect_tail(self, deadline, issues):
        # Released or failed intervals cannot admit further protocol observations.
        # Bound even a continuously writing inherited endpoint independently of the clock.
        with self._condition:
            for name in ("stdout", "stderr"):
                fd = self._fds[name]
                try:
                    while (not self._eof[name] and self._cleanup_bytes[name] < 65536
                           and time.monotonic() < deadline and not os.get_blocking(fd)):
                        remaining = 65536 - self._cleanup_bytes[name]
                        data = os.read(fd, min(8192, remaining))
                        if not data:
                            self._eof[name] = True
                            break
                        self._cleanup_bytes[name] += len(data)
                        if not self._retain(name, data):
                            self._fail("cumulative capture ceiling exceeded")
                except BlockingIOError:
                    pass
                except OSError as exc:
                    issues.append(f"{name} tail: {type(exc).__name__}")
                if self._cleanup_bytes[name]:
                    issues.append(f"unparsed {name} at release")
                if not self._eof[name]:
                    issues.append(f"{name} tail completeness unknown")

    def close(self):
        with self._close_lock:
            if self._cleanup is not None:
                return self._cleanup
            deadline = time.monotonic() + self._stop_budget
            issues, actions = [], []
            with self._condition:
                try:
                    self._guard()
                except ValueError:
                    pass
                if self._busy or self._partial:
                    self._fail("closed with outstanding work")
                self._closing = True
                self._epoch += 1
                self._condition.notify_all()
            self._reader.join(max(0, deadline - time.monotonic()) / 4)
            if self._reader.is_alive():
                issues.append("reader stop unconfirmed")
            rc = None
            try:
                rc = self._reap(deadline, actions, issues)
            except (OSError, ValueError) as exc:
                issues.append(f"child cleanup: {type(exc).__name__}")
            self._collect_tail(deadline, issues)
            for name, pipe in self._pipes.items():
                try:
                    if not pipe.closed:
                        if pipe.fileno() == self._original_fds[name] and _pipe_key(pipe.fileno()) == self._keys[name]:
                            pipe.close()
                        else:
                            issues.append(f"{name} descriptor replaced")
                except (ValueError, OSError) as exc:
                    issues.append(f"{name} cleanup: {type(exc).__name__}")
            for fd in (*self._fds.values(), self._pidfd):
                try:
                    os.close(fd)
                except OSError as exc:
                    issues.append(f"descriptor cleanup: {type(exc).__name__}")
            with self._condition:
                if issues:
                    self._fail(issues[0])
                self._cleanup = Cleanup(rc is not None, rc, tuple(actions), tuple(issues))
                return self._cleanup
