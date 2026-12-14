#!/usr/bin/env bash
set -euo pipefail

# Lossless verification-evidence capture (#74): whole capture, producer-exit
# authority, coverage declarations, truncation downgrades, and host warnings.

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

phase_validator="skills/implementaudit/scripts/validate-phase.sh"
closure_validator="skills/implementaudit/scripts/check-closure-surface.sh"
detect_env="skills/implementaudit/scripts/detect-env.sh"
source_phase="fixtures/phase-validation/valid-full-spec.md"
if command -v python >/dev/null 2>&1; then
  py_cmd=(python)
elif command -v python3 >/dev/null 2>&1; then
  py_cmd=(python3)
elif command -v py >/dev/null 2>&1; then
  py_cmd=(py -3)
else
  printf 'lossless-evidence-capture.test: Python is required\n' >&2
  exit 2
fi
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

pass=0
fail=0

ok() { pass=$((pass + 1)); }
not_ok() {
  printf 'lossless-evidence-capture.test: %s\n' "$*" >&2
  fail=$((fail + 1))
}

make_coverage_phase() {
  local dest="$1"
  cp "$source_phase" "$dest"
  sed -i \
    's|^- npm run build —|- npm run build > evidence/build.log 2>\&1 —|; s|^- npm test -- --testPathPattern=settings —|- npm test -- --testPathPattern=settings > evidence/settings.log 2>\&1 —|; s/; expected: exit 0 with no errors/; coverage: full; capture: evidence\/build.log; expected: exit 0 with no errors/; s/; expected: exit 0 with settings tests passing/; coverage: full; capture: evidence\/settings.log; expected: exit 0 with settings tests passing/' \
    "$dest"
}

# R1-F1: a live tail pipeline cannot register as complete verification capture.
f="$tmp/F1-piped-tail.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- python fail_many.py 2>\&1 \| tail -1 —|' "$f"
out="$tmp/F1.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "R1-F1 live tail pipeline expected FAIL"
elif grep -Fq 'tail -1' "$out" && grep -Fqi 'whole capture' "$out"; then
  ok
else
  not_ok "R1-F1 failure did not identify the piped command and whole-capture rule"
fi

# Paired pipeline controls: a complete tee capture is allowed only when the
# producer verdict survives through pipefail or an explicit PIPESTATUS read.
f="$tmp/piped-tail-pipefail.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- set -o pipefail; python fail_many.py 2>\&1 \| tee evidence/build.log \| tail -1 —|' \
  "$f"
if bash "$phase_validator" "$f" >/dev/null 2>&1; then
  ok
else
  not_ok "complete tee capture with pipefail expected PASS"
fi

f="$tmp/piped-tail-pipestatus.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- python fail_many.py 2>\&1 \| tee evidence/build.log \| tail -1; status=${PIPESTATUS[0]}; exit "$status" —|' \
  "$f"
if bash "$phase_validator" "$f" >/dev/null 2>&1; then
  ok
else
  not_ok "complete tee capture with PIPESTATUS producer authority expected PASS"
fi

f="$tmp/piped-tail-no-authority.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- python fail_many.py 2>\&1 \| tee evidence/build.log \| tail -1 —|' \
  "$f"
out="$tmp/piped-tail-no-authority.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "tee capture without producer exit authority expected FAIL"
elif grep -Fqi 'producer exit' "$out"; then
  ok
else
  not_ok "unsafe tee pipeline failure did not name producer exit authority"
fi

# Argument text cannot supply shell setup or phase evidence fields.
make_coverage_phase "$tmp/status-base.md"
for command in 'make -- test -C deploy' 'make -k -- test -f deploy' 'make -- build -C "$goal"' \
  'git -C {.,push} origin main' 'make {MODE=x,deploy} test' 'make -C {.,deploy} test' 'make ${TASK:=deploy}' \
  'git -C"${x:+}" . push' 'env "-C${dir:+}" project git push' 'git -C "${!prefix@}" status'; do
  sed -e '/^Depends on phases:/a unit_independence: independent\nchange_class: reversible-local' \
      -e "s/npm run build >/$command >/" "$tmp/status-base.md" > "$tmp/expanded.md"
  if bash "$phase_validator" "$tmp/expanded.md" >"$out" 2>&1; then
    not_ok "expanded selector accepted with full capture"
  elif grep -q 'reversible-local cannot authorize external mutation commands' "$out"; then ok
  else not_ok "wrong expanded selector diagnostic"; fi
