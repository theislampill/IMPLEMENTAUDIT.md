#!/usr/bin/env python3
"""Successor-grant release admission in the actual START launcher.

Constructed controls only: the CSO compatibility functions are stubs on a fake
source object, the official tag endpoint is a patched `_release_read`, and the
process factory raises before anything is created. No network, no Codex image,
no native process and no grant authority is exercised.
"""
import contextlib
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / 'source-peers/native-runtime/prospective-or/owned_stdio_or_start.py'
CSO_PATH = ROOT / 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py'
V3 = 'implementaudit.or-owned-stdio-stage-a.v3'
INITIAL_V2 = 'implementaudit.or-owned-stdio-stage-a.initial-v2'
NAMED_V2 = 'implementaudit.or-owned-stdio-stage-a.named-initial-v2'
GRAMMAR = 'codex-app-server-0.174.0-windows-owned-stdio-v1'
IMAGE = {'bytes': 123456, 'sha256': 'a' * 64}
RECORD = {'schema': 'implementaudit.codex-owned-stdio-compatibility.v1', 'constructed': True}
COMPAT_SHA = 'c' * 64
DESCRIPTOR = {'schema': 'implementaudit.codex-observation-selection.v1', 'grammar_id': GRAMMAR,
              'compatibility_sha256': COMPAT_SHA}
ASSET = 'codex-x86_64-pc-windows-msvc.exe'
CSO = None  # The actual prospective CSO, loaded once below.
PROPERTIES = ('protocol', 'configuration', 'startup', 'source_identity',
              'turn_usage', 'quiescence', 'native_boundaries', 'tool_lifecycle')


def canonical_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True, allow_nan=False).encode('ascii')).hexdigest()


def constructed_record(release='0.175.0', *, purposes=('startup', 'health', 'maintenance'), unresolved=()):
    """Same construction as native_compatibility_test.constructed_record: synthetic data only."""
    image = hashlib.sha256(('CONSTRUCTED-NO-NATIVE-IMAGE:' + release).encode()).hexdigest()
    evidence = {'locator': 'constructed-fixture:no-native-observation', 'sha256': 'b' * 64}
    value = {
        'schema': 'implementaudit.codex-owned-stdio-compatibility.v1',
        'artifact': {'release': release, 'platform': 'windows-x86_64', 'bytes': 123456, 'sha256': image},
        'origin': {'repository': 'openai/codex', 'tag': 'rust-v' + release, 'asset': ASSET,
                   'asset_sha256': image, 'evidence': [dict(evidence)]},
        'interface': {'surface': 'DG18-OWNED-STDIO-SURFACE-V1', 'experimental': True,
                      'projection_sha256': 'c' * 64, 'fingerprint_sha256': 'd' * 64, 'evidence': [dict(evidence)]},
        'observation': {'grammar_id': GRAMMAR, 'config_contract': 'DG18-OWNED-STDIO-CONFIG-V1',
                        'source_contract': 'DG18-OWNED-STDIO-SOURCE-V1'},
        'properties': {name: {'status': 'ESTABLISHED', 'basis': 'CARRYOVER', 'evidence': [dict(evidence)],
                              'premises': ['CONSTRUCTED premise only'], 'limits': ['No actual native evidence']}
                       for name in PROPERTIES},
        'receiving': {'author': 'fixture-author', 'receiver': 'fixture-receiver', 'disposition': 'SUPPORTED',
                      'purposes': list(purposes), 'decision': dict(evidence), 'record_body_sha256': '',
                      'limits': ['Constructed identities only']},
        'authority_ceiling': 'NONE'}
    for name in unresolved:
        value['properties'][name].update(status='UNRESOLVED', basis='NONE', evidence=[], premises=[])
    value['receiving']['record_body_sha256'] = canonical_digest({k: v for k, v in value.items() if k != 'receiving'})
    return value


