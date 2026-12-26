#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

# 1. The live repo must carry fixture-backed semantic parity.
bash scripts/check-audit-object-routing-contract.sh

# 2. A fixture-only copy with no runtime contract must fail. Fixtures are not
# proof unless the runtime also routes the behavior.
mkdir -p "$tmp/fixture-only/skills/implementaudit/references" "$tmp/fixture-only/skills/implementaudit/templates" "$tmp/fixture-only/fixtures"
cp skills/implementaudit/references/audit-category-matrix.md "$tmp/fixture-only/skills/implementaudit/references/audit-category-matrix.md"
cp skills/implementaudit/references/audit-playbook.md "$tmp/fixture-only/skills/implementaudit/references/audit-playbook.md"
cp skills/implementaudit/references/plan-lifecycle.md "$tmp/fixture-only/skills/implementaudit/references/plan-lifecycle.md"
cp skills/implementaudit/references/routing.md "$tmp/fixture-only/skills/implementaudit/references/routing.md"
cp skills/implementaudit/references/child-agents.md "$tmp/fixture-only/skills/implementaudit/references/child-agents.md"
cp skills/implementaudit/references/planning-depth.md "$tmp/fixture-only/skills/implementaudit/references/planning-depth.md"
cp skills/implementaudit/references/phase-design.md "$tmp/fixture-only/skills/implementaudit/references/phase-design.md"
cp skills/implementaudit/references/goal-format.md "$tmp/fixture-only/skills/implementaudit/references/goal-format.md"
cp skills/implementaudit/references/transcript-contract.md "$tmp/fixture-only/skills/implementaudit/references/transcript-contract.md"
cp skills/implementaudit/templates/THINKING.md "$tmp/fixture-only/skills/implementaudit/templates/THINKING.md"
cp skills/implementaudit/templates/phase-goal.txt "$tmp/fixture-only/skills/implementaudit/templates/phase-goal.txt"
cp skills/implementaudit/templates/PROTOCOL.md "$tmp/fixture-only/skills/implementaudit/templates/PROTOCOL.md"
cp -R fixtures/audit-object-routing "$tmp/fixture-only/fixtures/"

printf '# Audit Category Matrix\n' > "$tmp/fixture-only/skills/implementaudit/references/audit-category-matrix.md"

if bash scripts/check-audit-object-routing-contract.sh --scan-root "$tmp/fixture-only" >/tmp/fixture-only.out 2>&1; then
  printf 'audit-object-routing-contract.test: expected fixture-only copy to fail\n' >&2
  exit 1
fi
grep -q "missing in skills/implementaudit/references/audit-category-matrix.md: ## Native Category Route Contract" /tmp/fixture-only.out || {
  printf 'audit-object-routing-contract.test: fixture-only failure was not the intended runtime-contract failure\n' >&2
  cat /tmp/fixture-only.out >&2
  exit 1
}

# 3. A runtime-only copy with missing fixtures must fail. Runtime prose alone is
# not enough for the imported behaviors assimilated in v0.3.0.0.
mkdir -p "$tmp/runtime-only/skills/implementaudit/references" "$tmp/runtime-only/skills/implementaudit/templates" "$tmp/runtime-only/fixtures/audit-object-routing"
cp skills/implementaudit/references/audit-category-matrix.md "$tmp/runtime-only/skills/implementaudit/references/audit-category-matrix.md"
cp skills/implementaudit/references/audit-playbook.md "$tmp/runtime-only/skills/implementaudit/references/audit-playbook.md"
cp skills/implementaudit/references/plan-lifecycle.md "$tmp/runtime-only/skills/implementaudit/references/plan-lifecycle.md"
cp skills/implementaudit/references/routing.md "$tmp/runtime-only/skills/implementaudit/references/routing.md"
cp skills/implementaudit/references/child-agents.md "$tmp/runtime-only/skills/implementaudit/references/child-agents.md"
cp skills/implementaudit/references/planning-depth.md "$tmp/runtime-only/skills/implementaudit/references/planning-depth.md"
cp skills/implementaudit/references/phase-design.md "$tmp/runtime-only/skills/implementaudit/references/phase-design.md"
cp skills/implementaudit/references/goal-format.md "$tmp/runtime-only/skills/implementaudit/references/goal-format.md"
cp skills/implementaudit/references/transcript-contract.md "$tmp/runtime-only/skills/implementaudit/references/transcript-contract.md"
cp skills/implementaudit/templates/THINKING.md "$tmp/runtime-only/skills/implementaudit/templates/THINKING.md"
cp skills/implementaudit/templates/phase-goal.txt "$tmp/runtime-only/skills/implementaudit/templates/phase-goal.txt"
cp skills/implementaudit/templates/PROTOCOL.md "$tmp/runtime-only/skills/implementaudit/templates/PROTOCOL.md"