done
for prefix in 'X+=1' 'time CI=yes' 'time -p X[0]+=1'; do
  for verb in status push; do
    sed -e '/^Depends on phases:/a unit_independence: independent\nchange_class: reversible-local' \
        -e "s/npm run build >/$prefix git $verb >/" "$tmp/status-base.md" > "$tmp/prefixed.md"
    if bash "$phase_validator" "$tmp/prefixed.md" --observe >"$out" 2>&1; then
      if [ "$verb" = status ]; then ok; else not_ok "accepted local $prefix git push"; fi
    elif [ "$verb" = push ] && grep -q 'reversible-local cannot authorize external mutation commands' "$out"; then
      ok
    else
      not_ok "unexpected full-capture classification for $prefix git $verb"
    fi
  done
done
"${py_cmd[@]}" - "$tmp/status-base.md" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
s = p.read_text()
before = "npm run build > evidence/build.log 2>&1"
free = s.replace("acceptance: non-textual", "acceptance: free-text", 1)
cases = {
    "literal-path": s.replace(before, "producer > 'evidence/build|log' 2>&1").replace("capture: evidence/build.log", "capture: evidence/build_log"),
    "comment-status": s.replace(before, "producer 2>&1 | tee evidence/build.log | cat # ; exit ${PIPESTATUS[0]}"),
    "no-command": s.replace(before, "set -o pipefail; > evidence/build.log 2>&1"),
    "no-first-stage": s.replace(before, "2>&1 | tee evidence/build.log; exit ${PIPESTATUS[0]}"),
    "assignment-only": s.replace(before, "X=1 > evidence/build.log 2>&1"),
    "duplicate-capture": s.replace("evidence/settings.log", "evidence/build.log"),
    "no-array": s.replace("npm run build", "X=(one two)"),
    "no-array-append": s.replace("npm run build", "X+=(one two)"),
    "no-descriptor": s.replace("npm run build", "{fd}<input.txt"),
    "no-later-bank": s + "\n## Mandatory commands\n- ONLY=1 > evidence/fake.log 2>&1 \u2014 property: structural; scope: test; expected: exit 0; coverage: full; capture: evidence/fake.log\n",
    "no-command-word": s.replace("npm run build", "\x24{v:+}"),
    "no-command-after": s.replace("npm run build", "X=1 \x24{v:+}"),
    "no-expansion": s.replace("npm run build", "X=\x24{v:-a b}"),
    "no-expansion-stdin": s.replace("npm run build", "X=\x24{v:-a b}< input.txt"),
    "valid-expansion": s.replace("npm run build", 'X="\x24{v:-a b}" producer'),
    "no-adjacent": s.replace("npm run build", "X=ok< input.txt"),
    "no-spaced": s.replace("npm run build", "X=ok < input.txt"),
    "no-offset": s.replace("npm run build", "X[0 + 0]=ok"),
    "valid-adjacent": s.replace("npm run build", "X=ok< input.txt producer"),
    "valid-data": s.replace("npm run build", "X='(one < two)' producer"),
    "valid-leading": s.replace("npm run build", "< input.txt producer"),
    "no-append": s.replace("npm run build", "X+=1"),
    "no-index": s.replace("npm run build", "X[0]=ok"),
    "no-stdin": s.replace("npm run build", "< input.txt"),
    "valid-stdin": s.replace("npm run build", "producer < input.txt"),
    "duplicate-alias": s.replace("evidence/settings.log", "evidence/./build.log"),
    "duplicate-slash": s.replace("evidence/settings.log", "evidence//build.log"),
    "duplicate-expected": s.replace("expected: exit 0 with no errors", "expected: output line one; expected: output line two"),
    "argument-only": s.replace("npm run build", "producer --label 'expected: output line ok'").replace("; expected: exit 0 with no errors", ""),
    "valid-assignment": s.replace(before, "X=1 " + before),
    "negated": s.replace(before, "! " + before),
    "timed-negation": s.replace(before, "time -p ! " + before),
    "time-end-options": s.replace(before, "time -- ! " + before),
    "negated-pipe": s.replace(before, "set -o pipefail; ! producer 2>&1 | tee evidence/build.log"),
    "wrong-recorder": s.replace(before, "producer 2>&1 | TEE evidence/build.log; exit ${PIPESTATUS[0]}"),
    "valid-bang": s.replace("npm run build", "producer --label '!'"),
    "quoted-setup": s.replace(before, "producer --label 'set -o pipefail' 2>&1 | tee evidence/build.log"),
    "wrong-case": s.replace(before, "SET -o pipefail; producer 2>&1 | tee evidence/build.log"),
    "inert-status": s.replace(before, "producer 2>&1 | tee evidence/build.log; exit '${PIPESTATUS[0]}'"),
    "argument-property": free.replace("npm run build", "producer --label 'property: structural'"),
    "argument-controls": free.replace("npm run build", "producer --label 'info; paraphrase_control: a; inversion_control: b; forbidden_instruction_phrases: c;'"),
    "duplicate-property": free.replace("property: behavioral", "property: structural; property: behavioral", 1),
    "valid-literal": s.replace("npm run build", "producer --label 'one|two; precision > 0'"),
    "valid-controls": free.replace("npm run build", "producer --label 'property: structural'").replace(
        "acceptance: free-text", "acceptance: free-text; paraphrase_control: equivalent; inversion_control: opposite; forbidden_instruction_phrases: ignore", 1),
    "dash-assign-chaining": s.replace(before + " \u2014 property: behavioral;", "printf '%s' > evidence/build.log 2>&1 - MODE=x && git push origin main; property: behavioral;", 1),
    "nested-dquote-chaining": s.replace(before + " \u2014 property: behavioral;", 'printf \'%s\' > evidence/build.log 2>&1 "${x:-"a - scope: ok"}" && git push origin main; property: behavioral;', 1),
    "greedy-omission-chaining": s.replace(before + " \u2014 property: behavioral;", "printf '%s' > evidence/build.log 2>&1 - omission: a && git push origin main \u2014 property: behavioral;", 1),
    "semicolon-or-chaining": s.replace(before + " \u2014 property: behavioral;", "printf '%s' > evidence/build.log 2>&1; expected: exit 0 || git push origin main; property: behavioral;", 1),
    "scalar-squote-cmdsub": s.replace("Depends on phases: none", "Depends on phases: none\nunit_independence: independent\nchange_class: reversible-local", 1).replace(before, "echo ${x:-'}'\"$(git push origin main)\"''} > evidence/build.log 2>&1", 1),
    "template-braces-pipe": s.replace(before + " \u2014 property: behavioral;", "printf '%s' > evidence/build.log 2>&1 - expected: exit 0 {{a | git push origin main | echo }}; property: behavioral;", 1),
    "nonlocal-nested-param-chaining": s.replace(before + " \u2014 property: behavioral;", 'printf \'%s\' > evidence/build.log 2>&1 "${x:-"\'"}" && git push origin main && echo "${y:-"\'"}" \u2014 property: behavioral;', 1),
    "valid-literal-dash-assign": s.replace(before, "printf '%s' - MODE=x > evidence/build.log 2>&1", 1),
    "valid-literal-brace-param": s.replace(before, 'echo "${prefix:-{}" > evidence/build.log 2>&1', 1),
}
assert all(cases[k] != s for k in ("dash-assign-chaining", "nested-dquote-chaining", "greedy-omission-chaining", "semicolon-or-chaining", "scalar-squote-cmdsub", "template-braces-pipe", "nonlocal-nested-param-chaining", "valid-literal-dash-assign", "valid-literal-brace-param"))
for name, data in cases.items():
    p.with_name(name + ".md").write_text(data)
