#!/usr/bin/env python3
"""Check actual active receiving/intake routes without judging scientific truth."""
import argparse,hashlib,json,re
from pathlib import Path
def read(p):return json.loads(p.read_text())
def need(x,msg):
 if not x:raise ValueError(msg)
def result_refs(x):
 if isinstance(x,dict):
  for value in x.values():yield from result_refs(value)
 elif isinstance(x,list):
  for value in x:yield from result_refs(value)
 elif isinstance(x,str) and re.fullmatch(r'[^\s#]+\.json#/[^\s]*',x):yield x
def main():
 a=argparse.ArgumentParser();a.add_argument('--core',type=Path,default=Path(__file__).resolve().parents[1]);a.add_argument('--output',type=Path);p=a.parse_args();c=p.core.resolve();cache={};checked=set()
 def refcheck(ref):
  need(isinstance(ref,str),'Reference must be text')
  f,_,ptr=ref.partition('#');path=c/f;need(path.is_file(),'Missing current scientific route: '+ref)
  if ptr.startswith('/'):
   if f not in cache:cache[f]=read(path)
   x=cache[f]
   for k in ptr.strip('/').split('/') if ptr.strip('/') else []:x=x[int(k)] if isinstance(x,list) else x[k.replace('~1','/').replace('~0','~')]
  checked.add(ref)
 f=read(c/'corrections/v3/FINAL-DIRECTIONAL-RECEIVING.json');r=read(c/'corrections/v3/CAUSAL-RECEIVING-REGISTER.json');ds={(x['source'],x['target']):x for x in f['directions']};rr={(x['source'],x['target']):x for x in r['directions']}
 for x in f['directions']:
  refcheck(x['primary_assessment'])
  for z in x['additional_assessments']:refcheck(z)
  refcheck(x['opposite_assessment']['complete_current_record'])
  need(x['opposite_assessment']['status']==rr[(x['target'],x['source'])]['status'],'Opposite status disagrees with own complete decision')
  if x['result_pointer']:
   need(x['result_pointer'].startswith('corrections/'),'Canonical result pointer still has a lane-local location: '+x['id']);refcheck(x['result_pointer'])
  for z in result_refs(x['receiver_output']):
   need(z.startswith('corrections/'),'Nested current result still has a lane-local location: '+x['id']);refcheck(z)
  for z in x.get('receiving_result_refs',[]):refcheck(z)
 for x in r['directions']:
  refcheck(x['source_product_ref']);refcheck(x['opposite_record']);refcheck(x['audit_membership']['path']+'#'+x['audit_membership']['json_pointer'])
 checkpoints=read(c/'corrections/v3/AUTHOR-CHECKPOINT-ROUTES.json')['routes']
 for x in checkpoints:
  refcheck(x['exact_delivered_copy']);refcheck(x['current_integrated_dossier'])
  need(hashlib.sha256((c/x['exact_delivered_copy']).read_bytes()).hexdigest()==x['consumed_sha256'],'Exact original author checkpoint digest mismatch: '+x['author_origin'])
 intake=read(c/'data/NEUTRAL-INTAKE.json');by={x['scientific_claim']:x for x in intake['base_and_internal_opportunities']};supp=read(c/'corrections/qf01/directional-deltas.json')['existing_material_supplements'];endpoints=[]
 for i,s in enumerate(supp):
  expected='corrections/qf01/directional-deltas.json#/existing_material_supplements/'+str(i)
  for endpoint in [s['source'],s['target']]:
   rows=by[endpoint]['focused_correction_trace']['affected_receivings'];match=[x for x in rows if x.get('supplement_id')==s['id']]
   need(len(match)==1 and match[0]['evidence']==expected,'Missing/wrong supplement endpoint: '+s['id']+' '+endpoint);refcheck(expected);endpoints.append((s['id'],endpoint))
 for endpoint in ['A2:MDE-01','A2:ONT-03']:
  need(by[endpoint]['focused_correction_trace']['status']=='AFFECTED_LINKS_UPDATED','Overbroad navigation label remains: '+endpoint)
 for x in intake['base_and_internal_opportunities']:
  z=x['final_scientific_continuation'];refcheck(z['complete_parent_route'])
  for y in z['affected_receivings']:
   refcheck(y['evidence']);q=ds[tuple(y['direction'].split('>'))];need(q['new_status']==y['status'],'Stale operative receiving status')
 for x in intake['S_opportunities']:
  z=x['final_scientific_continuation'];refcheck(z['complete_scientific_route']);refcheck(z['actual_receiving_evidence']);need(z['native_implementation_authorized'] is False,'Unexpected native release')
 need(len(by)==128 and len(intake['S_opportunities'])==16 and len(endpoints)==18,'Wrong complete intake/navigation population')
 result={'status':'ACTIVE_RECEIVING_AND_INTAKE_ROUTES_PASS','current_references_checked':len(checked),'assessed_final_directions':len(ds),'complete_causal_decisions':len(rr),
  'inherited_intake_records':len(by),'S_opportunities':len(intake['S_opportunities']),'accepted_supplement_endpoint_links':len(endpoints),
  'MDE01_ONT03_navigation_corrected':True,'all_opposite_statuses_agree_with_separate_current_record':True,'exact_author_checkpoint_routes':len(checkpoints),'scientific_acceptance':False}
 if p.output:p.output.parent.mkdir(parents=True,exist_ok=True);p.output.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
