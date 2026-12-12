#!/usr/bin/env python3
"""Bounded v3 receiving of literal native products; no native suite is rerun."""
import hashlib, json
from itertools import combinations
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent
I=json.loads((P/'INPUTS.json').read_text())
prod={x['source']:x for x in I['producers']}
C={k:v['value'] for k,v in I['cases'].items()}
S=C['S_results']; SI=C['S_inputs']; O=C['other_inputs']; OR=C['other_results']; G=C['graph_inputs']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False)
def envelope(H,pi,q):
    assert H and set(H)==set(pi)==set(q)
    fibers={}
    for h in H:fibers.setdefault(canon(pi[h]),[]).append(h)
    answers={}
    for v,hs in fibers.items():
        unique={canon(q[h]):q[h] for h in hs}
        a=list(unique.values())
        answers[v]={'members':hs,'possible_answers':a,'certain_single_answer':a[0] if len(a)==1 else None,'status':'DETERMINATE' if len(a)==1 else 'UNKNOWN_EXACT_ANSWER'}
        if all(isinstance(x,bool) for x in a):
            answers[v].update(certain_true=all(a),possible_true=any(a),certain_false=not any(a),possible_false=not all(a))
    E={h:answers[canon(pi[h])]['possible_answers'] for h in H}
    losses=[[a,b] for i,a in enumerate(H) for b in H[i+1:] if pi[a]==pi[b] and q[a]!=q[b]]
    return {'H':H,'pi':pi,'q':q,'fibers':answers,'exact_answer_losses':losses,'epistemic_envelope_question':E,'envelope_factors':all(E[a]==E[b] for a in H for b in H if pi[a]==pi[b]),'scope':'Allowed modeled alternatives only; no external-world completeness is inferred.'}
def constant_env(H,q,value='received partial state'):return envelope(H,{h:value for h in H},q)
def out(s):return prod['A2:'+s]['actual_source_output']

R={'schema':'IMKE-S-v3-residual-receiving-results-v1','role':'Author finite scientific receiving, not independent scientific acceptance','inputs_sha256':sha(P/'INPUTS.json'),'code_sha256':sha(P/'receiving.py'),'DB05':{},'DB02':{},'DB08':{},'DB13':{},'DB14':{},'DB11':{},'C01':{},'DB09':{},'AR04':{},'AR05':{},'checks':[]}
worlds=[x['id'] for x in C['diagnosis_inputs']['composite_fixture']['hypotheses']]
yes=next(x['yes'] for x in C['diagnosis_inputs']['composite_fixture']['diagnostic_queries'] if x['id']=='is_both')
qboth={h:h in yes for h in worlds}
weak=out('DIA-P01')['weak_input0_output1'];strong=out('DIA-P01')['strong_input0_output1']
for sid in ['DIA-P01','DIA-P02']:
    R['DB05'][sid]={'weak':constant_env(weak,{h:qboth[h] for h in weak}),'strong':constant_env(strong,{h:qboth[h] for h in strong}),'negative_warrant':'is_both is false throughout the declared strong model; weak model permits it. This is a local model-relative assertion, not proof of the actual fault.'}
for sid in ['DIA-P03','DIA-P08']:
    h=out(sid).get('returned_H',out(sid).get('H'))
    R['DB05'][sid]={'returned_answer_class':constant_env(h,{x:qboth[x] for x in h}),'all_compatible_weak':constant_env(weak,{x:qboth[x] for x in weak}),'omitted_compatible_case':sorted(set(weak)-set(h)),'negative_warrant_over_full_weak_model':False,'reason':'Completeness for subset-minimal outputs is not completeness of the compatible-world carrier needed for this negative query.'}
x=out('DIA-P04');h=x['H'];ranked=max(h,key=lambda a:Fraction(x['posterior'][a]))
R['DB05']['DIA-P04']={'query_definition':'Is the realized modeled fault set the supplied top-ranked candidate AC? Candidate IDs denote the native fault sets.','envelope':constant_env(h,{a:a==ranked for a in h}),'top_candidate':ranked,'posterior_mass_sum':str(sum(Fraction(v) for v in x['posterior'].values())),'negative_or_positive_certainty_from_rank':False,'ceiling':'Positive support for alternative fault sets prevents identification by the ranking; no external probability calibration is performed.'}
x=out('DIA-P05')
R['DB05']['DIA-P05']={'trusted_minimal_class':constant_env(x['trusted_H'],{h:h=='S' for h in x['trusted_H']}),'revisable_minimal_class':constant_env(x['revisable_H'],{h:h=='S' for h in x['revisable_H']}),'stipulated_true_case':x['stipulated_actual_fault'],'trusted_class_covers_true_case':x['truth_in_trusted_H'],'negative_warrant_about_physical_sensor_from_trusted_output':False,'scope':'Minimal explanation classes and the separately stipulated S counterexample; no completion of an unreceived full fault universe.'}
R['DB05']['DIA-P06']={'query':constant_env(worlds,qboth),'conditional_after_yes':constant_env(yes,{h:qboth[h] for h in yes}),'strong_class_already_settles_boolean_question':constant_env(strong,{h:qboth[h] for h in strong}),'query_execution':'A typed deterministic query is available in the model; no physical query has been executed.'}
x=out('DIA-P07')['question_values']
R['DB05']['DIA-P07']={'envelope':envelope(worlds,O['composite_alarm'],x),'task':'Exact modeled identity, not merely presence of some fault.'}
for sid in ['DIA-P09','DIA-P12']:
    h=out(sid)['H']; q=out('DIA-P09')['condition_question']
    R['DB05'][sid]={'envelope':envelope(h,out('DIA-P09')['observed_final_value'],q),'normal_observation_entails_no_both_fault':False,'ceiling':'The supplied two-case normality countermodel is received; no virtual-suspect algorithm is inferred.'}
