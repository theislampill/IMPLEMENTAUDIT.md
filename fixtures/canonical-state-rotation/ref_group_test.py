#!/usr/bin/env python3
"""Fresh grouped ref observations preserve Git and physical checks."""
import os
import unittest
from unittest import mock

import windows_custody_test as windows


@unittest.skipUnless(os.name == 'nt', 'actual Windows ref custody required')
class RefGroup(unittest.TestCase):
    setUp = windows.GitObjectCustody.setUp
    git = windows.GitObjectCustody.git

    def population(self):
        self.first = self.git('hash-object', '-w', '--stdin', data=b'first').decode().strip()
        self.second = self.git('hash-object', '-w', '--stdin', data=b'second').decode().strip()
        self.refs = ['refs/implementaudit/current-generations/group-a',
                     'refs/implementaudit/current-generations/group-b']
        for ref, oid in zip(self.refs, (self.first, self.second)):
            self.git('update-ref', ref, oid)

    def read(self, scope, refs=None):
        self.assertTrue(callable(getattr(scope, 'refs', None)), 'grouped ref observation absent')
        return scope.refs(self.refs if refs is None else refs)

    def test_present_population_has_one_git_verification_and_no_value_cache(self):
        self.population()
        with self.custody.git_scope(self.repo, self.exe, self.env) as scope:
            original, calls = scope.read_command, []
            def observed(*args):
                calls.append(args)
                return original(*args)
            with mock.patch.object(scope, 'read_command', side_effect=observed):
                self.assertEqual(self.read(scope), dict(zip(self.refs, (self.first, self.second))))
            checks = [args for args in calls if args[0] == 'show-ref']
            self.assertEqual(len(checks), 1)
            self.git('update-ref', self.refs[0], self.second, self.first)
            self.assertEqual(self.read(scope), dict.fromkeys(self.refs, self.second))

    def test_packed_loose_override_and_exact_absence(self):
        self.population()
        self.git('pack-refs', '--all')
        self.git('update-ref', self.refs[0], self.second, self.first)
        absent = 'refs/implementaudit/current-generations/absent'
        with self.custody.git_scope(self.repo, self.exe, self.env) as scope:
            self.assertEqual(self.read(scope, self.refs + [absent]),
                             dict.fromkeys(self.refs, self.second) | {absent: None})

    def test_large_population_uses_bounded_fresh_groups(self):
        self.population()
        refs = ['refs/implementaudit/current-generations/group-' + str(index) for index in range(65)]
        self.git('update-ref', '--stdin', data=''.join('update ' + ref + ' ' + self.first + '\n'
                                                     for ref in refs).encode())
        with self.custody.git_scope(self.repo, self.exe, self.env) as scope:
            original, calls = scope.read_command, []
            def observed(*args):
                if args[0] == 'show-ref':
                    calls.append(args)
                return original(*args)
            with mock.patch.object(scope, 'read_command', side_effect=observed):
                self.assertEqual(self.read(scope, refs), dict.fromkeys(refs, self.first))
            self.assertEqual([len(args) - 3 for args in calls], [64, 1])

    def test_loose_change_after_git_observation_refuses(self):
        self.population()
        with self.custody.git_scope(self.repo, self.exe, self.env) as scope:
            original = scope.read_command
            def race(*args):
                result = original(*args)
                if args[0] == 'show-ref':
                    self.git('update-ref', self.refs[0], self.second, self.first)
                return result
            with mock.patch.object(scope, 'read_command', side_effect=race), self.assertRaises(OSError):
                self.read(scope)

    def test_packed_change_after_git_observation_refuses(self):
        self.population()
        self.git('pack-refs', '--all')
        packed = self.repo / '.git/packed-refs'
        original_bytes = packed.read_bytes()
        with self.custody.git_scope(self.repo, self.exe, self.env) as scope:
            original = scope.read_command
            def race(*args):
                result = original(*args)
                if args[0] == 'show-ref':
                    packed.write_bytes(original_bytes.replace(self.first.encode(), self.second.encode()))
                return result
            with mock.patch.object(scope, 'read_command', side_effect=race), self.assertRaises(OSError):
                self.read(scope)

    def test_symbolic_dangling_and_duplicate_packed_are_not_admitted(self):
        self.population()
        path = self.repo / '.git' / self.refs[0]
        original = path.read_bytes()
        for raw in (b'ref: refs/heads/main\n', b'9' * 40 + b'\n', b'not-an-oid\n'):
            path.write_bytes(raw)
            with self.subTest(raw=raw), self.custody.git_scope(self.repo, self.exe, self.env) as scope:
                with self.assertRaises(OSError):
                    self.read(scope)
        path.write_bytes(original)
        packed = self.repo / '.git/packed-refs'
        packed.write_bytes((self.first + ' ' + self.refs[0] + '\n').encode() * 2)
        with self.custody.git_scope(self.repo, self.exe, self.env) as scope, self.assertRaises(OSError):
            self.read(scope)

    def test_partial_duplicate_or_foreign_git_output_refuses(self):
        self.population()
        for body in ((self.first + ' ' + self.refs[0] + '\n').encode(),
                     ((self.first + ' ' + self.refs[0] + '\n') * 2).encode(),
                     (self.first + ' refs/heads/foreign\n').encode()):
            with self.subTest(body=body), self.custody.git_scope(self.repo, self.exe, self.env) as scope:
                original = scope.read_command
                def substitute(*args):
                    result = original(*args)
                    if args[0] == 'show-ref':
                        result.stdout = body
                    return result
                with mock.patch.object(scope, 'read_command', side_effect=substitute), self.assertRaises(OSError):
                    self.read(scope)


