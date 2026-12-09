#!/usr/bin/env python3
"""Controls for scripts/native-rotation-entry.py, the deterministic direct-child rotation caller.

Every test runs against a STAND-IN: a temporary target tree whose
skills/implementaudit/scripts/claim-run-rotation.py is a small fake exposing
discover, projection_helper, _selected_or_contract and run_canonical_rotation_v1.
The fake records its arguments and returns/raises/blocks as the test dictates
through standin-control.json in that tree. The real claim-run-rotation.py of
any repository is never imported, executed or loaded here.

In-process tests inject the owner admission (the binding module's own
forward_owner_operation_v1 and canonical_v1 still run). Real-process tests run
the caller as the Job root of scripts/native-job-owner.py with the
deterministic profile (cutoff 60000 exactly, as the profile requires) and join
its journal with scripts/native-owner-join.py.
"""
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import types
import unittest

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
CALLER_PATH = REPO / 'scripts/native-rotation-entry.py'
OWNER = REPO / 'scripts/native-job-owner.py'
JOIN = REPO / 'scripts/native-owner-join.py'
WINDOWS = os.name == 'nt'
RUN, OP, CONTROLLER = 'run-rot-1', 'op-rot-1', 'controller-0001'
PROFILE = 'windows-deterministic-canonical-operation-v1'
EFFECT = 'CANONICAL_ROTATION'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CALLER = load(CALLER_PATH, 'native_rotation_entry')
JOIN_MOD = load(JOIN, 'native_owner_join_for_rotation')

STANDIN = r'''
"""STAND-IN for claim-run-rotation.py (test fixture only; not CLAIM)."""
import json
import os
from pathlib import Path
import sys
import time

TARGET = Path(__file__).resolve().parents[3]
CONTROL = json.loads((TARGET / 'standin-control.json').read_text(encoding='utf-8'))
_UNSET = object()


class RotationError(Exception):
    pass


class NativeClaimUncertain(Exception):
    pass


class CustodyError(Exception):
    pass


class CASFailure(Exception):
    pass


class _OwnerOperationDeadlineError(Exception):
    pass


class HelperRotationError(Exception):
    pass


class BadStr(Exception):
    def __str__(self):
        raise RuntimeError('stand-in __str__ failure')


class BadStrRepr(BadStr):
    def __repr__(self):
        raise RuntimeError('stand-in __repr__ failure')


# CSR-01: formatters that raise an interrupt (a BaseException that is not an Exception).
class StrInterrupt(Exception):
    def __str__(self):
        raise KeyboardInterrupt('stand-in formatter interrupt')


class ReprInterrupt(Exception):
    def __repr__(self):
        raise KeyboardInterrupt('stand-in formatter interrupt')


class StrExit(Exception):
    def __str__(self):
        raise SystemExit(7)


class ReprExit(Exception):
    def __repr__(self):
        raise SystemExit(7)


class HostileInterrupt(KeyboardInterrupt):
    """An ORIGINAL interrupt whose own formatters raise a different BaseException (SystemExit(9))."""
    def __str__(self):
        raise SystemExit(9)

    def __repr__(self):
        raise SystemExit(9)


if CONTROL.get('rotation_error_repr_exits'):  # CLAIM's exact RotationError (a clean-refusal type), hostile repr
    def _exiting_repr(self):
        raise SystemExit(7)
    RotationError.__repr__ = _exiting_repr


# The selected RCS helper's RotationError is a different module type from CLAIM's.
HelperRotationError.__module__ = '_standin_rcs_helper'
HelperRotationError.__name__ = HelperRotationError.__qualname__ = 'RotationError'
CLASSES = {'RotationError': RotationError, 'HelperRotationError': HelperRotationError,
           'NativeClaimUncertain': NativeClaimUncertain, 'CustodyError': CustodyError, 'CASFailure': CASFailure,
           '_OwnerOperationDeadlineError': _OwnerOperationDeadlineError, 'ValueError': ValueError,
           'BadStr': BadStr, 'BadStrRepr': BadStrRepr, 'ImportError': ImportError,
           'StrInterrupt': StrInterrupt, 'ReprInterrupt': ReprInterrupt, 'StrExit': StrExit, 'ReprExit': ReprExit,
           'HostileInterrupt': HostileInterrupt}


def _record(kind, **fields):
    with open(TARGET / 'standin-calls.jsonl', 'a', encoding='utf-8') as stream:
        stream.write(json.dumps(dict(fields, kind=kind), sort_keys=True) + '\n')
        stream.flush()
        os.fsync(stream.fileno())


def _registered():
    """Is this executing module the sys.modules entry of its own name (CLAIM's _native_predecessor_scope_v1 check)?"""
    module = sys.modules.get(__name__)
    return module is not None and module.__dict__ is globals() and Path(module.__file__) == Path(__file__)


def _act(point):
    action = CONTROL.get(point)
    if action is None:
        return
    if action == 'interrupt':
        raise KeyboardInterrupt('stand-in interrupt at ' + point)
    if action == 'block':
        _record('blocking', point=point)
        time.sleep(3600)
    message = CONTROL.get('message', 'stand-in %s at %s')
    if action.startswith('raise:'):
        name = action[len('raise:'):]
        raise CLASSES[name](message if 'message' in CONTROL else message % (name, point))
    if action.startswith('raise_chained:'):  # as CLAIM's git_process does: RotationError from a subprocess error
        name = action[len('raise_chained:'):]
        try:
            raise OSError('stand-in subprocess failure at ' + point)
        except OSError as exc:
            raise CLASSES[name]('stand-in chained %s at %s' % (name, point)) from exc


_record('import', name=__name__, registered=_registered(), dont_write_bytecode=sys.dont_write_bytecode)
_act('import')


class _Helper:
    RotationError = HelperRotationError  # the selected helper module's own refusal type

    def token_calibration_contract_v1(self):
        _act('calibration')
        return {'calibration': 'token-contract'}

    def calibration_contract_v1(self):
        _act('calibration')
        return {'calibration': 'byte-contract'}


def projection_helper():
    _record('projection_helper')
    _act('projection_helper')
    return _Helper()


def _selected_or_contract(context, helper):
    _record('selected_or_contract', context=context)
    _act('selected_or_contract')
    return {'calibration': 'native-or-contract', 'controller': context['controller']}


def discover(controller):
    _record('discover', controller=controller, cwd=os.getcwd())
    _act('discover')
    return {'controller': controller, 'cwd': os.getcwd()}


def run_canonical_rotation_v1(context, owner_map_path, calibration, *, tokenizer_encoding=None, native_input=False,
                              archive_profile=_UNSET, successor_output_profile=None, _owner_operation_v1=None):
    _record('run', context=context, owner_map_path=str(owner_map_path),
            owner_map_is_path=isinstance(owner_map_path, Path), calibration=calibration,
            tokenizer_encoding=tokenizer_encoding, native_input=native_input,
            archive_profile=None if archive_profile is _UNSET else archive_profile,
            archive_profile_passed=archive_profile is not _UNSET,
            successor_output_profile=successor_output_profile,
            operation_type=type(_owner_operation_v1).__name__, operation=_owner_operation_v1,
            module_file=__file__, module_name=__name__, cwd=os.getcwd(), registered=_registered(),
            dont_write_bytecode=sys.dont_write_bytecode)
    _act('run')
    return CONTROL.get('result', {'status': 'ROTATED', 'pointer': 'refs/fixture/rotated', 'receipt': {'n': 1}})
'''