x=out('DIA-P10');h=list(x['predicted_values'])
R['DB05']['DIA-P10']={'before':envelope(h,out('DIA-P09')['observed_final_value'],out('DIA-P09')['condition_question']),'candidate_view':envelope(h,x['predicted_values'],out('DIA-P09')['condition_question']),'actual_measurement_status':'NOT_PERFORMED','consequence':'Predicted intermediate value1 would rule out both_failed within this two-case model; value0 would identify it. The present final-output observation does neither.'}
x=out('DIA-P11');h=x['support_H']
R['DB05']['DIA-P11']={'joint_query_definition':'Both named components a and b are faulty; native support contains the mutually exclusive single-fault states a and b.','joint_envelope':constant_env(h,{a:False for a in h}),'identity_envelope':constant_env(h,{a:a for a in h}),'native_joint_probability':x['joint_probability_of_top_two'],'scope':'Negative joint query warranted only for the explicitly supplied support model. Suspicion order does not settle realized identity. QF02 dependence science is preserved, not re-investigated.'}
x=out('DIA-P13');h=list(x)
R['DB05']['DIA-P13']={'observation_only':envelope(h,{a:x[a]['observation'] for a in h},{a:x[a]['diagnosis'] for a in h}),'versioned':envelope(h,{a:[a,x[a]['observation']] for a in h},{a:x[a]['diagnosis'] for a in h}),'scope':'Completions of omitted result-context metadata; no new claim of physical diagnostic certainty.'}
f=OR['OP04']['fault_question']
R['DB05']['INCIDENT']=envelope(f['domain'],f['pi'],f['q'])
R['DB05']['INCIDENT']['interpretation']='Both explicitly intended f/o cases complete the partial Incident=true record. No completeness claim about all real incidents is made. The two actual countermodels already refute either forced fault polarity.'
R['DB05']['MODULE']={'M':constant_env(['A_empty','A_contains_a'],{'A_empty':False,'A_contains_a':True}),'T_entails_exists_A':True,'M_entails_exists_A':False,'M_entails_not_exists_A':False,'construction':'One nonempty domain {a}; A={} and A={a} are two literal models of the native empty module. A(a) in native T entails existence directly. These two countermodels suffice for non-entailment; no finite approximation of arbitrary OWL completeness is claimed.','native_source':O['module_query_case']}
occ=SI['C04']['occurrences'];h=list(occ)
R['DB05']['OCCURRENCE']=envelope(h,{a:occ[a]['content'] for a in h},{a:occ[a]['role']=='approved' for a in h})
R['DB05']['OCCURRENCE']['interpretation']='The object identities are the existing two activity-defined occurrences. A content-only partial record cannot select their different approval answers. The possible-answer envelope is exact at this declared two-occurrence domain.'

R['DB02']['ONTOLOGY_ALIGNMENT']={'formal_satisfiable':O['ontology_models']['wrong_equivalence_satisfiable'],'formal_models':O['ontology_models']['mapping_models'],'intended_cases':OR['OP04']['meanings'],'equivalence_on_intended_cases':OR['OP04']['wrong_equivalence_truth'],'consequence':'PASS for satisfiability does not PASS the intended-case preservation question; both supplied intended cases are excluded.'}
orig=S['S12-C05']['original'];joined=S['S12-C05']['rejoin']
def single_outcome(rows):
    m={}
    for meth,cond,outcome in rows:m.setdefault((meth,cond),set()).add(outcome)
    return {'valid':all(len(v)<=1 for v in m.values()),'violations':[{'key':list(k),'outcomes':sorted(v)} for k,v in m.items() if len(v)>1]}
