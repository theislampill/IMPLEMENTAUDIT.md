#!/usr/bin/env python3
"""Deterministic direct-child caller of the canonical CLAIM rotation, one call, no retry.

It is the command scripts/native-job-owner.py creates as its Job's root with
--profile windows-deterministic-canonical-operation-v1. It owns no Job, holds
no Job handle, ends no process and writes only its own journal (whose single
FINAL line is its RESULT); it never writes FORCED or RETIRED, which belong to
the owner record. scripts/native-owner-join.py joins the two.

Sequence (any failure stops; nothing is retried, no deadline is computed):
  1. parse arguments (refusal here: one JSON line on stdout, no journal)
  2. execute scripts/native-owner-binding.py from its exact bytes
  3. create + fsync the journal (JOURNAL_OPENED, with the code identities)
  4. admit_owner_operation_v1 on this process's environment (the only
     environment read): direct parent is the owner, in a Job
  5. --operation must equal the binding's operation_id; the binding's
     performance_profile must be the deterministic profile (lifetime-only/null
     refuses)
  6. forwarded = forward_owner_operation_v1(binding), the exact canonical str
  7. chdir to the exact --target worktree
  8. load the PHYSICAL root skills/implementaudit/scripts/claim-run-rotation.py
     of that target from its path (module __file__ is that file); no copy, no
     renamed buffer, no literal pin here: the root loader checks itself.
     Bytecode writing is off before the first physical module load
     (sys.dont_write_bytecode at import of this file). The module is registered
     in sys.modules under its process-local name _native_rotation_claim BEFORE
     it executes (CLAIM's _native_predecessor_scope_v1 requires
     sys.modules[__name__] to be the executing module); an existing binding of
     that name refuses; the registration is kept for the whole call and only the
     registration this invocation made is removed afterwards.
  9. context = claim.discover(--controller)
 10. calibration selected by CLAIM's own functions exactly as its rotate CLI
     does: --native-input -> claim._selected_or_contract(context,
     claim.projection_helper()); --tokenizer-encoding -> helper.
     token_calibration_contract_v1(); else helper.calibration_contract_v1().
     This caller never builds or substitutes a calibration.
 11. exactly ONE call: claim.run_canonical_rotation_v1(context,
     Path(--owner-map), calibration, tokenizer_encoding=..., native_input=...,
     successor_output_profile='pooled-pair-v1', _owner_operation_v1=forwarded);
     archive_profile is never passed (CLAIM/RCS select it).
 12. one FINAL, then exit.

FINAL status (join class when the owner record is RETIRED without FORCED):
  CANONICAL_ROTATION_ROTATED          returned status ROTATED; full object kept
                                      (the only proceed class: RESULT_PRESENT_RETIRED)
  CANONICAL_ROTATION_NOT_TRIGGERED    returned NOT_TRIGGERED (RESULT_NOT_COMPLETED_RETIRED:
                                      no rotation, no closing-payoff credit)
  CANONICAL_ROTATION_RECOVERED_PRIOR  returned recovery/receiving outcomes, never
  CANONICAL_ROTATION_VERIFIED_WINNER  relabelled ROTATED (RESULT_NOT_COMPLETED_RETIRED)
  CANONICAL_ROTATION_RETURNED_UNRECOGNISED   any other return; unknown=[CANONICAL_ROTATION]
                                      (RESULT_UNKNOWN_EFFECTS_RETIRED)
  CANONICAL_ROTATION_RAISED_EFFECTS_UNKNOWN  any exception after entering the call
                                      (helper or CLAIM RotationError, deadline, uncertain,
                                      custody, CAS, unexpected); type/module/message kept;
                                      unknown=[CANONICAL_ROTATION] (RESULT_UNKNOWN_EFFECTS_RETIRED)
  CANONICAL_ROTATION_INTERRUPTED_EFFECTS_UNKNOWN  interrupt after entry; interrupted=true
  REFUSED_BEFORE_CLAIM_CALL           a positively identified ordinary refusal before the
                                      call, with its exact stage and exception record:
                                      this caller's own checks; at CLAIM_LOAD an
                                      ImportError, at DISCOVER CLAIM's RotationError, at
                                      CALIBRATION CLAIM's or the selected helper's
                                      RotationError (exact type, raised directly: no
                                      __cause__/__context__). unknown=[]
                                      (RESULT_NOT_COMPLETED_RETIRED, or RECORD_INVALID
                                      when refused before admission: null ids)
  SETUP_FAILED_RESOURCES_UNCERTAIN    any other setup exception before the call (an
                                      unclassified type, a chained subprocess/cleanup
                                      error, or any failure of _selected_or_contract,
                                      which can retain producer/provider/release handles):
                                      unknown=[], setup_uncertain non-empty
                                      (RESULT_UNKNOWN_EFFECTS_RETIRED)
  INTERRUPTED_BEFORE_CLAIM_CALL       interrupt before the call; interrupted=true;
                                      setup_uncertain names the setup stage when CLAIM
                                      code had started (load, discover, calibration)
Scope of `unknown`: FINAL says unknown_scope="CANONICAL_ROTATION_MUTATIONS".
unknown=[] before the call asserts only that no canonical rotation mutation was
attempted; it says nothing about process, import, cache or handle activity of
setup, which setup_uncertain carries. FINAL also records the CLAIM module
registration (claim_module_registration).
A FORCED or incomplete owner record, or an absent FINAL, never proceeds.
An interrupt (any BaseException that is not an Exception) is recorded, FINAL is
written, then the first interrupt is re-raised, as in scripts/native-health-entry.py.
FINAL is always encodable: ASCII JSON (a lone surrogate is escaped), exception
text through guarded str()/repr(), and any unencodable field replaced by a
guarded repr. A str()/repr() (or attribute) of a recorded exception that itself
raises an interrupt leaves a "<str() raised KeyboardInterrupt>"-style marker;
that interrupt joins the same ordered list (after any original interrupt), the
FINAL becomes the INTERRUPTED_* status of where the exception arose, and the
first interrupt is still the one re-raised after FINAL (CSR-01). One decision,
after FINAL is encoded and before it is written, sees every interrupt queued so
far (handlers, formatters, identity, encoding) and makes an un-interrupted FINAL
INTERRUPTED_* by one re-encoding; interrupted again then, no FINAL is written.
An interrupt during the FINAL write, fsync or close withdraws it: the journal
is cut back to its length before FINAL (absent FINAL: RETIRED_RESULT_MISSING);
if that cut fails, at most the one line remains, torn (RECORD_INVALID) or whole.

Usage:
  native-rotation-entry.py --target DIR --controller ID --operation ID
      --owner-map PATH --journal PATH [--tokenizer-encoding PATH [--native-input]]
Exit: 0 ROTATED, 1 any other written FINAL, 2 refused (journal or not).
"""
from __future__ import annotations

