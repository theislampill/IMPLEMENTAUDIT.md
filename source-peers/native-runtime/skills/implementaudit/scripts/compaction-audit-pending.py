"""Existing owner generic nonprotected projection. Historical private selectors are excluded."""
from __future__ import annotations
import argparse
import contextlib
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import threading
import time
def _checkpoint_load_identity_v1(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _checkpoint_load_cross_api_identity_v1(info):
    # Same qualified path/descriptor distinction as the public shell capture.
    # Preserve ctime in each same-API comparison; never erase a mutation check.
    if (os.name == 'nt' and sys.platform == 'win32'
            and sys.implementation.name == 'cpython'
            and sys.version_info[:3] == (3, 12, 10)):
        birthtime = getattr(info, 'st_birthtime_ns', None)
        attributes = getattr(info, 'st_file_attributes', None)
        if type(birthtime) is not int or type(attributes) is not int:
            raise ImportError('Windows load identity metadata is unavailable')
        return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
                info.st_size, info.st_mtime_ns, birthtime, attributes)
    return _checkpoint_load_identity_v1(info)


def _checkpoint_load_capture_unchanged_v1(before, opened, after, current):
    return (_checkpoint_load_identity_v1(before) == _checkpoint_load_identity_v1(current)
            and _checkpoint_load_identity_v1(opened) == _checkpoint_load_identity_v1(after)
            and _checkpoint_load_cross_api_identity_v1(before)
                == _checkpoint_load_cross_api_identity_v1(opened)
                == _checkpoint_load_cross_api_identity_v1(after)
                == _checkpoint_load_cross_api_identity_v1(current))


# Bind the load snapshot to the actual executing module code, before any owner
# read. A newly sampled disk hash alone must never relabel an older instance.
def _capture_checkpoint_load_identity_v1(executing_code):
    path = Path(__file__).absolute()
    before = os.lstat(path)
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or getattr(before, 'st_file_attributes', 0) & 0x400):
        raise ImportError('executing CAP code has no ordinary physical source')
    flags = (os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
             | getattr(os, 'O_NONBLOCK', 0))
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        opened = os.fstat(stream.fileno())
        if _checkpoint_load_cross_api_identity_v1(opened) != _checkpoint_load_cross_api_identity_v1(before):
            raise ImportError('executing CAP code source changed before load binding')
        raw = stream.read(512 * 1024 + 1)
        after = os.fstat(stream.fileno())
    current = os.lstat(path)
    if (not _checkpoint_load_capture_unchanged_v1(before, opened, after, current) or len(raw) != before.st_size
            or len(raw) > 512 * 1024):
        raise ImportError('executing CAP code source changed during load binding')
    compiled = compile(raw, executing_code.co_filename, 'exec', dont_inherit=True,
                       optimize=sys.flags.optimize)
    if compiled != executing_code:
        raise ImportError('executing CAP code differs from the physical load snapshot')
    return (str(path), len(raw), hashlib.sha256(raw).hexdigest())


_CAP_LOAD_IDENTITY_V1 = _capture_checkpoint_load_identity_v1(sys._getframe().f_code)

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('_pending_h0_owner', HERE / 'host-session-binding.py')
CORE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CORE)
_observation_spec = importlib.util.spec_from_file_location('_compaction_result_observation', HERE / 'compaction-result-observation.py')
OBSERVATION = importlib.util.module_from_spec(_observation_spec)
_observation_spec.loader.exec_module(OBSERVATION)
SCHEMA = 'implementaudit.compaction-audit-pending.v1'
MAX_SOURCE = 8 * 1024 * 1024
MAX_ROWS = 4096
MAX_STATE = 8 * 1024 * 1024
CEILING = {'authority': 'NONE', 'canonical_currentness': False, 'recovery_authority': False, 'epoch_authority': False, 'effect_authority': False, 'independent_children': 'UNCHANGED', 'actual_child_result_consumer': 'UNQUALIFIED', 'same_failed_scope_retry': 'CONDITIONAL_UNQUALIFIED'}

class Refusal(ValueError):
    pass

def custody_refusal(reason):
    raise Refusal('HOST_CUSTODY_UNAVAILABLE: ' + reason)
CORE.fail = custody_refusal

def require(ok, reason):
    if not ok:
        raise Refusal(reason)

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()

def digest(value):
    return hashlib.sha256(value).hexdigest()

def text(value):
    require(isinstance(value, str) and 0 < len(value) <= 1024 and all((ord(char) >= 32 for char in value)), 'INVALID_TEXT')
    return value

def unique(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, 'DUPLICATE_JSON_KEY')
        value[key] = item
    return value

def decode(raw):
    return json.loads(raw, object_pairs_hook=unique)

def physical(path, *, directory=False):
    path = Path(path)
    require(path.is_absolute() and path.absolute() == path.resolve(strict=True), 'SOURCE_PATH_ALIAS')
    for member in (path, *path.parents):
        info = member.lstat()
        require(not member.is_symlink() and (not getattr(info, 'st_file_attributes', 0) & 1024), 'SOURCE_REPARSE')
    info = path.stat()
    require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'SOURCE_FILE_KIND')
    return path

