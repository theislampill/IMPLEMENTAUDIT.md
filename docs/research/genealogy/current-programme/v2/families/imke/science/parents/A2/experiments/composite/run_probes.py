#!/usr/bin/env python3
"""Small, finite A2 investigations using only Python's standard library.

These are deliberately transparent model calculations, not benchmark replications,
human/model trials, a graph-rewriting engine, or production implementations.
"""
from __future__ import annotations

import argparse
import copy
import itertools
import json
import math
from functools import lru_cache
from pathlib import Path


def partitions(items):
    if not items:
        yield ()
        return
    first, *rest = items
    for part in partitions(rest):
        yield ((first,),) + part
        for i in range(len(part)):
            yield part[:i] + ((first,) + part[i],) + part[i+1:]


def factorization_probe(hypotheses):
    # Independent finite decision procedures: fiber constancy vs exhaustive maps.
    states = tuple(h['id'] for h in hypotheses)
    rows = []
    for part in partitions(list(states)):
        for values in itertools.product((0, 1), repeat=len(states)):
            q = dict(zip(states, values))
            constant = all(len({q[h] for h in block}) == 1 for block in part)
            realizers = []
            for reduced in itertools.product((0, 1), repeat=len(part)):
                if all(q[h] == reduced[i] for i, block in enumerate(part) for h in block):
                    realizers.append(reduced)
            rows.append({'partition': part, 'query': q, 'fiber_constant': constant,
                         'reduced_evaluator_exists': bool(realizers)})
    mismatches = [r for r in rows if r['fiber_constant'] != r['reduced_evaluator_exists']]
    coarse = {'healthy': 'healthy', 'A_failed': 'fault', 'B_failed': 'fault', 'both_failed': 'fault'}
    distinctions_lost = [(a, b) for a, b in itertools.combinations(states, 2) if coarse[a] == coarse[b]]
    return {
        'id': 'EX-C01', 'claim': 'Fiber constancy characterizes exact finite query factorization',
        'partitions': len(list(partitions(list(states)))), 'boolean_queries': 2**len(states),
        'comparisons': len(rows), 'mismatches': mismatches,
        'factorable_comparisons': sum(r['fiber_constant'] for r in rows),
        'coarse_fault_alarm': coarse, 'lost_localization_distinctions': distinctions_lost,
        'ordinary_case': 'The same two-class model exactly answers any-fault detection.',
        'adverse_case': 'It cannot distinguish A_failed from B_failed for targeted repair.',
        'ceiling': 'Exhaustive finite corroboration of the independently stated elementary proof; no external model adequacy or general benefit.'
    }


