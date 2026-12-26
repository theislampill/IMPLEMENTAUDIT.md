#!/usr/bin/env bash
# phase-validation.test.sh — comprehensive test for validate-phase.sh
#
# Covers all required failure modes plus a valid full-spec fixture.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

if command -v python >/dev/null 2>&1; then
  py_cmd=(python)
elif command -v python3 >/dev/null 2>&1; then
  py_cmd=(python3)
elif command -v py >/dev/null 2>&1; then
  py_cmd=(py -3)
else
  printf 'phase-validation.test: Python is required\n' >&2
  exit 1
fi

pass=0
fail=0

check_pass() {
  local label="$1"
  local file="$2"
  if bash skills/implementaudit/scripts/validate-phase.sh "$file" >"$tmp/phase-pass.out" 2>"$tmp/phase-pass.err"; then
    pass=$((pass + 1))
  else
    printf 'phase-validation.test: UNEXPECTED FAIL for: %s\n' "$label" >&2
    fail=$((fail + 1))
    cat "$tmp/phase-pass.out" "$tmp/phase-pass.err" >&2
  fi
}

check_fail() {
  local label="$1"
  local file="$2"
  if bash skills/implementaudit/scripts/validate-phase.sh "$file" >/dev/null 2>&1; then
    printf 'phase-validation.test: UNEXPECTED PASS for: %s\n' "$label" >&2
    fail=$((fail + 1))
  else
    pass=$((pass + 1))
  fi
}

check_fail_contains() {
  local label="$1"
  local file="$2"
  local expected="$3"
  local out="$tmp/${label//[^A-Za-z0-9_]/_}.out"
  if bash skills/implementaudit/scripts/validate-phase.sh "$file" >"$out" 2>&1; then
    printf 'phase-validation.test: UNEXPECTED PASS for: %s\n' "$label" >&2
    cat "$out" >&2
    fail=$((fail + 1))
  elif grep -Fq "$expected" "$out"; then
    pass=$((pass + 1))
  else
    printf 'phase-validation.test: WRONG FAILURE for: %s\n' "$label" >&2
    printf 'phase-validation.test: expected diagnostic: %s\n' "$expected" >&2
    cat "$out" >&2
    fail=$((fail + 1))
  fi
}

# ------------------------------------------------------------------
# Helper: build a valid spec in a temp file
# ------------------------------------------------------------------
make_valid() {
  local dest="$1"
  cp fixtures/phase-validation/valid-full-spec.md "$dest"
}

# ------------------------------------------------------------------
# PASS: valid full spec fixture
# (The phase-goal.txt template contains placeholder content by design
#  and is not a filled-in spec; only validate filled-in fixtures.)
# ------------------------------------------------------------------
check_pass "valid-full-spec fixture" fixtures/phase-validation/valid-full-spec.md

# Exercise both declaration readers. No command from the record is executed.
"${py_cmd[@]}" -I -B - "$tmp" <<'PY'
from pathlib import Path
import shutil, subprocess, sys

spec = Path(sys.argv[1]) / "command forms.md"
source = Path("fixtures/run-root-example/phases/phase-1.md").read_text(encoding="utf-8")
row = next(line for line in source.splitlines() if line.startswith("- grep "))
steps = next(line for line in source.splitlines() if line.startswith("- Step 1:"))

def check(body, diagnostic=None, *options):
    spec.write_bytes(body.encode())
    p = subprocess.run([shutil.which("bash"), "skills/implementaudit/scripts/validate-phase.sh", spec.as_posix(), *options],
                       capture_output=True, encoding="utf-8")
    if p.returncode != int(bool(diagnostic)) or diagnostic and diagnostic not in p.stderr:
        raise SystemExit(f"phase record expected {diagnostic!r}: {p.returncode} {p.stderr}\n{body}")
    if diagnostic and "cannot authorize external" in diagnostic:
        refused = next(line[2:] for line in body.splitlines() if line.startswith("- ") and "coverage: full;" in line)
        if "refused command row: " + refused not in p.stderr or "cannot read refuses too" not in p.stderr:
            raise SystemExit(f"refusal must identify the full row and the limit: {p.stderr}")

# An identifier in a real step cannot discharge its verification duty.
for gap in (" ", "\u00a0"):
    for word in ("stop_condition", "stop_rule"):
        extra = f"-{gap}Step 2: Rename {word} — target: app.txt; change: update the key"
        missing = source.replace(steps, steps + "\n" + extra)
        complete = missing.replace(extra, extra + "; verify: grep stop app.txt; expected: exit 0")
        for mode in ((), ("--observe",), ("--observe", "--digest")):
            check(complete, None, *mode)
            check(missing, "each implementation step carries its own verify:", *mode)

def command(cmd, mark="-", local=False, log="evidence/unit.log"):
    entry = (f"{mark} {cmd} > {log} 2>&1 — property: structural; scope: unit tests; "
             f"coverage: full; capture: {log}; expected: exit 0")
    body = source.replace(row, entry)
    if local:
        body = body.replace("## Work", "unit_independence: independent\nchange_class: reversible-local\n\n## Work")
    return body

for mark in ("- [ ]", "*", "+", ">", "1."):
    check(command("npm test", mark))
    check(command('bash -lc "npm test | tail -5"', mark), "full capture cannot follow a pipe")
check(command('npx playwright test --project ssh tests/login --grep "a|b"'))
check(command('docker exec app sh -c "npm test | tail -5"'), "full capture cannot follow a pipe")
pipe = command("npm test").replace(" > evidence/unit.log 2>&1", " 2>&1 | tee evidence/unit.log")
check(pipe.replace("npm test", "set -Eeuo pipefail; npm test"))
check(pipe, "preserve producer exit authority")
anchor = 'bash "${IMPLEMENTAUDIT_SKILL_DIR:-skills/implementaudit}"/scripts/check-evidence-anchor.sh --mutation-window app.txt --expect anchor:Hello -- '
for good, bad in (("npm test", "npm run deploy:prod"), ("docker exec app npm test", "docker exec app kubectl apply -f app.yaml"),
                  ('bash "scripts/run checks.sh"', 'bash "scripts/deploy.sh"'),
                  (anchor + "git status", anchor + "git push origin main"),
                  (anchor + "npm test", anchor + "npm run deploy")):
    check(command(good, local=True))
    check(command(bad, local=True), "reversible-local cannot authorize external mutation commands")

# Exercise absolute POSIX and Git Bash drive spellings in the record itself.
spec = spec.parent / "capture" / "phases" / "phase-1.md"
spec.parent.mkdir(parents=True)
def shell_path(path):
    value = path.resolve().as_posix()
    return "/" + value[0].lower() + value[2:] if value[1:2] == ":" else value
for directory, reason in ((spec.parents[1], None), (spec.parents[2], "foreign repository capture")):
    name = shell_path(directory / "evidence" / "unit.log")
    check(command("npm test", log='"' + name + '"'), reason)
PY

# The shell surface alone cannot establish that ordered steps have verification.
mkdir "$tmp/no-python"
for tool in dirname sed cat bash; do
  ln -s "$(command -v "$tool")" "$tmp/no-python/$tool"
done
for spec in valid-full-spec negative-multistep-no-per-step-verify; do
  rc=0
  out=$(PATH="$tmp/no-python" "$BASH" skills/implementaudit/scripts/validate-phase.sh \
    "fixtures/phase-validation/$spec.md" 2>&1) || rc=$?
  [[ $rc == 2 && $out == *"Python is required for phase validation"* ]] ||
    { printf 'unexpected Python-free outcome: %s %s\n' "$rc" "$out" >&2; exit 1; }
done
PATH="$tmp/no-python" "$BASH" skills/implementaudit/scripts/validate-phase.sh --explain >/dev/null
rc=0
out=$(PATH="$tmp/no-python" "$BASH" skills/implementaudit/scripts/validate-phase.sh \
  --mutation-authority fixtures/phase-validation/valid-full-spec.md --phase 1 --step 1 \
  --repo-root "$repo_root" --run-root "$tmp" 2>&1) || rc=$?
[[ $rc == 2 && $out == *"Python is required"* ]] || { echo "missing runtime misclassified: $out" >&2; exit 1; }
rc=0
out=$(bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority \
  fixtures/phase-validation/valid-full-spec.md --step 2>&1) || rc=$?
[[ $rc == 2 && $out == *"missing value for --step"* ]] || exit 1

# ------------------------------------------------------------------
# Unit independence and ceremony proportionality (#83)
# ------------------------------------------------------------------
f="$tmp/independent_units.md"
make_valid "$f"
sed -i '/^Depends on phases:/a unit_independence: independent\nchange_class: reversible-local-multi' "$f"
sed -i 's/^- Create src\//- Unit 1: Create src\//; s/^- Add tests\//- Unit 2: Add tests\//; s/^- Register route/- Unit 3: Register route/' "$f"
check_pass "three independent units with approved class" "$f"

f="$tmp/ordered_units.md"
make_valid "$f"
sed -i '/^Depends on phases:/a unit_independence: ordered(route registration depends on handler)\nchange_class: reversible-local-multi' "$f"
sed -i 's/^- Create src\//- Unit 1: Create src\//; s/^- Add tests\//- Unit 2: Add tests\//; s/^- Register route/- Unit 3: Register route/' "$f"
check_pass "ordered units carry a reason" "$f"

# Keep each split input. Compare it with the exact same declarations in one
# section, so a duplicate-heading refusal cannot mask an earlier failure.
check_section_twins() {
  local part="$1" label="$2" split="$3" reason="${4:-}" single="$tmp/single-section.md"
  "${py_cmd[@]}" -I -B - "$split" "$part" "$single" <<'PY'
from pathlib import Path
import sys
source, part, target = sys.argv[1:]
data = Path(source).read_bytes()
gap = ("\n## Notes\n\n## " + part.lower() + "\n").encode()
if data.count(gap) != 1:
    raise SystemExit(f"expected one split in {part}")
Path(target).write_bytes(data.replace(gap, b"\n", 1))
PY
  if [[ -n $reason ]]; then
    check_fail_contains "$label" "$split" "$reason"
    check_fail_contains "single section: $label" "$single" "$reason"
  else
    check_fail_contains "$label" "$split" "part \"$part\" begins twice"
    check_pass "single section: $label" "$single"
  fi
}

f="$tmp/independent_missing_declarations.md"
make_valid "$f"
sed -i 's/^- Create src\//- Unit 1: Create src\//; s/^- Add tests\//- Unit 2: Add tests\//; s/^- Register route/- Unit 3: Register route/' "$f"
check_fail_contains "new phase with three units needs declarations" "$f" \
  "3+ declared units require unit_independence and change_class"

sed -i '/^- Unit 3:/i ## Notes\n\n## work' "$f"
check_fail_contains "split work still needs declarations" "$f" \
  "3+ declared units require unit_independence and change_class"
sed -i '/^Depends on phases:/a unit_independence: independent\nchange_class: reversible-local' "$f"
check_section_twins "Work" "split work with declarations" "$f"
sed -i '/^unit_independence:/d; /^change_class:/d; s/^## Implementation steps/ ## Implementation steps/' "$f"
check_section_twins "Work" "indented ordered steps cannot select legacy mode" "$f" \
  "3+ declared units require unit_independence and change_class"

f="$tmp/bad_independence.md"
make_valid "$f"
sed -i '/^Depends on phases:/a unit_independence: ordered\nchange_class: reversible-local-multi' "$f"
check_fail_contains "ordered declaration needs reason" "$f" \
  "unit_independence must be independent or ordered(<reason>)"

f="$tmp/bad_change_class.md"
make_valid "$f"
sed -i '/^Depends on phases:/a unit_independence: independent\nchange_class: low-risk' "$f"
check_fail_contains "change class must be approved" "$f" \
  "invalid change_class"

f="$tmp/class_laundering.md"
make_valid "$f"
sed -i '/^Depends on phases:/a unit_independence: independent\nchange_class: reversible-local' "$f"
sed -i '/^## Evidence required in transcript/i - gh release create v1.2.3 — property: provenance; scope: publishes an external release; expected: exit 0' "$f"
check_fail_contains "external mutation cannot be reversible-local" "$f" \
  "reversible-local cannot authorize external mutation commands"

sed -i '/^- gh release/i ## Notes\n\n## mandatory commands' "$f"
check_fail_contains "later external command cannot be reversible-local" "$f" \
  "reversible-local cannot authorize external mutation commands"
sed -i 's/publishes an external release/command 2 updates package/' "$f"
check_section_twins "Mandatory commands" "numbered scope cannot hide an external command" "$f" \
  "reversible-local cannot authorize external mutation commands"
sed -i 's/command 2 updates package/publishes an external release/' "$f"
sed -i 's/^change_class: reversible-local$/change_class: irreversible-local/' "$f"
check_section_twins "Mandatory commands" "irreversible local class cannot cover external commands" "$f" \
  "irreversible-local cannot authorize external mutation commands"
sed -i 's/^change_class: irreversible-local$/change_class: irreversible-external/' "$f"
check_section_twins "Mandatory commands" "external class with later external command" "$f"
sed -i 's/^change_class: irreversible-external$/change_class: reversible-local/' "$f"
sed -i '/^## mandatory commands/i ~~~~' "$f"
sed -i '/^- gh release/a ~~~~' "$f"
check_pass "illustrative external command is inert" "$f"
sed -i '/^~~~~$/d; s/gh release create/echo version/; s/publishes an external release/reports the version/' "$f"
check_section_twins "Mandatory commands" "later local command remains valid" "$f"
sed -i 's/reports the version/release inventory/' "$f"
check_section_twins "Mandatory commands" "scope prose does not classify a command" "$f"
sed -i 's/release inventory/branch update/;s/echo version v1.2.3/git push origin main/' "$f"
check_section_twins "Mandatory commands" "later git push cannot be local" "$f" \
  "reversible-local cannot authorize external mutation commands"
sed -i 's/git push origin main/git -C . push origin main/' "$f"
check_section_twins "Mandatory commands" "git global options retain push classification" "$f" \
  "reversible-local cannot authorize external mutation commands"
sed -i 's/git -C . push origin main/bash scripts\/build-release-asset.sh --check/' "$f"
check_section_twins "Mandatory commands" "local release asset validation" "$f"
sed -i 's/branch update/command 1 output/;s/^change_class: reversible-local$/change_class: irreversible-local/' "$f"
check_section_twins "Mandatory commands" "local action with numbered description" "$f"
sed -i 's/bash scripts\/build-release-asset.sh --check/git push origin main/' "$f"
check_section_twins "Mandatory commands" "numbered push description still classified" "$f" \
  "irreversible-local cannot authorize external mutation commands"
for prefix in 'time ' 'time -p -- ' '< input.txt ' 'env -- ' 'env -u CI ' 'command -- '; do
  sed "s/git push origin main/$prefix git push origin main/" "$f" > "$tmp/prefix.md"
  check_section_twins "Mandatory commands" "prefixed push $prefix" "$tmp/prefix.md" \
    "irreversible-local cannot authorize external mutation commands"
  sed -i 's/git push origin main/git branch --list release/' "$tmp/prefix.md"
  check_section_twins "Mandatory commands" "prefixed branch lookup $prefix" "$tmp/prefix.md"
done