R['DB02']['ONT-02']={'original':single_outcome(orig),'rejoined':single_outcome(joined),'background':'The independently supplied one-outcome constraint from S12-K12; no general physical deterministic-law assumption is added.'}
R['DB02']['MDE-03']={'law_results':S['S12-C04']['lens_laws'],'edit':S['S12-C04']['lawful_but_historically_unwarranted_edit'],'consequence':'The lawful edited view is not evidence that a new approval event was observed. No claim that approval never happened is made.'}
hard=out('GTS-05')['HardValid'];scores=out('GTS-06')['scores']
R['DB02']['GRAPH']={'hard_valid':hard,'goal_score_zero':{k:v==0 for k,v in scores.items()},'counterexamples':[k for k in hard if hard[k] and scores[k]!=0],'scope':'Modeled hard-admissibility versus goal attainment, not an observed physical failure.'}
R['DB02']['CMP-04']={'pair_witnesses':OR['OP13']['received_pair_witnesses'],'joint_witnesses':OR['OP13']['received_joint_witnesses'],'pairwise_valid_does_not_establish_joint_validity':bool(OR['OP13']['received_pair_witnesses']) and not OR['OP13']['received_joint_witnesses']}
for sid in ['DIA-P01','DIA-P02']:
    R['DB02'][sid]={'weak_admitted':weak,'strong_admitted':strong,'both_failed_weak':('both_failed' in weak),'both_failed_strong':('both_failed' in strong),'world_identification':'UNKNOWN; candidate admissibility is conditional on the supplied model and observation.'}
vals=S['S12-C03']['valuations_examined']; repairs=S['S12-C03']['subset_minimal_root_repairs']
def holds(root,v):return v['P'] if root=='a' else ((not v['P']) and (not v['Q'])) if root=='b' else v['Q']
repair_verdicts=[]
for removed in repairs:
    active=[x for x in ['a','b','c'] if x not in removed]
    models=[v for v in vals if all(holds(x,v) for x in active)]
    repair_verdicts.append({'disabled':removed,'active':active,'consistent':bool(models),'models':models,'external_truth':'NOT_ESTABLISHED'})
R['DB02']['REPAIRS']={'native_formulas':S['S12-C03']['root_formulas'],'verdicts':repair_verdicts,'historical_records_preserved':True}
R['DB02']['DIA-P05']={'trusted_model_admitted':out('DIA-P05')['trusted_H'],'stipulated_true_case':'S','true_case_in_admitted_class':False,'consequence':'The toy fixture supplies a direct distinction between admissibility under trusted-sensor premises and its separately stipulated actual fault.'}
R['DB02']['DIA-P08']={'complete_for':'subset-minimal output','returned':out('DIA-P08')['H'],'compatible_nonminimal_excluded':['both_failed'],'complete_for_all_compatible_weak_assignments':False}

R['DB08']['MIGRATION_VALIDATION']={'native_receiving':OR['OP09'],'consequence':'The finite old-name/new-display_name question is preserved by the declared mapping and repaired renderer. The unchanged renderer fails. No universal query equivalence is required.'}
R['DB08']['INCIDENT_CONVERSION']={'declared_input_fields':['component_fault','observation_invalid'],'declared_output_field':'Incident = component_fault OR observation_invalid','input_records':OR['OP04']['meanings'],'output_records':f['pi'],'historical_fault_question':f['q'],'losses':f['lost_pairs'],'sufficient_retained_residual':OR['OP04']['refined_question'],'consequence':'This explicit vocabulary/field conversion loses fault-versus-invalid meaning; the supplied validity feature preserves the named inquiry. A general arbitrary projection is not retyped as migration.'}
R['DB08']['CODEBOOK_INTERPRETATION']={'codes':S['S12-C08']['codes'],'original_decoder':S['S12-C08']['original_decoder'],'altered_decoder':S['S12-C08']['altered_decoder'],'expected':S['S12-C08']['original_decoded_approval_answers'],'altered':S['S12-C08']['altered_decoded_approval_answers'],'mismatches':[k for k in S['S12-C08']['codes'] if S['S12-C08']['original_decoded_approval_answers'][k]!=S['S12-C08']['altered_decoded_approval_answers'][k]],'information_loss_in_codes':False,'consequence':'An interpretation-changing reuse of retained codes fails the historical approval question. Keeping the original two-entry codebook is sufficient here.'}

