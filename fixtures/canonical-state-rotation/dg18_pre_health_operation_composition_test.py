#!/usr/bin/env python3
"""Complete CAP pre-health/adoption receiving on an exact composed source cut.

Reuse the real public C-route and actual B1 fixture. The prestart decision is
explicitly constructed, source-bound and nonauthoritative: its missing governor
profile stays None. All native process/provider/B1 seams remain the previously
declared fixture nominations. Actual CAP/CLAIM/route readers run unchanged.
"""
from __future__ import annotations
import argparse, ast, contextlib, copy, hashlib, importlib.util, json, os
import resource, stat, sys, time, types, unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode=True
p=argparse.ArgumentParser(add_help=False)
for name in ('repo-root','source-binding','pending-source','route-producer','terminal-c-fixture',
             'adoption-fixture','json-out','evidence-directory'):
    p.add_argument('--'+name,type=Path,required=True)
p.add_argument('--expected-source-binding-sha256',required=True)
p.add_argument('--expected-terminal-c-fixture-sha256',required=True)
p.add_argument('--expected-adoption-fixture-sha256',required=True)
A,REST=p.parse_known_args()


def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(path):
    path=Path(path).resolve();raw=path.read_bytes()
    return {'path':str(path),'bytes':len(raw),'sha256':sha(raw)}
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec)
    sys.modules[name]=value;spec.loader.exec_module(value);return value


assert pin(A.terminal_c_fixture)['sha256']==A.expected_terminal_c_fixture_sha256
assert pin(A.adoption_fixture)['sha256']==A.expected_adoption_fixture_sha256
saved=sys.argv
sys.argv=[sys.argv[0], '--repo-root',str(A.repo_root),'--source-binding',str(A.source_binding),
    '--expected-source-binding-sha256',A.expected_source_binding_sha256,
    '--pending-source',str(A.pending_source),'--route-producer',str(A.route_producer),
    '--json-out',str(A.json_out),'--evidence-directory',str(A.evidence_directory),'--full-preflight']
try:C=load('_actual_received_terminal_c_fixture',A.terminal_c_fixture)
finally:sys.argv=saved
SOURCES=C.SOURCE+[pin(A.terminal_c_fixture),pin(A.adoption_fixture),pin(Path(__file__))]
custody_nodes=[n for n in ast.parse(A.adoption_fixture.read_bytes()).body
              if isinstance(n,ast.ClassDef) and n.name=='PosixHeldCustody']
assert len(custody_nodes)==1
custody_env={'Path':Path,'contextlib':contextlib,'os':os}
exec(compile(ast.Module(body=custody_nodes,type_ignores=[]),str(A.adoption_fixture),'exec'),custody_env)
PosixHeldCustody=custody_env['PosixHeldCustody']