import sys

# Update 19: no bytecode cache from any physical module load of this process (CLAIM sets it only at its line 130).
sys.dont_write_bytecode = True

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import types

JOURNAL_SCHEMA = 'implementaudit.native-rotation-entry-journal.v1'
PROFILE = 'windows-deterministic-canonical-operation-v1'
SUCCESSOR_OUTPUT_PROFILE = 'pooled-pair-v1'
CLAIM_RELATIVE = 'skills/implementaudit/scripts/claim-run-rotation.py'
CLAIM_EFFECT = 'CANONICAL_ROTATION'
RETURNED_STATUSES = {'ROTATED': 'CANONICAL_ROTATION_ROTATED',
                     'NOT_TRIGGERED': 'CANONICAL_ROTATION_NOT_TRIGGERED',
                     'RECOVERED_PRIOR': 'CANONICAL_ROTATION_RECOVERED_PRIOR',
                     'VERIFIED_WINNER': 'CANONICAL_ROTATION_VERIFIED_WINNER'}
ROTATED = 'CANONICAL_ROTATION_ROTATED'
RETURNED_UNRECOGNISED = 'CANONICAL_ROTATION_RETURNED_UNRECOGNISED'
RAISED = 'CANONICAL_ROTATION_RAISED_EFFECTS_UNKNOWN'
INTERRUPTED_AFTER_ENTRY = 'CANONICAL_ROTATION_INTERRUPTED_EFFECTS_UNKNOWN'
REFUSED = 'REFUSED_BEFORE_CLAIM_CALL'
SETUP_UNCERTAIN = 'SETUP_FAILED_RESOURCES_UNCERTAIN'
INTERRUPTED_BEFORE_ENTRY = 'INTERRUPTED_BEFORE_CLAIM_CALL'
UNKNOWN_SCOPE = 'CANONICAL_ROTATION_MUTATIONS'
CLAIM_MODULE_NAME = '_native_rotation_claim'  # process-local; refused if already bound
CLAIM_SETUP_STAGES = ('CLAIM_LOAD', 'DISCOVER', 'CALIBRATION')
MAX_MESSAGE = 2000