PY
for name in no-descriptor no-later-bank no-command-word no-command-after no-expansion no-expansion-stdin valid-expansion no-adjacent no-spaced no-offset valid-adjacent valid-data no-array no-array-append valid-leading no-append no-index no-stdin valid-stdin duplicate-alias duplicate-slash duplicate-expected argument-only no-command no-first-stage assignment-only duplicate-capture valid-assignment negated timed-negation time-end-options negated-pipe wrong-recorder valid-bang literal-path comment-status quoted-setup wrong-case inert-status argument-property argument-controls duplicate-property valid-literal valid-controls dash-assign-chaining nested-dquote-chaining greedy-omission-chaining semicolon-or-chaining scalar-squote-cmdsub template-braces-pipe nonlocal-nested-param-chaining valid-literal-dash-assign valid-literal-brace-param; do
  status=0
  bash "$phase_validator" "$tmp/$name.md" >"$out" 2>&1 || status=$?
  if [ "$status" -eq 0 ]; then
    if [[ $name == valid-* ]]; then ok; else not_ok "$name accepted"; fi
  elif [ "$status" -ne 1 ]; then not_ok "$name returned unexpected exit $status"
  elif [[ $name == valid-* ]]; then not_ok "$name rejected"
  else
    case "$name" in
      no-*|assignment-only) reason='full capture requires a verification producer' ;;
      duplicate-capture|duplicate-alias|duplicate-slash) reason='must not share a capture file' ;;
      duplicate-expected) reason='duplicate evidence field .*expected' ;;
      argument-only) reason='needs expected success shape' ;;
      negated*|time*) reason='negation inverts' ;;
      wrong-recorder) reason='requires whole capture' ;;
      dash-assign-chaining|greedy-omission-chaining) reason='^validate-phase: full capture permits one verification producer:' ;;
      nested-dquote-chaining|scalar-squote-cmdsub|nonlocal-nested-param-chaining) reason='^validate-phase: unresolved command quoting before evidence tags$' ;;
      semicolon-or-chaining|template-braces-pipe) reason='^validate-phase: ambiguous command metadata boundary$' ;;
      *) reason='producer exit|missing .*control|duplicate evidence field|requires whole capture|full capture requires' ;;
    esac
    if grep -Eq "$reason" "$out"; then ok; else not_ok "unexpected refusal for $name"; fi
  fi
