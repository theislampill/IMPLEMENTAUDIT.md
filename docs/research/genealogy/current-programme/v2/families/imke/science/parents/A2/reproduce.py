#!/usr/bin/env python3
"""Reproduce declared authored fixtures without modifying the received packet.

Preserves the v1/v2/v3 runner commands and adds one bounded v4 FCA/action suite.
The original five commands, outputs and diagnosis-runtime comparison rule are
unchanged. Every command executes in a temporary copy of its suite directory.
"""
import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# lane, script, outputs, script arguments, separately stored scientific inputs
ORIGINAL_SPECS = [
    ("concepts_ontology", "probes.py", ["probe-results.json"], [], []),
    ("models_graphs", "discriminators.py", ["discriminator-results.json"], [], []),
    ("diagnosis", "probes.py", ["probe-results.json"], [], []),
    ("diagnosis_supplement", "probes.py", ["probe-results.json"], [], []),
    ("composite", "run_probes.py",
     ["results/probe_results.json", "results/generated_solution.json"],
     ["--output-dir", "results"], ["probe_inputs.json"]),
]
CONTINUATION_SPECS = [
    ("fca_basis", "run_fca.py", ["results.json"], [], ["fixture.json"]),
    ("graph_repair", "graph_repair.py", ["results.json"], [], ["fixture.json"]),
    ("query_cost", "compare_query_policies.py", ["results.json"], [], ["fixture.json"]),
    ("receiving_operations", "run_discriminators.py", ["results.json"], [], ["fixture.json"]),
]


CONVERGENCE_SPECS = [
    ("composite_receiving", "run_receiving.py",
     ["results.json", "diagnosis/results.json", "graph/results.json", "other_ports/results.json"], [],
     ["diagnosis/inputs.json", "graph/inputs.json", "other_ports/inputs.json",
      "diagnosis/diagnostic_receiving.py", "graph/graph_receiving.py", "other_ports/other_receiving.py"]),
]


FCA_ACTION_SPECS = [("fca_actions", "fca_action_receiving.py", ["results.json"], [], ["inputs.json"])]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scientific_output(value, lane):
    # Preserved verbatim in meaning from v1: diagnosis interpreter metadata is
    # provenance, not a scientific result. No other output field is ignored.
    if lane == "diagnosis" and isinstance(value, dict):
        return {k: v for k, v in value.items() if k != "runtime"}
    return value


def source_snapshot(directory):
    return {str(p.relative_to(directory)): digest(p)
            for p in sorted(directory.rglob("*")) if p.is_file()
            and "__pycache__" not in p.parts}


def file_receipts(src, lane, names):
    return [{"path": "experiments/" + lane + "/" + name,
             "sha256": digest(src / name) if (src / name).is_file() else None}
            for name in names]


def reproduce_suite(packet, temporary_root, spec):
    lane, script, outputs, arguments, inputs = spec
    src = packet / "experiments" / lane
    dst = temporary_root / lane
    required = [script, *inputs, *outputs]
    missing = [name for name in required if not (src / name).is_file()]
    base = {
        "suite": lane,
        "command": ["python", script, *arguments],
        "code": file_receipts(src, lane, [script]),
        "inputs": file_receipts(src, lane, inputs),
        "input_note": ("External input files listed."
                       if inputs else "The fixture is embedded in the hashed script, as in v1."),
    }
    if missing:
        return dict(base, status="FAIL", exit_code=None, outputs=[],
                    stderr="Missing declared packet members: " + ", ".join(missing),
                    source_unchanged=True)
    before = source_snapshot(src)
    shutil.copytree(src, dst)
    for name in outputs:
        (dst / name).unlink()
    timed_out = False
    try:
        run = subprocess.run([sys.executable, str(dst / script), *arguments],
                             cwd=dst, text=True, capture_output=True, timeout=60)
        exit_code, stderr = run.returncode, run.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out, exit_code = True, None
        stderr = "Suite exceeded the 60-second reproduction limit."
        if exc.stderr:
            stderr += "\n" + (exc.stderr.decode(errors="replace")
                               if isinstance(exc.stderr, bytes) else exc.stderr)
    compared = []
    for name in outputs:
        target, expected = dst / name, src / name
        error = None
        got = None
        try:
            got = json.loads(target.read_text()) if target.exists() else None
            want = json.loads(expected.read_text())
            same = target.exists() and got == want
            equivalent = target.exists() and scientific_output(got, lane) == scientific_output(want, lane)
        except (OSError, ValueError) as exc:
            same, equivalent, error = False, False, str(exc)
        item = {
            "path": lane + "/" + name,
            "parsed_output_equal": same,
            "scientific_output_equivalent": equivalent,
            "ignored_execution_metadata": ["runtime"] if lane == "diagnosis" else [],
            "expected_sha256": digest(expected),
            "reproduced_sha256": digest(target) if target.exists() else None,
        }
        if error:
            item["parse_error"] = error
        compared.append(item)
    unchanged = before == source_snapshot(src)
    ok = exit_code == 0 and not timed_out and unchanged and all(
        item["scientific_output_equivalent"] for item in compared)
    return dict(base, status="PASS" if ok else "FAIL", exit_code=exit_code,
                outputs=compared, stderr=stderr if not ok else "",
                source_unchanged=unchanged,
                comparison_note="Exact deterministic parsed JSON equality; only original diagnosis runtime metadata is excluded from scientific equality.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--fca-actions-only", action="store_true", help="Run only the bounded v4 FCA/formal-action receiving calculation.")
    selection.add_argument("--convergence-only", action="store_true",
                           help="Run only the focused v3 composite receiving calculations.")
    selection.add_argument("--continuation-only", action="store_true",
                           help="Run only the four affected continuation suites.")
    selection.add_argument("--original-only", action="store_true",
                           help="Run only the five unchanged v1 suites.")
    parser.add_argument("--root", type=Path, default=ROOT,
                        help="Packet root containing experiments/; default is this script's directory.")
    args = parser.parse_args(argv)
    packet = args.root.resolve()
    if args.fca_actions_only:
        chosen, selection_name = FCA_ACTION_SPECS, "fca_actions_only"
    elif args.convergence_only:
        chosen, selection_name = CONVERGENCE_SPECS, "convergence_only"
    elif args.continuation_only:
        chosen, selection_name = CONTINUATION_SPECS, "continuation_only"
    elif args.original_only:
        chosen, selection_name = ORIGINAL_SPECS, "original_only"
    else:
        chosen, selection_name = ORIGINAL_SPECS + CONTINUATION_SPECS + CONVERGENCE_SPECS + FCA_ACTION_SPECS, "all"
    with tempfile.TemporaryDirectory(prefix="a2-reproduce-") as tmp:
        results = [reproduce_suite(packet, Path(tmp), spec) for spec in chosen]
    report = {
        "status": "PASS" if all(r["status"] == "PASS" for r in results) else "FAIL",
        "python": platform.python_version(),
        "selection": selection_name,
        "suite_count": len(results),
        "suite_results": results,
        "source_packet_unchanged": all(r["source_unchanged"] for r in results),
        "evidence_ceiling": "Repeatability of authored finite calculations only; not source-algorithm replication, field efficacy, independent scientific qualification or native implementation.",
    }
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
