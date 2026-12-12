#!/usr/bin/env python3
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;BASE=ROOT/'deliverables/IMKE-S-AUTHOR-20261207-v2';C=BASE/'scientific-core'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def ptr(j,p):
 for k in p.strip('/').split('/') if p else []:j=j[int(k)] if isinstance(j,list) else j[k]
 return j
def receipt(path,pointer):
 p=BASE/path;return {'path':path,'json_pointer':pointer,'sha256':sha(p),'value':ptr(load(p),pointer)}
I=load(ROOT/'work-v3/currentness/receiving-inputs.json');R=load(ROOT/'work-v3/currentness/receiving-results.json');D=load(ROOT/'work-v3/currentness/directional-deltas.json')
claims={x['id']:x for x in load(C/'data/CANONICAL-POPULATION.json')['claims']};pairs={p['id']:p for p in load(C/'data/PAIR-ACCOUNTING.json')['pairs']}
N=load(ROOT/'work-v3/native_receiving/DIRECTIONAL-DISPOSITIONS.json');native={(x['source'],x['target']):x for x in N['directions']}
root=load(ROOT/'work-v3/root/ROOT-DIRECTIONAL-DISPOSITIONS.json');rootd={(x['source'],x['target']):x for x in root['directions']}
targets=['A1:DB-07','A1:DB-12','A1:CI-03','A1:AR-12'];sources=sorted(R['directions'])
extras=[('A2:'+s,'A1:IR-08') for s in ['FCA-01','FCA-02','FCA-03','FCA-05','CMP-06']]+[('A2:'+s,'A1:AR-02') for s in ['MDE-02','MDE-04','MDE-07']]
receipts=[]
for sid in targets+['A1:IR-08','A1:AR-02']:
 r=claims[sid];p='proposed-public-edition/parents/A1/'+r['native_locator'].split(':',1)[1].split('#')[0];receipts.append(receipt(p,r['native_locator'].split('#')[1]))
db='proposed-public-edition/parents/A1/research/database/probe-results.json';dbj=load(BASE/db)
for k in ['DB-CASE-01','DB-CASE-08','DB-CASE-09','DB-CASE-12']:
 i=next(i for i,x in enumerate(dbj['cases']) if x['id']==k);receipts.append(receipt(db,'/cases/'+str(i)))
arch='proposed-public-edition/parents/A1/research/archives/CASES-AND-OBSERVATIONS.json';ar=load(BASE/arch)
for k in ['CASE-AR-05','CASE-AR-09']:
 i=next(i for i,x in enumerate(ar['cases']) if x['id']==k);receipts.append(receipt(arch,'/cases/'+str(i)))
for path,pointer in [('proposed-public-edition/parents/A1/research/probes/inputs.json',''),('proposed-public-edition/parents/A1/research/probes/RESULTS.json','/refresh'),('proposed-public-edition/parents/A1/research/probes/RESULTS.json','/refresh_equivalence_scope'),('scientific-core/studies/information_models/construction-inputs.json','/C05'),('scientific-core/studies/information_models/construction-results.json','/cases/S12-C05'),('scientific-core/studies/information_models/construction-results.json','/cases/S12-C02')]:receipts.append(receipt(path,pointer))
save('SOURCE-RECEIPTS.json',{'native_receipts':receipts,'unchanged_prior_currentness_sources':{'source_receipts_path':'corrections/qf01_residual/currentness/source-receipts.json','working_path':'work-v3/currentness/source-receipts.json','sha256':sha(ROOT/'work-v3/currentness/source-receipts.json')},'source_access_ceiling':'Actual admitted local records and already performed S receiving only; no new paper/empirical campaign.'})
snapshot={'schema':'IMKE-S-V3-CURRENTNESS-PORT-INPUTS-1','currentness_inputs':I,'currentness_results':R,'source_dossiers':{x['source']:x for x in D['directions'] if x['source'].startswith('A2:')},'native_claims':{s:claims[s] for s in set(targets+sources+[x for pair in extras for x in pair])},'population':[],'C02_result':load(C/'studies/information_models/construction-results.json')['cases']['S12-C02'],'A1_reverse_operands':{'C05':load(C/'studies/information_models/construction-inputs.json')['C05'],'C05_result':load(C/'studies/information_models/construction-results.json')['cases']['S12-C05'],'database_cases':{x['id']:x for x in dbj['cases'] if x['id'] in ['DB-CASE-01','DB-CASE-08','DB-CASE-09','DB-CASE-12']},'root_inputs':load(BASE/'proposed-public-edition/parents/A1/research/probes/inputs.json'),'root_refresh':load(BASE/'proposed-public-edition/parents/A1/research/probes/RESULTS.json')['refresh'],'root_refresh_scope':load(BASE/'proposed-public-edition/parents/A1/research/probes/RESULTS.json')['refresh_equivalence_scope'],'AR12_cases':{x['id']:x for x in ar['cases'] if x['id'] in ['CASE-AR-05','CASE-AR-09']}}}
for s in sources:
 for t in targets:
  p=pairs[t+'|'+s];n=native.get((s,t));rn=rootd.get((s,t));on=native.get((t,s));orr=rootd.get((t,s))
  snapshot['population'].append({'source':s,'target':t,'pair_id':p['id'],'before_cell':p['reverse'],'opposite_before_cell':p['forward'],'native_owned_incoming':{'id':n.get('id'),'new_status':n['new_status'],'disposition':n} if n else None,'root_owned_incoming':rn,'native_owned_opposite':{'id':on.get('id'),'new_status':on['new_status'],'disposition':on} if on else None,'root_owned_opposite':orr})
for s,t in extras:
 p=pairs[t+'|'+s];n=native.get((s,t));rn=rootd.get((s,t));on=native.get((t,s));orr=rootd.get((t,s))
 snapshot['population'].append({'source':s,'target':t,'pair_id':p['id'],'before_cell':p['reverse'],'opposite_before_cell':p['forward'],'native_owned_incoming':{'id':n.get('id'),'new_status':n['new_status'],'disposition':n} if n else None,'root_owned_incoming':rn,'native_owned_opposite':{'id':on.get('id'),'new_status':on['new_status'],'disposition':on} if on else None,'root_owned_opposite':orr,'causal_extension':'Already performed C01/C02 current applicability or OP09 semantic usability, specifically requested after native residual readback.'})
save('INPUTS.json',snapshot)
print(json.dumps({'incoming_positions':len(snapshot['population']),'old_material':sum(x['before_cell']['status']=='material' for x in snapshot['population']),'native_owned':sum(bool(x['native_owned_incoming']) for x in snapshot['population']),'receipts':len(receipts)}))
