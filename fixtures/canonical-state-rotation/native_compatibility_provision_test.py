#!/usr/bin/env python3
"""Portable provisioner controls over constructed installation receipts/runtime selections.

The real provisioner and current pure CSO validator execute. Manifest source
rows are bound to the working source bytes in this fixture because final
composition owns the production pins. Controller, live identity, file custody
and CLAIM release receiving are explicit stand-ins; actual temporary file bytes
are read. No native image, model, credentials, installation, real grant or actual
release qualification is exercised.
"""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock


REPO = Path(__file__).resolve().parents[2]
PROVISION = REPO / 'scripts/native-entry-provision.py'
PEERS = REPO / 'source-peers/native-runtime'


def load(name, path, raw=None):
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_bytes() if raw is None else raw, str(path), 'exec', dont_inherit=True), module.__dict__)
    return module


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def record_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii')


def installation_receipt(binary):
    return {'schema': 'implementaudit.codex-vendor-installation-receipt.v1',
        'artifact': {'release': '0.175.0', 'platform': 'windows-x86_64',
                     'bytes': binary['bytes'], 'sha256': binary['sha256']},
        'method': 'OPENAI_VENDOR_MANAGED_INSTALLATION',
        'evidence': [{'locator': 'fixture:constructed-installation-not-actual-provenance', 'sha256': 'e' * 64}],
        'authority_ceiling': 'NONE'}


def compatibility(receipt, receipt_pin):
    return {'schema': 'implementaudit.codex-owned-stdio-compatibility.v2',
        'artifact': copy.deepcopy(receipt['artifact']),
        'origin': {'kind': 'OPENAI_VENDOR_MANAGED_INSTALLATION', 'receipt': dict(receipt_pin)},
        'observation': {'grammar_id': 'codex-app-server-0.174.0-windows-owned-stdio-v1',
                        'config_contract': 'DG18-OWNED-STDIO-CONFIG-V2',
                        'source_contract': 'DG18-OWNED-STDIO-SOURCE-V1'},
        'acquisition': 'DIRECT_OWNED_RUNTIME_CHECKS_V1', 'authority_ceiling': 'NONE'}