def binding(**changes):
    started = 5_000_000_000
    value = {'schema': 'implementaudit.native-owner-operation.v1', 'run_id': RUN, 'operation_id': OP,
             'owner_pid': 4242, 'owner_creation_filetime': 77, 'performance_profile': PROFILE,
             'started_monotonic_ns': started, 'deadline_monotonic_ns': started + 60_000_000_000,
             'cutoff_ms': 60000}
    value.update(changes)
    return value


def canon(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True) + '\n').encode()


def owner_record(operation, attested=True, forced=False):
    """A strict v1 owner record (profile shape) carrying `operation`, for in-process joins."""
    peak = {'peak_working_set_bytes': 1 << 24, 'peak_pagefile_bytes': 1 << 24, 'source': 'GetProcessMemoryInfo',
            'observed_after_exit': True, 'error': None}
    measured = None if operation.get('performance_profile') is None else {
        'elapsed_ns': 10, 'elapsed_ms': 0, 'start_to_spawn_ns': 5, 'peak_job_memory_bytes': 1,
        'bounds': {'time_ms': 60000, 'memory_bytes': 201326592, 'helper_peak_working_set_bytes': 67108864},
        'within_time': True, 'within_memory': True, 'driver_process_peak': peak, 'within_helper_memory': True}
    return {
        'schema': 'implementaudit.native-job-owner', 'schema_version': 1, 'run_id': RUN, 'operation_id': OP,
        'owner': {'pid': 1, 'in_job': False},
        'job': {'named': False, 'kill_on_job_close': True, 'breakaway_ok': False, 'silent_breakaway_ok': False,
                'limit_flags': 8192},
        'driver': {'pid': 2, 'creation': 3, 'image': 'python.exe', 'in_job_at_create': True, 'exit_code': 0},
        'spawn_error': None, 'cutoff': {'cutoff_ms': 60000, 'grace_ms': 250, 'retire_wait_ms': 5000,
                                        'deadline_mono_ns': 10},
        'timestamps': {'start_wall_ns': 1, 'start_mono_ns': 1},
        'FORCED': None if not forced else {
            'reason': 'CUTOFF', 'trigger': 'DEADLINE', 'requested_wall_ns': 1, 'requested_mono_ns': 1,
            'offset_ms': 60000, 'accounting_before': {}, 'terminate_returned': True, 'terminate_error': None,
            'exit_code_used': 57005},
        'RETIRED': {'attested': attested, 'status': 'RETIRED' if attested else 'INCOMPLETE',
                    'reasons': [] if attested else ['HELD_HANDLES_UNSIGNALED_AT_BOUND'], 'evidence': {}},
        'members': [], 'unopened_members': [],
        'census': {'polls': 1, 'pid_list_capacity': 64, 'pid_list_overflows': 0, 'history_complete': True,
                   'total_processes': 1, 'handles_held': 1, 'last_valid_live': None, 'errors_dropped': 0},
        'census_errors': [], 'peak_job_memory_bytes': 1, 'measured_operation': measured, 'operation': operation}


class StandInBase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='nre-')
        self.addCleanup(temporary.cleanup)
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        self.base = Path(temporary.name).resolve()
        self.target = self.base / 'target'
        scripts = self.target / 'skills/implementaudit/scripts'
        scripts.mkdir(parents=True)
        self.claim_path = scripts / 'claim-run-rotation.py'
        self.claim_path.write_text(STANDIN, encoding='utf-8')
        # The stand-in lives only inside this temporary tree; never a repository's CLAIM.
        self.assertTrue(str(self.claim_path).startswith(str(self.base)))
        self.assertNotEqual(self.claim_path.resolve(), (REPO / 'skills/implementaudit/scripts/claim-run-rotation.py').resolve())
        self.journal = self.base / 'journal.jsonl'
        self.owner_map = self.base / 'owner-map.json'
        self.control({})

    def control(self, value):
        (self.target / 'standin-control.json').write_text(json.dumps(value), encoding='utf-8')

    def calls(self, kind=None):
        path = self.target / 'standin-calls.jsonl'
        rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []
        return [r for r in rows if kind is None or r['kind'] == kind]

    def argv(self, *extra):
        return ['--target', str(self.target), '--controller', CONTROLLER, '--operation', OP,
                '--owner-map', str(self.owner_map), '--journal', str(self.journal)] + list(extra)

    def journal_lines(self):
        raw = self.journal.read_bytes()
        self.assertTrue(raw.endswith(b'\n'))
        return [json.loads(line) for line in raw[:-1].split(b'\n')]

    def final(self):
        lines = self.journal_lines()
        finals = [i for i, line in enumerate(lines) if line['kind'] == 'FINAL']
        self.assertEqual(finals, [len(lines) - 1], 'exactly one FINAL, last')
        self.assertEqual(lines[0]['kind'], 'JOURNAL_OPENED')
        return lines[-1]

    def joined(self, operation=None, **owner):
        op = binding() if operation is None else operation
        return JOIN_MOD.classify_journal(self.journal.read_bytes(), canon(owner_record(op, **owner)), RUN, OP)