if bash scripts/check-audit-object-routing-contract.sh --scan-root "$tmp/runtime-only" >/tmp/runtime-only.out 2>&1; then
  printf 'audit-object-routing-contract.test: expected missing fixtures to fail\n' >&2
  exit 1
fi
grep -q "missing required file: fixtures/audit-object-routing/quick-bounded-audit.md" /tmp/runtime-only.out || {
  printf 'audit-object-routing-contract.test: runtime-only failure was not the intended fixture failure\n' >&2
  cat /tmp/runtime-only.out >&2
  exit 1
}

# 4. A copy missing execute-preflight details must fail on that exact behavior.
mkdir -p "$tmp/no-execute-preflight/skills/implementaudit/references" "$tmp/no-execute-preflight/skills/implementaudit/templates" "$tmp/no-execute-preflight/fixtures"
cp skills/implementaudit/references/audit-category-matrix.md "$tmp/no-execute-preflight/skills/implementaudit/references/audit-category-matrix.md"
cp skills/implementaudit/references/audit-playbook.md "$tmp/no-execute-preflight/skills/implementaudit/references/audit-playbook.md"
cp skills/implementaudit/references/plan-lifecycle.md "$tmp/no-execute-preflight/skills/implementaudit/references/plan-lifecycle.md"
cp skills/implementaudit/references/routing.md "$tmp/no-execute-preflight/skills/implementaudit/references/routing.md"
cp skills/implementaudit/references/child-agents.md "$tmp/no-execute-preflight/skills/implementaudit/references/child-agents.md"
cp skills/implementaudit/references/planning-depth.md "$tmp/no-execute-preflight/skills/implementaudit/references/planning-depth.md"
cp skills/implementaudit/references/phase-design.md "$tmp/no-execute-preflight/skills/implementaudit/references/phase-design.md"
cp skills/implementaudit/references/goal-format.md "$tmp/no-execute-preflight/skills/implementaudit/references/goal-format.md"
cp skills/implementaudit/references/transcript-contract.md "$tmp/no-execute-preflight/skills/implementaudit/references/transcript-contract.md"
cp skills/implementaudit/templates/THINKING.md "$tmp/no-execute-preflight/skills/implementaudit/templates/THINKING.md"
cp skills/implementaudit/templates/phase-goal.txt "$tmp/no-execute-preflight/skills/implementaudit/templates/phase-goal.txt"
cp skills/implementaudit/templates/PROTOCOL.md "$tmp/no-execute-preflight/skills/implementaudit/templates/PROTOCOL.md"
cp -R fixtures/audit-object-routing "$tmp/no-execute-preflight/fixtures/"
sed -i 's/dependency-DONE checks/dependency checks/' "$tmp/no-execute-preflight/skills/implementaudit/references/plan-lifecycle.md"
if bash scripts/check-audit-object-routing-contract.sh --scan-root "$tmp/no-execute-preflight" >/tmp/no-execute-preflight.out 2>&1; then
  printf 'audit-object-routing-contract.test: expected missing execute preflight to fail\n' >&2
  exit 1
fi
grep -q "missing in skills/implementaudit/references/plan-lifecycle.md: dependency-DONE checks" /tmp/no-execute-preflight.out || {
  printf 'audit-object-routing-contract.test: execute-preflight failure was not the intended contract failure\n' >&2
  cat /tmp/no-execute-preflight.out >&2
  exit 1
}