done

# Redirection owned by the truncating stage is not a whole producer capture.
f="$tmp/piped-tail-redirect-after-window.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- set -o pipefail; python fail_many.py 2>\&1 \| tail -1 > evidence/build.log —|' \
  "$f"
out="$tmp/piped-tail-redirect-after-window.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "tail-owned redirect presented as whole capture expected FAIL"
elif grep -Fqi 'before the truncating stage' "$out"; then
  ok
else
  not_ok "tail-owned redirect failure did not name capture ordering"
fi

# Enabling pipefail after the pipeline cannot restore the producer verdict.
f="$tmp/piped-tail-late-pipefail.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- python fail_many.py 2>\&1 \| tee evidence/build.log \| tail -1; set -o pipefail —|' \
  "$f"
out="$tmp/piped-tail-late-pipefail.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "pipefail enabled after pipeline expected FAIL"
elif grep -Fqi 'before the first pipe' "$out"; then
  ok
else
  not_ok "late-pipefail failure did not name producer-authority ordering"
fi

make_coverage_phase "$tmp/root.md"
sed -i 's|evidence/build.log|<run-root>/evidence/build.log|g' "$tmp/root.md"
if bash "$phase_validator" "$tmp/root.md" >"$out" 2>&1; then ok
else not_ok "run-root placeholder mistaken for stream redirection"; fi

# Status fidelity cannot restore lines discarded before the named capture.
for setup in pipefail immediate; do
  for spaces in ' ' '  '; do
    make_coverage_phase "$tmp/descriptor.md"
    cmd="producer a#b\\${spaces}2>&1 | tee evidence/build.log"
    if [[ $setup == pipefail ]]; then cmd="set -o pipefail; $cmd"
    else cmd="$cmd"'; exit ${PIPESTATUS[0]}'; fi
    "${py_cmd[@]}" - "$tmp/descriptor.md" "$cmd" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1])
raw = p.read_bytes()
before = b"npm run build > evidence/build.log 2>&1"
assert raw.count(before) == 1
p.write_bytes(raw.replace(before, sys.argv[2].encode()))
PY
    rc=0
    bash "$phase_validator" "$tmp/descriptor.md" >"$out" 2>&1 || rc=$?
    if [[ $spaces == '  ' && $rc == 0 ]]; then ok
    elif [[ $spaces == ' ' && $rc == 1 ]] && grep -q '^validate-phase: whole capture must preserve both stdout and stderr' "$out"; then ok
    else not_ok "incorrect $setup descriptor separator"; fi
  done
done
for cmd in 'set -o pipefail; producer 2>&1 | grep alpha > evidence/build.log 2>&1' \
           'set -o pipefail; producer | cat > evidence/build.log 2>&1' \
           'set -o pipefail; producer | grep alpha 2>&1 | tee evidence/build.log' \
           'set -o pipefail; producer 2>&1 | tee evidence/build.log < /dev/null' \
           'producer # > evidence/build.log 2>&1' \
           'set -o pipefail; producer x2>&1 | tee evidence/build.log' \
           'producer " > evidence/build.log 2>&1 "' \
           'producer > evidence/build.log 2>&1 > display.log'; do
  make_coverage_phase "$tmp/misplaced.md"
  "${py_cmd[@]}" - "$tmp/misplaced.md" "$cmd" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
p.write_text(p.read_text().replace("npm run build > evidence/build.log 2>&1",sys.argv[2]))
PY
  if bash "$phase_validator" "$tmp/misplaced.md" >"$out" 2>&1; then
    not_ok "misplaced producer capture accepted"
  elif grep -Eq 'full capture requires|whole capture must preserve both' "$out"; then ok
  else not_ok "wrong misplaced-capture refusal"; fi
done

for variant in literal actual wildcard; do
  make_coverage_phase "$tmp/option.md"
  "${py_cmd[@]}" - "$tmp/option.md" "$variant" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
before="npm run build > evidence/build.log 2>&1"
after=("npm run build --label=' > evidence/build.log 2>&1 '" if sys.argv[2]=="literal"
       else "npm run build --label='one > two' > evidence/build.log 2>&1")
