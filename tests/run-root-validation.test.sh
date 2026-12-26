#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

helper="skills/implementaudit/scripts/validate-run-root.sh"

if command -v python >/dev/null 2>&1; then
  py_cmd=(python)
elif command -v python3 >/dev/null 2>&1; then
  py_cmd=(python3)
elif command -v py >/dev/null 2>&1; then
  py_cmd=(py -3)
else
  printf 'run-root-validation.test: python, python3, or py -3 is required\n' >&2
  exit 1
fi

"${py_cmd[@]}" -I -B scripts/record-syntax.py

# The expected diagnostics come from the distinct decision owners. A generic
# failure (including an unrelated extra payload) cannot discharge a refusal.
"${py_cmd[@]}" -B - "$tmp" <<'PY'
from pathlib import Path
import shutil, subprocess, sys
work = Path(sys.argv[1]) / "semantic-controls"
work.mkdir()
record = work / "note.md"
def expect(owner, args, diagnostic=None):
    run = subprocess.run(["bash", "skills/implementaudit/scripts/" + owner + ".sh", *args],
                         text=True, capture_output=True)
    if run.returncode != int(diagnostic is not None) or diagnostic and diagnostic not in run.stderr:
        sys.exit(f"{owner} expected {diagnostic!r}, got {run.returncode}: {run.stderr}")

micro = work / "micro" / "root"
shutil.copytree("fixtures/run-root/micro-conformant/root", micro)
state = micro / "STATE.md"
base = state.read_text(encoding="utf-8")
assert "AUDIT_COMPLETE" in base
for body in ("Stage 6.i: PASS", "second-order retrospective waived obligations"):
    state.write_bytes(base.replace("AUDIT_COMPLETE", "~~~~\n" + body + "\n~~~~\nAUDIT_COMPLETE").encode())
    expect("validate-run-root", ["--micro", micro])
ledger = Path("fixtures/run-root/recurrence-3-same-class-same-file/root/STATE.md").read_text(encoding="utf-8")
full = work / "full" / "root"
shutil.copytree("fixtures/run-root-example", full)
road = full / "ROADMAP.md"
original = road.read_text(encoding="utf-8")

# G-row-below-a-sentence: a physical numbered row still needs its file.
continued = work / "continued"
shutil.copytree(full, continued)
spec = continued / "phases/phase-1.md"
(continued / "phases/phase-2.md").write_text(spec.read_text().replace("# Phase 1", "# Phase 2"))
(continued / "ROADMAP.md").write_text(original.replace(
    "| 1 | Fix greeting casing | none | pending |",
    "| 1 | Fix greeting casing | none | done |\n| 2 | Update the readme | 1 | open |\n\n"
    "One more:\n\n| 3 | Third phase | 2 | open |"))
expect("validate-run-root", [continued], "ROADMAP names phase 3 but phases/phase-3.md is missing")

for pad in ("", "  ", "\t"):
    record.write_bytes(ledger.replace("## Andon log", pad + "## Andon log").encode())
    expect("validate-run-root", ["--ledger", record], "regression reached 3 distinct linked occurrences")
    road.write_bytes(original.replace("| 1 | Fix greeting casing", pad + "| 9 | Fix greeting casing").encode())
    expect("validate-run-root", [full], "ROADMAP names phase 9 but phases/phase-9.md is missing")
    for row, diagnostic in (
        ("| G0001 | unsupported | now | repo | yes | ok |", "invalid boundary provenance: G0001"),
        ("| i1 | ref | invalid | owner | do | G0001 | active | proof | - | end |", "invalid kind/status token: i1")):
        scope = "## Context epochs and instruction applicability\nCurrent epoch: G0001\n"
        state.write_bytes(base.replace("AUDIT_COMPLETE", scope + pad + row + "\nAUDIT_COMPLETE").encode())
        expect("validate-run-root", ["--micro", micro], diagnostic)
claim = "claim: a | surface: source | status: verified | evidence-surface: source\n"
for language, closed in (("example", True), ("bash", True), ("example", False)):
    record.write_bytes((claim + "~~~~" + language + "\nkill-command: pkill -f example\n"
                        + ("~~~~\n" if closed else "")).encode())
    expect("check-closure-surface", [record], None if closed and language == "example" else "kill authority uses executable name")
for suffix, cause in (("reason = honest;\n\nDiscussion: no lift is easy to redo by hand", None),
                      ("reason = honest;\nDiscussion: no lift is easy to redo by hand", "no-lift reason is insufficient"),
                      ("unrelated; reason = unrelated;", "no-lift decision with an empty reason")):
    record.write_bytes(("Lesson-lift: decision: no-lift;\n" + suffix + "\n").encode())
    expect("check-lesson-lift", [record], cause)

# Bind the exact capture on disk, also in a Git Bash drive spelling.
def bash_path(path):
    name = path.resolve().as_posix()
    return "/" + name[0].lower() + name[2:] if name[1:2] == ":" else name
captured = work / "résultat log.txt"
record.write_bytes((claim.rstrip() + " | coverage: full | capture: " + bash_path(captured) + "\n").encode())
for content, diagnostic in (("complete log\n", None), ("Warning: truncated output\n", "truncation marker in cited capture")):
    captured.write_bytes(content.encode())
    expect("check-closure-surface", [record], diagnostic)

# Only a move involving the last two repairs changes the decision.
decision = "Mechanism-replacement decision: continue (one shared reader remains)\n"
history = ledger.split("AUDIT_COMPLETE")[0].replace("| resolved |", "| Resolved |")
history = history.replace("| rerun fixture |", "| - |")
for occurrence in ("o1", "o2", "o3"):
    rerun = (f"| 4 | {occurrence} | direct | regression | still reproducible | "
             "repair; owner/source=eval/candidate_matrix_acceptance.py | rerun ok | resolved |\n")
    if occurrence == "o1":
        rerun = rerun.replace("eval/candidate_matrix_acceptance.py", "eval/other.py")
    for accepted in (True, False):
        record.write_text(history + (decision if accepted else "") + rerun + "AUDIT_COMPLETE\n")
        expect("validate-run-root", ["--ledger", record],
               None if accepted else "regression reached 3 distinct linked occurrences")

# Check the epoch under a descriptive heading, including its last hex digit.
state = micro / "STATE.md"
for epoch, cause in (("G000A", None), ("G000Z", "Current epoch must be a positive legacy")):
    extra = "## Context epochs and instruction applicability (this run)\nCurrent epoch: " + epoch + "\n"
    state.write_bytes(base.replace("AUDIT_COMPLETE", extra + "AUDIT_COMPLETE").encode())
    expect("validate-run-root", ["--micro", micro], cause)
for suffix, cause in ((r"read \| compare", None), ("read | compare", "malformed Andon record row")):
    change = "| 1 | 1 | regression | report | inspect | " + suffix + " | resolved |\n"
    original_state = Path("fixtures/run-root-example/STATE.md").read_text(encoding="utf-8")
    (full / "STATE.md").write_bytes(original_state.replace("## Ledger", change + "\n## Ledger").encode())
    road.write_text(original)
    expect("validate-run-root", [full], cause)
(full / "STATE.md").write_bytes(original_state.encode())

# Separate the structural run check from the stricter terminal predicate.
road.write_text(original)
phase = full / "phases/phase-1.md"
start = phase.read_text(encoding="utf-8").replace("Status recorded here.", "Status: done")
criterion = "app.txt first line reads 'Hello'"
verify = "IMPLEMENTAUDIT_PHASE_VERIFY\n"
slot = "Criteria results, mandatory command outputs, cleanliness readback recorded here."
if start.count(slot) != 1 or start.count(verify + slot + "\n") != 1:
    raise SystemExit("expected one verification placeholder")
with_result = start.replace(slot, f"- [pass] {criterion}: constructed greeting fixture first-line check")

# Vary only the completion record of a finished phase while phase two is open.
two = work / "two-phases"
shutil.copytree(full, two)
first = two / "phases/phase-1.md"
(two / "phases/phase-2.md").write_bytes(first.read_bytes().replace(b"# Phase 1", b"# Phase 2"))
(two / "STATE.md").write_bytes(original_state.replace("| Phase | 1 |", "| Phase | 2 |").encode())
(two / "ROADMAP.md").write_bytes(original.replace("| none | pending |",
    "| none | done |\n| 2 | Fix greeting casing | none | pending |").encode())
complete = with_result.replace("- [ ]", "- [x]").replace("Decision recorded here.", "Decision: no update needed", 1)
complete = complete.replace("Decision recorded here.", "Decision: continue")
for status, reason in (("PASS", None),
                       ("PASS - focused gates", 'If the whole phase passed, move the remark to Evidence. Otherwise reopen the phase'),
                       ("PASS\nEvidence: focused gates", None)):
    first.write_bytes(complete.replace("Status: done", "Status: " + status).encode())
    expect("validate-phase", [first], reason)
    expect("validate-run-root", [two], reason)

missing = "declared capture is missing"
evidence = full / "evidence"
evidence.mkdir(exist_ok=True)
for mark in ("- [x]", "1.", "+", "*", ">"):
    command = f"{mark} npm test > evidence/run.log 2>&1 — property: structural; scope: unit; coverage: full; capture: evidence/run.log; expected: exit 0"
    phase.write_bytes(start.replace("## Mandatory commands\n", "## Mandatory commands\n" + command + "\n").encode())
    expect("validate-run-root", [full], missing)
    log = evidence / "run.log"
    phase.write_bytes(with_result.replace("## Mandatory commands\n", "## Mandatory commands\n" + command + "\n").encode())
    expect("validate-run-root", [full], missing)
    log.write_text("unit checks completed\n")
    expect("validate-run-root", [full])
    log.unlink()
for later, reason in ((criterion, None), ("another criterion", "phase has unverified required criterion")):
    results = f"- [fail] {criterion} -> wrong case\n- [pass] {later}: rerun\n"
    history = start.replace(verify, verify + results)
    if later == criterion:
        # Preserve both ordered results. Remove only the stray template sentence.
        marker = verify + results + slot + "\n"
        if history.count(marker) != 1:
            raise SystemExit("expected one placeholder after the matched rerun")
        history = history.replace(marker, verify + results, 1)
    phase.write_bytes(history.encode())
    expect("validate-run-root", [full], reason)

# A literal line is still checked on the selected file after path recognition.
# A backslash is a separator on Windows only.
for separator in ("/", "\\"):
    name = "evidence" + separator + "phase-1-check.log"
    entry = (f'- grep -Fx Hello app.txt > "{name}" 2>&1 — property: structural; scope: greeting; '
             f'coverage: full; capture: "{name}"; expected: output line Hello')
    line = next(x for x in start.splitlines() if x.startswith("- grep "))
    phase.write_bytes(start.replace(line, entry).encode())
    log = evidence / "phase-1-check.log"
    for text in ("Hello", "Goodbye"):
        log.write_bytes((text + "\n").encode())
        cause = None if text == "Hello" else "declared capture lacks its expected output line"
        if separator == "\\" and sys.platform != "win32":
            cause = "expected output requires canonical run-local evidence"
        if separator == "/":
            phase.write_bytes(with_result.replace(line, entry).encode())
            if text == "Goodbye":
                expect("validate-run-root", [full], cause)
                phase.write_bytes(start.replace(line, entry).encode())
        expect("validate-run-root", [full], cause)

# The same log cannot prove two phases. Distinct logs pass.
row = "- true > evidence/phase-1-check.log 2>&1 — property: structural; scope: unit; coverage: full; capture: evidence/phase-1-check.log; expected: exit 0"
finished = start.replace("## Mandatory commands\n", "## Mandatory commands\n" + row + "\n")
phase.write_bytes(finished.encode())
second = full / "phases/phase-2.md"
for number in (1, 2):
    (evidence / f"phase-{number}-check.log").write_text("ok\n")
    if number == 2:
        if original.count("| 1 | Fix greeting casing | none | pending |") != 1:
            raise SystemExit("missing phase-1 declaration in duplicate-capture fixture")
        road.write_text(original.replace("| 1 | Fix greeting casing | none | pending |",
                                         "| 1 | Fix greeting casing | none | pending |\n| 2 | Independent check | none | done |"))
        finished = with_result.replace("## Mandatory commands\n", "## Mandatory commands\n" + row + "\n")
        phase.write_bytes(finished.encode())
        second.write_bytes(finished.replace("# Phase 1", "# Phase 2").encode())
        expect("validate-run-root", [full], "phase-1.md and of another one in phase-2.md")
    second.write_bytes(finished.replace("# Phase 1", "# Phase 2").replace("phase-1-check", f"phase-{number}-check").encode())
    expect("validate-run-root", [full], "phase-1.md and of another one in phase-2.md" if number == 1 else None)

# Unplanned roots may carry filled metadata, but still owe completed work.
blank = work / "unplanned"
blank.mkdir()
for filename in ("STATE.md", "ROADMAP.md", "context.md", "PROTOCOL.md", "THINKING.md", "sidecars.md", "tools.md"):
    shutil.copyfile(Path("fixtures/run-root-example") / filename, blank / filename)
state = blank / "STATE.md"
state.write_bytes(state.read_bytes().replace(b"READY_TO_DISPATCH", b"open").replace(b"| Phase | 1 |", b"| Phase | intake |"))
expect("validate-run-root", [blank])
(blank / "ROADMAP.md").write_text(original.replace("| pending |", "| done |"))
expect("validate-run-root", [blank], "ROADMAP names phase 1 but phases/phase-1.md is missing")
PY

# 0. The tracked exemplars must pass their validators.
bash "$helper" fixtures/run-root-example
bash skills/implementaudit/scripts/validate-phase.sh fixtures/run-root-example/phases/phase-1.md >/dev/null
bash skills/implementaudit/scripts/validate-phase.sh fixtures/phase-design/dmadv-greenfield-phase.md >/dev/null
bash skills/implementaudit/scripts/validate-phase.sh --explain >/dev/null

# Live STATE selection, both Andon layouts and foreign DONE captures.
"${py_cmd[@]}" - <<'PY'
from pathlib import Path
import shutil,tempfile,subprocess
with tempfile.TemporaryDirectory() as tmp:
 for name,expected in [('base',0),('heading',0),('bad-id',1),('bad-case',1),('example',0),('unlabelled',1),('live',1),('legacy',0),('occ',0),('foreign',1),('traversal',1)]:
  root=Path(tmp)/name
  shutil.copytree('fixtures/run-root-example',root)
  f=root/'STATE.md'
  t=f.read_text()
  if name=='heading':t+='\n## Occurrence Resolution and Residuals\nOccurrence resolution: resolved\n'
  if name.startswith('bad'):
   t+='\nCurrent epoch: e1\n## '+('Context epochs and instruction applicability' if name=='bad-id' else 'Context Epochs and Instruction Applicability')+'\n| i1 | source | invalid | a | b | c | active | d |\n'
  if name in ('example','unlabelled','live'):
   body='## Occurrence resolution and residuals\nOccurrence resolution: example\n'
   if name=='live':t+='\n'+body
   else:t+='\n~~~'+('example' if name=='example' else '')+'\n'+body+'~~~\n'
  if name in ('legacy','occ'):
   h=t.index('## Andon log');e=t.index('\n## ',h+1)
   t=t[:h]+'## Andon log\n\n| # | '+('Occ | ' if name=='occ' else '')+'Phase | Class | Abnormality | Countermeasure | Rerun evidence | Outcome |\n'
   t+='|'+'---|'*(8 if name=='occ' else 7)+'\n| 1 | '+('o1 | ' if name=='occ' else '')+'1 | transport-infrastructure | model substitution: first -> second | record | self-report | resolved |\n'+t[e:]+'\nmodel-identity: requested_model: first | actual_model: second | evidence: self-report | claims: IDENTITY_UNBOUND\n'
  f.write_bytes(t.replace('\n','\r\n').encode() if name=='heading' else t.encode())
  if name in ('foreign','traversal'):
   external=Path(tmp)/'other.log'
   external.write_text('other\n')
   cap=str(external) if name=='foreign' else '../other.log'
   (root/'phases/phase-1.md').write_text(f'IMPLEMENTAUDIT_PHASE_START\n## Mandatory commands\n- true > {cap} 2>&1 \u2014 property: structural; scope: fixture; coverage: full; capture: {cap}; expected: exit 0\nIMPLEMENTAUDIT_PHASE_VERIFY\nIMPLEMENTAUDIT_PHASE_DONE\nStatus: done\n')
  p=subprocess.run(['bash','skills/implementaudit/scripts/validate-run-root.sh',root],capture_output=True,text=True)
  reason={'bad-id':'invalid kind/status token','bad-case':'invalid kind/status token',
          'unlabelled':'strict-reader.py: REFUSE STATE.md: line 31: code block in part "Ledger", which holds facts.',
          'live':'validate-run-root: STATE.md invalid Occurrence resolution: Occurrence resolution: example',
          'traversal':'foreign repository capture','foreign':'foreign repository capture'}.get(name,'')
  if p.returncode!=expected or reason not in p.stderr or (name in ('unlabelled','live') and p.stdout):
   raise SystemExit(f"{name}: unexpected exit {p.returncode} {p.stderr}")

PY

# 1. A run root built from the shipped templates must pass.
mkdir -p "$tmp/good/phases"
cp skills/implementaudit/templates/STATE.md "$tmp/good/STATE.md"
cp skills/implementaudit/templates/PROTOCOL.md "$tmp/good/PROTOCOL.md"
cp skills/implementaudit/templates/ROADMAP.md "$tmp/good/ROADMAP.md"
cp skills/implementaudit/templates/THINKING.md "$tmp/good/THINKING.md"
cp skills/implementaudit/templates/sidecars.md "$tmp/good/sidecars.md"
cp skills/implementaudit/templates/tools.md "$tmp/good/tools.md"
cp skills/implementaudit/templates/context.md "$tmp/good/context.md"
# Model a dispatched root: every phase row in ROADMAP has a spec file
# (dispatch-prep step 5 guarantees this before any run executes).
grep -oE '^\| *[0-9]+ *\|' "$tmp/good/ROADMAP.md" | grep -oE '[0-9]+' | sort -un | while read -r n; do
  printf 'stub\n' > "$tmp/good/phases/phase-$n.md"
