#!/usr/bin/env python3
"""Retained D discharge on real CAP locks and Git retention/CAS.

The inherited audit bank explicitly nominates native/provider/route/receiving
and canonical generation observations. This bank retains those seams, while
executing the actual new CAP artifact/CAS path, real Git objects and refs,
existing pure export validator and the CHP historical discharge reader. It
does not claim authentic native rotation, governor entitlement or Windows.
Separate public CLAIM controls exercise genuine generation/receipt owners.
"""
from __future__ import annotations
import argparse
import contextlib
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import types
import unittest
from unittest import mock

sys.dont_write_bytecode=True
parser=argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root',type=Path,required=True)
parser.add_argument('--pending-source',type=Path,required=True)
parser.add_argument('--host-binding-source',type=Path,required=True)
parser.add_argument('--projection-source',type=Path,required=True)
args,rest=parser.parse_known_args()
ROOT=args.repo_root.resolve(strict=True)
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec);sys.modules[name]=result;spec.loader.exec_module(result)
    return result
saved=sys.argv
sys.argv=[sys.argv[0],'--repo-root',str(ROOT),'--pending-source',str(args.pending_source.resolve()),
          '--host-binding-source',str(args.host_binding_source.resolve())]
try:
    T=module('_dg18_discharge_tail',Path(__file__).with_name('test_dg18_maintenance_audit_tail.py'))
finally:sys.argv=saved
C=module('_dg18_discharge_actual_claim',ROOT/'skills/implementaudit/scripts/claim-run-rotation.py')


