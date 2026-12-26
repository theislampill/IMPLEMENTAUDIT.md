#!/usr/bin/env python3
"""Fresh-process mechanical bridge consumer; never a native execution instrument.

The exact selected CLAIM/CSO/CAP implementations execute. Only explicitly
constructed native PID/Event observations, the already-qualified CAP scanner
acquisition seam, private unreceived entitlement, and the existing POSIX Git
routing adapter are nominated. No tokenizer, canonical generation, archive,
retention, lease, ref/CAS, admission or resource guard is replaced.
"""
from __future__ import annotations
import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import types

sys.dont_write_bytecode = True
TIMINGS = []
INTERRUPTION = None


def timed(module, name):
    original = getattr(module, name)
    def observed(*args, **kwargs):
        started = time.monotonic()
        try:
            return original(*args, **kwargs)
        finally:
            TIMINGS.append({'function': name, 'seconds': time.monotonic() - started})
    setattr(module, name, observed)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def descriptor(path):
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def install_process_and_event_nominations(owner, nominations, *, producer=False):
    """Declared fixture identities and sticky file signal; no Windows claim."""
    image = nominations['image']
    producer_identity = nominations['producer']
    host_identity = nominations['host']
    event_root = Path(nominations['event_root'])

    def identity(pid):
        if pid == producer_identity['pid'] or producer and pid == os.getpid():
            return dict(producer_identity)
        if pid == host_identity['pid']:
            return dict(host_identity)
        return {'pid': pid, 'creation_filetime': nominations['executor_birth_base'] + pid,
                'image': image}

    owner.native_process_identity_v1 = identity

    class Signal:
        def __init__(self, reservation_id):
            self.handle = 1
            self.path = event_root / (reservation_id + '.cancelled')
            self.descriptor = {'schema': 'implementaudit.native-cancellation.v1',
                'producer_process': identity(os.getpid()), 'event_handle': 1,
                'reservation_id': reservation_id}

        def signal(self):
            if self.handle is None:
                raise owner.RotationError('CONSTRUCTED_SIGNAL_CLOSED')
            self.path.touch(exist_ok=True)

        def check(self):
            if self.handle is None or self.path.exists():
                raise owner.RotationError('CONSTRUCTED_STICKY_CANCELLATION')

        def close(self):
            self.handle = None

    class Wait:
        def __init__(self, value, expected_producer, reservation_id):
            if (value != {'schema': 'implementaudit.native-cancellation.v1',
                    'producer_process': expected_producer, 'event_handle': 1,
                    'reservation_id': reservation_id}
                    or identity(expected_producer['pid']) != expected_producer):
                raise owner.RotationError('CONSTRUCTED_EVENT_NOMINATION_MISMATCH')
            self.path = event_root / (reservation_id + '.cancelled')
            self.closed = False

        def check(self):
            if self.closed or self.path.exists():
                raise owner.RotationError('CONSTRUCTED_STICKY_CANCELLATION')

        def close(self):
            self.closed = True

    owner.NativeCancellationSignalV1 = Signal
    owner.NativeCancellationWaitV1 = Wait


@contextlib.contextmanager
def posix_git_routing(owner, source, context):
    """Existing POSIX custody methods only, not FreshCanary operation authority."""
    if os.name != 'posix':
        raise RuntimeError('This constructed adapter does not qualify Windows')
    cls = source.FreshCanaryRotationSourceV1
    def ancestry():
        paths = [context['repo'], *context['repo'].parents, context['repo'] / '.git']
        return {str(path): (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)
                for path in paths for info in (path.lstat(),)}
    before = ancestry()
    with contextlib.ExitStack() as held:
        route = types.SimpleNamespace(owner=owner, context=context, held=held)
        route._git_route_v1 = types.MethodType(cls._git_route_v1, route)
        route.verify_git_routing_v1 = types.MethodType(cls.verify_git_routing_v1, route)
        cls._acquire_git_routing_v1(route)
        with owner._CUSTODY.git_scope(context['repo'], owner.fixed_git(), owner.git_environment()) as scope:
            active = owner._CUSTODY._GIT_SCOPE.get()
            old = active._native_ref_custody
            active._native_ref_custody = lambda: route.verify_git_routing_v1(context, active)
            try:
                yield
                route.verify_git_routing_v1(context, active)
            finally:
                after = ancestry()
                changed = {path: {'before': value, 'after': after.get(path)}
                           for path, value in before.items() if after.get(path) != value}
                if changed:
                    print(json.dumps({'scope': 'POSIX_ROUTING_ANCESTOR_BOOKEND_DIAGNOSTIC',
                                      'changed': changed}, sort_keys=True), flush=True)
                active._native_ref_custody = old