# Fixture labels are independent expectations. Never execute the declarations.
"${py_cmd[@]}" -B - "$tmp/selector.md" <<'PY'
import subprocess, sys
from pathlib import Path
phase = Path(sys.argv[1])
base = Path("fixtures/phase-validation/valid-full-spec.md").read_text(encoding="utf-8")
base = base.replace("Depends on phases: none", "Depends on phases: none\nunit_independence: independent\nchange_class: reversible-local")
local = ["cat release", "ls deploy", "mkdir deploy", "rm -rf deploy",
         "grep -n publish README.md", "pytest -k release", "gh release view v0.4.1.0",
         "gh -R owner/repo release list", "git branch --list release", "docker image inspect release",
         "kubectl -n prod get pods", "npm --prefix app test", "echo 'git push | release'",
         "make -C deploy test", "cargo test", "mvn test", "dotnet publish -o ./release",
         "echo 'make {test,deploy}'", "X+=1 git status", "time -p CI=yes git status",
         'git -C "$folder" status', "make MODE=deploy test", 'make MODE="$value" test',
         "echo 'make {MODE=x,deploy}'", "git -C 'dir with spaces' status",
         "git -C 'literal$@' status", 'git -C "\\$@" status', 'git -C "cash$" status',
         r'git -C "\$(archive)" status', "git -C'$(archive)' status", "git -C '$(archive)' status",
         "make -- stage test", "make -C deploy test",
         'git -C"$dir/subdir" status', 'git -C"dir$folder" status',
         'git -C "${folder:-.}" status', "git -C '${!prefix@}' status"]
refuse = ["env -S \"git push\"", "sh -c \"git push origin main\"", "sudo --unknown arg git push",
          "docker image push example:v1", "docker --context prod push img",
          "kubectl -n prod apply -f x.yaml", "npm --prefix app publish",
          "gh -R owner/repo release create v1", "git --namespace foo push",
          "git 0<input push origin main", "git $verb", "echo ok && git push",
          "cargo publish", "mvn deploy", "make deploy", "docker stack --unknown x deploy",
          "./gradlew test :module:publish", "make -j4 test deploy", "twine upload dist/pkg",
          "make {test,deploy}", "make [d]eploy", "X+=1 git push", "time CI=yes git push",
          "time -p ! git push", "time -p X[0]+=1 env -- git push",
          "make {MODE=ci,deploy} test", "git -C {.,push} origin main",
          "make -C {.,deploy} test", "make --directory={src,deploy} test",
          "make ${TASK:=deploy}", "mvn ${TASK:-deploy}", "gradle ${TASK:=publish}",
          'git -C "$@" status', 'env -C $dirs git status', 'make MODE=$goals test',
          "make -- build -C deploy", "make -k -- test -f deploy", 'make -- test -C "$goal"',
          'git -C "$(archive)" status', r'git -C "\$(archive)" push',
          'git -C "${!prefix@}" status', 'git -C "${names[@]}" status',
          'git -C"${x:+}" . push', 'git -C"$empty" . push',
          'env "-C${dir:+}" project git push origin main']
for prefix in ("env -C /tmp", "sudo -g wheel", 'time -f "%e"', "{fd}<input",
               'CI=yes env -u LANG command --', "2>errors sudo -u owner env --"):
    local.append(prefix + " git status")
    refuse.append(prefix + " git push origin main")
for i, cmd in enumerate(local + refuse):
    data = base.replace("npm run build — property:", cmd + " — property:")
    data = data.replace("## Work", " ##\tWork").replace("## Rollback", "  ## Rollback")
    assert cmd + " — property:" in data and "change_class: reversible-local" in data
    phase.write_bytes(data.encode())
    run = subprocess.run(["bash", "skills/implementaudit/scripts/validate-phase.sh", str(phase)]
                         + (["--observe"] if i % 2 else []), capture_output=True, text=True)
    adverse = i >= len(local)
    error = "validate-phase: reversible-local cannot authorize external mutation commands"
    if (run.returncode != int(adverse) or (error in run.stderr.splitlines()) != adverse
            or phase.read_bytes() != data.encode()):
        sys.exit(f"selector {cmd!r}: {run.returncode} {run.stderr}")
PY
sed 's/^## Implementation steps/ ## Implementation steps/' \
  fixtures/phase-validation/negative-multistep-no-per-step-verify.md > "$tmp/indented.md"
check_fail_contains "indented ordered steps need verification" "$tmp/indented.md" \
  "carries its own verify:"

f="$tmp/external_amortization.md"
make_valid "$f"
sed -i '/^Depends on phases:/a unit_independence: independent\nchange_class: irreversible-external' "$f"
sed -i '/^## Work/a - Unit 1: publish package A\n- Unit 2: publish package B\n- Unit 3: publish package C\n- Use one review per batch.' "$f"
check_fail_contains "irreversible external work cannot amortize ceremony" "$f" \
  "irreversible-external keeps full ceremony per unit"

f="$tmp/legacy_units.md"
make_valid "$f"
sed -i 's/^- Create src\//- Unit 1: Create src\//; s/^- Add tests\//- Unit 2: Add tests\//; s/^- Register route/- Unit 3: Register route/' "$f"
sed -i '/^## Implementation steps (ordered)$/,/^## Scope boundaries$/{/^## Scope boundaries$/!d}' "$f"
out="$tmp/legacy_units.out"
if bash skills/implementaudit/scripts/validate-phase.sh "$f" >"$out" 2>&1 \
    && grep -Fq "WARNING legacy spec" "$out" \
    && grep -Fq "unit declarations" "$out"; then
  pass=$((pass + 1))
else
  printf 'phase-validation.test: legacy unit declarations must pass WITH warning\n' >&2
  cat "$out" >&2
  fail=$((fail + 1))
fi

# ------------------------------------------------------------------
# FAIL: missing IMPLEMENTAUDIT_PHASE_START
# ------------------------------------------------------------------
f="$tmp/no_phase_start.md"
make_valid "$f"
sed -i 's/IMPLEMENTAUDIT_PHASE_START/REMOVED_MARKER/' "$f"
check_fail "missing IMPLEMENTAUDIT_PHASE_START" "$f"

# ------------------------------------------------------------------
# FAIL: missing IMPLEMENTAUDIT_PHASE_VERIFY
# ------------------------------------------------------------------
f="$tmp/no_phase_verify.md"
make_valid "$f"
sed -i 's/IMPLEMENTAUDIT_PHASE_VERIFY/REMOVED_MARKER/' "$f"
check_fail "missing IMPLEMENTAUDIT_PHASE_VERIFY" "$f"

# ------------------------------------------------------------------
# FAIL: missing AGENTS_UPDATE_DECISION
# ------------------------------------------------------------------
f="$tmp/no_agents.md"
make_valid "$f"
sed -i 's/AGENTS_UPDATE_DECISION/REMOVED_MARKER/' "$f"
check_fail "missing AGENTS_UPDATE_DECISION" "$f"

# ------------------------------------------------------------------
# FAIL: missing CONTINUITY_DECISION
# ------------------------------------------------------------------
f="$tmp/no_continuity.md"
make_valid "$f"
sed -i 's/CONTINUITY_DECISION/REMOVED_MARKER/' "$f"
check_fail "missing CONTINUITY_DECISION" "$f"

# ------------------------------------------------------------------
# FAIL: missing IMPLEMENTAUDIT_PHASE_DONE
# ------------------------------------------------------------------
f="$tmp/no_phase_done.md"
make_valid "$f"
sed -i 's/IMPLEMENTAUDIT_PHASE_DONE/REMOVED_MARKER/' "$f"
check_fail "missing IMPLEMENTAUDIT_PHASE_DONE" "$f"

# ------------------------------------------------------------------
# FAIL: missing Run root
# ------------------------------------------------------------------
f="$tmp/no_run_root.md"
make_valid "$f"
sed -i 's/^Run root:.*//' "$f"
check_fail "missing Run root" "$f"

# ------------------------------------------------------------------
# FAIL: missing Baseline ref
# ------------------------------------------------------------------
f="$tmp/no_baseline.md"
make_valid "$f"
sed -i 's/^Baseline ref:.*//' "$f"
check_fail "missing Baseline ref" "$f"

# ------------------------------------------------------------------
# FAIL: missing Owner/source
# ------------------------------------------------------------------
f="$tmp/no_owner.md"
make_valid "$f"
sed -i 's/^Owner\/source:.*//' "$f"
check_fail "missing Owner/source" "$f"

# ------------------------------------------------------------------
# FAIL: missing Task
# ------------------------------------------------------------------
f="$tmp/no_task.md"
make_valid "$f"
sed -i 's/^Task:.*//' "$f"
check_fail "missing Task" "$f"

# ------------------------------------------------------------------
# FAIL: missing Type
# ------------------------------------------------------------------
f="$tmp/no_type.md"
make_valid "$f"
sed -i 's/^Type:.*//' "$f"
check_fail "missing Type" "$f"

# ------------------------------------------------------------------
# FAIL: missing Depends on phases
# ------------------------------------------------------------------
f="$tmp/no_depends.md"
make_valid "$f"
sed -i 's/^Depends on phases:.*//' "$f"
check_fail "missing Depends on phases" "$f"

# ------------------------------------------------------------------
# FAIL: missing ## Work section
# ------------------------------------------------------------------
f="$tmp/no_work.md"
make_valid "$f"
sed -i 's/^## Work\r\{0,1\}$/## REMOVED/' "$f"
check_fail "missing ## Work section" "$f"

# ------------------------------------------------------------------
# FAIL: missing ## Acceptance criteria section
# ------------------------------------------------------------------
f="$tmp/no_ac_section.md"
make_valid "$f"
sed -i 's/^## Acceptance criteria.*/## REMOVED/' "$f"
check_fail "missing ## Acceptance criteria section" "$f"

# ------------------------------------------------------------------
# FAIL: placeholder-only acceptance criteria
# ------------------------------------------------------------------
f="$tmp/placeholder_ac.md"
make_valid "$f"
sed -i 's/^- `npm run build`.*/- {{CRITERION_1}}/' "$f"
sed -i 's/^- `npm test.*/- {{CRITERION_2}}/' "$f"
sed -i 's|^- GET /api/settings.*|- {{CRITERION_3}}|' "$f"
check_fail_contains "placeholder-only acceptance criteria" "$f" "## Acceptance criteria needs at least one non-placeholder"

# ------------------------------------------------------------------
# FAIL: missing ## Mandatory commands section
# ------------------------------------------------------------------
f="$tmp/no_mandatory.md"
make_valid "$f"
sed -i 's/^## Mandatory commands.*/## REMOVED/' "$f"
check_fail "missing ## Mandatory commands section" "$f"

# ------------------------------------------------------------------
# FAIL: mandatory commands without expected success shape
# ------------------------------------------------------------------
f="$tmp/no_command_expected.md"
make_valid "$f"
sed -i 's/^-[[:space:]]*npm run build.*/- npm run build/' "$f"
sed -i 's/^-[[:space:]]*npm test.*/- npm test -- --testPathPattern=settings/' "$f"
check_fail "mandatory commands without expected success shape" "$f"

# ------------------------------------------------------------------
# FAIL: placeholder-only mandatory commands
# ------------------------------------------------------------------
f="$tmp/placeholder_mc.md"
make_valid "$f"
sed -i 's/^- npm run build.*/- {{COMMAND_1}}/' "$f"
sed -i 's/^- npm test.*/- {{COMMAND_2}}/' "$f"
check_fail_contains "placeholder-only mandatory commands" "$f" "## Mandatory commands needs at least one non-placeholder"

# ------------------------------------------------------------------
# FAIL: missing ## Evidence required section
# ------------------------------------------------------------------
f="$tmp/no_evidence.md"
make_valid "$f"
sed -i 's/^## Evidence required in transcript\r\{0,1\}$/## REMOVED/' "$f"
check_fail "missing ## Evidence required section" "$f"

# ------------------------------------------------------------------
# FAIL: missing ## Rollback section
# ------------------------------------------------------------------
f="$tmp/no_rollback.md"
make_valid "$f"
sed -i 's/^## Rollback \/ defer path\r\{0,1\}$/## REMOVED/' "$f"
check_fail "missing ## Rollback section" "$f"

# ------------------------------------------------------------------
# FAIL: missing ## Current state excerpts section
# ------------------------------------------------------------------
f="$tmp/no_current_state.md"
make_valid "$f"
sed -i 's/^## Current state excerpts\r\{0,1\}$/## REMOVED/' "$f"
check_fail "missing ## Current state excerpts section" "$f"

# ------------------------------------------------------------------
# FAIL: missing ## Maintenance notes section
# ------------------------------------------------------------------
f="$tmp/no_maintenance_notes.md"
make_valid "$f"
sed -i 's/^## Maintenance notes\r\{0,1\}$/## REMOVED/' "$f"
check_fail "missing ## Maintenance notes section" "$f"

# ------------------------------------------------------------------
# FAIL: missing Markdown fallback status
# ------------------------------------------------------------------
f="$tmp/no_markdown_fallback.md"
make_valid "$f"
sed -i '/^Markdown fallback:/d' "$f"
check_fail "missing Markdown fallback status" "$f"

# ------------------------------------------------------------------
# Evidence property tags (#3)
# ------------------------------------------------------------------
# FAIL: mixed tagged/untagged mandatory commands (newly authored spec)
f="$tmp/mixed_property_tags.md"
make_valid "$f"
sed -i 's/- npm run build .* property: behavioral; acceptance: non-textual; scope: [^;]*; expected:/- npm run build - expected:/' "$f"
check_fail_contains "mixed property tags" "$f" "mixes tagged and untagged"

# FAIL: invalid property tag (authorization is not an evidence property)
f="$tmp/invalid_property_tag.md"
make_valid "$f"
sed -i 's/property: behavioral; acceptance: non-textual; scope: the app compiles from current sources;/property: authorization; scope: x;/' "$f"
check_fail_contains "invalid property tag" "$f" "invalid evidence property tag"

# PASS with warning: fully untagged legacy spec
f="$tmp/legacy_untagged.md"
make_valid "$f"
sed -i 's/property: behavioral; acceptance: non-textual; scope: [^;]*; expected:/expected:/g' "$f"
out="$tmp/legacy_untagged.out"
if bash skills/implementaudit/scripts/validate-phase.sh "$f" >"$out" 2>&1 \
    && grep -q "WARNING legacy spec" "$out"; then
  pass=$((pass + 1))
else
  printf 'phase-validation.test: legacy untagged spec must pass WITH warning\n' >&2
  cat "$out" >&2
  fail=$((fail + 1))
fi

# FAIL: prefix alias of a valid class is an INVALID tag, never a silent
# downgrade to legacy (Fable review of PR #25: "structurally" matched
# neither the tag nor the bad-tag regex and passed as legacy-with-warning).
f="$tmp/alias_property_tag.md"
make_valid "$f"
sed -i 's/property: behavioral/property: behaviorally/g' "$f"
check_fail_contains "prefix-alias property tag" "$f" "invalid evidence property tag"

# FAIL: property tag without scope — the tag alone cannot say what the
# check actually tests (issue #3 required property PLUS plain-language
# scope on new-format commands).
f="$tmp/tag_without_scope.md"
make_valid "$f"
sed -i 's/; scope: [^;]*;/;/g' "$f"
check_fail_contains "property tag without scope" "$f" "lacks \`scope:\`"