cert=O['closure']['basis_comparison_certificate']
R['DB13']['CLOSURE']={'same_answer_domain_seeds':16,'DG_rule_count':cert['DG_rule_count'],'CDUB_rule_count':cert['CDUB_rule_count'],'DG_one_round_failures':cert['DG_parallel_one_round_failures'],'CDUB_one_round_failures':cert['CDUB_parallel_one_round_failures'],'DG_orders_successful':cert['DG_universally_successful_in_place_orders'],'DG_orders_total':len(cert['DG_all_six_in_place_orders']),'setup':{k:cert[k] for k in ['DG_order_verification_setup','basis_extraction_setup_operations','DG_index_setup_operations','closure_table_entries']},'workloads':cert['workloads'],'cost_boundary':cert['cost_boundary'],'consequence':'Filter out semantically inadequate evaluator/ordering choices before cost comparison; retain typed setup and per-query vectors. Fewer rules alone is not a faster correct closure implementation. No wall-time or lifecycle scalar is manufactured.'}
R['DB13']['FCA-01']={'native_fixture_direct_selected_rule_row_checks':O['snapshot']['direct_selected_rule_row_checks'],'native_fixture_exhaustive_closure_seed_count':O['snapshot']['exhaustive_closure_seed_count'],'native_fixture_unique_concept_count':O['snapshot']['unique_concept_count'],'direct_answers_only_named_implication':True,'warning':'These are different typed operations and outputs, not interchangeable time units. Full theory construction adds an unrequired output for the selected rule; actual total costs remain unknown.'}
R['DB13']['CMP-06']={'task':S['S12-C01']['question'],'current_rows':4,'direct_counterexample':S['S12-C01']['explicit_counterexample_query'],'performed_row_visits':S['S12-C01']['row_visits_direct_scan'],'conclusion':False,'comparison':'For this exact refutation task, the already available r3 is sufficient. Complete-theory discovery is not a prerequisite; no cost or successful execution of a new broad exploration is invented.'}
qc=C['query_cost'];pc={}
for regime in ['original_costs','all_unit_costs']:
    pc[regime]={}
    for name,x in qc[regime]['policies'].items():pc[regime][name]={k:v for k,v in x.items() if k in ['mean_stipulated_cost_exact','worst_stipulated_cost','all_identified']}
R['DB13']['DIAGNOSIS_POLICIES']={'assumptions':qc['assumptions'],'comparisons':pc,'unknowns':qc['unknowns'],'finding':qc['finding'],'consequence':'All costs belong to the same declared identification task. The cheap cost-aware control attains the exact-policy result here; this does not measure optimizer or lifecycle benefit.'}
repair=G['repair']
R['DB13']['GRAPH_REPAIR']={'hard_valid':hard,'goal_score_zero':{k:v==0 for k,v in scores.items()},'plans':{k:{a:v for a,v in repair[k].items() if a in ['score','path','path_with_same_rule','meter','complete_for','branches_including_baseline','meaning']} for k in ['strict_greedy','bounded_initial_worsening','finite_global_control']},'consequence':'The hard-valid strict greedy terminal has score2; bounded initial worsening and the exact four-assignment control both reach score0. Whole/local operation meters and feasibility are distinct. No scalar net benefit or broad search superiority follows.'}

rows=SI['C01']['records'];current=[r for r in rows if r['version']==2]
def counter(r):return None if r['snapshot'] and r['reversible'] is None else bool(r['snapshot'] and r['reversible'] is False)
def evaluate(rs):
    ce=[r['id'] for r in rs if counter(r) is True];un=[r['id'] for r in rs if counter(r) is None]
    return {'counterexamples':ce,'unknown_cells':un,'implication':'FALSE' if ce else ('UNKNOWN' if un else 'TRUE_ON_THIS_CLOSED_ROW_SET')}
selected=[r for r in rows if r['id'] in S['S12-C01']['qualify_with_refill']]
without_r3=[r for r in current if r['id']!='r3']
query_hits=[];unknown=[];visits=0
for r in rows:
    visits+=1
    if r['version']!=2:continue
    a=counter(r)
    if a is True:query_hits.append(r['id'])
    if a is None:unknown.append(r['id'])
    if len(query_hits)==2:break
R['C01']={'source_records':rows,'fixed_rank':[r['id'] for r in rows],'k':2,'current':evaluate(current),'selected':evaluate(selected),'r3_unavailable':evaluate(without_r3),'question_targeted_scan':{'qualified_counterexample_ids':query_hits,'unresolved_ids':unknown,'candidate_visits':visits,'scope':'Only the supplied fixed ranking; unknown is retained rather than treated as false.'},'stop_after_first_refutation':{'counterexample':'r3','candidate_visits':next(i+1 for i,r in enumerate(rows) if r['id']=='r3'),'current_row_visits':S['S12-C01']['row_visits_direct_scan']},'direct_known_item_control':{'id':'r3','records_opened':1,'condition':'Requires the already supplied exact locator; no acquisition forecast is claimed.'},'support_map':{'FALSE':['r3: snapshot=true,reversible=false,version=2'],'UNKNOWN_without_r3':['r5: snapshot=true,reversible=unknown,version=2'],'selected_sample_true':['r2:true/true','r4:false/false']},'outcome_comparison':'The sample-local true answer and the full-current false answer refer to different evidence sets under the same declared task. The direct counterexample makes the full modeled task false; this is a finite formal outcome, not observed human/LLM efficacy.','count_boundary':'The original direct predicate scan visits4 current rows; the fixed-ranking targeted scan visits5 total candidates or4 before the first refutation. These counts must not be pooled as identical work units.'}
R['DB02']['IMPLICATION']={'named_constraint':'Snapshot implies Reversible at the declared current incidence scope','selected_sample':R['C01']['selected'],'full_current':R['C01']['current'],'missing_witness_case':R['C01']['r3_unavailable'],'consequence':'The actual local implication verdict is distinguished from its unwarranted extension to another evidence population. UNKNOWN incidence remains UNKNOWN, not a silently passing constraint or an external factual assertion.'}
R['DB02']['MDE-07']={'actual_bad_put':OR['OP08']['native_bad_put_witness'],'named_constraint':'GetPut/complement preservation on the supplied typed lens state','consequence':'The actual bad_put changes the retained complement from2 to0; successful extraction of the first coordinate does not satisfy this distinct law. This is a finite internal-law failure, not a general translator or physical-world verdict.'}

