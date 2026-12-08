"""Finite constructed discriminators, not human or agent experiments.

Only standard-library arithmetic and exhaustive finite enumeration are used.
No source corpus, model API, dashboard, live workflow or experimental participant
is involved. Re-run to reproduce analytical-results.json.
"""
import json
from fractions import Fraction
from pathlib import Path

P = Path(__file__).parent
def frac(x):
    return {'exact':str(x),'decimal':float(x)}
cases=[]

values=[98,100]
ratios={str(base):Fraction(values[1]-base,values[0]-base) for base in [0,97]}
cases.append(dict(id='VIS-X01',kind='EXECUTED_FINITE_ARITHMETIC',title='Accurate values, changed geometric message',
    properties=['VIS-P01','VIS-P03','VIS-P08'], inputs={'values':values,'baselines':[0,97]},
    question='Does preserving numeric labels preserve the ratio represented by bar lengths?',
    comparator='Same two values and labels; only baseline differs.',
    observed={'bar_length_ratios':{k:frac(v) for k,v in ratios.items()},'numeric_ratio':frac(Fraction(100,98))},
    warranted='Numeric identity does not entail identical proportional length encoding.',
    not_warranted='No reader deception, confidence change or decision harm was measured. Zoom may be appropriate for an absolute-difference task.',
    pass_condition='For a proportional magnitude claim, the length mapping preserves the intended zero and ratio.',
    assessment='COUNTEREXAMPLE to numeric-accuracy sufficiency; human effect UNKNOWN',
    cheaper_sufficient_alternative='Text: value rose from 98 to 100, an increase of 2 (about 2.04%).',
    cost_observation='No construction/reading/maintenance times measured.'))

joints={'aligned':[(1,0),(3,2)],'opposed':[(1,2),(3,0)]}
observed={}
for name,rows in joints.items():
    am=sorted(a for a,b in rows); bm=sorted(b for a,b in rows)
    p=Fraction(sum(a>b for a,b in rows),len(rows))
    observed[name]={'A_marginal':am,'B_marginal':bm,'A_mean':frac(Fraction(sum(am),len(am))),
       'B_mean':frac(Fraction(sum(bm),len(bm))),'P_A_greater_B':frac(p),
       'choose_A_if_probability_at_least_three_quarters':p>=Fraction(3,4)}
assert observed['aligned']['A_marginal']==observed['opposed']['A_marginal']
assert observed['aligned']['B_marginal']==observed['opposed']['B_marginal']
cases.append(dict(id='VIS-X02',kind='EXECUTED_EXHAUSTIVE_FINITE_ENUMERATION',title='Same marginals, different joint decision',
    properties=['VIS-P02','VIS-P06','VIS-P07'],inputs={'equally_weighted_joint_worlds':joints,'decision_threshold':'3/4'},
    question='Can marginal means or marginal intervals determine P(A>B)?',
    comparator='Both worlds have the same marginal values and means; only dependence differs.',observed=observed,
    warranted='No representation exposing only these marginals can identify the required joint probability in both worlds. Joint information is a necessary input for this decision.',
    not_warranted='This proves information insufficiency, not that animation or any chart improves real choices. It is not a replication of HOP.',
    pass_condition='The task-relevant joint relation is supplied or the answer is explicitly underdetermined.',
    assessment='FAIL for universal marginal sufficiency; PASS for finite enumeration; receiver-use UNKNOWN',
    cheaper_sufficient_alternative='Two-row joint table or explicit probabilities; synchronized outcome displays are candidates only.',
    cost_observation='Extra uncertainty displays earn no value unless decision-relevant information is added and usable.'))

truth=1
metric_rows=[]
for clean in [0,1]:
    for changed in [0,1]:
        metric_rows.append({'truth':truth,'faithful_response':clean,'distorted_response':changed,
             'any_change_flag':int(clean!=changed),
             'introduced_error':int(clean==truth and changed!=truth),
             'corrected_error':int(clean!=truth and changed==truth),
             'faithful_error':int(clean!=truth),'distorted_error':int(changed!=truth)})
cases.append(dict(id='VIS-X03',kind='EXECUTED_EXHAUSTIVE_TRUTH_TABLE',title='Response change is not deception harm',
    properties=['VIS-P07','VIS-P10'],inputs={'response_alphabet':[0,1],'true_answer':truth},
    question='Does an any-answer-change metric identify increased error?',comparator='Same binary truth for both presentation conditions.',
    observed=metric_rows,
    warranted='The any-change instrument flags both introduced error and corrected error. The instrument is insufficient to identify the direction of harm.',
    not_warranted='No published result is recalculated. No claim that the 2025 study actually contains any specific number of false positives.',
    pass_condition='Use truth-sensitive paired outcomes and report baseline error; for action claims evaluate action correctness.',
    assessment='COUNTEREXAMPLE to metric sufficiency; observed VLM effect UNKNOWN',
    cheaper_sufficient_alternative='Truth-sensitive scoring can be added without a larger visual interface.',
    cost_observation='Ground-truth adjudication has a cost not measured here.'))

