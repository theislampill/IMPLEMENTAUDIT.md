#!/usr/bin/env bash
# continuity-contract.test.sh — context-epoch continuity contract (#35).
#
# Deterministic checks over the shipped contract surfaces plus validator
# behavior with negative controls. Behavioral (model-in-the-loop) coverage
# is the separately versioned B3 supplementary baseline; this test pins the
# product bytes and the mechanical state checks.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

helper="skills/implementaudit/scripts/validate-run-root.sh"
ref="skills/implementaudit/references/continuity.md"
proto="skills/implementaudit/templates/PROTOCOL.md"
state_t="skills/implementaudit/templates/STATE.md"
tc="skills/implementaudit/references/transcript-contract.md"

if command -v python >/dev/null 2>&1; then
  py_cmd=(python)
elif command -v python3 >/dev/null 2>&1; then
  py_cmd=(python3)
elif command -v py >/dev/null 2>&1; then
  py_cmd=(py -3)
else
  printf 'continuity-contract.test: python, python3, or py -3 is required\n' >&2
  exit 1
fi

fail() { printf 'continuity-contract.test: %s\n' "$*" >&2; exit 1; }
contains_normalized() {
  tr '\n' ' ' < "$1" | tr -s '[:space:]' ' ' | grep -Fqi "$2"
}

# 1. Contract surfaces exist and carry the load-bearing vocabulary.
[ -f "$ref" ] || fail "missing $ref"
for tok in host-reported-compaction new-session handoff-resume manual-resume \
           inferred-context-gap one-shot-action standing-constraint \
           standing-authorization persistent-objective \
           query-or-information-request; do
  grep -q "$tok" "$ref" || fail "reference missing token: $tok"
  grep -q "$tok" "$proto" || fail "PROTOCOL template missing token: $tok"
done
for st in active satisfied superseded revoked expired ambiguous; do
  grep -qw "$st" "$ref" || fail "reference missing status: $st"
done
grep -qi "observation of history" "$ref" || fail "reference missing summary-is-observation rule"
grep -qi "Target already satisfied at" "$ref" || fail "reference missing refusal sentence"
grep -qi "Target already satisfied at" "$proto" || fail "PROTOCOL missing refusal sentence"
grep -qi "uninterrupted turn crosses no boundary" "$proto" || fail "PROTOCOL missing no-extra-ceremony rule"
grep -qi "never a fabricated compaction" "$state_t" || fail "STATE template missing honest-provenance rule"
grep -qi "Context epochs and instruction applicability" "$state_t" || fail "STATE template missing epoch section"
grep -qi "NO new marker" "$tc" || fail "transcript contract missing no-new-marker rule"
contains_normalized "$ref" "run-authored steer and advisory outputs" ||
  fail "reference missing run-authored steer/advisory lifecycle"
contains_normalized "$ref" "precision-critical owner vocabulary" ||
  fail "reference missing immediate vocabulary preservation rule"
grep -Fqi 'supersedes:' "$ref" || fail "reference missing steer precedence header"
for surface in "$ref" "$proto" "$state_t"; do
  grep -q 'requested_model' "$surface" || fail "$surface missing canonical requested_model field"
  grep -q 'actual_model' "$surface" || fail "$surface missing canonical actual_model field"
  grep -q 'IDENTITY_UNBOUND' "$surface" || fail "$surface missing identity-unbound consequence"
done
grep -q "references/continuity.md" skills/implementaudit/SKILL.md || fail "SKILL.md load map missing continuity reference"
# The bootloader itself must carry the load-bearing runtime instruction —
# the B3 post-change r1 wave proved reference-only placement does not
# reach a resuming executor (all four candidate missions failed).
skill="skills/implementaudit/SKILL.md"
for tok in host-reported-compaction new-session handoff-resume \
           manual-resume inferred-context-gap; do
  grep -q "$tok" "$skill" || fail "SKILL.md runtime loop missing provenance token: $tok"
done
grep -qi "live state wins" "$skill" || fail "SKILL.md runtime loop missing live-state-wins rule"
grep -qi "Target already satisfied at" "$skill" || fail "SKILL.md runtime loop missing refusal sentence"
grep -qi "epoch row" "$skill" || fail "SKILL.md runtime loop missing epoch-row recording"
route_ok() {
  grep -q -- '--current-controller' "$1" && grep -q -- '--resume-controller' "$1" &&
    grep -q -- '--current-controller' "$2" && grep -q -- '--resume-controller' "$2" &&
    grep -q -- '--supersede-claim' "$2" && grep -q -- '--verify-resume-receipt' "$2"
}
route_ok "$skill" "$ref" || fail "runtime route omits controller discovery, transfer, or receipt verification"

# e61 ecological RED: after an automatic compaction the model retained a true
# standing README constraint but promoted it into the active work cell, then
# launched checks and committed before a fresh host-compaction invalidation and
# receipt. The bootloader must carry the complete ordered entry fence; a deep
# reference or cooperating mutation helper is not enough for first-turn routing.
"${py_cmd[@]}" - "$skill" <<'PY' || fail "SKILL.md discovery description missing pre-load continuity fence"
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
frontmatter = text.split("---", 2)[1]
description_lines = [
    line for line in frontmatter.splitlines() if line.startswith("description:")
]
if len(description_lines) != 1:
    raise SystemExit(1)
description_value = description_lines[0].split(":", 1)[1].strip()
if not (description_value.startswith('"') and description_value.endswith('"')):
    raise SystemExit(1)
required = (
    "execute audit-governed work to closure or handoff",
    "activate for /implementaudit and audit closure",
    "host-reported compaction",
    "before any response or repo inspection",
    "through bash",
    "--current-controller",
    "separate command",
    "--invalidate-continuity <controller>",
    "--boundary host-reported-compaction",
    "--event <opaque-event>",
    "state.md then roadmap.md",
    "--resume-controller <controller> --boundary host-reported-compaction --epoch <next-epoch>",
    "--verify-resume-receipt <receipt>",
    "--require-current-continuity <controller>",
    "no response until the verified receipt",
    "only then emit the first message",
    "verified receipt",
)
if any(item.lower() not in frontmatter.lower() for item in required):
    raise SystemExit(1)
description = description_value[1:-1].lower()
if not description.startswith("host-reported compaction stop"):
    raise SystemExit("compaction stop is not the first catalog-visible instruction")
if "use only the host-supplied skill path" not in description:
    raise SystemExit("description does not permit bounded skill loading")
if "do not search or inspect the target first" not in description:
    raise SystemExit("description does not forbid pre-custody target orientation")
if description.index("--current-controller") > description.index("execute audit-governed work"):
    raise SystemExit("ordinary activation precedes the compaction fence")
PY
for surface in "$skill" "$ref" "$proto"; do
  for literal in \
    'POST_BOUNDARY_FIRST_SUBSTANTIVE_MESSAGE=VERIFIED_CONTINUITY_RECEIPT' \
    'POST_BOUNDARY_NEW_EXECUTION=REFUSE_UNTIL_CURRENT' \
    'PREBOUNDARY_PROCESS=WAIT_OR_TERMINATE_ONLY' \
    'STANDING_CONSTRAINT_ROLE=DO_NOT_PROMOTE_WITHOUT_LIVE_STATE'; do
    grep -Fq "$literal" "$surface" ||
      fail "$surface missing post-compaction frontier fence: $literal"
  done
done
for tok in --invalidate-continuity --verify-resume-receipt --require-current-continuity; do
  grep -q -- "$tok" "$skill" || fail "SKILL.md bootloader missing ordered continuity command: $tok"