for sid in ['GTS-01','GTS-02','GTS-03','GTS-06']:
    value=out(sid)
    typ={'GTS-01':'ground transformation derivation','GTS-02':'ground why-not applicability: consumed matching edge','GTS-03':'two alternative ground derivations and endpoint identity','GTS-06':'chosen ground move sequence and score-change derivation'}[sid]
    R['DB09'][sid]={'typed_provenance_question':typ,'actual_source_product':value,'receiving_trace':repair['bounded_initial_worsening']['path'] if sid=='GTS-06' else value,'supported_use':'Trace the named finite transformation/result to the stated rule/match or move.','unsupported_uses':['No input truth, event independence, operational authority or complete derivation algebra is established.','No general negation provenance law is inferred from the single rZ applicability explanation.']}
for sid in ['MDE-02','MDE-04','MDE-07']:
    R['DB09'][sid]={'typed_provenance_question':'where/how of the mapped name and validated rendered observation for each retained person ID','actual_source_role':prod['A2:'+sid]['source_operation'],'old_records':O['migration_old_models_literal']['value'],'migration':O['migration'],'supported_use':'p1/Ada and p2/Lin retain their identities across name→display_name; the repaired renderer yields ADA/LIN. The receipt identifies these two derivations or validation cases.','unsupported_uses':['No claim of complete external-data genealogy or independent corroboration.','Validation-case provenance is distinguished from evidence of physical facts.']}
