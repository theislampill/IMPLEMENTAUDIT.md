#!/usr/bin/env python3
"""Bounded author consistency, including the missing-member causal failure check.

This is not a scientific qualification and does not rerun predecessor science.
Run in the preserved author-lane layout, with the exact v2 package supplied.
"""
import argparse, hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path

P=Path(__file__).resolve().parent; W=P.parent
ap=argparse.ArgumentParser()
ap.add_argument('--predecessor-package',type=Path,required=True)
args=ap.parse_args(); predecessor=args.predecessor_package.resolve()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text())
def ptr(value,pointer):
    for raw in pointer.split('/')[1:]:
        key=raw.replace('~1','/').replace('~0','~')
        value=value[int(key)] if isinstance(value,list) else value[key]
    return value
I=read(P/'INPUTS.json'); R=read(P/'RESULTS.json')
D=read(P/'DIRECTIONAL-DISPOSITIONS.json'); G=read(P/'GAP-CLASS-AUDIT.json')
N=read(P/'REVIEWED-NEGATIVE-MEMBERS.json')
assert R['inputs_sha256']==sha(P/'INPUTS.json')
assert R['code_sha256']==sha(P/'receiving.py')
assert R['all_checks_pass'] and len(R['checks'])==8 and all(x['pass'] for x in R['checks'])
assert len(I['native_records'])==88 and len(I['inventory'])==80

checked_refs={}; checked_pointers=0
def resolve(path):
    if path.startswith('corrections/v3/residual_audit/'):
        return P/path.removeprefix('corrections/v3/residual_audit/')
    if path.startswith('corrections/v3/native/'):
        return W/'native_receiving'/path.removeprefix('corrections/v3/native/')
    if path.startswith(('scientific-core/','proposed-public-edition/')):
        return predecessor/path
    raise ValueError('Unscoped reference '+path)
def checkref(ref):
    global checked_pointers
    if not isinstance(ref,dict) or 'path' not in ref:return
    f=resolve(ref['path'])
    assert f.exists(),str(f)
    if str(f) not in checked_refs:checked_refs[str(f)]=sha(f)
    assert ref.get('sha256')==checked_refs[str(f)],ref
    if 'json_pointer' in ref:
        value=ptr(read(f),ref['json_pointer']);checked_pointers+=1
        if 'value' in ref:assert value==ref['value'],ref['path']+ref['json_pointer']
for k in ['frozen_native_lane_receipt','native_record_receipt','inventory_receipt','before_pairs_receipt']:
    checkref(I[k])
for ref in I['cases'].values():checkref(ref)

directions=D['directions'];pairs={(x['source'],x['target']) for x in directions}
assert len(directions)==len(pairs)==328
computed={'directions':len(directions),'new_material':sum(x['new_status']=='material' and x['old_status']!='material' for x in directions),'preserved_material':sum(x['old_status']=='material' for x in directions),'retained_unresolved':sum(x['new_status']=='examined_unresolved' for x in directions)}
assert computed==D['counts']
constructive=[]
for x in directions:
    for ref in x.get('evidence',[]):checkref(ref)
    if x['new_status']=='material' and x['old_status']!='material':assert x.get('result_pointer') and x['actual_source_product']['source_id']==x['source']
    if not x.get('result_pointer'):continue
    for receiving in [x]+x.get('additional_receivings',[]):
        assert ptr(R,receiving['result_pointer'])==receiving['receiving_output']
        source=receiving['actual_source_product'];assert source['source_id']==x['source']
        assert source['source_owned_value'] and source['actual_binding_receipts']
        for ref in source['actual_binding_receipts']:checkref(ref)
        for ref in receiving.get('native_receipts',[]):checkref(ref)
        constructive.append({'direction':x['direction'],'result_pointer':receiving['result_pointer']})

