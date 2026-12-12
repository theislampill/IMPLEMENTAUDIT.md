"""Bounded S analytical construction; no A experiment is replayed.
Run: python action_cover.py (writes action-cover-results.json adjacent).
Only finite supplied models; no efficacy or independent-review claim.
"""
from pathlib import Path
from itertools import combinations, product
import json, hashlib, sys

def partitions(xs):
    if not xs:
        yield []
        return
    x, *rest = xs
    for p in partitions(rest):
        yield [[x]] + [b[:] for b in p]
        for j in range(len(p)):
            yield [([x] + b if i == j else b[:]) for i,b in enumerate(p)]

def common(rows, block):
    if not block: return {'status':'EMPTY_CARRIER_NOT_SUCCESS','actions':None}
    if any(rows[s] is None for s in block):
        known=[set(rows[s]) for s in block if rows[s] is not None]
        upper=sorted(set.intersection(*known)) if known else None
        return {'status':'UNKNOWN_MENU','actions':None,'upper_bound':upper}
    return {'status':'COMPLETE','actions':sorted(set.intersection(*(set(rows[s]) for s in block)))}

def feasible(rows,p):
    return bool(p) and all((v:=common(rows,b))['status']=='COMPLETE' and v['actions'] for b in p)

def coarser_or_equal(q,p):
    return all(any(set(b)<=set(c) for c in q) for b in p)

def minimum_partition(rows):
    good=[p for p in partitions(list(rows)) if feasible(rows,p)]
    k=min(map(len,good)) if good else None
    return good,k

def minimum_cover(rows):
    if any(v is None for v in rows.values()): return None,[]
    actions=sorted(set.union(*(set(v) for v in rows.values())))
    for k in range(len(actions)+1):
        valid=[list(a) for a in combinations(actions,k) if all(set(a)&set(v) for v in rows.values())]
        if valid:return k,valid
    return None,[]

def main():
    tri={'s1':['a','b'],'s2':['b','c'],'s3':['a','c']}
    good,k=minimum_partition(tri)
    maximal=[p for p in good if not any(q!=p and coarser_or_equal(q,p) for q in good)]
    coverk,covers=minimum_cover(tri)
    common_all=common(tri,list(tri))
    all_actions=['a','b','c'];menus=[list(s) for n in range(1,4) for s in combinations(all_actions,n)]
    exhaustive=[]
    for vals in product(menus,repeat=3):
        rows=dict(zip(['s1','s2','s3'],vals));pg,pk=minimum_partition(rows);ck,cs=minimum_cover(rows)
        if pk!=ck: raise AssertionError(rows)
        exhaustive.append({'rows':rows,'minimum_labels':pk,'minimum_cover':ck})
    feasible_legal={'s1':['b'],'s2':['c']}
    losses={'s1':{'a':0,'b':1,'c':5},'s2':{'a':0,'b':5,'c':1}}
    unconstrained={s:[a for a,x in l.items() if x==min(l.values())] for s,l in losses.items()}
    legally_optimal={s:[a for a in acts if losses[s][a]==min(losses[s][x] for x in acts)] for s,acts in feasible_legal.items()}
    illegal_opt_intersection={s:sorted(set(feasible_legal[s])&set(unconstrained[s])) for s in losses}
    # This is a new receiver of preserved A2 partial outputs; no predecessor runner is invoked.
    source=Path(__file__).with_name('action-cover-inputs.json')
    a2=json.loads(source.read_text());old=a2['repair_domain_common']
    deltas=a2['repair_selected_action_receiving']
    selected=[r for r in deltas if r['delta']<=0]
    constrained={g:[] for g in old['H']}
    for r in selected:constrained[r['from']].append('|'.join(r['action']))
    outputs={
      'role':'S author analytical evidence; no external observation or independent qualification',
      'python_version':sys.version,
      'triangle':{'acceptable_actions':tri,'all_partitions':list(partitions(list(tri))),'feasible_partitions':good,'maximal_coarsenings':maximal,'minimum_labels':k,'minimum_action_cover':coverk,'minimum_codebooks':covers,'common_all':common_all,'every_pair_feasible':all(common(tri,list(p))['actions'] for p in combinations(tri,2))},
      'exact_question':{'q':{'s1':10,'s2':20,'s3':30},'exact_answer_minimum_labels':3,'action_minimum_labels':k,'note':'Different criteria, identical state/action information.'},
      'unknown_encoder':{'observation_map':{s:'same' for s in tri},'live_fiber':list(tri),'common':common_all,'feasible':bool(common_all['actions']),'note':'Encoder cannot split a received observation fiber by an unobserved true state.'},
      'legal_priority':{'legal':feasible_legal,'loss':losses,'argmin_over_all_actions':unconstrained,'legal_intersection_unconstrained_optimal':illegal_opt_intersection,'argmin_over_legal_actions':legally_optimal,'note':'Optimizing before legality and optimizing over legal actions answer different questions.'},
      'receiver_limit':{'available_operations':['a'],'received_acceptability':{s:sorted(set(v)&{'a'}) for s,v in tri.items()},'feasible':minimum_cover({s:sorted(set(v)&{'a'}) for s,v in tri.items()})[0] is not None,'note':'Receiver operation restriction is stipulated; no human or LLM capability was measured.'},
      'unknown_empty':{'known_empty':common({'s1':[]},['s1']),'missing_menu':common({'s1':['a'],'s2':None},['s1','s2']),'empty_H':common({},[])},
      'premise_change':{'old_codebook':['a','b'],'new_state_actions':['c'],'old_codebook_covers_new_state':False,'revised_minimum_cover':minimum_cover({**tri,'s4':['c']})},
      'received_A2_nonworsening':{'source_path':'A2:experiments/fca_actions/inputs.json#/existing_action_outputs','source_sha256':a2['sha256'],'actual_H':old['H'],'inherited_common_ground_actions':old['common'],'new_receiver_constraint':'Selected returned action must have delta <= 0 in every compatible state. This added receiver constraint is not asserted to be the A2 goal.','inherited_selected_transition_rows':deltas,'filtered_selected_action_menus':constrained,'received_common':common(constrained,old['H']),'stronger_claim_withheld':'Not a complete nonworsening menu: other actions lack delta values in this selected excerpt. The result rejects the one inherited common action, sufficient to exclude any common nonworsening action because no other action was common legal.'},
      'exhaustive_discriminator':{'domain':'All 343 nonempty acceptable-set tables for 3 states and 3 fixed actions','tables':len(exhaustive),'equal_minimum_label_and_cover':True,'results':exhaustive,'scope':'Finite arithmetic corroborates the written general proof; it is not a scalability experiment.'},
    }
    assert k==coverk==2 and len(maximal)==3 and not common_all['actions']
    assert len(good)==4 and len(exhaustive)==343
    assert outputs['received_A2_nonworsening']['received_common']['actions']==[]
    out=Path(__file__).with_name('action-cover-results.json');out.write_text(json.dumps(outputs,indent=2)+'\n')
    print(json.dumps({'status':'COMPLETE_FINITE_CONSTRUCTION','triangle_feasible_partitions':len(good),'incomparable_maximal_coarsenings':len(maximal),'minimum_labels':k,'tables_checked':len(exhaustive),'output':out.name}))
if __name__=='__main__':main()
