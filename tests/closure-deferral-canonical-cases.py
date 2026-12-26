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
from pathlib import Path
import shutil
import sys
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
        emit_bundle(self._testMethodName, entries, complete=self.setup_error is None)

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
        # Before claim succeeds, self.run is unittest.TestCase.run.
        roots = [self.run] if 'run' in vars(self) else sorted((self.repo / '.IMPLEMENTAUDIT/runs').glob('*'))
        for number, run in enumerate(roots):
            if run.is_symlink():
                self.fail('unexpected aliased fixture root')
            if run.is_dir():
                collect(run, 'inputs/' + str(number))
        entries.update({'initial/' + name: raw for name, raw in self.initial_inputs.items()})
        if hasattr(self, 'output'):
            collect(self.output, 'selected')
        entries['results.json'] = (json.dumps(self.observations, indent=2) + '\n').encode()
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
        phase_bytes = phase_bytes.replace(b'Criteria results, mandatory command outputs, cleanliness readback recorded here.', b"- [pass] app.txt first line reads 'Hello': constructed greeting fixture first-line check")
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
        unsupported = diagnostic == 'unsupported unmapped canonical record dependency'
        expected_exit = 0 if want else (3 if unsupported else 1)
        self.assertEqual(result.returncode, expected_exit, name + '\n' + record['stdout'] + record['stderr'])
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
    print(runner_output.getvalue(), end='', file=sys.stdout, flush=True)
    if not result.wasSuccessful() or len(CONTROLS) != 10:
        raise SystemExit(1)
    print('closure-deferral-canonical-cases: ok (10 actual selected-canonical source-property controls; no real native occurrence claim)')


if __name__ == '__main__':
    main()
