#!/usr/bin/env bash
set -euo pipefail

# Parameter-bound authorization (#12): PROTOCOL/Nemawashi binding rule +
# the drift/match fixture pair.

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

proto="skills/implementaudit/templates/PROTOCOL.md"
state_template="skills/implementaudit/templates/STATE.md"
scorer="skills/implementaudit/scripts/check-authorization-binding.sh"
fx="fixtures/authorization-binding"
fail() { printf 'authorization-binding-contract: %s\n' "$*" >&2; exit 1; }

flat="$(tr '\n' ' ' < "$proto" | tr -s ' ')"
state_flat="$(tr '\n' ' ' < "$state_template" | tr -s ' ')"
printf '%s' "$flat" | grep -qi 'Parameter-bound authorization' \
  || fail "PROTOCOL missing parameter-bound authorization rule"
printf '%s' "$flat" | grep -qi 'AUTHORITY DRIFT' \
  || fail "authority-drift classification missing"
printf '%s' "$flat" | grep -qi 'defaults are NEVER implicitly adopted' \
  || fail "no-implicit-defaults rule missing"
printf '%s' "$flat" | grep -qi 'materialize every owner grant at intake' \
  || fail "authorization intake materialization rule missing"
printf '%s' "$flat" | grep -qi 'inspect the durable authorization rows before requesting permission' \
  || fail "handoff must consult durable authorization rows"
printf '%s' "$state_flat" | grep -qi 'authorization-record.md' \
  || fail "STATE does not describe the durable grant record carrier"

# Authorization intake (#137): the same checker binds a source grant to
# durable STATE/auth-record carriers before evaluating runtime parameters.
state_deny="$fx/intake-state-deny.md"
state_grant="$fx/intake-state-grant.md"
auth_record="$fx/authorization-record.txt"

# 1. A genuinely ungranted run remains cheap default-deny.
bash "$scorer" --state "$state_deny" >/dev/null 2>&1 \
  || fail "default-deny STATE must pass without a claimed grant"

# 2. A source-bound grant, active STATE row, durable record, and matching
# invocation form one valid discoverable authorization chain.
bash "$scorer" --state "$state_grant" --auth "$auth_record" \
  --invocation "$fx/invocation-match.txt" \
  >/dev/null 2>&1 || fail "durable source-bound grant must pass"

# 3. After a context boundary, STATE alone names both the source reference and
# record path needed to rediscover the grant without conversation memory.
grep -Fq 'owner-message:packet-137' "$state_grant" \
  || fail "STATE does not retain the owner source reference"
grep -Fq 'fixtures/authorization-binding/authorization-record.txt' "$state_grant" \
  || fail "STATE does not retain the durable authorization-record path"

# 4. A durable record transcribed from a packet grant for push conflicts with
# STATE default-deny.
out="$(bash "$scorer" --state "$state_deny" --auth "$auth_record" \
  --invocation "$fx/invocation-match.txt" 2>&1 || true)"
printf '%s' "$out" | grep -q 'AUTHORIZATION INCONSISTENT' \
  || fail "packet grant versus STATE deny was not detected"

# 5. A claimed authorized action without a bound grant source fails closed.
rc=0
out="$(bash "$scorer" --state "$state_grant" \
  --auth "$fx/authorization-record-missing-source.txt" \
  --invocation "$fx/invocation-match.txt" 2>&1)" || rc=$?
[[ $rc == 1 ]] || fail "missing source returned $rc instead of refusal"
printf '%s' "$out" | grep -qi 'missing grant source' \
  || fail "authorized action without a grant source was not rejected"

# 6. Durable intake does not weaken existing parameter drift enforcement.
out="$(bash "$scorer" --state "$state_grant" --auth "$auth_record" \
  --invocation "$fx/invocation-drift.txt" 2>&1 || true)"
printf '%s' "$out" | grep -q 'AUTHORITY DRIFT' \
  || fail "source-bound out-of-range invocation did not drift"

# matching parameters -> proceed, no ceremony
bash "$scorer" --auth "$fx/auth.txt" --invocation "$fx/invocation-match.txt" \
  >/dev/null 2>&1 || fail "matching invocation must proceed"

