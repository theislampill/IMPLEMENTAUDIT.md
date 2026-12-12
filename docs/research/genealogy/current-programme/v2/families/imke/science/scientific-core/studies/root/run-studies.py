#!/usr/bin/env python3
"""Bounded IMKE S mathematical constructions. Python standard library only."""
import argparse
import hashlib
import itertools
import json
import math
from fractions import Fraction
from pathlib import Path


def common(population, menus):
    if not population:
        return {"status": "EMPTY_POPULATION_REFUSED", "actions": None}
    absent = [w for w in population if w not in menus or menus[w] is None]
    if absent:
        return {"status": "MISSING_MENU", "actions": None, "missing": absent}
    result = set(menus[population[0]])
    for w in population[1:]:
        result.intersection_update(menus[w])
    return {"status": "COMPLETE_NONEMPTY" if result else "COMPLETE_EMPTY", "actions": sorted(result)}


def partition_labels(n):
    def rec(prefix):
        if len(prefix) == n:
            yield tuple(prefix)
        else:
            for value in range(max(prefix, default=-1) + 2):
                yield from rec(prefix + [value])
    yield from rec([])


def fibers(mapping):
    answer = {}
    for state, value in mapping.items():
        answer.setdefault(value, []).append(state)
    return answer


def factorable(partition, values):
    return all(values[i] == values[j] for i in range(len(values)) for j in range(i) if partition[i] == partition[j])


def explicit_decoder_exists(partition, values):
    # Independent exhaustive function enumeration, not an expected-label lookup.
    codomain = sorted(set(values))
    for entries in itertools.product(codomain, repeat=max(partition) + 1):
        if all(entries[partition[i]] == values[i] for i in range(len(values))):
            return True
    return False