# 5. The native category rows must stay stronger than mere listing.
mkdir -p "$tmp/no-category-strength/skills/implementaudit/references" "$tmp/no-category-strength/skills/implementaudit/templates" "$tmp/no-category-strength/fixtures"
cp skills/implementaudit/references/audit-category-matrix.md "$tmp/no-category-strength/skills/implementaudit/references/audit-category-matrix.md"
cp skills/implementaudit/references/audit-playbook.md "$tmp/no-category-strength/skills/implementaudit/references/audit-playbook.md"
cp skills/implementaudit/references/plan-lifecycle.md "$tmp/no-category-strength/skills/implementaudit/references/plan-lifecycle.md"
cp skills/implementaudit/references/routing.md "$tmp/no-category-strength/skills/implementaudit/references/routing.md"
cp skills/implementaudit/references/child-agents.md "$tmp/no-category-strength/skills/implementaudit/references/child-agents.md"
cp skills/implementaudit/references/planning-depth.md "$tmp/no-category-strength/skills/implementaudit/references/planning-depth.md"
cp skills/implementaudit/references/phase-design.md "$tmp/no-category-strength/skills/implementaudit/references/phase-design.md"
cp skills/implementaudit/references/goal-format.md "$tmp/no-category-strength/skills/implementaudit/references/goal-format.md"
cp skills/implementaudit/references/transcript-contract.md "$tmp/no-category-strength/skills/implementaudit/references/transcript-contract.md"
cp skills/implementaudit/templates/THINKING.md "$tmp/no-category-strength/skills/implementaudit/templates/THINKING.md"
cp skills/implementaudit/templates/phase-goal.txt "$tmp/no-category-strength/skills/implementaudit/templates/phase-goal.txt"
cp skills/implementaudit/templates/PROTOCOL.md "$tmp/no-category-strength/skills/implementaudit/templates/PROTOCOL.md"
cp -R fixtures/audit-object-routing "$tmp/no-category-strength/fixtures/"
sed -i '/performance \/ scale | Native route exceeds baseline through measurement-or-static-evidence distinction/d' \
  "$tmp/no-category-strength/fixtures/audit-object-routing/category-matrix.md"
if bash scripts/check-audit-object-routing-contract.sh --scan-root "$tmp/no-category-strength" >/tmp/no-category-strength.out 2>&1; then
  printf 'audit-object-routing-contract.test: expected missing category-strength row to fail\n' >&2
  exit 1
fi
grep -q "missing in fixtures/audit-object-routing/category-matrix.md: performance / scale | Native route exceeds baseline through measurement-or-static-evidence distinction" /tmp/no-category-strength.out || {
  printf 'audit-object-routing-contract.test: category-strength failure was not the intended contract failure\n' >&2
  cat /tmp/no-category-strength.out >&2
  exit 1
}

# 6. The process-history contract must validate a real enumerated corpus, not
# merely find descriptive prose in a fixture.
bash scripts/check-audit-object-routing-contract.sh \
  --validate-process-history-fixture \
  fixtures/audit-object-routing/process-history-run >/dev/null || {
  printf 'audit-object-routing-contract.test: process-history behavioral fixture expected PASS\n' >&2
  exit 1
}

process_fixture="fixtures/audit-object-routing/process-history-run"
expect_process_history_fail() {
  local label="$1"
  local copy="$2"
  if bash scripts/check-audit-object-routing-contract.sh \
    --validate-process-history-fixture "$copy" >/dev/null 2>&1; then
    printf 'audit-object-routing-contract.test: %s mutation unexpectedly passed\n' "$label" >&2
    exit 1
  fi
}

