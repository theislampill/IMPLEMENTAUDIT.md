"""Offline JOIN controls with a constructed graph and real child processes."""
import subprocess
import os
import hashlib
import importlib.util
from pathlib import Path
from runpy import run_path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
_managed_named_fixture = run_path(str(Path(__file__).with_name('managed_named_source_fixture.py')))
_realhost_0175_fixture = run_path(str(Path(__file__).with_name('realhost_0175_source_fixture.py')))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reader = load('reader', 'scripts/native-join-completion.py')
fixture = load('fixture', 'tests/native-work-graph-cases.py')


class OfflineReader(reader.NativeJoinReader):
    def _host(self,graph):
        return dict(offline=True)

    def _acquire(self):
        return self.compiler.read_native_run_v1(self.run, input_root=self.repo)


class SourceAdmissionCases(unittest.TestCase):
    """Exact source receiving; stop before graph, host, custody or workers.

    Controls received from DG18 80819c1f9d2b9d9baa240da67c524ff2c6116fb7,
    with this branch's current, former-current and distinct peer identities.
    The merged current compiler replaces both merge parents' current bytes.
    """

    @classmethod
    def setUpClass(cls):
        baseline = '28fd0cdd16accef996e3d44dcbb3b07ffa2b206d'
        cls.compiler_path = 'skills/implementaudit/scripts/compile-work-graph.py'
        cls.reader_path = 'scripts/native-join-completion.py'
        cls.current_compiler = (ROOT / cls.compiler_path).read_bytes()
        cls.current_reader = (ROOT / cls.reader_path).read_bytes()
        cls.old_compiler = subprocess.check_output(
            ['git', '-C', str(ROOT), 'show', baseline + ':' + cls.compiler_path])
        cls.old_reader = subprocess.check_output(
            ['git', '-C', str(ROOT), 'show', baseline + ':' + cls.reader_path])
        cls.former_current = subprocess.check_output(
            ['git', '-C', str(ROOT), 'show',
             'a17e4f065e8d44e1fb7ddf1a69c0e9790063f5f0:' + cls.compiler_path])
        cls.pre_commission03 = (ROOT / 'test-support/r5-commission03-source-history/main40935/skills/implementaudit/scripts/compile-work-graph.py').read_bytes()
        assert (len(cls.pre_commission03), hashlib.sha256(cls.pre_commission03).hexdigest()) == (
            262082, 'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b')
        cls.pre_compatibility_compiler = (ROOT / 'test-support/r5-dg18-native-compatibility-source-history/97c075fa/skills/implementaudit/scripts/compile-work-graph.py').read_bytes()
        assert (len(cls.pre_compatibility_compiler), hashlib.sha256(cls.pre_compatibility_compiler).hexdigest()) == (262316, '3ade38885a7592a32a494f7a6a85c965e00eb170b485fff48ed987df45cbb7d9')
        cls.pre_managed_named_compiler = (ROOT / 'test-support/r5-dg18-managed-named-source-history/77dd1286/skills/implementaudit/scripts/compile-work-graph.py').read_bytes()
        assert (len(cls.pre_managed_named_compiler), hashlib.sha256(cls.pre_managed_named_compiler).hexdigest()) == (262495, 'e6571fee9d11b39930ebdab9dd2e39ee639852cc6c5c541f1b4295d2984d9b05')
        cls.pre_realhost_0175_compiler = (ROOT / 'test-support/r5-dg18-realhost-0175-source-history/1d0c448d/skills/implementaudit/scripts/compile-work-graph.py').read_bytes()
        assert (len(cls.pre_realhost_0175_compiler), hashlib.sha256(cls.pre_realhost_0175_compiler).hexdigest()) == (262655, '5ed3c08caf345bdc71d78bb6cdd9d538b8632ce877d993f659d17070aa4498ca')
        assert (len(cls.current_compiler), hashlib.sha256(cls.current_compiler).hexdigest()) == (258474, 'ab693ecd5d528b187b610b9368394139b30aa0fced55df5481f862b26144dbd0')
        retained1d0 = _realhost_0175_fixture['prime'](ROOT)
        cls.pre_realhost_0175_reader = retained1d0['scripts/native-join-completion.py'][0]
        cls.pre_realhost_0175_peer = retained1d0['source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py'][0]
        assert (len(cls.pre_realhost_0175_reader), hashlib.sha256(cls.pre_realhost_0175_reader).hexdigest()) == (25579, '78a961dc4301ebc08a8e1b883444b80a44ae13347b505bf1b8307939fda4b581')
        retained77 = _managed_named_fixture['prime'](ROOT)
        cls.pre_managed_named_reader = retained77['scripts/native-join-completion.py'][0]
        cls.pre_managed_named_peer = retained77['source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py'][0]
        assert (len(cls.pre_managed_named_reader), hashlib.sha256(cls.pre_managed_named_reader).hexdigest()) == (25579, '43e772243b6106d363245786cd96d671e15e6d02e38ecb23e489351f5ec78866')
        assert (len(cls.current_reader), hashlib.sha256(cls.current_reader).hexdigest()) == (25579, '6fec0b54419a1bff4883433db432173f90fe88a64c8a2495ccffd64ef95e0136')
        cls.pre_compatibility_reader = subprocess.check_output(
            ['git', '-C', str(ROOT), 'show', '97c075fac3f28d7056f851ce01fb611369a1f84f' + ':' + cls.reader_path])
        assert hashlib.sha256(cls.pre_compatibility_reader).hexdigest() == 'd206d0170f7d83f464ec1a61f7749e54d329776c277ef30acae58ccdb209f23a'
        cls.pre_compatibility_peer = subprocess.check_output(
            ['git', '-C', str(ROOT), 'show', '97c075fac3f28d7056f851ce01fb611369a1f84f:' +
             'source-peers/route-graph/' + cls.compiler_path])
        from runpy import run_path
        retained = run_path(str(ROOT/'tests/dg21_retained_parents.py'))['retained_parent']
        cls.parent_currents = (
            retained(ROOT, '5e4f639a3b4e15fa457f4b7ec91295e1dc1a2985', cls.compiler_path),
            subprocess.check_output(['git', '-C', str(ROOT), 'show',
                '1d0c64bf25bd2b01094f64353e06713198288133:' + cls.compiler_path]))
        assert hashlib.sha256(cls.old_compiler).hexdigest() == '4870ebd8f3b223af65962cf11c01f7264780f8d751845fa302b9dfd6f64f2265'
        assert hashlib.sha256(cls.old_reader).hexdigest() == '63419d0e40f3ec28702f494db3c5fe5656d22b1a097afb6a8f34089317f46229'
        assert (len(cls.former_current), hashlib.sha256(cls.former_current).hexdigest()) == (
            261922, 'bc097f0ad4e27fbca90272f91f0f0d57cda7c24dbb7425344ce0a85e657ef847')
        assert tuple((len(raw), hashlib.sha256(raw).hexdigest()) for raw in cls.parent_currents) == (
            (262037, '0c236b6238df7c98edf3ec6a3f16522dbf3c63e8a041677a999949cb8cd44567'),
            (262082, 'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b'))

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='native-join-source-only-')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.source = self.base / 'source'
        self.compiler = self.source / self.compiler_path
        self.owner = self.source / self.reader_path
        self.compiler.parent.mkdir(parents=True)
        self.owner.parent.mkdir(parents=True)
        self.repo = self.base / 'repo'
        self.run = self.repo / '.IMPLEMENTAUDIT/runs/source-only'
        self.run.mkdir(parents=True)
        self.custody = self.base / 'custody'
        self.manifest = self.run / 'archive-readback-manifest.json'
        self.host = self.base / 'uncreated-host-store'
        self.reached = []

    class AcquisitionReached(Exception):
        pass

    def attempt(self, compiler, owner=None, *, replace_compiler=True):
        if replace_compiler:
            self.compiler.write_bytes(compiler)
        self.owner.write_bytes(self.current_reader if owner is None else owner)
        selected = load('source_only_join_reader', self.owner)
        reached, stop = self.reached, self.AcquisitionReached

        class StopAtAcquisition(selected.NativeJoinReader):
            def _acquire(self):
                reached.append(self.compiler.__file__)
                raise stop('source admitted; acquisition not executed')

            def _host(self, graph):
                raise AssertionError('source control reached host receiving')

        try:
            with mock.patch('subprocess.Popen', side_effect=AssertionError('source control dispatched a child')):
                StopAtAcquisition(self.run, self.repo, self.custody, join='JOIN', operands={},
                    reconcile_node='COMPARE', manifest_node='NEXT', manifest=self.manifest,
                    session='source-only', host_store=self.host)
        finally:
            self.assertFalse(self.custody.exists())
            self.assertFalse(self.manifest.exists())
            self.assertFalse(self.host.exists())

    def test_pre_compatibility_reader_and_compiler_keep_their_exact_subject(self):
        with self.assertRaises(self.AcquisitionReached):
            self.attempt(self.pre_compatibility_compiler, self.pre_compatibility_reader)
        self.reached.clear()
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(self.pre_compatibility_compiler)
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(self.current_compiler, self.pre_compatibility_reader)
        self.assertEqual(self.reached, [])

    def test_pre_managed_named_reader_and_compiler_keep_their_exact_subject(self):
        with self.assertRaises(self.AcquisitionReached):
            self.attempt(self.pre_managed_named_compiler, self.pre_managed_named_reader)
        self.reached.clear()
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(self.pre_managed_named_compiler)
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(self.current_compiler, self.pre_managed_named_reader)
        self.assertEqual(self.reached, [])

    def test_pre_realhost_0175_reader_and_compiler_keep_their_exact_subject(self):
        with self.assertRaises(self.AcquisitionReached):
            self.attempt(self.pre_realhost_0175_compiler, self.pre_realhost_0175_reader)
        self.assertEqual(self.reached, [str(self.compiler)])
        self.reached.clear()
        with self.assertRaisesRegex(ValueError, 'unqualified native compiler'):
            self.attempt(self.pre_realhost_0175_compiler)
        with self.assertRaisesRegex(ValueError, 'unqualified native compiler'):
            self.attempt(self.current_compiler, self.pre_realhost_0175_reader)
        with self.assertRaisesRegex(ValueError, 'unqualified native compiler'):
            self.attempt(self.pre_realhost_0175_peer, self.pre_realhost_0175_reader)
        with self.assertRaisesRegex(ValueError, 'unqualified native compiler'):
            self.attempt((ROOT / 'source-peers/route-graph' / self.compiler_path).read_bytes())
        self.assertEqual(self.reached, [])

    def test_current_compiler_reaches_acquisition_without_dispatch(self):
        # Catches a stale current-reader compiler pin before any native operation.
        with self.assertRaises(self.AcquisitionReached):
            self.attempt(self.current_compiler)
        self.assertEqual(self.reached, [str(self.compiler)])

    def test_historical_reader_keeps_its_exact_source_context(self):
        # Catches relabelling a new compiler as the immutable historical input.
        with self.assertRaises(self.AcquisitionReached):
            self.attempt(self.old_compiler, self.old_reader)
        self.reached.clear()
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(self.current_compiler, self.old_reader)
        self.assertEqual(self.reached, [])

    def test_current_reader_rejects_historical_compiler(self):
        # Catches an indiscriminate old/current digest union.
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(self.old_compiler)
        self.assertEqual(self.reached, [])

    def test_current_reader_rejects_retained_c10_compiler(self):
        # Current source selection cannot inherit the previous exact compiler.
        retained = (ROOT / 'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v35.py.txt').read_bytes()
        self.assertEqual((len(retained), hashlib.sha256(retained).hexdigest()),
                         (261510, 'a3f7f67b9fc0c72d9876e0bb0103ba6b5f6235072b60539cde466c6e468c4c67'))
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(retained)
        self.assertEqual(self.reached, [])

    def test_current_reader_rejects_former_current_compiler(self):
        # The a17 compiler remains historical, not a fallback for the current path.
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(self.former_current)
        self.assertEqual(self.reached, [])

    def test_current_reader_rejects_pre_commission03_compiler(self):
        # The exact b418 source is retained for its old context, not current admission.
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(self.pre_commission03)
        self.assertEqual(self.reached, [])

    def test_current_reader_rejects_both_merge_parent_compilers(self):
        # Neither the DG18 V40 nor the main V41 current compiler is a fallback.
        for raw in self.parent_currents:
            with self.subTest(sha256=hashlib.sha256(raw).hexdigest()):
                with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
                    self.attempt(raw)
        self.assertEqual(self.reached, [])

    def test_current_reader_rejects_route_peer_compiler(self):
        # Preserve the original peer/refusal against its exact 97 reader.
        peer = self.pre_compatibility_peer
        self.assertEqual((len(peer), hashlib.sha256(peer).hexdigest()),
                         (262316, 'b9eaddc4832a6b08f3b85d551bd13e57c52a1e0f20e189fb028d980ca2edc8be'))
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(peer, self.pre_compatibility_reader)
        self.assertEqual(self.reached, [])
        # Preserve the V45 peer/refusal against its exact 77 reader.
        peer = self.pre_managed_named_peer
        self.assertEqual((len(peer), hashlib.sha256(peer).hexdigest()),
                         (262495, 'ffa052928da8b0ac1590ae4320cf3b008e2bfeb5ada858ed49d87810ec6f3c26'))
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(peer, self.pre_managed_named_reader)
        self.assertEqual(self.reached, [])
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(peer)
        self.assertEqual(self.reached, [])
        # Preserve the V46 peer/refusal against its exact 1d0 reader.
        peer = self.pre_realhost_0175_peer
        self.assertEqual((len(peer), hashlib.sha256(peer).hexdigest()),
                         (262655, '4a233223cbc0fdddd590205eb77208e8d791a998fb3e09cc4b62acc01bd3fa16'))
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(peer, self.pre_realhost_0175_reader)
        self.assertEqual(self.reached, [])
        # The actual current peer cannot acquire either canonical core role.
        peer = (ROOT / 'source-peers/route-graph' / self.compiler_path).read_bytes()
        self.assertEqual((len(peer), hashlib.sha256(peer).hexdigest()),
                         (258474, 'a684b42d3a941befb6647d1f9b44f8c7dbdc39f21427f8dab5f5b0a63b3ab8ce'))
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(peer)
        self.assertEqual(self.reached, [])
        with self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
            self.attempt(peer, self.pre_managed_named_reader)
        self.assertEqual(self.reached, [])

    def test_changed_and_foreign_compilers_refuse_before_acquisition(self):
        # Catches adaptive approval, same-size drift and syntax-only admission.
        changed = bytes([self.current_compiler[0] ^ 1]) + self.current_compiler[1:]
        for label, raw in [('same-size drift', changed), ('foreign valid Python', b'FOREIGN = True\n'), ('empty', b'')]:
            with self.subTest(input=label), self.assertRaisesRegex(ValueError, '^unqualified native compiler$'):
                self.attempt(raw)
            self.assertEqual(self.reached, [])

    @unittest.skipUnless(os.name == 'posix', 'POSIX source alias and link controls')
    def test_source_alias_and_multiple_links_remain_refused(self):
        # Catches replacement of the ordinary physical source reader by open().
        actual = self.base / 'actual-compiler.py'
        actual.write_bytes(self.current_compiler)
        self.compiler.symlink_to(actual)
        with self.assertRaisesRegex(ValueError, '^operand alias$'):
            self.attempt(self.current_compiler, replace_compiler=False)
        self.compiler.unlink()
        os.link(actual, self.compiler)
        with self.assertRaisesRegex(ValueError, '^operand is not a bounded ordinary file$'):
            self.attempt(self.current_compiler, replace_compiler=False)
        self.assertEqual(self.reached, [])