_BINDING_MODULE, _BINDING_LOADED = [], {}


class Refusal(Exception):
    """A positively identified ordinary refusal before the CLAIM call, at an exact stage."""

    def __init__(self, stage, reason, exc=None):
        super().__init__('%s: %s' % (stage, reason))
        self.stage, self.reason, self.exc = stage, reason, exc
        self.interrupts = []  # formatter interrupts queued while this refusal was built (CSR-01)


class SetupUncertain(Exception):
    """A setup failure before the CLAIM call that is not an ordinary refusal; its effects stay uncertain."""

    def __init__(self, stage, reason, uncertain, exc):
        super().__init__('%s: %s' % (stage, reason))
        self.stage, self.reason, self.uncertain, self.exc = stage, reason, list(uncertain), exc
        self.interrupts = []  # formatter interrupts queued while this failure was built (CSR-01)


def canonical(value):
    """Journal bytes: ASCII JSON, so a lone surrogate is escaped, never an encode error. The owner binding's own
    digest does not use this: it is the binding module's canonical_v1 (final_identity_v1)."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _file_identity(path):
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        return {'path': str(path), 'error': repr(exc)}
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}


def owner_binding_module_v1():
    """scripts/native-owner-binding.py beside this file, executed once from exactly the bytes journaled."""
    if not _BINDING_MODULE:
        path = Path(__file__).resolve().parent / 'native-owner-binding.py'
        raw = path.read_bytes()
        module = types.ModuleType('_native_rotation_owner_binding')
        module.__file__ = str(path)
        exec(compile(raw, str(path), 'exec', dont_inherit=True), module.__dict__)
        _BINDING_LOADED.update(path=str(path), bytes=len(raw), sha256=sha(raw))
        _BINDING_MODULE.append(module)
    return _BINDING_MODULE[0]


def final_identity_v1(binding, interrupts=None):
    """run/operation ids, the full admitted binding and the sha256 of its canonical_v1 bytes; nulls without one."""
    if binding is None:
        return {'run_id': None, 'operation_id': None, 'operation': None, 'operation_sha256': None}
    try:
        digest = sha(owner_binding_module_v1().canonical_v1(binding).encode('ascii'))
    except BaseException as failure:
        _queue_interrupt(failure, interrupts)
        digest = None
    return {'run_id': binding.get('run_id'), 'operation_id': binding.get('operation_id'),
            'operation': binding, 'operation_sha256': digest}


def _is_interrupt(exc):
    """A BaseException that is not an Exception (KeyboardInterrupt, SystemExit, ...); decided from the exact type,
    never from a __class__ the object reports."""
    return not issubclass(type(exc), Exception)


def _type_name(value):
    """type(value).__name__ read from the type's own slot: no metaclass attribute code runs."""
    return type.__dict__['__name__'].__get__(type(value))


def _queue_interrupt(failure, interrupts):
    """Called while handling `failure` raised by hostile conversion/attribute code (CSR-01). An ordinary Exception
    is the caller's to mark. An interrupt is never swallowed: with `interrupts` (the caller's ordered interrupt list,
    reraised first-in after FINAL) it is appended there; without one it propagates."""
    if _is_interrupt(failure):
        if interrupts is None:
            raise failure
        interrupts.append(failure)


def _attribute(value, name, interrupts=None):
    try:
        return getattr(value, name, None)
    except BaseException as failure:
        _queue_interrupt(failure, interrupts)
        return None