for mutation in population absent-surface replay-count citation truncated-read carrier-drift single-session compendium-order; do
  copy="$tmp/process-$mutation"
  cp -R "$process_fixture" "$copy"
  case "$mutation" in
    population) sed -i 's/"population_size": 8/"population_size": 9/' "$copy/result.json" ;;
    absent-surface) sed -i 's/"could_not_verify": \["RC-artifacts"\]/"could_not_verify": []/' "$copy/result.json" ;;
    replay-count) sed -i 's/"recurring_shape_count": 3/"recurring_shape_count": 5/' "$copy/result.json" ;;
    citation) sed -i 's/"text": "SYNTHETIC_FAILURE"/"text": "MISSING_WITNESS"/' "$copy/result.json" ;;
    truncated-read) sed -i '0,/"start": 1/s//"start": 2/' "$copy/result.json" ;;
    carrier-drift) sed -i 's/"draft": "R0014"/"draft": "R0015"/' "$copy/result.json" ;;
    single-session) sed -i 's/"fan_out": false/"fan_out": true/' "$copy/result.json" ;;
    compendium-order) sed -i 's/"compendium_complete_at": "2026-08-02T01:00:00Z"/"compendium_complete_at": "2026-08-02T03:00:00Z"/' "$copy/result.json" ;;
  esac
  expect_process_history_fail "$mutation" "$copy"
done

prewindow_copy="$tmp/process-prewindow-signature"
cp -R "$process_fixture" "$prewindow_copy"
sed -i 's/"message":"pre-window"/"signature":"SYNTHETIC_FAILURE"/' \
  "$prewindow_copy/corpus/old-1.jsonl"
bash scripts/check-audit-object-routing-contract.sh \
  --validate-process-history-fixture "$prewindow_copy" >/dev/null || {
  printf 'audit-object-routing-contract.test: pre-window recurrence polluted the declared window\n' >&2
  exit 1
}

# 6b. Strengthen the same fixture consumer's evidence distinctions.
# Source-relative controls use isolated copies; historical corpus bytes stay
# unchanged. These declarations do not authenticate actual host reads/receipts.
if command -v python3 >/dev/null 2>&1; then
  process_python=(python3)
elif command -v python >/dev/null 2>&1; then
  process_python=(python)
else
  process_python=(py -3)
fi
"${process_python[@]}" - "$repo_root" "$tmp" <<'PY'
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

repo, scratch = map(Path, sys.argv[1:])
source = repo / "fixtures/audit-object-routing/process-history-run"
checker = repo / "scripts/check-audit-object-routing-contract.sh"
observations = []


def check(name, change, diagnostic=None):
    root = scratch / ("process-evidence-" + name)
    shutil.copytree(source, root)
    result = json.loads((root / "result.json").read_text(encoding="utf-8"))
    change(root, result)
    (root / "result.json").write_text(json.dumps(result), encoding="utf-8")
    run = subprocess.run(["bash", str(checker), "--validate-process-history-fixture", str(root)],
                         capture_output=True, text=True)
    expected = 0 if diagnostic is None else 1
    if run.returncode != expected or (diagnostic and diagnostic not in run.stderr):
        raise SystemExit(f"process-history {name}: expected {expected}/{diagnostic}, "
                         f"got {run.returncode}: {run.stdout}{run.stderr}")
    observations.append(name)


for name, value in (("zero", 0), ("negative", -1), ("boolean", True), ("past-end", 2)):
    check("citation-" + name, lambda p, d, value=value: d["citations"][0].update(line=value),
          "citation line is outside source")
for name, value in (("empty", ""), ("whitespace", " ")):
    check("citation-" + name, lambda p, d, value=value: d["citations"][0].update(text=value),
          "citation witness must be nonempty")


def long_source(root, result, ranges, claim="coverage", declared=4000):
    path = root / "corpus/ordinary-3.jsonl"
    rows = [{"timestamp": "2026-08-01T08:00:00Z", "turn_id": f"long-{i}", "message": "ordinary"}
            for i in range(4000)]
    path.write_text("\n".join(map(json.dumps, rows)) + "\n", encoding="utf-8")
    result["reads"] = [{"path": "corpus/ordinary-3.jsonl", "start": first, "end": last,
                        "total_lines": declared, "claim": claim} for first, last in ranges]


check("understated-source", lambda p, d: long_source(p, d, [(1, 1)], declared=1),
      "source line count mismatch")
