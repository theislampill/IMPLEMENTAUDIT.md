#!/usr/bin/env python3
"""Unadmitted exact native usage / configured-headroom input mechanics.

The production resolver intentionally refuses until the existing calibration and
host source owners admit an exact issuer/grant/semantic contract. Caller JSON,
matching hashes, and a callable returning True confer no authority. This module
opens no connection, starts no watcher, calls no model, and owns no publication.

An admitted owner must feed an unbroken, version-pinned stream from its ALREADY
OPEN connection, enforce this gate on EVERY context-changing request/injection,
and exclude other writers to the selected native thread. A completed turn is
required; autonomous in-flight model/tool work cannot be leased. Feed unexpected
records, disconnects, config changes, and grant withdrawal into invalidation.
The gate is an in-process integration obligation, not a lock on a remote server
or protection against another client that bypasses the existing owner.

The health value means headroom against a CONFIGURED usable operational budget
using exact upstream-accounted usage at its cutoff. It is neither measured model
capacity nor the UI's estimated remaining-context percentage. Experimental
rawResponse/completed is pinned to 0.153.4, not claimed as a stable public API.
"""
from __future__ import annotations

import copy
from contextlib import contextmanager
from collections import namedtuple
import re
import threading
import time


class NativeInputError(ValueError):
    """Native input custody, semantics, freshness, or lease is not established."""


class NativeInputOutcomeUnknown(NativeInputError):
    """An issued/uncertain publisher effect needs reconciliation, never blind retry."""


NATIVE_BINARY_SHA256 = '444a3f0008050605cae73cd9b7a2dcac61294062dfaab56dd20430fd6498518b'
HEALTH_SEMANTICS = 'CONFIGURED_OPERATIONAL_HEADROOM_EXACT_USAGE_AT_CUTOFF'
FRESH_CANARY_BINARY_SHA256 = 'b8a11fedf24b2dfb59a70c9e52b030f9a508dcd49cd2dd0d41956f4c785156b8'
FRESH_CANARY_HEALTH_SEMANTICS = 'CONFIGURED_OPERATIONAL_HEADROOM_RAW_USAGE_EMULATED_PROVIDER'
FRESH_CANARY_POLICY_ID = 'R4-FRESH-CANARY-CONFIGURED-HEADROOM-v1'


def fresh_canary_binding_v1(binding):
    return (type(binding) is dict and binding.get('host', {}).get('version') == '0.166.0'
            and binding.get('host', {}).get('binary_sha256') == FRESH_CANARY_BINARY_SHA256
            and binding.get('host', {}).get('model') == 'dg18-emulated-model'
            and binding.get('budget_policy', {}).get('id') == FRESH_CANARY_POLICY_ID)

_SUBJECT_KEYS = {'controller', 'claim_id', 'run_root_identity', 'receipt_token',
                 'state_sha256', 'roadmap_sha256'}
_USAGE_KEYS = {'inputTokens', 'outputTokens', 'totalTokens', 'cachedInputTokens',
               'cacheWriteInputTokens', 'reasoningOutputTokens'}


def _require(condition, reason):
    if not condition:
        raise NativeInputError(reason)


def _integer(value, minimum=0):
    return type(value) is int and minimum <= value <= 2**63 - 1


def _text(value):
    return type(value) is str and 0 < len(value) <= 512 and not any(ord(c) < 32 for c in value)


