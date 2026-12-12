#!/usr/bin/env python3
"""Structural/custody validator for IMKE S. Does not decide scientific correctness."""
import argparse,copy,hashlib,itertools,json,tempfile
from collections import Counter
from pathlib import Path

ALLOWED={'material','bounded_no_material','examined_unresolved','not_examined'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def need(test,message):
 if not test:raise ValueError(message)
def byid(rows):
 need(all(isinstance(x,dict) and isinstance(x.get('id'),str) for x in rows),'Invalid record identity type')
 d={x['id']:x for x in rows};need(len(d)==len(rows),'Duplicate record identity');return d
def load(core):return {p.name:read(p) for p in (core/'data').glob('*.json')}

def validate_data(d):
 cat=byid(d['CANONICAL-POPULATION.json']['claims']);history=byid(d['CANDIDATE-HISTORY.json']['records'])
 counts=Counter(x['lineage'] for x in cat.values())
 need(dict(counts)=={'A1':42,'A2':46,'A3':40},'Wrong actual admitted canonical population')
 need(len(history)==248,'Wrong historical population')
 need(Counter(x['lineage'] for x in history.values())=={'A1':76,'A2':84,'A3':88},'Wrong lineage history population')
 need(Counter(x['origin_class'] for x in cat.values())=={'INHERITED_DISCIPLINARY':115,'INHERITED_INTERNAL_COMPOSITE':13},'Wrong origin class population')
 for i,x in cat.items():
  need(i==x['lineage']+':'+x['native_id'],'False lineage/ancestor membership')
  need(bool(x.get('native_locator')) and bool(x.get('full_native_record')),'Missing native scientific record/locator')
 for x in history.values():need(all(v in cat for v in x['canonical_ids']),'Dangling history representative')
 occurrences=byid(d['SOURCE-OCCURRENCES.json']['occurrences'])
 source_ids={x['source_id'] for x in occurrences.values()}
 for x in cat.values():
  for sid in x['full_native_record'].get('source_ids',x['index_record'].get('source_ids',[])):
   need(x['lineage']+':'+sid in source_ids,'Unknown native source reference')
 for g in d['SOURCE-OCCURRENCES.json']['exact_DOI_shared_work_groups']:
  need(all(v in occurrences for v in g['occurrences']),'Unknown source-dependence occurrence')
 sets={a:sorted(i for i,x in cat.items() if x['lineage']==a) for a in counts}
 expected={(a,b) for x,y in itertools.combinations(sorted(sets),2) for a in sets[x] for b in sets[y]}
 pairs=byid(d['PAIR-ACCOUNTING.json']['pairs']);blocks=byid(d['RELATION-BLOCKS.json']['blocks']);contracts=byid(d['DIRECTIONAL-CONTRACTS.json']['contracts'])
 need(len(pairs)==len(expected),'Missing/extra pair position')
 need({(x['left'],x['right']) for x in pairs.values()}==expected,'Wrong cross-lineage pair universe')
 statuses=Counter();used_blocks=set();used_contracts=set()
 for x in pairs.values():
  need(x['id']==x['left']+'|'+x['right'],'Wrong pair identity')
  for orientation,s,t in [('forward',x['left'],x['right']),('reverse',x['right'],x['left'])]:
   q=x[orientation];status=q['status'];need(status in ALLOWED,'Invalid directional status')
   need(status!='not_examined','Unexamined directional position prevents author-complete freeze')
   need(q['block_id'] in blocks,'Dangling block reference')
   b=blocks[q['block_id']];used_blocks.add(b['id'])
   need(status==b['status'],'Pair/block status mismatch')
   need(s in b['source_ids'] and t in b['target_ids'],'Direction outside its explicit block membership')
   if b.get('member_pairs'):
    members=b['member_pairs']
    need(any((isinstance(m,list) and m==[s,t]) or (isinstance(m,dict) and m.get('source')==s and m.get('target')==t) or m==s+'>'+t for m in members),'Direction outside explicit member-pair list')
   ids=q.get('contract_ids',[])
   need(isinstance(ids,list) and all(v in contracts for v in ids),'Dangling directional contract')
   if status=='material':need(bool(ids),'Material direction lacks contract')
   for cid in ids:
    c=contracts[cid];used_contracts.add(cid)
    if c.get('source') and c.get('target'):need((c['source'],c['target'])==(s,t),'Wrong individual directional contract endpoints')
   statuses[status]+=1
 declared=d['PAIR-ACCOUNTING.json']['counts']
 need(declared['pairs']==len(pairs) and declared['directions']==sum(statuses.values()) and declared['statuses']==dict(statuses),'Declared census totals disagree with actual directions')
 for b in blocks.values():
  need(all(v in cat for v in b['source_ids']+b['target_ids']),'Unknown block claim')
  need(b['status'] in ALLOWED,'Invalid block status')
  for k in ['rationale','guard','evidence','exceptions','reentry']:need(k in b and b[k] not in (None,''),'Missing block '+k)
 need(used_blocks==set(blocks),'Unreferenced block must be explicitly scoped or removed')
 bridges=byid(d['SEMANTIC-BRIDGE.json']['bridges']);candidates=byid(d['S-CANDIDATES.json']['candidates']);configs=byid(d['CONFIGURATIONS.json']['configurations'])
 for kind,records in [('bridge',bridges),('candidate',candidates),('configuration',configs)]:
  for x in records.values():
   need(all(p in cat for p in x['parents']),'Unknown '+kind+' parent')
   if 'bridge_ids' in x:need(all(p in bridges for p in x['bridge_ids']),'Unknown semantic bridge')
 for x in candidates.values():
  need(set(x['novelty'])=={'inherited_foundation','useful_scoped_composition','relative_to_received_IMPLEMENTAUDIT','wider_scientific_novelty'},'Incomplete four-way novelty judgment')
  need(bool(x.get('necessity_removal_substitution')) and bool(x.get('cheaper_sufficient_alternative')),'Missing removal/substitution/alternative')
 for x in configs.values():need(all(p in candidates for p in x['candidate_ids']),'Unknown configuration candidate')
 inquiries=byid(d['INQUIRY-COVERAGE.json']['inquiries'])
 need(len(inquiries)==8,'Commission inquiry families missing')
 for x in inquiries.values():
  need(all(p in candidates for p in x['candidate_ids']),'Unknown inquiry candidate')
  need(all(p in configs for p in x['configuration_ids']),'Unknown inquiry configuration')
 intake=d['NEUTRAL-INTAKE.json']
 need({x['scientific_claim'] for x in intake['base_and_internal_opportunities']}==set(cat),'Incomplete base/internal intake')
 need({x['scientific_candidate'] for x in intake['S_opportunities']}==set(candidates),'Incomplete S intake')
 need(intake['governance']['RLGWOs']==3 and intake['governance']['accepting_scopes']==['L1','L2','L3','S'],'Governance scope changed')
 for g in d['SOURCE-DEPENDENCE.json']['groups']:need(all(p in cat for p in g['claim_members']),'Unknown dependence member')
 return {'canonical':len(cat),'candidate_history':len(history),'pairs':len(pairs),'directions':sum(statuses.values()),
  'statuses':dict(statuses),'blocks':len(blocks),'contracts':len(contracts),'referenced_contracts':len(used_contracts),
  'S_candidates':len(candidates),'configurations':len(configs),'inquiries':len(inquiries),'native_source_occurrences':len(occurrences)}

def validate_manifest(core):
 m=read(core/'SCIENCE-MANIFEST.json');rows=m['files']
 need(len({x['path'] for x in rows})==len(rows),'Duplicate manifest entry')
 actual={str(p.relative_to(core)) for p in core.rglob('*') if p.is_file() and p.name!='SCIENCE-MANIFEST.json' and '__pycache__' not in p.parts}
 need(actual=={x['path'] for x in rows},'Manifest exact file-set mismatch')
 for r in rows:
  p=core/r['path'];need(p.stat().st_size==r['bytes'] and sha(p)==r['sha256'],'Manifest content mismatch: '+r['path'])
 return {'files':len(rows),'manifest_sha256':sha(core/'SCIENCE-MANIFEST.json')}

def source_check(core,received):
 d=load(core);lock=d['INPUT-LOCK.json'];roots={a:received/p for a,p in lock['source_roots'].items()}
 for a,p in roots.items():need(p.is_dir(),'Missing restored source root: '+str(p))
 checked=set()
 for x in d['CANONICAL-POPULATION.json']['claims']:
  a,loc=x['native_locator'].split(':',1);fn,ptr=loc.split('#',1);p=roots[a]/fn
  need(p.is_file(),'Missing native file: '+str(p))
  if str(p) not in checked:need(sha(p)==x['native_file_sha256'],'Native source hash mismatch: '+str(p));checked.add(str(p))
  r=read(p)
  for token in ptr.strip('/').split('/'):
   token=token.replace('~1','/').replace('~0','~');r=r[int(token)] if isinstance(r,list) else r[token]
  need(r==x['full_native_record'],'Native record projection mismatch: '+x['id'])
 # Derive identity and history sets from the sources, not merely constants in S.
 for a,p in roots.items():
  if a=='A1':
   ids={r['id'] for r in read(p/'research/integration/CANONICAL-CLAIMS.json')['claims']}
   hs=read(p/'research/integration/CANDIDATE-INDEX.json')['candidate_history']
  elif a=='A2':
   reg=read(p/'data/registry.json');ids={r['id'] for r in reg['properties']};hs=reg['candidates']
  else:ids={r['id'] for r in read(p/'model/properties.json')};hs=read(p/'model/candidates.json')
  need({a+':'+i for i in ids}=={r['id'] for r in d['CANONICAL-POPULATION.json']['claims'] if r['lineage']==a},'Source identity-set mismatch')
  actual=[r['full_native_history_record'] for r in d['CANDIDATE-HISTORY.json']['records'] if r['lineage']==a]
  need(actual==hs,'Historical row content mismatch: '+a)
 for x in d['SOURCE-OCCURRENCES.json']['occurrences']:
  a,loc=x['source_locator'].split(':',1);fn,ptr=loc.split('#',1);r=read(roots[a]/fn)
  for token in ptr.strip('/').split('/'):r=r[int(token)] if isinstance(r,list) else r[token]
  need(r==x['full_native_access_record'],'Native source/access projection mismatch: '+x['id'])
 return {'native_files_hash_checked':len(checked),'native_records_checked':128,'native_histories_checked':248,'native_source_access_records_checked':len(d['SOURCE-OCCURRENCES.json']['occurrences'])}

def correspondence_check(path):
 c=read(path);need(c['status']=='PROPOSED_UNPUBLISHED','Unexpected public state')
 rows=c['correspondence'];need(len({r['public_path'] for r in rows})==len(rows),'Duplicate public correspondence')
 base=path.parent
 actual={str(p.relative_to(base)) for p in (base/'scientific-core').rglob('*') if p.is_file() and p.name!='SCIENCE-MANIFEST.json' and '__pycache__' not in p.parts}
 need({r['public_path'] for r in rows}==actual,'Public scientific correspondence coverage mismatch')
 for r in rows:
  p=base/r['public_path'];need(sha(p)==r['public_sha256'],'Public correspondence content mismatch')
  need(r['transformation'] in {'EXACT_SCIENTIFIC_COPY','PUBLIC_PARENT_PROJECTION','PUBLIC_INPUT_ROUTE','PUBLIC_SOURCE_ACCESS_PROJECTION','PUBLIC_REPLAY_BINDING'},'Unknown public transformation')
  if r['transformation']=='EXACT_SCIENTIFIC_COPY':need(r['private_sha256']==r['public_sha256'],'False byte-equality correspondence')
 need(bool(c['withheld_material_and_limits']),'Missing public evidence ceiling')
 inventory=c['private_core_file_inventory'];need(len({r['path'] for r in inventory})==len(inventory),'Duplicate private source inventory')
 private={r['path']:r for r in inventory};used=set()
 for r in rows:
  need(r['private_path'] in private,'Correspondence without private source')
  need(r['private_path'] not in used,'Private source projected more than once without explicit mapping')
  need(r['private_sha256']==private[r['private_path']]['sha256'],'Private source hash correspondence mismatch')
  used.add(r['private_path'])
 for r in c['withheld_material_and_limits']:
  need(r['private_path'] in private and r['private_path'] not in used,'Wrong withheld private coverage')
  need(r['private_sha256']==private[r['private_path']]['sha256'] and bool(r['reason']) and bool(r['scientific_effect']),'Missing withholding disposition')
  used.add(r['private_path'])
 need(used==set(private),'Private scientific content lacks public disposition')
 parent_files=set()
 for edition in c['parent_editions']:
  for r in edition['files']:
   p=base/r['path'];need(p.is_file() and p.stat().st_size==r['bytes'] and sha(p)==r['sha256'],'Changed parent public file: '+r['path']);parent_files.add(r['path'])
 actual_parents={str(p.relative_to(base)) for p in (base/'parents').rglob('*') if p.is_file() and '__pycache__' not in p.parts}
 need(parent_files==actual_parents,'Incomplete exact parent public editions')
 return {'public_correspondence_rows':len(rows),'private_dispositions':len(used),'withheld_scientific_core_files':len(c['withheld_material_and_limits']),'exact_parent_public_files':len(parent_files)}

def self_test(d):
 tests=[]
 def probe(name,fn):
  bad=copy.deepcopy(d);fn(bad)
  try:validate_data(bad)
  except (ValueError,KeyError,TypeError) as e:tests.append({'test':name,'result':'REJECTED','reason':str(e)});return
  raise AssertionError('Corruption was accepted: '+name)
 probe('remove_pair',lambda x:x['PAIR-ACCOUNTING.json']['pairs'].pop())
 probe('duplicate_pair',lambda x:x['PAIR-ACCOUNTING.json']['pairs'].append(copy.deepcopy(x['PAIR-ACCOUNTING.json']['pairs'][0])))
 probe('wrong_lineage',lambda x:x['CANONICAL-POPULATION.json']['claims'][0].update(lineage='A4'))
 probe('dangling_history',lambda x:x['CANDIDATE-HISTORY.json']['records'][0].update(canonical_ids=['A1:NONEXISTENT']))
 probe('broken_direction_block',lambda x:x['PAIR-ACCOUNTING.json']['pairs'][0]['forward'].update(block_id='MISSING'))
 probe('invalid_status',lambda x:x['PAIR-ACCOUNTING.json']['pairs'][0]['forward'].update(status='QUALIFIED'))
 probe('unexamined_position',lambda x:x['PAIR-ACCOUNTING.json']['pairs'][0]['forward'].update(status='not_examined'))
 probe('broken_candidate_parent',lambda x:x['S-CANDIDATES.json']['candidates'][0]['parents'].append('A2:UNKNOWN'))
 probe('missing_base_intake',lambda x:x['NEUTRAL-INTAKE.json']['base_and_internal_opportunities'].pop())
 with tempfile.TemporaryDirectory(prefix='imke-s-corruption-') as td:
  p=Path(td);f=p/'payload.txt';f.write_text('original')
  (p/'SCIENCE-MANIFEST.json').write_text(json.dumps({'files':[{'path':'payload.txt','bytes':f.stat().st_size,'sha256':sha(f)}]}))
  f.write_text('changed!')
  try:validate_manifest(p)
  except ValueError as e:tests.append({'test':'changed_manifest_payload','result':'REJECTED','reason':str(e)})
  else:raise AssertionError('Changed payload was accepted')
  pub=p/'public';(pub/'scientific-core').mkdir(parents=True);(pub/'scientific-core/a.txt').write_text('a')
  cp=pub/'PUBLIC-CORRESPONDENCE.json';cp.write_text(json.dumps({'status':'PROPOSED_UNPUBLISHED','correspondence':[],'withheld_material_and_limits':['private raw evidence withheld']}))
  try:correspondence_check(cp)
  except ValueError as e:tests.append({'test':'missing_public_correspondence','result':'REJECTED','reason':str(e)})
  else:raise AssertionError('Missing public correspondence was accepted')
 return tests

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--core',type=Path,default=Path(__file__).resolve().parents[1]);ap.add_argument('--received',type=Path);ap.add_argument('--self-test',action='store_true');ap.add_argument('--no-manifest',action='store_true');ap.add_argument('--public-correspondence',type=Path);ap.add_argument('--output',type=Path)
 a=ap.parse_args();d=load(a.core);r={'status':'STRUCTURAL_AND_CUSTODY_PASS','scientific_acceptance':False,'checks':validate_data(d)}
 if not a.no_manifest:r['manifest']=validate_manifest(a.core)
 if a.received:r['source_receiving']=source_check(a.core,a.received)
 if a.public_correspondence:r['public']=correspondence_check(a.public_correspondence)
 if a.self_test:r['corrupted_copy_controls']=self_test(d)
 r['limit']='Coverage/reference/identity checks cannot establish semantic adequacy, materiality, scholarly completeness, novelty, independent review or native efficacy.'
 if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+'\n')
 print(json.dumps(r,indent=2))
if __name__=='__main__':main()
