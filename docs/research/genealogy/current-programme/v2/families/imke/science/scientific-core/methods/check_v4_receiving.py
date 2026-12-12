#!/usr/bin/env python3
"""Check the one v4 receiving encoding and its active routes, without experiments.

This is preparation/custody evidence. It does not qualify scientific reasoning
or run the accepted v3 finite instruments or any constituent investigation.
"""
import argparse,copy,hashlib,json,subprocess,sys
from collections import Counter
from pathlib import Path
import receiving_registry

DIR='A2:GTS-03>A1:DB-05';S,T=DIR.split('>')
REG='corrections/v3/CAUSAL-RECEIVING-REGISTER.json'
FINAL='corrections/v3/FINAL-DIRECTIONAL-RECEIVING.json'
GAP='corrections/v3/residual_audit/GAP-CLASS-AUDIT.json'
NEG='corrections/v3/residual_audit/REVIEWED-NEGATIVE-MEMBERS.json'
CUR='corrections/v3/currentness/receiving-results.json'
EXT='corrections/v3/currentness_extension/RESULTS.json'
EXPECTED_RESULT='a319910470c1560b9aa86f371abfb6fc3566f1b97edb6cdc5f105c019215e329'
BASE_MANIFEST='1d8f5c7d87efd85a3a3f5127c949309746ccef334e755d4a42e25ea1a7df5627'
ALLOWED_CHANGED={
 'S-SCIENTIFIC-SYNTHESIS.md','FOCUSED-CONTINUATION-HANDBACK.md','SCI-DOC-OPERATIVE.md','PLANNER-B1-B3-INTAKE.md','CURRENT-SCIENTIFIC-INDEX.json',
 'data/DIRECTIONAL-CONTRACTS.json','data/RELATION-BLOCKS.json','data/PAIR-ACCOUNTING.json','data/NEUTRAL-INTAKE.json','data/INPUT-LOCK.json','data/SOURCE-DEPENDENCE.json',
 'data/S-CANDIDATES.json','data/CONFIGURATIONS.json','data/SEMANTIC-BRIDGE.json','data/INQUIRY-COVERAGE.json','data/DOCUMENTATION-DISPOSITIONS.json',
 REG,FINAL,GAP,NEG,'corrections/v3/residual_audit/REVIEWED-GAP-CLASSES.json','corrections/v3/SOURCE-PRODUCT-INDEX.json','corrections/qf01/causal-screening.json',
 'studies/information_models/blocks.json','studies/information_models/contracts.json','studies/information_models/pair-accounting.json','studies/information_models/accounting-summary.json',
 'methods/receive_inputs.py','receiving/PUBLIC-SCRIPT-SUPPORT-v3.json'
}
def read(p):return json.loads(p.read_text())
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def sem(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def no_locator(x):
 y=copy.deepcopy(x);y.pop('audit_membership',None);return y
def no_negative_receipt(x):
 y=copy.deepcopy(x);y.pop('explicit_review_receipt',None);return y
def pointer(obj,p):
 for k in p.strip('/').split('/') if p.strip('/') else []:obj=obj[int(k)] if isinstance(obj,list) else obj[k.replace('~1','/').replace('~0','~')]
 return obj
def check(core,baseline=None):
 c=Path(core);checks=[]
 def ok(name,value,**detail):need(value,name);checks.append(dict(check=name,status='PASS',**detail))
 e=read(c/'corrections/v4/RECEIVING-EVIDENCE.json');d=e['directions'][0]
 ba=read(c/'corrections/v4/BEFORE-AFTER.json');r=read(c/REG);f=read(c/FINAL)
 q=read(c/CUR)['directions'][S];out=d['receiver_output']
 ok('One specified source/receiver; existing result identity',len(e['directions'])==1 and (d['source'],d['target'])==(S,T) and sha(c/CUR)==EXPECTED_RESULT)
 ok('Unchanged source and extension result bindings',all(sha(c/x['path'])==x['sha256'] for x in [ba['source_result'],ba['extension_result']]))
 ok('Existing interpreted nonempty family and no selected branch',q['receiving_kind']=='PARTIAL_CURRENT_STATE_FAMILY' and q['received_current_state_family']==['GY','GZ'] and q['chosen_branch'] is None and out['family']==['GY','GZ'] and out['entity']=='m' and out['chosen_branch'] is None)
 for name in ['HostX','HostY']:
  vals=q['post_'+name+'_values'];a=out['queries'][name]
  expected={'values':vals,'certain_true':all(vals.values()),'possible_true':any(vals.values()),'certain_false':all(not v for v in vals.values()),'possible_false':any(not v for v in vals.values()),'status':q['current_'+name]}
  ok(name+' received quantifiers and epistemic status',all(a[k]==v for k,v in expected.items()),status_received=a['status'])
 ok('HostY is neither certainly true nor certainly false',out['queries']['HostY']['certain_true'] is False and out['queries']['HostY']['certain_false'] is False and out['queries']['HostY']['possible_true'] is True and out['queries']['HostY']['possible_false'] is True)
 ext=read(c/EXT)['incoming_operations'][S+'>A1:CI-03']
 ok('Same entity/question and existing retained UNKNOWN operation',ext['decisions'][1]['entity']=='m' and ext['decisions'][1]['question']=='HostY' and ext['decisions'][1]['current_scope']==['GY','GZ'] and ext['decisions'][1]['decision']=='PRESERVE_CURRENT_UNKNOWN; DO_NOT_SELECT_A_BRANCH')
 ok('Source endpoints distinct from independent S interpretation',d['actual_source_product']['source_owned_value']['endpoints']==['GY','GZ'] and d['interpretation_map']['independent_S_interpretation']=='PARTIAL_CURRENT_STATE_FAMILY' and len(d['independent_premises'])==5)
 ok('Canonical dossier and active register identify same operation',f['directions'][873]==d and r['directions'][3086]['receiving_id']==d['id'] and r['directions'][3086]['active_cell']==d['active_cell'] and 'scientific_stopping_ground' not in r['directions'][3086])
 ok('Independently unresolved reverse exactly preserved',r['directions'][947]['direction']==T+'>'+S and r['directions'][947]['status']=='examined_unresolved' and sem(r['directions'][947])==ba['independent_reverse']['record_semantic_sha256'])
 g=read(c/GAP);n=read(c/NEG);cl=g['classes'][20]
 current={m['direction']:m for m in cl['remaining_members']};expected=ba['preserved_seventeen_neighboring_boundaries']
 ok('Other seventeen incoming DB05 scientific boundaries preserved',len(current)==17 and set(current)=={x['direction'] for x in expected} and all(sem(no_negative_receipt(current[x['direction']]))==x['scientific_record_sha256'] for x in expected))
 ok('Only the false negative member is retired',len(n['members'])==n['membership_count']==2913 and all(x['direction']!=DIR for x in n['members']) and n['v4_explicit_supersession']['review_id']=='V3A-U0503')
 ok('Class positive route and reviewed mirror agree',cl['positive_controls'][-1]['direction']==DIR and cl['positive_controls'][-1]['disposition']=='material' and cl['counts']=={'members':46,'material':29,'unresolved':17,'pending':0} and (c/GAP).read_bytes()==(c/'corrections/v3/residual_audit/REVIEWED-GAP-CLASSES.json').read_bytes())
 result,pairs=receiving_registry.validate(c)
 ok('Unchanged explicit consumer agrees with current register',result['decisions_checked']==3864 and result['statuses']=={'material':951,'examined_unresolved':2913},register_result=result)
 gp=read(c/'data/PAIR-ACCOUNTING.json');ok('Global count consequences',gp['counts']==ba['after_counts'] and gp['counts']['statuses']=={'material':4542,'examined_unresolved':6201,'bounded_no_material':161})
 h=next(x for x in r['historical_causal_blocks'] if x['historical_block_id']=='S12-U-DB-05-GTS-R')
 ok('Historical/current block accounting distinguishes one newly received member',h['current_statuses']=={'examined_unresolved':6,'material':1} and next(m for m in h['members'] if m['direction']==DIR)['v3_status']=='examined_unresolved' and next(m for m in h['members'] if m['direction']==DIR)['v4_status']=='material')
 intake=read(c/'data/NEUTRAL-INTAKE.json');ends=[]
 for x in intake['base_and_internal_opportunities']:
  if x['scientific_claim'] in [S,T]:
   matches=[v for v in x['final_scientific_continuation']['affected_receivings'] if v['direction']==DIR]
   ok('Operative endpoint '+x['scientific_claim'],len(matches)==1 and matches[0]['receiving_id']==d['id'] and matches[0]['evidence']==FINAL+'#/directions/873');ends.append(x['scientific_claim'])
 ok('Full intake and current readiness retained',len(intake['base_and_internal_opportunities'])==128 and len(intake['S_opportunities'])==16 and len(ends)==2 and all('V4' in x['current_qualification'] for x in intake['S_opportunities']))
 ok('New genealogy route does not create duplicate evidence',read(c/'corrections/v3/SOURCE-PRODUCT-INDEX.json')['sources'][69]['actual_v4_receiving_records'][0]['receiving_id']==d['id'] and read(c/'data/SOURCE-DEPENDENCE.json')['final_receiving_genealogy']['v4_receiving']=='corrections/v4/RECEIVING-EVIDENCE.json#/directions/0')
 prop=read(c/'corrections/v4/PROPAGATION-RECEIPT.json')
 for x in prop['direct_scientific_and_guide_changes']:
  if 'after_semantic_sha256' in x:ok('Affected propagation '+x['path']+'#'+x['json_pointer'],sem(pointer(read(c/x['path']),x['json_pointer']))==x['after_semantic_sha256'])
 entry=read(c/'receiving/PUBLIC-SCRIPT-SUPPORT-v3.json')['private_custody_only'][1]
 ok('Authorized private guide path',entry['path']=='verification/preservation/check_preservation.py' and entry['path_base']=='PRIVATE_AUTHOR_PACKAGE_ROOT')
 # An absent new positive cannot be silently converted to U. This tests the
 # unchanged actual consumer, using only a disposable in-memory copy.
 bad=copy.deepcopy(f);bad['directions'].pop()
 rejected=False
 try:receiving_registry.validate(c,dossiers=bad,check_sources=False)
 except ValueError as error:rejected='Missing positive receiving dossier' in str(error)
 ok('Missing new dossier rejects without reclassification',rejected)
 preserved=None
 if baseline:
  b=Path(baseline);b=b/'scientific-core' if (b/'scientific-core').is_dir() else b
  ok('Exact v3 baseline',sha(b/'SCIENCE-MANIFEST.json')==BASE_MANIFEST)
  bm=read(b/'SCIENCE-MANIFEST.json');unchanged=[];changed=[]
  for x in bm['files']:
   p=c/x['path'];ok('Predecessor payload retained '+x['path'],p.is_file())
   if sha(p)==x['sha256']:unchanged.append(x['path'])
   else:changed.append(x['path']);need(x['path'] in ALLOWED_CHANGED,'Uncommissioned changed predecessor payload: '+x['path'])
  oldfinal=read(b/FINAL);ok('All873 accepted v3 dossiers and fourteen local noncredits unchanged',f['directions'][:873]==oldfinal['directions'])
  oldcontracts=read(b/'data/DIRECTIONAL-CONTRACTS.json')['contracts'];newcontracts=read(c/'data/DIRECTIONAL-CONTRACTS.json')['contracts'];ok('All4058 original contracts unchanged',newcontracts[:-1]==oldcontracts and newcontracts[-1]['id']=='V4-K0001')
  op=read(b/'data/PAIR-ACCOUNTING.json')['pairs'];np=gp['pairs'];diff=[(i,o) for i,p in enumerate(op) for o in ['forward','reverse'] if p[o]!=np[i][o]];ok('Exactly one directional classification change',diff==[(1747,'reverse')],changed_cells=diff)
  oldr=read(b/REG)['directions'];ok('Other3863 scientific decisions unchanged apart from necessary member locators',all(no_locator(x)==no_locator(r['directions'][i]) for i,x in enumerate(oldr) if i!=3086))
  oldn=read(b/NEG)['members'];ok('All other2913 literal negative rows unchanged',n['members']==[x for x in oldn if x['direction']!=DIR])
  oldin=read(b/'data/NEUTRAL-INTAKE.json')
  for i,x in enumerate(oldin['base_and_internal_opportunities']):
   y=intake['base_and_internal_opportunities'][i]
   for k,v in x.items():
    if k!='final_scientific_continuation':need(y[k]==v,'Inherited native operative field changed '+x['id']+' '+k)
  ok('All128 original operative fields preserved',True)
  # Direct scientific bodies stay exact except the named affected continuation
  # text. Do not excuse changed parents, proofs, alternatives or dispositions.
  for path,key in [('data/S-CANDIDATES.json','candidates'),('data/CONFIGURATIONS.json','configurations'),('data/SEMANTIC-BRIDGE.json','bridges'),('data/INQUIRY-COVERAGE.json','inquiries'),('data/DOCUMENTATION-DISPOSITIONS.json','dispositions')]:
   aa=read(b/path)[key];bb=read(c/path)[key];need(len(aa)==len(bb),'Changed protected population '+path)
   for i,x in enumerate(aa):
    for k,v in x.items():
     if k!='final_scientific_continuation':need(bb[i][k]==v,'Protected original scientific field changed '+path+' '+str(i)+' '+k)
  ok('Original candidate/configuration/bridge/inquiry/DOC scientific fields preserved',True)
  preserved={'status':'EXACT_V3_PAYLOAD_AND_SCOPED_FIELD_PRESERVATION','predecessor_payloads':len(bm['files']),'unchanged_files':unchanged,'changed_files':changed,'allowlist_size':len(ALLOWED_CHANGED),'old_dossiers_preserved':873,'old_contracts_preserved':4058,'other_directional_cells_unchanged':10903,'experiments_executed':0}
 return {'schema':'IMKE-S-v4-focused-receiving-check','status':'FOCUSED_RECEIVING_BINDING_AND_CONSISTENCY_PASS','subject':'IMKE-S-AUTHOR-20261207-v4','checks':checks,'check_count':len(checks),'baseline_preservation':preserved,'source_result_sha256':sha(c/CUR),'new_scientific_experiments':0,'broader_population_reassessment':False,'scientific_acceptance':False,'limit':'Checks exact received values, their quantifier encoding, active links and preservation. Same two existing independent functions retain terminal scientific acceptance.'}

def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--core',type=Path,default=Path(__file__).resolve().parents[1]);a.add_argument('--baseline',type=Path);a.add_argument('--output',type=Path);p=a.parse_args();r=check(p.core.resolve(),p.baseline)
 if p.output:p.output.parent.mkdir(parents=True,exist_ok=True);p.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'status':r['status'],'checks':r['check_count'],'baseline_preservation':r['baseline_preservation']['status'] if r['baseline_preservation'] else 'Not requested; existing result and before/after bindings checked','new_experiments':0,'scientific_acceptance':False},indent=2))
if __name__=='__main__':main()