def load():
    spec = importlib.util.spec_from_file_location('compat_start_%d' % id(object()), PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def release_body(release='0.175.0', image=IMAGE, **overrides):
    body = {'tag_name': 'rust-v' + release, 'draft': False, 'prerelease': False,
            'assets': [{'name': 'other.zip', 'digest': 'sha256:' + 'b' * 64, 'size': 1},
                       {'name': ASSET, 'digest': 'sha256:' + image['sha256'], 'size': image['bytes']}]}
    body.update(overrides)
    return body


_spec = importlib.util.spec_from_file_location('compat_start_real_cso', CSO_PATH)
CSO = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CSO)


class Held:
    def verify(self):
        return None

    def read(self):
        return b''

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class Spawned(Exception):
    pass


class Harness:
    """One constructed launch through open_owned_or_stage_a_v1 up to (never past) Popen."""

    def __init__(self, test, schema=V3, release='0.175.0', body=None, read_error=None,
                 resolver='ok', config=b'model = "constructed"\n', grammar='ok', real=False, home=None,
                 record=None):
        self.test, self.events, self.paths = test, [], []
        self.dir = Path(tempfile.mkdtemp()).resolve()
        test.addCleanup(shutil.rmtree, self.dir, True)
        self.repo, self.profile = self.dir / 'repo', self.dir / (home or 'profile')
        self.repo.mkdir()
        self.profile.mkdir(parents=True)
        (self.profile / 'config.toml').write_bytes(config)
        self.config = config
        owners = self.dir / 'owners'
        owners.mkdir()
        self.source_file = owners / 'compaction-source-owner-codex-app.py'
        self.real = real
        if real:  # The actual CSO pure functions with a constructed record bound to the held image pin.
            self.record = record if record is not None else constructed_record(release)
            image = {k: self.record['artifact'][k] for k in ('bytes', 'sha256')}
        else:
            self.record, image = RECORD, IMAGE
        self.image = image
        self.module = load()
        self.module.OR_STAGE_A_GRANT_PIN = {'path': 'constructed-grant', 'bytes': 0, 'sha256': '0' * 64}
        self.grant = {'schema': schema, 'operation': 'compat-op', 'expected_old': {'pointer': 'P'},
                      'binary': dict(image, path=str(self.dir / 'inert.exe')), 'profile': str(self.profile),
                      'profile_config': {'path': str(self.profile / 'config.toml')},
                      'runner_template': {'constructed': True},
                      'producer_pins': {k: {'path': str(owners / n)} for k, n in (
                          ('source_owner', 'compaction-source-owner-codex-app.py'),
                          ('helper', 'bounded_source_owner.py'), ('loop', 'owned_stdio_loop.py'),
                          ('claim', 'claim-run-rotation.py'))},
                      'initialize': {'capabilities': {'experimentalApi': True}},
                      'thread_start': {'experimentalRawEvents': True},
                      'expires_at_ms': 2 ** 62, 'maximum_seconds': 60}
        if schema != 'implementaudit.or-owned-stdio-stage-a.v2':
            self.grant['native_compatibility'] = copy.deepcopy(self.record)
        self.release, self.body, self.read_error = release, body, read_error
        self.attempt = self.profile / '.or-stage-a-start-compat-op'
        self.source = types.SimpleNamespace(__file__=str(self.source_file), OWNED_STDIO_OBSERVATION_0174=GRAMMAR,
                                            own_live_stdio_process_v1=mock.Mock(name='factory'))
        if resolver is not None:
            self.source.require_owned_stdio_release_v1 = self.resolve if resolver == 'ok' else resolver
        if grammar is not None:
            self.source.owned_stdio_observation_grammar_v1 = (
                (lambda profile: GRAMMAR) if grammar == 'ok' else grammar)
        self.source.owned_stdio_observation_profile_v1 = mock.Mock(name='historical_selector', return_value=None)
        if real:
            self.source = types.SimpleNamespace(**{k: getattr(CSO, k) for k in (
                'require_owned_stdio_release_v1', 'owned_stdio_observation_grammar_v1',
                'owned_stdio_observation_profile_v1', 'OWNED_STDIO_OBSERVATION_0174')})
            self.source.__file__ = str(self.source_file)
            self.source.own_live_stdio_process_v1 = mock.Mock(name='factory')
        self.owner = types.SimpleNamespace(__file__=str(owners / 'claim-run-rotation.py'), decode_json=json.loads, safe_chain=lambda path: None,
                                           canonical=lambda v: json.dumps(v, sort_keys=True).encode(),
                                           managed=lambda context: {'pointer': 'P'},
                                           PinnedFile=lambda path, max_bytes: Held())
        self.popen_calls = []

    def resolve(self, binary, compatibility, *, purpose='startup'):
        self.events.append(('resolve', purpose, self.attempt.exists()))
        self.test.assertEqual(binary, self.grant['binary'])
        self.test.assertEqual(compatibility, RECORD)
        return {'cli_version': self.release, 'compatibility_sha256': COMPAT_SHA,
                'observation_profile': dict(DESCRIPTOR), 'config_contract': 'DG18-OWNED-STDIO-CONFIG-V1'}

    def held_pin(self, owner, stack, pin, maximum, *, image=False):
        if pin is self.module.OR_STAGE_A_GRANT_PIN:
            return Held(), json.dumps(self.grant).encode()
        if pin == self.grant['profile_config']:
            return Held(), self.config
        return Held(), None

    def release_read(self, host, path, end):
        self.paths.append((host, path))
        self.events.append(('release', path, self.attempt.exists()))
        if self.read_error is not None:
            raise self.read_error
        body = release_body(self.release, image=self.image) if self.body is None else self.body
        return copy.deepcopy(body), 'd' * 64

    def popen(self, argv, **options):
        self.events.append(('spawn', self.attempt.exists()))
        self.popen_calls.append(argv)
        raise Spawned('constructed: no process is created')

    def run(self):
        m = self.module
        with contextlib.ExitStack() as stack:
            stack.enter_context(mock.patch.object(m, '_held_pin', side_effect=self.held_pin))
            stack.enter_context(mock.patch.object(m, '_validate_scope', return_value=None))
            stack.enter_context(mock.patch.object(m, '_runner_template', return_value={'constructed': True}))
            stack.enter_context(mock.patch.object(m, '_release_read', side_effect=self.release_read))
            stack.enter_context(mock.patch.object(m, '_check_initial', return_value=None))
            stack.enter_context(mock.patch.object(m, 'subprocess', types.SimpleNamespace(
                Popen=self.popen, PIPE=-1, DEVNULL=-3, CREATE_NO_WINDOW=0)))
            stack.enter_context(mock.patch.object(m, 'os', types.SimpleNamespace(
                name='nt', environ={}, getpid=os.getpid, fsync=os.fsync)))
            with m.open_owned_or_stage_a_v1(self.owner, self.source, {'repo': self.repo}, emit=lambda x: None):
                raise AssertionError('constructed launch must not yield')

    def receipt(self):
        raw = self.attempt.read_bytes()
        head, _, body = raw.partition(b'\n')
        return head.decode(), json.loads(body)


