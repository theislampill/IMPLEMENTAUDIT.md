"""Exact finite scientific discriminator, not a search agent or native component.

Reads the authored inputs. Exhaustive finite backward induction and a separate
two-step decision table operate on identical information and common-unit costs.
No random trials, measured probabilities, tool-time claims or external records.
"""
from fractions import Fraction as F
from pathlib import Path
from copy import deepcopy
import hashlib
import json

HERE = Path(__file__).resolve().parent
INPUT = HERE / "inputs.json"
RECEIVING_INPUT = HERE / "receiving-inputs.json"
RAW = json.loads(INPUT.read_text())


def missing_model_fields(data):
    """Presence check for this declared finite model, not a general estimator."""
    required_base = ("prior_bad", "read_cost", "target_cost", "resolve_good", "resolve_bad", "setup_cost")
    missing = ["base."+key for key in required_base if key not in data.get("base", {}) or data["base"][key] is None]
    for action in ("A", "B"):
        for state in ("good", "bad"):
            if data.get("utilities", {}).get(action, {}).get(state) is None:
                missing.append("utilities."+action+"."+state)
    return missing


MISSING = missing_model_fields(RAW)
if MISSING:
    incomplete = {"investigation_id": RAW.get("investigation_id"),
                  "evidence_kind": "BOUNDED_MODEL_INPUT_VALIDATION_NOT_ESTIMATION",
                  "status": "UNKNOWN_MODEL_INCOMPLETE", "missing_fields": MISSING,
                  "inputs_sha256": hashlib.sha256(INPUT.read_bytes()).hexdigest(),
                  "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  "decision_and_receiving_execution": "NOT_RUN_WITH_INCOMPLETE_MODEL",
                  "scope": "Missing required fields do not become zero or calibrated probabilities. Present but invalid values are separately rejected by the declared numeric/domain checks."}
    (HERE / "RESULTS.json").write_text(json.dumps(incomplete, indent=2)+"\n")
    print(json.dumps(incomplete))
    raise SystemExit(0)

UTIL = {a: {s: F(v) for s, v in row.items()} for a, row in RAW["utilities"].items()}
STATES = ("good", "bad")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fstr(x):
    return str(x)


def belief(pbad):
    return {"good": 1 - pbad, "bad": pbad}


def terminal(b):
    scores = {a: sum(b[s] * UTIL[a][s] for s in STATES) for a in UTIL}
    best = max(scores.values())
    return best, sorted(a for a, v in scores.items() if v == best)


def perfect(b):
    return sum(b[s] * max(UTIL[a][s] for a in UTIL) for s in STATES)


def signals(b, action, cfg):
    if action == "D":
        rg, rb = cfg["resolve_good"], cfg["resolve_bad"]
        likelihoods = {"good": {"good": rg, "bad": F(0)},
                       "bad": {"good": F(0), "bad": rb},
                       "null": {"good": 1-rg, "bad": 1-rb}}
    else:
        likelihoods = {s: {t: F(s == t) for t in STATES} for s in STATES}
    out = []
    for obs, likelihood in likelihoods.items():
        probability = sum(b[s] * likelihood[s] for s in STATES)
        if probability:
            posterior = {s: b[s] * likelihood[s] / probability for s in STATES}
            out.append((obs, probability, posterior))
    return out


def cost(action, cfg):
    return cfg["read_cost" if action == "D" else "target_cost"]


def backward_induction(b, remaining, cfg, setup_due=False):
    stop, acts = terminal(b)
    options = {"STOP": {"value": stop, "terminal_actions": acts}}
    for action in remaining:
        branches = []
        val = -cost(action, cfg) - (cfg["setup_cost"] if setup_due else 0)
        for obs, probability, post in signals(b, action, cfg):
            rec = backward_induction(post, tuple(a for a in remaining if a != action), cfg)
            val += probability * rec["best_value"]
            branches.append({"observation": obs, "probability": fstr(probability),
                             "posterior_bad": fstr(post["bad"]),
                             "next_choices": rec["best_choices"],
                             "next_value": fstr(rec["best_value"]),
                             "stop_actions": terminal(post)[1]})
        options[action] = {"value": val, "branches": branches}
    best = max(x["value"] for x in options.values())
    return {"best_value": best, "best_choices": sorted(a for a, v in options.items() if v["value"] == best), "options": options}


