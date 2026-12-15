#!/usr/bin/env python3
"""Actual public C-route composition for the one-later-D-OPEN predicate.

This extends the received CLAIM/CAP fixture only at its explicitly constructed
native acquisition: C's public REQUIRED/OPEN/RETURN/COMPLETE now run through the
real route/HSB/canonical owners before the original K3 capture. The native C
JOIN, process/provider/custody and B1 entitlement remain declared nominations.
No native child, compaction, governor or maintenance permission is manufactured.

Without --full-preflight the exact new CAP terminal-C function is a component
under test against those actual owners; no source admission for that extracted
function is claimed. --full-preflight instead requires the final cut to contain
the exact complete candidate CAP and calls its installed preflight directly.
"""
from __future__ import annotations
import argparse,ast,copy,hashlib,importlib.util,json,resource,sys,tarfile,time,traceback,unittest
from pathlib import Path
sys.dont_write_bytecode=True
p=argparse.ArgumentParser(add_help=False)
p.add_argument('--repo-root',type=Path,required=True)
p.add_argument('--source-binding',type=Path,required=True)
p.add_argument('--expected-source-binding-sha256',required=True)
p.add_argument('--pending-source',type=Path,required=True)
p.add_argument('--route-producer',type=Path,required=True)
p.add_argument('--json-out',type=Path,required=True)
p.add_argument('--evidence-directory',type=Path,required=True)
p.add_argument('--full-preflight',action='store_true')
A,REST=p.parse_known_args();ROOT=A.repo_root.resolve();EVIDENCE=[]

def pin(path):
    path=Path(path).resolve();raw=path.read_bytes()
    return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m

if pin(A.source_binding)['sha256']!=A.expected_source_binding_sha256:raise ValueError('exact source binding differs')
BINDING=json.loads(A.source_binding.read_bytes())['actual_fixture_files']
for name,row in BINDING.items():
    got=pin(ROOT/name)
    if got['sha256']!=row['sha256'] or got['bytes']!=row['bytes']:raise ValueError('source member differs: '+name)
SOURCE=[pin(A.source_binding),pin(A.pending_source),pin(A.route_producer),pin(Path(__file__))]
RP=load('_staged_c_actual_route_producer',A.route_producer)
saved=sys.argv;sys.argv=[sys.argv[0],'--repo-root',str(ROOT)]
try:M=load('_staged_c_received_claim_fixture',ROOT/'fixtures/canonical-state-rotation/dg18_claim_maintenance_test.py')
finally:sys.argv=saved