def selected_owner(repo, controller, nominations, *, producer=False):
    """Actual fixed owner capture, then named acquisition seams only."""
    owner = load('_dg18_bridge_actual_claim', repo / 'skills/implementaudit/scripts/claim-run-rotation.py')
    context = owner.discover(controller)
    owner._native_selection_v1(context)
    for name in ('require_current_generation_join_v1', 'verify_generation', 'archive_retention_guards'):
        timed(owner, name)
    source = owner._NATIVE_PRIVATE_OWNER_V1
    custody = source.FreshCanaryPosixCustodyV1()
    source.selected_custody_v1 = lambda selected: custody
    original_module = source._np_module
    loaded = []

    def module(pin, basename, selected_custody=None):
        actual = original_module(pin, basename, selected_custody)
        if basename == 'compaction-audit-pending.py':
            # Actual module pin/path/load executed before observation nominations.
            actual.OBSERVATION._nonprotected_source_owner = lambda code: source
            actual.scan_source = lambda path, prefix=None, **kwargs: actual._scan_source_unheld(path, prefix)
            actual._dg18_require_effect_entitlement_v1 = lambda *args: None
            for name in ('_dg18_effect_inventory_v1', '_dg18_joined_rotation_v1', '_dg18_save_effect_v1'):
                timed(actual, name)
            loaded.append(actual)
        return actual

    source._np_module = module
    install_process_and_event_nominations(owner, nominations, producer=producer)
    return owner, context, source, loaded