done
"${py_cmd[@]}" - "$skill" <<'PY' || fail "SKILL.md post-boundary command order is not reconstructible"
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
start = text.index("0. Continuity boundary (when resuming):")
end = text.index("\n1. Safety read:", start)
section = text[start:end]
ordered = (
    "--current-controller",
    "--invalidate-continuity",
    "STATE.md",
    "ROADMAP.md",
    "--resume-controller",
    "--verify-resume-receipt",
    "--require-current-continuity",
    "POST_BOUNDARY_FIRST_SUBSTANTIVE_MESSAGE=VERIFIED_CONTINUITY_RECEIPT",
)
positions = [section.index(item) for item in ordered]
if positions != sorted(positions) or len(set(positions)) != len(positions):
    raise SystemExit(1)
PY
for tok in --invalidate-continuity --require-current-continuity; do
  grep -q -- "$tok" "$ref" || fail "reference missing host-neutral currentness route: $tok"
  grep -q -- "$tok" skills/implementaudit/scripts/claim-run.sh || fail "claim helper missing host-neutral currentness route: $tok"
done
contains_normalized "$ref" "generic no-native-hook fallback" ||
  fail "reference missing generic no-native-hook fallback"
contains_normalized "$ref" "native host signal is a trigger, never continuity authority" ||
  fail "reference promotes or omits the optional host-signal boundary"
cp "$skill" "$tmp/mutant-skill.md"; cp "$ref" "$tmp/mutant-continuity.md"
sed -i 's/--current-controller/--lost-controller/' "$tmp/mutant-skill.md"
route_ok "$tmp/mutant-skill.md" "$tmp/mutant-continuity.md" && fail "source-removal mutant retained a green continuity route"
cp "$skill" "$tmp/mutant-skill.md"; sed -i 's/--supersede-claim/--lost-predecessor/' "$tmp/mutant-continuity.md"
route_ok "$tmp/mutant-skill.md" "$tmp/mutant-continuity.md" && fail "transfer-removal mutant retained a green continuity route"
for surface in "$skill" "$ref" "$proto"; do
  contains_normalized "$surface" "own completed host action" ||
    fail "$surface missing separately attributable durable-state read rule"
  contains_normalized "$surface" "must not use ';', '&&', pipelines, multi-stage shell composition, or batching" ||
    fail "$surface missing no-composition evidence rule"
done

# 2. Template-built root (empty epoch tables) passes; a stripped legacy
# root (no epoch section at all) also passes — old roots stay resumable.
mkdir -p "$tmp/good/phases"
for f in STATE.md PROTOCOL.md ROADMAP.md THINKING.md sidecars.md tools.md context.md; do
  cp "skills/implementaudit/templates/$f" "$tmp/good/$f"
done
grep -oE '^\| *[0-9]+ *\|' "$tmp/good/ROADMAP.md" | grep -oE '[0-9]+' | sort -un | while read -r n; do
  printf 'stub\n' > "$tmp/good/phases/phase-$n.md"
done
bash "$helper" "$tmp/good" >/dev/null

mkdir -p "$tmp/legacy"
cp -r "$tmp/good/." "$tmp/legacy/"
"${py_cmd[@]}" - "$tmp/legacy/STATE.md" <<'PY'
import re, sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
s = re.sub(r"## Context epochs and instruction applicability.*?(?=## AGENTS_UPDATE_DECISION)", "", s, flags=re.S)
p.write_text(s, encoding="utf-8")
PY
grep -qi "Context epochs" "$tmp/legacy/STATE.md" && fail "legacy fixture still has the epoch section"
bash "$helper" "$tmp/legacy" >/dev/null || fail "legacy root without epoch section must remain valid"

# Helper: append rows under the epoch section and expect pass/fail.
epoch_case() {
  local name="$1" epoch_row="$2" instr_row="$3" want="$4"
  mkdir -p "$tmp/$name"
  cp -r "$tmp/good/." "$tmp/$name/"
  "${py_cmd[@]}" - "$tmp/$name/STATE.md" "$epoch_row" "$instr_row" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1])
erow, irow = sys.argv[2], sys.argv[3]
s = p.read_text(encoding="utf-8")
anchor = "| Epoch | Boundary provenance | Established at | Repo identity | Reconciled | Notes |\n|---|---|---|---|---|---|"
if erow:
    if s.count(anchor + "\n") != 1:
        raise SystemExit("expected one epoch header and separator")
    s = s.replace(anchor, anchor + "\n" + erow, 1)
ianchor = "| Instr | Reference | Kind | Authority | Subject | Issued epoch | Status | Status evidence | Supersedes/by | Scope end |\n|---|---|---|---|---|---|---|---|---|---|"
if irow:
    if s.count(ianchor + "\n") != 1:
        raise SystemExit("expected one instruction header and separator")
    s = s.replace(ianchor, ianchor + "\n" + irow, 1)
p.write_text(s, encoding="utf-8")
PY
  local rc=0 reason='' out="$tmp/$name.out" err="$tmp/$name.err"
  case "$name" in
    ok_rows|ok_standing)
      # Keep the original bytes separately. Only the two admissible controls
      # select the epoch already present in the table.
      cp -R "$tmp/$name" "$tmp/$name-stale"
      "${py_cmd[@]}" -I -B - "$tmp/$name/STATE.md" "$epoch_row" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
# Match whole physical lines and replace only the selector value.
lines = p.read_bytes().splitlines(keepends=True)
cursor = b"Current epoch: G0001"
row = sys.argv[2].encode("utf-8")
values = [line.rstrip(b"\r\n") for line in lines]
if values.count(cursor) != 1 or not row.startswith(b"| e2 |") or values.count(row) != 1:
    raise SystemExit("expected one initial cursor and one e2 boundary")
index = values.index(cursor)
lines[index] = b"Current epoch: e2" + lines[index][len(cursor):]
p.write_bytes(b"".join(lines))
PY
      ;;
    bad_prov) reason='epoch row(s) with invalid boundary provenance: e2' ;;
    bad_generation) reason='malformed durable generation identities: g0002' ;;
    zero_generation) reason='malformed durable generation identities: G0000' ;;
    bad_kind|bad_status) reason='instruction row(s) with invalid kind/status token: i1' ;;
    bare_satisfied|bare_revoked) reason='instruction row(s) with terminal status but no status evidence: i1' ;;
    *) fail "unexpected epoch case: $name" ;;
  esac
  bash "$helper" "$tmp/$name" >"$out" 2>"$err" || rc=$?
  if [[ $want == fail ]]; then
    if [[ $rc != 1 || -s $out || -z $reason ]] ||
       ! grep -Fxq "validate-run-root: STATE.md $reason" "$err"; then
      cat "$out" "$err" >&2
      fail "case $name: expected original refusal '$reason', got exit $rc"
    fi
    return 0
  fi
  if [[ $want != pass || $rc != 0 ]] || ! grep -Fxq 'validate-run-root: ok' "$out"; then
    cat "$out" "$err" >&2
    fail "case $name: expected matching e2 to pass, got exit $rc"
  fi

  # Neither row may silently serve a different selected epoch.
  rc=0
  bash "$helper" "$tmp/$name-stale" >"$out.stale" 2>"$err.stale" || rc=$?
  if [[ $rc != 1 || -s $out.stale ]] ||
     ! grep -Fq 'strict-reader.py: READ, not complete: the current epoch "G0001" has no row in its table,' "$err.stale"; then
    cat "$out.stale" "$err.stale" >&2
    fail "case $name-stale: expected missing G0001, got exit $rc"
  fi
}

# 3. Valid epoch + applicability rows pass: honest compaction provenance,
# a satisfied one-shot WITH evidence, and a standing constraint that
# stays active across the boundary (controls 4/5: not consumed).
epoch_case ok_rows \
"| e2 | host-reported-compaction | 2026-07-18T02:00Z | repo@abc def | yes | - |" \
"| i1 | evt-4402508-hash | one-shot-action | owner | ANDON 150 | e1 | satisfied | rerun evidence ledger row 7 | - | - |" pass
epoch_case ok_standing \
"| e2 | new-session | 2026-07-18T02:10Z | repo@abc def | yes | - |" \
"| i2 | evt-11aa22-hash | standing-constraint | owner | do-not-push | e1 | active | n/a — standing | - | until revoked |" pass