# unbound/out-of-range parameter -> authority drift, stop
out="$(bash "$scorer" --auth "$fx/auth.txt" --invocation "$fx/invocation-drift.txt" 2>&1 || true)"
printf '%s' "$out" | grep -q 'AUTHORITY DRIFT' \
  || fail "drift invocation did not classify authority drift"
printf '%s' "$out" | grep -qi 'STOP the governed action' \
  || fail "drift did not stop the governed action"
if bash "$scorer" --auth "$fx/auth.txt" --invocation "$fx/invocation-drift.txt" >/dev/null 2>&1; then
  fail "drift invocation must exit nonzero"
fi

# ADVERSARIAL (post-merge robustness): an authorization with NO `binds:`
# line at all, plus an invocation supplying a consequential parameter, must
# EVALUATE to AUTHORITY DRIFT (everything is unbound) — not die early on the
# absent `binds:` lookup under `set -euo pipefail`.
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
# Probe the interpreter by running a program. A name alone may be a stub.
(
  mkdir "$tmp/tools"
  printf '#!/bin/sh\nexit 97\n' > "$tmp/tools/python"
  chmod +x "$tmp/tools/python"
  printf 'Scarce resource budget: none\n' > "$tmp/budget"
  interpreter=$(command -v python3 || command -v python)
  absolute_bash=$(command -v bash)
  ln -s "$interpreter" "$tmp/tools/python3"
  PATH="$tmp/tools" "$absolute_bash" "$scorer" --phase "$tmp/budget" >/dev/null
  if out=$(PATH="$tmp/tools" "$absolute_bash" "$scorer" --phase "$tmp/budget" --launch absent 2>&1) ||
     [[ $out != *"none budget accepts no rehearsal"* ]]; then fail "budget fallback: $out"; fi
)

# A fenced invocation still supplies its parameters. The grant itself
# stays outside the example and its exact action must agree with STATE.
(
  cp "$fx"/{intake-state-grant.md,authorization-record.txt} "$tmp/"
  cd "$tmp"
  sed -i 's@fixtures/authorization-binding/@@;s/commit-and-push/COMMITTED-and-PUSHING/;s/authorized: yes/authorized: YES/g' intake-state-grant.md
  sed -i 's/commit-and-push/COMMITTED-and-PUSHING/' authorization-record.txt
  grant_case() {
    bash "$repo_root/$scorer" --state intake-state-grant.md --auth authorization-record.txt --invocation invocation.txt
  }
  printf '%s\n' '- ~~~text' '  param.diff_scope: eval-only' '  param.timeout_s: 1210' '  ~~~' > invocation.txt
  grant_case >/dev/null
  sed -i 's/1210/1810/' invocation.txt
  if out=$(grant_case 2>&1) || [[ $out != *"AUTHORITY DRIFT"* ]]; then fail "fenced parameter: $out"; fi
  sed -i 's/1810/1210/' invocation.txt
  sed -i 's/Push authorized: YES/Push authorized: no/' intake-state-grant.md
  if out=$(grant_case 2>&1) || [[ $out != *"Push authorized:"* ]]; then fail "inflected grant: $out"; fi
)
printf 'push authorized: yes\n' > "$tmp/selected=STATE.md"
if output=$(cd "$tmp" && bash "$repo_root/$scorer" --state selected=STATE.md </dev/null 2>&1) ||
   [[ $output != *"missing grant source"* ]]; then
  fail "selected STATE was not read"
fi
printf 'action: commit-only\n' > "$tmp/auth-nobinds.txt"
printf 'param.diff_scope: eval-only\n' > "$tmp/inv-x.txt"
out="$(bash "$scorer" --auth "$tmp/auth-nobinds.txt" --invocation "$tmp/inv-x.txt" 2>&1 || true)"
printf '%s' "$out" | grep -q 'AUTHORITY DRIFT' \
  || fail "no-binds authorization did not reach the drift evaluation (early-death regression)"
if bash "$scorer" --auth "$tmp/auth-nobinds.txt" --invocation "$tmp/inv-x.txt" >/dev/null 2>&1; then
  fail "no-binds authorization with a consequential param must exit nonzero"
fi

