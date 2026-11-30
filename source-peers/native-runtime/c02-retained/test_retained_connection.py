"""Synthetic transport controls. The child only transcribes and emits test bytes."""
import concurrent.futures
import fcntl
import json
import os
import select
import socket
import subprocess
import sys
import threading
import time
import unittest
from unittest.mock import Mock, patch

try:
    from retained_connection import RetainedConnection
except ModuleNotFoundError as exc:
    if exc.name != "retained_connection":
        raise
    RetainedConnection = None


CHILD = """
import json, os, signal, socket, sys
control = socket.socket(fileno=int(sys.argv[1])).makefile('rwb', buffering=0)
for line in control:
    action, data = json.loads(line)
    if action == 'read':
        data = sys.stdin.buffer.readline().hex()
    elif action in ('stdout', 'stderr'):
        os.write(1 if action == 'stdout' else 2, bytes.fromhex(data))
    elif action == 'eof':
        os.close(1)
    elif action == 'disconnect':
        os.close(data)
    elif action in ('redirect', 'reverse'):
        alias = os.dup(data)
        if action == 'reverse':
            mode = os.O_WRONLY if data == 0 else os.O_RDONLY
            replacement = os.open(f'/proc/self/fd/{data}', mode | os.O_NONBLOCK)
        else:
            replacement = os.open('/dev/null', os.O_RDWR)
        os.dup2(replacement, data)
        os.close(replacement)
    elif action == 'exit':
        control.write((json.dumps(data) + '\\n').encode())
        os._exit(data)
    elif action == 'ignore-term':
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    control.write((json.dumps(data) + '\\n').encode())
"""


def wire(obj):
    return (json.dumps(obj, separators=(",", ":")) + "\n").encode()


def thread(**changes):
    obj = dict(id="thread-A", sessionId="session-B", cwd="/synthetic",
               cliVersion="1", modelProvider="synthetic", preview="", projectId=None,
               createdAt=1, updatedAt=2, ephemeral=False, source="cli",
               status={"type": "idle"}, turns=[])
    obj.update(changes)
    return obj


