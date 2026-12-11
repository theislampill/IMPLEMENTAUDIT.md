"""Existing owner generic nonprotected projection. Historical private selectors are excluded."""
import hashlib
import importlib.util
import os
from pathlib import Path
import re
HERE = Path(__file__).resolve().parent
OBSERVATION = HERE / 'compaction-result-observation.py'
READER = HERE / 'codex-recovery-native-reader.py'

def require(value, reason):
    if not value:
        raise ValueError(reason)

def observation(policy):
    require(policy['descriptor']['profile_id'] in SOURCE_PROFILES, 'NONPROTECTED_PROJECTION_PROFILE_REQUIRED')
    key = str(Path('implementaudit/scripts/compaction-result-observation.py'))
    return _np_module({'path': str(OBSERVATION), 'bytes': OBSERVATION.stat().st_size, 'sha256': policy['code_and_skill_pins'][key]}, 'compaction-result-observation.py')

def host_binding(obs, context, policy):
    require(context['profile_id'] in SOURCE_PROFILES, 'NONPROTECTED_PROJECTION_PROFILE_REQUIRED')
    return nonprotected_host_binding(obs, context, policy)

def sealed_prefix(obs, context, role, end):
    source = context[role]
    path, first = obs.physical(source['path'])
    # The complete registered-source prefix is distinct from selected evidence.
    # Preserve the existing owned-stdio and historical-profile acquisition bound.
    maximum = obs.MAX_NATIVE_SOURCE_PREFIX_BYTES if context.get('profile_id') == obs.NONPROTECTED_PROFILE else obs.MAX_TOTAL
    require(obs.identity(first) == source['physical'] and type(end) is int and (source['metadata']['bytes'] <= end <= first.st_size) and (end <= maximum), 'CURRENT_PUBLIC_PREFIX_BOUND')
    h = hashlib.sha256()
    with path.open('rb') as stream:
        require(obs.identity(os.fstat(stream.fileno())) == source['physical'], 'CURRENT_PUBLIC_PREFIX_CHANGED')
        remaining = end
        while remaining:
            block = stream.read(min(65536, remaining))
            require(block, 'CURRENT_PUBLIC_PREFIX_CHANGED')
            h.update(block)
            remaining -= len(block)
    _, last = obs.physical(path)
    require(obs.identity(last) == source['physical'] and last.st_size >= end, 'CURRENT_PUBLIC_PREFIX_CHANGED')
    return {'role': role, 'physical': source['physical'], 'prefix_bytes': end, 'prefix_sha256': h.hexdigest()}

def active_public_turn(obs, context, role, pin, retained):
    """Stream the whole declared physical turn under the pinned acquisition policy.

    Selected records retain their separate 64-row / 2 MiB / 256 KiB limits.
    Larger physical turns supply no host authentication or acceptance authority.
    """
    expanded = context.get('profile_id') == obs.NONPROTECTED_PROFILE
    maximum = obs.MAX_NATIVE_TURN_BYTES if expanded else obs.MAX_TOTAL
    frame_limit = obs.MAX_NATIVE_TURN_FRAME if expanded else obs.MAX_RECORD
    record_limit = obs.MAX_NATIVE_TURN_RECORDS if expanded else obs.MAX_RECORDS
    anchor = context['parent_turn_start'] if role == 'parent' else context['child_activation']
    start = anchor['locator']['offset']
    end = pin['locator']['offset'] + pin['locator']['bytes']
    require(0 <= start < end and end - start <= maximum, 'CURRENT_PUBLIC_TURN_RANGE_BOUND')
    path, info = obs.physical(context[role]['path'])
    require(obs.identity(info) == context[role]['physical'], 'CURRENT_PUBLIC_PREFIX_CHANGED')
    active = None
    count = 0
    with path.open('rb') as stream:
        require(obs.identity(os.fstat(stream.fileno())) == context[role]['physical'], 'CURRENT_PUBLIC_PREFIX_CHANGED')
        stream.seek(start)
        position = start
        while position < end:
            raw = stream.readline(min(frame_limit + 1, end - position))
            require(raw and raw.endswith(b'\n') and (len(raw) <= frame_limit), 'CURRENT_PUBLIC_TURN_FRAME')
            row = obs.json.loads(raw, object_pairs_hook=obs.unique)
            count += 1
            require(isinstance(row, dict) and isinstance(row.get('payload'), dict) and isinstance(row.get('type'), str), 'CURRENT_PUBLIC_TURN_FRAME')
            require(count <= record_limit, 'CURRENT_PUBLIC_TURN_RANGE_BOUND')
            if row.get('type') == 'event_msg' and row['payload'].get('type') == 'task_started' or row.get('type') == 'turn_context':
                active = row['payload'].get('turn_id')
            position += len(raw)
        final = os.fstat(stream.fileno())
        require(obs.identity(final) == context[role]['physical'] and final.st_size >= end, 'CURRENT_PUBLIC_PREFIX_CHANGED')
    _, last = obs.physical(path)
    require(obs.identity(last) == context[role]['physical'] and last.st_size >= end, 'CURRENT_PUBLIC_PREFIX_CHANGED')
    require(active == retained['id']['turn_id'], 'CURRENT_PUBLIC_WRONG_ACTIVE_TURN')

def native_public_binding(obs, context, policy, pins):
    require(context['profile_id'] in SOURCE_PROFILES, 'NONPROTECTED_PROJECTION_PROFILE_REQUIRED')
    return nonprotected_public_binding(obs, context, policy, pins)

def tool_calls(obs, records, context=None, before_load=None):
    calls = {}
    completed = set()
    inventory = []
    for record in records[1:]:
        row = record['row']
        if row['type'] != 'response_item':
            continue
        payload = row['payload']
        kind = payload.get('type')
        if kind in ('custom_tool_call', 'function_call'):
            call_id = payload.get('call_id')
            require(isinstance(call_id, str) and call_id and (call_id not in calls) and isinstance(payload.get('name'), str) and payload['name'], 'SOURCE_OWNER_EFFECT_CALL_SHAPE')
            command = payload.get('input') if kind == 'custom_tool_call' else payload.get('arguments')
            require(isinstance(command, str), 'SOURCE_OWNER_EFFECT_CALL_SHAPE')
            calls[call_id] = record
            inventory.append({'kind': kind, 'name': payload['name'], 'call_id': call_id, 'call': record['locator'], 'input_sha256': obs.digest(command.encode('utf-8'))})
        elif kind in ('custom_tool_call_output', 'function_call_output'):
            call_id = payload.get('call_id')
            require(isinstance(call_id, str) and call_id in calls and (call_id not in completed) and ((kind == 'custom_tool_call_output') == (calls[call_id]['row']['payload']['type'] == 'custom_tool_call')), 'SOURCE_OWNER_EFFECT_OUTPUT_ASSOCIATION')
            completed.add(call_id)
            item = next((value for value in inventory if value['call_id'] == call_id))
            item['output'] = record['locator']
        elif kind == 'additional_tools':
            require(context is not None and context.get('profile_id') == obs.NONPROTECTED_PROFILE and
                obs.qualified_same_source_ticks(context, records) and
                obs.inert_preload_tool_declaration(record, before_load),
                'SOURCE_OWNER_UNQUALIFIED_TOOL_DECLARATION')
        elif kind not in ('reasoning', 'message', 'agent_message'):
            raise ValueError('SOURCE_OWNER_UNCLASSIFIED_EFFECT_ROW')
    require(set(calls) == completed, 'SOURCE_OWNER_UNSETTLED_EFFECT_CALL')
    return obs.digest(obs.canonical(inventory))

def boundary_cutoff(obs, context, prepared):
    """Recheck the sealed parent prefix after transport, with unchanged128 MiB bound."""
    cutoff = prepared['obligation']['observation_source_cutoff']
    source = context['parent']
    require(isinstance(cutoff, dict) and cutoff.get('path') == source['path'] and (cutoff.get('physical') == source['physical']) and (type(cutoff.get('prefix_bytes')) is int) and (0 < cutoff['prefix_bytes'] <= obs.MAX_RECORDS * obs.MAX_TOTAL), 'SOURCE_OWNER_BOUNDARY_CUTOFF_CHANGED')
    path, first = obs.physical(source['path'])
    require(obs.identity(first) == source['physical'] and cutoff['prefix_bytes'] <= first.st_size <= obs.MAX_RECORDS * obs.MAX_TOTAL, 'SOURCE_OWNER_BOUNDARY_SOURCE_BOUND')
    digestor = hashlib.sha256()
    with path.open('rb') as stream:
        require(obs.identity(os.fstat(stream.fileno())) == source['physical'], 'SOURCE_OWNER_BOUNDARY_SOURCE_CHANGED')
        remaining = cutoff['prefix_bytes']
        while remaining:
            raw = stream.read(min(65536, remaining))
            require(raw, 'SOURCE_OWNER_BOUNDARY_SOURCE_TRUNCATED')
            digestor.update(raw)
            remaining -= len(raw)
        opened = os.fstat(stream.fileno())
    _, last = obs.physical(path)
    require(obs.identity(first) == obs.identity(opened) == obs.identity(last) and (first.st_size, first.st_mtime_ns) == (opened.st_size, opened.st_mtime_ns) == (last.st_size, last.st_mtime_ns) and (digestor.hexdigest() == cutoff['prefix_sha256']), 'SOURCE_OWNER_BOUNDARY_CUTOFF_CHANGED')

def release_subject(obs, context, prepared, result, accepted, candidate_pin, q_pin, child_terminal, policy=None):
    terminal_row, terminal_pin = obs.resolve_record(context, 'child', child_terminal)
    require(terminal_row['type'] == 'event_msg' and terminal_row['payload'].get('type') == 'task_complete', 'SOURCE_OWNER_CHILD_TERMINAL_ABSENT')
    obs.before(result['identity']['child_final'], terminal_pin)
    end = terminal_pin['locator']['offset'] + terminal_pin['locator']['bytes']
    general = context['profile_id'] in obs.BOUNDARY_PROFILES
    if general:
        boundary_cutoff(obs, context, prepared)
        _, current = obs.physical(context['child']['path'])
        require(end == current.st_size, 'SOURCE_OWNER_TERMINAL_NOT_FINAL')
        activation, _ = obs.resolve_record(context, 'child', context['child_activation']['locator'])
        require(terminal_row['payload'].get('turn_id') == activation['payload'].get('turn_id') and isinstance(terminal_row['payload'].get('turn_id'), str) and terminal_row['payload']['turn_id'], 'SOURCE_OWNER_TERMINAL_TURN_DIFFERS')
    records, prefix = obs.hold_records(context, cutoff=end)
    require(records[-1]['locator'] == terminal_pin['locator'], 'SOURCE_OWNER_TERMINAL_PREFIX_DIFFERS')
    if context['profile_id'] in (obs.CURRENT_BOUNDARY_PROFILE, *SOURCE_PROFILES):
        require(policy is not None, 'CURRENT_PUBLIC_POLICY_REQUIRED')
        native_public_binding(obs, context, policy, [context['open'], prepared['authorization']['route_record'], prepared['authorization']['record'], result['identity']['child_final'], accepted['record']])
    return {'schema': 'implementaudit.compaction-boundary-release.v1' if general else 'implementaudit.compaction-current-release.v1', **({'covered_boundary_versions': prepared['obligation']['covered_boundary_versions']} if general else {}), 'child_id': context['actual_child_identity']['agent_path'], 'observation_id': prepared['obligation']['observation_id'], 'candidate_sha256': candidate_pin['sha256'], 'Q_sha256': q_pin['sha256'], 'result_digest': result['return_digest'], 'acceptance_digest': obs.digest(obs.canonical(accepted)), 'child_terminal': child_terminal, 'child_prefix_sha256': prefix['prefix_sha256'], 'observed_tool_calls_sha256': tool_calls(obs, records, context, prepared['authorization']['load_identity']['call']['locator']['offset']), 'effect_reconciliation': 'NO_UNRECONCILED_EFFECTS', 'explicit_release': 'GRANTED', 'authority_ceiling': 'NONE'}

def _validate_source_episode(candidate, candidate_pin, context, prepared, result, accepted, policy, q_pin, custody_root, release_evidence):
    obs = observation(policy)
    if context.get('source_association') == 'PUBLIC_OPEN_SPAWN_ACTIVATION_STRUCTURAL_UNQUALIFIED':
        require(isinstance(context['child'].get('settings_envelope'), dict), 'SOURCE_OWNER_CURRENT_SETTINGS_MISSING')
    binding = host_binding(obs, context, policy)
    obs.closed(release_evidence, ('child_terminal', 'parent_release'), 'SOURCE_OWNER_RELEASE_EVIDENCE_SHAPE')
    subject = release_subject(obs, context, prepared, result, accepted, candidate_pin, q_pin, release_evidence['child_terminal'], policy=policy)
    row, release_pin = obs.resolve_record(context, 'parent', release_evidence['parent_release'])
    observed = obs.typed_message(row, tuple(subject), subject['schema'], context=context)
    require(observed == subject, 'SOURCE_OWNER_ROOT_RELEASE_DIFFERS')
    obs.before(accepted['record'], release_pin)
    terminal_pin = obs.resolve_record(context, 'child', release_evidence['child_terminal'])[1]
    obs.before(terminal_pin, release_pin)
    public_binding = None
    if context['profile_id'] in (obs.CURRENT_BOUNDARY_PROFILE, *SOURCE_PROFILES):
        public_binding = native_public_binding(obs, context, policy, [context['open'], prepared['authorization']['route_record'], prepared['authorization']['record'], result['identity']['child_final'], accepted['record'], release_pin])
    return {'schema': 'implementaudit.source-owner-episode-attestation.v1', 'issuer_id': policy['descriptor']['authenticating_source_owner']['issuer_id'], 'policy_digest': policy['policy_digest'], 'candidate_sha256': candidate_pin['sha256'], 'Q_sha256': q_pin['sha256'], 'parent_identity': candidate['parent_identity'], 'actual_child_identity': candidate['actual_child_identity'], 'obligation_digest': candidate['obligation_digest'], 'result_digest': result['return_digest'], 'acceptance_digest': candidate['exact_acceptance_digest'], 'parent_source_physical': context['parent']['physical'], 'child_source_physical': context['child']['physical'], 'host_source_binding': binding, 'release_evidence': release_evidence, 'terminal_effect_release': obs.terminal_release_identity(context, prepared, candidate), 'authority_ceiling': 'NONE', **({'current_public_record_binding': public_binding} if public_binding is not None else {})}
NONPROTECTED_PROFILE = 'codex-app-bounded-public-nonprotected-v1'
NONPROTECTED_SELECTION_PIN = None
ORDINARY_SELECTION_PIN = None

class NonprotectedNativeReadRefusal(ValueError):

    def __init__(self, report):
        super().__init__('NONPROTECTED_NATIVE_READ_UNQUALIFIED')
        self.native_report = report

def _np_read_pin(pin, maximum, custody=None):
    import stat
    require(isinstance(pin, dict) and set(pin) == {'path', 'bytes', 'sha256'} and (type(pin['bytes']) is int) and (0 < pin['bytes'] <= maximum) and isinstance(pin['sha256'], str) and re.fullmatch('[0-9a-f]{64}', pin['sha256']), 'NONPROTECTED_PIN_SHAPE')
    path = Path(pin['path'])
    require(path.is_absolute() and Path(os.path.realpath(path)) == path, 'NONPROTECTED_PIN_ALIAS')
    before = path.stat()
    parents = [(item, item.lstat()) for item in (path, *path.parents)]
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and (before.st_size == pin['bytes']) and all((not stat.S_ISLNK(info.st_mode) and (not getattr(info, 'st_file_attributes', 0) & 1024) for _, info in parents)), 'NONPROTECTED_PIN_PHYSICAL')
    opener = path.open('rb') if custody is None else custody.held_file(path, allow_append=False)
    with opener as stream:
        opened = os.fstat(stream.fileno())
        require((opened.st_dev, opened.st_ino, opened.st_size, opened.st_nlink) == (before.st_dev, before.st_ino, before.st_size, 1), 'NONPROTECTED_PIN_CHANGED')
        raw = stream.read(before.st_size)
        after = os.fstat(stream.fileno())
    require(len(raw) == before.st_size and hashlib.sha256(raw).hexdigest() == pin['sha256'] and ((after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_nlink) == (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, 1)) and all(((item.lstat().st_dev, item.lstat().st_ino) == (info.st_dev, info.st_ino) for item, info in parents)), 'NONPROTECTED_PIN_CHANGED')
    return raw

def _np_module(pin, basename, custody=None):
    import types
    require(Path(pin['path']).name == basename and Path(pin['path']).parent == HERE, 'NONPROTECTED_MODULE_OWNER_PATH')
    raw = _np_read_pin(pin, 512 * 1024, custody)
    module = types.ModuleType('_nonprotected_' + basename.replace('.', '_'))
    module.__file__ = pin['path']
    exec(compile(raw, pin['path'], 'exec', dont_inherit=True), module.__dict__)
    return module

def _np_selection():
    import json
    pin = selected_source_pin_v1()
    require(pin is not None, 'NONPROTECTED_FIXED_SELECTION_UNBOUND')
    raw = _np_read_pin(pin, 256 * 1024)

    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'NONPROTECTED_SELECTION_DUPLICATE_KEY')
            result[key] = value
        return result
    selected = json.loads(raw, object_pairs_hook=unique)
    if MECHANICAL_SELECTION_PIN is not None:
        return validate_mechanical_selection_v1(selected)
    if OWNED_STDIO_SELECTION_PIN is not None:
        return validate_owned_stdio_selection_shape_v1(selected)
    required = {'schema', 'profile_id', 'root_thread_id', 'root_agent_path', 'root_source', 'session_root', 'cwd', 'cli_version', 'native_version', 'desktop_version', 'host_process', 'desktop_process', 'native_executable', 'desktop_executable', 'desktop_asar', 'config_file', 'runtime_helpers', 'episode_owner', 'pending_owner'}
    require(isinstance(selected, dict) and required <= set(selected) <= required | {'child_initial_settings_sha256'} and (selected['schema'] == 'implementaudit.codex-nonprotected-provider-selection.v1') and (selected['profile_id'] == NONPROTECTED_PROFILE) and (set(selected['runtime_helpers']) == {'bounded_native_reader.py', 'bounded_source_owner.py', 'bounded_file_custody.py'}), 'NONPROTECTED_FIXED_SELECTION_SHAPE')
    if 'child_initial_settings_sha256' in selected:
        require(selected['native_version'] == 'codex-cli 0.164.0-alpha.11.1' and
                isinstance(selected['child_initial_settings_sha256'], str) and
                re.fullmatch('[0-9a-f]{64}', selected['child_initial_settings_sha256']) is not None,
                'NONPROTECTED_CHILD_SETTINGS_BASELINE')
    pointer = selected['pending_owner']
    require(isinstance(pointer, dict) and set(pointer) == {'store', 'session_id', 'owner_id'} and isinstance(pointer['store'], str) and Path(pointer['store']).is_absolute() and (pointer['session_id'] == selected['root_thread_id']) and isinstance(pointer['owner_id'], str) and pointer['owner_id'], 'NONPROTECTED_FIXED_PENDING_OWNER_SHAPE')
    return selected

def selected_custody_v1(selected):
    custody = _np_module(selected['runtime_helpers']['bounded_file_custody.py'], 'bounded_file_custody.py')
    if selected.get('profile_id') in (FRESH_CANARY_PROFILE, MECHANICAL_PROFILE):
        return FreshCanaryPosixCustodyV1()
    return custody

def _np_runtime(obs, code_pins):
    selected = _np_selection()
    custody = selected_custody_v1(selected)
    protocol = _np_module(selected['runtime_helpers']['bounded_native_reader.py'], 'bounded_native_reader.py', custody)
    helpers = _np_module(selected['runtime_helpers']['bounded_source_owner.py'], 'bounded_source_owner.py', custody)
    protocol.custody = helpers.custody = custody
    helpers._observation_owner = obs
    reader_key = str(Path('implementaudit/scripts/codex-recovery-native-reader.py'))
    require(reader_key in code_pins, 'NONPROTECTED_READER_CODE_PIN_ABSENT')
    reader_pin = {'path': str(READER), 'bytes': READER.stat().st_size, 'sha256': code_pins[reader_key]}
    reader = _np_module(reader_pin, 'codex-recovery-native-reader.py', custody)
    require(callable(getattr(reader, 'native_read_nonprotected', None)), 'NONPROTECTED_READER_ENTRY_ABSENT')
    return (selected, custody, protocol, helpers, reader)

def _np_call(runtime, methods, child_id=None):
    selected, _, protocol, helpers, reader = runtime
    report = reader.native_read_nonprotected(selected, methods, child_id=child_id, protocol_helper=protocol)
    try:
        helpers.qualified_protocol(report)
    except ValueError as error:
        raise NonprotectedNativeReadRefusal(report) from error
    return report

def _np_episode(runtime):
    selected, custody, _, _, _ = runtime
    owner = selected['episode_owner']
    require(isinstance(owner, dict) and set(owner) == {'module_pin', 'repository', 'controller'} and isinstance(owner['repository'], str) and isinstance(owner['controller'], str) and owner['controller'], 'NONPROTECTED_CANONICAL_EPISODE_OWNER_UNBOUND')
    route = _np_module(owner['module_pin'], 'route-transaction.py', custody)
    require(callable(getattr(route, 'read_current_episode_binding_v1', None)), 'NONPROTECTED_CANONICAL_EPISODE_ENTRY_ABSENT')
    binding = route.read_current_episode_binding_v1(Path(owner['repository']), owner['controller'])
    require(binding.get('schema') == 'implementaudit.r0033-current-episode-binding.v1' and binding.get('authority_ceiling') == 'NONE' and (binding.get('canonical_route_currentness') == 'VALIDATED_AT_READ') and (binding.get('host_and_scope', {}).get('host_session_id') == selected['root_thread_id']) and isinstance(binding.get('logical_task'), str) and re.fullmatch('[a-z0-9][a-z0-9_-]{0,127}', binding['logical_task']) and isinstance(binding.get('opening_digest'), str), 'NONPROTECTED_CANONICAL_EPISODE_BINDING')
    return binding

def _np_subject(runtime):
    episode = _np_episode(runtime)
    subject = (runtime[3]._subject_from_owned_stdio_episode_v1 if runtime[0]['profile_id'] in OWNED_PROFILES else runtime[3]._subject_from_episode_v1)(runtime, episode, _np_call)
    require(_np_episode(runtime) == episode, 'NONPROTECTED_CANONICAL_EPISODE_CHANGED_DURING_NATIVE_READ')
    return subject


def nonprotected_bind_sources(obs, request, code_pins):
    """Bind actual source-selected child to canonical OPEN and real host events."""
    if _np_selection()['profile_id'] == MECHANICAL_PROFILE:
        return _mechanical_bind_sources_v1(obs, request, code_pins)
    import contextlib
    import json
    require(isinstance(request, dict) and set(request) == {'open', 'spawn_call', 'spawn_output', 'child_activation', 'parent_turn_start'}, 'NONPROTECTED_PUBLIC_LOCATOR_REQUEST_SHAPE')
    runtime = _np_runtime(obs, code_pins)
    selected, custody, _, _, _ = runtime
    with _np_provider_guard(runtime):
        subject = _np_subject(runtime)
        require(subject['episode']['selected_child_role'] == 'audit-state', 'NONPROTECTED_RECONCILIATION_ROLE_REQUIRED')
        context = {'profile_id': selected['profile_id'], 'parent_identity': subject['parent_identity'], 'actual_child_identity': subject['actual_child_identity'], 'logical_child_id': subject['actual_child_identity']['agent_path'], 'canonical_episode_binding': subject['episode'], '_source_profile_code_pins': code_pins, 'source_association': 'PUBLIC_BOUNDARY_CHILD_STRUCTURAL_UNQUALIFIED', 'host_producer_authenticated': False}
        if 'child_initial_settings_sha256' in selected:
            context['_current_child_settings_sha256'] = selected['child_initial_settings_sha256']
        for role in ('parent', 'child'):
            source = subject['sources'][role]
            prefix = source['header_prefix']
            path = source['physical']['path']
            with custody.held_file(path) as stream:
                raw = stream.read(prefix['bytes'])
            require(hashlib.sha256(raw).hexdigest() == prefix['sha256'], 'NONPROTECTED_HEADER_CHANGED')
            header = json.loads(raw, object_pairs_hook=obs.unique)
            require(header['type'] == 'session_meta' and header['ordinal'] == 0, 'NONPROTECTED_HEADER_ORDINAL')
            metadata = {'offset': 0, 'bytes': prefix['bytes'], 'sha256': prefix['sha256'], 'embedded_ordinal': 0, 'physical_line': 1}
            context[role] = {'path': path, 'physical': {key: source['physical'][key] for key in ('device', 'inode')}, 'metadata': metadata, 'metadata_payload_digest': obs.digest(obs.canonical(header['payload'])), 'history_start_ordinal': 1 if role == 'child' else 0, 'allowed_ranges': [{'offset': index * obs.MAX_TOTAL, 'bytes': obs.MAX_TOTAL} for index in range(obs.MAX_RECORDS)], 'canonical_open_binding_digest': subject['episode']['opening_digest']}
        with contextlib.ExitStack() as held:
            for role in ('parent', 'child'):
                held.enter_context(custody.held_file(context[role]['path']))
            opened, open_pin = obs.resolve_record(context, 'parent', request['open'])
            spawn, spawn_pin = obs.resolve_record(context, 'parent', request['spawn_call'])
            output, output_pin = obs.resolve_record(context, 'parent', request['spawn_output'])
            activation, activation_pin = obs.resolve_record(context, 'child', request['child_activation'])
            turn, turn_pin = obs.resolve_record(context, 'parent', request['parent_turn_start'])
            call = spawn['payload']
            reply = output['payload']
            require(spawn['type'] == output['type'] == 'response_item' and call.get('type') == 'function_call' and (call.get('namespace') == 'collaboration') and (call.get('name') == 'spawn_agent') and (reply.get('type') == 'function_call_output') and (reply.get('call_id') == call.get('call_id')) and isinstance(call.get('call_id'), str), 'ACTUAL_SPAWN_CALL_OUTPUT_ASSOCIATION')
            args = json.loads(call['arguments'], object_pairs_hook=obs.unique)
            require(args.get('task_name') == subject['episode']['logical_task'] and args.get('fork_turns') == 'none' and (json.loads(reply['output'], object_pairs_hook=obs.unique) == {'task_name': context['actual_child_identity']['agent_path']}), 'NONPROTECTED_CANONICAL_FRESH_SPAWN_DIFFERS')
            obs.visible(opened, {'CHILD_TASK': args['task_name'], 'CHILD_SKILL_SELECTED': 'audit-state', 'STATUS': 'OPEN', 'LOAD': 'UNVERIFIED'}, context=context)
            require(activation['type'] == 'event_msg' and activation['payload'].get('type') == 'task_started' and (activation['ordinal'] == 1) and (request['child_activation']['offset'] == context['child']['metadata']['bytes']) and (turn['type'] == 'event_msg') and (turn['payload'].get('type') == 'task_started'), 'NONPROTECTED_ACTIVATION_BOUNDARY')
            obs.before(turn_pin, open_pin)
            obs.before(open_pin, spawn_pin)
            obs.spawn_event_order(context, spawn_pin, output_pin, activation_pin)
        context.update(open=open_pin, spawn_call=spawn_pin, spawn_output=output_pin, child_activation=activation_pin, parent_turn_start=turn_pin)
        with contextlib.ExitStack() as held:
            for role in ('parent', 'child'):
                held.enter_context(custody.held_file(context[role]['path']))
            context['fresh_child_boundary'] = obs.fresh_child_boundary(context)
        require(_np_episode(runtime) == subject['episode'], 'NONPROTECTED_OPEN_CHANGED_DURING_BIND')
        return context

def nonprotected_fixed_policy(obs, code_pins):
    selected, _, _, helpers, _ = _np_runtime(obs, code_pins)
    if selected['profile_id'] == MECHANICAL_PROFILE:
        return _mechanical_fixed_policy_v1(obs, code_pins, selected)
    if selected['profile_id'] in OWNED_PROFILES:
        return _as_fixed_policy_v1(obs, code_pins, selected)
    require(isinstance(selected['episode_owner'], dict) and selected['episode_owner'].get('module_pin') is not None, 'NONPROTECTED_CANONICAL_EPISODE_OWNER_UNBOUND')

    def code_pin(filename):
        key = str(Path('implementaudit/scripts') / filename)
        require(key in code_pins, 'NONPROTECTED_OWNER_CODE_PIN_ABSENT')
        pin = {'path': str(HERE / filename), 'bytes': (HERE / filename).stat().st_size, 'sha256': code_pins[key]}
        _np_read_pin(pin, 512 * 1024)
        return pin
    provider = {'profile_id': NONPROTECTED_PROFILE, 'selection_pin': dict(NONPROTECTED_SELECTION_PIN), 'native_version': selected['native_version'], 'native_executable': selected['native_executable'], 'desktop_version': selected['desktop_version'], 'desktop': selected['desktop_executable'], 'desktop_asar': selected['desktop_asar'], 'config_identity_only': selected['config_file']}
    descriptor = {'schema': 'implementaudit.compaction-fixed-acquisition-policy.v1', 'profile_id': NONPROTECTED_PROFILE, 'custody_namespace': 'result-observations-v1', 'qualification_key': 'qualification/Q.json', 'provider_selection': provider, 'authenticating_source_owner': {'issuer_id': 'codex-app-canonical-episode-public-source-v1', 'module_pin': code_pin('compaction-source-owner-codex-app.py'), 'native_reader_pin': code_pin('codex-recovery-native-reader.py'), 'native_binary': selected['native_executable'], 'desktop_executable': selected['desktop_executable'], 'desktop_asar': selected['desktop_asar'], 'config_file': selected['config_file']}, 'exact_host_tuple': {'source_header_cli_version': selected['cli_version'], 'child_source_header_cli_version': helpers.child_cli_version(selected), 'provider_selection_sha256': NONPROTECTED_SELECTION_PIN['sha256'], 'native_version': selected['native_version'], 'native_executable_sha256': selected['native_executable']['sha256'], 'desktop_package_version': selected['desktop_version'], 'desktop_executable_sha256': selected['desktop_executable']['sha256'], 'desktop_asar_sha256': selected['desktop_asar']['sha256'], 'config_sha256': selected['config_file']['sha256']}}
    if 'child_initial_settings_sha256' in selected:
        descriptor['exact_host_tuple']['child_initial_settings_sha256'] = selected['child_initial_settings_sha256']
    value = {'descriptor': descriptor, 'code_and_skill_pins': code_pins}
    return {**value, 'policy_digest': obs.digest(obs.canonical(value))}