R['AR04']['CMP-05']={'record_roots':SI['C03']['record_roots'],'display_count':len(SI['C03']['record_roots']),'distinct_root_count':len(set(SI['C03']['record_roots'].values())),'description_assignment':{'copied-description-b':{'source_root':'b','status':'DERIVATIVE_DESCRIPTION','new_independent_observation':False}},'consequence':'Keep the derivative display attributable to b; the graph supplies no new independent event and does not certify b as externally true.'}
R['AR04']['ONT-05']={'received_partial_conflict':['a','b'],'native_formulas':S['S12-C03']['root_formulas'],'description_status':'a and b cannot jointly remain active under the stated background; original records remain retained.','full_repair_not_certified':True,'counterexample_to_sufficiency_of_one_conflict':['a'],'remaining_conflict':['b','c']}
R['AR04']['MDE-03']={'source_occurrence_record':['same text','draft','note0'],'edited_view':S['S12-C04']['lawful_but_historically_unwarranted_edit']['formal_after'],'description_layer':'Authored modeled role edit; not a newly observed approval event.','historical_original_preserved':True,'lawful_view_update':S['S12-C04']['lens_laws']}
R['AR05']['CLOSURE']={'actual_collision':OR['OP02']['worked_pair'],'retained_context_candidates':['Original seed X, with context/version identifier','For this known row addition, the specific bit X subset {a,b,c} with the old closure'],'new_decoder':OR['OP02']['decoder_formula'],'without_context':'The identical old closure abcd does not select K2(ac)=abc versus K2(abcd)=abcd.','earlier_capture_requirement':'Do not discard the seed while promising later query-relative renewal; the row-specific bit is adequate only for this declared edit.','cheap_alternative':'Retain the tiny original context and seed and recompute the requested closure.','cost_boundary':'Capturing/storing/maintaining the additional context is not free; no measured net saving or open-ended future sufficiency is claimed.'}
R['AR05']['DIA-P13']={'observation_only_keys':{v:x['observation'] for v,x in out('DIA-P13').items()},'versioned_keys':{v:[v,x['observation']] for v,x in out('DIA-P13').items()},'diagnoses':{v:x['diagnosis'] for v,x in out('DIA-P13').items()},'earlier_capture_requirement':'Retain the model-version context with the result while it is available if this later diagnosis question is promised.','cheap_alternative':'A two-entry versioned table or original result receipt suffices on this fixture.','ceiling':'No universal cache key or actual storage implementation is qualified.'}
R['AR05']['CODEBOOK']={'codes':S['S12-C08']['codes'],'intended_codebook':S['S12-C08']['original_decoder'],'missing_status':S['S12-C08']['missing_decoder_status'],'altered_answers':S['S12-C08']['altered_decoded_approval_answers'],'earlier_capture_requirement':'Preserve the intended two-entry codebook or its exact versioned reference with these role codes; later interpretation cannot be recovered from the codes alone.','cheap_alternative':'Keep the original role labels directly, or the two-entry codebook.','ceiling':'No all-events capture regime, human comprehension benefit or operational deployment is asserted.'}
R['DB02']['CMP-05']={'premise_ledger':O['evidence_dependencies'],'receiving_label':'The named closure/evaluator agreement is an internally derived consequence of the same stipulated context; no independent empirical evidence root is supplied.','numeric_table_attribution_to_CMP05':False,'consequence':'The external-evidence requirement remains unsatisfied by agreement of two dependent formal derivations. Internal mathematical results are preserved, not downgraded.'}
R['DB14']['CLOSURE_REFERENCE']={'reference_scope':'The16 certified closure answers on the explicit K1 incidence; K2 is a separately versioned reference.','evaluator_comparison':R['DB13']['CLOSURE'],'version_change':OR['OP02']['worked_pair'],'consequence':'The one-round DG counterexamples are finite reference-relative failures; CDUB and a valid DG order pass this finite reference. K1 pass is not current K2 adequacy. No empirical calibration or external factual accuracy is claimed.'}
R['DB14']['MIGRATION_REFERENCE']={'native_receipt':OR['OP09'],'consequence':'The explicit old/new expected observations and stale renderer failure provide an actual finite semantic-operator validation. Reference-relative success is distinct from external factual truth and untested records.'}
R['DB14']['LENS_REFERENCE']={'witness':OR['OP08']['native_bad_put_witness'],'reference':'Preserve the actual complement in GetPut on the supplied typed pair.','consequence':'The returned(1,0) fails the independently given original(1,2) complement obligation, even though the selected first-coordinate view is unchanged. No accuracy rate or external-world error estimate follows.'}
predictions=G['repair']['all_one_step_predictions']
R['DB14']['GRAPH_DELTA_REFERENCE']={'predictions':predictions,'all_predicted_deltas_equal_whole_reevaluation':all(x['predicted_delta']==x['whole_reevaluation_delta'] for x in predictions),'end_to_end_strategy_outputs':{k:repair[k]['score'] for k in ['strict_greedy','bounded_initial_worsening','finite_global_control']},'consequence':'Exact local operator results on the supplied moves do not make the strict greedy endpoint optimal; its2 differs from the finite reference optimum0. This is bounded formal validation, not physical quality or published-tool replication.'}
R['DB11']['CMP-04']={'assertion_carrier':{'x_eq_y':'x=y','y_eq_z':'y=z','x_ne_z':'x!=z'},'interpretation_map':'Identity on the same shared native Boolean variables x,y,z; no OWL, physical-world or foreign-source conversion.','consistent_pair_checks':list(OR['OP13']['received_pair_witnesses']),'pair_witnesses':OR['OP13']['received_pair_witnesses'],'joint_witnesses':OR['OP13']['received_joint_witnesses'],'conflict_set':['x_eq_y','y_eq_z','x_ne_z'],'repair_policy':'NOT_SUPPLIED; no deletion/priority policy or repaired factual answer is inferred.','consequence':'The actual full constraint conjunction is inconsistent despite each pair having witnesses. It is a received conflict input to integration assessment, not a completed repair procedure.'}
R['AR01']={'occurrences':SI['C04']['occurrences'],'required_activity_role_answer':{h:occ[h]['role']=='approved' for h in occ},'content_only_same_identity_candidate_rejected':bool(S['S12-C04']['content_only_losses']),'role_preserving_candidate_passes_named_question':not S['S12-C04']['content_role_losses'],'lawful_edit_is_not_new_activity_evidence':S['S12-C04']['lawful_but_historically_unwarranted_edit'],'candidate_context_preserving_routes':S['S12-C06']['feasible_ids'],'rejected_route':'faster-untagged','actual_route_assessments':S['S12-C06']['plans'],'consequence':'The A2 output is a scaling/purpose/competency/preservation/candidate-feasibility discriminator on independently supplied occurrence identities. AR01 rejects the content-only identity surrogate and retains role/occurrence context; no A2 method is credited with creating the original activity evidence.'}
R['AR02_CODEBOOK']={'quality_facet':'Modeled semantic usability for the exact Approved(occurrence) question','expected':S['S12-C08']['original_decoded_approval_answers'],'with_intended_decoder':S['S12-C08']['original_decoded_approval_answers'],'with_altered_decoder':S['S12-C08']['altered_decoded_approval_answers'],'missing_decoder':S['S12-C08']['missing_decoder_status'],'other_facets':'Authenticity, creation reliability, physical integrity, external factual truth and human usability are not established by this computation.'}
R['DB05']['C02']={'named_question':S['S12-C02']['question'],'explicit_known_negative_witnesses':S['S12-C02']['explicit_negative_witnesses'],'actual_completions':S['S12-C02']['completion_results'],'necessary':S['S12-C02']['necessary'],'possible':S['S12-C02']['possible'],'negative_or_positive_warrant_without_completion_scope':'UNKNOWN','source_roles':'FCA02 supplies the actual typed question; CMP06 supplies its attributed refinement/unknown state. Neither must originate the independently supplied FCA03 completion carrier.'}
humid=[row for row in orig if row[1]=='humid']; passed=[row for row in orig if row[2]=='PASS']; common=[row for row in humid if row in passed]
false_counter=[row for row in joined if row[1]=='dry' and row[2]!='PASS']
R['C05_FAMILY']={'native_original_rows':orig,'native_rejoin':joined,'named_question':'Exists original method-A occurrence with condition humid and outcome PASS?','expected_answer':False,'candidate_rejoin_answer':any(row[1]=='humid' and row[2]=='PASS' for row in joined),'validation_verdict':'FAIL_ON_SUPPLIED_CASE','original_dry_implies_PASS':all(row[2]=='PASS' for row in orig if row[1]=='dry'),'derived_dry_counterexamples':false_counter,'admissible_original_scope_counterexamples':[row for row in false_counter if row in orig],'refinement_receiving':'Reject dry-FAIL as an original-incidence counterexample because this exact row is a spurious join product; the candidate is false on the explicitly different rejoined view only.','common_witness_test':{'humid_witnesses':humid,'PASS_witnesses':passed,'same_original_row_intersection':common,'method_only_values_humid':sorted({row[0] for row in humid}),'method_only_values_PASS':sorted({row[0] for row in passed}),'method_projection_intersection':sorted({row[0] for row in humid}&{row[0] for row in passed})},'consequence':'A shared method label is not a shared original row satisfying both conditions. The lossless-join condition, exact query reference, compatibility identity and finite validation roles are independent partial inputs.'}
R['C03_JOINT']={'variables':['P','Q'],'native_formulas':S['S12-C03']['root_formulas'],'whole_theory_models':[v for v in vals if all(holds(x,v) for x in ['a','b','c'])],'repaired_theory_models':repair_verdicts,'insufficient_partial_repair':{'disabled':['a'],'remaining':['b','c'],'models':[v for v in vals if all(holds(x,v) for x in ['b','c'])]},'consequence':'Conjoin all constraints on one shared P,Q assignment. The full theory has no witness, both complete native repair candidates do, and disabling only a fails. This case does not claim that all its pairs are compatible.'}
R['C01_MODEL_VIEW']={'declared_purpose':'Answer the original current-scope Snapshot→Reversible question with its proper warranted status, not merely report that a selected subset has no known refutation.','source_evidence_states':{'C01':current,'C02_r3_unavailable':without_r3},'selected_view':selected,'reference_statuses':{'C01':evaluate(current),'C02_r3_unavailable':evaluate(without_r3)},'candidate_selected_view_evaluation':evaluate(selected),'proposed_preservation_claim':'Applying the same implication test only to the selected view supplies the original current-scope answer.','actual_validation':{'C01':'FAIL: selected-view local TRUE cannot replace original-scope FALSE','C02_r3_unavailable':'FAIL: selected-view local TRUE cannot replace original-scope UNKNOWN'},'successful_scoped_alternatives':['Keep r3 as an actual refutation witness in C01','Retain the explicit UNKNOWN and its r5/completeness premises in C02','Keep the original tiny current context or use the already located decisive record'],'scope_boundary':'This compares warranted outputs for two expressly different evidence states. Missing r3 is not asserted to be proof that its underlying event or fact is absent. The original exact/factual question is not silently replaced by sample-local validity.'}
attrs=['MethodA','Dry','Humid','PASS','FAIL']
def tuple_incidence(rows):return {canon(row):{'MethodA',row[1].title(),row[2]} for row in rows}
GI=tuple_incidence(orig);HI=tuple_incidence(joined)
def extents(inc):
    out=set()
    for size in range(len(attrs)+1):
        for B in combinations(attrs,size):out.add(frozenset(g for g,A in inc.items() if set(B)<=A))
    return out