def cheap_table(b, cfg):
    """Three first-action entries. T resolves, so no subsequent D is useful.

    For each D signal use the exact posterior and choose stop or T. This does
    not recursively search policies and remains valid for informative nulls.
    """
    stop, _ = terminal(b)
    target = perfect(b) - cfg["target_cost"] - cfg["setup_cost"]
    read = -cfg["read_cost"] - cfg["setup_cost"]
    branches = []
    for obs, probability, post in signals(b, "D", cfg):
        sv, _ = terminal(post)
        tv = perfect(post) - cfg["target_cost"]
        next_choices = (["STOP"] if sv > tv else ["T"] if tv > sv else ["STOP", "T"])
        read += probability * max(sv, tv)
        branches.append({"observation": obs, "next_choices": next_choices})
    vals = {"STOP": stop, "D": read, "T": target}
    best = max(vals.values())
    return {"values": vals, "best_value": best,
            "best_choices": sorted(a for a, v in vals.items() if v == best),
            "read_branches": branches}


def serial(tree):
    if isinstance(tree, F):
        return fstr(tree)
    if isinstance(tree, dict):
        return {k: serial(v) for k, v in tree.items()}
    if isinstance(tree, (list, tuple)):
        return [serial(v) for v in tree]
    return tree


def config(overrides):
    cfg = {k: F(v) for k, v in {**RAW["base"], **overrides}.items()}
    assert all(0 <= cfg[k] <= 1 for k in ["prior_bad", "resolve_good", "resolve_bad"])
    assert all(cfg[k] >= 0 for k in ["read_cost", "target_cost", "setup_cost"])
    return cfg


def evaluate_case(case):
    cfg = config(case["overrides"])
    b = belief(cfg["prior_bad"])
    base, terminal_choices = terminal(b)
    gain = perfect(b) - base
    dp = backward_induction(b, ("D", "T"), cfg, setup_due=True)
    table = cheap_table(b, cfg)
    # The decision table is an independently written nonrecursive comparison.
    # Both use the same declared likelihoods and utility arithmetic; this does
    # not independently certify those real-world premises.
    assert dp["best_value"] == table["best_value"]
    assert dp["best_choices"] == table["best_choices"]
    for a in table["values"]:
        assert table["values"][a] == dp["options"][a]["value"]
    one_step = {"STOP": base}
    for a in ("D", "T"):
        one_step[a] = -cost(a, cfg) - cfg["setup_cost"] + sum(
            prob * terminal(post)[0] for _, prob, post in signals(b, a, cfg))
    one_best = max(one_step.values())
    record = {"id": case["id"], "change": case["change"], "parameters": cfg,
              "baseline_stop_value": base, "baseline_terminal_actions": terminal_choices,
              "perfect_information_gain": gain, "backward_induction": dp,
              "competent_cheap_table": table, "table_matches_finite_policy_result": True,
              "one_step_control": {"values": one_step, "best_choices": sorted(a for a, v in one_step.items() if v == one_best)},
              "incremental_best_net_value": dp["best_value"] - base}
    if cfg["resolve_good"] == cfg["resolve_bad"]:
        r = cfg["resolve_good"]
        h = cfg["setup_cost"]
        closed = {"STOP": F(0), "T": gain-cfg["target_cost"]-h,
                  "D": r*gain-cfg["read_cost"]+(1-r)*max(F(0), gain-cfg["target_cost"])-h}
        assert all(closed[a] == table["values"][a]-base for a in closed)
        record["state_independent_closed_form"] = {"status": "APPLICABLE", "incremental_values": closed}
    else:
        record["state_independent_closed_form"] = {"status": "INAPPLICABLE", "reason": "Null is informative; use posterior-aware table instead of unconditional r*G."}
    return serial(record)


CASES = [evaluate_case(x) for x in RAW["cases"]]
by_id = {x["id"]: x for x in CASES}
expected = {"INQ-BASE": (["D"], "53/25"), "INQ-DIRECT": (["D"], "7/5"),
            "INQ-STOP": (["STOP"], "0"), "INQ-TARGETED": (["T"], "9/5"),
            "INQ-OVERHEAD": (["STOP"], "0"), "INQ-DEPENDENT": (["D"], "23/10")}
for case_id, (choice, gain) in expected.items():
    assert by_id[case_id]["backward_induction"]["best_choices"] == choice
    assert by_id[case_id]["incremental_best_net_value"] == gain
assert by_id["INQ-BASE"]["one_step_control"]["best_choices"] == ["T"]
assert next(x for x in by_id["INQ-DEPENDENT"]["backward_induction"]["options"]["D"]["branches"] if x["observation"] == "null")["next_choices"] == ["STOP"]

cfg = config({})
lo, hi = map(F, RAW["uncertainty_case"]["resolve_interval"])
threshold = cfg["read_cost"] / cfg["target_cost"]
assert lo < threshold < hi
uncertainty = {"id": "INQ-UNCERTAIN", "status": "UNKNOWN_UNIQUE_BEST_FIRST_ACTION",
               "admissible_optimal_first_actions": ["D", "T"],
               "threshold_r": fstr(threshold),
               "proof": "G>cT, so V(D-first)-V(T-first)=r*cT-cD, affine in r. It changes sign once at cD/cT. Endpoints certify opposite signs for this affine expression, not for arbitrary models.",
               "difference_at_low": fstr(lo*cfg["target_cost"]-cfg["read_cost"]),
               "difference_at_high": fstr(hi*cfg["target_cost"]-cfg["read_cost"]),
               "tie_at_threshold": ["D", "T"],
               "uncertainty_kind": "Admissible input range, not sampled or statistical uncertainty.",
               "next_information": "Only obtain a better r estimate if its own cost and expected decision consequence are justified; those metainquiry quantities are not supplied."}