class SuccessorLaunch(unittest.TestCase):
    def refused(self, harness, reason):
        with self.assertRaisesRegex(ValueError, reason):
            harness.run()
        self.assertEqual(harness.popen_calls, [])
        self.assertFalse(harness.attempt.exists())
        harness.source.own_live_stdio_process_v1.assert_not_called()

    def test_resolver_runs_before_receipt_and_spawn_and_receipt_binds_compatibility(self):
        for schema in (V3, INITIAL_V2, NAMED_V2):
            with self.subTest(schema=schema):
                h = Harness(self, schema=schema)
                with self.assertRaises(Spawned):
                    h.run()
                kinds = [e[0] for e in h.events]
                self.assertEqual(kinds, ['resolve', 'release', 'spawn'])
                self.assertEqual(h.events[0], ('resolve', 'startup', False))
                self.assertFalse(h.events[1][2])
                self.assertEqual(h.events[2], ('spawn', True))
                operation, receipt = h.receipt()
                self.assertEqual(operation, 'compat-op')
                self.assertEqual(receipt['compatibility_sha256'], COMPAT_SHA)
                self.assertEqual(receipt['cli_version'], '0.175.0')
                self.assertEqual(receipt['release'], '0.175.0')
                self.assertEqual(receipt['tag'], 'rust-v0.175.0')
                self.assertEqual(receipt['github_sha256'], 'd' * 64)
                self.assertEqual(receipt['image_sha256'], IMAGE['sha256'])
                self.assertNotIn('stable', receipt)
                h.source.owned_stdio_observation_profile_v1.assert_not_called()

    def test_descriptor_passes_through_existing_observation_profile_argument(self):
        h = Harness(self)
        captured = []
        def popen(argv, **options):
            process = types.SimpleNamespace(stdin=None, stdout=None, pid=0, poll=lambda: 0,
                                            kill=lambda: None, wait=lambda timeout=None: 0)
            return process
        def factory(process, pins, *, emit, observation_profile=None):
            captured.append(observation_profile)
            raise Spawned('constructed factory stop')
        h.popen = popen
        h.source.own_live_stdio_process_v1 = factory
        with self.assertRaises(Spawned):
            h.run()
        self.assertEqual(captured, [DESCRIPTOR])

    def test_resolver_refusal_is_pre_spawn_without_receipt_or_network(self):
        def reject(binary, compatibility, *, purpose='startup'):
            raise ValueError('COMPATIBILITY_UNSUPPORTED_CONSTRUCTED')
        h = Harness(self, resolver=reject)
        self.refused(h, 'COMPATIBILITY_UNSUPPORTED_CONSTRUCTED')
        self.assertEqual(h.paths, [])

    def test_missing_resolver_on_source_module_refuses(self):
        h = Harness(self, resolver=None)
        self.refused(h, 'OR_STAGE_A_COMPATIBILITY_OWNER_ABSENT')
        self.assertEqual(h.paths, [])
        h.source.owned_stdio_observation_profile_v1.assert_not_called()

    def test_missing_grammar_owner_or_unknown_descriptor_refuses(self):
        self.refused(Harness(self, grammar=None), 'OR_STAGE_A_COMPATIBILITY_OWNER_ABSENT')
        def unknown(profile):
            raise ValueError('UNKNOWN_OBSERVATION_DESCRIPTOR_CONSTRUCTED')
        self.refused(Harness(self, grammar=unknown), 'UNKNOWN_OBSERVATION_DESCRIPTOR_CONSTRUCTED')
        self.refused(Harness(self, grammar=lambda profile: None), 'OR_STAGE_A_COMPATIBILITY_RESULT')

    def test_malformed_resolver_results_refuse(self):
        good = {'cli_version': '0.175.0', 'compatibility_sha256': COMPAT_SHA,
                'observation_profile': dict(DESCRIPTOR), 'config_contract': 'DG18-OWNED-STDIO-CONFIG-V1'}
        bad = [None, dict(good, extra=1), dict(good, config_contract='OTHER'),
               dict(good, cli_version='0.175.0-alpha'), dict(good, cli_version='latest'),
               dict(good, cli_version='0.175.0/../latest'), dict(good, compatibility_sha256='C' * 64),
               dict(good, observation_profile=GRAMMAR),
               dict(good, observation_profile=dict(DESCRIPTOR, compatibility_sha256='e' * 64)),
               dict(good, observation_profile=dict(DESCRIPTOR, extra=1))]
        for value in bad:
            with self.subTest(value=value):
                h = Harness(self, resolver=lambda binary, compatibility, purpose='startup', value=value: value)
                self.refused(h, 'OR_STAGE_A_COMPATIBILITY_RESULT')
                self.assertEqual(h.paths, [])

    def test_tag_bound_verification_refusals_are_pre_spawn(self):
        cases = {
            'digest': (release_body(assets=[{'name': ASSET, 'digest': 'sha256:' + 'f' * 64,
                                             'size': IMAGE['bytes']}]), 'OR_STAGE_A_CLI_IDENTITY'),
            'size': (release_body(assets=[{'name': ASSET, 'digest': 'sha256:' + IMAGE['sha256'],
                                           'size': IMAGE['bytes'] + 1}]), 'OR_STAGE_A_CLI_IDENTITY'),
            'absent': (release_body(assets=[]), 'OR_STAGE_A_CLI_IDENTITY'),
            'duplicate': (release_body(assets=[{'name': ASSET, 'digest': 'sha256:' + IMAGE['sha256'],
                                                'size': IMAGE['bytes']}] * 2), 'OR_STAGE_A_CLI_IDENTITY'),
            'prerelease': (release_body(prerelease=True), 'OR_STAGE_A_TAGGED_RELEASE_NOT_STABLE'),
            'draft': (release_body(draft=True), 'OR_STAGE_A_TAGGED_RELEASE_NOT_STABLE'),
            'other-tag': (release_body(tag_name='rust-v0.176.0'), 'OR_STAGE_A_TAGGED_RELEASE_NOT_STABLE'),
            'shape': ([], 'OR_STAGE_A_TAGGED_RELEASE_NOT_STABLE'),
        }
        for name, (body, reason) in cases.items():
            with self.subTest(case=name):
                h = Harness(self, body=body)
                self.refused(h, reason)
                self.assertEqual(h.paths, [('api.github.com', '/repos/openai/codex/releases/tags/rust-v0.175.0')])

    def test_unreachable_or_unavailable_endpoint_is_truthful_pre_spawn_refusal(self):
        import http.client
        for error, reason in ((OSError('constructed unreachable'), 'OR_STAGE_A_TAGGED_RELEASE_UNREACHABLE'),
                              (http.client.RemoteDisconnected('x'), 'OR_STAGE_A_TAGGED_RELEASE_UNREACHABLE'),
                              (TimeoutError('t'), 'OR_STAGE_A_TAGGED_RELEASE_UNREACHABLE'),
                              (ValueError('OR_STAGE_A_RELEASE_UNAVAILABLE'), 'OR_STAGE_A_RELEASE_UNAVAILABLE')):
            with self.subTest(error=error):
                self.refused(Harness(self, read_error=error), reason)

    def test_successor_path_never_requests_latest(self):
        h = Harness(self, real=True)
        self.assertFalse(hasattr(h.module, '_current_release'))
        with self.assertRaises(Spawned):
            h.run()
        self.assertEqual(h.paths, [('api.github.com', '/repos/openai/codex/releases/tags/rust-v0.175.0')])
        self.assertFalse(any('latest' in path or host != 'api.github.com' for host, path in h.paths))

    def test_config_predicates_apply_to_every_successor_descriptor(self):
        for raw in (b'mcp_servers={server={command="command"}}', b'[hooks.SessionStart]\ncommand="c"',
                    b'notify=["command"]', b'[features]\napps=true', b'\xff'):
            with self.subTest(raw=raw):
                h = Harness(self, config=raw)
                self.refused(h, 'OBSERVATION_0174_')
                self.assertEqual(h.paths, [])

    def test_existing_attempt_refuses_before_resolution(self):
        h = Harness(self)
        h.attempt.write_bytes(b'prior\n')
        with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_ALREADY_ATTEMPTED'):
            h.run()
        self.assertEqual(h.events, [])
        self.assertEqual(h.attempt.read_bytes(), b'prior\n')

    def test_historical_schemas_refuse_before_attempt_spawn_or_network(self):
        for schema in ('implementaudit.or-owned-stdio-stage-a.v2', 'implementaudit.or-owned-stdio-stage-a.initial-v1',
                       'implementaudit.or-owned-stdio-stage-a.named-initial-v1'):
            with self.subTest(schema=schema):
                h = Harness(self, schema=schema)
                self.refused(h, 'OR_STAGE_A_COMPATIBILITY_REQUIRED')
                self.assertEqual(h.events, [])
                h.source.owned_stdio_observation_profile_v1.assert_not_called()