def query_probe(data):
    ids = tuple(h['id'] for h in data['hypotheses'])
    qs = copy.deepcopy(data['diagnostic_queries'])
    by_id = {q['id']: q for q in qs}

    def split(s, q):
        yes = tuple(x for x in s if x in q['yes'])
        no = tuple(x for x in s if x not in q['yes'])
        return yes, no

    def entropy_score(s, q):
        a, b = split(s, q)
        return -sum((len(t)/len(s))*math.log2(len(t)/len(s)) for t in (a, b) if t)

    @lru_cache(None)
    def optimal(s):
        if len(s) <= 1:
            return 0.0, None
        choices = []
        for q in qs:
            a, b = split(s, q)
            if a and b:
                val = q['cost'] + len(a)/len(s)*optimal(a)[0] + len(b)/len(s)*optimal(b)[0]
                choices.append((val, q['id']))
        return min(choices) if choices else (math.inf, None)

    def run(h, policy):
        s, cost, asked = ids, 0, []
        while len(s) > 1:
            if policy == 'minimum_expected_cost':
                q = by_id[optimal(s)[1]]
            else:
                available = [q for q in qs if all(split(s, q))]
                q = min(available, key=lambda x: (-entropy_score(s, x), x['id']))
            asked.append(q['id']); cost += q['cost']
            a, b = split(s, q)
            s = a if h in a else b
        return {'actual': h, 'retained': list(s), 'queries': asked, 'cost': cost}

    result = {'id': 'EX-C02', 'assumptions': data['query_assumptions'], 'policies': {}}
    for policy in ('maximum_information_gain', 'minimum_expected_cost'):
        runs = [run(h, policy) for h in ids]
        result['policies'][policy] = {'runs': runs, 'mean_stipulated_cost': sum(r['cost'] for r in runs)/len(runs),
                                     'worst_stipulated_cost': max(r['cost'] for r in runs),
                                     'all_identified': all(r['retained'] == [r['actual']] for r in runs)}
    # Oracle violation changes inference, not just cost: a false answer excludes truth.
    q = by_id['is_A']; actual = 'A_failed'
    false_answer_retained = [h for h in ids if h not in q['yes']]
    result['adverse_unreliable_oracle'] = {'actual': actual, 'false_answer': False,
        'retained': false_answer_retained, 'truth_excluded': actual not in false_answer_retained}
    # Minimal premise change: make the balanced test cheap. This reverses the
    # ranking against a fixed singleton chain without changing information.
    for q0 in qs:
        q0['cost'] = 1
    optimal.cache_clear()
    equal_runs = [run(h, 'maximum_information_gain') for h in ids]
    singleton_qs = [q for q in qs if len(q['yes']) == 1]
    singleton_costs = []
    for actual in ids:
        remaining, cost = ids, 0
        for q0 in singleton_qs:
            if len(remaining) <= 1:
                break
            a, b = split(remaining, q0)
            if not a or not b:
                continue
            cost += q0['cost']; remaining = a if actual in a else b
        singleton_costs.append(cost)
    result['equal_cost_control'] = {
        'balanced_then_singleton': sum(r['cost'] for r in equal_runs)/len(ids),
        'fixed_singleton_chain': sum(singleton_costs)/len(ids),
        'balanced_runs': equal_runs, 'singleton_costs': singleton_costs,
        'status': 'executed same four-case partition under changed cost',
        'changed_premise': 'balanced query cost changed from9 to1'}
    result['ordinary_case'] = 'A singleton candidate needs zero extra queries.'
    result['ceiling'] = 'Exact finite policy comparison under stipulated priors, perfect-oracle and query-cost assumptions; not measured engineering savings.'
    return result


def common_action_assessment(safe_actions):
    safe = {h: set(a) for h, a in safe_actions.items()}
    if not safe:
        return {'outcome': 'UNKNOWN', 'common': [], 'reason': 'No live hypotheses; investigate the inconsistent or incomplete problem instead of using vacuous success.'}
    common = set.intersection(*safe.values())
    return {'outcome': 'PASS' if common else 'FAIL', 'common': sorted(common),
            'reason': 'Intersection over the explicitly nonempty modeled population.'}


def common_action_probe(data):
    safe = {h: set(a) for h, a in data['safe_actions'].items()}
    full = common_action_assessment(safe)
    active = common_action_assessment({h: s - {'pause'} for h,s in safe.items()})
    empty = common_action_assessment({})
    common = full['common']
    return {'id': 'EX-C03', 'hypotheses': sorted(safe), 'common_safe_actions': sorted(common),
            'unique_diagnosis': len(safe)==1, 'common_active_repairs': active['common'],
            'adverse_changed_requirement': 'If pause is prohibited, this modeled action menu has no common action.',
            'assessments': {'full_menu': full, 'active_repairs_only': active, 'empty_population': empty},
            'empty_population_policy': 'UNKNOWN / inconsistent problem; do not use vacuous all-hypotheses success.',
            'ceiling': 'Model-relative common decision, not actual intervention safety or authority.'}


def build_model(workers, resource_mode, monitor_mode):
    ws = [f'w{i}' for i in range(workers)]
    resources = [f'r{i}' for i in range(workers)] if resource_mode == 'distinct' else ['r0']
    monitors = [f'm{i}' for i in range(workers)] if monitor_mode == 'individual' else ['m0']
    return {'workers': ws, 'resources': resources, 'monitors': monitors,
            'writes': [[w, resources[i] if resource_mode == 'distinct' else resources[0]] for i, w in enumerate(ws)],
            'observes': [[monitors[i] if monitor_mode == 'individual' else monitors[0], w] for i, w in enumerate(ws)]}