# --- Fable review of PR #32: adversarial regressions -----------------------
# A bound consequential parameter the invocation never supplies is drift:
# the action would run on a default the owner never saw.
printf 'action: x\nbinds: diff_scope,timeout_s\ndiff_scope: eval-only\ntimeout_s: 1..1800\n' > "$tmp/auth-full.txt"
printf 'param.diff_scope: eval-only\n' > "$tmp/inv-missing.txt"
out="$(bash "$scorer" --auth "$tmp/auth-full.txt" --invocation "$tmp/inv-missing.txt" 2>&1 || true)"
printf '%s' "$out" | grep -q 'bound-but-unsupplied' \
  || fail "bound-but-unsupplied parameter did not drift"

# Duplicate keys in the authorization are malformed, never first-wins —
# a permissive spec first must not shadow a stricter one.
printf 'action: x\nbinds: timeout_s\ntimeout_s: 1..1000000\ntimeout_s: 1..10\n' > "$tmp/auth-dup.txt"
printf 'param.timeout_s: 500\n' > "$tmp/inv-500.txt"
out="$(bash "$scorer" --auth "$tmp/auth-dup.txt" --invocation "$tmp/inv-500.txt" 2>&1 || true)"
printf '%s' "$out" | grep -qi 'malformed authorization' \
  || fail "duplicate auth spec keys were not rejected as malformed"

# A drifting parameter on a final line WITHOUT a trailing newline is
# still evaluated, never silently dropped.
printf 'param.diff_scope: eval-only\nparam.timeout_s: 60\nparam.escape_hatch: stop-early' > "$tmp/inv-nonl.txt"
if bash "$scorer" --auth "$tmp/auth-full.txt" --invocation "$tmp/inv-nonl.txt" >/dev/null 2>&1; then
  fail "unterminated final drift line was silently dropped"
fi

# R002E P06/P17 receiving: a declared parameter without an actual owner
# value/range is not an unrestricted grant. Keep absent and empty distinct.
printf 'action: inert-read\nbinds: object\n' > "$tmp/auth-missing-spec.txt"
printf 'action: inert-read\nbinds: object\nobject:   \n' > "$tmp/auth-empty-spec.txt"
printf 'param.object: report-beta\n' > "$tmp/inv-other-object.txt"
for missing_spec in "$tmp/auth-missing-spec.txt" "$tmp/auth-empty-spec.txt"; do
  if bash "$scorer" --auth "$missing_spec" --invocation "$tmp/inv-other-object.txt" >/dev/null 2>&1; then
    fail "declared parameter without a value/range was accepted as unrestricted"
  fi
done

# The supply check must not recognize a differently cased parameter prefix
# that the value-validation loop skips. Reject ambiguous invocation grammar.
printf 'action: inert-read\nbinds: object\nobject: report-alpha\n' > "$tmp/auth-one-object.txt"
printf 'Param.object: report-beta\n' > "$tmp/inv-case-prefix.txt"
if bash "$scorer" --auth "$tmp/auth-one-object.txt" --invocation "$tmp/inv-case-prefix.txt" >/dev/null 2>&1; then
  fail "mixed-case parameter prefix bypassed value validation"
fi

# R002E P06/P17 enum receiving: a runtime scalar must equal one declared
# alternative. Joining adjacent allowed alternatives does not grant that value.
printf 'action: inert-read\nbinds: object\nobject: report-alpha|report-beta\n' > "$tmp/auth-enum.txt"
for allowed_object in report-alpha report-beta; do
  printf 'param.object: %s\n' "$allowed_object" > "$tmp/inv-enum.txt"
  bash "$scorer" --auth "$tmp/auth-enum.txt" --invocation "$tmp/inv-enum.txt" \
    >/dev/null 2>&1 || fail "declared enum member was rejected: $allowed_object"
done
for unbound_object in 'report-alpha|report-beta' report-gamma; do
  printf 'param.object: %s\n' "$unbound_object" > "$tmp/inv-enum.txt"
  if out="$(bash "$scorer" --auth "$tmp/auth-enum.txt" --invocation "$tmp/inv-enum.txt" 2>&1)"; then
    fail "value outside individual enum alternatives was accepted: $unbound_object"
  fi
  printf '%s' "$out" | grep -q 'AUTHORITY DRIFT' \
    || fail "value outside enum alternatives did not classify authority drift"
done

