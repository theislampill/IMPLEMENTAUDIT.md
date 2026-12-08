#!/usr/bin/env python3
"""Constructed IR discriminators; Python 3 standard library only.

No model calls, learned relevance judgment, or human performance are measured.
The finite corpus, labels, rank orders and vocabulary intervention are stipulated.
"""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "probe-inputs.json"
x = json.loads(INPUT.read_text())

def ap(ranking, qrels):
    relevant = sum(v > 0 for v in qrels.values())
    if not relevant:
        return None
    seen = 0
    terms = []
    for i, d in enumerate(ranking, 1):
        if qrels.get(d, 0) > 0:
            seen += 1
            terms.append(seen / i)
    return sum(terms) / relevant

def bpref(ranking, qrels):
    """Judged-only bpref with denominator min(R,N); no claim to correct biased pools."""
    r = sum(v > 0 for v in qrels.values())
    n = sum(v == 0 for v in qrels.values())
    if not r or not n:
        return None
    denom = min(r, n)
    seen_nonrel = 0
    terms = []
    for d in ranking:
        if d not in qrels:
            continue
        if qrels[d] == 0:
            seen_nonrel += 1
        else:
            terms.append(1 - min(seen_nonrel, denom) / denom)
    return sum(terms) / r

def ndcg(ranking, grades, k):
    """Explicit linear gain, log2(i+1) discount; not exponential-gain nDCG."""
    dcg = sum(grades.get(d, 0) / math.log2(i + 1) for i, d in enumerate(ranking[:k], 1))
    ideal = sum(g / math.log2(i + 1) for i, g in enumerate(sorted(grades.values(), reverse=True)[:k], 1))
    return dcg / ideal if ideal else None

def tokenize(s):
    return re.findall(r"[a-z0-9]+", s.lower())

def bm25_rank(corpus, query, k1, b):
    bags = {d["id"]: Counter(tokenize(d["text"])) for d in corpus}
    n = len(bags)
    mean_len = sum(sum(b.values()) for b in bags.values()) / n
    df = Counter(t for bag in bags.values() for t in bag)
    scores = {}
    for doc, bag in bags.items():
        score = 0.0
        for term, qf in Counter(tokenize(query)).items():
            tf = bag.get(term, 0)
            idf = math.log(1 + (n - df.get(term, 0) + 0.5) / (df.get(term, 0) + 0.5))
            denom = tf + k1 * (1 - b + b * sum(bag.values()) / mean_len)
            score += qf * idf * tf * (k1 + 1) / denom
        scores[doc] = score
    ranking = sorted(scores, key=lambda d: (-scores[d], d))
    return {"ranking": ranking, "scores": scores}

out = {
    "status": "EXECUTED_CONSTRUCTED_ANALYTICAL_PROBE",
    "date": "2026-12-06",
    "input_sha256": hashlib.sha256(INPUT.read_bytes()).hexdigest(),
    "evidence_ceiling": "Exact arithmetic and implemented behavior on stipulated finite examples; no empirical generalization, corpus realism, human or model competence, causal benefit, or production suitability.",
    "observations": {}
}
q = x["qrels"]
out["observations"]["incomplete_judgments"] = {
    name: {"full_AP": ap(rank, q["truth"]), "incomplete_AP_unjudged_as_zero": ap(rank, q["observed"]), "incomplete_bpref": bpref(rank, q["observed"]), "judged_fraction_at_2": sum(d in q["observed"] for d in rank[:2]) / 2}
    for name, rank in q["rankings"].items()
}
t = x["task_utility"]
grades = {d["id"]: d["topic_grade"] for d in t["corpus"]}
facts = {d["id"]: set(d["facts"]) for d in t["corpus"]}
out["observations"]["ranking_vs_task"] = {
    name: {"linear_nDCG_at_2": ndcg(rank, grades, 2), "material_evidence_found": any(t["required_fact"] in facts[d] for d in rank[:2]), "missed_material_fact_count": int(not any(t["required_fact"] in facts[d] for d in rank[:2])), "justified_decision_possible_under_stipulated_rule": any(t["required_fact"] in facts[d] for d in rank[:2]), "documents_read": 2}
    for name, rank in t["rankings"].items()
}
f = x["reformulation"]
queries = {"literal": f["query"], "blind_feedback": f["query"] + " " + f["blind_expansion"], "explicit_reformulation": f["query"] + " " + f["explicit_expansion"]}
out["observations"]["reformulation"] = {}
for arm, query in queries.items():
    z = bm25_rank(f["corpus"], query, f["bm25_k1"], f["bm25_b"])
    z.update({"query": query, "relevant_rank": z["ranking"].index(f["relevant_document"]) + 1, "material_evidence_found_at_1": z["ranking"][0] == f["relevant_document"], "candidate_documents_scored": len(f["corpus"]), "query_terms": len(tokenize(query))})
    out["observations"]["reformulation"][arm] = z
c = x["score_calibration"]
transformed = [c["affine_scale"] * s + c["affine_shift"] for s in c["scores"]]
out["observations"]["rank_does_not_calibrate_probability"] = {
    "original": c["scores"], "transformed": transformed,
    "same_order": sorted(range(len(c["scores"])), key=lambda i: c["scores"][i]) == sorted(range(len(transformed)), key=lambda i: transformed[i]),
    "transformed_outside_probability_range": any(s > 1 for s in transformed),
    "meaning": "Ranking alone cannot distinguish these score scales and therefore does not identify a probability calibration."
}
o = out["observations"]
assert o["incomplete_judgments"]["A"]["full_AP"] < o["incomplete_judgments"]["B"]["full_AP"]
assert o["incomplete_judgments"]["A"]["incomplete_AP_unjudged_as_zero"] > o["incomplete_judgments"]["B"]["incomplete_AP_unjudged_as_zero"]
assert o["ranking_vs_task"]["topical"]["linear_nDCG_at_2"] > o["ranking_vs_task"]["task_aware"]["linear_nDCG_at_2"]
assert not o["ranking_vs_task"]["topical"]["justified_decision_possible_under_stipulated_rule"]
assert o["ranking_vs_task"]["task_aware"]["justified_decision_possible_under_stipulated_rule"]
assert not o["reformulation"]["blind_feedback"]["material_evidence_found_at_1"]
assert o["reformulation"]["explicit_reformulation"]["material_evidence_found_at_1"]
assert o["rank_does_not_calibrate_probability"]["same_order"]
(ROOT / "probe-results.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=2))
