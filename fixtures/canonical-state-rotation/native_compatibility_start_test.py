#!/usr/bin/env python3
"""v2 direct runtime admission in the actual START launcher.

Constructed controls only. The actual prospective CSO pure functions, the actual owned stdio loop and strict ledger
run against the offline stub app-server (native_health_entry_stub_app_server.py) through a Popen seam that maps the
held image's two argv forms to the stub; the held "image" is an inert temporary file that is never executed. File
custody is a portable stand-in that reads actual bytes. No network, no Codex binary, no model, no grant authority and
no native qualification is exercised.
"""
import base64
import contextlib
import copy
import hashlib
import http.client
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import types
import unittest
import urllib.request
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / 'source-peers/native-runtime/prospective-or/owned_stdio_or_start.py'
CSO_PATH = ROOT / 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py'
LOOP_PATH = ROOT / 'source-peers/native-runtime/prospective-or/owned_stdio_loop.py'
STUB = Path(__file__).resolve().with_name('native_health_entry_stub_app_server.py')
V3 = 'implementaudit.or-owned-stdio-stage-a.v3'
INITIAL_V2 = 'implementaudit.or-owned-stdio-stage-a.initial-v2'
NAMED_V2 = 'implementaudit.or-owned-stdio-stage-a.named-initial-v2'
NAMED_V3 = 'implementaudit.or-owned-stdio-stage-a.named-v3'  # Managed route, named; successor-only.
NAMED_EFFECT = 'ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION'
HISTORICAL = ('implementaudit.or-owned-stdio-stage-a.v2', 'implementaudit.or-owned-stdio-stage-a.initial-v1',
              'implementaudit.or-owned-stdio-stage-a.named-initial-v1')
GRAMMAR = 'codex-app-server-0.174.0-windows-owned-stdio-v1'
THREAD = '0193a8d0-0000-7000-8000-00000000c0de'  # The stub's thread identity.
RECORD = {'schema': 'implementaudit.codex-owned-stdio-compatibility.v2', 'constructed': True}
COMPAT_SHA = 'c' * 64
DESCRIPTOR = {'schema': 'implementaudit.codex-observation-selection.v1', 'grammar_id': GRAMMAR,
              'compatibility_sha256': COMPAT_SHA}
ROOT_OVERRIDES = ['--disable', 'hooks', '--disable', 'plugins', '--disable', 'apps', '-c', 'notify=[]']
PRECHECK_ARGS = ROOT_OVERRIDES + ['app-server', '--strict-config', '--print-startup-config']
SERVER_ARGS = ROOT_OVERRIDES + ['app-server', '--strict-config', '--listen', 'stdio://']
WINDOWS = os.name == 'nt'


def load(path, name):
    spec = importlib.util.spec_from_file_location('%s_%d' % (name, id(object())), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CSO = load(CSO_PATH, 'compat_start_real_cso')
LOOP = load(LOOP_PATH, 'compat_start_real_loop')


def canonical_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True, allow_nan=False).encode('ascii')).hexdigest()


def receipt_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii')


def installation_receipt(artifact):
    """As Pro's provision fixture constructs it: synthetic provenance data, never actual installation evidence."""
    return {'schema': 'implementaudit.codex-vendor-installation-receipt.v1', 'artifact': dict(artifact),
            'method': 'OPENAI_VENDOR_MANAGED_INSTALLATION',
            'evidence': [{'locator': 'fixture:constructed-installation-not-actual-provenance', 'sha256': 'e' * 64}],
            'authority_ceiling': 'NONE'}


class FixturePinnedFile:
    """Portable handle-lifetime stand-in for CLAIM's PinnedFile; Windows sharing/exclusion is not qualified here."""
    active = None

    def __init__(self, path, *, max_bytes):
        self.path, self.max_bytes = Path(path), max_bytes

    def __enter__(self):
        self.fd = os.open(self.path, os.O_RDONLY | getattr(os, 'O_BINARY', 0))
        if self.active is not None:
            self.active.append(self.path)
        return self

    def verify(self):
        return None

    def read(self):
        os.lseek(self.fd, 0, os.SEEK_SET)
        raw = os.read(self.fd, self.max_bytes + 1)
        if len(raw) > self.max_bytes:
            raise ValueError('fixture bounded read exceeded')
        return raw

    def __exit__(self, *exc):
        os.close(self.fd)
        return False


def held_sha256(held):
    os.lseek(held.fd, 0, os.SEEK_SET)
    digest = hashlib.sha256()
    while chunk := os.read(held.fd, 1 << 20):
        digest.update(chunk)
    return digest.hexdigest()


class Spawned(Exception):
    pass


