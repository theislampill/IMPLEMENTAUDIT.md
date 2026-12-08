#!/usr/bin/env python3
"""Validate recovery/identity/coverage invariants, not scientific correctness.

Python3 standard library; no network or third-party package. Run on a delivered
extraction: python validate_packet.py --root . --self-test
The root must contain research/ and SCIENCE-MANIFEST.json. Corruption controls
use disposable filesystem copies; the selected root is never mutated.
"""
from pathlib import Path, PurePosixPath
from collections import Counter
import argparse, copy, csv, hashlib, json, re, shutil, tempfile
from urllib.parse import urlparse

STATUSES={'MATERIAL_RELATION','NO_MATERIAL_RELATION_WITHIN_DECLARED_SCOPE','UNRESOLVED_AFTER_EXAMINATION','NOT_YET_EXAMINED'}
DISCIPLINES={'Database Systems','Information Retrieval','Archival Science'}
EVALUATION_STATES={'PASS','FAIL','UNKNOWN','INAPPLICABLE','NOT_EVALUATED'}
CSV_FIELDS=['source_id','target_id','status','block_id','record_path']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def local_path(root,path):
 rp=PurePosixPath(path)
 if rp.is_absolute() or '..' in rp.parts:raise ValueError('unsafe local reference '+path)
 resolved=(root/path).resolve()
 if resolved!=root.resolve() and root.resolve() not in resolved.parents:raise ValueError('local reference escapes root '+path)
 return root/path
def get(root,path):return json.loads(local_path(root,path).read_text())
def write(root,path,obj):(root/path).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def items(x,key):return x[key] if isinstance(x,dict) else x
def status_domain(value):
 """Parse an actual declared domain, not incidental words elsewhere in a record."""
 if isinstance(value,str):return re.split(r'\s*[|/]\s*',value.strip())
 if isinstance(value,list) and all(isinstance(x,str) for x in value):return value
 return []
def predicate_schema(pred,carrier,require):
 """The four authored schemas encode their evaluation vocabulary differently."""
 pid=pred['id']
 def text_present(value):return isinstance(value,str) and bool(value.strip())
 def domain(value):
  parsed=status_domain(value)
  require(len(parsed)==len(set(parsed)) and set(parsed)==EVALUATION_STATES,'predicate evaluation domain mismatch '+pid)
 if pid.startswith('PRED-DB-'):
  domain(pred.get('output_type'))
  for state in EVALUATION_STATES:
   field=state.lower()+'_condition'
   require(text_present(pred.get(field)),'predicate missing status condition '+pid+':'+field)
  if 'named_components' in pred:
   components=pred['named_components']
   require(isinstance(components,dict) and bool(components),'predicate component definitions missing '+pid)
   require(pred.get('primary_result_component') in components,'predicate primary component missing '+pid)
  return 'DB_NAMED_CONDITIONS'
 if pid.startswith('PRED-IR-'):
  outcomes=pred.get('outcomes')
  require(isinstance(outcomes,dict) and set(outcomes)==EVALUATION_STATES,'predicate outcome mapping mismatch '+pid)
  if isinstance(outcomes,dict):
   require(all(text_present(v) for v in outcomes.values()),'predicate outcome definition missing '+pid)
  return 'IR_OUTCOME_MAPPING'
 if pid.startswith('PRED-AR-'):
  domain(pred.get('evaluation_domain'))
  vocabulary=carrier.get('evaluation_vocabulary',{}) if isinstance(carrier,dict) else {}
  require(isinstance(vocabulary,dict) and set(vocabulary)==EVALUATION_STATES,'predicate shared evaluation vocabulary mismatch '+pid)
  if isinstance(vocabulary,dict):
   require(all(text_present(v) for v in vocabulary.values()),'predicate shared status definition missing '+pid)
  require(text_present(pred.get('criterion')),'predicate criterion missing '+pid)
  return 'AR_SHARED_VOCABULARY'
 if pid.startswith('PRED-CI-'):
  domain(pred.get('evaluation_domain'))
  components=pred.get('evaluation_components')
  require(isinstance(components,dict) and bool(components),'predicate component definitions missing '+pid)
  if isinstance(components,dict):
   require(all(text_present(k) and text_present(v) for k,v in components.items()),'predicate component definition empty '+pid)
  require(text_present(pred.get('criterion')),'predicate criterion missing '+pid)
  return 'CI_COMPONENT_OUTCOMES'
 require(False,'unrecognized predicate status schema '+pid)
 return 'UNRECOGNIZED'