class OperationComposition(C.PreHealthTerminalC):
    def setUp(self):
        self.operation_completed=False
        A.evidence_directory.mkdir(parents=True,exist_ok=True)
        native_parent=A.evidence_directory/'live-native-subjects'
        native_parent.mkdir(mode=0o700)
        # Reuse the qualified failure-custody allocation before any native
        # source captures. These are constructed subjects, never native events.
        with mock.patch.object(C.M.P.C.OPTIONS,'scratch_parent',native_parent):
            super().setUp()

    def doCleanups(self):
        if getattr(self,'operation_completed',False):
            return super().doCleanups()
        native=getattr(self,'native',None)
        pairs=[]
        if native is not None and hasattr(native,'subject'):
            pairs.append((native.subject.repo.absolute(),native.subject.temporary))
        if native is not None and hasattr(native,'cap') and hasattr(native.cap,'temp'):
            pairs.append((native.cap.root.absolute(),native.cap.temp))
        def physical(root):
            info=root.lstat()
            if not stat.S_ISDIR(info.st_mode) or root!=root.resolve(strict=True):
                raise ValueError('original diagnostic root lost physical custody')
            return [info.st_dev,info.st_ino,info.st_mode]
        before=[physical(root) for root,_ in pairs]
        prevented=[]
        with contextlib.ExitStack() as stack:
            for root,temporary in pairs:
                if Path(temporary.name).absolute()!=root:
                    raise ValueError('temporary/root mismatch')
                original=temporary._rmtree
                def retain(path,*args,_root=root,_original=original,**kwargs):
                    if Path(path).absolute()==_root:
                        prevented.append(str(_root));return
                    return _original(path,*args,**kwargs)
                stack.enter_context(mock.patch.object(temporary,'_rmtree',side_effect=retain))
            result=super().doCleanups()
        after=[physical(root) for root,_ in pairs]
        detached=[not temporary._finalizer.alive for _,temporary in pairs]
        record={'schema':'dg18.constructed-failure-physical-custody.v1',
            'scope':'Diagnostic custody only; fresh owner verification required before reuse',
            'roots':[str(root) for root,_ in pairs],
            'root_identity_before_cleanup':before,'root_identity_after_cleanup':after,
            'temporary_finalizers_detached':detached,'prevented_cleanup_paths':prevented,
            'files_or_identities_restored':False,'native_authority':False}
        (A.evidence_directory/'operation-live-failure-subjects.json').write_text(
            json.dumps(record,sort_keys=True,indent=2)+'\n')
        if before!=after or not all(detached) or set(prevented)!={str(root) for root,_ in pairs}:
            raise AssertionError('failure subject custody did not survive normal cleanup')
        return result

    def configure_selected_profile(self,subject,selected):
        super().configure_selected_profile(subject,selected)
        cap=subject.cap
        self.assertEqual(selected['cli_version'],'0.174.0')
        self.assertTrue(callable(getattr(cap.P,'read_selected_dg18_pre_health_operation_binding_v1',None)))
        template=(C.ROOT/'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py').read_bytes()
        self.assertEqual(template.count(b'OWNED_STDIO_SELECTION_PIN = None'),1)
        code=cap.P.nonprotected_code_identity()
        source_binding={'source_owner_template_sha256':sha(template),
            'native_code_sha256':{k:v for k,v in code.items()
                if k!='implementaudit/scripts/compaction-source-owner-codex-app.py'},
            'claim_source_pin':copy.deepcopy(selected['producer_dependencies']['claim-run-rotation.py'])}
        identity=selected['rotation_input_owner']
        issuer='CONSTRUCTED_SOURCE_BOUND_PRESTART_DECISION_NO_OWNER_AUTHORITY'
        now=time.time_ns()//1000000
        decision={'schema':cap.P._DG18_ADOPTION_SCHEMA_V1,'decision':'ADOPTED',
            'effect':'ADOPT_EXACT_STAGED_DG18_RULES_ONLY','issuer':issuer,
            'documents':copy.deepcopy(cap.P._DG18_ADOPTION_DOCUMENTS_V1),
            'source_binding':source_binding,'subject':{
                'repository':str(subject.subject.repo),'controller':C.M.F.CONTROLLER,
                'claim_id':identity['claim_id'],'run_root_identity':identity['run_root_identity'],
                'explicit_run_root':str(subject.subject.run)},
            'governor':{'host_id':'constructed-non-codex-host','host_session_id':'constructed-governor-session',
                'transcript_admissibility':'ADMITTED_FOR_IDENTIFIED_ROOT_SESSION_ONLY','record_profile':None},
            'rules':copy.deepcopy(cap.P._DG18_ADOPTION_RULES_V1),
            'not_before_unix_ms':now-1000,'expires_unix_ms':now+600000}
        self.decision_path=cap.root/'constructed-prestart-adoption.json'
        self.decision_path.write_bytes(cap.P.canonical(decision))
        selected['dg18_maintenance_adoption']={'issuer':issuer,'decision_pin':pin(self.decision_path)}
        # Exact previously qualified POSIX file-custody substitute only. The
        # real selected bytes/template/code/CLAIM/canonical readers stay active.
        cap.provider.selected_custody_v1=lambda value:PosixHeldCustody()
        C.EVIDENCE.append({'constructed_prestart_decision':pin(self.decision_path),
            'issued_before_W0':True,'owner_adoption_issued':False,
            'governor_census_proved':False,'source_binding':source_binding,
            'custody_class_ast_sha256':sha(ast.dump(custody_nodes[0],include_attributes=False).encode())})

    def test_current_window_actual_operation_binding_and_exact_refusals(self):
        try:
            owner,context,published=self.publish_native_and_rebind_actual_b1()
            before=self.pending_path.read_bytes()
            with self.native.inside():
                held=self.cap.P.read_selected_dg18_maintenance_hold_v1()
            self.assertEqual(held['status'],'D_HELD_MECHANICAL_ONLY')
            expected={key:copy.deepcopy(held[key]) for key in
                ('operation_id','D','selection_sha256','lifetime','k3_pin')}
            expected['current_R1']=held['current_controller']['continuity_receipt']
            with self.native.inside():
                report=self.cap.P.read_selected_dg18_pre_health_operation_binding_v1(
                    effect='INTERVAL_TRANSFER',**expected)
            self.assertEqual(report['status'],'MECHANICAL_PRE_HEALTH_BINDING_GOVERNOR_PROFILE_UNADMITTED')
            self.assertEqual(report['current_R1'],published['receipt_token'])
            self.assertEqual(report['current_route']['status'],'EXACT_HISTORICAL_C_SATISFIED_NO_ACTIVE_ROUTE')
            self.assertEqual(report['current_route']['record_oid'],self.actual_c_complete['public_complete']['record_oid'])
            self.assertEqual(report['adoption']['status'],'EXACT_SOURCE_BOUND_ADOPTION_RECEIVED_GOVERNOR_PROFILE_UNBOUND')
            self.assertEqual(report['effect_entitlement'],report['authority_ceiling'])
            self.assertEqual(report['effect_entitlement'],'NONE')
            for key in ('effect_credential','grant_issued','health_spend_recorded','ledger_transfer_performed','pending_consumed'):
                self.assertIs(report[key],False)
            self.assertEqual(self.pending_path.read_bytes(),before)
            C.EVIDENCE.append({'actual_complete_CAP_operation_binding':report,
                'actual_current_R1':published['receipt_token'],'actual_fixed_CAP_source':pin(A.pending_source),
                'pending_unchanged':True})
            changed=copy.deepcopy(expected);self.assertEqual(changed['D']['version'],1);changed['D']['version']=True
            with self.native.inside(),self.assertRaisesRegex(self.cap.P.Refusal,'EXPECTED_ORIGINAL_OPERATION_CHANGED'):
                self.cap.P.read_selected_dg18_pre_health_operation_binding_v1(effect='INTERVAL_TRANSFER',**changed)
            raw=self.decision_path.read_bytes()
            try:
                self.decision_path.write_bytes(raw+b' ')
                with self.native.inside(),self.assertRaisesRegex(self.cap.P.Refusal,'ADOPTION_FIXED_BYTES_CHANGED'):
                    self.cap.P.read_selected_dg18_pre_health_operation_binding_v1(effect='INTERVAL_TRANSFER',**expected)
            finally:
                # Restore only the disposable constructed input after its
                # adverse control; no selected production authority is touched.
                self.decision_path.write_bytes(raw)
            self.assertEqual(self.pending_path.read_bytes(),before)
            C.EVIDENCE.append({'actual_CAP_numeric_alias_and_changed_fixed_decision_refused':True,
                'pending_unchanged':True,'effect_entitlement':'NONE'})
            self.operation_completed=True
        except BaseException:
            self.retain_failure('operation-binding');raise


