"""Portable affected semantic discriminators. No constituent suites are executed."""
from pathlib import Path
from fractions import Fraction as F
import json, hashlib
from db15_receiving import receive_db15, MEMBERS, OPERANDS

HERE=Path(__file__).resolve().parent
checks=[]
def check(name,passed,before,after,limit):
    if not passed: raise AssertionError(name)
    checks.append({'id':name,'pass':True,'before':before,'after':after,'scientific_limit':limit})
def values(s): return receive_db15('A3:'+s)[0]['received_values_and_operation']

same=F(4,5); independent=1-(1-F(4,5))**2
check('QF02-C01-purpose-authority-cost-do-not-bind-dependence',same==F(4,5) and independent==F(24,25),
      {'qualifications':OPERANDS['non_operand_discriminator']['invariant_qualifications'],'same_generic_output_under_both_completions':True},
      {'same_event_union':str(same),'independent_events_union':str(independent),'conclusion':'Event completions differ while purpose, authority and horizon statements remain fixed.'},
      'Independent completion is an alternative model, not evidence that the actual sources are independent. No probability is required to retain a genuine qualitative restriction.')
check('QF02-C02-three-unresolved-products',all(values(s)['current_product_material_credit'] is False for s in ['DSR-P05','KM-P10','KM-P14']),
      'All three were marked material through generic k/u field substitution.',
      'Each now has an explicit missing bound operand and appropriate surviving destinations.',
      'Unresolved is not impossibility, and low evaluator quality is not proof of statistical dependence.')

r=values('DSR-P03'); q=values('DSR-P06'); t=values('DSR-P09')
check('QF02-C03-W03-root-and-unobserved-control',r['fit_cells']==4 and r['distinct_observation_roots']==2 and q['distinct_after_outcomes']==1 and t['independent_replication_added_by_second_representation'] is False,
      'Intervention distinctions and rationale chronology were merely relabeled.',
      {'fit':r,'joint_intervention':q,'trace':t},
      'All three mappings consume one shared stipulated W03 witness. Row distinction does not imply statistical independence; no isolated causal effect is identified.')

r=values('VIS-P03')
check('QF02-C04-source-experiment-and-overlap',r['received_participant_count']==82 and r['independent_replication_added_by_restating_E01'] is False,
      'Task/population/encoding labels were presented as a dependence operand.',r,
      'Inherited source receipt only; no participant covariance, raw-response reanalysis or current encoding effect.')
r=values('VIS-P06')
check('QF02-C05-joint-positive-control',r['probabilities']=={'aligned':'1','opposed':'1/2'} and r['choose_A']=={'aligned':True,'opposed':False} and r['marginals_equal'],
      'Substantive positive control existed but generic output did not carry the actual lists.',r,
      'Exact stipulated joint worlds; no empirical calibration or visual-performance result.')
r=values('VIS-P07'); t=values('VIS-P10')
check('QF02-C06-event-partition-and-metric-transport',all(x['change_partition'] and x['disjoint'] and x['error_balance'] for x in r['paired_truth_rows']) and not t['transport_operation']['identity_valid'],
      'Endpoint or modality phrases were treated as dependence restrictions.',{'outcome_operation':r,'transfer_operation':t},
      'Four logically possible rows receive no arbitrary uniform probability. Both properties share VIS-X03; event algebra constrains a measure if subsequently supplied.')
r=values('VIS-P12')
check('QF02-C07-view-overlap-not-new-evidence',r['description_occurrences']==5 and r['source_row_roots']==['a','b','c'] and r['selected_failure_rate']=='0' and r['whole_table_failure_rate']=='1/3',
      'Selected view state was named without a row/root or filtering operation.',r,
      'Descriptive ratios on existing finite rows, not calibrated uncertainty or independent samples.')
r=values('KM-P07')
check('QF02-C08-common-source-qualitative-control',r['independent_confirmation_from_agreement_alone']=='UNSUPPORTED' and not r['numeric_calibration_required_for_this_restriction'],
      'Existing qualitative control is substantive.',r,
      'No invented common root is asserted as observed. An admissible common-source completion blocks an unqualified independence claim; different roots alone are still insufficient.')
r=values('KM-P11')
check('QF02-C09-selection-conditioned-evidence',r['P_A']=='3/4' and r['P_A_and_S']=='3/4' and r['independence_product']=='9/16' and r['P_A_given_S']=='1' and not r['A_and_selection_independent'],
      'Success-selection/evaluator configuration was merely a field name.',r,
      'This is a new receiving calculation on preserved S-IK-X01 rows, not a new empirical memory experiment. A new held-out test could add information.')
r=values('KM-P12')
check('QF02-C10-workplace-root-units',r['new_studies_added_by_A3_and_S_restatements']==0 and r['raw_worker_chat_map']=='NOT_RECEIVED',
      'Sampling dimensions were not operationally received.',r,
      'Worker-level dependence and missing outage outcomes remain unknown; no .8 workplace confidence is assigned.')
r=values('C-P01')
check('QF02-C11-conditional-error-positive-control',r['P_error']=='1/25' and r['costs']=={'cache_numerical_error':'3','checked':'4','fresh':'6'} and not r['conditional_product_requires_independence'],
      'Valid event distinction existed but the generic product ended at a lifecycle policy statement.',r,
      'p*q is a conditional identity, not unconditional independence. Without unchanged-correct, the other total-probability term is required.')
