"""Additive Claude Code occurrence-source owner for the R0033 compaction pending store.

Scope: one native Claude Code session (host ``claude``) whose genuine automatic
compactions are registered prospectively, after an R003A H0 binding, from the
session transcript plus the PreCompact / SessionStart(compact) hooks, and then
consumed through a first-only JOIN.

This module is additive. It never reads or writes a Codex pending key, never
changes the Codex source owner, and reuses the existing pending machinery
(writer lock, versioned observations, scope ownership, decision, covered-version
application) from ``compaction-audit-pending.py`` through a private module
instance whose state path is host-qualified.

Authority ceiling is unchanged: NONE. Nothing here proves host activation,
runtime equivalence or a live occurrence; a transcript row is evidence that the
transcript says so, bound to an exact physical prefix.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
_pending_spec = importlib.util.spec_from_file_location('_claude_private_pending', HERE / 'compaction-audit-pending.py')
PENDING = importlib.util.module_from_spec(_pending_spec)
_pending_spec.loader.exec_module(PENDING)
CORE = PENDING.CORE  # private R003A host-session-binding instance; fail() raises Refusal
Refusal = PENDING.Refusal
require = PENDING.require
canonical = PENDING.canonical
digest = PENDING.digest
text = PENDING.text
CEILING = PENDING.CEILING

HOST_ID = 'claude'
PROFILE_ID = 'claude-code-2.1.333-transcript-hook-occurrence-v1'
# Exact native dialects admitted for boundary, summary and child rows. Row
# shapes were cross-checked against local 2.1.330 / 2.1.331 transcripts only;
# 2.1.333 itself is admitted by name and must be confirmed by the first live run.
ADMITTED_VERSIONS = ('2.1.333',)
DIALECT_VERIFICATION = 'ROW_SHAPE_CHECKED_AGAINST_LOCAL_2.1.330_2.1.331; 2.1.333_NOT_YET_OBSERVED'
MAX_ROW = 16 * 1024 * 1024
MAX_TRANSCRIPT = 512 * 1024 * 1024
MAX_EVENTS = 4096
HOOK_READ_ATTEMPTS = 5
HOOK_READ_PAUSE = 0.2
HOOK_READ_TRANSIENT = ('TRANSCRIPT_TRUNCATED_OR_PARTIAL_TAIL', 'TRANSCRIPT_CHANGED_DURING_READ')
OBLIGATION_MARKER = 'IMPLEMENTAUDIT_COMPACTION_OBLIGATION='
RESULT_PREFIX = 'IMPLEMENTAUDIT_COMPACTION_RESULT '
SPAWN_TOOLS = ('Agent', 'Task')
HOOK_EVENTS = ('PreCompact', 'SessionStart')
EXPORT_SCHEMA = 'implementaudit.claude-compaction-episode-export.v1'
SESSION_RE = re.compile(r'[0-9A-Za-z][0-9A-Za-z_-]{0,127}')
AGENT_RE = re.compile(r'[0-9A-Za-z][0-9A-Za-z_-]{0,127}')
ID_RE = re.compile(r'claude-boundary-[0-9a-f]{64}')


def dialect(ok, detail):
    if not ok:
        raise Refusal('UNVERIFIED_DIALECT: ' + detail)


# ---------------------------------------------------------------- host keys

def claude_state_path(store, session):
    """Host-qualified key. Codex keys are compaction-audits-v1/<sha(session)>;
    'hosts' is never a 64-hex name, so the namespaces cannot alias."""
    key = CORE.binding_key(HOST_ID, session)
    return Path(store) / 'compaction-audits-v1' / 'hosts' / HOST_ID / key / 'pending.json'


# The private pending instance resolves state_path at call time; patching this
# private instance host-qualifies load/save without touching the shared file.
PENDING.state_path = claude_state_path


def session_id(value):
    require(isinstance(value, str) and SESSION_RE.fullmatch(value) is not None, 'FOREIGN_SESSION_ID_SHAPE')
    return value


def h0_record(store, session, owner):
    CORE.load_owner(store, owner)
    _, value = CORE.load_state(store, HOST_ID, session)
    binding = CORE.current_record(value, require_active=True)
    CORE.require_external_store(store, binding)
    require(binding['host_id'] == HOST_ID and binding['host_session_id'] == session, 'H0_FOREIGN_HOST_OR_SESSION')
    return binding


def require_h0_current(store, state, owner):
    source = state['source']
    require(source is not None and source.get('host_id') == HOST_ID and source.get('h0') is not None, 'NO_H0_ANCHOR')
    current = h0_record(store, state['session_id'], owner)
    require(current == source['h0'], 'H0_CURRENTNESS_CHANGED')
    return current


def code_identity():
    pins = {}
    for name in ('compaction-source-owner-claude-code.py', 'compaction-audit-pending.py', 'host-session-binding.py', 'compaction-result-observation.py'):
        raw = (HERE / name).read_bytes()
        pins[name] = digest(raw)
    return pins


# ------------------------------------------------------------- transcript IO

def transcript_location(path, session):
    path = Path(path)
    require(path.is_absolute(), 'TRANSCRIPT_PATH_NOT_ABSOLUTE')
    require(path.name == session + '.jsonl' and path.parent.parent.name == 'projects', 'FOREIGN_TRANSCRIPT_LOCATION')
    return path


def child_location(parent_path, agent):
    require(isinstance(agent, str) and AGENT_RE.fullmatch(agent) is not None, 'FOREIGN_CHILD_AGENT_SHAPE')
    parent = Path(parent_path)
    return parent.parent / parent.stem / 'subagents' / ('agent-' + agent + '.jsonl')


def stamp(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def read_jsonl(path, visit, expect=None):
    """Stream one finite JSONL file. Every byte is framed and hashed.

    ``expect`` = {'physical', 'prefix_bytes', 'prefix_sha256'} requires the
    recorded prefix to be byte-identical (append-only custody). A partial tail
    line refuses: the host may be mid-append, retry later.
    """
    path, before = PENDING.OBSERVATION.physical(path)
    require(0 < before.st_size <= MAX_TRANSCRIPT, 'TRANSCRIPT_BYTE_BOUND')
    if expect is not None:
        require(expect['physical'] is None or expect['physical'] == PENDING.OBSERVATION.identity(before), 'TRANSCRIPT_PHYSICAL_CHANGED')
        require(before.st_size >= expect['prefix_bytes'], 'TRANSCRIPT_TRUNCATED')
    full = hashlib.sha256()
    prefix = hashlib.sha256()
    offset = 0
    number = 0
    with path.open('rb') as stream:
        require(stamp(os.fstat(stream.fileno())) == stamp(before), 'TRANSCRIPT_CHANGED_DURING_READ')
        while offset < before.st_size:
            wire = stream.readline(MAX_ROW + 1)
            if not wire:
                break
            require(len(wire) <= MAX_ROW, 'TRANSCRIPT_ROW_BYTE_BOUND')
            require(offset + len(wire) <= before.st_size, 'TRANSCRIPT_CHANGED_DURING_READ')
            require(wire.endswith(b'\n'), 'TRANSCRIPT_TRUNCATED_OR_PARTIAL_TAIL')
            dialect(b'\r' not in wire and b'\x00' not in wire, 'unsupported row framing')
            full.update(wire)
            if expect is not None and offset < expect['prefix_bytes']:
                require(offset + len(wire) <= expect['prefix_bytes'], 'TRANSCRIPT_PREFIX_CHANGED')
                prefix.update(wire)
            try:
                row = PENDING.decode(wire)
            except RecursionError as exc:
                raise Refusal('TRANSCRIPT_JSON_DEPTH_BOUND') from exc
            except ValueError as exc:
                if isinstance(exc, Refusal):
                    raise
                raise Refusal('TRANSCRIPT_JSON') from exc
            dialect(isinstance(row, dict), 'row is not an object')
            number += 1
            visit({'offset': offset, 'bytes': len(wire), 'physical_line': number, 'sha256': digest(wire)}, row)
            offset += len(wire)
        opened = os.fstat(stream.fileno())
    _, after = PENDING.OBSERVATION.physical(path)
    require(stamp(before) == stamp(opened) == stamp(after) and offset == before.st_size, 'TRANSCRIPT_CHANGED_DURING_READ')
    if expect is not None:
        require(offset >= expect['prefix_bytes'], 'TRANSCRIPT_TRUNCATED')
        require(expect['prefix_bytes'] == 0 or prefix.hexdigest() == expect['prefix_sha256'], 'TRANSCRIPT_PREFIX_CHANGED')
    return {'path': str(path), 'physical': PENDING.OBSERVATION.identity(before), 'bytes': offset, 'sha256': full.hexdigest(), 'rows': number}


def read_settled(path, visit, expect=None):
    """Hook-only read: the host cannot replay a hook, so wait out a mid-append tail.

    The same bounded read is repeated; a tail that never settles still refuses and
    nothing is recorded for it. Only complete newline-terminated rows are ever read.
    """
    for attempt in range(HOOK_READ_ATTEMPTS):
        try:
            return read_jsonl(path, visit, expect)
        except Refusal as exc:
            if str(exc) not in HOOK_READ_TRANSIENT or attempt + 1 == HOOK_READ_ATTEMPTS:
                raise
            time.sleep(HOOK_READ_PAUSE)


def row_session(row, session):
    if 'sessionId' in row:
        require(row['sessionId'] == session, 'FOREIGN_SESSION_ROW')
    else:
        dialect('uuid' not in row, 'uuid row without sessionId')


def boundary_shape(row):
    dialect(row.get('type') == 'system' and row.get('subtype') == 'compact_boundary', 'compact marker outside system/compact_boundary')
    for key in ('uuid', 'sessionId', 'timestamp', 'version'):
        dialect(isinstance(row.get(key), str) and row[key], 'boundary ' + key)
    dialect(row.get('isSidechain') is False, 'boundary isSidechain')
    dialect(row.get('parentUuid', None) is None or isinstance(row['parentUuid'], str), 'boundary parentUuid')
    dialect(row.get('logicalParentUuid', None) is None or isinstance(row['logicalParentUuid'], str), 'boundary logicalParentUuid')
    meta = row.get('compactMetadata')
    dialect(isinstance(meta, dict), 'boundary compactMetadata')
    dialect(meta.get('trigger') in ('auto', 'manual'), 'boundary trigger')
    dialect(type(meta.get('preTokens')) is int and meta['preTokens'] >= 0, 'boundary preTokens')
    dialect(row['version'] in ADMITTED_VERSIONS, 'boundary version ' + str(row['version']))
    return {'uuid': row['uuid'], 'timestamp': row['timestamp'], 'version': row['version'], 'trigger': meta['trigger'], 'preTokens': meta['preTokens'], 'logicalParentUuid': row.get('logicalParentUuid')}


def analyze_parent(path, session, expect=None, h0_bytes=0, marker=None):
    """Return boundary groups with same-session re-entry, plus spawn hits."""
    groups = []
    seen = set()
    hits = []
    current = {'group': None}

    def visit(desc, row):
        row_session(row, session)
        group = current['group']
        is_marker = row.get('subtype') == 'compact_boundary' or 'compactMetadata' in row
        if is_marker:
            located = {**desc}
            require(row.get('uuid') not in seen, 'DUPLICATE_BOUNDARY_UUID')
            seen.add(row.get('uuid'))
            if desc['offset'] < h0_bytes:
                # Before H0: never qualifies, never inferred; the shape is not admitted.
                current['group'] = {'boundary': {**located, 'uuid': row.get('uuid')}, 'summary': None, 'resume': None, 'pre_h0': True}
                groups.append(current['group'])
                return
            shape = boundary_shape(row)
            if group is not None and group.get('resume') is None:
                group['superseded_without_reentry'] = True
            current['group'] = {'boundary': {**located, **shape}, 'summary': None, 'resume': None, 'pre_h0': False}
            groups.append(current['group'])
            return
        if row.get('isCompactSummary') is True:
            dialect(row.get('type') == 'user' and isinstance(row.get('uuid'), str), 'compact summary row')
            if group is not None and group.get('pre_h0'):
                return
            # A summary with no post-H0 boundary in front of it is not inferred into one.
            dialect(group is not None and group['summary'] is None or desc['offset'] < h0_bytes, 'orphan compact summary')
            if group is None or group['summary'] is not None:
                return
            dialect(row.get('version') in ADMITTED_VERSIONS, 'summary version ' + str(row.get('version')))
            group['summary'] = {**desc, 'uuid': row['uuid'], 'timestamp': row.get('timestamp')}
            return
        if (group is not None and not group.get('pre_h0') and group['summary'] is not None and group['resume'] is None
                and row.get('type') in ('user', 'assistant') and isinstance(row.get('uuid'), str)
                and row.get('isMeta') is not True and row.get('isSidechain') is False):
            group['resume'] = {**desc, 'uuid': row['uuid'], 'type': row['type'], 'timestamp': row.get('timestamp')}
        if marker is not None and row.get('type') == 'assistant' and desc['offset'] >= h0_bytes:
            message = row.get('message')
            content = message.get('content') if isinstance(message, dict) else None
            for block in content if isinstance(content, list) else ():
                if (isinstance(block, dict) and block.get('type') == 'tool_use' and block.get('name') in SPAWN_TOOLS
                        and isinstance(block.get('input'), dict) and isinstance(block['input'].get('prompt'), str)
                        and marker in block['input']['prompt']):
                    hits.append({**desc, 'uuid': row.get('uuid'), 'tool_use_id': block.get('id'), 'tool': block['name']})

    observed = read_jsonl(path, visit, expect)
    return observed, groups, hits


def occurrence_id(session, boundary):
    return 'claude-boundary-' + digest(canonical({'host_id': HOST_ID, 'session_id': session, 'uuid': boundary['uuid'], 'offset': boundary['offset'], 'sha256': boundary['sha256']}))


# ------------------------------------------------------------- state helpers

def load(store, session):
    state = PENDING.load(store, session)
    if state['source'] is not None:
        require(isinstance(state['source'], dict) and state['source'].get('host_id') == HOST_ID and state['source'].get('profile_id') == PROFILE_ID, 'PENDING_STATE_FOREIGN_HOST_PROFILE')
    return state


def transcript_expect(source):
    transcript = source['transcript']
    return {'physical': transcript['physical'], 'prefix_bytes': transcript['prefix_bytes'], 'prefix_sha256': transcript['prefix_sha256']}


def session_start_for(source, boundary, following):
    return next((item for item in source['session_starts'] if item.get('matched_boundary') is None
                 and item['transcript_bytes'] >= boundary['offset'] + boundary['bytes']
                 and (following is None or item['transcript_bytes'] <= following)), None)


def association_summary(state, scope):
    rows = []
    for covered in scope:
        association = state['observations'][covered['id']]['proof'].get('precompact_association')
        rows.append({'id': covered['id'], 'basis': 'UNRECORDED' if association is None else association['basis'],
                     'candidates': None if association is None else len(association['candidates']),
                     'host_event_identity': 'NOT_ESTABLISHED', 'abandoned_signal_exclusion': 'NOT_ESTABLISHED'})
    return rows


def refresh(state):
    """Register every complete, signalled, post-H0 automatic boundary once."""
    source = state['source']
    transcript = source['transcript']
    if not Path(transcript['path']).exists():
        require(transcript['prefix_bytes'] == 0, 'TRANSCRIPT_REMOVED')
        state['source_problem'] = 'TRANSCRIPT_NOT_YET_WRITTEN'
        return {'registered': [], 'refused': [], 'awaiting': []}
    observed, groups, _ = analyze_parent(transcript['path'], state['session_id'], transcript_expect(source), source['h0_anchor']['prefix_bytes'])
    registered, refused, awaiting = [], [], []
    problems = []
    for index, group in enumerate(groups):
        boundary = group['boundary']
        following = groups[index + 1]['boundary']['offset'] if index + 1 < len(groups) else None
        previous = groups[index - 1]['boundary'] if index else None
        floor = 0 if previous is None else previous['offset'] + previous['bytes']
        if group['pre_h0']:
            if boundary['uuid'] not in source['pre_h0_boundaries']:
                source['pre_h0_boundaries'].append(boundary['uuid'])
            refused.append({'uuid': boundary['uuid'], 'reason': 'BOUNDARY_BEFORE_H0_NO_RETROACTIVE_H0'})
            continue
        identifier = occurrence_id(state['session_id'], boundary)
        if identifier in state['observations']:
            item = state['observations'][identifier]
            require(item['proof']['boundary'] == boundary, 'DUPLICATE_BOUNDARY_CONFLICT')
            late = source.setdefault('late_corroboration', {})
            if item['proof']['session_start_compact'] is None and identifier not in late:
                # The observation is immutable. A SessionStart that arrives after registration is kept
                # beside it and changes no proof, version, scope or assignment.
                start = session_start_for(source, boundary, following)
                if start is not None:
                    start['matched_boundary'] = boundary['uuid']
                    late[identifier] = {'session_start_compact': {key: start[key] for key in ('event_sha256', 'transcript_bytes')},
                                        'basis': 'RECORDED_AFTER_REGISTRATION', 'initial_observation': 'UNCHANGED'}
            continue
        if boundary['trigger'] == 'manual':
            if boundary['uuid'] not in [item['uuid'] for item in source['non_qualifying']]:
                for signal in source['signals']:
                    if signal['status'] == 'UNMATCHED' and signal['trigger'] == 'manual' and signal['transcript_bytes'] <= boundary['offset']:
                        signal['status'] = 'NON_QUALIFYING'
                        break
                source['non_qualifying'].append({'uuid': boundary['uuid'], 'offset': boundary['offset'], 'reason': 'NON_QUALIFYING_MANUAL_TRIGGER'})
            refused.append({'uuid': boundary['uuid'], 'reason': 'NON_QUALIFYING_MANUAL_TRIGGER'})
            continue
        if group.get('superseded_without_reentry'):
            refused.append({'uuid': boundary['uuid'], 'reason': 'BOUNDARY_WITHOUT_SAME_SESSION_REENTRY'})
            problems.append('BOUNDARY_WITHOUT_SAME_SESSION_REENTRY')
            continue
        if group['summary'] is None or group['resume'] is None:
            awaiting.append(boundary['uuid'])
            problems.append('COMPACTION_BOUNDARY_AWAITING_SAME_SESSION_REENTRY')
            continue
        # Eligibility: an automatic PreCompact delivery recorded after the previous boundary row and
        # before this one. The interval cannot tell an abandoned compaction's delivery from this
        # compaction's own (a missed real hook looks identical), so the nearest one is only a
        # temporal association and the proof records every candidate. Nothing here is host identity.
        candidates = [item for item in source['signals']
                      if item['status'] == 'UNMATCHED' and item['trigger'] == 'auto' and floor <= item['transcript_bytes'] <= boundary['offset']]
        if not candidates:
            refused.append({'uuid': boundary['uuid'], 'reason': 'BOUNDARY_WITHOUT_PRECOMPACT_SIGNAL'})
            problems.append('BOUNDARY_WITHOUT_PRECOMPACT_SIGNAL')
            continue
        signal = candidates[-1]
        association = {'basis': 'TEMPORAL_INTERVAL_ONLY', 'interval': {'start_bytes': floor, 'end_bytes': boundary['offset']},
                       'selection_rule': 'NEAREST_PRECEDING_UNMATCHED', 'candidates': [item['event_sha256'] for item in candidates],
                       'selected': signal['event_sha256'], 'host_event_identity': 'NOT_ESTABLISHED', 'abandoned_signal_exclusion': 'NOT_ESTABLISHED'}
        signal['status'] = 'MATCHED'
        signal['matched_boundary'] = boundary['uuid']
        # SessionStart(compact) lands after its boundary and before the next boundary row.
        start = session_start_for(source, boundary, following)
        if start is not None:
            start['matched_boundary'] = boundary['uuid']
        proof = {'host_id': HOST_ID, 'profile_id': PROFILE_ID, 'session_id': state['session_id'], 'boundary': boundary,
                 'reentry': {'summary': group['summary'], 'resume': group['resume']},
                 'transcript': {'path': observed['path'], 'physical': observed['physical'], 'prefix_bytes': observed['bytes'], 'prefix_sha256': observed['sha256']},
                 'h0': {key: source['h0'][key] for key in ('binding_generation', 'applicable_continuity_generation', 'applicable_continuity_receipt')},
                 'precompact_signal': {key: signal[key] for key in ('event_sha256', 'transcript_bytes', 'transcript_sha256')},
                 'precompact_association': association,
                 'session_start_compact': None if start is None else {key: start[key] for key in ('event_sha256', 'transcript_bytes')},
                 'dialect_verification': DIALECT_VERIFICATION, 'native_producer_runtime_equivalence': 'UNVERIFIED'}
        PENDING.add_observation(state, identifier, 'COMPLETED_RESUMED_BOUNDARY', proof)
        registered.append({'id': identifier, 'uuid': boundary['uuid'], 'version': 1})
    transcript['physical'] = observed['physical']
    transcript['prefix_bytes'] = observed['bytes']
    transcript['prefix_sha256'] = observed['sha256']
    state['source_problem'] = problems[0] if problems else None
    return {'registered': registered, 'refused': refused, 'awaiting': awaiting}


def status_value(state):
    value = PENDING.decision(state)
    source = state['source']
    value.update({'host_id': HOST_ID, 'profile_id': PROFILE_ID, 'session_id': state['session_id'],
                  'h0': None if source is None else {key: source['h0'][key] for key in ('binding_generation', 'applicable_continuity_generation', 'applicable_continuity_receipt')},
                  'unmatched_precompact_signals': [] if source is None else [item for item in source['signals'] if item['status'] == 'UNMATCHED'],
                  'non_qualifying': [] if source is None else source['non_qualifying'],
                  'pre_h0_boundaries': [] if source is None else source['pre_h0_boundaries'],
                  'late_corroboration': {} if source is None else source.get('late_corroboration', {}),
                  'precompact_association': association_summary(state, [{'id': item['id']} for item in sorted(state['observations'].values(), key=lambda item: item['proof']['boundary']['offset'])]),
                  'covered': sorted([{'id': item['id'], 'version': item['consumed_version']} for item in state['observations'].values() if item['consumed_version'] > 0], key=lambda item: item['id']),
                  'occurrences': [{'id': item['id'], 'uuid': item['proof']['boundary']['uuid'], 'offset': item['proof']['boundary']['offset'], 'version': item['version'], 'consumed_version': item['consumed_version']} for item in sorted(state['observations'].values(), key=lambda item: item['proof']['boundary']['offset'])]})
    return value


# -------------------------------------------------------------------- H0

def bind_h0(store, session, owner, transcript):
    store = Path(store).absolute()
    session = session_id(session)
    path = transcript_location(transcript, session)
    binding = h0_record(store, session, owner)
    with CORE.writer_lock(store):
        state = load(store, session)
        if path.exists():
            observed, groups, _ = analyze_parent(path, session, None, h0_bytes=1 << 62)
            anchor = {'prefix_bytes': observed['bytes'], 'prefix_sha256': observed['sha256'], 'physical': observed['physical'], 'pre_h0_boundaries': len(groups)}
        else:
            anchor = {'prefix_bytes': 0, 'prefix_sha256': None, 'physical': None, 'pre_h0_boundaries': 0}
        if state['source'] is not None:
            old = state['source']
            require(old['h0'] == binding and old['transcript']['path'] == str(path), 'H0_ALREADY_ANCHORED_DIFFERENTLY')
            return {'status': 'H0_ALREADY_ANCHORED', 'h0_anchor': old['h0_anchor'], 'state_path': str(claude_state_path(store, session)), **CEILING}
        state['source'] = {'host_id': HOST_ID, 'profile_id': PROFILE_ID, 'session_id': session, 'h0': binding, 'h0_anchor': anchor,
                           'transcript': {'path': str(path), 'physical': anchor['physical'], 'prefix_bytes': anchor['prefix_bytes'], 'prefix_sha256': anchor['prefix_sha256']},
                           'signals': [], 'session_starts': [], 'late_corroboration': {}, 'non_qualifying': [], 'pre_h0_boundaries': [], 'code': code_identity(),
                           'dialect_verification': DIALECT_VERIFICATION, 'native_producer_runtime_equivalence': 'UNVERIFIED'}
        state['source_problem'] = None
        PENDING.save(store, state)
        return {'status': 'H0_ANCHORED_BEFORE_BOUNDARIES', 'host_id': HOST_ID, 'session_id': session, 'h0_anchor': anchor, 'binding_generation': binding['binding_generation'], 'state_path': str(claude_state_path(store, session)), **CEILING}


# ------------------------------------------------------------------ hooks

def hook(store, owner, raw):
    store = Path(store).absolute()
    try:
        event = PENDING.decode(raw)
    except ValueError as exc:
        if isinstance(exc, Refusal):
            raise
        raise Refusal('UNVERIFIED_DIALECT: hook stdin is not JSON') from exc
    dialect(isinstance(event, dict), 'hook stdin object')
    dialect(event.get('hook_event_name') in HOOK_EVENTS, 'hook_event_name')
    for key in ('session_id', 'transcript_path'):
        dialect(isinstance(event.get(key), str) and event[key], 'hook ' + key)
    session = session_id(event['session_id'])
    name = event['hook_event_name']
    if name == 'PreCompact':
        dialect(event.get('trigger') in ('auto', 'manual'), 'PreCompact trigger')
    else:
        dialect(event.get('source') == 'compact', 'SessionStart source (matcher must be compact)')
    path = transcript_location(event['transcript_path'], session)
    binding = h0_record(store, session, owner)
    with CORE.writer_lock(store):
        state = load(store, session)
        require(state['source'] is not None, 'NO_H0_ANCHOR')
        require(state['source']['h0'] == binding, 'H0_CURRENTNESS_CHANGED')
        source = state['source']
        require(Path(source['transcript']['path']) == path, 'FOREIGN_TRANSCRIPT')
        require(len(source['signals']) + len(source['session_starts']) < MAX_EVENTS, 'HOOK_EVENT_BOUND')
        if path.exists():
            observed = read_settled(path, lambda desc, row: row_session(row, session), transcript_expect(source))
            size, sha = observed['bytes'], observed['sha256']
        else:
            require(source['transcript']['prefix_bytes'] == 0, 'TRANSCRIPT_REMOVED')
            size, sha = 0, None
        event_sha = digest(canonical(event))
        if name == 'PreCompact':
            record = {'event_sha256': event_sha, 'trigger': event['trigger'], 'transcript_bytes': size, 'transcript_sha256': sha}
            duplicate = any({key: item[key] for key in record} == record for item in source['signals'])
            require(not duplicate, 'DUPLICATE_EVENT')
            if event['trigger'] == 'manual':
                source['signals'].append({**record, 'status': 'NON_QUALIFYING', 'matched_boundary': None})
                PENDING.save(store, state)
                raise Refusal('NON_QUALIFYING_MANUAL_TRIGGER')
            source['signals'].append({**record, 'status': 'UNMATCHED', 'matched_boundary': None})
            state['signals'] += 1
            PENDING.save(store, state)
            return {'status': 'PRECOMPACT_SIGNAL_RECORDED', 'trigger': 'auto', 'transcript_bytes': size, **CEILING}
        record = {'event_sha256': event_sha, 'transcript_bytes': size, 'transcript_sha256': sha}
        require(not any({key: item[key] for key in record} == record for item in source['session_starts']), 'DUPLICATE_EVENT')
        source['session_starts'].append({**record, 'matched_boundary': None})
        try:
            outcome = refresh(state)
        except (Refusal, OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
            state['source_problem'] = str(exc)
            PENDING.save(store, state)
            raise
        PENDING.save(store, state)
        return scan_outcome(state, outcome)


def scan_outcome(state, outcome):
    source = state['source']
    unmatched = [item for item in source['signals'] if item['status'] == 'UNMATCHED']
    after_tail = [item for item in unmatched if not outcome['awaiting']]
    value = {'status': 'SCANNED', **outcome, 'source_problem': state['source_problem'], 'unmatched_precompact_signals': unmatched, **CEILING}
    if after_tail and not outcome['registered']:
        value['status'] = 'SCAN_REFUSED'
        value['reason'] = 'UNMATCHED_PRECOMPACT_NO_BOUNDARY_ROW'
    return value


def scan(store, session, owner):
    store = Path(store).absolute()
    with CORE.writer_lock(store):
        state = load(store, session)
        require_h0_current(store, state, owner)
        try:
            outcome = refresh(state)
        except (Refusal, OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
            state['source_problem'] = str(exc)
            PENDING.save(store, state)
            raise
        PENDING.save(store, state)
        return scan_outcome(state, outcome)


# ------------------------------------------------------------ child flow

def assignment_for(state, request):
    child = text(request.get('child_id'))
    assignment = state['assignments'].get(child)
    require(assignment is not None and assignment.get('host_id') == HOST_ID, 'FOREIGN_CHILD')
    return child, assignment


def obligation_path(store, session, value):
    return claude_state_path(store, session).parent / 'obligations' / (digest(canonical(value)) + '.json')


def immutable(path, value):
    if path.exists():
        require(CORE.read_json(path, 'immutable claude compaction record') == value, 'IMMUTABLE_RECORD_CONFLICT')
    else:
        CORE.atomic_json(path, value)
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': digest(raw)}


def reserve(store, session, owner, request):
    require(isinstance(request, dict) and set(request) == {'child_id', 'bounded_purpose', 'scope'}, 'RESERVATION_SHAPE')
    child = text(request['child_id'])
    with CORE.writer_lock(store):
        state = load(store, session)
        h0 = require_h0_current(store, state, owner)
        refresh(state)
        prior = state['assignments'].get(child)
        if prior is not None:
            require(prior['join'] is None, 'USED_CHILD_CONTEXT_REFUSED')
            require(prior.get('reservation_request') == request and prior['code'] == code_identity(), 'CONFLICTING_RESERVATION')
            return {'assignment': prior, 'obligation': prior['obligation'], 'obligation_digest': prior['obligation_digest'], 'delivery_marker': OBLIGATION_MARKER + prior['obligation_digest'], **CEILING}
        available = PENDING.available_scope(state)
        selected = request['scope']
        require(not state['source_problem'] and isinstance(selected, list) and 0 < len(selected) <= PENDING.MAX_ROWS
                and all(isinstance(item, dict) and item in available and item['kind'] == 'COMPLETED_RESUMED_BOUNDARY' for item in selected)
                and len({item['id'] for item in selected}) == len(selected), 'EXACT_BOUNDARY_SCOPE_REQUIRED')
        transcript = state['source']['transcript']
        cutoff = {key: transcript[key] for key in ('path', 'physical', 'prefix_bytes', 'prefix_sha256')}
        obligation = {'schema': 'implementaudit.claude-compaction-obligation.v1', 'host_id': HOST_ID, 'profile_id': PROFILE_ID,
                      'parent_identity': {'host_id': HOST_ID, 'session_id': session}, 'child_id': child, 'selected_child': 'audit-state',
                      'covered_boundary_versions': selected, 'observation_source_cutoff': cutoff, 'code_and_skill_pins': code_identity(),
                      'h0': {key: h0[key] for key in ('binding_generation', 'applicable_continuity_generation', 'applicable_continuity_receipt')},
                      'bounded_purpose': text(request['bounded_purpose']), 'authority_ceiling': 'NONE'}
        obligation_digest = digest(canonical(obligation))
        pin = immutable(obligation_path(store, session, obligation), obligation)
        assignment = {'host_id': HOST_ID, 'child_id': child, 'scope': selected, 'code': code_identity(), 'observations': {}, 'return': None, 'join': None,
                      'native_lifecycle': 'NOT_CLAIMED', 'reservation_request': request, 'bounded_purpose': obligation['bounded_purpose'],
                      'obligation': obligation, 'obligation_digest': obligation_digest, 'obligation_pin': pin, 'actual_child': None}
        state['assignments'][child] = assignment
        PENDING.save(store, state)
        return {'assignment': assignment, 'obligation': obligation, 'obligation_digest': obligation_digest, 'delivery_marker': OBLIGATION_MARKER + obligation_digest, **CEILING}


def child_scan(state, assignment, agent, expect=None):
    path = child_location(state['source']['transcript']['path'], agent)
    marker = OBLIGATION_MARKER + assignment['obligation_digest']
    rows = []

    def visit(desc, row):
        row_session(row, state['session_id'])
        if 'uuid' not in row:
            return
        require(row.get('isSidechain') is True and row.get('agentId') == agent, 'FOREIGN_CHILD_TRANSCRIPT')
        rows.append((desc, row))
    observed = read_jsonl(path, visit, expect)
    require(rows, 'CHILD_TRANSCRIPT_EMPTY')
    first_desc, first = rows[0]
    dialect(first.get('type') == 'user' and first.get('parentUuid') is None and first.get('version') in ADMITTED_VERSIONS, 'child opening row')
    message = first.get('message')
    content = message.get('content') if isinstance(message, dict) else None
    texts = [content] if isinstance(content, str) else [block.get('text') for block in content if isinstance(block, dict) and block.get('type') == 'text'] if isinstance(content, list) else []
    require(any(isinstance(item, str) and marker in item for item in texts), 'CHILD_OBLIGATION_NOT_DELIVERED')
    return observed, rows, {**first_desc, 'uuid': first['uuid']}


def observe_child(store, session, owner, request):
    require(isinstance(request, dict) and set(request) == {'child_id', 'agent_id'}, 'OBSERVATION_SHAPE')
    with CORE.writer_lock(store):
        state = load(store, session)
        require_h0_current(store, state, owner)
        child, assignment = assignment_for(state, request)
        require(assignment['return'] is None and assignment['join'] is None, 'OBSERVATION_AFTER_RETURN_OR_SHAPE')
        require(assignment['code'] == code_identity(), 'CHILD_OR_SOURCE_CHANGED')
        agent = request['agent_id']
        require(assignment['actual_child'] is None or assignment['actual_child']['agent_id'] == agent, 'CONFLICTING_CHILD_BINDING')
        refresh(state)
        marker = OBLIGATION_MARKER + assignment['obligation_digest']
        cutoff = assignment['obligation']['observation_source_cutoff']
        parent, _, hits = analyze_parent(cutoff['path'], session, {key: cutoff[key] for key in ('physical', 'prefix_bytes', 'prefix_sha256')}, state['source']['h0_anchor']['prefix_bytes'], marker)
        require(len(hits) == 1, 'CHILD_SPAWN_NOT_EXACT')
        spawn = hits[0]
        for covered in assignment['scope']:
            resume = state['observations'][covered['id']]['proof']['reentry']['resume']
            require(resume['offset'] + resume['bytes'] <= spawn['offset'], 'CHILD_NOT_FRESH_FOR_SCOPE')
        observed, _, opening = child_scan(state, assignment, agent)
        assignment['actual_child'] = {'agent_id': agent, 'transcript': observed['path'], 'physical': observed['physical'], 'spawn': spawn, 'opening': opening}
        observation = {'child_id': child, 'agent_id': agent, 'scope': assignment['scope'], 'code': assignment['code'], 'obligation_digest': assignment['obligation_digest'],
                       'source_cutoff': {'path': parent['path'], 'physical': parent['physical'], 'prefix_bytes': parent['bytes'], 'prefix_sha256': parent['sha256']},
                       'child_cutoff': {'path': observed['path'], 'physical': observed['physical'], 'prefix_bytes': observed['bytes'], 'prefix_sha256': observed['sha256']},
                       'spawn': spawn, 'opening': opening, 'source_problem': state['source_problem'], 'revision': state['revision']}
        identifier = digest(canonical(observation))
        assignment['observations'][identifier] = observation
        PENDING.save(store, state)
        return {'observation_id': identifier, **observation, **CEILING}


def parse_result(row, obligation_digest):
    message = row.get('message')
    content = message.get('content') if isinstance(message, dict) else None
    texts = [content] if isinstance(content, str) else [block.get('text') for block in content if isinstance(block, dict) and block.get('type') == 'text'] if isinstance(content, list) else []
    lines = [line.strip() for item in texts if isinstance(item, str) for line in item.splitlines() if line.strip().startswith(RESULT_PREFIX)]
    require(len(lines) == 1, 'CHILD_RESULT_LINE_NOT_EXACT')
    fields = {}
    for token in lines[0][len(RESULT_PREFIX):].split():
        key, sep, value = token.partition('=')
        require(sep == '=' and key in ('obligation', 'status', 'covered') and key not in fields, 'CHILD_RESULT_LINE_SHAPE')
        fields[key] = value
    require(set(fields) == {'obligation', 'status', 'covered'}, 'CHILD_RESULT_LINE_SHAPE')
    require(fields['obligation'] == obligation_digest, 'FOREIGN_CHILD_RESULT')
    covered = []
    for token in fields['covered'].split(','):
        identifier, sep, version = token.partition('@')
        require(sep == '@' and ID_RE.fullmatch(identifier) is not None and version.isdigit(), 'CHILD_RESULT_LINE_SHAPE')
        covered.append({'id': identifier, 'version': int(version)})
    return fields['status'], covered


def return_identity(state, assignment, observation_id, row_uuid, expect=None):
    observation = assignment['observations'][observation_id]
    agent = observation['agent_id']
    cutoff = observation['child_cutoff']
    observed, rows, opening = child_scan(state, assignment, agent, expect or {key: cutoff[key] for key in ('physical', 'prefix_bytes', 'prefix_sha256')})
    require(opening == observation['opening'], 'CHILD_OPENING_CHANGED')
    terminal = [(desc, row) for desc, row in rows if row.get('type') in ('user', 'assistant')]
    require(terminal and terminal[-1][1].get('uuid') == row_uuid and terminal[-1][1].get('type') == 'assistant', 'CHILD_RESULT_NOT_TERMINAL')
    desc, row = terminal[-1]
    status, covered = parse_result(row, assignment['obligation_digest'])
    require(status == 'SUCCEEDED', 'CHILD_RESULT_NOT_SUCCEEDED')
    require(covered == [{'id': item['id'], 'version': item['version']} for item in observation['scope']], 'WRONG_COVERED_SCOPE')
    return {'schema': 'implementaudit.claude-compaction-return.v1', 'host_id': HOST_ID, 'session_id': state['session_id'], 'child_id': assignment['child_id'], 'agent_id': agent,
            'obligation_digest': assignment['obligation_digest'], 'observation_id': observation_id, 'scope': observation['scope'],
            'result_row': {**desc, 'uuid': row_uuid}, 'child_prefix': {'path': observed['path'], 'physical': observed['physical'], 'prefix_bytes': observed['bytes'], 'prefix_sha256': observed['sha256']}}


def child_return(store, session, owner, request):
    require(isinstance(request, dict) and set(request) == {'child_id', 'observation_id', 'result_row_uuid'}, 'RETURN_SHAPE_OR_AUTHORITY_CLAIM')
    with CORE.writer_lock(store):
        state = load(store, session)
        require_h0_current(store, state, owner)
        child, assignment = assignment_for(state, request)
        require(assignment['join'] is None and assignment['code'] == code_identity(), 'CHILD_OR_SOURCE_CHANGED')
        require(request['observation_id'] in assignment['observations'], 'UNOBSERVED_RETURN_SCOPE')
        identity = return_identity(state, assignment, request['observation_id'], text(request['result_row_uuid']))
        result = {'child_id': child, 'status': 'SUCCEEDED', 'observation_id': request['observation_id'], 'return_digest': digest(canonical(identity)), 'identity': identity, **CEILING}
        require(assignment['return'] in (None, result), 'CONFLICTING_RETURN')
        assignment['return'] = result
        PENDING.save(store, state)
        return result


def verify_return(state, assignment):
    result = assignment['return']
    identity = result['identity']
    prefix = identity['child_prefix']
    again = return_identity(state, assignment, result['observation_id'], identity['result_row']['uuid'], {key: prefix[key] for key in ('physical', 'prefix_bytes', 'prefix_sha256')})
    # The recorded child prefix is re-hashed; the terminal result row must be unchanged.
    require({key: again[key] for key in again if key != 'child_prefix'} == {key: identity[key] for key in identity if key != 'child_prefix'}, 'CHILD_RETURN_CHANGED')
    observation = assignment['observations'][result['observation_id']]
    cutoff = observation['source_cutoff']
    read_jsonl(cutoff['path'], lambda desc, row: row_session(row, state['session_id']), {key: cutoff[key] for key in ('physical', 'prefix_bytes', 'prefix_sha256')})
    require(digest(canonical(identity)) == result['return_digest'], 'RETURN_DIGEST_CHANGED')
    return identity


def subject_value(state, assignment):
    result = assignment['return']
    source = state['source']
    return {'schema': 'implementaudit.claude-compaction-release-subject.v1', 'host_id': HOST_ID, 'profile_id': PROFILE_ID, 'session_id': state['session_id'],
            'child_id': assignment['child_id'], 'agent_id': result['identity']['agent_id'], 'obligation_digest': assignment['obligation_digest'],
            'observation_id': result['observation_id'], 'return_digest': result['return_digest'], 'covered': result['identity']['scope'],
            'precompact_association': association_summary(state, result['identity']['scope']),
            'h0': {key: source['h0'][key] for key in ('binding_generation', 'applicable_continuity_generation', 'applicable_continuity_receipt')}, 'authority_ceiling': 'NONE'}


def release_subject(store, session, owner, request):
    """Read-only: the exact subject an operator accepts before join."""
    require(isinstance(request, dict) and set(request) == {'child_id', 'return_digest'}, 'BOUNDARY_RELEASE_SUBJECT_SHAPE')
    path = claude_state_path(store, session)
    before = path.read_bytes()
    state = load(store, session)
    require_h0_current(store, state, owner)
    _, assignment = assignment_for(state, request)
    result = assignment['return']
    require(result is not None and result['status'] == 'SUCCEEDED' and result['return_digest'] == request['return_digest'], 'BOUNDARY_RELEASE_RESULT_ABSENT')
    require(assignment['code'] == code_identity(), 'BOUNDARY_RELEASE_POLICY_CHANGED_DURING_READ')
    verify_return(state, assignment)
    subject = subject_value(state, assignment)
    require(path.read_bytes() == before, 'BOUNDARY_RELEASE_STATE_CHANGED_DURING_READ')
    return {'status': 'SOURCE_BOUND_RELEASE_SUBJECT_READY', 'subject': subject, 'subject_digest': digest(canonical(subject)), 'pending_consumed': False, 'host_producer_authenticated': False, **CEILING}


def join(store, session, owner, request):
    require(isinstance(request, dict) and set(request) == {'child_id', 'return_digest', 'acceptance', 'covered'}, 'JOIN_SHAPE')
    with CORE.writer_lock(store):
        state = load(store, session)
        require_h0_current(store, state, owner)
        child, assignment = assignment_for(state, request)
        if assignment['join'] is not None:
            require(assignment['join_request'] == request, 'ADMITTED_EPISODE_RETRY_DIFFERS')
            return assignment['join']
        require(assignment['code'] == code_identity(), 'CHILD_OR_SOURCE_CHANGED')
        result = assignment['return']
        require(result is not None and result['status'] == 'SUCCEEDED' and result['return_digest'] == request['return_digest'], 'EXACT_SUCCESSFUL_RETURN_REQUIRED')
        identity = verify_return(state, assignment)
        subject = subject_value(state, assignment)
        require(request['acceptance'] == digest(canonical(subject)), 'ACCEPTANCE_NOT_EXACT_SUBJECT')
        observation = assignment['observations'][result['observation_id']]
        require(request['covered'] == observation['scope'] == identity['scope'] == assignment['scope'], 'WRONG_COVERED_SCOPE')
        for covered in observation['scope']:
            item = state['observations'].get(covered['id'])
            require(item is not None and PENDING.scope_owners(state, covered['id']) == [child] and covered['version'] <= item['version']
                    and item['consumed_version'] < covered['version'], 'FOREIGN_RETURN_COVERAGE')
        episode = {'schema': 'implementaudit.claude-compaction-episode.v1', 'subject': subject, 'subject_digest': request['acceptance'],
                   'obligation_pin': assignment['obligation_pin'], 'return_identity': identity, 'observation': observation, 'authority_ceiling': 'NONE'}
        pin = immutable(claude_state_path(store, session).parent / 'episodes' / (digest(canonical(episode)) + '.json'), episode)
        PENDING.apply_covered_versions(state, observation['scope'])
        joined = {'status': 'JOINED_EVIDENCE_ONLY', 'host_id': HOST_ID, 'child_id': child, 'return_digest': result['return_digest'], 'covered': observation['scope'],
                  'pending_consumed': True, 'host_producer_authenticated': False, 'source_owner': PROFILE_ID, 'episode': pin, 'acceptance': request['acceptance'],
                  'native_producer_runtime_equivalence': 'UNVERIFIED', **CEILING}
        assignment['accepted'] = request['acceptance']
        assignment['join'] = joined
        assignment['join_request'] = request
        PENDING.save(store, state)
        return joined


# ----------------------------------------------------------------- export

def export(store, session, owner):
    path = claude_state_path(store, session)
    before = path.read_bytes()
    state = load(store, session)
    h0 = require_h0_current(store, state, owner)
    source = state['source']
    rows = [{key: item[key] for key in ('id', 'kind', 'version', 'consumed_version')} | {'proof': item['proof'], 'assignment_children': sorted(PENDING.scope_owners(state, item['id']))}
            for item in sorted(state['observations'].values(), key=lambda item: item['proof']['boundary']['offset'])]
    joined = [item for item in state['assignments'].values() if item.get('join') is not None]
    require(len(joined) <= 1, 'SELECTED_EPISODE_ASSIGNMENT_AMBIGUOUS')
    episode = None
    if joined:
        assignment = joined[0]
        episode_raw, _ = PENDING.OBSERVATION.artifact(assignment['join']['episode'])
        obligation_raw, _ = PENDING.OBSERVATION.artifact(assignment['obligation_pin'])
        episode = {'child_id': assignment['child_id'], 'obligation': assignment['obligation'], 'obligation_digest': assignment['obligation_digest'], 'obligation_pin': assignment['obligation_pin'],
                   'return': assignment['return'], 'subject': subject_value(state, assignment), 'join': assignment['join'],
                   'episode_record': PENDING.decode(episode_raw), 'observation': assignment['observations'][assignment['return']['observation_id']]}
        require(PENDING.decode(obligation_raw) == assignment['obligation'], 'SELECTED_EPISODE_OBLIGATION_CHANGED')
    value = {'schema': EXPORT_SCHEMA, 'status': 'AVAILABLE' if episode else 'NO_JOINED_EPISODE', 'host_id': HOST_ID, 'profile_id': PROFILE_ID, 'session_id': session,
             'h0': h0, 'h0_anchor': source['h0_anchor'], 'transcript_cutoff': source['transcript'], 'code_pins': code_identity(),
             'pending': {'revision': state['revision'], 'observations': rows,
                         'covered_scope': [] if episode is None else episode['join']['covered'],
                         'pending_scope': [{key: row[key] for key in ('id', 'version', 'kind')} for row in rows if row['version'] > row['consumed_version']]},
             'signals': source['signals'], 'non_qualifying': source['non_qualifying'], 'pre_h0_boundaries': source['pre_h0_boundaries'],
             'late_corroboration': source.get('late_corroboration', {}),
             'episode': episode, 'dialect_verification': DIALECT_VERIFICATION, 'native_producer_runtime_equivalence': 'UNVERIFIED', 'authority_ceiling': 'NONE'}
    require(path.read_bytes() == before, 'SELECTED_EPISODE_CHANGED_DURING_READ')
    return {**value, 'export_digest': digest(canonical(value))}


def session_start_in_interval(value, boundary, start):
    """Producer window: after this boundary row, no later than the next boundary row.

    The export shows only registered and manual boundaries. Where none follows, the
    upper bound is unavailable and stays unverified; the lower bound is always checked.
    """
    later = [item['proof']['boundary']['offset'] for item in value['pending']['observations']] + [item['offset'] for item in value['non_qualifying']]
    ceiling = min((offset for offset in later if offset > boundary['offset']), default=None)
    return start['transcript_bytes'] >= boundary['offset'] + boundary['bytes'] and (ceiling is None or start['transcript_bytes'] <= ceiling)


def verify_export(value, check_transcripts=False):
    """Cold receiver: no store, no H0 store, no writes."""
    require(isinstance(value, dict) and value.get('schema') == EXPORT_SCHEMA and value.get('host_id') == HOST_ID and value.get('profile_id') == PROFILE_ID, 'EXPORT_SCHEMA')
    body = {key: item for key, item in value.items() if key != 'export_digest'}
    require(digest(canonical(body)) == value.get('export_digest'), 'EXPORT_DIGEST_MISMATCH')
    require(value['authority_ceiling'] == 'NONE' and value['h0']['host_id'] == HOST_ID and value['h0']['host_session_id'] == value['session_id'], 'EXPORT_H0_SHAPE')
    rows = {row['id']: row for row in value['pending']['observations']}
    for row in rows.values():
        require(row['id'] == occurrence_id(value['session_id'], row['proof']['boundary']) and row['kind'] == 'COMPLETED_RESUMED_BOUNDARY'
                and row['proof']['boundary']['trigger'] == 'auto' and row['proof']['boundary']['offset'] >= value['h0_anchor']['prefix_bytes']
                and row['proof']['h0'] == {key: value['h0'][key] for key in ('binding_generation', 'applicable_continuity_generation', 'applicable_continuity_receipt')}, 'EXPORT_OCCURRENCE_INVALID')
    for row in rows.values():
        association = row['proof'].get('precompact_association')
        require(isinstance(association, dict) and association['basis'] == 'TEMPORAL_INTERVAL_ONLY' and association['host_event_identity'] == 'NOT_ESTABLISHED'
                and association['abandoned_signal_exclusion'] == 'NOT_ESTABLISHED' and association['selected'] == row['proof']['precompact_signal']['event_sha256']
                and association['selected'] in association['candidates'], 'EXPORT_ASSOCIATION_INVALID')
    for row in rows.values():
        start = row['proof']['session_start_compact']
        require(start is None or session_start_in_interval(value, row['proof']['boundary'], start), 'EXPORT_SESSION_START_INTERVAL_INVALID')
    for identifier, late in value.get('late_corroboration', {}).items():
        boundary = rows[identifier]['proof']['boundary'] if identifier in rows else None
        require(boundary is not None and rows[identifier]['proof']['session_start_compact'] is None and late['basis'] == 'RECORDED_AFTER_REGISTRATION'
                and session_start_in_interval(value, boundary, late['session_start_compact']), 'EXPORT_LATE_CORROBORATION_INVALID')
    pending = [{'id': row['id'], 'version': row['version'], 'kind': row['kind']} for row in value['pending']['observations'] if row['version'] > row['consumed_version']]
    require(pending == value['pending']['pending_scope'], 'EXPORT_PENDING_SCOPE_MISMATCH')
    episode = value['episode']
    if episode is not None:
        join_value = episode['join']
        covered = join_value['covered']
        require(value['status'] == 'AVAILABLE' and join_value['status'] == 'JOINED_EVIDENCE_ONLY' and covered == value['pending']['covered_scope']
                and covered == episode['return']['identity']['scope'] == episode['obligation']['covered_boundary_versions'] == episode['subject']['covered'], 'EXPORT_COVERED_SCOPE_MISMATCH')
        for item in covered:
            require(item['id'] in rows and rows[item['id']]['consumed_version'] >= item['version'], 'EXPORT_COVERED_NOT_CONSUMED')
        require(digest(canonical(episode['return']['identity'])) == episode['return']['return_digest'] == join_value['return_digest'], 'EXPORT_RETURN_DIGEST_MISMATCH')
        require(digest(canonical(episode['subject'])) == join_value['acceptance'] == episode['episode_record']['subject_digest'], 'EXPORT_ACCEPTANCE_MISMATCH')
        require(digest(canonical(episode['obligation'])) == episode['obligation_digest'] == episode['subject']['obligation_digest'], 'EXPORT_OBLIGATION_MISMATCH')
        require(digest(canonical(episode['episode_record'])) + '.json' == Path(join_value['episode']['path']).name, 'EXPORT_EPISODE_RECORD_MISMATCH')
    else:
        require(value['status'] == 'NO_JOINED_EPISODE' and value['pending']['covered_scope'] == [], 'EXPORT_STATUS')
    checked = []
    if check_transcripts:
        for row in rows.values():
            cutoff = row['proof']['transcript']
            read_jsonl(cutoff['path'], lambda desc, item: row_session(item, value['session_id']), {key: cutoff[key] for key in ('physical', 'prefix_bytes', 'prefix_sha256')})
            checked.append(cutoff['path'])
        if episode is not None:
            prefix = episode['return']['identity']['child_prefix']
            read_jsonl(prefix['path'], lambda desc, item: None, {key: prefix[key] for key in ('physical', 'prefix_bytes', 'prefix_sha256')})
            checked.append(prefix['path'])
    return {'status': 'EXPORT_VERIFIED_COLD', 'export_digest': value['export_digest'], 'covered': value['pending']['covered_scope'],
            'pending_scope': value['pending']['pending_scope'], 'transcripts_rechecked': sorted(set(checked)), 'host_producer_authenticated': False, **CEILING}


# -------------------------------------------------------------------- CLI

ACTIONS = ('bind-h0', 'hook', 'scan', 'status', 'reserve', 'observe-child', 'return', 'release-subject', 'join', 'export', 'verify-export')


def operate(args, raw):
    request = PENDING.decode(raw) if raw.strip() else None
    if args.action == 'verify-export':
        return verify_export(request, args.check_transcripts)
    store = Path(args.store).absolute()
    owner = text(args.owner_id)
    if args.action == 'hook':
        return hook(store, owner, raw)
    session = session_id(args.session)
    if args.action == 'bind-h0':
        require(request is None and args.transcript, 'BIND_H0_SHAPE')
        return bind_h0(store, session, owner, args.transcript)
    if args.action == 'status':
        require(request is None, 'STATUS_IS_NONOBSERVING')
        state = load(store, session)
        require_h0_current(store, state, owner)
        return status_value(state)
    if args.action == 'scan':
        require(request is None, 'SCAN_SHAPE')
        return scan(store, session, owner)
    if args.action == 'export':
        return export(store, session, owner)
    operation = {'reserve': reserve, 'observe-child': observe_child, 'return': child_return, 'release-subject': release_subject, 'join': join}[args.action]
    return operation(store, session, owner, request)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--store')
    parser.add_argument('--owner-id')
    parser.add_argument('--session')
    parser.add_argument('--transcript')
    parser.add_argument('--check-transcripts', action='store_true')
    parser.add_argument('action', choices=ACTIONS)
    args = parser.parse_args(argv)
    raw = sys.stdin.buffer.read((1 << 20) + 1) if args.action in ('hook', 'reserve', 'observe-child', 'return', 'release-subject', 'join', 'verify-export') else b''
    hooked = args.action == 'hook'
    try:
        require(len(raw) <= 1 << 20, 'REQUEST_BYTE_BOUND')
        require(args.action == 'verify-export' or (args.store and args.owner_id), 'STORE_AND_OWNER_REQUIRED')
        result = operate(args, raw)
        code = 2 if result.get('status') == 'SCAN_REFUSED' else 0
    except (Refusal, OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        result = {'status': 'PENDING_OPERATION_REFUSED', 'reason': str(exc), 'host_id': HOST_ID, **CEILING}
        code = 2
    payload = json.dumps(result, sort_keys=True)
    if hooked:
        # SessionStart stdout is injected into the model context; keep it clean.
        # Never block the host: the hook always exits 0 and reports on stderr.
        sys.stderr.write(payload + "\n")
        return 0
    sys.stdout.write(payload + "\n")
    return code


if __name__ == '__main__':
    raise SystemExit(main())