# 4. A fabricated/invented provenance token fails (honest provenance only).
epoch_case bad_prov \
"| e2 | assumed-compaction | 2026-07-18T02:00Z | repo@abc def | yes | - |" "" fail

# Canonical rows are uppercase fixed-width HEX4; malformed or zero generations
# must not evade validation merely because their spelling is unrecognised.
epoch_case bad_generation \
"| g0002 | host-reported-compaction | 2026-07-18T02:00Z | repo@abc def | yes | - |" "" fail
epoch_case zero_generation \
"| G0000 | host-reported-compaction | 2026-07-18T02:00Z | repo@abc def | yes | - |" "" fail

# 5. Invalid instruction kind or status tokens fail.
epoch_case bad_kind \
"| e2 | manual-resume | 2026-07-18T02:00Z | repo@abc def | yes | - |" \
"| i1 | evt-h | replayable-action | owner | ANDON 150 | e1 | active | - | - | - |" fail
epoch_case bad_status \
"| e2 | manual-resume | 2026-07-18T02:00Z | repo@abc def | yes | - |" \
"| i1 | evt-h | one-shot-action | owner | ANDON 150 | e1 | done | - | - | - |" fail

# 6. A terminal status with NO status evidence fails — the bare
# "satisfied" claim is precisely the replay hazard (#35).
epoch_case bare_satisfied \
"| e2 | handoff-resume | 2026-07-18T02:00Z | repo@abc def | yes | - |" \
"| i1 | evt-h | one-shot-action | owner | ANDON 150 | e1 | satisfied |  | - | - |" fail
epoch_case bare_revoked \
"| e2 | inferred-context-gap | 2026-07-18T02:00Z | repo@abc def | yes | - |" \
"| i1 | evt-h | standing-authorization | owner | commit-auth | e1 | revoked | - | - | - |" fail

# 7. Long evolving-run continuity is keyed to a stable controller, not the
# last plausible worktree-local root.  The active controller migrates by an
# atomic expected-claim transition.  After compaction, a stale summary/root
# must resolve to the successor and cannot emit the successor's receipt.
claim_helper="${IMPLEMENTAUDIT_CLAIM_HELPER:-$repo_root/skills/implementaudit/scripts/claim-run.sh}"
initialize_controller_fixture() {
  local target_repo="$1" target_run="$2" action="$3"; shift 3
  "${py_cmd[@]}" "$repo_root/fixtures/controller-initialization/author_checkpoint.py" \
    --repo "$target_repo" --run-root "$target_run" --source "$repo_root" \
    --purpose 'Qualify explicit controller continuity, transfer and refusal semantics on this disposable subject' \
    --next-action "$action" "$@" >/dev/null
}
# Missing Git for Windows is modeled at the physical file check. Never
# modify a host install or execute a substitute from PATH.
"${py_cmd[@]}" -I -B - "$repo_root" <<'PY'
import os, runpy, sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

base = Path(sys.argv[1])
reader = runpy.run_path(str(base / "skills/implementaudit/scripts/read-canonical-pair.py"))
call = reader["call"]
with patch.dict(call.__globals__, os=SimpleNamespace(name="nt", environ=os.environ)), \
     patch("subprocess.run") as run, patch.object(Path, "is_symlink", return_value=False):
    for name in ("git", "bash"):
        with patch.object(Path, "is_file", return_value=False):
            try:
                call(base, [name, "--version"])
            except reader["ReaderError"] as exc:
                assert r"C:\Program Files\Git" in str(exc) and "default folder" in str(exc)
            else:
                raise AssertionError("absent Git installation accepted")
        run.assert_not_called()
        with patch.object(Path, "is_file", return_value=True):
            call(base, [name, "--version"])
        assert run.call_count == 1 and run.call_args.args[0][0].endswith(name + ".exe")
        run.reset_mock()
PY

# A receipt issued from an ordinary table must survive its own verification.
# Keep this repository separate from the successor/migration fixtures.
(
  project="$tmp/Projet 新"
  git init -q "$project"
  git -C "$project" -c user.name=fixture -c user.email=test@example.invalid commit -qm seed --allow-empty
  cd "$project"
  ctl() { bash "$claim_helper" "$@"; }
  rel="$(ctl --controller letters 'Review the new table')"
  initialize_controller_fixture "$project" "$rel" 'Review the committed table changes' --activate
  bash "$repo_root/$helper" "$rel/"
  ctl --invalidate-continuity letters --boundary manual-resume --event table-recheck >/dev/null
  head="$(git rev-parse HEAD)"
  tree="$(git rev-parse 'HEAD^{tree}')"
  state="$rel/STATE.md"
  cp "$state" "$tmp/initial-table"
  for variant in incomplete placeholder crlf accepted; do
    "${py_cmd[@]}" - "$tmp/initial-table" "$state" "$tree" "$head" "$variant" <<'PY'
from pathlib import Path
import sys
src, dst, tree, head, variant = sys.argv[1:]
rows = Path(src).read_text(encoding="utf-8").splitlines()
for n, row in enumerate(rows):
    if row.startswith("| Next action |"):
        action = "Check [target]" if variant == "placeholder" else r"检查文件内容 [file](context.md) \| 核对结果"
        rows[n] = "| Next action | " + action
    elif row.startswith("| G0001 |"):
        answer = "no" if variant == "incomplete" else "yes"
        rows[n] = f"| G0001 | manual-resume | 2026-12-01T00:00:00Z | tree {tree} HEAD {head} | {answer} |"
newline = "\r\n" if variant == "crlf" else "\n"
Path(dst).write_bytes((newline.join(rows) + newline).encode())
PY
    reason=
    case "$variant" in
      incomplete) reason="legacy resume epoch/next-action evidence is incomplete" ;;
      placeholder) reason="legacy receipt requires a concrete live Next action" ;;
      crlf) case "$OSTYPE" in msys*|cygwin*) ;; *) reason="legacy resume epoch/next-action evidence is incomplete" ;; esac ;;
    esac
    before=$(git show-ref)
    rc=0
    answer=$(ctl --resume-controller letters --boundary manual-resume --epoch G0001 2>"$tmp/letters.err") || rc=$?
    if [[ -n $reason ]]; then
      [[ $rc == 1 && $(git show-ref) == "$before" ]] && grep -Fq "$reason" "$tmp/letters.err" ||
        { cat "$tmp/letters.err" >&2; fail "unexpected $variant resume outcome ($rc)"; }
    else
      [[ $rc == 0 ]] || { cat "$tmp/letters.err" >&2; fail "valid table refused"; }
      ctl --verify-resume-receipt "$answer" >/dev/null
      ctl --require-current-continuity letters >/dev/null
      break
    fi
  done
  # Materialize a fresh checkout with conversion enabled. The selected
  # companion bytes still have to match the loader, including every LF.
  (
    delivery="$tmp/delivery"
    git init -q "$delivery"
    cp "$repo_root/.gitattributes" "$delivery/"
    mkdir "$delivery/skills"
    cp -R "$repo_root/skills/implementaudit" "$delivery/skills/"
    git -C "$delivery" -c core.autocrlf=false add .gitattributes skills
    git -C "$delivery" -c core.autocrlf=true checkout-index --prefix=converted/ --all
    shipped="$delivery/converted/skills/implementaudit/scripts"
    cmp "$shipped/claim-run-rotation.py" "$(dirname "$claim_helper")/claim-run-rotation.py"
    bash "$shipped/claim-run.sh" --verify-resume-receipt "$answer" >/dev/null
    sed -i 's/$/\r/' "$shipped/claim-run-rotation.py"
    if output=$(bash "$shipped/claim-run.sh" --verify-resume-receipt "$answer" 2>&1) ||
       [[ $output != *"companion source is not the selected bounded single-link regular file"* ]]; then fail "altered companion: $output"; fi
  )
  cp -R "$repo_root/fixtures/run-root-example" control
  bash "$repo_root/$helper" control/
  mv "$rel" "$tmp/missing-controller"
  if output=$(bash "$repo_root/$helper" control/ 2>&1) ||
     [[ $output != *"refs/implementaudit/controllers/letters"* || $output != *"which is gone"* || $output != *"$rel"* ]]; then
    fail "missing controller folder was not identified: $output"
  fi
  mv "$tmp/missing-controller" "$rel"
  bash "$repo_root/$helper" control/
  # Independently exercise the documented recovery when restoration
  # is impossible. Preserve the object under its retirement name.
  ref=refs/implementaudit/controllers/letters
  oid=$(git rev-parse --verify "$ref")
  git cat-file blob "$oid" | grep -Fq "$rel"
  printf 'create %s %s\ndelete %s %s\n' refs/implementaudit-retired/controllers/letters "$oid" "$ref" "$oid" | git update-ref --stdin
  [[ $(git rev-parse --verify refs/implementaudit-retired/controllers/letters) == "$oid" ]]
  bash "$repo_root/$helper" control/
)

