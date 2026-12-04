"""Synthetic protocol controls on the original pipes of an inert Python transcriber."""
import copy
import json
import time
import unittest
from unittest.mock import patch

import test_producer_metadata_connection as metadata
import test_retained_connection as harness
from raw_cutoff_connection import RawCutoffConnection, RawCutoffObservation

THREAD = metadata.THREAD
TURN = "turn-fixture"
TEXT = "exact caller text\n🌿"
WIRE = harness.wire
INPUT = {"type": "text", "text": TEXT}
USER = {"type": "userMessage", "id": "u", "clientId": None, "content": [dict(INPUT, text_elements=[])]}
ANSWER = {"type": "agentMessage", "id": "a", "text": "answer", "phase": "final_answer"}
USAGE = dict(inputTokens=100000, outputTokens=42, totalTokens=100042,
             cachedInputTokens=1, reasoningOutputTokens=2)


def event(method, **params):
    return {"method": method, "params": {"threadId": THREAD, **params}}


def running():
    return dict(id=TURN, items=[], itemsView="notLoaded", status="inProgress", rootTurnId="root")


def started():
    return event("turn/started", turn=running())


def replied():
    return {"id": 3, "result": {"turn": running()}}


def terminal(item=None):
    return event("turn/completed", turn=dict(running(), status="completed",
                 items=[] if item is None else [item], itemsView="notLoaded" if item is None else "summary"))


def item_events(item):
    start_item = dict(item, text="") if item["type"] == "agentMessage" else item
    return [event("item/started", turnId=TURN, item=start_item, startedAtMs=123),
            event("item/completed", turnId=TURN, item=item, completedAtMs=125, contentTokenCount=None)]


def raw_item(item):
    return event("rawResponseItem/completed", turnId=TURN, item=item)


def raw():
    return dict(event("rawResponse/completed", turnId=TURN, responseId="resp_fixture",
                      usage=dict(USAGE), usageMetadata={"metadata": [1, False], "amount": None}),
                jsonrpc="2.0", emittedAtMs=7)


def window():
    return event("thread/tokenUsage/updated", turnId=TURN, tokenUsage={
        "modelContextWindow": 272000, "last": dict(USAGE, totalTokens=6),
        "total": dict(USAGE, totalTokens=9)})


def read_state(value):
    return event("thread/readState/changed", readState=value)


def delta():
    return event("item/agentMessage/delta", turnId=TURN, itemId="a", delta="partial")


def status(active):
    value = {"type": "active", "activeFlags": []} if active else {"type": "idle"}
    return event("thread/status/changed", status=value)


def joined():
    return [started(), replied(), *item_events(USER)]


class Peer(harness.Peer):
    def __init__(self, case, *, reverse=False, begin=True, **limits):
        with patch.object(harness, "RetainedConnection", RawCutoffConnection):
            super().__init__(case, **limits)
        self.t = metadata.startup()
        pending = self.call(self.conn.allocate)
        case.assertEqual(self.receive(), {"method": "initialize", "id": 1, "params": {
            "clientInfo": {"name": "dg18_retained_observer", "version": "1"},
            "capabilities": {"experimentalApi": True}}})
        self.emit(WIRE(metadata.INIT))
        case.assertEqual(self.receive(), {"method": "initialized"})
        case.assertEqual(self.receive(), dict(metadata.START, params=dict(metadata.START["params"],
                                                                         experimentalRawEvents=True)))
        pair = [{"id": 2, "result": metadata.allocation(self.t)}, metadata.announcement(self.t)]
        self.batch(*(reversed(pair) if reverse else pair))
        self.identity = pending.result(3)
        if not begin:
            return
        self.pending = self.call(lambda: self.conn.observe_turn(TEXT))
        case.assertEqual(self.receive(), {"id": 3, "method": "turn/start", "params": {
            "threadId": THREAD, "input": [INPUT]}})

    def batch(self, *objs):
        self.emit(b"".join(WIRE(obj) for obj in objs))

    def read_request(self):
        self.case.assertEqual(self.receive(), {"id": 4, "method": "thread/read",
            "params": {"threadId": THREAD, "includeTurns": False}})

    def finish(self):
        self.read_request()
        self.batch(metadata.read_reply(self.t, number=4))
        result = self.pending.result(3)
        self.case.assertIsInstance(result, RawCutoffObservation)
        self.case.assertTrue(result.current())
        return result