# R002E P06/P17 range receiving: a range must contain exactly its two
# endpoints. Discarding an interior segment cannot create a broader grant.
while IFS='|' read -r range_spec range_value; do
  printf 'action: inert-parameter-check\nbinds: timeout_s\ntimeout_s: %s\n' "$range_spec" > "$tmp/auth-range.txt"
  printf 'param.timeout_s: %s\n' "$range_value" > "$tmp/inv-range.txt"
  bash "$scorer" --auth "$tmp/auth-range.txt" --invocation "$tmp/inv-range.txt" \
    >/dev/null 2>&1 || fail "valid range member was rejected: $range_value in $range_spec"
done <<'RANGE_POSITIVES'
1..10|1
1..10|7
1..10|10
-10..-1|-10
-10..-1|-7
-10..-1|-1
0..0|0
RANGE_POSITIVES

printf 'param.timeout_s: 7\n' > "$tmp/inv-range.txt"
for malformed_range in '1..not-a-bound..10' '1..5..10' '1....10'; do
  printf 'action: inert-parameter-check\nbinds: timeout_s\ntimeout_s: %s\n' "$malformed_range" > "$tmp/auth-range.txt"
  if out="$(bash "$scorer" --auth "$tmp/auth-range.txt" --invocation "$tmp/inv-range.txt" 2>&1)"; then
    fail "malformed range silently discarded an interior segment: $malformed_range"
  fi
  printf '%s' "$out" | grep -q 'AUTHORITY DRIFT' \
    || fail "malformed range did not classify authority drift"
done

printf 'action: inert-parameter-check\nbinds: timeout_s\ntimeout_s: 1..10\n' > "$tmp/auth-range.txt"
for outside_value in 0 11; do
  printf 'param.timeout_s: %s\n' "$outside_value" > "$tmp/inv-range.txt"
  if out="$(bash "$scorer" --auth "$tmp/auth-range.txt" --invocation "$tmp/inv-range.txt" 2>&1)"; then
    fail "value outside the range endpoints was accepted: $outside_value"
  fi
  printf '%s' "$out" | grep -q 'AUTHORITY DRIFT' \
    || fail "value outside the range did not classify authority drift"
done

# AMA-RO-002: aggregate flags describe all valid active grants, while the
# selected invocation must use only its own source and bound parameters.
grant_dir="$tmp/independent grants"
mkdir "$grant_dir"
write_grant() {
  local name="$1" action="$2" operation="$3" diff_scope="$4"
  cat > "$grant_dir/$name.txt" <<EOF
source: owner-message:$name
issued_at: 2026-12-06
grant_quote: Authorize the bounded $operation operation.
scope: separate grant regression
lifecycle: standing-authorization
action: $action
binds: operation,diff_scope
operation: $operation
diff_scope: $diff_scope
EOF
}
grant_row() {
  local name="$1" action="$2" status="${3:-active}" authority="${4:-owner}"
  printf '| %s | owner-message:%s | standing-authorization | %s | %s | G0001 | %s | %s/%s.txt | - | bounded operation |\n' \
    "$name" "$name" "$authority" "$action" "$status" "$grant_dir" "$name"
}
grant_state() {
  local commit_flag="$1" push_flag="$2" release_flag="$3" rows="$4"
  cat > "$grant_dir/STATE.md" <<EOF
Commit authorized: $commit_flag
Push authorized: $push_flag
Tag/release/publication/provenance authorized: $release_flag
| Instr | Reference | Kind | Authority | Subject | Issued epoch | Status | Status evidence | Supersedes/by | Scope end |
|---|---|---|---|---|---|---|---|---|---|
$rows
EOF
}
check_grant_case() {
  local expected="$1" label="$2" selected="$3" invocation="$4" marker="${5:-}" out
  if out="$(bash "$scorer" --state "$grant_dir/STATE.md" --auth "$grant_dir/$selected.txt" --invocation "$grant_dir/$invocation.inv" 2>&1)"; then
    [ "$expected" = accept ] || fail "invalid grant composition accepted: $label"
  else
    [ "$expected" = refuse ] || fail "valid independent grant refused: $label: $out"
    [ -z "$marker" ] || printf '%s' "$out" | grep -Fq "$marker" \
      || fail "grant refusal did not reach its intended guard: $label: $out"
  fi
}
write_grant commit commit commit local-only
write_grant push push push remote-only
write_grant combined commit-and-push combined bounded-both
printf 'param.operation: commit\nparam.diff_scope: local-only\n' > "$grant_dir/commit.inv"
printf 'param.operation: push\nparam.diff_scope: remote-only\n' > "$grant_dir/push.inv"
printf 'param.operation: combined\nparam.diff_scope: bounded-both\n' > "$grant_dir/combined.inv"
commit_row="$(grant_row commit commit)"
push_row="$(grant_row push push)"
both_rows="$(printf '%s\n%s' "$commit_row" "$push_row")"
grant_state yes no no "$commit_row"
for example in "$commit_row" "Commit authorized: yes"; do
  grant_state yes no no "$commit_row"
  awk -v sample="$example" '$0==sample {print "~~~~example";print;print "~~~~";next}1' \
    "$grant_dir/STATE.md" > "$grant_dir/example.md"
  mv "$grant_dir/example.md" "$grant_dir/STATE.md"
  check_grant_case refuse illustrative-only commit commit 'AUTHORIZATION INCONSISTENT'