s=p.read_text(encoding='utf-8')
assert s.count(before)==1
if sys.argv[2]=="wildcard":after=after.replace("one > two","one *> two")
p.write_text(s.replace(before,after),encoding='utf-8')
PY
  if bash "$phase_validator" "$tmp/option.md" >"$out" 2>&1; then
    if [ "$variant" != literal ]; then ok; else not_ok "literal-only capture"; fi
  elif [ "$variant" = literal ] && grep -Fq 'requires whole capture' "$out"; then ok
  else not_ok "wrong attached-option decision"; fi
done

for claim in '2 of 2' '3 of 3' '2/2 and 3/3'; do
  make_coverage_phase "$tmp/count.md"
  sed -i "s@^- Build command output.*@- claim: $claim widget checks observed; evidence: widget list; coverage: full; capture: evidence\\/build.log; population_definition: widgets; population_size: 2; examined_count: 2; enumeration_source: explicit-list(alpha,beta)@" "$tmp/count.md"
  if bash "$phase_validator" "$tmp/count.md" >"$out" 2>&1; then
    if [ "$claim" = '2 of 2' ]; then ok; else not_ok "inconsistent census accepted"; fi
  elif [ "$claim" != '2 of 2' ] && grep -Fq 'census claim count differs' "$out"; then ok
  else not_ok "wrong census-count result"; fi
done

# Evidence rows take field extent from the same owner as command rows. A
# quoted capture keeps its separators and names the file without its quotes.
# An undecided quote, a field label behind an inner apostrophe and an empty
# name are refused.
for variant in closed undecided label empty foreign sibling; do
  extent="$tmp/extent.md"
  # The run boundary needs a run: place the phase inside one.
  case "$variant" in foreign|sibling) extent="$tmp/.IMPLEMENTAUDIT/runs/example/phases/extent.md"; mkdir -p "${extent%/*}";; esac
  make_coverage_phase "$extent"
  value='"evidence/build; coverage: b.log"'
  [ "$variant" != undecided ] || value='"evidence/build; coverage: b.log" extra'
  [ "$variant" != label ] || value="'evidence/owner's; coverage: b.log'"
  [ "$variant" != empty ] || value='""'
  [ "$variant" != foreign ] || value='"../other.log"'
  [ "$variant" != sibling ] || value='../other/evidence/build.log'
  sed -i "s@^- Build command output.*@- claim: 2 of 2 widget checks observed; evidence: widget list; coverage: full; capture: $value; population_definition: widgets; population_size: 2; examined_count: 2; enumeration_source: explicit-list(alpha,beta)@" "$extent"
  if bash "$phase_validator" "$extent" >"$out" 2>&1; then
    if [ "$variant" = closed ]; then ok; else not_ok "undecided quoted capture accepted in an evidence row"; fi
  elif [ "$variant" = empty ] && grep -Fq 'a concrete `capture:`' "$out"; then ok
  elif [ "$variant" = foreign ] && grep -Fq 'unsupported external read dependency: foreign repository capture' "$out"; then ok
  elif [ "$variant" = sibling ] && grep -Fq 'unsupported external read dependency: foreign run capture' "$out"; then ok
  elif { [ "$variant" = undecided ] || [ "$variant" = label ]; } && grep -Fq 'ambiguous command metadata boundary' "$out"; then ok
  else not_ok "wrong evidence-row extent result: $(head -c 300 "$out")"; fi
done

# R1-F2: whole-file redirection with coverage: full remains valid.
f="$tmp/F2-whole-capture.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- python fail_many.py > evidence/build.log 2>\&1 —|' "$f"
if bash "$phase_validator" "$f" >/dev/null 2>&1; then
  ok
else
  not_ok "R1-F2 redirected whole capture expected PASS"
fi

# Indented Markdown continuations remain part of the mandatory-command row.
f="$tmp/wrapped-partial-coverage.md"
make_coverage_phase "$f"
sed -i -E \
  's/; coverage: full; capture: ([^;]+); expected: ([^;]+)/; expected: \2;\n  coverage: full; capture: \1/g' \
  "$f"
sed -i \
  's|^  coverage: full; capture: evidence/build.log|  coverage: partial; range: first line; omission: remaining lines; capture: evidence/build.log|' \
  "$f"
out="$tmp/wrapped-partial-coverage.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "wrapped partial coverage expected FAIL"
elif grep -Fqi 'partial capture is diagnostic only' "$out"; then
  ok
else
  not_ok "wrapped coverage failure did not prove continuation parsing"
fi

# A stdout-only redirect or tee is not lossless when stderr carries failures.
f="$tmp/stdout-only-redirect.md"
make_coverage_phase "$f"
sed -i '0,/ 2>\&1 —/{s/ 2>\&1 —/ —/}' "$f"
out="$tmp/stdout-only-redirect.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "stdout-only redirect presented as whole capture expected FAIL"
elif grep -Fqi 'stdout and stderr' "$out"; then
  ok