def evaluate_model(model):
    # Syntax check does not contain the scientific requirements being tested.
    conforms = (all(w in model['workers'] and r in model['resources'] for w, r in model['writes'])
                and all(m in model['monitors'] and w in model['workers'] for m, w in model['observes']))
    resources = [r for _, r in model['writes']]
    isolated = len(resources) == len(set(resources))
    states = list(itertools.product((False, True), repeat=len(model['workers'])))
    signatures = []
    for state in states:
        fault = dict(zip(model['workers'], state))
        signatures.append(tuple(any(fault[w] for m, w in model['observes'] if m == monitor) for monitor in model['monitors']))
    identifiable = len(set(signatures)) == len(states)
    return {'conforms': conforms, 'independent_writes': isolated,
            'fault_states': len(states), 'distinct_signatures': len(set(signatures)),
            'fault_localization_complete': identifiable,
            'meets_task': len(model['workers']) == 2 and isolated and identifiable,
            'representation_nodes': sum(len(model[k]) for k in ('workers', 'resources', 'monitors'))}


def design_probe(data):
    sp = data['design_space']; rows = []
    for n, r, m in itertools.product(sp['workers'], sp['resource_mode'], sp['monitor_mode']):
        model = build_model(n, r, m)
        rows.append({'choice': [n, r, m], 'model': model, 'assessment': evaluate_model(model)})
    # Independently written direct task table criterion, same full information.
    # Baseline is an explicit task table using capacity/partition cardinalities;
    # it is analytical, not an independent human performance experiment.
    direct = []
    for n, resource_mode, monitor_mode in itertools.product(sp['workers'], sp['resource_mode'], sp['monitor_mode']):
        write_destinations = n if resource_mode == 'distinct' else 1
        alarm_classes = 2**n if monitor_mode == 'individual' else 2
        if n == 2 and write_destinations >= n and alarm_classes == 2**n:
            direct.append([n, resource_mode, monitor_mode])
    generated = [r['choice'] for r in rows if r['assessment']['meets_task']]
    baseline = build_model(2, 'shared', 'aggregate')
    after_split = copy.deepcopy(baseline)
    after_split['resources'] = ['r0', 'r1']; after_split['writes'] = [['w0', 'r0'], ['w1', 'r1']]
    after_monitor = copy.deepcopy(after_split)
    after_monitor['monitors'] = ['m0', 'm1']; after_monitor['observes'] = [['m0', 'w0'], ['m1', 'w1']]
    return {'id': 'EX-C04', 'scope': sp, 'enumerated': rows,
        'generated_solutions': generated, 'direct_table_solutions': direct,
        'table_status': 'Analytical comparator from declared resource and observation semantics; not an independent observation of intended meaning or usability.',
        'same_information_extensional_agreement': generated == direct,
        'constructive_sequence': [{'operation': 'baseline', 'model': baseline, 'assessment': evaluate_model(baseline)},
            {'operation': 'split_resource', 'model': after_split, 'assessment': evaluate_model(after_split)},
            {'operation': 'split_monitor', 'model': after_monitor, 'assessment': evaluate_model(after_monitor)}],
        'inference': 'A conforming baseline admits a new useful configuration; changing resource ownership alone leaves diagnostic ambiguity. A compact table recovers the same solution.',
        'ceiling': 'Finite constructive configuration and same-information table equivalence for this exact task; no general superiority, native deployment, throughput or reliability measurement.'}


def joint_probe():
    assignments = list(itertools.product((0, 1), repeat=3))
    predicates = {'x_eq_y': lambda a: a[0] == a[1], 'y_eq_z': lambda a: a[1] == a[2], 'x_ne_z': lambda a: a[0] != a[2]}
    pair_witnesses = {}
    for pair in itertools.combinations(predicates, 2):
        pair_witnesses['+'.join(pair)] = [a for a in assignments if all(predicates[p](a) for p in pair)]
    joint = [a for a in assignments if all(p(a) for p in predicates.values())]
    return {'id': 'EX-C05', 'assignments_examined': len(assignments), 'pair_witnesses': pair_witnesses,
            'joint_witnesses': joint, 'ceiling': 'Finite counterexample to pairwise-satisfaction implying joint satisfaction; no domain-specific impossibility theorem.'}