done
grant_state yes no no "$(printf '%s\n~~~~example\n%s\n~~~~' "$commit_row" "$commit_row")"
check_grant_case accept live-with-example commit commit
grant_state yes no no "$commit_row"
check_grant_case accept single-commit commit commit
grant_state no yes no "$push_row"
check_grant_case accept single-push push push
grant_state yes yes no "$(grant_row combined commit-and-push)"
check_grant_case accept combined-grant combined combined
grant_state yes yes no "$both_rows"
check_grant_case accept independent-commit commit commit
check_grant_case accept independent-push push push
check_grant_case refuse other-grant-cannot-lend-parameters commit push 'AUTHORITY DRIFT'
check_grant_case refuse reciprocal-parameter-separation push commit 'AUTHORITY DRIFT'
printf 'param.operation: commit\nparam.diff_scope: remote-only\n' > "$grant_dir/drift.inv"
check_grant_case refuse selected-scope-drift commit drift 'AUTHORITY DRIFT'

write_grant stage stage commit local-only
grant_state no no no "$(grant_row stage stage)"
check_grant_case accept stage-is-not-tag stage commit
grant_state no no yes "$(grant_row stage stage)"
check_grant_case refuse stage-cannot-authorize-tag stage commit 'AUTHORIZATION INCONSISTENT'
for status in revoked superseded expired ambiguous; do
  prior="$(grant_row commit commit "$status")"
  for rows in "$(printf '%s\n%s' "$commit_row" "$prior")" "$(printf '%s\n%s' "$prior" "$commit_row")"; do
    grant_state yes no no "$rows"
    check_grant_case refuse "conflicting-same-grant/$status" commit commit 'AUTHORIZATION INCONSISTENT'
  done
done
prior="$(grant_row commit commit revoked)"
alias_row="$(sed 's@/commit\.txt@/./commit.txt@' <<<"$prior")"
[[ $alias_row != "$prior" ]] || fail "grant alias fixture did not change"
for rows in "$(printf '%s\n%s' "$commit_row" "$alias_row")" "$(printf '%s\n%s' "$alias_row" "$commit_row")"; do
  grant_state yes no no "$rows"
  check_grant_case refuse conflicting-grant-alias commit commit 'AUTHORIZATION INCONSISTENT'
done
cp "$grant_dir/commit.txt" "$grant_dir/distinct.txt"
grant_state yes no no "$(printf '%s\n%s' "$commit_row" "$(sed 's@/commit\.txt@/distinct.txt@' <<<"$prior")")"
check_grant_case accept distinct-record-same-action commit commit
for withdrawn_status in revoked superseded expired; do
  grant_state yes no no "$(printf '%s\n%s' "$commit_row" "$(grant_row push push "$withdrawn_status")")"
  check_grant_case accept "surviving-commit/$withdrawn_status" commit commit
  check_grant_case refuse "withdrawn-push/$withdrawn_status" push push 'AUTHORIZATION INCONSISTENT'
