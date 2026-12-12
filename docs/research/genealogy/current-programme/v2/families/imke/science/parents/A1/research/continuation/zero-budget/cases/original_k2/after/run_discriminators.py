#!/usr/bin/env python3
"""Reproduce finite A1 scientific witnesses. Python standard library only.
No network, installed database, model API or native repository is used.
"""
from pathlib import Path
from itertools import combinations
from copy import deepcopy
import json, hashlib, platform, sys
root=Path(__file__).resolve().parent
inputs=json.loads((root/'inputs.json').read_text())

def ids(rows): return [r['id'] for r in rows]
def ranked(rows): return sorted(rows,key=lambda r:(-r['score'],r['id']))
q=inputs['retrieval']; docs=q['documents']; k=q['k']; scope=q['scope']
is_applicable=lambda r:r['scope']==scope
r=ranked(docs)
post=[d for d in r[:k] if is_applicable(d)]
pre=ranked([d for d in docs if is_applicable(d)])[:k]
refill=[]; inspected=0
# The declared domain is integer k >= 0. A zero budget selects nothing and
# performs no refill applicability checks; the separate prefilter still scans.
if k > 0:
 for d in r:
  inspected+=1
  if is_applicable(d): refill.append(d)
  if len(refill)==k: break
if ids(pre)!=ids(refill):
 selection_relation='observed prefilter/refill mismatch; fixed-ranking equality is not established by this output'
elif k==0:
 selection_relation='zero budget: prefilter and refill both return []; no refill applicability checks; equality does not establish task sufficiency'
elif ids(post)!=ids(pre):
 selection_relation='order-sensitive at k; refill restores the fixed-ranking answer'
else:
 selection_relation='observed selection orders agree; refill matches the fixed-ranking answer'
cheap_query={'id':'r1','scope':'dry'}
cheap_direct=[d for d in docs if d['id']==cheap_query['id'] and d['scope']==cheap_query['scope']]
unknown=deepcopy(docs)
for d in unknown:
 if d['id']==q['unknown_variant']['id']: d['scope']=None
unknown_retained=[{'id':d['id'],'applicability':'UNKNOWN' if d['scope'] is None else 'APPLICABLE'} for d in ranked(unknown) if d['scope'] in (scope,None)][:k]
retrieval=dict(rank_then_filter_no_refill=ids(post),filter_then_rank=ids(pre),rank_filter_refill=ids(refill),refill_metadata_checks=inspected,prefilter_metadata_checks=len(docs),constructive_candidate_methods=[d['method'] for d in pre if d['outcome']=='PASS'],adverse_evidence=[d['id'] for d in pre if d['outcome']=='FAIL'],cheap_direct=ids(cheap_direct),unknown_retained=unknown_retained,relation=selection_relation)

hist=inputs['histories']
projections={
 'summary':lambda h:{'method':h['method'],'statement':'method A passed'},
 'scoped':lambda h:{'method':h['method'],'tests':h['tests']},
 'full':lambda h:h,
}
questions={
 'method_tried':lambda h:h['method'],
 'humid_outcome':lambda h:h['tests']['humid'],
 'historical_author':lambda h:h['author'],
}
preservation=[]
for pn,p in projections.items():
 for qn,f in questions.items():
  collisions=[]
  for a,b in combinations(hist,2):
   if p(a)==p(b) and f(a)!=f(b): collisions.append({'left':a['id'],'right':b['id'],'answers':[f(a),f(b)]})
  preservation.append({'projection':pn,'question':qn,'determines_on_enumerated_domain':not collisions,'counterexamples':collisions,'domain_size':len(hist)})

# Oracle computes eligibility directly from the complete state; screening never sees its outcome.
def answer(s):
 return sorted({r['method'] for r in s['records'] if r['scope']==s['scope'] and r['rate']<=s['threshold'] and r['method'] not in s['withdrawals']})
def apply_edit(s,e):
 out=deepcopy(s); op=e['operation']
 if op=='append_record': out['records'].append(e['value'])
 elif op=='append_withdrawal': out['withdrawals'].append(e['value'])
 elif op=='set_threshold': out['threshold']=e['value']
 elif op=='update_record':
  for r in out['records']:
   if r['id']==e['id_target']: r.update(e['value'])
 elif op!='no_change': raise ValueError(op)
 return out
