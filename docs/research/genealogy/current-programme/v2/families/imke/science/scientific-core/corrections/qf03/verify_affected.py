#!/usr/bin/env python3
"""Proportionate preparation checks, not independent scientific qualification."""
import argparse, ast, copy, hashlib, json, shutil, tempfile
from pathlib import Path
import qf03_apply
from policy_receiving import compute,closure
HERE=Path(__file__).resolve().parent

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

def run(baseline):
    baseline=Path(baseline).resolve(); core=baseline/'scientific-core'; branch=core/'studies/models_knowledge'
    receipt=json.loads((HERE/'baseline-receipt.json').read_text())
    source_checks=[]
    for f in receipt['files']:
        sha=hashlib.sha256((baseline/f['path']).read_bytes()).hexdigest()
        assert sha==f['sha256'],f['path']
        source_checks.append({'path':f['path'],'sha256':sha,'matches':True})
    inp=json.loads((HERE/'policy-inputs.json').read_text())
    output=compute(inp)
    assert output==json.loads((HERE/'policy-results.json').read_text())
    delta=qf03_apply.load_delta()
    assert len(delta['directions'])==19
    assert all(d['causal_copy_check']['identical'] and d['old_claim_disposition']=='WITHDRAWN_UNSUPPORTED_SEPARATE_REVERSE_PRODUCT' for d in delta['directions'])
    names={'pairs':'pair-accounting.json','blocks':'blocks.json','contracts':'contracts.json','rows':'row-summary.json'}
    objects={k:json.loads((branch/f).read_text()) for k,f in names.items()}
    meta=objects['pairs']['metadata']
    before=copy.deepcopy(objects)
    integration=qf03_apply.apply_records(objects['pairs']['pairs'],objects['blocks']['blocks'],objects['contracts']['contracts'],objects['rows']['rows'],meta)
    # Also exercise the structural path produced by the corrected selected-member
    # file: the generator has already moved eight members to its original U block.
    replay=copy.deepcopy(before);narrowed={d['target'] for d in delta['directions'] if d['new_status']=='examined_unresolved'}
    old_m=next(b for b in replay['blocks']['blocks'] if b['id']=='MK-B-DSR-P08-R-M')
    old_u=next(b for b in replay['blocks']['blocks'] if b['id']=='MK-B-DSR-P08-R-U')
    old_u['target_ids']+= [t for t in old_m['target_ids'] if t in narrowed]
    old_u['member_bindings']+= [x for x in old_m['member_bindings'] if x['a2_id'] in narrowed]
    old_m['target_ids']=[t for t in old_m['target_ids'] if t not in narrowed]
    old_m['member_bindings']=[x for x in old_m['member_bindings'] if x['a2_id'] not in narrowed]
    for pair in replay['pairs']['pairs']:
        if pair['right']=='A3:DSR-P08' and pair['left'] in narrowed:
            pair['reverse']={'status':'examined_unresolved','block_id':'MK-B-DSR-P08-R-U','contract_ids':[]}
    qf03_apply.apply_records(replay['pairs']['pairs'],replay['blocks']['blocks'],replay['contracts']['contracts'],replay['rows']['rows'],replay['pairs']['metadata'])
    assert replay['pairs']['pairs']==objects['pairs']['pairs']
    assert replay['blocks']['blocks']==objects['blocks']['blocks']
    # Do not regenerate unrelated scientific operands. Compare serialized payloads.
    old_control=receipt['nonworsening_control_pair']
    assert next(x for x in objects['pairs']['pairs'] if x['id']==old_control['id'])==old_control
    assert receipt['nonworsening_control_actual_result']['received_common']['actions']==[]
    assert [x['delta'] for x in receipt['nonworsening_control_actual_result']['inherited_selected_transition_rows']]==[1,-3]
    # Validate the patched causal function in isolation. No original scientific
    # suite, generator population construction, or source experiment is rerun.
    original_tree=ast.parse((branch/'build_accounting.py').read_text())
    revised_tree=ast.parse((HERE/'build_accounting.py.corrected').read_text())
    generated=qf03_apply.correct_generator_text((branch/'build_accounting.py').read_text())
    assert generated==(HERE/'build_accounting.py.corrected').read_text()
    assert qf03_apply.correct_generator_text(generated)==generated
    namespace={}
    for node in original_tree.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ['D','R','OUTCOME_TYPES']:
            namespace[node.targets[0].id]=ast.literal_eval(node.value)
    fn=next(x for x in revised_tree.body if isinstance(x,ast.FunctionDef) and x.name=='partial_result')
    namespace['qf03_receiver_result']=qf03_apply.receiver_result
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'corrected partial_result','exec'),namespace)
    causal=[]
    for d in delta['directions']:
        pid=d['target'].split(':')[1]
        r=namespace['partial_result']('DSR-P08',pid,'reverse')
        if d['new_status']=='material':
            assert r and r['actual_output']==d['actual_output']
            assert r['established_or_constraining_content']!=d['causal_copy_check']['a2_content']
        else:assert r is None
        f=namespace['partial_result']('DSR-P08',pid,'forward')
        assert f['established_or_constraining_content']==d['causal_copy_check']['a2_content']
        causal.append({'target':d['target'],'new_status':d['new_status'],'source_product_supplied':r is not None,'forward_unchanged':True})
    # Check the scientifically consequential premises, not just status fields.
    c=output['versions']['W100']['context']
    one={'typed_routing':frozenset(c['typed_routing'])}
    full={k:frozenset(v) for k,v in c.items()}
    before_imp='expected_miss_rate_ok' in closure(one,{'time_ok'})
    after_imp='expected_miss_rate_ok' in closure(full,{'time_ok'})
    assert before_imp and not after_imp
    small=output['versions']['W10']['rows']
    no_setup=small['typed_routing']['total_time']['decimal']-65
    assert no_setup==19 and no_setup<small['uniform_careful']['total_time']['decimal']
    wrong_fixed_count=small['uniform_fast']['expected_misses']['decimal']<=2
    assert wrong_fixed_count and not small['uniform_fast']['feasible']
    real_intersection=set(output['versions']['W100']['cost_minimal_within_three'])&set(output['versions']['W10']['cost_minimal_within_three'])
    erased_intersection={'some_feasible_policy'}&{'some_feasible_policy'}
    assert not real_intersection and erased_intersection
    controls={
      'actual_counterexample_changes_implication':{'before_partial_context':before_imp,'after_received_F':after_imp},
      'fixed_setup_is_consequential':{'true_routing_cost_W10':84,'incorrect_if_setup_omitted':no_setup,'careful_cost':80,'result':'Omitting source setup reverses the cost comparison.'},
      'normalized_expected_rate_is_consequential':{'actual_W10_miss_limit':0.2,'incorrect_fixed_count_limit':2,'wrong_limit_accepts_fast':wrong_fixed_count,'actual_limit_rejects_fast':True},
      'policy_identity_is_consequential':{'actual_common_cost_optimal':[],'false_result_if_C_and_R_relabelled_as_same_action':sorted(erased_intersection)},
      'degenerate_prior_changes_no_query_baseline':{'trusted_known_W10_no_query_best':80,'perfect_query_processing_best':80,'value_before_query_cost':0,'fixed_robust_R_comparator_cost':84,'scope':'4p-c is the comparison with R; it is not optimal information value after the live denominator collapses to W10.'},
      'nonworsening_control_preserved':receipt['nonworsening_control_actual_result'],
      'no_whole_receiver_required':{'FCA02':'One actual counterexample is credited without claiming complete oracle theory.','DIA07':'A conditional 4p-c criterion is credited with p,c and actual inquiry reliability independent.'},
      'no_false_graph_credit':{'GTS01':'Valid forward retained; no reverse output without a graph-specific map.'}}
    # Exercise the actual installation API in an isolated transient copy of only
    # its affected files. All writes stay in this lane and are removed afterwards.
    with tempfile.TemporaryDirectory(prefix='integration-replay-',dir=HERE) as tmp:
        root=Path(tmp); testcore=root/'scientific-core'; testbranch=testcore/'studies/models_knowledge'
        testbranch.mkdir(parents=True)
        for n in ['pair-accounting.json','blocks.json','contracts.json','row-summary.json','a2-semantic-bindings.json','build_accounting.py','material_members.json']:
            shutil.copy2(branch/n,testbranch/n)
        for f in receipt['files']:
            if f['path'].startswith('inputs/'):
                dest=root/f['path'];dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(baseline/f['path'],dest)
        installed=qf03_apply.apply_overlay(testcore)
        assert installed['causal_generator_correction']['changed_this_call']
        assert installed['material_selection_correction']['old_reverse_count_this_call']==19
        assert installed['material_selection_correction']['current_reverse_count']==11
        second=qf03_apply.apply_overlay(testcore)
        assert not second['causal_generator_correction']['changed_this_call']
        assert second['material_selection_correction']['old_reverse_count_this_call']==11
        assert (testbranch/'build_accounting.py').read_text()==generated
        installation={'first_call':installed['causal_generator_correction'],'second_call':second['causal_generator_correction'],
                      'selection_correction':installed['material_selection_correction'],
                      'regenerated_U_block_partition_matches_baseline_overlay':True,
                      'idempotent':True,'all_temporary_files_removed_on_exit':True}
    result={'role':'S author preparation verification; no independent terminal judgment',
       'status':'PASS','source_digest_checks':source_checks,'new_receiving_replay':'Matches policy-results.json exactly',
       'causal_function_checks':causal,'integration':integration,'affected_scientific_discriminators':controls,
       'installation_API_replay':installation,
       'unchanged_parent_suites_rerun':0,'unchanged_S_studies_rerun':0,
       'scope':'One finite receiving construction, its exact causal population and preservation controls; no empirical/general-purpose campaign.'}
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('baseline_package',type=Path);a=p.parse_args()
    result=run(a.baseline_package)
    (HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':result['status'],'source_digests':len(result['source_digest_checks']),
        'causal_members':len(result['causal_function_checks']), 'integration':result['integration']}))