GE=extents(GI);HE=extents(HI)
sigma={g:g for g in GI}
preimage_checks=[]
for E in sorted(HE,key=lambda x:(len(x),sorted(x))):
    pre=frozenset(g for g,h in sigma.items() if h in E)
    preimage_checks.append({'target_extent':sorted(E),'source_preimage':sorted(pre),'closed_in_source':pre in GE})
target_humid_pass={h for h,A in HI.items() if {'Humid','PASS'}<=A}
original_preimage={g for g,h in sigma.items() if h in target_humid_pass}
R['C05_FCA_SCALE']={'native_identity_map_basis':'S12-K11 supplies tuple identity(method,condition,value), declared MethodA/Dry/Humid/PASS/FAIL predicate meanings and the earlier Dry/PASS and humid-PASS comparisons.','new_bounded_execution':'The complete five-column nominal incidence matrices and all closed-extent preimage checks are explicitly materialized here; they are not described as an earlier executed predecessor enumeration.','source_incidence':{k:sorted(v) for k,v in GI.items()},'target_incidence':{k:sorted(v) for k,v in HI.items()},'actual_scale':sigma,'all_target_closed_extent_preimages':preimage_checks,'closure_compatible':all(x['closed_in_source'] for x in preimage_checks),'target_humid_PASS_extent':sorted(target_humid_pass),'source_preimage':sorted(original_preimage),'target_existential':bool(target_humid_pass),'source_existential':bool(original_preimage),'source_witness_preserving_for_named_query':bool(target_humid_pass)==bool(original_preimage),'selected_direct_table':orig,'rejected_rejoin_as_source_answer_substitute':joined,'consequence':'Closure-compatible preimages do not make a non-source target observation a source witness. The exact original table remains adequate for the source query; the rejoined table changes it. No new FCA06 relation, grade algebra or physical measurement is introduced.'}
dag=O['evidence_dependencies']
def roots(node,trail=()):
    assert node not in trail
    ps=dag[node]['parents']
    return {node} if not ps else set().union(*(roots(p,trail+(node,)) for p in ps))
