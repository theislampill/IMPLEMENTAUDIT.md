#!/usr/bin/env python3
"""Constructed finite diagnosis discriminators. Python 3 stdlib only.
No source algorithm replication, field experiment or external-system diagnosis.
"""
from itertools import combinations, product
from fractions import Fraction
from pathlib import Path
import json, platform


def powerset(items):
    items = tuple(items)
    return [frozenset(s) for n in range(len(items)+1) for s in combinations(items,n)]


def minimal(sets):
    return [s for s in sets if not any(t < s for t in sets)]


def encode(sets):
    return [sorted(s) for s in sets]


def outcomes(faults, strong=False, incoming=0):
    """Two nominal NOT gates; strong faulty mode is buffer, weak is unconstrained."""
    a_values = [incoming] if strong and 'A' in faults else ([0,1] if 'A' in faults else [1-incoming])
    values = set()
    for a in a_values:
        b_values = [a] if strong and 'B' in faults else ([0,1] if 'B' in faults else [1-a])
        values.update(b_values)
    return values


def run():
    report = {'evidence_class':'executed_constructed_finite_enumeration','runtime':platform.python_version(),'cases':[]}
    universe=powerset('AB')
    for strong in (False, True):
        for observed in (0,1):
            diagnoses=[d for d in universe if observed in outcomes(d,strong)]
            report['cases'].append({'id':f"DIA-CASE-{'STRONG' if strong else 'WEAK'}-{observed}",
                'premises':{'input':0,'observed_output':observed,'nominal':'NOT','abnormal':'buffer' if strong else 'arbitrary_boolean','observation_reliable':True},
                'all_diagnoses':encode(diagnoses),'subset_minimal_diagnoses':encode(minimal(diagnoses)),
                'conclusion':'Minimal candidate sets do not certify actual faults; strong fault semantics can invalidate supersets.'})
    # A source-known counterexample family from Greiner et al. 1989 section 3.
    conflicts=[frozenset(x) for x in ('ab','bc','ac','bd','b')]
    hits=[d for d in powerset('abcd') if all(d&c for c in conflicts)]
    report['cases'].append({'id':'DIA-CASE-PRUNING-ORACLE','conflicts':encode(conflicts),
        'minimal_hitting_sets':encode(minimal(hits)),
        'conclusion':'Independent exhaustive oracle for the published family, not an implementation or reproduction of either HS-tree algorithm.'})
    # Two consistency conflicts, including multi-fault minimal explanation.
    conflicts=[frozenset('AB'),frozenset('BC')]
    accepted=[d for d in powerset('ABC') if all(d&c for c in conflicts)]
    prior={'A':Fraction(1,10),'B':Fraction(1,1000),'C':Fraction(1,10)}
    weights={d:__import__('functools').reduce(lambda a,b:a*b, (prior[c] if c in d else 1-prior[c] for c in 'ABC'), Fraction(1)) for d in accepted}
    total=sum(weights.values())
    ranked=sorted(accepted,key=lambda d:weights[d],reverse=True)
    report['cases'].append({'id':'DIA-CASE-RANKING','model':'The observation is true iff (fault(A) or fault(B)) and (fault(B) or fault(C)). Faults independent with specified priors.',
        'conflicts':encode(conflicts),'minimal_diagnoses':encode(minimal(accepted)),
        'priors':{k:str(v) for k,v in prior.items()},'evidence_probability':str(total),
        'all_assignments_posterior':[{'faults':sorted(d),'unnormalized':str(weights[d]),'posterior':str(weights[d]/total)} for d in ranked],
        'minimum_cardinality':sorted(min(minimal(accepted),key=len)),'maximum_posterior':sorted(ranked[0]),
        'conclusion':'Minimum-cardinality {B} and most-probable {A,C} differ under this fully specified observation likelihood.'})
    # Sensors belong in the revisable fault vocabulary if their report can be wrong.
    def compatible_sensor(d):
        return 1 in outcomes(d,False) or ('S' in d and bool(outcomes(d,False)))
    expanded=[d for d in powerset('ABS') if compatible_sensor(d)]
    trusted=[d for d in powerset('AB') if 1 in outcomes(d,False)]
    report['cases'].append({'id':'DIA-CASE-FAULTY-OBSERVATION','input':0,'reported_output':1,'actual_true_output':0,'actual_faults':['S'],
        'trusted_sensor_minimal':encode(minimal(trusted)),'revisable_sensor_minimal':encode(minimal(expanded)),
        'conclusion':'When actual sensor fault S is omitted, all component-only candidates misidentify the actual discrepancy; adding S restores a supported alternative without proving S actual from this observation.'})
    # No behavior model for abnormal A -> consistency but no entailment.
    worlds=[{'fault_A':a,'symptom':s} for a,s in product([False,True],repeat=2) if a or not s]
    faulty_worlds=[w for w in worlds if w['fault_A']]
    report['cases'].append({'id':'DIA-CASE-ABDUCTION','model':'not fault_A implies not symptom; no abnormal-behavior axiom',
        'worlds':worlds,'fault_A_consistent_with_symptom':any(w['symptom'] for w in faulty_worlds),
        'fault_A_entails_symptom':all(w['symptom'] for w in faulty_worlds),
        'strong_fault_axiom':'fault_A implies symptom','strong_fault_entails_symptom':True,
        'conclusion':'Adding a fault prediction changes the knowledge, not only the inference procedure. Consistency alone does not entail a symptom.'})
    report['cases'].append({'id':'DIA-CASE-EMPTY-CONFLICT','model':['y=0 (unconditional background)'],'observation':['y=1'],
        'fault_vocabulary':['A','B'],'conflicts':[[]],'minimal_hitting_sets':[],
        'conclusion':'No retractable component normality assumption can resolve inconsistent fixed background and observation.'})
    assert encode(minimal(hits))==[['a','b'],['b','c']]
    assert report['cases'][3]['all_diagnoses']==[['A'],['B']]
    assert report['cases'][2]['all_diagnoses']==[[],['A','B']]
    assert report['cases'][5]['maximum_posterior']==['A','C']
    assert report['cases'][6]['revisable_sensor_minimal']==[['A'],['B'],['S']]
    assert report['cases'][7]['fault_A_consistent_with_symptom'] and not report['cases'][7]['fault_A_entails_symptom']
    report['assertions_passed']=6
    return report

if __name__=='__main__':
    result=run()
    out=Path(__file__).with_name('probe-results.json')
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'cases':len(result['cases']),'assertions_passed':result['assertions_passed'],'output':str(out)}))