class RawCutoffTests(unittest.TestCase):
    def refused(self, peer, contains=None, prefix=None):
        with self.assertRaises(ValueError) as error:
            peer.pending.result(3)
        state = peer.conn.snapshot()
        self.assertEqual(str(error.exception), state["first_failure"])
        if contains:
            self.assertIn(contains, str(error.exception))
        if prefix:
            self.assertIn(prefix, state["raw"]["stdout"])
        with self.assertRaises(ValueError) as retry:
            peer.conn.observe_turn(TEXT)
        self.assertEqual(str(retry.exception), state["first_failure"])
        self.assertTrue(peer.conn.close().reaped)
        snap = peer.conn.snapshot()
        self.assertEqual(state["first_failure"], snap["first_failure"])
        methods = [json.loads(line)["method"] for line in snap["raw"]["stdin"].splitlines()]
        self.assertEqual(methods, ["initialize", "initialized", "thread/start", "turn/start", "thread/read"][:len(methods)])

    def test_ordinary_observation_both_orders_original_bytes_and_clocks(self):
        for reversed_order in (True, False):
            with self.subTest(reverse=reversed_order):
                p = Peer(self, reverse=reversed_order)
                messages = [
                    {"type": "message", "role": "developer", "content": [{"type": "input_text", "text": "context"}]},
                    {"type": "additional_tools", "role": "model", "id": None, "tools": [7, None, {"name": "opaque"}]},
                    {"type": "message", "role": "user", "id": "raw-user",
                     "content": [{"type": "input_text", "text": TEXT}]},
                    {"type": "message", "role": "assistant", "id": None, "phase": None, "status": None,
                     "content": [{"type": "output_text", "text": "answer", "annotations": [3], "logprobs": None}]}]
                a, b = item_events(ANSWER)
                p.batch(started(), *map(raw_item, messages), *item_events(USER), a, delta(), b)
                cut = WIRE(raw())
                p.emit(cut[:27])
                partial_epoch = p.until(lambda s: s["partial_bytes"] == 27)["epoch"]
                clocks_before = time.time_ns() // 1000000, time.monotonic_ns()
                pair = [terminal(ANSWER), window()] if reversed_order else [window(), terminal(ANSWER)]
                p.emit(cut[27:] + b"".join(map(WIRE, pair)))
                p.batch(replied(), read_state({"revision": "unread", "firstUnread": None}), status(False))
                obs = p.finish()
                self.assertEqual((obs.kind, obs.identity, obs.turn_id, obs.root_turn_id, obs.response_id,
                                  obs.model, obs.provider, obs.terminal_view), (
                    "RAW_CUTOFF_INPUT_COMPATIBLE", p.identity, TURN, "root", "resp_fixture",
                    "model-1", "provider-1", "summary"))
                self.assertEqual(obs.usage["totalTokens"], 100042)
                self.assertEqual((obs.configured_budget, obs.reported_window, obs.headroom_bp),
                                 (258400, 272000, ((258400-100042)*10000+258399)//258400))
                self.assertEqual(obs.policy_id, "R0039-CONFIGURED-HEADROOM-v1")
                self.assertEqual(obs.semantics, "CONFIGURED_OPERATIONAL_HEADROOM_EXACT_USAGE_AT_CUTOFF")
                self.assertEqual(obs.maximum_age_ms, 30000)
                with self.assertRaises(TypeError):
                    obs.usage["inputTokens"] = 3
                data = p.conn.snapshot()["raw"]["stdout"]
                frames = [(name, receipt, json.loads(data[receipt.start:receipt.stop])) for name, receipt in obs.records]
                raw_receipt = next(r for n, r, _ in frames if n == "rawResponse/completed")
                paired = [r for n, r, _ in frames if n in ("rawResponse/completed", "turn/completed", "thread/tokenUsage/updated")]
                self.assertEqual([f["params"]["item"] for n, _, f in frames if n == "rawResponseItem/completed"], messages)
                self.assertGreater(raw_receipt.epoch, partial_epoch)
                self.assertGreaterEqual(raw_receipt.wall_ms, clocks_before[0])
                self.assertGreaterEqual(raw_receipt.monotonic_ns, clocks_before[1])
                self.assertEqual(len({(r.wall_ms, r.monotonic_ns) for r in paired}), 1)
                self.assertEqual(data[raw_receipt.start:raw_receipt.stop], cut)
                epochs = [r.epoch for _, r, _ in frames]
                self.assertEqual(epochs, sorted(set(epochs)))
                self.assertEqual(epochs[-1], obs.cutoff.epoch)
                self.assertEqual(obs.cutoff, frames[-1][1])
                self.assertTrue(all(data[r.stop-1:r.stop] == b"\n" for _, r, _ in frames))
                self.assertTrue(all(getattr(p.p, name) is f and not f.closed for name, f in zip(
                    ("stdin", "stdout", "stderr"), p.original)))
                ordinary = p.call(p.conn.read_thread)
                self.assertEqual(p.receive()["id"], 5)
                p.batch(metadata.read_reply(p.t, number=5))
                self.assertNotIsInstance(ordinary.result(3), RawCutoffObservation)
                self.assertFalse(obs.current())
                p.conn.close()

    def test_eligible_summary_and_rust_whitespace(self):
        for phase, text, eligible in (("commentary", "c", False), ("partial_answer", "p", False),
                                    ("final_answer", "\v\u2003", False), (None, " ", False),
                                    ("final_answer", "\x1c", True), (None, "\x1d", True),
                                    ("absent", "\x1e", True), ("absent", "\x1f", True)):
            with self.subTest(phase=phase, text=repr(text)):
                p = Peer(self)
                item = dict(ANSWER, text=text, phase=phase)
                if phase == "absent":
                    del item["phase"]
                following = dict(ANSWER, id="b", phase="partial_answer", text="later")
                other = dict(ANSWER, id="c", text="\u2003")
                p.batch(*joined(), *item_events(item), *item_events(following), *item_events(other),
                        raw(), window(), terminal(item if eligible else None))
                self.assertEqual(p.finish().terminal_view, "summary" if eligible else "notLoaded")
                p.conn.close()

    def test_invalid_summary_or_pending_item(self):
        commentary = dict(ANSWER, id="b", phase="commentary")
        later = dict(ANSWER, id="c", phase=None)
        timed = item_events(dict(ANSWER, completedAtMs=55))
        timed[1]["params"]["completedAtMs"] = 55
        for items, summary in [
                ([*item_events(ANSWER)], None), (item_events(commentary), commentary),
                ([*item_events(ANSWER), *item_events(later)], ANSWER),
                ([*item_events(ANSWER), item_events(commentary)[0]], ANSWER),
                (item_events(ANSWER), dict(ANSWER, text="mismatch")),
                (timed, dict(ANSWER, completedAtMs=56))]:
            with self.subTest(summary=summary, items=len(items)):
                p = Peer(self)
                p.batch(*joined(), *items, raw(), window(), terminal(summary))
                self.refused(p)

    def test_conflicting_item_boundary_clocks_refuse_on_the_received_frame(self):
        for source in ("embedded start", "embedded completion", "terminal start", "terminal completion"):
            with self.subTest(source=source):
                p = Peer(self)
                begin, end = item_events(dict(ANSWER))
                records = [*joined(), begin, end]
                if source.startswith("embedded"):
                    conflict = begin if source == "embedded start" else end
                    clock = "startedAtMs" if source == "embedded start" else "completedAtMs"
                    conflict["params"]["item"][clock] = conflict["params"][clock] + 1
                    if conflict is begin:
                        records.pop()
                else:
                    clock = "startedAtMs" if source == "terminal start" else "completedAtMs"
                    envelope = begin if clock == "startedAtMs" else end
                    conflict = terminal(dict(ANSWER, **{clock: envelope["params"][clock] + 1}))
                    records.extend([raw(), window(), conflict])
                p.batch(*records)
                wire = WIRE(conflict)
                state = p.until(lambda s: wire in s["raw"]["stdout"])
                self.assertEqual(state["first_failure"], "invalid or conflicting lifecycle clock")
                self.refused(p, "conflicting lifecycle clock", wire)

    def test_matching_absent_and_null_item_boundary_clocks(self):
        for optional in ({}, {"startedAtMs": None, "completedAtMs": None},
                         {"startedAtMs": 125, "completedAtMs": 123}):
            with self.subTest(optional=optional):
                p = Peer(self)
                begin, end = item_events(dict(ANSWER, **optional))
                # Equality belongs to each named boundary independently.
                begin["params"]["startedAtMs"] = 125
                end["params"]["completedAtMs"] = 123
                summary = dict(ANSWER, startedAtMs=125, completedAtMs=123)
                p.batch(*joined(), begin, end, raw(), window(), terminal(summary))
                self.assertTrue(p.finish().current())
                p.conn.close()

    def test_closed_collection_before_or_during_designated_read(self):
        late_pair = item_events(dict(ANSWER, phase="commentary", id="late"))
        for pending_read, late in [(False, late_pair[:1]), (True, late_pair),
                                   (False, [raw_item({"type": "additional_tools", "role": "developer", "tools": []})]),
                                   (True, [delta()]), (False, late_pair[1:])]:
            with self.subTest(pending=pending_read, late=late[0]["method"]):
                p = Peer(self)
                records = [*joined(), raw(), window(), terminal()]
                if pending_read:
                    p.batch(*records)
                    p.read_request()
                    records = []
                p.batch(*records, *late, metadata.read_reply(p.t, number=4))
                self.refused(p, "collection closed", WIRE(late[0]))

    def test_read_state_notification_and_active_reservation(self):
        for record in (read_state(None), read_state({"revision": "r", "firstUnread": 3}), status(True)):
            p = Peer(self)
            p.batch(*joined(), raw(), terminal(), window())
            p.read_request()
            p.batch(record, status(False), metadata.read_reply(p.t, number=4))
            self.refused(p, prefix=WIRE(record))
        p = Peer(self)
        p.batch(*joined(), status(True), raw(), terminal(), window(),
                read_state({"revision": "r", "firstUnread": {"type": "turn", "turnId": "another"}}))
        p.until(lambda s: WIRE(window()) in s["raw"]["stdout"])
        self.assertNotIn(b'thread/read"', p.conn.snapshot()["raw"]["stdin"])
        p.batch(status(False))
        self.assertTrue(p.finish().current())

    def test_missing_duplicate_foreign_records(self):
        sequence = [*joined(), raw(), window(), terminal()]
        for idx in (0, 1, 4, 5, 6):
            for change in ("missing", "duplicate", "foreign"):
                with self.subTest(index=idx, change=change):
                    p = Peer(self, request_seconds=.4 if change=="missing" else 3)
                    records = copy.deepcopy(sequence)
                    if change == "missing":
                        del records[idx]
                    elif change == "duplicate":
                        records.insert(idx, records[idx])
                    elif idx == 1:
                        records[idx]["id"] = 42
                    else:
                        records[idx]["params"]["threadId"] = "foreign"
                    p.batch(*records)
                    self.refused(p)

    def test_raw_and_window_refusals(self):
        changes = [
            ("raw", "responseId", "id"), ("raw", "usage", None), ("raw", "usageMetadata", {"amount": 3}),
            ("raw", "usage.inputTokens", True), ("raw", "usage.outputTokens", 42.0),
            ("raw", "usage.cachedInputTokens", -1), ("raw", "usage.inputTokens", 2**63),
            ("raw", "usage.totalTokens", 101), ("raw", "usage.cacheWriteInputTokens", 100001),
            ("raw", "usage.reasoningOutputTokens", 43), ("window", "tokenUsage.last.inputTokens", False),
            ("window", "tokenUsage.total.totalTokens", -1), ("window", "tokenUsage.modelContextWindow", 258399),
            ("window", "tokenUsage.modelContextWindow", None)]
        for kind, field, value in changes:
            with self.subTest(kind=kind, field=field, value=value):
                p = Peer(self)
                r, w = raw(), window()
                target = (r if kind=="raw" else w)["params"]
                *parents, key = field.split(".")
                for part in parents:
                    target = target[part]
                target[key] = value
                p.batch(*joined(), r, w, terminal())
                self.refused(p)
        for records in ([window(), raw(), terminal()], [dict(raw(), emittedAtMs=-1), window(), terminal()],
                        [terminal(), raw(), window()]):
            p = Peer(self)
            p.batch(*joined(), *records)
            self.refused(p)

    def test_reject_unsupported_wire_and_unmatched_lifecycle(self):
        i = {"type": "message", "role": "user", "content": []}
        unsupported = [
            raw_item(dict(i, id={"generated": 1})), raw_item(dict(i, encrypted_content="encrypted")),
            raw_item(dict(i, internal_chat_message_metadata_passthrough={})),
            raw_item(dict(i, content=[{"type": "input_image", "url": "fixture"}])),
            raw_item(dict(i, type="function_call")), item_events(dict(ANSWER, type="reasoning"))[0],
            item_events(dict(ANSWER, moderation={}))[0], item_events(dict(USER, id="second"))[0],
            item_events(dict(ANSWER))[1], delta(), event("item/reasoning/textDelta", turnId=TURN),
            event("thread/compacted", turnId=TURN), dict(event("item/fileChange/requestApproval"), id=1),
        ]
        for record in unsupported:
            with self.subTest(record=record):
                p = Peer(self)
                p.batch(*joined(), record)
                self.refused(p, prefix=WIRE(record))

    def test_limited_spans_records_and_capture(self):
        for kind in ("identities", "records", "metadata", "delta"):
            p = Peer(self, request_limit=4, frame_limit=4096)
            if kind == "records":
                records = [read_state({"revision": str(n), "firstUnread": None}) for n in range(65)]
            elif kind == "identities":
                records = [msg for n in range(5) for msg in item_events(dict(ANSWER, id=str(n)))]
            elif kind == "metadata":
                records = [raw_item({"type": "additional_tools", "role": "developer", "tools": ["x"*4096]})]
            else:
                records = [item_events(ANSWER)[0], event("item/agentMessage/delta", turnId=TURN, itemId="a", delta="x"*4096)]
            p.batch(*joined(), *records)
            self.refused(p, "ceiling")

    def test_designated_epoch_suffix_and_later_byte(self):
        for suffix_in_reply in (True, False):
            p = Peer(self)
            p.batch(*joined(), raw(), terminal(), window())
            p.read_request()
            reply = WIRE(metadata.read_reply(p.t, number=4))
            if suffix_in_reply:
                p.emit(reply+b"{")
                self.refused(p, prefix=reply+b"{")
            else:
                p.emit(reply)
                obs = p.pending.result(3)
                self.assertTrue(obs.current())
                p.emit(b"{")
                self.assertFalse(obs.current())
                p.conn.close()

    def test_zero_observed_user_and_literal_unicode_are_bounded_observations(self):
        p = Peer(self)
        blank = dict(ANSWER, text="\u2003")
        lifecycle = item_events(blank)
        p.batch(started(), replied())
        for record in lifecycle:
            p.emit((json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8"))
        p.batch(raw(), window(), terminal())
        obs = p.finish()
        self.assertEqual(obs.terminal_view, "notLoaded")
        state = p.conn.snapshot()
        self.assertIn("\u2003".encode("utf-8"), state["raw"]["stdout"])
        self.assertEqual(state["census"], "UNBOUND")

    def test_reordered_negative_and_future_reads_preserve_partial_bytes(self):
        for clock, mode in (("monotonic_ns", "rollback"), ("time_ns", "negative"),
                            ("time_ns", "future"), ("monotonic_ns", "future")):
            with self.subTest(clock=clock, mode=mode):
                p = Peer(self)
                p.batch(started())
                p.until(lambda s: WIRE(started()) in s["raw"]["stdout"])
                now = getattr(time, clock)()
                samples = [now + 1000000000, now] if mode == "future" else [-1, -1] if mode == "negative" else [1, 1]
                with patch.object(time, clock, side_effect=samples):
                    p.emit(b'{"partial":')
                    p.until(lambda s: bool(s["first_failure"]))
                self.refused(p, "ingress clocks", b'{"partial":')

    def test_freshness_at_designated_reply_and_raw_window_wall_order(self):
        for clock in ("time_ns", "monotonic_ns"):
            with self.subTest(clock=clock):
                p = Peer(self)
                p.batch(*joined(), raw(), window(), terminal())
                p.read_request()
                value = getattr(time, clock)() + 31000000000
                with patch.object(time, clock, return_value=value):
                    p.batch(metadata.read_reply(p.t, number=4))
                    self.refused(p, "cutoff")
        p = Peer(self)
        p.batch(*joined(), raw())
        p.until(lambda s: WIRE(raw()) in s["raw"]["stdout"])
        earlier = time.time_ns() - 1000000000
        with patch.object(time, "time_ns", return_value=earlier):
            p.batch(window())
            self.refused(p, "WINDOW", WIRE(window()))

    def test_record_bound_counts_the_designated_reply(self):
        for extra in (0, 1):
            p = Peer(self, request_limit=4)
            records = [*joined(), raw(), window(), terminal()]
            # Limit 64 includes this turn's designated metadata reply.
            ancillary = read_state({"revision": "r", "firstUnread": None})
            # The sequence exceeds one OS read. Keep the terminal last so a
            # partial ancillary frame cannot independently refuse read reservation.
            p.batch(*records[:-1], *([ancillary] * (63 - len(records) + extra)), records[-1])
            if extra:
                p.read_request()
                reply = metadata.read_reply(p.t, number=4)
                p.batch(reply)
                self.refused(p, "record ceiling", WIRE(reply))
            else:
                self.assertEqual(len(p.finish().records), 64)
                p.conn.close()

    def test_conflicting_turn_ids_clocks_and_second_user_refuse(self):
        bad_terminal = terminal()
        bad_terminal["params"]["turn"]["startedAt"] = 999
        initial = started()
        initial["params"]["turn"]["startedAt"] = 123
        cases = [
            [initial, replied(), raw(), window(), bad_terminal],
            [started(), {"id": 3, "result": {"turn": dict(running(), rootTurnId="different")}}],
            [started(), {"id": 3, "result": {"turn": dict(running(), id="different")}}],
            [event("turn/started", turn=dict(running(), durationMs=True))],
            [*joined(), item_events(dict(USER, id="second"))[0]],
            [started(), replied(), item_events(USER)[0], item_events(dict(USER, content=[dict(INPUT, text="other")]))[1]],
        ]
        for sequence in cases:
            with self.subTest(last=sequence[-1]):
                p = Peer(self)
                p.batch(*sequence)
                self.refused(p)

    def test_event_before_full_turn_write_and_insufficient_capture(self):
        p = Peer(self, begin=False, pipe_size=4096)
        pending = p.call(lambda: p.conn.observe_turn("x" * 8192))
        p.until(lambda s: 0 < s["pending_written"] < s["pending_bytes"])
        p.batch(raw())
        with self.assertRaisesRegex(ValueError, "outside written turn"):
            pending.result(3)
        snap = p.conn.snapshot()
        self.assertIn(WIRE(raw()), snap["raw"]["stdout"])
        self.assertLess(snap["pending_written"], snap["pending_bytes"])
        self.assertNotIn(b'"method":"thread/read"', snap["raw"]["stdin"])
        p.conn.close()
        p = Peer(self, begin=False, capture_limit=4096)
        outgoing = p.conn.snapshot()["raw"]["stdin"]
        with self.assertRaisesRegex(ValueError, "insufficient capture"):
            p.conn.observe_turn("x" * 4096)
        self.assertEqual(p.conn.snapshot()["raw"]["stdin"], outgoing)

    def test_clock_age_rechecked_after_return(self):
        for clock, change in (("time_ns", -31_000_000_000), ("monotonic_ns", -31_000_000_000),
                              ("time_ns", 31_000_000_000), ("monotonic_ns", 31_000_000_000)):
            with self.subTest(clock=clock, change=change):
                p = Peer(self)
                p.batch(*joined(), dict(raw(), emittedAtMs=2**63-1), window(), terminal())
                obs = p.finish()
                real = getattr(time, clock)()
                with patch.object(time, clock, return_value=real+change):
                    self.assertFalse(obs.current())
                self.assertFalse(obs.current())
                self.assertIsNotNone(p.conn.snapshot()["first_failure"])
                p.conn.close()


if __name__ == "__main__":
    unittest.main()