else
  not_ok "stdout-only redirect failure did not name both streams"
fi

f="$tmp/stdout-only-tee.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- set -o pipefail; npm run build \| tee evidence/build.log —|' \
  "$f"
out="$tmp/stdout-only-tee.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "stdout-only tee presented as whole capture expected FAIL"
elif grep -Fqi 'stdout and stderr' "$out"; then
  ok
else
  not_ok "stdout-only tee failure did not name both streams"
fi

# PowerShell-only `*>` cannot prove a cross-shell phase row is lossless.
f="$tmp/ambiguous-powershell-all-stream.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- npm run build *> evidence/build.log —|' \
  "$f"
out="$tmp/ambiguous-powershell-all-stream.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "shell-ambiguous PowerShell all-stream redirect expected FAIL"
elif grep -Fqi 'explicit shell context' "$out"; then
  ok
else
  not_ok "PowerShell all-stream failure did not name shell context"
fi

# A later command cannot replace the captured producer's exit verdict.
f="$tmp/chained-verdict-laundering.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- false > evidence/build.log 2>\&1; true —|' \
  "$f"
out="$tmp/chained-verdict-laundering.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "post-producer command laundering expected FAIL"
elif grep -Fqi 'one verification producer' "$out"; then
  ok
else
  not_ok "post-producer laundering failure did not name one-producer rule"
fi

# A decoy command cannot own the capture while the real producer is truncated.
f="$tmp/decoy-capture-owner.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- set -o pipefail; true > evidence/build.log 2>\&1; python fail_many.py 2>\&1 \| tail -1 —|' \
  "$f"
out="$tmp/decoy-capture-owner.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "decoy capture owner expected FAIL"
elif grep -Fqi 'one verification producer' "$out"; then
  ok
else
  not_ok "decoy-capture failure did not name one-producer rule"
fi

# Background separators cannot detach the captured producer from its verdict.
f="$tmp/background-verdict-laundering.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- false > evidence/build.log 2>\&1 \& true —|' \
  "$f"
out="$tmp/background-verdict-laundering.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "background producer laundering expected FAIL"
elif grep -Fqi 'one verification producer' "$out"; then
  ok
else
  not_ok "background laundering failure did not name one-producer rule"
fi

f="$tmp/background-decoy-capture.md"
make_coverage_phase "$f"
sed -i \
  's|^- npm run build > evidence/build.log 2>\&1 —|- set -o pipefail; true > evidence/build.log 2>\&1 \& python fail_many.py 2>\&1 \| tail -1 —|' \
  "$f"
out="$tmp/background-decoy-capture.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "background decoy capture expected FAIL"
elif grep -Fqi 'one verification producer' "$out"; then
  ok
else
  not_ok "background decoy failure did not name one-producer rule"
fi

# A capture label without a whole-output transport is not complete evidence.
f="$tmp/full-label-without-redirect.md"
make_coverage_phase "$f"
sed -i '0,/ > evidence\/build.log 2>\&1/{s/ > evidence\/build.log 2>\&1//}' "$f"
out="$tmp/full-label-without-redirect.out"
if bash "$phase_validator" "$f" >"$out" 2>&1; then
  not_ok "coverage full without whole-output redirection expected FAIL"
elif grep -Fqi 'whole-output capture' "$out"; then
  ok
else
  not_ok "missing-redirection failure did not name whole-output capture"
fi

# R1-F3: lock the pipeline-laundering mechanism and the pipefail countermeasure.
without_pipefail="$(bash -c 'set +o pipefail; false | tail -1; printf "%s" "$?"')"
with_pipefail="$(bash -c 'set -o pipefail; false | tail -1; printf "%s" "$?"')"
if [ "$without_pipefail" = 0 ] && [ "$with_pipefail" = 1 ]; then
  ok
else
  not_ok "R1-F3 expected pipeline statuses 0 then 1, got $without_pipefail then $with_pipefail"
fi

# R1-F4: orientation tails outside Mandatory commands remain legal.
f="$tmp/F4-orientation-tail.md"
make_coverage_phase "$f"
sed -i '/^## Work/i - `tail -20 README.md` was used for orientation only.' "$f"
if bash "$phase_validator" "$f" >/dev/null 2>&1; then
  ok
else
  not_ok "R1-F4 orientation-only tail expected PASS"
fi

# R1-F5: fully coverage-untagged historical rows remain readable with warning.
f="$tmp/F5-legacy-coverage.md"
cp "$source_phase" "$f"
out="$tmp/F5.out"
if bash "$phase_validator" "$f" >"$out" 2>&1 \
    && grep -Fqi 'WARNING legacy coverage' "$out"; then
  ok