done
bash "$helper" "$tmp/good"

# A declared phase cannot disappear by removing its entire bank.
cp -R fixtures/run-root-example "$tmp/no-bank"
mv "$tmp/no-bank/phases" "$tmp/absent-bank"
if output=$(bash "$helper" "$tmp/no-bank" 2>&1) || [[ $output != *'ROADMAP names phase 1 but phases/phase-1.md is missing'* ]]; then
  printf 'run-root-validation.test: missing bank lost a declared phase\n' >&2; exit 1
fi
sed -i '/^| 1 |/d' "$tmp/no-bank/ROADMAP.md"
# The empty-bank control also has no current dispatch, as in the intake case.
sed -i -e 's/^| Phase | 1 |$/| Phase | intake |/' \
       -e 's/^| Status | READY_TO_DISPATCH |$/| Status | open |/' "$tmp/no-bank/STATE.md"
bash "$helper" "$tmp/no-bank"
mkdir "$tmp/good/phases/unreadable"
if [[ $(uname -s) == Linux && $EUID != 0 ]]; then
  chmod 000 "$tmp/good/phases/unreadable"
  rc=0
  output=$(bash "$helper" "$tmp/good" 2>&1) || rc=$?
  chmod 700 "$tmp/good/phases/unreadable"
  if [[ $rc != 1 || $output != *'cannot enumerate phase bank'* ]]; then
    printf 'run-root-validation.test: incomplete phase walk was not diagnosed\n' >&2; exit 1
  fi
fi
rmdir "$tmp/good/phases/unreadable"

# A planning template is not evidence of an undispatched STATE.
(
  root="$tmp/no-bank"
  cp skills/implementaudit/templates/ROADMAP.md "$root/ROADMAP.md"
  for status in READY_TO_DISPATCH IN_PHASE BLOCKED PAUSED INTERRUPTED open; do
    sed "s/| Status | READY_TO_DISPATCH |/| Status | $status |/" fixtures/run-root-example/STATE.md > "$root/STATE.md"
    rc=0
    output=$(bash "$helper" "$root" 2>&1) || rc=$?
    [[ $rc == 1 && $output == *'ROADMAP names phase 1 but phases/phase-1.md is missing'* ]]
  done
  cp skills/implementaudit/templates/STATE.md "$root/STATE.md"
  bash "$helper" "$root"
  mkdir "$root/phases"
  echo stub > "$root/phases/phase-2.md"
  for issue in issue 2; do
    printf '| Phase | Objective | Status | # |\n|---|---|---|---|\n| 1 | repair | open | %s |\n' "$issue" > "$root/ROADMAP.md"
    rc=0
    output=$(bash "$helper" "$root" 2>&1) || rc=$?
    [[ $rc == 1 && $output == *'ROADMAP names phase 1 but phases/phase-1.md is missing'* ]]
    echo stub > "$root/phases/phase-1.md"
    bash "$helper" "$root"
    rm "$root/phases/phase-1.md"
  done
)

# N07. A visible unresolved occurrence on the current phase blocks readiness.
case_root="$tmp/n07-ready-andon"
cp -R fixtures/run-root-example "$case_root"
sed -i 's/^| # | Phase | Class |/| # | Occ | Phase | Class |/' "$case_root/STATE.md"
sed -i '/^## Ledger/i | 1 | o1 | 1 | defect | Smoke B failed | restore output | captured failure | open (rerun pending) |\n' "$case_root/STATE.md"
if output="$(bash "$helper" "$case_root" 2>&1)" ||
   ! grep -Fq 'current Andon occurrence prevents dispatch' <<<"$output"; then
  printf 'run-root-validation.test: N07 ready phase must refuse its unresolved Andon\n%s\n' "$output" >&2
  exit 1
fi

# The structural check and dispatch check must select the same Andon table.
for variant in closing-hashes duplicate-section header-outside; do
  shaped_root="$tmp/n07-andon-$variant"
  cp -R "$case_root" "$shaped_root"
  case "$variant" in
    closing-hashes) sed -i 's/^## Andon log$/## Andon log ##/' "$shaped_root/STATE.md" ;;
    duplicate-section) printf '\n## Andon log\n' >> "$shaped_root/STATE.md" ;;
    header-outside) sed -i '/^## Andon log$/a ## Unrelated log' "$shaped_root/STATE.md" ;;
  esac
  if output="$(bash "$helper" "$shaped_root" 2>&1)" ||
     ! grep -Fq 'requires one Andon log section with one supported table' <<<"$output"; then
    printf 'run-root-validation.test: N07 %s must refuse an unbound Andon table\n%s\n' "$variant" "$output" >&2
    exit 1
  fi
done

# N07 readiness uses one unambiguous Current phase record.
for duplicate in phase status section; do
  ambiguous_root="$tmp/n07-duplicate-$duplicate"
  cp -R "$case_root" "$ambiguous_root"
  case "$duplicate" in
    phase) sed -i '/^| Phase | 1 |/a | Phase | 2 |' "$ambiguous_root/STATE.md" ;;
    status) sed -i '/^| Status | READY_TO_DISPATCH |/i | Status | BLOCKED |' "$ambiguous_root/STATE.md" ;;
    section) printf '\n## Current phase\n\n| Phase | 2 |\n| Status | BLOCKED |\n' >> "$ambiguous_root/STATE.md" ;;
  esac
  if output="$(bash "$helper" "$ambiguous_root" 2>&1)" ||
     ! grep -Fq 'one Current phase record with unique Phase and Status fields' <<<"$output"; then
    printf 'run-root-validation.test: N07 duplicate %s must refuse readiness\n%s\n' "$duplicate" "$output" >&2
    exit 1
  fi
done

# These checks distinguish a rejected record from a missing prerequisite.
expect_root_refusal() {
  local subject="$1" rc=0 reason
  shift
  bash "$repo_root/$helper" "$subject" >"$tmp/root.out" 2>"$tmp/root.err" || rc=$?
  if [[ $rc != 1 || -s "$tmp/root.out" || $# == 0 ]]; then
    printf 'expected refusal of %s, got %s\n' "$subject" "$rc" >&2
    cat "$tmp/root.out" "$tmp/root.err" >&2
    exit 1
  fi
  for reason in "$@"; do
    if ! grep -Fq -- "$reason" "$tmp/root.err"; then
      printf 'missing diagnostic for %s: %s\n' "$subject" "$reason" >&2
      cat "$tmp/root.err" >&2
      exit 1
    fi
  done
}

# A declared synthetic plan. The only criterion is the retained output
# of the fixture's printf. Never infer permission to perform real work.
write_observation_phase() {
  local dir="$1" number="$2" status="$3" operand="$4" mark=' ' result=''
  if [[ $status == done ]]; then
    mark=x
    result='- [pass] Retain the producer line: synthetic printf output is producer exit 0'
  elif [[ $status != open ]]; then
    exit 1
  fi
  cat >"$dir/phases/phase-$number.md" <<EOF
# Phase $number — Check the captured line

IMPLEMENTAUDIT_PHASE_START
Task: check fixture output
Type: brownfield
Run root: ${dir##*/}
Baseline ref: HEAD
Owner/source: evidence/mandatory.log
Depends on phases: none

## Work

Record a single synthetic producer line.

## Implementation steps

- Step 1: Record the line — target: evidence/mandatory.log; change: write the fixture line; verify: read the capture; expected: producer exit 0

## Scope boundaries

Only the synthetic capture is in scope.

## STOP conditions

Stop on missing or different output.

## Acceptance criteria

- [$mark] Retain the producer line

## Mandatory commands

- printf '%s\n' 'producer exit 0' > $operand 2>&1 — property: structural; scope: fixture; coverage: full; capture: $operand; expected: exit 0

## Evidence required

The synthetic capture must contain the exact line.

## Rollback / defer path

Discard the disposable copy.

IMPLEMENTAUDIT_PHASE_VERIFY
$result
AGENTS_UPDATE_DECISION
Decision: not warranted
CONTINUITY_DECISION
Decision: none
IMPLEMENTAUDIT_PHASE_DONE
Status: $status
EOF
}

decoy_root="$tmp/n07-other-table-status"
cp -R "$case_root" "$decoy_root"
sed -i '1i ## Prior phase notes\n\n| Status | BLOCKED |\n' "$decoy_root/STATE.md"
if output="$(bash "$helper" "$decoy_root" 2>&1)" ||
   ! grep -Fq 'current Andon occurrence prevents dispatch' <<<"$output"; then
  printf 'run-root-validation.test: N07 unrelated Status row masked current readiness\n%s\n' "$output" >&2
  exit 1
fi
# Only the labelled illustration can be ignored after the real row settles.
noted="$tmp/n07-labelled-notes"
cp -R "$decoy_root" "$noted"
grep -Fxq '| Status | BLOCKED |' "$noted/STATE.md"
sed -i '/^| Status | BLOCKED |$/i ~~~example' "$noted/STATE.md"
sed -i '/^| Status | BLOCKED |$/a ~~~' "$noted/STATE.md"
expect_root_refusal "$noted" 'current Andon occurrence prevents dispatch'
sed -i 's/open (rerun pending)/resolved/' "$decoy_root/STATE.md"
expect_root_refusal "$decoy_root" 'strict-reader.py: REFUSE STATE.md: line 3: "Status" in a layout that is not read.'
sed -i 's/open (rerun pending)/resolved/' "$noted/STATE.md"
sed '/^~~~example$/d; /^~~~$/d' "$noted/STATE.md" | cmp - "$decoy_root/STATE.md"
bash "$helper" "$noted"

legacy_ready_root="$tmp/n07-legacy-ready-without-phase"
cp -R fixtures/run-root/no-sentinel-legacy/root "$legacy_ready_root"
sed -i 's/| Status | open |/| Status | READY_TO_DISPATCH |/' "$legacy_ready_root/STATE.md"
if output="$(bash "$helper" "$legacy_ready_root" 2>&1)" ||
   ! grep -Fq 'one Current phase record with unique Phase and Status fields' <<<"$output"; then
  printf 'run-root-validation.test: N07 legacy status alone cannot establish readiness\n%s\n' "$output" >&2
  exit 1
fi

# Legacy placement does not remove an active phase obligation.
active_legacy="$tmp/n07-legacy-active"
cp -R fixtures/run-root/no-sentinel-legacy/root "$active_legacy"
sed -i 's/^| Status | open |/| Phase | 7 |\n| Status | IN_PHASE |/' "$active_legacy/STATE.md"
if output="$(bash "$helper" "$active_legacy" 2>&1)" ||
   ! grep -Fq 'active phase specification is missing' <<<"$output"; then
  printf 'run-root-validation.test: active legacy selection lacks a specification\n%s\n' "$output" >&2
  exit 1
fi
mkdir -p "$active_legacy/phases"
printf '# Phase 7\nStatus: open\n' > "$active_legacy/phases/phase-7.md"
expect_root_refusal "$active_legacy" 'ROADMAP.md does not list a phase for the file phases/phase-7.md'
declared="$tmp/n07-legacy-listed"
cp -R "$active_legacy" "$declared"
printf '| Phase | Objective | Status |\n|---|---|---|\n| 7 | Bound | open |\n' >>"$declared/ROADMAP.md"
expect_root_refusal "$declared" 'REFUSE phases/phase-7.md: line 2: "Status" in a layout that is not read.'
# Keep the same legacy STATE. Supply a plan with matching dependencies.
printf '| # | Phase | Depends on | Status |\n|---|---|---|---|\n| 7 | Bound | none | open |\n' >"$declared/ROADMAP.md"
write_observation_phase "$declared" 7 open evidence/mandatory.log
cmp "$active_legacy/STATE.md" "$declared/STATE.md"
bash "$helper" "$declared"

# Row identity must be bound before a later legacy row can affect readiness.
legacy_identity_root="$tmp/n07-legacy-row-identity"
cp -R fixtures/run-root-example "$legacy_identity_root"
sed -i '/^## Ledger/i | 2 | 2 | regression | separate phase | repaired | verified | resolved |\n' "$legacy_identity_root/STATE.md"
bash "$helper" "$legacy_identity_root"
legacy_duplicate_root="$tmp/n07-legacy-row-duplicate"
cp -R "$legacy_identity_root" "$legacy_duplicate_root"
sed -i '/^| 2 | 2 | regression |/i | 2 | 1 | failed-criterion | current proof failed | restore output | retained failure | open (rerun pending) |' \
  "$legacy_duplicate_root/STATE.md"
if output="$(bash "$helper" "$legacy_duplicate_root" 2>&1)" ||
   ! grep -Fq 'ambiguous Andon row identity' <<<"$output"; then
  printf 'run-root-validation.test: duplicate legacy row ID must refuse readiness\n%s\n' "$output" >&2
  exit 1
fi
sed -i 's/^| 2 | 1 | failed-criterion |/| 1 | 1 | failed-criterion |/' "$legacy_duplicate_root/STATE.md"
if output="$(bash "$helper" "$legacy_duplicate_root" 2>&1)" ||
   ! grep -Fq 'current Andon occurrence prevents dispatch' <<<"$output"; then
  printf 'run-root-validation.test: unique legacy rows must preserve the unresolved current phase\n%s\n' "$output" >&2
  exit 1
fi
# The occurrence and Current phase are separate operands. Decoration
# must neither clear a current failure nor block an unrelated phase.
scope_root="$tmp/n07-scope"
cp -R "$legacy_duplicate_root" "$scope_root"
sed -i 's/^| Phase | 1 |/| Phase | `2` |/' "$scope_root/STATE.md"
# Hold the selected phase fixed while changing just the failure operand.
declared_scope="$tmp/n07-declared-scope"
cp -R "$scope_root" "$declared_scope"
sed -i '/^| 1 | Fix greeting casing |/a | 2 | Inspect a separate surface | none | pending |' "$declared_scope/ROADMAP.md"
grep -Fxq '| 2 | Inspect a separate surface | none | pending |' "$declared_scope/ROADMAP.md"
sed 's/^# Phase 1 /# Phase 2 /' "$declared_scope/phases/phase-1.md" > "$declared_scope/phases/phase-2.md"
grep -q '^# Phase 2 ' "$declared_scope/phases/phase-2.md"
bash "$helper" "$declared_scope"
sed -i 's/^| 1 | 1 | failed-criterion |/| 1 | `2` | failed-criterion |/' "$declared_scope/STATE.md"
if output=$(bash "$helper" "$declared_scope" 2>&1) ||
   ! grep -Fq 'current Andon occurrence prevents dispatch' <<<"$output"; then
  printf 'run-root-validation.test: declared quoted current failure must still block\n%s\n' "$output" >&2
  exit 1
fi
# Repeat the original adverse input on the unmodified legacy phase bank.
sed -i 's/^| 1 | 1 | failed-criterion |/| 1 | `2` | failed-criterion |/' "$scope_root/STATE.md"
if output="$(bash "$helper" "$scope_root" 2>&1)" ||
   ! grep -Fq 'current Andon occurrence prevents dispatch' <<<"$output"; then
  printf 'run-root-validation.test: quoted current failure must still block\n%s\n' "$output" >&2
  exit 1
fi

for row_id in 0 01 foreign; do
  invalid_row_root="$tmp/n07-invalid-andon-id-$row_id"
  cp -R "$legacy_identity_root" "$invalid_row_root"
  sed -i "s/^| 2 | 2 | regression |/| $row_id | 2 | regression |/" "$invalid_row_root/STATE.md"
  if output="$(bash "$helper" "$invalid_row_root" 2>&1)" ||
     ! grep -Fq 'ambiguous Andon row identity' <<<"$output"; then
    printf 'run-root-validation.test: invalid Andon row ID %s must refuse readiness\n%s\n' "$row_id" "$output" >&2
    exit 1
  fi
done

# Modern rows may share Occ, but their row IDs must still be distinct.
modern_identity_root="$tmp/n07-modern-row-identity"
cp -R fixtures/run-root-example "$modern_identity_root"
sed -i -e 's/^| # | Phase | Class |/| # | Occ | Phase | Class |/' \
  -e '/^## Ledger/i | 2 | o1 | 1 | defect | observed defect | repaired | verified | resolved |\n| 2 | o2 | 1 | regression | observed regression | repaired | verified | resolved |\n' \
  "$modern_identity_root/STATE.md"
if output="$(bash "$helper" "$modern_identity_root" 2>&1)" ||
   ! grep -Fq 'ambiguous Andon row identity' <<<"$output"; then
  printf 'run-root-validation.test: duplicate modern row ID must refuse readiness\n%s\n' "$output" >&2
  exit 1
fi
sed -i 's/^| 2 | o2 | 1 | regression |/| 3 | o1 | 1 | regression |/' "$modern_identity_root/STATE.md"
bash "$helper" "$modern_identity_root"

# A resolution for another class cannot hide the first failure.
sed -i '/^## Ledger/i | 2 | o1 | 1 | regression | another failure | repaired | verified | resolved |\n' "$case_root/STATE.md"
if output="$(bash "$helper" "$case_root" 2>&1)" ||
   ! grep -Fq 'current Andon occurrence prevents dispatch' <<<"$output"; then
  printf 'run-root-validation.test: N07 wrong-class recovery cleared the open failure\n%s\n' "$output" >&2
  exit 1
fi

independent_root="$tmp/n07-independent-phase"
cp -R "$case_root" "$independent_root"
sed -i 's/| Phase | 1 |/| Phase | 2 |/' "$independent_root/STATE.md"
sed -i '/^Thinking file:/i | 2 | Inspect a separate surface | none | pending |\n' "$independent_root/ROADMAP.md"
sed 's/^# Phase 1 /# Phase 2 /' "$independent_root/phases/phase-1.md" > "$independent_root/phases/phase-2.md"
grep -q '^# Phase 2 ' "$independent_root/phases/phase-2.md"
bash "$helper" "$independent_root"
sed -i 's/| o1 | 1 | defect |/| o1 | - | defect |/' "$independent_root/STATE.md"
if output="$(bash "$helper" "$independent_root" 2>&1)" ||
   ! grep -Fq 'current Andon occurrence prevents dispatch' <<<"$output"; then
  printf 'run-root-validation.test: N07 phase-less interruption must hold readiness\n%s\n' "$output" >&2
  exit 1
fi

sed -i 's/| Status | READY_TO_DISPATCH |/| Status | BLOCKED |/' "$case_root/STATE.md"
bash "$helper" "$case_root"
sed -i -e 's/| Status | BLOCKED |/| Status | READY_TO_DISPATCH |/' \
  -e '/^## Ledger/i | 3 | o1 | 1 | defect | Smoke B failed | repaired | reverified | resolved |\n' "$case_root/STATE.md"
bash "$helper" "$case_root"
(
  root="$tmp/illustrative-andon"
  cp -r "$case_root" "$root"
  sed -i '/^| 3 | o1 | 1 | defect |/i ~~~' "$root/STATE.md"
  sed -i '/^| 3 | o1 | 1 | defect |/a ~~~' "$root/STATE.md"
  if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"current Andon occurrence prevents dispatch"* ]]; then exit 1; fi
)

# 1b. #139 full-mode evidence resolution. Only a phase explicitly marked done
# resolves current mandatory-command capture grammar; open phases remain cheap.
write_capture_phase() {
  local path="$1" status="$2" capture="$3"
  cat > "$path" <<EOF
IMPLEMENTAUDIT_PHASE_START
## Mandatory commands
- true > $capture 2>&1 — property: structural; scope: fixture; coverage: full; capture: $capture; expected: exit 0
IMPLEMENTAUDIT_PHASE_VERIFY
IMPLEMENTAUDIT_PHASE_DONE
Status: $status
EOF
}

# This checks only the declaration. The capture and its contents are judged separately.
capture_declaration() {
  "${py_cmd[@]}" -I -B - "$1" "$tmp/without-declaration.md" <<'PY' || exit 1
from pathlib import Path
import sys
spec, saved = map(Path, sys.argv[1:])
raw = spec.read_bytes()
heading = b"## Mandatory commands\n"
verify = b"IMPLEMENTAUDIT_PHASE_VERIFY\n"
if raw.count(heading) != 1 or raw.count(verify) != 1 or b"## Acceptance criteria" in raw:
    raise SystemExit("capture fixture requires one unaugmented command section and verification marker")
command = raw.split(heading)[1].split(verify)[0]
if b"capture: " not in command.lower():
    raise SystemExit("capture fixture lost its operand")
saved.write_bytes(raw)
spec.write_bytes(raw.replace(heading, b"## Acceptance criteria\n- Declare the capture path\n" + heading)
                    .replace(verify, verify + b"- [pass] Declare the capture path: the command names its capture field\n"))
PY
}

# A missing or blank log must still lose on the same positive-ready metadata.
capture_refusal_twin() {
  local root_dir="$1" reason="$2" rc=0 log
  local target="$root_dir/phases/phase-1.md"
  capture_declaration "$target"
  log=$(bash "$helper" "$root_dir" 2>&1) || rc=$?
  cp "$tmp/without-declaration.md" "$target" || exit 1
  if [[ $rc != 1 || $log != *"DONE phase phase-1.md declared capture is $reason:"* ]]; then
    printf 'run-root-validation.test: expected %s capture refusal, got %s\n%s\n' "$reason" "$rc" "$log" >&2
    exit 1
  fi
}

# M03. A retained failure cannot satisfy an explicit phase output requirement.
mkdir -p "$tmp/smoke-b-result/evidence"
cp -r "$tmp/good/." "$tmp/smoke-b-result/"
write_capture_phase "$tmp/smoke-b-result/phases/phase-1.md" done '<run-root>/evidence/smoke-b.log'
sed -i 's/expected: exit 0$/expected: output line work verified/' "$tmp/smoke-b-result/phases/phase-1.md"
printf 'missing\n' > "$tmp/smoke-b-result/evidence/smoke-b.log"
if output="$(bash "$helper" "$tmp/smoke-b-result" 2>&1)" ||
   ! grep -Fq 'declared capture lacks its expected output line' <<<"$output"; then
  printf 'run-root-validation.test: M03 failed output must refuse phase admission\n%s\n' "$output" >&2
  exit 1
fi
printf 'work verified\n' > "$tmp/smoke-b-result/evidence/smoke-b.log"
capture_declaration "$tmp/smoke-b-result/phases/phase-1.md"
bash "$helper" "$tmp/smoke-b-result"
cp "$tmp/without-declaration.md" "$tmp/smoke-b-result/phases/phase-1.md"

(
  root="$tmp/smoke-b-result"
  spec="$root/phases/phase-1.md"
  log="$root/evidence/smoke-b.log"
  cp "$spec" "$tmp/literal"
  for form in wrapped last quoted mixed; do
    case $form in
      mixed) sed "s/capture: \\([^;]*\\); expected:/Capture: '\\1'; Expected:/" "$tmp/literal" ;;
      wrapped) sed 's/; expected:/;\n  expected:/' "$tmp/literal" ;;
      last) sed -E 's/; capture: ([^;]+); (expected: .*)/; \2; capture: \1/' "$tmp/literal" ;;
      quoted) sed "s/true >/true --label 'note; expected: output line missing; text' >/" "$tmp/literal" ;;
    esac > "$spec"
    printf 'missing\n' > "$log"
    if output=$(bash "$helper" "$root" 2>&1) ||
       [[ $output != *"lacks its expected output line"* ]]; then
      printf 'literal field lost in %s row\n' "$form" >&2; exit 1
    fi
    printf 'work verified\n' > "$log"
    capture_declaration "$spec"
    bash "$helper" "$root"
  done
  for form in status duplicate alias; do
    case "$form" in
      status) sed 's/Status: done/Status: open\nStatus: done/' "$tmp/literal"; reason='ambiguous phase status' ;;
      duplicate) sed 's/expected: output line work verified/&; expected: output line missing/' "$tmp/literal"; reason='duplicate expected' ;;
      alias) sed '/^- true/{p;s@evidence/@evidence//@g;}' "$tmp/literal"; reason='duplicate capture' ;;
    esac > "$spec"
    if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"$reason"* ]]; then
      printf 'failed to discriminate %s\n' "$form" >&2; exit 1
    fi
  done
)