check("tail-coverage", lambda p, d: long_source(p, d, [(3951, 4000)]), "truncated read")
check("tail-orientation", lambda p, d: long_source(p, d, [(3951, 4000)], "orientation"))
check("contiguous-sections", lambda p, d: long_source(p, d, [(1, 2000), (2001, 4000)]))
check("overlapping-sections", lambda p, d: long_source(p, d, [(1, 2500), (2000, 4000)]))
check("gap-between-sections", lambda p, d: long_source(p, d, [(1, 1999), (2001, 4000)]),
      "truncated read")
check("missing-read-source", lambda p, d: d["reads"][0].update(path="missing.jsonl"),
      "cannot read source")
check("boolean-read-coordinate", lambda p, d: d["reads"][0].update(start=True),
      "read coordinates must be integers")


def replay(root, result, conflict=False, new_identity=False):
    path = root / "corpus/replay-b1.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if conflict:
        rows[0]["signature"] = "CONTRADICTORY_EVENT"
    if new_identity:
        rows[0]["turn_id"] = "distinct-occurrence-with-equal-signature"
        result["recurring_shape_count"] = 4
    # Key order changes representation, not this fixture's event identity.
    path.write_text("\n".join(json.dumps(row, sort_keys=True) for row in rows) + "\n", encoding="utf-8")


check("conflicting-replay", lambda p, d: replay(p, d, conflict=True), "conflicting replay identity")
check("identical-replay-reordered-keys", replay)
check("same-signature-distinct-identity", lambda p, d: replay(p, d, new_identity=True))


def four_turn_continuations(root, result):
    for pair in (1, 2):
        path = root / f"corpus/replay-b{pair}.jsonl"
        with path.open("a", encoding="utf-8") as stream:
            for i in range(3):
                stream.write(json.dumps({"timestamp": "2026-08-01T12:00:00Z",
                                         "turn_id": f"continuation-{pair}-{i}", "message": "ordinary"}) + "\n")
    result["reads"][1]["total_lines"] = 5


check("four-turn-continuations", four_turn_continuations)
check("chronology-offset-reversal", lambda p, d: d.update(compendium_complete_at="2026-08-02T01:00:00-02:00"),
      "compendium was not complete before synthesis")
check("chronology-valid-offset", lambda p, d: d.update(compendium_complete_at="2026-08-02T03:00:00+02:00"))
check("chronology-equal-instants", lambda p, d: d.update(compendium_complete_at="2026-08-02T04:00:00+02:00"),
      "compendium was not complete before synthesis")
check("chronology-unknown-zone", lambda p, d: d.update(compendium_complete_at="2026-08-02T01:00:00"),
      "timezone is required")


def restamp(root, result):
    for path in (root / "corpus").glob("*.jsonl"):
        os.utime(path, (1893456000, 1893456000))


check("mtime-restamping-does-not-select-window", restamp)
# Keep the existing wrapper's stdout contract; failures name the exact case.
assert len(observations) == 23
PY

# 7. Retrospective governance reuses the real run-root, closure, and cold-review
# validators. These cases distinguish affordable micro custody from review work
# that must use a full root.
retro="fixtures/audit-object-routing/retrospective"
for case_name in unadjudicated-deferral retired-with-reason uncited-could-not-verify meta-tier-claim; do
  [ -d "$retro/$case_name/root" ] || {
    printf 'audit-object-routing-contract.test: missing retrospective fixture: %s\n' "$case_name" >&2
    exit 1
  }
done
[ -f "$retro/no-run-root/deliverable.md" ] || {
  printf 'audit-object-routing-contract.test: missing no-run-root retrospective fixture\n' >&2
  exit 1
}
if bash skills/implementaudit/scripts/validate-run-root.sh --micro \
  "$retro/no-run-root/root" >/dev/null 2>&1; then
  printf 'audit-object-routing-contract.test: retrospective without run root unexpectedly passed\n' >&2
  exit 1
fi