# ------------------------------------------------------------------
# Reconstructibility (#50): ordered steps, per-step verification,
# scope boundaries, plan-specific STOP conditions
# ------------------------------------------------------------------
# FAIL: vague step language (fixture counter-example)
check_fail_contains "vague step language" \
  fixtures/phase-validation/negative-vague-steps.md \
  "vague step language"

# FAIL: multi-step spec without per-step verification (fixture counter-example)
check_fail_contains "multi-step without per-step verify" \
  fixtures/phase-validation/negative-multistep-no-per-step-verify.md \
  "carries its own verify:"

# FAIL: boilerplate STOP conditions (fixture counter-example)
check_fail_contains "boilerplate STOP conditions" \
  fixtures/phase-validation/negative-boilerplate-stop.md \
  "boilerplate STOP conditions"

# FAIL: new-format spec missing Out of scope
f="$tmp/no_out_of_scope.md"
make_valid "$f"
sed -i 's/^Out of scope:.*$/Removed boundary line./' "$f"
check_fail_contains "new-format spec without Out of scope" "$f" \
  "Out of scope"

# FAIL: vague language injected into a valid spec's steps
f="$tmp/vague_injected.md"
make_valid "$f"
sed -i 's/- Step 3: Register the route.*/- Step 3: Register the route — target: src\/app.ts; change: update the relevant files as needed; verify: npm test; expected: exit 0/' "$f"
check_fail_contains "vague language injected into steps" "$f" \
  "vague step language"

# PASS with warning: legacy spec without ordered Implementation steps
f="$tmp/legacy_no_steps.md"
make_valid "$f"
sed -i '/^## Implementation steps (ordered)$/,/^## Scope boundaries$/{/^## Scope boundaries$/!d}' "$f"
out="$tmp/legacy_no_steps.out"
if bash skills/implementaudit/scripts/validate-phase.sh "$f" >"$out" 2>&1 \
    && grep -q "no ordered" "$out"; then
  pass=$((pass + 1))
else
  printf 'phase-validation.test: legacy spec without steps must pass WITH warning\n' >&2
  cat "$out" >&2
  fail=$((fail + 1))
fi

# Shipped phase-spec fixtures stay LF-only: PR #25's migration rewrote
# three fixtures with CRLF, hiding a 7-line substantive change inside a
# 221-line line-ending churn (Fable review of PR #25).
for spec in fixtures/phase-design/dmadv-greenfield-phase.md \
            fixtures/phase-validation/valid-full-spec.md \
            fixtures/phase-validation/negative-vague-steps.md \
            fixtures/phase-validation/negative-multistep-no-per-step-verify.md \
            fixtures/phase-validation/negative-boilerplate-stop.md \
            fixtures/run-root-example/phases/phase-1.md \
            fixtures/e2e-mini-audit-loop/phase-1.md; do
  if tr -dc '\r' < "$spec" | grep -q .; then
    printf 'phase-validation.test: CRLF found in shipped fixture %s\n' \
      "$spec" >&2
    fail=$((fail + 1))
  else
    pass=$((pass + 1))
  fi
done

# ------------------------------------------------------------------
# R0024 phase-derived destructive authority. The authority projection is a
# deterministic receipt from the validated phase, not caller-selected paths.
# ------------------------------------------------------------------
# The validated projection is repository-relative. Own its entire fixture
# namespace under the per-run EXIT trap, including interrupted attempts.
repo_root="$tmp/authority-repo"
authority_run="$repo_root/.IMPLEMENTAUDIT/runs/authority-Ab3Kx9"
authority_phase="$authority_run/phases/phase-2.md"
mkdir -p "$(dirname "$authority_phase")"
cp fixtures/phase-validation/valid-full-spec.md "$authority_phase"
printf 'claim_id=0123456789abcdef0123456789abcdef\n' > "$authority_run/.claimed"
printf '| 2 | mutation authority fixture |\n' > "$authority_run/ROADMAP.md"
"${py_cmd[@]}" - "$authority_phase" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1]); text=p.read_text(encoding='utf-8')
text=text.replace('Run root: .IMPLEMENTAUDIT/runs/add-settings-Xy9Zq1',
                  'Run root: .IMPLEMENTAUDIT/runs/authority-Ab3Kx9')
text=text.replace('Phase: 1 of 3', 'Phase: 2 of 3')
text=text.replace(
    '- Step 1: Create the settings route — target: src/routes/settings.ts (registerSettingsRoutes); change: add GET /api/settings handler behind requireAuth from src/middleware/auth.ts; verify: npm run build; expected: exit 0 with no errors',
    '- Step 1: Create the settings route — target: src/routes/settings.ts (registerSettingsRoutes); change: add GET /api/settings handler behind requireAuth from src/middleware/auth.ts; verify: npm run build; expected: exit 0 with no errors\n  mutation-authority: {"operation":"replace","source":"src/routes/settings.ts","destination":null}')
text=text.replace('In scope: src/routes/settings.ts, tests/settings.test.ts, src/app.ts',
                  'In scope: src/routes/settings.ts, tests/settings.test.ts, src/app.ts\nMutation scope: {"in":["src/routes/settings.ts"],"out":["README.md"]}')
p.write_text(text,encoding='utf-8')
PY
authority_out="$tmp/authority.out"
if bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority "$authority_phase" --phase 2 --step 1 --repo-root "$repo_root" --run-root "$authority_run" >"$authority_out" 2>"$tmp/authority.err" \
  && "${py_cmd[@]}" - "$authority_out" "$tmp/authority.err" <<'PY'
import hashlib,json,sys
from pathlib import Path
def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':')).encode()
payload=dict(phase=2,step=1,run_root='.IMPLEMENTAUDIT/runs/authority-Ab3Kx9',
             operation='replace',source='src/routes/settings.ts',destination=None,
             mutation_scope={'in':['src/routes/settings.ts'],'out':['README.md']})
binding=dict(schema='implementaudit.phase-mutation-authority-binding.v1',
             claim_id='0123456789abcdef0123456789abcdef',owner_source='src/routes/settings.ts',
             baseline_ref='abc123def456',**payload)
want=dict(schema='implementaudit.phase-mutation-authority.v1',**payload,
          authority_binding_sha256=hashlib.sha256(canonical(binding)).hexdigest())
def unique(pairs):
    if len(pairs)!=len(dict(pairs)):raise ValueError('duplicate grant key')
    return dict(pairs)
def matches(raw,err):
    try: obj=json.loads(raw,object_pairs_hook=unique)
    except ValueError:return False
    return not err and raw.endswith(b'\n') and raw.count(b'\n')==1 and canonical(obj)==canonical(want)
raw,err=map(lambda name:Path(name).read_bytes(),sys.argv[1:])
if not matches(raw,err):raise SystemExit('unexpected grant, binding, framing or stderr')
for altered,noise in [(raw,b'warning'),(b'{"phase":2,'+canonical(want)[1:]+b'\n',b''),
                      (canonical(dict(want,extra=True))+b'\n',b''),
                      (canonical(dict(want,step=True))+b'\n',b''),
                      (canonical(dict(want,authority_binding_sha256='0'*64))+b'\n',b'')]:
    if matches(altered,noise):raise SystemExit('accepted altered grant')
PY
then
  pass=$((pass + 1))
else
  printf 'phase-validation.test: mutation authority projection must be exact JSON\n' >&2
  cat "$authority_out" "$tmp/authority.err" >&2
  fail=$((fail + 1))
fi

# All projection negatives must be silent on stdout, with the entire
# expected error on stderr. Successful controls retain the exact grant.
expect_projection() {
  local label="$1" reason="${2:-}" rc=0
  local out="$tmp/projection.out" err="$tmp/projection.err"
  bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority "$authority_phase" \
    --phase 2 --step 1 --repo-root "$repo_root" --run-root "$authority_run" >"$out" 2>"$err" || rc=$?
  if [[ -n $reason ]]; then
    printf 'validate-phase: mutation authority %s\n' "$reason" > "$tmp/expected-err"
    if [[ $rc == 1 && ! -s $out ]] && cmp -s "$tmp/expected-err" "$err"; then return 0; fi
  elif [[ $rc == 0 && ! -s $err ]] && cmp -s "$authority_out" "$out"; then
    return 0
  fi
  printf 'phase-validation.test: %s, expected %s, got exit %s\nstdout:\n' \
    "$label" "${reason:-the exact original grant}" "$rc" >&2
  cat "$out" >&2
  printf 'stderr:\n' >&2
  cat "$err" >&2
  exit 1
}

# A numbered issue is not a second mutation-authority phase.
(
  spec="$authority_run/ROADMAP.md"
  cp "$spec" "$tmp/headerless.md"
  printf '| Phase | Objective | Status | # |\n|---|---|---|---|\n| 2 | repair | open | 1 |\n' > "$spec"
  expect_projection 'numbered issue column'
  for gap in '' 'One more:' '## Additional phases' $'## Execution\n\nOne more came later.'; do
    printf '| Phase | Objective | Status | # |\n|---|---|---|---|\n| 2 | repair | open | 1 |\n\n%s\n\n| 2 | another | open | 7 |\n' "$gap" > "$spec"
    expect_projection "duplicate phase after '$gap'" 'ROADMAP does not contain exactly one matching phase row'
  done
  printf '| Phase | Objective | Status |\n|---|---|---|\n| 2 | repair | open |\n\n' > "$spec"
  printf '| # | Issue | Status |\n|---|---|---|\n| 2 | distinct | done |\n' >> "$spec"
  column_reason='write each live ROADMAP phase row at column one outside code blocks; label an example block example'
  missing_reason='ROADMAP does not contain exactly one matching phase row'
  cp "$spec" "$tmp/with-issue.md"
  for pad in ' ' '  ' '    ' $'\t'; do
    sed "3s/^/$pad/" "$tmp/with-issue.md" > "$spec"
    expect_projection "indented phase, width ${#pad}" "$column_reason"
    sed "1s/^/$pad/" "$tmp/headerless.md" > "$spec"
    expect_projection "indented headerless phase, width ${#pad}" "$column_reason"
    sed "7s/^/$pad/" "$tmp/with-issue.md" > "$spec"
    expect_projection "indented issue, width ${#pad}"
  done
  cp "$tmp/with-issue.md" "$spec"
  expect_projection 'live phase with separate issue'
  printf '\n~~~\n| Phase | Objective | Status |\n|---|---|---|\n| 2 | example | open |\n~~~\n' >> "$spec"
  expect_projection 'unlabelled fenced phase beside live row' "$column_reason"
  sed -i '1,4d' "$spec"
  expect_projection 'unlabelled fenced phase without live row' "$missing_reason"
  sed '1,4d' "$tmp/with-issue.md" > "$spec"
  expect_projection 'issue only' "$missing_reason"
  cp "$tmp/with-issue.md" "$spec"
  printf '\n~~~example\n| Phase | Objective | Status |\n|---|---|---|\n| 2 | example | open |\n~~~\n' >> "$spec"
  expect_projection 'explicit example beside live row'
  sed -i '1,4d' "$spec"
  expect_projection 'issue and explicit example without live row' "$missing_reason"
  cp "$tmp/headerless.md" "$spec"
)

authority_saved="$tmp/authority-saved.md"
cp "$authority_phase" "$authority_saved"
# The mutation projection and the ordinary phase reader must agree.
(
  sed 's/^Phase: 2 of 3/**Phase:** phases\/phase-2.md/' "$authority_saved" > "$authority_phase"
  expect_projection 'named phase'
  # A real numbered step with a nonbreaking space still needs its
  # verification when projecting the requested step's mutation scope.
  "${py_cmd[@]}" - "$authority_saved" "$authority_phase" <<'PY'
import sys
from pathlib import Path
source, target = map(Path, sys.argv[1:])
lines = source.read_text(encoding="utf-8").splitlines()
i, = [n for n, line in enumerate(lines) if line.startswith("- Step 1:")]
lines[i] = "-\u00a0Step 1: Rename stop_condition - target: src/routes/settings.ts (registerSettingsRoutes)"
target.write_bytes(("\n".join(lines) + "\n").encode())
PY
  expect_retained_step() {
    local label="$1" reason="${2:-}" rc=0
    local out="$tmp/retained.out" err="$tmp/retained.err"
    bash skills/implementaudit/scripts/validate-phase.sh "$authority_phase" --observe \
      --retained-run "$authority_run" >"$out" 2>"$err" || rc=$?
    # Keep the first deciding diagnostic. A later matching line must not
    # conceal an earlier error. The fixture's legacy coverage warning is inert.
    local first='' line
    while IFS= read -r line || [[ -n $line ]]; do
      [[ $line == 'validate-phase: WARNING legacy coverage bank - new commands require property, scope and coverage' ]] && continue
      first="$line"
      break
    done <"$err"
    if [[ -n $reason ]]; then
      if [[ $rc == 1 && ! -s $out && $first == "$reason"* ]]; then return 0; fi
    elif [[ $rc == 0 && -z $first ]] && cmp -s "$out" <(printf 'validate-phase: retained observation ok\n'); then
      return 0
    fi
    printf 'phase-validation.test: %s, expected %s, got exit %s\nstdout:\n' \
      "$label" "${reason:-retained observation}" "$rc" >&2
    cat "$out" >&2
    printf 'stderr:\n' >&2
    cat "$err" >&2
    exit 1
  }
  # This earlier verification failure takes priority over a missing change.
  expect_retained_step 'missing verification' 'validate-phase: each implementation step carries its own verify:'
  expect_projection 'missing verification' 'requires an ordinary valid phase'
  sed -i '/Step 1: Rename stop_condition/s/$/; verify: npm run build; expected: exit 0/' "$authority_phase"
  field_reason='step 1 has not target, change, verify and expected in this order'
  check_step_refusal() {
    expect_retained_step "$1" "validate-phase: strict-reader.py: REFUSE line 30: $field_reason."
    expect_projection "$1" "$field_reason"
  }
  check_step_refusal 'missing change'

  # Vary the declaration alone. The same authority line, scope and selectors
  # must be checked on both routes. No command in these fixtures is executed.
  "${py_cmd[@]}" -I -B - "$authority_phase" "$tmp" <<'PY'
from pathlib import Path
import sys
source, work = map(Path, sys.argv[1:])
data = source.read_bytes()
title = "-\u00a0Step 1: Rename stop_condition - target: src/routes/settings.ts (registerSettingsRoutes)"
tail = "; verify: npm run build; expected: exit 0\n"
original = (title + tail).encode()
if data.count(original) != 1:
    raise SystemExit("missing the unique nonbreaking-space step without change")
rename = "rename stop_condition to retry_limit"
variants = {
    "exchange": "; exchange: USD",
    "bracketed": "; (exchange: USD)",
    "nested": "; (literal; change: " + rename + ")",
    "empty": "; change: ",
    "repeated": "; change: " + rename + "; change: rename stop_condition to max_retries",
    "quoted": '; note: "literal; change: ' + rename + '"',
    "code": "; `change:` " + rename,
    "unbounded": "; note change: " + rename,
    "complete": "; change: " + rename,
    "punctuation": "; change: " + rename + ' (keep "x; change: y" and exchange: USD)',
}
for name, fields in variants.items():
    (work / ("step-" + name + ".md")).write_bytes(
        data.replace(original, (title + fields + tail).encode(), 1))
PY
  for variant in exchange bracketed nested empty repeated quoted code unbounded; do
    cp "$tmp/step-$variant.md" "$authority_phase"
    check_step_refusal "$variant"
  done
  for variant in complete punctuation; do
    cp "$tmp/step-$variant.md" "$authority_phase"
    expect_retained_step "$variant"
    expect_projection "$variant"
  done
  # Only step 1 declares mutation authority. Step 2 must still be a complete step.
  sed '/^- Step 2:/s/; change: [^;]*; verify:/; verify:/' "$authority_saved" > "$authority_phase"
  second_reason='step 2 has not target, change, verify and expected in this order'
  expect_retained_step 'incomplete second step' "validate-phase: strict-reader.py: REFUSE line 32: $second_reason."
  expect_projection 'incomplete second step' "$second_reason"
  cp "$authority_saved" "$authority_phase"
  expect_retained_step 'complete second step'
  expect_projection 'complete second step'
  sed 's/^Phase: 2 of 3/**Phase:** phases\/phase-3.md/' "$authority_saved" > "$authority_phase"
  expect_projection 'wrong phase' 'Phase header does not equal requested phase'
  cp "$authority_saved" "$authority_phase"
)
for declaration in '  Scarce resource budget: 2 model-calls' 'Scarce resource budget : 2 calls' \
  'Scarce resource budget: ' $'Scarce resource budget: none\n\tScarce resource budget: 1 call' \
  $'Scarce resource budget: 1 call\n Scarce resource budget: none'; do
  { cat "$authority_saved"; printf '\n%s\n' "$declaration"; } > "$authority_phase"
  if bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority "$authority_phase" --phase 2 --step 1 --repo-root "$repo_root" --run-root "$authority_run" >"$tmp/grant" 2>"$tmp/refusal"; then
    echo "scarce budget escaped observation" >&2
    exit 1
  fi
  test ! -s "$tmp/grant"
  grep -q 'mutation authority requires an ordinary valid phase' "$tmp/refusal"
