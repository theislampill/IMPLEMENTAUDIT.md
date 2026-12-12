#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;BASE=ROOT/'deliverables/IMKE-S-AUTHOR-20261207-v2';C=BASE/'scientific-core'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def ptr(x,p):
 for k in p.strip('/').split('/') if p else []:
  k=k.replace('~1','/').replace('~0','~');x=x[int(k)] if isinstance(x,list) else x[k]
 return x
checks=[]
for r in load(OUT/'SOURCE-RECEIPTS.json')['native_receipts']:
 p=BASE/r['path'];checks.append({'kind':'source_hash_pointer_value','path':r['path'],'pointer':r['json_pointer'],'pass':sha(p)==r['sha256'] and ptr(load(p),r['json_pointer'])==r['value']})
oldlane=ROOT/'work-v3/currentness';oldmanifest=load(oldlane/'ARTIFACT-MANIFEST.json')
checks.append({'kind':'prior_currentness_manifest_identity','pass':sha(oldlane/'ARTIFACT-MANIFEST.json')=='8fb4e405fc84ba5404232b7cd39e6790a7441c9e3ea618c4939a1ee8a0dff880'})
for r in oldmanifest['files']:
 p=oldlane/r['path'];checks.append({'kind':'prior_lane_payload_preserved','path':r['path'],'pass':sha(p)==r['sha256'] and p.stat().st_size==r['bytes']})
pairs={x['id']:x for x in load(C/'data/PAIR-ACCOUNTING.json')['pairs']}
overlay=load(OUT/'integration-overlay.json')['updates']
for x in overlay:checks.append({'kind':'exact_before_cell','direction':x['source']+'>'+x['target'],'pass':pairs[x['pair_id']][x['orientation']]==x['expected_before']})
R=load(OUT/'RESULTS.json');D=load(OUT/'DIRECTIONAL-DISPOSITIONS.json');ds=D['directions'];by={x['direction']:x for x in ds}
checks.append({'kind':'all_directed_positions_and_opposites','pass':len(ds)==136 and len(by)==136 and all(x['opposite_assessment']['direction'] in by for x in ds)})
checks.append({'kind':'all_new_have_actual_operation','pass':all(x['actual_receiving_operation'] and x['receiver_output'] and x['actual_source_product'] for x in ds if x['disposition']=='ACTUAL_SCOPED_PARTIAL_RECEIVING')})
checks.append({'kind':'all_U_explicit_scientific_binding','pass':all(x.get('unestablished_receiving_binding') and x.get('available_source_product') for x in ds if x['new_status']=='examined_unresolved')})
checks.append({'kind':'no_dictionary_absence_disposition','pass':len([x for x in ds if x['new_status']=='examined_unresolved'])==27 and all(x['disposition']=='EXPLICIT_INDEPENDENT_REVERSE_ASSESSMENT' for x in ds if x['new_status']=='examined_unresolved')})
checks.append({'kind':'operation_counts_match_install','pass':len(overlay)==72==len(R['incoming_operations'])+len(R['independent_reverse_operations'])})
checks.append({'kind':'result_input_instrument_bindings','pass':R['inputs_sha256']==sha(OUT/'INPUTS.json') and R['instrument_sha256']==sha(OUT/'receiving.py')})
checks.append({'kind':'all_finite_receiving_discriminators','pass':R['all_checks_pass'] and all(R['checks'].values())})
checks.append({'kind':'frozen_v2_core_manifest_preserved','pass':sha(C/'SCIENCE-MANIFEST.json')=='459e2bf54c2e84b6097cd37d0f8b59ff604b4b72905d29f85bf89d0eb3d4e4cf'})
if not all(x['pass'] for x in checks):raise AssertionError([x for x in checks if not x['pass']])
save('AUTHOR-VERIFICATION.json',{'role':'Author preparation and affected consistency check, not independent scientific acceptance','timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':checks,'finite_discriminators':R['checks'],'all_pass':True,'limits':'Receipts and finite operations are verified at their stated source roles. This cannot substitute for the same two independent terminal functions.'})
files=[]
for p in sorted(OUT.iterdir()):
 if p.is_file() and p.name!='MANIFEST.json':files.append({'path':p.name,'bytes':p.stat().st_size,'sha256':sha(p)})
save('MANIFEST.json',{'schema':'IMKE-S-V3-CURRENTNESS-PORT-AUTHOR-LANE-1','files':files,'role':'Bounded author propagation extension; independent qualification remains separate.'})
print(json.dumps({'files':len(files),'source_and_consistency_checks':len(checks),'finite_discriminators':len(R['checks']),'all_pass':True,'manifest_sha256':sha(OUT/'MANIFEST.json')}))