def safe_text(convert, value, interrupts=None):
    """convert(value) as at most MAX_MESSAGE characters; a raising or non-str conversion yields a bounded ASCII
    marker naming the conversion and the type of what it raised (an interrupt is queued: _queue_interrupt)."""
    try:
        text = convert(value)
        if type(text) is not str:
            raise TypeError('conversion did not return str')
    except BaseException as failure:
        _queue_interrupt(failure, interrupts)
        marker = '<%s() raised %s>' % (_attribute(convert, '__name__') or 'conversion', _type_name(failure))
        return marker.encode('ascii', 'backslashreplace').decode('ascii')[:MAX_MESSAGE]
    return text[:MAX_MESSAGE]


def _type_text(kind, name, interrupts=None):
    value = _attribute(kind, name, interrupts)
    return value if type(value) is str else safe_text(repr, value, interrupts)


def exception_record(exc, interrupts=None):
    """Type, module and qualname (so a helper RotationError and CLAIM's are distinct), guarded message/repr.
    A formatter interrupt is appended to `interrupts` (the caller's ordered list), its marker kept in the record."""
    kind = type(exc)
    code = _attribute(exc, 'code', interrupts)
    return {'type': _type_text(kind, '__name__', interrupts), 'module': _type_text(kind, '__module__', interrupts),
            'qualname': _type_text(kind, '__qualname__', interrupts),
            'message': safe_text(str, exc, interrupts), 'repr': safe_text(repr, exc, interrupts),
            'code': code if type(code) in (str, int) else None}


def _encodable_fields(fields, interrupts=None):
    """Each field that cannot be encoded is replaced by a guarded repr, so FINAL is still written."""
    out, replaced = {}, []
    for key, value in fields.items():
        try:
            canonical(value)
            out[key] = value
        except BaseException as failure:
            _queue_interrupt(failure, interrupts)
            out[key] = {'unencodable_repr': safe_text(repr, value, interrupts), 'error': _type_name(failure)}
            replaced.append(key)
    out['final_fields_unencodable'] = sorted(replaced)
    return out


def ordinary_refusal_v1(exc, refusal_types):
    """A positively identified ordinary validation refusal: exactly one of the named types (by identity, never a
    subclass), raised directly: no __cause__ or __context__ (a chained subprocess failure or carried cleanup error)."""
    return (any(isinstance(kind, type) and type(exc) is kind for kind in refusal_types)
            and exc.__cause__ is None and exc.__context__ is None)


def setup_failure_v1(stage, exc, refusal_types, uncertain):
    interrupts = []
    reason = stage + '_FAILED:' + _type_name(exc) + ':' + safe_text(str, exc, interrupts)
    if ordinary_refusal_v1(exc, refusal_types):
        failure = Refusal(stage, reason, exc)
    else:
        failure = SetupUncertain(stage, reason, uncertain, exc)
    failure.interrupts = interrupts
    return failure


