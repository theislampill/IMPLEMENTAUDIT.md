#!/usr/bin/env python3
"""Fresh-process terminal controls with explicitly constructed D observations.

Fixed CLAIM/CAP/CHP owners, current generation joins, archive/retention readers,
HSB, assignment operations, terminal publication and resource guards execute.
Public route producers and their strict read lifetime execute against the real
canonical subject. Their child/governor input artifacts explicitly describe a
constructed control. Native process/lifetime, D acquisition/result/acceptance/
export and the unreceived private entitlement remain nominated. No native
event, entitled governor or acceptance award is claimed.
"""
from __future__ import annotations
import argparse
import contextlib
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import types

sys.dont_write_bytecode = True


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def descriptor(path):
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def reused_observation_methods(packet):
    """Execute seven exact old D observation methods, without their setup."""
    import ast
    inventory = (
        ('test_dg18_maintenance_audit_tail.py', 'MaintenanceAuditTail',
         ('source_binding', 'open_audit', 'reserve', 'call', 'return_and_join')),
        ('test_dg18_maintenance_discharge.py', 'RetainedMaintenanceDischarge', ('finish_d',)),
        ('test_episode_export.py', 'FrozenExportTests', ('reseal',)),
    )
    pins = {Path(row['path']).name: row for row in packet['reuse_files']}
    require(set(pins) == {row[0] for row in inventory}, 'closed observation fixture inventory changed')
    canonical = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    namespace = {'contextlib': contextlib, 'copy': copy, 'Path': Path,
                 'canonical': canonical, 'digest': sha}
    methods, records = {}, []
    for basename, class_name, names in inventory:
        pin = pins[basename]
        path = Path(pin['path'])
        require(descriptor(path) == pin, 'observation fixture preimage changed')
        raw = path.read_bytes()
        classes = [node for node in ast.parse(raw, filename=str(path)).body
                   if isinstance(node, ast.ClassDef) and node.name == class_name]
        require(len(classes) == 1, 'exact observation fixture class required')
        functions = {node.name: node for node in classes[0].body if isinstance(node, ast.FunctionDef)}
        require(all(name in functions for name in names), 'observation method inventory changed')
        records.append({**pin, 'class': class_name, 'methods': list(names),
                        'method_ast_sha256': {name: sha(ast.dump(functions[name], include_attributes=False).encode())
                                              for name in names}})
        for name in names:
            exec(compile(ast.Module(body=[functions[name]], type_ignores=[]), str(path), 'exec'), namespace)
            methods[name] = namespace[name]
        require(path.read_bytes() == raw, 'observation fixture changed while receiving')
    methods['entitled'] = lambda self: contextlib.nullcontext()
    return type('ExistingDObservationMethods', (), methods), records


