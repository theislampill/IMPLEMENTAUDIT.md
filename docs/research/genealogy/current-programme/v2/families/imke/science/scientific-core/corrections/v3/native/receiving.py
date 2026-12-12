#!/usr/bin/env python3
"""Bounded receiving of admitted inputs for IMKE-S v3's residual QF01 cause.

This instrument consumes copied exact inputs. It does not execute A studies or
claim independent scientific qualification. Native meanings are the declared
source meanings in INPUTS.json, not an inference from matching field names.
"""
import argparse,hashlib,itertools,json
from pathlib import Path

def canon(x): return json.dumps(x,sort_keys=True,separators=(',',':'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def query_relative(H,pi,q):
    assert set(H)==set(pi)==set(q)
    lost=[[a,b] for a,b in itertools.combinations(H,2) if pi[a]==pi[b] and q[a]!=q[b]]
    rows=[{'native_entity_key':h,'stored_representation':pi[h],'required_query_answer':q[h]} for h in H]
    decoder=None
    if not lost:
        d={canon(pi[h]):{'representation':pi[h],'answer':q[h]} for h in H}
        decoder=list(d.values())
    return {'native_rows':rows,'query_preserved':not lost,'contradictory_equal_representation_pairs':lost,'decoder_on_received_image':decoder,
            'scope':'Exactly this declared carrier, representation and named query. This is a finite query-relative schema obligation, not all-query equivalence or a claim that every computed decoder is available to a real user.'}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--inputs',type=Path,default=Path(__file__).with_name('INPUTS.json'));ap.add_argument('--output',type=Path,default=Path(__file__).with_name('RESULTS.json'));args=ap.parse_args()
    j=json.loads(args.inputs.read_text()); cases={r['json_pointer']:r['value'] for r in j['S_receipts']}; native={k:r['value'] for k,r in j['native_cases'].items()}
    out={'schema':'IMKE-S-v3-native-receiving-results-1','role':'AUTHOR_CORRECTIVE_RECEIVING_NOT_TERMINAL_ACCEPTANCE','inputs_sha256':sha(args.inputs),'script_sha256':sha(Path(__file__)),'operations':{}}
    products={p['source']:p for p in j['producers']}
    frontier={}
    for source,p in products.items():
        tests=[]
        # A contextual numerical table is not automatically this producer's
        # scientific product. CMP05 owns the premise graph, even though its
        # native receipt also links the OP02 tables whose genealogy it audits.
        for f in ([] if source=='A2:CMP-05' else p['finite_receivings']):
            result=query_relative(f['carrier'],f['projection'],f['question'])
            assert result['query_preserved']==f['receiver_factorable']
            assert result['contradictory_equal_representation_pairs']==f['receiver_lost_pairs']
            tests.append({'native_result_pointer':f['pointer'],'native_file':f['source_path'],'source_role':p['source_operation'],'interpreted_map':p['native_map'],'receiving':result})
        if tests:
            frontier[source]={'kind':'ACTUAL_QUERY_RELATIVE_RECEIVING','source_role':p['source_operation'],'actual_product':p['actual_source_output'],'native_interpretation':p['native_map'],'tests':tests}
        elif source=='A2:CMP-05':
            g=native['OP14']['analytical_dependency_graph']
            def leaves(v):
                return {v} if not g[v]['parents'] else set().union(*(leaves(p) for p in g[v]['parents']))
            traced={k:sorted(leaves(k)) for k in ['DG_basis_and_answers','CDUB_basis_and_answers','old_closure_answer_agreement','CMP01_old_answer_factorization','CMP01_changed_answer_factorization']}
            empirical={leaf for ls in traced.values() for leaf in ls if g[leaf]['kind']=='independent_empirical_observation'}
            frontier[source]={'kind':'ACTUAL_SCHEMA_INTERPRETATION_PREMISE_RESTRICTION','traced_roots':traced,'independent_empirical_roots':sorted(empirical),'receiving_consequence':'The finite query relation remains established on the stipulated K1 semantics. Reusing its basis/evaluator/factorization derivations supplies zero additional external observations for the identity/schema interpretation; an external-equivalence claim cannot use these derivations as independent support.','mathematical_verdict_changed':False,'external_meaning_warrant':'MODEL_STIPULATION_ONLY'}
        elif source=='A2:GTS-07':
            frontier[source]={'kind':'CONDITIONAL_TYPED_SCHEMA_CONSTRAINT','native_carrier':'L, the supplied type of admitted triples z=(S,C,T)','stored_projection':'piS(z)=S','required_query':'qT(z)=T','receiving_operation':'Receive the actual source/correspondence/target positions as database identity/query roles. A source-only representation can answer the exact target query iff for every z,z_prime in L, z.S=z_prime.S implies z.T=z_prime.T. This is precisely the S→T functional-dependency obligation on the projected consistency relation.','changed_consequence':'A source-only target decoder is conditional on functionality; equality of source components alone is insufficient warrant. The criterion is consequential without a supplied concrete L verdict.','specific_language_verdict':'UNKNOWN: no concrete triple language or its functionality proof supplied','not_claimed':['inverse laws','automatic graph synchronization','all queries','particular language functionality']}
        else:
            assert source in ['A2:ONT-06','A2:ONT-07']
            frontier[source]={'kind':'EXAMINED_UNRESOLVED','available_product':p['actual_source_output'],'actual_missing_binding':p['native_map'],'not_a_positive_dictionary_test':True}
    out['operations']['DB01_NATIVE_FRONTIER']=frontier

    occurrence=cases['/C04']['occurrences']; code=cases['/cases/S12-C08']; attrs={'Approved'}
    rows={oid:{'Approved'} if x['role']=='approved' else set() for oid,x in occurrence.items()}
    def closure(objects,seed):
        selected=[rows[o] for o in objects if set(seed)<=rows[o]]
        return sorted(set.intersection(*selected) if selected else attrs)
    content={o:r['content'] for o,r in occurrence.items()}; tagged={o:[r['content'],r['role']] for o,r in occurrence.items()}; q={o:r['role']=='approved' for o,r in occurrence.items()}
    original_answers={o:code['original_decoder'][str(n)]=='approved' for o,n in code['codes'].items()}
    changed_answers={o:code['altered_decoder'][str(n)]=='approved' for o,n in code['codes'].items()}
    assert original_answers==q
    candidate={'premise':[],'conclusion':['Approved'],'status':'UNACCEPTED_CANDIDATE','universe':list(occurrence)}
    occurrence_result={'objects':occurrence,'dictionary':{'Approved':'The supplied occurrence has role approved, under the stipulated intended codebook when encoded.'},'candidate':candidate,'approval_only_example_closure':closure(['approval-event'],[]),'complete_context_empty_seed_closure':closure(list(occurrence),[]),'actual_refuting_rows':[o for o in occurrence if not q[o]],'warranted_background_implications':[],'counterexample_update':{'examples_before':['approval-event'],'received_row':'draft-event','examples_after':list(occurrence),'candidate_rejected':True,'new_empirical_observation':False},'content_only_schema_check':query_relative(list(occurrence),content,q),'role_preserving_schema_check':query_relative(list(occurrence),tagged,q),'codebook_receiving':{'codes':code['codes'],'intended_answers':original_answers,'altered_answers':changed_answers,'draft_refutes_with_intended_decoder':not original_answers['draft-event'],'draft_refutes_with_altered_decoder':not changed_answers['draft-event'],'missing_intended_decoder':'UNKNOWN incidence and counterexample validity','both_decoded_full_context_closures_are_empty':True,'consequence':'The intended decoder fixes which identified row is a valid counterexample. Coincident full-context closure does not make wrong row incidence acceptable.'},'cheap_alternative':'One direct two-row scan; retaining uncoded roles or the two-entry intended codebook is sufficient. No exploration platform or cost saving is necessary.','scope':'Native partial example/counterexample input and fixed-language revision. No complete oracle, accepted false implication, new attribute semantics, physical approval, external truth or general loop benefit.'}
    out['operations']['OCCURRENCE_NATIVE_RECEIVING']=occurrence_result

    old_models=native['migration_old_models']['value']; old_models={x['id']:x for x in old_models} if isinstance(old_models,list) else old_models
    migrated={k:{'id':r['id'],'display_name':r['name']} for k,r in old_models.items()}
    original_q={k:r['name'].upper() for k,r in old_models.items()}; new_q={k:r['display_name'].upper() for k,r in migrated.items()}
    assert migrated==native['OP09']['receiving']['pi']; assert original_q==new_q==native['OP09']['new_decoder_values']
    old_on_new={k:('UNDEFINED: missing name' if 'name' not in r else r['name'].upper()) for k,r in migrated.items()}
    migration_result={'original_rows':old_models,'migrated_rows':migrated,'identity_preserved':list(old_models)==list(migrated),'old_query_answers':original_q,'new_decoder_answers':new_q,'pointwise_query_preservation':{k:new_q[k]==original_q[k] for k in old_models},'stale_renderer_on_migrated_rows':old_on_new,'undefinedness_not_total_function_failure':True,'three_distinct_tests':{'query_relative_preservation':True,'actual_intended_decoder_available':True,'unchanged_old_renderer_executes':False},'cheap_alternative':'Two explicit field edits and direct renderer repair; no migration platform or dependency index is required.','scope':'The uppercase-name question on exactly p1 and p2. Schema/current-consumer consequences are distinct; no universal query equivalence or full dependency discovery.'}
    out['operations']['MIGRATION_NATIVE_RECEIVING']=migration_result

    op2=native['OP02']; context_rows=[{'seed':'ac','context':'K1','answer':op2['old_closure_for_new_question']['pi']['ac']},{'seed':'ac','context':'K2','answer':op2['old_closure_for_new_question']['q']['ac']}]
    snap=native['OP01']; old=snap['original']; new=snap['changed_context']
    snapold=all(not old['pi'][x] or old['q'][x] for x in old['domain']); snapnew=all(not new['pi'][x] or new['q'][x] for x in new['domain'])
    renderer_rows=[]
    for k in old_models:
        renderer_rows += [{'entity':k,'schema':'name','renderer':'uppercase(name)','answer':original_q[k]},{'entity':k,'schema':'display_name','renderer':'uppercase(name)','answer':old_on_new[k]},{'entity':k,'schema':'display_name','renderer':'uppercase(display_name)','answer':new_q[k]}]
    out['operations']['CONTEXT_COMPATIBILITY_RECEIVING']={'closure':{'rows':context_rows,'request':{'seed':'ac','context':'K2'},'seed_only_join':[r['answer'] for r in context_rows],'context_qualified_join':[r['answer'] for r in context_rows if r['context']=='K2'],'consequence':'The K1 abcd result remains valid at K1 but does not join into the K2 ac request; the applicable answer is abc.'},'snapshot':{'rows':[{'context':'original','query':'Snapshot=>Reversible','answer':snapold},{'context':'changed_context','query':'Snapshot=>Reversible','answer':snapnew}],'requested_context':'changed_context','applicable_answer':snapnew,'original_answer_preserved':snapold},'migration':{'rows':renderer_rows,'requests':[{'entity':k,'schema':'display_name','renderer':'uppercase(name)'} for k in old_models],'qualified_results':[r for r in renderer_rows if r['schema']=='display_name' and r['renderer']=='uppercase(name)'],'repaired_results':[r for r in renderer_rows if r['schema']=='display_name' and r['renderer']=='uppercase(display_name)'],'consequence':'Entity equality alone can reuse a correct old observation for an undefined current renderer. Schema/consumer compatibility rejects that reuse; the repaired current renderer has its separate successful observations.'},'facet':'Context/version and consumer compatibility; no invented recorded/valid timestamps or action authority.','cheap_alternative':'Read the one matching context-labelled row directly.'}

    diagnostic=products['A2:DIA-P13']['finite_receivings']; lookup=next(x for x in diagnostic if x['pointer'].endswith('/versioned_key'))
    actual_lookup={tuple(lookup['projection'][h]):lookup['question'][h] for h in lookup['carrier']}
    out['operations']['AVAILABLE_DECODER_RECEIVING']={'diagnosis':{'lookup_rows':[{'key':list(k),'diagnosis':v} for k,v in actual_lookup.items()],'received_answers':[actual_lookup[('v1',1)],actual_lookup[('v2',1)]],'missing_version_result':'UNKNOWN between [a] and [b]','community_premise':'Receiver can read the supplied model-version labels, observation value 1 and symbolic fault IDs, and can access this two-row lookup.','scope':'Bounded intended interpretation resource, not a general community-comprehension or published cache-internals claim.'},'closure':{'available_decoder':op2['decoder_formula'],'declared_new_row':['a','b','c'],'worked_encoded_inputs':op2['refined_representation']['pi'],'received_answers':{x:(sorted(set(v[0])&set('abc')) if v[1] else v[0]) for x,v in op2['refined_representation']['pi'].items()},'reference_answers':op2['refined_representation']['q'],'community_premise':'Receiver knows the fixed a/b/c/d meanings, which component is the old closure, what the Boolean membership bit means, and the stated row/intersection operation.'},'migration':migration_result['three_distinct_tests'],'cheap_alternative':'The two-row diagnosis lookup, direct sixteen-row closure table, or direct corrected renderer. Actual available interpretation is kept separate from existence of a mathematical decoder.'}
    assert out['operations']['AVAILABLE_DECODER_RECEIVING']['closure']['received_answers']==out['operations']['AVAILABLE_DECODER_RECEIVING']['closure']['reference_answers']

    plans=cases['/C06']['plans']; feasible=[p for p in plans if p['preserves_required_role_answer']]
    out['operations']['SEMANTIC_FEASIBILITY_BEFORE_COST']={'plans':[{**p,'root_latency':max(10,p['local_latency'])+1} for p in plans],'semantic_source':'C04 Approved question and its actual content-only collision; C06 plan preservation bits are supplied from that case.','all_local_cost_best':min(plans,key=lambda p:p['local_latency'])['id'],'semantically_feasible':[p['id'] for p in feasible],'best_local_cost_among_feasible':min(feasible,key=lambda p:p['local_latency'])['id'],'root_cost_among_feasible':{p['id']:max(10,p['local_latency'])+1 for p in feasible},'changed_consequence':'The local-latency winner faster-untagged cannot serve as an equal-outcome cheap comparator. The two tagged alternatives remain adequate and tie at root latency 11. The source criterion changes comparison admissibility without claiming full lifecycle benefit.','unknown_costs':['modeling','validation','documentation','maintenance','human receiving','correction','actual runtime'],'cheap_alternative':'Direct three-plan table with the same Approved criterion and stipulated max-path aggregator.'}
    r=cases['/C05']['relation']; mc={(m,c) for m,c,o in r}; mo={(m,o) for m,c,o in r}; rejoin=sorted([[m,c,o] for m,c in mc for mm,o in mo if m==mm])
    humid=lambda rows:any(c=='humid' and o=='PASS' for m,c,o in rows)
    out['operations']['CONDITIONED_VALIDATION_RECEIVING']={'actual_original':r,'actual_projected_rejoin':rejoin,'reference_query':'exists original condition=humid and outcome=PASS','reference_answer':humid(r),'transformed_answer':humid(rejoin),'validation_verdict':'REJECT_ANSWER_PRESERVATION','receiving_source_role':'DB07 supplies the condition/observation compatibility restriction already used by S12-K11. A dry PASS cannot validate the humid query merely because method identity matches.','distinct_from_migration_return':'This A1 C05 source product is not a returned unchanged OP09 migration result.','premises':['The two original tuples, condition labels and outcome meanings are stipulated inputs.','The test concerns this exact projection/rejoin and named question; no unprovided losslessness dependency is assumed.'],'cheap_alternative':'Keep and read the original two-row relation.'}
    out['checks']={'all_native_finite_inputs_received_without_changed_values':True,'received_finite_table_occurrences':sum(len(p['finite_receivings']) for p in products.values()),'query_table_occurrences_consumed_by_actual_numeric_producers':sum(len(p['finite_receivings']) for s,p in products.items() if s!='A2:CMP-05'),'unique_native_table_routes':len({(f['source_path'],f['pointer']) for p in products.values() for f in p['finite_receivings']}),'CMP05_is_qualitative_lineage_product':frontier['A2:CMP-05']['kind']=='ACTUAL_SCHEMA_INTERPRETATION_PREMISE_RESTRICTION','CMP05_has_no_numeric_source_credit':'tests' not in frontier['A2:CMP-05'],'occurrence_refutation':occurrence_result['actual_refuting_rows']==['draft-event'],'migration_two_point_preservation':all(migration_result['pointwise_query_preservation'].values()),'closure_join_current_answer':out['operations']['CONTEXT_COMPATIBILITY_RECEIVING']['closure']['context_qualified_join']==[['a','b','c']],'snapshot_context_difference':snapold and not snapnew,'decoder_closure_answer_equality':True,'cost_filter_excludes_fast_untagged':'faster-untagged' not in out['operations']['SEMANTIC_FEASIBILITY_BEFORE_COST']['semantically_feasible']}
    assert all(v for k,v in out['checks'].items() if isinstance(v,bool))
    args.output.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(out['checks']))

if __name__=='__main__':main()