# DONE has independent physical observations. Even two real files with
# identical expected lines cannot establish the wrong producer operand.
(
  root="$tmp/smoke-b-result"
  spec="$root/phases/phase-1.md"
  cp "$tmp/literal" "$spec"
  printf 'work verified\n' > "$root/evidence/other.log"
  for form in direct tee; do
    for operand in smoke-b other; do
      if [[ $form == direct ]]; then
        cmd="true > \"<run-root>/evidence/$operand.log\" 2>&1"
      else
        cmd="set -o pipefail; true 2>&1 | tee \"<run-root>/evidence/$operand.log\""
      fi
      { printf 'IMPLEMENTAUDIT_PHASE_START\n## Mandatory commands\n- %s — coverage: full; capture: <run-root>/evidence/smoke-b.log; expected: output line work verified\n' "$cmd"
        printf 'IMPLEMENTAUDIT_PHASE_VERIFY\nIMPLEMENTAUDIT_PHASE_DONE\nStatus: done\n'
      } > "$spec"
      if [[ $operand == smoke-b ]]; then capture_declaration "$spec"; fi
      before=$(sha256sum "$spec" "$root"/evidence/*.log)
      rc=0
      output=$(bash "$helper" "$root" 2>&1) || rc=$?
      if [[ $operand == smoke-b ]]; then
        [[ $rc == 0 ]] || { echo "$output" >&2; exit 1; }
      else
        [[ $rc == 1 && $output == *'full capture requires real operators'* ]] || { echo "wrong DONE operand decision $rc $output" >&2; exit 1; }
      fi
      [[ $before == "$(sha256sum "$spec" "$root"/evidence/*.log)" ]] || exit 1
    done
  done
)

# A phase that satisfies the indexed filename must also have its DONE
# evidence checked through the physical directory entry on Windows.
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    (
      root="$tmp/case-equivalent"
      cp -R "$tmp/good" "$root"
      mkdir -p "$root/evidence"
      rm "$root/phases/phase-1.md"
      write_capture_phase "$root/phases/Phase-1.MD" done 'evidence/bank.log'
      sed -i 's/expected: exit 0$/expected: output line measured/' "$root/phases/Phase-1.MD"
      printf 'stale\n' > "$root/evidence/bank.log"
      rc=0
      output=$(bash "$helper" "$root" 2>&1) || rc=$?
      [[ $rc == 1 && $output == *'lacks its expected output line'* ]]
      printf 'measured\n' > "$root/evidence/bank.log"
      bash "$helper" "$root"
    )
    ;;
esac

# The retained copy must preserve every required directory, not only
# the normalized final member. No bytes may be borrowed from the original.
(
  copy="$tmp/retained-shape"
  origin="$tmp/logical/.IMPLEMENTAUDIT/runs/example"
  cp -R "$tmp/good" "$copy"
  mkdir -p "$copy/evidence/real" "$origin/evidence"
  printf 'measured\n' > "$copy/evidence/line.log"
  printf 'stale\n' > "$origin/evidence/line.log"
  for name in evidence/line.log evidence/real/../line.log "$origin/evidence/line.log" .IMPLEMENTAUDIT/runs/example/evidence/line.log; do
    write_capture_phase "$copy/phases/phase-1.md" done "$name"
    capture_declaration "$copy/phases/phase-1.md"
    bash "$helper" --retained-run "$origin" "$copy"
  done
  for name in evidence/line.log/ evidence/line.log/. evidence/absent/../line.log evidence/line.log/../line.log; do
    write_capture_phase "$copy/phases/phase-1.md" done "$name"
    rc=0
    output=$(bash "$helper" --retained-run "$origin" "$copy" 2>&1) || rc=$?
    [[ $rc == 1 && $output == *'retained capture'* ]] || { echo "$output" >&2; exit 1; }
  done
  write_capture_phase "$copy/phases/phase-1.md" done evidence/line.log
  sed -i 's/expected: exit 0$/expected: output line measured/' "$copy/phases/phase-1.md"
  capture_declaration "$copy/phases/phase-1.md"
  bash "$helper" --retained-run "$origin" "$copy"
  cp "$tmp/without-declaration.md" "$copy/phases/phase-1.md"
  printf 'measured\n' > "$origin/evidence/line.log"
  printf 'stale\n' > "$copy/evidence/line.log"
  rc=0
  output=$(bash "$helper" --retained-run "$origin" "$copy" 2>&1) || rc=$?
  [[ $rc == 1 && $output == *'lacks its expected output line'* ]]
)

# Evidence subdirectories do not redirect lookup to repository metadata.
(
  root="$tmp/local-path"
  cp -r "$tmp/good" "$root"
  mkdir -p "$root/evidence/.IMPLEMENTAUDIT" "$tmp/.IMPLEMENTAUDIT"
  log=evidence/.IMPLEMENTAUDIT/sample.log
  spec="$root/phases/phase-1.md"
  write_capture_phase "$spec" done "$log"
  helper="$PWD/$helper"
  cd "$tmp"
  printf 'foreign\n' > .IMPLEMENTAUDIT/sample.log
  if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *'declared capture is missing'* ]]; then
    echo 'unrelated evidence satisfied local requirement' >&2; exit 1
  fi
  mv .IMPLEMENTAUDIT/sample.log "$root/$log"
  write_capture_phase "$root/phases/phase-2.md" done "$log"
  if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"duplicate capture"* ]]; then
    echo 'cross-phase duplicate not discriminated' >&2; exit 1
  fi
  mv "$root/phases/phase-2.md" "$tmp/prior-phase.txt"
  capture_declaration "$spec"
  bash "$helper" "$root"
  cp "$tmp/without-declaration.md" "$spec"
  sed -i "/^- true/{p;s@evidence/@$root/evidence/@g;}" "$spec"
  if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *'duplicate capture'* ]]; then
    echo 'absolute capture alias not discriminated' >&2; exit 1
  fi
)

mkdir -p "$tmp/done-capture-missing"
cp -r "$tmp/good/." "$tmp/done-capture-missing/"
write_capture_phase "$tmp/done-capture-missing/phases/phase-1.md" done \
  '<run-root>/evidence/mandatory.log'
if bash "$helper" "$tmp/done-capture-missing" >/dev/null 2>&1; then
  printf 'run-root-validation.test: DONE phase with missing capture must fail\n' >&2
  exit 1
fi

capture_refusal_twin "$tmp/done-capture-missing" missing

mkdir -p "$tmp/legacy-roadmap-done-missing"
cp -r "$tmp/done-capture-missing/." "$tmp/legacy-roadmap-done-missing/"
sed -i '/^Status: done$/d' "$tmp/legacy-roadmap-done-missing/phases/phase-1.md"
sed -i 's/| 1 |  |  | - |  |  |  | open |/| 1 | legacy | owner | - | smoke | smoke | n\/a | focused PASS |/' \
  "$tmp/legacy-roadmap-done-missing/ROADMAP.md"
sed -i '1i| 1 | unrelated numbered row | open |' \
  "$tmp/legacy-roadmap-done-missing/ROADMAP.md"
expect_root_refusal "$tmp/legacy-roadmap-done-missing" 'DONE phase phase-1.md declared capture is missing:'

unheaded='REFUSE ROADMAP.md: line 1: table row without a heading row and a line of dashes above it.'
(
  root="$tmp/lowercase-status"
  cp -r "$tmp/legacy-roadmap-done-missing" "$root"
  sed -i 's/Status/status/g' "$root/ROADMAP.md"
  if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"declared capture is missing"* ]]; then exit 1; fi
  mkdir -p "$root/evidence"
  echo ok > "$root/evidence/mandatory.log"
  expect_root_refusal "$root" "$unheaded"
)

mkdir -p "$tmp/roadmap-complete-semicolon"
cp -r "$tmp/legacy-roadmap-done-missing/." "$tmp/roadmap-complete-semicolon/"
sed -i 's/focused PASS/complete; finalized/' \
  "$tmp/roadmap-complete-semicolon/ROADMAP.md"
expect_root_refusal "$tmp/roadmap-complete-semicolon" 'DONE phase phase-1.md declared capture is missing:'

mkdir -p "$tmp/historical-local-status"
cp -r "$tmp/legacy-roadmap-done-missing/." "$tmp/historical-local-status/"
printf 'Status: FINDINGS_CLOSED_PASS\n' \
  >> "$tmp/historical-local-status/phases/phase-1.md"
expect_root_refusal "$tmp/historical-local-status" 'DONE phase phase-1.md declared capture is missing:'

mkdir -p "$tmp/explicit-nonterminal-status"
cp -r "$tmp/historical-local-status/." "$tmp/explicit-nonterminal-status/"
sed -i 's/Status: FINDINGS_CLOSED_PASS/Status: open/' \
  "$tmp/explicit-nonterminal-status/phases/phase-1.md"
expect_root_refusal "$tmp/explicit-nonterminal-status" "$unheaded"
if [[ -e "$tmp/explicit-nonterminal-status/evidence/mandatory.log" ]]; then exit 1; fi

# Keep the competing issue separate. The numbered plan has a lower-case
# status header. Only a completed phase needs its retained output here.
for state in done open; do
  headed="$tmp/headed-status-$state"
  cp -R "$tmp/good" "$headed"
  cat > "$headed/ROADMAP.md" <<EOF
# Synthetic roadmap

## Scope-creep register

| # | Issue | Location | Recommendation | Status |
|---|---|---|---|---|
| 1 | unrelated numbered row | notes | keep separate | open |

## Phases

| Phase | Objective | Owner/source | Depends on | Smoke A | Smoke B | Review | status |
|---|---|---|---|---|---|---|---|
| 1 | Check the captured line | fixture | none | print | verify | not applicable: synthetic fixture | $state |
EOF
  write_observation_phase "$headed" 1 "$state" evidence/mandatory.log
  test ! -e "$headed/evidence/mandatory.log"
  if [[ $state == done ]]; then
    expect_root_refusal "$headed" 'DONE phase phase-1.md declared capture is missing:'
    mkdir -p "$headed/evidence"
    printf '%s\n' 'producer exit 0' > "$headed/evidence/mandatory.log"
    grep -Fxq 'producer exit 0' "$headed/evidence/mandatory.log"
  fi
  bash "$helper" "$headed"
done

mkdir -p "$tmp/done-capture-blank/evidence"
cp -r "$tmp/good/." "$tmp/done-capture-blank/"
write_capture_phase "$tmp/done-capture-blank/phases/phase-1.md" done \
  '<run-root>/evidence/mandatory.log'
: > "$tmp/done-capture-blank/evidence/mandatory.log"
if bash "$helper" "$tmp/done-capture-blank" >/dev/null 2>&1; then
  printf 'run-root-validation.test: DONE phase with blank capture must fail\n' >&2
  exit 1
fi

capture_refusal_twin "$tmp/done-capture-blank" blank

mkdir -p "$tmp/done-capture-whitespace/evidence"
cp -r "$tmp/good/." "$tmp/done-capture-whitespace/"
write_capture_phase "$tmp/done-capture-whitespace/phases/phase-1.md" done \
  '<run-root>/evidence/mandatory.log'
printf ' \n\t\n' > "$tmp/done-capture-whitespace/evidence/mandatory.log"
if bash "$helper" "$tmp/done-capture-whitespace" >/dev/null 2>&1; then
  printf 'run-root-validation.test: DONE phase with whitespace-only capture must fail\n' >&2
  exit 1
fi

capture_refusal_twin "$tmp/done-capture-whitespace" blank

mkdir -p "$tmp/done-capture-present/evidence"
cp -r "$tmp/good/." "$tmp/done-capture-present/"
write_capture_phase "$tmp/done-capture-present/phases/phase-1.md" done \
  '<run-root>/evidence/mandatory.log'
printf 'producer exit 0\n' > "$tmp/done-capture-present/evidence/mandatory.log"
capture_declaration "$tmp/done-capture-present/phases/phase-1.md"
bash "$helper" "$tmp/done-capture-present" >/dev/null || {
  printf 'run-root-validation.test: DONE phase with nonblank capture must pass\n' >&2
  exit 1
}

mkdir -p "$tmp/repo-relative/.IMPLEMENTAUDIT/runs/example/evidence"
cp -r "$tmp/good/." "$tmp/repo-relative/.IMPLEMENTAUDIT/runs/example/"
write_capture_phase "$tmp/repo-relative/.IMPLEMENTAUDIT/runs/example/phases/phase-1.md" \
  'PASS - focused gates' \
  '../repo-relative/.IMPLEMENTAUDIT/runs/example/evidence/mandatory.log'
printf 'producer exit 0\n' \
  > "$tmp/repo-relative/.IMPLEMENTAUDIT/runs/example/evidence/mandatory.log"
# At every original path and CWD check the qualified spelling first.
# Swap only the phase for a complete capture control, then restore it
# before any of the original foreign-root or alias mutations.
qualified_root="$tmp/repo-relative/.IMPLEMENTAUDIT/runs/example"
cp "$qualified_root/phases/phase-1.md" "$tmp/qualified-phase"
qualified_pair() {
  local dir="$1" file="$1/phases/phase-1.md"
  cmp "$tmp/qualified-phase" "$file" || exit 1
  expect_root_refusal "$dir" 'REFUSE phases/phase-1.md: line 6: "Status" has the value "PASS - focused gates".'
  grep -Fxq 'producer exit 0' "$dir/evidence/mandatory.log" || exit 1
  write_observation_phase "$dir" 1 done '../repo-relative/.IMPLEMENTAUDIT/runs/example/evidence/mandatory.log'
  bash "$repo_root/$helper" "$dir" >/dev/null || exit 1
  cp "$tmp/qualified-phase" "$file" || exit 1
  cmp "$tmp/qualified-phase" "$file" || exit 1
}
qualified_pair "$qualified_root"
(cd "$tmp" || exit 1; qualified_pair repo-relative/.IMPLEMENTAUDIT/runs/example)
(cd "$tmp/repo-relative" || exit 1; qualified_pair .IMPLEMENTAUDIT/runs/example)
spec="$tmp/repo-relative/.IMPLEMENTAUDIT/runs/example/phases/phase-1.md"
sed -i 's@../repo-relative/@../OTHER/@g' "$spec"
if output=$(bash "$helper" "$tmp/repo-relative/.IMPLEMENTAUDIT/runs/example" 2>&1) ||
   [[ $output != *"foreign repository capture"* ]]; then exit 1; fi
sed -i 's@../OTHER/@../repo-relative/@g' "$spec"
# A repository-relative spelling names only the selected run.
mkdir -p "$tmp/repo-relative/.IMPLEMENTAUDIT/runs/other/evidence"
printf 'producer exit 0\n' > "$tmp/repo-relative/.IMPLEMENTAUDIT/runs/other/evidence/mandatory.log"
sed -i 's@runs/example/evidence@runs/other/evidence@g' "$spec"
if output=$(bash "$helper" "$tmp/repo-relative/.IMPLEMENTAUDIT/runs/example" 2>&1) ||
   [[ $output != *"foreign run capture"* ]]; then
  printf 'run-root-validation.test: sibling run capture must fail as a foreign read\n%s\n' "$output" >&2
  exit 1
fi
sed -i 's@runs/other/evidence@runs/example/evidence@g' "$spec"
# A run-relative spelling of a sibling run crosses the same boundary.
sed -i 's@../repo-relative/.IMPLEMENTAUDIT/runs/example/evidence@../other/evidence@g' "$spec"
if output=$(bash "$helper" "$tmp/repo-relative/.IMPLEMENTAUDIT/runs/example" 2>&1) ||
   [[ $output != *"foreign run capture"* ]]; then
  printf 'run-root-validation.test: run-relative sibling capture must fail as a foreign run\n%s\n' "$output" >&2
  exit 1
fi
sed -i 's@../other/evidence@../repo-relative/.IMPLEMENTAUDIT/runs/example/evidence@g' "$spec"
qualified_pair "$qualified_root"
# A link at the capture or above it inside the run reads somewhere else.
(
  root="$tmp/repo-relative/.IMPLEMENTAUDIT/runs/example"
  outside="$tmp/repo-relative/outside"
  mkdir "$outside"
  mv "$root/evidence/mandatory.log" "$outside/mandatory.log"
  if ln -s "$outside/mandatory.log" "$root/evidence/mandatory.log" 2>/dev/null && [ -L "$root/evidence/mandatory.log" ]; then
    if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"aliased capture"* ]]; then
      printf 'linked capture file admitted\n%s\n' "$output" >&2; exit 1
    fi
    rm "$root/evidence/mandatory.log"; rmdir "$root/evidence"
    ln -s "$outside" "$root/evidence"
    [ -L "$root/evidence" ] || exit 1
    if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"aliased capture"* ]]; then
      printf 'linked capture directory admitted\n%s\n' "$output" >&2; exit 1
    fi
    rm "$root/evidence"; mkdir "$root/evidence"
    # A parent segment behind a link leaves the run while its spelling stays inside.
    mkdir "$outside/sub"; ln -s "$outside/sub" "$root/evidence/via"
    [ -L "$root/evidence/via" ] || exit 1
    sed -i 's@evidence/mandatory.log@evidence/via/../mandatory.log@g' "$spec"
    if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"aliased capture"* ]]; then
      printf 'parent segment behind a link admitted\n%s\n' "$output" >&2; exit 1
    fi
    sed -i 's@evidence/via/../mandatory.log@evidence/mandatory.log@g' "$spec"
    rm "$root/evidence/via"; rmdir "$outside/sub"
    # A linked phase file, linked phases/ directory, or linked phases/ subdir is refused, not skipped.
    cp "$outside/mandatory.log" "$root/evidence/mandatory.log"
    mv "$spec" "$outside/phase-1.md"; ln -s "$outside/phase-1.md" "$spec"
    [ -L "$spec" ] || exit 1
    if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"aliased phase"* ]]; then
      printf 'linked phase file admitted\n%s\n' "$output" >&2; exit 1
    fi
    rm "$spec"; mv "$outside/phase-1.md" "$spec"
    mv "$root/phases" "$outside/phases"; ln -s "$outside/phases" "$root/phases"
    [ -L "$root/phases" ] || exit 1
    if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"aliased phase"* ]]; then
      printf 'linked phases directory admitted\n%s\n' "$output" >&2; exit 1
    fi
    rm "$root/phases"; mv "$outside/phases" "$root/phases"
    mkdir "$outside/subphases"; ln -s "$outside/subphases" "$root/phases/sub"
    [ -L "$root/phases/sub" ] || exit 1
    if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"aliased phase"* ]]; then
      printf 'linked phases subdirectory admitted\n%s\n' "$output" >&2; exit 1
    fi
    rm "$root/phases/sub"; rmdir "$outside/subphases"; rm "$root/evidence/mandatory.log"
  else
    rm -f "$root/evidence/mandatory.log"
    printf 'run-root-validation.test: NOTE link controls not run: this platform creates no symbolic link here\n' >&2
  fi
  # A second name for the capture file is an alias as well.
  if ln "$outside/mandatory.log" "$root/evidence/mandatory.log" 2>/dev/null; then
    "${py_cmd[@]}" -c 'import os,sys; a,b=map(os.stat,sys.argv[1:]); assert os.path.samestat(a,b) and a.st_nlink>1' "$outside/mandatory.log" "$root/evidence/mandatory.log" || exit 1
    if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"aliased capture"* ]]; then
      printf 'hard-linked capture admitted\n%s\n' "$output" >&2; exit 1
    fi
    rm "$root/evidence/mandatory.log"
    cp "$outside/mandatory.log" "$root/evidence/mandatory.log"
    ln "$spec" "$outside/phase-hardlink.md"
    "${py_cmd[@]}" -c 'import os,sys; a,b=map(os.stat,sys.argv[1:]); assert os.path.samestat(a,b) and a.st_nlink>1' "$spec" "$outside/phase-hardlink.md" || exit 1
    if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"aliased phase"* ]]; then
      printf 'hard-linked phase file admitted\n%s\n' "$output" >&2; exit 1
    fi
    rm "$outside/phase-hardlink.md" "$root/evidence/mandatory.log"
  else
    printf 'run-root-validation.test: NOTE hard-link control not run: this platform creates no hard link here\n' >&2
  fi
  mv "$outside/mandatory.log" "$root/evidence/mandatory.log"
  qualified_pair "$root"
  # A parent segment in the run root spelling never turns a contained
  # capture into a foreign one. Canonical selection refuses that spelling
  # first wherever it owns the ancestry walk.
  if ! output=$(bash "$helper" "$root/../other/../example" 2>&1) &&
     [[ $output != *"lexical path alias"* || $output == *"unsupported external read dependency"* ]]; then
    printf 'parent segment in the run root misjudged a contained capture\n%s\n' "$output" >&2; exit 1
  fi
)
rm "$tmp/repo-relative/.IMPLEMENTAUDIT/runs/example/evidence/mandatory.log"
expect_root_refusal "$qualified_root" 'DONE phase phase-1.md declared capture is missing:'
write_observation_phase "$qualified_root" 1 done '../repo-relative/.IMPLEMENTAUDIT/runs/example/evidence/mandatory.log'
expect_root_refusal "$qualified_root" 'DONE phase phase-1.md declared capture is missing:'
cp "$tmp/qualified-phase" "$qualified_root/phases/phase-1.md"

mkdir -p "$tmp/unresolved-variable"
cp -r "$tmp/good/." "$tmp/unresolved-variable/"
write_capture_phase "$tmp/unresolved-variable/phases/phase-1.md" done \
  '$EVIDENCE_ROOT/legacy.log'
capture_declaration "$tmp/unresolved-variable/phases/phase-1.md"
bash "$helper" "$tmp/unresolved-variable" >/dev/null || {
  printf 'run-root-validation.test: unresolved legacy capture variable must remain compatible\n' >&2
  exit 1
}
cp "$tmp/without-declaration.md" "$tmp/unresolved-variable/phases/phase-1.md"

# Quote removal must not convert a literal filename into a legacy
# variable reference. Reject missing and blank files before positive credit.
(
  root="$tmp/unresolved-variable"
  path='$EVIDENCE_ROOT/legacy.log'
  mkdir -p "$root/"'$EVIDENCE_ROOT'
  spec="$root/phases/phase-1.md"
  sed -i "s@true > [^ ]*@true > '$path'@" "$spec"
  if bash "$helper" "$root" >/dev/null 2>&1; then exit 1; fi
  capture_refusal_twin "$root" missing
  printf '   \n' > "$root/$path"
  if bash "$helper" "$root" >/dev/null 2>&1; then exit 1; fi
  capture_refusal_twin "$root" blank
  printf 'verified\n' > "$root/$path"
  capture_declaration "$spec"
  bash "$helper" "$root"
)

# The historical exemption follows the recorder role, with or without a
# coverage field. An argument, input or descriptor copy stays literal.
(
  root="$tmp/historical-role"
  path='$EVIDENCE_ROOT/legacy.log'
  mkdir -p "$root"
  cp -r "$tmp/good/." "$root/"
  spec="$root/phases/phase-1.md"
  row() {
    printf '%s\n' IMPLEMENTAUDIT_PHASE_START '## Mandatory commands' \
      "- $1 — property: structural; scope: fixture; capture: $path; expected: exit 0" \
      IMPLEMENTAUDIT_PHASE_VERIFY IMPLEMENTAUDIT_PHASE_DONE 'Status: done' > "$spec"
  }
  for command in "check > $path 2>&1" "check >> $path 2>&1" "check &> $path" \
                 "check <<< input > $path 2>&1" "check > $path 2>&1 <<< input" \
                 "check >| $path 2>&1" "check 1> $path 2>&1" "check >& $path" \
                 "set -o pipefail; check 2>&1 | tee -a \"$path\""; do
    row "$command" || exit 1
    capture_declaration "$spec"
    bash "$helper" "$root" >/dev/null || { printf 'historical recorder refused: %s\n' "$command" >&2; exit 1; }
  done
  # An incomplete redirect after the file proves no recorder either.
  for command in "check $path" "check < $path" "check <& $path" "check 2>& $path" check \
                 "check 2>&1 | time -o \"$path\" tee evidence/other.log" "check > $path >" "check > $path 2>" \
                 "check > $path > 2>&1" "check > $path > >" "check > $path 2> >&1"; do
    row "$command" || exit 1
    if bash "$helper" "$root" >/dev/null 2>&1; then printf 'literal lookup bypassed: %s\n' "$command" >&2; exit 1; fi
    capture_refusal_twin "$root" missing
  done
  # Either separator leaves the evidence directory for an expected line.
  printf '%s\n' IMPLEMENTAUDIT_PHASE_START '## Mandatory commands' \
    '- check — property: structural; scope: fixture; capture: evidence/..\STATE.md; expected: output line verified' \
    IMPLEMENTAUDIT_PHASE_VERIFY IMPLEMENTAUDIT_PHASE_DONE 'Status: done' > "$spec"
  if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"canonical run-local evidence"* ]]; then
    printf 'backslash parent segment admitted\n%s\n' "$output" >&2; exit 1
  fi
  mkdir -p "$root/"'$EVIDENCE_ROOT'
  printf 'verified\n' > "$root/$path"
  for command in "check $path" "check < $path" check; do
    row "$command" || exit 1
    capture_declaration "$spec"
    bash "$helper" "$root" >/dev/null || { printf 'literal file refused: %s\n' "$command" >&2; exit 1; }
  done
) || {
  printf 'run-root-validation.test: historical recorder role must decide the unresolved exemption\n' >&2
  exit 1
}

mkdir -p "$tmp/open-capture-missing"
cp -r "$tmp/good/." "$tmp/open-capture-missing/"
write_capture_phase "$tmp/open-capture-missing/phases/phase-1.md" open \
  '<run-root>/evidence/mandatory.log'
bash "$helper" "$tmp/open-capture-missing" >/dev/null || {
  printf 'run-root-validation.test: open phase capture must not resolve early\n' >&2
  exit 1
}

mkdir -p "$tmp/blank-planning-artifact"
cp -r "$tmp/good/." "$tmp/blank-planning-artifact/"
: > "$tmp/blank-planning-artifact/tools.md"
if bash "$helper" "$tmp/blank-planning-artifact" >/dev/null 2>&1; then
  printf 'run-root-validation.test: blank required planning artifact must fail\n' >&2
  exit 1
fi

mkdir -p "$tmp/whitespace-planning-artifact"
cp -r "$tmp/good/." "$tmp/whitespace-planning-artifact/"
printf ' \n\t\n' > "$tmp/whitespace-planning-artifact/tools.md"
if bash "$helper" "$tmp/whitespace-planning-artifact" >/dev/null 2>&1; then
  printf 'run-root-validation.test: whitespace-only planning artifact must fail\n' >&2
  exit 1
fi

mkdir -p "$tmp/template-only-done"
cp -r "$tmp/good/." "$tmp/template-only-done/"
sed -i 's/| Status | open |/| Status | DONE |/' \
  "$tmp/template-only-done/STATE.md"
sed -i 's#| `<run-root>/tools.md` | open |#| `<run-root>/tools.md` | complete |#' \
  "$tmp/template-only-done/STATE.md"
for f in ROADMAP.md THINKING.md sidecars.md context.md; do
  printf '\nfixture populated\n' >> "$tmp/template-only-done/$f"
done
sed -i '/^## Runtime artifacts/a ~~~\n| `<run-root>/tools.md` | open | |\n~~~' "$tmp/template-only-done/STATE.md"
template_output="$(bash "$helper" "$tmp/template-only-done" 2>&1 || true)"
if ! grep -Fq 'planning artifact remains an unfilled template at DONE: tools.md' \
  <<<"$template_output"; then
  printf 'run-root-validation.test: DONE root must reject an unfilled tools template\n' >&2
  exit 1
fi

# 2. An invented Status token must fail.
mkdir -p "$tmp/badstatus"
cp -r "$tmp/good/." "$tmp/badstatus/"
"${py_cmd[@]}" - "$tmp/badstatus/STATE.md" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1])
p.write_text(p.read_text(encoding="utf-8").replace("| Status | open |", "| Status | mostly-done |"), encoding="utf-8")
PY
if bash "$helper" "$tmp/badstatus" >/dev/null 2>&1; then
  printf 'run-root-validation.test: expected invented status token to fail\n' >&2
  exit 1
fi

# 3. A missing Andon log section must fail.
mkdir -p "$tmp/noandon"
cp -r "$tmp/good/." "$tmp/noandon/"
"${py_cmd[@]}" - "$tmp/noandon/STATE.md" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1])
p.write_text(p.read_text(encoding="utf-8").replace("## Andon log", "## Renamed log"), encoding="utf-8")
PY
if bash "$helper" "$tmp/noandon" >/dev/null 2>&1; then
  printf 'run-root-validation.test: expected missing Andon log to fail\n' >&2
  exit 1
fi

# 4. Missing STATE.md must fail.
mkdir -p "$tmp/empty"
if bash "$helper" "$tmp/empty" >/dev/null 2>&1; then
  printf 'run-root-validation.test: expected empty run root to fail\n' >&2
  exit 1
fi

# 5. Occurrence linkage (#5). The eight-cell separator alone is also
# a prefix of the ten-cell instruction separator. Replace the pair only.
"${py_cmd[@]}" - "$tmp" <<'PY'
import shutil, sys
from pathlib import Path

work = Path(sys.argv[1])
source = (work / "good/STATE.md").read_bytes()
header = (b"\n| # | Occ | Phase | Class | Abnormality | Countermeasure | Rerun evidence | Outcome |\n"
          b"|---|---|---|---|---|---|---|---|\n")
legacy = (b"\n| # | Phase | Class | Abnormality | Countermeasure | Rerun evidence | Outcome |\n"
          b"|---|---|---|---|---|---|---|\n")
if source.count(header) != 1:
    raise SystemExit("expected exactly one complete Andon header and separator")
before, after = source.split(header)
first = b"| 1 | o1 | 2 | failed-criterion | dup landing gate | dedupe | rerun gate | resolved |"
second = b"| 2 | o1 | 2 | evidence-mismatch | zero machine rows | regenerate | rerun extract | resolved |"
cases = {
    "legacy": legacy,
    "plural": header + first + b"\n" + second + b"\n",
    "noocc": header + first.replace(b"| o1 |", b"|  |", 1) + b"\n",
    "surplus": header + first + b" extra |\n",
    "multiclass": header + b"| 1 | o1 | 2 | failed-criterion, regression | two defects one row | c | r | resolved |\n",
}
for name, table in cases.items():
    root = work / name
    shutil.copytree(work / "good", root)
    state = root / "STATE.md"
    if state.read_bytes() != source:
        raise SystemExit(f"{name}: unexpected source STATE")
    state.write_bytes(before + table + after)
    # Preserve the two old adverse whole inputs as separate controls. Only
    # these historical twins include the unintended second insertion.
    if name in ("noocc", "multiclass"):
        other = (b"\n| Instr | Reference | Kind | Authority | Subject | Issued epoch | Status | Status evidence | Supersedes/by | Scope end |\n"
                 b"|---|---|---|---|---|---|---|---|---|---|\n")
        if after.count(other) != 1:
            raise SystemExit("historical Andon control needs the original instruction table")
        row = table[len(header):].rstrip(b"\n")
        rule = header.splitlines()[-1]
        broken = other.replace(rule, rule + b"\n" + row, 1)
        previous = after.replace(other, broken, 1)
        prior = work / (name + "-original")
        shutil.copytree(work / "good", prior)
        (prior / "STATE.md").write_bytes(before + table + previous)
PY

expect_andon_refusal() {
  local name="$1" reason="$2" rc=0
  bash "$helper" "$tmp/$name" 2>"$tmp/$name.err" || rc=$?
  cat "$tmp/$name.err" >&2
  if [[ $rc != 1 ]] || ! grep -Fxq "validate-run-root: ERROR: $reason" "$tmp/$name.err"; then
    printf 'run-root-validation.test: %s expected exit 1 and %s, got exit %s\n' "$name" "$reason" "$rc" >&2
    exit 1
  fi
}

# 5a. A LEGACY Andon table (no Occ column) remains valid and resumable.
bash "$helper" "$tmp/legacy" \
  || { printf 'run-root-validation.test: legacy Andon table must stay valid\n' >&2; exit 1; }

# 5b. A new-format table with linked plural rows (shared Occ id) passes.
bash "$helper" "$tmp/plural" \
  || { printf 'run-root-validation.test: linked plural rows must pass\n' >&2; exit 1; }

# 5c. A new-format row with an EMPTY Occ id fails (linkage required).
expect_andon_refusal noocc 'STATE.md Andon log rows missing an Occ occurrence id: 1'
expect_andon_refusal noocc-original 'STATE.md Andon log rows missing an Occ occurrence id: 1'
# An extra cell fails independently, with a populated occurrence ID.
expect_andon_refusal surplus 'malformed Andon record row: expected exact durable log row'

# 6. Occurrence resolution + residual dispositions (#6).
res_case() {  # name, occurrence-line, residual-rows, expectation(pass|fail)
  local name="$1" occ="$2" rows="$3" expect="$4"
  mkdir -p "$tmp/$name"
  cp -r "$tmp/good/." "$tmp/$name/"
  RES_OCC="$occ" RES_ROWS="$rows" "${py_cmd[@]}" - "$tmp/$name/STATE.md" <<'PY'
import os, sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
s = s.replace("Occurrence resolution: not-applicable",
              "Occurrence resolution: " + os.environ["RES_OCC"])
s = s.replace("| Residual | Consequential | Disposition | Owner / policy ref | Evidence |\n|---|---|---|---|---|",
              "| Residual | Consequential | Disposition | Owner / policy ref | Evidence |\n|---|---|---|---|---|\n" + os.environ["RES_ROWS"])
p.write_text(s, encoding="utf-8")
PY
  if [ "$expect" = pass ]; then
    bash "$helper" "$tmp/$name" >/dev/null \
      || { printf 'run-root-validation.test: %s expected PASS\n' "$name" >&2; exit 1; }
  else
    if bash "$helper" "$tmp/$name" >/dev/null 2>&1; then
      printf 'run-root-validation.test: %s expected FAIL\n' "$name" >&2; exit 1
    fi
  fi
}

# 6a. Quarantined artifact, cause unresolved: valid partial state — no
# failure classification (containment + residual rows with dispositions).
res_case res_partial "partially-resolved" \
"| broken artifact quarantined; cause open (2 candidates: race, stale cache) | yes | deferred | owner backlog | quarantine dir |" pass

# 6b. Owner-transferred residual permits closure bookkeeping.
res_case res_transfer "partially-resolved" \
"| flaky lane ownership | yes | transferred | ops-team (named) | handoff note |" pass

# 6c. Risk-accepted residual with policy reference is valid.
res_case res_risk "partially-resolved" \
"| legacy CRLF drift | no | risk-accepted | policy: repo-hygiene-v2 | ledger row 9 |" pass

# 6d. An invalid disposition token fails (e.g. 'resolved-ish').
res_case res_bad "partially-resolved" \
"| mystery crash | yes | resolved-ish | - | - |" fail

# 6e. An invented occurrence-resolution token fails.
res_case res_badocc "mostly-resolved" "" fail

# 5d. A new-format row with comma-separated classes fails: one class per
# row is what makes Occ linkage meaningful — plural defects record one
# row per class sharing an Occ id, never a multi-class cell (Fable
# review of PR #26).
expect_andon_refusal multiclass 'STATE.md Andon log rows with a non-single-token Class: 1'
expect_andon_refusal multiclass-original 'STATE.md Andon log rows with a non-single-token Class: 1'

# 6f. A transferred residual with NO receiving owner fails — a transfer
# nobody receives silently evaporates (Fable review of PR #27).
res_case res_noowner "partially-resolved" \
"| lane handoff | yes | transferred | - | note |" fail

# 6g. A risk-accepted residual with no policy/authority reference fails.
res_case res_nopolicy "partially-resolved" \
"| crlf drift | no | risk-accepted |  | row 9 |" fail

# 6h. Control: axes stay independent — an UNRESOLVED occurrence with a
# properly dispositioned consequential residual remains a valid state.
res_case res_axes "unresolved" \
"| open cause | yes | deferred | owner backlog | ledger |" pass

# #87: concurrent mutation is one owner-authorized residual disposition. An
# unknown near-miss stays red.
res_case res_concurrent "partially-resolved" \
"| finding moved under review | yes | SUPERSEDED_BY_CONCURRENT_MUTATION | phase re-anchor | closure receipt |" pass
res_case res_concurrent_bad "partially-resolved" \
"| finding moved under review | yes | SUPERSEDED_BY_OTHER_MUTATION | phase re-anchor | closure receipt |" fail

# #87 canonical identity row. Legacy roots need no row. A requested/actual
# mismatch requires both transport Andon evidence and unbound claims.
identity_case() { # name, row, add-andon, expectation
  local name="$1" row="$2" add_andon="$3" expect="$4"
  mkdir -p "$tmp/$name"
  cp -r "$tmp/good/." "$tmp/$name/"
  printf '%s\n' "$row" >> "$tmp/$name/STATE.md"
  if [ "$add_andon" != no ]; then
    ANDON_EVENT="$add_andon" "${py_cmd[@]}" - "$tmp/$name/STATE.md" <<'PY'
import os, sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
s = s.replace("|---|---|---|---|---|---|---|---|",
              "|---|---|---|---|---|---|---|---|\n"
              "| 87 | o87 | 1 | transport-infrastructure | " + os.environ.get("ABNORMALITY", "model substitution") +
              " | bind claims | " + os.environ.get("EVIDENCE_PREFIX", "host-event:") + os.environ["ANDON_EVENT"] + " | resolved |", 1)
p.write_text(s, encoding="utf-8")
PY
  fi
  if [ "$expect" = pass ]; then
    bash "$helper" "$tmp/$name" >/dev/null \
      || { printf 'run-root-validation.test: %s expected PASS\n' "$name" >&2; exit 1; }
  elif bash "$helper" "$tmp/$name" >/dev/null 2>&1; then
    printf 'run-root-validation.test: %s expected FAIL\n' "$name" >&2; exit 1
  fi
}
identity_case identity_equal \
  'model-identity: requested_model: fable | actual_model: fable | evidence: self-report | claims: bound' no pass
identity_case identity_unbound_missing_andon \
  'model-identity: requested_model: fable | actual_model: opus | evidence: host-event:G0001 | claims: IDENTITY_UNBOUND' no fail
identity_case identity_unbound \
  'model-identity: requested_model: fable | actual_model: opus | evidence: host-event:G0001 | claims: IDENTITY_UNBOUND' G0001 pass
identity_case identity_unbound_wrong_event \
  'model-identity: requested_model: fable | actual_model: opus | evidence: host-event:missing-G0001 | claims: IDENTITY_UNBOUND' G0001 fail
self_mismatch='model-identity: requested_model: fable | actual_model: opus | evidence: self-report | claims: IDENTITY_UNBOUND'
EVIDENCE_PREFIX='' ABNORMALITY='formatter timed out' identity_case unrelated_self "$self_mismatch" self-report fail
EVIDENCE_PREFIX='' ABNORMALITY='model substitution: fable -> opus' identity_case matched_self "$self_mismatch" self-report pass
EVIDENCE_PREFIX='' ABNORMALITY='model substitution: opus -> fable' identity_case reversed_self "$self_mismatch" self-report fail
identity_case identity_mismatch_bound \
  'model-identity: requested_model: fable | actual_model: opus | evidence: host-event:G0001 | claims: bound' G0001 fail
identity_case identity_malformed \
  'model-identity: requested: fable | actual: fable | evidence: self-report | claims: bound' no fail

# 7. Run-root self-enforcement and micro-run mode (#90).
fixture_root="fixtures/run-root"

# 7a. A declared micro root passes only under --micro.
bash "$helper" --micro "$fixture_root/micro-conformant/root" >/dev/null || {
  printf 'run-root-validation.test: micro-conformant expected PASS under --micro\n' >&2
  exit 1
}
if bash "$helper" "$fixture_root/micro-conformant/root" >/dev/null 2>&1; then
  printf 'run-root-validation.test: micro-conformant must fail full validation\n' >&2
  exit 1
fi
if bash "$helper" --micro "$fixture_root/micro-no-sentinel/root" >/dev/null 2>&1; then
  printf 'run-root-validation.test: micro root without .claimed must fail\n' >&2
  exit 1
fi

# 7b. A micro root cannot carry phased-dispatch artifacts.
if bash "$helper" --micro "$fixture_root/micro-with-phase-specs/root" >/dev/null 2>&1; then
  printf 'run-root-validation.test: micro root with phase specs must fail\n' >&2
  exit 1
fi
# A link named as a phase spec is one too, and any link is extra payload.
# The same root with no link passes first.
(
  root="$tmp/micro-link/root"
  mkdir -p "$tmp/micro-link" "$tmp/micro-link-out"
  cp -r "$fixture_root/micro-conformant/root" "$root"
  bash "$helper" --micro "$root" >/dev/null || { printf 'micro copy refused\n' >&2; exit 1; }
  printf 'IMPLEMENTAUDIT_PHASE_START\n' > "$tmp/micro-link-out/phase-1.md"
  mkdir "$root/phases"
  if ln -s "$tmp/micro-link-out/phase-1.md" "$root/phases/phase-1.md" 2>/dev/null && [ -L "$root/phases/phase-1.md" ]; then
    if output=$(bash "$helper" --micro "$root" 2>&1) || [[ $output != *"micro root contains phase specs"* ]]; then
      printf 'linked phase spec admitted in a micro root\n%s\n' "$output" >&2; exit 1
    fi
    rm "$root/phases/phase-1.md"; rmdir "$root/phases"
    ln -s "$tmp/micro-link-out/phase-1.md" "$root/notes.md"
    if output=$(bash "$helper" --micro "$root" 2>&1) || [[ $output != *"undeclared extra payload"* ]]; then
      printf 'linked payload admitted in a micro root\n%s\n' "$output" >&2; exit 1
    fi
  else
    printf 'run-root-validation.test: NOTE micro-root link controls not run: this platform creates no symbolic link here\n' >&2
  fi
) || {
  printf 'run-root-validation.test: a link in a micro root must be refused\n' >&2
  exit 1
}
if bash "$helper" --micro "$fixture_root/micro-with-roadmap-phase-table/root" >/dev/null 2>&1; then
  printf 'run-root-validation.test: micro root with ROADMAP phase table must fail\n' >&2
  exit 1
fi
if bash "$helper" --micro "$fixture_root/micro-with-stage62-disposition/root" >/dev/null 2>&1; then
  printf 'run-root-validation.test: micro root with cold-review disposition must fail\n' >&2
  exit 1
fi
for stage_label in 'Stage 6.i' 'Stage 6.2'; do
  stage_root="$tmp/micro-${stage_label// /-}"
  cp -R "$fixture_root/micro-conformant/root" "$stage_root"
  sed -i "/^AUDIT_COMPLETE$/i $stage_label: PASS" "$stage_root/STATE.md"
  if bash "$helper" --micro "$stage_root" >/dev/null 2>&1; then
    printf 'run-root-validation.test: micro root accepted %s disposition\n' "$stage_label" >&2
    exit 1
  fi
done

# 7c. A sentinel-vs-artifact mismatch is diagnosed as drift.
if drift_output="$(bash "$helper" "$fixture_root/claimed-then-drifted/root" 2>&1)"; then
  printf 'run-root-validation.test: claimed-then-drifted must fail\n' >&2
  exit 1
fi
printf '%s\n' "$drift_output" | grep -qi 'drift' || {
  printf 'run-root-validation.test: drift failure did not name drift\n' >&2
  exit 1
}

# 7d. Legacy roots without .claimed preserve v0.3.2 behavior.
bash "$helper" "$fixture_root/no-sentinel-legacy/root" >/dev/null || {
  printf 'run-root-validation.test: no-sentinel legacy root must stay valid\n' >&2
  exit 1
}

# 7e. Newly claimed roots refuse undeclared sibling concurrency.
if sibling_output="$(bash "$helper" --micro "$fixture_root/sibling-unmarked/root" 2>&1)"; then
  printf 'run-root-validation.test: undispositioned sibling must fail\n' >&2
  exit 1
fi
printf '%s\n' "$sibling_output" | grep -Fq 'old-root' || {
  printf 'run-root-validation.test: sibling failure did not list old-root\n' >&2
  exit 1
}

# 7f. A valid sibling disposition cannot fill an empty current Andon log.
expect_micro_refusal() {
  local root="$1" reason="$2" rc=0 message
  message=$(bash "$helper" --micro "$root" 2>&1) || rc=$?
  if [[ $rc != 1 || $message != *"$reason"* || $message == *"validate-run-root: ok"* ]]; then
    printf 'run-root-validation.test: expected micro refusal %s for %s, got %s: %s\n' "$reason" "$root" "$rc" "$message" >&2
    exit 1
  fi
}
rowless_reason='NOTHING TO CHECK: STATE.md has no Andon row'
for sibling_case in sibling-dispositioned sibling-declared-parallel; do
  expect_micro_refusal "$fixture_root/$sibling_case/root" "$rowless_reason"
  cp -R "$fixture_root/$sibling_case" "$tmp/$sibling_case"
  # Keep the original claim timestamp and peer. Supply the one-row STATE only.
  cmp "$fixture_root/$sibling_case/root/STATE.md" "$tmp/$sibling_case/root/STATE.md"
  sed '7d' "$fixture_root/micro-conformant/root/STATE.md" | cmp - "$tmp/$sibling_case/root/STATE.md"
  cp "$fixture_root/micro-conformant/root/STATE.md" "$tmp/$sibling_case/root/STATE.md"
done
bash "$helper" --micro "$tmp/sibling-dispositioned/root" >/dev/null || {
  printf 'run-root-validation.test: dispositioned sibling expected PASS\n' >&2
  exit 1
}
bash "$helper" --micro "$tmp/sibling-declared-parallel/root" >/dev/null || {
  printf 'run-root-validation.test: declared-parallel sibling expected PASS\n' >&2
  exit 1
}

cp -R "$fixture_root/sibling-declared-parallel" "$tmp/parallel"
peer="$tmp/parallel/old-root/STATE.md"
printf '~~~~sample\nPARALLEL: example only\n~~~\nAUDIT_COMPLETE\n~~~~\n' >"$peer"
if output=$(bash "$helper" --micro "$tmp/parallel/root" 2>&1) || [[ $output != *"undispositioned sibling: old-root"* ]]; then
  echo "illustrative sibling marker not discriminated: $output" >&2
  exit 1
fi
printf 'PARALLEL:   \t\nSUPERSEDED_BY:   \n' >>"$peer"
if output=$(bash "$helper" --micro "$tmp/parallel/root" 2>&1) || [[ $output != *"undispositioned sibling: old-root"* ]]; then
  echo "blank sibling reason not discriminated: $output" >&2
  exit 1
fi
printf 'PARALLEL: independent objective authorized by owner\n' >>"$peer"
expect_micro_refusal "$tmp/parallel/root" "$rowless_reason"
sed '7d' "$fixture_root/micro-conformant/root/STATE.md" | cmp - "$tmp/parallel/root/STATE.md"
cp "$fixture_root/micro-conformant/root/STATE.md" "$tmp/parallel/root/STATE.md"
bash "$helper" --micro "$tmp/parallel/root"

for reason in blank explicit; do
  parent="$tmp/claim-$reason"
  mkdir -p "$parent/runs/old-root"
  cp "$peer" "$parent/runs/old-root/STATE.md"
  if [[ $reason == blank ]]; then sed -i '$d' "$parent/runs/old-root/STATE.md"; fi
  (cd "$parent" && IMPLEMENTAUDIT_BASE=runs bash "$repo_root/skills/implementaudit/scripts/claim-run.sh" 'parallel reason') 2>"$parent/warnings"
  if grep -Fq 'undispositioned sibling root: runs/old-root' "$parent/warnings"; then
    [[ $reason == blank ]] || exit 1
  elif [[ $reason == blank ]]; then
    echo "missing warning for blank sibling reason" >&2
    exit 1
  fi
done

# 7g. Transcript-only closure is not on-disk terminal evidence.
if bash "$helper" --micro "$fixture_root/terminal-marker-transcript-only/root" >/dev/null 2>&1; then
  printf 'run-root-validation.test: micro root without terminal marker must fail\n' >&2
  exit 1
fi

# 8. Mechanical second-order recurrence trigger (#91).
if recurrence_output="$(bash "$helper" --micro "$fixture_root/recurrence-3-same-class-same-file/root" 2>&1)"; then
  printf 'run-root-validation.test: recurring class on one owner/source must require a decision\n' >&2
  exit 1
fi
printf '%s\n' "$recurrence_output" | grep -Fq 'Mechanism-replacement decision:' || {
  printf 'run-root-validation.test: recurrence failure did not name the required decision\n' >&2
  exit 1
}

cp -r "$fixture_root/recurrence-3-with-continue-decision/root" "$tmp/fenced-decision"
sed -i '/^Mechanism-replacement decision:/{i ~~~
a ~~~
}' "$tmp/fenced-decision/STATE.md"
if output=$(bash "$helper" --micro "$tmp/fenced-decision" 2>&1) || [[ $output != *"Mechanism-replacement decision:"* ]]; then
  echo "illustrative recurrence decision was not discriminated" >&2
  exit 1
fi
if output=$(bash "$helper" --ledger "$tmp/fenced-decision/STATE.md" 2>&1) || [[ $output != *"Mechanism-replacement decision:"* ]]; then
  echo "direct ledger counted illustrative decision" >&2
  exit 1
fi
sed 's/^| 3 /  | 3 /' "$fixture_root/recurrence-3-same-class-same-file/root/STATE.md" > "$tmp/indented.md"
if output=$(bash "$helper" --ledger "$tmp/indented.md" 2>&1) || [[ $output != *"Mechanism-replacement decision:"* ]]; then
  echo "indented occurrence was lost" >&2
  exit 1
fi
sed $'s/^| 3 /\xc2\xa0| 3 /' "$fixture_root/recurrence-3-same-class-same-file/root/STATE.md" > "$tmp/unicode-row.md"
if output=$(bash "$helper" --ledger "$tmp/unicode-row.md" 2>&1) || [[ $output != *"Mechanism-replacement decision:"* ]]; then
  echo "Unicode-indented occurrence was lost" >&2
  exit 1
fi
sed $'/^| 3 /i \xc2\xa0## Notes' "$fixture_root/recurrence-3-same-class-same-file/root/STATE.md" > "$tmp/pseudo-heading.md"
if output=$(bash "$helper" --ledger "$tmp/pseudo-heading.md" 2>&1) || [[ $output != *"Mechanism-replacement decision:"* ]]; then
  echo "Unicode row padding must not introduce a section" >&2
  exit 1
fi
for boundary in $'\r' $'\xe2\x80\xa8'; do
  sed "s/^| # | Occ |/${boundary}| # | Occ |/" "$fixture_root/direct-ledger-substrate/trigger-no-decision.md" > "$tmp/mixed-header.md"
  if output=$(bash "$helper" --ledger "$tmp/mixed-header.md" 2>&1) || [[ $output != *"Mechanism-replacement decision:"* ]]; then
    echo "mixed line boundary lost the Andon header" >&2
    exit 1
  fi
done
for update in 'pending; prior-owner/source=eval/third.py | - | open (rerun pending)' \
              'repair; owner/source=eval/third.py | | ' \
              'repair; owner/source=eval//shared.py | checked | resolved' \
              $'repair; owner/source=eval/third.py | `\xc2\xa0` | resolved' \
              $'repair; owner/source=eval/third.py | \xc2\xa0 | resolved' \
              'repair; owner/source=eval/./shared.py | checked | resolved'; do
  sed "/^| 3 |/a | 4 | o3 | direct | regression | note | $update |" \
    "$fixture_root/direct-ledger-substrate/trigger-no-decision.md" > "$tmp/repair.md"
  if output=$(bash "$helper" --ledger "$tmp/repair.md" 2>&1) || [[ $output != *"Mechanism-replacement decision:"* ]]; then
    echo "status or incomplete repair erased the trigger" >&2
    exit 1
  fi
done

# Independent synthetic positive. All three repairs already have the same
# owner and a resolved outcome. Align only their classes and the title.
settled="$tmp/settled-recurrence/root"
mkdir -p "$tmp/settled-recurrence"
cp -R "$fixture_root/recurrence-3-different-classes/root" "$settled"
sed -e '1s/^# Three different classes$/# Three resolved occurrences of one class/' \
    -e 's/^| 2 | o2 | direct | evidence-mismatch |/| 2 | o2 | direct | regression |/' \
    -e 's/^| 3 | o3 | direct | failed-criterion |/| 3 | o3 | direct | regression |/' \
    "$settled/STATE.md" >"$tmp/resolved-no-decision.md"
[[ $(tail -n 1 "$tmp/resolved-no-decision.md") == AUDIT_COMPLETE ]] || exit 1
[[ $(grep -c '^| [123] | o[123] | direct | regression |.*| resolved |$' "$tmp/resolved-no-decision.md") == 3 ]]
grep -Fxq '# Three resolved occurrences of one class' "$tmp/resolved-no-decision.md"
cp "$tmp/resolved-no-decision.md" "$settled/STATE.md"
expect_micro_refusal "$settled" 'Mechanism-replacement decision:'
if output=$(bash "$helper" --ledger "$settled/STATE.md" 2>&1) || [[ $output != *"Mechanism-replacement decision:"* ]]; then
  echo "resolved recurrence without its decision was not discriminated: $output" >&2
  exit 1
fi
for decision_fixture in \
  recurrence-3-with-replace-decision \
  recurrence-3-with-continue-decision \
  recurrence-3-with-convergence-escalation; do
  escalated_root="$fixture_root/$decision_fixture/root"
  # Check the decision independently of the unresolved occurrence.
  bash "$helper" --ledger "$escalated_root/STATE.md" >/dev/null
  expect_micro_refusal "$escalated_root" 'READ, not complete: Andon row 3 (o3) has the outcome "escalated (cites #1, #2)"'

  # Supply just the original decision to the independent resolved control.
  decision=$(grep '^Mechanism-replacement decision:' "$escalated_root/STATE.md")
  [[ -n $decision && $decision != *$'\n'* ]] || exit 1
  sed '$d' "$tmp/resolved-no-decision.md" >"$settled/STATE.md"
  printf '%s\n\nAUDIT_COMPLETE\n' "$decision" >>"$settled/STATE.md"
  bash "$helper" --ledger "$settled/STATE.md" >/dev/null
  bash "$helper" --micro "$settled" >/dev/null
done

bash "$helper" --micro "$fixture_root/recurrence-3-different-files/root" >/dev/null || {
  printf 'run-root-validation.test: different-files control expected PASS\n' >&2
  exit 1
}
bash "$helper" --micro "$fixture_root/recurrence-3-different-classes/root" >/dev/null || {
  printf 'run-root-validation.test: different-classes control expected PASS\n' >&2
  exit 1
}

# The convergence-mode single-fault control is reused, not duplicated.
bash "$helper" --ledger fixtures/convergence-mode/single-fault-control.md >/dev/null || {
  printf 'run-root-validation.test: shared single-fault control expected PASS\n' >&2
  exit 1
}
bash "$helper" --ledger "$fixture_root/legacy-andon-shape/ledger.md" >/dev/null || {
  printf 'run-root-validation.test: legacy Andon ledger expected PASS\n' >&2
  exit 1
}
bash "$helper" --ledger "$fixture_root/direct-ledger-substrate/below-threshold.md" >/dev/null || {
  printf 'run-root-validation.test: direct ledger below threshold expected PASS\n' >&2
  exit 1
}
bash "$helper" --ledger "$fixture_root/direct-ledger-substrate/duplicate-occ-below-threshold.md" >/dev/null || {
  printf 'run-root-validation.test: duplicate Occ rows must count once\n' >&2
  exit 1
}
if bash "$helper" --ledger "$fixture_root/direct-ledger-substrate/trigger-no-decision.md" >/dev/null 2>&1; then
  printf 'run-root-validation.test: direct ledger trigger without decision must fail\n' >&2
  exit 1
fi
if bash "$helper" --ledger "$fixture_root/direct-ledger-substrate/invalid-empty-continue.md" >/dev/null 2>&1; then
  printf 'run-root-validation.test: continue without justification must fail\n' >&2
  exit 1
fi
if bash "$helper" --ledger "$fixture_root/direct-ledger-substrate/decision-after-audit-complete.md" >/dev/null 2>&1; then
  printf 'run-root-validation.test: decision after AUDIT_COMPLETE must fail\n' >&2
  exit 1
fi

sed 's/^## Andon log/##  Andon log/' "$fixture_root/direct-ledger-substrate/trigger-no-decision.md" > "$tmp/padded.md"
sed '/^| 3 |/a | 4 | o2 | direct | regression | repeat | repair; owner/source=eval/third.py | checked | resolved |' \
  "$fixture_root/recurrence-3-different-files/root/STATE.md" > "$tmp/repaired.md"
trigger="$fixture_root/direct-ledger-substrate/trigger-no-decision.md"
sed '/^| 3 |/i Mechanism-replacement decision: continue (only two occurrences so far)
s/^| 3 |.*/| 3 | o3 | direct | regression | third failure | pending | - | open |/' "$trigger" > "$tmp/early.md"
cp "$trigger" "$tmp/status.md"
printf '\n| 4 | o3 | direct | regression | status | pending | - | open |\n' >> "$tmp/status.md"
for ledger in "$tmp/status.md" "$tmp/early.md" "$tmp/padded.md" "$tmp/repaired.md"; do
  if output=$(bash "$helper" --ledger "$ledger" 2>&1) || [[ $output != *"Mechanism-replacement decision:"* ]]; then
    echo 'live recurrence not discriminated' >&2
    exit 1
  fi
  sed -i '/^AUDIT_COMPLETE/d' "$ledger"
  printf '\nMechanism-replacement decision: continue (fresh answer needed)\nAUDIT_COMPLETE\n' >>"$ledger"
  bash "$helper" --ledger "$ledger"
done

mkdir "$tmp/failed-reader"
printf '%s\n' '#!/bin/sh' 'exit 72' > "$tmp/failed-reader/awk"
chmod +x "$tmp/failed-reader/awk"
if output=$(PATH="$tmp/failed-reader:$PATH" bash "$helper" --ledger "$fixture_root/direct-ledger-substrate/trigger-no-decision.md" 2>&1) ||
   [[ $output != *"Andon ledger read failed"* ]]; then
  echo 'unavailable ledger reader was not discriminated' >&2
  exit 1
fi

# 9. Background-supervision contract (#81). New declarations are enforced;
# roots with old launch-intent records remain valid with a warning.
bg_case() {  # name, intent, status, process-json, expectation(pass|fail)
  local name="$1" intent="$2" chain_status="$3" process_json="$4" expect="$5"
  mkdir -p "$tmp/$name/background/chain-a"
  cp -r "$tmp/good/." "$tmp/$name/"
  printf '%s\n' "$intent" > "$tmp/$name/background/chain-a/launch-intent.md"
  printf '%s\n' "$chain_status" > "$tmp/$name/background/chain-a/chain-status.txt"
  if [ -n "$process_json" ]; then
    printf '%s\n' "$process_json" > "$tmp/$name/background/chain-a/process-started.json"
  fi
  if [ "$expect" = pass ]; then
    bash "$helper" "$tmp/$name" >/dev/null || {
      printf 'run-root-validation.test: %s expected PASS\n' "$name" >&2
      exit 1
    }
  else
    if bash "$helper" "$tmp/$name" >/dev/null 2>&1; then
      printf 'run-root-validation.test: %s expected FAIL\n' "$name" >&2
      exit 1
    fi
  fi
}

new_intent='command: run-long-job
owner/source: tests/background-chain-contract.test.sh
expected_completion_marker: chain.done
abort_containment_plan: process-started.json identity ledger
poll_budget: 3
terminal_signal: chain.done
expected_duration: 90m
transport_timeout: 10m
launch_mode: detached'

bg_case poll-budget-red "$new_intent" 'probe: 1 | command: check-chain | result: running
probe: 2 | command: check-chain | result: running
probe: 3 | command: check-chain | result: running
probe: 4 | command: check-chain | result: running
probe: 5 | command: check-chain | result: running
probe: 6 | command: check-chain | result: running
probe: 7 | command: check-chain | result: running
probe: 8 | command: check-chain | result: running
probe: 9 | command: check-chain | result: running
probe: 10 | command: check-chain | result: running' '' fail

printf '\n~~~\nhung-command supervision-overrun (poll_budget 3 exceeded)\n~~~\n' >> "$tmp/poll-budget-red/STATE.md"
if output=$(bash "$helper" "$tmp/poll-budget-red" 2>&1) || [[ $output != *"poll_budget exceeded"* ]]; then
  echo "illustrative supervision citation was not discriminated" >&2
  exit 1
fi

for prefix in '' $'\xc2\xa0' $'\xe2\x80\x83'; do
  cp "$tmp/poll-budget-red/STATE.md" "$tmp/budget-state"
  sed -i "/^## Occurrence resolution and residuals/i ${prefix}| 1 | o1 | 1 | hung-command | Blocker: supervision-overrun (poll_budget 3 exceeded) | record | log | resolved |" "$tmp/poll-budget-red/STATE.md"
  bash "$helper" "$tmp/poll-budget-red"
  sed -i 's/3 exceeded) | record | log |/4 exceeded) | record | poll_budget 3 exceeded |/' "$tmp/poll-budget-red/STATE.md"
  if output=$(bash "$helper" "$tmp/poll-budget-red" 2>&1) || [[ $output != *"poll_budget exceeded without matching"* ]]; then
    echo "unrelated evidence must not supply a different budget" >&2
    exit 1
  fi
  cp "$tmp/budget-state" "$tmp/poll-budget-red/STATE.md"
done

bg_case poll-budget-green "$new_intent" 'probe: 1 | command: check-chain | result: running
probe: 2 | command: check-chain | result: running
probe: 3 | command: check-chain | result: running
report: terminal | outcome=succeeded' '' pass

# An exact reference to a chain at its threshold is not bare evidence
# for the single overrun. Keep a genuine historical bare reference valid.
cp -R "$tmp/poll-budget-green/background/chain-a" "$tmp/poll-budget-red/background/chain-b"
anchor="$(git rev-parse HEAD)"
for reference in log chain-a background/chain-a background/chain-a/chain-status.txt chain-b background/chain-b ./background/chain-b background/chain-b/chain-status.txt \
                 '`background/chain-b`' "chain-b @$anchor" "background/chain-a @$anchor" "background/chain-a@$anchor" "chain-b@$anchor" chain-b/chain-status.txt '"background/chain-b"' 'chain-a/background/chain-b' 'background/chain-a/chain-status.txt@bad' /chain-a; do
  cp "$tmp/budget-state" "$tmp/poll-budget-red/STATE.md"
  sed -i "/^## Occurrence resolution and residuals/i | 1 | o1 | 1 | hung-command | supervision-overrun (poll_budget 3 exceeded) | record | $reference | resolved |" "$tmp/poll-budget-red/STATE.md"
  if [[ $reference == *chain-b* || $reference == *@bad || $reference == /chain-a ]]; then
    if output=$(bash "$helper" "$tmp/poll-budget-red" 2>&1) || [[ $output != *"poll_budget exceeded without matching"* ]]; then
      echo "foreign chain evidence accepted" >&2
      exit 1
    fi
  else
    bash "$helper" "$tmp/poll-budget-red"
  fi
done

# Evidence prose may describe its own chain, never a different one.
for chain in chain-a chain-b; do
  cp "$tmp/budget-state" "$tmp/poll-budget-red/STATE.md"
  sed -i "/^## Occurrence resolution and residuals/i | 1 | o1 | 1 | hung-command | supervision-overrun (poll_budget 3 exceeded) | blocked_scope: chain-a | checked $chain (exit 0) | resolved |" "$tmp/poll-budget-red/STATE.md"
  if [[ $chain == chain-a ]]; then
    bash "$helper" "$tmp/poll-budget-red"
  elif output=$(bash "$helper" "$tmp/poll-budget-red" 2>&1) || [[ $output != *"poll_budget exceeded without matching"* ]]; then
    echo "overrun evidence referred to a different chain: $output" >&2
    exit 1
  fi
done
(
  root="$tmp/poll-budget-green"
  note="$root/background/chain-a/terminal.log"
  printf '%s\n' 'Get-Process : Cannot find a process' '    + CategoryInfo : ObjectNotFound [Get-Process]' > "$note"
  bash "$helper" "$root"
  printf '%s\n' 'Get-Process | Select-Object Name' >> "$note"
  if output=$(bash "$helper" "$root" 2>&1) || [[ $output != *"broad Get-Process"* ]]; then
    echo "broad process enumeration: $output" >&2
    exit 1
  fi
  rm "$note"
)

# An assignment-shaped relative root is a path, not an Awk operand.
cp -R "$tmp/poll-budget-green" "$tmp/run=1"
printf 'wait: blocking | signal=chain.done\n' >> "$tmp/run=1/background/chain-a/chain-status.txt"
if output=$(cd "$tmp" && bash "$repo_root/$helper" run=1 </dev/null 2>&1) ||
   [[ $output != *"wait lacks checkpoint"* ]]; then
  echo "selected status stream was not checked" >&2
  exit 1
fi

inline_intent="$(printf '%s\n' "$new_intent" | sed 's/launch_mode: detached/launch_mode: inline/')"
bg_case transport-ceiling-inline "$inline_intent" 'running' '' fail
bg_case transport-ceiling-detached "$new_intent" 'running' '' pass

bg_case kill-authority-image-name "$new_intent" \
  "kill-command: Get-CimInstance Win32_Process -Filter \"Name='claude.exe'\" | Stop-Process" '' fail

owned_process='{"lane_id":"chain-a","host_os":"windows","host_boot_id":"boot-1","pid":123,"process_creation_time":"2026-08-06T01:02:03Z"}'
bg_case kill-authority-owned "$new_intent" \
  'kill: pid=123 | host_boot_id=boot-1 | process_creation_time=2026-08-06T01:02:03Z' \
  "$owned_process" pass

bg_case cadence-default-red "$new_intent" 'report: item=item-1 | outcome=success
report: item=item-2 | outcome=success
report: item=item-3 | outcome=success
report: item=item-4 | outcome=success
report: item=item-5 | outcome=success
report: item=item-6 | outcome=success
report: item=item-7 | outcome=success
report: item=item-8 | outcome=success
report: item=item-9 | outcome=success
report: item=item-10 | outcome=success
report: item=item-11 | outcome=success
report: item=item-12 | outcome=success
report: item=item-13 | outcome=success
report: item=item-14 | outcome=success
report: terminal | outcome=succeeded' '' fail

per_item_intent="$new_intent
report_cadence: per-item
report_cadence_justification: each item changes the next dispatch decision"
bg_case cadence-justified "$per_item_intent" 'report: item=item-1 | outcome=success
report: item=item-2 | outcome=success
report: terminal | outcome=succeeded' '' pass

bg_case checkpoint-before-block-red "$new_intent" 'wait: blocking | signal=chain.done' '' fail
bg_case checkpoint-before-block-green "$new_intent" 'checkpoint: STATE.md
wait: blocking | signal=chain.done' '' pass

mkdir -p "$tmp/background-legacy/background/chain-a"
cp -r "$tmp/good/." "$tmp/background-legacy/"
printf 'command: old-run\n' > "$tmp/background-legacy/background/chain-a/launch-intent.md"
printf 'running\n' > "$tmp/background-legacy/background/chain-a/chain-status.txt"
legacy_output="$(bash "$helper" "$tmp/background-legacy" 2>&1)" || {
  printf 'run-root-validation.test: legacy background root must stay valid\n' >&2
  exit 1
}
printf '%s\n' "$legacy_output" | grep -qi 'legacy' || {
  printf 'run-root-validation.test: legacy background root must warn\n' >&2
  exit 1
}

# 10. Verification-window closure contract (#75). A terminal run root cannot
# retain an open window; the identical declaration passes once closed.
window_root="$tmp/verification-window-open"
mkdir -p "$window_root/background/chain-a"
cp -r "$tmp/good/." "$window_root/"
"${py_cmd[@]}" - "$window_root/STATE.md" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1])
p.write_text(
    p.read_text(encoding="utf-8").replace("| Status | open |", "| Status | DONE |", 1),
    encoding="utf-8",
)
PY
printf '%s\n' "$new_intent" \
  'verification_window:' \
  '  - surfaces: [curriculum/**]' \
  '    opened_at: 0123456789abcdef0123456789abcdef01234567' \
  '    chain: chain-a' \
  '    state: open' \
  > "$window_root/background/chain-a/launch-intent.md"