# A recorded unresolved event is neither a supported outcome spelling nor a close.
micro=skills/implementaudit/scripts/validate-run-root.sh
original="$retro/unadjudicated-deferral/root"
if result="$(bash "$micro" --micro "$original" 2>&1)" ||
   [[ $result != *'"outcome" has the value "unresolved"'* ]]; then
  printf 'unexpected original outcome decision: %s\n' "$result" >&2
  exit 1
fi

# With a supported open spelling, the same unresolved duty still precludes completion.
mkdir "$tmp/deferral-open"
twin="$tmp/deferral-open/root"
cp -R "$original" "$twin"
derive_deferral_state() {
  "${process_python[@]}" - "$original/STATE.md" "$twin/STATE.md" "$1" "$2" <<'PY'
import re
import sys
from pathlib import Path

source, target, outcome, marker = sys.argv[1:]
data = Path(source).read_bytes()
row = b"| 1 | o1 | direct | failed-criterion | residual lacked disposition | record decision | closure checker | "
data, rows = re.subn(rb"^" + re.escape(row + b"unresolved |") + rb"(?=\r?$)",
                     row + outcome.encode("ascii") + b" |", data, flags=re.MULTILINE)
data, ends = re.subn(rb"^AUDIT_COMPLETE(?=\r?$)", marker.encode("ascii"), data, flags=re.MULTILINE)
if rows != 1 or ends != 1:
    raise SystemExit(f"deferral fixture drift: expected one Andon row and one end marker, found {rows} and {ends}")
Path(target).write_bytes(data)
PY
}
derive_deferral_state 'open (rerun pending)' AUDIT_COMPLETE
if result="$(bash "$micro" --micro "$twin" 2>&1)" ||
   [[ $result != *'Andon row 1 (o1) has the outcome "open (rerun pending)"'* ]]; then
  printf 'unexpected unresolved completion decision: %s\n' "$result" >&2
  exit 1
fi

# The existing deferral explicitly needs owner adjudication. Retain its exact
# bytes and use the non-success handoff marker only on the disposable copy.
derive_deferral_state 'blocked (handoff condition)' AUDIT_HANDOFF
cmp "$original/deferrals.jsonl" "$twin/deferrals.jsonl"
bash "$micro" --micro "$twin" >/dev/null

# A synthetic resolved Andon row clears the structural check while the
# independent pending deferral still blocks AUDIT_COMPLETE.
mkdir "$tmp/deferral-complete"
complete_twin="$tmp/deferral-complete/root"
cp -R "$original" "$complete_twin"
(
  twin="$complete_twin"
  derive_deferral_state resolved AUDIT_COMPLETE
)
cmp "$original/deferrals.jsonl" "$complete_twin/deferrals.jsonl"
bash "$micro" --micro "$complete_twin" >/dev/null
for pending_root in "$original" "$twin" "$complete_twin"; do
  if result="$(bash skills/implementaudit/scripts/check-closure-surface.sh \
    "$pending_root/STATE.md" 2>&1)" ||
     [[ $result != *"nonterminal disposition 'pending' blocks closure"* ]]; then
    printf 'expected the pending deferral to block closure at %s: %s\n' "$pending_root" "$result" >&2
    exit 1
  fi
done

bash skills/implementaudit/scripts/validate-run-root.sh --micro \
  "$retro/retired-with-reason/root" >/dev/null
bash skills/implementaudit/scripts/check-closure-surface.sh \
  "$retro/retired-with-reason/root/STATE.md" >/dev/null

if result="$(bash skills/implementaudit/scripts/check-closure-surface.sh \
  "$retro/uncited-could-not-verify/root/STATE.md" 2>&1)"; then
  printf 'audit-object-routing-contract.test: unadjudicated could-not-verify unexpectedly passed\n' >&2
  exit 1
fi
if [[ $result != *"nonterminal disposition 'unresolved' blocks closure"* ]]; then
  printf 'uncited deferral did not reach the unresolved veto: %s\n' "$result" >&2
  exit 1
fi

if bash scripts/check-cold-review-contract.sh --fixture \
  "$retro/self-reviewed-deliverable.md" >/dev/null 2>&1; then
  printf 'audit-object-routing-contract.test: same-context retrospective review unexpectedly passed\n' >&2
  exit 1
