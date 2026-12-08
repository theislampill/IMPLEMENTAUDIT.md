#!/usr/bin/env python3
"""Affected S receiving on unchanged A2/A3 results; no parent code execution."""
import hashlib,json
from fractions import Fraction as F
from pathlib import Path

HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run():
 p=HERE/'currentness-inputs.json';x=json.loads(p.read_text())
 dia=x['native_operands']['diagnosis']
 diagnosis={v:[a for a,out in model.items() if out==dia['observation']] for v,model in dia['models'].items()}
 assert diagnosis==dia['diagnoses_by_model']
 assert diagnosis['v1']!=diagnosis['v2']
 mig=x['native_operands']['migration'];rows=mig['receiving']['pi']
 old={i:('DEFINED' if 'name' in row else 'UNDEFINED') for i,row in rows.items()}
 new={i:row['display_name'].upper() for i,row in rows.items()}
 assert all(v=='UNDEFINED' for v in old.values())
 assert new==mig['new_decoder_values']==mig['receiving']['q']
 assert mig['receiving']['factorable'] and not mig['receiving']['lost_pairs']
 # Reuse the admitted policy identities, values and criteria; these are not measurements.
 w01=x['native_operands']['W01'];w05=x['native_operands']['W05']
 at100={r['name']:{'cost':F(str(r['total_time_units'])),'misses':F(str(r['expected_misses'])),'feasible':r['feasible']} for r in w01['policies']}
 at10={
  'uniform_fast':{'cost':F(10),'misses':F(str(w05['fast_expected_misses']))},
  'uniform_careful':{'cost':F(str(w05['careful_cost'])),'misses':F(str(w05['careful_expected_misses']))},
  'typed_routing':{'cost':F(str(w05['routed_cost'])),'misses':F(str(w05['routed_expected_misses']))}}
 for r in at10.values():r['feasible']=r['cost']<=F(str(w05['maximum_total_time'])) and r['misses']<=F(str(w05['maximum_expected_misses']))
 def feasible(t):return sorted(k for k,r in t.items() if r['feasible'])
 def best(t):
  ks=feasible(t);b=min(t[k]['cost'] for k in ks)
  return sorted(k for k in ks if t[k]['cost']==b)
 f100,f10=feasible(at100),feasible(at10);b100,b10=best(at100),best(at10)
 assert f100==['typed_routing'] and f10==['typed_routing','uniform_careful']
 assert b100==['typed_routing'] and b10==['uniform_careful']
 assert set(f100)&set(f10)=={'typed_routing'} and not(set(b100)&set(b10))
 result={
  'case':'S-V2-R02','schema':'IMKE-S-v2-task-relative-currentness',
  'status':'EXECUTED_S_RECEIVING_ON_INHERITED_CONSTRUCTED_VALUES',
  'input_sha256':sha(p),'script_sha256':sha(Path(__file__)),
  'diagnosis':{'same_observation':dia['observation'],'answers_by_version':diagnosis,'consequence':'The old answer is not current under the changed model. Adding a version discriminator distinguishes these two cases only; sufficiency of a general cache schema is unproved.'},
  'migration':{'mathematical_factorization':True,'old_decoder_status':old,'available_repaired_decoder_answers':new,'affected_receipt':mig['affected_dependencies'],'conditionally_unaffected_receipt':mig['conditional_unaffected_dependencies'],'consequence':'The answer remains determined but the old decoder is undefined on every migrated row. The actual repaired decoder restores the same answer. The supplied affected list is a conditional dependency receipt, not an independently proved complete graph.'},
  'policy':{'feasible_100':f100,'feasible_10':f10,'cost_best_100':b100,'cost_best_10':b10,'common_feasible':sorted(set(f100)&set(f10)),'common_cost_best':sorted(set(b100)&set(b10)),'routing_to_careful_cost_saving_at_10':str(at10['typed_routing']['cost']-at10['uniform_careful']['cost']),'consequence':'The retained routing policy remains feasible at both supplied workloads but loses cost-optimality at ten tasks. Currentness depends on the declared criterion, not only an unchanged policy name.'},
  'interpretation':'The three carriers remain separate. This receiving compares which validity predicate changes; it neither identifies faults with policies nor manufactures a shared empirical population.',
  'partial_decoder_proposition':'For the reached represented carrier r(m(X)), an available partial decoder d must be defined there and satisfy d(r(m(x)))=q(x). Existence of some total factorization is insufficient to validate the particular available decoder. This is a direct finite criterion, not a new general theorem.',
  'cheap_alternatives':['Compare the two supplied diagnosis rows directly.','Rename the field in the two-row renderer and check ADA/LIN.','Use the three-policy table and stated workload; no FCA lattice or learned selector is necessary.'],
  'evidence_ceiling':'Finite inherited stipulated models and a new S comparison. No measured policy outcome, native cache implementation, real migration dependency completeness, cold receiver, or general net research improvement.',
  'all_checks_pass':True}
 (HERE/'currentness-results.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'case':result['case'],'all_checks_pass':True}))
if __name__=='__main__':run()