class RetainedMaintenanceDischarge(T.MaintenanceAuditTail):
    constructed_terminal_discharge=False
    def seed_receiving(self):
        """Closed prior B1/health/native receiving nominations, not issuance."""
        sha='c'*64;oid='4'*40;grant='5'*40;reservation='6'*32
        r1ref=self.cap.receipt.split('@')[0].replace('G0001','G0002');r1oid='a'*40
        def add(kind,values):
            with self.P.CORE.writer_lock(self.cap.store):
                state=self.cap.state()
                return self.P._dg18_save_effect_v1(self.P._dg18_selected_owner_context_v1(),state,self.prefix.pending_bytes(),
                    state['dg18_maintenance'],self.pins,kind,values)[0]
        add('B1_BOUND',{'claim_sha256':sha,'controller':self.cap.args.controller_id,'claim_id':self.cap.args.claim_id,
            'run_root_identity':'runs/constructed','intent_ref':'refs/constructed/B1','intent_oid':'b'*40,
            'intent_sha256':'b'*64,'intent_bytes':100,'expected_intent_oid':None,'receipt_ref':r1ref,
            'predicted_receipt_oid':r1oid,'original_R0':self.cap.receipt,'invalidation_oid':'d'*40,
            'head':'e'*40,'tree':'f'*40,'facts_sha256':'7'*64,'manifest_sha256':'8'*64})
        state=self.cap.state();operation=state['dg18_maintenance']
        wire=self.P.canonical({'id':1,'method':'turn/start','params':{'threadId':self.cap.session,'model':'constructed',
            'input':[{'type':'text','text':'constructed prior health nomination'}]}})
        selected={'root_thread_id':self.cap.session,'window_activation':{'host':{'model':'constructed'}}}
        body={'schema':'implementaudit.dg18-health-spend.v1','effect':'HEALTH_TURN','disposition':'SPENT_BEFORE_QUEUE',
            'delivery':'UNKNOWN','operation_id':operation['operation_id'],'original_w0_sha256':operation['original_w0']['sha256'],
            'k3_sha256':self.pins[-1]['sha256'],'selection_sha256':operation['selection_sha256'],
            'lifetime_sha256':self.P.digest(self.P.canonical(self.records[0]['lifetime'])),
            'pending_before_sha256':self.P.digest(self.prefix.pending_bytes()),'pending_before_revision':state['revision'],
            'request':self.P._dg18_health_request_v1(wire,selected),'authority_ceiling':'NONE'}
        spent={**body,'record_digest':self.P.digest(self.P.canonical(body))}
        state['dg18_maintenance']=self.P._dg18_maintenance_seal_v1({**operation,'health_spend':spent})
        self.cap.save(state)
        add('HEALTH_PROVED',{'claim_sha256':sha,'source_ref':'refs/constructed/ready','ready_oid':oid,'ready_sha256':'1'*64,
            'grant_oid':grant,'grant_sha256':'2'*64,'reservation_id':reservation,'health_spend_digest':spent['record_digest'],
            'sender_receipt_sha256':'3'*64,'terminal_sha256':'4'*64,'exact_usage_sha256':'5'*64,
            'reported_window_sha256':'6'*64,'binding_sha256':'7'*64})
        rotation=add('ROTATION_SPENT',{'claim_sha256':sha,'source_ref':'refs/constructed/ready','ready_oid':oid,'grant_oid':grant,
            'claimed_oid':'8'*40,'claimed_sha256':'8'*64,'claimed_bytes':100,'reservation_id':reservation,
            'transaction_id':'9'*32,'executor_sha256':'9'*64})
        rotated=add('ROTATED',{'claim_sha256':sha,**{k:self.joined[k] for k in ('receipt_token','pointer_oid','marker_oid','epoch_oid')},
            'archive_manifest_oid':'a'*40,'archive_manifest_sha256':'a'*64,'protected_manifest_sha256':'b'*64,
            'state_sha256':'c'*64,'roadmap_sha256':'d'*64,'predecessor_receipt':r1ref+'@'+r1oid,
            'rotation_spend_digest':rotation['record_digest']})
        add('RECEIVED',{'claim_sha256':sha,**{k:self.joined[k] for k in ('receipt_token','pointer_oid','epoch_oid')},
            'rotated_digest':rotated['record_digest'],'receiver_process':{'constructed':'prior receiving nomination'},
            'protected_manifest_sha256':'b'*64,'archive_manifest_sha256':'a'*64,'state_sha256':'c'*64,'roadmap_sha256':'d'*64})
    def setUp(self):
        super().setUp()
        self.repo=self.cap.repo
        self.git('init','-q');self.git('config','core.autocrlf','false')
        self.canonical_owner.update(controller_oid=self.cap.current['controller_record_oid'],
            controller_ref='refs/constructed/controller',pointer_ref='refs/constructed/pointer',
            marker_ref='refs/constructed/marker',invalidation_ref='refs/constructed/invalidation')
        actual=self.claim
        for key in ('canonical','decode_json','_typed_blob_oid','PinnedFile','anchor_ref','receipt_ref','epoch_ref',
                    'publication_ref','split_receipt_token','owner_guards'):
            setattr(actual,key,getattr(C,key))
        actual.git=lambda repo,*a,**kw:self.git(*a,data=kw.get('data'),check=kw.get('check',True))
        actual.read_ref=lambda repo,ref:self.read_ref(ref)
        actual.read_refs=lambda repo,refs:{ref:self.read_ref(ref) for ref in refs}
        actual.read_blob=lambda repo,oid:self.git('cat-file','blob',oid)
        actual.write_blob=lambda context,raw:self.put(raw)
        actual.require_anchor=self.require_anchor
        actual.retention_updates=lambda context,oids:{C.anchor_ref(context,oid):(oid,self.read_ref(C.anchor_ref(context,oid))) for oid in oids}
        actual.update_refs=self.update_refs
        actual.authorities=lambda context:{key:self.read_ref(context[key+'_ref']) for key in ('controller','pointer','marker','invalidation')}
        actual.rotation_lease=lambda context:C.native_lock(self.repo/'.git'/'implementaudit-r0039-rotation.gate',blocking=False)
        actual._CLAIM_LOAD_IDENTITY_V1=C._CLAIM_LOAD_IDENTITY_V1
        actual.read_receipt=lambda context,token:self.read_json(token.split('@')[1])
        actual.validate_pointer=lambda context,value:value
        actual.receipt_matches_pointer=self.receipt_matches
        actual.read_epoch=lambda context,epoch:(self.read_json(self.read_ref(C.epoch_ref(context,epoch))),self.read_ref(C.epoch_ref(context,epoch)))
        actual.read_publication=lambda context,record,oid:(self.read_json(self.read_ref(C.publication_ref(context,'G0003'))),self.read_ref(C.publication_ref(context,'G0003')))
        actual.archive_retention_guards=lambda context,prepared:{prepared['archive_ref']:prepared['archive_manifest_oid']}
        actual.verify_generation=lambda context,pointer:copy.deepcopy(self.pair)
        # This isolated closure updates only the exact source-owned writer pin;
        # final product closure performs the same literal replacement.
        projection=self.cap.root/'canonical_hot_projection.py'
        raw=args.projection_source.read_text()
        raw,n=re.subn(r"NATIVE_CHECKPOINT_WRITER_SHA256 = '[0-9a-f]{64}'",
            "NATIVE_CHECKPOINT_WRITER_SHA256 = '"+hashlib.sha256(args.pending_source.read_bytes()).hexdigest()+"'",raw)
        self.assertEqual(n,1)
        projection.write_text(raw)
        self.chp=module('_dg18_discharge_projection_'+str(id(self)),projection)
        actual.projection_helper=lambda:types.SimpleNamespace(_hot_projection_module=self.chp)
        self.make_original_r2()
        self.patch(self.P,'_dg18_require_denial_v1',side_effect=self.real_denial)

    def git(self,*values,data=None,check=True):
        result=subprocess.run(['git','-C',str(self.repo),*values],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if check and result.returncode:raise AssertionError(result.stderr.decode(errors='replace'))
        return result.stdout
    def put(self,value):
        raw=value if isinstance(value,bytes) else C.canonical(value)
        return self.git('hash-object','-w','--stdin',data=raw).decode().strip()
    def set_ref(self,ref,oid):self.git('update-ref',ref,oid)
    def read_ref(self,ref):return self.git('rev-parse','--verify',ref,check=False).decode().strip() or None
    def read_json(self,oid):return C.decode_json(self.git('cat-file','blob',oid))
    def anchor(self,oid):self.set_ref(C.anchor_ref(self.canonical_owner,oid),oid)
    def require_anchor(self,context,oid):
        if self.read_ref(C.anchor_ref(context,oid))!=oid:raise C.RotationError('retained exact anchor missing')
    def update_refs(self,context,updates,guards,**kw):
        zero='0'*40;lines=['start']
        for ref,oid in guards.items():
            if ref not in updates:lines.append('verify '+ref+' '+(oid or zero))
        for ref,(new,old) in updates.items():
            if new==old:lines.append('verify '+ref+' '+new)
            else:lines.append('update '+ref+' '+new+' '+(old or zero))
        lines+=['prepare','commit']
        self.git('update-ref','--stdin',data=('\n'.join(lines)+'\n').encode())
    def receipt_matches(self,context,receipt,pointer,oid):
        if receipt!={'pointer_oid':oid,'continuity_epoch':pointer['continuity_epoch']}:
            raise C.RotationError('constructed exact retained receipt mismatch')
    def make_original_r2(self):
        native={'authority_ceiling':'NONE','values':{row['checkpoint']:row for row in self.records},
            'owner_map':[{'field':'/native_episode/'+row['checkpoint']+'/checkpoint','source_sha256':pin['sha256']}
                for row,pin in zip(self.records,self.pins)]}
        archive={'constructed':'retained canonical archive observation'}
        archive_oid=self.put(archive);self.anchor(archive_oid)
        prepared={'archive_manifest_oid':archive_oid,'archive_ref':'refs/constructed/archive',
            'archive_manifest_sha256':hashlib.sha256(C.canonical(archive)).hexdigest()}
        self.set_ref(prepared['archive_ref'],archive_oid)
        b1=self.P._dg18_effect_cell_v1(self.cap.state()['dg18_maintenance'],'B1_BOUND')['operands']
        prepared['predecessor']={'receipt_ref':b1['receipt_ref'],'receipt_oid':b1['predicted_receipt_oid']}
        epoch={'prepared':prepared,'transition':{'continuity_epoch':'G0003'}}
        epoch_oid=self.put(epoch);self.anchor(epoch_oid);self.set_ref(C.epoch_ref(self.canonical_owner,'G0003'),epoch_oid)
        pointer={'continuity_epoch':'G0003','archive_manifest_sha256':prepared['archive_manifest_sha256'],
            'protected_manifest_sha256':hashlib.sha256(C.canonical({'PRESERVED_PAYLOAD':{'native_episode':native}})).hexdigest(),
            'state_sha256':hashlib.sha256(self.joined['state_bytes']).hexdigest(),
            'roadmap_sha256':hashlib.sha256(self.joined['roadmap_bytes']).hexdigest()}
        pointer_oid=self.put(pointer);self.anchor(pointer_oid)
        publication={'pointer_oid':pointer_oid};pub_oid=self.put(publication);self.anchor(pub_oid)
        self.set_ref(C.publication_ref(self.canonical_owner,'G0003'),pub_oid)
        receipt={'pointer_oid':pointer_oid,'continuity_epoch':'G0003'}
        receipt_oid=self.put(receipt);self.anchor(receipt_oid)
        token=C.receipt_ref(self.canonical_owner,'G0003')+'@'+receipt_oid
        self.set_ref(token.split('@')[0],receipt_oid)
        self.receipt=token
        self.opening['host_and_scope']['continuity_receipt']=token
        self.cap.current['continuity_receipt']=token
        # Exact same generation but a new constructed receipt nomination is
        # established before AUDIT_READY; actual HSB rewrite is fixture setup.
        # Existing audit fixture has already bound G0003. Its next real rebind
        # must advance, so nominate the initial binding receipt in owner setup.
        path,binding=self.P.CORE.load_state(self.cap.store,'codex',self.cap.session)
        binding['records'][-1]['applicable_continuity_receipt']=token
        self.P.CORE.atomic_json(path,binding)
        self.joined.update(receipt_token=token,pointer_oid=pointer_oid,epoch_oid=epoch_oid,pointer=pointer)
        self.pair={'protected_manifest':{'PRESERVED_PAYLOAD':{'native_episode':native}},'archive_manifest':archive}
        self.joined.update(self.pair)
        for key in ('controller','pointer','marker','invalidation'):
            self.set_ref(self.canonical_owner[key+'_ref'],pointer_oid)
        state=self.cap.state();op=state['dg18_maintenance']
        prior={}
        for cell in op['effects']:
            cell['operands'].update({k:self.joined[k] for k in ('receipt_token','pointer_oid','epoch_oid') if k in cell['operands']})
            if cell['kind'] in ('ROTATED','RECEIVED'):
                cell['operands'].update({k:pointer[k] for k in ('state_sha256','roadmap_sha256','protected_manifest_sha256','archive_manifest_sha256')})
            if cell['kind']=='ROTATED':cell['operands']['archive_manifest_oid']=archive_oid
            if cell['kind']=='RECEIVED':cell['operands']['rotated_digest']=prior['ROTATED']['record_digest']
            cell['record_digest']=self.P.digest(self.P.canonical({k:v for k,v in cell.items() if k!='record_digest'}))
            prior[cell['kind']]=cell
        state['dg18_maintenance']=self.P._dg18_maintenance_seal_v1(op)
        # Replace only the declared initial receiving nomination; do not
        # invent an extra owner transition/revision before AUDIT_READY.
        self.P.CORE.atomic_json(self.P.state_path(self.cap.store,self.cap.session),state)
        original=self.P._dg18_denial_material_v1(self.claim,self.canonical_owner,op,self.records[0])
        self.original_oid=self.put(original);self.anchor(self.original_oid)
        self.denial_ref='refs/implementaudit/dg18-maintenance-denials/'+self.canonical_owner['controller']
        self.set_ref(self.denial_ref,self.original_oid)
    def real_denial(self,claim,context,operation,first):
        oid=self.read_ref(self.denial_ref)
        self.require_anchor(context,oid)
        value=self.read_json(oid)
        if value.get('schema')=='implementaudit.dg18-maintenance-denial.v2':
            self.assertEqual(value['operation'],operation)
            self.assertEqual(value['original_denial_oid'],self.original_oid)
        else:self.assertEqual(oid,self.original_oid)
        return self.denial_ref,oid
    def finish_d(self):
        with self.entitled():self.open_audit();self.reserve();self.return_and_join()
        self.route_state='SATISFIED'
        value=self.cap.export;state=self.cap.state()
        value['owner']['host_and_scope'].update(self.opening['host_and_scope'])
        value['owner']['host_and_scope']['continuity_generation']='G0003'
        value['owner']['canonical_route']['route_state']='SATISFIED'
        value['pending']={'revision':state['revision'],'observations':self.P._native_checkpoint_rows_v1(state),
            'assignment_scope':[self.d],'covered_scope':[self.d],'pending_scope':self.P.outstanding(state)}
        value['lifecycle']['result']['return_digest']=value['episode']['result_digest']
        value['lifecycle']['acceptance']['digest']=value['episode']['acceptance_digest']
        value['occurrences'].update(actual_child_identity=value['episode']['actual_child_identity'],covered_boundary_versions=[self.d])
        for role in ('parent','child'):
            value['custody']['source_cutoffs'][role]['canonical_open_binding_digest']=self.opening['opening_digest']
        oldpath=value['custody']['source_cutoffs']['child']['path']
        newpath=str(self.cap.sessions/('rollout-'+self.child+'.jsonl'))
        Path(newpath).write_bytes(Path(oldpath).read_bytes())
        # Relocate the original BIND witness along with its occurrence, including
        # independently deserialized copies. Refuse disagreement before relocation.
        history = value['custody']['source_cutoffs']['hold_history']
        current_bind, = (row['records'] for row in value['occurrences']['occurrences']
                         if row['population'] == 'CURRENT' and row['semantic'] == 'BIND')
        occurrence_cut = value['occurrences']['source_cutoff']
        if history != occurrence_cut or history['original_bind'] != current_bind:
            raise ValueError('constructed child original BIND differs before relocation')
        for cut in (history, occurrence_cut):
            for pin in cut['original_bind'].values():
                pin['path'] = newpath
        for entry in (value['custody']['source_cutoffs']['child'],value['custody']['source_cutoffs']['hold_history'],
                      value['occurrences']['source_cutoff']):entry['path']=newpath
        for row in value['occurrences']['occurrences']:
            for pin in row['records'].values():pin['path']=newpath
        self.cap.export_fixture.reseal(value)
        self.P.OBSERVATION.validate_frozen_episode_export_v1(value)
    def release(self):
        with self.entitled():return self.P.advance_selected_dg18_d_audit_v1('RELEASED')
    def cold(self):
        return self.chp.read_retained_dg18_discharge_v1(self.claim,self.canonical_owner,self.read_ref(self.denial_ref))

    # Do not inherit the twelve prior bank methods into this distinct census.
    def test_discharge_survives_actual_owner_store_and_native_source_retirement(self):
        self.finish_d();result=self.release();terminal=self.read_ref(self.denial_ref)
        self.assertNotEqual(terminal,self.original_oid)
        self.require_anchor(self.canonical_owner,self.original_oid)
        shutil.rmtree(self.cap.store);self.cap.source.unlink()
        with mock.patch.object(self.P,'_dg18_selected_owner_context_v1',side_effect=AssertionError('no live owner')):
            read=self.cold()
        self.assertEqual(read['status'],'DG18_MAINTENANCE_DISCHARGED')
        self.assertEqual(read['release_digest'],result['milestone']['record_digest'])
        self.assertEqual(read['canonical_currentness'],'NONE')
        self.assertEqual(self.read_ref(self.denial_ref),terminal)
    def test_later_tip_and_invalidation_do_not_revive_historical_currentness(self):
        self.finish_d();self.release();before=self.cold()
        later=self.put(b'later ordinary canonical boundary; no native authority')
        self.set_ref(self.canonical_owner['pointer_ref'],later)
        self.set_ref(self.canonical_owner['invalidation_ref'],later)
        self.assertEqual(self.cold(),before)
    def test_original_denial_or_orphan_proof_never_discharges(self):
        self.assertIsNone(self.cold());self.finish_d()
        save=self.P._dg18_save_effect_v1
        with mock.patch.object(self.P,'_dg18_save_effect_v1',side_effect=OSError('before RELEASED save')):
            with self.assertRaises(OSError):self.release()
        self.assertIsNone(self.cold())
        self.assertEqual(self.read_ref(self.denial_ref),self.original_oid)
    def test_terminal_cas_lost_reply_is_exact_receiving_not_second_release(self):
        self.finish_d();update=self.claim.update_refs
        def lost(*a,**kw):update(*a,**kw);raise OSError('terminal CAS reply lost')
        with mock.patch.object(self.claim,'update_refs',side_effect=lost),self.assertRaises(OSError):self.release()
        before=self.prefix.pending_bytes();oid=self.read_ref(self.denial_ref)
        self.assertEqual(self.cold()['status'],'DG18_MAINTENANCE_DISCHARGED')
        with mock.patch.object(self.P,'save',side_effect=AssertionError('no second release write')):
            self.assertEqual(self.release()['status'],'RETAINED_D_AUDIT_NO_EFFECT')
        self.assertEqual(self.prefix.pending_bytes(),before);self.assertEqual(self.read_ref(self.denial_ref),oid)
    def test_proof_blob_or_original_denial_anchor_change_refuses(self):
        self.finish_d();self.release();terminal=self.read_json(self.read_ref(self.denial_ref))
        oid=terminal['release_record']['blob_oid']
        self.git('update-ref','-d',C.anchor_ref(self.canonical_owner,oid))
        with self.assertRaises(C.RotationError):self.cold()
        self.anchor(oid);self.git('update-ref','-d',C.anchor_ref(self.canonical_owner,self.original_oid))
        with self.assertRaises(C.RotationError):self.cold()
    def test_unknown_writer_and_changed_export_refuse_even_with_resealed_objects(self):
        self.finish_d();self.release();original=self.read_ref(self.denial_ref);terminal=self.read_json(original)
        terminal['operation']['writer_sha256']='f'*64
        terminal['operation']['record_digest']=self.P.digest(self.P.canonical({k:v for k,v in terminal['operation'].items() if k!='record_digest'}))
        oid=self.put(terminal);self.anchor(oid);self.set_ref(self.denial_ref,oid)
        with self.assertRaises(self.chp.ProjectionV2Error):self.cold()
        self.set_ref(self.denial_ref,original)
        terminal=self.read_json(original);proof=self.read_json(terminal['release_record']['blob_oid'])
        proof['accepted_export']['episode']['result_digest']='f'*64
        raw=C.canonical(proof);oid=self.put(raw);self.anchor(oid)
        terminal['release_record'].update(blob_oid=oid,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        terminal['operation']['effects'][-1]['operands']['release_record']=terminal['release_record']
        cell=terminal['operation']['effects'][-1];cell['record_digest']=self.P.digest(self.P.canonical({k:v for k,v in cell.items() if k!='record_digest'}))
        terminal['operation']['record_digest']=self.P.digest(self.P.canonical({k:v for k,v in terminal['operation'].items() if k!='record_digest'}))
        oid=self.put(terminal);self.anchor(oid);self.set_ref(self.denial_ref,oid)
        with self.assertRaises((self.chp.ProjectionV2Error,ValueError)):self.cold()
    def test_original_r2_receipt_and_retention_changes_refuse(self):
        self.finish_d();self.release();ref=self.receipt.split('@')[0]
        original=self.read_ref(ref);self.set_ref(ref,self.put(b'changed R2 receipt'))
        with self.assertRaises((self.chp.ProjectionV2Error,C.RotationError,ValueError)):self.cold()
        self.set_ref(ref,original);self.git('update-ref','-d','refs/constructed/archive')
        with self.assertRaises(self.chp.ProjectionV2Error):self.cold()
    def test_profile_reports_discharge_without_requiring_unconsumed_d(self):
        self.finish_d();self.release();before=self.prefix.pending_bytes()
        self.assertEqual(self.P.read_selected_dg18_operation_profile_v1()['status'],'DG18_MAINTENANCE_DISCHARGED')
        self.assertEqual(before,self.prefix.pending_bytes())
    def test_resealed_operation_cannot_omit_history_or_promote_governor_authority(self):
        self.finish_d();self.release();original=self.read_ref(self.denial_ref)
        for change in ('governor','history'):
            with self.subTest(change=change):
                terminal=self.read_json(original)
                if change=='governor':terminal['operation']['governor_context_evidence']='PROVED'
                else:terminal['operation'].pop('history')
                operation=terminal['operation']
                operation['record_digest']=self.P.digest(self.P.canonical({k:v for k,v in operation.items() if k!='record_digest'}))
                oid=self.put(terminal);self.anchor(oid);self.set_ref(self.denial_ref,oid)
                with self.assertRaises(self.chp.ProjectionV2Error):self.cold()
                self.set_ref(self.denial_ref,original)
    def test_resealed_release_without_satisfied_reentry_is_not_discharge(self):
        self.finish_d();self.release();terminal=self.read_json(self.read_ref(self.denial_ref))
        proof=self.read_json(terminal['release_record']['blob_oid'])
        proof['release_operands']['route_satisfaction']=None
        terminal['operation']['effects'][-1]['operands']['route_satisfaction']=None
        raw=C.canonical(proof);oid=self.put(raw);self.anchor(oid)
        pin={'blob_oid':oid,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
        terminal['release_record']=pin
        cell=terminal['operation']['effects'][-1];cell['operands']['release_record']=pin
        cell['record_digest']=self.P.digest(self.P.canonical({k:v for k,v in cell.items() if k!='record_digest'}))
        operation=terminal['operation'];operation['record_digest']=self.P.digest(self.P.canonical({k:v for k,v in operation.items() if k!='record_digest'}))
        oid=self.put(terminal);self.anchor(oid);self.set_ref(self.denial_ref,oid)
        with self.assertRaises(self.chp.ProjectionV2Error):self.cold()
    def test_removed_health_or_b1_and_changed_spend_link_are_refused(self):
        self.finish_d();self.release();original=self.read_ref(self.denial_ref)
        for change in ('B1_BOUND','HEALTH_PROVED','health_spend','health_link'):
            with self.subTest(change=change):
                terminal=self.read_json(original);operation=terminal['operation']
                if change in ('B1_BOUND','HEALTH_PROVED'):
                    operation['effects']=[row for row in operation['effects'] if row['kind']!=change]
                elif change=='health_spend':operation['health_spend']=None
                else:
                    cell=next(row for row in operation['effects'] if row['kind']=='HEALTH_PROVED')
                    cell['operands']['health_spend_digest']='f'*64
                    cell['record_digest']=self.P.digest(self.P.canonical({k:v for k,v in cell.items() if k!='record_digest'}))
                operation['record_digest']=self.P.digest(self.P.canonical({k:v for k,v in operation.items() if k!='record_digest'}))
                oid=self.put(terminal);self.anchor(oid);self.set_ref(self.denial_ref,oid)
                with self.assertRaises(self.chp.ProjectionV2Error):self.cold()
                self.set_ref(self.denial_ref,original)


for _name in unittest.defaultTestLoader.getTestCaseNames(T.MaintenanceAuditTail):
    if _name not in RetainedMaintenanceDischarge.__dict__:setattr(RetainedMaintenanceDischarge,_name,None)
if __name__=='__main__':
    def pin(path):
        raw=Path(path).read_bytes();return {'path':str(Path(path).resolve()),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    print(json.dumps({'scope':'ACTUAL_CAP_GIT_DISCHARGE_WITH_DECLARED_NATIVE_AND_CANONICAL_JOIN_NOMINATIONS',
        'sources':[pin(p) for p in (args.pending_source,args.host_binding_source,args.projection_source,__file__)],
        'methods':unittest.defaultTestLoader.getTestCaseNames(RetainedMaintenanceDischarge),'native_model_requests':0},sort_keys=True),flush=True)
    unittest.main(argv=[sys.argv[0],*rest])
