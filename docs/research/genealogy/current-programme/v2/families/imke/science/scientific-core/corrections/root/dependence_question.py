#!/usr/bin/env python3
"""Affected S receiving: an expected-count criterion and an any-error criterion.

No A program is imported or replayed. Joint laws below are new authored
completions of the two declared marginal error indicators, not observations.
"""
from pathlib import Path
from fractions import Fraction as F
import hashlib,json

HERE=Path(__file__).resolve().parent
def frac(x):return str(x.numerator) if x.denominator==1 else f'{x.numerator}/{x.denominator}'
def main():
 p=HERE/'dependence-question-inputs.json';d=json.loads(p.read_text())
 marg={k:F(v) for k,v in d['marginal_error_model'].items()}
 criteria=d['new_receiver_criteria']
 mean_bound=F(criteria['expected_error_count_maximum']);any_bound=F(criteria['probability_any_error_maximum'])
 assert 0<=mean_bound<=2 and 0<=any_bound<=1
 outputs=[]
 for row in d['authored_joint_completions']:
  law={tuple(int(c) for c in k):F(v) for k,v in row['probabilities'].items()}
  assert set(law)=={(0,0),(0,1),(1,0),(1,1)}
  assert all(p>=0 for p in law.values()) and sum(law.values())==1
  mr=sum(p*a for (a,b),p in law.items());ma=sum(p*b for (a,b),p in law.items())
  count=sum(p*(a+b) for (a,b),p in law.items())
  any_error=sum(p for (a,b),p in law.items() if a or b)
  assert (mr,ma)==(marg['routine_fast'],marg['ambiguous_careful'])
  assert count==mr+ma
  outputs.append({'id':row['id'],'marginals':{'routine_fast':frac(mr),'ambiguous_careful':frac(ma)},
    'expected_error_count':frac(count),'probability_any_error':frac(any_error),
    'satisfies_supplied_mean_bound':count<=mean_bound,
    'satisfies_supplied_any_error_bound':any_error<=any_bound,
    'independent_in_this_authored_law':law[(1,1)]==mr*ma})
 assert len({x['expected_error_count'] for x in outputs})==1
 assert len({x['probability_any_error'] for x in outputs})==3
 if (mean_bound,any_bound)==(F(3,100),F(1,40)):
  assert [x['satisfies_supplied_any_error_bound'] for x in outputs]==[True,False,False]
 result={'schema':'IMKE-S-v2-question-dependent-coupling-result','case':'S-V2-R01',
  'evidence':'NEW_S_AUTHORED_COUNTERMODEL_ON_ADMITTED_STIPULATED_MARGINAL_VALUES',
  'inputs_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
  'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
  'joint_completions':outputs,
  'received_criteria':{'expected_error_count_maximum':frac(mean_bound),'probability_any_error_maximum':frac(any_bound)},
  'inherited_W01_expected_misses':frac(90*marg['routine_fast']+10*marg['ambiguous_careful']),
  'changed_receiving_consequence':'Keep the expected-miss criterion calculable from the supplied marginals and counts. Do not require conditional independence for that expectation. A changed any-error criterion can have different acceptance across these completions, so its result remains unresolved without sufficient joint information.',
  'does_not_rescue_old_adapter':'Evaluation purpose, authority and lifecycle cost still do not identify a joint law or source-event relation. The original mismatched products are not credited by this construction.',
  'limits':'Two specified binary error indicators in an authored model; no real event identity, measured rate, observed joint law, intervention, native effectiveness or empirical calibration. Three completions are not three independent observations.',
  'all_checks_pass':True}
 (HERE/'dependence-question-results.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'case':result['case'],'all_checks_pass':True,'mean_values':[x['expected_error_count'] for x in outputs],'any_error_values':[x['probability_any_error'] for x in outputs],'inherited_W01_expected_misses':result['inherited_W01_expected_misses']}))
if __name__=='__main__':main()
