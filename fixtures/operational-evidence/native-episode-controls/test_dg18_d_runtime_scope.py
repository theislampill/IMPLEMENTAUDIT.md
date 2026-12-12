#!/usr/bin/env python3
"""Finite CAP one-runtime controls, with the existing declared native seams.

The actual complete CAP D-owner context and actual selected-CLAIM validator
execute. Canonical current-generation/route, native custody/provider/capture,
and source-loader results remain constructed as in the inherited tail bank.
These controls prove acquisition/refusal/scope behavior, not native entitlement
or whole-operation memory qualification. The real retained owner diagnostic
and later composed control provide the distinct actual-mechanism predicates.
"""
from __future__ import annotations
import argparse,ast,copy,hashlib,importlib.util,json,resource,sys,time,types,unittest
from pathlib import Path
sys.dont_write_bytecode=True
p=argparse.ArgumentParser(add_help=False);p.add_argument('--repo-root',type=Path,required=True)
p.add_argument('--pending-source',type=Path,required=True);p.add_argument('--json-out',type=Path,required=True)
args,rest=p.parse_known_args();ROOT=args.repo_root.resolve();SOURCE=args.pending_source.resolve()
REFERENCE=ROOT/'fixtures/operational-evidence/native-episode-controls/test_dg18_maintenance_audit_tail.py'

def pin(path):
    path=Path(path);b=path.read_bytes();return {'path':str(path.resolve()),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}

SOURCE_BOOK=[pin(SOURCE),pin(REFERENCE),pin(Path(__file__))]
saved=sys.argv;sys.argv=[sys.argv[0],'--repo-root',str(ROOT),'--pending-source',str(SOURCE)]
try:
    spec=importlib.util.spec_from_file_location('_received_d_tail_for_runtime',REFERENCE)
    M=importlib.util.module_from_spec(spec);sys.modules[spec.name]=M;spec.loader.exec_module(M)
finally:sys.argv=saved