class PreHealthTerminalC(M.ClaimMaintenance):
    def configure_selected_profile(self,subject,selected):
        cap=subject.cap
        copied=RP.materialize_companions(ROOT,(cap.scripts.parents[2],subject.subject.repo),source_binding=BINDING)
        EVIDENCE.append({'actual_companion_materialization':copied})
        original_open=cap.open_episode;original_join=cap.joined_export
        original_available=cap.export_fixture.available
        self.actual_c_open=self.actual_c_complete=None
        def available():
            value=original_available()
            if self.actual_c_open is not None:
                value['owner']['canonical_opening_digest']=cap.episode['opening_digest']
                for role in ('parent','child'):
                    value['custody']['source_cutoffs'][role]['canonical_open_binding_digest']=cap.episode['opening_digest']
            return value
        cap.export_fixture.available=available
        def route_owner():
            return self.source._np_module(selected['episode_owner']['module_pin'],'route-transaction.py',self.custody)
        def actual_open():
            original_open()
            self.actual_c_open=RP.create_required_open(subject.subject.repo,subject.subject.scripts,
                cap.store,cap.session,M.F.CONTROLLER,input_path=subject.subject.run/'STATE.md',
                output_directory=subject.subject.repo/'.IMPLEMENTAUDIT'/'dg18-staged-route-controls-C',logical_task='fixture')
            with subject.inside():cap.episode=route_owner().read_current_episode_binding_v1(subject.subject.repo,M.F.CONTROLLER)
            EVIDENCE.append({'actual_C_open':self.actual_c_open,'actual_opening_read':copy.deepcopy(cap.episode)})
        def actual_join(*,satisfied=False):
            original_join(satisfied=satisfied)
            if self.actual_c_complete is None:
                self.actual_c_complete=RP.return_and_complete_constructed(subject.subject.repo,subject.subject.scripts,
                    cap.store,cap.session,M.F.CONTROLLER,opening_record=self.actual_c_open,
                    evidence_payload={'scope':'Existing constructed CAP C-only native JOIN; actual public route transitions',
                        'native_child_executed':False,'governor_authentic':False})
                with subject.inside():cap.episode=route_owner().read_current_episode_binding_v1(subject.subject.repo,M.F.CONTROLLER)
                cap.export['owner']['canonical_route']=copy.deepcopy(cap.episode['route_current'])
                cap.export_fixture.reseal(cap.export)
                cap.P.OBSERVATION.validate_frozen_episode_export_v1(cap.export)
                EVIDENCE.append({'actual_C_complete':self.actual_c_complete,'actual_terminal_read':copy.deepcopy(cap.episode)})
        cap.open_episode=actual_open;cap.joined_export=actual_join

    def setUp(self):
        A.evidence_directory.mkdir(parents=True,exist_ok=True)
        M.P.OPTIONS.evidence_directory=A.evidence_directory
        try:super().setUp()
        except BaseException:
            self.retain_failure('setup');raise
        self.assertIsNotNone(self.actual_c_open);self.assertIsNotNone(self.actual_c_complete)
        if A.full_preflight:
            installed=ROOT/'source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py'
            self.assertEqual(installed.read_bytes(),A.pending_source.read_bytes())
            self.assertTrue(callable(getattr(self.cap.P,'read_selected_dg18_post_d_maintenance_preflight_v1',None)))
        node=[n for n in ast.parse(A.pending_source.read_bytes()).body
            if isinstance(n,ast.FunctionDef) and n.name=='_dg18_pre_health_terminal_c_v1']
        self.assertEqual(len(node),1)
        ns={'require':self.cap.P.require}
        exec(compile(ast.Module(body=node,type_ignores=[]),str(A.pending_source),'exec'),ns)
        self.terminal_c=ns['_dg18_pre_health_terminal_c_v1']
        self.function_sha256=hashlib.sha256(ast.dump(node[0],include_attributes=False).encode()).hexdigest()

    def retain_failure(self,where):
        out=A.evidence_directory/('FIRST-FAILURE-'+where+'.json')
        if not out.exists():out.write_text(json.dumps({'where':where,'traceback':traceback.format_exc(),
            'scope':'CONSTRUCTED_SOURCE_BOUND_C_COMPOSITION_NO_NATIVE_AUTHORITY'},indent=2)+'\n')
        archive=A.evidence_directory/('FIRST-FAILURE-'+where+'-SUBJECTS.tar')
        if archive.exists():return
        native=getattr(self,'native',None)
        with tarfile.open(archive,'x') as tf:
            for label,root in (('canonical',getattr(getattr(native,'subject',None),'repo',None)),
                               ('native-constructed',getattr(getattr(native,'cap',None),'root',None))):
                if root is not None and Path(root).exists():tf.add(root,arcname=label,recursive=True)

    def test_actual_C_terminal_is_retained_after_B1_and_active_or_foreign_route_refuses(self):
        try:
            owner,context,published=self.publish_native_and_rebind_actual_b1()
            before=self.pending_path.read_bytes()
            checkpoints=self.cap.P.read_retained_native_checkpoints_v1(self.cap.store,self.cap.session,self.cap.owner_id)
            last=checkpoints['records'][-1];original=checkpoints['records'][0]['current_controller']['continuity_receipt']
            route=self.source._np_module(self.cap.selected['episode_owner']['module_pin'],'route-transaction.py',self.custody)
            with self.native.inside():
                current=route.current_controller(self.subject.repo,M.F.CONTROLLER)
                pair,received=self.terminal_c(route,self.subject.repo,M.F.CONTROLLER,last,original)
            self.assertEqual(current['continuity_receipt'],published['receipt_token'])
            self.assertNotEqual(current['continuity_receipt'],original)
            self.assertEqual(received['status'],'EXACT_HISTORICAL_C_SATISFIED_NO_ACTIVE_ROUTE')
            self.assertEqual(received['current_route_authority'],'NONE')
            self.assertEqual(pair[0],self.actual_c_complete['public_complete']['record_oid'])
            self.assertEqual(self.pending_path.read_bytes(),before)
            EVIDENCE.append({'positive_after_actual_B1':received,'actual_current_R1':current,
                'exact_new_CAP_function_ast_sha256':self.function_sha256,'full_preflight_called':A.full_preflight})
            if A.full_preflight:
                with self.native.inside():
                    report=self.cap.P.read_selected_dg18_post_d_maintenance_preflight_v1(
                        self.cap.store,self.cap.session,self.cap.owner_id)
                self.assertEqual(report['current_route'],received);self.assertEqual(report['effect_entitlement'],'NONE')
                self.assertNotIn('D_TO_O2_ASSOCIATION_AND_SUCCESSOR_RULE',report['missing_owner_operands'])
                self.assertEqual(self.pending_path.read_bytes(),before)
                EVIDENCE.append({'actual_complete_new_CAP_preflight':report})
            changed=copy.deepcopy(last);changed['episode_binding']['route_current']['record_oid']='0'*40
            with self.native.inside(),self.assertRaisesRegex(self.cap.P.Refusal,'EXACT_TERMINAL_C_NO_ACTIVE_ROUTE'):
                self.terminal_c(route,self.subject.repo,M.F.CONTROLLER,changed,original)
            next_open=RP.create_required_open(self.subject.repo,self.subject.scripts,self.cap.store,self.cap.session,
                M.F.CONTROLLER,input_path=self.subject.run/'STATE.md',output_directory=self.subject.repo/'.IMPLEMENTAUDIT'/'dg18-staged-route-controls-active',
                logical_task='foreign-pre-health-route',expected_record=pair[0])
            with self.native.inside(),self.assertRaisesRegex(self.cap.P.Refusal,'EXACT_TERMINAL_C_NO_ACTIVE_ROUTE'):
                self.terminal_c(route,self.subject.repo,M.F.CONTROLLER,last,original)
            EVIDENCE.append({'actual_active_route_refused':next_open,'pending_unchanged':self.pending_path.read_bytes()==before})
            completed=RP.return_and_complete_constructed(self.subject.repo,self.subject.scripts,self.cap.store,self.cap.session,
                M.F.CONTROLLER,opening_record=next_open,evidence_payload={'scope':'Foreign terminal route control',
                    'native_child_executed':False,'governor_authentic':False})
            with self.native.inside(),self.assertRaisesRegex(self.cap.P.Refusal,'EXACT_TERMINAL_C_NO_ACTIVE_ROUTE'):
                self.terminal_c(route,self.subject.repo,M.F.CONTROLLER,last,original)
            self.assertEqual(self.pending_path.read_bytes(),before)
            EVIDENCE.append({'actual_foreign_terminal_refused':completed,'pending_unchanged':True})
        except BaseException:
            self.retain_failure('control');raise

if __name__=='__main__':
    if A.json_out.exists():raise ValueError('fresh result required')
    started=time.monotonic();suite=unittest.TestSuite([PreHealthTerminalC(
        'test_actual_C_terminal_is_retained_after_B1_and_active_or_foreign_route_refuses')])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    unchanged=SOURCE==[pin(row['path']) for row in SOURCE]
    for name,row in BINDING.items():
        got=pin(ROOT/name);unchanged=unchanged and got['sha256']==row['sha256'] and got['bytes']==row['bytes']
    receipt={'schema':'dg18.actual-terminal-C-prehealth-controls.v1','tests':result.testsRun,
        'errors':len(result.errors),'failures':len(result.failures),'seconds':time.monotonic()-started,
        'source_bookends_unchanged':unchanged,'sources':SOURCE,'source_census_files':len(BINDING),
        'full_admitted_CAP_preflight':A.full_preflight,'evidence':EVIDENCE,
        'raw_parent_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        'raw_children_peak_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        'resource_qualification':False,'native_execution':False,'authentic_governor_acceptance':False,
        'model_turns':0,'effect_entitlement':'NONE','acceptance_awards':0}
    A.json_out.write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    raise SystemExit(0 if result.wasSuccessful() and unchanged else 1)