def _scan_source_unheld(path, prefix=None, native_cli_version=None, *, require_c02_terminal=False):
    """Check a finite source using one bounded record, not an in-memory transcript.

    The total work ceiling is the existing observation source-window budget.
    MAX_SOURCE remains the per-record limit; MAX_ROWS bounds retained boundary
    descriptors rather than unrelated transcript rows. No input is truncated.
    Embedded ordinals in the 0.155 profile are not physical line numbers.
    Nothing is published until framing, prefix and physical checks all pass.
    """
    path = physical(path)
    before = path.stat()
    require(0 < before.st_size <= OBSERVATION.MAX_TOTAL * OBSERVATION.MAX_RECORDS, 'SOURCE_TOTAL_BYTE_BOUND')
    if prefix is not None:
        require(type(prefix['prefix_bytes']) is int and 0 < prefix['prefix_bytes'] <= before.st_size, 'SOURCE_PREFIX_OR_PHYSICAL_ID_CHANGED')
    full_hash = hashlib.sha256()
    prefix_hash = hashlib.sha256()
    offset = 0
    number = 0
    summaries = []
    group = []
    retained = 0
    meta = None
    meta_sha = None
    version = None
    stamp = lambda info: (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    with path.open('rb') as stream:
        require(stamp(os.fstat(stream.fileno())) == stamp(before), 'SOURCE_CHANGED_DURING_READ')
        while True:
            wire = stream.readline(MAX_SOURCE + 1)
            if not wire:
                break
            require(len(wire) <= MAX_SOURCE, 'SOURCE_RECORD_BYTE_BOUND')
            require(offset + len(wire) <= before.st_size, 'SOURCE_CHANGED_DURING_READ')
            require(wire.endswith(b'\n') and b'\r' not in wire and (b'\x00' not in wire), 'SOURCE_PARTIAL_OR_UNSUPPORTED_WIRE')
            full_hash.update(wire)
            if prefix is not None and offset < prefix['prefix_bytes']:
                prefix_hash.update(wire[:min(len(wire), prefix['prefix_bytes'] - offset)])
            try:
                row = decode(wire)
            except RecursionError as exc:
                raise Refusal('SOURCE_JSON_DEPTH_BOUND') from exc
            require(isinstance(row, dict) and set(row) in ({'timestamp', 'ordinal', 'type', 'payload'}, {'timestamp', 'ordinal', 'type', 'payload', 'metadata'}) and (type(row.get('ordinal')) is int) and (row['ordinal'] >= 0) and isinstance(row.get('type'), str) and isinstance(row.get('payload'), dict), 'SOURCE_ROW_SHAPE')
            text(row['timestamp'])
            if number == 0:
                require(row['type'] == 'session_meta' and 'metadata' not in row, 'SOURCE_SESSION_META')
                meta = row['payload']
                meta_sha = digest(wire)
                version = meta.get('cli_version')
                require(version in ('0.153.4', '0.155.0-alpha.16') or (native_cli_version is not None and version == native_cli_version), 'SOURCE_SESSION_META')
            require(version != '0.153.4' or row['ordinal'] == number, 'SOURCE_ROW_SHAPE')
            descriptor = {'ordinal': row['ordinal'], 'offset': offset, 'bytes': len(wire), 'sha256': digest(wire)}
            if version == '0.155.0-alpha.16' or version == native_cli_version:
                descriptor.update(physical_line=number + 1, timestamp=row['timestamp'])
            kind = row['type']
            payload = row['payload']
            canonical_marker = kind == 'compacted' or (kind == 'event_msg' and payload.get('type') == 'context_compacted')
            corroborating = kind == 'response_item' and payload.get('type') in ('compaction', 'compaction_summary', 'context_compaction')
            if canonical_marker or corroborating:
                require('metadata' not in row, 'CLIENT_AUTHORED_COMPACT_MARKER')
                retained += 1
                require(retained <= MAX_ROWS, 'SOURCE_BOUNDARY_SUMMARY_BOUND')
                group.append({**descriptor, 'kind': kind, 'canonical': canonical_marker})
            elif group and (kind == 'turn_context' or (kind == 'event_msg' and payload.get('type') == 'task_started')):
                require('metadata' not in row and isinstance(payload.get('turn_id'), str) and payload['turn_id'], 'RESUME_IDENTITY_UNAVAILABLE')
                retained += 1
                require(retained <= MAX_ROWS, 'SOURCE_BOUNDARY_SUMMARY_BOUND')
                summaries.append({'markers': group, 'resume': descriptor, 'resume_turn': text(payload['turn_id'])})
                group = []
            offset += len(wire)
            number += 1
        opened = os.fstat(stream.fileno())
    after = physical(path).stat()
    require(stamp(before) == stamp(opened) == stamp(after) and offset == before.st_size, 'SOURCE_CHANGED_DURING_READ')
    identity = {'device': before.st_dev, 'inode': before.st_ino}
    if prefix is not None:
        require(identity == prefix['physical'] and meta_sha == prefix['session_meta_sha256'] and (prefix_hash.hexdigest() == prefix['prefix_sha256']), 'SOURCE_PREFIX_OR_PHYSICAL_ID_CHANGED')
    result = {'bytes': offset, 'sha256': full_hash.hexdigest(), 'physical': identity, 'metadata': meta, 'metadata_sha256': meta_sha, 'summaries': summaries, 'unresumed_marker': bool(group)}
    if require_c02_terminal:
        # Narrow positive: an actual last native task_complete record, not an
        # empty selected list or inferred absence from endpoints. Full framing,
        # physical, prefix and ordinal checks above still cover every byte.
        require((version == '0.153.4' or version == native_cli_version == '0.166.0') and not group and number > 1 and
            row['type'] == 'event_msg' and row['payload'].get('type') == 'task_complete' and
            'metadata' not in row and type(row['payload'].get('turn_id')) is str and row['payload']['turn_id'],
            'C02_POSITIVE_CURRENT_TERMINAL_SOURCE_FENCE_REQUIRED')
        result['c02_terminal_fence'] = {**descriptor, 'turn_id': row['payload']['turn_id'],
            'session_id': meta.get('session_id'), 'source_bytes': offset,
            'source_sha256': result['sha256'], 'physical': identity}
    return result

def source_identity(source):
    return {key: source[key] for key in ('path', 'task_id', 'session_id', 'session_meta_sha256', 'physical', 'sessions_root')}

def source_registration(request, session):
    selected = _nonprotected_registration_selection(request, session)
    require(selected is not None, 'NONPROTECTED_SELECTED_ROOT_REQUIRED')
    return _nonprotected_source_registration(request, session, selected)

def state_path(store, session):
    return store / 'compaction-audits-v1' / CORE.session_key(session) / 'pending.json'

def blank(session):
    return {'schema': SCHEMA, 'session_id': session, 'revision': 0, 'source': None, 'source_problem': None, 'signals': 0, 'unresolved_signal_version': 0, 'observations': {}, 'assignments': {}, 'active_child': None, 'native_producer_runtime_equivalence': 'UNVERIFIED'}

def _pending_state_bytes(path):
    """Capture one safe bounded state file; only genuine absence returns None."""
    try:
        existing = path
        while True:
            try:
                before = existing.lstat()
                break
            except FileNotFoundError:
                parent = existing.parent
                require(parent != existing, 'PENDING_STATE_PATH')
                existing = parent
        if existing != path:
            CORE.safe_existing_directory(str(existing), 'compaction audit pending ancestor')
            return None
        CORE.safe_existing_directory(str(path.parent), 'compaction audit pending parent')
        require(not CORE.unsafe_file(before), 'PENDING_STATE_FILE_KIND')
        require(0 <= before.st_size <= MAX_STATE, 'PENDING_STATE_BYTE_BOUND')
        stamp = lambda info: (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
                              info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
        with os.fdopen(os.open(path, flags), 'rb') as stream:
            opened = os.fstat(stream.fileno())
            require(stamp(before) == stamp(opened), 'PENDING_STATE_CHANGED_DURING_READ')
            raw = stream.read(MAX_STATE + 1)
            after = os.fstat(stream.fileno())
        require(stamp(before) == stamp(after) == stamp(path.lstat())
                and len(raw) == before.st_size and len(raw) <= MAX_STATE,
                'PENDING_STATE_CHANGED_DURING_READ')
        CORE.safe_existing_directory(str(path.parent), 'compaction audit pending parent')
        return raw
    except OSError as exc:
        raise Refusal('PENDING_STATE_UNREADABLE') from exc


def load(store, session):
    raw = _pending_state_bytes(state_path(store, session))
    if raw is None:
        return blank(session)
    def finite_number(token):
        value = float(token)
        require(math.isfinite(value), 'PENDING_STATE_JSON_NUMBER')
        return value
    try:
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                           parse_float=finite_number,
                           parse_constant=lambda _: require(False, 'PENDING_STATE_JSON_CONSTANT'))
    except Refusal:
        raise
    except (ValueError, RecursionError) as exc:
        raise Refusal('PENDING_STATE_JSON') from exc
    require(isinstance(value, dict), 'PENDING_STATE_SHAPE')
    require(set(blank(session)) <= set(value) <= set(blank(session)) | {'current_assignment', 'successor_stage', 'successor_assignment', 'dg18_maintenance'} and value['schema'] == SCHEMA and (value['session_id'] == session) and (type(value['revision']) is int) and isinstance(value['observations'], dict) and isinstance(value['assignments'], dict), 'PENDING_STATE_SHAPE')
    if 'dg18_maintenance' in value:
        _validate_dg18_maintenance_v1(value['dg18_maintenance'])
    for item in value['observations'].values():
        require(isinstance(item, dict) and type(item.get('version')) is int and item['version'] > 0
                and type(item.get('consumed_version')) is int
                and 0 <= item['consumed_version'] <= item['version'],
                'PENDING_OBSERVATION_COUNTERS')
    require(all(type(value[key]) is int and value[key] >= 0
                for key in ('revision', 'signals', 'unresolved_signal_version')),
            'PENDING_STATE_COUNTERS')
    return value

def save(store, state):
    successor = {**state, 'revision': state['revision'] + 1}
    try:
        # Bound the exact format emitted by the existing atomic JSON owner,
        # after the revision change. Every successful write must be reloadable.
        persisted = (json.dumps(successor, ensure_ascii=False, indent=2,
                                sort_keys=True, allow_nan=False) + '\n').encode('utf-8')
    except (ValueError, RecursionError) as exc:
        raise Refusal('PENDING_STATE_JSON') from exc
    require(len(persisted) < MAX_STATE, 'PENDING_STATE_BYTE_BOUND')
    path = state_path(store, state['session_id'])
    CORE.atomic_json(path, successor)
    state['revision'] = successor['revision']
    if os.name != 'nt':
        descriptor = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

def attribution(store, session, owner=None):
    CORE.load_owner(store, owner)
    _, value = CORE.load_state(store, 'codex', session)
    binding = CORE.current_record(value, require_active=True)
    CORE.require_external_store(store, binding)
    return binding

def add_observation(state, identifier, kind, proof, version=1):
    prior = state['observations'].get(identifier)
    consumed = prior['consumed_version'] if prior else 0
    state['observations'][identifier] = {'id': identifier, 'kind': kind, 'version': version, 'consumed_version': consumed, 'proof': proof}

def refresh(state):
    source = state['source']
    if source is None:
        state['source_problem'] = 'NO_REGISTERED_TRANSCRIPT; bounded audit still required for a signal'
        return
    try:
        observed = scan_source(source['path'], source)
        meta = observed['metadata']
        require(meta.get('id') == source['task_id'] and meta.get('session_id') == state['session_id'], 'SOURCE_SESSION_CHANGED')
        staged = []
        for summary in observed['summaries']:
            proof = {'source': source_identity(source), **summary, 'native_producer_runtime_equivalence': 'UNVERIFIED'}
            identifier = 'boundary-' + digest(canonical(proof))
            completed = sum((item['canonical'] for item in summary['markers'])) == 1
            staged.append((identifier, 'COMPLETED_RESUMED_BOUNDARY' if completed else 'AMBIGUOUS_MARKER_GROUP', proof))
        for identifier, kind, proof in staged:
            add_observation(state, identifier, kind, proof)
        state['source_problem'] = 'COMPACTION_MARKER_WITHOUT_PROVED_RESUME' if observed['unresumed_marker'] else None
        source['prefix_bytes'] = observed['bytes']
        source['prefix_sha256'] = observed['sha256']
    except (Refusal, OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        state['source_problem'] = str(exc)

def outstanding(state):
    return [{'id': item['id'], 'version': item['version'], 'kind': item['kind']} for item in state['observations'].values() if item['version'] > item['consumed_version']]

def scope_owners(state, identifier):
    consumed = state['observations'][identifier]['consumed_version']
    owners = [child for child, assignment in state['assignments'].items() if any((item['id'] == identifier and item['version'] > consumed for item in assignment['scope']))]
    require(len(owners) <= 1, 'CONFLICTING_SCOPE_OWNERS')
    return owners

def available_scope(state):
    pending = outstanding(state)
    has_claim = any((scope_owners(state, item['id']) for item in pending))
    return [item for item in pending if not scope_owners(state, item['id']) and (item['kind'] == 'COMPLETED_RESUMED_BOUNDARY' or not has_claim)]

def decision(state):
    pending = outstanding(state)
    available = available_scope(state)
    assigned = [{**item, 'child_id': scope_owners(state, item['id'])[0]} for item in pending if scope_owners(state, item['id'])]
    active = sorted({item['child_id'] for item in assigned})
    return {'schema': 'implementaudit.compaction-audit-decision.v1', **CEILING, 'decision': 'AUDIT_STATE_REQUIRED' if available else 'WAIT_EXISTING_AUDIT' if pending else 'NO_PENDING_AUDIT', 'audit_state_required': bool(pending), 'state_dependent_decisions_held': bool(pending), 'pending': pending, 'available_scope': available, 'assigned_scope': assigned, 'active_child': active[0] if len(active) == 1 else None, 'active_children': active, 'source_problem': state['source_problem'], 'signal_observations': state['signals'], 'native_lifecycle': 'NOT_CLAIMED', 'native_producer_runtime_equivalence': 'UNVERIFIED'}

def record_signal(store, session, event):
    """Called by the real compact hook before any continuity prerequisite."""
    store = Path(store).absolute()
    binding = attribution(store, session)
    with CORE.writer_lock(store):
        state = load(store, session)
        refresh(state)
        state['signals'] += 1
        state['unresolved_signal_version'] += 1
        identifier = 'unresolved-signal-' + CORE.session_key(session)
        add_observation(state, identifier, 'UNRESOLVED_SIGNAL', {'host_session_id': session, 'signal': 'SessionStart/source=compact', 'hook_source_sha256': digest((HERE / 'codex-compact-interlock.py').read_bytes()), 'binding_generation': binding['binding_generation'], 'logical_occurrence_count': None, 'completion': 'UNRESOLVED', 'resume': 'UNRESOLVED', 'delivery_count_is_not_occurrence_identity': True}, state['unresolved_signal_version'])
        save(store, state)
        return decision(state)

def code_identity():
    pins = nonprotected_code_identity()
    owner = OBSERVATION._nonprotected_source_owner(pins)
    require(owner.selected_source_pin_v1() is not None and
        owner.selected_source_profile_v1() == owner.FRESH_CANARY_PROFILE,
        'NONPROTECTED_PROJECTION_REQUIRES_SELECTED_SOURCE')
    # Logical reservation/cutoff only. Actual native result joins still require
    # their existing independent prepared-obligation and evidence contracts.
    return pins

def prepare_obligation(store, state, assignment, *, _dg18_audit=None):
    scope = [item for item in outstanding(state) if scope_owners(state, item['id']) == [assignment['child_id']]]
    if 'scope' not in assignment.get('reservation_request', {}):
        scope += available_scope(state)
    require(scope, 'NO_OBSERVABLE_OWNED_SCOPE')
    _dg18_require_unheld_scope_v1(_dg18_maintenance_held_scope_v1(store, state), scope,
                                audit=_dg18_audit, assignment=assignment)
    claims = {item['id']: item for item in assignment['scope']}
    claims.update({item['id']: item for item in scope})
    assignment['scope'] = list(claims.values())
    observation = {'child_id': assignment['child_id'], 'scope': scope, 'code': assignment['code'], 'source_cutoff': state['source'], 'source_problem': state['source_problem'], 'revision': state['revision']}
    identifier = digest(canonical(observation))
    source = assignment['observation_source']
    obligation = {'schema': 'implementaudit.compaction-obligation.v1', 'parent_identity': source['parent_identity'], 'actual_child_identity': source['actual_child_identity'], 'selected_child': 'audit-state', 'observation_id': identifier, 'covered_boundary_versions': scope, 'observation_source_cutoff': observation['source_cutoff'], 'code_and_skill_pins': assignment['code'], 'bounded_purpose': assignment['bounded_purpose'], 'authority_ceiling': 'NONE'}
    path = state_path(store, state['session_id']).parent / 'obligations' / (digest(canonical(obligation)) + '.json')
    if path.exists():
        require(CORE.read_json(path, 'immutable compaction obligation') == obligation, 'OBLIGATION_CONFLICT')
    else:
        CORE.atomic_json(path, obligation)
    raw = path.read_bytes()
    pin = {'path': str(path), 'bytes': len(raw), 'sha256': digest(raw)}
    assignment.setdefault('prepared', {})[identifier] = {'observation': observation, 'obligation': obligation, 'obligation_pin': pin, 'authorization': None, 'exchange': None}
    return {'obligation': obligation, 'obligation_pin': pin, 'obligation_digest': pin['sha256'], **CEILING}

def boundary_release_subject(store, session, owner, request):
    """Read-only release input for a fresh general assignment, never migration."""
    require(isinstance(request, dict) and set(request) == {'child_id', 'return_digest', 'acceptance', 'child_terminal'}, 'BOUNDARY_RELEASE_SUBJECT_SHAPE')
    path = state_path(store, session)
    before = path.read_bytes()
    state = load(store, session)
    child = text(request['child_id'])
    assignment = state['assignments'].get(child)
    require(assignment is not None and assignment['code'] == _assignment_code_identity(assignment) and (assignment.get('observation_source', {}).get('profile_id') in OBSERVATION.BOUNDARY_PROFILES) and ('scope' in assignment.get('reservation_request', {})) and (assignment['join'] is None), 'BOUNDARY_RELEASE_FRESH_ASSIGNMENT_REQUIRED')
    source = _rebind_selected_assignment(assignment, session, child)
    require(source == assignment['observation_source'], 'BOUNDARY_RELEASE_SOURCE_CHANGED')
    result = assignment['return']
    require(result is not None and result['status'] == 'SUCCEEDED' and (result['return_digest'] == request['return_digest']), 'BOUNDARY_RELEASE_RESULT_ABSENT')
    identifier = result['observation_id']
    require(identifier not in assignment.get('hold_failures', {}) and identifier not in assignment.get('hold_refusals', {}), 'BOUNDARY_RELEASE_HOLD_REFUSED')
    prepared = assignment['prepared'][identifier]
    actual = OBSERVATION.actual_result(source, prepared, result['evidence'], store, session, owner, selected_audit_state_pin(), prior_context=prior_history_context(assignment, identifier))
    require(result == {'child_id': child, **actual, **CEILING}, 'BOUNDARY_RELEASE_RESULT_CHANGED')
    accepted = OBSERVATION.acceptance(source, prepared, actual, request['acceptance'])
    require(assignment.get('accepted') == accepted and assignment.get('logical_join') is not None, 'BOUNDARY_RELEASE_ACCEPTANCE_CHANGED')
    policy = OBSERVATION.fixed_policy(assignment['code'], source['profile_id'])
    require(assignment['policy'] == policy, 'ASSIGNMENT_POLICY_CHANGED')
    root = path.parent / policy['descriptor']['custody_namespace'] / policy['policy_digest']

    def refuse_write(*_):
        raise Refusal('BOUNDARY_RELEASE_CANDIDATE_NOT_ACQUIRED')
    candidate, candidate_pin = OBSERVATION.acquire_candidate(source, prepared, actual, accepted, policy, root, refuse_write)
    require(candidate_pin == assignment['logical_join']['acquisition']['candidate'], 'BOUNDARY_RELEASE_CANDIDATE_CHANGED')
    profile = OBSERVATION.production_profile(policy, root)
    require(profile['qualification_record_bound'] is True, 'BOUNDARY_RELEASE_Q_ABSENT')
    issuer = policy['descriptor']['authenticating_source_owner']
    raw, _ = OBSERVATION.artifact(issuer['module_pin'], maximum=OBSERVATION.MAX_SOURCE_OWNER_BYTES)
    if source['profile_id'] in OBSERVATION.SOURCE_PROFILES:
        import types
        module = types.ModuleType('_boundary_release_source_owner')
        module.__file__ = issuer['module_pin']['path']
        exec(compile(raw, module.__file__, 'exec', dont_inherit=True), module.__dict__)
    else:
        spec = importlib.util.spec_from_file_location('_boundary_release_source_owner', issuer['module_pin']['path'])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        require(digest(Path(issuer['module_pin']['path']).read_bytes()) == digest(raw), 'SOURCE_OWNER_MODULE_PIN_CHANGED')
    require(callable(getattr(module, 'host_binding', None)) and callable(getattr(module, 'release_subject', None)), 'BOUNDARY_RELEASE_OWNER_FUNCTIONS_ABSENT')
    binding = module.host_binding(OBSERVATION, source, policy)
    subject = module.release_subject(OBSERVATION, source, prepared, actual, accepted, candidate_pin, profile['Q'], request['child_terminal'], policy=policy)
    require(OBSERVATION.production_profile(policy, root) == profile, 'BOUNDARY_RELEASE_QUALIFICATION_CHANGED_DURING_READ')
    OBSERVATION.artifact(candidate_pin)
    require(assignment['code'] == _assignment_code_identity(assignment) and OBSERVATION.fixed_policy(assignment['code'], source['profile_id']) == policy, 'BOUNDARY_RELEASE_POLICY_CHANGED_DURING_READ')
    require(path.read_bytes() == before, 'BOUNDARY_RELEASE_STATE_CHANGED_DURING_READ')
    return {'status': 'SOURCE_BOUND_RELEASE_SUBJECT_READY', 'subject': subject, 'host_binding': binding, 'candidate': candidate_pin, 'Q': profile['Q'], 'pending_consumed': False, 'host_producer_authenticated': False, **CEILING}

def selected_audit_state_pin():
    path = HERE.parent.parent / 'audit-state' / 'SKILL.md'
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': digest(raw)}

def hold_checked(store, state, assignment, observation_id, operation):
    """Retain proved early USE and, separately, stable material refusals."""
    require(observation_id not in assignment.get('hold_failures', {}), 'HOLD_EPISODE_PREVIOUSLY_DISQUALIFIED')
    require(observation_id not in assignment.get('hold_refusals', {}), 'HOLD_EPISODE_PREVIOUSLY_REFUSED')
    try:
        return operation()
    except ValueError as exc:
        if str(exc) == 'HOLD_EARLY_SAME_EPISODE_USE':
            bucket = 'hold_failures'
        elif isinstance(exc, OBSERVATION.HoldObservationRefusal):
            bucket = 'hold_refusals'
        else:
            raise
        refusal = {'reason': str(exc), 'observation_id': observation_id, 'authority': 'NONE'}
        if isinstance(exc, OBSERVATION.HoldObservationRefusal):
            refusal['evidence'] = exc.evidence
        assignment.setdefault(bucket, {})[observation_id] = refusal
        save(store, state)
        raise

def prior_history_context(assignment, observation_id):
    """Read-only candidates from this assignment; runtime revalidates every one."""
    observed = assignment.get('observations', {})
    require(type(observed) is dict and len(observed) <= OBSERVATION.MAX_RECORDS, 'HOLD_PRIOR_CONTEXT_BOUND')
    current = assignment['prepared'][observation_id]['observation']
    require(type(current['revision']) is int, 'HOLD_PRIOR_OBSERVATION_ORDER')
    for bucket, reason in (('hold_failures', 'HOLD_PRIOR_EPISODE_PREVIOUSLY_DISQUALIFIED'), ('hold_refusals', 'HOLD_PRIOR_EPISODE_PREVIOUSLY_REFUSED')):
        for identifier in assignment.get(bucket, {}):
            if identifier == observation_id:
                continue
            prior = assignment.get('prepared', {}).get(identifier)
            require(prior is not None and isinstance(prior.get('observation'), dict) and (type(prior['observation'].get('revision')) is int) and (digest(canonical(prior['observation'])) == identifier), 'HOLD_PRIOR_REFUSAL_SCOPE_UNKNOWN')
            require(prior['observation']['revision'] >= current['revision'], reason)
    candidates = {}
    for identifier, observation in observed.items():
        require(isinstance(observation, dict) and type(observation.get('revision')) is int, 'HOLD_PRIOR_OBSERVATION_SHAPE')
        if identifier == observation_id or observation['revision'] >= current['revision']:
            continue
        prior = assignment.get('prepared', {}).get(identifier)
        require(prior is not None and prior.get('observation') == observation, 'HOLD_PRIOR_UNBOUND_OBSERVATION')
        require(identifier not in assignment.get('hold_failures', {}), 'HOLD_PRIOR_EPISODE_PREVIOUSLY_DISQUALIFIED')
        require(identifier not in assignment.get('hold_refusals', {}), 'HOLD_PRIOR_EPISODE_PREVIOUSLY_REFUSED')
        candidates[identifier] = prior
    return candidates

def operate(store, session, owner, action, request):
    store = Path(store).absolute()
    if action in ('maintenance-open-d-audit', 'maintenance-release-d', 'maintenance-read-d-audit'):
        require(request is None, 'MAINTENANCE_AUDIT_IS_OWNER_DERIVED')
        context = _dg18_selected_owner_context_v1()
        require(context[:3] == (store, session, text(owner)), 'MAINTENANCE_FIXED_OWNER_MISMATCH')
        if action == 'maintenance-read-d-audit':
            return read_selected_dg18_d_audit_v1()
        return advance_selected_dg18_d_audit_v1('AUDIT_READY' if action == 'maintenance-open-d-audit' else 'RELEASED')
    if action in ('maintenance-record-rotation', 'maintenance-receive-rotation'):
        require(request is None, 'MAINTENANCE_RECEIVING_IS_OWNER_DERIVED')
        context = _dg18_selected_owner_context_v1()
        require(context[:3] == (store, session, text(owner)), 'MAINTENANCE_FIXED_OWNER_MISMATCH')
        return receive_selected_dg18_rotation_v1('ROTATED' if action == 'maintenance-record-rotation' else 'RECEIVED')
    if action == 'maintenance-post-d-preflight':
        require(request is None, 'MAINTENANCE_INTENT_ONLY')
        return read_selected_dg18_post_d_preflight_v1(store, session, text(owner))
    if action in ('maintenance-arm', 'maintenance-advance', 'maintenance-stop', 'maintenance-status'):
        return operate_dg18_maintenance_v1(store, session, text(owner), action, request)
    if action == 'read-retained-checkpoints':
        require(request is None, 'CHECKPOINT_READ_IS_NONOBSERVING')
        return read_retained_native_checkpoints_v1(store, session, text(owner))
    if action == 'capture-checkpoint':
        require(type(request) is dict and set(request) == {'checkpoint'}, 'CHECKPOINT_INTENT_ONLY')
        selected = OBSERVATION._nonprotected_source_owner(nonprotected_code_identity())._np_selection()
        require(selected['pending_owner'] == {'store': str(store), 'session_id': session, 'owner_id': text(owner)},
                'CHECKPOINT_FIXED_OWNER_MISMATCH')
        return capture_selected_native_checkpoint_v1(request['checkpoint'])
    attribution(store, session, text(owner))
    if action == 'status':
        require(request is None, 'STATUS_IS_NONOBSERVING')
        return decision(load(store, session))
    if action == 'release-subject':
        return boundary_release_subject(store, session, owner, request)
    if action == 'release-subject-current':
        raise Refusal('NONPROTECTED_PROJECTION_OPERATION_UNSUPPORTED')
    with CORE.writer_lock(store), contextlib.ExitStack() as maintenance_reads:
        state = load(store, session)
        if action == 'register-source':
            source = source_registration(request, session)
            require(state['source'] is None or source_identity(state['source']) == source_identity(source), 'REGISTERED_SOURCE_REPLACEMENT_REFUSED')
            if state['source'] is not None:
                old = state['source']
                scan_source(source['path'], old)
                if 'resume_observation_relations' in old:
                    source['resume_observation_relations'] = old['resume_observation_relations']
            state['source'] = source
            refresh(state)
            save(store, state)
            return {'status': 'SOURCE_REGISTERED_PHYSICAL_ONLY', 'source': source, **CEILING}
        refresh(state)
        if action == 'resume':
            require(request is None or (isinstance(request, dict) and set(request) == {'currentness', 'measured_epoch'}), 'RESUME_OBSERVATION_SHAPE')
            proved = [item for item in outstanding(state) if item['kind'] == 'COMPLETED_RESUMED_BOUNDARY']
            identifier = 'unresolved-resume-' + CORE.session_key(session)
            prior = state['observations'].get(identifier)
            version = prior['version'] + 1 if prior else 1
            add_observation(state, identifier, 'UNRESOLVED_RESUME_OBSERVATION', {'host_session_id': session, 'entry': 'EXPLICIT_GOVERNOR_POST_COMPACTION_RESUME_OBSERVATION', 'occurrence_proof': 'UNRESOLVED', 'logical_occurrence_count': None, 'delivery_count_is_not_occurrence_identity': True, 'observed_limits': request}, version)
            if proved and (not state['source_problem']):
                for item in state['observations'].values():
                    if item['kind'] == 'UNRESOLVED_RESUME_OBSERVATION':
                        state['source'].setdefault('resume_observation_relations', {})[item['id']] = {'observation_version': item['version'], 'later_proved_scope': proved, 'observed_prefix_bytes': state['source']['prefix_bytes'], 'observed_prefix_sha256': state['source']['prefix_sha256'], 'retroactive_child_credit': False}
            save(store, state)
            return decision(state)
        require(isinstance(request, dict), 'REQUEST_SHAPE')
        child = text(request.get('child_id'))
        if action == 'stage-current':
            raise Refusal('NONPROTECTED_PROJECTION_OPERATION_UNSUPPORTED')
        if action == 'activate-current':
            raise Refusal('NONPROTECTED_PROJECTION_OPERATION_UNSUPPORTED')
        if action == 'stage-successor':
            raise Refusal('NONPROTECTED_PROJECTION_OPERATION_UNSUPPORTED')
        if action == 'activate-successor':
            raise Refusal('NONPROTECTED_PROJECTION_OPERATION_UNSUPPORTED')
        maintenance_hold = _dg18_maintenance_held_scope_v1(store, state, owner)
        if action == 'reserve':
            require(set(request) in ({'child_id'}, {'child_id', 'bounded_purpose', 'observation_source'}, {'child_id', 'bounded_purpose', 'observation_source', 'scope'}), 'RESERVATION_SHAPE')
            prior = state['assignments'].get(child)
            if prior:
                audit = maintenance_reads.enter_context(_dg18_d_audit_assignment_guard_v1(store, state, owner, prior))
                _dg18_require_unheld_scope_v1(maintenance_hold, prior['scope'], audit=audit, assignment=prior)
                require(prior['join'] is None, 'USED_CHILD_CONTEXT_REFUSED')
                require(prior['code'] == _assignment_code_identity(prior) and prior.get('reservation_request', {'child_id': child}) == request, 'CONFLICTING_RESERVATION')
                return {'assignment': prior, **CEILING}
            scope = available_scope(state)
            if 'scope' in request:
                selected = request['scope']
                require(not state['source_problem'] and isinstance(selected, list) and (0 < len(selected) <= MAX_ROWS) and all((item in scope and item['kind'] == 'COMPLETED_RESUMED_BOUNDARY' for item in selected)) and (len({item['id'] for item in selected}) == len(selected)), 'EXACT_BOUNDARY_SCOPE_REQUIRED')
                scope = selected
            require(scope, 'NO_UNASSIGNED_INDEPENDENT_SCOPE; existing claims require reconciliation')
            if maintenance_hold is not None and any(row['id'] == maintenance_hold['id'] for row in scope):
                require(_dg18_effect_cell_v1(state['dg18_maintenance'], 'AUDIT_READY') is not None,
                        'MAINTENANCE_D_SCOPE_HELD')
                require(_nonprotected_reservation(request) and 'scope' in request,
                        'MAINTENANCE_D_AUDIT_REQUIRES_EXACT_SOURCE_BOUND_ASSIGNMENT')
            assignment = {'child_id': child, 'scope': scope, 'code': nonprotected_code_identity() if _nonprotected_reservation(request) else code_identity(), 'observations': {}, 'return': None, 'join': None, 'native_lifecycle': 'NOT_CLAIMED', 'reservation_request': request}
            if _nonprotected_reservation(request):
                assignment['policy'] = OBSERVATION.fixed_policy(assignment['code'], OBSERVATION._nonprotected_source_owner(assignment['code']).selected_source_profile_v1())
            else:
                descriptor = {'schema':'implementaudit.fresh-canary-physical-reservation-policy.v1',
                    'profile_id':OBSERVATION._nonprotected_source_owner(assignment['code']).FRESH_CANARY_PROFILE,
                    'code':assignment['code'],'authority_ceiling':'NONE',
                    'result_admission':'SEPARATE_ACTUAL_PREPARED_OBLIGATION_REQUIRED'}
                assignment['policy'] = {'descriptor':descriptor,'sha256':digest(canonical(descriptor))}
            obligation = {}
            audit = None
            if 'observation_source' in request:
                assignment['observation_source'] = OBSERVATION.bind_nonprotected_sources(request['observation_source'], assignment['code']) if _nonprotected_reservation(request) else OBSERVATION.bind_sources(request['observation_source'], session, child)
                if _nonprotected_reservation(request):
                    require(assignment['observation_source']['actual_child_identity']['thread_id'] == child and assignment['observation_source']['parent_identity']['thread_id'] == session, 'NONPROTECTED_RESERVED_ACTUAL_CHILD_DIFFERS')
                context = assignment['observation_source']
                if context['profile_id'] in (OBSERVATION.CURRENT_BOUNDARY_PROFILE, *OBSERVATION.PREPARATION_PROFILES):
                    require(context['fresh_child_boundary'] == OBSERVATION.fresh_child_boundary(context), 'CURRENT_FRESH_SOURCE_BOUNDARY_CHANGED')
                if context['profile_id'] in OBSERVATION.BOUNDARY_PROFILES:
                    require('scope' in request, 'EXACT_BOUNDARY_SCOPE_REQUIRED')
                    for covered in scope:
                        proof = state['observations'][covered['id']]['proof']
                        resume = proof['resume']
                        require(resume['offset'] + resume['bytes'] <= context['open']['locator']['offset'], 'BOUNDARY_CHILD_NOT_FRESH_FOR_SCOPE')
                        OBSERVATION.before({'path': state['source']['path'], 'locator': resume, 'timestamp': resume['timestamp']}, context['open'])
                if 'scope' in request:
                    registered = state['source']
                    parent = context['parent']
                    require(registered is not None and parent['path'] == registered['path'] and (parent['physical'] == registered['physical']) and (parent['metadata']['sha256'] == registered['session_meta_sha256']), 'BOUNDARY_SOURCE_ASSOCIATION_CHANGED')
                assignment['policy'] = OBSERVATION.fixed_policy(assignment['code'], context['profile_id'])
                assignment['bounded_purpose'] = text(request['bounded_purpose'])
                audit = maintenance_reads.enter_context(_dg18_d_audit_assignment_guard_v1(store, state, owner, assignment))
                _dg18_require_unheld_scope_v1(maintenance_hold, scope, audit=audit, assignment=assignment)
                state['assignments'][child] = assignment
                obligation = prepare_obligation(store, state, assignment, _dg18_audit=audit)
            _dg18_require_unheld_scope_v1(maintenance_hold, scope, audit=audit, assignment=assignment)
            state['assignments'][child] = assignment
            save(store, state)
            return {'assignment': assignment, **obligation, **CEILING}
        assignment = state['assignments'].get(child)
        require(assignment is not None, 'FOREIGN_CHILD')
        audit = maintenance_reads.enter_context(_dg18_d_audit_assignment_guard_v1(store, state, owner, assignment))
        _dg18_require_unheld_scope_v1(maintenance_hold, assignment['scope'], audit=audit, assignment=assignment)
        successor = state.get('successor_assignment')
        successor_route = False
        current = state.get('current_assignment')
        current_route = False
        if successor_route:
            pass
        require((assignment['join'] is None or action == 'join') and (current_route or successor_route or assignment['code'] == _assignment_code_identity(assignment)), 'CHILD_OR_SOURCE_CHANGED')
        if action == 'observe-child' and 'phase' in request:
            require(assignment['return'] is None and assignment.get('observation_source') is not None, 'OBSERVATION_SOURCE_UNBOUND_OR_AFTER_RETURN')
            phase = request['phase']
            if phase == 'prepare':
                require(set(request) == {'child_id', 'phase'}, 'PREPARE_OBLIGATION_SHAPE')
                prepared = prepare_obligation(store, state, assignment, _dg18_audit=audit)
                save(store, state)
                return prepared
            require(request.get('observation_id') in assignment.get('prepared', {}), 'UNPREPARED_OBSERVATION')
            prepared = assignment['prepared'][request['observation_id']]
            if phase == 'deliver':
                require(set(request) == {'child_id', 'phase', 'observation_id', 'authorization_evidence'}, 'DELIVERY_SHAPE')
                validated = OBSERVATION.authorization(assignment['observation_source'], prepared, request['authorization_evidence'], selected_audit_state_pin())
                require(prepared['authorization'] in (None, validated), 'CONFLICTING_PUBLIC_AUTHORIZATION')
                prepared['authorization'] = validated
                prepared['delivery_request'] = request
                packet = OBSERVATION.delivery_packet(prepared, validated)
                save(store, state)
                return packet
            require(phase == 'bind' and set(request) == {'child_id', 'phase', 'observation_id', 'exchange'}, 'OBSERVATION_BIND_SHAPE')
            exchange = OBSERVATION.completed_exchange(assignment['observation_source'], prepared, request['exchange'], store, session, owner, selected_audit_state_pin())
            require(prepared['exchange'] in (None, exchange), 'CONFLICTING_CHILD_OBSERVATION_EXCHANGE')
            require(prepared.get('bind_request') in (None, request), 'CONFLICTING_ORIGINAL_BIND_REQUEST')
            held = hold_checked(store, state, assignment, request['observation_id'], lambda: OBSERVATION.hold_history(assignment['observation_source'], prepared, exchange, request, store, session, owner, prior_context=prior_history_context(assignment, request['observation_id'])))
            if prepared.get('bound_response') is not None:
                return prepared['bound_response']
            require(prepared.get('hold_prefix') in (None, held), 'HOLD_BIND_PREFIX_ALREADY_SEALED')
            prepared['hold_prefix'] = held
            prepared['exchange'] = exchange
            assignment['observations'][request['observation_id']] = prepared['observation']
            prepared['bind_request'] = request
            prepared['bound_response'] = {'observation_id': request['observation_id'], 'child_observation_exchange_identity': exchange['identity'], **prepared['observation'], **CEILING}
            save(store, state)
            return prepared['bound_response']
        if action == 'observe-child':
            require(set(request) == {'child_id'} and assignment['return'] is None, 'OBSERVATION_AFTER_RETURN_OR_SHAPE')
            scope = [item for item in outstanding(state) if scope_owners(state, item['id']) == [child]]
            if 'scope' not in assignment.get('reservation_request', {}):
                scope += available_scope(state)
            require(scope, 'NO_OBSERVABLE_OWNED_SCOPE')
            _dg18_require_unheld_scope_v1(maintenance_hold, scope, audit=audit, assignment=assignment)
            claims = {item['id']: item for item in assignment['scope']}
            claims.update({item['id']: item for item in scope})
            assignment['scope'] = list(claims.values())
            observation = {'child_id': child, 'scope': scope, 'code': assignment['code'], 'source_cutoff': state['source'], 'source_problem': state['source_problem'], 'revision': state['revision']}
            identifier = digest(canonical(observation))
            assignment['observations'][identifier] = observation
            save(store, state)
            return {'observation_id': identifier, **observation, **CEILING}
        if action in ('return', 'join'):
            require(assignment.get('observation_source', {}).get('profile_id') != OBSERVATION.MECHANICAL_PROFILE, 'MECHANICAL_PROFILE_RETURN_JOIN_NOT_ADMITTED')
        if action == 'return':
            require(set(request) == {'child_id', 'observation_id', 'result_evidence'}, 'RETURN_SHAPE_OR_AUTHORITY_CLAIM')
            require(request['observation_id'] in assignment['observations'], 'UNOBSERVED_RETURN_SCOPE')
            require(request['observation_id'] in assignment.get('prepared', {}), 'ACTUAL_OBLIGATION_EVIDENCE_REQUIRED')
            prepared = assignment['prepared'][request['observation_id']]
            actual = hold_checked(store, state, assignment, request['observation_id'], lambda: OBSERVATION.actual_result(assignment['observation_source'], prepared, request['result_evidence'], store, session, owner, selected_audit_state_pin(), prior_context=prior_history_context(assignment, request['observation_id'])))
            result = {'child_id': child, **actual, **CEILING}
            require(assignment['return'] in (None, result), 'CONFLICTING_RETURN')
            assignment['return'] = result
            save(store, state)
            return result
        if action == 'join':
            required_join = {'child_id', 'return_digest', 'acceptance'}
            require(set(request) == required_join or ((current_route or successor_route or assignment['observation_source']['profile_id'] in OBSERVATION.BOUNDARY_PROFILES) and set(request) == required_join | {'release_evidence'}), 'JOIN_SHAPE')
            result = assignment['return']
            require(result is not None and result['status'] == 'SUCCEEDED' and (result['return_digest'] == request['return_digest']), 'EXACT_SUCCESSFUL_RETURN_REQUIRED')
            require(result['observation_id'] in assignment.get('prepared', {}), 'ACTUAL_OBLIGATION_EVIDENCE_REQUIRED')
            _dg18_require_unheld_scope_v1(maintenance_hold, assignment['observations'][result['observation_id']]['scope'],
                                        audit=audit, assignment=assignment)
            prepared = assignment['prepared'][result['observation_id']]
            actual = hold_checked(store, state, assignment, result['observation_id'], lambda: OBSERVATION.actual_result(assignment['observation_source'], prepared, result['evidence'], store, session, owner, selected_audit_state_pin(), prior_context=prior_history_context(assignment, result['observation_id'])))
            require(result == {'child_id': child, **actual, **CEILING}, 'IMMUTABLE_ACTUAL_RESULT_CHANGED')
            accepted = OBSERVATION.acceptance(assignment['observation_source'], prepared, actual, request['acceptance'])
            require(assignment.get('accepted') in (None, accepted), 'CONFLICTING_ROOT_ACCEPTANCE')
            observed = assignment['observations'][result['observation_id']]
            require(observed['scope'], 'EMPTY_RETURN_COVERAGE')
            if any((item['kind'] in ('COMPLETED_RESUMED_BOUNDARY', 'AMBIGUOUS_MARKER_GROUP') for item in observed['scope'])):
                cutoff = observed['source_cutoff']
                require(cutoff is not None, 'RETURN_SOURCE_CUTOFF_ABSENT')
                try:
                    scan_source(cutoff['path'], cutoff)
                except (ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
                    raise Refusal('RETURN_SOURCE_CUTOFF_CHANGED: ' + str(exc)) from exc
            for covered in observed['scope']:
                item = state['observations'][covered['id']]
                exact_joined_retry = assignment['join'] is not None and assignment['join']['return_digest'] == result['return_digest'] and (assignment['join']['covered'] == observed['scope']) and (item['consumed_version'] >= covered['version'])
                require((scope_owners(state, covered['id']) == [child] or exact_joined_retry) and covered['version'] <= item['version'] and any((claim['id'] == covered['id'] and claim['version'] >= covered['version'] for claim in assignment['scope'])), 'FOREIGN_RETURN_COVERAGE')
            selected_policy = OBSERVATION.current_fixed_policy(assignment['code']) if current_route or successor_route else OBSERVATION.fixed_policy(assignment['code'], assignment['observation_source']['profile_id'])
            require(assignment.get('policy') == selected_policy, 'ASSIGNMENT_POLICY_CHANGED')
            acquisition = OBSERVATION.acquire_episode(assignment['observation_source'], prepared, actual, accepted, assignment['code'], state_path(store, session).parent, CORE.atomic_json, policy=selected_policy, release_evidence=request.get('release_evidence'))
            profile = acquisition['profile']
            if assignment['join'] is not None:
                require(acquisition['origin_validated'] is True and assignment['join']['acquisition'] == acquisition, 'ADMITTED_EPISODE_RETRY_DIFFERS')
                return assignment['join']
            if acquisition['origin_validated'] is not True:
                previous = assignment.get('admission_history', [assignment.get('logical_join')])[-1]
                if previous is not None:
                    old = previous['acquisition']
                    require(old['candidate'] == acquisition['candidate'] and (old['profile']['Q'] is None or old['profile']['Q'] == profile['Q']) and (old['episode'] is None or old['episode'] == acquisition['episode']), 'CONFLICTING_ACQUISITION_OR_ADMISSION')
                    if old == acquisition:
                        return previous
                projected = json.loads(canonical(state))
                apply_covered_versions(projected, observed['scope'])
                proposal = {'status': 'VERIFIED_LOGICAL_JOIN_PENDING_PROFILE', 'child_id': child, 'return_digest': result['return_digest'], 'proposed_consumption': observed['scope'], 'projected_pending': outstanding(projected), 'pending_consumed': False, 'host_producer_authenticated': False, 'profile': profile, 'acquisition': acquisition, 'acceptance': accepted, **CEILING}
                if assignment.get('accepted') is None:
                    assignment['accepted'] = accepted
                    assignment['logical_join'] = proposal
                assignment.setdefault('admission_history', []).append(proposal)
                save(store, state)
                return proposal
            require(acquisition['episode_record_bound'] and acquisition['episode'] is not None, 'EXACT_AUTHENTICATED_EPISODE_REQUIRED')
            if selected_policy['descriptor']['authenticating_source_owner'] is not None:
                require(acquisition.get('terminal_effect_release_qualified') is True, 'CURRENT_TERMINAL_EFFECT_RELEASE_REQUIRED')
            apply_covered_versions(state, observed['scope'])
            joined = {'status': 'JOINED_EVIDENCE_ONLY', 'child_id': child, 'return_digest': result['return_digest'], 'covered': observed['scope'], 'pending_consumed': True, 'host_producer_authenticated': True, 'profile': profile, 'acquisition': acquisition, **CEILING}
            assignment['accepted'] = accepted
            assignment['join'] = joined
            save(store, state)
            return joined
        raise Refusal('UNSUPPORTED_PENDING_OPERATION')

def apply_covered_versions(state, scope):
    """Apply the validated exact cutoff; shared by cold projection and qualified commit."""
    for covered in scope:
        item = state['observations'][covered['id']]
        item['consumed_version'] = max(item['consumed_version'], covered['version'])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--store', required=True)
    parser.add_argument('--session', required=True)
    parser.add_argument('--owner-id', required=True)
    parser.add_argument('action', choices=('register-source', 'resume', 'status', 'reserve', 'stage-current', 'activate-current', 'stage-successor', 'activate-successor', 'observe-child', 'return', 'join', 'release-subject', 'release-subject-current', 'capture-checkpoint', 'read-retained-checkpoints', 'maintenance-arm', 'maintenance-advance', 'maintenance-stop', 'maintenance-status', 'maintenance-post-d-preflight', 'maintenance-record-rotation', 'maintenance-receive-rotation', 'maintenance-open-d-audit', 'maintenance-release-d', 'maintenance-read-d-audit'))
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read(65537)
        require(len(raw) <= 65536, 'REQUEST_BYTE_BOUND')
        request = decode(raw) if raw.strip() else None
        result = operate(args.store, text(args.session), args.owner_id, args.action, request)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (Refusal, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({'status': 'PENDING_OPERATION_REFUSED', 'reason': str(exc), **CEILING}, sort_keys=True))
        return 2

def nonprotected_code_identity():
    """Actual selected dependency closure; legacy identity stays unchanged."""
    skill = HERE.parent
    paths = [skill / 'SKILL.md', skill.parent / 'audit-state/SKILL.md', skill / 'references/child-agents.md', skill / 'references/continuity.md']
    paths += [HERE / name for name in ('compaction-audit-pending.py', 'compaction-result-observation.py', 'compaction-source-owner-codex-app.py', 'codex-recovery-native-reader.py', 'bounded_file_custody.py', 'bounded_native_reader.py', 'bounded_source_owner.py', 'host-session-binding.py', 'route-transaction.py', 'compaction-prior-protocol.py', 'compaction-prior-mcp.py')]
    pins = {}
    for path in paths:
        canonical_path, info = OBSERVATION.physical(path)
        require(0 < info.st_size <= 512 * 1024, 'NONPROTECTED_CODE_BOUND')
        with canonical_path.open('rb') as stream:
            require(OBSERVATION.identity(os.fstat(stream.fileno())) == OBSERVATION.identity(info), 'NONPROTECTED_CODE_CHANGED')
            raw = stream.read(info.st_size)
        pin = {'path': str(path), 'bytes': len(raw), 'sha256': digest(raw)}
        require(OBSERVATION.artifact(pin, maximum=512 * 1024)[0] == raw, 'NONPROTECTED_CODE_CHANGED')
        pins[str(path.relative_to(skill.parent))] = pin['sha256']
    return pins

def _nonprotected_reservation(request):
    return isinstance(request.get('observation_source'), dict) and set(request['observation_source']) == {'open', 'spawn_call', 'spawn_output', 'child_activation', 'parent_turn_start'}

def _assignment_code_identity(assignment):
    if assignment.get('observation_source', {}).get('profile_id') in OBSERVATION.PREPARATION_PROFILES:
        return nonprotected_code_identity()
    return code_identity()

def _rebind_selected_assignment(assignment, session, child):
    source_request = assignment['reservation_request']['observation_source']
    previous = assignment['observation_source']
    if previous['profile_id'] not in OBSERVATION.PREPARATION_PROFILES:
        return OBSERVATION.bind_sources(source_request, session, child)
    source = OBSERVATION.bind_nonprotected_sources(source_request, assignment['code'])
    require(source['canonical_episode_binding']['opening_digest'] == previous['canonical_episode_binding']['opening_digest'], 'NONPROTECTED_RELEASE_CANONICAL_OPEN_CHANGED')
    source['canonical_episode_binding'] = previous['canonical_episode_binding']
    return source

def _nonprotected_registration_selection(request, session):
    require(isinstance(request, dict), 'SOURCE_REGISTRATION_SHAPE')
    owner = OBSERVATION._nonprotected_source_owner(nonprotected_code_identity())
    if owner.selected_source_pin_v1() is None:
        return None
    selected = owner._np_selection()
    if request.get('transcript') != selected['root_source']:
        return None
    require(session == selected['root_thread_id'], 'NONPROTECTED_REGISTRATION_PARENT_CHANGED')
    return selected

def _nonprotected_source_registration(request, session, selected):
    require(set(request) == {'task_id', 'transcript', 'expected_bytes', 'expected_sha256'} and request['task_id'] == session == selected['root_thread_id'], 'NONPROTECTED_SOURCE_REGISTRATION_SHAPE')
    observed = scan_source(selected['root_source'])
    meta = observed['metadata']
    require(observed['bytes'] == request['expected_bytes'] and observed['sha256'] == request['expected_sha256'] and (meta.get('id') == session) and (meta.get('session_id') == session) and (meta.get('cli_version') == selected['cli_version']), 'NONPROTECTED_SOURCE_REGISTRATION_PIN')
    return {'path': selected['root_source'], 'task_id': session, 'session_id': session, 'sessions_root': selected['session_root'], 'physical': observed['physical'], 'session_meta_sha256': observed['metadata_sha256'], 'prefix_bytes': observed['bytes'], 'prefix_sha256': observed['sha256'], 'provenance': 'HOST_STORE_OWNER_REGISTERED_PHYSICAL_NATIVE_SESSION_PREFIX', 'native_producer_runtime_equivalence': 'UNVERIFIED'}

def scan_source(path, prefix=None, *, require_c02_terminal=False):
    owner = OBSERVATION._nonprotected_source_owner(nonprotected_code_identity())
    if owner.selected_source_pin_v1() is None:
        require(not require_c02_terminal, 'C02_EXISTING_SOURCE_OWNER_NOT_SELECTED')
        return _scan_source_unheld(path, prefix)
    selected = owner._np_selection()
    if str(path) != selected['root_source']:
        require(not require_c02_terminal, 'C02_FOREIGN_SOURCE_INTERVAL')
        return _scan_source_unheld(path, prefix)
    custody = owner.selected_custody_v1(selected) if selected.get('profile_id') in (getattr(owner,'FRESH_CANARY_PROFILE',None), getattr(owner,'MECHANICAL_PROFILE',None)) else owner._np_module(selected['runtime_helpers']['bounded_file_custody.py'], 'bounded_file_custody.py')
    with custody.held_file(path):
        return _scan_source_unheld(path, prefix, native_cli_version=selected['cli_version'], require_c02_terminal=require_c02_terminal)

def _validate_registered_prefix(prefix):
    """Validate the immutable recorded prefix, never the current live EOF."""
    path = physical(prefix['path'])
    info = path.stat()
    length = prefix['prefix_bytes']
    require(type(length) is int and 0 < length <= OBSERVATION.MAX_TOTAL * OBSERVATION.MAX_RECORDS and (info.st_size >= length) and (OBSERVATION.identity(info) == prefix['physical']), 'SELECTED_EPISODE_PREFIX_PHYSICAL_CHANGED')
    with path.open('rb') as stream:
        require(OBSERVATION.identity(os.fstat(stream.fileno())) == prefix['physical'], 'SELECTED_EPISODE_PREFIX_PHYSICAL_CHANGED')
        first = stream.readline(MAX_SOURCE + 1)
        require(first.endswith(b'\n') and len(first) <= length and (digest(first) == prefix['session_meta_sha256']), 'SELECTED_EPISODE_PREFIX_HEADER_CHANGED')
        remaining = length - len(first)
        checksum = hashlib.sha256(first)
        while remaining:
            block = stream.read(min(1024 * 1024, remaining))
            require(block, 'SELECTED_EPISODE_PREFIX_TRUNCATED')
            checksum.update(block)
            remaining -= len(block)
        require(checksum.hexdigest() == prefix['prefix_sha256'] and OBSERVATION.identity(os.fstat(stream.fileno())) == prefix['physical'], 'SELECTED_EPISODE_PREFIX_CHANGED')

def _episode_export_unavailable(reason):
    value = {'schema': 'implementaudit.native-episode-export.v1', 'status': 'UNAVAILABLE', 'reason_code': reason, 'owner': None, 'episode': None, 'pending': None, 'lifecycle': None, 'occurrences': None, 'custody': None, 'authority_ceiling': 'NONE'}
    return OBSERVATION.validate_frozen_episode_export_v1({**value, 'export_digest': digest(canonical(value))})

def read_selected_accepted_episode_v1():
    """Read immutable accepted evidence through fixed R0033/H0/pending pointers.

    No native RPC, source refresh, code/profile selection argument, or writer.
    Existing canonical route validation may invoke its read-only Git owner.
    Frozen snapshots must instead call the pure observation-owner validator.
    """
    code = nonprotected_code_identity()
    owner = OBSERVATION._nonprotected_source_owner(code)
    if owner.selected_source_pin_v1() is None:
        return _episode_export_unavailable('FIXED_SELECTION_UNBOUND')
    selected = owner._np_selection()
    custody = owner._np_module(selected['runtime_helpers']['bounded_file_custody.py'], 'bounded_file_custody.py')
    route = owner._np_module(selected['episode_owner']['module_pin'], 'route-transaction.py', custody)
    repo = Path(selected['episode_owner']['repository'])
    controller = selected['episode_owner']['controller']
    oid, current = route.current_ref(repo, controller)
    if current is None:
        return _episode_export_unavailable('CANONICAL_EPISODE_ABSENT')
    route.validate_pure_current_route(repo, controller)
    if current.get('route_state') not in ('OPEN', 'RETURNED', 'SATISFIED'):
        return _episode_export_unavailable('CANONICAL_EPISODE_ABSENT')
    episode_binding = owner._np_episode((selected, custody, None, None, None))
    pointer = selected['pending_owner']
    store = Path(pointer['store'])
    session = pointer['session_id']
    binding = attribution(store, session, pointer['owner_id'])
    scope = episode_binding['host_and_scope']
    require(scope['host_id'] == 'codex' and binding['binding_generation'] == scope['host_binding_generation'], 'SELECTED_EPISODE_H0_BINDING_CHANGED')
    if not state_path(store, session).exists():
        return _episode_export_unavailable('PENDING_STATE_ABSENT')
    state = load(store, session)
    matches = [item for item in state['assignments'].values() if item.get('observation_source', {}).get('profile_id') in OBSERVATION.SOURCE_PROFILES and item['observation_source'].get('canonical_episode_binding', {}).get('opening_digest') == episode_binding['opening_digest']]
    require(len(matches) <= 1, 'SELECTED_EPISODE_ASSIGNMENT_AMBIGUOUS')
    if not matches:
        return _episode_export_unavailable('SELECTED_ASSIGNMENT_ABSENT')
    assignment = matches[0]
    context = assignment['observation_source']
    joined = assignment.get('join')
    require(assignment['code'] == code and context['_source_profile_code_pins'] == code and (context['actual_child_identity']['thread_id'] == assignment['child_id']) and (context['actual_child_identity']['agent_path'] == selected['root_agent_path'] + '/' + episode_binding['logical_task']) and (context['parent_identity'] == {'thread_id': session, 'agent_path': selected['root_agent_path']}), 'SELECTED_EPISODE_ASSIGNMENT_OR_CODE_CHANGED')
    if joined is None:
        return _episode_export_unavailable('ADMITTED_JOIN_ABSENT')
    result = assignment['return']
    accepted = assignment['accepted']
    acquisition = joined['acquisition']
    require(joined['status'] == 'JOINED_EVIDENCE_ONLY' and joined['pending_consumed'] is True and (joined['host_producer_authenticated'] is True) and (result['status'] == 'SUCCEEDED') and (result['return_digest'] == digest(canonical(result['identity'])) == joined['return_digest']), 'SELECTED_EPISODE_RETURN_JOIN_CHANGED')
    prepared = assignment['prepared'][result['observation_id']]
    require(prepared['observation'] == assignment['observations'][result['observation_id']] and digest(canonical(prepared['observation'])) == result['observation_id'] and (prepared['obligation']['covered_boundary_versions'] == joined['covered']) and (result['identity']['scope'] == joined['covered']), 'SELECTED_EPISODE_OBSERVATION_CHANGED')
    prior_history_context(assignment, result['observation_id'])
    policy = OBSERVATION.fixed_policy(code, context['profile_id'])
    require(assignment['policy'] == acquisition['policy'] == policy, 'SELECTED_EPISODE_POLICY_CHANGED')
    root = state_path(store, session).parent / policy['descriptor']['custody_namespace'] / policy['policy_digest']
    profile = OBSERVATION.production_profile(policy, root)
    require(profile['qualification_record_bound'], 'SELECTED_EPISODE_QUALIFICATION_REMOVED')
    expected_profile = {**profile, 'status': 'POLICY_QUALIFIED_BY_FIXED_SOURCE_OWNER', 'policy_qualified': True}
    expected_profile.pop('unresolved_implementation_edge', None)
    require(joined['profile'] == acquisition['profile'] == expected_profile and acquisition['status'] == 'ADMITTED_EXACT_SOURCE_OWNER_EPISODE' and (acquisition['origin_validated'] is True) and (acquisition['episode_record_bound'] is True) and (acquisition['host_producer_authenticated'] is True) and (acquisition['terminal_effect_release_qualified'] is True), 'SELECTED_EPISODE_ADMISSION_CHANGED')

    def retained(pin, directory):
        require(Path(pin['path']).parent == root / directory, 'SELECTED_EPISODE_CUSTODY_NAMESPACE')
        value, actual = OBSERVATION.custody_record(Path(pin['path']), root)
        require(actual == pin, 'SELECTED_EPISODE_CUSTODY_CHANGED')
        return value
    candidate = retained(acquisition['candidate'], 'candidates')
    attestation = retained(acquisition['source_owner_attestation'], 'attestations')
    episode = retained(acquisition['episode'], 'episodes')
    obligation_raw, _ = OBSERVATION.artifact(prepared['obligation_pin'])
    require(decode(obligation_raw) == prepared['obligation'], 'SELECTED_EPISODE_OBLIGATION_CHANGED')
    expected = OBSERVATION.episode_value(candidate, acquisition['candidate'], profile['Q'])
    expected['actual_acquisition_and_custody_validation_evidence']['source_owner_attestation'] = acquisition['source_owner_attestation']
    require(episode == expected == acquisition['episode_candidate'] and candidate['policy_digest'] == policy['policy_digest'] and (candidate['observation_id'] == result['observation_id']) and (candidate['exact_result_digest'] == result['return_digest']) and (candidate['exact_acceptance_digest'] == digest(canonical(accepted))) and (candidate['O_U_exchange_USE_R_A_identities']['R'] == result['identity']) and (candidate['O_U_exchange_USE_R_A_identities']['A'] == accepted) and (candidate['covered_boundary_versions'] == joined['covered']) and (candidate['parent_identity'] == context['parent_identity']) and (candidate['actual_child_identity'] == context['actual_child_identity']), 'SELECTED_EPISODE_IMMUTABLE_CLOSURE_CHANGED')
    OBSERVATION.validate_source_owner_attestation_record(attestation, policy['descriptor']['authenticating_source_owner'], candidate, acquisition['candidate'], context, prepared, result, accepted, policy, profile['Q'], attestation['release_evidence'])
    for pin in [result['identity']['result_pin'], *(row['pin'] for row in result['identity']['members'])]:
        OBSERVATION.artifact(pin)
    with owner.nonprotected_sources_guard(OBSERVATION._nonprotected_observation_view(), context, code):
        OBSERVATION.hold_records(context, cutoff=result['identity']['hold_history']['prefix_bytes'], prior=result['identity']['hold_history'])
        _validate_registered_prefix(prepared['obligation']['observation_source_cutoff'])
        for pin in candidate['physical_source_and_cutoff_identities']['records']:
            source = context[pin['role']]
            _, actual = OBSERVATION.resolve_record(context, pin['role'], pin['locator'])
            require(actual == pin and source['physical'] == pin['physical'], 'SELECTED_EPISODE_RECORD_CHANGED')
    rows = []
    for item in sorted(state['observations'].values(), key=lambda item: item['id']):
        rows.append({key: item[key] for key in ('id', 'kind', 'version', 'consumed_version')} | {'assignment_children': sorted(scope_owners(state, item['id']))})
    h0 = {'status': 'NOT_RECORDED', 'stage_receipts': {}}
    execution = current.get('lifecycle', {}).get('execution_evidence')
    if execution is not None:
        evidence = route.resolved_execution_evidence_record(execution, episode_binding['selected_child_role'], scope['route_transaction_id'], scope['obligation_id'], episode_binding['packet_pin']['digest'])
        require((evidence['owner_id'], evidence['host_id'], evidence['host_session_id'], evidence['binding_generation']) == (pointer['owner_id'], scope['host_id'], session, scope['host_binding_generation']), 'SELECTED_EPISODE_H0_STAGE_CHANGED')
        h0 = {'status': 'RECORDED', 'stage_receipts': {row['stage']: row['receipt_identity'] for row in evidence['stages']}}
    identities = candidate['physical_source_and_cutoff_identities']
    occurrences = {'schema': 'implementaudit.compaction-selected-occurrences.v1', 'observation_id': result['observation_id'], 'actual_child_identity': candidate['actual_child_identity'], 'covered_boundary_versions': joined['covered'], 'source_cutoff': result['identity']['hold_history'], 'occurrences': result['identity']['selected_occurrences'], 'authority_ceiling': 'NONE'}
    value = {'schema': 'implementaudit.native-episode-export.v1', 'status': 'AVAILABLE', 'reason_code': None, 'owner': {'profile_id': context['profile_id'], 'issuer_id': attestation['issuer_id'], 'policy_digest': policy['policy_digest'], 'code_pins': code, 'canonical_opening_digest': episode_binding['opening_digest'], 'canonical_route': episode_binding['route_current'], 'host_and_scope': episode_binding['host_and_scope']}, 'episode': {key: candidate[key] for key in ('parent_identity', 'actual_child_identity', 'assignment_identity', 'obligation_digest', 'observation_id', 'covered_boundary_versions')} | {'result_digest': result['return_digest'], 'acceptance_digest': candidate['exact_acceptance_digest'], 'Q_digest': profile['Q']['sha256'], 'E_digest': acquisition['episode']['sha256']}, 'pending': {'revision': state['revision'], 'observations': rows, 'assignment_scope': assignment['scope'], 'covered_scope': joined['covered'], 'pending_scope': [{key: row[key] for key in ('id', 'version', 'kind')} for row in rows if row['version'] > row['consumed_version']]}, 'lifecycle': {'result': {'status': 'SUCCEEDED', 'return_digest': result['return_digest']}, 'acceptance': {'status': 'ACCEPTED_EXACT_RESULT', 'digest': candidate['exact_acceptance_digest']}, 'join': {'status': 'JOINED_EVIDENCE_ONLY', 'covered': joined['covered'], 'pending_consumed': True}, 'h0': h0, 'source_terminal_release': {'status': 'SOURCE_OWNER_VALIDATED', 'digest': digest(canonical(attestation['terminal_effect_release']))}}, 'occurrences': occurrences, 'custody': {'candidate': acquisition['candidate'], 'qualification': profile['Q'], 'episode': acquisition['episode'], 'attestation': acquisition['source_owner_attestation'], 'source_cutoffs': {key: identities[key] for key in ('parent', 'child')} | {'compaction_cutoff': {key: identities['compaction_cutoff'][key] for key in ('path', 'task_id', 'session_id', 'sessions_root', 'physical', 'session_meta_sha256', 'prefix_bytes', 'prefix_sha256', 'provenance', 'native_producer_runtime_equivalence')}} | {'hold_history': result['identity']['hold_history']}}, 'authority_ceiling': 'NONE'}
    require(load(store, session) == state and attribution(store, session, pointer['owner_id']) == binding and (owner._np_episode((selected, custody, None, None, None)) == episode_binding) and (OBSERVATION.production_profile(policy, root) == profile) and (nonprotected_code_identity() == code), 'SELECTED_EPISODE_CHANGED_DURING_READ')
    return OBSERVATION.validate_frozen_episode_export_v1({**value, 'export_digest': digest(canonical(value))})

def acquire_selected_episode_export_v1():
    """Collector entry for explicit acquisition; never called by frozen readers.

    The compaction branch reads an already acquired immutable closure without
    a native RPC. The separately selected ordinary branch authenticates bounded
    public records through read-only local native APIs; it never executes the
    receiver or publishes its receipt. Frozen validators do neither operation.
    """
    owner = OBSERVATION._nonprotected_source_owner(nonprotected_code_identity())
    if owner.ORDINARY_SELECTION_PIN is not None:
        return owner.acquire_selected_ordinary_episode_v1()
    return read_selected_accepted_episode_v1()

# Write-once mechanical operands, not a governor/delegation or maintenance grant.
# The existing live selected-export reader above remains strict and unchanged.
NATIVE_CHECKPOINT_STAGES_V1 = ('W0', 'K1', 'K2', 'K3')
NATIVE_CHECKPOINT_MAX_V1 = 2 * 1024 * 1024
NATIVE_CHECKPOINT_SCHEMA_V1 = 'implementaudit.native-checkpoint.v1'


def _native_checkpoint_json_v1(raw):
    def number(token):
        value = float(token)
        require(math.isfinite(value), 'CHECKPOINT_JSON_NUMBER')
        return value
    try:
        return json.loads(raw, object_pairs_hook=unique, parse_float=number,
                          parse_constant=lambda _: require(False, 'CHECKPOINT_JSON_CONSTANT'))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise Refusal('CHECKPOINT_JSON') from exc


def _native_checkpoint_path_v1(store, session, stage):
    require(type(stage) is str and stage in NATIVE_CHECKPOINT_STAGES_V1, 'CHECKPOINT_STAGE')
    return state_path(store, session).parent / 'native-checkpoints-v1' / (stage + '.json')


def _native_checkpoint_pin_v1(path, raw):
    return {'path': str(path), 'bytes': len(raw), 'sha256': digest(raw)}


def _native_checkpoint_pending_v1(record):
    import base64
    try:
        raw = base64.b64decode(record['pending_state_bytes_b64'], validate=True)
    except (ValueError, TypeError) as exc:
        raise Refusal('CHECKPOINT_PENDING_WIRE') from exc
    require(0 < len(raw) < MAX_STATE and digest(raw) == record['source_state_sha256'],
            'CHECKPOINT_PENDING_DIGEST')
    state = _native_checkpoint_json_v1(raw)
    session = record['owner']['session_id']
    require(type(state) is dict and set(blank(session)) <= set(state) <= set(blank(session)) |
            {'current_assignment', 'successor_stage', 'successor_assignment', 'dg18_maintenance'} and
            state['schema'] == SCHEMA and state['session_id'] == session and
            type(state['revision']) is int and state['revision'] >= 0 and
            type(state['observations']) is dict and len(state['observations']) <= MAX_ROWS and
            type(state['assignments']) is dict and len(state['assignments']) <= MAX_ROWS,
            'CHECKPOINT_PENDING_SHAPE')
    if 'dg18_maintenance' in state:
        _validate_dg18_maintenance_v1(state['dg18_maintenance'])
    require(state['source'] == record['source_cutoff'] and state['source_problem'] is None,
            'CHECKPOINT_SOURCE_STATE_BINDING')
    for identifier, item in state['observations'].items():
        require(type(item) is dict and set(item) == {'id', 'kind', 'version', 'consumed_version', 'proof'} and
                item['id'] == identifier and type(item['version']) is int and item['version'] > 0 and
                type(item['consumed_version']) is int and 0 <= item['consumed_version'] <= item['version'] and
                type(item['proof']) is dict, 'CHECKPOINT_OBSERVATION_SHAPE')
        if item['kind'] in ('COMPLETED_RESUMED_BOUNDARY', 'AMBIGUOUS_MARKER_GROUP'):
            require(identifier == 'boundary-' + digest(canonical(item['proof'])), 'CHECKPOINT_BOUNDARY_IDENTITY')
    return state


def _native_checkpoint_scope_v1(item):
    return {key: item[key] for key in ('id', 'kind', 'version')}


def _native_checkpoint_rows_v1(state):
    return [{key: item[key] for key in ('id', 'kind', 'version', 'consumed_version')} |
            {'assignment_children': sorted(scope_owners(state, item['id']))}
            for item in sorted(state['observations'].values(), key=lambda item: item['id'])]


def _validate_native_checkpoint_v1(record):
    import base64
    keys = {'schema', 'checkpoint', 'owner', 'code_pins', 'selection_sha256', 'lifetime',
            'binding', 'current_controller', 'episode_binding', 'source_cutoff', 'boundaries',
            'pending_state_bytes_b64', 'source_state_sha256', 'export', 'custody_documents',
            'observed_wall_ns', 'observed_monotonic_ns', 'previous_checkpoint_sha256',
            'captured_currentness', 'governor_context_evidence', 'delegated_cause',
            'authority_ceiling', 'checkpoint_digest'}
    require(type(record) is dict and set(record) == keys and
            record['schema'] == NATIVE_CHECKPOINT_SCHEMA_V1 and
            record['checkpoint'] in NATIVE_CHECKPOINT_STAGES_V1 and
            record['captured_currentness'] == 'VALIDATED_DURING_CAPTURE' and
            record['governor_context_evidence'] == 'UNPROVED' and record['delegated_cause'] == 'UNPROVED' and
            record['authority_ceiling'] == 'NONE', 'CHECKPOINT_SHAPE_OR_AUTHORITY')
    require(record['checkpoint_digest'] == digest(canonical({key: value for key, value in record.items()
                                                            if key != 'checkpoint_digest'})), 'CHECKPOINT_DIGEST')
    owner = record['owner']
    require(type(owner) is dict and set(owner) == {'store', 'owner_id', 'session_id', 'repository', 'controller'} and
            all(type(value) is str and value for value in owner.values()), 'CHECKPOINT_OWNER_SHAPE')
    OBSERVATION._episode_export_code_pins(record['code_pins'])
    require(type(record['selection_sha256']) is str and len(record['selection_sha256']) == 64 and
            all(char in '0123456789abcdef' for char in record['selection_sha256']), 'CHECKPOINT_SELECTION_DIGEST')
    lifetime = record['lifetime']
    require(type(lifetime) is dict and set(lifetime) == {'producer_process', 'host_process', 'connection_id',
            'producer_capture_pin'} and type(lifetime['connection_id']) is str and lifetime['connection_id'] and
            all(type(lifetime[key]) is dict and lifetime[key] for key in ('producer_process', 'host_process',
                                                                       'producer_capture_pin')),
            'CHECKPOINT_LIVE_LIFETIME')
    require(all(type(record[key]) is int and record[key] > 0 for key in
                ('observed_wall_ns', 'observed_monotonic_ns')), 'CHECKPOINT_CLOCK')
    binding, current = record['binding'], record['current_controller']
    require(type(binding) is dict and type(current) is dict and binding.get('status') == 'ACTIVE' and
            binding.get('host_id') == 'codex' and binding.get('host_session_id') == owner['session_id'] and
            current.get('controller_id') == binding.get('controller_id') == owner['controller'] and
            current.get('claim_id') == binding.get('claim_id') and
            current.get('repository_identity') == binding.get('repository_identity') == owner['repository'] and
            current.get('explicit_run_root') == binding.get('explicit_run_root') and
            current.get('continuity_generation') == binding.get('applicable_continuity_generation') and
            current.get('continuity_receipt') == binding.get('applicable_continuity_receipt'),
            'CHECKPOINT_H0_CURRENTNESS_BINDING')
    state = _native_checkpoint_pending_v1(record)
    source = state['source']
    require(type(source) is dict and source.get('session_id') == source.get('task_id') == owner['session_id'] and
            type(source.get('prefix_bytes')) is int and 0 < source['prefix_bytes'] <= OBSERVATION.MAX_TOTAL * OBSERVATION.MAX_RECORDS,
            'CHECKPOINT_SOURCE_SCOPE')
    boundaries = record['boundaries']
    complete = sorted((item for item in state['observations'].values()
                       if item['kind'] == 'COMPLETED_RESUMED_BOUNDARY'), key=lambda item: item['proof']['resume']['offset'])
    require(not any(item['kind'] == 'AMBIGUOUS_MARKER_GROUP' for item in state['observations'].values()) and
            type(boundaries) is list and len(boundaries) == len(complete), 'CHECKPOINT_BOUNDARY_POPULATION')
    for captured, item in zip(boundaries, complete):
        proof = item['proof']
        require(type(captured) is dict and set(captured) == {'scope', 'proof', 'source_bytes', 'source_sha256',
                'compaction_turn', 'compaction_turn_evidence'} and captured['scope'] == _native_checkpoint_scope_v1(item) and
                captured['proof'] == proof and proof['source'] == source_identity(source) and
                captured['source_bytes'] == proof['resume']['offset'] + proof['resume']['bytes'] and
                0 < captured['source_bytes'] <= source['prefix_bytes'] and
                type(captured['source_sha256']) is str and len(captured['source_sha256']) == 64 and
                all(char in '0123456789abcdef' for char in captured['source_sha256']) and
                captured['compaction_turn'] is None and
                captured['compaction_turn_evidence'] == 'NOT_EXPOSED_BY_EXISTING_CAP_PROOF',
                'CHECKPOINT_BOUNDARY_SOURCE')
    stage = record['checkpoint']
    expected = {'W0': 0, 'K1': 1, 'K2': 1, 'K3': 2}[stage]
    require(len(complete) == expected, 'CHECKPOINT_STAGE_BOUNDARIES')
    episode, exported = record['episode_binding'], record['export']
    if stage == 'W0':
        require(episode is None and exported is None and record['custody_documents'] == {} and
                state['assignments'] == {} and state['active_child'] is None,
                'CHECKPOINT_W0_MUST_BE_PRE_C')
    else:
        require(type(episode) is dict and episode.get('schema') == 'implementaudit.r0033-current-episode-binding.v1' and
                episode.get('canonical_route_currentness') == 'VALIDATED_AT_READ' and
                episode.get('authority_ceiling') == 'NONE' and
                episode.get('host_and_scope', {}).get('continuity_receipt') == current['continuity_receipt'] and
                episode['host_and_scope'].get('host_binding_generation') == binding.get('binding_generation') and
                episode['host_and_scope'].get('host_session_id') == owner['session_id'], 'CHECKPOINT_ROUTE_BINDING')
        OBSERVATION.validate_frozen_episode_export_v1(exported)
        if stage == 'K1':
            require(episode['route_current']['route_state'] == 'OPEN' and exported['status'] == 'UNAVAILABLE' and
                    exported['reason_code'] in ('SELECTED_ASSIGNMENT_ABSENT', 'ADMITTED_JOIN_ABSENT') and
                    complete[0]['consumed_version'] == 0 and record['custody_documents'] == {},
                    'CHECKPOINT_K1_OPEN_BEFORE_JOIN')
        else:
            c = boundaries[0]['scope']
            require(exported['status'] == 'AVAILABLE' and
                    exported['owner']['canonical_opening_digest'] == episode['opening_digest'] and
                    exported['owner']['host_and_scope'] == episode['host_and_scope'] and
                    exported['owner']['canonical_route'] == episode['route_current'] and
                    exported['owner']['code_pins'] == record['code_pins'] and
                    exported['pending']['revision'] == state['revision'] and
                    exported['pending']['observations'] == _native_checkpoint_rows_v1(state) and
                    exported['pending']['covered_scope'] == [c] and complete[0]['consumed_version'] == c['version'],
                    'CHECKPOINT_EXPORT_COMPLETE_PENDING_BINDING')
            if stage == 'K3':
                d = boundaries[1]['scope']
                require(episode['route_current']['route_state'] == 'SATISFIED' and
                        complete[1]['consumed_version'] == 0 and d in exported['pending']['pending_scope'] and
                        complete[1]['proof']['markers'][0]['offset'] > complete[0]['proof']['resume']['offset'] and
                        complete[0]['proof']['resume']['offset'] + complete[0]['proof']['resume']['bytes'] <=
                        complete[1]['proof']['markers'][0]['offset'], 'CHECKPOINT_K3_LATER_D_PENDING')
            require(type(record['custody_documents']) is dict and set(record['custody_documents']) ==
                    {'candidate', 'qualification', 'episode', 'attestation'}, 'CHECKPOINT_CUSTODY_POPULATION')
            for name, document in record['custody_documents'].items():
                require(type(document) is dict and set(document) == {'pin', 'bytes_b64'} and
                        document['pin'] == exported['custody'][name], 'CHECKPOINT_CUSTODY_PIN')
                try:
                    raw = base64.b64decode(document['bytes_b64'], validate=True)
                except (ValueError, TypeError) as exc:
                    raise Refusal('CHECKPOINT_CUSTODY_WIRE') from exc
                require(len(raw) == document['pin']['bytes'] and digest(raw) == document['pin']['sha256'],
                        'CHECKPOINT_CUSTODY_DIGEST')
    return record


def _native_checkpoint_c_closure_v1(record):
    exported = record['export']
    return {key: exported[key] for key in ('episode', 'occurrences', 'custody')} | {
        'lifecycle': {key: exported['lifecycle'][key] for key in
                      ('result', 'acceptance', 'join', 'source_terminal_release')}}


def _read_native_checkpoint_prefix_v1(store, session, owner, stage):
    records, pins = [], []
    index = NATIVE_CHECKPOINT_STAGES_V1.index(stage)
    for name in NATIVE_CHECKPOINT_STAGES_V1[:index + 1]:
        path = _native_checkpoint_path_v1(store, session, name)
        raw = _pending_state_bytes(path)
        require(raw is not None and 0 < len(raw) <= NATIVE_CHECKPOINT_MAX_V1, 'CHECKPOINT_ABSENT_OR_BYTE_BOUND')
        record = _validate_native_checkpoint_v1(_native_checkpoint_json_v1(raw))
        require(record['checkpoint'] == name and record['owner']['store'] == str(store) and
                record['owner']['session_id'] == session and record['owner']['owner_id'] == owner,
                'CHECKPOINT_FOREIGN_OWNER')
        require(record['previous_checkpoint_sha256'] == (pins[-1]['sha256'] if pins else None),
                'CHECKPOINT_PREDECESSOR_BYTES_CHANGED')
        if records:
            first, previous = records[0], records[-1]
            for key in ('owner', 'code_pins', 'selection_sha256', 'lifetime', 'binding', 'current_controller'):
                require(record[key] == first[key], 'CHECKPOINT_ORIGINAL_WITNESS_CHANGED')
            require(source_identity(record['source_cutoff']) == source_identity(first['source_cutoff']) and
                    record['source_cutoff']['prefix_bytes'] >= previous['source_cutoff']['prefix_bytes'] and
                    record['observed_monotonic_ns'] > previous['observed_monotonic_ns'],
                    'CHECKPOINT_SOURCE_OR_CLOCK_DOMAIN_CHANGED')
            if len(records) >= 2:
                require(record['episode_binding']['opening_digest'] == records[1]['episode_binding']['opening_digest'] and
                        record['episode_binding']['host_and_scope'] == records[1]['episode_binding']['host_and_scope'] and
                        record['boundaries'][0] == records[1]['boundaries'][0], 'CHECKPOINT_C_OR_OPENING_CHANGED')
        if name == 'K3':
            require(_native_checkpoint_c_closure_v1(record) == _native_checkpoint_c_closure_v1(records[2]),
                    'CHECKPOINT_ORIGINAL_C_CLOSURE_CHANGED')
        records.append(record)
        pins.append(_native_checkpoint_pin_v1(path, raw))
    return records, pins


def read_retained_native_checkpoints_v1(store, session, owner):
    """Read the completed retained chain only; never consult live currentness.

    Store ownership is the existing HSB/CAP writer domain, not a signature or
    protection against an attacker entitled to rewrite that owner's store.
    The original route read stays visibly historical in this distinct envelope.
    """
    store = Path(store).absolute()
    CORE.safe_existing_directory(str(store), 'checkpoint store')
    CORE.load_owner(store, text(owner))
    records, pins = _read_native_checkpoint_prefix_v1(store, text(session), owner, 'K3')
    return {'schema': 'implementaudit.retained-native-checkpoints.v1',
            'status': 'HISTORICAL_MECHANICAL_OPERANDS', 'current_route_authority': 'NONE',
            'governor_context_evidence': 'UNPROVED', 'delegated_cause': 'UNPROVED',
            'records': records, 'pins': pins, 'authority_ceiling': 'NONE'}


def _native_checkpoint_prefix_hash_v1(source, length):
    """Hash the actual prefix ending at this boundary's own resume record."""
    path = physical(source['path'])
    require(type(length) is int and 0 < length <= source['prefix_bytes'], 'CHECKPOINT_PREFIX_RANGE')
    checksum = hashlib.sha256()
    with path.open('rb') as stream:
        require(OBSERVATION.identity(os.fstat(stream.fileno())) == source['physical'], 'CHECKPOINT_PREFIX_PHYSICAL')
        remaining = length
        while remaining:
            block = stream.read(min(1024 * 1024, remaining))
            require(block, 'CHECKPOINT_PREFIX_TRUNCATED')
            checksum.update(block)
            remaining -= len(block)
        require(OBSERVATION.identity(os.fstat(stream.fileno())) == source['physical'], 'CHECKPOINT_PREFIX_PHYSICAL')
    return checksum.hexdigest()


def capture_selected_native_checkpoint_v1(stage):
    """Create W0/K1/K2/K3 from actual selected owner reads; stage is intent only.

    No native RPC, source refresh, caller proof/time, JOIN, invalidation, model
    turn or publication occurs. All live guards exit successfully before the
    immutable receipt write. A retry returns the old capture as history, never
    a new live read; partial/foreign/conflicting records remain refused.
    """
    import base64
    import time
    require(type(stage) is str and stage in NATIVE_CHECKPOINT_STAGES_V1, 'CHECKPOINT_STAGE')
    code = nonprotected_code_identity()
    require(code[str(Path('implementaudit/scripts/compaction-audit-pending.py'))] == _CAP_LOAD_IDENTITY_V1[2],
            'CHECKPOINT_EXECUTING_OWNER_CHANGED')
    source_owner = OBSERVATION._nonprotected_source_owner(code)
    require(source_owner.selected_source_pin_v1() is not None, 'CHECKPOINT_FIXED_SELECTION_UNBOUND')
    selected = source_owner._np_selection()
    require(selected.get('profile_id') in (source_owner.OWNED_STDIO_PROFILE,
            getattr(source_owner, 'WINDOW_PROFILE_V2', None)), 'CHECKPOINT_OWNED_STDIO_PROFILE_REQUIRED')
    pointer = selected['pending_owner']
    store, session, owner_id = Path(pointer['store']), pointer['session_id'], pointer['owner_id']
    CORE.load_owner(store, owner_id)
    path = _native_checkpoint_path_v1(store, session, stage)
    index = NATIVE_CHECKPOINT_STAGES_V1.index(stage)
    with CORE.writer_lock(store):
        if os.path.lexists(path):
            records, pins = _read_native_checkpoint_prefix_v1(store, session, owner_id, stage)
            require(records[-1]['selection_sha256'] == source_owner.selected_source_pin_v1()['sha256'] and
                    records[-1]['code_pins'] == code, 'CHECKPOINT_RETRY_SELECTION_OR_CODE_CHANGED')
            return {'status': 'ALREADY_RETAINED_HISTORICAL', 'checkpoint': stage, 'pin': pins[-1],
                    'checkpoint_digest': records[-1]['checkpoint_digest'], 'authority_ceiling': 'NONE'}
        require(not any(os.path.lexists(_native_checkpoint_path_v1(store, session, later))
                        for later in NATIVE_CHECKPOINT_STAGES_V1[index + 1:]), 'CHECKPOINT_SEQUENCE_ALREADY_ADVANCED')
        prior, prior_pins = ([], []) if index == 0 else _read_native_checkpoint_prefix_v1(
            store, session, owner_id, NATIVE_CHECKPOINT_STAGES_V1[index - 1])
        runtime = source_owner._np_runtime(OBSERVATION._nonprotected_observation_view(), code)
        require(runtime[0] == selected, 'CHECKPOINT_SELECTION_CHANGED')
        custody = runtime[1]
        route = source_owner._np_module(selected['episode_owner']['module_pin'], 'route-transaction.py', custody)
        repo, controller = Path(selected['episode_owner']['repository']), selected['episode_owner']['controller']
        with source_owner._as_provider_guard_v1(runtime), custody.held_file(selected['root_source']):
            live = source_owner._as_capture_v1(selected, custody)
            require(live.get('schema') == 'implementaudit.owned-stdio-live-acquisition.v1',
                    'CHECKPOINT_LIVE_PROCESS_CUSTODY_REQUIRED')
            binding = attribution(store, session, owner_id)
            current = route.current_controller(repo, controller)
            state_raw = _pending_state_bytes(state_path(store, session))
            require(state_raw is not None, 'CHECKPOINT_PENDING_STATE_ABSENT')
            state = load(store, session)
            require(_native_checkpoint_json_v1(state_raw) == state and state['source'] is not None and
                    state['source_problem'] is None, 'CHECKPOINT_REGISTERED_SOURCE_REQUIRED')
            observed = scan_source(selected['root_source'], state['source'])
            require(not observed['unresumed_marker'] and observed['bytes'] == state['source']['prefix_bytes'] and
                    observed['sha256'] == state['source']['prefix_sha256'], 'CHECKPOINT_SOURCE_REFRESH_REQUIRED')
            staged = decode(canonical(state))
            refresh(staged)
            require(staged == state, 'CHECKPOINT_COMPLETE_PENDING_REFRESH_REQUIRED')
            _validate_registered_prefix(state['source'])
            episode = None if stage == 'W0' else source_owner._np_episode(runtime)
            exported = None if stage == 'W0' else read_selected_accepted_episode_v1()
            documents = {}
            if exported is not None and exported['status'] == 'AVAILABLE':
                for name in ('candidate', 'qualification', 'episode', 'attestation'):
                    pin = exported['custody'][name]
                    raw, _ = OBSERVATION.artifact(pin, maximum=NATIVE_CHECKPOINT_MAX_V1)
                    documents[name] = {'pin': pin, 'bytes_b64': base64.b64encode(raw).decode('ascii')}
            boundaries = []
            for item in sorted((item for item in state['observations'].values()
                                if item['kind'] == 'COMPLETED_RESUMED_BOUNDARY'),
                               key=lambda item: item['proof']['resume']['offset']):
                proof = item['proof']
                length = proof['resume']['offset'] + proof['resume']['bytes']
                boundaries.append({'scope': _native_checkpoint_scope_v1(item), 'proof': proof,
                    'source_bytes': length, 'source_sha256': _native_checkpoint_prefix_hash_v1(state['source'], length),
                    'compaction_turn': None, 'compaction_turn_evidence': 'NOT_EXPOSED_BY_EXISTING_CAP_PROOF'})
            body = {'schema': NATIVE_CHECKPOINT_SCHEMA_V1, 'checkpoint': stage,
                'owner': {'store': str(store), 'owner_id': owner_id, 'session_id': session,
                          'repository': str(repo), 'controller': controller},
                'code_pins': code, 'selection_sha256': source_owner.selected_source_pin_v1()['sha256'],
                'lifetime': {key: live[key] for key in ('producer_process', 'host_process', 'connection_id')} |
                            {'producer_capture_pin': selected['producer_capture_pin']},
                'binding': binding, 'current_controller': current, 'episode_binding': episode,
                'source_cutoff': state['source'], 'boundaries': boundaries,
                'pending_state_bytes_b64': base64.b64encode(state_raw).decode('ascii'),
                'source_state_sha256': digest(state_raw), 'export': exported, 'custody_documents': documents,
                'observed_wall_ns': time.time_ns(), 'observed_monotonic_ns': time.monotonic_ns(),
                'previous_checkpoint_sha256': prior_pins[-1]['sha256'] if prior_pins else None,
                'captured_currentness': 'VALIDATED_DURING_CAPTURE', 'governor_context_evidence': 'UNPROVED',
                'delegated_cause': 'UNPROVED', 'authority_ceiling': 'NONE'}
            record = _validate_native_checkpoint_v1({**body, 'checkpoint_digest': digest(canonical(body))})
            if prior:
                first, previous = prior[0], prior[-1]
                require(all(record[key] == first[key] for key in
                        ('owner', 'code_pins', 'selection_sha256', 'lifetime', 'binding', 'current_controller')) and
                        source_identity(record['source_cutoff']) == source_identity(first['source_cutoff']) and
                        record['source_cutoff']['prefix_bytes'] >= previous['source_cutoff']['prefix_bytes'] and
                        record['observed_monotonic_ns'] > previous['observed_monotonic_ns'],
                        'CHECKPOINT_ORIGINAL_WITNESS_CHANGED')
                if index >= 2:
                    require(record['episode_binding']['opening_digest'] == prior[1]['episode_binding']['opening_digest'] and
                            record['episode_binding']['host_and_scope'] == prior[1]['episode_binding']['host_and_scope'] and
                            record['boundaries'][0] == prior[1]['boundaries'][0], 'CHECKPOINT_C_OR_OPENING_CHANGED')
            if stage == 'K3':
                require(_native_checkpoint_c_closure_v1(record) == _native_checkpoint_c_closure_v1(prior[2]),
                        'CHECKPOINT_ORIGINAL_C_CLOSURE_CHANGED')
            require(_pending_state_bytes(state_path(store, session)) == state_raw and
                    attribution(store, session, owner_id) == binding and route.current_controller(repo, controller) == current and
                    source_owner._np_selection() == selected and nonprotected_code_identity() == code,
                    'CHECKPOINT_OWNERS_CHANGED_DURING_CAPTURE')
            require(stage == 'W0' or (source_owner._np_episode(runtime) == episode and
                    read_selected_accepted_episode_v1() == exported), 'CHECKPOINT_ROUTE_OR_EXPORT_CHANGED')
            _validate_registered_prefix(state['source'])
            require(scan_source(selected['root_source'], state['source']) == observed,
                    'CHECKPOINT_SOURCE_ADVANCED_DURING_CAPTURE')
        # Owner/provider exit guards have completed. This creates only historical
        # evidence of those completed reads, never a lease spanning the write.
        wire = (json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
        require(len(wire) <= NATIVE_CHECKPOINT_MAX_V1, 'CHECKPOINT_RECORD_BYTE_BOUND')
        CORE.atomic_create_json(path, record)
        if os.name != 'nt':
            descriptor = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        require(_pending_state_bytes(path) == wire, 'CHECKPOINT_WRITE_COMPLETION_UNKNOWN')
        return {'status': 'CAPTURED_MECHANICAL_OPERANDS', 'checkpoint': stage,
                'pin': _native_checkpoint_pin_v1(path, wire), 'checkpoint_digest': record['checkpoint_digest'],
                'governor_context_evidence': 'UNPROVED', 'delegated_cause': 'UNPROVED', 'authority_ceiling': 'NONE'}

DG18_MAINTENANCE_SCHEMA_V1 = 'implementaudit.dg18-maintenance-operation.v1'
DG18_MAINTENANCE_SCHEMA_V2 = 'implementaudit.dg18-maintenance-operation.v2'
DG18_MAINTENANCE_SCHEMA_V3 = 'implementaudit.dg18-maintenance-operation.v3'
DG18_MAINTENANCE_SCHEMA_V4 = 'implementaudit.dg18-maintenance-operation.v4'
DG18_MAINTENANCE_SCHEMA_V5 = 'implementaudit.dg18-maintenance-operation.v5'
DG18_HEALTH_SPEND_SCHEMA_V1 = 'implementaudit.dg18-health-spend.v1'
DG18_EFFECT_SCHEMA_V1 = 'implementaudit.dg18-maintenance-effect.v1'
DG18_MAINTENANCE_REGISTRY_V1 = 'DG18-POST-D-MAINTENANCE'
DG18_MAINTENANCE_STAGES_V1 = {'ARMED': 'W0', 'C_JOINED': 'K2', 'D_HELD': 'K3'}
DG18_MAINTENANCE_MAX_V1 = 256 * 1024
_DG18_REQUEST_SCOPE_V1 = threading.local()


def _dg18_deadline_v1(deadline=None, *, request=False):
    now = time.monotonic()
    require(deadline is None or (type(deadline) in (int, float) and math.isfinite(deadline)),
            'MAINTENANCE_REQUEST_DEADLINE_MALFORMED')
    limit = (deadline if request else min(now + 5, deadline)) if deadline is not None else now + 5
    require(limit > now, 'MAINTENANCE_REQUEST_DEADLINE_EXPIRED')
    return limit


@contextlib.contextmanager
def _dg18_writer_scope_v1(store, *, deadline=None):
    """Reuse only this module's actual thread-owned HSB request lock."""
    scope = getattr(_DG18_REQUEST_SCOPE_V1, 'current', None)
    limit = _dg18_deadline_v1(deadline)
    if scope is not None:
        scope._check()
        require(Path(store).absolute() == scope.context[0].absolute(), 'MAINTENANCE_REQUEST_SCOPE_FOREIGN_STORE')
        yield
        scope._check()
        require(time.monotonic() < limit, 'MAINTENANCE_OWNER_HELPER_DEADLINE_EXPIRED')
    else:
        with CORE.writer_lock(store, deadline=limit):
            yield
            require(time.monotonic() < limit, 'MAINTENANCE_OWNER_HELPER_DEADLINE_EXPIRED')


class _Dg18HealthRequestScopeV1:
    def __init__(self, context, deadline):
        self.context, self.thread, self.active = context, threading.get_ident(), True
        self.deadline = deadline

    def _check(self):
        require(self.active and threading.get_ident() == self.thread and
                getattr(_DG18_REQUEST_SCOPE_V1, 'current', None) is self,
                'MAINTENANCE_REQUEST_SCOPE_CLOSED_OR_FOREIGN')
        require(time.monotonic() < self.deadline, 'MAINTENANCE_REQUEST_DEADLINE_EXPIRED')

    def read_hold_v1(self):
        self._check()
        return _dg18_read_selected_hold_locked_v1(*self.context)

    def spend_once_v1(self, raw, **expected):
        self._check()
        return spend_selected_dg18_health_once_v1(raw, **expected)


@contextlib.contextmanager
def hold_selected_dg18_health_request_v1(*, deadline=None):
    """Hold the existing HSB writer lock through the owned request completion.

    No caller supplies a lock flag, proof, replacement owner or writer. Nested
    DG18 reads/spend on this same thread reuse the actual held lock. Other HSB
    writers remain excluded until the sender exits this context outside its
    ingress lock. Closing uncertainty cannot undo an already durable spend.
    """
    deadline = _dg18_deadline_v1(deadline, request=True)
    context = _dg18_selected_hold_context_v1()
    require(getattr(_DG18_REQUEST_SCOPE_V1, 'current', None) is None, 'MAINTENANCE_REQUEST_SCOPE_ALREADY_HELD')
    with CORE.writer_lock(context[0], deadline=min(deadline, time.monotonic() + 5)):
        scope = _Dg18HealthRequestScopeV1(context, deadline)
        _DG18_REQUEST_SCOPE_V1.current = scope
        try:
            require(scope.read_hold_v1()['status'] == 'D_HELD_MECHANICAL_ONLY', 'MAINTENANCE_REQUEST_REQUIRES_HELD_D')
            yield scope
            require(scope.read_hold_v1()['status'] == 'D_HELD_MECHANICAL_ONLY', 'MAINTENANCE_REQUEST_HOLD_CHANGED')
        finally:
            scope.active = False
            _DG18_REQUEST_SCOPE_V1.current = None


def _validate_dg18_maintenance_v1(value):
    """Closed mechanical prefix of W17, never a health/rotation permission."""
    keys = {'schema', 'registry_id', 'operation_id', 'owner', 'writer_sha256', 'selection_sha256',
            'original_w0', 'state', 'history', 'governor_context_evidence', 'delegated_cause',
            'effect_entitlement', 'interval_guard', 'authority_ceiling', 'record_digest'}
    version = value.get('schema') if type(value) is dict else None
    has_effects = version in (DG18_MAINTENANCE_SCHEMA_V3, DG18_MAINTENANCE_SCHEMA_V4, DG18_MAINTENANCE_SCHEMA_V5)
    has_spend = has_effects or version == DG18_MAINTENANCE_SCHEMA_V2
    require(type(value) is dict and set(value) == keys | ({'health_spend'} if has_spend else set()) |
            ({'effects'} if has_effects else set()) and
            version in (DG18_MAINTENANCE_SCHEMA_V1, DG18_MAINTENANCE_SCHEMA_V2, DG18_MAINTENANCE_SCHEMA_V3, DG18_MAINTENANCE_SCHEMA_V4, DG18_MAINTENANCE_SCHEMA_V5) and value['registry_id'] == DG18_MAINTENANCE_REGISTRY_V1 and
            value['state'] in (*DG18_MAINTENANCE_STAGES_V1, 'STOPPED') and
            value['governor_context_evidence'] == value['delegated_cause'] == 'UNPROVED' and
            value['effect_entitlement'] == value['authority_ceiling'] == 'NONE' and
            value['interval_guard'] == 'NOT_IMPLEMENTED', 'MAINTENANCE_SHAPE_OR_AUTHORITY')
    require(len(canonical(value)) <= DG18_MAINTENANCE_MAX_V1 and value['record_digest'] ==
            digest(canonical({key: item for key, item in value.items() if key != 'record_digest'})),
            'MAINTENANCE_DIGEST_OR_BYTE_BOUND')
    owner = value['owner']
    require(type(owner) is dict and set(owner) == {'store', 'owner_id', 'session_id', 'repository', 'controller'} and
            all(type(item) is str and item for item in owner.values()), 'MAINTENANCE_OWNER_SHAPE')
    OBSERVATION._episode_export_pin(value['original_w0'])
    for name in ('writer_sha256', 'selection_sha256'):
        require(type(value[name]) is str and len(value[name]) == 64 and
                all(char in '0123456789abcdef' for char in value[name]), 'MAINTENANCE_SOURCE_DIGEST')
    origin = {key: value[key] for key in ('registry_id', 'owner', 'writer_sha256', 'selection_sha256', 'original_w0')}
    require(value['operation_id'] == 'sha256:' + digest(canonical(origin)), 'MAINTENANCE_OPERATION_IDENTITY')
    history = value['history']
    require(type(history) is list and 1 <= len(history) <= 4 and all(type(row) is dict for row in history) and
            history[0].get('state') == 'ARMED' and
            [row.get('state') for row in history] ==
            list(DG18_MAINTENANCE_STAGES_V1)[:len(history) - (value['state'] == 'STOPPED')] +
            (['STOPPED'] if value['state'] == 'STOPPED' else []) and
            history[-1]['state'] == value['state'], 'MAINTENANCE_ORDER')
    for row in history:
        require(type(row) is dict and set(row) == {'state', 'checkpoint', 'checkpoint_sha256', 'checkpoint_digest',
                'pending_state_sha256', 'pending_revision', 'pending_scope'} and
                row['checkpoint'] == DG18_MAINTENANCE_STAGES_V1.get(row['state']) and
                type(row['pending_revision']) is int and row['pending_revision'] >= 0,
                'MAINTENANCE_HISTORY_SHAPE')
        for name in ('checkpoint_sha256', 'checkpoint_digest', 'pending_state_sha256'):
            item = row[name]
            require((item is None and row['state'] == 'STOPPED' and name != 'pending_state_sha256') or
                    (type(item) is str and len(item) == 64 and all(char in '0123456789abcdef' for char in item)),
                    'MAINTENANCE_HISTORY_DIGEST')
        OBSERVATION._episode_export_scope(row['pending_scope'])
    if has_spend:
        require(value['state'] in ('D_HELD', 'STOPPED') and any(row['state'] == 'D_HELD' for row in history),
                'MAINTENANCE_SPEND_WITHOUT_D_HELD')
        if value['health_spend'] is not None or version == DG18_MAINTENANCE_SCHEMA_V2:
            _validate_dg18_health_spend_v1(value['health_spend'], value)
    if has_effects:
        effects = value['effects']
        order = ('B1_BOUND', 'HEALTH_PROVED', 'ROTATION_SPENT', 'ROTATED', 'RECEIVED')
        if version in (DG18_MAINTENANCE_SCHEMA_V4, DG18_MAINTENANCE_SCHEMA_V5):
            order += ('AUDIT_READY', 'RELEASED')
        require(type(effects) is list and 1 <= len(effects) <= len(order), 'MAINTENANCE_EFFECT_CELL_BOUND')
        kinds = []
        for cell in effects:
            _validate_dg18_effect_v1(cell, value)
            require(cell['kind'] in order and cell['kind'] not in kinds, 'MAINTENANCE_EFFECT_CELL_REPEATED')
            kinds.append(cell['kind'])
        require(kinds == sorted(kinds, key=order.index),
                'MAINTENANCE_EFFECT_ORDER')
        for child, parent in (('ROTATED', 'ROTATION_SPENT'), ('RECEIVED', 'ROTATED'),
                              ('AUDIT_READY', 'RECEIVED'), ('RELEASED', 'AUDIT_READY')):
            require(child not in kinds or parent in kinds, 'MAINTENANCE_EFFECT_PREDECESSOR_ABSENT')
    return value


def _dg18_maintenance_seal_v1(value):
    body = {key: item for key, item in value.items() if key != 'record_digest'}
    return _validate_dg18_maintenance_v1({**body, 'record_digest': digest(canonical(body))})


def _validate_dg18_effect_v1(cell, operation):
    keys = {'schema', 'kind', 'operation_id', 'original_w0_sha256', 'k3_sha256', 'selection_sha256',
            'pending_before_sha256', 'pending_before_revision', 'operands', 'authority_ceiling', 'record_digest'}
    require(type(cell) is dict and set(cell) == keys and cell['schema'] == DG18_EFFECT_SCHEMA_V1 and
            cell['kind'] in ('B1_BOUND', 'HEALTH_PROVED', 'ROTATION_SPENT', 'ROTATED', 'RECEIVED', 'AUDIT_READY', 'RELEASED') and
            cell['operation_id'] == operation['operation_id'] and
            cell['original_w0_sha256'] == operation['original_w0']['sha256'] and
            cell['selection_sha256'] == operation['selection_sha256'] and cell['authority_ceiling'] == 'NONE' and
            type(cell['pending_before_revision']) is int and cell['pending_before_revision'] >= 0 and
            type(cell['operands']) is dict and 0 < len(canonical(cell['operands'])) <= 32768 and
            cell['record_digest'] == digest(canonical({k:v for k,v in cell.items() if k != 'record_digest'})),
            'MAINTENANCE_EFFECT_CELL_SHAPE')
    for key in ('original_w0_sha256', 'k3_sha256', 'selection_sha256', 'pending_before_sha256'):
        require(type(cell[key]) is str and len(cell[key]) == 64 and
                all(char in '0123456789abcdef' for char in cell[key]), 'MAINTENANCE_EFFECT_CELL_DIGEST')
    expected = {
        'B1_BOUND': {'claim_sha256', 'controller', 'claim_id', 'run_root_identity', 'intent_ref', 'intent_oid',
            'intent_sha256', 'intent_bytes', 'expected_intent_oid', 'receipt_ref', 'predicted_receipt_oid',
            'original_R0', 'invalidation_oid', 'head', 'tree', 'facts_sha256', 'manifest_sha256'},
        'ROTATION_SPENT': {'claim_sha256', 'source_ref', 'ready_oid', 'grant_oid', 'claimed_oid',
            'claimed_sha256', 'claimed_bytes', 'reservation_id', 'transaction_id', 'executor_sha256'},
        'HEALTH_PROVED': {'claim_sha256', 'source_ref', 'ready_oid', 'ready_sha256', 'grant_oid',
            'grant_sha256', 'reservation_id', 'health_spend_digest', 'sender_receipt_sha256',
            'terminal_sha256', 'exact_usage_sha256', 'reported_window_sha256', 'binding_sha256'},
        'ROTATED': {'claim_sha256', 'receipt_token', 'pointer_oid', 'marker_oid', 'epoch_oid',
            'archive_manifest_oid', 'archive_manifest_sha256', 'protected_manifest_sha256',
            'state_sha256', 'roadmap_sha256', 'predecessor_receipt', 'rotation_spend_digest'},
        'RECEIVED': {'claim_sha256', 'receipt_token', 'pointer_oid', 'epoch_oid', 'rotated_digest',
            'receiver_process', 'protected_manifest_sha256', 'archive_manifest_sha256', 'state_sha256', 'roadmap_sha256'},
        'AUDIT_READY': {'claim_sha256', 'receipt_token', 'pointer_oid', 'epoch_oid', 'received_digest',
            'opening_digest', 'open_record_oid', 'open_record_identity', 'host_and_scope_sha256',
            'D', 'D_proof_sha256'},
        'RELEASED': {'claim_sha256', 'receipt_token', 'pointer_oid', 'epoch_oid', 'audit_ready_digest',
            'opening_digest', 'route_record_oid', 'route_satisfaction', 'D', 'child_id',
            'return_digest', 'acceptance_digest', 'join_sha256', 'episode_closure_sha256',
            'pending_scope_sha256', 'state_sha256', 'roadmap_sha256'}}
    if cell['kind'] == 'RELEASED' and operation['schema'] == DG18_MAINTENANCE_SCHEMA_V5:
        expected['RELEASED'].add('release_record')
    require(set(cell['operands']) == expected[cell['kind']], 'MAINTENANCE_EFFECT_OPERANDS_SHAPE')
    return cell


def _dg18_effect_cell_v1(operation, kind):
    return next((cell for cell in operation.get('effects', []) if cell['kind'] == kind), None)


def _dg18_pending_after_hold_v1(state, captured, operation, pins):
    cells = [*operation.get('effects', []), *([operation['health_spend']] if operation.get('health_spend') else [])]
    cells.sort(key=lambda cell: cell['pending_before_revision'])
    for index, cell in enumerate(cells):
        require(cell['pending_before_revision'] == captured['revision'] + 1 + index and
                cell['k3_sha256'] == pins[-1]['sha256'], 'MAINTENANCE_EFFECT_REVISION_OR_K3_CHANGED')
    require(state == {**captured, 'revision': captured['revision'] + 1 + len(cells),
                      'dg18_maintenance': operation}, 'MAINTENANCE_HELD_PENDING_CENSUS_CHANGED')


def _dg18_save_effect_v1(context, state, raw, operation, pins, kind, operands):
    store, session = context[:2]
    old = _dg18_effect_cell_v1(operation, kind)
    if old is not None:
        require(old['operands'] == operands, 'MAINTENANCE_EFFECT_ALREADY_BOUND_CONFLICT')
        return old, False
    require(operation['state'] == 'D_HELD', 'MAINTENANCE_EFFECT_REQUIRES_HELD_D')
    body = {'schema': DG18_EFFECT_SCHEMA_V1, 'kind': kind, 'operation_id': operation['operation_id'],
            'original_w0_sha256': operation['original_w0']['sha256'], 'k3_sha256': pins[-1]['sha256'],
            'selection_sha256': operation['selection_sha256'], 'pending_before_sha256': digest(raw),
            'pending_before_revision': state['revision'], 'operands': operands, 'authority_ceiling': 'NONE'}
    cell = {**body, 'record_digest': digest(canonical(body))}
    version = (DG18_MAINTENANCE_SCHEMA_V5 if kind == 'RELEASED' or operation['schema'] == DG18_MAINTENANCE_SCHEMA_V5 else
               DG18_MAINTENANCE_SCHEMA_V4 if kind == 'AUDIT_READY' or
               operation['schema'] == DG18_MAINTENANCE_SCHEMA_V4 else DG18_MAINTENANCE_SCHEMA_V3)
    state['dg18_maintenance'] = _dg18_maintenance_seal_v1({**operation, 'schema': version,
        'health_spend': operation.get('health_spend'), 'effects': [*operation.get('effects', []), cell]})
    require(_pending_state_bytes(state_path(store, session)) == raw, 'MAINTENANCE_PENDING_CHANGED_BEFORE_EFFECT_BINDING')
    save(store, state)
    require(load(store, session) == state, 'MAINTENANCE_EFFECT_BINDING_COMPLETION_UNKNOWN')
    return cell, True


def _dg18_maintenance_anchors_v1(store, session, owner, operation, stage=None):
    """Check immutable retained originals; this does not revive their currentness."""
    if stage is None:
        stage = next(row['checkpoint'] for row in reversed(operation['history']) if row['checkpoint'] is not None)
    records, pins = _read_native_checkpoint_prefix_v1(store, session, owner, stage)
    if operation is not None:
        first = records[0]
        require(operation['owner'] == first['owner'] and operation['original_w0'] == pins[0] and
                operation['selection_sha256'] == first['selection_sha256'] and operation['writer_sha256'] ==
                first['code_pins'][str(Path('implementaudit/scripts/compaction-audit-pending.py'))],
                'MAINTENANCE_ORIGINAL_WITNESS_CHANGED')
        by_stage = {record['checkpoint']: (record, pin) for record, pin in zip(records, pins)}
        for row in operation['history']:
            if row['checkpoint'] is None:
                continue
            require(row['checkpoint'] in by_stage, 'MAINTENANCE_HISTORY_OUTSIDE_CAPTURE_PREFIX')
            record, pin = by_stage[row['checkpoint']]
            state = _native_checkpoint_pending_v1(record)
            require(row['checkpoint_sha256'] == pin['sha256'] and row['checkpoint_digest'] == record['checkpoint_digest'] and
                    row['pending_state_sha256'] == record['source_state_sha256'] and row['pending_revision'] == state['revision'] and
                    row['pending_scope'] == outstanding(state), 'MAINTENANCE_CAPTURE_OR_PENDING_CHANGED')
    return records, pins


def _dg18_maintenance_selected_v1(store, session, owner):
    code = nonprotected_code_identity()
    require(code[str(Path('implementaudit/scripts/compaction-audit-pending.py'))] == _CAP_LOAD_IDENTITY_V1[2],
            'CHECKPOINT_EXECUTING_OWNER_CHANGED')
    source_owner = OBSERVATION._nonprotected_source_owner(code)
    require(source_owner.selected_source_pin_v1() is not None, 'MAINTENANCE_FIXED_SELECTION_REQUIRED')
    selected = source_owner._np_selection()
    require(selected.get('profile_id') in (source_owner.OWNED_STDIO_PROFILE, getattr(source_owner, 'WINDOW_PROFILE_V2', None)) and
            selected['pending_owner'] == {'store': str(store), 'session_id': session, 'owner_id': owner},
            'MAINTENANCE_FIXED_OWNER_MISMATCH')
    return code, source_owner, selected


def _dg18_maintenance_live_bookends_v1(store, session, owner, state, state_raw, record, code, source_owner, selected):
    """Validate one transition's owner reads; no lasting lease or native request."""
    require(record['code_pins'] == code and record['selection_sha256'] == source_owner.selected_source_pin_v1()['sha256'] and
            _native_checkpoint_pending_v1(record) == state, 'MAINTENANCE_CAPTURE_NOT_CURRENT_PENDING_STATE')
    runtime = source_owner._np_runtime(OBSERVATION._nonprotected_observation_view(), code)
    require(runtime[0] == selected, 'MAINTENANCE_SELECTION_CHANGED')
    route = source_owner._np_module(selected['episode_owner']['module_pin'], 'route-transaction.py', runtime[1])
    with source_owner._as_provider_guard_v1(runtime), runtime[1].held_file(selected['root_source']):
        live = source_owner._as_capture_v1(selected, runtime[1])
        require(live.get('schema') == 'implementaudit.owned-stdio-live-acquisition.v1' and record['lifetime'] ==
                {key: live[key] for key in ('producer_process', 'host_process', 'connection_id')} |
                {'producer_capture_pin': selected['producer_capture_pin']}, 'MAINTENANCE_ORIGINAL_LIVE_LIFETIME_CHANGED')
        def owners():
            require(attribution(store, session, owner) == record['binding'] and
                    route.current_controller(Path(selected['episode_owner']['repository']), selected['episode_owner']['controller']) ==
                    record['current_controller'] and source_owner._np_selection() == selected and nonprotected_code_identity() == code,
                    'MAINTENANCE_ORIGINAL_OWNERS_CHANGED')
            require(_pending_state_bytes(state_path(store, session)) == state_raw, 'MAINTENANCE_PENDING_CHANGED')
        owners()
        observed = scan_source(selected['root_source'], state['source'])
        require(not observed['unresumed_marker'] and observed['bytes'] == state['source']['prefix_bytes'] and
                observed['sha256'] == state['source']['prefix_sha256'], 'MAINTENANCE_SOURCE_REFRESH_REQUIRED')
        staged = decode(canonical(state))
        refresh(staged)
        require(staged == state, 'MAINTENANCE_COMPLETE_PENDING_REFRESH_REQUIRED')
        _validate_registered_prefix(state['source'])
        if record['checkpoint'] != 'W0':
            require(source_owner._np_episode(runtime) == record['episode_binding'] and
                    read_selected_accepted_episode_v1() == record['export'], 'MAINTENANCE_ORIGINAL_EPISODE_CHANGED')
        owners()
        require(scan_source(selected['root_source'], state['source']) == observed, 'MAINTENANCE_SOURCE_ADVANCED')


def _dg18_maintenance_result_v1(operation, status):
    return {'status': status, 'operation': operation, 'effect_entitlement': 'NONE',
            'current_route_authority': 'NONE', 'interval_guard': 'NOT_IMPLEMENTED', 'authority_ceiling': 'NONE'}


def _dg18_maintenance_held_scope_v1(store, state, owner=None):
    """Derive the persistent D denial from owner records; never grant an effect.

    Called inside the existing HSB writer lock. K3 protects D before the separate
    D_HELD update; even before K3, the armed owner's refreshed second physical
    boundary cannot be assigned or consumed. STOPPED does not release that debt.
    Absence is legacy only when no retained capture records an armed operation.
    This store invariant is not the missing cross-owner native interval guard.
    """
    session = state['session_id']
    operation = state.get('dg18_maintenance')
    latest = next((stage for stage in reversed(NATIVE_CHECKPOINT_STAGES_V1)
                   if os.path.lexists(_native_checkpoint_path_v1(store, session, stage))), None)
    if latest is None:
        require(operation is None, 'MAINTENANCE_HOLD_CAPTURE_MISSING')
        return None
    owner = CORE.load_owner(store, owner)['owner_id']
    records, pins = _read_native_checkpoint_prefix_v1(store, session, owner, latest)
    captured = [_native_checkpoint_pending_v1(record).get('dg18_maintenance') for record in records]
    if operation is None:
        require(not any(item is not None for item in captured), 'MAINTENANCE_HOLD_RECORD_MISSING')
        return None
    _dg18_maintenance_anchors_v1(store, session, owner, operation)
    for old in captured:
        if old is not None:
            require(operation['operation_id'] == old['operation_id'] and
                    operation['history'][:len(old['history'])] == old['history'],
                    'MAINTENANCE_HOLD_OPERATION_FORK')
    require(source_identity(state['source']) == source_identity(records[0]['source_cutoff']),
            'MAINTENANCE_HOLD_SOURCE_CHANGED')
    complete = sorted((item for item in state['observations'].values()
                       if item['kind'] == 'COMPLETED_RESUMED_BOUNDARY'),
                      key=lambda item: item['proof']['resume']['offset'])
    if latest == 'K3':
        held = records[-1]['boundaries'][1]
        item = state['observations'].get(held['scope']['id'])
        require(item is not None and _native_checkpoint_scope_v1(item) == held['scope'] and
                item['proof'] == held['proof'],
                'MAINTENANCE_HELD_D_CHANGED')
        scope = held['scope']
        if _dg18_effect_cell_v1(operation, 'AUDIT_READY') is not None:
            _dg18_d_audit_assignment_v1(state, operation, scope)
            return scope
        require(item['consumed_version'] < scope['version'], 'MAINTENANCE_HELD_D_CHANGED')
    elif len(complete) > 1:
        # W0 has no physical compaction. Preserve the first C's existing path;
        # the second proved boundary is withheld until its exact K3 is captured.
        item = complete[1]
        require(item['proof']['source'] == source_identity(records[0]['source_cutoff']) and
                item['id'] == 'boundary-' + digest(canonical(item['proof'])) and
                item['consumed_version'] == 0, 'MAINTENANCE_HELD_D_CHANGED')
        if len(records) > 1:
            require(_native_checkpoint_scope_v1(complete[0]) == records[1]['boundaries'][0]['scope'] and
                    complete[0]['proof'] == records[1]['boundaries'][0]['proof'],
                    'MAINTENANCE_HOLD_C_CHANGED')
        scope = _native_checkpoint_scope_v1(item)
    else:
        return None
    require(not scope_owners(state, scope['id']), 'MAINTENANCE_HELD_D_ASSIGNED')
    return scope


def _dg18_require_unheld_scope_v1(held, scope, *, audit=None, assignment=None):
    if held is not None and any(item['id'] == held['id'] for item in scope):
        require(type(audit) is _Dg18AuditScopeV1, 'MAINTENANCE_D_SCOPE_HELD')
        audit.check_v1(scope, assignment)


def _validate_dg18_health_spend_v1(value, operation):
    fields = {'schema', 'effect', 'disposition', 'delivery', 'operation_id', 'original_w0_sha256',
              'k3_sha256', 'selection_sha256', 'lifetime_sha256', 'pending_before_sha256',
              'pending_before_revision', 'request', 'authority_ceiling', 'record_digest'}
    require(type(value) is dict and set(value) == fields and value['schema'] == DG18_HEALTH_SPEND_SCHEMA_V1 and
            value['effect'] == 'HEALTH_TURN' and value['disposition'] == 'SPENT_BEFORE_QUEUE' and
            value['delivery'] == 'UNKNOWN' and value['authority_ceiling'] == 'NONE' and
            value['operation_id'] == operation['operation_id'] and
            value['original_w0_sha256'] == operation['original_w0']['sha256'] and
            value['selection_sha256'] == operation['selection_sha256'] and
            type(value['pending_before_revision']) is int and value['pending_before_revision'] >= 0 and
            value['record_digest'] == digest(canonical({k:v for k,v in value.items() if k != 'record_digest'})),
            'MAINTENANCE_HEALTH_SPEND_SHAPE')
    for key in ('k3_sha256', 'selection_sha256', 'lifetime_sha256', 'pending_before_sha256'):
        require(type(value[key]) is str and len(value[key]) == 64 and
                all(c in '0123456789abcdef' for c in value[key]), 'MAINTENANCE_HEALTH_SPEND_DIGEST')
    request = value['request']
    require(type(request) is dict and set(request) == {'wire_bytes', 'wire_sha256', 'rpc_id', 'method',
            'thread_id', 'model', 'params_sha256'} and request['method'] == 'turn/start' and
            type(request['wire_bytes']) is int and 0 < request['wire_bytes'] <= 256 * 1024 and
            type(request['rpc_id']) is int and request['rpc_id'] > 0 and
            all(type(request[key]) is str and request[key] for key in ('thread_id', 'model')),
            'MAINTENANCE_HEALTH_REQUEST_SHAPE')
    for key in ('wire_sha256', 'params_sha256'):
        require(type(request[key]) is str and len(request[key]) == 64 and
                all(c in '0123456789abcdef' for c in request[key]), 'MAINTENANCE_HEALTH_REQUEST_DIGEST')
    return value


def _dg18_health_request_v1(raw, selected):
    require(type(raw) is bytes and 0 < len(raw) <= 256 * 1024, 'MAINTENANCE_HEALTH_WIRE_BOUND')
    value = _native_checkpoint_json_v1(raw)
    require(type(value) is dict and set(value) == {'method', 'id', 'params'} and
            value['method'] == 'turn/start' and type(value['id']) is int and value['id'] > 0,
            'MAINTENANCE_HEALTH_RPC_SHAPE')
    params = value['params']
    model = selected.get('window_activation', {}).get('host', {}).get('model')
    require(type(model) is str and model and type(params) is dict and
            set(params) == {'model', 'threadId', 'input'} and params['model'] == model and
            params['threadId'] == selected['root_thread_id'], 'MAINTENANCE_HEALTH_SELECTED_SUBJECT')
    items = params['input']
    require(type(items) is list and len(items) == 1 and type(items[0]) is dict and
            set(items[0]) == {'type', 'text'} and items[0]['type'] == 'text' and
            type(items[0]['text']) is str and 0 < len(items[0]['text'].encode('utf-8')) <= 4096,
            'MAINTENANCE_HEALTH_INPUT_BOUND')
    return {'wire_bytes': len(raw), 'wire_sha256': digest(raw), 'rpc_id': value['id'], 'method': 'turn/start',
            'thread_id': params['threadId'], 'model': model, 'params_sha256': digest(canonical(params))}


def _dg18_selected_owner_context_v1():
    code = nonprotected_code_identity()
    require(code[str(Path('implementaudit/scripts/compaction-audit-pending.py'))] == _CAP_LOAD_IDENTITY_V1[2],
            'CHECKPOINT_EXECUTING_OWNER_CHANGED')
    source_owner = OBSERVATION._nonprotected_source_owner(code)
    require(source_owner.selected_source_pin_v1() is not None, 'MAINTENANCE_FIXED_SELECTION_REQUIRED')
    selected = source_owner._np_selection()
    pointer = selected['pending_owner']
    store, session, owner = Path(pointer['store']), pointer['session_id'], pointer['owner_id']
    require(source_owner.selected_source_pin_v1()['sha256'], 'MAINTENANCE_FIXED_OWNER_MISMATCH')
    CORE.load_owner(store, owner)
    return store, session, owner, code, source_owner, selected


def _dg18_selected_hold_context_v1():
    context = _dg18_selected_owner_context_v1()
    source_owner, selected = context[-2:]
    require(selected.get('profile_id') in (source_owner.OWNED_STDIO_PROFILE,
            getattr(source_owner, 'WINDOW_PROFILE_V2', None)), 'MAINTENANCE_FIXED_OWNER_MISMATCH')
    return context


def _dg18_mechanical_hold_locked_v1(context):
    """Original owner/physical D census, valid even during canonical invalidation."""
    store, session, owner, code, source_owner, selected = context
    raw = _pending_state_bytes(state_path(store, session))
    state = load(store, session)
    _dg18_maintenance_held_scope_v1(store, state, owner)
    operation = state.get('dg18_maintenance')
    if operation is None:
        return raw, state, None, None, [], []
    records, pins = _dg18_maintenance_anchors_v1(store, session, owner, operation)
    require(records[0]['code_pins'] == code and records[0]['selection_sha256'] ==
            source_owner.selected_source_pin_v1()['sha256'], 'MAINTENANCE_ORIGINAL_SOURCE_SELECTION_CHANGED')
    staged = decode(canonical(state))
    refresh(staged)
    complete = [item for item in staged['observations'].values() if item['kind'] == 'COMPLETED_RESUMED_BOUNDARY']
    require(not any(item['kind'] == 'AMBIGUOUS_MARKER_GROUP' for item in staged['observations'].values()) and
            (staged['source_problem'] is None or (not complete and
             staged['source_problem'] == 'COMPACTION_MARKER_WITHOUT_PROVED_RESUME')),
            'MAINTENANCE_HOLD_SOURCE_UNRESOLVED')
    held = _dg18_maintenance_held_scope_v1(store, staged, owner)
    require(_pending_state_bytes(state_path(store, session)) == raw and
            source_owner._np_selection() == selected and nonprotected_code_identity() == code,
            'MAINTENANCE_ORIGINAL_OWNER_CHANGED_DURING_READ')
    return raw, state, operation, held, records, pins


def read_selected_dg18_operation_profile_v1(*, deadline=None, claim_owner=None):
    """Positive legacy absence or source-owned D denial, never an effect grant.

    This point reader does not require canonical VALID/R1 state. A newer sender
    cannot disguise an existing operation by selecting an older profile for its
    same pending store: the immutable original selection must still match.
    """
    deadline = _dg18_deadline_v1(deadline)
    context = _dg18_selected_owner_context_v1()
    with _dg18_writer_scope_v1(context[0], deadline=deadline):
        prior = load(context[0], context[1]).get('dg18_maintenance')
        if prior is not None and _dg18_effect_cell_v1(prior, 'RELEASED') is not None:
            records, _ = _dg18_maintenance_anchors_v1(*context[:3], prior)
            require(records[0]['code_pins'] == context[3] and records[0]['selection_sha256'] ==
                    context[-2].selected_source_pin_v1()['sha256'], 'MAINTENANCE_ORIGINAL_SOURCE_SELECTION_CHANGED')
            claim, expected = _dg18_selected_claim_v1(context, claim_owner)
            with _dg18_claim_effect_owner_v1(context, claim, **expected) as canonical_owner:
                ref, oid = _dg18_require_denial_v1(claim, canonical_owner, prior, records[0])
                result = claim.projection_helper()._hot_projection_module.read_retained_dg18_discharge_v1(
                    claim, canonical_owner, oid)
                if result is not None:
                    require(result['operation_id'] == prior['operation_id'], 'MAINTENANCE_DISCHARGE_FOREIGN_OPERATION')
                    return result
        _, _, operation, held, records, _ = _dg18_mechanical_hold_locked_v1(context)
        claim, expected = _dg18_selected_claim_v1(context, claim_owner)
        if operation is None:
            _dg18_checked_effect_absence_v1(context, None, records, claim, **expected)
        else:
            with _dg18_claim_effect_owner_v1(context, claim, **expected) as canonical_owner:
                _dg18_require_denial_v1(claim, canonical_owner, operation, records[0])
        result = {'schema': 'implementaudit.dg18-maintenance-profile.v1',
                  'status': 'NO_DG18_MAINTENANCE_HOLD', 'authority_ceiling': 'NONE'}
        if held is not None:
            result.update(status='DG18_MAINTENANCE_D_DENIAL', operation_id=operation['operation_id'],
                          state=operation['state'], selection_sha256=records[0]['selection_sha256'],
                          profile_id=context[-1]['profile_id'], D=held)
        return result


def _dg18_effect_inventory_v1(context):
    raw, state, operation, held, records, pins = _dg18_mechanical_hold_locked_v1(context)
    if held is None:
        return raw, state, operation, None, records, pins
    require(operation['state'] == 'D_HELD' and records[-1]['checkpoint'] == 'K3',
            'MAINTENANCE_EFFECT_CAPTURE_INCOMPLETE_OR_STOPPED')
    _dg18_pending_after_hold_v1(state, _native_checkpoint_pending_v1(records[-1]), operation, pins)
    staged = decode(canonical(state))
    refresh(staged)
    require(staged['observations'] == state['observations'] and staged['assignments'] == state['assignments'] and
            outstanding(staged) == outstanding(state) and state['active_child'] is None,
            'MAINTENANCE_EFFECT_PENDING_OR_CHILD_CHANGED')
    return raw, state, operation, held, records, pins


def _dg18_read_pre_d_locked_v1(context, claim_owner=None):
    """Original pre-D mechanical interval, never a child/model permission."""
    store, session, owner, code, source_owner, selected = context
    raw, state, operation, held, _, _ = _dg18_mechanical_hold_locked_v1(context)
    require(operation is not None and operation['state'] in ('ARMED','C_JOINED') and held is None,
            'MAINTENANCE_PRE_D_ORIGINAL_PREFIX_REQUIRED')
    observed = decode(canonical(state))
    refresh(observed)
    require(observed['source_problem'] is None and observed['observations'] == state['observations'] and
            observed['assignments'] == state['assignments'], 'MAINTENANCE_PRE_D_REFRESH_OR_SOURCE_UNRESOLVED')
    complete = sorted((row for row in observed['observations'].values() if row['kind'] == 'COMPLETED_RESUMED_BOUNDARY'),
                      key=lambda row:row['proof']['resume']['offset'])
    require(len(complete) <= 1 and not any(row['kind'] == 'AMBIGUOUS_MARKER_GROUP' for row in observed['observations'].values()),
            'MAINTENANCE_PRE_D_SECOND_BOUNDARY_OR_AMBIGUITY')
    stage = 'K2' if operation['state'] == 'C_JOINED' else 'K1' if complete else 'W0'
    records, pins = _read_native_checkpoint_prefix_v1(store,session,owner,stage)
    first = records[0]
    require(pins[0] == operation['original_w0'] and first['code_pins'] == code and first['selection_sha256'] ==
            source_owner.selected_source_pin_v1()['sha256'], 'MAINTENANCE_PRE_D_ORIGINAL_W0_CHANGED')
    c = None if not complete else _native_checkpoint_scope_v1(complete[0])
    if c is None:
        require(operation['state'] == 'ARMED' and not state['assignments'] and state['active_child'] is None,
                'MAINTENANCE_PRE_C_HAS_CHILD_OR_LATER_STATE')
    else:
        require(records[-1]['boundaries'][0]['scope'] == c and records[-1]['boundaries'][0]['proof'] == complete[0]['proof'],
                'MAINTENANCE_PRE_D_C_CAPTURE_CHANGED')
        require((complete[0]['consumed_version'] == c['version']) == (operation['state'] == 'C_JOINED'),
                'MAINTENANCE_PRE_D_C_JOIN_STAGE_REQUIRED')
    claim, expected = _dg18_selected_claim_v1(context,claim_owner)
    runtime = source_owner._np_runtime(OBSERVATION._nonprotected_observation_view(),code)
    require(runtime[0] == selected, 'MAINTENANCE_PRE_D_SELECTION_CHANGED')
    route = source_owner._np_module(selected['episode_owner']['module_pin'],'route-transaction.py',runtime[1])
    with _dg18_claim_effect_owner_v1(context,claim,**expected) as canonical_owner, source_owner._as_provider_guard_v1(runtime), \
            contextlib.ExitStack() as views:
        _dg18_require_denial_v1(claim,canonical_owner,operation,first)
        predecessor = claim.resolve_predecessor(canonical_owner)
        require(predecessor['receipt_ref']+'@'+predecessor['receipt_oid'] == first['current_controller']['continuity_receipt'],
                'MAINTENANCE_PRE_D_ORIGINAL_R0_CHANGED')
        binding = attribution(store,session,owner)
        current = route.current_controller(canonical_owner['repo'],canonical_owner['controller'])
        require(binding == first['binding'] and current == first['current_controller'],
                'MAINTENANCE_PRE_D_ORIGINAL_CURRENTNESS_CHANGED')
        live = source_owner._as_capture_v1(selected,runtime[1])
        lifetime = {key:live[key] for key in ('producer_process','host_process','connection_id')} | {
            'producer_capture_pin':selected['producer_capture_pin']}
        require(live.get('schema') == 'implementaudit.owned-stdio-live-acquisition.v1' and lifetime == first['lifetime'],
                'MAINTENANCE_PRE_D_ORIGINAL_LIFETIME_CHANGED')
        opening = current_route = child = accepted_child = closure = export_digest = None
        if c is not None:
            view = views.enter_context(route.current_route_observation_v1(canonical_owner['repo'],canonical_owner['controller']))
            scope = _native_checkpoint_json_v1(view.scope_bytes())
            opening = _native_checkpoint_json_v1(view.opening_bytes())
            current_route = scope['route']
            require(current_route['decision'] == 'REQUIRED' and current_route['route_state'] in
                    (('OPEN','RETURNED','SATISFIED') if operation['state'] == 'C_JOINED' else ('OPEN','RETURNED')) and
                    opening['opening_digest'] == records[1]['episode_binding']['opening_digest'] and
                    opening['host_and_scope'] == records[1]['episode_binding']['host_and_scope'] and
                    opening['selected_child_role'] == 'audit-state', 'MAINTENANCE_PRE_D_C_ROUTE_NOT_EXACT')
            assigned = [row for row in state['assignments'].values() if any(item['id'] == c['id'] for item in row['scope'])]
            require(len(assigned) <= 1 and all(row['scope'] == [c] for row in assigned),
                    'MAINTENANCE_PRE_D_C_ASSIGNMENT_SCOPE_CHANGED')
            if assigned and operation['state'] != 'C_JOINED':
                source = assigned[0].get('observation_source',{})
                child = source.get('actual_child_identity')
                require(type(child) is dict and child.get('thread_id') == assigned[0]['child_id'] and
                        source.get('_source_profile_code_pins') == code and
                        source.get('canonical_episode_binding',{}).get('opening_digest') == opening['opening_digest'],
                        'MAINTENANCE_PRE_D_C_CHILD_NOT_SOURCE_BOUND')
            if operation['state'] == 'C_JOINED':
                exported = read_selected_accepted_episode_v1()
                require(exported['status'] == 'AVAILABLE' and _native_checkpoint_c_closure_v1({'export':exported}) ==
                        _native_checkpoint_c_closure_v1(records[-1]), 'MAINTENANCE_PRE_D_ACCEPTED_C_CHANGED')
                child = exported['episode']['actual_child_identity']
                accepted_child = child['thread_id']
                closure = digest(canonical(_native_checkpoint_c_closure_v1(records[-1])))
                export_digest = exported['export_digest']
        result = {'schema':'implementaudit.dg18-pre-d-lifecycle.v1',
            'status':'C_JOINED' if operation['state'] == 'C_JOINED' else 'C_AUDIT_PENDING' if c else 'PRE_C_ARMED',
            'authority_ceiling':'NONE','effect_entitlement':'NONE','governor_context_evidence':'UNPROVED','delegated_cause':'UNPROVED',
            'operation_id':operation['operation_id'],'state':operation['state'],'selection_sha256':operation['selection_sha256'],
            'w0_pin':pins[0],'w0_digest':first['checkpoint_digest'],'lifetime':lifetime,
            'original_binding':first['binding'],'original_current_controller':first['current_controller'],
            'current_binding':binding,'current_controller':current,'pending_state_sha256':digest(raw),
            'pending_revision':state['revision'],'pending_scope':outstanding(state),'C':c,
            'current_route':current_route,'opening':opening,'actual_child_identity':child,
            'accepted_child_thread_id':accepted_child,'accepted_c_closure_sha256':closure,'accepted_export_digest':export_digest}
        require(_pending_state_bytes(state_path(store,session)) == raw and attribution(store,session,owner) == binding and
                source_owner._np_selection() == selected and nonprotected_code_identity() == code and
                route.current_controller(canonical_owner['repo'],canonical_owner['controller']) == current,
                'MAINTENANCE_PRE_D_OWNER_CHANGED_DURING_READ')
        again = claim.resolve_predecessor(canonical_owner)
        require(again['receipt_ref']+'@'+again['receipt_oid'] == predecessor['receipt_ref']+'@'+predecessor['receipt_oid'],
                'MAINTENANCE_PRE_D_R0_CHANGED_DURING_READ')
    return result, {'state_raw':raw,'source':observed['source'],'claim':claim,'expected':expected,
        'binding':binding,'current':current,'lifetime':lifetime,'selected':selected}


def read_selected_dg18_pre_d_lifecycle_v1(*, deadline=None, claim_owner=None):
    deadline = _dg18_deadline_v1(deadline)
    context = _dg18_selected_owner_context_v1()
    with _dg18_writer_scope_v1(context[0],deadline=deadline):
        return _dg18_read_pre_d_locked_v1(context,claim_owner)[0]


class _Dg18PreDLifecycleScopeV1(_Dg18HealthRequestScopeV1):
    def __init__(self, context, deadline, claim_owner):
        super().__init__(context,deadline)
        self.claim_owner = claim_owner
        self.original = None

    def read_lifecycle_v1(self):
        self._check()
        result, original = _dg18_read_pre_d_locked_v1(self.context,self.claim_owner)
        if self.original is None:
            self.original = original
        return result

    def close_v1(self):
        """Bookend the original interval, without granting another request.

        A real C/D may arrive during the request. Preserve the original prefix
        and owner facts; the next send must use the strict refreshed reader.
        """
        self._check()
        store,session,owner,code,source_owner,selected = self.context
        before = self.original
        require(before is not None and _pending_state_bytes(state_path(store,session)) == before['state_raw'] and
                attribution(store,session,owner) == before['binding'] and source_owner._np_selection() == selected and
                nonprotected_code_identity() == code, 'MAINTENANCE_PRE_D_HELD_OWNER_CHANGED')
        source = before['source']
        require(OBSERVATION.identity(physical(source['path']).stat()) == source['physical'] and
                _native_checkpoint_prefix_hash_v1(source,source['prefix_bytes']) == source['prefix_sha256'],
                'MAINTENANCE_PRE_D_ORIGINAL_PREFIX_CHANGED')
        runtime = source_owner._np_runtime(OBSERVATION._nonprotected_observation_view(),code)
        require(runtime[0] == selected, 'MAINTENANCE_PRE_D_SELECTION_CHANGED')
        route = source_owner._np_module(selected['episode_owner']['module_pin'],'route-transaction.py',runtime[1])
        with _dg18_claim_effect_owner_v1(self.context,before['claim'],**before['expected']) as canonical_owner, \
                source_owner._as_provider_guard_v1(runtime):
            current = route.current_controller(canonical_owner['repo'],canonical_owner['controller'])
            live = source_owner._as_capture_v1(selected,runtime[1])
            lifetime = {key:live[key] for key in ('producer_process','host_process','connection_id')} | {
                'producer_capture_pin':selected['producer_capture_pin']}
            predecessor = before['claim'].resolve_predecessor(canonical_owner)
            require(current == before['current'] and lifetime == before['lifetime'] and
                    predecessor['receipt_ref']+'@'+predecessor['receipt_oid'] == current['continuity_receipt'],
                    'MAINTENANCE_PRE_D_HELD_LIFETIME_OR_R0_CHANGED')


@contextlib.contextmanager
def hold_selected_dg18_pre_d_lifecycle_v1(*, deadline=None, claim_owner=None):
    deadline = _dg18_deadline_v1(deadline,request=True)
    context = _dg18_selected_owner_context_v1()
    require(getattr(_DG18_REQUEST_SCOPE_V1,'current',None) is None, 'MAINTENANCE_REQUEST_SCOPE_ALREADY_HELD')
    with CORE.writer_lock(context[0],deadline=min(deadline,time.monotonic()+5)):
        scope = _Dg18PreDLifecycleScopeV1(context,deadline,claim_owner)
        _DG18_REQUEST_SCOPE_V1.current = scope
        try:
            scope.read_lifecycle_v1()
            yield scope
            scope.close_v1()
        finally:
            scope.active = False
            _DG18_REQUEST_SCOPE_V1.current = None


def _dg18_selected_claim_v1(context, claim_owner=None):
    """Acquire the fixed companion or verify the already executing owner."""
    store, session, owner, code, source_owner, selected = context
    pin = selected.get('producer_dependencies', {}).get('claim-run-rotation.py')
    require(type(pin) is dict, 'MAINTENANCE_SELECTED_CLAIM_ABSENT')
    if claim_owner is None:
        runtime = source_owner._np_runtime(OBSERVATION._nonprotected_observation_view(), code)
        require(runtime[0] == selected and callable(getattr(runtime[3], 'load_live_claim_v1', None)),
                'MAINTENANCE_SELECTED_CLAIM_ABSENT')
        claim_owner = runtime[3].load_live_claim_v1(pin,
            lambda value, bound: source_owner._np_read_pin(value, bound, runtime[1]))
    require(getattr(claim_owner, '_CLAIM_LOAD_IDENTITY_V1', None) == (pin['path'], pin['bytes'], pin['sha256']),
            'MAINTENANCE_EXECUTING_CLAIM_NOT_SELECTED')
    raw = claim_owner._verify_claim_load_identity_v1()
    require(len(raw) == pin['bytes'] and digest(raw) == pin['sha256'], 'MAINTENANCE_EXECUTING_CLAIM_BYTES_CHANGED')
    current = claim_owner.discover(selected['episode_owner']['controller'])
    return claim_owner, {'claim_source_sha256': pin['sha256'], 'controller': current['controller'],
        'claim_id': current['claim_id'], 'explicit_run_root': str(current['run_root'])}


@contextlib.contextmanager
def _dg18_claim_effect_owner_v1(context, claim_owner, *, claim_source_sha256, controller, claim_id, explicit_run_root):
    """Reuse the executing selected CLAIM, never import a caller-selected writer."""
    store, session, owner, code, source_owner, selected = context
    pin = selected.get('producer_dependencies', {}).get('claim-run-rotation.py')
    require(type(pin) is dict and set(pin) == {'path', 'bytes', 'sha256'} and
            claim_source_sha256 == pin['sha256'] and
            getattr(claim_owner, '_CLAIM_LOAD_IDENTITY_V1', None) == (pin['path'], pin['bytes'], pin['sha256']),
            'MAINTENANCE_EXECUTING_CLAIM_NOT_SELECTED')
    verifier = getattr(claim_owner, '_verify_claim_load_identity_v1', None)
    require(callable(verifier) and verifier.__globals__.get('_CLAIM_LOAD_IDENTITY_V1') ==
            claim_owner._CLAIM_LOAD_IDENTITY_V1, 'MAINTENANCE_EXECUTING_CLAIM_NOT_SELECTED')
    repo = Path(selected['episode_owner']['repository'])
    require(controller == selected['episode_owner']['controller'] and Path.cwd().resolve(strict=True) == repo,
            'MAINTENANCE_CLAIM_SELECTED_REPOSITORY')
    with claim_owner.PinnedFile(Path(pin['path']), max_bytes=512 * 1024) as held, \
            claim_owner._CUSTODY.git_scope(repo, claim_owner.fixed_git(), claim_owner.git_environment()):
        require(held.read() == verifier() and len(held.read()) == pin['bytes'] and digest(held.read()) == pin['sha256'],
                'MAINTENANCE_EXECUTING_CLAIM_BYTES_CHANGED')
        canonical_owner = claim_owner.discover(controller)
        require(canonical_owner['repo'] == repo and canonical_owner['controller'] == controller and
                canonical_owner['claim_id'] == claim_id and str(canonical_owner['run_root']) == explicit_run_root,
                'MAINTENANCE_EXPECTED_CLAIM_SUBJECT_CHANGED')
        binding = attribution(store, session, owner)
        require(binding['repository_identity'] == str(repo) and binding['controller_id'] == controller and
                binding['claim_id'] == claim_id and binding['explicit_run_root'] == explicit_run_root,
                'MAINTENANCE_ACTUAL_HSB_SUBJECT_CHANGED')
        yield canonical_owner
        require(attribution(store, session, owner) == binding and source_owner._np_selection() == selected and
                nonprotected_code_identity() == code and held.read() == verifier(),
                'MAINTENANCE_CLAIM_OR_SELECTION_CHANGED')
        held.verify()


_DG18_ADOPTION_SCHEMA_V1 = 'implementaudit.dg18-staged-owner-adoption.v1'
_DG18_ADOPTION_READ_ISSUER_V1 = object()
_DG18_ADOPTION_DOCUMENTS_V1 = {
    'instrument_sha256': '897c8c2bd7b1b808a8f36c0adbaa88970e0aa5a53fb79b1ea472134c9a28be46',
    'amendment_sha256': 'a7c836cea356829443dc5fba622434e5214da2103c903464d3fe8573d99c9992',
    'maintenance_design_sha256': '3b3891a23bec5180300cd3b725371220f9669923c471ed1c2c50571c7df227d9'}
_DG18_ADOPTION_RULES_V1 = {
    'participant': 'EXACT_ACTUAL_STARTUP_THREAD_AND_ORIGINAL_PROCESS_PIPE',
    'operation': 'CAP_DERIVED_ORIGINAL_W0_C_JOIN_AND_UNCONSUMED_D',
    'B1': 'EXISTING_CLAIM_TYPED_UPDATE_WITH_GENUINE_ADMITTED_BOUNDARY',
    'health': 'ONE_ORIGINAL_SENDER_TOOL_FREE_TURN_SPENT_BEFORE_QUEUE',
    'window': 'EXISTING_SELECTED_ISSUER_AND_ACTUAL_UNEXTENDED_DEADLINE',
    'rotation': 'EXISTING_CLAIM_RCS_CAS_TRIGGER_PAYOFF_AND_RESOURCE_LIMITS',
    'receiving': 'NAMED_ACTUAL_INDEPENDENT_CONTEXT_BEFORE_RECEIVING',
    'D_open': 'ONCE_AFTER_ACTUAL_ACCEPTING_ROTATION_AND_RECEIVING',
    'release': 'EXACT_D_ACCEPTED_JOIN_AND_ACTUAL_SATISFIED_ROUTE',
    'uncertainty': 'RECONCILE_ACTUAL_EFFECTS_WITHOUT_RESEND_OR_NEW_ALLOWANCE',
    'ordinary_effects': 'NONE'}


def _dg18_adoption_source_binding_v1(context):
    """Bind the fixed source without making adoption and selection a pin cycle.

    CLAIM already admits the source template with exactly its one existing
    OWNED_STDIO_SELECTION_PIN literal normalized. No other byte is normalized;
    the adoption pins the other actual native code and actual CLAIM companion.
    """
    import ast
    _, _, _, code, source_owner, selected = context
    key = 'implementaudit/scripts/compaction-source-owner-codex-app.py'
    path = Path(source_owner.__file__).absolute()
    require(key in code and source_owner.OWNED_STDIO_SELECTION_PIN == source_owner.selected_source_pin_v1()
            and selected.get('profile_id') == source_owner.WINDOW_PROFILE_V2,
            'DG18_ADOPTION_REQUIRES_EXISTING_WINDOW_OWNER_SELECTION')
    raw, _ = OBSERVATION.artifact({'path':str(path), 'bytes':path.stat().st_size,
        'sha256':code[key]}, maximum=512 * 1024)
    declarations = [node for node in ast.parse(raw).body if isinstance(node, ast.Assign)
        and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == 'OWNED_STDIO_SELECTION_PIN']
    require(len(declarations) == 1, 'DG18_ADOPTION_SOURCE_SELECTOR_SHAPE')
    value = declarations[0].value
    require(ast.literal_eval(value) == source_owner.selected_source_pin_v1(),
            'DG18_ADOPTION_EXECUTING_SOURCE_SELECTOR_CHANGED')
    rows = raw.splitlines(keepends=True)
    start = sum(map(len, rows[:value.lineno - 1])) + value.col_offset
    end = sum(map(len, rows[:value.end_lineno - 1])) + value.end_col_offset
    claim = selected.get('producer_dependencies', {}).get('claim-run-rotation.py')
    require(type(claim) is dict and set(claim) == {'path','bytes','sha256'},
            'DG18_ADOPTION_SELECTED_CLAIM_ABSENT')
    return {'source_owner_template_sha256':digest(raw[:start] + b'None' + raw[end:]),
        'native_code_sha256':{name:value for name,value in code.items() if name != key},
        'claim_source_pin':decode(canonical(claim))}


def _dg18_validate_adoption_v1(raw, selection, source_binding, canonical_owner, participant_session):
    """Receive an adopted decision, never synthesize the still missing census.

    The caller is this fixed owner's held reader. A public file/path, proof bag,
    signature field or legacy window entitlement is not an argument here.
    """
    require(type(raw) is bytes and 0 < len(raw) <= 32768, 'DG18_ADOPTION_BYTE_BOUND')
    value = _native_checkpoint_json_v1(raw)
    keys = {'schema','decision','effect','issuer','documents','source_binding','subject',
            'governor','rules','not_before_unix_ms','expires_unix_ms'}
    require(type(value) is dict and set(value) == keys and canonical(value) == raw
            and value['schema'] == _DG18_ADOPTION_SCHEMA_V1 and value['decision'] == 'ADOPTED'
            and value['effect'] == 'ADOPT_EXACT_STAGED_DG18_RULES_ONLY'
            and value['issuer'] == selection['issuer'], 'DG18_ADOPTION_DECISION_OR_ISSUER')
    require(value['documents'] == _DG18_ADOPTION_DOCUMENTS_V1 and value['rules'] == _DG18_ADOPTION_RULES_V1,
            'DG18_ADOPTION_EXACT_DOCUMENTS_OR_RULES_CHANGED')
    require(value['source_binding'] == source_binding, 'DG18_ADOPTION_SOURCE_BINDING_CHANGED')
    expected = {'repository':str(canonical_owner['repo']), 'controller':canonical_owner['controller'],
        'claim_id':canonical_owner['claim_id'], 'run_root_identity':canonical_owner['run_root_identity'],
        'explicit_run_root':str(canonical_owner['run_root'])}
    require(value['subject'] == expected, 'DG18_ADOPTION_CANONICAL_SUBJECT_CHANGED')
    governor = value['governor']
    require(type(governor) is dict and set(governor) == {
        'host_id','host_session_id','transcript_admissibility','record_profile'}
        and all(type(governor[key]) is str and 0 < len(governor[key]) <= 256
                for key in ('host_id','host_session_id'))
        and governor['host_id'] != 'codex' and governor['host_session_id'] != participant_session
        and governor['transcript_admissibility'] == 'ADMITTED_FOR_IDENTIFIED_ROOT_SESSION_ONLY',
        'DG18_ADOPTION_GOVERNOR_IDENTITY_OR_ADMISSIBILITY')
    # No received non-Codex raw transcript/census profile exists in this source
    # set. Null honestly leaves the stage input unbound. An invented schema or
    # a supplied "complete" assertion cannot silently become a supported one.
    require(governor['record_profile'] is None, 'DG18_GOVERNOR_TRANSCRIPT_PROFILE_UNADMITTED')
    start, end = value['not_before_unix_ms'], value['expires_unix_ms']
    require(type(start) is int and type(end) is int and 0 <= start < end < 2**63
            and start <= time.time_ns() // 1000000 < end, 'DG18_ADOPTION_NOT_CURRENT')
    return value


class _Dg18AdoptionReadV1:
    """Nonserializable thread-local read lifetime; it grants no effect."""
    __slots__ = ('_thread','_active','_receipt')

    def __init__(self, issuer, value, pin):
        require(issuer is _DG18_ADOPTION_READ_ISSUER_V1, 'DG18_ADOPTION_FOREIGN_READ_ISSUER')
        self._thread, self._active = threading.get_ident(), True
        self._receipt = canonical({'schema':'implementaudit.dg18-adoption-read.v1',
            'status':'EXACT_SOURCE_BOUND_ADOPTION_RECEIVED_GOVERNOR_PROFILE_UNBOUND',
            'decision_pin':pin, 'issuer':value['issuer'], 'documents':value['documents'],
            'subject':value['subject'], 'governor':value['governor'],
            'source_binding_sha256':digest(canonical(value['source_binding'])),
            'effect_entitlement':'NONE', 'authority_ceiling':'NONE',
            'native_requests_sent':0, 'pending_changed':False,
            'missing_stage_input':'ADMITTED_NON_CODEX_RAW_TRANSCRIPT_CUSTODY_AND_W0_THROUGH_D_CENSUS_PROFILE'})

    def receipt_bytes_v1(self):
        require(self._active and self._thread == threading.get_ident(), 'DG18_ADOPTION_READ_CLOSED_OR_FOREIGN_THREAD')
        return self._receipt

    def __reduce_ex__(self, protocol):
        raise TypeError('DG18_ADOPTION_LIFETIME_CANNOT_BE_SERIALIZED_OR_COPIED')


@contextlib.contextmanager
def _dg18_hold_adoption_v1(context, canonical_owner):
    """Read only the existing independently selected prestart decision pin."""
    _, session, _, code, source_owner, selected = context
    selection = selected.get('dg18_maintenance_adoption')
    require(type(selection) is dict and set(selection) == {'issuer','decision_pin'}, 'DG18_ADOPTION_UNBOUND')
    require(type(selection['issuer']) is str and 0 < len(selection['issuer']) <= 256,
            'DG18_ADOPTION_ISSUER_SHAPE')
    pin = selection['decision_pin']
    require(type(pin) is dict and set(pin) == {'path','bytes','sha256'}
            and type(pin['path']) is str and Path(pin['path']).is_absolute()
            and type(pin['bytes']) is int and 0 < pin['bytes'] <= 32768
            and type(pin['sha256']) is str and re.fullmatch('[0-9a-f]{64}',pin['sha256']),
            'DG18_ADOPTION_FIXED_PIN_SHAPE')
    source_binding = _dg18_adoption_source_binding_v1(context)
    custody = source_owner.selected_custody_v1(selected)
    with custody.held_file(pin['path'], allow_append=False) as stream:
        raw = stream.read(32769)
        require(len(raw) == pin['bytes'] and digest(raw) == pin['sha256'], 'DG18_ADOPTION_FIXED_BYTES_CHANGED')
        value = _dg18_validate_adoption_v1(raw, selection, source_binding, canonical_owner, session)
        read = _Dg18AdoptionReadV1(_DG18_ADOPTION_READ_ISSUER_V1, value, decode(canonical(pin)))
        try:
            yield read
            read.receipt_bytes_v1()
            stream.seek(0)
            require(stream.read(32769) == raw and source_owner._np_selection() == selected
                    and nonprotected_code_identity() == code
                    and _dg18_adoption_source_binding_v1(context) == source_binding,
                    'DG18_ADOPTION_OWNER_OR_BYTES_CHANGED_DURING_READ')
            _dg18_validate_adoption_v1(raw, selection, source_binding, canonical_owner, session)
        finally:
            read._active = False


def read_selected_dg18_adoption_v1(*, deadline=None):
    """Receive selected adoption; no caller identity/path and no effect grant."""
    context = _dg18_selected_owner_context_v1()
    with _dg18_writer_scope_v1(context[0], deadline=deadline):
        claim, expected = _dg18_selected_claim_v1(context)
        with _dg18_claim_effect_owner_v1(context, claim, **expected) as canonical_owner, \
                _dg18_hold_adoption_v1(context, canonical_owner) as read:
            raw = read.receipt_bytes_v1()
    return decode(raw)


def _dg18_require_effect_entitlement_v1(kind, context, canonical_owner, operation, operands):
    """A selected adoption is necessary but is not the absent governor witness.

    Legacy selections retain their exact refusal. Received checkpoint/operation
    schemas stay UNPROVED; neither this source nor adoption relabels them. The
    concrete missing raw-host profile is refused after real adoption receiving.
    """
    require(kind in ('B1','ROTATION','ROTATION_ARCHIVE','D_AUDIT','D_RELEASE'),
            'DG18_UNKNOWN_MAINTENANCE_EFFECT')
    if context[-1].get('dg18_maintenance_adoption') is None:
        raise Refusal('DG18_' + kind + '_EFFECT_ENTITLEMENT_UNPROVED')
    with _dg18_hold_adoption_v1(context, canonical_owner) as read:
        read.receipt_bytes_v1()
        raise Refusal('DG18_' + kind + '_GOVERNOR_TRANSCRIPT_PROFILE_UNADMITTED')


def _dg18_effect_absence_v1():
    return {'status': 'NO_DG18_MAINTENANCE_HOLD', 'authority_ceiling': 'NONE', 'effect_entitlement': 'NONE'}


def _dg18_read_claim_blob_v1(claim, repo, oid, maximum=1024 * 1024):
    require(type(oid) is str and claim.OID.fullmatch(oid), 'MAINTENANCE_OWNER_BLOB_IDENTITY')
    require(claim.git(repo, 'cat-file', '-t', oid).decode().strip() == 'blob', 'MAINTENANCE_OWNER_OBJECT_NOT_BLOB')
    size = int(claim.git(repo, 'cat-file', '-s', oid))
    require(0 < size <= maximum, 'MAINTENANCE_OWNER_BLOB_BYTE_BOUND')
    raw = claim.read_blob(repo, oid)
    require(type(raw) is bytes and len(raw) == size, 'MAINTENANCE_OWNER_BLOB_SIZE_CHANGED')
    return raw


def _dg18_checked_effect_absence_v1(context, operation, records, claim_owner, **expected):
    # A latch-first crash can leave no CAP operation. Absence of that operation
    # is not evidence that the canonical denial was never issued.
    with _dg18_claim_effect_owner_v1(context, claim_owner, **expected) as canonical_owner:
        if operation is None:
            ref = 'refs/implementaudit/dg18-maintenance-denials/' + canonical_owner['controller']
            require(claim_owner.read_ref(canonical_owner['repo'], ref) is None,
                    'MAINTENANCE_CANONICAL_DENIAL_ORPHAN')
        else:
            _dg18_require_denial_v1(claim_owner, canonical_owner, operation, records[0])
    return _dg18_effect_absence_v1()


def _dg18_denial_material_v1(claim_owner, canonical_owner, operation, first):
    return {'schema': 'implementaudit.dg18-maintenance-denial.v1', 'authority_ceiling': 'NONE',
        'operation_id': operation['operation_id'],
        'owner': {'repository': str(canonical_owner['repo']), 'controller': canonical_owner['controller'],
            'claim_id': canonical_owner['claim_id'], 'run_root_identity': canonical_owner['run_root_identity'],
            'explicit_run_root': str(canonical_owner['run_root']), 'pending_owner': operation['owner']},
        'original_w0': operation['original_w0'], 'w0_digest': first['checkpoint_digest'],
        'selection_sha256': operation['selection_sha256'], 'writer_sha256': operation['writer_sha256'],
        'original_R0': first['current_controller']['continuity_receipt'],
        'controller_oid': first['current_controller']['controller_record_oid']}


def _dg18_require_denial_v1(claim_owner, canonical_owner, operation, first):
    ref = 'refs/implementaudit/dg18-maintenance-denials/' + canonical_owner['controller']
    oid = claim_owner.read_ref(canonical_owner['repo'], ref)
    require(oid is not None, 'MAINTENANCE_CANONICAL_DENIAL_ABSENT')
    claim_owner.require_anchor(canonical_owner, oid)
    expected = claim_owner.canonical(_dg18_denial_material_v1(claim_owner, canonical_owner, operation, first))
    raw = _dg18_read_claim_blob_v1(claim_owner, canonical_owner['repo'], oid, 256 * 1024)
    if raw != expected:
        terminal = claim_owner.decode_json(raw)
        require(terminal.get('schema') == 'implementaudit.dg18-maintenance-denial.v2' and
                terminal.get('operation') == operation and _dg18_effect_cell_v1(operation, 'RELEASED') is not None and
                terminal.get('original_denial_oid') == claim_owner._typed_blob_oid(expected) and
                _dg18_read_claim_blob_v1(claim_owner, canonical_owner['repo'], terminal['original_denial_oid'],
                    256 * 1024) == expected, 'MAINTENANCE_CANONICAL_DENIAL_FOREIGN_OR_CHANGED')
        claim_owner.require_anchor(canonical_owner, terminal['original_denial_oid'])
    else:
        require(claim_owner._typed_blob_oid(expected) == oid, 'MAINTENANCE_CANONICAL_DENIAL_FOREIGN_OR_CHANGED')
    return ref, oid


@contextlib.contextmanager
def _dg18_arm_claim_latch_v1(context, operation, first, *, existing=False):
    """Install denial before ARM while retaining the existing nonblocking lease.

    Both stores keep their original writers. The CLAIM CAS lands first; a crash
    before the CAP write leaves a deliberate deny-only orphan, never an absent
    operation inferred from a missing selector. No path clears this latch.
    The existing rotation lease is nonblocking, so HSB ownership cannot invert
    into a wait on a publisher already waiting for HSB.
    """
    store, session, owner, code, source_owner, selected = context
    runtime = source_owner._np_runtime(OBSERVATION._nonprotected_observation_view(), code)
    pin = selected.get('producer_dependencies', {}).get('claim-run-rotation.py')
    require(runtime[0] == selected and type(pin) is dict and
            callable(getattr(runtime[3], 'load_live_claim_v1', None)), 'MAINTENANCE_ARM_SELECTED_CLAIM_ABSENT')
    claim = runtime[3].load_live_claim_v1(pin, lambda value, bound: source_owner._np_read_pin(value, bound, runtime[1]))
    subject = first['current_controller']
    with _dg18_claim_effect_owner_v1(context, claim, claim_source_sha256=pin['sha256'],
            controller=subject['controller_id'], claim_id=subject['claim_id'],
            explicit_run_root=subject['explicit_run_root']) as canonical_owner, claim.rotation_lease(canonical_owner):
        predecessor = claim.resolve_predecessor(canonical_owner)
        token = predecessor['receipt_ref'] + '@' + predecessor['receipt_oid']
        require(token == subject['continuity_receipt'] and canonical_owner['controller_oid'] ==
                subject['controller_record_oid'], 'MAINTENANCE_ARM_ORIGINAL_CANONICAL_OWNER_CHANGED')
        ref = 'refs/implementaudit/dg18-maintenance-denials/' + canonical_owner['controller']
        old = claim.read_ref(canonical_owner['repo'], ref)
        if old is None:
            require(not existing, 'MAINTENANCE_CANONICAL_DENIAL_ABSENT')
            wire = claim.canonical(_dg18_denial_material_v1(claim, canonical_owner, operation, first))
            oid = claim.write_blob(canonical_owner, wire)
            updates = claim.retention_updates(canonical_owner, [oid])
            updates[ref] = (oid, None)
            claim.update_refs(canonical_owner, updates, claim.predecessor_guards(canonical_owner, predecessor))
        _, oid = _dg18_require_denial_v1(claim, canonical_owner, operation, first)
        yield {'ref': ref, 'oid': oid}
        _dg18_require_denial_v1(claim, canonical_owner, operation, first)


def bind_selected_dg18_publication_v1(intent_bytes, *, claim_owner, claim_source_sha256, controller,
        claim_id, explicit_run_root, intent_ref, expected_intent_oid, receipt_ref):
    """Durably bind the actual NEW typed intent before cleanup/T1/T2.

    The existing CLAIM lease, expected-old refs and receipt CAS remain the sole
    publication/recovery authority. An exact cell retry is reconciliation only;
    neither the cell nor this API manufactures B1 entitlement or currentness.
    Matching already-retained intents are recovered by CLAIM without this call.
    """
    require(type(intent_bytes) is bytes and 0 < len(intent_bytes) <= 1024 * 1024,
            'MAINTENANCE_PUBLICATION_INTENT_BOUND')
    context = _dg18_selected_owner_context_v1()
    with _dg18_writer_scope_v1(context[0]):
        raw, state, operation, held, records, pins = _dg18_effect_inventory_v1(context)
        expected = dict(claim_source_sha256=claim_source_sha256, controller=controller,
                        claim_id=claim_id, explicit_run_root=explicit_run_root)
        if held is None:
            return _dg18_checked_effect_absence_v1(context, operation, records, claim_owner, **expected)
        with _dg18_claim_effect_owner_v1(context, claim_owner, **expected) as canonical_owner:
            _dg18_require_denial_v1(claim_owner, canonical_owner, operation, records[0])
            typed = claim_owner._load_typed_pair_module()
            intent = claim_owner.decode_json(intent_bytes)
            require(claim_owner.canonical(intent) == intent_bytes, 'MAINTENANCE_PUBLICATION_INTENT_NOT_CANONICAL')
            typed.check_intent_record(intent, controller, claim_id, canonical_owner['run_root_identity'], intent['target_epoch'])
            original = records[0]['current_controller']['continuity_receipt']
            require(intent['schema'] == typed.INTENT_SCHEMA and intent['kind'] == 'UPDATE' and
                    intent['predecessor']['kind'] == 'RECEIPT' and intent['predecessor']['reference'] == original and
                    intent['controller_oid'] == canonical_owner['controller_oid'] and
                    intent_ref == claim_owner._typed_publication_ref(canonical_owner, intent['target_epoch']) and
                    receipt_ref == claim_owner.receipt_ref(canonical_owner, intent['target_epoch']) and
                    intent['supersedes_intent_oid'] == expected_intent_oid,
                    'MAINTENANCE_PUBLICATION_ORIGINAL_OR_TARGET_CHANGED')
            prior = claim_owner.read_receipt(canonical_owner, original)
            require(intent['target_epoch'] == claim_owner.next_epoch(prior['continuity_epoch']) and
                    all(intent['predecessor'][key] == prior[key] for key in ('state_sha256', 'roadmap_sha256')),
                    'MAINTENANCE_PUBLICATION_NOT_EXACT_ORIGINAL_SUCCESSOR')
            repo = canonical_owner['repo']
            require(claim_owner.read_ref(repo, intent_ref) == expected_intent_oid and
                    claim_owner.read_ref(repo, receipt_ref) is None and
                    claim_owner.read_ref(repo, canonical_owner['invalidation_ref']) == intent['invalidation_oid'] and
                    claim_owner.git(repo, 'rev-parse', 'HEAD').decode().strip() == intent['head'] and
                    claim_owner.git(repo, 'rev-parse', 'HEAD^{tree}').decode().strip() == intent['tree'],
                    'MAINTENANCE_PUBLICATION_EXPECTED_OLD_CHANGED')
            operands = {'claim_sha256': claim_source_sha256, 'controller': controller, 'claim_id': claim_id,
                'run_root_identity': canonical_owner['run_root_identity'], 'intent_ref': intent_ref,
                'intent_oid': claim_owner._typed_blob_oid(intent_bytes), 'intent_sha256': digest(intent_bytes),
                'intent_bytes': len(intent_bytes), 'expected_intent_oid': expected_intent_oid, 'receipt_ref': receipt_ref,
                'predicted_receipt_oid': intent['candidate']['predicted_receipt_oid'], 'original_R0': original,
                'invalidation_oid': intent['invalidation_oid'], 'head': intent['head'], 'tree': intent['tree'],
                'facts_sha256': intent['candidate']['facts_sha256'], 'manifest_sha256': intent['candidate']['manifest_sha256']}
            old = _dg18_effect_cell_v1(operation, 'B1_BOUND')
            if old is not None:
                require(old['operands'] == operands, 'MAINTENANCE_PUBLICATION_ALREADY_BOUND_CONFLICT')
                return {'status': 'RETAINED_BINDING_RECONCILE_UNDER_OWNER_CAS', 'binding': old,
                        'authority_ceiling': 'NONE', 'effect_entitlement': 'NONE'}
            _dg18_require_effect_entitlement_v1('B1', context, canonical_owner, operation, operands)
        cell, first = _dg18_save_effect_v1(context, state, raw, operation, pins, 'B1_BOUND', operands)
        require(first, 'MAINTENANCE_PUBLICATION_BINDING_NOT_FIRST')
        return {'status': 'PUBLICATION_BINDING_RECORDED', 'binding': cell,
                'authority_ceiling': 'NONE', 'effect_entitlement': 'NONE'}


def spend_selected_dg18_rotation_once_v1(claimed_bytes, *, claim_owner, claim_source_sha256, controller,
        claim_id, explicit_run_root, source_ref, expected_source_oid, grant_oid):
    """Bind the existing READY -> CLAIMED reservation before its blob/CAS.

    A changed executor/transaction is a conflict even if READY still exists
    after an uncertain write. No CAP record restores READY or retries a native
    effect. Actual CLAIM source/grant validation and CAS remain authoritative.
    """
    require(type(claimed_bytes) is bytes and 0 < len(claimed_bytes) <= 1024 * 1024,
            'MAINTENANCE_ROTATION_CLAIM_BOUND')
    context = _dg18_selected_owner_context_v1()
    with _dg18_writer_scope_v1(context[0]):
        raw, state, operation, held, records, pins = _dg18_effect_inventory_v1(context)
        expected = dict(claim_source_sha256=claim_source_sha256, controller=controller,
                        claim_id=claim_id, explicit_run_root=explicit_run_root)
        if held is None:
            return _dg18_checked_effect_absence_v1(context, operation, records, claim_owner, **expected)
        with _dg18_claim_effect_owner_v1(context, claim_owner, **expected) as canonical_owner:
            _dg18_require_denial_v1(claim_owner, canonical_owner, operation, records[0])
            claimed = claim_owner.decode_json(claimed_bytes)
            require(claim_owner.canonical(claimed) == claimed_bytes, 'MAINTENANCE_ROTATION_CLAIM_NOT_CANONICAL')
            refs = claim_owner.native_input_revision_refs_v1(canonical_owner)
            require(source_ref == refs['source'] and claimed.get('ready_oid') == expected_source_oid and
                    claimed.get('phase') == 'CLAIMED', 'MAINTENANCE_ROTATION_SOURCE_IDENTITY')
            operands = {'claim_sha256': claim_source_sha256, 'source_ref': source_ref, 'ready_oid': expected_source_oid,
                'grant_oid': grant_oid, 'claimed_oid': claim_owner._typed_blob_oid(claimed_bytes),
                'claimed_sha256': digest(claimed_bytes), 'claimed_bytes': len(claimed_bytes),
                'reservation_id': claimed['reservation_id'], 'transaction_id': claimed['transaction_id'],
                'executor_sha256': digest(canonical(claimed['executor']))}
            old = _dg18_effect_cell_v1(operation, 'ROTATION_SPENT')
            if old is not None:
                require(old['operands'] == operands, 'MAINTENANCE_ROTATION_ALREADY_SPENT_CONFLICT')
                return {'status': 'ALREADY_SPENT_READBACK_ONLY', 'rotation_spend': old,
                        'authority_ceiling': 'NONE', 'effect_entitlement': 'NONE'}
            repo = canonical_owner['repo']
            require(claim_owner.read_ref(repo, refs['source']) == expected_source_oid and
                    claim_owner.read_ref(repo, refs['grant']) == grant_oid, 'MAINTENANCE_ROTATION_EXPECTED_OLD_CHANGED')
            ready_raw = _dg18_read_claim_blob_v1(claim_owner, repo, expected_source_oid)
            grant_raw = _dg18_read_claim_blob_v1(claim_owner, repo, grant_oid)
            ready, grant = claim_owner.decode_json(ready_raw), claim_owner.decode_json(grant_raw)
            projected = {key:value for key,value in claimed.items() if key not in ('executor', 'transaction_id', 'ready_oid')}
            projected['phase'] = 'READY'
            require(projected == ready and claim_owner._typed_blob_oid(ready_raw) == expected_source_oid and
                    claim_owner._typed_blob_oid(grant_raw) == grant_oid, 'MAINTENANCE_ROTATION_NOT_EXACT_READY')
            health = _dg18_effect_cell_v1(operation, 'HEALTH_PROVED')
            require(health is not None and health['operands']['ready_oid'] == expected_source_oid and
                    health['operands']['grant_oid'] == grant_oid and
                    health['operands']['reservation_id'] == claimed['reservation_id'],
                    'MAINTENANCE_ROTATION_EXACT_HEALTH_RESULT_ABSENT')
            native = claim_owner.projection_helper().native_inputs_module_v1()
            claim_owner._validate_native_revision_v1(canonical_owner, ready, grant, native)
            claim_owner._validate_native_revision_v1(canonical_owner, claimed, grant, native, claimed=True)
            _dg18_require_effect_entitlement_v1('ROTATION', context, canonical_owner, operation, operands)
        cell, first = _dg18_save_effect_v1(context, state, raw, operation, pins, 'ROTATION_SPENT', operands)
        require(first, 'MAINTENANCE_ROTATION_SPEND_NOT_FIRST')
        return {'status': 'FIRST_ROTATION_SPEND_RECORDED', 'rotation_spend': cell,
                'authority_ceiling': 'NONE', 'effect_entitlement': 'NONE'}


def read_selected_dg18_rotation_hold_v1(*, claim_owner, claim_source_sha256, controller, claim_id, explicit_run_root):
    """Check before the first existing archive write, including byte-only paths."""
    context = _dg18_selected_owner_context_v1()
    with _dg18_writer_scope_v1(context[0]):
        _, _, operation, held, records, _ = _dg18_effect_inventory_v1(context)
        expected = dict(claim_source_sha256=claim_source_sha256, controller=controller,
                        claim_id=claim_id, explicit_run_root=explicit_run_root)
        if held is None:
            return _dg18_checked_effect_absence_v1(context, operation, records, claim_owner, **expected)
        with _dg18_claim_effect_owner_v1(context, claim_owner, **expected) as canonical_owner:
            _dg18_require_denial_v1(claim_owner, canonical_owner, operation, records[0])
            _dg18_require_effect_entitlement_v1('ROTATION_ARCHIVE', context, canonical_owner, operation,
                                                {'D': held, 'rotation_spend': _dg18_effect_cell_v1(operation, 'ROTATION_SPENT')})
        return {'status': 'D_HELD_MECHANICAL_ONLY', 'operation_id': operation['operation_id'],
                'authority_ceiling': 'NONE', 'effect_entitlement': 'NONE'}


def record_selected_dg18_health_proved_v1(runtime, producer, executing_source_owner, claim_owner,
                                        preparation, *, deadline=None):
    """Receive the installed sender's completion and actual READY/grant.

    No JSON proof or success boolean is accepted. The selected source owner
    authenticates its existing preparation/producer; its gate derives the
    actual RPC/start-reply/terminal/closing-read association. Q1/Q4 remain
    unproved. The caller holds this CAP instance's HSB scope from before READY
    CAS until this write, and releases HSB before yielding to a consumer.
    """
    deadline = _dg18_deadline_v1(deadline)
    context = _dg18_selected_owner_context_v1()
    with _dg18_writer_scope_v1(context[0], deadline=deadline):
        raw, state, operation, held, records, pins = _dg18_effect_inventory_v1(context)
        require(held is not None and operation.get('health_spend') is not None,
                'MAINTENANCE_HEALTH_RESULT_WITHOUT_SPENT_REQUEST')
        selected = context[-1]
        require(runtime[0] == selected and executing_source_owner._np_selection() == selected and
                executing_source_owner.selected_source_pin_v1() == context[-2].selected_source_pin_v1(),
                'MAINTENANCE_HEALTH_EXECUTING_SOURCE_NOT_SELECTED')
        owned_runtime = context[-2]._np_runtime(OBSERVATION._nonprotected_observation_view(), context[3])
        require(owned_runtime[0] == selected, 'MAINTENANCE_HEALTH_FIXED_RUNTIME_CHANGED')
        source_path = Path(executing_source_owner.__file__).absolute()
        source_sha = context[3][str(Path('implementaudit/scripts/compaction-source-owner-codex-app.py'))]
        source_raw = context[-2]._np_read_pin({'path': str(source_path), 'bytes': source_path.stat().st_size,
            'sha256': source_sha}, 512 * 1024, owned_runtime[1])
        reader = getattr(executing_source_owner, 'read_prepared_dg18_health_completion_v1', None)
        fixed_reader = getattr(context[-2], 'read_prepared_dg18_health_completion_v1', None)
        prepared = getattr(executing_source_owner, '_prepared_rotation_producer_v1', None)
        fixed_prepared = getattr(context[-2], '_prepared_rotation_producer_v1', None)
        require(callable(reader) and reader.__globals__ is executing_source_owner.__dict__ and
                callable(fixed_reader) and reader.__code__ == fixed_reader.__code__ and
                callable(prepared) and callable(fixed_prepared) and prepared.__code__ == fixed_prepared.__code__ and
                digest(source_raw) == source_sha, 'MAINTENANCE_HEALTH_RESULT_OWNER_INTERFACE_ABSENT')
        completion = reader(owned_runtime, producer, claim_owner, preparation)
        require(type(completion) is dict and set(completion) == {'schema', 'operation_id', 'selection_sha256',
                'k3_pin', 'lifetime', 'request', 'thread_id', 'turn_id', 'start_reply', 'terminal',
                'closing_read_sha256', 'closing_read_ordinal', 'raw_epoch', 'authority_ceiling'} and
                completion['schema'] == 'implementaudit.dg18-owned-health-completion.v1' and
                completion['authority_ceiling'] == 'NONE' and completion['operation_id'] == operation['operation_id'] and
                completion['selection_sha256'] == operation['selection_sha256'] and completion['k3_pin'] == pins[-1] and
                completion['lifetime'] == records[0]['lifetime'] and
                completion['request'] == operation['health_spend']['request'] and
                completion['thread_id'] == selected['root_thread_id'] and
                len(canonical(completion)) <= 2 * 1024 * 1024, 'MAINTENANCE_HEALTH_COMPLETION_CHANGED_OR_BOUND')
        claim, expected = _dg18_selected_claim_v1(context, claim_owner)
        with _dg18_claim_effect_owner_v1(context, claim, **expected) as canonical_owner:
            _dg18_require_denial_v1(claim, canonical_owner, operation, records[0])
            refs = claim.native_input_revision_refs_v1(canonical_owner)
            heads = claim.read_refs(canonical_owner['repo'], refs.values())
            require(all(heads[refs[key]] is not None for key in ('source', 'grant')), 'MAINTENANCE_HEALTH_READY_ABSENT')
            ready_raw = _dg18_read_claim_blob_v1(claim, canonical_owner['repo'], heads[refs['source']])
            grant_raw = _dg18_read_claim_blob_v1(claim, canonical_owner['repo'], heads[refs['grant']])
            ready, grant = claim.decode_json(ready_raw), claim.decode_json(grant_raw)
            require(ready.get('schema') == 'implementaudit.native-rotation-source.v5' and ready.get('phase') == 'READY',
                    'MAINTENANCE_HEALTH_RESULT_REQUIRES_CURRENT_WINDOW_READY')
            claim._validate_native_revision_v1(canonical_owner, ready, grant,
                                              claim.projection_helper().native_inputs_module_v1())
            require(ready['preparation']['request_oid'] == preparation.request_oid and
                    ready['binding']['thread_id'] == ready['terminal_receipt']['thread'] == completion['thread_id'] and
                    ready['binding']['turn_id'] == ready['terminal_receipt']['turn'] == completion['turn_id'] and
                    ready['producer_process'] == records[0]['lifetime']['producer_process'] and
                    ready['host_process'] == records[0]['lifetime']['host_process'],
                    'MAINTENANCE_HEALTH_READY_NOT_EXACT_SENT_TURN')
            operands = {'claim_sha256': expected['claim_source_sha256'], 'source_ref': refs['source'],
                'ready_oid': heads[refs['source']], 'ready_sha256': digest(ready_raw), 'grant_oid': heads[refs['grant']],
                'grant_sha256': digest(grant_raw), 'reservation_id': ready['reservation_id'],
                'health_spend_digest': operation['health_spend']['record_digest'],
                'sender_receipt_sha256': digest(canonical(completion)), 'terminal_sha256': digest(canonical(ready['terminal_receipt'])),
                'exact_usage_sha256': digest(canonical(ready['exact_usage'])),
                'reported_window_sha256': digest(canonical(ready['reported_window'])),
                'binding_sha256': digest(canonical(ready['binding']))}
            old = _dg18_effect_cell_v1(operation, 'HEALTH_PROVED')
            if old is not None:
                require(old['operands'] == operands, 'MAINTENANCE_HEALTH_RESULT_CONFLICT')
                return {'status': 'RETAINED_HEALTH_RESULT_READBACK_ONLY', 'milestone': old, 'authority_ceiling': 'NONE'}
            require(claim.read_refs(canonical_owner['repo'], refs.values()) == heads and
                    reader(owned_runtime, producer, claim_owner, preparation) == completion,
                    'MAINTENANCE_HEALTH_RESULT_CHANGED_DURING_RECEIVING')
        cell, first = _dg18_save_effect_v1(context, state, raw, operation, pins, 'HEALTH_PROVED', operands)
        require(first, 'MAINTENANCE_HEALTH_RESULT_NOT_FIRST')
        return {'status': 'MECHANICAL_HEALTH_PROVED_RECORDED', 'milestone': cell, 'authority_ceiling': 'NONE'}


def _dg18_joined_rotation_v1(claim, canonical_owner, operation, records, pins):
    """Read actual immutable rotation/receipt/archive lineage; never a success flag."""
    spent = _dg18_effect_cell_v1(operation, 'ROTATION_SPENT')
    require(spent is not None, 'MAINTENANCE_ROTATION_SPEND_ABSENT')
    operands = spent['operands']
    claim.require_anchor(canonical_owner, operands['claimed_oid'])
    raw = _dg18_read_claim_blob_v1(claim, canonical_owner['repo'], operands['claimed_oid'])
    require(len(raw) == operands['claimed_bytes'] and digest(raw) == operands['claimed_sha256'],
            'MAINTENANCE_ROTATION_CLAIM_CHANGED')
    issued = claim.decode_json(raw)
    require(issued.get('phase') == 'CLAIMED' and issued.get('ready_oid') == operands['ready_oid'] and
            issued.get('reservation_id') == operands['reservation_id'] and
            issued.get('transaction_id') == operands['transaction_id'] and
            digest(canonical(issued.get('executor'))) == operands['executor_sha256'],
            'MAINTENANCE_ROTATION_CLAIM_CHANGED')
    joined = claim.require_current_generation_join_v1(canonical_owner)
    pointer = joined['pointer']
    epoch, epoch_oid = claim.read_epoch(canonical_owner, pointer['continuity_epoch'])
    prepared = epoch['prepared']
    predecessor = prepared['predecessor']['receipt_ref'] + '@' + prepared['predecessor']['receipt_oid']
    require(epoch_oid == joined['epoch_oid'] and epoch['transition']['transition_kind'] in ('rotation', 'recovery') and
            issued['binding']['subject'] == claim.projection_helper()._native_subject(prepared['predecessor']),
            'MAINTENANCE_ROTATION_NOT_BOUND_TO_SPENT_SUBJECT')
    b1 = _dg18_effect_cell_v1(operation, 'B1_BOUND')
    if b1 is not None:
        require(predecessor == b1['operands']['receipt_ref'] + '@' + b1['operands']['predicted_receipt_oid'],
                'MAINTENANCE_ROTATION_NOT_BOUND_TO_B1')
    observation = joined['archive_manifest'].get('native_input', {}).get('observation')
    require(type(observation) is dict and all(observation.get(key) == value for key, value in issued['binding'].items()) and
            all(observation.get(key) == issued[key] for key in ('exact_usage', 'reported_window', 'cutoff_revision')),
            'MAINTENANCE_ROTATION_HAS_NO_EXACT_NATIVE_OWNER_RESULT')
    native = joined['protected_manifest']['PRESERVED_PAYLOAD'].get('native_episode')
    require(type(native) is dict and native.get('authority_ceiling') == 'NONE' and
            set(native.get('values', {})) == {'export', 'capture', 'facts', 'W0', 'K1', 'K2', 'K3'},
            'MAINTENANCE_ROTATION_RETAINED_NATIVE_MATERIAL_ABSENT')
    for record, pin in zip(records, pins):
        stage = record['checkpoint']
        require(native['values'][stage] == record and any(row['field'].startswith('/native_episode/' + stage + '/')
                and row['source_sha256'] == pin['sha256'] for row in native['owner_map']),
                'MAINTENANCE_ROTATION_RETAINED_CHECKPOINT_CHANGED')
    result = {'claim_sha256': claim._CLAIM_LOAD_IDENTITY_V1[2], 'receipt_token': joined['receipt_token'],
        'pointer_oid': joined['pointer_oid'], 'marker_oid': joined['marker_oid'], 'epoch_oid': joined['epoch_oid'],
        'archive_manifest_oid': prepared['archive_manifest_oid'], 'archive_manifest_sha256': pointer['archive_manifest_sha256'],
        'protected_manifest_sha256': pointer['protected_manifest_sha256'], 'state_sha256': pointer['state_sha256'],
        'roadmap_sha256': pointer['roadmap_sha256'], 'predecessor_receipt': predecessor,
        'rotation_spend_digest': spent['record_digest']}
    return result, issued, joined


def receive_selected_dg18_rotation_v1(stage, *, claim_owner=None, deadline=None):
    """Explicit actual-owner readback, separate from ordinary CLAIM readers.

    ROTATED receives the exact completed native-spend/receipt/archive join.
    RECEIVED requires a different kernel process from the original producer,
    host and rotation executor, and a second complete current join. This is
    mechanical process separation only; Q4/cognitive independence is unproved.
    Neither stage consumes D, clears the canonical denial or releases traffic.
    """
    require(stage in ('ROTATED', 'RECEIVED'), 'MAINTENANCE_RECEIVING_STAGE')
    deadline = _dg18_deadline_v1(deadline)
    context = _dg18_selected_owner_context_v1()
    with _dg18_writer_scope_v1(context[0], deadline=deadline):
        raw, state, operation, held, records, pins = _dg18_effect_inventory_v1(context)
        require(held is not None, 'MAINTENANCE_RECEIVING_REQUIRES_HELD_D')
        claim, expected = _dg18_selected_claim_v1(context, claim_owner)
        with _dg18_claim_effect_owner_v1(context, claim, **expected) as canonical_owner:
            _dg18_require_denial_v1(claim, canonical_owner, operation, records[0])
            rotated, issued, joined = _dg18_joined_rotation_v1(claim, canonical_owner, operation, records, pins)
            if stage == 'ROTATED':
                operands = rotated
            else:
                previous = _dg18_effect_cell_v1(operation, 'ROTATED')
                require(previous is not None and previous['operands'] == rotated,
                        'MAINTENANCE_RECEIVING_ROTATED_BINDING_CHANGED')
                receiver = claim.native_process_identity_v1(os.getpid())
                require(receiver not in (issued['executor'], records[0]['lifetime']['producer_process'],
                                         records[0]['lifetime']['host_process']),
                        'MAINTENANCE_RECEIVER_IS_ORIGINAL_EXECUTOR_OR_HOST')
                operands = {'claim_sha256': expected['claim_source_sha256'], 'receipt_token': rotated['receipt_token'],
                    'pointer_oid': rotated['pointer_oid'], 'epoch_oid': rotated['epoch_oid'],
                    'rotated_digest': previous['record_digest'], 'receiver_process': receiver,
                    **{key:rotated[key] for key in ('protected_manifest_sha256', 'archive_manifest_sha256',
                                                    'state_sha256', 'roadmap_sha256')}}
            old = _dg18_effect_cell_v1(operation, stage)
            if old is not None:
                # A different later reader cannot replace the original receiver.
                require(all(old['operands'][key] == value for key, value in operands.items()
                            if key != 'receiver_process'), 'MAINTENANCE_RECEIVING_CONFLICT')
                return {'status': 'RETAINED_MECHANICAL_RECEIVING_NO_EFFECT', 'milestone': old,
                        'D': held, 'D_consumed': False, 'ordinary_release': False, 'authority_ceiling': 'NONE'}
            again = claim.require_current_generation_join_v1(canonical_owner)
            require(all(again[key] == joined[key] for key in ('pointer', 'pointer_oid', 'marker_oid', 'epoch_oid',
                    'receipt_token', 'protected_manifest', 'archive_manifest', 'state_bytes', 'roadmap_bytes')),
                    'MAINTENANCE_RECEIVING_CURRENT_JOIN_CHANGED')
            if stage == 'RECEIVED':
                require(claim.native_process_identity_v1(os.getpid()) == receiver, 'MAINTENANCE_RECEIVER_PROCESS_CHANGED')
        cell, first = _dg18_save_effect_v1(context, state, raw, operation, pins, stage, operands)
        require(first, 'MAINTENANCE_RECEIVING_NOT_FIRST')
        return {'status': 'MECHANICAL_' + stage + '_RECORDED', 'milestone': cell, 'D': held,
                'D_consumed': False, 'ordinary_release': False, 'authority_ceiling': 'NONE'}


def _dg18_d_audit_assignment_v1(state, operation, held):
    """A retained binding narrows D's denial; it never authenticates a child."""
    ready = _dg18_effect_cell_v1(operation, 'AUDIT_READY')
    require(ready is not None and ready['operands']['D'] == held, 'MAINTENANCE_D_AUDIT_BINDING_ABSENT')
    item = state['observations'][held['id']]
    require(item['consumed_version'] in (0, held['version']), 'MAINTENANCE_D_AUDIT_CONSUMPTION_CHANGED')
    assignments = [row for row in state['assignments'].values()
                   if any(scope['id'] == held['id'] for scope in row['scope'])]
    require(len(assignments) <= 1, 'MAINTENANCE_D_AUDIT_ASSIGNMENT_FORK')
    if not assignments:
        require(item['consumed_version'] == 0, 'MAINTENANCE_D_AUDIT_JOIN_MISSING')
        return None
    assignment = assignments[0]
    source = assignment.get('observation_source', {})
    opening = source.get('canonical_episode_binding', {})
    require(assignment['scope'] == assignment.get('reservation_request', {}).get('scope') == [held] and
            source.get('actual_child_identity', {}).get('thread_id') == assignment['child_id'] and
            source.get('parent_identity', {}).get('thread_id') == state['session_id'] and
            opening.get('opening_digest') == ready['operands']['opening_digest'] and
            opening.get('open_record_oid') == ready['operands']['open_record_oid'] and
            digest(canonical(opening.get('host_and_scope'))) == ready['operands']['host_and_scope_sha256'],
            'MAINTENANCE_D_AUDIT_ASSIGNMENT_CHANGED')
    joined = assignment.get('join')
    if item['consumed_version']:
        result = assignment.get('return') or {}
        accepted = assignment.get('accepted')
        require(type(joined) is dict and joined.get('status') == 'JOINED_EVIDENCE_ONLY' and
                joined.get('covered') == [held] and joined.get('pending_consumed') is True and
                joined.get('host_producer_authenticated') is True and result.get('status') == 'SUCCEEDED' and
                joined.get('return_digest') == result.get('return_digest') and type(accepted) is dict and
                joined.get('acquisition', {}).get('origin_validated') is True and
                joined['acquisition'].get('terminal_effect_release_qualified') is True,
                'MAINTENANCE_D_AUDIT_AUTHENTICATED_JOIN_MISSING')
    else:
        require(joined is None, 'MAINTENANCE_D_AUDIT_JOIN_WITHOUT_CONSUMPTION')
    return assignment


@contextlib.contextmanager
def _dg18_d_current_route_v1(claim, canonical_owner, route, current_read):
    """Compose the fixed owners within one current-read lifetime.

    CLAIM mints both complete current JOINs; no supplied dictionaries prove
    currentness. The unchanged route lifetime still rederives all input,
    package, child and history semantics before the separate closing JOIN.
    """
    read = claim._checked_current_generation_read_v1(current_read, canonical_owner)
    joined = read.joined_generation_v1()
    current = _native_checkpoint_json_v1(read.current_controller_bytes_v1())
    repo, controller = canonical_owner['repo'], canonical_owner['controller']
    source = route.file_digest(Path(route.__file__).resolve())
    environment = route.pure_route_environment()
    oid, record = route.current_ref(repo, controller)
    if oid is None or record is None:
        route.fail('canonical route decision is absent')
    route.validate_canonical_route_record_bytes(repo, oid, record)
    route_value = route._pure_route_semantics_v1(repo, controller, oid, record, current, None)
    route._pure_route_final_ref_fence(repo, controller, current['controller_record_oid'], oid)

    def closing_current():
        # A fresh full JOIN after the route's closing semantic read. The first
        # witness remains merely provisional and cannot stand in for this one.
        with claim.current_generation_observation_v1(canonical_owner) as closing:
            again = closing.joined_generation_v1()
            require(all(again[key] == joined[key] for key in ('pointer', 'pointer_oid', 'marker_oid', 'epoch_oid',
                    'receipt_token', 'protected_manifest', 'archive_manifest', 'state_bytes', 'roadmap_bytes')),
                    'MAINTENANCE_D_AUDIT_REENTRY_CHANGED')
            return _native_checkpoint_json_v1(closing.current_controller_bytes_v1())

    with route._route_observation_lifetime_v1(repo, controller, None, source,
            (environment, current, oid, record, route_value), closing_current) as view:
        yield view


@contextlib.contextmanager
def _dg18_d_audit_current_v1(context, *, state=None, claim_owner=None):
    """Held owner reads for the later audit, never a health/rotation grant.

    The existing route read remains open through any CAP assignment mutation.
    Only successful exit receives its provisional facts. The original K3 and
    accepted receiving remain fixed while D's actual audit is allowed to grow
    its ordinary CAP records. Unrelated pending rows are retained, not cleared.
    """
    store, session, owner, code, source_owner, selected = context
    raw = _pending_state_bytes(state_path(store, session))
    current_state = load(store, session)
    refreshed = decode(canonical(current_state))
    refresh(refreshed)
    if state is None:
        state = current_state
        require(refreshed['observations'] == state['observations'] and
                refreshed['assignments'] == state['assignments'], 'MAINTENANCE_D_AUDIT_REFRESH_REQUIRED')
    else:
        require(state == refreshed, 'MAINTENANCE_D_AUDIT_FOREIGN_WORKING_STATE')
    operation = state.get('dg18_maintenance')
    require(operation is not None and operation['state'] == 'D_HELD', 'MAINTENANCE_D_AUDIT_HELD_OPERATION_REQUIRED')
    records, pins = _dg18_maintenance_anchors_v1(store, session, owner, operation)
    require(records[-1]['checkpoint'] == 'K3' and records[0]['code_pins'] == code and
            records[0]['selection_sha256'] == source_owner.selected_source_pin_v1()['sha256'],
            'MAINTENANCE_D_AUDIT_ORIGINAL_OWNER_CHANGED')
    held = _dg18_maintenance_held_scope_v1(store, state, owner)
    require(held == records[-1]['boundaries'][1]['scope'] and not refreshed['source_problem'],
            'MAINTENANCE_D_AUDIT_PHYSICAL_SCOPE_CHANGED')
    captured = _native_checkpoint_pending_v1(records[-1])
    for identifier, previous in captured['observations'].items():
        actual = state['observations'].get(identifier)
        require(actual is not None and {**actual, 'consumed_version':previous['consumed_version']} == previous and
                (identifier == held['id'] or actual == previous), 'MAINTENANCE_D_AUDIT_ORIGINAL_OBSERVATION_CHANGED')
    require(all(state['assignments'].get(key) == value for key, value in captured['assignments'].items()),
            'MAINTENANCE_D_AUDIT_ORIGINAL_C_CLOSURE_CHANGED')
    received = _dg18_effect_cell_v1(operation, 'RECEIVED')
    require(received is not None, 'MAINTENANCE_D_AUDIT_REQUIRES_COLD_RECEIVING')
    # One fresh runtime belongs to this complete D-owner invocation. Its
    # selected BSO loads the exact CLAIM; the unchanged selected-CLAIM guard
    # then rechecks that executing module before its custody lifetime opens.
    # No runtime, module, source census or JOIN is reused by a later invocation.
    if claim_owner is None:
        pin = selected.get('producer_dependencies', {}).get('claim-run-rotation.py')
        require(type(pin) is dict, 'MAINTENANCE_SELECTED_CLAIM_ABSENT')
        runtime = source_owner._np_runtime(OBSERVATION._nonprotected_observation_view(), code)
        require(runtime[0] == selected and callable(getattr(runtime[3], 'load_live_claim_v1', None)),
                'MAINTENANCE_SELECTED_CLAIM_ABSENT')
        claim_owner = runtime[3].load_live_claim_v1(pin,
            lambda value, bound: source_owner._np_read_pin(value, bound, runtime[1]))
        claim, expected = _dg18_selected_claim_v1(context, claim_owner)
    else:
        claim, expected = _dg18_selected_claim_v1(context, claim_owner)
        runtime = source_owner._np_runtime(OBSERVATION._nonprotected_observation_view(), code)
    require(runtime[0] == selected, 'MAINTENANCE_D_AUDIT_SELECTION_CHANGED')
    route = source_owner._np_module(selected['episode_owner']['module_pin'], 'route-transaction.py', runtime[1])
    with _dg18_claim_effect_owner_v1(context, claim, **expected) as canonical_owner, \
            source_owner._as_provider_guard_v1(runtime), runtime[1].held_file(selected['root_source']):
        _dg18_require_denial_v1(claim, canonical_owner, operation, records[0])
        with claim.current_generation_observation_v1(canonical_owner) as current_read:
            joined = current_read.joined_generation_v1()
            require(all(joined[key] == received['operands'][key] for key in ('receipt_token', 'pointer_oid', 'epoch_oid')),
                    'MAINTENANCE_D_AUDIT_RECEIVED_GENERATION_CHANGED')
            live = source_owner._as_capture_v1(selected, runtime[1])
            lifetime = {key:live[key] for key in ('producer_process', 'host_process', 'connection_id')} | {
                        'producer_capture_pin':selected['producer_capture_pin']}
            require(live.get('schema') == 'implementaudit.owned-stdio-live-acquisition.v1' and
                    lifetime == records[0]['lifetime'], 'MAINTENANCE_D_AUDIT_ORIGINAL_LIFETIME_CHANGED')
            binding = attribution(store, session, owner)
            current_controller = _native_checkpoint_json_v1(current_read.current_controller_bytes_v1())
            require(all(binding[key] == records[0]['binding'][key] for key in
                        ('controller_id', 'claim_id', 'explicit_run_root', 'repository_identity', 'host_session_id')) and
                    binding['applicable_continuity_receipt'] == joined['receipt_token'],
                    'MAINTENANCE_D_AUDIT_CURRENT_HSB_CHANGED')
            with _dg18_d_current_route_v1(claim, canonical_owner, route, current_read) as view:
                scope = _native_checkpoint_json_v1(view.scope_bytes())
                opening = _native_checkpoint_json_v1(view.opening_bytes())
                route_value = scope['route']
                require(route_value['decision'] == 'REQUIRED' and route_value['route_state'] in ('OPEN', 'RETURNED', 'SATISFIED') and
                        opening['selected_child_role'] == 'audit-state' and opening['host_and_scope']['host_session_id'] == session and
                        opening['host_and_scope']['controller_id'] == canonical_owner['controller'] and
                        opening['host_and_scope']['claim_id'] == canonical_owner['claim_id'] and
                        opening['host_and_scope']['explicit_run_root'] == str(canonical_owner['run_root']) and
                        opening['host_and_scope']['continuity_receipt'] == joined['receipt_token'] and
                        opening['host_and_scope']['host_binding_generation'] == binding['binding_generation'],
                        'MAINTENANCE_D_AUDIT_CURRENT_ROUTE_NOT_BOUND')
                ready = _dg18_effect_cell_v1(operation, 'AUDIT_READY')
                if ready is not None:
                    require(all(ready['operands'][key] == opening[key] for key in
                                ('opening_digest', 'open_record_oid', 'open_record_identity')) and
                            ready['operands']['host_and_scope_sha256'] == digest(canonical(opening['host_and_scope'])) and
                            ready['operands']['D'] == held and ready['operands']['D_proof_sha256'] ==
                            digest(canonical(state['observations'][held['id']]['proof'])),
                            'MAINTENANCE_D_AUDIT_OPENING_CHANGED')
                _validate_registered_prefix(state['source'])
                observed = scan_source(selected['root_source'], state['source'])
                require(not observed['unresumed_marker'] and observed['sha256'] == refreshed['source']['prefix_sha256'],
                        'MAINTENANCE_D_AUDIT_SOURCE_CHANGED')
                value = {'state':state, 'raw':raw, 'operation':operation, 'D':held, 'records':records, 'pins':pins,
                    'claim':claim, 'canonical_owner':canonical_owner, 'claim_expected':expected, 'joined':joined,
                    'scope':scope, 'opening':opening, 'binding':binding, 'lifetime':lifetime,
                    'current_controller':current_controller}
                yield value
                # CAP may have saved its exact working state while this owner view
                # was held. A foreign write or a changed route never completes it.
                closing_state = load(store, session)
                require(closing_state == state or _pending_state_bytes(state_path(store, session)) == raw,
                        'MAINTENANCE_D_AUDIT_PENDING_CHANGED_DURING_READ')
                require(attribution(store, session, owner) == binding and source_owner._np_selection() == selected and
                        nonprotected_code_identity() == code and scan_source(selected['root_source'], state['source']) == observed,
                        'MAINTENANCE_D_AUDIT_OWNERS_CHANGED_DURING_READ')


_DG18_AUDIT_SCOPE_ISSUER_V1 = object()


class _Dg18AuditScopeV1:
    """Private, thread-bound view retained only during the actual CAP writer."""
    def __init__(self, issuer, held, assignment, ready):
        require(issuer is _DG18_AUDIT_SCOPE_ISSUER_V1, 'MAINTENANCE_D_AUDIT_FOREIGN_ISSUER')
        self.held, self.assignment, self.ready = decode(canonical(held)), assignment, ready
        self.thread, self.active = threading.get_ident(), True
        self.identity = canonical({key:assignment[key] for key in
            ('child_id', 'scope', 'code', 'reservation_request', 'observation_source')})

    def check_v1(self, scope, assignment):
        require(self.active and self.thread == threading.get_ident() and assignment is self.assignment and
                scope == [self.held] and canonical({key:assignment[key] for key in
                    ('child_id', 'scope', 'code', 'reservation_request', 'observation_source')}) == self.identity,
                'MAINTENANCE_D_AUDIT_CLOSED_OR_CHANGED_SCOPE')


@contextlib.contextmanager
def _dg18_d_audit_assignment_guard_v1(store, state, owner, assignment):
    held = _dg18_maintenance_held_scope_v1(store, state, owner)
    if held is None or not any(row['id'] == held['id'] for row in assignment['scope']):
        yield None
        return
    context = _dg18_selected_owner_context_v1()
    require(context[:3] == (Path(store), state['session_id'], owner), 'MAINTENANCE_D_AUDIT_FIXED_OWNER_CHANGED')
    with _dg18_d_audit_current_v1(context, state=state) as actual:
        operation = actual['operation']
        ready = _dg18_effect_cell_v1(operation, 'AUDIT_READY')
        require(ready is not None and (_dg18_effect_cell_v1(operation, 'RELEASED') is None or
                                      assignment.get('join') is not None),
                'MAINTENANCE_D_AUDIT_NOT_OPEN_FOR_ASSIGNMENT')
        selected = context[-1]
        source = assignment.get('observation_source', {})
        require(assignment['scope'] == assignment.get('reservation_request', {}).get('scope') == [held] and
                assignment['code'] == context[3] and source.get('_source_profile_code_pins') == context[3] and
                source.get('profile_id') in OBSERVATION.SOURCE_PROFILES and
                source.get('actual_child_identity', {}).get('thread_id') == assignment['child_id'] and
                source.get('actual_child_identity', {}).get('agent_path') ==
                    selected['root_agent_path'] + '/' + actual['opening']['logical_task'] and
                source.get('parent_identity') == {'thread_id':state['session_id'], 'agent_path':selected['root_agent_path']} and
                source.get('canonical_episode_binding', {}).get('opening_digest') == actual['opening']['opening_digest'] and
                source['canonical_episode_binding'].get('host_and_scope') == actual['opening']['host_and_scope'],
                'MAINTENANCE_D_AUDIT_REQUIRES_EXACT_SOURCE_BOUND_ASSIGNMENT')
        _dg18_require_effect_entitlement_v1('D_AUDIT', context, actual['canonical_owner'], operation, ready['operands'])
        guard = _Dg18AuditScopeV1(_DG18_AUDIT_SCOPE_ISSUER_V1, held, assignment, ready)
        try:
            guard.check_v1([held], assignment)
            yield guard
            guard.check_v1([held], assignment)
        finally:
            guard.active = False


def _dg18_d_release_operands_v1(actual):
    state, operation, held = actual['state'], actual['operation'], actual['D']
    ready = _dg18_effect_cell_v1(operation, 'AUDIT_READY')
    require(ready is not None and actual['scope']['route']['route_state'] == 'SATISFIED' and
            actual['scope']['satisfaction'] is not None, 'MAINTENANCE_D_AUDIT_REENTRY_NOT_SATISFIED')
    assignment = _dg18_d_audit_assignment_v1(state, operation, held)
    require(assignment is not None and assignment.get('join') is not None and
            state['observations'][held['id']]['consumed_version'] == held['version'],
            'MAINTENANCE_D_AUDIT_ACCEPTED_JOIN_REQUIRED')
    exported = read_selected_accepted_episode_v1()
    actual['accepted_export'] = exported
    require(exported['status'] == 'AVAILABLE' and
            exported['owner']['canonical_opening_digest'] == ready['operands']['opening_digest'] and
            exported['episode']['actual_child_identity']['thread_id'] == assignment['child_id'] and
            exported['episode']['covered_boundary_versions'] == [held] and
            exported['lifecycle']['join']['covered'] == [held] and
            exported['lifecycle']['join']['pending_consumed'] is True and
            exported['episode']['result_digest'] == assignment['return']['return_digest'] and
            exported['episode']['acceptance_digest'] == digest(canonical(assignment['accepted'])),
            'MAINTENANCE_D_AUDIT_LIVE_CLOSURE_CHANGED')
    joined = actual['joined']
    return {'claim_sha256':actual['claim_expected']['claim_source_sha256'],
        **{key:joined[key] for key in ('receipt_token', 'pointer_oid', 'epoch_oid')},
        'audit_ready_digest':ready['record_digest'], 'opening_digest':ready['operands']['opening_digest'],
        'route_record_oid':actual['scope']['route']['record_oid'], 'route_satisfaction':actual['scope']['satisfaction'],
        'D':held, 'child_id':assignment['child_id'], 'return_digest':assignment['return']['return_digest'],
        'acceptance_digest':digest(canonical(assignment['accepted'])), 'join_sha256':digest(canonical(assignment['join'])),
        'episode_closure_sha256':digest(canonical(_native_checkpoint_c_closure_v1({'export':exported}))),
        'pending_scope_sha256':digest(canonical(outstanding(state))),
        'state_sha256':digest(joined['state_bytes']), 'roadmap_sha256':digest(joined['roadmap_bytes'])}


def _dg18_release_path_v1(context):
    return state_path(context[0], context[1]).parent / 'native-checkpoints-v1' / 'D-release.json'


def _dg18_prepare_discharge_v1(context, actual, operands, old):
    """Prepare immutable accepted-D evidence, without publishing an effect."""
    claim, canonical_owner = actual['claim'], actual['canonical_owner']
    original = claim.canonical(_dg18_denial_material_v1(claim, canonical_owner, actual['operation'], actual['records'][0]))
    assignment = _dg18_d_audit_assignment_v1(actual['state'], actual['operation'], actual['D'])
    if old is None:
        exported = actual['accepted_export']
        OBSERVATION.validate_frozen_episode_export_v1(exported)
        proof = {'schema':'implementaudit.dg18-d-discharge.v1', 'authority_ceiling':'NONE',
            'operation_id':actual['operation']['operation_id'], 'original_denial_oid':claim._typed_blob_oid(original),
            'release_operands':operands, 'accepted_export':exported,
            'assignment':{key:assignment[key] for key in ('child_id','scope','return','accepted','join')},
            'D_observation':actual['state']['observations'][actual['D']['id']],
            'reentry':{key:actual[key] for key in ('scope','opening','binding','current_controller')}}
    else:
        require('release_record' in old['operands'], 'MAINTENANCE_LEGACY_RELEASE_HAS_NO_RETAINED_DISCHARGE')
        with claim.PinnedFile(_dg18_release_path_v1(context), max_bytes=2 * 1024 * 1024) as held:
            proof = _native_checkpoint_json_v1(held.read())
        require(proof['release_operands'] == operands and proof['operation_id'] == actual['operation']['operation_id'],
                'MAINTENANCE_DISCHARGE_RETRY_CHANGED')
    raw = claim.canonical(proof)
    physical_bytes = (json.dumps(proof,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode('utf-8')
    require(0 < len(raw) <= 2 * 1024 * 1024 and len(physical_bytes) <= 2 * 1024 * 1024,
            'MAINTENANCE_DISCHARGE_RECORD_BOUND')
    pin = {'blob_oid':claim._typed_blob_oid(raw), 'bytes':len(raw), 'sha256':digest(raw)}
    require(old is None or old['operands']['release_record'] == pin, 'MAINTENANCE_DISCHARGE_RETRY_BYTES_CHANGED')
    return raw, pin


def _dg18_publish_discharge_v1(context, actual, state, raw, pin, *, save_release):
    """Retain one terminal form under the existing canonical denial ref.

    The original denial remains anchored. Artifact creation, CAP RELEASED and
    the terminal Git CAS may leave deny-only uncertainty; none can clear the
    discovery floor or turn a lost reply into a fresh effect permission.
    """
    claim = actual['claim']
    proof = claim.decode_json(raw)
    path = _dg18_release_path_v1(context)
    if not os.path.lexists(path):
        CORE.atomic_create_json(path, proof)
    with claim.PinnedFile(path, max_bytes=2 * 1024 * 1024) as held:
        require(claim.canonical(_native_checkpoint_json_v1(held.read())) == raw,
                'MAINTENANCE_DISCHARGE_RETAINED_ARTIFACT_CHANGED')
    if save_release is not None:
        save_release()
    operation = state['dg18_maintenance']
    with _dg18_claim_effect_owner_v1(context, claim, **actual['claim_expected']) as canonical_owner:
        ref, old = _dg18_require_denial_v1(claim, canonical_owner, operation, actual['records'][0])
        current = claim.require_current_generation_join_v1(canonical_owner)
        require(all(current[key] == actual['joined'][key] for key in ('pointer_oid','receipt_token','epoch_oid')),
                'MAINTENANCE_DISCHARGE_REENTRY_CHANGED')
        terminal = {'schema':'implementaudit.dg18-maintenance-denial.v2', 'authority_ceiling':'NONE',
            'original_denial_oid':proof['original_denial_oid'], 'operation':operation, 'release_record':pin}
        wire = claim.canonical(terminal)
        require(len(wire) <= 256 * 1024, 'MAINTENANCE_DISCHARGE_TERMINAL_BOUND')
        oid = claim._typed_blob_oid(wire)
        if old != oid:
            require(old == proof['original_denial_oid'], 'MAINTENANCE_DISCHARGE_TERMINAL_CONFLICT')
            require(claim.write_blob(canonical_owner, raw) == pin['blob_oid'] and
                    claim.write_blob(canonical_owner, wire) == oid, 'MAINTENANCE_DISCHARGE_OBJECT_WRITE_CHANGED')
            updates = claim.retention_updates(canonical_owner, [pin['blob_oid'], oid, old])
            updates[ref] = (oid, old)
            guards = claim.owner_guards(canonical_owner, claim.authorities(canonical_owner))
            guards[claim.receipt_ref(canonical_owner, current['pointer']['continuity_epoch'])] = current['receipt_token'].split('@')[1]
            claim.update_refs(canonical_owner, updates, guards)
        result = claim.projection_helper()._hot_projection_module.read_retained_dg18_discharge_v1(claim, canonical_owner, oid)
        require(result is not None and result['operation_id'] == operation['operation_id'],
                'MAINTENANCE_DISCHARGE_COMPLETION_UNKNOWN')
        return result


def advance_selected_dg18_d_audit_v1(stage, *, claim_owner=None, deadline=None):
    """Later audit/release mechanics; neither is an accepting-rotation gate.

    The fixed selected-owner entitlement check remains required. No caller
    supplies a route, child, accepted result, release assertion or proof bag.
    The canonical denial ref is retained permanently as the discovery floor.
    """
    require(stage in ('AUDIT_READY', 'RELEASED'), 'MAINTENANCE_D_AUDIT_STAGE')
    deadline = _dg18_deadline_v1(deadline)
    context = _dg18_selected_owner_context_v1()
    with _dg18_writer_scope_v1(context[0], deadline=deadline), contextlib.ExitStack() as leases:
        with _dg18_d_audit_current_v1(context, claim_owner=claim_owner) as actual:
            state, operation, held = actual['state'], actual['operation'], actual['D']
            if stage == 'AUDIT_READY':
                old = _dg18_effect_cell_v1(operation, stage)
                if old is None:
                    _dg18_pending_after_hold_v1(state, _native_checkpoint_pending_v1(actual['records'][-1]), operation, actual['pins'])
                    require(actual['scope']['route']['route_state'] == 'OPEN' and
                            state['observations'][held['id']]['consumed_version'] == 0 and not scope_owners(state, held['id']),
                            'MAINTENANCE_D_AUDIT_NEW_OPEN_WITH_PENDING_D_REQUIRED')
                opening, joined = actual['opening'], actual['joined']
                operands = {'claim_sha256':actual['claim_expected']['claim_source_sha256'],
                    **{key:joined[key] for key in ('receipt_token', 'pointer_oid', 'epoch_oid')},
                    'received_digest':_dg18_effect_cell_v1(operation, 'RECEIVED')['record_digest'],
                    **{key:opening[key] for key in ('opening_digest', 'open_record_oid', 'open_record_identity')},
                    'host_and_scope_sha256':digest(canonical(opening['host_and_scope'])),
                    'D':held, 'D_proof_sha256':digest(canonical(state['observations'][held['id']]['proof']))}
            else:
                leases.enter_context(actual['claim'].rotation_lease(actual['canonical_owner']))
                operands = _dg18_d_release_operands_v1(actual)
            old = _dg18_effect_cell_v1(operation, stage)
            if stage == 'RELEASED':
                proof_raw, proof_pin = _dg18_prepare_discharge_v1(context, actual, operands, old)
                operands = {**operands, 'release_record':proof_pin}
            if old is not None:
                require(old['operands'] == operands, 'MAINTENANCE_D_AUDIT_RETRY_CONFLICT')
                if stage != 'RELEASED':
                    return {'status':'RETAINED_D_AUDIT_NO_EFFECT', 'milestone':old, 'D':held,
                            'ordinary_effect_entitlement':'NONE', 'authority_ceiling':'NONE'}
            else:
                _dg18_require_effect_entitlement_v1('D_AUDIT' if stage == 'AUDIT_READY' else 'D_RELEASE',
                    context, actual['canonical_owner'], operation, operands)
        if stage == 'RELEASED':
            def save_release():
                cell, first = _dg18_save_effect_v1(context, state, actual['raw'], operation, actual['pins'], stage, operands)
                require(first, 'MAINTENANCE_D_AUDIT_NOT_FIRST')
            _dg18_publish_discharge_v1(context, actual, state, proof_raw, proof_pin,
                save_release=None if old is not None else save_release)
            cell = _dg18_effect_cell_v1(state['dg18_maintenance'], 'RELEASED')
            return {'status':'RETAINED_D_AUDIT_NO_EFFECT' if old else 'D_RELEASED_MECHANICAL_ONLY',
                'milestone':cell, 'D':held, 'D_consumed':True, 'ordinary_effect_entitlement':'NONE','authority_ceiling':'NONE'}
        cell, first = _dg18_save_effect_v1(context, state, actual['raw'], operation, actual['pins'], stage, operands)
        require(first, 'MAINTENANCE_D_AUDIT_NOT_FIRST')
        return {'status':'D_AUDIT_ONLY' if stage == 'AUDIT_READY' else 'D_RELEASED_MECHANICAL_ONLY',
                'milestone':cell, 'D':held, 'D_consumed':stage == 'RELEASED',
                'ordinary_effect_entitlement':'NONE', 'authority_ceiling':'NONE'}


def _dg18_read_selected_d_audit_locked_v1(context):
    with _dg18_d_audit_current_v1(context) as actual:
        operation, held = actual['operation'], actual['D']
        ready = _dg18_effect_cell_v1(operation, 'AUDIT_READY')
        require(ready is not None, 'MAINTENANCE_D_AUDIT_BINDING_ABSENT')
        released = _dg18_effect_cell_v1(operation, 'RELEASED')
        if released is not None:
            require({key:value for key,value in released['operands'].items() if key != 'release_record'} ==
                    _dg18_d_release_operands_v1(actual), 'MAINTENANCE_D_AUDIT_RELEASE_CHANGED')
        assignment = _dg18_d_audit_assignment_v1(actual['state'], operation, held)
        result = {'schema':'implementaudit.dg18-maintenance-hold-binding.v1',
            'status':'D_RELEASED_MECHANICAL_ONLY' if released else 'D_AUDIT_ONLY', 'authority_ceiling':'NONE',
            'operation_id':operation['operation_id'], 'selection_sha256':operation['selection_sha256'],
            'k3_pin':actual['pins'][-1], 'k3_digest':actual['records'][-1]['checkpoint_digest'],
            'D':held, 'lifetime':actual['lifetime'], 'health_spend':operation.get('health_spend'),
            'accepted_child_thread_id':actual['records'][-1]['export']['episode']['actual_child_identity']['thread_id'],
            'audit_child_thread_id':None if assignment is None else assignment['child_id'],
            'opening_digest':ready['operands']['opening_digest'], 'current_route':actual['scope']['route'],
            'current_binding':actual['binding'], 'receipt_token':actual['joined']['receipt_token'],
            'current_controller':actual['current_controller'],
            'original_binding':actual['records'][0]['binding'],
            'original_current_controller':actual['records'][0]['current_controller'],
            'epoch_oid':actual['joined']['epoch_oid'], 'pointer_oid':actual['joined']['pointer_oid'],
            'rotation_predecessor_receipt':_dg18_effect_cell_v1(operation, 'ROTATED')['operands']['predecessor_receipt'],
            'received_digest':_dg18_effect_cell_v1(operation, 'RECEIVED')['record_digest'],
            'opening':actual['opening'], 'D_audit_scope':[held],
            'audit_child_identity':None if assignment is None else assignment['observation_source']['actual_child_identity'],
            'audit_ready_digest':ready['record_digest'], 'release_digest':None if released is None else released['record_digest'],
            'release':None if released is None else released['operands'],
            'pending_scope':outstanding(actual['state']), 'ordinary_effect_entitlement':'NONE',
            'D_consumed':actual['state']['observations'][held['id']]['consumed_version'] == held['version']}
    return result


def read_selected_dg18_d_audit_v1(*, deadline=None):
    deadline = _dg18_deadline_v1(deadline)
    context = _dg18_selected_owner_context_v1()
    with _dg18_writer_scope_v1(context[0], deadline=deadline):
        return _dg18_read_selected_d_audit_locked_v1(context)


def _dg18_read_selected_hold_locked_v1(store, session, owner, code, source_owner, selected):
    """Mechanical read under CAP's lock; no caller authority or route transfer."""
    raw = _pending_state_bytes(state_path(store, session))
    state = load(store, session)
    held = _dg18_maintenance_held_scope_v1(store, state, owner)
    operation = state.get('dg18_maintenance')
    if operation is not None and _dg18_effect_cell_v1(operation, 'AUDIT_READY') is not None:
        return _dg18_read_selected_d_audit_locked_v1((store, session, owner, code, source_owner, selected))
    absent = {'schema': 'implementaudit.dg18-maintenance-hold-binding.v1',
              'status': 'NO_DG18_MAINTENANCE_HOLD', 'authority_ceiling': 'NONE'}
    if operation is None:
        return absent
    staged = decode(canonical(state))
    refresh(staged)
    complete = [item for item in staged['observations'].values() if item['kind'] == 'COMPLETED_RESUMED_BOUNDARY']
    require(not any(item['kind'] == 'AMBIGUOUS_MARKER_GROUP' for item in staged['observations'].values()) and
            (staged['source_problem'] is None or (not complete and
            staged['source_problem'] == 'COMPACTION_MARKER_WITHOUT_PROVED_RESUME')),
            'MAINTENANCE_HOLD_SOURCE_UNRESOLVED')
    held = _dg18_maintenance_held_scope_v1(store, staged, owner)
    if held is None:
        return absent
    require(operation['state'] == 'D_HELD', 'MAINTENANCE_HELD_D_CAPTURE_INCOMPLETE_OR_STOPPED')
    records, pins = _read_native_checkpoint_prefix_v1(store, session, owner, 'K3')
    first, last = records[0], records[-1]
    captured = _native_checkpoint_pending_v1(last)
    spent = operation.get('health_spend')
    _dg18_pending_after_hold_v1(state, captured, operation, pins)
    require(staged['observations'] == state['observations'] and staged['assignments'] == state['assignments'],
            'MAINTENANCE_HELD_PENDING_CENSUS_CHANGED')
    require(first['code_pins'] == code and first['selection_sha256'] == source_owner.selected_source_pin_v1()['sha256'],
            'MAINTENANCE_HELD_SOURCE_SELECTION_CHANGED')
    if spent is not None:
        require(spent['k3_sha256'] == pins[-1]['sha256'] and
                spent['lifetime_sha256'] == digest(canonical(first['lifetime'])),
                'MAINTENANCE_HEALTH_SPEND_OWNER_CHANGED')
    runtime = source_owner._np_runtime(OBSERVATION._nonprotected_observation_view(), code)
    require(runtime[0] == selected, 'MAINTENANCE_SELECTION_CHANGED')
    route = source_owner._np_module(selected['episode_owner']['module_pin'], 'route-transaction.py', runtime[1])
    with source_owner._as_provider_guard_v1(runtime), runtime[1].held_file(selected['root_source']):
        live = source_owner._as_capture_v1(selected, runtime[1])
        lifetime = {key: live[key] for key in ('producer_process', 'host_process', 'connection_id')} | {
                    'producer_capture_pin': selected['producer_capture_pin']}
        require(live.get('schema') == 'implementaudit.owned-stdio-live-acquisition.v1' and lifetime == first['lifetime'],
                'MAINTENANCE_ORIGINAL_LIVE_LIFETIME_CHANGED')
        binding = attribution(store, session, owner)
        current = route.current_controller(Path(selected['episode_owner']['repository']), selected['episode_owner']['controller'])
        require(all(binding[key] == first['binding'][key] for key in
                    ('controller_id', 'claim_id', 'explicit_run_root', 'repository_identity', 'host_session_id')) and
                current['controller_id'] == binding['controller_id'] and current['claim_id'] == binding['claim_id'] and
                current['explicit_run_root'] == binding['explicit_run_root'] and
                current['continuity_receipt'] == binding['applicable_continuity_receipt'] and
                current['continuity_generation'] == binding['applicable_continuity_generation'],
                'MAINTENANCE_CURRENT_OWNER_BINDING_CHANGED')
        _validate_registered_prefix(state['source'])
        require(scan_source(selected['root_source'], state['source'])['sha256'] == staged['source']['prefix_sha256'],
                'MAINTENANCE_SOURCE_ADVANCED_DURING_READ')
        require(_pending_state_bytes(state_path(store, session)) == raw and attribution(store, session, owner) == binding and
                route.current_controller(Path(selected['episode_owner']['repository']), selected['episode_owner']['controller']) == current and
                source_owner._np_selection() == selected and nonprotected_code_identity() == code,
                'MAINTENANCE_HOLD_OWNERS_CHANGED_DURING_READ')
    return {'schema': absent['schema'], 'status': 'D_HELD_MECHANICAL_ONLY', 'authority_ceiling': 'NONE',
            'operation_id': operation['operation_id'], 'selection_sha256': first['selection_sha256'],
            'k3_pin': pins[-1], 'k3_digest': last['checkpoint_digest'], 'D': held, 'lifetime': lifetime,
            'accepted_child_thread_id': last['export']['episode']['actual_child_identity']['thread_id'],
            'pending_state_sha256': digest(raw), 'pending_revision': state['revision'],
            'pending_scope': outstanding(state), 'original_binding': first['binding'],
            'original_current_controller': first['current_controller'], 'current_binding': binding,
            'current_controller': current, 'health_spend': spent,
            'governor_context_evidence': 'UNPROVED', 'delegated_cause': 'UNPROVED', 'effect_entitlement': 'NONE'}


def read_selected_dg18_maintenance_hold_v1(*, deadline=None):
    """Positive absence or held mechanical binding; exceptions never mean absence."""
    deadline = _dg18_deadline_v1(deadline)
    context = _dg18_selected_hold_context_v1()
    with _dg18_writer_scope_v1(context[0], deadline=deadline):
        return _dg18_read_selected_hold_locked_v1(*context)


def spend_selected_dg18_health_once_v1(request_bytes, *, operation_id, selection_sha256, lifetime):
    """Reserve one exact wire intent before the sole sender queues any bytes.

    Arguments are expected identities/send intent, never proof or entitlement.
    The source owner independently supplies all held facts. The only positive
    first-write result is mechanical; all uncertainty and later reads remain
    spent/UNKNOWN and cannot authorize another send or claim HEALTH_PROVED.
    """
    expected_lifetime = canonical(lifetime)
    require(len(expected_lifetime) <= 8192, 'MAINTENANCE_HEALTH_EXPECTED_LIFETIME_BOUND')
    lifetime = decode(expected_lifetime)
    context = _dg18_selected_hold_context_v1()
    store, session, owner, code, source_owner, selected = context
    request = _dg18_health_request_v1(request_bytes, selected)
    with _dg18_writer_scope_v1(store):
        state = load(store, session)
        operation = state.get('dg18_maintenance')
        require(operation is not None and operation['operation_id'] == operation_id and
                operation['selection_sha256'] == selection_sha256, 'MAINTENANCE_HEALTH_EXPECTED_OPERATION_CHANGED')
        records, pins = _dg18_maintenance_anchors_v1(store, session, owner, operation)
        require(records[-1]['checkpoint'] == 'K3' and lifetime == records[0]['lifetime'],
                'MAINTENANCE_HEALTH_EXPECTED_LIFETIME_CHANGED')
        spent = operation.get('health_spend')
        if spent is not None:
            require(spent['request'] == request and spent['k3_sha256'] == pins[-1]['sha256'] and
                    spent['lifetime_sha256'] == digest(canonical(lifetime)), 'MAINTENANCE_HEALTH_ALREADY_SPENT_CONFLICT')
            return {'status': 'ALREADY_SPENT_READBACK_ONLY', 'health_spend': spent, 'authority_ceiling': 'NONE',
                    'effect_entitlement': 'NONE'}
        binding = _dg18_read_selected_hold_locked_v1(*context)
        require(binding['status'] == 'D_HELD_MECHANICAL_ONLY' and binding['operation_id'] == operation_id and
                binding['selection_sha256'] == selection_sha256 and binding['lifetime'] == lifetime,
                'MAINTENANCE_HEALTH_HELD_OPERATION_CHANGED')
        body = {'schema': DG18_HEALTH_SPEND_SCHEMA_V1, 'effect': 'HEALTH_TURN',
                'disposition': 'SPENT_BEFORE_QUEUE', 'delivery': 'UNKNOWN', 'operation_id': operation_id,
                'original_w0_sha256': operation['original_w0']['sha256'], 'k3_sha256': pins[-1]['sha256'],
                'selection_sha256': selection_sha256, 'lifetime_sha256': digest(canonical(lifetime)),
                'pending_before_sha256': binding['pending_state_sha256'], 'pending_before_revision': state['revision'],
                'request': request, 'authority_ceiling': 'NONE'}
        spent = {**body, 'record_digest': digest(canonical(body))}
        state['dg18_maintenance'] = _dg18_maintenance_seal_v1({**operation,
            'schema': DG18_MAINTENANCE_SCHEMA_V3 if 'effects' in operation else DG18_MAINTENANCE_SCHEMA_V2,
            'health_spend': spent})
        require(digest(_pending_state_bytes(state_path(store, session))) == binding['pending_state_sha256'],
                'MAINTENANCE_HEALTH_PENDING_CHANGED_BEFORE_SPEND')
        save(store, state)
        require(load(store, session) == state, 'MAINTENANCE_HEALTH_SPEND_COMPLETION_UNKNOWN')
        return {'status': 'FIRST_SPEND_RECORDED', 'health_spend': spent,
                'pending_state_sha256': digest(_pending_state_bytes(state_path(store, session))),
                'pending_revision': state['revision'], 'authority_ceiling': 'NONE', 'effect_entitlement': 'NONE'}


def operate_dg18_maintenance_v1(store, session, owner, action, request=None):
    """Owner-derived ARMED/C_JOINED/D_HELD only; later effects remain refused.

    These states retain the mechanical prefix named by W17. They do not supply
    its missing governor/delegation/grant or cross-owner live-D interval gate.
    The actual pending observations and assignments are never consumed here.
    """
    target = 'ARMED'
    if action == 'maintenance-advance':
        require(type(request) is dict and set(request) == {'state'} and type(request['state']) is str,
                'MAINTENANCE_INTENT_ONLY')
        target = request['state']
        require(target in ('C_JOINED', 'D_HELD'), 'MAINTENANCE_EFFECT_TRANSITION_NOT_ADMITTED')
    else:
        require(action in ('maintenance-arm', 'maintenance-stop', 'maintenance-status') and request is None,
                'MAINTENANCE_INTENT_ONLY')
    store = Path(store).absolute()
    CORE.load_owner(store, owner)
    with _dg18_writer_scope_v1(store), contextlib.ExitStack() as arm_scope:
        state_raw = _pending_state_bytes(state_path(store, session))
        require(state_raw is not None, 'MAINTENANCE_PENDING_ABSENT')
        state = load(store, session)
        operation = state.get('dg18_maintenance')
        if operation is not None:
            _dg18_maintenance_anchors_v1(store, session, owner, operation)
        if action == 'maintenance-status':
            return _dg18_maintenance_result_v1(operation, 'HISTORICAL_MECHANICAL_OPERATION' if operation else 'MAINTENANCE_ABSENT')
        if action == 'maintenance-stop':
            require(operation is not None, 'MAINTENANCE_NOT_ARMED')
            if operation['state'] == 'STOPPED':
                return _dg18_maintenance_result_v1(operation, 'EXACT_RETRY_HISTORICAL_NO_EFFECT')
            row = {'state': 'STOPPED', 'checkpoint': None, 'checkpoint_sha256': None, 'checkpoint_digest': None,
                   'pending_state_sha256': digest(state_raw), 'pending_revision': state['revision'], 'pending_scope': outstanding(state)}
            successor = _dg18_maintenance_seal_v1({**operation, 'state': 'STOPPED', 'history': operation['history'] + [row]})
        else:
            require(operation is None or operation['state'] != 'STOPPED', 'MAINTENANCE_STOPPED')
            code, source_owner, selected = _dg18_maintenance_selected_v1(store, session, owner)
            stage = DG18_MAINTENANCE_STAGES_V1[target]
            if operation is not None and target in [row['state'] for row in operation['history']]:
                require(operation['writer_sha256'] == _CAP_LOAD_IDENTITY_V1[2] and
                        operation['selection_sha256'] == source_owner.selected_source_pin_v1()['sha256'],
                        'MAINTENANCE_RETRY_SELECTION_OR_CODE_CHANGED')
                if target == 'ARMED':
                    first = _dg18_maintenance_anchors_v1(store, session, owner, operation)[0][0]
                    arm_scope.enter_context(_dg18_arm_claim_latch_v1(
                        (store, session, owner, code, source_owner, selected), operation, first, existing=True))
                return _dg18_maintenance_result_v1(operation, 'EXACT_RETRY_HISTORICAL_NO_EFFECT')
            require((operation is None and target == 'ARMED') or
                    (operation is not None and (operation['state'], target) in (('ARMED', 'C_JOINED'), ('C_JOINED', 'D_HELD'))),
                    'MAINTENANCE_SEQUENCE')
            records, pins = _dg18_maintenance_anchors_v1(store, session, owner, operation, stage)
            record = records[-1]
            require(not any(os.path.lexists(_native_checkpoint_path_v1(store, session, later)) for later in
                    NATIVE_CHECKPOINT_STAGES_V1[NATIVE_CHECKPOINT_STAGES_V1.index(stage) + 1:]),
                    'MAINTENANCE_LATE_TRANSITION')
            _dg18_maintenance_live_bookends_v1(store, session, owner, state, state_raw, record, code, source_owner, selected)
            if operation is None:
                origin = {'registry_id': DG18_MAINTENANCE_REGISTRY_V1, 'owner': record['owner'],
                          'writer_sha256': _CAP_LOAD_IDENTITY_V1[2], 'selection_sha256': record['selection_sha256'],
                          'original_w0': pins[0]}
                operation = {'schema': DG18_MAINTENANCE_SCHEMA_V1, **origin,
                    'operation_id': 'sha256:' + digest(canonical(origin)), 'history': [],
                    'governor_context_evidence': 'UNPROVED', 'delegated_cause': 'UNPROVED', 'effect_entitlement': 'NONE',
                    'interval_guard': 'NOT_IMPLEMENTED', 'authority_ceiling': 'NONE'}
            row = {'state': target, 'checkpoint': stage, 'checkpoint_sha256': pins[-1]['sha256'],
                   'checkpoint_digest': record['checkpoint_digest'], 'pending_state_sha256': record['source_state_sha256'],
                   'pending_revision': state['revision'], 'pending_scope': outstanding(state)}
            successor = _dg18_maintenance_seal_v1({**operation, 'state': target, 'history': operation['history'] + [row]})
            if target == 'ARMED':
                arm_scope.enter_context(_dg18_arm_claim_latch_v1(
                    (store, session, owner, code, source_owner, selected), successor, records[0]))
        # The live bookends have closed. This write retains their historical
        # result, not a cross-store interval lease or an effect authorization.
        require(_pending_state_bytes(state_path(store, session)) == state_raw, 'MAINTENANCE_PENDING_CHANGED')
        state['dg18_maintenance'] = successor
        save(store, state)
        require(load(store, session) == state, 'MAINTENANCE_WRITE_COMPLETION_UNKNOWN')
        return _dg18_maintenance_result_v1(successor, 'MECHANICAL_MAINTENANCE_RECORDED')


def read_selected_dg18_post_d_preflight_v1(store, session, owner):
    """Retain the historical nonauthoritative pre-health OPEN report."""
    return _dg18_post_d_preflight_v1(store, session, owner, one_later_d_open=False)


def read_selected_dg18_post_d_maintenance_preflight_v1(store, session, owner):
    """Bind actual B1 and retained terminal C without creating a D OPEN.

    This is read-only operation scope. The independent adoption/governor/sender
    checks still govern effects; a historical SATISFIED C is never current R1
    route authority. Every active or foreign route remains a refusal.
    """
    return _dg18_post_d_preflight_v1(store, session, owner, one_later_d_open=True)


def _dg18_pre_health_terminal_c_v1(route, repo, controller, last, original_token):
    """Receive the actual existing route owner's immutable terminal read."""
    oid, record = route.current_ref(repo, controller, allow_immutable_terminal_child=True)
    old = last['episode_binding']
    retained = old['route_current']
    require(oid is not None and type(record) is dict and record.get('decision') == 'REQUIRED'
            and record.get('route_state') == 'SATISFIED'
            and record.get('lifecycle', {}).get('state') == 'SATISFIED'
            and oid == retained['record_oid'] and record['record_identity'] == retained['record_identity']
            and all(record[key] == old['host_and_scope'][key] for key in
                ('controller_id','claim_id','explicit_run_root','continuity_generation','continuity_receipt',
                 'host_id','host_session_id','host_binding_generation','host_correlation_id',
                 'obligation_id','route_transaction_id'))
            and record['continuity_receipt'] == original_token
            and last['export']['owner']['canonical_opening_digest'] == old['opening_digest'],
            'POST_D_PRE_HEALTH_REQUIRES_EXACT_TERMINAL_C_NO_ACTIVE_ROUTE')
    return (oid, record), {'status':'EXACT_HISTORICAL_C_SATISFIED_NO_ACTIVE_ROUTE',
        'record_oid':oid, 'record_identity':record['record_identity'], 'opening_digest':old['opening_digest'],
        'historical_receipt':original_token, 'route_state':'SATISFIED',
        'current_route_authority':'NONE', 'D_open':'ONLY_AFTER_ACTUAL_ROTATION_AND_RECEIVING'}


def read_selected_dg18_pre_health_operation_binding_v1(*, effect, operation_id, D,
        selection_sha256, lifetime, k3_pin, current_R1, params=None):
    """Receive exact owner operands; the serialized NONE result is no credential.

    Arguments are only expected identities and health intent. No caller path,
    proof, deadline extension, RPC, spend, transfer or D assignment is accepted.
    Existing held request scopes keep their original deadline and writer lock.
    The raw governor profile remains absent, so CP04 must still refuse effects.
    """
    require(effect in ('INTERVAL_TRANSFER','HEALTH_TURN'), 'DG18_PRE_HEALTH_EFFECT_KIND')
    expected_raw = canonical({'effect':effect, 'operation_id':operation_id, 'D':D,
        'selection_sha256':selection_sha256, 'lifetime':lifetime, 'k3_pin':k3_pin,
        'current_R1':current_R1, 'params':params})
    require(len(expected_raw) <= 16384, 'DG18_PRE_HEALTH_EXPECTED_BINDING_BOUND')
    expected = decode(expected_raw)
    require((effect == 'INTERVAL_TRANSFER' and params is None) or
            (effect == 'HEALTH_TURN' and type(params) is dict), 'DG18_PRE_HEALTH_EXPECTED_INTENT')
    context = _dg18_selected_hold_context_v1()
    return _dg18_post_d_preflight_v1(*context[:3], one_later_d_open=True, expected_binding=expected)


def _dg18_post_d_preflight_v1(store, session, owner, *, one_later_d_open, expected_binding=None):
    """Receive real R0 -> typed R1 and current route reads without transfer.

    The existing route owner does not encode D-to-O2 attribution or the adopted
    governor/B1/sole-sender grant. Report those missing operands explicitly;
    an observed OPEN cannot supply them. No request, lease, CAS or send occurs.
    """
    import contextlib
    import io
    store = Path(store).absolute()
    CORE.load_owner(store, owner)
    with _dg18_writer_scope_v1(store):
        state_raw = _pending_state_bytes(state_path(store, session))
        state = load(store, session)
        operation = state.get('dg18_maintenance')
        require(operation is not None and operation['state'] == 'D_HELD', 'POST_D_MECHANICAL_PREFIX_REQUIRED')
        records, pins = _dg18_maintenance_anchors_v1(store, session, owner, operation)
        first, last = records[0], records[-1]
        captured = _native_checkpoint_pending_v1(last)
        _dg18_pending_after_hold_v1(state, captured, operation, pins)
        d = last['boundaries'][1]['scope']
        require(d in outstanding(state) and not scope_owners(state, d['id']) and state['active_child'] is None,
                'POST_D_MUST_REMAIN_UNCONSUMED_AND_UNASSIGNED')
        code, source_owner, selected = _dg18_maintenance_selected_v1(store, session, owner)
        require(first['code_pins'] == code and first['selection_sha256'] == source_owner.selected_source_pin_v1()['sha256'],
                'POST_D_ORIGINAL_SOURCE_SELECTION_CHANGED')
        if expected_binding is not None:
            require(one_later_d_open and selected.get('dg18_maintenance_adoption') is not None,
                    'DG18_PRE_HEALTH_ADOPTION_UNBOUND')
            require(expected_binding['operation_id'] == operation['operation_id']
                    and canonical(expected_binding['D']) == canonical(d)
                    and expected_binding['selection_sha256'] == first['selection_sha256']
                    and canonical(expected_binding['lifetime']) == canonical(first['lifetime'])
                    and canonical(expected_binding['k3_pin']) == canonical(pins[-1]),
                    'DG18_PRE_HEALTH_EXPECTED_ORIGINAL_OPERATION_CHANGED')
        runtime = source_owner._np_runtime(OBSERVATION._nonprotected_observation_view(), code)
        require(runtime[0] == selected, 'POST_D_SELECTION_CHANGED')
        claim_pin = selected.get('producer_dependencies', {}).get('claim-run-rotation.py')
        require(type(claim_pin) is dict and callable(getattr(runtime[3], 'load_live_claim_v1', None)),
                'POST_D_FIXED_CLAIM_COMPANION_ABSENT')
        claim = runtime[3].load_live_claim_v1(claim_pin,
            lambda pin, bound: source_owner._np_read_pin(pin, bound, runtime[1]))
        repo = Path(selected['episode_owner']['repository'])
        require(Path.cwd().resolve(strict=True) == repo, 'POST_D_REQUIRES_SELECTED_REPOSITORY_CWD')
        adoption_raw = None
        with source_owner._as_provider_guard_v1(runtime), runtime[1].held_file(selected['root_source']), \
                claim._CUSTODY.git_scope(repo, claim.fixed_git(), claim.git_environment()), \
                contextlib.ExitStack() as adoption_scope:
            live = source_owner._as_capture_v1(selected, runtime[1])
            require(live.get('schema') == 'implementaudit.owned-stdio-live-acquisition.v1' and first['lifetime'] ==
                    {key: live[key] for key in ('producer_process', 'host_process', 'connection_id')} |
                    {'producer_capture_pin': selected['producer_capture_pin']}, 'POST_D_ORIGINAL_LIVE_LIFETIME_CHANGED')
            _validate_registered_prefix(state['source'])
            observed_source = scan_source(selected['root_source'], state['source'])
            staged = decode(canonical(state))
            refresh(staged)
            require(not observed_source['unresumed_marker'] and staged['source_problem'] is None and
                    staged['observations'] == state['observations'] and staged['assignments'] == state['assignments'] and
                    staged['source']['prefix_bytes'] == observed_source['bytes'] and
                    staged['source']['prefix_sha256'] == observed_source['sha256'],
                    'POST_D_SOURCE_BOUNDARY_OR_PENDING_CHANGED')
            context = claim.discover(selected['episode_owner']['controller'])
            require(context['repo'] == repo and context['claim_id'] == first['current_controller']['claim_id'] and
                    str(context['run_root']) == first['current_controller']['explicit_run_root'], 'POST_D_CANONICAL_OWNER_CHANGED')
            received = claim.resolve_pre_pointer_guards(context)
            current = received['predecessor']
            original_token = first['current_controller']['continuity_receipt']
            original = claim.read_receipt(context, original_token)
            current_token = current['receipt_ref'] + '@' + current['receipt_oid']
            if expected_binding is not None:
                require(expected_binding['current_R1'] == current_token,
                        'DG18_PRE_HEALTH_EXPECTED_CURRENT_R1_CHANGED')
                if expected_binding['effect'] == 'HEALTH_TURN':
                    # Shape validation only. The sole sender still owns the actual
                    # RPC identity, exact wire bytes and durable pre-queue spend.
                    _dg18_health_request_v1(canonical({'method':'turn/start','id':1,
                        'params':expected_binding['params']}), selected)
                adoption = adoption_scope.enter_context(_dg18_hold_adoption_v1(
                    (store, session, owner, code, source_owner, selected), context))
                adoption_raw = adoption.receipt_bytes_v1()
            typed = claim._load_typed_pair_module()
            intent_oid, intent, _ = claim._typed_read_intent(context, typed, current['continuity_epoch'])
            require(intent is not None and intent['schema'] == typed.INTENT_SCHEMA and intent['kind'] == 'UPDATE' and
                    intent['predecessor']['kind'] == 'RECEIPT' and intent['predecessor']['reference'] == original_token and
                    current['continuity_epoch'] == claim.next_epoch(original['continuity_epoch']) and
                    intent['candidate']['predicted_receipt_oid'] == current['receipt_oid'] and
                    intent['invalidation_oid'] == current['invalidation_oid'] and
                    all(intent['predecessor'][key] == original[key] for key in ('state_sha256', 'roadmap_sha256')),
                    'POST_D_NOT_EXACT_R0_TO_TYPED_R1')
            invalidation = claim.invalidation_record(context, current['invalidation_oid'])
            require(invalidation is not None and invalidation['boundary'] == intent['boundary'], 'POST_D_B1_RECORD_CHANGED')
            retained = {}
            for record, pin in zip(records, pins):
                identifier = 'dg18-native-' + record['checkpoint'].lower()
                oid = intent['candidate']['artifact_blobs'].get(identifier)
                require(oid is not None and 0 < int(claim.git(repo, 'cat-file', '-s', oid)) <= 1024 * 1024,
                        'POST_D_PUBLISHED_CHECKPOINT_ABSENT_OR_BOUND')
                raw = claim.read_blob(repo, oid)
                require(digest(raw) == pin['sha256'] and len(raw) == pin['bytes'] and
                        received['artifacts'].get(identifier) == pin['sha256'], 'POST_D_PUBLISHED_CHECKPOINT_CHANGED')
                retained[record['checkpoint']] = {'blob_oid': oid, 'sha256': pin['sha256'], 'bytes': pin['bytes']}
            binding = attribution(store, session, owner)
            require(binding['controller_id'] == context['controller'] and binding['claim_id'] == context['claim_id'] and
                    binding['repository_identity'] == str(repo) and binding['explicit_run_root'] == str(context['run_root']) and
                    binding['applicable_continuity_receipt'] == current_token and
                    binding['applicable_continuity_generation'] == current['continuity_epoch'], 'POST_D_CURRENT_HSB_NOT_R1')
            route = source_owner._np_module(selected['episode_owner']['module_pin'], 'route-transaction.py', runtime[1])
            route_output = io.StringIO()
            terminal_c = None
            if one_later_d_open:
                b1 = _dg18_effect_cell_v1(operation, 'B1_BOUND')
                require(b1 is not None and b1['operands']['intent_oid'] == intent_oid
                        and b1['operands']['predicted_receipt_oid'] == current['receipt_oid']
                        and b1['operands']['original_R0'] == original_token
                        and b1['operands']['claim_sha256'] == claim_pin['sha256'],
                        'POST_D_PRE_HEALTH_EXACT_B1_EFFECT_BINDING_ABSENT')
                terminal_c, route_result = _dg18_pre_health_terminal_c_v1(
                    route, repo, context['controller'], last, original_token)
            if not one_later_d_open:
                try:
                    with contextlib.redirect_stdout(route_output), route.current_route_observation_v1(repo, context['controller']) as view:
                        scope_raw, opening_raw = view.scope_bytes(), view.opening_bytes()
                        require(max(len(scope_raw), len(opening_raw)) <= 256 * 1024, 'POST_D_ROUTE_READ_BOUND')
                        scope, opening = decode(scope_raw), decode(opening_raw)
                        require(scope['schema'] == 'implementaudit.current-route-scope.v1' and
                                scope['authority_ceiling'] == 'READ_ONLY_CURRENT_ROUTE_FACT' and
                                scope['route']['decision'] == 'REQUIRED' and scope['route']['route_state'] == 'OPEN' and
                                opening['schema'] == 'implementaudit.r0033-current-episode-binding.v1' and
                                opening['canonical_route_currentness'] == 'VALIDATED_AT_READ' and
                                opening['route_current'] == scope['route'] and opening['selected_child_role'] == 'audit-state' and
                                all(scope['owner'][key] == opening['host_and_scope'][key] for key in scope['owner']) and
                                scope['owner']['controller_id'] == context['controller'] and
                                scope['owner']['claim_id'] == context['claim_id'] and
                                scope['owner']['explicit_run_root'] == str(context['run_root']) and
                                scope['owner']['continuity_receipt'] == current_token and
                                scope['owner']['continuity_generation'] == current['continuity_epoch'] and
                                scope['host']['host_session_id'] == session and
                                scope['host']['host_binding_generation'] == binding['binding_generation'],
                                'POST_D_CURRENT_REQUIRED_OPEN_BINDING')
                    route_result = {'status': 'CURRENT_REQUIRED_OPEN_OBSERVED_D_RELATION_UNPROVED',
                                    'scope_sha256': digest(scope_raw), 'opening_sha256': digest(opening_raw),
                                    'route': scope['route'], 'host': scope['host'], 'opening_digest': opening['opening_digest']}
                except (ValueError, OSError, RuntimeError, KeyError, TypeError, SystemExit) as exc:
                    output = route_output.getvalue().encode('utf-8')
                    require(len(output) <= 65536, 'POST_D_ROUTE_REFUSAL_BOUND')
                    route_result = {'status': 'STRICT_CURRENT_ROUTE_READ_REFUSED', 'reason': str(exc),
                                    'owner_output_sha256': digest(output), 'owner_output': output.decode('utf-8')}
            require(claim.resolve_predecessor(context) == current and
                    claim.read_ref(repo, claim._typed_publication_ref(context, current['continuity_epoch'])) == intent_oid and
                    claim.read_receipt(context, original_token) == original and
                    attribution(store, session, owner) == binding and _pending_state_bytes(state_path(store, session)) == state_raw and
                    source_owner._np_selection() == selected and nonprotected_code_identity() == code and
                    scan_source(selected['root_source'], state['source']) == observed_source,
                    'POST_D_OWNER_BINDINGS_CHANGED_DURING_PREFLIGHT')
            if one_later_d_open:
                require(_dg18_pre_health_terminal_c_v1(route, repo, context['controller'], last, original_token)[0]
                        == terminal_c, 'POST_D_TERMINAL_C_CHANGED_DURING_PREFLIGHT')
            source_owner._np_read_pin(claim_pin, 512 * 1024, runtime[1])
        result = {'schema': 'implementaudit.dg18-post-d-preflight.v1', 'status': 'BLOCKED_OWNER_OPERANDS',
                'operation_id': operation['operation_id'], 'original_R0': original_token, 'current_R1': current_token,
                'typed_publication_intent_oid': intent_oid, 'publication_boundary_record': invalidation,
                'published_checkpoints': retained, 'D': d, 'complete_pending_scope': outstanding(state),
                'CAP_D_assignment': 'UNASSIGNED', 'native_child_start_state': 'UNPROVED',
                'current_host_binding_generation': binding['binding_generation'],
                'current_route': route_result, 'missing_owner_operands': ['ENTITLED_GOVERNOR_CONTEXT_CENSUS_AND_DELEGATION',
                    'ENTITLED_B1_ACTOR_AND_TRANSITION',
                    'ADOPTED_OPERATION_BOUND_PRE_HEALTH_GRANT' if one_later_d_open else 'D_TO_O2_ASSOCIATION_AND_SUCCESSOR_RULE',
                    'SOLE_SENDER_NO_CHILD_START_AND_RAW_INGRESS_FENCE',
                    'SOLE_SENDER_LIVE_INTERVAL_AND_SPENT_BEFORE_EFFECT_GRANT'],
                'effect_entitlement': 'NONE', 'authority_ceiling': 'NONE', 'native_requests_sent': 0,
                'ledger_transfer_performed': False, 'pending_consumed': False}
        if expected_binding is not None:
            result.update(schema='implementaudit.dg18-pre-health-operation-binding.v1',
                status='MECHANICAL_PRE_HEALTH_BINDING_GOVERNOR_PROFILE_UNADMITTED',
                expected_effect=expected_binding['effect'], selection_sha256=first['selection_sha256'],
                lifetime=first['lifetime'], k3_pin=pins[-1], adoption=decode(adoption_raw),
                params_sha256=(digest(canonical(expected_binding['params']))
                    if expected_binding['effect'] == 'HEALTH_TURN' else None),
                effect_credential=False, grant_issued=False, health_spend_recorded=False)
        return result


if __name__ == '__main__':
    raise SystemExit(main())