class Journal:
    """Append-only fsynced JSONL; exactly one FINAL, last."""

    def __init__(self, path, code):
        self.path = Path(path)
        self._stream = self.path.open('xb', buffering=0)  # unbuffered: no held bytes can reach the file later
        self.write('JOURNAL_OPENED', schema=JOURNAL_SCHEMA, pid=os.getpid(), code=code)

    def write(self, kind, **fields):
        self._append(canonical(dict(fields, kind=kind)) + b'\n')

    def _append(self, record):
        view = memoryview(record)
        while view:
            written = self._stream.write(view)
            if type(written) is not int or not 0 < written <= len(view):
                raise OSError('journal write made no valid progress')
            view = view[written:]
        self._stream.flush()
        os.fsync(self._stream.fileno())

    @staticmethod
    def encode_final(fields, interrupts):
        """The FINAL bytes for `fields` (an unencodable field replaced by a guarded repr), or None. Writes nothing.
        An interrupt raised while encoding is queued on `interrupts`, never raised, so that the caller's one decision
        sees it; an ordinary failure of the fallback itself propagates."""
        try:
            return canonical(dict(fields, kind='FINAL'))
        except BaseException as failure:
            _queue_interrupt(failure, interrupts)
        try:
            return canonical(dict(_encodable_fields(fields, interrupts), kind='FINAL'))
        except BaseException as failure:
            _queue_interrupt(failure, interrupts)
            if _is_interrupt(failure):
                return None
            raise

    def final(self, record, interrupts):
        """Write the one encoded FINAL line `record` (None: none), fsync and close; nothing is written afterwards.
        An interrupt during the write, flush, fsync or close is queued, never raised, and the FINAL is withdrawn
        (_withdraw). An ordinary failure propagates after the close, as before."""
        offset = None
        try:
            if record is not None:
                offset = self._stream.tell()
                self._append(record + b'\n')
            self._stream.close()
        except BaseException as failure:
            if not _is_interrupt(failure):
                self._stream.close()
                raise
            interrupts.append(failure)
            self._withdraw(offset, interrupts)

    def _withdraw(self, offset, interrupts):
        """After an interrupt in the FINAL write: close, then ONE attempt to cut the journal back to `offset`, its
        length before FINAL, so that even a FINAL line written whole is gone (the join: RETIRED_RESULT_MISSING). If
        the cut cannot complete, at most that one line remains: torn (RECORD_INVALID), or whole only if it was
        already whole. A further interrupt is queued; an ordinary failure here is not raised over the interrupt."""
        try:
            self._stream.close()  # unbuffered: closing writes nothing more
        except BaseException as failure:
            if _is_interrupt(failure):
                interrupts.append(failure)
        if offset is None:
            return
        try:
            with open(self.path, 'r+b', buffering=0) as stream:
                stream.truncate(offset)
                os.fsync(stream.fileno())
        except BaseException as failure:
            if _is_interrupt(failure):
                interrupts.append(failure)


def code_identity_v1():
    here = Path(__file__).resolve()
    binding = (dict(_BINDING_LOADED, executed=True) if _BINDING_LOADED
               else dict(_file_identity(here.parent / 'native-owner-binding.py'), executed=False))
    return {'caller': _file_identity(here), 'owner_binding_module': binding}


def _refused_before_journal(reason, **fields):
    print(json.dumps(dict(fields, status='REFUSED_BEFORE_JOURNAL', reason=reason, journal_written=False),
                     sort_keys=True))


def claim_registration_v1():
    """This invocation's own sys.modules registration of the CLAIM module (filled by load_claim_v1)."""
    return {'name': CLAIM_MODULE_NAME, 'registered': False, 'removed': False, 'module': None}


def release_claim_registration_v1(registration):
    """Remove only the registration this invocation made, and only while it still names this module."""
    module = registration.get('module')
    if registration['registered'] and module is not None and sys.modules.get(registration['name']) is module:
        del sys.modules[registration['name']]
        registration['removed'] = True


def load_claim_v1(target, registration):
    """The target's physical root CLAIM, executed by its own path-bound loader (module __file__ = that file),
    registered under its process-local name before it executes and kept registered for the whole call."""
    path = target / CLAIM_RELATIVE
    try:
        mode = os.lstat(path).st_mode
    except OSError as exc:
        raise Refusal('CLAIM_LOAD', 'CLAIM_SOURCE_ABSENT:' + type(exc).__name__, exc)
    if not stat.S_ISREG(mode):
        raise Refusal('CLAIM_LOAD', 'CLAIM_SOURCE_NOT_A_REGULAR_FILE')
    name = registration['name']
    if name in sys.modules:  # an unexpected preexisting binding is never replaced or reused
        raise Refusal('CLAIM_LOAD', 'CLAIM_MODULE_NAME_ALREADY_BOUND:' + name)
    sys.dont_write_bytecode = True  # already set at import; restated at the only physical load
    spec = importlib.util.spec_from_file_location(name, path)
    claim = importlib.util.module_from_spec(spec)
    sys.modules[name] = claim
    registration.update(registered=True, module=claim)
    try:
        spec.loader.exec_module(claim)
    except Exception as exc:
        # CLAIM's own load-identity refusals raise ImportError directly; anything else leaves import state unknown.
        failure = setup_failure_v1('CLAIM_LOAD', exc, (ImportError,), ['CLAIM_IMPORT_UNCLASSIFIED_FAILURE'])
        failure.reason = 'CLAIM_LOAD_FAILED:' + _type_name(exc) + ':' + safe_text(str, exc, failure.interrupts)
        raise failure from exc
    for attribute in ('discover', 'run_canonical_rotation_v1'):
        if not callable(getattr(claim, attribute, None)):
            raise Refusal('CLAIM_LOAD', 'CLAIM_MISSING_' + attribute.upper())
    return claim, path


