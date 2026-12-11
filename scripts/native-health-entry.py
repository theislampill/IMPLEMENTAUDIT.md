#!/usr/bin/env python3
"""Bounded strict-profile native health/input entry over EXISTING owners.

Repository-only composition. It owns no protocol, grant, currentness or ref
writer. It sequences the existing owners exactly once:

  Stage-A startup (owned_stdio_or_start.open_owned_or_stage_a_v1, startup scope
  WITHOUT_MODEL_OR_ROTATION) -> producer.seal -> initial_transfer_and_open_v1 ->
  prepare_owned_rotation_observation_v1 + NativeInputPreparationV1.register ->
  wait for the SEPARATE claim CLI request -> arm_next_prepared_rotation_input_v1
  (existing _issue_prepared_window_v2) -> exactly one operator-authorized
  tool-free turn/start -> terminal + closing thread/read -> READY through
  publish_prepared_rotation_input_v1 -> wait for the claim CLI executor to exit
  -> existing reservation finish/revoke -> loop close -> stdio retirement readback.

Every operator object is read from an explicit directory and is never
synthesized. Every OPEN/REGISTERED/REQUESTED/READY/CLAIMED/turn effect is
journaled with its real disposition; an uncertain outcome is UNKNOWN and is
never retried or resent.

D7: this driver owns no Job and ends no process. It runs as the direct child of
the outside owner (scripts/native-job-owner.py), which holds the only Job,
enforces the operation cutoff and retires the Job's members after the driver
exits (processes started outside the Job through brokers are not covered).
Before admission the driver only parses arguments, executes
scripts/native-owner-binding.py from its exact bytes and creates + fsyncs this
journal (JOURNAL_OPENED). On Windows it then refuses (REFUSED_BEFORE_RUN, null
ids, before any operator object, chdir or owner load) unless that module admits
the owner's operation binding (present, valid, unexpired, parent is the owner,
in a Job) and --operation equals the binding's operation_id. Every driver
deadline is the owner deadline minus a fixed reserve
(CLEANUP_RESERVE_SECONDS for work and waits, FINAL_RESERVE_SECONDS for the stdio
close and FINAL); none is ever extended. FINAL carries run_id/operation_id, the
full admitted binding ("operation") and the sha256 of its canonical bytes
("operation_sha256"), "unknown", "interrupted", and a
retirement block reporting only what the driver itself observed of the worker it
spawned (scope DRIVER_OBSERVED): WORKER_EXIT_OBSERVED needs host exit, both
pipes closed, both stdio workers stopped, EOF by the stdio owner's cutoff, launch
sealed and no producer pin outstanding; anything else is INCOMPLETE with its
reasons. No whole-family claim is made here: that is the owner's record, joined
with this journal's single FINAL by scripts/native-owner-join.py.

--scope is required and has no default. --scope full refuses outright with
FULL_SCOPE_REFUSED_MODEL_TURN_AUTHORITY_SCHEMA_UNADOPTED unless
--acknowledge-unadopted-model-turn-authority is passed: its model-turn authority
is this driver's own schema, not adopted by any product owner, so full scope
remains blocked for real runs until an owner adopts an authority mechanism.

--scope stage-a-only ends after Stage A: the same B1 pause and the same
launcher, then the actual startup facts are journaled (identities, binary,
shapes, method names and key sets; credential-shaped strings redacted), the
launcher closes, retirement is read back, and FINAL records model_turns and
rotation as observed (requests admitted to the wire; full-scope steps entered).
Every request other than the launcher's own startup requests is refused at the
ledger send site, the journal admits only STAGE_A_STARTUP, and every full-scope
step refuses. Whenever a producer existed, the observer's diagnosis (frames,
admitted/refused requests, loop and ledger failure reasons) is journaled before
FINAL, including when the strict ledger rejected a startup frame.

--scope health-only is the stage-a-only startup in the same launcher, process
and thread, then exactly ONE tool-free health turn/start (effect
HEALTH_TURN_START, a fixed one-text-item input) under the operator decision
named by --health-turn-decision (exact fields; its sha256 is recorded), then the
terminal, the closing thread/read, the strict witness (ledger quiescence
receipt, closing-read source, exact raw usage and reported window for that
thread/turn by the existing pure parsers, no tool or approval frame), and the
same launcher close and retirement readback. Nothing of the full route runs: no
seal, selection, transfer, OPEN, preparation, requester, reservation, native
lease, window issuance, READY, claim CLI or rotation. Its FINAL statuses are
its own (HEALTH_ONLY_COMPLETED on success; never COMPLETED_ONE_BOUNDED_ENTRY).
It refuses --acknowledge-unadopted-model-turn-authority. One attempt: after
dispatch any failure is HEALTH_ONLY_TURN_WITNESS_FAILED_OR_UNKNOWN, never a
clean refusal and never retried.

Exit paths: once the journal is open every path writes exactly one FINAL
(setup failures before run(), an owner-admission refusal included, write
REFUSED_BEFORE_RUN with launched=false and receipt_spent=false). Refusals before the journal opens (invalid arguments,
non-Windows, unacknowledged full scope, journal not creatable) print one JSON
line with launched=false and receipt_spent=false and write no journal.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import hmac
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import time
import types

JOURNAL_SCHEMA = 'implementaudit.native-health-entry-journal.v1'
AUTHORITY_SCHEMA = 'implementaudit.native-model-turn-authority.v1'
AUTHORITY_EFFECT = 'ONE_TOOL_FREE_TURN_START_ON_SELECTED_WINDOW_THREAD'
DECISION_SCHEMA = 'implementaudit.native-model-turn-decision.v1'  # NEW; not adopted by product owners.
DECISION_EFFECT = 'APPROVE_EXACT_MODEL_TURN_AUTHORITY_BODY'
OBSERVATION_MAX_AGE_MS = 30000          # Equal to the existing receiver window; never enlarged.
TRANSFER_DEADLINE_SECONDS = 30          # initial_transfer_and_open_v1 refuses >30 s.
MAX_INPUT_TEXT_BYTES = 4096
DISPOSITIONS = {'CONFIRMED', 'REFUSED_BEFORE_EFFECT', 'UNKNOWN', 'RETAINED', 'REVOKED_BY_EXISTING_OWNER'}
WINDOW_PROFILE_V2 = 'codex-app-server-stable-owned-stdio-window-v2'

# Operator-selected scope; there is no default (--scope is required). FULL is the unchanged composition.
# STAGE_A_ONLY is the launcher's own startup effect (ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION)
# and nothing else: no seal, selection, transfer, route OPEN, preparation, turn or claim CLI.
SCOPE_FULL = 'full'
SCOPE_STAGE_A_ONLY = 'stage-a-only'
# HEALTH_ONLY: the STAGE_A_ONLY startup, then exactly ONE tool-free health turn on that thread with its strict
# observation, then retirement. No seal, selection, transfer, route OPEN, preparation, requester, reservation,
# native lease, window issuance, READY or claim CLI. Its turn needs an explicit operator decision (below).
SCOPE_HEALTH_ONLY = 'health-only'
SCOPES = (SCOPE_FULL, SCOPE_STAGE_A_ONLY, SCOPE_HEALTH_ONLY)
STAGE_A_ONLY_EFFECTS = frozenset({'STAGE_A_STARTUP'})
# Requests the launcher itself sends (owned_stdio_or_start.py open_owned_or_stage_a_v1: initialize, initialized,
# the pre-thread config/read, thread/start, optional thread/name/set, thread/read); every other method is
# refused at the ledger send site before the frame is queued for the pipe.
STAGE_A_ONLY_REQUESTS = frozenset({'initialize', 'initialized', 'config/read', 'thread/start', 'thread/name/set',
                                   'thread/read'})
# Launcher refusal stages after its one-shot attempt marker and before any thread (owned_stdio_or_start.py
# StageAAdmissionRefusal). The attempt is spent and the vendor image ran; never retried, never zero-effect.
ADMISSION_REFUSAL_CLASSIFICATIONS = {'PRE_SERVER_POLICY_REFUSED': 'ATTEMPT_CONSUMED_PRE_SERVER_POLICY_REFUSED',
                                     'PRE_THREAD_CONFIG_REFUSED': 'ATTEMPT_CONSUMED_PRE_THREAD_CONFIG_REFUSED'}
MAX_ADMISSION_SIDECAR_BYTES = 64 * 1024
STAGE_A_ONLY_COMPLETED = 'STAGE_A_ONLY_COMPLETED'
# Full scope: the work completed but at least one journal write failed; never main()'s success status.
FULL_COMPLETED_JOURNAL_INCOMPLETE = 'COMPLETED_WITH_INCOMPLETE_JOURNAL'
# MJ2/M3: the full-scope model-turn authority is the driver's own, unadopted schema. FULL refuses
# outright unless the operator explicitly acknowledges that; it stays blocked for real runs until a
# product owner adopts and verifies an authority mechanism.
FULL_SCOPE_UNACKNOWLEDGED = 'FULL_SCOPE_REFUSED_MODEL_TURN_AUTHORITY_SCHEMA_UNADOPTED'
STAGE_A_ONLY_FACTS_SCHEMA = 'implementaudit.native-stage-a-only-startup-facts.v1'
MAX_OBSERVED_FRAMES = 1024
# HEALTH_ONLY. The turn's authority is an explicit operator decision file (--health-turn-decision), validated
# exactly before any owner load or spawn; it is NOT the full scope's model-turn authority/decision and does not use
# or weaken --acknowledge-unadopted-model-turn-authority (which health-only refuses).
HEALTH_ONLY_EFFECTS = frozenset({'STAGE_A_STARTUP', 'HEALTH_TURN_START'})
HEALTH_TURN_EFFECT = 'HEALTH_TURN_START'
HEALTH_ONLY_COMPLETED = 'HEALTH_ONLY_COMPLETED'
HEALTH_ONLY_REFUSED_BEFORE_DISPATCH = 'HEALTH_ONLY_REFUSED_BEFORE_TURN_DISPATCH'
HEALTH_ONLY_WITNESS_FAILED = 'HEALTH_ONLY_TURN_WITNESS_FAILED_OR_UNKNOWN'
HEALTH_ONLY_OPERATION_KIND = 'HEALTH_ONLY_ONE_TOOL_FREE_TURN'
HEALTH_ONLY_ACKNOWLEDGEMENT_REFUSED = 'HEALTH_ONLY_SCOPE_REFUSES_FULL_ACKNOWLEDGEMENT'
HEALTH_TURN_DECISION_ABSENT = 'HEALTH_TURN_DECISION_ABSENT'
HEALTH_TURN_DECISION_OUTSIDE_SCOPE = 'HEALTH_TURN_DECISION_OUTSIDE_HEALTH_ONLY_SCOPE'
HEALTH_TURN_DECISION_SCHEMA = 'implementaudit.dg18-health-only-turn-decision.v1'
HEALTH_TURN_DECISION_FIELDS = frozenset({'schema', 'scope', 'attempts', 'tool_free', 'operation_id', 'authority',
                                         'authority_ceiling'})
HEALTH_TURN_AUTHORITY = 'OWNER_DIRECTIVE_20261209'
HEALTH_TURN_AUTHORITY_CEILING = 'ONE_TOOL_FREE_HEALTH_TURN'
MAX_HEALTH_TURN_DECISION_BYTES = 4096
# The one bounded input; fixed here, its digest is journaled. Never operator- or model-supplied.
HEALTH_TURN_INPUT = ({'type': 'text', 'text': 'Health check. Reply with the single word OK. Do not use any tool.'},)
# Upper bound of the turn wait, as the full route's turn (29 s; the stdio owner refuses any deadline > 30 s ahead,
# owned_stdio_loop._budget). It is only ever lowered (owner work deadline), never extended.
HEALTH_TURN_SECONDS = 29
HEALTH_TOOL_FREE_ITEMS = frozenset({'userMessage', 'agentMessage', 'reasoning'})
HEALTH_RAW_TOOL_ITEMS = frozenset({'function_call', 'function_call_output', 'custom_tool_call',
                                   'custom_tool_call_output'})
HEALTH_WITNESS_METHODS = frozenset({'turn/started', 'rawResponse/completed', 'thread/tokenUsage/updated',
                                    'turn/completed'})
MAX_HEALTH_WITNESS_FRAMES = 16
NOT_EXERCISED = 'NOT_EXERCISED'


class EntryStop(RuntimeError):
    """A refusal or uncertainty that ends the entry; never retried by this driver."""

    def __init__(self, code, *, unknown=False):
        super().__init__(code)
        self.code, self.unknown = code, unknown


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode('utf-8')


def journal_bytes_v1(record):
    """One journal line's bytes: ASCII JSON (a lone surrogate is escaped, never an encode error). canonical() keeps
    its UTF-8 form: the driver's decision/input/params digests are computed over it. A value that cannot be encoded
    is replaced by its guarded repr, so a journal record (FINAL included) is still written."""
    try:
        return json.dumps(record, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                          allow_nan=False).encode('ascii')
    except (TypeError, ValueError, RecursionError):
        pass
    out, replaced = {}, []
    for key, value in record.items():
        try:
            json.dumps(value, ensure_ascii=True, allow_nan=False)
            out[key] = value
        except (TypeError, ValueError, RecursionError) as failure:
            out[key] = {'unencodable_repr': safe_repr(value), 'error': type(failure).__name__}
            replaced.append(key)
    out['fields_unencodable'] = sorted(replaced)
    return json.dumps(out, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii')


def safe_repr(value, limit=2000):
    """repr(value) that cannot raise: a raising or non-str repr yields a marker naming the failure."""
    try:
        text = repr(value)
        if type(text) is not str:
            raise TypeError('repr did not return str')
    except Exception as failure:
        return '<repr() raised %s>' % type(failure).__name__
    return text[:limit]


def _defer_interrupt_v1(journal, exc):
    """D7 review 2 finding 6: hand an interrupt to the entry's ordered interrupt queue at its first catch site,
    BEFORE the handler's journal/settlement work, so a later EntryStop (e.g. admission closed by an earlier failed
    best-effort write) can never displace it. The journal's on_interrupt is the entry's _defer."""
    report = getattr(journal, 'on_interrupt', None)
    if callable(report) and not isinstance(exc, Exception):
        report(exc)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise EntryStop('DUPLICATE_JSON_FIELD')
        result[key] = value
    return result


def decode(raw):
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=_unique)
    except (UnicodeDecodeError, ValueError) as exc:
        raise EntryStop('OPERATOR_OBJECT_NOT_JSON') from exc


# --------------------------------------------------------------------- journal

class EffectJournalV1:
    """Append-only, fsynced JSONL. One attempt per effect; unsettled attempts are UNKNOWN.

    A failed write permanently closes new effect admission. Settlement and
    readback may still record existing effects, but failed outcome writes are
    UNKNOWN in FINAL. This journal grants no native execution authority.
    """

    def __init__(self, path, *, clock=time.time_ns, code=None):
        self.path, self._clock = Path(path), clock
        self._stream = self.path.open('xb')
        self.effects, self.events = {}, []
        self._admitted = None  # None: every effect name; a set only narrows (restrict()).
        self._admission_failed = False
        self.write_failures = 0  # m-I: best-effort writes that failed; FINAL reports and downgrades on them.
        # Round 7: an interrupt caught by a best-effort write is still counted as a failure AND handed, at the
        # catch site, to the owner's ordered interrupt sequence (set by the driver/main), never swallowed.
        self.on_interrupt = None
        opened = {'schema': JOURNAL_SCHEMA, 'pid': os.getpid()}
        if code is not None:
            opened['code'] = code  # m2: the bytes of the driver-side code actually in effect.
        self.event('JOURNAL_OPENED', **opened)

    def event_safely(self, kind, **fields):
        """A journal write that can never prevent the later retirement readback and FINAL."""
        failures = self.write_failures
        try:
            self.event(kind, **fields)
            return True
        except BaseException as exc:
            self._failed_write(failures)
            self._interrupted(exc)
            return False

    def _interrupted(self, exc):
        report = getattr(self, 'on_interrupt', None)
        if callable(report) and not isinstance(exc, Exception):
            report(exc)

    def attempted_safely(self, effect, **evidence):
        """m-I: an attempt record that cannot replace the exception being handled; FINAL still says UNKNOWN."""
        failures = self.write_failures
        try:
            self.attempted(effect, **evidence)
            return True
        except BaseException as exc:
            self._failed_write(failures)
            self._interrupted(exc)
            row = self.effects.get(effect)
            if row is not None and row['state'] == 'INTENDED':
                row['state'] = 'ATTEMPTED'  # Never presumed absent: the attempt may have happened.
            return False

    def settle_safely(self, effect, disposition, **evidence):
        """m-I: a settlement that cannot replace the exception being handled.

        If the settlement is not durably written, the effect is downgraded to UNKNOWN in memory, so
        FINAL never reports a disposition the journal does not hold.
        """
        previous = (self.effects.get(effect) or {}).get('state')
        failures = self.write_failures
        try:
            self.settle(effect, disposition, **evidence)
            return True
        except BaseException as exc:
            self._failed_write(failures)
            self._interrupted(exc)
            row = self.effects.get(effect)
            if row is not None and previous not in DISPOSITIONS:
                row['state'] = 'UNKNOWN'
                row['evidence'] = {'settlement_not_written': disposition, 'error': repr(exc)[:200]}
            return False

    def restrict(self, effects):
        """Narrow the effects this journal will ever admit; a restriction can never widen."""
        effects = frozenset(effects)
        self._admitted = effects if self._admitted is None else self._admitted & effects
        self.event('EFFECTS_RESTRICTED', admitted=sorted(self._admitted))

    def _write(self, record):
        record = dict(record, wall_ns=self._clock())
        remaining = memoryview(journal_bytes_v1(record) + b'\n')
        while remaining:
            written = self._stream.write(remaining)
            if type(written) is not int or not 0 < written <= len(remaining):
                raise OSError('journal write made no valid progress')
            remaining = remaining[written:]
        self._stream.flush()
        os.fsync(self._stream.fileno())
        return record

    def _failed_write(self, failures):
        self._admission_failed = True
        if self.write_failures == failures:
            self.write_failures += 1

    def _write_checked(self, record):
        failures = self.write_failures
        try:
            return self._write(record)
        except BaseException:
            self._failed_write(failures)
            raise

    def _require_admission(self):
        if self._admission_failed:
            raise EntryStop('JOURNAL_WRITE_FAILED_EFFECT_ADMISSION_CLOSED')

    def event(self, kind, **fields):
        self.events.append(self._write_checked(dict(fields, kind=kind)))

    def emit(self, value):  # Existing owners emit loop/transfer events through this.
        self.event('OWNER_EVENT', value=value if isinstance(value, dict) else repr(value))

    def intend(self, effect, operation, **binding):
        self._require_admission()
        if self._admitted is not None and effect not in self._admitted:
            raise EntryStop('EFFECT_OUTSIDE_SELECTED_SCOPE:' + effect)
        if effect in self.effects:
            raise EntryStop('EFFECT_ALREADY_RECORDED:' + effect)
        self.effects[effect] = {'operation': operation, 'state': 'INTENDED', 'binding': binding}
        self._write_checked({'kind': 'EFFECT', 'effect': effect, 'state': 'INTENDED', 'operation': operation,
                             'binding': binding})

    def attempted(self, effect, **evidence):
        self._require_admission()
        row = self.effects.get(effect)
        if row is None or row['state'] != 'INTENDED':
            raise EntryStop('EFFECT_REPLAY_REFUSED:' + effect)
        row['state'] = 'ATTEMPTED'
        self._write_checked({'kind': 'EFFECT', 'effect': effect, 'state': 'ATTEMPTED', 'evidence': evidence})

    def settle(self, effect, disposition, **evidence):
        row = self.effects.get(effect)
        if row is None or disposition not in DISPOSITIONS or row['state'] in DISPOSITIONS:
            raise EntryStop('EFFECT_SETTLEMENT_INVALID:' + effect)
        if (disposition == 'REFUSED_BEFORE_EFFECT' and row['state'] == 'ATTEMPTED'
                and evidence.get('never_reached_effect') is not True):
            raise EntryStop('ATTEMPTED_EFFECT_CANNOT_BE_REFUSED_BEFORE_EFFECT:' + effect)
        try:
            self._write_checked({'kind': 'EFFECT', 'effect': effect, 'state': disposition, 'evidence': evidence})
        except BaseException as exc:
            # The native effect may have happened; neither a successful result
            # nor a retry capability can be inferred from an uncertain write.
            row['state'] = 'UNKNOWN'
            row['evidence'] = {'settlement_not_written': disposition, 'error': repr(exc)[:200]}
            raise
        row['state'], row['evidence'] = disposition, evidence

    def reconcile(self, effect, disposition, **evidence):
        """End state of an already-settled effect, read back from its existing owner.

        Settlement records what the attempt did; reconciliation records what
        remains after this entry stops (RETAINED/REVOKED_BY_EXISTING_OWNER/UNKNOWN).
        It never rewrites the settlement and is recorded at most once per effect.
        """
        row = self.effects.get(effect)
        if row is None or disposition not in DISPOSITIONS or 'reconciled' in row:
            raise EntryStop('EFFECT_RECONCILIATION_INVALID:' + effect)
        try:
            self._write_checked({'kind': 'RECONCILIATION', 'effect': effect, 'state': disposition, 'evidence': evidence})
        except BaseException:
            row['reconciled'] = 'UNKNOWN'  # Consume this reconciliation even when its record is uncertain.
            raise
        row['reconciled'] = disposition

    def close(self, status, **fields):
        if self._stream.closed:
            raise EntryStop('JOURNAL_ALREADY_CLOSED')
        dispositions, reconciled = {}, {}
        for effect, row in self.effects.items():
            state = row['state']
            # An unsettled INTENDED or ATTEMPTED effect is never presumed absent.
            dispositions[effect] = state if state in DISPOSITIONS else 'UNKNOWN'
            if 'reconciled' in row:
                reconciled[effect] = row['reconciled']
        unknown = {k for k, v in dispositions.items() if v == 'UNKNOWN'}
        unknown |= {k for k, v in reconciled.items() if v == 'UNKNOWN'}
        summary = dict(fields, kind='FINAL', status=status, effects=dispositions, reconciled=reconciled,
                       unknown=sorted(unknown), journal_write_failures=self.write_failures)
        self._write_checked(summary)
        self._stream.close()
        return summary


# ------------------------------------------------- code identity and owner admission

_DRIVER_LOADED = {'path': str(Path(__file__).resolve())}
try:  # Read at import: the bytes this interpreter compiled for the running driver.
    _raw = Path(__file__).read_bytes()
    _DRIVER_LOADED.update(bytes=len(_raw), sha256=hashlib.sha256(_raw).hexdigest())
except OSError as _exc:
    _DRIVER_LOADED['error'] = repr(_exc)
_BINDING_LOADED, _BINDING_MODULE = {}, []

DRIVER_OBSERVED = 'DRIVER_OBSERVED'
# D7 item 3: reserves below the owner's deadline (deadline_monotonic_ns, time.monotonic clock). Work and waits end
# at the owner deadline less CLEANUP_RESERVE_SECONDS; no stdio finalization or rejoin starts at or after the owner
# deadline less FINAL_RESERVE_SECONDS, and FINAL follows. A deadline is only ever lowered, never extended.
FINAL_RESERVE_SECONDS = 2.0
CLEANUP_RESERVE_SECONDS = 10.0


def _file_identity(path):
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        return {'path': str(path), 'error': repr(exc)}
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}


def code_identity_v1():
    """m2: the driver, the owner-binding module it executed, and the provisioning tool beside it."""
    here = Path(__file__).resolve().parent
    binding = (dict(_BINDING_LOADED, executed=True) if _BINDING_LOADED
               else dict(_file_identity(here / 'native-owner-binding.py'), executed=False))
    return {'driver': dict(_DRIVER_LOADED),
            'owner_binding_module': binding,
            'provisioning_tool': _file_identity(here / 'native-entry-provision.py')}


def owner_binding_module_v1():
    """scripts/native-owner-binding.py, executed once from exactly the bytes whose digest is journaled."""
    if not _BINDING_MODULE:
        path = Path(__file__).resolve().parent / 'native-owner-binding.py'
        raw = path.read_bytes()
        module = types.ModuleType('_native_entry_owner_binding')
        module.__file__ = str(path)
        exec(compile(raw, str(path), 'exec', dont_inherit=True), module.__dict__)
        _BINDING_LOADED.update(path=str(path), bytes=len(raw), sha256=sha(raw))
        _BINDING_MODULE.append(module)
    return _BINDING_MODULE[0]


def final_identity_v1(binding):
    """FINAL's binding to the owner INSTANCE: run/operation ids, the full admitted binding object, and the sha256 of
    its canonical bytes (native-owner-binding.canonical_v1). The join requires both to equal the owner record's
    "operation". No binding (refused before admission, library use) gives nulls, which the join rejects. Never
    raises: a binding that cannot be serialised gives a null digest (the join then rejects the FINAL)."""
    if binding is None:
        return {'run_id': None, 'operation_id': None, 'operation': None, 'operation_sha256': None}
    try:
        digest = sha(owner_binding_module_v1().canonical_v1(binding).encode('ascii'))
    except Exception:
        digest = None
    return {'run_id': binding.get('run_id'), 'operation_id': binding.get('operation_id'),
            'operation': binding, 'operation_sha256': digest}


def owner_deadlines_v1(binding):
    """(final, work) deadlines on time.monotonic(): the admitted owner deadline less FINAL_RESERVE_SECONDS and less
    CLEANUP_RESERVE_SECONDS. Infinite only without a binding (library and unit use)."""
    if binding is None:
        return float('inf'), float('inf')
    owner_deadline = binding['deadline_monotonic_ns'] / 1e9
    return owner_deadline - FINAL_RESERVE_SECONDS, owner_deadline - CLEANUP_RESERVE_SECONDS


# ------------------------------------------------------------ operator objects

class OperatorObjectsV1:
    """Read operator-authored objects from one directory; never create or fill them."""

    def __init__(self, directory, *, wait_seconds, poll=0.1):
        self.directory = Path(directory)
        if (not self.directory.is_absolute() or not self.directory.is_dir()
                or self.directory.resolve(strict=True) != self.directory):
            raise EntryStop('OPERATOR_DIRECTORY_ABSENT_OR_ALIASED')
        if not 0 < wait_seconds <= 600:
            raise EntryStop('OPERATOR_WAIT_OUTSIDE_STAGE_A_BOUND')
        self.wait_seconds, self.poll = wait_seconds, poll
        self.deadline = float('inf')  # D7: an owner-derived deadline (bound_v1) that only ever lowers the wait.

    def bound_v1(self, deadline):
        self.deadline = min(self.deadline, deadline)
        return self

    def path(self, name):
        if not re.fullmatch(r'[a-z0-9][a-z0-9.-]{0,80}', name):
            raise EntryStop('OPERATOR_OBJECT_NAME')
        return self.directory / name

    def publish_fact(self, name, value):
        """Driver-observed facts for the operator; never an authority input."""
        with self.path(name).open('xb') as stream:
            stream.write(canonical(value) + b'\n')
            stream.flush()
            os.fsync(stream.fileno())
        return self.path(name)

    def await_bytes(self, name, *, maximum=256 * 1024):
        path, end = self.path(name), min(time.monotonic() + self.wait_seconds, self.deadline)
        while not path.exists():
            if time.monotonic() >= end:
                raise EntryStop('OPERATOR_OBJECT_ABSENT:' + name)
            time.sleep(max(0.0, min(self.poll, end - time.monotonic())))
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400
                or Path(os.path.realpath(path)) != path):
            raise EntryStop('OPERATOR_OBJECT_ALIASED_OR_NOT_REGULAR:' + name)
        raw = path.read_bytes()
        if not 0 < len(raw) <= maximum or len(raw) != info.st_size or path.read_bytes() != raw:
            raise EntryStop('OPERATOR_OBJECT_UNSTABLE_OR_BOUND:' + name)
        return raw


# -------------------------------------------------------- model-turn authority

def model_turn_decision_expected_v1(authority, *, issuer):
    """Exact decision bytes the authority's owner_decision_locator must resolve to.

    NEW, unadopted schema (no product owner verifies it). Mirrors the existing
    claim-side `sha256:` decision pattern (_window_entitlement_v2, claim:2409):
    the locator selects exact bytes, and those bytes must equal the canonical
    expected decision for this held scope. The decision binds the authority body
    (all fields except the locator, to avoid a digest cycle), the selected
    rotation issuer, and the thread/model/operation/grant/selection digests.
    """
    body = {k: v for k, v in authority.items() if k != 'owner_decision_locator'}
    return canonical(dict(schema=DECISION_SCHEMA, effect=DECISION_EFFECT, issuer=issuer,
                          authority_body_sha256=sha(canonical(body)),
                          **{k: authority[k] for k in ('operation', 'thread_id', 'model', 'input_sha256',
                                                       'stage_a_grant_sha256', 'provider_selection_sha256')}))


def verify_model_turn_authority_v1(raw, *, operation, thread_id, model, provider_selection_sha256,
                                   stage_a_grant_sha256, now_ms, decision_raw, issuer):
    """Separate operator authority for exactly one tool-free turn/start; verified, never synthesized.

    The authority is accepted only when its owner_decision_locator resolves
    (`sha256:<hex>`) to decision bytes that hash to it and equal the expected
    decision for this exact authority and held scope.
    """
    if raw is None:
        raise EntryStop('MODEL_TURN_AUTHORITY_ABSENT')
    value = decode(raw)
    fields = {'schema', 'effect', 'operation', 'operator', 'owner_decision_locator', 'stage_a_grant_sha256',
              'provider_selection_sha256', 'thread_id', 'model', 'input', 'input_sha256', 'maximum_turns',
              'not_before_ms', 'expires_at_ms'}
    if type(value) is not dict or set(value) != fields:
        raise EntryStop('MODEL_TURN_AUTHORITY_SHAPE')
    digest = sha(raw)
    if (value['schema'] != AUTHORITY_SCHEMA or value['effect'] != AUTHORITY_EFFECT
            or value['maximum_turns'] != 1 or type(value['maximum_turns']) is not int
            or not all(type(value[k]) is str and value[k] for k in ('operator', 'owner_decision_locator'))):
        raise EntryStop('MODEL_TURN_AUTHORITY_SCOPE')
    if digest == stage_a_grant_sha256 or value['stage_a_grant_sha256'] != stage_a_grant_sha256:
        raise EntryStop('MODEL_TURN_AUTHORITY_NOT_DISTINCT_FROM_OR_UNBOUND_TO_STARTUP_GRANT')
    if (value['operation'] != operation or value['thread_id'] != thread_id or value['model'] != model
            or value['provider_selection_sha256'] != provider_selection_sha256):
        raise EntryStop('MODEL_TURN_AUTHORITY_MISMATCH')
    items = value['input']
    if (type(items) is not list or len(items) != 1 or type(items[0]) is not dict
            or set(items[0]) != {'type', 'text'} or items[0]['type'] != 'text'
            or type(items[0]['text']) is not str or not items[0]['text']
            or len(items[0]['text'].encode('utf-8')) > MAX_INPUT_TEXT_BYTES
            or sha(canonical(items)) != value['input_sha256']):
        raise EntryStop('MODEL_TURN_INPUT_NOT_ONE_BOUNDED_TEXT_ITEM')
    if (type(value['not_before_ms']) is not int or type(value['expires_at_ms']) is not int
            or not value['not_before_ms'] <= now_ms < value['expires_at_ms']):
        raise EntryStop('MODEL_TURN_AUTHORITY_OUTSIDE_INTERVAL')
    locator = value['owner_decision_locator']
    if not re.fullmatch('sha256:[0-9a-f]{64}', locator):
        raise EntryStop('MODEL_TURN_DECISION_LOCATOR_UNRESOLVABLE')
    if type(issuer) is not str or not issuer:
        raise EntryStop('MODEL_TURN_DECISION_ISSUER_UNSELECTED')
    if decision_raw is None:
        raise EntryStop('MODEL_TURN_DECISION_ABSENT')
    if 'sha256:' + sha(decision_raw) != locator:
        raise EntryStop('MODEL_TURN_DECISION_NOT_SELECTED_BY_LOCATOR')
    if decision_raw != model_turn_decision_expected_v1(value, issuer=issuer):
        raise EntryStop('MODEL_TURN_DECISION_DIFFERS_FROM_HELD_SCOPE')
    return value, digest


def turn_params_v1(authority):
    # Exactly the key set verify_selected_window_v2 admits (loop:309).
    return {'model': authority['model'], 'threadId': authority['thread_id'], 'input': authority['input']}


# ------------------------------------------------------ health-only turn decision

def read_health_turn_decision_v1(path):
    """The operator's decision file: an absolute, regular, non-aliased, bounded and stable file; never created."""
    if path is None:
        raise EntryStop(HEALTH_TURN_DECISION_ABSENT)
    path = Path(path)
    try:
        info = path.lstat()
        if (not path.is_absolute() or not stat.S_ISREG(info.st_mode)
                or getattr(info, 'st_file_attributes', 0) & 0x400 or Path(os.path.realpath(path)) != path):
            raise EntryStop('HEALTH_TURN_DECISION_ALIASED_OR_NOT_REGULAR')
        raw = path.read_bytes()
        if not 0 < len(raw) <= MAX_HEALTH_TURN_DECISION_BYTES or len(raw) != info.st_size or path.read_bytes() != raw:
            raise EntryStop('HEALTH_TURN_DECISION_UNSTABLE_OR_BOUND')
    except OSError as exc:
        raise EntryStop('HEALTH_TURN_DECISION_UNREADABLE:' + type(exc).__name__) from exc
    return raw


