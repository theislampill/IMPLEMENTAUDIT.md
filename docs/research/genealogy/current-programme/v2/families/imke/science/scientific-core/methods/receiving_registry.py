#!/usr/bin/env python3
"""Validate and reproduce explicitly assessed native receiving decisions.

This is a consumer of scientific judgments, not an automatic scientific judge.
No positive-dictionary lookup or receiver-family fallback can create a verdict.
"""
import argparse,copy,hashlib,json,tempfile
from collections import Counter
from pathlib import Path

ALLOWED={'material','examined_unresolved','bounded_no_material'}
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,message):
 if not x:raise ValueError(message)
def encoded(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def canonical_science(claims):
 return hashlib.sha256(encoded([{'id':x['id'],'native_locator':x['native_locator'],'full_native_record':x['full_native_record']} for x in sorted(claims,key=lambda r:r['id'])])).hexdigest()
def index(xs):
 d={(x['source'],x['target']):x for x in xs};need(len(d)==len(xs),'Duplicate explicit receiving position');return d
def pointer(x,p):
 for k in p.strip('/').split('/') if p.strip('/') else []:x=x[int(k)] if isinstance(x,list) else x[k.replace('~1','/').replace('~0','~')]
 return x

def validate(core,register=None,dossiers=None,check_sources=True):
 core=Path(core);r=register if register is not None else read(core/'corrections/v3/CAUSAL-RECEIVING-REGISTER.json')
 ds=dossiers if dossiers is not None else read(core/'corrections/v3/FINAL-DIRECTIONAL-RECEIVING.json')
 claims=read(core/'data/CANONICAL-POPULATION.json')['claims'];can={x['id']:x for x in claims};dm=index(ds['directions']);by=index(r['directions'])
 a=sorted(x for x in can if x.startswith('A1:'));b=sorted(x for x in can if x.startswith('A2:'))
 expected={(s,t) for s in a for t in b}|{(t,s) for s in a for t in b}
 need(set(by)==expected,'Missing or extra explicit scientific decision; no fallback verdict is permitted')
 need(canonical_science(claims)==r['canonical_science_sha256'],'Native scientific body changed; explicit decisions require scientific reassessment')
 if check_sources:
  for x in r['scientific_input_bindings']:
   p=core/x['path'];need(p.is_file(),'Required scientific input absent: '+x['path']);need(sha(p)==x['sha256'],'Scientific input changed; old decision is stale: '+x['path'])
 audit=read(core/'corrections/v3/residual_audit/GAP-CLASS-AUDIT.json');checks=0
 contracts={x['id']:x for x in read(core/'data/DIRECTIONAL-CONTRACTS.json')['contracts']}
 blocks={x['id']:x for x in read(core/'data/RELATION-BLOCKS.json')['blocks']}
 for (s,t),z in by.items():
  need(z['status'] in ALLOWED,'Invalid or unexamined verdict: '+s+'>'+t)
  need(z.get('source_native_locator')==can[s]['native_locator'] and z.get('target_native_locator')==can[t]['native_locator'],'Wrong native binding: '+s+'>'+t)
  need(bool(z.get('available_source_product')),'Missing actual source-product acknowledgment: '+s+'>'+t)
  need(bool(z.get('native_receiving_requirement')),'Missing native receiving duty: '+s+'>'+t)
  need(bool(z.get('scientific_decision_basis')),'Missing scientific basis: '+s+'>'+t)
  if z['status']=='material':
   if z['scientific_decision_basis']=='ACTUAL_NATIVE_RECEIVING':
    need((s,t) in dm,'Missing positive receiving dossier; no unresolved fallback permitted: '+s+'>'+t)
    q=dm[(s,t)];need(q['new_status']=='material','Dossier and active decision disagree')
    for f in ['actual_source_product','receiving_operation','receiver_output','changed_consequence','sufficient_cheap_alternative']:
     need(q.get(f) is not None and q.get(f)!='','Missing consequential receiving '+f+': '+s+'>'+t)
    need(q['id']==z['receiving_id'],'Wrong exact receiving dossier')
    cell=z['active_cell'];need(len(cell['contract_ids'])==1,'New receiving must bind its exact current contract')
    contract=contracts[cell['contract_ids'][0]]
    expected={'source_bindings':{s:q['actual_source_product']},'target_bindings':{t:q['receiving_operation']},
     'carrier':q['carrier'],'map':q['interpretation_map'],'actual_receiving_output':q['receiver_output'],
     'consequence':q['changed_consequence'],'guard':q['independent_premises'],'evidence_ceiling':q['evidence_ceiling'],
     'cheaper_adequate_alternative':q['sufficient_cheap_alternative'],'resource_consequences':q['resource_consequences']}
    for field,value in expected.items():need(contract.get(field)==value,'Active contract differs from actual receiving '+field+': '+s+'>'+t)
   else:
    need(z['scientific_decision_basis']=='PRESERVED_MATERIAL_SCIENCE','Unknown positive scientific basis')
    need(bool(z.get('preserved_contract_ids')),'Preserved positive lacks exact scientific contract')
  else:
   need(z['scientific_decision_basis']=='EXPLICIT_SCIENTIFIC_BOUNDARY','Unresolved result cannot come from dictionary absence')
   need(bool(z.get('scientific_stopping_ground')),'Missing explicit scientific stopping ground')
   need(bool(z.get('audit_membership')),'Unresolved result lacks inspected causal membership')
   ref=z['audit_membership'];member=pointer(audit,ref['json_pointer'])
   need(member['source']==s and member['target']==t,'Wrong inspected class member')
   need(bool(member.get('acknowledged_available_product')) and bool(member.get('actual_role_boundary')),'Class member lacks actual product/role premises')
   block=blocks[z['active_cell']['block_id']]
   current=[m for m in block.get('direction_argument',{}).get('members',[]) if m.get('source')==s and m.get('target')==t]
   need(len(current)==1 and current[0]==z,'Active unresolved block differs from its explicit scientific decision: '+s+'>'+t)
  block=blocks[z['active_cell']['block_id']]
  need(block['status']==z['status'],'Active block status differs from receiving decision')
  need({'source':s,'target':t} in block['member_pairs'],'Active block lost its actual directional member')
  checks+=1
 # Reproduce the two directional cells of every A1/A2 pair solely from explicit
 # scientific decisions. Current global cells are a comparison, never a default.
 out=[]
 for pid in r['pair_order']:
  s,t=pid.split('|');need((s,t) in by and (t,s) in by,'Missing one separately assessed direction')
  out.append({'id':pid,'left':s,'right':t,'forward':copy.deepcopy(by[(s,t)]['active_cell']),'reverse':copy.deepcopy(by[(t,s)]['active_cell'])})
 need(len(out)==len(a)*len(b) and len({x['id'] for x in out})==len(out),'Wrong explicit pair order')
 global_pairs={x['id']:x for x in read(core/'data/PAIR-ACCOUNTING.json')['pairs']}
 local=read(core/'studies/information_models/pair-accounting.json');need(out==local,'Current branch differs from explicit scientific decisions')
 for x in out:
  for o in ['forward','reverse']:need(x[o]==global_pairs[x['id']][o],'Current global cell differs: '+x['id']+' '+o)
 for x in r['directions']:need(x['status']==x['active_cell']['status'],'Scientific decision and cell disagree')
 hist=r['historical_causal_blocks'];need(len(hist)==504,'Historical cause blocks lost')
 members=[m['direction'] for h in hist for m in h['members']];need(len(members)==3533 and len(set(members))==3533,'Historical cause member coverage lost')
 need(all(m in {s+'>'+t for s,t in by} for m in members),'Unknown historical member')
 return {'status':'EXPLICIT_SCIENTIFIC_REGISTER_CONSISTENT','decisions_checked':checks,'pairs_reproduced':len(out),
  'statuses':dict(Counter(x['status'] for x in r['directions'])),'historical_causal_blocks':len(hist),'historical_causal_members':len(members),
  'source_bindings_checked':len(r['scientific_input_bindings']) if check_sources else 0,
  'scientific_acceptance':False,'limit':'Explicit scientific decisions and source bindings are consistent; their scientific adequacy remains independently assessable.'},out

def discriminators(core):
 r=read(core/'corrections/v3/CAUSAL-RECEIVING-REGISTER.json');d=read(core/'corrections/v3/FINAL-DIRECTIONAL-RECEIVING.json');reports=[]
 def reject(name,rr,dd):
  try:validate(core,rr,dd,check_sources=False)
  except ValueError as e:reports.append({'name':name,'result':'REJECTED_WITHOUT_RECLASSIFICATION','reason':str(e)});return
  raise AssertionError('A defective causal state was accepted: '+name)
 rr=copy.deepcopy(r);rr['directions'].pop();reject('Missing complete-register decision does not become U',rr,d)
 current=next(x for x in r['directions'] if x['scientific_decision_basis']=='ACTUAL_NATIVE_RECEIVING')
 dd=copy.deepcopy(d);dd['directions']=[x for x in dd['directions'] if (x['source'],x['target'])!=(current['source'],current['target'])]
 reject('Missing positive dossier does not become U',r,dd)
 rr=copy.deepcopy(r);next(x for x in rr['directions'] if x['status']=='examined_unresolved')['scientific_stopping_ground']=None;reject('Unresolved record needs an actual scientific boundary',rr,d)
 rr=copy.deepcopy(r);rr['canonical_science_sha256']='0'*64;reject('Changed native science cannot reuse stale decisions',rr,d)
 return reports

def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--core',type=Path,default=Path(__file__).resolve().parents[1]);a.add_argument('--output',type=Path);a.add_argument('--output-dir',type=Path);a.add_argument('--discriminators',action='store_true');p=a.parse_args();core=p.core.resolve();r,pairs=validate(core)
 if p.discriminators:r['causal_error_discriminators']=discriminators(core)
 if p.output_dir:
  p.output_dir.mkdir(parents=True,exist_ok=True);(p.output_dir/'pair-accounting.json').write_text(json.dumps(pairs,ensure_ascii=False,indent=2)+'\n');(p.output_dir/'CURRENT-GENERATOR-REPLAY.json').write_text(json.dumps(r,indent=2)+'\n')
 if p.output:p.output.parent.mkdir(parents=True,exist_ok=True);p.output.write_text(json.dumps(r,indent=2)+'\n')
 print(json.dumps(r,indent=2))
if __name__=='__main__':main()
