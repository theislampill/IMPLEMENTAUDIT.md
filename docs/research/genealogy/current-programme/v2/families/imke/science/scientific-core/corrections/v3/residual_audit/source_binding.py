"""Source-and-construction dispatch, with no source-only product fallback."""
def bind_source(x,I,R,PROD):
    s=x['source']; path=x['result_pointer']; sid=s.split(':')[1]
    cases={k:v['value'] for k,v in I['cases'].items()}; S=cases['S_results'];SI=cases['S_inputs'];O=cases['other_inputs'];OR=cases['other_results']
    def s_bind(case_ids,value,guards):
        refs=[]
        for i,e in enumerate(I['inventory']):
            if e['id'] not in ['QF01_INVENTORY_S12-'+c for c in case_ids]:continue
            for j,b in enumerate(e.get('source_bindings',[])):
                if b['source']==s:refs.append({'path':I['inventory_receipt']['path'],'sha256':I['inventory_receipt']['sha256'],'json_pointer':f'/producers_and_constructions/{i}/source_bindings/{j}','value':b})
        if not refs:raise ValueError('No actual S source binding '+s+' '+str(case_ids)+' '+path)
        return {'source_id':s,'construction_ids':['S12-'+c for c in case_ids],'source_owned_value':value,'source_role':x['source_role'],'actual_binding_receipts':refs,'other_supplied_arguments':'Exact carrier, interpretation and reference values remain separately supplied in INPUTS.json /cases. The receiver output is in receiving_output, not attributed to this source.'},guards,refs
    def native(construction,value,guards,case_key,subpointer=''):
        rec=I['cases'][case_key]
        ref={k:rec[k] for k in ['path','sha256','json_pointer']}
        ref['json_pointer']=ref['json_pointer']+subpointer
        p=PROD.get(s)
        role_ref=p.get('native_role_receipt',p.get('native_receipt')) if p else None
        return {'source_id':s,'construction_ids':[construction],'source_owned_value':value,'source_role':x['source_role'],'actual_binding_receipts':[ref]+([role_ref] if role_ref else []),'other_supplied_arguments':'Other cases/operands in the complete receiving record are independently supplied; they are not all credited to this partial source.'},guards,[ref]
    c04guards=['The two activity-defined occurrence identities and their distinct draft/approval roles are independently supplied S12-C04 inputs.','Content equality, actual role interpretation and the Approved question are fixed.','A lawful modeled role edit does not establish that a new approval activity was observed.']
    c01guards=['C01 uses the literal fixed ranking, version2 scope, budget2 and Snapshot→Reversible question.','C02 removes access to r3 while reversible(r5) remains unknown; missing evidence is not proof that the underlying fact is absent.','Context-local/sample validity, warranted original-scope answer and external-world truth remain different.']
    c03guards=['The literal roots a:P,b:not P and not Q,c:Q and original record map are fixed.','Disabling an assertion changes a modeled active interpretation, not the historical record.','One received conflict is a necessary repair constraint and need not supply a complete repair policy or factual truth.']
    c05guards=['The original two tuples and the projection/rejoin are the exact S12-C05 carrier.','Method, condition and outcome retain their supplied meanings; method alone is not original-row identity.','The one-outcome background, where used, is the independently supplied C05 premise; no universal physical law is added.']
    c08guards=['Codes and original 0=draft,1=approved interpretation are fixed as supplied.','The altered or missing codebook is a different interpretation state, not a loss of injectivity.','The receiving claim concerns modeled role decoding, not measured human comprehension or external event authenticity.']
    c04value={
      'FCA-04':{'content_only_equal_pair':S['S12-C04']['content_only_losses'],'role_preserving_loss_pairs':S['S12-C04']['content_role_losses']},
      'FCA-05':{'selected_required_feature':'role','content_only_rejected_pair':S['S12-C04']['content_only_losses'],'content_role_accepted':not S['S12-C04']['content_role_losses']},
      'MDE-01':{'retained_content_equal':True,'collapsed_role_distinction':S['S12-C04']['content_only_losses'],'role_preserving_observation':not S['S12-C04']['content_role_losses']},
      'MDE-02':{'pi0_preserves_Approved':False,'pi0_counterexample':S['S12-C04']['content_only_losses'],'pi1_preserves_Approved':True},
      'CMP-01':{'pi0_factorable':False,'pi0_lost_pairs':S['S12-C04']['content_only_losses'],'pi1_factorable':True,'pi1_lost_pairs':S['S12-C04']['content_role_losses']},
      'ONT-03':{'competency_question':'Approved(occurrence)','required_answers':{'draft-event':False,'approval-event':True},'content_only_candidate_mismatch':S['S12-C04']['content_only_losses']},
      'MDE-03':{'law_results':S['S12-C04']['lens_laws'],'actual_constructed_edit':S['S12-C04']['lawful_but_historically_unwarranted_edit']}}
    if s.startswith('A2:') and path in ['/DB05/OCCURRENCE','/DB02/MDE-03','/AR04/MDE-03']:
        return s_bind(['C04'],c04value[sid],c04guards)
    if path=='/AR01':
        if sid in ['MDE-05','MDE-06','CMP-03']:
            val={'candidate_assessments':S['S12-C06']['plans'],'feasible_candidate_ids':S['S12-C06']['feasible_ids'],'source_role':x['source_role']}
            return s_bind(['C06'],val,c04guards+['The candidate feasibility and root max-path values are the stipulated C06 construction; unknown lifecycle costs remain unknown.'])
        return s_bind(['C04'],c04value[sid],c04guards)
    if path in ['/DB08/CODEBOOK_INTERPRETATION','/AR05/CODEBOOK','/AR02_CODEBOOK']:
        val={'MDE-01':{'retained_codes':S['S12-C08']['codes'],'original_role_answers':S['S12-C08']['original_decoded_approval_answers'],'altered_role_answers':S['S12-C08']['altered_decoded_approval_answers']},'MDE-02':{'expected_mapped_observations':S['S12-C08']['original_decoded_approval_answers'],'actual_altered_decoder_observations':S['S12-C08']['altered_decoded_approval_answers']},'CMP-01':{'representation_fiber_losses':S['S12-C08']['representation_fiber_losses'],'determinacy_distinct_from_intended_decoder':True,'missing_decoder_status':S['S12-C08']['missing_decoder_status']}}[sid]
        return s_bind(['C08'],val,c08guards)
    if path in ['/C01','/DB02/IMPLICATION','/DB05/C02','/DB13/CMP-06']:
        vals={
          'FCA-01':{'candidate_implication':'Snapshot→Reversible','sample_validity':S['S12-C01']['refill_sample_implication'],'intended_scope':'current version2 represented objects'},
          'FCA-02':{'typed_question':'Snapshot→Reversible at current represented scope','counterexample_shape':{'snapshot':True,'reversible':False},'C02_known_negative_witnesses':S['S12-C02']['explicit_negative_witnesses']},
          'FCA-03':{'unknown_cell':'reversible(r5)','actual_completions':S['S12-C02']['completion_results']},
          'FCA-05':{'selected_view':S['S12-C01']['qualify_with_refill'],'omitted_decisive_counterexample':'r3','selected_implication':S['S12-C01']['refill_sample_implication'],'full_current_implication':S['S12-C01']['complete_known_current_implication']},
          'CMP-06':{'fixed_language_question':'Snapshot→Reversible','C01_received_counterexample':S['S12-C01']['explicit_counterexample_query'],'C02_question_state':'UNKNOWN','C02_unknown_cell':'reversible(r5)'}}
        ids=['C02'] if path=='/DB05/C02' else ['C01','C02']
        return s_bind(ids,vals[sid],c01guards)
    if path=='/DB02/ONT-02':
        return s_bind(['C05'],{'original_humid_observations':S['S12-C05']['humid_diagnosis_observations_original'],'rejoined_humid_observations':S['S12-C05']['humid_diagnosis_observations_rejoin'],'one_outcome_background':'Independently supplied; both PASS and FAIL under the same humid condition are inconsistent with it.'},c05guards)
    if path=='/DB02/REPAIRS':
        return s_bind(['C03'],{'native_repair_alternatives':S['S12-C03']['subset_minimal_root_repairs'],'native_repair_views':S['S12-C03']['repair_views'],'source_role':'complete finite minimal root-removal output' if sid=='DIA-P03' else 'proposed current-interpretation correction designs; empirical performance unobserved'},c03guards)
    if path=='/AR04/CMP-05':
        return s_bind(['C03','C07'],{'root':'b','display_descendants':['record-b','copied-description-b'],'independent_event_count':1,'numeric_likelihood_attribution':False},c03guards)
    if path=='/AR04/ONT-05':
        return s_bind(['C03'],{'partial_conflict':['a','b'],'formulas':{k:S['S12-C03']['root_formulas'][k] for k in ['a','b']},'full_repair_certified':False},c03guards)
    if path=='/C05_FAMILY':
        value,guards,refs=s_bind(['C05'],x['source_product_override'],c05guards)
        value['other_supplied_arguments']=x['shared_context_arguments']
        return value,guards,refs
    if path=='/C05_FCA_SCALE' and s.startswith('A1:'):
        value,guards,refs=s_bind(['C05'],x['source_product_override'],c05guards)
        value['other_supplied_arguments']=x['shared_context_arguments']
        contract=I['cases']['S12_K11'];ref={k:contract[k] for k in ['path','sha256','json_pointer']}
        refs.append(ref)
        return value,guards+['S12-K11 supplies tuple→observation identity and nominal predicate meanings; the complete five-column incidence and closed-preimage enumeration are new bounded execution here.'],refs
    if path=='/C05_FCA_SCALE' and s=='A2:FCA-04':
        v=R['C05_FCA_SCALE']
        return {'source_id':s,'construction_ids':['V3-FCA04-C05-SCALE-CERTIFICATE'],'source_owned_value':{'actual_scale':v['actual_scale'],'closed_preimage_certificate':v['all_target_closed_extent_preimages'],'closure_compatible':v['closure_compatible'],'target_extent':v['target_humid_PASS_extent'],'source_preimage':v['source_preimage']},'source_role':x['source_role'],'actual_binding_receipts':[{'path':'corrections/v3/residual_audit/RESULTS.json','json_pointer':'/C05_FCA_SCALE'}, {k:I['cases']['S12_K11'][k] for k in ['path','sha256','json_pointer']}],'other_supplied_arguments':'Original C05 rows and interpretations are independent A1/S inputs; the newly checked scale certificate is the A2 product.'},c05guards+['This new source result checks exactly the native FCA04 preimage operation on the already supplied map.'],[{k:I['cases']['S12_K11'][k] for k in ['path','sha256','json_pointer']}]
    if path=='/DB04_CMP05_ROOT_QUERY':
        value,guards,refs=s_bind(['C03','C07'],{'one_root':'b','display_descendants':['record-b','copied-description-b'],'native_OP14_parent_DAG':O['evidence_dependencies'],'numeric_OP02_table_attribution':False},c03guards)
        value['construction_ids'].append('OP14')
        rec=I['cases']['other_inputs'];ref={k:rec[k] for k in ['path','sha256','json_pointer']};ref['json_pointer']+='/evidence_dependencies'
        refs.append(ref)
        return value,guards+['The receiver creates typed root/entity set queries; the source remains qualitative genealogy.','Formal premise roots are not automatically independent empirical observations.'],refs
    if path=='/C03_JOINT':return s_bind(['C03'],x['source_product_override'],c03guards)
    if path=='/C01_MODEL_VIEW':return s_bind(['C01','C02'],x['source_product_override'],c01guards)
    if s=='A1:DB-05' and path in ['/DB05/INCIDENT','/DB05/OCCURRENCE']:
        value=R['DB05'][path.rsplit('/',1)[1]]
        return {'source_id':s,'construction_ids':['V3-DB05-EPISTEMIC-ENVELOPE'],'source_owned_value':{'definition':'E(v)={q(h):pi(h)=v}','computed_possible_answer_sets':value['fibers'],'new_required_question':value['epistemic_envelope_question']},'actual_binding_receipts':[{'path':'corrections/v3/residual_audit/RESULTS.json','json_pointer':path}],'source_role':x['source_role'],'other_supplied_arguments':'The A2 receiver independently supplies its concrete scale/model/transform/factorization operation; the old exact q remains separate.'},['A1 DB05 supplies certain/possible answer semantics; the source H/pi/q remains the independently provided native carrier.','The envelope is a different explicit output contract; a nonsingleton envelope does not recover the original exact answer.'],[]
    if s=='A1:DB-05' and path in ['/DB05/DIA-P03','/DB05/DIA-P08','/DB05/DIA-P06']:
        val={'negative_warrant_over_full_weak_model':False,'counterexample_required_for_query':'both_failed'} if not path.endswith('P06') else {'is_both_on_strong_live_set':'CERTAIN_FALSE','is_both_on_four_state_set':'UNKNOWN','exact_identity_not_settled':True}
        return {'source_id':s,'construction_ids':['V3-DB05-QUERY-WARRANT'],'source_owned_value':val,'source_role':x['source_role'],'actual_binding_receipts':[{'path':'corrections/v3/residual_audit/RESULTS.json','json_pointer':path}],'other_supplied_arguments':'The native diagnosis population/query is not credited as originally supplied by A1.'},['The source adds the DB05 query-relative negative-warrant or certainty criterion; it does not supply a new fault diagnosis.','Only the modeled output/query classes are assessed.'],[]
    op02guards=['K1/K2, the four attribute meanings and the new row u_abc are the exact supplied contexts.','The one-row addition decoder is not a general deletion/update strategy or minimal encoder.','Evaluator counts remain typed; basis extraction, ordering verification, indexes and storage are not free, and no empirical net advantage is claimed.']
    if path in ['/DB13/CLOSURE','/AR05/CLOSURE','/DB14/CLOSURE_REFERENCE']:
        if sid=='FCA-02':val={'versioned_closure_answers':O['closure']['all_closures'],'native_basis_comparison_certificate':O['closure']['basis_comparison_certificate']}
        elif sid=='FCA-05':val={'selected_answer_table':O['closure']['all_closures'],'table_entries':O['closure']['basis_comparison_certificate']['closure_table_entries'],'protected_query_scope':'The supplied attribute seeds; the current K2 question is distinct from the old K1 question.','other_evaluator_counts':'Independently supplied in the native basis comparison certificate, not originated by this selected-view role.'}
        elif sid=='CMP-06':val={'new_row':'u_abc={a,b,c}','invalidated_rule':'abc=>d','changed_seeds':['ac','bc','abc'],'native_old_new_answers':OR['OP02']['worked_pair'],'source_role':'actual typed question/context update'}
        else:raise ValueError('Unbound OP02 source '+s)
        return native('OP02',val,op02guards,'other_inputs','/closure')
    if path in ['/DB02/MDE-07','/DB14/LENS_REFERENCE']:
        return native('OP08',{'actual_bad_put_witness':OR['OP08']['native_bad_put_witness'],'named_reference':'GetPut/complement preservation on the supplied typed pair'},['The actual selected view and complement are distinct fields of the native lens state.','The received bad_put witness is finite; no new law-validation suite or broad translator claim.'],'other_results','/OP08')
    if path in ['/DB08/MIGRATION_VALIDATION','/DB14/MIGRATION_REFERENCE'] or path.startswith('/DB09/MDE-'):
        return native('OP09',{'source_role':x['source_role'],'old_records':O['migration_old_models_literal']['value'],'native_migration_receipt':O['migration']},['The declared name question, two retained person IDs and old/new field meanings are fixed.','The uppercase renderer observations and missing-name failure are supplied finite results.','Unaffected billing remains conditional on completeness of the supplied dependency map; no universal query preservation.'],'other_inputs','/migration')
    if path in ['/DB05/INCIDENT','/DB08/INCIDENT_CONVERSION','/DB02/ONTOLOGY_ALIGNMENT']:
        return native('OP04',{'intended_cases':OR['OP04']['meanings'],'scale':OR['OP04']['fault_question']['pi'],'required_fault_answers':OR['OP04']['fault_question']['q'],'required_inquiries':OR['OP04']['required_inquiry_question']['q'],'refined_view':OR['OP04']['refined_question']['pi'],'source_role':x['source_role']},['The f/o predicates and their intended meanings are explicit authored commitments.','The coarse Incident category is not a reliable sensor or an observed learned alignment.','The validity feature protects the declared inquiry; it is not a complete Safe-action menu.'],'other_results','/OP04')
    if path=='/DB05/MODULE':return native('OP07',O['module_query_case'],['The literal theory is T={A(a)}, module M=empty and query exists x A(x).','The received module guarantee covers a restricted query class, not every signature-only formula.'],'other_inputs','/module_query_case')
    if path=='/DB13/FCA-01':return native('OP01',O['snapshot'],['The four-row native snapshot fixture and its declared implication are fixed.','Typed direct row checks and64 closure seeds are not equal time units; broader theory output is a different output contract.'],'other_inputs','/snapshot')
    if path=='/DB13/DIAGNOSIS_POLICIES':
        val=PROD[s]['actual_source_output'] if sid=='DIA-P06' else {'native_required_question':PROD[s]['actual_source_output'],'same_task_policy_comparison':cases['query_cost']}
        return native('EX-V2-Q01',val,['The four hypotheses, deterministic truthful oracle, uniform prior and stated query costs are native stipulated inputs.','DIA06 supplies the actual typed query/partition; other queries and policy comparisons are independent supplied arguments. DIA07 supplies the inquiry objective/comparison.','Preparation, interpretation and maintenance costs remain unmeasured.'],'query_cost')
    if path=='/DB02/CMP-05':return native('OP14',{'premise_ledger':O['evidence_dependencies'],'source_role':'qualitative dependency and evidence-type restriction','numeric_table_attribution':False},['The two formal evaluation routes share the K1 premise root; u_abc is a stipulated edit.','No independent empirical root, probability calibration or numerical producer credit is manufactured.'],'other_inputs','/evidence_dependencies')
    if path in ['/DB02/CMP-04','/DB11/CMP-04']:return native('OP13',{'native_formulas':['x=y','y=z','x!=z'],'pair_witnesses':OR['OP13']['received_pair_witnesses'],'joint_witnesses':OR['OP13']['received_joint_witnesses']},['All formulas use the same supplied Boolean variables x,y,z.','No repair policy or external factual interpretation follows from a conflict.'],'other_results','/OP13')
    if path in ['/DB02/GRAPH','/DB13/GRAPH_REPAIR','/DB14/GRAPH_DELTA_REFERENCE'] or path.startswith('/DB09/GTS-'):
        assert s in PROD and s.startswith('A2:GTS-')
        val={'native_source_product':PROD[s]['actual_source_output'],'source_role':x['source_role']}
        if sid=='GTS-06':val['native_move_and_strategy_receipt']=cases['graph_inputs']['repair']
        return native('GR-CMP-V3',val,PROD[s].get('independent_premises',[]),'graph_inputs','/repair' if sid in ['GTS-05','GTS-06'] else '/fork')
    if (path.startswith('/DB05/DIA-P') or path.startswith('/DB02/DIA-P') or path=='/AR05/DIA-P13') and s.startswith('A2:DIA-P'):
        assert path.rsplit('/',1)[1]==sid
        return native('C3-'+sid,PROD[s]['actual_source_output'],PROD[s].get('independent_premises',[]),'diagnosis_inputs')
    raise ValueError('Missing source-and-construction binding; cannot select a producer default: '+s+' '+path)