prerequisites=[('Foundations','Advanced')]
time={'Foundations':2,'Advanced':1}
violations=[{'prerequisite':a,'dependent':b,'prerequisite_time':time[a],'dependent_time':time[b]} for a,b in prerequisites if time[a]>=time[b]]
cases.append(dict(id='VIS-X04',kind='EXECUTED_FINITE_RELATIONAL_JOIN',title='Composed dependency and time exposes contradiction',
    properties=['VIS-P01','VIS-P02','VIS-P04','VIS-P11'],inputs={'relation':'must_complete_before','edges':prerequisites,'time':time},
    question='Is a prerequisite scheduled before the dependent event?',
    comparator='A graph with time-position encoding and a keyed two-column join expose the same complete facts and predicate.',
    observed={'violations':violations},
    warranted='Combining these two relations creates a mechanically decidable inconsistency witness.',
    not_warranted='No speed/noticeability benefit; no original scientific novelty. Mackinlay section7 already presents this constructive configuration.',
    pass_condition='Semantics really require strict earlier completion; time indices and identities match.',
    adverse='If edges merely mean useful_background or the course permits concurrent enrollment, the same topology/time is not a violation.',
    assessment='FAIL for schedule consistency under strict semantics; INAPPLICABLE under useful-background semantics',
    cheaper_sufficient_alternative='One joined table row or a direct source statement is sufficient at this scale.',
    cost_observation='Table/graph authoring and search costs not measured.'))

raw=[{'id':'a','runtime':0.4,'outcome':'success'},{'id':'b','runtime':0.5,'outcome':'success'},{'id':'c','runtime':2.0,'outcome':'failure'}]
selected=[r for r in raw if r['runtime']<1]
rate=lambda rows:Fraction(sum(r['outcome']=='failure' for r in rows),len(rows))
cases.append(dict(id='VIS-X05',kind='EXECUTED_FINITE_FILTER_RECONSTRUCTION',title='A recoverable view can reveal selective evidence',
    properties=['VIS-P05','VIS-P08','VIS-P12'],inputs={'raw':raw,'filter':'runtime < 1'},
    question='Does an accurate selected view warrant a claim about all observations?',
    comparator='Same underlying rows; selected-view summary versus source plus explicit filter state.',
    observed={'selected_ids':[r['id'] for r in selected],'selected_failure_rate':frac(rate(selected)),'all_failure_rate':frac(rate(raw))},
    warranted='The selected view is correct for its selection but does not warrant the unrestricted claim. Source plus filter permits exact reconstruction.',
    not_warranted='A reconstructible view may still use erroneous raw data or a bad question. No real successor trial or transfer gain occurred.',
    pass_condition='Claim scope matches selection; receiver can see material filtering and missingness.',
    assessment='FAIL for unrestricted zero-failure claim; PASS for reconstruction in this finite dataset',
    cheaper_sufficient_alternative='Compact text stating the filter and counts, with source rows, may be sufficient; no clickstream archive required.',
    cost_observation='No storage/access/training cost measured; retaining every action is not justified by this example.'))

threshold=5;value=3
cases.append(dict(id='VIS-X06',kind='EXECUTED_SCALAR_COMPARISON',title='Plain text is logically sufficient for a simple decision',
    properties=['VIS-P02','VIS-P03','VIS-P05','VIS-P07'],inputs={'value':value,'threshold':threshold,'rule':'value < threshold'},
    question='Is the value below the specified threshold?',comparator='Text, table and chart expose identical exact value, unit and rule.',
    observed={'answer':value<threshold},
    warranted='A short literal statement contains all information required by this finite task. Extra representation is not logically necessary.',
    not_warranted='No measured usability, preference or cost ranking among representations.',
    pass_condition='No hidden distribution, missing data or other task-relevant dimension.',
    assessment='NONTRIGGER for added exploration; baseline sufficiency PASS',
    cheaper_sufficient_alternative='Value 3 is below threshold 5.',
    cost_observation='If any new representation adds positive construction/maintenance cost without a measured benefit, net-benefit justification remains absent.'))

output={'status':'EXECUTED','date':'2026-12-06','scope':'Constructed finite analytical witnesses only',
 'method':'Python standard library exact Fraction arithmetic and enumeration; no stochastic simulation or human/model measurement',
 'baseline_fairness':'Information, truth labels and decision rules held fixed except where the case explicitly demonstrates omitted information. Representation-use performance is UNKNOWN.',
 'cases':cases,
 'revision_trigger':'Reevaluate on changed semantics, payoff, missingness, reader operations, dataset or assessment instrument.'}
(P/'analytical-results.json').write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'executed_cases':len(cases),'scope':output['scope'],'results':[{'id':c['id'],'assessment':c['assessment']} for c in cases]},indent=2))
