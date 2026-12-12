#!/usr/bin/env python3
"""Real Git controls for the current-read POSIX routing adapter.

These are constructed disposable repositories, not native DG18 admission or a
canonical currentness award. The unchanged substrate performs each semantic
ref read. Transparent wrappers inject only named adverse changes after that
real read, and record actual command groups; no Git answer is fabricated.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest

sys.dont_write_bytecode = True
PARSER = argparse.ArgumentParser(add_help=False)
PARSER.add_argument('--repo-root', required=True, type=Path)
PARSER.add_argument('--evidence-directory', type=Path)
OPTIONS, UNIT_ARGS = PARSER.parse_known_args()
ROOT = OPTIONS.repo_root.resolve(strict=True)
SCRIPT = ROOT / 'skills/implementaudit/scripts/claim-run-rotation.py'
SPEC = importlib.util.spec_from_file_location('_dg18_current_ref_batch_claim', SCRIPT)
C = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = C
SPEC.loader.exec_module(C)
METHODS = (
    'test_inherited_reader_mixed_population_and_bounded_git_groups',
    'test_absent_and_nonexistent_object_are_distinguished',
    'test_loose_alias_special_and_malformed_inputs_refuse',
    'test_complete_packed_grammar_and_duplicate_guards_refuse',
    'test_real_loose_change_during_git_readback_refuses',
    'test_real_packed_change_during_git_readback_refuses',
    'test_config_alias_and_held_config_change_refuse',
    'test_linked_worktree_routing_and_held_routing_change',
    'test_active_scope_thread_and_fresh_adapter_lifetimes',
)


def pin(path):
    raw = path.read_bytes()
    return {'path':str(path), 'bytes':len(raw), 'sha256':hashlib.sha256(raw).hexdigest()}


@unittest.skipUnless(sys.platform == 'linux',
                     'Constructed Linux POSIX custody controls; no other host qualified')
class CurrentReadRefBatch(unittest.TestCase):
    def setUp(self):
        self.started, self.events = time.monotonic(), []
        self.sources = [pin(SCRIPT), pin(SCRIPT.with_name('canonical_custody.py'))]
        self.addCleanup(self.retain)
        parent = OPTIONS.evidence_directory
        if parent is not None:
            parent.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix='current-ref-batch-', dir=parent)
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name)
        self.repo = self.home / 'repo'
        self.repo.mkdir()
        C.git(self.repo, 'init', '-q')
        C.git(self.repo, '-c', 'user.name=DG18 fixture', '-c', 'user.email=fixture@example.invalid',
              'commit', '--allow-empty', '-q', '-m', 'constructed ref adapter subject')
        self.common = self.repo / '.git'
        self.oid = C.git(self.repo, 'hash-object', '-w', '--stdin', input_bytes=b'actual first blob\n').decode().strip()
        self.other = C.git(self.repo, 'hash-object', '-w', '--stdin', input_bytes=b'actual second blob\n').decode().strip()
        self.ref = 'refs/implementaudit/fixture/current-ref-batch'
        C.git(self.repo, 'update-ref', self.ref, self.oid)
        self.errors = (C.CustodyError, C.RotationError, OSError)

    def retain(self):
        import resource
        self.assertEqual([pin(SCRIPT), pin(SCRIPT.with_name('canonical_custody.py'))], self.sources)
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        record = {'schema':'dg18.current-read-posix-ref-batch-control.v1',
            'method':self._testMethodName, 'scope':'CONSTRUCTED_LINUX_REPOSITORIES_REAL_GIT_REF_OBSERVATIONS',
            'sources':self.sources, 'fixture':pin(Path(__file__)), 'events':self.events,
            'seconds':time.monotonic()-self.started, 'raw_peak_rss_kib':peak,
            'source_unchanged':True, 'native_qualification':False, 'model_turns':0, 'acceptance_awards':0}
        print(json.dumps(record, sort_keys=True), flush=True)
        if OPTIONS.evidence_directory is not None:
            target = OPTIONS.evidence_directory / (self._testMethodName + '.json')
            self.assertFalse(target.exists())
            target.write_text(json.dumps(record, sort_keys=True, indent=2) + '\n')
        self.assertIs(type(peak), int)
        self.assertGreater(peak, 0)
        self.assertLessEqual(peak, 65536)

    @contextlib.contextmanager
    def adapter(self, repo=None):
        selected_repo = self.repo if repo is None else repo
        with C._CUSTODY.git_scope(selected_repo, C.fixed_git(), C.git_environment()) as owner:
            selected = C._PosixCurrentGenerationRefScopeV1(owner)
            try:
                yield selected
            finally:
                held = list(selected.native_handles)
                selected.close()
                self.assertEqual(selected.native_handles, [])
                self.assertIsNone(selected.process)
                self.assertTrue(all(item.closed if isinstance(item, C.DirectoryPin)
                                    else item.fd is None and item.directory.closed for item in held))

    def observe(self, names=None, repo=None):
        with self.adapter(repo) as selected:
            return selected.refs([self.ref] if names is None else names)

    def refuses(self, operation, label):
        with self.assertRaises(self.errors) as caught:
            operation()
        self.events.append({'control':label, 'refusal':str(caught.exception)})

    def after_semantic_read(self, selected, effect):
        actual = selected.read_command
        called = []

        def observed(*args):
            answer = actual(*args)
            if args[:2] == ('show-ref', '--verify') and not called:
                self.assertEqual(answer.returncode, 0)
                called.append(list(args))
                effect()
            return answer

        selected.read_command = observed
        return called

    def test_inherited_reader_mixed_population_and_bounded_git_groups(self):
        base, adapter = C._CUSTODY.GitReadScope, C._PosixCurrentGenerationRefScopeV1
        for name in ('refs', 'ref', 'read_command', 'object', 'exchange', 'close'):
            self.assertIs(getattr(adapter, name), getattr(base, name))
        refs = ['refs/implementaudit/fixture/' + ('a' * 190) + f'-{number:03d}' for number in range(70)]
        C.git(self.repo, 'update-ref', '--stdin', input_bytes=''.join(
            f'update {ref} {self.oid}\n' for ref in refs).encode())
        C.git(self.repo, 'pack-refs', '--all', '--prune')
        C.git(self.repo, 'update-ref', refs[-1], self.other, self.oid)
        expected = {ref:self.oid for ref in refs}
        expected[refs[-1]] = self.other
        with self.adapter() as selected:
            actual, groups = selected.read_command, []

            def observed(*args):
                if args[:3] == ('show-ref', '--verify', '--'):
                    groups.append(list(args[3:]))
                return actual(*args)

            selected.read_command = observed
            self.assertEqual(selected.refs(refs), expected)
        self.assertGreaterEqual(len(groups), 3)
        self.assertEqual([ref for group in groups for ref in group], refs)
        self.assertTrue(all(0 < len(group) <= 64 and sum(len(name)+1 for name in group) <= 12001
                            for group in groups))
        self.assertTrue(C.git(self.repo, 'symbolic-ref', 'HEAD').startswith(b'refs/heads/'))
        C.git(self.repo, 'update-ref', refs[0], self.other, self.oid)
        expected[refs[0]] = self.other
        self.assertEqual(self.observe(refs), expected)
        self.events.append({'mixed_loose_packed_refs':len(refs), 'actual_git_group_sizes':list(map(len, groups)),
                            'ordinary_symbolic_head_preserved':True, 'fresh_later_change_observed':True})

    def test_absent_and_nonexistent_object_are_distinguished(self):
        absent = self.ref + '-absent'
        self.assertEqual(self.observe([self.ref, absent]), {self.ref:self.oid, absent:None})
        path = self.common / absent
        path.write_bytes(b'1' * 40 + b'\n')
        self.refuses(lambda:self.observe([absent]), 'well-formed ref to nonexistent Git object')
        self.events.append({'actual_distinct_git_absence_checked':True})

    def test_loose_alias_special_and_malformed_inputs_refuse(self):
        path = self.common / self.ref
        raw = path.read_bytes()
        backing = self.home / 'ref-backing'
        backing.write_bytes(raw)
        variants = ('symlink', 'hardlink', 'fifo', 'symbolic', 'no-lf', 'extra-line')
        for variant in variants:
            with self.subTest(variant=variant):
                path.unlink()
                try:
                    if variant == 'symlink':
                        path.symlink_to(backing)
                    elif variant == 'hardlink':
                        os.link(backing, path)
                    elif variant == 'fifo':
                        os.mkfifo(path)
                    else:
                        path.write_bytes({'symbolic':b'ref: refs/heads/master\n',
                            'no-lf':raw[:-1], 'extra-line':raw+raw}[variant])
                    self.refuses(self.observe, 'loose ' + variant)
                finally:
                    path.unlink()
                    path.write_bytes(raw)
        self.assertEqual(self.observe(), {self.ref:self.oid})

    def test_complete_packed_grammar_and_duplicate_guards_refuse(self):
        C.git(self.repo, 'pack-refs', '--all', '--prune')
        path = self.common / 'packed-refs'
        original = path.read_bytes()
        row = (self.oid + ' ' + self.ref + '\n').encode()
        variants = {'no-final-lf':row[:-1], 'crlf':row.replace(b'\n', b'\r\n'),
            'duplicate-selected':row+row, 'orphan-peeled':b'^'+self.oid.encode()+b'\n'+row,
            'repeated-peeled':row+(b'^'+self.oid.encode()+b'\n')*2,
            'malformed-unselected':row+b'not-an-object refs/other/ref\n'}
        try:
            for label, raw in variants.items():
                with self.subTest(variant=label):
                    path.write_bytes(raw)
                    self.refuses(self.observe, 'packed ' + label)
        finally:
            path.write_bytes(original)
        self.assertEqual(self.observe(), {self.ref:self.oid})

    def test_real_loose_change_during_git_readback_refuses(self):
        with self.adapter() as selected:
            called = self.after_semantic_read(selected,
                lambda:C.git(self.repo, 'update-ref', self.ref, self.other, self.oid))
            self.refuses(lambda:selected.refs([self.ref]), 'actual loose change after real semantic read')
            self.assertEqual(len(called), 1)
        self.assertEqual(self.observe(), {self.ref:self.other})

    def test_real_packed_change_during_git_readback_refuses(self):
        C.git(self.repo, 'pack-refs', '--all', '--prune')
        path = self.common / 'packed-refs'
        original = path.read_bytes()
        try:
            with self.adapter() as selected:
                called = self.after_semantic_read(selected,
                    lambda:path.write_bytes(original+b'# actual population changed\n'))
                self.refuses(lambda:selected.refs([self.ref]), 'actual packed bytes change after real semantic read')
                self.assertEqual(len(called), 1)
        finally:
            path.write_bytes(original)
        self.assertEqual(self.observe(), {self.ref:self.oid})

    def test_config_alias_and_held_config_change_refuse(self):
        path = self.common / 'config'
        raw = path.read_bytes()
        backing = self.home / 'config-backing'
        backing.write_bytes(raw)
        for variant in ('symlink', 'hardlink'):
            with self.subTest(variant=variant):
                path.unlink()
                try:
                    if variant == 'symlink':
                        path.symlink_to(backing)
                    else:
                        os.link(backing, path)
                    self.refuses(self.observe, 'routing config ' + variant)
                finally:
                    path.unlink()
                    path.write_bytes(raw)
        with self.adapter() as selected:
            called = self.after_semantic_read(selected,
                lambda:path.write_bytes(raw+b'\n# changed while routing held\n'))
            self.refuses(lambda:selected.refs([self.ref]), 'held config physical identity change')
            self.assertEqual(len(called), 1)
        self.assertEqual(self.observe(), {self.ref:self.oid})

    def test_linked_worktree_routing_and_held_routing_change(self):
        worktree = self.home / 'worktree'
        C.git(self.repo, 'worktree', 'add', '--detach', '-q', str(worktree), 'HEAD')
        self.assertEqual(self.observe(repo=worktree), {self.ref:self.oid})
        git_dir = Path(C.git(worktree, 'rev-parse', '--path-format=absolute', '--git-dir').decode().strip())
        for path in (worktree/'.git', git_dir/'commondir'):
            with self.subTest(routing_input=path.name):
                original = path.read_bytes()
                try:
                    with self.adapter(worktree) as selected:
                        called = self.after_semantic_read(selected,
                            lambda:path.write_bytes(original+b'\n'))
                        self.refuses(lambda:selected.refs([self.ref]), 'held routing ' + path.name + ' changed')
                        self.assertEqual(len(called), 1)
                finally:
                    path.write_bytes(original)
        self.assertEqual(self.observe(repo=worktree), {self.ref:self.oid})
        self.events.append({'actual_shared_common_dir':str(self.common), 'linked_worktree':True})

    def test_active_scope_thread_and_fresh_adapter_lifetimes(self):
        self.refuses(lambda:C._PosixCurrentGenerationRefScopeV1(None), 'no actual active owner scope')
        with C._CUSTODY.git_scope(self.repo, C.fixed_git(), C.git_environment()) as owner:
            foreign = C._CUSTODY.GitReadScope(self.repo, C.fixed_git(), C.git_environment())
            try:
                self.refuses(lambda:C._PosixCurrentGenerationRefScopeV1(foreign), 'equivalent foreign owner scope')
            finally:
                foreign.close()
            selected = C._PosixCurrentGenerationRefScopeV1(owner)
            errors = []

            def other_thread():
                try:
                    selected.refs([self.ref])
                except self.errors as exc:
                    errors.append(str(exc))

            try:
                worker = threading.Thread(target=other_thread)
                worker.start()
                worker.join(5)
                self.assertFalse(worker.is_alive())
                self.assertEqual(len(errors), 1)
                self.assertEqual(selected.refs([self.ref]), {self.ref:self.oid})
            finally:
                selected.close()
            later = C._PosixCurrentGenerationRefScopeV1(owner)
            self.assertIsNone(later.common)
            self.assertEqual(later.native_handles, [])
        try:
            self.refuses(lambda:later.refs([self.ref]), 'escaped actual owner scope')
        finally:
            later.close()
        self.events.append({'foreign_thread_refusal':errors[0], 'fresh_adapter_has_no_routing_cache':True})


if __name__ == '__main__':
    declared = tuple(name for name in CurrentReadRefBatch.__dict__ if name.startswith('test_'))
    if set(declared) != set(METHODS) or len(declared) != len(METHODS):
        raise SystemExit('closed current ref adapter method census changed')
    unittest.main(argv=[sys.argv[0], *UNIT_ARGS])
