#!/usr/bin/env python3
"""New bounded S receiving of inherited DSR-W01/W05 values.

This executes neither constituent suite. The two workloads and three policies are
supplied analytical objects. The versioned context, policy-choice question,
same-information comparison and optional inquiry are explicitly new S receivers.
"""
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
POLICIES = ('uniform_fast', 'uniform_careful', 'typed_routing')
ATTRS = ('time_ok', 'expected_miss_rate_ok')

def powerset(values):
    return [frozenset(c) for n in range(len(values)+1) for c in combinations(values,n)]

def extent(context, intent):
    return frozenset(p for p, attrs in context.items() if set(intent) <= set(attrs))

def closure(context, intent):
    rows = extent(context, intent)
    return frozenset.intersection(*(frozenset(context[p]) for p in rows)) if rows else frozenset(ATTRS)

def serial(v):
    if isinstance(v, F): return {'exact': str(v), 'decimal': float(v)}
    if isinstance(v, (set, frozenset)): return sorted(v)
    if isinstance(v, tuple): return [serial(x) for x in v]
    if isinstance(v, list): return [serial(x) for x in v]
    if isinstance(v, dict): return {str(k): serial(x) for k,x in v.items()}
    return v

def compute(inp):
    # Exact rational readings of stipulated decimals, verified against the frozen
    # supplied observations. This normalizes float serialization, not evidence.
    m=inp['inherited_model_parameters']
    ft,ct,rt,setup = [F(m[k]) for k in ('fast_time','careful_time','routing_per_task','routing_setup')]
    fr,fa,cr,ca = [F(m[k]) for k in ('fast_routine_error','fast_ambiguous_error','careful_routine_error','careful_ambiguous_error')]
    threshold = F(inp['attribute_dictionary']['expected_miss_rate_ok']['maximum'])
    time_limit = F(inp['attribute_dictionary']['time_ok']['maximum'])
    versions,contexts = {},{}
    for spec in inp['supplied_workloads']:
        n,r,a = spec['n'],spec['routine'],spec['ambiguous']
        assert n == r+a and n>0
        raw={
            'uniform_fast': (n*ft,r*fr+a*fa),
            'uniform_careful': (n*ct,r*cr+a*ca),
            'typed_routing': (r*ft+a*ct+n*rt+setup,r*fr+a*ca),
        }
        rows={}
        for p,(t,e) in raw.items():
            t_ok,e_ok=t<=time_limit,e/n<=threshold
            rows[p]={'policy_id':p,'total_time':t,'expected_misses':e,
                     'expected_miss_rate':e/n,'time_ok':t_ok,
                     'expected_miss_rate_ok':e_ok,'feasible':t_ok and e_ok}
        ctx={p:frozenset(k for k in ATTRS if row[k]) for p,row in rows.items()}
        feasible=[p for p in POLICIES if rows[p]['feasible']]
        best_cost=min(rows[p]['total_time'] for p in feasible)
        optimal=[p for p in feasible if rows[p]['total_time']==best_cost]
        versions[spec['version']]={'n':n,'maximum_expected_misses':n*threshold,
             'rows':rows,'feasible':feasible,'cost_minimal_within_three':optimal,
             'minimum_cost':best_cost,'context':ctx,
             'closure_answers':[{'seed':x,'closure':closure(ctx,x),'extent':extent(ctx,x)} for x in powerset(ATTRS)]}
        contexts[spec['version']]=ctx
    v100,v10=versions['W100'],versions['W10']
    c100,c10=contexts['W100'],contexts['W10']
    # Source receipt: only newly derived receiving consequences are novel here.
    obs=inp['frozen_A3_observations']
    receipts=[]
    for row in obs['W01_routing']['policies']:
        derived=v100['rows'][row['name']]
        for lhs,rhs in [('total_time','total_time_units'),('expected_misses','expected_misses')]:
            agrees=abs(float(derived[lhs])-row[rhs])<1e-12
            assert agrees
            receipts.append({'version':'W100','policy':row['name'],'field':lhs,'source_value':row[rhs],'agrees':agrees})
        assert derived['feasible']==row['feasible']
    small=obs['W05_cost_nontrigger']
    for p,prefix in [('uniform_careful','careful'),('typed_routing','routed')]:
        assert float(v10['rows'][p]['total_time'])==small[prefix+'_cost']
        assert float(v10['rows'][p]['expected_misses'])==small[prefix+'_expected_misses']
    assert float(v10['rows']['uniform_fast']['expected_misses'])==small['fast_expected_misses']
    assert float(v10['maximum_expected_misses'])==small['maximum_expected_misses']
    # FCA-02: an unaccepted implication suggested by a partial example context.
    partial={'typed_routing':c100['typed_routing']}
    seed=frozenset({'time_ok'})
    proposed=frozenset({'expected_miss_rate_ok'})
    assert proposed<=closure(partial,seed)
    counterexamples=[p for p in POLICIES if seed<=c100[p] and not proposed<=c100[p]]
    assert counterexamples==['uniform_fast']
    # FCA-04/05 and CMP-01: exact task collisions; no general scale superiority.
    projections={}
    for selected in [(),('time_ok',),('expected_miss_rate_ok',),ATTRS]:
        fibers={}
        for p in POLICIES:
            key=tuple(v100['rows'][p][a] for a in selected)
            fibers.setdefault(str(key),[]).append(p)
        lost=[ps for ps in fibers.values() if len({v100['rows'][p]['feasible'] for p in ps})>1]
        projections['+'.join(selected) or 'empty']={'attributes':selected,'fibers':fibers,
                                                  'lost_distinctions':lost,'adequate_for_feasible':not lost}
    # Continuity of the coarse T scale is checked on its actual two target extents.
    preimages=[frozenset(POLICIES),frozenset(p for p in POLICIES if v100['rows'][p]['time_ok'])]
    source_extents={extent(c100,x) for x in powerset(ATTRS)}
    assert all(pre in source_extents for pre in preimages)
    # Complete action menus identify policies themselves, not individual task events.
    common_feasible=set(v100['feasible'])&set(v10['feasible'])
    common_optimal=set(v100['cost_minimal_within_three'])&set(v10['cost_minimal_within_three'])
    assert common_feasible=={'typed_routing'} and not common_optimal
    # Receive the same menus into the retained S-N07 finite support-cover result.
    # This is a two-state application, not a replay of the old general study.
    covers={}
    for criterion in ['feasible','cost_minimal_within_three']:
        supports={p:{v for v,x in versions.items() if p in x[criterion]} for p in POLICIES}
        candidate_covers=[ps for ps in powerset(POLICIES) if set().union(*(supports[p] for p in ps))==set(versions)]
        minimum=min(map(len,candidate_covers))
        covers[criterion]={'action_supports':supports,'minimum_support_cover_size':minimum,
                           'minimum_covers':[ps for ps in candidate_covers if len(ps)==minimum],
                           'encoding_premise':'Label/choice must be available from actual encoder observations; state-informed two-label encoding is not possible from an undistinguished workload alone.'}
    assert covers['feasible']['minimum_support_cover_size']==1
    assert covers['cost_minimal_within_three']['minimum_support_cover_size']==2
    # Direct table comparator and closure route receive exactly the same rows.
    composed={ver:sorted(extent(ctx,ATTRS)) for ver,ctx in contexts.items()}
    direct={ver:sorted(v['feasible']) for ver,v in versions.items()}
    assert composed==direct
    composed_optimal={ver:[p for p in ps if versions[ver]['rows'][p]['total_time']==
                          min(versions[ver]['rows'][q]['total_time'] for q in ps)]
                       for ver,ps in composed.items()}
    direct_optimal={ver:v['cost_minimal_within_three'] for ver,v in versions.items()}
    assert composed_optimal==direct_optimal
    # Context edit is modeled W100 -> W10, not an observed temporal episode.
    cells=[{'policy':p,'attribute':a,'before':a in c100[p],'after':a in c10[p]}
           for p in POLICIES for a in ATTRS if (a in c100[p])!=(a in c10[p])]
    changed=[{'seed':x,'before':closure(c100,x),'after':closure(c10,x)}
             for x in powerset(ATTRS) if closure(c100,x)!=closure(c10,x)]
    assert cells==[{'policy':'uniform_careful','attribute':'time_ok','before':False,'after':True}]
    assert {x['seed'] for x in changed}=={frozenset(),frozenset({'expected_miss_rate_ok'})}
    cost_saving=v10['rows']['typed_routing']['total_time']-v10['minimum_cost']
    assert cost_saving==4
    return serial({
      'schema':'IMKE-S-QF03-policy-receiving-v2',
      'evidence_class':'NEW_S_FINITE_ANALYTICAL_RECEIVING_OF_INHERITED_A3_VALUES',
      'versions':versions,'source_value_receipts':receipts,
      'FCA-01':{'intent':ATTRS,'W100_extent':extent(c100,ATTRS),'W10_extent':extent(c10,ATTRS)},
      'FCA-02':{'initial_example_universe':['typed_routing'],'intended_universe':POLICIES,
                'candidate_implication':{'antecedent':['time_ok'],'consequent':['expected_miss_rate_ok']},
                'status_before':'unaccepted candidate from incomplete example context',
                'actual_source_counterexamples':counterexamples,'status_after':'refuted in supplied full finite universe',
                'no_new_oracle_observation':True},
      'FCA-04':{'coarse_time_scale_closed_preimages':preimages,'continuous_on_declared_context':True,
                'lost_distinction':projections['time_ok'],'refined_scale':projections['+'.join(ATTRS)],
                'scope':'Crisp predicates of stipulated expected values; no fuzzy truth or event probability grade.'},
      'FCA-05':{'all_subsets_of_two_predicates':projections,'minimal_adequate_subset_within_dictionary':ATTRS,
                'alternative':'Store the derived feasibility bit or scan three rows; no total cost advantage of the two-attribute representation.'},
      'MDE-05':{'design_variable':'policy_id','domain':POLICIES,'interpretation':'Identity on three inherited policy configurations',
                'feasible_candidates':{v:x['feasible'] for v,x in versions.items()},
                'cost_minimal':{v:x['cost_minimal_within_three'] for v,x in versions.items()},
                'not_a_new_routing_policy_or_learned_generator':True},
      'DIA-P07':{'new_S_question':'Choose a policy before the workload identity is revealed, or buy a perfect workload observation.',
                 'information_order':'Policy commitment precedes workload revelation in this new S question; source type labels remain available to every policy when processing occurs.',
                 'feasibility_only_common_policy':common_feasible,
                 'cost_minimal_policy_requires_distinction':not bool(common_optimal),
                 'processing_saving_if_W10':cost_saving,'processing_saving_if_W100':0,
                 'conditional_formula':'p=P(W10); expected processing saving=4*p; net saving=4*p-c; strictly beneficial iff c<4*p.',
                 'formula_scope':'Comparison against fixed common-feasible no-query R on retained H={W100,W10}; c>=0. It is the optimal displayed-policy value comparison when both workloads remain live (for example 0<p<1).',
                 'degenerate_prior_boundary':'If a trusted p=1 or p=0 removes the other workload from the task denominator, its best policy can be chosen without inquiry; perfect information then has zero processing value. Recompute the no-query comparator, not 4*p.',
                 'independent_unknowns':['p or nonprobabilistic preference profile','full query cost c in the same resource units','query availability/reliability','any extra setup, maintenance or correction burden'],
                 'ordinal_result':'No positive-cost perfect query gives a strictly lower processing-plus-query cost in every possible workload; W100 has zero processing saving.',
                 'not_an_observed_query_or_measured_saving':True},
      'CMP-01':projections['time_ok'],
      'CMP-02':{'H':['W100','W10'],'policy_identity':POLICIES,'complete_feasible_menus':direct,
                'complete_cost_optimal_menus':{v:x['cost_minimal_within_three'] for v,x in versions.items()},
                'common_feasible':common_feasible,'common_cost_optimal':common_optimal,
                'S_N07_received_support_cover':covers,
                'menu_scope':'Three explicitly named parameterized policies only; not all conceivable policies.'},
      'CMP-03':{'task':'Return feasible and cost-minimal named policies for each supplied workload',
                'composed_feasible':composed,'direct_feasible':direct,'same_information':True,
                'composed_cost_minimal':composed_optimal,'direct_cost_minimal':direct_optimal,
                'equal_output':composed==direct and composed_optimal==direct_optimal,
                'direct_row_count':6,'extra_composition_benefit':'UNMEASURED',
                'necessity_result':'The lattice/basis/generator stack is unnecessary for this finite output task; no general performance ranking.'},
      'CMP-04':{'common_assignment_W100':'typed_routing','all_requirements':['time <= 300','expected_misses / n <= .02'],
                'separate_uniform_witnesses_do_not_jointly_suffice':True,
                'uniform_fast':v100['rows']['uniform_fast'],'uniform_careful':v100['rows']['uniform_careful'],
                'joint_witness':v100['rows']['typed_routing']},
      'CMP-06':{'version_transition':'modeled receiving tasks W100 -> W10','changed_binary_incidence':cells,
                'changed_closure_answers':changed,
                'feasibility_of_routing':'true -> true','cost_minimal_named_policy':'typed_routing -> uniform_careful',
                'full_recompute_alternative':'Recompute four subset closures or scan the three current rows.',
                'coverage':'All six binary cells and all four subset closures were compared; no empirical transition or learned semantic revision.'},
      'ceiling':'Exact finite conditional model; expected misses are not per-run safety guarantees. No actual classification, field cost, query acquisition, autonomous learning or general scientific novelty is established.'})

if __name__=='__main__':
    inputs=json.loads((HERE/'policy-inputs.json').read_text())
    output=compute(inputs)
    (HERE/'policy-results.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','inherited_workloads':2,'named_policies':3,'new_binary_contexts':2,
                      'exact_changed_incidence':output['CMP-06']['changed_binary_incidence'],
                      'common_feasible':output['CMP-02']['common_feasible'],'common_cost_optimal':output['CMP-02']['common_cost_optimal']}))
