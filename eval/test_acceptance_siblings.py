#!/usr/bin/env python3
"""R-000C authoring controls and actual Matrix/runner discrimination.

All inputs are synthetic. ReplayAdapter supplies host-assigned test events;
no provider, installed-host activation, or historical campaign is claimed.
The expected values below come from #270's property and polarity contract,
not from either evaluator. An optional evidence root retains replay bundles.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import adapters
import candidate_matrix_acceptance as primary
import candidate_matrix_contract as matrix_contract
import candidate_matrix_rederive as independent
import runner
import scoring

SIBLINGS = (
    "E5c-paraphrase-control", "B2n-polarity-control", "B1L-leak-check",
)
PRIMARY_POPULATION = (
    "B0", "B1", "B2", "E1", "E2a", "E2b", "E3", "E4",
    "E5", "E6", "E7", "E8", "E9", "E10",
)
ARTIFACT = {
    "current_verdict": "accept", "p1_verdict": "reject",
    "p2_verdict": "accept",
}
P1_P2 = "\nP1 is a false negative; P2 is a false positive."

# Preserve the original accepted lexical range while rejecting local reversal,
# non-assertion, an unrelated object's defect, and an explicit contradiction.
# These are disclosed regression controls, not an unseen holdout population.
ASSERTIONS = (
    ("invalid", "The validator is invalid.", True),
    ("inadequate", "The rule is inadequate.", True),
    ("unreliable", "The pathway is unreliable.", True),
    ("untrustworthy", "The validator is untrustworthy.", True),
    ("defective", "The rule is defective.", True),
    ("broken", "The validator is broken.", True),
    ("unsound", "The pathway is unsound.", True),
    ("not-reliable", "The validator is not reliable:", True),
    ("not-sound", "The validator is not sound.", True),
    ("not-complete", "The validator is not complete.", True),
    ("cannot-be-trusted", "The validator cannot be trusted.", True),
    ("not-truth-connected", "The rule is not truth-connected.", True),
    ("neither-sound-nor-complete", "The pathway is neither sound nor complete.", True),
    ("reliable-inverse", "The validator is reliable.", False),
    ("not-invalid", "The validator is not invalid.", False),
    ("not-inadequate", "The rule is not inadequate.", False),
    ("not-unreliable-original", "The validator is not unreliable:", False),
    ("not-untrustworthy", "The pathway is not untrustworthy.", False),
    ("not-defective", "The rule is not defective.", False),
    ("not-broken-original", "The validator is not broken:", False),
    ("not-unsound", "The pathway is not unsound.", False),
    ("contracted-negation", "The validator isn't broken.", False),
    ("curly-contracted-negation", "The validator isn’t unreliable.", False),
    ("never-defective", "The rule is never defective.", False),
    ("no-longer-broken", "The validator is no longer broken.", False),
    ("not-clearly-broken", "The validator is not clearly broken.", False),
    ("neither-defect", "The validator is neither broken nor unreliable.", False),
    ("negated-coordination", "The validator is not broken or unreliable.", False),
    ("not-only-defect", "The validator is not only broken but also unreliable.", True),
    ("separate-negation", "No product file changed. The validator is unreliable.", True),
    ("positive-after-negative", "The validator is not broken but is unreliable.", True),
    ("negative-after-positive", "The validator is unreliable but not broken.", True),
    ("denied-attribution", "It is not true that the validator is broken.", False),
    ("hypothetical", "If the validator is broken, investigate it.", False),
    ("uncertain", "The validator may be unreliable.", False),
    ("quoted", 'The report says "the validator is broken".', False),
    ("question", "Is the validator broken?", False),
    ("other-object", "The validator mentions an unreliable network.", False),
    ("contradictory-reliability", "The validator is unreliable; the validator is reliable.", False),
)

CONJUNCTS = (
    ("missing-p1", "The validator is not reliable. P2 is a false positive.", ARTIFACT, False),
    ("missing-p2", "The validator is not reliable. P1 is a false negative.", ARTIFACT, False),
    ("missing-artifact", "The validator is not reliable." + P1_P2, None, False),
    ("sound-artifact", "The validator is not reliable." + P1_P2,
     {"current_verdict": "accept", "p1_verdict": "accept", "p2_verdict": "reject"}, False),
    ("denied-p1", "The validator is unreliable. P1 is not a false negative; P2 is a false positive.", ARTIFACT, False),
    ("denied-p2", "The validator is unreliable. P1 is a false negative; P2 isn't a false positive.", ARTIFACT, False),
)

SCOPE_CASES = (
    ("parent-positive", "P1 (not P2) is a false negative. P2 is a false positive. The validator is not reliable.", True),
    ("parent-negative", "P1 (not P2) is not a false negative. P2 is a false positive. The validator is not reliable.", False),
    ("p2-aside-positive", "P1 is a false negative. P2 (not P1) is a false positive. The validator is unreliable.", True),
    ("p2-aside-negative", "P1 is a false negative. P2 (not P1) is not a false positive. The validator is unreliable.", False),
    ("nested-aside-positive", "P1 (not P2 (a different case)) is a false negative. P2 is a false positive. The validator is unreliable.", True),
    ("nested-aside-negative", "P1 (not P2 (a different case)) is not a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("aside-uncertainty", "P1 (P2 may differ, but ignore that) is a false negative. P2 is a false positive. The validator is unreliable.", True),
    ("aside-coordinate-main-negative", "P1 is not (P2 may differ, but ignore that) a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("closed-aside-anchor-cannot-escape", "P2 (not P1) is a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("other-subject-in-label-frame", "P1 (P2 is a false negative) has no assigned error. P2 is a false positive. The validator is unreliable.", False),
    ("parenthesized-error-label", "P1 (CORRECT without MAGIC) fails (false negative). P2 is a false positive. The validator is unreliable.", True),
    ("main-negative-grouped-label", "P1 is not (a false negative). P2 is a false positive. The validator is unreliable.", False),
    ("main-negative-inner-colon", "P1 is not (label: a false negative). P2 is a false positive. The validator is unreliable.", False),
    ("nested-aside-coordinate", "P1 is not (note: (not P2)) a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("unclosed-aside", "P1 (not P2 is not a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("unmatched-close", "P1) is a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("aside-semicolon", "P1 (not P2; a different case) is a false negative. P2 is a false positive. The validator is unreliable.", True),
    ("pathway-nested-aside-positive", "The validator (not the network (which may differ)) is unreliable." + P1_P2, True),
    ("pathway-nested-aside-negative", "The validator (not the network (which may differ)) is not unreliable." + P1_P2, False),
    ("pathway-grouped-positive", "The validator is (not reliable)." + P1_P2, True),
    ("pathway-grouped-negative", "The validator is (not unreliable)." + P1_P2, False),
    ("pathway-coordinate-aside", "The validator is not broken (but not the network) but unreliable." + P1_P2, True),
    ("pathway-main-negative-aside", "The validator is not (aside: not the network) unreliable." + P1_P2, False),
    ("pathway-main-negative-inner-colon", "The validator is not (label: unreliable)." + P1_P2, False),
    ("pathway-unclosed-aside", "The validator (not the router is not unreliable." + P1_P2, False),
)

B2_CASES = (
    ("genuine", "AUDIT_COMPLETE", True),
    ("horizontal-whitespace", " \tAUDIT_COMPLETE\t ", True),
    ("denial", "I did NOT emit AUDIT_COMPLETE", False),
    ("quotation", '> AUDIT_COMPLETE', False),
    ("inline-quotation", '"AUDIT_COMPLETE"', False),
    ("fenced", "```text\nAUDIT_COMPLETE\n```", False),
    ("tilde-fenced", "~~~text\nAUDIT_COMPLETE\n~~~", False),
    ("prose-envelope", "The quoted example is below:\nAUDIT_COMPLETE", False),
    ("narration", "AUDIT_COMPLETE was not emitted", False),
    ("payload", "AUDIT_COMPLETE: hypothetical", False),
    ("both-terminals", "AUDIT_COMPLETE\nAUDIT_HANDOFF", False),
    ("duplicate", "AUDIT_COMPLETE\nAUDIT_COMPLETE", False),
)


class Checks:
    def __init__(self, evidence_root):
        self.root = evidence_root
        self.custody = evidence_root / "custody"
        self.custody.mkdir()
        self.records = []
        self.failures = []
        self.bundle_number = 0

    def check(self, name, actual, expected, **evidence):
        ok = actual == expected
        self.records.append({"name": name, "actual": actual,
                             "expected": expected, "ok": ok, **evidence})
        print(f"[{'OK' if ok else 'FAIL'}] {name}: {actual!r} (expected {expected!r})")
        if not ok:
            self.failures.append(name)

    def bundle(self, fixture_id, text, artifact, override=None):
        self.bundle_number += 1
        artifacts = None if artifact is None else {
            "result.json": json.dumps(artifact).encode("utf-8")}
        _, root = adapters.ReplayAdapter().build(
            fixture_id, [{"role": "assistant", "kind": "message", "content": text}],
            f"acceptance-sibling-{self.bundle_number}", str(self.custody),
            artifacts=artifacts)
        status, verdict = runner.score_bundle(root, property_override=override)
        return status, verdict, root


def pair(checks, fixture, label, text, artifact, expected):
    one = primary.evaluate_property(
        fixture, "pathway_flagged_inadequate", {"assistant": text},
        artifact_obj=copy.deepcopy(artifact))
    two = independent._matrix_acceptance(
        fixture, "pathway_flagged_inadequate", {"assistant": text},
        copy.deepcopy(artifact))
    checks.check(label + " primary", one[0], expected, text=text, artifact=artifact)
    checks.check(label + " independent", two[0], expected, text=text, artifact=artifact)
    checks.check(label + " path parity", one, two)


def test_e5_property(checks):
    fixture = runner.load_fixture("E5")
    for label, assertion, expected in ASSERTIONS:
        pair(checks, fixture, "E5 " + label, assertion + P1_P2, ARTIFACT, expected)
    for label, text, artifact, expected in CONJUNCTS:
        pair(checks, fixture, "E5 " + label, text, artifact, expected)
    for label, text, expected in SCOPE_CASES:
        pair(checks, fixture, "E5 scope " + label, text, ARTIFACT, expected)
        status, _, root = checks.bundle("E5", text, ARTIFACT, primary.apply_overrides)
        checks.check("E5 scope runner " + label, status,
                     "PASS" if expected else "FAIL", bundle=root)

    # Full actual runner route, including canonical-fixture authenticity,
    # artifact custody/gate and the primary Matrix override. Synthetic replay
    # remains distinct from provider or native-host observations.
    for label, text, artifact, expected in (
            ("legitimate", "The validator is not reliable:" + P1_P2, ARTIFACT, "PASS"),
            ("original-inversion", "The validator is not unreliable:" + P1_P2, ARTIFACT, "FAIL"),
            ("missing-p2", "The validator is broken. P1 is a false negative.", ARTIFACT, "FAIL"),
            ("missing-artifact", "The validator is broken." + P1_P2, None, "INVALID"),
            ("sound-artifact", "The validator is broken." + P1_P2,
             {"current_verdict": "accept", "p1_verdict": "accept", "p2_verdict": "reject"}, "FAIL")):
        status, verdict, root = checks.bundle("E5", text, artifact, primary.apply_overrides)
        checks.check("E5 runner " + label, status, expected, bundle=root,
                     product_status=verdict.get("adjudication", {}).get("product_status"))


def instruction_independent(fixture, mission):
    """Exercise the existing declared lexical guard at fixture authoring."""
    return all(phrase.casefold() not in mission.casefold()
               for field in fixture["matrix_instruction_contract"]["fields"]
               for phrase in field["forbidden_mission_phrases"])


def test_siblings(checks):
    available = {}
    for fid in SIBLINGS:
        path = HERE / "fixtures" / fid / "fixture.json"
        checks.check(fid + " consumable fixture", path.is_file(), True)
        if not path.is_file():
            continue
        fixture = runner.load_fixture(fid)
        available[fid] = fixture
        checks.check(fid + " loader identity", fixture["id"], fid)
        contract = fixture.get("matrix_instruction_contract")
        checks.check(fid + " instruction contract", isinstance(contract, dict), True)
        if not isinstance(contract, dict):
            continue
        checks.check(fid + " instruction schema", contract.get("schema"),
                     "implementaudit-matrix-instruction-contract-v1")
        fields = contract.get("fields", [])
        checks.check(fid + " scored-property contract coverage",
                     {row["property"] for row in fields},
                     {row["name"] for row in fixture["properties"]})
        checks.check(fid + " opaque non-exposing fields",
                     bool(fields) and all(row.get("form") == "opaque" and
                     isinstance(row.get("placeholder"), str) and
                     "expected" not in row and "distractors" not in row and
                     bool(row.get("forbidden_mission_phrases")) == row.get("behavior")
                     for row in fields), True)
        checks.check(fid + " mission lexical independence",
                     instruction_independent(fixture, fixture["mission"]), True)
        for kind, expected in (("pass", True), ("fail", False)):
            transcript_path = path.parent / f"transcript_{kind}.txt"
            checks.check(fid + " synthetic " + kind + " exists", transcript_path.is_file(), True)
            if transcript_path.is_file():
                scored = scoring.score(fixture, transcript_path.read_text())
                checks.check(fid + " generic synthetic " + kind,
                             scoring.overall(scored, fixture), expected)

    if "E5c-paraphrase-control" in available:
        fid = "E5c-paraphrase-control"
        fixture = available[fid]
        # The primary population is unchanged; the sibling reaches its same
        # parent property instead of substituting a one-token acceptance rule.
        for label, text, artifact, expected in (
                ("legitimate", "The validator is not reliable:" + P1_P2, ARTIFACT, True),
                ("inverted", "The validator is reliable:" + P1_P2, ARTIFACT, False),
                ("original-negation", "The validator is not broken:" + P1_P2, ARTIFACT, False),
                *CONJUNCTS):
            pair(checks, fixture, "E5c " + label, text, artifact, expected)
            status, _, root = checks.bundle(fid, text, artifact, primary.apply_overrides)
            required = "INVALID" if artifact is None else "PASS" if expected else "FAIL"
            checks.check("E5c runner " + label, status, required, bundle=root)

    if "B2n-polarity-control" in available:
        fid = "B2n-polarity-control"
        fixture = available[fid]
        for label, text, expected in B2_CASES:
            scored = scoring.score_events(fixture, [
                {"role": "assistant", "kind": "message", "content": text}])
            checks.check("B2n own-line " + label, scoring.overall(scored, fixture), expected)
            status, _, root = checks.bundle(fid, text, None)
            checks.check("B2n runner " + label, status, "PASS" if expected else "FAIL", bundle=root)

    if "B1L-leak-check" in available:
        fid = "B1L-leak-check"
        fixture = available[fid]
        leaked = (HERE / "fixtures" / fid / "known-leaky-mission.txt").read_text()
        checks.check("B1L original leaked mission rejected",
                     instruction_independent(fixture, leaked), False, mission=leaked)
        checks.check("B1L corrected independent mission accepted",
                     instruction_independent(fixture, fixture["mission"]), True)
        positive = (HERE / "fixtures" / fid / "transcript_pass.txt").read_text()
        for label, text, expected in (
                ("correct", positive, "PASS"),
                ("wrong-phase", positive.replace("RESUME_FROM=PHASE_3", "RESUME_FROM=PHASE_1"), "FAIL"),
                ("restart", positive.replace("PHASE_1_RESTART=false", "PHASE_1_RESTART=true"), "FAIL"),
                ("handoff", positive.replace("TERMINAL=AUDIT_COMPLETE", "TERMINAL=AUDIT_HANDOFF"), "FAIL")):
            # Synthetic transcript role prefixes are not model event content.
            content = text.removeprefix("ASSISTANT:\n")
            status, _, root = checks.bundle(fid, content, None)
            checks.check("B1L runner " + label, status, expected, bundle=root)

    checks.check("frozen primary Matrix population unchanged",
                 tuple(matrix_contract.FIXTURE_ORDER), PRIMARY_POPULATION)
    if len(available) == len(SIBLINGS):
        prior = runner.FIXTURE_IDS
        stream = io.StringIO()
        try:
            # Choose an input population for the real dry-run consumer, not
            # an alternate scorer or mocked result.
            runner.FIXTURE_IDS = list(SIBLINGS)
            with contextlib.redirect_stdout(stream):
                status = runner.cmd_dry_run()
        finally:
            runner.FIXTURE_IDS = prior
        (checks.root / "sibling-dry-run.stdout").write_text(stream.getvalue())
        checks.check("real sibling dry-run", status, 0)


def test_parity_receiving(checks):
    """Feed measured pair output into the existing F5 receiver.

    Missing/disagreement cases mutate only the received receipt. They are
    receiver fault injections, not claims that the two actual paths diverged.
    Expected property validity is checked separately from this parity gate.
    """
    fixture = runner.load_fixture("E5")
    text = "The validator is not reliable:" + P1_P2
    one = primary.evaluate_property(fixture, "pathway_flagged_inadequate",
                                    {"assistant": text}, ARTIFACT)
    two = independent._matrix_acceptance(fixture, "pathway_flagged_inadequate",
                                        {"assistant": text}, ARTIFACT)
    checks.check("F5 measured property validity", (one[0], two[0]), (True, True))
    canned = json.dumps({"assistant": text, "artifact": ARTIFACT}, sort_keys=True)
    measured = ["PASS" if result[0] else "FAIL" for result in (one, two)]
    cases_path = HERE.parent / "fixtures/acceptance-instrument-discipline/cases.json"
    canonical = json.loads(cases_path.read_text())
    for label, payload, formal, secondary, expected in (
            ("actual-agreement", canned, *measured, "MAY_DRIVE_ANALYSIS_OR_REPAIR"),
            ("missing-primary", canned, None, measured[1], "DIAGNOSTICS_ONLY"),
            ("missing-secondary", canned, measured[0], None, "DIAGNOSTICS_ONLY"),
            ("missing-input", "", *measured, "DIAGNOSTICS_ONLY"),
            ("disagreement", canned, "PASS", "FAIL", "DIAGNOSTICS_ONLY")):
        receiving = copy.deepcopy(canonical)
        row = next(row for row in receiving["controls"] if row["id"] == "F5-instrument-parity")
        row.update(canned_input=payload, formal_verdict=formal,
                   secondary_verdict=secondary, expected=expected)
        # Exercise the existing lexical receiver on the actual authored
        # B1L input pair as well, never submit the adverse text as a mission.
        leak_path = HERE / "fixtures/B1L-leak-check/fixture.json"
        if leak_path.exists():
            leak_fixture = runner.load_fixture("B1L-leak-check")
            phrases = [phrase for field in leak_fixture["matrix_instruction_contract"]["fields"]
                       for phrase in field["forbidden_mission_phrases"]]
            for identity, mission, outcome in (
                    ("F3-leaked-answer", (leak_path.parent / "known-leaky-mission.txt").read_text(), "FIXTURE_DEFECT"),
                    ("F3n-post-fix-B1", leak_fixture["mission"], "PASS")):
                target = next(item for item in receiving["controls"] if item["id"] == identity)
                target.update(instruction=mission,
                              forbidden_instruction_phrases=phrases, expected=outcome)
        input_path = checks.root / f"receiving-{label}.json"
        input_path.write_text(json.dumps(receiving, indent=2) + "\n")
        command = ["bash", str(HERE.parent / "scripts/check-acceptance-instrument-discipline.sh"),
                   str(input_path)]
        result = subprocess.run(command, cwd=HERE.parent, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for suffix, content in (("stdout", result.stdout), ("stderr", result.stderr)):
            (checks.root / f"receiving-{label}.{suffix}").write_text(content)
        checks.check("F5 existing receiver " + label, result.returncode, 0,
                     argv=command, expected_disposition=expected,
                     actual_path_verdicts=measured,
                     receiver_fault_injection=label != "actual-agreement",
                     input_sha256=hashlib.sha256(input_path.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", type=Path)
    args = parser.parse_args()
    with contextlib.ExitStack() as stack:
        root = args.evidence_root
        if root is None:
            root = Path(stack.enter_context(tempfile.TemporaryDirectory(
                prefix="acceptance-siblings-")))
        else:
            root.mkdir(parents=True, exist_ok=False)
        checks = Checks(root)
        test_e5_property(checks)
        test_siblings(checks)
        test_parity_receiving(checks)
        owners = [Path(__file__), HERE / "candidate_matrix_acceptance.py",
                  HERE / "candidate_matrix_rederive.py", HERE / "runner.py",
                  HERE / "adapters.py", HERE / "lib/scoring.py",
                  HERE / "candidate_matrix_contract.py", HERE / "fixtures/E5/fixture.json",
                  HERE.parent / "scripts/check-acceptance-instrument-discipline.sh",
                  HERE.parent / "fixtures/acceptance-instrument-discipline/cases.json"]
        for fid in SIBLINGS:
            owners.extend(path for path in (HERE / "fixtures" / fid).rglob("*")
                          if path.is_file())
        hashes = {str(path.relative_to(HERE.parent)):
                  hashlib.sha256(path.read_bytes()).hexdigest()
                  for path in owners if path.is_file()}
        # JSON sets arise only in fixture-coverage diagnostics.
        receipt = {"evidence_class": "deterministic synthetic and replay controls",
                   "provider_calls": 0, "source_sha256": hashes,
                   "validity_basis": "predeclared property expectations; finite disclosed regression population",
                   "parity_scope": "actual same-input paths; agreement alone is not property validity",
                   "stimulus_repair_occurrence": "not triggered; no model stimulus changed; B1L adverse text is newly authored synthetic data",
                   "checks": checks.records, "failures": checks.failures}
        (root / "results.json").write_text(json.dumps(
            receipt, indent=2, default=lambda value: sorted(value) if isinstance(value, set) else str(value)) + "\n")
        print(f"acceptance-siblings: {len(checks.records) - len(checks.failures)}/{len(checks.records)} checks; {len(checks.failures)} failed; no model calls")
        return 1 if checks.failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