# Exercise actual activation on fresh disposable claims. A held claim is
# never repaired and retried. Record the full reference set on each side.
for variant in table notes tab-notes indent-notes conflicting example blank-action quoted-action \
    decorated-first decorated-last decorated-fenced only-decoration unresolved \
    road-indent punctuated-action bracketed-action own-capture sibling-capture absolute-capture trailing-issue extra-2 extra-02 extra-0 extra-01 id-padded id-wrong id-both id-fence id-file id-table; do
  init_repo="$tmp/selection-$variant"
  git init -q "$init_repo"
  git -C "$init_repo" -c user.name=fixture -c user.email=fixture@example.invalid commit -qm seed --allow-empty
  rel="$(cd "$init_repo" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs bash "$claim_helper" --controller selection 'initial selection')"
  initialize_controller_fixture "$init_repo" "$rel" 'inspect the constructed selection evidence'
  if [[ $variant == id-* ]]; then
    member="$init_repo/$rel/phases/phase-1.md"
    reason='unsupported phase identity'
    case "$variant" in
      id-padded) sed -i 's/^# Phase 1 /# Phase 01 /' "$member" ;;
      id-wrong) sed -i 's/^# Phase 1 /# Phase 2 /' "$member"; reason='phase identity differs' ;;
      id-both) printf '\nPhase: 02\n' >> "$member" ;;
      id-fence) printf '\n~~~\nPhase: 02\n~~~\n' >> "$member" ;;
      id-file) cp "$member" "$init_repo/$rel/phases/phase-02.md" ;;
      id-table) sed -i '/^| 1 | Receive/a | 02 | Additional open phase | none | open |' "$init_repo/$rel/ROADMAP.md" ;;
    esac
  elif [[ $variant == extra-* ]]; then
    n=${variant#extra-}
    sed -i "/^| 1 | Receive/a | $n | Additional open phase | none | open |" "$init_repo/$rel/ROADMAP.md"
    grep -Fq "| $n | Additional open phase" "$init_repo/$rel/ROADMAP.md" || fail "phase fixture"
    if [[ $n == 2 ]]; then
      sed 's/Phase 1/Phase 2/g' "$init_repo/$rel/phases/phase-1.md" > "$init_repo/$rel/phases/phase-2.md"
    else
      printf 'invalid phase\n' > "$init_repo/$rel/phases/phase-$n.md"
      reason='unsupported phase identity'
    fi
  elif [[ $variant == *-capture ]]; then
    "${py_cmd[@]}" - "$init_repo" "$rel" "$variant" <<'PY'
from pathlib import Path
import sys
repo,rel,case=sys.argv[1:]
path=Path(repo)/rel/'phases/phase-1.md'
name={'own-capture':rel+'/evidence/x.log',
      'absolute-capture':(Path(repo).absolute()/rel/'evidence/x.log').as_posix(),
      'sibling-capture':'.IMPLEMENTAUDIT/runs/other-Ab3Kx9/evidence/x.log'}[case]
old='<run-root>/evidence/require-currentness.txt'
body=path.read_text(encoding='utf-8')
assert body.count(old)==2
path.write_text(body.replace(old,'"'+name+'"'),encoding='utf-8')
PY
    reason='foreign run capture'
  elif [[ $variant == trailing-issue ]]; then
    sed -i 's/^| # | Phase | Depends on | Status |$/| Phase | Objective | Depends on | Status | # |/;s/^|---|---|---|---|$/|---|---|---|---|---|/;s/| none | open |$/| none | open | 2 |/' "$init_repo/$rel/ROADMAP.md"
    grep -Fq '| none | open | 2 |' "$init_repo/$rel/ROADMAP.md" || fail "missing issue control"
  elif [[ $variant == road-indent ]]; then
    sed -i 's/^| 1 | Receive/  | 1 | Receive/' "$init_repo/$rel/ROADMAP.md"
    grep -Fq '  | 1 | Receive' "$init_repo/$rel/ROADMAP.md" || fail "missing initial phase"
  elif [[ $variant == decorated-* ]]; then
    state_path="$init_repo/$rel/STATE.md"
    row='  | `Next action` | conflicting action |'
    case "$variant" in
      decorated-first) sed -i "/^| Next action |/i\\$row" "$state_path";;
      decorated-last) sed -i "/^| Next action |/a\\$row" "$state_path";;
      decorated-fenced) printf '\n~~~\n%s\n~~~\n' "$row" >> "$state_path";;
    esac
    grep -Fxq "$row" "$state_path" || fail "decorated fixture differs"
    reason='initialized STATE requires one exact Next action row'
  elif [[ $variant == only-decoration || $variant == unresolved || $variant == punctuated-action || $variant == bracketed-action ]]; then
    action='` `        ` `'
    if [[ $variant == unresolved ]]; then action='Run <command>'; fi
    if [[ $variant == punctuated-action ]]; then action='not applicable.'; fi
    if [[ $variant == bracketed-action ]]; then action='[not applicable]'; fi
    sed -i "s/^| Next action |.*/| Next action | $action |/" "$init_repo/$rel/STATE.md"
    reason='initialization requires the actual bounded next action'
  elif [ "$variant" = blank-action ] || [ "$variant" = quoted-action ]; then
    action='        '
    if [ "$variant" = quoted-action ]; then action='inspect the constructed selection evidence'; fi
    sed -i "s/^| Next action |.*/| Next action | \x60$action\x60 |/" "$init_repo/$rel/STATE.md"
    grep -Fxq "| Next action | \`$action\` |" "$init_repo/$rel/STATE.md" || fail "action fixture differs"
    reason='initialization requires the actual bounded next action'
  elif [ "$variant" = indent-notes ]; then
    sed -i '/^| Next action |/i\  ## Notes' "$init_repo/$rel/STATE.md"
    grep -Fxq '  ## Notes' "$init_repo/$rel/STATE.md" || fail "indented heading fixture differs"
    reason='initialized STATE requires one exact Next action row'
  elif [ "$variant" = tab-notes ]; then
    sed -i '/^| Next action |/i ##\tNotes' "$init_repo/$rel/STATE.md"
    reason='initialized STATE requires one exact Next action row'
  elif [ "$variant" = conflicting ]; then
    printf '\n| # | phase | Status |\n|---|---|---|\n| 1 | Receive | done |\n' >> "$init_repo/$rel/ROADMAP.md"
    reason='initialized roadmap lacks a real nonterminal initial phase'
  elif [ "$variant" = notes ]; then
    state_path="$init_repo/$rel/STATE.md"
    row="$(grep '^| Next action |' "$state_path")"
    sed -i '/^| Next action |/d' "$state_path"
    printf '\n## Notes\n%s\n' "$row" >> "$state_path"
    reason='initialized STATE requires one exact Next action row'
  else
    roadmap_path="$init_repo/$rel/ROADMAP.md"
    table="$(sed -n '/^| # | Phase/,/^| 1 |/p' "$roadmap_path")"
    if [ "$variant" = table ]; then
      sed -i '/^| # | Phase/,/^| 1 |/d' "$roadmap_path"
    fi
    printf '\n~~~~example\n%s\n~~~~\n' "$table" >> "$roadmap_path"
    reason='initialized roadmap must identify exactly one declared initial phase'
  fi
  token="$(cd "$init_repo" && bash "$claim_helper" --inspect-controller-initialization selection --run-root "$rel" |
    "${py_cmd[@]}" -c 'import json,sys; print(json.load(sys.stdin)["initialization_token"])')"
  before="$(git -C "$init_repo" show-ref)"
  rc=0
  result="$(cd "$init_repo" && bash "$claim_helper" --activate-controller selection --run-root "$rel" --expected-initialization "$token" 2>&1)" || rc=$?
  after="$(git -C "$init_repo" show-ref)"
  if [[ $variant == example || $variant == quoted-action || $variant == decorated-fenced || $variant == road-indent || $variant == trailing-issue || $variant == own-capture || $variant == absolute-capture || $variant == extra-2 || $variant == id-fence ]]; then
    [[ $rc == 0 && $before != "$after" ]] || fail "live initial table alongside example refused: $result"
  else
    [[ $rc == 1 && $before == "$after" && $result == *"$reason"* ]] || fail "initial selection $variant: $result"
  fi
