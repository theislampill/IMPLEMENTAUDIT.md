#!/usr/bin/env python3
"""Portable fault controls for the actual native-health effect journal.

Only the journal and a no-I/O sender double execute. DG18_JOURNAL_SOURCE_ROOT
selects the source under test for original/final comparisons; it is fixture-only.
"""
import contextlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest import mock

ROOT = Path(os.environ.get("DG18_JOURNAL_SOURCE_ROOT", Path(__file__).resolve().parents[2]))
ENTRY = ROOT / "scripts/native-health-entry.py"
SPEC = importlib.util.spec_from_file_location("journal_actual_entry", ENTRY)
entry = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(entry)
PARAMS = {"threadId": "fixture-thread", "model": "inert-fixture", "input": [{"type": "text", "text": "fixture"}]}


class FaultStream:
    """Real temporary file with bounded transport-level journal write faults."""
    def __init__(self, stream, *, mode=None, token=None, maximum=None):
        self.stream, self.mode, self.token, self.maximum = stream, mode, token, maximum
        self.injected = False

    def __getattr__(self, name):
        return getattr(self.stream, name)

    def write(self, raw):
        raw = bytes(raw)
        if self.maximum is not None:
            return self.stream.write(raw[:self.maximum])
        if not self.injected and (self.token is None or self.token in raw):
            self.injected = True
            if self.mode == "before":
                raise OSError("injected write failure")
            if self.mode == "after":
                self.stream.write(raw)
                raise OSError("injected uncertain write completion")
            if self.mode == "partial":
                self.stream.write(raw[:7])
                raise OSError("injected partial write failure")
            if self.mode == "zero":
                return 0
            if self.mode == "none":
                return None
            if self.mode == "oversized":
                return len(raw) + 1
        return self.stream.write(raw)


class Sender:
    def __init__(self, *, error=None):
        self.calls, self.error = [], error
        self._request, self._written = None, False

    def call(self, method, params, deadline):
        self.calls.append((method, params))
        self._request, self._written = {"id": 1, "method": method}, True
        if self.error is not None:
            raise self.error
        return {"turn": {"id": "fixture-turn"}}


class JournalDurabilityControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "journal.jsonl"
        self.journal = entry.EffectJournalV1(self.path)
        self.sender = Sender()

    def tearDown(self):
        with contextlib.suppress(BaseException):
            self.journal._stream.close()
        self.temp.cleanup()

    def intend(self):
        self.journal.intend("TURN_START", "turn/start", authority_sha256="f" * 64)

    def attempted(self):
        self.intend()
        self.journal.attempted("TURN_START")

    def final(self):
        value = self.journal.close("STOPPED_FOR_CONSTRUCTED_CONTROL")
        records = [json.loads(row) for row in self.path.read_bytes().splitlines()]
        self.assertEqual(records[-1]["kind"], "FINAL")
        self.assertEqual(records[-1]["effects"], value["effects"])
        return value

    def send(self):
        return entry.send_turn_once_v1(self.sender, PARAMS, 123, self.journal, scope=entry.SCOPE_FULL)

    def fault(self, mode, token=None):
        self.journal._stream = FaultStream(self.journal._stream, mode=mode, token=token)

    def test_normal_send_has_durable_attempt_before_sender(self):
        self.intend()
        original = self.sender.call
        observed = []
        def call(*args):
            rows = [json.loads(row) for row in self.path.read_bytes().splitlines()]
            self.assertEqual(rows[-1]["state"], "ATTEMPTED")
            observed.append(len(rows))
            return original(*args)
        self.sender.call = call
        self.assertEqual(self.send(), "fixture-turn")
        self.assertEqual(len(observed), 1)
        self.assertEqual(self.final()["effects"], {"TURN_START": "CONFIRMED"})

    def test_attempt_fsync_failure_prevents_send_and_replay(self):
        self.intend()
        with mock.patch.object(entry.os, "fsync", side_effect=OSError("fsync failed")):
            with self.assertRaises(OSError):
                self.send()
        self.assertEqual(self.sender.calls, [])
        with self.assertRaises(entry.EntryStop):
            self.send()
        self.assertEqual(self.final()["effects"], {"TURN_START": "UNKNOWN"})

    def test_intent_write_failure_blocks_later_attempt(self):
        self.fault("before", b'"state":"INTENDED"')
        with self.assertRaises(OSError):
            self.intend()
        with self.assertRaises(entry.EntryStop):
            self.send()
        self.assertEqual(self.sender.calls, [])
        self.assertEqual(self.final()["effects"], {"TURN_START": "UNKNOWN"})

    def test_plain_settlement_write_failure_cannot_confirm(self):
        self.attempted()
        self.fault("before", b'"state":"CONFIRMED"')
        with self.assertRaises(OSError):
            self.journal.settle("TURN_START", "CONFIRMED", turn_id="fixture-turn")
        self.assertEqual(self.final()["effects"], {"TURN_START": "UNKNOWN"})

    def test_plain_settlement_fsync_failure_cannot_confirm(self):
        self.attempted()
        with mock.patch.object(entry.os, "fsync", side_effect=OSError("fsync failed")):
            with self.assertRaises(OSError):
                self.journal.settle("TURN_START", "CONFIRMED", turn_id="fixture-turn")
        self.assertEqual(self.final()["effects"], {"TURN_START": "UNKNOWN"})

    def test_uncertain_complete_write_does_not_become_confirmed(self):
        self.attempted()
        self.fault("after", b'"state":"CONFIRMED"')
        with self.assertRaises(OSError):
            self.journal.settle("TURN_START", "CONFIRMED", turn_id="fixture-turn")
        self.assertEqual(self.final()["effects"], {"TURN_START": "UNKNOWN"})

    def test_failed_settlement_cannot_be_settled_again(self):
        self.attempted()
        self.fault("before", b'"state":"CONFIRMED"')
        with self.assertRaises(OSError):
            self.journal.settle("TURN_START", "CONFIRMED")
        with self.assertRaises(entry.EntryStop):
            self.journal.settle("TURN_START", "CONFIRMED")
        self.assertEqual(self.final()["effects"], {"TURN_START": "UNKNOWN"})

    def test_plain_reconciliation_write_failure_cannot_retain(self):
        self.attempted()
        self.journal.settle("TURN_START", "UNKNOWN")
        self.fault("before", b'"kind":"RECONCILIATION"')
        with self.assertRaises(OSError):
            self.journal.reconcile("TURN_START", "RETAINED", source_oid="fixture-readback")
        self.assertEqual(self.final()["reconciled"], {"TURN_START": "UNKNOWN"})

    def test_plain_reconciliation_fsync_failure_cannot_retain(self):
        self.attempted()
        self.journal.settle("TURN_START", "UNKNOWN")
        with mock.patch.object(entry.os, "fsync", side_effect=OSError("fsync failed")):
            with self.assertRaises(OSError):
                self.journal.reconcile("TURN_START", "RETAINED", source_oid="fixture-readback")
        self.assertEqual(self.final()["reconciled"], {"TURN_START": "UNKNOWN"})

    def test_failed_reconciliation_is_not_repeatable(self):
        self.attempted()
        self.journal.settle("TURN_START", "UNKNOWN")
        self.fault("before", b'"kind":"RECONCILIATION"')
        with self.assertRaises(OSError):
            self.journal.reconcile("TURN_START", "RETAINED")
        with self.assertRaises(entry.EntryStop):
            self.journal.reconcile("TURN_START", "RETAINED")
        self.assertEqual(self.final()["reconciled"], {"TURN_START": "UNKNOWN"})

    def test_safely_settlement_counts_failure_once(self):
        self.attempted()
        self.fault("before", b'"state":"CONFIRMED"')
        self.assertFalse(self.journal.settle_safely("TURN_START", "CONFIRMED"))
        self.assertEqual(self.journal.write_failures, 1)
        self.assertEqual(self.final()["effects"], {"TURN_START": "UNKNOWN"})

    def test_safely_attempt_failure_counts_once_and_stays_spent(self):
        self.intend()
        self.fault("before", b'"state":"ATTEMPTED"')
        self.assertFalse(self.journal.attempted_safely("TURN_START"))
        self.assertEqual(self.journal.write_failures, 1)
        with self.assertRaises(entry.EntryStop):
            self.send()
        self.assertEqual(self.sender.calls, [])
        self.assertEqual(self.final()["effects"], {"TURN_START": "UNKNOWN"})

    def test_event_write_failure_closes_new_effect_admission(self):
        self.fault("before", b'"kind":"OWNER_BOUNDARY"')
        self.assertFalse(self.journal.event_safely("OWNER_BOUNDARY"))
        with self.assertRaises(entry.EntryStop):
            self.intend()
        self.assertEqual(self.sender.calls, [])
        self.assertEqual(self.journal.write_failures, 1)

    def test_positive_short_writes_complete_each_jsonl_record(self):
        self.journal._stream = FaultStream(self.journal._stream, maximum=3)
        self.journal.event("UNICODE", value="café λ")
        self.intend()
        self.assertEqual(self.send(), "fixture-turn")
        self.assertEqual(self.final()["effects"], {"TURN_START": "CONFIRMED"})
        self.assertEqual(self.journal.write_failures, 0)

    def _bad_count(self, mode):
        self.intend()
        self.fault(mode, b'"state":"ATTEMPTED"')
        with self.assertRaises(OSError):
            self.send()
        self.assertEqual(self.sender.calls, [])
        with self.assertRaises(entry.EntryStop):
            self.send()
        self.assertEqual(self.final()["effects"], {"TURN_START": "UNKNOWN"})

    def test_zero_progress_write_prevents_send(self):
        self._bad_count("zero")

    def test_none_progress_write_prevents_send(self):
        self._bad_count("none")

    def test_impossible_write_count_prevents_send(self):
        self._bad_count("oversized")

    def test_partial_write_failure_blocks_any_further_effect(self):
        self.intend()
        self.fault("partial", b'"state":"ATTEMPTED"')
        with self.assertRaises(OSError):
            self.send()
        with self.assertRaises(entry.EntryStop):
            self.journal.intend("ANOTHER_TURN", "turn/start")
        self.assertEqual(self.sender.calls, [])
        self.assertEqual(self.journal.effects["TURN_START"]["state"], "ATTEMPTED")
        self.assertEqual(self.journal.write_failures, 1)
        # A physical partial line is retained as damaged evidence, not claimed as complete JSONL.

    def test_keyboard_interrupt_during_settlement_stays_unknown(self):
        self.attempted()
        with mock.patch.object(entry.os, "fsync", side_effect=KeyboardInterrupt()):
            with self.assertRaises(KeyboardInterrupt):
                self.journal.settle("TURN_START", "CONFIRMED")
        self.assertEqual(self.final()["effects"], {"TURN_START": "UNKNOWN"})

    def test_lost_reply_is_one_send_readback_only(self):
        self.intend()
        self.sender.error = TimeoutError("reply lost")
        with self.assertRaises(entry.EntryStop) as refused:
            self.send()
        self.assertTrue(refused.exception.unknown)
        with self.assertRaises(entry.EntryStop):
            self.send()
        self.journal.reconcile("TURN_START", "RETAINED", owner_readback="constructed exact owner result")
        self.assertEqual(len(self.sender.calls), 1)
        final = self.final()
        self.assertEqual(final["effects"], {"TURN_START": "UNKNOWN"})
        self.assertEqual(final["reconciled"], {"TURN_START": "RETAINED"})

    def test_scope_refusal_is_unchanged_and_sends_nothing(self):
        with self.assertRaises(entry.EntryStop):
            entry.send_turn_once_v1(self.sender, PARAMS, 123, self.journal, scope=entry.SCOPE_STAGE_A_ONLY)
        self.assertEqual(self.sender.calls, [])
        self.assertEqual(self.journal.effects, {})
        self.assertEqual(entry.FULL_SCOPE_UNACKNOWLEDGED,
                         "FULL_SCOPE_REFUSED_MODEL_TURN_AUTHORITY_SCHEMA_UNADOPTED")

    def test_existing_journal_cannot_be_reopened(self):
        with self.assertRaises(FileExistsError):
            entry.EffectJournalV1(self.path)


if __name__ == "__main__":
    unittest.main()
