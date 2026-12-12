#!/usr/bin/env python3
"""Reproduce an original finite typed-graph repair comparison (stdlib only)."""
from pathlib import Path
from itertools import product, permutations
from collections import Counter
import copy
import json

ROOT = Path(__file__).resolve().parent


def valid(model, host):
    return (set(host) == set(model['methods'])
            and all(c in model['classes'] for c in host.values())
            and all(host[m] == c for m, c in model['fixed_host'].items()))


def movable(model):
    return sorted(set(model['methods']) - set(model['fixed_host']))


def label(model, host):
    return ''.join(host[m] for m in movable(model))


def graph(model, host):
    assert valid(model, host)
    edges = [('host', m, host[m]) for m in model['methods']]
    edges += [('dep', u, v) for u, v in model['dependencies']]
    edges += [('fixedHost', m, c) for m, c in model['fixed_host'].items()]
    return {'nodes': model['node_types'], 'edges': sorted(edges)}


def violations(model, host, focus=None, meter=None, meter_key=None):
    """Return violated occurrence IDs; w3 deliberately counts ordered pairs."""
    deps = {tuple(x) for x in model['dependencies']}
    result = set()
    tests = 0
    for u, v in permutations(model['methods'], 2):
        if focus is not None and focus not in (u, v):
            continue
        tests += 1
        if host[u] == host[v] and (u, v) not in deps and (v, u) not in deps:
            result.add(('w3', u, v))
    for u, v in sorted(deps):
        if focus is not None and focus not in (u, v):
            continue
        tests += 1
        if host[u] != host[v]:
            result.add(('w4', u, v))
    if meter is not None and meter_key:
        meter[meter_key] += tests
    return result


def score(model, host, meter=None):
    if meter is not None:
        meter['whole_score_calls'] += 1
    return len(violations(model, host, meter=meter, meter_key='whole_truth_tests'))


def matches(model, host):
    assert valid(model, host)
    return [(m, c) for m in movable(model) for c in model['classes'] if c != host[m]]


def apply_move(model, host, move):
    m, c = move
    assert move in matches(model, host)
    before = graph(model, host)
    result = dict(host)
    result[m] = c
    after = graph(model, result)
    old_edge = ('host', m, host[m])
    new_edge = ('host', m, c)
    assert set(map(tuple, before['edges'])) - {old_edge} | {new_edge} == set(map(tuple, after['edges']))
    assert valid(model, result)
    return result


def predict_delta(model, host, move, meter=None):
    """Incident-operand formula for this restricted graph schema.

    It is not a general implementation of derived weakest application conditions.
    Unchanged pairs and dependency edges cannot alter their violation indicator.
    """
    if meter is not None:
        meter['move_scores'] += 1
    m, c = move
    virtual = dict(host)
    virtual[m] = c
    before = violations(model, host, focus=m, meter=meter, meter_key='local_truth_tests')
    after = violations(model, virtual, focus=m, meter=meter, meter_key='local_truth_tests')
    return len(after) - len(before)


def greedy(model, initial, meter=None):
    meter = meter if meter is not None else Counter()
    host = dict(initial)
    value = score(model, host, meter)
    path = [{'state': label(model, host), 'host': host, 'score': value}]
    while True:
        options = [(predict_delta(model, host, move, meter), move) for move in matches(model, host)]
        if not options:
            break
        delta, move = min(options)
        if delta >= 0:
            break
        host = apply_move(model, host, move)
        value += delta
        path.append({'state': label(model, host), 'host': host, 'score': value, 'move': list(move), 'delta': delta})
    return {'score': value, 'host': host, 'path': path, 'meter': dict(meter)}


def escape_once(model, initial):
    meter = Counter()
    baseline = greedy(model, initial, meter)
    terminal = baseline['host']
    candidates = [baseline]
    for move in matches(model, terminal):
        delta = predict_delta(model, terminal, move, meter)
        successor = apply_move(model, terminal, move)
        descent = greedy(model, successor, meter)
        descent['path'][0]['move'] = list(move)
        descent['path'][0]['delta'] = delta
        descent['path'] = baseline['path'] + descent['path']
        candidates.append(descent)
    best = min(candidates, key=lambda x: (x['score'], len(x['path']), label(model, x['host'])))
    return {'score': best['score'], 'host': best['host'], 'path': best['path'],
            'branches_including_baseline': len(candidates), 'meter': dict(meter),
            'meaning': 'Try each one-step departure from the greedy terminal, then strict descent; retain best including baseline.'}


def assignments(model):
    for values in product(model['classes'], repeat=len(movable(model))):
        host = dict(model['fixed_host'])
        host.update(zip(movable(model), values))
        assert valid(model, host)
        yield host