def _claim_type(module, name):
    value = _attribute(module, name)
    return value if isinstance(value, type) else None


def select_calibration_v1(claim, context, tokenizer_encoding, native_input):
    """CLAIM's own selection, exactly as its rotate CLI makes it; never a caller-built calibration.

    Raises Refusal for a positively identified ordinary refusal, SetupUncertain otherwise. Any failure of
    _selected_or_contract is uncertain: it can retain producer/provider/release handles before refusing."""
    claim_refusal = _claim_type(claim, 'RotationError')
    try:
        helper = claim.projection_helper()
    except Exception as exc:
        raise setup_failure_v1('CALIBRATION', exc, (claim_refusal,), ['PROJECTION_HELPER_UNCLASSIFIED_FAILURE'])
    if native_input:
        try:
            return claim._selected_or_contract(context, helper)
        except Exception as exc:
            raise setup_failure_v1('CALIBRATION', exc, (), ['NATIVE_SELECTION_RETAINED_RESOURCES_UNRESOLVED'])
    try:
        if tokenizer_encoding:
            return helper.token_calibration_contract_v1()
        return helper.calibration_contract_v1()
    except Exception as exc:
        raise setup_failure_v1('CALIBRATION', exc, (claim_refusal, _claim_type(helper, 'RotationError')),
                               ['CALIBRATION_UNCLASSIFIED_FAILURE'])


def parse_args(argv):
    parser = argparse.ArgumentParser(prog='native-rotation-entry.py', description=__doc__.splitlines()[0])
    parser.add_argument('--target', required=True)
    parser.add_argument('--controller', required=True)
    parser.add_argument('--operation', required=True)
    parser.add_argument('--owner-map', required=True)
    parser.add_argument('--journal', required=True)
    parser.add_argument('--tokenizer-encoding', default=None)
    parser.add_argument('--native-input', action='store_true')
    options = parser.parse_args(argv)
    if options.native_input and not options.tokenizer_encoding:
        parser.error('--native-input requires --tokenizer-encoding')
    for name in ('target', 'controller', 'operation', 'owner_map', 'journal'):
        if not getattr(options, name):
            parser.error('--%s must be non-empty' % name.replace('_', '-'))
    return options


def main(argv=None, *, admit=None):
    """`admit` defaults to the binding module's admit_owner_operation_v1; tests may inject it in-process."""
    argv = sys.argv[1:] if argv is None else list(argv)
    try:
        options = parse_args(argv)
    except SystemExit as exc:
        if exc.code in (0, None):
            raise
        _refused_before_journal('ARGUMENTS_INVALID')
        return 2
    if os.name != 'nt':
        _refused_before_journal('REQUIRES_WINDOWS')
        return 2
    try:
        module = owner_binding_module_v1()
    except Exception as exc:
        _refused_before_journal('OWNER_BINDING_MODULE_UNAVAILABLE', error=type(exc).__name__)
        return 2
    admit = module.admit_owner_operation_v1 if admit is None else admit
    try:
        journal = Journal(options.journal, code_identity_v1())
    except Exception as exc:
        _refused_before_journal('JOURNAL_NOT_CREATABLE', error=type(exc).__name__)
        return 2
    return _run(options, journal, module, admit)


def interrupted_final_v1(final, entered):
    """The conservative FINAL of an interrupt the recorded fields do not yet show (CSR-01): INTERRUPTED_* where the
    run stood, never a clean or returned outcome; after entry the canonical rotation effect is unknown."""
    final['interrupted'] = True
    if entered:
        final.update(status=INTERRUPTED_AFTER_ENTRY, claim_entered=True, unknown=[CLAIM_EFFECT])
    else:
        final['status'] = INTERRUPTED_BEFORE_ENTRY
        if final['stage'] in CLAIM_SETUP_STAGES:
            final['setup_uncertain'] = list(final['setup_uncertain']) + ['SETUP_INTERRUPTED_AT_' + final['stage']]