root_queries={}
for node in ['old_closure_answer_agreement','CMP01_old_answer_factorization','CMP01_changed_answer_factorization']:
    rr=roots(node)
    root_queries[node]={'roots':sorted(rr),'root_kinds':{r:dag[r]['kind'] for r in sorted(rr)},'distinct_formal_root_count':len(rr),'empirical_observation_roots':[r for r in rr if dag[r]['kind']=='empirical_observation']}
R['DB04_CMP05_ROOT_QUERY']={'source_display_to_root':{'record-b':'b','copied-description-b':'b'},'display_entities':['record-b','copied-description-b'],'distinct_source_roots':['b'],'display_count':2,'distinct_root_count':1,'query_meanings':{'display_count':'Count distinct displayed descriptions','root_count':'Project to supplied evidence-root identity, deduplicate, then count','DAG_roots':'Trace named parents to the explicitly supplied leaf premises; keep their kinds'},'OP14_ancestor_queries':root_queries,'numeric_table_attribution_to_CMP05':False,'consequence':'Two displayed/derived routes need not denote two evidence roots. Root kinds show that K1 and u_abc are stipulated context premises, not independent empirical observations. Counts are outputs of these explicit entity/set queries, not probability calibration or an OP02 numeric-table contribution.'}

R['checks']=[
 {'name':'Weak/strong negative differs', 'pass':len(R['DB05']['DIA-P01']['weak']['fibers']['"received partial state"']['possible_answers'])==2 and len(R['DB05']['DIA-P01']['strong']['fibers']['"received partial state"']['possible_answers'])==1},
 {'name':'Minimal class omits compatible both_failed','pass':R['DB05']['DIA-P03']['omitted_compatible_case']==['both_failed']},
 {'name':'Known C01 result and missing-witness unknown preserved','pass':R['C01']['current']['implication']=='FALSE' and R['C01']['r3_unavailable']['implication']=='UNKNOWN'},
 {'name':'Envelope is honest without exact recovery','pass':R['DB05']['OCCURRENCE']['envelope_factors'] and bool(R['DB05']['OCCURRENCE']['exact_answer_losses']) and R['DB05']['INCIDENT']['envelope_factors']},
 {'name':'Counterexamples retained for three independent DB02 facets','pass':not R['DB02']['ONT-02']['rejoined']['valid'] and len(R['DB02']['GRAPH']['counterexamples'])==3 and all(R['DB02']['MDE-03']['law_results'].values())},
 {'name':'Rule-count preference does not bypass correctness','pass':len(R['DB13']['CLOSURE']['DG_one_round_failures'])==2 and not R['DB13']['CLOSURE']['CDUB_one_round_failures']},
 {'name':'C05 native scale closed-preimage and witness-reflection distinction','pass':R['C05_FCA_SCALE']['closure_compatible'] and R['C05_FCA_SCALE']['target_existential'] and not R['C05_FCA_SCALE']['source_existential']},
 {'name':'CMP05 qualitative root entity query preserves kinds','pass':R['DB04_CMP05_ROOT_QUERY']['display_count']==2 and R['DB04_CMP05_ROOT_QUERY']['distinct_root_count']==1 and root_queries['old_closure_answer_agreement']['roots']==['K1_incidence'] and not root_queries['CMP01_changed_answer_factorization']['empirical_observation_roots']},
]
assert all(x['pass'] for x in R['checks'])
R['all_checks_pass']=True
(P/'RESULTS.json').write_text(json.dumps(R,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'results_sha256':sha(P/'RESULTS.json'),'checks':len(R['checks']),'all_checks_pass':True}))
