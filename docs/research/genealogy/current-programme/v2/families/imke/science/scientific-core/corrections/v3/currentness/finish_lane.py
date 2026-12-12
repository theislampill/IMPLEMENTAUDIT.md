#!/usr/bin/env python3
"""Prepare exact install records and bounded author consistency receipts."""
from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
BASE=ROOT/'deliverables/IMKE-S-AUTHOR-20261207-v2';C=BASE/'scientific-core'
def load(p):return json.loads(p.read_text())
def write(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ptr(x,p):
 for k in p.strip('/').split('/') if p else []:
  k=k.replace('~1','/').replace('~0','~');x=x[int(k)] if isinstance(x,list) else x[k]
 return x
d=load(OUT/'directional-deltas.json');res=load(OUT/'receiving-results.json');inp=load(OUT/'receiving-inputs.json');pop=load(OUT/'causal-population.json')
contracts=[];blocks=[];updates=[]
for x in d['directions']:
 reverse=x['source']=='A1:AR-08';out=res['reverse_CMP05'] if reverse else res['directions'][x['source']]
 if reverse:
  produced=inp['A1_C01'];carrier=x['carrier'];interpretation=x['interpretation_map'];consequence=x['changed_consequence']
 else:
  key=x['source_evidence_key']
  produced=inp['source_values'][key] if key in inp['source_values'] else inp['graph_constructions'][key]
  if x['source']=='A2:MDE-01':produced={'source_role':'Declared task/purpose, not the independently supplied update','questions':{'first_coordinate':inp['source_values']['OP08']['first_field']['q'],'complement':inp['source_values']['OP08']['complement_field']['q']}}
  carrier=x['actual_source_product'];interpretation=x['interpretation_map'];consequence=out['output']
 contract={'id':x['contract_id'],'source':x['source'],'target':x['target'],'status':'material',
  'kind':'SCOPED_NATIVE_PARTIAL_RECEIVING','finding':'IMKE-S-V2-QF01-R',
  'actual_source_product':produced,'carrier':carrier,'interpretation_mapping':interpretation,
  'receiving_operation':x['receiving_operation'],'actual_receiving_output':out,'changed_consequence':consequence,
  'independent_premises':x['independent_premises'],'cheap_alternative':x['cheap_alternative'],
  'resource_consequences':x['resource_consequences'],'evidence_ceiling':x['evidence_ceiling'],
  'genealogy':x.get('genealogy','The named unchanged OP/graph construction is shared across receiving destinations. This is not another empirical trial or scientific discovery.'),
  'full_dossier':'corrections/qf01_residual/currentness/directional-deltas.json',
  'source_receipts':'corrections/qf01_residual/currentness/source-receipts.json',
  'actual_receiving':'corrections/qf01_residual/currentness/receiving-results.json',
  'author_role':'S author scientific correction; independent terminal acceptance remains separate.'}
 contracts.append(contract)
 blocks.append({'id':x['block_id'],'status':'material','source_ids':[x['source']],'target_ids':[x['target']],
  'member_pairs':[{'source':x['source'],'target':x['target']}],'contract_ids':[x['contract_id']],
  'rationale':consequence,'guard':x['independent_premises'],'evidence':['corrections/qf01_residual/currentness/receiving-results.json','corrections/qf01_residual/currentness/source-receipts.json'],
  'exceptions':x['evidence_ceiling'],'reentry':'Changed carrier, interpretation, task, source scope or premise receipt requires the corresponding bounded reassessment; no automatic family promotion.'})
 b=x['before'];updates.append({'source':x['source'],'target':x['target'],'pair_id':b['pair_id'],'orientation':b['orientation'],'expected_before':{k:b[k] for k in ['status','block_id','contract_ids']},'after':{'status':'material','block_id':x['block_id'],'contract_ids':[x['contract_id']]}})
write('new-contracts.json',contracts);write('new-material-blocks.json',blocks);write('integration-overlay.json',{'finding':'IMKE-S-V2-QF01-R','updates':updates,'residual_role_explanations':'causal-population.json','scope':'Fifteen incoming currentness changes and one independently sourced reverse; preserve all other direction bindings.'})
checks=[]
for r in load(OUT/'source-receipts.json')['receipts']:
 p=BASE/r['path'];ok=sha(p)==r['sha256'] and ptr(load(p),r['json_pointer'])==r['value']
 checks.append({'kind':'native_hash_pointer_value','path':r['path'],'pointer':r['json_pointer'],'pass':ok})
canonical=load(C/'data/PAIR-ACCOUNTING.json')['pairs'];pairs={p['id']:p for p in canonical}
for u in updates:
 checks.append({'kind':'exact_prior_direction','direction':u['source']+'>'+u['target'],'pass':pairs[u['pair_id']][u['orientation']]==u['expected_before']})
checks.append({'kind':'complete_45_source_role_partition','pass':len(pop['records'])==45 and len({x['source'] for x in pop['records']})==45 and sum(x['status']=='material' for x in pop['records'])==19 and sum(x['status']=='examined_unresolved' for x in pop['records'])==26})
checks.append({'kind':'v2_private_manifest_preserved','pass':sha(C/'SCIENCE-MANIFEST.json')=='459e2bf54c2e84b6097cd37d0f8b59ff604b4b72905d29f85bf89d0eb3d4e4cf'})
checks.append({'kind':'finite_receiving_all_checks','pass':res['all_checks_pass']})
checks.append({'kind':'source_instrument_digests','pass':res['input_sha256']==sha(OUT/'receiving-inputs.json') and res['instrument_sha256']==sha(OUT/'currentness_receiving.py')})
assert all(x['pass'] for x in checks),[x for x in checks if not x['pass']]
write('AUTHOR-CONSISTENCY-RECEIPT.json',{'role':'Proportionate author preparation check; not independent scientific qualification','timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':checks,'all_pass':True,'finite_checks':res['checks'],'scope_limit':'Native full source bodies are included for reuse. Scientific reading here was the actual source-operation/product fields, selected native receiver definitions and literal operands needed by the residual causal class; no new full-paper claim.'})
files=[]
for p in sorted(OUT.iterdir()):
 if p.is_file() and p.name!='ARTIFACT-MANIFEST.json':files.append({'path':p.name,'bytes':p.stat().st_size,'sha256':sha(p)})
write('ARTIFACT-MANIFEST.json',{'schema':'IMKE-S-V3-CURRENTNESS-AUTHOR-LANE-1','author_role':'Currentness contributor to S author successor, not nonauthor scientific qualifier','files':files})
print(json.dumps({'contracts':len(contracts),'updates':len(updates),'source_and_consistency_checks':len(checks),'all_pass':True,'manifest_sha256':sha(OUT/'ARTIFACT-MANIFEST.json')}))