assert (P/'GAP-CLASS-AUDIT.json').read_bytes()==(P/'REVIEWED-GAP-CLASSES.json').read_bytes()
assert G['class_count']==48 and G['directed_population']==3864
members=[m for c in G['classes'] for kind in ['positive_controls','remaining_members','pending_explicit_exceptions'] for m in c[kind]]
assert len(members)==len({m['direction'] for m in members})==3864
expected={s+'>'+t for p in I['before_pairs'] if p['left'].startswith('A1:') and p['right'].startswith('A2:') for s,t in [(p['left'],p['right']),(p['right'],p['left'])]}
assert {m['direction'] for m in members}==expected
assert G['counts']=={'material':950,'unresolved':2914,'explicit_pending':0}
remaining={m['direction'] for c in G['classes'] for m in c['remaining_members']}
assert N['membership_count']==len(N['members'])==len({m['direction'] for m in N['members']})==2914
assert remaining=={m['direction'] for m in N['members']}
assert N['input_sha256']==sha(P/'INPUTS.json') and N['source_role_index_sha256']==sha(P/'SOURCE-ROLE-INDEX.json')
for receipt in G['disposition_receipts']+N['reviewed_positive_and_exception_receipts']:
    assert sha(W/receipt['author_path'])==receipt['sha256'],receipt
for lane,expected_count in [('context_view',22),('qualitative_dag',8)]:
    receipt=next(r for r in G['disposition_receipts'] if r['lane']==lane)
    rows=read(W/receipt['author_path'])['directions'];assert len(rows)==expected_count
    assert {x['source']+'>'+x['target'] for x in rows}.issubset(expected)

# Remove exactly one literal U assessment in a separate temporary author tree.
# The final files and the reviewed science are never mutated by this check.
with tempfile.TemporaryDirectory(prefix='imke-v3-gap-check-') as tmp:
    tmp=Path(tmp); tp=tmp/'residual_audit';tp.mkdir()
    for lane in ['native_receiving','currentness','currentness_extension','root','context_view']:
        (tmp/lane).symlink_to(W/lane,target_is_directory=True)
    for name in ['INPUTS.json','DIRECTIONAL-DISPOSITIONS.json','build_gap_audit.py']:
        shutil.copyfile(P/name,tp/name)
    changed=json.loads(json.dumps(N));removed=changed['members'].pop(0);changed['membership_count']-=1
    (tp/'REVIEWED-NEGATIVE-MEMBERS.json').write_text(json.dumps(changed))
    run=subprocess.run([sys.executable,str(tp/'build_gap_audit.py')],text=True,capture_output=True)
    expected_error='No explicit scientific disposition for '+removed['direction']+'; absence from positives does not establish missing binding or U'
    assert run.returncode!=0 and expected_error in run.stderr,run.stderr
    injection={'removed_direction':removed['direction'],'changed_only':'Isolated copied literal negative member register, membership_count adjusted','returncode':run.returncode,'expected_error':expected_error,'observed_error':run.stderr.strip().splitlines()[-1],'pass':True,'final_files_mutated':False}

names=['INPUTS.json','RESULTS.json','DIRECTIONAL-DISPOSITIONS.json','GAP-CLASS-AUDIT.json','REVIEWED-GAP-CLASSES.json','REVIEWED-NEGATIVE-MEMBERS.json','SOURCE-ROLE-INDEX.json','receiving.py','build_dispositions.py','source_binding.py','build_gap_audit.py','verify_author_consistency.py']
out={'schema':'IMKE-S-v3-residual-author-consistency-v1','role':'Author preparation verification only; not independent scientific acceptance','predecessor':'IMKE-S-AUTHOR-20261207-v2','local_counts':computed,'class_counts':G['counts'],'class_count':48,'directed_population':3864,'explicit_source_owned_receivings_checked':len(constructive),'distinct_source_files_checked':len(checked_refs),'source_json_pointers_checked':checked_pointers,'native_records':88,'inventory_records':80,'semantic_checks':R['checks'],'required_separate_lanes':{'context_view':22,'qualitative_packet':8},'literal_negative_member_check':injection,'files':[{'path':n,'sha256':sha(P/n)} for n in names],'limits':['Checks reconcile the author record and bounded receiving only.','No predecessor experiment or completed QF02/QF03 investigation is rerun.','The existing two independent scientific functions must judge the final exact core.']}
(P/'AUTHOR-CONSISTENCY-RECEIPT.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ['local_counts','class_counts','explicit_source_owned_receivings_checked','distinct_source_files_checked','source_json_pointers_checked']}))
print('Missing-member failure verified; author consistency receipt written.')
