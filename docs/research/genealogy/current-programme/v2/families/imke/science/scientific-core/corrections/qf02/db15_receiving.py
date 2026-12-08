"""Source-specific QF02 receiving operations on admitted records and declared finite carriers.

This module performs scientific constructions. It does not infer relation classes from
keywords, quantify empirical confidence, or conduct an independent scientific review.
"""
from pathlib import Path
from fractions import Fraction as F
from copy import deepcopy
import json

HERE=Path(__file__).resolve().parent
DATA=HERE if (HERE/'QF02-MEMBER-DISPOSITIONS.json').exists() else HERE.parents[1]/'corrections/qf02'
MEMBERS={r['source']:r for r in json.loads((DATA/'QF02-MEMBER-DISPOSITIONS.json').read_text())['members']}
OPERANDS=json.loads((DATA/'QF02-OPERANDS.json').read_text())
RETAINED_SOURCES=[s.split(':')[1] for s,m in MEMBERS.items() if m['new_status']=='material']

def _out(source,values):
    m=MEMBERS[source]
    return ({'scientific_status':m['new_status'],'source':source,'receiver':'A1:DB-15',
             'operation_kind':m['operation_kind'],'actual_source_operand':m['actual_source_operand'],
             'carrier':m['carrier'],'source_provenance':m['provenance'],
             'interpretation_mapping':m['interpretation_mapping'],
             'calibrated_empirical_joint_probability':'NOT_ESTIMATED',
             'received_values_and_operation':values,
             'independent_premises':m['independent_premises']},m['changed_consequence'])