def _np_provider_guard(runtime):
    import contextlib
    selected, custody, protocol, helpers, _ = runtime
    if selected['profile_id'] == MECHANICAL_PROFILE:
        return _fresh_canary_provider_guard_v1(runtime)
    if selected['profile_id'] in OWNED_PROFILES:
        return _as_provider_guard_v1(runtime)

    @contextlib.contextmanager
    def guard():
        with contextlib.ExitStack() as stack:
            pins = {}
            for key, maximum in (('native_executable', 512 * 1024 * 1024), ('desktop_executable', 512 * 1024 * 1024), ('desktop_asar', 1024 * 1024 * 1024), ('config_file', 65536)):
                pin = selected[key]
                require(type(pin.get('bytes')) is int and 0 < pin['bytes'] <= maximum, 'NONPROTECTED_PROVIDER_BOUND')
                stream = stack.enter_context(custody.held_file(pin['path'], allow_append=False))
                before = os.fstat(stream.fileno())
                require(before.st_size == pin['bytes'] and before.st_nlink == 1, 'NONPROTECTED_PROVIDER_IDENTITY')
                remaining = before.st_size
                digestor = hashlib.sha256()
                while remaining:
                    require(os.fstat(stream.fileno()).st_size == before.st_size, 'NONPROTECTED_PROVIDER_CHANGED')
                    block = stream.read(min(1024 * 1024, remaining))
                    require(block, 'NONPROTECTED_PROVIDER_TRUNCATED')
                    digestor.update(block)
                    remaining -= len(block)
                require(digestor.hexdigest() == pin['sha256'], 'NONPROTECTED_PROVIDER_DIGEST_CHANGED')
                pins[key] = (stream, before)
            host = helpers.owning_host(selected, protocol)
            yield host
            require(helpers.owning_host(selected, protocol) == host, 'NONPROTECTED_OWNING_HOST_CHANGED')
            for stream, before in pins.values():
                after = os.fstat(stream.fileno())
                require((after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_nlink) == (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, 1), 'NONPROTECTED_PROVIDER_CHANGED')
    return guard()

def nonprotected_host_binding(obs, context, policy):
    runtime = _np_runtime(obs, policy['code_and_skill_pins'])
    selected = runtime[0]
    if selected['profile_id'] in OWNED_PROFILES:
        return _as_host_binding_v1(obs, context, policy, runtime)
    require(nonprotected_fixed_policy(obs, policy['code_and_skill_pins']) == policy, 'NONPROTECTED_FIXED_P_CHANGED')
    with _np_provider_guard(runtime):
        subject = _np_subject(runtime)
        require(subject['parent_identity'] == context['parent_identity'] and subject['actual_child_identity'] == context['actual_child_identity'] and (subject['episode']['opening_digest'] == context['canonical_episode_binding']['opening_digest']), 'NONPROTECTED_CANONICAL_CONTEXT_CHANGED')
        for role in ('parent', 'child'):
            require(subject['sources'][role]['physical']['path'] == context[role]['path'] and {key: subject['sources'][role]['physical'][key] for key in ('device', 'inode')} == context[role]['physical'], 'NONPROTECTED_CONTEXT_PHYSICAL_CHANGED')
        responses = subject['metadata']['responses']
    owner = policy['descriptor']['authenticating_source_owner']
    return {'schema': 'implementaudit.codex-app-exact-source-binding.v1', 'native_reader_sha256': owner['native_reader_pin']['sha256'], 'provider_selection_sha256': NONPROTECTED_SELECTION_PIN['sha256'], 'native_version': selected['native_version'], 'native_executable_sha256': selected['native_executable']['sha256'], 'desktop_executable_sha256': selected['desktop_executable']['sha256'], 'desktop_asar_sha256': selected['desktop_asar']['sha256'], 'config_sha256': selected['config_file']['sha256'], 'parent_thread_read_response_sha256': responses[0]['response_sha256'], 'child_thread_read_response_sha256': responses[1]['response_sha256'], 'parent_source_physical': context['parent']['physical'], 'child_source_physical': context['child']['physical'], 'authority_ceiling': 'NONE'}

def nonprotected_public_binding(obs, context, policy, pins):
    runtime = _np_runtime(obs, policy['code_and_skill_pins'])
    selected, custody, _, _, _ = runtime
    if selected['profile_id'] in OWNED_PROFILES:
        return _as_public_binding_v1(obs, context, policy, pins, runtime)
    require(context['profile_id'] in SOURCE_PROFILES and 0 < len(pins) <= 16, 'NONPROTECTED_PUBLIC_SCOPE')
    with _np_provider_guard(runtime):
        episode = _np_episode(runtime)
        require(episode['opening_digest'] == context['canonical_episode_binding']['opening_digest'], 'NONPROTECTED_OPEN_BINDING_CHANGED')
        requests = []
        selected_records = []
        ends = {}
        for pin in pins:
            role = pin['role']
            source = context[role]
            with custody.held_file(source['path']):
                row, checked = obs.resolve_record(context, role, pin['locator'])
                require(checked == pin, 'NONPROTECTED_PUBLIC_PIN_CHANGED')
                retained = obs.current_retained_locator(row, context)
                body = obs.public_message(row, row['payload']['phase'], context=context)
                active_public_turn(obs, context, role, pin, retained)
            ident = retained['id']
            selected_records.append((pin, retained, body, row['payload']['phase']))
            requests.append(('thread/items/read', {'threadId': context['parent_identity']['thread_id'] if role == 'parent' else context['actual_child_identity']['thread_id'], 'turnId': ident['turn_id'], 'itemIds': [ident['message_id']]}))
            ends[role] = max(ends.get(role, 0), pin['locator']['offset'] + pin['locator']['bytes'])
        prefixes = []
        for role, end in sorted(ends.items()):
            with custody.held_file(context[role]['path']):
                prefixes.append(sealed_prefix(obs, context, role, end))
        require(len(requests) <= 8, 'NONPROTECTED_PUBLIC_REQUEST_BOUND')
        report = _np_call(runtime, requests, context['actual_child_identity']['thread_id'])
        records = []
        for (pin, retained, body, phase), response in zip(selected_records, report['responses']):
            ident = retained['id']
            native = response['items'][0]
            require(native == {'id': ident['message_id'], 'turn_id': ident['turn_id'], 'phase': phase, 'body_bytes': len(body.encode('utf-8')), 'body_sha256': obs.digest(body.encode('utf-8'))}, 'NONPROTECTED_PUBLIC_NATIVE_DIFFERS')
            records.append({'role': pin['role'], 'pin': pin, 'id': ident['message_id'], 'turn_id': ident['turn_id'], 'revision': retained['revision'], 'phase': phase, 'full_body_sha256': native['body_sha256'], 'native_response_sha256': response['response_sha256']})
        after = []
        for role, end in sorted(ends.items()):
            with custody.held_file(context[role]['path']):
                after.append(sealed_prefix(obs, context, role, end))
        require(after == prefixes and _np_episode(runtime) == episode, 'NONPROTECTED_PUBLIC_CUTOFF_OR_EPISODE_CHANGED')
    return {'schema': 'implementaudit.nonprotected-native-public-record-binding.v1', 'records': records, 'source_prefixes': prefixes, 'anchor_response_sha256s': [], 'canonical_episode_binding': episode, 'authority_ceiling': 'NONE'}

def nonprotected_sources_guard(obs, context, code_pins):
    if context.get('profile_id') == MECHANICAL_PROFILE:
        return _mechanical_sources_guard_v1(obs, context, code_pins)
    import contextlib
    runtime = _np_runtime(obs, code_pins)
    selected, custody, _, helpers, _ = runtime

    @contextlib.contextmanager
    def guard():
        require(context['profile_id'] in SOURCE_PROFILES and context['profile_id'] == selected['profile_id'] and context['parent_identity']['thread_id'] == selected['root_thread_id'], 'NONPROTECTED_SOURCE_GUARD_SCOPE')
        expected = selected['root_agent_path'] + '/' + context['canonical_episode_binding']['logical_task']
        with contextlib.ExitStack() as stack:
            for role in ('parent', 'child'):
                source = context[role]
                path = custody.lexical_path(source['path'])
                if role == 'parent':
                    require(path == custody.lexical_path(selected['root_source']), 'NONPROTECTED_ROOT_SOURCE_CHANGED')
                else:
                    require(path.is_relative_to(custody.lexical_path(selected['session_root'])) and path.name.endswith('-' + context['actual_child_identity']['thread_id'] + '.jsonl'), 'NONPROTECTED_CHILD_SOURCE_NAMESPACE')
                stack.enter_context(custody.held_file(path))
                observed = helpers.header({'path': str(path)})
                require({key: observed['physical'][key] for key in ('device', 'inode')} == source['physical'] and observed['header_prefix']['sha256'] == source['metadata']['sha256'] and (observed['metadata']['cli_version'] == (selected['cli_version'] if role == 'parent' else helpers.child_cli_version(selected))), 'NONPROTECTED_SOURCE_GUARD_CHANGED')
                if role == 'child':
                    require(observed['metadata'].get('id') == context['actual_child_identity']['thread_id'] and observed['metadata'].get('parent_thread_id') == selected['root_thread_id'] and (observed['metadata'].get('agent_path') == expected), 'NONPROTECTED_CHILD_HEADER_BINDING')
            yield
    return guard()

def validate(candidate, candidate_pin, context, prepared, result, accepted, policy, q_pin, custody_root, release_evidence):
    """The original final validator runs under the new source custody guard."""
    if context['profile_id'] not in SOURCE_PROFILES:
        return _validate_source_episode(candidate, candidate_pin, context, prepared, result, accepted, policy, q_pin, custody_root, release_evidence)
    obs = observation(policy)
    with nonprotected_sources_guard(obs, context, policy['code_and_skill_pins']):
        return _validate_source_episode(candidate, candidate_pin, context, prepared, result, accepted, policy, q_pin, custody_root, release_evidence)


def _ordinary_selection_v1():
    import json
    require(ORDINARY_SELECTION_PIN is not None, 'ORDINARY_SELECTION_UNBOUND')
    selected = json.loads(_np_read_pin(ORDINARY_SELECTION_PIN, 256 * 1024), object_pairs_hook=_ordinary_unique_v1)
    fields = {'schema', 'profile_id', 'instance_selection', 'root_thread_id', 'root_agent_path',
        'root_source', 'session_root', 'cwd', 'cli_version', 'native_version', 'desktop_version',
        'native_executable', 'desktop_executable', 'desktop_asar', 'config_file', 'python_executable',
        'runtime_helpers', 'episode_owner', 'receiving', 'code_pins'}
    require(type(selected) is dict and set(selected) == fields and
            selected['schema'] == 'implementaudit.codex-ordinary-selection.v1' and
            selected['profile_id'] == 'codex-app-ordinary-review-v1' and
            selected['instance_selection'] == 'EXACT_ROOT_EXECUTION_ANCESTRY' and selected['root_agent_path'] == '/root',
            'ORDINARY_SELECTION_SHAPE')
    require(set(selected['runtime_helpers']) == {'bounded_native_reader.py', 'bounded_source_owner.py', 'bounded_file_custody.py'},
            'ORDINARY_HELPER_POPULATION')
    receiving = selected['receiving']
    require(type(receiving) is dict and set(receiving) == {'artifact_root', 'review_evidence_path', 'receiving_evidence_path',
        'graph_owner', 'receiver_node', 'consumer', 'h0_store', 'h0_owner_id'}, 'ORDINARY_RECEIVING_SELECTION')
    for key in ('artifact_root', 'review_evidence_path', 'receiving_evidence_path', 'h0_store'):
        require(type(receiving[key]) is str and Path(receiving[key]).is_absolute(), 'ORDINARY_SELECTED_PATH')
    require(receiving['review_evidence_path'] != receiving['receiving_evidence_path'], 'ORDINARY_EVIDENCE_SLOT_ALIAS')
    return selected


def _ordinary_unique_v1(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, 'ORDINARY_DUPLICATE_KEY')
        value[key] = item
    return value


def _ordinary_check_code_pins_v1(selected, observed):
    expected = {k: v for k, v in observed.items() if k != 'implementaudit/scripts/compaction-source-owner-codex-app.py'}
    require(selected['code_pins'] == expected, 'ORDINARY_FIXED_CODE_CHANGED')


def _ordinary_modules_v1(selected):
    custody = _np_module(selected['runtime_helpers']['bounded_file_custody.py'], 'bounded_file_custody.py')
    protocol = _np_module(selected['runtime_helpers']['bounded_native_reader.py'], 'bounded_native_reader.py', custody)
    helpers = _np_module(selected['runtime_helpers']['bounded_source_owner.py'], 'bounded_source_owner.py', custody)
    protocol.custody = helpers.custody = custody
    pins = {}
    names = ('route-transaction.py', 'compaction-audit-pending.py', 'compaction-result-observation.py',
        'compaction-source-owner-codex-app.py', 'bounded_source_owner.py', 'bounded_native_reader.py',
        'bounded_file_custody.py', 'codex-recovery-native-reader.py', 'host-session-binding.py',
        'compile-work-graph.py', 'claim-run.sh', 'validate-run-root.sh', 'route_request_policy.py')
    paths = [HERE / name for name in names] + [HERE.parent / 'SKILL.md', HERE.parent.parent / 'audit-assess/SKILL.md',
        HERE.parent / 'references/child-agents.md', HERE.parent / 'references/continuity.md']
    for path in paths:
        with custody.held_file(path, allow_append=False) as stream:
            info = os.fstat(stream.fileno())
            require(0 < info.st_size <= 512 * 1024 and info.st_nlink == 1, 'ORDINARY_CODE_BOUND')
            raw = stream.read(info.st_size)
            require(len(raw) == info.st_size, 'ORDINARY_CODE_TRUNCATED')
        pins[path.relative_to(HERE.parent.parent).as_posix()] = hashlib.sha256(raw).hexdigest()
    _ordinary_check_code_pins_v1(selected, pins)
    def module(name):
        path = HERE / name
        return _np_module({'path': str(path), 'bytes': path.stat().st_size,
                          'sha256': pins['implementaudit/scripts/' + name]}, name, custody)
    return (selected, custody, protocol, helpers, module('codex-recovery-native-reader.py')), module('compaction-result-observation.py'), pins


def _ordinary_receiver_input_v1(selected, obs):
    command = '& ' + obs.shell_literal(selected['python_executable']['path'])
    command += ' -I -S -B ' + obs.shell_literal(str(Path(__file__).resolve())) + ' --ordinary-execute'
    return obs.tool_input(command) + '\n'


def ordinary_policy_v1():
    """Prospective P. Put its digest in the immutable R0033 mission before OPEN."""
    selected = _ordinary_selection_v1()
    _, obs, pins = _ordinary_modules_v1(selected)
    receiving = selected['receiving']
    return {'schema': 'implementaudit.ordinary-native-policy.v1', 'profile_id': obs.ORDINARY_PROFILE,
        'selection_pin': dict(ORDINARY_SELECTION_PIN), 'instance_selection': selected['instance_selection'],
        'provider': {k: selected[k] for k in ('native_executable', 'desktop_executable', 'desktop_asar', 'config_file', 'python_executable')},
        'code_pins': pins, 'receiver_argv': [selected['python_executable']['path'], '-I', '-S', '-B', str(Path(__file__).resolve()), '--ordinary-receiver'],
        'receiver_node': receiving['receiver_node'], 'consumer': receiving['consumer'],
        'artifact_root': receiving['artifact_root'], 'root_thread_id': selected['root_thread_id'], 'root_agent_path': selected['root_agent_path']}


def ordinary_receiver_tool_input_v1():
    selected = _ordinary_selection_v1()
    _, obs, _ = _ordinary_modules_v1(selected)
    return _ordinary_receiver_input_v1(selected, obs)


def _ordinary_provider_guard_v1(runtime):
    import contextlib
    selected, custody, protocol, helpers, _ = runtime
    if selected['profile_id'] == FRESH_CANARY_PROFILE:
        return _fresh_canary_provider_guard_v1(runtime)
    @contextlib.contextmanager
    def guard():
        with contextlib.ExitStack() as stack:
            held = []
            # All immutable pins are checked BEFORE any native app-server read.
            for key, maximum in (('native_executable', 512 * 1024 * 1024), ('desktop_executable', 512 * 1024 * 1024),
                ('desktop_asar', 1024 * 1024 * 1024), ('config_file', 65536), ('python_executable', 128 * 1024 * 1024)):
                pin = selected[key]
                require(set(pin) == {'path', 'bytes', 'sha256'} and type(pin['bytes']) is int and 0 < pin['bytes'] <= maximum,
                        'ORDINARY_PROVIDER_PIN')
                stream = stack.enter_context(custody.held_file(pin['path'], allow_append=False))
                info = os.fstat(stream.fileno())
                require(info.st_size == pin['bytes'] and info.st_nlink == 1, 'ORDINARY_PROVIDER_IDENTITY')
                checksum = hashlib.sha256(); remaining = pin['bytes']
                while remaining:
                    raw = stream.read(min(65536, remaining))
                    require(raw, 'ORDINARY_PROVIDER_TRUNCATED'); checksum.update(raw); remaining -= len(raw)
                require(checksum.hexdigest() == pin['sha256'], 'ORDINARY_PROVIDER_DIGEST_CHANGED')
                held.append((stream, info))
            host = helpers.owning_ordinary_host(selected, protocol)
            yield
            require(helpers.owning_ordinary_host(selected, protocol) == host, 'ORDINARY_PROCESS_INSTANCE_CHANGED')
            for stream, before in held:
                after = os.fstat(stream.fileno())
                require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_nlink) ==
                        (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_nlink), 'ORDINARY_PROVIDER_CHANGED')
    return guard()


def _ordinary_artifact_v1(obs, selected, pin):
    root, before = obs.artifact_preflight(pin, obs.MAX_TOTAL)
    allowed = Path(selected['receiving']['artifact_root']).resolve(strict=True)
    require(root.is_relative_to(allowed), 'ORDINARY_ARTIFACT_OUTSIDE_CUSTODY')
    custody = _np_module(selected['runtime_helpers']['bounded_file_custody.py'], 'bounded_file_custody.py')
    raw = _np_read_pin(pin, obs.MAX_TOTAL, custody)
    _, after = obs.physical(root)
    require(obs.identity(before) == obs.identity(after) and before.st_mtime_ns == after.st_mtime_ns,
            'ORDINARY_ARTIFACT_CHANGED')
    return raw, obs.identity(before)


def _ordinary_document_v1(obs, selected, path):
    import json
    file, info = obs.physical(path)
    require(0 < info.st_size <= 8 * 1024 * 1024 and file.is_relative_to(
        Path(selected['receiving']['artifact_root']).resolve(strict=True)), 'ORDINARY_DOCUMENT_BOUND')
    custody = _np_module(selected['runtime_helpers']['bounded_file_custody.py'], 'bounded_file_custody.py')
    with custody.held_file(file, allow_append=False) as stream:
        opened = os.fstat(stream.fileno())
        require(obs.identity(opened) == obs.identity(info) and opened.st_size == info.st_size and
                opened.st_mtime_ns == info.st_mtime_ns, 'ORDINARY_DOCUMENT_CHANGED')
        raw = stream.read(info.st_size + 1)
        after = os.fstat(stream.fileno())
        require(len(raw) == info.st_size and after.st_size == info.st_size and after.st_mtime_ns == info.st_mtime_ns,
                'ORDINARY_DOCUMENT_CHANGED')
    _, final = obs.physical(file)
    require(obs.identity(final) == obs.identity(info) and final.st_mtime_ns == info.st_mtime_ns, 'ORDINARY_DOCUMENT_CHANGED')
    pin = {'path': str(file), 'bytes': len(raw), 'sha256': obs.digest(raw)}
    return json.loads(raw, object_pairs_hook=obs.unique), pin


def _ordinary_resolve_v1(obs, context, role, locator):
    source = context[role]
    selected = obs.read_records(source['path'], [source['metadata'], locator],
        [{'offset': source['metadata']['offset'], 'bytes': source['metadata']['bytes']},
         {'offset': locator['offset'], 'bytes': locator['bytes']}], source['physical'])['records']
    meta, row = selected[0]['row'], selected[1]['row']
    require(meta['type'] == 'session_meta' and obs.digest(obs.canonical(meta['payload'])) == source['metadata_payload_digest'],
            'ORDINARY_SOURCE_HEADER_CHANGED')
    p = row['payload']
    pin = {'path': source['path'], 'physical': source['physical'], 'role': role, 'locator': dict(locator),
           'timestamp': row['timestamp'], 'message_or_call_id': p.get('id', p.get('call_id', p.get('turn_id')))}
    return row, pin


def _ordinary_public_v1(runtime, obs, context, role, locator, phase):
    return _ordinary_publics_v1(runtime, obs, context, [(role, locator, phase)])[0]


def _ordinary_publics_v1(runtime, obs, context, specs):
    return runtime[3]._ordinary_public_batch_v1(runtime, obs, context, specs, _np_call, _ordinary_resolve_v1)


def _ordinary_review_v1(selected, runtime, obs, pins, policy, canonical, *, _opening=None,
                        _receiving_join_locator=None):
    import contextlib
    import json
    document, document_pin = _ordinary_document_v1(obs, selected, selected['receiving']['review_evidence_path'])
    obs.closed(document, ('schema', 'records'), 'ORDINARY_REVIEW_EVIDENCE')
    require(document['schema'] == 'implementaudit.ordinary-review-evidence.v1', 'ORDINARY_REVIEW_SCHEMA')
    locators = obs.closed(document['records'], ('open', 'spawn_call', 'spawn_output', 'child_activation', 'child_final', 'acceptance'), 'ORDINARY_REVIEW_LOCATORS')
    subject = (_np_subject(runtime) if _opening is None else
               runtime[3]._subject_from_episode_v1(runtime, _opening, _np_call))
    require(subject['episode'] == canonical['opening'] and subject['episode']['selected_child_role'] == 'audit-assess', 'ORDINARY_CANONICAL_CHILD')
    context = {'profile_id': obs.NONPROTECTED_PROFILE, 'parent_identity': subject['parent_identity'],
               'actual_child_identity': subject['actual_child_identity'], '_native_subject': subject}
    for role in ('parent', 'child'):
        source = subject['sources'][role]
        prefix = source['header_prefix']
        path = source['physical']['path']
        with runtime[1].held_file(path) as stream:
            raw = stream.read(prefix['bytes'])
        require(obs.digest(raw) == prefix['sha256'], 'ORDINARY_METADATA_CHANGED')
        header = json.loads(raw, object_pairs_hook=obs.unique)
        require(header['type'] == 'session_meta' and header['ordinal'] == 0, 'ORDINARY_METADATA_ORDINAL')
        context[role] = {'path': path, 'physical': {k: source['physical'][k] for k in ('device', 'inode')},
            'metadata': {'offset': 0, 'bytes': prefix['bytes'], 'sha256': prefix['sha256'], 'embedded_ordinal': 0, 'physical_line': 1},
            'metadata_payload_digest': obs.digest(obs.canonical(header['payload']))}
    call, call_pin = _ordinary_resolve_v1(obs, context, 'parent', locators['spawn_call'])
    output, output_pin = _ordinary_resolve_v1(obs, context, 'parent', locators['spawn_output'])
    activation, activation_pin = _ordinary_resolve_v1(obs, context, 'child', locators['child_activation'])
    args = json.loads(call['payload']['arguments'], object_pairs_hook=obs.unique)
    require(call['type'] == output['type'] == 'response_item' and call['payload'].get('type') == 'function_call' and
        call['payload'].get('namespace') == 'collaboration' and call['payload'].get('name') == 'spawn_agent' and
        output['payload'].get('type') == 'function_call_output' and output['payload'].get('call_id') == call['payload'].get('call_id') and
        args.get('task_name') == canonical['opening']['logical_task'] and args.get('fork_turns') == 'none' and
        json.loads(output['payload']['output'], object_pairs_hook=obs.unique) == {'task_name': subject['actual_child_identity']['agent_path']},
        'ORDINARY_ACTUAL_SPAWN_PAIR')
    require(activation['type'] == 'event_msg' and activation['payload'].get('type') == 'task_started' and
        activation['ordinal'] == 1 and locators['child_activation']['offset'] == context['child']['metadata']['bytes'], 'ORDINARY_ACTUAL_ACTIVATION')
    public_specs = [('parent', locators['open'], 'commentary'),
        ('child', locators['child_final'], 'final_answer'), ('parent', locators['acceptance'], 'commentary')]
    if _receiving_join_locator is not None:
        public_specs.append(('parent', _receiving_join_locator, 'commentary'))
    public = _ordinary_publics_v1(runtime, obs, context, public_specs)
    require(public[1]['turn_id'] == activation['payload'].get('turn_id'), 'ORDINARY_FRESH_TURN')
    owner = {'profile_id': obs.ORDINARY_PROFILE, 'issuer_id': 'codex-app-canonical-ordinary-public-v1',
        'policy_digest': obs._ordinary_hash(policy), 'code_pins': pins, 'canonical_route': canonical['canonical_route'],
        'host_and_scope': canonical['opening']['host_and_scope'], 'opening': canonical['opening'], 'scope': canonical['scope']}
    returned = obs._ordinary_wire(canonical['child_return'])
    payload = obs.closed(returned['payload'], ('schema', 'verdict', 'scope', 'summary', 'members', 'authority_ceiling'), 'ORDINARY_PAYLOAD')
    require(type(payload['members']) is list and 1 <= len(payload['members']) <= 32, 'ORDINARY_MEMBER_POPULATION')
    members = [{'pin': pin, 'physical': _ordinary_artifact_v1(obs, selected, pin)[1]} for pin in payload['members']]
    result = {'packet': canonical['packet'], 'return': canonical['child_return'], 'actual_child_identity': subject['actual_child_identity'],
              'members': members, 'final': public[1]['pin']}
    acceptance = {'decision': canonical['governor_decision'], 'record': public[2]['pin']}
    occurrences = {'scope': 'SELECTED_FRESH_CHILD_ONLY', 'history': 'UNEXAMINED_OUTSIDE_SELECTED_RECORDS', 'open': public[0]['pin'],
        'spawn': {'call': call_pin, 'output': output_pin, 'task_name': args['task_name'], 'fork_turns': args['fork_turns']}, 'activation': activation_pin}
    return owner, result, acceptance, occurrences, context, public, document_pin


def _ordinary_canonical_v1(selected, runtime):
    owner = selected['episode_owner']
    route = _np_module(owner['module_pin'], 'route-transaction.py', runtime[1])
    canonical = route.read_applicable_ordinary_result_v1(Path(owner['repository']), owner['controller'])
    _ordinary_h0_current_v1(selected, runtime, canonical)
    return route, canonical


def _ordinary_h0_current_v1(selected, runtime, canonical):
    if canonical['status'] != 'CANONICAL_REVIEW_ABSENT':
        h0_path = HERE / 'host-session-binding.py'
        h0 = _np_module({'path': str(h0_path), 'bytes': h0_path.stat().st_size,
                         'sha256': selected['code_pins']['implementaudit/scripts/host-session-binding.py']}, 'host-session-binding.py', runtime[1])
        store = Path(selected['receiving']['h0_store'])
        h0.load_owner(store, selected['receiving']['h0_owner_id'])
        host = canonical['opening']['host_and_scope']
        _, state = h0.load_state(store, host['host_id'], host['host_session_id'])
        binding = h0.current_record(state, require_active=True)
        expected = {'controller_id': host['controller_id'], 'claim_id': host['claim_id'], 'explicit_run_root': host['explicit_run_root'],
            'binding_generation': host['host_binding_generation'], 'applicable_continuity_generation': host['continuity_generation'],
            'applicable_continuity_receipt': host['continuity_receipt']}
        require(all(binding[k] == v for k, v in expected.items()), 'ORDINARY_H0_CURRENTNESS')


def _ordinary_sources_v1(context, all_pins):
    return {role: {'path': context[role]['path'], 'physical': context[role]['physical'], 'metadata': context[role]['metadata'],
        'thread_id': context['parent_identity']['thread_id'] if role == 'parent' else context['actual_child_identity']['thread_id'],
        'cutoff': max(pin['locator']['offset'] + pin['locator']['bytes'] for pin in all_pins if pin['role'] == role)}
        for role in ('parent', 'child')}


def _ordinary_mission_policy_v1(obs, policy, canonical):
    import json
    mission = json.loads(obs._ordinary_wire(canonical['packet'])['source_event']['body'], object_pairs_hook=obs.unique)
    obs.closed(mission, ('schema', 'policy_digest', 'scope', 'mission', 'authority_ceiling'), 'ORDINARY_MISSION')
    require(mission['schema'] == 'implementaudit.ordinary-review-mission.v1' and
            mission['policy_digest'] == obs._ordinary_hash(policy) and mission['scope'] == canonical['scope'] and
            mission['authority_ceiling'] == 'NONE', 'ORDINARY_MISSION_POLICY_CHANGED')
    obs._ordinary_text(mission['mission'])


def ordinary_receiver_check_v1():
    """Actual deterministic receiver command. It grants no JOIN or lifecycle."""
    selected = _ordinary_selection_v1()
    runtime, obs, pins = _ordinary_modules_v1(selected)
    policy = ordinary_policy_v1()
    route, canonical = _ordinary_canonical_v1(selected, runtime)
    require(canonical['status'] == 'SATISFIED', 'ORDINARY_PARENT_ACCEPTANCE_ABSENT')
    _ordinary_mission_policy_v1(obs, policy, canonical)
    with _ordinary_provider_guard_v1(runtime):
        owner, result, acceptance, occurrences, context, public, document_pin = _ordinary_review_v1(selected, runtime, obs, pins, policy, canonical)
        # Reuse the strict review-only semantic validator before any success.
        obs.validate_ordinary_review_v1(owner, result, acceptance, occurrences, context, public, policy)
        require(route.read_current_ordinary_result_v1(Path(selected['episode_owner']['repository']), selected['episode_owner']['controller']) == canonical and
                ordinary_policy_v1() == policy and _ordinary_document_v1(obs, selected, document_pin['path'])[1] == document_pin,
                'ORDINARY_RECEIVER_INPUT_CHANGED')
        return obs.ordinary_receiver_value_v1(owner, result, acceptance)


def acquire_selected_ordinary_episode_v1():
    """Explicit live read-only acquisition; frozen consumers never call this."""
    import json
    with _ordinary_episode_observation_v1() as raw:
        value = json.loads(raw)
    return value


import contextlib as _ordinary_contextlib