class RealCsoLaunch(unittest.TestCase):
    """The actual CSO pure admission with constructed records; network and process remain seams."""

    def refused(self, harness, reason):
        SuccessorLaunch.refused(self, harness, reason)

    def test_supported_record_reaches_spawn_with_canonical_digest_and_descriptor(self):
        for schema in (V3, INITIAL_V2, NAMED_V2):
            with self.subTest(schema=schema):
                h = Harness(self, schema=schema, real=True, release='14.27.9')
                with self.assertRaises(Spawned):
                    h.run()
                expected = canonical_digest(h.record)
                _, receipt = h.receipt()
                self.assertEqual(receipt['compatibility_sha256'], expected)
                self.assertEqual((receipt['cli_version'], receipt['tag']), ('14.27.9', 'rust-v14.27.9'))
                self.assertEqual(receipt['image_sha256'], h.record['artifact']['sha256'])
                self.assertEqual(h.paths, [('api.github.com', '/repos/openai/codex/releases/tags/rust-v14.27.9')])

    def test_real_descriptor_reaches_factory(self):
        h = Harness(self, real=True)
        captured = []
        h.popen = lambda argv, **options: types.SimpleNamespace(stdin=None, stdout=None, pid=0, poll=lambda: 0,
                                                                kill=lambda: None, wait=lambda timeout=None: 0)
        def factory(process, pins, *, emit, observation_profile=None):
            captured.append(observation_profile)
            raise Spawned('constructed factory stop')
        h.source.own_live_stdio_process_v1 = factory
        with self.assertRaises(Spawned):
            h.run()
        self.assertEqual(captured, [{'schema': 'implementaudit.codex-observation-selection.v1',
                                     'grammar_id': GRAMMAR, 'compatibility_sha256': canonical_digest(h.record)}])

    def test_unsupported_scope_or_evidence_refuses_pre_spawn(self):
        cases = [(constructed_record(purposes=('health', 'maintenance')), 'NATIVE_COMPATIBILITY_SCOPE_NOT_SUPPORTED'),
                 (constructed_record(unresolved=('source_identity',)), 'UNESTABLISHED:source_identity')]
        indeterminate = constructed_record()
        indeterminate['receiving']['disposition'] = 'INDETERMINATE'
        cases.append((indeterminate, 'NATIVE_COMPATIBILITY_SCOPE_NOT_SUPPORTED'))
        tampered = constructed_record()
        tampered['interface']['projection_sha256'] = 'e' * 64  # Body digest no longer matches.
        cases.append((tampered, 'NATIVE_COMPATIBILITY_RECEIVING'))
        nonfinite = constructed_record()
        nonfinite['properties']['protocol']['limits'] = [float('nan')]
        cases.append((nonfinite, 'NATIVE_COMPATIBILITY_JSON'))
        for value, reason in cases:
            with self.subTest(reason=reason):
                h = Harness(self, real=True, record=value)
                self.refused(h, reason)
                self.assertEqual(h.paths, [])

    def test_record_for_another_image_refuses(self):
        h = Harness(self, real=True)
        h.grant['binary']['sha256'] = 'f' * 64
        self.refused(h, 'NATIVE_COMPATIBILITY_ARTIFACT')
        self.assertEqual(h.paths, [])

    def test_startup_only_record_admits_startup(self):
        h = Harness(self, real=True, record=constructed_record(purposes=('startup',),
                                                                unresolved=('turn_usage', 'quiescence')))
        with self.assertRaises(Spawned):
            h.run()