done
for cmd in 'X+=1 git push' 'time CI=yes git push' 'make {test,deploy}' \
  'make {MODE=ci,deploy} test' 'git -C {.,push} origin main' 'make ${GOAL:=deploy}' \
  'git -C"${x:+}" . push' 'git -C "${!prefix@}" status'; do
  sed -e '/^Depends on phases:/a unit_independence: independent\nchange_class: reversible-local' \
      -e "s/npm run build — property:/$cmd — property:/" "$authority_saved" > "$authority_phase"
  if bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority "$authority_phase" --phase 2 --step 1 --repo-root "$repo_root" --run-root "$authority_run" >"$tmp/grant" 2>"$tmp/refusal"; then
    echo "external selector escaped observation" >&2
    exit 1
  fi
  test ! -s "$tmp/grant"
  grep -q 'mutation authority requires an ordinary valid phase' "$tmp/refusal"
done
cp "$authority_saved" "$authority_phase"
# Switch only the controlled phase after real observation. No declared
# command or rehearsal is executed, and no projection may escape on drift.
(
  export CONTROL_PHASE_PATH="$authority_phase" CONTROL_REPLACEMENT="$tmp/replacement.md"
  export CONTROL_SHELL="$BASH" CONTROL_SEEN="$tmp/after-observe"
  mkdir "$tmp/hook"
  cat > "$tmp/hook/bash" <<'HOOK'
#!/bin/bash
set -eu
"$CONTROL_SHELL" "$@"
if [[ $1 == *validate-phase.sh && ${3:-} == --observe ]]; then
  cp "$CONTROL_REPLACEMENT" "$CONTROL_PHASE_PATH"
  printf 'observed\n' > "$CONTROL_SEEN"
fi
HOOK
  chmod +x "$tmp/hook/bash"
  for variant in same budget action grant; do
    cp "$authority_saved" "$authority_phase"
    : > "$CONTROL_SEEN"
    case "$variant" in
      same) cp "$authority_saved" "$CONTROL_REPLACEMENT" ;;
      budget) { cat "$authority_saved"; printf '\nScarce resource budget: 2 calls\n'; } > "$CONTROL_REPLACEMENT" ;;
      action) sed -e '/^Depends on phases:/a unit_independence: independent\nchange_class: reversible-local' \
                  -e 's/npm run build — property:/git push — property:/' "$authority_saved" > "$CONTROL_REPLACEMENT" ;;
      grant) sed 's/"operation":"replace"/"operation":"delete"/' "$authority_saved" > "$CONTROL_REPLACEMENT" ;;
    esac
    rc=0
    PATH="$tmp/hook:$PATH" "$CONTROL_SHELL" skills/implementaudit/scripts/validate-phase.sh \
      --mutation-authority "$authority_phase" --phase 2 --step 1 --repo-root "$repo_root" \
      --run-root "$authority_run" >"$tmp/grant" 2>"$tmp/refusal" || rc=$?
    test -s "$CONTROL_SEEN"
    cmp "$CONTROL_REPLACEMENT" "$authority_phase"
    if [[ $variant == same ]]; then
      test "$rc" = 0
      cmp "$authority_out" "$tmp/grant"
    else
      test "$rc" = 1 && test ! -s "$tmp/grant" || exit 1
      grep -Fxq 'validate-phase: mutation authority phase changed after observation' "$tmp/refusal"
    fi
  done
  cp "$authority_saved" "$authority_phase"
)
# Exercise the last read after a successful projection, before publication.
# Interpose only on the isolated phase verifier's final Python read.
(
  export TEST_PHASE_PATH="$authority_phase" TEST_INTERPRETER
  TEST_INTERPRETER="$(command -v "${py_cmd[0]}")"
  mkdir "$tmp/last-read"
  cat > "$tmp/last-read/python" <<'HOOK'
#!/bin/bash
set -eu
if [[ $1 == -B && ${2:-} == -c && ${3:-} == *'phase.read_bytes()'* && ${4:-} == "$TEST_PHASE_PATH" ]]; then
  if [[ $TEST_FINAL_MODE == unavailable ]]; then exit 1; fi
  printf '\nScarce resource budget: 2 calls\n' >> "$TEST_PHASE_PATH"
fi
exec "$TEST_INTERPRETER" "$@"
HOOK
  chmod +x "$tmp/last-read/python"
  for variant in unavailable drift; do
    cp "$authority_saved" "$authority_phase"
    rc=0
    TEST_FINAL_MODE="$variant" PATH="$tmp/last-read:$PATH" "$BASH" skills/implementaudit/scripts/validate-phase.sh \
      --mutation-authority "$authority_phase" --phase 2 --step 1 --repo-root "$repo_root" \
      --run-root "$authority_run" >"$tmp/grant" 2>"$tmp/refusal" || rc=$?
    test "$rc" = 1 && test ! -s "$tmp/grant" || exit 1
    if [[ $variant == unavailable ]]; then
      grep -Fxq 'validate-phase: mutation authority final phase read unavailable' "$tmp/refusal"
    else
      grep -Fxq 'validate-phase: mutation authority phase changed before publication' "$tmp/refusal"
    fi
  done
  cp "$authority_saved" "$authority_phase"
)
{
  cat "$authority_saved"
  printf '\n~~~\n'
  cat "$authority_saved"
  printf '\n~~~\n'
} > "$authority_phase"
bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority "$authority_phase" --phase 2 --step 1 --repo-root "$repo_root" --run-root "$authority_run" > "$tmp/with-example"
cmp "$authority_out" "$tmp/with-example"
for field in 'Mutation scope' '  mutation-authority' Phase; do
  for gap in blank fenced; do
    "${py_cmd[@]}" - "$authority_saved" "$authority_phase" "$field" "$gap" <<'PY'
from pathlib import Path
import sys
source, dest, field, gap = sys.argv[1:]
text=Path(source).read_text(encoding="utf-8")
label=field+":"
assert text.count(label)==1
separator="\n~~~\nexample\n~~~\n" if gap=="fenced" else "\n\n"
Path(dest).write_text(text.replace(label,label+separator),encoding="utf-8")
PY
    if bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority "$authority_phase" --phase 2 --step 1 --repo-root "$repo_root" --run-root "$authority_run" > "$tmp/grant" 2>"$tmp/refusal"; then
      echo "detached $field accepted" >&2
      exit 1
    fi
    test ! -s "$tmp/grant"
    grep -Eq 'Phase header|exactly one Phase: field|exactly one Mutation scope|one immediate mutation-authority' "$tmp/refusal"
  done
done
for field in 'Mutation scope' Phase 'Baseline ref' 'Run root' Owner/source fractional; do
  "${py_cmd[@]}" - "$authority_saved" "$authority_phase" "$field" <<'PY'
from pathlib import Path
import sys
source, dest, field=sys.argv[1:]
text=Path(source).read_text(encoding="utf-8")
if field=="fractional":
    text=text.replace("Phase: 2 of", "Phase: 2.5 of")
else:
    label=field+":"
    other='{"in":[],"out":["src/routes/settings.ts"]}' if field=="Mutation scope" else "9"
    assert text.count(label)==1
    text=text.replace(label,label+"\n\n"+other+"\n"+label)
Path(dest).write_text(text,encoding="utf-8")
PY
  if bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority "$authority_phase" --phase 2 --step 1 --repo-root "$repo_root" --run-root "$authority_run" > "$tmp/grant" 2>"$tmp/refusal"; then
    echo "ambiguous phase field accepted: $field" >&2
    exit 1
  fi
  test ! -s "$tmp/grant"
  grep -Eq 'Phase header|exactly one .*: field' "$tmp/refusal"
done
for region in '/^Mutation scope:/p' '/^- Step 1:/,/^  mutation-authority:/p'; do
  sed -n "$region" "$authority_saved" > "$tmp/region"
  test -s "$tmp/region"
  "${py_cmd[@]}" - "$authority_saved" "$tmp/region" "$authority_phase" <<'PY'
from pathlib import Path
import sys
source, region, dest = map(Path,sys.argv[1:])
part = region.read_text()
dest.write_text(source.read_text().replace(part,'~~~\n'+part+'~~~\n'))
PY
  if bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority "$authority_phase" --phase 2 --step 1 --repo-root "$repo_root" --run-root "$authority_run" >/dev/null 2>&1; then
    printf 'phase-validation.test: illustrative authority accepted %s\n' "$region" >&2
    fail=$((fail + 1))
  else
    pass=$((pass + 1))
  fi
done
cp "$authority_saved" "$authority_phase"
sed -i 's|"src/routes/settings.ts"],"out"|"tests/settings.test.ts"],"out"|' "$authority_phase"
if bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority "$authority_phase" --phase 2 --step 1 --repo-root "$repo_root" --run-root "$authority_run" >/dev/null 2>&1; then
  printf 'phase-validation.test: out-of-scope mutation authority must fail\n' >&2
  fail=$((fail + 1))
else
  pass=$((pass + 1))
fi
cp "$authority_saved" "$authority_phase"
authority_alias_err="$tmp/authority-alias.err"
if bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority "$authority_run/phases/../phases/phase-2.md" --phase 2 --step 1 --repo-root "$repo_root" --run-root "$authority_run" >/dev/null 2>"$authority_alias_err"; then
  printf 'phase-validation.test: aliased phase path must fail\n' >&2; fail=$((fail + 1))
elif ! grep -Fq 'phase path must be canonical without dot components' "$authority_alias_err" || grep -Fq 'Traceback' "$authority_alias_err"; then
  printf 'phase-validation.test: aliased phase path must fail with a clean diagnostic\n' >&2; fail=$((fail + 1))
else pass=$((pass + 1)); fi
sed -i 's|"source":"src/routes/settings.ts"|"source":"src/routes/settings.ts","source":"src/routes/settings.ts"|' "$authority_phase"
if bash skills/implementaudit/scripts/validate-phase.sh --mutation-authority "$authority_phase" --phase 2 --step 1 --repo-root "$repo_root" --run-root "$authority_run" >/dev/null 2>&1; then
  printf 'phase-validation.test: duplicate authority JSON key must fail\n' >&2; fail=$((fail + 1))
else pass=$((pass + 1)); fi

# ------------------------------------------------------------------
# o441: Command-to-metadata boundary must not split on literal dashes
# before unknown words/assignments (all data inert, never executed).
# ------------------------------------------------------------------
if "${py_cmd[@]}" - "$authority_saved" "$authority_phase" "$authority_run" "$repo_root" <<'PY'
import subprocess, sys
from pathlib import Path

saved, dest, run_root, repo_root = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
base = saved.read_text(encoding='utf-8').replace(
    'Depends on phases: none',
    'Depends on phases: none\nunit_independence: independent\nchange_class: reversible-local',
    1,
)
old_row = '- npm run build \u2014 property: behavioral; acceptance: non-textual; scope: the app compiles from current sources; expected: exit 0 with no errors'
old_row2 = '- npm test -- --testPathPattern=settings \u2014 property: behavioral; acceptance: non-textual; scope: settings behavior under the test suite, not full-app correctness; expected: exit 0 with settings tests passing'
assert old_row in base and old_row2 in base
base_cov = base.replace(
    old_row2,
    '- npm test -- --testPathPattern=settings > evidence/settings.log 2>&1 \u2014 property: behavioral; acceptance: non-textual; scope: settings behavior under the test suite, not full-app correctness; coverage: full; capture: evidence/settings.log; expected: exit 0 with settings tests passing',
    1,
)