def _produce_health(owner, context, source, packet):
    """Actual one-shot producer/issuer and fixed v5 READY publication in a fresh interpreter."""
    nominations = packet['nominations']
    host = object.__new__(subprocess.Popen)
    host.pid, host.args = 101, [nominations['image'], 'app-server', '--listen', 'stdio://']
    host.stdin, host.stdout, host.stderr = io.BytesIO(), io.BytesIO(), None
    host.returncode, host._child_created = None, False
    host.poll = lambda: None
    host.terminate = lambda: None
    preparation = owner.NativeInputPreparationV1(context, host)
    preparation._owned_observation = True
    loop = types.SimpleNamespace()
    producer = types.SimpleNamespace(claim=owner, loop=loop,
        source_owner=source, process=host, check=lambda: None)
    loop._live_producer = producer
    preparation._producer = producer
    try:
        registered = preparation.register()
        if registered['status'] != 'INERT_REGISTERED_NO_INPUT_OR_CURRENTNESS':
            raise RuntimeError('Unexpected registration status: ' + str(registered))
        selected = source._np_selection()
        custody = source.selected_custody_v1(selected)
        protocol = source._np_module(selected['runtime_helpers']['bounded_native_reader.py'],
                                     'bounded_native_reader.py', custody)
        helper = source._np_module(selected['runtime_helpers']['bounded_source_owner.py'],
                                   'bounded_source_owner.py', custody)
        protocol.custody = helper.custody = custody
        runtime = (selected, types.SimpleNamespace(held_file=lambda path, *a, **kw: open(path, 'rb')),
                   protocol, helper, None)
        pending = helper.load_dg18_pending_owner_v1((selected, custody), owner, source)
        completion_box = [None]
        helper.read_dg18_health_completion_v1 = lambda *args: copy.deepcopy(completion_box[0])
        source._np_runtime = lambda *args: runtime
        if packet.get('live') is not None:
            live = packet['live']
            source._as_capture_v1 = lambda *args: copy.deepcopy(live)
            source._as_provider_guard_v1 = lambda *args: contextlib.nullcontext()
        episode = copy.deepcopy(packet['episode'])
        source._np_episode = lambda *args: copy.deepcopy(episode)
        Path(packet['registered_path']).write_text(
            json.dumps({'reservation_id': preparation.reservation_id}, sort_keys=True) + '\n')
        accepted = preparation.wait_request()
        nomination = owner._issue_prepared_window_v2(preparation, episode['binding_digest'][7:])
        binding = dict(nomination, turn_id='constructed-bridge-health-turn')
        native = owner.projection_helper().native_inputs_module_v1()
        state = native.WindowStateV2(binding)
        while time.time_ns() // 1000000 <= preparation.accepted_at[0]:
            time.sleep(.001)
        usage = {'inputTokens': 450000, 'outputTokens': 5, 'totalTokens': 450005,
                 'cachedInputTokens': 0, 'cacheWriteInputTokens': 0, 'reasoningOutputTokens': 0}
        state.observe({'method': 'rawResponse/completed', 'params': {
            'threadId': binding['thread_id'], 'turnId': binding['turn_id'],
            'responseId': 'resp_constructed_bridge_health', 'usage': usage}})
        state.observe({'method': 'thread/tokenUsage/updated', 'params': {
            'threadId': binding['thread_id'], 'turnId': binding['turn_id'],
            'tokenUsage': {'last': dict(usage), 'total': dict(usage), 'modelContextWindow': 475000}}})
        state.observe({'method': 'turn/completed', 'params': {
            'threadId': binding['thread_id'],
            'turn': {'id': binding['turn_id'], 'status': 'completed', 'items': []}}})
        grant = owner.decode_json(preparation._window_issued)
        reservation = source.OwnedStdioRotationReservationV1(runtime, state, host, owner, context, grant)
        wire = pending.canonical({'id': 61, 'method': 'turn/start', 'params': {
            'threadId': packet['session'], 'model': binding['host']['model'],
            'input': [{'type': 'text', 'text': 'constructed bounded health request'}]}})
        with pending.hold_selected_dg18_health_request_v1(deadline=time.monotonic() + 20):
            spent = pending.spend_selected_dg18_health_once_v1(wire,
                operation_id=packet['operation_id'],
                selection_sha256=packet['selection_sha256'], lifetime=packet['lifetime'])
            completion_box[0] = {'schema': 'implementaudit.dg18-owned-health-completion.v1',
                'operation_id': packet['operation_id'], 'selection_sha256': packet['selection_sha256'],
                'k3_pin': packet['k3_pin'], 'lifetime': packet['lifetime'],
                'request': spent['health_spend']['request'], 'thread_id': packet['session'],
                'turn_id': binding['turn_id'], 'start_reply': {'id': 61, 'result': {'turn': {'id': binding['turn_id']}}},
                'terminal': copy.deepcopy(state._terminal_receipt), 'closing_read_sha256': 'a' * 64,
                'closing_read_ordinal': 7, 'raw_epoch': 8, 'authority_ceiling': 'NONE'}
            reservation.publish_ready()
            proved = pending.record_selected_dg18_health_proved_v1(runtime, producer,
                source, owner, preparation, deadline=time.monotonic() + 15)
        consumer_done = Path(packet['consumer_done_path'])
        deadline = time.monotonic() + 60
        while not consumer_done.exists():
            if time.monotonic() >= deadline:
                raise RuntimeError('Constructed producer receiver wait expired')
            time.sleep(.01)
        return {'request': accepted, 'health': proved, 'ready_oid': owner.read_ref(
            context['repo'], owner.native_input_revision_refs_v1(context)['source']),
            'context_health_bp': state._health(), 'source_tokens': binding['source_tokens'],
            'source_bytes': binding['source_bytes'], 'reservation_id': preparation.reservation_id}
    finally:
        preparation.close()


