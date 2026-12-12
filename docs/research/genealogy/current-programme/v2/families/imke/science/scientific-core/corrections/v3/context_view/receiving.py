#!/usr/bin/env python3
"""Actual bounded context/completion factorization and independent reverse uses.

Only literal input rows and already supplied C02 completion values are consumed.
No source truth, external population, physical chronology or authority is added.
"""
import argparse,copy,hashlib,itertools,json
from pathlib import Path

def encoded(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def q_boolean(rows):
 if any(x['snapshot'] is None or x['reversible'] is None for x in rows):raise ValueError('Boolean full-context q requires a literal completed context')
 return all(not x['snapshot'] or x['reversible'] for x in rows)
def witnesses(rows):return [r['id'] for r in rows if r['snapshot'] is True and r['reversible'] is False]
def q_evidence(rows):
 if witnesses(rows):return 'FALSE'
 if any(r['snapshot'] is None or (r['snapshot'] is True and r['reversible'] is None) for r in rows):return 'UNKNOWN'
 return 'TRUE_ON_FINITE_COMPLETE_REPRESENTED_CONTEXT_ONLY'
def table(rows):return copy.deepcopy(rows)
def fiber(states,view,question):
 rows=[{'state_id':s['id'],'pi':view(s),'q':question(s)} for s in states];loss=[]
 for a,b in itertools.combinations(rows,2):
  if a['pi']==b['pi'] and a['q']!=b['q']:loss.append({'left':a['state_id'],'right':b['state_id'],'same_pi':a['pi'],'left_q':a['q'],'right_q':b['q']})
 fibers={}
 for row in rows:fibers.setdefault(encoded(row['pi']),[]).append(row)
 return {'rows':rows,'nonempty_H':bool(states),'total_pi':len(rows)==len(states),'total_q':len(rows)==len(states),'fiber_count':len(fibers),'losses':loss,'factorizes':not loss,
   'decoder_on_pi_H':None if loss else [{'pi':v[0]['pi'],'q':v[0]['q']} for v in fibers.values()]}

def run(inp):
 raw=copy.deepcopy(inp['records']);current=[r for r in raw if r['version']==2];partial=[r for r in current if r['id']!='r3'];rank={r['id']:i for i,r in enumerate(raw)}
 selected=lambda rows:table(sorted([r for r in rows if r['version']==2],key=lambda r:rank[r['id']])[:2])
 boolean=[]
 for x in inp['original_C02']['completion_results']:
  value=x['unknown_reversible'];completed=[dict(r,reversible=value) if r['reversible'] is None else dict(r) for r in partial]
  boolean.append({'id':'C02_r5_'+str(value).lower(),'rows':completed,'existing_completion_value':value})
 evidence=[{'id':'C01_AVAILABLE_CONTEXT','rows':current},{'id':'C02_AVAILABLE_CONTEXT','rows':partial}]
 b=fiber(boolean,lambda s:selected(s['rows']),lambda s:q_boolean(s['rows']))
 e=fiber(evidence,lambda s:selected(s['rows']),lambda s:q_evidence(s['rows']))
 plus=fiber(evidence,lambda s:{'selected_rows':selected(s['rows']),'actual_available_counterexample_ids':witnesses(s['rows'])},lambda s:q_evidence(s['rows']))
 inspect_r3=lambda rows:[copy.deepcopy(r) for r in rows if r['id']=='r3']
 action_b=fiber(boolean,lambda s:{'selected_rows':selected(s['rows']),'inspect_r3_packet':inspect_r3(s['rows'])},lambda s:q_boolean(s['rows']))
 identity_b=fiber(boolean,lambda s:table(s['rows']),lambda s:q_boolean(s['rows']))
 first_two_ids=[r['id'] for r in raw[:2]]
 late=fiber(boolean,lambda s:table([r for r in s['rows'] if r['id'] in first_two_ids and r['version']==2]),lambda s:q_boolean(s['rows']))
 # The only Boolean maps from this actual singleton selected-view image are
 # the constant False and True decoders. Enumerate their concrete errors.
 decoders=[]
 for value in (False,True):decoders.append({'constant_answer':value,'failed_states':[x['state_id'] for x in b['rows'] if x['q']!=value],'exact_on_H':all(x['q']==value for x in b['rows'])})
 current_ids=[r['id'] for r in current];sel_ids=[r['id'] for r in selected(current)];pids=[r['id'] for r in partial]
 forwards={}
 def f(source,role,port,operand,output,consequence):
  forwards[source]={'source_owned_role':role,'CMP01_partial_port':port,'literal_source_operand':operand,'receiving_operation':'Bind this exact source-owned partial argument/interpretation constraint to the separately declared H/pi/q; execute the finite fiber test without requiring this source to supply the other arguments.','actual_output':output,'changed_consequence':consequence,'shared_results':['/boolean_completion_factorization','/evidence_status_factorization'],'source_is_complete_receiver':False}
 f('A1:DB-07','Actual version=2 compatibility predicate','carrier/scope restriction',{'current_ids':current_ids,'excluded_historical_ids':[r['id'] for r in raw if r['version']!=2]}, {'H_boolean_row_ids':[r['id'] for r in boolean[0]['rows']],'pi_ids':sel_ids,'factorizes':b['factorizes']},'The formal query and view operate on the same actual version-2 scope; compatible selected rows still lose the full implication distinction.')
 f('A1:IR-02','Actual fixed ranking and top-two selection','representation ordering',{'ranked_ids':[r['id'] for r in raw],'top_two':[r['id'] for r in raw[:2]]}, {'selected_full_rows':selected(current),'identical_pi_in_both_completions':b['rows'][0]['pi']==b['rows'][1]['pi'],'factorizes':b['factorizes']},'The actual ranking places the decisive/unknown rows outside the retained view; no exact Boolean evaluator of that singleton view image exists on the two supplied completions.')
 f('A1:IR-05','Actual selected coverage gap and incomplete judgment boundary','coverage/interpretation constraint',{'C01_current':current_ids,'selected':sel_ids,'C02_available':pids,'unknown_ids':[r['id'] for r in partial if r['reversible'] is None]}, {'admissible_question_answers':[x['q'] for x in b['rows']],'epistemic_status':q_evidence(partial),'selected_complete_scope_claim':False},'The selected view is not treated as the complete carrier or an exhaustive judgment set; both original completions remain live.')
 f('A1:IR-07','Actual signed evidence surviving truncation','received representation',{'selected_full_rows':selected(current),'omitted_current_ids':[r['id'] for r in current if r['id'] not in sel_ids]}, {'received_view':b['rows'][0]['pi'],'lost_q_pair':b['losses'][0]},'The same actually received complete row content supports opposite full completion answers; omitted r5 stays unknown in the observed source.')
 f('A1:IR-08','Actual current applicability of version-2 rows','current task scope',{'task_version':2,'eligible_ids':current_ids,'historical_r1_excluded':True}, {'question_scope':'version-2 represented current rows','Boolean_completion_answers':[x['q'] for x in b['rows']],'operational_authority':'NOT_ASSESSED'},'Current scope eligibility supplies a genuine argument but does not make the selected view sufficient for the task or establish authority.')
 f('A1:AR-08','Preserved historical r1 versus the version-2 question','historical/current interpretation distinction',{'historical_record_preserved':copy.deepcopy(raw[0]),'current_question':inp['original_C01']['question']}, {'historical_record_retained':True,'historical_record_enters_current_pi':any(r['id']=='r1' for r in selected(current)),'q_statuses':[x['q'] for x in e['rows']]},'Historical identity is retained while the actual current scope is bound; FALSE/UNKNOWN concern evidence availability, not a fabricated historical event or changed world fact.')
 f('A1:CI-01','Actual qualify-then-refill product','selected view pi',{'late_filter_ids':inp['original_C01']['truncate_then_qualify'],'qualify_refill_ids':inp['original_C01']['qualify_with_refill']}, {'selected_view':selected(current),'selected_rows':len(sel_ids),'late_filter_rows':len(inp['original_C01']['truncate_then_qualify']),'factorizes':b['factorizes']},'Refill retains its real 1-to-2 candidate-coverage improvement; the resulting view still fails the fixed full implication question.')
 f('A1:DB-05','No known-negative witness without a closed-world completeness warrant','truth/unknown interpretation constraint',{'known_negative_ids':witnesses(partial),'unknown_ids':[r['id'] for r in partial if r['reversible'] is None]}, {'q_evidence':'UNKNOWN','q_boolean_completions':[x['q'] for x in b['rows']],'observed_negative_r5':False,'q_is_total_on_declared_carrier':True},'An unknown observed cell is not replaced by false; the existing false/true completions instead supply distinct total Boolean evaluations, and UNKNOWN is a separate total evidence-status value.')
 f('A1:IR-09','Actual incomplete inquiry receipt','evidence-status/reentry constraint',{'source_question':inp['original_C02']['question'],'necessary':inp['original_C02']['necessary'],'possible':inp['original_C02']['possible']}, {'received_status':'UNRESOLVED','mathematical_factorization_test_executable':True,'Boolean_factorizes':b['factorizes'],'global_STOP_claim':False},'An unresolved inquiry is a real input to the scoped status question, not absence of a question or refusal to test the view; no exhaustive or economic stopping claim follows.')
 f('A1:DB-13','Actual single named implication workload','required question q',{'question':inp['original_C01']['question'],'source_workload_current_ids':current_ids}, {'Boolean_q_values':[x['q'] for x in b['rows']],'evidence_q_values':[x['q'] for x in e['rows']],'complete_theory_required':False},'Question sufficiency is checked for this one task; requiring an entire theory or universal query equivalence would incorrectly exclude the actual workload contribution.')
 f('A1:IR-10','Actual direct counterexample inspection action','available refinement/discriminator',{'C01_inspect_r3_packet':inspect_r3(current),'C02_inspect_r3_packet':inspect_r3(partial)}, {'evidence_status_after_actual_witness_augmentation':plus,'Boolean_completion_truth_after_inspect_r3':action_b,'forecast_or_cost_added':False},'The existing r3 packet distinguishes the two evidence states and supports a scoped status decoder; an unavailable r3 packet does not resolve the C02 r5 completion ambiguity. No new observation or acquisition forecast is invented.')
 # Independent reverse operations receive CMP01's pre-existing native criterion,
 # not a relabelled return of the original C01/C02 result.
 source_criterion=inp['native_records']['A2:CMP-01']['full_native_record']['evolved_statement']
 reverses={}
 def rev(target,op,output,consequence):reverses[target]={'independent_A2_product':source_criterion,'source_product_kind':'Native question-sufficiency criterion predating this receiving, not the returned A1 source result','distinct_A1_receiving_operation':op,'actual_output':output,'changed_consequence':consequence}
 rev('A1:IR-02','Use CMP01 to evaluate the exact-answer coverage claim of the actual candidate ranking/selected view; enumerate every Boolean decoder on its actual singleton image.',{'decoder_candidates':decoders,'exact_decoder_exists':any(d['exact_on_H'] for d in decoders),'ranking_unchanged':[r['id'] for r in raw],'score_calibration_or_method_superiority':'NOT_INFERRED'},'The ranking remains a candidate producer; its selected view cannot be advertised as an exact full-question answer source on the supplied carrier, regardless of downstream deterministic decoding.')
 rev('A1:IR-05','Validate whether an exact full-question assessment may be certified from the supplied judged/selected rows; apply the independent fiber criterion as the coverage certificate, with metrics/method ordering unassessed.',{'coverage_certificate_for_exact_full_q':b['factorizes'],'admissible_gold_answers':[x['q'] for x in b['rows']],'certificate_counterexample':b['losses'],'metric_or_method_order':'NOT_EVALUATED'},'The assessment cannot receive an exact-answer coverage certificate from this judged view. This is a precise partial evaluation constraint, not a new AP score, comparison ranking or return of UNKNOWN as a new source product.')
 claims=[]
 for proposed in (False,True):claims.append({'proposed_full_implication_answer':proposed,'selected_support_ids':sel_ids,'entailed_on_H':all(x['q']==proposed for x in b['rows']),'countermodel_ids':[x['state_id'] for x in b['rows'] if x['q']!=proposed]})
 rev('A1:IR-07','Check the reader support map for each categorical full-question answer against the independently supplied CMP01 exact-decoding condition.',{'reader_claim_checks':claims,'safe_received_status':'UNKNOWN','new_document_or_external_observation':False},'Both categorical answers from the selected support fail an explicit countermodel check; the receiving episode must retain uncertainty or receive a distinguishing actual source packet.')
 rev('A1:CI-01','Apply the independent question-sufficiency feasibility criterion to both actual late-filter and qualify/refill candidate outputs.',{'late_filter_view_sufficient':late['factorizes'],'qualify_refill_view_sufficient':b['factorizes'],'coverage_improvement_preserved':{'before':inp['original_C01']['truncate_then_qualify'],'after':sel_ids},'refill_still_retained':True},'Retain the constructive refill improvement while refusing an unwarranted task-completion certificate for either view. This adds a receiving criterion without demanding that selection alone prove the whole task.')
 rev('A1:DB-05','Validate the asserted negative-entailment warrant “no selected counterexample, therefore the full implication is true” using CMP01’s independently supplied exact-question condition.',{'negative_warrant_valid':all(x['q'] is True for x in b['rows']),'warrant_countermodel_ids':[x['state_id'] for x in b['rows'] if x['q'] is False],'world_proposition_status':'UNKNOWN','known_observed_negative_witnesses':witnesses(partial)},'The warrant is false while the world-proposition truth remains unknown on the partial input; these are not relabelled as the same truth value.')
 rev('A1:IR-09','Apply the independent exact-decoding criterion to the “adequately answered from current selected evidence” stopping premise.',{'adequately_answered_as_exact_Boolean':b['factorizes'],'inquiry_disposition':'UNRESOLVED','selected_STOP_or_optimal_action':'NOT_SELECTED_WITHOUT_PROPORTIONALITY_AND_COST_PREMISES','reentry':'An actual packet distinguishing the live completion answers, changed task/coverage, or independent inquiry constraints.'},'The exact-answer stopping premise fails by a finite source-bound argument; the receiver retains an unresolved question and reentry route without inferring that further inquiry is globally required or economically preferable.')
 rev('A1:DB-13','Apply CMP01 as a semantic-feasibility screen before any cost ranking of the actual selected-view versus full-source access alternatives, keeping the two q contracts separate.',{'selected_only_exact_Boolean_plan_feasible':b['factorizes'],'full_completed_context_exact_Boolean_plan_feasible_if_input_available':identity_b['factorizes'],'full_C02_completion_observed':False,'full_partial_context_status_query_can_return_UNKNOWN':q_evidence(partial),'cost_preference':'UNRESOLVED; no total cost model supplied'},'The selected-only exact Boolean plan is excluded on correctness; full completed-data availability and all setup/maintenance costs remain independent. A cheaper plan is not accepted by comparing different answer contracts.')
 rev('A1:IR-10','Apply CMP01 to the information supplied by the existing inspect-r3 action on the actual C02 completion alternatives.',{'C01_actual_inspect_r3_packet':inspect_r3(current),'C02_action_packets':[{'state':s['id'],'packet':inspect_r3(s['rows'])} for s in boolean],'action_resolves_C02_Boolean_question':action_b['factorizes'],'conditional_evidence_status_refinement_available':plus['factorizes'],'chosen_policy_or_expected_benefit':'NOT_INFERRED'},'The available C01 counterexample is preserved, but an unavailable r3 packet is not treated as a resolving C02 action. The criterion supplies this feasibility constraint without invented forecasts, costs or new evidence.')
 for target,stop in {
  'A1:DB-07':'The actual H, pi and q and the native CMP01 criterion are present. This construction does not supply a separately interpreted joined-record relation, matching key or cross-scope join whose acceptance changes under that criterion. Returning the A1 version=2 compatibility predicate would be an echo; a binding from the loss criterion to a particular join duty is still needed.',
  'A1:IR-08':'The factorization criterion and actual selected view exist, but this lane binds no additional temporal/item-applicability operation supplied by CMP01. Both C02 completions have the same version-2 eligibility. Returning that A1 eligibility or calling a selected-view loss a changed temporal condition would not be independent reverse credit.',
  'A1:AR-08':'The FALSE/UNKNOWN evidence-state distinction is real and typed. It does not supply a new physical chronology, changed factual applicability or authority basis for an archival present-use assessment. In particular, unavailability of r3 is not evidence that the historical version-2 counterexample became false or inapplicable. A distinct archival receiving operation is not established by returning the A1 historical/current distinction.'}.items():reverses[target]={'independent_A2_product_available':source_criterion,'available_carriers_and_questions_acknowledged':True,'status':'examined_unresolved','specific_missing_binding':stop,'actual_operation':'Check the available A2 criterion against the concrete A1 receiver input duty and preserve the missing duty-specific interpretation instead of inferring source absence.','actual_output':'NO_DISTINCT_CONSEQUENTIAL_REVERSE_RECEIVING_BOUND_IN_THIS_LANE'}
 checks={
  'C01_actual_refill_reproduced':sel_ids==inp['original_C01']['qualify_with_refill'],
  'C01_actual_counterexample_preserved':witnesses(current)==inp['original_C01']['explicit_counterexample_query'],
  'C02_actual_negative_list_preserved':witnesses(partial)==inp['original_C02']['explicit_negative_witnesses'],
  'C02_existing_completion_answers_preserved':[x['q'] for x in b['rows']]==[x['implication'] for x in inp['original_C02']['completion_results']],
  'literal_unknown_retained':next(r for r in raw if r['id']=='r5')['reversible'] is None,
  'same_full_selected_rows_in_boolean_carrier':b['rows'][0]['pi']==b['rows'][1]['pi'],
  'Boolean_q_distinction':b['rows'][0]['q']!=b['rows'][1]['q'],
  'warranted_FALSE_UNKNOWN_distinction':[x['q'] for x in e['rows']]==['FALSE','UNKNOWN'],
  'witness_refinement_has_scoped_status_decoder':plus['factorizes'],
  'unavailable_r3_does_not_resolve_r5_completion':not action_b['factorizes'],
  'complete_formal_input_can_answer_its_query':identity_b['factorizes'],
  'all_11_forward_roles_received':len(forwards)==11,
  'eight_independent_reverse_uses_three_stops':sum('distinct_A1_receiving_operation' in x for x in reverses.values())==8 and sum(x.get('status')=='examined_unresolved' for x in reverses.values())==3}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 return {'schema':'IMKE-S-v3-context-view-results-1','status':'BOUNDED_CONTEXT_VIEW_RECEIVING_EXECUTED','Boolean_carrier':boolean,'evidence_state_carrier':evidence,'boolean_completion_factorization':b,'evidence_status_factorization':e,'actual_witness_status_refinement':plus,'unavailable_r3_action_completion_test':action_b,'full_completed_context_control':identity_b,'late_filter_control':late,'all_singleton_view_Boolean_decoders':decoders,'forward_receiving':forwards,'reverse_receiving':reverses,'checks':checks,'evidence_ceiling':'Author finite calculation from the existing S rows and existing C02 completions. No newly observed source, new physical chronology, external completeness, authority, probability, cost forecast or general novelty is supplied. One shared construction serves several distinct partial source roles.','scientific_acceptance':False}

def main():
 a=argparse.ArgumentParser();a.add_argument('--inputs','--input',dest='inputs',type=Path,default=Path(__file__).with_name('INPUTS.json'));a.add_argument('--output',type=Path,default=Path(__file__).with_name('RESULTS.json'));p=a.parse_args();x=run(json.loads(p.inputs.read_text()));x['input_sha256']=hashlib.sha256(p.inputs.read_bytes()).hexdigest();p.output.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n');print(json.dumps({'status':x['status'],'forward_receivings':len(x['forward_receiving']),'reverse_material_uses':8,'reverse_stops':3,'checks':len(x['checks'])}))
if __name__=='__main__':main()