cases = [
    ("reject-dash-assign-chaining", base_cov,
     "- printf '%s' > evidence/build.log 2>&1 - MODE=x && git push origin main; property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     False),
    ("reject-dash-colon-chaining", base_cov,
     "- printf '%s' > evidence/build.log 2>&1 - NOTE: ok && git push origin main; property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     False),
    ("reject-emdash-assign-chaining", base_cov,
     "- printf '%s' > evidence/build.log 2>&1 \u2014 MODE=x && git push origin main; property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     False),
    ("reject-malformed-known-tag-equals", base_cov,
     "- printf '%s' > evidence/build.log 2>&1 - scope=x && git push origin main; property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     False),
    ("reject-unresolved-quote-before-expected", base_cov,
     "- printf '%s > evidence/build.log 2>&1 \u2014 expected: exit 0",
     False),
    ("reject-nested-dquote-param-chaining", base_cov,
     '- printf \'%s\' > evidence/build.log 2>&1 "${x:-"a - scope: ok"}" && git push origin main; property: structural; coverage: full; capture: evidence/build.log; expected: exit 0',
     False),
    ("reject-nested-dquote-param-cmdsub", base_cov,
     '- printf \'%s\' "${x:-"a\'$(git push origin main)\'"}" > evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0',
     False),
    ("reject-greedy-omission-emdash-chaining", base_cov,
     "- printf '%s' > evidence/build.log 2>&1 - omission: a && git push origin main \u2014 claim: ok; property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     False),
    ("reject-semicolon-expected-or-chaining", base_cov,
     "- printf '%s' > evidence/build.log 2>&1; expected: exit 0 || git push origin main; property: structural; scope: app; coverage: full; capture: evidence/build.log",
     False),
    ("reject-tail-semicolon-unkeyed-command", base_cov,
     "- printf '%s' > evidence/build.log 2>&1 - omission: a; git push origin main; property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     False),
    ("reject-double-emdash-boundary", base_cov,
     "- printf '%s' > evidence/build.log 2>&1 \u2014 omission: a \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     False),
    ("reject-scalar-squote-cmdsub-bypass", base_cov,
     "- echo ${x:-'}'\"$(git push origin main)\"''} > evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     False),
    ("reject-template-braces-pipe-dash", base_cov,
     "- printf '%s' > evidence/build.log 2>&1 - expected: exit 0 {{a | git push origin main | echo }}; property: structural; scope: app; coverage: full; capture: evidence/build.log",
     False),
    ("reject-template-braces-pipe-semicolon", base_cov,
     "- printf '%s' > evidence/build.log 2>&1; expected: exit 0 {{a | git push origin main | echo }}; property: structural; scope: app; coverage: full; capture: evidence/build.log",
     False),
    ("reject-template-braces-pipe-nospace", base_cov,
     "- printf '%s' > evidence/build.log 2>&1 - expected: exit 0 {{a|publish|true}}; property: structural; scope: app; coverage: full; capture: evidence/build.log",
     False),
    ("reject-ansic-untagged-cmdsub", base.replace(old_row2 + '\n', '', 1),
     "- echo $'\\'' $(git push origin main) exit 0 \\'",
     False),
    ("reject-dquote-backtick-nonlocal", saved.read_text(encoding='utf-8').replace(old_row2 + '\n', '', 1),
     '- echo "`echo \\"don\'t\\"`" \u2014 property: structural; scope: app; expected: exit 0',
     False),
    ("reject-c3b1-backtick-triple-bs-nonlocal", saved.read_text(encoding='utf-8').replace(old_row2 + '\n', '', 1),
     '- echo "`echo \\"a\\\\\\"b\\"`" \u2014 property: structural; scope: app; expected: exit 0',
     False),
    ("reject-c3b2-backtick-bs-sq-nonlocal", saved.read_text(encoding='utf-8').replace(old_row2 + '\n', '', 1),
     '- echo "`echo \\\'`" \u2014 property: structural; scope: app; expected: exit 0',
     False),
    ("reject-c3b3-dparam-backtick-nonlocal", saved.read_text(encoding='utf-8').replace(old_row2 + '\n', '', 1),
     '- echo "${x:-`echo \\"don\'t\\"`}" \u2014 property: structural; scope: app; expected: exit 0',
     False),
    ("reject-c3b4-dbracket-paren-cmdsub-nonlocal", saved.read_text(encoding='utf-8').replace(old_row2 + '\n', '', 1),
     '- printf \'%s\' "$([[(a == a) && $x =~ ) ]] && echo "don\'t")" \u2014 property: structural; scope: app; expected: exit 0',
     False),
    ("reject-c3nb2-nonlocal-full-capture-nested-param", saved.read_text(encoding='utf-8').replace(old_row2 + '\n', '', 1),
     '- printf \'%s\' > evidence/build.log 2>&1 "${x:-"\'"}" && git push origin main && echo "${y:-"\'"}" \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0',
     False),
    ("reject-escaped-space-before-emdash", base_cov,
     "- echo foo > evidence/build.log 2>&1 foo\\ \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     False),
    ("accept-escaped-then-real-space", base_cov,
     "- echo foo > evidence/build.log 2>&1 foo\\  \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     True),
    ("accept-literal-brace-in-param-expansion", base_cov,
     '- echo "${prefix:-{}" > evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0',
     True),
    ("accept-top-level-subshell-quoted-label", saved.read_text(encoding='utf-8').replace(old_row2 + '\n', '', 1),
     "- (cd app && true) && echo 'note - property: fake' \u2014 property: structural; scope: app; expected: exit 0",
     True),
    ("accept-escaped-backtick-in-dquote", base_cov,
     '- echo "\\`literal\\`" > evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0',
     True),
    ("accept-literal-dash-assign-before-metadata", base_cov,
     "- printf '%s' - MODE=x > evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     True),
    ("accept-literal-stdin-dash", base_cov,
     "- diff - other.txt > evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     True),
    ("accept-legacy-ascii-expected", base.replace(old_row2 + '\n', '', 1),
     "- npm run build - expected: exit 0",
     True),
    ("accept-quoted-property-text", base_cov,
     "- producer --label 'note - property: fake' > evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0",
     True),
]
validator = str(Path.cwd() / 'skills/implementaudit/scripts/validate-phase.sh')
boundary = 'ambiguous command metadata boundary'
quote = 'unresolved command quoting before evidence tags'
external = 'reversible-local cannot authorize external mutation commands'
reasons = {}
for reason, labels in (
        (external, 'dash-assign-chaining dash-colon-chaining emdash-assign-chaining greedy-omission-emdash-chaining'),
        (boundary, 'malformed-known-tag-equals semicolon-expected-or-chaining double-emdash-boundary template-braces-pipe-dash template-braces-pipe-semicolon template-braces-pipe-nospace escaped-space-before-emdash'),
        ('ambiguous command metadata segment', 'tail-semicolon-unkeyed-command'),
        (quote, 'unresolved-quote-before-expected nested-dquote-param-chaining nested-dquote-param-cmdsub scalar-squote-cmdsub-bypass ansic-untagged-cmdsub dquote-backtick-nonlocal c3b1-backtick-triple-bs-nonlocal c3b2-backtick-bs-sq-nonlocal c3b3-dparam-backtick-nonlocal c3b4-dbracket-paren-cmdsub-nonlocal c3nb2-nonlocal-full-capture-nested-param')):
    for label in labels.split():
        reasons['reject-'+label] = reason
for cls in ('reversible-local', 'irreversible-external'):
    full = ' — property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0'
    stream = 'whole capture must preserve both stdout and stderr'
    direct = 'producer > evidence/build.log 2>&1'
    for label, command, tail, reason in (
            ('quoted-target', 'producer > "evidence/build.log" 2>&1', full, ''),
            ('wrong-target', 'producer > "evidence/build.log\x27" 2>&1', full, 'full capture requires real operators'),
            ('true-target', 'producer > "evidence/build.log\x27" 2>&1', full.replace('capture: evidence/build.log', 'capture: "evidence/build.log\x27"'), ''),
            ('tee-escaped', r'set -o pipefail; producer x\ 2>&1 | tee evidence/build.log', full, stream),
            ('tee-tab', 'set -o pipefail; producer x\\\t2>&1 | tee evidence/build.log', full, stream),
            ('tee-real', r'set -o pipefail; producer x\  2>&1 | tee evidence/build.log', full, ''),
            ('tee-hash', r'set -o pipefail; producer a#b\ 2>&1 | tee evidence/build.log', full, stream),
            ('append', direct, full.replace('app;', 'app>>other.log;'), boundary),
            ('attached', direct, full.replace('app;', 'app>other.log;'), boundary),
            ('comparison', direct, full.replace('app;', '3 > 2;'), ''),
            ('comment-only', '# annotation', ' — property: structural; scope: app; expected: exit 0', 'command metadata hidden by comment'),
            ('comment-tag', 'true # annotation', ' — property: structural; scope: app; expected: exit 0', 'command metadata hidden by comment')):
        key = cls + '-' + label
        template = base_cov if 'coverage:' in tail else base.replace(old_row2 + '\n','',1)
        cases.append((key,template.replace('change_class: reversible-local','change_class: '+cls),'- '+command+tail, not reason))
        if reason:
            reasons[key] = reason
    for label, cmd, expected, reason in (
            ('parameter', 'producer ${x:- > evidence/build.log 2>&1 }', 'exit 0', 'full capture requires real operators'),
            ('both', 'producer ${x:- &> evidence/build.log }', 'exit 0', 'full capture requires real operators'),
            ('real-after', 'producer ${x:-x>z} > evidence/build.log 2>&1', 'exit 0', ''),
            ('literal-hash', 'producer a#b > evidence/build.log 2>&1', 'exit 0', ''),
            ('escaped-hash', "echo foo\\ # 'bar' > evidence/build.log 2>&1", 'exit 0', ''),
            ('literal-dash', 'echo Ready—done > evidence/build.log 2>&1', 'output line Ready—done', ''),
            ('tail', 'producer > evidence/build.log 2>&1', 'exit 0 &> other.log', boundary)):
        key = cls + '-' + label
        row = '- ' + cmd + ' — property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: ' + expected
        cases.append((key, base_cov.replace('change_class: reversible-local','change_class: '+cls), row, not reason))
        if reason:
            reasons[key] = reason
# These labels follow the declared data/operation distinction. Vary
# recorder shape independently from payload and metadata. A literal
# punctuation mark never supplies a stream join or a separate stage.
for cls in ('reversible-local','irreversible-external'):
    for index, path in enumerate(('evidence/a b', 'evidence/join|name', 'evidence/x;v',
                                  'evidence/>log', 'evidence/a#b', 'evidence/a&b')):
        for form in ('direct','pipe'):
            operand = '"' + path + '"'
            producer = r"check '>>' '&' '|' '2>&1' "
            cmd = (producer + '1>' + operand + ' 2>&1' if form == 'direct' else
                   'set -o pipefail; ' + producer + '2>&1|tee ' + operand)
            for agrees in (False, True):
                key = f'operand-{index}-{form}-{cls}-{agrees}'
                declared = operand if agrees else 'evidence/stale.log'
                tag = full.replace('capture: evidence/build.log', 'capture: '+declared)
                cases.append((key,base_cov.replace('change_class: reversible-local','change_class: '+cls),
                              '- '+cmd+tag,agrees))
                if not agrees:
                    reasons[key] = 'full capture requires real operators'
    for index, operator in enumerate(('>&', '<&', '>|', '<<<', '<>', '|&', '&&', '||', '&', '<', '>', '>>')):
        for quoted in (True, False):
            key = f'operator-{index}-{cls}-{quoted}'
            payload = 'a'+operator+'b'
            value = '"'+payload+'"' if quoted else payload
            cases.append((key, base_cov.replace('change_class: reversible-local','change_class: '+cls),
                          '- '+direct+full.replace('app;',value+';'),quoted))
            if not quoted:
                reasons[key] = boundary
# Comments have no live selectors. Preserve the syntax diagnostic for
# an expansion opener obscuring a boundary in either command class.
for cls in ('reversible-local', 'irreversible-external'):
    for index, prefix in enumerate(('plain', 'amount$', '${v:-', '$(show', '"', '\\')):
        key = f'comment-boundary-{cls}-{index}'
        tpl = base.replace(old_row2 + '\n','',1).replace('change_class: reversible-local','change_class: '+cls)
        cases.append((key,tpl,'- true # '+prefix+' - expected: exit 0',False))
        reasons[key] = 'command metadata hidden by comment' if index < 2 else quote
    for index, fragment in enumerate(('${v:-ok}', '$(show)', '; exit ${PIPESTATUS[0]}', '${v:-', '$(show')):
        for covered in (True,False):
            key = f'comment-extent-{cls}-{index}-{covered}'
            tpl = base_cov if covered else base.replace(old_row2 + '\n','',1)
            tag = full if covered else ' - expected: exit 0'
            cmd = 'check 2>&1 | tee evidence/build.log' if covered else 'check'
            cases.append((key,tpl.replace('change_class: reversible-local','change_class: '+cls),
                          '- '+cmd+' # '+fragment+tag,False))
            reasons[key] = (quote if index >= 3 else
                            'full capture requires direct redirection' if covered else
                            'command metadata hidden by comment')
# Roles should survive presentation, path qualification, folding and
# alternative descriptor spellings. The labels do not call the lexer.
for cls in ('reversible-local', 'irreversible-external'):
    rows = []
    direct = ' > evidence/build.log 2>&1'
    pipe = ' 2>&1 | tee evidence/build.log'
    for wrap in ('', '\x60'):
        for action,reason in (('','full capture requires a verification producer'),
                              (' git status',''),(' git push',external if cls=='reversible-local' else '')):
            cmd = wrap+'CI=yes'+action+wrap
            rows.extend([(cmd+direct,full,reason),(cmd+pipe+'; exit ${PIPESTATUS[0]}',full,reason)])
    for fd in ('', '0','1','01','2','3'):
        cmd = 'check '+fd+'<input'
        rows.append((cmd+direct,full,''))
        reason = stream if fd in ('1','01') else ''
        rows.extend([('set -o pipefail; '+cmd+pipe,full,reason),
                     (cmd+pipe+'; exit "${PIPESTATUS[0]}"',full,reason)])
    rows.extend([('check'+direct+' <input',full,''),
                 ('check'+direct+' 1<input',full,stream),
                 ('check'+direct+' 02<input',full,stream),
                 ('set -o pipefail; check 2>&1 | /usr/bin/tee evidence/build.log',full,'')])
    for display,reason in (('head -1',''),('/usr/bin/tail -1',''),('env -- cat',''),
                           ('tee x','full capture requires simple downstream'),
                           ('/usr/bin/tee -a evidence/build.log','full capture requires simple downstream'),
                           ('command tee x','full capture requires simple downstream'),
                           ('env -i /bin/tee x','full capture requires simple downstream')):
        rows.append(('set -o pipefail; check'+pipe+' | '+display,full,reason))
    for value,reason in [('3 > 2',''),('rate 3.5 <= 4',''),('build3 > 2.log',boundary),
                         ('3 > 2log',boundary),('"build3 > 2.log"','')]:
        rows.append(('check'+direct,full.replace('app;',value+';'),reason))
    for split in (' ','\n  '):
        for opt in ('-q','--quiet'):
            rows.append(('check'+split+opt+direct,full,''))
    for index,(cmd,tag,reason) in enumerate(rows):
        key = f'invocation-{cls}-{index}'
        cases.append((key,base_cov.replace('change_class: reversible-local','change_class: '+cls),
                      '- '+cmd+tag,not reason))
        if reason:
            reasons[key] = reason
# Cross wrapper operands, prefixes and writer ownership with the actual
# selector and recorder. Keep expected outcomes independent of the parser.
for cls in ('reversible-local','irreversible-external'):
    pre = 'set -o pipefail; check 2>&1 | tee evidence/build.log | '
    rows = []
    for prefix in ('CI=1', 'CI-BUILD=1', "'CI[0]=1'", "'a b=1'"):
        env = 'env '+prefix+' '
        rows += [(env+'git push'+direct,full,external if cls=='reversible-local' else ''),
                 (env+'git status'+direct,full,''),
                 (pre+env+'tee x',full,'full capture requires simple downstream'),
                 (pre+env+'cat',full,'')]
    for option,writes in [('-p',False),('-f "-o"',False),('--format=-o',False),
                          ('-o evidence/build.log',True),('-ox',True),('--output=x',True)]:
        timed = 'env -- /usr/bin/time '+option+' cat'
        rows += [(timed+direct,full,'full capture forbids a competing writer' if writes else ''),
                 (pre+timed,full,'full capture requires simple downstream' if writes else '')]
    for prefix in ('{ ', '} '):
        rows += [(prefix+'check'+direct,full,'full capture requires a verification producer'),
                 (pre+prefix+'cat',full,'full capture requires simple downstream')]
    rows += [("check '{'"+direct,full,''),('{fd}<input check'+direct,full,''),
             ('/bin/tee evidence/build.log'+direct,full,'full capture forbids a competing writer'),
             ('check'+pipe+'; PIPESTATUS=${PIPESTATUS[0]}; exit "$PIPESTATUS"',full,'preserve producer exit authority'),
             ('check'+pipe+'; rc=${PIPESTATUS[0]}; exit "$rc"',full,'')]
    for path in ("evidence/owner's;log", 'evidence/a - scope: name'):
        rows.append(('check > "'+path+'" 2>&1',full.replace('capture: evidence/build.log',"capture: '"+path+"'"),''))
    for index,(cmd,tag,reason) in enumerate(rows):
        key = f'ownership-{cls}-{index}'
        cases.append((key,base_cov.replace('change_class: reversible-local','change_class: '+cls),
                      '- '+cmd+tag,not reason))
        if reason:
            reasons[key] = reason
# Field extent decides the boundary. Status scalars, display programs and
# env operands are judged by role. Labels are independent of the reader.
for cls in ('reversible-local','irreversible-external'):
    out = ' > evidence/build.log 2>&1'
    piped = 'check 2>&1 | tee evidence/build.log'
    pre = 'set -o pipefail; '+piped+' | '
    one = 'full capture permits one verification producer'
    authority = 'preserve producer exit authority'
    display = 'full capture requires simple downstream'
    producer = 'full capture requires a verification producer'
    local = cls == 'reversible-local'
    rows = []
    for path in ('evidence/a \u2014 scope: b', 'evidence/a \u2014 scope: x \u2014 claim: y', "evidence/owner's \u2014 scope: b"):
        # The field quote owns the value even where shell quoting would not: backticks, and an apostrophe in single quotes.
        for quote in ('"', '\x60', "'"):
            named = full.replace('capture: evidence/build.log', 'capture: '+quote+path+quote)
            for outer in (' \u2014 ', ' - ', '; '):
                rows.append(('check > "'+path+'" 2>&1', outer+named[3:], ''))
                rows.append(('check > evidence/build.log 2>&1', outer+named[3:], 'full capture requires real operators'))
    hidden = "property: structural; scope: app; coverage: full; capture: 'evidence/x \u2014 scope: y'; expected: exit 0"
    rows += [('check'+out+' && git push origin main', '; '+hidden, external if local else one),
             ('check'+out, ' - omission: a && git push origin main; '+hidden, boundary),
             ('check'+out, ' - property: structural; scope: app; coverage: full; capture: evidence/build.log \u2014 expected: exit 0', boundary),
             ('check'+out, ' - property: structural; scope: app \u2014 coverage: full; capture: evidence/build.log; expected: exit 0', boundary),
             ('check'+out, '; coverage: full; capture: evidence/build.log \u2014 property: structural; scope: app; expected: exit 0', boundary),
             ('check'+out+' - omission: none', full, ''),
             ('echo a - scope: x'+out, full, '')]
    for name,bare,quoted in [('rc',True,True),('status',True,True),('exit_code',True,True),('STATUS',False,False),('EXIT_CODE',False,False),('IFS',False,True),
                             ('HISTCMD',False,False),('LINENO',False,False),('SECONDS',False,False),('RANDOM',False,False),
                             ('UID',False,False),('BASH_SUBSHELL',False,False),('BASH_ARGV0',False,False),('_',False,False)]:
        for form,ok in (('$'+name,bare),('${'+name+'}',bare),('"$'+name+'"',quoted),('"${'+name+'}"',quoted)):
            rows.append((piped+'; '+name+'=${PIPESTATUS[0]}; exit '+form, full, '' if ok else authority))
    rows.append((piped+'; rc=${PIPESTATUS[0]}; exit "$status"', full, authority))
    for stage,ok in [('python3 scripts/filter.py --strict',True),('/usr/bin/python3.12 scripts/filter.py',True),('perl scripts/filter.pl',True),
                     ('grep -c verified',True),('sed -f scripts/trim.sed',True),('awk -f scripts/columns.awk',True),
                     ("sed -n '1,5p'",False),("awk '{print $1}'",False),("sed -f scripts/trim.sed -e 1p",False),
                     ("python3 -c 'print(1)'",False),("/usr/bin/python3.12 -c 'print(1)'",False),('python3',False),('python3 -',False),
                     ('python3 -m json.tool',False),('python3 "$script"',False),("perl -ne 'print'",False),("ruby -e 'puts 1'",False),
                     ('node -e "process.stdin.pipe(process.stdout)"',False),("command python3 -c 'print(1)'",False),("env PY=1 php -r 'echo 1;'",False)]:
        rows.append((pre+stage, full, '' if ok else display))
    for operands,ok in [('"${k}=v"',False),('"$k"=v',False),('-i "${k}=v"',False),('-u X "${k}=v"',False),('"${a}CI=1"',False),
                        ('CI=1 "${k}=v"',True),('-- "${k}=v"',True),('-i -- "${k}=v"',True),('"A${k}=v"',True),('-u X "CI=${v}"',True)]:
        rows.append(('env '+operands+' check'+out, full, '' if ok else external if local else producer))
    for index,(cmd,tag,reason) in enumerate(rows):
        key = f'extent-{cls}-{index}'
        cases.append((key,base_cov.replace('change_class: reversible-local','change_class: '+cls),
                      '- '+cmd+tag,not reason))
        if reason:
            reasons[key] = reason
# Positive domain. A quoted capture closes at its first matching quote and
# holds no field label, or the row is refused. A display is a listed filter or
# a script runner with one fixed relative script file, named plainly or from
# /bin or /usr/bin, with every wrapper, option operand and assignment checked.
# A wrapper never resolves an option as the program. Each row names its exact
# diagnostic. Labels come from the examinations of 062dc0d8, d518b977 and 9400bdfe.
for cls in ('reversible-local','irreversible-external'):
    out = ' > evidence/build.log 2>&1'
    piped = 'check 2>&1 | tee evidence/build.log'
    pre = 'set -o pipefail; '+piped+' | '
    one = 'full capture permits one verification producer'
    authority = 'preserve producer exit authority'
    plain = 'full capture requires simple downstream display stages: '
    code = 'full capture requires simple downstream display stages without inline code'
    stops = 'a display that may stop reading requires pipefail to preserve recorder completion'
    producer = 'full capture requires a verification producer'
    local = cls == 'reversible-local'
    lead = ' — property: structural; scope: app; expected: exit 0; '
    rows = [('check'+out, " — capture: 'evidence/build.log' — property: structural; scope: app; coverage: full; expected: 'exit 0'", boundary),
            ('check', lead+'capture: "evidence/build.log" && git push origin main; coverage: full; claim: "ok"', boundary),
            ('check', lead+'capture: "evidence/a; coverage: full; claim: "ok"', boundary),
            ('check'+out, lead+'capture: "evidence/build.log" && git push origin main — claim: "ok"', boundary),
            ('check'+out, ' - property: structural; scope: app; expected: exit 0; capture: "evidence/build.log"'+full[:-18]+'; expected: "exit 0"', boundary),
            ('check'+out, full.replace('capture: evidence/build.log', 'capture: "evidence/build.log" extra'), boundary),
            ('check'+out, full.replace('capture: evidence/build.log', 'capture: "evidence/build.log'), boundary),
            ('check'+out, full.replace('capture: evidence/build.log', "capture: 'evidence/build.log' and 'evidence/other.log'"), boundary),
            ('check - claim: "row; capture: \'x" && git push origin main', full.replace('capture: evidence/build.log', "capture: 'evidence/build.log'"), external if local else one),
            ('check - claim: "row; capture: \'x"'+out, full.replace('capture: evidence/build.log', "capture: 'evidence/build.log'"), ''),
            ('check'+out+' - expected: output line verified', full, boundary),
            ('check'+out+'; expected: output line verified', full, boundary),
            ('check'+out+' - scope: earlier', full, ''),
            ('sudo CI=1 -n git push origin main'+out, full, external if local else ''),
            ('sudo -n CI=1 -E git push origin main'+out, full, external if local else ''),
            ('sudo CI=1 -n git status'+out, full, ''),
            ('env - "${k}=v" check'+out, full, ''),
            ('env - -u X check'+out, full, external if local else producer),
            ('env CI=1 -i check'+out, full, external if local else producer),
            ('env -0 check'+out, full, external if local else producer),
            ('command -- -n check'+out, full, external if local else producer),
            *((launcher+" sh -c 'git push origin main'"+out, full, external if local else '') for launcher in
              ('nice', 'ionice -c3', 'stdbuf -oL', 'setsid', 'chrt -b 0', 'taskset 1', 'flock evidence/lock', 'doas', 'busybox')),
            ('coproc git push origin main'+out, full, external if local else producer),
            ('check > .IMPLEMENTAUDIT/runs/other/evidence/build.log 2>&1',
             full.replace('capture: evidence/build.log', 'capture: .IMPLEMENTAUDIT/runs/other/evidence/build.log'),
             'unsupported external read dependency: foreign run capture'),
            ('check > ../other/evidence/build.log 2>&1',
             full.replace('capture: evidence/build.log', 'capture: ../other/evidence/build.log'),
             'unsupported external read dependency: foreign run capture'),
            ('check > ../other.log 2>&1',
             full.replace('capture: evidence/build.log', 'capture: ../other.log'),
             'unsupported external read dependency: foreign repository capture'),
            ('check > ../../../../.IMPLEMENTAUDIT-other/build.log 2>&1',
             full.replace('capture: evidence/build.log', 'capture: ../../../../.IMPLEMENTAUDIT-other/build.log'),
             'unsupported external read dependency: foreign repository capture')]
    for name in ('BASH_COMPAT', 'BASH_XTRACEFD', 'HISTFILESIZE', 'POSIXLY_CORRECT', 'LC_ALL', 'LC_IDENTIFICATION', 'PATH', 'HOME', 'REPLY', 'TMOUT',
                 'RC', 'EXIT_CODE', '_rc', 'BASH_MONOSECONDS', 'auto_resume', 'histchars'):
        rows.append((piped+'; '+name+'=${PIPESTATUS[0]}; exit "$'+name+'"', full, authority))
    for name in ('rc', 'status', 'exit_code', 'IFS'):
        rows.append((piped+'; '+name+'=${PIPESTATUS[0]}; exit "$'+name+'"', full, ''))
    rows.append((piped+'; IFS=${PIPESTATUS[0]}; exit $IFS', full, authority))
    # A saved producer status cannot see the recorder stop early.
    for stage,ok in (('cat',True), ('tail -1',True), ('/usr/bin/tail -n 5',True), ('cat | tail -3',True), ('head -1',False), ('grep -q ok',False),
                     ('grep -m1 ok',False), ('cat notes.txt',False), ('wc -l',False), ('tail -f',False), ('tail -n +2',False), ('cat | head -1',False),
                     # A wrapper that may decline to start its program stops the display too.
                     ('env -i cat',True), ('command -p tail -2',True), ('sudo -n cat',False), ('time -p tail -2',False),
                     ('command /usr/bin/time -f-o cat',False), ('env -- /bin/cat evidence/other.log',False), ('env CI=yes cat',True),
                     ('command -p env -u NAME cat',True), ('tail -2147483647',True),
                     ('env command cat',False), ('env -u NAME command -- cat',False), ('tail -2147483648',False), ('tail -99999999999999999999999999',False)):
        rows.append((piped+' | '+stage+'; exit ${PIPESTATUS[0]}', full, '' if ok else stops))
        rows.append((piped+' | '+stage+'; rc=${PIPESTATUS[0]}; exit "$rc"', full, '' if ok else stops))
    for stage in ('python3 -B scripts/filter.py', 'py -3 scripts/filter.py', 'python3 -I -u filter.py --strict', 'sed -n -f scripts/trim.sed',
                  'sed --file=scripts/trim.sed', 'awk -F, -f scripts/columns.awk', 'gawk -f scripts/columns.awk -v n=1', 'sh scripts/filter.sh',
                  'bash -eu scripts/filter.sh', 'deno run scripts/show.ts', 'cut -c1-80', 'wc -l', 'tr a b', "cat '-c'", 'head -1', 'grep -c ok',
                  '/bin/cat', '/usr/bin/tail -1', 'cat notes.txt', 'env cat', 'env -- head -1', 'env python3 filter.py',
                  '/usr/bin/python3 scripts/filter.py', 'env -i python3 filter.py', 'env -i cat', 'env -u PATH cat', 'sudo -n cat',
                  'command -p cat', 'time -p cat', 'Rscript tools/show.R',
                  # A listed presentation setting keeps the display. So does an `env` operand with a plain value that names no variable, before a filter.
                  'LC_ALL=C cat', 'env CI=yes python3 scripts/filter.py', "env CI=yes cat '-c'", 'env CI=1 python3 filter.py', 'TZ=UTC NO_COLOR=1 tail -5',
                  'sudo TERM=dumb cat', 'env CI-BUILD=1 cat', "env 'a b=foo' grep -c ok"):
        rows.append((pre+stage, full, ''))
    for stage in ('python3 /dev/stdin', 'python3 /dev/fd/0', 'python3 /proc/self/fd/0', 'python3 ../../../dev/stdin', 'python3 ~/filter.py',
                  'python3 filter', 'python3 -X dev scripts/filter.py', 'python3 -B -c pass', 'awk -f /dev/stdin', 'sed -f /dev/stdin',
                  'sed -i -f scripts/trim.sed', 'awk -f a.awk -f b.awk', 'awk -f scripts/columns.awk input.txt', "deno eval 'console.log(1)'",
                  'deno repl', 'deno run -', 'deno run -A scripts/show.ts', "bun eval 'console.log(1)'", 'bun x cowsay', 'node inspect',
                  # A script is one file inside the tree, never a scheme.
                  "deno run 'data:text/javascript,console.log(1)'", 'deno run file:///dev/stdin', 'deno run https://example.invalid/x.ts',
                  'deno run jsr:@std/x/mod.ts', 'php php://stdin', 'node node:fs', 'python3 C:/tools/filter.py'):
        rows.append((pre+stage, full, code))
    # Every component of a display stage is read. An assignment, a wrapper
    # option outside the listed ones, a moved directory or another spelling
    # is refused.
    for stage in ('pythonize -c x', 'sedate x', 'sort', 'sort -o evidence/extra.log', 'jq .', 'dd of=evidence/extra.log', 'tsx -e 1',
                  'pythonw -c 1', './scripts/filter.sh', 'less', 'uniq evidence/in evidence/out',
                  'env -C /dev python3 fd/0', 'sudo -D /dev python3 fd/0', 'env --chdir=/dev awk -f fd/0', 'env AWKPATH=/dev gawk -f fd/0',
                  'PERL5OPT=-Mevil perl scripts/filter.pl', 'NODE_OPTIONS=--require=./x.js node tools/show.js', 'env FOO=1 python3 filter.py',
                  'env CI-BUILD=1 python3 filter.py', "env 'BASH_FUNC_x%%=() { id; }' bash scripts/filter.sh", "env 'BASH_FUNC_echo%%=() { id; }' egrep -c ok", 'env CI-BUILD=/tmp/x cat', "CI='a b' cat", 'TZ=:/etc/x cat', 'LC_ALL=/tmp/x cat', 'TERM=a/../b tail -1', 'LD_PRELOAD=/tmp/x.so cat', 'env =x=y cat',
                  'PATH=/tmp/evil cat', 'env PATH=/tmp/evil cat', 'FOO=1 cat', 'env -i A=1 cat', 'env -- A=1 cat', 'sudo A=1 cat',
                  'sudo -E cat', 'sudo --chdir=/dev cat', 'env -C/dev cat', 'time -v cat',
                  './cat', 'scripts/cat', '/tmp/cat', '/usr/local/bin/cat', '"cat"', 'cat > evidence/extra.log', 'cat < notes.txt',
                  'BASH_ENV=/dev/stdin bash scripts/filter.sh', './python3 scripts/filter.py', '/tmp/python3 scripts/filter.py',
                  'scripts/sh scripts/filter.sh',
                  './env cat', '/tmp/evil/sudo cat', '/bin/command cat', 'ENV cat', 'CAT', "'env' cat",
                  'env -u a=b cat', "env -u '' cat", 'env --unset=a=b cat', 'env -u "$X" cat', 'sudo -u "$X" cat', 'time -f "$X" cat'):
        rows.append((pre+stage, full, plain))
    # A shell that reads a device, another path or under a moved directory is opaque to the local class.
    for stage in ('sh /dev/stdin', 'bash /dev/fd/0', 'sh /proc/self/fd/0', 'sh ../x.sh', 'sh ~/x.sh', 'sh /tmp/x.sh', 'env -C /dev sh fd/0',
                  'sudo -D /dev bash fd/0'):
        rows.append((pre+stage, full, external if local else plain))
        rows.append((stage+' < payload.sh'+out, full, external if local else ''))
    for stage in ('sh scripts/build.sh', 'bash -eu ./scripts/build.sh', 'env CI=1 sh scripts/build.sh', 'env -i sh scripts/build.sh',
                  'sudo -E sh scripts/build.sh', 'time -p sh scripts/build.sh', 'powershell scripts/build.ps1', 'pwsh build.ps1',
                  # `pwsh` runs a file by default and hands it the later words as data.
                  "pwsh scripts/build.ps1 '; git push origin main'", 'pwsh --noprofile build.ps1',
                  "bash scripts/build.sh '; git push origin main'", "powershell 'scripts\\build.ps1'", 'powershell ./Build.PS1',
                  # Windows PowerShell hands plain later words to the script, and a path with forward slashes names a file.
                  'powershell scripts/build.ps1 release', 'powershell scripts/build.ps1 -Configuration Release', 'powershell scripts/build',
                  "powershell 'scripts\\build.ps1' -x:1 a=b", "powershell scripts/build.ps1 -Out 'bin\\Release'"):
        rows.append((stage+out, full, ''))
    # Windows PowerShell runs a bare first word as a command. It names no file.
    for stage in ('powershell git push origin main', 'powershell.exe git push origin main', 'powershell build.ps1', 'POWERSHELL npm publish',
                  # It joins every operand into that command, so a later word that is not plain may be code too.
                  "powershell scripts/build.ps1 '; git push origin main'", "powershell 1/1 '; git push origin main'",
                  "powershell scripts/build.ps1 release '; git push origin main'", "powershell scripts/build.ps1 '(git push)' release",
                  # A POSIX option is not PowerShell's: `-e` takes encoded code there.
                  'powershell -e ZwBpAHQAIABwAHUAcwBoACAAIwA/ACAA', 'pwsh -e ZwBpAHQAIABwAHUAcwBoACAA', 'pwsh -eu build.ps1',
                  'powershell --noprofile scripts/build.ps1', 'cmd -e build.bat',
                  # A word with a backslash may name a module command unless it ends in `.ps1`.
                  "powershell 'PowerShellGet\\Update-Module'", "powershell 'scripts\\build' release",
                  # `cmd` reads standard input unless `/c` is given, and never runs the file it is handed.
                  'cmd build.bat', 'cmd scripts/build.bat'):
        rows.append((stage+out, full, external if local else ''))
    # The local class first refuses a keyword or launcher that hides its program.
    for stage in ("stdbuf -oL sed -n '1,5p'", "nice sed -n '1,5p'", "busybox sed -n '1,5p'", "stdbuf -oL python3 -c 'print(1)'",
                  'nice tee evidence/extra.log', 'source /dev/stdin', "sh -c 'cat'", 'bash -c cat scripts/filter.sh',
                  "sudo CI=1 -n sh -c 'git push origin main'", 'coproc git push origin main',
                  # An option the wrapper table does not hold leaves the program unresolved.
                  'command -v cat', 'sudo -i cat', 'env -S cat'):
        rows.append((pre+stage, full, external if local else plain))
    # A slash is also division. An explicit relative prefix makes an
    # otherwise ambiguous numeric or splatted first component a path.
    for stage in ('powershell 1/1', 'powershell .5/2', 'powershell 1+1/2',
                  'powershell 1/1 -eq 1', 'powershell 1/1.ps1', 'powershell @x/y',
                  'powershell scripts/build.ps1 ""', 'powershell scripts/./build.ps1',
                  r"powershell 'scripts\build.cmd'",
                  "powershell scripts/build.ps1 'prefix suffix'",
                  "powershell scripts/build.ps1 release 'data;more'",
                  'C:powershell.exe 1/1', 'C:cmd.exe /c echo', 'C:git status'):
        rows.append((stage+out, full, external if local else ''))
    for stage in ('powershell ./1/1.ps1', 'powershell ./.5/x.ps1', 'powershell ./@x/y',
                  "powershell 'scripts\\Build.PS1'", 'powershell scripts/build.cmd',
                  'powershell tools/run.bat release', 'powershell scripts/build.ps1 out/report_1.txt',
                  'powershell scripts/build.ps1 -- -x', 'powershell scripts/build.ps1 -WhatIf'):
        rows.append((stage+out, full, ''))
    for stage in ('C:tools/git.exe status', r"'D:tools\git.exe' status",
                  'env C:tools/git status', 'C:tools/env.exe git status',
                  'C:tools/powershell.exe scripts/build.ps1', 'time C:dir/command git status'):
        rows.append((stage+out,full,external if local else ''))
    for stage in ('tools/git.exe status','env tools/git status',
                  'C:/tools/git.exe status',r"'D:\tools\git.exe' status"):
        rows.append((stage+out,full,''))
    for index,(cmd,tag,reason) in enumerate(rows):
        key = f'domain-{cls}-{index}'
        cases.append((key,base_cov.replace('change_class: reversible-local','change_class: '+cls),
                      '- '+cmd+tag,not reason))
        if reason:
            reasons[key] = reason
    # The same rules hold in a bank with no coverage field. A capture quote
    # never absorbs a later field, and every declared capture meets the run
    # boundary at phase time, covered or not.
    tags = ' \u2014 property: structural; scope: app; expected: exit 0; '
    for index,(row,reason) in enumerate((
            ("check > evidence/build.log 2>&1"+tags+"capture: 'evidence/build.log'x && git push origin main; coverage: full; claim: owners'", boundary),
            ("check > evidence/build.log 2>&1"+tags+"capture: 'evidence/a; coverage: full; claim: it's'", boundary),
            ("check > evidence/build.log 2>&1"+tags+"capture: 'evidence/owner's; expected: 5'", boundary),
            ("check > evidence/build.log 2>&1"+tags+"capture: 'evidence/owner's;log'", ''),
            ("check > evidence/build.log 2>&1"+tags+"capture: 'evidence/build.log'", ''),
            ('check > "evidence/owner\x27s.log" 2>&1'+tags+"capture: 'evidence/owner's.log'", ''),
            ("check > ../other.log 2>&1"+tags+"capture: ../other.log", 'unsupported external read dependency: foreign repository capture'),
            ("check > /etc/passwd 2>&1"+tags+"capture: /etc/passwd", 'unsupported external read dependency: foreign repository capture'),
            ("check > x 2>&1"+tags+"capture: '../other/evidence/build.log'", 'unsupported external read dependency: foreign run capture'),
            ("check > x 2>&1"+tags+"capture: .IMPLEMENTAUDIT/runs/other/evidence/build.log", 'unsupported external read dependency: foreign run capture'),
            # After a legacy boundary no quote hides a command behind a canonical separator.
            ("check - property: structural; scope: app; expected: exit 0; claim: 'a; capture: \"b' && git push origin main"+tags+"claim: 5\"", boundary),
            ("check - property: structural; scope: app; expected: exit 0; capture: 'b's && git push origin main \u2014 claim: x'", boundary),
            ("check - claim: \"row; capture: 'x\" && git push origin main \u2014 property: structural; scope: app; expected: all owners'", boundary),
            ('echo ok > evidence/build.log 2>&1 \u2014 property: structural; scope: "a $x" && git push "; coverage: full; capture: evidence/build.log; expected: exit 0', boundary),
            (r'echo ok > evidence/build.log 2>&1 ' + '\u2014' + r' property: structural; scope: "a\"" && git push "; coverage: full; capture: evidence/build.log; expected: exit 0', boundary),
            ('echo ok > "b \u2014 property: behavioral" 2>&1 - property: structural; scope: "a $x" && git push " ; coverage: full; capture: "b \u2014 property: behavioral"; expected: exit 0', boundary),
            ('echo ok - scope: "a $x" && git push " ; capture: "b \u2014 property: behavioral"; expected: exit 0', boundary),
            ('make - scope: "x; capture: " deploy \u2014 property: behavioral"; expected: exit 0', boundary),
            ("make - capture: 'a'b deploy \u2014 property: behavioral'; expected: exit 0", boundary),
            ('check > "evidence/owner\x27s \u2014 scope: log" 2>&1 - property: structural; scope: app; expected: exit 0; capture: '
             "'evidence/owner's \u2014 scope: log'", ''))):
        key = f'legacy-{cls}-{index}'
        cases.append((key,base.replace('change_class: reversible-local','change_class: '+cls),'- '+row,not reason))
        if reason:
            reasons[key] = reason
for index,marker in enumerate(('-', '- ', '-\t')):
    for mode,row,reason in [('valid',marker+'\n  check'+direct+full,''),
                            ('empty','- check'+direct+full+'\n'+marker,'mandatory declaration needs a command'),
                            ('external','- check'+direct+full+'\n'+marker+'\n  git push',external)]:
        key = f'marker-{index}-{mode}'
        cases.append((key,base_cov,row,not reason))
        if reason:
            reasons[key] = reason
assert set(reasons) == {name for name, _, _, want in cases if not want}
failures = []
for name, tpl, row, want_ok in cases:
    assert tpl.count(old_row) == 1
    original = tpl.replace(old_row, row, 1).encode()
    dest.write_bytes(original)
    modes = [
        ('ordinary', [str(dest)]),
        ('observe', [str(dest), '--observe']),
        ('mutation-authority', ['--mutation-authority', str(dest), '--phase', '2', '--step', '1', '--repo-root', str(repo_root), '--run-root', str(run_root)]),
    ]
    for mode, argv in modes:
        proc = subprocess.run(['bash', validator, *argv], text=True, capture_output=True, timeout=20)
        ok = proc.returncode == 0
        if proc.returncode != int(not want_ok) or dest.read_bytes() != original:
            failures.append(f"{name} [{mode}]: rc={proc.returncode} want_ok={want_ok} stderr={proc.stderr.strip()!r}")
        if not want_ok:
            reason = 'mutation authority requires an ordinary valid phase' if mode == 'mutation-authority' else reasons[name]
            if not any(line.startswith('validate-phase: '+reason) for line in proc.stderr.splitlines()):
                failures.append(f"{name} [{mode}]: missing {reason!r}: {proc.stderr!r}")
        if not want_ok and mode == 'mutation-authority' and proc.stdout.strip():
            failures.append(f"{name} [mutation-authority]: emitted stdout on refusal")
# Keep grants tied to a real phase bank even when directory names
# compare case-insensitively. The layout is wholly inside the fixture.
import sys
if sys.platform == 'win32':
    import _winapi
    import os
    bank = dest.parent
    real = bank.with_name('held-bank')
    dest.write_bytes(base_cov.encode())
    bank.rename(real)
    try:
        _winapi.CreateJunction(str(real), str(bank))
        try:
            assert bank.lstat().st_file_attributes & 0x400
            for spelling in ('phases','Phases'):
                path = bank.parent/spelling/dest.name
                for args,reason in (([str(path)],'aliased phase'),
                                    (['--mutation-authority',str(path),'--phase','2','--step','1',
                                      '--repo-root',str(repo_root),'--run-root',str(run_root)],
                                     'mutation authority requires an ordinary valid phase')):
                    check = subprocess.run(['bash',validator,*args],text=True,capture_output=True,timeout=20)
                    assert check.returncode==1 and not check.stdout and reason in check.stderr,check
        finally:
            os.rmdir(bank)
    finally:
        real.rename(bank)
for outer in (run_root, saved.parent/'.IMPLEMENTAUDIT'):
    inner = outer/'phases/inner'
    path = inner/'phases/phase-2.md'
    path.parent.mkdir(parents=True)
    for owner in (outer,inner):
        for marker in ('STATE.md','ROADMAP.md'):
            (owner/marker).touch(exist_ok=True)
    for file,want in ((inner/'evidence/inside.log',0),(outer/'beside.log',1)):
        name = file.as_posix()
        row = '- check > '+name+' 2>&1 — property: structural; scope: app; coverage: full; capture: '+name+'; expected: exit 0'
        path.write_bytes(base_cov.replace(old_row,row,1).encode())
        check = subprocess.run(['bash',validator,str(path)],text=True,capture_output=True,timeout=20)
        assert check.returncode==want and (not want or 'foreign' in check.stderr),check
    for marker in ('STATE.md','ROADMAP.md'):
        (inner/marker).unlink()
    # A claim or a single planning marker cannot widen an inner run.
    for marker in ('.claimed', 'STATE.md', 'ROADMAP.md'):
        (inner/marker).touch()
        probe_name = (outer/'beside.log').as_posix()
        row = '- check > '+probe_name+' 2>&1 — property: structural; scope: app; expected: exit 0; capture: '+probe_name
        path.write_bytes(base.replace(old_row,row,1).encode())
        check = subprocess.run(['bash',validator,str(path)],text=True,capture_output=True,timeout=20)
        assert check.returncode==1 and 'foreign' in check.stderr,check
        (inner/marker).unlink()
    evidence = (outer/'evidence/outer.log').as_posix()
    row = '- check > '+evidence+' 2>&1 — property: structural; scope: app; coverage: full; capture: '+evidence+'; expected: exit 0'
    path.write_bytes(base_cov.replace(old_row,row,1).encode())
    check = subprocess.run(['bash',validator,str(path)],text=True,capture_output=True,timeout=20)
    assert check.returncode==0,check
# The selected run is the same run however the phase path is spelled.
dest.write_bytes(base_cov.replace(old_row, '- check > evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0', 1).encode())
alias = str(dest.parent / '..' / dest.parent.name / dest.name)
proc = subprocess.run(['bash', validator, alias], text=True, capture_output=True, timeout=20)
if proc.returncode:
    failures.append('parent segment in the phase path refused a contained capture: ' + proc.stderr.strip())
# The run anchor is the last marker in the path and a whole component in the name.
nested = dest.parent.parent / '.IMPLEMENTAUDIT' / 'tmp' / 'repo' / '.IMPLEMENTAUDIT' / 'runs' / 'example' / 'phases' / dest.name
nested.parent.mkdir(parents=True)
for name in ('.IMPLEMENTAUDIT/runs/example/evidence/build.log', 'notes.IMPLEMENTAUDIT/build.log'):
    nested.write_bytes(base_cov.replace(old_row, f'- check > {name} 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: {name}; expected: exit 0', 1).encode())
    proc = subprocess.run(['bash', validator, str(nested)], text=True, capture_output=True, timeout=20)
    if proc.returncode:
        failures.append(f'run anchor refused {name}: ' + proc.stderr.strip())
# Ordinary mode refuses a symlinked phase file and resolves nested phases/ against the run root.
# One valid body for every alias control. Each refusal below has a twin: the
# same file, named by its own path with no link, is admitted.
alias_body = base_cov.replace(old_row, '- check > evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0', 1)
alias_twins = []
sym_target = run_root.parent / 'outside-phase.md'
sym_target.write_bytes(alias_body.encode())
alias_twins.append(('outside-symlink-phase', sym_target))
(run_root / 'phases/phase-alias-twin.md').write_bytes(alias_body.encode())
alias_twins.append(('symlink-phase-ordinary, hardlink-phase-ordinary, symlink-dotdot-in-phases, symlink-dotdot-to-phases', run_root / 'phases/phase-alias-twin.md'))
sym_phase = run_root / 'phases/phase-sym.md'
try:
    sym_phase.symlink_to(sym_target)
except FileExistsError:
    raise
except OSError:
    if sys.platform.startswith("linux"):
        raise
    sym_phase = None
    print('phase-validation.test: NOTE symlink-phase-ordinary control not run: this platform creates no link here', file=sys.stderr)
if sym_phase is not None:
    proc = subprocess.run(['bash', validator, str(sym_phase)], text=True, capture_output=True, timeout=20)
    if proc.returncode == 0 or 'aliased phase' not in proc.stderr:
        failures.append(f'symlink-phase-ordinary: rc={proc.returncode} err={proc.stderr!r}')
    sym_phase.unlink()
nested_phase = run_root / 'phases/sub/phase-nested.md'
nested_phase.parent.mkdir(parents=True, exist_ok=True)
nested_row = '- check > .IMPLEMENTAUDIT/runs/authority-Ab3Kx9/evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: .IMPLEMENTAUDIT/runs/authority-Ab3Kx9/evidence/build.log; expected: exit 0'
nested_phase.write_bytes(base_cov.replace(old_row, nested_row, 1).encode())
proc = subprocess.run(['bash', validator, str(nested_phase)], text=True, capture_output=True, timeout=20)
if proc.returncode != 0:
    failures.append(f'nested-phase-root: rc={proc.returncode} err={proc.stderr!r}')
nested_phase.unlink(); nested_phase.parent.rmdir()
# F-4 symmetric phase-alias controls: symlinked phases/ directory and hard-linked phase file
symdir_run = run_root.parent / 'f4-symdir'
(symdir_run / 'evidence').mkdir(parents=True, exist_ok=True)
(symdir_run / 'evidence/ok.log').write_text('ok\n', encoding='utf-8')
ext_phases = run_root.parent / 'ext-phases-f4'
ext_phases.mkdir(exist_ok=True)
(ext_phases / 'phase-1.md').write_bytes(alias_body.encode())
symdir_link = symdir_run / 'phases'
try:
    symdir_link.symlink_to(ext_phases)
except FileExistsError:
    raise
except OSError:
    if sys.platform.startswith("linux"):
        raise
    symdir_link = None
    print('phase-validation.test: NOTE symlink-phases-directory control not run: this platform creates no link here', file=sys.stderr)
if symdir_link is not None:
    proc = subprocess.run(['bash', validator, str(symdir_link / 'phase-1.md')], text=True, capture_output=True, timeout=20)
    if proc.returncode == 0 or 'aliased phase' not in proc.stderr:
        failures.append(f'symlink-phases-dir-ordinary: rc={proc.returncode} err={proc.stderr!r}')
    symdir_link.unlink()
    # The twin: the same run with a real phases directory that holds the same bytes.
    symdir_link.mkdir()
    (symdir_link / 'phase-1.md').write_bytes(alias_body.encode())
    alias_twins.append(('symlink-phases-dir-ordinary', symdir_link / 'phase-1.md'))
hlink_phase = run_root / 'phases/phase-hlink.md'
try:
    hlink_phase.hardlink_to(sym_target)
except FileExistsError:
    raise
except OSError:
    if sys.platform.startswith("linux"):
        raise
    hlink_phase = None
    print('phase-validation.test: NOTE hardlink-phase-ordinary control not run: this platform creates no link here', file=sys.stderr)
if hlink_phase is not None:
    proc = subprocess.run(['bash', validator, str(hlink_phase)], text=True, capture_output=True, timeout=20)
    if proc.returncode == 0 or 'aliased phase' not in proc.stderr:
        failures.append(f'hardlink-phase-ordinary: rc={proc.returncode} err={proc.stderr!r}')
    hlink_phase.unlink()
# F-01 & M20 controls: symlink+.. traversal, phases/phases/ shadowing, standalone outside symlink, and positive real phases/../phases/
ext_via = run_root.parent / 'ext-via-f01'
(ext_via / 'sub').mkdir(parents=True, exist_ok=True)
(ext_via / 'phase-1.md').write_bytes(alias_body.encode())
(ext_via / 'phases').mkdir(exist_ok=True)
(ext_via / 'phases/phase-1.md').write_bytes(alias_body.encode())
alias_twins.append(('symlink-phases-shadow', ext_via / 'phases/phase-1.md'))
via_in_phases = run_root / 'phases/via'
via_in_run = run_root / 'via'
try:
    via_in_phases.symlink_to(ext_via / 'sub')
    via_in_run.symlink_to(ext_via / 'sub')
except FileExistsError:
    raise
except OSError:
    if sys.platform.startswith("linux"):
        raise
    via_in_phases = via_in_run = None
    print('phase-validation.test: NOTE symlink-dotdot control not run: this platform creates no link here', file=sys.stderr)
if via_in_phases is not None:
    proc = subprocess.run(['bash', validator, str(run_root / 'phases/via/../phase-1.md')], text=True, capture_output=True, timeout=20)
    if proc.returncode == 0 or 'aliased phase' not in proc.stderr:
        failures.append(f'symlink-dotdot-in-phases: rc={proc.returncode} err={proc.stderr!r}')
    proc = subprocess.run(['bash', validator, str(run_root / 'via/../phases/phase-1.md')], text=True, capture_output=True, timeout=20)
    if proc.returncode == 0 or 'aliased phase' not in proc.stderr:
        failures.append(f'symlink-dotdot-to-phases: rc={proc.returncode} err={proc.stderr!r}')
    via_in_phases.unlink(); via_in_run.unlink()
shadow_run = run_root.parent / '.IMPLEMENTAUDIT/runs/f01-shadow'
(shadow_run / 'evidence').mkdir(parents=True, exist_ok=True)
(shadow_run / 'evidence/build.log').write_text('ok\n', encoding='utf-8')
shadow_link = shadow_run / 'phases'
try:
    shadow_link.symlink_to(ext_via)
except FileExistsError:
    raise
except OSError:
    if sys.platform.startswith("linux"):
        raise
    shadow_link = None
    print('phase-validation.test: NOTE phases-shadow control not run: this platform creates no link here', file=sys.stderr)
if shadow_link is not None:
    proc = subprocess.run(['bash', validator, str(shadow_link / 'phases/phase-1.md')], text=True, capture_output=True, timeout=20)
    if proc.returncode == 0 or 'aliased phase' not in proc.stderr:
        failures.append(f'symlink-phases-shadow: rc={proc.returncode} err={proc.stderr!r}')
    shadow_link.unlink()
outside_link = run_root.parent / 'standalone-outside-link.md'
try:
    outside_link.symlink_to(sym_target)
except FileExistsError:
    raise
except OSError:
    if sys.platform.startswith("linux"):
        raise
    outside_link = None
    print('phase-validation.test: NOTE outside-link control not run: this platform creates no link here', file=sys.stderr)
if outside_link is not None:
    proc = subprocess.run(['bash', validator, str(outside_link)], text=True, capture_output=True, timeout=20)
    if proc.returncode == 0 or 'aliased phase' not in proc.stderr:
        failures.append(f'outside-symlink-phase: rc={proc.returncode} err={proc.stderr!r}')
    outside_link.unlink()
for label, twin in alias_twins:
    proc = subprocess.run(['bash', validator, str(twin)], text=True, capture_output=True, timeout=20)
    if proc.returncode != 0:
        failures.append(f'alias control body is not valid on its own ({label}): rc={proc.returncode} err={proc.stderr!r}')
(run_root / 'phases/phase-alias-twin.md').unlink()
real_dotdot_phase = run_root / 'phases/phase-dotdot-ok.md'
real_dotdot_phase.write_bytes(base_cov.replace(old_row, nested_row, 1).encode())
proc = subprocess.run(['bash', validator, str(run_root / 'phases/../phases/phase-dotdot-ok.md')], text=True, capture_output=True, timeout=20)
if proc.returncode != 0:
    failures.append(f'real-phases-dotdot-admit: rc={proc.returncode} err={proc.stderr!r}')
real_dotdot_phase.unlink()
# V73 M22, M25, and O-01 controls: unanchored via/../real.md, ancestor named `phases` above .IMPLEMENTAUDIT, and sibling prefix r1 vs r10
unanch_dir = run_root.parent / 'unanch-f01'
unanch_dir.mkdir(exist_ok=True)
unanch_ext = run_root.parent / 'unanch-ext'
(unanch_ext / 'sub').mkdir(parents=True, exist_ok=True)
# No body is valid at this place, which lies beside the runs, so this control has no twin.
# It is decided by the named alias diagnostic, which is raised before the body is read.
(unanch_ext / 'real.md').write_bytes(base_cov.replace(old_row, nested_row, 1).encode())
unanch_via = unanch_dir / 'via'
try:
    unanch_via.symlink_to(unanch_ext / 'sub')
except FileExistsError:
    raise
except OSError:
    if sys.platform.startswith("linux"):
        raise
    unanch_via = None
    print('phase-validation.test: NOTE unanchored-via-dotdot control not run: this platform creates no link here', file=sys.stderr)
if unanch_via is not None:
    proc = subprocess.run(['bash', validator, str(unanch_dir / 'via/../real.md')], text=True, capture_output=True, timeout=20)
    if proc.returncode == 0 or 'aliased phase' not in proc.stderr:
        failures.append(f'unanchored-via-dotdot: rc={proc.returncode} err={proc.stderr!r}')
    unanch_via.unlink()
anc_phases_run = run_root.parent / 'phases/repo/.IMPLEMENTAUDIT/runs/r-anc'
(anc_phases_run / 'phases/sub').mkdir(parents=True, exist_ok=True)
(anc_phases_run / 'evidence').mkdir(parents=True, exist_ok=True)
(anc_phases_run / 'evidence/build.log').write_text('ok\n', encoding='utf-8')
anc_row = '- check > .IMPLEMENTAUDIT/runs/r-anc/evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: .IMPLEMENTAUDIT/runs/r-anc/evidence/build.log; expected: exit 0'
anc_phase = anc_phases_run / 'phases/sub/phase-1.md'
anc_phase.write_bytes(base_cov.replace(old_row, anc_row, 1).encode())
proc = subprocess.run(['bash', validator, str(anc_phase)], text=True, capture_output=True, timeout=20)
if proc.returncode != 0:
    failures.append(f'ancestor-named-phases-admit: rc={proc.returncode} err={proc.stderr!r}')
# Without a canonical shape the nearest `phases` owns the run. A directory
# named `phases` above the run does not widen what a capture may name.
plain_run = saved.parent / 'anchor-plain/run'
outer_run = saved.parent / 'anchor-outer/phases/project/run'
assert '.IMPLEMENTAUDIT' not in outer_run.parts
for label, place in (('plain', plain_run), ('outer-phases', outer_run)):
    (place / 'phases').mkdir(parents=True, exist_ok=True)
    beside = (place.parent / 'beside.log').as_posix()
    inside = (place / 'evidence/build.log').as_posix()
    for capture, want in (('evidence/build.log', 0), (inside, 0), (beside, 1), ('../beside.log', 1)):
        anchor_row = f'- check > {capture} 2>&1 \u2014 property: structural; scope: app; expected: exit 0; capture: {capture}'
        (place / 'phases/phase-1.md').write_bytes(base.replace(old_row, anchor_row, 1).encode())
        proc = subprocess.run(['bash', validator, str(place / 'phases/phase-1.md')], text=True, capture_output=True, timeout=20)
        if proc.returncode != want or (want and 'foreign repository capture' not in proc.stderr):
            failures.append(f'nearest-phases-owns-the-run {label} {capture}: rc={proc.returncode} err={proc.stderr!r}')
# O-01 sibling prefix check: r10 is not inside r1
sib_base = run_root.parent / 'sib-o01/.IMPLEMENTAUDIT/runs'
(sib_base / 'r1/phases').mkdir(parents=True, exist_ok=True)
(sib_base / 'r1/evidence').mkdir(parents=True, exist_ok=True)
(sib_base / 'r1/evidence/build.log').write_text('ok\n', encoding='utf-8')
(sib_base / 'r10-real').mkdir(parents=True, exist_ok=True)
sib_row = '- check > .IMPLEMENTAUDIT/runs/r1/evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: .IMPLEMENTAUDIT/runs/r1/evidence/build.log; expected: exit 0'
sib_phase = sib_base / 'r1/phases/phase-1.md'
sib_phase.write_bytes(base_cov.replace(old_row, sib_row, 1).encode())
proc = subprocess.run(['bash', validator, str(sib_base / 'r1/phases/../phases/phase-1.md')], text=True, capture_output=True, timeout=20)
if proc.returncode != 0:
    failures.append(f'o01-real-dotdot-admit: rc={proc.returncode} err={proc.stderr!r}')
sib_link = sib_base / 'r10'
try:
    sib_link.symlink_to(sib_base / 'r10-real')
except FileExistsError:
    raise
except OSError:
    if sys.platform.startswith("linux"):
        raise
    sib_link = None
    print('phase-validation.test: NOTE sibling-prefix control not run: this platform creates no link here', file=sys.stderr)
if sib_link is not None:
    proc = subprocess.run(['bash', validator, str(sib_base / 'r10/../r1/phases/phase-1.md')], text=True, capture_output=True, timeout=20)
    if proc.returncode != 0:
        failures.append(f'o01-sibling-prefix-r10-admit: rc={proc.returncode} err={proc.stderr!r}')
    sib_link.unlink()
if failures:
    raise SystemExit("\n".join(failures))

PY
then
  pass=$((pass + 1))
else
  printf 'phase-validation.test: o441 command-metadata boundary checks failed\n' >&2
  fail=$((fail + 1))
fi

# Relations of the pure command-row grammar: field order, quoted extent,
# superseded contracts, the closed display set, each added stage component,
# wrapper operands, status carriers and the capture anchor. They compare the
# grammar with itself and hold no expected rows.
if "${py_cmd[@]}" -B tests/record-syntax-properties.py >/dev/null; then
  pass=$((pass + 1))
else
  printf 'phase-validation.test: command-row grammar relations failed\n' >&2
  fail=$((fail + 1))
fi

# ------------------------------------------------------------------
# Summary
# ------------------------------------------------------------------
total=$((pass + fail))
if [ "$fail" -gt 0 ]; then
  printf 'phase-validation.test: FAIL — %d/%d checks failed\n' "$fail" "$total" >&2
  exit 1
fi

printf 'phase-validation.test: ok (%d/%d)\n' "$pass" "$total"