def receive_db15(source,target='A1:DB-15',locator=None):
    if target!='A1:DB-15': raise ValueError('DB-15 adapter called on another target')
    if source not in MEMBERS:
        # A future source must be individually received; no generic k/u fallback.
        return ({'scientific_status':'examined_unresolved','source':source,'receiver':target,
                 'actual_receiving_operation':'NOT_BOUND','calibrated_empirical_joint_probability':'NOT_ESTIMATED'},
                'No source-specific DB-15 receiving operation has been established for this source.')
    m=MEMBERS[source]; kind=m['operation_kind']; p=OPERANDS
    if kind=='unresolved':
        return _out(source,{'operation_performed':'Inspect the current source operand for the promised event/root or conditional restriction.',
                           'result':'NO_BOUND_DEPENDENCE_OPERAND','current_product_material_credit':False,
                           'preserved_source_consequence':m['changed_consequence'],
                           'not_a_negative_theorem':'A genuine qualitative partial operand can reopen this exact interface.'})
    if kind=='shared_fit_roots':
        rows=p['W03']['results']['observations']
        links=[{'model':model,'observation_root':f'DSR-W03/observations/{i}',
                'prediction':r[model],'observed':r['observed']} for i,r in enumerate(rows) for model in ['model_software','model_training']]
        values={'fit_claims':links,'distinct_observation_roots':len({r['observation_root'] for r in links}),
                'fit_cells':len(links),'intervention_contrasts':1,
                'unobserved_discriminator':p['W03']['results']['unobserved_discriminator'],
                'restriction':'Different fitted models of these same rows are not independent intervention observations.',
                'statistical_independence_of_two_rows':'NOT_ESTABLISHED_BY_ROW_COUNT'}
    elif kind=='joint_intervention_root':
        r=p['W03']['results']['observations'][1]
        values={'joint_after_observation':r,'descriptors':[
            {'component':'software','value':r['software'],'outcome_root':'DSR-W03/observations/1'},
            {'component':'training','value':r['training'],'outcome_root':'DSR-W03/observations/1'}],
            'component_change_labels':2,'distinct_after_outcomes':1,
            'restriction':'One joint before/after contrast does not become two independent intervention trials.',
            'isolated_software_effect':'UNIDENTIFIED_BY_SUPPLIED_DIAGONAL'}
    elif kind=='trace_root':
        pointer=p['W03']['case']['artifact']
        assert pointer=='analytical-observations.json#/W03_underdetermination'
        values={'case_id':p['W03']['case']['case_id'],'actual_artifact_pointer':pointer,
            'representations':['scientific/dsr/cases.json#DSR-W03','scientific/dsr/'+pointer],
            'shared_constructed_witness':'DSR-W03','independent_replication_added_by_second_representation':False,
            'unobserved_discriminator_status':'UNOBSERVED in both representations'}
    elif kind=='inherited_experiment_root':
        r=p['VIS-P03-E01']
        values={'record':r['id'],'source_id':r['source_id'],'source_url':r['source_url'],
            'experiment_root':'Heer–Bostock 2010 / Experiment 1A','received_participant_count':82,
            'requested_responses_per_chart':50,'participation_overlap':'EXPLICITLY_REPORTED_IN_ADMITTED_RECEIPT',
            'independent_replication_added_by_restating_E01':False,
            'not_inferred':['Actual total response count','Unique participant count from chart responses','Participant covariance','Current encoding benefit'],
            'restriction':'Use original participant/study units and preserve overlap; do not turn response requests or restatements into independent participants/studies.'}
    elif kind=='joint_worlds':
        worlds=p['VIS-X02']['inputs']['equally_weighted_joint_worlds']; threshold=F(p['VIS-X02']['inputs']['decision_threshold'])
        ans={n:F(sum(a>b for a,b in rows),len(rows)) for n,rows in worlds.items()}
        values={'joint_worlds':worlds,'probabilities':{n:str(v) for n,v in ans.items()},
            'threshold':str(threshold),'choose_A':{n:v>=threshold for n,v in ans.items()},
            'marginals_equal':all(sorted(a for a,b in worlds['aligned'])==sorted(a for a,b in worlds[n]) and sorted(b for a,b in worlds['aligned'])==sorted(b for a,b in worlds[n]) for n in worlds),
            'probability_scope':'Declared equal finite weights; no empirical calibration.'}
    elif kind in ['truth_event_partition','truth_event_transfer']:
        rows=p['VIS-X03']['observed']; checked=[]
        for r in rows:
            H=r['introduced_error']; C=r['corrected_error']; D=r['any_change_flag']; E0=r['faithful_error']; E1=r['distorted_error']
            checked.append({'truth':r['truth'],'old_response':r['faithful_response'],'new_response':r['distorted_response'],
                            'H':H,'C':C,'D':D,'E_old':E0,'E_new':E1,
                            'change_partition':D==H+C,'disjoint':H*C==0,'error_balance':E1==E0+H-C})
        assert all(r['change_partition'] and r['disjoint'] and r['error_balance'] for r in checked)
        values={'paired_truth_rows':checked,'measure_assigned_to_logical_rows':False,
            'event_relations':['D = H disjoint-union C','E_new = E_old + H - C (indicator identity)'],
            'any_measure_consequence':['P(D) = P(H) + P(C)','P(E_new) = P(E_old) + P(H) - P(C)'],
            'wrong_to_right_counterexample':next(r for r in checked if r['old_response']==0 and r['new_response']==1),
            'empirical_harm_probability':'UNKNOWN','shared_witness':'VIS-X03; VIS-P07/P10 are not two independent experiments'}
        if kind=='truth_event_transfer':
            values['transport_operation']={'source_event':'D=any change','proposed_target_event':'H=introduced error','identity_valid':False,'target_receiving_effect':'Require truth-sensitive paired score before transporting a confidence/risk summary.'}
    elif kind=='selected_view_roots':
        r=p['VIS-X05']['inputs']['raw']; selected=[x for x in r if x['runtime']<1]
        occurrences=[x['id'] for x in selected+r]
        values={'raw':r,'filter':p['VIS-X05']['inputs']['filter'],'selected_ids':[x['id'] for x in selected],
            'view_plus_source_occurrences':occurrences,'description_occurrences':len(occurrences),'source_row_roots':sorted(set(occurrences)),
            'selected_failure_rate':str(F(sum(x['outcome']=='failure' for x in selected),len(selected))),
            'whole_table_failure_rate':str(F(sum(x['outcome']=='failure' for x in r),len(r))),
            'restriction':'Selected rows share the source row identities. A selected zero-failure statement is conditional on the filter and is not independent corroboration of a whole-table zero-failure statement.',
            'probability_scope':'Exact descriptive fractions on the three stipulated rows; independent sampling not asserted.'}
    elif kind=='common_source_rival':
        values={'input_observation_type':'Agreement of practice accounts','admissible_rival':'Common source may explain agreement',
            'independent_confirmation_from_agreement_alone':'UNSUPPORTED',
            'conditional_operation':{'known_shared_root':'Group derivative accounts under that root before corroboration.','origin_unknown':'Preserve common-source completion; do not assume independent errors.','different_known_roots':'Still require an appropriate error/dependence model if numerical combination is claimed.'},
            'numeric_calibration_required_for_this_restriction':False,'actual_new_practice_observation':'NONE'}
    elif kind=='selection_condition':
        rows=p['S-IK-X01']['full_rows']; n=len(rows)
        # Existing S success-selected corpus has S(i) iff A(i)=1, not a new evaluation.
        ps=F(sum(r['A']==1 for r in rows),n); pa=F(sum(r['A'] for r in rows),n)
        joint=F(sum(r['A']==1 and r['A']==1 for r in rows),n)
        values={'episode_ids':[r['episode'] for r in rows],'selection':'S(i) iff A(i)=1',
            'selected_ids':[r['episode'] for r in rows if r['A']==1],
            'P_A':str(pa),'P_S':str(ps),'P_A_and_S':str(joint),'independence_product':str(pa*ps),
            'P_A_given_S':str(joint/ps),'A_and_selection_independent':joint==pa*ps,
            'measure_scope':'Uniform descriptive measure over existing twelve stipulated S rows, not sampled deployment confidence.',
            'receiving_restriction':'Do not treat success-selection as an independent test of the same selected success.'}
    elif kind=='workplace_units':
        r=p['KM-P12-study']
        values={'study_root':r['id'],'doi':r['doi'],'title':r['title'],'received_workers':5172,
            'units':['inherited study','worker','chat','assistance/outage condition'],
            'raw_worker_chat_map':'NOT_RECEIVED','new_studies_added_by_A3_and_S_restatements':0,
            'restriction':'Keep summaries at one study root and repeated chats within their actual worker/study scope; neither distinct summaries nor repeated chats automatically establish independent replication.',
            'numeric_intracluster_error_model':'UNKNOWN','outage_selection_caution':r['limitations']}
    elif kind=='conditional_error':
        r=p['C-W02-inputs']['reuse']; selected=r['numerical_error_sensitivity'][0]
        prob=F(selected['change_probability']); q=F(selected['incorrect_given_change'])
        err=prob*q; cache=F(r['cache_cost'])+F(r['stale_loss'])*err
        checked=F(r['version_check_cost'])+(1-prob)*F(r['cache_cost'])+prob*F(r['fresh_cost'])
        values={'source_scenario':selected['id'],'P_change':str(prob),'P_error_given_change':str(q),
            'P_error_and_change':str(err),'P_error_given_no_change':'0 (independent model premise)',
            'P_error':str(err),'conditional_product_requires_independence':False,
            'costs':{'cache_numerical_error':str(cache),'checked':str(checked),'fresh':str(r['fresh_cost'])},
            'cache_if_q_equals_one':str(F(r['cache_cost'])+F(r['stale_loss'])*prob),
            'generalization_if_unchanged_can_err':'P(E)=P(C)P(E|C)+(1-P(C))P(E|not C)',
            'restriction':'Version change and numerical error are different events; q cannot be silently set to one or treated as an unconditional independent error probability.'}
    elif kind=='matched_context_roots':
        r=p['C-W06']; obs=r['observations']
        vectors=[{'response_root':o['condition'],'response_sha256':o['response_sha256'],
                  'criterion_ids':list(o['cases']),'criteria_satisfied':o['cases_satisfying_all_required_criteria'],
                  'input_bytes':o['input_utf8_bytes']} for o in obs]
        values={'response_vectors':vectors,'distinct_response_occurrences':len({o['response_root'] for o in vectors}),
            'criterion_judgments':sum(len(o['criterion_ids']) for o in vectors),
            'shared_roots':['common predeclared oracle','same 17 content atoms','shared platform/model family'],
            'one_occurrence_per_format':True,'conditionally_independent_errors':'NOT_ESTABLISHED',
            'perfectly_correlated_errors':'NOT_ESTABLISHED','general_format_effect':'UNIDENTIFIED_BY_THIS_DESIGN',
            'restriction':'Do not convert twenty-four criterion judgments into twenty-four independent receiver trials; retain three response occurrences and all existing design ceilings.',
            'independent_reassessment_of_original_scoring':'NOT_PERFORMED'}
    else: raise AssertionError('Unimplemented authored source operation: '+kind)
    return _out(source,values)