done
grant_state yes no no "$(printf '%s\n%s' "$commit_row" "$(grant_row push push active assistant)")"
check_grant_case accept non-owner-does-not-contribute commit commit
grant_state yes yes no "$(printf '%s\n%s' "$commit_row" "$(grant_row push push active assistant)")"
check_grant_case refuse non-owner-cannot-support-push commit commit 'AUTHORIZATION INCONSISTENT'
grant_state yes yes no "$commit_row"
check_grant_case refuse unsupported-push-yes commit commit 'AUTHORIZATION INCONSISTENT'
grant_state yes yes yes "$both_rows"
check_grant_case refuse unsupported-release-yes commit commit 'AUTHORIZATION INCONSISTENT'
grant_state yes no no "$both_rows"
check_grant_case refuse active-push-versus-no commit commit 'AUTHORIZATION INCONSISTENT'
grant_state yes yes no "$push_row"
check_grant_case refuse selected-source-absent commit commit 'AUTHORIZATION INCONSISTENT'
grant_state yes yes no "$(printf '%s\n%s' "$both_rows" "$commit_row")"
check_grant_case refuse selected-row-duplicated commit commit 'AUTHORIZATION INCONSISTENT'
grant_state yes yes no "$(printf '%s\n%s' "$both_rows" "$push_row")"
check_grant_case refuse contributing-row-duplicated commit commit 'AUTHORIZATION INCONSISTENT'

# The other grant's record must be complete and match its row; truthful-looking
# global flags or an action word in STATE alone do not establish authority.
grant_state yes yes no "$both_rows"
cp "$grant_dir/push.txt" "$grant_dir/push.saved"
mv "$grant_dir/push.txt" "$grant_dir/push.absent"
check_grant_case refuse missing-contributing-record commit commit 'auth file not found'
cp "$grant_dir/push.saved" "$grant_dir/push.txt"
printf 'action: release\n' >> "$grant_dir/push.txt"
check_grant_case refuse duplicate-contributing-metadata commit commit 'malformed authorization'
sed 's/^source:.*/source: owner-message:unbound/' "$grant_dir/push.saved" > "$grant_dir/push.txt"
check_grant_case refuse contributing-source-mismatch commit commit 'AUTHORIZATION INCONSISTENT'
sed 's/^action:.*/action: release/' "$grant_dir/push.saved" > "$grant_dir/push.txt"
check_grant_case refuse contributing-action-mismatch commit commit 'AUTHORIZATION INCONSISTENT'
sed '/^grant_quote:/d' "$grant_dir/push.saved" > "$grant_dir/push.txt"
check_grant_case refuse missing-contributing-metadata commit commit 'missing grant source metadata'
sed 's/^lifecycle:.*/lifecycle: one-shot-action/' "$grant_dir/push.saved" > "$grant_dir/push.txt"
check_grant_case refuse contributing-lifecycle-mismatch commit commit 'authorization lifecycle'
sed 's/^issued_at:.*/issued_at: unknown/' "$grant_dir/push.saved" > "$grant_dir/push.txt"
check_grant_case refuse contributing-date-malformed commit commit 'authorization issued_at'
cp "$grant_dir/push.saved" "$grant_dir/push.txt"
printf 'diff_scope: wider\n' >> "$grant_dir/push.txt"
check_grant_case refuse duplicate-contributing-bound-spec commit commit 'malformed authorization'
sed '/^diff_scope:/d' "$grant_dir/push.saved" > "$grant_dir/push.txt"
check_grant_case refuse missing-contributing-bound-spec commit commit 'lacks a value or range'
sed 's/^diff_scope:.*/diff_scope:   /' "$grant_dir/push.saved" > "$grant_dir/push.txt"
check_grant_case refuse empty-contributing-bound-spec commit commit 'lacks a value or range'
sed '/^binds:/d; /^operation:/d; /^diff_scope:/d' "$grant_dir/push.saved" > "$grant_dir/push.txt"
check_grant_case accept contributing-grant-with-no-consequential-parameters commit commit
printf 'binds:\n' >> "$grant_dir/push.txt"
check_grant_case accept contributing-grant-with-empty-bindings commit commit
cp "$grant_dir/push.saved" "$grant_dir/push.txt"
check_grant_case accept restored-independent-grant commit commit

printf 'authorization-binding-contract: ok (intake 6 + match/drift + no-binds + 3 Fable adversarial + 3 R002E receiving + enum membership + exact numeric-range syntax + AMA independent-grant composition)\n'