if __name__=='__main__':
    if A.json_out.exists():raise ValueError('fresh result required')
    started=time.monotonic()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([
        OperationComposition('test_current_window_actual_operation_binding_and_exact_refusals')]))
    unchanged=SOURCES==[pin(row['path']) for row in SOURCES]
    for name,row in C.BINDING.items():
        got=pin(C.ROOT/name);unchanged=unchanged and got['sha256']==row['sha256'] and got['bytes']==row['bytes']
    record={'schema':'dg18.actual-pre-health-operation-binding-controls.v1','tests':result.testsRun,
        'errors':len(result.errors),'failures':len(result.failures),'seconds':time.monotonic()-started,
        'source_bookends_unchanged':unchanged,'sources':SOURCES,'source_census_files':len(C.BINDING),
        'scope':'ACTUAL_COMPLETE_CAP_CLAIM_ROUTE_B1_PREFLIGHT_WITH_CONSTRUCTED_PRESTART_DECISION_AND_DECLARED_NATIVE_SEAMS',
        'evidence':C.EVIDENCE,'raw_parent_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        'raw_children_peak_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        'native_execution':False,'owner_adoption_issued':False,'governor_census_proved':False,
        'effect_entitlement':'NONE','model_turns':0,'acceptance_awards':0,'resource_qualification':False}
    A.json_out.write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
    raise SystemExit(0 if result.wasSuccessful() and unchanged else 1)
