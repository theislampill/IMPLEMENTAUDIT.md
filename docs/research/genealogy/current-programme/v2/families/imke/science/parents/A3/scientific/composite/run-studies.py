#!/usr/bin/env python3
"""Finite constructed A3 discriminators; no network or empirical performance claim."""
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
import argparse, hashlib, json, platform

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def num(value):
    return int(value) if value.denominator == 1 else str(value)

def optimal(scores):
    low = min(scores.values())
    return sorted(k for k, v in scores.items() if v == low)

def run(d):
    result = {"evidence_class":d["evidence_class"], "units":d["units"]}
    summaries = {}
    outcomes = []
    for world, actions in d["worlds"].items():
        summaries[world] = {}
        for action, xs in actions.items():
            summaries[world][action] = {
                "mean":num(F(sum(xs),len(xs))),
                "threshold_exceedance_probability":num(F(sum(x>d["threshold"] for x in xs),len(xs))),
                "raw_outcomes":xs,
                "task_arranged_outcomes":sorted(xs)
            }
        for penalty in d["penalties"]:
            scores={a:F(sum(xs),len(xs))+penalty*F(sum(x>d["threshold"] for x in xs),len(xs)) for a,xs in actions.items()}
            outcomes.append({"world":world,"penalty":penalty,"expected_losses":{a:num(v) for a,v in scores.items()},"optimal":optimal(scores)})
    common_means = len({tuple((a,v["mean"]) for a,v in sorted(m.items())) for m in summaries.values()})==1
    fibers=[]
    for penalty in d["penalties"]:
        sets=[set(x["optimal"]) for x in outcomes if x["penalty"]==penalty]
        shared=set.intersection(*sets)
        fibers.append({"penalty":penalty,"same_mean_representation":common_means,"joint_optimal_actions":sorted(shared),"mean_summary_sufficient_for_these_worlds":bool(shared)})
    result["representation"]={"summaries":summaries,"decisions":outcomes,"fiber_checks":fibers,"equal_information_raw_vs_sorted":all(sorted(v["raw_outcomes"])==v["task_arranged_outcomes"] for w in summaries.values() for v in w.values()),"human_or_model_format_gain":"UNMEASURED"}
    q=d["reuse"];rs=[]
    for sc in q["scenarios"]:
        p=None if sc["change_probability"] is None else F(sc["change_probability"])
        # Checking costs 2; after a detected change fresh retrieval costs 6,
        # and otherwise the cached read costs 1. Exact iff check, stable snapshot:
        # neither false negatives nor false positives; see input check_semantics.
        if p is None:
            rs.append({"id":sc["id"],"expected_losses":"UNKNOWN: change probability not supplied","sound_check_policy":"check then retrieve on change; exact expected loss requires p","direct_fresh_loss":q["fresh_cost"],"claims":"No optimum certified from absent probability"})
            continue
        scores={"fresh":F(q["fresh_cost"]),"cache":F(q["cache_cost"])+p*q["stale_loss"]}
        excluded={}
        if sc["validator_sound"]:
            scores["checked_cache"]=q["version_check_cost"]+(1-p)*q["cache_cost"]+p*q["fresh_cost"]
        else:
            excluded["checked_cache"]="UNKNOWN: false-negative rate and consequent risk not supplied; cannot reuse sound-validator formula"
        rs.append({"id":sc["id"],"expected_losses":{a:num(v) for a,v in scores.items()},"optimal_among_evaluable":optimal(scores),"not_evaluable":excluded,"global_optimum_certified":not bool(excluded)})
    result["reuse"]={"scenarios":rs,"cache_vs_fresh_threshold_p":num(F(q["fresh_cost"]-q["cache_cost"],q["stale_loss"])),"checked_cache_vs_fresh_threshold_p":num(F(q["fresh_cost"]-q["version_check_cost"]-q["cache_cost"],q["fresh_cost"]-q["cache_cost"])),"cache_vs_checked_cache_threshold_p":num(F(q["version_check_cost"],q["stale_loss"]-q["fresh_cost"]+q["cache_cost"])),"check_semantics":q["check_semantics"]}
    sensitivity=[]
    for sc in q['numerical_error_sensitivity']:
        p=F(sc['change_probability']); wrong=sc['incorrect_given_change']
        if wrong is None:
            sensitivity.append({'id':sc['id'],'expected_optimum':'UNKNOWN: probability of numerical incorrectness conditional on change not supplied','fresh':q['fresh_cost'],'checked_cache':num(q['version_check_cost']+(1-p)*q['cache_cost']+p*q['fresh_cost'])})
        else:
            scores={'fresh':F(q['fresh_cost']),'cache':F(q['cache_cost'])+p*F(wrong)*q['stale_loss'],'checked_cache':q['version_check_cost']+(1-p)*q['cache_cost']+p*q['fresh_cost']}
            sensitivity.append({'id':sc['id'],'expected_losses':{a:num(v) for a,v in scores.items()},'optimal_among_these_procedures':optimal(scores)})
    result['reuse']['loss_semantics']=q['loss_semantics']
    result['reuse']['different_loss_event_sensitivity']=sensitivity
    j=d["joint"];names=["design_suitability","reader_affordance","reuse_route"]
    pairwise={" & ".join(z):sorted(set(j[z[0]])&set(j[z[1]])) for z in combinations(names,2)}
    result["joint"]={"pairwise_intersections":pairwise,"all_pairwise_nonempty":all(pairwise.values()),"joint_intersection":sorted(set.intersection(*(set(j[n]) for n in names))),"changed_reuse_joint":sorted(set(j["design_suitability"])&set(j["reader_affordance"])&set(j["repaired_reuse_route"]))}
    e=d["economics"];fixed=e["creation_cost"]+e["maintenance_cost"]
    result["economics"]={"net_values":[{"uses":n,"net_value":n*e["per_use_saving"]-fixed} for n in e["uses"]],"break_even_uses":num(F(fixed,e["per_use_saving"])),"sensitivity":[{"per_use_saving":s,"break_even_uses":"NEVER_POSITIVE" if s<=0 else num(F(fixed,s))} for s in e["saving_sensitivity"]],"measured_real_costs":False}
    return result

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--inputs",default=str(Path(__file__).with_name("study-inputs.json")));ap.add_argument("--output",default=str(Path(__file__).with_name("study-results.json")));a=ap.parse_args()
    p=Path(a.inputs);r=run(json.loads(p.read_text()));r["runtime"]={"python":platform.python_version(),"script_sha256":digest(Path(__file__)),"inputs_sha256":digest(p)}
    Path(a.output).write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps({"result":"EXECUTED","output":a.output,"sections":[k for k in r if k not in ["runtime","units","evidence_class"]],"empirical_efficacy_claim":False}))