class JoinCases(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        repo = base / 'repo'
        run = repo / '.IMPLEMENTAUDIT/runs/offline'
        run.mkdir(parents=True)
        inputs = repo / 'u5-archive-inputs'
        inputs.mkdir()
        (repo/'.git').mkdir()
        sample=base/'sample'
        sample.mkdir()
        def git(*args):
            return subprocess.check_output(['git','-C',str(sample),*args],stderr=subprocess.PIPE)
        git('init','-q','-b','main')
        git('-c','user.email=fixture@example.invalid','-c','user.name=Fixture',
            '-c','commit.gpgsign=false','commit','-q','--allow-empty','-m','bundle fixture')
        self.manifest = run / 'archive-readback-manifest.json'
        self.ops = {}
        state, _ = fixture.fixture()
        n = fixture.node
        nodes = [n('ROOT', None, 'PLAN', requires=['NEXT'])]
        for name in ('A', 'B'):
            p = inputs / name
            raw = (name.lower()*40 + ' refs/heads/main\n').encode()
            if name=='A':
                p.write_bytes(raw)
            else:
                git('bundle','create',str(p),'refs/heads/main')
                raw=p.read_bytes()
            self.ops[name] = dict(path=str(p), sha256=hashlib.sha256(raw).hexdigest(), format='inventory' if name=='A' else 'bundle')
            nodes.append(n(name, 'ROOT', reads=['path:'+p.relative_to(repo).as_posix()],
                future_consumer=dict(node='JOIN', condition='comparison')))
        nodes.extend([n('JOIN','ROOT','JOIN',requires=['A','B'],independent_results=True),
                      n('COMPARE','ROOT',requires=['JOIN']),
                      n('NEXT','ROOT',requires=['COMPARE'], effect='PREPARATION',
                        writes=['semantic:scratch-manifest-records'],
                        future_consumer=dict(node='FINAL',condition='manifest readback')),
                      n('FINAL','ROOT',requires=['NEXT'],reads=['semantic:scratch-manifest-records','path:u5-archive-inputs/A','path:u5-archive-inputs/B'])])
        state.update(nodes=[x['id'] for x in nodes], event=dict(id='initial',kind='RETURN',subject='A'))
        fixture.write_run(run,state,nodes)
        self.args = (run,repo,base/'custody')
        self.kw = dict(join='JOIN', operands=self.ops,manifest_node='NEXT',manifest=self.manifest,reconcile_node='COMPARE',session='offline',host_store=base/'host')

    def dispatch(self):
        r=OfflineReader(*self.args, **self.kw)
        self.addCleanup(r.close)
        r.start()
        r.close()
        rows=sorted(r.candidates().values(),key=lambda v:v['node'])
        self.assertEqual([v['node'] for v in rows],['A','B'])
        return r,rows

    def test_all_and_missing(self):
        r,(a,b)=self.dispatch()
        partial=r.accept([a])
        self.assertEqual(partial['missing'],['B'])
        self.assertEqual(partial['frontier'],r.dispatch['selected'])
        with self.assertRaises(ValueError):
            r.write_manifest(r.dispatch['dispatch_id'])
        self.assertFalse(self.manifest.exists())
        joined=r.accept([b])
        self.assertEqual(joined['frontier']['selected'],['COMPARE'])
        ready=r.compare(joined['frontier']['dispatch_id'])
        self.assertEqual(ready['selected'],['NEXT'])
        self.assertFalse(self.manifest.exists())
        effect=r.write_manifest(ready['dispatch_id'])
        self.assertEqual(effect['sha256'],hashlib.sha256(self.manifest.read_bytes()).hexdigest())
        self.assertEqual(effect['frontier']['selected'],['FINAL'])
        self.assertEqual(r.verify_manifest(effect['frontier']['dispatch_id'])['status'],'VERIFIED')
        with self.assertRaises(ValueError):
            r.write_manifest(joined['frontier']['dispatch_id'])

    def test_stale_duplicate_foreign(self):
        r,(a,b)=self.dispatch()
        r.accept([a])
        for row in [a,dict(b, graph_digest='0'*64),dict(b,evidence_digest='1'*64)]:
            with self.assertRaises(ValueError):
                r.accept([row])
            self.assertEqual(set(r.accepted),{'A'})
            self.assertIsNone(r.new_frontier)
            self.assertFalse(self.manifest.exists())
        (Path(self.ops['B']['path'])).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'stale graph'):
            r.accept([b])

    def test_duplicate_owner_after_shutdown(self):
        r,rows=self.dispatch()
        other=OfflineReader(*(*self.args[:2],self.args[2].with_name('another')),**self.kw)
        with self.assertRaises(FileExistsError):
            other.start()
        self.assertFalse(self.manifest.exists())

    def test_worker_failure(self):
        p=Path(self.ops['B']['path'])
        raw=b'not a bundle'
        p.write_bytes(raw)
        self.ops['B']['sha256']=hashlib.sha256(raw).hexdigest()
        r=OfflineReader(*self.args,**self.kw)
        r.start()
        r.close()
        self.assertEqual(r.phase,'FAILED')
        self.assertFalse((r.ledger/'accepted.json').exists())

    def damaged(self,change):
        r,rows=self.dispatch()
        joined=r.accept(rows)
        ready=r.compare(joined['frontier']['dispatch_id'])
        effect=r.write_manifest(ready['dispatch_id'])
        self.manifest.write_bytes(change(self.manifest.read_bytes()))
        with self.assertRaisesRegex(ValueError,'manifest comparison refused'):
            r.verify_manifest(effect['frontier']['dispatch_id'])
        self.assertFalse((r.ledger/'verified.json').exists())

    def test_changed_join(self):
        self.damaged(lambda b:b.replace(b'"join":"JOIN"',b'"join":"OTHER"'))

    def test_extra_whitespace(self):
        self.damaged(lambda b:b+b' ')

    def test_truncated(self):
        self.damaged(lambda b:b[:-1])

    def test_native_entry_refuses_unclaimed_run(self):
        """The real native-acquisition predicate rejects an explicit constructed graph."""
        acquired = []

        class ConstructedAcquisition(reader.NativeJoinReader):
            def _acquire(self):
                graph = self.compiler.read_native_run_v1(self.run, input_root=self.repo)
                acquired.append(graph['binding']['acquisition'])
                # Supply the actual offline projection at the acquisition seam;
                # execute the native reader's real predicate without a host call.
                with mock.patch.object(self.compiler, 'read_native_run_v1', return_value=graph):
                    return super()._acquire()

            def _host(self, graph):
                raise AssertionError('constructed refusal reached host receiving')

        with mock.patch('subprocess.Popen', side_effect=AssertionError('constructed refusal dispatched a child')):
            with self.assertRaisesRegex(ValueError, '^native controller unavailable$'):
                ConstructedAcquisition(*self.args, **self.kw)
        self.assertEqual(acquired, ['CONSTRUCTED_FILESYSTEM'])
        self.assertFalse(self.args[2].exists())
        self.assertFalse(self.manifest.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