printf 'running\n' > "$window_root/background/chain-a/chain-status.txt"
expect_root_refusal "$window_root" 'verification window remains open at run-root closure'

sed -i '/^| Status | DONE |/a `| Status | open |`' "$window_root/STATE.md"
if output=$(bash "$helper" "$window_root" 2>&1) || [[ $output != *"verification window remains open"* ]]; then
  echo "inline example cancelled a live window refusal" >&2
  exit 1
fi
sed -i 's/| Status | DONE |/| `Status` | DONE |/' "$window_root/STATE.md"
if output=$(bash "$helper" "$window_root" 2>&1) || [[ $output != *"verification window remains open"* ]]; then
  echo "quoted status escaped window receiving" >&2
  exit 1
fi
sed -i 's/| `Status` | DONE |/| Status | open |/' "$window_root/STATE.md"
printf '\n~~~\n| Status | DONE |\n~~~\n' >>"$window_root/STATE.md"
inline_status='REFUSE STATE.md: line 12: "Status" in a layout that is not read.'
expect_root_refusal "$window_root" "$inline_status"
cp -R "$window_root" "$tmp/window-open-original"
sed -i 's/| Status | open |/| Status | DONE |/' "$window_root/STATE.md"

sed -i 's/state: open/state: closed/' "$window_root/background/chain-a/launch-intent.md"
receipt_file='closed verification window lacks chain.done'
receipt_time='closed verification window lacks a full-SHA closed_at'
expect_root_refusal "$window_root" "$receipt_file" "$receipt_time"
sed -i '/state: closed/i\    closed_at: 0123456789abcdef0123456789abcdef01234567' "$window_root/background/chain-a/launch-intent.md"
touch "$window_root/background/chain-a/chain.done"
expect_root_refusal "$window_root" "$inline_status"

