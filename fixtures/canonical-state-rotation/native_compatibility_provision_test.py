#!/usr/bin/env python3
"""Portable provisioner controls over constructed compatibility records.

The real provisioner and current pure CSO validator execute. Manifest source
rows are bound to the working source bytes in this fixture because final
composition owns the production pins. Controller, live identity and CLAIM
release receiving are explicit stand-ins; no native image, model, credentials,
installation, real grant or actual release qualification is exercised.
"""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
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


def seal_body(record):
    record['receiving']['record_body_sha256'] = sha(record_bytes(
        {key: value for key, value in record.items() if key != 'receiving'}))
    return record


def compatibility(binary):
    ref = {'locator': 'fixture:constructed-evidence-not-a-real-qualification', 'sha256': 'e' * 64}
    properties = ('protocol', 'configuration', 'startup', 'source_identity',
                  'turn_usage', 'quiescence', 'native_boundaries', 'tool_lifecycle')
    record = {
        'schema': 'implementaudit.codex-owned-stdio-compatibility.v1',
        'artifact': {'release': '0.175.0', 'platform': 'windows-x86_64',
                     'bytes': binary['bytes'], 'sha256': binary['sha256']},
        'origin': {'repository': 'openai/codex', 'tag': 'rust-v0.175.0',
                   'asset': 'codex-x86_64-pc-windows-msvc.exe',
                   'asset_sha256': binary['sha256'], 'evidence': [dict(ref)]},
        'interface': {'surface': 'DG18-OWNED-STDIO-SURFACE-V1', 'experimental': True,
                      'projection_sha256': 'a' * 64, 'fingerprint_sha256': 'b' * 64,
                      'evidence': [dict(ref)]},
        'observation': {'grammar_id': 'codex-app-server-0.174.0-windows-owned-stdio-v1',
                        'config_contract': 'DG18-OWNED-STDIO-CONFIG-V1',
                        'source_contract': 'DG18-OWNED-STDIO-SOURCE-V1'},
        'properties': {name: {'status': 'ESTABLISHED', 'basis': 'DIRECT', 'evidence': [dict(ref)],
                              'premises': ['constructed fixture only'], 'limits': []} for name in properties},
        'receiving': {'author': 'fixture-author', 'receiver': 'fixture-receiver',
                      'disposition': 'SUPPORTED', 'purposes': ['startup'], 'decision': dict(ref),
                      'record_body_sha256': '', 'limits': ['no real release or host qualification']},
        'authority_ceiling': 'NONE',
    }
    return seal_body(record)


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
        self.record = compatibility(self.binary)
        self.record_path = self.root / 'compatibility.json'
        self.record_path.write_bytes(record_bytes(self.record))
        self.identity = {'pid': 123, 'creation_filetime': 456, 'image': str(Path(sys.executable).resolve())}
        self.authorities = {'controller': 'c' * 40, 'pointer': 'p' * 40, 'marker': 'm' * 40}
        self.context = {'repo': self.target, 'controller': 'fixture-controller', 'claim_id': '1' * 32,
                        'run_root_identity': 'fixture-run', 'controller_oid': 'c' * 40}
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
            _window_entitlement_v2=mock.Mock(),
        )
        original_load = self.provision.load_from_bytes

        def fixture_load(name, path, raw):
            if path == self.claim_path:
                self.assertEqual(raw, self.claim_raw)
                return self.claim
            return original_load(name, path, raw)

        for patch in (
            mock.patch.object(self.provision, 'manifest_rows', return_value=self.rows),
            mock.patch.object(self.provision, 'target_claim', return_value=(self.claim_path, self.claim_raw)),
            mock.patch.object(self.provision, 'load_from_bytes', side_effect=fixture_load),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def options(self, **changes):
        value = dict(target=str(self.target), producer_root=str(self.producer), controller='fixture-controller',
                     binary=str(self.image), compatibility_record=str(self.record_path), codex_home=None,
                     owner_decision_locator='decision:fixture-only', operator='fixture-operator',
                     operation='fixture-op', expires_at_ms=2 ** 62, maximum_seconds=600,
                     model='fixture-model', model_provider='fixture-provider',
                     initialize_json='{"clientInfo":{"name":"fixture"},"capabilities":{"experimentalApi":true}}',
                     initial_schema=None, out=str(self.root / 'template.json'), execute=False)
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
                compatibility_record=None, target=str(self.root / 'absent'), execute=True))
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'NATIVE_COMPATIBILITY_RECORD_ABSENT'):
            self.provision.command_stage_a_template(self.options(compatibility_record=None,
                target=str(self.root / 'absent'), execute=True))
        self.assertFalse((self.root / 'template.json').exists())

    def test_duplicate_and_nonfinite_compatibility_json_refuse_at_acquisition(self):
        cases = [(b'{"schema":1,"schema":2}', 'DUPLICATE_JSON_FIELD'),
                 (b'{"artifact":{"bytes":1,"bytes":2}}', 'DUPLICATE_JSON_FIELD')]
        cases += [(b'{"number":' + number + b'}', 'NONFINITE_JSON_NUMBER')
                  for number in (b'NaN', b'Infinity', b'-Infinity', b'1e1000')]
        for wire, reason in cases:
            with self.subTest(wire=wire):
                self.record_path.write_bytes(wire)
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, reason):
                    self.provision.read_compatibility_record_v1(str(self.record_path))

    def test_compatibility_bound_is_canonical_ascii_and_inclusive(self):
        value = copy.deepcopy(self.record)
        value['receiving']['limits'] = ['x' * 4000] * 7 + ['x']
        remaining = 32768 - len(record_bytes(value))
        self.assertTrue(0 <= remaining < 4096)
        value['receiving']['limits'][-1] += 'x' * remaining
        self.assertEqual(len(record_bytes(value)), 32768)
        self.record_path.write_text(json.dumps(value, indent=2))  # Presentation may be larger than the canonical bound.
        received = self.provision.read_compatibility_record_v1(str(self.record_path))
        self.provision.validate_stage_a_compatibility_v1(self.producer, self.binary, received)
        value['receiving']['limits'][-1] += 'x'
        self.record_path.write_bytes(record_bytes(value))
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'NATIVE_COMPATIBILITY_BOUND'):
            self.provision.read_compatibility_record_v1(str(self.record_path))
        value['receiving']['limits'] = ['\u00e9' * 3000] * 2
        self.record_path.write_text(json.dumps(value, ensure_ascii=False))
        self.assertLess(self.record_path.stat().st_size, 32768)
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'NATIVE_COMPATIBILITY_BOUND'):
            self.provision.read_compatibility_record_v1(str(self.record_path))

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

    def test_unqualified_scope_and_changed_artifact_refuse_without_selection(self):
        cases = []
        for disposition in ('UNSUPPORTED', 'INDETERMINATE'):
            record = copy.deepcopy(self.record)
            record['receiving']['disposition'] = disposition
            cases.append((record, 'NATIVE_COMPATIBILITY_SCOPE_NOT_SUPPORTED'))
        record = copy.deepcopy(self.record)
        record['receiving']['purposes'] = ['health']
        cases.append((record, 'NATIVE_COMPATIBILITY_SCOPE_NOT_SUPPORTED'))
        record = copy.deepcopy(self.record)
        record['properties']['startup'].update(status='UNRESOLVED', basis='NONE', evidence=[], premises=[])
        cases.append((seal_body(record), 'NATIVE_COMPATIBILITY_REQUIRED_PROPERTY_UNESTABLISHED:startup'))
        record = copy.deepcopy(self.record)
        record['artifact']['sha256'] = '0' * 64
        record['origin']['asset_sha256'] = '0' * 64
        cases.append((seal_body(record), 'NATIVE_COMPATIBILITY_ARTIFACT'))
        record = copy.deepcopy(self.record)
        record['receiving']['record_body_sha256'] = '0' * 64
        cases.append((record, 'NATIVE_COMPATIBILITY_RECEIVING'))
        for record, reason in cases:
            with self.subTest(reason=reason, disposition=record['receiving']['disposition']):
                with self.assertRaisesRegex(self.provision.ProvisionRefusal, reason):
                    self.select(dict(self.grant(), native_compatibility=record), execute=True)
                self.assertEqual((self.producer / self.provision.RUNNER_NAME).read_bytes(),
                                 self.rows[self.provision.RUNNER_NAME]['raw'])

    def test_manifest_mismatch_refuses_before_loading_compatibility_owner(self):
        path = self.producer / self.provision.OWNER_NAME
        path.write_bytes(path.read_bytes() + b'\n# Changed source\n')
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'PRODUCER_MEMBER_CHANGED'):
            self.provision.validate_stage_a_compatibility_v1(self.producer, self.binary, self.record)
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

    def test_provider_v3_rejects_unqualified_record_before_claim_receiving(self):
        selected = self.provider_selection()
        selected['native_compatibility']['receiving']['purposes'] = ['health']
        path = self.root / 'provider-selection.json'
        path.write_bytes(self.provision.canonical(selected))
        with self.assertRaisesRegex(self.provision.ProvisionRefusal, 'NATIVE_COMPATIBILITY_SCOPE_NOT_SUPPORTED'):
            self.provision.command_select_owner(self.options(selection=str(path), execute=True))
        self.claim._verify_selected_release_v2.assert_not_called()
        self.assertEqual(self.owner.read_bytes(), self.rows[self.provision.OWNER_NAME]['raw'])

    def test_cli_exposes_explicit_inputs_without_running_a_host(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as stopped:
            self.provision.main(['stage-a-template', '--help'])
        self.assertEqual(stopped.exception.code, 0)
        for value in ('--compatibility-record', '--codex-home', 'initial-v2', 'named-initial-v2'):
            self.assertIn(value, output.getvalue())


if __name__ == '__main__':
    unittest.main()