class ProvisionCompatibilityControls(unittest.TestCase):
    def setUp(self):
        self.provision = load('_compatibility_provision', PROVISION)
        self.temporary = tempfile.TemporaryDirectory(prefix='native-compatibility-provision-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.target = self.root / 'target'
        self.scripts = self.target / self.provision.SCRIPTS
        self.scripts.mkdir(parents=True)
        self.producer = self.root / 'producer'
        self.producer.mkdir()
        self.profile = self.root / 'profile'
        self.profile.mkdir()
        (self.profile / 'config.toml').write_bytes(b'model = "fixture-only"\n')
        self.rows = {}
        for name in (self.provision.OWNER_NAME, self.provision.LOOP_NAME,
                     self.provision.RUNNER_NAME, self.provision.HELPER_NAME):
            parent = PEERS / ('skills/implementaudit/scripts' if name == self.provision.HELPER_NAME else 'prospective-or')
            raw = (parent / name).read_bytes()
            self.rows[name] = {'raw': raw, 'bytes': len(raw), 'sha256': sha(raw), 'path': str(parent / name)}
            (self.producer / name).write_bytes(raw)
        self.owner = self.scripts / self.provision.OWNER_NAME
        self.owner.write_bytes(self.rows[self.provision.OWNER_NAME]['raw'])
        self.claim_path = self.scripts / 'claim-run-rotation.py'
        self.claim_raw = b'# Constructed CLAIM dependency; never executed.\n'
        self.claim_path.write_bytes(self.claim_raw)
        self.image = self.root / 'constructed-image.exe'
        self.image.write_bytes(b'fixture bytes; never executed\n')
        self.binary = self.provision.binary_pin(str(self.image))
        self.receipt = installation_receipt(self.binary)
        self.receipt_path = self.root / 'installation-receipt.json'
        self.receipt_path.write_bytes(record_bytes(self.receipt))
        self.record = compatibility(self.receipt, self.provision.pin_of(
            self.receipt_path, self.receipt_path.read_bytes()))
        self.record_path = self.root / 'compatibility.json'
        self.record_path.write_bytes(record_bytes(self.record))
        self.identity = {'pid': 123, 'creation_filetime': 456, 'image': str(Path(sys.executable).resolve())}
        self.authorities = {'controller': 'c' * 40, 'pointer': 'p' * 40, 'marker': 'm' * 40}
        self.context = {'repo': self.target, 'controller': 'fixture-controller', 'claim_id': '1' * 32,
                        'run_root_identity': 'fixture-run', 'controller_oid': 'c' * 40}
        self.held_paths = set()
        active = self.held_paths

        class FixturePinnedFile:
            """Portable handle lifetime stand-in; Windows exclusion is not qualified here."""
            native = None

            def __init__(self, path, *, max_bytes):
                self.path, self.max_bytes = Path(path), max_bytes

            def __enter__(self):
                self.fd = os.open(self.path, os.O_RDONLY)
                active.add(self.path)
                return self

            def read(self):
                os.lseek(self.fd, 0, os.SEEK_SET)
                return os.read(self.fd, self.max_bytes + 1)

            def __exit__(self, *args):
                active.remove(self.path)
                os.close(self.fd)

        self.claim = types.SimpleNamespace(
            discover=mock.Mock(return_value=self.context),
            git=lambda root, *args: (('d' if args[-1] == 'HEAD' else 'e') * 40 + '\n').encode(),
            authorities=lambda context: dict(self.authorities), managed=lambda context: dict(self.authorities),
            require_current_generation_join_v1=lambda context: {'receipt_token': 'refs/fixture/join@' + 'f' * 40},
            resolve_pre_pointer_guards=lambda context: {'predecessor': {
                'receipt_ref': 'refs/fixture/prior', 'receipt_oid': 'b' * 40}},
            canonical=self.provision.canonical, safe_chain=mock.Mock(),
            native_process_identity_v1=lambda pid: dict(self.identity),
            RotationError=RuntimeError, _verify_selected_release_v2=mock.Mock(),
            _window_entitlement_v2=mock.Mock(), PinnedFile=FixturePinnedFile,
            native_held_image_sha256_v1=lambda held: sha(held.read()),
        )
        original_load = self.provision.load_from_bytes

        def fixture_load(name, path, raw):
            if path == self.claim_path:
                self.assertEqual(raw, self.claim_raw)
                return self.claim
            source = original_load(name, path, raw)
            if name == '_provision_compatibility_owner':
                validator = source.require_owned_stdio_installation_receipt_v1

                def receive(artifact, receipt):
                    self.assertIn(self.image, active)
                    self.assertIn(self.receipt_path, active)
                    return validator(artifact, receipt)

                source.require_owned_stdio_installation_receipt_v1 = receive
            return source

        self.source = original_load('_fixture_pure_owner', self.producer / self.provision.OWNER_NAME,
                                    self.rows[self.provision.OWNER_NAME]['raw'])

        for patch in (
            mock.patch.object(self.provision, 'manifest_rows', return_value=self.rows),
            mock.patch.object(self.provision, 'target_claim', return_value=(self.claim_path, self.claim_raw)),
            mock.patch.object(self.provision, 'load_from_bytes', side_effect=fixture_load),
            mock.patch.object(self.provision.subprocess, 'run', side_effect=AssertionError('subprocess forbidden')),
            mock.patch.object(self.provision.subprocess, 'Popen', side_effect=AssertionError('native launch forbidden')),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def options(self, **changes):
        value = dict(target=str(self.target), producer_root=str(self.producer), controller='fixture-controller',
                     binary=str(self.image), installation_receipt=str(self.receipt_path),
                     compatibility_record=None, codex_home=None,
                     owner_decision_locator='decision:fixture-only', operator='fixture-operator',
                     operation='fixture-op', expires_at_ms=2 ** 62, maximum_seconds=600,
                     model='fixture-model', model_provider='fixture-provider',
                     initialize_json='{"clientInfo":{"name":"fixture"},"capabilities":{"experimentalApi":true}}',
                     initial_schema=None, managed_schema=None, out=str(self.root / 'template.json'), execute=False)
        value.update(changes)
        return types.SimpleNamespace(**value)

    def facts(self, **kwargs):
        return self.provision.stage_a_environment_facts_v1(
            self.target, self.producer, 'fixture-controller', str(self.image), self.claim, **kwargs)

    def grant(self, schema=None):
        facts = self.facts()
        facts['schema'] = schema or self.provision.POINTER_STAGE_A
        if facts['schema'] not in self.provision.POINTER_STAGE_A_SCHEMAS:
            facts['initial_guard_sha256'] = '9' * 64
        if facts['schema'] in self.provision.CURRENT_STAGE_A_SCHEMAS:
            facts['native_compatibility'] = copy.deepcopy(self.record)
        decisions, initialize = self.provision.stage_a_owner_decisions_v1(self.options(), now_ms=1)
        return dict(self.provision.stage_a_template_v1(decisions, initialize, facts), runner_process=self.identity)

    def select(self, grant, *, execute=False):
        path = self.root / 'grant.json'
        path.write_bytes(self.provision.canonical(grant))
        return self.provision.command_select_stage_a(self.options(grant=str(path), execute=execute))

    def test_owner_decisions_still_precede_compatibility_and_environment(self):
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'OWNER_DECISION_LOCATOR_ABSENT'):
            self.provision.command_stage_a_template(self.options(owner_decision_locator=None,
                installation_receipt=None, target=str(self.root / 'absent'), execute=True))
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'NATIVE_COMPATIBILITY_INPUT_ABSENT'):
            self.provision.command_stage_a_template(self.options(installation_receipt=None,
                target=str(self.root / 'absent'), execute=True))
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'NATIVE_COMPATIBILITY_INPUT_AMBIGUOUS'):
            self.provision.command_stage_a_template(self.options(compatibility_record=str(self.record_path),
                target=str(self.root / 'absent'), execute=True))
        self.assertFalse((self.root / 'template.json').exists())

    def test_duplicate_and_nonfinite_receiving_json_refuse_at_acquisition(self):
        cases = [(b'{"schema":1,"schema":2}', 'DUPLICATE_JSON_FIELD'),
                 (b'{"artifact":{"bytes":1,"bytes":2}}', 'DUPLICATE_JSON_FIELD')]
        cases += [(b'{"number":' + number + b'}', 'NONFINITE_JSON_NUMBER')
                  for number in (b'NaN', b'Infinity', b'-Infinity', b'1e1000')]
        for wire, reason in cases:
            with self.subTest(wire=wire):
                self.record_path.write_bytes(wire)
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, reason):
                    self.provision.read_compatibility_record_v1(str(self.record_path))
                self.receipt_path.write_bytes(wire)
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, reason):
                    self.provision.read_installation_receipt_v1(
                        str(self.receipt_path), self.binary, self.claim, self.source)
                self.assertEqual(self.held_paths, set())

    def test_compatibility_bound_is_canonical_ascii_and_inclusive(self):
        # Acquisition bound only; this extra-key object is not an admissible v2 selection.
        value = {'padding': 'x'}
        remaining = 32768 - len(record_bytes(value))
        value['padding'] += 'x' * remaining
        self.assertEqual(len(record_bytes(value)), 32768)
        self.record_path.write_text(json.dumps(value, indent=2), encoding='utf-8')  # Presentation may exceed the canonical bound.
        received = self.provision.read_compatibility_record_v1(str(self.record_path))
        self.assertEqual(received, value)
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'NATIVE_COMPATIBILITY_CURRENT_V2_REQUIRED'):
            self.provision.validate_stage_a_compatibility_v1(self.producer, self.binary, received, claim=self.claim)
        value['padding'] += 'x'
        self.record_path.write_bytes(record_bytes(value))
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'NATIVE_COMPATIBILITY_BOUND'):
            self.provision.read_compatibility_record_v1(str(self.record_path))
        value['padding'] = '\u00e9' * 6000
        self.record_path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
        self.assertLess(self.record_path.stat().st_size, 32768)
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'NATIVE_COMPATIBILITY_BOUND'):
            self.provision.read_compatibility_record_v1(str(self.record_path))

    def test_explicit_v2_record_receives_same_actual_installation(self):
        result = self.provision.command_stage_a_template(self.options(
            installation_receipt=None, compatibility_record=str(self.record_path)))
        self.assertEqual(result['template']['native_compatibility'], self.record)
        self.assertNotIn(str(self.record_path), json.dumps(result['template']))
        self.assertEqual(self.held_paths, set())

    def test_receipt_byte_and_canonical_bounds_refuse(self):
        self.receipt_path.write_bytes(b' ' * (65536 + 1))
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'INSTALLATION_RECEIPT_BOUND'):
            self.provision.read_installation_receipt_v1(
                str(self.receipt_path), self.binary, self.claim, self.source)
        receipt = copy.deepcopy(self.receipt)
        receipt['evidence'] = [{'locator': '\u00e9' * 4096, 'sha256': 'a' * 64} for _ in range(3)]
        self.receipt_path.write_bytes(json.dumps(receipt, ensure_ascii=False).encode('utf-8'))
        self.assertLess(self.receipt_path.stat().st_size, 65536)
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'INSTALLATION_RECEIPT_BOUND'):
            self.provision.read_installation_receipt_v1(
                str(self.receipt_path), self.binary, self.claim, self.source)
        self.assertEqual(self.held_paths, set())

    def test_receipt_schema_and_evidence_use_actual_cso_validator(self):
        cases = []
        for field, value in (('schema', 'wrong'), ('method', 'UNVERIFIED_COPY'),
                             ('authority_ceiling', 'MODEL_TURN'), ('extra', True)):
            receipt = copy.deepcopy(self.receipt)
            receipt[field] = value
            cases.append((receipt, 'NATIVE_INSTALLATION_RECEIPT_BINDING'))
        for evidence in ([], [self.receipt['evidence'][0]] * 9,
                         [{'locator': '', 'sha256': 'a' * 64}],
                         [{'locator': 'x' * 4097, 'sha256': 'a' * 64}],
                         [{'locator': 'fixture', 'sha256': 'not-a-digest'}]):
            receipt = copy.deepcopy(self.receipt)
            receipt['evidence'] = evidence
            cases.append((receipt, 'NATIVE_INSTALLATION_RECEIPT_EVIDENCE'))
        for receipt, reason in cases:
            with self.subTest(reason=reason, keys=sorted(receipt)):
                self.receipt_path.write_bytes(record_bytes(receipt))
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, reason):
                    self.provision.command_stage_a_template(self.options(execute=True))
                self.assertFalse((self.root / 'template.json').exists())
                self.assertEqual(self.held_paths, set())

    def test_generation_binding_and_selection_preserve_exact_record(self):
        options = self.options(execute=True)
        result = self.provision.command_stage_a_template(options)
        template = json.loads(Path(options.out).read_bytes())
        self.assertEqual(result['status'], 'STAGE_A_TEMPLATE_WRITTEN_UNBOUND')
        self.assertEqual(template['schema'], 'implementaudit.or-owned-stdio-stage-a.v3')
        self.assertEqual(template['native_compatibility'], self.record)
        self.assertNotIn(str(self.record_path), json.dumps(template))
        self.assertEqual(template['runner_process'], self.provision.RUN_TIME_BINDING)
        self.assertEqual(template['owner_decision_locator'], options.owner_decision_locator)
        self.assertEqual(set(template['native_compatibility']),
                         {'schema', 'artifact', 'origin', 'observation', 'acquisition', 'authority_ceiling'})
        self.assertEqual(template['native_compatibility']['authority_ceiling'], 'NONE')
        self.assertNotIn('native_compatibility', result['owner_decision_fields'])
        identity_path = self.root / 'driver-identity.json'
        identity_path.write_bytes(self.provision.canonical({'driver_process': self.identity, 'operation': 'fixture-op'}))
        bound_path = self.root / 'bound-grant.json'
        bound = self.provision.command_stage_a_bind(self.options(template=options.out,
            driver_identity=str(identity_path), out=str(bound_path), execute=True))
        self.assertEqual(bound['changed_fields'], ['runner_process'])
        grant = json.loads(bound_path.read_bytes())
        self.assertEqual(grant['native_compatibility'], self.record)
        selected = self.select(grant, execute=True)
        self.assertEqual(selected['status'], 'STAGE_A_GRANT_SELECTED')
        pin, template_bytes = self.provision.normalized((self.producer / self.provision.RUNNER_NAME).read_bytes(),
                                                       'OR_STAGE_A_GRANT_PIN')
        self.assertEqual(pin['sha256'], sha(self.provision.canonical(grant)))
        self.assertEqual(template_bytes, self.rows[self.provision.RUNNER_NAME]['raw'])
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'STAGE_A_ALREADY_SELECTED_REPROVISION_REFUSED'):
            self.select(grant, execute=True)

    def test_current_initial_forms_require_explicit_new_names(self):
        self.authorities.update(pointer=None, marker=None)
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'STAGE_A_INITIAL_SCHEMA_REQUIRED'):
            self.provision.command_stage_a_template(self.options())
        for choice, schema in (('initial-v2', 'implementaudit.or-owned-stdio-stage-a.initial-v2'),
                               ('named-initial-v2', 'implementaudit.or-owned-stdio-stage-a.named-initial-v2')):
            with self.subTest(choice=choice):
                template = self.provision.command_stage_a_template(self.options(initial_schema=choice))['template']
                self.assertEqual(template['schema'], schema)
                self.assertEqual(template['native_compatibility'], self.record)
                self.assertIn('initial_guard_sha256', template)
                self.assertEqual(self.select(dict(template, runner_process=self.identity))['status'], 'DRY_RUN_NO_WRITES')
        for choice in ('initial-v1', 'named-initial-v1', 'v3', 'named', ''):
            with self.subTest(choice=choice):
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'STAGE_A_INITIAL_SCHEMA'):
                    self.provision.command_stage_a_template(self.options(initial_schema=choice))

    def test_named_managed_template_binds_and_selects_without_initial_guards(self):
        with mock.patch.object(self.claim, 'resolve_pre_pointer_guards',
                               side_effect=AssertionError('managed route used initial guards')) as initial, \
             mock.patch.object(self.claim, 'require_current_generation_join_v1',
                               wraps=self.claim.require_current_generation_join_v1) as joined, \
             mock.patch.object(self.claim, 'managed', wraps=self.claim.managed) as managed:
            result = self.provision.command_stage_a_template(self.options(managed_schema='named-v3', execute=True))
        template = json.loads(Path(result['template_path']).read_bytes())
        self.assertEqual(template['schema'], 'implementaudit.or-owned-stdio-stage-a.named-v3')
        self.assertEqual(template['effect'], 'ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION')
        self.assertEqual(len(template), 21)
        self.assertNotIn('initial_guard_sha256', template)
        self.assertEqual(template['expected_old'], self.authorities)
        self.assertEqual(template['receipt_token'], 'refs/fixture/join@' + 'f' * 40)
        self.assertEqual(template['native_compatibility'], self.record)
        joined.assert_called_once_with(self.context)
        managed.assert_called_once_with(self.context)
        initial.assert_not_called()
        identity = self.root / 'driver-identity.json'
        identity.write_bytes(self.provision.canonical({'driver_process': self.identity, 'operation': 'fixture-op'}))
        output = self.root / 'bound-named-grant.json'
        bound = self.provision.command_stage_a_bind(self.options(template=result['template_path'],
            driver_identity=str(identity), out=str(output), execute=True))
        self.assertEqual(bound['changed_fields'], ['runner_process'])
        grant = json.loads(output.read_bytes())
        self.assertEqual({k: v for k, v in grant.items() if k != 'runner_process'},
                         {k: v for k, v in template.items() if k != 'runner_process'})
        self.assertEqual(self.select(grant, execute=True)['status'], 'STAGE_A_GRANT_SELECTED')

    def test_unnamed_managed_default_and_explicit_v3_preserve_join(self):
        for choice in (None, 'v3'):
            with self.subTest(choice=choice), \
                 mock.patch.object(self.claim, 'resolve_pre_pointer_guards',
                                   side_effect=AssertionError('managed route used initial guards')), \
                 mock.patch.object(self.claim, 'require_current_generation_join_v1',
                                   wraps=self.claim.require_current_generation_join_v1) as joined:
                template = self.provision.command_stage_a_template(self.options(managed_schema=choice))['template']
                self.assertEqual(template['schema'], 'implementaudit.or-owned-stdio-stage-a.v3')
                self.assertEqual(template['effect'], 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION')
                self.assertNotIn('initial_guard_sha256', template)
                self.assertEqual(len(template), 21)
                joined.assert_called_once_with(self.context)

    def test_managed_choice_refuses_before_pointer_even_with_initial_choice(self):
        self.authorities.update(pointer=None, marker=None)
        for managed in ('v3', 'named-v3'):
            for initial in (None, 'initial-v2', 'named-initial-v2'):
                with self.subTest(managed=managed, initial=initial):
                    output = self.root / ('pre-pointer-' + managed + '-' + str(initial) + '.json')
                    with self.assertRaisesRegex(self.provision.ProvisionRefusal,
                                               '^STAGE_A_MANAGED_SCHEMA_NOT_APPLICABLE_NO_POINTER$'):
                        self.provision.command_stage_a_template(self.options(
                            managed_schema=managed, initial_schema=initial, out=str(output), execute=True))
                    self.assertFalse(output.exists())

    def test_initial_choice_still_refuses_on_managed_state(self):
        for managed in (None, 'v3', 'named-v3'):
            for initial in ('initial-v2', 'named-initial-v2'):
                with self.subTest(managed=managed, initial=initial):
                    with self.assertRaisesRegex(self.provision.ProvisionRefusal,
                                               '^STAGE_A_INITIAL_SCHEMA_NOT_APPLICABLE_POINTER_EXISTS$'):
                        self.provision.command_stage_a_template(self.options(
                            managed_schema=managed, initial_schema=initial, execute=True))
                    self.assertFalse((self.root / 'template.json').exists())

    def test_unknown_managed_choice_is_a_structured_refusal(self):
        for index, choice in enumerate(('', 'v2', 'named', 'initial-v2', 'named-initial-v2',
                                        'implementaudit.or-owned-stdio-stage-a.named-v3')):
            with self.subTest(choice=choice):
                output = self.root / ('invalid-managed-' + str(index) + '.json')
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, '^STAGE_A_MANAGED_SCHEMA$'):
                    self.provision.command_stage_a_template(self.options(
                        managed_schema=choice, out=str(output), execute=True))
                self.assertFalse(output.exists())

    def test_named_managed_effect_and_field_mismatches_refuse_before_selection(self):
        template = self.provision.command_stage_a_template(self.options(managed_schema='named-v3'))['template']
        grant = dict(template, runner_process=self.identity)
        self.assertEqual(self.select(grant)['status'], 'DRY_RUN_NO_WRITES')
        for changed in (dict(grant, effect='ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION'),
                        dict(grant, schema='implementaudit.or-owned-stdio-stage-a.v3'),
                        dict(grant, initial_guard_sha256='a' * 64),
                        {k: v for k, v in grant.items() if k != 'native_compatibility'},
                        dict(grant, unexpected=True)):
            with self.subTest(schema=changed['schema'], keys=sorted(changed)):
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, '^STAGE_A_GRANT_SCOPE$'):
                    self.select(changed, execute=True)
                self.assertEqual((self.producer / self.provision.RUNNER_NAME).read_bytes(),
                                 self.rows[self.provision.RUNNER_NAME]['raw'])

    def test_cli_exposes_managed_schema_without_enabling_execution(self):
        with mock.patch.object(self.provision, 'command_stage_a_template',
                               return_value={'status': 'FIXTURE_ARGUMENT_RECEIVING'}) as command, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.provision.main(['stage-a-template', '--target', str(self.target),
                '--producer-root', str(self.producer), '--managed-schema', 'named-v3']), 0)
        options = command.call_args.args[0]
        self.assertEqual(options.managed_schema, 'named-v3')
        self.assertIsNone(options.initial_schema)
        self.assertFalse(options.execute)

    def test_legacy_grants_retain_exact_original_field_sets(self):
        legacy = ('implementaudit.or-owned-stdio-stage-a.v2',
                  'implementaudit.or-owned-stdio-stage-a.initial-v1',
                  'implementaudit.or-owned-stdio-stage-a.named-initial-v1')
        with mock.patch.object(self.provision, 'validate_stage_a_compatibility_v1') as validator:
            for schema in legacy:
                with self.subTest(schema=schema):
                    grant = self.grant(schema)
                    self.assertNotIn('native_compatibility', grant)
                    self.assertEqual(self.select(grant)['status'], 'DRY_RUN_NO_WRITES')
                    with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'STAGE_A_GRANT_SCOPE'):
                        self.select(dict(grant, native_compatibility=self.record))
            validator.assert_not_called()

    def test_current_grants_refuse_missing_or_extra_fields_without_selection(self):
        grant = self.grant()
        for changed in (dict(grant, compatibility_record=str(self.record_path)),
                        {k: v for k, v in grant.items() if k != 'native_compatibility'},
                        dict(grant, initial_guard_sha256='a' * 64)):
            with self.subTest(keys=sorted(changed)):
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'STAGE_A_GRANT_SCOPE'):
                    self.select(changed, execute=True)
        self.assertEqual((self.producer / self.provision.RUNNER_NAME).read_bytes(),
                         self.rows[self.provision.RUNNER_NAME]['raw'])

    def test_claimed_qualification_unknown_contract_and_changed_artifact_refuse(self):
        cases = []
        for extra, value in (('qualified', True), ('receiving', {'disposition': 'SUPPORTED'}),
                             ('properties', {'startup': {'status': 'ESTABLISHED'}})):
            record = copy.deepcopy(self.record)
            record[extra] = value
            cases.append((record, 'NATIVE_COMPATIBILITY_RECORD'))
        record = copy.deepcopy(self.record)
        record['observation']['config_contract'] = 'DG18-OWNED-STDIO-CONFIG-V1'
        cases.append((record, 'NATIVE_COMPATIBILITY_OBSERVATION'))
        record = copy.deepcopy(self.record)
        record['artifact']['release'] = '0.175.0-preview'
        cases.append((record, 'NATIVE_COMPATIBILITY_ARTIFACT'))
        record = copy.deepcopy(self.record)
        record['artifact']['sha256'] = '0' * 64
        cases.append((record, 'NATIVE_COMPATIBILITY_ARTIFACT'))
        record = copy.deepcopy(self.record)
        record['schema'] = 'implementaudit.codex-owned-stdio-compatibility.v1'
        cases.append((record, 'NATIVE_COMPATIBILITY_CURRENT_V2_REQUIRED'))
        for record, reason in cases:
            with self.subTest(reason=reason):
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, reason):
                    self.select(dict(self.grant(), native_compatibility=record), execute=True)
                self.assertEqual((self.producer / self.provision.RUNNER_NAME).read_bytes(),
                                 self.rows[self.provision.RUNNER_NAME]['raw'])

    def test_receipt_substitution_and_artifact_mismatch_refuse_before_selection(self):
        grant = self.grant()
        original = self.receipt_path.read_bytes()
        self.receipt_path.write_bytes(original + b'\n')
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'INSTALLATION_RECEIPT_PIN_DIFFERS'):
            self.select(grant, execute=True)
        changed = copy.deepcopy(self.receipt)
        changed['artifact']['release'] = '0.176.0'
        self.receipt_path.write_bytes(record_bytes(changed))
        grant['native_compatibility']['origin']['receipt'] = self.provision.pin_of(
            self.receipt_path, self.receipt_path.read_bytes())
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'NATIVE_INSTALLATION_RECEIPT_BINDING'):
            self.select(grant, execute=True)
        self.assertEqual((self.producer / self.provision.RUNNER_NAME).read_bytes(),
                         self.rows[self.provision.RUNNER_NAME]['raw'])
        self.assertEqual(self.held_paths, set())

    def test_actual_image_change_refuses_receiving_and_selection(self):
        grant = self.grant()
        self.image.write_bytes(b'different constructed executable bytes\n')
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'INSTALLATION_IMAGE_PIN_DIFFERS'):
            self.select(grant, execute=True)
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'INSTALLATION_RECEIPT_IMAGE_DIFFERS'):
            self.provision.command_stage_a_template(self.options(execute=True))
        self.assertFalse((self.root / 'template.json').exists())
        self.assertEqual(self.held_paths, set())

    def test_receipt_alias_and_missing_receipt_refuse(self):
        alias = self.root / 'receipt-alias.json'
        try:
            alias.symlink_to(self.receipt_path)
        except OSError as exc:
            self.skipTest('host cannot construct the file-symlink control: ' + type(exc).__name__)
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'INSTALLATION_RECEIPT_PATH_ALIASED_OR_RELATIVE'):
            self.provision.command_stage_a_template(self.options(installation_receipt=str(alias)))
        self.receipt_path.unlink()
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'INSTALLATION_RECEIPT_CUSTODY_REFUSED'):
            self.select(self.grant(), execute=True)
        self.assertEqual(self.held_paths, set())

    def test_manifest_mismatch_refuses_before_loading_compatibility_owner(self):
        path = self.producer / self.provision.OWNER_NAME
        path.write_bytes(path.read_bytes() + b'\n# Changed source\n')
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'PRODUCER_MEMBER_CHANGED'):
            self.provision.validate_stage_a_compatibility_v1(self.producer, self.binary, self.record, claim=self.claim)
        self.provision.load_from_bytes.assert_not_called()

    def test_owner_selected_nonadjacent_profile_and_legacy_default(self):
        explicit = self.root / 'shared-product-home'
        explicit.mkdir()
        config = explicit / 'config.toml'
        config.write_bytes(b'model = "different-constructed-profile"\n')
        facts = self.facts(codex_home=str(explicit))
        self.assertEqual(facts['profile'], str(explicit))
        self.assertEqual(facts['profile_config'], self.provision.pin_of(config, config.read_bytes()))
        self.claim.safe_chain.assert_called_with(explicit)
        default = self.facts()
        self.assertEqual(default['profile'], str(self.profile))
        self.claim.safe_chain.assert_called_with(self.profile)
        template = self.provision.command_stage_a_template(self.options(codex_home=str(explicit)))['template']
        self.assertEqual(template['profile_config'], facts['profile_config'])
        self.assertEqual(template['profile'], str(explicit))

    def test_profile_relative_missing_and_unsafe_chain_refuse(self):
        for profile in ('relative-profile', str(self.root / 'absent')):
            with self.subTest(profile=profile):
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'PROFILE_ABSENT_OR_ALIASED'):
                    self.facts(codex_home=profile)
        self.assertFalse((self.root / 'absent').exists())
        self.claim.safe_chain.side_effect = RuntimeError('constructed owner safe-chain refusal')
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'PROFILE_UNSAFE_CHAIN'):
            self.facts(codex_home=str(self.profile))

    def test_profile_alias_refuses(self):
        alias = self.root / 'profile-alias'
        try:
            alias.symlink_to(self.profile, target_is_directory=True)
        except OSError as exc:
            self.skipTest('host cannot construct the directory-symlink control: ' + type(exc).__name__)
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'PROFILE_ABSENT_OR_ALIASED'):
            self.facts(codex_home=str(alias))
        self.claim.safe_chain.assert_not_called()

    def provider_selection(self):
        thread = '11111111-2222-3333-4444-555555555555'
        session_root = self.profile / 'sessions'
        session_root.mkdir(exist_ok=True)
        source = session_root / ('fixture-' + thread + '.jsonl')
        source.write_bytes(b'{}\n')
        return {'schema': 'implementaudit.codex-owned-stdio-provider-selection.v3',
                'profile_id': self.provision.WINDOW_PROFILE_V2, 'root_thread_id': thread,
                'root_agent_path': '/root', 'root_source': str(source), 'session_root': str(session_root),
                'cwd': str(self.target), 'codex_home': str(self.profile), 'cli_version': '0.175.0',
                'native_version': 'codex-cli 0.175.0', 'native_executable': dict(self.binary),
                'native_compatibility': copy.deepcopy(self.record),
                'runtime_helpers': {name: {} for name in ('bounded_native_reader.py', 'bounded_source_owner.py',
                                                          'bounded_file_custody.py')},
                'episode_owner': {'module_pin': {}, 'repository': str(self.target), 'controller': 'fixture'},
                'pending_owner': {'store': str(self.root / 'pending'), 'session_id': thread, 'owner_id': 'fixture'},
                'producer_capture_pin': {}, 'capture_producer_pin': {},
                'tool_evidence_contract': 'EXACT_ORIGINAL_CUSTOM_EXEC_AND_COLLABORATION_V1',
                'window_activation': {'thread_id': thread, 'host': {'name': 'codex', 'version': '0.175.0',
                                                                  'binary_sha256': self.binary['sha256']}},
                'rotation_input_owner': {'repo': str(self.target), 'controller': 'fixture', 'claim_id': 'fixture',
                    'run_root_identity': 'fixture', 'issuer': 'fixture', 'source_contract_sha256': 'a' * 64,
                    'owner_decision_locator': 'decision:fixture-only'}, 'producer_dependencies': {}}

    def test_provider_v3_uses_actual_cso_validation_and_retains_selected_record(self):
        selected = self.provider_selection()
        path = self.root / 'provider-selection.json'
        path.write_bytes(self.provision.canonical(selected))
        release = path.with_name('selected-stable-release.json')
        release.write_bytes(b'{"fixture":"release validation belongs to CLAIM controls"}\n')
        with mock.patch.object(self.provision, 'tokenizer_beside'):
            result = self.provision.command_select_owner(self.options(selection=str(path), execute=True))
        self.assertEqual(result['status'], 'SOURCE_OWNER_SELECTED')
        self.claim._verify_selected_release_v2.assert_called_once_with(selected, release.read_bytes())
        pin, template = self.provision.normalized(self.owner.read_bytes(), 'OWNED_STDIO_SELECTION_PIN')
        self.assertEqual(pin, self.provision.pin_of(path, path.read_bytes()))
        self.assertEqual(template, self.rows[self.provision.OWNER_NAME]['raw'])

    def test_provider_v3_rejects_unknown_acquisition_before_claim_receiving(self):
        selected = self.provider_selection()
        selected['native_compatibility']['acquisition'] = 'TRUST_CALLER_QUALIFIED_STATUS'
        path = self.root / 'provider-selection.json'
        path.write_bytes(self.provision.canonical(selected))
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'NATIVE_COMPATIBILITY_RECORD'):
            self.provision.command_select_owner(self.options(selection=str(path), execute=True))
        self.claim._verify_selected_release_v2.assert_not_called()
        self.assertEqual(self.owner.read_bytes(), self.rows[self.provision.OWNER_NAME]['raw'])

    def test_cli_exposes_explicit_inputs_without_running_a_host(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as stopped:
            self.provision.main(['stage-a-template', '--help'])
        self.assertEqual(stopped.exception.code, 0)
        for value in ('--installation-receipt', '--compatibility-record', '--codex-home',
                      'initial-v2', 'named-initial-v2'):
            self.assertIn(value, output.getvalue())
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stopped:
            self.provision.main(['stage-a-template', '--target', str(self.target),
                '--producer-root', str(self.producer), '--installation-receipt', str(self.receipt_path),
                '--compatibility-record', str(self.record_path)])
        self.assertEqual(stopped.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