# Vary only the inline illustration or fenced sample. Earlier open-run
# controls also changed the fenced value to open. Keep those separately.
"${py_cmd[@]}" -I -B - "$tmp" "$window_root" <<'PY'
from pathlib import Path
import shutil, sys
tmp, closed = map(Path, sys.argv[1:])
for source, stage, value in ((tmp / 'window-open-original', 'open', b'open'), (closed, 'closed', b'DONE')):
    state = (source / 'STATE.md').read_bytes()
    inline = b'`| Status | ' + value + b' |`\n'
    live = b'| Status | ' + value + b' |\n'
    fence = b'\n~~~\n| Status | DONE |\n~~~\n'
    if state.count(live + inline) != 1 or state.count(inline) != 1 or not state.endswith(fence):
        raise SystemExit("expected one immediate inline sample and the trailing DONE example")
    no_inline = state.replace(inline, b'', 1)
    copies = {'none': no_inline[:-len(fence)], 'fence': no_inline, 'inline': state[:-len(fence)]}
    if stage == 'open':
        for label, raw_state in (('both-open', state), ('fence-open', no_inline)):
            copies[label] = raw_state[:-len(fence)] + fence.replace(b'DONE', b'open')
    for label, content in copies.items():
        twin = tmp / ('window-' + stage + '-' + label)
        shutil.copytree(source, twin)
        (twin / 'STATE.md').write_bytes(content)