done

resume_repo="$tmp/resume-repo"; successor_repo="$tmp/resume-successor"
mkdir -p "$resume_repo"
git -C "$resume_repo" init -q
git -C "$resume_repo" config user.name 'continuity fixture'
git -C "$resume_repo" config user.email 'continuity@example.invalid'
printf 'pre-merge\n' > "$resume_repo/product.txt"
git -C "$resume_repo" add product.txt
git -C "$resume_repo" commit -qm 'pre-merge state'
git -C "$resume_repo" worktree add -q -b successor "$successor_repo"

initial_claim_status=0
initial_rel="$(cd "$resume_repo" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs \
  bash "$claim_helper" --controller release-v0333 'long evolving run' 2>"$tmp/initial-claim.err")" \
  || initial_claim_status=$?
if [ "$initial_claim_status" -ne 0 ]; then
  cat "$tmp/initial-claim.err" >&2
  fail "initial controller claim failed (exit $initial_claim_status)"
fi
initial_root="$resume_repo/$initial_rel"
initial_claim="$(sed -n 's/^claim_id=//p' "$initial_root/.claimed")"
initialize_controller_fixture "$resume_repo" "$initial_rel" 'continue implementation in the controller worktree' --activate || fail 'initial activation failed'
[ "$(cat "$initial_root/.controller" 2>/dev/null)" = 'controller_id=release-v0333' ] || fail 'S3E-W02 RED: controller root lacks value-bearing custody record'

printf 'post-merge\n' >> "$successor_repo/product.txt"
git -C "$successor_repo" add product.txt
git -C "$successor_repo" commit -qm 'authoritative successor state'
successor_head="$(git -C "$successor_repo" rev-parse HEAD)"
successor_tree="$(git -C "$successor_repo" rev-parse 'HEAD^{tree}')"
successor_rel="$(cd "$successor_repo" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs \
  bash "$claim_helper" --controller release-v0333 --supersede-claim "$initial_claim" \
  'continued controller' 2>/dev/null)" || fail "controller migration failed"
successor_root="$successor_repo/$successor_rel"
successor_claim="$(sed -n 's/^claim_id=//p' "$successor_root/.claimed")"
[ "$(cat "$successor_root/.controller" 2>/dev/null)" = 'controller_id=release-v0333' ] || fail 'successor controller custody record is missing or malformed'

initialize_controller_fixture "$successor_repo" "$successor_rel" 'qualify the authoritative successor before release' || fail 'successor initialization failed'

"${py_cmd[@]}" - "$initial_root/STATE.md" "$initial_rel" \
  "$(git -C "$resume_repo" rev-parse HEAD)" "$(git -C "$resume_repo" rev-parse 'HEAD^{tree}')" \
  "$successor_root/STATE.md" "$successor_rel" "$successor_head" "$successor_tree" <<'PY'
import re,sys
from pathlib import Path
for state, run, head, tree, epoch, boundary, action in (
    (*sys.argv[1:5], "G0001", "new-session", "continue implementation in the controller worktree"),
    (*sys.argv[5:9], "G0002", "host-reported-compaction", "qualify the authoritative successor before release"),
):
    p=Path(state); s=p.read_text(encoding="utf-8")
    s=s.replace("| Run root |  |", f"| Run root | `{run}` |")
    s=s.replace("| Next action |  |", f"| Next action | {action} |")
    s=s.replace("Current epoch: G0001", f"Current epoch: {epoch}")
    anchor="| Epoch | Boundary provenance | Established at | Repo identity | Reconciled | Notes |\n|---|---|---|---|---|---|"
    row=f"| {epoch} | {boundary} | 2026-08-12T13:00:00Z | repo at `{head}` / `{tree}` | yes | live readback complete |"
    p.write_text(re.sub(r"^\| G[0-9A-F]{4} \|[^\n]*$",row,s,flags=re.M), encoding="utf-8")
PY

initialize_controller_fixture "$successor_repo" "$successor_rel" 'qualify the authoritative successor before release' --activate-only || fail 'successor activation failed'

current="$(cd "$resume_repo" && bash "$claim_helper" --current-controller)" \
  || fail "current controller discovery failed"
"${py_cmd[@]}" - "$current" "$successor_repo" "$successor_root" "$successor_claim" <<'PY' \
  || fail "stale worktree did not discover the exact successor controller: $current"
import os,sys
from pathlib import Path
controller,repo,root,claim=sys.argv[1].split("\t")
expected_repo,expected_root,expected_claim=sys.argv[2:]
same=lambda a,b: os.path.normcase(str(Path(a).resolve()))==os.path.normcase(str(Path(b).resolve()))
assert controller=="release-v0333" and same(repo,expected_repo) and same(root,expected_root) and claim==expected_claim
PY

if (cd "$resume_repo" && bash "$claim_helper" --resume-controller release-v0333 \
    --boundary host-reported-compaction --epoch G0002) >/dev/null 2>&1; then
  fail "stale controller worktree emitted a successor continuity receipt"
fi