@_ordinary_contextlib.contextmanager
def _ordinary_episode_observation_v1(_native=None):
    """Private composition, never a caller-facing evidence credential.

    The fixed graph owner alone supplies its active R0033 view and immutable
    graph bytes; that owner's exit performs their full fresh terminal checks.
    Public acquisition accepts no supplied view, graph, callback or authority.
    """
    import json
    if ORDINARY_SELECTION_PIN is None:
        obs_path = HERE / 'compaction-result-observation.py'
        obs = _np_module({'path': str(obs_path), 'bytes': obs_path.stat().st_size,
                          'sha256': hashlib.sha256(obs_path.read_bytes()).hexdigest()}, obs_path.name)
        yield obs.canonical(obs.ordinary_export_unavailable_v1('ORDINARY_SELECTION_UNBOUND')); return
    selected = _ordinary_selection_v1(); runtime, obs, pins = _ordinary_modules_v1(selected)
    policy = ordinary_policy_v1()
    if _native is None:
        route, canonical = _ordinary_canonical_v1(selected, runtime)
    else:
        view, graph_raw, actual = _native
        runtime[3]._bind_episode_owner_v1(selected['episode_owner'], actual)
        require(type(graph_raw) is bytes, 'ORDINARY_PROVISIONAL_GRAPH_BYTES')
        canonical = json.loads(view.ordinary_result_bytes(), object_pairs_hook=obs.unique)
        _ordinary_h0_current_v1(selected, runtime, canonical)
    def canonical_read():
        return (route.read_current_ordinary_result_v1(Path(selected['episode_owner']['repository']), selected['episode_owner']['controller'])
                if _native is None else json.loads(view.ordinary_result_bytes(), object_pairs_hook=obs.unique))
    def execution_read():
        return (route.read_current_ordinary_execution_v1(Path(selected['episode_owner']['repository']), selected['episode_owner']['controller'])
                if _native is None else json.loads(view.ordinary_execution_bytes(), object_pairs_hook=obs.unique))
    if canonical['status'] != 'CANONICAL_REVIEW_ABSENT': _ordinary_mission_policy_v1(obs, policy, canonical)
    missing = {'CANONICAL_REVIEW_ABSENT': 'CANONICAL_REVIEW_ABSENT', 'OPEN': 'CHILD_RETURN_ABSENT', 'RETURNED': 'PARENT_ACCEPTANCE_ABSENT'}
    if canonical['status'] in missing:
        yield obs.canonical(obs.ordinary_export_unavailable_v1(missing[canonical['status']])); return
    require(canonical['status'] == 'SATISFIED', 'ORDINARY_CANONICAL_STATE')
    execution_receipt = execution_read()
    if execution_receipt is None:
        yield obs.canonical(obs.ordinary_export_unavailable_v1('RECEIVER_EXECUTION_ABSENT')); return
    for key, reason in (('review_evidence_path', 'REVIEW_EVIDENCE_ABSENT'), ('receiving_evidence_path', 'RECEIVING_EVIDENCE_ABSENT')):
        if not os.path.lexists(selected['receiving'][key]):
            yield obs.canonical(obs.ordinary_export_unavailable_v1(reason)); return
    with _ordinary_provider_guard_v1(runtime):
        document, receiving_pin = _ordinary_document_v1(obs, selected, selected['receiving']['receiving_evidence_path'])
        obs.closed(document, ('schema', 'records', 'graph', 'dispatch', 'work_result', 'join'), 'ORDINARY_RECEIVING_EVIDENCE')
        require(document['schema'] == 'implementaudit.ordinary-receiving-evidence.v1', 'ORDINARY_RECEIVING_SCHEMA')
        locators = obs.closed(document['records'], ('join',), 'ORDINARY_RECEIVER_LOCATORS')
        # The fixed owner reads this locator from the exact receiving document.
        # O/R/A/J keep their individual raw/API checks within one bounded call;
        # neither the locator nor the unvalidated body grants receiving credit.
        owner, result, acceptance, occurrences, context, public, review_pin = _ordinary_review_v1(
            selected, runtime, obs, pins, policy, canonical,
            _opening=canonical['opening'] if _native is not None else None,
            _receiving_join_locator=locators['join'] if _native is not None else None)
        obs.validate_ordinary_execution_v1(execution_receipt, owner, result, acceptance, policy)
        values, artifact_custody = {}, {}
        for key in ('graph', 'dispatch', 'work_result', 'join'):
            raw, artifact_custody[key] = _ordinary_artifact_v1(obs, selected, document[key])
            values[key] = json.loads(raw, object_pairs_hook=obs.unique)
        graph_owner = _np_module(selected['receiving']['graph_owner'], 'compile-work-graph.py', runtime[1])
        current_graph = (graph_owner.read_native_run_v1(canonical['opening']['host_and_scope']['explicit_run_root'], selected['episode_owner']['repository'])
                         if _native is None else json.loads(graph_raw, object_pairs_hook=obs.unique))
        joined = graph_owner.reconcile_native_results_v1(values['graph'], current_graph, values['dispatch'], [values['work_result']], policy['consumer'])
        require(joined == values['join'], 'ORDINARY_RECEIVING_JOIN_CHANGED')
        if _native is None:
            # This standalone path has no later combined native API fence;
            # retain its original separate JOIN read after graph validation.
            public.append(_ordinary_public_v1(runtime, obs, context, 'parent', locators['join'], 'commentary'))
        receiving = {'process': execution_receipt, 'dispatch': values['dispatch'], 'result': values['work_result'], 'join': joined, 'record': public[-1]['pin']}
        all_pins = [item['pin'] for item in public] + [occurrences['spawn']['call'], occurrences['spawn']['output'], occurrences['activation']]
        value = {'schema': obs.ORDINARY_EXPORT_SCHEMA, 'status': 'AVAILABLE', 'reason_code': None, 'owner': owner,
            'result': result, 'acceptance': acceptance, 'receiving': receiving, 'lifecycle': dict(obs.ORDINARY_LIFECYCLE),
            'occurrences': occurrences, 'custody': {'policy': policy, 'sources': _ordinary_sources_v1(context, all_pins),
                'review_evidence': review_pin, 'receiving_evidence': receiving_pin, 'public_records': public}, 'authority_ceiling': 'NONE'}
        value['export_digest'] = obs._ordinary_hash(value)
        obs.validate_ordinary_episode_export_v1(value)
        yield obs.canonical(value)
        if _native is not None:
            runtime[3]._recheck_ordinary_native_v1(runtime, obs, context, public, occurrences, _np_call, _ordinary_resolve_v1)
        _ordinary_h0_current_v1(selected, runtime, canonical)
        require(canonical_read() == canonical and
                ordinary_policy_v1() == policy and _ordinary_document_v1(obs, selected, review_pin['path'])[1] == review_pin and
                _ordinary_document_v1(obs, selected, receiving_pin['path'])[1] == receiving_pin, 'ORDINARY_FINAL_INPUT_FENCE')
        require(execution_read() == execution_receipt,
                'ORDINARY_EXECUTION_RECEIPT_CHANGED')
        for key, physical in artifact_custody.items():
            require(_ordinary_artifact_v1(obs, selected, document[key])[1] == physical, 'ORDINARY_FINAL_RECEIVING_ARTIFACT')
        for member in result['members']:
            require(_ordinary_artifact_v1(obs, selected, member['pin'])[1] == member['physical'], 'ORDINARY_FINAL_MEMBER_FENCE')



def _ordinary_receiver_observation_v2():
    """Fixed process observation; only the serialized R0033 producer stores it."""
    selected = _ordinary_selection_v1(); runtime, obs, pins = _ordinary_modules_v1(selected)
    policy = ordinary_policy_v1(); route, canonical = _ordinary_canonical_v1(selected, runtime)
    require(canonical['status'] == 'SATISFIED', 'ORDINARY_PARENT_ACCEPTANCE_ABSENT')
    _ordinary_mission_policy_v1(obs, policy, canonical)
    repo, controller = Path(selected['episode_owner']['repository']), selected['episode_owner']['controller']
    path = Path(__file__).resolve()
    source_pin = {'path': str(path), 'bytes': path.stat().st_size, 'sha256': pins['implementaudit/scripts/compaction-source-owner-codex-app.py']}
    with _ordinary_provider_guard_v1(runtime):
        execution = runtime[3].run_held_ordinary_receiver_v1(selected, source_pin)
        execution.update(schema='implementaudit.ordinary-receiver-execution.v1', policy_digest=obs._ordinary_hash(policy),
            opening_digest=canonical['opening']['opening_digest'], return_digest=canonical['child_return']['digest'],
            acceptance_digest=canonical['governor_decision']['digest'])
        require(execution['argv'] == policy['receiver_argv'] and ordinary_policy_v1() == policy and
                route.read_current_ordinary_result_v1(repo, controller) == canonical, 'ORDINARY_EXECUTION_INPUT_CHANGED')
        return execution


def execute_ordinary_receiver_v1():
    """Delegate the entire check/run/publication transaction to its owner."""
    selected = _ordinary_selection_v1(); runtime, obs, _ = _ordinary_modules_v1(selected)
    route, canonical = _ordinary_canonical_v1(selected, runtime)
    policy = ordinary_policy_v1(); _ordinary_mission_policy_v1(obs, policy, canonical)
    return route.execute_current_ordinary_receiver_v2(Path(selected['episode_owner']['repository']),
        selected['episode_owner']['controller'], policy)


# Distinct owned-stdio source profile. No caller field can select this issuer.
OWNED_STDIO_PROFILE = 'codex-app-server-0.153.4-owned-stdio-candidate-v1'
FRESH_CANARY_PROFILE = 'codex-app-server-0.166.0-linux-fresh-canary-v1'
FRESH_CANARY_BINARY_SHA256 = 'b8a11fedf24b2dfb59a70c9e52b030f9a508dcd49cd2dd0d41956f4c785156b8'
OWNED_STDIO_SELECTION_PIN = None
MECHANICAL_PROFILE = 'codex-app-server-0.166.0-linux-prior-mechanical-v1'
MECHANICAL_SELECTION_PIN = None
WINDOW_PROFILE_V2 = 'codex-app-server-stable-owned-stdio-window-v2'

# Grammar: openai/codex rust-v0.174.0, commit 2d42293d1d32079068f1e4ed8aa70fdbf146ec01.
# This observation dialect is not an admission profile or a governor identity.
OWNED_STDIO_OBSERVATION_0174 = 'codex-app-server-0.174.0-windows-owned-stdio-v1'

def owned_stdio_observation_profile_v1(cli_version, native_executable):
    if cli_version != '0.174.0':
        return None  # Preserve the historical conservative grammar by default.
    require(type(cli_version) is str and type(native_executable) is dict
            and type(native_executable.get('bytes')) is int and native_executable['bytes'] == 377832240
            and native_executable.get('sha256') == '943ad74573ce3d54e8d052600ce1a43e2aeeba8b9622743915ec4505c94409c4',
            'OBSERVATION_0174_RELEASE_IMAGE_REQUIRED')
    return OWNED_STDIO_OBSERVATION_0174

# Exact image selection admits bounded runtime acquisition, never prior support
# or an effect. The existing entitled grant selects received vendor provenance.
_COMPATIBILITY_PURPOSES_V1 = ('startup', 'health', 'maintenance')

def owned_stdio_compatibility_digest_v1(record):
    import json
    try:
        raw = json.dumps(record, sort_keys=True, separators=(',', ':'),
                         ensure_ascii=True, allow_nan=False).encode('ascii')
    except (ValueError, TypeError, RecursionError) as exc:
        raise ValueError('NATIVE_COMPATIBILITY_JSON') from exc
    require(0 < len(raw) <= 32768, 'NATIVE_COMPATIBILITY_BOUND')
    return hashlib.sha256(raw).hexdigest()

def _compatibility_sha_v1(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None

def _runtime_artifact_v2(artifact):
    require(type(artifact) is dict and set(artifact) == {'release', 'platform', 'bytes', 'sha256'}
            and type(artifact['release']) is str and re.fullmatch(r'[0-9]+[.][0-9]+[.][0-9]+', artifact['release'])
            and artifact['platform'] == 'windows-x86_64'
            and type(artifact['bytes']) is int and 0 < artifact['bytes'] <= 512 * 1024 * 1024
            and _compatibility_sha_v1(artifact['sha256']), 'NATIVE_COMPATIBILITY_ARTIFACT')

def _runtime_receipt_pin_v2(pin):
    from pathlib import PureWindowsPath
    require(type(pin) is dict and set(pin) == {'path', 'bytes', 'sha256'}
            and type(pin['path']) is str and 0 < len(pin['path']) <= 4096
            and all(ord(c) >= 32 for c in pin['path'])
            and (Path(pin['path']).is_absolute() or PureWindowsPath(pin['path']).is_absolute())
            and type(pin['bytes']) is int and 0 < pin['bytes'] <= 65536
            and _compatibility_sha_v1(pin['sha256']), 'NATIVE_INSTALLATION_RECEIPT_PIN')

def require_owned_stdio_installation_receipt_v1(artifact, receipt):
    """Check received provenance's binding, not its truth or operator entitlement.

    The caller must hold the exact receipt pin and image. No network, credential
    inspection, installation or behavioral qualification follows from this data.
    """
    _runtime_artifact_v2(artifact)
    require(type(receipt) is dict and set(receipt) == {'schema', 'artifact', 'method', 'evidence', 'authority_ceiling'}
            and receipt['schema'] == 'implementaudit.codex-vendor-installation-receipt.v1'
            and receipt['artifact'] == artifact
            and receipt['method'] == 'OPENAI_VENDOR_MANAGED_INSTALLATION'
            and receipt['authority_ceiling'] == 'NONE', 'NATIVE_INSTALLATION_RECEIPT_BINDING')
    _runtime_artifact_v2(receipt['artifact'])  # Dict equality alone equates int/float/bool values.
    evidence = receipt['evidence']
    require(type(evidence) is list and 0 < len(evidence) <= 8
            and all(type(row) is dict and set(row) == {'locator', 'sha256'}
                    and type(row['locator']) is str and 0 < len(row['locator']) <= 4096
                    and _compatibility_sha_v1(row['sha256']) for row in evidence),
            'NATIVE_INSTALLATION_RECEIPT_EVIDENCE')
    return dict(artifact)

def owned_stdio_runtime_selection_v2(artifact, installation_receipt_pin):
    _runtime_artifact_v2(artifact)
    _runtime_receipt_pin_v2(installation_receipt_pin)
    record = {'schema': 'implementaudit.codex-owned-stdio-compatibility.v2',
        'artifact': dict(artifact),
        'origin': {'kind': 'OPENAI_VENDOR_MANAGED_INSTALLATION', 'receipt': dict(installation_receipt_pin)},
        'observation': {'grammar_id': OWNED_STDIO_OBSERVATION_0174,
            'config_contract': 'DG18-OWNED-STDIO-CONFIG-V2', 'source_contract': 'DG18-OWNED-STDIO-SOURCE-V1'},
        'acquisition': 'DIRECT_OWNED_RUNTIME_CHECKS_V1', 'authority_ceiling': 'NONE'}
    require_owned_stdio_release_v1(artifact, record)
    return record

def require_owned_stdio_release_v1(native_executable, compatibility, *, purpose='startup'):
    """Pure acquisition-selection check. Actual scoped runtime checks remain due.

    Stable labels and receipt pins supply no behavioral PASS or effect authority.
    Startup/health/maintenance use the same implemented grammar with their own
    actual ordering, source, usage, lifetime, lifecycle and entitlement gates.
    """
    record = compatibility
    require(type(purpose) is str and purpose in _COMPATIBILITY_PURPOSES_V1, 'NATIVE_COMPATIBILITY_PURPOSE')
    require(type(record) is dict and set(record) == {'schema', 'artifact', 'origin',
            'observation', 'acquisition', 'authority_ceiling'}
            and record['schema'] == 'implementaudit.codex-owned-stdio-compatibility.v2'
            and record['acquisition'] == 'DIRECT_OWNED_RUNTIME_CHECKS_V1'
            and record['authority_ceiling'] == 'NONE', 'NATIVE_COMPATIBILITY_RECORD')
    digest = owned_stdio_compatibility_digest_v1(record)
    artifact = record['artifact']
    _runtime_artifact_v2(artifact)
    require(type(native_executable) is dict and type(native_executable.get('bytes')) is int
            and all(native_executable.get(k) == artifact[k] for k in ('bytes', 'sha256')),
            'NATIVE_COMPATIBILITY_ARTIFACT')
    origin = record['origin']
    require(type(origin) is dict and set(origin) == {'kind', 'receipt'}
            and origin['kind'] == 'OPENAI_VENDOR_MANAGED_INSTALLATION', 'NATIVE_COMPATIBILITY_ORIGIN')
    _runtime_receipt_pin_v2(origin['receipt'])
    require(record['observation'] == {'grammar_id': OWNED_STDIO_OBSERVATION_0174,
            'config_contract': 'DG18-OWNED-STDIO-CONFIG-V2', 'source_contract': 'DG18-OWNED-STDIO-SOURCE-V1'},
            'NATIVE_COMPATIBILITY_OBSERVATION')
    return {'cli_version': artifact['release'], 'compatibility_sha256': digest,
            'config_contract': record['observation']['config_contract'],
            'observation_profile': {'schema': 'implementaudit.codex-observation-selection.v1',
                'grammar_id': OWNED_STDIO_OBSERVATION_0174, 'compatibility_sha256': digest}}

def owned_stdio_startup_requirements_v2(result, cli_version):
    """Receive the model-free pre-server requirements probe for this image.

    Managed feature pins outrank CLI disables. Observe them before regular
    startup can initialize plugins. This is scoped to unchanged configuration
    through the bounded operation, not an atomic server snapshot token.
    """
    import json
    require(type(result) is dict and set(result) == {'appServerVersion', 'configRequirements'}
            and type(cli_version) is str and result['appServerVersion'] == cli_version,
            'NATIVE_STARTUP_REQUIREMENTS_VERSION')
    wrapper = result['configRequirements']
    require(type(wrapper) is dict and 'requirements' in wrapper
            and set(wrapper) <= {'requirements', 'supportsIndependentSpeedModes'},
            'NATIVE_STARTUP_REQUIREMENTS_SHAPE')
    requirements = wrapper['requirements']
    require(requirements is None or type(requirements) is dict and 'featureRequirements' in requirements,
            'NATIVE_STARTUP_REQUIREMENTS_SHAPE')
    pins = None if requirements is None else requirements.get('featureRequirements')
    require(pins is None or type(pins) is dict and all(type(k) is str and type(v) is bool
                                                     for k, v in pins.items()),
            'NATIVE_STARTUP_FEATURE_REQUIREMENTS_SHAPE')
    blocked = {'hooks', 'codex_hooks', 'plugins', 'apps', 'connectors'}
    require(not any(value and key in blocked for key, value in (pins or {}).items()),
            'NATIVE_STARTUP_INTEGRATION_FORCED_BY_POLICY')
    try:
        raw = json.dumps(result, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                         allow_nan=False).encode('ascii')
    except (ValueError, TypeError, RecursionError) as exc:
        raise ValueError('NATIVE_STARTUP_REQUIREMENTS_JSON') from exc
    require(0 < len(raw) <= 256 * 1024, 'NATIVE_STARTUP_REQUIREMENTS_BOUND')
    return {'schema': 'implementaudit.codex-startup-requirements.v1', 'cli_version': cli_version,
            'canonical_response_sha256': hashlib.sha256(raw).hexdigest(),
            'integration_features_forced_on': False, 'authority_ceiling': 'NONE'}


def owned_stdio_runtime_configuration_v2(result, cwd):
    """Project the actual same-cwd pre-thread config/read without private values.

    This load is not an atomic token for thread/start's later reload. The held
    home config and ordinary controlled-host configuration premise remain.
    """
    import json
    from pathlib import PureWindowsPath
    require(type(cwd) is str and cwd and (Path(cwd).is_absolute() or PureWindowsPath(cwd).is_absolute()),
            'NATIVE_RUNTIME_CONFIG_CWD')
    require(type(result) is dict and set(result) == {'config', 'origins', 'layers'}
            and type(result['config']) is dict and type(result['origins']) is dict
            and type(result['layers']) is list, 'NATIVE_RUNTIME_CONFIG_RESPONSE')
    config = result['config']
    features = config.get('features')
    require(type(features) is dict and all(features.get(key) is False for key in ('hooks', 'plugins', 'apps')),
            'NATIVE_RUNTIME_INTEGRATIONS_ENABLED_OR_UNKNOWN')
    require(type(config.get('notify')) is list and config['notify'] == [],
            'NATIVE_RUNTIME_NOTIFY_ENABLED_OR_UNKNOWN')
    servers = config.get('mcp_servers', {})
    require(type(servers) is dict and all(type(value) is dict and value.get('enabled') is False
                                        for value in servers.values()), 'NATIVE_RUNTIME_MCP_ENABLED_OR_UNKNOWN')
    # Inactive definitions are not effective integrations; do not recursively
    # reject every unused named profile or disabled provider definition.
    try:
        raw = json.dumps(result, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                         allow_nan=False).encode('ascii')
        effective = json.dumps(config, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                               allow_nan=False).encode('ascii')
    except (ValueError, TypeError, RecursionError) as exc:
        raise ValueError('NATIVE_RUNTIME_CONFIG_JSON') from exc
    require(0 < len(raw) <= 256 * 1024, 'NATIVE_RUNTIME_CONFIG_FRAME_BOUND')
    return {'schema': 'implementaudit.codex-runtime-configuration.v1', 'cwd': cwd,
            'canonical_response_sha256': hashlib.sha256(raw).hexdigest(),
            'effective_config_sha256': hashlib.sha256(effective).hexdigest(),
            'disabled_features': ['hooks', 'plugins', 'apps'], 'notify_empty': True,
            'configured_mcp_count': len(servers), 'active_mcp_count': 0,
            'layer_count': len(result['layers']), 'authority_ceiling': 'NONE'}


def owned_stdio_observation_grammar_v1(profile):
    if profile is None or profile == OWNED_STDIO_OBSERVATION_0174:
        return profile
    require(type(profile) is dict and set(profile) == {'schema', 'grammar_id', 'compatibility_sha256'}
            and profile['schema'] == 'implementaudit.codex-observation-selection.v1'
            and profile['grammar_id'] == OWNED_STDIO_OBSERVATION_0174
            and _compatibility_sha_v1(profile['compatibility_sha256']), 'UNKNOWN_OWNED_STDIO_OBSERVATION_PROFILE')
    return profile['grammar_id']

def owned_stdio_selected_profile_v1(selected, *, purpose='maintenance'):
    require(type(selected) is dict, 'NATIVE_COMPATIBILITY_SELECTED_PROVIDER')
    if selected.get('schema') == 'implementaudit.codex-owned-stdio-provider-selection.v3':
        require(selected.get('profile_id') == WINDOW_PROFILE_V2, 'NATIVE_COMPATIBILITY_CURRENT_ROUTE')
        result = require_owned_stdio_release_v1(selected.get('native_executable'),
                                               selected.get('native_compatibility'), purpose=purpose)
        require(selected.get('cli_version') == result['cli_version']
                and selected.get('native_version') == 'codex-cli ' + result['cli_version'],
                'NATIVE_COMPATIBILITY_SELECTED_VERSION')
        return result['observation_profile']
    version = selected.get('cli_version')
    require('native_compatibility' not in selected and type(version) is str
            and selected.get('native_version') == 'codex-cli ' + version, 'NATIVE_COMPATIBILITY_LEGACY_VERSION')
    if selected.get('profile_id') == WINDOW_PROFILE_V2 and version == '0.174.0':
        require(selected.get('schema') == 'implementaudit.codex-owned-stdio-provider-selection.v2',
                'NATIVE_COMPATIBILITY_LEGACY_SCHEMA')
        return owned_stdio_observation_profile_v1(version, selected.get('native_executable'))
    historical = (selected.get('schema'), selected.get('profile_id'), version) in (
        ('implementaudit.codex-owned-stdio-provider-selection.v1', OWNED_STDIO_PROFILE, '0.153.4'),
        ('implementaudit.codex-fresh-canary-provider-selection.v1', FRESH_CANARY_PROFILE, '0.166.0'),
        ('implementaudit.codex0166-mechanical-selection.v1', MECHANICAL_PROFILE, '0.166.0'),
        ('implementaudit.codex-owned-stdio-provider-selection.v2', WINDOW_PROFILE_V2, '0.166.0'))
    require(historical, 'NATIVE_COMPATIBILITY_UNSUPPORTED_CURRENT_ROUTE')
    return None

def owned_stdio_launch_argv_v1(selected):
    """Exact launch vector for the already selected current or historical route.

    This adds no support or effect authority. Current v3 uses the direct-runtime
    restrictions; recognized historical records keep their original transport.
    """
    from pathlib import PureWindowsPath
    owned_stdio_selected_profile_v1(selected, purpose='startup')
    image = selected.get('native_executable')
    path = image.get('path') if type(image) is dict else None
    require(type(path) is str and path and '\x00' not in path
            and (Path(path).is_absolute() or PureWindowsPath(path).is_absolute()),
            'NATIVE_COMPATIBILITY_LAUNCH_IMAGE_PATH')
    if selected['schema'] == 'implementaudit.codex-owned-stdio-provider-selection.v3':
        return [path, '--disable', 'hooks', '--disable', 'plugins', '--disable', 'apps',
                '-c', 'notify=[]', 'app-server', '--strict-config', '--listen', 'stdio://']
    return [path, 'app-server', '--listen', 'stdio://']

def owned_stdio_current_window_v1(selected, captured):
    require(type(captured) is dict, 'NATIVE_COMPATIBILITY_CAPTURE')
    if selected is None:
        require(captured.get('native_version') in ('codex-cli 0.153.4', 'codex-cli 0.166.0'),
                'DG18_SEALED_CURRENT_CAPTURE_REQUIRES_FIXED_SELECTION')
        return False
    profile = owned_stdio_selected_profile_v1(selected, purpose='health')
    image = selected.get('native_executable')
    require(type(image) is dict and _compatibility_sha_v1(image.get('sha256'))
            and captured.get('native_version') == selected.get('native_version')
            and captured.get('native_executable_sha256') == image['sha256'],
            'DG18_CURRENT_WINDOW_PROFILE_OR_IMAGE_CHANGED')
    return profile is not None

OWNED_PROFILES = (OWNED_STDIO_PROFILE, WINDOW_PROFILE_V2)
SOURCE_PROFILES = (NONPROTECTED_PROFILE, *OWNED_PROFILES)

def selected_source_pin_v1():
    selected = [pin for pin in (NONPROTECTED_SELECTION_PIN, OWNED_STDIO_SELECTION_PIN, MECHANICAL_SELECTION_PIN) if pin is not None]
    require(len(selected) <= 1 and not (selected and ORDINARY_SELECTION_PIN is not None), 'FIXED_SOURCE_SELECTION_AMBIGUOUS')
    return selected[0] if selected else None

def selected_source_profile_v1():
    if selected_source_pin_v1() is None:
        return None
    return _np_selection()['profile_id']

def validate_owned_stdio_selection_shape_v1(selected):
    if type(selected) is dict and selected.get('profile_id') == FRESH_CANARY_PROFILE:
        return validate_fresh_canary_selection_v1(selected)
    required = {'schema', 'profile_id', 'root_thread_id', 'root_agent_path', 'root_source',
        'session_root', 'cwd', 'cli_version', 'native_version', 'native_executable', 'codex_home',
        'runtime_helpers', 'episode_owner', 'pending_owner', 'producer_capture_pin', 'capture_producer_pin', 'tool_evidence_contract'}
    require(type(selected) is dict, 'OWNED_STDIO_FIXED_SELECTION_SHAPE')
    if selected.get('profile_id') == WINDOW_PROFILE_V2:
        activation = selected.get('window_activation')
        version = selected.get('cli_version')
        successor = selected.get('schema') == 'implementaudit.codex-owned-stdio-provider-selection.v3'
        fields = required | {'window_activation','rotation_input_owner','producer_dependencies'}
        if successor:
            fields.add('native_compatibility')
        require(set(selected) - {'dg18_maintenance_adoption'} == fields
                and selected['schema'] in ('implementaudit.codex-owned-stdio-provider-selection.v2',
                                           'implementaudit.codex-owned-stdio-provider-selection.v3')
                and type(version) is str and re.fullmatch(r'[0-9]+[.][0-9]+[.][0-9]+',version)
                and selected['native_version'] == 'codex-cli ' + version
                and type(activation) is dict and activation.get('thread_id') == selected['root_thread_id']
                and type(activation.get('host')) is dict and activation['host'].get('name') == 'codex'
                and activation['host'].get('version') == version
                and type(selected['native_executable']) is dict
                and type(activation['host'].get('binary_sha256')) is str
                and re.fullmatch('[a-f0-9]{64}',activation['host']['binary_sha256'])
                and activation['host']['binary_sha256'] == selected['native_executable'].get('sha256'),
                'OWNED_STDIO_WINDOW_SELECTION_MISMATCH')
        if successor:
            owned_stdio_selected_profile_v1(selected, purpose='startup')
        if 'dg18_maintenance_adoption' in selected:
            adoption = selected['dg18_maintenance_adoption']
            require(type(adoption) is dict and set(adoption) == {'issuer', 'decision_pin'}
                    and type(adoption['issuer']) is str and 0 < len(adoption['issuer']) <= 256,
                    'DG18_FIXED_ADOPTION_SELECTION_SHAPE')
            pin = adoption['decision_pin']
            require(type(pin) is dict and set(pin) == {'path', 'bytes', 'sha256'}
                    and type(pin['path']) is str and Path(pin['path']).is_absolute()
                    and type(pin['bytes']) is int and 0 < pin['bytes'] <= 32768
                    and type(pin['sha256']) is str and re.fullmatch('[0-9a-f]{64}', pin['sha256']),
                    'DG18_FIXED_ADOPTION_PIN_SHAPE')
    else:
        require(set(selected) - {'c02_adjudication', 'rotation_input_owner', 'producer_dependencies'} == required
                and selected['schema'] == 'implementaudit.codex-owned-stdio-provider-selection.v1'
                and selected['profile_id'] == OWNED_STDIO_PROFILE and selected['cli_version'] == '0.153.4'
                and selected['native_version'] == 'codex-cli 0.153.4', 'OWNED_STDIO_FIXED_SELECTION_SHAPE')
    require(selected['root_agent_path'] == '/root' and
        selected['tool_evidence_contract'] == 'EXACT_ORIGINAL_CUSTOM_EXEC_AND_COLLABORATION_V1' and
        set(selected['runtime_helpers']) == {'bounded_native_reader.py', 'bounded_source_owner.py', 'bounded_file_custody.py'},
        'OWNED_STDIO_FIXED_SELECTION_SHAPE')
    uuid = r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}'
    require(type(selected['root_thread_id']) is str and re.fullmatch(uuid, selected['root_thread_id']), 'OWNED_STDIO_ROOT_IDENTITY')
    for key in ('root_source', 'session_root', 'cwd', 'codex_home'):
        path = Path(selected[key])
        require(path.is_absolute() and path.resolve(strict=True) == path, 'OWNED_STDIO_SELECTED_PATH_ALIAS')
    require(Path(selected['session_root']) == Path(selected['codex_home']) / 'sessions' and
        Path(selected['root_source']).is_relative_to(Path(selected['session_root'])) and
        Path(selected['root_source']).name.endswith('-' + selected['root_thread_id'] + '.jsonl'), 'OWNED_STDIO_SOURCE_NAMESPACE')
    pointer = selected['pending_owner']
    require(type(pointer) is dict and set(pointer) == {'store', 'session_id', 'owner_id'} and
        type(pointer['store']) is str and Path(pointer['store']).is_absolute() and
        pointer['session_id'] == selected['root_thread_id'] and type(pointer['owner_id']) is str and pointer['owner_id'],
        'OWNED_STDIO_PENDING_OWNER_SHAPE')
    require(type(selected['episode_owner']) is dict and set(selected['episode_owner']) == {'module_pin', 'repository', 'controller'},
        'OWNED_STDIO_R0033_OWNER_SHAPE')
    c02 = selected.get('c02_adjudication')
    if c02 is not None:
        require(type(c02) is dict and set(c02) == {'issuer','census_owner','decision_path','owner_decision_locator','source_contract_locator'}
            and all(type(value) is str and value for value in c02.values())
            and Path(c02['decision_path']).is_absolute(), 'C02_CONFIGURED_OWNER_ROUTE_SHAPE')
    return selected