def _sha(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None


def _native_notification_v1(message):
    _require(type(message) is dict and set(message) in ({'method', 'params'},
        {'method', 'params', 'emittedAtMs'}) and type(message.get('method')) is str
        and type(message.get('params')) is dict, 'UNCERTAIN_STREAM')
    if 'emittedAtMs' in message:
        _require(_integer(message['emittedAtMs']), 'INVALID_NATIVE_EMISSION_METADATA')
    return message['method'], message['params']


def parse_exact_usage_v1(message, thread_id, turn_id, received_at_unix_ms, stream_revision):
    """Parse exact native counters only; parsing never authenticates a producer.

    Arbitrary usageMetadata and all model/tool/reasoning bodies are discarded.
    Receipt time/revision must come from the source-owned live stream; passing a
    retained probe here proves parser compatibility only.
    """
    method, params = _native_notification_v1(message)
    _require(method == 'rawResponse/completed', 'EXACT_RAW_EVENT_REQUIRED')
    _require(type(params) is dict
             and {'threadId', 'turnId', 'responseId', 'usage'} <= set(params)
             and set(params) <= {'threadId', 'turnId', 'responseId', 'usage', 'usageMetadata'},
             'EXACT_EVENT_SHAPE')
    metadata = params.get('usageMetadata')
    _require(metadata is None or type(metadata) is dict, 'EXACT_EVENT_METADATA_SHAPE')
    _require(_text(thread_id) and _text(turn_id)
             and params['threadId'] == thread_id and params['turnId'] == turn_id,
             'FOREIGN_NATIVE_SUBJECT')
    response = params['responseId']
    _require(_text(response) and re.fullmatch(r'resp_[A-Za-z0-9_-]+', response) is not None,
             'RESPONSE_ID_REQUIRED')
    usage = params['usage']
    _require(type(usage) is dict and _USAGE_KEYS - {'cacheWriteInputTokens'} <= set(usage)
             and set(usage) <= _USAGE_KEYS, 'EXACT_USAGE_REQUIRED')
    usage = dict(usage, cacheWriteInputTokens=usage.get('cacheWriteInputTokens', 0))
    _require(all(_integer(value) for value in usage.values())
             and usage['totalTokens'] == usage['inputTokens'] + usage['outputTokens']
             and usage['cachedInputTokens'] <= usage['inputTokens']
             and usage['cacheWriteInputTokens'] <= usage['inputTokens']
             and usage['reasoningOutputTokens'] <= usage['outputTokens'], 'INVALID_EXACT_USAGE')
    _require(_integer(received_at_unix_ms) and _integer(stream_revision, 1), 'INVALID_SOURCE_CUTOFF')
    return {'thread_id': thread_id, 'turn_id': turn_id, 'response_id': response,
            'usage': usage, 'received_at_unix_ms': received_at_unix_ms,
            'stream_revision': stream_revision}


def validate_reported_window_v1(record, binding, exact, cutoff_revision):
    """Reported configured window, not a measurement of physical capacity.

    UI usage counters never replace the raw exact numerator. A conservative
    operational budget may be lower than the host-reported window, never higher.
    Receipt clocks/revision are retained owner observations, not JSON send time.
    """
    _require(type(record) is dict and set(record) == {'schema','thread_id','turn_id',
             'model_context_window','received_at_unix_ms','received_monotonic_ns','stream_revision'}
             and record['schema'] == 'implementaudit.native-reported-window.v1'
             and record['thread_id'] == binding['thread_id'] and record['turn_id'] == binding['turn_id']
             and all(_integer(record[key], 1) for key in ('model_context_window','stream_revision'))
             and all(_integer(record[key]) for key in ('received_at_unix_ms','received_monotonic_ns'))
             and exact['stream_revision'] < record['stream_revision'] <= cutoff_revision
             and exact['received_at_unix_ms'] <= record['received_at_unix_ms']
             and binding['budget_policy']['configured_usable_tokens'] <= record['model_context_window'],
             'CURRENT_REPORTED_WINDOW_REQUIRED_OR_POLICY_EXCEEDS_HOST_REPORT')
    return record


def codex_window_v2(exact_usage, update):
    """Pair parsed raw usage with last, never aggregate. No issuer authority."""
    _require(type(update) is dict and set(update) == {'last','total','modelContextWindow'},
             'NATIVE_CODEX_WINDOW_SHAPE')
    last = update['last']
    _require(type(last) is dict and set(last) == _USAGE_KEYS and last == exact_usage
             and all(_integer(n) for n in last.values())
             and last['cachedInputTokens'] <= last['inputTokens']
             and last['cacheWriteInputTokens'] <= last['inputTokens']
             and last['reasoningOutputTokens'] <= last['outputTokens'], 'NATIVE_CODEX_LAST_MISMATCH')
    window, used = update['modelContextWindow'], last['totalTokens']
    return window, used, reported_headroom_bp_v2(window, used, last['inputTokens'] + last['outputTokens'])


def claude_window_v2(final_usage, control, model):
    """Correlate the final API delta. Read occupancy from the host window accounting."""
    keys = {'input_tokens','cache_creation_input_tokens','cache_read_input_tokens','output_tokens'}
    _require(type(control) is dict and _text(model) and control.get('model') == model
             and _integer(control.get('rawMaxTokens'), 1)
             and control.get('maxTokens') == control['rawMaxTokens'], 'NATIVE_CLAUDE_WINDOW_MISMATCH')
    api = control.get('apiUsage')
    _require(type(api) is dict and set(api) == keys and type(final_usage) is dict
             and all(_integer(api[k]) and _integer(final_usage.get(k))
                     and api[k] == final_usage[k] for k in keys), 'NATIVE_CLAUDE_USAGE_MISMATCH')
    window, used = control['maxTokens'], control.get('totalTokens')
    categories = control.get('categories')
    _require(type(categories) is list, 'NATIVE_CLAUDE_CATEGORIES')
    counts = {}
    for row in categories:
        _require(type(row) is dict and _text(row.get('name')) and row['name'] not in counts
                 and _integer(row.get('tokens')), 'NATIVE_CLAUDE_CATEGORIES')
        counts[row['name']] = row['tokens']
    _require({'System prompt','Messages','Free space','Autocompact buffer'} <= counts.keys()
             and counts.keys() <= {'System prompt','System tools','Messages','Free space','Autocompact buffer'}
             and control.get('isAutoCompactEnabled') is True
             and control.get('autocompactSource') == 'model-default'
             and _integer(control.get('autoCompactThreshold'), 1)
             and control['autoCompactThreshold'] + counts['Autocompact buffer'] == window
             and sum(counts.values()) == window, 'NATIVE_CLAUDE_ACCOUNTING')
    verified = window - counts['Free space'] - counts['Autocompact buffer']
    return window, used, reported_headroom_bp_v2(window, used, verified)


def reported_headroom_bp_v2(window, reported_used, verified_used):
    """Arithmetic only. A producer must separately establish origin and cutoff."""
    _require(_integer(window, 1) and _integer(reported_used) and _integer(verified_used)
             and reported_used == verified_used <= window, 'NATIVE_WINDOW_DISAGREEMENT')
    return ((window - reported_used) * 10000 + window - 1) // window


def configured_headroom_bp_v1(exact_used_tokens, configured_usable_tokens):
    """Ceil remaining basis points so rounding cannot fire the <=2500 arm early."""
    _require(_integer(exact_used_tokens) and _integer(configured_usable_tokens, 1),
             'INVALID_CONFIGURED_BUDGET')
    remaining = max(configured_usable_tokens - exact_used_tokens, 0)
    return (remaining * 10000 + configured_usable_tokens - 1) // configured_usable_tokens


def _validate_binding(binding):
    required = {'issuer', 'grant_sha256', 'producer_sha256', 'semantic_contract_sha256',
                'host', 'budget_policy', 'tokenizer', 'subject', 'source_bytes',
                'source_tokens', 'thread_id', 'turn_id'}
    _require(type(binding) is dict and set(binding) == required, 'INCOMPLETE_OWNER_BINDING')
    _require(_text(binding['issuer']) and _text(binding['thread_id']) and _text(binding['turn_id'])
             and all(_sha(binding[key]) for key in
                     ('grant_sha256', 'producer_sha256', 'semantic_contract_sha256')),
             'INVALID_OWNER_IDENTITIES')
    subject = binding['subject']
    _require(type(subject) is dict and set(subject) == _SUBJECT_KEYS
             and all(_text(value) for value in subject.values())
             and _sha(subject['state_sha256']) and _sha(subject['roadmap_sha256']), 'INVALID_PAIR_SUBJECT')
    host = binding['host']
    _require(type(host) is dict
             and set(host) == {'name', 'version', 'binary_sha256', 'effective_config_sha256', 'model'}
             and host['name'] == 'codex' and ((host['version'] == '0.153.4'
             and host['binary_sha256'] == NATIVE_BINARY_SHA256) or fresh_canary_binding_v1(binding))
             and _sha(host['effective_config_sha256']) and _text(host['model']), 'UNSUPPORTED_HOST_BINDING')
    policy = binding['budget_policy']
    _require(type(policy) is dict
             and set(policy) == {'id', 'configured_usable_tokens', 'maximum_age_ms'}
             and _text(policy['id']) and _integer(policy['configured_usable_tokens'], 1)
             and _integer(policy['maximum_age_ms'], 1) and policy['maximum_age_ms'] <= 30000,
             'INVALID_BUDGET_POLICY')
    tokenizer = binding['tokenizer']
    _require(type(tokenizer) is dict
             and set(tokenizer) == {'name', 'implementation', 'version', 'encoding_sha256'}
             and all(_text(value) for value in tokenizer.values()) and _sha(tokenizer['encoding_sha256'])
             and _integer(binding['source_bytes']) and _integer(binding['source_tokens']),
             'INVALID_MEASURED_SOURCE_BINDING')


class NativeInputState:
    """One native response candidate held by the existing connection owner.

    Constructing this object proves no custody or admission. Only the fixed
    resolver may select it for the production path. A poisoned/consumed candidate
    is never reset: the existing owner must acquire a genuinely newer source
    cutoff and retain its replay census before selecting another candidate.
    """
    def __init__(self, binding):
        _validate_binding(binding)
        self._initialize(binding)

    def _initialize(self, binding):
        self._binding = copy.deepcopy(binding)
        self._gate = threading.RLock()
        # Incoming revocation must never wait for a potentially slow canonical
        # publisher. This lock protects only short state reads/writes; no external
        # callback, filesystem operation, or outgoing send runs while it is held.
        self._signal_lock = threading.RLock()
        self._revision = 0
        self._snapshot = None
        self._received_monotonic_ns = None
        self._last_receipt_monotonic_ns = None
        self._reported_window = None
        self._quiescent = False
        self._problem = None
        self._connected = True
        self._admission_live = True
        self._active_lease = None
        self._consumed = False

    def observe(self, message, *, received_at_unix_ms=None, received_monotonic_ns=None):
        """Consume the actual live callback clocks, never timestamps in JSON.

        The existing owner supplies both clocks before logging or queue delay.
        Omission preserves the original immediate-callback API. Neither form
        authenticates custody or grants admission; source/issuer checks remain.
        """
        wall_now, mono_now = time.time_ns() // 1000000, time.monotonic_ns()
        supplied = received_at_unix_ms is not None or received_monotonic_ns is not None
        wall = received_at_unix_ms if supplied else wall_now
        mono = received_monotonic_ns if supplied else mono_now
        with self._signal_lock:
            self._revision += 1
            try:
                _require(not self._problem and self._connected and not self._consumed,
                         'NATIVE_CANDIDATE_INVALIDATED')
                _require(_integer(wall) and _integer(mono) and wall <= wall_now and mono <= mono_now
                         and (self._last_receipt_monotonic_ns is None or mono >= self._last_receipt_monotonic_ns),
                         'INVALID_OR_REORDERED_LIVE_RECEIPT_CLOCKS')
                self._last_receipt_monotonic_ns = mono
                if type(self) is WindowStateV2:
                    _require(not self._quiescent, 'POST_TERMINAL_NATIVE_TRAFFIC')
                method, params = _native_notification_v1(message)
                thread, turn = self._binding['thread_id'], self._binding['turn_id']
                if method == 'rawResponse/completed':
                    _require(self._snapshot is None, 'DUPLICATE_OR_REPLAYED_RESPONSE')
                    self._snapshot = parse_exact_usage_v1(
                        message, thread, turn, wall, self._revision)
                    self._received_monotonic_ns = mono
                elif method == 'turn/completed':
                    _require(set(params) == {'threadId','turn'} and params.get('threadId') == thread
                             and type(params.get('turn')) is dict and set(params['turn']) <= {'id','status','items','itemsView','startedAt','completedAt','durationMs','error'}
                             and params['turn'].get('error') is None and params['turn'].get('id') == turn
                             and params['turn'].get('status') == 'completed'
                             and self._snapshot is not None and not self._quiescent,
                             'QUIESCENT_TURN_REQUIRED')
                    if type(self) is WindowStateV2:
                        _require(self._reported_window is not None, 'MISSING_PRETERMINAL_WINDOW')
                        self._terminal_receipt = dict(thread=thread, turn=turn, revision=self._revision,
                                                      wall=wall, monotonic_ns=mono)
                    self._quiescent = True
                elif method == 'thread/tokenUsage/updated':
                    _require(set(params) == {'threadId', 'turnId', 'tokenUsage'}
                             and params.get('threadId') == thread and params.get('turnId') == turn
                             and type(params['tokenUsage']) is dict, 'FOREIGN_NATIVE_SUBJECT')
                    usage = params['tokenUsage']
                    _require(set(usage) == {'last','total','modelContextWindow'}
                             and all(type(usage[key]) is dict and _USAGE_KEYS - {'cacheWriteInputTokens'} <= set(usage[key]) <= _USAGE_KEYS
                                     and all(_integer(value) for value in usage[key].values()) for key in ('last','total'))
                             and self._reported_window is None and self._snapshot is not None,
                             'UNKNOWN_DUPLICATE_OR_UNBOUND_WINDOW_EVENT')
                    record = {'schema':'implementaudit.native-reported-window.v1','thread_id':thread,'turn_id':turn,
                              'model_context_window':usage['modelContextWindow'], 'received_at_unix_ms':wall,
                              'received_monotonic_ns':mono,'stream_revision':self._revision}
                    if type(self) is WindowStateV2:
                        self._retain_window(record, usage)
                    else:
                        self._reported_window = validate_reported_window_v1(record, self._binding, self._snapshot, self._revision)
                elif method == 'account/rateLimits/updated':
                    _require(set(params) == {'rateLimits'} and type(params['rateLimits']) is dict
                             and set(params['rateLimits']) <= {'credits', 'individualLimit', 'limitId', 'limitName',
                                 'planType', 'primary', 'secondary', 'rateLimitReachedType', 'spendControlReached'},
                             'UNKNOWN_ACCOUNT_TELEMETRY')
                elif method == 'turn/moderationMetadata':
                    _require(set(params) == {'threadId', 'turnId', 'metadata'}
                             and params['threadId'] == thread and params['turnId'] == turn
                             and type(params['metadata']) is dict, 'FOREIGN_NATIVE_SUBJECT')
                elif method == 'thread/status/changed':
                    _require(set(params) == {'threadId', 'status'} and params.get('threadId') == thread
                             and params.get('status') == {'type': 'idle'} and self._snapshot is not None,
                             'NATIVE_THREAD_NOT_QUIESCENT')
                    # Idle may precede turn/completed in the actual stream. It
                    # is ancillary only; the matching completion still owns
                    # the sole transition to _quiescent.
                else:
                    raise NativeInputError('CONTEXT_CHANGE_OR_UNKNOWN_RECORD')
            except NativeInputError as exc:
                self._problem = str(exc)
                raise

    def invalidate(self, reason):
        with self._signal_lock:
            self._revision += 1
            self._problem = 'OWNER_INVALIDATION:' + str(reason)

    def disconnect(self):
        with self._signal_lock:
            self._connected = False
            self.invalidate('STREAM_DISCONNECTED')

    def withdraw_admission(self):
        with self._signal_lock:
            self._admission_live = False
            self.invalidate('GRANT_WITHDRAWN')

    @contextmanager
    def context_change(self, reason):
        """Existing owner wraps the actual send/injection, not a later notification."""
        with self._gate:
            _require(self._active_lease is None, 'CONTEXT_MUTATION_BLOCKED_BY_LEASE')
            self.invalidate(reason)
            yield

    def _verify(self, subject, source_bytes, source_tokens, *, attempted_lease=False):
        # Caller holds _signal_lock; never call external code from this method.
        _require(not self._problem and self._connected and self._admission_live
                 and (not self._consumed or attempted_lease),
                 'SOURCE_OR_GRANT_INVALIDATED')
        _require(self._snapshot is not None and self._quiescent, 'EXACT_QUIESCENT_CUTOFF_REQUIRED')
        if type(self) is WindowStateV2:
            self._health()
        else:
            validate_reported_window_v1(self._reported_window, self._binding, self._snapshot, self._revision)
        _require(type(subject) is dict and subject == self._binding['subject']
                 and _integer(source_bytes) and source_bytes == self._binding['source_bytes']
                 and _integer(source_tokens) and source_tokens == self._binding['source_tokens'],
                 'CANONICAL_SUBJECT_OR_MEASUREMENT_CHANGED')
        maximum = self._binding['budget_policy']['maximum_age_ms']
        wall_age = time.time_ns() // 1000000 - self._snapshot['received_at_unix_ms']
        mono_age = time.monotonic_ns() - self._received_monotonic_ns
        _require(0 <= wall_age <= maximum and 0 <= mono_age <= maximum * 1000000,
                 'STALE_FUTURE_OR_UNCERTAIN_CUTOFF')


def _resolve_existing_owner_v1(controller=None):
    """Fixed physical existing-claim receiver; its source selection is None by default."""
    import hashlib
    import os
    from pathlib import Path
    import stat
    import sys
    import types
    path = Path(__file__).absolute().with_name('claim-run-rotation.py')
    before = os.lstat(path)
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or getattr(before, 'st_file_attributes', 0) & 0x400:
        raise NativeInputError('NATIVE_CLAIM_RECEIVER_ALIAS')
    with path.open('rb') as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(512 * 1024 + 1)
        after = os.fstat(stream.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns)
    if identity(before) != identity(opened) or identity(opened) != identity(after) or len(raw) != before.st_size or len(raw) > 512 * 1024:
        raise NativeInputError('NATIVE_CLAIM_RECEIVER_CHANGED')
    name = '_native_existing_claim_receiver_' + hashlib.sha256(os.fsencode(path) + b'\0' + raw).hexdigest()
    if name not in sys.modules:
        module = types.ModuleType(name)
        module.__file__ = str(path)
        sys.modules[name] = module
        try:
            exec(compile(raw, str(path), 'exec'), module.__dict__)
        except BaseException:
            sys.modules.pop(name, None)
            raise
    return sys.modules[name]._resolve_native_input_state_v1(sys.modules[__name__], controller)


_EffectCheckpoint = namedtuple('_EffectCheckpoint',
    'source_revision grant_sha256 response_id deadline_unix_ms ordinal')


class _PublisherGuard:
    """Source checkpoints for existing RetainedInputs.verify / update_refs.

    before_effect() returns the expected source revision and grant token for the
    existing publisher's real CAS boundary. This module does NOT add those fields
    to a Git transaction or invent a currentness store. Strict prevention of a
    racing effect requires the actual source owner and publisher to enforce that
    comparison atomically. Without it, after_effect()/finish detect a changed
    source and report UNKNOWN outcome instead of certifying success.
    """
    def __init__(self, lease, subject, source_bytes, source_tokens):
        self._lease = lease
        self._subject = copy.deepcopy(subject)
        self._counts = source_bytes, source_tokens
        self._started = 0
        self._completed = 0
        self._pending = None
        self._unknown = False

    def _unknown_error(self):
        self._unknown = True
        return NativeInputOutcomeUnknown('NATIVE_EFFECT_OUTCOME_UNKNOWN_RECONCILIATION_REQUIRED')

    def _require_known_outcome(self):
        if self._unknown:
            raise self._unknown_error()

    def verify(self):
        """Call after the existing retained-input checks, also before each effect."""
        self._require_known_outcome()
        lease, state = self._lease, self._lease._state
        try:
            cancellation = getattr(state, '_native_cancellation_wait', None)
            if cancellation is not None:
                try:
                    cancellation.check()
                except Exception as exc:
                    raise NativeInputError('NATIVE_SOURCE_CANCELLED_OR_UNAVAILABLE') from exc
            _require(not lease._closed and state._active_lease is lease, 'LEASE_EXPIRED')
            _require(_resolve_existing_owner_v1(self._subject['controller']) is state, 'EXISTING_OWNER_BINDING_CHANGED')
            with state._signal_lock:
                state._verify(self._subject, *self._counts, attempted_lease=lease._attempted)
                _require(state._revision == lease._revision, 'STREAM_CHANGED_AFTER_LEASE')
                if type(state) is WindowStateV2:
                    _require(getattr(state, '_verified_window_interval', None) == lease._interval,
                             'WINDOW_GRANT_CHANGED')
                    recheck_window_v2(state, lease._observation, *lease._interval, lease=lease)
        except NativeInputError as exc:
            if self._started:
                raise self._unknown_error() from exc
            raise

    def ref_guards_v1(self):
        self.verify()
        expected = getattr(self._lease._state, '_native_revision_guards', None)
        if expected is None:
            return {}  # Existing declared mechanics fixtures; never durable admission.
        if type(expected) is not dict or len(expected) != 2 or any(
                type(ref) is not str or type(oid) is not str or re.fullmatch('[0-9a-f]{40}', oid) is None
                for ref, oid in expected.items()):
            raise self._unknown_error()
        controller = self._subject['controller']
        if set(expected) != {'refs/implementaudit/rotation-input-sources/' + controller,
                             'refs/implementaudit/rotation-input-grants/' + controller}:
            raise self._unknown_error()
        return dict(expected)

    def before_effect(self):
        """Immediately before the actual existing publisher commit/CAS checkpoint."""
        self._require_known_outcome()
        if self._pending is not None:
            raise self._unknown_error()
        self.verify()
        self._started += 1
        state = self._lease._state
        deadline = state._snapshot['received_at_unix_ms'] + state._binding['budget_policy']['maximum_age_ms']
        if type(state) is WindowStateV2:
            deadline = min(deadline, self._lease._interval[1])
        self._pending = _EffectCheckpoint(
            self._lease._revision, state._binding['grant_sha256'],
            state._snapshot['response_id'], deadline, self._started)
        return self._pending

    def after_effect(self, checkpoint):
        """Immediately after the attempted effect; a race cannot become success."""
        try:
            self._require_known_outcome()
            _require(self._pending is not None and checkpoint is self._pending,
                     'EFFECT_CHECKPOINT_MISMATCH')
            self.verify()
        except NativeInputError as exc:
            raise self._unknown_error() from exc
        self._pending = None
        self._completed += 1

    def _finish(self):
        # Recheck even if the publisher forgot or swallowed after_effect.
        self.verify()
        _require(self._started > 0 and self._pending is None
                 and self._started == self._completed, 'PUBLISHER_CHECKPOINT_MISSING')


class _RotationInputLease:
    def __init__(self, state):
        self._state = state
        self._revision = state._revision
        self._closed = False
        self._attempted = False
        self._observation = copy.deepcopy(state._binding)
        if type(state) is WindowStateV2:
            self._observation.update(terminal_receipt=copy.deepcopy(state._terminal_receipt),
                                     first_mono_ns=state._received_monotonic_ns)
        self._observation.update(
            exact_usage=copy.deepcopy(state._snapshot),
            reported_window=copy.deepcopy(state._reported_window), cutoff_revision=self._revision,
            context_health_bp=state._health() if type(state) is WindowStateV2 else configured_headroom_bp_v1(
                state._snapshot['usage']['totalTokens'],
                state._binding['budget_policy']['configured_usable_tokens']),
            health_semantics=WINDOW_SEMANTICS_V2 if type(state) is WindowStateV2 else (FRESH_CANARY_HEALTH_SEMANTICS if fresh_canary_binding_v1(state._binding) else HEALTH_SEMANTICS),
            authority_ceiling='INPUT_ONLY_NO_CURRENTNESS_OR_PUBLICATION_AUTHORITY')

    @property
    def observation(self):
        return copy.deepcopy(self._observation)

    def admit(self, current_subject, measured_source_bytes, measured_source_tokens, publish):
        """Call publish(observation, guard) under the outgoing mutation gate.

        publish receives an immutable-by-copy observation, not effect authority.
        The publisher must call guard.before_effect() immediately before each
        actual commit/CAS checkpoint and guard.after_effect(token) immediately
        afterward. Incoming signals use a separate short lock and remain visible.
        The publisher still owns actual source-CAS integration and canonical pair
        checks. Once entered, any callback exception is conservatively UNKNOWN:
        an exception class cannot prove that uninstrumented effects did not run.
        Unknown is sticky even if a callback restores an owner or checkpoint.
        There is no claim of remote or cross-store atomicity here.
        """
        state = self._state
        with state._gate:
            _require(not self._closed and not self._attempted and state._active_lease is self,
                     'LEASE_EXPIRED_OR_ALREADY_ATTEMPTED')
            guard = _PublisherGuard(self, current_subject, measured_source_bytes, measured_source_tokens)
            guard.verify()
            _require(callable(publish), 'EXISTING_PUBLISHER_REQUIRED')
            self._attempted = True
            with state._signal_lock:
                state._consumed = True
            try:
                result = publish(self.observation, guard)
            except BaseException as exc:
                raise guard._unknown_error() from exc
            try:
                guard._finish()
            except NativeInputError as exc:
                raise guard._unknown_error() from exc
            return result


@contextmanager
def rotation_input_lease_v1(subject, measured_source_bytes, measured_source_tokens):
    """Production entry: fails closed until an existing native owner is selected."""
    state = _resolve_existing_owner_v1(subject.get('controller') if type(subject) is dict else None)
    _require(type(state) in (NativeInputState, WindowStateV2), 'EXISTING_OWNER_CAPABILITY_REQUIRED')
    with state._gate:
        with state._signal_lock:
            state._verify(subject, measured_source_bytes, measured_source_tokens)
            _require(state._active_lease is None, 'NATIVE_INPUT_LEASE_ALREADY_HELD')
            lease = _RotationInputLease(state)
            if type(state) is WindowStateV2:
                interval = getattr(state, '_verified_window_interval', None)
                _require(type(interval) is tuple and len(interval) == 2, 'UNVERIFIED_WINDOW_INTERVAL')
                recheck_window_v2(state, lease._observation, *interval)
                lease._interval = interval
            state._active_lease = lease
    try:
        yield lease
    finally:
        with state._gate:
            lease._closed = True
            state._active_lease = None

def claude_turn_window_v2(frames, session, model, request_id):
    return _claude_turn_v2(frames, session, model, request_id, prefix=False)


def _claude_turn_v2(frames, session, model, request_id, *, prefix):
    """Validate one ordered turn segment. Stream custody and freshness are external."""
    keys = ('input_tokens','cache_creation_input_tokens','cache_read_input_tokens','output_tokens')
    def check(value):
        _require(value, 'NATIVE_CLAUDE_TURN_SEQUENCE')
    def usage(v):
        check(type(v) is dict and all(_integer(v.get(k)) for k in keys))
        return {k:v[k] for k in keys}
    check(all(_text(v) for v in (session, model, request_id)))
    names, blocks = {}, set()
    echoed, current_tools = set(), set()
    pending, tools, calls, seen = set(), set(), [], set()
    active = final = stop = terminal = decision = None
    total = dict.fromkeys(keys,0)
    started = user = False
    for x in frames:
        check(type(x) is dict and decision is None)
        kind = x.get('type')
        if terminal is not None:
            check(kind == 'control_response')
            reply = x.get('response')
            check(type(reply) is dict and reply.get('request_id') == request_id
                  and reply.get('subtype') == 'success')
            decision = claude_window_v2(final, reply.get('response'), model)
            check(decision[0] == info['contextWindow'])
            continue
        check(x.get('session_id') == session and x.get('parent_tool_use_id') is None)
        uid = x.get('uuid')
        check(_text(uid) and uid not in seen)
        seen.add(uid)
        if not started:
            check(kind == 'system' and x.get('subtype') == 'init' and x.get('model') == model)
            started = True
        elif kind == 'system':
            check(x.get('subtype') == 'thinking_tokens' or
                  (x.get('subtype') == 'status' and x.get('status') == 'requesting'
                   and active is None and stop != 'end_turn'))
        elif kind == 'user':
            if not user:
                check(not calls and x.get('isReplay') is True)
                user = True
                continue
            msg = x.get('message')
            check(type(msg) is dict and type(msg.get('content')) is list and msg['content'])
            for item in msg['content']:
                check(type(item) is dict and item.get('type') == 'tool_result'
                      and _text(item.get('tool_use_id')) and item['tool_use_id'] in pending)
                check(item['tool_use_id'] in echoed)
                pending.remove(item['tool_use_id'])
        elif kind == 'stream_event':
            event = x.get('event')
            check(user and type(event) is dict)
            op, mid = event.get('type'), x.get('api_message_id')
            if op == 'message_start':
                msg = event.get('message')
                check(not pending and active is None and stop != 'end_turn' and _text(mid)
                      and mid not in calls and type(msg) is dict and msg.get('id') == mid
                      and msg.get('model') == model)
                active, final, stop = mid, None, None
                index = 0
                current_tools.clear()
                calls.append(mid)
                continue
            check(active is not None and mid == active)
            if op == 'message_delta':
                check(not blocks and index > 0)
                check(final is None and type(event.get('delta')) is dict)
                stop = event['delta'].get('stop_reason')
                check(stop in ('tool_use','end_turn') and bool(current_tools) == (stop == 'tool_use')
                      and echoed == tools)
                final = usage(event.get('usage'))
                for k in keys:
                    total[k] += final[k]
            elif op == 'message_stop':
                check(final is not None)
                active = None
            else:
                check(final is None and op in ('content_block_start','content_block_delta','content_block_stop'))
                idx = event.get('index')
                check(_integer(idx))
                if op != 'content_block_start':
                    check(idx in blocks)
                    if op == 'content_block_stop':
                        blocks.remove(idx)
                else:
                    check(idx == index)
                    index += 1
                    blocks.add(idx)
                    block = event.get('content_block')
                    check(type(block) is dict and block.get('type') in ('thinking','text','tool_use','redacted_thinking'))
                    if block['type'] == 'tool_use':
                        tid = block.get('id')
                        check(_text(tid) and tid not in tools)
                        check(_text(block.get('name')))
                        names[tid] = block['name']
                        current_tools.add(tid)
                        tools.add(tid)
                        pending.add(tid)
        elif kind == 'assistant':
            msg = x.get('message')
            check(active is not None and type(msg) is dict and msg.get('id') == active and msg.get('model') == model)
            check(type(msg.get('content')) is list and msg['content'])
            for item in msg['content']:
                check(type(item) is dict)
                if item.get('type') == 'tool_use':
                    tid = item.get('id')
                    check(_text(tid) and tid in current_tools and tid not in echoed)
                    check(names[tid] == item.get('name'))
                    echoed.add(tid)
        elif kind == 'result':
            check(active is None and stop == 'end_turn' and not pending and x.get('is_error') is False
                  and x.get('subtype') == 'success' and usage(x.get('usage')) == total)
            check(x.get('begun_message_ids') == calls and x.get('terminal_reason') == 'completed'
                  and x.get('stop_reason') == stop and _integer(x.get('queued_turn_count'))
                  and x['queued_turn_count'] == 0)
            per_model = x.get('model_usage_since_last_result')
            check(type(per_model) is dict and set(per_model) == {model})
            info = per_model[model]
            check(type(info) is dict and info.get('canonicalModel') == model
                  and info.get('provider') == 'firstParty' and _integer(info.get('contextWindow'),1))
            for k, projected in zip(keys, ('inputTokens','cacheCreationInputTokens','cacheReadInputTokens','outputTokens')):
                check(_integer(info.get(projected)) and info[projected] == total[k])
            terminal = uid
        else:
            check(kind == 'rate_limit_event')
    if prefix:
        check(terminal is not None and decision is None)
        return
    check(decision is not None)
    return dict(measurement=decision, message_ids=calls, tool_ids=sorted(tools),
                terminal=terminal, request_id=request_id, session=session, model=model)

def claude_command_window_v2(frames, user, control, model):
    """Check the producer's outbound commands against the complete turn stream."""
    def check(ok):
        _require(ok, 'NATIVE_CLAUDE_COMMAND_CORRELATION')
    check(type(user) is dict and user.get('type') == 'user' and user.get('parent_tool_use_id') is None)
    uid, session = user.get('uuid'), user.get('session_id')
    check(_text(uid) and _text(session) and type(user.get('message')) is dict
          and user['message'].get('role') == 'user' and _text(user['message'].get('content')))
    check(type(control) is dict and control.get('type') == 'control_request'
          and control.get('request') == {'subtype':'get_context_usage'})
    rid = control.get('request_id')
    check(_text(rid) and rid != uid and len(frames) >= 7 and all(type(x) is dict for x in frames))
    lifecycle = [x for x in frames if x.get('type') == 'command_lifecycle']
    check(lifecycle == [frames[0],frames[1],frames[-2]]
          and [x.get('state') for x in lifecycle] == ['queued','started','completed']
          and all(x.get('command_uuid') == uid and x.get('session_id') == session for x in lifecycle))
    check(all(_text(x.get('uuid')) for x in frames[:-1])
          and len({x['uuid'] for x in frames[:-1]}) == len(frames)-1)
    echo = [x for x in frames if x.get('isReplay') is True]
    check(len(echo) == 1 and echo[0].get('uuid') == uid and echo[0].get('message') == user['message'])
    check([x for x in frames if x.get('type') == 'result'] == [frames[-3]]
          and [x for x in frames if x.get('type') == 'control_response'] == [frames[-1]]
          and type(frames[-1].get('response')) is dict and frames[-1]['response'].get('request_id') == rid)
    return dict(claude_turn_window_v2(frames[2:-2]+frames[-1:],session,model,rid),command_id=uid)

def verify_window_cutoff_v2(*, first_wall_ms, first_mono_ns, reply_wall_ms, reply_mono_ns,
                            cutoff_revision, current_revision, maximum_age_ms,
                            grant_start_ms, grant_end_ms):
    """Age starts at final exact usage, never at the later window reply or lease."""
    now_wall, now_mono = time.time_ns() // 1000000, time.monotonic_ns()
    _require(all(_integer(n) for n in (first_wall_ms, first_mono_ns, reply_wall_ms,
             reply_mono_ns, grant_start_ms, grant_end_ms))
             and _integer(cutoff_revision, 1) and _integer(current_revision, 1)
             and current_revision == cutoff_revision
             and _integer(maximum_age_ms, 1) and maximum_age_ms <= 30000
             and grant_start_ms <= first_wall_ms <= reply_wall_ms <= now_wall <= grant_end_ms
             and first_mono_ns <= reply_mono_ns <= now_mono
             and now_wall - first_wall_ms <= maximum_age_ms
             and now_mono - first_mono_ns <= maximum_age_ms * 1000000,
             'NATIVE_WINDOW_INVALID_OR_STALE_CUTOFF')

_CLAUDE_INTERVAL_LOCK = threading.Lock()


class ClaudeCommandIntervalV2:
    """One exchange on an already-owned process. No launch, grant, lease or publication."""
    def __init__(self, process, binding):
        import io
        import subprocess
        self._binding = copy.deepcopy(binding)
        validate_window_shape_v2(self._binding)
        _require(self._binding['channel'] == 'protected-stream-json'
                 and type(process) is subprocess.Popen and process.poll() is None
                 and type(process.stdin) is io.FileIO and type(process.stdout) is io.FileIO
                 and process.stdin.writable() and process.stdout.readable(), 'CLAUDE_OWNER_PIPES_REQUIRED')
        with _CLAUDE_INTERVAL_LOCK:
            _require(not hasattr(process, '_implementaudit_command_spent'), 'CLAUDE_PROCESS_ALREADY_OWNED')
            process._implementaudit_command_spent = True
        self.process = process
        self._pipes = process.stdin, process.stdout
        self._stream = WindowStreamV2(process.stdout)
        self._lock, self._cancelled = threading.Lock(), threading.Event()
        self._spent = False
        self._observation = self._request = self._writer = None
        self._stream.start()

    def revoke(self):
        self._cancelled.set()
        self._stream.revoke()

    def confirm_stopped(self, deadline):
        # The entitled process owner performs termination, never this input reader.
        self.revoke()
        _require(self.process.poll() is not None, 'CLAUDE_PROCESS_CONTAINMENT_REQUIRED')
        for worker in (self._writer, self._stream):
            if worker is not None:
                worker.join(max(0, deadline - time.monotonic()))
                _require(not worker.is_alive(), 'CLAUDE_WORKER_CONTAINMENT_REQUIRED')
        _require(all(pipe.closed for pipe in self._pipes), 'CLAUDE_PIPE_CONTAINMENT_REQUIRED')

    def _current(self):
        p = self.process
        _require(not self._cancelled.is_set() and p.poll() is None
                 and p.stdin is self._pipes[0] and p.stdout is self._pipes[1]
                 and not p.stdin.closed and not p.stdout.closed, 'CLAUDE_INTERVAL_LOST')

    def _write(self, message, deadline):
        import json
        raw = json.dumps(message, ensure_ascii=False, allow_nan=False).encode('utf8') + b'\n'
        _require(len(raw) <= 4194304, 'CLAUDE_COMMAND_SIZE')
        done = threading.Event()
        def send():
            try:
                self._current()
                if time.monotonic() < deadline and self._pipes[0].write(raw) == len(raw):
                    done.set()
            except Exception:
                self.revoke()
        self._writer = threading.Thread(target=send, daemon=True)
        self._writer.start()
        self._writer.join(max(0, deadline - time.monotonic()))
        _require(done.is_set() and not self._writer.is_alive() and time.monotonic() < deadline,
                 'CLAUDE_DELIVERY_UNKNOWN')
        self._current()

    def _query(self, frames, revision, deadline):
        import uuid
        user = self._user
        lifecycle = [f for f in frames if f.get('type') == 'command_lifecycle']
        _require(self._request is None and len(frames) >= 6
                 and lifecycle == [frames[0], frames[1], frames[-1]]
                 and [f.get('state') for f in lifecycle] == ['queued', 'started', 'completed']
                 and all(f.get('command_uuid') == user['uuid'] and f.get('session_id') == user['session_id']
                         for f in lifecycle)
                 and all(_text(f.get('uuid')) for f in frames)
                 and len({f['uuid'] for f in frames}) == len(frames)
                 and [f for f in frames if f.get('type') == 'result'] == [frames[-2]]
                 and [(f.get('uuid'), f.get('message')) for f in frames if f.get('isReplay') is True]
                     == [(user['uuid'], user['message'])], 'CLAUDE_COMMAND_COMPLETION_MISMATCH')
        rid = str(uuid.uuid4())
        _require(rid != user['uuid'], 'CLAUDE_REQUEST_COLLISION')
        _claude_turn_v2(frames[2:-1], user['session_id'], self._binding['host']['model'], rid, prefix=True)
        self._stream.verify(revision)
        self._request = dict(type='control_request', request_id=rid,
                             request=dict(subtype='get_context_usage'))
        self._write(self._request, deadline)
        return self._request

    def measure(self, text, deadline):
        import math
        with self._lock:
            _require(not self._spent, 'CLAUDE_INTERVAL_SPENT')
            self._spent = True
        try:
            self._current()
            _require(_text(text) and type(deadline) in (float,int) and math.isfinite(deadline)
                     and time.monotonic() < deadline, 'CLAUDE_COMMAND_INVALID')
            self._user = dict(type='user', uuid=self._binding['turn_id'], session_id=self._binding['thread_id'],
                              parent_tool_use_id=None, message=dict(role='user', content=text))
            _require(not self._stream.wait_change(0, 0), 'CLAUDE_UNEXPECTED_INGRESS')
            self._write(self._user, deadline)
            self._observation = self._stream.receive_claude(self._user, None, self._binding, deadline, owner=self)
            return self.verify()
        except BaseException:
            self.revoke()
            raise

    def verify(self):
        try:
            self._current()
            o = self._observation
            _require(o is not None, 'CLAUDE_NO_OBSERVATION')
            i = o['claude_interval']
            age = self._binding['budget_policy']['maximum_age_ms']
            _require(i['reply_wall_ms'] <= time.time_ns() // 1000000 <= i['first_wall_ms'] + age
                     and i['reply_mono_ns'] <= time.monotonic_ns() <= i['first_mono_ns'] + age * 1000000,
                     'CLAUDE_INTERVAL_EXPIRED')
            self._stream.verify(o['cutoff_revision'])
            return copy.deepcopy(o)
        except BaseException:
            self.revoke()
            raise


class WindowStreamV2(threading.Thread):
    """Single reader of the owner's dedicated unbuffered pipe. Never issues grants."""
    def __init__(self, pipe):
        super().__init__(daemon=True)
        from collections import deque
        self._pipe = pipe
        self._pending = deque()
        self._condition = threading.Condition()
        self._ingress = False
        self._consumer = None
        self._revision = self._queued_bytes = 0
        self._partial = self._revoked = self._closed = False

    def run(self):
        import os
        fragment = bytearray()
        try:
            while True:
                chunk = os.read(self._pipe.fileno(), 65536)
                self._ingress = True
                if not chunk:
                    return
                wall, mono = time.time_ns(), time.monotonic_ns()
                with self._condition:
                    for line in chunk.splitlines(keepends=True):
                        if not fragment:
                            origin = wall, mono
                        fragment.extend(line)
                        if len(fragment) > 4194304 or len(self._pending) >= 8192 or self._queued_bytes + len(fragment) > 16777216:
                            self._revoked = True
                            return
                        if line.endswith(b'\n'):
                            self._revision += 1
                            self._pending.append((self._revision, *origin, bytes(fragment), wall, mono))
                            self._queued_bytes += len(fragment)
                            fragment.clear()
                    self._partial = bool(fragment)
                    self._ingress = False
                    self._condition.notify_all()
        finally:
            with self._condition:
                self._closed = True
                self._condition.notify_all()

    def take(self, timeout):
        with self._condition:
            if self._consumer is None:
                self._consumer = threading.current_thread()
            if self._consumer is not threading.current_thread():
                self.revoke()
                raise NativeInputError('NATIVE_WINDOW_CONSUMER_CHANGED')
            self._condition.wait_for(lambda: self._pending or self._closed or self._revoked, timeout)
            _require(self._pending and not self._revoked, 'NATIVE_WINDOW_STREAM_UNAVAILABLE')
            row = self._pending.popleft()
            self._queued_bytes -= len(row[3])
            return row

    def receive_claude(self, user, request, binding, deadline, *, owner=None):
        """Consume one owner-command interval. No authority to issue a lease or grant."""
        import json
        import math
        def unique(pairs):
            result = dict(pairs)
            _require(len(result) == len(pairs), 'NATIVE_WINDOW_DUPLICATE_FIELD')
            return result
        def invalid(_):
            raise NativeInputError('NATIVE_WINDOW_NONFINITE')
        frames, first, total, prior = [], None, 0, None
        try:
            user, request, binding = copy.deepcopy((user, request, binding))
            validate_window_shape_v2(binding)
            _require(binding['channel'] == 'protected-stream-json'
                     and type(deadline) in (float, int) and math.isfinite(deadline),
                     'NATIVE_WINDOW_INVALID_INTERVAL')
            while True:
                remaining = deadline - time.monotonic()
                _require(remaining > 0, 'NATIVE_WINDOW_INTERVAL_EXPIRED')
                row = self.take(remaining)
                total += len(row[3])
                _require(len(frames) < 8192 and total <= 16777216
                         and (prior is None or (row[0] == prior[0]+1 and row[1] >= prior[4]
                              and row[2] >= prior[5]))
                         and row[1] <= row[4] and row[2] <= row[5], 'NATIVE_WINDOW_INVALID_INTERVAL')
                prior = row
                frame = json.loads(row[3].decode('utf8'), object_pairs_hook=unique, parse_constant=invalid)
                _require(type(frame) is dict, 'NATIVE_WINDOW_INVALID_FRAME')
                frames.append(frame)
                if frame.get('type') == 'stream_event' and frame['event']['type'] == 'message_delta':
                    first = row
                if owner is not None and frame.get('type') == 'command_lifecycle' and frame.get('state') == 'completed':
                    _require(type(owner) is ClaudeCommandIntervalV2 and owner._stream is self
                             and request is None, 'CLAUDE_COMMAND_OWNER_MISMATCH')
                    request = owner._query(frames, row[0], deadline)
                if frame.get('type') == 'control_response':
                    break
            _require(first is not None, 'NATIVE_WINDOW_NO_FINAL_USAGE')
            projection = project_claude_window_v2(frames, user, request, binding)
            interval = dict(first_wall_ms=first[1]//1000000, first_mono_ns=first[2], first_revision=first[0],
                            reply_wall_ms=row[4]//1000000, reply_mono_ns=row[5], reply_revision=row[0])
            observation = dict(copy.deepcopy(binding), claude_projection=projection, claude_interval=interval,
                               cutoff_revision=row[0], context_health_bp=projection['health_bp'],
                               health_semantics=WINDOW_SEMANTICS_V2,
                               authority_ceiling='INPUT_ONLY_NO_CURRENTNESS_OR_PUBLICATION_AUTHORITY')
            _require(time.monotonic() < deadline, 'NATIVE_WINDOW_INTERVAL_EXPIRED')
            self.verify(row[0])
            maximum = binding['budget_policy']['maximum_age_ms'] * 1000000
            wall, mono = time.time_ns(), time.monotonic_ns()
            _require(row[4] <= wall <= first[1] + maximum
                     and row[5] <= mono <= first[2] + maximum,
                     'NATIVE_WINDOW_STALE_RECEIPT')
            return observation
        except BaseException:
            self.revoke()
            raise

    def _changed(self, revision):
        return (self._ingress or self._closed or self._revoked or self._partial or self._revision != revision)

    def wait_change(self, revision, timeout):
        with self._condition:
            return self._condition.wait_for(lambda: self._changed(revision), timeout)

    def verify(self, revision):
        with self._condition:
            _require(_integer(revision,1) and not self._pending and not self._changed(revision)
                     and self.is_alive(), 'NATIVE_WINDOW_STREAM_CHANGED')

    def revoke(self):
        with self._condition:
            self._revoked = True
            self._condition.notify_all()


def validate_window_shape_v2(binding):
    """Structural checks only. Never supplies a grant or selects the installed host."""
    required = {'issuer', 'grant_sha256', 'producer_sha256', 'semantic_contract_sha256',
                'host', 'budget_policy', 'tokenizer', 'subject', 'source_bytes',
                'source_tokens', 'thread_id', 'turn_id', 'activation_sha256', 'channel'}
    _require(type(binding) is dict and set(binding) == required, 'INCOMPLETE_OWNER_BINDING')
    _require(_text(binding['issuer']) and _text(binding['thread_id']) and _text(binding['turn_id'])
             and all(_sha(binding[key]) for key in
                     ('activation_sha256', 'grant_sha256', 'producer_sha256', 'semantic_contract_sha256')),
             'INVALID_OWNER_IDENTITIES')
    subject = binding['subject']
    _require(type(subject) is dict and set(subject) == _SUBJECT_KEYS
             and all(_text(value) for value in subject.values())
             and _sha(subject['state_sha256']) and _sha(subject['roadmap_sha256']), 'INVALID_PAIR_SUBJECT')
    prefix = 'refs/implementaudit/continuity-receipts/' + subject['controller'] + '/'
    _require(re.fullmatch(re.escape(prefix) + r'G[0-9A-F]{4}@[0-9a-f]{40}', subject['receipt_token'])
             and re.fullmatch(r'[0-9a-f]{32}', subject['claim_id']), 'INVALID_RECEIPT_BINDING')
    host = binding['host']
    _require(type(host) is dict
             and set(host) == {'name', 'version', 'binary_sha256', 'effective_config_sha256', 'model'}
             and (host['name'], binding['channel']) in (('codex', 'app-server'), ('claude', 'protected-stream-json'))
             and _sha(host['binary_sha256']) and host['binary_sha256'] != FRESH_CANARY_BINARY_SHA256
             and _sha(host['effective_config_sha256']) and _text(host['model'])
             and host['model'] != 'dg18-emulated-model' and _text(host['version'])
             and re.fullmatch(r'[0-9]+[.][0-9]+[.][0-9]+', host['version']), 'INVALID_NATIVE_WINDOW_HOST')
    policy = binding['budget_policy']
    _require(type(policy) is dict and set(policy) == {'id', 'maximum_age_ms'}
             and policy['id'] == 'R2-NATIVE-REMAINING-WINDOW'
             and _integer(policy['maximum_age_ms'], 1) and policy['maximum_age_ms'] <= 30000,
             'INVALID_NATIVE_WINDOW_POLICY')
    tokenizer = binding['tokenizer']
    _require(type(tokenizer) is dict
             and set(tokenizer) == {'name', 'implementation', 'version', 'encoding_sha256'}
             and all(_text(value) for value in tokenizer.values()) and _sha(tokenizer['encoding_sha256'])
             and _integer(binding['source_bytes']) and _integer(binding['source_tokens']),
             'INVALID_MEASURED_SOURCE_BINDING')



WINDOW_SEMANTICS_V2 = 'NATIVE_REMAINING_WINDOW_EXACT_AT_CUTOFF_R2'


class WindowStateV2(NativeInputState):
    """Prospective measurement state. The production resolver still excludes it."""
    def __init__(self, binding):
        validate_window_shape_v2(binding)
        _require(binding['host']['name'] == 'codex', 'CODEX_STREAM_REQUIRED')
        self._initialize(binding)

    def _retain_window(self, record, usage):
        window, used, bp = codex_window_v2(self._snapshot['usage'], usage)
        self._reported_window = dict(record, schema='implementaudit.native-reported-window.v2',
                                     last=copy.deepcopy(usage['last']), reported_used=used)
        self._health()

    def _health(self):
        r, b, x = self._reported_window, self._binding, self._snapshot
        _require(type(r) is dict and x and r['thread_id'] == b['thread_id']
                 and r['turn_id'] == b['turn_id'] and r['schema'] == 'implementaudit.native-reported-window.v2'
                 and x['stream_revision'] < r['stream_revision'] <= self._revision
                 and x['received_at_unix_ms'] <= r['received_at_unix_ms']
                 and self._received_monotonic_ns <= r['received_monotonic_ns']
                 and r['last'] == x['usage'], 'MISSING_OR_CHANGED_NATIVE_WINDOW')
        return reported_headroom_bp_v2(r['model_context_window'], r['reported_used'], x['usage']['totalTokens'])

def verify_frozen_codex_window_v2(observation, binding, prepared_ms):
    """Recompute only. The receiver must authenticate binding and preparation separately."""
    validate_window_shape_v2(binding)
    o = observation
    error = 'FROZEN_NATIVE_WINDOW_MISMATCH'
    _require(binding['channel'] == 'app-server' and type(o) is dict and _integer(prepared_ms)
             and set(o) == set(binding) | {'exact_usage','reported_window','cutoff_revision',
                 'context_health_bp','health_semantics','authority_ceiling','terminal_receipt','first_mono_ns'}
             and all(o[k] == v for k,v in binding.items())
             and o['authority_ceiling'] == 'INPUT_ONLY_NO_CURRENTNESS_OR_PUBLICATION_AUTHORITY'
             and o['health_semantics'] == WINDOW_SEMANTICS_V2, error)
    validate_window_shape_v2({k:o[k] for k in binding})
    x,r,t = o['exact_usage'],o['reported_window'],o['terminal_receipt']
    _require(type(x) is dict and set(x) == {'thread_id','turn_id','response_id','usage',
             'received_at_unix_ms','stream_revision'} and type(r) is dict and set(r) == {
             'thread_id','turn_id','model_context_window','last','reported_used','received_at_unix_ms',
             'received_monotonic_ns','stream_revision','schema'} and type(t) is dict and
             set(t) == {'thread','turn','revision','wall','monotonic_ns'}, error)
    thread, turn = binding['thread_id'],binding['turn_id']
    event = dict(method='rawResponse/completed',params=dict(threadId=thread,turnId=turn,
                 responseId=x['response_id'],usage=x['usage']))
    _require(parse_exact_usage_v1(event,thread,turn,x['received_at_unix_ms'],x['stream_revision']) == x
             and r['schema'] == 'implementaudit.native-reported-window.v2'
             and t['thread'] == r['thread_id'] == thread and t['turn'] == r['turn_id'] == turn
             and type(r['last']) is dict and all(_integer(v) for v in r['last'].values())
             and r['last'] == x['usage'], error)
    _require(all(_integer(v) for v in (o['first_mono_ns'],o['context_health_bp'],o['cutoff_revision'],
             r['received_at_unix_ms'],r['received_monotonic_ns'],r['stream_revision'],
             t['revision'],t['wall'],t['monotonic_ns']))
             and x['stream_revision'] < r['stream_revision'] < t['revision'] == o['cutoff_revision']
             and x['received_at_unix_ms'] <= r['received_at_unix_ms'] <= t['wall'] <= prepared_ms
             and o['first_mono_ns'] <= r['received_monotonic_ns'] <= t['monotonic_ns'], error)
    maximum = binding['budget_policy']['maximum_age_ms']
    bp = reported_headroom_bp_v2(r['model_context_window'],r['reported_used'],x['usage']['totalTokens'])
    _require(prepared_ms - x['received_at_unix_ms'] <= maximum
             and t['monotonic_ns'] - o['first_mono_ns'] <= maximum * 1000000
             and o['context_health_bp'] == bp, error)
    return bp

_CLAUDE_WINDOW_FIELDS = {'model','maxTokens','rawMaxTokens','totalTokens','categories',
                         'autoCompactThreshold','isAutoCompactEnabled','autocompactSource','apiUsage'}


def project_claude_window_v2(frames, user, request, binding):
    """Reduce the owned command interval to accounting data. No message bodies retained."""
    validate_window_shape_v2(binding)
    z = claude_command_window_v2(frames, user, request, binding['host']['model'])
    native = frames[-1]['response']['response']
    control = {k:copy.deepcopy(native[k]) for k in _CLAUDE_WINDOW_FIELDS}
    control['categories'] = [dict(name=row['name'],tokens=row['tokens']) for row in native['categories']]
    last = next(row['event']['usage'] for row in reversed(frames)
                if row.get('type') == 'stream_event' and row['event']['type'] == 'message_delta')
    result = dict(session=z['session'],command_id=z['command_id'],request_id=z['request_id'],
                  terminal=z['terminal'],model=z['model'],last_call=z['message_ids'][-1],
                  final_api={k:last[k] for k in native['apiUsage']},control=control,
                  window=z['measurement'][0],health_bp=z['measurement'][2])
    read_claude_window_v2(result,binding)
    return result


def read_claude_window_v2(value,binding):
    """Verify a projection inside a separately authenticated source envelope."""
    validate_window_shape_v2(binding)
    v = value
    error = 'FROZEN_CLAUDE_WINDOW_MISMATCH'
    _require(binding['channel'] == 'protected-stream-json' and type(v) is dict and
             set(v) == {'session','command_id','request_id','terminal','model','last_call',
                        'final_api','control','window','health_bp'}
             and v['session'] == binding['thread_id'] and v['command_id'] == binding['turn_id']
             and v['model'] == binding['host']['model']
             and all(_text(v[k]) for k in ('request_id','last_call','terminal'))
             and v['command_id'] not in (v['request_id'], v['terminal'])
             and type(v['control']) is dict and set(v['control']) == _CLAUDE_WINDOW_FIELDS
             and type(v['final_api']) is dict and type(v['control']['apiUsage']) is dict
             and v['final_api'].keys() == v['control']['apiUsage'].keys()
             and _integer(v['window'],1) and _integer(v['health_bp']),error)
    result = claude_window_v2(v['final_api'],v['control'],v['model'])
    _require((v['window'],v['health_bp']) == (result[0],result[2])
             and all(set(row) == {'name','tokens'} for row in v['control']['categories']),error)
    return result


def recheck_window_v2(state, observation, grant_start, grant_end, *, lease=None):
    """Under the owner signal lock. Caller must independently authenticate state and grant."""
    _require(type(state) is WindowStateV2 and _integer(grant_start) and _integer(grant_end)
             and grant_start < grant_end <= grant_start + 30000, 'INVALID_WINDOW_GRANT_INTERVAL')
    b = state._binding
    if lease is not None:
        _require(type(lease) is _RotationInputLease and state._active_lease is lease
                 and lease._state is state and not lease._closed and lease._revision == state._revision
                 and lease._observation == observation, 'WINDOW_LEASE_DIVERGED')
    state._verify(b['subject'], b['source_bytes'], b['source_tokens'],
                  attempted_lease=lease is not None and lease._attempted)
    _require(observation == _RotationInputLease(state).observation, 'WINDOW_LEASE_DIVERGED')
    bp = verify_frozen_codex_window_v2(observation, b, time.time_ns() // 1000000)
    terminal = observation['terminal_receipt']
    verify_window_cutoff_v2(first_wall_ms=observation['exact_usage']['received_at_unix_ms'],
        first_mono_ns=observation['first_mono_ns'], reply_wall_ms=terminal['wall'],
        reply_mono_ns=terminal['monotonic_ns'], cutoff_revision=observation['cutoff_revision'],
        current_revision=state._revision, maximum_age_ms=b['budget_policy']['maximum_age_ms'],
        grant_start_ms=grant_start, grant_end_ms=grant_end)
    return bp