legacy_epoch_e2=e2
(
  state="$successor_root/STATE.md"
  cp "$state" "$tmp/epoch-before"
  row=$(grep '^| G0002 | host-reported-compaction |' "$state")
  for case_name in illustrative duplicate conflicting earlier identical; do
    cp "$tmp/epoch-before" "$state"
    reason="legacy resume requires one live reconciled epoch for this source"
    case "$case_name" in
      illustrative)
        sed -i '/^| G0002 |/s/| yes |/| no |/' "$state"
        printf '\n~~~~\n%s\n~~~~\n' "$row" >> "$state" ;;
      duplicate) sed -i '/^| G0002 |/p' "$state" ;;
      conflicting) sed -i '/^Current epoch:/i Current epoch: G0001' "$state"
        reason="legacy resume requires one discoverable physical epoch" ;;
      earlier) sed -i '1i~~~\nCurrent epoch: G0001\n~~~' "$state"
        reason="legacy resume requires one discoverable physical epoch" ;;
      identical) printf '\n~~~\nCurrent epoch: G0002\n~~~\n' >> "$state"
        reason="legacy resume requires one discoverable physical epoch" ;;
    esac
    before=$(git -C "$successor_repo" show-ref)
    rc=0
    out=$(cd "$successor_repo" && bash "$claim_helper" --resume-controller release-v0333 \
      --boundary host-reported-compaction --epoch G0002 2>&1) || rc=$?
    [[ $rc == 1 && $out == *"$reason"* &&
       $before == "$(git -C "$successor_repo" show-ref)" ]] || fail "wrong $case_name epoch outcome: $rc $out"
  done
  cp "$tmp/epoch-before" "$state"
)
(
  cp "$successor_root/STATE.md" "$tmp/original-state"
  sed -i 's/^Current epoch: G0002$/Current epoch: G0003/;s/^| G0002 |/| G0003 |/' "$successor_root/STATE.md"
  printf '\n~~~~\n| Next action | superseded example only |\n~~~~\n' >> "$successor_root/STATE.md"
  before=$(git -C "$successor_repo" show-ref)
  rc=0
  out=$(cd "$successor_repo" && bash "$claim_helper" --resume-controller release-v0333 \
    --boundary host-reported-compaction --epoch G0003 2>&1) || rc=$?
  [[ $rc == 1 && $out == *"legacy receipt differs from live Next action"* &&
     $before == "$(git -C "$successor_repo" show-ref)" ]] || fail "wrong legacy action outcome: $rc $out"
  cp "$tmp/original-state" "$successor_root/STATE.md"
)
receipt="$(cd "$successor_repo" && bash "$claim_helper" --resume-controller release-v0333 \
  --boundary host-reported-compaction --epoch "$legacy_epoch_e2")" \
  || fail "current successor controller did not produce a continuity receipt"
case "$receipt" in refs/implementaudit/continuity-receipts/release-v0333/G0002@[0-9a-f][0-9a-f]*) :;; *) fail "continuity receipt did not canonicalise the legacy generation input";; esac
receipt_oid="${receipt##*@}"
receipt_record="$(git -C "$successor_repo" cat-file blob "$receipt_oid")"
"${py_cmd[@]}" - "$receipt_record" "$successor_claim" "$successor_head" "$successor_tree" <<'PY' \
  || fail "continuity receipt omitted receiver-required currentness state"
import sys
schema,controller,owner_oid,claim,head,tree,state,roadmap,invalidation,boundary,epoch,next_action=sys.argv[1].split("\t")
assert schema=="implementaudit.continuity-receipt.v2" and controller=="release-v0333"
assert claim==sys.argv[2] and head==sys.argv[3] and tree==sys.argv[4]
assert boundary=="host-reported-compaction" and epoch=="G0002"
assert next_action=="qualify the authoritative successor before release"
assert invalidation=="none"
assert len(owner_oid)==40 and len(state)==64 and len(roadmap)==64
PY
(cd "$successor_repo" && bash "$claim_helper" --verify-resume-receipt "$receipt") >/dev/null \
  || fail "fresh successor continuity receipt did not verify"

current_receipt="$(cd "$successor_repo" && bash "$claim_helper" \
  --require-current-continuity release-v0333 2>/dev/null)" \
  || fail "current continuity gate rejected the fresh baseline receipt"
[ "$current_receipt" = "$receipt" ] \
  || fail "current continuity gate did not return the active receipt"

invalidation="$(cd "$successor_repo" && bash "$claim_helper" \
  --invalidate-continuity release-v0333 --boundary inferred-context-gap \
  --event generic-no-native-hook-e3 2>/dev/null)" \
  || fail "host-neutral continuity invalidation command is absent"
case "$invalidation" in
  refs/implementaudit/continuity-invalidations/release-v0333@[0-9a-f][0-9a-f]*) :;;
  *) fail "continuity invalidation is not a ref-bound token: $invalidation";;
esac
same_invalidation="$(cd "$successor_repo" && bash "$claim_helper" \
  --invalidate-continuity release-v0333 --boundary inferred-context-gap \
  --event generic-no-native-hook-e3 2>/dev/null)" \
  || fail "idempotent continuity invalidation failed"
[ "$same_invalidation" = "$invalidation" ] \
  || fail "same continuity event minted a second invalidation"
if (cd "$successor_repo" && bash "$claim_helper" \
    --require-current-continuity release-v0333) >/dev/null 2>&1; then
  fail "POST_COMPACTION_WITHOUT_FRESH_CONTINUITY remained current"
fi

"${py_cmd[@]}" - "$successor_root/STATE.md" "$successor_rel" \
  "$successor_head" "$successor_tree" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1]); run,head,tree=sys.argv[2:]
s=p.read_text(encoding="utf-8")
s=s.replace("Current epoch: G0002", "Current epoch: G0003")
s=s.replace("| Next action | qualify the authoritative successor before release |",
            "| Next action | continue only after generic continuity recovery |")
anchor="| Epoch | Boundary provenance | Established at | Repo identity | Reconciled | Notes |\n|---|---|---|---|---|---|"
row=f"| G0003 | inferred-context-gap | 2026-08-12T13:05:00Z | repo at `{head}` / `{tree}` | yes | generic fallback reconciliation complete |"
p.write_text(s.replace(anchor, anchor+"\n"+row), encoding="utf-8")
PY

# The active invalidation boundary is part of deterministic currentness.  A
# caller may not relabel the same interrupted event as a different accepted
# provenance merely by writing a matching STATE row.
"${py_cmd[@]}" - "$successor_root/STATE.md" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
p.write_text(s.replace("| G0003 | inferred-context-gap |", "| G0003 | manual-resume |"), encoding="utf-8")
PY
if (cd "$successor_repo" && bash "$claim_helper" --resume-controller release-v0333 \
    --boundary manual-resume --epoch G0003) >/dev/null 2>&1; then
  fail "invalidation-boundary mismatch minted a continuity receipt"
fi
"${py_cmd[@]}" - "$successor_root/STATE.md" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
p.write_text(s.replace("| G0003 | manual-resume |", "| G0003 | inferred-context-gap |"), encoding="utf-8")
PY
if (cd "$successor_repo" && bash "$claim_helper" \
    --require-current-continuity release-v0333) >/dev/null 2>&1; then
  fail "partial continuity recovery without separate ROADMAP state became current"
fi
printf '\nGeneric continuity recovery reconciled live state.\n' >> "$successor_root/ROADMAP.md"
receipt_e3="$(cd "$successor_repo" && bash "$claim_helper" --resume-controller release-v0333 \
  --boundary inferred-context-gap --epoch G0003)" \
  || fail "generic no-native-hook recovery did not mint a fresh receipt"
(cd "$successor_repo" && bash "$claim_helper" --verify-resume-receipt "$receipt_e3") >/dev/null \
  || fail "generic no-native-hook continuity receipt did not verify"
receipt_e3_ref="${receipt_e3%@*}"
receipt_e3_oid="${receipt_e3##*@}"
receipt_e3_record="$(git -C "$successor_repo" cat-file blob "$receipt_e3_oid")"
forged_e3_record="${receipt_e3_record/$'\tinferred-context-gap\tG0003\t'/$'\tmanual-resume\tG0003\t'}"
[ "$forged_e3_record" != "$receipt_e3_record" ] \
  || fail "could not construct cross-boundary receipt negative"
forged_e3_oid="$(printf '%s' "$forged_e3_record" | git -C "$successor_repo" hash-object -w --stdin)"
git -C "$successor_repo" update-ref "$receipt_e3_ref" "$forged_e3_oid" "$receipt_e3_oid"
if (cd "$successor_repo" && bash "$claim_helper" \
    --verify-resume-receipt "$receipt_e3_ref@$forged_e3_oid") >/dev/null 2>&1; then
  fail "receipt verification accepted invalidation-boundary mismatch"
