"""Producer metadata controls over the existing inert child's original pipes."""
import json
import os
import unittest
from unittest.mock import patch

import test_retained_connection as harness
from producer_metadata_connection import ProducerMetadataConnection
from retained_connection import Observation, ThreadIdentity

CWD = "/synthetic"
THREAD = "0195a5b3-0bdf-703c-a565-a75a9c19c63d"
SESSION = "01957fe2-09ac-77a1-888c-f87d1ee9c565"
INIT = {"id": 1, "result": {"codexHome": "/synthetic/home", "platformOs": "linux",
                            "platformFamily": "unix", "userAgent": "synthetic"}}
START = {"id": 2, "method": "thread/start",
         "params": {"cwd": CWD, "approvalPolicy": "never", "sandbox": "read-only"}}
WIRE = harness.wire


def startup():
    return dict(id=THREAD, sessionId=SESSION, path=None, cwd=CWD, ephemeral=False,
                status={"type": "idle"}, turns=[], source="cli", threadSource="user",
                forkedFromId=None, attachedToThreadId=None, parentThreadId=None,
                agentNickname=None, agentRole=None, canAcceptDirectInput=True,
                environments=[dict(environmentId="env-1", cwd=CWD, runtimeWorkspaceRoots=[CWD])],
                extra=None, model="model-1", modelProvider="provider-1", reasoningEffort="medium",
                historyMode="legacy", cliVersion="0.1.0", projectId=None, originator="cli",
                daybreakEnabled=None, preview="", createdAt=100, updatedAt=100, recencyAt=100,
                section=None, sectionEnteredAt=None, gitInfo=None, name=None)


def allocation(t):
    return dict(thread=t, cwd=CWD, model=t["model"], modelProvider=t["modelProvider"],
                approvalPolicy="never", approvalsReviewer="user",
                sandbox={"type": "readOnly", "networkAccess": False}, serviceTier=None,
                disabledPluginIds=["disabled-1"], instructionSources=["/outside/instructions"],
                runtimeWorkspaceRoots=[CWD], activePermissionProfile={"id": ":read-only", "extends": None},
                reasoningEffort=t["reasoningEffort"], multiAgentMode="explicitRequestOnly")


def announcement(t):
    return {"method": "thread/started", "params": {"thread": t}}


def status():
    return {"method": "thread/status/changed", "params": {"threadId": THREAD, "status": {"type": "idle"}}}


def read_reply(t, read_state=None, number=3):
    return {"id": number, "result": {"thread": t, "readState": read_state}}


class Peer(harness.Peer):
    def __init__(self, case):
        with patch.object(harness, "RetainedConnection", ProducerMetadataConnection):
            super().__init__(case)
        self.emitted = bytearray()
        self.requests = []

    def emit(self, data):
        self.emitted.extend(data)
        super().emit(data)

    def expect(self, obj):
        actual = self.receive()
        self.case.assertEqual(actual, obj)
        self.requests.append(actual)

    def begin(self):
        pending = self.call(self.conn.allocate)
        self.expect({"id": 1, "method": "initialize", "params": {
            "clientInfo": {"name": "dg18_retained_observer", "version": "1"}}})
        self.emit(WIRE(INIT))
        self.expect({"method": "initialized"})
        self.expect(START)
        return pending

    def join(self, t):
        pending = self.begin()
        self.emit(WIRE({"id": 2, "result": allocation(t)}))
        self.emit(WIRE(announcement(t)))
        return pending.result(3)

    def begin_read(self, number=3):
        pending = self.call(self.conn.read_thread)
        self.expect({"id": number, "method": "thread/read", "params": {"threadId": THREAD, "includeTurns": False}})
        return pending


