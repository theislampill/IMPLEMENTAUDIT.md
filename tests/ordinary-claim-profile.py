#!/usr/bin/env python3
"""Finite source/profile controls; constructed transport, no native or ref effects."""
import argparse
import ast
import contextlib
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("role", choices=("canonical_plugin", "standalone_compatibility"))
parser.add_argument("companion", type=Path)
arguments = parser.parse_args()
FULL = ROOT / "skills/implementaudit/scripts/claim-run-rotation.py"
PROJECTED = arguments.companion.resolve(strict=True)
CUSTODY = FULL.with_name("canonical_custody.py")

class NativeInputError(ValueError):
    pass

NATIVE = types.SimpleNamespace(NativeInputError=NativeInputError)

class Probe:
    def __init__(self, name, calls): self.name, self.calls = name, calls
    def verify(self): self.calls.append(self.name + '.verify')
    def prepare_v1(self, *args): raise AssertionError('fresh prepare effect attempted')
    def resolve_v1(self, *args): raise AssertionError('fresh source consumed')

class ProfileControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='ordinary-claim-profile-')
        cls.base = Path(cls.temporary.name)
        cls.repo = cls.base / 'target'; cls.repo.mkdir()
        cls.modules = []
        for name, source in [('full', FULL), ('ordinary', PROJECTED)]:
            directory = cls.base / name; directory.mkdir()
            target = directory / 'claim-run-rotation.py'
            target.write_bytes(source.read_bytes())
            (directory / CUSTODY.name).write_bytes(source.with_name(CUSTODY.name).read_bytes())
            module_name = '_r0034_claim_profile_' + name
            module = types.ModuleType(module_name); module.__file__ = str(target)
            sys.modules[module_name] = module
            exec(compile(target.read_bytes(), str(target), 'exec', dont_inherit=True), module.__dict__)
            cls.modules.append(module)
        cls.full, cls.ordinary = cls.modules
        spec = importlib.util.spec_from_file_location('ordinary_claim_package_owner', ROOT / 'scripts/package-contract.py')
        cls.package = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.package)
        with mock.patch.object(cls.package, '_ordinary_claim_interval_projection', side_effect=lambda raw: raw):
            cls.interval_predecessor = cls.package.ordinary_claim_pair(ROOT, arguments.role)['claim-run-rotation.py']

    @classmethod
    def tearDownClass(cls):
        for module in cls.modules: sys.modules.pop(module.__name__, None)
        cls.temporary.cleanup()

    def context(self):
        return dict(repo=self.repo, controller='profile-control', claim_id='a'*32,
                    run_root_identity='.IMPLEMENTAUDIT/runs/profile-ABC123', controller_oid='6'*40,
                    controller_ref='refs/implementaudit/controllers/profile-control',
                    pointer_ref='refs/implementaudit/current-generations/profile-control',
                    marker_ref='refs/implementaudit/current-generation-migrations/profile-control',
                    invalidation_ref='refs/implementaudit/invalidations/profile-control')

    def selection(self, context):
        value = {k: context[k] for k in ('controller','claim_id','run_root_identity')}
        value.update(repo=str(context['repo']), issuer='fixture-issuer', source_owner='fixture-owner',
                     source_contract_sha256='a'*64, provider_selection_sha256='b'*64,
                     producer_sha256='c'*64, owner_decision_locator='constructed-only')
        return value

    def c02_selection(self, context):
        value = {k: context[k] for k in ('controller','claim_id','run_root_identity')}
        value.update(repo=str(context['repo']), census_owner='fixture-owner', issuer='fixture-issuer',
                     source_contract_locator='constructed-source', owner_decision_locator='constructed-decision')
        return value

    def message(self, action):
        try: action()
        except Exception as exc: return type(exc).__name__, str(exc)
        self.fail('expected bounded refusal')

    def test_public_and_history_source_identity(self):
        full, normal = (ast.parse(p.read_bytes()) for p in (FULL, PROJECTED))
        defs = lambda tree: {n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        a, b = defs(full), defs(normal)
        public = {name for name in a if not name.startswith('_')}
        self.assertEqual(len(public),105)
        self.assertEqual(len(public - {'materialize_c02_owner_revisions_v1'}),104)
        for name in public | {'_c02_read_correction_v1','_c02_retained_decisions_v1',
                '_c02_admission_material_v1','_c02_validate_admission_record_v1','_read_generation_evidence_v1',
                '_private_native_input_selection_v1','_native_selection_v1','_h0_mechanical_source_template_v1','_mkdir_safe',
                '_C02PublicationInputs','_c02_compose_live_inputs_v1'}:
            if name == 'materialize_c02_owner_revisions_v1':
                # Explicit exception: 104 public bodies remain exact under the
                # existing role rules. This closed native effect keeps its ABI,
                # documentation, Git scope and original initial live guard.
                self.assertEqual(ast.dump(a[name].args),ast.dump(b[name].args))
                self.assertEqual(ast.get_docstring(a[name]),ast.get_docstring(b[name]))
                self.assertEqual([ast.dump(n) for n in a[name].decorator_list],
                                 [ast.dump(n) for n in b[name].decorator_list])
                self.assertEqual([ast.dump(n) for n in a[name].body[:2]],
                                 [ast.dump(n) for n in b[name].body[:2]])
                self.assertEqual(len(b[name].body),3)
                self.assertIsInstance(b[name].body[-1],ast.Raise)
            elif name == "git_environment" and arguments.role == "canonical_plugin":
                # The separately received role delta replaces only its explicit
                # Pro propagation branch; every default environment statement
                # and the ordinary profile's remaining public bodies are exact.
                before, after = copy.deepcopy(a[name]), copy.deepcopy(b[name])
                for node in (before, after):
                    branches = [item for item in node.body if isinstance(item, ast.If)
                                and any(isinstance(v, ast.Constant) and v.value == "IMPLEMENTAUDIT_PYTHON_PROFILE"
                                        for v in ast.walk(item.test))]
                    self.assertEqual(len(branches), 1)
                    node.body.remove(branches[0])
                self.assertEqual(ast.dump(before), ast.dump(after), name)
            else:
                self.assertEqual(ast.dump(a[name]),ast.dump(b[name]),name)
        closed_data = {"_NATIVE_INPUT_RESOLVED_V1", "_NATIVE_INPUT_BINARY_PIN_V1", "_NATIVE_PREPARATION_SOURCE_KEYS_V1"}
        def retained_initialization(node):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                return False
            if isinstance(node, ast.Assign) and any(isinstance(item, ast.Name) and item.id in closed_data for item in node.targets):
                return False
            if isinstance(node, ast.Import) and any(item.asname == "_c02_threading" for item in node.names):
                return False
            return True
        self.assertEqual([ast.dump(n) for n in full.body if retained_initialization(n)],
                         [ast.dump(n) for n in normal.body if retained_initialization(n)])
        for name in closed_data | {"_c02_threading"}:
            self.assertFalse(any(isinstance(n, ast.Name) and n.id == name for n in ast.walk(normal)), name)
        # Reflection-based live projection pins are retained, never mistaken
        # for dead names merely because their consumers use globals().get.
        for name in ("_PROJECTION_MODULE_BYTES", "_PROJECTION_MODULE_SHA256"):
            expected = [ast.dump(n) for n in full.body if isinstance(n, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
            actual = [ast.dump(n) for n in normal.body if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
            self.assertTrue(expected)
            self.assertEqual(expected, actual)
        self.assertEqual(set(a)-set(b), {'_hold_native_input_image_v1','_native_preparation_source_v1',
            '_NativePreparationConsumerV1','_native_preparation_require_consumer_v1','_validate_native_revision_v1',
            '_resolve_c02_materializer_capabilities_v1','_c02_withdraw_owned_revision_v1','_C02OwnedOperation',
            '_resolve_c02_source_owner_v1'})

    def test_invalid_controller_refusal_is_unchanged(self):
        for value in (None, '', 'UPPER', 'a'*49):
            replies = [self.message(lambda m=m: m._resolve_native_input_state_v1(NATIVE,value)) for m in self.modules]
            self.assertEqual(replies,[('NativeInputError','NATIVE_INPUT_EXISTING_OWNER_SELECTION_ABSENT')]*2)

    def test_closed_c02_selection_has_one_explicit_public_body_exception(self):
        before, after = (ast.parse(raw) for raw in (self.interval_predecessor, PROJECTED.read_bytes()))
        defs = lambda tree: {n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        old, new = defs(before), defs(after)
        self.assertEqual(set(old)-set(new), {'_resolve_c02_source_owner_v1'})
        self.assertEqual(set(new)-set(old), set())
        selected = {'_c02_project_owned_interval_v1','_c02_source_census_v1',
                    'materialize_c02_owner_revisions_v1'}
        self.assertEqual({name for name in new if ast.dump(old[name]) != ast.dump(new[name])}, selected)
        self.assertEqual([ast.dump(n) for n in before.body if not isinstance(n,(ast.FunctionDef,ast.ClassDef))],
                         [ast.dump(n) for n in after.body if not isinstance(n,(ast.FunctionDef,ast.ClassDef))])
        for name in selected:
            self.assertEqual(ast.dump(old[name].args), ast.dump(new[name].args))
            self.assertEqual(ast.get_docstring(old[name]), ast.get_docstring(new[name]))
            self.assertEqual([ast.dump(n) for n in old[name].decorator_list],
                             [ast.dump(n) for n in new[name].decorator_list])
        for name in ('_c02_source_census_v1','materialize_c02_owner_revisions_v1'):
            self.assertEqual([ast.dump(n) for n in old[name].body[:2]],
                             [ast.dump(n) for n in new[name].body[:2]])

    def test_materializer_initial_live_refusal_precedes_source_or_effect(self):
        results = []
        for m in self.modules:
            calls = []
            @contextlib.contextmanager
            def scope(*args):
                calls.append('git-scope-open')
                try: yield
                finally: calls.append('git-scope-close')
            real_require = m._c02_require_live_operation_v1
            def require(context):
                calls.append('live-operation-check')
                return real_require(context)
            with contextlib.ExitStack() as patches:
                patches.enter_context(mock.patch.object(m._CUSTODY, 'git_scope', side_effect=scope))
                patches.enter_context(mock.patch.object(m, 'fixed_git', return_value='constructed-git-not-invoked'))
                patches.enter_context(mock.patch.object(m, 'git_environment', return_value={}))
                patches.enter_context(mock.patch.object(m, '_c02_require_live_operation_v1', side_effect=require))
                for name in ('rotation_lease', 'native_resume_source', '_c02_project_owned_interval_v1',
                             'write_blob', 'update_refs'):
                    patches.enter_context(mock.patch.object(m, name, side_effect=AssertionError('unavailable C02 crossed ' + name)))
                result = self.message(lambda: m.materialize_c02_owner_revisions_v1(self.context(), 'untrusted-token', {}))
            results.append((result, calls))
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[1], (('RotationError', 'C02 accepting effect requires the existing owned-stdio live operation'),
                                     ['git-scope-open', 'live-operation-check', 'git-scope-close']))

    def test_selected_interval_refuses_before_any_owner_or_history_read(self):
        m = self.ordinary
        with contextlib.ExitStack() as patches:
            for name in ('_c02_materializer_selection_v1', 'invalidation_record', 'require_anchor',
                         '_c02_read_correction_v1', '_c02_retained_decisions_v1'):
                patches.enter_context(mock.patch.object(m, name, side_effect=AssertionError('unavailable interval crossed ' + name)))
            self.assertEqual(self.message(lambda: m._c02_project_owned_interval_v1(self.context(), {}, {})),
                             ('RotationError', 'C02 accepting effect requires the existing owned-stdio live operation'))

    def test_census_and_preparation_preserve_arguments_refusal_and_scope_cleanup(self):
        for entry in ('_c02_source_census_v1','prepare_c02_correction_v1'):
            results=[]
            for m in self.modules:
                calls=[]
                @contextlib.contextmanager
                def scope(*args):
                    calls.append('scope-open')
                    try: yield
                    finally: calls.append('scope-close')
                def argument(name):
                    calls.append(name)
                    return object()
                real_require=m._c02_require_live_operation_v1
                def require(context):
                    calls.append('live-guard')
                    return real_require(context)
                with contextlib.ExitStack() as patches:
                    patches.enter_context(mock.patch.object(m._CUSTODY,'git_scope',side_effect=scope))
                    patches.enter_context(mock.patch.object(m,'fixed_git',return_value='not-invoked'))
                    patches.enter_context(mock.patch.object(m,'git_environment',return_value={}))
                    patches.enter_context(mock.patch.object(m,'_c02_require_live_operation_v1',side_effect=require))
                    for name in ('exact_authority_token','invalidation_record','_resolve_c02_source_owner_v1',
                                 'managed','read_ref','read_blob','write_blob','update_refs'):
                        patches.enter_context(mock.patch.object(m,name,create=True,
                            side_effect=AssertionError('closed census crossed '+name)))
                    result=self.message(lambda: getattr(m,entry)(self.context(),argument('token'),argument('decision')))
                results.append((result,calls))
            expected=['token','decision','live-guard']
            if entry=='prepare_c02_correction_v1': expected=['token','decision','scope-open','live-guard','scope-close']
            self.assertEqual(results[0],results[1])
            self.assertEqual(results[1],(('RotationError','C02 accepting effect requires the existing owned-stdio live operation'),expected))

    def test_fresh_admission_keeps_its_read_prefix_before_closed_census(self):
        results=[]
        for m in self.modules:
            calls=[]
            def read_correction(context,oid):
                calls.append(('correction-read',oid))
                return {'observation':{'invalidation_oid':'a'*40},'decision':{}}
            real_require=m._c02_require_live_operation_v1
            def require(context):
                calls.append(('live-guard',context['controller']))
                return real_require(context)
            with mock.patch.object(m,'_c02_read_correction_v1',side_effect=read_correction), \
                 mock.patch.object(m,'_c02_require_live_operation_v1',side_effect=require), \
                 mock.patch.object(m,'_c02_admission_material_v1',side_effect=AssertionError('admission tail reached')):
                result=self.message(lambda: m._c02_fresh_admission_v1(self.context(),'b'*40,{}))
            results.append((result,calls))
        self.assertEqual(results[0],results[1])
        self.assertEqual(results[1],(('RotationError','C02 accepting effect requires the existing owned-stdio live operation'),
            [('correction-read','b'*40),('live-guard','profile-control')]))

    def test_selected_c02_entries_refuse_if_live_guard_unexpectedly_returns(self):
        m=self.ordinary
        for entry in ('_c02_project_owned_interval_v1','_c02_source_census_v1','materialize_c02_owner_revisions_v1'):
            calls=[]
            @contextlib.contextmanager
            def scope(*args):
                calls.append('scope-open')
                try: yield
                finally: calls.append('scope-close')
            context=self.context()
            with contextlib.ExitStack() as patches:
                patches.enter_context(mock.patch.object(m._CUSTODY,'git_scope',side_effect=scope))
                patches.enter_context(mock.patch.object(m,'fixed_git',return_value='not-invoked'))
                patches.enter_context(mock.patch.object(m,'git_environment',return_value={}))
                guard=patches.enter_context(mock.patch.object(m,'_c02_require_live_operation_v1',return_value=object()))
                for name in ('exact_authority_token','invalidation_record','rotation_lease','native_resume_source',
                             'read_ref','read_refs','read_blob','write_blob','update_refs'):
                    patches.enter_context(mock.patch.object(m,name,side_effect=AssertionError('closed tail crossed '+name)))
                result=self.message(lambda: getattr(m,entry)(context,object(),{}))
                guard.assert_called_once_with(context)
            self.assertEqual(result,('RotationError','C02 accepting effect requires the existing owned-stdio live operation'))
            self.assertEqual(calls,['scope-open','scope-close'] if entry=='materialize_c02_owner_revisions_v1' else [])

    def test_interval_projection_rejects_new_setters_aliases_and_consumers(self):
        variants = {
            'setter': b'\n_C02_LIVE_OPERATION_V1.set(None)\n',
            'alias': b'\nnew_operation_alias = _C02_LIVE_OPERATION_V1\n',
            'read': b'\nnew_operation_read = _C02_LIVE_OPERATION_V1.get()\n',
            'observer': b'\ndef new_interval_consumer(context, interval, original):\n    return _c02_project_owned_interval_v1(context, interval, original)\n',
            'indirect': b"\nnew_operation_name = '_C02_LIVE_OPERATION_V1'\n",
            'census-consumer': b'\ndef new_census_consumer(context, token, decision):\n    return _c02_source_census_v1(context, token, decision)\n',
            'resolver-consumer': b'\ndef new_resolver_consumer(context, request):\n    return _resolve_c02_source_owner_v1(context, request)\n',
            'resolver-alias': b'\nresolver_alias = _resolve_c02_source_owner_v1\n',
            'indirect-census': b"\nnew_census_name = '_c02_source_census_v1'\n",
            'indirect-resolver': b"\nnew_resolver_name = '_resolve_c02_source_owner_v1'\n",
        }
        for name, addition in variants.items():
            with self.subTest(name=name), self.assertRaises(self.package.ContractError):
                self.package._ordinary_claim_interval_projection(self.interval_predecessor + addition)
        for old, new in (
            (b"ContextVar('claim_owned_c02_operation', default=None)", b"ContextVar('claim_owned_c02_operation', default=object())"),
            (b'    operation = _c02_require_live_operation_v1(context)\n    if operation.token',
             b'    operation = None\n    if operation.token'),
            (b'    keys = {\'schema\', \'source_owner\', \'source_cutoff\', \'subject\', \'interval_start\', \'interval_end\',',
             b'    # changed interval owner\n    keys = {\'schema\', \'source_owner\', \'source_cutoff\', \'subject\', \'interval_start\', \'interval_end\','),
        ):
            self.assertEqual(self.interval_predecessor.count(old), 1)
            with self.assertRaises(self.package.ContractError):
                self.package._ordinary_claim_interval_projection(self.interval_predecessor.replace(old, new, 1))
        tree=ast.parse(self.interval_predecessor)
        for name in ('_c02_source_census_v1','_resolve_c02_source_owner_v1',
                     'prepare_c02_correction_v1','_c02_fresh_admission_v1','materialize_c02_owner_revisions_v1'):
            node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
            lines=self.interval_predecessor.splitlines(keepends=True)
            lines.insert(node.body[0].lineno-1,b'    # Changed source owner needs receiving.\n')
            with self.subTest(owner=name),self.assertRaises(self.package.ContractError):
                self.package._ordinary_claim_interval_projection(b''.join(lines))

    def test_absent_durable_source_refusal_is_unchanged(self):
        replies=[]
        for m in self.modules:
            with mock.patch.object(m,'discover',side_effect=m.RotationError('constructed absent owner')):
                replies.append(self.message(lambda: m._resolve_native_input_state_v1(NATIVE,'profile-control')))
        self.assertEqual(replies,[('NativeInputError','NATIVE_INPUT_DURABLE_SOURCE_UNAVAILABLE_OR_CONSUMED')]*2)

    def test_fresh_input_held_before_resolve(self):
        m=self.ordinary; calls=[]; context=self.context(); source=Probe('source',calls)
        token=m._FRESH_NATIVE_OPERATION_V1.set((context,source))
        try:
            self.assertEqual(self.message(lambda: m._resolve_native_input_state_v1(NATIVE,context['controller'])),
                             ('NativeInputError','NATIVE_INPUT_DURABLE_SOURCE_UNAVAILABLE_OR_CONSUMED'))
            self.assertEqual(calls,[])
        finally: m._FRESH_NATIVE_OPERATION_V1.reset(token)

    def test_foreign_fresh_controller_preserved(self):
        for m in self.modules:
            token=m._FRESH_NATIVE_OPERATION_V1.set((self.context(),Probe('source',[])))
            try:
                self.assertEqual(self.message(lambda: m._resolve_native_input_state_v1(NATIVE,'foreign')),
                                 ('NativeInputError','FRESH_NATIVE_FOREIGN_CONTROLLER'))
            finally: m._FRESH_NATIVE_OPERATION_V1.reset(token)

    def test_preparation_is_lazy_and_held_before_prepare(self):
        m=self.ordinary; calls=[]; context=self.context()
        token=m._FRESH_NATIVE_OPERATION_V1.set((context,Probe('source',calls)))
        try:
            scope=m._native_preparation_scope_v1(context,Probe('read',calls),Probe('retained',calls),{},1,1)
            self.assertEqual(calls,[])
            self.assertEqual(self.message(scope.__enter__),('RotationError','NATIVE_INPUT_EXISTING_OWNER_SELECTION_ABSENT'))
            self.assertEqual(calls,['read.verify','retained.verify','source.verify'])
        finally: m._FRESH_NATIVE_OPERATION_V1.reset(token)

    def test_foreign_preparation_context_preserved(self):
        for m in self.modules:
            calls=[]; token=m._FRESH_NATIVE_OPERATION_V1.set((self.context(),Probe('source',calls)))
            try:
                scope=m._native_preparation_scope_v1(dict(self.context()),Probe('read',calls),Probe('retained',calls),{},1,1)
                self.assertEqual(self.message(scope.__enter__),('RotationError','fresh native preparation crossed existing owner context'))
                self.assertEqual(calls,[])
            finally: m._FRESH_NATIVE_OPERATION_V1.reset(token)

    def test_nested_preparation_preserved(self):
        for m in self.modules:
            with mock.patch.object(m,'_NATIVE_PREPARATION_CONSUMER_V1',object()):
                scope=m._native_preparation_scope_v1(self.context(),None,None,{},1,1)
                self.assertEqual(self.message(scope.__enter__),('RotationError','native preparation consumer cannot be nested or replayed'))

    def test_selected_native_preparation_still_refuses_before_head_read(self):
        m=self.ordinary; context=self.context(); calls=[]
        with mock.patch.object(m,'_NATIVE_PRIVATE_PROFILE_V1',(self.repo,self.selection(context),(Probe('pin',calls),))), \
             mock.patch.object(m,'_native_preparation_heads_v1',side_effect=AssertionError('native head acquisition attempted')):
            scope=m._native_preparation_scope_v1(context,None,None,{},1,1)
            self.assertEqual(self.message(scope.__enter__),('RotationError','NATIVE_INPUT_EXISTING_OWNER_SELECTION_ABSENT'))
            self.assertEqual(calls,['pin.verify'])

    def test_unselected_c02_public_context_refusal_preserved(self):
        for m in self.modules:
            scope=m.c02_owned_operation_v1(self.context(),'constructed-token',{})
            self.assertEqual(self.message(scope.__enter__),('RotationError','C02 actual scoped owner selection is unavailable or foreign'))

    def test_selected_c02_is_lazy_and_refuses_before_capability_intent_or_ref(self):
        m=self.ordinary; context=self.context(); calls=[]
        selected=m._C02_SELECTED_SOURCE_V1.set((self.c02_selection(context),object(),object()))
        try:
            with contextlib.ExitStack() as patches:
                patches.enter_context(mock.patch.object(m,'exact_authority_token',side_effect=lambda *a: calls.append('invalidation-read') or 'a'*40))
                for name in ('_resolve_c02_materializer_capabilities_v1','_C02OwnedOperation','write_blob','update_refs'):
                    patches.enter_context(mock.patch.object(m,name,side_effect=AssertionError(name+' attempted'),create=True))
                scope=m.c02_owned_operation_v1(context,'constructed-token',{'decision_id':'d'*64})
                self.assertEqual(calls,[])
                self.assertEqual(self.message(scope.__enter__),('RotationError','C02_COMPLETE_ORDERED_INTERVAL_AND_SCOPED_ISSUER_LEASE_UNAVAILABLE'))
                self.assertEqual(calls,['invalidation-read'])
                self.assertIsNone(m._C02_LIVE_OPERATION_V1.get())
        finally: m._C02_SELECTED_SOURCE_V1.reset(selected)

    def test_c02_nesting_refusal_preserved(self):
        for m in self.modules:
            context=self.context(); selected=m._C02_SELECTED_SOURCE_V1.set((self.c02_selection(context),object(),object()))
            active=m._C02_LIVE_OPERATION_V1.set(object())
            try:
                with mock.patch.object(m,'exact_authority_token',return_value='a'*40):
                    scope=m.c02_owned_operation_v1(context,'constructed-token',{})
                    self.assertEqual(self.message(scope.__enter__),('RotationError','nested C02 owner operation is forbidden'))
            finally:
                m._C02_LIVE_OPERATION_V1.reset(active);m._C02_SELECTED_SOURCE_V1.reset(selected)

    def test_inert_revision_plans_preserved(self):
        context=self.context()
        native=[m.prepare_native_source_update_v1(context,{'schema':'implementaudit.native-rotation-source.v3','phase':'READY'},
            {'schema':'implementaudit.native-rotation-owner-grant.v1'},expected_source_oid=None,expected_grant_oid=None) for m in self.modules]
        self.assertEqual(native[0],native[1]);self.assertEqual(native[0]['authority_ceiling'],'INERT_OWNER_UPDATE_PLAN_NO_ADMISSION')
        grant={'schema':'implementaudit.c02-issuer-grant.v1'}
        c02=[m.prepare_c02_owner_revision_update_v1(context,{'schema':'implementaudit.c02-owner-snapshot.v1','grant':grant},grant,
            expected_source_oid=None,expected_grant_oid=None) for m in self.modules]
        self.assertEqual(c02[0],c02[1]);self.assertEqual(c02[0]['authority_ceiling'],'INERT_REVISION_PLAN_NO_EFFECT_AUTHORITY')

    def reconciliation(self,m,*,phase='CLAIMED',bad_join=False):
        context=self.context();calls=[];reservation='d'*32
        source={'phase':phase,'reservation_id':reservation,'transaction_id':'e'*32,
                'binding':{'constructed_subject':'fixture'},'exact_usage':{'response_id':'resp_fixture'},
                'reported_window':{'constructed':True},'cutoff_revision':7}
        observation=dict(source['binding'],exact_usage=source['exact_usage'],reported_window=source['reported_window'],cutoff_revision=7)
        if bad_join: observation['cutoff_revision']=8
        joined={'pointer_oid':'1'*40,'receipt_token':'refs/implementaudit/continuity/profile-control/G0001@'+'2'*40,
                'epoch_oid':'3'*40,'marker_oid':'5'*40,'pointer':{'invalidation_oid':'4'*40},
                'archive_manifest':{'native_input':{'observation':observation}}}
        observed={'controller':context['controller_oid'],'pointer':joined['pointer_oid'],'marker':joined['marker_oid'],'invalidation':'4'*40}
        def write(context,raw):
            calls.append(('object-intent',json.loads(raw)))
            return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        with contextlib.ExitStack() as patches:
            patches.enter_context(mock.patch.object(m,'_NATIVE_PRIVATE_PROFILE_V1',(self.repo,self.selection(context),(Probe('selector',calls),))))
            for name,value in [('read_ref',lambda *a:'7'*40),('read_blob',lambda *a:m.canonical(source)),
                ('require_current_generation_join_v1',lambda *a:copy.deepcopy(joined)),('authorities',lambda *a:dict(observed)),
                ('write_blob',write),('retention_updates',lambda *a:{}),
                ('update_refs',lambda c,u,g:calls.append(('ref-intent',u,g)))]:
                patches.enter_context(mock.patch.object(m,name,side_effect=value))
            result=self.message(lambda:m.reconcile_native_publication_v1(context,reservation)) if bad_join or phase=='READY' else m.reconcile_native_publication_v1(context,reservation)
        return result,calls

    def test_existing_effect_reconciliation_selector_and_terminalization_preserved(self):
        full,normal=[self.reconciliation(m) for m in self.modules]
        self.assertEqual(full,normal)
        self.assertEqual(normal[0]['status'],'EXACT_CANONICAL_JOIN_VERIFIED')
        self.assertEqual(normal[1][0],'selector.verify')
        self.assertEqual(normal[1][1][1]['phase'],'CLOSED')
        self.assertEqual(normal[1][2][0],'ref-intent')

    def test_bad_join_reconciliation_does_not_issue_ref_intent(self):
        full,normal=[self.reconciliation(m,bad_join=True) for m in self.modules]
        self.assertEqual(full,normal)
        self.assertEqual(normal[0],('RotationError','STOP_NATIVE_SOURCE_CLAIM_HAS_NO_EXACT_ACCEPTED_PUBLICATION'))
        self.assertEqual(normal[1],['selector.verify'])

    def test_unissued_source_is_not_reconciliation(self):
        full,normal=[self.reconciliation(m,phase='READY') for m in self.modules]
        self.assertEqual(full,normal)
        self.assertEqual(normal[0],('RotationError','native reservation has no exact issued consumption to reconcile'))
        self.assertEqual(normal[1],['selector.verify'])

if __name__=='__main__':
    result = unittest.main(argv=[sys.argv[0]], verbosity=2, exit=False).result
    print(json.dumps({"scope": "ORDINARY_CLAIM_PROFILE_COMPONENT_ONLY", "role": arguments.role,
                      "tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
                      "source_sha256": hashlib.sha256(FULL.read_bytes()).hexdigest(),
                      "selected_sha256": hashlib.sha256(PROJECTED.read_bytes()).hexdigest(),
                      "native_admission": False, "operational_admission": False}, sort_keys=True))
    sys.exit(not result.wasSuccessful())