def validate(root,hashes=True):
 errors=[]
 def require(ok,message):
  if not ok:errors.append(message)
 try:
  ip='research/integration/'
  claims=get(root,ip+'CANONICAL-CLAIMS.json')['claims'];ids=[x['id'] for x in claims];idset=set(ids);claimmap={x['id']:x for x in claims}
  require(len(ids)==len(idset),'duplicate canonical identity')
  original=[]
  for file,key in [('research/database/properties.json','properties'),('research/retrieval/properties.json',None),('research/archives/PROPERTY-REGISTER.json','properties'),(ip+'COMPOSITE-CLAIMS.json','properties')]:
   raw=get(root,file);raw=raw[key] if key else raw
   for r in raw:
    original.append(r['id']);indexed=claimmap.get(r['id'],{})
    require(all(indexed.get(k)==v for k,v in r.items()),'canonical index differs from authored record '+r['id'])
  require(len(original)==len(set(original)) and set(original)==idset,'authored/canonical population mismatch')
  for c in claims:
   require(bool(c['disciplines']) and set(c['disciplines'])<=DISCIPLINES,'invalid membership '+c['id'])
   for field in ['evolved_statement','bearer','inputs','outputs','consumer','applicability','cheap_alternative','source_ids','attribute_ids','predicate_ids','profile_ids']:
    require(bool(c.get(field)),'missing claim semantics '+c['id']+':'+field)
  sources=get(root,ip+'SOURCE-INDEX.json')['sources'];sid=[s['id'] for s in sources];sids=set(sid)
  require(len(sid)==len(sids),'duplicate source identity')
  for s in sources:
   require(bool(s.get('title')) and bool(s.get('access_status')) and 'inspected_sections' in s,'source access scope missing '+s['id'])
   require(urlparse(s.get('url','')).scheme in ('https','http'),'source URL syntax '+s['id'])
  semantic_carrier=get(root,ip+'SEMANTICS-INDEX.json')
  semantic_kinds={'attributes','predicates','profiles'}
  require(semantic_kinds<=set(semantic_carrier),'missing semantic-index collection')
  require(set(semantic_carrier)<=semantic_kinds|{'public_evidence_boundary'},'unrecognized semantic-index collection')
  sem={k:semantic_carrier[k] for k in ['attributes','predicates','profiles']}
  sets={k:{x['id'] for x in v} for k,v in sem.items()}
  for k in sets:require(len(sets[k])==len(sem[k]),'duplicate '+k+' identity')
  sourcemap={s['id']:s for s in sources}
  semanticmap={r['id']:r for rows in sem.values() for r in rows}
  refsets={'source_ids':sids,'target_ids':idset,'attribute_ids':sets['attributes'],'input_attribute_ids':sets['attributes'],'required_attributes':sets['attributes'],'source_ports':sets['attributes'],'target_ports':sets['attributes'],'predicate_ids':sets['predicates'],'target_predicates':sets['predicates'],'profile_ids':sets['profiles'],'property_ids':idset,'supporting_property_ids':idset,'parent_property_ids':idset,'dependency_property_ids':idset}
  def refs(x,where,relation=False):
   if isinstance(x,dict):
    for k,v in x.items():
     location=where+'.'+k
     if k in refsets:
      allowed=idset if relation and k=='source_ids' else refsets[k]
      valid=isinstance(v,list) and all(isinstance(a,str) for a in v)
      require(valid,'invalid reference list '+location)
      if valid:require(set(v)<=allowed,f'dangling {k} in {where}: {set(v)-allowed}')
     if k=='property_id' or (relation and k in {'source_id','target_id'}):
      require(isinstance(v,str) and v in idset,'dangling exact '+k+' in '+where+': '+str(v))
     if k=='evidence_refs' and relation:
      require(isinstance(v,list),'invalid evidence references '+where)
      if isinstance(v,list):
       for ref in v:
        require(isinstance(ref,str),'invalid evidence reference '+where)
        if not isinstance(ref,str):continue
        if '#' in ref:
         path,fragment=ref.rsplit('#',1);record=claimmap.get(fragment,sourcemap.get(fragment,semanticmap.get(fragment)))
         carrier=local_path(root,path)
         require(carrier.is_file(),'evidence reference carrier missing '+ref)
         if record is not None:
          require(record.get('record_path')==path,'evidence reference/carrier mismatch '+where+': '+ref)
         elif path.endswith('.md') and carrier.is_file():
          findings=set(re.findall(r'^#{1,6}\s+(D\d+-F\d+)\b',carrier.read_text(),re.M))
          require(fragment in findings,'diagnostic finding reference missing '+where+': '+ref)
         else:require(False,'evidence reference/carrier mismatch '+where+': '+ref)
        else:require(ref in idset|sids|set(semanticmap),'dangling evidence reference '+where+': '+ref)
     refs(v,location,relation)
   elif isinstance(x,list):
    for i,v in enumerate(x):refs(v,where+'['+str(i)+']',relation)
  for c in claims:refs(c,c['id'])
  refs(sem,'semantic records')
  predicate_schemas=Counter()
  for pred in sem['predicates']:
   predicate_schemas[predicate_schema(pred,get(root,pred['record_path']),require)]+=1
  # Check actual source/semantic indexes against their independent authored carriers.
  for s in sources:
   d=get(root,s['record_path']);xs=items(d,'sources');r=next((x for x in xs if x['id']==s['id']),None)
   require(r is not None and all(s.get(k)==v for k,v in r.items()),'source index/carrier mismatch '+s['id'])
  for kind,rows in sem.items():
   for r in rows:
    d=get(root,r['record_path']);xs=d if isinstance(d,list) else d[kind];v=next((x for x in xs if x['id']==r['id']),None)
    require(v is not None and all(r.get(k)==x for k,x in v.items()),'semantic index/carrier mismatch '+r['id'])
  history=get(root,ip+'CANDIDATE-INDEX.json');hs=history['candidate_history'];hids=[h['id'] for h in hs]
  require(len(hids)==len(set(hids)),'duplicate candidate history identity')
  mapped=set()
  for h in hs:
   require(bool(h['canonical_ids']) and set(h['canonical_ids'])<=idset,'lost candidate boundary/mapping '+h['id']);mapped.update(h['canonical_ids'])
   require(h.get('material_content_retained') is True and h.get('exclusion') is None,'unexplained candidate exclusion '+h['id'])
   d=get(root,h['record_path']);xs=d if isinstance(d,list) else d['candidate_history'];old=next((x for x in xs if x['id']==h['id']),None)
   require(old is not None,'candidate index/carrier identity mismatch '+h['id'])
   if old:
    cm=old.get('canonical_ids',old.get('canonical_claim_ids',[old['representative_id']] if 'representative_id' in old else []))
    require(cm==h['canonical_ids'],'candidate map/carrier mismatch '+h['id'])
  require(mapped==idset,'canonical claims missing history coverage')
  blocks=get(root,ip+'PAIR-BLOCKS.json')['blocks'];bids=[b['id'] for b in blocks];require(len(bids)==len(set(bids)),'duplicate relation block')
  expanded={};expected={(a['id'],b['id']) for a in claims for b in claims if a['id']!=b['id'] and any(x!=y for x in a['disciplines'] for y in b['disciplines'])}
  for b in blocks:
   require(b['status'] in STATUSES,'invalid relation status '+b['id'])
   require(bool(b['source_ids']) and bool(b['target_ids']),'empty block '+b['id'])
   for field in ['source_contribution','target_receiving_operation','activation','independent_premises','failure_or_boundary','rationale']:require(bool(b.get(field)),'missing relation semantics '+b['id']+':'+field)
   refs(b,b['id'],relation=True)
   require(len(b['source_ids'])==len(set(b['source_ids'])) and len(b['target_ids'])==len(set(b['target_ids'])),'duplicate block endpoint '+b['id'])
   original_block=next((x for x in get(root,b['record_path'])['blocks'] if x['id']==b['id']),None)
   require(original_block is not None and all(b.get(k)==v for k,v in original_block.items()),'block index/carrier mismatch '+b['id'])
   members=b.get('member_specific_interfaces',[])
   specific={(x['source_id'],x['target_id']):x for x in members}
   require(len(specific)==len(members),'duplicate member-specific endpoint '+b['id'])
   if members:
    require(set(specific)=={(a,z) for a in b['source_ids'] for z in b['target_ids']},'member-specific endpoint population mismatch '+b['id'])
    for m in members:
     for port,endpoint in [('source_ports','source_id'),('target_ports','target_id')]:
      if port in m and m[endpoint] in claimmap:
       require(set(m[port])<=set(claimmap[m[endpoint]]['attribute_ids']),'member port outside exact '+endpoint+' '+b['id'])
     if 'target_predicates' in m and m['target_id'] in claimmap:
      require(set(m['target_predicates'])<=set(claimmap[m['target_id']]['predicate_ids']),'member predicate outside exact target '+b['id'])
   for a in b['source_ids']:
    for z in b['target_ids']:
     key=(a,z);require(key in expected,'ineligible/dangling directed pair '+str(key));require(key not in expanded,'duplicate directed pair '+str(key));expanded[key]={'block_id':b['id'],'status':b['status'],'record_path':b['record_path'],'specific_contract':specific.get(key,{}).get('contract')}
     if specific:require(key in specific and specific[key]['status']==b['status'],'missing/inconsistent member-specific contract '+str(key))
  require(set(expanded)==expected,'incomplete complete directed-pair population')
  ledger=get(root,ip+'PAIR-LEDGER.json');rows=ledger['records'];keys=[(x['source_id'],x['target_id']) for x in rows]
  require(len(keys)==len(set(keys)) and set(keys)==expected,'ledger pair population mismatch')
  for r in rows:
   refs(r,'ledger '+r['source_id']+' -> '+r['target_id'],relation=True)
   require(expanded.get((r['source_id'],r['target_id']))=={k:r[k] for k in ['block_id','status','record_path','specific_contract']},'ledger/block disagreement '+str((r['source_id'],r['target_id'])))
  # CSV is a human-readable projection, not a second population or authority.
  with local_path(root,ip+'PAIR-INDEX.csv').open(newline='') as handle:
   reader=csv.DictReader(handle);require(reader.fieldnames==CSV_FIELDS,'CSV field schema mismatch');csvrows=list(reader)
  csvkeys=[(x.get('source_id'),x.get('target_id')) for x in csvrows]
  require(len(csvkeys)==len(set(csvkeys)) and set(csvkeys)==expected,'CSV pair population mismatch')
  ledgermap={(x['source_id'],x['target_id']):x for x in rows}
  for row in csvrows:
   key=(row.get('source_id'),row.get('target_id'));entry=ledgermap.get(key)
   require(entry is not None and row=={k:entry[k] for k in CSV_FIELDS},'CSV ledger disagreement '+str(key))
  counts=Counter(x['status'] for x in rows);summary=get(root,ip+'POPULATION-SUMMARY.json')
  require(summary==ledger['summary'],'human/machine summary carrier disagreement')
  for k,v in [('canonical_claims',len(claims)),('candidate_history',len(hs)),('source_records',len(sources)),('attributes',len(sem['attributes'])),('predicates',len(sem['predicates'])),('profiles',len(sem['profiles'])),('eligible_unordered_pairs',len(expected)//2),('directed_pairs',len(expected)),('semantic_blocks',len(blocks))]:require(summary[k]==v,'population summary mismatch '+k)
  require(all(summary['status_counts'].get(s,0)==counts[s] for s in STATUSES),'status partition mismatch')
  require(counts['NOT_YET_EXAMINED']==0,'author completion with unexamined relations')
  for file in ['OPERATIVE-INTAKE.json','DOCUMENTATION-DISPOSITIONS.json','CONFIGURATIONS.json','NOVELTY-AND-FAILED-HYPOTHESES.json']:refs(get(root,ip+file),file)
  # Executed evidence must keep its measured component and classification.
  results=get(root,'research/probes/RESULTS.json');require(results['experiment_kind']=='AUTHOR_CONSTRUCTED_FINITE_DISCRIMINATORS','root probe promoted beyond constructed scope')
  require(results['inputs_sha256']==sha(root/'research/probes/inputs.json'),'root probe input identity mismatch')
  require('NOT_EVALUATED' in results['refresh_equivalence_scope']['support_identity'],'value-only oracle promoted to support equivalence')
  ir=get(root,'research/retrieval/probe-results.json');require(ir['status']=='EXECUTED_CONSTRUCTED_ANALYTICAL_PROBE','IR probe class overstated')
  inquiry=get(root,'research/continuation/inquiry/RESULTS.json')
  require(inquiry['evidence_kind']=='EXECUTED_EXACT_ANALYTICAL_CONSTRUCTION_NOT_EMPIRICAL','inquiry evidence promoted beyond analytical scope')
  require(inquiry['inputs_sha256']==sha(root/'research/continuation/inquiry/inputs.json'),'inquiry input identity mismatch')
  require(inquiry['script_sha256']==sha(root/'research/continuation/inquiry/run_inquiry.py'),'inquiry script identity mismatch')
  receiving=get(root,'research/continuation/inquiry/receiving-results.json')
  require(receiving['model_inputs_sha256']==inquiry['inputs_sha256'],'inquiry receiving/model identity mismatch')
  require(receiving['script_sha256']==inquiry['script_sha256'],'inquiry receiving/script identity mismatch')
  require(receiving['receiving_inputs_sha256']==sha(root/'research/continuation/inquiry/receiving-inputs.json'),'inquiry receiving-input identity mismatch')
  require(inquiry['uncertainty']['status']=='UNKNOWN_UNIQUE_BEST_FIRST_ACTION','uncertain inquiry choice promoted to unique optimum')
  require(inquiry['missing_input']['status']=='UNKNOWN_MODEL_INCOMPLETE' and inquiry['missing_input']['choice'] is None,'missing-input inquiry promoted to decision')
  state=get(root,'SUBJECT-STATE.json')
  require(state['independent_scientific_review']=='PENDING_TWO_DISTINCT_NONAUTHOR_FUNCTIONS','false independent scientific qualification')
  require(state['publication_state']=='UNPUBLISHED','false publication delivery state')
  require(state['public_fidelity_source_safety']=='PENDING','false public receiving state')
  require(state['operative_incorporation']=='NOT_PERFORMED_BY_A1','false operative incorporation state')
  human=(root/'README.md').read_text()
  for k in ['canonical_claims','candidate_history','source_records','eligible_unordered_pairs','directed_pairs']:
   require(f'| `{k}` | {summary[k]} |' in human,'README population disagrees '+k)
  full=(root/'A1-Information-Science-Research-Report.md').read_text()
  require(idset<={x for x in re.findall(r'\b(?:DB|IR|AR|CI)-\d{2}\b',full)},'full report lacks a canonical reading route')
  if state['edition_kind']=='PROPOSED_PUBLIC_SCIENTIFIC_EDITION':
   forbidden=['/workspace/','sandbox:','libfile_','oai-library://','chatgpt.com/library?']
   for path in root.rglob('*'):
    if path.is_file() and path.suffix in {'.md','.json','.py','.csv','.txt'} and path.name!='validate_packet.py':
     text=path.read_text()
     require(not any(token in text for token in forbidden),'private locator in proposed public file '+str(path.relative_to(root)))
    require('_source_cache' not in path.parts and path.suffix.lower() not in {'.pdf','.docx'},'unapproved source reproduction in public edition '+str(path.relative_to(root)))
  if hashes:
   manifest=get(root,'SCIENCE-MANIFEST.json');entries=manifest['files'];paths=[]
   for entry in entries:
    rel=entry['path'];rp=PurePosixPath(rel);paths.append(rel)
    require(not rp.is_absolute() and '..' not in rp.parts,'unsafe manifest path '+rel)
    f=root/rel;require(f.is_file(),'manifest member missing '+rel)
    if f.is_file():require(f.stat().st_size==entry['bytes'] and sha(f)==entry['sha256'],'manifest byte/hash mismatch '+rel)
   require(len(paths)==len(set(paths)),'duplicate manifest path')
   present={f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file() and '__pycache__' not in f.parts and f.name not in {'SCIENCE-MANIFEST.json','VALIDATION-RESULTS.json'}}
   require(set(paths)==present,'manifest inventory mismatch')
  return {'status':'PASS' if not errors else 'FAIL','errors':errors,'scope':'Identity/reference/coverage/status-schema/index/CSV/human-summary/public-locator/hash invariants only; not scholarly accuracy, theorem proof, live-link validity, legal clearance, empirical benefit or independent qualification.','counts':summary,'predicate_status_schemas':dict(predicate_schemas)}
 except Exception as e:
  return {'status':'FAIL','errors':errors+[f'{type(e).__name__}: {e}'],'scope':'Structural validation aborted on invalid/missing input.'}

def controls(root):
 """Each disposable mutation must trigger its intended invariant, not any failure."""
 tests=[]
 def json_mutate(r,path,fn):
  x=get(r,path);fn(x);write(r,path,x)
 ip='research/integration/'
 def change_predicate(r,pid,fn):
  index=get(r,ip+'SEMANTICS-INDEX.json');entry=next(x for x in index['predicates'] if x['id']==pid)
  carrier=get(r,entry['record_path']);authored=items(carrier,'predicates');old=next(x for x in authored if x['id']==pid)
  fn(old);fn(entry);write(r,entry['record_path'],carrier);write(r,ip+'SEMANTICS-INDEX.json',index)
 def change_claim(r,fn):
  index=get(r,ip+'CANONICAL-CLAIMS.json');entry=index['claims'][0]
  carrier=get(r,entry['record_path']);old=next(x for x in items(carrier,'properties') if x['id']==entry['id'])
  fn(old);fn(entry);write(r,entry['record_path'],carrier);write(r,ip+'CANONICAL-CLAIMS.json',index)
 def change_member(r,fn):
  index=get(r,ip+'PAIR-BLOCKS.json');entry=next(x for x in index['blocks'] if x.get('member_specific_interfaces'))
  carrier=get(r,entry['record_path']);old=next(x for x in carrier['blocks'] if x['id']==entry['id'])
  fn(old,old['member_specific_interfaces'][0]);fn(entry,entry['member_specific_interfaces'][0])
  write(r,entry['record_path'],carrier);write(r,ip+'PAIR-BLOCKS.json',index)
 def wrong_member_endpoint(r):
  ids=[c['id'] for c in get(r,ip+'CANONICAL-CLAIMS.json')['claims']]
  def mutate(block,member):member['target_id']=next(x for x in ids if x not in block['target_ids'] and x!=member['source_id'])
  change_member(r,mutate)
 def wrong_member_port(r):
  cm={c['id']:c for c in get(r,ip+'CANONICAL-CLAIMS.json')['claims']};attrs=[a['id'] for a in get(r,ip+'SEMANTICS-INDEX.json')['attributes']]
  def mutate(block,member):member['source_ports']=[next(a for a in attrs if a not in cm[member['source_id']]['attribute_ids'])]
  change_member(r,mutate)
 def wrong_csv_status(r):
  path=r/ip/'PAIR-INDEX.csv'
  with path.open(newline='') as handle:rows=list(csv.DictReader(handle))
  rows[0]['status']='NOT_YET_EXAMINED' if rows[0]['status']!='NOT_YET_EXAMINED' else 'MATERIAL_RELATION'
  with path.open('w',newline='') as handle:
   writer=csv.DictWriter(handle,fieldnames=CSV_FIELDS);writer.writeheader();writer.writerows(rows)
 cases=[
 ('delete_directed_pair',lambda r:json_mutate(r,ip+'PAIR-LEDGER.json',lambda x:x['records'].pop()),False,'ledger pair population mismatch'),
 ('duplicate_canonical_identity',lambda r:json_mutate(r,ip+'CANONICAL-CLAIMS.json',lambda x:x['claims'].append(copy.deepcopy(x['claims'][0]))),False,'duplicate canonical identity'),
 ('remove_source',lambda r:json_mutate(r,ip+'SOURCE-INDEX.json',lambda x:x['sources'].pop(0)),False,'dangling source_ids'),
 ('erase_rejected_candidate_mapping',lambda r:json_mutate(r,ip+'CANDIDATE-INDEX.json',lambda x:x['candidate_history'][0].update(canonical_ids=[])),False,'lost candidate boundary/mapping'),
 ('misclassify_pair',lambda r:json_mutate(r,ip+'PAIR-LEDGER.json',lambda x:x['records'][0].update(status='NOT_YET_EXAMINED')),False,'ledger/block disagreement'),
 ('claim_independent_acceptance',lambda r:json_mutate(r,'SUBJECT-STATE.json',lambda x:x.update(independent_scientific_review='ACCEPTED')),False,'false independent scientific qualification'),
 ('promote_value_probe_to_support',lambda r:json_mutate(r,'research/probes/RESULTS.json',lambda x:x['refresh_equivalence_scope'].update(support_identity='PASS_ALL_SUPPORT_IDENTICAL')),False,'value-only oracle promoted to support equivalence'),
 ('dangling_documentation_claim',lambda r:json_mutate(r,ip+'DOCUMENTATION-DISPOSITIONS.json',lambda x:x['dispositions'][0].update(supporting_property_ids=['DB-99'])),False,'dangling supporting_property_ids'),
 ('bibliographic_source_replaced_with_claim',lambda r:change_claim(r,lambda x:x.update(source_ids=['IR-01'])),False,'dangling source_ids'),
 ('member_endpoint_outside_block',wrong_member_endpoint,False,'member-specific endpoint population mismatch'),
 ('member_port_from_other_claim',wrong_member_port,False,'member port outside exact source_id'),
 ('missing_typed_evidence_identity',lambda r:change_member(r,lambda b,m:m.update(evidence_refs=['research/archives/TYPED-SEMANTICS.json#ATTR-AR-99'])),False,'evidence reference/carrier mismatch'),
 ('missing_diagnostic_finding',lambda r:change_member(r,lambda b,m:m.update(evidence_refs=['research/reviews/NONAUTHOR-RELATION-DIAGNOSTIC-03.md#D3-F99'])),False,'diagnostic finding reference missing'),
 ('csv_status_disagrees',wrong_csv_status,False,'CSV ledger disagreement'),
 ('remove_db_unknown_condition',lambda r:change_predicate(r,'PRED-DB-01',lambda x:x.pop('unknown_condition')),False,'predicate missing status condition PRED-DB-01:unknown_condition'),
 ('remove_ir_unknown_outcome',lambda r:change_predicate(r,'PRED-IR-NEED',lambda x:x['outcomes'].pop('UNKNOWN')),False,'predicate outcome mapping mismatch PRED-IR-NEED'),
 ('remove_ar_shared_unknown_definition',lambda r:json_mutate(r,'research/archives/TYPED-SEMANTICS.json',lambda x:x['evaluation_vocabulary'].pop('UNKNOWN')),False,'predicate shared evaluation vocabulary mismatch'),
 ('remove_ci_component_definitions',lambda r:change_predicate(r,'PRED-CI-01',lambda x:x.pop('evaluation_components')),False,'predicate component definitions missing PRED-CI-01'),
  ('promote_inquiry_to_empirical',lambda r:json_mutate(r,'research/continuation/inquiry/RESULTS.json',lambda x:x.update(evidence_kind='MEASURED_NATIVE_EFFICACY')),False,'inquiry evidence promoted beyond analytical scope'),
  ('inquiry_wrong_input_binding',lambda r:json_mutate(r,'research/continuation/inquiry/RESULTS.json',lambda x:x.update(inputs_sha256='0'*64)),False,'inquiry input identity mismatch'),
 ('change_frozen_scientific_text',lambda r:(r/'A1-Information-Science-Research-Report.md').write_text((r/'A1-Information-Science-Research-Report.md').read_text()+'\nUnreviewed alteration.\n'),True,'manifest byte/hash mismatch')]
 for name,mutate,use_hashes,expected_error in cases:
  with tempfile.TemporaryDirectory(prefix='a1-corruption-') as td:
   r=Path(td)/'copy';shutil.copytree(root,r);mutate(r);out=validate(r,hashes=use_hashes)
   matched=[e for e in out['errors'] if expected_error in e]
   tests.append({'control':name,'detected':out['status']=='FAIL' and bool(matched),'expected_invariant':expected_error,'hash_validation_enabled':use_hashes,'matching_errors':matched[:2],'errors':out['errors'][:5]})
 return tests

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root',default='.');ap.add_argument('--self-test',action='store_true');ap.add_argument('--output');a=ap.parse_args();root=Path(a.root).resolve();result=validate(root)
 if a.self_test and result['status']=='PASS':
  result['corrupted_copy_controls']=controls(root)
  if not all(x['detected'] for x in result['corrupted_copy_controls']):result['status']='FAIL';result['errors'].append('undetected corruption control')
 elif a.self_test:
  result['corrupted_copy_controls']=[];result['control_state']='NOT_RUN_BASELINE_INVALID; baseline failures cannot count as corruption detection.'
 if a.output:Path(a.output).write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2));return 0 if result['status']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