class DCurrentRuntimeScope(M.MaintenanceAuditTail):
    # Do not redispatch inherited test methods: this bank has a closed suite.
    def setUp(self):
        super().setUp()
        self.runtime_calls=[];self.loader_calls=[];self.pin_reads=[];self.selected_checks=[]
        self.loaded_raw=b'CONSTRUCTED EXACT CLAIM SOURCE FOR ACQUISITION CONTROLS\n'
        self.claim_pin={'path':str(self.cap.repo/'claim-run-rotation.py'),'bytes':len(self.loaded_raw),
                        'sha256':hashlib.sha256(self.loaded_raw).hexdigest()}
        self.cap.selected['producer_dependencies']={'claim-run-rotation.py':self.claim_pin}
        self.claim._CLAIM_LOAD_IDENTITY_V1=tuple(self.claim_pin[k] for k in ('path','bytes','sha256'))
        self.claim._verify_claim_load_identity_v1=lambda:self.loaded_raw
        self.claim.discover=lambda controller:self.canonical_owner
        # Restore this unchanged validator's captured source body after the
        # inherited fixture nominated its output. All downstream canonical
        # observations remain the inherited explicit fixture nominations.
        tree=ast.parse(SOURCE.read_bytes(),filename=str(SOURCE));node=[n for n in tree.body
            if isinstance(n,ast.FunctionDef) and n.name=='_dg18_selected_claim_v1']
        self.assertEqual(len(node),1)
        scope=dict(self.P.__dict__);exec(compile(ast.Module(body=node,type_ignores=[]),str(SOURCE),'exec'),scope)
        original_validator=scope['_dg18_selected_claim_v1']
        def selected(*a,**k):
            self.selected_checks.append(a[1] if len(a)>1 else k.get('claim_owner'))
            return original_validator(*a,**k)
        self.P._dg18_selected_claim_v1=selected
        original_runtime=self.cap.provider._np_runtime
        def read_pin(pin_value,maximum,custody):
            self.assertEqual(pin_value,self.claim_pin);self.assertEqual(maximum,512*1024)
            self.assertIs(custody,self.current_runtime[1]);self.pin_reads.append(copy.deepcopy(pin_value))
            return self.loaded_raw
        self.cap.provider._np_read_pin=read_pin
        def loader(pin_value,read):
            self.loader_calls.append(copy.deepcopy(pin_value))
            self.assertEqual(read(pin_value,512*1024),self.loaded_raw)
            return self.claim
        self.loader=loader
        def runtime(*a):
            values=list(original_runtime(*a));values[0]=copy.deepcopy(self.cap.selected)
            values[3]=types.SimpleNamespace(load_live_claim_v1=self.loader)
            self.current_runtime=tuple(values);self.runtime_calls.append(self.current_runtime)
            return self.current_runtime
        self.cap.provider._np_runtime=runtime
        self.runtime=runtime
        self.before=self.prefix.pending_bytes()
    def complete_read(self, supplied=False):
        context=self.P._dg18_selected_owner_context_v1()
        with self.P._dg18_d_audit_current_v1(context,**({'claim_owner':self.claim} if supplied else {})) as actual:
            self.assertIs(actual['claim'],self.claim)
            self.assertEqual(actual['D'],self.d)
        self.assertEqual(self.prefix.pending_bytes(),self.before)
    def test_default_load_uses_one_fresh_runtime_per_complete_owner_read(self):
        self.complete_read();self.complete_read()
        self.assertEqual((len(self.runtime_calls),len(self.loader_calls),len(self.pin_reads),len(self.selected_checks)),(2,2,2,2))
        self.assertIsNot(self.runtime_calls[0],self.runtime_calls[1])
    def test_supplied_owner_is_verified_before_one_runtime_without_reload(self):
        self.complete_read(supplied=True)
        self.assertEqual((len(self.runtime_calls),len(self.loader_calls),len(self.selected_checks)),(1,0,1))
        self.claim._CLAIM_LOAD_IDENTITY_V1=('changed',1,'0'*64)
        with self.assertRaisesRegex(self.P.Refusal,'MAINTENANCE_EXECUTING_CLAIM_NOT_SELECTED'):
            self.complete_read(supplied=True)
        self.assertEqual(len(self.runtime_calls),1)
        self.assertEqual(self.prefix.pending_bytes(),self.before)
    def test_missing_pin_refuses_before_runtime_acquisition(self):
        self.cap.selected['producer_dependencies']={}
        with self.assertRaisesRegex(self.P.Refusal,'MAINTENANCE_SELECTED_CLAIM_ABSENT'):self.complete_read()
        self.assertEqual((self.runtime_calls,self.loader_calls),([],[]))
        self.assertEqual(self.prefix.pending_bytes(),self.before)
    def test_changed_selection_and_missing_loader_refuse_before_claim(self):
        for case in ('selection','loader'):
            def altered(*a):
                values=list(self.runtime(*a))
                if case=='selection':values[0]=dict(values[0],root_agent_path='/changed')
                else:values[3]=types.SimpleNamespace()
                return tuple(values)
            self.cap.provider._np_runtime=altered
            with self.subTest(case=case),self.assertRaisesRegex(self.P.Refusal,'MAINTENANCE_SELECTED_CLAIM_ABSENT'):
                self.complete_read()
            self.assertEqual(self.loader_calls,[])
            self.assertEqual(self.prefix.pending_bytes(),self.before)
    def test_loaded_source_mismatch_refuses_before_currentness_or_effect(self):
        self.loaded_raw+=b'changed'
        with self.assertRaisesRegex(self.P.Refusal,'MAINTENANCE_EXECUTING_CLAIM_BYTES_CHANGED'):self.complete_read()
        self.assertEqual(len(self.runtime_calls),1)
        self.assertEqual(len(self.loader_calls),1)
        self.assertEqual(self.prefix.pending_bytes(),self.before)

if __name__=='__main__':
    names=[name for name in DCurrentRuntimeScope.__dict__ if name.startswith('test_')]
    assert len(names)==5
    assert not args.json_out.exists(),'fresh result required'
    suite=unittest.TestSuite(DCurrentRuntimeScope(name) for name in names)
    started=time.monotonic();result=unittest.TextTestRunner(verbosity=2).run(suite)
    unchanged=SOURCE_BOOK==[pin(row['path']) for row in SOURCE_BOOK]
    record={'schema':'dg18.one-fresh-runtime-finite-controls.v1','tests_run':result.testsRun,'failures':len(result.failures),
            'errors':len(result.errors),'skips':len(result.skipped),'source_bookends_unchanged':unchanged,
            'sources':SOURCE_BOOK,'seconds':time.monotonic()-started,
            'raw_process_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            'scope':'CONSTRUCTED_OWNER_ACQUISITION_AND_REFUSAL_CONTROLS_WITH_EXISTING_NATIVE_AND_CANONICAL_NOMINATIONS',
            'native_execution':False,'model_turns':0,'acceptance_awards':0,'resource_qualification':False}
    args.json_out.write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
    raise SystemExit(0 if result.wasSuccessful() and unchanged else 1)