PY
for variation in none fence fence-open; do
  bash "$helper" "$tmp/window-open-$variation"
done
expect_root_refusal "$tmp/window-open-inline" "$inline_status"
expect_root_refusal "$tmp/window-open-both-open" "$inline_status"
expect_root_refusal "$tmp/window-closed-inline" "$inline_status"
for variation in none fence; do
  expect_root_refusal "$tmp/window-closed-$variation" 'READ, not complete: STATE.md does not say the Phase.'
done

# A complete synthetic terminal control. The selected phase proves its
# one declared output, independently of the two window receipt fields.
complete_window="$tmp/complete-window"
cp -R "$tmp/window-closed-none" "$complete_window"
write_observation_phase "$complete_window" 1 done evidence/mandatory.log
mkdir -p "$complete_window/evidence"
printf '%s\n' 'producer exit 0' > "$complete_window/evidence/mandatory.log"
grep -Fxq 'producer exit 0' "$complete_window/evidence/mandatory.log"
cat > "$complete_window/ROADMAP.md" <<'EOF'
# Completed synthetic capture

| Phase | Objective | Owner/source | Depends on | Smoke A | Smoke B | Review | Status |
|---|---|---|---|---|---|---|---|
| 1 | Check the captured line | fixture | none | print | verify | not applicable: synthetic fixture | done |
EOF
"${py_cmd[@]}" -I -B - "$complete_window/STATE.md" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
data = path.read_bytes()
for old, new in (
    (b'| Phase |  |\n| Status | DONE |\n| Audit object state | open |',
     b'| Phase | 1 |\n| Status | DONE |\n| Audit object state | terminal verified closure |'),
    (b'| Continuity decision | pending |', b'| Continuity decision | none |'),
    (b'## AGENTS_UPDATE_DECISION\n\nStatus: pending\n\nReason:\n',
     b'## AGENTS_UPDATE_DECISION\n\nStatus: not warranted\n\nReason: This synthetic check changes no project rules.\n'),
    (b'## CONTINUITY_DECISION\n\nStatus: pending\n\nReason:\n',
     b'## CONTINUITY_DECISION\n\nStatus: none\n\nReason: The disposable fixture leaves no project work.\n'),
):
    if data.count(old) != 1:
        raise SystemExit("terminal fixture input changed")
    data = data.replace(old, new, 1)