def fca_probe(data):
    ctx = data['fca_cases']; attrs = sorted(set.union(*(set(r['attributes']) for r in ctx)))
    closures = []
    for k in range(len(attrs)+1):
        for subset in itertools.combinations(attrs, k):
            extent = [r for r in ctx if set(subset) <= set(r['attributes'])]
            closure = set.intersection(*(set(r['attributes']) for r in extent)) if extent else set(attrs)
            if closure == set(subset):
                closures.append({'extent': [r['id'] for r in extent], 'intent': sorted(closure)})
    initial = ctx[:2]
    original_implication = all('isolated' not in r['attributes'] or 'parallel' not in r['attributes'] for r in initial)
    # Candidate "isolated implies not parallel" is a propositional relation over observed cases,
    # not a positive-only FCA implication until a complement attribute is explicitly scaled.
    counterexamples = [r['id'] for r in ctx if 'isolated' in r['attributes'] and 'parallel' in r['attributes']]
    partial = data['partial_context']; outcomes = []
    for possible_A in (False, True):
        completed = copy.deepcopy(partial); completed[1]['A'] = possible_A
        holds = all(not r['A'] or r['B'] for r in completed)
        outcomes.append({'unknown_A_completion': possible_A, 'A_implies_B': holds})
    return {'id': 'EX-C06', 'concepts': closures, 'initial_propositional_regularity': original_implication,
            'material_counterexamples': counterexamples, 'partial_completions': outcomes,
            'unknown_as_false_claim': outcomes[0]['A_implies_B'], 'all_completions_support_claim': all(r['A_implies_B'] for r in outcomes),
            'ceiling': 'Closure enumeration of an authored context and a two-completion counterexample; no evidence of generalization or expert exploration benefit.'}


def trace_probe(data):
    m = data['trace_model']; traces = []
    def visit(state, events):
        outgoing = [t for t in m['transitions'] if t[0] == state]
        if not outgoing:
            traces.append(events)
        for _, e, dest in outgoing:
            visit(dest, events + [e])
    visit(m['initial'], [])
    def obs(events):
        return [e for e in events if e in m['observable']]
    complete = [t for t in traces if obs(t) == m['observation']]
    prefix_compatible = [t for t in traces if m['observation'][:len(obs(t))] == obs(t)]
    return {'id': 'EX-C07', 'all_terminal_traces': traces, 'prefix_compatible': prefix_compatible,
            'full_explanations': complete, 'removed_incomplete': [t for t in prefix_compatible if t not in complete],
            'adverse_boundary': 'Adding an invisible self-loop yields infinitely many finite explanations of the same observation. Finite observation alone does not warrant bounded unfolding completeness.',
            'ceiling': 'Small acyclic transition-system illustration of observation composition/pruning, not an implementation or reproduction of the graph-grammar unfolding theorem.'}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--inputs', type=Path, default=Path(__file__).with_name('probe_inputs.json'))
    ap.add_argument('--output-dir', type=Path, required=True); args = ap.parse_args()
    d = json.loads(args.inputs.read_text())
    results = [factorization_probe(d['hypotheses']), query_probe(d), common_action_probe(d), design_probe(d), joint_probe(), fca_probe(d), trace_probe(d)]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir/'probe_results.json').write_text(json.dumps(results, indent=2, sort_keys=True)+'\n')
    models = next(r for r in results if r['id'] == 'EX-C04')['constructive_sequence']
    (args.output_dir/'generated_solution.json').write_text(json.dumps(models[-1]['model'], indent=2, sort_keys=True)+'\n')
    print(json.dumps({'cases': [r['id'] for r in results], 'output': str(args.output_dir), 'research_ceiling': 'constructed finite evidence'}, indent=2))


if __name__ == '__main__':
    main()
