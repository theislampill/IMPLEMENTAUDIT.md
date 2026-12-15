#!/usr/bin/env python3
"""Real Windows filesystem discriminators; no modeled os.name or native credit."""
from __future__ import annotations

import ctypes
import errno
import signal
import time
import types
import importlib.util
import os
import random
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock
from types import SimpleNamespace

sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parents[2]
SCRIPTS = BASE / "skills/implementaudit/scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(os.name == "nt", "requires actual Windows handles and filesystem")
class WindowsCustody(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="r0039-windows-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.claim = load("claim-run-rotation")
        self.rotate = load("rotate-canonical-state")
        self.reader = load("read-canonical-pair")

    def test_all_three_owners_accept_real_directory(self):
        with self.claim.DirectoryPin(self.root) as pin:
            pin.verify()
        self.rotate.require_safe_directory_chain(self.root, self.root)
        path, handle = self.reader.directory(self.root)
        try:
            self.assertEqual(path, self.root)
        finally:
            if os.name == "nt":
                handle.close()
            else:
                os.close(handle)

    def test_retained_binary_file_and_hardlink_refusal(self):
        path = self.root / "input.bin"
        raw = b"a\r\n\x00\x1a\xffz"
        path.write_bytes(raw)
        with self.claim.PinnedFile(path) as pinned:
            self.assertEqual(pinned.read(), raw)
            with self.assertRaises(OSError):
                path.write_bytes(b"mutation")
        os.link(path, self.root / "alias.bin")
        with self.assertRaises((OSError, self.claim.RotationError)):
            self.claim.read_regular(path)

    def test_projection_output_is_exclusive_readonly_and_exact(self):
        path = self.root / "projection.bin"
        raw = b"exact\r\n\x1a\x00\xff"
        self.rotate.write_new_regular(path, raw, 0o444, custody_root=self.root)
        self.addCleanup(path.chmod, 0o666)
        data, info = self.rotate.read_regular(path, self.root, "projection", require_owner_write=False)
        self.assertEqual(data, raw)
        self.assertEqual(stat.S_IMODE(info.st_mode), 0o444)
        with self.assertRaises((OSError, self.rotate.RotationError)):
            self.rotate.write_new_regular(path, b"overwrite", 0o444, custody_root=self.root)
        self.assertEqual(path.read_bytes(), raw)

    def test_junction_ancestor_is_never_followed(self):
        target = self.root / "target"
        target.mkdir()
        alias = self.root / "junction"
        result = subprocess.run([os.environ.get("COMSPEC", r"C:\Windows\System32\cmd.exe"),
                                 "/d", "/c", "mklink", "/J", str(alias), str(target)],
                                capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.addCleanup(alias.rmdir)
        for action in (lambda: self.claim.DirectoryPin(alias),
                       lambda: self.rotate.require_safe_directory_chain(alias, self.root),
                       lambda: self.reader.directory(alias)):
            with self.assertRaises((OSError, ValueError, RuntimeError)):
                action()

    def test_lock_is_exclusive_and_released(self):
        path = self.root / "lock.gate"
        with self.claim.native_lock(path, blocking=False):
            with self.assertRaises((OSError, self.claim.RotationError)):
                with self.claim.native_lock(path, blocking=False):
                    self.fail("second owner acquired the held lock")
        with self.claim.native_lock(path, blocking=False):
            pass

    def test_windows_process_death_releases_lease_without_deleting_gate(self):
        path = self.root / 'process-owned.gate'
        script = '''import importlib.util,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location('owned_lock',sys.argv[1])
owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
with owner.native_lock(Path(sys.argv[2]),blocking=False):
 print('LOCKED',flush=True)
 sys.stdin.read(1)
'''
        child = subprocess.Popen([sys.executable, '-I', '-B', '-c', script,
                                  str(SCRIPTS / 'claim-run-rotation.py'), str(path)],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        lines = []
        reader = threading.Thread(target=lambda: lines.append(child.stdout.readline()), daemon=True)
        reader.start()
        try:
            reader.join(15)
            self.assertFalse(reader.is_alive(), 'owned lock process did not report readiness')
            self.assertIn(lines, ([b'LOCKED\n'], [b'LOCKED\r\n']))
            before = path.stat()
            with self.assertRaises((OSError, self.claim.RotationError)):
                with self.claim.native_lock(path, blocking=False):
                    self.fail('parent acquired a live child lease')
            child.kill()
            child.wait(timeout=10)
            self.assertIsNotNone(child.returncode)
            with self.claim.native_lock(path, blocking=False):
                pass  # Windows correctly denies reads through a different handle while locked.
            self.assertEqual(path.read_bytes(), b'\0')
            after = path.stat()
            self.assertEqual((before.st_dev, before.st_ino, before.st_size, before.st_nlink),
                             (after.st_dev, after.st_ino, after.st_size, after.st_nlink))
        finally:
            if child.poll() is None:
                child.kill()
            child.wait(timeout=10)
            for stream in (child.stdin, child.stdout, child.stderr):
                stream.close()
            reader.join(5)

    def test_native_memory_observation(self):
        self.rotate._check_memory_budget()

    def test_retained_directory_name_cannot_be_replaced_before_release(self):
        path = self.root / 'held-ancestor'
        path.mkdir()
        renamed = self.root / 'replacement'
        with self.claim.DirectoryPin(path) as held:
            with self.assertRaises(OSError):
                path.rename(renamed)
            held.verify()
        path.rename(renamed)
        self.assertTrue(renamed.is_dir())

    def test_actual_short_directory_alias_is_refused(self):
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.GetShortPathNameW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_ulong]
        k.GetShortPathNameW.restype = ctypes.c_ulong
        buffer = ctypes.create_unicode_buffer(32768)
        count = k.GetShortPathNameW(str(self.root), buffer, len(buffer))
        self.assertGreater(count, 0)
        if Path(buffer.value) == self.root:
            self.skipTest('this volume did not provide a distinct 8.3 alias')
        with self.assertRaises((OSError, self.claim.CustodyError)):
            self.claim.DirectoryPin(buffer.value)

    def test_native_preparation_reuse_enumerates_handles_before_owner_check(self):
        generation = self.root / 'state-generations/G0002'
        draft = generation / 'draft'
        draft.mkdir(parents=True)
        for name in ('STATE.md', 'ROADMAP.md', 'protected-state.json', 'draft-manifest.json'):
            (draft / name).write_bytes(b'constructed input')
        (generation / 'native-resume-owner-map.json').write_bytes(b'wrong owner map')
        with self.assertRaisesRegex(self.rotate.RotationError, 'derived owner map drift'):
            self.rotate._read_native_preparation(self.root, self.root, 'test', 'G0002', {}, {}, b'expected map', 'a' * 40)

    def test_snapshot_roundtrip_and_alias_refusal(self):
        files = {'STATE.md': b'exact\r\n\x00\x1a', 'native-records/sub/item.txt': b'paired evidence'}
        _, directory = self.reader.directory(self.root)
        try:
            self.reader.write_snapshot(directory, files)
            self.assertEqual(self.reader.snapshot_files(directory), files)
            with self.assertRaises((OSError, ValueError)):
                self.reader.write_snapshot(directory, {'../outside': b'refuse'})
        finally:
            directory.close()


class GitObjectCustody(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='r0039-object-')
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.claim = load('claim-run-rotation')
        self.custody = load('canonical_custody')
        self.exe, self.env = self.claim.fixed_git(), self.claim.git_environment()
        self.git('init', '-q')

    def git(self, *args, data=None):
        result = subprocess.run([self.exe, '-C', str(self.repo), *args], input=data,
                                capture_output=True, env=self.env, check=False)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        return result.stdout

    def test_exact_blob_reads_and_process_cleanup(self):
        raw = b'actual binary object\r\n\x00\x1a\xff'
        oid = self.git('hash-object', '-w', '--stdin', data=raw).decode().strip()
        processes = []
        original = self.custody.subprocess.Popen
        def observe_process(*args, **kwargs):
            process = original(*args, **kwargs)
            processes.append(process)
            return process
        with mock.patch.object(self.custody.subprocess, 'Popen', side_effect=observe_process):
            with self.custody.git_scope(self.repo, self.exe, self.env):
                for _ in range(3):
                    self.assertEqual(self.custody.read_object(self.repo, oid, 4096), raw)
                    self.assertTrue(all(p.poll() is not None for p in processes), 'Git cache survived a completed lookup')
        self.assertTrue(processes)
        self.assertTrue(all(p.poll() is not None for p in processes))

    @unittest.skipUnless(os.name == 'nt', 'Windows long authority-path control')
    def test_long_authority_paths_use_owned_git_configuration(self):
        repo = self.repo / ('long-authority-' + 'x' * 110)
        repo.mkdir()
        self.claim.git(repo, 'init', '-q')
        # The private owner must not depend on a user's global long-path option.
        self.claim.git(repo, 'config', 'core.longpaths', 'false')
        raw = b'long-path retained authority'
        oid = self.claim.git(repo, 'hash-object', '-w', '--stdin', input_bytes=raw).decode().strip()
        ref = 'refs/implementaudit/state-archives/transaction-test/objects/' + oid
        self.assertGreater(len(str(repo / '.git' / ref)), 260)
        with self.custody.git_scope(repo, self.exe, self.claim.git_environment()):
            self.assertIsNone(self.custody.current_ref(repo, ref))
            self.claim.git(repo, 'update-ref', ref, oid, '0' * 40)
            self.assertEqual(self.custody.current_ref(repo, ref), oid)
        projection = load('rotate-canonical-state')
        self.assertEqual(projection.git(repo, 'show-ref', '--verify', '--hash', ref).decode().strip(), oid)
        reader = load('read-canonical-pair')
        result = reader.call(repo, ['git', 'show-ref', '--verify', '--hash', ref])
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(result.stdout.decode().strip(), oid)

    def test_wrong_type_and_size_are_refused(self):
        oid = self.git('hash-object', '-w', '--stdin', data=b'bounded').decode().strip()
        tree = self.git('mktree', data=b'').decode().strip()
        for target, limit in ((oid, 2), (tree, 4096)):
            with self.subTest(target=target), self.custody.git_scope(self.repo, self.exe, self.env):
                with self.assertRaises((OSError, ValueError)):
                    self.custody.read_object(self.repo, target, limit)

    def test_changed_physical_object_cannot_be_served_from_a_value_cache(self):
        oid = self.git('hash-object', '-w', '--stdin', data=b'first value').decode().strip()
        path = self.repo / '.git/objects' / oid[:2] / oid[2:]
        with self.custody.git_scope(self.repo, self.exe, self.env):
            self.assertEqual(self.custody.read_object(self.repo, oid, 4096), b'first value')
            path.chmod(0o600)
            path.write_bytes(b'corrupt physical object')
            with self.assertRaises((OSError, ValueError)):
                self.custody.read_object(self.repo, oid, 4096)

    def test_packed_delta_base_is_not_served_after_physical_corruption(self):
        base = bytearray(random.Random(719).randbytes(50000))
        objects = []
        for index in range(4):
            raw = base.copy()
            raw[1000 + index * 100:1010 + index * 100] = bytes([65 + index]) * 10
            objects.append(self.git('hash-object', '-w', '--stdin', data=raw).decode().strip())
        reader = self.repo / 'packed-reader'
        reader.mkdir()
        initialized = subprocess.run([self.exe, '-C', str(reader), 'init', '-q'], env=self.env, capture_output=True)
        self.assertEqual(initialized.returncode, 0)
        prefix = reader / '.git/objects/pack/pack'
        pack_id = self.git('pack-objects', '--delta-base-offset', '--window=10', '--depth=10', str(prefix),
                           data=('\n'.join(objects) + '\n').encode()).decode().strip()
        pack = prefix.with_name('pack-' + pack_id + '.pack')
        layout = self.git('verify-pack', '-v', str(pack.with_suffix('.idx'))).decode().splitlines()
        entries = {parts[0]: parts for line in layout if len(parts := line.split()) >= 5 and parts[0] in objects}
        delta = next(parts for parts in entries.values() if len(parts) == 7)
        base_oid = delta[6]
        pack.chmod(0o600)
        with self.custody.git_scope(reader, self.exe, self.env):
            self.custody.read_object(reader, delta[0], 100000)
            self.custody.read_object(reader, base_oid, 100000)
            offset = int(entries[base_oid][4]) + 12
            self.assertLess(offset, pack.stat().st_size - 20)
            with pack.open('r+b') as stream:
                stream.seek(offset)
                value = stream.read(1)
                stream.seek(offset)
                stream.write(bytes([value[0] ^ 0xff]))
                stream.flush()
                os.fsync(stream.fileno())
            fresh = subprocess.run([self.exe, '-C', str(reader), 'cat-file', 'blob', base_oid],
                                   env=self.env, capture_output=True)
            self.assertNotEqual(fresh.returncode, 0, 'corruption discriminator did not reach the actual base object')
            with self.assertRaises((OSError, ValueError)):
                self.custody.read_object(reader, base_oid, 100000)

    @unittest.skipUnless(os.name == 'nt', 'Windows files-backend custody control')
    def test_each_loose_ref_pass_owns_its_own_parent(self):
        value = self.git("hash-object", "-w", "--stdin", data=b"source").decode().strip()
        other = self.git("hash-object", "-w", "--stdin", data=b"changed").decode().strip()
        names = ["refs/implementaudit/test-bank/" + n for n in ("one", "two", "three")]
        for ref in names:
            self.git("update-ref", ref, value, "0"*40)
        opened = []
        directory = self.custody.Directory
        def track(path, *args, **kwargs):
            held = directory(path, *args, **kwargs)
            if Path(path).name == "test-bank":
                opened.append(held)
            return held
        with self.custody.git_scope(self.repo, self.exe, self.env) as scope:
            with mock.patch.object(self.custody, "Directory", track):
                self.assertEqual(scope.refs(names), dict.fromkeys(names, value))
                self.assertEqual(len(opened), 2)
                self.assertTrue(all(d.closed for d in opened))
            read = scope.read_command
            def drift(*args):
                got = read(*args)
                if args[0] == "show-ref" and names[-1] in args:
                    self.git("update-ref", names[-1], other, value)
                return got
            with mock.patch.object(scope, "read_command", drift), self.assertRaises(OSError):
                scope.refs(names)
            self.assertEqual(scope.refs(names)[names[-1]], other)

    @unittest.skipUnless(os.name == 'nt', 'Windows files-backend custody control')
    def test_live_loose_packed_and_symbolic_ref_discrimination(self):
        first = self.git('hash-object', '-w', '--stdin', data=b'first').decode().strip()
        second = self.git('hash-object', '-w', '--stdin', data=b'second').decode().strip()
        ref = 'refs/implementaudit/current-generations/test'
        with self.custody.git_scope(self.repo, self.exe, self.env):
            self.assertIsNone(self.custody.current_ref(self.repo, ref))
            self.git('update-ref', ref, first, '0' * 40)
            self.assertEqual(self.custody.current_ref(self.repo, ref), first)
            self.git('pack-refs', '--all', '--prune')
            self.assertEqual(self.custody.current_ref(self.repo, ref), first)
            self.git('update-ref', ref, second, first)
            self.assertEqual(self.custody.current_ref(self.repo, ref), second)
            self.git('symbolic-ref', ref, 'refs/implementaudit/current-generations/other')
            with self.assertRaises((OSError, ValueError)):
                self.custody.current_ref(self.repo, ref)

    @unittest.skipUnless(os.name == 'nt', 'Windows files-backend corruption control')
    def test_dangling_refs_and_noncanonical_packed_grammar_refuse(self):
        oid = self.git('hash-object', '-w', '--stdin', data=b'exact retained value').decode().strip()
        ref = 'refs/implementaudit/current-generations/test'
        path = self.repo / '.git' / ref
        path.parent.mkdir(parents=True)
        path.write_bytes(b'f' * 40 + b'\n')
        with self.custody.git_scope(self.repo, self.exe, self.env):
            with self.assertRaises((OSError, ValueError)):
                self.custody.current_ref(self.repo, ref)
        path.unlink()
        for raw in (b'^' + oid.encode() + b'\n' + oid.encode() + b' ' + ref.encode() + b'\n',
                    oid.encode() + b' ' + ref.encode() + b'\r\n'):
            (self.repo / '.git/packed-refs').write_bytes(raw)
            with self.subTest(raw=raw), self.custody.git_scope(self.repo, self.exe, self.env):
                with self.assertRaises((OSError, ValueError)):
                    self.custody.current_ref(self.repo, ref)


    def _owned_wait_child(self, after_eof='raise SystemExit(0)', *, require_pidfd=True):
        if require_pidfd:
            if signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL:
                self.skipTest('actual default Python-managed SIGCHLD profile unavailable')
            if not callable(getattr(os, 'pidfd_open', None)):
                self.skipTest('actual Linux pidfd API unavailable')
            try:
                descriptor = os.pidfd_open(os.getpid(), 0)
            except OSError as exc:
                self.skipTest('actual Linux pidfd capability unavailable: ' + str(exc.errno))
            else:
                os.close(descriptor)
        script = "import sys,time\nprint('READY',flush=True)\nsys.stdin.buffer.read()\n" + after_eof + '\n'
        child = subprocess.Popen([sys.executable, '-I', '-B', '-c', script],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL)
        def cleanup():
            if child.poll() is None:
                child.kill()
            child.wait(timeout=3)
            for stream in (child.stdin, child.stdout):
                stream.close()
        self.addCleanup(cleanup)
        lines = []
        reader = threading.Thread(target=lambda: lines.append(child.stdout.readline()), daemon=True)
        reader.start(); reader.join(3)
        self.assertFalse(reader.is_alive(), 'owned child did not reach the bounded readiness handshake')
        self.assertEqual(lines, [b'READY\n'])
        return child

    def _owned_wait_fd_probe(self):
        original, opened = os.pidfd_open, []
        def acquire(*args):
            descriptor = original(*args)
            opened.append(descriptor)
            return descriptor
        return acquire, opened

    def _assert_owned_wait_fds_closed(self, opened):
        self.assertTrue(opened, 'control did not reach actual pidfd acquisition')
        for descriptor in opened:
            with self.assertRaises(OSError) as error:
                os.fstat(descriptor)
            self.assertEqual(error.exception.errno, errno.EBADF)

    def _owned_wait_constructed_process(self):
        return types.SimpleNamespace(pid=123456789, args=['constructed-owned-wait-control'],
                                     returncode=None, _waitpid_lock=threading.Lock(),
                                     _sigint_wait_secs=.25, wait=mock.Mock(return_value=0))

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_fast_exit_uses_readiness_and_popen_reaping(self):
        child = self._owned_wait_child()
        acquire, opened = self._owned_wait_fd_probe()
        original_poll = self.custody.select.poll
        polls = []
        def factory():
            inner = original_poll()
            class Probe:
                def register(self, *args):
                    return inner.register(*args)
                def poll(self, timeout):
                    unlocked = child._waitpid_lock.acquire(False)
                    if unlocked:
                        child._waitpid_lock.release()
                    self_outer.assertTrue(unlocked, 'Popen lock survived into readiness wait')
                    polls.append(timeout)
                    return inner.poll(timeout)
            return Probe()
        self_outer = self
        child.stdin.close()
        with mock.patch.object(os, 'pidfd_open', side_effect=acquire), \
                mock.patch.object(self.custody.select, 'poll', side_effect=factory), \
                mock.patch.object(child, 'wait', wraps=child.wait) as waited:
            self.assertEqual(self.custody._wait_owned_git_process(child, 1), 0)
            self.assertEqual(waited.call_count, 1)
            self.assertGreater(waited.call_args.kwargs['timeout'], 0)
            self.assertLessEqual(waited.call_args.kwargs['timeout'], 1)
        self.assertTrue(polls)
        self.assertEqual(child.returncode, 0)
        self._assert_owned_wait_fds_closed(opened)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_already_collected_and_nonzero_status_are_preserved(self):
        child = self._owned_wait_child('raise SystemExit(7)')
        child.stdin.close()
        self.assertEqual(child.wait(timeout=2), 7)
        with mock.patch.object(os, 'pidfd_open', side_effect=AssertionError('collected PID must not be reopened')):
            self.assertEqual(self.custody._wait_owned_git_process(child, 1), 7)
        fresh = self._owned_wait_child('raise SystemExit(9)')
        fresh.stdin.close()
        self.assertEqual(self.custody._wait_owned_git_process(fresh, 1), 9)
        self.assertEqual(fresh.returncode, 9)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_cooperating_reaper_after_pidfd_acquisition(self):
        child = self._owned_wait_child()
        original_open, original_poll = os.pidfd_open, self.custody.select.poll
        opened, answers, workers = [], [], []
        collected = threading.Event()
        def acquire(*args):
            unlocked = child._waitpid_lock.acquire(False)
            if unlocked:
                child._waitpid_lock.release()
            self.assertFalse(unlocked, 'PID acquisition did not retain Popen reaper lock')
            descriptor = original_open(*args)
            opened.append(descriptor)
            def collect():
                try:
                    answers.append(child.wait(timeout=2))
                finally:
                    collected.set()
            worker = threading.Thread(target=collect, daemon=True)
            workers.append(worker); worker.start()
            return descriptor
        def factory():
            inner = original_poll()
            class Probe:
                def register(self, *args):
                    return inner.register(*args)
                def poll(self, timeout):
                    self_outer.assertTrue(collected.wait(2), 'cooperating collector was blocked by readiness lock')
                    return inner.poll(timeout)
            return Probe()
        self_outer = self
        child.stdin.close()
        with mock.patch.object(os, 'pidfd_open', side_effect=acquire), \
                mock.patch.object(self.custody.select, 'poll', side_effect=factory):
            self.assertEqual(self.custody._wait_owned_git_process(child, 3), 0)
        for worker in workers:
            worker.join(1)
            self.assertFalse(worker.is_alive())
        self.assertEqual(answers, [0])
        self._assert_owned_wait_fds_closed(opened)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_real_timeout_closes_descriptor_without_reaping_live_child(self):
        child = self._owned_wait_child()
        acquire, opened = self._owned_wait_fd_probe()
        with mock.patch.object(os, 'pidfd_open', side_effect=acquire):
            with self.assertRaises(subprocess.TimeoutExpired):
                self.custody._wait_owned_git_process(child, .03)
        self.assertIsNone(child.poll())
        self._assert_owned_wait_fds_closed(opened)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_close_real_five_second_timeout_kills_and_reaps_with_separate_budget(self):
        child = self._owned_wait_child('time.sleep(30)')
        scope = self.custody.GitReadScope(self.repo, self.exe, self.env)
        scope.process = child
        original, calls = self.custody._wait_owned_git_process, []
        def observed(process, timeout):
            row = {'process':process, 'timeout':timeout, 'started':time.monotonic()}
            calls.append(row)
            try:
                row['result'] = original(process, timeout)
                return row['result']
            except BaseException as exc:
                row['exception'] = type(exc).__name__
                raise
            finally:
                row['elapsed'] = time.monotonic() - row['started']
        with mock.patch.object(self.custody, '_wait_owned_git_process', side_effect=observed):
            scope.close_process()
        self.assertEqual([row['timeout'] for row in calls], [5, 5])
        self.assertTrue(all(row['process'] is child for row in calls))
        self.assertEqual(calls[0]['exception'], 'TimeoutExpired')
        self.assertGreaterEqual(calls[0]['elapsed'], 4.9)
        self.assertEqual(calls[1]['result'], -9)
        self.assertEqual(child.returncode, -9)
        self.assertIsNone(scope.process)
        self.assertIsNone(scope.worker)
        self.assertTrue(child.stdin.closed and child.stdout.closed)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_close_active_reader_worker_is_killed_joined_and_cleared(self):
        child = self._owned_wait_child()
        scope = self.custody.GitReadScope(self.repo, self.exe, self.env)
        scope.process = child
        worker = threading.Thread(target=child.stdout.read, daemon=True)
        scope.worker = worker
        worker.start()
        with mock.patch.object(child, 'kill', wraps=child.kill) as killed:
            scope.close_process()
        self.assertEqual(killed.call_count, 1)
        self.assertEqual(child.returncode, -9)
        self.assertFalse(worker.is_alive())
        self.assertIsNone(scope.process)
        self.assertIsNone(scope.worker)
        self.assertTrue(child.stdin.closed and child.stdout.closed)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_missing_capability_retains_original_bounded_wait(self):
        child = self._owned_wait_child(require_pidfd=False)
        child.stdin.close()
        with mock.patch.object(os, 'pidfd_open', None, create=True), \
                mock.patch.object(self.custody.select, 'poll', side_effect=AssertionError('unsupported poll route')), \
                mock.patch.object(child, 'wait', wraps=child.wait) as waited:
            self.assertEqual(self.custody._wait_owned_git_process(child, 1), 0)
        self.assertEqual(waited.call_count, 1)
        self.assertGreater(waited.call_args.kwargs['timeout'], 0)
        self.assertLessEqual(waited.call_args.kwargs['timeout'], 1)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_ignored_sigchld_uses_original_wait_in_isolated_process(self):
        driver = '''import importlib.util,signal,subprocess,sys
from unittest import mock
spec=importlib.util.spec_from_file_location('owned_custody_control',sys.argv[1])
custody=importlib.util.module_from_spec(spec);spec.loader.exec_module(custody)
signal.signal(signal.SIGCHLD,signal.SIG_IGN)
child=subprocess.Popen([sys.executable,'-I','-B','-c','pass'])
with mock.patch.object(custody.os,'pidfd_open',side_effect=AssertionError('ignored SIGCHLD must not acquire a pidfd'),create=True):
 result=custody._wait_owned_git_process(child,2)
assert result==child.returncode
print('ignored SIGCHLD: bounded original Popen fallback',flush=True)
'''
        result = subprocess.run([sys.executable, '-I', '-B', '-c', driver,
                                 str(SCRIPTS / 'canonical_custody.py')], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        self.assertEqual(result.stdout, b'ignored SIGCHLD: bounded original Popen fallback\n')

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_unsupported_or_changed_python_disposition_falls_back(self):
        for handler in (signal.SIG_IGN, lambda *args: None):
            with self.subTest(handler=handler):
                child = self._owned_wait_constructed_process()
                with mock.patch.object(self.custody.signal, 'getsignal', return_value=handler), \
                        mock.patch.object(os, 'pidfd_open', side_effect=AssertionError('unsupported disposition'), create=True):
                    self.assertEqual(self.custody._wait_owned_git_process(child, 1), 0)
                self.assertEqual(child.wait.call_count, 1)
        child = self._owned_wait_constructed_process()
        descriptor = 987654321
        with mock.patch.object(self.custody.signal, 'getsignal', side_effect=[signal.SIG_DFL, signal.SIG_DFL, signal.SIG_IGN]), \
                mock.patch.object(os, 'pidfd_open', return_value=descriptor, create=True), \
                mock.patch.object(self.custody.select, 'poll', side_effect=AssertionError('changed disposition')), \
                mock.patch.object(os, 'close') as closed:
            self.assertEqual(self.custody._wait_owned_git_process(child, 1), 0)
        self.assertEqual(child.wait.call_count, 1)
        closed.assert_called_once_with(descriptor)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_capability_errors_fallback_and_close_acquired_fd(self):
        for stage in ('open', 'register', 'poll'):
            with self.subTest(stage=stage):
                child = self._owned_wait_child()
                acquire, opened = self._owned_wait_fd_probe()
                poller = mock.Mock()
                poller.poll.return_value = []
                if stage != 'open':
                    getattr(poller, stage).side_effect = OSError(errno.EPERM, 'constructed capability denial')
                opener = mock.Mock(side_effect=OSError(errno.ENOSYS, 'constructed unsupported API')) if stage == 'open' else acquire
                child.stdin.close()
                with mock.patch.object(os, 'pidfd_open', side_effect=opener), \
                        mock.patch.object(self.custody.select, 'poll', return_value=poller), \
                        mock.patch.object(child, 'wait', wraps=child.wait) as waited:
                    self.assertEqual(self.custody._wait_owned_git_process(child, 1), 0)
                self.assertEqual(waited.call_count, 1)
                self.assertGreater(waited.call_args.kwargs['timeout'], 0)
                self.assertLessEqual(waited.call_args.kwargs['timeout'], 1)
                if stage != 'open':
                    self._assert_owned_wait_fds_closed(opened)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_constructed_eintr_and_fallback_consume_one_deadline(self):
        child = self._owned_wait_constructed_process()
        descriptor = 987654321
        poller = mock.Mock()
        poller.poll.side_effect = [InterruptedError(), [(descriptor, self.custody.select.POLLIN)]]
        clock = types.SimpleNamespace(monotonic=mock.Mock(side_effect=[10, 10.25, 10.75, 10.9]))
        with mock.patch.object(self.custody, 'time', clock), \
                mock.patch.object(os, 'pidfd_open', return_value=descriptor, create=True), \
                mock.patch.object(self.custody.select, 'poll', return_value=poller), \
                mock.patch.object(os, 'close') as closed:
            self.assertEqual(self.custody._wait_owned_git_process(child, 1), 0)
        self.assertEqual([call.args[0] for call in poller.poll.call_args_list], [750, 250])
        self.assertAlmostEqual(child.wait.call_args.kwargs['timeout'], .1)
        closed.assert_called_once_with(descriptor)
        child = self._owned_wait_constructed_process()
        clock = types.SimpleNamespace(monotonic=mock.Mock(side_effect=[20, 22]))
        with mock.patch.object(self.custody, 'time', clock), \
                mock.patch.object(os, 'pidfd_open', side_effect=OSError(errno.EPERM, 'probe spent budget'), create=True):
            self.assertEqual(self.custody._wait_owned_git_process(child, 1), 0)
        child.wait.assert_called_once_with(timeout=0.0)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_constructed_error_masks_fallback_without_false_readiness(self):
        descriptor = 987654321
        for returned, mask in ((descriptor, self.custody.select.POLLERR),
                               (descriptor, self.custody.select.POLLNVAL),
                               (descriptor + 1, self.custody.select.POLLIN)):
            with self.subTest(returned=returned, mask=mask):
                child = self._owned_wait_constructed_process()
                poller = mock.Mock()
                poller.poll.return_value = [(returned, mask)]
                with mock.patch.object(os, 'pidfd_open', return_value=descriptor, create=True), \
                        mock.patch.object(self.custody.select, 'poll', return_value=poller), \
                        mock.patch.object(os, 'close') as closed:
                    self.assertEqual(self.custody._wait_owned_git_process(child, 1), 0)
                self.assertEqual(child.wait.call_count, 1)
                self.assertLessEqual(child.wait.call_args.kwargs['timeout'], 1)
                closed.assert_called_once_with(descriptor)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_interrupt_grace_uses_remaining_budget_and_preserves_interrupt(self):
        child = self._owned_wait_constructed_process()
        child.wait.side_effect = subprocess.TimeoutExpired(child.args, .05)
        descriptor = 987654321
        poller = mock.Mock()
        original_interrupt = KeyboardInterrupt('constructed readiness interrupt')
        poller.poll.side_effect = original_interrupt
        clock = types.SimpleNamespace(monotonic=mock.Mock(side_effect=[10, 10.8, 10.95]))
        with mock.patch.object(self.custody, 'time', clock), \
                mock.patch.object(os, 'pidfd_open', return_value=descriptor, create=True), \
                mock.patch.object(self.custody.select, 'poll', return_value=poller), \
                mock.patch.object(os, 'close') as closed:
            with self.assertRaises(KeyboardInterrupt) as caught:
                self.custody._wait_owned_git_process(child, 1)
        self.assertIs(caught.exception, original_interrupt)
        self.assertAlmostEqual(child.wait.call_args.kwargs['timeout'], .05)
        self.assertEqual(child._sigint_wait_secs, 0)
        closed.assert_called_once_with(descriptor)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_control_flow_and_original_wait_errors_are_not_hidden(self):
        for exception in (SystemExit(23), OSError(errno.EIO, 'constructed Popen wait failure')):
            with self.subTest(exception=type(exception).__name__):
                child = self._owned_wait_child()
                acquire, opened = self._owned_wait_fd_probe()
                poller = mock.Mock()
                child.stdin.close()
                if isinstance(exception, SystemExit):
                    poller.poll.side_effect = exception
                else:
                    poller.poll.side_effect = lambda timeout: [(opened[-1], self.custody.select.POLLIN)]
                with mock.patch.object(os, 'pidfd_open', side_effect=acquire), \
                        mock.patch.object(self.custody.select, 'poll', return_value=poller), \
                        mock.patch.object(child, 'wait', side_effect=exception) as waited:
                    with self.assertRaises(type(exception)) as caught:
                        self.custody._wait_owned_git_process(child, 1)
                self.assertIs(caught.exception, exception)
                self.assertEqual(waited.call_count, 0 if isinstance(exception, SystemExit) else 1)
                self._assert_owned_wait_fds_closed(opened)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'actual Linux owned-child wait control')
    def test_owned_wait_descriptor_close_error_is_visible_without_losing_primary_failure(self):
        for original_failure in (None, KeyboardInterrupt('constructed primary interrupt')):
            with self.subTest(primary=type(original_failure).__name__):
                child = self._owned_wait_constructed_process()
                child.wait.return_value = 0
                descriptor = 987654321
                poller = mock.Mock()
                poller.poll.side_effect = original_failure
                poller.poll.return_value = [(descriptor, self.custody.select.POLLIN)]
                close_error = OSError(errno.EBADF, 'constructed descriptor close failure')
                with mock.patch.object(os, 'pidfd_open', return_value=descriptor, create=True), \
                        mock.patch.object(self.custody.select, 'poll', return_value=poller), \
                        mock.patch.object(os, 'close', side_effect=close_error):
                    with self.assertRaises(KeyboardInterrupt if original_failure else OSError) as caught:
                        self.custody._wait_owned_git_process(child, 1)
                if original_failure:
                    self.assertIs(caught.exception, original_failure)
                    self.assertIs(caught.exception.__cause__, close_error)
                else:
                    self.assertIs(caught.exception, close_error)


class PortableCloseFailures(unittest.TestCase):
    """Owned-resource fault injection; these are not Windows kernel claims."""

    class Proxy:
        def __init__(self, original, **changes):
            self.original = original
            self.__dict__.update(changes)

        def __getattr__(self, name):
            return getattr(self.original, name)

    def setUp(self):
        self.custody = load('canonical_custody')
        self.temp = tempfile.TemporaryDirectory(prefix='custody-failed-close-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def file_owner(self, descriptor):
        owner = self.custody.File.__new__(self.custody.File)
        owner.fd = owner.handle = descriptor
        owner.closed, owner.closing, owner.close_error = False, False, None
        owner.directory = SimpleNamespace(verify=lambda: None)
        return owner

    @staticmethod
    def contains_fault(error, expected):
        pending, seen = [error], set()
        while pending:
            item = pending.pop()
            if item is expected:
                return True
            if item is None or id(item) in seen:
                continue
            seen.add(id(item))
            pending.extend(getattr(item, name, None) for name in
                ('__cause__', '__context__', 'primary_error', 'cleanup_error',
                 'custody_primary_error', 'custody_cleanup_error'))
        return False

    def test_partial_directory_close_retains_unreleased_population(self):
        calls, live = [], {101, 102, 103}
        interruption = KeyboardInterrupt('injected second-handle close interruption')

        def close(handle):
            calls.append(handle)
            if handle == 102:
                raise interruption
            live.remove(handle)
            return True

        owner = self.custody.Directory.__new__(self.custody.Directory)
        owner.nodes = [(value, self.root, None) for value in (101, 102, 103)]
        owner.k = SimpleNamespace(CloseHandle=close)
        owner.closed, owner.closing, owner.close_error = False, False, None
        owner.flush_handle = None
        with self.assertRaises(KeyboardInterrupt) as first:
            owner.close()
        self.assertIs(first.exception, interruption)
        self.assertEqual([row[0] for row in owner.nodes], [101, 102])
        self.assertEqual(live, {101, 102})
        self.assertFalse(owner.closed)
        for operation in (owner.close, owner.verify):
            with self.assertRaises(OSError):
                operation()
        with self.assertRaises(OSError):
            with owner:
                self.fail('an unresolved directory entered its body')
        self.assertEqual(calls, [103, 102])
        live.clear()  # Synthetic identifiers; no OS handles were created.

    def test_ambiguous_fd_release_does_not_close_reused_descriptor(self):
        original, replacement = self.root / 'original', self.root / 'replacement'
        original.write_bytes(b'original')
        replacement.write_bytes(b'replacement survives')
        descriptor = os.open(original, os.O_RDONLY)
        owner = self.file_owner(descriptor)
        replacements, calls = [], []
        failure = InterruptedError('injected error after descriptor release')

        def ambiguous_close(value):
            calls.append(value)
            os.close(value)
            replacements.append(os.open(replacement, os.O_RDONLY))
            raise failure

        try:
            with mock.patch.object(self.custody, 'os', self.Proxy(os, close=ambiguous_close)):
                with self.assertRaises(InterruptedError) as first:
                    owner.close()
                self.assertIs(first.exception, failure)
                with self.assertRaises(OSError):
                    owner.close()
            self.assertEqual(replacements, [descriptor])
            self.assertEqual(calls, [descriptor])
            self.assertEqual(os.read(replacements[0], 64), b'replacement survives')
            self.assertEqual(owner.fd, descriptor)
            self.assertIs(owner.close_error, failure)
            self.assertFalse(owner.closed)
            with self.assertRaises(OSError):
                with owner:
                    self.fail('an ambiguous file owner entered its body')
        finally:
            for value in replacements:
                os.close(value)
            if not replacements and not calls:
                os.close(descriptor)

    def test_optional_absence_does_not_swallow_parent_cleanup_failure(self):
        custody = self.custody
        original_directory = custody.Directory
        owners, live, paths = [], set(), {}
        acquisition = FileNotFoundError('injected absence after root acquisition')

        def create_root(anchor, *unused):
            handle = 401
            paths[handle] = Path(anchor)
            live.add(handle)
            return handle

        def volume(*args):
            args[6].value = 'NTFS'
            return True

        kernel = SimpleNamespace(GetDriveTypeW=lambda anchor: 3, CreateFileW=create_root,
                                 GetVolumeInformationByHandleW=volume, CloseHandle=lambda handle: False)

        def construct(path, **kwargs):
            owner = original_directory.__new__(original_directory)
            owners.append(owner)
            original_directory.__init__(owner, path, **kwargs)
            return owner

        def absent(*args, **kwargs):
            raise acquisition

        information = lambda k, handle: SimpleNamespace(st_mode=stat.S_IFDIR | 0o777,
            st_dev=1, st_ino=handle, st_file_attributes=16)
        with mock.patch.object(custody, 'Directory', construct), \
                mock.patch.object(custody, 'kernel', lambda: kernel), \
                mock.patch.object(custody, 'absolute_path', lambda value: Path(value)), \
                mock.patch.object(custody, 'info', information), \
                mock.patch.object(custody, 'handle_name', lambda k, handle: paths[handle]), \
                mock.patch.object(custody, 'open_child', absent):
            with self.assertRaises(custody.CustodyCleanupError) as caught:
                custody.GitReadScope.optional_file(self.root / 'missing' / 'config', 4096)
        self.assertNotIsInstance(caught.exception, FileNotFoundError)
        self.assertIs(caught.exception.primary_error, acquisition)
        self.assertIs(caught.exception.cleanup_error, owners[0].close_error)
        self.assertEqual({row[0] for row in owners[0].nodes}, live)
        self.assertFalse(owners[0].closed)
        live.clear()  # Injected API population, not live Win32 handles.

    def test_poisoned_git_scope_retains_member_and_refuses_reentry(self):
        custody = self.custody
        failure = OSError('injected native member cleanup failure')
        calls = []

        def close():
            calls.append(True)
            raise failure

        held = SimpleNamespace(close=close)
        token = custody._GIT_SCOPE.set(None)
        try:
            with self.assertRaises(OSError) as first:
                with custody.git_scope(self.root, 'git', {}) as owner:
                    owner.native_handles.append(held)
            self.assertIs(first.exception, failure)
            self.assertIs(custody._GIT_SCOPE.get(), owner)
            self.assertEqual(owner.native_handles, [held])
            with self.assertRaises(OSError):
                with custody.git_scope(self.root, 'git', {}):
                    self.fail('an unresolved Git scope entered its body')
            self.assertEqual(calls, [True])
        finally:
            custody._GIT_SCOPE.reset(token)  # Synthetic member; no OS resource.

    def test_successful_file_close_remains_idempotent(self):
        path = self.root / 'successful'
        path.write_bytes(b'owned')
        descriptor = os.open(path, os.O_RDONLY)
        owner = self.file_owner(descriptor)
        owner.close()
        owner.close()
        self.assertTrue(owner.closed)
        self.assertIsNone(owner.close_error)
        self.assertIsNone(owner.fd)
        with self.assertRaises(OSError):
            os.fstat(descriptor)

    @unittest.skipUnless(os.name == 'posix', 'POSIX real-child fault injection; native Windows separately qualified')
    def test_git_worker_and_cleanup_faults_both_escape_with_custody(self):
        import shutil
        executable = shutil.which('git')
        self.assertIsNotNone(executable)
        environment = {'PATH': os.defpath, 'LC_ALL': 'C', 'GIT_CONFIG_NOSYSTEM': '1',
                       'GIT_CONFIG_GLOBAL': os.devnull}
        subprocess.run([executable, 'init', '-q', str(self.root)], env=environment,
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5)
        primary = OSError('injected Git worker first fault')
        cleanup = InterruptedError('injected Git wait cleanup fault')
        children, waits = [], []

        def spawn(*args, **kwargs):
            child = subprocess.Popen(*args, **kwargs)
            children.append(child)

            def read_then_fail(*read_args):
                child.stdout.readline(*read_args)
                raise primary

            def fail_wait(*args, **kwargs):
                waits.append(True)
                raise cleanup

            return self.Proxy(child, stdout=self.Proxy(child.stdout, readline=read_then_fail), wait=fail_wait)

        owner = self.custody.GitReadScope(self.root, executable, environment)
        try:
            with mock.patch.object(self.custody, 'subprocess', self.Proxy(subprocess, Popen=spawn)):
                with self.assertRaises(self.custody.CustodyCleanupError) as caught:
                    owner.object('0' * 40, 20)
            self.assertTrue(self.contains_fault(caught.exception, primary))
            self.assertTrue(self.contains_fault(caught.exception, cleanup))
            self.assertIsNotNone(owner.process)
            self.assertIs(owner.close_error, cleanup)
            with self.assertRaises(OSError):
                owner.close()
            self.assertEqual(waits, [True])
        finally:
            for child in children:
                if not child.stdin.closed:
                    child.stdin.close()
                try:
                    child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=3)
                if owner.worker is not None:
                    owner.worker.join(3)
                    self.assertFalse(owner.worker.is_alive())
                child.stdout.close()
                self.assertIsNotNone(child.returncode)


if __name__ == "__main__":
    unittest.main()