def run(data):
    out = {"schema": "IMKE-S-root-results-v1", "evidence_class": data["evidence_class"]}
    w = data["withdrawal"]
    def envelope(active):
        return sorted(set(w["worlds"]).intersection(*(set(w["evidence_compatibility"][e]) for e in active)))
    out["withdrawal"] = {}
    for label, active in [("before", w["original_active"]), ("withdrawn", w["after_withdrawal"]), ("inconsistent", w["contradictory_active"])]:
        h = envelope(active)
        out["withdrawal"][label] = {"active": active, "compatible": h, "formal_legal": common(h,w["legal"]), "active_repair":common(h,w["acceptable_active_repair"])}
    out["withdrawal"]["delete_modeled_B_instead"] = common(["A"],w["acceptable_active_repair"])
    out["withdrawal"]["missing_B_menu_control"] = common(w["worlds"],{"A":["repair_A"]})
    out["withdrawal"]["known_empty_B_menu_control"] = common(w["worlds"],{"A":["repair_A"],"B":[]})

    q = data["inquiry"]
    prior = {k:Fraction(v) for k,v in q["priors"].items()}
    assert sum(prior.values()) == 1
    actions = sorted({a for x in q["acceptable"].values() for a in x})
    def bayes_risk(h):
        # Unnormalised risk contribution; sum across result cells gives total risk.
        return min(sum(prior[s]*Fraction(q["loss_wrong_action"]) for s in h if a not in q["acceptable"][s]) for a in actions)
    out["inquiry"] = {"prior_risk":str(bayes_risk(q["worlds"])),"decision_timing":q["decision_timing"],"queries":{}}
    for name,query in q["queries"].items():
        groups = fibers(query["answers"])
        probs = [sum(prior[s] for s in h) for h in groups.values()]
        risk = sum(bayes_risk(h) for h in groups.values())
        cells = {k:{"worlds":h,"common":common(h,q["acceptable"])} for k,h in groups.items()}
        out["inquiry"]["queries"][name] = {"cells":cells,"answer_entropy_bits":-sum(float(p)*math.log2(float(p)) for p in probs if p),"robust_action_resolved_everywhere":all(c["common"]["status"]=="COMPLETE_NONEMPTY" for c in cells.values()),"posterior_bayes_risk":str(risk),"risk_plus_query_cost":str(risk+Fraction(query["cost"])),"query_cost":query["cost"]}
    # A competent lookup table receives the same maps and returns a common action.
    out["inquiry"]["direct_table_policy"] = {ans:common(states,q["acceptable"])["actions"][0] for ans,states in fibers(q["queries"]["action_class"]["answers"]).items()}
    out["inquiry"]["optimizer_increment_over_table"] = "NONE_IN_THIS_MODEL"

    c = data["continuation"]
    out["continuation"] = {"current_question_preserved":factorable([c["representation"][s] for s in c["worlds"]],[c["question"][s] for s in c["worlds"]]),"transitions":{}}
    for name,t in c["transitions"].items():
        r = c["representation"]
        successor = {s:r[t[s]] for s in c["worlds"]}
        conflicts = [[x,y] for x,y in itertools.combinations(c["worlds"],2) if r[x]==r[y] and successor[x]!=successor[y]]
        out["continuation"]["transitions"][name] = {"successor_representation":successor,"decoder_exists":not conflicts,"collision_witnesses":conflicts}
    counts={"partitions":0,"question_cases":0,"factorable_questions":0,"transition_cases":0,"closed_transitions":0,"decoder_disagreements":0,"combined_q_transition_cases":0,"closed_and_q_preserving":0,"finite_trace_checks":0,"finite_trace_disagreements":0}
    for p in partition_labels(4):
        counts["partitions"] += 1
        qs=list(itertools.product(range(2),repeat=4))
        goodq=[]
        for values in qs:
            counts["question_cases"]+=1
            f=factorable(p,values)
            counts["factorable_questions"]+=f
            counts["decoder_disagreements"]+=(f!=explicit_decoder_exists(p,values))
            if f: goodq.append(values)
        for t in itertools.product(range(4),repeat=4):
            counts["transition_cases"]+=1
            values=tuple(p[t[s]] for s in range(4))
            closed=factorable(p,values)
            counts["closed_transitions"]+=closed
            counts["decoder_disagreements"]+=(closed!=explicit_decoder_exists(p,values))
            counts["combined_q_transition_cases"]+=len(qs)
            if closed:
                counts["closed_and_q_preserving"]+=len(goodq)
                for question in goodq:
                    for x,y in itertools.combinations(range(4),2):
                        if p[x]!=p[y]:continue
                        a,b=x,y
                        for step in range(5):
                            counts["finite_trace_checks"]+=1
                            counts["finite_trace_disagreements"]+=(question[a]!=question[b])
                            a,b=t[a],t[b]
    out["continuation"]["exhaustive_finite_checks"] = counts
    # Fixed deterministic proof is stated separately; finite trace length is not an infinite-run proof.

    j=data["joint_witness"]
    sets=[set(j[k]) for k in ["information","model","receiver"]]
    out["joint_witness"]={"pairwise":[sorted(a&b) for a,b in itertools.combinations(sets,2)],"joint":sorted(set.intersection(*sets)),"after_supplied_decoder":sorted(sets[0]&sets[1]&set(j["receiver_after_supplied_decoder"]))}
    b=data["renewal_budget"]
    fixed=sum(Fraction(b[k]) for k in ["construction","indexing","review","maintenance"])
    per_use=Fraction(b["direct_per_use"])-Fraction(b["composed_per_use"])
    out["renewal_budget"]={"fixed_cost":str(fixed),"per_use_saving":str(per_use),"net_by_horizon":{str(n):str(n*per_use-fixed) for n in b["horizons"]},"break_even":str(fixed/per_use) if per_use>0 else None,"cost_class":"STIPULATED_NOT_MEASURED"}
    return out


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--inputs',type=Path,default=Path(__file__).with_name('study-inputs.json'))
    parser.add_argument('--output',type=Path,default=Path(__file__).with_name('study-results.json'))
    args=parser.parse_args()
    raw=args.inputs.read_bytes()
    results=run(json.loads(raw))
    results['input_sha256']=hashlib.sha256(raw).hexdigest()
    results['script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.output.write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'output':str(args.output),'withdrawal':results['withdrawal'],'inquiry':results['inquiry'],'continuation':results['continuation'],'joint_witness':results['joint_witness'],'renewal_budget':results['renewal_budget']},indent=2))