class ProducerMetadataTests(unittest.TestCase):
    def test_startup_then_metadata_read_keeps_wire_and_original_handles(self):
        peer = Peer(self)
        t = startup()
        identity = peer.join(t)
        self.assertEqual(identity, ThreadIdentity(THREAD, SESSION, "null", None))
        pending = peer.begin_read()
        rich = dict(t, createdAt=98, updatedAt=105, recencyAt=None, preview="🎋\nquoted \"text\"",
                    section={"id": "s", "name": "section", "appearance": {"icon": None, "color": "green"}},
                    sectionEnteredAt=101, gitInfo={"sha": None, "branch": "paper", "originUrl": "urn:fixture"},
                    name="read title", daybreakEnabled=False, originator=None, extra={})
        reply = read_reply(rich, {"revision": "opaque-1", "firstUnread": {"type": "turn", "turnId": "unread-1"}})
        raw = b" \t" + WIRE(reply)
        self.assertIn(b"\\ud83c\\udf8b", raw)
        peer.emit(raw)
        token = pending.result(3)
        self.assertIs(type(token), Observation)
        self.assertEqual(token.identity, identity)
        self.assertTrue(token.current())
        state = peer.conn.snapshot()
        self.assertEqual(state["pid"], peer.p.pid)
        self.assertEqual(state["raw"]["stdout"], bytes(peer.emitted))
        self.assertEqual([json.loads(line) for line in state["raw"]["stdin"].splitlines()], peer.requests)
        self.assertEqual(len(peer.requests), 4)
        self.assertTrue(all(getattr(peer.p, k) is s and not s.closed
                            for k, s in zip(("stdin", "stdout", "stderr"), peer.original)))
        self.assertEqual([state[k] for k in ("source", "census", "terminal", "completed_turn")], ["UNBOUND"] * 4)
        self.assertTrue(peer.conn.close().reaped)
        self.assertFalse(token.current())


    def assert_refused(self, peer, pending):
        with self.assertRaises(ValueError) as caught:
            pending.result(3)
        state = peer.conn.snapshot()
        self.assertEqual(state["first_failure"], str(caught.exception))
        before = state["raw"]["stdin"]
        with self.assertRaises(ValueError) as retry:
            peer.conn.read_thread()
        self.assertEqual(str(retry.exception), state["first_failure"])
        self.assertEqual([json.loads(line) for line in before.splitlines()], peer.requests)
        self.assertTrue(peer.conn.close().reaped)
        after = peer.conn.snapshot()
        self.assertEqual(after["raw"]["stdin"], before)
        self.assertEqual(after["first_failure"], state["first_failure"])
        return state["first_failure"]

    def atomic_emit(self, peer, batch):
        self.assertLessEqual(len(batch), min(8192, os.fpathconf(peer.p.stdout.fileno(), "PC_PIPE_BUF")))
        peer.emit(batch)

    def test_both_orders_all_path_states_then_idle_and_read(self):
        for reply_first in (False, True):
            for path_state in ("absent", "null", "string"):
                with self.subTest(reply_first=reply_first, path_state=path_state):
                    peer = Peer(self)
                    t = startup()
                    if path_state == "absent":
                        del t["path"]
                    if path_state == "string":
                        t["path"] = "/reported/a/../b"
                    pending = peer.begin()
                    result = allocation(t)
                    del result["sandbox"]["networkAccess"]
                    result["serviceTier"] = "observed"
                    result["activePermissionProfile"] = None
                    reply = WIRE({"jsonrpc": "2.0", "id": 2, "result": result})
                    # Reverse object member order to exercise semantic comparison.
                    notice = WIRE(dict(announcement(dict(reversed(t.items()))), emittedAtMs=-(2**63)))
                    first, second = (reply, notice) if reply_first else (notice, reply)
                    peer.emit(first)
                    state = peer.until(lambda s: s["pending"] == "thread/start" and
                                       s["awaiting_announcement"] == reply_first and s["awaiting_reply"] != reply_first)
                    self.assertFalse(pending.done())
                    self.assertEqual(state["partial_bytes"], 0)
                    self.assertEqual(state["raw"]["stdout"], bytes(peer.emitted))
                    self.atomic_emit(peer, second + WIRE(dict(status(), emittedAtMs=2**63-1, jsonrpc="2.0")))
                    self.assertEqual(pending.result(3), ThreadIdentity(THREAD, SESSION, path_state, t.get("path")))
                    after = peer.conn.snapshot()
                    self.assertEqual(after["epoch"], state["epoch"] + 3)  # one OS read, two frames
                    self.assertEqual(after["status_events"], 1)
                    read = peer.begin_read()
                    peer.emit(WIRE(dict(read_reply(dict(t, createdAt=-1, preview="later")), jsonrpc="2.0")))
                    self.assertTrue(read.result(3).current())
                    self.assertEqual(peer.conn.snapshot()["raw"]["stdout"], bytes(peer.emitted))
                    peer.conn.close()

    def test_equal_identifiers_and_all_read_states(self):
        peer = Peer(self)
        t = dict(startup(), sessionId=THREAD, environments=[], threadSource=None, historyMode="paginated")
        result = allocation(t)
        result["runtimeWorkspaceRoots"] = []
        pending = peer.begin()
        peer.emit(WIRE(announcement(t)) + WIRE({"id": 2, "result": result}))
        self.assertEqual(pending.result(3), ThreadIdentity(THREAD, THREAD, "null", None))
        states = [None, {"revision": "n", "firstUnread": None},
                  {"revision": "s", "firstUnread": {"type": "threadStart"}},
                  {"revision": "t", "firstUnread": {"type": "turn", "turnId": "reported"}}]
        for number, state in enumerate(states, 3):
            read = peer.begin_read(number)
            peer.emit(WIRE(read_reply(t, state, number)))
            self.assertTrue(read.result(3).current())

    def test_duplicate_halves_cannot_complete_allocation(self):
        t = startup()
        for first in ({"id": 2, "result": allocation(t)}, announcement(t)):
            with self.subTest(kind=list(first)):
                peer = Peer(self)
                pending = peer.begin()
                self.atomic_emit(peer, WIRE(first) * 2)
                reason = self.assert_refused(peer, pending)
                self.assertIn(reason, ("unmatched or duplicate reply", "unexpected allocation announcement"))
                self.assertEqual(len(peer.requests), 3)

    def test_clone_mismatch_before_read(self):
        for reply_first in (False, True):
            for change in ("null-to-absent", "null-to-string", "display", "config", "session"):
                with self.subTest(reply_first=reply_first, change=change):
                    peer = Peer(self)
                    pending = peer.begin()
                    t = startup()
                    other = dict(t)
                    if change == "null-to-absent":
                        del other["path"]
                    else:
                        key, value = {"null-to-string": ("path", "/observed"), "display": ("name", "changed"),
                                      "config": ("daybreakEnabled", True), "session": ("sessionId", THREAD)}[change]
                        other[key] = value
                    reply = WIRE({"id": 2, "result": allocation(t)})
                    notice = WIRE(announcement(other))
                    peer.emit(reply + notice if reply_first else notice + reply)
                    self.assertEqual(self.assert_refused(peer, pending), "allocation announcement disagrees")
                    self.assertEqual(len(peer.requests), 3)

    def test_refuse_allocation_profile_substitutions(self):
        # Each replacement starts with a fresh valid allocation; a missing sentinel removes the field.
        missing = object()
        cases = [
            ("cwd", "/elsewhere"), ("thread.cwd", "/elsewhere"), ("runtimeWorkspaceRoots", ["/elsewhere"]),
            ("runtimeWorkspaceRoots", []), ("activePermissionProfile.id", ":workspace"),
            ("activePermissionProfile.extends", ":parent"), ("approvalPolicy", "on-request"),
            ("approvalsReviewer", "other"), ("sandbox.networkAccess", True), ("sandbox.type", "workspaceWrite"),
            ("thread.parentThreadId", THREAD), ("thread.attachedToThreadId", THREAD),
            ("thread.forkedFromId", THREAD), ("thread.agentRole", "worker"), ("thread.agentNickname", "x"),
            ("thread.source", "unknown"), ("thread.threadSource", "subAgent"), ("thread.canAcceptDirectInput", 1),
            ("thread.ephemeral", True), ("thread.status", {"type": "active"}), ("thread.turns", [{}]),
            ("thread.environments", None), ("thread.environments", [{}]), ("thread.environments", [{}, {}]),
            ("thread.environments.0.cwd", "/elsewhere"), ("thread.environments.0.runtimeWorkspaceRoots", ["/x"]),
            ("thread.environments.0.extra", False), ("thread.environments.0.environmentId", ""),
            ("thread.projectId", missing), ("thread.extra", {"unknown": 1}), ("thread.historyMode", "other"),
            ("thread.daybreakEnabled", 0), ("thread.originator", ""), ("model", "other"),
            ("modelProvider", "another"), ("reasoningEffort", None), ("disabledPluginIds", ["x"] * 65),
            ("instructionSources", ["relative"]), ("instructionSources", ["/nul\0path"]),
            ("instructionSources", ["/" * 4097]), ("thread.path", "relative"), ("thread.model", "m" * 513),
            ("thread.sectionEnteredAt", 3), ("thread.name", "\udabc"), ("multiAgentMode", "any"),
            ("serviceTier", ""), ("unknown", None),
        ]
        for field, value in cases:
            with self.subTest(field=field, value=repr(value)[:40]):
                peer = Peer(self)
                pending = peer.begin()
                result = allocation(startup())
                target = result
                *parents, key = field.split(".")
                for part in parents:
                    target = target[int(part)] if type(target) is list else target[part]
                if value is missing:
                    del target[key]
                else:
                    target[key] = value
                peer.emit(WIRE({"id": 2, "result": result}))
                self.assert_refused(peer, pending)
                self.assertEqual(len(peer.requests), 3)

    def test_refuse_read_identity_scope_display_and_clocks(self):
        changes = [("id", SESSION), ("sessionId", THREAD), ("path", "/new-path"), ("cwd", "/new"),
                   ("source", "exec"), ("threadSource", None), ("historyMode", "paginated"), ("model", "other"),
                   ("modelProvider", "other"), ("reasoningEffort", None), ("cliVersion", "2"), ("projectId", "new"),
                   ("environments", []), ("parentThreadId", THREAD), ("createdAt", True), ("updatedAt", 2**63),
                   ("recencyAt", -(2**63)-1), ("sectionEnteredAt", False), ("gitInfo", {"sha": None}),
                   ("section", {"id": "s", "name": "", "appearance": {"icon": 1, "color": ""}})]
        for key, value in changes:
            with self.subTest(key=key):
                peer = Peer(self)
                t = startup()
                peer.join(t)
                pending = peer.begin_read()
                peer.emit(WIRE(read_reply(dict(t, **{key: value}))))
                self.assert_refused(peer, pending)

    def test_read_path_absence_is_distinct_from_null(self):
        peer = Peer(self)
        t = startup()
        peer.join(t)
        del t["path"]
        read = peer.begin_read()
        peer.emit(WIRE(read_reply(t)))
        self.assertEqual(self.assert_refused(peer, read), "thread, session or path identity changed")

    def test_missing_or_malformed_read_state(self):
        t = startup()
        cases = [{"thread": t}, {"thread": t, "readState": None, "unknown": 1}]
        for state in ([], {"revision": "r"}, {"revision": "", "firstUnread": None},
                      {"revision": "r" * 513, "firstUnread": None},
                      {"revision": "r", "firstUnread": {"type": "threadStart", "turnId": "x"}},
                      {"revision": "r", "firstUnread": {"type": "turn", "turnId": ""}},
                      {"revision": "r", "firstUnread": {"type": "unknown"}}):
            cases.append({"thread": t, "readState": state})
        for index, result in enumerate(cases):
            with self.subTest(index=index):
                peer = Peer(self)
                peer.join(t)
                pending = peer.begin_read()
                peer.emit(WIRE({"id": 3, "result": result}))
                self.assert_refused(peer, pending)

    def test_rejected_second_read_cancels_previous_observation(self):
        peer = Peer(self)
        t = startup()
        peer.join(t)
        first = peer.begin_read()
        peer.emit(WIRE(read_reply(t)))
        token = first.result(3)
        self.assertTrue(token.current())
        second = peer.begin_read(4)
        peer.emit(WIRE(read_reply(t, number=3)))
        self.assertEqual(self.assert_refused(peer, second), "unmatched or duplicate reply")
        self.assertFalse(token.current())

    def test_next_partial_byte_cancels_an_already_returned_observation(self):
        peer = Peer(self)
        t = startup()
        peer.join(t)
        read = peer.begin_read()
        peer.emit(WIRE(read_reply(t)))
        token = read.result(3)
        self.assertTrue(token.current())
        event = WIRE(status())
        peer.emit(event[:1])
        self.assertIsNone(peer.until(lambda s: s["partial_bytes"] == 1)["first_failure"])
        self.assertFalse(token.current())
        peer.emit(event[1:])
        self.assertIsNone(peer.until(lambda s: s["status_events"] == 1)["first_failure"])
        self.assertFalse(token.current())

    def test_partial_suffix_in_reply_read_cancels_at_receive_epoch(self):
        peer = Peer(self)
        t = startup()
        peer.join(t)
        read = peer.begin_read()
        before = peer.conn.snapshot()
        self.atomic_emit(peer, WIRE(read_reply(t)) + b"{")
        token = read.result(3)
        state = peer.conn.snapshot()
        self.assertEqual(state["epoch"], before["epoch"] + 3)
        self.assertEqual(state["partial_bytes"], 1)
        self.assertIsNone(state["first_failure"])
        self.assertFalse(token.current())
        self.assertEqual(state["raw"]["stdout"], bytes(peer.emitted))

    def test_unexpected_events_and_invalid_envelopes(self):
        t = startup()
        reply = WIRE(read_reply(t))
        cases = [WIRE({"method": "turn/started", "params": {}}), WIRE(announcement(t)), WIRE({"id": 3, "error": {}}),
                 WIRE(dict(status(), params={"threadId": SESSION, "status": {"type": "idle"}})),
                 WIRE(dict(status(), emittedAtMs=True)), WIRE(dict(status(), emittedAtMs=2**63)),
                 WIRE(dict(read_reply(t), emittedAtMs=1)), WIRE(dict(read_reply(t), jsonrpc=2.0)),
                 reply.replace(b'"readState":null', b'"readState":null,"readState":null'),
                 reply.replace(b'"preview":""', b'"preview":1e999'),
                 reply.replace(b'"preview":""', b'"preview":"\xff"'),
                 reply.replace(b'"preview":""', b'"preview":"\\udfff"')]
        for index, raw in enumerate(cases):
            with self.subTest(index=index):
                peer = Peer(self)
                peer.join(t)
                pending = peer.begin_read()
                peer.emit(raw)
                self.assert_refused(peer, pending)

if __name__ == "__main__":
    unittest.main()
