#!/usr/bin/env python3
"""Controls for the outside sole Job owner and the pure join classifier.

Real-process tests run scripts/native-job-owner.py on this Windows host with
native_job_owner_driver.py as the driver. No Codex binary, model or network is
used. The test holds its own creation-bound handles on every process it expects
to die and on one unrelated control process that must survive until record
validation is finished. Each test cleans up only processes it spawned.
Unit tests load the owner module and inject the PID-list query, accounting and
handle-wait functions.
"""
import ctypes
from ctypes import wintypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
OWNER = REPO / 'scripts/native-job-owner.py'
JOIN = REPO / 'scripts/native-owner-join.py'
BINDING = REPO / 'scripts/native-owner-binding.py'
DRIVER = Path(__file__).resolve().with_name('native_job_owner_driver.py')
WINDOWS = os.name == 'nt'
RUN = 'run-0001'
OP = 'op-0001'

EXIT_RETIRED = 0
EXIT_RETIRED_FORCED = 10
EXIT_INCOMPLETE = 20
EXIT_REFUSED = 30
EXIT_RECORD_WRITE_FAILED = 40

TOP_KEYS = {'schema', 'schema_version', 'run_id', 'operation_id', 'owner', 'job', 'driver',
            'spawn_error', 'cutoff', 'timestamps', 'FORCED', 'RETIRED', 'members',
            'unopened_members', 'census', 'census_errors', 'peak_job_memory_bytes', 'operation',
            'measured_operation'}
PROFILE = 'windows-deterministic-canonical-operation-v1'
MEASURED_KEYS = {'elapsed_ns', 'elapsed_ms', 'start_to_spawn_ns', 'peak_job_memory_bytes', 'bounds',
                 'within_time', 'within_memory', 'driver_process_peak', 'within_helper_memory'}
DRIVER_PEAK_KEYS = {'peak_working_set_bytes', 'peak_pagefile_bytes', 'source', 'observed_after_exit', 'error'}
PROFILE_BOUNDS = {'time_ms': 60000, 'memory_bytes': 201326592, 'helper_peak_working_set_bytes': 67108864}
OPERATION_ENV = 'IMPLEMENTAUDIT_OWNER_OPERATION_V1'
OPERATION_KEYS = {'schema', 'run_id', 'operation_id', 'owner_pid', 'owner_creation_filetime',
                  'performance_profile', 'started_monotonic_ns',
                  'deadline_monotonic_ns', 'cutoff_ms'}
RETIRED_KEYS = {'attested', 'status', 'reasons', 'evidence'}
FORCED_KEYS = {'reason', 'trigger', 'requested_wall_ns', 'requested_mono_ns', 'offset_ms',
               'accounting_before', 'terminate_returned', 'terminate_error', 'exit_code_used'}
MEMBER_KEYS = {'pid', 'creation', 'image', 'exit_code'}
CENSUS_KEYS = {'polls', 'pid_list_capacity', 'pid_list_overflows', 'history_complete',
               'total_processes', 'handles_held', 'last_valid_live', 'errors_dropped'}
CLASSES = {'RESULT_PRESENT_RETIRED', 'RESULT_PRESENT_FORCED_RETIRED', 'RETIRED_RESULT_MISSING',
           'RETIREMENT_INCOMPLETE', 'UNKNOWN_NO_OWNER_RECORD', 'IDENTITY_MISMATCH',
           'RECORD_INVALID', 'RESULT_UNKNOWN_EFFECTS_RETIRED', 'RESULT_NOT_COMPLETED_RETIRED'}


def load(path, name):
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


OWNER_MOD = load(OWNER, 'native_job_owner') if WINDOWS else None
JOIN_MOD = load(JOIN, 'native_owner_join')


# ------------------------------------------------------------- test-side kernel32
if WINDOWS:
    K32 = ctypes.WinDLL('kernel32', use_last_error=True)
    K32.OpenProcess.restype = wintypes.HANDLE
    K32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    K32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    K32.WaitForSingleObject.restype = wintypes.DWORD
    K32.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
    K32.TerminateProcess.restype = wintypes.BOOL
    K32.CloseHandle.argtypes = (wintypes.HANDLE,)
    K32.CloseHandle.restype = wintypes.BOOL
    K32.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    K32.GetProcessTimes.restype = wintypes.BOOL
    K32.CreateEventW.restype = wintypes.HANDLE
    K32.CreateEventW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
    K32.CreateJobObjectW.restype = wintypes.HANDLE
    K32.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)

SYNC_QUERY_TERMINATE = 0x00100000 | 0x1000 | 0x0001


def creation_of(handle):
    times = [wintypes.FILETIME() for _ in range(4)]
    if not K32.GetProcessTimes(wintypes.HANDLE(int(handle)), *[ctypes.byref(t) for t in times]):
        return None
    return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime


def signaled(handle, ms=0):
    return K32.WaitForSingleObject(wintypes.HANDLE(int(handle)), ms) == 0