class Harness:
    """One constructed launch through open_owned_or_stage_a_v1 with actual files, CSO, loop and stub child."""

    def __init__(self, test, schema=V3, release='0.175.0', mode='normal', precheck='normal', real=True,
                 config=b'model = "constructed"\n', home=None, materialize='eager'):
        self.test, self.schema, self.mode, self.precheck = test, schema, mode, precheck
        self.dir = Path(tempfile.mkdtemp(prefix='compat-start-')).resolve()
        test.addCleanup(self.cleanup)
        self.repo, self.profile, self.side = self.dir / 'repo', self.dir / (home or 'profile'), self.dir / 'side'
        for path in (self.repo, self.profile / 'sessions', self.side):
            path.mkdir(parents=True)
        (self.profile / 'config.toml').write_bytes(config)
        self.config = config
        self.rollout = self.profile / 'sessions' / ('rollout-stub-' + THREAD + '.jsonl')
        if materialize == 'eager':
            self.rollout.write_bytes(b'')
        else:  # The stub reports the path at thread/start without a file (Codex 0.175.0 defers creation).
            (self.side / 'rollout-materialize').write_text(materialize)
        self.chained = []
        owners = self.dir / 'owners'
        owners.mkdir()
        self.image_path = self.dir / 'inert-image.exe'
        self.image_path.write_bytes(b'INERT CONSTRUCTED IMAGE; NEVER EXECUTED\n' + release.encode())
        raw = self.image_path.read_bytes()
        self.image = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        self.artifact = dict(self.image, release=release, platform='windows-x86_64')
        self.receipt_path = self.dir / 'installation-receipt.json'
        self.write_receipt(installation_receipt(self.artifact))
        self.record = CSO.owned_stdio_runtime_selection_v2(self.artifact, self.receipt_pin)
        self.module = load(PATH, 'compat_start')
        self.grant_path = self.dir / 'grant.json'
        pins = {}
        for key, name in (('source_owner', 'compaction-source-owner-codex-app.py'), ('helper', 'bounded_source_owner.py'),
                          ('loop', 'owned_stdio_loop.py'), ('claim', 'claim-run-rotation.py')):
            (owners / name).write_bytes(b'# constructed peer ' + name.encode() + b'\n')
            pins[key] = self.pin(owners / name)
        self.grant = {'schema': schema, 'operation': 'compat-op', 'expected_old': {'pointer': 'P'},
                      'binary': dict(self.image, path=str(self.image_path)), 'profile': str(self.profile),
                      'profile_config': self.pin(self.profile / 'config.toml'),
                      'runner_template': {'constructed': True}, 'producer_pins': pins,
                      'initialize': {'clientInfo': {'name': 'compat-start', 'version': '0'},
                                     'capabilities': {'experimentalApi': True}},
                      'thread_start': {'cwd': str(self.repo), 'model': 'stub-model', 'modelProvider': 'openai',
                                       'sandbox': 'read-only', 'approvalPolicy': 'never',
                                       'experimentalRawEvents': True},
                      'expires_at_ms': 2 ** 62, 'maximum_seconds': 60}
        if schema not in HISTORICAL:
            self.grant['native_compatibility'] = copy.deepcopy(self.record)
        self.attempt = self.profile / '.or-stage-a-start-compat-op'
        self.sidecar = self.profile / '.or-stage-a-admission-compat-op.json'
        self.popen_calls, self.children, self.sent, self.events = [], [], [], []
        self.factory_calls = []
        source = {name: getattr(CSO, name) for name in (
            'require_owned_stdio_release_v1', 'owned_stdio_observation_grammar_v1', 'owned_stdio_observation_profile_v1',
            'require_owned_stdio_installation_receipt_v1', 'owned_stdio_startup_requirements_v2',
            'owned_stdio_runtime_configuration_v2', 'OWNED_STDIO_OBSERVATION_0174')}
        self.source = types.SimpleNamespace(__file__=str(owners / 'compaction-source-owner-codex-app.py'),
                                            own_live_stdio_process_v1=self.factory, **source)
        if not real:  # A constructed resolver result; the other CSO functions remain the actual ones.
            self.source.require_owned_stdio_release_v1 = self.resolve
        self.held = []
        self.context, self.guard, self.after_select, self.guard_children = {'repo': self.repo}, False, None, []
        holder = type('Held', (FixturePinnedFile,), {'active': self.held})
        self.owner = types.SimpleNamespace(
            __file__=str(owners / 'claim-run-rotation.py'), decode_json=json.loads, safe_chain=self.chained.append,
            canonical=lambda v: json.dumps(v, sort_keys=True, separators=(',', ':')).encode(),
            managed=lambda context: {'pointer': 'P'}, PinnedFile=holder, native_held_image_sha256_v1=held_sha256)

    def write_receipt(self, value=None, raw=None):
        raw = receipt_bytes(value) if raw is None else raw
        self.receipt_path.write_bytes(raw)
        self.receipt_pin = {'path': str(self.receipt_path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

    @staticmethod
    def pin(path):
        raw = Path(path).read_bytes()
        return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

    def resolve(self, binary, compatibility, *, purpose='startup'):
        self.events.append(('resolve', purpose, self.attempt.exists()))
        return {'cli_version': self.artifact['release'], 'compatibility_sha256': COMPAT_SHA,
                'observation_profile': dict(DESCRIPTOR), 'config_contract': 'DG18-OWNED-STDIO-CONFIG-V2'}

    def factory(self, process, pins, *, emit, observation_profile=None):
        """Producer stand-in around the ACTUAL loop and strict ledger on the actual stub child."""
        self.factory_calls.append(observation_profile)
        loop = LOOP.OwnedStdioLoop(process, CSO, emit=emit, mode='strict', observation_profile=observation_profile)
        before_send = loop.ledger.before_send

        def recorded(message):
            self.sent.append(copy.deepcopy(message))
            return before_send(message)
        loop.ledger.before_send = recorded
        return types.SimpleNamespace(loop=loop, process=process, check=lambda: None, finish=lambda: None,
                                     process_identity={'pid': process.pid, 'creation_filetime': 1,
                                                       'image': str(self.image_path)})

    def popen(self, argv, **options):
        self.popen_calls.append(list(argv))
        self.events.append(('spawn', argv[1:] == PRECHECK_ARGS, self.attempt.exists()))
        self.test.assertEqual(options['env'].get('CODEX_HOME'), str(self.profile))
        self.test.assertEqual(Path(options['cwd']), self.repo)
        if argv[1:] == PRECHECK_ARGS:
            child = subprocess.Popen([sys.executable, '-I', '-B', str(STUB), self.precheck, str(self.side),
                                      str(self.rollout), '--print-startup-config'], **options)
        elif argv[1:] == SERVER_ARGS:
            child = subprocess.Popen([sys.executable, '-I', '-B', str(STUB), self.mode, str(self.side),
                                      str(self.rollout)], **options)
        else:
            raise AssertionError('unexpected argv %r' % (argv,))
        self.children.append(child)
        return child

    def select(self):
        self.grant_path.write_bytes(json.dumps(self.grant).encode())
        self.module.OR_STAGE_A_GRANT_PIN = self.pin(self.grant_path)

    @contextlib.contextmanager
    def launched(self):
        m = self.module
        self.select()
        if self.after_select is not None:
            self.after_select()
        with contextlib.ExitStack() as stack:
            stack.enter_context(mock.patch.object(m, '_runner_template', return_value={'constructed': True}))
            if self.guard:  # The REAL _check_initial and guard-reader child; the scope's own initial read kept.
                stack.enter_context(mock.patch.object(m, '_validate_scope', side_effect=lambda o, c, g: (
                    m._check_initial(o, c, g) if g['schema'] in (INITIAL_V2, NAMED_V2) else None)))
                self.profiles = stack.enter_context(mock.patch.object(m, '_initial_profiles', return_value=None))
                stack.enter_context(mock.patch.object(m, '_GUARD_POPEN', self.guard_popen))
            else:
                stack.enter_context(mock.patch.object(m, '_validate_scope', return_value=None))
                self.initial = stack.enter_context(mock.patch.object(m, '_check_initial', return_value=None))
            stack.enter_context(mock.patch.object(m, 'subprocess', types.SimpleNamespace(
                Popen=self.popen, PIPE=subprocess.PIPE, DEVNULL=subprocess.DEVNULL,
                CREATE_NO_WINDOW=getattr(subprocess, 'CREATE_NO_WINDOW', 0))))
            if not WINDOWS:
                stack.enter_context(mock.patch.object(m, 'os', types.SimpleNamespace(
                    name='nt', environ=dict(os.environ), getpid=os.getpid, fsync=os.fsync)))
            with m.open_owned_or_stage_a_v1(self.owner, self.source, self.context,
                                            emit=lambda value: None) as live:
                yield live

    def run(self):
        with self.launched():
            pass

    def received(self):
        path = self.side / 'received.log'
        return path.read_text().splitlines() if path.exists() else []

    def prechecks(self):
        path = self.side / 'precheck.count'
        return path.read_text().splitlines() if path.exists() else []

    def sidecar_value(self):
        return json.loads(self.sidecar.read_bytes())

    def marker(self):
        head, _, body = self.attempt.read_bytes().partition(b'\n')
        return head.decode(), json.loads(body)

    def guard_popen(self, argv, **options):
        child = subprocess.Popen(argv, **options)
        self.guard_children.append((list(argv), dict(options), child))
        return child

    def cleanup(self):
        for child in self.children + [entry[2] for entry in self.guard_children]:
            if child.poll() is None:
                child.kill()
            child.wait(10)
            for stream in (child.stdin, child.stdout):
                if stream is not None and not stream.closed:
                    stream.close()
        shutil.rmtree(self.dir, True)


class Base(unittest.TestCase):
    def refused_pre_attempt(self, harness, reason):
        with self.assertRaisesRegex(ValueError, reason):
            harness.run()
        self.assertEqual(harness.popen_calls, [])
        self.assertFalse(harness.attempt.exists())
        self.assertFalse(harness.sidecar.exists())
        self.assertEqual(harness.factory_calls, [])

    def consumed(self, harness, stage, reason, *, server):
        with self.assertRaises(ValueError) as caught:
            harness.run()
        error = caught.exception
        self.assertEqual((getattr(error, 'admission_stage', None), getattr(error, 'reason', None)), (stage, reason),
                         repr(error))
        self.assertIs(error.attempt_consumed, True)
        self.assertTrue(harness.attempt.exists())
        kinds = [argv[1:] for argv in harness.popen_calls]
        self.assertEqual(kinds, [PRECHECK_ARGS] + ([SERVER_ARGS] if server else []))
        self.assertNotIn('thread/start', harness.received())
        self.assertNotIn('thread/start', [m.get('method') for m in harness.sent])
        sidecar = harness.sidecar_value()
        self.assertEqual((sidecar['stage'], sidecar['refusal'], sidecar['thread_id']), (stage, reason, None))
        for child in harness.children:
            self.assertIsNotNone(child.poll(), 'a spawned child outlived the launcher')
        # Never retried: the same operation is spent.
        calls = len(harness.popen_calls)
        with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_ALREADY_ATTEMPTED'):
            harness.run()
        self.assertEqual(len(harness.popen_calls), calls)
        return error, sidecar


@unittest.skipUnless(WINDOWS, 'the launcher requires Windows; the strict loop reads Windows pipes')
class DirectAdmission(Base):
    def test_happy_path_frames_argv_marker_and_sidecar(self):
        for schema in (V3, INITIAL_V2, NAMED_V2, NAMED_V3):
            with self.subTest(schema=schema):
                h = Harness(self, schema=schema)
                with h.launched() as (producer, facts):
                    self.assertEqual(facts['thread_id'], THREAD)
                    expected = ['initialize', 'initialized', 'config/read', 'thread/start'] + (
                        ['thread/name/set'] if schema in (NAMED_V2, NAMED_V3) else []) + ['thread/read']
                    self.assertEqual([m['method'] for m in h.sent], expected)
                    self.assertEqual(h.received(), expected)
                    config = [m for m in h.sent if m['method'] == 'config/read'][0]
                    start = [m for m in h.sent if m['method'] == 'thread/start'][0]
                    self.assertEqual(config['params'], {'cwd': str(h.repo), 'includeLayers': True})
                    self.assertEqual(config['params']['cwd'], start['params']['cwd'])
                    initialize = h.sent[0]['params']['capabilities']
                    self.assertEqual(initialize, {'experimentalApi': True})
                    self.assertEqual(h.popen_calls, [[str(h.image_path)] + PRECHECK_ARGS,
                                                     [str(h.image_path)] + SERVER_ARGS])
                    self.assertEqual(h.prechecks(), ['normal'])
                    self.assertIn(h.receipt_path, h.held)  # The receipt is held for the operation.
                    self.assertIn(h.image_path, h.held)
                    sidecar_raw = h.sidecar.read_bytes()
                    marker_raw = h.attempt.read_bytes()
                    sidecar = json.loads(sidecar_raw)
                    self.assertEqual(sidecar['wire_prefix_sha256'], facts['wire_prefix_sha256'])
                    self.assertEqual(sidecar['wire_prefix_bytes'], facts['wire_prefix_bytes'])
                    self.assertEqual(sidecar['host_process']['pid'], producer.process.pid)
                self.assertTrue(all(child.poll() is not None for child in h.children))
                # Attempt receipt: image identity and selection digest; no tag/network observation remains.
                operation, marker = h.marker()
                self.assertEqual(operation, 'compat-op')
                digest = canonical_digest(h.record)
                self.assertEqual(marker['schema'], 'implementaudit.or-owned-stdio-attempt.v2')
                self.assertEqual(marker['compatibility_sha256'], digest)
                self.assertEqual(marker['image'], dict(h.image, path=str(h.image_path),
                                                       configured_path=str(h.image_path)))
                self.assertEqual(marker['installation_receipt'], h.receipt_pin)
                self.assertEqual(marker['argv'], {'startup_requirements': [str(h.image_path)] + PRECHECK_ARGS,
                                                  'app_server': [str(h.image_path)] + SERVER_ARGS})
                for absent in ('tag', 'github_sha256', 'release', 'asset'):
                    self.assertNotIn(absent, marker)
                # Admission sidecar: identity-bound projections only.
                self.assertEqual(set(sidecar), {
                    'schema', 'operation', 'grant_sha256', 'cli_version', 'selection_sha256', 'image',
                    'installation_receipt', 'attempt_receipt', 'cwd', 'codex_home', 'argv', 'startup_requirements',
                    'runtime_configuration', 'thread_id', 'authority_ceiling', 'stage', 'refusal', 'host_process',
                    'wire_prefix_sha256', 'wire_prefix_bytes', 'source_materialized_at_startup',
                    'initial_guard_reader'})
                # The constructed _check_initial is mocked here: no guard-reader child (see InitialGuardReaderChild).
                self.assertEqual(sidecar['initial_guard_reader'], {'spawned': False, 'reads': 0})
                self.assertEqual((sidecar['schema'], sidecar['stage'], sidecar['refusal'], sidecar['authority_ceiling']),
                                 ('implementaudit.or-owned-stdio-admission.v1', 'ADMITTED', None, 'NONE'))
                self.assertEqual((sidecar['operation'], sidecar['thread_id'], sidecar['cli_version']),
                                 ('compat-op', THREAD, '0.175.0'))
                self.assertEqual(sidecar['grant_sha256'], h.module.OR_STAGE_A_GRANT_PIN['sha256'])
                self.assertEqual(sidecar['selection_sha256'], digest)
                self.assertEqual(sidecar['image'], marker['image'])
                self.assertEqual(sidecar['installation_receipt'], h.receipt_pin)
                self.assertEqual(sidecar['attempt_receipt'], {
                    'path': str(h.attempt), 'bytes': len(marker_raw), 'sha256': hashlib.sha256(marker_raw).hexdigest()})
                self.assertEqual((sidecar['cwd'], sidecar['codex_home']), (str(h.repo), str(h.profile)))
                self.assertEqual(sidecar['argv'], marker['argv'])
                requirements = sidecar['startup_requirements']
                expected_stdout = subprocess.run([sys.executable, '-I', '-B', str(STUB), 'normal', str(h.dir),
                                                  str(h.rollout), '--print-startup-config'],
                                                 capture_output=True, timeout=60).stdout
                self.assertEqual((requirements['stdout_bytes'], requirements['stdout_sha256']),
                                 (len(expected_stdout), hashlib.sha256(expected_stdout).hexdigest()))
                self.assertEqual((requirements['exit_code'], requirements['retired'], requirements['timed_out']),
                                 (0, True, False))
                self.assertEqual(requirements['requirements'], CSO.owned_stdio_startup_requirements_v2(
                    json.loads(expected_stdout), '0.175.0'))
                configuration = sidecar['runtime_configuration']
                self.assertEqual((configuration['schema'], configuration['cwd'], configuration['active_mcp_count'],
                                  configuration['configured_mcp_count'], configuration['notify_empty']),
                                 ('implementaudit.codex-runtime-configuration.v1', str(h.repo), 0, 1, True))
                for private in (b'stub-model', b'disabled-mcp', b'supportsIndependentSpeedModes', b'"layers"',
                                b'featureRequirements', b'stub-installation'):
                    self.assertNotIn(private, sidecar_raw)

    def test_remote_control_status_between_initialized_and_config_reply_is_admitted(self):
        h = Harness(self, mode='config_remote')
        with h.launched() as (_producer, facts):
            self.assertEqual(facts['thread_id'], THREAD)
        self.assertEqual(h.received(), ['initialize', 'initialized', 'config/read', 'thread/start', 'thread/read'])
        self.assertEqual(h.sidecar_value()['stage'], 'ADMITTED')

    def test_descriptor_reaches_factory(self):
        h = Harness(self)
        with h.launched():
            pass
        self.assertEqual(h.factory_calls, [{'schema': 'implementaudit.codex-observation-selection.v1',
                                            'grammar_id': GRAMMAR, 'compatibility_sha256': canonical_digest(h.record)}])

    def test_no_network_access_anywhere_in_start(self):
        def forbidden(*args, **kwargs):
            raise AssertionError('network access attempted in START')
        h = Harness(self)
        with mock.patch.object(socket, 'socket', side_effect=forbidden), \
                mock.patch.object(socket, 'create_connection', side_effect=forbidden), \
                mock.patch.object(socket, 'getaddrinfo', side_effect=forbidden), \
                mock.patch.object(urllib.request, 'urlopen', side_effect=forbidden), \
                mock.patch.object(http.client.HTTPConnection, 'connect', side_effect=forbidden):
            with h.launched() as (_producer, facts):
                self.assertEqual(facts['thread_id'], THREAD)
        source = PATH.read_text()
        for name in ('http.client', 'urllib', 'socket', 'api.github.com', 'releases/', '_release_read',
                     '_tagged_release'):
            self.assertNotIn(name, source)
        self.assertFalse(hasattr(h.module, '_release_read') or hasattr(h.module, '_tagged_release'))

    def test_precheck_forced_integration_pin_is_a_consumed_pre_server_refusal(self):
        h = Harness(self, precheck='precheck_forced_pin')
        error, sidecar = self.consumed(h, 'PRE_SERVER_POLICY_REFUSED', 'NATIVE_STARTUP_INTEGRATION_FORCED_BY_POLICY',
                                       server=False)
        self.assertEqual(h.received(), [])
        observed = sidecar['startup_requirements']
        self.assertEqual((observed['exit_code'], observed['retired'], observed['timed_out']), (0, True, False))
        self.assertNotIn('requirements', observed)
        self.assertNotIn(b'featureRequirements', h.sidecar.read_bytes())

    def test_precheck_nonzero_exit_is_a_consumed_pre_server_refusal(self):
        h = Harness(self, precheck='precheck_exit')
        _error, sidecar = self.consumed(h, 'PRE_SERVER_POLICY_REFUSED', 'OR_STAGE_A_STARTUP_REQUIREMENTS_EXIT',
                                        server=False)
        self.assertEqual(sidecar['startup_requirements']['exit_code'], 2)

    def test_precheck_version_other_than_selection_refuses(self):
        h = Harness(self)
        (h.side / 'release').write_text('0.176.0')
        self.consumed(h, 'PRE_SERVER_POLICY_REFUSED', 'NATIVE_STARTUP_REQUIREMENTS_VERSION', server=False)

    def test_precheck_oversized_stdout_is_a_consumed_pre_server_refusal(self):
        h = Harness(self, precheck='precheck_oversized')
        _error, sidecar = self.consumed(h, 'PRE_SERVER_POLICY_REFUSED',
                                        'OR_STAGE_A_STARTUP_REQUIREMENTS_OUTPUT_BOUND', server=False)
        self.assertIs(sidecar['startup_requirements']['output_bound_exceeded'], True)
        self.assertIsNone(sidecar['startup_requirements']['stdout_sha256'])

    def test_precheck_hang_times_out_within_its_bound(self):
        h = Harness(self, precheck='precheck_hang')
        h.module.STARTUP_REQUIREMENTS_SECONDS = 1.0
        started = time.monotonic()
        _error, sidecar = self.consumed(h, 'PRE_SERVER_POLICY_REFUSED', 'OR_STAGE_A_STARTUP_REQUIREMENTS_TIMEOUT',
                                        server=False)
        self.assertLess(time.monotonic() - started, 15)
        self.assertIs(sidecar['startup_requirements']['timed_out'], True)

    def test_config_read_refusals_send_no_thread_start(self):
        for mode, reason in (('config_features', 'NATIVE_RUNTIME_INTEGRATIONS_ENABLED_OR_UNKNOWN'),
                             ('config_mcp', 'NATIVE_RUNTIME_MCP_ENABLED_OR_UNKNOWN')):
            with self.subTest(mode=mode):
                h = Harness(self, mode=mode)
                _error, sidecar = self.consumed(h, 'PRE_THREAD_CONFIG_REFUSED', reason, server=True)
                self.assertEqual(h.received(), ['initialize', 'initialized', 'config/read'])
                self.assertIsNone(sidecar['runtime_configuration'])
                self.assertEqual(sidecar['startup_requirements']['requirements']['integration_features_forced_on'],
                                 False)
                self.assertIsNotNone(sidecar['wire_prefix_sha256'])

    def test_config_projection_refusal_by_start_itself_sends_no_thread_start(self):
        h = Harness(self)
        def refuse(result, cwd):
            raise ValueError('NATIVE_RUNTIME_CONFIG_CWD')
        ledger_projection = CSO.owned_stdio_runtime_configuration_v2
        h.source.owned_stdio_runtime_configuration_v2 = refuse
        self.consumed(h, 'PRE_THREAD_CONFIG_REFUSED', 'NATIVE_RUNTIME_CONFIG_CWD', server=True)
        self.assertIs(CSO.owned_stdio_runtime_configuration_v2, ledger_projection)


@unittest.skipUnless(WINDOWS, 'the launcher requires Windows')
class HeldInstallationReceipt(Base):
    def test_missing_receipt_refuses_pre_attempt(self):
        h = Harness(self)
        h.receipt_path.unlink()
        self.refused_pre_attempt(h, 'OR_STAGE_A_INSTALLATION_RECEIPT_ABSENT')

    def test_changed_receipt_bytes_or_digest_refuse_pre_attempt(self):
        h = Harness(self)
        h.receipt_path.write_bytes(h.receipt_path.read_bytes() + b' ')
        self.refused_pre_attempt(h, 'OR_STAGE_A_INSTALLATION_RECEIPT_CHANGED')
        h = Harness(self)
        raw = h.receipt_path.read_bytes()
        h.receipt_path.write_bytes(raw.replace(b'fixture:constructed', b'fixture:Constructed'))
        self.assertEqual(len(h.receipt_path.read_bytes()), len(raw))
        self.refused_pre_attempt(h, 'OR_STAGE_A_INSTALLATION_RECEIPT_CHANGED')

    def reselected(self, raw):
        """A receipt whose own pin is consistent, but whose content the launcher must refuse."""
        h = Harness(self)
        h.write_receipt(raw=raw)
        h.record = CSO.owned_stdio_runtime_selection_v2(h.artifact, h.receipt_pin)
        h.grant['native_compatibility'] = copy.deepcopy(h.record)
        return h

    def test_receipt_for_another_artifact_refuses_pre_attempt(self):
        other = dict(Harness(self).artifact, sha256='f' * 64)
        h = self.reselected(receipt_bytes(installation_receipt(other)))
        self.refused_pre_attempt(h, 'OR_STAGE_A_INSTALLATION_RECEIPT_REFUSED:NATIVE_INSTALLATION_RECEIPT_BINDING')

    def test_duplicate_key_or_nonfinite_receipt_json_refuses_pre_attempt(self):
        base = receipt_bytes(installation_receipt(Harness(self).artifact))
        for raw in (base[:-1] + b',"method":"OPENAI_VENDOR_MANAGED_INSTALLATION"}',
                    base[:-1] + b',"x":NaN}', base[:-1] + b',"x":1e999}', b'\xff' + base):
            with self.subTest(raw=raw[-40:]):
                self.refused_pre_attempt(self.reselected(raw), 'OR_STAGE_A_INSTALLATION_RECEIPT_JSON')

    def test_receipt_shape_refused_by_the_cso_pre_attempt(self):
        value = installation_receipt(Harness(self).artifact)
        value['authority_ceiling'] = 'ONE_HEALTH_TURN'
        self.refused_pre_attempt(self.reselected(receipt_bytes(value)),
                                 'OR_STAGE_A_INSTALLATION_RECEIPT_REFUSED:NATIVE_INSTALLATION_RECEIPT_BINDING')

    def test_image_differing_from_pin_or_artifact_refuses_pre_attempt(self):
        h = Harness(self)
        h.image_path.write_bytes(h.image_path.read_bytes() + b'!')  # The held image is not the pinned one.
        self.refused_pre_attempt(h, 'OR_STAGE_A_PIN_CHANGED')
        h = Harness(self)
        h.grant['binary']['sha256'] = 'f' * 64  # The grant's image is not the record's artifact.
        self.refused_pre_attempt(h, 'OR_STAGE_A_PIN_CHANGED')
        h = Harness(self)
        h.grant['native_compatibility']['artifact']['sha256'] = 'f' * 64
        self.refused_pre_attempt(h, 'NATIVE_COMPATIBILITY_ARTIFACT')

    def test_image_link_resolves_to_its_final_held_executable(self):
        h = Harness(self)
        link = h.dir / 'codex-command.exe'
        try:
            link.symlink_to(h.image_path)
        except OSError:
            # No symlink privilege: a directory junction (no privilege needed) is the same followed-alias case.
            junction = h.dir / 'command-junction'
            made = subprocess.run(['cmd', '/c', 'mklink', '/J', str(junction), str(h.dir)],
                                  capture_output=True, timeout=30)
            if made.returncode != 0:
                self.skipTest('host can construct neither a file symlink nor a directory junction')
            link = junction / h.image_path.name
        self.assertNotEqual(str(link), str(h.image_path))
        h.grant['binary']['path'] = str(link)
        with h.launched():
            pass
        self.assertEqual([argv[0] for argv in h.popen_calls], [str(h.image_path)] * 2)
        self.assertEqual(h.marker()[1]['image']['configured_path'], str(link))


@unittest.skipUnless(WINDOWS, 'the launcher requires Windows')
class SelectionGuards(Base):
    def test_historical_schemas_refuse_before_attempt_spawn_or_receipt(self):
        for schema in HISTORICAL:
            with self.subTest(schema=schema):
                h = Harness(self, schema=schema)
                self.refused_pre_attempt(h, 'OR_STAGE_A_COMPATIBILITY_REQUIRED')
                self.assertNotIn(h.receipt_path, h.held)

    def test_v1_compatibility_record_refuses_pre_attempt(self):
        h = Harness(self)
        h.grant['native_compatibility'] = dict(h.record, schema='implementaudit.codex-owned-stdio-compatibility.v1')
        self.refused_pre_attempt(h, 'NATIVE_COMPATIBILITY_RECORD')

    def test_resolver_runs_before_marker(self):
        h = Harness(self, real=False)
        with h.launched():
            pass
        self.assertEqual(h.events[0], ('resolve', 'startup', False))
        self.assertEqual(h.events[1:], [('spawn', True, True), ('spawn', False, True)])

    def test_missing_cso_functions_refuse_pre_attempt(self):
        for name in ('require_owned_stdio_release_v1', 'owned_stdio_observation_grammar_v1',
                     'require_owned_stdio_installation_receipt_v1', 'owned_stdio_startup_requirements_v2',
                     'owned_stdio_runtime_configuration_v2'):
            with self.subTest(name=name):
                h = Harness(self)
                delattr(h.source, name)
                self.refused_pre_attempt(h, 'OR_STAGE_A_COMPATIBILITY_OWNER_ABSENT')

    def test_unknown_descriptor_or_malformed_resolver_results_refuse(self):
        def unknown(profile):
            raise ValueError('UNKNOWN_OBSERVATION_DESCRIPTOR_CONSTRUCTED')
        h = Harness(self)
        h.source.owned_stdio_observation_grammar_v1 = unknown
        self.refused_pre_attempt(h, 'UNKNOWN_OBSERVATION_DESCRIPTOR_CONSTRUCTED')
        good = {'cli_version': '0.175.0', 'compatibility_sha256': COMPAT_SHA,
                'observation_profile': dict(DESCRIPTOR), 'config_contract': 'DG18-OWNED-STDIO-CONFIG-V2'}
        bad = [None, dict(good, extra=1), dict(good, config_contract='DG18-OWNED-STDIO-CONFIG-V1'),
               dict(good, cli_version='0.175.0-alpha'), dict(good, cli_version='latest'),
               dict(good, compatibility_sha256='C' * 64), dict(good, observation_profile=GRAMMAR),
               dict(good, observation_profile=dict(DESCRIPTOR, compatibility_sha256='e' * 64))]
        for value in bad:
            with self.subTest(value=value):
                h = Harness(self)
                h.source.require_owned_stdio_release_v1 = lambda binary, record, purpose='startup', value=value: value
                self.refused_pre_attempt(h, 'OR_STAGE_A_COMPATIBILITY_RESULT')

    def test_config_predicates_still_refuse_pre_attempt(self):
        for raw in (b'mcp_servers={server={command="command"}}', b'[hooks.SessionStart]\ncommand="c"',
                    b'notify=["command"]', b'[features]\napps=true', b'\xff'):
            with self.subTest(raw=raw):
                self.refused_pre_attempt(Harness(self, config=raw), 'OBSERVATION_0174_')

    def test_existing_attempt_or_sidecar_refuses_before_resolution(self):
        for name in ('.or-stage-a-start-compat-op', '.or-stage-a-admission-compat-op.json'):
            with self.subTest(name=name):
                h = Harness(self, real=False)
                (h.profile / name).write_bytes(b'prior\n')
                with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_ALREADY_ATTEMPTED'):
                    h.run()
                self.assertEqual((h.events, h.popen_calls), ([], []))
                self.assertEqual((h.profile / name).read_bytes(), b'prior\n')


@unittest.skipUnless(WINDOWS, 'the launcher requires Windows')
class ExplicitHome(Base):
    def test_non_sibling_existing_home_is_accepted(self):
        h = Harness(self, home='owner-selected/codex-home')
        self.assertNotEqual(h.profile.parent, h.repo.parent)
        with h.launched():
            pass
        self.assertTrue(h.attempt.exists() and h.sidecar.exists())

    def test_aliased_or_missing_home_refuses(self):
        h = Harness(self, home='owner-selected/codex-home')
        h.grant['profile'] = str(h.profile.parent / '..' / 'owner-selected' / 'codex-home')
        h.grant['profile_config']['path'] = str(Path(h.grant['profile']) / 'config.toml')
        self.refused_pre_attempt(h, 'OR_STAGE_A_PROFILE_ALIAS')
        h = Harness(self)
        h.grant['profile'] = 'relative-home'
        self.refused_pre_attempt(h, 'OR_STAGE_A_PROFILE_ALIAS')
        h = Harness(self)
        h.grant['profile'] = str(h.dir / 'absent-home')
        with self.assertRaises(OSError):
            h.run()
        self.assertEqual(h.popen_calls, [])

    def test_home_must_pass_safe_chain_and_config_location(self):
        h = Harness(self)
        def unsafe(path):
            raise ValueError('CONSTRUCTED_UNSAFE_CHAIN')
        h.owner.safe_chain = unsafe
        self.refused_pre_attempt(h, 'CONSTRUCTED_UNSAFE_CHAIN')
        h = Harness(self)
        h.grant['profile_config']['path'] = str(h.dir / 'config.toml')
        self.refused_pre_attempt(h, 'OR_STAGE_A_CONFIG_LOCATION')


@unittest.skipUnless(WINDOWS, 'the launcher requires Windows')
class SourceMaterialization(Base):
    """Codex 0.175.0 (THREADSTART-PROBE.json: path_exists_now/after_1s false, path under <home>/sessions) reports
    thread.path at thread/start without yet creating the rollout file. Both cases are admitted and
    recorded; every namespace, shape or alias anomaly stays OR_STAGE_A_SOURCE_NAMESPACE."""

    LAZY_NAME = 'rollout-2026-12-09T00-00-00-' + THREAD + '.jsonl'

    def admitted(self, h):
        with h.launched() as (_producer, facts):
            self.assertEqual(facts['thread_id'], THREAD)
            flag = facts['source_materialized_at_startup']
        sidecar = h.sidecar_value()
        self.assertEqual((sidecar['stage'], sidecar['source_materialized_at_startup']), ('ADMITTED', flag))
        return flag

    def test_lazy_rollout_is_admitted_unmaterialized_with_its_existing_ancestor_chain_checked(self):
        h = Harness(self, materialize='lazy')
        h.rollout = h.profile / 'sessions' / '2026' / '12' / '09' / self.LAZY_NAME
        self.assertIs(self.admitted(h), False)
        self.assertFalse(h.rollout.exists())
        self.assertEqual(h.chained[-1], h.profile / 'sessions')  # The deepest existing ancestor, not the file.

    def test_lazy_rollout_before_sessions_exists_checks_the_home(self):
        h = Harness(self, materialize='lazy')
        (h.profile / 'sessions').rmdir()
        h.rollout = h.profile / 'sessions' / '2026' / '12' / '09' / self.LAZY_NAME
        self.assertIs(self.admitted(h), False)
        self.assertEqual(h.chained[-1], h.profile)

    def test_eager_rollout_is_admitted_materialized_with_the_file_chain_checked(self):
        h = Harness(self)
        self.assertIs(self.admitted(h), True)
        # The live host holds its rollout open for writing: the file is never opened, its directory is chained.
        self.assertEqual(h.chained[-1], h.rollout.parent)
        self.assertNotIn(h.rollout, h.chained)

    def refused(self, h):
        with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_SOURCE_NAMESPACE'):
            h.run()
        sidecar = h.sidecar_value()
        self.assertEqual(sidecar['stage'], 'FAILED_AFTER_ATTEMPT')
        self.assertNotIn('source_materialized_at_startup', sidecar)
        self.assertTrue(all(child.poll() is not None for child in h.children))

    def test_namespace_shape_and_alias_anomalies_refuse(self):
        def outside(h):
            h.rollout = h.profile / 'other' / self.LAZY_NAME
        def suffix(h):
            h.rollout = h.profile / 'sessions' / ('rollout-2026-12-09T00-00-00-' + 'f' * 8 + '.jsonl')
        def dotdot(h):
            h.rollout = str(h.profile / 'sessions' / 'x') + os.sep + '..' + os.sep + self.LAZY_NAME
        def directory(h):
            h.rollout = h.profile / 'sessions' / self.LAZY_NAME
            h.rollout.mkdir()
        def trailing_dot(h):
            h.rollout = h.profile / 'sessions' / '2026.' / self.LAZY_NAME
        def junction(h):
            target = h.dir / 'elsewhere'
            target.mkdir()
            link = h.profile / 'sessions' / '2026'
            subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], check=True, capture_output=True)
            h.rollout = link / '12' / self.LAZY_NAME
        def junction_eager(h):
            target = h.dir / 'elsewhere'
            target.mkdir()
            link = h.profile / 'sessions' / '2026'
            subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], check=True, capture_output=True)
            (target / self.LAZY_NAME).write_bytes(b'')
            h.rollout = link / self.LAZY_NAME
        for name, arrange in (('outside', outside), ('suffix', suffix), ('dotdot', dotdot), ('directory', directory),
                              ('trailing_dot', trailing_dot), ('junction', junction),
                              ('junction_eager', junction_eager)):
            with self.subTest(case=name):
                h = Harness(self, materialize='eager' if name == 'junction_eager' else 'lazy')
                arrange(h)
                self.refused(h)

    def test_post_turn_check_requires_the_materialized_file(self):
        h = Harness(self, materialize='lazy')
        check = h.module.stage_a_source_path_v1
        with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_SOURCE_NOT_MATERIALIZED'):
            check(h.owner, h.profile, str(h.rollout), THREAD, require_materialized=True)
        h.rollout.write_bytes(b'{}\n')
        self.assertEqual(check(h.owner, h.profile, str(h.rollout), THREAD, require_materialized=True), 3)
        self.assertEqual(h.chained[-1], h.rollout.parent)
        self.assertNotIn(h.rollout, h.chained)
        os.link(h.rollout, h.rollout.with_name('second-link'))  # A multiply-linked source is not the host's file.
        with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_SOURCE_NAMESPACE'):
            check(h.owner, h.profile, str(h.rollout), THREAD, require_materialized=True)

    def test_materialized_size_comes_from_the_one_validated_lstat(self):
        h = Harness(self, materialize='lazy')
        h.rollout.write_bytes(b'{}\n')
        real, calls = Path.lstat, []

        def counted(path, *args, **kwargs):
            if path == h.rollout:
                calls.append(path)
            return real(path, *args, **kwargs)
        with mock.patch.object(Path, 'lstat', counted):
            size = h.module.stage_a_source_path_v1(h.owner, h.profile, str(h.rollout), THREAD,
                                                   require_materialized=True)
        self.assertEqual((size, len(calls)), (3, 1))  # No second, unvalidated lookup of the name.