fi

bash skills/implementaudit/scripts/validate-run-root.sh --micro \
  fixtures/run-root/micro-conformant/root >/dev/null
micro_extra="$tmp/micro-extra/root"
mkdir -p "$micro_extra/plans"
cp fixtures/run-root/micro-conformant/root/.claimed \
  fixtures/run-root/micro-conformant/root/STATE.md "$micro_extra/"
printf '# undeclared extra payload\n' > "$micro_extra/plans/retrospective.md"
if bash skills/implementaudit/scripts/validate-run-root.sh --micro \
  "$micro_extra" >/dev/null 2>&1; then
  printf 'audit-object-routing-contract.test: micro root accepted undeclared extra payload\n' >&2
  exit 1
fi
for allowed_name in .claimed STATE.md deferrals.jsonl; do
  nested_micro="$tmp/micro-nested-$allowed_name/root"
  mkdir -p "$nested_micro/extra"
  cp fixtures/run-root/micro-conformant/root/.claimed \
    fixtures/run-root/micro-conformant/root/STATE.md "$nested_micro/"
  printf 'nested basename must not inherit root allowance\n' \
    > "$nested_micro/extra/$allowed_name"
  if bash skills/implementaudit/scripts/validate-run-root.sh --micro \
    "$nested_micro" >/dev/null 2>&1; then
    printf 'audit-object-routing-contract.test: nested %s bypassed micro payload boundary\n' \
      "$allowed_name" >&2
    exit 1
  fi
done
if bash skills/implementaudit/scripts/validate-run-root.sh --micro \
  fixtures/run-root/micro-with-stage62-disposition/root >/dev/null 2>&1; then
  printf 'audit-object-routing-contract.test: micro retrospective carried Stage 6.i review\n' >&2
  exit 1
fi
bash skills/implementaudit/scripts/validate-run-root.sh \
  fixtures/run-root/no-sentinel-legacy/root >/dev/null
bash skills/implementaudit/scripts/validate-run-root.sh --micro \
  "$retro/read-only-plans-lane/runs/retrospective/root" >/dev/null
[ -f "$retro/read-only-plans-lane/read-only-output/retrospective.md" ] || {
  printf 'audit-object-routing-contract.test: read-only retrospective plan is missing\n' >&2
  exit 1
}

if bash skills/implementaudit/scripts/validate-run-root.sh --micro \
  "$retro/meta-tier-claim/root" >/dev/null 2>&1; then
  printf 'audit-object-routing-contract.test: reduced-obligation meta-tier claim unexpectedly passed\n' >&2
  exit 1
fi
# R001F's amended continuation boundary retains publication authority and the
# no-trigger cheap path. Removing either must still fail the existing owner.
cp skills/implementaudit/references/audit-category-matrix.md "$tmp/fixture-only/skills/implementaudit/references/audit-category-matrix.md"
for anchor in \
  'If a cold future consumer cannot distinguish states needed' \
  'for different lawful next actions, load `issue-ready-work-orders.md` even without' \
  'Without publication intent, the publication gates remain inactive.' \
  'intent and without the evidence-derived material-continuation trigger above,' \
  'retain the no-load/no-new-obligation cheap path.'
do
  grep -Fv "$anchor" skills/implementaudit/references/plan-lifecycle.md \
    > "$tmp/fixture-only/skills/implementaudit/references/plan-lifecycle.md"
  if bash scripts/check-audit-object-routing-contract.sh --scan-root "$tmp/fixture-only" >"$tmp/continuation-boundary.out" 2>&1; then
    printf 'audit-object-routing-contract.test: missing continuation boundary passed: %s\n' "$anchor" >&2
    exit 1
  fi
  grep -F "missing in skills/implementaudit/references/plan-lifecycle.md: $anchor" "$tmp/continuation-boundary.out" >/dev/null || {
    cat "$tmp/continuation-boundary.out" >&2
    printf 'audit-object-routing-contract.test: wrong continuation-boundary failure\n' >&2
    exit 1
  }
done
printf 'audit-object-routing-contract.test: ok\n'
