#!/usr/bin/env python3
"""Constructed request-free selector/fence controls, never host or route admission evidence.

Currentness/source producers and Git object transport are explicit fixture seams.
The actual owner parses/derives the request, selects the ref, checks the received
values, runs every opening/closing fence and formats the result. The unchanged
admission value owner additionally receives a fresh disposable JSON namespace;
no actual controller, Git ref, H0 store or native child is created or replayed.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(os.environ.get('R0034_ORDINARY_PROJECTION', str(
    ROOT / 'source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py')))


def main():
    spec = importlib.util.spec_from_file_location('current_transaction_owner', SOURCE)
    route = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = route
    spec.loader.exec_module(route)
    checks = []
    controller = 'fixture-current-route'
    tx_a, tx_b = ('sha256:' + digit * 64 for digit in 'ab')
    current = {'claim_id':'fixture-claim', 'explicit_run_root':'fixture-run',
               'continuity_generation':'G0001', 'continuity_receipt':'fixture-current-receipt'}
    binding = {'host_id':'fixture-host', 'host_session_id':'fixture-session',
               'host_binding_generation':'fixture-binding'}

    def check(name, condition):
        assert condition, name
        checks.append(name)

    def record(transaction, decision='REQUIRED', state='SATISFIED'):
        argv = ['route-trigger', 'IMMUTABLE_INDEPENDENT_REVIEW']
        if decision != 'REQUIRED':
            argv = ['fixture-exact-action']
        result = {'schema':route.RECORD_SCHEMA, 'predicate_version':route.PREDICATE_VERSION,
            'controller_id':controller, **current, **binding,
            'boundary':{'kind':'fixture-boundary','event_id':'fixture-event','digest':'sha256:'+'1'*64},
            'scope':{'identity':'fixture-scope','digest':'sha256:'+'2'*64},
            'action':{'identity':'fixture-action','digest':route.digest_json(argv),
                      'class':'fixture-class','argv':argv},
            'inputs':[{'identity':'fixture-input','path':'fixture-input.txt',
                       'digest':'sha256:'+'3'*64,'status':'CURRENT'}],
            'package':{'source_digests':{'fixture-source':'sha256:'+'4'*64}},
            'decision':decision,'classification':'MECHANICALLY_REQUIRED' if decision=='REQUIRED'
                          else 'MECHANICALLY_NOT_REQUIRED' if decision=='NOT_REQUIRED' else 'JUDGEMENT_REQUIRED',
            'invalidators':[], 'expiry_fingerprint':'sha256:'+'5'*64,
            'route_transaction_id':transaction, 'obligation_id':'sha256:'+'6'*64 if decision=='REQUIRED' else None,
            'route_state':state if decision=='REQUIRED' else None,
            'record_identity':'sha256:'+'7'*64,
            'presentation':{'parent_holon':'fixture parent','consuming_frontier':'fixture frontier'}}
        if decision=='REQUIRED' and state!='UNSATISFIED':
            packet={'schema':route.PACKET_SCHEMA,'obligation_id':result['obligation_id'],
                    'route_transaction_id':transaction,'target_identity':'audit-assess',
                    'source_event':{'schema':route.SOURCE_EVENT_SCHEMA,'source_identity':'fixture-event',
                        'provenance':{'schema':route.SOURCE_EVENT_PROVENANCE_SCHEMA,
                                      'event_id':'fixture-event','host_correlation_id':'sha256:'+'8'*64},
                        'body':'controlled fixture source event','kind':'one-shot-action',
                        'reactivation':{'reopen':False,'target_changed':False,'invalidating_evidence':False}}}
            result['lifecycle']={'state':state,'delivery':{'packet':route.bytes_identity(
                json.dumps(packet,sort_keys=True).encode())},'governor_decision_count':1 if state=='SATISFIED' else 0}
        return result

    class Reader:
        def __init__(self, repo): pass
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def read(self, oid, label): return fixture_blobs[oid]

    fixture_blobs = {}
    ref_a = route.transaction_route_ref_name(controller, tx_a)
    ref_b = route.transaction_route_ref_name(controller, tx_b)
    default_ref = route.ref_name(controller)
    with tempfile.TemporaryDirectory(prefix='current-transaction-values-') as directory:
        common = Path(directory)
        # Existing transaction admission semantics in an unbound disposable
        # namespace; these files are not native custody or currentness proof.
        admission_a = route.admit_transaction_child(common, controller, tx_a, 'audit-assess',
                                                    ['writer:a'], ['dependency:a'])
        admission_b = route.admit_transaction_child(common, controller, tx_b, 'audit-state',
                                                    ['writer:b'], ['dependency:b'])
        check('disjoint-same-controller-admissions',
              admission_a['decision']==admission_b['decision']=='ADMITTED')
        for name, tx, writers, dependencies, error in (
            ('same-transaction-one-child',tx_a,[],[],'MAX_CHILD_PER_ROUTE_TRANSACTION_1'),
            ('typed-writer-conflict','sha256:'+'c'*64,['writer:a'],[],'WRITER_CONFLICT'),
            ('typed-dependency-conflict','sha256:'+'d'*64,[],['dependency:b'],'DEPENDENCY_CONFLICT'),
        ):
            try:
                route.admit_transaction_child(common,controller,tx,'audit-implement',writers,dependencies)
            except route.RouteUnavailable as exc:
                check(name,str(exc)==error)
            else: raise AssertionError(name)
        admission_before={str(p.relative_to(common)):p.read_bytes() for p in common.rglob('*.json')}

        def run_case(name, *, transaction=tx_a, selected=None, other=None, default=None,
                     mode='admit', expected=0, error=None, drift=None):
            selected=copy.deepcopy(record(tx_a) if selected is None else selected)
            other=copy.deepcopy(record(tx_b,state='UNSATISFIED') if other is None else other)
            refs={ref_a:('a'*40,selected),ref_b:('b'*40,other)}
            if default is not None: refs[default_ref]=('c'*40,copy.deepcopy(default))
            fixture_blobs.clear()
            for oid,value in refs.values():fixture_blobs[oid]=json.dumps(value).encode()
            before=copy.deepcopy(refs); reads=[]; evaluations=[]; controller_reads=[]; semantic_reads=[]
            active = refs.get(route.transaction_route_ref_name(controller,transaction) if transaction else default_ref)
            expected_value=active[1] if active else selected
            args=argparse.Namespace(controller=controller,store=str(common/'uncreated-h0'),
                host_id=binding['host_id'],host_session_id=binding['host_session_id'],
                binding_generation=binding['host_binding_generation'],route_transaction_id=transaction)

            def transport(command,**kwargs):
                assert command[1:3]==['rev-parse','--verify'], command
                ref=command[3]; reads.append(ref)
                if drift=='ref' and len(reads)==3:
                    return subprocess.CompletedProcess(command,0,'d'*40+'\n','')
                if ref not in refs:return subprocess.CompletedProcess(command,1,'','missing fixture ref')
                return subprocess.CompletedProcess(command,0,refs[ref][0]+'\n','')

            def semantics(repo, received_controller, oid, value, **kwargs):
                semantic_reads.append(oid)
                if value.get('controller_id') != received_controller:
                    route.fail('fixture semantic producer refuses foreign controller')

            def current_controller(repo,received_controller):
                controller_reads.append(received_controller)
                value=dict(current)
                if drift=='currentness' and len(controller_reads)==2:value['continuity_receipt']='changed'
                return value

            def evaluate(repo,received_common,received_args,received_current,request,**kwargs):
                evaluations.append(copy.deepcopy((request,kwargs)))
                assert received_args.route_transaction_id==transaction
                assert kwargs['expected_identity_inputs']==expected_value['package']['source_digests']
                fingerprint=expected_value['expiry_fingerprint']
                if drift=='source' and len(evaluations)==2:fingerprint='sha256:'+'9'*64
                return (expected_value['decision'],expected_value['classification'],
                    expected_value['invalidators'],{},fingerprint,
                    expected_value['route_transaction_id'],expected_value['obligation_id'])

            # An unexpected changed closing OID must be a readable canonical
            # fixture too, so refusal comes from the genuine closing comparison.
            fixture_blobs['d'*40]=json.dumps(selected).encode()
            output,diagnostic=io.StringIO(),io.StringIO(); status=0
            with contextlib.ExitStack() as stack:
                for key,value in {
                    'repo_context':lambda:(common,None,str(common)),
                    'namespace_gate':lambda *args,**kwargs:contextlib.nullcontext(),
                    'trusted_host_executable':lambda *args:Path('/unexecuted-fixture-git'),
                    'RouteObjectReader':Reader, 'validate_route_record_semantics':semantics,
                    'validate_canonical_route_record_bytes':lambda *args,**kwargs:None,
                    'current_controller':current_controller,'evaluate':evaluate,
                    'validate_source_event_binding':lambda *args,**kwargs:None,
                    'projection_status':lambda *args:'FIXTURE_ONLY',
                    'release_transaction_admission':lambda *args,**kwargs:(_ for _ in ()).throw(
                        AssertionError('current read released transaction admission')),
                }.items():stack.enter_context(patch.object(route,key,value))
                stack.enter_context(patch.object(route.subprocess,'run',transport))
                stack.enter_context(contextlib.redirect_stdout(output))
                stack.enter_context(contextlib.redirect_stderr(diagnostic))
                try:
                    (route.command_admit_current if mode=='admit' else route.command_observe_current)(args)
                except SystemExit as exc:status=exc.code
            value=json.loads(output.getvalue())
            check(name,status==expected and (error is None or error in value.get('error','')))
            check(name+'-no-ref-or-admission-mutation',refs==before and admission_before=={
                str(p.relative_to(common)):p.read_bytes() for p in common.rglob('*.json')})
            if expected==0:
                check(name+'-selected-ref-fences',reads==[(route.transaction_route_ref_name(controller,transaction)
                    if transaction else default_ref)]*3 and len(evaluations)==2 and len(controller_reads)==2)
                check(name+'-correlated-result',value['route_transaction_id']==(
                    expected_value['route_transaction_id'] if expected_value['decision']=='REQUIRED' else None))
                check(name+'-presentation-preserved',evaluations[0][0]['presentation']==expected_value['presentation'])
            else:
                check(name+'-no-advance',value.get('advance_allowed') is False)
            return semantic_reads,value

        run_case('selected-terminal-transaction')
        run_case('selected-terminal-observation',mode='observe')
        run_case('default-controller-mode',transaction=None,default=record(tx_a))
        run_case('default-nontrigger-mode',transaction=None,default=record(tx_a,'NOT_REQUIRED'))
        run_case('absent-transaction',transaction='sha256:'+'f'*64,expected=2,error='decision is absent')
        foreign=record(tx_a);foreign['route_transaction_id']=tx_b
        run_case('foreign-transaction-under-selected-ref',selected=foreign,expected=2,error='foreign record')
        foreign=record(tx_a);foreign['host_session_id']='foreign-session'
        run_case('foreign-active-binding',selected=foreign,expected=2,error='bound host_session_id changed')
        run_case('unsatisfied-transaction',selected=record(tx_a,state='UNSATISFIED'),expected=3)
        run_case('pending-controller',transaction=None,default=record(tx_a,'PENDING'),expected=3)
        run_case('nontrigger-cannot-be-relocated',selected=record(tx_a,'NOT_REQUIRED'),expected=2,
                 error='requires child-bound REQUIRED')
        for drift in ('ref','source','currentness'):
            run_case('closing-'+drift+'-drift',drift=drift,expected=2,error='changed during the currentness check')
        for schema in ('implementaudit.post-compaction-recovery.v3','implementaudit.post-compaction-recovery.v4'):
            recovery=record(tx_a);recovery['schema']=route.RECOVERY_RECORD_SCHEMA
            recovery['recovery_capsule']={'schema':schema}
            for transaction in (None,tx_a):
                reads,_=run_case('recovery-excluded-'+schema[-2:]+'-'+('transaction' if transaction else 'default'),
                    transaction=transaction,selected=recovery,default=recovery,expected=2,
                    error='recovery record cannot occupy ordinary route custody')
                check('recovery-refuses-before-native-receiving-'+schema[-2:]+'-'+str(bool(transaction)),not reads)

        # Preserve the actual optional record derivation; history remains a
        # request to its owner, not a newly admitted child transaction.
        history=record(tx_a,state='UNSATISFIED')
        history['action']['argv']=['route-trigger','QUERY_HISTORY_THEN_RESUME','iaevt-v1-'+'0'*64]
        history['action']['digest']=route.digest_json(history['action']['argv'])
        history['history_query']=route.normalized_history_query(history)
        request=route.candidate_request_from_record(history,require_current_inputs=False)
        check('history-query-derivation-preserved',route.normalized_history_query(request)==history['history_query'])
        check('optional-presentation-derivation-preserved',request['presentation']==history['presentation'])
        history.pop('presentation')
        check('absent-presentation-is-not-invented','presentation' not in route.candidate_request_from_record(
            history,require_current_inputs=False))

    print(json.dumps({'scope':'CONSTRUCTED_CURRENT_GATE_AND_DISPOSABLE_ADMISSION_VALUES_ONLY',
        'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(), 'controls':len(checks),
        'passed':checks,'actual_host_currentness':False,'native_admission':False,
        'controller_or_git_ref_created':False},sort_keys=True))


if __name__=='__main__':main()