@unittest.skipUnless(WINDOWS, 'the caller is Windows-only')
class InProcessTests(StandInBase):
    def run_caller(self, *extra, admitted=None, admit=None):
        value = binding() if admitted is None else admitted
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = CALLER.main(self.argv(*extra), admit=admit or (lambda environ: value))
        self.stdout = out.getvalue()
        return code

    def test_every_returned_status_is_preserved_distinctly(self):
        cases = [('ROTATED', 'CANONICAL_ROTATION_ROTATED', 0, [], 'RESULT_PRESENT_RETIRED'),
                 ('NOT_TRIGGERED', 'CANONICAL_ROTATION_NOT_TRIGGERED', 1, [], 'RESULT_NOT_COMPLETED_RETIRED'),
                 ('RECOVERED_PRIOR', 'CANONICAL_ROTATION_RECOVERED_PRIOR', 1, [], 'RESULT_NOT_COMPLETED_RETIRED'),
                 ('VERIFIED_WINNER', 'CANONICAL_ROTATION_VERIFIED_WINNER', 1, [], 'RESULT_NOT_COMPLETED_RETIRED'),
                 ('SOMETHING_ELSE', 'CANONICAL_ROTATION_RETURNED_UNRECOGNISED', 1, [EFFECT],
                  'RESULT_UNKNOWN_EFFECTS_RETIRED')]
        for returned, status, code, unknown, joined in cases:
            with self.subTest(returned=returned):
                self.journal.unlink(missing_ok=True)
                result = {'status': returned, 'pointer': 'refs/x', 'costs': {'bytes': 12}, 'nested': [1, {'a': None}]}
                self.control({'result': result})
                self.assertEqual(self.run_caller(), code)
                final = self.final()
                self.assertEqual((final['status'], final['unknown'], final['interrupted'], final['claim_entered']),
                                 (status, unknown, False, True))
                self.assertEqual(final['claim_result'], result, 'the full returned object is preserved')
                self.assertIsNone(final['exception'])
                self.assertEqual(self.joined()['classification'], joined)
                # Only a clean ROTATED can proceed, and never when the owner forced or did not retire.
                self.assertEqual(self.joined(forced=True)['classification'], 'RESULT_PRESENT_FORCED_RETIRED')
                self.assertEqual(self.joined(attested=False)['classification'], 'RETIREMENT_INCOMPLETE')
        self.assertEqual(len(self.calls('run')), len(cases))

    def test_non_object_return_is_unknown(self):
        self.control({'result': ['ROTATED']})
        self.assertEqual(self.run_caller(), 1)
        final = self.final()
        self.assertEqual((final['status'], final['unknown']), ('CANONICAL_ROTATION_RETURNED_UNRECOGNISED', [EFFECT]))
        self.assertEqual(final['claim_result'], ['ROTATED'])

    def test_exactly_one_call_with_the_exact_arguments(self):
        self.assertEqual(self.run_caller(), 0)
        self.assertEqual(len(self.calls('discover')), 1)
        runs = self.calls('run')
        self.assertEqual(len(runs), 1)
        call = runs[0]
        expected = CALLER.owner_binding_module_v1().forward_owner_operation_v1(binding())
        self.assertEqual(call['operation_type'], 'str')
        self.assertEqual(call['operation'], expected, 'forwarded value is the identical canonical str')
        self.assertEqual(json.loads(call['operation']), binding())
        self.assertEqual(call['successor_output_profile'], 'pooled-pair-v1')
        self.assertIsNone(call['archive_profile'])
        self.assertIs(call['archive_profile_passed'], False, 'archive_profile is omitted, never passed')
        self.assertIs(call['registered'], True, 'sys.modules[__name__] is the executing CLAIM during the call')
        self.assertEqual((call['owner_map_path'], call['owner_map_is_path']), (str(self.owner_map), True))
        self.assertEqual(call['calibration'], {'calibration': 'byte-contract'})
        self.assertEqual((call['tokenizer_encoding'], call['native_input']), (None, False))
        self.assertEqual(Path(call['module_file']), self.claim_path, 'module __file__ is the physical root CLAIM')
        self.assertEqual(Path(call['cwd']), self.target)
        self.assertEqual(call['context'], {'controller': CONTROLLER, 'cwd': str(self.target)})
        final = self.final()
        self.assertEqual(final['operation'], binding())
        self.assertEqual(final['operation_sha256'], hashlib.sha256(expected.encode('ascii')).hexdigest())
        self.assertEqual((final['run_id'], final['operation_id']), (RUN, OP))
        self.assertEqual((final['unknown_scope'], final['setup_uncertain']), ('CANONICAL_ROTATION_MUTATIONS', []))
        self.assertEqual(final['claim_module_registration'],
                         {'name': '_native_rotation_claim', 'registered': True, 'removed': True})
        self.assertNotIn('_native_rotation_claim', sys.modules, 'only this registration, removed after the call')
        kinds = [line['kind'] for line in self.journal_lines()]
        self.assertEqual(kinds, ['JOURNAL_OPENED', 'OWNER_OPERATION_ADMITTED', 'CLAIM_LOADED',
                                 'CLAIM_CALL_ENTERING', 'FINAL'])
        loaded = self.journal_lines()[2]
        self.assertEqual(Path(loaded['module_file']), self.claim_path)
        self.assertEqual(loaded['identity_after_load']['sha256'],
                         hashlib.sha256(self.claim_path.read_bytes()).hexdigest())

    def test_calibration_is_selected_by_claim_like_its_cli(self):
        cases = [(('--tokenizer-encoding', 'C:/enc/cl100k_base.tiktoken'), {'calibration': 'token-contract'},
                  'C:/enc/cl100k_base.tiktoken', False),
                 (('--tokenizer-encoding', 'C:/enc/cl100k_base.tiktoken', '--native-input'),
                  {'calibration': 'native-or-contract', 'controller': CONTROLLER},
                  'C:/enc/cl100k_base.tiktoken', True)]
        for extra, calibration, encoding, native in cases:
            with self.subTest(extra=extra):
                self.journal.unlink(missing_ok=True)
                (self.target / 'standin-calls.jsonl').unlink(missing_ok=True)
                self.assertEqual(self.run_caller(*extra), 0)
                call = self.calls('run')[-1]
                self.assertEqual(call['calibration'], calibration)
                self.assertEqual((call['tokenizer_encoding'], call['native_input']), (encoding, native))
        # --native-input without --tokenizer-encoding: refused before any journal, as the CLAIM CLI refuses it.
        self.journal.unlink(missing_ok=True)
        self.assertEqual(self.run_caller('--native-input'), 2)
        self.assertFalse(self.journal.exists())
        self.assertIn('ARGUMENTS_INVALID', self.stdout)

    def refused(self, stage, reason, *, admitted=None, admit=None, ids=True, extra=(), joined_class=None,
                exception=None):
        self.journal.unlink(missing_ok=True)
        (self.target / 'standin-calls.jsonl').unlink(missing_ok=True)
        self.assertEqual(self.run_caller(*extra, admitted=admitted, admit=admit), 2)
        final = self.final()
        self.assertEqual((final['status'], final['stage']), ('REFUSED_BEFORE_CLAIM_CALL', stage))
        self.assertTrue(final['reason'].startswith(reason), final['reason'])
        self.assertEqual((final['unknown'], final['interrupted'], final['claim_entered']), ([], False, False))
        self.assertEqual((final['unknown_scope'], final['setup_uncertain']), ('CANONICAL_ROTATION_MUTATIONS', []))
        if exception is not None:  # R5: the refusal keeps the exception's module-qualified identity
            self.assertEqual((final['exception']['type'], final['exception']['module']), exception)
        # Nothing of this invocation stays registered (a preexisting binding, if a test made one, is untouched).
        self.assertIs(sys.modules.get('_native_rotation_claim'), getattr(self, 'preexisting', None))
        self.assertEqual(self.calls('run'), [], 'CLAIM was not called')
        joined = self.joined(operation=admitted)
        if joined_class is not None:
            self.assertEqual(joined['classification'], joined_class)
        elif ids:
            self.assertEqual(joined['classification'], 'RESULT_NOT_COMPLETED_RETIRED')
        else:
            self.assertIsNone(final['operation'])
            self.assertEqual(joined['classification'], 'RECORD_INVALID')
        self.assertIs(joined['proceed_without_reconciliation'], False)
        return final

    def test_refusal_stages_before_the_call(self):
        module = CALLER.owner_binding_module_v1()

        def refuse(environ):
            raise module.OwnerOperationRefused('OWNER_OPERATION_PARENT_MISMATCH')
        self.refused('OWNER_ADMISSION', 'OWNER_OPERATION_PARENT_MISMATCH', admit=refuse, ids=False,
                     exception=('OwnerOperationRefused', '_native_rotation_owner_binding'))
        self.refused('OPERATION_ARGUMENT', 'OWNER_OPERATION_ARGUMENT_MISMATCH',
                     admitted=binding(operation_id='op-other'), ids=False)
        for profile in (None,):
            self.refused('PERFORMANCE_PROFILE', 'OWNER_OPERATION_PROFILE_NOT_DETERMINISTIC',
                         admitted=binding(performance_profile=profile))
        # A binding forward refuses (admission itself would refuse it first under a real owner).
        self.refused('FORWARD', 'OWNER_OPERATION_SCHEMA', admitted=binding(owner_pid='4242'),
                     joined_class='RECORD_INVALID')
        os.rename(self.claim_path, self.claim_path.with_suffix('.moved'))
        self.refused('CLAIM_LOAD', 'CLAIM_SOURCE_ABSENT')
        os.rename(self.claim_path.with_suffix('.moved'), self.claim_path)
        self.control({'import': 'raise:ImportError'})
        self.refused('CLAIM_LOAD', 'CLAIM_LOAD_FAILED:ImportError', exception=('ImportError', 'builtins'))
        self.control({'discover': 'raise:RotationError'})
        self.refused('DISCOVER', 'DISCOVER_FAILED:RotationError', exception=('RotationError', '_native_rotation_claim'))
        self.control({'projection_helper': 'raise:RotationError'})
        self.refused('CALIBRATION', 'CALIBRATION_FAILED:RotationError',
                     exception=('RotationError', '_native_rotation_claim'))
        self.assertEqual(len(self.calls('discover')), 1, 'the calibration refusal followed one discovery')
        # The selected helper's own RotationError (a different module type) is a positively identified refusal too.
        self.control({'calibration': 'raise:HelperRotationError'})
        self.refused('CALIBRATION', 'CALIBRATION_FAILED:RotationError', exception=('RotationError', '_standin_rcs_helper'))
        self.control({})

    def test_target_must_be_the_exact_absolute_directory(self):
        for target in ('relative/target', str(self.base / 'absent')):
            with self.subTest(target=target):
                argv = self.argv()
                argv[1] = target
                self.journal.unlink(missing_ok=True)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(CALLER.main(argv, admit=lambda environ: binding()), 2)
                final = self.final()
                self.assertEqual((final['status'], final['stage']), ('REFUSED_BEFORE_CLAIM_CALL', 'TARGET'))
        self.assertEqual(self.calls(), [])

    def test_every_exception_after_entry_is_unknown_and_preserved(self):
        cases = [('RotationError', '_native_rotation_claim'), ('HelperRotationError', '_standin_rcs_helper'),
                 ('_OwnerOperationDeadlineError', '_native_rotation_claim'),
                 ('NativeClaimUncertain', '_native_rotation_claim'), ('CustodyError', '_native_rotation_claim'),
                 ('CASFailure', '_native_rotation_claim'), ('ValueError', 'builtins')]
        for name, module in cases:
            with self.subTest(name=name):
                self.journal.unlink(missing_ok=True)
                (self.target / 'standin-calls.jsonl').unlink(missing_ok=True)
                self.control({'run': 'raise:' + name})
                self.assertEqual(self.run_caller(), 1)
                final = self.final()
                self.assertEqual((final['status'], final['unknown'], final['interrupted'], final['claim_entered']),
                                 ('CANONICAL_ROTATION_RAISED_EFFECTS_UNKNOWN', [EFFECT], False, True))
                expected_type = 'RotationError' if name == 'HelperRotationError' else name
                self.assertEqual((final['exception']['type'], final['exception']['module']), (expected_type, module))
                self.assertIn('stand-in %s at run' % name, final['exception']['message'])
                self.assertEqual(len(self.calls('run')), 1, 'no retry after an exception')
                joined = self.joined()
                self.assertEqual(joined['classification'], 'RESULT_UNKNOWN_EFFECTS_RETIRED')
                self.assertIs(joined['proceed_without_reconciliation'], False)

    def test_interrupt_before_entry_is_recorded_then_propagated(self):
        self.control({'discover': 'interrupt'})
        with self.assertRaises(KeyboardInterrupt):
            self.run_caller()
        final = self.final()
        self.assertEqual((final['status'], final['unknown'], final['interrupted'], final['claim_entered']),
                         ('INTERRUPTED_BEFORE_CLAIM_CALL', [], True, False))
        self.assertEqual(final['exception']['type'], 'KeyboardInterrupt')
        # A subprocess-running setup step was interrupted: its setup-scope effects stay uncertain.
        self.assertEqual((final['stage'], final['setup_uncertain']), ('DISCOVER', ['SETUP_INTERRUPTED_AT_DISCOVER']))
        self.assertNotIn('_native_rotation_claim', sys.modules)
        self.assertEqual(self.calls('run'), [])
        self.assertEqual(self.joined()['classification'], 'RESULT_UNKNOWN_EFFECTS_RETIRED')

    def test_interrupt_after_entry_is_unknown_then_propagated(self):
        self.control({'run': 'interrupt'})
        with self.assertRaises(KeyboardInterrupt):
            self.run_caller()
        final = self.final()
        self.assertEqual((final['status'], final['unknown'], final['interrupted'], final['claim_entered']),
                         ('CANONICAL_ROTATION_INTERRUPTED_EFFECTS_UNKNOWN', [EFFECT], True, True))
        self.assertEqual(len(self.calls('run')), 1)
        self.assertEqual(self.joined()['classification'], 'RESULT_UNKNOWN_EFFECTS_RETIRED')

    def test_existing_journal_is_refused_before_any_journal_write(self):
        self.journal.write_bytes(b'foreign\n')
        self.assertEqual(self.run_caller(), 2)
        self.assertEqual(self.journal.read_bytes(), b'foreign\n')
        self.assertIn('JOURNAL_NOT_CREATABLE', self.stdout)
        self.assertEqual(self.calls(), [])

    # ---- R6 (Update 19): setup-scope honesty, loader registration, bytecode
    def uncertain(self, control, stage, uncertain, exception, *extra):
        self.journal.unlink(missing_ok=True)
        (self.target / 'standin-calls.jsonl').unlink(missing_ok=True)
        self.control(control)
        self.assertEqual(self.run_caller(*extra), 1)
        final = self.final()
        self.assertEqual((final['status'], final['stage']), ('SETUP_FAILED_RESOURCES_UNCERTAIN', stage))
        self.assertEqual((final['unknown'], final['interrupted'], final['claim_entered']), ([], False, False))
        self.assertEqual((final['unknown_scope'], final['setup_uncertain']), ('CANONICAL_ROTATION_MUTATIONS', uncertain))
        self.assertEqual((final['exception']['type'], final['exception']['module']), exception)
        self.assertEqual(self.calls('run'), [], 'CLAIM was not called')
        joined = self.joined()
        self.assertEqual(joined['classification'], 'RESULT_UNKNOWN_EFFECTS_RETIRED', joined)
        self.assertIs(joined['proceed_without_reconciliation'], False)
        self.assertNotIn('_native_rotation_claim', sys.modules)
        return final

    def test_setup_exceptions_are_never_flattened_into_a_clean_refusal(self):
        self.uncertain({'import': 'raise:ValueError'}, 'CLAIM_LOAD', ['CLAIM_IMPORT_UNCLASSIFIED_FAILURE'],
                       ('ValueError', 'builtins'))
        self.uncertain({'discover': 'raise:ValueError'}, 'DISCOVER', ['DISCOVER_UNCLASSIFIED_FAILURE'],
                       ('ValueError', 'builtins'))
        # CLAIM's RotationError carrying a subprocess error (git_process's "unknown effect") is not ordinary.
        final = self.uncertain({'discover': 'raise_chained:RotationError'}, 'DISCOVER',
                               ['DISCOVER_UNCLASSIFIED_FAILURE'], ('RotationError', '_native_rotation_claim'))
        self.assertIn('stand-in chained RotationError', final['reason'])
        # A subclass or another CLAIM type is not the named refusal type.
        self.uncertain({'discover': 'raise:CustodyError'}, 'DISCOVER', ['DISCOVER_UNCLASSIFIED_FAILURE'],
                       ('CustodyError', '_native_rotation_claim'))
        self.uncertain({'projection_helper': 'raise:ValueError'}, 'CALIBRATION',
                       ['PROJECTION_HELPER_UNCLASSIFIED_FAILURE'], ('ValueError', 'builtins'))
        self.uncertain({'calibration': 'raise:ValueError'}, 'CALIBRATION', ['CALIBRATION_UNCLASSIFIED_FAILURE'],
                       ('ValueError', 'builtins'), '--tokenizer-encoding', 'C:/enc/cl100k_base.tiktoken')
        # Any failure of _selected_or_contract, even CLAIM's own RotationError, may have retained handles.
        self.uncertain({'selected_or_contract': 'raise:RotationError'}, 'CALIBRATION',
                       ['NATIVE_SELECTION_RETAINED_RESOURCES_UNRESOLVED'], ('RotationError', '_native_rotation_claim'),
                       '--tokenizer-encoding', 'C:/enc/cl100k_base.tiktoken', '--native-input')

    def test_caller_failure_before_claim_load_is_uncertain_not_refused(self):
        # A journal write failing after admission is the caller's own unclassified failure, never a clean refusal.
        def failing_write(kind, **fields):
            raise OSError('stand-in journal write failure')
        original = CALLER.Journal.write
        CALLER.Journal.write = lambda self, kind, **fields: (failing_write(kind) if kind == 'OWNER_OPERATION_ADMITTED'
                                                             else original(self, kind, **fields))
        self.addCleanup(setattr, CALLER.Journal, 'write', original)
        self.assertEqual(self.run_caller(), 1)
        final = self.final()
        self.assertEqual((final['status'], final['stage'], final['setup_uncertain']),
                         ('SETUP_FAILED_RESOURCES_UNCERTAIN', 'OPERATION_ARGUMENT',
                          ['CALLER_UNCLASSIFIED_FAILURE_AT_OPERATION_ARGUMENT']))
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.joined()['classification'], 'RESULT_UNKNOWN_EFFECTS_RETIRED')

    def test_claim_module_is_registered_before_it_executes_and_only_ours_is_removed(self):
        self.assertEqual(self.run_caller(), 0)
        imported, run = self.calls('import')[0], self.calls('run')[0]
        self.assertEqual(imported['name'], '_native_rotation_claim')
        self.assertIs(imported['registered'], True, 'registered in sys.modules BEFORE the module body ran')
        self.assertIs(run['registered'], True, 'and still registered during the call')
        self.assertNotIn('_native_rotation_claim', sys.modules)
        # Failure while loading: our registration is removed too.
        self.journal.unlink()
        self.control({'import': 'raise:ValueError'})
        self.assertEqual(self.run_caller(), 1)
        self.assertNotIn('_native_rotation_claim', sys.modules)
        self.assertEqual(self.final()['claim_module_registration'],
                         {'name': '_native_rotation_claim', 'registered': True, 'removed': True})

    def test_a_preexisting_binding_of_the_module_name_refuses_and_is_left_alone(self):
        sentinel = types.ModuleType('_native_rotation_claim')
        sys.modules['_native_rotation_claim'] = self.preexisting = sentinel
        self.addCleanup(sys.modules.pop, '_native_rotation_claim', None)
        self.refused('CLAIM_LOAD', 'CLAIM_MODULE_NAME_ALREADY_BOUND')
        self.assertIs(sys.modules['_native_rotation_claim'], sentinel, 'never replaced or removed')
        self.assertEqual(self.calls(), [], 'the CLAIM source was not executed')
        self.assertEqual(self.final()['claim_module_registration'],
                         {'name': '_native_rotation_claim', 'registered': False, 'removed': False})

    def test_bytecode_writing_is_off_before_the_physical_claim_load(self):
        previous = sys.dont_write_bytecode
        self.addCleanup(setattr, sys, 'dont_write_bytecode', previous)
        sys.dont_write_bytecode = False  # even if something re-enabled it after this caller was imported
        self.assertEqual(self.run_caller(), 0)
        self.assertIs(self.calls('import')[0]['dont_write_bytecode'], True)
        self.assertFalse(list(self.target.rglob('__pycache__')), 'no bytecode cache beside the physical CLAIM')
        # In the source, the flag is set before any other import of this module.
        tree = ast.parse(CALLER_PATH.read_text(encoding='utf-8'))
        body = [node for node in tree.body if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))]
        self.assertIsInstance(body[0], ast.ImportFrom)  # from __future__ import annotations
        self.assertEqual(ast.unparse(body[1]), 'import sys')
        self.assertEqual(ast.unparse(body[2]), 'sys.dont_write_bytecode = True')

    # ---- R4: FINAL is always writable
    def test_exception_whose_str_or_repr_raises_still_yields_final(self):
        for name in ('BadStr', 'BadStrRepr'):
            with self.subTest(name=name):
                self.journal.unlink(missing_ok=True)
                self.control({'run': 'raise:' + name})
                self.assertEqual(self.run_caller(), 1)
                final = self.final()
                self.assertEqual((final['status'], final['unknown']), ('CANONICAL_ROTATION_RAISED_EFFECTS_UNKNOWN', [EFFECT]))
                self.assertEqual((final['exception']['type'], final['exception']['module']),
                                 (name, '_native_rotation_claim'))
                self.assertEqual(final['exception']['message'], '<str() raised RuntimeError>')
                if name == 'BadStrRepr':
                    self.assertEqual(final['exception']['repr'], '<repr() raised RuntimeError>')
                self.assertEqual(self.joined()['classification'], 'RESULT_UNKNOWN_EFFECTS_RETIRED')

    # ---- CSR-01: a formatter that raises an interrupt still yields one conservative FINAL; first interrupt reraised
    def escaped(self, control):
        """Run the caller; return what it raised (an interrupt must not abort the unittest run, nor be formatted)."""
        self.journal.unlink(missing_ok=True)
        (self.target / 'standin-calls.jsonl').unlink(missing_ok=True)
        self.control(control)
        try:
            code = self.run_caller()
        except BaseException as exc:
            return exc
        self.fail('the caller returned %r instead of reraising the first interrupt' % (code,))

    def assert_reraised(self, raised, name, code=None):
        self.assertEqual(type(raised).__name__, name, 'the first interrupt is the one reraised')
        if code is not None:
            self.assertEqual(raised.code, code)

    def assert_nonproceed(self, joined_class='RESULT_UNKNOWN_EFFECTS_RETIRED'):
        joined = self.joined()
        self.assertEqual(joined['classification'], joined_class, joined)
        self.assertIs(joined['proceed_without_reconciliation'], False)

    def test_post_entry_formatter_interrupt_yields_one_final_then_is_reraised(self):
        # (exception raised by run_canonical_rotation_v1, the formatter's interrupt, the str/repr markers)
        cases = [('StrInterrupt', 'KeyboardInterrupt', None, '<str() raised KeyboardInterrupt>', None),
                 ('ReprInterrupt', 'KeyboardInterrupt', None, None, '<repr() raised KeyboardInterrupt>'),
                 ('StrExit', 'SystemExit', 7, '<str() raised SystemExit>', None),
                 ('ReprExit', 'SystemExit', 7, None, '<repr() raised SystemExit>')]
        for name, interrupt, code, message, rep in cases:
            with self.subTest(name=name):
                raised = self.escaped({'run': 'raise:' + name})
                self.assert_reraised(raised, interrupt, code)
                final = self.final()
                self.assertEqual((final['status'], final['unknown'], final['interrupted'], final['claim_entered']),
                                 ('CANONICAL_ROTATION_INTERRUPTED_EFFECTS_UNKNOWN', [EFFECT], True, True))
                self.assertEqual((final['exception']['type'], final['exception']['module']),
                                 (name, '_native_rotation_claim'), 'the original exception stays recorded')
                if message is not None:
                    self.assertEqual(final['exception']['message'], message)
                if rep is not None:
                    self.assertEqual(final['exception']['repr'], rep)
                    self.assertIn('stand-in %s at run' % name, final['exception']['message'])
                self.assertEqual(len(self.calls('run')), 1)
                self.assertNotIn('_native_rotation_claim', sys.modules)
                self.assert_nonproceed()

    def test_pre_call_formatter_interrupt_yields_one_final_then_is_reraised(self):
        # An unclassified DISCOVER failure (SetupUncertain) whose repr exits.
        raised = self.escaped({'discover': 'raise:ReprExit'})
        self.assert_reraised(raised, 'SystemExit', 7)
        final = self.final()
        self.assertEqual((final['status'], final['stage'], final['unknown'], final['interrupted']),
                         ('INTERRUPTED_BEFORE_CLAIM_CALL', 'DISCOVER', [], True))
        self.assertEqual(final['setup_uncertain'], ['DISCOVER_UNCLASSIFIED_FAILURE', 'SETUP_INTERRUPTED_AT_DISCOVER'])
        self.assertEqual((final['exception']['type'], final['exception']['repr']), ('ReprExit', '<repr() raised SystemExit>'))
        self.assertEqual(self.calls('run'), [])
        self.assert_nonproceed()
        # Its str() interrupts: the reason and the record both keep the marker.
        raised = self.escaped({'discover': 'raise:StrInterrupt'})
        self.assert_reraised(raised, 'KeyboardInterrupt')
        final = self.final()
        self.assertEqual((final['status'], final['stage'], final['interrupted']),
                         ('INTERRUPTED_BEFORE_CLAIM_CALL', 'DISCOVER', True))
        self.assertEqual(final['reason'], 'DISCOVER_FAILED:StrInterrupt:<str() raised KeyboardInterrupt>')
        self.assertEqual(final['exception']['message'], '<str() raised KeyboardInterrupt>')
        self.assert_nonproceed()
        # CLAIM's exact RotationError (otherwise a clean refusal) whose repr exits is never left a clean REFUSED.
        raised = self.escaped({'discover': 'raise:RotationError', 'rotation_error_repr_exits': True})
        self.assert_reraised(raised, 'SystemExit', 7)
        final = self.final()
        self.assertEqual((final['status'], final['stage'], final['unknown'], final['interrupted']),
                         ('INTERRUPTED_BEFORE_CLAIM_CALL', 'DISCOVER', [], True))
        self.assertEqual(final['setup_uncertain'], ['SETUP_INTERRUPTED_AT_DISCOVER'])
        self.assertEqual((final['exception']['type'], final['exception']['repr']),
                         ('RotationError', '<repr() raised SystemExit>'))
        self.assert_nonproceed()

    def test_original_interrupt_is_reraised_not_its_formatters_interrupt(self):
        for point, status, unknown, uncertain in (
                ('run', 'CANONICAL_ROTATION_INTERRUPTED_EFFECTS_UNKNOWN', [EFFECT], []),
                ('discover', 'INTERRUPTED_BEFORE_CLAIM_CALL', [], ['SETUP_INTERRUPTED_AT_DISCOVER'])):
            with self.subTest(point=point):
                raised = self.escaped({point: 'raise:HostileInterrupt'})
                self.assert_reraised(raised, 'HostileInterrupt')  # not the SystemExit(9) of its formatters
                self.assertIsInstance(raised, KeyboardInterrupt)
                final = self.final()
                self.assertEqual((final['status'], final['unknown'], final['interrupted'], final['setup_uncertain']),
                                 (status, unknown, True, uncertain))
                self.assertEqual((final['exception']['type'], final['exception']['message'], final['exception']['repr']),
                                 ('HostileInterrupt', '<str() raised SystemExit>', '<repr() raised SystemExit>'))
                self.assert_nonproceed()

    def test_formatter_interrupt_helpers_queue_rather_than_swallow(self):
        class Exits(Exception):
            def __str__(self):
                raise SystemExit(3)
        queued = []
        record = CALLER.exception_record(Exits('x'), queued)
        self.assertEqual(record['message'], '<str() raised SystemExit>')
        self.assertEqual([type(q).__name__ for q in queued], ['SystemExit'], 'queued for the ordered reraise')
        with self.assertRaises(SystemExit):  # without the caller's list it is never swallowed
            CALLER.safe_text(str, Exits('x'))
        self.assertEqual(CALLER.safe_text(str, ValueError('plain')), 'plain')

    # ---- CSR-01 follow-up: an interrupt inside the FINAL attempt itself (encoding, write, flush/fsync, close)
    # Injected at the caller's module boundary only (its `canonical`, its `Journal` stream, its `open`); the caller
    # has no test hook. The real join classifies against a retired, unforced owner record whose driver exited 130.
    def journal_state(self):
        """(raw bytes, complete FINAL records, torn tail) without assuming the journal is well formed."""
        raw = self.journal.read_bytes()
        lines = raw.split(b'\n')
        finals = [json.loads(line) for line in lines[:-1] if b'"kind":"FINAL"' in line]
        return raw, finals, lines[-1]

    def joined_interrupted_owner(self):
        owner = owner_record(binding())
        owner['driver']['exit_code'] = 130  # a nonzero driver exit is opaque to the join
        return JOIN_MOD.classify_journal(self.journal.read_bytes(), canon(owner), RUN, OP)

    def inject_final_encoding(self, raises):
        """The caller's canonical() raises raises[i] on its i-th encoding of a kind-FINAL record; later ones succeed."""
        original, seen = CALLER.canonical, []
        self.original_canonical = original

        def injected(value):
            if type(value) is dict and value.get('kind') == 'FINAL':
                seen.append(value)
                if len(seen) <= len(raises):
                    raise raises[len(seen) - 1]
            return original(value)
        CALLER.canonical = injected
        self.addCleanup(setattr, CALLER, 'canonical', original)
        return seen

    def run_raising(self):
        self.journal.unlink(missing_ok=True)
        try:
            code = self.run_caller()
        except BaseException as exc:
            return exc
        self.fail('the caller returned %r instead of reraising' % (code,))

    def assert_never_proceeds(self, expected_class=None):
        raw, finals, torn = self.journal_state()
        joined = self.joined_interrupted_owner()  # the join first: a false proceed is the failure that matters
        self.assertNotEqual(joined['classification'], 'RESULT_PRESENT_RETIRED', (joined, finals))
        self.assertIs(joined['proceed_without_reconciliation'], False)
        self.assertLessEqual(len(finals), 1, 'never more than one FINAL line')
        for final in finals:
            self.assertIs(final['interrupted'], True, final)
            self.assertNotEqual(final['status'], 'CANONICAL_ROTATION_ROTATED')
            self.assertTrue(final['unknown'], 'after entry the canonical rotation effect is unknown')
        if expected_class is not None:
            self.assertEqual(joined['classification'], expected_class, joined)
        return raw, finals, torn

    def test_interrupt_at_the_first_final_encoding_never_joins_as_proceed(self):
        # Pro's counterexample: ROTATED returned, one interrupt at the first encoding of the kind-FINAL record.
        for interrupt in (KeyboardInterrupt('injected at FINAL encoding'), SystemExit(5)):
            with self.subTest(interrupt=type(interrupt).__name__):
                seen = self.inject_final_encoding([interrupt])
                raised = self.run_raising()
                self.assertIs(raised, interrupt, 'the same (first) interrupt is reraised')
                raw, finals, torn = self.assert_never_proceeds('RESULT_UNKNOWN_EFFECTS_RETIRED')
                self.assertEqual(len(finals), 1)
                self.assertEqual(torn, b'', 'the written FINAL is whole')
                self.assertEqual((finals[0]['status'], finals[0]['unknown'], finals[0]['claim_entered']),
                                 ('CANONICAL_ROTATION_INTERRUPTED_EFFECTS_UNKNOWN', [EFFECT], True))
                self.assertEqual(finals[0]['claim_result']['status'], 'ROTATED', 'the returned object is kept')
                self.assertEqual(seen[0]['status'], 'CANONICAL_ROTATION_ROTATED', 'the injection hit the success FINAL')
                CALLER.canonical = self.original_canonical  # restore before the next subtest

    def test_interrupt_again_on_the_conservative_reattempt_fails_closed(self):
        first = KeyboardInterrupt('first, at FINAL encoding')
        self.inject_final_encoding([first] + [SystemExit(11) for _ in range(8)])
        raised = self.run_raising()
        self.assertIs(raised, first, 'the first interrupt, not a later one')
        raw, finals, torn = self.assert_never_proceeds('RETIRED_RESULT_MISSING')
        self.assertEqual((finals, torn), ([], b''), 'no FINAL bytes at all: fail closed')
        self.assertEqual(json.loads(raw.splitlines()[-1])['kind'], 'CLAIM_CALL_ENTERING')

    def fault_journal(self, mode, interrupt):
        """The caller's Journal, its stream wrapped so that the kind-FINAL write interrupts once (`mode`)."""
        original = CALLER.Journal
        self.original_journal = original
        state = {'armed': False, 'fired': False}

        class FaultStream:
            def __init__(self, inner):
                self.inner = inner

            def __getattr__(self, name):
                return getattr(self.inner, name)

            def fire(self):
                state['fired'] = True
                raise interrupt

            def write(self, data):
                data = bytes(data)
                if b'"kind":"FINAL"' in data and not state['fired']:
                    if mode == 'partial-write':
                        self.inner.write(data[:len(data) // 2])
                        self.fire()
                    state['armed'] = True
                return self.inner.write(data)

            def flush(self):
                self.inner.flush()
                if mode == 'flush' and state['armed'] and not state['fired']:
                    self.fire()

            def close(self):
                self.inner.close()
                if mode == 'close' and state['armed'] and not state['fired']:
                    self.fire()

        class FaultJournal(original):
            def __init__(self, path, code):
                super().__init__(path, code)
                self._stream = FaultStream(self._stream)
        CALLER.Journal = FaultJournal
        self.addCleanup(setattr, CALLER, 'Journal', original)
        return state

    def test_interrupt_in_the_final_write_flush_or_close_withdraws_it(self):
        for mode in ('partial-write', 'flush', 'close'):
            with self.subTest(mode=mode):
                interrupt = KeyboardInterrupt('injected at FINAL ' + mode)
                state = self.fault_journal(mode, interrupt)
                raised = self.run_raising()
                self.assertIs(state['fired'], True, 'the injection happened')
                self.assertIs(raised, interrupt)
                raw, finals, torn = self.assert_never_proceeds('RETIRED_RESULT_MISSING')
                self.assertEqual((finals, torn), ([], b''), 'the FINAL was withdrawn, not left whole')
                self.assertEqual(json.loads(raw.splitlines()[-1])['kind'], 'CLAIM_CALL_ENTERING')
                CALLER.Journal = self.original_journal  # restore before the next subtest

    def test_a_torn_final_left_when_withdrawal_fails_is_not_a_proceed(self):
        # The withdrawal's own reopen fails: the half-written FINAL stays torn and the real join refuses it.
        interrupt = KeyboardInterrupt('injected at FINAL partial write')
        self.fault_journal('partial-write', interrupt)

        def no_reopen(*args, **kwargs):
            raise OSError('stand-in: journal cannot be reopened')
        CALLER.open = no_reopen
        self.addCleanup(lambda: CALLER.__dict__.pop('open', None))
        raised = self.run_raising()
        self.assertIs(raised, interrupt)
        raw, finals, torn = self.assert_never_proceeds('RECORD_INVALID')
        self.assertEqual(finals, [])
        self.assertNotEqual(torn, b'', 'a torn FINAL remains; nothing was appended after it')

    def test_injection_harness_without_a_fault_still_proceeds(self):
        seen = self.inject_final_encoding([])
        state = self.fault_journal('none', KeyboardInterrupt('never raised'))
        self.journal.unlink(missing_ok=True)
        self.assertEqual(self.run_caller(), 0)
        self.assertEqual(len(seen), 1, 'the harness saw the one FINAL encoding')
        self.assertIs(state['fired'], False)
        final = self.final()
        self.assertEqual((final['status'], final['interrupted'], final['unknown']),
                         ('CANONICAL_ROTATION_ROTATED', False, []))
        joined = self.joined_interrupted_owner()
        self.assertEqual(joined['classification'], 'RESULT_PRESENT_RETIRED', joined)
        self.assertIs(joined['proceed_without_reconciliation'], True)

    def test_lone_surrogate_in_a_post_entry_exception_and_a_discover_refusal(self):
        self.control({'run': 'raise:ValueError', 'message': 'bad \udc80 text'})
        self.assertEqual(self.run_caller(), 1)
        self.assertTrue(self.journal.read_bytes().isascii(), 'the journal is ASCII JSON')
        final = self.final()
        self.assertEqual(final['status'], 'CANONICAL_ROTATION_RAISED_EFFECTS_UNKNOWN')
        self.assertEqual(final['exception']['message'], 'bad \udc80 text')
        self.assertEqual(self.joined()['classification'], 'RESULT_UNKNOWN_EFFECTS_RETIRED')
        self.control({'discover': 'raise:RotationError', 'message': 'refused \ud800 here'})
        final = self.refused('DISCOVER', 'DISCOVER_FAILED:RotationError:refused \ud800 here',
                             exception=('RotationError', '_native_rotation_claim'))
        self.assertEqual(final['exception']['message'], 'refused \ud800 here')
        self.control({'result': {'status': 'ROTATED', 'pointer': 'refs/\udfff'}})
        self.journal.unlink()
        self.assertEqual(self.run_caller(), 0)
        self.assertEqual(self.final()['claim_result']['pointer'], 'refs/\udfff')

    def test_unencodable_final_field_is_replaced_not_lost(self):
        self.assertEqual(self.run_caller(admitted=binding(extra={1, 2})), 1)
        final = self.final()
        self.assertEqual(final['final_fields_unencodable'], ['operation'])
        self.assertIn('unencodable_repr', final['operation'])
        self.assertEqual(final['status'], 'SETUP_FAILED_RESOURCES_UNCERTAIN')
        self.assertEqual(self.joined()['classification'], 'RECORD_INVALID')

    def test_source_has_no_literal_claim_pin_no_retry_loop_and_no_ambient_inputs(self):
        source = CALLER_PATH.read_text(encoding='utf-8')
        self.assertIsNone(re.search(r'[0-9a-f]{64}', source), 'no literal hash pin')
        calls = [node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and node.func.attr == 'run_canonical_rotation_v1']
        self.assertEqual(len(calls), 1, 'exactly one call site')
        self.assertEqual(source.count('os.environ'), 1, 'the environment is read only for owner admission')
        self.assertNotIn('getenv', source)
        self.assertIsNone(re.search(r'^\s*(for|while)\b', source.split('def _run(')[1], re.M),
                          'no loop in the call path')


# ----------------------------------------------------------------- real processes under the owner
@unittest.skipUnless(WINDOWS, 'Windows-only owner')
class RealOwnerTests(StandInBase):
    def run_owner(self, profile=True, timeout=120):
        self.record = self.base / 'OWNER.json'
        argv = [sys.executable, '-I', str(OWNER), '--run-id', RUN, '--operation-id', OP, '--record',
                str(self.record), '--cutoff-ms', '60000', '--stdout', str(self.base / 'driver.out'),
                '--stderr', str(self.base / 'driver.out'), '--cwd', str(self.base)]
        if profile:
            argv += ['--profile', PROFILE]
        argv += ['--', sys.executable, '-I', str(CALLER_PATH)] + self.argv()
        started = time.monotonic()
        done = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
        self.elapsed = time.monotonic() - started
        return done

    def join_cli(self):
        done = subprocess.run([sys.executable, '-I', str(JOIN), '--run-id', RUN, '--operation-id', OP,
                               '--result-journal', str(self.journal), '--owner-record', str(self.record)],
                              capture_output=True, timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_clean_rotated_joins_proceed_true_with_measured_operation(self):
        done = self.run_owner()
        self.assertEqual(done.returncode, 0, (done.stderr, (self.base / 'driver.out').read_bytes()))
        record = json.loads(self.record.read_bytes())
        self.assertIsNone(record['FORCED'])
        self.assertIs(record['RETIRED']['attested'], True)
        self.assertEqual(record['driver']['exit_code'], 0)
        final = self.final()
        self.assertEqual(final['status'], 'CANONICAL_ROTATION_ROTATED')
        self.assertEqual(final['operation'], record['operation'])
        call = self.calls('run')
        self.assertEqual(len(call), 1)
        self.assertEqual(json.loads(call[0]['operation']), record['operation'])
        self.assertEqual(call[0]['operation_type'], 'str')
        measured = record['measured_operation']
        self.assertIsInstance(measured, dict)
        self.assertIs(measured['within_time'], True)
        self.assertEqual(measured['driver_process_peak']['error'], None)
        self.assertIsInstance(measured['driver_process_peak']['peak_working_set_bytes'], int)
        joined = self.join_cli()
        self.assertEqual(joined['classification'], 'RESULT_PRESENT_RETIRED', joined)
        self.assertIs(joined['proceed_without_reconciliation'], True)

    def test_without_the_profile_the_caller_refuses_before_claim(self):
        done = self.run_owner(profile=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        record = json.loads(self.record.read_bytes())
        self.assertIsNone(record['measured_operation'])
        self.assertEqual(record['driver']['exit_code'], 2)
        final = self.final()
        self.assertEqual((final['status'], final['stage']), ('REFUSED_BEFORE_CLAIM_CALL', 'PERFORMANCE_PROFILE'))
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.join_cli()['classification'], 'RESULT_NOT_COMPLETED_RETIRED')

    def formatter_case(self, control, status, interrupted_type, exit_code):
        """CSR-01 under the real owner and the real join CLI: one FINAL, the first interrupt reraised, non-proceed."""
        self.control(control)
        done = self.run_owner()
        driver_out = (self.base / 'driver.out').read_bytes()
        self.assertEqual(done.returncode, 0, (done.stderr, driver_out))
        record = json.loads(self.record.read_bytes())
        self.assertIsNone(record['FORCED'])
        self.assertIs(record['RETIRED']['attested'], True)
        final = self.final()
        self.assertEqual((final['status'], final['interrupted']), (status, True))
        self.assertEqual(final['operation'], record['operation'])
        # The caller exited by reraising the first interrupt: SystemExit by its exit code (it prints no traceback),
        # any other interrupt by its uncaught traceback's last line naming that (module-qualified) type.
        if exit_code is not None:
            self.assertEqual(record['driver']['exit_code'], exit_code)
        else:
            self.assertIsNotNone(re.search(rb'(?m)^(?:[\w.]+\.)?%s\b' % interrupted_type.encode(), driver_out),
                                 driver_out)
        joined = self.join_cli()
        self.assertEqual(joined['classification'], 'RESULT_UNKNOWN_EFFECTS_RETIRED', joined)
        self.assertIs(joined['proceed_without_reconciliation'], False)
        return final, record

    def test_post_entry_formatter_exit_under_the_real_owner(self):
        final, record = self.formatter_case({'run': 'raise:ReprExit'}, 'CANONICAL_ROTATION_INTERRUPTED_EFFECTS_UNKNOWN',
                                            'SystemExit', 7)
        self.assertEqual((final['unknown'], final['exception']['type'], final['exception']['repr']),
                         ([EFFECT], 'ReprExit', '<repr() raised SystemExit>'))
        self.assertEqual(len(self.calls('run')), 1)

    def test_pre_call_formatter_interrupt_under_the_real_owner(self):
        final, record = self.formatter_case({'discover': 'raise:StrInterrupt'}, 'INTERRUPTED_BEFORE_CLAIM_CALL',
                                            'KeyboardInterrupt', None)
        self.assertNotIn(record['driver']['exit_code'], (0, 1, 2))
        self.assertEqual((final['stage'], final['exception']['message']),
                         ('DISCOVER', '<str() raised KeyboardInterrupt>'))
        self.assertEqual(self.calls('run'), [])

    def test_original_interrupt_with_an_exiting_formatter_under_the_real_owner(self):
        final, record = self.formatter_case({'run': 'raise:HostileInterrupt'},
                                            'CANONICAL_ROTATION_INTERRUPTED_EFFECTS_UNKNOWN', 'HostileInterrupt', None)
        self.assertNotEqual(record['driver']['exit_code'], 9, 'not the formatter SystemExit(9)')
        last = (self.base / 'driver.out').read_bytes().strip().splitlines()[-1]
        self.assertTrue(last.startswith(b'_native_rotation_claim.HostileInterrupt:'), last)
        self.assertEqual(final['exception']['message'], '<str() raised SystemExit>')

    def test_stand_in_blocking_past_the_cutoff_is_forced_and_result_missing(self):
        # The profile admits only cutoff 60000, so this waits out the real 60 s deadline (no shortened cutoff).
        self.control({'run': 'block'})
        done = self.run_owner(timeout=150)
        self.assertEqual(done.returncode, 10, done.stderr)
        self.assertGreaterEqual(self.elapsed, 59.0)
        record = json.loads(self.record.read_bytes())
        self.assertEqual((record['FORCED']['reason'], record['FORCED']['trigger']), ('CUTOFF', 'DEADLINE'))
        self.assertIs(record['RETIRED']['attested'], True)
        self.assertEqual(len(self.calls('blocking')), 1)
        kinds = [line['kind'] for line in self.journal_lines()]
        self.assertEqual(kinds[-1], 'CLAIM_CALL_ENTERING')
        self.assertNotIn('FINAL', kinds, 'the killed caller wrote no FINAL; none is manufactured')
        self.assertIs(record['measured_operation']['within_time'], False)
        joined = self.join_cli()
        self.assertEqual(joined['classification'], 'RETIRED_RESULT_MISSING', joined)
        self.assertIs(joined['proceed_without_reconciliation'], False)


if __name__ == '__main__':
    unittest.main()