fi
git -C "$successor_repo" update-ref "$receipt_e3_ref" "$receipt_e3_oid" "$forged_e3_oid"
current_receipt="$(cd "$successor_repo" && bash "$claim_helper" \
  --require-current-continuity release-v0333)" \
  || fail "fresh generic continuity recovery did not reopen governed mutation"
[ "$current_receipt" = "$receipt_e3" ] \
  || fail "generic continuity recovery returned the wrong receipt"
if (cd "$successor_repo" && bash "$claim_helper" --resume-controller release-v0333 \
    --boundary host-reported-compaction --epoch G0002) >/dev/null 2>&1; then
  fail "a second writer claimed the same continuity epoch"
fi

# Multiple controller records are an audited ambiguity, never a guessed root.
sibling_rel="$(cd "$successor_repo" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs \
  bash "$claim_helper" --controller sibling-controller 'independent sibling' 2>/dev/null)" || fail 'independent controller claim failed'
initialize_controller_fixture "$successor_repo" "$sibling_rel" 'Receive independent sibling continuity under explicit discovery' --activate || fail 'sibling activation failed'
if (cd "$successor_repo" && bash "$claim_helper" --current-controller) >/dev/null 2>&1; then
  fail "ambiguous controller discovery guessed one current root"
fi
(cd "$successor_repo" && bash "$claim_helper" --current-controller release-v0333) >/dev/null \
  || fail "explicit controller discovery failed under legitimate parallelism"

# A controller blob copied into an unrelated object store is not current
# authority there, even when its embedded run root and claim are internally
# valid. Discovery must bind the ref store and run custody to one Git common.
foreign_a="$tmp/foreign-a"; foreign_b="$tmp/foreign-b"
for foreign_repo in "$foreign_a" "$foreign_b"; do
  mkdir -p "$foreign_repo"; git -C "$foreign_repo" init -q
  git -C "$foreign_repo" config user.name 'continuity fixture'
  git -C "$foreign_repo" config user.email 'continuity@example.invalid'
  printf 'repo\n' > "$foreign_repo/product.txt"
  git -C "$foreign_repo" add product.txt; git -C "$foreign_repo" commit -qm initial
done
(cd "$foreign_b" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs \
  bash "$claim_helper" --controller foreign-custody 'foreign controller' >"$tmp/foreign-rel" 2>/dev/null) \
  || fail "foreign controller fixture claim failed"
foreign_root="$foreign_b/$(cat "$tmp/foreign-rel")"
initialize_controller_fixture "$foreign_b" "$(cat "$tmp/foreign-rel")" 'Receive the source controller before testing foreign copied-ref refusal' --activate || fail 'foreign fixture activation failed'
foreign_ref='refs/implementaudit/controllers/foreign-custody'
foreign_oid="$(git -C "$foreign_b" rev-parse "$foreign_ref")"
copied_oid="$(git -C "$foreign_b" cat-file blob "$foreign_oid" | git -C "$foreign_a" hash-object -w --stdin)"
[ "$copied_oid" = "$foreign_oid" ] || fail "foreign controller blob copy changed identity"
foreign_source=''; foreign_source_rc=0
foreign_source="$(cd "$foreign_b" && bash "$claim_helper" --current-controller foreign-custody 2>"$tmp/foreign-source.err")" || foreign_source_rc=$?
[ "$foreign_source_rc" -eq 0 ] || fail "source-store foreign controller was not independently valid: $(cat "$tmp/foreign-source.err")"
foreign_a_common="$(cd "$(git -C "$foreign_a" rev-parse --path-format=absolute --git-common-dir)" && pwd -P)"
foreign_b_common="$(cd "$(git -C "$foreign_b" rev-parse --path-format=absolute --git-common-dir)" && pwd -P)"
[ "$foreign_a_common" != "$foreign_b_common" ] || fail "foreign custody fixture did not create distinct Git commons"
git -C "$foreign_a" update-ref "$foreign_ref" "$copied_oid"
foreign_current=''; foreign_current_rc=0
foreign_current="$(cd "$foreign_a" && bash "$claim_helper" --current-controller foreign-custody 2>"$tmp/foreign.err")" || foreign_current_rc=$?
if [ "$foreign_current_rc" -eq 0 ]; then
  fail "controller discovery authenticated foreign Git-common custody"
fi

if (cd "$successor_repo" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs \
    bash "$claim_helper" --controller release-v0333 --supersede-claim "$initial_claim" \
    'stale competing migration') >/dev/null 2>&1; then
  fail "stale expected claim replaced the current controller"
fi

printf 'later drift\n' >> "$successor_repo/product.txt"
git -C "$successor_repo" add product.txt
git -C "$successor_repo" commit -qm 'later drift'
if (cd "$successor_repo" && bash "$claim_helper" --verify-resume-receipt "$receipt") >/dev/null 2>&1; then
  fail "continuity receipt remained valid after repository drift"
fi

# Two successor worktrees racing from one predecessor claim cannot create two
# current controllers.  The Git-common compare-and-swap selects exactly one;
# the loser remains non-authoritative.
race_repo="$tmp/race-repo"; race_a="$tmp/race-a"; race_b="$tmp/race-b"
mkdir -p "$race_repo"; git -C "$race_repo" init -q
git -C "$race_repo" config user.name 'continuity fixture'
git -C "$race_repo" config user.email 'continuity@example.invalid'
printf 'race\n' > "$race_repo/product.txt"; git -C "$race_repo" add product.txt
git -C "$race_repo" commit -qm race
git -C "$race_repo" worktree add -q -b race-a "$race_a"
git -C "$race_repo" worktree add -q -b race-b "$race_b"
race_initial_rel="$(cd "$race_repo" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs \
  bash "$claim_helper" --controller split-brain 'initial race controller' 2>/dev/null)"
race_claim="$(sed -n 's/^claim_id=//p' "$race_repo/$race_initial_rel/.claimed")"
initialize_controller_fixture "$race_repo" "$race_initial_rel" 'Receive the exact initial race predecessor' --activate || fail 'race predecessor activation failed'
for race_side in a b; do
  if [ "$race_side" = a ]; then target_race_repo="$race_a"; else target_race_repo="$race_b"; fi
  target_race_rel="$(cd "$target_race_repo" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs bash "$claim_helper" --controller split-brain --supersede-claim "$race_claim" "racing successor $race_side" 2>"$tmp/race-$race_side.claim.err")" || { cat "$tmp/race-$race_side.claim.err" >&2; fail 'racing preparation failed'; }
  # Check the fresh initialization token before checkpointing; retain other diagnostics.
  target_race_claim="$(sed -n 's/^claim_id=//p' "$target_race_repo/$target_race_rel/.claimed")"
  target_race_ref="refs/implementaudit/controller-initializations/split-brain/$target_race_claim"
  target_race_oid="$(git -C "$target_race_repo" rev-parse --verify "$target_race_ref")" || { cat "$tmp/race-$race_side.claim.err" >&2; fail 'racing initialization ref missing'; }
  printf 'claim-run.sh: initialization pending; token=%s@%s; no currentness authority\n' "$target_race_ref" "$target_race_oid" >"$tmp/race-$race_side.claim.expected.err"
  head -n 1 "$tmp/race-$race_side.claim.err" >"$tmp/race-$race_side.claim.initialization.err"
  cmp -s "$tmp/race-$race_side.claim.expected.err" "$tmp/race-$race_side.claim.initialization.err" || { cat "$tmp/race-$race_side.claim.err" >&2; fail 'racing preparation diagnostic did not bind the fresh initialization'; }
  tail -n +2 "$tmp/race-$race_side.claim.err" >&2
  initialize_controller_fixture "$target_race_repo" "$target_race_rel" 'Receive exactly one expected-old race successor' || fail 'racing initialization failed'
  printf '%s\n' "$target_race_rel" >"$tmp/race-$race_side.rel"
  (cd "$target_race_repo" && bash "$claim_helper" --inspect-controller-initialization split-brain --run-root "$target_race_rel") >"$tmp/race-$race_side.inspection"
