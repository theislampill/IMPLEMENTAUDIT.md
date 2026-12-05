"""Offline JOIN controls with a constructed graph and real child processes."""
import subprocess
import os
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reader = load('reader', 'scripts/native-join-completion.py')
fixture = load('fixture', 'tests/native-work-graph-cases.py')


class SourceBindingCases(unittest.TestCase):
    def test_exact_source_successors_and_changed_bytes_before_execution(self):
        """Stop at module creation: no compiler execution, host read or JOIN."""
        class ReceivedCompiler(Exception):
            pass
        names = (
            'test-support/r0034-ordinary-caller-history/pre-r0034-source/skills/implementaudit/scripts/compile-work-graph.py',
            'test-support/r0034-readable-c5-history/v37-source/skills/implementaudit/scripts/compile-work-graph.py',
            'skills/implementaudit/scripts/compile-work-graph.py',
        )
        with tempfile.TemporaryDirectory(prefix='join-source-only-') as temporary:
            root = Path(temporary).resolve()
            source = root / 'skills/implementaudit/scripts/compile-work-graph.py'
            source.parent.mkdir(parents=True)
            def receive():
                return reader.NativeJoinReader(None, None, None, join='', operands={},
                    reconcile_node='', manifest_node='', manifest=None, session='', host_store=None)
            with mock.patch.object(reader, '__file__', str(root / 'scripts/native-join-completion.py')):
                for name in names:
                    raw = (ROOT / name).read_bytes()
                    source.write_bytes(raw)
                    with self.subTest(source=name), mock.patch.object(reader.types, 'ModuleType',
                            side_effect=ReceivedCompiler) as compiler:
                        with self.assertRaises(ReceivedCompiler):
                            receive()
                        compiler.assert_called_once_with('_native_join_compiler')
                    source.write_bytes(raw + b'\n')
                    with self.subTest(drift=name), mock.patch.object(reader.types, 'ModuleType') as compiler:
                        with self.assertRaisesRegex(ValueError, 'unqualified native compiler'):
                            receive()
                        compiler.assert_not_called()


class OfflineReader(reader.NativeJoinReader):
    def _host(self,graph):
        return dict(offline=True)

    def _acquire(self):
        return self.compiler.read_native_run_v1(self.run, input_root=self.repo)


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
        with self.assertRaises(Exception):
            reader.NativeJoinReader(*self.args,**self.kw)
        self.assertFalse(self.args[2].exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
