#!/usr/bin/env python3
"""Real public C-route producers across the existing current receipt domains.

Derived from the retained actual route producer; its original14-only initial
read is replaced by the existing route owner current_controller API. Public
decide/open/return/complete, exact packet inputs and declared constructed child
and governor data remain unchanged. No new product source is executed here.

No route record, JOIN, source predicate or Git authority is nominated here.
The unchanged public owners create and receive each retained route transition.
The packet, child return and governor-decision *data* expressly describe a
constructed control. They do not assert an authentic native child, governor
acceptance, execution receipt, effect entitlement or DG18 award.

This small module imports only the standard library and does no work on import.
The caller binds its exact bytes and the source subject before calling it.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time
import types


class RouteControlError(RuntimeError):
    """Keep the exact refused public operation and preceding command evidence."""
    def __init__(self, message, commands):
        super().__init__(message)
        self.commands = list(commands)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf-8')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON member: ' + key)
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw.decode('utf-8', 'strict'), object_pairs_hook=unique_object)


def descriptor(path):
    path = Path(path).absolute()
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
            path.resolve(strict=True) == path, 'ordinary physical file required: ' + str(path))
    raw = path.read_bytes()
    require(len(raw) == info.st_size, 'file changed while reading: ' + str(path))
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw),
            'mode': oct(stat.S_IMODE(info.st_mode))}


def _check_binding(path, expected):
    observed = descriptor(path)
    require(all(observed[key] == expected[key] for key in ('bytes', 'sha256', 'mode')),
            'source operand differs from supplied exact binding: ' + str(path))
    return observed


def materialize_companions(source_root, destinations, *, source_binding):
    """Copy exact existing child/resolver inputs before selected runtime pins.

    Call from Bridge.configure_selected_profile(subject, selected), before that
    hook returns, for both subject.cap.scripts.parents[2] and subject.subject.repo.
    source_binding is the already source-bound sparse census's
    ``actual_fixture_files`` map, not a path-selected alternate package.
    """
    source_root = Path(source_root).resolve(strict=True)
    require(type(source_binding) is dict, 'exact source census required')
    manifest_name = 'source-peers/native-runtime/SOURCE_MANIFEST.json'
    require(manifest_name in source_binding, 'native source manifest absent from exact census')
    manifest_path = source_root / manifest_name
    manifest_pin = _check_binding(manifest_path, source_binding[manifest_name])
    manifest = decode(manifest_path.read_bytes())
    target = 'skills/implementaudit/references/route-obligations.md'
    matches = [row for row in manifest['files'] if row['materialized_path'] == target]
    require(len(matches) == 1, 'exact selected route-obligations source required')
    obligations = matches[0]
    relative = Path(obligations['path'])
    require(not relative.is_absolute() and '..' not in relative.parts and
            relative.as_posix() == obligations['path'], 'unsafe manifest source operand')
    copies = [('skills/' + child + '/SKILL.md', 'skills/' + child + '/SKILL.md')
              for child in ('audit-state', 'audit-assess', 'audit-implement', 'audit-andon')]
    resolver = 'skills/implementaudit/scripts/resolve-internal-skill.py'
    copies += [(resolver, resolver), (obligations['path'], target)]
    received, records = {}, []
    for source_name, target_name in copies:
        require(source_name in source_binding, 'companion absent from exact census: ' + source_name)
        source = source_root / source_name
        received[source_name] = _check_binding(source, source_binding[source_name])
        if target_name == target:
            require(all(received[source_name][key] == obligations[key] for key in ('bytes', 'sha256')),
                    'route-obligations manifest identity differs')
        for destination in destinations:
            destination = Path(destination).resolve(strict=True)
            output = destination / target_name
            output.parent.mkdir(parents=True, exist_ok=True)
            if output.exists() or output.is_symlink():
                observed = descriptor(output)
                require(all(observed[key] == received[source_name][key]
                            for key in ('bytes', 'sha256', 'mode')),
                        'existing companion differs; never overwrite selected input: ' + str(output))
            else:
                shutil.copy2(source, output)
            after = descriptor(output)
            require(all(after[key] == received[source_name][key] for key in ('bytes', 'sha256', 'mode')),
                    'materialized companion differs')
            records.append({'source': received[source_name], 'materialized': after})
    require(descriptor(manifest_path) == manifest_pin, 'source manifest changed during materialization')
    require(all(descriptor(source_root / name) == pin for name, pin in received.items()),
            'companion source changed during materialization')
    return {'schema': 'dg18.constructed-public-route-companions.v1',
            'manifest': manifest_pin, 'copies': records, 'native_qualification': False}


class _Commands:
    def __init__(self, repo):
        self.repo = Path(repo).resolve(strict=True)
        self.records = []

    def run(self, argv, label, *, permitted=(0,)):
        argv = list(map(str, argv))
        started = time.monotonic()
        try:
            completed = subprocess.run(argv, cwd=self.repo, capture_output=True, timeout=120, check=False)
        except BaseException as error:
            self.records.append({'label': label, 'argv': argv, 'cwd': str(self.repo),
                                 'error': type(error).__name__ + ': ' + str(error),
                                 'seconds': time.monotonic() - started})
            raise RouteControlError('public operation failed before completed output: ' + label, self.records) from error
        require(len(completed.stdout) + len(completed.stderr) <= 2 * 1024 * 1024,
                'public route control output exceeds bounded capture')
        row = {'label': label, 'argv': argv, 'cwd': str(self.repo),
               'returncode': completed.returncode, 'seconds': time.monotonic() - started,
               'stdout': completed.stdout.decode('utf-8', 'strict'),
               'stderr': completed.stderr.decode('utf-8', 'strict')}
        self.records.append(row)
        if completed.returncode not in permitted:
            raise RouteControlError('public operation refused: ' + label, self.records)
        return completed

    def blob(self, oid, label):
        require(type(oid) is str and re.fullmatch('[0-9a-f]{40}', oid), 'exact Git blob OID required')
        return self.run(['git', 'cat-file', 'blob', oid], label).stdout


def _fresh_json(path, value):
    raw = canonical(value) + b'\n'
    with Path(path).open('xb') as stream:
        stream.write(raw)
    return raw


def _route_sources(scripts):
    names = ('route-transaction.py', 'route_request_policy.py', 'claim-run.sh',
             'claim-run-rotation.py', 'rotate-canonical-state.py', 'canonical_hot_projection.py',
             'canonical_custody.py', 'canonical_rotation_inputs.py', 'read-canonical-pair.py',
             'validate-run-root.sh', 'host-session-binding.py', 'resolve-internal-skill.py')
    paths = [Path(scripts) / name for name in names]
    paths += [Path(scripts).parent / 'SKILL.md',
              Path(scripts).parent / 'references/route-obligations.md']
    paths += [Path(scripts).parents[1] / child / 'SKILL.md'
              for child in ('audit-state', 'audit-assess', 'audit-implement', 'audit-andon')]
    return [descriptor(path) for path in paths]


def _unchanged(pins):
    require(all(descriptor(Path(pin['path'])) == pin for pin in pins),
            'public route producer source changed during operation')


def create_required_open(repo, scripts, store, session, controller, *, input_path=None,
                         output_directory=None, logical_task='constructed-dg18-current-route',
                         expected_record='none'):
    """Run actual current CLAIM/route owner, HSB, decide/open on one local task.

    The returned packet contains retained public outputs and exact artifact
    paths. It can be serialized into a child-control input; it is not a new
    currentness witness. Every later public consumer rederives currentness.
    """
    repo, scripts, store = (Path(value).resolve(strict=True) for value in (repo, scripts, store))
    require(scripts == repo / 'skills/implementaudit/scripts', 'actual canonical subject scripts required')
    require(type(controller) is str and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]*', controller),
            'plain controller identity required')
    sources = _route_sources(scripts)
    instrument = descriptor(Path(__file__))
    command = _Commands(repo)
    route_path = scripts / 'route-transaction.py'
    route_pin = descriptor(route_path)
    route_raw = route_path.read_bytes()
    require(sha(route_raw) == route_pin['sha256'], 'actual route owner changed before import')
    route_owner = types.ModuleType('_actual_staged_c_route_owner_' + route_pin['sha256'])
    route_owner.__file__ = str(route_path)
    sys.modules[route_owner.__name__] = route_owner
    exec(compile(route_raw, str(route_path), 'exec'), route_owner.__dict__)
    started = time.monotonic()
    current = route_owner.current_controller(repo, controller)
    command.records.append({'label':'actual route owner current controller across existing receipt domains',
        'call':'current_controller', 'source':route_pin, 'result':current, 'seconds':time.monotonic()-started})
    run_root = Path(current['explicit_run_root']).resolve(strict=True)
    require(current['controller_id'] == controller and current['repository_identity'] == str(repo)
            and run_root.is_relative_to(repo), 'actual same-owner current controller required')
    resolved = {'schema':'dg18.actual-current-controller-owner-read.v1', 'controller':controller,
        'claim_id':current['claim_id'], 'receipt_token':current['continuity_receipt'],
        'run_root_identity':run_root.relative_to(repo).as_posix(), 'owner_read':current}
    pointer = {'continuity_epoch':current['continuity_generation'], 'exact_next_action':current['next_action']}
    invalidation = {'kind':current['boundary_kind'], 'event_id':current['boundary_event_id'],
        'source':'EXISTING_ROUTE_CURRENT_CONTROLLER_FROM_ACTUAL_CLAIM_AND_INVALIDATION_READS'}
    require(not invalidation['event_id'].startswith('codex-compact-v1-'),
            'this bounded ordinary-route control cannot fabricate a compact recovery capsule')
    lookup = decode(command.run([sys.executable, '-B', scripts / 'host-session-binding.py', '--store', store,
        'lookup', '--host-id', 'codex', '--host-session-id', session], 'actual current HSB lookup').stdout)
    require(lookup['status'] == 'BOUND', 'actual current HSB binding required')
    binding = lookup['binding']
    require(all(binding[key] == value for key, value in {
        'repository_identity': str(repo), 'explicit_run_root': str(run_root), 'controller_id': controller,
        'claim_id': resolved['claim_id'], 'applicable_continuity_receipt': resolved['receipt_token'],
        'applicable_continuity_generation': pointer['continuity_epoch'], 'host_session_id': session}.items()),
        'HSB differs from actual canonical current owner')
    route_ref = 'refs/implementaudit/route-decisions/' + controller
    old = command.run(['git', 'rev-parse', '--verify', '--quiet', route_ref],
                      'observe route CAS preimage', permitted=(0, 1))
    old_oid = old.stdout.decode('ascii', 'strict').strip() if old.returncode == 0 else 'none'
    require(expected_record == old_oid and (old_oid == 'none' or re.fullmatch('[0-9a-f]{40}', old_oid)),
            'existing route ref differs from explicitly nominated CAS preimage')
    directory = Path(output_directory) if output_directory is not None else run_root / 'dg18-public-route-controls'
    directory = directory.absolute()
    require(directory.parent.resolve(strict=True) == directory.parent and not directory.exists() and
            not directory.is_symlink(), 'fresh physical route-control output directory required')
    directory.mkdir(mode=0o700)
    require(input_path is not None, 'exact constructed C-route input path required')
    exact_input = Path(input_path).resolve(strict=True)
    require(exact_input.is_relative_to(repo), 'exact ordinary route input must belong to this subject')
    input_pin = descriptor(exact_input)
    boundary = {'kind': invalidation['kind'], 'event_id': invalidation['event_id']}
    boundary['digest'] = 'sha256:' + sha(canonical(boundary))
    scope = {'identity': pointer['exact_next_action']}
    scope['digest'] = 'sha256:' + sha(canonical(scope))
    action = {'identity': 'constructed-local-current-route-receiving', 'class': 'REQUIRED_INTERNAL_CHILD',
              'argv': ['route-trigger', 'STALE_CONTEXT_RECONSTRUCTION']}
    action['digest'] = 'sha256:' + sha(canonical(action))
    request = {'schema': 'implementaudit.route-decision-request.v1', 'predicate_version': 'R0033.route-predicate.v1',
               'boundary': boundary, 'scope': scope, 'action': action,
               'inputs': [{'identity': 'exact-constructed-route-input', 'path': exact_input.relative_to(repo).as_posix(),
                           'digest': 'sha256:' + input_pin['sha256']}]}
    request_path = directory / 'request.json'
    _fresh_json(request_path, request)
    common = ['--controller', controller, '--store', str(store), '--host-id', 'codex',
              '--host-session-id', session, '--binding-generation', binding['binding_generation'],
              '--request', str(request_path), '--requester-identity', 'governor']
    route = scripts / 'route-transaction.py'
    decided = decode(command.run([sys.executable, '-B', route, 'decide', *common,
        '--expected-record', expected_record], 'actual public REQUIRED route decision').stdout)
    require((decided['status'], decided['decision'], decided['route_state']) ==
            ('DECIDED', 'REQUIRED', 'UNSATISFIED'), 'actual public REQUIRED decision was not created')
    required_raw = command.blob(decided['record_oid'], 'receive actual REQUIRED Git record')
    required = decode(required_raw)
    require(required['continuity_receipt'] == resolved['receipt_token'], 'REQUIRED decision receipt changed')
    # A rotation invalidation event contains '/', while the existing ordinary
    # source-event grammar deliberately does not. Keep the actual boundary in
    # the request and give this constructed local packet its own canonical ID.
    # Its correlation must come from the real HSB consumer for that ID.
    source_identity = 'constructed-dg18-route-' + sha(canonical({
        'receipt': resolved['receipt_token'], 'actual_boundary': invalidation,
        'route_transaction_id': decided['route_transaction_id']}))
    source_attribution = decode(command.run([sys.executable, '-B', scripts / 'host-session-binding.py',
        '--store', store, 'validate-event', '--host-id', 'codex', '--host-session-id', session,
        '--binding-generation', binding['binding_generation'], '--controller-id', controller,
        '--claim-id', resolved['claim_id'], '--explicit-run-root', run_root,
        '--repository-identity', repo, '--git-common-directory-identity', binding['git_common_directory_identity'],
        '--worktree-identity', repo, '--continuity-generation', pointer['continuity_epoch'],
        '--continuity-receipt', resolved['receipt_token'], '--event-id', source_identity,
        '--obligation-id', decided['obligation_id'], '--route-transaction-id', decided['route_transaction_id']],
        'actual HSB attribution of explicitly constructed local packet').stdout)
    require(source_attribution['status'] == 'ATTRIBUTED', 'constructed packet lacks actual HSB attribution')
    packet = {'schema': 'implementaudit.route-packet.v1', 'obligation_id': decided['obligation_id'],
              'route_transaction_id': decided['route_transaction_id'], 'target_identity': 'audit-state',
              'source_event': {'schema': 'implementaudit.source-event.v1', 'source_identity': source_identity,
                  'provenance': {'schema': 'implementaudit.source-event-provenance.v1',
                                 'event_id': source_identity, 'host_correlation_id': source_attribution['correlation_id']},
                  'body': 'Constructed local DG18 route mechanics. Actual canonical and public route owners run. '
                          'No native child, entitled governor, acceptance award or model execution is asserted.',
                  'kind': 'one-shot-action',
                  'reactivation': {'reopen': False, 'target_changed': False, 'invalidating_evidence': False}}}
    packet_path = directory / 'packet.json'
    _fresh_json(packet_path, packet)
    opened = decode(command.run([sys.executable, '-B', route, 'open', *common,
        '--expected-record', decided['record_oid'], '--packet', packet_path,
        '--logical-task', logical_task], 'actual public REQUIRED child OPEN').stdout)
    require((opened['status'], opened['decision'], opened['route_state']) ==
            ('CHILD_OPEN', 'REQUIRED', 'OPEN'), 'actual public OPEN was not created')
    require('LOAD=UNVERIFIED' in command.records[-1]['stderr'], 'prospective child LOAD scope disappeared')
    opening_raw = command.blob(opened['record_oid'], 'receive actual OPEN Git record')
    opening_record = decode(opening_raw)
    require(opening_record['lifecycle']['required_record_oid'] == decided['record_oid'] and
            opening_record['continuity_receipt'] == resolved['receipt_token'] and
            opening_record['lifecycle']['execution_evidence'] is None, 'actual OPEN lineage changed')
    _unchanged(sources + [instrument, input_pin])
    require(route_owner.current_controller(repo, controller) == current
            and descriptor(route_path) == route_pin, 'actual C-route owner closing currentness changed')
    result = {'schema': 'dg18.constructed-actual-public-route-open.v1', 'repo': str(repo),
              'scripts': str(scripts), 'store': str(store), 'session': session, 'controller': controller,
              'output_directory': str(directory), 'route_ref': route_ref, 'common_argv': common,
              'current': resolved, 'binding': binding, 'invalidation': invalidation, 'request': request,
              'constructed_source_event_attribution': source_attribution,
              'packet': packet, 'decided': decided, 'opened': opened, 'opening_record': opening_record,
              'required_record_sha256': sha(required_raw), 'opening_record_sha256': sha(opening_raw),
              'request_file': descriptor(request_path), 'packet_file': descriptor(packet_path),
              'input_file': input_pin, 'source_files': sources, 'instrument': instrument,
              'commands': command.records, 'native_qualification': False, 'model_turns': 0,
              'authentic_governor_acceptance': False, 'effect_entitlement': 'NONE'}
    _fresh_json(directory / 'open-result.json', result)
    return result


def return_and_complete_constructed(repo, scripts, store, session, controller, *, opening_record,
                                    evidence_payload):
    """Run actual public RETURN/COMPLETE with expressly constructed data.

    opening_record is the complete result from create_required_open, not only
    the Git JSON member. The actual owners revalidate its original request,
    packet, child bytes, currentness and CAS. The evidence payload is retained
    as constructed test data; holon_execution_evidence is prohibited.
    """
    opened = opening_record
    require(type(opened) is dict and opened.get('schema') == 'dg18.constructed-actual-public-route-open.v1',
            'exact producer result required')
    repo, scripts, store = (Path(value).resolve(strict=True) for value in (repo, scripts, store))
    require(all(opened[key] == value for key, value in {'repo': str(repo), 'scripts': str(scripts),
        'store': str(store), 'session': session, 'controller': controller}.items()),
        'completion caller differs from original route subject')
    require(type(evidence_payload) is dict and 'holon_execution_evidence' not in evidence_payload,
            'constructed payload cannot nominate host execution evidence')
    _unchanged(opened['source_files'] + [opened['instrument'], opened['request_file'], opened['packet_file']])
    directory = Path(opened['output_directory'])
    command = _Commands(repo)
    record = decode(command.blob(opened['opened']['record_oid'], 'receive original OPEN for return'))
    require(record == opened['opening_record'], 'OPEN record differs from actual producer result')
    returned = {'schema': 'implementaudit.child-return.v1', 'obligation_id': record['obligation_id'],
                'route_transaction_id': record['route_transaction_id'],
                'packet_digest': record['lifecycle']['delivery']['packet']['digest'], 'status': 'RETURNED',
                'payload': {'constructed_local_control': True, 'native_child_executed': False,
                            'authentic_governor_acceptance': False, 'evidence': evidence_payload}}
    return_path, decision_path = directory / 'constructed-return.json', directory / 'constructed-decision.json'
    return_raw = _fresh_json(return_path, returned)
    decision = {'schema': 'implementaudit.governor-route-decision.v1', 'obligation_id': record['obligation_id'],
                'route_transaction_id': record['route_transaction_id'], 'return_digest': 'sha256:' + sha(return_raw),
                'outcome': 'SATISFIED',
                'reason': 'Constructed local control decision only; no authentic native governor acceptance or DG18 award.'}
    _fresh_json(decision_path, decision)
    route = scripts / 'route-transaction.py'
    common = opened['common_argv']
    public_return = decode(command.run([sys.executable, '-B', route, 'return', *common,
        '--expected-record', opened['opened']['record_oid'], '--return', return_path],
        'actual public route RETURN with constructed child data').stdout)
    require(public_return['route_state'] == 'RETURNED', 'actual route RETURN did not retain RETURNED')
    public_complete = decode(command.run([sys.executable, '-B', route, 'complete', *common,
        '--expected-record', public_return['record_oid'], '--packet', opened['packet_file']['path'],
        '--return', return_path, '--decision', decision_path],
        'actual public route COMPLETE with constructed governor data').stdout)
    terminal_raw = command.blob(public_complete['record_oid'], 'receive actual SATISFIED Git record')
    terminal = decode(terminal_raw)
    require(terminal['route_state'] == terminal['lifecycle']['state'] == 'SATISFIED' and
            terminal['lifecycle']['governor_decision_count'] == 1 and
            terminal['lifecycle']['execution_evidence'] is None,
            'actual terminal route did not retain exact constructed scope')
    _unchanged(opened['source_files'] + [opened['instrument'], opened['request_file'], opened['packet_file']])
    result = {'schema': 'dg18.constructed-actual-public-route-complete.v1',
              'public_return': public_return, 'public_complete': public_complete,
              'terminal_record': terminal, 'terminal_record_sha256': sha(terminal_raw),
              'return_file': descriptor(return_path), 'decision_file': descriptor(decision_path),
              'commands': command.records, 'native_qualification': False, 'model_turns': 0,
              'authentic_governor_acceptance': False, 'effect_entitlement': 'NONE'}
    _fresh_json(directory / 'complete-result.json', result)
    return result