class ExplicitHome(unittest.TestCase):
    def refused(self, harness, reason):
        SuccessorLaunch.refused(self, harness, reason)

    def test_non_sibling_existing_home_is_accepted(self):
        h = Harness(self, real=True, home='owner-selected/codex-home')
        self.assertNotEqual(h.profile.parent, h.repo.parent)
        captured = []
        def popen(argv, **options):
            captured.append(options['env']['CODEX_HOME'])
            raise Spawned('constructed')
        h.popen = popen
        with self.assertRaises(Spawned):
            h.run()
        self.assertEqual(captured, [str(h.profile)])
        self.assertTrue(h.attempt.exists())

    def test_aliased_or_missing_home_refuses(self):
        h = Harness(self, real=True, home='owner-selected/codex-home')
        h.grant['profile'] = str(h.profile.parent / '..' / 'owner-selected' / 'codex-home')
        h.grant['profile_config']['path'] = str(Path(h.grant['profile']) / 'config.toml')
        self.refused(h, 'OR_STAGE_A_PROFILE_ALIAS')
        h = Harness(self, real=True)
        h.grant['profile'] = 'relative-home'
        self.refused(h, 'OR_STAGE_A_PROFILE_ALIAS')
        h = Harness(self, real=True)
        h.grant['profile'] = str(h.dir / 'absent-home')
        with self.assertRaises(OSError):
            h.run()
        self.assertEqual(h.popen_calls, [])

    def test_home_must_pass_safe_chain_and_config_location(self):
        h = Harness(self, real=True, home='owner-selected/codex-home')
        def unsafe(path):
            raise ValueError('CONSTRUCTED_UNSAFE_CHAIN')
        h.owner.safe_chain = unsafe
        self.refused(h, 'CONSTRUCTED_UNSAFE_CHAIN')
        h = Harness(self, real=True, home='owner-selected/codex-home')
        h.grant['profile_config']['path'] = str(h.dir / 'config.toml')
        self.refused(h, 'OR_STAGE_A_CONFIG_LOCATION')

    def test_reused_home_with_colliding_marker_refuses_and_keeps_marker(self):
        h = Harness(self, real=True, home='owner-selected/codex-home')
        with self.assertRaises(Spawned):
            h.run()
        first = h.attempt.read_bytes()
        again = Harness(self, real=True)
        again.profile, again.attempt = h.profile, h.attempt
        again.grant['profile'] = str(h.profile)
        again.grant['profile_config']['path'] = str(h.profile / 'config.toml')
        with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_ALREADY_ATTEMPTED'):
            again.run()
        self.assertEqual(again.popen_calls, [])
        self.assertEqual(h.attempt.read_bytes(), first)