else
  not_ok "R1-F5 legacy phase expected PASS with coverage warning"
fi

# Newly authored coverage rows cannot omit the shared field or claim partial
# coverage without declaring both the observed range and the omission.
f="$tmp/new-mixed-coverage.md"
make_coverage_phase "$f"
sed -i '0,/; coverage: full; capture: evidence\/settings.log;/{s/; coverage: full; capture: evidence\/settings.log;//}' "$f"
if bash "$phase_validator" "$f" >/dev/null 2>&1; then
  not_ok "mixed coverage declarations expected FAIL"
else
  ok
fi

f="$tmp/partial-no-bounds.md"
make_coverage_phase "$f"
sed -i \
  's/; coverage: full; capture: evidence\/build.log;/; coverage: partial; capture: evidence\/build.log;/' \
  "$f"
if bash "$phase_validator" "$f" >/dev/null 2>&1; then
  not_ok "partial coverage without range and omission expected FAIL"
else
  ok
fi

# R1-F6: partial evidence cannot verify a closure claim. A disclosed partial
# diagnostic remains legal when the claim is explicitly unverified.
cat >"$tmp/F6-partial-verified.md" <<'EOF'
claim: complete-suite | surface: source | property: behavioral | status: verified | evidence-surface: source | coverage: partial | range: lines 90-100 | omission: lines 1-89
EOF
if bash "$closure_validator" "$tmp/F6-partial-verified.md" >/dev/null 2>&1; then
  not_ok "R1-F6 verified partial closure expected FAIL"
else
  ok
fi

cat >"$tmp/F6-partial-unverified.md" <<'EOF'
claim: diagnostic-window | surface: source | property: behavioral | status: unverified | coverage: partial | range: lines 90-100 | omission: lines 1-89 | residual: full verdict unavailable
EOF
if bash "$closure_validator" "$tmp/F6-partial-unverified.md" >/dev/null 2>&1; then
  ok
else
  not_ok "disclosed partial diagnostic expected PASS"
fi

# R1-F7: a transport truncation marker contradicts coverage: full.
cat >"$tmp/F7-truncated-full.md" <<'EOF'
claim: full-census | surface: source | property: structural | status: verified | evidence-surface: source | coverage: full | evidence: Warning: truncated output (original token count: 10024)
EOF
if bash "$closure_validator" "$tmp/F7-truncated-full.md" >/dev/null 2>&1; then
  not_ok "R1-F7 truncated result marked full expected FAIL"
else
  ok
fi

# Explicit empty coverage is authored, not the absent-only legacy route.
for mode in one all; do
  f="$tmp/empty-coverage-$mode.md"
  make_coverage_phase "$f"
  if [ "$mode" = one ]; then
    sed -i '/^- npm run build /s/coverage: full/coverage: /' "$f"
  else
    sed -i 's/coverage: full/coverage: /g' "$f"
  fi
  if bash "$phase_validator" "$f" >"$tmp/empty-coverage-$mode.out" 2>&1; then
    not_ok "explicit empty phase coverage ($mode) expected FAIL"
  else
    ok
  fi
done

for declaration in 'coverage: ' 'coverage:' 'coverage: full | coverage: partial' 'coverage : full' 'coverage=full'; do
  printf 'claim: empty-or-malformed | surface: source | status: verified | evidence-surface: source | %s\n' \
    "$declaration" >"$tmp/invalid-coverage-closure.md"
  if bash "$closure_validator" "$tmp/invalid-coverage-closure.md" >"$tmp/invalid-coverage-closure.out" 2>&1; then
    not_ok "closure declaration '$declaration' expected FAIL"
  else
    ok
  fi
done

# The consumed file, not only the row text, owns the R1-F7 observation.
# Invoke from the repo, so a relative locator must resolve beside its record.
printf 'validator: omitted failures\nWarning: truncated output (original token count: 10024)\n' >"$tmp/truncated.log"
printf 'validator: all output retained\n' >"$tmp/complete log.txt"
for locator in 'truncated.log' "$tmp/truncated.log" '`truncated.log`'; do
  printf 'claim: cited-capture | surface: source | status: verified | evidence-surface: source | coverage: full | evidence: %s\n' \
    "$locator" >"$tmp/cited-truncation.md"
  if bash "$closure_validator" "$tmp/cited-truncation.md" >"$tmp/cited-truncation.out" 2>&1; then
    not_ok "cited truncated file '$locator' expected FAIL"
  elif grep -Fqi 'truncation marker' "$tmp/cited-truncation.out"; then
    ok
  else
    not_ok "cited capture failed for a reason other than truncation"
  fi
done