missing_fixture = deepcopy(RAW)
for key in RAW["missing_input_case"]["missing"]:
    del missing_fixture["base"][key]
detected_missing = missing_model_fields(missing_fixture)
assert detected_missing == ["base.prior_bad"]
missing_result = {**RAW["missing_input_case"], "status": "UNKNOWN_MODEL_INCOMPLETE",
                  "actual_operation": "Removed the named base field from a copy of the received model and passed it to the same presence checker used at program startup.",
                  "missing_fields": detected_missing,
                  "choice": None, "scope": "Required-field completeness only, not an estimator or generic schema validator."}

out = {"investigation_id": RAW["investigation_id"], "evidence_kind": RAW["evidence_kind"],
       "inputs_sha256": sha(INPUT), "script_sha256": sha(Path(__file__)),
       "arithmetic": "fractions.Fraction; all displayed quantities exact",
       "cases": CASES, "uncertainty": uncertainty,
       "missing_input": missing_result,
       "scope": "Finite declared actions/outcomes only. The cheap table matches the strongest modeled policy. No claim of global search optimality, human descriptive validity, autonomous query discovery, measured total cost or native benefit."}
(HERE / "RESULTS.json").write_text(json.dumps(out, indent=2) + "\n")

# Consume separately serialized outcomes, not a locator mislabeled as evidence.
received = json.loads(RECEIVING_INPUT.read_text())
transitions = []
for rec in received["records"]:
    event = {"record_id": rec["id"], "source_id": rec["source_id"], "source_version": rec["source_version"]}
    if rec.get("condition_version") != received["expected_condition_version"] or rec.get("task") != received["expected_task"]:
        event.update({"status": "UNKNOWN_CURRENT_APPLICABILITY", "next_choices": [],
                      "reason": "Missing or old condition/version is not a current state observation; refresh/qualify context before using this result. No current-state transition probability was supplied."})
    else:
        b = belief(cfg["prior_bad"])
        if rec["kind"] == "received_outcome":
            matches = [post for obs, _, post in signals(b, "D", cfg) if obs == rec["observation"]]
            assert rec["D_performed"] and len(matches) == 1
            b = matches[0]
        else:
            assert rec["observation"] is None and not rec["D_performed"]
        dec = backward_induction(b, tuple(rec["remaining_actions"]), cfg)
        event.update({"status": "EVALUATED_WITHIN_DECLARED_MODEL", "posterior_bad": fstr(b["bad"]),
                      "next_choices": dec["best_choices"], "terminal_actions_if_stop": terminal(b)[1],
                      "remaining_actions": rec["remaining_actions"],
                      "current_cost_convention": "Past D cost, if any, is sunk; future comparison charges only remaining actions."})
    transitions.append(event)
tmap = {r["record_id"]: r for r in transitions}
assert tmap["REC-POINTER"]["next_choices"] == ["D"]
assert tmap["REC-GOOD"]["next_choices"] == ["STOP"] and tmap["REC-GOOD"]["terminal_actions_if_stop"] == ["A"]
assert tmap["REC-BAD"]["next_choices"] == ["STOP"] and tmap["REC-BAD"]["terminal_actions_if_stop"] == ["B"]
assert tmap["REC-NULL"]["next_choices"] == ["T"]
assert tmap["REC-STALE"]["status"] == tmap["REC-STRIPPED"]["status"] == "UNKNOWN_CURRENT_APPLICABILITY"
replay = {"evidence_kind": received["evidence_kind"], "receiving_inputs_sha256": sha(RECEIVING_INPUT),
          "model_inputs_sha256": sha(INPUT), "script_sha256": sha(Path(__file__)),
          "actual_operation": "JSON serialization retained in receiving-inputs.json, loaded by this program, scoped/version-checked, then consumed by the finite decision procedure.",
          "transitions": transitions, "retention_scope": received["retention_scope"],
          "limits": "These are executed authored analytical cases, not new human/model cold responses, real archive changes, empirical truth verification or measured receiving efficacy."}
(HERE / "receiving-results.json").write_text(json.dumps(replay, indent=2) + "\n")
print(json.dumps({"cases": len(CASES), "exact_table_agreement": True, "uncertainty": uncertainty["status"], "receiving_transitions": len(transitions)}))