base=inputs['state']; base_answer=answer(base)
positive_witness_ids={r['id'] for r in base['records'] if r['scope']==base['scope'] and r['rate']<=base['threshold'] and r['method'] not in base['withdrawals']}
def positive_only(e):
 return e['operation']=='set_threshold' or (e['operation']=='update_record' and e['id_target'] in positive_witness_ids)
def broad_dependencies(e):
 op=e['operation']
 if op=='no_change': return False
 if op=='set_threshold': return True
 if op=='append_record': return e['value']['scope']==base['scope']
 if op=='append_withdrawal': return any(r['scope']==base['scope'] and r['method']==e['value'] for r in base['records'])
 if op=='update_record':
  old=next(r for r in base['records'] if r['id']==e['id_target'])
  new=old|e['value']
  return old['scope']==base['scope'] or new['scope']==base['scope']
 return True # Unknown edit class demands full recomputation, not optimistic reuse.
refresh=[]
for e in inputs['edits']:
 changed=apply_edit(base,e); truth=answer(changed)
 a=positive_only(e); b=broad_dependencies(e)
 va=answer(changed) if a else base_answer
 vb=answer(changed) if b else base_answer
 refresh.append({'edit_id':e['id'],'full_recompute':truth,'positive_only_trigger':a,'positive_only_result':va,'positive_only_agrees':va==truth,'scoped_dependency_trigger':b,'scoped_dependency_result':vb,'scoped_dependency_agrees':vb==truth})
it=inputs['interpretation']; b=it['unchanged_bytes'].encode()
interpretation=dict(sha256=hashlib.sha256(b).hexdigest(),byte_identity_equal=True,v1_ms=int(b)*it['unit_ms_v1'],v2_ms=int(b)*it['unit_ms_v2'],v1_meets_limit=int(b)*it['unit_ms_v1']<=it['limit_ms'],v2_meets_limit=int(b)*it['unit_ms_v2']<=it['limit_ms'],limit_ms=it['limit_ms'])
sets={k:set(v) for k,v in inputs['joint_contexts'].items()}
pairwise={a+'|'+b:sorted(sets[a]&sets[b]) for a,b in combinations(sets,2)}
common=sorted(set.intersection(*sets.values()))
# These are observed model assignments, not probabilities.
conjunction=dict(authentic_record=True,query_evaluated_correctly=True,retrieved_relevant_record=True,representation_understood=True,external_sensor_miscalibrated=True,external_claim_true=False)
report={
 'experiment_kind':inputs['classification'],'python':platform.python_version(),'inputs_sha256':hashlib.sha256((root/'inputs.json').read_bytes()).hexdigest(),
 'selection':retrieval,'preservation':preservation,'refresh':refresh,
 'refresh_equivalence_scope':{'answer_value':'set equality of eligible-method outputs; EXECUTED','support_identity':'NOT_EVALUATED as paired old/new support equality','applicability_observation':'NOT_EVALUATED as a separate paired assertion; current scope enters the answer query','full_workflow_guarantee':'NOT established for receivers requiring support/history equivalence'},
 'refresh_counts':{'cases':len(refresh),'positive_only_mismatches':sum(not x['positive_only_agrees'] for x in refresh),'scoped_dependency_mismatches':sum(not x['scoped_dependency_agrees'] for x in refresh),'positive_only_recomputations':sum(x['positive_only_trigger'] for x in refresh),'scoped_dependency_recomputations':sum(x['scoped_dependency_trigger'] for x in refresh),'full_recomputations':len(refresh)},
 'semantic_change':interpretation,'joint_contexts':{'pairwise_intersections':pairwise,'three_way_intersection':common,'all_pairs_nonempty':all(pairwise.values())},'conjunction_countermodel':conjunction,
 'limits':['Constructed cases; no empirical superiority, statistical inference or native activation.','Counters are recomputations/metadata checks, not wall time, tokens or total upkeep.','Refresh agreement is for enumerated single edits from the baseline, not arbitrary sequences, queries or unknown schema changes.','Question-relative determination on three histories does not imply an economical or universally sufficient decoder.','The externally false conjunction assigns the independent sensor-error premise; it demonstrates logical non-entailment, not measured error frequency.','The reference and triggered recomputations share one query implementation; the comparison tests screening decisions, not independent query correctness.','The screen requests full recomputation for unknown edit classes, but the fixture mutator rejects unsupported operations; no unknown-operation execution was observed.']}
if '--output' in sys.argv:
 out=Path(sys.argv[sys.argv.index('--output')+1]);out.write_text(json.dumps(report,indent=2)+'\n')
else: print(json.dumps(report,indent=2))