import contextlib
from pathlib import Path
import shutil
import subprocess
import tempfile


@unittest.skipUnless(os.name == 'posix', 'actual POSIX filesystem required')
class PosixRefGroup(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='commission03-posix-ref-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.rotate = windows.load('rotate-canonical-state')
        self.claim = windows.load('claim-run-rotation')
        self.original_run = subprocess.run
        self.git('init', '-q', '--object-format=sha1')
        self.first = self.git('hash-object', '-w', '--stdin', data=b'first').decode().strip()
        self.second = self.git('hash-object', '-w', '--stdin', data=b'second').decode().strip()
        self.refs = ['refs/implementaudit/current-generations/group-a',
                     'refs/implementaudit/current-generations/group-b']
        for ref, oid in zip(self.refs, (self.first, self.second)):
            self.git('update-ref', ref, oid)

    def git(self, *args, data=None, repo=None):
        result = self.original_run([self.rotate.git_executable_v1(), '-C', str(repo or self.repo), *args],
            input=data, capture_output=True, env=self.rotate.git_environment(), timeout=30)
        self.assertEqual(result.returncode, 0, (args, result.stderr.decode(errors='replace')))
        return result.stdout

    def read(self, refs=None, repo=None):
        return self.rotate.read_posix_ref_population(repo or self.repo, self.refs if refs is None else refs)

    @staticmethod
    def present_query(argv):
        return 'show-ref' in argv and '--verify' in argv and '--quiet' not in argv

    @contextlib.contextmanager
    def commands(self, after=None):
        calls = []
        def observed(argv, *args, **kwargs):
            result = self.original_run(argv, *args, **kwargs)
            calls.append((tuple(argv), kwargs.get('timeout')))
            if after is not None:
                after(argv, result)
            return result
        with mock.patch.object(subprocess, 'run', side_effect=observed):
            yield calls

    def test_present_population_is_one_bounded_git_witness_and_later_call_is_fresh(self):
        with self.commands() as calls:
            self.assertEqual(self.read(), dict(zip(self.refs, (self.first, self.second))))
        self.assertEqual(sum(self.present_query(argv) for argv, _ in calls), 1)
        self.assertTrue(calls)
        self.assertTrue(all(timeout == 30 for _, timeout in calls))
        self.git('update-ref', self.refs[0], self.second, self.first)
        self.assertEqual(self.read(), dict.fromkeys(self.refs, self.second))

    def test_mixed_packed_loose_and_distinct_owner_absence_semantics(self):
        tag = self.git('mktag', data=(
            'object ' + self.first + '\ntype blob\ntag population-peel\n'
            'tagger Fixture <fixture@example.invalid> 0 +0000\n\npeeled fixture\n'
        ).encode()).decode().strip()
        tag_ref = 'refs/tags/population-peel'
        self.git('update-ref', tag_ref, tag)
        self.git('pack-refs', '--all')
        self.assertIn((tag + ' ' + tag_ref + '\n^' + self.first + '\n').encode(),
                      (self.repo / '.git/packed-refs').read_bytes())
        self.git('update-ref', self.refs[0], self.second, self.first)
        missing = 'refs/implementaudit/current-generations/absent'
        expected = dict.fromkeys(self.refs, self.second) | {missing: None}
        self.assertEqual(self.read(self.refs + [missing]), expected)
        self.assertEqual(self.claim.read_refs(self.repo, self.refs + [missing]), expected)
        with self.assertRaises(self.rotate.RotationError):
            self.rotate._refs(self.repo, self.refs + [missing])
        self.assertEqual(self.rotate._refs(self.repo, self.refs), dict.fromkeys(self.refs, self.second))

    def test_population_and_argv_groups_are_bounded(self):
        for prefix in ('short-', 'p' * 190 + '/'):
            refs = ['refs/implementaudit/' + prefix + str(index) for index in range(65)]
            self.git('update-ref', '--stdin', data=''.join('update ' + ref + ' ' + self.first + '\n'
                                                        for ref in refs).encode())
            with self.commands() as calls:
                self.assertEqual(self.read(refs), dict.fromkeys(refs, self.first))
            groups = [argv[argv.index('--') + 1:] for argv, _ in calls if self.present_query(argv)]
            self.assertEqual([ref for group in groups for ref in group], refs)
            self.assertTrue(all(0 < len(group) <= 64 and sum(len(ref) + 1 for ref in group) <= 12000
                                for group in groups))
            if prefix == 'short-':
                self.assertEqual([len(group) for group in groups], [64, 1])
            else:
                self.assertGreater(len(groups), 1)

    def linked_worktree(self):
        self.git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                 'commit', '--allow-empty', '-qm', 'ref population fixture')
        linked = self.root / 'linked'
        self.git('worktree', 'add', '--detach', str(linked), 'HEAD')
        return linked

    def test_linked_worktree_reads_common_refs_and_preserves_head(self):
        linked = self.linked_worktree()
        self.assertEqual(self.read(repo=linked), dict(zip(self.refs, (self.first, self.second))))
        expected = dict(zip(self.refs, (self.first, self.second)))
        expected['HEAD'] = self.git('rev-parse', 'HEAD', repo=linked).decode().strip()
        self.assertEqual(self.claim.read_refs(linked, self.refs + ['HEAD']), expected)

    def test_linked_routing_file_replacement_after_git_refuses(self):
        linked = self.linked_worktree()
        path = linked / '.git'
        raw = path.read_bytes()
        changed = []
        def replace(argv, result):
            if self.present_query(argv) and not changed:
                changed.append(True)
                replacement = linked / 'routing-replacement'
                replacement.write_bytes(raw)
                os.replace(replacement, path)
        with self.commands(replace), self.assertRaises(OSError):
            self.read(repo=linked)
        self.assertEqual(changed, [True])

    def test_loose_change_after_semantic_read_refuses_and_next_call_is_fresh(self):
        changed = []
        def change(argv, result):
            if self.present_query(argv) and not changed:
                changed.append(True)
                self.git('update-ref', self.refs[0], self.second, self.first)
        with self.commands(change), self.assertRaises(OSError):
            self.read()
        self.assertEqual(changed, [True])
        self.assertEqual(self.read(), dict.fromkeys(self.refs, self.second))

    def test_packed_and_config_mutation_after_semantic_read_refuse(self):
        self.git('pack-refs', '--all')
        for name in ('packed-refs', 'config'):
            path = self.repo / '.git' / name
            original = path.read_bytes()
            changed = []
            def change(argv, result):
                if self.present_query(argv) and not changed:
                    changed.append(True)
                    raw = original.replace(self.first.encode(), self.second.encode()) if name == 'packed-refs' else original + b'\n# changed\n'
                    path.write_bytes(raw)
            try:
                with self.subTest(name=name), self.commands(change), self.assertRaises(OSError):
                    self.read()
                self.assertEqual(changed, [True])
            finally:
                path.write_bytes(original)

    def test_ref_parent_replacement_with_equal_bytes_refuses(self):
        parent = (self.repo / '.git' / self.refs[0]).parent
        retained = parent.with_name('retained-parent')
        changed = []
        def replace(argv, result):
            if self.present_query(argv) and not changed:
                changed.append(True)
                parent.rename(retained)
                shutil.copytree(retained, parent)
        with self.commands(replace), self.assertRaises(OSError):
            self.read()
        self.assertEqual(changed, [True])

    def test_symbolic_dangling_malformed_and_oversized_loose_refs_refuse(self):
        path = self.repo / '.git' / self.refs[0]
        original = path.read_bytes()
        for raw in (b'ref: refs/heads/main\n', b'9' * 40 + b'\n', b'not-an-oid\n',
                    original.rstrip(b'\n'), original + b'\n', b'x' * 4097):
            try:
                path.write_bytes(raw)
                with self.subTest(raw=raw[:45]), self.assertRaises(OSError):
                    self.read()
            finally:
                path.write_bytes(original)

    def test_symlink_and_hardlink_refs_refuse(self):
        path = self.repo / '.git' / self.refs[0]
        original = path.read_bytes()
        target = self.root / 'alias-target'
        target.write_bytes(original)
        for kind in ('symlink', 'hardlink'):
            path.unlink()
            if kind == 'symlink':
                path.symlink_to(target)
            else:
                os.link(target, path)
            try:
                with self.subTest(kind=kind), self.assertRaises(OSError):
                    self.read()
            finally:
                path.unlink()
                path.write_bytes(original)

    def test_malformed_duplicate_or_oversized_packed_population_refuses(self):
        path = self.repo / '.git/packed-refs'
        row = (self.first + ' ' + self.refs[0] + '\n').encode()
        for raw in (row * 2, row.rstrip(b'\n'), b'^' + b'0' * 40 + b'\n', b'bad\n',
                    row + b'^' + b'0' * 40 + b'\n^' + b'1' * 40 + b'\n'):
            path.write_bytes(raw)
            with self.subTest(raw=raw[:60]), self.assertRaises(OSError):
                self.read()
            path.unlink()
        with path.open('wb') as stream:
            stream.truncate(64 * 1024 * 1024 + 1)
        with self.assertRaises(OSError):
            self.read()

    def test_incomplete_duplicate_foreign_or_failed_git_witness_refuses(self):
        bodies = [(self.first + ' ' + self.refs[0] + '\n').encode(),
                  ((self.first + ' ' + self.refs[0] + '\n') * 2).encode(),
                  (self.first + ' refs/heads/foreign\n').encode(),
                  ((self.second + ' ' + self.refs[0] + '\n') + (self.second + ' ' + self.refs[1] + '\n')).encode()]
        for body in bodies + [None]:
            def substitute(argv, result):
                if self.present_query(argv):
                    if body is None:
                        result.returncode = 128
                        result.stdout = b''
                    else:
                        result.stdout = body
            with self.subTest(body=body), self.commands(substitute), self.assertRaises(OSError):
                self.read()

    def test_empty_ref_directory_races_repeat_the_entire_observation(self):
        linked = self.linked_worktree()
        missing = 'refs/implementaudit/continuity-invalidations/split-brain'
        parent = (self.repo / '.git' / missing).parent
        expected = dict(zip(self.refs, (self.first, self.second)))
        expected[missing] = None
        lstat = os.lstat
        for action in ('appear', 'vanish', 'after-git'):
            with self.subTest(action=action):
                parent.mkdir(exist_ok=True)
                if action == 'appear':
                    parent.rmdir()
                fired = []
                def change(path, *args, **kwargs):
                    if path == parent and not fired and action != 'after-git':
                        fired.append(True)
                        if action == 'appear':
                            # Real absence at discovery, real directory at acquisition.
                            try:
                                return lstat(path, *args, **kwargs)
                            finally:
                                parent.mkdir()
                        observed = lstat(path, *args, **kwargs)
                        parent.rmdir()
                        return observed
                    return lstat(path, *args, **kwargs)
                def after(argv, result):
                    if action == 'after-git' and not fired and '--quiet' in argv:
                        fired.append(True)
                        parent.rmdir()
                with self.commands(after) as calls, mock.patch.object(os, 'lstat', change):
                    self.assertEqual(self.read(list(expected), linked), expected)
                self.assertEqual(fired, [True])
                # A single successful observation visits the routing guard twice.
                self.assertGreaterEqual(sum('--git-common-dir' in argv for argv, _ in calls), 3)
                self.assertTrue(any(self.present_query(argv) for argv, _ in calls))
                self.assertTrue(any('--quiet' in argv and missing in argv for argv, _ in calls))

    def test_empty_directory_race_cannot_hide_a_changed_ref(self):
        missing = 'refs/implementaudit/continuity-invalidations/split-brain'
        parent = (self.repo / '.git' / missing).parent
        changed = []
        def after(argv, result):
            if '--quiet' in argv and missing in argv and not changed:
                parent.mkdir()
                self.git('update-ref', self.refs[0], self.second, self.first)
                changed.append(True)
        with self.commands(after), self.assertRaises(OSError):
            self.read([missing, *self.refs])
        self.assertEqual(changed, [True])

    def test_ref_directory_keeps_changing_or_supplies_real_ref(self):
        missing = 'refs/implementaudit/continuity-invalidations/split-brain'
        parent = (self.repo / '.git' / missing).parent
        for real in (False, True):
            with self.subTest(real=real):
                changed = []
                def after(argv, result):
                    if '--quiet' in argv and missing in argv:
                        changed.append(True)
                        if real:
                            self.git('update-ref', missing, self.first)
                        elif parent.exists():
                            parent.rmdir()
                        else:
                            parent.mkdir()
                with self.commands(after), self.assertRaises(OSError):
                    self.read(self.refs + [missing])
                if real:
                    self.assertEqual(len(changed), 1)
                    self.assertEqual(self.read([missing]), {missing: self.first})
                else:
                    self.assertEqual(len(changed), 3)
                    if parent.exists():
                        parent.rmdir()

    def test_absence_requires_the_exact_quiet_git_result(self):
        missing = 'refs/implementaudit/not-created/yet/absent'
        self.assertFalse((self.repo / '.git/refs/implementaudit/not-created').exists())
        self.assertEqual(self.read([missing]), {missing: None})
        appeared = []
        def appear(argv, result):
            if 'show-ref' in argv and '--quiet' in argv and not appeared:
                self.assertEqual((result.returncode, result.stdout), (1, b''))
                self.git('update-ref', missing, self.first)
                appeared.append(True)
        with self.commands(appear), self.assertRaises(OSError):
            self.read([missing])
        self.assertEqual(appeared, [True])
        self.assertEqual(self.read([missing]), {missing: self.first})
        self.git('update-ref', '-d', missing, self.first)
        for code, output in ((0, b''), (128, b''), (1, b'unexpected')):
            def substitute(argv, result):
                if 'show-ref' in argv and '--quiet' in argv:
                    result.returncode, result.stdout = code, output
            with self.subTest(code=code, output=output), self.commands(substitute), self.assertRaises(OSError):
                self.read([missing])

    def test_invalid_names_refuse_before_git_and_empty_population_is_inert(self):
        bad = ([self.refs[0], self.refs[0]], ['HEAD'], ['refs/heads/main'],
               ['refs/implementaudit/.hidden/x'], ['refs/implementaudit/ending.'],
               ['refs/implementaudit/a..b'], ['refs/implementaudit/a.lock/x'],
               ['refs/implementaudit/a//b'], ['refs/implementaudit/' + 'x' * 12000])
        with mock.patch.object(subprocess, 'run', side_effect=AssertionError('invalid request reached Git')):
            self.assertEqual(self.read([]), {})
            for refs in bad:
                with self.subTest(refs=refs), self.assertRaises(OSError):
                    self.read(refs)
        allowed = 'refs/implementaudit/component./child'
        self.git('update-ref', allowed, self.first)
        self.assertEqual(self.read([allowed]), {allowed: self.first})

    def test_query_timeout_refuses_without_returning_absence(self):
        seen = []
        def timeout(argv, *args, **kwargs):
            seen.append(kwargs.get('timeout'))
            raise subprocess.TimeoutExpired(argv, kwargs.get('timeout'))
        with mock.patch.object(subprocess, 'run', side_effect=timeout), self.assertRaises(OSError):
            self.read()
        self.assertEqual(seen, [30])

    def test_wrong_object_format_and_ref_backend_refuse(self):
        other = self.root / 'sha256'
        other.mkdir()
        self.git('init', '-q', '--object-format=sha256', repo=other)
        with self.assertRaises(OSError):
            self.read(repo=other)
        def substitute(argv, result):
            if 'config' in argv and 'extensions.refStorage' in argv:
                result.returncode, result.stdout = 0, b'reftable\n'
        with self.commands(substitute), self.assertRaises(OSError):
            self.read()


if __name__ == '__main__':
    unittest.main()