class Peer:
    def __init__(self, case, *, workspace='/synthetic', pipe_size=None, **limits):
        case.assertIsNotNone(RetainedConnection, "the retained interval must be available for adoption")
        self.case = case
        ctrl, child = socket.socketpair()
        try:
            self.p = subprocess.Popen([sys.executable, "-I", "-c", CHILD, str(child.fileno())],
                                      pass_fds=(child.fileno(),), stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        finally:
            child.close()
        self.original = (self.p.stdin, self.p.stdout, self.p.stderr)
        ctrl.settimeout(3)
        self.control = ctrl.makefile("rwb", buffering=0)
        ctrl.close()
        case.addCleanup(self.dispose)
        if pipe_size is not None:
            fcntl.fcntl(self.p.stdin.fileno(), fcntl.F_SETPIPE_SZ, pipe_size)
        self.conn = RetainedConnection(self.p, workspace, **limits)
        self.pool = concurrent.futures.ThreadPoolExecutor(1)

    def dispose(self):
        if hasattr(self, "conn"):
            self.conn.close()
        self.control.close()
        if self.p.poll() is None:
            self.p.kill()
        self.p.wait(timeout=2)
        for stream in self.original:
            stream.close()
        if hasattr(self, "pool"):
            self.pool.shutdown()

    def command(self, action, data=""):
        self.control.write(wire([action, data]))
        return json.loads(self.control.readline())

    def emit(self, data, stream="stdout"):
        self.command(stream, data.hex())

    def receive(self):
        return json.loads(bytes.fromhex(self.command("read")))

    def call(self, operation):
        return self.pool.submit(operation)

    def allocation_frames(self, t):
        result = self.call(self.conn.allocate)
        self.case.assertEqual(self.receive(), {"id": 1, "method": "initialize", "params": {
            "clientInfo": {"name": "dg18_retained_observer", "version": "1"}}})
        self.emit(wire({"id": 1, "result": {"codexHome": "/synthetic/home", "platformOs": "linux",
                                            "platformFamily": "unix", "userAgent": "synthetic"}}))
        self.case.assertEqual(self.receive(), {"method": "initialized"})
        self.case.assertEqual(self.receive(), {"id": 2, "method": "thread/start", "params": {
            "cwd": "/synthetic", "approvalPolicy": "never", "sandbox": "read-only"}})
        notice = wire({"method": "thread/started", "params": {"thread": t}})
        reply = wire({"id": 2, "result": {"thread": t, "cwd": "/synthetic", "model": "synthetic",
                     "modelProvider": "synthetic", "approvalPolicy": "never",
                     "approvalsReviewer": "user", "sandbox": {"type": "readOnly"}}})
        return result, notice, reply

    def start(self, t, *, reply_first=False):
        result, notice, reply = self.allocation_frames(t)
        self.emit(reply if reply_first else notice)
        return result, notice if reply_first else reply

    def allocated(self, t=None):
        result, last = self.start(thread() if t is None else t)
        self.emit(last)
        return result.result(3)

    def begin_read(self, request_id=3):
        result = self.call(self.conn.read_thread)
        self.case.assertEqual(self.receive(), {"id": request_id, "method": "thread/read",
                              "params": {"threadId": "thread-A", "includeTurns": False}})
        return result

    def observe(self, t=None, request_id=3):
        result = self.begin_read(request_id)
        self.emit(wire({"id": request_id, "result": {"thread": thread() if t is None else t}}))
        return result.result(3)

    def until(self, predicate):
        end = time.monotonic() + 2
        while time.monotonic() < end:
            now = self.conn.snapshot()
            if predicate(now):
                return now
            time.sleep(.002)
        self.case.fail(f"condition absent at deadline: {self.conn.snapshot()!r}")


class RetainedTests(unittest.TestCase):
    def test_allocation_keeps_original_child_for_later_read_and_final_release(self):
        for path, expected in [({}, "absent"), ({"path": None}, "null"), ({"path": "/p"}, "string")]:
            with self.subTest(path=path):
                peer = Peer(self)
                t = thread(**path)
                allocated = peer.allocated(t)
                self.assertEqual((allocated.thread_id, allocated.session_id), ("thread-A", "session-B"))
                self.assertEqual((allocated.path_state, allocated.path), (expected, path.get("path")))
                self.assertIsNone(peer.p.poll())
                self.assertTrue(all(not pipe.closed for pipe in peer.original))
                token = peer.observe(t)
                self.assertTrue(token.current())
                state = peer.conn.snapshot()
                self.assertEqual(state["pid"], peer.p.pid)
                self.assertEqual(state["source"], "UNBOUND")
                self.assertEqual(state["completed_turn"], "UNBOUND")
                self.assertEqual(state["census"], "UNBOUND")
                self.assertEqual(state["terminal"], "UNBOUND")
                self.assertIn(b'"includeTurns":false', state["raw"]["stdin"])
                release = peer.conn.close()
                self.assertEqual(release, peer.conn.close())
                self.assertTrue(release.reaped)
                self.assertIsNotNone(peer.p.returncode)
                self.assertTrue(all(pipe.closed for pipe in peer.original))
                self.assertFalse(token.current())

    def test_both_allocation_observations_required_even_if_reply_arrives_first(self):
        peer = Peer(self)
        result, notice = peer.start(thread(), reply_first=True)
        state = peer.until(lambda s: s["awaiting_announcement"] and not s["awaiting_reply"])
        self.assertEqual(state["pending"], "thread/start")
        self.assertFalse(result.done())
        peer.emit(notice)
        self.assertEqual(result.result(3).session_id, "session-B")

    def test_read_refuses_changed_thread_session_path_or_workspace(self):
        for change in ({"sessionId": "thread-A"}, {"id": "session-B"}, {"path": None},
                       {"path": "relative"}, {"cwd": "/different"}):
            with self.subTest(change=change):
                peer = Peer(self)
                peer.allocated()
                with self.assertRaises(ValueError):
                    peer.observe(thread(**change))
                self.assertIsNotNone(peer.conn.snapshot()["first_failure"])

    def test_partial_first_byte_permanently_cancels_before_parsing(self):
        peer = Peer(self)
        peer.allocated()
        old = peer.observe()
        # Unfinished UTF-8, no delimiter. The observer must see it immediately.
        peer.emit(b'{"method":"\xc3')
        state = peer.until(lambda s: s["partial_bytes"] > 0)
        self.assertIsNone(state["first_failure"])
        self.assertFalse(old.current())
        self.assertTrue(state["raw"]["stdout"].endswith(b'{"method":"\xc3'))
        peer.emit(b'("}\n')
        self.assertIsNotNone(peer.until(lambda s: s["first_failure"])["first_failure"])
        self.assertFalse(old.current())

    def test_status_input_and_new_send_cancel_each_read_token(self):
        peer = Peer(self)
        peer.allocated()
        old = peer.observe()
        event = wire({"method": "thread/status/changed", "params": {
            "threadId": "thread-A", "status": {"type": "idle"}}})
        peer.emit(event)
        peer.until(lambda s: s["raw"]["stdout"].endswith(event))
        self.assertFalse(old.current())
        newer = peer.observe(request_id=4)
        pending = peer.begin_read(5)
        self.assertFalse(newer.current())
        self.assertEqual(peer.conn.snapshot()["pending"], "thread/read")
        peer.emit(wire({"id": 5, "result": {"thread": thread()}}))
        self.assertTrue(pending.result(3).current())
        self.assertFalse(old.current())

    def test_refused_frames_preserve_original_bytes_and_first_failure(self):
        for bad in (b'{"id":1,"id":1,"result":{}}\n', b'{"id":1,"result":{"x":NaN}}\n',
                    b'{"id":1,"result":{"x":1e999}}\n', b'\xff\n', b'[]\n',
                    b'{"id":true,"result":{}}\n', b'{"id":2,"result":{}}\n',
                    b'{"id":1,"method":"question","params":{}}\n',
                    b'{"id":1,"result":{},"error":null}\n', b'{"method":"unknown"}\n',
                    b'{"id":1,"result":{}}\r\n', b'X' * 530):
            with self.subTest(bad=bad[:60]):
                peer = Peer(self, frame_limit=512)
                pending = peer.call(peer.conn.allocate)
                peer.receive()
                peer.emit(bad)
                with self.assertRaises(ValueError):
                    pending.result(3)
                state = peer.conn.snapshot()
                self.assertEqual(state["raw"]["stdout"], bad)
                self.assertTrue(state["first_failure"])
                peer.conn.close()
                self.assertEqual(peer.conn.snapshot()["first_failure"], state["first_failure"])

    def test_duplicate_reply_is_refused_after_a_successful_read(self):
        peer = Peer(self)
        peer.allocated()
        old = peer.observe()
        peer.emit(wire({"id": 3, "result": {"thread": thread()}}))
        peer.until(lambda s: s["first_failure"])
        self.assertFalse(old.current())

    def test_diagnostic_bytes_are_preserved(self):
        peer = Peer(self)
        peer.allocated()
        old = peer.observe()
        data = b"late diagnostic"
        peer.emit(data, "stderr")
        state = peer.until(lambda s: s["first_failure"])
        self.assertEqual(state["first_failure"], "diagnostic bytes observed")
        self.assertEqual(state["raw"]["stderr"], data)
        self.assertFalse(old.current())

    def test_partial_stdout_is_preserved_across_endpoint_loss(self):
        for observed in (False, True):
            with self.subTest(observed_before_close=observed):
                peer = Peer(self)
                peer.allocated()
                old = peer.observe()
                prefix = peer.conn.snapshot()["raw"]["stdout"]
                data = b'{"id":'
                if observed:
                    peer.emit(data)
                    peer.until(lambda s: s["partial_bytes"] == len(data))
                with peer.conn._condition:
                    if not observed:
                        peer.emit(data)
                    peer.command("eof")
                state = peer.until(lambda s: s["first_failure"])
                self.assertEqual(state["first_failure"], "child stdout endpoint unavailable")
                self.assertEqual(state["raw"]["stdout"], prefix + (data if observed else b""))
                self.assertEqual(state["partial_bytes"], len(data) if observed else 0)
                self.assertFalse(state["eof_seen"]["stdout"])
                self.assertFalse(old.current())
                self.assertTrue(peer.conn.close().reaped)
                final = peer.conn.snapshot()
                self.assertEqual(final["first_failure"], state["first_failure"])
                self.assertEqual(final["raw"]["stdout"], prefix + data)
                self.assertEqual(final["cleanup_bytes"]["stdout"], 0 if observed else len(data))
                self.assertTrue(final["eof_seen"]["stdout"])

    def test_read_detects_partial_eof_after_successful_peer_check(self):
        peer = Peer(self)
        peer.allocated()
        old = peer.observe()
        data = b'{"id":'
        peer.emit(data)
        peer.until(lambda s: s["partial_bytes"] == len(data))
        verify = peer.conn._verify_peer

        def close_after_reader_check():
            verify()
            if threading.current_thread() is peer.conn._reader:
                peer.command("eof")

        with patch.object(peer.conn, "_verify_peer", close_after_reader_check):
            state = peer.until(lambda s: s["first_failure"])
        self.assertEqual(state["first_failure"], "partial EOF")
        self.assertEqual(state["partial_bytes"], len(data))
        self.assertTrue(state["raw"]["stdout"].endswith(data))
        self.assertTrue(state["eof_seen"]["stdout"])
        self.assertFalse(old.current())

    def test_capture_ceiling_reports_unretained_bytes(self):
        peer = Peer(self, capture_limit=32)
        data = b"x" * 80
        peer.emit(data, "stderr")
        state = peer.until(lambda s: s["first_failure"])
        self.assertEqual(state["raw"]["stderr"], data[:32])
        self.assertEqual(state["seen"]["stderr"], 80)
        self.assertFalse(state["retained_all_seen"])

    def test_stalled_request_deadline_and_forced_cleanup_are_bounded(self):
        peer = Peer(self, request_seconds=.3, cleanup_seconds=1)
        peer.command("ignore-term")
        pending = peer.call(peer.conn.allocate)
        peer.receive()
        with self.assertRaisesRegex(ValueError, "deadline"):
            pending.result(2)
        first = peer.conn.snapshot()["first_failure"]
        started = time.monotonic()
        record = peer.conn.close()
        self.assertLess(time.monotonic() - started, 2)
        self.assertTrue(record.reaped)
        self.assertEqual(record.returncode, -9)
        self.assertEqual(first, peer.conn.snapshot()["first_failure"])

    def test_second_owner_cannot_adopt_live_streams(self):
        peer = Peer(self)
        with self.assertRaisesRegex(ValueError, "adopt"):
            duplicate = RetainedConnection(peer.p, "/synthetic")
            self.addCleanup(duplicate.close)
        peer.allocated()

    def test_lifetime_expires_even_without_another_rpc(self):
        peer = Peer(self, lifetime_seconds=.6)
        peer.allocated()
        token = peer.observe()
        self.assertTrue(token.current())
        state = peer.until(lambda s: s["first_failure"])
        self.assertIn("deadline", state["first_failure"])
        self.assertFalse(token.current())

    def test_reply_then_partial_bytes_in_one_write_cannot_give_current_token(self):
        peer = Peer(self)
        peer.allocated()
        result = peer.begin_read()
        peer.emit(wire({"id": 3, "result": {"thread": thread()}}) + b'{')
        self.assertFalse(result.result(3).current())
        self.assertEqual(peer.conn.snapshot()["partial_bytes"], 1)

    def test_blocked_pipe_write_stops_at_deadline_and_retains_only_sent_bytes(self):
        peer = Peer(self, workspace="/" + "s"*4050, pipe_size=4096, request_seconds=.4)
        result = peer.call(peer.conn.allocate)
        peer.receive()
        peer.emit(wire({"id": 1, "result": {"codexHome": "/synthetic/home", "platformOs": "linux",
                                           "platformFamily": "unix", "userAgent": "synthetic"}}))
        with self.assertRaisesRegex(ValueError, "deadline"):
            result.result(2)
        state = peer.conn.snapshot()
        self.assertEqual(state["pending"], "thread/start")
        self.assertGreater(state["pending_written"], 0)
        self.assertLess(state["pending_written"], state["pending_bytes"])
        self.assertFalse(state["raw"]["stdin"].endswith(b"\n"))

    def test_request_limit_cancels_before_next_request_reaches_stdin(self):
        peer = Peer(self, request_limit=3)
        peer.allocated()
        token = peer.observe()
        before = peer.conn.snapshot()["raw"]["stdin"]
        with self.assertRaisesRegex(ValueError, "ceiling"):
            peer.conn.read_thread()
        self.assertFalse(token.current())
        self.assertEqual(before, peer.conn.snapshot()["raw"]["stdin"])

    def test_bad_envelopes_cannot_hide_an_otherwise_valid_read_reply(self):
        good = wire({"id": 3, "result": {"thread": thread()}})
        for altered in (good.replace(b'"id":3', b'"id":3,"id":3'),
                        good.replace(b'"id":3', b'"id":3,"extra":true'),
                        good.replace(b'"id":3', b'"id":3,"jsonrpc":"1.0"'),
                        good.replace(b'"id":3', b'"method":"thread/read","id":3'),
                        good.replace(b'"createdAt":1', b'"createdAt":1e999'),
                        good.replace(b'"id":3', b'"id":true'), good[:-1] + b'\r\n'):
            with self.subTest(frame=altered[:70]):
                peer = Peer(self)
                peer.allocated()
                request = peer.begin_read()
                peer.emit(altered)
                with self.assertRaises(ValueError):
                    request.result(2)
                self.assertTrue(peer.conn.snapshot()["raw"]["stdout"].endswith(altered))

    def test_cleanup_preserves_unparsed_tail_after_first_refusal(self):
        peer = Peer(self)
        peer.emit(b"invalid\n")
        first = peer.until(lambda s: s["first_failure"])["first_failure"]
        peer.emit(b"later stdout")
        peer.emit(b"later stderr", "stderr")
        release = peer.conn.close()
        state = peer.conn.snapshot()
        self.assertTrue(release.reaped)
        self.assertEqual(state["first_failure"], first)
        self.assertEqual(state["raw"]["stdout"], b"invalid\nlater stdout")
        self.assertEqual(state["raw"]["stderr"], b"later stderr")
        self.assertEqual(state["cleanup_bytes"], {"stdout": 12, "stderr": 12})
        self.assertEqual(state["eof_seen"], {"stdout": True, "stderr": True})

    def test_same_public_descriptor_number_rebound_to_foreign_pipe_is_refused(self):
        peer, other = Peer(self), Peer(self)
        peer.allocated()
        token = peer.observe()
        fd = peer.p.stdout.fileno()
        saved = os.dup(fd)
        try:
            os.dup2(other.p.stdout.fileno(), fd)
            self.assertFalse(token.current())
            record = peer.conn.close()
            self.assertTrue(record.reaped)
            self.assertTrue(record.uncertainties)
            os.fstat(fd)  # release must leave this replacement descriptor alone
            other.allocated()
        finally:
            os.dup2(saved, fd)
            os.close(saved)

    def test_peer_disconnect_or_redirection_revokes_token_and_survives_close(self):
        for action, fd in (("disconnect", 0), ("redirect", 0), ("redirect", 1),
                           ("redirect", 2), ("reverse", 0), ("reverse", 1)):
            with self.subTest(action=action, fd=fd):
                peer = Peer(self)
                peer.allocated()
                token = peer.observe()
                self.assertTrue(token.current())
                peer.command(action, fd)
                self.assertFalse(token.current())
                first = peer.conn.snapshot()["first_failure"]
                self.assertTrue(first)
                self.assertTrue(peer.conn.close().reaped)
                self.assertEqual(first, peer.conn.snapshot()["first_failure"])
                self.assertFalse(token.current())

    def test_replacement_is_refused_without_following_child_descriptor_links(self):
        peer = Peer(self)
        peer.allocated()
        token = peer.observe()
        self.assertTrue(token.current())
        real_stat = os.stat
        descriptor_paths = {f"/proc/{peer.p.pid}/fd/{n}" for n in (0, 1, 2)}
        followed = []

        def reject_following_stat(path, *args, **kwargs):
            if path in descriptor_paths and kwargs.get("follow_symlinks", True):
                followed.append(path)
                if path == f"/proc/{peer.p.pid}/fd/1":
                    raise OSError("test boundary: replacement metadata unavailable")
            return real_stat(path, *args, **kwargs)

        # Hold the pump until the real child acknowledges redirection. Only the
        # disallowed lookup is intercepted, so the sampled identity/refusal is real.
        with patch.object(os, "stat", reject_following_stat):
            with peer.conn._condition:
                peer.command("redirect", 1)
                self.assertFalse(token.current())
            first = peer.conn.snapshot()["first_failure"]
            self.assertTrue(peer.conn.close().reaped)
        self.assertEqual(followed, [])
        self.assertIn("stdout", first)
        self.assertEqual(peer.conn.snapshot()["first_failure"], first)

    def test_unsolicited_stdin_disconnect_is_seen_by_idle_reader(self):
        peer = Peer(self)
        peer.allocated()
        token = peer.observe()
        # Wait for the pump's own notification without calling snapshot/current,
        # which could otherwise detect the disconnect on behalf of the reader.
        peer.command("disconnect", 0)
        with peer.conn._condition:
            self.assertTrue(peer.conn._condition.wait_for(lambda: peer.conn._first_failure, 1))
        self.assertFalse(token.current())

    def test_pump_commits_parse_failure_before_colliding_operation_can_enter(self):
        peer = Peer(self)
        pending = peer.call(peer.conn.allocate)
        peer.receive()
        colliding_result = []
        answered = threading.Event()
        original_exit = threading.Condition.__exit__

        def interleave(condition, *args):
            result = original_exit(condition, *args)
            if (condition is peer.conn._condition and threading.current_thread() is peer.conn._reader
                    and not answered.is_set() and peer.conn._seen["stdout"]):
                answered.set()
                try:
                    peer.conn.read_thread()
                except ValueError as exc:
                    colliding_result.append(str(exc))
            return result

        # Impose only scheduling: operate immediately after the real pump unlocks
        # having consumed invalid bytes. Both operations use the actual connection.
        with patch.object(threading.Condition, "__exit__", interleave):
            peer.emit(b"bad\n")
            with self.assertRaisesRegex(ValueError, "Expecting value"):
                pending.result(2)
            self.assertTrue(answered.wait(1))
            peer.conn.close()
        self.assertIn("Expecting value", peer.conn.snapshot()["first_failure"])
        self.assertEqual(colliding_result, [peer.conn.snapshot()["first_failure"]])

    def test_worker_poll_failure_precedes_contending_operation(self):
        peer = Peer(self)
        conn = peer.conn
        pending = peer.call(conn.allocate)
        sent = bytes.fromhex(peer.command("read"))
        self.assertEqual(json.loads(sent)["method"], "initialize")
        marker = "injected worker poll failure"
        fault, contend, finished = threading.Event(), threading.Event(), threading.Event()
        enter, leave = threading.Condition.__enter__, threading.Condition.__exit__
        real_poll = conn._pump_poll.poll

        def poll(timeout):
            if threading.current_thread() is conn._reader and not fault.is_set():
                fault.set()
                raise OSError(marker)
            return real_poll(timeout)

        def reader_boundary(condition):
            return (condition is conn._condition and threading.current_thread() is conn._reader
                    and fault.is_set())

        def at_enter(condition):
            if reader_boundary(condition):
                # Old reader must reacquire after detecting the error outside the lock.
                contend.set()
                if not finished.wait(2):
                    raise AssertionError("contending operation missed the entry gate")
            return enter(condition)

        def at_exit(condition, *args):
            result = leave(condition, *args)
            if reader_boundary(condition):
                # Corrected reader has already committed the error before this unlock.
                contend.set()
            return result

        with patch.object(threading.Condition, "__enter__", at_enter), \
             patch.object(threading.Condition, "__exit__", at_exit), \
             patch.object(conn, "_pump_poll", Mock(poll=poll)):
            try:
                self.assertTrue(contend.wait(2))
                with self.assertRaises(ValueError) as contender:
                    conn.read_thread()
            finally:
                finished.set()
                contend.set()
            with self.assertRaises(ValueError) as waiter:
                pending.result(2)
        self.assertEqual((str(contender.exception), str(waiter.exception)), (marker, marker))
        self.check_failed_release(peer, marker, sent)

    def check_failed_release(self, peer, marker, sent):
        self.assertEqual(peer.conn.snapshot()["first_failure"], marker)
        with self.assertRaisesRegex(ValueError, marker):
            peer.conn.read_thread()
        record = peer.conn.close()
        self.assertTrue(record.reaped)
        self.assertEqual(record, peer.conn.close())
        state = peer.conn.snapshot()
        self.assertEqual((state["first_failure"], state["raw"]["stdin"]), (marker, sent))

    def test_current_probe_error_permanently_revokes_observation(self):
        peer = Peer(self)
        peer.allocated()
        token = peer.observe()
        self.assertTrue(token.current())
        conn = peer.conn
        sent = conn.snapshot()["raw"]["stdin"]
        caller, calls = threading.current_thread(), []
        marker = "injected public readiness poll failure"
        real_poll = conn._check_poll.poll

        def poll(timeout):
            if threading.current_thread() is caller:
                calls.append(timeout)
                if len(calls) == 2:
                    raise OSError(marker)
            return real_poll(timeout)

        with patch.object(conn, "_check_poll", Mock(poll=poll)):
            try:
                first = token.current()
            except OSError as exc:
                first = str(exc)
        self.assertEqual(calls, [0, 0])  # guard delegated, readiness probe faulted
        self.assertEqual((first, token.current()), (False, False))
        self.check_failed_release(peer, marker, sent)
        self.assertFalse(token.current())

    def test_registration_wakes_idle_reader_to_write_exact_request(self):
        self.check_request_wakes_idle_reader(wait_error=False)

    def test_reader_wait_error_wakes_request_and_survives_cleanup(self):
        self.check_request_wakes_idle_reader(wait_error=True)

    def check_request_wakes_idle_reader(self, wait_error):
        peer = Peer(self)
        peer.allocated()
        conn = peer.conn
        condition = conn._condition
        sent = conn.snapshot()["raw"]["stdin"]
        real_wait, real_notify = condition.wait, condition.notify_all
        waiting = threading.Event()
        delays, notified, woke = [], [], []
        marker = "injected reader wait failure"

        def wait(timeout):
            if threading.current_thread() is conn._reader and not waiting.is_set():
                delays.append(timeout)
                waiting.set()
                # Stretch only this wait so a tick cannot masquerade as notification.
                woke.append(real_wait(2))
                if wait_error:
                    raise OSError(marker)
                return woke[-1]
            return real_wait(timeout)

        def notify():
            if (waiting.is_set() and threading.current_thread() is not conn._reader
                    and conn._pending is not None and conn._pending.written == 0):
                notified.append(conn._pending.method)
            real_notify()

        with patch.object(condition, "wait", wait), patch.object(condition, "notify_all", notify):
            self.assertTrue(waiting.wait(2))
            request = peer.call(conn.read_thread)
            if wait_error:
                with self.assertRaisesRegex(ValueError, marker):
                    request.result(2)
            else:
                expected = wire({"method": "thread/read", "id": 3,
                                 "params": {"threadId": "thread-A", "includeTurns": False}})
                self.assertEqual(bytes.fromhex(peer.command("read")), expected)
                peer.emit(wire({"id": 3, "result": {"thread": thread()}}))
                self.assertTrue(request.result(2).current())
        self.assertEqual(notified, ["thread/read"])
        self.assertEqual(woke, [True])
        self.assertGreater(delays[0], 0)
        self.assertLessEqual(delays[0], conn._tick)
        if wait_error:
            # A real, unparsed release tail must not displace the active wait failure.
            peer.emit(b"later diagnostic", "stderr")
            self.check_failed_release(peer, marker, sent)
            self.assertIn("unparsed stderr at release", conn.close().uncertainties)
        else:
            self.assertTrue(conn.close().reaped)

    def test_backlog_yields_to_close_between_bounded_reads(self):
        peer = Peer(self)
        conn = peer.conn
        real_read, real_wait = os.read, conn._condition.wait
        payload = b" " * 512
        waiting = threading.Event()
        delays, woke = [], []

        def short_read(fd, count):
            if fd == conn._fds["stdout"] and threading.current_thread() is conn._reader:
                count = min(count, 32)
            return real_read(fd, count)

        def wait(timeout):
            if (threading.current_thread() is conn._reader and not waiting.is_set()
                    and 0 < conn._seen["stdout"] < len(payload)):
                delays.append(timeout)
                waiting.set()
                woke.append(real_wait(2))  # allow close to acquire deterministically
                return woke[-1]
            return real_wait(timeout)

        with patch.object(os, "read", short_read), patch.object(conn._condition, "wait", wait):
            peer.emit(payload)
            self.assertTrue(waiting.wait(2))
            record = conn.close()
        self.assertTrue(record.reaped)
        self.assertEqual(woke, [True])
        self.assertGreater(delays[0], 0)
        self.assertLessEqual(delays[0], .001)
        state = conn.snapshot()
        self.assertEqual(state["partial_bytes"], 32)
        self.assertEqual(state["cleanup_bytes"]["stdout"], len(payload) - 32)
        self.assertEqual(state["raw"]["stdout"], payload)
        self.assertEqual(state["first_failure"], "closed with outstanding work")

    def test_release_detects_exit_before_issuing_its_own_signal(self):
        for action in ("exit", "disconnect"):
            with self.subTest(action=action):
                self.check_release_before_pump(action)

    def check_release_before_pump(self, action):
        peer = Peer(self)
        peer.allocated()
        parked, resume = threading.Event(), threading.Event()
        real_join = peer.conn._reader.join

        enter = threading.Condition.__enter__
        timed_out = threading.Event()

        def park_before_enter(condition):
            if condition is peer.conn._condition and threading.current_thread() is peer.conn._reader:
                parked.set()
                if not resume.wait(2):
                    timed_out.set()
            return enter(condition)

        def resume_for_join(timeout):
            resume.set()
            real_join(timeout)

        pidfd = os.pidfd_open(peer.p.pid)
        try:
            with patch.object(threading.Condition, "__enter__", park_before_enter), \
                 patch.object(peer.conn._reader, "join", resume_for_join):
                self.assertTrue(parked.wait(1))
                peer.command(action, 17 if action == "exit" else 0)
                if action == "exit":
                    exited = select.poll()
                    exited.register(pidfd, select.POLLIN)
                    self.assertTrue(exited.poll(1000))
                record = peer.conn.close()
        finally:
            resume.set()
            os.close(pidfd)
        self.assertFalse(timed_out.is_set())
        if action == "exit":
            self.assertEqual((record.actions, record.returncode), ((), 17))
            self.assertIn("exited", peer.conn.snapshot()["first_failure"] or "")
        else:
            self.assertTrue(record.reaped)
            self.assertIn("stdin", peer.conn.snapshot()["first_failure"] or "")

    def test_allocation_reports_reply_and_announcement_independently(self):
        for reply_first in (True, False):
            with self.subTest(reply_first=reply_first):
                peer = Peer(self)
                result, notice, reply = peer.allocation_frames(thread())
                state = peer.conn.snapshot()
                self.assertEqual(state["pending_written"], state["pending_bytes"])
                self.assertTrue(state["awaiting_announcement"])
                self.assertTrue(state["awaiting_reply"])
                self.assertEqual(state["send_state"], "written")
                first = reply if reply_first else notice
                peer.emit(first)
                state = peer.until(lambda s: s["raw"]["stdout"].endswith(first))
                self.assertEqual(state["awaiting_announcement"], reply_first)
                self.assertEqual(state["awaiting_reply"], not reply_first)
                self.assertFalse(result.done())
                peer.emit(notice if reply_first else reply)
                self.assertEqual(result.result(2).thread_id, "thread-A")
                state = peer.conn.snapshot()
                self.assertFalse(state["awaiting_reply"])
                self.assertFalse(state["awaiting_announcement"])

    def test_short_read_then_continued_tail_never_exceeds_release_allowance(self):
        peer = Peer(self)
        peer.emit(b"bad\n")
        first = peer.until(lambda s: s["first_failure"])["first_failure"]
        alias = os.open(f"/proc/{peer.p.pid}/fd/1", os.O_WRONLY | os.O_NONBLOCK)
        read = os.read
        target = peer.conn._fds["stdout"]

        def refill_after_real_read(fd, count):
            data = read(fd, count)
            if fd == target and data:
                os.write(alias, b"x" * 8192)
            return data

        try:
            os.write(alias, b"x")
            with patch.object(os, "read", refill_after_real_read):
                peer.conn.close()
        finally:
            os.close(alias)
        state = peer.conn.snapshot()
        self.assertEqual(state["cleanup_bytes"]["stdout"], 65536)
        self.assertFalse(state["eof_seen"]["stdout"])
        self.assertEqual(state["first_failure"], first)

    def test_pipe_replacement_does_not_close_foreign_pipe(self):
        peer = Peer(self)
        other = Peer(self)
        peer.allocated()
        old = peer.observe()
        peer.p.stdout = other.p.stdout
        try:
            self.assertFalse(old.current())
            self.assertTrue(peer.conn.snapshot()["first_failure"])
            self.assertTrue(peer.conn.close().reaped)
            self.assertFalse(other.p.stdout.closed)
            self.assertIsNone(other.p.poll())
            other.allocated()
        finally:
            peer.p.stdout = peer.original[1]

    def test_mutated_popen_pid_never_signals_or_reaps_other_child(self):
        peer = Peer(self)
        other = Peer(self)
        peer.allocated()
        old = peer.observe()
        pid = peer.p.pid
        peer.p.pid = other.p.pid
        try:
            self.assertFalse(old.current())
            self.assertTrue(peer.conn.close().reaped)
            self.assertIsNone(other.p.poll())
            other.allocated()
        finally:
            peer.p.pid = pid


if __name__ == "__main__":
    unittest.main()
