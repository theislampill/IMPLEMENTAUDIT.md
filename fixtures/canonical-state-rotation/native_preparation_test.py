"""Constructed preparation controls; no native host, grant or canonical authority."""
import importlib.util
import contextlib
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / 'skills/implementaudit/scripts'
SOURCE_TEMPLATE = REPO / 'source-peers/native-runtime/skills/implementaudit/scripts/compaction-source-owner-codex-app.py'
OR_SOURCE_TEMPLATE = REPO / 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py'
spec = importlib.util.spec_from_file_location('preparation_claim_under_test', SCRIPTS / 'claim-run-rotation.py')
owner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = owner
spec.loader.exec_module(owner)


class PreparationControls(unittest.TestCase):
    def test_named_stage_distinct_grant(self):
        driver = _preparation_fixture_load('stage_scope', OR_SOURCE_TEMPLATE.with_name('owned_stdio_or_start.py'))
        repo = Path.cwd()
        ctx = dict(repo=repo, controller='holder', claim_id='claim', run_root_identity='root')
        holder = mock.Mock()
        holder.native_process_identity_v1.return_value = 'process'
        holder.git.return_value = b'hash'
        grant = dict(operation='operation', owner_decision_locator='decision', operator='operator',
                     runner_process='process', runner_template=None, subject=dict(repository=str(repo),
                     controller='holder', claim_id='claim', run_root_identity='root'), candidate='hash',
                     tree='hash', expected_old={}, receipt_token=None, binary=None, profile=None,
                     profile_config=None, producer_pins=None, initialize={}, initial_guard_sha256='digest',
                     expires_at_ms=123, maximum_seconds=10, thread_start=dict(cwd=str(repo), model='m',
                     modelProvider='p', sandbox='read-only', approvalPolicy='never', experimentalRawEvents=True))
        with mock.patch.object(driver, '_check_initial') as initial:
            for schema in (driver._INITIAL_STAGE, driver._NAMED_INITIAL):
                for named in (False, True):
                    effect = 'ONE_' + ('NAMED_' if named else '') + 'OR_STARTUP_WITHOUT_MODEL_OR_ROTATION'
                    current = dict(grant, schema=schema, effect=effect)
                    if named == (schema == driver._NAMED_INITIAL):
                        driver._validate_scope(holder, ctx, current)
                    else:
                        with self.assertRaisesRegex(ValueError, 'GRANT_SCOPE'):
                            driver._validate_scope(holder, ctx, current)
            self.assertEqual(initial.call_count, 2)

    def test_named_stage_wait_uses_one_deadline(self):
        driver = _preparation_fixture_load('stage_wait', OR_SOURCE_TEMPLATE.with_name('owned_stdio_or_start.py'))
        loop = mock.MagicMock()
        loop.ledger._startup_name = 'requested'
        loop._budget.return_value = 0.5
        def announce(remaining):
            self.assertEqual(remaining, 0.5)
            loop.ledger._startup_name = 'announced'
        loop._condition.wait.side_effect = announce
        driver._await_startup_name(loop, 17)
        self.assertEqual(loop._budget.call_args_list, [mock.call(17), mock.call(17)])
        loop.ledger._startup_name = 'requested'
        loop._condition.wait.side_effect = None
        loop._budget.side_effect = [0.25, TimeoutError('deadline')]
        with self.assertRaises(TimeoutError):
            driver._await_startup_name(loop, 18)
        loop._check.side_effect = EOFError('closed')
        with self.assertRaises(EOFError):
            driver._await_startup_name(loop, 19)
        loop.call.assert_not_called()

    def test_named_stage_ledger(self):
        import queue
        source = _preparation_fixture_load('stage_name_source', OR_SOURCE_TEMPLATE)
        name = 'DG18 owned startup'
        def start():
            ledger = source.OwnedStdioQuiescenceV1(queue.Queue())
            ledger.before_send(dict(method='initialize', id=1, params={}))
            ledger.after_record(dict(id=1, result={}))
            ledger.before_send(dict(method='initialized'))
            ledger.before_send(dict(method='thread/start', id=2, params={}))
            ledger.after_record(dict(id=2, result=dict(thread=dict(id='T'))))
            return ledger
        request = dict(method='thread/name/set', id=3, params=dict(threadId='T', name=name))
        notice = dict(method='thread/name/updated', params=dict(threadId='T', threadName=name))
        read = dict(method='thread/read', id=4, params=dict(threadId='T', includeTurns=False))
        for case in ('ok', 'unarmed', 'wrong', 'duplicate', 'foreign', 'changed', 'late', 'missing', 'reply', 'overlap'):
            with self.subTest(case=case):
                ledger = start()
                if case != 'unarmed':
                    ledger.arm_startup_name('T')
                with (contextlib.nullcontext() if case == 'ok' else self.assertRaises(source.QuiescenceRefusal)):
                    ledger.before_send(request if case != 'wrong' else dict(request, params=dict(threadId='T', name='other')))
                    if case == 'overlap':
                        ledger.before_send(read)
                    ledger.after_record(dict(id=3, result={'extra':1} if case == 'reply' else {}))
                    if case != 'missing':
                        ledger.after_record(notice if case != 'foreign' else dict(notice, params=dict(threadId='U', threadName=name)))
                    if case == 'duplicate':
                        ledger.after_record(notice)
                    ledger.before_send(read)
                    ledger.after_record(dict(id=4, result=dict(thread=dict(id='T', name='other' if case == 'changed' else name))))
                    if case == 'late':
                        ledger.arm_startup_name('T')
                    self.assertEqual(ledger._startup_name, 'verified')

    def test_initial_stage_guard_profiles(self):
        driver = _preparation_fixture_load('initial_native', OR_SOURCE_TEMPLATE.with_name('owned_stdio_or_start.py'))
        # The reader admits only a whole typed canonical-pair v2 file (exact frame,
        # complete body and payload schema), so build on the shared R0039 typed source.
        factory = _preparation_fixture_load('initial_guard_pair_factory',
                                            Path(__file__).with_name('protected_projection_v2_test.py'))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for case in ('valid', 'absent', 'crossed'):
                prev = {}
                bodies = factory.fixture_bodies()
                rows = ['## Current phase', '| Phase | ' + ('other' if case == 'crossed' else 'work') + ' |',
                        '| Status | open |', '| Next action | read |']
                # Without a native profile only the typed status vocabulary is admitted.
                bodies['STATE']['payload']['continuation']['value'].update(
                    phase='work', status='BLOCKED' if case == 'absent' else 'open', next_action='read')
                for role in ('STATE', 'ROADMAP'):
                    if case != 'absent':
                        bodies[role]['payload']['native_guards'] = dict(owner=role+'.md', value=dict(
                            schema_version='implementaudit.native-guard-profile.v1', lines=rows))
                pair = factory.render_pair(bodies)
                for role in ('STATE', 'ROADMAP'):
                    raw = pair[role]
                    (root / (role+'.md')).write_bytes(raw)
                    prev[role.lower()+'_sha256'] = hashlib.sha256(raw).hexdigest()
                if case == 'valid':
                    driver._initial_profiles(owner, dict(run_root=root), prev)
                    with self.assertRaisesRegex(ValueError, 'GUARD_PAIR_CHANGED'):
                        driver._initial_profiles(owner, dict(run_root=root), dict(prev, state_sha256='0'*64))
                else:
                    with self.assertRaisesRegex(Exception, 'PROFILE_UNSUPPORTED' if case == 'absent' else 'Current phase Phase'):
                        driver._initial_profiles(owner, dict(run_root=root), prev)

    def test_initial_stage_requires_selected_typed_preimage(self):
        driver = _preparation_fixture_load('initial_pre_pointer', OR_SOURCE_TEMPLATE.with_name('owned_stdio_or_start.py'))
        ctx = dict(controller='holder', controller_oid='a'*40, claim_id='b'*32,
                   run_root_identity='.IMPLEMENTAUDIT/runs/test-Ab12Cd')
        old = dict(controller=ctx['controller_oid'], pointer=None, marker=None, invalidation=None)
        previous = dict(ctx, head='c'*40, tree='d'*40, receipt_ref='refs/test/G0001',
                        receipt_oid='e'*40, receipt_schema='implementaudit.continuity-receipt.v2',
                        pointer_oid=None, migration_marker_oid=None, invalidation_oid='none')
        snapshot = dict(schema='implementaudit.pre-pointer-guard-read.v1', predecessor=previous,
                        artifacts={'graph':'f'*64}, owner_map_sha256='a'*64)
        grant = dict(expected_old=old, candidate=previous['head'], tree=previous['tree'],
                     receipt_token=previous['receipt_ref']+'@'+previous['receipt_oid'],
                     initial_guard_sha256=hashlib.sha256(owner.canonical(snapshot)).hexdigest())
        profiles = mock.patch.object(driver, '_initial_profiles')
        profiles.start()
        self.addCleanup(profiles.stop)
        holder = mock.Mock(canonical=owner.canonical)
        holder.resolve_pre_pointer_guards.return_value = snapshot
        holder.authorities.return_value = old
        driver._check_initial(holder, ctx, grant)
        for change in (dict(marker='a'*40), dict(pointer='a'*40), dict(invalidation='b'*40),
                       dict(controller='c'*40)):
            holder.authorities.side_effect = [old, dict(old, **change)]
            with self.assertRaisesRegex(ValueError, 'INITIAL_BINDING_CHANGED'):
                driver._check_initial(holder, ctx, grant)
        holder.authorities.side_effect = None
        for change in (dict(artifacts={}), dict(owner_map_sha256='b'*64),
                       dict(predecessor=dict(previous, receipt_oid='f'*40))):
            holder.resolve_pre_pointer_guards.return_value = dict(snapshot, **change)
            with self.assertRaisesRegex(ValueError, 'INITIAL_BINDING_CHANGED'):
                driver._check_initial(holder, ctx, grant)
        holder.resolve_pre_pointer_guards.side_effect = RuntimeError('typed root refused')
        with self.assertRaisesRegex(RuntimeError, 'typed root refused'):
            driver._check_initial(holder, ctx, grant)
        holder.require_current_generation_join_v1.assert_not_called()

    def test_or_stage_a_requires_fixed_grant_before_start(self):
        driver = _preparation_fixture_load('or_stage_a_startup', OR_SOURCE_TEMPLATE.with_name('owned_stdio_or_start.py'))
        with mock.patch.object(driver.subprocess, 'Popen') as start:
            with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_GRANT_UNSELECTED'):
                with driver.open_owned_or_stage_a_v1(None, None, None, emit=mock.Mock()):
                    self.fail('an unselected Stage A yielded an interval')
            start.assert_not_called()

    @unittest.skipUnless(os.name == 'nt', 'Windows startup caller, inert host seam')
    def test_or_stage_a_holds_one_pipe_pair_and_refuses_replay(self):
        for named in (False, True):
            with self.subTest(named=named):
                self._stage_interval(named)

    def _stage_interval(self, named):
        driver = _preparation_fixture_load('or_stage_a_interval', OR_SOURCE_TEMPLATE.with_name('owned_stdio_or_start.py'))
        with tempfile.TemporaryDirectory(prefix='or-stage-a-inert-') as scratch:
            root = Path(scratch).resolve()
            profile = root / 'profile'
            profile.mkdir()
            config = profile / 'config.toml'
            config.touch()
            sessions = profile / 'sessions'
            sessions.mkdir()
            thread = '11111111-1111-1111-1111-111111111111'
            rollout = sessions / ('rollout-' + thread + '.jsonl')
            if not named:
                rollout.touch()
            source = mock.Mock(__file__=str(OR_SOURCE_TEMPLATE))
            descriptor = {'schema': 'implementaudit.codex-observation-selection.v1',
                          'grammar_id': 'codex-app-server-0.174.0-windows-owned-stdio-v1', 'compatibility_sha256': '5' * 64}
            # Constructed admission result of the CSO's pure validator (its own controls are separate).
            source.require_owned_stdio_release_v1.return_value = {
                'cli_version': '0.175.0', 'compatibility_sha256': '5' * 64, 'observation_profile': descriptor,
                'config_contract': 'DG18-OWNED-STDIO-CONFIG-V2'}
            source.owned_stdio_observation_grammar_v1.return_value = descriptor['grammar_id']
            producer = source.own_live_stdio_process_v1.return_value
            binary = {'path': str(root / 'inert.exe'), 'bytes': 123, 'sha256': '3' * 64}
            producer.process_identity = {'image': binary['path']}
            facts = {'source_path': str(rollout), 'thread_id': thread, 'wire_prefix_sha256': '7' * 64,
                     'wire_prefix_bytes': 1}
            def host(method, params, deadline):
                if method == 'thread/name/set':
                    self.assertTrue(named)
                    self.assertEqual(params, {'threadId': thread, 'name': 'DG18 owned startup'})
                    producer.loop.ledger.arm_startup_name.assert_called_once_with(thread)
                    self.assertFalse(rollout.exists())
                    producer.loop._condition = threading.Condition()
                    producer.loop.ledger._startup_name = 'announced'
                    rollout.touch()
                    return {}
                if method == 'config/read':
                    self.assertEqual(params, {'cwd': str(root / 'repo'), 'includeLayers': True})
                    return {'config': {}, 'origins': {}, 'layers': []}
                return {'thread': {'id': thread, 'name': 'DG18 owned startup' if named else None}}
            producer.loop.call.side_effect = host
            producer.loop.live_acquisition_facts_v1.return_value = facts
            claim = mock.Mock(__file__=str(SCRIPTS / 'claim-run-rotation.py'))
            predecessor = {'pointer': 'preimage', 'marker': 'marker'}
            claim.managed.return_value = predecessor
            grant = {'operation': 'fixture', 'expected_old': predecessor, 'binary': binary,
                     'profile': str(profile), 'profile_config': {'path': str(config)},
                     'runner_template': driver._runner_template(Path(driver.__file__).read_bytes()),
                     'producer_pins': {kind: {'path': str(path)} for kind, path in {
                         'source_owner': OR_SOURCE_TEMPLATE, 'loop': OR_SOURCE_TEMPLATE.with_name('owned_stdio_loop.py'),
                         'helper': OR_SOURCE_TEMPLATE.with_name('bounded_source_owner.py'),
                         'claim': Path(claim.__file__)}.items()},
                     'initialize': {'clientInfo': {'name': 'inert'}}, 'thread_start': {'cwd': str(root / 'repo')},
                     'expires_at_ms': time.time_ns() // 1_000_000 + 10000, 'maximum_seconds': 9,
                     'schema': 'implementaudit.or-owned-stdio-stage-a.v3',
                     'native_compatibility': {'constructed': 'record passed verbatim to the CSO'}}
            if named:
                grant.update(schema='implementaudit.or-owned-stdio-stage-a.named-initial-v2',
                             effect='ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION')
            receipt_pin = {'path': str(root / 'installation-receipt.json'), 'bytes': 1, 'sha256': '4' * 64}
            claim.decode_json.return_value = grant
            claim.canonical.return_value = b'fixture'
            claim.PinnedFile.return_value.__enter__ = mock.Mock(return_value=mock.Mock())
            claim.PinnedFile.return_value.__exit__ = mock.Mock(return_value=False)
            claim.PinnedFile.return_value.__enter__.return_value.read.return_value = Path(driver.__file__).read_bytes()
            with mock.patch.object(driver, 'OR_STAGE_A_GRANT_PIN', {'fixture': True}), \
                    mock.patch.object(driver, '_runner_template', return_value=grant['runner_template']), \
                    mock.patch.object(driver, '_held_pin', return_value=(mock.Mock(), b'# inert held config\n')), \
                    mock.patch.object(driver, '_held_image', return_value=(
                        mock.Mock(), Path(binary['path']), {k: binary[k] for k in ('bytes', 'sha256')})),                     mock.patch.object(driver, '_held_installation_receipt', side_effect=[
                        ValueError('OR_STAGE_A_INSTALLATION_RECEIPT_CHANGED'), (mock.Mock(), receipt_pin)]),                     mock.patch.object(driver, '_startup_requirements', return_value={'requirements': {}}), \
                    mock.patch.object(driver, '_check_initial'), mock.patch.object(driver, '_validate_scope'), \
                    mock.patch.object(driver.subprocess, 'Popen') as start:
                # The held installation receipt differs from its pin: refused before the attempt and any spawn.
                with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_INSTALLATION_RECEIPT_CHANGED'):
                    with driver.open_owned_or_stage_a_v1(claim, source, {'repo': root / 'repo'}, emit=mock.Mock()):
                        self.fail('stale image launched')
                start.assert_not_called()
                self.assertFalse((profile / '.or-stage-a-start-fixture').exists())
                with driver.open_owned_or_stage_a_v1(claim, source, {'repo': root / 'repo'}, emit=mock.Mock()) as live:
                    # The launcher adds only the value-free materialisation flag (the rollout exists here).
                    self.assertEqual(live, (producer, dict(facts, source_materialized_at_startup=True)))
                    self.assertIs(source.own_live_stdio_process_v1.call_args.args[0], start.return_value)
                    argv, = start.call_args.args
                    self.assertEqual(argv, [binary['path'], '--disable', 'hooks', '--disable', 'plugins', '--disable',
                                            'apps', '-c', 'notify=[]', 'app-server', '--strict-config', '--listen',
                                            'stdio://'])
                    self.assertEqual([call.args[0] for call in producer.loop.call.call_args_list],
                                     ['initialize', 'config/read', 'thread/start'] + (['thread/name/set'] if named else [])
                                     + ['thread/read'])
                    self.assertTrue((profile / '.or-stage-a-admission-fixture.json').exists())
                    producer.loop.notify.assert_called_once()
                    producer.loop.close.assert_not_called()
                producer.loop.close.assert_called_once()
                producer.finish.assert_called_once_with()
                with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_ALREADY_ATTEMPTED'):
                    with driver.open_owned_or_stage_a_v1(claim, source, {'repo': root / 'repo'}, emit=mock.Mock()):
                        self.fail('Stage A reused the spent operation marker')
                start.assert_called_once()

    def test_prospective_rotation_source_leaves_c02_materializer_peers_exact(self):
        manifests = json.loads((REPO / 'source-peers/native-runtime/SOURCE_MANIFEST.json').read_bytes())
        for name in ('compaction-source-owner-codex-app.py', 'owned_stdio_loop.py'):
            with self.subTest(name=name):
                historical = SOURCE_TEMPLATE.with_name(name)
                relative = historical.relative_to(REPO).as_posix()
                row, = (entry for entry in manifests['files'] if entry['path'] == relative)
                frozen = historical.read_bytes()
                self.assertEqual((len(frozen), hashlib.sha256(frozen).hexdigest()),
                                 (row['bytes'], row['sha256']))
                self.assertNotEqual(frozen, OR_SOURCE_TEMPLATE.with_name(name).read_bytes())

    def test_selected_prospective_template_reaches_the_required_live_host_gate(self):
        fixture = PortableFactoryLoaderControls()
        fixture.stack = self.enterContext(contextlib.ExitStack())
        fixture.prepare_fixture(OR_SOURCE_TEMPLATE.read_bytes(), selected_source=OR_SOURCE_TEMPLATE)
        fixture.producer.source_owner = fixture.source
        # The prospective template is R2. A historical selection must not admit it.
        selected = fixture.claim._native_selection_v1(fixture.context)
        with mock.patch.object(fixture.source, 'OWNED_STDIO_SELECTION_PIN', {'fixture': True}), \
                mock.patch.object(fixture.source, '_np_selection', return_value=fixture.runtime[0]):
            with self.assertRaisesRegex(fixture.claim.RotationError, 'differs from its selected dependency closure'):
                fixture.source.prepare_owned_rotation_observation_v1(
                    fixture.runtime, fixture.producer, fixture.claim, fixture.context)
        selected['source_owner'] = 'codex-owned-stdio-canonical-episode-public-source-v1'
        with mock.patch.object(fixture.source, 'OWNED_STDIO_SELECTION_PIN', {'fixture': True}), \
                mock.patch.object(fixture.source, '_np_selection', return_value=fixture.runtime[0]):
            with self.assertRaisesRegex(fixture.claim.RotationError, 'differs from its selected dependency closure'):
                fixture.source.prepare_owned_rotation_observation_v1(
                    fixture.runtime, fixture.producer, fixture.claim, fixture.context)
        selected['source_owner'] = 'codex-owned-stdio-window-v2'
        with mock.patch.object(fixture.source, 'OWNED_STDIO_SELECTION_PIN', {'fixture': True}), \
                mock.patch.object(fixture.source, '_np_selection', return_value=fixture.runtime[0]):
            with self.assertRaisesRegex(fixture.claim.RotationError, 'requires the existing live owned host'):
                fixture.source.prepare_owned_rotation_observation_v1(
                    fixture.runtime, fixture.producer, fixture.claim, fixture.context)
        fixture.producer.check.assert_called_once_with()

    def test_prospective_factory_preserves_selected_source_identity(self):
        from native_input_adapter_test import binding

        source = _preparation_fixture_load('rotation_factory_source', OR_SOURCE_TEMPLATE)
        helper = mock.Mock()
        helper.load_live_claim_v1.return_value = owner
        evidence = binding()
        runtime = ({'root_thread_id': evidence['thread_id'], 'profile_id': source.OWNED_STDIO_PROFILE},)
        pins = dict.fromkeys(('helper', 'runner', 'loop', 'claim'))
        pins['source_owner'] = {'path': str(OR_SOURCE_TEMPLATE)}
        process = object()
        emit = mock.Mock()

        def construct(child, source_owner, claim, retained_pins, **kwargs):
            self.assertIs(child, process)
            self.assertIs(claim, owner)
            self.assertIs(retained_pins, pins)
            self.assertIs(kwargs['emit'], emit)
            producer = types.SimpleNamespace(source_owner=source_owner, claim=claim, loop=mock.Mock())
            producer.loop._live_producer = producer
            return producer

        helper.OwnedStdioLiveProducerV1.side_effect = construct
        with mock.patch.object(source, '_np_module', return_value=helper), \
                mock.patch.object(source, 'OWNED_STDIO_SELECTION_PIN', {'fixture': True}), \
                mock.patch.object(source, '_np_selection', return_value=runtime[0]), \
                mock.patch.object(owner, 'native_preparation_for_owned_stdio_v1') as prepare:
            producer = source.own_live_stdio_process_v1(process, pins, emit=emit)
            context = object()
            self.assertIs(source.prepare_owned_rotation_observation_v1(runtime, producer, owner, context),
                          prepare.return_value)
            prepare.assert_called_once_with(runtime, producer, context, source.__file__,
                                            owned_observation=True)
            preparation = object.__new__(owner.NativeInputPreparationV1)
            preparation._owned_observation = True
            preparation._producer = producer
            preparation.context = context
            preparation.request = {key: evidence[key] for key in ('subject', 'source_bytes', 'source_tokens')}
            preparation.accepted_at = 1
            preparation._check = mock.Mock()
            with mock.patch.object(owner, '_native_preparation_producer_v1', return_value=preparation):
                state = source.arm_prepared_rotation_input_v1(runtime, producer, owner, preparation, evidence)
                producer.loop.arm_rotation_observation_v1.assert_called_once_with(state)
                nomination = dict(evidence)
                del nomination['turn_id']
                params = {'threadId': nomination['thread_id']}
                source.arm_next_prepared_rotation_input_v1(runtime, producer, owner, preparation, params, nomination)
                producer.loop.arm_next_rotation_observation_v1.assert_called_once_with(
                    params, nomination, type(state))
                with self.assertRaisesRegex(ValueError, 'DIFFERS_FROM_PREPARED_REQUEST'):
                    source.arm_next_prepared_rotation_input_v1(runtime, producer, owner, preparation, params,
                                                              dict(nomination, source_bytes=0))
                producer.loop.arm_next_rotation_observation_v1.assert_called_once()
                substitute = source.own_live_stdio_process_v1(process, pins, emit=emit)
                with self.assertRaisesRegex(ValueError, 'ROTATION_REQUIRES_SELECTED_PRODUCER_AND_ACCEPTED_REQUEST'):
                    source.arm_prepared_rotation_input_v1(runtime, substitute, owner, preparation, evidence)
                substitute.loop.arm_rotation_observation_v1.assert_not_called()
                with mock.patch.object(source, 'OWNED_STDIO_SELECTION_PIN', None):
                    with self.assertRaisesRegex(ValueError, 'ROTATION_REQUIRES_SELECTED_PRODUCER_AND_ACCEPTED_REQUEST'):
                        source.arm_prepared_rotation_input_v1(runtime, producer, owner, preparation, evidence)
            producer.source_owner = types.SimpleNamespace(**vars(source))
            with self.assertRaisesRegex(ValueError, 'ROTATION_REQUIRES_SELECTED_PRODUCER'):
                source.prepare_owned_rotation_observation_v1(runtime, producer, owner, context)
            prepare.assert_called_once()

    def test_c02_capture_grant_binds_template_without_a_hash_cycle(self):
        path = SOURCE_TEMPLATE.with_name('owned_stdio_capture.py')
        driver = _preparation_fixture_load('c02_capture_template_binding', path)
        template = path.read_bytes()
        unselected = b'C02_CAPTURE_GRANT_PIN = None'
        self.assertEqual(template.count(unselected), 1)
        pin = {'path': 'C:/fixture/selected-grant.json', 'bytes': 40, 'sha256': 'a' * 64}
        selected = template.replace(unselected, b'C02_CAPTURE_GRANT_PIN = ' + repr(pin).encode())
        self.assertEqual(driver.normalized_runner_source(selected, pin), template)
        self.assertNotEqual(hashlib.sha256(selected).digest(), hashlib.sha256(template).digest())
        with self.assertRaisesRegex(ValueError, 'C02_CAPTURE_RUNNER_PIN'):
            driver.normalized_runner_source(selected, dict(pin, sha256='b' * 64))

    def test_c02_capture_driver_refuses_unselected_launch_before_effect(self):
        driver = _preparation_fixture_load('c02_capture_driver', SOURCE_TEMPLATE.with_name('owned_stdio_capture.py'))
        with mock.patch.object(subprocess, 'Popen') as spawn:
            with self.assertRaisesRegex(ValueError, 'C02_CAPTURE_GRANT_UNSELECTED'):
                with driver.open_c02_capture_v1(None, None, emit=lambda _event: None):
                    self.fail('an unselected driver opened a process')
            spawn.assert_not_called()

    def test_c02_owned_transport_keeps_terminal_fence_on_one_process(self):
        source, _ = _preparation_fixture_support()
        loop_path = SOURCE_TEMPLATE.with_name('owned_stdio_loop.py')
        transport = _preparation_fixture_load('c02_owned_stdio_transport', loop_path)
        child = r"""
import json, os, sys, time
from pathlib import Path
def send(value):
    print(json.dumps(value), flush=True)
for line in sys.stdin:
    m = json.loads(line)
    method = m['method']
    if method == 'initialized':
        continue
    if method in {'thread/start', 'thread/read'}:
        result = {'thread': {'id': 'c02-fixture-thread', 'path': '/fixture/source.jsonl'}, 'model': 'fixture'}
    elif method == 'turn/start':
        result = {'turn': {'id': 'c02-fixture-turn'}}
    else:
        result = {}
    send({'id': m['id'], 'result': result})
    if method == 'turn/start':
        send({'method': 'turn/completed', 'params': {
            'threadId': 'c02-fixture-thread', 'turn': {'id': 'c02-fixture-turn', 'status': 'completed'}}})
    if method == 'thread/read':
        while not Path(sys.argv[1]).exists():
            time.sleep(.01)
        send({'method': 'unexpected/ingress', 'params': {'threadId': 'different-thread'}})
"""
        with tempfile.TemporaryDirectory(prefix='c02-live-fence-') as directory:
            trigger = Path(directory) / 'advance'
            with subprocess.Popen([sys.executable, '-I', '-B', '-c', child, str(trigger)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
                loop = transport.OwnedStdioLoop(process, source, emit=lambda event: None, mode='strict')
                try:
                    deadline = time.monotonic() + 10
                    loop.call('initialize', {}, deadline)
                    loop.notify('initialized', {}, deadline)
                    loop.call('thread/start', {'cwd': directory, 'experimentalRawEvents': True}, deadline)
                    loop.call('turn/start', {'threadId': 'c02-fixture-thread'}, deadline)
                    loop.wait_terminal('c02-fixture-turn', deadline)
                    loop.call('thread/read', {'threadId': 'c02-fixture-thread'}, deadline)
                    fence = loop.ledger.acquire()
                    self.assertEqual(fence.turn_id, 'c02-fixture-turn')
                    self.assertEqual(loop.live_acquisition_facts_v1()['source_path'], '/fixture/source.jsonl')
                    self.assertIs(loop.process, process)
                    trigger.touch()
                    with loop._condition:
                        self.assertTrue(loop._condition.wait_for(lambda: loop._failure is not None, timeout=5))
                    with self.assertRaises(source.QuiescenceRefusal):
                        fence.verify()
                finally:
                    loop.close(time.monotonic() + 5)
                self.assertIsNotNone(process.poll())

    def test_unselected_cannot_register_or_write(self):
        with tempfile.TemporaryDirectory(prefix='r0039-preparation-') as temporary:
            root = Path(temporary).resolve()
            owner.git(root, 'init', '--quiet')
            context = {'repo': root, 'controller': 'prepared-fixture', 'claim_id': '1' * 32,
                       'run_root_identity': '.IMPLEMENTAUDIT/runs/fixture-Ab12Cd'}
            constructor = getattr(owner, 'NativeInputPreparationV1', None)
            self.assertIsNotNone(constructor, 'existing-owner preparation rendezvous is absent')
            with self.assertRaisesRegex(owner.RotationError, 'SELECTION_ABSENT'):
                constructor(context, None)
            self.assertEqual(owner.git(root, 'for-each-ref'), b'')

    def test_armed_owned_transport_retains_exact_rotation_input_until_next_ingress(self):
        self._check_owned_rotation_transport(early_frames=False)

    def test_owned_transport_binds_fast_turn_before_first_usage_frame(self):
        for first in ('reply', 'notification'):
            with self.subTest(first=first):
                self._check_owned_rotation_transport(early_frames=True, first=first)

    def test_owned_transport_refuses_substituted_nominated_turn_and_request(self):
        for first in ('foreign', 'wrong-request'):
            with self.subTest(first=first):
                self._check_owned_rotation_transport(early_frames=True, first=first)

    def _check_owned_rotation_transport(self, *, early_frames, first='reply'):
        from native_input_adapter_test import THREAD, TURN, binding, exact, reported_window, terminal

        source = _preparation_fixture_load('rotation_owned_stdio_source', OR_SOURCE_TEMPLATE)
        transport = _preparation_fixture_load('rotation_owned_stdio_transport',
                                              OR_SOURCE_TEMPLATE.with_name('owned_stdio_loop.py'))
        child = r"""
import json, sys, time
from pathlib import Path
start, advance = map(Path, sys.argv[1:3])
frames = json.loads(sys.argv[3])
first = sys.argv[4]
for line in sys.stdin:
    request = json.loads(line)
    method = request['method']
    if method == 'initialized':
        continue
    result = {}
    if method in {'thread/start', 'thread/read'}:
        result = {'thread': {'id': frames[0]['params']['threadId'], 'path': '/fixture/source.jsonl'}}
    elif method == 'turn/start':
        result = {'turn': {'id': frames[0]['params']['turnId']}}
        if first in {'notification', 'foreign'}:
            turn = result['turn']['id'] if first == 'notification' else 'wrong-turn'
            print(json.dumps({'method': 'turn/started', 'params': {
                'threadId': frames[0]['params']['threadId'], 'turn': {'id': turn}}}), flush=True)
    print(json.dumps({'id': request['id'], 'result': result}), flush=True)
    if method in {'turn/start', 'thread/read'}:
        trigger = start if method == 'turn/start' else advance
        while not trigger.exists(): time.sleep(.01)
        for frame in frames if method == 'turn/start' else [frames[0]]:
            print(json.dumps(frame), flush=True)
"""
        raw = exact()
        raw['params']['usageMetadata'] = None
        frames = json.dumps([raw, reported_window(), terminal()])
        with tempfile.TemporaryDirectory(prefix='rotation-owned-fence-') as directory:
            start, advance = (Path(directory) / name for name in ('start', 'advance'))
            with subprocess.Popen([sys.executable, '-I', '-B', '-c', child, str(start),
                                   str(advance), frames, first], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
                loop = transport.OwnedStdioLoop(process, source, emit=lambda event: None, mode='strict')
                try:
                    deadline = time.monotonic() + 10
                    loop.call('initialize', {}, deadline)
                    loop.notify('initialized', {}, deadline)
                    loop.call('thread/start', {'cwd': directory, 'experimentalRawEvents': True}, deadline)
                    request = {'threadId': THREAD}
                    native = owner.projection_helper().native_inputs_module_v1()
                    if early_frames:
                        nomination = binding()
                        del nomination['turn_id']
                        loop.arm_next_rotation_observation_v1(request, nomination, native.NativeInputState)
                        start.touch()
                        if first == 'wrong-request':
                            with self.assertRaisesRegex(ValueError, 'differs from the nominated observation'):
                                loop.call('turn/start', dict(request, model='substituted'), deadline)
                            self.assertIsNone(loop.native_state)
                            self.assertEqual(loop._ordinal, 2)
                            return
                        if first == 'foreign':
                            with self.assertRaisesRegex(ValueError, 'interval unavailable'):
                                loop.call('turn/start', request, deadline)
                            self.assertRegex(str(loop._failure), 'actual turn differs')
                            self.assertIsNotNone(loop.native_state._problem)
                            return
                        loop.call('turn/start', request, deadline)
                        state = loop.native_state
                    else:
                        loop.call('turn/start', request, deadline)
                        state = native.NativeInputState(binding())
                        loop.arm_rotation_observation_v1(state)
                        start.touch()
                    loop.wait_terminal(TURN, deadline)
                    with self.assertRaises(source.QuiescenceRefusal):
                        loop.rotation_observation_fence_v1(state)
                    loop.call('thread/read', {'threadId': THREAD}, deadline)
                    fence = loop.rotation_observation_fence_v1(state)
                    self.assertEqual(fence.turn_id, TURN)
                    self.assertEqual(state._snapshot['usage'], raw['params']['usage'])
                    self.assertEqual(state._reported_window['model_context_window'], 258400)
                    reservation = mock.Mock(spec=['cancel_now'])
                    loop.bind_rotation_reservation_v1(state, fence, reservation)
                    with self.assertRaisesRegex(ValueError, 'outstanding transport work'):
                        loop.live_acquisition_facts_v1()
                    advance.touch()
                    with loop._condition:
                        self.assertTrue(loop._condition.wait_for(lambda: loop._failure is not None, timeout=5))
                    with self.assertRaises(source.QuiescenceRefusal):
                        fence.verify()
                    reservation.cancel_now.assert_called()
                    self.assertIsNotNone(state._problem)
                finally:
                    loop.close(time.monotonic() + 5)
                self.assertIsNotNone(process.poll())

    def test_unselected_source_cannot_arm_or_publish_prepared_rotation_input(self):
        source = _preparation_fixture_load('rotation_unselected_stdio_source', OR_SOURCE_TEMPLATE)
        with self.assertRaisesRegex(ValueError, 'ROTATION_REQUIRES_SELECTED_PRODUCER_AND_ACCEPTED_REQUEST'):
            source.arm_prepared_rotation_input_v1(None, None, None, None, None)
        with self.assertRaisesRegex(ValueError, 'ROTATION_REQUIRES_SELECTED_PRODUCER_AND_ACCEPTED_REQUEST'):
            with source.publish_prepared_rotation_input_v1(None, None, None, None, None, None):
                self.fail('unselected source published a reservation')
        with tempfile.TemporaryDirectory(prefix='rotation-unselected-owner-') as directory:
            root = Path(directory).resolve()
            path = root / 'skills/implementaudit/scripts' / OR_SOURCE_TEMPLATE.name
            path.parent.mkdir(parents=True)
            path.write_bytes(OR_SOURCE_TEMPLATE.read_bytes())
            self.assertIsNone(owner._private_native_input_selection_v1({'repo': root}))


class ProspectiveOpenReadinessControls(unittest.TestCase):
    """Constructed initial driver -> canonical OPEN read -> actual arm hook.

    Reuse the canonical route fixture's real lineage/read-fence validators.
    Provider/capture/issuer custody, route storage/CAS and wire IO are explicit
    fixture seams. No process is started, grant is issued or turn is sent.
    """

    def setUp(self):
        import io
        import queue

        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory(prefix='open-readiness-'))).resolve()
        self.source = _preparation_fixture_load('open_readiness_source', OR_SOURCE_TEMPLATE)
        self.helper = _preparation_fixture_load('open_readiness_helper', SOURCE_TEMPLATE.with_name('bounded_source_owner.py'))
        self.transport = _preparation_fixture_load('open_readiness_loop', OR_SOURCE_TEMPLATE.with_name('owned_stdio_loop.py'))
        controls = REPO / 'fixtures/operational-evidence/native-episode-controls'
        support = _preparation_fixture_load('native_test_support', controls / 'native_test_support.py')
        support.configure(REPO, self.root)
        with mock.patch.dict(sys.modules, {'native_test_support': support}):
            routes = _preparation_fixture_load('open_readiness_route_fixture', controls / 'test_canonical_episode_binding.py')
        self.route_env, _, self.opened = routes.route_fixture('OPEN')
        self.route_digest = routes.digest
        before = copy.deepcopy(self.opened[1])
        before['route_state'] = 'UNSATISFIED'
        before['record_identity'] = self.route_digest({k: v for k, v in before.items() if k != 'record_identity'})
        self.current = ('a' * 40, before)

        def route_record():
            oid, record = self.current
            value = {k: record[k] for k in ('controller_id', 'record_identity', 'decision',
                     'classification', 'route_transaction_id', 'obligation_id', 'route_state')}
            return dict(value, record_oid=oid, controller_record_oid='e' * 40)

        self.route_env.update(
            current_ref=lambda *a: copy.deepcopy(self.current),
            _open_pure_route_read_v1=lambda *a: ({}, {}, *copy.deepcopy(self.current), route_record()),
            _pure_route_semantics_v1=lambda *a: route_record(),
            _scope_from_read_v1=lambda record, route: dict(
                schema='implementaudit.current-route-scope.v1', authority_ceiling='READ_ONLY_CURRENT_ROUTE_FACT',
                route=route, owner={'controller_id': record['controller_id']},
                host={k: record[k] for k in ('host_session_id', 'host_binding_generation')}))
        route = types.SimpleNamespace(**self.route_env)
        route_path = REPO / 'source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py'
        self.selected = dict(root_thread_id='root', root_source=str(self.root / 'constructed-rollout.jsonl'),
            profile_id=self.source.WINDOW_PROFILE_V2,
            # The explicitly retained historical window route (conservative grammar): the real CSO classifies
            # only labeled selections, never an unlabeled one as historical.
            schema='implementaudit.codex-owned-stdio-provider-selection.v2', cli_version='0.166.0',
            native_version='codex-cli 0.166.0',
            episode_owner=dict(module_pin=_preparation_fixture_pin(route_path), repository=str(self.root),
                               controller='controller'), pending_owner={'store': str(self.root / 'unused-pending')})
        self.runtime = (self.selected, None, None, self.helper, None)
        # Exact Popen type is required by the transfer, but its constructor is
        # never called. The in-memory streams are checked by the actual loop.
        process = object.__new__(subprocess.Popen)
        process._child_created = False
        process.stdin, process.stdout = io.BytesIO(), io.BytesIO()
        process.poll = lambda: None
        self.stack.callback(process.stdin.close)
        self.stack.callback(process.stdout.close)
        self.loop = object.__new__(self.transport.OwnedStdioLoop)
        self.loop.__dict__.update(process=process, source_owner=self.source, emit=mock.Mock(),
            messages=queue.Queue(maxsize=1), _state_lock=threading.RLock(), _arm_lock=threading.RLock(),
            _input=process.stdin, _output=process.stdout, _failure=None, _closing=False, _inbound=False,
            _raw_epoch=0, _ordinal=0, _request_id=0, _request=None, _reply=None,
            _actual_initialize=None, _actual_initialized=None, _actual_start=None, _actual_resume=None,
            _actual_read=None, _window_override=False, _retired_intervals=[], _transfer_stage='CAPTURE',
            native_state=None, _usage_binding=None, _next_rotation=None, _rotation_observation_fence=None)
        self.loop._condition = threading.Condition(self.loop._state_lock)
        self.loop.ledger = self.source.OwnedStdioQuiescenceV1(self.loop.messages, native_process=process)
        self.config = dict(model='constructed-no-dispatch', modelProvider='fixture', cwd=str(self.root),
                           sandbox='read-only', approvalPolicy='never', approvalsReviewer='fixture')
        self.sent = []

        def exchange(method, params, deadline):
            self.assertIn(method, ('initialize', 'thread/start', 'thread/resume', 'thread/read'))
            self.loop._budget(deadline)
            self.sent.append(method)
            self.loop._request_id += 1
            request = dict(method=method, id=self.loop._request_id, params=copy.deepcopy(params))
            self.loop.ledger.before_send(request)
            result = {} if method == 'initialize' else dict(self.config,
                thread=dict(id='root', path=self.selected['root_source']))
            if method == 'thread/resume':
                result['collaborationMode'] = dict(mode='default', settings=dict(
                    model=self.config['model'], reasoning_effort=None, developer_instructions=None))
            message = dict(id=request['id'], result=result)
            self.loop._request, self.loop._reply = request, None
            self.loop._raw_epoch += 1
            self.loop._ordinal += 1
            self.loop.ledger.after_record(message)
            self.loop._receive_reply(message, owner.canonical(message))
            self.loop._request = None
            return copy.deepcopy(result)

        self.loop.call = exchange
        self.producer = types.SimpleNamespace(process=process, loop=self.loop, source_owner=self.source,
            claim=owner, check=self.loop._check, cancel_now=mock.Mock(),
            dg18_maintenance_gate_v1=lambda *, deadline=None: None,
            _sealed=dict(schema='implementaudit.owned-stdio-live-acquisition.v1', thread_id='root',
                         source={'path': self.selected['root_source']}))
        self.loop._live_producer = self.producer
        for name, value in (
                ('OWNED_STDIO_SELECTION_PIN', {'fixture': True}),
                ('_np_selection', lambda: self.selected), ('_np_module', lambda *a: route),
                ('_as_capture_v1', lambda *a: copy.deepcopy(self.producer._sealed)),
                ('_as_provider_guard_v1', lambda *a: contextlib.nullcontext())):
            self.stack.enter_context(mock.patch.object(self.source, name, value))
        self.spawn = self.stack.enter_context(mock.patch.object(subprocess.Popen, '__init__',
            side_effect=AssertionError('constructed readiness control must not start a process')))
        self.cli = self.stack.enter_context(mock.patch.object(subprocess, 'run', side_effect=self.open_cli))
        deadline = time.monotonic() + 10
        exchange('initialize', {}, deadline)
        self.loop._actual_initialized = {'method': 'initialized'}
        self.loop.ledger.before_send(self.loop._actual_initialized)
        exchange('thread/start', {'experimentalRawEvents': True}, deadline)
        exchange('thread/read', {'threadId': 'root', 'includeTurns': False}, deadline)
        self.opening = dict(logical_task='bounded-task', expected_record='a' * 40, binding_generation='0001')
        for key in ('request', 'packet'):
            path = self.root / (key + '.json')
            path.write_bytes(b'CONSTRUCTED OPEN INPUT; NOT CANONICAL AUTHORITY\n')
            self.opening[key] = str(path)
        subject = dict(controller='controller', claim_id='1' * 32, run_root_identity='fixture-run',
            receipt_token='refs/implementaudit/continuity-receipts/controller/G0001@' + '2' * 40,
            state_sha256='3' * 64, roadmap_sha256='4' * 64)
        self.activation = dict(schema='implementaudit.selected-native-window.v2',
            issuer='CONSTRUCTED-NO-AUTHORITY', thread_id='root', channel='app-server',
            semantic_contract_sha256='5' * 64, release_evidence_sha256='6' * 64,
            host=dict(name='codex', version='0.174.0', binary_sha256='7' * 64,
                      effective_config_sha256=self.loop.window_config_digest_v2(self.config, owner.canonical),
                      model=self.config['model']),
            budget_policy=dict(id='R2-NATIVE-REMAINING-WINDOW', maximum_age_ms=30000),
            tokenizer=dict(name='CONSTRUCTED', implementation='fixture', version='1', encoding_sha256='8' * 64),
            **{k: subject[k] for k in ('controller', 'claim_id', 'run_root_identity')})
        self.nomination = dict(subject=subject, source_bytes=100000, source_tokens=30000,
            grant_sha256='9' * 64, producer_sha256='a' * 64,
            activation_sha256=hashlib.sha256(owner.canonical(self.activation)).hexdigest(),
            **{k: copy.deepcopy(self.activation[k]) for k in
               ('issuer', 'thread_id', 'host', 'budget_policy', 'tokenizer', 'channel', 'semantic_contract_sha256')})
        self.preparation = object.__new__(owner.NativeInputPreparationV1)
        self.preparation._owned_observation = True
        self.preparation._producer = self.producer
        self.preparation.context, self.preparation.selected = object(), {'fixture': True}
        self.preparation.request = {k: self.nomination[k] for k in ('subject', 'source_bytes', 'source_tokens')}
        self.preparation.accepted_at = (1, 1)
        self.preparation._lock = threading.RLock()
        self.preparation._check, self.preparation.cancel_now = mock.Mock(), mock.Mock()
        self.stack.enter_context(mock.patch.object(owner, '_native_preparation_producer_v1', return_value=self.preparation))
        self.actual_issue = owner._issue_prepared_window_v2
        self.issue = self.stack.enter_context(mock.patch.object(owner, '_issue_prepared_window_v2',
            side_effect=lambda *a: copy.deepcopy(self.nomination)))
        self.stack.enter_context(mock.patch.object(owner, '_held_window_activation_v2', return_value=self.activation))
        self.params = dict(threadId='root', model=self.config['model'], input=[])

    def open_cli(self, argv, **kwargs):
        self.assertEqual(argv[5], 'open')
        self.assertEqual(self.loop._transfer_stage, 'OPEN_IN_FLIGHT')
        self.assertEqual(argv[argv.index('--expected-record') + 1], self.current[0])
        self.current = copy.deepcopy(self.opened)
        return types.SimpleNamespace(returncode=0, stdout=owner.canonical(dict(status='CHILD_OPEN',
            record_oid=self.current[0], record_identity=self.current[1]['record_identity'])))

    def open(self):
        return self.helper.initial_transfer_and_open_v1(self.runtime, self.producer, self.source,
            self.opening, execute=True, deadline=time.monotonic() + 10)

    def arm(self):
        return self.source.arm_next_prepared_rotation_input_v1(
            self.runtime, self.producer, owner, self.preparation, self.params)

    def test_initial_driver_open_readback_arms_without_sending(self):
        with self.assertRaisesRegex(ValueError, 'no OPEN lineage'):
            self.source._np_episode(self.runtime)
        result = self.open()
        self.assertEqual(result['status'], 'EXISTING_OPEN_VERIFIED_NATIVE_CHILD_NOT_STARTED')
        self.assertEqual(self.loop._transfer_stage, 'OPEN_VERIFIED')
        self.assertEqual(len(self.loop._retired_intervals), 1)
        self.assertEqual(self.sent, ['initialize', 'thread/start', 'thread/read', 'thread/resume', 'thread/read'])
        before = list(self.sent)
        self.arm()
        self.issue.assert_called_once_with(self.preparation, result['episode']['binding_digest'].removeprefix('sha256:'))
        self.assertEqual(self.loop._next_rotation[:2], (self.params, self.nomination))
        self.assertEqual(self.sent, before)
        self.assertEqual(self.loop.process.stdin.getvalue(), b'')
        self.assertFalse(self.loop.ledger._lifecycle)
        self.assertIsNone(self.loop.native_state)
        self.assertIsNone(self.loop._usage_binding)
        self.cli.assert_called_once()
        self.spawn.assert_not_called()
        with self.assertRaisesRegex(ValueError, 'INITIAL_DRIVER_SCOPE_OR_REPLAY'):
            self.open()

    def test_open_readiness_preserves_other_stage_and_resume_restrictions(self):
        self.open()
        candidate = dict(self.nomination, turn_id='pending-validation-only')
        def verify():
            self.loop.verify_selected_window_v2(self.params, candidate, self.selected['root_source'], owner.canonical)
        for stage in ('SELECTED_RESUMED', 'FRESH_RESUMED'):
            with self.subTest(accepted_stage=stage), mock.patch.object(self.loop, '_transfer_stage', stage):
                verify()
        for stage in ('CAPTURE', 'SELECTED_NEEDS_RESUME', 'FRESH_NEEDS_RESUME', 'OPEN_IN_FLIGHT', 'C5_LIFECYCLE'):
            with self.subTest(refused_stage=stage), mock.patch.object(self.loop, '_transfer_stage', stage):
                with self.assertRaisesRegex(ValueError, 'unchanged selected transport'):
                    verify()
        for case in ('absent', 'path', 'model', 'config', 'collaboration'):
            resume = copy.deepcopy(self.loop._actual_resume)
            if case == 'absent': resume = None
            elif case == 'path': resume['thread']['path'] += '.foreign'
            elif case == 'model': resume['model'] = 'foreign'
            elif case == 'config': resume['cwd'] += '/foreign'
            else: resume['collaborationMode']['settings']['developer_instructions'] = 'foreign'
            reason = ('window effective configuration changed' if case == 'config' else
                      'unapproved resume collaboration or page' if case == 'collaboration' else
                      'window thread or model changed')
            with self.subTest(resume=case), mock.patch.object(self.loop, '_actual_resume', resume):
                with self.assertRaisesRegex(ValueError, reason): verify()
        self.assertIsNone(self.loop._next_rotation)

    def test_actual_open_arm_keeps_preparation_lifecycle_and_ingress_vetoes(self):
        self.open()
        for target, attribute, value, reason in (
                (self.preparation, '_producer', object(), 'ROTATION_REQUIRES_SELECTED_PRODUCER_AND_ACCEPTED_REQUEST'),
                (self.loop.ledger, '_lifecycle', True, 'owned next-turn observation requires an exact nominated request'),
                (self.loop, '_inbound', True, 'owned interval has outstanding transport work'),
                (self.loop, '_window_override', True, 'unchanged selected transport'),
                (self.loop.ledger, '_pending', {(int, 99): 'thread/read'}, 'owned interval has outstanding transport work')):
            with self.subTest(veto=attribute), mock.patch.object(target, attribute, value):
                with self.assertRaisesRegex(ValueError, reason): self.arm()
                self.assertIsNone(self.loop._next_rotation)
        self.spawn.assert_not_called()

    def test_open_arm_rechecks_canonical_episode_after_issuance(self):
        self.open()
        def change_episode(*args):
            record = copy.deepcopy(self.current[1])
            record['lifecycle']['logical_task'] = 'changed-task'
            record['record_identity'] = self.route_digest({k: v for k, v in record.items() if k != 'record_identity'})
            self.current = ('f' * 40, record)
            return copy.deepcopy(self.nomination)
        self.issue.side_effect = change_episode
        with self.assertRaisesRegex(ValueError, 'WINDOW_EPISODE_CHANGED_DURING_ISSUANCE'):
            self.arm()
        self.preparation.cancel_now.assert_called_once_with()
        self.assertIsNone(self.loop._next_rotation)
        self.spawn.assert_not_called()

    def test_failed_open_readback_never_becomes_observation_ready(self):
        def changed_readback(argv, **kwargs):
            result = self.open_cli(argv, **kwargs)
            opened = json.loads(result.stdout)
            opened['record_identity'] = 'foreign'
            result.stdout = owner.canonical(opened)
            return result
        self.cli.side_effect = changed_readback
        with self.assertRaisesRegex(ValueError, 'OPEN_READBACK_IDENTITY_CHANGED'):
            self.open()
        self.assertEqual(self.loop._transfer_stage, 'OPEN_IN_FLIGHT')
        self.assertIsNotNone(self.loop._failure)
        self.producer.cancel_now.assert_called_once_with()
        self.assertIsNone(self.loop._next_rotation)
        self.spawn.assert_not_called()

    def test_actual_issuer_first_guard_receives_the_canonical_digest(self):
        self.open()
        self.preparation._bound = self.preparation._window_attempted = False
        with mock.patch.object(owner, '_issue_prepared_window_v2', self.actual_issue), \
                mock.patch.object(owner, '_native_selection_v1', side_effect=LookupError('next selected owner boundary')):
            with self.assertRaisesRegex(LookupError, 'next selected owner boundary'):
                self.arm()
        self.assertTrue(self.preparation._window_attempted)
        self.preparation.cancel_now.assert_called_once_with()
        self.assertIsNone(self.loop._next_rotation)
        self.spawn.assert_not_called()

    def test_noncanonical_episode_digest_never_reaches_issuer(self):
        self.open()
        episode = self.source._np_episode(self.runtime)
        tagged = episode['binding_digest']
        class ForeignString(str): pass
        for value in (tagged[7:], 'SHA256:' + tagged[7:], 'sha256:' + tagged,
                      ' ' + tagged, tagged + '\n', tagged[:-1], 'sha256:' + 'A' * 64,
                      None, 1, tagged.encode(), ForeignString(tagged)):
            with self.subTest(value_type=type(value).__name__, value=value), \
                    mock.patch.object(self.source, '_np_episode', return_value=dict(episode, binding_digest=value)), \
                    mock.patch.object(self.loop, '_next_rotation', None):
                with self.assertRaisesRegex(ValueError, 'CANONICAL_EPISODE_DIGEST_REQUIRED'):
                    self.arm()
                self.assertIsNone(self.loop._next_rotation)
        self.issue.assert_not_called()
        self.spawn.assert_not_called()


class PortablePreparationShapeControls(unittest.TestCase):
    """Constructed process identities test schema edges; no native authority."""
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        directory = self.stack.enter_context(tempfile.TemporaryDirectory(prefix='r0039-preparation-shape-'))
        self.root = Path(directory).resolve()
        self.context = {'repo':self.root,'controller':'prepared-fixture','claim_id':'1'*32,
                        'run_root_identity':'.IMPLEMENTAUDIT/runs/fixture-Ab12Cd'}
        self.selected = {'profile':'CONSTRUCTED_INERT_SHAPE_ONLY'}
        self.processes = {pid:{'pid':pid,'creation_filetime':1000+pid,'image':str(self.root/'fake-python')}
                          for pid in (41,42,43)}
        def identity(pid):
            if pid not in self.processes:
                raise owner.RotationError('CONSTRUCTED_DEAD_PROCESS')
            return dict(self.processes[pid])
        self.stack.enter_context(mock.patch.object(owner,'native_process_identity_v1',side_effect=identity))
        wall,mono = time.time_ns()//1000000,time.monotonic_ns()
        self.code = hashlib.sha256(owner._verify_claim_load_identity_v1()).hexdigest()
        self.record = {'schema':owner._NATIVE_PREPARATION_SCHEMA_V1,'phase':'REGISTERED','reservation_id':'d'*32,
            'selection':dict(self.selected),'consumer_sha256':self.code,
            'producer_process':dict(self.processes[41]),'host_process':dict(self.processes[42]),
            'cancellation':{'schema':'implementaudit.native-cancellation.v1','producer_process':dict(self.processes[41]),
                            'event_handle':99,'reservation_id':'d'*32},
            'created_wall_ms':wall,'created_monotonic_ns':mono,'deadline_wall_ms':wall+30000,
            'deadline_monotonic_ns':mono+30000000000,'prior_grant_oid':None,'previous_response_id':None}

    def test_inert_schema_clock_code_and_profile_edges(self):
        owner._native_preparation_validate_v1(self.context,self.record,self.selected)
        for kind in ('extra','code','profile','dead','extended-wait','expired','bad-grant-oid'):
            value = copy.deepcopy(self.record)
            if kind == 'extra':value['grant_authority']=True
            elif kind == 'code':value['consumer_sha256']='0'*64
            elif kind == 'profile':value['selection']['profile']='FOREIGN'
            elif kind == 'dead':value['producer_process']['pid']=44
            elif kind == 'extended-wait':value['deadline_monotonic_ns']+=1
            elif kind == 'bad-grant-oid':value['prior_grant_oid']=3
            else:
                for key in ('created_wall_ms','deadline_wall_ms'):value[key]-=30001
                for key in ('created_monotonic_ns','deadline_monotonic_ns'):value[key]-=30001000000
            with self.subTest(kind=kind), self.assertRaises(owner.RotationError):
                owner._native_preparation_validate_v1(self.context,value,self.selected)

    def test_prepared_source_requires_new_raw_window_and_bounded_grant(self):
        wall,mono = self.record['created_wall_ms'],self.record['created_monotonic_ns']
        metadata = {'registration_oid':'1'*40,'request_oid':'2'*40,'executor':dict(self.processes[43]),
            'consumer_sha256':self.code,'prepared_wall_ms':wall-2,'prepared_monotonic_ns':mono-2000000,
            'observation_after_wall_ms':wall-1,'observation_after_monotonic_ns':mono-1000000,
            'previous_response_id':None}
        source = {'preparation':metadata,'exact_usage':{'received_at_unix_ms':wall,'response_id':'resp_new'},
                  'observed_monotonic_ns':mono,'reported_window':{'received_at_unix_ms':wall,'received_monotonic_ns':mono}}
        grant = {'consumer_sha256':self.code,'not_before_unix_ms':wall,'expires_at_unix_ms':wall+30000}
        owner._native_preparation_source_v1(self.context,source,grant)
        for kind in ('raw-wall','raw-mono','window-wall','window-mono','replayed-response','grant-extension'):
            value,g = copy.deepcopy(source),dict(grant)
            if kind == 'raw-wall':value['exact_usage']['received_at_unix_ms']=wall-1
            elif kind == 'raw-mono':value['observed_monotonic_ns']=mono-1000000
            elif kind == 'window-wall':value['reported_window']['received_at_unix_ms']=wall-1
            elif kind == 'window-mono':value['reported_window']['received_monotonic_ns']=mono-1000000
            elif kind == 'replayed-response':value['preparation']['previous_response_id']='resp_new'
            else:g['expires_at_unix_ms']+=1
            with self.subTest(kind=kind), self.assertRaises(owner.RotationError):
                owner._native_preparation_source_v1(self.context,value,g)

    def test_plain_mapping_never_supplies_canonical_preparation_authority(self):
        with self.assertRaisesRegex(owner.RotationError,'actual local retained predecessor'):
            owner._NativePreparationConsumerV1(self.context,{},None,{},1,1)

    def test_current_revision_checks_window_wall_receipt_without_refreshing_history(self):
        from native_input_adapter_test import binding, exact, reported_window, terminal

        # Exercise the real current receiver. Only unavailable owner selection
        # and physical image/process custody are constructed; no admission.
        native = owner.projection_helper().native_inputs_module_v1()
        wall, mono = self.record['created_wall_ms'], self.record['created_monotonic_ns']
        selected_binding = binding()
        selected = {'issuer':selected_binding['issuer'],'source_owner':'CONSTRUCTED_CLOCK_SOURCE',
            'source_contract_sha256':selected_binding['semantic_contract_sha256'],
            'provider_selection_sha256':'a'*64,'producer_sha256':selected_binding['producer_sha256'],
            'owner_decision_locator':'CONSTRUCTED_OFFLINE_ONLY'}
        grant = {'schema':'implementaudit.native-rotation-owner-grant.v1','status':'ACTIVE',
            **selected,'episode_binding_sha256':'b'*64,'consumer_sha256':self.code,
            **{key:selected_binding[key] for key in ('subject','host','budget_policy','tokenizer')},
            'not_before_unix_ms':wall-100,'expires_at_unix_ms':wall+10000}
        selected_binding['grant_sha256'] = hashlib.sha256(owner.canonical(grant)).hexdigest()
        with mock.patch.object(owner,'_native_selection_v1',return_value=selected), \
                mock.patch.object(owner,'_hold_native_input_image_v1'), \
                mock.patch.object(time,'time_ns',return_value=wall*1000000), \
                mock.patch.object(time,'monotonic_ns',return_value=mono):
            state = native.NativeInputState(selected_binding)
            state.observe(exact(),received_at_unix_ms=wall-2,received_monotonic_ns=mono-2000000)
            state.observe(reported_window(),received_at_unix_ms=wall-1,received_monotonic_ns=mono-1000000)
            state.observe(terminal(),received_at_unix_ms=wall,received_monotonic_ns=mono)
            source = {'schema':'implementaudit.native-rotation-source.v3','phase':'READY',
                'binding':state._binding,'exact_usage':state._snapshot,'reported_window':state._reported_window,
                'cutoff_revision':state._revision,'observed_monotonic_ns':state._received_monotonic_ns,
                'reservation_id':'d'*32,'producer_process':dict(self.processes[41]),
                'host_process':dict(self.processes[42]),'cancellation':copy.deepcopy(self.record['cancellation']),
                'episode_binding_sha256':grant['episode_binding_sha256'],
                **{key:selected[key] for key in ('source_owner','source_contract_sha256','provider_selection_sha256')}}
            for delta in (-1,0):
                value = copy.deepcopy(source)
                value['reported_window']['received_at_unix_ms'] = wall+delta
                with self.subTest(window_wall_delta=delta):
                    owner._validate_native_revision_v1(self.context,value,grant,native)
            for delta in (1,60000):
                value = copy.deepcopy(source)
                value['reported_window']['received_at_unix_ms'] = wall+delta
                # Frozen structural interpretation remains separate from the
                # current consumer's clock check; no historical lease is minted.
                native.validate_reported_window_v1(value['reported_window'],value['binding'],
                    value['exact_usage'],value['cutoff_revision'])
                with self.subTest(window_wall_delta=delta), self.assertRaisesRegex(
                        owner.RotationError,'reported window has a foreign receipt clock'):
                    owner._validate_native_revision_v1(self.context,value,grant,native)
            for kind in ('stale-raw-wall','future-raw-wall','stale-raw-mono',
                         'future-window-mono','window-mono-before-raw','window-wall-before-raw'):
                value = copy.deepcopy(source)
                if kind == 'stale-raw-wall':value['exact_usage']['received_at_unix_ms']=wall-30001
                elif kind == 'future-raw-wall':value['exact_usage']['received_at_unix_ms']=wall+1
                elif kind == 'stale-raw-mono':value['observed_monotonic_ns']=mono-30000000001
                elif kind == 'future-window-mono':value['reported_window']['received_monotonic_ns']=mono+1
                elif kind == 'window-mono-before-raw':value['reported_window']['received_monotonic_ns']=mono-2000001
                else:value['reported_window']['received_at_unix_ms']=wall-3
                with self.subTest(kind=kind), self.assertRaises((owner.RotationError,native.NativeInputError)):
                    owner._validate_native_revision_v1(self.context,value,grant,native)


def _preparation_fixture_load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _preparation_fixture_pin(path):
    raw = path.read_bytes()
    return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def _preparation_fixture_producer_bytes():
    # This protocol still selects the historical unselected producer role.
    path = REPO/'test-support/native-preparation-history/compaction-source-owner-codex-app.py'
    raw = path.read_bytes()
    if (len(raw) != 133273 or hashlib.sha256(raw).hexdigest()
            != '8d6e51fcd82ab3d236c5b6707129228a73483fcb7700825c42b0fb797cef9ebf'):
        raise AssertionError('historical preparation producer fixture differs from its exact preimage')
    return raw


def _preparation_fixture_support():
    source = _preparation_fixture_load('_preparation_actual_source_template',SOURCE_TEMPLATE)
    helper = _preparation_fixture_load('_preparation_actual_live_helper',SOURCE_TEMPLATE.with_name('bounded_source_owner.py'))
    return source,helper


class PortableFactoryLoaderControls(unittest.TestCase):
    """Actual loader and thin wrapper; constructed authority; no host/Event/Git."""
    claim_scripts = SCRIPTS
    custody_scripts = SCRIPTS

    def setUp(self):
        self.stack=contextlib.ExitStack();self.addCleanup(self.stack.close)
        self.prepare_fixture(_preparation_fixture_producer_bytes())

    def prepare_fixture(self, producer_bytes, *, selected_source=SOURCE_TEMPLATE):
        temporary=self.stack.enter_context(tempfile.TemporaryDirectory(prefix='r0039-preparation-loader-'))
        self.root=Path(temporary).resolve()
        scripts=self.root/'skills/implementaudit/scripts';scripts.mkdir(parents=True)
        self.claim_path=scripts/'claim-run-rotation.py'
        for name in ('claim-run-rotation.py','canonical_custody.py'):
            origin = self.claim_scripts if name == 'claim-run-rotation.py' else self.custody_scripts
            (scripts/name).write_bytes((origin/name).read_bytes())
        self.source_path=scripts/'compaction-source-owner-codex-app.py'
        self.source_path.write_bytes(selected_source.read_bytes())
        self.source=_preparation_fixture_load('_preparation_actual_selected_source',self.source_path)
        _,self.helper=_preparation_fixture_support()
        self.claim_pin=_preparation_fixture_pin(self.claim_path)
        self.claim=self.helper.load_live_claim_v1(self.claim_pin,self.source._np_read_pin)
        self.assertIs(self.claim.native_preparation_for_owned_stdio_v1.__globals__,self.claim.__dict__)
        self.assertNotIn(self.claim.__name__,sys.modules)
        producer_path=self.root/'producer/compaction-source-owner-codex-app.py'
        producer_path.parent.mkdir();producer_path.write_bytes(producer_bytes)
        runner=self.root/'constructed-runner.py';runner.write_bytes(b'# inert fixture pin\n')
        runner_pin=_preparation_fixture_pin(runner)
        dependencies={'claim-run-rotation.py':self.claim_pin,
            'bounded_source_owner.py':_preparation_fixture_pin(SOURCE_TEMPLATE.with_name('bounded_source_owner.py')),
            'compaction-source-owner-codex-app.py':_preparation_fixture_pin(producer_path),
            'owned_stdio_loop.py':runner_pin}
        provider={'producer_dependencies':dependencies,'capture_producer_pin':runner_pin}
        if selected_source == OR_SOURCE_TEMPLATE:
            provider['profile_id'] = self.source.WINDOW_PROFILE_V2
        provider_path=self.root/'provider.json';provider_path.write_bytes(self.claim.canonical(provider))
        selected={'producer_sha256':_preparation_fixture_pin(self.source_path)['sha256']}
        self.context={'repo':self.root}
        self.runtime=(provider,None,None,None,None)
        identity={'pid':41,'creation_filetime':1041,'image':str(self.root/'constructed-producer')}
        self.stack.enter_context(mock.patch.object(self.claim,'native_process_identity_v1',return_value=identity))
        self.stack.enter_context(mock.patch.object(self.claim,'_native_selection_v1',return_value=selected))
        held=[self.stack.enter_context(self.claim.PinnedFile(path)) for path in (self.source_path,provider_path)]
        self.stack.enter_context(mock.patch.object(self.claim,'_NATIVE_PRIVATE_PROFILE_V1',(self.root,selected,held)))
        self.producer=types.SimpleNamespace(pins={'runner':runner_pin,'loop':runner_pin,
            'claim':self.claim_pin,'helper':dependencies['bounded_source_owner.py'],
            'source_owner':dependencies['compaction-source-owner-codex-app.py']},claim=self.claim,
            loop=types.SimpleNamespace(),producer_identity=identity,process=None,check=mock.Mock())
        self.producer.loop._live_producer=self.producer

    def invoke(self):
        return self.source.prepare_rotation_input_v1(self.runtime,self.producer,self.claim,self.context)

    def test_actual_unregistered_loader_reaches_real_absent_host_gate(self):
        with self.assertRaisesRegex(self.claim.RotationError,'requires the existing live owned host'):
            self.invoke()
        self.producer.check.assert_called_once_with()
        self.assertNotIn(self.claim.__name__,sys.modules)

    def test_current_template_cannot_fill_historical_producer_role(self):
        self.prepare_fixture(SOURCE_TEMPLATE.read_bytes())
        pin = self.producer.pins['source_owner']
        self.assertEqual(pin, self.runtime[0]['producer_dependencies']['compaction-source-owner-codex-app.py'])
        self.assertNotEqual(pin['sha256'], self.claim._NATIVE_SOURCE_OWNER_TEMPLATE_SHA256)
        with self.assertRaisesRegex(self.claim.RotationError,'selected dependency closure'):
            self.invoke()
        self.producer.check.assert_not_called()

    def test_foreign_or_equal_bytes_reloaded_module_refuses(self):
        reload=self.helper.load_live_claim_v1(self.claim_pin,self.source._np_read_pin)
        self.assertEqual(reload.__name__,self.claim.__name__)
        self.assertIsNot(reload.__dict__,self.claim.__dict__)
        foreign=types.ModuleType('_constructed_foreign_claim')
        foreign.__dict__.update(self.claim.__dict__)
        for candidate in (foreign,reload,types.SimpleNamespace(__dict__=self.claim.__dict__)):
            with self.subTest(kind=type(candidate).__name__):
                self.producer.claim=candidate
                with self.assertRaisesRegex(self.claim.RotationError,'selected dependency closure'):
                    self.invoke()
        self.producer.check.assert_not_called()

    def test_changed_physical_source_and_stale_pin_refuse(self):
        self.claim_path.write_bytes(self.claim_path.read_bytes()+b'\n_CONSTRUCTED_SOURCE_DRIFT = 1\n')
        with self.assertRaisesRegex(self.claim.RotationError,'bound load identity'):
            self.claim._verify_claim_load_identity_v1()
        with self.assertRaises(ValueError):
            self.helper.load_live_claim_v1(self.claim_pin,self.source._np_read_pin)
        self.producer.check.assert_not_called()

    def test_compiled_load_binding_refuses_stale_executing_bytes(self):
        old=self.claim_path.read_bytes()
        self.claim_path.write_bytes(old+b'\n_CONSTRUCTED_EXECUTING_CODE_DRIFT = 1\n')
        # Deliberately stale reader is a negative input to the ACTUAL loader;
        # existing v6 compile-to-physical binding must still veto it.
        with self.assertRaisesRegex(ImportError,'executing claim code differs from the physical load snapshot'):
            self.helper.load_live_claim_v1(self.claim_pin,lambda pin,bound:old)
        self.producer.check.assert_not_called()


class PortablePeerFactoryLoaderControls(PortableFactoryLoaderControls):
    """The same real loader controls on the separately bound native peer."""
    claim_scripts = SOURCE_TEMPLATE.parent

    @property
    def custody_scripts(self):
        # Only this historical peer fixture selects the retained dependency.
        manifest = json.loads((REPO / 'source-peers/native-runtime/SOURCE_MANIFEST.json').read_bytes())
        frozen = [row for row in manifest['frozen_core_dependencies']
                  if row['path'] == 'skills/implementaudit/scripts/canonical_custody.py']
        if len(frozen) != 1:
            raise AssertionError('peer frozen custody dependency is missing or ambiguous')
        path = REPO / frozen[0]['retained_physical_path']
        raw = path.read_bytes()
        if (path.name != 'canonical_custody.py' or len(raw) != frozen[0]['bytes']
                or hashlib.sha256(raw).hexdigest() != frozen[0]['sha256']):
            raise AssertionError('peer fixture custody differs from its frozen source contract')
        return path.parent


@unittest.skipUnless(os.name == 'nt', 'requires actual Windows process and Event custody')
class RendezvousMechanics(unittest.TestCase):
    """Real Git/Windows events/clocks; predecessor/issuer/image authority injected.

    No native host is launched. One owned idle Python process supplies real
    kernel PID/birth/liveness only. The canonical predecessor boundary is an
    explicitly constructed local test double, never cross-process JSON authority.
    """
    @classmethod
    def setUpClass(cls):
        cls.host = subprocess.Popen([sys.executable, '-I', '-S', '-c',
            'import sys; sys.stdin.buffer.read(1)'], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        def stop():
            cls.host.stdin.close()
            cls.host.wait(timeout=5)
            cls.host.stdout.close()
        cls.addClassCleanup(stop)

    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.directory = tempfile.TemporaryDirectory(prefix='r0039-preparation-')
        self.stack.callback(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        owner.git(self.root, 'init', '--quiet')
        (self.root / '.IMPLEMENTAUDIT/.r36-locks').mkdir(parents=True)
        run = self.root / '.IMPLEMENTAUDIT/runs/fixture-Ab12Cd'
        run.mkdir(parents=True)
        self.file = run / 'STATE.md'
        self.file.write_bytes(b'constructed retained state\n')
        oid = owner.git(self.root, 'hash-object', '-w', '--stdin', input_bytes=b'constructed control\n').decode().strip()
        self.context = {'repo': self.root, 'run_root': run, 'controller': 'prepared-fixture',
            'claim_id': '1' * 32, 'run_root_identity': '.IMPLEMENTAUDIT/runs/fixture-Ab12Cd',
            'controller_ref': 'refs/implementaudit/controllers/prepared-fixture', 'controller_oid': oid,
            'pointer_ref': 'refs/implementaudit/current-generations/prepared-fixture',
            'marker_ref': 'refs/implementaudit/current-generation-migrations/prepared-fixture',
            'invalidation_ref': 'refs/implementaudit/continuity-invalidations/prepared-fixture'}
        receipt = 'refs/implementaudit/continuity-receipts/prepared-fixture/G0001'
        for ref in (self.context['controller_ref'], receipt):
            owner.git(self.root, 'update-ref', ref, oid)
        self.expected_canonical = {self.context['controller_ref']: oid, receipt: oid,
            self.context['pointer_ref']: None, self.context['marker_ref']: None, self.context['invalidation_ref']: None}
        self.predecessor = {key: self.context[key] for key in ('controller', 'claim_id', 'run_root_identity')}
        self.predecessor.update(controller_oid=oid, receipt_ref=receipt, receipt_oid=oid,
            state_sha256=hashlib.sha256(self.file.read_bytes()).hexdigest(), roadmap_sha256='4'*64,
            pointer_oid=None, migration_marker_oid=None, invalidation_oid='none')
        self.helper = owner.projection_helper()
        self.native = self.helper.native_inputs_module_v1()
        self.subject = self.helper._native_subject(self.predecessor)
        self.counts = (len(self.file.read_bytes()), 6)
        self.selected = {key: self.context[key] for key in ('controller', 'claim_id', 'run_root_identity')}
        self.selected.update(repo=str(self.root), issuer='CONSTRUCTED_ISSUER_NOT_AUTHORITY',
            source_owner='codex-owned-stdio-canonical-episode-public-source-v1', source_contract_sha256='a'*64,
            provider_selection_sha256='b'*64,
            producer_sha256=hashlib.sha256(OR_SOURCE_TEMPLATE.read_bytes()).hexdigest(),
            owner_decision_locator='CONSTRUCTED_NO_OWNER_DECISION')
        self.current_selection = dict(self.selected)
        self.stack.enter_context(mock.patch.object(owner, '_native_selection_v1', side_effect=lambda _: dict(self.current_selection)))
        self.stack.enter_context(mock.patch.object(owner, '_NATIVE_PREPARATION_PRODUCER_V1', None))
        self.stack.enter_context(mock.patch.object(owner, '_NATIVE_PREPARATION_CONSUMER_V1', None))
        self.retained = owner.RetainedInputs([self.file])
        self.stack.callback(self.retained.close)
        self.read = object.__new__(owner._NativePredecessorReadV1)
        self.read._context, self.read._retained = self.context, self.retained
        self.read.verify = self.verify_canonical
        self.read.predecessor = lambda: dict(self.predecessor)
        self.stack.enter_context(mock.patch.object(owner, '_NATIVE_PREDECESSOR_BINDING_V1', self.read))
        self.image_checks = []
        def constructed_image(path, expected):
            self.image_checks.append((path, expected, self.head_record().get('phase')))
        self.stack.enter_context(mock.patch.object(owner, '_hold_native_input_image_v1', side_effect=constructed_image))
        self.preparation = owner.NativeInputPreparationV1(self.context, self.host)
        self.stack.callback(self.preparation.close)
        self.stack.enter_context(owner._CUSTODY.git_scope(self.root, owner.fixed_git(), owner.git_environment()))
        self.before = self.canonical_refs()

    def verify_canonical(self):
        self.retained.verify()
        if owner.read_refs(self.root, self.expected_canonical) != self.expected_canonical:
            raise owner.RotationError('CONSTRUCTED_CANONICAL_SUBJECT_DRIFT')

    def canonical_refs(self):
        result = dict(line.split(' ', 1) for line in owner.git(self.root, 'for-each-ref',
            '--format=%(refname) %(objectname)').decode().splitlines())
        return {ref: oid for ref, oid in result.items()
                if not ref.startswith(('refs/implementaudit/rotation-input-sources/',
                                       'refs/implementaudit/rotation-input-grants/'))}

    def head_record(self):
        ref = owner.native_input_revision_refs_v1(self.context)['source']
        oid = owner.read_ref(self.root, ref)
        return {} if oid is None else owner.decode_json(owner.read_blob(self.root, oid))

    def scope(self):
        return owner._native_preparation_scope_v1(self.context, self.read, self.retained, self.subject, *self.counts)

    def start_consumer(self, callback=None):
        result = {'entered': False}
        finished = threading.Event()
        def consume():
            try:
                with owner._CUSTODY.git_scope(self.root, owner.fixed_git(), owner.git_environment()):
                    with self.scope() as capability:
                        result.update(entered=True, capability=capability)
                        if callback:
                            callback(capability)
            except BaseException as error:
                result['error'] = error
            finally:
                finished.set()
        thread = threading.Thread(target=consume)
        thread.start()
        def stop():
            if thread.is_alive():
                self.preparation.cancel_now()
                thread.join(timeout=5)
            self.assertFalse(thread.is_alive(), 'owned constructed consumer must finish')
        self.stack.callback(stop)
        return result, finished

    def fresh_source(self, *, before_request=False, window_before_request=False, response='resp_constructed_after_request'):
        wall, mono = self.preparation.accepted_at
        while time.time_ns() // 1000000 <= wall or time.monotonic_ns() <= mono:
            time.sleep(.002)  # Real clocks; no patched cutoff or future stamp.
        now = time.time_ns() // 1000000
        host = {'name': 'codex', 'version': '0.153.4', 'binary_sha256': self.native.NATIVE_BINARY_SHA256,
                'effective_config_sha256': 'e'*64, 'model': 'gpt-6-astra'}
        policy = {'id': 'R0039-CONFIGURED-HEADROOM-v1', 'configured_usable_tokens': 258400, 'maximum_age_ms': 30000}
        tokenizer = {'name': 'cl100k_base', 'implementation': 'tiktoken', 'version': '0.13.0',
                     'encoding_sha256': '223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7'}
        grant = {'schema': 'implementaudit.native-rotation-owner-grant.v1', 'status': 'ACTIVE',
            **{key: self.selected[key] for key in ('issuer','source_owner','source_contract_sha256',
                'provider_selection_sha256','producer_sha256','owner_decision_locator')},
            'episode_binding_sha256': 'f'*64, 'consumer_sha256': hashlib.sha256(owner._verify_claim_load_identity_v1()).hexdigest(),
            'subject': self.subject, 'host': host, 'budget_policy': policy, 'tokenizer': tokenizer,
            'not_before_unix_ms': now, 'expires_at_unix_ms': now + 30000}
        binding = {'issuer': grant['issuer'], 'grant_sha256': hashlib.sha256(owner.canonical(grant)).hexdigest(),
            'producer_sha256': grant['producer_sha256'], 'semantic_contract_sha256': grant['source_contract_sha256'],
            'host': host, 'budget_policy': policy, 'tokenizer': tokenizer, 'subject': self.subject,
            'source_bytes': self.counts[0], 'source_tokens': self.counts[1], 'thread_id':'constructed-thread', 'turn_id':'constructed-turn'}
        state = self.native.NativeInputState(binding)
        usage = {'inputTokens':193789, 'outputTokens':11, 'totalTokens':193800,
                 'cachedInputTokens':0, 'cacheWriteInputTokens':0, 'reasoningOutputTokens':0}
        kwargs = ({'received_at_unix_ms': wall, 'received_monotonic_ns': mono} if before_request else {})
        state.observe({'method':'rawResponse/completed','params':{'threadId':'constructed-thread',
            'turnId':'constructed-turn','responseId':response,'usage':usage}}, **kwargs)
        window_kwargs = ({'received_at_unix_ms': wall, 'received_monotonic_ns': mono}
                         if window_before_request else kwargs)
        state.observe({'method':'thread/tokenUsage/updated','params':{'threadId':'constructed-thread',
            'turnId':'constructed-turn','tokenUsage':{'last':dict(usage),'total':dict(usage),'modelContextWindow':258400}}}, **window_kwargs)
        state.observe({'method':'turn/completed','params':{'threadId':'constructed-thread',
            'turn':{'id':'constructed-turn','status':'completed'}}})
        return state, grant

    def snapshot(self, state, grant, identity, signal):
        return {'schema':'implementaudit.native-rotation-source.v3','phase':'READY',
            'binding':state._binding,'exact_usage':state._snapshot,'reported_window':state._reported_window,
            'cutoff_revision':state._revision,'observed_monotonic_ns':state._received_monotonic_ns,
            'reservation_id':identity,'producer_process':self.preparation.producer,'host_process':self.preparation.host,
            'cancellation':signal.descriptor,'episode_binding_sha256':grant['episode_binding_sha256'],
            **{key:self.selected[key] for key in ('source_owner','source_contract_sha256','provider_selection_sha256')}}

    def publish(self, state, grant):
        identity, signal = owner.native_rotation_parts_v1(self.context, state, grant)
        source = self.snapshot(state, grant, identity, signal)
        source = owner.bind_native_preparation_v1(self.context, source)
        owner._validate_native_revision_v1(self.context, source, grant, self.native)
        refs = owner.native_input_revision_refs_v1(self.context)
        previous = owner.read_refs(self.root, refs.values())
        self.assertTrue(owner.native_preparation_prior_v1(self.context, previous))
        plan = owner.prepare_native_source_update_v1(self.context, source, grant,
            expected_source_oid=previous[refs['source']], expected_grant_oid=previous[refs['grant']])
        soid, goid = owner.write_blob(self.context, plan['source_bytes']), owner.write_blob(self.context, plan['grant_bytes'])
        updates = owner.retention_updates(self.context, [soid, goid, *previous.values()])
        updates.update(plan['updates'])
        owner.update_refs(self.context, updates, owner.predecessor_guards(self.context, self.predecessor))
        return source, grant, {refs['source']:soid, refs['grant']:goid}

    def registered_request(self):
        self.preparation.register()
        result, finished = self.start_consumer()
        request = self.preparation.wait_request()
        self.assertIn('NEVER_START_MODEL_OR_API_TURN', request['action'])
        self.assertEqual(self.canonical_refs(), self.before)
        return result, finished

    def test_registration_and_wait_have_no_canonical_or_archive_effect(self):
        result, finished = self.registered_request()
        self.assertFalse(finished.is_set())
        self.assertFalse(result['entered'])
        self.assertEqual(self.head_record()['phase'], 'REQUESTED')
        self.assertEqual(self.image_checks[0][2], 'REGISTERED')
        state, grant = self.fresh_source()
        self.publish(state, grant)
        self.assertTrue(finished.wait(5))
        self.assertNotIn('error', result)
        self.assertTrue(result['entered'])

    def test_selected_or_reservation_publishes_and_claim_resolver_preserves_cutoff(self):
        source = _preparation_fixture_load('rotation_reservation_source', OR_SOURCE_TEMPLATE)
        with mock.patch.object(owner, '_NATIVE_INPUT_RESOLVED_V1', None):
            self.read.take = mock.Mock(return_value=(self.context, self.predecessor))

            def claim(_capability):
                resolved = owner._resolve_native_input_state_v1(
                    self.native, self.context['controller'])
                return_state.update(snapshot=resolved._snapshot, window=resolved._reported_window,
                                    received_monotonic=resolved._received_monotonic_ns,
                                    revision=resolved._revision)

            return_state = {}
            self.preparation.register()
            result, finished = self.start_consumer(claim)
            self.preparation.wait_request()
            state, grant = self.fresh_source()
            selected = self.historical_selection(source)
            with self.reservation_seams(source, state, grant):
                reservation = source.OwnedStdioRotationReservationV1(
                    (selected,), state, self.host, owner, self.context, grant)
                try:
                    reservation.publish_ready()
                    self.assertEqual(reservation.ready_outcome, 'EXACT_READY_READBACK')
                    self.assertTrue(finished.wait(5), 'constructed claim resolver did not finish')
                    self.assertNotIn('error', result)
                    self.assertEqual(self.head_record()['phase'], 'CLAIMED')
                    self.assertEqual(return_state, dict(snapshot=state._snapshot,
                        window=state._reported_window, received_monotonic=state._received_monotonic_ns,
                        revision=state._revision))
                    self.verify_canonical()
                finally:
                    resolved = owner._NATIVE_INPUT_RESOLVED_V1
                    if resolved is not None:
                        resolved[-1].close()
                    reservation.finish()
            self.assertEqual(self.head_record()['phase'], 'REVOKED')

    @staticmethod
    def historical_selection(source):
        """A recognised historical owned-stdio selection (CSO owned_stdio_selected_profile_v1's
        provider-selection.v1 / OWNED_STDIO_PROFILE / 0.153.4 route, the host version fresh_source() uses), so the
        original launch vector is the expected one. Only the fields the reservation reads are constructed."""
        return {'schema': 'implementaudit.codex-owned-stdio-provider-selection.v1',
                'profile_id': source.OWNED_STDIO_PROFILE, 'cli_version': '0.153.4',
                'native_version': 'codex-cli 0.153.4', 'native_executable': {'path': sys.executable}}

    @contextlib.contextmanager
    def reservation_seams(self, source, state, grant):
        episode = {'host_and_scope': {'host_session_id': state._binding['thread_id']},
                   'binding_digest': 'sha256:' + grant['episode_binding_sha256']}
        with mock.patch.object(source, 'OWNED_STDIO_SELECTION_PIN',
                               {'sha256': self.selected['provider_selection_sha256']}), \
             mock.patch.object(source, '_np_episode', return_value=episode), \
             mock.patch.object(self.host, 'args', [sys.executable, 'app-server', '--listen', 'stdio://']), \
             mock.patch.object(owner, 'resolve_predecessor', return_value=self.predecessor):
            yield

    def test_unversioned_selection_stand_in_is_refused_before_any_publication(self):
        source = _preparation_fixture_load('rotation_reservation_source', OR_SOURCE_TEMPLATE)
        with mock.patch.object(owner, '_NATIVE_INPUT_RESOLVED_V1', None):
            result, finished = self.registered_request()
            state, grant = self.fresh_source()
            phase = self.head_record()['phase']
            thin = {key: value for key, value in self.historical_selection(source).items()
                    if key in ('profile_id', 'native_executable')}  # No schema or version fields.
            with self.reservation_seams(source, state, grant), \
                 self.assertRaisesRegex(ValueError, 'NATIVE_COMPATIBILITY_LEGACY_VERSION'):
                source.OwnedStdioRotationReservationV1((thin,), state, self.host, owner, self.context, grant)
            self.assertEqual(self.head_record()['phase'], phase)
            self.assertFalse(result['entered'])
            self.assertIsNone(owner._NATIVE_INPUT_RESOLVED_V1)
            self.assertEqual(self.canonical_refs(), self.before)

    def test_inert_record_is_never_native_input(self):
        self.preparation.register()
        with self.assertRaises(owner.RotationError):
            owner._validate_native_revision_v1(self.context, self.head_record(), {}, self.native)
        self.assertEqual(self.canonical_refs(), self.before)

    def test_registration_cannot_be_replayed_and_close_is_idempotent(self):
        self.preparation.register()
        with self.assertRaises(owner.RotationError):
            self.preparation.register()
        self.preparation.close()
        terminal = self.head_record()
        self.assertEqual(terminal['phase'], 'CANCELLED')
        self.preparation.close()
        self.assertEqual(self.head_record(), terminal)
        self.assertEqual(self.canonical_refs(), self.before)

    def test_closed_registration_cannot_be_reopened(self):
        self.preparation.register(); self.preparation.close()
        other = owner.NativeInputPreparationV1(self.context, self.host)
        try:
            with self.assertRaisesRegex(owner.RotationError, 'reconciliation'):
                other.register()
        finally:
            other.close()
        self.assertEqual(self.head_record()['phase'], 'CANCELLED')

    def test_request_can_be_consumed_only_once(self):
        result, finished = self.registered_request()
        with self.assertRaisesRegex(owner.RotationError, 'already consumed'):
            self.preparation.wait_request()
        self.preparation.cancel_now()
        self.assertTrue(finished.wait(5)); self.assertFalse(result['entered'])
        self.assertEqual(self.canonical_refs(), self.before)

    def test_cancel_before_request_refuses_without_archive(self):
        self.preparation.register(); self.preparation.cancel_now()
        with self.assertRaises(owner.RotationError):
            with self.scope(): self.fail('cancelled preparation yielded')
        self.assertEqual(self.head_record()['phase'], 'REGISTERED')
        self.assertEqual(self.canonical_refs(), self.before)

    def test_cancel_during_wait_retains_exact_inert_denial(self):
        result, finished = self.registered_request()
        self.preparation.cancel_now()
        self.assertTrue(finished.wait(5))
        self.assertIn('error', result); self.assertFalse(result['entered'])
        self.assertEqual(self.head_record()['phase'], 'CANCELLED')
        self.assertEqual(self.canonical_refs(), self.before)

    def test_existing_but_not_after_request_event_refuses(self):
        result, finished = self.registered_request()
        state, grant = self.fresh_source(before_request=True)
        with self.assertRaisesRegex(owner.RotationError, 'new raw/window'):
            self.publish(state, grant)
        self.assertTrue(finished.wait(5)); self.assertFalse(result['entered'])
        self.assertEqual(self.canonical_refs(), self.before)

    def test_grant_cannot_be_extended_for_new_observation(self):
        result, finished = self.registered_request()
        state, grant = self.fresh_source()
        grant['expires_at_unix_ms'] += 1
        with self.assertRaisesRegex(owner.RotationError, 'unchanged grant'):
            self.preparation.source_parts(state, grant)
        self.assertTrue(finished.wait(5)); self.assertFalse(result['entered'])
        self.assertEqual(self.canonical_refs(), self.before)

    def test_new_raw_cannot_reuse_old_reported_window(self):
        result, finished = self.registered_request()
        # Existing observe() rejects a regressing callback clock even before
        # READY construction. Preserve that earlier source gate explicitly.
        with self.assertRaisesRegex(self.native.NativeInputError, 'INVALID_OR_REORDERED_LIVE_RECEIPT_CLOCKS'):
            self.fresh_source(window_before_request=True)
        self.preparation.cancel_now()
        self.assertTrue(finished.wait(5)); self.assertFalse(result['entered'])
        self.assertEqual(self.canonical_refs(), self.before)

    def test_source_cannot_replace_prepared_counts(self):
        result, finished = self.registered_request()
        state, grant = self.fresh_source()
        state._binding = dict(state._binding, source_bytes=state._binding['source_bytes']+1)
        with self.assertRaisesRegex(owner.RotationError, 'new raw/window'):
            self.publish(state, grant)
        self.assertTrue(finished.wait(5)); self.assertFalse(result['entered'])
        self.assertEqual(self.canonical_refs(), self.before)

    def test_source_binding_cannot_be_reused(self):
        result, finished = self.registered_request()
        state, grant = self.fresh_source()
        self.preparation.source_parts(state, grant)
        with self.assertRaisesRegex(owner.RotationError, 'unused actual request'):
            self.preparation.source_parts(state, grant)
        self.assertTrue(finished.wait(5)); self.assertFalse(result['entered'])

    def test_foreign_process_code_profile_and_malformed_records_refuse(self):
        self.preparation.register()
        for kind in ('code','profile','dead-producer','malformed','extended-wait','nonstring-grant'):
            value = copy.deepcopy(self.preparation.registration)
            if kind == 'code': value['consumer_sha256'] = '0'*64
            elif kind == 'profile': value['selection']['provider_selection_sha256'] = '0'*64
            elif kind == 'dead-producer': value['producer_process']['pid'] = 2147483647
            elif kind == 'malformed': value['unexpected'] = True
            elif kind == 'nonstring-grant': value['prior_grant_oid'] = 4
            else: value['deadline_monotonic_ns'] += 1
            with self.subTest(kind=kind), self.assertRaises(owner.RotationError):
                owner._native_preparation_validate_v1(self.context, value, self.selected)
        self.assertEqual(self.canonical_refs(), self.before)

    def test_canonical_subject_drift_cannot_issue_request(self):
        self.preparation.register()
        new = owner.write_blob(self.context, b'changed canonical controller\n')
        owner.git(self.root,'update-ref',self.context['controller_ref'],new)
        with self.assertRaisesRegex(owner.RotationError,'SUBJECT_DRIFT'):
            with self.scope(): self.fail('changed predecessor yielded')
        self.assertEqual(self.head_record()['phase'],'REGISTERED')

    def test_profile_drift_after_request_cannot_return_ready(self):
        result, finished = self.registered_request()
        self.current_selection['provider_selection_sha256'] = '0'*64
        state, grant = self.fresh_source()
        with self.assertRaises(owner.RotationError):
            self.publish(state, grant)
        self.assertTrue(finished.wait(5)); self.assertFalse(result['entered'])
        self.assertEqual(self.canonical_refs(), self.before)

    def test_prepared_ready_cannot_be_taken_as_legacy_by_foreign_consumer(self):
        result, finished = self.registered_request()
        state, grant = self.fresh_source()
        source, grant, heads = self.publish(state, grant)
        self.assertTrue(finished.wait(5)); self.assertNotIn('error',result)
        with self.assertRaises(owner.RotationError):
            with self.scope(): self.fail('prepared READY became immediate legacy input')
        with self.assertRaisesRegex(owner.RotationError,'actual one-shot local consumer'):
            owner._native_preparation_require_consumer_v1(self.context,source,grant,heads)

    def test_registered_blob_can_be_pruned_after_request_without_authority_reread(self):
        result, finished = self.registered_request()
        registered = self.preparation.registration_oid
        owner.git(self.root,'prune','--expire','now')
        missing = owner.git_process(self.root,'cat-file','-e',registered)
        self.assertNotEqual(missing.returncode,0)
        state, grant = self.fresh_source()
        self.publish(state, grant)
        self.assertTrue(finished.wait(5)); self.assertNotIn('error',result)

    def test_plain_json_cannot_be_a_local_canonical_preparation(self):
        with self.assertRaisesRegex(owner.RotationError,'actual local retained predecessor'):
            owner._NativePreparationConsumerV1(self.context,dict(self.predecessor),self.retained,self.subject,*self.counts)
        self.assertEqual(self.canonical_refs(),self.before)

    def test_real_cancellation_duplicate_has_no_modify_right(self):
        self.preparation.register()
        wait = owner.NativeCancellationWaitV1(self.preparation.cancellation.descriptor,
            self.preparation.producer,self.preparation.reservation_id)
        try:
            self.assertFalse(wait.k.SetEvent(wait.handle))
            self.preparation.cancellation.check()
        finally:
            wait.close()

    def test_mailbox_read_waits_for_existing_namespace_gate(self):
        refs = owner.native_input_revision_refs_v1(self.context)
        started, finished = threading.Event(), threading.Event()
        result = {}
        def read():
            started.set()
            try:
                with owner._CUSTODY.git_scope(self.root, owner.fixed_git(), owner.git_environment()):
                    result['heads'] = owner._native_preparation_heads_v1(self.context, refs.values())
            except BaseException as error:
                result['error'] = error
            finally:
                finished.set()
        with owner.namespace_gate(self.context):
            thread = threading.Thread(target=read)
            thread.start()
            self.assertTrue(started.wait(2))
            self.assertFalse(finished.wait(.1), 'mailbox read crossed actual writer gate')
        thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertNotIn('error', result)
        self.assertEqual(result['heads'], {ref: None for ref in refs.values()})

    def test_custody_read_failure_is_never_retried(self):
        with mock.patch.object(owner, 'read_refs', side_effect=owner.RotationError('CONSTRUCTED_CUSTODY_REFUSAL')) as read:
            with self.assertRaisesRegex(owner.RotationError, 'CUSTODY_REFUSAL'):
                owner._native_preparation_heads_v1(self.context, [])
        self.assertEqual(read.call_count, 1)
        self.assertEqual(self.canonical_refs(), self.before)

    def test_expired_scheduling_record_cannot_issue_request(self):
        self.preparation.register()
        record = copy.deepcopy(self.preparation.registration)
        record['created_wall_ms'] -= 30001
        record['deadline_wall_ms'] -= 30001
        record['created_monotonic_ns'] -= 30001 * 1000000
        record['deadline_monotonic_ns'] -= 30001 * 1000000
        ref = owner.native_input_revision_refs_v1(self.context)['source']
        oid = owner.write_blob(self.context, owner.canonical(record))
        owner.update_refs(self.context, {ref: (oid, self.preparation.registration_oid)}, {})
        with self.assertRaisesRegex(owner.RotationError, 'scheduling interval expired'):
            with self.scope(): self.fail('expired inert registration yielded')
        self.assertEqual(self.head_record(), record)
        self.assertEqual(self.canonical_refs(), self.before)

    def test_scheduling_expiry_cannot_publish_late_source(self):
        result, finished = self.registered_request()
        state, grant = self.fresh_source()
        for key in ('created_wall_ms', 'deadline_wall_ms'):
            self.preparation.registration[key] -= 30001
        for key in ('created_monotonic_ns', 'deadline_monotonic_ns'):
            self.preparation.registration[key] -= 30001 * 1000000
        with self.assertRaisesRegex(owner.RotationError, 'scheduling interval expired'):
            self.publish(state, grant)
        self.assertTrue(finished.wait(5)); self.assertFalse(result['entered'])
        self.assertEqual(self.canonical_refs(), self.before)

    def test_grant_ref_drift_refuses_before_ready(self):
        result, finished = self.registered_request()
        refs = owner.native_input_revision_refs_v1(self.context)
        altered = owner.write_blob(self.context, b'constructed foreign grant\n')
        owner.update_refs(self.context, {refs['grant']: (altered, None)}, {})
        with self.assertRaisesRegex(owner.RotationError, 'request changed before READY'):
            owner.native_preparation_prior_v1(self.context, owner.read_refs(self.root, refs.values()))
        self.assertTrue(finished.wait(5)); self.assertFalse(result['entered'])
        self.assertEqual(owner.read_ref(self.root, refs['grant']), altered)
        self.assertEqual(self.canonical_refs(), self.before)

    def test_request_ref_replacement_is_not_overwritten_by_cleanup(self):
        result, finished = self.registered_request()
        refs = owner.native_input_revision_refs_v1(self.context)
        replacement = dict(self.preparation.request, source_tokens=self.counts[1]+1)
        oid = owner.write_blob(self.context, owner.canonical(replacement))
        owner.update_refs(self.context, {refs['source']: (oid, self.preparation.request_oid)}, {})
        self.assertTrue(finished.wait(5)); self.assertFalse(result['entered'])
        with self.assertRaisesRegex(owner.RotationError, 'request changed before READY'):
            owner.native_preparation_prior_v1(self.context, owner.read_refs(self.root, refs.values()))
        self.preparation.close()
        self.assertEqual(owner.read_ref(self.root, refs['source']), oid)
        self.assertEqual(self.canonical_refs(), self.before)

    def test_legacy_immediate_ready_keeps_original_freshness(self):
        self.preparation.accepted_at = (time.time_ns()//1000000-2, time.monotonic_ns()-2000000)
        state, grant = self.fresh_source()
        signal = owner.NativeCancellationSignalV1('d'*32)
        self.stack.callback(signal.close)
        source = self.snapshot(state, grant, 'd'*32, signal)
        owner._validate_native_revision_v1(self.context, source, grant, self.native)
        refs = owner.native_input_revision_refs_v1(self.context)
        updates = {refs['source']: (owner.write_blob(self.context, owner.canonical(source)), None),
                   refs['grant']: (owner.write_blob(self.context, owner.canonical(grant)), None)}
        owner.update_refs(self.context, updates, {})
        with self.scope() as value:
            self.assertIsNone(value)
        expired = copy.deepcopy(source)
        expired['exact_usage']['received_at_unix_ms'] -= 30001
        expired['observed_monotonic_ns'] -= 30001*1000000
        with self.assertRaises(owner.RotationError):
            owner._validate_native_revision_v1(self.context, expired, grant, self.native)
        self.assertEqual(self.canonical_refs(), self.before)

    def test_byte_and_token_cheap_routes_do_not_touch_preparation(self):
        roadmap = self.context['run_root']/'ROADMAP.md'
        roadmap.write_bytes(b'constructed roadmap\n')
        predecessor = dict(self.predecessor, projection_generation_id='G0001',
            state_path=self.file.relative_to(self.root).as_posix(), roadmap_path=roadmap.relative_to(self.root).as_posix())
        encoding = self.context['run_root']/'offline-encoding'
        encoding.write_bytes(b'constructed tokenizer DATA only\n')
        with mock.patch.object(owner, 'resolve_predecessor', return_value=predecessor), \
             mock.patch.object(owner, 'retained_owner_paths', return_value=[]), \
             mock.patch.object(self.helper, 'prepare_canonical_draft', return_value={'triggered':False,'live_bytes':1,'live_tokens':1}), \
             mock.patch.object(owner, '_native_preparation_scope_v1', side_effect=AssertionError('cheap route entered preparation')), \
             mock.patch.object(owner, '_native_selection_v1', side_effect=AssertionError('cheap route selected native source')):
            for tokenizer in (None, encoding):
                with self.subTest(tokens=tokenizer is not None):
                    result = owner.run_canonical_rotation_v1(self.context, 'absent-owner-map.json', {}, tokenizer_encoding=tokenizer)
                    self.assertEqual(result['status'], 'NOT_TRIGGERED')
        self.assertEqual(self.canonical_refs(), self.before)
        self.assertEqual(self.head_record(), {})

    def test_factory_binds_selected_owner_and_distinct_producer_copy(self):
        source,helper = _preparation_fixture_support()
        loaded = helper.load_live_claim_v1(_preparation_fixture_pin(SCRIPTS/'claim-run-rotation.py'),source._np_read_pin)
        self.assertNotIn(loaded.__name__,sys.modules)
        self.assertIs(loaded.native_preparation_for_owned_stdio_v1.__globals__,loaded.__dict__)
        selected_path = self.root/'skills/implementaudit/scripts/compaction-source-owner-codex-app.py'
        selected_path.parent.mkdir(parents=True)
        selected_path.write_bytes(SOURCE_TEMPLATE.read_bytes())
        selected_source = _preparation_fixture_load('_preparation_selected_windows_owner',selected_path)
        producer_path = self.root/'producer/compaction-source-owner-codex-app.py'
        producer_path.parent.mkdir();producer_path.write_bytes(_preparation_fixture_producer_bytes())
        source_pin = _preparation_fixture_pin(producer_path)
        fixture_pin = _preparation_fixture_pin(self.file)
        dependencies = {name:fixture_pin for name in ('owned_stdio_loop.py','claim-run-rotation.py','bounded_source_owner.py')}
        dependencies['compaction-source-owner-codex-app.py'] = source_pin
        provider = {'producer_dependencies':dependencies,'capture_producer_pin':fixture_pin}
        provider_path = self.root/'provider.json';provider_path.write_bytes(loaded.canonical(provider))
        held = [loaded.PinnedFile(path) for path in (selected_path,provider_path)]
        for value in held:self.stack.callback(value.close)
        selected = dict(self.current_selection,producer_sha256=_preparation_fixture_pin(selected_path)['sha256'])
        producer = types.SimpleNamespace(pins={'runner':fixture_pin,'loop':fixture_pin,'claim':fixture_pin,
            'helper':fixture_pin,'source_owner':source_pin}, claim=loaded, loop=types.SimpleNamespace(),
            producer_identity=loaded.native_process_identity_v1(os.getpid()), process=self.host,
            check=mock.Mock(), send=mock.Mock(side_effect=AssertionError('model/send forbidden')))
        producer.loop._live_producer = producer
        runtime = (provider,None,None,None,None)
        with mock.patch.object(loaded,'_native_selection_v1',return_value=selected), \
             mock.patch.object(loaded,'_NATIVE_PRIVATE_PROFILE_V1',(self.root,selected,held)):
            cap = selected_source.prepare_rotation_input_v1(runtime,producer,loaded,self.context)
            try:
                self.assertIs(cap._producer,producer)
                self.assertEqual(producer.check.call_count,1)
                self.assertNotIn(loaded.__name__,sys.modules)
                with self.assertRaises(loaded.RotationError):
                    loaded.native_preparation_for_owned_stdio_v1(runtime,producer,self.context,producer_path)
                producer.pins = dict(producer.pins,source_owner=dict(source_pin,sha256='0'*64))
                with self.assertRaisesRegex(loaded.RotationError,'dependency closure'):
                    selected_source.prepare_rotation_input_v1(runtime,producer,loaded,self.context)
            finally:
                cap.close()
        producer.send.assert_not_called()
        self.assertEqual(self.head_record(),{})



if __name__ == '__main__':
    unittest.main()