def prepare_d_observations(packet, owner, context, source, pending, bridge, *, reused_pair=None):
    tail_class, reused = reused_pair if reused_pair is not None else reused_observation_methods(packet)
    tail = tail_class()
    selected = source._np_selection()
    pointer = selected['pending_owner']
    cap = types.SimpleNamespace(P=pending, provider=source, selected=selected,
        store=Path(pointer['store']), session=pointer['session_id'], owner_id=pointer['owner_id'],
        source=Path(selected['root_source']), sessions=Path(selected['session_root']))
    cap.state = lambda: pending.load(cap.store, cap.session)
    cap.save = lambda state: pending.save(cap.store, state)
    cap.all_records = lambda: pending.read_retained_native_checkpoints_v1(cap.store, cap.session, cap.owner_id)
    retained = cap.all_records()
    tail.cap, tail.P = cap, pending
    tail.records, tail.pins = retained['records'], retained['pins']
    tail.d = copy.deepcopy(tail.records[-1]['boundaries'][1]['scope'])
    tail.child = '33333333-3333-3333-3333-333333333333'
    tail.receipt = packet['receipt_token']
    tail.claim, tail.canonical_owner = owner, context
    binding = pending.attribution(cap.store, cap.session, cap.owner_id)
    require(binding['applicable_continuity_receipt'] == tail.receipt, 'actual HSB R2 binding changed')
    original_loader = source._np_module
    def observed_actual_module(pin, basename, custody=None):
        # Collect only unreachable prior invocation cycles before a fresh load.
        if packet['mode'] == 'finish-d':
            import gc
            gc.collect()
        actual = original_loader(pin, basename, custody)
        if basename == 'route-transaction.py' and not getattr(actual, '_dg18_control_timed', False):
            # Transparent timers return the actual loaded module. No route
            # method, currentness result or held observation is nominated.
            bridge.timed(actual, 'current_controller')
            bridge.timed(actual, '_pure_route_semantics_v1')
            actual._dg18_control_timed = True
        return actual
    source._np_module = observed_actual_module
    route = source._np_module(selected['episode_owner']['module_pin'], 'route-transaction.py',
                              source.selected_custody_v1(None))
    # Receive the actual public OPEN lineage before supplying the constructed
    # D observation data. CAP independently reopens and verifies it for every
    # operation; this read is not passed to production as a credential.
    with route.current_route_observation_v1(context['repo'], context['controller']) as view:
        tail.opening = json.loads(view.opening_bytes())
    require(tail.opening['host_and_scope']['continuity_receipt'] == tail.receipt,
            'actual route changed the received R2 subject')
    # The old isolated native-observation fixture used a noncanonical task
    # label. Preserve its method body, then bind only the explicitly constructed
    # child observation to the task admitted by the actual public OPEN owner.
    original_source_binding = tail.source_binding
    def constructed_source_binding():
        value = original_source_binding()
        value['actual_child_identity']['agent_path'] = (
            selected['root_agent_path'] + '/' + tail.opening['logical_task'])
        return value
    tail.source_binding = constructed_source_binding
    source._as_provider_guard_v1 = lambda runtime: contextlib.nullcontext()
    lifetime = retained['records'][0]['lifetime']
    source._as_capture_v1 = lambda *args: {'schema': 'implementaudit.owned-stdio-live-acquisition.v1',
        **{key: copy.deepcopy(lifetime[key]) for key in ('producer_process', 'host_process', 'connection_id')}}
    pending.scan_source = lambda path, prefix=None, **kw: pending._scan_source_unheld(
        path, prefix, native_cli_version='0.153.4')
    tail.policy = {'descriptor': {'authenticating_source_owner':
                   {'constructed': 'source-bound native D acquisition'}}, 'policy_digest': '4' * 64}
    pending.OBSERVATION.fixed_policy = lambda *args, **kw: tail.policy
    pending.OBSERVATION.fresh_child_boundary = lambda context: context['fresh_child_boundary']
    pending.OBSERVATION.bind_nonprotected_sources = lambda *args: tail.source_binding()
    tail.actual_result = None
    pending.OBSERVATION.actual_result = lambda *args, **kw: copy.deepcopy(tail.actual_result)
    tail.accepted = {'constructed': 'exact native D result accepted by fixed governor observation seam'}
    pending.OBSERVATION.acceptance = lambda *args, **kw: tail.accepted
    tail.acquisition = {'profile': {}, 'origin_validated': True, 'episode_record_bound': True,
        'episode': {'constructed': 'native D source acquisition seam'}, 'terminal_effect_release_qualified': True}
    pending.OBSERVATION.acquire_episode = lambda *args, **kw: copy.deepcopy(tail.acquisition)
    cap.export = copy.deepcopy(packet['accepted_d_export'] if packet['mode'] == 'release'
                               else retained['records'][-1]['export'])
    if packet['mode'] == 'finish-d':
        cap.export['owner']['canonical_route'] = copy.deepcopy(tail.opening['route_current'])
        cap.export['owner']['host_and_scope'] = copy.deepcopy(tail.opening['host_and_scope'])
    cap.export_fixture = tail
    pending.read_selected_accepted_episode_v1 = lambda: copy.deepcopy(cap.export)
    return tail, reused


