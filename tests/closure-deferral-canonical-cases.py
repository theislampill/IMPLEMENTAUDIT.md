#!/usr/bin/env python3
"""#263 canonical consumer controls on the existing qualified fixture owner.

Unsupported setup is a hard failure. These constructed observations confer no
real native occurrence, owner authority, or whole-order acceptance.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import unittest
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = None
CONTROLS = []


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reader = load('deferral_canonical_reader_fixture', 'fixtures/canonical-state-rotation/canonical_reader_test.py')
records = load('deferral_canonical_record_fixture', 'tests/closure-deferral-resolution-cases.py')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def inventory(root):
    return {path.relative_to(root).as_posix(): sha(path.read_bytes())
            for path in sorted(root.rglob('*')) if path.is_file() and not path.is_symlink()}


class OwnedProcessObserver:
    """Linux diagnostics for only the child and descendants we just launched.

    This is an external observer. It does not alter production source, child
    arguments/environment, pipes, signals, or the owner's limits. Its CPU/load
    can perturb timing; this observation is not a repair for a past timeout.
    Sampling can miss a short-lived process; its timings are observed intervals,
    not exact exec/exit timestamps or a replacement for owner qualification.
    """
    interval = 0.05
    max_processes = 2048
    max_threads_per_process = 256
    max_cmdline_bytes = 65536
    max_total_cmdline_bytes = 2_000_000

    def __init__(self, pid):
        self.pid = pid
        self.started = time.monotonic()
        # The Popen child has not been reaped. Bind its start identity before
        # the observation thread can run beside communicate().
        self.root_start_ticks = self.identity(pid)['start_ticks']
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.watch, daemon=True)
        self.processes = {}
        self.total_cmdline_bytes = 0
        self.errors = []
        self.samples = 0
        self.cpu_seconds = 0

    @staticmethod
    def read(pid, member, limit):
        # Every PID comes from our Popen handle or a verified owned parent's
        # children file. No /proc census, environment, file descriptors, or
        # unrelated process data are read.
        with (Path('/proc') / str(pid) / member).open('rb') as handle:
            raw = handle.read(limit + 1)
        if len(raw) > limit:
            raise ValueError('owned process ' + member + ' exceeded diagnostic byte bound')
        return raw

    @classmethod
    def identity(cls, pid):
        raw = cls.read(pid, 'stat', 4096)
        head, separator, tail = raw.rpartition(b') ')
        fields = tail.split()
        if not separator or int(head.split(b' ', 1)[0]) != pid or len(fields) < 20:
            raise ValueError('malformed owned process identity')
        return {'pid': pid, 'start_ticks': int(fields[19]), 'ppid': int(fields[1]),
                'process_group': int(fields[2]), 'session': int(fields[3]),
                'state': fields[0].decode('ascii'),
                'user_ticks': int(fields[11]), 'system_ticks': int(fields[12])}

    def sample(self):
        queue = [(self.pid, None)]
        visited = set()
        while queue and not self.stop.is_set():
            pid, parent = queue.pop()
            if pid in visited:
                continue
            visited.add(pid)
            try:
                before = self.identity(pid)
                if parent is None and before['start_ticks'] != self.root_start_ticks:
                    raise ValueError('actual terminal PID no longer has its original start identity')
                if parent is not None:
                    actual_parent = self.identity(parent['pid'])
                    if (actual_parent['start_ticks'] != parent['start_ticks']
                            or before['ppid'] != parent['pid']):
                        continue  # Process exit/reparenting is an observation gap.
                raw = self.read(pid, 'cmdline', self.max_cmdline_bytes)
                # Children may be spawned by a nonleader thread. Enumerate
                # only tasks within this already-verified owned process,
                # never a census of /proc or unrelated process identities.
                children = []
                with os.scandir(Path('/proc') / str(pid) / 'task') as tasks:
                    for count, task in enumerate(tasks, 1):
                        if self.stop.is_set():
                            break
                        if count > self.max_threads_per_process or not task.name.isdigit():
                            raise ValueError('owned thread population exceeded diagnostic bound')
                        try:
                            raw_children = self.read(pid, 'task/' + task.name + '/children', 8192)
                        except FileNotFoundError:
                            # A thread may have exited. Only a still-identical
                            # leader lacking children is a capability failure.
                            if task.name != str(pid):
                                continue
                            retained = self.identity(pid)
                            if retained['start_ticks'] == before['start_ticks']:
                                raise ValueError('owned /proc children surface unavailable for live PID ' + str(pid))
                            continue
                        children.extend(raw_children.split())
                        if len(children) > self.max_processes:
                            raise ValueError('owned child population exceeded diagnostic bound')
                after = self.identity(pid)
                keys = ('pid', 'start_ticks', 'ppid', 'process_group', 'session')
                if any(before[key] != after[key] for key in keys):
                    continue
            except (FileNotFoundError, ProcessLookupError):
                continue  # Expected when a short-lived owned process exits.
            key = (pid, after['start_ticks'])
            if key not in self.processes:
                if len(self.processes) >= self.max_processes:
                    raise ValueError('owned process population exceeded diagnostic bound')
                self.processes[key] = {'identity': {name: after[name] for name in keys},
                                       'images': {}, 'samples': 0}
            row = self.processes[key]
            digest = sha(raw)
            stamp = round(time.monotonic() - self.started, 6)
            if digest not in row['images']:
                if self.total_cmdline_bytes + len(raw) > self.max_total_cmdline_bytes:
                    raise ValueError('owned command population exceeded diagnostic byte bound')
                self.total_cmdline_bytes += len(raw)
                row['images'][digest] = {
                    'argv': [item.decode('utf-8', 'backslashreplace') for item in raw.rstrip(b'\0').split(b'\0')],
                    'cmdline_base64': base64.b64encode(raw).decode('ascii'),
                    'cmdline_sha256': digest, 'cmdline_bytes': len(raw),
                    'first_seen_seconds': stamp, 'samples': 0}
            row['images'][digest].update(last_seen_seconds=stamp)
            row['images'][digest]['samples'] += 1
            row.setdefault('first_seen_seconds', stamp)
            row.update(last_seen_seconds=stamp, last_state=after['state'],
                       user_ticks=after['user_ticks'], system_ticks=after['system_ticks'])
            row['samples'] += 1
            for child in children:
                if not child.isdigit() or int(child) <= 0:
                    raise ValueError('malformed owned child PID')
                queue.append((int(child), after))
        self.samples += 1

    def watch(self):
        started_cpu = time.thread_time()
        try:
            while not self.stop.is_set():
                self.sample()
                self.stop.wait(self.interval)
        except Exception as error:
            self.errors.append(type(error).__name__ + ': ' + str(error))
        finally:
            self.cpu_seconds = time.thread_time() - started_cpu

    def finish(self):
        self.stop.set()
        self.thread.join(timeout=2)
        alive = self.thread.is_alive()
        errors = list(self.errors)
        if alive:
            errors.append('owned process observer did not stop within its diagnostic cleanup bound')
        elif not self.processes:
            errors.append('no owned process identity was observed')
        # Never traverse a dictionary which an unfinished sampler can mutate.
        # This is an explicit incomplete capture, not an empty successful tree.
        processes = [] if alive else [dict(row, images=list(row['images'].values()))
                                      for row in self.processes.values()]
        return {'schema': 'implementaudit.owned-process-observation.v1',
                'scope': 'external samples of this actual terminal child and its descendants; no owner authority',
                'platform': sys.platform, 'root_pid': self.pid,
                'root_start_ticks': self.root_start_ticks,
                'clock_ticks_per_second': os.sysconf('SC_CLK_TCK'),
                'sample_interval_seconds': self.interval, 'sample_count': self.samples,
                'observer_cpu_seconds': round(self.cpu_seconds, 6),
                'complete': not errors, 'errors': errors, 'snapshot_unavailable': alive,
                'limits': {'processes': self.max_processes, 'cmdline_bytes': self.max_cmdline_bytes,
                           'threads_per_process': self.max_threads_per_process,
                           'total_cmdline_bytes': self.max_total_cmdline_bytes},
                'processes': processes}


def observed_terminal_command(argv, cwd):
    # The qualified CI route is Linux. Other platforms still execute every
    # original assertion with the original command helper; no observation is
    # claimed when this Linux-only diagnostic surface is unavailable.
    if not sys.platform.startswith('linux'):
        return reader.command(argv, cwd), {'schema': 'implementaudit.owned-process-observation.v1',
            'platform': sys.platform, 'complete': False, 'unavailable': 'Linux /proc required'}
    # Match canonical_reader_test.command's invocation and environment exactly.
    # Only this actual terminal command uses Popen so its PID can be observed.
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('GIT_', 'IMPLEMENTAUDIT_'))}
    env.update(PYTHONDONTWRITEBYTECODE='1', LC_ALL='C')
    command = [str(value) for value in argv]
    started = time.monotonic()
    with subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=env) as process:
        observer = None
        try:
            observer = OwnedProcessObserver(process.pid)
            observer.thread.start()
        except Exception as error:
            observer = None
            trace = {'schema': 'implementaudit.owned-process-observation.v1',
                     'platform': sys.platform, 'root_pid': process.pid, 'complete': False,
                     'errors': ['observer setup: ' + type(error).__name__ + ': ' + str(error)],
                     'processes': []}
        try:
            try:
                stdout, stderr = process.communicate()
            except BaseException:
                process.kill()
                raise
            result = subprocess.CompletedProcess(command, process.poll(), stdout, stderr)
            command_elapsed = time.monotonic() - started
        finally:
            if observer is not None:
                trace = observer.finish()
    trace.update(elapsed_seconds=round(time.monotonic() - started, 6), exit=result.returncode,
                 command_elapsed_seconds=round(command_elapsed, 6),
                 command=command, cwd=str(cwd))
    return result, trace


def author_inputs(root, head):
    """Author ordinary records; canonical selection is obtained separately."""
    staging = root.parent / (root.name + '-record-inputs')
    records.base(staging)
    for path in sorted(staging.rglob('*')):
        if path.is_file():
            target = root / path.relative_to(staging)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes().replace(str(staging).encode(), str(root).encode()))
    shutil.rmtree(staging)  # Only this newly created fixture producer directory.
    closure = root / 'closure.md'
    closure.write_text(closure.read_text().replace(records.HEAD, head), encoding='utf-8')
    records.append_pair(root, cr=True)
    evidence = records.history(root, residual='item-a')
    (root / 'complete.txt').write_text('Current status: COMPLETE\n', encoding='utf-8')
    evidence.append('complete.txt')
    records.replace(root / 'STATE.md', '| Closure evidence | history.txt |',
                    '| Closure evidence | ' + ','.join(evidence) + ' |')
    text = closure.read_text()
    (root / 'closure-unmapped-authority.md').write_text(
        text.replace('authority-file: authority.txt', 'authority-file: unmapped/authority.txt'), encoding='utf-8')
    (root / 'closure-unmapped-resolution.md').write_text(
        text.replace('resolution-file: proof.txt', 'resolution-file: unmapped/resolution.txt')
            .replace('residual: item-a', 'residual: none'), encoding='utf-8')
    return evidence, {'unmapped/authority.txt': (root / 'authority.txt').read_bytes(),
                      'unmapped/resolution.txt': (root / 'proof.txt').read_bytes()}


def emit_bundle(fixture, entries, complete=True):
    """Preserve exact bounded bytes in authenticated CI logs before cleanup."""
    manifest = {'schema': 'implementaudit.inert-evidence-manifest.v1',
                'lane': '263-canonical', 'fixture': fixture,
                'scope': 'constructed inputs and actual consumer observations; no authority grant',
                'capture_complete': complete,
                'files': [{'path': name, 'bytes': len(raw), 'sha256': sha(raw)}
                          for name, raw in sorted(entries.items())]}
    entries = entries | {'manifest.json': (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, raw in sorted(entries.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, raw, compresslevel=9)
    raw = stream.getvalue()
    receipt = {'schema': 'implementaudit.inert-evidence-receipt.v1', 'lane': '263-canonical',
               'fixture': fixture, 'archive_format': 'zip', 'bytes': len(raw), 'sha256': sha(raw),
               'entry_count': len(entries), 'uncompressed_bytes': sum(map(len, entries.values())),
               'capture_complete': complete}
    print('COMMISSION03_INERT_EVIDENCE_BEGIN ' + json.dumps(receipt, sort_keys=True), flush=True)
    encoded = base64.b64encode(raw).decode('ascii')
    for offset in range(0, len(encoded), 100):
        print(encoded[offset:offset + 100], flush=True)
    print('COMMISSION03_INERT_EVIDENCE_END', flush=True)
    if EVIDENCE_DIR is not None:
        (EVIDENCE_DIR / (fixture + '.zip')).write_bytes(raw)
        (EVIDENCE_DIR / (fixture + '-receipt.json')).write_text(json.dumps(receipt, indent=2) + '\n')


class DeferralCanonicalTests(reader.CanonicalReaderTests):
    def setUp(self):
        self.observations = []
        self.owner_observations = []
        self.initial_inputs = {}
        self.setup_error = None
        try:
            super().setUp()
            self.initial_inputs = {path.relative_to(self.run).as_posix(): path.read_bytes()
                                   for path in sorted(self.run.rglob('*')) if path.is_file() and not path.is_symlink()}
        except Exception as error:
            self.setup_error = type(error).__name__ + ': ' + str(error)
            raise
        finally:
            # LIFO cleanup retains failure inputs too, before the original
            # fixture's registered TemporaryDirectory cleanup removes them.
            if hasattr(self, 'repo'):
                self.addCleanup(self.capture_evidence)

    def capture_evidence(self):
        entries = {}
        try:
            self.collect_evidence(entries)
        except Exception as error:
            entries['capture-error.txt'] = (type(error).__name__ + ': ' + str(error) + '\n').encode()
            emit_bundle(self._testMethodName, entries, complete=False)
            raise
        emit_bundle(self._testMethodName, entries)

    def collect_evidence(self, entries):
        def collect(directory, prefix):
            if not directory.exists():
                return
            for path in sorted(directory.rglob('*')):
                if path.is_symlink():
                    self.fail('unexpected aliased fixture evidence: ' + str(path))
                if path.is_file():
                    entries[prefix + '/' + path.relative_to(directory).as_posix()] = path.read_bytes()

        # Only the owned run inputs and reader output, never the repository or
        # .git/config, environment values, credentials, or unrelated directories.
        roots = [self.run] if hasattr(self, 'run') else sorted((self.repo / '.IMPLEMENTAUDIT/runs').glob('*'))
        for number, run in enumerate(roots):
            if run.is_dir():
                collect(run, 'inputs/' + str(number))
        entries.update({'initial/' + name: raw for name, raw in self.initial_inputs.items()})
        if hasattr(self, 'output'):
            collect(self.output, 'selected')
        entries['results.json'] = (json.dumps(self.observations, indent=2) + '\n').encode()
        entries['owner-process-observations.json'] = (json.dumps(self.owner_observations, indent=2) + '\n').encode()
        entries['setup.json'] = (json.dumps({'setup_error': self.setup_error, 'consumer_observations': len(self.observations),
                                           'resolution': getattr(self, 'resolution', None)}, indent=2) + '\n').encode()
        sources = {name: {'bytes': (self.repo / 'skills/implementaudit' / name).stat().st_size,
                          'sha256': digest}
                   for name, digest in inventory(self.repo / 'skills/implementaudit').items()}
        entries['source-manifest.json'] = (json.dumps(sources, sort_keys=True, indent=2) + '\n').encode()
        producers = {}
        for name in ('tests/closure-deferral-canonical-cases.py', 'tests/closure-deferral-resolution-cases.py',
                     'tests/nonterminal-yield-cases.py', 'fixtures/canonical-state-rotation/canonical_reader_test.py',
                     'fixtures/canonical-state-rotation/protected_projection_v2_test.py',
                     'fixtures/canonical-state-rotation/v2/source.json',
                     'fixtures/controller-initialization/author_checkpoint.py'):
            raw = (ROOT / name).read_bytes()
            producers[name] = {'bytes': len(raw), 'sha256': sha(raw)}
        entries['producer-manifest.json'] = (json.dumps({'source_head': records.HEAD, 'files': producers},
                                                       sort_keys=True, indent=2) + '\n').encode()
        ref_lines = self.git('for-each-ref', '--format=%(refname) %(objectname)', 'refs/implementaudit').splitlines()
        refs = {}
        for line in ref_lines:
            name, oid = line.split()
            self.assertIn(reader.CONTROLLER, name.split('/'), 'unrelated controller ref must not enter capture')
            refs[name] = oid
        entries['refs.json'] = (json.dumps(refs, sort_keys=True, indent=2) + '\n').encode()
        # Retention refs preserve the exact owner objects. Add only the three
        # objects of this fixture's one tracked input, not a repository archive.
        objects = set(refs.values())
        for expression in ('HEAD', 'HEAD^{tree}', 'HEAD:fixture.txt'):
            objects.add(self.git('rev-parse', expression))
        for oid in sorted(objects):
            self.assertRegex(oid, r'^[0-9a-f]{40}$')
            kind = self.git('cat-file', '-t', oid)
            self.assertIn(kind, {'blob', 'tree', 'commit'})
            result = reader.command(['git', 'cat-file', kind, oid], self.repo)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            actual = hashlib.sha1(kind.encode() + b' ' + str(len(result.stdout)).encode() + b'\0' + result.stdout).hexdigest()
            self.assertEqual(actual, oid, 'captured Git object changed')
            entries['objects/' + oid + '.' + kind] = result.stdout

    def prepare(self, wrong_selected=False):
        self.evidence, late = author_inputs(self.run, self.git('rev-parse', 'HEAD'))
        phase = self.write_phase()
        phase_bytes = phase.read_bytes().replace(b'- [ ]', b'- [x]').replace(b'Status recorded here.', b'Status: done')
        change = (lambda text: text.replace('| received-source-17 |', '| different-source |')) if wrong_selected else None
        self.resolution = self.make_real_generation(native=True, native_status='DONE', state_edit=change,
                                                   extra_artifacts={'phases/phase-1.md': phase_bytes})
        result = self.read('--native-guards')
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        for name in ('deferrals.jsonl', 'authority.txt', 'proof.txt', 'history.txt', 'complete.txt'):
            self.assertEqual((self.output / 'native-records' / name).read_bytes(), (self.run / name).read_bytes(), name)
        self.assertTrue((self.output / 'native-STATE.md').read_text().endswith(self.native_source['STATE']))
        shadow = self.native_source['STATE']
        shadow = shadow.replace('| different-source |', '| received-source-17 |') if wrong_selected else shadow.replace(
            '| received-source-17 |', '| different-source |')
        (self.run / 'STATE.md').write_text(shadow, encoding='utf-8')
        # Physically present at consumption, deliberately absent from the map.
        for name, raw in late.items():
            target = self.run / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            self.assertFalse((self.output / 'native-records' / name).exists())
        print('closure-deferral-canonical-fixture: ' + json.dumps({
            'fixture': self._testMethodName, 'resolution': self.resolution,
            'selected_state_sha256': sha((self.output / 'native-STATE.md').read_bytes()),
            'shadow_state_sha256': sha((self.run / 'STATE.md').read_bytes()),
            'ledger_sha256': sha((self.run / 'deferrals.jsonl').read_bytes())}, sort_keys=True), flush=True)

    def control(self, name, want, *, terminal=False, shadow=False, closure='closure.md', diagnostic=''):
        if terminal:
            command = ['bash', self.scripts / 'validate-run-root.sh', '--turn-disposition', 'TERMINAL_CLOSURE',
                       self.run, '--closure-record', self.run / closure]
        else:
            state = self.run / 'STATE.md' if shadow else self.output / 'native-STATE.md'
            command = ['bash', self.scripts / 'check-closure-surface.sh', self.run / closure, '--state-file', state]
        for name_evidence in self.evidence:
            command += ['--closure-evidence', self.run / name_evidence]
        before = {name_root: inventory(path) for name_root, path in
                  [('inputs', self.run), ('selected', self.output), ('source', self.scripts.parent)]}
        before['authority_refs'] = self.git('for-each-ref', '--format=%(refname) %(objectname)', 'refs/implementaudit')
        if terminal:
            result, owner_observation = observed_terminal_command(command, self.repo)
            self.owner_observations.append({'case': name, 'trace': owner_observation})
            print('closure-deferral-owner-observation: ' + json.dumps({
                'case': name, 'complete': owner_observation['complete'],
                'command_elapsed_seconds': owner_observation.get('command_elapsed_seconds'),
                'process_count': len(owner_observation.get('processes', [])),
                'errors': owner_observation.get('errors', [])}, sort_keys=True), flush=True)
        else:
            result = reader.command(command, self.repo)
        after = {name_root: inventory(path) for name_root, path in
                 [('inputs', self.run), ('selected', self.output), ('source', self.scripts.parent)]}
        after['authority_refs'] = self.git('for-each-ref', '--format=%(refname) %(objectname)', 'refs/implementaudit')
        record = {'case': name, 'expected_admission': want, 'exit': result.returncode,
                  'command': list(map(str, command)), 'cwd': str(self.repo),
                  'stdout': result.stdout.decode('utf-8', 'replace'), 'stderr': result.stderr.decode('utf-8', 'replace'),
                  'before': before, 'after': after, 'unchanged': before == after}
        self.observations.append(record)
        print('closure-deferral-canonical-control: ' + json.dumps({key: record[key] for key in
              ('case', 'expected_admission', 'exit', 'stdout', 'stderr', 'unchanged')}, sort_keys=True), flush=True)
        self.assertEqual(before, after, name + ': consumed source/input mutation')
        self.assertEqual(result.returncode == 0, want, name + '\n' + record['stdout'] + record['stderr'])
        if terminal and sys.platform.startswith('linux'):
            self.assertTrue(owner_observation['complete'], name + ': incomplete owner diagnostic capture')
        if diagnostic:
            self.assertIn(diagnostic, record['stderr'], name + ': wrong refusing owner')
        if terminal and want:
            disposition = json.loads(record['stdout'].splitlines()[-1])
            self.assertEqual(disposition['authority'], 'NONE')
            self.assertIs(disposition['effect_authority'], False)
        CONTROLS.append(name)

    def test_matching_selected_and_unmapped_dependencies(self):
        self.prepare()
        self.control('selected-matching-direct', True)
        self.control('wrong-shadow-direct', False, shadow=True, diagnostic='owner/policy')
        self.control('selected-matching-actual-terminal', True, terminal=True)
        self.control('unmapped-authority-direct', True, closure='closure-unmapped-authority.md')
        self.control('unmapped-authority-actual-terminal', False, terminal=True,
                     closure='closure-unmapped-authority.md', diagnostic='unsupported unmapped canonical record dependency')
        self.control('unmapped-resolution-direct', True, closure='closure-unmapped-resolution.md')
        self.control('unmapped-resolution-actual-terminal', False, terminal=True,
                     closure='closure-unmapped-resolution.md', diagnostic='unsupported unmapped canonical record dependency')

    def test_mismatching_selected_cannot_use_matching_shadow(self):
        self.prepare(wrong_selected=True)
        self.control('wrong-selected-direct', False, diagnostic='owner/policy')
        self.control('matching-shadow-direct', True, shadow=True)
        self.control('wrong-selected-actual-terminal', False, terminal=True, diagnostic='owner/policy')


def main():
    global EVIDENCE_DIR
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence-dir', type=Path, help='Also retain the exact emitted ZIP bundles locally; never changes qualification.')
    args = parser.parse_args()
    if args.evidence_dir is not None:
        EVIDENCE_DIR = args.evidence_dir.resolve()
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=False)
    # Explicit suite avoids inheriting/replaying the entire canonical campaign.
    names = ('test_matching_selected_and_unmapped_dependencies', 'test_mismatching_selected_cannot_use_matching_shadow')
    # Keep unittest's partial progress lines out of the marked stdout bundles.
    runner_output = io.StringIO()
    result = unittest.TextTestRunner(stream=runner_output, verbosity=2, failfast=True).run(
        unittest.TestSuite(DeferralCanonicalTests(name) for name in names))
    print(runner_output.getvalue(), end='', file=sys.stderr, flush=True)
    if not result.wasSuccessful() or len(CONTROLS) != 10:
        raise SystemExit(1)
    print('closure-deferral-canonical-cases: ok (10 actual selected-canonical source-property controls; no real native occurrence claim)')


if __name__ == '__main__':
    main()