def verify_health_turn_decision_v1(raw, *, operation):
    """Exact field set, exact values, this run's operation id; returns (value, sha256 of the raw bytes).

    Authority ceiling ONE_TOOL_FREE_HEALTH_TURN: one attempt, tool-free, on this run's own startup thread. It is not
    the full scope's model-turn authority and admits nothing of the full route."""
    if raw is None:
        raise EntryStop(HEALTH_TURN_DECISION_ABSENT)
    if type(raw) is not bytes:
        raise EntryStop('HEALTH_TURN_DECISION_SHAPE')
    try:
        value = decode(raw)
    except EntryStop as exc:
        raise EntryStop('HEALTH_TURN_DECISION_NOT_JSON:' + exc.code) from exc
    if type(value) is not dict or set(value) != HEALTH_TURN_DECISION_FIELDS:
        raise EntryStop('HEALTH_TURN_DECISION_SHAPE')
    if (value['schema'] != HEALTH_TURN_DECISION_SCHEMA or value['scope'] != SCOPE_HEALTH_ONLY
            or type(value['attempts']) is not int or value['attempts'] != 1 or value['tool_free'] is not True
            or value['authority'] != HEALTH_TURN_AUTHORITY
            or value['authority_ceiling'] != HEALTH_TURN_AUTHORITY_CEILING):
        raise EntryStop('HEALTH_TURN_DECISION_SCOPE')
    if (type(value['operation_id']) is not str or type(operation) is not str or not operation
            or value['operation_id'] != operation):
        raise EntryStop('HEALTH_TURN_DECISION_OPERATION_MISMATCH')
    return value, sha(raw)


def health_turn_params_v1(facts):
    """The one health turn/start, from the launcher's ACTUAL startup facts; refuses before dispatch when exact usage
    cannot be observed (raw events not enabled at thread/start) or the started model is unknown."""
    start, config = facts.get('thread_start'), facts.get('effective_config')
    if type(start) is not dict or start.get('experimentalRawEvents') is not True:
        raise EntryStop('HEALTH_TURN_EXACT_USAGE_UNAVAILABLE:RAW_EVENTS_NOT_ENABLED')
    model = config.get('model') if type(config) is dict else None
    if type(model) is not str or not model:
        raise EntryStop('HEALTH_TURN_MODEL_UNOBSERVED')
    thread = facts.get('thread_id')
    if type(thread) is not str or not thread:
        raise EntryStop('HEALTH_TURN_THREAD_UNOBSERVED')
    return {'model': model, 'threadId': thread, 'input': [dict(item) for item in HEALTH_TURN_INPUT]}


# ------------------------------------------------------------ turn and observe

def classify_send_failure_v1(loop, method):
    """Post-failure facts retained by the sole sender; no resend is ever derived."""
    request = getattr(loop, '_request', None)
    if type(request) is not dict or request.get('method') != method:
        return 'REFUSED_BEFORE_EFFECT', {'reason': 'REQUEST_NEVER_ENTERED_OWNED_SENDER',
                                         'never_reached_effect': True}
    if getattr(loop, '_written', False):
        return 'UNKNOWN', {'reason': 'DELIVERED_REPLY_UNKNOWN', 'request_id': request.get('id')}
    return 'UNKNOWN', {'reason': 'DELIVERY_UNKNOWN_WRITE_MAY_BE_PARTIAL', 'request_id': request.get('id')}


def send_turn_once_v1(loop, params, deadline, journal, *, scope, effect='TURN_START'):
    # The caller must name its scope (no default). Outside FULL nothing is journaled or sent.
    if scope != SCOPE_FULL:
        raise EntryStop('TURN_START_REFUSED_OUTSIDE_FULL_SCOPE:' + str(scope))
    return _send_one_turn_v1(loop, params, deadline, journal, effect)


def send_health_turn_once_v1(loop, params, deadline, journal, *, scope):
    """HEALTH_ONLY's own send site (effect HEALTH_TURN_START); the full send site refuses health-only and this one
    refuses every other scope. One attempt; an uncertain outcome is UNKNOWN and never resent."""
    if scope != SCOPE_HEALTH_ONLY:
        raise EntryStop('HEALTH_TURN_START_REFUSED_OUTSIDE_HEALTH_ONLY_SCOPE:' + str(scope))
    return _send_one_turn_v1(loop, params, deadline, journal, HEALTH_TURN_EFFECT)


def _send_one_turn_v1(loop, params, deadline, journal, effect):
    journal.attempted(effect, params_sha256=sha(canonical(params)))
    try:
        result = loop.call('turn/start', params, deadline)
    except BaseException as exc:
        _defer_interrupt_v1(journal, exc)
        disposition, evidence = classify_send_failure_v1(loop, 'turn/start')
        journal.settle(effect, disposition, error=repr(exc), **evidence)
        if not isinstance(exc, Exception):
            raise
        raise EntryStop('TURN_START_' + evidence['reason'], unknown=disposition == 'UNKNOWN') from exc
    turn = result.get('turn', {}).get('id') if type(result) is dict else None
    if type(turn) is not str or not turn:
        journal.settle(effect, 'UNKNOWN', reason='REPLY_WITHOUT_TURN_ID')
        raise EntryStop('TURN_START_REPLY_UNKNOWN', unknown=True)
    journal.settle(effect, 'CONFIRMED', turn_id=turn)
    return turn


