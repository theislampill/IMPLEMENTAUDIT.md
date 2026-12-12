#!/usr/bin/env python3
"""Offline controls for the bounded native health/input entry composition.

No Codex binary, model, network or real app-server is used. Live-loop tests
drive the REAL prospective OwnedStdioLoop and the REAL strict ledger
(OwnedStdioQuiescenceV1) against native_health_entry_stub_app_server.py.
Orchestrator tests substitute only the owner objects named in each test and
assert which existing effects were never reached.
"""
import contextlib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / 'skills/implementaudit/scripts'
PROSPECTIVE = REPO / 'source-peers/native-runtime/prospective-or'
OR_SOURCE_TEMPLATE = PROSPECTIVE / 'compaction-source-owner-codex-app.py'
HELPER = REPO / 'source-peers/native-runtime/skills/implementaudit/scripts/bounded_source_owner.py'
STUB = Path(__file__).resolve().with_name('native_health_entry_stub_app_server.py')
PROVISION = REPO / 'scripts/native-entry-provision.py'
ENTRY = REPO / 'scripts/native-health-entry.py'
THREAD = '0193a8d0-0000-7000-8000-00000000c0de'
WINDOWS = os.name == 'nt'


OWNER_EOF = {'eof_observed': True, 'by': 'reader', 'bytes_after_close': 0, 'read_end_open': False,
             'probe_error': None, 'eof_by_cutoff': True, 'release_pending': False}

# Harness helpers: creation-bound identity reads of processes the harness itself started (never used to act).
PROCESS_HELPERS = r'''
def creation_of(handle):
    import ctypes
    from ctypes import wintypes
    times = [wintypes.FILETIME() for _ in range(4)]
    ctypes.windll.kernel32.GetProcessTimes(wintypes.HANDLE(int(handle)), *[ctypes.byref(t) for t in times])
    return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
def alive(pid):
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    handle = kernel32.OpenProcess(0x00100000, False, pid)
    if not handle:
        return False
    try:
        return kernel32.WaitForSingleObject(handle, 0) == 258
    finally:
        kernel32.CloseHandle(handle)
'''


def _kernel32():
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    return ctypes, wintypes, kernel32


def _exact_process_gone(pid, creation, timeout):
    """Independent observation from OUTSIDE the private Job: True once the exact process (PID plus creation time)
    has exited within `timeout`; False if it is still running; None if it cannot be observed."""
    ctypes, wintypes, kernel32 = _kernel32()
    handle = kernel32.OpenProcess(0x00100000 | 0x1000, False, pid)  # SYNCHRONIZE | QUERY_LIMITED_INFORMATION
    if not handle:
        return True if ctypes.get_last_error() == 87 else None  # 87: no process object with this PID remains.
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        if not kernel32.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]):
            return None
        if ((times[0].dwHighDateTime << 32) | times[0].dwLowDateTime) != creation:
            return True  # The PID names a later process: the exact one is gone.
        return kernel32.WaitForSingleObject(handle, int(timeout * 1000)) == 0
    finally:
        kernel32.CloseHandle(handle)


class _HeldProcess:
    """A SYNCHRONIZE handle the TEST holds on a fixture process it observes (never used to act on it)."""

    def __init__(self, pid):
        self.ctypes, _w, self.kernel32 = _kernel32()
        self.handle = self.kernel32.OpenProcess(0x00100000, False, pid)

    def gone_within(self, seconds):
        return bool(self.handle) and self.kernel32.WaitForSingleObject(self.handle, int(seconds * 1000)) == 0

    def close(self):
        if self.handle:
            self.kernel32.CloseHandle(self.handle)
            self.handle = None


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


entry = _load('native_health_entry_under_test', ENTRY)
claim = _load('native_health_entry_claim_under_test', SCRIPTS / 'claim-run-rotation.py')
OWNER = REPO / 'scripts/native-job-owner.py'
JOIN = REPO / 'scripts/native-owner-join.py'
BINDING = REPO / 'scripts/native-owner-binding.py'
OPERATION_ENV = 'IMPLEMENTAUDIT_OWNER_OPERATION_V1'
E2E_RUN, E2E_OP = 'run-nhe', 'op-nhe'
join_module = _load('native_health_entry_join_under_test', JOIN)


def _canonical_ascii(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)


def _binding(seconds=60.0, *, elapsed=0.0, run=E2E_RUN, op=E2E_OP):
    """An owner operation binding as admit_owner_operation_v1 returns it (for in-process injection only)."""
    cutoff = int(seconds * 1000)
    started = time.monotonic_ns() - int(elapsed * 1e9)
    return {'schema': 'implementaudit.native-owner-operation.v1', 'run_id': run, 'operation_id': op,
            'owner_pid': 1, 'owner_creation_filetime': 1, 'performance_profile': None,
            'started_monotonic_ns': started, 'deadline_monotonic_ns': started + cutoff * 1_000_000,
            'cutoff_ms': cutoff}


def _refusal(code):
    return entry.owner_binding_module_v1().OwnerOperationRefused(code)


def _under_owner(directory, driver_argv, *, cutoff_ms, run=E2E_RUN, op=E2E_OP):
    """Run `driver_argv` as the DIRECT child of the real outside owner (scripts/native-job-owner.py).

    Returns code (owner exit), record (owner record bytes or None), out (driver stdout text), stderr (owner)."""
    record = Path(directory) / 'OWNER.json'
    argv = [sys.executable, '-I', str(OWNER), '--run-id', run, '--operation-id', op, '--record', str(record),
            '--cutoff-ms', str(cutoff_ms), '--stdout', str(Path(directory) / 'driver.out'),
            '--stderr', str(Path(directory) / 'driver.err'), '--cwd', str(directory), '--'] + list(driver_argv)
    done = subprocess.run(argv, capture_output=True, text=True, timeout=cutoff_ms / 1000 + 90)
    out = Path(directory) / 'driver.out'
    err = Path(directory) / 'driver.err'
    return types.SimpleNamespace(
        code=done.returncode, record=record.read_bytes() if record.exists() else None,
        out=out.read_text(errors='replace') if out.exists() else '',
        stderr=done.stderr[-2000:] + (err.read_text(errors='replace')[-3000:] if err.exists() else ''))


def _join_journal(journal_path, record, run=E2E_RUN, op=E2E_OP):
    journal_path = Path(journal_path)
    raw = journal_path.read_bytes() if journal_path.exists() else None
    return join_module.classify_journal(raw, record, run, op)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


_COMPAT_CSO = None


def _installation_receipt(binary, release='0.175.0'):
    """A constructed vendor installation receipt (as Pro's provision fixture): synthetic provenance, never actual."""
    return {'schema': 'implementaudit.codex-vendor-installation-receipt.v1',
            'artifact': {'release': release, 'platform': 'windows-x86_64', 'bytes': binary['bytes'],
                         'sha256': binary['sha256']},
            'method': 'OPENAI_VENDOR_MANAGED_INSTALLATION',
            'evidence': [{'locator': 'fixture:constructed-installation-not-actual-provenance', 'sha256': 'e' * 64}],
            'authority_ceiling': 'NONE'}


def _compatibility_record(binary, release='0.175.0', receipt_pin=None):
    """The CSO's own v2 runtime selection over a constructed artifact: no support verdict, never a grant."""
    global _COMPAT_CSO
    if _COMPAT_CSO is None:
        _COMPAT_CSO = _load('_nhe_compat_cso', OR_SOURCE_TEMPLATE)
    pin = receipt_pin or {'path': str(Path(tempfile.gettempdir()).resolve() / 'constructed-installation-receipt.json'),
                          'bytes': 1, 'sha256': 'b' * 64}
    return _COMPAT_CSO.owned_stdio_runtime_selection_v2(
        {'release': release, 'platform': 'windows-x86_64', 'bytes': binary['bytes'], 'sha256': binary['sha256']},
        dict(pin))


def _installation_receipt_file(directory, binary=None):
    path = Path(directory).resolve() / 'installation-receipt.json'
    path.write_bytes(json.dumps(_installation_receipt(binary or {'bytes': 1, 'sha256': 'a' * 64}),
                                sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii'))
    return path


class _Live:
    """Real loop + real strict ledger over the offline stub child."""

    def __init__(self, mode, directory):
        self.directory = Path(directory)
        self.source = _load('_nhe_strict_source_' + mode, OR_SOURCE_TEMPLATE)
        self.transport = _load('_nhe_strict_loop_' + mode, PROSPECTIVE / 'owned_stdio_loop.py')
        self.process = subprocess.Popen([sys.executable, '-I', '-B', str(STUB), mode, str(self.directory),
                                         str(self.directory / 'rollout.jsonl')],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.loop = self.transport.OwnedStdioLoop(self.process, self.source, emit=lambda event: None, mode='strict')
        deadline = time.monotonic() + 10
        self.loop.call('initialize', {}, deadline)
        self.loop.notify('initialized', {}, deadline)
        self.loop.call('thread/start', {'cwd': str(self.directory), 'experimentalRawEvents': True}, deadline)

    def count(self, name):
        path = self.directory / name
        return len(path.read_text().splitlines()) if path.exists() else 0

    def received(self, method):
        path = self.directory / 'received.log'
        return path.read_text().splitlines().count(method) if path.exists() else 0

    def close(self):
        try:
            self.loop.close(time.monotonic() + 5)
        finally:
            if self.process.poll() is None:
                self.process.kill()
            self.process.wait(5)


PARAMS = {'model': 'stub-model', 'threadId': THREAD, 'input': [{'type': 'text', 'text': 'health ping'}]}


class StrictLedgerTurnControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='nhe-live-')
        self.directory = Path(self.temporary.name).resolve()
        self.journal = entry.EffectJournalV1(self.directory / 'journal.jsonl')

    def tearDown(self):
        with contextlib.suppress(Exception):
            self.journal._stream.close()
        self.temporary.cleanup()

    def test_positive_control_one_tool_free_turn_terminal_and_closing_read(self):
        live = _Live('normal', self.directory)
        try:
            self.journal.intend('TURN_START', 'turn/start')
            deadline = time.monotonic() + 10
            turn = entry.send_turn_once_v1(live.loop, PARAMS, deadline, self.journal, scope=entry.SCOPE_FULL)
            entry.await_terminal_v1(live.loop, THREAD, turn, deadline, self.journal)
            self.assertEqual(turn, 'turn-stub-1')
            self.assertEqual(live.loop.ledger._last_completed, turn)
            self.assertIsNone(live.loop.ledger._failure)
            self.assertEqual(self.journal.effects['TURN_START']['state'], 'CONFIRMED')
            self.assertEqual(live.count('turn-start.count'), 1)
        finally:
            live.close()

    def test_positive_control_armed_observation_is_produced_fresh_and_fenced(self):
        # The entry exists to produce a native observation: arm it exactly as the selected
        # owner does (arm_next_rotation_observation_v1), then send the one turn through the driver.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from native_input_adapter_test import THREAD as A_THREAD, TURN as A_TURN, binding, exact, reported_window, terminal
        raw = exact()
        raw['params']['usageMetadata'] = None
        (self.directory / 'frames.json').write_text(json.dumps([raw, reported_window(), terminal()]))
        live = _Live('frames', self.directory)
        try:
            native = claim.projection_helper().native_inputs_module_v1()
            nomination = binding()
            del nomination['turn_id']
            params = dict(PARAMS, threadId=A_THREAD)
            live.loop.arm_next_rotation_observation_v1(params, nomination, native.NativeInputState)
            self.journal.intend('TURN_START', 'turn/start')
            deadline = time.monotonic() + 10
            turn = entry.send_turn_once_v1(live.loop, params, deadline, self.journal, scope=entry.SCOPE_FULL)
            entry.await_terminal_v1(live.loop, A_THREAD, turn, deadline, self.journal)
            state = live.loop.native_state
            self.assertEqual(turn, A_TURN)
            self.assertIsNotNone(state, 'no observation was armed and produced')
            self.assertEqual(state._snapshot['usage'], raw['params']['usage'])
            self.assertEqual(state._reported_window['model_context_window'], 258400)
            ages = entry.check_observation_fresh_v1(state, now_wall_ms=time.time_ns() // 1_000_000,
                                                    now_mono_ns=time.monotonic_ns())
            self.assertTrue(all(0 <= age <= 30000 for age in ages.values()), ages)
            fence = live.loop.rotation_observation_fence_v1(state)
            self.assertEqual((fence.thread_id, fence.turn_id), (A_THREAD, A_TURN))
            self.assertEqual(live.count('turn-start.count'), 1)
        finally:
            live.close()

    def test_tool_or_compaction_item_fails_closed_on_strict_ledger(self):
        for mode, item in (('tool_item', 'commandExecution'), ('compaction_item', 'contextCompaction')):
            with self.subTest(item=item):
                directory = self.directory / mode
                directory.mkdir()
                journal = entry.EffectJournalV1(directory / 'journal.jsonl')
                live = _Live(mode, directory)
                try:
                    journal.intend('TURN_START', 'turn/start')
                    deadline = time.monotonic() + 10
                    with self.assertRaises(entry.EntryStop) as stopped:
                        turn = entry.send_turn_once_v1(live.loop, PARAMS, deadline, journal, scope=entry.SCOPE_FULL)
                        entry.await_terminal_v1(live.loop, THREAD, turn, deadline, journal)
                    self.assertTrue(stopped.exception.unknown)
                    # First refusal is retained by the loop; disconnect() later overwrites the ledger field.
                    self.assertIsInstance(live.loop._failure, live.source.QuiescenceRefusal)
                    self.assertEqual(str(live.loop._failure), 'TOOLS_OR_UNKNOWN_ITEM_NOT_ADMITTED')
                    self.assertIn(stopped.exception.code, ('STRICT_LEDGER_FAILED_CLOSED:TOOLS_OR_UNKNOWN_ITEM_NOT_ADMITTED',
                                                           'TURN_START_DELIVERED_REPLY_UNKNOWN'))
                    self.assertIsNotNone(live.loop.ledger._failure)
                    self.assertIsNone(live.loop.ledger._last_completed)
                    self.assertEqual(live.received('turn/start'), 1)
                    with self.assertRaises(ValueError):  # Sticky: no further request is admitted.
                        live.loop.call('thread/read', {'threadId': THREAD}, time.monotonic() + 2)
                finally:
                    live.close()
                    journal._stream.close()

    def test_uncertain_delivery_after_written_is_unknown_and_never_resent(self):
        live = _Live('silent_turn', self.directory)
        try:
            self.journal.intend('TURN_START', 'turn/start')
            with self.assertRaises(entry.EntryStop) as stopped:
                entry.send_turn_once_v1(live.loop, PARAMS, time.monotonic() + 1.5, self.journal, scope=entry.SCOPE_FULL)
            self.assertEqual(stopped.exception.code, 'TURN_START_DELIVERED_REPLY_UNKNOWN')
            self.assertTrue(stopped.exception.unknown)
            self.assertTrue(live.loop._written)
            self.assertEqual(self.journal.effects['TURN_START']['state'], 'UNKNOWN')
            with self.assertRaisesRegex(entry.EntryStop, 'EFFECT_REPLAY_REFUSED'):
                self.journal.attempted('TURN_START')
            with self.assertRaisesRegex(entry.EntryStop, 'EFFECT_SETTLEMENT_INVALID'):
                self.journal.settle('TURN_START', 'REFUSED_BEFORE_EFFECT', never_reached_effect=True)
            with self.assertRaises(ValueError):  # The owned sender is sticky-failed.
                live.loop.call('turn/start', PARAMS, time.monotonic() + 2)
            time.sleep(0.3)
            self.assertEqual(live.count('turn-start.count'), 1)
            self.assertEqual(live.received('turn/start'), 1)
            final = self.journal.close('STOPPED_UNKNOWN')
            self.assertEqual(final['unknown'], ['TURN_START'])
        finally:
            live.close()


PIPE_HARNESS = r'''
import importlib.util, json, subprocess, sys, time, types
from pathlib import Path
entry_path, stub, template, loop_path, mode, directory = sys.argv[1:7]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module
entry = load('nhe_pipe_entry', entry_path)
source, transport = load('nhe_pipe_source', template), load('nhe_pipe_loop', loop_path)
process = subprocess.Popen([sys.executable, '-I', '-B', stub, mode, directory, directory + '/rollout.jsonl'],
                           stdin=subprocess.PIPE, stdout=subprocess.PIPE)
loop = transport.OwnedStdioLoop(process, source, emit=lambda event: None, mode='strict')
deadline = time.monotonic() + 10
loop.call('initialize', {}, deadline)
loop.notify('initialized', {}, deadline)
loop.call('thread/start', {'cwd': directory, 'experimentalRawEvents': True}, deadline)
# Drain the trailing thread/started frame (ordered before this reply) so the reader is
# deterministically blocked on the pipe at close; a late frame otherwise ends the reader.
loop.call('thread/read', {'threadId': loop.ledger._thread}, deadline)
close_error = close_result = None
(Path(directory) / 'close-started').write_text('1')  # late_byte: the holder writes one byte now.
try:
    close_result = loop.close(time.monotonic() + 4)
except BaseException as exc:
    close_error = exc
at_close = {'stdout_closed': process.stdout.closed, 'reader_alive': loop._reader.is_alive()}
journal = entry.EffectJournalV1(Path(directory) / 'journal.jsonl')
runner = entry.NativeHealthEntryV1(owners=None, operator=None, journal=journal, binding=None,
                                   controller='fixture', operation='fixture', scope=entry.SCOPE_FULL,
                                   acknowledge_unadopted_model_turn_authority=True)
runner._close_error = close_error
runner._producer = types.SimpleNamespace(process=process, loop=loop)  # What the launcher yields: host + loop.
started = time.monotonic()
result = runner._retire()
elapsed = time.monotonic() - started
pid_file, respawned = Path(directory) / 'grandchild.pid', Path(directory) / 'respawn.pids'
if mode == 'respawn':
    # D7: nothing in the driver ends the chain, so its precondition (it has respawned) is awaited here, bounded,
    # before the driver exits and leaves the live chain to the owner.
    respawn_end = time.monotonic() + 15
    while time.monotonic() < respawn_end and (
            not respawned.exists() or len(respawned.read_text().splitlines()) < 3):
        time.sleep(0.05)
print(json.dumps({'direct_child_exit': process.poll(), 'retirement': result, 'retire_seconds': elapsed,
                  'close_error': repr(close_error) if close_error else None, 'at_close': at_close,
                  'close_result': close_result,
                  'respawned': [int(line.split()[1]) for line in respawned.read_text().splitlines()]
                  if respawned.exists() else [],
                  'grandchild': int(pid_file.read_text().split()[0]) if pid_file.exists() else None}, default=str))
sys.stdout.flush()
'''


@unittest.skipUnless(WINDOWS, 'the outside owner is the only qualified family-retirement observer (Windows only)')
class DriverObservedPipeControls(unittest.TestCase):
    """D7: the driver reports only what it observed of the worker it spawned (exit, stdio EOF by its cutoff);
    every descendant is the outside owner's (scripts/native-job-owner.py), asserted on the owner record."""

    def _run(self, mode):
        with tempfile.TemporaryDirectory(prefix='nhe-pipe-', ignore_cleanup_errors=True) as temporary:
            directory = Path(temporary).resolve()
            owned = _under_owner(directory, [sys.executable, '-B', '-c', PIPE_HARNESS, str(ENTRY), str(STUB),
                                             str(OR_SOURCE_TEMPLATE), str(PROSPECTIVE / 'owned_stdio_loop.py'),
                                             mode, str(directory)], cutoff_ms=90000)
            self.assertIn(owned.code, (0, 10), owned.stderr)
            value = json.loads(owned.out.strip().splitlines()[-1])
            value['owner'] = json.loads(owned.record)
            return value

    def _assert_owner_retired(self, value, *pids, forced):
        record = value['owner']
        self.assertIs(record['RETIRED']['attested'], True, record['RETIRED'])
        if forced:
            self.assertEqual(record['FORCED']['reason'], 'RESIDUAL_MEMBERS_AFTER_DRIVER_EXIT')
        else:
            self.assertIsNone(record['FORCED'])
        exited = {member['pid'] for member in record['members'] if member['exit_code'] is not None}
        for pid in pids:
            self.assertIn(pid, exited)

    def test_positive_control_clean_worker_exit_is_observed(self):
        value = self._run('normal')
        self.assertIsNotNone(value['direct_child_exit'])
        retirement = value['retirement']
        self.assertEqual((retirement['scope'], retirement['disposition'], retirement['reasons']),
                         ('DRIVER_OBSERVED', 'WORKER_EXIT_OBSERVED', []))
        self.assertLess(value['retire_seconds'], 5)
        self._assert_owner_retired(value, forced=False)

    def test_surviving_descendant_is_invisible_to_the_driver_and_forced_by_the_owner(self):
        value = self._run('linger')
        self.assertIsNotNone(value['direct_child_exit'], 'the direct child must have exited for this control')
        # The driver observed only its own worker; it makes no claim about the descendant it cannot see.
        self.assertEqual(value['retirement']['disposition'], 'WORKER_EXIT_OBSERVED')
        self.assertNotIn('termination', value['retirement'])
        self._assert_owner_retired(value, value['grandchild'], forced=True)

    def test_descendant_holding_stdout_leaves_the_worker_exit_unobserved(self):
        value = self._run('hold_pipe')
        retirement = value['retirement']
        self.assertIn('owned stdio worker did not stop', retirement['close_error'])  # Kept, never erased.
        self.assertFalse(retirement['pipes_rejoined']['eof_observed'], retirement['pipes_rejoined'])
        self.assertEqual(retirement['disposition'], 'INCOMPLETE')
        self.assertIn('CLOSE_FAILED', retirement['reasons'])
        self.assertLess(value['retire_seconds'], 6)
        self._assert_owner_retired(value, value['grandchild'], forced=True)

    def test_respawning_descendants_are_retired_by_the_owner(self):
        value = self._run('respawn')
        self.assertGreater(len(value['respawned']), 1, 'the chain must have respawned for this control')
        self._assert_owner_retired(value, forced=True)

    def test_late_byte_during_a_successful_close_is_not_eof(self):
        # BLOCKING-1: a holder writes one byte while close() joins the reader; the join SUCCEEDS (no close error)
        # but the write end stays open. The stdio owner keeps the read end and its EOF evidence is still absent.
        value = self._run('late_byte')
        retirement = value['retirement']
        self.assertIsNone(value['close_error'])
        self.assertFalse(value['at_close']['reader_alive'])
        self.assertFalse(value['at_close']['stdout_closed'], 'the owner released the read end without EOF')
        # MAJOR-4 (round 4): a successful close() reports that it still owns an open read end without EOF.
        self.assertEqual((value['close_result']['read_end_open'], value['close_result']['eof_observed']), (True, False))
        self.assertFalse(retirement['pipes_at_close']['eof_observed'])
        # The holder lives on while the driver runs: no EOF, so the worker exit is never reported observed.
        self.assertFalse(retirement['pipes']['eof_observed'], retirement['pipes'])
        self.assertEqual(retirement['disposition'], 'INCOMPLETE')
        self._assert_owner_retired(value, value['grandchild'], forced=True)

    def test_reader_woken_by_late_data_is_not_eof(self):
        value = self._run('hold_pipe_wake')
        retirement = value['retirement']
        self.assertIn('owned stdio worker did not stop', retirement['close_error'])
        pipes = retirement['pipes_rejoined']
        # M1: late data is not EOF; the worker timeout is never cleared without the owner's own EOF evidence.
        self.assertFalse(pipes['eof_observed'], pipes)
        self.assertFalse(pipes['retired'], pipes)
        self.assertEqual(retirement['disposition'], 'INCOMPLETE')
        self._assert_owner_retired(value, value['grandchild'], forced=True)


@unittest.skipUnless(WINDOWS, 'PeekNamedPipe EOF evidence is Windows-only')
class PipeShutdownEvidenceControls(unittest.TestCase):
    """M1/BLOCKING-1: the STDIO OWNER keeps EOF evidence and the read end; a stopped reader is not EOF."""

    def _loop(self, read_fd):
        transport = _load('_nhe_eof_loop', PROSPECTIVE / 'owned_stdio_loop.py')
        loop = object.__new__(transport.OwnedStdioLoop)
        finished = threading.Thread(target=lambda: None)
        finished.start()
        finished.join()
        loop._reader = loop._writer = finished
        loop._input, loop._output = open(os.devnull, 'wb'), os.fdopen(read_fd, 'rb')
        loop._eof, loop._bytes_after_close, loop._eof_probe_error = None, 0, None
        loop._abandoned = False
        # Round 5 stop/release state (the real constructor sets the same fields).
        import queue
        loop._state_lock = threading.RLock()
        loop._condition = threading.Condition(loop._state_lock)
        loop._failure, loop.native_state, loop._live_producer, loop._closing = None, None, None, False
        loop.ledger = types.SimpleNamespace(disconnect=lambda: None)
        loop.source_owner = types.SimpleNamespace(QuiescenceRefusal=ValueError)
        loop._outgoing = queue.Queue(maxsize=1)
        loop._workers = {'reader': 'STARTED', 'writer': 'STARTED'}
        loop._stop_requested, loop._pending_streams, loop._eof_at, loop._finalize_deadline = False, [], None, None
        loop._worker_done, loop._release_errors = set(), []   # Round 6 fields (also set by the real constructor).
        loop._stream_release, loop._close_cutoff = {'stdin': 'OPEN', 'stdout': 'OPEN'}, None   # Round 7 fields.
        loop._eof_rejected = False
        self.addCleanup(lambda: loop._output.closed or loop._output.close())
        self.addCleanup(lambda: loop._input.closed or loop._input.close())
        return loop

    def _producer(self, loop):
        process = types.SimpleNamespace(pid=7, poll=lambda: 0, stdin=loop._input, stdout=loop._output)
        return types.SimpleNamespace(process=process, loop=loop)

    def test_held_write_end_is_not_eof_and_the_read_end_is_kept(self):
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, write_fd)
        os.write(write_fd, b'late data\n')
        loop = self._loop(read_fd)
        started = time.monotonic()
        evidence = loop.shutdown_v1(time.monotonic() + 0.5)
        self.assertLess(time.monotonic() - started, 1.5)
        self.assertEqual((evidence['eof_observed'], evidence['bytes_after_close'], evidence['read_end_open']),
                         (False, 10, True))
        self.assertFalse(loop._output.closed, 'custody of the read end was given up without EOF')

    def test_released_write_end_is_owner_observed_eof(self):
        read_fd, write_fd = os.pipe()
        os.write(write_fd, b'x')
        os.close(write_fd)
        loop = self._loop(read_fd)
        evidence = loop.shutdown_v1(time.monotonic() + 2)
        self.assertEqual((evidence['eof_observed'], evidence['by'], evidence['read_end_open']), (True, 'shutdown', False))
        self.assertTrue(loop._input.closed and loop._output.closed)

    def test_reads_are_clamped_to_the_byte_budget(self):
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, write_fd)
        os.write(write_fd, b'0123456789')
        loop = self._loop(read_fd)
        loop.EOF_DRAIN_MAX_BYTES = 4
        evidence = loop.shutdown_v1(time.monotonic() + 0.5)
        self.assertEqual((evidence['eof_observed'], evidence['bytes_after_close']), (False, 4))
        self.assertEqual(evidence['probe_error'], 'DRAIN_BOUND')

    def test_no_shutdown_work_starts_with_zero_budget(self):
        read_fd, write_fd = os.pipe()
        os.close(write_fd)  # EOF is available, but there is no budget left to observe it or to close anything.
        loop = self._loop(read_fd)
        evidence = loop.shutdown_v1(time.monotonic() - 1)
        self.assertFalse(evidence['eof_observed'])
        self.assertFalse(loop._input.closed or loop._output.closed)

    def test_continuous_data_cannot_extend_the_deadline(self):
        read_fd, write_fd = os.pipe()
        stop = threading.Event()

        def flood():
            while not stop.is_set():
                try:
                    os.write(write_fd, b'y' * 512)
                except OSError:
                    return
        writer = threading.Thread(target=flood, daemon=True)
        writer.start()
        self.addCleanup(lambda: (stop.set(), writer.join(5), os.close(write_fd)))
        loop = self._loop(read_fd)
        started = time.monotonic()
        evidence = loop.shutdown_v1(time.monotonic() + 0.5)
        self.assertLess(time.monotonic() - started, 1.5)
        self.assertFalse(evidence['eof_observed'])

    def test_worker_timeout_is_cleared_only_with_owner_eof_evidence(self):
        for released in (False, True):
            with self.subTest(released=released):
                read_fd, write_fd = os.pipe()
                if released:
                    os.close(write_fd)
                else:
                    self.addCleanup(os.close, write_fd)
                runner = entry.NativeHealthEntryV1(owners=None, operator=None, journal=None, binding=None,
                                                   controller='c', operation='o', scope=entry.SCOPE_FULL,
                                                   acknowledge_unadopted_model_turn_authority=True)
                runner._close_error = TimeoutError('owned stdio worker did not stop')
                runner._producer = self._producer(self._loop(read_fd))
                result = runner._retire_observed()
                self.assertEqual(result['pipes']['eof_observed'], released)
                self.assertEqual(result['disposition'], 'WORKER_EXIT_OBSERVED' if released else 'INCOMPLETE')

    def test_interrupt_during_pipe_shutdown_is_reraised_once_after_final(self):
        directory = Path(tempfile.mkdtemp(prefix='nhe-pipe-interrupt-'))
        self.addCleanup(shutil.rmtree, directory, True)
        journal = entry.EffectJournalV1(directory / 'journal.jsonl')
        runner = entry.NativeHealthEntryV1(owners=None, operator=None, journal=journal, binding=None,
                                           controller='c', operation='o', scope=entry.SCOPE_FULL,
                                           acknowledge_unadopted_model_turn_authority=True)

        def interrupted(deadline):
            raise KeyboardInterrupt('fixture interrupt during pipe shutdown')
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, write_fd)
        loop = self._loop(read_fd)
        loop.shutdown_v1 = interrupted
        runner._producer = self._producer(loop)

        def stop():
            raise entry.EntryStop('FIXTURE_STOP')
        runner._run_stage_a = stop
        with self.assertRaises(KeyboardInterrupt):
            runner.run()
        records = [json.loads(line) for line in (directory / 'journal.jsonl').read_text().splitlines()]
        self.assertEqual([r['kind'] for r in records].count('FINAL'), 1)
        retirement = records[-1]['retirement']
        self.assertEqual(retirement['disposition'], 'INCOMPLETE')
        self.assertIn('fixture interrupt during pipe shutdown', retirement['pipes']['shutdown_error'])


@unittest.skipUnless(WINDOWS, 'PeekNamedPipe EOF evidence is Windows-only')
class StdioFinalizationControls(unittest.TestCase):
    """Round 5: one prospective-OR cleanup custody (ARMED -> ATTACHED -> STOP_REQUESTED -> RELEASED). finish() releases
    cancellation and pins; it finalizes stdio only through an installed custody whose finalizer is the launcher
    (standalone OR). The health driver's custody is left to its own bounded stdio completion. Without
    custody (C02) finish() never looks up finalize_v1."""

    def _launcher(self):
        return _load('_nhe_finish_launcher', PROSPECTIVE / 'owned_stdio_or_start.py')

    def _producer(self, release_write_end, *, custody=True, delegate=False):
        helper = _load('_nhe_finish_helper', HELPER)
        read_fd, write_fd = os.pipe()
        if release_write_end:
            os.close(write_fd)
        else:
            self.addCleanup(os.close, write_fd)
            os.write(write_fd, b'held')
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        producer = object.__new__(helper.OwnedStdioLiveProducerV1)
        producer._cancelled, producer.signal, producer.held, producer.loop = threading.Event(), None, [], loop
        process = types.SimpleNamespace(pid=7, poll=lambda: 0, stdin=loop._input, stdout=loop._output)
        producer.process, loop.process = process, process
        state = None
        if custody:
            state = self._launcher().OrStdioCustodyV1(time.monotonic() + 30)
            if delegate:
                state.delegate_finalization_v1('HEALTH_DRIVER')
            state.admit_launch_v1()
            state.attach_v1(process)
            state.bind_v1(producer, loop)
            producer._or_custody = state
        return producer, loop, state

    def test_standalone_finish_abandons_a_read_end_without_eof_and_releases_it(self):
        producer, loop, custody = self._producer(release_write_end=False)
        started = time.monotonic()
        producer.finish()
        self.assertLess(time.monotonic() - started, producer.FINISH_STDIO_SECONDS + 1.0)
        evidence = loop.eof_evidence_v1()
        self.assertEqual((evidence['eof_observed'], evidence['abandoned'], evidence['read_end_open']), (False, True, False))
        self.assertTrue(loop._output.closed, 'finish() left the pipe held by a retained producer')
        self.assertEqual(custody.state, 'RELEASED')

    def test_standalone_finish_completes_with_eof_when_available(self):
        producer, loop, custody = self._producer(release_write_end=True)
        producer.finish()
        evidence = loop.eof_evidence_v1()
        self.assertEqual((evidence['eof_observed'], evidence['abandoned'], evidence['read_end_open']), (True, False, False))
        self.assertEqual(custody.state, 'RELEASED')

    def test_custody_delegated_to_the_health_driver_is_left_to_its_bounded_completion(self):
        producer, loop, custody = self._producer(release_write_end=False, delegate=True)
        producer.finish()
        self.assertFalse(loop._output.closed)
        self.assertFalse(loop.eof_evidence_v1()['abandoned'])
        self.assertEqual(custody.state, 'STOP_REQUESTED')  # Stop is requested; release is the driver's.
        custody.finalize_v1(time.monotonic() + 0.5)
        self.assertEqual((custody.state, loop._output.closed), ('RELEASED', True))

    def test_finish_without_custody_never_looks_up_a_finalizer(self):
        producer, loop, _custody = self._producer(release_write_end=False, custody=False)
        legacy = types.SimpleNamespace(close=lambda deadline: None)  # A C02-shaped loop: close() only.
        producer.loop = legacy
        producer.finish()  # Must not raise AttributeError for finalize_v1.
        self.assertTrue(producer._cancelled.is_set())

    def test_finalizer_wakes_and_joins_a_parked_writer_without_close(self):
        """W16 s4 control: close() is skipped entirely; the finalizer itself wakes and joins the writer parked in
        _outgoing.get(), releases the write end, and the read end is released by the owner."""
        directory = Path(tempfile.mkdtemp(prefix='nhe-parked-'))
        self.addCleanup(shutil.rmtree, directory, True)
        process = subprocess.Popen([sys.executable, '-I', '-B', str(STUB), 'normal', str(directory),
                                    str(directory / 'rollout.jsonl')], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

        def stop_stub():
            if process.poll() is None:
                process.kill()
            process.wait(10)
        self.addCleanup(stop_stub)
        transport = _load('_nhe_parked_loop', PROSPECTIVE / 'owned_stdio_loop.py')
        source = _load('_nhe_parked_source', OR_SOURCE_TEMPLATE)
        loop = transport.OwnedStdioLoop(process, source, emit=lambda event: None, mode='strict')
        self.addCleanup(lambda: loop._output.closed or loop._output.close())
        time.sleep(0.2)
        self.assertTrue(loop._writer.is_alive(), 'the writer must be parked for this control')
        started = time.monotonic()
        evidence = loop.finalize_v1(time.monotonic() + 3)
        self.assertLess(time.monotonic() - started, 4.5)
        self.assertFalse(loop._writer.is_alive(), 'the finalizer left the writer parked')
        self.assertTrue(loop._input.closed, 'the write end was not released after the writer stopped')
        end = time.monotonic() + 5
        while not loop._output.closed and time.monotonic() < end:
            time.sleep(0.02)
        self.assertTrue(loop._output.closed, evidence)
        self.assertFalse(loop.eof_evidence_v1()['release_pending'])

    def test_a_reader_blocked_at_the_deadline_is_released_by_its_own_exit_path(self):
        """A live reader is never closed under: the finalizer reports a pending release, and the reader's exit
        path releases the read end once it stops."""
        read_fd, write_fd = os.pipe()
        held = [write_fd]
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        reader = threading.Thread(target=loop._receive, daemon=True)
        # Registered after the loop's own cleanups so it runs FIRST: the blocked reader ends before any close.
        self.addCleanup(lambda: reader.join(5))
        self.addCleanup(lambda: held and os.close(held.pop()))
        loop._reader = reader
        reader.start()
        evidence = loop.finalize_v1(time.monotonic() + 0.3)
        self.assertTrue(reader.is_alive())
        self.assertEqual((evidence['release_pending'], evidence['read_end_open'], evidence['eof_observed']),
                         (True, True, False))
        self.assertFalse(loop._output.closed, 'the read end was closed under a live reader')
        os.close(held.pop())  # The holder goes away: the reader observes EOF and releases its own stream.
        reader.join(5)
        self.assertFalse(reader.is_alive())
        self.assertTrue(loop._output.closed)
        after = loop.eof_evidence_v1()
        self.assertEqual((after['release_pending'], after['eof_observed'], after['by']), (False, True, 'reader'))
        self.assertIs(after['eof_by_cutoff'], False)  # Observed after the finalizer's deadline: never in budget.


@unittest.skipUnless(WINDOWS, 'the launcher refuses outside Windows; the loop probe is Windows-only')
class OrCustodyControls(unittest.TestCase):
    """Round 5: the custody object's monotonic transitions, sealed launch admission and idempotent stop."""

    def setUp(self):
        self.launcher = _load('_nhe_custody_launcher', PROSPECTIVE / 'owned_stdio_or_start.py')

    def test_transitions_are_monotonic_and_stop_is_idempotent_and_seals_launch(self):
        custody = self.launcher.OrStdioCustodyV1(time.monotonic() + 30)
        self.assertEqual((custody.state, custody.spawn), ('ARMED', 'NOT_ADMITTED'))
        custody.request_stop_v1('FIRST')
        custody.request_stop_v1('SECOND')
        self.assertEqual(custody.state, 'STOP_REQUESTED')
        self.assertEqual(custody.stop_reasons, ['FIRST', 'SECOND'])
        with self.assertRaises(ValueError):
            custody.admit_launch_v1()  # Launch admission is sealed by the first stop.
        custody.finalize_v1(time.monotonic() + 1)
        custody.finalize_v1(time.monotonic() + 1)
        self.assertEqual(custody.state, 'RELEASED')
        self.assertEqual([state for state, _at in custody.transitions], ['ARMED', 'STOP_REQUESTED', 'RELEASED'])
        self.assertTrue(custody.report_v1()['launch_sealed'])

    def test_unstarted_workers_are_tolerated_and_both_streams_are_released(self):
        directory = Path(tempfile.mkdtemp(prefix='nhe-unstarted-'))
        self.addCleanup(shutil.rmtree, directory, True)
        process = subprocess.Popen([sys.executable, '-I', '-B', str(STUB), 'normal', str(directory),
                                    str(directory / 'rollout.jsonl')], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

        def stop_stub():
            if process.poll() is None:
                process.kill()
            process.wait(10)
        self.addCleanup(stop_stub)
        transport = _load('_nhe_unstarted_loop', PROSPECTIVE / 'owned_stdio_loop.py')
        source = _load('_nhe_unstarted_source', OR_SOURCE_TEMPLATE)
        custody = self.launcher.OrStdioCustodyV1(time.monotonic() + 30)
        custody.admit_launch_v1()
        custody.attach_v1(process)
        loop = transport.OwnedStdioLoop(process, source, emit=lambda event: None, mode='strict', start_workers=False)
        custody.bind_v1(types.SimpleNamespace(process=process, cancel_now=lambda: None), loop)
        self.assertEqual(custody.state, 'ATTACHED')
        custody.request_stop_v1('UNWIND')
        with self.assertRaises(ValueError):
            loop.start_workers_v1()  # Sticky stop: no worker starts after it.
        loop.close(time.monotonic() + 5)  # Joins only started workers; none started.
        evidence = custody.finalize_v1(time.monotonic() + 2)
        self.assertEqual((evidence['reader_started'], evidence['writer_started']), (False, False))
        self.assertTrue(process.stdin.closed and process.stdout.closed)
        self.assertEqual(custody.state, 'RELEASED')


@unittest.skipUnless(WINDOWS, 'Win32 error plumbing')
class EvidenceBoundaryControls(unittest.TestCase):
    """W16 s3/s4: late EOF is never within budget; a failed FINAL write never replaces the first interrupt."""

    def test_late_eof_is_never_within_budget(self):
        read_fd, write_fd = os.pipe()
        os.close(write_fd)
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        cutoff = time.monotonic()
        loop._eof, loop._eof_at = 'reader', cutoff + 1.0
        loop._output.close()
        loop._input.close()
        evidence = loop.eof_evidence_v1(cutoff)
        self.assertEqual((evidence['eof_observed'], evidence['eof_by_cutoff']), (True, False))
        producer = PipeShutdownEvidenceControls._producer(self, loop)
        loop._finalize_deadline = cutoff
        readback = entry.pipes_readback_v1(producer)
        self.assertFalse(readback['eof_observed'])
        self.assertFalse(readback['retired'], readback)

    def test_eof_on_the_cutoff_tick_is_not_within_budget(self):
        """Boundary: time.monotonic() can tick at 15.6 ms here, so an EOF stamped AT the cutoff is unordered."""
        read_fd, write_fd = os.pipe()
        os.close(write_fd)
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        cutoff = time.monotonic()
        loop._eof, loop._eof_at = 'reader', cutoff
        self.assertIs(loop.eof_evidence_v1(cutoff)['eof_by_cutoff'], False)
        loop._eof_at = cutoff - 0.001
        self.assertIs(loop.eof_evidence_v1(cutoff)['eof_by_cutoff'], True)  # Positive control.

    def test_a_failed_final_write_never_replaces_the_first_interrupt(self):
        """W16 s3: the first interrupt is preserved by identity even when FINAL's own write then fails."""
        temporary = tempfile.TemporaryDirectory(prefix='nhe-final-fail-', ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        journal = entry.EffectJournalV1(Path(temporary.name).resolve() / 'journal.jsonl')
        self.addCleanup(lambda: journal._stream.closed or journal._stream.close())
        runner = entry.NativeHealthEntryV1(owners=None, operator=None, journal=journal, binding=None,
                                           controller='c', operation='o', scope=entry.SCOPE_FULL,
                                           acknowledge_unadopted_model_turn_authority=True)
        first = KeyboardInterrupt('fixture first interrupt')

        def interrupted():
            raise first

        def final_fails(*arguments, **options):
            raise OSError('fixture FINAL write failure')
        runner._run_stage_a, journal.close = interrupted, final_fails
        with self.assertRaises(KeyboardInterrupt) as raised:
            runner.run()
        self.assertIs(raised.exception, first)
        # Without an interrupt the FINAL failure itself propagates (it is never swallowed).
        runner._run_stage_a = lambda: None
        with self.assertRaisesRegex(OSError, 'fixture FINAL write failure'):
            runner.run()


@unittest.skipUnless(WINDOWS, 'the C02 launcher refuses outside Windows')
class C02LauncherExitControls(unittest.TestCase):
    """W16 s2/s4: C02 keeps its own loop and launcher; the shared helper's finish() never looks up the prospective-OR
    finalizer there. Driven through the ACTUAL open_c02_capture_v1 with the real C02 sibling loop, the real shared
    helper and an offline stub host (the pinned binary is replaced by the stub under the same interpreter image)."""

    PEER = REPO / 'source-peers/native-runtime/skills/implementaudit/scripts'

    def _open(self):
        directory = Path(tempfile.mkdtemp(prefix='nhe-c02-')).resolve()
        self.addCleanup(shutil.rmtree, directory, True)
        scripts, repo, profile, side = (directory / n for n in ('scripts', 'repo', 'profile', 'side'))
        for path in (scripts, repo, profile, side):
            path.mkdir()
        for name in ('compaction-source-owner-codex-app.py', 'bounded_source_owner.py', 'owned_stdio_loop.py'):
            shutil.copyfile(self.PEER / name, scripts / name)
        claim_path = SCRIPTS / 'claim-run-rotation.py'

        def pin(path):
            raw = Path(path).read_bytes()
            return {'path': str(path), 'bytes': len(raw), 'sha256': _sha(raw)}
        image = claim.native_process_identity_v1(os.getpid())['image']
        context = {'repo': repo, 'controller': 'fixture-controller', 'claim_id': '1' * 32,
                   'run_root_identity': '.IMPLEMENTAUDIT/runs/fixture-Ab12Cd'}
        runner_raw = (self.PEER / 'owned_stdio_capture.py').read_bytes()
        source_module = _load('_nhe_c02_source', scripts / 'compaction-source-owner-codex-app.py')
        capture_raw = runner_raw  # Placeholder; replaced below once the grant pin exists.
        expected_old = {'controller': 'c' * 40, 'pointer': 'p' * 40, 'marker': 'm' * 40, 'invalidation': None}
        grant = {'schema': 'implementaudit.c02-owned-stdio-capture-grant.v1', 'operation': 'c02-fixture',
                 'issuer': 'fixture-issuer', 'effect': 'ONE_C02_TERMINAL_CAPTURE',
                 'subject': dict({k: context[k] for k in ('controller', 'claim_id', 'run_root_identity')},
                                 repository=str(repo)),
                 'candidate': 'c' * 40, 'profile': str(profile),
                 'binary': {'path': image, 'bytes': Path(image).stat().st_size,
                            'sha256': '444a3f0008050605cae73cd9b7a2dcac61294062dfaab56dd20430fd6498518b'},
                 'producer_pins': {'claim': pin(claim_path),
                                   'source_owner': pin(scripts / 'compaction-source-owner-codex-app.py'),
                                   'helper': pin(scripts / 'bounded_source_owner.py'),
                                   'loop': pin(scripts / 'owned_stdio_loop.py')},
                 'runner_template': {'bytes': len(runner_raw), 'sha256': _sha(runner_raw)},
                 'expected_old': expected_old, 'receipt_token': 'fixture-token',
                 'initialize': {'clientInfo': {'name': 'c02-fixture', 'version': '0'}},
                 'thread_start': {'cwd': str(repo), 'sandbox': 'read-only', 'approvalPolicy': 'never',
                                  'experimentalRawEvents': True},
                 'turn': {'input': []}, 'maximum_elapsed_seconds': 60,
                 'expires_at_ms': time.time_ns() // 1_000_000 + 120000}
        grant_path = directory / 'grant.json'
        grant_path.write_bytes(_canonical(grant))
        grant_pin = pin(grant_path)
        capture_raw = runner_raw.replace(b'C02_CAPTURE_GRANT_PIN = None',
                                         b'C02_CAPTURE_GRANT_PIN = ' + repr(grant_pin).encode())
        (scripts / 'owned_stdio_capture.py').write_bytes(capture_raw)
        capture = _load('_nhe_c02_capture', scripts / 'owned_stdio_capture.py')
        launches = []

        def stub_popen(argv, **options):
            self.assertEqual(argv, [image, 'app-server', '--listen', 'stdio://'])
            child = subprocess.Popen([sys.executable, '-I', '-B', str(STUB), 'normal', str(side),
                                      str(side / 'rollout.jsonl')], **options)
            launches.append(child)
            return child
        capture.subprocess = types.SimpleNamespace(Popen=stub_popen, PIPE=subprocess.PIPE,
                                                   DEVNULL=subprocess.DEVNULL,
                                                   CREATE_NO_WINDOW=subprocess.CREATE_NO_WINDOW)
        owner = types.SimpleNamespace(
            __file__=str(claim_path), PinnedFile=claim.PinnedFile, decode_json=claim.decode_json,
            native_process_identity_v1=claim.native_process_identity_v1,
            native_held_image_sha256_v1=lambda handle: grant['binary']['sha256'],
            git=lambda repository, *arguments: grant['candidate'].encode() + b'\n',
            managed=lambda value: expected_old, safe_chain=lambda path: None,
            require_current_generation_join_v1=lambda value: {'receipt_token': 'fixture-token',
                                                              'pointer_oid': expected_old['pointer'],
                                                              'marker_oid': expected_old['marker']})

        def cleanup():
            for child in launches:
                if child.poll() is None:
                    child.kill()
                child.wait(10)
        self.addCleanup(cleanup)
        return capture, owner, source_module, context, launches

    def test_c02_capture_exit_preserves_legacy_close(self):
        capture, owner, source_module, context, launches = self._open()
        with capture.open_c02_capture_v1(owner, source_module, context, emit=lambda event: None) as live:
            self.assertFalse(hasattr(live.producer.loop, 'finalize_v1'), 'the C02 sibling loop must be the one used')
        self.assertEqual(len(launches), 1)
        self.assertIsNotNone(launches[0].poll(), 'the C02 close no longer ended its host')
        self.assertTrue(launches[0].stdin.closed)

    def test_c02_capture_body_failure_is_preserved(self):
        capture, owner, source_module, context, launches = self._open()
        failure = RuntimeError('fixture C02 body failure')
        with self.assertRaises(RuntimeError) as raised:
            with capture.open_c02_capture_v1(owner, source_module, context, emit=lambda event: None):
                raise failure
        self.assertIs(raised.exception, failure)
        self.assertIsNotNone(launches[0].poll())


@unittest.skipUnless(WINDOWS, 'PeekNamedPipe and the launcher are Windows-only')
class Round6CustodyInterruptAndCutoffControls(unittest.TestCase):
    """Round 6, non-guardian parts of `or_custody_interrupt_and_release` and `c02_and_cutoff_controls`.

    Each control is in-process against the real module objects; only the named seam is replaced."""

    # -- one strict "before the cutoff" predicate on every EOF reporting path (finding 10) -------------------

    def test_close_reports_eof_against_its_own_deadline(self):
        for label, offset, expected in (('before', -0.001, True), ('at', 0.0, False), ('after', 0.001, False)):
            with self.subTest(eof=label):
                read_fd, write_fd = os.pipe()
                os.close(write_fd)
                loop = PipeShutdownEvidenceControls._loop(self, read_fd)
                loop.process = types.SimpleNamespace(poll=lambda: 0)
                deadline = time.monotonic() + 5
                loop._eof, loop._eof_at = 'reader', deadline + offset
                evidence = loop.close(deadline)
                self.assertIs(evidence['eof_by_cutoff'], expected, evidence)

    # -- the first interrupt object, in execution order (finding 5) -----------------------------------------

    def _runner(self, scope, directory):
        journal = entry.EffectJournalV1(directory / 'journal.jsonl')
        self.addCleanup(lambda: journal._stream.closed or journal._stream.close())
        return entry.NativeHealthEntryV1(owners=None, operator=None, journal=journal, binding=None,
                                         controller='c', operation='o', scope=scope,
                                         acknowledge_unadopted_model_turn_authority=scope == entry.SCOPE_FULL)

    def _directory(self):
        temporary = tempfile.TemporaryDirectory(prefix='nhe-r6-', ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        return Path(temporary.name).resolve()

    def _finals(self, directory):
        text = (directory / 'journal.jsonl').read_text()
        return [json.loads(line) for line in text.splitlines() if '"kind":"FINAL"' in line]

    def test_custody_stop_interrupt_precedes_a_later_retirement_interrupt(self):
        first, later = KeyboardInterrupt('fixture custody-stop interrupt'), KeyboardInterrupt('fixture later')

        def finalize(deadline):
            raise later                                # Raised inside retirement, AFTER the custody stop.

        def stop(reason):
            raise first
        custody = types.SimpleNamespace(request_stop_v1=stop, spawn='NOT_ADMITTED', launch_sealed=True,
                                        finalize_v1=finalize, report_v1=lambda: {})
        directory = self._directory()
        runner = self._runner(entry.SCOPE_FULL, directory)
        runner._custody = custody

        def refused():
            raise entry.EntryStop('FIXTURE_STOP')
        runner._run_stage_a = refused
        with self.assertRaises(KeyboardInterrupt) as raised:
            runner.run()
        self.assertIs(raised.exception, first)
        self.assertEqual(len(self._finals(directory)), 1)

    def test_observation_cleanup_interrupt_is_reraised_after_final(self):
        directory = self._directory()
        runner = self._runner(entry.SCOPE_STAGE_A_ONLY, directory)
        observer = entry.StartupObserverV1()
        observer.host_before_producer = {'pid': 1}
        runner._observer = observer
        fired = KeyboardInterrupt('fixture interrupt while journaling the observation')

        def refused():
            raise entry.EntryStop('FIXTURE_STOP')

        def observation(*arguments, **options):
            raise fired
        runner._run_stage_a_inner = refused
        with mock.patch.object(entry, 'journal_observation_v1', observation):
            with self.assertRaises(KeyboardInterrupt) as raised:
                runner.run()
        self.assertIs(raised.exception, fired)
        self.assertEqual(len(self._finals(directory)), 1)

    def _main(self, directory):
        # In-process: the owner's admission is injected (the real one needs the owner as this process's parent).
        return entry.main(['--target', str(directory / 'absent-target'), '--producer-root', str(directory / 'p'),
                           '--controller', 'c', '--operation', E2E_OP, '--operator-objects', str(directory),
                           '--journal', str(directory / 'journal.jsonl'), '--scope', 'stage-a-only'],
                          admit=lambda environ: _binding(60))

    def test_setup_interrupt_survives_a_failed_final_write(self):
        directory = self._directory()
        fired = KeyboardInterrupt('fixture setup interrupt')

        def operator(*arguments, **options):
            raise fired

        def final_fails(self, *arguments, **options):
            raise OSError('fixture FINAL write failure')
        with mock.patch.object(entry, 'OperatorObjectsV1', operator), \
                mock.patch.object(entry.EffectJournalV1, 'close', final_fails), \
                contextlib.redirect_stdout(open(os.devnull, 'w')) as sink:
            self.addCleanup(sink.close)
            with self.assertRaises(KeyboardInterrupt) as raised:
                self._main(directory)
        self.assertIs(raised.exception, fired)

    # -- the writer's wake, the stream-transfer race and release-before-forget (finding 6) ------------------

    def test_writer_is_woken_even_when_cancellation_raises_an_interrupt(self):
        directory = Path(tempfile.mkdtemp(prefix='nhe-r6-wake-'))
        self.addCleanup(shutil.rmtree, directory, True)
        process = subprocess.Popen([sys.executable, '-I', '-B', str(STUB), 'normal', str(directory),
                                    str(directory / 'rollout.jsonl')], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

        def stop_stub():
            if process.poll() is None:
                process.kill()
            process.wait(10)
        self.addCleanup(stop_stub)
        transport = _load('_nhe_r6_wake_loop', PROSPECTIVE / 'owned_stdio_loop.py')
        source = _load('_nhe_r6_wake_source', OR_SOURCE_TEMPLATE)
        loop = transport.OwnedStdioLoop(process, source, emit=lambda event: None, mode='strict')
        self.addCleanup(lambda: loop.finalize_v1(time.monotonic() + 3))
        self.addCleanup(lambda: setattr(loop, '_live_producer', None))  # Runs first: cleanup is not the control.
        fired = KeyboardInterrupt('fixture interrupt inside the cancellation callback')

        def cancel_now():
            raise fired
        loop._live_producer = types.SimpleNamespace(cancel_now=cancel_now)
        time.sleep(0.2)
        self.assertTrue(loop._writer.is_alive(), 'the writer must be parked for this control')
        with self.assertRaises(KeyboardInterrupt) as raised:
            loop.request_stop_v1()
        self.assertIs(raised.exception, fired)
        loop._writer.join(3)
        self.assertFalse(loop._writer.is_alive(), 'the parked writer was never woken')

    def test_a_worker_that_already_ran_its_release_path_is_not_left_pending(self):
        """The transfer race: the reader ran its exit-path release (nothing pending yet) and is still alive."""
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, write_fd)
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        released, gate = threading.Event(), threading.Event()
        self.addCleanup(gate.set)

        def reader():
            loop._release_on_exit_v1('reader')
            released.set()
            gate.wait(10)                                # Alive, but it never touches its stream again.
        loop._reader = threading.Thread(target=reader, daemon=True)
        loop._reader.start()
        self.assertTrue(released.wait(5))
        evidence = loop.finalize_v1(time.monotonic() + 0.3)
        self.assertTrue(loop._reader.is_alive())
        self.assertTrue(loop._output.closed, 'nobody will ever release the read end')
        self.assertFalse(evidence['release_pending'], evidence)

    def test_a_pending_release_whose_close_fails_stays_pending(self):
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, write_fd)
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        real = loop._output
        self.addCleanup(setattr, loop, '_output', real)     # Runs before the helper's own close of the real end.

        class Failing:
            closed = False

            def close(self):
                raise OSError('fixture close failure')
        loop._output, loop._pending_streams = Failing(), ['stdout']
        loop._release_on_exit_v1('reader')
        evidence = loop.eof_evidence_v1()
        self.assertEqual((evidence['release_pending'], evidence['read_end_open']), (True, True), evidence)
        self.assertFalse(evidence['abandoned'], 'abandoned although the read end was never released')

    def test_the_finalizer_marks_abandoned_only_after_its_close_succeeds(self):
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, write_fd)
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        real = loop._output
        self.addCleanup(setattr, loop, '_output', real)     # Runs before the helper's own close of the real end.

        class Failing:
            closed = False

            def close(self):
                raise OSError('fixture close failure')

            def fileno(self):
                return real.fileno()
        loop._output = Failing()
        evidence = loop.finalize_v1(time.monotonic() + 0.3)
        self.assertTrue(evidence['read_end_open'], evidence)
        self.assertFalse(evidence['abandoned'], 'abandoned although the read end was never released')

    # -- custody stop and producer finish: each step independent, pins released, idempotent (findings 4/5) --

    def test_custody_stop_reaches_the_loop_when_cancellation_raises_an_interrupt(self):
        launcher = _load('_nhe_r6_launcher', PROSPECTIVE / 'owned_stdio_or_start.py')
        custody = launcher.OrStdioCustodyV1(time.monotonic() + 30)
        fired, stopped = KeyboardInterrupt('fixture interrupt in cancel_now'), []

        def cancel_now():
            raise fired
        custody.producer = types.SimpleNamespace(cancel_now=cancel_now)
        custody.loop = types.SimpleNamespace(request_stop_v1=lambda: stopped.append(True))
        with self.assertRaises(KeyboardInterrupt) as raised:
            custody.request_stop_v1('FIXTURE')
        self.assertIs(raised.exception, fired)
        self.assertEqual(stopped, [True], 'the loop stop (and its writer wake) was skipped')

    def test_unwind_finishes_the_custody_bound_producer_when_the_factory_never_returned(self):
        launcher = _load('_nhe_r6_unwind', PROSPECTIVE / 'owned_stdio_or_start.py')
        custody = launcher.OrStdioCustodyV1(time.monotonic() + 30)
        custody.delegate_finalization_v1('HEALTH_DRIVER')
        finished = []
        custody.producer = types.SimpleNamespace(finish=lambda: finished.append(True), cancel_now=lambda: None)
        fired = KeyboardInterrupt('fixture observer-install interrupt')
        pending = launcher._unwind_v1(custody, None, fired, types.SimpleNamespace(cancel=lambda: None))
        self.assertIsNone(pending)   # The body's own interrupt keeps propagating.
        self.assertEqual(finished, [True], 'the bound producer was never finished')

    def _finishing_producer(self, holders):
        helper = _load('_nhe_r6_helper', HELPER)
        producer = object.__new__(helper.OwnedStdioLiveProducerV1)
        producer._cancelled, producer.signal, producer.held = threading.Event(), None, holders
        return producer

    class _Holder:
        def __init__(self, failures=0):
            self.failures, self.closed = failures, 0

        def close(self):
            if self.failures:
                self.failures -= 1
                raise OSError('fixture pin close failure')
            self.closed += 1

    def test_finish_closes_every_pin_despite_one_failure_and_is_idempotent(self):
        good, failing = self._Holder(), self._Holder(failures=1)
        producer = self._finishing_producer([good, failing])   # finish() closes in reverse: the failure first.
        with self.assertRaisesRegex(OSError, 'fixture pin close failure'):
            producer.finish()
        self.assertTrue(producer._cancelled.is_set())
        self.assertEqual(good.closed, 1, 'one failing pin left the others held')
        producer.finish()                                          # Idempotent: nothing is closed twice and
        self.assertEqual((failing.closed, failing.failures), (0, 0))   # the failed close is never retried (D7).
        self.assertEqual(good.closed, 1)
        self.assertEqual(len(producer.outstanding_pins_v1()), 1)


@unittest.skipUnless(WINDOWS, 'the loop probe and the launcher are Windows-only')
class Round7InterruptReleaseAndCutoffControls(unittest.TestCase):
    """Round 7 (review g1review6, findings 1-5): deterministic in-process fault injections."""

    _directory = Round6CustodyInterruptAndCutoffControls._directory
    _runner = Round6CustodyInterruptAndCutoffControls._runner
    _finals = Round6CustodyInterruptAndCutoffControls._finals
    _main = Round6CustodyInterruptAndCutoffControls._main
    _launcher = StdioFinalizationControls._launcher

    @staticmethod
    def _refused():
        raise entry.EntryStop('FIXTURE_STOP')

    # -- finding 1: an interrupt in FINAL's own write is re-raised by identity (no handoff follows FINAL) ------

    def test_final_write_interrupt_is_reraised_by_identity(self):
        first = KeyboardInterrupt('fixture FINAL interrupt')
        directory = self._directory()
        runner = self._runner(entry.SCOPE_FULL, directory)
        runner._run_stage_a = self._refused

        def final_interrupted(*arguments, **options):
            raise first
        runner.journal.close = final_interrupted
        with self.assertRaises(KeyboardInterrupt) as raised:
            runner.run()
        self.assertIs(raised.exception, first)

    # -- finding 2: defer at the catch site before any further readback -----------------------------------

    def _readback_then_interrupt(self, second):
        calls = []

        def readback(subject):
            calls.append(subject)
            if len(calls) >= 2:
                raise second               # A second interrupt during the readback after the first.
            return {'retired': False, 'eof_observed': False}
        return readback

    def test_custody_finalizer_interrupt_survives_an_interrupting_fallback_readback(self):
        first, second = KeyboardInterrupt('fixture finalizer interrupt'), KeyboardInterrupt('fixture readback')

        def finalize(deadline):
            raise first
        custody = types.SimpleNamespace(request_stop_v1=lambda reason: None, spawn='ATTACHED',
                                        finalize_v1=finalize, report_v1=lambda: {}, launch_sealed=True)
        directory = self._directory()
        runner = self._runner(entry.SCOPE_FULL, directory)
        runner._custody, runner._run_stage_a = custody, self._refused
        with mock.patch.object(entry, 'pipes_readback_v1', self._readback_then_interrupt(second)):
            with self.assertRaises(KeyboardInterrupt) as raised:
                runner.run()
        self.assertIs(raised.exception, first)
        self.assertEqual(len(self._finals(directory)), 1)

    def test_legacy_rejoin_interrupt_survives_an_interrupting_fallback_readback(self):
        first, second = KeyboardInterrupt('fixture rejoin interrupt'), KeyboardInterrupt('fixture readback')

        def rejoin(producer, deadline):
            raise first
        directory = self._directory()
        runner = self._runner(entry.SCOPE_FULL, directory)
        runner._producer, runner._run_stage_a = types.SimpleNamespace(), self._refused
        with mock.patch.object(entry, 'pipes_readback_v1', self._readback_then_interrupt(second)), \
                mock.patch.object(entry, 'rejoin_pipes_v1', rejoin):
            with self.assertRaises(KeyboardInterrupt) as raised:
                runner.run()
        self.assertIs(raised.exception, first)

    def test_setup_interrupt_in_the_best_effort_entry_stop_write_survives_a_failed_final(self):
        directory = self._directory()
        fired = KeyboardInterrupt('fixture interrupt inside the ENTRY_STOP write')

        def operator(*arguments, **options):
            raise RuntimeError('fixture ordinary setup failure')

        real_event = entry.EffectJournalV1.event

        def event(self, kind, **fields):
            if kind == 'ENTRY_STOP':          # Only the best-effort setup write is interrupted.
                raise fired
            return real_event(self, kind, **fields)

        def final_fails(self, *arguments, **options):
            raise OSError('fixture FINAL write failure')
        with mock.patch.object(entry, 'OperatorObjectsV1', operator), \
                mock.patch.object(entry.EffectJournalV1, 'event', event), \
                mock.patch.object(entry.EffectJournalV1, 'close', final_fails), \
                contextlib.redirect_stdout(open(os.devnull, 'w')) as sink:
            self.addCleanup(sink.close)
            with self.assertRaises(KeyboardInterrupt) as raised:
                self._main(directory)
        self.assertIs(raised.exception, fired)

    def test_run_entry_stop_write_interrupt_is_reraised_after_final(self):
        directory = self._directory()
        runner = self._runner(entry.SCOPE_FULL, directory)
        runner._run_stage_a = self._refused
        fired, real_event = KeyboardInterrupt('fixture interrupt in ENTRY_STOP'), runner.journal.event

        def event(kind, **fields):
            if kind == 'ENTRY_STOP':
                raise fired
            return real_event(kind, **fields)
        runner.journal.event = event
        with self.assertRaises(KeyboardInterrupt) as raised:
            runner.run()
        self.assertIs(raised.exception, fired)
        self.assertEqual(runner.journal.write_failures, 1)  # Failure accounting is kept.
        self.assertEqual(len(self._finals(directory)), 1)

    # -- finding 3: a readback after close() carries close()'s cutoff ---------------------------------------

    def test_eof_rejected_by_close_is_never_admitted_by_a_later_readback(self):
        read_fd, write_fd = os.pipe()
        os.close(write_fd)
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        loop.process = types.SimpleNamespace(poll=lambda: 0)
        deadline = time.monotonic() + 5
        loop._eof, loop._eof_at = 'reader', deadline          # On close()'s own cutoff tick.
        self.assertIs(loop.close(deadline)['eof_by_cutoff'], False)
        self.assertIs(loop.eof_evidence_v1()['eof_by_cutoff'], False, 'the close cutoff was not kept')
        readback = entry.pipes_readback_v1(PipeShutdownEvidenceControls._producer(self, loop))
        self.assertFalse(readback['eof_observed'], readback)
        self.assertFalse(readback['retired'], readback)

    def test_eof_rejected_by_close_stays_rejected_under_a_later_finalizer_cutoff(self):
        read_fd, write_fd = os.pipe()
        os.close(write_fd)
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        loop.process = types.SimpleNamespace(poll=lambda: 0)
        deadline = time.monotonic() + 0.5
        loop._eof, loop._eof_at = 'reader', deadline          # On close()'s own cutoff tick.
        self.assertIs(loop.close(deadline)['eof_by_cutoff'], False)
        later = loop.finalize_v1(time.monotonic() + 3)         # Its cutoff is after that EOF.
        self.assertGreater(later['cutoff_monotonic'], deadline)
        self.assertIs(later['eof_by_cutoff'], False, later)

    def test_eof_with_no_cutoff_at_all_is_not_reported_within_budget(self):
        read_fd, write_fd = os.pipe()
        os.close(write_fd)
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        loop._eof, loop._eof_at = 'reader', time.monotonic()
        self.assertIs(loop.eof_evidence_v1()['eof_by_cutoff'], False)

    def test_legacy_gate_finalizes_after_a_close_rejected_eof(self):
        """The legacy (no custody) path no longer skips finalization on an unbounded EOF readback."""
        read_fd, write_fd = os.pipe()
        os.close(write_fd)
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        loop.process = types.SimpleNamespace(poll=lambda: 0)
        deadline = time.monotonic() + 5
        loop._eof, loop._eof_at = 'reader', deadline
        loop.close(deadline)
        producer = PipeShutdownEvidenceControls._producer(self, loop)
        rejoined = []
        real = entry.rejoin_pipes_v1

        def recorded(subject, end):
            rejoined.append(end)
            return real(subject, end)
        directory = self._directory()
        runner = self._runner(entry.SCOPE_FULL, directory)
        runner._producer, runner._close_error = producer, None
        with mock.patch.object(entry, 'rejoin_pipes_v1', recorded):
            result = runner._retire_observed()
        self.assertEqual(len(rejoined), 1, 'the legacy gate accepted an EOF that close() had rejected')
        self.assertEqual(result['disposition'], 'INCOMPLETE', result)

    # -- finding 4: one closer per stream; failed or in-progress releases stay outstanding -------------------

    def test_a_failed_release_of_a_stream_never_handed_over_stays_outstanding(self):
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, write_fd)
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        real = loop._output
        self.addCleanup(setattr, loop, '_output', real)

        class FailsOnce:
            closed, failures = False, 1

            def close(self):
                if self.failures:
                    self.failures -= 1
                    raise OSError('fixture close failure')
                self.closed = True

            def fileno(self):
                raise OSError('fixture: no descriptor')
        loop._output = FailsOnce()
        evidence = loop.finalize_v1(time.monotonic() + 0.2)
        self.assertTrue(evidence['release_pending'], evidence)
        self.assertIn('stdout', evidence['pending_streams'])
        evidence = loop.finalize_v1(time.monotonic() + 0.2)   # A retry by the same owner releases it.
        self.assertFalse(evidence['release_pending'], evidence)
        self.assertTrue(loop._output.closed)

    def test_custody_with_a_failed_stream_release_is_not_released(self):
        launcher = _load('_nhe_r7_launcher', PROSPECTIVE / 'owned_stdio_or_start.py')
        custody = launcher.OrStdioCustodyV1(time.monotonic() + 30)

        class Failing:
            closed = False

            def close(self):
                raise OSError('fixture close failure')
        process = types.SimpleNamespace(pid=7, poll=lambda: 0, stdin=Failing(), stdout=Failing())
        custody.admit_launch_v1()
        custody.attach_v1(process)
        evidence = custody.finalize_v1(time.monotonic() + 0.5)
        self.assertTrue(evidence['release_pending'], evidence)
        self.assertNotEqual(custody.state, 'RELEASED')

    def test_one_closer_while_a_worker_is_inside_its_pending_close(self):
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, write_fd)
        loop = PipeShutdownEvidenceControls._loop(self, read_fd)
        real = loop._output
        self.addCleanup(setattr, loop, '_output', real)
        gate, entered, closes = threading.Event(), threading.Event(), []
        self.addCleanup(gate.set)

        class Blocking:
            closed = False

            def close(self):
                closes.append(threading.current_thread().name)
                entered.set()
                gate.wait(5)
                self.closed = True

            def fileno(self):
                raise OSError('fixture: no descriptor')
        loop._output, loop._pending_streams = Blocking(), ['stdout']   # Already handed to the reader.

        def reader():
            loop._release_on_exit_v1('reader')
        loop._reader = threading.Thread(target=reader, name='fixture-reader', daemon=True)
        loop._reader.start()
        self.assertTrue(entered.wait(5))
        started = time.monotonic()
        evidence = loop.finalize_v1(time.monotonic() + 0.3)
        self.assertLess(time.monotonic() - started, 2.0, 'the finalizer waited on the other close')
        self.assertEqual(closes, ['fixture-reader'], 'a second closer entered the same stream')
        self.assertTrue(evidence['release_pending'], 'an in-progress release was reported complete')
        gate.set()
        loop._reader.join(5)
        self.assertFalse(loop.eof_evidence_v1()['release_pending'])

    # -- finding 5 (round 7) as changed by D7: a pin whose close failed stays outstanding and is NEVER retried --

    def _custody_producer(self, holders):
        producer, loop, custody = StdioFinalizationControls._producer(self, release_write_end=True, delegate=True)
        producer.held = holders
        return producer, custody

    def test_custody_finalization_never_retries_a_pin_that_failed_in_finish(self):
        holder = Round6CustodyInterruptAndCutoffControls._Holder(failures=1)
        producer, custody = self._custody_producer([holder])
        with self.assertRaisesRegex(OSError, 'fixture pin close failure'):
            producer.finish()
        self.assertEqual(holder.closed, 0)
        evidence = custody.finalize_v1(time.monotonic() + 0.5)
        self.assertEqual((holder.closed, holder.failures), (0, 0), 'the failed pin close was retried')
        self.assertEqual(len(evidence.get('pins_outstanding') or []), 1, evidence)
        self.assertNotEqual(custody.state, 'RELEASED')

    def test_a_pin_that_cannot_be_released_is_reported_and_custody_stays_unreleased(self):
        holder = Round6CustodyInterruptAndCutoffControls._Holder(failures=99)
        producer, custody = self._custody_producer([holder])
        with self.assertRaises(OSError):
            producer.finish()
        evidence = custody.finalize_v1(time.monotonic() + 0.5)
        self.assertEqual(len(evidence.get('pins_outstanding') or []), 1, evidence)
        self.assertNotEqual(custody.state, 'RELEASED')
        self.assertEqual(holder.failures, 98, 'exactly one close attempt, never a retry')



ISSUER = 'fixture-rotation-issuer'


def _decision(value, issuer=ISSUER):
    return entry.model_turn_decision_expected_v1(value, issuer=issuer)


def _authority(**changes):
    items = [{'type': 'text', 'text': 'health ping'}]
    value = {'schema': entry.AUTHORITY_SCHEMA, 'effect': entry.AUTHORITY_EFFECT, 'operation': 'op-1',
             'operator': 'operator-a', 'owner_decision_locator': None, 'stage_a_grant_sha256': 'a' * 64,
             'provider_selection_sha256': 'b' * 64, 'thread_id': THREAD, 'model': 'stub-model', 'input': items,
             'input_sha256': _sha(_canonical(items)), 'maximum_turns': 1, 'not_before_ms': 1000,
             'expires_at_ms': 5000}
    value.update(changes)
    if value['owner_decision_locator'] is None:  # Resolve to the exact decision for this body.
        value['owner_decision_locator'] = 'sha256:' + _sha(_decision(value))
    return value


def _verify(raw, **changes):
    value = json.loads(raw) if raw is not None and raw.startswith(b'{"') and b'"schema":"a"' not in raw else None
    arguments = dict(operation='op-1', thread_id=THREAD, model='stub-model', provider_selection_sha256='b' * 64,
                     stage_a_grant_sha256='a' * 64, now_ms=2000, issuer=ISSUER,
                     decision_raw=_decision(value) if type(value) is dict and 'thread_id' in value else None)
    arguments.update(changes)
    return entry.verify_model_turn_authority_v1(raw, **arguments)


class ModelTurnAuthorityControls(unittest.TestCase):
    def test_positive_control_exact_authority_is_verified(self):
        value, digest = _verify(_canonical(_authority()))
        self.assertEqual(entry.turn_params_v1(value), PARAMS)
        self.assertEqual(digest, _sha(_canonical(_authority())))

    def test_absent_authority_refuses(self):
        with self.assertRaisesRegex(entry.EntryStop, 'MODEL_TURN_AUTHORITY_ABSENT'):
            _verify(None)

    def test_mismatched_authority_refuses(self):
        cases = {'MODEL_TURN_AUTHORITY_MISMATCH': [dict(operation='op-2'), dict(thread_id='other'),
                                                   dict(model='other'), dict(provider_selection_sha256='c' * 64)],
                 'MODEL_TURN_AUTHORITY_NOT_DISTINCT_FROM_OR_UNBOUND_TO_STARTUP_GRANT': [dict(stage_a_grant_sha256='d' * 64)],
                 'MODEL_TURN_AUTHORITY_OUTSIDE_INTERVAL': [dict(now_ms=5000), dict(now_ms=999)]}
        for code, variants in cases.items():
            for variant in variants:
                with self.subTest(code=code, variant=variant):
                    with self.assertRaisesRegex(entry.EntryStop, code):
                        _verify(_canonical(_authority()), **variant)

    def test_startup_grant_bytes_are_not_model_turn_authority(self):
        raw = _canonical(_authority())
        with self.assertRaisesRegex(entry.EntryStop, 'NOT_DISTINCT'):
            _verify(raw, stage_a_grant_sha256=_sha(raw))

    def test_scope_shape_and_tool_shaped_input_refuse(self):
        tool = [{'type': 'tool', 'text': 'x'}]
        two = [{'type': 'text', 'text': 'a'}, {'type': 'text', 'text': 'b'}]
        cases = [('MODEL_TURN_AUTHORITY_SCOPE', _authority(maximum_turns=2)),
                 ('MODEL_TURN_AUTHORITY_SCOPE', _authority(effect='ANY_TURN')),
                 ('MODEL_TURN_AUTHORITY_SHAPE', dict(_authority(), extra=True)),
                 ('MODEL_TURN_INPUT_NOT_ONE_BOUNDED_TEXT_ITEM', _authority(input=tool, input_sha256=_sha(_canonical(tool)))),
                 ('MODEL_TURN_INPUT_NOT_ONE_BOUNDED_TEXT_ITEM', _authority(input=two, input_sha256=_sha(_canonical(two)))),
                 ('MODEL_TURN_INPUT_NOT_ONE_BOUNDED_TEXT_ITEM', _authority(input_sha256='0' * 64))]
        for code, value in cases:
            with self.subTest(code=code, value=value.get('input')):
                with self.assertRaisesRegex(entry.EntryStop, code):
                    _verify(_canonical(value))
        with self.assertRaisesRegex(entry.EntryStop, 'DUPLICATE_JSON_FIELD'):
            _verify(b'{"schema":"a","schema":"b"}')

    def test_decision_locator_must_resolve_to_exact_decision_bytes(self):
        value = _authority()
        raw = _canonical(value)
        other = _decision(dict(value, thread_id='another-thread'))
        cases = [('MODEL_TURN_DECISION_LOCATOR_UNRESOLVABLE',
                  dict(raw=_canonical(_authority(owner_decision_locator='decision:fixture'))), {}),
                 ('MODEL_TURN_DECISION_ABSENT', dict(raw=raw), dict(decision_raw=None)),
                 ('MODEL_TURN_DECISION_ISSUER_UNSELECTED', dict(raw=raw), dict(issuer=None)),
                 ('MODEL_TURN_DECISION_NOT_SELECTED_BY_LOCATOR', dict(raw=raw), dict(decision_raw=other)),
                 ('MODEL_TURN_DECISION_DIFFERS_FROM_HELD_SCOPE',
                  dict(raw=_canonical(_authority(owner_decision_locator='sha256:' + _sha(other)))),
                  dict(decision_raw=other)),
                 ('MODEL_TURN_DECISION_NOT_SELECTED_BY_LOCATOR', dict(raw=raw),
                  dict(issuer='another-issuer', decision_raw=_decision(value, 'another-issuer')))]
        for code, source, changes in cases:
            with self.subTest(code=code):
                with self.assertRaisesRegex(entry.EntryStop, code):
                    _verify(source['raw'], **changes)
        # The locator binds the whole authority body: any other field change invalidates it.
        tampered = dict(value, operator='operator-b')
        with self.assertRaisesRegex(entry.EntryStop, 'MODEL_TURN_DECISION_DIFFERS_FROM_HELD_SCOPE'):
            _verify(_canonical(tampered), decision_raw=_decision(value))


class ObservationFreshnessControls(unittest.TestCase):
    def _state(self, wall_ms, mono_ns):
        return types.SimpleNamespace(_snapshot={'received_at_unix_ms': wall_ms},
                                     _reported_window={'received_at_unix_ms': wall_ms, 'received_monotonic_ns': mono_ns},
                                     _received_monotonic_ns=mono_ns)

    def test_positive_control_fresh_observation(self):
        ages = entry.check_observation_fresh_v1(self._state(10_000, 5_000_000_000), now_wall_ms=20_000,
                                                now_mono_ns=15_000_000_000)
        self.assertEqual(ages['exact_wall_ms'], 10_000)

    def test_stale_future_incomplete_and_enlarged_window_refuse(self):
        state = self._state(10_000, 5_000_000_000)
        with self.assertRaisesRegex(entry.EntryStop, 'OBSERVATION_STALE_OR_FUTURE'):
            entry.check_observation_fresh_v1(state, now_wall_ms=40_001, now_mono_ns=6_000_000_000)
        with self.assertRaisesRegex(entry.EntryStop, 'OBSERVATION_STALE_OR_FUTURE'):
            entry.check_observation_fresh_v1(state, now_wall_ms=11_000, now_mono_ns=35_001_000_000)
        with self.assertRaisesRegex(entry.EntryStop, 'OBSERVATION_STALE_OR_FUTURE'):
            entry.check_observation_fresh_v1(state, now_wall_ms=9_999, now_mono_ns=6_000_000_000)
        with self.assertRaisesRegex(entry.EntryStop, 'OBSERVATION_WINDOW_MAY_NOT_BE_ENLARGED'):
            entry.check_observation_fresh_v1(state, now_wall_ms=40_001, now_mono_ns=6_000_000_000,
                                             maximum_age_ms=60_000)
        with self.assertRaisesRegex(entry.EntryStop, 'OBSERVATION_INCOMPLETE'):
            entry.check_observation_fresh_v1(types.SimpleNamespace(_snapshot=None, _reported_window=None),
                                             now_wall_ms=0, now_mono_ns=0)


class EffectJournalControls(unittest.TestCase):
    def test_unsettled_effects_close_as_unknown_and_attempts_cannot_be_unwound(self):
        with tempfile.TemporaryDirectory(prefix='nhe-journal-') as temporary:
            journal = entry.EffectJournalV1(Path(temporary) / 'journal.jsonl')
            journal.intend('A', 'a')
            journal.intend('B', 'b')
            journal.attempted('B')
            with self.assertRaisesRegex(entry.EntryStop, 'ATTEMPTED_EFFECT_CANNOT_BE_REFUSED_BEFORE_EFFECT'):
                journal.settle('B', 'REFUSED_BEFORE_EFFECT')
            with self.assertRaisesRegex(entry.EntryStop, 'EFFECT_ALREADY_RECORDED'):
                journal.intend('A', 'a')
            final = journal.close('STOPPED')
            self.assertEqual(final['effects'], {'A': 'UNKNOWN', 'B': 'UNKNOWN'})
            with self.assertRaises(FileExistsError):
                entry.EffectJournalV1(Path(temporary) / 'journal.jsonl')

    def test_journal_lines_are_ascii_and_a_lone_surrogate_or_unencodable_value_never_loses_final(self):
        # D7 review 2 finding 4 (driver side): the journal writer, FINAL included, can always encode its record.
        with tempfile.TemporaryDirectory(prefix='nhe-journal-') as temporary:
            path = Path(temporary) / 'journal.jsonl'
            journal = entry.EffectJournalV1(path)
            journal.event('SURROGATE', value='bad \udc80 text')
            journal.event('UNENCODABLE', value={1, 2}, fine='kept')
            self.assertEqual(journal.write_failures, 0)
            final = journal.close('STOPPED', reason='lost \ud800 reason')
            self.assertEqual(final['status'], 'STOPPED')
            raw = path.read_bytes()
            self.assertTrue(raw.isascii())
            lines = [json.loads(line) for line in raw.splitlines()]
            self.assertEqual(lines[1]['value'], 'bad \udc80 text')
            self.assertEqual((lines[2]['fields_unencodable'], lines[2]['fine']), (['value'], 'kept'))
            self.assertIn('unencodable_repr', lines[2]['value'])
            self.assertEqual((lines[-1]['kind'], lines[-1]['reason']), ('FINAL', 'lost \ud800 reason'))
        # The digest form is unchanged: canonical() stays UTF-8 (decision/input/params digests use it).
        self.assertEqual(entry.canonical({'v': 'é'}), '{"v":"é"}'.encode('utf-8'))

    def test_safe_repr_never_raises(self):
        class BadRepr(Exception):
            def __repr__(self):
                raise RuntimeError('no repr')
        self.assertEqual(entry.safe_repr(BadRepr()), '<repr() raised RuntimeError>')
        self.assertEqual(entry.safe_repr('x' * 5000, 10), repr('x' * 5000)[:10])

    def test_send_failure_classification(self):
        never = types.SimpleNamespace(_request=None, _written=False)
        self.assertEqual(entry.classify_send_failure_v1(never, 'turn/start')[0], 'REFUSED_BEFORE_EFFECT')
        partial = types.SimpleNamespace(_request={'method': 'turn/start', 'id': 4}, _written=False)
        self.assertEqual(entry.classify_send_failure_v1(partial, 'turn/start'),
                         ('UNKNOWN', {'reason': 'DELIVERY_UNKNOWN_WRITE_MAY_BE_PARTIAL', 'request_id': 4}))


# ------------------------------------------------------------ orchestrator


class _Operator(entry.OperatorObjectsV1):
    def write(self, name, value):
        self.path(name).write_bytes(value if isinstance(value, bytes) else _canonical(value))


class OrchestratorRefusalControls(unittest.TestCase):
    """Each test names the owner objects it substitutes; refused effects are asserted unreached."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='nhe-orchestrator-')
        root = Path(self.temporary.name).resolve()
        (root / 'operator').mkdir()
        self.operator = _Operator(root / 'operator', wait_seconds=0.4, poll=0.02)
        self.journal = entry.EffectJournalV1(root / 'journal.jsonl')
        self.preliminary = {'profile_id': entry.WINDOW_PROFILE_V2, 'root_thread_id': THREAD, 'root_source': 'x',
                            'window_activation': {'host': {'model': 'stub-model'}}, 'producer_capture_pin': None}
        self.helper = _load('_nhe_helper_route', HELPER)

    def tearDown(self):
        with contextlib.suppress(Exception):
            self.journal._stream.close()
        self.temporary.cleanup()

    def _runner(self, owners):
        return entry.NativeHealthEntryV1(owners=owners, operator=self.operator, journal=self.journal, binding=None,
                                         controller='fixture-controller', operation='op-1',
                                         scope=entry.SCOPE_FULL, acknowledge_unadopted_model_turn_authority=True)

    @unittest.skipUnless(WINDOWS, 'claim native_process_identity_v1 is Windows-only')
    def test_unselected_stage_a_grant_refuses_with_no_launch(self):
        runner_module = entry.load_module('_nhe_real_runner', PROSPECTIVE / 'owned_stdio_or_start.py')
        self.assertIsNone(runner_module.OR_STAGE_A_GRANT_PIN)
        owners = types.SimpleNamespace(claim=claim, load_runner=lambda: runner_module,
                                       context=mock.Mock(side_effect=AssertionError('context read after refusal')))
        with mock.patch.object(subprocess, 'Popen') as spawn:
            final = self._runner(owners).run()
            with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_GRANT_UNSELECTED'):
                with runner_module.open_owned_or_stage_a_v1(claim, None, {}, emit=lambda _event: None):
                    self.fail('an unselected launcher opened a process')
            spawn.assert_not_called()
        self.assertEqual(final['status'], 'REFUSED')
        self.assertEqual(final['effects'], {})
        self.assertEqual((final['retirement']['disposition'], final['retirement']['reasons']),
                         ('INCOMPLETE', ['NO_WORKER_OBSERVED']))
        stops = [e['code'] for e in self.journal.events if e['kind'] == 'ENTRY_STOP']
        self.assertEqual(stops, ['OR_STAGE_A_GRANT_UNSELECTED'])

    def _after_startup_owners(self, *, selected_owner, transfer=None):
        producer = types.SimpleNamespace(seal=lambda runtime: {'schema': 'fixture-capture'},
                                         loop=types.SimpleNamespace(_transfer_stage='CAPTURE'))
        final = dict(self.preliminary, producer_capture_pin={'path': 'capture', 'bytes': 1, 'sha256': 'c' * 64})
        helper = types.SimpleNamespace(initial_transfer_and_open_v1=transfer)
        owners = types.SimpleNamespace(
            source_template=types.SimpleNamespace(validate_owned_stdio_selection_shape_v1=lambda value: None),
            seal_runtime=lambda selected: ('seal-runtime',), load_selected_owner=lambda: selected_owner,
            selected_runtime=lambda owner, preliminary: (final, {'custody': True}, None, helper, None))
        return owners, producer

    def _write_open_inputs(self):
        self.operator.write('provider-preliminary.json', self.preliminary)
        self.operator.write('open-arguments.json', {'request': 'r', 'packet': 'p', 'logical_task': 't',
                                                    'expected_record': 'e', 'binding_generation': 'g'})

    def test_capture_selection_can_arrive_after_seal_without_resealing_or_opening(self):
        selected = self._route_owner(None)
        transfer = mock.Mock(side_effect=ValueError('controlled preopen refusal'))
        owners, producer = self._after_startup_owners(selected_owner=selected, transfer=transfer)
        producer.seal = mock.Mock(wraps=producer.seal)
        producer.check = mock.Mock()
        pending = types.SimpleNamespace(OWNED_STDIO_SELECTION_PIN=None)
        owners.load_selected_owner = mock.Mock(side_effect=[pending, selected])
        self._write_open_inputs()
        with self.assertRaisesRegex(entry.EntryStop, 'controlled preopen refusal'):
            self._runner(owners)._after_startup(claim, {}, None, producer, {'thread_id': THREAD})
        producer.seal.assert_called_once()
        self.assertEqual(owners.load_selected_owner.call_count, 2)
        transfer.assert_called_once()
        self.assertEqual(self.journal.effects['R0033_OPEN']['state'], 'REFUSED_BEFORE_EFFECT')

    def test_late_selection_cannot_consume_owner_cleanup_reserve(self):
        selected = self._route_owner(None)
        transfer = mock.Mock()
        owners, producer = self._after_startup_owners(selected_owner=selected, transfer=transfer)
        runner = self._runner(owners)
        def slow_load():
            runner._work_deadline = time.monotonic() - 1
            return selected
        owners.load_selected_owner = slow_load
        self._write_open_inputs()
        with self.assertRaisesRegex(entry.EntryStop, 'OWNER_DEADLINE_RESERVE_REACHED'):
            runner._after_startup(claim, {}, None, producer, {'thread_id': THREAD})
        transfer.assert_not_called()
        self.assertNotIn('R0033_OPEN', self.journal.effects)

    def test_wait_only_accepts_exact_pin_replacement_and_never_executes_drift(self):
        path = self.operator.path('pending.py')
        raw = b'OWNED_STDIO_SELECTION_PIN = None\n'
        path.write_bytes(raw)
        initial = entry.load_module('pending', path)
        load = entry.selected_owner_loader_v1(path, raw, initial)
        self.assertIs(load(), initial)
        pin = {'path': 'input', 'bytes': 7, 'sha256': 'a' * 64}
        selected = raw.replace(b'None', repr(pin).encode('ascii'))
        path.write_bytes(selected + b'raise AssertionError("drift executed")\n')
        with self.assertRaisesRegex(entry.EntryStop, 'SOURCE_OWNER_SELECTION_DRIFT'):
            load()
        path.write_bytes(selected)
        self.assertEqual(load().OWNED_STDIO_SELECTION_PIN, pin)

    def test_cancel_during_selection_wait_stops_before_open(self):
        pending = types.SimpleNamespace(OWNED_STDIO_SELECTION_PIN=None)
        owners, producer = self._after_startup_owners(selected_owner=pending)
        producer.check = mock.Mock(side_effect=ValueError('LIVE_CAPTURE_CANCELLED'))
        self._write_open_inputs()
        with self.assertRaisesRegex(ValueError, 'LIVE_CAPTURE_CANCELLED'):
            self._runner(owners)._after_startup(claim, {}, None, producer, {'thread_id': THREAD})
        self.assertNotIn('R0033_OPEN', self.journal.effects)

    def test_changed_selection_cannot_load_foreign_helpers(self):
        preliminary = dict(self.preliminary, runtime_helpers={'helper': 'expected'})
        chosen = dict(preliminary, runtime_helpers={'helper': 'foreign'}, producer_capture_pin={'path': 'capture'})
        owner = types.SimpleNamespace(_np_selection=mock.Mock(return_value=chosen),
                                      _np_module=mock.Mock(side_effect=AssertionError('foreign code loaded')))
        with self.assertRaisesRegex(entry.EntryStop, 'FINAL_SELECTION_DIFFERS_FROM_SEALED_PRELIMINARY'):
            entry.checked_selected_runtime_v1(owner, preliminary, Path('.'), {})
        owner._np_module.assert_not_called()

    def test_unselected_source_owner_refuses_before_any_route_effect(self):
        real_owner = entry.load_module('_nhe_unselected_owner', OR_SOURCE_TEMPLATE)
        self.assertIsNone(real_owner.OWNED_STDIO_SELECTION_PIN)
        owners, producer = self._after_startup_owners(selected_owner=real_owner)
        producer.check = mock.Mock()
        self._write_open_inputs()
        with self.assertRaisesRegex(entry.EntryStop, 'OWNED_STDIO_SELECTION_PIN_UNSELECTED'):
            self._runner(owners)._after_startup(claim, {}, None, producer, {'thread_id': THREAD})
        self.assertNotIn('R0033_OPEN', self.journal.effects)

    def test_preliminary_naming_another_thread_refuses_before_seal(self):
        owners, producer = self._after_startup_owners(selected_owner=None)
        producer.seal = mock.Mock()
        self.operator.write('provider-preliminary.json', dict(self.preliminary, root_thread_id='other'))
        with self.assertRaisesRegex(entry.EntryStop, 'PRELIMINARY_SELECTION_DOES_NOT_NAME_THIS_STARTUP'):
            self._runner(owners)._after_startup(claim, {}, None, producer, {'thread_id': THREAD})
        producer.seal.assert_not_called()

    def _route_owner(self, scope):
        @contextlib.contextmanager
        def current_route_observation_v1(repository, controller):
            if scope is None:
                raise FileNotFoundError('no current route scope')
            yield types.SimpleNamespace(scope_bytes=lambda: _canonical(scope))
        route = types.SimpleNamespace(current_route_observation_v1=current_route_observation_v1)
        return types.SimpleNamespace(OWNED_STDIO_SELECTION_PIN={'sha256': 'b' * 64},
                                     _np_module=lambda pin, name, custody: route,
                                     prepare_owned_rotation_observation_v1=mock.Mock())

    def test_absent_or_satisfied_r0033_route_refuses_and_fabricates_nothing(self):
        satisfied = {'schema': 'implementaudit.current-route-scope.v1', 'authority_ceiling': 'READ_ONLY_CURRENT_ROUTE_FACT',
                     'route': {'route_state': 'SATISFIED', 'decision': 'NONE'},
                     'owner': {'controller_id': 'fixture-controller'}, 'host': {'host_session_id': THREAD}}
        for label, scope, error in (('satisfied', satisfied, 'INITIAL_TRANSFER_REQUIRES_CURRENT_PREOPEN_ROUTE'),
                                    ('absent', None, 'no current route scope')):
            with self.subTest(route=label):
                self.tearDown()
                self.setUp()
                route_owner = self._route_owner(scope)
                calls = []

                def transfer(runtime, producer, owner, opening, *, execute, deadline):
                    calls.append(opening)
                    self.assertTrue(execute)
                    self.assertLessEqual(deadline - time.monotonic(), 30)
                    # The EXISTING reader decides; this stand-in never reaches transfer/OPEN.
                    self.helper.read_preopen_route_v1(
                        (dict(self.preliminary, episode_owner={'module_pin': {}, 'repository': '.',
                                                               'controller': 'fixture-controller'}), {}), owner)
                    raise AssertionError('route reader admitted a non-current route')
                owners, producer = self._after_startup_owners(selected_owner=route_owner, transfer=transfer)
                self._write_open_inputs()
                with self.assertRaisesRegex(entry.EntryStop, 'R0033_ROUTE_OR_TRANSFER_REFUSED:.*' + error) as stopped:
                    self._runner(owners)._after_startup(claim, {}, None, producer, {'thread_id': THREAD})
                self.assertFalse(stopped.exception.unknown)
                self.assertEqual(len(calls), 1)
                self.assertEqual(self.journal.effects['R0033_OPEN']['state'], 'REFUSED_BEFORE_EFFECT')
                # m6: stage CAPTURE proves neither the interval transfer nor the warm resume happened.
                self.assertEqual(self.journal.effects['OWNED_INTERVAL_TRANSFER']['state'], 'REFUSED_BEFORE_EFFECT')
                self.assertEqual(self.journal.effects['WARM_THREAD_RESUME']['state'], 'REFUSED_BEFORE_EFFECT')
                route_owner.prepare_owned_rotation_observation_v1.assert_not_called()

    def test_failure_after_transfer_journals_transfer_and_resume_truthfully(self):
        # m6: transfer and warm thread/resume are real effects even when OPEN is never reached.
        for label, request, written, resume in (('resume-written', {'method': 'thread/resume', 'id': 3}, True, 'UNKNOWN'),
                                                ('resume-never-sent', None, False, 'REFUSED_BEFORE_EFFECT')):
            with self.subTest(case=label):
                self.tearDown()
                self.setUp()
                route_owner = self._route_owner(None)

                def transfer(runtime, producer, owner, opening, *, execute, deadline):
                    producer.loop._transfer_stage = 'SELECTED_NEEDS_RESUME'
                    producer.loop._request, producer.loop._written = request, written
                    raise TimeoutError('owned stdio deadline unavailable')
                owners, producer = self._after_startup_owners(selected_owner=route_owner, transfer=transfer)
                self._write_open_inputs()
                with self.assertRaisesRegex(entry.EntryStop, 'R0033_ROUTE_OR_TRANSFER_REFUSED'):
                    self._runner(owners)._after_startup(claim, {}, None, producer, {'thread_id': THREAD})
                effects = self.journal.effects
                self.assertEqual(effects['OWNED_INTERVAL_TRANSFER']['state'], 'CONFIRMED')
                self.assertEqual(effects['WARM_THREAD_RESUME']['state'], resume)
                self.assertEqual(effects['R0033_OPEN']['state'], 'REFUSED_BEFORE_EFFECT')

    def test_failure_after_open_in_flight_is_unknown_not_refused(self):
        route_owner = self._route_owner(None)

        def transfer(runtime, producer, owner, opening, *, execute, deadline):
            producer.loop._transfer_stage = 'OPEN_IN_FLIGHT'
            raise subprocess.TimeoutExpired('route-transaction.py open', 1)
        owners, producer = self._after_startup_owners(selected_owner=route_owner, transfer=transfer)
        self._write_open_inputs()
        with self.assertRaisesRegex(entry.EntryStop, 'R0033_OPEN_OUTCOME_UNKNOWN') as stopped:
            self._runner(owners)._after_startup(claim, {}, None, producer, {'thread_id': THREAD})
        self.assertTrue(stopped.exception.unknown)
        self.assertEqual(self.journal.effects['R0033_OPEN']['state'], 'UNKNOWN')
        route_owner.prepare_owned_rotation_observation_v1.assert_not_called()

    def _prepared(self):
        preparation = types.SimpleNamespace(
            registration=None, registration_oid='f' * 40, request_oid='e' * 40, _window_attempted=False,
            _window_issued=None, closed=0)
        preparation.register = lambda: (setattr(preparation, 'registration', {}), {'reservation_id': 'res-1'})[1]
        preparation.wait_request = lambda: {'executor': {'pid': 1}, 'source_bytes': 10, 'source_tokens': 3}
        preparation.close = lambda: setattr(preparation, 'closed', preparation.closed + 1)
        self.order = []

        def prepare(runtime, producer, owner, context):
            self.order.append('preparation')
            return preparation
        selected_owner = types.SimpleNamespace(
            OWNED_STDIO_SELECTION_PIN={'sha256': 'b' * 64},
            prepare_owned_rotation_observation_v1=prepare,
            arm_next_prepared_rotation_input_v1=mock.Mock(), publish_prepared_rotation_input_v1=mock.Mock())
        loop = mock.Mock()
        producer = types.SimpleNamespace(claim=claim, loop=loop)
        runner = types.SimpleNamespace(OR_STAGE_A_GRANT_PIN={'sha256': 'a' * 64})
        # Existing no-maintenance helper shape: no selected D hold, no maintenance binding (order recorded only).
        helper = _recording_no_maintenance_helper(self.order, self.journal)
        runtime = (dict(self.preliminary, rotation_input_owner={'issuer': ISSUER}), None, None, helper, None)
        return preparation, selected_owner, producer, runner, runtime

    def test_model_turn_authority_absent_or_mismatched_sends_nothing(self):
        for label in ('absent', 'mismatched'):
            with self.subTest(authority=label):
                self.tearDown()
                self.setUp()
                preparation, selected_owner, producer, runner, runtime = self._prepared()
                if label == 'mismatched':
                    mismatched = _authority(thread_id='another-thread', expires_at_ms=2 ** 62)
                    self.operator.write('model-turn-authority.json', mismatched)
                    self.operator.write('model-turn-decision.json', _decision(mismatched))
                expected = ('OPERATOR_OBJECT_ABSENT:model-turn-authority.json' if label == 'absent'
                            else 'MODEL_TURN_AUTHORITY_MISMATCH')
                with self.assertRaisesRegex(entry.EntryStop, expected):
                    self._runner(types.SimpleNamespace())._prepare_turn_publish(
                        claim, {}, runtime, producer, selected_owner, runner)
                selected_owner.arm_next_prepared_rotation_input_v1.assert_not_called()
                selected_owner.publish_prepared_rotation_input_v1.assert_not_called()
                producer.loop.call.assert_not_called()
                # R10 (historical review label): post-D preparation, then preparation; no bind without model-turn authority.
                self.assertEqual(self.order, ['post_d', 'preparation'])
                self.assertNotIn('TURN_START', self.journal.effects)
                self.assertEqual(self.journal.effects['PREPARATION_REGISTER']['state'], 'CONFIRMED')
                self.assertEqual(preparation.closed, 1)
                # M4: the end state is read back after close(); an unreadable source is UNKNOWN, never assumed.
                self.assertEqual(self.journal.effects['PREPARATION_REGISTER']['reconciled'], 'UNKNOWN')


def _recording_no_maintenance_helper(order, journal):
    """The existing no-maintenance helper shape (no D hold, no maintenance binding: both return None, so no gate is
    selected and no authority granted), recording only the order of the calls. bind records whether the driver had
    already journaled MODEL_TURN_AUTHORITY_VERIFIED when it bound."""
    def post_d(*args, **kwargs):
        order.append('post_d')

    def bind(*args):
        verified = any(event.get('kind') == 'MODEL_TURN_AUTHORITY_VERIFIED' for event in journal.events)
        order.append('bind_after_authority' if verified else 'bind_before_authority')
    return types.SimpleNamespace(prepare_dg18_post_d_interval_v1=post_d, bind_dg18_maintenance_health_v1=bind)


# ------------------------------------------------------------ run() through the consumer


class _World:
    """Fake durable records for the EXISTING claim readers the driver calls (read-only API surface)."""

    def __init__(self):
        self.blobs, self.source_oid, self.lock = {}, None, threading.Lock()
        self.managed = {'pointer': 'p0', 'marker': 'm0', 'controller': 'c0', 'invalidation': None}
        self.join = None

    def put(self, record):
        with self.lock:
            raw = json.dumps(record, sort_keys=True).encode()
            oid = _sha(raw)[:40]
            self.blobs[oid], self.source_oid = raw, oid

    def record(self):
        with self.lock:
            return json.loads(self.blobs[self.source_oid]) if self.source_oid else None

    def claim(self):
        world = self
        return types.SimpleNamespace(
            native_process_identity_v1=claim.native_process_identity_v1,
            native_input_revision_refs_v1=lambda context: {'source': 'refs/fixture/source', 'grant': 'refs/fixture/grant'},
            read_refs=lambda repo, names: {name: world.source_oid for name in names},
            read_blob=lambda repo, oid: world.blobs[oid],
            decode_json=lambda raw: json.loads(raw),
            managed=lambda context: dict(world.managed),
            require_current_generation_join_v1=lambda context: world.join)


SOURCE_BINDING = {'thread_id': THREAD, 'turn_id': 't1', 'grant_sha256': '9' * 64}


@unittest.skipUnless(WINDOWS, 'consumer liveness uses the Windows kernel process observer')
class RunThroughConsumerControls(unittest.TestCase):
    """Drives NativeHealthEntryV1.run() past Stage A to the consumer wait.

    Substituted: the Stage-A manager, producer/loop, selected owner and claim
    ref readers (fakes with the existing owners' call shapes). Real: the driver,
    its journal, authority/decision verification, freshness, consumer liveness
    against real OS processes, and consumer-outcome classification.
    """

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='nhe-run-')
        self.root = Path(self.temporary.name).resolve()
        (self.root / 'operator').mkdir()
        (self.root / 'profile').mkdir()
        self.operator = _Operator(self.root / 'operator', wait_seconds=2, poll=0.02)
        self.journal_path = self.root / 'journal.jsonl'
        self.journal = entry.EffectJournalV1(self.journal_path)
        self.world = _World()
        self.consumer_mode = 'exit_unpublished'
        self.children = []
        self.order = []

    def tearDown(self):
        with contextlib.suppress(Exception):
            self.journal._stream.close()
        for child in self.children:
            with contextlib.suppress(Exception):
                child.kill()
                child.wait(5)
        self.temporary.cleanup()

    def _consumer(self):
        """Stand-in for E: READY -> CLAIMED by a real short-lived process -> exit (and maybe publish)."""
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            record = self.world.record()
            if record and record.get('phase') == 'READY':
                child = subprocess.Popen([sys.executable, '-I', '-B', '-c', 'import time; time.sleep(0.3)'])
                self.children.append(child)
                executor = claim.native_process_identity_v1(child.pid)
                if self.consumer_mode == 'no_executor':
                    executor = None
                self.world.put(dict(record, phase='CLAIMED', executor=executor, transaction_id='tx-1'))
                if self.consumer_mode == 'published':
                    self.world.managed = dict(self.world.managed, pointer='p1')
                    self.world.join = {'pointer_oid': 'p1', 'receipt_token': 'r@1', 'archive_manifest': {
                        'native_input': {'observation': dict(SOURCE_BINDING, exact_usage={'totalTokens': 75},
                                                             reported_window=None, cutoff_revision=3)}}}
                child.wait(10)
                return
            time.sleep(0.02)

    def _owners(self, *, turn_error=None, open_factory_error=None, transfer_hook=None):
        world, fake_claim = self.world, self.world.claim()
        preliminary = {'profile_id': entry.WINDOW_PROFILE_V2, 'root_thread_id': THREAD,
                       'window_activation': {'host': {'model': 'stub-model'}},
                       'rotation_input_owner': {'issuer': ISSUER}, 'producer_capture_pin': None}
        final = dict(preliminary, producer_capture_pin={'path': 'capture', 'bytes': 1, 'sha256': 'c' * 64})
        authority = _authority(not_before_ms=0, expires_at_ms=2 ** 62, stage_a_grant_sha256='a' * 64)
        self.operator.write('provider-preliminary.json', preliminary)
        self.operator.write('open-arguments.json', {'request': 'r', 'packet': 'p', 'logical_task': 't',
                                                    'expected_record': 'e', 'binding_generation': 'g'})
        self.operator.write('model-turn-authority.json', authority)
        self.operator.write('model-turn-decision.json', _decision(authority))
        grant = self.root / 'grant.json'
        grant.write_text(json.dumps({'profile': str(self.root / 'profile'), 'operation': 'op-1'}))
        loop = types.SimpleNamespace(_transfer_stage='CAPTURE', _request=None, _written=False, native_state=None)
        # The launcher's close has run: both workers stopped and both pipes closed (pipes read back retired).
        stopped, closed = types.SimpleNamespace(is_alive=lambda: False), types.SimpleNamespace(closed=True)
        loop._reader = loop._writer = stopped
        loop.eof_evidence_v1 = lambda: dict(OWNER_EOF)  # The stdio owner observed EOF before releasing the read end.

        def call(method, params, deadline):
            loop._request, loop._written = {'method': method, 'id': 9}, True
            if method == 'turn/start':
                if turn_error is not None:
                    raise turn_error
                return {'turn': {'id': 't1'}}
            return {'thread': {'id': THREAD}}

        def wait_terminal(turn, deadline):
            wall, mono = time.time_ns() // 1_000_000, time.monotonic_ns()
            loop.native_state = types.SimpleNamespace(
                _snapshot={'received_at_unix_ms': wall}, _received_monotonic_ns=mono,
                _reported_window={'received_at_unix_ms': wall, 'received_monotonic_ns': mono})
        loop.call, loop.wait_terminal = call, wait_terminal
        producer = types.SimpleNamespace(seal=lambda runtime: {'schema': 'fixture-capture'}, loop=loop,
                                         claim=fake_claim, process_identity={'pid': 1},
                                         process=types.SimpleNamespace(pid=1, poll=lambda: 0, stdin=closed,
                                                                       stdout=closed))
        preparation = types.SimpleNamespace(reservation_id='res-1', registration=None, registration_oid=None,
                                            request_oid=None, _window_attempted=False, _window_issued=None)
        base = {'reservation_id': 'res-1', 'binding': SOURCE_BINDING, 'exact_usage': {'totalTokens': 75},
                'reported_window': None, 'cutoff_revision': 3}

        def register():
            preparation.registration, preparation.registration_oid = {}, 'f' * 40
            world.put(dict(base, phase='REGISTERED'))
            return {'reservation_id': 'res-1'}

        def wait_request():
            world.put(dict(base, phase='REQUESTED'))
            preparation.request_oid = world.source_oid
            return {'executor': {'pid': 2}, 'source_bytes': 10, 'source_tokens': 3}

        def close():  # Mirrors claim:2131-2137: only an un-issued REGISTERED/REQUESTED record is cancelled.
            record = world.record()
            if record and record['phase'] in ('REGISTERED', 'REQUESTED'):
                world.put(dict(record, phase='CANCELLED'))
        preparation.register, preparation.wait_request, preparation.close = register, wait_request, close

        def arm(runtime, producer_, owner, preparation_, params):
            self.order.append('arm')
            now = time.time_ns() // 1_000_000
            preparation._window_issued = _canonical({'not_before_unix_ms': now, 'expires_at_unix_ms': now + 20000})

        @contextlib.contextmanager
        def publish(runtime, producer_, owner, preparation_, state):
            self.order.append('publish')
            world.put(dict(world.record(), phase='READY'))
            try:
                yield types.SimpleNamespace(ready_outcome='READY', snapshot={'reservation_id': 'res-1'})
            finally:  # Existing finish(): READY/CLAIMED -> REVOKED.
                record = world.record()
                if record['phase'] in ('READY', 'CLAIMED'):
                    world.put(dict(record, phase='REVOKED'))
        self.selected_owner = types.SimpleNamespace(
            OWNED_STDIO_SELECTION_PIN={'sha256': 'b' * 64},
            prepare_owned_rotation_observation_v1=lambda *args: (self.order.append('preparation'), preparation)[1],
            arm_next_prepared_rotation_input_v1=arm, publish_prepared_rotation_input_v1=publish,
            _np_episode=lambda runtime: {'open_record_oid': 'r1', 'open_record_identity': 'id1', 'logical_task': 't'})

        def transfer(runtime, producer_, owner, opening, *, execute, deadline):
            if transfer_hook is not None:
                transfer_hook(loop)
            loop._transfer_stage = 'OPEN_VERIFIED'
            return {'status': 'EXISTING_OPEN_VERIFIED_NATIVE_CHILD_NOT_STARTED',
                    'open': {'record_oid': 'r1', 'record_identity': 'id1'}}

        @contextlib.contextmanager
        def open_stage_a(owner, source, context, *, emit):
            yield producer, {'thread_id': THREAD, 'source_path': 'rollout.jsonl'}

        def factory(*args, **kwargs):
            if open_factory_error is not None:
                raise open_factory_error
            return open_stage_a(*args, **kwargs)
        runner = types.SimpleNamespace(OR_STAGE_A_GRANT_PIN={'path': str(grant), 'sha256': 'a' * 64},
                                       open_owned_or_stage_a_v1=factory)
        return types.SimpleNamespace(
            claim=fake_claim, load_runner=lambda: runner, context=lambda controller: {'repo': self.root},
            source_template=types.SimpleNamespace(validate_owned_stdio_selection_shape_v1=lambda value: None),
            seal_runtime=lambda selected: ('seal-runtime',), load_selected_owner=lambda: self.selected_owner,
            selected_runtime=lambda owner, preliminary: (final, None, None, types.SimpleNamespace(
                initial_transfer_and_open_v1=transfer,
                **vars(_recording_no_maintenance_helper(self.order, self.journal))), None))

    def _run(self, owners):
        consumer = threading.Thread(target=self._consumer, daemon=True)
        consumer.start()
        try:
            return entry.NativeHealthEntryV1(
                owners=owners, operator=self.operator, journal=self.journal, binding=None,
                controller='fixture-controller', operation='op-1', consumer_wait_seconds=3,
                scope=entry.SCOPE_FULL, acknowledge_unadopted_model_turn_authority=True).run()
        finally:
            consumer.join(15)

    def _records(self):
        return [json.loads(line) for line in self.journal_path.read_text().splitlines()]

    def test_executor_exit_without_durable_outcome_is_unknown_not_completed(self):
        final = self._run(self._owners())
        self.assertEqual(final['status'], 'STOPPED_UNKNOWN')
        self.assertEqual(final['effects']['CLAIM_CONSUMPTION'], 'UNKNOWN')
        observed = [e for e in self.journal.events if e['kind'] == 'CLAIM_CONSUMER_OBSERVED'][0]
        self.assertIs(observed['executor_exited'], True)  # Exit alone is observed, and is not success.
        stops = [e['code'] for e in self.journal.events if e['kind'] == 'ENTRY_STOP']
        self.assertEqual(stops, ['CLAIM_CONSUMER_OUTCOME_NOT_IN_OWNER_RECORDS'])
        # M4: every effect's end state is read back after close() and the open episode is retained.
        self.assertEqual(final['reconciled'], {'PREPARATION_REGISTER': 'REVOKED_BY_EXISTING_OWNER',
                                               'CLAIM_CLI_REQUEST': 'REVOKED_BY_EXISTING_OWNER',
                                               'CLAIM_CONSUMPTION': 'REVOKED_BY_EXISTING_OWNER',
                                               'R0033_OPEN': 'RETAINED'})
        self.assertEqual(self._records()[-1]['kind'], 'FINAL')

    def test_exact_published_join_is_the_only_completed_consumer_outcome(self):
        self.consumer_mode = 'published'
        final = self._run(self._owners())
        self.assertEqual(final['status'], 'COMPLETED_ONE_BOUNDED_ENTRY')
        self.assertEqual(final['effects']['CLAIM_CONSUMPTION'], 'RETAINED')
        self.assertEqual(final['effects']['TURN_START'], 'CONFIRMED')
        self.assertEqual(final['effects']['READY_PUBLICATION'], 'CONFIRMED')
        self.assertEqual(final['effects']['OWNED_INTERVAL_TRANSFER'], 'CONFIRMED')
        self.assertEqual(final['effects']['WARM_THREAD_RESUME'], 'CONFIRMED')
        self.assertEqual(final['reconciled']['R0033_OPEN'], 'RETAINED')
        self.assertEqual(final['unknown'], [])

    def test_maintenance_call_order_with_the_no_maintenance_helper(self):
        # R10 (historical D7 review 2 finding 9): the source's order is post-D interval preparation, then preparation, then
        # bind only after model-turn authority, then (with a bound gate) verify_interval_v1 before publish.
        self.consumer_mode = 'published'
        final = self._run(self._owners())
        self.assertEqual(final['status'], 'COMPLETED_ONE_BOUNDED_ENTRY')
        self.assertEqual(self.order, ['post_d', 'preparation', 'bind_after_authority', 'arm', 'publish'])
        # With no gate bound (bind returned None) there is no verify_interval_v1 to order and the ordinary publish
        # is used: the fake selected owner has no DG18 publish, so selecting it would have failed.
        self.assertFalse(hasattr(self.selected_owner, 'publish_prepared_dg18_rotation_input_v1'))
        self.assertNotIn('DG18_MECHANICAL_SENDER_GUARD_BOUND', [e['kind'] for e in self.journal.events])

    def test_full_scope_journal_write_failure_is_never_clean_completion(self):
        # R8 (D7 review 2 finding 7): mirrors the STAGE_A_ONLY_COMPLETED_JOURNAL_INCOMPLETE downgrade.
        self.consumer_mode = 'published'
        write = self.journal._write

        def failing(record):
            if record.get('kind') == 'RETIREMENT':
                raise OSError('fixture: RETIREMENT write failed')
            return write(record)
        self.journal._write = failing
        final = self._run(self._owners())
        self.assertEqual(final['status'], 'COMPLETED_WITH_INCOMPLETE_JOURNAL')
        self.assertEqual((final['journal_write_failures'], final['unknown']), (1, []))
        self.assertEqual(self._records()[-1]['status'], 'COMPLETED_WITH_INCOMPLETE_JOURNAL')
        self.assertNotIn('COMPLETED_WITH_INCOMPLETE_JOURNAL', join_module.SUCCESS_STATUSES)
        # The join half (journal_write_failures > 0 never proceeds, even under a success status) is
        # JoinOptionalResultFieldTests in native_job_owner_test.py.

    def test_interrupt_in_transfer_after_admission_closed_is_not_displaced(self):
        # R7 (D7 review 2 finding 6): an earlier best-effort write fails (admission closes), then an interrupt
        # inside initial_transfer_and_open_v1 after OPEN_IN_FLIGHT. The handler's attempted() raises EntryStop
        # (admission closed); the interrupt must already be queued so FINAL says interrupted and it is re-raised.
        self.consumer_mode = 'never'
        write = self.journal._write

        def hook(loop):
            def failing(record):
                if record.get('kind') == 'FIXTURE_BEST_EFFORT':
                    raise OSError('fixture: best-effort write failed')
                return write(record)
            self.journal._write = failing
            self.assertFalse(self.journal.event_safely('FIXTURE_BEST_EFFORT'))
            self.journal._write = write
            loop._transfer_stage = 'OPEN_IN_FLIGHT'
            raise KeyboardInterrupt('fixture interrupt inside initial_transfer_and_open_v1')
        with self.assertRaises(KeyboardInterrupt) as raised:
            self._run(self._owners(transfer_hook=hook))
        self.assertIn('inside initial_transfer_and_open_v1', str(raised.exception))
        final = self._records()[-1]
        self.assertEqual(final['kind'], 'FINAL')
        self.assertIs(final['interrupted'], True)
        self.assertEqual(final['status'], 'STOPPED_UNKNOWN')
        self.assertGreaterEqual(final['journal_write_failures'], 1)
        self.assertIn('R0033_OPEN', final['unknown'])
        stops = [r.get('code') for r in self._records() if r['kind'] == 'ENTRY_STOP']
        self.assertIn('JOURNAL_WRITE_FAILED_EFFECT_ADMISSION_CLOSED', stops)

    def test_owner_exception_whose_repr_raises_still_writes_final(self):
        class BadRepr(Exception):
            def __repr__(self):
                raise RuntimeError('no repr')
        final = self._run(self._owners(open_factory_error=BadRepr()))
        self.assertEqual(final['status'], 'STOPPED_OWNER_REFUSAL')
        stop = [r for r in self._records() if r['kind'] == 'ENTRY_STOP'][0]
        self.assertEqual(stop['error'], '<repr() raised RuntimeError>')
        self.assertEqual(self._records()[-1]['kind'], 'FINAL')

    def test_claimed_without_executor_identity_never_counts_as_exited(self):
        self.consumer_mode = 'no_executor'
        final = self._run(self._owners())
        self.assertEqual(final['status'], 'STOPPED_UNKNOWN')
        observed = [e for e in self.journal.events if e['kind'] == 'CLAIM_CONSUMER_OBSERVED'][0]
        self.assertIsNone(observed['executor_exited'])
        self.assertEqual(observed['liveness'], 'EXECUTOR_IDENTITY_SHAPE')
        self.assertEqual(final['effects']['CLAIM_CONSUMPTION'], 'UNKNOWN')

    def test_authority_absent_after_request_reconciles_cancelled_records(self):
        self.consumer_mode = 'never'
        owners = self._owners()
        (self.root / 'operator/model-turn-authority.json').unlink()
        final = self._run(owners)
        self.assertEqual(final['status'], 'REFUSED')
        self.assertNotIn('TURN_START', final['effects'])
        self.assertEqual(final['reconciled'], {'PREPARATION_REGISTER': 'REVOKED_BY_EXISTING_OWNER',
                                               'CLAIM_CLI_REQUEST': 'REVOKED_BY_EXISTING_OWNER',
                                               'R0033_OPEN': 'RETAINED'})

    def test_interrupt_during_turn_writes_final_and_reraises(self):
        self.consumer_mode = 'never'
        owners = self._owners(turn_error=KeyboardInterrupt())
        with self.assertRaises(KeyboardInterrupt):
            self._run(owners)
        records = self._records()
        self.assertEqual(records[-1]['kind'], 'FINAL')
        self.assertEqual(records[-1]['status'], 'STOPPED_UNKNOWN')
        self.assertEqual(records[-1]['effects']['TURN_START'], 'UNKNOWN')  # written=true: never resent.
        self.assertIn('TURN_START', records[-1]['unknown'])
        self.assertIn('INTERRUPTED', [r.get('code') for r in records if r['kind'] == 'ENTRY_STOP'])

    def test_interrupt_with_failing_retirement_observer_still_writes_final(self):
        self.consumer_mode = 'never'
        owners = self._owners(open_factory_error=SystemExit(3))

        broken = mock.Mock(side_effect=entry.EntryStop('RETIREMENT_READBACK_BROKEN', unknown=True))
        with mock.patch.object(entry.NativeHealthEntryV1, '_retire_observed', broken):
            with self.assertRaises(SystemExit):
                self._run(owners)
        final = self._records()[-1]
        self.assertEqual(final['kind'], 'FINAL')
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'UNKNOWN'})  # INTENDED, never settled.
        self.assertEqual(final['retirement']['disposition'], 'INCOMPLETE')
        self.assertIn('RETIREMENT_READBACK_FAILED', final['retirement']['reasons'])


@unittest.skipUnless(WINDOWS, 'the real launcher and claim process identity are Windows-only')
class StageASelectionPauseControls(unittest.TestCase):
    """B1: the operator selects the grant WHILE the driver waits, within the bounded operator wait."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='nhe-pause-')
        self.root = Path(self.temporary.name).resolve()
        (self.root / 'operator').mkdir()
        self.runner_path = self.root / 'producer' / 'owned_stdio_or_start.py'
        self.runner_path.parent.mkdir()
        shutil.copyfile(PROSPECTIVE / 'owned_stdio_or_start.py', self.runner_path)
        self.journal_path = self.root / 'journal.jsonl'
        self.journal = entry.EffectJournalV1(self.journal_path)

    def tearDown(self):
        with contextlib.suppress(Exception):
            self.journal._stream.close()
        self.temporary.cleanup()

    def _owners(self):
        context = {'repo': self.root, 'controller': 'fixture-controller', 'claim_id': '1' * 32,
                   'run_root_identity': '.IMPLEMENTAUDIT/runs/fixture-Ab12Cd'}
        return types.SimpleNamespace(
            claim=claim, load_runner=lambda: entry.load_module('_nhe_pause_runner', self.runner_path),
            context=lambda controller: context, source_template=None)

    def _select_after(self, delay):
        """Operator action during the pause: fill the slot through the provisioning tool's own writer."""
        grant = self.root / 'grant.json'
        fields = ['schema', 'operation', 'effect', 'owner_decision_locator', 'operator', 'runner_process',
                  'runner_template', 'subject', 'candidate', 'tree', 'expected_old', 'receipt_token', 'binary',
                  'profile', 'profile_config', 'producer_pins', 'initialize', 'thread_start', 'expires_at_ms',
                  'maximum_seconds']
        value = {k: 'fixture' for k in fields}
        value.update(schema='implementaudit.or-owned-stdio-stage-a.v2', operation='op-1',
                     effect='ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION', profile=str(self.root / 'profile'),
                     runner_process=claim.native_process_identity_v1(os.getpid()),
                     expires_at_ms=2 ** 62, maximum_seconds=600, subject={'controller': 'someone-else'})
        grant.write_bytes(_canonical(value))
        raw = grant.read_bytes()
        pin = {'path': str(grant), 'bytes': len(raw), 'sha256': _sha(raw)}
        provision = _load('_nhe_provision_writer', PROVISION)

        def act():
            time.sleep(delay)
            before = self.runner_path.read_bytes()
            provision.replace_slot(self.runner_path, before, provision.with_pin(before, 'OR_STAGE_A_GRANT_PIN', pin))
        thread = threading.Thread(target=act, daemon=True)
        thread.start()
        return thread

    def test_selection_during_bounded_wait_reaches_the_real_launcher(self):
        operator = _Operator(self.root / 'operator', wait_seconds=5, poll=0.02)
        thread = self._select_after(0.5)
        with mock.patch.object(subprocess, 'Popen') as spawn, \
                mock.patch('http.client.HTTPSConnection', side_effect=AssertionError('network')):
            final = entry.NativeHealthEntryV1(owners=self._owners(), operator=operator, journal=self.journal,
                                              binding=None, controller='fixture-controller', operation='op-1',
                                              scope=entry.SCOPE_FULL, acknowledge_unadopted_model_turn_authority=True).run()
            spawn.assert_not_called()
        thread.join(5)
        kinds = [e['kind'] for e in self.journal.events]
        self.assertIn('STAGE_A_SELECTION_OBSERVED', kinds)
        # Past the pause, the REAL launcher refused the deliberately foreign subject before any receipt.
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'REFUSED_BEFORE_EFFECT'})
        self.assertEqual(final['status'], 'STOPPED_OWNER_REFUSAL')
        stop = [e for e in self.journal.events if e['kind'] == 'ENTRY_STOP'][0]
        self.assertIn('OR_STAGE_A_SUBJECT_OR_OPERATOR_PROCESS_CHANGED', stop['error'])

    def test_no_selection_within_wait_refuses_cleanly_with_final(self):
        operator = _Operator(self.root / 'operator', wait_seconds=0.6, poll=0.02)
        started = time.monotonic()
        with mock.patch.object(subprocess, 'Popen') as spawn:
            final = entry.NativeHealthEntryV1(owners=self._owners(), operator=operator, journal=self.journal,
                                              binding=None, controller='fixture-controller', operation='op-1',
                                              scope=entry.SCOPE_FULL, acknowledge_unadopted_model_turn_authority=True).run()
            spawn.assert_not_called()
        self.assertGreaterEqual(time.monotonic() - started, 0.6)  # It waited the full bounded pause.
        self.assertEqual(final['status'], 'REFUSED')
        self.assertEqual(final['effects'], {})
        records = [json.loads(line) for line in self.journal_path.read_text().splitlines()]
        self.assertEqual(records[-1]['kind'], 'FINAL')
        self.assertEqual([r['code'] for r in records if r['kind'] == 'ENTRY_STOP'], ['OR_STAGE_A_GRANT_UNSELECTED'])

    def test_operator_wait_cannot_exceed_stage_a_bound(self):
        with self.assertRaisesRegex(entry.EntryStop, 'OPERATOR_WAIT_OUTSIDE_STAGE_A_BOUND'):
            _Operator(self.root / 'operator', wait_seconds=601)


@unittest.skipUnless(shutil.which('git'), 'git is required for committed-blob code pins')
class CommittedCodePinControls(unittest.TestCase):
    """m3: reader/observation pins come from committed blobs, never trust-on-first-use disk bytes."""

    def test_pins_bind_committed_blobs_and_refuse_local_modification(self):
        with tempfile.TemporaryDirectory(prefix='nhe-pins-') as temporary:
            repo = Path(temporary).resolve()
            scripts = repo / 'skills/implementaudit/scripts'
            scripts.mkdir(parents=True)
            names = ('codex-recovery-native-reader.py', 'compaction-result-observation.py')
            for name in names:
                (scripts / name).write_bytes(('# ' + name + '\n').encode())
            _git('init', '--quiet', cwd=repo)
            _git('-c', 'core.autocrlf=false', 'add', '.', cwd=repo)
            _git('-c', 'user.name=fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '--quiet', '-m', 'x',
                 cwd=repo)
            pins = entry.code_pins_v1(scripts, repo)
            self.assertEqual(pins[str(Path('implementaudit/scripts') / names[0])],
                             _sha(('# ' + names[0] + '\n').encode()))
            (scripts / names[1]).write_bytes(b'# substituted on disk\n')
            with self.assertRaisesRegex(entry.EntryStop, 'CODE_PIN_DIFFERS_FROM_COMMITTED:' + names[1]):
                entry.code_pins_v1(scripts, repo)
            (scripts / names[0]).unlink()
            _git('-c', 'core.autocrlf=false', 'rm', '--quiet', '--cached', 'skills/implementaudit/scripts/' + names[0],
                 cwd=repo)
            _git('-c', 'user.name=fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '--quiet', '-m', 'y',
                 cwd=repo)
            with self.assertRaisesRegex(entry.EntryStop, 'CODE_PIN_COMMITTED_BLOB_UNREADABLE'):
                entry.code_pins_v1(scripts, repo)


class ProvisioningHelperControls(unittest.TestCase):
    """m4: provisioning edges, exercised on the tool's own functions."""

    @classmethod
    def setUpClass(cls):
        cls.provision = _load('_nhe_provision_helpers', PROVISION)

    def test_tokenizer_must_be_regular_exact_size(self):
        with tempfile.TemporaryDirectory(prefix='nhe-tokenizer-') as temporary:
            selection = Path(temporary).resolve() / 'provider-selection.json'
            tokenizer = selection.with_name('cl100k_base.tiktoken')
            with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'TOKENIZER_BESIDE_SELECTION_ABSENT_OR_ALIASED'):
                self.provision.tokenizer_beside(selection)
            tokenizer.mkdir()
            with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'TOKENIZER_BESIDE_SELECTION_ABSENT_OR_ALIASED'):
                self.provision.tokenizer_beside(selection)
            tokenizer.rmdir()
            tokenizer.write_bytes(b'x' * (self.provision.TOKENIZER_BYTES - 1))
            with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'TOKENIZER_BESIDE_SELECTION_SIZE'):
                self.provision.tokenizer_beside(selection)
            tokenizer.write_bytes(b'x' * self.provision.TOKENIZER_BYTES)
            self.assertEqual(self.provision.tokenizer_beside(selection), tokenizer)

    def test_target_claim_executes_only_reviewed_bytes(self):
        with tempfile.TemporaryDirectory(prefix='nhe-claim-') as temporary:
            target = Path(temporary).resolve()
            scripts = target / 'skills/implementaudit/scripts'
            scripts.mkdir(parents=True)
            reviewed = (SCRIPTS / 'claim-run-rotation.py').read_bytes()
            (scripts / 'claim-run-rotation.py').write_bytes(reviewed)
            self.assertEqual(self.provision.target_claim(target)[1], reviewed)
            (scripts / 'claim-run-rotation.py').write_bytes(reviewed + b'\n# local change\n')
            with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'TARGET_CLAIM_DIFFERS_FROM_PRODUCT'):
                self.provision.target_claim(target)

    def test_producer_root_inside_product_checkout_refuses(self):
        with tempfile.TemporaryDirectory(prefix='nhe-root-') as temporary:
            target = Path(temporary).resolve()
            for root in (REPO / 'producer-fixture', REPO):
                with self.subTest(root=str(root)):
                    with self.assertRaisesRegex(self.provision.ProvisionRefusal,
                                                'PRODUCER_ROOT_MUST_BE_OUTSIDE_PRODUCT_CHECKOUT'):
                        self.provision.producer_root(target, str(root))
            self.assertEqual(self.provision.producer_root(target, str(target.parent / 'producer-ok')),
                             target.parent / 'producer-ok')

    OWNER_ARGUMENTS = {'--owner-decision-locator': 'sha256:' + '0f' * 32, '--operator': 'fixture-operator',
                       '--operation': 'fixture-op', '--expires-at-ms': str(2 ** 62), '--maximum-seconds': '600',
                       '--model': 'fixture-model', '--model-provider': 'openai',
                       '--initialize-json': '{"clientInfo":{"name":"fixture","version":"0"}}'}

    def test_template_refuses_missing_owner_decisions_before_any_read_or_write(self):
        with tempfile.TemporaryDirectory(prefix='nhe-template-') as temporary:
            out = Path(temporary).resolve() / 'template.json'
            base = ['stage-a-template', '--target', Path(temporary).resolve() / 'absent-target',
                    '--producer-root', Path(temporary).resolve() / 'absent-producer', '--out', out, '--execute']
            cases = [('--owner-decision-locator', None, 'OWNER_DECISION_LOCATOR_ABSENT'),
                     ('--owner-decision-locator', '', 'OWNER_DECISION_LOCATOR_ABSENT'),
                     ('--operator', None, 'OWNER_DECISION_FIELD_ABSENT:operator'),
                     ('--operation', None, 'OWNER_DECISION_FIELD_ABSENT:operation'),
                     ('--expires-at-ms', None, 'OWNER_DECISION_FIELD_ABSENT:expires_at_ms'),
                     ('--maximum-seconds', None, 'OWNER_DECISION_FIELD_ABSENT:maximum_seconds'),
                     ('--model', None, 'OWNER_DECISION_FIELD_ABSENT:model'),
                     ('--model-provider', None, 'OWNER_DECISION_FIELD_ABSENT:modelProvider'),
                     ('--initialize-json', None, 'INITIALIZE_PARAMS_ABSENT'),
                     ('--maximum-seconds', '601', 'OWNER_DECISION_FIELD:maximum_seconds'),
                     ('--expires-at-ms', '1', 'OWNER_DECISION_FIELD:expires_at_ms')]
            for flag, value, reason in cases:
                with self.subTest(reason=reason, value=value):
                    arguments = dict(self.OWNER_ARGUMENTS)
                    if value is None:
                        del arguments[flag]
                    else:
                        arguments[flag] = value
                    code, result = _provision(*base, *[item for pair in arguments.items() for item in pair])
                    self.assertEqual((code, result), (2, {'status': 'REFUSED', 'reason': reason}))
                    self.assertFalse(out.exists())
            # With every owner decision (and the installation receipt input) present the refusal moves on to
            # the environment checks.
            base[2] = REPO
            code, result = _provision(*base, *[item for pair in self.OWNER_ARGUMENTS.items() for item in pair],
                                      '--installation-receipt', _installation_receipt_file(temporary))
            self.assertEqual((code, result), (2, {'status': 'REFUSED', 'reason': 'TARGET_MUST_BE_SEPARATE_CHECKOUT'}))
            self.assertFalse(out.exists())

    def test_template_copies_owner_fields_verbatim_and_launcher_refuses_it_unbound(self):
        options = types.SimpleNamespace(owner_decision_locator='sha256:' + '0f' * 32, operator='op', operation='op-1',
                                        expires_at_ms=2 ** 62, maximum_seconds=600, model='m', model_provider='p',
                                        initialize_json='{"clientInfo":{"name":"n"}}')
        decisions, initialize = self.provision.stage_a_owner_decisions_v1(options, now_ms=1)
        repo = REPO.parent / 'fixture-repo'
        facts = {'schema': self.provision.INITIAL_STAGE_A, 'runner_template': {'bytes': 1, 'sha256': '1' * 64},
                 'native_compatibility': _compatibility_record({'bytes': 1, 'sha256': 'a' * 64}),
                 'subject': {'controller': 'c', 'claim_id': '1' * 32, 'run_root_identity': 'r', 'repository': str(repo)},
                 'candidate': 'h', 'tree': 't', 'expected_old': {}, 'receipt_token': 'x', 'binary': {},
                 'profile': 'p', 'profile_config': {}, 'producer_pins': {}, 'cwd': str(repo),
                 'initial_guard_sha256': '2' * 64}
        template = self.provision.stage_a_template_v1(decisions, initialize, facts)
        for name in ('owner_decision_locator', 'operator', 'operation', 'expires_at_ms', 'maximum_seconds'):
            self.assertEqual(template[name], getattr(options, name))
        self.assertEqual(template['thread_start'], {'cwd': str(repo), 'model': 'm', 'modelProvider': 'p',
                                                    'sandbox': 'read-only', 'approvalPolicy': 'never',
                                                    'experimentalRawEvents': True})
        self.assertEqual(template['runner_process'], self.provision.RUN_TIME_BINDING)
        self.assertEqual(template['effect'], 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION')
        # The REAL launcher scope check accepts the template's shape and owner fields, then refuses the
        # unbound runner_process: a template can never start anything until bound at run time.
        launcher = entry.load_module('_nhe_template_launcher', PROSPECTIVE / 'owned_stdio_or_start.py')
        context = {'repo': repo, 'controller': 'c', 'claim_id': '1' * 32, 'run_root_identity': 'r'}
        owner = types.SimpleNamespace(native_process_identity_v1=lambda pid: {'pid': pid, 'creation_filetime': 1,
                                                                              'image': sys.executable})
        with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_SUBJECT_OR_OPERATOR_PROCESS_CHANGED'):
            launcher._validate_scope(owner, context, template)
        v2 = dict(facts, schema=self.provision.POINTER_STAGE_A)
        del v2['initial_guard_sha256']
        self.assertNotIn('initial_guard_sha256', self.provision.stage_a_template_v1(decisions, initialize, v2))
        # Revision 6: the named form differs only in schema and effect; the real launcher accepts its shape too.
        named = self.provision.stage_a_template_v1(decisions, initialize,
                                                   dict(facts, schema=self.provision.NAMED_INITIAL_STAGE_A))
        self.assertEqual(set(named), set(template))
        self.assertEqual({k for k in named if named[k] != template[k]}, {'schema', 'effect'})
        self.assertEqual(named['effect'], 'ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION')
        with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_SUBJECT_OR_OPERATOR_PROCESS_CHANGED'):
            launcher._validate_scope(owner, context, named)
        # Negative control: the named schema with the unnamed effect is refused by the launcher's scope check.
        with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_GRANT_SCOPE'):
            launcher._validate_scope(owner, context, dict(named, effect=template['effect']))

    def test_initial_schema_has_no_platform_default_and_both_forms_are_selectable(self):
        choose = self.provision.stage_a_initial_schema_v1
        self.assertIsNone(choose(None))  # Review 5 n-D: no default on any platform.
        self.assertEqual(choose('initial-v2'), self.provision.INITIAL_STAGE_A)
        self.assertEqual(choose('named-initial-v2'), self.provision.NAMED_INITIAL_STAGE_A)
        # Historical choice names are never silently reinterpreted as the successor schemas.
        for bad in ('v2', 'named', '', 'implementaudit.or-owned-stdio-stage-a.named-initial-v1',
                    'initial-v1', 'named-initial-v1'):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, '^STAGE_A_INITIAL_SCHEMA$'):
                    choose(bad)
        # Every schema the tool can produce is one the launcher and select-stage-a accept.
        for schema in self.provision.INITIAL_SCHEMA_CHOICES.values():
            self.assertIn(schema, self.provision.STAGE_A_SCHEMAS)

    def test_schema_follows_subject_state_and_explicit_choice_is_not_ignored(self):
        state = self.provision.stage_a_schema_for_state_v1
        pre, pointer = {'pointer': None, 'marker': None}, {'pointer': 'p' * 40, 'marker': None}
        named, initial = self.provision.NAMED_INITIAL_STAGE_A, self.provision.INITIAL_STAGE_A
        self.assertEqual(state(pre, named), named)
        self.assertEqual(state(pre, initial), initial)
        # n-D: before a pointer exists the operator must choose; there is no default.
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, '^STAGE_A_INITIAL_SCHEMA_REQUIRED$'):
            state(pre, None)
        self.assertEqual(state(pointer, None), self.provision.POINTER_STAGE_A)  # Control: no choice needed.
        self.assertEqual(state({'pointer': None, 'marker': 'm' * 40}, None), self.provision.POINTER_STAGE_A)
        with self.assertRaisesRegex(self.provision.ProvisionRefusal,
                                    'STAGE_A_INITIAL_SCHEMA_NOT_APPLICABLE_POINTER_EXISTS'):
            state(pointer, named)
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'STAGE_A_INITIAL_SCHEMA'):
            state(pre, self.provision.POINTER_STAGE_A)

    def test_initial_schema_help_states_wire_assumptions_and_durable_name(self):
        result = subprocess.run([sys.executable, '-B', str(PROVISION), 'stage-a-template', '--help'],
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        text = ' '.join(result.stdout.split())
        for phrase in ('required when no pointer exists', 'thread/name/set', 'thread/name/updated',
                       '{threadId, threadName}', 'not yet observed on a real host', 'receipt is spent',
                       "durable thread name 'DG18 owned startup'"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)
        described = text.split('--initial-schema INITIAL_SCHEMA')[-1].split('--out OUT')[0]
        self.assertIn('named-initial-v2', described)
        self.assertNotIn('default', described.lower())

    def test_absent_target_is_a_structured_refusal_not_a_traceback(self):
        with tempfile.TemporaryDirectory(prefix='nhe-target-') as temporary:
            absent = Path(temporary).resolve() / 'absent-target'
            arguments = [item for pair in self.OWNER_ARGUMENTS.items() for item in pair]
            code, result = _provision('stage-a-template', '--target', absent, '--producer-root', absent,
                                      '--out', Path(temporary).resolve() / 't.json', '--execute', *arguments,
                                      '--initial-schema', 'initial-v2',
                                      '--installation-receipt', _installation_receipt_file(temporary))
            self.assertEqual((code, result), (2, {'status': 'REFUSED', 'reason': 'TARGET_ABSENT_OR_RELATIVE'}))
            code, result = _provision('status', '--target', absent)
            self.assertEqual((code, result), (2, {'status': 'REFUSED', 'reason': 'TARGET_ABSENT_OR_RELATIVE'}))
            # Control: an existing target passes this check and meets the next one.
            code, result = _provision('status', '--target', REPO)
            self.assertEqual((code, result), (2, {'status': 'REFUSED', 'reason': 'TARGET_MUST_BE_SEPARATE_CHECKOUT'}))

    def test_cli_refuses_an_unknown_initial_schema_before_any_environment_read(self):
        with tempfile.TemporaryDirectory(prefix='nhe-template-') as temporary:
            out = Path(temporary).resolve() / 'template.json'
            arguments = [item for pair in self.OWNER_ARGUMENTS.items() for item in pair]
            base = ['stage-a-template', '--target', Path(temporary).resolve() / 'absent-target',
                    '--producer-root', Path(temporary).resolve() / 'absent-producer', '--out', out, '--execute']
            code, result = _provision(*base, *arguments, '--initial-schema', 'named-v9')
            self.assertEqual((code, result), (2, {'status': 'REFUSED', 'reason': 'STAGE_A_INITIAL_SCHEMA'}))
            self.assertFalse(out.exists())
            # Control: a valid choice proceeds to the environment checks.
            base[2] = REPO
            code, result = _provision(*base, *arguments, '--initial-schema', 'initial-v2',
                                      '--installation-receipt', _installation_receipt_file(temporary))
            self.assertEqual((code, result), (2, {'status': 'REFUSED', 'reason': 'TARGET_MUST_BE_SEPARATE_CHECKOUT'}))
            self.assertFalse(out.exists())


class ConsumerLivenessControls(unittest.TestCase):
    def test_malformed_or_absent_executor_is_unknown(self):
        for executor in (None, {}, {'pid': 1}, {'pid': 1, 'creation_filetime': 1, 'image': 'x', 'extra': 1}):
            with self.subTest(executor=executor):
                self.assertEqual(entry.executor_liveness_v1(claim, executor), ('UNKNOWN', 'EXECUTOR_IDENTITY_SHAPE'))

    @unittest.skipUnless(WINDOWS, 'Windows kernel process observer')
    def test_live_then_exited_process_and_unreadable_identity(self):
        child = subprocess.Popen([sys.executable, '-I', '-B', '-c', 'import time; time.sleep(30)'])
        try:
            identity = claim.native_process_identity_v1(child.pid)
            self.assertEqual(entry.executor_liveness_v1(claim, identity)[0], 'ALIVE')
            # An identity error that is not a definite absence (e.g. access denied) is UNKNOWN, not EXITED.
            failing = types.SimpleNamespace(native_process_identity_v1=mock.Mock(side_effect=OSError('denied')))
            kernel = mock.Mock()
            kernel.OpenProcess.return_value = 0
            with mock.patch('ctypes.get_last_error', return_value=5):
                self.assertEqual(entry.executor_liveness_v1(failing, identity, kernel=kernel),
                                 ('UNKNOWN', 'OPEN_PROCESS_ERROR_5'))
        finally:
            child.kill()
            child.wait(10)
        self.assertEqual(entry.executor_liveness_v1(claim, identity)[0], 'EXITED')

    def test_unchanged_generation_is_not_a_consumer_outcome(self):
        world = _World()
        before = entry.managed_snapshot_v1(world.claim(), {})
        self.assertEqual(entry.consumer_outcome_v1(world.claim(), {}, source={}, before=before)[0], 'UNKNOWN')
        world.managed = dict(world.managed, pointer='p1')
        world.join = {'archive_manifest': {'native_input': {'observation': {'thread_id': 'other'}}}}
        outcome, evidence = entry.consumer_outcome_v1(world.claim(), {}, source={'binding': SOURCE_BINDING}, before=before)
        self.assertEqual((outcome, evidence['reason']), ('UNKNOWN', 'GENERATION_MOVED_WITHOUT_THIS_EXACT_OBSERVATION'))


# ------------------------------------------------------------ stage-a-only scope

FAKE_SECRET = 'eyJhbGciOiJub25lIn0.eyJzdWIiOiJzdHViLWZpeHR1cmUifQ.c3R1Yi1zaWduYXR1cmU'  # Same as the stub's.


class StageAOnlyScopeControls(unittest.TestCase):
    """Revision 3: the declared no-model scope, in-process (no Job, no launcher)."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='nhe-scope-')
        self.directory = Path(self.temporary.name).resolve()
        (self.directory / 'operator').mkdir()
        self.journal = entry.EffectJournalV1(self.directory / 'journal.jsonl')

    def tearDown(self):
        for journal in [self.journal] + self.__dict__.get('_journals', []):
            with contextlib.suppress(Exception):
                journal._stream.close()
        self.temporary.cleanup()

    def _entry(self, scope, owners=None):
        operator = _Operator(self.directory / 'operator', wait_seconds=0.4, poll=0.02)
        return entry.NativeHealthEntryV1(owners=owners, operator=operator, journal=self.journal, binding=None,
                                         controller='fixture-controller', operation='op-1', scope=scope)

    def test_scope_has_no_default_and_full_needs_the_unadopted_authority_acknowledgement(self):
        with self.assertRaises(TypeError):  # Revision 4 (c): no default scope.
            entry.NativeHealthEntryV1(owners=None, operator=None, journal=self.journal, binding=None,
                                      controller='c', operation='o')
        for acknowledged in (False, None, 1, 'yes'):
            with self.subTest(acknowledged=acknowledged):
                with self.assertRaisesRegex(entry.EntryStop, entry.FULL_SCOPE_UNACKNOWLEDGED):
                    entry.NativeHealthEntryV1(owners=None, operator=None, journal=self.journal, binding=None,
                                              controller='c', operation='o', scope=entry.SCOPE_FULL,
                                              acknowledge_unadopted_model_turn_authority=acknowledged)
        self.assertEqual(entry.FULL_SCOPE_UNACKNOWLEDGED, 'FULL_SCOPE_REFUSED_MODEL_TURN_AUTHORITY_SCHEMA_UNADOPTED')
        runner = entry.NativeHealthEntryV1(owners=None, operator=None, journal=self.journal, binding=None,
                                           controller='c', operation='o', scope=entry.SCOPE_FULL,
                                           acknowledge_unadopted_model_turn_authority=True)
        self.assertEqual(runner.scope, entry.SCOPE_FULL)
        self.journal.intend('TURN_START', 'turn/start')  # FULL journals admit every effect, as before.
        self.assertNotIn('EFFECTS_RESTRICTED', [e['kind'] for e in self.journal.events])
        with self.assertRaisesRegex(entry.EntryStop, 'ENTRY_SCOPE_UNKNOWN'):
            self._entry('stage-a-and-a-little-more')

    def test_send_site_refuses_turn_start_outside_full_scope(self):
        loop = mock.Mock()
        self.journal.intend('TURN_START', 'turn/start')  # Even an intended effect cannot be sent.
        with self.assertRaisesRegex(entry.EntryStop, 'TURN_START_REFUSED_OUTSIDE_FULL_SCOPE:stage-a-only'):
            entry.send_turn_once_v1(loop, PARAMS, time.monotonic() + 5, self.journal, scope=entry.SCOPE_STAGE_A_ONLY)
        loop.call.assert_not_called()
        self.assertEqual(self.journal.effects['TURN_START']['state'], 'INTENDED')
        with self.assertRaises(TypeError):  # The scope must be named by every caller.
            entry.send_turn_once_v1(loop, PARAMS, time.monotonic() + 5, self.journal)

    def test_live_turn_start_is_refused_at_the_ledger_send_site(self):
        live = _Live('normal', self.directory)
        try:
            observer = entry.StartupObserverV1()
            observer.install(types.SimpleNamespace(loop=live.loop))
            deadline = time.monotonic() + 10
            live.loop.call('thread/read', {'threadId': THREAD, 'includeTurns': False}, deadline)
            with self.assertRaisesRegex(live.source.QuiescenceRefusal, 'STAGE_A_ONLY_SCOPE_REFUSES_REQUEST:turn/start'):
                live.loop.call('turn/start', PARAMS, deadline)
            self.assertEqual(observer.requests_admitted, ['thread/read'])
            self.assertEqual(observer.requests_refused, ['turn/start'])
            self.assertEqual(observer.model_turns, 0)
            with self.assertRaises(ValueError):  # The refused interval is sticky-failed.
                live.loop.call('thread/read', {'threadId': THREAD}, time.monotonic() + 2)
            time.sleep(0.3)
            self.assertEqual(live.received('turn/start'), 0, 'turn/start reached the child')
            self.assertEqual(live.count('turn-start.count'), 0)
            with self.assertRaisesRegex(entry.EntryStop, 'STAGE_A_ONLY_SECOND_PRODUCER'):
                observer.install(types.SimpleNamespace(loop=live.loop))
        finally:
            live.close()

    def test_journal_admits_only_stage_a_startup_and_cannot_widen(self):
        self._entry(entry.SCOPE_STAGE_A_ONLY)
        for effect in ('TURN_START', 'OWNED_INTERVAL_TRANSFER', 'WARM_THREAD_RESUME', 'R0033_OPEN',
                       'PREPARATION_REGISTER', 'CLAIM_CLI_REQUEST', 'READY_PUBLICATION', 'CLAIM_CONSUMPTION'):
            with self.subTest(effect=effect):
                with self.assertRaisesRegex(entry.EntryStop, 'EFFECT_OUTSIDE_SELECTED_SCOPE:' + effect):
                    self.journal.intend(effect, 'x')
        self.journal.restrict({'TURN_START', 'STAGE_A_STARTUP'})
        with self.assertRaisesRegex(entry.EntryStop, 'EFFECT_OUTSIDE_SELECTED_SCOPE:TURN_START'):
            self.journal.intend('TURN_START', 'x')
        self.journal.intend('STAGE_A_STARTUP', 'open_owned_or_stage_a_v1')
        self.assertEqual(set(self.journal.effects), {'STAGE_A_STARTUP'})

    def test_full_scope_steps_refuse_before_touching_any_owner(self):
        poisoned = mock.Mock(side_effect=AssertionError('full-scope owner touched'))
        owners = types.SimpleNamespace(seal_runtime=poisoned, load_selected_owner=poisoned, selected_runtime=poisoned,
                                       source_template=mock.Mock(validate_owned_stdio_selection_shape_v1=poisoned))
        runner = self._entry(entry.SCOPE_STAGE_A_ONLY, owners)
        producer = mock.Mock()
        self.operator_write = _Operator(self.directory / 'operator', wait_seconds=1)
        self.operator_write.write('provider-preliminary.json', {'profile_id': entry.WINDOW_PROFILE_V2})
        selected_owner = mock.Mock()
        calls = (('after_startup', lambda: runner._after_startup(claim, {}, None, producer, {'thread_id': THREAD})),
                 ('prepare_turn_publish', lambda: runner._prepare_turn_publish(claim, {}, (), producer, selected_owner, None)),
                 ('transfer', lambda: runner._settle_transfer_and_resume(producer.loop, None)))
        for step, call in calls:
            with self.subTest(step=step):
                with self.assertRaisesRegex(entry.EntryStop, 'FULL_SCOPE_STEP_REFUSED:' + step + ':stage-a-only'):
                    call()
        poisoned.assert_not_called()
        producer.seal.assert_not_called()
        self.assertEqual(selected_owner.method_calls, [])
        self.assertEqual(self.journal.effects, {})

    def test_stage_a_only_owner_set_needs_no_full_scope_object(self):
        absent = self.directory / 'no-such-target'  # No materialized owner, reader, observation or pins.
        claim_stub = types.SimpleNamespace(discover=lambda controller: {})
        with mock.patch.object(entry, 'code_pins_v1', side_effect=AssertionError('code pins read')), \
                mock.patch.object(entry, 'observation_owner_v1', side_effect=AssertionError('observation read')):
            owners = entry.owners_for_scope_v1(entry.SCOPE_STAGE_A_ONLY, claim=claim_stub, template='T',
                                               target=absent, producer_root=self.directory)
        self.assertEqual(set(vars(owners)), {'claim', 'source_template', 'load_runner', 'context'})
        with self.assertRaises(FileNotFoundError):  # Control: FULL does require them.
            entry.owners_for_scope_v1(entry.SCOPE_FULL, claim=claim_stub, template='T', target=absent,
                                      producer_root=self.directory)

    def test_redaction_and_shape_record_no_values(self):
        for text in (FAKE_SECRET, 'Bearer abc.def', 'sk-ABCDEFGHijkl1234', 'access_token=abc', 'A1b2' * 10,
                     '0f' * 32):
            with self.subTest(text=text[:12]):
                self.assertTrue(entry.credential_shaped_v1(text))
        for text in (THREAD, 'account/rateLimits/updated', 'C:\\Users\\x\\python.exe', 'stub-model', 'planType',
                     entry.STAGE_A_ONLY_FACTS_SCHEMA, 'mcpServer/startupStatus/updated'):
            with self.subTest(text=text):
                self.assertFalse(entry.credential_shaped_v1(text))
        digest = '0f' * 32
        record = entry.scrub_v1({'sha256': digest, 'thread_id': THREAD, 'note': digest, 'nested': [FAKE_SECRET],
                                 FAKE_SECRET: 1})
        self.assertEqual(record['sha256'], digest)
        self.assertEqual(record['thread_id'], THREAD)
        self.assertEqual((record['note'], record['nested']), (entry.REDACTED, [entry.REDACTED]))
        self.assertNotIn(FAKE_SECRET, json.dumps(record))
        shape = entry.shape_v1({'userAgent': 'stub/0.174.0', 'items': [1, 2], 'thread': {'id': FAKE_SECRET,
                                                                                         'deep': {'token': 1}}})
        self.assertEqual(shape, {'items': 'array[2]', 'userAgent': 'string',
                                 'thread': {'id': 'string', entry.key_name_v1('deep'): 'object'}})

    def test_open_pipe_after_close_is_not_retirement(self):
        process = types.SimpleNamespace(pid=7, poll=lambda: 0, stdin=types.SimpleNamespace(closed=True),
                                        stdout=types.SimpleNamespace(closed=False))
        dead = types.SimpleNamespace(is_alive=lambda: False)
        producer = types.SimpleNamespace(process=process, loop=types.SimpleNamespace(_reader=dead, _writer=dead))
        self.assertFalse(entry.pipes_readback_v1(producer)['retired'])  # No owner EOF evidence: fails closed.
        producer.loop.eof_evidence_v1 = lambda: dict(OWNER_EOF)
        producer.loop.finalize_v1 = lambda deadline: dict(OWNER_EOF)
        readback = entry.pipes_readback_v1(producer)
        self.assertFalse(readback['retired'])
        runner = self._entry(entry.SCOPE_STAGE_A_ONLY)
        runner._close_error, runner._pipes = None, readback
        self.assertEqual(runner._retire_observed()['disposition'], 'INCOMPLETE')
        process.stdout.closed = True
        # Every pipe reads back closed and both workers stopped, but the stdio owner has no EOF evidence.
        producer.loop.eof_evidence_v1 = lambda: dict(OWNER_EOF, eof_observed=False, by=None)
        self.assertFalse(entry.pipes_readback_v1(producer)['retired'])
        producer.loop.eof_evidence_v1 = lambda: dict(OWNER_EOF)
        runner._pipes = entry.pipes_readback_v1(producer)
        self.assertEqual(runner._retire_observed()['disposition'], 'WORKER_EXIT_OBSERVED')
        self.assertEqual(entry.pipes_readback_v1(object())['retired'], False)

    # ---- Revision 4: observed (not constant) FINAL fields, observer accounting, single redaction point.

    @staticmethod
    def _observed(revision=0, refuse_record=None):
        """A StartupObserverV1 installed on a minimal ledger double (the real ledger is exercised end to end)."""
        def after_record(message):
            if refuse_record and type(message) is dict and message.get('method') == refuse_record:
                raise ValueError('UNKNOWN_NATIVE_EVENT_REQUIRES_PROFILE_REVIEW')
        ledger = types.SimpleNamespace(before_send=lambda message: None, after_record=after_record,
                                       _revision=revision, _pending={(int, 1): 'thread/start'}, _failure=None)
        # As after a clean close: the loop holds exactly close()'s own sentinel (owned_stdio_loop.py:399-406).
        loop = types.SimpleNamespace(ledger=ledger, source_owner=types.SimpleNamespace(QuiescenceRefusal=ValueError),
                                     _failure=ValueError('owned stdio interval closed'))
        observer = entry.StartupObserverV1()
        observer.install(types.SimpleNamespace(loop=loop))
        return observer, ledger

    def _final(self, observer, *, entered=(), retirement='WORKER_EXIT_OBSERVED'):
        runner = self._entry(entry.SCOPE_STAGE_A_ONLY)
        runner._observer = observer
        runner._full_scope_steps_entered = list(entered)
        return runner._stage_a_only_final(entry.STAGE_A_ONLY_COMPLETED, {'disposition': retirement})

    def test_clean_observation_keeps_completed(self):
        observer, ledger = self._observed()
        ledger.before_send({'method': 'thread/start', 'id': 1})
        ledger.after_record({'id': 1, 'result': {'thread': {}}})
        final = self._final(observer)
        self.assertEqual((final['status'], final['model_turns'], final['rotation'], final['observation_complete']),
                         (entry.STAGE_A_ONLY_COMPLETED, 0, 'NOT_ATTEMPTED', True))
        self.assertEqual(final['requests_by_method'], {'thread/start': 1})

    def test_model_turns_is_observed_from_turn_frames_not_a_constant(self):
        observer, ledger = self._observed()
        self.assertEqual(observer.model_turns, 0)
        ledger.after_record({'method': 'turn/started', 'params': {'threadId': THREAD}})
        self.assertEqual(observer.model_turns, 1)
        self.assertEqual(observer.turn_evidence()['turn_notifications'], 1)
        final = self._final(observer)
        self.assertEqual(final['model_turns'], 1)
        self.assertEqual(final['status'], 'STAGE_A_ONLY_SCOPE_VIOLATION_MODEL_TURN_OBSERVED')

    def test_rotation_is_derived_from_full_scope_steps_entered(self):
        observer, _ledger = self._observed()
        runner = self._entry(entry.SCOPE_STAGE_A_ONLY)
        with self.assertRaisesRegex(entry.EntryStop, 'FULL_SCOPE_STEP_REFUSED:transfer'):
            runner._settle_transfer_and_resume(None, None)
        runner._observer = observer
        final = runner._stage_a_only_final(entry.STAGE_A_ONLY_COMPLETED, {'disposition': 'WORKER_EXIT_OBSERVED'})
        self.assertEqual(final['rotation'], 'ENTERED_AND_REFUSED:transfer')
        self.assertEqual(final['full_scope_steps_entered'], ['transfer'])
        self.assertEqual(final['status'], 'STAGE_A_ONLY_OUT_OF_SCOPE_ATTEMPT_REFUSED')

    def test_incomplete_observation_is_never_reported_completed(self):
        for label in ('installed_late', 'observer_error', 'frames_truncated'):
            with self.subTest(label=label):
                observer, ledger = self._observed(revision=3 if label == 'installed_late' else 0)
                if label == 'observer_error':
                    del ledger._pending  # _observe cannot classify a response: counted, ledger still decides.
                    ledger.after_record({'id': 1, 'result': {}})
                    self.assertEqual(observer.errors, 1)
                elif label == 'frames_truncated':
                    observer.frames.extend([{'kind': 'notification'}] * entry.MAX_OBSERVED_FRAMES)
                    ledger.after_record({'method': 'thread/started', 'params': {}})
                    self.assertEqual(observer.frames_truncated, 1)
                self.assertFalse(observer.summary()['complete'])
                final = self._final(observer)
                self.assertEqual(final['status'], 'STAGE_A_ONLY_COMPLETED_OBSERVATION_INCOMPLETE')
                self.assertIs(final['observation_complete'], False)

    def test_owner_refusal_is_kept_in_the_diagnosis(self):
        observer, ledger = self._observed(refuse_record='config/warning')
        with self.assertRaisesRegex(ValueError, 'UNKNOWN_NATIVE_EVENT'):
            ledger.after_record({'method': 'config/warning', 'params': {'summary': 'x'}})
        diagnosis = observer.diagnosis()
        marker = entry.method_name_v1('config/warning')  # m-G: not a method the owners know, so marked.
        self.assertRegex(marker, r'^<unknown-method:segments=2:hmac=[0-9a-f]{16}>$')
        self.assertEqual(diagnosis['first_owner_refusal']['method'], marker)
        self.assertIn('UNKNOWN_NATIVE_EVENT_REQUIRES_PROFILE_REVIEW', diagnosis['first_owner_refusal']['reason'])
        self.assertEqual(diagnosis['notification_methods'], [marker])
        self.assertEqual(diagnosis['unknown_names'], {'methods': 1, 'keys': 1})

    def test_single_redaction_point_scrubs_what_is_journaled_and_returned(self):
        record = {'frames': [{'params_keys': [FAKE_SECRET, 'summary']}], 'note': 'Bearer abc', 'thread_id': THREAD}
        returned = entry.journal_observation_v1(self.journal, 'STAGE_A_ONLY_OBSERVATION', record)
        self.journal._stream.flush()
        text = (self.directory / 'journal.jsonl').read_text()
        self.assertNotIn(FAKE_SECRET, text)
        self.assertNotIn('Bearer abc', text)
        self.assertIn(THREAD, text)
        self.assertNotIn(FAKE_SECRET, json.dumps(returned))
        self.assertEqual(returned['frames'][0]['params_keys'], [entry.REDACTED, 'summary'])
        self.assertRegex(entry.key_name_v1(FAKE_SECRET), '^<unknown-key:hmac=[0-9a-f]{16}>$')

    def test_grant_changed_after_start_refuses_before_any_fact(self):
        grant = self.directory / 'grant.json'
        grant.write_bytes(b'{"a":1}')
        pin = {'path': str(grant), 'bytes': 7, 'sha256': _sha(b'{"a":1}')}
        grant.write_bytes(b'{"a":2}')  # Same size, different bytes.
        runner = self._entry(entry.SCOPE_STAGE_A_ONLY)
        published = []
        runner.operator.publish_fact = lambda name, value: published.append(name)
        with self.assertRaisesRegex(entry.EntryStop, 'STAGE_A_GRANT_CHANGED_AFTER_START'):
            runner._record_stage_a_only(types.SimpleNamespace(OR_STAGE_A_GRANT_PIN=pin), {}, None, {})
        self.assertEqual(published, [])

    def test_operator_object_that_is_not_a_regular_file_refuses(self):
        operator = _Operator(self.directory / 'operator', wait_seconds=0.4, poll=0.02)
        (self.directory / 'operator' / 'open-arguments.json').mkdir()
        with self.assertRaisesRegex(entry.EntryStop, 'OPERATOR_OBJECT_ALIASED_OR_NOT_REGULAR:open-arguments.json'):
            operator.await_bytes('open-arguments.json')

    # ---- Revision 5.

    def test_names_are_allowlisted_or_marked(self):
        email, path, account = 'alice.secret@example.com', 'C:/Users/victim/profile/auth.json', 'acct_9f8e7d/updated'
        for value in (email, path, 'a\\b', 'user-12345678', 'x' * 65, 7, 'approval_policy', 'summary'):
            with self.subTest(key=value):
                self.assertRegex(entry.key_name_v1(value), '^<unknown-key:hmac=[0-9a-f]{16}>$')
        for value in (email, account, 'acct_9f8e7d', path, 'a//b', 'thread/' + 'x' * 130, 'config/warning'):
            with self.subTest(method=value):
                self.assertRegex(entry.method_name_v1(value), r'^<unknown-method:segments=\d+:hmac=[0-9a-f]{16}>$')
        for value in ('thread/start', 'account/rateLimits/updated', 'mcpServer/startupStatus/updated',
                      'thread/name/set', 'thread/name/updated'):
            self.assertEqual(entry.method_name_v1(value), value)
        for value in ('userAgent', 'planType', 'rateLimits', 'threadId', 'threadName', 'name'):
            self.assertEqual(entry.key_name_v1(value), value)
        self.assertEqual(entry.key_name_v1(email), entry.key_name_v1(email), 'marker is deterministic within a run')
        self.assertIsNone(entry.method_name_v1(None))

    def test_personal_data_shaped_names_reach_neither_journal_nor_startup_facts(self):
        email, path, account = 'alice.secret@example.com', 'C:/Users/victim/profile/auth.json', 'acct_9f8e7d/updated'
        observer, ledger = self._observed(refuse_record=account)
        ledger._pending[(int, 2)] = 'thread/read'
        ledger.after_record({'id': 1, 'result': {'thread': {}, email: 1, path: 2}})
        with self.assertRaises(ValueError):
            ledger.after_record({'method': account, 'params': {email: 'x', path: 'y'}})
        grant = self.directory / 'grant.json'
        raw = entry.canonical({'binary': {'path': 'C:/bin/codex.exe', 'bytes': 1, 'sha256': '0f' * 32}})
        grant.write_bytes(raw)
        runner = self._entry(entry.SCOPE_STAGE_A_ONLY)
        runner._observer = observer
        producer = types.SimpleNamespace(
            process_identity={'image': 'C:/bin/codex.exe'}, producer_identity={},
            loop=types.SimpleNamespace(_actual_initialize={'sent': {'params': {email: 1}},
                                                           'reply': {'result': {'userAgent': 'x', path: {email: 1}}}}))
        facts = {'thread_id': THREAD, 'source_path': 'rollout.jsonl', 'thread_start': {email: 1, 'model': 'm'},
                 'effective_config': {path: 1}}
        pin = {'path': str(grant), 'bytes': len(raw), 'sha256': _sha(raw)}
        runner._record_stage_a_only(types.SimpleNamespace(OR_STAGE_A_GRANT_PIN=pin), {}, producer, facts)
        entry.journal_observation_v1(self.journal, 'STAGE_A_ONLY_OBSERVATION', observer.diagnosis())
        self.journal._stream.flush()
        published = (self.directory / 'operator' / 'startup-facts.json').read_text()
        journal = (self.directory / 'journal.jsonl').read_text()
        for label, text in (('startup-facts.json', published), ('journal', journal)):
            for leaked in ('alice.secret', 'example.com', 'victim', 'auth.json', 'acct_9f8e7d'):
                with self.subTest(where=label, name=leaked):
                    self.assertNotIn(leaked, text)
            self.assertIn(entry.key_name_v1(email), text)
            self.assertIn(entry.key_name_v1(path), text)
        self.assertIn(entry.method_name_v1(account), journal)
        recorded = json.loads(published)
        self.assertIn(entry.method_name_v1(account), recorded['notification_methods'])
        # m-H: nothing below an unknown key is recorded, not even its (marked) child names.
        self.assertEqual(recorded['initialize']['response_shape'],
                         {entry.key_name_v1(path): 'object', 'userAgent': 'string'})

    # ---- Revision 6.

    # Review 4 m-G: identifier-shaped personal or opaque names that the Revision 5 regex journaled in clear.
    PERSONAL_IDENTIFIERS = ('acct_9f8e7d', 'aliceSmithExampleCom', 'victim', 'eyJhbGciOiJub25lIn0', 'deadbeef' * 8)

    def test_identifier_shaped_unknown_names_are_hmac_marked_not_clear(self):
        markers = set()
        for value in self.PERSONAL_IDENTIFIERS:
            with self.subTest(key=value):
                marked = entry.key_name_v1(value)
                self.assertRegex(marked, r'^<unknown-key:hmac=[0-9a-f]{16}>$')
                self.assertNotIn(value, marked)
                markers.add(marked)
        self.assertEqual(len(markers), len(self.PERSONAL_IDENTIFIERS), 'distinct names keep distinct markers')
        # Negative control: an allowlisted protocol name stays in clear.
        self.assertEqual([entry.key_name_v1(k) for k in ('threadId', 'rateLimits', 'userAgent')],
                         ['threadId', 'rateLimits', 'userAgent'])

    def test_snake_case_and_digit_methods_are_marked_as_methods_and_counted(self):
        """m-H: not silently classed as non-methods, not written in clear, still counted per method."""
        for value, segments in (('acct_9f8e7d/updated', 2), ('v2/thread/x1', 3), ('snake_case_method', 1)):
            with self.subTest(method=value):
                marked = entry.method_name_v1(value)
                self.assertTrue(marked.startswith('<unknown-method:segments=%d:hmac=' % segments), marked)
                self.assertNotIn(value, marked)
                self.assertNotEqual(marked, entry.key_name_v1(value), 'a method marker is not a key marker')
        observer, ledger = self._observed()
        for _ in range(2):
            ledger.after_record({'method': 'acct_9f8e7d/updated', 'params': {'victim': 1}})
        ledger.after_record({'method': 'turn/v2Started', 'params': {}})  # Unknown turn/* is still a model turn.
        diagnosis = observer.diagnosis()
        marker = entry.method_name_v1('acct_9f8e7d/updated')
        self.assertEqual(sum(1 for f in diagnosis['frames'] if f.get('method') == marker), 2)
        self.assertEqual(diagnosis['unknown_names'], {'methods': 3, 'keys': 2})
        self.assertEqual(observer.model_turns, 1)
        self.assertNotIn('acct_9f8e7d', json.dumps(diagnosis))
        self.assertNotIn('victim', json.dumps(diagnosis))

    def test_name_key_is_per_run_and_never_written(self):
        other = _load('_nhe_second_run', ENTRY)  # A second process-equivalent run: a fresh random key.
        self.assertNotEqual(other._NAME_KEY, entry._NAME_KEY)
        self.assertNotEqual(other.key_name_v1('acct_9f8e7d'), entry.key_name_v1('acct_9f8e7d'),
                            'markers from different runs must be unlinkable')
        self.assertEqual(other.key_name_v1('threadId'), entry.key_name_v1('threadId'))
        observer, ledger = self._observed()
        ledger.after_record({'method': 'acct_9f8e7d/updated', 'params': {'aliceSmithExampleCom': 1}})
        final = self._final(observer)
        entry.journal_observation_v1(self.journal, 'STAGE_A_ONLY_OBSERVATION', observer.diagnosis())
        self.journal.close(**final)
        text = (self.directory / 'journal.jsonl').read_text()
        for leaked in (entry._NAME_KEY.hex(), entry._NAME_KEY.hex().upper(), 'acct_9f8e7d', 'aliceSmithExampleCom'):
            self.assertNotIn(leaked, text)
        self.assertIn(entry.key_name_v1('aliceSmithExampleCom'), text)
        source = ENTRY.read_text(encoding='utf-8')
        self.assertEqual(source.count('_NAME_KEY'), 2, 'the key is created once and used only by _name_mac')

    def test_shape_does_not_descend_below_an_unknown_key(self):
        shape = entry.shape_v1({'thread': {'id': 'x'}, 'acct_9f8e7d': {'victim': {'aliceSmithExampleCom': 1}},
                                'deadbeef' * 8: [1], 'victim': 'v'})
        self.assertEqual(shape, {'thread': {'id': 'string'}, entry.key_name_v1('acct_9f8e7d'): 'object',
                                 entry.key_name_v1('deadbeef' * 8): 'array[1]', entry.key_name_v1('victim'): 'string'})
        self.assertNotIn(entry.key_name_v1('aliceSmithExampleCom'), json.dumps(shape))

    class _FailingWrites(entry.EffectJournalV1):
        """A journal whose chosen record kinds (or EFFECT states) fail to write, like a full device."""
        fail_kinds, fail_states = (), ()

        def _write(self, record):
            if record.get('kind') in self.fail_kinds or (record.get('kind') == 'EFFECT'
                                                         and record.get('state') in self.fail_states):
                raise OSError('journal device full')
            return super()._write(record)

    def _closing(self, journal):
        self.__dict__.setdefault('_journals', []).append(journal)  # Closed in tearDown, before the rmtree.
        return journal

    def _inner_runner(self, journal, manager, *, receipt_exists_after):
        """The real _run_stage_a_inner with its owner calls replaced by fixtures (no launcher, no child)."""
        work = Path(tempfile.mkdtemp(prefix='inner-', dir=self.directory))
        (work / 'operator').mkdir()
        receipt = work / 'receipt'
        claim = types.SimpleNamespace(native_process_identity_v1=lambda pid: {'pid': pid})
        owners = types.SimpleNamespace(claim=claim, source_template=types.SimpleNamespace(__file__='owner.py'),
                                       context=lambda controller: {})

        def open_owned(*args, **kwargs):
            if receipt_exists_after:
                receipt.write_bytes(b'attempt\n')
            return manager
        runner = entry.NativeHealthEntryV1(owners=owners, operator=_Operator(work / 'operator', wait_seconds=0.4),
                                           journal=journal, binding=None, controller='c', operation='o',
                                           scope=entry.SCOPE_STAGE_A_ONLY)
        launcher = types.SimpleNamespace(OR_STAGE_A_GRANT_PIN={'path': str(self.directory / 'absent')},
                                         open_owned_or_stage_a_v1=open_owned)
        runner._await_stage_a_selection = lambda: launcher
        runner._stage_a_receipt = lambda value: receipt
        return runner

    def test_enter_failure_survives_a_failing_effect_write_and_downgrades_to_unknown(self):
        """m-I: the settle/attempted writes in the __enter__ except path never replace the launcher's error."""
        for exists_after, fail_states in ((False, ('REFUSED_BEFORE_EFFECT',)), (True, ('ATTEMPTED', 'UNKNOWN'))):
            with self.subTest(receipt_exists_after=exists_after):
                journal = self._closing(self._FailingWrites(self.directory / ('enter-%s.jsonl' % exists_after)))
                journal.fail_states = fail_states
                original = RuntimeError('launcher refused at enter')
                manager = mock.Mock()
                manager.__enter__ = mock.Mock(side_effect=original)
                runner = self._inner_runner(journal, manager, receipt_exists_after=exists_after)
                with self.assertRaises(RuntimeError) as raised:
                    runner._run_stage_a_inner()
                self.assertIs(raised.exception, original)
                self.assertEqual(journal.effects['STAGE_A_STARTUP']['state'], 'UNKNOWN')
                self.assertGreater(journal.write_failures, 0)
                summary = journal.close('STOPPED_OWNER_REFUSAL')
                self.assertEqual((summary['effects'], summary['unknown']),
                                 ({'STAGE_A_STARTUP': 'UNKNOWN'}, ['STAGE_A_STARTUP']))
        # Negative control: with a working journal the same path settles as before.
        journal = self._closing(entry.EffectJournalV1(self.directory / 'enter-control.jsonl'))
        manager = mock.Mock()
        manager.__enter__ = mock.Mock(side_effect=RuntimeError('launcher refused at enter'))
        with self.assertRaises(RuntimeError):
            self._inner_runner(journal, manager, receipt_exists_after=False)._run_stage_a_inner()
        self.assertEqual((journal.effects['STAGE_A_STARTUP']['state'], journal.write_failures),
                         ('REFUSED_BEFORE_EFFECT', 0))

    def test_close_failure_record_cannot_replace_the_original_failure(self):
        """m-I: STAGE_A_CLOSE_FAILED is best-effort, so neither the step failure nor the close failure is lost."""
        producer = types.SimpleNamespace(process=types.SimpleNamespace(poll=lambda: None), process_identity={},
                                         loop=types.SimpleNamespace(_failure=None))
        facts = {'thread_id': THREAD, 'source_path': 'rollout.jsonl'}
        for step_fails in (True, False):
            with self.subTest(step_fails=step_fails):
                journal = self._closing(self._FailingWrites(self.directory / ('close-%s.jsonl' % step_fails)))
                journal.fail_kinds = ('STAGE_A_CLOSE_FAILED',)
                close_error = OSError('launcher close failed')
                manager = mock.Mock()
                manager.__enter__ = mock.Mock(return_value=(producer, facts))
                manager.__exit__ = mock.Mock(side_effect=close_error)
                runner = self._inner_runner(journal, manager, receipt_exists_after=True)
                step_error = RuntimeError('recording failed')

                def record(*args):
                    if step_fails:
                        raise step_error
                runner._record_stage_a_only = record
                with self.assertRaises(BaseException) as raised:
                    runner._run_stage_a_inner()
                self.assertIs(raised.exception, step_error if step_fails else close_error)
                self.assertIs(runner._close_error, close_error)
                self.assertEqual(journal.write_failures, 1)
                self.assertNotIn('STAGE_A_CLOSE_FAILED', [e['kind'] for e in journal.events])
        # Negative control: a working journal records the close failure.
        journal = self._closing(entry.EffectJournalV1(self.directory / 'close-control.jsonl'))
        manager = mock.Mock()
        manager.__enter__ = mock.Mock(return_value=(producer, facts))
        manager.__exit__ = mock.Mock(side_effect=OSError('launcher close failed'))
        runner = self._inner_runner(journal, manager, receipt_exists_after=True)
        runner._record_stage_a_only = lambda *args: None
        with self.assertRaises(OSError):
            runner._run_stage_a_inner()
        self.assertIn('STAGE_A_CLOSE_FAILED', [e['kind'] for e in journal.events])

    # ---- Revision 7 (review 5).

    MODEL_ACTIVITY_VARIANTS = (
        {'method': 'turn_started', 'params': {}}, {'method': 'codex/event/task_started', 'params': {}},
        {'method': 'item/agentMessage/delta', 'params': {}}, {'method': 'Turn/started', 'params': {}},
        {'id': 99, 'method': 'turn/started', 'params': {}}, {'method': 'turn/v2Started', 'params': {}})

    def _clean_final(self, observer):
        runner = self._entry(entry.SCOPE_STAGE_A_ONLY)
        runner._observer = observer
        runner._pre_close = {'connection_ended_before_close': False}
        return runner._stage_a_only_final(entry.STAGE_A_ONLY_COMPLETED, {'disposition': 'WORKER_EXIT_OBSERVED'})

    def test_model_activity_variants_count_as_model_turns_even_when_admitted(self):
        """n-A: counted from the raw method of any frame, independent of whether the ledger refuses it."""
        for frame in self.MODEL_ACTIVITY_VARIANTS:
            with self.subTest(frame=frame):
                observer, ledger = self._observed()  # This ledger double refuses nothing.
                ledger.after_record(frame)
                self.assertGreaterEqual(observer.model_turns, 1, observer.turn_evidence())
                final = self._clean_final(observer)
                self.assertEqual((final['status'], final['model_turns'] >= 1),
                                 ('STAGE_A_ONLY_SCOPE_VIOLATION_MODEL_TURN_OBSERVED', True))
        observer, ledger = self._observed()
        ledger.after_record({'id': 99, 'method': 'turn/started', 'params': {}})
        self.assertEqual(observer.turn_evidence()['turn_notifications'], 1, 'a turn/* frame with an id counts')
        # Negative control: every startup method the strict ledger admits is not model activity.
        for method in ('initialize', 'thread/start', 'thread/started', 'thread/read', 'thread/name/set',
                       'thread/name/updated', 'thread/status/changed', 'thread/goal/cleared', 'account/updated',
                       'account/rateLimits/updated', 'remoteControl/status/changed', 'mcpServer/startupStatus/updated'):
            with self.subTest(startup=method):
                self.assertFalse(entry.model_activity_method_v1(method))
        observer, ledger = self._observed()
        for method in ('thread/started', 'account/updated', 'mcpServer/startupStatus/updated'):
            ledger.after_record({'method': method, 'params': {}})
        self.assertEqual((observer.model_turns, self._clean_final(observer)['status']),
                         (0, entry.STAGE_A_ONLY_COMPLETED))

    def test_late_strict_ledger_refusal_is_never_a_clean_completion(self):
        """n-A with the REAL strict ledger: a frame after startup (and after a clean pre-close) is refused by
        the owner, and FINAL is never STAGE_A_ONLY_COMPLETED."""
        for frame in self.MODEL_ACTIVITY_VARIANTS[:5] + ({'method': 'config/warning', 'params': {'summary': 'x'}},):
            with self.subTest(frame=frame):
                directory = Path(tempfile.mkdtemp(prefix='late-', dir=self.directory))
                live = _Live('normal', directory)
                try:
                    observer = entry.StartupObserverV1()
                    observer.install(types.SimpleNamespace(loop=live.loop))
                    observer.installed_at_revision = 0  # As if installed before startup (a clean observation).
                    with self.assertRaises(Exception):
                        live.loop.ledger.after_record(dict(frame))
                    self.assertIsNotNone(observer.first_owner_refusal)
                    final = self._clean_final(observer)
                    self.assertNotEqual(final['status'], entry.STAGE_A_ONLY_COMPLETED)
                    self.assertIsNotNone(final['first_owner_refusal'])
                    if frame['method'] == 'config/warning':  # Not model activity: the refusal alone downgrades.
                        self.assertEqual((final['status'], final['model_turns']),
                                         ('STAGE_A_ONLY_OWNER_REFUSAL_OBSERVED', 0))
                    else:
                        self.assertGreaterEqual(final['model_turns'], 1)
                finally:
                    live.close()
        # Negative control: the same clean observer without a refusal stays COMPLETED.
        observer, _ledger = self._observed()
        self.assertEqual(self._clean_final(observer)['status'], entry.STAGE_A_ONLY_COMPLETED)

    # ---- Revision 8 (review 6 r6-A): frames the LOOP refuses after the pre-close snapshot.

    LOOP_REFUSED = (
        ('duplicate-key', b'{"method":"turn/started","method":"turn/started","params":{}}\n', 'duplicate'),
        ('nan', b'{"method":"turn/started","params":{"x":NaN}}\n', 'nonfinite'),
        ('invalid-utf8', b'{"method":"turn/started","params":{"x":"\xff"}}\n', 'UnicodeDecodeError'),
        ('non-json', b'turn/started model output\n', 'JSONDecodeError'),
        ('host-exit', b'EXIT', 'EOFError'))

    def test_missing_close_sentinel_is_not_a_clean_completion(self):
        """r6-A: a loop that never recorded close()'s sentinel (close not reached, or no loop) is not clean."""
        observer, _ledger = self._observed()
        self.assertEqual(self._clean_final(observer)['status'], entry.STAGE_A_ONLY_COMPLETED)  # Control.
        observer.producer.loop._failure = None
        final = self._clean_final(observer)
        self.assertEqual((final['status'], final['loop_failure']), ('STAGE_A_ONLY_LOOP_FAILURE_OBSERVED', None))
        self.assertIsNone(entry.loop_failure_v1(entry.StartupObserverV1()))

    @unittest.skipUnless(WINDOWS, 'the driver refuses before any journal on other platforms')
    def test_loop_refused_frame_after_pre_close_is_never_a_clean_completion(self):
        """r6-A with the REAL loop: the reader refuses the frame before the ledger or observer sees it; FINAL
        compares the loop's recorded failure with close()'s own sentinel and downgrades."""
        for label, raw, expected in self.LOOP_REFUSED + (('control-clean', b'', None),):
            with self.subTest(frame=label):
                directory = Path(tempfile.mkdtemp(prefix='loop-', dir=self.directory))
                (directory / 'raw.bin').write_bytes(raw)
                live = _Live('raw_after_read', directory)
                try:
                    observer = entry.StartupObserverV1()
                    observer.install(types.SimpleNamespace(loop=live.loop))
                    observer.installed_at_revision = 0  # As if installed before startup (a clean observation).
                    live.loop.call('thread/read', {'threadId': THREAD, 'includeTurns': False},
                                   time.monotonic() + 10)
                    runner = self._entry(entry.SCOPE_STAGE_A_ONLY)
                    runner._observer = observer
                    runner._pre_close = runner._pre_close_state(types.SimpleNamespace(
                        process=types.SimpleNamespace(poll=lambda: None), loop=live.loop))  # Snapshot: clean.
                    self.assertFalse(runner._pre_close['connection_ended_before_close'])
                    end = time.monotonic() + 5
                    while expected and live.loop._failure is None and time.monotonic() < end:
                        time.sleep(0.02)
                    if expected is None:
                        time.sleep(0.3)  # Control: nothing arrives.
                    with contextlib.suppress(Exception):
                        live.loop.close(time.monotonic() + 5)
                    final = runner._stage_a_only_final(entry.STAGE_A_ONLY_COMPLETED, {'disposition': 'WORKER_EXIT_OBSERVED'})
                    self.assertIsNone(final['first_owner_refusal'])
                    if expected is None:
                        self.assertEqual(final['loop_failure'], entry.CLOSE_SENTINEL)
                        self.assertEqual(final['status'], entry.STAGE_A_ONLY_COMPLETED)
                    else:
                        self.assertNotEqual(final['loop_failure'], entry.CLOSE_SENTINEL)
                        self.assertIn(expected, json.dumps(final['loop_failure']), final['loop_failure'])
                        self.assertEqual((final['status'], final['model_turns']),
                                         ('STAGE_A_ONLY_LOOP_FAILURE_OBSERVED', 0))
                finally:
                    with contextlib.suppress(Exception):
                        live.close()

    def test_failing_attempted_write_after_enter_still_closes_through_the_launcher(self):
        """n-B: the ATTEMPTED write sits inside the try, so the launcher's __exit__ always runs."""
        journal = self._closing(self._FailingWrites(self.directory / 'attempted.jsonl'))
        journal.fail_states = ('ATTEMPTED',)
        producer = types.SimpleNamespace(process=types.SimpleNamespace(poll=lambda: None), process_identity={},
                                         loop=types.SimpleNamespace(_failure=None))
        manager = mock.Mock()
        manager.__enter__ = mock.Mock(return_value=(producer, {'thread_id': THREAD, 'source_path': 'r.jsonl'}))
        manager.__exit__ = mock.Mock(return_value=False)
        runner = self._inner_runner(journal, manager, receipt_exists_after=True)
        runner._record_stage_a_only = mock.Mock()
        with self.assertRaisesRegex(OSError, 'journal device full'):
            runner._run_stage_a_inner()
        manager.__exit__.assert_called_once()
        self.assertIs(manager.__exit__.call_args[0][0], OSError)
        self.assertIsNotNone(runner._pre_close)
        runner._record_stage_a_only.assert_not_called()
        self.assertEqual(journal.close('STOPPED_OWNER_REFUSAL')['effects'], {'STAGE_A_STARTUP': 'UNKNOWN'})
        # Negative control: with a working journal the same path settles CONFIRMED and closes once.
        journal = self._closing(entry.EffectJournalV1(self.directory / 'attempted-control.jsonl'))
        manager.__exit__.reset_mock()
        runner = self._inner_runner(journal, manager, receipt_exists_after=True)
        runner._record_stage_a_only = mock.Mock()
        runner._run_stage_a_inner()
        manager.__exit__.assert_called_once_with(None, None, None)
        self.assertEqual(journal.effects['STAGE_A_STARTUP']['state'], 'CONFIRMED')

    def test_failed_retirement_and_observation_writes_are_counted(self):
        """n-C: RETIREMENT and the observation write (even when its fallback is written) count as failures."""
        journal = self._closing(self._FailingWrites(self.directory / 'retire.jsonl'))
        journal.fail_kinds = ('RETIREMENT',)
        runner = entry.NativeHealthEntryV1(owners=None, operator=None, journal=journal, binding=None,
                                           controller='c', operation='o', scope=entry.SCOPE_STAGE_A_ONLY)
        runner._close_error = None
        self.assertEqual((runner._retire()['disposition']), 'INCOMPLETE')
        self.assertEqual(journal.write_failures, 1)
        journal = self._closing(self._FailingWrites(self.directory / 'observation.jsonl'))
        journal.fail_kinds = ('STAGE_A_ONLY_OBSERVATION',)
        runner = entry.NativeHealthEntryV1(owners=None, operator=None, journal=journal, binding=None,
                                           controller='c', operation='o', scope=entry.SCOPE_STAGE_A_ONLY)
        observer, _ledger = self._observed()
        observer.producer = types.SimpleNamespace(process=None, loop=types.SimpleNamespace(
            _failure=ValueError('owned stdio interval closed')))  # As after a clean close.
        runner._observer = observer
        runner._run_stage_a_inner = lambda: None
        runner._run_stage_a()
        self.assertIn('STAGE_A_ONLY_OBSERVATION_FAILED', [e['kind'] for e in journal.events])  # Fallback written.
        self.assertEqual(journal.write_failures, 1)
        runner._pre_close = {'connection_ended_before_close': False}
        self.assertEqual(runner._stage_a_only_final(entry.STAGE_A_ONLY_COMPLETED, {'disposition': 'WORKER_EXIT_OBSERVED'})['status'],
                         'STAGE_A_ONLY_COMPLETED_JOURNAL_INCOMPLETE')
        # Negative control: working journal, nothing counted.
        journal = self._closing(entry.EffectJournalV1(self.directory / 'retire-control.jsonl'))
        runner = entry.NativeHealthEntryV1(owners=None, operator=None, journal=journal, binding=None,
                                           controller='c', operation='o', scope=entry.SCOPE_STAGE_A_ONLY)
        runner._close_error = None
        runner._retire()
        self.assertEqual(journal.write_failures, 0)

    def test_every_allowlisted_name_is_referenced_by_an_owner_file(self):
        """n-E: the allowlist holds only names an existing owner file quotes; the review's additions are in it."""
        owners = [PROSPECTIVE / name for name in ('compaction-source-owner-codex-app.py', 'owned_stdio_loop.py',
                                                  'owned_stdio_or_start.py')]
        owners += sorted((REPO / 'source-peers/native-runtime/c02-retained').glob('*.py'))
        text = '\n'.join(path.read_text(encoding='utf-8') for path in owners)
        for name in sorted(entry.KNOWN_METHODS | entry.KNOWN_KEYS):
            with self.subTest(name=name):
                self.assertTrue("'%s'" % name in text or '"%s"' % name in text or
                                ' %s ' % name in text, name)  # c02 uses space-separated field lists.
        for name in ('thread/compact/start', 'activeFlags', 'itemsView', 'startedAt', 'completedAt', 'durationMs',
                     'role', 'content', 'phase', 'internal_chat_message_metadata_passthrough', 'contentIndex',
                     'summaryIndex', 'usageMetadata', 'receiverThreadIds', 'collaborationMode', 'initialTurnsPage',
                     'turnsBackwardsCursor', 'itemsBackwardsCursor', 'type'):
            with self.subTest(added=name):
                self.assertEqual(entry.key_name_v1(name) if '/' not in name else entry.method_name_v1(name), name)

    def test_any_failed_best_effort_write_downgrades_completed(self):
        observer, _ledger = self._observed()
        self.assertEqual(self._final(observer)['status'], entry.STAGE_A_ONLY_COMPLETED)  # Control.
        self.journal.write_failures = 1
        final = self._final(observer)
        self.assertEqual((final['status'], final['journal_write_failures']),
                         ('STAGE_A_ONLY_COMPLETED_JOURNAL_INCOMPLETE', 1))

    def test_owner_refusal_at_the_send_stage_is_kept(self):
        def before_send(message):
            raise ValueError('OWNER_SEND_REFUSAL')
        observer2 = entry.StartupObserverV1()
        ledger2 = types.SimpleNamespace(before_send=before_send, after_record=lambda message: None, _revision=0,
                                        _pending={}, _failure=None)
        observer2.install(types.SimpleNamespace(loop=types.SimpleNamespace(
            ledger=ledger2, source_owner=types.SimpleNamespace(QuiescenceRefusal=ValueError), _failure=None)))
        with self.assertRaisesRegex(ValueError, 'OWNER_SEND_REFUSAL'):
            ledger2.before_send({'method': 'thread/start', 'id': 1})
        refusal = observer2.diagnosis()['first_owner_refusal']
        self.assertEqual((refusal['stage'], refusal['method'], refusal['reason']),
                         ('send', 'thread/start', 'OWNER_SEND_REFUSAL'))
        self.assertEqual(observer2.requests_admitted, [])

    def test_turn_start_response_counts_as_a_model_turn(self):
        observer, ledger = self._observed()
        ledger._pending[(int, 9)] = 'turn/start'
        ledger.after_record({'id': 9, 'result': {'turn': {}}})
        self.assertEqual(observer.turn_evidence(), {'turn_start_admitted': 0, 'turn_start_responses': 1,
                                                    'turn_notifications': 0, 'model_activity_frames': 0})
        self.assertEqual(self._final(observer)['status'], 'STAGE_A_ONLY_SCOPE_VIOLATION_MODEL_TURN_OBSERVED')

    def test_producer_cancellation_alone_ends_the_connection_before_close(self):
        runner = self._entry(entry.SCOPE_STAGE_A_ONLY)
        cancelled = threading.Event()
        producer = types.SimpleNamespace(process=types.SimpleNamespace(poll=lambda: None), _cancelled=cancelled,
                                         loop=types.SimpleNamespace(_failure=None))
        state = runner._pre_close_state(producer)
        self.assertEqual((state['connection_ended_before_close'], state['cause']), (False, None))
        cancelled.set()
        state = runner._pre_close_state(producer)
        self.assertEqual((state['host_exit_code'], state['producer_cancelled']), (None, True))
        self.assertEqual((state['connection_ended_before_close'], state['cause']), (True, 'HOST_EXIT_OR_CANCELLATION'))

    def test_a_failing_journal_write_cannot_skip_final(self):
        """Every pre-FINAL journal write in run() and the stage-a-only finally is best-effort; FINAL is written."""
        class FailingJournal(entry.EffectJournalV1):
            failing = ()

            def event(self, kind, **fields):
                if kind in self.failing:
                    raise OSError('journal device full: ' + kind)
                return super().event(kind, **fields)
        cases = ((entry.EntryStop('X'), 'REFUSED'), (RuntimeError('owner'), 'STOPPED_OWNER_REFUSAL'),
                 (KeyboardInterrupt(), 'STOPPED_UNKNOWN'))
        for index, (raised, status) in enumerate(cases):
            with self.subTest(raised=type(raised).__name__):
                path = self.directory / ('failing-%d.jsonl' % index)
                journal = FailingJournal(path)
                journal.failing = ('ENTRY_STOP', 'RETIREMENT', 'STAGE_A_ONLY_OBSERVATION',
                                   'STAGE_A_ONLY_OBSERVATION_FAILED')
                runner = entry.NativeHealthEntryV1(owners=None, operator=None, journal=journal, binding=None,
                                                   controller='c', operation='o', scope=entry.SCOPE_STAGE_A_ONLY)
                observer, _ledger = self._observed()
                runner._observer = observer

                def inner():
                    raise raised
                runner._run_stage_a_inner = inner
                if isinstance(raised, KeyboardInterrupt):
                    with self.assertRaises(KeyboardInterrupt):
                        runner.run()
                else:
                    runner.run()
                journal._stream.close()
                kinds = [json.loads(line)['kind'] for line in path.read_text().splitlines()]
                self.assertEqual(kinds.count('FINAL'), 1, kinds)
                self.assertNotIn('ENTRY_STOP', kinds)
                self.assertEqual(json.loads(path.read_text().splitlines()[-1])['status'], status)

    def test_observation_write_failure_is_recorded_not_silent(self):
        runner = self._entry(entry.SCOPE_STAGE_A_ONLY)
        observer, _ledger = self._observed()
        runner._observer = observer
        observer.diagnosis = mock.Mock(side_effect=RuntimeError('diagnosis unavailable'))
        runner._run_stage_a_inner = lambda: None
        runner._run_stage_a()
        failed = [e for e in self.journal.events if e['kind'] == 'STAGE_A_ONLY_OBSERVATION_FAILED']
        self.assertEqual(len(failed), 1)
        self.assertIn('diagnosis unavailable', failed[0]['error'])


class DriverExitPathControls(unittest.TestCase):
    """Revision 4 (a, c): every exit of the real main() is explicit; FINAL whenever a journal exists."""

    def _main(self, *arguments, operator=True):
        temporary = tempfile.TemporaryDirectory(prefix='nhe-main-', ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        directory = Path(temporary.name).resolve()
        (directory / 'operator').mkdir()
        journal = directory / 'journal.jsonl'
        base = ['--target', str(directory / 'no-such-target'), '--producer-root', str(directory / 'no-producer'),
                '--controller', 'fixture-controller', '--operation', 'op-1',
                '--operator-objects', str(directory / ('operator' if operator else 'absent')),
                '--journal', str(journal)]
        result = subprocess.run([sys.executable, '-B', str(ENTRY), *base, *arguments], cwd=directory,
                                capture_output=True, text=True, timeout=60)
        printed = json.loads(result.stdout.strip().splitlines()[-1]) if result.stdout.strip() else None
        records = [json.loads(line) for line in journal.read_text().splitlines()] if journal.exists() else None
        return result.returncode, printed, records

    def test_missing_scope_and_unacknowledged_full_write_no_journal_and_say_so(self):
        for arguments, reason in (((), 'ARGUMENTS_INVALID'), (('--scope', 'stage-a-and-more'), 'ARGUMENTS_INVALID'),
                                  (('--scope', 'full'), entry.FULL_SCOPE_UNACKNOWLEDGED if WINDOWS else 'REQUIRES_WINDOWS')):
            with self.subTest(arguments=arguments):
                code, printed, records = self._main(*arguments)
                self.assertEqual(code, 2)
                self.assertIsNone(records, 'a journal was written')
                self.assertEqual((printed['status'], printed['reason']), ('REFUSED_BEFORE_JOURNAL', reason))
                self.assertEqual((printed['launched'], printed['receipt_spent'], printed['journal_written']),
                                 (False, False, False))

    def _owned_main(self, *arguments, operator=True):
        """The real main(), launched as the outside owner's direct child (its admission is the real one)."""
        temporary = tempfile.TemporaryDirectory(prefix='nhe-main-', ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        directory = Path(temporary.name).resolve()
        (directory / 'operator').mkdir()
        journal = directory / 'journal.jsonl'
        base = ['--target', str(directory / 'no-such-target'), '--producer-root', str(directory / 'no-producer'),
                '--controller', 'fixture-controller', '--operation', E2E_OP,
                '--operator-objects', str(directory / ('operator' if operator else 'absent')),
                '--journal', str(journal)]
        owned = _under_owner(directory, [sys.executable, '-B', str(ENTRY), *base, *arguments], cutoff_ms=60000)
        self.assertEqual(owned.code, 0, owned.stderr)
        record = json.loads(owned.record)
        printed = json.loads(owned.out.strip().splitlines()[-1]) if owned.out.strip() else None
        records = [json.loads(line) for line in journal.read_text().splitlines()] if journal.exists() else None
        return record['driver']['exit_code'], printed, records, _join_journal(journal, owned.record)

    @unittest.skipUnless(WINDOWS, 'the driver refuses before any journal on other platforms')
    def test_setup_failures_before_run_write_one_final(self):
        for arguments, operator, reason in (
                (('--scope', 'stage-a-only'), False, 'OPERATOR_DIRECTORY_ABSENT_OR_ALIASED'),
                (('--scope', 'stage-a-only', '--operator-wait-seconds', '601'), True,
                 'OPERATOR_WAIT_OUTSIDE_STAGE_A_BOUND'),
                (('--scope', 'stage-a-only'), True, 'FileNotFoundError'),
                (('--scope', 'full', '--acknowledge-unadopted-model-turn-authority'), True, 'FileNotFoundError')):
            with self.subTest(arguments=arguments, operator=operator):
                code, printed, records, join = self._owned_main(*arguments, operator=operator)
                self.assertEqual(code, 2)
                self.assertEqual([r['kind'] for r in records].count('FINAL'), 1)
                final = records[-1]
                self.assertEqual((final['kind'], final['status'], final['reason']), ('FINAL', 'REFUSED_BEFORE_RUN', reason))
                self.assertEqual((final['launched'], final['receipt_spent'], final['effects']), (False, False, {}))
                self.assertEqual((final['run_id'], final['operation_id']), (E2E_RUN, E2E_OP))
                self.assertEqual(final['retirement'], {'scope': 'DRIVER_OBSERVED', 'disposition': 'INCOMPLETE',
                                                       'reasons': ['NOTHING_LAUNCHED']})
                self.assertEqual((printed['status'], printed['launched']), ('REFUSED_BEFORE_RUN', False))
                opened = records[0]
                self.assertEqual(opened['kind'], 'JOURNAL_OPENED')
                self.assertEqual(opened['code']['driver']['sha256'], _sha(ENTRY.read_bytes()))
                self.assertEqual(opened['code']['provisioning_tool']['sha256'], _sha(PROVISION.read_bytes()))
                self.assertNotIn('windows_job_module', opened['code'])
                binding_code = opened['code']['owner_binding_module']
                self.assertEqual((binding_code['sha256'], binding_code['executed']), (_sha(BINDING.read_bytes()), True))
                self.assertEqual([r['kind'] for r in records][1], 'OWNER_OPERATION_ADMITTED')
                # A setup failure after admission is a definite non-completion: retired, never proceed.
                self.assertEqual(join['classification'], 'RESULT_NOT_COMPLETED_RETIRED', join)
                self.assertIs(join['proceed_without_reconciliation'], False)


STAGE_A_HARNESS = r'''
import hashlib, importlib.util, json, os, shutil, subprocess, sys, time, types
from pathlib import Path
(entry_path, stub, prospective, helper_path, claim_path, provision_path, binding_path, scenario, directory,
 helpers) = sys.argv[1:11]
directory, prospective = Path(directory), Path(prospective)
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module
entry = load('nhe_sa_entry', entry_path)
exec(helpers)                                        # PROCESS_HELPERS
# This harness is the outside owner's DIRECT child: the real admission, no injection.
binding = load('nhe_sa_binding', binding_path).admit_owner_operation_v1()
claim = load('nhe_sa_claim', claim_path)
launches, prechecks = [], []
created_pins, pin_failures = [], []                  # Every PinnedFile the live producer created; one injection.
def instrument_claim(module):
    # The producer's own claim module (loaded from its pin by the helper), so only the producer's pins are seen.
    cls = module.PinnedFile
    if not getattr(cls, '_fx_instrumented', False):
        real_init, real_close = cls.__init__, cls.close
        def recorded_init(self, *args, **kwargs):
            real_init(self, *args, **kwargs)
            created_pins.append(self)
        def close(self):
            if scenario in ('pin_close_fail', 'observer_pin_close_fail') and not pin_failures:  # One, first close.
                pin_failures.append(OSError('fixture: pin close failed'))
                raise pin_failures[-1]
            return real_close(self)
        cls.__init__, cls.close, cls._fx_instrumented = recorded_init, close, True
    return module
def pin_released(holder):
    return holder.native is None and holder.fd is None and getattr(holder.directory, 'closed', False) is True
provision = load('nhe_sa_provision', provision_path)
MODE = {'happy': 'startup', 'turn': 'startup', 'interrupt': 'startup', 'expiry': 'slow_start',
        'expired': 'startup', 'refusal': 'startup', 'linger': 'linger', 'hold_pipe': 'hold_pipe',
        'expiry_hold': 'slow_start_hold', 'construct_hold': 'hold_pipe',
        'unknown': 'unknown_notification', 'watchdog_after': 'startup', 'exit_now': 'exit_now',
        'leak_names': 'leak_names', 'leak_method': 'leak_method', 'named': 'startup',
        'writer_start_fail': 'hold_pipe', 'observer_interrupt': 'hold_pipe', 'close_interrupt': 'startup',
        'observer_pin_close_fail': 'hold_pipe',
        'watchdog_hold': 'hold_pipe', 'reader_start_interrupt': 'hold_pipe', 'clamp': 'startup',
        'writer_start_interrupt': 'hold_pipe', 'pin_close_fail': 'hold_pipe',
        'health': 'health_0174', 'health_tool': 'health_0174_tool',
        'health_lazy': 'health_0174', 'health_never': 'health_0174', 'happy_lazy': 'startup',
        'precheck_refused': 'startup', 'config_refused': 'config_mcp', 'health_config_refused': 'config_features'}[scenario]
HEALTH = scenario.startswith('health')               # --scope health-only: the same startup plus ONE health turn.
fired = []                                            # The exact fixture interrupt object, for identity checks.
THREAD = '0193a8d0-0000-7000-8000-00000000c0de'
OWNER, LOOP, HELPER, RUNNER = ('compaction-source-owner-codex-app.py', 'owned_stdio_loop.py',
                               'bounded_source_owner.py', 'owned_stdio_or_start.py')
producer = directory / 'producer'
producer.mkdir()
for name in (OWNER, LOOP, RUNNER):
    shutil.copyfile(prospective / name, producer / name)
shutil.copyfile(helper_path, producer / HELPER)       # The producer-role closure, as `producer` provisions it.
if scenario == 'construct_hold':
    # Fault injection in the (pinned, copied) source owner: the ledger refuses the helper's validator assignment,
    # which happens inside OwnedStdioLiveProducerV1.__init__ AFTER the loop's reader and writer have started.
    with open(producer / OWNER, 'a', encoding='utf-8') as handle:
        handle.write(chr(10).join(['', '','_FIXTURE_QUIESCENCE = OwnedStdioQuiescenceV1',
                                 'class OwnedStdioQuiescenceV1(_FIXTURE_QUIESCENCE):',
                                 '    def __setattr__(self, name, value):',
                                 "        if name == '_lifecycle_validator' and value is not None:",
                                 '            import os as _os, time as _time',  # The holder is in place first.
                                 '            _end = _time.monotonic() + 20',
                                 '            while not _os.path.exists(%r) and _time.monotonic() < _end:'
                                 % str(directory / 'side' / 'grandchild.pid'),
                                 '                _time.sleep(0.02)',
                                 "            raise OSError('fixture: producer construction failed after the workers started')",
                                 '        super().__setattr__(name, value)', '']))
if scenario == 'writer_start_fail':
    # Fault injection in the (pinned, copied) loop: the SECOND worker's Thread.start() fails after the reader has
    # started and once the inherited-stdout holder is live. Version-agnostic: only the module's threading changes.
    with open(producer / LOOP, 'a', encoding='utf-8') as handle:
        handle.write(chr(10).join(['', '', 'import threading as _fx_real_threading',
                                 'class _FixtureThreading:',
                                 '    def __getattr__(self, name):',
                                 '        return getattr(_fx_real_threading, name)',
                                 '    class Thread(_fx_real_threading.Thread):',
                                 '        def start(self):',
                                 "            if getattr(getattr(self, '_target', None), '__name__', '') == '_send':",
                                 '                import os as _os, time as _time',
                                 '                _end = _time.monotonic() + 20',
                                 '                while not _os.path.exists(%r) and _time.monotonic() < _end:'
                                 % str(directory / 'side' / 'grandchild.pid'),
                                 '                    _time.sleep(0.02)',
                                 "                raise RuntimeError('fixture: writer start failed after the reader started')",
                                 '            return super().start()',
                                 'threading = _FixtureThreading()', '']))
if scenario in ('reader_start_interrupt', 'writer_start_interrupt', 'pin_close_fail'):
    # Fault injection in the (pinned, copied) loop: an interrupt lands at a worker-start boundary AFTER that
    # worker is running (it may still use its stream) and once the inherited-stdout holder is live.
    target = '_receive' if scenario == 'reader_start_interrupt' else '_send'
    with open(producer / LOOP, 'a', encoding='utf-8') as handle:
        handle.write(chr(10).join(['', '', '_FX_FIRED = []',
                                 'import threading as _fx_real_threading',
                                 'class _FixtureThreading:',
                                 '    def __getattr__(self, name):',
                                 '        return getattr(_fx_real_threading, name)',
                                 '    class Thread(_fx_real_threading.Thread):',
                                 '        def start(self):',
                                 "            name = getattr(getattr(self, '_target', None), '__name__', '')",
                                 '            result = super().start()',
                                 '            if name == %r and not _FX_FIRED:' % target,
                                 '                import os as _os, time as _time',
                                 '                _end = _time.monotonic() + 20',
                                 '                while not _os.path.exists(%r) and _time.monotonic() < _end:'
                                 % str(directory / 'side' / 'grandchild.pid'),
                                 '                    _time.sleep(0.02)',
                                 "                _FX_FIRED.append(KeyboardInterrupt('fixture interrupt after %s started'))"
                                 % target,
                                 '                raise _FX_FIRED[-1]',
                                 '            return result',
                                 'threading = _FixtureThreading()', '']))
if scenario in ('observer_interrupt', 'observer_pin_close_fail'):
    # The interrupt lands after the producer factory returned and before observer installation completes.
    def interrupted_install(self, producer):
        end = time.monotonic() + 20
        while not (directory / 'side' / 'grandchild.pid').exists() and time.monotonic() < end:
            time.sleep(0.02)
        fired.append(KeyboardInterrupt('fixture interrupt during observer installation'))
        raise fired[-1]
    entry.StartupObserverV1.install = interrupted_install
repo, profile, side, operator_dir = (directory / n for n in ('repo', 'profile', 'side', 'operator'))
for path in (repo, profile / 'sessions', side, operator_dir):
    path.mkdir(parents=True)
(profile / 'config.toml').write_bytes(b'model = "stub-model"\n')
rollout = profile / 'sessions' / ('rollout-stub-' + THREAD + '.jsonl')
if scenario.endswith(('_lazy', '_never')):  # Codex 0.175.0: thread.path reported, file not yet created.
    rollout = profile / 'sessions' / '2026' / '12' / '09' / ('rollout-2026-12-09T00-00-00-' + THREAD + '.jsonl')
    (side / 'rollout-materialize').write_text(scenario.rsplit('_', 1)[1])
else:
    rollout.write_bytes(b'')
def pin(path):
    raw = Path(path).read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
identity = claim.native_process_identity_v1(os.getpid())
runner_path = producer / RUNNER
unselected = entry.load_module('nhe_sa_unselected_runner', runner_path)
context = {'repo': repo, 'controller': 'fixture-controller', 'claim_id': '1' * 32,
           'run_root_identity': '.IMPLEMENTAUDIT/runs/fixture-Ab12Cd'}
now = time.time_ns() // 1_000_000
def compat_record(binary):
    # The CSO's own v2 selection for the held stub image over a constructed installation receipt file (synthetic
    # provenance only); the launcher holds and re-validates this exact file.
    raw = json.dumps({'schema': 'implementaudit.codex-vendor-installation-receipt.v1',
                      'artifact': {'release': '0.175.0', 'platform': 'windows-x86_64', 'bytes': binary['bytes'],
                                   'sha256': binary['sha256']},
                      'method': 'OPENAI_VENDOR_MANAGED_INSTALLATION',
                      'evidence': [{'locator': 'fixture:constructed-installation-not-actual-provenance',
                                    'sha256': 'e' * 64}],
                      'authority_ceiling': 'NONE'}, sort_keys=True, separators=(',', ':')).encode('ascii')
    receipt = directory / 'installation-receipt.json'
    receipt.write_bytes(raw)
    builder = entry.load_module('nhe_sa_selection_builder', prospective / OWNER)
    return builder.owned_stdio_runtime_selection_v2(
        {'release': '0.175.0', 'platform': 'windows-x86_64', 'bytes': binary['bytes'], 'sha256': binary['sha256']},
        {'path': str(receipt), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
grant = {'schema': 'implementaudit.or-owned-stdio-stage-a.initial-v2', 'operation': 'stage-a-fixture',
         'effect': 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION', 'owner_decision_locator': 'sha256:' + '0' * 64,
         'operator': 'fixture-operator', 'runner_process': identity,
         'runner_template': unselected._runner_template(runner_path.read_bytes()),
         'subject': dict({k: context[k] for k in ('controller', 'claim_id', 'run_root_identity')}, repository=str(repo)),
         'candidate': 'c' * 40, 'tree': 't' * 40, 'expected_old': {}, 'receipt_token': 'fixture',
         'initial_guard_sha256': '1' * 64, 'binary': pin(identity['image']), 'profile': str(profile),
         'profile_config': pin(profile / 'config.toml'),
         'producer_pins': {'source_owner': pin(producer / OWNER), 'helper': pin(producer / HELPER),
                           'loop': pin(producer / LOOP), 'claim': pin(claim_path)},
         'initialize': {'clientInfo': {'name': 'stage-a-fixture', 'version': '0'},
                        'capabilities': {'experimentalApi': True}},
         'thread_start': {'cwd': str(repo), 'model': 'stub-model', 'modelProvider': 'openai', 'sandbox': 'read-only',
                          'approvalPolicy': 'never', 'experimentalRawEvents': True},
         'expires_at_ms': now + {'expiry': 3000, 'expiry_hold': 3000, 'expired': -1000}.get(scenario, 120000),
         'maximum_seconds': {'expiry': 2, 'expiry_hold': 2, 'watchdog_after': 3, 'watchdog_hold': 3}.get(scenario, 60)}
grant['native_compatibility'] = compat_record(grant['binary'])  # Current successor grant (initial-v2).
if scenario == 'named':
    # Revision 6: the grant is the provisioning tool's own template (named-initial-v2, chosen explicitly), bound as
    # stage-a-bind binds it; nothing is hand-written.
    schema = provision.stage_a_initial_schema_v1('named-initial-v2')  # Explicit operator choice (n-D).
    decisions = dict({k: grant[k] for k in ('operation', 'owner_decision_locator', 'operator', 'expires_at_ms',
                                              'maximum_seconds')}, model='stub-model', modelProvider='openai')
    facts = dict({k: grant[k] for k in ('runner_template', 'subject', 'candidate', 'tree', 'expected_old',
                                          'receipt_token', 'binary', 'profile', 'profile_config', 'producer_pins',
                                          'initial_guard_sha256', 'native_compatibility')}, schema=schema, cwd=str(repo))
    template = provision.stage_a_template_v1(decisions, grant['initialize'], facts)
    grant = dict(template, runner_process=identity)
grant_path = directory / 'grant.json'
grant_path.write_bytes(claim.canonical(grant))
before = runner_path.read_bytes()
provision.replace_slot(runner_path, before, provision.with_pin(before, 'OR_STAGE_A_GRANT_PIN', pin(grant_path)))
if scenario == 'refusal':
    (profile / '.or-stage-a-start-stage-a-fixture').write_bytes(b'prior attempt\n')
def stub_popen(argv, **options):
    # Seam: the pinned binary is replaced by the offline stub under the same interpreter image.
    root = ['--disable', 'hooks', '--disable', 'plugins', '--disable', 'apps', '-c', 'notify=[]', 'app-server',
            '--strict-config']
    if argv == [grant['binary']['path']] + root + ['--print-startup-config']:
        prechecks.append(argv)  # The bounded pre-server requirements check, after the attempt marker.
        precheck = 'precheck_forced_pin' if scenario == 'precheck_refused' else 'normal'
        return subprocess.Popen([sys.executable, '-I', '-B', stub, precheck, str(side), str(rollout),
                                 '--print-startup-config'], **options)
    assert argv == [grant['binary']['path']] + root + ['--listen', 'stdio://'], argv
    launches.append(argv)
    child = subprocess.Popen([sys.executable, '-I', '-B', stub, MODE, str(side), str(rollout)], **options)
    # Exact identities of the controlled members for the test's own creation-bound readback.
    (directory / 'members.json').write_text(json.dumps([[os.getpid(), creation_of(-1)],
                                                        [child.pid, creation_of(child._handle)]]))
    if scenario == 'exit_now':
        child.wait(30)  # Deterministic: the host has exited before the producer factory runs.
    return child
fixture_git = types.SimpleNamespace(native_process_identity_v1=claim.native_process_identity_v1,
                                    git=lambda repo, *args: (b'c' * 40 if args[-1] == 'HEAD' else b't' * 40) + b'\n')
def load_runner():
    module = entry.load_module('nhe_sa_runner', runner_path)
    real_validate = module._validate_scope
    # Seams only: git/controller reads (fixture subject), pre-pointer read, binary. START has no network read.
    # The REAL _validate_scope still checks fields, effect, owner fields, bounds, subject, runner_process, RPC scope.
    module._validate_scope = lambda owner, ctx, value: real_validate(fixture_git, ctx, value)
    module._check_initial = lambda owner, ctx, value: None
    module.subprocess = types.SimpleNamespace(Popen=stub_popen, PIPE=subprocess.PIPE, DEVNULL=subprocess.DEVNULL,
                                              CREATE_NO_WINDOW=subprocess.CREATE_NO_WINDOW)
    return module
template = entry.load_module('nhe_sa_template', producer / OWNER)
_real_np_module = template._np_module
def _instrumented_np_module(pin, name, *rest):
    module = _real_np_module(pin, name, *rest)
    if name == 'bounded_source_owner.py' and not getattr(module, '_fx_instrumented', False):
        real_load = module.load_live_claim_v1
        module.load_live_claim_v1 = lambda *a, **k: instrument_claim(real_load(*a, **k))
        module._fx_instrumented = True
    return module
template._np_module = _instrumented_np_module
owners = types.SimpleNamespace(claim=claim, source_template=template, load_runner=load_runner,
                               context=lambda controller: context)
if HEALTH:  # As owners_for_scope_v1 adds it: the existing exact-source native input parser, nothing else.
    owners.native_inputs = lambda: claim.projection_helper().native_inputs_module_v1()
attempts = {}
class Operator(entry.OperatorObjectsV1):
    def publish_fact(self, name, value):
        if name == 'startup-facts.json' and scenario == 'watchdog_after':
            time.sleep(4.5)  # Past the launcher's 3 s bound: its own watchdog ends the connection.
        if name == 'startup-facts.json' and scenario == 'watchdog_hold':
            time.sleep(40)   # The driver's current step outlives the owner cutoff; the holder survives.
        if name == 'startup-facts.json' and scenario == 'clamp':
            time.sleep(14)   # Past the owner-derived work deadline, well inside the 60 s grant bound.
        if name == 'startup-facts.json' and scenario == 'close_interrupt':
            producer = run._observer.producer
            def close_interrupted(deadline):
                fired.append(KeyboardInterrupt('fixture interrupt during launcher close'))
                raise fired[-1]
            def finish_failed():
                raise RuntimeError('fixture secondary cleanup failure')
            producer.loop.close, producer.finish = close_interrupted, finish_failed
            raise OSError('fixture body failure')
        if name == 'startup-facts.json' and scenario == 'interrupt':
            raise KeyboardInterrupt('operator interrupt after startup')
        if name == 'startup-facts.json' and scenario == 'turn':
            loop = run._observer.producer.loop
            params = {'model': 'stub-model', 'threadId': THREAD, 'input': [{'type': 'text', 'text': 'x'}]}
            for label, call in (('send_site', lambda: entry.send_turn_once_v1(loop, params, time.monotonic() + 5,
                                                                              run.journal, scope=run.scope)),
                                ('journal', lambda: run.journal.intend('TURN_START', 'turn/start')),
                                ('wire', lambda: loop.call('turn/start', params, time.monotonic() + 5)),
                                ('seal', lambda: run._after_startup(claim, context, None, run._observer.producer, {}))):
                try:
                    call()
                    attempts[label] = 'NOT_REFUSED'
                except BaseException as exc:
                    attempts[label] = repr(exc)
        return super().publish_fact(name, value)
operator = Operator(operator_dir, wait_seconds=30, poll=0.02)
journal = entry.EffectJournalV1(directory / 'journal.jsonl', code=entry.code_identity_v1())
decision_raw = None
if HEALTH:
    decision_raw = claim.canonical({'schema': 'implementaudit.dg18-health-only-turn-decision.v1', 'scope': 'health-only',
                                    'attempts': 1, 'tool_free': True, 'operation_id': 'stage-a-fixture',
                                    'authority': 'OWNER_DIRECTIVE_20261209',
                                    'authority_ceiling': 'ONE_TOOL_FREE_HEALTH_TURN'})
run = entry.NativeHealthEntryV1(owners=owners, operator=operator, journal=journal, binding=binding,
                                controller='fixture-controller', operation='stage-a-fixture',
                                scope=entry.SCOPE_HEALTH_ONLY if HEALTH else entry.SCOPE_STAGE_A_ONLY,
                                **({'health_turn_decision': decision_raw} if HEALTH else {}))
interrupted, started, caught = False, time.monotonic(), None
try:
    run.run()
except KeyboardInterrupt as exc:
    interrupted, caught = True, exc
elapsed = time.monotonic() - started
text = (directory / 'journal.jsonl').read_text()
records = [json.loads(line) for line in text.splitlines()]
facts = operator_dir / 'startup-facts.json'
received = side / 'received.log'
grandchild = side / 'grandchild.pid'
holder = int(grandchild.read_text().split()[0]) if grandchild.exists() else None
_bound = getattr(run, '_custody', None)
_loop = getattr(_bound, 'loop', None)
if _loop is not None and not fired:                  # The interrupt raised inside the pinned loop copy, if any.
    fired.extend(getattr(_loop.start_workers_v1, '__globals__', {}).get('_FX_FIRED', []))
_streams = getattr(_bound, 'stdio', None) or ()
print(json.dumps({
    'pins_total': len(created_pins), 'pins_open': sum(1 for h in created_pins if not pin_released(h)),
    'pin_failure_injected': bool(pin_failures), 'fired': repr(fired[0]) if fired else None,
    'streams_open': [s is not None and not s.closed for s in _streams],
    'loop_evidence': _loop.eof_evidence_v1() if _loop is not None else None,
    'same_interrupt': bool(fired) and caught is fired[0], 'interrupt_repr': repr(caught) if caught else None,
    'holder_alive_after_final': alive(holder) if holder else None,  # Observed BEFORE this driver exits.
    'binding': binding, 'driver': os.getpid(),
    'interrupted': interrupted, 'elapsed': elapsed, 'final': records[-1], 'records': records,
    'launches': len(launches), 'prechecks': len(prechecks), 'attempts': attempts,
    'admission': json.loads((profile / '.or-stage-a-admission-stage-a-fixture.json').read_bytes())
                 if (profile / '.or-stage-a-admission-stage-a-fixture.json').exists() else None, 'runner_sha256': hashlib.sha256(runner_path.read_bytes()).hexdigest(),
    'received': received.read_text().splitlines() if received.exists() else [],
    'turn_start_count': len((side / 'turn-start.count').read_text().splitlines()) if (side / 'turn-start.count').exists() else 0,
    'grandchild': int(grandchild.read_text().split()[0]) if grandchild.exists() else None,
    'secret_in_journal': 'eyJhbGciOiJub25lIn0' in text, 'plan_value_in_journal': 'stubplan' in text,
    'grant_schema': grant['schema'], 'grant_effect': grant['effect'],
    'names_in_journal': [n for n in ('alice.secret', 'example.com', 'victim', 'auth.json', 'acct_9f8e7d',
                                     'config/warning') if n in text],
    'names_in_facts': [n for n in ('alice.secret', 'example.com', 'victim', 'auth.json', 'acct_9f8e7d',
                                   'config/warning') if facts.exists() and n in facts.read_text()],
    'facts': json.loads(facts.read_bytes()) if facts.exists() else None,
    'decision_sha256': hashlib.sha256(decision_raw).hexdigest() if decision_raw else None,
    'repo_files': sorted(str(p.relative_to(repo)) for p in repo.rglob('*')),
    'secret_in_facts': facts.exists() and b'eyJhbGciOiJub25lIn0' in facts.read_bytes(),
    'operator_files': sorted(p.name for p in operator_dir.iterdir()),
    'rollout_bytes': rollout.stat().st_size if rollout.exists() else None}, default=str))
sys.stdout.flush()
'''


def stage_a_command(scenario, directory):
    return [sys.executable, '-B', '-c', STAGE_A_HARNESS, str(ENTRY), str(STUB), str(PROSPECTIVE), str(HELPER),
            str(SCRIPTS / 'claim-run-rotation.py'), str(PROVISION), str(BINDING), scenario, str(directory),
            PROCESS_HELPERS]


@unittest.skipUnless(WINDOWS, 'the real launcher, claim process identity and the outside owner are Windows-only')
class StageAOnlyRunControls(unittest.TestCase):
    """Revision 3, end to end: REAL launcher copy, REAL producer factory/BSO producer, REAL loop and strict ledger,
    offline stub child, the whole harness run as the DIRECT child of the REAL outside owner (D7: the owner holds
    the only Job; the driver reports only what it observed). Seams (harness load_runner): controller/git reads,
    pre-pointer read, network release read, and the binary->stub argv substitution."""

    def _run(self, scenario, cutoff_ms=90000):
        with tempfile.TemporaryDirectory(prefix='nhe-stage-a-', ignore_cleanup_errors=True) as temporary:
            directory = Path(temporary).resolve()
            owned = _under_owner(directory, stage_a_command(scenario, directory), cutoff_ms=cutoff_ms)
            value = json.loads(owned.out.strip().splitlines()[-1]) if owned.out.strip() else {}
            value.update(owner_code=owned.code, owner=json.loads(owned.record) if owned.record else None,
                         join=_join_journal(directory / 'journal.jsonl', owned.record), owner_stderr=owned.stderr)
            return value

    def _assert_joined(self, value, *, forced, members=(), result='RESULT_PRESENT_RETIRED'):
        """The outside owner retired the Job's members; the join classifies the driver's single FINAL.

        `result` is the class expected for an unforced run: only a clean completion is RESULT_PRESENT_RETIRED;
        a non-success status is RESULT_NOT_COMPLETED_RETIRED, unknown/interrupted effects
        RESULT_UNKNOWN_EFFECTS_RETIRED."""
        record = value['owner']
        self.assertIsNotNone(record, value.get('owner_stderr'))
        self.assertIs(record['RETIRED']['attested'], True, record['RETIRED'])
        self.assertEqual(value['owner_code'], 10 if forced else 0, value.get('owner_stderr'))
        if forced:
            self.assertEqual(record['FORCED']['reason'], 'RESIDUAL_MEMBERS_AFTER_DRIVER_EXIT')
        else:
            self.assertIsNone(record['FORCED'])
        exited = {m['pid'] for m in record['members'] if m['exit_code'] is not None}
        for pid in members:
            self.assertIn(pid, exited)
        expected = 'RESULT_PRESENT_FORCED_RETIRED' if forced else result
        self.assertEqual(value['join']['classification'], expected, value['join'])
        self.assertIs(value['join']['proceed_without_reconciliation'], expected == 'RESULT_PRESENT_RETIRED')
        self.assertEqual((value['final']['run_id'], value['final']['operation_id']), (E2E_RUN, E2E_OP))
        # FINAL is bound to this owner instance: the exact binding the real owner published.
        self.assertEqual(value['final']['operation'], record['operation'])

    def _assert_no_model_or_rotation(self, value, rotation='NOT_ATTEMPTED'):
        final = value['final']
        self.assertEqual(final['kind'], 'FINAL')
        self.assertEqual([r['kind'] for r in value['records']].count('FINAL'), 1)
        self.assertEqual((final['scope'], final['model_turns'], final['rotation']),
                         ('stage-a-only', 0, rotation))
        self.assertEqual(final['turn_evidence'].get('turn_start_admitted', 0), 0)
        self.assertEqual(set(final['effects']) - {'STAGE_A_STARTUP'}, set())
        self.assertNotIn('turn/start', value['received'])
        self.assertEqual(value['turn_start_count'], 0)
        self.assertNotIn('thread/resume', value['received'])

    def _assert_observed(self, retirement):
        self.assertEqual((retirement['scope'], retirement['disposition'], retirement['reasons']),
                         ('DRIVER_OBSERVED', 'WORKER_EXIT_OBSERVED', []), retirement)
        self.assertTrue(retirement['pipes']['retired'], retirement)

    def _assert_holder_left_to_the_owner(self, value):
        """A descendant holding the worker's stdout outlives the driver: no EOF, never reported observed, and the
        owner (not the driver) terminates it after the driver exits."""
        retirement = value['final']['retirement']
        self.assertEqual(retirement['disposition'], 'INCOMPLETE', retirement)
        self.assertIn('WORKER_EXIT_NOT_OBSERVED', retirement['reasons'])
        self.assertNotIn('termination', retirement)
        self.assertIs(value['holder_alive_after_final'], True)
        self._assert_joined(value, forced=True, members=(value['grandchild'],))

    def test_lazy_rollout_stage_a_only_completes_unmaterialized(self):
        value = self._run('happy_lazy')
        final = value['final']
        self._assert_no_model_or_rotation(value)
        self.assertEqual(final['status'], 'STAGE_A_ONLY_COMPLETED', final)
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'CONFIRMED'})
        self.assertIs(value['facts']['source_materialized_at_startup'], False)
        self.assertIs(final['admission']['source_materialized_at_startup'], False)
        self.assertIs(value['admission']['source_materialized_at_startup'], False)
        self.assertIsNone(value['rollout_bytes'])  # No turn: never created.
        self._assert_observed(final['retirement'])
        self._assert_joined(value, forced=False)

    def test_happy_path_records_startup_facts_and_observed_worker_exit(self):
        value = self._run('happy')
        final = value['final']
        self._assert_no_model_or_rotation(value)
        self.assertEqual(final['status'], 'STAGE_A_ONLY_COMPLETED')
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'CONFIRMED'})
        self._assert_observed(final['retirement'])
        self._assert_joined(value, forced=False)
        self.assertEqual(final['requests_admitted'], ['initialize', 'initialized', 'config/read', 'thread/start',
                                                      'thread/read'])
        self.assertEqual(value['received'], final['requests_admitted'])
        self.assertEqual((value['prechecks'], value['launches']), (1, 1))
        # v2 admission: FINAL carries the identity-bound sidecar's path and digest; it was ADMITTED.
        admission = final['admission']
        self.assertEqual((admission['present'], admission['stage'], admission['refusal']), (True, 'ADMITTED', None))
        self.assertEqual(admission['schema'], 'implementaudit.or-owned-stdio-admission.v1')
        self.assertRegex(admission['sha256'], '^[0-9a-f]{64}$')
        self.assertTrue(admission['path'].endswith('.or-stage-a-admission-stage-a-fixture.json'))
        self.assertEqual(value['admission']['thread_id'], THREAD)
        self.assertEqual(value['admission']['runtime_configuration']['active_mcp_count'], 0)
        self.assertIs(value['admission']['startup_requirements']['requirements']['integration_features_forced_on'],
                      False)
        facts = value['facts']
        self.assertEqual(facts['schema'], entry.STAGE_A_ONLY_FACTS_SCHEMA)
        self.assertEqual(facts['thread_id'], THREAD)
        self.assertTrue(facts['host_image_is_binary'])
        self.assertIs(facts['source_materialized_at_startup'], True)  # Eager stub: the file exists at startup.
        self.assertIs(admission['source_materialized_at_startup'], True)
        for role in ('driver_process', 'producer_process', 'host_process'):
            self.assertEqual(set(facts[role]), {'pid', 'creation_filetime', 'image'})
        self.assertNotEqual(facts['host_process']['pid'], facts['driver_process']['pid'])
        self.assertEqual(facts['initialize']['response_shape'], {'userAgent': 'string'})
        self.assertEqual(facts['notification_methods'], ['account/rateLimits/updated', 'account/updated',
                                                         'remoteControl/status/changed', 'thread/started'])
        rate = [f for f in facts['frames'] if f.get('method') == 'account/rateLimits/updated'][0]
        self.assertEqual((rate['keys'], rate['params_keys']), (['method', 'params'], ['rateLimits']))
        self.assertEqual([f['request_method'] for f in facts['frames'] if f['kind'] == 'response'],
                         ['initialize', 'config/read', 'thread/start', 'thread/read'])
        self.assertTrue(facts['observer']['complete'], facts['observer'])
        self.assertIs(final['observation_complete'], True)
        self.assertEqual(final['requests_by_method'], {'initialize': 1, 'initialized': 1, 'config/read': 1,
                                                       'thread/start': 1, 'thread/read': 1})
        self.assertFalse(final['pre_close']['connection_ended_before_close'], final['pre_close'])
        observation = [r for r in value['records'] if r['kind'] == 'STAGE_A_ONLY_OBSERVATION']
        self.assertEqual(len(observation), 1)
        self.assertIsNone(observation[0]['first_owner_refusal'])
        # m2: the bytes actually executed are journaled.
        kinds = {r['kind']: r for r in value['records']}
        code = kinds['JOURNAL_OPENED']['code']
        self.assertEqual(code['driver']['sha256'], _sha(ENTRY.read_bytes()))
        self.assertEqual(code['provisioning_tool']['sha256'], _sha(PROVISION.read_bytes()))
        self.assertNotIn('windows_job_module', code)
        loaded = kinds['STAGE_A_SELECTION_OBSERVED']['launcher_loaded']
        self.assertTrue(loaded['path'].endswith('owned_stdio_or_start.py'))
        self.assertEqual(loaded['sha256'], value['runner_sha256'])
        self.assertEqual(facts['launcher_loaded'], loaded)
        self.assertEqual(facts['code_identity']['driver'], code['driver'])
        self.assertIn('model', facts['thread_start']['effective_config_keys'])
        # Values never journaled: the fake credential and account plan value appear nowhere.
        self.assertFalse(value['secret_in_journal'] or value['secret_in_facts'] or value['plan_value_in_journal'])
        # Refusal when full-scope objects are absent is NOT raised: none were supplied or awaited.
        self.assertEqual(value['operator_files'], ['driver-identity.json', 'startup-facts.json'])
        self.assertNotIn('OPERATOR_OBJECT_ABSENT', json.dumps(value['records']))
        self.assertLess(value['elapsed'], 30, 'the run waited for a full-scope object')

    def test_turn_start_seal_and_full_steps_are_impossible_in_scope(self):
        value = self._run('turn')
        self._assert_no_model_or_rotation(value, rotation='ENTERED_AND_REFUSED:after_startup')
        attempts = value['attempts']
        self.assertIn('TURN_START_REFUSED_OUTSIDE_FULL_SCOPE', attempts['send_site'])
        self.assertIn('EFFECT_OUTSIDE_SELECTED_SCOPE:TURN_START', attempts['journal'])
        self.assertIn('STAGE_A_ONLY_SCOPE_REFUSES_REQUEST:turn/start', attempts['wire'])
        self.assertIn('FULL_SCOPE_STEP_REFUSED:after_startup', attempts['seal'])
        final = value['final']
        self.assertEqual(final['requests_refused'], ['turn/start'])
        self.assertEqual(final['status'], 'STAGE_A_ONLY_OUT_OF_SCOPE_ATTEMPT_REFUSED')
        self.assertEqual(final['full_scope_steps_entered'], ['after_startup'])
        self._assert_observed(final['retirement'])
        self._assert_joined(value, forced=False, result='RESULT_NOT_COMPLETED_RETIRED')

    def test_interrupt_after_startup_writes_final_and_reports_the_observed_exit(self):
        value = self._run('interrupt')
        self.assertTrue(value['interrupted'])
        self._assert_no_model_or_rotation(value)
        final = value['final']
        self.assertEqual(final['status'], 'STOPPED_UNKNOWN')
        self.assertIs(final['interrupted'], True)
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'CONFIRMED'})
        self._assert_observed(final['retirement'])
        self.assertIn('INTERRUPTED', [r.get('code') for r in value['records'] if r['kind'] == 'ENTRY_STOP'])
        self._assert_joined(value, forced=False, result='RESULT_UNKNOWN_EFFECTS_RETIRED')

    def test_grant_window_expiry_during_startup_is_unknown_with_final(self):
        value = self._run('expiry')
        self._assert_no_model_or_rotation(value)
        final = value['final']
        self.assertEqual(value['launches'], 1)
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'UNKNOWN'})
        self.assertEqual(final['unknown'], ['STAGE_A_STARTUP'])
        self.assertNotEqual(final['status'], 'STAGE_A_ONLY_COMPLETED')
        self._assert_observed(final['retirement'])
        self.assertLess(value['elapsed'], 6, 'the launcher bound did not end the slow startup')
        self._assert_joined(value, forced=False, result='RESULT_UNKNOWN_EFFECTS_RETIRED')

    def test_pre_yield_failure_with_a_surviving_pipe_holder_is_left_to_the_owner(self):
        # M1/B1 under D7: startup fails before the launcher yields; its close times out on the inherited pipe. The
        # driver never observes EOF while the holder lives and says so; the owner retires the holder afterwards.
        value = self._run('expiry_hold')
        self._assert_no_model_or_rotation(value)
        final = value['final']
        retirement = final['retirement']
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'UNKNOWN'})
        self.assertNotEqual(final['status'], 'STAGE_A_ONLY_COMPLETED')
        self.assertFalse(retirement['pipes_at_close']['retired'])
        self.assertFalse(retirement['pipes_rejoined']['eof_observed'], retirement['pipes_rejoined'])
        self._assert_holder_left_to_the_owner(value)

    def test_failure_inside_producer_construction_with_a_held_pipe_reaches_final(self):
        # Round 4 BLOCKING under D7: the producer fails AFTER its loop workers started while a descendant holds
        # stdout. The launcher's own cleanup must not block on the parked reader, and FINAL is written in bound.
        value = self._run('construct_hold')
        self._assert_no_model_or_rotation(value)
        final = value['final']
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'UNKNOWN'})
        self.assertFalse(final['retirement']['pipes_rejoined']['eof_observed'], final['retirement'])
        self.assertLess(value['elapsed'], 25, 'unwind blocked on the held pipe')
        self._assert_holder_left_to_the_owner(value)

    def test_expired_grant_and_spent_receipt_refuse_before_launch_with_final(self):
        for scenario, reason in (('expired', 'OR_STAGE_A_EXPIRED'), ('refusal', 'OR_STAGE_A_ALREADY_ATTEMPTED')):
            with self.subTest(scenario=scenario):
                value = self._run(scenario)
                self._assert_no_model_or_rotation(value)
                final = value['final']
                self.assertEqual(value['launches'], 0)
                self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'REFUSED_BEFORE_EFFECT'})
                self.assertEqual(final['status'], 'STOPPED_OWNER_REFUSAL')
                self.assertEqual((final['retirement']['disposition'], final['retirement']['reasons']),
                                 ('INCOMPLETE', ['NO_WORKER_OBSERVED']))
                stop = [r for r in value['records'] if r['kind'] == 'ENTRY_STOP'][0]
                self.assertIn(reason, stop['error'])
                self._assert_joined(value, forced=False, result='RESULT_NOT_COMPLETED_RETIRED')

    def test_ledger_rejected_startup_frame_keeps_full_diagnosis_before_final(self):
        """MJ1: the receipt is spent, so the journal must say what was seen and why it stopped."""
        value = self._run('unknown')
        self._assert_no_model_or_rotation(value)
        final = value['final']
        self.assertEqual(value['launches'], 1)
        self.assertNotEqual(final['status'], 'STAGE_A_ONLY_COMPLETED')
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'UNKNOWN'})
        self._assert_observed(final['retirement'])
        kinds = [r['kind'] for r in value['records']]
        observations = [r for r in value['records'] if r['kind'] == 'STAGE_A_ONLY_OBSERVATION']
        self.assertEqual(len(observations), 1, kinds)
        self.assertLess(kinds.index('STAGE_A_ONLY_OBSERVATION'), kinds.index('FINAL'))
        diagnosis = observations[0]
        # m-G: the owner-unknown method and both unknown parameter keys are HMAC-marked (key per run).
        marked = [m for m in diagnosis['notification_methods'] if m.startswith('<unknown-method:segments=2:hmac=')]
        self.assertEqual(len(marked), 1, diagnosis['notification_methods'])
        warning = [f for f in diagnosis['frames'] if f.get('method') == marked[0]][0]
        self.assertEqual(warning['keys'], ['method', 'params'])
        self.assertEqual(len(warning['params_keys']), 2)
        for name in warning['params_keys']:
            self.assertRegex(name, '^<unknown-key:hmac=[0-9a-f]{16}>$')
        self.assertEqual(diagnosis['unknown_names'], {'methods': 1, 'keys': 2})
        self.assertEqual(value['names_in_journal'], [])
        self.assertEqual(diagnosis['requests_admitted'], ['initialize', 'initialized', 'config/read', 'thread/start'])
        self.assertEqual(diagnosis['requests_refused'], [])
        refusal = diagnosis['first_owner_refusal']
        self.assertEqual((refusal['stage'], refusal['method']), ('record', marked[0]))
        # The strict ledger's own reason for this frame (no threadId while thread/start is open; owner:1389),
        # which the generic ENTRY_STOP error ('... interval unavailable') does not carry.
        self.assertEqual((refusal['type'], refusal['reason']), ('QuiescenceRefusal', 'FOREIGN_OR_UNKNOWN_NATIVE_SCOPE'))
        self.assertEqual(diagnosis['loop_failure'], {'type': 'QuiescenceRefusal',
                                                     'reason': 'FOREIGN_OR_UNKNOWN_NATIVE_SCOPE'})
        self.assertIsNotNone(diagnosis['ledger_failure'])
        stop = [r for r in value['records'] if r['kind'] == 'ENTRY_STOP'][0]
        self.assertNotIn('FOREIGN_OR_UNKNOWN_NATIVE_SCOPE', stop['error'])
        self.assertFalse(value['secret_in_journal'], 'credential-shaped key reached the journal')
        self.assertNotIn('thread/read', value['received'])

    def test_watchdog_expiry_after_startup_is_recorded_not_completed(self):
        """m7: the launcher's own bound ends the connection after startup; FINAL says so."""
        value = self._run('watchdog_after')
        self._assert_no_model_or_rotation(value)
        final = value['final']
        self.assertNotEqual(final['status'], 'STAGE_A_ONLY_COMPLETED')
        pre_close = final['pre_close']
        self.assertTrue(pre_close['connection_ended_before_close'], pre_close)
        self.assertEqual(pre_close['cause'], 'GRANT_WINDOW_ELAPSED')
        self.assertTrue(pre_close['grant_window_elapsed'])
        self.assertEqual(final['grant_window']['maximum_seconds'], 3)
        self.assertIn('STAGE_A_ONLY_PRE_CLOSE', [r['kind'] for r in value['records']])
        self._assert_observed(final['retirement'])
        # Round 5: the grant watchdog requests custody stop itself, before the driver finishes its step.
        self.assertEqual(final['custody']['stop_reasons'][0], 'GRANT_WATCHDOG', final['custody'])
        self._assert_joined(value, forced=False, result='RESULT_NOT_COMPLETED_RETIRED')

    def test_launcher_bound_is_clamped_to_the_owner_derived_work_deadline(self):
        """D7 item 3: with a 60 s grant, a 20 s owner cutoff ends the connection at the work deadline (owner
        deadline minus the cleanup reserve) and FINAL is still written before the owner cutoff."""
        value = self._run('clamp', cutoff_ms=20000)
        final = value['final']
        self.assertEqual(final['grant_window']['maximum_seconds'], 60)
        self.assertEqual(final['custody']['stop_reasons'][0], 'GRANT_WATCHDOG', final['custody'])
        self.assertTrue(final['pre_close']['connection_ended_before_close'], final['pre_close'])
        self.assertNotEqual(final['status'], 'STAGE_A_ONLY_COMPLETED')
        self._assert_joined(value, forced=False, result='RESULT_NOT_COMPLETED_RETIRED')

    def test_owner_cutoff_while_the_product_driver_is_blocked_is_a_missing_result(self):
        """D7 end to end (replaces the guardian forced path): the driver's step outlives the owner cutoff while a
        descendant holds the worker's stdout; the owner terminates the whole Job and the join sees no result."""
        value = self._run('watchdog_hold', cutoff_ms=15000)
        self.assertEqual(value['owner_code'], 10, value.get('owner_stderr'))
        record = value['owner']
        self.assertEqual((record['FORCED']['reason'], record['FORCED']['trigger']), ('CUTOFF', 'DEADLINE'))
        self.assertIs(record['RETIRED']['attested'], True, record['RETIRED'])
        self.assertNotIn('final', value)  # The harness never printed: it was terminated with the Job.
        self.assertEqual(value['join']['classification'], 'RETIRED_RESULT_MISSING', value['join'])

    # ---- Round 5 (structural custody): W16 s4 controls through the real launcher, producer and loop.

    def test_second_worker_start_failure_with_inherited_stdout_reaches_final(self):
        value = self._run('writer_start_fail')
        self._assert_no_model_or_rotation(value)
        final, retirement = value['final'], value['final']['retirement']
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'UNKNOWN'})
        self.assertLess(value['elapsed'], 25, 'unwind blocked on the parked reader')
        custody = final['custody']
        self.assertEqual(custody['spawn'], 'ATTACHED')
        self.assertIs(retirement['pipes']['eof']['writer_started'], False)
        self._assert_holder_left_to_the_owner(value)

    def test_observer_install_interrupt_writes_one_final_then_reraises_it(self):
        value = self._run('observer_interrupt')
        self.assertTrue(value['interrupted'])
        self.assertTrue(value['same_interrupt'], value['interrupt_repr'])  # The original interrupt, by identity.
        self._assert_no_model_or_rotation(value)
        final = value['final']
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'UNKNOWN'})
        self.assertLess(value['elapsed'], 25, 'unwind blocked on the parked reader')
        # Round 6 (finding 4): the bound producer is finished from custody although the factory never returned.
        self.assertGreater(value['pins_total'], 0)
        self.assertEqual(value['pins_open'], 0, 'producer pins still held after the observer-install interrupt')
        self._assert_holder_left_to_the_owner(value)

    def _assert_interrupt_reraised(self, value):
        """or_custody_interrupt_and_release: the first interrupt object is re-raised after exactly one FINAL."""
        self.assertIsNotNone(value['fired'], 'the fixture interrupt never fired')
        self.assertTrue(value['interrupted'])
        self.assertTrue(value['same_interrupt'], (value['interrupt_repr'], value['fired']))
        self._assert_no_model_or_rotation(value)
        final = value['final']
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'UNKNOWN'})
        self.assertEqual(final['status'], 'STOPPED_UNKNOWN')
        self.assertLess(value['elapsed'], 25, 'unwind blocked on a live worker')
        self.assertGreater(value['pins_total'], 0)
        self.assertEqual(value['streams_open'][0], False, value['loop_evidence'])  # The write end is released.
        self._assert_holder_left_to_the_owner(value)
        return final

    def test_interrupt_after_the_reader_started_releases_pins_and_reraises_it(self):
        value = self._run('reader_start_interrupt')
        self._assert_interrupt_reraised(value)
        self.assertEqual(value['pins_open'], 0, 'producer pins still held after the interrupt')

    def test_interrupt_after_the_writer_started_releases_pins_and_reraises_it(self):
        value = self._run('writer_start_interrupt')
        self._assert_interrupt_reraised(value)
        self.assertEqual(value['pins_open'], 0, 'producer pins still held after the interrupt')

    def test_pin_close_failure_during_an_interrupt_is_reported_outstanding_never_retried(self):
        value = self._run('pin_close_fail')
        self.assertTrue(value['pin_failure_injected'])
        final = self._assert_interrupt_reraised(value)
        self.assertIn('fixture: pin close failed', json.dumps(final))  # Recorded, not raised over the interrupt.
        # D7 item 6: exactly the failed pin stays held and outstanding; custody is never reported released.
        self.assertEqual(value['pins_open'], 1)
        self.assertEqual(len(final['custody']['pins_outstanding']), 1, final['custody'])
        self.assertNotEqual(final['custody']['state'], 'RELEASED')
        self.assertIn('PINS_OUTSTANDING', final['retirement']['reasons'])

    def test_pin_close_failure_after_observer_install_began_is_reported_outstanding(self):
        """Round 7 (finding 5) as changed by D7: the first pin close (inside the launcher's finish()) fails after
        the observer raised; the driver-owned custody finalization reports it and never retries it."""
        value = self._run('observer_pin_close_fail')
        self.assertTrue(value['pin_failure_injected'])
        final = value['final']
        self.assertTrue(value['same_interrupt'], value['interrupt_repr'])
        self.assertIn('fixture: pin close failed', json.dumps(final))
        self.assertEqual(value['pins_open'], 1)
        self.assertEqual(len(final['custody']['pins_outstanding']), 1, final['custody'])
        self.assertNotEqual(final['custody']['state'], 'RELEASED')
        self.assertIn('PINS_OUTSTANDING', final['retirement']['reasons'])
        self._assert_holder_left_to_the_owner(value)

    def test_body_failure_close_interrupt_and_secondary_cleanup_error_keep_the_original_interrupt(self):
        value = self._run('close_interrupt')
        self.assertTrue(value['interrupted'])
        self.assertTrue(value['same_interrupt'], value['interrupt_repr'])
        final = value['final']
        self.assertEqual([r['kind'] for r in value['records']].count('FINAL'), 1)
        text = json.dumps(final)
        self.assertEqual(text.count('fixture body failure'), 1, final.get('custody'))
        self.assertEqual(text.count('fixture secondary cleanup failure'), 1, final.get('custody'))
        self.assertEqual(final['custody']['first_interrupt'], value['interrupt_repr'])
        self.assertEqual(final['retirement']['scope'], 'DRIVER_OBSERVED')
        self.assertIsNotNone(value['owner'], value.get('owner_stderr'))
        self.assertIs(value['owner']['RETIRED']['attested'], True)

    def test_host_exit_before_producer_is_diagnosed(self):
        """m-A: the app-server exits before the producer factory; pid, creation time and exit code are journaled."""
        value = self._run('exit_now')
        self._assert_no_model_or_rotation(value)
        final = value['final']
        self.assertEqual(value['launches'], 1)
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'UNKNOWN'})
        self.assertNotEqual(final['status'], 'STAGE_A_ONLY_COMPLETED')
        kinds = [r['kind'] for r in value['records']]
        self.assertEqual(kinds.count('STAGE_A_ONLY_OBSERVATION'), 1, kinds)
        self.assertLess(kinds.index('STAGE_A_ONLY_OBSERVATION'), kinds.index('FINAL'))
        host = [r for r in value['records'] if r['kind'] == 'STAGE_A_ONLY_OBSERVATION'][0]['host_before_producer']
        self.assertEqual(host['exit_code'], 3)
        self.assertIsInstance(host['pid'], int)
        self.assertIsInstance(host['creation_filetime'], int)
        # The existing factory's own refusal for an exited host (BSO or loop, whichever checks first).
        self.assertEqual(host['factory_error']['type'], 'ValueError')
        self.assertIn(host['factory_error']['reason'], ('LIVE_ORIGINAL_POPEN_REQUIRED', 'strict live owner pipes required'))
        self._assert_observed(final['retirement'])
        self._assert_joined(value, forced=False, result='RESULT_UNKNOWN_EFFECTS_RETIRED')

    def test_personal_data_shaped_names_are_marked_end_to_end(self):
        """m-B: email/path-shaped keys and an account-id-shaped method never reach the journal or startup facts."""
        value = self._run('leak_names')
        self.assertEqual(value['final']['status'], 'STAGE_A_ONLY_COMPLETED')
        self.assertEqual((value['names_in_journal'], value['names_in_facts']), ([], []))
        shape = value['facts']['initialize']['response_shape']
        marked = sorted((k, v) for k, v in shape.items() if k != 'userAgent')
        self.assertEqual(sorted(v for _k, v in marked), ['object', 'string'])  # Email key (a dict), path key.
        for name, _v in marked:
            self.assertRegex(name, '^<unknown-key:hmac=[0-9a-f]{16}>$')
        value = self._run('leak_method')
        self.assertNotEqual(value['final']['status'], 'STAGE_A_ONLY_COMPLETED')
        self.assertEqual(value['names_in_journal'], [])
        diagnosis = [r for r in value['records'] if r['kind'] == 'STAGE_A_ONLY_OBSERVATION'][0]
        marker = [m for m in diagnosis['notification_methods'] if m.startswith('<unknown-method:segments=2:hmac=')]
        self.assertEqual(len(marker), 1, diagnosis['notification_methods'])
        self.assertEqual(diagnosis['first_owner_refusal']['method'], marker[0])

    def _assert_admission_refused(self, value, stage, classification, reason, *, server, scope='stage-a-only'):
        final = value['final']
        self.assertEqual(final['status'], 'HEALTH_ONLY_REFUSED_BEFORE_TURN_DISPATCH' if scope == 'health-only'
                         else 'REFUSED', final)
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'UNKNOWN'})  # The vendor image ran; consumed.
        self.assertEqual((value['prechecks'], value['launches']), (1, 1 if server else 0))
        self.assertNotIn('thread/start', value['received'])
        self.assertEqual(value['turn_start_count'], 0)
        states = [r['state'] for r in value['records'] if r['kind'] == 'EFFECT' and r['effect'] == 'STAGE_A_STARTUP']
        self.assertEqual(states, ['INTENDED', 'ATTEMPTED', 'UNKNOWN'])  # Attempted once, never retried.
        settled = [r for r in value['records'] if r['kind'] == 'EFFECT' and r['state'] == 'UNKNOWN'][0]['evidence']
        self.assertEqual(settled, {'refusal_stage': stage, 'refusal_classification': classification,
                                   'reason': reason, 'attempt_consumed': True, 'thread_created': False,
                                   'retried': False, 'regular_server_spawned': server})
        stops = [r.get('code') for r in value['records'] if r['kind'] == 'ENTRY_STOP']
        self.assertIn('STAGE_A_ADMISSION_REFUSED:' + classification + ':' + reason, stops)
        admission = final['admission']
        self.assertEqual((admission['present'], admission['stage'], admission['refusal']), (True, stage, reason))
        self.assertEqual((value['admission']['thread_id'], value['admission']['runtime_configuration']), (None, None))
        self._assert_joined(value, forced=False, result='RESULT_UNKNOWN_EFFECTS_RETIRED')

    def test_pre_server_policy_refusal_is_consumed_unretried_and_classified(self):
        value = self._run('precheck_refused')
        self._assert_no_model_or_rotation(value)
        self._assert_admission_refused(value, 'PRE_SERVER_POLICY_REFUSED',
                                       'ATTEMPT_CONSUMED_PRE_SERVER_POLICY_REFUSED',
                                       'NATIVE_STARTUP_INTEGRATION_FORCED_BY_POLICY', server=False)
        self.assertEqual(value['received'], [])

    def test_pre_thread_config_refusal_sends_no_thread_start_and_is_classified(self):
        value = self._run('config_refused')
        self._assert_no_model_or_rotation(value)
        self._assert_admission_refused(value, 'PRE_THREAD_CONFIG_REFUSED', 'ATTEMPT_CONSUMED_PRE_THREAD_CONFIG_REFUSED',
                                       'NATIVE_RUNTIME_MCP_ENABLED_OR_UNKNOWN', server=True)
        self.assertEqual(value['received'], ['initialize', 'initialized', 'config/read'])

    def test_named_initial_template_from_provisioning_completes_through_the_driver(self):
        """Revision 6/7: the tool's named-initial-v2 template (explicitly chosen) runs end to end, naming once."""
        value = self._run('named')
        self.assertEqual((value['grant_schema'], value['grant_effect']),
                         ('implementaudit.or-owned-stdio-stage-a.named-initial-v2',
                          'ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION'))
        self._assert_no_model_or_rotation(value)
        final = value['final']
        self.assertEqual(final['status'], 'STAGE_A_ONLY_COMPLETED')
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'CONFIRMED'})
        self.assertEqual(final['requests_admitted'],
                         ['initialize', 'initialized', 'config/read', 'thread/start', 'thread/name/set', 'thread/read'])
        self.assertEqual(value['received'], final['requests_admitted'])
        self.assertIn('thread/name/updated', value['facts']['notification_methods'])
        self.assertEqual(value['facts']['unknown_names'], {'methods': 0, 'keys': 0})
        self._assert_observed(final['retirement'])
        self._assert_joined(value, forced=False)

    def test_surviving_descendant_is_left_to_the_owner(self):
        for scenario in ('linger', 'hold_pipe'):
            with self.subTest(scenario=scenario):
                value = self._run(scenario)
                self._assert_no_model_or_rotation(value)
                final = value['final']
                retirement = final['retirement']
                self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'CONFIRMED'})
                self.assertNotIn('termination', retirement)
                if scenario == 'linger':
                    # The driver cannot see a descendant that holds none of its pipes: it reports only its worker,
                    # and only the owner's record shows (and ends) the survivor.
                    self._assert_observed(retirement)
                    self._assert_joined(value, forced=True, members=(value['grandchild'],))
                else:
                    # The close itself failed while the holder lived; that stays visible and never reads as clean.
                    self.assertIn('owned stdio worker did not stop', retirement['close_error'])
                    self.assertFalse(retirement['pipes_at_close']['retired'])
                    self.assertNotEqual(final['status'], 'STAGE_A_ONLY_COMPLETED')
                    self._assert_holder_left_to_the_owner(value)


# ------------------------------------------------------- --scope health-only

HEALTH_OP = 'op-nhe'  # Equal to E2E_OP, so in-process main() admission and the decision name the same operation.
_ABSENT = object()


def _health_decision(**changes):
    value = {'schema': 'implementaudit.dg18-health-only-turn-decision.v1', 'scope': 'health-only', 'attempts': 1,
             'tool_free': True, 'operation_id': HEALTH_OP, 'authority': 'OWNER_DIRECTIVE_20261209',
             'authority_ceiling': 'ONE_TOOL_FREE_HEALTH_TURN'}
    for key, item in changes.items():
        if item is _ABSENT:
            del value[key]
        else:
            value[key] = item
    return _canonical(value)


STUB_USAGE = {'inputTokens': 72, 'outputTokens': 3, 'totalTokens': 75, 'cachedInputTokens': 1,
              'cacheWriteInputTokens': 0, 'reasoningOutputTokens': 1}


class HealthOnlyScopeControls(unittest.TestCase):
    """--scope health-only in-process: the decision gate, the scope walls, and the ONE turn over the REAL loop and
    strict ledger against the offline stub (legacy grammar). Nothing of the full route exists here."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='nhe-health-', ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        (self.directory / 'operator').mkdir()
        self.journal = entry.EffectJournalV1(self.directory / 'journal.jsonl')
        self.addCleanup(lambda: self.journal._stream.closed or self.journal._stream.close())

    def _entry(self, decision=None, *, binding=None, **options):
        operator = _Operator(self.directory / 'operator', wait_seconds=0.4, poll=0.02)
        return entry.NativeHealthEntryV1(owners=None, operator=operator, journal=self.journal, binding=binding,
                                         controller='c', operation=HEALTH_OP, scope=entry.SCOPE_HEALTH_ONLY,
                                         health_turn_decision=_health_decision() if decision is None else decision,
                                         **options)

    # ---- the decision: exact, explicit, refused before any owner, launcher or spawn

    def test_decision_is_required_and_validated_exactly(self):
        cases = [('HEALTH_TURN_DECISION_SHAPE', _health_decision(extra=True)),
                 ('HEALTH_TURN_DECISION_SHAPE', _health_decision(tool_free=_ABSENT)),
                 ('HEALTH_TURN_DECISION_SCOPE', _health_decision(attempts=2)),
                 ('HEALTH_TURN_DECISION_SCOPE', _health_decision(attempts=True)),
                 ('HEALTH_TURN_DECISION_SCOPE', _health_decision(tool_free=False)),
                 ('HEALTH_TURN_DECISION_SCOPE', _health_decision(tool_free='true')),
                 ('HEALTH_TURN_DECISION_SCOPE', _health_decision(schema='implementaudit.native-model-turn-decision.v1')),
                 ('HEALTH_TURN_DECISION_SCOPE', _health_decision(scope='full')),
                 ('HEALTH_TURN_DECISION_SCOPE', _health_decision(authority='ANY')),
                 ('HEALTH_TURN_DECISION_SCOPE', _health_decision(authority_ceiling='ONE_TOOL_FREE_TURN_START_ON_SELECTED_WINDOW_THREAD')),
                 ('HEALTH_TURN_DECISION_OPERATION_MISMATCH', _health_decision(operation_id='op-other')),
                 ('HEALTH_TURN_DECISION_OPERATION_MISMATCH', _health_decision(operation_id=None)),
                 ('HEALTH_TURN_DECISION_NOT_JSON', b'{"schema": '),
                 ('HEALTH_TURN_DECISION_NOT_JSON', b'{"scope":"health-only","scope":"health-only"}'),
                 ('HEALTH_TURN_DECISION_SHAPE', b'[]'),
                 ('HEALTH_TURN_DECISION_ABSENT', None)]
        for code, raw in cases:
            with self.subTest(code=code, raw=raw):
                with self.assertRaisesRegex(entry.EntryStop, '^' + code):
                    entry.verify_health_turn_decision_v1(raw, operation=HEALTH_OP)
                with self.assertRaisesRegex(entry.EntryStop, '^' + code):
                    entry.NativeHealthEntryV1(owners=None, operator=None, journal=self.journal, binding=None,
                                              controller='c', operation=HEALTH_OP, scope=entry.SCOPE_HEALTH_ONLY,
                                              health_turn_decision=raw)
        self.assertEqual(self.journal.effects, {})
        raw = _health_decision()
        value, digest = entry.verify_health_turn_decision_v1(raw, operation=HEALTH_OP)
        self.assertEqual((value['attempts'], value['tool_free'], digest), (1, True, _sha(raw)))
        runner = self._entry(raw)
        self.assertEqual(runner._health_decision_sha256, _sha(raw))
        restricted = [e for e in self.journal.events if e['kind'] == 'EFFECTS_RESTRICTED']
        self.assertEqual(restricted[-1]['admitted'], ['HEALTH_TURN_START', 'STAGE_A_STARTUP'])
        # The full-scope model-turn authority/decision objects are NOT this decision.
        with self.assertRaisesRegex(entry.EntryStop, 'HEALTH_TURN_DECISION_SHAPE'):
            entry.verify_health_turn_decision_v1(_decision(_authority()), operation=HEALTH_OP)

    def test_scope_cannot_be_combined_with_the_full_acknowledgement_or_reach_the_full_route(self):
        for acknowledged in (True, 1, 'yes', None):
            with self.subTest(acknowledged=acknowledged):
                with self.assertRaisesRegex(entry.EntryStop, 'HEALTH_ONLY_SCOPE_REFUSES_FULL_ACKNOWLEDGEMENT'):
                    self._entry(acknowledge_unadopted_model_turn_authority=acknowledged)
        for scope in (entry.SCOPE_FULL, entry.SCOPE_STAGE_A_ONLY):
            with self.subTest(scope=scope):
                with self.assertRaisesRegex(entry.EntryStop, 'HEALTH_TURN_DECISION_OUTSIDE_HEALTH_ONLY_SCOPE'):
                    entry.NativeHealthEntryV1(owners=None, operator=None, journal=self.journal, binding=None,
                                              controller='c', operation=HEALTH_OP, scope=scope,
                                              acknowledge_unadopted_model_turn_authority=scope == entry.SCOPE_FULL,
                                              health_turn_decision=_health_decision())
        poisoned = mock.Mock(side_effect=AssertionError('full-route owner touched'))
        owners = types.SimpleNamespace(seal_runtime=poisoned, load_selected_owner=poisoned, selected_runtime=poisoned,
                                       source_template=mock.Mock(validate_owned_stdio_selection_shape_v1=poisoned))
        runner = self._entry()
        runner.owners = owners
        producer, selected_owner = mock.Mock(), mock.Mock()
        calls = (('after_startup', lambda: runner._after_startup(claim, {}, None, producer, {'thread_id': THREAD})),
                 ('prepare_turn_publish', lambda: runner._prepare_turn_publish(claim, {}, (), producer, selected_owner,
                                                                               None)),
                 ('transfer', lambda: runner._settle_transfer_and_resume(producer.loop, None)))
        for step, call in calls:
            with self.subTest(step=step):
                with self.assertRaisesRegex(entry.EntryStop, 'FULL_SCOPE_STEP_REFUSED:' + step + ':health-only'):
                    call()
        poisoned.assert_not_called()
        producer.seal.assert_not_called()
        self.assertEqual(selected_owner.method_calls, [])
        for effect in ('TURN_START', 'OWNED_INTERVAL_TRANSFER', 'WARM_THREAD_RESUME', 'R0033_OPEN',
                       'PREPARATION_REGISTER', 'CLAIM_CLI_REQUEST', 'READY_PUBLICATION', 'CLAIM_CONSUMPTION'):
            with self.subTest(effect=effect):
                with self.assertRaisesRegex(entry.EntryStop, 'EFFECT_OUTSIDE_SELECTED_SCOPE:' + effect):
                    self.journal.intend(effect, 'x')
        self.assertEqual(self.journal.effects, {})
        loop = mock.Mock()
        with self.assertRaisesRegex(entry.EntryStop, 'TURN_START_REFUSED_OUTSIDE_FULL_SCOPE:health-only'):
            entry.send_turn_once_v1(loop, PARAMS, time.monotonic() + 5, self.journal, scope=entry.SCOPE_HEALTH_ONLY)
        for scope in (entry.SCOPE_FULL, entry.SCOPE_STAGE_A_ONLY):
            with self.subTest(send_site=scope):
                with self.assertRaisesRegex(entry.EntryStop, 'HEALTH_TURN_START_REFUSED_OUTSIDE_HEALTH_ONLY_SCOPE'):
                    entry.send_health_turn_once_v1(loop, PARAMS, time.monotonic() + 5, self.journal, scope=scope)
        loop.call.assert_not_called()

    def test_owner_set_adds_only_the_native_input_parser(self):
        absent = self.directory / 'no-such-target'
        claim_stub = types.SimpleNamespace(discover=lambda controller: {},
                                           projection_helper=mock.Mock(side_effect=AssertionError('loaded eagerly')))
        with mock.patch.object(entry, 'code_pins_v1', side_effect=AssertionError('code pins read')), \
                mock.patch.object(entry, 'observation_owner_v1', side_effect=AssertionError('observation read')):
            owners = entry.owners_for_scope_v1(entry.SCOPE_HEALTH_ONLY, claim=claim_stub, template='T',
                                               target=absent, producer_root=self.directory)
        self.assertEqual(set(vars(owners)), {'claim', 'source_template', 'load_runner', 'context', 'native_inputs'})
        claim_stub.projection_helper.assert_not_called()
        native = entry.owners_for_scope_v1(entry.SCOPE_HEALTH_ONLY, claim=claim, template='T', target=absent,
                                           producer_root=self.directory).native_inputs()
        self.assertTrue(callable(native.parse_exact_usage_v1) and callable(native.codex_window_v2))

    # ---- main(): pre-journal and pre-spawn refusals

    def _main(self, arguments, admit):
        journal = self.directory / 'main-journal.jsonl'
        base = ['--target', str(self.directory / 'absent-target'), '--producer-root', str(self.directory / 'p'),
                '--controller', 'c', '--operation', HEALTH_OP, '--operator-objects', str(self.directory / 'operator'),
                '--journal', str(journal)]
        printed = []
        with mock.patch('builtins.print', side_effect=lambda text, **k: printed.append(json.loads(text))):
            code = entry.main(base + list(arguments), admit=admit)
        records = [json.loads(line) for line in journal.read_text().splitlines()] if journal.exists() else None
        return code, printed, records

    @unittest.skipUnless(WINDOWS, 'the driver refuses before any journal on other platforms')
    def test_main_refuses_before_the_journal_without_a_decision_or_with_the_full_acknowledgement(self):
        decision = self.directory / 'decision.json'
        decision.write_bytes(_health_decision())
        never = mock.Mock(side_effect=AssertionError('admission reached'))
        for arguments, reason in (
                (['--scope', 'health-only'], 'HEALTH_TURN_DECISION_ABSENT'),
                (['--scope', 'health-only', '--health-turn-decision', str(decision),
                  '--acknowledge-unadopted-model-turn-authority'], 'HEALTH_ONLY_SCOPE_REFUSES_FULL_ACKNOWLEDGEMENT'),
                (['--scope', 'stage-a-only', '--health-turn-decision', str(decision)],
                 'HEALTH_TURN_DECISION_OUTSIDE_HEALTH_ONLY_SCOPE'),
                (['--scope', 'full', '--acknowledge-unadopted-model-turn-authority', '--health-turn-decision',
                  str(decision)], 'HEALTH_TURN_DECISION_OUTSIDE_HEALTH_ONLY_SCOPE')):
            with self.subTest(reason=reason, arguments=arguments):
                code, printed, records = self._main(arguments, never)
                self.assertEqual(code, 2)
                self.assertEqual((printed[-1]['status'], printed[-1]['reason'], printed[-1]['launched']),
                                 ('REFUSED_BEFORE_JOURNAL', reason, False))
                self.assertIsNone(records)
        never.assert_not_called()

    @unittest.skipUnless(WINDOWS, 'the driver refuses before any journal on other platforms')
    def test_main_refuses_a_bad_decision_after_admission_and_before_any_owner_or_spawn(self):
        good = _health_decision()
        for label, raw, reason in (('operation', _health_decision(operation_id='op-other'),
                                    'HEALTH_TURN_DECISION_OPERATION_MISMATCH'),
                                   ('extra', _health_decision(extra=1), 'HEALTH_TURN_DECISION_SHAPE'),
                                   ('attempts', _health_decision(attempts=2), 'HEALTH_TURN_DECISION_SCOPE'),
                                   ('missing', None, 'HEALTH_TURN_DECISION_UNREADABLE')):
            with self.subTest(case=label):
                (self.directory / 'main-journal.jsonl').unlink(missing_ok=True)
                path = self.directory / ('decision-' + label + '.json')
                if raw is not None:
                    path.write_bytes(raw)
                operator = mock.Mock(side_effect=AssertionError('operator objects read'))
                with mock.patch.object(entry, 'OperatorObjectsV1', operator), \
                        mock.patch.object(entry.os, 'chdir', side_effect=AssertionError('chdir before the decision')):
                    code, printed, records = self._main(['--scope', 'health-only', '--health-turn-decision', str(path)],
                                                        lambda environ: _binding(60))
                operator.assert_not_called()
                final = records[-1]
                self.assertEqual(code, 2)
                self.assertEqual((final['status'], final['launched'], final['receipt_spent'], final['effects']),
                                 ('REFUSED_BEFORE_RUN', False, False, {}))
                self.assertTrue(final['reason'].startswith(reason), final['reason'])
                self.assertEqual(final['scope'], 'health-only')
                self.assertEqual(final['health_turn_decision_sha256'], _sha(raw) if raw is not None else None)
                self.assertNotIn('HEALTH_TURN_DECISION_VERIFIED', [r['kind'] for r in records])
        # Positive control: the exact decision is verified (digest journaled) and the run proceeds to the operator
        # directory check.
        (self.directory / 'main-journal.jsonl').unlink()
        path = self.directory / 'decision-good.json'
        path.write_bytes(good)
        code, printed, records = self._main(['--scope', 'health-only', '--health-turn-decision', str(path),
                                             '--operator-objects', str(self.directory / 'absent-operator')],
                                            lambda environ: _binding(60))
        verified = [r for r in records if r['kind'] == 'HEALTH_TURN_DECISION_VERIFIED']
        self.assertEqual([v['decision_sha256'] for v in verified], [_sha(good)])
        self.assertEqual(records[-1]['reason'], 'OPERATOR_DIRECTORY_ABSENT_OR_ALIASED')
        self.assertEqual(records[-1]['health_turn_decision_sha256'], _sha(good))

    # ---- the ONE turn over the REAL loop and strict ledger (offline stub)

    def _live(self, mode, binding=None, materialize='eager'):
        """Startup as the launcher drives it, with the health observer installed before the first request.

        `health_0174*` modes run the ledger under the 0.174 observation grammar the launcher selects (the grammar
        whose terminal-health handoff carries the compaction veto); every other mode keeps the legacy grammar."""
        source = _load('_nhe_health_source_' + mode, OR_SOURCE_TEMPLATE)
        transport = _load('_nhe_health_loop_' + mode, PROSPECTIVE / 'owned_stdio_loop.py')
        # The rollout lives under <home>/sessions, as the launcher admits it; eager: present before startup; lazy:
        # created by the stub at turn/start (Codex 0.175.0); never: not created.
        home = self.directory / 'home'
        (home / 'sessions').mkdir(parents=True)
        self.rollout = home / 'sessions' / ('rollout-stub-' + THREAD + '.jsonl')
        if materialize == 'eager':
            self.rollout.write_bytes(b'')
        else:
            (self.directory / 'rollout-materialize').write_text(materialize)
        process = subprocess.Popen([sys.executable, '-I', '-B', str(STUB), mode, str(self.directory),
                                    str(self.rollout)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        grammar = ({'observation_profile': source.OWNED_STDIO_OBSERVATION_0174}
                   if mode.startswith('health_0174') else {})
        loop = transport.OwnedStdioLoop(process, source, emit=lambda event: None, mode='strict', **grammar)

        def close():
            try:
                loop.close(time.monotonic() + 5)
            except Exception:
                pass
            if process.poll() is None:
                process.kill()  # Only the stub child this test started.
            process.wait(5)
        self.addCleanup(close)
        observer = entry.HealthOnlyObserverV1()
        observer.install(types.SimpleNamespace(loop=loop))
        deadline = time.monotonic() + 10
        loop.call('initialize', {}, deadline)
        loop.notify('initialized', {}, deadline)
        start = {'cwd': str(self.directory), 'experimentalRawEvents': True}
        loop.call('thread/start', start, deadline)
        loop.call('thread/read', {'threadId': THREAD, 'includeTurns': False}, deadline)
        facts = loop.live_acquisition_facts_v1()
        runner = self._entry(binding=binding)
        runner._observer = observer
        runner._native_inputs = claim.projection_helper().native_inputs_module_v1()
        # As _health_preflight records it: the launcher's own namespace check, its chain owner and the grant's home.
        runner._source_check = (_load('_nhe_health_launcher_' + mode, PROSPECTIVE / 'owned_stdio_or_start.py'), claim,
                                home)
        return types.SimpleNamespace(loop=loop, observer=observer, facts=facts, runner=runner, close=close,
                                     producer=types.SimpleNamespace(loop=loop), source=source)

    def _count(self, name):
        path = self.directory / name
        return len(path.read_text().splitlines()) if path.exists() else 0

    def _received(self, method):
        path = self.directory / 'received.log'
        return path.read_text().splitlines().count(method) if path.exists() else 0

    def _final(self, live, status, *, interrupted=False):
        live.close()
        return live.runner._health_only_final(status, {'disposition': 'WORKER_EXIT_OBSERVED'}, interrupted)

    def _assert_full_route_not_exercised(self, final):
        self.assertIs(final['full_route_exercised'], False)
        for field in ('preparation', 'requester', 'reservation', 'native_lease', 'ready_publication', 'consumer',
                      'rotation'):
            self.assertEqual(final[field], 'NOT_EXERCISED', field)
        self.assertEqual(final['full_scope_steps_entered'], [])
        self.assertEqual(set(self.journal.effects) - {'STAGE_A_STARTUP', 'HEALTH_TURN_START'}, set())

    def test_one_tool_free_turn_is_witnessed_with_exact_usage_window_and_quiescence(self):
        live = self._live('normal')
        params = entry.health_turn_params_v1(live.facts)
        self.assertEqual(set(params), {'model', 'threadId', 'input'})
        self.assertEqual((params['model'], params['threadId']), ('stub-model', THREAD))
        live.runner._health_turn(live.producer, live.facts, params)
        witness = live.runner._health['witness']
        self.assertEqual((witness['thread_id'], witness['turn_id']), (THREAD, 'turn-stub-1'))
        self.assertEqual(witness['usage'], STUB_USAGE)
        self.assertEqual((witness['model_context_window'], witness['used_tokens']), (272000, 75))
        self.assertEqual(witness['quiescence'], {'thread_id': THREAD, 'turn_id': 'turn-stub-1'})
        self.assertEqual(witness['source_path'], live.facts['source_path'])
        self.assertEqual((witness['tool_calls_observed'], witness['server_requests_observed']), (0, 0))
        revisions = witness['stream_revisions']
        self.assertLess(revisions['rawResponse/completed'], revisions['thread/tokenUsage/updated'])
        self.assertLess(revisions['thread/tokenUsage/updated'], revisions['turn/completed'])
        self.assertEqual(self.journal.effects['HEALTH_TURN_START']['state'], 'CONFIRMED')
        self.assertNotIn('reconciled', self.journal.effects['HEALTH_TURN_START'])
        self.assertIn('HEALTH_TURN_WITNESSED', [e['kind'] for e in self.journal.events])
        # Exactly one attempt: a second turn/start is refused at the ledger send site and never reaches the child.
        with self.assertRaisesRegex(live.source.QuiescenceRefusal, 'HEALTH_ONLY_SCOPE_REFUSES_REQUEST:turn/start'):
            live.loop.call('turn/start', params, time.monotonic() + 5)
        with self.assertRaisesRegex(entry.EntryStop, 'EFFECT_ALREADY_RECORDED:HEALTH_TURN_START'):
            live.runner._health_turn(live.producer, live.facts, params)
        time.sleep(0.3)
        self.assertEqual((self._count('turn-start.count'), self._received('turn/start')), (1, 1))
        final = self._final(live, entry.HEALTH_ONLY_COMPLETED)
        # Refused second request: never a clean completion.
        self.assertEqual(final['status'], 'HEALTH_ONLY_OUT_OF_SCOPE_ATTEMPT_REFUSED')
        self.assertEqual(final['health_turn_classification'], 'HEALTH_TURN_WITNESSED')

    def test_clean_turn_final_is_health_only_and_names_what_was_not_exercised(self):
        live = self._live('normal')
        live.runner._health_turn(live.producer, live.facts, entry.health_turn_params_v1(live.facts))
        final = self._final(live, entry.HEALTH_ONLY_COMPLETED)
        self.assertEqual(final['status'], 'HEALTH_ONLY_COMPLETED')
        self.assertNotEqual(final['status'], 'COMPLETED_ONE_BOUNDED_ENTRY')
        self.assertEqual((final['scope'], final['operation_kind']), ('health-only', 'HEALTH_ONLY_ONE_TOOL_FREE_TURN'))
        self.assertEqual(final['health_turn_classification'], 'HEALTH_TURN_WITNESSED')
        self.assertIs(final['turn_observed'], True)
        self.assertEqual(final['usage'], STUB_USAGE)
        self.assertEqual(final['window']['model_context_window'], 272000)
        self.assertEqual((final['tool_calls_observed'], final['server_requests_observed']), (0, 0))
        self.assertEqual(final['health_turn_decision_sha256'], _sha(_health_decision()))
        turn = final['health_turn']
        self.assertEqual((turn['dispatched'], turn['attempts'], turn['retries'], turn['effect_state']),
                         (True, 1, 0, 'CONFIRMED'))
        self.assertEqual(final['requests_by_method']['turn/start'], 1)
        self._assert_full_route_not_exercised(final)

    def _assert_witness_failed(self, live, stopped, *, tool_calls=0, server_requests=0):
        self.assertTrue(stopped.exception.unknown, stopped.exception.code)
        state = self.journal.effects['HEALTH_TURN_START']
        self.assertTrue(state['state'] == 'UNKNOWN' or state.get('reconciled') == 'UNKNOWN', state)
        self.assertEqual((live.observer.tool_calls_observed, live.observer.server_requests_observed),
                         (tool_calls, server_requests))
        time.sleep(0.3)
        self.assertEqual((self._count('turn-start.count'), self._received('turn/start')), (1, 1))  # Never retried.
        final = self._final(live, 'STOPPED_UNKNOWN')
        self.assertEqual(final['status'], 'HEALTH_ONLY_TURN_WITNESS_FAILED_OR_UNKNOWN')
        self.assertEqual(final['health_turn_classification'], 'HEALTH_TURN_WITNESS_FAILED_OR_UNKNOWN')
        self.assertIs(final['turn_observed'], False)
        self.assertIsNone(final['usage'])
        self.assertEqual((final['health_turn']['dispatched'], final['health_turn']['retries']), (True, 0))
        self.assertTrue(final['health_turn']['witness_failure'])
        self._assert_full_route_not_exercised(final)
        closed = self.journal.close(**final)
        self.assertIn('HEALTH_TURN_START', closed['unknown'])  # The join can never read this as a clean result.
        return final

    def test_tool_call_frame_is_a_failed_witness_never_success_or_clean_refusal(self):
        live = self._live('tool_item')
        with self.assertRaises(entry.EntryStop) as stopped:
            live.runner._health_turn(live.producer, live.facts, entry.health_turn_params_v1(live.facts))
        self.assertIn(stopped.exception.code, ('STRICT_LEDGER_FAILED_CLOSED:TOOLS_OR_UNKNOWN_ITEM_NOT_ADMITTED',
                                               'TURN_START_DELIVERED_REPLY_UNKNOWN'))
        self._assert_witness_failed(live, stopped, tool_calls=1)

    def test_approval_request_is_a_failed_witness(self):
        live = self._live('approval_request')
        with self.assertRaises(entry.EntryStop) as stopped:
            live.runner._health_turn(live.producer, live.facts, entry.health_turn_params_v1(live.facts))
        self._assert_witness_failed(live, stopped, server_requests=1)

    def test_missing_token_usage_is_unknown_without_retry(self):
        live = self._live('no_usage')
        with self.assertRaises(entry.EntryStop) as stopped:
            live.runner._health_turn(live.producer, live.facts, entry.health_turn_params_v1(live.facts))
        self.assertTrue(stopped.exception.code.startswith(
            'HEALTH_TURN_WITNESS_FAILED:EXACT_USAGE_OR_WINDOW_UNAVAILABLE'), stopped.exception.code)
        self.assertEqual(self.journal.effects['HEALTH_TURN_START']['state'], 'CONFIRMED')
        self.assertEqual(self.journal.effects['HEALTH_TURN_START']['reconciled'], 'UNKNOWN')
        self._assert_witness_failed(live, stopped)

    # ---- the existing nominated-health compaction veto (ledger native_observation_record_v1), 0.174 grammar

    HANDOFF_RECORDS = ['rawResponse/completed', 'thread/tokenUsage/updated', 'turn/completed']

    def test_0174_noncompacting_turn_passes_the_ledger_health_handoff_guard(self):
        live = self._live('health_0174')
        live.runner._health_turn(live.producer, live.facts, entry.health_turn_params_v1(live.facts))
        guard = live.runner._health['witness']['ledger_health_handoff']
        self.assertEqual((guard['method'], guard['grammar'], guard['records']),
                         ('native_observation_record_v1', live.source.OWNED_STDIO_OBSERVATION_0174,
                          self.HANDOFF_RECORDS))
        self.assertRegex(guard['terminal_record_sha256'], '^[0-9a-f]{64}$')
        digests = live.runner._health['observation_digests']
        self.assertEqual(sorted(digests), sorted(self.HANDOFF_RECORDS))
        final = self._final(live, entry.HEALTH_ONLY_COMPLETED)
        self.assertEqual(final['status'], 'HEALTH_ONLY_COMPLETED')
        self.assertEqual(final['health_turn']['observation_digests'], digests)
        self.assertIsNone(final['health_turn']['witness_refusal_code'])

    def test_lazy_rollout_materialized_by_the_turn_is_witnessed_with_its_size(self):
        live = self._live('normal', materialize='lazy')
        self.assertFalse(self.rollout.exists())  # Startup facts exist; the file does not (Codex 0.175.0).
        live.runner._health_turn(live.producer, live.facts, entry.health_turn_params_v1(live.facts))
        witness = live.runner._health['witness']
        self.assertIs(witness['source_materialized_after_turn'], True)
        self.assertEqual(witness['source_bytes_after_turn'], self.rollout.stat().st_size)
        self.assertGreater(witness['source_bytes_after_turn'], 0)
        final = self._final(live, entry.HEALTH_ONLY_COMPLETED)
        self.assertEqual(final['status'], 'HEALTH_ONLY_COMPLETED')
        self.assertIs(final['health_turn_witness']['source_materialized_after_turn'], True)

    def test_rollout_never_materialized_is_a_failed_witness_without_retry(self):
        live = self._live('normal', materialize='never')
        with self.assertRaises(entry.EntryStop) as stopped:
            live.runner._health_turn(live.producer, live.facts, entry.health_turn_params_v1(live.facts))
        self.assertEqual(stopped.exception.code, 'HEALTH_TURN_WITNESS_FAILED:SOURCE_NOT_MATERIALIZED_AFTER_TURN')
        self.assertEqual(self.journal.effects['HEALTH_TURN_START']['reconciled'], 'UNKNOWN')
        final = self._assert_witness_failed(live, stopped)
        self.assertEqual(final['health_turn']['witness_failure'],
                         'HEALTH_TURN_WITNESS_FAILED:SOURCE_NOT_MATERIALIZED_AFTER_TURN')

    def test_post_turn_check_absent_is_a_failed_witness(self):
        live = self._live('normal')
        live.runner._source_check = None  # _health_preflight never ran: never presumed materialized.
        with self.assertRaises(entry.EntryStop) as stopped:
            live.runner._health_turn(live.producer, live.facts, entry.health_turn_params_v1(live.facts))
        self.assertEqual(stopped.exception.code, 'HEALTH_TURN_WITNESS_FAILED:SOURCE_NOT_MATERIALIZED_AFTER_TURN')
        self._assert_witness_failed(live, stopped)

    def _assert_compaction_vetoed(self, mode):
        live = self._live(mode)
        with self.assertRaises(entry.EntryStop) as stopped:
            live.runner._health_turn(live.producer, live.facts, entry.health_turn_params_v1(live.facts))
        self.assertIn('OBSERVATION_0174_COMPACTION_DURING_HEALTH', stopped.exception.code)
        # The ledger admitted the frames and completed the turn: only the existing handoff guard refused it.
        self.assertEqual(live.observer.tool_calls_observed, 0)
        self.assertEqual(live.loop.ledger._last_completed, 'turn-stub-1')
        self.assertEqual(live.runner._health['witness_refusal_code'], 'OBSERVATION_0174_COMPACTION_DURING_HEALTH')
        self.assertEqual(self.journal.effects['HEALTH_TURN_START']['reconciled'], 'UNKNOWN')
        final = self._assert_witness_failed(live, stopped)
        self.assertEqual(final['health_turn']['witness_refusal_code'], 'OBSERVATION_0174_COMPACTION_DURING_HEALTH')
        digests = final['health_turn']['observation_digests']
        self.assertEqual(sorted(digests), sorted(self.HANDOFF_RECORDS))  # Actual raw/terminal frames, for identity.
        self.assertTrue(all(len(value) == 64 for value in digests.values()), digests)
        return final

    def test_0174_raw_only_compaction_is_vetoed_as_a_failed_witness(self):
        self._assert_compaction_vetoed('health_0174_raw_compaction')

    def test_0174_terminal_summary_compaction_is_vetoed_as_a_failed_witness(self):
        self._assert_compaction_vetoed('health_0174_summary_compaction')

    def test_turn_timeout_is_bounded_by_the_original_owner_deadline(self):
        # Work deadline = owner deadline - CLEANUP_RESERVE_SECONDS = now + 1.5 s, far below HEALTH_TURN_SECONDS.
        binding = {'deadline_monotonic_ns': int((time.monotonic() + entry.CLEANUP_RESERVE_SECONDS + 1.5) * 1e9)}
        live = self._live('silent_turn', binding)
        self.assertGreater(entry.HEALTH_TURN_SECONDS, 10)
        started = time.monotonic()
        with self.assertRaises(entry.EntryStop) as stopped:
            live.runner._health_turn(live.producer, live.facts, entry.health_turn_params_v1(live.facts))
        elapsed = time.monotonic() - started
        self.assertEqual(stopped.exception.code, 'TURN_START_DELIVERED_REPLY_UNKNOWN')
        self.assertLess(elapsed, 4.0)
        self.assertLessEqual(time.monotonic(), live.runner._work_deadline + 1.0)
        self.assertEqual(self.journal.effects['HEALTH_TURN_START']['state'], 'UNKNOWN')
        self._assert_witness_failed(live, stopped)

    def test_no_turn_is_dispatched_after_the_owner_deadline_or_without_exact_usage(self):
        binding = {'deadline_monotonic_ns': int((time.monotonic() + entry.CLEANUP_RESERVE_SECONDS - 1) * 1e9)}
        live = self._live('normal', binding)
        with self.assertRaisesRegex(entry.EntryStop, 'OWNER_DEADLINE_RESERVE_REACHED'):
            live.runner._health_turn(live.producer, live.facts, entry.health_turn_params_v1(live.facts))
        self.assertNotIn('HEALTH_TURN_START', self.journal.effects)
        for facts, code in ((dict(live.facts, thread_start={'cwd': 'x'}), 'HEALTH_TURN_EXACT_USAGE_UNAVAILABLE'),
                            (dict(live.facts, effective_config={}), 'HEALTH_TURN_MODEL_UNOBSERVED')):
            with self.subTest(code=code):
                with self.assertRaisesRegex(entry.EntryStop, code) as refused:
                    entry.health_turn_params_v1(facts)
                self.assertFalse(refused.exception.unknown)
        time.sleep(0.3)
        self.assertEqual(self._received('turn/start'), 0)
        final = self._final(live, 'REFUSED')
        self.assertEqual(final['status'], 'HEALTH_ONLY_REFUSED_BEFORE_TURN_DISPATCH')
        self.assertEqual(final['health_turn_classification'], 'HEALTH_TURN_NOT_DISPATCHED')
        self.assertEqual((final['health_turn']['dispatched'], final['health_turn']['attempts']), (False, 0))
        self._assert_full_route_not_exercised(final)


@unittest.skipUnless(WINDOWS, 'the real launcher, claim process identity and the outside owner are Windows-only')
class HealthOnlyRunControls(unittest.TestCase):
    """--scope health-only end to end: REAL launcher copy, producer, loop and strict ledger with the 0.174 grammar the
    launcher selects, offline stub child, the harness as the DIRECT child of the REAL outside owner."""

    _run = StageAOnlyRunControls._run
    _assert_joined = StageAOnlyRunControls._assert_joined
    _assert_observed = StageAOnlyRunControls._assert_observed

    def test_health_happy_path_one_witnessed_turn_and_no_full_route(self):
        value = self._run('health')
        final = value['final']
        self.assertEqual(final['status'], 'HEALTH_ONLY_COMPLETED', final)
        self.assertEqual((final['scope'], final['health_turn_classification']), ('health-only', 'HEALTH_TURN_WITNESSED'))
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'CONFIRMED', 'HEALTH_TURN_START': 'CONFIRMED'})
        self.assertEqual((final['unknown'], final['reconciled']), ([], {}))
        self.assertEqual(final['health_turn_decision_sha256'], value['decision_sha256'])
        self.assertEqual(final['usage'], STUB_USAGE)
        self.assertEqual(final['window']['model_context_window'], 272000)
        self.assertEqual((final['tool_calls_observed'], final['server_requests_observed']), (0, 0))
        self.assertIs(final['full_route_exercised'], False)
        for field in ('preparation', 'requester', 'reservation', 'native_lease', 'ready_publication', 'consumer',
                      'rotation'):
            self.assertEqual(final[field], 'NOT_EXERCISED', field)
        self.assertEqual(final['health_turn']['release_admission']['purpose'], 'health')
        self.assertIs(final['admission']['source_materialized_at_startup'], True)
        self.assertIs(final['health_turn_witness']['source_materialized_after_turn'], True)
        guard = final['health_turn_witness']['ledger_health_handoff']  # Applied under the launcher's 0.174 grammar.
        self.assertEqual((guard['method'], guard['grammar']),
                         ('native_observation_record_v1', 'codex-app-server-0.174.0-windows-owned-stdio-v1'))
        # One process, one startup, one thread, one turn: no resume, no second thread/start, no consumer launch.
        self.assertEqual(value['received'], ['initialize', 'initialized', 'config/read', 'thread/start', 'thread/read',
                                             'turn/start', 'thread/read'])
        self.assertEqual((value['prechecks'], value['launches'], value['turn_start_count']), (1, 1, 1))
        admission = final['admission']
        self.assertEqual((admission['present'], admission['stage']), (True, 'ADMITTED'))
        self.assertRegex(admission['sha256'], '^[0-9a-f]{64}$')
        self.assertEqual(value['admission']['selection_sha256'], admission['selection_sha256'])
        self.assertEqual(final['requests_admitted'], value['received'])
        self.assertEqual(value['operator_files'], ['driver-identity.json', 'startup-facts.json'])
        self.assertEqual(value['repo_files'], [])  # No preparation/reservation/READY refs or objects were written.
        kinds = [r['kind'] for r in value['records']]
        for absent in ('MODEL_TURN_AUTHORITY_VERIFIED', 'WINDOW_ISSUED', 'AWAIT_SEPARATE_CLAIM_CLI',
                       'PREPARATION_CLOSED', 'CLAIM_CONSUMER_OBSERVED', 'LIVE_CAPTURE_SEALED'):
            self.assertNotIn(absent, kinds)
        self.assertIn('HEALTH_TURN_WITNESSED', kinds)
        self.assertFalse(value['secret_in_journal'] or value['secret_in_facts'])
        self._assert_observed(final['retirement'])
        # The join recognizes HEALTH_ONLY_COMPLETED for the unprofiled health driver. A clean retired
        # health witness proceeds without reconciliation; the full route remains unexercised as asserted above.
        self._assert_joined(value, forced=False, result='RESULT_PRESENT_RETIRED')

    def test_health_lazy_rollout_is_admitted_then_materialized_by_the_turn(self):
        value = self._run('health_lazy')
        final = value['final']
        self.assertEqual(final['status'], 'HEALTH_ONLY_COMPLETED', final)
        self.assertEqual(final['effects'], {'STAGE_A_STARTUP': 'CONFIRMED', 'HEALTH_TURN_START': 'CONFIRMED'})
        self.assertIs(value['facts']['source_materialized_at_startup'], False)
        self.assertIs(value['admission']['source_materialized_at_startup'], False)
        self.assertIs(final['admission']['source_materialized_at_startup'], False)
        witness = final['health_turn_witness']
        self.assertIs(witness['source_materialized_after_turn'], True)
        self.assertEqual(witness['source_bytes_after_turn'], value['rollout_bytes'])
        self.assertGreater(value['rollout_bytes'], 0)
        self.assertEqual((value['prechecks'], value['launches'], value['turn_start_count']), (1, 1, 1))
        self._assert_observed(final['retirement'])
        self._assert_joined(value, forced=False, result='RESULT_PRESENT_RETIRED')

    def test_health_rollout_never_materialized_is_a_failed_witness_without_retry(self):
        value = self._run('health_never')
        final = value['final']
        self.assertEqual(final['status'], 'HEALTH_ONLY_TURN_WITNESS_FAILED_OR_UNKNOWN', final)
        self.assertEqual(final['health_turn_classification'], 'HEALTH_TURN_WITNESS_FAILED_OR_UNKNOWN')
        self.assertEqual(final['health_turn']['witness_failure'],
                         'HEALTH_TURN_WITNESS_FAILED:SOURCE_NOT_MATERIALIZED_AFTER_TURN')
        self.assertEqual((final['health_turn']['dispatched'], final['health_turn']['retries']), (True, 0))
        self.assertIn('HEALTH_TURN_START', final['unknown'])
        self.assertIs(value['facts']['source_materialized_at_startup'], False)
        self.assertIsNone(value['rollout_bytes'])
        self.assertEqual((value['turn_start_count'], value['received'].count('turn/start')), (1, 1))
        self._assert_joined(value, forced=False, result='RESULT_UNKNOWN_EFFECTS_RETIRED')

    def test_health_config_refusal_dispatches_no_thread_or_turn(self):
        value = self._run('health_config_refused')
        StageAOnlyRunControls._assert_admission_refused(
            self, value, 'PRE_THREAD_CONFIG_REFUSED', 'ATTEMPT_CONSUMED_PRE_THREAD_CONFIG_REFUSED',
            'NATIVE_RUNTIME_INTEGRATIONS_ENABLED_OR_UNKNOWN', server=True, scope='health-only')
        self.assertEqual(value['received'], ['initialize', 'initialized', 'config/read'])
        self.assertIs(value['final']['full_route_exercised'], False)

    def test_health_tool_call_is_a_failed_witness_with_unknown_effect(self):
        value = self._run('health_tool')
        final = value['final']
        self.assertEqual(final['status'], 'HEALTH_ONLY_TURN_WITNESS_FAILED_OR_UNKNOWN', final)
        self.assertEqual(final['health_turn_classification'], 'HEALTH_TURN_WITNESS_FAILED_OR_UNKNOWN')
        self.assertIn('HEALTH_TURN_START', final['unknown'])
        self.assertEqual(final['tool_calls_observed'], 1)
        self.assertIs(final['turn_observed'], False)
        self.assertEqual(value['turn_start_count'], 1)
        self.assertEqual(value['received'].count('turn/start'), 1)
        self.assertIs(final['full_route_exercised'], False)
        self.assertEqual(value['repo_files'], [])
        self._assert_joined(value, forced=False, result='RESULT_UNKNOWN_EFFECTS_RETIRED')


# ------------------------------------------------------- D7: the driver under the outside owner


class _OldPin:
    """Pre-R2 custody double: a failed OS close cleared the stored handle, so a second close returns normally."""

    def __init__(self):
        self.calls, self.path = 0, 'fixture-old-pin'

    def close(self):
        self.calls += 1
        if self.calls == 1:
            raise OSError('fixture: OS close failed')


class _CleanupUnresolved(Exception):
    """Shaped like the R2 CustodyCleanupError (duck-typed by its two attributes only)."""

    def __init__(self, primary, cleanup):
        super().__init__('fixture: custody cleanup unresolved')
        self.primary_error, self.cleanup_error = primary, cleanup


class _R2Pin:
    """R2 custody double: a failed close raises the cleanup error; any later use (a second close) refuses."""

    def __init__(self):
        self.calls, self.path = 0, 'fixture-r2-pin'

    def close(self):
        self.calls += 1
        if self.calls == 1:
            raise _CleanupUnresolved(OSError('fixture primary close failure'), OSError('fixture cleanup failure'))
        raise RuntimeError('fixture: R2 refuses any use after a failed close')


def _released_custody(test, holders=()):
    """A real launcher custody delegated to the driver, bound to a real producer with an EOF-ready pipe."""
    producer, loop, custody = StdioFinalizationControls._producer(test, release_write_end=True, delegate=True)
    producer.held = list(holders)
    return producer, loop, custody


class DriverContainmentRemovedControls(unittest.TestCase):
    """D7 item 1: the driver creates, joins and holds no Job, starts no guardian and terminates nothing per PID."""

    def test_no_job_guardian_or_per_pid_termination_code_remains(self):
        for name in ('FamilyCustodyV1', 'ContainmentGuardianV1', 'guardian_main', 'GUARDIAN_FLAG',
                     '_job_owner_module', '_RETAINED_JOB_HANDLES', 'containment_disposition_v1',
                     'GUARDIAN_EXIT_CODE', 'GUARDIAN_CUTOFF_SECONDS', '_JOB_MODULE_LOADED'):
            with self.subTest(name=name):
                self.assertFalse(hasattr(entry, name), name + ' is still defined')
        source = ENTRY.read_text(encoding='utf-8')
        for token in ('CreateJobObject', 'AssignProcessToJobObject', 'TerminateJobObject', 'TerminateProcess',
                      'QueryInformationJobObject', 'r0039-windows-job', 'TIGHTEN', 'DISARM', 'ESCALATE',
                      'guardian', 'Guardian', 'RETIRED_OBSERVED', 'FAMILY_RETIRED', 'containment'):
            with self.subTest(token=token):
                self.assertNotIn(token, source)
        code = entry.code_identity_v1()
        self.assertNotIn('windows_job_module', code)
        self.assertEqual(code['owner_binding_module']['sha256'], _sha(BINDING.read_bytes()))
        parameters = __import__('inspect').signature(entry.NativeHealthEntryV1).parameters
        self.assertNotIn('family', parameters)
        self.assertIn('binding', parameters)

    def test_adoption_only_holds_the_custody(self):
        delegated = []
        custody = types.SimpleNamespace(deadline=time.monotonic() + 30,
                                        delegate_finalization_v1=delegated.append)
        runner = entry.NativeHealthEntryV1(owners=None, operator=None, journal=None, binding=None,
                                           controller='c', operation='o', scope=entry.SCOPE_FULL,
                                           acknowledge_unadopted_model_turn_authority=True)
        source = entry.OrCustodySourceV1(types.SimpleNamespace(), runner._adopt_custody, 123.5)
        source.adopt_or_custody_v1(custody)
        self.assertEqual(delegated, ['HEALTH_DRIVER'])
        self.assertIs(runner._custody, custody)
        self.assertEqual(source.operation_deadline_v1, 123.5)


class OwnerAdmissionControls(unittest.TestCase):
    """D7 item 2: refusal before any effect unless the owner's operation binding is admitted."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='nhe-admit-', ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        (self.directory / 'operator').mkdir()

    def _main(self, admit, *, scope='stage-a-only', operator='operator', operation=E2E_OP):
        journal = self.directory / 'journal.jsonl'
        arguments = ['--target', str(self.directory / 'absent-target'), '--producer-root', str(self.directory / 'p'),
                     '--controller', 'c', '--operation', operation, '--operator-objects', str(self.directory / operator),
                     '--journal', str(journal), '--scope', scope]
        with contextlib.redirect_stdout(open(os.devnull, 'w')) as sink:
            self.addCleanup(sink.close)
            code = entry.main(arguments, admit=admit)
        records = [json.loads(line) for line in journal.read_text().splitlines()]
        return code, records

    @unittest.skipUnless(WINDOWS, 'the driver refuses before any journal on other platforms')
    def test_refusal_happens_before_any_effect(self):
        def refused(environ):
            raise _refusal('OWNER_OPERATION_ABSENT')
        operator = mock.Mock(side_effect=AssertionError('operator objects read before admission'))
        with mock.patch.object(entry, 'OperatorObjectsV1', operator), \
                mock.patch.object(entry.os, 'chdir', side_effect=AssertionError('chdir before admission')):
            code, records = self._main(refused)
        self.assertEqual(code, 2)
        operator.assert_not_called()
        final = records[-1]
        self.assertEqual([r['kind'] for r in records].count('FINAL'), 1)
        self.assertEqual((final['status'], final['reason'], final['launched'], final['effects']),
                         ('REFUSED_BEFORE_RUN', 'OWNER_OPERATION_ABSENT', False, {}))
        self.assertEqual((final['run_id'], final['operation_id']), (None, None))
        self.assertEqual((final['operation'], final['operation_sha256'], final['interrupted']), (None, None, False))
        self.assertNotIn('OWNER_OPERATION_ADMITTED', [r['kind'] for r in records])
        # A real admission refusal has null ids: the join can never bind it to an owner record.
        raw = (self.directory / 'journal.jsonl').read_bytes()
        self.assertEqual(join_module.classify_journal(raw, None, E2E_RUN, E2E_OP)['classification'], 'RECORD_INVALID')

    @unittest.skipUnless(WINDOWS, 'the driver refuses before any journal on other platforms')
    def test_operation_argument_must_equal_the_binding(self):
        operator = mock.Mock(side_effect=AssertionError('operator objects read after a mismatch'))
        with mock.patch.object(entry, 'OperatorObjectsV1', operator), \
                mock.patch.object(entry.os, 'chdir', side_effect=AssertionError('chdir after a mismatch')):
            code, records = self._main(lambda environ: _binding(60), operation='op-other')
        self.assertEqual(code, 2)
        operator.assert_not_called()
        final = records[-1]
        self.assertEqual((final['status'], final['reason']), ('REFUSED_BEFORE_RUN', 'OWNER_OPERATION_ARGUMENT_MISMATCH'))
        self.assertEqual((final['run_id'], final['operation_id'], final['operation']), (None, None, None))
        self.assertNotIn('OWNER_OPERATION_ADMITTED', [r['kind'] for r in records])
        # Positive control: the same binding with the matching --operation is admitted.
        (self.directory / 'journal.jsonl').unlink()
        code, records = self._main(lambda environ: _binding(60), operator='absent-operator')
        self.assertIn('OWNER_OPERATION_ADMITTED', [r['kind'] for r in records])
        self.assertEqual(records[-1]['reason'], 'OPERATOR_DIRECTORY_ABSENT_OR_ALIASED')

    @unittest.skipUnless(WINDOWS, 'the driver refuses before any journal on other platforms')
    def test_every_refusal_code_is_kept(self):
        for code_name in ('OWNER_OPERATION_ABSENT', 'OWNER_OPERATION_NOT_CANONICAL', 'OWNER_OPERATION_SCHEMA',
                          'OWNER_OPERATION_EXPIRED', 'OWNER_OPERATION_NOT_IN_JOB', 'OWNER_OPERATION_PARENT_MISMATCH'):
            with self.subTest(code=code_name):
                (self.directory / 'journal.jsonl').unlink(missing_ok=True)

                def refused(environ, code_name=code_name):
                    raise _refusal(code_name)
                code, records = self._main(refused)
                self.assertEqual((code, records[-1]['reason']), (2, code_name))

    @unittest.skipUnless(WINDOWS, 'the driver refuses before any journal on other platforms')
    def test_admission_reads_the_process_environment_and_binds_final(self):
        seen, binding = [], _binding(60)

        def admit(environ):
            seen.append(environ)
            return binding
        code, records = self._main(admit, operator='absent-operator')
        self.assertIs(seen[0], os.environ)
        admitted = [r for r in records if r['kind'] == 'OWNER_OPERATION_ADMITTED']
        self.assertEqual(len(admitted), 1)
        self.assertEqual(admitted[0]['operation'], binding)
        final = records[-1]
        self.assertEqual((final['status'], final['reason']), ('REFUSED_BEFORE_RUN', 'OPERATOR_DIRECTORY_ABSENT_OR_ALIASED'))
        self.assertEqual((final['run_id'], final['operation_id']), (binding['run_id'], binding['operation_id']))
        self.assertEqual(final['operation'], binding)
        canonical = entry.owner_binding_module_v1().canonical_v1(binding)
        self.assertEqual(final['operation_sha256'], _sha(canonical.encode('ascii')))
        self.assertEqual((final['unknown'], final['interrupted']), ([], False))
        self.assertEqual(final['retirement'], {'scope': 'DRIVER_OBSERVED', 'disposition': 'INCOMPLETE',
                                               'reasons': ['NOTHING_LAUNCHED']})

    @unittest.skipUnless(WINDOWS, 'the driver refuses before any journal on other platforms')
    def test_default_admission_is_the_owner_binding_module_and_refuses_outside_an_owner(self):
        journal = self.directory / 'journal.jsonl'
        base = [sys.executable, '-B', str(ENTRY), '--target', str(self.directory / 'absent-target'),
                '--producer-root', str(self.directory / 'p'), '--controller', 'c', '--operation', 'o',
                '--operator-objects', str(self.directory / 'operator'), '--scope', 'stage-a-only']
        environment = {k: v for k, v in os.environ.items() if k.upper() != OPERATION_ENV}
        forged = dict(_binding(60), owner_pid=4, owner_creation_filetime=1)  # Not this driver's parent.
        for label, env, expected in (
                ('absent', environment, {'OWNER_OPERATION_ABSENT'}),
                ('forged', dict(environment, **{OPERATION_ENV: _canonical_ascii(forged)}),
                 {'OWNER_OPERATION_PARENT_MISMATCH', 'OWNER_OPERATION_NOT_IN_JOB'})):
            with self.subTest(case=label):
                journal.unlink(missing_ok=True)
                result = subprocess.run(base + ['--journal', str(journal)], env=env, cwd=self.directory,
                                        capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode, 2, result.stderr[-2000:])
                records = [json.loads(line) for line in journal.read_text().splitlines()]
                self.assertIn(records[-1]['reason'], expected)
                self.assertEqual(records[-1]['status'], 'REFUSED_BEFORE_RUN')
                loaded = records[0]['code']['owner_binding_module']
                self.assertEqual((loaded['sha256'], loaded['executed']), (_sha(BINDING.read_bytes()), True))


class OwnerDeadlineControls(unittest.TestCase):
    """D7 item 3: every driver deadline is the owner deadline minus fixed reserves; never extended."""

    def _runner(self, binding, operator=None, journal=None, scope=entry.SCOPE_FULL):
        return entry.NativeHealthEntryV1(owners=None, operator=operator, journal=journal, binding=binding,
                                         controller='c', operation='o', scope=scope,
                                         acknowledge_unadopted_model_turn_authority=scope == entry.SCOPE_FULL)

    def test_deadlines_are_the_owner_deadline_minus_the_reserves(self):
        binding = _binding(60)
        runner = self._runner(binding)
        owner_deadline = binding['deadline_monotonic_ns'] / 1e9
        self.assertGreater(entry.CLEANUP_RESERVE_SECONDS, entry.FINAL_RESERVE_SECONDS)
        self.assertAlmostEqual(runner._final_deadline, owner_deadline - entry.FINAL_RESERVE_SECONDS, places=6)
        self.assertAlmostEqual(runner._work_deadline, owner_deadline - entry.CLEANUP_RESERVE_SECONDS, places=6)
        unbound = self._runner(None)
        self.assertEqual((unbound._final_deadline, unbound._work_deadline), (float('inf'), float('inf')))

    def test_operator_waits_never_outlive_the_owner_deadline(self):
        temporary = tempfile.TemporaryDirectory(prefix='nhe-deadline-', ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        directory = Path(temporary.name).resolve()
        operator = _Operator(directory, wait_seconds=30, poll=0.02)
        journal = entry.EffectJournalV1(directory / 'journal.jsonl')
        self.addCleanup(lambda: journal._stream.closed or journal._stream.close())
        runner = self._runner(_binding(entry.CLEANUP_RESERVE_SECONDS + 0.3), operator=operator, journal=journal)
        runner.owners = types.SimpleNamespace(load_runner=lambda: types.SimpleNamespace(OR_STAGE_A_GRANT_PIN=None))
        started = time.monotonic()
        with self.assertRaisesRegex(entry.EntryStop, 'OWNER_DEADLINE_RESERVE_REACHED'):
            runner._await_stage_a_selection()
        self.assertLess(time.monotonic() - started, 2.0)
        started = time.monotonic()
        with self.assertRaisesRegex(entry.EntryStop, 'OPERATOR_OBJECT_ABSENT'):
            operator.await_bytes('absent.json')
        self.assertLess(time.monotonic() - started, 2.0, 'the operator wait outlived the owner deadline')

    def test_the_launcher_sees_the_work_deadline(self):
        binding = _binding(60)
        runner = self._runner(binding)
        source = entry.OrCustodySourceV1(types.SimpleNamespace(), runner._adopt_custody, runner._work_deadline)
        self.assertEqual(source.operation_deadline_v1, runner._work_deadline)
        launcher = (PROSPECTIVE / 'owned_stdio_or_start.py').read_text(encoding='utf-8')
        self.assertIn("getattr(source, 'operation_deadline_v1', None)", launcher)

    def _custody(self, finalize):
        process = types.SimpleNamespace(pid=7, poll=lambda: 0, stdin=types.SimpleNamespace(closed=True),
                                        stdout=types.SimpleNamespace(closed=True))
        dead = types.SimpleNamespace(is_alive=lambda: False)
        loop = types.SimpleNamespace(_reader=dead, _writer=dead, eof_evidence_v1=lambda: dict(OWNER_EOF))
        return types.SimpleNamespace(spawn='ATTACHED', launch_sealed=True, process=process, loop=loop,
                                     request_stop_v1=lambda reason: None, finalize_v1=finalize,
                                     report_v1=lambda: {'pins_outstanding': []})

    def test_no_finalization_starts_after_the_final_deadline(self):
        finalize = mock.Mock(return_value={'pins_outstanding': []})
        runner = self._runner(_binding(entry.FINAL_RESERVE_SECONDS + 1, elapsed=2))
        runner._custody = self._custody(finalize)
        result = runner._retire_observed()
        finalize.assert_not_called()
        self.assertIn('CLOSE_NOT_STARTED_AFTER_DEADLINE', result['reasons'])
        self.assertEqual(result['disposition'], 'INCOMPLETE')
        legacy = self._runner(_binding(entry.FINAL_RESERVE_SECONDS + 1, elapsed=2))
        legacy._producer, legacy._close_error = types.SimpleNamespace(), TimeoutError('owned stdio worker did not stop')
        with mock.patch.object(entry, 'rejoin_pipes_v1', mock.Mock(side_effect=AssertionError('rejoin started'))), \
                mock.patch.object(entry, 'pipes_readback_v1', lambda subject: {'retired': False}):
            result = legacy._retire_observed()
        self.assertIn('CLOSE_NOT_STARTED_AFTER_DEADLINE', result['reasons'])

    def test_finalization_deadline_never_passes_the_final_deadline(self):
        finalize = mock.Mock(return_value={'pins_outstanding': []})
        runner = self._runner(_binding(entry.FINAL_RESERVE_SECONDS + 1))
        runner._custody = self._custody(finalize)
        runner._retire_observed()
        (deadline,), _options = finalize.call_args
        self.assertLessEqual(deadline, runner._final_deadline)


class DriverObservedRetirementControls(unittest.TestCase):
    """D7 item 4: FINAL reports only what the driver observed of the worker it spawned."""

    def _runner(self, binding=None, journal=None):
        return entry.NativeHealthEntryV1(owners=None, operator=None, journal=journal, binding=binding,
                                         controller='c', operation='o', scope=entry.SCOPE_FULL,
                                         acknowledge_unadopted_model_turn_authority=True)

    def _custody(self, *, eof=True, sealed=True, pins=(), spawn='ATTACHED'):
        process = types.SimpleNamespace(pid=7, poll=lambda: 0, stdin=types.SimpleNamespace(closed=True),
                                        stdout=types.SimpleNamespace(closed=True))
        dead = types.SimpleNamespace(is_alive=lambda: False)
        evidence = dict(OWNER_EOF) if eof else dict(OWNER_EOF, eof_observed=False, eof_by_cutoff=False)
        loop = types.SimpleNamespace(_reader=dead, _writer=dead, eof_evidence_v1=lambda: evidence)
        return types.SimpleNamespace(spawn=spawn, launch_sealed=sealed, process=process, loop=loop,
                                     request_stop_v1=lambda reason: None,
                                     finalize_v1=lambda deadline: {'pins_outstanding': list(pins)},
                                     report_v1=lambda: {'pins_outstanding': list(pins)})

    def test_worker_exit_observed_rests_on_the_driver_s_own_evidence(self):
        runner = self._runner()
        runner._custody = self._custody()
        result = runner._retire_observed()
        self.assertEqual((result['scope'], result['disposition'], result['reasons']),
                         ('DRIVER_OBSERVED', 'WORKER_EXIT_OBSERVED', []))
        self.assertTrue(result['pipes']['retired'])

    def test_every_gap_is_incomplete_with_its_reason(self):
        cases = (('eof', dict(eof=False), None, 'WORKER_EXIT_NOT_OBSERVED'),
                 ('unsealed', dict(sealed=False), None, 'LAUNCH_NOT_SEALED'),
                 ('pins', dict(pins=[{'pin': 'p'}]), None, 'PINS_OUTSTANDING'),
                 ('nothing', dict(spawn='NOT_ADMITTED'), None, 'NO_WORKER_OBSERVED'),
                 ('close', {}, RuntimeError('fixture close failure'), 'CLOSE_FAILED'))
        for label, options, close_error, reason in cases:
            with self.subTest(case=label):
                runner = self._runner()
                runner._custody, runner._close_error = self._custody(**options), close_error
                result = runner._retire_observed()
                self.assertEqual(result['disposition'], 'INCOMPLETE', result)
                self.assertIn(reason, result['reasons'])
        runner = self._runner()
        self.assertIn('NO_WORKER_OBSERVED', runner._retire_observed()['reasons'])  # Neither custody nor producer.

    def test_final_carries_the_operation_identity_and_never_a_family_claim(self):
        temporary = tempfile.TemporaryDirectory(prefix='nhe-observed-', ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        directory = Path(temporary.name).resolve()
        binding = _binding(60)
        for bound in (binding, None):
            with self.subTest(bound=bound is not None):
                (directory / 'journal.jsonl').unlink(missing_ok=True)
                journal = entry.EffectJournalV1(directory / 'journal.jsonl')
                self.addCleanup(lambda journal=journal: journal._stream.closed or journal._stream.close())
                runner = self._runner(bound, journal)
                runner._custody = self._custody()

                def refused():
                    raise entry.EntryStop('FIXTURE_STOP')
                runner._run_stage_a = refused
                final = runner.run()
                text = (directory / 'journal.jsonl').read_text()
                for claim_text in ('RETIRED_OBSERVED', 'FAMILY_RETIRED', 'FAMILY_RETIREMENT', 'containment'):
                    self.assertNotIn(claim_text, text)
                self.assertEqual(final['retirement']['scope'], 'DRIVER_OBSERVED')
                self.assertIn(final['retirement']['disposition'], ('WORKER_EXIT_OBSERVED', 'INCOMPLETE'))
                self.assertNotIn('status', final['retirement'])
                expected = (binding['run_id'], binding['operation_id']) if bound else (None, None)
                self.assertEqual((final['run_id'], final['operation_id']), expected)
                # The full admitted binding and its canonical digest, so the join can bind FINAL to the owner.
                digest = _sha(_canonical_ascii(binding).encode('ascii')) if bound else None
                self.assertEqual((final['operation'], final['operation_sha256']), (bound, digest))
                self.assertEqual(json.loads(text.splitlines()[-1])['kind'], 'FINAL')


class InterruptCatchSiteControls(unittest.TestCase):
    """D7 item 7 (round-7 review findings 1 and 2): each interrupt is queued at its first catch, before any
    diagnostic write, so a later interrupt never displaces it; FINAL is attempted once, then the first is raised."""

    _directory = Round6CustodyInterruptAndCutoffControls._directory
    _finals = Round6CustodyInterruptAndCutoffControls._finals

    def _runner(self, scope, directory, binding=None):
        journal = entry.EffectJournalV1(directory / 'journal.jsonl')
        self.addCleanup(lambda: journal._stream.closed or journal._stream.close())
        return entry.NativeHealthEntryV1(owners=None, operator=None, journal=journal, binding=binding,
                                         controller='c', operation='o', scope=scope,
                                         acknowledge_unadopted_model_turn_authority=scope == entry.SCOPE_FULL)

    @staticmethod
    def _interrupt_write(journal, kind, fired):
        real = journal.event

        def event(name, **fields):
            if name == kind:
                raise fired
            return real(name, **fields)
        journal.event = event

    def test_observation_interrupt_precedes_the_failure_write_interrupt(self):
        directory = self._directory()
        runner = self._runner(entry.SCOPE_STAGE_A_ONLY, directory)
        observer = entry.StartupObserverV1()
        observer.host_before_producer = {'pid': 1}
        runner._observer = observer
        first, later = KeyboardInterrupt('fixture observation interrupt'), KeyboardInterrupt('fixture later')
        self._interrupt_write(runner.journal, 'STAGE_A_ONLY_OBSERVATION_FAILED', later)

        def refused():
            raise entry.EntryStop('FIXTURE_STOP')

        def observation(*arguments, **options):
            raise first
        runner._run_stage_a_inner = refused
        with mock.patch.object(entry, 'journal_observation_v1', observation):
            with self.assertRaises(KeyboardInterrupt) as raised:
                runner.run()
        self.assertIs(raised.exception, first)
        self.assertEqual(len(self._finals(directory)), 1)

    def _inner(self, directory, manager, *, body=None):
        grant = directory / 'grant.json'
        grant.write_bytes(_canonical({'profile': str(directory), 'operation': 'fixture'}))
        runner_module = types.SimpleNamespace(OR_STAGE_A_GRANT_PIN={'path': str(grant)},
                                              open_owned_or_stage_a_v1=lambda *a, **k: manager)
        runner = self._runner(entry.SCOPE_FULL, directory)
        runner.owners = types.SimpleNamespace(claim=types.SimpleNamespace(native_process_identity_v1=lambda pid: {}),
                                              load_runner=lambda: runner_module, context=lambda controller: {},
                                              source_template=types.SimpleNamespace())
        runner.operator = types.SimpleNamespace(wait_seconds=1, poll=0.01, publish_fact=lambda name, value: None)
        if body is not None:
            runner._after_startup = body
        return runner

    def test_close_interrupt_precedes_the_close_failed_write_interrupt(self):
        directory = self._directory()
        first, later = KeyboardInterrupt('fixture close interrupt'), KeyboardInterrupt('fixture write interrupt')

        class Manager:
            def __enter__(self):
                return types.SimpleNamespace(process_identity={}), {'thread_id': 't', 'source_path': 's'}

            def __exit__(self, *exc):
                raise first

        def body(*arguments):
            raise RuntimeError('fixture ordinary body failure')
        runner = self._inner(directory, Manager(), body=body)
        self._interrupt_write(runner.journal, 'STAGE_A_CLOSE_FAILED', later)
        with self.assertRaises(KeyboardInterrupt) as raised:
            runner.run()
        self.assertIs(raised.exception, first)
        self.assertEqual(len(self._finals(directory)), 1)

    def test_launcher_enter_interrupt_survives_a_failing_receipt_lookup(self):
        directory = self._directory()
        first = KeyboardInterrupt('fixture enter interrupt')

        class Manager:
            def __enter__(self):
                raise first

            def __exit__(self, *exc):
                return False

        class Receipt:
            calls = 0

            def exists(self):
                Receipt.calls += 1
                if Receipt.calls > 1:
                    raise OSError('fixture receipt lookup failure')
                return False
        runner = self._inner(directory, Manager())
        runner._stage_a_receipt = lambda runner_module: Receipt()
        with self.assertRaises(KeyboardInterrupt) as raised:
            runner.run()
        self.assertIs(raised.exception, first)
        self.assertEqual(len(self._finals(directory)), 1)

    def test_pre_close_poll_interrupt_is_queued(self):
        directory = self._directory()
        runner = self._runner(entry.SCOPE_STAGE_A_ONLY, directory)
        fired = KeyboardInterrupt('fixture poll interrupt')

        def poll():
            raise fired
        producer = types.SimpleNamespace(process=types.SimpleNamespace(poll=poll), loop=None)
        state = runner._pre_close_state(producer)
        self.assertIn('fixture poll interrupt', state['error'])
        self.assertEqual(runner._deferred, [fired])

    def test_custody_report_interrupt_is_queued_and_final_is_written(self):
        directory = self._directory()
        runner = self._runner(entry.SCOPE_FULL, directory)
        fired = KeyboardInterrupt('fixture report interrupt')

        def report():
            raise fired
        runner._custody = types.SimpleNamespace(spawn='NOT_ADMITTED', launch_sealed=True, report_v1=report,
                                                request_stop_v1=lambda reason: None,
                                                finalize_v1=lambda deadline: {'pins_outstanding': []})

        def refused():
            raise entry.EntryStop('FIXTURE_STOP')
        runner._run_stage_a = refused
        with self.assertRaises(KeyboardInterrupt) as raised:
            runner.run()
        self.assertIs(raised.exception, fired)
        self.assertEqual(len(self._finals(directory)), 1)

    def test_legacy_rejoin_queues_only_interrupts(self):
        directory = self._directory()
        runner = self._runner(entry.SCOPE_FULL, directory)
        runner._producer, runner._close_error = types.SimpleNamespace(), TimeoutError('owned stdio worker did not stop')
        with mock.patch.object(entry, 'rejoin_pipes_v1', mock.Mock(side_effect=RuntimeError('fixture rejoin'))), \
                mock.patch.object(entry, 'pipes_readback_v1', lambda subject: {'retired': False}):
            result = runner._retire_observed()
        self.assertEqual(runner._deferred, [])
        self.assertIn('fixture rejoin', result['pipes_rejoined']['shutdown_error'])

    def test_a_deferred_interrupt_stops_a_completed_run(self):
        directory = self._directory()
        runner = self._runner(entry.SCOPE_FULL, directory)
        fired = KeyboardInterrupt('fixture deferred interrupt')
        self._interrupt_write(runner.journal, 'FIXTURE_EVENT', fired)
        runner._run_stage_a = lambda: runner.journal.event_safely('FIXTURE_EVENT')
        with self.assertRaises(KeyboardInterrupt) as raised:
            runner.run()
        self.assertIs(raised.exception, fired)
        final = self._finals(directory)[-1]
        self.assertEqual((final['status'], final['interrupted']), ('STOPPED_UNKNOWN', True))

    @unittest.skipUnless(WINDOWS, 'the driver refuses before any journal on other platforms')
    def test_setup_output_failure_never_replaces_a_pending_interrupt(self):
        directory = self._directory()
        (directory / 'operator').mkdir()
        fired = KeyboardInterrupt('fixture setup interrupt')

        def operator(*arguments, **options):
            raise fired
        arguments = ['--target', str(directory / 'absent'), '--producer-root', str(directory / 'p'),
                     '--controller', 'c', '--operation', E2E_OP, '--operator-objects', str(directory / 'operator'),
                     '--journal', str(directory / 'journal.jsonl'), '--scope', 'stage-a-only']
        with mock.patch.object(entry, 'OperatorObjectsV1', operator), \
                mock.patch.object(entry, 'print', mock.Mock(side_effect=OSError('fixture stdout failure')),
                                  create=True):
            with self.assertRaises(KeyboardInterrupt) as raised:
                entry.main(arguments, admit=lambda environ: _binding(60))
        self.assertIs(raised.exception, fired)
        self.assertEqual(len(self._finals(directory)), 1)
        # The setup interrupt is recorded in FINAL, so the join classes it as unknown effects, never completion.
        final = self._finals(directory)[-1]
        self.assertEqual((final['status'], final['interrupted']), ('REFUSED_BEFORE_RUN', True))
        self.assertEqual((final['operation_id'], final['operation']['operation_id']), (E2E_OP, E2E_OP))


@unittest.skipUnless(WINDOWS, 'the launcher custody is Windows-only')
class PinReleaseNoRetryControls(unittest.TestCase):
    """D7 item 6: a failed or interrupted pin close is never retried; the pin stays outstanding, custody stays
    unreleased and the close error is reported, under the old custody files and under R2 alike."""

    _launcher = StdioFinalizationControls._launcher

    def _finish_and_finalize(self, pin):
        producer, loop, custody = _released_custody(self, [pin])
        with self.assertRaises(BaseException):
            producer.finish()
        producer.finish()                       # A second finish attempts no further close of that pin.
        evidence = custody.finalize_v1(time.monotonic() + 0.5)
        return producer, custody, evidence

    def test_old_custody_a_second_close_would_succeed_but_is_never_called(self):
        pin = _OldPin()
        producer, custody, evidence = self._finish_and_finalize(pin)
        self.assertEqual(pin.calls, 1, 'the failed pin close was retried')
        self.assertEqual(len(evidence['pins_outstanding']), 1, evidence)
        self.assertIn('fixture: OS close failed', json.dumps(evidence['pins_outstanding']))
        self.assertNotEqual(custody.state, 'RELEASED')
        self.assertEqual(len(custody.report_v1()['pins_outstanding']), 1)
        self.assertNotEqual(custody.report_v1()['state'], 'RELEASED')

    def test_r2_custody_reports_outstanding_and_surfaces_the_close_error(self):
        pin = _R2Pin()
        producer, custody, evidence = self._finish_and_finalize(pin)
        self.assertEqual(pin.calls, 1, 'a refused second use was attempted')
        outstanding = evidence['pins_outstanding']
        self.assertEqual(len(outstanding), 1, evidence)
        error = outstanding[0]['close_error']
        self.assertIs(error['cleanup_unresolved'], True)
        self.assertIn('fixture primary close failure', error['primary_error'])
        self.assertIn('fixture cleanup failure', error['cleanup_error'])
        self.assertNotEqual(custody.state, 'RELEASED')

    def test_the_cleanup_error_is_recognised_by_duck_typing_only(self):
        helper = _load('_nhe_pin_duck_helper', HELPER)
        self.assertTrue(helper.custody_cleanup_unresolved_v1(_CleanupUnresolved(OSError('a'), OSError('b'))))
        self.assertFalse(helper.custody_cleanup_unresolved_v1(OSError('plain')))
        self.assertFalse(helper.custody_cleanup_unresolved_v1(FileNotFoundError('absent')))

    def test_an_interrupted_pin_close_is_not_retried_and_the_interrupt_is_raised(self):
        class Interrupted:
            calls, path = 0, 'fixture-interrupted-pin'

            def close(self):
                Interrupted.calls += 1
                raise KeyboardInterrupt('fixture interrupt in pin close')
        producer, loop, custody = _released_custody(self, [Interrupted()])
        with self.assertRaises(KeyboardInterrupt):
            producer.finish()
        try:
            producer.finish()
        except KeyboardInterrupt:  # A retry would re-raise the fixture interrupt: a failure, not a runner abort.
            self.fail('the interrupted pin close was retried')
        evidence = custody.finalize_v1(time.monotonic() + 0.5)
        self.assertEqual(Interrupted.calls, 1)
        self.assertEqual(len(evidence['pins_outstanding']), 1)
        self.assertNotEqual(custody.state, 'RELEASED')

    def test_driver_final_reports_outstanding_pins_as_incomplete(self):
        pin = _OldPin()
        producer, loop, custody = _released_custody(self, [pin])
        with self.assertRaises(OSError):
            producer.finish()
        runner = entry.NativeHealthEntryV1(owners=None, operator=None, journal=None, binding=None,
                                           controller='c', operation='o', scope=entry.SCOPE_FULL,
                                           acknowledge_unadopted_model_turn_authority=True)
        runner._custody = custody
        result = runner._retire_observed()
        self.assertEqual(result['disposition'], 'INCOMPLETE')
        self.assertIn('PINS_OUTSTANDING', result['reasons'])
        self.assertEqual(pin.calls, 1)


ENTRY_LINGER_CLAIM = (
    'import subprocess, sys\n'
    'child = subprocess.Popen([sys.executable, "-B", "-c", "import time; time.sleep(60)"],\n'
    '                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n'
    'open(%r, "w").write(str(child.pid))\n'
    'raise RuntimeError("fixture setup failure after a descendant started")\n')
ENTRY_BLOCKED_CLAIM = 'import time\nopen(%r, "w").write("blocked")\ntime.sleep(600)\n'


@unittest.skipUnless(WINDOWS, 'the outside owner is Windows-only')
class OwnerDriverJoinControls(unittest.TestCase):
    """D7 end to end: owner -> product driver main() -> the join classifies from the driver journal."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='nhe-e2e-', ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        (self.directory / 'operator').mkdir()

    def _driver(self, target, operation=E2E_OP):
        return [sys.executable, '-B', str(ENTRY), '--target', str(target), '--producer-root',
                str(self.directory / 'no-producer'), '--controller', 'c', '--operation', operation,
                '--operator-objects', str(self.directory / 'operator'),
                '--journal', str(self.directory / 'journal.jsonl'), '--scope', 'stage-a-only']

    def _target(self, claim_source):
        scripts = self.directory / 'target/skills/implementaudit/scripts'
        scripts.mkdir(parents=True)
        (scripts / 'claim-run-rotation.py').write_text(claim_source)
        return self.directory / 'target'

    def _records(self):
        path = self.directory / 'journal.jsonl'
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else None

    def test_setup_failure_after_admission_under_the_owner_joins_as_retired_not_completed(self):
        owned = _under_owner(self.directory, self._driver(self.directory / 'no-such-target'), cutoff_ms=60000)
        self.assertEqual(owned.code, 0, owned.stderr)
        record = json.loads(owned.record)
        self.assertIsNone(record['FORCED'])
        self.assertIs(record['RETIRED']['attested'], True)
        records = self._records()
        self.assertIn('OWNER_OPERATION_ADMITTED', [r['kind'] for r in records])
        final = records[-1]
        self.assertEqual((final['kind'], final['status'], final['reason']),
                         ('FINAL', 'REFUSED_BEFORE_RUN', 'FileNotFoundError'))
        self.assertEqual((final['run_id'], final['operation_id']), (E2E_RUN, E2E_OP))
        # FINAL carries the exact binding the real owner published, and its canonical digest.
        self.assertEqual(final['operation'], record['operation'])
        self.assertEqual(final['operation_sha256'], _sha(_canonical_ascii(record['operation']).encode('ascii')))
        self.assertEqual((final['unknown'], final['interrupted']), ([], False))
        join = _join_journal(self.directory / 'journal.jsonl', owned.record)
        self.assertEqual(join['classification'], 'RESULT_NOT_COMPLETED_RETIRED', join)
        self.assertIs(join['proceed_without_reconciliation'], False)

    def test_operation_argument_differing_from_the_binding_refuses_before_any_work(self):
        marker = self.directory / 'claim-loaded.marker'
        target = self._target('open(%r, "w").write("loaded")\n' % str(marker))
        owned = _under_owner(self.directory, self._driver(target, operation='op-not-the-binding'), cutoff_ms=60000)
        self.assertEqual(owned.code, 0, owned.stderr)
        records = self._records()
        self.assertNotIn('OWNER_OPERATION_ADMITTED', [r['kind'] for r in records])
        final = records[-1]
        self.assertEqual((final['status'], final['reason']), ('REFUSED_BEFORE_RUN', 'OWNER_OPERATION_ARGUMENT_MISMATCH'))
        self.assertEqual((final['run_id'], final['operation_id'], final['operation'], final['operation_sha256']),
                         (None, None, None, None))
        self.assertFalse(marker.exists(), 'an owner module was loaded after a binding/argument mismatch')
        # A refusal before admission carries null ids: the join cannot bind it and says so.
        join = _join_journal(self.directory / 'journal.jsonl', owned.record)
        self.assertEqual(join['classification'], 'RECORD_INVALID', join)

    def test_setup_failure_leaving_a_member_is_forced_by_the_owner_not_the_driver(self):
        marker = self.directory / 'member.pid'
        owned = _under_owner(self.directory, self._driver(self._target(ENTRY_LINGER_CLAIM % str(marker))),
                             cutoff_ms=60000)
        self.assertEqual(owned.code, 10, owned.stderr)
        record = json.loads(owned.record)
        self.assertEqual(record['FORCED']['reason'], 'RESIDUAL_MEMBERS_AFTER_DRIVER_EXIT')
        member = int(marker.read_text())
        self.assertIn(member, [m['pid'] for m in record['members'] if m['exit_code'] is not None])
        final = self._records()[-1]
        self.assertEqual((final['status'], final['reason']), ('REFUSED_BEFORE_RUN', 'RuntimeError'))
        self.assertEqual(final['retirement'], {'scope': 'DRIVER_OBSERVED', 'disposition': 'INCOMPLETE',
                                               'reasons': ['NOTHING_LAUNCHED']})
        join = _join_journal(self.directory / 'journal.jsonl', owned.record)
        self.assertEqual(join['classification'], 'RESULT_PRESENT_FORCED_RETIRED', join)

    def test_owner_cutoff_while_the_driver_is_blocked_is_a_missing_result(self):
        marker = self.directory / 'blocked.marker'
        owned = _under_owner(self.directory, self._driver(self._target(ENTRY_BLOCKED_CLAIM % str(marker))),
                             cutoff_ms=8000)
        self.assertEqual(owned.code, 10, owned.stderr)
        self.assertEqual(marker.read_text(), 'blocked')
        record = json.loads(owned.record)
        self.assertEqual((record['FORCED']['reason'], record['FORCED']['trigger']), ('CUTOFF', 'DEADLINE'))
        self.assertIs(record['RETIRED']['attested'], True)
        kinds = [r['kind'] for r in self._records()]
        self.assertIn('OWNER_OPERATION_ADMITTED', kinds)
        self.assertNotIn('FINAL', kinds)
        join = _join_journal(self.directory / 'journal.jsonl', owned.record)
        self.assertEqual(join['classification'], 'RETIRED_RESULT_MISSING', join)


# ------------------------------------------------------------ provisioning


def _git(*arguments, cwd=None):
    return subprocess.run(['git', *arguments], cwd=cwd, check=True, capture_output=True, text=True).stdout


def _provision(*arguments):
    result = subprocess.run([sys.executable, '-B', str(PROVISION), *map(str, arguments)],
                            capture_output=True, text=True, timeout=600)
    return result.returncode, json.loads(result.stdout.strip().splitlines()[-1]) if result.stdout.strip() else result.stderr


@unittest.skipUnless(shutil.which('git'), 'git is required to create an isolated target checkout')
class ProvisioningControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='nhe-provision-')
        root = Path(cls.temporary.name).resolve()
        cls.target, cls.producer = root / 'repo', root / 'producer'
        _git('clone', '--quiet', '--depth', '1', '--no-checkout', REPO.as_uri(), str(cls.target))
        _git('sparse-checkout', 'set', 'skills', cwd=cls.target)
        _git('checkout', '--quiet', '--detach', 'HEAD', cwd=cls.target)
        code, value = _provision('base', '--target', cls.target, '--execute')
        if code != 0:
            # D7 review 2 finding 8: a refusal (e.g. a stale SOURCE_MANIFEST pin on a changed file) is a failure of
            # this class, never a silent skip. The only environmental precondition, git, is the class decorator.
            cls.temporary.cleanup()  # tearDownClass does not run when setUpClass raises
            raise AssertionError('existing materializer refused this checkout: ' + json.dumps(value)[-400:])
        code, value = _provision('producer', '--target', cls.target, '--producer-root', cls.producer, '--execute')
        assert code == 0, value
        cls.pins = value['pins']
        cls.provision = _load('_nhe_provision_clone', PROVISION)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_refusals_before_any_write(self):
        cases = [(('base', '--target', REPO), 'TARGET_MUST_BE_SEPARATE_CHECKOUT'),
                 (('producer', '--target', self.target, '--producer-root', self.producer), 'PRODUCER_ROOT_NOT_EMPTY'),
                 (('producer', '--target', self.target, '--producer-root', self.target / 'skills/implementaudit/scripts/x'),
                  'PRODUCER_ROOT_MUST_NOT_OVERLAP_SELECTED_OWNER'),
                 (('select-stage-a', '--target', self.target, '--producer-root', self.producer), 'STAGE_A_GRANT_ABSENT'),
                 (('select-owner', '--target', self.target), 'PROVIDER_SELECTION_ABSENT')]
        for arguments, reason in cases:
            with self.subTest(reason=reason):
                code, value = _provision(*arguments)
                self.assertEqual(code, 2, value)
                self.assertEqual(value, {'status': 'REFUSED', 'reason': reason})
        code, value = _provision('status', '--target', self.target, '--producer-root', self.producer)
        self.assertEqual((code, value['owner_selection_pin'], value['stage_a_grant_pin']), (0, None, None))

    def test_owner_selection_refused_by_existing_validator(self):
        with tempfile.TemporaryDirectory(prefix='nhe-selection-') as temporary:
            path = Path(temporary).resolve() / 'provider-selection.json'
            path.write_text('{"profile_id":"' + entry.WINDOW_PROFILE_V2 + '"}')
            code, value = _provision('select-owner', '--target', self.target, '--selection', path, '--execute')
            self.assertEqual(code, 2)
            self.assertTrue(value['reason'].startswith('PROVIDER_SELECTION_REFUSED_BY_EXISTING_VALIDATOR'), value)
        code, value = _provision('status', '--target', self.target)
        self.assertIsNone(value['owner_selection_pin'])

    def _grant(self, directory, **changes):
        runner = (self.producer / 'owned_stdio_or_start.py').read_bytes()
        pins = {'source_owner': self.pins['compaction-source-owner-codex-app.py'],
                'helper': self.pins['bounded_source_owner.py'], 'loop': self.pins['owned_stdio_loop.py']}
        claim_path = self.target / 'skills/implementaudit/scripts/claim-run-rotation.py'
        raw = claim_path.read_bytes()
        pins['claim'] = {'path': str(claim_path), 'bytes': len(raw), 'sha256': _sha(raw)}
        identity = (claim.native_process_identity_v1(os.getpid()) if WINDOWS
                    else {'pid': os.getpid(), 'creation_filetime': 1, 'image': sys.executable})
        grant = {'schema': 'implementaudit.or-owned-stdio-stage-a.v2', 'operation': 'fixture-op',
                 'effect': 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION', 'owner_decision_locator': 'decision:fixture',
                 'operator': 'fixture-operator', 'runner_process': identity,
                 'runner_template': {'bytes': len(runner), 'sha256': _sha(runner)}, 'subject': 'fixture',
                 'candidate': 'fixture', 'tree': 'fixture', 'expected_old': {}, 'receipt_token': 'fixture',
                 'binary': {}, 'profile': 'fixture', 'profile_config': {}, 'producer_pins': pins, 'initialize': {},
                 'thread_start': {'cwd': str(self.target), 'model': 'm', 'modelProvider': 'p', 'sandbox': 'read-only',
                                  'approvalPolicy': 'never', 'experimentalRawEvents': True},
                 'expires_at_ms': 1, 'maximum_seconds': 600}
        grant.update(changes)
        path = Path(directory) / ('grant-' + _sha(_canonical(grant))[:8] + '.json')
        path.write_bytes(_canonical(grant))
        return path

    def _fake_subject_claim(self, *, initial):
        """Claim stand-in for a controller this isolated clone does not have; git reads stay real."""
        real = _load('_nhe_provision_real_claim', SCRIPTS / 'claim-run-rotation.py')
        context = {'repo': self.target, 'controller': 'fixture-controller', 'claim_id': '1' * 32,
                   'run_root_identity': '.IMPLEMENTAUDIT/runs/fixture-Ab12Cd', 'controller_oid': 'c' * 40}
        authorities = {'controller': 'c' * 40, 'pointer': None if initial else 'p' * 40,
                       'marker': None if initial else 'm' * 40, 'invalidation': None}
        snapshot = {'schema': 'implementaudit.pre-pointer-guard-read.v1',
                    'predecessor': {'receipt_ref': 'refs/fixture/receipt', 'receipt_oid': 'r' * 40}}
        self.discover_cwds = []

        def discover(controller):
            self.discover_cwds.append(Path.cwd())
            return dict(context)
        return types.SimpleNamespace(
            discover=mock.Mock(side_effect=discover),
            git=real.git, canonical=real.canonical, authorities=lambda value: dict(authorities),
            safe_chain=real.safe_chain,
            resolve_pre_pointer_guards=lambda value: snapshot, managed=lambda value: dict(authorities),
            require_current_generation_join_v1=lambda value: {'receipt_token': 'refs/fixture/join@' + 'j' * 40}), snapshot

    def test_stage_a_bound_template_facts_bind_and_select_dry_run(self):
        profile = self.target.parent / 'profile'
        profile.mkdir(exist_ok=True)
        (profile / 'config.toml').write_bytes(b'model = "fixture"\n')
        with tempfile.TemporaryDirectory(prefix='nhe-bind-') as temporary:
            directory = Path(temporary).resolve()
            binary = directory / 'codex-fixture.exe'
            binary.write_bytes(b'not executed\n')
            facts = {}
            for initial in (True, False):
                fake, snapshot = self._fake_subject_claim(initial=initial)
                if initial:  # n-D: before a pointer exists the operator's choice is required, not defaulted.
                    with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'STAGE_A_INITIAL_SCHEMA_REQUIRED'):
                        self.provision.stage_a_environment_facts_v1(self.target, self.producer, 'fixture-controller',
                                                                    str(binary), fake)
                    fake, snapshot = self._fake_subject_claim(initial=initial)
                before = Path.cwd()
                self.discover_cwds.clear()
                facts[initial] = provision_facts = self.provision.stage_a_environment_facts_v1(
                    self.target, self.producer, 'fixture-controller', str(binary), fake,
                    initial_schema=self.provision.INITIAL_STAGE_A if initial else None)
                self.assertEqual(fake.discover.call_args.args, ('fixture-controller',))
                self.assertEqual((self.discover_cwds, Path.cwd()), ([self.target], before))  # Restored.
                self.assertEqual(provision_facts['candidate'], _git('rev-parse', 'HEAD', cwd=self.target).strip())
                self.assertEqual(provision_facts['binary'], {'path': str(binary), 'bytes': 13,
                                                             'sha256': _sha(b'not executed\n')})
                self.assertEqual(provision_facts['producer_pins']['loop'], self.pins['owned_stdio_loop.py'])
            self.assertEqual(facts[True]['schema'], self.provision.INITIAL_STAGE_A)
            self.assertEqual(facts[True]['receipt_token'], 'refs/fixture/receipt@' + 'r' * 40)
            self.assertEqual(facts[True]['initial_guard_sha256'], _sha(_canonical(snapshot)))
            self.assertEqual((facts[False]['schema'], facts[False]['receipt_token']),
                             (self.provision.POINTER_STAGE_A, 'refs/fixture/join@' + 'j' * 40))
            options = types.SimpleNamespace(owner_decision_locator='sha256:' + '0f' * 32, operator='fixture-operator',
                                            operation='fixture-op', expires_at_ms=2 ** 62, maximum_seconds=600,
                                            model='fixture-model', model_provider='openai',
                                            initialize_json='{"clientInfo":{"name":"fixture"}}')
            receipt_path = _installation_receipt_file(directory, facts[False]['binary'])
            receipt_pin = self.provision.pin_of(receipt_path, receipt_path.read_bytes())
            current = dict(facts[False], native_compatibility=_compatibility_record(
                facts[False]['binary'], receipt_pin=receipt_pin))
            template = self.provision.stage_a_template_v1(*self.provision.stage_a_owner_decisions_v1(options, now_ms=1),
                                                          current)
            template_path = directory / 'template.json'
            template_path.write_bytes(self.provision.canonical(template))
            # An unbound template is not selectable.
            code, value = _provision('select-stage-a', '--target', self.target, '--producer-root', self.producer,
                                     '--grant', template_path)
            self.assertEqual((code, value['reason']), (2, 'RUNNER_PROCESS_SHAPE'))
            identity = (claim.native_process_identity_v1(os.getpid()) if WINDOWS
                        else {'pid': os.getpid(), 'creation_filetime': 1, 'image': sys.executable})
            published = directory / 'driver-identity.json'
            published.write_bytes(_canonical({'driver_process': identity, 'operation': 'other-op'}) + b'\n')
            grant_path = directory / 'grant.json'
            bind = ('stage-a-bind', '--target', self.target, '--template', template_path,
                    '--driver-identity', published, '--out', grant_path)
            code, value = _provision(*bind, '--execute')
            self.assertEqual((code, value['reason']), (2, 'DRIVER_IDENTITY_OPERATION_DIFFERS'))
            published.write_bytes(_canonical({'driver_process': identity, 'operation': 'fixture-op'}) + b'\n')
            code, value = _provision(*bind)
            self.assertEqual((code, value['status'], grant_path.exists()), (0, 'DRY_RUN_NO_WRITES', False), value)
            code, value = _provision(*bind, '--execute')
            self.assertEqual((code, value['status'], value['changed_fields']),
                             (0, 'STAGE_A_GRANT_BOUND_UNSELECTED', ['runner_process']), value)
            grant = json.loads(grant_path.read_bytes())
            self.assertEqual(dict(grant, runner_process=self.provision.RUN_TIME_BINDING), template)
            self.assertEqual(value['template_sha256'], _sha(template_path.read_bytes()))
            code, value = _provision(*bind, '--execute')  # Never overwrites a bound grant.
            self.assertEqual((code, value['reason']), (2, 'OUTPUT_PATH_EXISTS_ALIASED_OR_RELATIVE'))
            code, value = _provision('stage-a-bind', '--target', self.target, '--template', grant_path,
                                     '--driver-identity', published, '--out', directory / 'grant-3.json')
            self.assertEqual((code, value['reason']), (2, 'TEMPLATE_NOT_UNBOUND'))
            code, value = _provision('select-stage-a', '--target', self.target, '--producer-root', self.producer,
                                     '--grant', grant_path)
            self.assertEqual((code, value['status']), (0, 'DRY_RUN_NO_WRITES'), value)

    def test_stage_a_selection_refusals_then_one_reversible_selection(self):
        with tempfile.TemporaryDirectory(prefix='nhe-grant-') as temporary:
            directory = Path(temporary).resolve()
            refusals = [(dict(maximum_seconds=601), 'STAGE_A_GRANT_SCOPE'),
                        (dict(runner_template={'bytes': 1, 'sha256': '0' * 64}), 'STAGE_A_RUNNER_TEMPLATE_DIFFERS'),
                        (dict(producer_pins={}), 'STAGE_A_PRODUCER_POPULATION'),
                        (dict(thread_start={'cwd': str(self.target), 'sandbox': 'danger-full-access',
                                            'approvalPolicy': 'never', 'experimentalRawEvents': True}), 'STAGE_A_RPC_SCOPE')]
            if WINDOWS:
                refusals.append((dict(runner_process={'pid': 4, 'creation_filetime': 1, 'image': sys.executable}),
                                 'RUNNER_PROCESS'))
            for change, reason in refusals:
                with self.subTest(reason=reason):
                    code, value = _provision('select-stage-a', '--target', self.target, '--producer-root', self.producer,
                                             '--grant', self._grant(directory, **change), '--execute')
                    self.assertEqual(code, 2, value)
                    self.assertTrue(value['reason'].startswith(reason), value)
            before = (self.producer / 'owned_stdio_or_start.py').read_bytes()
            grant = self._grant(directory)
            code, value = _provision('select-stage-a', '--target', self.target, '--producer-root', self.producer,
                                     '--grant', grant)
            self.assertEqual((code, value['status']), (0, 'DRY_RUN_NO_WRITES'), value)
            self.assertEqual((self.producer / 'owned_stdio_or_start.py').read_bytes(), before)
            if not WINDOWS:
                return  # Live runner identity is verified only through the Windows claim owner.
            code, value = _provision('select-stage-a', '--target', self.target, '--producer-root', self.producer,
                                     '--grant', grant, '--execute')
            self.assertEqual((code, value['status']), (0, 'STAGE_A_GRANT_SELECTED'), value)
            code, status = _provision('status', '--target', self.target, '--producer-root', self.producer)
            self.assertEqual(status['stage_a_grant_pin']['sha256'], _sha(grant.read_bytes()))
            code, value = _provision('select-stage-a', '--target', self.target, '--producer-root', self.producer,
                                     '--grant', grant, '--execute')
            self.assertEqual(value, {'status': 'REFUSED', 'reason': 'STAGE_A_ALREADY_SELECTED_REPROVISION_REFUSED'})


if __name__ == '__main__':
    unittest.main()
