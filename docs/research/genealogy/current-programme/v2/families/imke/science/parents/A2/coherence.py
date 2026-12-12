#!/usr/bin/env python3
"""Check the concrete cross-evidence dependencies introduced by continuation.

Read-only: graph scores, shared context bytes/delta, embedded FCA identities and
new-case/affected-property references. This is not a replacement for scientific
review or the existing general packet validator.
"""
import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(root, evidence_only=False):
    outcomes = []
    read_paths = []

    def read(rel):
        path = root / rel
        read_paths.append(path)
        return json.loads(path.read_text())

    def record(name, passed, detail):
        outcomes.append({"check": name, "status": "PASS" if passed else "FAIL",
                         "detail": detail})

    fpath = "experiments/fca_basis/fixture.json"
    f = read(fpath)
    fr = read("experiments/fca_basis/results.json")
    gr = read("experiments/graph_repair/results.json")
    rr = read("experiments/receiving_operations/results.json")
    q = read("experiments/query_cost/results.json")
    rel_fixture = root / "experiments/receiving_operations/fixture.json"
    read_paths.append(rel_fixture)
    record("shared_FCA_and_lens_fixture_bytes", (root / fpath).read_bytes() == rel_fixture.read_bytes(),
           "The context lens and FCA mechanism consume byte-identical incidence, background and update input.")

    variants = {v["variant"]: {x["state"]: x["score"] for x in v["complete_assignment_table"]}
                for v in gr["variants"]}
    received = {x["id"]: x["score"] for x in f["graph_receiver"]["states"]}
    record("FCA_received_graph_base_scores", received == variants["anchored_base"],
           {"received": received, "graph_output": variants["anchored_base"]})
    record("FCA_received_changed_graph_scores", f["graph_receiver"]["changed_scores"] == variants["changed_dependency"],
           {"received": f["graph_receiver"]["changed_scores"], "graph_output": variants["changed_dependency"]})

    obj = f["update"]["object"]
    expected_cells = {a: a in obj["attributes"] for a in f["attributes"]}
    lens = rr["context_lens"]
    delta = lens["actual_delta"]
    same_delta = (delta["object_id"] == obj["id"] and delta["cells"] == expected_cells
                  and fr["changed_context"]["added_object"] == obj)
    record("FCA_and_lens_actual_row_delta", same_delta,
           {"FCA_added_object": obj, "lens_delta": delta})
    record("FCA_and_lens_implication_invalidation", (
        lens["abc_implies_d"]["before"]["status"] == "true_in_declared_context"
        and lens["abc_implies_d"]["after_actual_row"]["status"] == "false"
        and lens["abc_implies_d"]["after_actual_row"]["counterexamples"] == [obj["id"]]
        and {tuple(r["premise"]) for r in fr["changed_context"]["invalidated_DG_rules"]} == {("a", "b", "c")}
        and lens["abc_implies_d"]["unknown_instead_of_negative"]["status"] == "unknown"
        and lens["a_implies_b_after"]["status"] == "true_in_declared_context"
        and lens["b_implies_a_after"]["status"] == "true_in_declared_context"
    ), "Both mechanisms refute abc→d only for the actual negative d row, preserve a↔b and retain unknown d as unknown.")
    code_path = root / "experiments/fca_basis/run_fca.py"
    read_paths.append(code_path)
    record("FCA_embedded_code_and_fixture_identity", (
        fr["code_sha256"] == digest(code_path)
        and fr["fixture_sha256"] == digest(root / fpath)
    ), "FCA result identifies the exact packaged code and fixture bytes.")

    if not evidence_only:
        registry = read("data/registry.json")
        sections = {name: {x["id"]: x for x in registry.get(name, [])}
                    for name in ["properties", "profiles", "predicates", "sources", "cases"]}
        case_ids = {"CASE-FCA-V2-01", "CASE-FCA-V2-02", "CASE-FCA-V2-03", "CASE-FCA-V2-04",
                    gr["case_id"], q["id"]}
        case_ids.update(rr[k]["case_id"] for k in ["module", "context_lens", "fca_graph", "alignment"])
        absent_cases = sorted(case_ids - set(sections["cases"]))
        record("continuation_cases_registered", not absent_cases,
               {"expected_ids": sorted(case_ids), "absent": absent_cases})
        errors = []
        ref_sections = {"property_ids": "properties", "profile_ids": "profiles",
                        "predicate_ids": "predicates", "source_ids": "sources"}
        for case_id in sorted(case_ids & set(sections["cases"])):
            case = sections["cases"][case_id]
            for field, target in ref_sections.items():
                for ref in case.get(field, []):
                    if ref not in sections[target]:
                        errors.append({"record": case_id, "field": field, "missing": ref})
            for member in case.get("artifacts", []):
                if isinstance(member, str) and not (root / member).is_file():
                    errors.append({"record": case_id, "missing_artifact": member})
        for prop_id in ["FCA-02", "FCA-05", "CMP-06"]:
            prop = sections["properties"].get(prop_id)
            if prop is None:
                errors.append({"missing_property": prop_id})
                continue
            for field, target in ref_sections.items():
                for ref in prop.get(field, []):
                    if ref not in sections[target]:
                        errors.append({"record": prop_id, "field": field, "missing": ref})
        record("new_cases_and_affected_property_references", not errors, errors)

    return {
        "status": "PASS" if all(x["status"] == "PASS" for x in outcomes) else "FAIL",
        "scope": "evidence_only" if evidence_only else "evidence_and_registry",
        "checks": outcomes,
        "input_receipts": [{"path": str(p.relative_to(root)), "sha256": digest(p)}
                           for p in sorted(set(read_paths))],
        "evidence_ceiling": "Concrete cross-file consistency only; not independent scientific qualification or proof of the whole composition.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent,
                        help="Packet root; default is this script's directory.")
    parser.add_argument("--evidence-only", action="store_true",
                        help="Check source/result dependencies before registry integration; do not certify registry references.")
    args = parser.parse_args(argv)
    try:
        report = check(args.root.resolve(), args.evidence_only)
    except (OSError, KeyError, ValueError, TypeError) as exc:
        report = {"status": "FAIL", "error": str(exc),
                  "evidence_ceiling": "Required continuation input missing or malformed; no coherence conclusion."}
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
