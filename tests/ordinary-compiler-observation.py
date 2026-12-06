#!/usr/bin/env python3
"""Actual constructed files; never a native controller/acquisition qualification."""
import argparse,ast,contextlib,copy,hashlib,importlib.util,json,sys
from pathlib import Path
import tempfile,types,unittest
from unittest import mock
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("compiler",type=Path)
arguments=parser.parse_args()
SELECTED=arguments.compiler.resolve(strict=True)
HERE=None
PATHS=[]


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

class ObservationControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global HERE,PATHS
        cls.scratch=tempfile.TemporaryDirectory(prefix='ordinary-compiler-observation-')
        HERE=Path(cls.scratch.name)
        package=load('compiler_projection_package',ROOT/'scripts/package-contract.py')
        cls.package=package
        full=(ROOT/'skills/implementaudit/scripts/compile-work-graph.py').read_bytes()
        # Construct the already received five-acquisition-boundary predecessor
        # from the current full owner, without the new one-helper selection.
        # It is a comparison fixture, never an admitted runtime/authority path.
        with mock.patch.object(package,'_ordinary_compiler_observation_projection',side_effect=lambda raw:raw):
            baseline=package.ordinary_compiler_projection(full)
        PATHS=[HERE/'compile-baseline.py',HERE/'compile-selected.py']
        PATHS[0].write_bytes(baseline);PATHS[1].write_bytes(SELECTED.read_bytes())
        cls.modules=[load('baseline_compiler',PATHS[0]),load('specialized_compiler',PATHS[1])]
        with mock.patch.object(package,'_ordinary_compiler_envelope_projection',side_effect=lambda raw:raw):
            cls.envelope_predecessor=package.ordinary_compiler_projection(full)
        envelope_path=HERE/'compile-envelope-predecessor.py';envelope_path.write_bytes(cls.envelope_predecessor)
        cls.envelope_modules=[load('envelope_predecessor',envelope_path),cls.modules[1]]
        cls.fixture=load('existing_constructed_fixtures',ROOT/'tests/native-work-graph-cases.py')
        cls.root=Path(cls.scratch.name)/'run';cls.root.mkdir()
        cls.fixture.write_run(cls.root,*cls.fixture.fixture())
    @classmethod
    def tearDownClass(cls):cls.scratch.cleanup()

    def observed(self,m,**options):
        trace=[];options=dict(options);episode=options.pop('episode',False)
        mutate=options.pop('mutate',None);abort=options.pop('abort',False)
        outputs=[] if episode else None;sources=[];closures=[]
        with contextlib.ExitStack() as patches:
            for name,label in [('_constructed_source_snapshot_v1','sources'),('_acquire_constructed_read_set_v1','inputs'),('_compile_native_documents_v1','compile')]:
                original=getattr(m,name)
                def call(*args,_original=original,_label=label,**kwargs):
                    trace.append(_label+(':preliminary' if kwargs.get('acquire_only') else ':complete') if _label=='compile' else _label)
                    return _original(*args,**kwargs)
                patches.enter_context(mock.patch.object(m,name,side_effect=call))
            try:
                with m.observe_native_run_v1(self.root,_continuity_sources=sources,_continuity_closures=closures,
                        _episode_outputs=outputs,**options) as raw:
                    trace.append('yield');projection=json.loads(raw)
                    if mutate is not None:mutate()
                    if abort:raise RuntimeError('constructed caller abort')
                result=('OK',projection)
            except Exception as exc:result=(type(exc).__name__,str(exc))
        return result,trace,outputs,sources,closures

    def test_only_exact_private_body_changes(self):
        a,b=[ast.parse(p.read_bytes()) for p in PATHS]
        defs=lambda tree:{n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        x,y=defs(a),defs(b);self.assertEqual(x.keys(),y.keys())
        self.assertEqual([n for n in x if ast.dump(x[n])!=ast.dump(y[n])],['_observe_native_run_current_sources_v1'])
        self.assertEqual(len([n for n in x if not n.startswith('_')]),39)
        for name in ['_native_validate_node','_native_validate_context','_native_validate_binding','_compile_native_documents_v1']:
            self.assertEqual(ast.dump(x[name]),ast.dump(y[name]))
        self.assertEqual([ast.dump(n) for n in a.body if not isinstance(n,(ast.FunctionDef,ast.ClassDef))],
                         [ast.dump(n) for n in b.body if not isinstance(n,(ast.FunctionDef,ast.ClassDef))])
        name='_observe_native_run_current_sources_v1'
        self.assertEqual(ast.dump(x[name].args),ast.dump(y[name].args));self.assertEqual(ast.get_docstring(x[name]),ast.get_docstring(y[name]))

    def test_constructed_projection_and_order_equal(self):
        a,b=[self.observed(m) for m in self.modules];self.assertEqual(a,b)
        self.assertEqual(b[0][0],'OK');self.assertEqual(b[1],['sources','compile:preliminary','inputs','compile:complete','yield','sources','inputs'])
        self.assertEqual([m.read_native_run_v1(self.root) for m in self.modules],[b[0][1]]*2)

    def test_closed_envelope_selection_has_exact_private_scope(self):
        before,after=[ast.parse(raw) for raw in (self.envelope_predecessor,SELECTED.read_bytes())]
        defs=lambda tree:{n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        old,new=defs(before),defs(after);self.assertEqual(old.keys(),new.keys())
        self.assertEqual([name for name in old if ast.dump(old[name])!=ast.dump(new[name])],['_observe_native_sources_v2'])
        closed={'_NATIVE_REQUIRE_VERIFICATION_EQUIVALENCE','_NATIVE_COMBINED_CURRENT_PAIR_V1'}
        def retained(node):
            return not isinstance(node,(ast.FunctionDef,ast.ClassDef)) and not (
                isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in closed for t in node.targets))
        self.assertEqual([ast.dump(n) for n in before.body if retained(n)],
                         [ast.dump(n) for n in after.body if retained(n)])
        name='_observe_native_sources_v2'
        self.assertEqual(ast.dump(old[name].args),ast.dump(new[name].args))
        self.assertEqual(ast.get_docstring(old[name]),ast.get_docstring(new[name]))

    def test_all_native_envelopes_refuse_lazily_before_filesystem_observation(self):
        names=('observe_native_run_sources_v1','observe_native_run_sources_v2',
               'observe_native_run_episode_sources_v1','observe_native_run_episode_sources_v2')
        for name in names:
            for repository in (None,self.root):
                replies=[]
                for m in self.envelope_modules:
                    with contextlib.ExitStack() as patches:
                        for leaf in ('_constructed_source_snapshot_v1','_acquire_constructed_read_set_v1',
                                     '_compile_native_documents_v1'):
                            patches.enter_context(mock.patch.object(m,leaf,side_effect=AssertionError('unavailable envelope crossed '+leaf)))
                        manager=getattr(m,name)(self.root,repository)
                        try:
                            with manager:self.fail('unavailable envelope yielded')
                        except m.WorkGraphError as exc:replies.append(str(exc))
                expected=('native source observation requires actual repository continuity' if repository is None
                          else 'native static source owner is unavailable or changed')
                self.assertEqual(replies,[expected,expected],name)

    def test_native_envelope_preserves_argument_evaluation_before_closed_entry(self):
        outcomes=[]
        for m in self.envelope_modules:
            trace=[]
            class Episode:
                def __bool__(self):trace.append('episode-truth');return True
            class Version:
                def __eq__(self,other):trace.append(('version-equality',other));return True
            manager=m._observe_native_sources_v2(self.root,self.root,None,None,version=Version(),episode=Episode())
            self.assertEqual(trace,[],'context-manager construction must remain lazy')
            try:
                with manager:self.fail('unavailable envelope yielded')
            except m.WorkGraphError as exc:result=str(exc)
            outcomes.append((result,trace))
        self.assertEqual(outcomes[0],outcomes[1])
        self.assertEqual(outcomes[1],('native static source owner is unavailable or changed',
                                     ['episode-truth',('version-equality',2)]))

    def test_envelope_projection_rejects_reopened_acquisition_and_profile_uses(self):
        raw=self.envelope_predecessor
        variants=[raw+b'\nnew_profile_use = _NATIVE_REQUIRE_VERIFICATION_EQUIVALENCE\n',
                  raw+b"\nnew_profile_name = '_NATIVE_COMBINED_CURRENT_PAIR_V1'\n",
                  raw.replace(b'    sources, episodes, closures = [], [], []\n',
                              b'    sources, episodes, closures = [], [], []  # owner drift\n',1)]
        tree=ast.parse(raw);node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_native_continuity')
        lines=raw.splitlines(keepends=True);lines[node.body[-1].lineno-1:node.body[-1].end_lineno]=[b'    return {}\n']
        variants.append(b''.join(lines))
        for index,value in enumerate(variants):
            self.assertNotEqual(value,raw)
            with self.subTest(index=index),self.assertRaises(self.package.ContractError):
                self.package._ordinary_compiler_envelope_projection(value)

    def test_optional_episode_outputs_none_and_no_continuity_outputs(self):
        a,b=[self.observed(m,episode=True) for m in self.modules];self.assertEqual(a,b)
        self.assertEqual(b[2:],([None],[],[]))

    def test_expected_current_refuses_after_inputs_before_projection(self):
        for constraint in ({},'untrusted',False):
            a,b=[self.observed(m,expected_current=constraint,episode=True) for m in self.modules];self.assertEqual(a,b)
            self.assertEqual(b[0],('WorkGraphError','current corroboration requires the native route owner'))
            self.assertEqual(b[1],['sources','compile:preliminary','inputs']);self.assertEqual(b[2],[])

    def test_native_prefix_refuses_before_constructed_acquisition(self):
        for m in self.modules:
            result=self.observed(m,repo_root=self.root)
            self.assertEqual(result[0],('WorkGraphError','native static source owner is unavailable or changed'))
            self.assertEqual(result[1],[])

    def test_native_prefix_validation_errors_unchanged(self):
        for key,value,message in [('_continuity_sources',{},'native continuity source output must be a private list'),
                ('_continuity_closures',(),'native closure output must be a private list')]:
            result=[]
            for m in self.modules:
                try:
                    with m.observe_native_run_v1(self.root,self.root,**{key:value}):self.fail('native profile returned')
                except m.WorkGraphError as exc:result.append(str(exc))
            self.assertEqual(result,[message,message])

    def test_alternate_input_root_preserved(self):
        alternative=Path(self.scratch.name)/'inputs';alternative.mkdir(exist_ok=True)
        (alternative/'inputs').mkdir(exist_ok=True)
        for path in (self.root/'inputs').iterdir():(alternative/'inputs'/path.name).write_bytes(path.read_bytes())
        a,b=[self.observed(m,input_root=alternative) for m in self.modules];self.assertEqual(a,b);self.assertEqual(b[0][0],'OK')

    def test_source_drift_after_yield_refuses_at_first_closing_read(self):
        path=self.root/'STATE.md';original=path.read_bytes();results=[]
        try:
            for m in self.modules:
                path.write_bytes(original)
                results.append(self.observed(m,mutate=lambda:path.write_bytes(original+b'\n')))
        finally:path.write_bytes(original)
        self.assertEqual(results[0],results[1]);self.assertEqual(results[1][0],('WorkGraphError','native source changed during intake'))
        self.assertEqual(results[1][1][-1],'sources');self.assertEqual(results[1][1].count('inputs'),1)

    def test_input_drift_after_yield_refuses_at_second_closing_read(self):
        path=self.root/'inputs/a.txt';original=path.read_bytes();results=[]
        try:
            for m in self.modules:
                path.write_bytes(original)
                results.append(self.observed(m,mutate=lambda:path.write_bytes(original+b'drift\n')))
        finally:path.write_bytes(original)
        self.assertEqual(results[0],results[1]);self.assertEqual(results[1][0],('WorkGraphError','native inputs changed during intake'))
        self.assertEqual(results[1][1][-2:],['sources','inputs'])

    def test_source_population_drift_refuses(self):
        path=self.root/'tasks/extra.md';results=[]
        try:
            for m in self.modules:
                path.unlink(missing_ok=True)
                results.append(self.observed(m,mutate=lambda:path.write_bytes(b'# added\n')))
        finally:path.unlink(missing_ok=True)
        self.assertEqual(results[0],results[1]);self.assertNotEqual(results[1][0][0],'OK')

    def test_constructed_path_does_not_execute_present_route_sibling(self):
        target=HERE/'route-transaction.py';self.assertFalse(target.exists())
        target.write_text("raise AssertionError('constructed path imported repository route')\n")
        try:
            a,b=[self.observed(m) for m in self.modules];self.assertEqual(a,b);self.assertEqual(b[0][0],'OK')
        finally:target.unlink()

    def test_caller_abort_does_not_become_projection_success(self):
        a,b=[self.observed(m,abort=True) for m in self.modules];self.assertEqual(a,b)
        self.assertEqual(b[0],('RuntimeError','constructed caller abort'));self.assertEqual(b[1][-1],'yield')

if __name__=='__main__':
    result=unittest.main(argv=[sys.argv[0]],verbosity=2,exit=False).result
    print(json.dumps({"scope":"CONSTRUCTED_COMPILER_OBSERVATION_COMPONENT_ONLY",
        "tests":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),
        "selected_sha256":hashlib.sha256(SELECTED.read_bytes()).hexdigest(),
        "native_admission":False,"operational_admission":False},sort_keys=True))
    sys.exit(not result.wasSuccessful())
