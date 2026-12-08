#!/usr/bin/env python3
"""New bounded S current-use operations on received, unchanged source values.

This is not a repetition of the native closure, graph, lens, diagnosis or
validation campaigns. It consumes their literal retained results. It computes
the previously omitted scientific receiving consequences and one independent
reverse premise-eligibility operation.
"""
from pathlib import Path
import json, hashlib, argparse

def assess(old_scope,new_scope,question,old,new):
    return {'question':question,'historical_record':{'scope':old_scope,'answer':old,'valid_at_its_stated_scope':True},
            'current_request':{'scope':new_scope,'answer':new},
            'unchanged_value_reuse':old==new,
            'historical_record_erased':False,
            'authority':'UNTRIGGERED_NO_ACTION_PERMISSION_CLAIM',
            'execution':'This S receiving comparison was computed from retained formal source values; no external or native action executed.'}

def receive(j):
    op=j['source_values'];g=j['graph_constructions'];fork=j['fork'];repair=j['repair'];out={}
    c=op['OP02'];old=c['same_version_control']['q'];new=c['old_closure_for_new_question']['q']
    comparisons={s:assess('K1','K2','closure('+s+')',old[s],new[s]) for s in old}
    changed=[s for s in old if old[s]!=new[s]]
    out['A2:FCA-02']={'receiving_kind':'RECONCILE_PERFORMED_CLOSURE_CURRENTNESS','comparisons':comparisons,'changed_seeds':changed,'unchanged_seed_count':len(old)-len(changed),'output':'Keep K1 answers historical; return K2 answers for the explicit K2 request.'}
    out['A2:FCA-05']={'receiving_kind':'RECONCILE_PERFORMED_VIEW_CURRENTNESS','historical_view_scope':'K1 closure answers','current_question_scope':'K2 closure answers','unchanged_old_view_sufficient':c['old_closure_for_new_question']['factorable'],'actual_lost_pairs':c['old_closure_for_new_question']['lost_pairs'],'refined_view_sufficient':c['refined_representation']['factorable'],'direct_alternative':'The already supplied sixteen-row K2 table.','historical_view_false_at_K1':False,'output':'Reject unchanged use of the old selected view for this K2 task; retain it as a valid K1 view.'}
    out['A2:CMP-06']={'receiving_kind':'RECONCILE_PERFORMED_REVISION_SCOPE','received_delta':'u_abc={a,b,c}','rule':'abc⇒d','rule_historical_K1':'d' in old['abc'],'rule_current_K2':'d' in new['abc'],'affected_seeds':changed,'unaffected_seed_count':len(old)-len(changed),'historical_record_erased':False,'output':'Attribute changed rule/answer status to the new context; do not erase the original scope.'}
    f=op['OP01'];original=f['original'];expanded=f['changed_context']
    def refuters(x):return [s for s in x['domain'] if x['pi'][s] and not x['q'][s]]
    out['A2:FCA-01']={'receiving_kind':'RECONCILE_PERFORMED_CONTEXT_EXPANSION','implication':'Snapshot⇒Reversible','original_refuters':refuters(original),'current_refuters':refuters(expanded),'historical_truth':not refuters(original),'current_truth':not refuters(expanded),'historical_record_erased':False,'output':'A true original context-local implication is not reusable unchanged as the expanded-context implication.'}
    m=op['OP09'];migration_rows={i:{'historical_question_answer':q,'new_question_answer':m['new_decoder_values'][i],'intended_answer_preserved':q==m['new_decoder_values'][i],'old_expression_current_result':m['old_renderer_on_new_objects'][i],'old_expression_currently_defined':not m['old_renderer_on_new_objects'][i].startswith('UNDEFINED'),'new_expression_currently_defined':True} for i,q in m['receiving']['q'].items()}
    out['A2:MDE-02']={'receiving_kind':'RECONCILE_PERFORMED_TRANSFORMATION_INTERPRETATION','rows':migration_rows,'historical_expression_scope':'old name field','current_expression_scope':'new display_name field','intended_question':'uppercase person name','output':'Preservation of the named answer and current execution of the old renderer have different results. Use the supplied new decoder for current rows.'}
    out['A2:MDE-07']={'receiving_kind':'RECONCILE_PERFORMED_VALIDATION_SCOPE','received_test_ids':list(migration_rows),'rows':migration_rows,'coverage':'Exactly p1 and p2 at the supplied field meanings.','old_success_history_preserved':True,'output':'The retained current failure receipt defeats transfer of the old-expression success claim; the two repaired observations support only their stated finite scope.'}
    dag=op['OP14']['analytical_dependency_graph']
    def leaves(n):
        return {n} if not dag[n]['parents'] else set().union(*(leaves(p) for p in dag[n]['parents']))
    old_leaves=leaves('CMP01_old_answer_factorization');new_leaves=leaves('CMP01_changed_answer_factorization')
    out['A2:CMP-05']={'receiving_kind':'PREMISE_SCOPE_CERTIFICATE_RECEIVING','old_certificate_leaves':sorted(old_leaves),'current_certificate_leaves':sorted(new_leaves),'current_delta_not_in_old_receipt':sorted(new_leaves-old_leaves),'old_is_receipt_of_K2_evaluation':old_leaves==new_leaves,'old_certificate_historically_retained':True,'old_numerical_answers_all_false':False,'current_numeric_value_status_from_lineage_alone':'UNDETERMINED','output':'Old K1 agreement is not a receipt that the changed-scope operation used u_abc. A current evaluation receipt or explicit reuse proof is required; the actual numerical K1/K2 comparison remains the independent OP02 input.'}
    first=fork['fork']['source'];after=fork['fork']['left']
    d=g['GR-CMP-V3-01']['factorization']['q']
    out['A2:GTS-01']={'receiving_kind':'FORMAL_STEP_SCOPE_RECEIVING','source_product':'Admitted oriented GX --rY--> GY derivation','independent_predicate':'The supplied D-membership predicate, not a physical/authority claim.','transition':{'before':first,'operation':'rY','after':after},'comparison':assess(first,after,'D-membership',d[first],d[after]),'output':'Keep the source-state certificate attached to GX; it does not answer D-membership at the supplied successor GY.'}
    residual=g['GR-CMP-V3-02']['native_residual_check']
    out['A2:GTS-02']={'receiving_kind':'RESIDUAL_APPLICABILITY_RECEIVING','transition':{'before':first,'operation':'rY','after':residual['rY_at_GX']},'comparison':assess('GX','GY','rZ enabled',residual['rZ_at_GX_enabled'],residual['rZ_at_GY_enabled']),'output':'A historical rZ match certificate at GX is not current enabledness after the interfering rY step.'}
    d4=g['GR-CMP-V3-04']['closure_failure']
    out['A2:GTS-04']={'receiving_kind':'DOMAIN_PREMISE_CURRENTNESS','selected_domain':g['GR-CMP-V3-04']['selected_domain'],'transition':{'before':d4['source'],'operation':'rY','after':d4['target']},'comparison':assess(d4['source'],d4['target'],'membership in restricted D',d4['source_in_D'],d4['target_in_D']),'output':'Retain the historical input-domain membership fact; reject its transfer as a current domain premise.'}
    lens=op['OP08']['native_bad_put_witness'];before=lens['input'];after_lens=lens['bad_put']
    out['A2:MDE-03']={'receiving_kind':'UPDATED_TUPLE_CURRENTNESS','transition':{'before':before,'operation':'bad_put(get(s),s)','after':after_lens},'question_comparisons':{'first_coordinate':assess(before,after_lens,'first coordinate',before[0],after_lens[0]),'complement':assess(before,after_lens,'second coordinate',before[1],after_lens[1])},'output':'Same first-coordinate value permits that bounded reuse; the complementary answer changes. A single update therefore has different current-use consequences by question.'}
    out['A2:MDE-01']={'receiving_kind':'PROTECTED_QUESTION_INPUT_TO_CURRENTNESS','source_product':{'first_coordinate_question':'q_first(a,b)=a','complement_question':'q_complement(a,b)=b'},'independently_supplied_update':{'before':before,'operation':'bad_put(get(s),s)','after':after_lens},'question_selected_results':{'first_coordinate':{'historical_answer':before[0],'current_answer':after_lens[0],'unchanged_reuse':before[0]==after_lens[0]},'complement':{'historical_answer':before[1],'current_answer':after_lens[1],'unchanged_reuse':before[1]==after_lens[1]}},'output':'The source purpose selects the actual protected question and changes the current-use verdict on the same independently supplied update. It need not itself produce the update; sharing OP08 genealogy adds no independent observation or discovery.'}
    rel=op['OP05'];bits=rel['exists_witnessedStep_HostY']
    assert [first,after] in rel['witnessedStep']
    out['A2:FCA-06']={'receiving_kind':'RELATIONAL_ATTRIBUTE_CURRENTNESS','independent_transition':{'before':first,'operation':'rY','after':after},'source_relation':rel['witnessedStep'],'comparison':assess(first,after,'exists witnessedStep successor with HostY',bits[first],bits[after]),'output':'The old positive relational answer is not the current successor-state answer; this does not assert physical execution or authorization.'}
    endpoints=g['GR-CMP-V3-03']['factorization']['H'];rows=fork['context_rows']
    post_x={s:('HostX' in rows[s]) for s in endpoints};post_y={s:('HostY' in rows[s]) for s in endpoints}
    out['A2:GTS-03']={'receiving_kind':'PARTIAL_CURRENT_STATE_FAMILY','historical_scope':first,'historical_HostX':'HostX' in rows[first],'received_current_state_family':endpoints,'post_HostX_values':post_x,'post_HostY_values':post_y,'current_HostX':'TRUE' if all(post_x.values()) else 'FALSE' if not any(post_x.values()) else 'UNKNOWN','current_HostY':'TRUE' if all(post_y.values()) else 'FALSE' if not any(post_y.values()) else 'UNKNOWN','chosen_branch':None,'historical_record_erased':False,'output':'Reject old HostX reuse under every received endpoint, while preserving uncertainty about HostY. No branch is invented.'}
    path=repair['bounded_initial_worsening']['path'];p0,p1=path[:2]
    move=next(x for x in repair['all_one_step_predictions'] if x['from']==p0['state'] and x['to']==p1['state'])
    hard=g['GR-CMP-V3-05']['factorization']['pi']
    out['A2:GTS-05']={'receiving_kind':'SUCCESSFUL_CURRENT_CONDITION_REUSE','transition':{'before':p0['state'],'operation':move['move'],'after':p1['state']},'comparison':assess(p0['state'],p1['state'],'HardValid',hard[p0['state']],hard[p1['state']]),'received_move_hard_valid':move['hard_valid'],'soft_scores':{'before':p0['score'],'after':p1['score']},'output':'The current hard-condition check succeeds after the actual formal move; that preserved fact does not preserve the soft score or establish progress/authority.'}
    records=j['A1_C01']['records'];current=[r for r in records if r['version']==2];known=[r for r in current if r['reversible'] is not None];historical=[r for r in records if r['version']!=2]
    reverse={'source':'A1:AR-08','target':'A2:CMP-05','receiving_kind':'INDEPENDENT_CURRENT_PREMISE_ELIGIBILITY',
       'identity_map':{r['id']:{'premise_source_id':r['root'],'version':r['version'],'snapshot':r['snapshot'],'reversible':r['reversible']} for r in records},
       'unfiltered_premise_ids':[r['id'] for r in records],'current_scope_premise_ids':[r['id'] for r in current],
       'known_current_incidence_ids':[r['id'] for r in known],'unknown_current_ids':[r['id'] for r in current if r['reversible'] is None],
       'history_retained_ids':[r['id'] for r in historical],'current_positive_snapshot_roots':[r['root'] for r in known if r['snapshot'] and r['reversible']],
       'unfiltered_positive_snapshot_roots':[r['root'] for r in records if r['snapshot'] and r['reversible'] is True],
       'current_counterexample_ids':[r['id'] for r in known if r['snapshot'] and not r['reversible']],
       'statistical_independence_from_distinct_root_names':'NOT_ESTABLISHED',
       'new_empirical_observation_count':0,
       'output':'CMP-05 receives an additional current-source eligibility constraint: old-success remains historical and cannot be counted as present confirmation; the unknown record remains unknown. Its own K1/u_abc product was not returned as an A1 contribution.'}
    assert set(out)=={'A2:'+x for x in ['FCA-01','FCA-02','FCA-05','CMP-06','MDE-02','MDE-07','CMP-05','GTS-01','GTS-02','GTS-04','MDE-01','MDE-03','FCA-06','GTS-03','GTS-05']}
    checks={
      'closure_changed_exactly_ac_bc_abc':set(changed)=={'ac','bc','abc'},
      'thirteen_closure_values_unchanged':len(old)-len(changed)==13,
      'snapshot_old_true_new_false':not refuters(original) and refuters(expanded)==['remote_corrupt_snapshot'],
      'migration_answer_preserved_but_old_expression_undefined':all(x['intended_answer_preserved'] and not x['old_expression_currently_defined'] for x in migration_rows.values()),
      'lineage_is_scope_not_numeric_claim':new_leaves-old_leaves=={'u_abc_received_row'},
      'graph_step_exists_in_received_relation':[first,after] in rel['witnessedStep'],
      'bad_put_same_first_changed_complement':before[0]==after_lens[0] and before[1]!=after_lens[1],
      'partial_purpose_input_changes_reuse_verdict':out['A2:MDE-01']['question_selected_results']['first_coordinate']['unchanged_reuse'] and not out['A2:MDE-01']['question_selected_results']['complement']['unchanged_reuse'],
      'fork_current_HostX_false_HostY_unknown':out['A2:GTS-03']['current_HostX']=='FALSE' and out['A2:GTS-03']['current_HostY']=='UNKNOWN',
      'hard_validity_preserved_despite_score_worsening':move['hard_valid'] and hard[p0['state']]==hard[p1['state']]==True and p1['score']>p0['score'],
      'reverse_keeps_history_and_unknown':reverse['history_retained_ids']==['r1'] and reverse['unknown_current_ids']==['r5'] and reverse['current_counterexample_ids']==['r3'],
      'reverse_reduces_positive_current_sources_without_inventing_independence':len(reverse['unfiltered_positive_snapshot_roots'])==2 and len(reverse['current_positive_snapshot_roots'])==1
    }
    if not all(checks.values()):raise AssertionError(checks)
    return {'schema':'IMKE-S-V3-CURRENTNESS-RECEIVING-RESULTS-1','evidence_class':'Bounded author receiving of unchanged formal outputs; not independent qualification or empirical replication.','directions':out,'reverse_CMP05':reverse,'checks':checks,'all_checks_pass':all(checks.values()),'limitations':['Current means the explicitly supplied successor scope in a modeled task, not an inferred real-world timestamp.','Old record validity, current answer, interpretation, authority and execution remain separate.','The received source role, not direction-list membership, determines each operation.','Known matching current values are successful checks, not absence of a trigger.']}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,default=Path(__file__).with_name('receiving-inputs.json'));parser.add_argument('--output',type=Path,default=Path(__file__).with_name('receiving-results.json'));a=parser.parse_args()
    result=receive(json.loads(a.input.read_text()));result['input_sha256']=hashlib.sha256(a.input.read_bytes()).hexdigest();result['instrument_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'direction_operations':len(result['directions']),'reverse_operations':1,'checks':len(result['checks']),'all_checks_pass':result['all_checks_pass']}))
if __name__=='__main__':main()