r=values('C-P03')
check('QF02-C12-CW06-alternate-native-branch',r['distinct_response_occurrences']==3 and r['criterion_judgments']==24 and r['conditionally_independent_errors']=='NOT_ESTABLISHED',
      'Lifecycle horizon and costs were falsely presented as event dependence.',r,
      'Existing observations retained; no fresh trial, rescoring, model independence, population equivalence or generalized format effect.')
check('QF02-C13-DB15-to-DSRP05-independent-positive-control',same==F(4,5) and independent==F(24,25),
      'Existing forward material control supplied actual source event and probability.',
      {'same_event_answer':str(same),'invalid_independent_copy_answer':str(independent),'direction':'A1:DB-15 -> A3:DSR-P05','retained':True},
      'The source event probability is stipulated. The direction remains material even though purpose/timing -> DB-15 is unresolved.')
statuses={s:m['new_status'] for s,m in MEMBERS.items()}
check('QF02-C14-complete-causal-population',len(statuses)==16 and sum(v=='material' for v in statuses.values())==13 and sum(v=='examined_unresolved' for v in statuses.values())==3,
      {'material':16,'selection':'Exact reviewed causal population'},statuses,
      'Counts reconcile authored decisions; they do not establish scientific correctness or independent acceptance.')
raw=OPERANDS['VIS-X05']['inputs']['raw']; selected=[r for r in raw if r['runtime']<1]
combined=selected+raw; by_root={r['id']:r for r in combined}
naive=F(sum(r['outcome']=='failure' for r in combined),len(combined))
correct=F(sum(r['outcome']=='failure' for r in by_root.values()),len(by_root))
direct=F(sum(r['outcome']=='failure' for r in raw),len(raw))
construction={'id':'S-QF02-X01','source_rows':raw,'selected_rows':selected,
 'two_receiving_questions':{'selected_runtime_lt_1_failure_fraction':'0','full_source_failure_fraction':str(direct)},
 'combined_description_fraction':str(naive),'root_grouped_fraction':str(correct),'direct_source_fraction':str(direct),
 'composition':'Receive source-to-view row map; retain selection predicate in the claim; combine overlapping descriptions by original row identity; choose the declared population before forming a descriptive fraction.',
 'removal_controls':{'without_row_identity':'Combining view and source occurrences yields 1/5 instead of 1/3 for the full-source task.',
   'without_population_condition':'The selected zero-failure statement is falsely generalized beyond runtime<1.',
   'without_source_access':'Deduplicating a,b alone cannot recover missing c; full-source rate remains unknown unless missing outcomes are supplied.',
   'without_claimed_combination':'No DB-15 operation is required merely to retain a view.'},
 'independent_premises':['Literal row identities and source completeness.','Declared population and filter meanings.','No inference of independent sampling from distinct row IDs.'],
 'cheap_alternative':'Read the original three-row table directly: same 1/3, no extra view/lineage infrastructure.',
 'scientific_newness':{'inherited_foundation':'Selection, overlap, provenance and descriptive counting are inherited.',
  'useful_scoped_composition':'Yes: it distinguishes population conditioning from repeated-description counting on the already admitted view.',
  'relative_to_IMPLEMENTAUDIT':'New explicit receiving operation and 1/5-versus-1/3 joined example; S-IK-X01 already subsumes the generic mechanism.',
  'wider_novelty':'Not claimed; no novel property or three-lineage necessity.'},
 'resources':'Three source rows, two selected rows and their join inspected. All preparation, mapping, review, maintenance and owner costs remain outside those row counts; no measured net saving.'}
check('QF02-C16-constructive-overlap-and-selection',naive==F(1,5) and correct==direct==F(1,3),
      'The source view has zero selected failures; overlapping descriptions were not previously joined at this repaired receiving interface.',construction,
      'Two-lineage bounded composition and direct-table alternative, not a new general probability law or empirical rate estimate.')
(HERE/'QF02-CONSTRUCTION.json').write_text(json.dumps(construction,indent=2,ensure_ascii=False)+'\n')
if (HERE/'QF02-REPLAY-RECONCILIATION.json').exists():
    rr=json.loads((HERE/'QF02-REPLAY-RECONCILIATION.json').read_text())
    check('QF02-C15-affected-only-generator-replay',len(rr['files']['contracts.json']['changed_ids'])==16 and len(rr['files']['pair-accounting.json']['changed_ids'])==3 and rr['all_opposite_contracts_unchanged'] and rr['semantic_operands_unchanged'],
          rr['before_summary'],rr['after_summary'],
          'Mechanical localization check: exactly sixteen receiving contracts change, three statuses change, sixteen opposites remain identical; scientific validity comes from individual receiving arguments.')
result={'status':'AUTHOR_AFFECTED_CHECKS_PASS','independent_terminal_acceptance':False,'checks':checks,
        'program_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'operands_sha256':hashlib.sha256((HERE/'QF02-OPERANDS.json').read_bytes()).hexdigest(),
        'new_empirical_trials':0,'constituent_suite_reruns':0,'scope':'QF02 actual receiving and counterexamples only'}
(HERE/'QF02-CHECK-RESULTS.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'status':result['status'],'checks':len(checks),'material':13,'unresolved':3,'independent_acceptance':False}))