@unittest.skipUnless(WINDOWS, 'the launcher requires Windows')
class NamedManagedStartup(Base):
    """named-v3: the managed (pointer/marker) route's guards with the named-initial route's naming steps. Codex 0.175.0
    materialises the rollout when the thread is named; the lazy stub mirrors that (first-turn creation is a stub control)."""

    LAZY_NAME = 'rollout-2026-12-09T00-00-00-' + THREAD + '.jsonl'

    def lazy(self, schema):
        h = Harness(self, schema=schema, materialize='lazy')
        h.rollout = h.profile / 'sessions' / '2026' / '12' / '09' / self.LAZY_NAME
        h.managed_calls = 0
        def managed(context):
            h.managed_calls += 1
            return {'pointer': 'P'}
        h.owner.managed = managed
        return h

    def test_named_v3_names_once_under_managed_guards_and_materializes_the_rollout(self):
        h = self.lazy(NAMED_V3)
        with h.launched() as (_producer, facts):
            flag = facts['source_materialized_at_startup']
        self.assertIs(flag, True)
        self.assertTrue(h.rollout.is_file())
        names = [m for m in h.sent if m['method'] == 'thread/name/set']
        self.assertEqual([m['params'] for m in names], [{'threadId': THREAD, 'name': 'DG18 owned startup'}])
        self.assertEqual(h.received(), ['initialize', 'initialized', 'config/read', 'thread/start',
                                        'thread/name/set', 'thread/read'])
        self.assertFalse(h.initial.called)  # Never the initial (pre-pointer) guard.
        self.assertGreaterEqual(h.managed_calls, 5)  # The managed current-generation guard at every check().
        sidecar = h.sidecar_value()
        self.assertEqual((sidecar['stage'], sidecar['thread_id'], sidecar['source_materialized_at_startup']),
                         ('ADMITTED', THREAD, True))

    def test_unnamed_v3_under_lazy_stub_sends_no_name_and_stays_unmaterialized(self):
        h = self.lazy(V3)
        with h.launched() as (_producer, facts):
            flag = facts['source_materialized_at_startup']
        self.assertIs(flag, False)
        self.assertFalse(h.rollout.exists())
        self.assertNotIn('thread/name/set', [m['method'] for m in h.sent])
        self.assertNotIn('thread/name/set', h.received())
        self.assertFalse(h.initial.called)
        self.assertEqual(h.sidecar_value()['source_materialized_at_startup'], False)

    def test_advanced_managed_preimage_refuses_named_v3_exactly_as_v3(self):
        for schema in (V3, NAMED_V3):
            with self.subTest(schema=schema):
                h = Harness(self, schema=schema)
                h.owner.managed = lambda context: {'pointer': 'ADVANCED'}
                self.refused_pre_attempt(h, 'OR_STAGE_A_PREIMAGE_ADVANCED')

    def test_named_refusals_are_those_of_the_named_initial_route(self):
        for mode, code in (('name_reply_nonempty', 'STARTUP_NAME_REPLY'),
                           ('name_readback_wrong', 'STARTUP_NAME_READBACK')):
            outcomes = {}
            for schema in (NAMED_V2, NAMED_V3):
                with self.subTest(mode=mode, schema=schema):
                    h = Harness(self, schema=schema, mode=mode)
                    denials = []
                    real = h.factory

                    def recording(process, pins, *, emit, observation_profile=None, real=real):
                        producer = real(process, pins, emit=emit, observation_profile=observation_profile)
                        ledger, deny = producer.loop.ledger, producer.loop.ledger._deny

                        def record(reason, *args, deny=deny):
                            denials.append(reason)
                            return deny(reason, *args)
                        ledger._deny = record
                        return producer
                    h.source.own_live_stdio_process_v1 = recording
                    with self.assertRaises(ValueError):
                        h.run()
                    self.assertEqual(denials[:1], [code])  # The strict ledger refuses first.
                    sidecar = h.sidecar_value()
                    self.assertEqual((sidecar['stage'], sidecar['thread_id']), ('FAILED_AFTER_ATTEMPT', None))
                    self.assertIn('thread/name/set', h.received())
                    self.assertTrue(all(child.poll() is not None for child in h.children))
                    outcomes[schema] = (sidecar['stage'], sidecar['refusal'], h.received())
            self.assertEqual(outcomes[NAMED_V2], outcomes[NAMED_V3])

    def test_named_reply_and_readback_checks_are_the_launcher_codes(self):
        """Past a ledger that admitted them, the launcher's own named checks refuse with its existing codes."""
        for mode, code in (('name_reply_nonempty', 'OR_STAGE_A_NAME_REPLY'),
                           ('name_readback_wrong', 'OR_STAGE_A_NAME_READBACK')):
            for schema in (NAMED_V2, NAMED_V3):
                with self.subTest(mode=mode, schema=schema):
                    h = Harness(self, schema=schema, mode=mode)
                    real = h.factory

                    def lenient(process, pins, *, emit, observation_profile=None, real=real):
                        producer = real(process, pins, emit=emit, observation_profile=observation_profile)
                        ledger = producer.loop.ledger
                        deny = ledger._deny

                        def tolerate(reason, *args, **kwargs):
                            if reason in ('STARTUP_NAME_REPLY', 'STARTUP_NAME_READBACK'):
                                return None
                            return deny(reason, *args, **kwargs)
                        ledger._deny = tolerate
                        return producer
                    h.source.own_live_stdio_process_v1 = lenient
                    with self.assertRaisesRegex(ValueError, code):
                        h.run()
                    self.assertEqual(h.sidecar_value()['stage'], 'FAILED_AFTER_ATTEMPT')