class _ExecutingOwnedStdioSource:
    __slots__ = ()

    @property
    def __dict__(self):
        return globals()

    def __getattr__(self, name):
        try:
            return globals()[name]
        except KeyError:
            raise AttributeError(name) from None


# The retained loader executes this module without registering it in sys.modules.
_EXECUTING_OWNED_STDIO_SOURCE = _ExecutingOwnedStdioSource()


def transfer_owned_stdio_interval_v1(runtime, producer, *, after_c5, after_d=False, deadline=None):
    require(type(after_c5) is bool and type(after_d) is bool and not (after_c5 and after_d)
            and OWNED_STDIO_SELECTION_PIN is not None and runtime[0] == _np_selection(),
            'LIVE_INTERVAL_FIXED_SELECTION_REQUIRED')
    def read_release():
        path = HERE / 'compaction-audit-pending.py'
        pin = {'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        pending = _np_module(pin,'compaction-audit-pending.py',runtime[1])
        return pending.read_selected_accepted_episode_v1()
    with _as_provider_guard_v1(runtime):
        return runtime[3].transfer_live_interval_v1(
            runtime, producer, _EXECUTING_OWNED_STDIO_SOURCE, read_release if after_c5 else None,
            after_d=after_d, deadline=deadline)

def receive_owned_dg18_post_acceptance_v1(runtime, producer, *, deadline):
    require(OWNED_STDIO_SELECTION_PIN is not None and runtime[0] == _np_selection()
            and producer.source_owner.__dict__ is globals(), 'DG18_RECEIVING_FIXED_SOURCE_REQUIRED')
    with _as_provider_guard_v1(runtime):
        return runtime[3].receive_dg18_post_acceptance_audit_v1(
            runtime, producer, _EXECUTING_OWNED_STDIO_SOURCE, deadline=deadline)

def enter_owned_dg18_pre_d_lifecycle_v1(runtime, producer, *, deadline):
    """Install a nonaccepting observer on the original selected participant.

    The existing caller remains responsible for actual task/child entitlement.
    This entry sends nothing and cannot create a quiescence or health grant.
    """
    require(OWNED_STDIO_SELECTION_PIN is not None and runtime[0] == _np_selection()
            and producer.source_owner.__dict__ is globals(), 'DG18_PRE_D_FIXED_SOURCE_REQUIRED')
    with _as_provider_guard_v1(runtime):
        helpers = _np_module(runtime[0]['runtime_helpers']['bounded_source_owner.py'],
                             'bounded_source_owner.py', runtime[1])
        return helpers.enter_dg18_pre_d_lifecycle_v1(
            runtime, producer, _EXECUTING_OWNED_STDIO_SOURCE, deadline=deadline)

def own_live_stdio_process_v1(native_process, producer_pins, *, emit, native_module=None, observation_profile=None):
    # An unadmitted capture factory, not a profile/grant or subprocess launcher.
    require(type(producer_pins) is dict and set(producer_pins) == {'helper','runner','loop','claim','source_owner'},
            'LIVE_PRODUCER_PIN_POPULATION')
    require(producer_pins['source_owner']['path'] == str(Path(__file__).absolute()), 'LIVE_ACTUAL_PRODUCER_SOURCE_PATH')
    helper = _np_module(producer_pins['helper'],'bounded_source_owner.py')
    claim = helper.load_live_claim_v1(producer_pins['claim'],_np_read_pin)
    return helper.OwnedStdioLiveProducerV1(native_process, _EXECUTING_OWNED_STDIO_SOURCE, claim,
        producer_pins, emit=emit, native_module=native_module, observation_profile=observation_profile)

def _as_capture_v1(selected, custody=None):
    import json
    raw = _np_read_pin(selected['producer_capture_pin'], 512 * 1024, custody)
    capture = json.loads(raw, object_pairs_hook=_ordinary_unique_v1)
    producer = _np_read_pin(selected['capture_producer_pin'], 128 * 1024, custody)
    schema = capture.get('schema')
    if schema == 'implementaudit.owned-stdio-live-acquisition.v1':
        helper = _np_module(selected['runtime_helpers']['bounded_source_owner.py'], 'bounded_source_owner.py', custody)
        return helper.validate_live_capture_v1(selected, capture, lambda pin, bound: _np_read_pin(pin,bound,custody))
    require('producer_dependencies' not in selected, 'CLOSED_CAPTURE_HAS_LIVE_ONLY_DEPENDENCIES')
    generic = schema == 'implementaudit.owned-stdio-source-acquisition.v1'
    require((generic and capture.get('status') == 'SOURCE_CAPTURED_UNADMITTED' or
        schema == 'r0039.native-two-boundary-capture.v1' and capture.get('status') == 'ACTUAL_TWO_BOUNDARY_CAPTURED_UNADMITTED') and
        capture.get('thread_id') == selected['root_thread_id'] and
        capture.get('native_version') == selected['native_version'] and
        capture.get('native_executable_sha256') == selected['native_executable']['sha256'] and
        capture.get('process_exit_code') == 0 and capture.get('transport') == 'dedicated-owner-started-stdio' and
        capture.get('profile_admission') == 'UNADMITTED' and capture.get('native_pending_consumption') is False and
        capture.get('capture_script_sha256') == hashlib.sha256(producer).hexdigest() and
        Path(capture.get('codex_home', '')) == Path(selected['codex_home']) and
        Path(capture.get('cwd', '')) == Path(selected['cwd']) and
        (generic and type(capture.get('source')) is dict or not generic and len(capture.get('boundaries', [])) == 2),
        'OWNED_STDIO_PRODUCER_CAPTURE_BINDING')
    # This historical acquisition record remains unadmitted. Selection never
    # rewrites its H0/currentness/epoch labels or supplies missing child evidence.
    sources = [capture['source']] if generic else [boundary['source'] for boundary in capture['boundaries']]
    for source in sources:
        require(Path(source['path']) == Path(selected['root_source']) and
            source['metadata']['id'] == source['metadata']['session_id'] == selected['root_thread_id'] and
            source['metadata']['cli_version'] == selected['cli_version'], 'OWNED_STDIO_CAPTURE_SOURCE_CHANGED')
    return capture

def _as_provider_guard_v1(runtime):
    import contextlib
    selected, custody, protocol, helpers, _ = runtime
    if selected['profile_id'] == FRESH_CANARY_PROFILE:
        return _fresh_canary_provider_guard_v1(runtime)
    @contextlib.contextmanager
    def guard():
        with contextlib.ExitStack() as held:
            binary = selected['native_executable']
            held.enter_context(custody.held_file(binary['path'], allow_append=False))
            held.enter_context(custody.held_file(selected['producer_capture_pin']['path'], allow_append=False))
            before = protocol.file_pin(Path(binary['path']))
            require(before['sha256'] == binary['sha256'] and before['bytes'] == binary['bytes'], 'OWNED_STDIO_BINARY_CHANGED')
            capture = _as_capture_v1(selected, custody)
            if capture['schema'] == 'implementaudit.owned-stdio-live-acquisition.v1':
                claim_pin = selected['producer_dependencies']['claim-run-rotation.py']
                claim = _np_module(claim_pin, 'claim-run-rotation.py', custody)
                held.enter_context(helpers.held_live_capture_v1(selected,capture,claim))
            source = helpers.header({'path': selected['root_source']})
            frozen = capture['source'] if capture['schema'] in {'implementaudit.owned-stdio-source-acquisition.v1','implementaudit.owned-stdio-live-acquisition.v1'} else capture['boundaries'][-1]['source']
            require({key: source['physical'][key] for key in ('device', 'inode')} == frozen['physical'], 'OWNED_STDIO_CAPTURE_PHYSICAL_CHANGED')
            context = {'parent': {'path': selected['root_source'], 'physical': frozen['physical'],
                'metadata': {'bytes': source['header_prefix']['bytes']}}}
            # Existing prefix owner; no transcript body is copied into evidence.
            obs = helpers._observation_owner
            prefix = sealed_prefix(obs, context, 'parent', frozen['bytes'])
            require(prefix['prefix_sha256'] == frozen['sha256'], 'OWNED_STDIO_CAPTURE_PREFIX_CHANGED')
            yield {'native_executable': before, 'producer_capture_pin': selected['producer_capture_pin']}
            require(protocol.file_pin(Path(binary['path'])) == before and _as_capture_v1(selected, custody) == capture and
                sealed_prefix(obs, context, 'parent', frozen['bytes']) == prefix, 'OWNED_STDIO_PROVIDER_CHANGED_DURING_READ')
    return guard()

def _as_fixed_policy_v1(obs, code_pins, selected):
    def code_pin(name):
        path = HERE / name
        pin = {'path': str(path), 'bytes': path.stat().st_size,
            'sha256': code_pins[str(Path('implementaudit/scripts') / name)]}
        _np_read_pin(pin, 512 * 1024)
        return pin
    capture = _as_capture_v1(selected)
    descriptor = {'schema': 'implementaudit.compaction-fixed-acquisition-policy.v1',
        'profile_id': selected['profile_id'], 'custody_namespace': 'result-observations-v1', 'qualification_key': 'qualification/Q.json',
        'provider_selection': {'profile_id': selected['profile_id'], 'selection_pin': dict(OWNED_STDIO_SELECTION_PIN),
            'native_version': selected['native_version'], 'native_executable': selected['native_executable'],
            'codex_home': selected['codex_home'], 'producer_capture_pin': selected['producer_capture_pin'],
            'capture_producer_pin': selected['capture_producer_pin'],
            'tool_evidence_contract': selected['tool_evidence_contract']},
        'authenticating_source_owner': {'issuer_id': 'codex-owned-stdio-canonical-episode-public-source-v1',
            'module_pin': code_pin('compaction-source-owner-codex-app.py'),
            'native_reader_pin': code_pin('codex-recovery-native-reader.py'), 'native_binary': selected['native_executable'],
            'producer_capture_pin': selected['producer_capture_pin']},
        'exact_host_tuple': {'source_header_cli_version': selected['cli_version'],
            'provider_selection_sha256': OWNED_STDIO_SELECTION_PIN['sha256'], 'native_version': selected['native_version'],
            'native_executable_sha256': selected['native_executable']['sha256'],
            'producer_capture_sha256': selected['producer_capture_pin']['sha256'], 'codex_home': selected['codex_home']}}
    if capture['schema'] == 'implementaudit.owned-stdio-live-acquisition.v1':
        descriptor['provider_selection']['producer_dependencies'] = selected['producer_dependencies']
    value = {'descriptor': descriptor, 'code_and_skill_pins': code_pins}
    return {**value, 'policy_digest': obs.digest(obs.canonical(value))}

def _as_host_binding_v1(obs, context, policy, runtime):
    selected = runtime[0]
    require(_as_fixed_policy_v1(obs, policy['code_and_skill_pins'], selected) == policy, 'OWNED_STDIO_FIXED_POLICY_CHANGED')
    with _np_provider_guard(runtime):
        subject = _np_subject(runtime)
        require(subject['parent_identity'] == context['parent_identity'] and subject['actual_child_identity'] == context['actual_child_identity'] and
            subject['episode']['opening_digest'] == context['canonical_episode_binding']['opening_digest'], 'OWNED_STDIO_CANONICAL_CONTEXT_CHANGED')
        for role in ('parent', 'child'):
            require(subject['sources'][role]['physical']['path'] == context[role]['path'] and
                {key: subject['sources'][role]['physical'][key] for key in ('device', 'inode')} == context[role]['physical'],
                'OWNED_STDIO_CONTEXT_PHYSICAL_CHANGED')
        responses = subject['metadata']['responses']
    return {'schema': 'implementaudit.codex-owned-stdio-exact-source-binding.v1',
        'native_reader_sha256': policy['descriptor']['authenticating_source_owner']['native_reader_pin']['sha256'],
        'provider_selection_sha256': OWNED_STDIO_SELECTION_PIN['sha256'], 'native_version': selected['native_version'],
        'native_executable_sha256': selected['native_executable']['sha256'],
        'producer_capture_sha256': selected['producer_capture_pin']['sha256'], 'codex_home': selected['codex_home'],
        'parent_thread_read_response_sha256': responses[0]['response_sha256'], 'child_thread_read_response_sha256': responses[1]['response_sha256'],
        'parent_source_physical': context['parent']['physical'], 'child_source_physical': context['child']['physical'], 'authority_ceiling': 'NONE'}

def _as_public_turn_v1(obs, context, role, pin):
    runtime = _np_runtime(obs, context['_source_profile_code_pins'])
    return runtime[3].owned_stdio_public_turn_v2(obs, context, role, pin)

def _as_public_binding_v1(obs, context, policy, pins, runtime):
    import contextlib
    selected, custody, _, _, _ = runtime
    require(context['profile_id'] in OWNED_PROFILES and 0 < len(pins) <= 8, 'OWNED_STDIO_PUBLIC_SCOPE')
    with _np_provider_guard(runtime):
        episode = _np_episode(runtime)
        require(episode['opening_digest'] == context['canonical_episode_binding']['opening_digest'], 'OWNED_STDIO_PUBLIC_OPEN_CHANGED')
        requests, originals, ends = [], [], {}
        for pin in pins:
            role = pin['role']
            with custody.held_file(context[role]['path']):
                row, checked = obs.resolve_record(context, role, pin['locator'])
                require(checked == pin, 'OWNED_STDIO_PUBLIC_PIN_CHANGED')
                body = obs.public_message(row, row['payload']['phase'], context=context).encode('utf-8')
                turn = _as_public_turn_v1(obs, context, role, pin)
            expected = {'id': row['payload']['id'], 'turn_id': turn, 'phase': row['payload']['phase'],
                'body_bytes': len(body), 'body_sha256': obs.digest(body)}
            requests.append(('thread/items/list', {'threadId': context[role + '_identity']['thread_id'] if role == 'parent' else context['actual_child_identity']['thread_id'],
                'turnId': turn, 'limit': 64, 'cursor': None, 'sortDirection': 'asc'}))
            originals.append((pin, expected))
            ends[role] = max(ends.get(role, 0), pin['locator']['offset'] + pin['locator']['bytes'])
        prefixes = [sealed_prefix(obs, context, role, end) for role, end in sorted(ends.items())]
        report = _np_call(runtime, requests, context['actual_child_identity']['thread_id'])
        records = []
        for (pin, expected), response in zip(originals, report['responses']):
            require(response.get('page_complete') is True and [item for item in response['items'] if item['id'] == expected['id']] == [expected],
                'OWNED_STDIO_NATIVE_PUBLIC_DIFFERS')
            records.append({'role': pin['role'], 'pin': pin, **expected,
                'source_semantics': 'ORIGINAL_NATIVE_RECORD', 'native_response_sha256': response['response_sha256']})
        require([sealed_prefix(obs, context, role, end) for role, end in sorted(ends.items())] == prefixes and _np_episode(runtime) == episode,
            'OWNED_STDIO_PUBLIC_CUTOFF_OR_EPISODE_CHANGED')
    return {'schema': 'implementaudit.owned-stdio-native-public-record-binding.v1', 'records': records,
        'source_prefixes': prefixes, 'anchor_response_sha256s': [], 'canonical_episode_binding': episode, 'authority_ceiling': 'NONE'}


import threading
import queue


class QuiescenceRefusal(ValueError):
    pass


def validate_lifecycle_item_0174_v1(ledger, item, completed, raw=False):
    """Received 0.174 shapes, with the existing lifecycle pairing semantics.

    This is observation validation only. The nonaccepting source-owned entry
    selects it; it creates no model, child, JOIN or quiescence authority.
    Hooks and MCP remain outside the selected formal configuration.
    """
    def need(ok, reason='OBSERVATION_0174_LIFECYCLE_SHAPE'):
        if not ok:
            ledger._deny(reason)
    def text(value):
        return type(value) is str and bool(value)
    need(ledger._lifecycle and type(item) is dict and type(completed) is bool and type(raw) is bool)
    need(callable(ledger._lifecycle_validator), 'PINNED_LIFECYCLE_VALIDATOR_REQUIRED')
    value = dict(item)
    kind = value.get('type')
    if raw:
        need(kind in ('function_call', 'function_call_output', 'custom_tool_call', 'custom_tool_call_output'))
        if not kind.endswith('_output'):
            need(value.get('encrypted_content') is None or type(value['encrypted_content']) is str)
            value.pop('encrypted_content', None)
            need(value.get('status') in (None, 'completed'))
            if kind == 'function_call':
                value.pop('status', None)
                encrypted = value.get('encrypted_function_args')
                need(encrypted is None or type(encrypted) is list and all(type(part) is str for part in encrypted))
        ledger._lifecycle_validator(ledger, value, completed, raw=True)
        return
    need(kind in ('commandExecution', 'dynamicToolCall', 'collabAgentToolCall'))
    ledger._lifecycle_validator(ledger, value, completed)
    if kind == 'commandExecution':
        need(value.get('source', 'agent') in ('agent', 'userShell', 'unifiedExecStartup', 'unifiedExecInteraction'))
        need(all(value.get(key) is None or type(value[key]) is str
                 for key in ('aggregatedOutput', 'pluginId', 'processId', 'scriptPath')))
        for action in value['commandActions']:
            need(type(action) is dict and type(action.get('type')) is str)
            fields = {'read': ({'command', 'name', 'path'}, set()),
                      'listFiles': ({'command'}, {'path'}),
                      'search': ({'command'}, {'path', 'query'}),
                      'unknown': ({'command'}, set())}
            need(action['type'] in fields)
            required, optional = fields[action['type']]
            need(required | {'type'} <= set(action) <= required | optional | {'type'} and
                 all(type(action[key]) is str for key in required) and
                 all(action.get(key) is None or type(action[key]) is str for key in optional))
    elif kind == 'dynamicToolCall':
        need(value.get('namespace') is None or type(value['namespace']) is str)
        content = value.get('contentItems')
        need(content is None or type(content) is list)
        for part in content or []:
            need(type(part) is dict and type(part.get('type')) is str)
            fields = {'inputText': 'text', 'inputImage': 'imageUrl', 'inputAudio': 'audioUrl'}
            need(part['type'] in fields)
            field = fields[part['type']]
            need(set(part) == {'type', field} and type(part[field]) is str)
    else:
        need(value['tool'] in ('spawnAgent', 'sendInput', 'resumeAgent', 'wait', 'closeAgent',
                              'sendMessage', 'followupTask', 'interruptAgent', 'listAgents'))
        children = value['receiverThreadIds']
        need(len(set(children)) == len(children) and ledger._thread not in children and
             all(type(child) is str and child in children for child in value['agentsStates']))
        for state in value['agentsStates'].values():
            need(type(state) is dict and {'status'} <= set(state) <= {'status', 'message'} and
                 state['status'] in ('pendingInit', 'running', 'interrupted', 'completed', 'errored', 'shutdown', 'notFound') and
                 (state.get('message') is None or type(state['message']) is str))
        need(all(value.get(key) is None or type(value[key]) is str for key in ('model', 'prompt')) and
             (value.get('reasoningEffort') is None or text(value['reasoningEffort'])))


class _Dg18PreDLifecycleV1:
    """Mechanical W0/C fence, never a request or native child authority."""
    _FIXED = ('operation_id', 'selection_sha256', 'w0_pin', 'w0_digest', 'lifetime',
              'original_binding', 'original_current_controller', 'current_binding', 'current_controller')
    _STAGES = ('PRE_C_ARMED', 'C_AUDIT_PENDING', 'C_JOINED')
    _REQUEST_SCOPE = ('status', 'C', 'opening', 'actual_child_identity',
                      'accepted_child_thread_id', 'accepted_c_closure_sha256', 'accepted_export_digest')

    def __init__(self, runtime, producer, source_owner, pending, binding):
        import copy
        self.runtime, self.producer, self.source_owner, self.pending = runtime, producer, source_owner, pending
        self.loop, self.ledger = producer.loop, producer.loop.ledger
        self.binding = copy.deepcopy(binding)
        self.phase = 'OBSERVING'
        self.request = self.raw = self.request_scope = self.snapshot = None
        self.request_binding = None
        self.boundary_observed = False
        self.boundary_stage = None
        self.compaction_items = set()
        self.verify_binding_v1(binding)

    def verify_binding_v1(self, binding):
        import copy
        lifetime = {key: self.producer._sealed[key] for key in
                    ('producer_process', 'host_process', 'connection_id')} | {
                    'producer_capture_pin': self.runtime[0]['producer_capture_pin']}
        require(binding.get('schema') == 'implementaudit.dg18-pre-d-lifecycle.v1' and
                binding.get('status') in self._STAGES and binding.get('authority_ceiling') == 'NONE' and
                binding.get('effect_entitlement') == 'NONE' and
                all(binding.get(key) == self.binding[key] for key in self._FIXED) and
                binding['lifetime'] == lifetime and self.runtime[0] == self.source_owner._np_selection() and
                binding['selection_sha256'] == self.source_owner.selected_source_pin_v1()['sha256'] and
                self._STAGES.index(binding['status']) >= self._STAGES.index(self.binding['status']),
                'DG18_PRE_D_ORIGINAL_OWNER_OR_STAGE_CHANGED')
        children = self.ledger._children
        require(self.loop.ledger is self.ledger and len(children) <= 1,
                'DG18_PRE_D_FOREIGN_LEDGER_OR_EXTRA_CHILD')
        if binding['status'] == 'PRE_C_ARMED':
            require(binding['C'] is None and binding['accepted_child_thread_id'] is None and not children,
                    'DG18_PRE_C_CHILD_OR_BOUNDARY_UNRECONCILED')
        elif binding['status'] == 'C_AUDIT_PENDING':
            require(type(binding['C']) is dict and binding['C'] and type(binding['opening']) is dict and
                    binding['accepted_child_thread_id'] is None, 'DG18_C_AUDIT_SCOPE_UNAVAILABLE')
            actual = binding.get('actual_child_identity')
            require(actual is None or type(actual) is dict and type(actual.get('thread_id')) is str and
                    children <= {actual['thread_id']}, 'DG18_C_CHILD_DIFFERS_FROM_ACTUAL_SOURCE')
        else:
            child = binding['accepted_child_thread_id']
            require(type(child) is str and child and children == {child} and
                    all(type(binding.get(key)) is str and re.fullmatch('[0-9a-f]{64}', binding[key]) for key in
                        ('accepted_c_closure_sha256', 'accepted_export_digest')),
                    'DG18_C_JOIN_MUST_RECONCILE_ACTUAL_PIPE_CHILD')
        self.binding = copy.deepcopy(binding)
        return binding

    def snapshot_v1(self):
        loop = self.loop
        loop._assert_interval_transferable()
        require(loop.ledger is self.ledger and self.producer._dg18_gate is None and
                loop._dg18_maintenance is self and self.ledger._lifecycle and
                self.ledger._failure == 'NONACCEPTING_LIFECYCLE_INTERVAL' and not self.ledger._reservations,
                'DG18_PRE_D_INTERVAL_NO_LONGER_NONACCEPTING')
        return (loop._raw_epoch, loop._ordinal, self.ledger._revision, frozenset(self.ledger._children))

    def prepare_request_v1(self, request, raw):
        import copy
        params = request.get('params')
        require(type(params) is dict and params.get('threadId') == self.runtime[0]['root_thread_id'],
                'DG18_PRE_D_REQUEST_SCOPE')
        method = request['method']
        if method == 'turn/start':
            require(set(params) == {'threadId', 'model', 'input'} and type(params['input']) is list and
                    params['model'] == self.runtime[0]['window_activation']['host']['model'],
                    'DG18_PRE_D_REQUEST_CANNOT_OVERRIDE_SELECTED_MODEL_OR_CONFIG')
            require(not self.boundary_observed or (self.boundary_stage == 'PRE_C_ARMED' and
                    self.binding['status'] == 'C_AUDIT_PENDING' and len(self.compaction_items) == 1),
                    'DG18_PRE_D_BOUNDARY_REQUIRES_OWNER_RECONCILIATION')
        else:
            require(method == 'thread/read' and set(params) in ({'threadId'}, {'threadId', 'includeTurns'}) and
                    params.get('includeTurns', False) is False, 'DG18_PRE_D_UNSUPPORTED_OR_MANUAL_COMPACTION_REQUEST')
        self.snapshot = self.snapshot_v1()
        self.request, self.raw = copy.deepcopy(request), bytes(raw)
        self.request_binding = copy.deepcopy(self.binding)
        self.phase = 'PREPARING'

    @_ordinary_contextlib.contextmanager
    def hold_request_v1(self, deadline):
        require(self.request_scope is None, 'DG18_PRE_D_REQUEST_ALREADY_HELD')
        with self.pending.hold_selected_dg18_pre_d_lifecycle_v1(
                deadline=deadline, claim_owner=self.producer.claim) as scope:
            self.request_scope = scope
            try:
                binding = scope.read_lifecycle_v1()
                self.verify_binding_v1(binding)
                require(all(binding.get(key) == self.request_binding.get(key) for key in self._REQUEST_SCOPE),
                        'DG18_PRE_D_OWNER_ADVANCED_BEFORE_QUEUE')
                self.producer.check()
                yield scope
                # This owner scope checks closing HSB/currentness/custody. A
                # physical boundary produced by the actual request is observed
                # here, never reinterpreted as permission for another request.
                self.producer.check()
            except BaseException as error:
                self.loop._record_failure(error)
                raise
            finally:
                self.request_scope = None

    def queue_v1(self, request, raw):
        require(self.phase == 'PREPARING' and self.snapshot_v1() == self.snapshot and
                request == self.request and raw == self.raw and self.request_scope is not None,
                'DG18_PRE_D_REQUEST_OR_INGRESS_CHANGED_BEFORE_QUEUE')
        if self.boundary_observed and self.boundary_stage == 'PRE_C_ARMED' and self.binding['status'] == 'C_AUDIT_PENDING':
            require(len(self.compaction_items) == 1, 'DG18_PRE_D_BOUNDARY_WIRE_CENSUS_UNRECONCILED')
            self.boundary_observed = False
        self.phase = 'QUEUED'

    def begin_write_v1(self, raw):
        require(self.phase == 'QUEUED' and raw == self.raw and self.request_scope is not None and
                self.loop._request == self.request and self.loop._raw_epoch == self.snapshot[0] and
                not self.loop._inbound and self.loop.ledger is self.ledger,
                'DG18_PRE_D_REQUEST_CHANGED_BEFORE_PHYSICAL_WRITE')
        self.phase = 'WRITING'

    def raw_ingress_v1(self):
        require(self.phase in ('WRITING', 'ACTIVE', 'TERMINAL'), 'DG18_PRE_D_UNSOLICITED_INGRESS')

    def record_v1(self, message):
        require(self.loop.ledger is self.ledger, 'DG18_PRE_D_LEDGER_REPLACED')
        method, params = message.get('method'), message.get('params', {})
        item = params.get('item', {}) if type(params) is dict else {}
        kind = item.get('type') if type(item) is dict else None
        if method == 'item/started' and kind == 'contextCompaction':
            self.compaction_items.add(item['id'])
        if ((method == 'item/started' and kind == 'contextCompaction') or
                (method == 'rawResponseItem/completed' and kind in ('compaction', 'context_compaction'))):
            if not self.boundary_observed:
                self.boundary_stage = self.binding['status']
            self.boundary_observed = True
        starts_tool = (method == 'item/started' and kind in ('commandExecution', 'dynamicToolCall', 'collabAgentToolCall') or
                       method == 'rawResponseItem/completed' and kind in ('function_call', 'custom_tool_call'))
        require(not (self.boundary_observed and starts_tool), 'DG18_PRE_D_NEW_TOOL_AFTER_BOUNDARY_STOP')
        if kind == 'collabAgentToolCall':
            require(self.binding['status'] == 'C_AUDIT_PENDING' and len(self.ledger._children) <= 1 and
                    len(set(item['receiverThreadIds']) | self.ledger._children) <= 1,
                    'DG18_ONLY_FIRST_C_AUDIT_CHILD_OBSERVED')
            actual = self.binding.get('actual_child_identity')
            require(actual is None or set(item['receiverThreadIds']) <= {actual['thread_id']},
                    'DG18_C_CHILD_DIFFERS_FROM_ACTUAL_SOURCE')
        if method == 'turn/completed':
            self.phase = 'TERMINAL'
        elif method == 'turn/started':
            self.phase = 'ACTIVE'
        elif 'id' in message:
            require(self.request is not None and message['id'] == self.request['id'], 'DG18_PRE_D_UNOWNED_REPLY')
            if self.request['method'] == 'thread/read':
                self.phase = 'OBSERVING'
            elif self.phase != 'TERMINAL':
                self.phase = 'ACTIVE'


class OwnedStdioQuiescenceV1:
    def __init__(self, existing_queue, *, selected_thread_id=None, native_process=None, observation_profile=None):
        if type(existing_queue) is not queue.Queue:
            raise QuiescenceRefusal('EXISTING_OWNER_QUEUE_REQUIRED')
        try:
            self._observation_grammar = owned_stdio_observation_grammar_v1(observation_profile)
        except ValueError as exc:
            raise QuiescenceRefusal('UNKNOWN_OWNED_STDIO_OBSERVATION_PROFILE') from exc
        self._observation_profile = dict(observation_profile) if type(observation_profile) is dict else observation_profile
        # Wire observations remain useful in a boundary interval. A compaction
        # on the nominated health turn independently vetoes its health handoff.
        self._observation_compacted_turns_0174 = set()
        self._observation_raw_started_v2 = set()
        self.queue = existing_queue
        self.native_process = native_process
        self._selected_thread_id = selected_thread_id
        self._lock = threading.RLock()
        self._pending, self._seen_ids = {}, set()
        self._turns, self._items, self._completed = set(), {}, set()
        self._mcp, self._remote_seen = {}, False
        self._initial_routing_seen = self._routing_open = False
        self._startup_name = None
        self._runtime_config_requested = False
        self._runtime_config_cwd = None
        self._runtime_config = None
        self._lifecycle = False
        self._lifecycle_validator = None
        self._compaction_expected = 0
        self._children = set()
        self._revision = 0
        self._initialized = False
        self._notified = False
        self._thread = None
        self._announced_thread = None
        self._last_completed = None
        self._fence = None
        self._failure = None
        self._reservations = []

    def _deny(self, reason):
        self._failure = reason
        raise QuiescenceRefusal(reason)

    def _poison_all(self):
        errors = []
        for reservation in tuple(self._reservations):
            try:
                reservation.cancel_now()
            except BaseException as exc:
                errors.append(exc)
        self._fence = None
        if errors:
            self._failure = 'OWNER_CANCELLATION_FAILED'
            raise errors[0]

    def arm_startup_name(self, thread):
        with self._lock:
            if (self._failure or type(self) is not OwnedStdioQuiescenceV1 or self._lifecycle
                    or self._selected_thread_id is not None or not self._routing_open
                    or not self._thread or thread != self._thread or self._pending
                    or self._startup_name is not None):
                self._deny('STARTUP_NAME_ARM_REFUSED')
            self._startup_name = 'armed'

    def before_send(self, message):
        with self._lock:
            self._poison_all()  # ALL immediate vetoes, no durable cleanup here.
            if self._failure and not (self._lifecycle and self._failure == 'NONACCEPTING_LIFECYCLE_INTERVAL'):
                self._deny(self._failure)
            if type(message) is not dict or type(message.get('method')) is not str:
                self._deny('UNKNOWN_OWNER_REQUEST')
            method = message['method']
            if method == 'initialized' and 'id' not in message:
                if not self._initialized or self._notified:
                    self._deny('INITIALIZATION_ORDER')
                self._notified = True
                return
            identity = message.get('id')
            if type(identity) not in (str, int):
                self._deny('DUPLICATE_OR_UNKNOWN_REQUEST_ID')
            identity_key = (type(identity), identity)
            if identity_key in self._seen_ids:
                self._deny('DUPLICATE_OR_UNKNOWN_REQUEST_ID')
            if method not in {'initialize', 'thread/name/set', 'thread/start', 'thread/resume', 'turn/start', 'thread/read'} | ({'thread/compact/start'} if self._lifecycle else set()) | ({'config/read'} if type(self._observation_profile) is dict else set()):
                self._deny('REQUEST_OUTSIDE_CONSERVATIVE_PROFILE')
            if method == 'initialize':
                if self._initialized or self._pending or self._seen_ids:
                    self._deny('INITIALIZATION_ORDER')
            elif not self._notified:
                self._deny('REQUEST_BEFORE_INITIALIZATION')
            params = message.get('params', {})
            if type(params) is not dict:
                self._deny('REQUEST_PARAMS_SHAPE')
            current = type(self._observation_profile) is dict
            if current and method == 'initialize':
                capabilities = params.get('capabilities')
                if (type(capabilities) is not dict or capabilities.get('experimentalApi') is not True
                        or set(capabilities) - {'experimentalApi', 'optOutNotificationMethods'}
                        or capabilities.get('optOutNotificationMethods') not in (None, [])):
                    self._deny('NATIVE_RUNTIME_EXPERIMENTAL_OBSERVATION_REQUIRED')
            if method == 'config/read':
                if (self._selected_thread_id is not None or self._thread is not None or self._pending
                        or self._runtime_config_requested or set(params) != {'cwd', 'includeLayers'}
                        or params.get('includeLayers') is not True or type(params.get('cwd')) is not str
                        or not params['cwd']):
                    self._deny('NATIVE_RUNTIME_CONFIG_REQUEST_SCOPE')
                self._runtime_config_cwd = params['cwd']
                self._runtime_config_requested = True
            if current and method == 'thread/start' and (self._runtime_config is None
                    or params.get('cwd') != self._runtime_config_cwd):
                self._deny('NATIVE_RUNTIME_CONFIG_NOT_ADMITTED_FOR_CWD')
            if method in {'thread/start','thread/resume'} and (self._thread is not None
                    or any(value in {'thread/start','thread/resume'} for value in self._pending.values())):
                self._deny('SECOND_SESSION_OR_THREAD_NOT_ADMITTED')
            if method == 'thread/resume' and (not self._selected_thread_id or params.get('threadId') != self._selected_thread_id):
                self._deny('UNSELECTED_NATIVE_RESUME')
            if method == 'turn/start' and (self._turns or 'turn/start' in self._pending.values()):
                self._deny('OVERLAPPING_TURN_NOT_ADMITTED')
            if method == 'thread/compact/start':
                if self._compaction_expected or self._turns or self._items: self._deny('COMPACTION_WITH_OUTSTANDING_WORK')
                self._compaction_expected = 1
            if method in {'turn/start', 'thread/read', 'thread/compact/start'} and (self._thread is None or params.get('threadId') != self._thread):
                self._deny('FOREIGN_REQUEST_SCOPE')
            if method == 'thread/name/set':
                if (type(self) is not OwnedStdioQuiescenceV1 or self._selected_thread_id is not None
                        or not self._routing_open or self._lifecycle or not self._thread or self._pending
                        or self._startup_name != 'armed' or self._turns or self._completed or self._items
                        or params != {'threadId': self._thread, 'name': 'DG18 owned startup'}):
                    self._deny('UNSELECTED_STARTUP_NAME')
                self._startup_name = 'requested'
            elif self._startup_name == 'armed':
                self._deny('STARTUP_NAME_REQUIRED')
            elif self._startup_name in ('requested', 'announced') and (
                    method != 'thread/read' or self._pending or self._startup_name != 'announced'):
                self._deny('STARTUP_NAME_NOT_SETTLED')
            self._routing_open = method == 'thread/start'
            self._seen_ids.add(identity_key)
            self._pending[identity_key] = method

    def send_failed(self):
        with self._lock:
            self._poison_all()
            self._deny('OUTGOING_EFFECT_UNKNOWN')

    def after_record(self, message):
        with self._lock:
            self._poison_all()
            self._revision += 1
            if self._failure and not (self._lifecycle and self._failure == 'NONACCEPTING_LIFECYCLE_INTERVAL'):
                self._deny(self._failure)
            if type(message) is not dict:
                self._deny('UNKNOWN_NATIVE_RECORD')
            if 'id' in message:
                if set(message) != {'id', 'result'}:
                    self._deny('UNKNOWN_NATIVE_RESPONSE_ENVELOPE')
                if 'method' in message:
                    self._deny('NATIVE_SERVER_REQUEST_NOT_ADMITTED')
                identity = message['id']
                if type(identity) not in (str, int):
                    self._deny('NATIVE_RESPONSE_ID_TYPE')
                identity_key = (type(identity), identity)
                if identity_key not in self._pending or 'error' in message or 'result' not in message:
                    self._deny('UNKNOWN_DUPLICATE_OR_FAILED_RESPONSE')
                method = self._pending.pop(identity_key)
                result = message['result']
                if type(result) is not dict:
                    self._deny('RESPONSE_SHAPE')
                if self._observation_grammar == OWNED_STDIO_OBSERVATION_0174 and method == 'turn/start':
                    self._observation_turn_0174(result.get('turn'), False)
                if method == 'initialize':
                    self._initialized = True
                elif method == 'config/read':
                    try:
                        self._runtime_config = owned_stdio_runtime_configuration_v2(result, self._runtime_config_cwd)
                    except ValueError as exc:
                        self._deny(str(exc))
                elif method in {'thread/start','thread/resume'}:
                    thread = result.get('thread', {}).get('id')
                    if not isinstance(thread, str) or not thread or (self._announced_thread and thread != self._announced_thread):
                        self._deny('THREAD_CREATION_SCOPE')
                    self._thread = thread
                    if self._selected_thread_id and thread != self._selected_thread_id:
                        self._deny('SELECTED_THREAD_RESPONSE_CHANGED')
                elif method == 'turn/start':
                    turn = result.get('turn', {}).get('id')
                    if not isinstance(turn, str) or not turn:
                        self._deny('TURN_CREATION_SCOPE')
                    if turn not in self._completed:
                        self._turns.add(turn)
                elif method == 'thread/name/set':
                    if result != {}:
                        self._deny('STARTUP_NAME_REPLY')
                elif method == 'thread/read':
                    if self._startup_name == 'announced':
                        if result.get('thread', {}).get('name') != 'DG18 owned startup':
                            self._deny('STARTUP_NAME_READBACK')
                        self._startup_name = 'verified'
                    if result.get('thread', {}).get('id') != self._thread:
                        self._deny('READ_FENCE_SCOPE')
                    if not self._pending and not self._turns and not self._items and self._last_completed and all(v == 'ready' for v in self._mcp.values()):
                        self._fence = self._revision
                return
            self._notification(message)

    def _observation_need(self, ok, reason='OBSERVATION_0174_SHAPE'):
        if not ok:
            self._deny(reason)

    def _observation_inert_json_v2(self, value):
        """Bound current-host descriptive data without assigning it authority.

        The exact JSON tree is retained, never interpreted as a request, tool
        invocation, usage counter or admission fact. The wire frame bound is
        unchanged; depth and node bounds also apply to direct validator calls.
        """
        import json
        need = self._observation_need
        reason = 'NATIVE_RUNTIME_INERT_JSON_BOUND_OR_SHAPE'
        stack = [(value, 0)]; nodes = 0
        while stack:
            node, depth = stack.pop(); nodes += 1
            need(nodes <= 32768 and depth <= 32, reason)
            kind = type(node)
            if kind is dict:
                need(nodes + len(stack) + len(node) <= 32768 and all(type(key) is str for key in node), reason)
                stack.extend((child, depth + 1) for child in node.values())
            elif kind is list:
                need(nodes + len(stack) + len(node) <= 32768, reason)
                stack.extend((child, depth + 1) for child in node)
            else:
                need(node is None or kind in (bool, int, float, str), reason)
        try:
            count = 0
            for part in json.JSONEncoder(ensure_ascii=False, allow_nan=False,
                    separators=(',', ':')).iterencode(value):
                count += len(part.encode('utf-8'))
                need(count <= 256 * 1024, reason)
        except QuiescenceRefusal:
            raise
        except (ValueError, TypeError, UnicodeError, RecursionError) as exc:
            self._deny(reason)

    def _observation_item_0174(self, item, completed=None):
        # Tagged ThreadItem's lifecycle clocks are flattened into the item as
        # well as the notification. They never substitute for receiver clocks.
        need = self._observation_need
        need(type(item) is dict and type(item.get('id')) is str and bool(item['id']))
        kind = item.get('type')
        common = {'id','type','startedAtMs','completedAtMs'}
        for clock in ('startedAtMs','completedAtMs'):
            value = item.get(clock)
            need(value is None or type(value) is int and 0 <= value < 2**63)
        if kind == 'contextCompaction':
            need(set(item) <= common)
        elif kind == 'reasoning':
            need(set(item) <= common | {'summary','content'} and all(
                type(item.get(key, [])) is list and all(type(text) is str for text in item.get(key, []))
                for key in ('summary','content')))
        elif kind == 'agentMessage':
            need(set(item) <= common | {'text','phase','moderation','memoryCitation','delivery','questions'}
                 and type(item.get('text')) is str and item.get('phase') in
                 (None,'commentary','partial_answer','final_answer')
                 and item.get('delivery') in (None,'async'))
            # These display/body fields are opaque observations, never gates.
            need(all(item.get(key) is None or type(item[key]) is dict for key in ('moderation','memoryCitation'))
                 and (item.get('questions') is None or type(item['questions']) is list))
        elif kind == 'userMessage':
            need(set(item) <= common | {'content','clientId'} and type(item.get('content')) is list
                 and (item.get('clientId') is None or type(item['clientId']) is str))
        elif self._lifecycle and kind in ('commandExecution', 'dynamicToolCall', 'collabAgentToolCall'):
            need(callable(self._lifecycle_validator), 'PINNED_LIFECYCLE_VALIDATOR_REQUIRED')
            # The received dialect adds notification/item clocks, not a new
            # tool authority. Validate a copy through the fixed helper and
            # retain the original wire item unchanged. Summary validation has
            # no item-completion or child-census side effect.
            projected = {key: value for key, value in item.items() if key not in ('startedAtMs', 'completedAtMs')}
            validate_lifecycle_item_0174_v1(self, projected,
                projected.get('status') != 'inProgress' if completed is None else completed)
        else:
            self._deny('OBSERVATION_0174_TOOL_OR_UNKNOWN_ITEM')
        return kind

    def _observation_turn_0174(self, turn, completed):
        need = self._observation_need
        need(type(turn) is dict and {'id','rootTurnId','status','items'} <= set(turn)
             <= {'id','rootTurnId','status','items','itemsView','startedAt','completedAt','durationMs','error'}
             and type(turn['id']) is str and bool(turn['id']) and turn['rootTurnId'] == turn['id']
             and turn.get('error') is None,
             'OBSERVATION_0174_TURN_SCOPE')
        need(turn['status'] == ('completed' if completed else 'inProgress')
             and type(turn['items']) is list and turn.get('itemsView', 'full') in ('full','summary','notLoaded'))
        for clock in ('startedAt','completedAt','durationMs'):
            value = turn.get(clock)
            need(value is None or type(value) is int and 0 <= value < 2**63)
        for item in turn['items']:
            if self._observation_item_0174(item) == 'contextCompaction':
                self._observation_compacted_turns_0174.add(turn['id'])
        # The terminal summary is not a substitute for item/completed. The
        # historical ledger below still refuses every outstanding live item.
        result = dict(turn)
        del result['rootTurnId']
        return result

    def _observation_notification_0174(self, message):
        """Return a validated legacy projection, or None for a handled event.

        Only this exact versioned dialect calls this method. It neither admits
        a producer nor authenticates a governor. Original wire objects remain
        owned by the reader and are never modified here.
        """
        need = self._observation_need
        need(type(message) is dict and set(message) in ({'method','params'}, {'method','params','emittedAtMs'})
             and type(message.get('method')) is str and type(message.get('params')) is dict)
        need('emittedAtMs' not in message or type(message['emittedAtMs']) is int and 0 <= message['emittedAtMs'] < 2**63)
        method, p = message['method'], message['params']
        need(method != 'thread/compacted', 'OBSERVATION_0174_LEGACY_COMPACTION')
        need(not method.startswith(('hook/','hooks/','mcpServer/','mcpTool/')) and method != 'warning',
             'OBSERVATION_0174_UNCONFIGURED_SIDE_CHANNEL')
        if method == 'account/rateLimits/updated':
            need(set(p) == {'rateLimits'} and type(p['rateLimits']) is dict)
            limits = dict(p['rateLimits'])
            if 'normalModelSlug' in limits:
                need(limits['normalModelSlug'] is None or type(limits['normalModelSlug']) is str)
                del limits['normalModelSlug']
            return dict(message, params={'rateLimits': limits})
        if method in {'turn/started','turn/completed'}:
            need(set(p) == {'threadId','turn'} and p['threadId'] == self._thread,
                 'OBSERVATION_0174_TURN_SCOPE')
            return dict(message, params=dict(p, turn=self._observation_turn_0174(
                p['turn'], method == 'turn/completed')))
        changed = method in {'item/started','item/completed','rawResponseItem/completed',
                             'item/reasoning/textDelta','item/reasoning/summaryTextDelta',
                             'item/reasoning/summaryPartAdded'}
        if not changed:
            if method == 'rawResponse/completed' and p.get('usageMetadata', False) is None:
                p = dict(p); del p['usageMetadata']
                return dict(message, params=p)
            return message
        need(self._thread is not None and p.get('threadId') == self._thread
             and type(p.get('turnId')) is str and p['turnId'] in self._turns,
             'FOREIGN_OR_INACTIVE_NATIVE_TURN')
        if method in {'item/started','item/completed'}:
            completed = method == 'item/completed'
            clock = 'completedAtMs' if completed else 'startedAtMs'
            keys = {'threadId','turnId','item',clock}
            need(keys <= set(p) <= keys | ({'contentTokenCount'} if completed else set())
                 and type(p[clock]) is int and 0 <= p[clock] < 2**63)
            count = p.get('contentTokenCount')
            need(count is None or type(count) is int and 0 <= count < 2**64)
            kind = self._observation_item_0174(p['item'], completed)
            if kind == 'contextCompaction':
                self._observation_compacted_turns_0174.add(p['turnId'])
            identity = p['item']['id']
            if not completed:
                need(identity not in self._items, 'DUPLICATE_ITEM')
                self._items[identity] = kind
            else:
                need(self._items.get(identity) == kind, 'UNKNOWN_ITEM_COMPLETION')
                if kind == 'collabAgentToolCall':
                    self._children.update(p['item']['receiverThreadIds'])
                del self._items[identity]
            return None
        if method.startswith('item/reasoning/'):
            index = 'contentIndex' if method.endswith('/textDelta') else 'summaryIndex'
            keys = {'threadId','turnId','itemId',index}
            delta = method != 'item/reasoning/summaryPartAdded'
            need(set(p) == keys | ({'delta'} if delta else set())
                 and type(p[index]) is int and 0 <= p[index] < 2**63
                 and type(p['itemId']) is str and (not delta or type(p['delta']) is str)
                 and self._items.get(p['itemId']) == 'reasoning',
                 'OBSERVATION_0174_REASONING_LIFECYCLE')
            return None
        need(set(p) == {'threadId','turnId','item'} and type(p['item']) is dict)
        item = p['item']; kind = item.get('type')
        common = {'type','id','encrypted_content','internal_chat_message_metadata_passthrough'}
        need(item.get('id') is None or type(item['id']) is str)
        need(item.get('encrypted_content') is None or type(item['encrypted_content']) is str)
        metadata = item.get('internal_chat_message_metadata_passthrough')
        current = type(self._observation_profile) is dict
        metadata_keys = ({'turn_id','create_time','content_item_kinds','content_item_metadata'}
                         if current else {'turn_id'})
        need(metadata is None or type(metadata) is dict and set(metadata) <= metadata_keys
             and (metadata.get('turn_id') is None or metadata['turn_id'] == p['turnId']),
             'OBSERVATION_0174_RAW_TURN_SCOPE')
        if current and metadata is not None:
            self._observation_inert_json_v2(metadata)
        if kind == 'additional_tools':
            # Current-host context declaration, never a call or effect grant.
            # Historical literal0174/None profiles remain closed to this item.
            need(current and type(self) is OwnedStdioQuiescenceV1 and not self._lifecycle
                 and self._turns == {p['turnId']} and not self._pending and not self._items
                 and p['turnId'] not in self._observation_raw_started_v2
                 and set(item) == {'type','id','role','tools'}
                 and type(item['id']) is str and 0 < len(item['id']) <= 128
                 and item['role'] == 'developer' and type(item['tools']) is list
                 and 0 < len(item['tools']) <= 64
                 and all(type(tool) is dict and bool(tool) for tool in item['tools']),
                 'RAW_TOOLS_OR_UNKNOWN_ITEM')
            self._observation_inert_json_v2(item)
        elif kind == 'message':
            need({'type','role','content'} <= set(item) <= common | {'role','content','phase','status'}
                 and item['role'] in ('system','developer','user','assistant') and type(item['content']) is list
                 and item.get('phase') in (None,'commentary','partial_answer','final_answer')
                 and (item.get('status') is None or type(item['status']) is str))
        elif kind == 'reasoning':
            need({'type','summary'} <= set(item) <= common | {'summary','content'} and type(item['summary']) is list
                 and all(type(part) is dict and set(part) == {'type','text'} and part['type'] == 'summary_text'
                         and type(part['text']) is str for part in item['summary']))
            content = item.get('content')
            need(content is None or type(content) is list and all(type(part) is dict and set(part) == {'type','text'}
                 and part['type'] in ('reasoning_text','text') and type(part['text']) is str for part in content))
        elif kind in ('compaction','context_compaction'):
            need(set(item) <= common and (kind != 'compaction' or type(item.get('encrypted_content')) is str))
            self._observation_compacted_turns_0174.add(p['turnId'])
            # This raw payload is only an observation. The typed item pair is
            # still reconciled above; no governor/rollout marker is synthesized.
        elif self._lifecycle and kind in ('function_call', 'function_call_output',
                                         'custom_tool_call', 'custom_tool_call_output'):
            need(callable(self._lifecycle_validator), 'PINNED_LIFECYCLE_VALIDATOR_REQUIRED')
            validate_lifecycle_item_0174_v1(self, item, True, raw=True)
        else:
            self._deny('RAW_TOOLS_OR_UNKNOWN_ITEM')
        if current:
            self._observation_raw_started_v2.add(p['turnId'])
        return None

    def native_observation_record_v1(self, message):
        """Project only a validated current terminal for the existing health API."""
        if self._observation_grammar != OWNED_STDIO_OBSERVATION_0174:
            return message
        # Called by the actual loop only for its existing WindowStateV2
        # handoff. Do not poison an independent boundary-only observation or
        # a later different turn merely because this ledger saw compaction.
        params = message.get('params', {})
        turn = params.get('turn') if type(params) is dict else None
        turn_id = turn.get('id') if type(turn) is dict else params.get('turnId') if type(params) is dict else None
        self._observation_need(type(turn_id) is not str or turn_id not in self._observation_compacted_turns_0174,
                               'OBSERVATION_0174_COMPACTION_DURING_HEALTH')
        if message.get('method') != 'turn/completed':
            return message
        # Revalidate on handoff so an altered input cannot hide a mismatched
        # root or unknown field after the ledger has accepted the original.
        projected = self._observation_notification_0174(message)
        # Revalidation can itself discover a valid compaction summary added
        # after receipt. It must not reach the health owner on this handoff.
        self._observation_need(projected['params']['turn']['id'] not in self._observation_compacted_turns_0174,
                               'OBSERVATION_0174_COMPACTION_DURING_HEALTH')
        self._observation_need(not self._failure and projected['params']['turn']['id'] == self._last_completed
                               and self._last_completed in self._completed, 'OBSERVATION_0174_TERMINAL_NOT_RECEIVED')
        return __import__('copy').deepcopy(projected)

    def _notification(self, message):
        if self._observation_grammar == OWNED_STDIO_OBSERVATION_0174:
            message = self._observation_notification_0174(message)
            if message is None:
                return
        def need(ok, reason='UNKNOWN_NATIVE_NOTIFICATION_SHAPE'):
            if not ok: self._deny(reason)
        need(set(message) in ({'method','params'}, {'method','params','emittedAtMs'}))
        need('emittedAtMs' not in message or type(message['emittedAtMs']) is int and 0 <= message['emittedAtMs'] < 2**63)
        method, p = message['method'], message['params']
        need(type(method) is str and type(p) is dict)
        if method == 'remoteControl/status/changed':
            need(set(p) <= {'installationId','serverName','status','environmentId'} and
                 {'installationId','serverName','status'} <= set(p) and not self._remote_seen and
                 p['status'] == 'disabled' and p.get('environmentId') is None and
                 all(type(p[k]) is str and p[k] for k in ('installationId','serverName')))
            self._remote_seen = True
            return
        if method == 'account/updated':
            # The current host emits this once on its initialization timer,
            # including during a turn. It is routing readiness, not authority
            # to change account, resume a thread or enable a lifecycle tool.
            current_ready = (type(self._observation_profile) is dict and self._initialized
                             and self._selected_thread_id is None)
            historical_ready = (self._routing_open and not self._turns
                                and not self._items and not self._last_completed)
            need(type(self) is OwnedStdioQuiescenceV1 and self._notified
                 and (current_ready or historical_ready) and not self._initial_routing_seen
                 and not self._lifecycle
                 and set(p) == {'authMode','planType','reason'}
                 and p['reason'] == 'workspaceRoutingReady' and p['authMode'] == 'chatgpt'
                 and type(p['planType']) is str and re.fullmatch('[a-z][a-z0-9_]{0,63}', p['planType']))
            self._initial_routing_seen = True
            return
        if method == 'account/rateLimits/updated':
            need(set(p) == {'rateLimits'} and type(p['rateLimits']) is dict and set(p['rateLimits']) <=
                 {'credits','individualLimit','limitId','limitName','planType','primary','secondary','rateLimitReachedType','spendControlReached'})
            return
        if method == 'thread/started':
            need(set(p) == {'thread'} and type(p['thread']) is dict)
            identity = p['thread'].get('id')
            need(type(identity) is str and identity and not self._announced_thread and
                 (not self._thread or identity == self._thread) and
                 (not self._selected_thread_id or identity == self._selected_thread_id), 'UNEXPECTED_NATIVE_THREAD')
            self._announced_thread = identity
            return
        need(self._thread is not None and p.get('threadId') == self._thread, 'FOREIGN_OR_UNKNOWN_NATIVE_SCOPE')
        if method == 'thread/readState/changed':
            # A scoped inbox observation has no turnId in its outer params.
            # Receipt still advances the ledger revision and invalidates any
            # prior fence; this event cannot establish health or quiescence.
            state = p.get('readState')
            need(type(self._observation_profile) is dict and type(self) is OwnedStdioQuiescenceV1
                 and not self._lifecycle and set(p) == {'threadId','readState'}
                 and type(state) is dict and set(state) == {'firstUnread','revision'}
                 and type(state['revision']) is str and bool(state['revision']),
                 'NATIVE_RUNTIME_READ_STATE_SHAPE')
            first = state['firstUnread']
            need(type(first) is dict and set(first) == {'type','turnId'}
                 and first['type'] == 'turn' and type(first['turnId']) is str
                 and (first['turnId'] in self._turns or first['turnId'] == self._last_completed),
                 'NATIVE_RUNTIME_READ_STATE_SCOPE')
            self._observation_inert_json_v2(state)
            return
        if method == 'thread/name/updated':
            need(self._startup_name == 'requested' and p == {
                'threadId': self._thread, 'threadName': 'DG18 owned startup'}, 'UNEXPECTED_STARTUP_NAME')
            self._startup_name = 'announced'
            return
        if method == 'mcpServer/startupStatus/updated':
            need({'threadId','name','status'} <= set(p) <= {'threadId','name','status','error','failureReason','environmentId'} and
                 p.get('environmentId') is None and
                 type(p['name']) is str and p['name'] and p.get('error') is None and p.get('failureReason') is None)
            name, status = p['name'], p['status']
            need(status == 'starting' and name not in self._mcp or status == 'ready' and self._mcp.get(name) == 'starting',
                 'MCP_STARTUP_NOT_SETTLED')
            self._mcp[name] = status
        elif method == 'thread/goal/cleared':
            need(set(p) == {'threadId'} and not self._turns and not self._last_completed)
        elif method == 'thread/status/changed':
            need(set(p) == {'threadId','status'} and p['status'] in ({'type':'idle'}, {'type':'active','activeFlags':[]}))
            need(p['status']['type'] != 'active' or self._turns or 'turn/start' in self._pending.values() or self._compaction_expected)
        elif method in {'turn/started','turn/completed'}:
            need(set(p) == {'threadId','turn'} and type(p['turn']) is dict)
            turn = p['turn']; identity = turn.get('id')
            need(type(identity) is str and identity and set(turn) <=
                 {'id','status','items','itemsView','startedAt','completedAt','durationMs','error'})
            if method == 'turn/started':
                need(identity not in self._completed and (identity in self._turns or 'turn/start' in self._pending.values() or self._compaction_expected == 1),
                     'UNREQUESTED_NATIVE_TURN')
                self._turns.add(identity); self._compaction_expected = 0
            else:
                need(identity in self._turns and turn.get('status') == 'completed' and not self._items,
                     'TURN_TERMINAL_WITH_PENDING_OR_UNKNOWN_WORK')
                self._turns.remove(identity); self._completed.add(identity); self._last_completed = identity
        else:
            need(p.get('turnId') in self._turns, 'FOREIGN_OR_INACTIVE_NATIVE_TURN')
            if method in {'item/started','item/completed'}:
                clock = 'startedAtMs' if method == 'item/started' else 'completedAtMs'
                need({'threadId','turnId','item'} <= set(p) <= {'threadId','turnId','item',clock} and
                     (clock not in p or type(p[clock]) is int and p[clock] >= 0) and type(p['item']) is dict)
                item = p['item']; identity = item.get('id'); kind = item.get('type')
                need(type(kind) is str and kind in {'userMessage','agentMessage','reasoning'} | ({'commandExecution','mcpToolCall','dynamicToolCall','collabAgentToolCall','contextCompaction'} if self._lifecycle else set()) and type(identity) is str and identity,
                     'TOOLS_OR_UNKNOWN_ITEM_NOT_ADMITTED')
                if kind not in {'userMessage','agentMessage','reasoning'}:
                    need(callable(self._lifecycle_validator), 'PINNED_LIFECYCLE_VALIDATOR_REQUIRED')
                    self._lifecycle_validator(self,item,method=='item/completed')
                if method == 'item/started':
                    need(identity not in self._items, 'DUPLICATE_ITEM'); self._items[identity] = kind
                else:
                    need(self._items.get(identity) == kind, 'UNKNOWN_ITEM_COMPLETION')
                    if kind == 'collabAgentToolCall':
                        self._children.update(item['receiverThreadIds'])
                    del self._items[identity]
            elif method == 'item/agentMessage/delta':
                need(set(p) == {'threadId','turnId','itemId','delta'} and type(p['delta']) is str and
                     self._items.get(p['itemId']) == 'agentMessage', 'UNKNOWN_DELTA_ITEM')
            elif method == 'rawResponseItem/completed':
                need(set(p) == {'threadId','turnId','item'} and type(p['item']) is dict)
                item = p['item']
                if self._lifecycle and item.get('type') in {'function_call','function_call_output','custom_tool_call','custom_tool_call_output','reasoning'}:
                    need(callable(self._lifecycle_validator), 'PINNED_LIFECYCLE_VALIDATOR_REQUIRED')
                    self._lifecycle_validator(self,item,True,raw=True)
                    return
                need({'type','id','role','content'} <= set(item) <=
                     {'type','id','role','content','internal_chat_message_metadata_passthrough','phase'} and
                     item['type'] == 'message' and type(item['id']) is str and
                     item['role'] in {'system','developer','user','assistant'} and type(item['content']) is list and
                     ('phase' not in item or item['phase'] in {None,'commentary','final_answer'}), 'RAW_TOOLS_OR_UNKNOWN_ITEM')
            elif self._lifecycle and method in {'item/commandExecution/outputDelta','item/reasoning/textDelta','item/reasoning/summaryTextDelta','item/reasoning/summaryPartAdded'}:
                need(p.get('itemId') in self._items and set(p) <= {'threadId','turnId','itemId','delta','contentIndex','summaryIndex'})
            elif method == 'rawResponse/completed':
                need({'threadId','turnId','responseId','usage'} <= set(p) <=
                     {'threadId','turnId','responseId','usage','usageMetadata'} and type(p['usage']) is dict and
                     type(p['responseId']) is str and ('usageMetadata' not in p or type(p['usageMetadata']) is dict))
            elif method == 'thread/tokenUsage/updated':
                need(set(p) == {'threadId','turnId','tokenUsage'} and type(p['tokenUsage']) is dict)
            elif method == 'turn/moderationMetadata':
                need(set(p) == {'threadId','turnId','metadata'} and type(p['metadata']) is dict)
            else: self._deny('UNKNOWN_NATIVE_EVENT_REQUIRES_PROFILE_REVIEW')

    def ingest(self, message):
        with self._lock:
            self.after_record(message)
            try:
                self.queue.put_nowait(message)
            except queue.Full:
                self._deny('OWNED_QUEUE_REJECTED_INGRESS')

    def disconnect(self):
        with self._lock:
            self._poison_all()
            self._deny('NATIVE_INGRESS_CLOSED_OR_UNKNOWN')

    def acquire(self, *reservations):
        with self._lock:
            if (self._failure or not self._initialized or not self._notified or not self._thread
                    or self._pending or self._turns or self._items or not self._last_completed
                    or self._fence != self._revision or not self.queue.empty()):
                raise QuiescenceRefusal('NO_COMPLETE_CURRENT_OWNER_QUIESCENCE_FENCE')
            if any(not callable(getattr(value, 'cancel_now', None)) for value in reservations):
                raise QuiescenceRefusal('MISSING_IMMEDIATE_CANCELLATION')
            self._reservations.extend(reservations)
            return _OwnedQuiescenceReceipt(self, self._revision, self._thread, self._last_completed)


class _OwnedQuiescenceReceipt:
    def __init__(self, owner, revision, thread_id, turn_id):
        self._owner, self._revision = owner, revision
        self.thread_id, self.turn_id = thread_id, turn_id

    def verify(self):
        value = self._owner
        with value._lock:
            if (value._failure or value._revision != self._revision or value._fence != self._revision
                    or value._pending or value._turns or value._items or not value.queue.empty()):
                raise QuiescenceRefusal('OWNED_QUIESCENCE_ADVANCED_OR_WITHDRAWN')

    def checkpoint(self):
        self.verify()
        return self._revision

import contextlib as _c02_contextlib
import contextvars as _c02_contextvars
import json as _c02_json
import threading as _c02_threading

_C02_SELECTED_SESSION_V1 = _c02_contextvars.ContextVar('selected_owned_stdio_c02', default=None)
_C02_SOURCE_BINDING_SEAL_V1 = object()


class OwnedStdioC02CensusV1:
    def __init__(self, selected, claim_owner, context, ledger):
        require(selected.get('profile_id') in {OWNED_STDIO_PROFILE, FRESH_CANARY_PROFILE}, 'C02_SELECTED_PROFILE_REQUIRED')
        self.selected, self.owner, self.context, self.ledger = selected, claim_owner, context, ledger
        self._cancelled = _c02_threading.Event()
        self._receipt = None
        self._events = []
        self._record_oids = set()
        self._original = None
        self._fence = None
        self.expected_old = None
        self._source_check = None
        self._production_binding = None
        self._fault_inflight = False

    def cancel_now(self):
        self._cancelled.set()  # No namespace lock, file I/O or cleanup.

    def unknown_owner_event(self):
        self.cancel_now()

    def arm(self, scanned):
        require(self._receipt is None, 'C02_INTERVAL_ALREADY_ARMED')
        receipt = self.ledger.acquire(self)
        fence = scanned.get('c02_terminal_fence')
        require(type(fence) is dict and fence.get('session_id') == self.selected['root_thread_id'] == receipt.thread_id
                and fence.get('turn_id') == receipt.turn_id, 'C02_TERMINAL_AND_LIVE_RPC_FENCE_DISAGREE')
        require(not self.owner._c02_retained_decisions_v1(self.context)[0], 'C02_CONTROLLED_SUBJECT_HAS_PRIOR_ADJUDICATIONS')
        joined=self.owner.require_current_generation_join_v1(self.context)
        expected = self.owner.managed(self.context)
        require(expected['pointer']==joined['pointer_oid'] and expected['marker']==joined['marker_oid']
                and expected['invalidation']==joined['pointer']['invalidation_oid'],
                'C02_CURRENT_PREIMAGE_CHANGED_BEFORE_INTERVAL_ARM')
        receipt.verify()
        require(not self._cancelled.is_set(), 'C02_INGRESS_DURING_ARM')
        self._fence = _c02_json.loads(_c02_json.dumps(fence))
        self.expected_old = dict(expected)
        self._receipt = receipt

    def verify(self):
        require(self._receipt is not None and not self._cancelled.is_set(), 'C02_LIVE_INTERVAL_UNAVAILABLE')
        self._receipt.verify()
        if self._source_check is not None:
            self._source_check()
        require(not self._cancelled.is_set(), 'C02_LIVE_INTERVAL_ADVANCED')

    def checkpoint(self):
        self.verify()
        return self._receipt.checkpoint(), self._fence['source_sha256'], self._fence['source_bytes']

    @property
    def source_cutoff(self):
        self.verify()
        return self.selected['root_thread_id'] + ':' + str(self._fence['source_bytes']) + ':' + self._fence['source_sha256']

    def observe_engineered_invalidation(self, oid, event, expected_old):
        self.verify()
        require(self._production_binding is None or self._fault_inflight,
                'C02_CANNOT_RETROACTIVELY_LABEL_A_NATIVE_EVENT_AS_CONTROLLED')
        require(self._original is None and expected_old == self.expected_old and oid!=expected_old['invalidation'], 'C02_FAULT_CALLBACK_SCOPE_OR_REPLAY')
        actual = self.owner.invalidation_record(self.context, oid)
        require(actual == {'event':event,'boundary':'new-session','oid':oid}, 'C02_CONTROLLED_FAULT_READBACK_MISMATCH')
        self.owner.require_anchor(self.context, oid)
        self._original = oid
        self._events.append({'sequence':1,'kind':'native-boundary','event_id':event,
                             'invalidation_oid':oid,'boundary':'new-session'})
        self.verify()

    def inject_controlled_fault(self, event):
        require(self._production_binding is _C02_SOURCE_BINDING_SEAL_V1, 'C02_SELECTED_LIVE_SOURCE_REQUIRED')
        source=self
        class Guard:
            def ref_guards_v1(self):
                source.verify()
                return source.owner.owner_guards(source.context,source.expected_old,exclude=('invalidation',))
            def verify(self): source.verify()
            def before_effect(self): return source.checkpoint()
            def after_effect(self, stamp):
                source.verify()
                require(stamp==source.checkpoint(), 'C02_CONTROLLED_FAULT_OUTCOME_UNKNOWN')
        self._fault_inflight=True
        try:
            self.verify()
            with self.owner.RetainedInputs(self.owner.retained_owner_paths(self.context)) as retained:
                token=self.owner.invalidate_current_generation_v1(self.context,'new-session',event,
                    _expected_old=self.expected_old,
                    _observation=self.owner._NativePublicationInputs(retained,Guard()))
                oid=self.owner.exact_authority_token(self.context,'invalidation',token)
                self.observe_engineered_invalidation(oid,event,self.expected_old)
                return token
        except BaseException as exc:
            self.cancel_now()
            raise ValueError('C02_CONTROLLED_FAULT_OUTCOME_UNKNOWN_READBACK_REQUIRED') from exc
        finally:
            self._fault_inflight=False

    def observe_adjudication(self, oid):
        self.verify()
        require(self._original is not None, 'C02_ADJUDICATION_BEFORE_FAULT_CALLBACK')
        record = self.owner._c02_read_correction_v1(self.context, oid)
        require(record['observation']['invalidation_oid'] == self._original, 'C02_FOREIGN_ADJUDICATION_CALLBACK')
        if oid not in self._record_oids:
            self._record_oids.add(oid)
            self._events.append({'sequence':len(self._events)+1,'kind':'adjudication','record_oid':oid})
        self.verify()

    def census_facts_v1(self):
        self.verify()
        require(self._production_binding is _C02_SOURCE_BINDING_SEAL_V1,
                'C02_SELECTED_LIVE_SOURCE_REQUIRED')
        require(self._original is not None, 'C02_EXACT_CONTROLLED_EVENT_NOT_OBSERVED')
        retained, _ = self.owner._c02_retained_decisions_v1(self.context)
        require({oid for _,oid in retained} == self._record_oids, 'C02_UNOBSERVED_OWNER_ADJUDICATION')
        result = {'schema':'implementaudit.c02-owned-interval.v1',
            'source_owner':self.selected['pending_owner']['owner_id'],
            'source_cutoff':self.source_cutoff,
            'subject':{key:self.context[key] for key in ('controller','claim_id','run_root_identity')},
            'interval_start':1,'interval_end':len(self._events),'complete':True,
            'covered_boundary_kinds':sorted(self.owner.BOUNDARIES),'covers_adjudications':True,
            'events':_c02_json.loads(_c02_json.dumps(self._events))}
        self.verify()
        return result

    def census(self, request):
        result = self.census_facts_v1()
        configured = self.selected.get('c02_adjudication')
        require(type(configured) is dict and
                configured.get('census_owner') == result['source_owner'],
                'C02_CONFIGURED_CENSUS_OWNER_MISMATCH')
        return result


class ConfiguredC02IssuerV1:
    def __init__(self, configured, subject, *, claim_owner=None):
        required = {'issuer','census_owner','decision_path','owner_decision_locator','source_contract_locator'}
        require(type(configured) is dict and set(configured) == required
                and all(type(x) is str and x for x in configured.values()), 'C02_OWNER_ROUTE_NOT_SELECTED')
        self.configured, self.subject = dict(configured), dict(subject)
        self.path = Path(configured['decision_path'])
        require(self.path.is_absolute() and self.path.resolve(strict=True) == self.path, 'C02_ISSUER_LOCATOR_ALIAS')
        require(claim_owner is not None, 'C02_EXISTING_CLAIM_CUSTODY_REQUIRED')
        self._withdrawn = _c02_threading.Event()
        # Reuse the sole publisher's retained parent/file custody. A resolved
        # path followed by open() can block on a FIFO or follow a replacement;
        # equal JSON bytes do not preserve the issuer's physical revision.
        self._held = claim_owner.PinnedFile(self.path, max_bytes=65536)
        try:
            self._raw, self._identity, self.decision = self._read()
            self.verify()
        except BaseException:
            self.close()
            raise

    def _read(self):
        raw = self._held.read()
        require(0 < len(raw) <= 65536, 'C02_ISSUER_DECISION_BOUND')
        def unique(pairs):
            value = {}
            for key,item in pairs:
                require(key not in value, 'C02_DUPLICATE_ISSUER_FIELD')
                value[key]=item
            return value
        value = _c02_json.loads(raw.decode('utf-8'),object_pairs_hook=unique)
        keys={'schema','issuer','role','subject','decision_id','revoked','qualification','expected_old',
              'source_cutoff','append_grant','conditional_fresh_grant'}
        require(type(value) is dict and set(value)==keys
                and value['schema']=='implementaudit.c02-configured-owner-decision.v1'
                and value['issuer']==self.configured['issuer'] and value['role']=='CONTINUITY_ADJUDICATION_OWNER'
                and value['subject']==self.subject and value['revoked'] is False
                and value['qualification']=='CONTROLLED_NONPROTECTED_FAULT_INJECTION', 'C02_SCOPED_ISSUER_DECISION_UNAVAILABLE')
        # PinnedFile.verify checks the exact file and ancestor identity on every
        # read, including aliases, link count, change time and Windows reparse.
        descriptor = self._held.native.fd if self._held.native is not None else self._held.fd
        physical = os.fstat(descriptor)
        self._held.verify()
        return raw,(physical.st_dev,physical.st_ino),value

    def cancel_now(self):
        self._withdrawn.set()

    def close(self):
        self.cancel_now()
        self._held.close()

    def verify(self):
        require(not self._withdrawn.is_set(), 'C02_ISSUER_WITHDRAWN')
        raw,identity,_ = self._read()
        require(raw==self._raw and identity==self._identity and not self._withdrawn.is_set(), 'C02_ISSUER_REVISION_CHANGED')

    def checkpoint(self):
        self.verify()
        return hashlib.sha256(self._raw).hexdigest(), self._identity

    def grant(self, request):
        self.verify()
        require(request['decision_id']==self.decision['decision_id']
                and request['source_cutoff']==self.decision['source_cutoff']
                and request['expected_old']==self.decision['expected_old'], 'C02_ISSUER_EXACT_SUBJECT_CHANGED')
        key='conditional_fresh_grant' if request['effect']=='C02_FRESH_TRANSITION' else 'append_grant'
        result=_c02_json.loads(_c02_json.dumps(self.decision[key]))
        require(type(result) is dict, 'C02_EFFECT_NOT_GRANTED')
        if key=='conditional_fresh_grant':
            require(result.get('scope',{}).get('correction_record_oid')=='$OBSERVED_EXACT_APPEND'
                    and request.get('correction_record_oid'), 'C02_CONDITIONAL_APPEND_NOT_BOUND')
            result['scope']['correction_record_oid']=request['correction_record_oid']
        self.verify()
        return result


@_c02_contextlib.contextmanager
def selected_c02_materializer_session_v1(runtime, context, source):
    selected=runtime[0]
    require(OWNED_STDIO_SELECTION_PIN is not None and selected==_np_selection()
            and selected.get('profile_id') in {OWNED_STDIO_PROFILE, FRESH_CANARY_PROFILE}
            and type(source) is OwnedStdioC02CensusV1 and source.selected is selected
            and source._production_binding is _C02_SOURCE_BINDING_SEAL_V1
            and source.context is context and _C02_SELECTED_SESSION_V1.get() is None,
            'C02_SELECTED_SOURCE_SESSION_UNAVAILABLE')
    source.verify()
    subject={key:context[key] for key in ('controller','claim_id','run_root_identity')}
    issuer=ConfiguredC02IssuerV1(selected.get('c02_adjudication'),subject,claim_owner=source.owner)
    try:
        require(issuer.decision['source_cutoff']==source.source_cutoff
                and issuer.decision['expected_old']==source.expected_old, 'C02_ISSUER_SOURCE_CUTOFF_CHANGED')
        value=(context,source,issuer)
        token=_C02_SELECTED_SESSION_V1.set(value)
        try:
            yield value
            source.verify(); issuer.verify()
        except BaseException:
            source.cancel_now(); raise
        finally:
            _C02_SELECTED_SESSION_V1.reset(token)
    finally:
        issuer.close()  # The enclosing interval owns successful source disposal.


def get_selected_c02_materializer_v1(context, request):
    value=_C02_SELECTED_SESSION_V1.get()
    require(OWNED_STDIO_SELECTION_PIN is not None and value is not None and value[0] is context,
            'C02_SOURCE_AND_ACTUAL_ISSUER_NOT_SELECTED')
    _,source,issuer=value
    source.verify(); issuer.verify()
    selected={key:context[key] for key in ('controller','claim_id','run_root_identity')}
    selected.update(repo=str(context['repo']),**{key:issuer.configured[key] for key in
        ('census_owner','issuer','source_contract_locator','owner_decision_locator')})
    return selected,source,issuer


@_c02_contextlib.contextmanager
def acquire_selected_c02_interval_v1(runtime, claim_owner, context, ledger, native_process, code_pins):
    import subprocess
    import os
    selected=runtime[0]
    require(OWNED_STDIO_SELECTION_PIN is not None and selected==_np_selection()
            and type(ledger) is (FreshCanaryQuiescenceV1 if selected['profile_id'] == FRESH_CANARY_PROFILE else OwnedStdioQuiescenceV1)
            and ledger.native_process is native_process
            and type(native_process) is subprocess.Popen and native_process.poll() is None
            and native_process.stdin is not None and native_process.stdout is not None
            and native_process.args==[selected['native_executable']['path'],'app-server','--listen','stdio://'],
            'C02_ACTUAL_SELECTED_OWNED_STDIO_REQUIRED')
    key=str(Path('implementaudit/scripts/compaction-audit-pending.py'))
    require(key in code_pins, 'C02_EXISTING_SCANNER_CODE_PIN_REQUIRED')
    path=HERE/'compaction-audit-pending.py'
    pending=_np_module({'path':str(path),'bytes':path.stat().st_size,'sha256':code_pins[key]},
                       'compaction-audit-pending.py',runtime[1])
    with _as_provider_guard_v1(runtime):
        if selected['profile_id'] == FRESH_CANARY_PROFILE:
            _fresh_canary_live_claim_join_v1(runtime, claim_owner, context, ledger, native_process)
        else:
            episode=_np_episode(runtime)
            require(episode['host_and_scope']['host_session_id']==selected['root_thread_id'], 'C02_R0033_EPISODE_SCOPE')
        source=OwnedStdioC02CensusV1(selected,claim_owner,context,ledger)
        def physical_revision():
            value=os.stat(selected['root_source'])
            return value.st_dev,value.st_ino,value.st_size,value.st_mtime_ns,value.st_ctime_ns
        before=physical_revision()
        scanned=pending.scan_source(Path(selected['root_source']),require_c02_terminal=True)
        require(physical_revision()==before, 'C02_SOURCE_CHANGED_DURING_FULL_SCAN')
        source.arm(scanned)
        def check_source():
            require(native_process.poll() is None, 'C02_NATIVE_OWNER_EXITED')
            require(physical_revision()==before, 'C02_ORIGINAL_SOURCE_ADVANCED')
        source._source_check=check_source
        source._production_binding=_C02_SOURCE_BINDING_SEAL_V1
        try:
            source.verify()
            yield source
            source.verify()
        finally:
            source.cancel_now()


class OwnedStdioC02HooksV1:
    def __init__(self, runtime, claim_owner, context, invalidation_token, decision, *, source_owner_module):
        require(OWNED_STDIO_SELECTION_PIN is not None
                and runtime[0]['profile_id'] == OWNED_STDIO_PROFILE,
                'C02_OWNED_STDIO_PROFILE_NOT_ADMITTED')
        self.runtime, self.owner, self.context = runtime, claim_owner, context
        self.invalidation_token, self.decision = invalidation_token, decision
        self.source_owner_module = source_owner_module
        self._held = None
        self._operation = None

    def __enter__(self):
        import contextlib
        require(self._held is None, 'C02_OWNED_OPERATION_REPLAY')
        held = contextlib.ExitStack()
        try:
            held.enter_context(_as_provider_guard_v1(self.runtime))
            operation = held.enter_context(self.owner.c02_owned_operation_v1(
                self.context, self.invalidation_token, self.decision,
                _selected_source_owner=self.source_owner_module))
        except BaseException:
            held.close()
            raise
        self._held, self._operation = held, operation
        return self

    def __exit__(self, kind, value, traceback):
        held, self._held = self._held, None
        if held is None:return False
        try:
            return held.__exit__(kind, value, traceback)
        finally:
            self._operation = None

    def _active(self):
        require(self._operation is not None, 'C02_OWNED_OPERATION_NOT_ACTIVE')
        return self._operation

    def before_context_request(self, method):
        self._active().before_context_request(method)

    def cancel_now(self):
        self._active().cancel_now()

    def after_native_record(self):
        self._active().after_native_record()

    def disconnect(self):
        self._active().disconnect()

    def issuer_withdrawn(self):
        self._active().issuer_withdrawn()

    def append(self):
        self._active().verify()
        self.owner.materialize_c02_owner_revisions_v1(
            self.context, self.invalidation_token, self.decision)
        prepared = self.owner.prepare_c02_correction_v1(
            self.context, self.invalidation_token, self.decision)
        result = self.owner.publish_c02_correction_v1(self.context, prepared)
        self._active().source.observe_adjudication(result['record_oid'])
        self._active().verify()
        return result

    def apply_conditional_successor(self, correction_record_oid):
        self._active().verify()
        self.owner.materialize_c02_owner_revisions_v1(self.context, self.invalidation_token,
            self.decision, correction_record_oid=correction_record_oid)
        result = self.owner.run_c02_correction_v1(self.context, correction_record_oid)
        self._active().verify()
        return result


def notify_owned_c02_and_rotation_v1(reservations, method, *arguments):
    if method not in {'before_context_request', 'after_native_record', 'disconnect'}:
        raise ValueError('unsupported existing owned-stdio hook')
    errors = []
    for reservation in reservations:
        try:
            reservation.cancel_now()
        except BaseException as exc:
            errors.append(exc)
    for reservation in reservations:
        try:
            getattr(reservation, method)(*arguments)
        except BaseException as exc:
            errors.append(exc)
    if errors:
        raise errors[0]


def owned_stdio_ingest_v1(ledger, reservations, message):
    errors=[]
    for reservation in reservations:
        try: reservation.cancel_now()
        except BaseException as exc: errors.append(exc)
    try: ledger.ingest(message)
    except BaseException as exc: errors.append(exc)
    for reservation in reservations:
        try: reservation.after_native_record()
        except BaseException as exc: errors.append(exc)
    if errors: raise errors[0]


def owned_stdio_before_send_v1(ledger, reservations, message):
    errors=[]
    for reservation in reservations:
        try: reservation.cancel_now()
        except BaseException as exc: errors.append(exc)
    try: ledger.before_send(message)
    except BaseException as exc: errors.append(exc)
    for reservation in reservations:
        try: reservation.before_context_request(message.get('method'))
        except BaseException as exc: errors.append(exc)
    if errors: raise errors[0]


def owned_stdio_disconnect_v1(ledger, reservations):
    errors=[]
    for reservation in reservations:
        try: reservation.cancel_now()
        except BaseException as exc: errors.append(exc)
    try: ledger.disconnect()
    except BaseException as exc: errors.append(exc)
    for reservation in reservations:
        try: reservation.disconnect()
        except BaseException as exc: errors.append(exc)
    if errors: raise errors[0]


def dg18_maintenance_effect_v1(claim_owner, context, method, *args, **operands):
    """Couple actual claim effects to CAP; a historical selector is no bypass.

    The fixed source/selection was already captured by CLAIM. This current
    owner must obtain positive CAP absence even for a historical profile;
    active holds retain their original source/profile/operation identity.
    """
    require(method in {'bind_selected_dg18_publication_v1',
        'spend_selected_dg18_rotation_once_v1', 'read_selected_dg18_rotation_hold_v1'},
        'DG18_UNKNOWN_CLAIM_EFFECT')
    selected = _np_selection()
    denial = 'refs/implementaudit/dg18-maintenance-denials/' + context['controller']
    custody = (None if claim_owner.read_ref(context['repo'], denial) is None
               else selected_custody_v1(selected))
    helpers = _np_module(selected['runtime_helpers']['bounded_source_owner.py'],
                         'bounded_source_owner.py', custody)
    source_owner = __import__('types').SimpleNamespace(**globals())
    pending = helpers.load_dg18_pending_owner_v1((selected, custody), claim_owner, source_owner)
    if custody is None:
        # The actual CLAIM lease excludes ARM while CAP proves absence under
        # its own lock. Missing CAP, an unlatched operation or an orphan denial
        # cannot establish absence; native custody is retained for held work.
        result = pending.read_selected_dg18_operation_profile_v1(claim_owner=claim_owner)
        require(result.get('status') == 'NO_DG18_MAINTENANCE_HOLD'
                and claim_owner.read_ref(context['repo'], denial) is None,
                'DG18_MAINTENANCE_ABSENCE_UNPROVED')
    else:
        result = getattr(pending, method)(*args, claim_owner=claim_owner,
            claim_source_sha256=claim_owner._CLAIM_LOAD_IDENTITY_V1[2], controller=context['controller'],
            claim_id=context['claim_id'], explicit_run_root=str(context['run_root']), **operands)
    require(_np_selection() == selected, 'DG18_CLAIM_SELECTION_CHANGED')
    if (method == 'spend_selected_dg18_rotation_once_v1'
            and result.get('status') == 'ALREADY_SPENT_READBACK_ONLY'):
        raise claim_owner.NativeClaimUncertain('DG18_ROTATION_PREVIOUS_SPEND_READBACK_ONLY')
    return result


def rotation_input_owner_selection_v1():
    if OWNED_STDIO_SELECTION_PIN is None:
        return None
    selected = _np_selection()
    owner = selected.get('rotation_input_owner')
    if owner is None:
        return None
    fields = {'repo', 'controller', 'claim_id', 'run_root_identity', 'issuer',
              'source_contract_sha256', 'owner_decision_locator'}
    require(type(owner) is dict and set(owner) == fields
            and all(type(value) is str and value for value in owner.values()),
            'ROTATION_INPUT_PRIVATE_OWNER_SHAPE')
    return dict(owner, source_owner=('codex-owned-stdio-window-v2' if selected['profile_id'] == WINDOW_PROFILE_V2 else 'codex-owned-stdio-canonical-episode-public-source-v1'),
                provider_selection_sha256=OWNED_STDIO_SELECTION_PIN['sha256'],
                producer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


def prepare_rotation_input_v1(runtime, producer, owner, context):
    # Inert readiness only; never start a model/API turn.
    return owner.native_preparation_for_owned_stdio_v1(runtime,producer,context,__file__)


def prepare_owned_rotation_observation_v1(runtime, producer, owner, context):
    require(OWNED_STDIO_SELECTION_PIN is not None and runtime[0] == _np_selection()
            and producer.source_owner.__dict__ is globals(),
            'ROTATION_REQUIRES_SELECTED_PRODUCER')
    return owner.native_preparation_for_owned_stdio_v1(runtime, producer, context, __file__,
                                                       owned_observation=True)


def _prepared_rotation_producer_v1(runtime, producer, owner, preparation):
    require(OWNED_STDIO_SELECTION_PIN is not None and runtime[0] == _np_selection()
            and type(preparation) is owner.NativeInputPreparationV1 and preparation._owned_observation
            and preparation._producer is producer and producer.claim is owner
            and producer.loop._live_producer is producer
            and producer.source_owner.__dict__ is globals()
            and owner._native_preparation_producer_v1(preparation.context) is preparation
            and preparation.request is not None and preparation.accepted_at is not None,
            'ROTATION_REQUIRES_SELECTED_PRODUCER_AND_ACCEPTED_REQUEST')
    preparation._check()
    return producer.loop


def read_prepared_dg18_health_completion_v1(runtime, producer, claim_owner, preparation):
    _prepared_rotation_producer_v1(runtime, producer, claim_owner, preparation)
    return runtime[3].read_dg18_health_completion_v1(
        runtime, producer, _EXECUTING_OWNED_STDIO_SOURCE)


def arm_prepared_rotation_input_v1(runtime, producer, owner, preparation, binding):
    loop = _prepared_rotation_producer_v1(runtime, producer, owner, preparation)
    require(runtime[0]['profile_id'] != WINDOW_PROFILE_V2, 'WINDOW_NEXT_TURN_REQUIRED')
    request = preparation.request
    require(type(binding) is dict and binding.get('thread_id') == runtime[0]['root_thread_id']
            and all(binding.get(key) == request[key] for key in ('subject', 'source_bytes', 'source_tokens')),
            'ROTATION_OBSERVATION_BINDING_DIFFERS_FROM_PREPARED_REQUEST')
    native = owner.projection_helper().native_inputs_module_v1()
    state = native.NativeInputState(binding)
    loop.arm_rotation_observation_v1(state)
    return state


def window_payload_v2(native, state, grant):
    """Read under the existing reservation lock. No owner selection or grant issuance."""
    require(type(state) is native.WindowStateV2, 'WRONG_WINDOW_STATE')
    if type(grant) is not dict or not {'not_before_unix_ms','expires_at_unix_ms'} <= set(grant):
        raise native.NativeInputError('INVALID_WINDOW_GRANT_INTERVAL')
    with state._signal_lock:
        b = state._binding
        state._verify(b['subject'], b['source_bytes'], b['source_tokens'])
        observation = native._RotationInputLease(state).observation
        native.recheck_window_v2(state, observation, grant['not_before_unix_ms'], grant['expires_at_unix_ms'])
    import copy
    payload = {k:v for k,v in observation.items() if k not in state._binding}
    payload['binding'] = copy.deepcopy(state._binding)
    payload['observed_monotonic_ns'] = payload.pop('first_mono_ns')
    return payload


def _canonical_episode_sha256_v1(episode):
    """Translate the canonical owner's tagged digest for existing raw SHA256 fields."""
    value = episode.get('binding_digest') if type(episode) is dict else None
    require(type(value) is str and re.fullmatch('sha256:[0-9a-f]{64}', value) is not None,
            'CANONICAL_EPISODE_DIGEST_REQUIRED')
    return value[7:]


def arm_next_prepared_rotation_input_v1(runtime, producer, owner, preparation, params, nomination=None):
    """Arm observation only. The separately authorized sender owns the actual request."""
    loop = _prepared_rotation_producer_v1(runtime, producer, owner, preparation)
    request = preparation.request
    if runtime[0]['profile_id'] == WINDOW_PROFILE_V2:
        require(nomination is None, 'WINDOW_CALLER_NOMINATION_FORBIDDEN')
        with preparation._lock:
            try:
                episode = _np_episode(runtime)
                nomination = owner._issue_prepared_window_v2(preparation, _canonical_episode_sha256_v1(episode))
                require(episode == _np_episode(runtime), 'WINDOW_EPISODE_CHANGED_DURING_ISSUANCE')
            except BaseException:
                preparation.cancel_now()
                raise
    require(type(nomination) is dict and 'turn_id' not in nomination
            and nomination.get('thread_id') == runtime[0]['root_thread_id']
            and all(nomination.get(key) == request[key] for key in ('subject', 'source_bytes', 'source_tokens')),
            'ROTATION_OBSERVATION_BINDING_DIFFERS_FROM_PREPARED_REQUEST')
    native = owner.projection_helper().native_inputs_module_v1()
    # Validate the other binding fields before a send. Only the reader can
    # construct an observation with the actual turn ID.
    candidate = dict(nomination, turn_id='pending-validation-only')
    if runtime[0]['profile_id'] == WINDOW_PROFILE_V2:
        activation = owner._held_window_activation_v2(preparation.context, preparation.selected)
        owner._match_window_activation_v2(native, candidate, activation)
        require(params.get('model') == candidate['host']['model'], 'WINDOW_EXPLICIT_MODEL_REQUIRED')
        with loop._state_lock, loop.ledger._lock:
            loop.verify_selected_window_v2(params, candidate, runtime[0]['root_source'], owner.canonical)
            return loop.arm_next_rotation_observation_v1(params, nomination, native.WindowStateV2)
    else:
        native._validate_binding(candidate)
        state_type = native.NativeInputState
    loop.arm_next_rotation_observation_v1(params, nomination, state_type)


@_c02_contextlib.contextmanager
def publish_prepared_rotation_input_v1(runtime, producer, owner, preparation, state, grant=None):
    loop = _prepared_rotation_producer_v1(runtime, producer, owner, preparation)
    if runtime[0]['profile_id'] == WINDOW_PROFILE_V2:
        require(grant is None and preparation._window_issued is not None, 'WINDOW_CALLER_GRANT_FORBIDDEN')
        grant = owner.decode_json(preparation._window_issued)
    fence = loop.rotation_observation_fence_v1(state)
    reservation = OwnedStdioRotationReservationV1(runtime, state, producer.process,
                                                   owner, preparation.context, grant)
    try:
        loop.bind_rotation_reservation_v1(state, fence, reservation)
        reservation.publish_ready()
        yield reservation
    finally:
        try:
            reservation.finish()
        finally:
            loop.release_rotation_reservation_v1(reservation)


@_c02_contextlib.contextmanager
def publish_prepared_dg18_rotation_input_v1(runtime, producer, claim_owner, preparation, state, *, deadline):
    _prepared_rotation_producer_v1(runtime, producer, claim_owner, preparation)
    gate = producer._dg18_gate
    require(gate is not None, 'DG18_READY_REQUIRES_INSTALLED_HEALTH_GATE')
    gate.verify_interval_v1()
    # Keep the original publisher/reservation alive after releasing HSB. The
    # same installed CAP instance owns the lock and the health readback cell.
    with _c02_contextlib.ExitStack() as publication:
        with gate.pending.hold_selected_dg18_health_request_v1(deadline=deadline):
            reservation = publication.enter_context(publish_prepared_rotation_input_v1(
                runtime, producer, claim_owner, preparation, state))
            gate.pending.record_selected_dg18_health_proved_v1(runtime, producer,
                _EXECUTING_OWNED_STDIO_SOURCE, claim_owner, preparation, deadline=deadline)
        yield reservation


class OwnedStdioRotationReservationV1:
    def __init__(self, runtime, native_state, native_process, claim_owner, claim_context, grant):
        import os
        import secrets
        import subprocess
        import threading
        selected = runtime[0]
        require(OWNED_STDIO_SELECTION_PIN is not None and selected['profile_id'] in OWNED_PROFILES,
                'ROTATION_SOURCE_PROFILE_NOT_ADMITTED')
        require(type(native_process) is subprocess.Popen and native_process.poll() is None
                and native_process.stdin is not None and native_process.stdout is not None,
                'ROTATION_REQUIRES_EXISTING_OWNER_STDIO_HANDLES')
        require(native_process.args == owned_stdio_launch_argv_v1(selected),
                'ROTATION_REQUIRES_EXACT_OWNED_STDIO_LAUNCH_WITHOUT_SECOND_TRANSPORT')
        episode = _np_episode(runtime)
        require(episode['host_and_scope']['host_session_id'] == native_state._binding['thread_id'],
                'ROTATION_NATIVE_EPISODE_DOES_NOT_MATCH_H0')
        episode_sha256 = _canonical_episode_sha256_v1(episode)
        policy = claim_owner._native_selection_v1(claim_context)
        require(policy['provider_selection_sha256'] == OWNED_STDIO_SELECTION_PIN['sha256']
                and grant.get('episode_binding_sha256') == episode_sha256
                and policy['producer_sha256'] == hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'ROTATION_SOURCE_CODE_PROFILE_OR_ISSUER_EPISODE_DIFFERS')
        native = claim_owner.projection_helper().native_inputs_module_v1()
        r2 = selected['profile_id'] == WINDOW_PROFILE_V2
        require(type(native_state) is (native.WindowStateV2 if r2 else native.NativeInputState),
                'ROTATION_NATIVE_STATE_SOURCE_DIFFERS')
        if r2:
            claim_owner._match_window_activation_v2(native, native_state._binding,
                claim_owner._held_window_activation_v2(claim_context, policy))
            require(claim_owner._native_preparation_producer_v1(claim_context) is not None,
                    'WINDOW_PREPARATION_REQUIRED')
        reservation_id, signal = claim_owner.native_rotation_parts_v1(claim_context,native_state,grant)
        try:
            with native_state._signal_lock:
                native_state._verify(native_state._binding['subject'], native_state._binding['source_bytes'],
                                     native_state._binding['source_tokens'])
                snapshot = {'schema': 'implementaudit.native-rotation-source.v3', 'phase': 'READY',
                    'binding': native_state._binding, 'exact_usage': native_state._snapshot,
                    'reported_window': native_state._reported_window,
                    'cutoff_revision': native_state._revision,
                    'observed_monotonic_ns': native_state._received_monotonic_ns,
                    'reservation_id': reservation_id,
                    'producer_process': claim_owner.native_process_identity_v1(os.getpid()),
                    'host_process': claim_owner.native_process_identity_v1(native_process.pid),
                    'cancellation': signal.descriptor, 'episode_binding_sha256': episode_sha256,
                    **{key: policy[key] for key in ('source_owner', 'source_contract_sha256', 'provider_selection_sha256')}}
                if r2:
                    snapshot.update(window_payload_v2(native, native_state, grant))
            snapshot = claim_owner.bind_native_preparation_v1(claim_context,snapshot)
            claim_owner._validate_native_revision_v1(claim_context, snapshot, grant, native)
        except BaseException:
            signal.signal()
            signal.close()  # No READY publication was attempted by this constructor.
            raise
        self.owner, self.context, self.native = claim_owner, claim_context, native
        self.host_process, self.native_state, self.signal = native_process, native_state, signal
        self.runtime, self.episode_binding = runtime, episode['binding_digest']
        self.snapshot = claim_owner.decode_json(claim_owner.canonical(snapshot))
        self.grant = claim_owner.decode_json(claim_owner.canonical(grant))
        self.refs = claim_owner.native_input_revision_refs_v1(claim_context)
        self._lock = threading.RLock()  # Materialization/cleanup only, NEVER ingress cancellation.
        self._published = self._ready_attempted = self._closed = False
        self._terminal_error = None
        self.ready_outcome = 'NOT_ATTEMPTED'

    def _cancel_first(self):
        try:
            self.signal.signal()
        except BaseException as exc:
            self._terminal_error = self._terminal_error or exc
            self.host_process.terminate()
            raise

    def _raise_poisoned(self):
        if self._terminal_error is not None:
            raise self._terminal_error

    def cancel_now(self):
        self._cancel_first()

    def _poison(self, error):
        self._cancel_first()
        self._terminal_error = self._terminal_error or error
        if self._ready_attempted or self._published:
            self.host_process.terminate()

    def _check_source(self):
        self.signal.check()
        require(_np_episode(self.runtime)['binding_digest'] == self.episode_binding,
                'ROTATION_CANONICAL_EPISODE_CHANGED')
        self.owner._validate_native_revision_v1(self.context, self.snapshot, self.grant, self.native)
        with self.native_state._signal_lock:
            self.native_state._verify(self.snapshot['binding']['subject'],
                self.snapshot['binding']['source_bytes'], self.snapshot['binding']['source_tokens'])
            require(self.native_state._revision == self.snapshot['cutoff_revision'], 'ROTATION_NATIVE_STREAM_ADVANCED')
        self.signal.check()

    def publish_ready(self):
        owner = self.owner
        with owner._CUSTODY.git_scope(self.context['repo'], owner.fixed_git(), owner.git_environment()):
            return self._publish_ready_with_custody()

    def _publish_ready_with_custody(self):
        with self._lock:
            self._raise_poisoned()
            require(not self._published and not self._closed and not self._ready_attempted, 'ROTATION_RESERVATION_REPLAY')
            owner, context = self.owner, self.context
            try:
                self._check_source()
                previous = owner.read_refs(context['repo'], self.refs.values())
                if owner.native_preparation_prior_v1(context,previous): pass
                elif previous[self.refs['source']] is not None:
                    old = owner.decode_json(owner.read_blob(context['repo'], previous[self.refs['source']]))
                    prior_resolved = (old.get('phase') == 'CLOSED'
                        and old.get('resolution', {}).get('status') == 'EXACT_CANONICAL_JOIN_VERIFIED')
                    require(old.get('phase') in {'REVOKED', 'CLOSED'}
                            and ('transaction_id' not in old or prior_resolved)
                            and old.get('exact_usage', {}).get('response_id') != self.snapshot['exact_usage']['response_id'],
                            'ROTATION_PRIOR_CONSUMPTION_REQUIRES_RECONCILIATION')
                predecessor = owner.resolve_predecessor(context)
                require(owner.projection_helper()._native_subject(predecessor) == self.snapshot['binding']['subject'],
                        'ROTATION_SOURCE_PREDECESSOR_CHANGED')
                plan = owner.prepare_native_source_update_v1(context, self.snapshot, self.grant,
                    expected_source_oid=previous[self.refs['source']], expected_grant_oid=previous[self.refs['grant']])
                source_oid = owner.write_blob(context, plan['source_bytes'])
                grant_oid = owner.write_blob(context, plan['grant_bytes'])
                updates = owner.retention_updates(context, [source_oid, grant_oid, *previous.values()])
                updates.update(plan['updates'])
                self.signal.check()
                self._ready_attempted = True
                self.ready_outcome = 'MAY_HAVE_PUBLISHED'  # BEFORE any READY CAS.
                owner.update_refs(context, updates, owner.predecessor_guards(context, predecessor))
                self._published = True
                self.ready_outcome = 'EXACT_READY_READBACK'
                self._check_source()
            except BaseException as exc:
                self._poison(exc)
                try:
                    self._revoke('READY attempt refused or outcome uncertain')
                except BaseException:
                    pass  # Original failure plus sticky cancellation/containment survive.
                raise

    def _revoke(self, reason):
        owner = self.owner
        with owner._CUSTODY.git_scope(self.context['repo'], owner.fixed_git(), owner.git_environment()):
            return self._revoke_with_custody(reason)

    def _revoke_with_custody(self, reason):
        with self._lock:
            if self._closed:
                return
            if not (self._ready_attempted or self._published):
                self._closed = True
                return
            owner, context = self.owner, self.context
            source_oid = owner.read_ref(context['repo'], self.refs['source'])
            if source_oid is None:
                self._closed = True  # Exact absence, not a successful READY claim.
                return
            current = owner.decode_json(owner.read_blob(context['repo'], source_oid))
            require(current.get('reservation_id') == self.snapshot['reservation_id'], 'ROTATION_RESERVATION_REPLACED')
            if current.get('phase') in {'REVOKED', 'CLOSED'}:
                self._closed = True
                return
            require(current.get('phase') in {'READY', 'CLAIMED'}, 'ROTATION_SOURCE_PHASE_UNKNOWN')
            ended = dict(current, phase='REVOKED', terminal_reason=str(reason)[:256])
            oid = owner.write_blob(context, owner.canonical(ended))
            updates = owner.retention_updates(context, [oid, source_oid])
            updates[self.refs['source']] = (oid, source_oid)
            owner.update_refs(context, updates, {})
            self._closed = True

    def _cleanup_after_signal(self, reason):
        try:
            self._revoke(reason)
        except BaseException as exc:
            self._poison(exc)
            raise
        self._raise_poisoned()  # A later successful cleanup never clears UNKNOWN.

    def before_context_request(self, method):
        self._cancel_first()
        self._cleanup_after_signal('before context request: ' + str(method))

    def after_native_record(self):
        self._cancel_first()
        self._cleanup_after_signal('native stream advanced after cutoff')

    def disconnect(self):
        self._cancel_first()
        self._cleanup_after_signal('native connection closed or uncertain')

    def before_grant_withdrawal(self):
        self._cancel_first()
        self._cleanup_after_signal('before independent issuer withdrawal')

    def finish(self):
        self._cancel_first()
        self._cleanup_after_signal('owner finished; explicit effect reconciliation required')


if __name__ == '__main__':
    import json
    import sys
    try:
        require(sys.argv[1:] in (['--ordinary-receiver'], ['--ordinary-execute']), 'ORDINARY_RECEIVER_ARGUMENTS')
        value = ordinary_receiver_check_v1() if sys.argv[1] == '--ordinary-receiver' else execute_ordinary_receiver_v1()
        sys.stdout.write(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False) + '\n')
    except (Exception, SystemExit) as error:
        sys.stderr.write(json.dumps({'schema': 'implementaudit.ordinary-receiver-refusal.v1', 'reason': str(error)}) + '\n')
        raise SystemExit(2)


# This additive profile admits only controlled, newly-created Linux subjects.
# It never admits a native audit-state result, real provider usage, or Windows
# kernel accounting. Historical 0.153.4 profiles and their rules stay intact.
def validate_fresh_canary_selection_v1(selected):
    required = {'schema','profile_id','root_thread_id','root_agent_path','root_source',
        'session_root','cwd','cli_version','native_version','native_executable','codex_home',
        'runtime_helpers','episode_owner','pending_owner','producer_capture_pin',
        'capture_producer_pin','tool_evidence_contract','c02_adjudication'}
    require(type(selected) is dict and set(selected) in (required, required | {'fresh_rotation_issuer'}) and
        selected['schema'] == 'implementaudit.codex-fresh-canary-provider-selection.v1' and
        selected['profile_id'] == FRESH_CANARY_PROFILE and
        selected['cli_version'] == '0.166.0' and selected['native_version'] == 'codex-cli 0.166.0' and
        selected['root_agent_path'] == '/root' and
        selected['tool_evidence_contract'] == 'REAL_NATIVE_TRANSPORT_EMULATED_RESPONSES_NO_RESULT_AUTHORITY_V1' and
        set(selected['runtime_helpers']) == {'bounded_native_reader.py','bounded_source_owner.py','bounded_file_custody.py'},
        'FRESH_CANARY_SELECTION_SHAPE')
    require(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', selected['root_thread_id']) is not None,
        'FRESH_CANARY_THREAD_ID')
    for key in ('root_source','session_root','cwd','codex_home'):
        path = Path(selected[key])
        require(path.is_absolute() and path.resolve(strict=True) == path, 'FRESH_CANARY_PATH_ALIAS')
    require(Path(selected['session_root']) == Path(selected['codex_home'])/'sessions' and
        Path(selected['root_source']).is_relative_to(Path(selected['session_root'])) and
        Path(selected['root_source']).name.endswith('-'+selected['root_thread_id']+'.jsonl'), 'FRESH_CANARY_SOURCE_NAMESPACE')
    require(selected['native_executable'].get('sha256') == FRESH_CANARY_BINARY_SHA256,
        'FRESH_CANARY_REVIEWED_NATIVE_BINARY_REQUIRED')
    pending = selected['pending_owner']; episode = selected['episode_owner']; c02 = selected['c02_adjudication']
    require(type(pending) is dict and set(pending) == {'store','session_id','owner_id'} and
        Path(pending['store']).is_absolute() and pending['session_id'] == selected['root_thread_id'] and
        type(pending['owner_id']) is str and pending['owner_id'], 'FRESH_CANARY_PENDING_OWNER')
    require(type(episode) is dict and set(episode) == {'module_pin','repository','controller'} and
        episode['repository'] == selected['cwd'] and type(episode['controller']) is str and episode['controller'],
        'FRESH_CANARY_CLAIM_SCOPE')
    require(type(c02) is dict and set(c02) == {'issuer','census_owner','decision_path','owner_decision_locator','source_contract_locator'} and
        all(type(v) is str and v for v in c02.values()) and Path(c02['decision_path']).is_absolute(), 'FRESH_CANARY_C02_ROUTE')
    return selected


class FreshCanaryQuiescenceV1(OwnedStdioQuiescenceV1):
    """Closed current-native wire dialect; receives the actual owned pipe."""
    def __init__(self, existing_queue, *, selected_thread_id=None, native_process=None):
        super().__init__(existing_queue, selected_thread_id=selected_thread_id, native_process=native_process)
        self._hooks = {}
        self._early_mcp = []
        self._lifecycle = True
        self._lifecycle_validator = self._only_compaction
        self._usage = None
        self._rotation_records = []

    def after_record(self, message):
        with self._lock:
            super().after_record(message)
            if self._thread is not None and self._early_mcp:
                pending, self._early_mcp = self._early_mcp, []
                for notification in pending:
                    if notification['params']['threadId'] != self._thread:
                        self._deny('FRESH_CANARY_EARLY_MCP_SCOPE_MISMATCH')
                    self._notification(notification)

    def _only_compaction(self, ledger, item, completed, raw=False):
        if (raw or set(item) != {'type','id','startedAtMs','completedAtMs'} or item.get('type') != 'contextCompaction'
                or type(item['startedAtMs']) is not int or item['startedAtMs'] < 0
                or (completed and (type(item['completedAtMs']) is not int or item['completedAtMs'] < item['startedAtMs']))
                or (not completed and item['completedAtMs'] is not None)):
            self._deny('FRESH_CANARY_TOOL_OR_RESULT_AUTHORITY_NOT_ADMITTED')

    def _notification(self, message):
        import copy
        def need(ok, reason='FRESH_CANARY_UNKNOWN_WIRE_SHAPE'):
            if not ok: self._deny(reason)
        need(type(message) is dict and set(message) in ({'method','params'},{'method','params','emittedAtMs'}))
        need('emittedAtMs' not in message or type(message['emittedAtMs']) is int and 0 <= message['emittedAtMs'] < 2**63)
        method, p = message.get('method'), message.get('params')
        need(type(method) is str and type(p) is dict)
        if method == 'mcpServer/startupStatus/updated' and self._thread is None:
            need(sum(v in {'thread/start','thread/resume'} for v in self._pending.values()) == 1 and
                len(self._early_mcp) < 16 and type(p.get('threadId')) is str and
                re.fullmatch('[0-9a-f-]{36}',p['threadId']) is not None,
                'FRESH_CANARY_UNSOLICITED_EARLY_MCP')
            if self._early_mcp:
                need(p['threadId'] == self._early_mcp[0]['params']['threadId'], 'FRESH_CANARY_EARLY_MCP_SCOPE_MISMATCH')
            self._early_mcp.append(copy.deepcopy(message))
            return

        if method == 'deprecationNotice':
            need(p == {'summary':'Full-history hydration is deprecated for paginated threads; omit `includeTurns` or set it to `false`, then page with `thread/turns/list` and `thread/items/list`.','details':None})
            return
        if method == 'warning':
            need(set(p) == {'threadId','message'} and p['threadId'] == self._thread and
                p['message'] == 'Model metadata for `dg18-emulated-model` not found. Defaulting to fallback metadata; this can degrade performance and cause issues.')
            return
        if method in {'hook/started','hook/completed'}:
            need(set(p) == {'threadId','turnId','run'} and p['threadId'] == self._thread and p['turnId'] in self._turns)
            run = p['run']; keys = {'id','eventName','handlerType','executionMode','scope','sourcePath','source','displayOrder','status','statusMessage','startedAt','completedAt','durationMs','entries'}
            need(type(run) is dict and set(run) == keys and run['id'] == 'stop:1:/etc/codex/config.toml' and
                run['eventName'] == 'stop' and run['handlerType'] == 'mcpTool' and run['executionMode'] == 'sync' and
                run['scope'] == 'turn' and run['sourcePath'] == '/etc/codex/config.toml' and run['source'] == 'system' and
                run['displayOrder'] == 1 and run['statusMessage'] is None and type(run['startedAt']) is int)
            key = p['turnId'], run['id']
            if method == 'hook/started':
                need(key not in self._hooks and run['status'] == 'running' and run['completedAt'] is None and
                    run['durationMs'] is None and run['entries'] == [])
                self._hooks[key] = run['startedAt']
            else:
                need(self._hooks.get(key) == run['startedAt'] and run['status'] == 'completed' and
                    type(run['completedAt']) is int and run['completedAt'] >= run['startedAt'] and
                    type(run['durationMs']) is int and run['durationMs'] >= 0 and
                    run['entries'] == [{'kind':'warning','text':'DG17_LOCAL_MCP_CANARY_ACK'}])
                del self._hooks[key]
            return
        if method == 'thread/readState/changed':
            need(set(p) == {'threadId','readState'} and p['threadId'] == self._thread)
            state = p['readState']
            need(type(state) is dict and set(state) == {'firstUnread','revision'} and
                type(state['revision']) is str and re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', state['revision']))
            unread = state['firstUnread']
            need(type(unread) is dict and set(unread) == {'type','turnId'} and unread['type'] == 'turn' and
                unread['turnId'] in self._turns | self._completed)
            return
        normalized = copy.deepcopy(message)
        if method == 'rawResponseItem/completed':
            item = normalized['params'].get('item')
            need(type(item) is dict)
            if 'status' in item:
                need(item.get('type') == 'message' and item.get('role') == 'assistant' and
                    item['status'] == 'completed', 'FRESH_CANARY_RAW_ITEM_STATUS')
                item.pop('status')
        if method == 'account/rateLimits/updated':
            limits = normalized['params'].get('rateLimits')
            need(type(limits) is dict and limits.get('normalModelSlug') is None)
            limits.pop('normalModelSlug',None)
        if method in {'turn/started','turn/completed'}:
            turn = normalized['params'].get('turn')
            need(type(turn) is dict and turn.get('rootTurnId') == turn.get('id'))
            turn.pop('rootTurnId')
            if method == 'turn/completed': need(not self._hooks, 'FRESH_CANARY_PENDING_HOOK')
        super()._notification(normalized)
        if method == 'thread/tokenUsage/updated':
            self._usage = copy.deepcopy(p)
        if method in {'rawResponse/completed','thread/tokenUsage/updated','turn/completed'}:
            import time
            self._rotation_records.append({'message':copy.deepcopy(message),
                'received_at_unix_ms':time.time_ns()//1000000,
                'received_monotonic_ns':time.monotonic_ns(),'stream_revision':self._revision})
            if len(self._rotation_records) > 64:
                self._rotation_records = self._rotation_records[-64:]


    def acquire(self, *reservations):
        with self._lock:
            if self._hooks: raise QuiescenceRefusal('FRESH_CANARY_PENDING_HOOK')
            return super().acquire(*reservations)


@_c02_contextlib.contextmanager
def _fresh_canary_provider_guard_v1(runtime):
    selected, custody, protocol, helpers, _ = runtime
    import json
    with _c02_contextlib.ExitStack() as held:
        binary = selected['native_executable']
        held.enter_context(custody.held_file(binary['path'], allow_append=False))
        held.enter_context(custody.held_file(selected['producer_capture_pin']['path'], allow_append=False))
        observed = protocol.file_pin(Path(binary['path']))
        require(observed['sha256'] == FRESH_CANARY_BINARY_SHA256 == binary['sha256'] and
            observed['bytes'] == binary['bytes'], 'FRESH_CANARY_NATIVE_BINARY_CHANGED')
        raw = _np_read_pin(selected['producer_capture_pin'], 512*1024, custody)
        producer = _np_read_pin(selected['capture_producer_pin'], 512*1024, custody)
        capture = json.loads(raw)
        require(set(capture) == {'schema','thread_id','native_version','native_executable_sha256','pid','proc_start_ticks',
                'argv','cwd','codex_home','source','capture_script_sha256','usage_origin','authority_ceiling','proc_host_pid'} and
            capture['schema'] == 'implementaudit.fresh-native-live-canary-capture.v1' and
            capture['thread_id'] == selected['root_thread_id'] and capture['native_version'] == selected['native_version'] and
            capture['native_executable_sha256'] == FRESH_CANARY_BINARY_SHA256 and capture['argv'] ==
                [binary['path'],'app-server','--listen','stdio://'] and
            capture['cwd'] == selected['cwd'] and capture['codex_home'] == selected['codex_home'] and
            capture['capture_script_sha256'] == hashlib.sha256(producer).hexdigest() and
            capture['usage_origin'] == 'DETERMINISTIC_LOCAL_RESPONSES_EMULATION' and capture['authority_ceiling'] == 'NONE',
            'FRESH_CANARY_CAPTURE_DESCRIPTOR')
        frozen = capture['source']
        require(set(frozen) == {'path','bytes','sha256','physical'} and frozen['path'] == selected['root_source'],
            'FRESH_CANARY_CAPTURE_SOURCE')
        with custody.held_file(frozen['path']):
            physical = Path(frozen['path']).stat()
            require({'device':physical.st_dev,'inode':physical.st_ino} == frozen['physical'], 'FRESH_CANARY_SOURCE_PHYSICAL')
            context = {'parent':{'path':frozen['path'],'physical':frozen['physical'],'metadata':{'bytes':1}}}
            prefix = sealed_prefix(helpers._observation_owner, context, 'parent', frozen['bytes'])
            require(prefix['prefix_sha256'] == frozen['sha256'], 'FRESH_CANARY_CAPTURE_PREFIX')
            yield capture
            require(protocol.file_pin(Path(binary['path'])) == observed and
                _np_read_pin(selected['producer_capture_pin'],512*1024,custody) == raw and
                sealed_prefix(helpers._observation_owner,context,'parent',frozen['bytes']) == prefix,
                'FRESH_CANARY_PROVIDER_ADVANCED')


def _fresh_canary_live_claim_join_v1(runtime, claim_owner, context, ledger, process, *, allow_legacy=False):
    import os, json
    selected = runtime[0]
    capture = json.loads(_np_read_pin(selected['producer_capture_pin'],512*1024,runtime[1]))
    require(type(ledger) is FreshCanaryQuiescenceV1 and ledger.native_process is process and
        process.pid == capture['pid'] and process.poll() is None and ledger._thread == selected['root_thread_id'],
        'FRESH_CANARY_ACTUAL_PROCESS_LEDGER_JOIN')
    observed_process = fresh_canary_process_identity_v1(process)
    require(observed_process['host_pid'] == capture['proc_host_pid'], 'FRESH_CANARY_PROCESS_NAMESPACE_CHANGED')
    proc = Path('/proc')/str(observed_process['host_pid'])
    require(os.name == 'posix' and (proc/'exe').resolve(strict=True) == Path(selected['native_executable']['path']) and
        (proc/'cwd').resolve(strict=True) == Path(selected['cwd']) and
        (proc/'cmdline').read_bytes().split(b'\0')[:-1] == [s.encode() for s in capture['argv']] and
        (proc/'stat').read_text().rsplit(')',1)[1].split()[19] == capture['proc_start_ticks'],
        'FRESH_CANARY_KERNEL_PROCESS_IDENTITY')
    env = dict(row.split(b'=',1) for row in (proc/'environ').read_bytes().split(b'\0') if b'=' in row)
    require(env.get(b'CODEX_HOME') == selected['codex_home'].encode() and env.get(b'HOME') == selected['codex_home'].encode(),
        'FRESH_CANARY_ISOLATED_PROCESS_HOME')
    require(Path(selected['episode_owner']['repository']) == context['repo'] and
        selected['episode_owner']['controller'] == context['controller'] and
        ledger._selected_thread_id in (None, selected['root_thread_id']), 'FRESH_CANARY_CURRENT_CLAIM_SCOPE')
    if allow_legacy:
        claim_owner.resolve_predecessor(context)
    else:
        claim_owner.require_current_generation_join_v1(context)
    receipt = ledger.acquire(); receipt.verify()
    return {'authority_ceiling':'NONE','thread_id':receipt.thread_id,'turn_id':receipt.turn_id,
        'pid':process.pid,'proc_start_ticks':capture['proc_start_ticks']}


def fresh_canary_process_identity_v1(process):
    """Resolve the actual kernel pidfd across the proc mount's PID namespace."""
    import os
    require(os.name == 'posix' and process.poll() is None and hasattr(os, 'pidfd_open'),
        'FRESH_CANARY_LINUX_LIVE_PROCESS_REQUIRED')
    # pidfd_open uses the caller namespace; fdinfo exposes the proc namespace.
    # No guessed PID and no enumeration of other processes is required.
    fd = os.pidfd_open(process.pid)
    try:
        info = dict(line.split(':',1) for line in (Path('/proc/self/fdinfo')/str(fd)).read_text().splitlines() if ':' in line)
        nspids = [int(v) for v in info['NSpid'].split()]
        host_pid = int(info['Pid'].strip())
        require(host_pid > 0 and nspids[0] == host_pid and nspids[-1] == process.pid,
            'FRESH_CANARY_PIDFD_NAMESPACE_MISMATCH')
        path = Path('/proc')/str(host_pid)
        own_status = dict(line.split(':',1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
        child_status = dict(line.split(':',1) for line in (path/'status').read_text().splitlines() if ':' in line)
        require(int(child_status['PPid']) == int(own_status['Pid']) and
            [int(v) for v in child_status['NSpid'].split()] == nspids and process.poll() is None,
            'FRESH_CANARY_ACTUAL_OWNED_CHILD_REQUIRED')
        return {'host_pid':host_pid,'pid':process.pid,
            'proc_start_ticks':(path/'stat').read_text().rsplit(')',1)[1].split()[19],
            'pid_namespace_chain':nspids,'pidfd_verified':True}
    finally:
        os.close(fd)


class FreshCanaryPosixCustodyV1:
    """Explicit Linux successor custody; no Windows deny-delete guarantee.

    Open every component relative to a retained no-follow directory fd. Check
    each lexical namespace binding again at release. Immutable leaves reject
    every observed stat revision; append leaves rely on the separately sealed
    prefix digest. This adapter is selected only by FRESH_CANARY_PROFILE.
    """
    @staticmethod
    def lexical_path(value):
        text = str(value)
        require(os.name == 'posix' and text.startswith('/') and not text.startswith('//') and
            os.path.normpath(text) == text and '\x00' not in text, 'FRESH_CANARY_POSIX_LEXICAL_PATH')
        return Path(text)

    @_c02_contextlib.contextmanager
    def _held(self, value, *, directory, allow_append, directory_entries_mutable=False):
        import stat
        path = self.lexical_path(value)
        require(path != Path('/'), 'FRESH_CANARY_POSIX_LEAF_REQUIRED')
        fds = []; records = []; stream = None
        flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
        def identity(info): return (info.st_dev,info.st_ino,info.st_mode,info.st_nlink)
        def revision(info): return identity(info)+(info.st_size,info.st_mtime_ns,info.st_ctime_ns)
        try:
            fds.append(os.open('/',flags|os.O_DIRECTORY))
            root_info = os.fstat(fds[0]); records.append((Path('/'),root_info,None))
            current = Path('/')
            for index,name in enumerate(path.parts[1:]):
                current = current/name
                is_directory = index < len(path.parts)-2 or directory
                parent = fds[-1]
                fd = os.open(name,flags|(os.O_DIRECTORY if is_directory else 0),dir_fd=parent)
                fds.append(fd); info = os.fstat(fd)
                require(stat.S_ISDIR(info.st_mode) if is_directory else
                    stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'FRESH_CANARY_POSIX_SOURCE_KIND')
                records.append((current,info,parent))
            before = records[-1][1]
            if directory: yield path
            else:
                stream = os.fdopen(os.dup(fds[-1]),'rb',buffering=0)
                yield stream
            after = os.fstat(fds[-1])
            require(identity(after) == identity(before), 'FRESH_CANARY_POSIX_HELD_IDENTITY')
            if directory and directory_entries_mutable:
                pass  # Explicit Git routing directory: authorized ref/lock entries may change.
            elif not allow_append:
                require(revision(after) == revision(before), 'FRESH_CANARY_POSIX_REVISION_CHANGED')
            else:
                require(after.st_size >= before.st_size, 'FRESH_CANARY_POSIX_SOURCE_TRUNCATED')
            for lexical,info,parent in records:
                now = os.lstat(lexical)
                require(identity(now) == identity(info), 'FRESH_CANARY_POSIX_PATH_CHANGED')
                if parent is not None:
                    linked = os.stat(lexical.name,dir_fd=parent,follow_symlinks=False)
                    require(identity(linked) == identity(info), 'FRESH_CANARY_POSIX_PARENT_LINK_CHANGED')
        finally:
            if stream is not None: stream.close()
            for fd in reversed(fds): os.close(fd)

    def held_file(self, value, *, allow_append=True):
        return self._held(value,directory=False,allow_append=allow_append)

    def held_directory(self, value):
        return self._held(value,directory=True,allow_append=False)

    def held_git_routing_directory(self, value):
        return self._held(value,directory=True,allow_append=False,directory_entries_mutable=True)

# A distinct, prospective single-operation canary. This is an in-process Linux
# source lease, not a Windows cross-process cancellation-handle qualification.
_FRESH_ROTATION_SESSION_V1 = _c02_contextvars.ContextVar('fresh_native_rotation_source', default=None)
_FRESH_ROTATION_SEAL_V1 = object()


class FreshCanaryRotationSourceV1:
    def __init__(self, runtime, claim_owner, context, ledger, process):
        import copy, time
        self.runtime, self.owner, self.context = runtime, claim_owner, context
        self.ledger, self.process = ledger, process
        self.cancelled = _c02_threading.Event()
        self._seal = None
        self.receipt = ledger.acquire(self)
        self.state = self.prepared = self.claimed = None
        self.expected = None
        self.held = _c02_contextlib.ExitStack()
        try:
            selected = runtime[0]
            configured = selected.get('fresh_rotation_issuer')
            require(type(configured) is dict and set(configured) == {'issuer','policy_pin','decision_path'},
                'FRESH_ROTATION_PROSPECTIVE_ISSUER_UNAVAILABLE')
            self.policy_file = self.held.enter_context(claim_owner.PinnedFile(Path(configured['policy_pin']['path'])))
            policy_raw = self.policy_file.read()
            require(len(policy_raw) == configured['policy_pin']['bytes'] and
                hashlib.sha256(policy_raw).hexdigest() == configured['policy_pin']['sha256'],
                'FRESH_ROTATION_PROSPECTIVE_POLICY_CHANGED')
            self.policy = _c02_json.loads(policy_raw)
            keys = {'schema','issuer','authority_ceiling','subject','source_bytes','source_tokens',
                'thread_id','host','budget_policy','tokenizer','semantic_contract_sha256'}
            require(type(self.policy) is dict and set(self.policy) == keys and
                self.policy['schema'] == 'implementaudit.fresh-native-rotation-issuer-policy.v1' and
                self.policy['issuer'] == configured['issuer'] and
                self.policy['authority_ceiling'] == 'ONE_FRESH_CANONICAL_ROTATION_INPUT_ONLY' and
                self.policy['thread_id'] == selected['root_thread_id'] == self.receipt.thread_id,
                'FRESH_ROTATION_PROSPECTIVE_POLICY_SCOPE')
            self.decision_file = self.held.enter_context(claim_owner.PinnedFile(Path(configured['decision_path'])))
            self.decision_raw = self.decision_file.read()
            self.decision = _c02_json.loads(self.decision_raw)
            rows = [copy.deepcopy(row) for row in ledger._rotation_records
                    if row['message']['params'].get('threadId') == self.receipt.thread_id and
                    (row['message']['params'].get('turnId') or row['message']['params'].get('turn',{}).get('id')) == self.receipt.turn_id]
            by_method = {}
            for row in rows: by_method.setdefault(row['message']['method'], []).append(row)
            require(set(by_method) == {'rawResponse/completed','thread/tokenUsage/updated','turn/completed'} and
                all(len(v) == 1 for v in by_method.values()), 'FRESH_ROTATION_ONE_ACTUAL_RAW_CUTOFF_REQUIRED')
            self.raw = by_method['rawResponse/completed'][0]
            self.window = by_method['thread/tokenUsage/updated'][0]
            self.completion = by_method['turn/completed'][0]
            require(self.raw['stream_revision'] < self.window['stream_revision'] < self.completion['stream_revision'] <= self.receipt.checkpoint(),
                'FRESH_ROTATION_WIRE_ORDER_CHANGED')
            expected_decision = {'schema':'implementaudit.fresh-native-rotation-issuer-decision.v1',
                'issuer':configured['issuer'],'policy_sha256':hashlib.sha256(policy_raw).hexdigest(),
                'subject':self.policy['subject'],'thread_id':self.receipt.thread_id,'turn_id':self.receipt.turn_id,
                'response_id':self.raw['message']['params']['responseId'],
                'raw_event_sha256':hashlib.sha256(claim_owner.canonical(self.raw['message'])).hexdigest(),
                'usage_origin':'DETERMINISTIC_LOCAL_RESPONSES_EMULATION',
                'authority_ceiling':'ONE_FRESH_CANONICAL_ROTATION_INPUT_ONLY'}
            require(self.decision == expected_decision, 'FRESH_ROTATION_ACTUAL_SOURCE_AND_ISSUER_DISAGREE')
            self.native = claim_owner.projection_helper().native_inputs_module_v1()
            self.binding = {key:copy.deepcopy(self.policy[key]) for key in
                ('issuer','semantic_contract_sha256','host','budget_policy','tokenizer','subject','source_bytes','source_tokens')}
            self.binding.update(grant_sha256=hashlib.sha256(self.decision_raw).hexdigest(),
                producer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                thread_id=self.receipt.thread_id, turn_id=self.receipt.turn_id)
            require(self.native.fresh_canary_binding_v1(self.binding), 'FRESH_ROTATION_EXPLICIT_POLICY_REQUIRED')
            self.native._validate_binding(self.binding)
            self.snapshot = self.native.parse_exact_usage_v1(self.raw['message'],self.receipt.thread_id,
                self.receipt.turn_id,self.raw['received_at_unix_ms'],self.raw['stream_revision'])
            w = self.window
            self.reported_window = self.native.validate_reported_window_v1({
                'schema':'implementaudit.native-reported-window.v1','thread_id':self.receipt.thread_id,
                'turn_id':self.receipt.turn_id,'model_context_window':w['message']['params']['tokenUsage']['modelContextWindow'],
                'received_at_unix_ms':w['received_at_unix_ms'],'received_monotonic_ns':w['received_monotonic_ns'],
                'stream_revision':w['stream_revision']},self.binding,self.snapshot,self.receipt.checkpoint())
            self.source_stat = os.stat(selected['root_source'])
            self.source_identity = self._physical()
            self.process_identity = fresh_canary_process_identity_v1(process)
            self._acquire_git_routing_v1()
            self.verify()
        except BaseException as primary:
            try:
                self.close()
            except BaseException as cleanup:
                primary.add_note('Fresh source cleanup also refused: '+str(cleanup))
            raise

    def _git_route_v1(self):
        return self.owner.git(self.context['repo'],'rev-parse','--path-format=absolute',
            '--git-common-dir','--git-dir','--show-object-format','--show-toplevel')

    def _acquire_git_routing_v1(self):
        import stat
        require(os.name == 'posix', 'FRESH_ROTATION_POSIX_GIT_REQUIRED')
        self.git_route_raw = self._git_route_v1()
        rows = self.git_route_raw.decode('utf-8','strict').splitlines()
        repo = self.context['repo'].absolute(); gitdir = repo/'.git'
        require(rows == [str(gitdir),str(gitdir),'sha1',str(repo)],
            'FRESH_ROTATION_STANDALONE_SHA1_REPOSITORY_REQUIRED')
        custody = FreshCanaryPosixCustodyV1(); self.git_directory_identities = {}
        for path in (repo,gitdir):
            self.held.enter_context(custody.held_git_routing_directory(path))
            value = os.lstat(path)
            require(stat.S_ISDIR(value.st_mode), 'FRESH_ROTATION_GIT_DIRECTORY_KIND')
            self.git_directory_identities[str(path)] = (value.st_dev,value.st_ino,value.st_mode)
        self.git_config = self.held.enter_context(self.owner.PinnedFile(gitdir/'config'))
        self.git_config_raw = self.git_config.read()
        storage = self.owner.git_process(repo,'config','--get','extensions.refStorage')
        require(storage.returncode in (0,1) and
            (storage.returncode != 0 or storage.stdout.strip() in (b'',b'files')),
            'FRESH_ROTATION_GIT_FILES_BACKEND_REQUIRED')
        self.verify_git_routing_v1(self.context)

    def verify_git_routing_v1(self, context, scope=None):
        require(context == self.context and (scope is None or
            scope.repo == context['repo'].absolute() and scope.executable == self.owner.fixed_git()),
            'FRESH_ROTATION_GIT_SCOPE_CHANGED')
        for path, expected in self.git_directory_identities.items():
            value = os.lstat(path)
            require((value.st_dev,value.st_ino,value.st_mode) == expected,
                'FRESH_ROTATION_GIT_DIRECTORY_CHANGED')
        self.git_config.verify()
        require(self.git_config.read() == self.git_config_raw and self._git_route_v1() == self.git_route_raw,
            'FRESH_ROTATION_GIT_ROUTING_CHANGED')

    def _physical(self):
        value = os.stat(self.runtime[0]['root_source'])
        return value.st_dev,value.st_ino,value.st_size,value.st_mtime_ns,value.st_ctime_ns

    def cancel_now(self):
        self.cancelled.set()

    def check(self):
        self.verify()

    def verify(self):
        import time
        self.verify_git_routing_v1(self.context)
        require(not self.cancelled.is_set(), 'FRESH_ROTATION_SOURCE_OR_ISSUER_WITHDRAWN')
        self.receipt.verify()
        require(self.process.poll() is None and self._physical() == self.source_identity,
            'FRESH_ROTATION_NATIVE_PROCESS_OR_SOURCE_CHANGED')
        self.policy_file.verify(); self.decision_file.verify()
        require(self.decision_file.read() == self.decision_raw, 'FRESH_ROTATION_ISSUER_DECISION_CHANGED')
        age = time.monotonic_ns() - self.raw['received_monotonic_ns']
        wall_age = time.time_ns()//1000000 - self.raw['received_at_unix_ms']
        maximum = self.binding['budget_policy']['maximum_age_ms']
        require(0 <= age <= maximum*1000000 and 0 <= wall_age <= maximum,
            'FRESH_ROTATION_ACTUAL_CUTOFF_EXPIRED')
        if self.expected is not None:
            require(self.owner.read_refs(self.context['repo'],self.expected) == self.expected,
                'FRESH_ROTATION_SOURCE_OR_GRANT_REF_CHANGED')
        require(not self.cancelled.is_set(), 'FRESH_ROTATION_INGRESS_DURING_VERIFY')

    def prepare_v1(self, native_subject, source_bytes, source_tokens, predecessor):
        import copy, secrets
        self.verify()
        require(self._seal is _FRESH_ROTATION_SEAL_V1 and self.prepared is None and
            native_subject == self.policy['subject'] and source_bytes == self.policy['source_bytes'] and
            source_tokens == self.policy['source_tokens'], 'FRESH_ROTATION_PREPARED_SUBJECT_CHANGED_OR_REPLAY')
        refs = self.owner.native_input_revision_refs_v1(self.context)
        heads = self.owner.read_refs(self.context['repo'],refs.values())
        require(all(v is None for v in heads.values()), 'FRESH_ROTATION_EXISTING_INPUT_REQUIRES_RECONCILIATION')
        grant = copy.deepcopy(self.decision)
        source = {'schema':'implementaudit.fresh-canary-native-source.v1','phase':'READY',
            'reservation_id':secrets.token_hex(16),'binding':self.binding,'exact_usage':self.snapshot,
            'reported_window':self.reported_window,'cutoff_revision':self.receipt.checkpoint(),
            'observed_monotonic_ns':self.raw['received_monotonic_ns'],
            'kernel_process_identity':self.process_identity,'source_profile':FRESH_CANARY_PROFILE,
            'source_file_identity':list(self.source_identity),'provider_usage_origin':grant['usage_origin'],
            'authority_ceiling':'FRESH_CONTROLLED_INPUT_ONLY_NO_ORIGINAL_OR_WINDOWS_ACCEPTANCE'}
        so = self.owner.write_blob(self.context,self.owner.canonical(source))
        go = self.owner.write_blob(self.context,self.owner.canonical(grant))
        require(hashlib.sha256(self.owner.canonical(grant)).hexdigest() == self.binding['grant_sha256'],
            'FRESH_ROTATION_GRANT_CANONICAL_BYTES_CHANGED')
        updates = self.owner.retention_updates(self.context,[so,go])
        updates.update({refs['source']:(so,None),refs['grant']:(go,None)})
        self.verify()
        self.owner.update_refs(self.context,updates,self.owner.predecessor_guards(self.context,predecessor))
        self.expected = {refs['source']:so,refs['grant']:go}
        self.prepared = source
        self.verify()
        state = self.native.NativeInputState(self.binding)
        state._snapshot = copy.deepcopy(self.snapshot)
        state._reported_window = copy.deepcopy(self.reported_window)
        state._received_monotonic_ns = self.raw['received_monotonic_ns']
        state._revision = self.receipt.checkpoint()
        state._quiescent = True
        state._native_cancellation_wait = self
        self.state = state

    def resolve_v1(self, native, controller):
        import copy, secrets
        self.verify()
        require(self._seal is _FRESH_ROTATION_SEAL_V1 and native is self.native and
            controller == self.context['controller'] and self.state is not None,
            'FRESH_ROTATION_EXISTING_OWNER_NOT_PREPARED')
        if self.claimed is None:
            predecessor = self.owner.resolve_predecessor(self.context)
            require(self.owner.projection_helper()._native_subject(predecessor) == self.policy['subject'],
                'FRESH_ROTATION_CANONICAL_SOURCE_CHANGED')
            refs = self.owner.native_input_revision_refs_v1(self.context)
            old = self.expected[refs['source']]
            claimed = dict(self.prepared,phase='CLAIMED',ready_oid=old,
                transaction_id=secrets.token_hex(16),executor_pid=os.getpid())
            oid = self.owner.write_blob(self.context,self.owner.canonical(claimed))
            updates = self.owner.retention_updates(self.context,[oid,old,*self.expected.values()])
            updates[refs['source']] = (oid,old)
            guards = self.owner.predecessor_guards(self.context,predecessor)
            guards[refs['grant']] = self.expected[refs['grant']]
            self.verify()
            self.owner.update_refs(self.context,updates,guards)
            self.expected = dict(self.expected,**{refs['source']:oid})
            self.state._native_revision_guards = dict(self.expected)
            self.claimed = claimed
        self.verify()
        return self.state

    def close(self):
        self.cancel_now()
        self.held.close()


@_c02_contextlib.contextmanager
def fresh_canary_rotation_session_v1(runtime, claim_owner, context, ledger, native_process):
    import subprocess
    require(runtime[0] == _np_selection() and runtime[0]['profile_id'] == FRESH_CANARY_PROFILE and
        type(ledger) is FreshCanaryQuiescenceV1 and ledger.native_process is native_process and
        type(native_process) is subprocess.Popen and native_process.poll() is None and
        native_process.stdin is not None and native_process.stdout is not None and
        native_process.args == [runtime[0]['native_executable']['path'],'app-server','--listen','stdio://'] and
        _FRESH_ROTATION_SESSION_V1.get() is None, 'FRESH_ROTATION_ACTUAL_OWNER_SELECTION_REQUIRED')
    with _as_provider_guard_v1(runtime):
        _fresh_canary_live_claim_join_v1(runtime,claim_owner,context,ledger,native_process,allow_legacy=True)
        source = FreshCanaryRotationSourceV1(runtime,claim_owner,context,ledger,native_process)
        source._seal = _FRESH_ROTATION_SEAL_V1
        token = _FRESH_ROTATION_SESSION_V1.set((context,source))
        try:
            yield source
            source.verify()
        finally:
            import sys
            primary = sys.exc_info()[1]
            _FRESH_ROTATION_SESSION_V1.reset(token)
            try:
                source.close()
            except BaseException as cleanup:
                if primary is None:
                    raise
                primary.add_note('Fresh source cleanup also refused: '+str(cleanup))


def get_selected_fresh_rotation_v1(context):
    value = _FRESH_ROTATION_SESSION_V1.get()
    require(value is not None and value[0] is context and type(value[1]) is FreshCanaryRotationSourceV1 and
        value[1]._seal is _FRESH_ROTATION_SEAL_V1, 'FRESH_ROTATION_SOURCE_NOT_SELECTED')
    value[1].verify()
    return value[1]


# Proposed additions to the existing compaction-source-owner-codex-app.py.
# No issuer, grant, selection or native process is created by this fragment.

def validate_mechanical_selection_v1(selected):
    required = {'schema', 'profile_id', 'root_thread_id', 'root_agent_path', 'root_source',
                'session_root', 'cwd', 'cli_version', 'native_version', 'native_executable',
                'codex_home', 'runtime_helpers', 'episode_owner', 'pending_owner',
                'producer_capture_pin', 'capture_producer_pin', 'tool_evidence_contract',
                'mechanical_tool'}
    require(type(selected) is dict and set(selected) == required
            and selected['schema'] == 'implementaudit.codex0166-mechanical-selection.v1'
            and selected['profile_id'] == MECHANICAL_PROFILE
            and selected['cli_version'] == '0.166.0' and selected['native_version'] == 'codex-cli 0.166.0'
            and selected['root_agent_path'] == '/root'
            and selected['tool_evidence_contract'] == 'ACTUAL_NATIVE_MCP_PRIOR_ONLY_EMULATED_PROVIDER_V1'
            and selected['native_executable']['sha256'] == FRESH_CANARY_BINARY_SHA256
            and set(selected['runtime_helpers']) == {'bounded_native_reader.py', 'bounded_source_owner.py', 'bounded_file_custody.py'},
            'MECHANICAL_FIXED_SELECTION_SHAPE')
    require(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', selected['root_thread_id']),
            'MECHANICAL_ROOT_IDENTITY')
    for key in ('root_source', 'session_root', 'cwd', 'codex_home'):
        path = Path(selected[key])
        require(path.is_absolute() and path.resolve(strict=True) == path, 'MECHANICAL_PATH_ALIAS')
    require(Path(selected['session_root']) == Path(selected['codex_home']) / 'sessions'
            and Path(selected['root_source']).is_relative_to(Path(selected['session_root']))
            and Path(selected['root_source']).name.endswith('-' + selected['root_thread_id'] + '.jsonl'),
            'MECHANICAL_SOURCE_NAMESPACE')
    pending = selected['pending_owner']; episode = selected['episode_owner']; tool = selected['mechanical_tool']
    require(type(pending) is dict and set(pending) == {'store', 'session_id', 'owner_id'}
            and Path(pending['store']).is_absolute() and pending['session_id'] == selected['root_thread_id']
            and type(pending['owner_id']) is str and pending['owner_id'], 'MECHANICAL_PENDING_OWNER')
    require(type(episode) is dict and set(episode) == {'module_pin', 'repository', 'controller'}
            and episode['repository'] == selected['cwd'] and type(episode['controller']) is str
            and episode['controller'], 'MECHANICAL_CANONICAL_OWNER_REQUIRED')
    require(type(tool) is dict and set(tool) == {'server_pin', 'protocol_pin', 'config_pin', 'python_pin'}
            and tool['server_pin']['path'] == str(HERE / 'compaction-prior-mcp.py')
            and tool['protocol_pin']['path'] == str(HERE / 'compaction-prior-protocol.py')
            and tool['config_pin']['path'] == str(Path(selected['codex_home']) / 'config.toml'),
            'MECHANICAL_FIXED_TOOL_CONFIGURATION')
    return selected


def _mechanical_fixed_policy_v1(obs, code_pins, selected):
    for key, name in (('server_pin', 'compaction-prior-mcp.py'), ('protocol_pin', 'compaction-prior-protocol.py')):
        pin = selected['mechanical_tool'][key]
        require(pin['sha256'] == code_pins['implementaudit/scripts/' + name], 'MECHANICAL_TOOL_CODE_CHANGED')
        _np_read_pin(pin, 128 * 1024)
    import tomllib
    config_raw = _np_read_pin(selected['mechanical_tool']['config_pin'], 128 * 1024)
    tool = selected['mechanical_tool']
    _np_read_pin(tool['python_pin'], 32 * 1024 * 1024)
    configured = tomllib.loads(config_raw.decode('utf-8')).get('mcp_servers', {}).get('dg18prior')
    require(configured == {'command': tool['python_pin']['path'],
                           'args': [str(HERE / 'compaction-prior-mcp.py'), '--source-owner',
                                    str(HERE / 'compaction-source-owner-codex-app.py')]},
            'MECHANICAL_NATIVE_TOOL_CONFIG_DIFFERS')
    value = {'descriptor': {
        'schema': 'implementaudit.compaction-fixed-acquisition-policy.v1',
        'profile_id': MECHANICAL_PROFILE, 'selection_pin': dict(MECHANICAL_SELECTION_PIN),
        'tool_evidence_contract': selected['tool_evidence_contract'],
        'mechanical_tool': selected['mechanical_tool'],
        'native_executable': selected['native_executable'],
        'producer_capture_pin': selected['producer_capture_pin'],
        'capture_producer_pin': selected['capture_producer_pin'],
        'authority_ceiling': 'NONE', 'result_admission': 'UNQUALIFIED',
        'return_join_admission': 'REFUSED'}, 'code_and_skill_pins': code_pins}
    return {**value, 'policy_digest': obs.digest(obs.canonical(value))}


def _mechanical_sources_guard_v1(obs, context, code_pins):
    import contextlib
    runtime = _np_runtime(obs, code_pins)
    selected, custody, _, helpers, _ = runtime

    @contextlib.contextmanager
    def guard():
        current = _np_episode(runtime)
        require(selected['profile_id'] == context['profile_id'] == MECHANICAL_PROFILE
                and context['_mechanical_selection_sha256'] == MECHANICAL_SELECTION_PIN['sha256']
                and current['opening_digest'] == context['canonical_episode_binding']['opening_digest']
                and current['logical_task'] == context['canonical_episode_binding']['logical_task'],
                'MECHANICAL_SOURCE_SCOPE_OR_OPEN_CHANGED')
        with contextlib.ExitStack() as held:
            for role in ('parent', 'child'):
                source = context[role]; path = custody.lexical_path(source['path'])
                require(path.is_relative_to(custody.lexical_path(selected['session_root'])), 'MECHANICAL_SOURCE_NAMESPACE')
                if role == 'parent':
                    require(str(path) == selected['root_source'], 'MECHANICAL_ROOT_SOURCE_CHANGED')
                held.enter_context(custody.held_file(path))
                header = helpers.header({'path': str(path)})
                require({k: header['physical'][k] for k in ('device', 'inode')} == source['physical']
                        and header['header_prefix']['sha256'] == source['metadata']['sha256']
                        and header['metadata'].get('cli_version') == '0.166.0', 'MECHANICAL_SOURCE_CHANGED')
                expected = context['parent_identity' if role == 'parent' else 'actual_child_identity']['thread_id']
                require(header['metadata'].get('id') == expected and path.name.endswith('-' + expected + '.jsonl'),
                        'MECHANICAL_SOURCE_IDENTITY_CHANGED')
                if role == 'child':
                    require(header['metadata'].get('session_id') == selected['root_thread_id']
                            and header['metadata'].get('parent_thread_id') == selected['root_thread_id']
                            and header['metadata'].get('agent_path') is None, 'MECHANICAL_CHILD_RELATION_CHANGED')
            yield
            require(_np_episode(runtime) == current, 'MECHANICAL_OPEN_CHANGED_DURING_READ')
    return guard()


def _mechanical_child_path_v1(selected, identifier):
    """Bounded source nomination by the actual native spawn-result UUID."""
    require(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', identifier),
            'MECHANICAL_NATIVE_CHILD_ID_ABSENT')
    pending = [(Path(selected['session_root']), 0)]
    candidates = []
    entries = 0
    files = 0
    while pending:
        directory, depth = pending.pop()
        require(not directory.is_symlink(), 'MECHANICAL_SOURCE_NAMESPACE_ALIAS')
        with os.scandir(directory) as stream:
            for entry in stream:
                entries += 1
                require(entries <= 64 and not entry.is_symlink(), 'MECHANICAL_FRESH_NAMESPACE_BOUND')
                if entry.is_dir(follow_symlinks=False):
                    require(depth < 3, 'MECHANICAL_FRESH_NAMESPACE_DEPTH')
                    pending.append((Path(entry.path), depth + 1))
                else:
                    require(entry.is_file(follow_symlinks=False) and entry.name.endswith('.jsonl'),
                            'MECHANICAL_FRESH_NAMESPACE_KIND')
                    files += 1
                    require(files <= 16, 'MECHANICAL_FRESH_SESSION_FILE_BOUND')
                    if entry.name.endswith('-' + identifier + '.jsonl'):
                        candidates.append(Path(entry.path))
    require(len(candidates) == 1, 'MECHANICAL_UNIQUE_NATIVE_CHILD_REQUIRED')
    return candidates[0]


def _mechanical_bind_sources_v1(obs, request, code_pins):
    import contextlib
    import json
    require(type(request) is dict and set(request) ==
            {'open', 'spawn_call', 'spawn_output', 'child_activation', 'parent_turn_start'},
            'NONPROTECTED_PUBLIC_LOCATOR_REQUEST_SHAPE')
    runtime = _np_runtime(obs, code_pins)
    selected, custody, _, helpers, _ = runtime
    episode = _np_episode(runtime)
    context = {'profile_id': MECHANICAL_PROFILE, 'canonical_episode_binding': episode,
               '_source_profile_code_pins': code_pins,
               '_mechanical_selection_sha256': MECHANICAL_SELECTION_PIN['sha256'],
               '_mechanical_pending_owner': selected['pending_owner'],
               'source_association': 'PUBLIC_BOUNDARY_CHILD_STRUCTURAL_UNQUALIFIED',
               'host_producer_authenticated': False}
    protocol = obs._mechanical_protocol(context)
    protocol.spawn_message(episode)

    def source(path, role):
        info = helpers.header({'path': str(path)})
        prefix = info['header_prefix']
        with custody.held_file(path) as stream:
            raw = stream.read(prefix['bytes'])
        row = json.loads(raw, object_pairs_hook=obs.unique)
        require(obs.digest(raw) == prefix['sha256'] and row['type'] == 'session_meta'
                and row['ordinal'] == 0 and row['payload'].get('cli_version') == '0.166.0',
                'MECHANICAL_SOURCE_HEADER')
        return row, {'path': str(path), 'physical': {k: info['physical'][k] for k in ('device', 'inode')},
                     'metadata': {'offset': 0, 'bytes': prefix['bytes'], 'sha256': prefix['sha256'],
                                  'embedded_ordinal': 0, 'physical_line': 1},
                     'metadata_payload_digest': obs.digest(obs.canonical(row['payload'])),
                     'history_start_ordinal': 1 if role == 'child' else 0,
                     'allowed_ranges': [{'offset': i * obs.MAX_TOTAL, 'bytes': obs.MAX_TOTAL} for i in range(obs.MAX_RECORDS)],
                     'canonical_open_binding_digest': episode['opening_digest']}

    with _np_provider_guard(runtime), contextlib.ExitStack() as held:
        held.enter_context(custody.held_file(selected['root_source']))
        parent, context['parent'] = source(selected['root_source'], 'parent')
        # Child selection comes from the held parent's actual spawn result.
        observed = obs.read_records(context['parent']['path'], [request['spawn_call'], request['spawn_output']],
                                    context['parent']['allowed_ranges'], context['parent']['physical'])['records']
        spawn, reply = (r['row'] for r in observed)
        answer = protocol.parse(reply['payload'].get('output'))
        ident = answer.get('agent_id') if type(answer) is dict else None
        require(type(ident) is str and re.fullmatch(protocol.UUID, ident), 'MECHANICAL_NATIVE_CHILD_ID_ABSENT')
        child_path = _mechanical_child_path_v1(selected, ident)
        held.enter_context(custody.held_file(child_path))
        child, context['child'] = source(child_path, 'child')
        association = protocol.native_spawn_identity(parent['payload'], child['payload'],
                                                     spawn['payload'], reply['payload'], episode)
        context.update({key: association[key] for key in ('parent_identity', 'actual_child_identity')})
        context['canonical_logical_task'] = association['canonical_logical_task']
        context['logical_task_basis'] = association['logical_task_basis']
        context['native_agent_path'] = None
        for key, role in (('open', 'parent'), ('spawn_call', 'parent'), ('spawn_output', 'parent'),
                          ('child_activation', 'child'), ('parent_turn_start', 'parent')):
            row, pin = obs.resolve_record(context, role, request[key])
            context[key] = pin
            if key == 'open':
                obs.visible(row, {'CHILD_TASK': episode['logical_task'], 'CHILD_SKILL_SELECTED': 'audit-state',
                                  'STATUS': 'OPEN', 'LOAD': 'UNVERIFIED'}, context=context)
            if key == 'parent_turn_start':
                require(row['type'] == 'event_msg' and row['payload'].get('type') == 'task_started', 'MECHANICAL_PARENT_TURN')
        obs.before(context['parent_turn_start'], context['open'])
        obs.before(context['open'], context['spawn_call'])
        context['fresh_child_boundary'] = obs.fresh_child_boundary(context)
        # Pin the actual startup settings content, never a caller-supplied hash.
        records, _ = obs.hold_records(context)
        settings = [r for r in records if r['row']['type'] == 'event_msg'
                    and r['row']['payload'].get('type') == 'thread_settings_applied']
        require(len(settings) == 1 and settings[0]['row']['payload'].get('thread_id') == ident,
                'MECHANICAL_INITIAL_SETTINGS_REQUIRED')
        context['_current_child_settings_sha256'] = obs.digest(obs.canonical(settings[0]['row']['payload']['thread_settings']))
        require(_np_episode(runtime) == episode, 'MECHANICAL_OPEN_CHANGED_DURING_BIND')
    return context