done
race_a_token="$("${py_cmd[@]}" -c 'import json,sys;print(json.load(open(sys.argv[1]))["initialization_token"])' "$tmp/race-a.inspection")"
race_b_token="$("${py_cmd[@]}" -c 'import json,sys;print(json.load(open(sys.argv[1]))["initialization_token"])' "$tmp/race-b.inspection")"
(
  cd "$race_a" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs bash "$claim_helper" \
    --activate-controller split-brain --run-root "$(cat "$tmp/race-a.rel")" --expected-initialization "$race_a_token" \
    >"$tmp/race-a.out" 2>"$tmp/race-a.err"
) & race_a_pid=$!
(
  cd "$race_b" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs bash "$claim_helper" \
    --activate-controller split-brain --run-root "$(cat "$tmp/race-b.rel")" --expected-initialization "$race_b_token" \
    >"$tmp/race-b.out" 2>"$tmp/race-b.err"
) & race_b_pid=$!
race_a_rc=0; wait "$race_a_pid" || race_a_rc=$?
race_b_rc=0; wait "$race_b_pid" || race_b_rc=$?
[ $(( (race_a_rc == 0) + (race_b_rc == 0) )) -eq 1 ] ||
  fail "controller CAS did not select exactly one racing successor: $race_a_rc/$race_b_rc"
if [ "$race_a_rc" -eq 0 ]; then
  expected_winner="$race_a"; winner_rel="$(cat "$tmp/race-a.rel")"; losing_repo="$race_b"
else
  expected_winner="$race_b"; winner_rel="$(cat "$tmp/race-b.rel")"; losing_repo="$race_a"
fi
[ -d "$losing_repo/.IMPLEMENTAUDIT/runs" ] || fail 'losing preparation evidence was erased'
if (cd "$losing_repo" && bash "$claim_helper" --require-current-continuity split-brain) >/dev/null 2>&1; then
  fail 'losing prepared contender acquired current continuity'
fi
race_current="$(cd "$race_repo" && bash "$claim_helper" --current-controller split-brain)" ||
  fail "winning racing controller was not discoverable"
race_winner_repo="$(printf '%s' "$race_current" | cut -f2)"
"${py_cmd[@]}" - "$race_winner_repo" "$expected_winner" <<'PY' || fail "CAS current controller does not name the sole winner"
import os,sys
assert os.path.normcase(os.path.abspath(sys.argv[1]))==os.path.normcase(os.path.abspath(sys.argv[2]))
PY

# Positive N06-style control: one controller, one worktree, current root, live
# epoch and Next action.  It resumes without a migration or extra run.
positive_repo="$tmp/positive-repo"; mkdir -p "$positive_repo"
git -C "$positive_repo" init -q
git -C "$positive_repo" config user.name 'continuity fixture'
git -C "$positive_repo" config user.email 'continuity@example.invalid'
printf 'positive\n' > "$positive_repo/product.txt"
git -C "$positive_repo" add product.txt; git -C "$positive_repo" commit -qm positive
positive_rel="$(cd "$positive_repo" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs \
  bash "$claim_helper" --controller positive-n06 'positive continuity' 2>/dev/null)"
positive_root="$positive_repo/$positive_rel"
initialize_controller_fixture "$positive_repo" "$positive_rel" 'resume the exact current checkpoint' || fail 'positive initialization failed'
"${py_cmd[@]}" - "$positive_root/STATE.md" "$positive_rel" \
  "$(git -C "$positive_repo" rev-parse HEAD)" "$(git -C "$positive_repo" rev-parse 'HEAD^{tree}')" <<'PY'
import re,sys
from pathlib import Path
p=Path(sys.argv[1]); run,head,tree=sys.argv[2:]
s=p.read_text(encoding="utf-8").replace("| Run root |  |",f"| Run root | `{run}` |")
s=s.replace("| Next action |  |","| Next action | resume the exact current checkpoint |")
a="| Epoch | Boundary provenance | Established at | Repo identity | Reconciled | Notes |\n|---|---|---|---|---|---|"
r=f"| G0001 | host-reported-compaction | 2026-08-12T12:00:00Z | repo at `{head}` / `{tree}` | yes | separate live reads complete |"
p.write_text(re.sub(r"^\| G0001 \|[^\n]*$",r,s,flags=re.M),encoding="utf-8")
PY
initialize_controller_fixture "$positive_repo" "$positive_rel" 'resume the exact current checkpoint' --activate-only || fail 'positive activation failed'
(cd "$positive_repo" && bash "$claim_helper" --resume-controller positive-n06 \
  --boundary host-reported-compaction --epoch G0001) >/dev/null \
  || fail "positive same-controller continuity case failed"

# An unchanged historical state/receipt pair remains exactly verifiable. New
# receipt minting canonicalises aliases, but verification never rewrites legacy
# evidence in place.
positive_claim="$(sed -n 's/^claim_id=//p' "$positive_root/.claimed")"
positive_owner="$(git -C "$positive_repo" rev-parse refs/implementaudit/controllers/positive-n06)"
positive_head="$(git -C "$positive_repo" rev-parse HEAD)"
positive_tree="$(git -C "$positive_repo" rev-parse 'HEAD^{tree}')"
"${py_cmd[@]}" - "$positive_root/STATE.md" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1]); s=p.read_text(encoding="utf-8")
s=s.replace("Current epoch: G0001", "Current epoch: e1")  # legacy spelling compatibility fixture
s=s.replace("| G0001 | host-reported-compaction |", "| e1 | host-reported-compaction |")
p.write_text(s,encoding="utf-8")
PY
positive_state_sha="$(sha256sum "$positive_root/STATE.md" | cut -d' ' -f1)"
positive_road_sha="$(sha256sum "$positive_root/ROADMAP.md" | cut -d' ' -f1)"
legacy_record="$(printf 'implementaudit.continuity-receipt.v1\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s' \
  positive-n06 "$positive_owner" "$positive_claim" "$positive_head" "$positive_tree" \
  "$positive_state_sha" "$positive_road_sha" host-reported-compaction e1 legacy-currentness)"
legacy_oid="$(printf '%s' "$legacy_record" | git -C "$positive_repo" hash-object -w --stdin)"
legacy_ref=refs/implementaudit/continuity-receipts/positive-n06/e1 # legacy spelling compatibility fixture
git -C "$positive_repo" update-ref "$legacy_ref" "$legacy_oid"
(cd "$positive_repo" && bash "$claim_helper" --verify-resume-receipt "$legacy_ref@$legacy_oid") >/dev/null \
  || fail "unchanged legacy continuity receipt no longer verifies"
(cd "$positive_repo" && bash "$claim_helper" --require-current-continuity positive-n06) >/dev/null \
  || fail "unchanged legacy continuity state no longer rehydrates"

# Ordinary bounded claims remain the no-registry cheap path.
cheap_rel="$(cd "$positive_repo" && IMPLEMENTAUDIT_BASE=.IMPLEMENTAUDIT/runs \
  bash "$claim_helper" 'small ordinary task' 2>/dev/null)"
[ -f "$positive_repo/$cheap_rel/.claimed" ] || fail "ordinary claim cheap path regressed"
[ ! -e "$positive_repo/$cheap_rel/.controller" ] || fail 'ordinary cheap path acquired controller ceremony'

printf 'continuity-contract.test: ok (surfaces + validator: legacy pass, honest-provenance, kind/status tokens, terminal-status evidence)\n'
