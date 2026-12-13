#!/usr/bin/env python3
"""Finite controls for current test observers; no product/native authority.

Load the actual observer definitions without launching their containing fixture
campaigns. Integration banks separately exercise the real timeout callers.
"""
import ast
import errno
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def owner_function(relative, name):
    path = ROOT / relative
    nodes = [node for node in ast.parse(path.read_text()).body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(nodes) != 1:
        raise AssertionError('expected one current observer: ' + relative + ':' + name)
    scope = dict(Path=Path, os=os, re=re, subprocess=subprocess)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), scope)
    return scope[name]


PROC_OWNERS = [
    ('continuity', owner_function('tests/work-graph-continuity-cases.py', 'recorded_process_running')),
    ('turn-disposition', owner_function('tests/turn-disposition-cases.py', 'recorded_process_running')),
]
PS_OWNER = owner_function('tests/helper-reachability-successor.py', 'posix_recorded_process_running')
KILL_OWNERS = [
    ('tests/R000B-R001E-review-heldouts.test.sh', 'expect_no_pid'),
    ('tests/scarce-resource-rehearsal-contract.test.sh', 'must_not_leave_pid'),
]


class ProcObservationControls(unittest.TestCase):
    def test_open_or_read_disappearance_is_received(self):
        for name, observe in PROC_OWNERS:
            for error in (FileNotFoundError(errno.ENOENT, 'gone before open'),
                          ProcessLookupError(errno.ESRCH, 'gone after open')):
                with self.subTest(owner=name, error=type(error).__name__), \
                     mock.patch.object(Path, 'exists', side_effect=AssertionError('no exists/read race')), \
                     mock.patch.object(Path, 'read_text', side_effect=error) as read:
                    self.assertFalse(observe(12345))
                    read.assert_called_once_with()

    def test_live_states_refuse_and_terminal_states_are_nonrunning(self):
        for name, observe in PROC_OWNERS:
            for state in ('R', 'S', 'D', 'T', 't', 'I', 'Q', 'Z', 'X'):
                with self.subTest(owner=name, state=state), \
                     mock.patch.object(Path, 'read_text', return_value='Name:\tfixture\nState:\t' + state + '\n'):
                    self.assertEqual(observe(12345), state not in ('Z', 'X'))
                    if state not in ('Z', 'X'):
                        with self.assertRaises(AssertionError):
                            self.assertFalse(observe(12345), 'live process cannot pass retirement')

    def test_permission_io_and_decoding_errors_remain_errors(self):
        for name, observe in PROC_OWNERS:
            for error in (PermissionError(errno.EPERM, 'permission'),
                          PermissionError(errno.EACCES, 'access'), OSError(errno.EIO, 'I/O'),
                          UnicodeDecodeError('utf-8', b'\xff', 0, 1, 'invalid')):
                with self.subTest(owner=name, error=repr(error)), \
                     mock.patch.object(Path, 'read_text', side_effect=error):
                    with self.assertRaises(type(error)) as caught:
                        observe(12345)
                    self.assertIs(caught.exception, error)

    def test_missing_truncated_and_ambiguous_states_do_not_pass(self):
        for name, observe in PROC_OWNERS:
            for raw in ('', 'Name:\tfixture\n', 'State:\n', 'State: ZZ\n', 'State: 0\n',
                        'State: Z\nState: S\n', 'State: Z\nState: Z\n'):
                with self.subTest(owner=name, raw=raw), mock.patch.object(Path, 'read_text', return_value=raw):
                    with self.assertRaises(ValueError):
                        observe(12345)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'real Linux proc observation')
    def test_owned_live_child_refuses_and_reaped_child_is_absent(self):
        process = subprocess.Popen([sys.executable, '-I', '-S', '-B', '-c',
                                    'import sys; sys.stdin.buffer.read(1)'], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for name, observe in [*PROC_OWNERS, ('ps', PS_OWNER)]:
                with self.subTest(owner=name, phase='live'):
                    self.assertTrue(observe(process.pid))
                    with self.assertRaises(AssertionError):
                        self.assertFalse(observe(process.pid), 'live owned child must fail retirement')
            process.communicate(b'x', timeout=5)
            self.assertEqual(process.returncode, 0)
            for name, observe in [*PROC_OWNERS, ('ps', PS_OWNER)]:
                with self.subTest(owner=name, phase='reaped'):
                    self.assertFalse(observe(process.pid))
        finally:
            if process.poll() is None:
                process.kill()
            process.communicate(timeout=5)


@unittest.skipUnless(os.name == 'posix', 'POSIX embedded kill0 observers')
class KillObservationControls(unittest.TestCase):
    def observe(self, relative, name, effect):
        path = ROOT / relative
        source = path.read_text().split(name + '() {', 1)[1].split("<<'PY'", 1)[1]
        body = source.split('\n', 1)[1].split('\nPY\n', 1)[0]
        with mock.patch.object(Path, 'is_file', return_value=True), \
             mock.patch.object(Path, 'read_text', return_value='12345'), \
             mock.patch.object(sys, 'argv', ['observer-control', 'owned-fixture-pid']), \
             mock.patch.object(os, 'kill', side_effect=effect) as kill:
            try:
                exec(compile(body, str(path), 'exec'), {})
            finally:
                self.calls = kill.call_args_list

    def test_only_esrch_proves_absence(self):
        for path, name in KILL_OWNERS:
            with self.subTest(owner=path):
                with self.assertRaises(SystemExit) as caught:
                    self.observe(path, name, ProcessLookupError(errno.ESRCH, 'absent'))
                self.assertEqual(caught.exception.code, 0)
                self.assertEqual(self.calls, [mock.call(12345, 0)])

    def test_other_probe_errors_are_not_success(self):
        for path, name in KILL_OWNERS:
            for error in (PermissionError(errno.EPERM, 'permission'),
                          PermissionError(errno.EACCES, 'access'), OSError(errno.EIO, 'I/O'),
                          FileNotFoundError(errno.ENOENT, 'not a kill0 absence result')):
                with self.subTest(owner=path, error=repr(error)):
                    with self.assertRaises(type(error)) as caught:
                        self.observe(path, name, error)
                    self.assertIs(caught.exception, error)
                    self.assertEqual(self.calls, [mock.call(12345, 0)])

    def test_live_probe_still_fails_with_no_real_signals(self):
        for path, name in KILL_OWNERS:
            with self.subTest(owner=path):
                with self.assertRaises(SystemExit) as caught:
                    self.observe(path, name, None)
                self.assertEqual(caught.exception.code, 1)
                self.assertEqual(self.calls, [mock.call(12345, 0), mock.call(12345, 9)])


class PsObservationControls(unittest.TestCase):
    def test_invalid_pid_is_rejected_before_any_process_operation(self):
        for pid in (0, -1, True, False, '12345', 1.0, None):
            with self.subTest(pid=pid), mock.patch.object(os, 'kill') as probe, \
                 mock.patch.object(subprocess, 'run') as query:
                with self.assertRaises(ValueError):
                    PS_OWNER(pid)
                probe.assert_not_called()
                query.assert_not_called()

    def test_initial_absence_needs_no_ps(self):
        with mock.patch.object(os, 'kill', side_effect=ProcessLookupError(errno.ESRCH, 'absent')), \
             mock.patch.object(subprocess, 'run') as query:
            self.assertFalse(PS_OWNER(12345))
            query.assert_not_called()

    def test_initial_nonabsence_errors_propagate(self):
        for error in (PermissionError(errno.EPERM, 'permission'), OSError(errno.EIO, 'I/O'),
                      FileNotFoundError(errno.ENOENT, 'not ESRCH')):
            with self.subTest(error=repr(error)), mock.patch.object(os, 'kill', side_effect=error), \
                 mock.patch.object(subprocess, 'run') as query:
                with self.assertRaises(type(error)) as caught:
                    PS_OWNER(12345)
                self.assertIs(caught.exception, error)
                query.assert_not_called()

    def test_received_ps_state_preserves_live_and_zombie_discriminators(self):
        for state in ('R', 'S', 'D', 'T', 't', 'I', 'W', 'X', 'Z', 'Z+', 'Zsl', 'Z<Lsl+', 'ZNsl+'):
            result = subprocess.CompletedProcess(['ps'], 0, ' ' + state + '\n', '')
            with self.subTest(state=state), mock.patch.object(os, 'kill') as probe, \
                 mock.patch.object(subprocess, 'run', return_value=result) as query:
                self.assertEqual(PS_OWNER(12345), not state.startswith('Z'))
                probe.assert_called_once_with(12345, 0)
                query.assert_called_once_with(['ps', '-o', 'stat=', '-p', '12345'],
                                              capture_output=True, text=True, timeout=5)

    def test_ps_disappearance_requires_fresh_esrch(self):
        result = subprocess.CompletedProcess(['ps'], 1, '', '')
        with mock.patch.object(os, 'kill', side_effect=[None, ProcessLookupError(errno.ESRCH, 'exited')]) as probe, \
             mock.patch.object(subprocess, 'run', return_value=result):
            self.assertFalse(PS_OWNER(12345))
            self.assertEqual(probe.call_args_list, [mock.call(12345, 0), mock.call(12345, 0)])
        with mock.patch.object(os, 'kill') as probe, mock.patch.object(subprocess, 'run', return_value=result):
            with self.assertRaises(RuntimeError):
                PS_OWNER(12345)
            self.assertEqual(probe.call_count, 2)
        for error in (PermissionError(errno.EPERM, 'permission'), OSError(errno.EIO, 'I/O')):
            with self.subTest(error=repr(error)), mock.patch.object(os, 'kill', side_effect=[None, error]), \
                 mock.patch.object(subprocess, 'run', return_value=result):
                with self.assertRaises(type(error)) as caught:
                    PS_OWNER(12345)
                self.assertIs(caught.exception, error)

    def test_query_failure_is_not_absence(self):
        for rc, out, err in ((2, '', ''), (1, '', 'permission'), (0, 'Z\n', 'diagnostic'),
                             (1, '\n', ''), (1, '', ' '), (1, 'Z\n', '')):
            with self.subTest(rc=rc, out=out, err=err), mock.patch.object(os, 'kill') as probe, \
                 mock.patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess(['ps'], rc, out, err)):
                with self.assertRaises(RuntimeError):
                    PS_OWNER(12345)
                probe.assert_called_once_with(12345, 0)

    def test_empty_multiple_malformed_and_unknown_states_do_not_pass(self):
        for out in ('', '\n', 'Z\n\n', 'Z\nS\n', 'Z extra\n', 'Zunknown\n', '?\n', 'Q\n',
                    'Z++\n', 'Z<N\n', 'Zll\n', 'ZNLN\n'):
            with self.subTest(out=out), mock.patch.object(os, 'kill'), \
                 mock.patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess(['ps'], 0, out, '')), \
                 self.assertRaises(ValueError):
                PS_OWNER(12345)

    def test_query_acquisition_timeout_and_decode_errors_propagate(self):
        for error in (FileNotFoundError(errno.ENOENT, 'missing ps'),
                      ProcessLookupError(errno.ESRCH, 'query acquisition failure'),
                      PermissionError(errno.EACCES, 'cannot execute ps'),
                      subprocess.TimeoutExpired(['ps'], 5),
                      UnicodeDecodeError('utf-8', b'\xff', 0, 1, 'invalid')):
            with self.subTest(error=repr(error)), mock.patch.object(os, 'kill') as probe, \
                 mock.patch.object(subprocess, 'run', side_effect=error):
                with self.assertRaises(type(error)) as caught:
                    PS_OWNER(12345)
                self.assertIs(caught.exception, error)
                probe.assert_called_once_with(12345, 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