path.write_bytes(data)
PY
chain="$complete_window/background/chain-a"
grep -Fxq '    state: closed' "$chain/launch-intent.md"
grep -Fxq '    closed_at: 0123456789abcdef0123456789abcdef01234567' "$chain/launch-intent.md"
test -f "$chain/chain.done"
bash "$helper" "$complete_window"
cp -R "$complete_window" "$tmp/window-without-time"
sed -i '/^    closed_at: /d' "$tmp/window-without-time/background/chain-a/launch-intent.md"
expect_root_refusal "$tmp/window-without-time" "$receipt_time"
cp -R "$complete_window" "$tmp/window-without-marker"
rm "$tmp/window-without-marker/background/chain-a/chain.done"
expect_root_refusal "$tmp/window-without-marker" "$receipt_file"

# 11. An optional re-spec impact set is routed through the shared validator.
cp -r "$tmp/good/." "$tmp/respec-invalid/"
printf '%s\n' \
  'IMPLEMENTAUDIT_RESPEC_IMPACT_SET' \
  'Change: old -> new' \
  'Declared by: fixture' \
  'Population size: 1' \
  'Enumeration method: literal + stem/dirname' \
  'Literal carriers: file.md' \
  'Literal count: 1' \
  'Stem/dirname additional carriers: none' \
  'Stem/dirname additional count: 0' \
  'Replacement: no' \
  '| # | Carrier | Kind | Status | Evidence |' \
  '|---|---|---|---|---|' \
  '| 1 | file.md | doc |  | diff:x |' \
  > "$tmp/respec-invalid/respec-impact-set.md"
if bash "$helper" "$tmp/respec-invalid" >/dev/null 2>&1; then
  printf 'run-root-validation.test: invalid re-spec impact set must fail\n' >&2
  exit 1
fi

# 12. #86 cold-review attestation is prospective: legacy roots above remain
# valid. A declared disposition binds a contained report's exact terminal
# result and canonical #87 identity fields to two real, ordered Git commits.
review_repo="$tmp/review-repo"
git init -q "$review_repo"
git -C "$review_repo" config user.name implementaudit-test
git -C "$review_repo" config user.email implementaudit-test@example.invalid
printf 'base\n' > "$review_repo/base.txt"
git -C "$review_repo" add base.txt
git -C "$review_repo" commit -q -m base
review_base="$(git -C "$review_repo" rev-parse HEAD)"
printf 'head\n' > "$review_repo/head.txt"
git -C "$review_repo" add head.txt
git -C "$review_repo" commit -q -m head
review_head="$(git -C "$review_repo" rev-parse HEAD)"
review_attested="$review_repo/.IMPLEMENTAUDIT/review-attested"
mkdir -p "$review_attested/reviews"
cp -r "$tmp/good/." "$review_attested/"
cat >> "$review_attested/STATE.md" <<EOF
model-identity: requested_model: GPT-5 | actual_model: GPT-5 | evidence: self-report | claims: bound
cold-review: disposition: PASS | attestation: reviews/cold.md | base_sha: $review_base | head_sha: $review_head
EOF
cat > "$review_attested/reviews/cold.md" <<EOF
Report state: FINAL
Verdict: PASS
Reviewer attestation:
- reviewer_identity: task-cold-1
- requested_model: GPT-5
- actual_model: GPT-5
- authoring_context_reuse: no
- other_reviewer_output_seen: no
- base_sha: $review_base
- head_sha: $review_head

PASS
EOF
bash "$helper" "$review_attested" >/dev/null || {
  printf 'run-root-validation.test: valid #86 cold-review attestation rejected\n' >&2
  exit 1
}

expect_cold_review_fail() {
  local root="$1" expected="$2" label="$3" output
  output="$(bash "$helper" "$root" 2>&1)" && {
    printf '%s\n' "$output" >&2
    printf 'run-root-validation.test: %s unexpectedly passed\n' "$label" >&2
    exit 1
  }
  grep -Fq "$expected" <<<"$output" || {
    printf '%s\n' "$output" >&2
    printf 'run-root-validation.test: %s failed for the wrong reason\n' "$label" >&2
    exit 1
  }
}

review_case() {
  local name="$1" destination
  destination="$review_repo/.IMPLEMENTAUDIT/$name"
  mkdir -p "$destination"
  cp -r "$review_attested/." "$destination/"
  printf '%s\n' "$destination"
}

illustrated="$(review_case illustrated)"
sed -i '/^model-identity:/i ~~~' "$illustrated/STATE.md"
sed -i '/^model-identity:/a ~~~' "$illustrated/STATE.md"
expect_cold_review_fail "$illustrated" "model pair must match" "illustrative model"
illustrated="$(review_case illustrated-attestation)"
sed -i '/^Reviewer attestation:/i ~~~' "$illustrated/reviews/cold.md"
sed -i '/^- head_sha:/a ~~~' "$illustrated/reviews/cold.md"
expect_cold_review_fail "$illustrated" "Reviewer attestation header" "illustrative attestation"

review_self="$(review_case review-self)"
sed -i 's/authoring_context_reuse: no/authoring_context_reuse: yes/' \
  "$review_self/reviews/cold.md"
expect_cold_review_fail "$review_self" \
  "authoring-context reuse labels self-critique" \
  "authoring-context self-review"

review_dangling="$(review_case review-dangling)"
sed -i 's#reviews/cold.md#reviews/missing.md#' "$review_dangling/STATE.md"
expect_cold_review_fail "$review_dangling" \
  "cold-review attestation must resolve to a regular non-symlink file" \
  "dangling cold-review attestation"

# Reviewer finding F1: STATE and report must agree on one exact final token.
review_contradictory="$(review_case review-contradictory)"
sed -i 's/Verdict: PASS/Verdict: BLOCKED/' "$review_contradictory/reviews/cold.md"
expect_cold_review_fail "$review_contradictory" \
  "cold-review artifact contains a contradictory disposition" \
  "contradictory report verdict"

review_final_alias="$(review_case review-final-alias)"
sed -i 's/Verdict: PASS/Disposition: FINAL/' "$review_final_alias/reviews/cold.md"
expect_cold_review_fail "$review_final_alias" \
  "cold-review artifact contains a contradictory disposition" \
  "non-gate FINAL disposition"

review_state_partial="$(review_case review-state-partial)"
sed -i 's/Report state: FINAL/Report state: PARTIAL/' \
  "$review_state_partial/reviews/cold.md"
expect_cold_review_fail "$review_state_partial" \
  "cold-review artifact requires exactly one Report state: FINAL" \
  "explicit PARTIAL report state"

review_state_interrupted="$(review_case review-state-interrupted)"
sed -i 's/Report state: FINAL/Report state: interrupted-partial/' \
  "$review_state_interrupted/reviews/cold.md"
expect_cold_review_fail "$review_state_interrupted" \
  "cold-review artifact requires exactly one Report state: FINAL" \
  "explicit interrupted report state"

review_state_missing="$(review_case review-state-missing)"
sed -i '/Report state: FINAL/d' "$review_state_missing/reviews/cold.md"
expect_cold_review_fail "$review_state_missing" \
  "cold-review artifact requires exactly one Report state: FINAL" \
  "missing report state"

review_partial="$(review_case review-partial)"
sed -i '$s/PASS/PARTIAL/' "$review_partial/reviews/cold.md"
expect_cold_review_fail "$review_partial" \
  "cold-review artifact requires one exact final disposition matching STATE" \
  "partial report disposition"

review_interrupted="$(review_case review-interrupted)"
sed -i '$s/PASS/interrupted-partial/' "$review_interrupted/reviews/cold.md"
expect_cold_review_fail "$review_interrupted" \
  "cold-review artifact requires one exact final disposition matching STATE" \
  "interrupted-partial report disposition"

review_missing_result="$(review_case review-missing-result)"
sed -i '$d' "$review_missing_result/reviews/cold.md"
expect_cold_review_fail "$review_missing_result" \
  "cold-review artifact requires one exact final disposition matching STATE" \
  "missing terminal report disposition"

# Reviewer finding F2: lexical 40-hex is insufficient. The STATE declaration,
# report attestation, Git object type, and base-before-head ancestry all bind.
review_bogus="$(review_case review-bogus)"
bogus_base=ffffffffffffffffffffffffffffffffffffffff
sed -i "s/$review_base/$bogus_base/g" "$review_bogus/STATE.md" "$review_bogus/reviews/cold.md"
expect_cold_review_fail "$review_bogus" \
  "cold-review base_sha does not resolve to a commit" \
  "nonexistent review base"