def await_terminal_v1(loop, thread_id, turn_id, deadline, journal):
    """Terminal plus closing read; any strict-ledger refusal fails closed and is retained."""
    try:
        loop.wait_terminal(turn_id, deadline)
        loop.call('thread/read', {'threadId': thread_id, 'includeTurns': False}, deadline)
    except BaseException as exc:
        _defer_interrupt_v1(journal, exc)
        # The loop retains the FIRST failure; the ledger's own field is later
        # overwritten by disconnect() (NATIVE_INGRESS_CLOSED_OR_UNKNOWN).
        failure = getattr(loop, '_failure', None)
        journal.event('STRICT_LEDGER_FAILED_CLOSED', error=repr(exc), loop_failure=repr(failure),
                      ledger_failure=getattr(getattr(loop, 'ledger', None), '_failure', None))
        if not isinstance(exc, Exception):
            raise
        raise EntryStop('STRICT_LEDGER_FAILED_CLOSED:' + str(failure if failure is not None else exc),
                        unknown=True) from exc


def check_observation_fresh_v1(state, *, now_wall_ms, now_mono_ns, maximum_age_ms=OBSERVATION_MAX_AGE_MS):
    if maximum_age_ms > OBSERVATION_MAX_AGE_MS:
        raise EntryStop('OBSERVATION_WINDOW_MAY_NOT_BE_ENLARGED')
    exact, window = getattr(state, '_snapshot', None), getattr(state, '_reported_window', None)
    if type(exact) is not dict or type(window) is not dict:
        raise EntryStop('OBSERVATION_INCOMPLETE')
    ages = {'exact_wall_ms': now_wall_ms - exact['received_at_unix_ms'],
            'window_wall_ms': now_wall_ms - window['received_at_unix_ms'],
            'exact_mono_ms': (now_mono_ns - state._received_monotonic_ns) // 1_000_000,
            'window_mono_ms': (now_mono_ns - window['received_monotonic_ns']) // 1_000_000}
    if any(age < 0 or age > maximum_age_ms for age in ages.values()):
        raise EntryStop('OBSERVATION_STALE_OR_FUTURE')
    return ages


def _frame_subject_v1(message):
    params = message.get('params') if type(message) is dict else None
    if type(params) is not dict:
        return None, None
    turn = params.get('turnId')
    if turn is None and type(params.get('turn')) is dict:
        turn = params['turn'].get('id')
    return params.get('threadId'), turn


def health_turn_witness_v1(native, observer, loop, *, thread_id, turn_id, source_path):
    """HEALTH_ONLY: strict witness of the one turn after its terminal and closing thread/read.

    Uses only actual observations and pure existing owners with their declared inputs: the strict ledger's own
    quiescence receipt (acquire() with no reservation), the closing-read source check the stdio owner applies
    (live_acquisition_facts_v1), and canonical_rotation_inputs.parse_exact_usage_v1 / codex_window_v2 (no issuer
    authority), and the strict ledger's existing terminal-health handoff guard native_observation_record_v1 (the
    nominated-health compaction veto) on the actual raw/window/terminal frames. Any gap, tool/approval frame,
    foreign or duplicate frame, or handoff refusal is a failed witness (unknown=True)."""
    def fail(reason):
        raise EntryStop('HEALTH_TURN_WITNESS_FAILED:' + reason, unknown=True)
    if observer.tool_calls_observed or observer.server_requests_observed:
        fail('TOOL_OR_APPROVAL_FRAME_OBSERVED')
    if observer.requests_by_method().get('turn/start', 0) != 1 or observer.requests_refused:
        fail('NOT_EXACTLY_ONE_TURN_REQUEST')
    if observer.errors or observer.frames_truncated or observer.witness_frames_truncated:
        fail('OBSERVATION_INCOMPLETE')
    try:
        receipt = loop.ledger.acquire()  # No reservation: a read of the ledger's current quiescence fence only.
    except Exception as exc:
        fail('NOT_QUIESCENT:' + str(exc)[:120])
    if (receipt.thread_id, receipt.turn_id) != (thread_id, turn_id):
        fail('QUIESCENCE_SUBJECT_DIFFERS')
    with loop._state_lock:
        read, epoch = loop._actual_read, loop._raw_epoch
    thread = read[0].get('thread') if type(read) is tuple and type(read[0]) is dict else None
    if (type(thread) is not dict or read[3] != epoch or thread.get('id') != thread_id
            or thread.get('path') != source_path):
        fail('CLOSING_READ_SOURCE_DIFFERS')
    rows = [row for row in observer.witness_frames if _frame_subject_v1(row['message']) == (thread_id, turn_id)]
    if len(rows) != len(observer.witness_frames):
        fail('FOREIGN_TURN_FRAME')
    by_method = {}
    for row in rows:
        by_method.setdefault(row['message']['method'], []).append(row)
    for method in ('rawResponse/completed', 'thread/tokenUsage/updated', 'turn/completed'):
        if len(by_method.get(method, ())) != 1:
            fail('EXACT_USAGE_OR_WINDOW_UNAVAILABLE:' + method + ':' + str(len(by_method.get(method, ()))))
    if len(by_method.get('turn/started', ())) > 1:
        fail('DUPLICATE_TURN_STARTED')
    handoff = ('rawResponse/completed', 'thread/tokenUsage/updated', 'turn/completed')
    raw, window, done = (by_method[m][0] for m in handoff)
    # Identity of the actual raw/window/terminal frames, kept on success and on every refusal below.
    digests = {m: sha(canonical(by_method[m][0]['message'])) for m in handoff}
    # The existing nominated-health guard: the strict ledger's own terminal-health handoff
    # (native_observation_record_v1), fed exactly the three actual frames the loop hands to a health state
    # (owned_stdio_loop._admit_record), in wire order. Under the 0.174 grammar it refuses a turn on which the ledger
    # recorded compaction (live item, raw payload or terminal summary) with OBSERVATION_0174_COMPACTION_DURING_HEALTH
    # and revalidates the terminal; under the legacy grammar it returns the record unchanged.
    ledger = loop.ledger
    try:
        with ledger._lock:
            projected = [ledger.native_observation_record_v1(row['message']) for row in (raw, window, done)]
    except Exception as exc:
        stop = EntryStop('HEALTH_TURN_WITNESS_FAILED:LEDGER_HEALTH_HANDOFF_REFUSED:' + str(exc)[:120], unknown=True)
        stop.evidence = {'observation_digests': digests, 'witness_refusal_code': str(exc)[:120]}
        raise stop from exc
    guard = {'method': 'native_observation_record_v1', 'grammar': getattr(ledger, '_observation_grammar', None),
             'records': list(handoff), 'terminal_record_sha256': sha(canonical(projected[2]))}
    revisions = [row['stream_revision'] for row in (raw, window, done)]
    if not all(type(r) is int for r in revisions) or not revisions[0] < revisions[1] < revisions[2]:
        fail('WIRE_ORDER_CHANGED')
    try:
        exact = native.parse_exact_usage_v1(raw['message'], thread_id, turn_id, raw['received_at_unix_ms'],
                                            raw['stream_revision'])
        reported, used, headroom = native.codex_window_v2(exact['usage'],
                                                          window['message']['params']['tokenUsage'])
    except (ValueError, KeyError, TypeError) as exc:
        fail('EXACT_USAGE_OR_WINDOW_INVALID:' + str(exc)[:120])
    return {'thread_id': thread_id, 'turn_id': turn_id, 'response_id': exact['response_id'],
            'usage': exact['usage'], 'model_context_window': reported, 'used_tokens': used,
            'reported_headroom_bp': headroom,
            'stream_revisions': {row['message']['method']: row['stream_revision'] for row in rows},
            'received_at_unix_ms': {row['message']['method']: row['received_at_unix_ms'] for row in rows},
            'quiescence': {'thread_id': receipt.thread_id, 'turn_id': receipt.turn_id},
            'ledger_health_handoff': guard, 'observation_digests': digests,
            'closing_read_sha256': read[1], 'source_path': source_path,
            'tool_calls_observed': observer.tool_calls_observed,
            'server_requests_observed': observer.server_requests_observed,
            'native_inputs_module': getattr(native, '__file__', None)}


EXECUTOR_KEYS = {'pid', 'creation_filetime', 'image'}


def executor_liveness_v1(claim, executor, *, kernel=None):
    """ALIVE, EXITED or UNKNOWN for an exact executor identity; never inferred from an error alone.

    EXITED only on a definite kernel fact: the PID does not exist
    (OpenProcess -> ERROR_INVALID_PARAMETER), or the PID now names a process
    with a different creation time, or the same process has an exit code.
    Access denied, any other error, or a malformed identity is UNKNOWN.
    """
    if (type(executor) is not dict or set(executor) != EXECUTOR_KEYS
            or type(executor['pid']) is not int or executor['pid'] <= 0
            or type(executor['creation_filetime']) is not int or type(executor['image']) is not str):
        return 'UNKNOWN', 'EXECUTOR_IDENTITY_SHAPE'
    try:
        if claim.native_process_identity_v1(executor['pid']) == executor:
            return 'ALIVE', 'EXACT_IDENTITY_LIVE'
    except Exception:
        pass  # The existing owner reports absence and access failure identically (claim:1784-1795).
    if os.name != 'nt':
        return 'UNKNOWN', 'NO_QUALIFIED_PROCESS_OBSERVER'
    import ctypes
    from ctypes import wintypes
    k32 = kernel or ctypes.WinDLL('kernel32', use_last_error=True)
    k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    k32.GetProcessTimes.argtypes = (wintypes.HANDLE, *([ctypes.POINTER(wintypes.FILETIME)] * 4))
    k32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    handle = k32.OpenProcess(0x1000, False, executor['pid'])
    if not handle:
        error = ctypes.get_last_error()
        return ('EXITED', 'PID_ABSENT') if error == 87 else ('UNKNOWN', 'OPEN_PROCESS_ERROR_%d' % error)
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        code = wintypes.DWORD()
        if (not k32.GetProcessTimes(handle, *[ctypes.byref(t) for t in times])
                or not k32.GetExitCodeProcess(handle, ctypes.byref(code))):
            return 'UNKNOWN', 'PROCESS_QUERY_FAILED'
        created = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        if created != executor['creation_filetime']:
            return 'EXITED', 'PID_REUSED_BY_DIFFERENT_PROCESS'
        if code.value != 259:
            return 'EXITED', 'SAME_PROCESS_HAS_EXIT_CODE'
        return 'UNKNOWN', 'SAME_PROCESS_LIVE_BUT_IDENTITY_DIFFERS'
    finally:
        k32.CloseHandle(handle)


def read_source_record_v1(claim, context):
    """Read-only readback of the existing native input source ref."""
    refs = claim.native_input_revision_refs_v1(context)
    oid = claim.read_refs(context['repo'], [refs['source']])[refs['source']]
    return oid, (claim.decode_json(claim.read_blob(context['repo'], oid)) if oid else None)


def managed_snapshot_v1(claim, context):
    """Read-only snapshot of the managed generation refs (claim.managed reads refs only)."""
    try:
        return {'refs': claim.managed(context)}
    except Exception as exc:
        return {'error': repr(exc)}


def consumer_outcome_v1(claim, context, *, source, before):
    """Classify the consumer's terminal outcome from existing durable owner records only.

    PUBLISHED_EXACT_JOIN: managed refs moved and the current join's native_input
    observation equals this source's binding/usage/window/cutoff (the predicate
    reconcile_native_publication_v1, claim:2728, would close). Anything else is
    UNKNOWN: NOT_TRIGGERED returns before any durable write (claim:4300-4311), so an
    unchanged generation cannot distinguish NOT_TRIGGERED from a consumer failure.
    """
    after = managed_snapshot_v1(claim, context)
    if 'error' in before or 'error' in after:
        return 'UNKNOWN', {'reason': 'MANAGED_REFS_UNREADABLE', 'before': before, 'after': after}
    if after['refs'] == before['refs']:
        return 'UNKNOWN', {'reason': 'NO_DURABLE_CONSUMER_OUTCOME_GENERATION_UNCHANGED',
                           'note': 'consistent with NOT_TRIGGERED or a consumer failure; owner records cannot tell'}
    try:
        joined = claim.require_current_generation_join_v1(context)
    except Exception as exc:
        return 'UNKNOWN', {'reason': 'GENERATION_MOVED_JOIN_UNREADABLE', 'error': repr(exc)}
    observation = joined.get('archive_manifest', {}).get('native_input', {}).get('observation')
    binding = source.get('binding') if type(source) is dict else None
    if (type(observation) is dict and type(binding) is dict
            and all(observation.get(k) == v for k, v in binding.items())
            and observation.get('exact_usage') == source.get('exact_usage')
            and observation.get('reported_window') == source.get('reported_window')
            and observation.get('cutoff_revision') == source.get('cutoff_revision')):
        return 'PUBLISHED_EXACT_JOIN', {'pointer_oid': joined.get('pointer_oid'),
                                        'receipt_token': joined.get('receipt_token')}
    return 'UNKNOWN', {'reason': 'GENERATION_MOVED_WITHOUT_THIS_EXACT_OBSERVATION'}


def await_consumer_v1(claim, context, *, reservation_id, deadline, poll=0.05, liveness=executor_liveness_v1):
    """Observe the separate claim CLI: READY -> CLAIMED by an exact executor -> definite executor exit."""
    executor, phase, last = None, None, None
    while time.monotonic() < deadline:
        _oid, record = read_source_record_v1(claim, context)
        record = record or {}
        if record.get('reservation_id') != reservation_id:
            raise EntryStop('NATIVE_SOURCE_REPLACED_BY_FOREIGN_RESERVATION', unknown=True)
        phase = record.get('phase')
        if phase == 'CLAIMED':
            executor = record.get('executor')
            state, reason = liveness(claim, executor)
            last = reason
            if state == 'EXITED':
                return {'phase': phase, 'executor': executor, 'executor_exited': True, 'liveness': reason,
                        'transaction_id': record.get('transaction_id'), 'source': record}
            if state == 'UNKNOWN' and reason == 'EXECUTOR_IDENTITY_SHAPE':
                return {'phase': phase, 'executor': executor, 'executor_exited': None, 'liveness': reason}
        elif phase != 'READY':
            return {'phase': phase, 'executor': executor, 'executor_exited': None, 'liveness': last}
        time.sleep(poll)
    return {'phase': phase, 'executor': executor, 'executor_exited': None, 'liveness': last, 'timeout': True}


# ------------------------------------------------------- stage-a-only observation

_CREDENTIAL = re.compile(
    r'eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}'            # JWT-like
    r'|(?i:bearer)\s+\S'                                  # authorization header value
    r'|\bsk-[A-Za-z0-9_-]{8,}'                            # API-key-like
    r'|(?i:api[_-]?key|access[_-]?token|refresh[_-]?token|id[_-]?token|secret|password|authorization|cookie)\s*[=:]')
_OPAQUE = re.compile(r'(?=[^0-9]*[0-9])(?=[^A-Za-z]*[A-Za-z])[A-Za-z0-9_+/=-]{32,}')  # token-like: mixed, undotted
_UUID = re.compile(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')
_HEX64 = re.compile(r'[0-9a-f]{64}')
# m-G/m-H: a frame-derived name is journaled in clear ONLY if it is a protocol name the existing owners
# reference (strict ledger, prospective owner:1186-1470; loop effective-config keys, owned_stdio_loop.py:294-296;
# launcher, owned_stdio_or_start.py:270-290; c02-retained initialize shapes). Every other name, however
# identifier-shaped (`acct_9f8e7d`, `aliceSmithExampleCom`, `deadbeef...`), becomes a marker carrying a
# truncated HMAC under a random per-process key that is never written anywhere. Equal names keep equal
# markers within the run, so counts survive; markers from different runs are unlinkable.
KNOWN_METHODS = frozenset({
    # Requests the strict ledger admits (prospective owner:1270-1295) and the client notification.
    'initialize', 'initialized', 'thread/start', 'thread/name/set', 'thread/resume', 'thread/read', 'turn/start',
    'config/read',  # The launcher's one pre-thread effective-configuration read (current descriptor only).
    'thread/compact/start',  # Lifecycle only (prospective owner:1257, 1274, 1277).
    # Notifications the strict ledger classifies (prospective owner:1360-1470).
    'remoteControl/status/changed', 'account/updated', 'account/rateLimits/updated', 'thread/started',
    'thread/name/updated', 'mcpServer/startupStatus/updated', 'thread/goal/cleared', 'thread/status/changed',
    'turn/started', 'turn/completed', 'item/started', 'item/completed', 'item/agentMessage/delta',
    'rawResponseItem/completed', 'item/commandExecution/outputDelta', 'item/reasoning/textDelta',
    'item/reasoning/summaryTextDelta', 'item/reasoning/summaryPartAdded', 'rawResponse/completed',
    'thread/tokenUsage/updated', 'turn/moderationMetadata',
    'thread/readState/changed'})  # 0.175.0 thread-level notification before the terminal turn frames.
KNOWN_KEYS = frozenset({
    # JSON-RPC envelope.
    'method', 'params', 'id', 'result', 'error', 'emittedAtMs',
    # Notification parameters the strict ledger checks.
    'installationId', 'serverName', 'status', 'environmentId', 'authMode', 'planType', 'reason', 'rateLimits',
    'credits', 'individualLimit', 'limitId', 'limitName', 'primary', 'secondary', 'rateLimitReachedType',
    'spendControlReached', 'thread', 'threadId', 'threadName', 'name', 'failureReason', 'turn', 'turnId',
    'item', 'itemId', 'startedAtMs', 'completedAtMs', 'delta', 'responseId', 'usage', 'tokenUsage', 'metadata',
    'items', 'contentTokenCount', 'readState',
    # Nested status/item/turn shapes the strict ledger checks (prospective owner:1406-1460).
    'type', 'activeFlags', 'itemsView', 'startedAt', 'completedAt', 'durationMs', 'role', 'content', 'phase',
    'internal_chat_message_metadata_passthrough', 'contentIndex', 'summaryIndex', 'usageMetadata',
    'receiverThreadIds',
    # Resume reply fields the loop checks (owned_stdio_loop.py:320-327).
    'collaborationMode', 'initialTurnsPage', 'turnsBackwardsCursor', 'itemsBackwardsCursor',
    # thread/start effective configuration (owned_stdio_loop.py:294-296) and launcher thread_start params.
    'activePermissionProfile', 'approvalPolicy', 'approvalsReviewer', 'cwd', 'disabledPluginIds',
    'instructionSources', 'model', 'modelProvider', 'multiAgentMode', 'reasoningEffort', 'runtimeWorkspaceRoots',
    'sandbox', 'serviceTier', 'experimentalRawEvents', 'path', 'includeTurns',
    # initialize params/result (c02-retained/retained_connection.py:295, 424; raw_cutoff_connection.py:261).
    'clientInfo', 'version', 'capabilities', 'experimentalApi', 'userAgent', 'codexHome', 'platformFamily',
    'platformOs',
    # The launcher's config/read request and reply envelope (keys only; values are never journaled).
    'includeLayers', 'config', 'origins', 'layers'})
_NAME_KEY = secrets.token_bytes(32)  # Per process (one entry run per process); never journaled or published.
REDACTED = '<redacted:credential-shaped>'


def credential_shaped_v1(text):
    """Conservative: any token-like or long opaque string counts (UUIDs excepted)."""
    return bool(_CREDENTIAL.search(text)) or (bool(_OPAQUE.fullmatch(text)) and not _UUID.fullmatch(text))


def scrub_v1(value, key=None):
    """Replace credential-shaped strings (and keys) anywhere in a record; digests under *sha256 keys stay."""
    if type(value) is dict:
        return {(REDACTED if type(k) is not str or credential_shaped_v1(k) else k): scrub_v1(v, k)
                for k, v in value.items()}
    if type(value) in (list, tuple):
        return [scrub_v1(item, key) for item in value]
    if type(value) is str:
        if type(key) is str and key.endswith('sha256') and _HEX64.fullmatch(value):
            return value
        return REDACTED if credential_shaped_v1(value) else value
    return value


def _name_mac(role, value):
    raw = value.encode('utf-8', 'surrogatepass') if type(value) is str else repr(value).encode('utf-8', 'replace')
    return hmac.new(_NAME_KEY, role + b'\0' + raw, hashlib.sha256).hexdigest()[:16]


def method_name_v1(value):
    """A JSON-RPC method as journaled: a known protocol method in clear, else an unknown-METHOD marker.

    The marker still says it was a method (and how many '/' segments it had), so a snake_case or
    digit-bearing method is counted as a method, never mistaken for a non-method or dropped.
    """
    if value is None:
        return None
    if type(value) is str and value in KNOWN_METHODS:
        return value
    segments = value.count('/') + 1 if type(value) is str else 0
    return '<unknown-method:segments=%d:hmac=%s>' % (segments, _name_mac(b'method', value))


def key_name_v1(value):
    """A JSON object key as journaled: a known protocol key in clear, else an unknown-key marker."""
    if type(value) is str and value in KNOWN_KEYS:
        return value
    return '<unknown-key:hmac=%s>' % _name_mac(b'key', value)


_ACTIVITY_SEGMENT = re.compile(r'(?:turn|item|task|rawresponse|agentmessage|reasoning)', re.I)


def model_activity_method_v1(method):
    """True if any '/', '_' or '.' separated segment of a method names turn, item, task, raw-response,
    agent-message or reasoning activity, in any case. Startup methods (initialize, thread/*, account/*,
    remoteControl/*, mcpServer/*) have no such segment."""
    if type(method) is not str:
        return False
    return any(_ACTIVITY_SEGMENT.match(segment) for segment in re.split(r'[/_.]', method))


def unknown_name_v1(name):
    return type(name) is str and name.startswith(('<unknown-method:', '<unknown-key:'))


def shape_v1(value, depth=0):
    """Structure only: key names (allowlisted or marked) and JSON types; never a value.

    Below an unknown key only the JSON type is kept, so names nested under it are never recorded.
    """
    if type(value) is dict:
        if depth >= 4:
            return 'object'
        shape = {}
        for k, v in sorted(value.items(), key=lambda kv: str(kv[0])):
            name = key_name_v1(k)
            shape[name] = 'object' if unknown_name_v1(name) and type(v) is dict else shape_v1(v, depth + 1)
        return shape
    if type(value) is list:
        return 'array[%d]' % len(value)
    return {str: 'string', bool: 'boolean', int: 'integer', float: 'number', type(None): 'null'}.get(type(value), 'other')


def _keys(value):
    return sorted(key_name_v1(k) for k in value) if type(value) is dict else None


def _handle_creation_filetime(process):
    """Creation time read through the launcher's own process handle (valid after exit); None if unavailable."""
    try:
        import ctypes
        from ctypes import wintypes
        times = [wintypes.FILETIME() for _ in range(4)]
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        if not kernel.GetProcessTimes(int(process._handle), *(ctypes.byref(item) for item in times)):
            return None
        return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
    except BaseException:
        return None


class StartupObserverV1:
    """STAGE_A_ONLY: passive frame observer plus request allowlist on the launcher-created producer.

    Installed on the producer's own strict-ledger instance right after the existing
    factory returns it (before the launcher's first request). `before_send` runs
    under the loop lock BEFORE the frame is queued for the pipe (owned_stdio_loop.py:232-239),
    so a refused method never reaches the child. The real ledger still decides every
    admitted request and record; the observer records method names and key sets only.
    """

    def __init__(self):
        self.producer, self.installed_at_revision = None, None
        self.requests_admitted, self.requests_refused, self.frames = [], [], []
        self.frames_truncated = self.errors = 0
        self.turn_notifications = 0  # m-G: counted from the raw method, so a marked turn/* method still counts.
        self.model_activity_frames = 0  # n-A: any frame whose raw method names model activity, id or not.
        self.first_owner_refusal = None  # MJ1: the strict ledger's own first reason, kept for the journal.
        self.host_before_producer = None  # m-A: the launched host when no producer could be built.

    def note_host_before_producer(self, native_process, exc, identify):
        """The app-server exited (or the factory refused) before a producer existed; stderr is discarded by
        the launcher, so pid, creation time and exit code are the only clues."""
        record = {'factory_error': {'type': type(exc).__name__, 'reason': str(exc)[:200]}}
        try:
            record['pid'] = native_process.pid
            record['exit_code'] = native_process.poll()
        except BaseException as error:
            record['process_error'] = repr(error)[:200]
        try:
            identity = identify(record['pid'])
            record['creation_filetime'] = identity.get('creation_filetime')
            record['image'] = identity.get('image')
        except BaseException as error:
            # An exited process has no live identity; its still-open Popen handle keeps the creation time.
            record['identity_error'] = repr(error)[:200]
            record['creation_filetime'] = _handle_creation_filetime(native_process)
        self.host_before_producer = record

    def _note_refusal(self, stage, method, exc):
        if self.first_owner_refusal is None:
            self.first_owner_refusal = {'stage': stage, 'method': method_name_v1(method), 'type': type(exc).__name__,
                                        'reason': str(exc)[:200], 'frame_index': len(self.frames) - 1}

    def install(self, producer):
        if self.producer is not None:
            raise EntryStop('STAGE_A_ONLY_SECOND_PRODUCER')
        ledger = producer.loop.ledger
        before_send, after_record = ledger.before_send, ledger.after_record
        refusal = getattr(producer.loop.source_owner, 'QuiescenceRefusal', ValueError)

        def guarded_before_send(message):
            method = message.get('method') if type(message) is dict else None
            if not self._admits(method):
                self.requests_refused.append(method_name_v1(method) if method is not None else '<no-method>')
                raise refusal(self.REFUSAL + str(method_name_v1(method)))
            try:
                result = before_send(message)
            except BaseException as exc:  # The owner's own refusal: recorded, then propagated unchanged.
                self._note_refusal('send', method, exc)
                raise
            self.requests_admitted.append(method)
            return result

        def observed_after_record(message):
            try:
                self._observe(ledger, message)
            except Exception:  # Observation never changes the ledger's decision.
                self.errors += 1
            try:
                result = after_record(message)
            except BaseException as exc:
                self._note_refusal('record', message.get('method') if type(message) is dict else None, exc)
                raise
            try:
                self._admitted_record(message)
            except Exception:
                self.errors += 1
            return result

        self.installed_at_revision = ledger._revision
        ledger.before_send, ledger.after_record = guarded_before_send, observed_after_record
        self.producer = producer

    REFUSAL = 'STAGE_A_ONLY_SCOPE_REFUSES_REQUEST:'

    def _admits(self, method):
        return method in STAGE_A_ONLY_REQUESTS

    def _admitted_record(self, message):
        """Called after the strict ledger admitted a record; STAGE_A_ONLY keeps nothing more."""

    def _observe(self, ledger, message):
        if type(message) is dict:
            method = message.get('method')
            if type(method) is str and method.startswith('turn/'):  # n-A: also when the frame carries an id.
                self.turn_notifications += 1
            if model_activity_method_v1(method):
                self.model_activity_frames += 1
        if len(self.frames) >= MAX_OBSERVED_FRAMES:
            self.frames_truncated += 1
            return
        if type(message) is not dict:
            self.frames.append({'kind': 'non-object'})
        elif 'id' in message:
            identity = message['id']
            pending = ledger._pending.get((type(identity), identity)) if type(identity) in (str, int) else None
            self.frames.append({'kind': 'response', 'request_method': method_name_v1(pending), 'keys': _keys(message),
                                'result_keys': _keys(message.get('result'))})
        else:
            self.frames.append({'kind': 'notification', 'method': method_name_v1(message.get('method')),
                                'keys': _keys(message), 'params_keys': _keys(message.get('params'))})

    def requests_by_method(self):
        """Requests the owner ledger admitted for the wire (its before_send returned), counted by method."""
        counts = {}
        for method in self.requests_admitted:
            counts[method] = counts.get(method, 0) + 1
        return counts

    def turn_evidence(self):
        """Every independent observation of a model turn on this connection (m5: observed, not structural)."""
        return {'turn_start_admitted': self.requests_by_method().get('turn/start', 0),
                'turn_start_responses': sum(1 for f in self.frames if f.get('kind') == 'response'
                                            and f.get('request_method') == 'turn/start'),
                'turn_notifications': self.turn_notifications,
                'model_activity_frames': self.model_activity_frames}

    @property
    def model_turns(self):
        return max(self.turn_evidence().values())

    def summary(self):
        return {'installed_at_revision': self.installed_at_revision, 'errors': self.errors,
                'frames_truncated': self.frames_truncated,
                'complete': self.installed_at_revision == 0 and not self.errors and not self.frames_truncated}

    def diagnosis(self):
        """Keys-only record of everything observed, for the journal on EVERY path (MJ1)."""
        loop = getattr(self.producer, 'loop', None)
        ledger = getattr(loop, 'ledger', None)
        failure = getattr(loop, '_failure', None)
        ledger_failure = getattr(ledger, '_failure', None)
        frames = list(self.frames)
        return {'frames': frames, 'unknown_names': unknown_names_v1(frames),
                'notification_methods': sorted({f['method'] for f in frames if f.get('kind') == 'notification'
                                                and f.get('method') is not None}),
                'requests_admitted': list(self.requests_admitted), 'requests_by_method': self.requests_by_method(),
                'requests_refused': list(self.requests_refused), 'turn_evidence': self.turn_evidence(),
                'first_owner_refusal': self.first_owner_refusal,
                'loop_failure': None if failure is None else {'type': type(failure).__name__,
                                                              'reason': str(failure)[:200]},
                'ledger_failure': None if ledger_failure is None else str(ledger_failure)[:200],
                'host_before_producer': self.host_before_producer, 'observer': self.summary()}


class HealthOnlyObserverV1(StartupObserverV1):
    """HEALTH_ONLY: the startup observer, plus exactly ONE turn/start admitted at the ledger send site (any further
    turn/start, and every other method off the startup allowlist, is refused before the frame is queued).

    It counts tool and approval frames before the ledger decides (the ledger refuses them; the count survives), and
    keeps the ledger-admitted turn/usage/window/terminal frames with the observer's receipt clocks (taken in the
    loop's reader thread right after ledger admission) and the loop's wire ordinal as stream revision."""

    REFUSAL = 'HEALTH_ONLY_SCOPE_REFUSES_REQUEST:'

    def __init__(self):
        super().__init__()
        self.turn_start_requests = 0
        self.server_requests_observed = 0
        self._tool_items = set()
        self.witness_frames, self.witness_frames_truncated = [], 0

    @property
    def tool_calls_observed(self):
        return len(self._tool_items)

    def _admits(self, method):
        if method == 'turn/start':
            self.turn_start_requests += 1
            return self.turn_start_requests == 1
        return method in STAGE_A_ONLY_REQUESTS

    def _observe(self, ledger, message):
        super()._observe(ledger, message)
        if type(message) is not dict:
            return
        method = message.get('method')
        if 'id' in message and 'method' in message:  # A server-initiated request (approval and similar).
            self.server_requests_observed += 1
            return
        params = message.get('params')
        item = params.get('item') if type(params) is dict else None
        if type(item) is not dict:
            return
        if ((method in ('item/started', 'item/completed') and item.get('type') not in HEALTH_TOOL_FREE_ITEMS)
                or (method == 'rawResponseItem/completed' and item.get('type') in HEALTH_RAW_TOOL_ITEMS)):
            identity = item.get('id')
            self._tool_items.add(identity if type(identity) is str else ('unnamed', len(self._tool_items)))

    def _admitted_record(self, message):
        if type(message) is not dict or 'id' in message or message.get('method') not in HEALTH_WITNESS_METHODS:
            return
        if len(self.witness_frames) >= MAX_HEALTH_WITNESS_FRAMES:
            self.witness_frames_truncated += 1
            return
        loop = getattr(self.producer, 'loop', None)
        self.witness_frames.append({'message': copy.deepcopy(message),
                                    'received_at_unix_ms': time.time_ns() // 1_000_000,
                                    'received_monotonic_ns': time.monotonic_ns(),
                                    'stream_revision': getattr(loop, '_ordinal', None)})

    def summary(self):
        value = super().summary()
        value.update(witness_frames_truncated=self.witness_frames_truncated,
                     complete=value['complete'] and not self.witness_frames_truncated)
        return value

    def diagnosis(self):
        value = super().diagnosis()
        value.update(tool_calls_observed=self.tool_calls_observed,
                     server_requests_observed=self.server_requests_observed,
                     turn_start_requests=self.turn_start_requests,
                     witness_frames=[{'method': row['message'].get('method'), 'stream_revision': row['stream_revision']}
                                     for row in self.witness_frames])
        return value


class StageAOnlySourceV1:
    """The source owner as the launcher sees it, with the observer installed on the producer it makes.

    Only `own_live_stdio_process_v1` is wrapped; the producer itself is the
    existing owner's (bounded_source_owner.OwnedStdioLiveProducerV1), unchanged.
    """

    def __init__(self, source, observer, identify):
        self._source, self._observer, self._identify = source, observer, identify
        self.__file__ = source.__file__

    def __getattr__(self, name):
        return getattr(self._source, name)

    def own_live_stdio_process_v1(self, native_process, producer_pins, *, emit, native_module=None,
                                observation_profile=None):
        try:
            producer = self._source.own_live_stdio_process_v1(native_process, producer_pins, emit=emit,
                native_module=native_module,
                **({} if observation_profile is None else {'observation_profile': observation_profile}))
        except BaseException as exc:
            self._observer.note_host_before_producer(native_process, exc, self._identify)
            raise
        self._observer.install(producer)
        return producer


class OrCustodySourceV1:
    """The source owner as the launcher sees it, adopting the launcher's cleanup custody BEFORE spawn.

    The launcher publishes its OrStdioCustodyV1 here (owned_stdio_or_start.open_owned_or_stage_a_v1); finalization
    is delegated to this driver, which completes it in its own bounded stdio step. `operation_deadline_v1` is the
    owner-derived work deadline: the launcher lowers its own bound to it and never extends it. Producer, loop and
    streams are read back from the custody on every path (no exception attribute, no placeholder stream, no
    post-factory capture).
    """

    def __init__(self, source, adopt, deadline=None):
        self._source, self._adopt = source, adopt
        self.operation_deadline_v1 = deadline
        if hasattr(source, '__file__'):
            self.__file__ = source.__file__

    def __getattr__(self, name):
        return getattr(self._source, name)

    def adopt_or_custody_v1(self, custody):
        custody.delegate_finalization_v1('HEALTH_DRIVER')
        self._adopt(custody)


def unknown_names_v1(frames):
    """Counts of marked (non-allowlisted) names across observed frames; the names themselves are never kept."""
    methods = sum(1 for f in frames if unknown_name_v1(f.get('method')) or unknown_name_v1(f.get('request_method')))
    keys = sum(1 for f in frames for field in ('keys', 'params_keys', 'result_keys')
               for name in (f.get(field) or ()) if unknown_name_v1(name))
    return {'methods': methods, 'keys': keys}


# close() records exactly this failure only when none exists yet (owned_stdio_loop.py close()).
CLOSE_SENTINEL = {'type': 'ValueError', 'reason': 'owned stdio interval closed'}


def loop_failure_v1(observer):
    """The producer loop's recorded failure as {type, reason}; None if there is no producer loop or failure."""
    loop = getattr(getattr(observer, 'producer', None), 'loop', None)
    failure = getattr(loop, '_failure', None)
    if failure is None:
        return None
    # Exactly the builtin ValueError counts as the sentinel's type; a subclass keeps its own name.
    name = 'ValueError' if type(failure) is ValueError else type(failure).__module__ + '.' + type(failure).__name__
    return {'type': name, 'reason': str(failure)[:200]}


def journal_observation_v1(journal, kind, record):
    """The one path by which observed startup content reaches the journal: always scrubbed first."""
    record = scrub_v1(record)
    journal.event(kind, **record)
    return record


def pipes_readback_v1(subject):
    """After close: host exited, both pipes closed, sole reader/writer stopped, nothing pending release, and EOF
    observed by the stdio owner itself BY ITS CUTOFF (owned_stdio_loop.eof_evidence_v1); a loop without that
    evidence fails closed. `subject` is the producer or the launcher's cleanup custody (same process/loop).

    Custody with no loop (no worker ever existed): retired once the host exited and both streams are closed; no
    EOF is claimed. Spawn that may have occurred but was never attached is never retired here."""
    try:
        process, loop = subject.process, subject.loop
        if process is None:
            spawn = getattr(subject, 'spawn', None)
            return {'retired': False, 'eof_observed': False,
                    'reason': 'SPAWN_UNATTACHED' if spawn == 'MAY_HAVE_OCCURRED' else 'NOTHING_ATTACHED'}
        value = {'host_pid': process.pid, 'host_exit_code': process.poll(),
                 'stdin_closed': process.stdin is None or process.stdin.closed,
                 'stdout_closed': process.stdout is None or process.stdout.closed}
        if loop is None:
            value.update(owner='NO_STDIO_OWNER', reader_alive=False, writer_alive=False, eof_observed=False,
                         eof={'eof_observed': False, 'probe_error': 'NO_STDIO_OWNER'})
            value['retired'] = (value['host_exit_code'] is not None and value['stdin_closed']
                                and value['stdout_closed'])
            return value
        value.update(reader_alive=loop._reader.is_alive(), writer_alive=loop._writer.is_alive())
        evidence = getattr(loop, 'eof_evidence_v1', None)
        value['eof'] = (dict(evidence()) if callable(evidence)
                        else {'eof_observed': False, 'probe_error': 'STDIO_OWNER_HAS_NO_EOF_EVIDENCE'})
    except Exception as exc:
        return {'retired': False, 'eof_observed': False, 'error': repr(exc)[:200]}
    eof = value['eof']
    value['eof_observed'] = eof.get('eof_observed') is True and eof.get('eof_by_cutoff') is True
    value['retired'] = (value['host_exit_code'] is not None and value['stdin_closed'] and value['stdout_closed']
                        and not value['reader_alive'] and not value['writer_alive'] and value['eof_observed']
                        and eof.get('release_pending') is False
                        and eof.get('read_end_open') is False)  # The owner also released its read end.
    return value


PIPE_SHUTDOWN_SECONDS = 3.0


def rejoin_pipes_v1(producer, deadline):
    """G1/M1: the STDIO OWNER completes its bounded finalization (finalize_v1:
    shutdown_v1's join, write-end release and EOF observation; without EOF an explicit abandon keeps
    eof_observed false and releases the read end once no worker reads it). The driver only reads back.

    Exceptions are recorded; a BaseException (interrupt) propagates to the caller, which records and defers it.
    """
    shutdown = getattr(getattr(producer, 'loop', None), 'finalize_v1', None)
    if not callable(shutdown):
        return dict(pipes_readback_v1(producer), retired=False, shutdown_error='STDIO_OWNER_HAS_NO_EOF_EVIDENCE')
    try:
        shutdown(deadline)
    except Exception as exc:
        return dict(pipes_readback_v1(producer), retired=False, shutdown_error=repr(exc)[:200])
    return pipes_readback_v1(producer)


# ----------------------------------------------------------------- owners

def load_module(name, path, raw=None):
    raw = Path(path).read_bytes() if raw is None else raw
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec', dont_inherit=True), module.__dict__)
    # m2: the exact bytes executed, recorded on the module for the journal.
    module.__nhe_loaded__ = {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}
    return module


def runtime_for_selection_v1(owner, selected, obs, code_pins):
    """Mirror of the existing _np_runtime (prospective owner:245-257) for an explicit
    operator selection. The selected path passes only the verified, compared object."""
    custody = owner.selected_custody_v1(selected)
    protocol = owner._np_module(selected['runtime_helpers']['bounded_native_reader.py'], 'bounded_native_reader.py', custody)
    helpers = owner._np_module(selected['runtime_helpers']['bounded_source_owner.py'], 'bounded_source_owner.py', custody)
    protocol.custody = helpers.custody = custody
    helpers._observation_owner = obs
    key = str(Path('implementaudit/scripts/codex-recovery-native-reader.py'))
    if key not in code_pins:
        raise EntryStop('NONPROTECTED_READER_CODE_PIN_ABSENT')
    reader_path = owner.READER
    reader = owner._np_module({'path': str(reader_path), 'bytes': reader_path.stat().st_size,
                               'sha256': code_pins[key]}, 'codex-recovery-native-reader.py', custody)
    if not callable(getattr(reader, 'native_read_nonprotected', None)):
        raise EntryStop('NONPROTECTED_READER_ENTRY_ABSENT')
    return (selected, custody, protocol, helpers, reader)


def code_pins_v1(scripts, repo):
    """Pins from the target checkout's COMMITTED blobs, not trust-on-first-use disk bytes.

    The disk file must equal `git cat-file blob HEAD:<path>` exactly; any local
    modification (or checkout filter that changes bytes) refuses.
    """
    import subprocess
    pins = {}
    for name in ('codex-recovery-native-reader.py', 'compaction-result-observation.py'):
        relative = (Path(scripts) / name).relative_to(repo).as_posix()
        try:
            committed = subprocess.run(['git', '-C', str(repo), 'cat-file', 'blob', 'HEAD:' + relative],
                                       capture_output=True, check=True, timeout=30).stdout
        except (OSError, subprocess.SubprocessError) as exc:
            raise EntryStop('CODE_PIN_COMMITTED_BLOB_UNREADABLE:' + name) from exc
        if (Path(scripts) / name).read_bytes() != committed:
            raise EntryStop('CODE_PIN_DIFFERS_FROM_COMMITTED:' + name)
        pins[str(Path('implementaudit/scripts') / name)] = sha(committed)
    return pins


def observation_owner_v1(owner, scripts, code_pins):
    path = scripts / 'compaction-result-observation.py'
    key = str(Path('implementaudit/scripts/compaction-result-observation.py'))
    return owner._np_module({'path': str(path), 'bytes': path.stat().st_size, 'sha256': code_pins[key]},
                            'compaction-result-observation.py')


# ------------------------------------------------------------------ entry

class NativeHealthEntryV1:
    """One bounded run. `owners` supplies loaded existing-owner modules; nothing is faked here.

    `binding` is the owner operation binding main() admitted (native-owner-binding.py); None only for library and
    unit use, where every owner-derived deadline is infinite."""

    def __init__(self, *, owners, operator, journal, binding, controller, operation, scope,
                 consumer_wait_seconds=120, acknowledge_unadopted_model_turn_authority=False,
                 health_turn_decision=None):
        if scope not in SCOPES:
            raise EntryStop('ENTRY_SCOPE_UNKNOWN:' + str(scope))
        if scope == SCOPE_FULL and acknowledge_unadopted_model_turn_authority is not True:
            raise EntryStop(FULL_SCOPE_UNACKNOWLEDGED)
        self._health_decision_sha256 = None
        if scope == SCOPE_HEALTH_ONLY:
            # The full acknowledgement can never be carried into, or widen, this scope.
            if acknowledge_unadopted_model_turn_authority is not False:
                raise EntryStop(HEALTH_ONLY_ACKNOWLEDGEMENT_REFUSED)
            _, self._health_decision_sha256 = verify_health_turn_decision_v1(health_turn_decision,
                                                                             operation=operation)
        elif health_turn_decision is not None:
            raise EntryStop(HEALTH_TURN_DECISION_OUTSIDE_SCOPE)
        self.owners, self.operator, self.journal, self.binding = owners, operator, journal, binding
        self._final_deadline, self._work_deadline = owner_deadlines_v1(binding)
        bound = getattr(operator, 'bound_v1', None)
        if callable(bound):
            bound(self._work_deadline)  # Operator waits never outlive the owner deadline less the cleanup reserve.
        self.controller, self.operation = controller, operation
        self.consumer_wait_seconds = consumer_wait_seconds
        self.scope = scope
        self._observer, self._pipes, self._pre_close, self._window = None, None, None, None
        self._producer = None  # The producer the launcher yielded (legacy/unit paths read it directly).
        self._custody = None   # Round 5: the launcher's cleanup custody, adopted before spawn.
        self._close_error = None
        self._deferred = []    # Interrupts in the order first caught; the first is raised once, after FINAL.
        if journal is not None:  # Round 7: best-effort writes report interrupts at the catch site.
            journal.on_interrupt = self._defer
        self._full_scope_steps_entered = []
        self._health, self._native_inputs = {}, None  # HEALTH_ONLY: what the one turn did, and its usage parser.
        self._source_check = None  # HEALTH_ONLY: (launcher, chain owner, home) for the post-turn materialisation check.
        self._admission_path, self._admission = None, None  # The launcher's admission sidecar and its readback.
        if scope == SCOPE_STAGE_A_ONLY:
            journal.restrict(STAGE_A_ONLY_EFFECTS)
        elif scope == SCOPE_HEALTH_ONLY:
            journal.restrict(HEALTH_ONLY_EFFECTS)

    def _require_full_scope(self, step):
        self._full_scope_steps_entered.append(step)  # m5: observed entry, refused or not.
        if self.scope != SCOPE_FULL:
            raise EntryStop('FULL_SCOPE_STEP_REFUSED:' + step + ':' + self.scope)

    def _identity(self):
        return final_identity_v1(self.binding)

    def run(self):
        """Exactly one FINAL journal record on every exit path inside run(), including BaseException.

        Journal writes before FINAL are best-effort (event_safely) so a failing write cannot skip the
        retirement readback or FINAL; only a failure of FINAL's own write is unrecorded. Any interrupt stops the
        entry: FINAL is attempted once (STOPPED_UNKNOWN, interrupted=true), then the first interrupt is raised.
        """
        journal = self.journal
        self._close_error = None
        self._deferred = []  # Per run: an interrupt raised by an earlier run() of this object is not this run's.
        status = 'STOPPED'
        try:
            self._run_stage_a()
            status = ('COMPLETED_ONE_BOUNDED_ENTRY' if self.scope == SCOPE_FULL
                      else HEALTH_ONLY_COMPLETED if self.scope == SCOPE_HEALTH_ONLY else STAGE_A_ONLY_COMPLETED)
        except EntryStop as stop:
            journal.event_safely('ENTRY_STOP', code=stop.code, unknown=stop.unknown)
            status = 'STOPPED_UNKNOWN' if stop.unknown else 'REFUSED'
        except Exception as exc:
            journal.event_safely('ENTRY_STOP', code='OWNER_REFUSAL_OR_FAILURE', error=safe_repr(exc))
            status = 'STOPPED_OWNER_REFUSAL'
        except BaseException as exc:  # KeyboardInterrupt/SystemExit: queued first, then recorded, FINAL, re-raise.
            self._defer(exc)
            journal.event_safely('ENTRY_STOP', code='INTERRUPTED', error=safe_repr(exc))
            status = 'STOPPED_UNKNOWN'
        retirement = self._retire()
        if retirement['disposition'] != 'WORKER_EXIT_OBSERVED' and status == 'COMPLETED_ONE_BOUNDED_ENTRY':
            status = 'COMPLETED_WITH_INCOMPLETE_RETIREMENT'
        # D7 review 2 finding 7 (mirrors STAGE_A_ONLY_COMPLETED_JOURNAL_INCOMPLETE): a journal that lost a write is
        # never a clean completion. Checked after the RETIREMENT write; only FINAL's own write follows.
        if journal.write_failures > 0 and status == 'COMPLETED_ONE_BOUNDED_ENTRY':
            status = FULL_COMPLETED_JOURNAL_INCOMPLETE
        custody = self._custody_report()
        interrupted = bool(self._deferred)
        if interrupted:
            status = 'STOPPED_UNKNOWN'  # An interrupt anywhere (a best-effort write included) is never completion.
        summary = final_failure = None
        try:
            if self.scope == SCOPE_FULL:
                summary = journal.close(status, retirement=retirement, custody=custody, interrupted=interrupted,
                                        **self._identity())
            elif self.scope == SCOPE_HEALTH_ONLY:
                summary = journal.close(**self._health_only_final(status, retirement, interrupted), custody=custody,
                                        interrupted=interrupted, **self._identity())
            else:
                summary = journal.close(**self._stage_a_only_final(status, retirement), custody=custody,
                                        interrupted=interrupted, **self._identity())
        except BaseException as exc:  # FINAL's own write failed: it never replaces an earlier interrupt.
            final_failure = exc
            if not isinstance(exc, Exception):
                self._defer(exc)
        if self._deferred:
            raise self._deferred[0]  # The first interrupt, by identity, once.
        if final_failure is not None:
            raise final_failure
        return summary

    def _custody_report(self):
        if self._custody is None:
            return None
        try:
            return self._custody.report_v1()
        except BaseException as exc:
            if not isinstance(exc, Exception):
                self._defer(exc)
            return {'error': repr(exc)[:200]}

    def _stage_a_only_final(self, status, retirement):
        """FINAL for STAGE_A_ONLY: every qualifier is read from what was observed, first failure wins."""
        observer, journal = self._observer, self.journal
        evidence = observer.turn_evidence() if observer is not None else {}
        model_turns = observer.model_turns if observer is not None else 0
        outside = sorted(set(journal.effects) - STAGE_A_ONLY_EFFECTS)
        entered = list(self._full_scope_steps_entered)
        rotation = 'NOT_ATTEMPTED' if not entered and not outside else (
            'ENTERED_AND_REFUSED:' + ','.join(entered + outside))
        refused = list(observer.requests_refused) if observer is not None else []
        ended = bool(self._pre_close and self._pre_close.get('connection_ended_before_close'))
        complete = observer.summary()['complete'] if observer is not None else None
        owner_refusal = observer.first_owner_refusal if observer is not None else None
        loop_failure = loop_failure_v1(observer)
        for condition, downgraded in (
                (model_turns > 0, 'STAGE_A_ONLY_SCOPE_VIOLATION_MODEL_TURN_OBSERVED'),
                (bool(refused or entered or outside), 'STAGE_A_ONLY_OUT_OF_SCOPE_ATTEMPT_REFUSED'),
                # n-A: a strict-ledger refusal (including one after the pre-close snapshot) is never clean.
                (owner_refusal is not None, 'STAGE_A_ONLY_OWNER_REFUSAL_OBSERVED'),
                (ended, 'STAGE_A_ONLY_CONNECTION_ENDED_BEFORE_CLOSE'),
                (retirement.get('disposition') != 'WORKER_EXIT_OBSERVED', 'STAGE_A_ONLY_RETIREMENT_NOT_VERIFIED'),
                (complete is not True, 'STAGE_A_ONLY_COMPLETED_OBSERVATION_INCOMPLETE'),
                # r6-A: anything but close's own sentinel means the loop failed first (a loop-refused frame
                # after the pre-close snapshot, or the host ending the connection, e.g. the watchdog).
                (loop_failure != CLOSE_SENTINEL, 'STAGE_A_ONLY_LOOP_FAILURE_OBSERVED'),
                (journal.write_failures > 0, 'STAGE_A_ONLY_COMPLETED_JOURNAL_INCOMPLETE')):
            if status == STAGE_A_ONLY_COMPLETED and condition:
                status = downgraded
        return dict(status=status, retirement=retirement, scope=self.scope, model_turns=model_turns,
                    turn_evidence=evidence, rotation=rotation, full_scope_steps_entered=entered,
                    requests_admitted=list(observer.requests_admitted) if observer is not None else [],
                    requests_by_method=observer.requests_by_method() if observer is not None else {},
                    requests_refused=refused, observation_complete=complete,
                    first_owner_refusal=owner_refusal, loop_failure=loop_failure,
                    journal_write_failures=journal.write_failures,
                    pre_close=self._pre_close, grant_window=self._window, admission=self._admission)

    def _health_only_final(self, status, retirement, interrupted):
        """FINAL for HEALTH_ONLY: its own statuses and classification; never a full input/rotation completion.

        Success needs the one turn witnessed AND everything STAGE_A_ONLY requires of the startup/retirement. After the
        turn/start may have reached the child, every non-success (other than an interrupt) is a failed/unknown
        witness, never a clean refusal; before that, a refusal is HEALTH_ONLY_REFUSED_BEFORE_TURN_DISPATCH."""
        observer, journal, health = self._observer, self.journal, dict(self._health)
        row = journal.effects.get(HEALTH_TURN_EFFECT)
        turn_state = row['state'] if row is not None else 'NOT_INTENDED'
        # INTENDED or ATTEMPTED is never presumed absent (as the journal itself treats it).
        dispatched = turn_state not in ('NOT_INTENDED', 'REFUSED_BEFORE_EFFECT')
        witness = health.get('witness')
        evidence = observer.turn_evidence() if observer is not None else {}
        outside = sorted(set(journal.effects) - HEALTH_ONLY_EFFECTS)
        entered = list(self._full_scope_steps_entered)
        refused = list(observer.requests_refused) if observer is not None else []
        ended = bool(self._pre_close and self._pre_close.get('connection_ended_before_close'))
        complete = observer.summary()['complete'] if observer is not None else None
        owner_refusal = observer.first_owner_refusal if observer is not None else None
        loop_failure = loop_failure_v1(observer)
        tool_calls = observer.tool_calls_observed if observer is not None else None
        server_requests = observer.server_requests_observed if observer is not None else None
        if status == HEALTH_ONLY_COMPLETED:
            for condition, downgraded in (
                    (witness is None or evidence.get('turn_start_admitted') != 1, HEALTH_ONLY_WITNESS_FAILED),
                    (bool(tool_calls or server_requests), HEALTH_ONLY_WITNESS_FAILED),
                    (bool(refused or entered or outside), 'HEALTH_ONLY_OUT_OF_SCOPE_ATTEMPT_REFUSED'),
                    (owner_refusal is not None, 'HEALTH_ONLY_OWNER_REFUSAL_OBSERVED'),
                    (ended, 'HEALTH_ONLY_CONNECTION_ENDED_BEFORE_CLOSE'),
                    (retirement.get('disposition') != 'WORKER_EXIT_OBSERVED', 'HEALTH_ONLY_RETIREMENT_NOT_VERIFIED'),
                    (complete is not True, 'HEALTH_ONLY_COMPLETED_OBSERVATION_INCOMPLETE'),
                    (loop_failure != CLOSE_SENTINEL, 'HEALTH_ONLY_LOOP_FAILURE_OBSERVED'),
                    (journal.write_failures > 0, 'HEALTH_ONLY_COMPLETED_JOURNAL_INCOMPLETE')):
                if status == HEALTH_ONLY_COMPLETED and condition:
                    status = downgraded
        elif not interrupted and status in ('REFUSED', 'STOPPED_UNKNOWN', 'STOPPED_OWNER_REFUSAL'):
            if dispatched:
                status = HEALTH_ONLY_WITNESS_FAILED
            elif status == 'REFUSED':
                status = HEALTH_ONLY_REFUSED_BEFORE_DISPATCH
        classification = ('HEALTH_TURN_WITNESSED' if witness is not None
                          else 'HEALTH_TURN_WITNESS_FAILED_OR_UNKNOWN' if dispatched else 'HEALTH_TURN_NOT_DISPATCHED')
        route = NOT_EXERCISED if not entered and not outside else 'ENTERED_AND_REFUSED:' + ','.join(entered + outside)
        turn = {'dispatched': dispatched, 'effect_state': turn_state, 'attempts': 1 if dispatched else 0,
                'retries': 0, 'witness_failure': health.get('witness_failure'),
                'witness_refusal_code': health.get('witness_refusal_code'),
                'observation_digests': health.get('observation_digests')}
        turn.update({k: health[k] for k in ('thread_id', 'turn_id', 'model', 'params_sha256', 'input_sha256',
                                            'deadline_seconds', 'release_admission') if k in health})
        return dict(status=status, retirement=retirement, scope=self.scope, operation_kind=HEALTH_ONLY_OPERATION_KIND,
                    health_turn_classification=classification,
                    health_turn_decision_sha256=self._health_decision_sha256,
                    health_turn_authority=HEALTH_TURN_AUTHORITY,
                    health_turn_authority_ceiling=HEALTH_TURN_AUTHORITY_CEILING,
                    health_turn=turn, health_turn_witness=witness, turn_observed=witness is not None,
                    usage=witness['usage'] if witness is not None else None,
                    window=({'model_context_window': witness['model_context_window'],
                             'used_tokens': witness['used_tokens'],
                             'reported_headroom_bp': witness['reported_headroom_bp']} if witness is not None else None),
                    tool_calls_observed=tool_calls, server_requests_observed=server_requests,
                    turn_evidence=evidence, full_route_exercised=False,
                    preparation=route, requester=route, reservation=route, native_lease=route,
                    ready_publication=route, consumer=route, rotation=route, full_scope_steps_entered=entered,
                    requests_admitted=list(observer.requests_admitted) if observer is not None else [],
                    requests_by_method=observer.requests_by_method() if observer is not None else {},
                    requests_refused=refused, observation_complete=complete,
                    first_owner_refusal=owner_refusal, loop_failure=loop_failure,
                    journal_write_failures=journal.write_failures,
                    pre_close=self._pre_close, grant_window=self._window, admission=self._admission)

    def _retire(self):
        try:
            result = self._retire_observed()
        except BaseException as exc:  # An observer failure is not retirement and must not lose FINAL.
            if not isinstance(exc, Exception):
                self._defer(exc)
            result = {'scope': DRIVER_OBSERVED, 'disposition': 'INCOMPLETE',
                      'reasons': ['RETIREMENT_READBACK_FAILED'], 'error': safe_repr(exc, 300)}
            if self._close_error is not None:
                result['close_error'] = safe_repr(self._close_error)
        self.journal.event_safely('RETIREMENT', **result)  # n-C: a failed write is counted.
        return result

    def _defer(self, exc):
        """Queue an interrupt at its first catch site (once, by identity), before any diagnostic write."""
        if not any(exc is seen for seen in self._deferred):
            self._deferred.append(exc)

    def _finalize_deadline(self):
        return min(time.monotonic() + PIPE_SHUTDOWN_SECONDS, self._final_deadline)

    def _retire_observed(self):
        """D7 item 4: what this driver itself observed of the worker it spawned; never a family claim."""
        custody, reasons = self._custody, []
        if custody is not None:
            try:  # Sticky and idempotent; normally already requested by the launcher's unwind.
                custody.request_stop_v1('DRIVER_RETIRE')
            except Exception:
                pass
            except BaseException as exc:
                self._defer(exc)
            result = self._finalize_custody({}, custody, reasons)
        else:
            result = self._rejoin_producer({}, reasons)
        return self._disposition(result, custody, reasons)

    def _pins_outstanding(self, custody, evidence):
        pins = evidence.get('pins_outstanding') if isinstance(evidence, dict) else None
        if pins is None:
            try:
                pins = (custody.report_v1() or {}).get('pins_outstanding')
            except BaseException as exc:
                if not isinstance(exc, Exception):
                    self._defer(exc)
                pins = None
        return list(pins or [])

    def _finalize_custody(self, result, custody, reasons):
        """The custody's bounded finalizer (never started at or after the final deadline), then readback."""
        evidence = None
        if custody.spawn == 'NOT_ADMITTED':  # Nothing was launched under this custody: released without stdio.
            reasons.append('NO_WORKER_OBSERVED')
            if time.monotonic() >= self._final_deadline:
                reasons.append('CLOSE_NOT_STARTED_AFTER_DEADLINE')
            else:
                try:
                    evidence = custody.finalize_v1(self._finalize_deadline())
                except BaseException as exc:
                    if not isinstance(exc, Exception):
                        self._defer(exc)
                    result['custody_finalize_error'] = repr(exc)[:200]
            return self._note_pins(result, self._pins_outstanding(custody, evidence), reasons)
        at_close = self._pipes if self._pipes is not None else pipes_readback_v1(custody)
        rejoined = None
        if time.monotonic() >= self._final_deadline:
            reasons.append('CLOSE_NOT_STARTED_AFTER_DEADLINE')
        else:
            try:
                evidence = custody.finalize_v1(self._finalize_deadline())
                rejoined = pipes_readback_v1(custody)
            except BaseException as exc:
                if not isinstance(exc, Exception):
                    self._defer(exc)  # Round 7: deferred at the catch site, before any further readback.
                rejoined = dict(pipes_readback_v1(custody), retired=False, shutdown_error=repr(exc)[:200])
            result['pipes_rejoined'] = rejoined
        result = self._note_pins(result, self._pins_outstanding(custody, evidence), reasons)
        return self._close_gate(result, rejoined, at_close, reasons)

    @staticmethod
    def _note_pins(result, pins, reasons):
        result['pins_outstanding'] = pins
        if pins:
            reasons.append('PINS_OUTSTANDING')  # A pin whose single close failed: never released, never retried.
        return result

    def _disposition(self, result, custody, reasons):
        """WORKER_EXIT_OBSERVED only with no reason at all; launch admission must also be sealed."""
        sealed = True if custody is None else bool(custody.launch_sealed)
        if not sealed:
            reasons.append('LAUNCH_NOT_SEALED')
        reasons = list(dict.fromkeys(reasons))
        return dict(result, scope=DRIVER_OBSERVED,
                    disposition='INCOMPLETE' if reasons else 'WORKER_EXIT_OBSERVED',
                    reasons=reasons, launch_sealed=sealed)

    def _close_gate(self, result, rejoined, at_close, reasons):
        if self._close_error is not None:
            result = dict(result, close_error=repr(self._close_error))
            # A reader blocked on a still-open pipe after child exit is not an observed exit. Only the worker
            # timeout is resolvable, and only with observed EOF, both workers stopped and both pipes closed.
            resolved = (isinstance(self._close_error, TimeoutError)
                        and str(self._close_error) == 'owned stdio worker did not stop'
                        and rejoined is not None and rejoined.get('retired') is True
                        and rejoined.get('eof_observed') is True)
            if not resolved:
                reasons.append('CLOSE_FAILED')
        if at_close is not None:
            pipes = rejoined if rejoined is not None else at_close
            result = dict(result, pipes=pipes, pipes_at_close=at_close)
            if not pipes.get('retired'):
                reasons.append('WORKER_EXIT_NOT_OBSERVED')
        return result

    def _rejoin_producer(self, result, reasons):
        """No custody (unit and legacy paths): the producer the launcher yielded."""
        producer = self._producer or getattr(self._observer, 'producer', None)
        at_close = self._pipes
        if at_close is None and producer is not None:
            at_close = pipes_readback_v1(producer)
        if producer is None and at_close is None:
            reasons.append('NO_WORKER_OBSERVED')
        rejoined = None
        if producer is not None and (self._close_error is not None or not at_close.get('retired')):
            # On EVERY producer-backed path without owner EOF evidence: the stdio owner's bounded shutdown, never
            # started at or after the final deadline. Only an interrupt there is deferred (to after FINAL).
            if time.monotonic() >= self._final_deadline:
                reasons.append('CLOSE_NOT_STARTED_AFTER_DEADLINE')
            else:
                try:
                    rejoined = rejoin_pipes_v1(producer, self._finalize_deadline())
                except BaseException as exc:
                    if not isinstance(exc, Exception):
                        self._defer(exc)
                    rejoined = dict(pipes_readback_v1(producer), retired=False, shutdown_error=repr(exc)[:200])
                result = dict(result, pipes_rejoined=rejoined)
        return self._close_gate(result, rejoined, at_close, reasons)

    @staticmethod
    def _stage_a_receipt(runner):
        """The launcher writes its attempt receipt BEFORE Popen (owned_stdio_or_start.py:247-254)."""
        grant = decode(Path(runner.OR_STAGE_A_GRANT_PIN['path']).read_bytes())
        return Path(grant['profile']) / ('.or-stage-a-start-' + grant['operation'])

    def _await_stage_a_selection(self):
        """Pause (a): the grant binds THIS process (launcher:166-168) and the release readback
        must postdate it (claim:2539-2541), so the operator selects while the driver waits.

        Bounded by the operator wait (<=600 s, OperatorObjectsV1) and by the owner deadline less the cleanup
        reserve, whichever is first. It precedes the launcher, so the launcher's own <=600 s Stage-A watchdog is
        not consumed or enlarged.
        """
        operator, journal = self.operator, self.journal
        journal.event('AWAIT_STAGE_A_SELECTION', wait_seconds=operator.wait_seconds,
                      command='native-entry-provision.py select-stage-a --execute')
        end = min(time.monotonic() + operator.wait_seconds, self._work_deadline)
        while True:
            runner = self.owners.load_runner()
            if runner.OR_STAGE_A_GRANT_PIN is not None:
                journal.event('STAGE_A_SELECTION_OBSERVED', grant_pin=runner.OR_STAGE_A_GRANT_PIN,
                              launcher_loaded=getattr(runner, '__nhe_loaded__', None))
                return runner
            if time.monotonic() >= end:
                if end >= self._work_deadline:
                    raise EntryStop('OWNER_DEADLINE_RESERVE_REACHED')
                # The launcher itself refuses identically (owned_stdio_or_start.py:193).
                raise EntryStop('OR_STAGE_A_GRANT_UNSELECTED')
            time.sleep(max(0.0, min(operator.poll, end - time.monotonic())))

    # The steps below call existing owners only.
    def _run_stage_a(self):
        if self.scope == SCOPE_FULL:
            return self._run_stage_a_inner()
        try:
            return self._run_stage_a_inner()
        finally:
            # Retirement readback on EVERY stage-a-only path (completion, refusal, expiry, interrupt).
            # The launcher's own finally has already run loop.close()/producer.finish() here.
            self._admission = self._admission_readback()
            observer = self._observer
            producer = observer.producer if observer is not None else None
            custody = self._custody
            if custody is not None and custody.spawn != 'NOT_ADMITTED':
                self._pipes = pipes_readback_v1(custody)  # At close, read from the one cleanup custody.
            else:
                self._pipes = pipes_readback_v1(producer) if producer is not None else None
            if producer is not None or (observer is not None and observer.host_before_producer is not None):
                # MJ1: the one-shot receipt is spent once a producer exists, so the observed frames,
                # requests and the owners' own failure reasons are journaled on every path.
                failures = self.journal.write_failures
                kind = 'HEALTH_ONLY_OBSERVATION' if self.scope == SCOPE_HEALTH_ONLY else 'STAGE_A_ONLY_OBSERVATION'
                try:
                    journal_observation_v1(self.journal, kind, observer.diagnosis())
                except BaseException as exc:
                    if not isinstance(exc, Exception):
                        self._defer(exc)  # Queued first: a later interrupt in the fallback write never displaces it.
                    # n-C: the observation is missing from the journal even if this fallback is written.
                    self.journal._failed_write(failures)
                    self.journal.event_safely(kind + '_FAILED', error=repr(exc))

    def _run_stage_a_inner(self):
        journal, owners, operator = self.journal, self.owners, self.operator
        claim = owners.claim
        identity = claim.native_process_identity_v1(os.getpid())
        operator.publish_fact('driver-identity.json', {'driver_process': identity, 'operation': self.operation})
        journal.event('DRIVER_IDENTITY', process=identity)
        if self.scope == SCOPE_HEALTH_ONLY:
            # Before any launch: the existing exact-source native input module (pure usage/window parsers only).
            self._native_inputs = owners.native_inputs()
            journal.event('HEALTH_NATIVE_INPUTS_LOADED', module=getattr(self._native_inputs, '__file__', None))
        runner = self._await_stage_a_selection()
        context = owners.context(self.controller)
        receipt = self._stage_a_receipt(runner)
        try:  # Report-only locator: it never gates or reorders the launch steps below (FINAL then says null).
            self._admission_path = receipt.with_name(receipt.name.replace('.or-stage-a-start-',
                                                                          '.or-stage-a-admission-', 1) + '.json')
        except Exception:
            self._admission_path = None
        receipt_before = receipt.exists()
        journal.intend('STAGE_A_STARTUP', 'open_owned_or_stage_a_v1',
                       grant_pin=runner.OR_STAGE_A_GRANT_PIN, scope='WITHOUT_MODEL_OR_ROTATION')
        source = owners.source_template
        if self.scope in (SCOPE_STAGE_A_ONLY, SCOPE_HEALTH_ONLY):
            self._observer = HealthOnlyObserverV1() if self.scope == SCOPE_HEALTH_ONLY else StartupObserverV1()
            source = StageAOnlySourceV1(source, self._observer, claim.native_process_identity_v1)
            self._window = self._grant_window(runner)
        source = OrCustodySourceV1(source, self._adopt_custody, self._work_deadline)
        manager = runner.open_owned_or_stage_a_v1(claim, source, context, emit=journal.emit)
        try:
            producer, facts = manager.__enter__()
        except BaseException as exc:
            if not isinstance(exc, Exception):
                self._defer(exc)  # Queued first: nothing below can displace it.
            # m-I: best-effort, so a journal failure here can never replace the launcher's exception.
            try:
                refused = receipt_before or not receipt.exists()
            except BaseException as lookup:  # An unreadable receipt is never presumed absent.
                if not isinstance(lookup, Exception):
                    self._defer(lookup)
                refused = False
            stage = getattr(exc, 'admission_stage', None)
            if refused:
                journal.settle_safely('STAGE_A_STARTUP', 'REFUSED_BEFORE_EFFECT', error=repr(exc),
                                      attempt_receipt_preexisting=receipt_before)
            elif stage in ADMISSION_REFUSAL_CLASSIFICATIONS:
                # Spent attempt, refused before any thread: the vendor image ran (pre-server requirements read,
                # and for a config refusal the regular server too), so its effects stay UNKNOWN; never retried.
                journal.attempted_safely('STAGE_A_STARTUP', attempt_receipt=str(receipt))
                journal.settle_safely('STAGE_A_STARTUP', 'UNKNOWN', refusal_stage=stage,
                                      refusal_classification=ADMISSION_REFUSAL_CLASSIFICATIONS[stage],
                                      reason=getattr(exc, 'reason', None), attempt_consumed=True,
                                      thread_created=False, retried=False,
                                      regular_server_spawned=stage == 'PRE_THREAD_CONFIG_REFUSED')
            else:  # Launch may have occurred; the launcher's own finally contained it.
                journal.attempted_safely('STAGE_A_STARTUP', attempt_receipt=str(receipt))
                journal.settle_safely('STAGE_A_STARTUP', 'UNKNOWN', error=repr(exc))
            if stage in ADMISSION_REFUSAL_CLASSIFICATIONS and not refused and isinstance(exc, Exception):
                raise EntryStop('STAGE_A_ADMISSION_REFUSED:' + ADMISSION_REFUSAL_CLASSIFICATIONS[stage] + ':'
                                + str(getattr(exc, 'reason', None))) from exc
            raise
        self._producer = producer
        failure = None
        try:
            journal.attempted('STAGE_A_STARTUP', attempt_receipt=str(receipt))  # n-B: inside the try.
            journal.settle('STAGE_A_STARTUP', 'CONFIRMED', thread_id=facts['thread_id'],
                           source_path=facts['source_path'], host_process=producer.process_identity)
            if self.scope == SCOPE_STAGE_A_ONLY:
                # Declared exit: record what the launcher yielded, then close through the launcher.
                self._record_stage_a_only(runner, identity, producer, facts)
            elif self.scope == SCOPE_HEALTH_ONLY:
                # The same startup record, then the ONE health turn on this thread, in this process; then close.
                self._record_stage_a_only(runner, identity, producer, facts)
                self._health_turn(producer, facts, self._health_preflight(runner, facts))
            else:
                operator.publish_fact('startup-facts.json', facts)
                self._after_startup(claim, context, runner, producer, facts)
        except BaseException as exc:
            failure = exc
            if not isinstance(exc, Exception):
                self._defer(exc)  # Queued at its first catch, before the pre-close write and the close.
            raise
        finally:
            if self.scope in (SCOPE_STAGE_A_ONLY, SCOPE_HEALTH_ONLY):
                self._pre_close = self._pre_close_state(producer)
                self.journal.event_safely('HEALTH_ONLY_PRE_CLOSE' if self.scope == SCOPE_HEALTH_ONLY
                                          else 'STAGE_A_ONLY_PRE_CLOSE', **self._pre_close)
            try:
                manager.__exit__(*((type(failure), failure, failure.__traceback__) if failure is not None
                                   else (None, None, None)))
            except BaseException as close_exc:
                if close_exc is not failure:
                    if not isinstance(close_exc, Exception):
                        self._defer(close_exc)  # Queued before the CLOSE_FAILED write can queue a later one.
                    self._close_error = close_exc
                    journal.event_safely('STAGE_A_CLOSE_FAILED', error=repr(close_exc))  # m-I
                    if failure is None:
                        raise

    def _admission_readback(self):
        """The launcher's admission sidecar for this operation: path, exact bytes/sha256 and its stage/refusal code.

        Bounded read; never raises (an unreadable sidecar is reported as such, never presumed absent)."""
        path = self._admission_path
        if path is None:
            return None
        try:
            info = path.lstat()
        except FileNotFoundError:
            return {'path': str(path), 'present': False}
        except BaseException as exc:
            if not isinstance(exc, Exception):
                self._defer(exc)
            return {'path': str(path), 'present': None, 'error': type(exc).__name__}
        try:
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_ADMISSION_SIDECAR_BYTES:
                return {'path': str(path), 'present': True, 'error': 'ADMISSION_SIDECAR_NOT_REGULAR_OR_BOUND'}
            raw = path.read_bytes()
            value = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique)
            return {'path': str(path), 'present': True, 'bytes': len(raw), 'sha256': sha(raw),
                    'schema': value.get('schema'), 'stage': value.get('stage'), 'refusal': value.get('refusal'),
                    'selection_sha256': value.get('selection_sha256'),
                    'source_materialized_at_startup': value.get('source_materialized_at_startup')}
        except BaseException as exc:
            if not isinstance(exc, Exception):
                self._defer(exc)
            return {'path': str(path), 'present': True, 'error': type(exc).__name__}

    def _adopt_custody(self, custody):
        """Before spawn: hold the launcher's cleanup custody (its finalization is this driver's stdio step)."""
        self._custody = custody

    def _grant_window(self, runner):
        """Earliest instant the launcher's own bound can end the connection (launcher:199-201, 260-268).

        The launcher measures from its validation, which is no earlier than this, so the
        recorded end is conservative: a close that completes before it cannot have been cut by it.
        """
        try:
            grant = decode(Path(runner.OR_STAGE_A_GRANT_PIN['path']).read_bytes())
            started = time.time_ns() // 1_000_000
            return {'started_wall_ms': started, 'expires_at_ms': grant['expires_at_ms'],
                    'maximum_seconds': grant['maximum_seconds'],
                    'earliest_end_wall_ms': started + min(grant['expires_at_ms'] - started,
                                                          grant['maximum_seconds'] * 1000)}
        except Exception as exc:
            return {'error': repr(exc)}

    def _pre_close_state(self, producer):
        """m7: did anything other than this driver's close end the connection (watchdog expiry, host exit)?"""
        now = time.time_ns() // 1_000_000
        state = {'wall_ms': now}
        try:
            state.update(host_exit_code=producer.process.poll(),
                         producer_cancelled=bool(getattr(producer, '_cancelled', None)
                                                 and producer._cancelled.is_set()),
                         loop_failed=getattr(producer.loop, '_failure', None) is not None)
        except BaseException as exc:
            if not isinstance(exc, Exception):
                self._defer(exc)
            state.update(error=repr(exc), host_exit_code=None, producer_cancelled=None, loop_failed=None)
        window = self._window or {}
        state['grant_window_elapsed'] = (now >= window['earliest_end_wall_ms']
                                         if 'earliest_end_wall_ms' in window else None)
        state['connection_ended_before_close'] = bool(state.get('host_exit_code') is not None
                                                      or state.get('producer_cancelled')
                                                      or state.get('error'))
        state['cause'] = ('GRANT_WINDOW_ELAPSED' if state['connection_ended_before_close']
                          and state['grant_window_elapsed'] else
                          'HOST_EXIT_OR_CANCELLATION' if state['connection_ended_before_close'] else None)
        return state

    def _record_stage_a_only(self, runner, identity, producer, facts):
        """Journal the actual startup facts: identities, binary, shapes, method names and key sets only."""
        pin = runner.OR_STAGE_A_GRANT_PIN
        raw = Path(pin['path']).read_bytes()
        if sha(raw) != pin['sha256'] or len(raw) != pin['bytes']:
            raise EntryStop('STAGE_A_GRANT_CHANGED_AFTER_START')
        grant, observer, loop = decode(raw), self._observer, producer.loop
        actual = getattr(loop, '_actual_initialize', None) or {}
        frames = list(observer.frames)
        record = {
            'schema': STAGE_A_ONLY_FACTS_SCHEMA, 'scope': self.scope, 'operation': self.operation,
            'thread_id': facts['thread_id'], 'source_path': facts['source_path'],
            'source_materialized_at_startup': facts.get('source_materialized_at_startup'),
            'driver_process': identity, 'producer_process': producer.producer_identity,
            'host_process': producer.process_identity,
            'binary': {k: grant['binary'][k] for k in ('path', 'bytes', 'sha256')},
            'host_image_is_binary': producer.process_identity.get('image') == grant['binary']['path'],
            'grant_sha256': pin['sha256'],
            'initialize': {'params_shape': shape_v1((actual.get('sent') or {}).get('params')),
                           'response_shape': shape_v1((actual.get('reply') or {}).get('result'))},
            'thread_start': {'params_keys': _keys(facts.get('thread_start')),
                             'effective_config_keys': _keys(facts.get('effective_config'))},
            'thread_start_response_sha256': facts.get('thread_start_response_sha256'),
            'thread_read_response_sha256': facts.get('thread_read_response_sha256'),
            'wire_prefix_sha256': facts.get('wire_prefix_sha256'), 'wire_prefix_bytes': facts.get('wire_prefix_bytes'),
            'read_frame_ordinal': facts.get('read_frame_ordinal'),
            'requests_admitted': list(observer.requests_admitted),
            'requests_refused': list(observer.requests_refused),
            'frames': frames,
            'notification_methods': sorted({f['method'] for f in frames if f.get('kind') == 'notification'
                                            and f.get('method') is not None}),
            'unknown_names': unknown_names_v1(frames),
            'observer': observer.summary(),
            'code_identity': code_identity_v1(),
            'launcher_loaded': getattr(runner, '__nhe_loaded__', None),
        }
        # Single redaction point: the journaled and the published record are the same scrubbed value.
        record = journal_observation_v1(self.journal, 'STAGE_A_ONLY_STARTUP_FACTS', record)
        self.operator.publish_fact('startup-facts.json', record)

    def _health_preflight(self, runner, facts):
        """HEALTH_ONLY pre-dispatch guards; any refusal here sends nothing and journals no turn.

        The grant the launcher started under (re-read by its pin) must carry a release record that the existing
        source owner's pure require_owned_stdio_release_v1 admits for purpose 'health', for the exact pinned image.
        """
        pin = runner.OR_STAGE_A_GRANT_PIN
        raw = Path(pin['path']).read_bytes()
        if sha(raw) != pin['sha256'] or len(raw) != pin['bytes']:
            raise EntryStop('STAGE_A_GRANT_CHANGED_AFTER_START')
        grant = decode(raw)
        try:
            admitted = self.owners.source_template.require_owned_stdio_release_v1(
                grant.get('binary'), grant.get('native_compatibility'), purpose='health')
        except Exception as exc:
            raise EntryStop('HEALTH_TURN_RELEASE_NOT_ADMITTED_FOR_HEALTH:' + str(exc)[:120]) from exc
        self._health['release_admission'] = {'purpose': 'health', 'cli_version': admitted['cli_version'],
                                             'compatibility_sha256': admitted['compatibility_sha256'],
                                             'binary_sha256': grant['binary']['sha256']}
        # The post-turn materialisation check: the launcher's own namespace check, its chain owner and the grant's
        # (pinned, launcher-validated) home. No new input.
        self._source_check = (runner, self.owners.claim, Path(grant['profile']))
        return health_turn_params_v1(facts)

    def _source_after_turn(self, facts):
        """HEALTH_ONLY: after the witnessed turn, the startup source path must now be a materialized rollout file.

        Codex 0.175.0 defers creation past thread/start. Same launcher check (stage_a_source_path_v1) with
        require_materialized: regular, strict self-resolution, under <home>/sessions, owner.safe_chain. Size only."""
        try:
            runner, chain_owner, home = self._source_check
            size = runner.stage_a_source_path_v1(chain_owner, home, facts['source_path'], facts['thread_id'],
                                                 require_materialized=True)
            if type(size) is not int:
                raise ValueError('SOURCE_SIZE_UNAVAILABLE')
        except Exception as exc:
            raise EntryStop('HEALTH_TURN_WITNESS_FAILED:SOURCE_NOT_MATERIALIZED_AFTER_TURN', unknown=True) from exc
        return {'source_materialized_after_turn': True, 'source_bytes_after_turn': size}

    def _health_turn(self, producer, facts, params):
        """HEALTH_ONLY: exactly one tool-free turn/start on the startup thread, its terminal and closing read, then
        the strict witness. One attempt; after dispatch, any failure is a failed/unknown witness (reconciled UNKNOWN
        on a confirmed start), never retried and never a clean refusal."""
        journal, loop, health = self.journal, producer.loop, self._health
        thread = facts['thread_id']
        if params.get('threadId') != thread:
            raise EntryStop('HEALTH_TURN_THREAD_DIFFERS_FROM_STARTUP')
        now = time.monotonic()
        if now >= self._work_deadline:
            raise EntryStop('OWNER_DEADLINE_RESERVE_REACHED')
        deadline = min(now + HEALTH_TURN_SECONDS, self._work_deadline)  # Only ever lowered, never extended.
        health.update(thread_id=thread, model=params['model'], params_sha256=sha(canonical(params)),
                      input_sha256=sha(canonical(params['input'])), deadline_seconds=round(deadline - now, 3))
        journal.intend(HEALTH_TURN_EFFECT, 'turn/start', decision_sha256=self._health_decision_sha256,
                       authority=HEALTH_TURN_AUTHORITY, authority_ceiling=HEALTH_TURN_AUTHORITY_CEILING,
                       params_sha256=health['params_sha256'], input_sha256=health['input_sha256'], attempts=1)
        try:
            turn = send_health_turn_once_v1(loop, params, deadline, journal, scope=self.scope)
            health['turn_id'] = turn
            await_terminal_v1(loop, thread, turn, deadline, journal)
            witness = health_turn_witness_v1(self._native_inputs, self._observer, loop, thread_id=thread,
                                             turn_id=turn, source_path=facts['source_path'])
            witness.update(self._source_after_turn(facts))  # After the closing read was validated above.
        except BaseException as exc:
            if not isinstance(exc, Exception):
                self._defer(exc)
            evidence = getattr(exc, 'evidence', None)  # A witness refusal keeps the actual frames' identity.
            if type(evidence) is dict:
                health.update(evidence)
            self._health_witness_failed(exc.code if isinstance(exc, EntryStop) else safe_repr(exc, 200))
            raise
        health['witness'], health['observation_digests'] = witness, witness['observation_digests']
        journal.event('HEALTH_TURN_WITNESSED', **witness)

    def _health_witness_failed(self, code):
        """Record why the turn was not witnessed; a CONFIRMED start whose turn was not witnessed reconciles UNKNOWN."""
        self._health['witness_failure'] = code
        row = self.journal.effects.get(HEALTH_TURN_EFFECT)
        if row is None or row['state'] != 'CONFIRMED' or 'reconciled' in row:
            return
        try:
            self.journal.reconcile(HEALTH_TURN_EFFECT, 'UNKNOWN', reason='HEALTH_TURN_NOT_WITNESSED', code=code)
        except BaseException as exc:  # The reconciliation is consumed as UNKNOWN even when its write fails.
            if not isinstance(exc, Exception):
                self._defer(exc)

    def _after_startup(self, claim, context, runner, producer, facts):
        self._require_full_scope('after_startup')
        journal, owners, operator = self.journal, self.owners, self.operator
        preliminary = decode(operator.await_bytes('provider-preliminary.json'))
        template = owners.source_template
        template.validate_owned_stdio_selection_shape_v1(preliminary)
        if preliminary['profile_id'] != WINDOW_PROFILE_V2 or preliminary['root_thread_id'] != facts['thread_id']:
            raise EntryStop('PRELIMINARY_SELECTION_DOES_NOT_NAME_THIS_STARTUP')
        # In-memory acquisition record; no external effect. The selection must later pin it.
        capture = producer.seal(owners.seal_runtime(preliminary))
        path = operator.publish_fact('live-capture.json', capture)
        journal.event('LIVE_CAPTURE_SEALED', capture_path=str(path), capture_sha256=sha(path.read_bytes()))
        # Selection pins the nonce-bearing capture just published. Only an
        # unselected slot can wait. A malformed or conflicting choice is final.
        end = min(time.monotonic() + operator.wait_seconds, self._work_deadline)
        while True:
            if time.monotonic() >= self._work_deadline:
                raise EntryStop('OWNER_DEADLINE_RESERVE_REACHED')
            if time.monotonic() >= end:
                raise EntryStop('OWNED_STDIO_SELECTION_PIN_UNSELECTED')
            selected_owner = owners.load_selected_owner()
            now = time.monotonic()
            if now >= self._work_deadline:
                raise EntryStop('OWNER_DEADLINE_RESERVE_REACHED')
            if now >= end:
                raise EntryStop('OWNED_STDIO_SELECTION_PIN_UNSELECTED')
            if selected_owner.OWNED_STDIO_SELECTION_PIN is not None:
                break
            producer.check()
            time.sleep(max(0.0, min(operator.poll, end - time.monotonic())))
        runtime = owners.selected_runtime(selected_owner, preliminary)
        expected = dict(preliminary, producer_capture_pin=runtime[0]['producer_capture_pin'])
        if runtime[0] != expected:
            raise EntryStop('FINAL_SELECTION_DIFFERS_FROM_SEALED_PRELIMINARY')
        opening = decode(operator.await_bytes('open-arguments.json'))
        if time.monotonic() >= self._work_deadline:
            raise EntryStop('OWNER_DEADLINE_RESERVE_REACHED')
        helper = runtime[3]
        journal.intend('OWNED_INTERVAL_TRANSFER', 'transfer_owned_stdio_interval_v1 (inside initial_transfer_and_open_v1)')
        journal.intend('WARM_THREAD_RESUME', 'thread/resume (inside initial_transfer_and_open_v1)')
        journal.intend('R0033_OPEN', 'initial_transfer_and_open_v1', opening=opening)
        try:
            opened = helper.initial_transfer_and_open_v1(runtime, producer, selected_owner, opening, execute=True,
                                                         deadline=min(time.monotonic() + TRANSFER_DEADLINE_SECONDS,
                                                                      self._work_deadline))
        except BaseException as exc:
            if not isinstance(exc, Exception):
                self._defer(exc)  # Queued first: an EntryStop from closed admission below can never displace it.
            self._settle_transfer_and_resume(producer.loop, exc)
            # initial_transfer_and_open_v1 (bounded_source_owner.py) sets OPEN_IN_FLIGHT before its OPEN subprocess.
            stage = getattr(producer.loop, '_transfer_stage', None)
            if stage in ('OPEN_IN_FLIGHT', 'OPEN_VERIFIED'):
                journal.attempted('R0033_OPEN', transfer_stage=stage)
                journal.settle('R0033_OPEN', 'UNKNOWN', error=repr(exc), transfer_stage=stage)
                if not isinstance(exc, Exception):
                    raise
                raise EntryStop('R0033_OPEN_OUTCOME_UNKNOWN', unknown=True) from exc
            journal.settle('R0033_OPEN', 'REFUSED_BEFORE_EFFECT', error=repr(exc), transfer_stage=stage)
            if not isinstance(exc, Exception):
                raise
            raise EntryStop('R0033_ROUTE_OR_TRANSFER_REFUSED:' + str(exc)) from exc
        self._settle_transfer_and_resume(producer.loop, None)
        journal.attempted('R0033_OPEN', transfer_stage=producer.loop._transfer_stage)
        journal.settle('R0033_OPEN', 'CONFIRMED', status=opened['status'], record_oid=opened['open'].get('record_oid'))
        try:
            self._prepare_turn_publish(claim, context, runtime, producer, selected_owner, runner)
        finally:
            self._reconcile_episode(selected_owner, runtime, opened)

    # Loop stages set by the existing owners: owned_stdio_loop.py's thread/resume reply handling (SELECTED_RESUMED)
    # and bounded_source_owner.py's transfer_live_interval_v1 / initial_transfer_and_open_v1 (OPEN_*).
    _RESUMED_STAGES = ('SELECTED_RESUMED', 'OPEN_IN_FLIGHT', 'OPEN_VERIFIED')

    def _settle_transfer_and_resume(self, loop, exc):
        """Journal the interval transfer and the warm thread/resume (a real native request) from loop stage."""
        self._require_full_scope('transfer')
        journal, stage = self.journal, getattr(loop, '_transfer_stage', None)
        error = None if exc is None else repr(exc)
        if stage == 'CAPTURE' or stage is None:
            journal.settle('OWNED_INTERVAL_TRANSFER', 'REFUSED_BEFORE_EFFECT', transfer_stage=stage, error=error)
            journal.settle('WARM_THREAD_RESUME', 'REFUSED_BEFORE_EFFECT', transfer_stage=stage, error=error)
            return
        journal.attempted('OWNED_INTERVAL_TRANSFER', transfer_stage=stage)
        journal.settle('OWNED_INTERVAL_TRANSFER', 'CONFIRMED', transfer_stage=stage)
        if stage in self._RESUMED_STAGES:
            journal.attempted('WARM_THREAD_RESUME', transfer_stage=stage)
            journal.settle('WARM_THREAD_RESUME', 'CONFIRMED', transfer_stage=stage)
            return
        if stage == 'SELECTED_NEEDS_RESUME' and exc is not None:
            disposition, evidence = classify_send_failure_v1(loop, 'thread/resume')
            if disposition != 'REFUSED_BEFORE_EFFECT':
                journal.attempted('WARM_THREAD_RESUME', transfer_stage=stage)
            journal.settle('WARM_THREAD_RESUME', disposition, transfer_stage=stage, error=error, **evidence)
            return
        journal.attempted('WARM_THREAD_RESUME', transfer_stage=stage)
        journal.settle('WARM_THREAD_RESUME', 'UNKNOWN', transfer_stage=stage, error=error,
                       reason='UNEXPECTED_TRANSFER_STAGE')

    def _reconcile_episode(self, selected_owner, runtime, opened):
        """Read back (never close or mutate) the opened R0033 episode through its existing reader."""
        try:
            episode = selected_owner._np_episode(runtime)
        except BaseException as exc:
            if not isinstance(exc, Exception):
                self._defer(exc)
            self.journal.reconcile('R0033_OPEN', 'UNKNOWN', reason='EPISODE_READBACK_FAILED', error=repr(exc))
            return
        same = (type(episode) is dict and episode.get('open_record_oid') == opened['open'].get('record_oid')
                and episode.get('open_record_identity') == opened['open'].get('record_identity'))
        self.journal.reconcile('R0033_OPEN', 'RETAINED' if same else 'UNKNOWN',
                               reason='EPISODE_REMAINS_OPEN' if same else 'EPISODE_READBACK_DIFFERS',
                               reconciling_owner='route-transaction.py (selection episode_owner.module_pin)',
                               open_record_oid=episode.get('open_record_oid') if type(episode) is dict else None,
                               logical_task=episode.get('logical_task') if type(episode) is dict else None)

    def _prepare_turn_publish(self, claim, context, runtime, producer, selected_owner, runner):
        self._require_full_scope('prepare_turn_publish')
        journal, operator = self.journal, self.operator
        owner = producer.claim  # Preparation must run in the producer's own claim instance.
        # A held D uses the same original process and an explicitly distinct
        # interval. The selected owner still refuses missing D-to-O2 authority;
        # a fresh health journal cannot substitute for that owner decision.
        post_d = runtime[3].prepare_dg18_post_d_interval_v1(runtime, producer, selected_owner,
            deadline=min(time.monotonic() + TRANSFER_DEADLINE_SECONDS, self._work_deadline))
        if post_d is not None:
            journal.event('DG18_POST_D_INTERVAL_OBSERVED', operation_id=post_d['operation_id'],
                          k3_digest=post_d['k3_digest'], authority_ceiling='NONE')
        preparation = selected_owner.prepare_owned_rotation_observation_v1(runtime, producer, owner, context)
        maintenance = None
        try:
            journal.intend('PREPARATION_REGISTER', 'NativeInputPreparationV1.register')
            journal.attempted('PREPARATION_REGISTER')
            try:
                registered = preparation.register()
            except BaseException as exc:
                if not isinstance(exc, Exception):
                    self._defer(exc)
                if preparation.registration is None:  # Set before any write (claim:2031).
                    journal.settle('PREPARATION_REGISTER', 'REFUSED_BEFORE_EFFECT', error=repr(exc),
                                   never_reached_effect=True)
                    if not isinstance(exc, Exception):
                        raise
                    raise EntryStop('PREPARATION_REGISTER_REFUSED') from exc
                journal.settle('PREPARATION_REGISTER', 'UNKNOWN', error=repr(exc),
                               registration_blob_written=preparation.registration_oid is not None)
                if not isinstance(exc, Exception):
                    raise
                raise EntryStop('PREPARATION_REGISTER_UNKNOWN', unknown=True) from exc
            journal.settle('PREPARATION_REGISTER', 'CONFIRMED', reservation_id=registered['reservation_id'],
                           registration_oid=preparation.registration_oid)
            journal.event('AWAIT_SEPARATE_CLAIM_CLI', reservation_id=registered['reservation_id'],
                          command=['bash', 'skills/implementaudit/scripts/claim-run.sh', '--rotate-canonical-state',
                                   self.controller, '--owner-map', '<operator owner map>',
                                   '--tokenizer-encoding', '<operator cl100k_base.tiktoken>', '--native-input'])
            # E's REQUESTED write is the consumer's effect; the driver only observes and reconciles it.
            journal.intend('CLAIM_CLI_REQUEST', 'separate claim CLI REQUESTED (observed, not performed)')
            request = preparation.wait_request()
            journal.settle('CLAIM_CLI_REQUEST', 'CONFIRMED', request_oid=preparation.request_oid,
                           executor=request['executor'], source_bytes=request['source_bytes'],
                           source_tokens=request['source_tokens'])
            selected = runtime[0]
            authority, authority_sha = verify_model_turn_authority_v1(
                operator.await_bytes('model-turn-authority.json', maximum=16384),
                operation=self.operation, thread_id=selected['root_thread_id'],
                model=selected['window_activation']['host']['model'],
                provider_selection_sha256=selected_owner.OWNED_STDIO_SELECTION_PIN['sha256'],
                stage_a_grant_sha256=runner.OR_STAGE_A_GRANT_PIN['sha256'], now_ms=time.time_ns() // 1_000_000,
                decision_raw=operator.await_bytes('model-turn-decision.json', maximum=16384),
                issuer=(selected.get('rotation_input_owner') or {}).get('issuer'))
            journal.event('MODEL_TURN_AUTHORITY_VERIFIED', authority_sha256=authority_sha,
                          operator=authority['operator'], decision=authority['owner_decision_locator'])
            params = turn_params_v1(authority)
            # The existing model-turn object is not a DG18 entitlement. CAP's
            # selected preflight remains the fail-closed binding boundary. Once
            # bound, the sole sender enforces the persistent spend even when a
            # caller uses a fresh local journal or calls the loop directly.
            maintenance = runtime[3].bind_dg18_maintenance_health_v1(runtime, producer, selected_owner, params)
            if maintenance is not None:
                journal.event('DG18_MECHANICAL_SENDER_GUARD_BOUND',
                              operation_id=maintenance.held['operation_id'], authority_ceiling='NONE')
            # Issuance is in-memory inside the selected owner; it becomes durable only with READY.
            try:
                selected_owner.arm_next_prepared_rotation_input_v1(runtime, producer, owner, preparation, params)
            except BaseException as exc:
                if not isinstance(exc, Exception):
                    self._defer(exc)
                journal.event('WINDOW_ISSUANCE_REFUSED', error=repr(exc),
                              attempted=preparation._window_attempted, issued=preparation._window_issued is not None)
                if not isinstance(exc, Exception):
                    raise
                raise EntryStop('WINDOW_ISSUANCE_REFUSED') from exc
            grant = claim.decode_json(preparation._window_issued)
            journal.event('WINDOW_ISSUED', grant_sha256=sha(preparation._window_issued),
                          not_before_unix_ms=grant['not_before_unix_ms'], expires_at_unix_ms=grant['expires_at_unix_ms'])
            loop = producer.loop
            deadline = min(time.monotonic() + 29, time.monotonic() + (grant['expires_at_unix_ms'] - time.time_ns() // 1_000_000) / 1000,
                           self._work_deadline)
            journal.intend('TURN_START', 'turn/start', authority_sha256=authority_sha)
            turn = send_turn_once_v1(loop, params, deadline, journal, scope=self.scope)
            await_terminal_v1(loop, selected['root_thread_id'], turn, deadline, journal)
            if maintenance is not None:
                maintenance.verify_interval_v1()
            state = loop.native_state
            ages = check_observation_fresh_v1(state, now_wall_ms=time.time_ns() // 1_000_000,
                                              now_mono_ns=time.monotonic_ns())
            journal.event('OBSERVATION_FRESH', ages=ages, turn_id=turn)
            before = managed_snapshot_v1(claim, context)  # Read-only; compared after the consumer exits.
            journal.intend('READY_PUBLICATION', 'publish_prepared_rotation_input_v1')
            journal.attempted('READY_PUBLICATION')
            try:
                if maintenance is not None:
                    maintenance.verify_interval_v1()
                publish = (selected_owner.publish_prepared_dg18_rotation_input_v1 if maintenance is not None
                           else selected_owner.publish_prepared_rotation_input_v1)
                with publish(runtime, producer, owner, preparation, state,
                             **({'deadline': deadline} if maintenance is not None else {})) as reservation:
                    journal.settle('READY_PUBLICATION', 'CONFIRMED', ready_outcome=reservation.ready_outcome,
                                   reservation_id=reservation.snapshot['reservation_id'])
                    journal.intend('CLAIM_CONSUMPTION', 'separate claim CLI (observed, not performed)')
                    consumed = await_consumer_v1(claim, context, reservation_id=reservation.snapshot['reservation_id'],
                                                 deadline=min(time.monotonic() + self.consumer_wait_seconds,
                                                              self._work_deadline))
                    source = consumed.pop('source', None)
                    journal.event('CLAIM_CONSUMER_OBSERVED', **consumed)
                    if consumed.get('executor_exited') is not True:
                        journal.settle('CLAIM_CONSUMPTION', 'UNKNOWN', **consumed)
                        raise EntryStop('CLAIM_CONSUMER_NOT_TERMINAL', unknown=True)
                    outcome, evidence = consumer_outcome_v1(claim, context, source=source, before=before)
                    if outcome != 'PUBLISHED_EXACT_JOIN':
                        # Executor exit alone is not a consumer outcome (M2): no durable record, no success.
                        journal.settle('CLAIM_CONSUMPTION', 'UNKNOWN', phase=consumed['phase'], **evidence)
                        raise EntryStop('CLAIM_CONSUMER_OUTCOME_NOT_IN_OWNER_RECORDS', unknown=True)
                    journal.settle('CLAIM_CONSUMPTION', 'RETAINED', phase=consumed['phase'], outcome=outcome,
                                   note='exact publication observed; closing it is reconcile_native_publication_v1 '
                                        '(claim:2728) by its owner, never this driver', **evidence)
            except EntryStop:
                raise
            except BaseException as exc:
                if not isinstance(exc, Exception):
                    self._defer(exc)
                if journal.effects['READY_PUBLICATION']['state'] == 'ATTEMPTED':
                    journal.settle('READY_PUBLICATION', 'UNKNOWN', error=repr(exc))
                raise
        finally:
            try:
                try:
                    if maintenance is not None:
                        maintenance.stop_v1()
                finally:
                    preparation.close()
            finally:
                journal.event('PREPARATION_CLOSED')
                self._reconcile_preparation(claim, context, preparation)

    _PHASE_DISPOSITION = {'REGISTERED': 'RETAINED', 'REQUESTED': 'RETAINED', 'READY': 'RETAINED',
                          'CLAIMED': 'RETAINED', 'CANCELLED': 'REVOKED_BY_EXISTING_OWNER',
                          'REVOKED': 'REVOKED_BY_EXISTING_OWNER', 'CLOSED': 'CONFIRMED'}

    def _reconcile_preparation(self, claim, context, preparation):
        """Read the existing source ref after close() on EVERY path and record the true end state."""
        journal = self.journal
        try:
            oid, record = read_source_record_v1(claim, context)
            evidence = {'source_oid': oid, 'phase': record.get('phase') if type(record) is dict else None,
                        'reservation_id': record.get('reservation_id') if type(record) is dict else None}
            ours = type(record) is dict and record.get('reservation_id') == getattr(preparation, 'reservation_id', None)
            disposition = self._PHASE_DISPOSITION.get(evidence['phase'], 'UNKNOWN') if ours else 'UNKNOWN'
            if not ours:
                evidence['reason'] = 'SOURCE_ABSENT_OR_FOREIGN_RESERVATION'
        except BaseException as exc:
            if not isinstance(exc, Exception):
                self._defer(exc)  # Previously swallowed here: the interrupt now reaches FINAL and is re-raised.
            disposition, evidence = 'UNKNOWN', {'reason': 'SOURCE_READBACK_FAILED', 'error': repr(exc)}
        journal.event('PREPARATION_READBACK', disposition=disposition, **evidence)
        for effect in ('PREPARATION_REGISTER', 'CLAIM_CLI_REQUEST', 'CLAIM_CONSUMPTION'):
            row = journal.effects.get(effect)
            if row is not None and row['state'] != 'REFUSED_BEFORE_EFFECT' and 'reconciled' not in row:
                journal.reconcile(effect, disposition, **evidence)


def checked_selected_runtime_v1(owner, preliminary, scripts, pins):
    """Validate the pinned selection before executing any selected runtime helper."""
    selected = owner._np_selection()
    if selected != dict(preliminary, producer_capture_pin=selected['producer_capture_pin']):
        raise EntryStop('FINAL_SELECTION_DIFFERS_FROM_SEALED_PRELIMINARY')
    return runtime_for_selection_v1(owner, selected, observation_owner_v1(owner, scripts, pins), pins)


def selected_owner_loader_v1(path, template, unselected):
    """Poll inert bytes. Execute only the provisioner's one literal slot replacement."""
    import ast
    slot = b'OWNED_STDIO_SELECTION_PIN = None'
    if template.count(slot) != 1 or unselected.OWNED_STDIO_SELECTION_PIN is not None:
        raise EntryStop('SOURCE_OWNER_SELECTION_DRIFT')
    left, right = template.split(slot)
    prefix = left + b'OWNED_STDIO_SELECTION_PIN = '

    def load():
        with path.open('rb') as stream:
            raw = stream.read(512 * 1024 + 1)
        if raw == template:
            return unselected
        if len(raw) > 512 * 1024 or not raw.startswith(prefix) or not raw.endswith(right):
            raise EntryStop('SOURCE_OWNER_SELECTION_DRIFT')
        literal = raw[len(prefix):len(raw) - len(right)]
        try:
            pin = ast.literal_eval(literal.decode('ascii'))
        except (ValueError, SyntaxError, UnicodeError) as exc:
            raise EntryStop('SOURCE_OWNER_SELECTION_DRIFT') from exc
        if (type(pin) is not dict or set(pin) != {'path', 'bytes', 'sha256'}
                or type(pin['path']) is not str or type(pin['bytes']) is not int
                or type(pin['sha256']) is not str or repr(pin).encode('ascii') != literal):
            raise EntryStop('SOURCE_OWNER_SELECTION_DRIFT')
        return load_module('_native_entry_selected_owner', path, raw)

    return load


def owners_for_scope_v1(scope, *, claim, template, target, producer_root):
    """Existing-owner handles for one scope. STAGE_A_ONLY loads only what Stage A needs:
    no materialized/selected owner, code pins, observation owner, seal or selection runtime."""
    load_runner = lambda: load_module('_native_entry_runner', producer_root / 'owned_stdio_or_start.py')
    if scope == SCOPE_STAGE_A_ONLY:
        return types.SimpleNamespace(claim=claim, source_template=template, load_runner=load_runner,
                                     context=claim.discover)
    if scope == SCOPE_HEALTH_ONLY:
        # Stage A's owners plus, lazily, the claim's existing exact-source native input module (its pure usage and
        # window parsers). No materialized/selected owner, code pins, observation owner, seal or selection runtime.
        return types.SimpleNamespace(claim=claim, source_template=template, load_runner=load_runner,
                                     context=claim.discover,
                                     native_inputs=lambda: claim.projection_helper().native_inputs_module_v1())
    if scope != SCOPE_FULL:
        raise EntryStop('ENTRY_SCOPE_UNKNOWN:' + str(scope))
    scripts = target / 'skills/implementaudit/scripts'
    owner_path = scripts / 'compaction-source-owner-codex-app.py'
    owner_raw = owner_path.read_bytes()
    if sha(owner_raw) != template.__nhe_loaded__['sha256']:
        raise EntryStop('SOURCE_OWNER_SELECTION_DRIFT')
    unselected = load_module('_native_entry_unselected_owner', owner_path, owner_raw)
    pins = code_pins_v1(scripts, target)
    obs = observation_owner_v1(unselected, scripts, pins)
    return types.SimpleNamespace(
        claim=claim, source_template=template, load_runner=load_runner, context=claim.discover,
        seal_runtime=lambda selected: runtime_for_selection_v1(unselected, selected, obs, pins),
        load_selected_owner=selected_owner_loader_v1(owner_path, owner_raw, unselected),
        selected_runtime=lambda owner, preliminary: checked_selected_runtime_v1(owner, preliminary, scripts, pins))


def main(argv=None, *, admit=None):
    """`admit` defaults to native-owner-binding.admit_owner_operation_v1 (loaded by exact bytes before the journal
    opens); a caller may inject it for in-process tests. There is no bypass: a refusal ends the run."""
    argv = sys.argv[1:] if argv is None else list(argv)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--target', required=True)
    parser.add_argument('--producer-root', required=True)
    parser.add_argument('--controller', required=True)
    parser.add_argument('--operation', required=True)
    parser.add_argument('--operator-objects', required=True)
    parser.add_argument('--journal', required=True)
    parser.add_argument('--operator-wait-seconds', type=float, default=240)
    parser.add_argument('--scope', choices=SCOPES, required=True,
                        help='required, no default. stage-a-only: launcher startup, facts and the driver-observed '
                             'stdio retirement only (no selection, route, turn or claim CLI). health-only: the same '
                             'startup, then exactly one tool-free health turn on that thread with its strict '
                             'witness (usage, window, quiescence, closing read), then retirement; no preparation, '
                             'requester, reservation, native lease, READY, consumer or rotation; requires '
                             '--health-turn-decision and refuses --acknowledge-unadopted-model-turn-authority. '
                             'full: the whole composition; refused unless '
                             '--acknowledge-unadopted-model-turn-authority')
    parser.add_argument('--acknowledge-unadopted-model-turn-authority', action='store_true',
                        help='acknowledge that the full-scope model-turn authority is an unadopted schema')
    parser.add_argument('--health-turn-decision', default=None, metavar='PATH',
                        help='health-only (required there, refused elsewhere): absolute path of the operator '
                             'decision JSON, exactly {"schema": "' + HEALTH_TURN_DECISION_SCHEMA + '", "scope": '
                             '"health-only", "attempts": 1, "tool_free": true, "operation_id": <--operation>, '
                             '"authority": "' + HEALTH_TURN_AUTHORITY + '", "authority_ceiling": "'
                             + HEALTH_TURN_AUTHORITY_CEILING + '"}; verified after owner admission, before any '
                             'owner load or spawn')
    try:
        options = parser.parse_args(argv)
    except SystemExit as exc:
        if exc.code in (0, None):
            raise  # --help
        _refused_before_journal('ARGUMENTS_INVALID')
        return 2
    if os.name != 'nt':
        _refused_before_journal('REQUIRES_WINDOWS', scope=options.scope)
        return 2
    acknowledged = options.acknowledge_unadopted_model_turn_authority
    if options.scope == SCOPE_FULL and not acknowledged:
        _refused_before_journal(FULL_SCOPE_UNACKNOWLEDGED, scope=options.scope)
        return 2
    health = options.scope == SCOPE_HEALTH_ONLY
    for refused, reason in ((health and acknowledged, HEALTH_ONLY_ACKNOWLEDGEMENT_REFUSED),
                            (health and options.health_turn_decision is None, HEALTH_TURN_DECISION_ABSENT),
                            (not health and options.health_turn_decision is not None,
                             HEALTH_TURN_DECISION_OUTSIDE_SCOPE)):
        if refused:
            _refused_before_journal(reason, scope=options.scope)
            return 2
    if admit is None:
        try:
            admit = owner_binding_module_v1().admit_owner_operation_v1
        except Exception as exc:
            unavailable = 'OWNER_BINDING_MODULE_UNAVAILABLE:' + type(exc).__name__

            def admit(environ, _code=unavailable):
                raise EntryStop(_code)
    try:
        journal = EffectJournalV1(options.journal, code=code_identity_v1())
    except Exception as exc:
        _refused_before_journal('JOURNAL_NOT_CREATABLE', scope=options.scope, error=type(exc).__name__)
        return 2
    binding = None
    decision_raw, decision_fields = None, ({'health_turn_decision_sha256': None} if health else {})
    setup_interrupts = []  # Round 7: interrupts caught by best-effort writes during setup, in order.
    journal.on_interrupt = setup_interrupts.append
    try:
        # D7 item 2: what runs before admission is exactly: argument parsing, the platform and full-scope checks,
        # executing scripts/native-owner-binding.py from its exact bytes (above), and creating + fsyncing this
        # journal with its JOURNAL_OPENED record. Admission then comes before operator objects, chdir or any owner
        # load; a refusal is REFUSED_BEFORE_RUN with the refusal's own code and null ids.
        try:
            admitted = admit(os.environ)
        except Exception as refusal:
            raise EntryStop(str(getattr(refusal, 'code', None) or type(refusal).__name__)) from refusal
        # The binding must name THIS invocation: --operation must equal its operation_id (there is no run-id
        # argument; run_id comes only from the binding). A mismatch refuses before any work, like a refusal.
        if type(admitted) is not dict or admitted.get('operation_id') != options.operation:
            raise EntryStop('OWNER_OPERATION_ARGUMENT_MISMATCH')
        binding = admitted
        journal.event('OWNER_OPERATION_ADMITTED', operation=binding)
        if health:
            # Health-only: the turn decision is read and verified exactly before operator objects, chdir, any owner
            # load or spawn; a refusal is REFUSED_BEFORE_RUN with the decision's digest when it was readable.
            decision_raw = read_health_turn_decision_v1(options.health_turn_decision)
            decision_fields['health_turn_decision_sha256'] = sha(decision_raw)
            decision, _ = verify_health_turn_decision_v1(decision_raw, operation=options.operation)
            journal.event('HEALTH_TURN_DECISION_VERIFIED', decision_sha256=sha(decision_raw),
                          authority=decision['authority'], authority_ceiling=decision['authority_ceiling'])
        # Operator objects next: a bad directory or an over-long wait refuses before any owner load.
        operator = OperatorObjectsV1(Path(options.operator_objects), wait_seconds=options.operator_wait_seconds)
        target, producer_root = Path(options.target), Path(options.producer_root)
        scripts = target / 'skills/implementaudit/scripts'
        os.chdir(target)  # claim.discover resolves the worktree from the current directory.
        claim_spec = importlib.util.spec_from_file_location('_native_entry_claim', scripts / 'claim-run-rotation.py')
        claim = importlib.util.module_from_spec(claim_spec)
        claim_spec.loader.exec_module(claim)
        template = load_module('_native_entry_producer_template', producer_root / 'compaction-source-owner-codex-app.py')
        owners = owners_for_scope_v1(options.scope, claim=claim, template=template, target=target,
                                     producer_root=producer_root)
        entry = NativeHealthEntryV1(owners=owners, operator=operator, journal=journal, binding=binding,
                                    controller=options.controller, operation=options.operation,
                                    scope=options.scope,
                                    acknowledge_unadopted_model_turn_authority=acknowledged,
                                    **({'health_turn_decision': decision_raw} if health else {}))
    except BaseException as exc:
        code = exc.code if isinstance(exc, EntryStop) else type(exc).__name__
        journal.event_safely('ENTRY_STOP', code='SETUP_FAILED_BEFORE_RUN', reason=str(code)[:200])
        # Nothing was launched before run(): no worker exists for this driver to observe.
        retirement = {'scope': DRIVER_OBSERVED, 'disposition': 'INCOMPLETE', 'reasons': ['NOTHING_LAUNCHED']}
        # An interrupt (the setup failure itself, or one caught by a best-effort write) is recorded as such.
        interrupted = any(not isinstance(item, Exception) for item in [exc] + setup_interrupts)
        summary, final_failure = None, None
        try:
            summary = journal.close('REFUSED_BEFORE_RUN', reason=str(code)[:200], retirement=retirement,
                                    scope=options.scope, launched=False, receipt_spent=False,
                                    interrupted=interrupted, **decision_fields, **final_identity_v1(binding))
        except BaseException as failure:  # FINAL's own write failed: it never replaces an earlier interrupt.
            final_failure = failure
        # Exactly one re-raise, after FINAL: the first interrupt in execution order (the setup interrupt, then
        # those caught by best-effort writes), else FINAL's own failure.
        ordered = [exc] + setup_interrupts + [final_failure]
        pending = next((item for item in ordered if item is not None and not isinstance(item, Exception)), None)
        if pending is None and final_failure is not None:
            pending = final_failure
        if summary is None:
            raise pending  # Nothing is printed for a FINAL that was not written (pending is set: final_failure).
        try:
            print(json.dumps({'status': 'REFUSED_BEFORE_RUN', 'reason': str(code)[:200], 'launched': False,
                              'receipt_spent': False, 'journal': str(options.journal)}, sort_keys=True))
        except BaseException as printed:  # A stdout failure never replaces a pending interrupt.
            if pending is None:
                raise
            if not isinstance(printed, Exception) and isinstance(pending, Exception):
                pending = printed
        if pending is not None:
            raise pending
        return 2
    summary = entry.run()
    print(json.dumps(summary, sort_keys=True, default=str))
    success = ('COMPLETED_ONE_BOUNDED_ENTRY' if options.scope == SCOPE_FULL
               else HEALTH_ONLY_COMPLETED if health else STAGE_A_ONLY_COMPLETED)
    return 0 if summary['status'] == success else 1


def _refused_before_journal(reason, **fields):
    """m1: nothing launched, no receipt spent, no journal written; said explicitly."""
    print(json.dumps(dict(fields, status='REFUSED_BEFORE_JOURNAL', reason=reason, launched=False,
                          receipt_spent=False, journal_written=False), sort_keys=True))


if __name__ == '__main__':
    raise SystemExit(main())