def decorate_contract(c):
    """Replace only a member of the exact sixteen-member causal population."""
    if c['target']!='A1:DB-15' or c['source'] not in MEMBERS: return c
    m=MEMBERS[c['source']]; c=deepcopy(c)
    assert c['status']==m['new_status']
    output,consequence=receive_db15(c['source'])
    c.update({'source_case_locator':m['provenance'][0],
       'source_operand':m['actual_source_operand'],'source_output':m['changed_consequence'],
       'carrier_map':m['carrier']+' Interpretation: '+m['interpretation_mapping'],
       'receiving_operation':m['receiving_operation'],'argument':m['original_product_disposition']+' '+m['receiving_operation'],
       'consequence':consequence,'independent_premises':m['independent_premises'],
       'guard':'The named literal carrier and event/claim interpretation are used. '+m['independent_premises'],
       'adverse_or_nontrigger':m['reentry']+' Without a probability combination or qualitative independent-corroboration claim, DB-15 is not triggered.',
       'cost_and_cheaper_alternative':m['cheap_alternative']+' '+m['resource_consequences'],
       'evidence_ceiling':m['evidence_ceiling'],'reentry':m['reentry'],
       'QF02_original_product_disposition':m['original_product_disposition'],
       'QF02_before_contract':'corrections/qf02/QF02-BEFORE-CONTRACTS.json#'+m['old_contract_id'],
       'QF02_disposition':'corrections/qf02/QF02-MEMBER-DISPOSITIONS.json#'+m['id'],
       'QF02_receiving_analysis':output,
       'QF02_independent_opposite_reason':m['opposite']['independent_reason'],
       'IK-F01_disposition':'Superseded for this exact direction by substantive source-specific QF02 receiving; earlier author checking was not terminal qualification.'})
    if c['status']=='material':
        c['actual_received_output']=output
        c['source_case_model']={'carrier':m['carrier'],'actual_source_operand':m['actual_source_operand'],
              'receiving_operation':m['receiving_operation'],'result':consequence,'independent_premises':m['independent_premises'],'reentry':m['reentry']}
        c['actual_output_status']='AUTHOR_CONSTRUCTED_BOUND_PARTIAL_RECEIVING; exact supplied finite or qualitative operand; no independent qualification'
    else:
        c['actual_received_output']=None
        c.pop('source_case_model',None); c.pop('actual_output_status',None)
    return c

def decorate_block(block):
    if block['id']=='IK-A3-DB-15-material':
        block=deepcopy(block)
        block['direction_argument']='Each retained member supplies its explicitly bound event identity, shared evidence root, selected-view relation, joint-world law or conditional-event restriction; see the individual QF02 contract operation.'
        block['rationale']='The former generic k/u relabeling rule is withdrawn. The thirteen retained members have distinct actual receiving operations. Shared witnesses are marked and do not multiply independent support.'
        block['guard']='The named probability or qualitative independent-corroboration claim consumes the particular bound partial operand. Calibration, full target proof and new trials are not prerequisites for a genuine qualitative restriction.'
        block['evidence']=['corrections/qf02/QF02-MEMBER-DISPOSITIONS.json','corrections/qf02/QF02-OPERANDS.json','corrections/qf02/QF02-CHECK-RESULTS.json']
    return block