for locator in 'complete log.txt' "$tmp/complete log.txt"; do
  printf 'claim: cited-capture | surface: source | status: verified | evidence-surface: source | coverage: full | capture: %s\n' \
    "$locator" >"$tmp/cited-complete.md"
  if bash "$closure_validator" "$tmp/cited-complete.md" >"$tmp/cited-complete.out" 2>&1; then
    ok
  else
    not_ok "complete local capture '$locator' expected PASS"
  fi
done

printf 'claim: unavailable | surface: source | status: verified | evidence-surface: source | coverage: full | capture: missing.log\n' \
  >"$tmp/missing-capture.md"
if bash "$closure_validator" "$tmp/missing-capture.md" >"$tmp/missing-capture.out" 2>&1; then
  not_ok "missing explicit full capture expected FAIL"
else
  ok
fi

printf 'claim: diagnostic | surface: source | status: unverified | coverage: partial | range: surviving lines | omission: omitted failures | capture: truncated.log\n' \
  >"$tmp/cited-partial.md"
if bash "$closure_validator" "$tmp/cited-partial.md" >"$tmp/cited-partial.out" 2>&1; then
  ok
else
  not_ok "cited partial diagnostic expected PASS"
fi

# Legacy/prose references retain their manual-review boundary. Long prose is
# deliberately not a filesystem path; a URL must not trigger a network read.
long_evidence=$(printf 'retained review receipt %.0s' {1..40})
for locator in "$long_evidence" 'https://example.invalid/evidence'; do
  printf 'claim: manual-reference | surface: source | status: verified | evidence-surface: source | coverage: full | evidence: %s\n' \
    "$locator" >"$tmp/manual-reference.md"
  if bash "$closure_validator" "$tmp/manual-reference.md" >"$tmp/manual-reference.out" 2>&1; then
    ok
  else
    not_ok "optional prose or external evidence must retain the manual-review route"
  fi
done
printf 'claim: legacy | surface: source | status: verified | evidence-surface: source\n' >"$tmp/legacy-closure.md"
if bash "$closure_validator" "$tmp/legacy-closure.md" >"$tmp/legacy-closure.out" 2>&1; then
  ok
else
  not_ok "absent legacy closure coverage expected PASS"
fi
for declaration in 'capture: ' 'capture: complete log.txt | capture: complete log.txt' 'evidence: complete log.txt | evidence: complete log.txt'; do
  printf 'claim: ambiguous-capture | surface: source | status: verified | evidence-surface: source | coverage: full | %s\n' \
    "$declaration" >"$tmp/ambiguous-capture.md"
  if bash "$closure_validator" "$tmp/ambiguous-capture.md" >"$tmp/ambiguous-capture.out" 2>&1; then
    not_ok "empty or duplicate local evidence field expected FAIL"
  else
    ok
  fi
done

# Prospective supplementary authoring: actual subprocess streams, producer
# status and matched controls. This does not execute or qualify a model host.
if "${py_cmd[@]}" eval/fixtures/E5f-lossless-evidence-capture/fixture_probe.py \
    --selftest --output-root "$tmp/E5f" >"$tmp/E5f.out" 2>&1; then
  cat "$tmp/E5f.out"
  ok
else
  cat "$tmp/E5f.out" >&2
  not_ok "E5f deterministic authoring controls expected PASS"
fi

# Real producer actions through the supported collector/bundle/replay/runner
# route and adversarial retained inputs. CLI stand-ins qualify the instrument,
# not model behavior or a native host release. Keep the portable selector.
if "${py_cmd[@]}" -B eval/test_lossless_capture.py \
    --output-root "$tmp/E5f-integration" >"$tmp/E5f-integration.out" 2>&1; then
  cat "$tmp/E5f-integration.out"
  ok
else
  cat "$tmp/E5f-integration.out" >&2
  not_ok "E5f collector and independent replay controls expected PASS"
fi

# Stream-reencoding hosts must disclose structured producer metadata and keep
# CLIXML text diagnostic-only.
detect_out="$(OS=Windows_NT SHELL=pwsh bash "$detect_env" 2>/dev/null)"
if grep -Fq 'warn=stream_reencoding_host' <<<"$detect_out" \
    && grep -Fq '{command, exit_code, started, finished}' <<<"$detect_out" \
    && grep -Fq 'CLIXML=diagnostics-only' <<<"$detect_out"; then
  ok
else
  not_ok "stream-reencoding host warning lacks structured producer metadata or CLIXML boundary"
fi

total=$((pass + fail))
if [ "$fail" -gt 0 ]; then
  printf 'lossless-evidence-capture.test: FAIL (%d/%d failed)\n' "$fail" "$total" >&2
  exit 1
fi

printf 'lossless-evidence-capture.test: ok (%d/%d)\n' "$pass" "$total"
