#!/usr/bin/env python3
"""Check recoverable focused-correction commitments, not scholarly validity.

This reads preserved observations; it never generates participants or rewrites science.
"""
import argparse,copy,hashlib,json
from pathlib import Path

def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(root,overrides=None):
    overrides=overrides or {};errors=[]
    def get(name):return overrides[name] if name in overrides else read(root/name)
    def require(ok,code,detail):
        if not ok:errors.append(code+': '+detail)
    try:
        rows=get('model/relations.json');index={r['id']:r for r in rows}
        changes=get('scientific/continuation/record-changes.json')
        for item in changes['directions']:
            require(index[item['id']]==item['after'],'CORRECTION_CORRESPONDENCE',item['id'])
            require(item['before']['status']!=item['after']['status'] if item['status_changed'] else item['before']['status']==item['after']['status'],'STATUS_HISTORY',item['id'])
        scope=get('scientific/continuation/scope-ledger.json')
        require({r['id'] for r in rows if r['source']=='VIS-P03'}==set(scope['VIS_P03_all_outward_ids']),'VIS03_AFFECTED_POPULATION','outward population differs')
        evidence={}
        for file in ['transport-evidence.json','accessible-operation-evidence.json']:
            for record in get('scientific/vis/'+file)['records']:
                require(record['id'] not in evidence,'DUPLICATE_EVIDENCE_ID',record['id']);evidence[record['id']]=record
                require(bool(record.get('source_id')) and bool(record.get('source_url')) and bool(record.get('locator')),'EVIDENCE_SOURCE_ROUTE',record['id'])
                require(bool(record.get('current_applicability')) and bool(record.get('evidence_ceiling')),'EVIDENCE_SCOPE',record['id'])
        def walk(value,rowid):
            if isinstance(value,dict):
                kind=value.get('operand_type','')
                if 'CANDIDATE' in kind:
                    require(value.get('empirical_admission',False) is False,'CANDIDATE_EVIDENCE_PROMOTION',rowid)
                for key in ['evidence_record_ids','inherited_record_ids','selected_observation_records']:
                    if key in value:
                        for ident in value[key]:require(ident in evidence,'UNKNOWN_EVIDENCE_ID',rowid+' / '+ident)
                for key,child in value.items():
                    if key.startswith('current_') and isinstance(child,str):
                        require(child not in {'PASS','OBSERVED_SUCCESS','ESTABLISHED_BENEFIT'},'UNOBSERVED_CURRENT_RESULT',rowid+' / '+key)
                    walk(child,rowid)
            elif isinstance(value,list):
                for child in value:walk(child,rowid)
        for row in rows:
            if 'operand_binding' in row:walk(row['operand_binding'],row['id'])
            if 'claim_assessments' in row:walk(row['claim_assessments'],row['id'])
        props=get('scientific/vis/properties.json')
        specials=changes['canonical_internal_and_shared_rule_changes']
        for ix in [2,8]:
            prior=next(r['before'] for r in specials if r['locator']==f'scientific/vis/properties.json#/{ix}')
            require(props[ix]['predicate']==prior['predicate'],'PREDICATE_PRESERVATION',props[ix]['id'])
        p=get('scientific/continuation/preservation.json');is_public=(root/'PUBLIC-MANIFEST.json').exists()
        for record in p['protected_original_study_files']:
            expected=record['predecessor_public_sha256'] if is_public else record['before_sha256']
            require(expected is not None and sha(root/record['path'])==expected,'ORIGINAL_STUDY_PRESERVATION',record['path'])
        cases=get('scientific/continuation/discriminators.json')['cases'];c={x['id']:x for x in cases}
        require(c['SC-01']['empirical_admission'] is False and c['SC-01']['EncodingBenefit']=='UNKNOWN','COUNTERMODEL_PRESERVATION','untested candidate')
        require(c['SC-05']['durability_truth_current_use_certified'] is False and c['SC-05']['recovery_gain']=='UNKNOWN','PARTIAL_RECOVERY_BOUNDARY','partial operation')
        return {'status':'PASS' if not errors else 'FAIL','errors':errors,'checked_changed_direction_records':len(changes['directions']),'explicit_evidence_records':len(evidence),'protected_original_study_files':len(p['protected_original_study_files']),'reasoned_cases':len(cases),'scope':'Record/evidence typing, ledger correspondence, unchanged predicates and original study bytes. Does not independently validate source findings, relation insight, all semantic prose or D qualification.'}
    except Exception as exc:return {'status':'FAIL','errors':errors+['READ_OR_SCHEMA: '+repr(exc)]}

def controls(root):
    result=[]
    rows=read(root/'model/relations.json');idx=next(i for i,r in enumerate(rows) if r['id']=='VIS-P03__TO__KM-P10')
    bad=copy.deepcopy(rows);bad[idx]['operand_binding'][0]['empirical_admission']=True
    tests=[('candidate_promoted_to_empirical',{'model/relations.json':bad},'CANDIDATE_EVIDENCE_PROMOTION')]
    data=read(root/'scientific/vis/transport-evidence.json');data['records']=[]
    tests.append(('selected_source_observation_removed',{'scientific/vis/transport-evidence.json':data},'UNKNOWN_EVIDENCE_ID'))
    bad=copy.deepcopy(rows);bad[idx]['claim_assessments']['current_EncodingBenefit']='PASS'
    tests.append(('unobserved_current_benefit_passed',{'model/relations.json':bad},'UNOBSERVED_CURRENT_RESULT'))
    for name,changed,expected in tests:
        receipt=check(root,changed);result.append({'control':name,'expected_error':expected,'detected':any(e.startswith(expected+':') for e in receipt['errors'])})
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',nargs='?',default='.');p.add_argument('--self-test',action='store_true');p.add_argument('--output');a=p.parse_args();root=Path(a.root).resolve();r=check(root)
    if a.self_test:
        r['corrupted_data_controls']=controls(root)
        if not all(x['detected'] for x in r['corrupted_data_controls']):r['status']='FAIL'
    if a.output:
        out=Path(a.output).resolve()
        if out==root or root in out.parents:raise SystemExit('Write receipts outside the immutable subject')
        out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps(r,indent=2));raise SystemExit(0 if r['status']=='PASS' else 1)
