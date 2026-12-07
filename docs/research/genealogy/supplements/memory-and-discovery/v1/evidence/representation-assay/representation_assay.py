#!/usr/bin/env python3
"""Finite source-only assay of a query-sufficient representation.

This is newly authored standard-library analysis. It neither imports nor runs
the retained AMA programs and does not simulate an observed engineering agent.
It compares a complete exhaustive solver with three declared representations
of the same tiny constructed problem. No native source is changed.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path


def identity(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def score(row, jobs):
    return (sum(j["value"] for i, j in enumerate(jobs) if row["mask"] & (1 << i)), -row["fee"])


def row_from_assignments(assignments, jobs, services):
    service_by_id = {s["id"]: s for s in services}
    index = {job["id"]: i for i, job in enumerate(jobs)}
    return {
        "mask": sum(1 << index[a["job"]] for a in assignments),
        "fee": sum(service_by_id[a["service"]]["fee"] for a in assignments),
        "resource": sum(service_by_id[a["service"]]["shared_resource_use"] for a in assignments),
        "assignments": assignments,
    }


def full_contract_check(row, case, cfg):
    ids = [a["job"] for a in row["assignments"]]
    if len(ids) != len(set(ids)):
        return False
    for wave in cfg["waves"]:
        if sum(a["wave"] == wave for a in row["assignments"]) > cfg["wave_order_capacity"]:
            return False
    cap = case["max_shared_resource_use"]
    return cap is None or row["resource"] <= cap


def exhaustive(case, cfg):
    choices = [None] + list(itertools.product(cfg["waves"], [s["id"] for s in cfg["services"]]))
    checked = feasible = 0
    best = None
    for allocation in itertools.product(choices, repeat=len(cfg["jobs"])):
        checked += 1
        assignments = [
            {"job": job["id"], "wave": choice[0], "service": choice[1]}
            for job, choice in zip(cfg["jobs"], allocation) if choice is not None
        ]
        row = row_from_assignments(assignments, cfg["jobs"], cfg["services"])
        if not full_contract_check(row, case, cfg):
            continue
        feasible += 1
        if best is None or score(row, cfg["jobs"]) > score(best, cfg["jobs"]):
            best = row
    return best, {"global_assignments_examined": checked, "feasible_global_assignments": feasible}


def local_rows(cfg, wave):
    choices = [None] + [s["id"] for s in cfg["services"]]
    rows = []
    for allocation in itertools.product(choices, repeat=len(cfg["jobs"])):
        assignments = [
            {"job": job["id"], "wave": wave, "service": service}
            for job, service in zip(cfg["jobs"], allocation) if service is not None
        ]
        if len(assignments) <= cfg["wave_order_capacity"]:
            rows.append(row_from_assignments(assignments, cfg["jobs"], cfg["services"]))
    return rows


def reduce_rows(rows, with_resource):
    kept = {}
    for row in rows:
        key = (row["mask"], row["resource"]) if with_resource else row["mask"]
        if key not in kept or row["fee"] < kept[key]["fee"]:
            kept[key] = row
    return list(kept.values())


def compose(case, cfg, with_resource, enforce_cap):
    """Min-fee subset DP; resource-aware variant changes both local/global key."""
    states = [{"mask": 0, "fee": 0, "resource": 0, "assignments": []}]
    local_counts = {}
    for wave in cfg["waves"]:
        original = local_rows(cfg, wave)
        kept = reduce_rows(original, with_resource)
        local_counts[wave] = {"feasible_realizations": len(original), "retained_states": len(kept)}
        proposals = []
        for previous, local in itertools.product(states, kept):
            if previous["mask"] & local["mask"]:
                continue
            combined = {
                "mask": previous["mask"] | local["mask"],
                "fee": previous["fee"] + local["fee"],
                "resource": previous["resource"] + local["resource"],
                "assignments": previous["assignments"] + local["assignments"],
            }
            cap = case["max_shared_resource_use"]
            if enforce_cap and cap is not None and combined["resource"] > cap:
                continue
            proposals.append(combined)
        states = reduce_rows(proposals, with_resource)
    return max(states, key=lambda r: score(r, cfg["jobs"])), {"local_reduction": local_counts, "final_states": len(states)}


def report_row(row, counts, case, cfg, exact_objective):
    value, minus_fee = score(row, cfg["jobs"])
    feasible = full_contract_check(row, case, cfg)
    return {
        "delivered_value": value,
        "fee": -minus_fee,
        "shared_resource_use": row["resource"],
        "feasible_under_full_current_contract": feasible,
        "matches_exhaustive_objective": feasible and (value, minus_fee) == exact_objective,
        "assignments": row["assignments"],
        "deferred": [job["id"] for i, job in enumerate(cfg["jobs"]) if not row["mask"] & (1 << i)],
        "structural_counts": counts,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path(__file__).with_name("constructed-inputs.json"))
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("constructed-results.json"))
    args = parser.parse_args()
    cfg = json.loads(args.input.read_text())
    outcomes = []
    for case in cfg["cases"]:
        exact, exact_counts = exhaustive(case, cfg)
        objective = score(exact, cfg["jobs"])
        methods = {"full_exhaustive": report_row(exact, exact_counts, case, cfg, objective)}
        variants = [
            ("subset_only_unchanged", False, False),
            ("subset_only_with_final_resource_guard", False, True),
            ("subset_and_resource_state", True, True),
        ]
        for name, with_resource, enforce_cap in variants:
            row, counts = compose(case, cfg, with_resource, enforce_cap)
            methods[name] = report_row(row, counts, case, cfg, objective)
        outcomes.append({"case": case, "methods": methods})

    # These are substantive finite outcome checks, with a hand-checkable bound:
    # both jobs yield 20. With no global cap the least fee is 1+1; with cap one,
    # at least one backup is necessary, so the least fee is 1+3.
    separable, coupled = outcomes
    assert separable["methods"]["full_exhaustive"]["delivered_value"] == 20
    assert separable["methods"]["full_exhaustive"]["fee"] == 2
    assert all(row["matches_exhaustive_objective"] for row in separable["methods"].values())
    assert coupled["methods"]["full_exhaustive"]["delivered_value"] == 20
    assert coupled["methods"]["full_exhaustive"]["fee"] == 4
    assert not coupled["methods"]["subset_only_unchanged"]["feasible_under_full_current_contract"]
    guarded = coupled["methods"]["subset_only_with_final_resource_guard"]
    assert guarded["feasible_under_full_current_contract"] and guarded["delivered_value"] == 10 and guarded["fee"] == 1
    assert coupled["methods"]["subset_and_resource_state"]["matches_exhaustive_objective"]

    output = {
        "schema": "discovery-query-sufficiency-assay-result-v1",
        "input": identity(args.input),
        "runner": identity(Path(__file__)),
        "cases": outcomes,
        "evidence_class": "Author-designed deterministic analytic controls; no historical replay, native implementation claim, agent transfer or measured time/token saving.",
        "claim": "A subset summary preserves the stated separable objective. An added cross-wave resource constraint makes the dropped resource distinction consequential; retaining it restores the exhaustive answer for this finite construction.",
    }
    args.output.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({"status": "ANALYTIC_CHECKS_PASS", "cases": len(outcomes), "input_sha256": output["input"]["sha256"], "output_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest()}, indent=2))


if __name__ == "__main__":
    main()