def execute(packet):
    global INTERRUPTION
    repo = Path(packet['repo']).resolve(strict=True)
    os.chdir(repo)
    for expected in packet['source_files']:
        if descriptor(Path(expected['path'])) != expected:
            raise RuntimeError('Bridge child source preimage changed: ' + expected['path'])
    mode = packet['mode']
    owner, context, source, pending_modules = selected_owner(
        repo, packet['controller'], packet['nominations'], producer=(mode == 'produce-health'))
    try:
        if mode == 'produce-health':
            result = _produce_health(owner, context, source, packet)
        elif mode in ('rotate', 'rotate-after-pointer-cut'):
            if mode == 'rotate-after-pointer-cut':
                original_update = owner.update_refs
                def after_pointer(*args, **kwargs):
                    global INTERRUPTION
                    result = original_update(*args, **kwargs)
                    updates = args[1]
                    if INTERRUPTION is None and context['pointer_ref'] in updates:
                        INTERRUPTION = {'scope': 'CONSTRUCTED_REPLY_LOSS_AFTER_REAL_POINTER_CAS',
                            'pointer_ref': context['pointer_ref'], 'new_and_expected_old': updates[context['pointer_ref']]}
                        raise RuntimeError('CONSTRUCTED_LOST_REPLY_AFTER_ACTUAL_POINTER_CAS')
                    return result
                owner.update_refs = after_pointer
            with posix_git_routing(owner, source, context):
                result = owner.run_canonical_rotation_v1(context, context['run_root'] / 'owner-map.json',
                    owner._selected_or_contract(context, owner.projection_helper()),
                    tokenizer_encoding=Path(packet['tokenizer_encoding']), native_input=True)
        elif mode == 'recover':
            result = owner.recover_rotation_v1(context)
        elif mode in ('ROTATED', 'RECEIVED'):
            helper = source._np_module(source._np_selection()['runtime_helpers']['bounded_source_owner.py'],
                                       'bounded_source_owner.py', source.selected_custody_v1(None))
            pending = helper.load_dg18_pending_owner_v1((source._np_selection(), source.selected_custody_v1(None)),
                                                       owner, source)
            result = pending.receive_selected_dg18_rotation_v1(mode, claim_owner=owner)
        elif mode == 'reconcile':
            result = owner.reconcile_native_publication_v1(context, packet['reservation_id'])
        else:
            raise RuntimeError('Closed bridge child mode required')
        for expected in packet['source_files']:
            if descriptor(Path(expected['path'])) != expected:
                raise RuntimeError('Bridge child source postimage changed: ' + expected['path'])
        return result
    finally:
        if owner._NATIVE_PRIVATE_PROFILE_V1 is not None:
            for held in reversed(owner._NATIVE_PRIVATE_PROFILE_V1[2]):
                held.close()


def main():
    if sys.platform != 'linux':
        raise SystemExit('Constructed Linux bridge consumer; other platforms are not qualified')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet', type=Path, required=True)
    parser.add_argument('--result', type=Path, required=True)
    args = parser.parse_args()
    packet = json.loads(args.packet.read_bytes())
    started = time.monotonic()
    code = 0
    try:
        result = {'result': execute(packet)}
    except BaseException:
        import traceback
        code = 1
        result = {'error': traceback.format_exc()}
    import resource
    result.update(schema='dg18.constructed-bridge-child.v1', mode=packet['mode'],
        actual_pid=os.getpid(), raw_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        wall_seconds=time.monotonic() - started, returncode=code,
        native_qualification=False, scope='FRESH_EXEC_ACTUAL_OWNERS_WITH_DECLARED_NATIVE_NOMINATIONS',
        helper_source=descriptor(Path(__file__).resolve()), observed_real_call_timings=TIMINGS,
        interruption=INTERRUPTION)
    with args.result.open('x') as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write('\n')
    print(json.dumps(result, sort_keys=True), flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