review_wrong_base="$(review_case review-wrong-base)"
sed -i "s/- base_sha: $review_base/- base_sha: $review_head/" \
  "$review_wrong_base/reviews/cold.md"
expect_cold_review_fail "$review_wrong_base" \
  "cold-review attestation base/head must match the STATE review identity" \
  "wrong attested base"

review_wrong_head="$(review_case review-wrong-head)"
sed -i "s/- head_sha: $review_head/- head_sha: $review_base/" \
  "$review_wrong_head/reviews/cold.md"
expect_cold_review_fail "$review_wrong_head" \
  "cold-review attestation base/head must match the STATE review identity" \
  "wrong attested head"

review_model_substitution="$(review_case review-model-substitution)"
sed -i 's/model-identity: requested_model: GPT-5 | actual_model: GPT-5 | evidence: self-report | claims: bound/model-identity: requested_model: GPT-5 | actual_model: other-model | evidence: host-event:G0001 | claims: IDENTITY_UNBOUND/' \
  "$review_model_substitution/STATE.md"
"${py_cmd[@]}" - "$review_model_substitution/STATE.md" <<'PY'
import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
marker = "|---|---|---|---|---|---|---|---|"
row = "| 1 | o1 | 6 | transport-infrastructure | model substitution | preserve unbound claims | host-event:G0001 | resolved |"
path.write_text(text.replace(marker, marker + "\n" + row, 1), encoding="utf-8")
PY
sed -i 's/- actual_model: GPT-5/- actual_model: other-model/' \
  "$review_model_substitution/reviews/cold.md"
expect_cold_review_fail "$review_model_substitution" \
  "cold-review PASS requires bound requested_model and actual_model identity" \
  "unbound substituted-model PASS"

review_reversed="$(review_case review-reversed)"
"${py_cmd[@]}" - "$review_reversed/STATE.md" "$review_reversed/reviews/cold.md" "$review_base" "$review_head" <<'PY'
import sys
from pathlib import Path
for name in sys.argv[1:3]:
    path = Path(name)
    text = path.read_text(encoding="utf-8")
    text = text.replace(sys.argv[3], "REVIEW_BASE_PLACEHOLDER")
    text = text.replace(sys.argv[4], sys.argv[3])
    text = text.replace("REVIEW_BASE_PLACEHOLDER", sys.argv[4])
    path.write_text(text, encoding="utf-8")
PY
expect_cold_review_fail "$review_reversed" \
  "cold-review base_sha must be an ancestor of head_sha" \
  "reversed review ancestry"

review_equal="$(review_case review-equal)"
sed -i "s/$review_head/$review_base/g" \
  "$review_equal/STATE.md" "$review_equal/reviews/cold.md"
expect_cold_review_fail "$review_equal" \
  "cold-review base_sha must strictly precede head_sha" \
  "equal review anchors"

empty_tree="$(git -C "$review_repo" mktree </dev/null)"
unrelated_sha="$(printf 'unrelated\n' | git -C "$review_repo" commit-tree "$empty_tree")"
review_unrelated="$(review_case review-unrelated)"
sed -i "s/$review_base/$unrelated_sha/g" \
  "$review_unrelated/STATE.md" "$review_unrelated/reviews/cold.md"
expect_cold_review_fail "$review_unrelated" \
  "cold-review base_sha must be an ancestor of head_sha" \
  "unrelated review anchors"

# The shipped run-root validator must invoke the repo-side live parser from its
# own source tree when successor/non-verdict rows exist; a callable test-only
# mode or a same-named script in the run-root checkout is insufficient.

live_deterministic="$(review_case live-deterministic)"
"${py_cmd[@]}" - "$live_deterministic/STATE.md" <<'PY'
import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
marker = "|---|---|---|---|---|---|---|---|"
row = "| 1 | o1 | 6 | transport-infrastructure | deterministic refusal | alter packet | evidence/failure.md | open |"
path.write_text(text.replace(marker, marker + "\n" + row, 1), encoding="utf-8")
PY
cat > "$live_deterministic/packet.md" <<'EOF'
review-packet-scope: scope: phase-spec | technique: cold-read | evidence_mode: inline
EOF
live_packet_hash="$(sha256sum "$live_deterministic/packet.md" | awk '{print $1}')"
cat >> "$live_deterministic/STATE.md" <<EOF
successor-review: attempt: 1 | predecessor_failure_origin: transport-infrastructure | failure_determinism: content-deterministic | origin_detail: provider-policy | predecessor_occurrence: o1 | predecessor_packet_scope_file: packet.md | predecessor_packet_scope_sha256: $live_packet_hash | packet_scope_file: packet.md | packet_scope_sha256: $live_packet_hash | packet_alteration: none | andon_class: transport-infrastructure | provisional_findings_carried: none
EOF
expect_cold_review_fail "$live_deterministic" \
  "live successor/non-verdict contract failed" \
  "live unaltered deterministic successor"

# A stale adjacent repository checker must not be executed by full validation.
(
  mkdir -p "$tmp/mixed/skills" "$tmp/mixed/scripts"
  cp -r skills/implementaudit "$tmp/mixed/skills/"
  helper="$tmp/mixed/$helper"
  cp test-support/work-graph-registry/original73-review/scripts/check-cold-review-contract.sh "$tmp/mixed/scripts/"
  expect_cold_review_fail "$live_deterministic" "owner bytes are not qualified" "stale repository checker"
  mv "$tmp/mixed/scripts/check-cold-review-contract.sh" "$tmp/mixed/retained.sh"
  expect_cold_review_fail "$live_deterministic" "require the repository cold-review checker" "absent repository checker"
  root="$(review_case installed-examples)"
  printf '```\nsuccessor-review: example\n```\n' > "$root/.record.md"
  bash "$helper" "$root"
  sed -n 's/^lane-status: /lane-status:  /p' fixtures/cold-review/issue-86-runtime-non-verdict-replacement.md > "$root/.record.md"
  expect_cold_review_fail "$root" "require the repository cold-review checker" "unpaired non-verdict"
  for fence in '````' '~~~'; do
    printf '%s\n```\n %s\nsuccessor-review: live\n' "$fence" "$fence" > "$root/.record.md"
    expect_cold_review_fail "$root" "require the repository cold-review checker" "after fence"
  done
)

(
  root="$(review_case hidden-successor)"
  grep '^successor-review:' "$live_deterministic/STATE.md" > "$root/.current-review.md"
  expect_cold_review_fail "$root" "live successor/non-verdict contract failed" "hidden direct successor"
)

live_dropped_findings="$(review_case live-dropped-findings)"
"${py_cmd[@]}" - "$live_dropped_findings/STATE.md" <<'PY'
import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
marker = "|---|---|---|---|---|---|---|---|"
row = "| 1 | o1 | 6 | transport-infrastructure | reviewer interruption | replace reviewer | evidence/failure.md | open |"
path.write_text(text.replace(marker, marker + "\n" + row, 1), encoding="utf-8")
PY
cp fixtures/cold-review/independent-review-confirms-handoff.md \
  "$live_dropped_findings/"
cp fixtures/cold-review/issue-86-runtime-non-verdict-replacement.md \
  "$live_dropped_findings/"
sed -i 's|provisional_findings_carried: issue-86-runtime-non-verdict-replacement.md#finding-a|provisional_findings_carried: none|' \
  "$live_dropped_findings/issue-86-runtime-non-verdict-replacement.md"
expect_cold_review_fail "$live_dropped_findings" \
  "live successor/non-verdict contract failed" \
  "live dropped provisional findings"

# Retained installed payloads and frozen repository fixtures are independent
# custody planes, not additional live rows in the current record root. A
# recursive scan would merge their intentionally positive and negative review
# fixtures into one synthetic record and false-red an otherwise valid root.
retained_review_fixtures="$(review_case retained-review-fixtures)"
mkdir -p "$retained_review_fixtures/archive/banquet/repository/fixtures/cold-review"
cp fixtures/cold-review/*.md \
  "$retained_review_fixtures/archive/banquet/repository/fixtures/cold-review/"
bash "$helper" "$retained_review_fixtures" >/dev/null || {
  printf 'run-root-validation.test: retained nested review fixtures must not be merged into the live record root\n' >&2
  exit 1
}
installed_validator_dir="$tmp/installed-validator/skills/implementaudit/scripts"
installed_template_dir="$tmp/installed-validator/skills/implementaudit/templates"
mkdir -p "$installed_validator_dir" "$installed_template_dir"
cp "$helper" "$installed_validator_dir/validate-run-root.sh"
cp skills/implementaudit/scripts/read-canonical-pair.py "$installed_validator_dir/"
cp skills/implementaudit/scripts/canonical_custody.py "$installed_validator_dir/"
cp skills/implementaudit/scripts/{record_syntax.py,strict-reader.py} "$installed_validator_dir/"
cp skills/implementaudit/templates/* "$installed_template_dir/"
bash "$installed_validator_dir/validate-run-root.sh" \
  "$retained_review_fixtures" >/dev/null || {
  printf 'run-root-validation.test: installed validator must not require the source checker for retained nested review fixtures\n' >&2
  exit 1
}

# R0024 strict claim-only custody: ordinary legacy run-root validation remains
# compatible, while destructive callers require an exact v2 Git-bound claim.
claim_repo="$tmp/claim-only-repo"
mkdir -p "$claim_repo"
git -C "$claim_repo" init -q
git -C "$claim_repo" config user.email claim@example.invalid
git -C "$claim_repo" config user.name claim-only-test
claim_rel="$(cd "$claim_repo" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs bash "$repo_root/skills/implementaudit/scripts/claim-run.sh" 'strict custody' 2>/dev/null)"
claim_root="$claim_repo/$claim_rel"
for promised in STATE.md PROTOCOL.md ROADMAP.md THINKING.md sidecars.md tools.md context.md; do printf 'fixture\n' > "$claim_root/$promised"; done
bash "$helper" --claim-only "$claim_root" --repo-root "$claim_repo" >/dev/null || {
  printf 'run-root-validation.test: valid v2 Git claim must pass strict claim-only\n' >&2; exit 1;
}
claim_saved="$tmp/claim-only.saved"
cp "$claim_root/.claimed" "$claim_saved"
sed -i 's/^claimed_at_utc=.*/claimed_at_utc=2026-99-99T99:99:99Z/' "$claim_root/.claimed"
if bash "$helper" --claim-only "$claim_root" --repo-root "$claim_repo" >/dev/null 2>&1; then
  printf 'run-root-validation.test: impossible RFC3339 claim timestamp must fail\n' >&2; exit 1
fi
cp "$claim_saved" "$claim_root/.claimed"
alias_claim_root="$claim_root/."
alias_claim_repo="$claim_repo/."
case "$(uname -s 2>/dev/null || true)" in
  MINGW*|MSYS*|CYGWIN*)
    alias_claim_root="$(cygpath -w "$claim_root")\\."
    alias_claim_repo="$(cygpath -w "$claim_repo")\\."
    ;;
esac
if bash "$helper" --claim-only "$alias_claim_root" --repo-root "$claim_repo" >/dev/null 2>&1; then
  printf 'run-root-validation.test: lexical dot run-root alias must fail\n' >&2; exit 1
fi
if bash "$helper" --claim-only "$claim_root" --repo-root "$alias_claim_repo" >/dev/null 2>&1; then
  printf 'run-root-validation.test: lexical dot repo-root alias must fail\n' >&2; exit 1
fi
mkdir -p "$tmp/claim-alias-target"
if ln -s "$tmp/claim-alias-target" "$tmp/claim-alias-component" 2>/dev/null && [ -L "$tmp/claim-alias-component" ]; then
  if output=$(bash "$helper" --claim-only "$tmp/claim-alias-component/../claim-only-repo/$claim_rel" --repo-root "$claim_repo" 2>&1) ||
     [[ $output != *"lexical dot alias"* ]]; then
    printf 'run-root-validation.test: symlink-component dotdot alias must fail before normalisation\n' >&2; exit 1
  fi
else
  printf 'run-root-validation.test: NOTE claim symlink-component control not run: this platform creates no symbolic link here\n' >&2
fi
copied_repo="$tmp/claim-only-copied"
mkdir -p "$copied_repo"
git -C "$copied_repo" init -q
cp -a "$claim_root" "$copied_repo/copied-root"
if bash "$helper" --claim-only "$copied_repo/copied-root" --repo-root "$copied_repo" >/dev/null 2>&1; then
  printf 'run-root-validation.test: copied claim must fail strict custody\n' >&2; exit 1
fi
if ln -s "$claim_root" "$tmp/claim-only-link" 2>/dev/null && [ -L "$tmp/claim-only-link" ]; then
  if output=$(bash "$helper" --claim-only "$tmp/claim-only-link" --repo-root "$claim_repo" 2>&1) ||
     [[ $output != *"custody path is symlink/reparse"* ]]; then
    printf 'run-root-validation.test: symlinked claim root must fail strict custody\n' >&2; exit 1
  fi
else
  printf 'run-root-validation.test: NOTE claim-root link control not run: this platform creates no symbolic link here\n' >&2
fi

"${py_cmd[@]}" tests/nonterminal-yield-cases.py
"${py_cmd[@]}" tests/turn-disposition-cases.py

# V73 F-03 & O-02 controls: valid positive run root (rc==0, valid CLI) + broken/file symlinks at phases/ and phases/sub.
"${py_cmd[@]}" - <<'PY'
import pathlib, shutil, subprocess, tempfile

validator = "skills/implementaudit/scripts/validate-run-root.sh"
import sys
with tempfile.TemporaryDirectory(prefix="v73-f03-root-") as td:
    td = pathlib.Path(td)
    ext_file = td / "outside.txt"
    ext_file.write_text("not a dir\n", encoding="utf-8")
    ext_empty = td / "outside-empty"
    ext_empty.mkdir()
    pos_run = td / "pos/.IMPLEMENTAUDIT/runs/r1"
    shutil.copytree("fixtures/run-root-example", pos_run)
    p0 = subprocess.run(["bash", validator, str(pos_run)], capture_output=True, text=True)
    if p0.returncode != 0:
        raise SystemExit(f"V73 positive control failed: rc={p0.returncode} out={p0.stdout!r} err={p0.stderr!r}")
    print("PASS V73 positive valid run-root control (rc=0)")
    for kind, target in (("sub-broken-symlink", td / "no-such-target"), ("sub-file-symlink", ext_file)):
        run = td / f"r-{kind}/.IMPLEMENTAUDIT/runs/r1"
        shutil.copytree("fixtures/run-root-example", run)
        link = run / "phases/sub"
        try:
            link.symlink_to(target)
        except OSError as error:
            if isinstance(error, FileExistsError) or sys.platform.startswith("linux"):
                raise
            print(f"NOTE V73 {kind} control skipped: symlinks unavailable")
            continue
        p = subprocess.run(["bash", validator, str(run)], capture_output=True, text=True)
        if p.returncode == 0 or "aliased phase" not in (p.stdout + p.stderr):
            raise SystemExit(f"V73 {kind} failed: rc={p.returncode} out={p.stdout!r} err={p.stderr!r}")
        print(f"PASS V73 {kind} refused as aliased phase")
    for kind, target in (("phases-broken-symlink", td / "no-such-dir"), ("phases-file-symlink", ext_file), ("phases-empty-symlink", ext_empty)):
        run = td / f"r-{kind}/.IMPLEMENTAUDIT/runs/r1"
        shutil.copytree("fixtures/run-root-example", run)
        shutil.rmtree(run / "phases")
        link = run / "phases"
        try:
            link.symlink_to(target)
        except OSError as error:
            if isinstance(error, FileExistsError) or sys.platform.startswith("linux"):
                raise
            print(f"NOTE V73 {kind} control skipped: symlinks unavailable")
            continue
        p = subprocess.run(["bash", validator, str(run)], capture_output=True, text=True)
        if p.returncode == 0 or "aliased phase" not in (p.stdout + p.stderr):
            raise SystemExit(f"V73 {kind} failed: rc={p.returncode} out={p.stdout!r} err={p.stderr!r}")
        print(f"PASS V73 {kind} refused as aliased phase")
    # V74 NB-4 paired control: broken symlink at ROADMAP-named phases/phase-1.md emits aliased phase; genuinely missing emits missing.
    r_miss = td / "r-miss-p1/.IMPLEMENTAUDIT/runs/r1"
    shutil.copytree("fixtures/run-root-example", r_miss)
    (r_miss / "phases/phase-1.md").unlink()
    pm = subprocess.run(["bash", validator, str(r_miss)], capture_output=True, text=True)
    if pm.returncode == 0 or "ROADMAP names phase 1 but phases/phase-1.md is missing" not in (pm.stdout + pm.stderr):
        raise SystemExit(f"V74 missing phase-1.md failed: rc={pm.returncode} out={pm.stdout!r} err={pm.stderr!r}")
    print("PASS V74 missing phase-1.md refused with ROADMAP missing diagnostic")
    r_bp1 = td / "r-broken-p1/.IMPLEMENTAUDIT/runs/r1"
    shutil.copytree("fixtures/run-root-example", r_bp1)
    (r_bp1 / "phases/phase-1.md").unlink()
    try:
        (r_bp1 / "phases/phase-1.md").symlink_to(td / "no-such-phase.md")
    except OSError as error:
        if isinstance(error, FileExistsError) or sys.platform.startswith("linux"):
            raise
        print("NOTE V74 broken-phase-1 control skipped: symlinks unavailable")
    else:
        pb = subprocess.run(["bash", validator, str(r_bp1)], capture_output=True, text=True)
        if pb.returncode == 0 or "aliased phase" not in (pb.stdout + pb.stderr):
            raise SystemExit(f"V74 broken phase-1.md failed: rc={pb.returncode} out={pb.stdout!r} err={pb.stderr!r}")
        print("PASS V74 broken phase-1.md symlink refused as aliased phase")
PY

printf 'run-root-validation.test: ok\n'