def _run(options, journal, module, admit):
    binding, entered, interrupts, stage = None, False, [], None
    registration = claim_registration_v1()
    final = {'status': None, 'stage': None, 'reason': None, 'claim_entered': False, 'claim_result': None,
             'exception': None, 'unknown': [], 'unknown_scope': UNKNOWN_SCOPE, 'setup_uncertain': [],
             'interrupted': False}

    def note(kind, **fields):
        """Journal events before FINAL; a write failure is not hidden (it stops the entry)."""
        journal.write(kind, **fields)

    try:
        stage = 'OWNER_ADMISSION'
        try:
            admitted = admit(os.environ)
        except Exception as refusal:
            code = _attribute(refusal, 'code')
            raise Refusal(stage, code if type(code) is str and code else type(refusal).__name__, refusal)
        stage = 'OPERATION_ARGUMENT'
        if type(admitted) is not dict or admitted.get('operation_id') != options.operation:
            raise Refusal(stage, 'OWNER_OPERATION_ARGUMENT_MISMATCH')
        binding = admitted
        note('OWNER_OPERATION_ADMITTED', operation=binding)
        stage = 'PERFORMANCE_PROFILE'
        if binding.get('performance_profile') != PROFILE:
            raise Refusal(stage, 'OWNER_OPERATION_PROFILE_NOT_DETERMINISTIC')
        stage = 'FORWARD'
        try:
            forwarded = module.forward_owner_operation_v1(binding)
        except Exception as exc:
            code = _attribute(exc, 'code')
            raise Refusal(stage, code if type(code) is str and code else type(exc).__name__, exc)
        if type(forwarded) is not str:
            raise Refusal(stage, 'FORWARDED_OPERATION_NOT_STR')
        stage = 'TARGET'
        target = Path(options.target)
        try:
            if not target.is_absolute() or target.resolve(strict=True) != target or not target.is_dir():
                raise Refusal(stage, 'TARGET_NOT_AN_EXACT_ABSOLUTE_DIRECTORY')
            os.chdir(target)  # claim.discover resolves the worktree from the current directory.
        except OSError as exc:
            raise Refusal(stage, 'TARGET_UNUSABLE:' + type(exc).__name__, exc)
        stage = 'CLAIM_LOAD'
        claim, claim_path = load_claim_v1(target, registration)
        note('CLAIM_LOADED', path=str(claim_path), module_file=str(getattr(claim, '__file__', None)),
             module_name=registration['name'], registered=True, identity_after_load=_file_identity(claim_path))
        stage = 'DISCOVER'
        try:
            context = claim.discover(options.controller)
        except Exception as exc:
            raise setup_failure_v1(stage, exc, (_claim_type(claim, 'RotationError'),),
                                   ['DISCOVER_UNCLASSIFIED_FAILURE'])
        stage = 'CALIBRATION'
        calibration = select_calibration_v1(claim, context, options.tokenizer_encoding, options.native_input)
        stage = 'CLAIM_CALL'
        note('CLAIM_CALL_ENTERING', effect=CLAIM_EFFECT, successor_output_profile=SUCCESSOR_OUTPUT_PROFILE,
             owner_map=options.owner_map, tokenizer_encoding=options.tokenizer_encoding,
             native_input=options.native_input)
        entered = True
        # Exactly one call. No loop, no retry, no deadline of this caller's own: the callee checks the original one.
        # archive_profile is deliberately not passed (Update 19: CLAIM/RCS select it; pooled output stays explicit).
        result = claim.run_canonical_rotation_v1(
            context, Path(options.owner_map), calibration,
            tokenizer_encoding=options.tokenizer_encoding, native_input=options.native_input,
            successor_output_profile=SUCCESSOR_OUTPUT_PROFILE, _owner_operation_v1=forwarded)
        final['claim_entered'] = True
        returned = result.get('status') if type(result) is dict else None
        try:
            canonical(result)
            final['claim_result'] = result
        except (TypeError, ValueError, RecursionError) as exc:
            final['claim_result'] = {'unserialisable_repr': safe_text(repr, result), 'error': type(exc).__name__}
            returned = None
        if type(returned) is str and returned in RETURNED_STATUSES:
            final['status'] = RETURNED_STATUSES[returned]
        else:
            final['status'], final['unknown'] = RETURNED_UNRECOGNISED, [CLAIM_EFFECT]
    # CSR-01: every exception formatter below runs with the ordered `interrupts` list, so an interrupt it raises is
    # queued after any original interrupt (which is appended first) instead of escaping before FINAL.
    except Refusal as refusal:
        interrupts.extend(refusal.interrupts)
        final.update(status=REFUSED, stage=refusal.stage, reason=refusal.reason[:MAX_MESSAGE],
                     exception=None if refusal.exc is None else exception_record(refusal.exc, interrupts))
    except SetupUncertain as failure:
        interrupts.extend(failure.interrupts)
        final.update(status=SETUP_UNCERTAIN, stage=failure.stage, reason=failure.reason[:MAX_MESSAGE],
                     setup_uncertain=failure.uncertain, exception=exception_record(failure.exc, interrupts))
    except BaseException as exc:
        interrupted = _is_interrupt(exc)
        if interrupted:
            interrupts.append(exc)
        final['exception'] = exception_record(exc, interrupts)
        final['interrupted'] = interrupted
        if entered:
            final['claim_entered'] = True
            final['unknown'] = [CLAIM_EFFECT]
            final['status'] = INTERRUPTED_AFTER_ENTRY if interrupted else RAISED
        else:
            # Never flattened into a clean refusal: an unclassified exception (or interrupt) during CLAIM setup
            # leaves that setup's effects uncertain; before CLAIM code ran only this caller's own state is involved.
            final['status'] = INTERRUPTED_BEFORE_ENTRY if interrupted else SETUP_UNCERTAIN
            final['stage'] = stage
            final['reason'] = 'CALLER_FAILED_BEFORE_CLAIM_CALL:' + _type_name(exc)
            if stage in CLAIM_SETUP_STAGES:
                final['setup_uncertain'] = [('SETUP_INTERRUPTED_AT_' if interrupted else 'SETUP_FAILED_AT_') + stage]
            elif not interrupted:
                final['setup_uncertain'] = ['CALLER_UNCLASSIFIED_FAILURE_AT_' + str(stage)]
    finally:
        release_claim_registration_v1(registration)
    final['claim_module_registration'] = {k: registration[k] for k in ('name', 'registered', 'removed')}
    record, final_failure = None, None
    try:
        identity = final_identity_v1(binding, interrupts)
        record = journal.encode_final(dict(final, successor_output_profile=SUCCESSOR_OUTPUT_PROFILE, **identity),
                                      interrupts)
        # THE one decision (CSR-01). Every interrupt queued before the write is in view here: the original one,
        # any formatter's, identity's and FINAL encoding's own. Interrupted, yet FINAL does not say so: one
        # conservative re-encoding; interrupted again during it: no FINAL at all (fail closed), no further attempt.
        if interrupts and not final['interrupted']:
            interrupted_final_v1(final, entered)
            queued = len(interrupts)
            record = journal.encode_final(dict(final, successor_output_profile=SUCCESSOR_OUTPUT_PROFILE,
                                               **identity), interrupts)
            if len(interrupts) != queued:
                record = None
    except BaseException as failure:  # an interrupt delivered between these steps, or the fallback's own failure
        record = None
        if _is_interrupt(failure):
            interrupts.append(failure)
        else:
            final_failure = failure
    try:
        journal.final(record, interrupts)  # an interrupt from here on withdraws the FINAL instead (Journal._withdraw)
    except BaseException as failure:
        if _is_interrupt(failure):
            interrupts.append(failure)
        elif final_failure is None:
            final_failure = failure
    if interrupts:
        raise interrupts[0]  # The first interrupt, after FINAL (or after FINAL's own failure).
    if final_failure is not None:
        raise final_failure
    print(json.dumps({'status': final['status'], 'stage': final['stage'], 'journal': str(options.journal)},
                     sort_keys=True))
    if final['status'] == ROTATED:
        return 0
    return 2 if final['status'] == REFUSED else 1


if __name__ == '__main__':
    raise SystemExit(main())
