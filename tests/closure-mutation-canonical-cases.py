#!/usr/bin/env python3
"""#313 mapped/unmapped live-return dependency on the existing canonical owner.

Only the already qualified disposable canonical fixture lifecycle is used on CI.
No mutation producer executes. Actual canonical selection is neither stubbed nor
instrumented. Unsupported native setup is a hard failure, never an acceptance.
Complete scoped inputs/results/owner objects are emitted before fixture cleanup.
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
import subprocess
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

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def inventory(root):
    return {path.relative_to(root).as_posix(): sha(path.read_bytes())
            for path in sorted(root.rglob('*')) if path.is_file() and not path.is_symlink()}

def emit_bundle(fixture, entries, complete=True):
    """Preserve exact bounded bytes in authenticated CI logs before cleanup."""
    manifest = {'schema': 'implementaudit.inert-evidence-manifest.v1',
                'lane': '313-canonical', 'fixture': fixture,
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
    receipt = {'schema': 'implementaudit.inert-evidence-receipt.v1', 'lane': '313-canonical',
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

reader = load('mutation_canonical_reader_fixture', 'fixtures/canonical-state-rotation/canonical_reader_test.py')
records = load('mutation_canonical_record_fixture', 'tests/closure-mutation-residue-cases.py')
# Temporary diagnostic reuse: importing this module defines its test/observer
# helpers; it does not execute its suite or create another native fixture.
command_observer = load('mutation_canonical_owned_command_observer', 'tests/closure-deferral-canonical-cases.py')

class MutationCanonicalTests(reader.CanonicalReaderTests):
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
        for name in ('tests/closure-mutation-canonical-cases.py', 'tests/closure-mutation-residue-cases.py',
                     'tests/closure-deferral-canonical-cases.py', 'tests/closure-deferral-resolution-cases.py',
                     'tests/nonterminal-yield-cases.py', 'fixtures/canonical-state-rotation/canonical_reader_test.py',
                     'fixtures/canonical-state-rotation/protected_projection_v2_test.py',
                     'fixtures/canonical-state-rotation/v2/source.json',
                     'fixtures/controller-initialization/author_checkpoint.py'):
            raw = (ROOT / name).read_bytes()
            producers[name] = {'bytes': len(raw), 'sha256': sha(raw)}
        entries['producer-manifest.json'] = (json.dumps({'source_head': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(), 'files': producers},
                                                       sort_keys=True, indent=2) + '\n').encode()
        entries['preparation.json'] = (json.dumps(getattr(self, 'preparation', []), indent=2) + '\n').encode()
        collect(self.repo / 'constructed-inputs', 'constructed-inputs')
        if (self.repo / 'app.txt').is_file():
            entries['target/app.txt'] = (self.repo / 'app.txt').read_bytes()
            entries['target/physical-identity.json'] = (json.dumps(records.producer_identity(self.repo / 'app.txt'), indent=2) + '\n').encode()
        if (self.repo / 'parked-map-input').is_file():
            entries['retained-unrestored-map-input.bin'] = (self.repo / 'parked-map-input').read_bytes()
        if hasattr(self, 'transaction_info'):
            entries['current-subject.json'] = (json.dumps(records.measured_subject(self.transaction_info), indent=2) + '\n').encode()
            entries['current-tx-custody.json'] = (json.dumps(records.custody_identities(Path(self.transaction_info['tx'])), indent=2) + '\n').encode()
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
        target = self.repo / 'app.txt'
        target_before_bytes = target.read_bytes()
        before['target'] = {'identity': records.producer_identity(target),
                            'byte_length': len(target_before_bytes), 'sha256': sha(target_before_bytes),
                            'bytes_hex': target_before_bytes.hex()}
        before['authority_refs'] = self.git('for-each-ref', '--format=%(refname) %(objectname)', 'refs/implementaudit')
        result, owner_observation = command_observer.observed_command(command, self.repo)
        self.owner_observations.append({'case': name, 'trace': owner_observation})
        print('closure-mutation-owner-observation: ' + json.dumps({
            'case': name, 'complete': owner_observation['complete'],
            'command_elapsed_seconds': owner_observation.get('command_elapsed_seconds'),
            'process_count': len(owner_observation.get('processes', [])),
            'errors': owner_observation.get('errors', [])}, sort_keys=True), flush=True)
        after = {name_root: inventory(path) for name_root, path in
                 [('inputs', self.run), ('selected', self.output), ('source', self.scripts.parent)]}
        target_after_identity = records.producer_identity(target)
        target_after_bytes = target.read_bytes() if target_after_identity.get('kind') == 'regular' else None
        after['target'] = {'identity': target_after_identity,
                           'byte_length': len(target_after_bytes) if target_after_bytes is not None else None,
                           'sha256': sha(target_after_bytes) if target_after_bytes is not None else None,
                           'bytes_hex': target_after_bytes.hex() if target_after_bytes is not None else None}
        after['authority_refs'] = self.git('for-each-ref', '--format=%(refname) %(objectname)', 'refs/implementaudit')
        record = {'case': name, 'expected_admission': want, 'exit': result.returncode,
                  'command': list(map(str, command)), 'cwd': str(self.repo),
                  'stdout': result.stdout.decode('utf-8', 'replace'), 'stderr': result.stderr.decode('utf-8', 'replace'),
                  'before': before, 'after': after, 'unchanged': before == after}
        self.observations.append(record)
        print('closure-mutation-canonical-control: ' + json.dumps({key: record[key] for key in
              ('case', 'expected_admission', 'exit', 'stdout', 'stderr', 'unchanged')}, sort_keys=True), flush=True)
        self.assertEqual(before['target']['identity'], self.target_before, name + ': target differed before receiving')
        self.assertEqual(after['target']['identity'], self.target_before, name + ': target identity changed')
        self.assertEqual(target_before_bytes, target_after_bytes, name + ': target bytes changed')
        self.assertEqual(before, after, name + ': consumed source/input mutation')
        self.assertEqual(result.returncode == 0, want, name + '\n' + record['stdout'] + record['stderr'])
        if sys.platform.startswith('linux'):
            self.assertTrue(owner_observation['complete'], name + ': incomplete owner diagnostic capture')
        if diagnostic:
            self.assertIn(diagnostic, record['stderr'], name + ': wrong refusing owner')
        if terminal and want:
            disposition = json.loads(record['stdout'].splitlines()[-1])
            self.assertEqual(disposition['authority'], 'NONE')
            self.assertIs(disposition['effect_authority'], False)
        CONTROLS.append(name)


    def prepare(self):
        self.preparation = []
        claim_before = (self.run / '.claimed').read_bytes()
        out = self.repo / 'constructed-inputs'; out.mkdir()
        records.terminal_profile(self.repo, self.run, out)
        self.assertEqual((self.run / '.claimed').read_bytes(), claim_before)
        target = self.repo / 'app.txt'
        self.assertFalse(target.exists())
        target.write_bytes(b'Hello\n')  # Initial fixture data only.
        self.target_before = records.producer_identity(target)
        phase = self.write_phase()
        phase_bytes = phase.read_bytes().replace(b'- [ ]', b'- [x]').replace(b'Status recorded here.', b'Status: done')
        phase.write_bytes(phase_bytes)
        argv = ['bash', self.scripts / 'validate-phase.sh', '--mutation-authority', phase,
                '--phase', '1', '--step', '1', '--repo-root', self.repo, '--run-root', self.run]
        result = reader.command(argv, self.repo)
        self.preparation.append({'command': list(map(str, argv)), 'cwd': str(self.repo), 'exit': result.returncode,
                                 'stdout': result.stdout.decode(), 'stderr': result.stderr.decode()})
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        projection = json.loads(result.stdout)
        raw = records.canonical(records.no_change_record(self.repo, self.run, projection)) + b'\n'
        capture = self.run / 'captures/no-change.json'; capture.parent.mkdir(); capture.write_bytes(raw)
        closure = self.run / 'closure.md'
        declaration = ('mutation-return: constructed-no-change | evidence-file: captures/no-change.json'
            ' | evidence-sha256: ' + sha(raw) + ' | exit: 0\n')
        closure.write_text(closure.read_text() + declaration)
        (self.run / 'closure-unmapped-return.md').write_text(
            closure.read_text().replace('captures/no-change.json', 'captures/unmapped-no-change.json'))
        self.evidence = []
        self.resolution = self.make_real_generation(native=True, native_status='DONE',
                                                   extra_artifacts={'phases/phase-1.md': phase_bytes})
        selected = self.read('--native-guards')
        self.preparation.append({'command': ['read-canonical-pair.py', '--native-guards'], 'exit': selected.returncode,
                                 'stdout': selected.stdout.decode(), 'stderr': selected.stderr.decode()})
        self.assertEqual(selected.returncode, 0, selected.stderr.decode())
        self.assertEqual((self.output / 'native-records/captures/no-change.json').read_bytes(), raw)
        # This exact capture exists at consumption but was omitted from the map.
        (self.run / 'captures/unmapped-no-change.json').write_bytes(raw)
        self.assertFalse((self.output / 'native-records/captures/unmapped-no-change.json').exists())

    def test_selected_live_return_dependency_is_required(self):
        self.prepare()
        self.control('mapped-no-change-direct', True)
        self.control('mapped-no-change-actual-terminal', True, terminal=True)
        self.control('unmapped-no-change-direct', True, closure='closure-unmapped-return.md')
        self.control('unmapped-no-change-actual-terminal', False, terminal=True,
                     closure='closure-unmapped-return.md', diagnostic='unsupported unmapped canonical record dependency')
        self.assertEqual(records.producer_identity(self.repo / 'app.txt'), self.target_before)

    def prepare_transaction(self, omit=None):
        self.preparation = []
        out = self.repo / 'constructed-inputs'; out.mkdir()
        claim_before = (self.run / '.claimed').read_bytes()
        records.terminal_profile(self.repo, self.run, out)
        self.assertEqual((self.run / '.claimed').read_bytes(), claim_before)
        target = self.repo / 'app.txt'; self.assertFalse(target.exists())
        target.write_bytes(b'Hello\n')  # Initial data, no mutation producer.
        self.target_before = records.producer_identity(target)
        (out / 'preimage.bin').write_bytes(b'hello\n')
        (out / 'candidate.bin').write_bytes(b'Hello\n')
        phase = self.write_phase()
        phase_bytes = phase.read_bytes().replace(b'- [ ]', b'- [x]').replace(b'Status recorded here.', b'Status: done')
        phase.write_bytes(phase_bytes)
        argv = ['bash', self.scripts / 'validate-phase.sh', '--mutation-authority', phase,
                '--phase', '1', '--step', '1', '--repo-root', self.repo, '--run-root', self.run]
        result = reader.command(argv, self.repo)
        self.preparation.append({'command': list(map(str, argv)), 'cwd': str(self.repo), 'exit': result.returncode,
                                 'stdout': result.stdout.decode(), 'stderr': result.stderr.decode()})
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        projection = json.loads(result.stdout)
        tid, tx = records.modeled_pending(self.repo, self.run, projection, out)
        info = {'out': str(out), 'repo': str(self.repo), 'run': str(self.run), 'tx': str(tx),
                'transaction_id': tid, 'claim_id': tid.split('-p')[0], 'phase_projection': projection}
        records.install_constructed_binding(info)
        self.transaction_info = info
        subject_before = records.measured_subject(info)
        candidates = {'transaction-result': tx / 'result.json',
                      'disposition-authority': self.run / 'resolution/owner-grant.txt',
                      'disposition-evidence': self.run / 'resolution/evidence.md'}
        omitted = candidates[omit] if omit else None
        parked = self.repo / 'parked-map-input'
        if omitted:
            before = records.producer_identity(omitted)
            omitted.rename(parked)  # Preserve exact original fixture inode/bytes.
            self.preparation.append({'omitted_native_dependency': omitted.relative_to(self.run).as_posix(),
                                     'original_physical_identity': before, 'scope': 'constructed map omission only'})
        self.evidence = []
        try:
            self.resolution = self.make_real_generation(native=True, native_status='DONE',
                                                       extra_artifacts={'phases/phase-1.md': phase_bytes})
            selected = self.read('--native-guards')
            self.preparation.append({'command': ['read-canonical-pair.py', '--native-guards'], 'exit': selected.returncode,
                                     'stdout': selected.stdout.decode(), 'stderr': selected.stderr.decode()})
            self.assertEqual(selected.returncode, 0, selected.stderr.decode())
        finally:
            # Even an unsupported factory must preserve the exact omitted input
            # before the inherited cleanup removes this disposable repository.
            if omitted and parked.exists():
                self.assertFalse(omitted.exists(), 'Original parked map input was unexpectedly replaced')
                parked.rename(omitted)
                self.assertEqual(records.producer_identity(omitted), before)
        if omitted:
            self.assertFalse((self.output / 'native-records' / omitted.relative_to(self.run)).exists())
        else:
            for path in list(tx.rglob('*')) + [candidates['disposition-authority'], candidates['disposition-evidence']]:
                if path.is_file():
                    self.assertEqual((self.output / 'native-records' / path.relative_to(self.run)).read_bytes(), path.read_bytes())
        self.assertEqual(records.measured_subject(info), subject_before,
                         'Factory setup changed the exact constructed disposition subject')
        self.preparation.append({'subject_sha256': sha(records.canonical(subject_before)),
                                 'subject_unchanged_after_restore': True, 'actual_owner_act': False,
                                 'mutation_producer_invoked': False})

    def test_mapped_constructed_transaction_disposition(self):
        self.prepare_transaction()
        self.control('mapped-discharged-transaction-direct', True)
        self.control('mapped-discharged-transaction-actual-terminal', True, terminal=True)
        self.assertEqual(records.producer_identity(self.repo / 'app.txt'), self.target_before)

    def test_unmapped_original_transaction_json(self):
        self.prepare_transaction('transaction-result')
        self.control('unmapped-transaction-result-direct', True)
        self.control('unmapped-transaction-result-actual-terminal', False, terminal=True,
                     diagnostic='unsupported unmapped canonical record dependency')

    def test_unmapped_disposition_source_grant(self):
        self.prepare_transaction('disposition-authority')
        self.control('unmapped-disposition-authority-direct', True)
        self.control('unmapped-disposition-authority-actual-terminal', False, terminal=True,
                     diagnostic='unsupported unmapped canonical record dependency')

    def test_unmapped_disposition_evidence(self):
        self.prepare_transaction('disposition-evidence')
        self.control('unmapped-disposition-evidence-direct', True)
        self.control('unmapped-disposition-evidence-actual-terminal', False, terminal=True,
                     diagnostic='unsupported unmapped canonical record dependency')



def main():
    global EVIDENCE_DIR
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence-dir', type=Path)
    args = parser.parse_args()
    if args.evidence_dir is not None:
        EVIDENCE_DIR = args.evidence_dir.resolve()
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=False)
    output = io.StringIO()
    names = ('test_selected_live_return_dependency_is_required', 'test_mapped_constructed_transaction_disposition',
             'test_unmapped_original_transaction_json', 'test_unmapped_disposition_source_grant',
             'test_unmapped_disposition_evidence')
    result = unittest.TextTestRunner(stream=output, verbosity=2, failfast=True).run(unittest.TestSuite(
        MutationCanonicalTests(name) for name in names))
    print(output.getvalue(), end='', file=sys.stdout, flush=True)
    if not result.wasSuccessful() or len(CONTROLS) != 12:
        raise SystemExit(1)
    print('closure-mutation-canonical-cases: ok (12 actual selected-canonical source-property controls; no historical effect claim)')


if __name__ == '__main__':
    main()