class SuccessorScope(unittest.TestCase):
    def setUp(self):
        self.module = load()
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.repo = self.dir / 'repo'
        self.context = {'repo': self.repo, 'controller': 'c', 'claim_id': '1' * 32, 'run_root_identity': 'r'}
        self.owner = types.SimpleNamespace(
            native_process_identity_v1=lambda pid: {'pid': 'constructed'},
            git=lambda repo, *args: (b'c' * 40 if args[-1] == 'HEAD' else b't' * 40) + b'\n',
            require_current_generation_join_v1=lambda ctx: {'receipt_token': 'tok', 'pointer_oid': 'P',
                                                            'marker_oid': 'M'},
            managed=lambda ctx: {'pointer': 'P', 'marker': 'M'})

    def grant(self, schema=V3):
        value = {'schema': schema, 'operation': 'op-1',
                 'effect': ('ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION' if 'named' in schema
                            else 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION'),
                 'owner_decision_locator': 'sha256:' + '0' * 64, 'operator': 'o',
                 'runner_process': {'pid': 'constructed'}, 'runner_template': {}, 'candidate': 'c' * 40,
                 'tree': 't' * 40, 'expected_old': {'pointer': 'P', 'marker': 'M'}, 'receipt_token': 'tok',
                 'binary': {}, 'profile': 'p', 'profile_config': {}, 'producer_pins': {},
                 'initialize': {'clientInfo': {'name': 'x'}, 'capabilities': {'experimentalApi': True}},
                 'thread_start': {'cwd': str(self.repo), 'model': 'm', 'modelProvider': 'openai',
                                  'sandbox': 'read-only', 'approvalPolicy': 'never',
                                  'experimentalRawEvents': True},
                 'expires_at_ms': 1, 'maximum_seconds': 60,
                 'subject': dict(controller='c', claim_id='1' * 32, run_root_identity='r', repository=str(self.repo))}
        if 'initial' in schema:
            value['initial_guard_sha256'] = '1' * 64
        if schema in (V3, INITIAL_V2, NAMED_V2):
            value['native_compatibility'] = copy.deepcopy(RECORD)
        return value

    def validate(self, grant):
        with mock.patch.object(self.module, '_check_initial', return_value=None) as initial:
            self.module._validate_scope(self.owner, self.context, grant)
        return initial

    def test_successor_schemas_accepted_with_exactly_one_added_field(self):
        for schema in (V3, INITIAL_V2, NAMED_V2):
            with self.subTest(schema=schema):
                initial = self.validate(self.grant(schema))
                self.assertEqual(initial.called, schema != V3)
                missing = self.grant(schema)
                del missing['native_compatibility']
                with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_GRANT_SCOPE'):
                    self.validate(missing)
                extra = dict(self.grant(schema), other=1)
                with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_GRANT_SCOPE'):
                    self.validate(extra)

    def test_successor_effect_is_bound_to_named_or_unnamed_schema(self):
        for schema, effect in ((V3, 'ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION'),
                               (NAMED_V2, 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION')):
            with self.subTest(schema=schema), self.assertRaisesRegex(ValueError, 'OR_STAGE_A_GRANT_SCOPE'):
                self.validate(dict(self.grant(schema), effect=effect))

    def test_historical_schemas_keep_historical_population(self):
        for schema in ('implementaudit.or-owned-stdio-stage-a.v2',
                       'implementaudit.or-owned-stdio-stage-a.initial-v1',
                       'implementaudit.or-owned-stdio-stage-a.named-initial-v1'):
            with self.subTest(schema=schema):
                historical = self.grant(schema)
                historical['initialize'] = {}  # Historical reading: no new initialize requirement.
                self.validate(historical)
                with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_GRANT_SCOPE'):
                    self.validate(dict(historical, native_compatibility=copy.deepcopy(RECORD)))
        for schema in ('implementaudit.or-owned-stdio-stage-a.v4', ['list'], None):
            with self.subTest(schema=schema), self.assertRaisesRegex(ValueError, 'OR_STAGE_A_GRANT_SCOPE'):
                self.validate(dict(self.grant(), schema=schema))

    def test_successor_initialize_must_opt_in_and_not_opt_out(self):
        bad = [{}, {'capabilities': {}}, {'capabilities': {'experimentalApi': False}},
               {'capabilities': {'experimentalApi': 'true'}}, {'capabilities': None},
               {'capabilities': {'experimentalApi': True, 'optOutNotificationMethods': ['item/completed']}},
               {'capabilities': {'experimentalApi': True, 'optOutNotificationMethods': 'all'}}]
        for initialize in bad:
            with self.subTest(initialize=initialize), self.assertRaisesRegex(ValueError, 'OR_STAGE_A_RPC_SCOPE'):
                self.validate(dict(self.grant(), initialize=initialize))
        self.validate(dict(self.grant(), initialize={'capabilities': {'experimentalApi': True,
                                                                     'optOutNotificationMethods': []}}))

    def test_successor_thread_start_scope_is_preserved(self):
        for key, value in (('sandbox', 'workspace-write'), ('approvalPolicy', 'on-request'),
                           ('experimentalRawEvents', False)):
            grant = self.grant()
            grant['thread_start'][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'OR_STAGE_A_RPC_SCOPE'):
                self.validate(grant)


if __name__ == '__main__':
    unittest.main()
