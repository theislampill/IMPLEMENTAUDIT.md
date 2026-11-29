"""Source controls with an inert child and the retained transport's wire harness."""
import itertools
import json
import unittest
from unittest.mock import patch

import test_retained_connection as harness
from test_retained_connection import Peer, thread, wire

try:
    from single_turn_connection import SingleTurnConnection
except ModuleNotFoundError as exc:
    if exc.name != "single_turn_connection":
        raise
    SingleTurnConnection = harness.RetainedConnection


def turn(status, **changes):
    return {"id": "T", "items": [], "status": status, **changes}


def notice(method, params, **metadata):
    return {"method": method, "params": {"threadId": "thread-A", **params}, **metadata}


def item(start=True, ident="F", **changes):
    return notice("item/started" if start else "item/completed", {
        "turnId": "T", "startedAtMs" if start else "completedAtMs": 2,
        "item": {"type": "fileChange", "id": ident, "changes": [],
                 "status": "inProgress" if start else "completed", **changes}})


def hook(start=True, **changes):
    return notice("hook/started" if start else "hook/completed", {
        "turnId": "T", "run": {"id": "H", "eventName": "userPromptSubmit",
        "executionMode": "sync", "handlerType": "command", "scope": "turn", "sourcePath": "/synthetic",
        "displayOrder": 0, "startedAt": 0, "entries": [], "status": "running" if start else "completed",
        **changes}})


def request(number):
    return {"id": number, "method": "item/fileChange/requestApproval", "params": {
        "threadId": "thread-A", "turnId": "T", "itemId": "F", "startedAtMs": 0}}


def resolved(number):
    return notice("serverRequest/resolved", {"requestId": number})


def records(number=3):
    return ({"id": number, "result": {"turn": turn("inProgress")}},
            notice("turn/started", {"turn": turn("inProgress")}, emittedAtMs=-(2**63)),
            notice("turn/completed", {"turn": turn("completed")}, emittedAtMs=2**63-1))


def status(kind):
    value = {"type": kind}
    if kind == "active":
        value["activeFlags"] = ["waitingOnApproval"]
    return notice("thread/status/changed", {"status": value})