def execute(packet, bridge):
    if packet['mode'] in ('produce-health', 'rotate', 'rotate-after-pointer-cut', 'ROTATED', 'RECEIVED', 'recover', 'reconcile'):
        return bridge.execute(packet)
    repo = Path(packet['repo']).resolve(strict=True)
    os.chdir(repo)
    for row in packet['source_files'] + packet['reuse_files']:
        require(descriptor(Path(row['path'])) == row, 'terminal child source preimage changed: ' + row['path'])
    owner = None
    try:
        mode = packet['mode']
        if mode in ('finish-d', 'release'):
            import gc
            reused_pair = reused_observation_methods(packet)
            gc.collect()
            owner, context, source, pending_modules = bridge.selected_owner(repo, packet['controller'], packet['nominations'])
            gc.collect()
            helper = source._np_module(source._np_selection()['runtime_helpers']['bounded_source_owner.py'],
                'bounded_source_owner.py', source.selected_custody_v1(None))
            pending = helper.load_dg18_pending_owner_v1((source._np_selection(), source.selected_custody_v1(None)), owner, source)
            gc.collect()
            producer_path = Path(packet['route_producer']['path'])
            require(descriptor(producer_path) == packet['route_producer'], 'actual route producer changed')
            route_producer = load('_dg18_terminal_actual_route_producer', producer_path)
            pointer = source._np_selection()['pending_owner']
            route_args = (repo, repo / 'skills/implementaudit/scripts', Path(pointer['store']),
                          pointer['session_id'], context['controller'])
            if mode == 'finish-d':
                route_open = route_producer.create_required_open(*route_args,
                    logical_task='d-audit')
            else:
                route_open = packet['actual_route_open']
                require(packet['actual_route_completion']['terminal_record']['route_state'] == 'SATISFIED',
                        'actual completed route receipt required')
            actual_select, timed_claims = pending._dg18_selected_claim_v1, {id(owner)}
            def selected_claim(ctx, claim_owner=None):
                started = time.monotonic()
                try:
                    value = actual_select(ctx, claim_owner)
                    selected_claim_owner = value[0]
                    if id(selected_claim_owner) not in timed_claims:
                        for name in ('require_current_generation_join_v1', 'verify_generation', 'archive_retention_guards'):
                            bridge.timed(selected_claim_owner, name)
                        timed_claims.add(id(selected_claim_owner))
                    return value
                finally:
                    bridge.TIMINGS.append({'function': '_dg18_selected_claim_v1',
                                           'seconds': time.monotonic() - started})
            pending._dg18_selected_claim_v1 = selected_claim
            # Use CAP's explicit in-process CLAIM path for this selected caller.
            # Standalone CAP acquisitions keep their own independent loader.
            advance = pending.advance_selected_dg18_d_audit_v1
            def advance_from_claim(stage, **options):
                options.setdefault('claim_owner', owner)
                return advance(stage, **options)
            pending.advance_selected_dg18_d_audit_v1 = advance_from_claim
            bridge.timed(pending, 'advance_selected_dg18_d_audit_v1')
            tail, reused = prepare_d_observations(packet, owner, context, source, pending, bridge, reused_pair=reused_pair)
            gc.collect()
            if mode == 'finish-d':
                tail.finish_d()
                route_complete = route_producer.return_and_complete_constructed(*route_args,
                    opening_record=route_open, evidence_payload={
                        'scope': 'Constructed D child/result/governor data after actual CAP RETURN/JOIN',
                        'D': tail.d, 'pending_revision': tail.cap.state()['revision'],
                        'native_child_executed': False, 'authentic_governor_acceptance': False})
                # Bind the constructed export's route fields to the actual
                # terminal public record before any retained release proof.
                terminal = route_complete['terminal_record']
                canonical_route = tail.cap.export['owner']['canonical_route']
                canonical_route.update({key: terminal[key] for key in canonical_route
                                        if key not in ('ref', 'record_oid', 'controller_record_oid')})
                canonical_route['record_oid'] = route_complete['public_complete']['record_oid']
                tail.reseal(tail.cap.export)
                pending.OBSERVATION.validate_frozen_episode_export_v1(tail.cap.export)
                result = {'accepted_d_export': tail.cap.export,
                          'effects': tail.cap.state()['dg18_maintenance']['effects'],
                          'actual_route_open': route_open, 'actual_route_completion': route_complete,
                          'reused_existing_methods': reused}
            else:
                bridge.timed(owner, 'release_selected_dg18_v1')
                released = owner.release_selected_dg18_v1(pending, owner)
                terminal = owner.read_ref(context['repo'], packet['denial_ref'])
                result = {'released': released, 'terminal_oid': terminal,
                          'first_five_effects': tail.cap.state()['dg18_maintenance']['effects'][:5],
                          'actual_route_open': route_open,
                          'actual_route_completion': packet['actual_route_completion'],
                          'reused_existing_methods': reused}
            require(descriptor(producer_path) == packet['route_producer'], 'actual route producer changed during use')
        elif mode in ('read-retained', 'reseal-governor'):
            owner = load('_dg18_terminal_actual_claim', repo / 'skills/implementaudit/scripts/claim-run-rotation.py')
            context = owner.discover(packet['controller'])
            terminal_oid = owner.read_ref(repo, packet['denial_ref'])
            if mode == 'reseal-governor':
                with owner.rotation_lease(context):
                    terminal = owner.decode_json(owner.read_blob(repo, terminal_oid))
                    require(terminal['operation']['governor_context_evidence'] == 'UNPROVED', 'original governor floor changed')
                    terminal['operation']['governor_context_evidence'] = 'PROVED'
                    terminal['operation']['record_digest'] = sha(owner.canonical({
                        key: value for key, value in terminal['operation'].items() if key != 'record_digest'}))
                    altered = owner.write_blob(context, owner.canonical(terminal))
                    updates = owner.retention_updates(context, [altered])
                    updates[packet['denial_ref']] = (altered, terminal_oid)
                    owner.update_refs(context, updates, owner.owner_guards(context, owner.authorities(context)))
                    result = {'original_terminal_oid': terminal_oid, 'altered_terminal_oid': altered,
                              'constructed_adverse_only': True}
            else:
                retained = owner.projection_helper()._hot_projection_module.read_retained_dg18_discharge_v1(
                    owner, context, terminal_oid)
                require(retained['status'] == 'DG18_MAINTENANCE_DISCHARGED', 'retained discharge missing')
                require((retained['canonical_currentness'], retained['effect_entitlement']) == ('NONE', 'NONE'),
                        'historical discharge promoted authority')
                result = {'retained': retained, 'terminal_oid': terminal_oid}
        else:
            raise AssertionError('closed terminal child mode required')
        return result
    finally:
        if owner is not None and owner._NATIVE_PRIVATE_PROFILE_V1 is not None:
            for held in reversed(owner._NATIVE_PRIVATE_PROFILE_V1[2]):
                held.close()
        for row in packet['source_files'] + packet['reuse_files']:
            require(descriptor(Path(row['path'])) == row, 'terminal child source postimage changed: ' + row['path'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet', type=Path, required=True)
    parser.add_argument('--result', type=Path, required=True)
    args = parser.parse_args()
    require(sys.platform.startswith('linux'), 'raw KiB qualification is Linux-only')
    packet = json.loads(args.packet.read_bytes())
    require(descriptor(Path(__file__).resolve()) == packet['terminal_consumer'],
            'exact terminal consumer changed')
    require(descriptor(Path(packet['bridge_consumer']['path'])) == packet['bridge_consumer'],
            'exact bridge consumer changed')
    bridge = load('_dg18_terminal_bridge_consumer', Path(packet['bridge_consumer']['path']))
    require(packet['constructed_scanner_cli_version'] == '0.153.4',
            'only the declared old observation fixture dialect is supported')
    original_selected = bridge.selected_owner
    def selected_with_original_observation_shape(*args, **kwargs):
        owner, context, source, modules = original_selected(*args, **kwargs)
        original_loader = source._np_module
        def module(pin, basename, custody=None):
            actual = original_loader(pin, basename, custody)
            if basename == 'compaction-audit-pending.py':
                actual.scan_source = lambda path, prefix=None, **kw: actual._scan_source_unheld(
                    path, prefix, native_cli_version='0.153.4')
            return actual
        source._np_module = module
        return owner, context, source, modules
    bridge.selected_owner = selected_with_original_observation_shape
    started, code = time.monotonic(), 0
    try:
        result = {'result': execute(packet, bridge)}
    except BaseException as error:
        import traceback
        code, result = 1, {'error': traceback.format_exc()}
        if hasattr(error, 'commands'):
            result['actual_refused_route_commands'] = error.commands
    import resource
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if not (type(peak) is int and 0 < peak <= 65536):
        code = 1
        result['resource_error'] = 'raw peak exceeded unchanged 65536 KiB bound'
    result.update(schema='dg18.constructed-terminal-child.v1', mode=packet['mode'],
        actual_pid=os.getpid(), raw_peak_rss_kib=peak, wall_seconds=time.monotonic() - started,
        returncode=code, native_execution=False, model_turns=0, acceptance_awards=0,
        helper_source=descriptor(Path(__file__).resolve()),
        scope='FRESH_EXEC_ACTUAL_TERMINAL_OWNERS_WITH_DECLARED_D_OBSERVATIONS',
        observation_fixture_cli_version='0.153.4', observation_profile_0174_qualified=False,
        observed_real_call_timings=bridge.TIMINGS, interruption=bridge.INTERRUPTION)
    with args.result.open('x') as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write('\n')
    print(json.dumps(result, sort_keys=True), flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