def realizing_path(model, initial, goal):
    host = dict(initial)
    path = [{'state': label(model, host), 'host': host, 'score': score(model, host)}]
    for m in movable(model):
        if host[m] == goal[m]:
            continue
        move = (m, goal[m])
        before = score(model, host)
        host = apply_move(model, host, move)
        path.append({'state': label(model, host), 'host': host, 'score': score(model, host),
                     'move': list(move), 'delta': score(model, host) - before})
    assert host == goal
    return path


def analyze(model, name):
    states = list(assignments(model))
    meter = Counter()
    table = []
    for host in states:
        meter['whole_score_calls'] += 1
        v = violations(model, host, meter=meter, meter_key='whole_truth_tests')
        table.append({'state': label(model, host), 'host': host, 'score': len(v),
                      'violations': [list(x) for x in sorted(v)],
                      'by_constraint': {k: sum(x[0] == k for x in v) for k in ['w3', 'w4']}})
    best = min(table, key=lambda x: (x['score'], x['state']))
    transitions = []
    for host in states:
        for move in matches(model, host):
            after = apply_move(model, host, move)
            delta = predict_delta(model, host, move)
            actual = score(model, after) - score(model, host)
            assert delta == actual
            transitions.append({'from': label(model, host), 'to': label(model, after), 'move': list(move),
                                'predicted_delta': delta, 'whole_reevaluation_delta': actual,
                                'hard_valid': valid(model, after)})
    paths = [realizing_path(model, model['initial_host'], h) for h in states]
    return {'variant': name, 'graph': graph(model, model['initial_host']),
            'movable_methods': movable(model), 'complete_assignment_table': table,
            'all_one_step_predictions': transitions,
            'endpoint_space_equals_reachable_space': len(paths) == len(states),
            'maximum_constructed_path_length': max(len(p) - 1 for p in paths),
            'strict_greedy': greedy(model, model['initial_host']),
            'bounded_initial_worsening': escape_once(model, model['initial_host']),
            'finite_global_control': {'score': best['score'], 'host': best['host'],
                                      'all_optimal_states': [x['state'] for x in table if x['score'] == best['score']],
                                      'path_with_same_rule': realizing_path(model, model['initial_host'], best['host']),
                                      'meter': dict(meter), 'complete_for': f"All {len(states)} assignments to the declared fixed classes respecting fixedHost."}}


def run():
    fixture = json.loads((ROOT / 'fixture.json').read_text())
    results = []
    for variant in fixture['variants']:
        model = copy.deepcopy(fixture)
        if 'remove_dependency' in variant:
            model['dependencies'].remove(variant['remove_dependency'])
        if 'remove_fixed_host' in variant:
            model['fixed_host'].pop(variant['remove_fixed_host'])
        results.append(analyze(model, variant['name']))
    base, changed, relaxed = results
    assert [x['score'] for x in base['complete_assignment_table']] == [2, 3, 3, 0]
    assert base['strict_greedy']['score'] == 2
    assert base['bounded_initial_worsening']['score'] == base['finite_global_control']['score'] == 0
    assert [x['score'] for x in changed['complete_assignment_table']] == [1, 2, 5, 2]
    assert changed['strict_greedy']['score'] == changed['bounded_initial_worsening']['score'] == changed['finite_global_control']['score'] == 1
    assert relaxed['strict_greedy']['score'] == relaxed['finite_global_control']['score'] == 0
    return {'schema': 'A2-graph-repair-results-1', 'case_id': fixture['case_id'], 'status': 'PASS',
            'evidence_class': fixture['evidence_class'], 'variants': results,
            'checked_states': sum(len(x['complete_assignment_table']) for x in results),
            'checked_one_step_deltas': sum(len(x['all_one_step_predictions']) for x in results),
            'mismatched_deltas': 0,
            'limits': ['Restricted original typed graph example, not a general graph engine or the source implementation.',
                       'Operation counts exclude indexing/build/maintenance costs and are not measured runtime or memory.',
                       'A bounded escape succeeds here without a general global-optimality guarantee.',
                       'Finite exhaustive optimality is relative to the supplied graph, hard constraints, moves and objective.',
                       'No GIPS/Gurobi installation, published benchmark reproduction or external-quality claim.']}


if __name__ == '__main__':
    result = run()
    (ROOT / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'states': result['checked_states'],
                      'one_step_deltas': result['checked_one_step_deltas'],
                      'variants': [{'name': x['variant'], 'greedy': x['strict_greedy']['score'],
                                    'escape': x['bounded_initial_worsening']['score'],
                                    'global': x['finite_global_control']['score']} for x in result['variants']]}))