class SingleTurnTests(unittest.TestCase):
    def peer(self, **limits):
        # Substitute only the class adopted by the unchanged inert-child harness.
        with patch.object(harness, "RetainedConnection", SingleTurnConnection):
            peer = Peer(self, **limits)
        self.assertTrue(callable(getattr(peer.conn, "observe_turn", None)),
                        "the adopted connection must support one explicit text turn")
        return peer

    def begin(self, peer, number=3, text="synthetic turn"):
        future = peer.call(lambda: peer.conn.observe_turn(text))
        self.assertEqual(peer.receive(), {"method": "turn/start", "id": number, "params": {
            "threadId": "thread-A", "input": [{"type": "text", "text": text}]}})
        return future

    def emit(self, peer, *frames):
        peer.emit(b"".join(map(wire, frames)))

    def read_request(self, peer, number=4):
        self.assertEqual(peer.receive(), {"method": "thread/read", "id": number, "params": {
            "threadId": "thread-A", "includeTurns": False}})

    def answer(self, peer, number=4, **changes):
        self.emit(peer, {"id": number, "result": {"thread": thread(**changes)}})

    def test_exact_text_and_reply_notification_join_on_original_pipes(self):
        for order in ((0, 1, 2), (1, 0, 2), (1, 2, 0)):
            with self.subTest(order=order):
                peer = self.peer()
                allocated = peer.allocated(thread(path=None))
                future = self.begin(peer, text='α "test"\n')
                frames = records()
                self.emit(peer, *(frames[i] for i in order))
                self.read_request(peer)
                self.answer(peer, path=None)
                observed = future.result(2)
                self.assertEqual(observed.identity, allocated)
                self.assertEqual(observed.turn_id, "T")
                self.assertTrue(observed.current())
                self.assertTrue(peer.conn.close().reaped)
                self.assertFalse(observed.current())

    def test_completed_items_hooks_and_distinct_directional_requests(self):
        peer = self.peer()
        peer.allocated()
        future = self.begin(peer)
        reply, start, end = records()
        self.emit(peer, start, status("active"), item(), hook(), request(3), request("3"), reply,
                  resolved("3"), resolved(3), hook(False), item(False), end, status("idle"))
        self.read_request(peer)
        self.answer(peer)
        observed = future.result(2)
        self.assertEqual(observed.items, (("F", "fileChange", "completed"),))
        self.assertEqual(observed.hooks, (("H", "completed"),))
        self.assertEqual(observed.server_requests, (
            (3, "item/fileChange/requestApproval", "F", "resolved"),
            ("3", "item/fileChange/requestApproval", "F", "resolved")))
        self.assertTrue(observed.current())
        sent = peer.conn.snapshot()["raw"]["stdin"].splitlines()
        self.assertEqual(len(sent), 5)  # No outbound server-request responses.

    def test_missing_turn_records_or_pending_work_expire_without_read(self):
        reply, start, end = records()
        for case, frames in {"reply": [start, end], "start": [reply], "completion": [start, reply],
                             "item": [start, reply, item(), end], "hook": [reply, start, hook(), end],
                             "request": [start, reply, item(), request(3), item(False), end],
                             "status": [start, reply, status("active"), end]}.items():
            with self.subTest(case=case):
                peer = self.peer(request_seconds=.45)
                peer.allocated()
                future = self.begin(peer)
                self.emit(peer, *frames)
                with self.assertRaisesRegex(ValueError, "deadline"):
                    future.result(2)
                self.assertNotIn(b'"method":"thread/read"', peer.conn.snapshot()["raw"]["stdin"])

    def test_inconsistent_turns_and_duplicate_bindings_refuse(self):
        reply, start, end = records()
        wrong = notice("turn/completed", {"turn": turn("completed", id="other")})
        for seq in ([reply, start, wrong], [start, {"id": 3, "result": {"turn": turn("inProgress", id="X")}}],
                    [reply, reply], [start, start], [start, end, end], [end, start],
                    [{"id": True, "result": reply["result"]}], [{"id": "3", "result": reply["result"]}],
                    [{"id": 3, "error": {"message": "synthetic"}}],
                    [notice("turn/started", {"threadId": "session-B", "turn": turn("inProgress")})],
                    [start, notice("turn/completed", {"turn": turn("completed", error={"message": "x"})})],
                    [start, notice("turn/completed", {"turn": turn("completed", items=[{"id": "omitted"}])})],
                    *([start, notice("turn/completed", {"turn": turn(s)})]
                      for s in ("failed", "interrupted", "inProgress"))):
            with self.subTest(seq=seq):
                self.refuses(seq)

    def refuses(self, frames, **limits):
        peer = self.peer(**limits)
        peer.allocated()
        future = self.begin(peer)
        self.emit(peer, *frames)
        with self.assertRaises(ValueError) as refused:
            future.result(2)
        first = peer.conn.snapshot()["first_failure"]
        self.assertEqual(str(refused.exception), first)
        self.assertNotIn("deadline", first)
        peer.conn.close()
        self.assertEqual(peer.conn.snapshot()["first_failure"], first)

    def test_lifecycle_identity_missing_reused_or_conflicting_refuses(self):
        no_turn = hook()
        del no_turn["params"]["turnId"]
        cases = [
            [item(False)], [item(), item()], [item(), item(False), item()], [item(), item(False, "Y")],
            [item(), item(False, status="failed")], [hook(False)], [hook(), hook()], [hook(), hook(False), hook()],
            [hook(), hook(False, status="blocked")], [hook(), hook(False, sourcePath="/changed")],
            [no_turn], [hook(scope="thread")], [notice("hook/started", {**hook()["params"], "turnId": None})],
            [request(3)], [item(), request(3), request(3)], [item(), request(3), resolved("3")],
            [item(), request(3), resolved(3), request(3)], [item(), request(3), resolved(3), resolved(3)],
            [resolved(3)], [item(), {**request(3), "method": "account/chatgptAuthTokens/refresh"}],
            [item(), {**request(3), "params": {**request(3)["params"], "turnId": "other"}}],
            [item(), {**request(3), "params": {**request(3)["params"], "itemId": "not-F"}}],
            [notice("serverRequest/resolved", {"threadId": "other", "requestId": 3})],
            [notice("rawResponseItem/completed", {})]]
        for case in cases:
            with self.subTest(case=case):
                self.refuses(case)

    def test_optional_metadata_and_request_ids_have_exact_integer_types(self):
        for bad in (True, 2.0, None, 2**63, -(2**63)-1):
            with self.subTest(value=bad):
                self.refuses([{**records()[1], "emittedAtMs": bad}])
                self.refuses([item(), request(bad)])

    def test_entity_count_is_bounded_even_for_completed_records(self):
        pairs = itertools.chain.from_iterable((item(ident=str(i)), item(False, str(i))) for i in range(5))
        self.refuses(list(pairs), request_limit=4)

    def test_new_work_or_conflicting_status_during_reserved_read_refuses(self):
        for frame in (item(), hook(), status("active"), status("systemError")):
            with self.subTest(frame=frame):
                peer = self.peer()
                peer.allocated()
                future = self.begin(peer)
                self.emit(peer, *records())
                self.read_request(peer)
                self.emit(peer, frame, status("idle"), {"id": 4, "result": {"thread": thread()}})
                with self.assertRaises(ValueError):
                    future.result(2)

    def test_designated_read_requires_same_identity_and_idle_metadata(self):
        for changed in ({"sessionId": "thread-A"}, {"id": "session-B"}, {"path": None},
                        {"status": {"type": "active", "activeFlags": []}}, {"turns": [turn("completed")]}):
            with self.subTest(changed=changed):
                peer = self.peer()
                peer.allocated()
                future = self.begin(peer)
                self.emit(peer, *records())
                self.read_request(peer)
                self.answer(peer, **changed)
                with self.assertRaises(ValueError):
                    future.result(2)

    def test_late_first_byte_in_same_read_never_refreshes_association(self):
        peer = self.peer()
        peer.allocated()
        future = self.begin(peer)
        self.emit(peer, *records())
        self.read_request(peer)
        peer.emit(wire({"id": 4, "result": {"thread": thread()}}) + b"{")
        observed = future.result(2)
        self.assertEqual(peer.conn.snapshot()["partial_bytes"], 1)
        self.assertFalse(observed.current())
        peer.emit(b"!}\n")
        peer.until(lambda state: state["first_failure"])
        self.assertFalse(observed.current())

    def test_pre_turn_and_later_ordinary_reads_are_separate_observations(self):
        peer = self.peer()
        peer.allocated()
        before = peer.observe()
        self.assertFalse(hasattr(before, "turn_id"))
        future = self.begin(peer, number=4)
        self.assertFalse(before.current())
        self.emit(peer, *records(4))
        self.read_request(peer, 5)
        self.answer(peer, 5)
        observed = future.result(2)
        self.assertTrue(observed.current())
        after = peer.observe(request_id=6)
        self.assertTrue(after.current())
        self.assertFalse(hasattr(after, "turn_id"))
        self.assertFalse(observed.current())

    def test_concurrent_ordinary_read_cannot_claim_turn(self):
        peer = self.peer()
        peer.allocated()
        future = self.begin(peer)
        with self.assertRaises(ValueError):
            peer.conn.read_thread()
        with self.assertRaises(ValueError):
            future.result(2)
        self.assertNotIn(b'"method":"thread/read"', peer.conn.snapshot()["raw"]["stdin"])

    def test_second_turn_sends_no_bytes_and_cancels_prior_association(self):
        peer = self.peer()
        peer.allocated()
        future = self.begin(peer)
        self.emit(peer, *records())
        self.read_request(peer)
        self.answer(peer)
        observed = future.result(2)
        previous = peer.conn.snapshot()["raw"]["stdin"]
        with self.assertRaises(ValueError):
            peer.conn.observe_turn("second")
        self.assertFalse(observed.current())
        self.assertEqual(peer.conn.snapshot()["raw"]["stdin"], previous)

    def test_unknown_traffic_idle_status_and_eof_cancel_postread_observation(self):
        for late in ("unknown", "idle", "eof"):
            with self.subTest(late=late):
                peer = self.peer()
                peer.allocated()
                future = self.begin(peer)
                self.emit(peer, *records())
                self.read_request(peer)
                self.answer(peer)
                observed = future.result(2)
                if late == "eof":
                    peer.command("eof")
                else:
                    self.emit(peer, status("idle") if late == "idle" else notice("unknown", {}))
                peer.until(lambda s: s["status_events"] or s["first_failure"])
                self.assertFalse(observed.current())

    def test_missing_designated_reply_keeps_operation_deadline(self):
        peer = self.peer(request_seconds=.45)
        peer.allocated()
        future = self.begin(peer)
        self.emit(peer, *records())
        self.read_request(peer)
        with self.assertRaisesRegex(ValueError, "deadline"):
            future.result(2)

    def test_designated_read_rejects_thread_clocks_outside_int64(self):
        for key, value in (("createdAt", -(2**63)-1), ("updatedAt", 2**63)):
            with self.subTest(key=key):
                peer = self.peer()
                peer.allocated()
                future = self.begin(peer)
                self.emit(peer, *records())
                self.read_request(peer)
                self.answer(peer, **{key: value})
                with self.assertRaises(ValueError):
                    future.result(2)

    def test_allocation_clocks_and_optional_notification_timestamp(self):
        for bad in (False, True):
            with self.subTest(bad=bad):
                peer = self.peer()
                result, announcement, reply = peer.allocation_frames(thread(createdAt=2**63 if bad else -2**63))
                frame = json.loads(announcement)
                self.emit(peer, {**frame, "emittedAtMs": -7})
                peer.emit(reply)
                if bad:
                    with self.assertRaises(ValueError):
                        result.result(2)
                else:
                    self.assertEqual(result.result(2).thread_id, "thread-A")

    def test_turn_event_before_complete_request_write_refuses(self):
        peer = self.peer(pipe_size=4096)
        peer.allocated()
        future = peer.call(lambda: peer.conn.observe_turn("z"*8192))
        peer.until(lambda state: state["pending"] == "turn/start"
                   and 0 < state["pending_written"] < state["pending_bytes"])
        self.emit(peer, records()[1])
        with self.assertRaises(ValueError):
            future.result(2)
        self.assertNotIn(b'"method":"thread/read"', peer.conn.snapshot()["raw"]["stdin"])

    def test_last_observed_resolution_unlocks_designated_read(self):
        peer = self.peer()
        peer.allocated()
        future = self.begin(peer)
        reply, start, end = records()
        self.emit(peer, start, item(), request(-3), item(False), end, reply)
        tail = wire(reply)
        sampled = peer.until(lambda s: s["raw"]["stdout"].endswith(tail))
        self.assertNotIn(b'"method":"thread/read"', sampled["raw"]["stdin"])
        self.emit(peer, resolved(-3))
        self.read_request(peer)
        self.answer(peer)
        self.assertTrue(future.result(2).current())

    def test_agent_message_pair_and_optional_item_metadata(self):
        peer = self.peer()
        peer.allocated()
        future = self.begin(peer)
        reply, start, end = records()
        message = {"type": "agentMessage", "id": "M", "text": ""}
        a = notice("item/started", {"turnId": "T", "startedAtMs": 1, "item": message})
        b = notice("item/completed", {"turnId": "T", "completedAtMs": 2, "contentTokenCount": 6,
                                      "item": {**message, "text": "sample"}})
        self.emit(peer, start, a, b, end, reply)
        self.read_request(peer)
        self.answer(peer)
        self.assertEqual(future.result(2).items, (("M", "agentMessage", "completed"),))
        for bad in (True, -1, 2**64):
            with self.subTest(count=bad):
                self.refuses([a, {**b, "params": {**b["params"], "contentTokenCount": bad}}])

    def test_escaped_surrogate_in_allocated_identity_sends_zero_turn_bytes(self):
        for changes in ({"id": "\ud800"}, {"sessionId": "\udfff"}, {"path": "/\ud800"}):
            with self.subTest(field=next(iter(changes))):
                peer = self.peer()
                try:
                    peer.allocated(thread(**changes))
                except ValueError:
                    pass
                future = peer.call(lambda: peer.conn.observe_turn("text"))
                state = peer.until(lambda s: s["first_failure"] or b'"turn/start"' in s["raw"]["stdin"])
                self.assertNotIn(b'"turn/start"', state["raw"]["stdin"])
                self.assertIn(b"\\ud", state["raw"]["stdout"])
                with self.assertRaises(ValueError):
                    future.result(2)

    def test_escaped_surrogate_in_joined_records_cannot_yield_association(self):
        for location in ("turn", "root", "item", "hook", "serverRequest", "nested-key", "nested-value"):
            with self.subTest(location=location):
                peer = self.peer()
                peer.allocated()
                future = self.begin(peer)
                reply, start, end = records()
                progress = []
                if location in ("turn", "root"):
                    for value in (reply["result"]["turn"], start["params"]["turn"], end["params"]["turn"]):
                        value["id" if location == "turn" else "rootTurnId"] = "\ud800"
                elif location == "hook":
                    progress = [hook(id="\udfff"), hook(False, id="\udfff")]
                elif location == "serverRequest":
                    progress = [item(), request("\ud800"), resolved("\ud800"), item(False)]
                else:
                    ident = "\ud800" if location == "item" else "F"
                    changes = []
                    if location == "nested-key":
                        changes = [{"\ud800": "x"}]
                    if location == "nested-value":
                        changes = [{"nested": ["\udfff"]}]
                    progress = [item(ident=ident, changes=changes), item(False, ident, changes=changes)]
                self.emit(peer, reply, start, *progress, end)
                sampled = peer.until(lambda s: s["first_failure"] or
                                     (s["pending"] == "thread/read" and s["send_state"] == "written"))
                if not sampled["first_failure"]:
                    self.read_request(peer)
                    self.answer(peer)
                with self.assertRaises(ValueError) as refused:
                    future.result(2)
                self.assertNotIn("deadline", str(refused.exception))
                self.assertIn(b"\\ud", peer.conn.snapshot()["raw"]["stdout"])

    def test_valid_supplementary_scalar_in_escaped_and_utf8_identities(self):
        peer = self.peer()
        ident = "T\U0001f642"
        t = thread(id="thread"+ident, sessionId="session"+ident, path="/"+ident)
        allocated = peer.allocated(t)
        future = peer.call(lambda: peer.conn.observe_turn(ident))
        self.assertEqual(peer.receive(), {"id": 3, "method": "turn/start", "params": {
            "threadId": t["id"], "input": [{"type": "text", "text": ident}]}})
        reply, start, end = records()
        for value in (reply["result"]["turn"], start["params"]["turn"], end["params"]["turn"]):
            value.update(id=ident, rootTurnId=ident)
        start["params"]["threadId"] = end["params"]["threadId"] = t["id"]
        peer.emit(wire(reply) + (json.dumps(start, ensure_ascii=False) + "\n").encode() + wire(end))
        self.assertEqual(peer.receive(), {"id": 4, "method": "thread/read", "params": {
            "threadId": t["id"], "includeTurns": False}})
        self.emit(peer, {"id": 4, "result": {"thread": t}})
        observed = future.result(2)
        self.assertTrue(observed.current())
        self.assertEqual((observed.identity, observed.turn_id), (allocated, ident))
        raw = peer.conn.snapshot()["raw"]["stdout"]
        self.assertIn(b"\\ud83d\\ude42", raw)
        self.assertIn(ident.encode(), raw)

    def test_unallocated_or_invalid_text_sends_zero_turn_bytes(self):
        class SubText(str):
            pass
        for allocated, text in ((False, "text"), (True, ""), (True, 1), (True, SubText("text")),
                                (True, "\ud800"), (True, "x"*400), (True, "😀"*170)):
            with self.subTest(allocated=allocated, length=len(text) if isinstance(text, str) else None):
                peer = self.peer(frame_limit=1024)
                if allocated:
                    peer.allocated()
                previous = peer.conn.snapshot()["raw"]["stdin"]
                with self.assertRaises(ValueError):
                    peer.conn.observe_turn(text)
                self.assertEqual(peer.conn.snapshot()["raw"]["stdin"], previous)


if __name__ == "__main__":
    unittest.main()