class Held:
    """Creation-bound handles the test holds itself."""

    def __init__(self):
        self.handles = {}

    def bind(self, pid, creation):
        handle = K32.OpenProcess(SYNC_QUERY_TERMINATE, False, pid)
        if not handle:
            raise AssertionError('test could not open pid %d (%d)' % (pid, ctypes.get_last_error()))
        if creation_of(handle) != creation:
            K32.CloseHandle(handle)
            raise AssertionError('pid %d creation does not match the reported identity' % pid)
        self.handles[pid] = (handle, creation)
        return handle

    def wait_all(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if all(signaled(h) for h, _ in self.handles.values()):
                return True
            time.sleep(0.005)
        return all(signaled(h) for h, _ in self.handles.values())

    def survivors(self):
        return [pid for pid, (h, _) in self.handles.items() if not signaled(h)]

    def cleanup(self):
        for handle, _ in self.handles.values():
            if not signaled(handle):
                K32.TerminateProcess(handle, 0xC1EA)
            K32.CloseHandle(handle)
        self.handles.clear()


def wait_file(path, seconds=30.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if path.exists():
            return json.loads(path.read_text(encoding='utf-8'))
        time.sleep(0.01)
    raise AssertionError('timed out waiting for %s' % path)


@unittest.skipUnless(WINDOWS, 'Windows-only owner')
class RealOwnerBase(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(OWNER_MOD, 'scripts/native-job-owner.py is missing')
        self.tmp = tempfile.TemporaryDirectory(prefix='njo-')
        self.dir = Path(self.tmp.name)
        self.held = Held()
        self.owner = None
        self.extra = []
        self.control = subprocess.Popen([sys.executable, '-I', str(DRIVER), 'sleep', '.'],
                                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL)
        self.control_handle = K32.OpenProcess(SYNC_QUERY_TERMINATE, False, self.control.pid)
        self.control_creation = creation_of(self.control_handle)

    def tearDown(self):
        if self.owner is not None and self.owner.poll() is None:
            self.owner.kill()
            self.owner.wait(10)
        if self.owner is not None:
            for stream in (self.owner.stdout, self.owner.stderr):
                if stream is not None:
                    stream.close()
        self.held.cleanup()
        for proc in self.extra:
            if proc.poll() is None:
                proc.kill()
                proc.wait(10)
        self.control.kill()
        self.control.wait(10)
        K32.CloseHandle(self.control_handle)
        self.tmp.cleanup()

    def assert_control_alive(self):
        self.assertFalse(signaled(self.control_handle), 'unrelated control process died')
        self.assertEqual(creation_of(self.control_handle), self.control_creation)

    def start_owner(self, mode, cutoff_ms=30000, grace_ms=None, record=None, extra_args=(),
                    driver_kv=(), popen_kw=None, driver_argv=None):
        self.record = record or (self.dir / 'OWNER.json')
        argv = [sys.executable, '-I', str(OWNER), '--run-id', RUN, '--operation-id', OP,
                '--record', str(self.record), '--cutoff-ms', str(cutoff_ms),
                '--stdout', str(self.dir / 'driver.out'), '--stderr', str(self.dir / 'driver.out'),
                '--cwd', str(self.dir)]
        if grace_ms is not None:
            argv += ['--grace-ms', str(grace_ms)]
        argv += list(extra_args)
        argv += ['--'] + (driver_argv or [sys.executable, '-I', str(DRIVER), mode, str(self.dir)]
                          + ['%s=%s' % kv for kv in driver_kv])
        kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        kw.update(popen_kw or {})
        self.owner = subprocess.Popen(argv, **kw)
        return self.owner

    def ready(self):
        report = wait_file(self.dir / 'ready.json')
        self.held.bind(report['pid'], report['creation'])
        for child in report['children']:
            self.held.bind(child['pid'], child['creation'])
        return report

    def go(self):
        (self.dir / 'go').write_text('go', encoding='ascii')

    def finish(self, timeout=60):
        out, err = self.owner.communicate(timeout=timeout)
        self.stdout, self.stderr = out, err
        return self.owner.returncode

    def read_record(self):
        raw = self.record.read_bytes()
        record = json.loads(raw)
        self.assertEqual(raw, (json.dumps(record, sort_keys=True, separators=(',', ':'),
                                          ensure_ascii=True) + '\n').encode('ascii'),
                         'record is not canonical JSON with a trailing newline')
        self.assert_schema(record)
        return record

    def assert_schema(self, record):
        self.assertEqual(set(record), TOP_KEYS)
        self.assertEqual(record['schema'], 'implementaudit.native-job-owner')
        self.assertEqual(record['schema_version'], 1)
        self.assertEqual((record['run_id'], record['operation_id']), (RUN, OP))
        self.assertEqual(set(record['RETIRED']), RETIRED_KEYS)
        if record['FORCED'] is not None:
            self.assertEqual(set(record['FORCED']), FORCED_KEYS)
        for member in record['members']:
            self.assertEqual(set(member), MEMBER_KEYS)
        if record['driver'] is not None:
            self.assertEqual(set(record['driver']),
                             {'pid', 'creation', 'image', 'in_job_at_create', 'exit_code'})
        self.assertEqual(set(record['census']), CENSUS_KEYS)
        self.assertIs(record['owner']['in_job'], False)
        self.assertEqual(record['owner']['pid'], self.owner.pid)
        self.assertIs(record['job']['named'], False)
        self.assertIs(record['job']['kill_on_job_close'], True)
        self.assertIs(record['job']['breakaway_ok'], False)
        self.assertIs(record['job']['silent_breakaway_ok'], False)
        self.assertEqual(record['census']['history_complete'],
                         record['census']['total_processes'] == record['census']['handles_held'])

    def assert_members_cover_held(self, record):
        members = {(m['pid'], m['creation']) for m in record['members']}
        for pid, (_, creation) in self.held.handles.items():
            self.assertIn((pid, creation), members)

    def assert_retired(self, record):
        retired = record['RETIRED']
        self.assertIs(retired['attested'], True, retired)
        self.assertEqual(retired['status'], 'RETIRED')
        self.assertEqual(retired['reasons'], [])
        self.assertEqual(retired['evidence']['accounting']['active'], 0)
        self.assertEqual(retired['evidence']['pid_list'], [])
        self.assertEqual(retired['evidence']['unsignaled_handles'], [])
        # Members never held were never waited for; their count is stated beside the attestation.
        census = record['census']
        self.assertEqual(retired['evidence']['unheld_members'], census['total_processes'] - census['handles_held'])
        self.assertGreaterEqual(retired['evidence']['unheld_members'], 0)
        self.assertEqual(self.held.survivors(), [])

    def join(self, result_path=None):
        argv = [sys.executable, '-I', str(JOIN), '--run-id', RUN, '--operation-id', OP,
                '--result', str(result_path or (self.dir / 'RESULT.json')),
                '--owner-record', str(self.record)]
        done = subprocess.run(argv, capture_output=True, timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)


class OperationBindingTests(RealOwnerBase):
    def test_driver_and_descendant_receive_the_original_deadline(self):
        cutoff = 20000
        self.start_owner('openv', cutoff_ms=cutoff)
        report = self.ready()
        self.go()
        self.assertEqual(self.finish(), EXIT_RETIRED, self.stderr)
        record = self.read_record()
        operation = record['operation']
        self.assertEqual(set(operation), OPERATION_KEYS)
        self.assertEqual(operation['schema'], 'implementaudit.native-owner-operation.v1')
        self.assertEqual((operation['run_id'], operation['operation_id']), (RUN, OP))
        self.assertEqual(operation['owner_pid'], self.owner.pid)
        self.assertEqual(operation['owner_creation_filetime'], creation_of(self.owner._handle))
        self.assertIsNone(operation['performance_profile'])
        self.assertIsNone(record['measured_operation'])
        self.assertEqual(record['job']['limit_flags'], 0x2000, 'no limit beyond kill-on-close')
        self.assertEqual(operation['cutoff_ms'], cutoff)
        self.assertEqual(operation['deadline_monotonic_ns'] - operation['started_monotonic_ns'],
                         cutoff * 1_000_000)
        canonical = json.dumps(operation, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
        for who in ('driver', 'grandchild'):
            seen = report['operation_env'][who]
            self.assertEqual(seen['raw'], canonical, who)
            # remaining time computed by the descendant from the published monotonic deadline
            remaining = operation['deadline_monotonic_ns'] - seen['monotonic_ns']
            self.assertGreater(remaining, 0, who)
            self.assertLessEqual(remaining, cutoff * 1_000_000, who)
            self.assertGreater(remaining, (cutoff - 15000) * 1_000_000, who)
            self.assertGreaterEqual(seen['monotonic_ns'], operation['started_monotonic_ns'])
        self.assert_control_alive()

    def test_variable_absent_outside_an_owner(self):
        env = {k: v for k, v in os.environ.items() if k.upper() != OPERATION_ENV}
        done = subprocess.run([sys.executable, '-I', str(DRIVER), 'envprobe', str(self.dir)],
                              env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=60)
        self.assertEqual(done.returncode, 0)
        self.assertIsNone(wait_file(self.dir / 'envprobe.json')['raw'])

    def test_owner_overrides_an_inherited_operation(self):
        env = dict(os.environ)
        env[OPERATION_ENV] = '{"schema":"forged"}'
        self.start_owner('openv', popen_kw={'env': env})
        report = self.ready()
        self.go()
        self.assertEqual(self.finish(), EXIT_RETIRED, self.stderr)
        record = self.read_record()
        self.assertEqual(json.loads(report['operation_env']['driver']['raw']), record['operation'])


BINDING_MOD = load(BINDING, 'native_owner_binding')


class ProfileTests(RealOwnerBase):
    def test_profile_requires_cutoff_60000(self):
        for cutoff in (59999, 60001, 1000):
            with self.subTest(cutoff=cutoff):
                self.start_owner('clean', cutoff_ms=cutoff, extra_args=['--profile', PROFILE])
                self.assertEqual(self.finish(), EXIT_REFUSED)
                self.assertIn(b'60000', self.stderr)
                self.assertFalse(self.record.exists())
                self.assertFalse((self.dir / 'ready.json').exists())
                self.assertFalse((self.dir / 'driver.out').exists())
        self.start_owner('clean', cutoff_ms=60000, extra_args=['--profile', 'some-other-profile'])
        self.assertEqual(self.finish(), EXIT_REFUSED)
        self.assert_control_alive()

    def test_profile_measures_without_changing_containment(self):
        self.start_owner('openv', cutoff_ms=60000, extra_args=['--profile', PROFILE])
        report = self.ready()
        self.go()
        self.assertEqual(self.finish(), EXIT_RETIRED, self.stderr)
        record = self.read_record()
        self.assert_retired(record)
        self.assertEqual(record['operation']['performance_profile'], PROFILE)
        self.assertEqual(json.loads(report['operation_env']['driver']['raw']), record['operation'])
        measured = record['measured_operation']
        self.assertEqual(set(measured), MEASURED_KEYS)
        self.assertEqual(measured['bounds'], PROFILE_BOUNDS)
        self.assertEqual(measured['peak_job_memory_bytes'], record['peak_job_memory_bytes'])
        self.assertIsInstance(measured['elapsed_ns'], int)
        self.assertEqual(measured['elapsed_ms'], measured['elapsed_ns'] // 1_000_000)
        self.assertGreater(measured['elapsed_ms'], 0)
        wall_ms = (record['timestamps']['attested_wall_ns'] - record['timestamps']['start_wall_ns']) / 1e6
        self.assertLessEqual(measured['elapsed_ms'], wall_ms + 50)
        # The interval starts at the operation start (before Job creation), not at the later spawn instant.
        self.assertIsInstance(measured['start_to_spawn_ns'], int)
        self.assertGreater(measured['start_to_spawn_ns'], 0)
        self.assertLess(measured['start_to_spawn_ns'], measured['elapsed_ns'])
        self.assertLessEqual(record['timestamps']['start_mono_ns'] + measured['elapsed_ns'],
                             record['timestamps']['attested_mono_ns'])
        self.assertEqual(measured['within_time'], measured['elapsed_ns'] <= 60_000_000_000)
        self.assertEqual(measured['within_memory'], measured['peak_job_memory_bytes'] <= 201326592)
        self.assertIs(measured['within_time'], True)
        # The driver's own lifetime peak, read on the held driver handle after it exited: real, nonzero values.
        peak = measured['driver_process_peak']
        self.assertEqual(set(peak), DRIVER_PEAK_KEYS)
        self.assertEqual((peak['source'], peak['observed_after_exit'], peak['error']),
                         ('GetProcessMemoryInfo', True, None), peak)
        for key in ('peak_working_set_bytes', 'peak_pagefile_bytes'):
            self.assertIsInstance(peak[key], int)
            self.assertGreater(peak[key], 1024 * 1024, key)
        self.assertEqual(measured['within_helper_memory'], peak['peak_working_set_bytes'] <= 67108864)
        self.measured_seen = measured
        # measured predicate only: the Job carries kill-on-close and nothing else (no memory limit)
        self.assertEqual(record['job']['limit_flags'], 0x2000)
        self.assertEqual(self.join()['classification'], 'RETIRED_RESULT_MISSING')
        self.assert_control_alive()


@unittest.skipUnless(WINDOWS, 'Windows-only binding')
class OwnerBindingAdmissionTests(RealOwnerBase):
    def setUp(self):
        super().setUp()
        self.assertIsNotNone(BINDING_MOD, 'scripts/native-owner-binding.py is missing')

    def binding_under_owner(self):
        self.start_owner('admit', cutoff_ms=30000)
        report = self.ready()
        return report

    def test_valid_under_the_owner_and_forwarding_is_exact(self):
        report = self.binding_under_owner()
        self.go()
        self.assertEqual(self.finish(), EXIT_RETIRED, self.stderr)
        record = self.read_record()
        self.assertEqual(report['admit'], {'ok': True, 'code': None, 'binding': record['operation'],
                                           'forwarded': report['admit']['raw'], 'raw': report['admit']['raw']})
        self.assertEqual(json.loads(report['admit']['raw']), record['operation'])

    def test_copied_into_a_process_not_parented_by_the_owner_is_refused(self):
        report = self.binding_under_owner()
        raw = report['admit']['raw']
        # in-process: this test process is not a child of the owner (Job membership injected as satisfied)
        with self.assertRaises(BINDING_MOD.OwnerOperationRefused) as caught:
            BINDING_MOD.admit_owner_operation_v1({BINDING_MOD.OPERATION_ENV: raw}, in_job=lambda: True)
        self.assertEqual(caught.exception.code, 'OWNER_OPERATION_PARENT_MISMATCH')
        # real process: the value copied into a child of the test (not of the owner) does not validate
        env = dict(os.environ)
        env[BINDING_MOD.OPERATION_ENV] = raw
        subprocess.run([sys.executable, '-I', str(DRIVER), 'admitprobe', str(self.dir)], env=env,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=60, check=True)
        probe = wait_file(self.dir / 'admitprobe.json')
        self.assertIs(probe['ok'], False)
        self.assertIn(probe['code'], ('OWNER_OPERATION_PARENT_MISMATCH', 'OWNER_OPERATION_NOT_IN_JOB'))
        self.go()
        self.finish()

    def operation(self, **changes):
        now = time.monotonic_ns()
        value = {'schema': 'implementaudit.native-owner-operation.v1', 'run_id': RUN, 'operation_id': OP,
                 'owner_pid': os.getppid(), 'owner_creation_filetime': 1, 'performance_profile': None,
                 'started_monotonic_ns': now - 1_000_000_000, 'deadline_monotonic_ns': now + 9_000_000_000,
                 'cutoff_ms': 10000}
        value.update(changes)
        return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)

    def refused(self, raw, **kw):
        environ = {} if raw is None else {BINDING_MOD.OPERATION_ENV: raw}
        kw.setdefault('in_job', lambda: True)
        with self.assertRaises(BINDING_MOD.OwnerOperationRefused) as caught:
            BINDING_MOD.admit_owner_operation_v1(environ, **kw)
        return caught.exception.code

    def test_refusals(self):
        now = time.monotonic_ns()
        self.assertEqual(self.refused(None), 'OWNER_OPERATION_ABSENT')
        self.assertEqual(self.refused(self.operation(deadline_monotonic_ns=now - 1, started_monotonic_ns=now - 10_000_000_001)),
                         'OWNER_OPERATION_EXPIRED')
        self.assertEqual(self.refused(self.operation(started_monotonic_ns=now + 5_000_000_000,
                                                     deadline_monotonic_ns=now + 15_000_000_000)),
                         'OWNER_OPERATION_NOT_STARTED')
        self.assertEqual(self.refused(self.operation(cutoff_ms=9999)), 'OWNER_OPERATION_CUTOFF_INCONSISTENT')
        self.assertEqual(self.refused(json.dumps(json.loads(self.operation()))), 'OWNER_OPERATION_NOT_CANONICAL')
        self.assertEqual(self.refused(self.operation() + ' '), 'OWNER_OPERATION_NOT_CANONICAL')
        self.assertEqual(self.refused('{"schema":'), 'OWNER_OPERATION_NOT_CANONICAL')
        self.assertEqual(self.refused(self.operation(schema='other')), 'OWNER_OPERATION_SCHEMA')
        self.assertEqual(self.refused(self.operation(extra=1)), 'OWNER_OPERATION_SCHEMA')
        self.assertEqual(self.refused(self.operation(owner_pid='1')), 'OWNER_OPERATION_SCHEMA')
        self.assertEqual(self.refused(self.operation(performance_profile='x')), 'OWNER_OPERATION_SCHEMA')
        self.assertEqual(self.refused(self.operation(), in_job=lambda: False), 'OWNER_OPERATION_NOT_IN_JOB')
        self.assertEqual(self.refused(self.operation(), in_job=lambda: None), 'OWNER_OPERATION_NOT_IN_JOB')
        # every value check passes, the parent is not the owner identity
        self.assertEqual(self.refused(self.operation()), 'OWNER_OPERATION_PARENT_MISMATCH')
        # the parent identity check is injected: right pid and creation, but created after this process
        me = BINDING_MOD.process_identity_v1(os.getpid())
        parent = {'pid': os.getppid(), 'creation_filetime': me['creation_filetime'] + 1}
        raw = self.operation(owner_creation_filetime=parent['creation_filetime'])
        self.assertEqual(self.refused(raw, parent=lambda: parent), 'OWNER_OPERATION_PARENT_MISMATCH')
        parent['creation_filetime'] = me['creation_filetime'] - 1
        raw = self.operation(owner_creation_filetime=parent['creation_filetime'])
        binding = BINDING_MOD.admit_owner_operation_v1({BINDING_MOD.OPERATION_ENV: raw}, in_job=lambda: True,
                                                       parent=lambda: parent)
        self.assertEqual(BINDING_MOD.forward_owner_operation_v1(binding), raw)
        with self.assertRaises(BINDING_MOD.OwnerOperationRefused):
            BINDING_MOD.forward_owner_operation_v1(dict(binding, deadline_monotonic_ns=binding['deadline_monotonic_ns'] + 1))


class RealOwnerTests(RealOwnerBase):
    def test_clean_finish_retired_without_forced(self):
        self.start_owner('clean')
        report = self.ready()
        self.assertIs(report['in_any_job'], True)
        self.go()
        self.assertEqual(self.finish(), EXIT_RETIRED, self.stderr)
        self.assertEqual(self.stdout, b'')
        record = self.read_record()
        self.assertIsNone(record['FORCED'])
        self.assert_retired(record)
        self.assertEqual(record['RETIRED']['evidence']['spawn_closed_by'],
                         'DRIVER_EXIT_ACCOUNTING_ZERO')
        self.assertEqual(record['driver']['pid'], report['pid'])
        self.assertEqual(record['driver']['creation'], report['creation'])
        self.assertIs(record['driver']['in_job_at_create'], True)
        self.assertEqual(record['driver']['exit_code'], 0)
        self.assert_members_cover_held(record)
        self.assertIsInstance(record['peak_job_memory_bytes'], int)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()),
                         ['OWNER.json', 'driver.out', 'go', 'ready.json'])
        self.assertEqual(self.join()['classification'], 'RETIRED_RESULT_MISSING')
        self.assert_control_alive()

    def test_residual_grandchild_forced_then_retired(self):
        self.start_owner('grandchild')
        report = self.ready()
        self.assertEqual(len(report['children']), 1)
        self.go()
        self.assertEqual(self.finish(), EXIT_RETIRED_FORCED, self.stderr)
        record = self.read_record()
        forced = record['FORCED']
        self.assertEqual(forced['reason'], 'RESIDUAL_MEMBERS_AFTER_DRIVER_EXIT')
        self.assertIsNone(forced['trigger'])
        self.assertIs(forced['terminate_returned'], True)
        self.assertGreaterEqual(forced['accounting_before']['active'], 1)
        self.assert_retired(record)
        self.assertEqual(record['RETIRED']['evidence']['spawn_closed_by'], 'TerminateJobObject')
        self.assert_members_cover_held(record)
        self.assertEqual(record['driver']['exit_code'], 0)
        self.assert_control_alive()

    def test_driver_fails_leaving_child(self):
        self.start_owner('fail_child')
        self.ready()
        self.go()
        self.assertEqual(self.finish(), EXIT_RETIRED_FORCED, self.stderr)
        record = self.read_record()
        self.assertEqual(record['driver']['exit_code'], 3)
        self.assertEqual(record['FORCED']['reason'], 'RESIDUAL_MEMBERS_AFTER_DRIVER_EXIT')
        self.assert_retired(record)
        self.assert_control_alive()

    def test_cutoff_while_blocked_in_pipe_read(self):
        cutoff = 3000
        started = time.monotonic()
        self.start_owner('block', cutoff_ms=cutoff)
        self.ready()
        self.assertEqual(self.finish(), EXIT_RETIRED_FORCED, self.stderr)
        elapsed = time.monotonic() - started
        record = self.read_record()
        forced = record['FORCED']
        self.assertEqual((forced['reason'], forced['trigger']), ('CUTOFF', 'DEADLINE'))
        self.assertGreaterEqual(forced['offset_ms'], cutoff)
        self.assertLessEqual(forced['offset_ms'], cutoff + 500)
        self.assertIs(forced['terminate_returned'], True)
        self.assertGreaterEqual(forced['accounting_before']['active'], 2)
        self.assert_retired(record)
        self.assertEqual(record['driver']['exit_code'], forced['exit_code_used'])
        self.assertLess(elapsed, cutoff / 1000 + 8)
        self.assertEqual(self.join()['classification'], 'RETIRED_RESULT_MISSING')
        self.assert_control_alive()

    def test_result_then_block_is_forced_and_joins(self):
        self.start_owner('result_block', cutoff_ms=2500,
                         driver_kv=[('run_id', RUN), ('operation_id', OP)])
        self.ready()
        self.assertEqual(self.finish(), EXIT_RETIRED_FORCED, self.stderr)
        record = self.read_record()
        self.assertEqual(record['FORCED']['reason'], 'CUTOFF')
        self.assert_retired(record)
        joined = self.join()
        self.assertEqual(joined['classification'], 'RESULT_PRESENT_FORCED_RETIRED')
        self.assertIs(joined['proceed_without_reconciliation'], False)
        # The real result carries this owner's exact binding; another attempt's record never joins with it.
        result = (self.dir / 'RESULT.json').read_bytes()
        self.assertEqual(json.loads(result)['operation'], record['operation'])
        other = dict(record, operation=dict(record['operation'], owner_pid=record['operation']['owner_pid'] + 4,
                                            started_monotonic_ns=record['operation']['started_monotonic_ns'] + 1,
                                            deadline_monotonic_ns=record['operation']['deadline_monotonic_ns'] + 1))
        crossed = JOIN_MOD.classify(result, canon(other), RUN, OP)
        self.assertEqual(crossed['classification'], 'IDENTITY_MISMATCH', crossed)
        self.assert_control_alive()

    def test_owner_killed_leaves_no_record_and_family_dies(self):
        self.start_owner('block', cutoff_ms=60000)
        self.ready()
        self.assertEqual(len(self.held.handles), 2)
        self.owner.kill()
        self.owner.wait(10)
        self.assertTrue(self.held.wait_all(5.0), 'survivors: %s' % self.held.survivors())
        self.assertFalse(self.record.exists())
        self.assertFalse(any(p.name.startswith('OWNER') for p in self.dir.iterdir()))
        self.assertEqual(self.join()['classification'], 'UNKNOWN_NO_OWNER_RECORD')
        self.assert_control_alive()

    def test_existing_record_path_refused_before_spawn(self):
        record = self.dir / 'OWNER.json'
        record.write_bytes(b'foreign\n')
        self.start_owner('clean', record=record)
        self.assertEqual(self.finish(), EXIT_REFUSED)
        self.assertIn(b'refused', self.stderr.lower())
        self.assertEqual(record.read_bytes(), b'foreign\n')
        time.sleep(0.5)
        self.assertFalse((self.dir / 'ready.json').exists())
        self.assertFalse((self.dir / 'driver.out').exists(), 'stdio was opened before refusal')
        self.assert_control_alive()

    def test_missing_executable_refused_with_record(self):
        self.start_owner('clean', driver_argv=[str(self.dir / 'no-such-driver.exe')])
        self.assertEqual(self.finish(), EXIT_REFUSED, self.stderr)
        record = self.read_record()
        self.assertIsNone(record['driver'])
        self.assertIsInstance(record['spawn_error']['winerror'], int)
        self.assertIs(record['RETIRED']['attested'], False)
        self.assertIn('SPAWN_FAILED', record['RETIRED']['reasons'])
        self.assertEqual(self.join()['classification'], 'RETIREMENT_INCOMPLETE')

    def test_bad_arguments_refused(self):
        argv = [sys.executable, '-I', str(OWNER), '--run-id', RUN, '--operation-id', OP,
                '--record', str(self.dir / 'OWNER.json'), '--cutoff-ms', 'soon', '--',
                sys.executable, '-c', 'pass']
        done = subprocess.run(argv, capture_output=True, timeout=30)
        self.assertEqual(done.returncode, EXIT_REFUSED)
        self.assertFalse((self.dir / 'OWNER.json').exists())
        done = subprocess.run(argv[:9] + ['1000'], capture_output=True, timeout=30)
        self.assertEqual(done.returncode, EXIT_REFUSED, 'missing driver argv must refuse')

    def test_breakaway_refused(self):
        self.start_owner('breakaway')
        report = self.ready()
        if not report['breakaway']['refused']:
            self.held.bind(report['breakaway']['pid'], report['breakaway']['creation'])
        self.go()
        self.finish()
        self.assertEqual(report['breakaway'], {'refused': True, 'winerror': 5})
        record = self.read_record()
        self.assert_retired(record)
        self.assert_control_alive()

    def test_no_job_handle_and_no_unlisted_inherited_handle(self):
        canary = K32.CreateEventW(None, True, False, None)
        positive = K32.CreateEventW(None, True, False, None)
        probe_job = K32.CreateJobObjectW(None, None)
        try:
            for handle in (canary, positive, probe_job):
                os.set_handle_inheritable(int(handle), True)
            # positive controls: inheritance through a handle list is detected by both probes
            for mode, handles, kv in (('setevent', [positive], ['canary=%d' % positive]),
                                      ('scan', [probe_job], [])):
                info = subprocess.STARTUPINFO(lpAttributeList={'handle_list': list(map(int, handles))})
                ctl = subprocess.run([sys.executable, '-I', str(DRIVER), mode, str(self.dir)] + kv,
                                     startupinfo=info, close_fds=True, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
                self.assertEqual(ctl.returncode, 0)
            self.assertTrue(signaled(positive), 'positive canary control did not fire')
            self.assertIn(int(probe_job), wait_file(self.dir / 'scan.json')['job_handles'])
            # negative: the owner inherits the canary (inheritable) but must not pass it on
            info = subprocess.STARTUPINFO(lpAttributeList={'handle_list': [int(canary)]})
            self.start_owner('probe', driver_kv=[('canary', int(canary))],
                             popen_kw={'startupinfo': info, 'close_fds': True})
            report = self.ready()
            self.go()
            self.assertEqual(self.finish(), EXIT_RETIRED, self.stderr)
            self.assertEqual(report['job_handles'], [])
            self.assertIs(report['canary']['setevent_returned'], False)
            self.assertFalse(signaled(canary), 'driver signaled an unlisted inherited handle')
            self.assert_retired(self.read_record())
        finally:
            for handle in (canary, positive, probe_job):
                K32.CloseHandle(handle)
        self.assert_control_alive()

    def test_many_children_with_tiny_pid_list_buffer(self):
        self.start_owner('many', extra_args=['--x-pid-list-initial-capacity', '1'],
                         driver_kv=[('count', 30)])
        self.ready()
        self.go()
        code = self.finish(timeout=120)
        self.assertIn(code, (EXIT_RETIRED, EXIT_RETIRED_FORCED), self.stderr)
        record = self.read_record()
        self.assert_retired(record)
        census = record['census']
        self.assertGreaterEqual(census['pid_list_overflows'], 1)
        self.assertGreater(census['pid_list_capacity'], 1)
        self.assertGreaterEqual(census['total_processes'], 31)
        self.assertGreaterEqual(census['handles_held'], 2)
        self.assertLessEqual(census['handles_held'], census['total_processes'])
        self.assertEqual(wait_file(self.dir / 'many.json')['children_run'], 30)
        self.assert_control_alive()

    def test_console_break_is_cutoff_now(self):
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        self.start_owner('block', cutoff_ms=60000, popen_kw={'creationflags': flags})
        self.ready()
        try:
            os.kill(self.owner.pid, signal.CTRL_BREAK_EVENT)
        except OSError as exc:
            # The one environmental condition: GenerateConsoleCtrlEvent fails because this test process has no
            # console to deliver the event through. Nothing was delivered, so there is nothing to assert.
            self.skipTest('no console to deliver CTRL_BREAK_EVENT: %r' % exc)
        try:
            code = self.finish(timeout=30)
        except subprocess.TimeoutExpired:
            self.fail('owner ignored the console break')
        # Delivered: the owner must treat it as cutoff-now. Any other exit (e.g. 0xC000013A, killed by the default
        # console handler) is a failure, never a skip.
        self.assertIn(code, (EXIT_RETIRED_FORCED, EXIT_INCOMPLETE),
                      'unexpected owner exit %r after CTRL_BREAK_EVENT: %r' % (code, self.stderr))
        record = self.read_record()
        self.assertEqual((record['FORCED']['reason'], record['FORCED']['trigger']),
                         ('CUTOFF', 'INTERRUPT'))
        self.assert_retired(record)
        self.assert_control_alive()


# ----------------------------------------------------------------- unit level
class FakeApi:
    """Injected kernel surface: a simulated Job PID list with buffer semantics."""

    def __init__(self, pids, signaled=None, active=0):
        self.pids = list(pids)
        self.fail_next = False
        self.queries = []
        self.signaled = signaled or {}
        self.active = active
        self.closed = []

    def query_pids(self, job, capacity):
        self.queries.append(capacity)
        if self.fail_next:
            return ('error', 6)
        if capacity < len(self.pids):
            return ('more', len(self.pids))
        return ('ok', list(self.pids))

    def open_member(self, job, pid):
        return ('ok', OWNER_MOD.Member(pid=pid, handle=1000 + pid, creation=pid * 7,
                                       image='p%d.exe' % pid))

    def accounting(self, job):
        return {'active': self.active, 'total': len(self.pids), 'terminated': 0}

    def wait(self, handle, ms):
        return self.signaled.get(handle, True)

    def exit_code(self, handle):
        return 0


@unittest.skipUnless(WINDOWS, 'Windows-only owner')
class CensusUnitTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(OWNER_MOD, 'scripts/native-job-owner.py is missing')

    def test_overflow_grows_buffer_and_captures_all(self):
        api = FakeApi(range(1, 11))
        census = OWNER_MOD.Census(api, job=None, initial_capacity=1)
        self.assertTrue(census.poll())
        self.assertEqual(sorted(m.pid for m in census.members), list(range(1, 11)))
        self.assertGreaterEqual(census.overflows, 1)
        self.assertGreaterEqual(census.capacity, 10)
        self.assertEqual(census.errors, [])
        self.assertEqual(census.last_valid_live['pids'], list(range(1, 11)))

    def test_failed_query_does_not_erase_earlier_observation(self):
        api = FakeApi([4, 8])
        census = OWNER_MOD.Census(api, job=None, initial_capacity=16)
        self.assertTrue(census.poll())
        before = dict(census.last_valid_live)
        api.fail_next = True
        self.assertFalse(census.poll())
        self.assertEqual(census.last_valid_live, before)
        self.assertEqual(sorted(m.pid for m in census.members), [4, 8])
        self.assertEqual(len(census.errors), 1)
        self.assertEqual(census.errors[0]['kind'], 'PID_LIST_QUERY_FAILED')
        self.assertEqual(census.errors[0]['winerror'], 6)
        api.fail_next = False
        api.pids = [4, 8, 9]
        self.assertTrue(census.poll())
        self.assertEqual(sorted(m.pid for m in census.members), [4, 8, 9])

    def test_unresolvable_overflow_is_an_error_not_an_empty_list(self):
        class Growing(FakeApi):
            def query_pids(self, job, capacity):
                self.queries.append(capacity)
                return ('more', capacity + 1)
        census = OWNER_MOD.Census(Growing([1]), job=None, initial_capacity=1)
        self.assertFalse(census.poll())
        self.assertIsNone(census.last_valid_live)
        self.assertEqual(census.errors[-1]['kind'], 'PID_LIST_OVERFLOW_UNRESOLVED')

    def test_known_member_is_not_reopened(self):
        api = FakeApi([5])
        calls = []
        original = api.open_member
        api.open_member = lambda job, pid: calls.append(pid) or original(job, pid)
        census = OWNER_MOD.Census(api, job=None, initial_capacity=4)
        census.poll()
        census.poll()
        self.assertEqual(calls, [5])


@unittest.skipUnless(WINDOWS, 'Windows-only owner')
class AttestUnitTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(OWNER_MOD, 'scripts/native-job-owner.py is missing')

    def members(self, *pids):
        return [OWNER_MOD.Member(pid=p, handle=1000 + p, creation=p, image='x') for p in pids]

    def test_unsignaled_handle_at_bound_is_incomplete(self):
        api = FakeApi([], signaled={1002: False}, active=0)
        result = OWNER_MOD.attest(api, None, self.members(1, 2), spawn_closed_by='TerminateJobObject',
                                  bound_ms=50)
        self.assertIs(result['attested'], False)
        self.assertEqual(result['status'], 'INCOMPLETE')
        self.assertEqual(result['reasons'], ['HELD_HANDLES_UNSIGNALED_AT_BOUND'])
        self.assertEqual(result['evidence']['unsignaled_handles'], [{'pid': 2, 'creation': 2}])
        self.assertEqual(result['evidence']['accounting']['active'], 0)
        self.assertEqual(result['evidence']['pid_list'], [])

    def test_all_conditions_hold_is_retired(self):
        api = FakeApi([], active=0)
        result = OWNER_MOD.attest(api, None, self.members(1, 2), spawn_closed_by='TerminateJobObject',
                                  bound_ms=50)
        self.assertEqual((result['attested'], result['status'], result['reasons']),
                         (True, 'RETIRED', []))

    def test_spawn_not_closed_accounting_and_pid_list(self):
        api = FakeApi([7], active=1)
        result = OWNER_MOD.attest(api, None, [], spawn_closed_by=None, bound_ms=10)
        self.assertIs(result['attested'], False)
        self.assertEqual(result['reasons'], ['SPAWN_NOT_CLOSED', 'ACTIVE_PROCESSES_NONZERO',
                                             'PID_LIST_NONEMPTY'])

    def test_failed_terminal_queries_never_attest(self):
        api = FakeApi([], active=0)
        api.fail_next = True
        api.accounting = lambda job: {'error': 6}
        result = OWNER_MOD.attest(api, None, [], spawn_closed_by='TerminateJobObject', bound_ms=10)
        self.assertEqual(result['reasons'], ['ACCOUNTING_UNAVAILABLE', 'PID_LIST_UNAVAILABLE'])


class RunApi(FakeApi):
    """The whole kernel surface run() uses, simulated: one Job, a driver (handle DRIVER, pid DRIVER_PID)."""
    DRIVER, DRIVER_PID, SELF = 900, 4242, -1

    def __init__(self, *, pid_script=((),), driver_in_job=True, driver_exit_after=1, active=0, total=1,
                 terminate_ok=True, open_errors=(), fail_queries=0, on_spawn=None, on_accounting=None):
        super().__init__(pid_script[0], active=active)
        self.pid_script, self.total = [list(p) for p in pid_script], total
        self.driver_in_job, self.driver_exit_after = driver_in_job, driver_exit_after
        self.terminate_ok, self.open_errors, self.fail_queries = terminate_ok, set(open_errors), fail_queries
        self.on_spawn, self.on_accounting = on_spawn, on_accounting
        self.driver_waits, self.driver_dead, self.events = 0, False, []

    def creation(self, handle):
        return 11 if handle == self.SELF else 13

    def GetCurrentProcess(self):
        return self.SELF

    def create_job(self):
        return 'JOB'

    def in_job(self, process, job):
        return False if process == self.SELF else self.driver_in_job

    def job_limits(self, job):
        return {'limit_flags': 0x2000, 'peak_job_memory_bytes': 4096}

    def spawn(self, argv, job, stdio, cwd, environment):
        self.events.append('spawn')
        self.environment = environment
        if self.on_spawn:
            self.on_spawn()
        return self.DRIVER, self.DRIVER_PID

    def image(self, handle):
        return 'driver.exe'

    memory = ('ok', {'peak_working_set_bytes': 30 * 1024 * 1024, 'peak_pagefile_bytes': 20 * 1024 * 1024})

    def process_memory(self, handle):
        self.events.append(('process_memory', handle, self.driver_dead))
        return self.memory

    def query_pids(self, job, capacity):
        self.queries.append(capacity)
        if self.fail_queries > 0:
            self.fail_queries -= 1
            return ('error', 6)
        pids = self.pid_script.pop(0) if len(self.pid_script) > 1 else self.pid_script[0]
        if capacity < len(pids):
            self.pid_script.insert(0, pids)
            return ('more', len(pids))
        return ('ok', list(pids))

    def open_member(self, job, pid):
        if pid in self.open_errors:
            return ('error', 5)
        return super().open_member(job, pid)

    def accounting(self, job):
        if self.on_accounting:
            self.on_accounting(self)
        return {'active': self.active, 'total': self.total, 'terminated': 0}

    def terminate_process(self, handle, code):
        self.events.append('terminate_process')
        self.driver_dead = True
        return True

    def terminate_job(self, job, code):
        self.events.append('terminate_job')
        if not self.terminate_ok:
            return False, 5
        self.active, self.pid_script, self.driver_dead = 0, [[]], True
        return True, None

    def wait(self, handle, ms):
        if handle != self.DRIVER:
            return self.signaled.get(handle, True)
        if self.driver_dead:
            return True
        self.driver_waits += 1
        if self.driver_exit_after is not None and self.driver_waits >= self.driver_exit_after:
            self.driver_dead = True
        return self.driver_dead


@unittest.skipUnless(WINDOWS, 'Windows-only owner')
class RunUnitTests(unittest.TestCase):
    """run() over the simulated kernel surface: branches the real-process tests cannot reach on demand."""

    def setUp(self):
        self.assertIsNotNone(OWNER_MOD, 'scripts/native-job-owner.py is missing')
        temporary = tempfile.TemporaryDirectory(prefix='njo-run-')
        self.addCleanup(temporary.cleanup)
        self.dir = Path(temporary.name)
        self.record = self.dir / 'OWNER.json'
        del OWNER_MOD.INTERRUPTED[:]
        self.addCleanup(lambda: OWNER_MOD.INTERRUPTED.__delitem__(slice(None)))

    def run_owner(self, api, cutoff_ms=30000, grace_ms=100, retire_wait_ms=200, profile=None):
        extra = [] if profile is None else ['--profile', profile]
        opts = OWNER_MOD.parse_args(['--run-id', RUN, '--operation-id', OP, '--record', str(self.record),
                                     '--cutoff-ms', str(cutoff_ms), '--grace-ms', str(grace_ms),
                                     '--retire-wait-ms', str(retire_wait_ms)] + extra + ['--', 'driver.exe'])
        return OWNER_MOD.run(opts, api)

    def written(self):
        raw = self.record.read_bytes()
        record = json.loads(raw)
        self.assertEqual(set(record), TOP_KEYS)
        self.assertEqual(raw, canon(record))
        return record, raw

    def test_driver_not_in_job_is_a_recorded_forced_action_and_incomplete(self):
        api = RunApi(driver_in_job=False, active=1, total=1)
        self.assertEqual(self.run_owner(api), EXIT_INCOMPLETE)
        self.assertEqual(api.events, ['spawn', 'terminate_process', 'terminate_job'])
        self.assertEqual(api.driver_waits, 0, 'the driver loop ran for a driver outside the Job')
        record, raw = self.written()
        forced = record['FORCED']
        self.assertEqual(set(forced), FORCED_KEYS)
        self.assertEqual((forced['reason'], forced['trigger'], forced['terminate_returned'],
                          forced['terminate_error']), ('DRIVER_NOT_IN_JOB', None, True, None))
        self.assertEqual(forced['accounting_before']['active'], 1)
        retired = record['RETIRED']
        self.assertEqual((retired['attested'], retired['status']), (False, 'INCOMPLETE'))
        self.assertEqual(retired['reasons'][0], 'DRIVER_NOT_IN_JOB')
        self.assertIs(retired['evidence']['driver_terminate_process_returned'], True)
        self.assertIs(record['driver']['in_job_at_create'], False)
        self.assertEqual(JOIN_MOD.classify(None, raw, RUN, OP)['classification'], 'RETIREMENT_INCOMPLETE')

    def test_terminate_job_failure_is_recorded_and_never_retired(self):
        api = RunApi(pid_script=([RunApi.DRIVER_PID],), driver_exit_after=None, active=1, total=1,
                     terminate_ok=False)
        self.assertEqual(self.run_owner(api, cutoff_ms=60, retire_wait_ms=30), EXIT_INCOMPLETE)
        record, raw = self.written()
        forced = record['FORCED']
        self.assertEqual((forced['reason'], forced['trigger']), ('CUTOFF', 'DEADLINE'))
        self.assertEqual((forced['terminate_returned'], forced['terminate_error']), (False, 5))
        retired = record['RETIRED']
        self.assertIs(retired['attested'], False)
        self.assertIsNone(retired['evidence']['spawn_closed_by'])
        for reason in ('SPAWN_NOT_CLOSED', 'ACTIVE_PROCESSES_NONZERO', 'PID_LIST_NONEMPTY',
                       'HELD_HANDLES_UNSIGNALED_AT_BOUND'):
            self.assertIn(reason, retired['reasons'])
        self.assertEqual(JOIN_MOD.classify(None, raw, RUN, OP)['classification'], 'RETIREMENT_INCOMPLETE')

    def test_member_that_cannot_be_opened_is_unheld_and_rests_on_accounting(self):
        # Listed once (pid 77 cannot be opened), gone by attestation: the owner never held or waited for it.
        api = RunApi(pid_script=([RunApi.DRIVER_PID, 77], []), open_errors={77}, total=2)
        self.assertEqual(self.run_owner(api), EXIT_RETIRED)
        record, raw = self.written()
        self.assertEqual(record['unopened_members'],
                         [{'pid': 77, 'error': 5, 'attempts': 1, 'opened_later': False}])
        self.assertEqual([m['pid'] for m in record['members']], [RunApi.DRIVER_PID])
        self.assertIs(record['RETIRED']['attested'], True)
        self.assertEqual(record['RETIRED']['evidence']['handles_waited'], 1)
        self.assertEqual(record['RETIRED']['evidence']['unheld_members'], 1)
        self.assertEqual((record['census']['total_processes'], record['census']['handles_held'],
                          record['census']['history_complete']), (2, 1, False))

    def test_interrupt_during_the_grace_loop_is_cutoff_now(self):
        def interrupt_once(api):
            if api.driver_dead and not OWNER_MOD.INTERRUPTED:
                OWNER_MOD.INTERRUPTED.append('fixture')
        api = RunApi(pid_script=([RunApi.DRIVER_PID, 5],), active=1, total=2, on_accounting=interrupt_once)
        self.assertEqual(self.run_owner(api, grace_ms=10000), EXIT_RETIRED_FORCED)
        record, _raw = self.written()
        self.assertEqual((record['FORCED']['reason'], record['FORCED']['trigger']), ('CUTOFF', 'INTERRUPT'))
        self.assertIsNotNone(record['timestamps']['driver_exit_mono_ns'])
        self.assertIs(record['RETIRED']['attested'], True)
        self.assertEqual(record['RETIRED']['evidence']['spawn_closed_by'], 'TerminateJobObject')
        self.assertEqual(record['RETIRED']['evidence']['unheld_members'], 0)

    def test_record_path_appearing_after_the_check_is_never_overwritten(self):
        api = RunApi(on_spawn=lambda: self.record.write_bytes(b'appeared\n'))
        self.assertEqual(self.run_owner(api), EXIT_RECORD_WRITE_FAILED)
        self.assertEqual(self.record.read_bytes(), b'appeared\n')

    def test_record_write_failure_is_exit_40(self):
        with mock.patch.object(OWNER_MOD.os, 'fsync', side_effect=OSError(28, 'fixture: no space')):
            self.assertEqual(self.run_owner(RunApi()), EXIT_RECORD_WRITE_FAILED)
        self.assertTrue(self.record.exists(), 'the partial record is kept, not deleted')

    def test_member_cap_is_an_error_not_a_silent_drop(self):
        api = RunApi(pid_script=([RunApi.DRIVER_PID, 1, 2, 3], []), total=4)
        with mock.patch.object(OWNER_MOD, 'MAX_MEMBERS', 2):
            self.assertEqual(self.run_owner(api), EXIT_RETIRED)
        record, _raw = self.written()
        self.assertEqual(len(record['members']), 2)
        capped = [e['pid'] for e in record['census_errors'] if e['kind'] == 'MEMBER_CAP_REACHED']
        self.assertEqual(sorted(capped), [2, 3])
        self.assertEqual(record['RETIRED']['evidence']['unheld_members'], 2)

    def test_census_error_cap_counts_what_it_drops(self):
        api = RunApi(driver_exit_after=7, fail_queries=6)
        with mock.patch.object(OWNER_MOD, 'MAX_CENSUS_ERRORS', 3):
            self.assertEqual(self.run_owner(api), EXIT_RETIRED)
        record, _raw = self.written()
        self.assertEqual(len(record['census_errors']), 3)
        self.assertEqual(record['census']['errors_dropped'], 3)
        self.assertTrue(all(e['kind'] == 'PID_LIST_QUERY_FAILED' for e in record['census_errors']))


    # -- measured profile over the simulated kernel surface
    def test_profile_interval_starts_at_the_operation_start_not_at_spawn(self):
        # A 7 s gap between the operation start and driver creation (injected at Job creation) must be inside
        # the measured interval and reported as start_to_spawn_ns; measuring from spawn would hide it.
        offset = [0]
        real = OWNER_MOD.MONO_NS
        clock = lambda: real() + offset[0]

        class Gap(RunApi):
            def create_job(self):
                offset[0] += 7_000_000_000
                return super().create_job()
        api = Gap()
        with mock.patch.object(OWNER_MOD, 'MONO_NS', clock):
            self.assertEqual(self.run_owner(api, cutoff_ms=60000, profile=PROFILE), EXIT_RETIRED)
        record, raw = self.written()
        measured = record['measured_operation']
        self.assertEqual(set(measured), MEASURED_KEYS)
        self.assertGreaterEqual(measured['start_to_spawn_ns'], 7_000_000_000)
        self.assertGreaterEqual(measured['elapsed_ns'], measured['start_to_spawn_ns'])
        self.assertLess(measured['elapsed_ns'] - measured['start_to_spawn_ns'], 7_000_000_000)
        self.assertEqual(measured['elapsed_ms'], measured['elapsed_ns'] // 1_000_000)
        self.assertLessEqual(record['timestamps']['start_mono_ns'] + measured['elapsed_ns'],
                             record['timestamps']['attested_mono_ns'])
        # The published binding stays on the monotonic clock; the owner never mixes it into perf_counter values.
        self.assertNotEqual(record['operation']['started_monotonic_ns'], record['timestamps']['start_mono_ns'])
        self.assertEqual(JOIN_MOD.classify(None, raw, RUN, OP)['classification'], 'RETIRED_RESULT_MISSING')

    def test_profile_driver_peak_is_read_once_after_the_driver_exited(self):
        api = RunApi()
        self.assertEqual(self.run_owner(api, cutoff_ms=60000, profile=PROFILE), EXIT_RETIRED)
        reads = [e for e in api.events if isinstance(e, tuple) and e[0] == 'process_memory']
        self.assertEqual(reads, [('process_memory', RunApi.DRIVER, True)])
        record, raw = self.written()
        measured = record['measured_operation']
        self.assertEqual(measured['driver_process_peak'],
                         {'peak_working_set_bytes': 30 * 1024 * 1024, 'peak_pagefile_bytes': 20 * 1024 * 1024,
                          'source': 'GetProcessMemoryInfo', 'observed_after_exit': True, 'error': None})
        self.assertIs(measured['within_helper_memory'], True)
        self.assertEqual(measured['peak_job_memory_bytes'], 4096, 'the aggregate Job figure stays separate')
        self.assertEqual(JOIN_MOD.classify(None, raw, RUN, OP)['classification'], 'RETIRED_RESULT_MISSING')

    def test_profile_driver_peak_failure_is_null_with_its_error_never_zero(self):
        for memory, error in ((('error', 5), 5),
                              (('ok', {'peak_working_set_bytes': 0, 'peak_pagefile_bytes': 0}), 'ZERO_READING')):
            with self.subTest(error=error):
                if self.record.exists():
                    self.record.unlink()
                api = RunApi()
                api.memory = memory
                self.assertEqual(self.run_owner(api, cutoff_ms=60000, profile=PROFILE), EXIT_RETIRED)
                record, raw = self.written()
                peak = record['measured_operation']['driver_process_peak']
                self.assertEqual((peak['peak_working_set_bytes'], peak['peak_pagefile_bytes'], peak['error']),
                                 (None, None, error))
                self.assertIs(peak['observed_after_exit'], True)
                self.assertIsNone(record['measured_operation']['within_helper_memory'])
                self.assertEqual(JOIN_MOD.classify(None, raw, RUN, OP)['classification'], 'RETIRED_RESULT_MISSING')

    def test_profile_spawn_failure_has_no_driver_peak(self):
        def fail():
            raise OSError(2, 'CreateProcessW')
        api = RunApi(on_spawn=fail)
        self.assertEqual(self.run_owner(api, cutoff_ms=60000, profile=PROFILE), EXIT_REFUSED)
        record, _raw = self.written()
        peak = record['measured_operation']['driver_process_peak']
        self.assertEqual((peak['peak_working_set_bytes'], peak['error'], peak['observed_after_exit']),
                         (None, 'NO_DRIVER', False))
        self.assertIsNone(record['measured_operation']['within_helper_memory'])
        self.assertFalse(any(isinstance(e, tuple) for e in api.events))

    def test_without_profile_no_process_memory_query_and_no_measurement(self):
        api = RunApi()
        self.assertEqual(self.run_owner(api), EXIT_RETIRED)
        self.assertFalse(any(isinstance(e, tuple) for e in api.events))
        self.assertIsNone(self.written()[0]['measured_operation'])


@unittest.skipUnless(WINDOWS, 'Windows-only owner')
class MeasuredOperationUnitTests(unittest.TestCase):
    """within_time on exact nanoseconds; ms is floor(ns / 1e6) for display only."""
    PEAK = {'peak_working_set_bytes': 1 << 20, 'peak_pagefile_bytes': 1 << 20, 'source': 'GetProcessMemoryInfo',
            'observed_after_exit': True, 'error': None}

    def setUp(self):
        self.assertIsNotNone(OWNER_MOD, 'scripts/native-job-owner.py is missing')

    def measured(self, elapsed_ns, peak=None):
        start = 123_456_789
        return OWNER_MOD.measured_operation(PROFILE, start, start + 5, start + elapsed_ns, 4096, peak or self.PEAK)

    def test_within_time_59999999999_ns_is_true(self):
        measured = self.measured(59_999_999_999)
        self.assertEqual((measured['elapsed_ns'], measured['elapsed_ms'], measured['within_time']),
                         (59_999_999_999, 59_999, True))

    def test_within_time_60000000000_ns_is_true(self):
        measured = self.measured(60_000_000_000)
        self.assertEqual((measured['elapsed_ns'], measured['elapsed_ms'], measured['within_time']),
                         (60_000_000_000, 60_000, True))

    def test_within_time_60000000001_ns_is_false_although_floor_ms_is_60000(self):
        measured = self.measured(60_000_000_001)
        self.assertEqual(measured['elapsed_ms'], 60_000, 'display ms floors')
        self.assertIs(measured['within_time'], False, 'flooring to ms would have reported true')

    def test_start_to_spawn_and_bounds(self):
        measured = self.measured(10)
        self.assertEqual(measured['start_to_spawn_ns'], 5)
        self.assertEqual(measured['bounds'], PROFILE_BOUNDS)
        self.assertEqual(set(measured), MEASURED_KEYS)

    def test_within_helper_memory_is_measured_at_64_mib(self):
        for working_set, expected in ((67_108_864, True), (67_108_865, False), (None, None)):
            with self.subTest(working_set=working_set):
                peak = dict(self.PEAK, peak_working_set_bytes=working_set)
                self.assertIs(self.measured(10, peak)['within_helper_memory'], expected)

    def test_driver_peak_never_read_before_exit(self):
        class Api:
            calls = 0
            def wait(self, handle, ms):
                return False
            def process_memory(self, handle):
                Api.calls += 1
                return ('ok', {'peak_working_set_bytes': 1, 'peak_pagefile_bytes': 1})
        peak = OWNER_MOD.driver_process_peak(Api(), 900)
        self.assertEqual((peak['peak_working_set_bytes'], peak['observed_after_exit'], peak['error']),
                         (None, False, 'DRIVER_NOT_EXITED'))
        self.assertEqual(Api.calls, 0)


@unittest.skipUnless(WINDOWS, 'Windows-only owner')
class DriverPeakAccessTests(unittest.TestCase):
    """Real processes: the memory query on an EXITED process with the access rights the owner relies on."""

    def test_limited_query_handle_reads_an_exited_process_lifetime_peak(self):
        # The child touches 48 MiB, then exits; its lifetime peak must still be readable afterwards.
        proc = subprocess.Popen([sys.executable, '-I', '-c',
                                 'import sys; x = b"\\x01" * (48 << 20); sys.stdin.read()'],
                                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        limited = K32.OpenProcess(0x00100000 | 0x1000, False, proc.pid)  # SYNCHRONIZE | QUERY_LIMITED
        sync_only = K32.OpenProcess(0x00100000, False, proc.pid)  # negative control: SYNCHRONIZE only
        try:
            self.assertTrue(limited and sync_only)
            proc.communicate(b'', timeout=60)
            self.assertTrue(signaled(limited, 5000), 'child did not exit')
            api = OWNER_MOD.Win32Api()
            status, value = api.process_memory(limited)
            self.assertEqual(status, 'ok', value)
            self.assertGreaterEqual(value['peak_working_set_bytes'], 48 << 20)
            self.assertGreaterEqual(value['peak_pagefile_bytes'], 48 << 20)
            self.assertEqual(api.process_memory(sync_only), ('error', 5), 'the query must need a query right')
            peak = OWNER_MOD.driver_process_peak(api, limited)
            self.assertEqual((peak['observed_after_exit'], peak['error']), (True, None))
            self.assertEqual(peak['peak_working_set_bytes'], value['peak_working_set_bytes'])
        finally:
            for handle in (limited, sync_only):
                if handle:
                    K32.CloseHandle(handle)
            if proc.poll() is None:
                proc.kill()
                proc.wait(10)


# ----------------------------------------------------------------- join classifier
def operation_binding(run=RUN, op=OP, owner_pid=1, started=5, creation=7):
    """One owner attempt's operation binding; a second attempt differs in owner_pid/creation/started."""
    return {'schema': 'implementaudit.native-owner-operation.v1', 'run_id': run,
            'operation_id': op, 'owner_pid': owner_pid, 'started_monotonic_ns': started,
            'deadline_monotonic_ns': started + 1000000000, 'cutoff_ms': 1000,
            'owner_creation_filetime': creation, 'performance_profile': None}


def owner_record(attested=True, forced=False, run=RUN, op=OP, operation=None):
    record = {
        'schema': 'implementaudit.native-job-owner', 'schema_version': 1,
        'run_id': run, 'operation_id': op,
        'owner': {'pid': 1, 'in_job': False},
        'job': {'named': False, 'kill_on_job_close': True, 'breakaway_ok': False,
                'silent_breakaway_ok': False, 'limit_flags': 8192},
        'driver': {'pid': 2, 'creation': 3, 'image': 'python.exe', 'in_job_at_create': True,
                   'exit_code': 0},
        'spawn_error': None,
        'cutoff': {'cutoff_ms': 1000, 'grace_ms': 250, 'retire_wait_ms': 5000,
                   'deadline_mono_ns': 10},
        'timestamps': {'start_wall_ns': 1, 'start_mono_ns': 1},
        'FORCED': None,
        'RETIRED': {'attested': attested, 'status': 'RETIRED' if attested else 'INCOMPLETE',
                    'reasons': [] if attested else ['HELD_HANDLES_UNSIGNALED_AT_BOUND'],
                    'evidence': {}},
        'members': [], 'unopened_members': [],
        'census': {'polls': 1, 'pid_list_capacity': 64, 'pid_list_overflows': 0,
                   'history_complete': True, 'total_processes': 1, 'handles_held': 1,
                   'last_valid_live': None, 'errors_dropped': 0},
        'census_errors': [], 'peak_job_memory_bytes': 1, 'measured_operation': None,
        'operation': operation if operation is not None else operation_binding(run, op),
    }
    if forced:
        record['FORCED'] = {'reason': 'CUTOFF', 'trigger': 'DEADLINE', 'requested_wall_ns': 1,
                            'requested_mono_ns': 1, 'offset_ms': 1000, 'accounting_before': {},
                            'terminate_returned': True, 'terminate_error': None,
                            'exit_code_used': 57005}
    return record


def canon(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True) + '\n').encode()


def binding_sha(operation):
    return hashlib.sha256(json.dumps(operation, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True).encode('ascii')).hexdigest()


def result_fields(run=RUN, op=OP, status='COMPLETED_ONE_BOUNDED_ENTRY', unknown=(), interrupted=False,
                  operation=None, **extra):
    """A driver FINAL's decisive fields, bound to the default owner attempt unless `operation` is given."""
    operation = operation_binding() if operation is None else operation
    obj = {'run_id': run, 'operation_id': op, 'status': status, 'unknown': list(unknown),
           'interrupted': interrupted, 'operation': operation, 'operation_sha256': binding_sha(operation)}
    obj.update(extra)
    return obj


def result_record(run=RUN, op=OP, **extra):
    return json.dumps(result_fields(run, op, **extra)).encode()


class JoinTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(JOIN_MOD, 'scripts/native-owner-join.py is missing')

    def classify(self, result, owner):
        out = JOIN_MOD.classify(result, owner, RUN, OP)
        self.assertIn(out['classification'], CLASSES)
        self.assertEqual(out['proceed_without_reconciliation'],
                         out['classification'] == 'RESULT_PRESENT_RETIRED')
        self.assertEqual(out['reconciliation_required'], not out['proceed_without_reconciliation'])
        return out['classification']

    def test_every_class(self):
        cases = [
            (result_record(anything={'opaque': [1, 2]}), canon(owner_record()), 'RESULT_PRESENT_RETIRED'),
            (result_record(), canon(owner_record(forced=True)), 'RESULT_PRESENT_FORCED_RETIRED'),
            (None, canon(owner_record()), 'RETIRED_RESULT_MISSING'),
            (None, canon(owner_record(forced=True)), 'RETIRED_RESULT_MISSING'),
            (result_record(), canon(owner_record(attested=False)), 'RETIREMENT_INCOMPLETE'),
            (None, canon(owner_record(attested=False)), 'RETIREMENT_INCOMPLETE'),
            (result_record(), None, 'UNKNOWN_NO_OWNER_RECORD'),
            (None, None, 'UNKNOWN_NO_OWNER_RECORD'),
            (result_record(run='other'), canon(owner_record()), 'IDENTITY_MISMATCH'),
            (result_record(op='other'), canon(owner_record()), 'IDENTITY_MISMATCH'),
            (result_record(), canon(owner_record(run='other')), 'IDENTITY_MISMATCH'),
            (result_record(), canon(owner_record(op='other')), 'IDENTITY_MISMATCH'),
            (b'{"run_id": "run-0001", "operation_id": "op-0', canon(owner_record()), 'RECORD_INVALID'),
            (b'', canon(owner_record()), 'RECORD_INVALID'),
            (result_record(), canon(owner_record())[:-20], 'RECORD_INVALID'),
            (result_record(), b'', 'RECORD_INVALID'),
            (result_record(status='STOPPED_UNKNOWN', unknown=['TURN_START'], interrupted=True),
             canon(owner_record()), 'RESULT_UNKNOWN_EFFECTS_RETIRED'),
            (result_record(status='REFUSED_BEFORE_RUN'), canon(owner_record()), 'RESULT_NOT_COMPLETED_RETIRED'),
        ]
        seen = set()
        for result, owner, expected in cases:
            with self.subTest(expected=expected, result=result, owner=owner and owner[:40]):
                got = self.classify(result, owner)
                self.assertEqual(got, expected)
                seen.add(got)
        self.assertEqual(seen, CLASSES)

    def test_only_one_class_permits_proceeding(self):
        permitting = set()
        for result in (None, result_record(), b'{', result_record(run='x'),
                       result_record(status='STOPPED_UNKNOWN', unknown=['TURN_START'], interrupted=True),
                       result_record(unknown=['TURN_START']), result_record(interrupted=True),
                       result_record(status='REFUSED_BEFORE_RUN'),
                       result_record(operation=operation_binding(owner_pid=2, started=6, creation=8))):
            for owner in (None, canon(owner_record()), canon(owner_record(forced=True)),
                          canon(owner_record(attested=False)), b'{', canon(owner_record(op='x'))):
                out = JOIN_MOD.classify(result, owner, RUN, OP)
                if out['proceed_without_reconciliation']:
                    permitting.add(out['classification'])
        self.assertEqual(permitting, {'RESULT_PRESENT_RETIRED'})

    def test_result_schema_is_opaque_but_identity_strict(self):
        self.assertEqual(self.classify(json.dumps([1]).encode(), canon(owner_record())), 'RECORD_INVALID')
        self.assertEqual(self.classify(json.dumps({'run_id': RUN}).encode(), canon(owner_record())),
                         'RECORD_INVALID')
        self.assertEqual(self.classify(json.dumps({'run_id': 1, 'operation_id': OP}).encode(),
                                       canon(owner_record())), 'RECORD_INVALID')
        dup = b'{"run_id": "run-0001", "run_id": "run-0001", "operation_id": "op-0001"}'
        self.assertEqual(self.classify(dup, canon(owner_record())), 'RECORD_INVALID')
        self.assertEqual(self.classify(b'{"run_id": "run-0001", "operation_id": "op-0001", "x": NaN}',
                                       canon(owner_record())), 'RECORD_INVALID')
        self.assertEqual(self.classify(result_record() + b'\n{}', canon(owner_record())), 'RECORD_INVALID')
        self.assertEqual(self.classify(b'\xff\xfe', canon(owner_record())), 'RECORD_INVALID')

    def test_profile_measured_operation_shape_is_strict(self):
        def profiled(**changes):
            record = owner_record(operation=dict(operation_binding(), performance_profile=PROFILE))
            peak = {'peak_working_set_bytes': 1 << 20, 'peak_pagefile_bytes': 1 << 20,
                    'source': 'GetProcessMemoryInfo', 'observed_after_exit': True, 'error': None}
            measured = {'elapsed_ns': 10, 'elapsed_ms': 0, 'start_to_spawn_ns': 5, 'peak_job_memory_bytes': 1,
                        'bounds': dict(PROFILE_BOUNDS), 'within_time': True, 'within_memory': True,
                        'driver_process_peak': peak, 'within_helper_memory': True}
            for key, value in changes.items():
                if key.startswith('peak__'):
                    peak[key[6:]] = value
                elif value is KeyError:
                    measured.pop(key)
                else:
                    measured[key] = value
            record['measured_operation'] = measured
            result = result_record(operation=record['operation'], status='CANONICAL_ROTATION_ROTATED')
            return self.classify(result, canon(record))
        self.assertEqual(profiled(), 'RESULT_PRESENT_RETIRED')
        unknown_peak = profiled(peak__peak_working_set_bytes=None, peak__peak_pagefile_bytes=None,
                                peak__error=5, within_helper_memory=None)
        self.assertEqual(unknown_peak, 'RESULT_PRESENT_RETIRED')
        for bad in ({'driver_process_peak': KeyError}, {'within_helper_memory': KeyError},
                    {'elapsed_ns': KeyError}, {'elapsed_ns': 1.5}, {'within_helper_memory': 1},
                    {'within_helper_memory': None}, {'driver_process_peak': None},
                    {'peak__extra': 1}, {'extra': 1}, {'within_time': None}):
            with self.subTest(bad=bad):
                self.assertEqual(profiled(**bad), 'RECORD_INVALID')

    def test_owner_schema_strict(self):
        def mutate(fn):
            record = owner_record()
            fn(record)
            return canon(record)
        bad = [
            mutate(lambda r: r.pop('census_errors')),
            mutate(lambda r: r.__setitem__('extra', 1)),
            mutate(lambda r: r.__setitem__('schema_version', 2)),
            mutate(lambda r: r.__setitem__('schema', 'other')),
            mutate(lambda r: r['RETIRED'].__setitem__('attested', 1)),
            mutate(lambda r: r['RETIRED'].__setitem__('status', 'INCOMPLETE')),
            mutate(lambda r: r['RETIRED'].__setitem__('reasons', ['X'])),
            mutate(lambda r: r.__setitem__('FORCED', {'reason': 'CUTOFF'})),
            mutate(lambda r: r.__setitem__('FORCED', 'yes')),
            json.dumps(owner_record()).encode(),          # valid JSON, not canonical form
            canon(owner_record()).rstrip(b'\n'),           # missing trailing newline
            canon(owner_record()) + canon(owner_record()), # two objects
        ]
        for owner in bad:
            with self.subTest(owner=owner[:60]):
                self.assertEqual(self.classify(result_record(), owner), 'RECORD_INVALID')
        forced = owner_record(forced=True)
        forced['FORCED']['reason'] = 'SOMETHING_ELSE'
        self.assertEqual(self.classify(result_record(), canon(forced)), 'RECORD_INVALID')
        # The owner's DRIVER_NOT_IN_JOB action record is a recognised FORCED reason (its RETIRED is INCOMPLETE).
        escaped = owner_record(attested=False, forced=True)
        escaped['FORCED']['reason'], escaped['FORCED']['trigger'] = 'DRIVER_NOT_IN_JOB', None
        self.assertEqual(self.classify(result_record(), canon(escaped)), 'RETIREMENT_INCOMPLETE')

    def test_demonstrated_unknown_effects_counterexample_never_proceeds(self):
        # Review counterexample: STOPPED_UNKNOWN, unknown TURN_START, interrupted, owner RETIRED without FORCED.
        result = result_record(status='STOPPED_UNKNOWN', unknown=['TURN_START'], interrupted=True)
        out = JOIN_MOD.classify(result, canon(owner_record()), RUN, OP)
        self.assertEqual(out['classification'], 'RESULT_UNKNOWN_EFFECTS_RETIRED', out)
        self.assertIs(out['proceed_without_reconciliation'], False)
        self.assertIs(out['reconciliation_required'], True)

    def test_unknown_or_interrupted_effects_are_their_own_class(self):
        for fields in ({'unknown': ['TURN_START']}, {'interrupted': True},
                       {'status': 'STAGE_A_ONLY_COMPLETED', 'unknown': ['STAGE_A_STARTUP']},
                       {'status': 'REFUSED', 'interrupted': True}):
            with self.subTest(fields=fields):
                self.assertEqual(self.classify(result_record(**fields), canon(owner_record())),
                                 'RESULT_UNKNOWN_EFFECTS_RETIRED')

    def test_a_definite_non_success_result_is_not_completed(self):
        for status in ('REFUSED_BEFORE_RUN', 'REFUSED', 'STOPPED', 'STOPPED_OWNER_REFUSAL',
                       'COMPLETED_WITH_INCOMPLETE_RETIREMENT', 'STAGE_A_ONLY_RETIREMENT_NOT_VERIFIED',
                       'STAGE_A_ONLY_OUT_OF_SCOPE_ATTEMPT_REFUSED', 'completed_one_bounded_entry'):
            with self.subTest(status=status):
                self.assertEqual(self.classify(result_record(status=status), canon(owner_record())),
                                 'RESULT_NOT_COMPLETED_RETIRED')

    def test_only_the_driver_success_statuses_proceed(self):
        self.assertEqual(JOIN_MOD.SUCCESS_STATUSES, {'COMPLETED_ONE_BOUNDED_ENTRY', 'STAGE_A_ONLY_COMPLETED',
                                                     'HEALTH_ONLY_COMPLETED', 'CANONICAL_ROTATION_ROTATED'})
        for status in ('CANONICAL_ROTATION_NOT_TRIGGERED', 'CANONICAL_ROTATION_RECOVERED_PRIOR',
                       'CANONICAL_ROTATION_VERIFIED_WINNER', 'REFUSED_BEFORE_CLAIM_CALL', 'ROTATED'):
            with self.subTest(status=status):
                self.assertEqual(self.classify(result_record(status=status), canon(owner_record())),
                                 'RESULT_NOT_COMPLETED_RETIRED')
        for status in sorted(JOIN_MOD.SUCCESS_STATUSES):
            with self.subTest(status=status):
                # Each success status proceeds only under its own owner operation kind (R3).
                owner = profiled_owner() if status == 'CANONICAL_ROTATION_ROTATED' else owner_record()
                self.assertEqual(self.classify(result_record(status=status, operation=owner['operation']),
                                               canon(owner)), 'RESULT_PRESENT_RETIRED')

    def test_missing_or_malformed_result_fields_are_invalid(self):
        good = result_fields()
        cases = {'no_status': dict(good), 'no_unknown': dict(good), 'no_interrupted': dict(good),
                 'no_operation': dict(good), 'no_operation_sha256': dict(good)}
        for name, field in (('no_status', 'status'), ('no_unknown', 'unknown'), ('no_interrupted', 'interrupted'),
                            ('no_operation', 'operation'), ('no_operation_sha256', 'operation_sha256')):
            del cases[name][field]
        for name, field, value in (('status_int', 'status', 1), ('status_empty', 'status', ''),
                                   ('unknown_str', 'unknown', 'TURN_START'), ('unknown_ints', 'unknown', [1]),
                                   ('unknown_null', 'unknown', None), ('interrupted_int', 'interrupted', 0),
                                   ('interrupted_null', 'interrupted', None), ('operation_null', 'operation', None),
                                   ('operation_str', 'operation', 'x'), ('sha_upper', 'operation_sha256',
                                                                         binding_sha(operation_binding()).upper()),
                                   ('sha_short', 'operation_sha256', 'ab'), ('sha_null', 'operation_sha256', None)):
            cases[name] = dict(good, **{field: value})
        for name, obj in cases.items():
            with self.subTest(case=name):
                self.assertEqual(self.classify(json.dumps(obj).encode(), canon(owner_record())), 'RECORD_INVALID')

    def test_result_is_bound_to_the_owner_instance(self):
        attempt_a = operation_binding(owner_pid=1, started=5, creation=7)
        attempt_b = operation_binding(owner_pid=2, started=9, creation=8)
        # Review counterexample: attempt A's result with attempt B's owner record (same run/operation ids).
        out = JOIN_MOD.classify(result_record(operation=attempt_a), canon(owner_record(operation=attempt_b)),
                                RUN, OP)
        self.assertEqual(out['classification'], 'IDENTITY_MISMATCH', out)
        self.assertIs(out['proceed_without_reconciliation'], False)
        # Positive control: the same result with its own attempt's record proceeds.
        self.assertEqual(self.classify(result_record(operation=attempt_a), canon(owner_record(operation=attempt_a))),
                         'RESULT_PRESENT_RETIRED')
        # The digest must verify against the owner's binding, not merely be well formed.
        forged = result_fields(operation=attempt_a, operation_sha256=binding_sha(attempt_b))
        self.assertEqual(self.classify(json.dumps(forged).encode(), canon(owner_record(operation=attempt_a))),
                         'IDENTITY_MISMATCH')
        # Exact equality: a JSON true is not the integer 1, a missing key is not a null.
        typed = dict(attempt_a, owner_creation_filetime=True)
        self.assertEqual(self.classify(result_record(operation=typed), canon(owner_record(operation=attempt_a))),
                         'IDENTITY_MISMATCH')
        partial = {k: v for k, v in attempt_a.items() if k != 'performance_profile'}
        self.assertEqual(self.classify(result_record(operation=partial), canon(owner_record(operation=attempt_a))),
                         'IDENTITY_MISMATCH')

    def test_binding_canonical_form_is_the_binding_module_s(self):
        self.assertIsNotNone(BINDING_MOD, 'scripts/native-owner-binding.py is missing')
        for value in (operation_binding(), operation_binding(run='ré', op='o"\\', owner_pid=2**40)):
            with self.subTest(value=value):
                self.assertEqual(JOIN_MOD.binding_canonical(value), BINDING_MOD.canonical_v1(value).encode('ascii'))

    def test_cli_reads_paths_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / 'OWNER.json').write_bytes(canon(owner_record()))
            (tmp / 'RESULT.json').write_bytes(result_record())
            before = sorted(p.name for p in tmp.iterdir())
            argv = [sys.executable, '-I', str(JOIN), '--run-id', RUN, '--operation-id', OP,
                    '--result', str(tmp / 'RESULT.json'), '--owner-record', str(tmp / 'OWNER.json')]
            done = subprocess.run(argv, capture_output=True, timeout=30)
            self.assertEqual(done.returncode, 0, done.stderr)
            out = json.loads(done.stdout)
            self.assertEqual(out['classification'], 'RESULT_PRESENT_RETIRED')
            self.assertIs(out['proceed_without_reconciliation'], True)
            self.assertEqual((out['run_id'], out['operation_id']), (RUN, OP))
            done = subprocess.run(argv[:-1] + [str(tmp / 'absent.json')], capture_output=True, timeout=30)
            self.assertEqual(json.loads(done.stdout)['classification'], 'UNKNOWN_NO_OWNER_RECORD')
            done = subprocess.run(argv[:-1] + [str(tmp)], capture_output=True, timeout=30)
            self.assertEqual(json.loads(done.stdout)['classification'], 'RECORD_INVALID')
            self.assertEqual(sorted(p.name for p in tmp.iterdir()), before)


def profiled_peak(working_set=1 << 20, pagefile=1 << 20, error=None, observed=True):
    return {'peak_working_set_bytes': working_set, 'peak_pagefile_bytes': pagefile,
            'source': 'GetProcessMemoryInfo', 'observed_after_exit': observed, 'error': error}


def profiled_owner(elapsed_ns=10, peak_job=1, peak=None, **measured_changes):
    """A deterministic-profile owner record whose measured_operation is consistent with its own numbers."""
    peak = profiled_peak() if peak is None else peak
    working_set = peak['peak_working_set_bytes']
    record = owner_record(operation=dict(operation_binding(), performance_profile=PROFILE))
    record['peak_job_memory_bytes'] = peak_job
    record['measured_operation'] = dict({
        'elapsed_ns': elapsed_ns, 'elapsed_ms': elapsed_ns // 1_000_000, 'start_to_spawn_ns': min(5, elapsed_ns),
        'peak_job_memory_bytes': peak_job, 'bounds': dict(PROFILE_BOUNDS),
        'within_time': elapsed_ns <= 60_000_000_000,
        'within_memory': peak_job is not None and peak_job <= 201326592,
        'driver_process_peak': peak,
        'within_helper_memory': None if working_set is None else working_set <= 67108864}, **measured_changes)
    return record


def rotated(owner, **extra):
    return result_record(status='CANONICAL_ROTATION_ROTATED', operation=owner['operation'], **extra)


class JoinMeasuredResultsTests(unittest.TestCase):
    """R2: measured results are recomputed and must be consistent; they are evidence, not a proceed gate."""

    def join(self, owner, result=None):
        out = JOIN_MOD.classify(rotated(owner) if result is None else result, canon(owner), RUN, OP)
        self.assertIn(out['classification'], CLASSES)
        return out

    def test_consistent_in_bounds_proceeds_and_reports_true(self):
        out = self.join(profiled_owner())
        self.assertEqual((out['classification'], out['measured_within_bounds']), ('RESULT_PRESENT_RETIRED', True))

    def test_consistent_out_of_bounds_is_not_a_gate_but_is_reported_false(self):
        cases = {'time': dict(elapsed_ns=60_000_000_001),
                 'memory': dict(peak_job=201326593),
                 'helper': dict(peak=profiled_peak(working_set=67108865)),
                 'all': dict(elapsed_ns=61_000_000_000, peak_job=201326593, peak=profiled_peak(working_set=67108865))}
        for name, changes in cases.items():
            with self.subTest(case=name):
                owner = profiled_owner(**changes)
                out = self.join(owner)
                # DECISION: performance evidence only; proceed is unaffected and the field says false.
                self.assertEqual(out['classification'], 'RESULT_PRESENT_RETIRED', out)
                self.assertIs(out['proceed_without_reconciliation'], True)
                self.assertIs(out['measured_within_bounds'], False)

    def test_unknown_measured_value_reports_null(self):
        unknown_peak = profiled_owner(peak=profiled_peak(working_set=None, pagefile=None, error='DRIVER_NOT_EXITED',
                                                         observed=False))
        unknown_job = profiled_owner(peak_job=None)
        for owner in (unknown_peak, unknown_job):
            out = self.join(owner)
            self.assertEqual(out['classification'], 'RESULT_PRESENT_RETIRED', out)
            self.assertIsNone(out['measured_within_bounds'])
        self.assertIs(unknown_job['measured_operation']['within_memory'], False, 'the owner records false, not null')
        # No profile, or no valid owner record: null.
        plain = JOIN_MOD.classify(result_record(), canon(owner_record()), RUN, OP)
        self.assertEqual(plain['classification'], 'RESULT_PRESENT_RETIRED')
        self.assertIsNone(plain['measured_within_bounds'])
        self.assertIsNone(JOIN_MOD.classify(result_record(), b'{', RUN, OP)['measured_within_bounds'])
        self.assertIsNone(JOIN_MOD.classify(result_record(), None, RUN, OP)['measured_within_bounds'])

    def test_inconsistent_mistyped_or_negative_measured_results_are_invalid(self):
        def mutate(fn, **changes):
            owner = profiled_owner(**changes)
            fn(owner['measured_operation'], owner)
            return owner

        def setm(key, value):
            return lambda m, o: m.__setitem__(key, value)

        def setp(key, value):
            return lambda m, o: m['driver_process_peak'].__setitem__(key, value)

        def setb(key, value):
            return lambda m, o: m['bounds'].__setitem__(key, value)
        bad = {
            # review counterexample: every within_* false with in-bounds numbers, still ROTATED
            'all_within_false': lambda m, o: m.update(within_time=False, within_memory=False,
                                                      within_helper_memory=False),
            'within_time_false': setm('within_time', False),
            'within_time_true_over': mutate(setm('within_time', True), elapsed_ns=60_000_000_001),
            'within_memory_false': setm('within_memory', False),
            'within_memory_true_over': mutate(setm('within_memory', True), peak_job=201326593),
            'within_memory_true_unknown': mutate(setm('within_memory', True), peak_job=None),
            'within_memory_null': setm('within_memory', None),
            'helper_false': setm('within_helper_memory', False),
            'helper_true_over': mutate(setm('within_helper_memory', True), peak=profiled_peak(working_set=67108865)),
            'helper_true_with_huge_string': lambda m, o: m['driver_process_peak'].update(
                peak_working_set_bytes='huge'),
            'helper_null_with_peak': setm('within_helper_memory', None),
            'helper_bool_without_peak': mutate(setm('within_helper_memory', True), peak=profiled_peak(
                working_set=None, pagefile=None, error=5)),
            'error_with_peak': setp('error', 5),
            'error_float': mutate(setp('error', 1.5), peak=profiled_peak(working_set=None, pagefile=None, error=5)),
            'pagefile_without_working_set': setp('peak_working_set_bytes', None),
            'zero_working_set': setp('peak_working_set_bytes', 0),
            'peak_observed_false_with_values': setp('observed_after_exit', False),
            'peak_source': setp('source', 'guessed'),
            'negative_elapsed': lambda m, o: m.update(elapsed_ns=-1, elapsed_ms=-1),
            'bool_elapsed': setm('elapsed_ns', True),
            'float_elapsed': setm('elapsed_ns', 10.0),
            'elapsed_ms_inconsistent': setm('elapsed_ms', 7),
            'spawn_after_elapsed': setm('start_to_spawn_ns', 11),
            'spawn_negative': setm('start_to_spawn_ns', -5),
            'peak_job_negative': lambda m, o: (m.__setitem__('peak_job_memory_bytes', -1),
                                               o.__setitem__('peak_job_memory_bytes', -1)),
            'peak_job_differs_from_record': setm('peak_job_memory_bytes', 2),
            'record_peak_job_string': lambda m, o: o.__setitem__('peak_job_memory_bytes', '1'),
            'bounds_junk': setm('bounds', 'junk'),
            'bounds_list': setm('bounds', [60000]),
            'bounds_off_by_one': setb('time_ms', 60001),
            'bounds_memory_raised': setb('memory_bytes', 1 << 40),
            'bounds_bool': setb('helper_peak_working_set_bytes', True),
            'bounds_extra': setb('extra', 1),
            'bounds_float': setb('time_ms', 60000.0),
        }
        for name, change in bad.items():
            with self.subTest(case=name):
                owner = change if isinstance(change, dict) else mutate(change)
                out = self.join(owner)
                self.assertEqual(out['classification'], 'RECORD_INVALID', (name, out))
                self.assertIs(out['proceed_without_reconciliation'], False)
                self.assertIsNone(out['measured_within_bounds'])


class JoinOperationKindTests(unittest.TestCase):
    """R3: a success status is a success only of its own driver kind under its own owner operation kind."""

    def test_rotated_requires_the_deterministic_profile(self):
        plain = owner_record()
        out = JOIN_MOD.classify(result_record(status='CANONICAL_ROTATION_ROTATED'), canon(plain), RUN, OP)
        self.assertEqual(out['classification'], 'IDENTITY_MISMATCH', out)
        self.assertIs(out['proceed_without_reconciliation'], False)
        profiled = profiled_owner()
        self.assertEqual(JOIN_MOD.classify(rotated(profiled), canon(profiled), RUN, OP)['classification'],
                         'RESULT_PRESENT_RETIRED')

    def test_health_successes_require_a_null_profile(self):
        profiled = profiled_owner()
        for status in ('COMPLETED_ONE_BOUNDED_ENTRY', 'STAGE_A_ONLY_COMPLETED', 'HEALTH_ONLY_COMPLETED'):
            with self.subTest(status=status):
                result = result_record(status=status, operation=profiled['operation'])
                out = JOIN_MOD.classify(result, canon(profiled), RUN, OP)
                self.assertEqual(out['classification'], 'IDENTITY_MISMATCH', out)
                self.assertIs(out['proceed_without_reconciliation'], False)
                self.assertEqual(JOIN_MOD.classify(result_record(status=status), canon(owner_record()), RUN, OP)
                                 ['classification'], 'RESULT_PRESENT_RETIRED')

    def test_non_success_statuses_keep_their_classes_under_either_kind(self):
        profiled = profiled_owner()
        for status in ('REFUSED_BEFORE_CLAIM_CALL', 'REFUSED_BEFORE_RUN', 'CANONICAL_ROTATION_NOT_TRIGGERED'):
            with self.subTest(status=status):
                for owner in (owner_record(), profiled):
                    out = JOIN_MOD.classify(result_record(status=status, operation=owner['operation']),
                                            canon(owner), RUN, OP)
                    self.assertEqual(out['classification'], 'RESULT_NOT_COMPLETED_RETIRED')

    def test_kind_mismatch_never_proceeds_even_with_a_forced_or_incomplete_owner(self):
        for owner in (owner_record(forced=True), owner_record(attested=False)):
            out = JOIN_MOD.classify(result_record(status='CANONICAL_ROTATION_ROTATED'), canon(owner), RUN, OP)
            self.assertEqual(out['classification'], 'IDENTITY_MISMATCH')


class JoinOptionalResultFieldTests(unittest.TestCase):
    """R8 / R6: journal_write_failures and setup_uncertain are typed when present and gate the proceed class."""

    def classify(self, **extra):
        return JOIN_MOD.classify(result_record(**extra), canon(owner_record()), RUN, OP)

    def test_journal_write_failures(self):
        self.assertEqual(self.classify(journal_write_failures=0)['classification'], 'RESULT_PRESENT_RETIRED')
        for value in (1, 7):
            out = self.classify(journal_write_failures=value)
            self.assertEqual(out['classification'], 'RESULT_NOT_COMPLETED_RETIRED', out)
            self.assertIs(out['proceed_without_reconciliation'], False)
        stage_a = self.classify(status='STAGE_A_ONLY_COMPLETED', journal_write_failures=1)
        self.assertEqual(stage_a['classification'], 'RESULT_NOT_COMPLETED_RETIRED')
        for value in (-1, True, '1', 1.5, None, [1]):
            with self.subTest(value=value):
                self.assertEqual(self.classify(journal_write_failures=value)['classification'], 'RECORD_INVALID')

    def test_setup_uncertain(self):
        self.assertEqual(self.classify(setup_uncertain=[])['classification'], 'RESULT_PRESENT_RETIRED')
        out = self.classify(status='SETUP_FAILED_RESOURCES_UNCERTAIN', setup_uncertain=['NATIVE_SELECTION'])
        self.assertEqual(out['classification'], 'RESULT_UNKNOWN_EFFECTS_RETIRED', out)
        out = self.classify(setup_uncertain=['X'])
        self.assertEqual(out['classification'], 'RESULT_UNKNOWN_EFFECTS_RETIRED')
        for value in ('X', [1], None, {}, True):
            with self.subTest(value=value):
                self.assertEqual(self.classify(setup_uncertain=value)['classification'], 'RECORD_INVALID')


DEEP = '\u0000DEEP\u0000'
DEEP_BYTES = b'[' * 60000 + b']' * 60000
WRONG = ([], {}, [[1]], {'a': {'b': []}}, 0, -1, 1.5, None, True, False, 'x', 2 ** 70, DEEP)


def encoded(value, *, canonical_form):
    raw = canon(value) if canonical_form else json.dumps(value, sort_keys=True).encode()
    return raw.replace(json.dumps(DEEP).encode(), DEEP_BYTES)


def paths(obj, prefix=()):
    """Every key path of the strictly validated owner/result structure (dict members, recursively)."""
    for key, value in obj.items():
        yield prefix + (key,)
        if type(value) is dict and key not in ('owner', 'job', 'cutoff', 'timestamps', 'census', 'evidence',
                                               'accounting_before', 'driver'):
            yield from paths(value, prefix + (key,))


def replaced(obj, path, value):
    obj = json.loads(json.dumps(obj))
    target = obj
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return obj


def legitimately_valid(kind, path, original, value):
    """Substitutions that are schema-valid values, not wrong types (proceed may legitimately stay true)."""
    if type(value) is type(original) and value == original:
        return True
    if kind == 'result':
        return ((path == ('journal_write_failures',) and type(value) is int and value == 0)
                or (path == ('setup_uncertain',) and value == []))
    if path in OPAQUE_OWNER_PATHS and type(value) is type(original):
        return True  # an opaque member of the right type (its contents are the owner's evidence, not decided on)
    if kind == 'plain_owner':
        return nullable_object(path, value) or (
            path == ('peak_job_memory_bytes',) and (value is None or (type(value) is int and value >= 0)))
    if path == ('measured_operation', 'start_to_spawn_ns'):  # null or 0..elapsed_ns (10) is consistent
        return value is None or (type(value) is int and 0 <= value <= 10)
    if path == ('measured_operation', 'driver_process_peak', 'peak_pagefile_bytes'):  # no bound on it
        return type(value) is int and value > 0
    return nullable_object(path, value)


def nullable_object(path, value):
    return path in (('spawn_error',), ('driver',), ('FORCED',)) and (value is None or type(value) is dict)         and not (path == ('FORCED',) and value is not None)


OPAQUE_OWNER_PATHS = {('owner',), ('job',), ('cutoff',), ('timestamps',), ('census',), ('members',),
                      ('unopened_members',), ('census_errors',), ('driver',), ('RETIRED', 'evidence')}


class JoinNeverRaisesFuzzTests(unittest.TestCase):
    """R1: wrong-typed values in every validated field of the owner record, the result and journal lines
    always classify (never raise, never through the unexpected-exception net) and never proceed."""

    def check(self, out, label, allow_proceed=False):
        self.assertIn(out['classification'], CLASSES, label)
        self.assertFalse(any(JOIN_MOD.UNEXPECTED in r for r in out['reasons']), (label, out['reasons']))
        if not allow_proceed:
            self.assertIs(out['proceed_without_reconciliation'], False, (label, out))

    def owners(self):
        forced = owner_record(forced=True)
        return (('plain_owner', owner_record(), result_fields()),
                ('profiled_owner', profiled_owner(),
                 result_fields(status='CANONICAL_ROTATION_ROTATED', operation=profiled_owner()['operation'])),
                ('forced_owner', forced, result_fields()))

    def test_owner_record_fields(self):
        count = 0
        for kind, owner, result in self.owners():
            raw_result = json.dumps(result).encode()
            for path in paths(owner):
                original = owner
                for key in path:
                    original = original[key]
                for value in WRONG:
                    label = (kind, path, value if value is not DEEP else 'DEEP')
                    out = JOIN_MOD.classify(raw_result, encoded(replaced(owner, path, value), canonical_form=True),
                                            RUN, OP)
                    self.check(out, label, allow_proceed=legitimately_valid(kind, path, original, value))
                    count += 1
        self.assertGreater(count, 1000)

    def test_result_fields(self):
        extra = dict(result_fields(), journal_write_failures=0, setup_uncertain=[])
        for kind, owner, base in self.owners():
            base = dict(base, journal_write_failures=0, setup_uncertain=[])
            for path in paths(base):
                original = base
                for key in path:
                    original = original[key]
                for value in WRONG:
                    label = (kind, path, value if value is not DEEP else 'DEEP')
                    raw = encoded(replaced(base, path, value), canonical_form=False)
                    allowed = legitimately_valid('result', path, original, value)
                    self.check(JOIN_MOD.classify(raw, canon(owner), RUN, OP), label, allow_proceed=allowed)
                    journal = OPENED + raw + b'\n'
                    self.check(JOIN_MOD.classify_journal(journal, canon(owner), RUN, OP), label,
                               allow_proceed=allowed)
        self.assertTrue(extra)

    def test_journal_lines(self):
        final = journal_line('FINAL', **result_fields())
        lines = [encoded({'kind': value}, canonical_form=False) + b'\n' for value in WRONG] + [
            encoded({'kind': 'EVENT', 'value': DEEP}, canonical_form=False) + b'\n',
            DEEP_BYTES + b'\n', b'1\n', b'null\n', b'"FINAL"\n', b'[{"kind": "FINAL"}]\n',
            ('{"kind": "FINAL", "n": 1' + '0' * 5000 + '}\n').encode()]
        for line in lines:
            try:  # a whole non-FINAL object line before a valid FINAL is opaque journal content
                opaque = type(json.loads(line)) is dict and json.loads(line).get('kind') != 'FINAL'
            except (ValueError, RecursionError):
                opaque = False
            for index, journal in enumerate((OPENED + line + final, OPENED + line, OPENED + final[:-1] + line)):
                self.check(JOIN_MOD.classify_journal(journal, canon(owner_record()), RUN, OP), line[:40],
                           allow_proceed=opaque and index == 0)
        for value in WRONG:  # the FINAL's own kind field wrong-typed: no FINAL, or an invalid line
            line = encoded(dict(result_fields(), kind=value), canonical_form=False) + b'\n'
            self.check(JOIN_MOD.classify_journal(OPENED + line, canon(owner_record()), RUN, OP), value)
        # Non-bytes inputs are content too.
        for journal in ('text', 5, [b'x'], {'kind': 'FINAL'}):
            self.check(JOIN_MOD.classify_journal(journal, canon(owner_record()), RUN, OP), journal)
        for record in ('text', 5, [b'x']):
            self.check(JOIN_MOD.classify(record, canon(owner_record()), RUN, OP), record)
            self.check(JOIN_MOD.classify(result_record(), record, RUN, OP), record)


def journal_line(kind, **fields):
    return (json.dumps(dict(fields, kind=kind), sort_keys=True, separators=(',', ':')) + '\n').encode()


def driver_journal(*lines):
    return b''.join(lines)


OPENED = journal_line('JOURNAL_OPENED', schema='implementaudit.native-health-entry-journal.v1', pid=7)
FINAL = journal_line('FINAL', **result_fields(status='STAGE_A_ONLY_COMPLETED'))
REFUSED_FINAL = journal_line('FINAL', **result_fields(status='REFUSED_BEFORE_RUN'))


class JoinJournalTests(unittest.TestCase):
    """The driver journal (JSONL) as the RESULT: its single FINAL line is the result, never reconstructed."""

    def setUp(self):
        self.assertTrue(hasattr(JOIN_MOD, 'classify_journal'), 'native-owner-join.py has no journal input')

    def classify(self, journal, owner=None):
        owner = canon(owner_record()) if owner is None else owner
        out = JOIN_MOD.classify_journal(journal, owner, RUN, OP)
        self.assertIn(out['classification'], CLASSES)
        return out

    def test_single_final_is_the_result(self):
        out = self.classify(driver_journal(OPENED, journal_line('EVENT'), FINAL))
        self.assertEqual(out['classification'], 'RESULT_PRESENT_RETIRED')
        self.assertEqual(out['result_record'], 'valid')
        forced = self.classify(driver_journal(OPENED, FINAL), canon(owner_record(forced=True)))
        self.assertEqual(forced['classification'], 'RESULT_PRESENT_FORCED_RETIRED')
        refused = self.classify(driver_journal(OPENED, REFUSED_FINAL))
        self.assertEqual(refused['classification'], 'RESULT_NOT_COMPLETED_RETIRED')
        self.assertIs(refused['proceed_without_reconciliation'], False)

    def test_absent_or_final_less_journal_is_a_missing_result(self):
        for journal in (None, b'', driver_journal(OPENED), driver_journal(OPENED, journal_line('EVENT'))):
            with self.subTest(journal=journal):
                out = self.classify(journal)
                self.assertEqual(out['classification'], 'RETIRED_RESULT_MISSING')
                self.assertEqual(out['result_record'], 'absent')

    def test_torn_unparseable_or_ambiguous_journal_is_invalid(self):
        cases = {
            'torn_final': driver_journal(OPENED, FINAL[:-12]),
            'torn_tail_without_final': driver_journal(OPENED, journal_line('EVENT')[:-5]),
            'final_without_newline': driver_journal(OPENED, FINAL[:-1]),
            'unparseable_middle': driver_journal(OPENED, b'{not json}\n', FINAL),
            'two_finals': driver_journal(OPENED, FINAL, FINAL),
            'final_not_last': driver_journal(OPENED, FINAL, journal_line('EVENT')),
            'non_object_line': driver_journal(OPENED, b'[1]\n', FINAL),
            'duplicate_key_line': driver_journal(OPENED, b'{"kind":"FINAL","kind":"FINAL"}\n'),
            'not_utf8': driver_journal(OPENED, b'\xff\xfe\n'),
            'final_without_identity': driver_journal(OPENED, journal_line('FINAL', status='X')),
        }
        for name, journal in cases.items():
            with self.subTest(case=name):
                out = self.classify(journal)
                self.assertEqual(out['classification'], 'RECORD_INVALID', out)
                self.assertFalse(out['proceed_without_reconciliation'])

    def test_final_identity_is_checked(self):
        other = journal_line('FINAL', **result_fields(run='other'))
        self.assertEqual(self.classify(driver_journal(OPENED, other))['classification'], 'IDENTITY_MISMATCH')
        attempt_b = operation_binding(owner_pid=2, started=9, creation=8)
        out = self.classify(driver_journal(OPENED, FINAL), canon(owner_record(operation=attempt_b)))
        self.assertEqual(out['classification'], 'IDENTITY_MISMATCH', out)
        unbound = journal_line('FINAL', **dict(result_fields(), operation=None, operation_sha256=None))
        self.assertEqual(self.classify(driver_journal(OPENED, unbound))['classification'], 'RECORD_INVALID')

    def test_owner_classes_still_apply(self):
        self.assertEqual(self.classify(driver_journal(OPENED, FINAL), b'')['classification'], 'RECORD_INVALID')
        out = JOIN_MOD.classify_journal(driver_journal(OPENED, FINAL), None, RUN, OP)
        self.assertEqual(out['classification'], 'UNKNOWN_NO_OWNER_RECORD')
        out = self.classify(driver_journal(OPENED), canon(owner_record(attested=False)))
        self.assertEqual(out['classification'], 'RETIREMENT_INCOMPLETE')

    def test_cli_takes_the_journal(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / 'OWNER.json').write_bytes(canon(owner_record()))
            (tmp / 'journal.jsonl').write_bytes(driver_journal(OPENED, FINAL))
            before = sorted(p.name for p in tmp.iterdir())
            base = [sys.executable, '-I', str(JOIN), '--run-id', RUN, '--operation-id', OP,
                    '--owner-record', str(tmp / 'OWNER.json')]
            done = subprocess.run(base + ['--result-journal', str(tmp / 'journal.jsonl')],
                                  capture_output=True, timeout=30)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(json.loads(done.stdout)['classification'], 'RESULT_PRESENT_RETIRED')
            done = subprocess.run(base + ['--result-journal', str(tmp / 'absent.jsonl')],
                                  capture_output=True, timeout=30)
            self.assertEqual(json.loads(done.stdout)['classification'], 'RETIRED_RESULT_MISSING')
            done = subprocess.run(base + ['--result-journal', str(tmp)], capture_output=True, timeout=30)
            self.assertEqual(json.loads(done.stdout)['classification'], 'RECORD_INVALID')
            both = subprocess.run(base + ['--result-journal', str(tmp / 'journal.jsonl'),
                                          '--result', str(tmp / 'journal.jsonl')], capture_output=True, timeout=30)
            self.assertEqual(both.returncode, 2)
            self.assertEqual(sorted(p.name for p in tmp.iterdir()), before)


if __name__ == '__main__':
    unittest.main()