class SuccessorScope(unittest.TestCase):
    def setUp(self):
        self.module = load(PATH, 'compat_start_scope')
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
        if schema in (V3, INITIAL_V2, NAMED_V2, NAMED_V3):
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
                with self.assertRaisesRegex(ValueError, 'OR_STAGE_A_GRANT_SCOPE'):
                    self.validate(dict(self.grant(schema), other=1))

    def test_named_v3_has_exactly_the_v3_population_and_managed_guards(self):
        self.assertEqual(self.grant(NAMED_V3)['effect'], NAMED_EFFECT)
        self.assertEqual(set(self.grant(NAMED_V3)), set(self.grant(V3)))
        initial = self.validate(self.grant(NAMED_V3))
        self.assertFalse(initial.called)
        missing = self.grant(NAMED_V3)
        del missing['native_compatibility']
        for bad in (missing, dict(self.grant(NAMED_V3), other=1),
                    dict(self.grant(NAMED_V3), initial_guard_sha256='1' * 64)):
            with self.subTest(keys=sorted(bad)), self.assertRaisesRegex(ValueError, 'OR_STAGE_A_GRANT_SCOPE'):
                self.validate(bad)

    def test_named_v3_managed_preconditions_fail_exactly_as_v3(self):
        def no_pointer(context):
            raise ValueError('CONSTRUCTED_NO_CURRENT_GENERATION')
        cases = (('advanced', {'managed': lambda ctx: {'pointer': 'Q', 'marker': 'M'}}, 'OR_STAGE_A_PREIMAGE_CHANGED'),
                 ('token', {'require_current_generation_join_v1': lambda ctx: {
                     'receipt_token': 'other', 'pointer_oid': 'P', 'marker_oid': 'M'}}, 'OR_STAGE_A_PREIMAGE_CHANGED'),
                 ('pre_pointer', {'require_current_generation_join_v1': no_pointer,
                                  'managed': lambda ctx: {'pointer': None, 'marker': None}},
                  'CONSTRUCTED_NO_CURRENT_GENERATION'))
        for name, overrides, code in cases:
            for schema in (V3, NAMED_V3):
                with self.subTest(case=name, schema=schema):
                    owner = types.SimpleNamespace(**vars(self.owner))
                    for key, value in overrides.items():
                        setattr(owner, key, value)
                    grant = self.grant(schema)
                    if name == 'pre_pointer':  # A subject where the initial guards would apply.
                        grant['expected_old'] = {'controller': 'c', 'pointer': None, 'marker': None,
                                                 'invalidation': None}
                    with mock.patch.object(self.module, '_check_initial',
                                           side_effect=AssertionError('initial guard used')) as initial:
                        with self.assertRaisesRegex(ValueError, code):
                            self.module._validate_scope(owner, self.context, grant)
                    self.assertFalse(initial.called)

    def test_successor_effect_is_bound_to_named_or_unnamed_schema(self):
        for schema, effect in ((V3, 'ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION'),
                               (NAMED_V2, 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION'),
                               (NAMED_V3, 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION')):
            with self.subTest(schema=schema), self.assertRaisesRegex(ValueError, 'OR_STAGE_A_GRANT_SCOPE'):
                self.validate(dict(self.grant(schema), effect=effect))

    def test_historical_schemas_keep_historical_population(self):
        for schema in HISTORICAL:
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

    def test_fixed_argv_constants(self):
        self.assertEqual(list(self.module.STARTUP_REQUIREMENTS_ARGUMENTS), PRECHECK_ARGS)
        self.assertEqual(list(self.module.APP_SERVER_ARGUMENTS), SERVER_ARGS)
        for flag in ('--listen', '--stdio', '--startup-oauth', '--startup-sign-out'):
            self.assertNotIn(flag, self.module.STARTUP_REQUIREMENTS_ARGUMENTS)


class RotationError(RuntimeError):
    """The stub owner's claim refusal class (same name as the claim's)."""


# A real claim stand-in, loaded by the launcher's guard-reader child from the pinned owner path. Its behaviour is
# selected by guard-scenario.json beside it (mode, first read it applies from); every call is logged with its pid.
FAKE_CLAIM = b'''"""Constructed claim stand-in for the guard-reader child; never the real claim module."""
import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
READS = 0


class RotationError(RuntimeError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _log(text):
    with open(HERE / "guard-child.log", "a") as stream:
        stream.write(text + "\\n")


def discover(controller):
    _log("discover %d %s %s" % (os.getpid(), controller, Path.cwd()))
    return {"controller": controller}


def resolve_pre_pointer_guards(context):
    global READS
    READS += 1
    _log("read %d %d" % (os.getpid(), READS))
    scenario = json.loads((HERE / "guard-scenario.json").read_text())
    snapshot, mode = scenario["snapshot"], scenario["mode"] if READS >= scenario["from"] else "ok"
    raw = sys.__stdout__.buffer
    if mode == "memory":
        raise RotationError("process peak memory exceeds frozen bound; no publication authorised")
    if mode == "other_identity":
        snapshot["predecessor"]["claim_id"] = "0" * 32
    if mode == "changed":
        snapshot["owner_map_sha256"] = "f" * 64
    if mode == "hang":
        time.sleep(3600)
    if mode == "exit":
        os._exit(3)
    if mode == "malformed":
        raw.write(b"NOT A GUARD REPLY\\n")
        raw.flush()
    if mode == "oversize":
        raw.write(b"OK " + b"A" * 20000 + b"\\n")
        raw.flush()
        time.sleep(3600)
    if mode == "lookup":
        raise LookupError("not a claim refusal")
    if mode == "double":  # An unrequested second reply to this request (the child then writes its own).
        raw.write(b"OK %d " % READS + base64.b64encode(canonical(snapshot)) + b"\\n")
        raw.flush()
    if mode == "wrong_number":
        raw.write(b"OK %d " % (READS + 7) + base64.b64encode(canonical(snapshot)) + b"\\n")
        raw.flush()
        time.sleep(3600)
    if mode == "null":
        raw.write(b"OK %d " % READS + base64.b64encode(b"null") + b"\\n")
        raw.flush()
        time.sleep(3600)
    if mode == "grandchild" and READS == 1:  # A descendant inheriting the reply pipe and outliving this child.
        holder = subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(120)"],
                                  stdin=subprocess.DEVNULL, stdout=sys.__stdout__, stderr=subprocess.DEVNULL)
        (HERE / "grandchild.pid").write_text(str(holder.pid))
    return snapshot
'''


def process_alive(pid):
    """STILL_ACTIVE through a fresh query handle (the Popen handle keeps the pid from being reused)."""
    import ctypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
        return code.value == 259
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


class GuardHarness(Harness):
    """The REAL _check_initial through the launcher's guard-reader child running FAKE_CLAIM as a subprocess."""

    def __init__(self, test, schema=NAMED_V2, mode='ok', start=1, **options):
        super().__init__(test, schema=schema, **options)
        self.guard = True
        owners = self.dir / 'owners'
        self.claim_path, self.log = owners / 'claim-run-rotation.py', owners / 'guard-child.log'
        self.claim_path.write_bytes(FAKE_CLAIM)
        self.grant['producer_pins']['claim'] = self.pin(self.claim_path)
        identity = {'controller': 'dg18-controller', 'claim_id': 'b' * 32,
                    'run_root_identity': '.IMPLEMENTAUDIT/runs/test-Ab12Cd'}
        self.context = dict(identity, repo=self.repo, controller_oid='a' * 40, run_root=self.repo)
        self.owner.RotationError = RotationError
        self.owner.git_environment = lambda: {'GIT_TERMINAL_PROMPT': '0'}
        if schema in (INITIAL_V2, NAMED_V2):
            old = {'controller': 'a' * 40, 'pointer': None, 'marker': None, 'invalidation': None}
            previous = dict(identity, controller_oid='a' * 40, head='c' * 40, tree='d' * 40,
                            receipt_ref='refs/test/G0001', receipt_oid='e' * 40,
                            receipt_schema='implementaudit.continuity-receipt.v2', pointer_oid=None,
                            migration_marker_oid=None, invalidation_oid='none',
                            state_sha256='1' * 64, roadmap_sha256='2' * 64)
            self.snapshot = {'schema': 'implementaudit.pre-pointer-guard-read.v1', 'predecessor': previous,
                             'owner_map_sha256': 'a' * 64, 'artifacts': {'graph': 'f' * 64}}
            self.grant.update(expected_old=old, candidate=previous['head'], tree=previous['tree'],
                              receipt_token=previous['receipt_ref'] + '@' + previous['receipt_oid'],
                              initial_guard_sha256=hashlib.sha256(self.owner.canonical(self.snapshot)).hexdigest())
            self.owner.authorities = lambda context: dict(old)
        else:
            self.snapshot = None
        self.scenario(mode, start)

    def scenario(self, mode, start=1):
        (self.dir / 'owners' / 'guard-scenario.json').write_text(json.dumps(
            {'mode': mode, 'from': start, 'snapshot': self.snapshot}))

    def lines(self, kind):
        return [line.split() for line in (self.log.read_text().splitlines() if self.log.exists() else [])
                if line.startswith(kind + ' ')]


@unittest.skipUnless(WINDOWS, 'the launcher requires Windows; the guard reader child is a Windows subprocess here')
class InitialGuardReaderChild(Base):
    def assert_reader_gone(self, h):
        self.assertEqual(len(h.guard_children), 1)
        child = h.guard_children[0][2]
        self.assertIsNotNone(child.poll(), 'the guard reader outlived the launcher')
        self.assertFalse(process_alive(child.pid))
        return child

    def test_named_initial_startup_reads_through_one_lazy_child(self):
        for schema, reads in ((NAMED_V2, 12), (INITIAL_V2, 10)):
            with self.subTest(schema=schema):
                h = GuardHarness(self, schema=schema)
                with h.launched() as (producer, facts):
                    self.assertEqual(facts['thread_id'], THREAD)
                    self.assertEqual(len(h.guard_children), 1)  # One persistent child for every read.
                    argv, options, child = h.guard_children[0]
                    self.assertIsNone(child.poll())  # Alive through the with-body; retired at exit.
                    self.assertEqual(argv[:5], [sys.executable, '-I', '-B', '-c', h.module._GUARD_CHILD_CODE])
                    self.assertEqual(argv[5:], [str(h.claim_path), 'dg18-controller',
                                                hashlib.sha256(FAKE_CLAIM).hexdigest()])  # The held pin's digest.
                    self.assertEqual((options['cwd'], options['stderr'], options['stdin'], options['stdout']),
                                     (str(h.repo), subprocess.DEVNULL, subprocess.PIPE, subprocess.PIPE))
                    self.assertEqual(options['creationflags'], subprocess.CREATE_NO_WINDOW)
                    self.assertEqual(options['env']['GIT_TERMINAL_PROMPT'], '0')
                    self.assertNotIn('CODEX_HOME', options['env'])
                    served = {int(line[1]) for line in h.lines('read')}
                    self.assertEqual(served, {child.pid})
                    self.assertEqual(len(h.lines('read')), reads)
                    self.assertEqual(len(h.lines('discover')), 1)  # The child's context is built once.
                    self.assertEqual(h.profiles.call_count, reads)  # Profiles still checked in the parent.
                    sidecar = h.sidecar_value()
                    self.assertEqual(sidecar['initial_guard_reader'], {'spawned': True, 'reads': reads})
                    self.assertEqual(sidecar['stage'], 'ADMITTED')
                self.assert_reader_gone(h)
                self.assertTrue(all(child.poll() is not None for child in h.children))
                self.assertEqual([argv[1:] for argv in h.popen_calls], [PRECHECK_ARGS, SERVER_ARGS])

    def test_managed_schemas_never_start_the_reader(self):
        for schema in (V3, NAMED_V3):
            with self.subTest(schema=schema):
                h = GuardHarness(self, schema=schema)
                h.run()
                self.assertEqual(h.guard_children, [])
                self.assertEqual(h.sidecar_value()['initial_guard_reader'], {'spawned': False, 'reads': 0})
                self.assertFalse(h.log.exists())

    def test_refusal_before_the_first_initial_check_starts_no_reader(self):
        h = GuardHarness(self)

        def changed():
            h.module.OR_STAGE_A_GRANT_PIN = dict(h.module.OR_STAGE_A_GRANT_PIN, sha256='0' * 64)
        h.after_select = changed
        self.refused_pre_attempt(h, 'OR_STAGE_A_PIN_CHANGED')
        self.assertEqual(h.guard_children, [])

    def test_claim_bytes_differing_from_the_producer_pin_start_no_reader(self):
        h = GuardHarness(self)
        h.claim_path.write_bytes(FAKE_CLAIM + b'# changed after pinning\n')
        self.refused_pre_attempt(h, 'OR_STAGE_A_PIN_CHANGED')
        self.assertEqual(h.guard_children, [])
        self.assertFalse(h.log.exists())

    def test_claim_located_elsewhere_than_the_owner_starts_no_reader(self):
        h = GuardHarness(self)
        other = h.dir / 'other-claim.py'
        other.write_bytes(FAKE_CLAIM)
        h.grant['producer_pins']['claim'] = h.pin(other)
        self.refused_pre_attempt(h, 'OR_STAGE_A_DEPENDENCY_LOCATION')
        self.assertEqual(h.guard_children, [])

    def test_child_memory_refusal_surfaces_unchanged_before_and_after_the_marker(self):
        h = GuardHarness(self, mode='memory')
        with self.assertRaises(RotationError) as caught:
            h.run()
        self.assertEqual(str(caught.exception),
                         'process peak memory exceeds frozen bound; no publication authorised')
        self.assertFalse(h.attempt.exists())
        self.assert_reader_gone(h)
        # From the fourth read (the first check after the one-shot marker): a spent attempt, as observed live.
        h = GuardHarness(self, mode='memory', start=4)
        with self.assertRaises(RotationError) as caught:
            h.run()
        self.assertIs(type(caught.exception), RotationError)
        self.assertEqual(str(caught.exception),
                         'process peak memory exceeds frozen bound; no publication authorised')
        sidecar = h.sidecar_value()
        self.assertEqual((sidecar['stage'], sidecar['refusal']), ('FAILED_AFTER_ATTEMPT', 'RotationError'))
        self.assertEqual(sidecar['initial_guard_reader'], {'spawned': True, 'reads': 4})
        self.assertEqual(h.popen_calls, [])  # Refused before the pre-server read: the image never ran.
        self.assert_reader_gone(h)

    def test_changed_snapshot_is_the_existing_binding_refusal(self):
        h = GuardHarness(self, mode='changed')
        with self.assertRaisesRegex(ValueError, '^OR_STAGE_A_INITIAL_BINDING_CHANGED$'):
            h.run()
        self.assert_reader_gone(h)

    def test_snapshot_for_another_claim_identity_refuses(self):
        h = GuardHarness(self, mode='other_identity')
        with self.assertRaisesRegex(ValueError, '^OR_STAGE_A_INITIAL_GUARD_READER$'):
            h.run()
        self.assertEqual(h.profiles.call_count, 0)  # Refused before the parent used the foreign predecessor.
        self.assert_reader_gone(h)

    def test_reader_failures_refuse_with_the_static_code_and_kill_the_child(self):
        for mode, start in (('hang', 1), ('exit', 1), ('malformed', 1), ('oversize', 1), ('lookup', 1),
                            ('hang', 5), ('exit', 6)):
            with self.subTest(mode=mode, start=start):
                h = GuardHarness(self, mode=mode, start=start)
                started = time.monotonic()
                with mock.patch.object(h.module, 'INITIAL_GUARD_READ_SECONDS', 1.5), \
                        mock.patch.object(h.module, 'INITIAL_GUARD_REPLY_BYTES', 4096):
                    with self.assertRaisesRegex(ValueError, '^OR_STAGE_A_INITIAL_GUARD_READER$'):
                        h.run()
                elapsed = time.monotonic() - started
                self.assertLess(elapsed, 30)
                if mode == 'hang':
                    self.assertGreaterEqual(elapsed, 1.5)
                child = self.assert_reader_gone(h)
                self.assertEqual({int(line[1]) for line in h.lines('read')}, {child.pid})
                self.assertEqual(len(h.lines('read')), start)  # Never retried, never restarted.
                if start > 4:  # After the marker: a spent attempt with the reader's record.
                    sidecar = h.sidecar_value()
                    self.assertEqual((sidecar['stage'], sidecar['refusal']), ('FAILED_AFTER_ATTEMPT', 'ValueError'))
                    self.assertEqual(sidecar['initial_guard_reader'], {'spawned': True, 'reads': start})
                    self.assertTrue(all(process.poll() is not None for process in h.children))
                else:
                    self.assertFalse(h.attempt.exists())

    def test_exception_in_the_with_body_kills_the_child(self):
        h = GuardHarness(self)
        with self.assertRaisesRegex(RuntimeError, 'body failed'):
            with h.launched():
                self.assertIsNone(h.guard_children[0][2].poll())
                raise RuntimeError('body failed')
        self.assert_reader_gone(h)

    def test_grant_watchdog_kills_the_child_inside_the_with_body(self):
        h = GuardHarness(self)
        h.source.operation_deadline_v1 = time.monotonic() + 8
        observed = {}
        with contextlib.suppress(Exception):  # The host is killed too; only the reader's fact is asserted.
            with h.launched():
                child = h.guard_children[0][2]
                observed['alive_at_yield'] = child.poll() is None
                deadline = time.monotonic() + 20
                while child.poll() is None and time.monotonic() < deadline:
                    time.sleep(0.05)
                observed['killed_in_body'] = child.poll() is not None
        self.assertEqual(observed, {'alive_at_yield': True, 'killed_in_body': True})
        self.assert_reader_gone(h)

    def test_grant_watchdog_kills_the_child_when_killing_the_host_fails(self):
        h = GuardHarness(self)
        h.source.operation_deadline_v1 = time.monotonic() + 8
        observed = {}

        def refuse_kill():
            raise OSError('constructed host kill failure')
        with contextlib.suppress(Exception):
            with h.launched():
                child, host = h.guard_children[0][2], h.children[-1]
                host.poll, host.kill = (lambda: None), refuse_kill  # The watchdog meets a failing host kill first.
                try:
                    deadline = time.monotonic() + 20
                    while child.poll() is None and time.monotonic() < deadline:
                        time.sleep(0.05)
                    observed['killed_in_body'] = child.poll() is not None
                finally:
                    del host.poll, host.kill
        self.assertEqual(observed, {'killed_in_body': True})
        self.assert_reader_gone(h)

    def test_exit_is_bounded_while_a_descendant_holds_the_reply_pipe(self):
        h = GuardHarness(self, mode='grandchild')
        pid_file = h.dir / 'owners' / 'grandchild.pid'

        def kill_grandchild():  # Runs before the harness cleanup closes the child's stdout.
            if pid_file.exists():
                with contextlib.suppress(OSError):
                    os.kill(int(pid_file.read_text()), 9)
        self.addCleanup(kill_grandchild)
        with h.launched():
            grandchild = int(pid_file.read_text())
            self.assertTrue(process_alive(grandchild))
            exiting = time.monotonic()
        self.assertLess(time.monotonic() - exiting, 10)
        self.assert_reader_gone(h)
        self.assertTrue(process_alive(grandchild))  # Still holding the pipe: the bound, not EOF, ended the close.

    def test_expired_window_before_the_first_read_spawns_no_reader(self):
        for case in ('grant', 'outside_owner'):
            with self.subTest(case=case):
                h = GuardHarness(self)
                if case == 'grant':
                    h.grant['expires_at_ms'] = time.time_ns() // 1_000_000 - 1000
                else:  # A long grant; the outside owner's deadline has already passed.
                    h.source.operation_deadline_v1 = time.monotonic() - 1
                with self.assertRaisesRegex(ValueError, '^OR_STAGE_A_INITIAL_GUARD_READER$'):
                    h.run()
                self.assertEqual(h.guard_children, [])
                self.assertFalse(h.log.exists())
                self.assertFalse(h.attempt.exists())

    def test_outside_owner_deadline_bounds_the_first_read(self):
        h = GuardHarness(self, mode='hang')
        h.source.operation_deadline_v1 = time.monotonic() + 2  # Long grant, 60 s per-read bound unchanged.
        started = time.monotonic()
        with self.assertRaisesRegex(ValueError, '^OR_STAGE_A_INITIAL_GUARD_READER$'):
            h.run()
        self.assertLess(time.monotonic() - started, 15)
        self.assert_reader_gone(h)
        self.assertEqual(len(h.lines('read')), 1)

    def test_request_write_time_is_inside_the_read_bound(self):
        h = GuardHarness(self, mode='hang')
        spawn = h.guard_popen

        class SlowFlush:
            def __init__(self, stream):
                self.stream = stream

            def write(self, data):
                return self.stream.write(data)

            def flush(self):
                time.sleep(4)
                self.stream.flush()

            def close(self):
                self.stream.close()

            @property
            def closed(self):
                return self.stream.closed

        def slow_popen(argv, **options):
            child = spawn(argv, **options)
            child.stdin = SlowFlush(child.stdin)
            return child
        h.guard_popen = slow_popen
        started = time.monotonic()
        with mock.patch.object(h.module, 'INITIAL_GUARD_READ_SECONDS', 2.0):
            with self.assertRaisesRegex(ValueError, '^OR_STAGE_A_INITIAL_GUARD_READER$'):
                h.run()
        self.assertLess(time.monotonic() - started, 5.5)  # 4 s flush + a fresh 2 s wait would be >= 6 s.
        self.assert_reader_gone(h)

    def test_unrequested_stale_or_non_object_replies_refuse(self):
        for mode in ('double', 'wrong_number', 'null'):
            with self.subTest(mode=mode):
                h = GuardHarness(self, mode=mode)
                with mock.patch.object(h.module, 'INITIAL_GUARD_READ_SECONDS', 10.0):
                    with self.assertRaisesRegex(ValueError, '^OR_STAGE_A_INITIAL_GUARD_READER$'):
                        h.run()
                child = self.assert_reader_gone(h)
                self.assertEqual({int(line[1]) for line in h.lines('read')}, {child.pid})
                # double: read 1 takes the first of two replies; read 2 refuses (queued extra line before its
                # request, or the stale echo after it). wrong_number and null refuse on read 1.
                self.assertIn(len(h.lines('read')), (1, 2) if mode == 'double' else (1,))
                self.assertEqual(h.profiles.call_count, 1 if mode == 'double' else 0)

    def test_child_refuses_claim_bytes_other_than_the_pinned_digest_before_compiling(self):
        module = load(PATH, 'compat_start_guard_child')
        folder = Path(tempfile.mkdtemp(prefix='guard-child-')).resolve()
        self.addCleanup(shutil.rmtree, folder, True)
        claim, marker = folder / 'claim.py', folder / 'executed.marker'
        claim.write_bytes(b'from pathlib import Path\n'
                          b'Path(__file__).with_name("executed.marker").write_text("ran")\n'
                          b'def discover(controller):\n    return {}\n'
                          b'def resolve_pre_pointer_guards(context):\n    return {"read": True}\n'
                          b'def canonical(value):\n    import json\n    return json.dumps(value).encode()\n')

        def exchange(pinned, request=b'R 1\n'):
            return subprocess.run([sys.executable, '-I', '-B', '-c', module._GUARD_CHILD_CODE, str(claim), 'ctl',
                                   pinned], input=request, capture_output=True, timeout=60, cwd=str(folder)).stdout
        fields = exchange('0' * 64).split(b' ')
        self.assertEqual(fields[:4], [b'ERR', b'1', b'X', b'ClaimBytesChanged'])
        self.assertFalse(marker.exists())  # The differing bytes never ran.
        digest = hashlib.sha256(claim.read_bytes()).hexdigest()
        self.assertEqual(exchange(digest, b'R\n'), b'')  # An unnumbered request gets no reply.
        self.assertEqual(exchange(digest, b'R 7\n'), b'OK 7 ' + base64.b64encode(b'{"read": true}') + b'\n')
        self.assertTrue(marker.exists())  # Control: the pinned bytes load and serve.

    def test_direct_check_without_a_bound_reader_refuses_a_module_owner(self):
        module = load(PATH, 'compat_start_unbound')
        owner = types.ModuleType('claim_like')
        owner.resolve_pre_pointer_guards = lambda context: self.fail('read in process')
        with self.assertRaisesRegex(ValueError, '^OR_STAGE_A_INITIAL_GUARD_READER$'):
            module._initial_guard_snapshot(owner, {})


if __name__ == '__main__':
    unittest.main()
