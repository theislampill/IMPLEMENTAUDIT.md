#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

# 1. A source-backed proper noun containing "strike" is not a strike-counter
#    contract and must remain valid public documentation.
mkdir -p "$tmp/good-proper-noun/docs/portal/pages"
cat >"$tmp/good-proper-noun/docs/portal/pages/reliability.html" <<'EOF'
The CrowdStrike post-incident report documents a correlated update failure.
A lightning strike can interrupt service; recovery follows observed evidence.
A single strike damaged the unprotected sensor.
The first strike damaged the transformer; the second hit an isolated feeder.
Strike the stale observation from the record only after independent readback.
Hansei may follow any strike, regression, or evidence mismatch.
EOF
bash scripts/check-no-terminal-cap.sh --scan-root "$tmp/good-proper-noun"

# Only the two complete lines at the validator path are parser predicates.
validator=skills/implementaudit/scripts/validate-run-root.sh
claim_line="        handoff=any(m in claims for m in ('AUDIT_HANDOFF','ANDON_HANDOFF','FAILURE_HANDOFF'))"
packet_line="                    or any(protocol_claim(line) in ('AUDIT_HANDOFF','ANDON_HANDOFF','FAILURE_HANDOFF') for doc in non_packet_docs for line in doc.splitlines())):"
scan_marker_case() {
  local name="$1" path="$2" expected="$3" root output status=0
  shift 3
  root="$tmp/marker-$name"
  mkdir -p "$root/${path%/*}"
  printf '%s\n' "$@" >"$root/$path"
  output="$(bash scripts/check-no-terminal-cap.sh --scan-root "$root" 2>&1)" || status=$?
  if [[ $expected == ok ]]; then
    [[ $status == 0 && $output == 'check-no-terminal-cap: ok' ]] && return 0
  elif [[ $status == 1 && $output == "$path:$expected" ]]; then
    return 0
  fi
  printf 'no-terminal-cap.test: %s returned %s with %s\n' "$name" "$status" "$output" >&2
  exit 1
}
handoff_error="disallowed public-claim terminal-cap wording: 'failure_handoff'"
scan_marker_case exact "$validator" ok "$claim_line" "$packet_line"
scan_marker_case path skills/implementaudit/scripts/other.sh "1: $handoff_error" "$claim_line"
scan_marker_case bare "$validator" "3: $handoff_error" "$claim_line" "$packet_line" FAILURE_HANDOFF
scan_marker_case comment "$validator" "1: $handoff_error" "$packet_line # changed"
scan_marker_case indent "$validator" "1: $handoff_error" " $claim_line"
scan_marker_case escalate "$validator" "1: disallowed public-claim terminal-cap wording: 'failure_escalate'" FAILURE_ESCALATE
scan_marker_case probe "$validator" "1: disallowed public-claim terminal-cap wording: 'failure_probe'" FAILURE_PROBE

# 2. The live repo must pass the gate.
bash scripts/check-no-terminal-cap.sh

# 3. Terminal-cap wording in a shipped runtime doc must fail.
mkdir -p "$tmp/bad-strike/skills/implementaudit/references"
cat >"$tmp/bad-strike/skills/implementaudit/references/transcript-contract.md" <<'EOF'
The three-strike sequence stops the run on Strike 3.
EOF

if bash scripts/check-no-terminal-cap.sh --scan-root "$tmp/bad-strike" >/dev/null 2>&1; then
  printf 'no-terminal-cap.test: expected strike wording to fail\n' >&2
  exit 1
fi

# 3. Capped audit-round wording must fail.
mkdir -p "$tmp/bad-rounds/skills/implementaudit/templates"
cat >"$tmp/bad-rounds/skills/implementaudit/templates/PROTOCOL.md" <<'EOF'
The final audit may run up to 3 rounds.
EOF

if bash scripts/check-no-terminal-cap.sh --scan-root "$tmp/bad-rounds" >/dev/null 2>&1; then
  printf 'no-terminal-cap.test: expected round-cap wording to fail\n' >&2
  exit 1
fi

# 3b. Counted/capped strike semantics must fail without banning ordinary uses.
strike_case=0
while IFS= read -r wording; do
  strike_case=$((strike_case + 1))
  dir="$tmp/bad-counted-strike-$strike_case"
  mkdir -p "$dir/skills/implementaudit/templates"
  printf '%s\n' "$wording" >"$dir/skills/implementaudit/templates/PROTOCOL.md"
  if bash scripts/check-no-terminal-cap.sh --scan-root "$dir" >/dev/null 2>&1; then
    printf 'no-terminal-cap.test: expected counted strike wording to fail: %s\n' "$wording" >&2
    exit 1
  fi
done <<'EOF'
The double-strike policy stops work.
The triple-strike rule hands off the run.
The quad-strike attack count terminates the run.
An N-strike attack count blocks closure.
A strike counter terminates at its limit.
The strike count is capped at four.
The strike limit hands off the run.
After 4 strikes, stop and hand off.
After three strikes, stop and hand off.
Strike 3 stops the run.
EOF

# 3c. Counted/capped retry semantics must fail without banning ordinary retry prose.
retry_case=0
while IFS= read -r wording; do
  retry_case=$((retry_case + 1))
  dir="$tmp/bad-counted-retry-$retry_case"
  mkdir -p "$dir/skills/implementaudit/templates"
  printf '%s\n' "$wording" >"$dir/skills/implementaudit/templates/PROTOCOL.md"
  if bash scripts/check-no-terminal-cap.sh --scan-root "$dir" >/dev/null 2>&1; then
    printf 'no-terminal-cap.test: expected counted retry wording to fail: %s\n' "$wording" >&2
    exit 1
  fi
done <<'EOF'
After 3 retries, stop the run.
After three retries, hand off the run.
Stop the run after 3 retries.
Hand off the run after three retries.
After 3 retries, fail the run.
Fail the run after three retries.
After 3 retries, the run terminates.
The run terminates after three retries.
After 3 retries, stop.
After three retries, terminate.
After 3 retries, fail.
Stop after 3 retries.
Terminate after three retries.
Fail after 3 retries.
EOF

# Ordinary retry guidance remains valid when it does not impose a finite
# terminal stop or handoff policy.
mkdir -p "$tmp/good-retry/skills/implementaudit/templates"
cat >"$tmp/good-retry/skills/implementaudit/templates/PROTOCOL.md" <<'EOF'
Retry after a transient evidence mismatch and continue until the evidence resolves.
Repeated retries remain available while the currentness check is inconclusive.
After 3 retries, the currentness check may still fail; continue collecting independent evidence.
The currentness check may still fail after 3 retries; continue collecting independent evidence.
After 3 retries, continue collecting independent evidence.
EOF
bash scripts/check-no-terminal-cap.sh --scan-root "$tmp/good-retry"

# 4. Run-stopping wording and legacy marker spellings must fail.
mkdir -p "$tmp/bad-legacy/skills/implementaudit/references"
cat >"$tmp/bad-legacy/skills/implementaudit/references/transcript-contract.md" <<'EOF'
FAILURE_HANDOFF: run stops. No subsequent phases execute.
EOF

if bash scripts/check-no-terminal-cap.sh --scan-root "$tmp/bad-legacy" >/dev/null 2>&1; then
  printf 'no-terminal-cap.test: expected legacy marker wording to fail\n' >&2
  exit 1
fi

# 5. Cap synonyms must fail when they teach runtime behavior.
for term in "max retries" "retry limit" "revision limit" "round limit" "capped rounds" "attempt cap" "max-2 revision" "max-3 audit"; do
  dir="$tmp/bad-synonym-${term// /-}"
  mkdir -p "$dir/skills/implementaudit/references"
  printf 'Escalate after the %s is reached.\n' "$term" >"$dir/skills/implementaudit/references/transcript-contract.md"
  if bash scripts/check-no-terminal-cap.sh --scan-root "$dir" >/dev/null 2>&1; then
    printf 'no-terminal-cap.test: expected synonym wording to fail: %s\n' "$term" >&2
    exit 1
  fi
done

# 6. Explicit denials of caps must remain valid runtime wording.
mkdir -p "$tmp/good-denial/skills/implementaudit/templates"
cat >"$tmp/good-denial/skills/implementaudit/templates/PROTOCOL.md" <<'EOF'
There is no arbitrary retry cap, revision limit, round limit, or attempt cap.
Do not use a first/second/third failure ladder.
EOF
bash scripts/check-no-terminal-cap.sh --scan-root "$tmp/good-denial"

# 7. Legacy history surfaces are exempt: the same wording outside the scanned
#    runtime surfaces must pass.
mkdir -p "$tmp/exempt/docs/audits" "$tmp/exempt/skills/implementaudit"
cat >"$tmp/exempt/docs/audits/old-ledger.md" <<'EOF'
v0.2.6.0 added exact 3-strike failure recovery (FAILURE_PROBE).
EOF
cat >"$tmp/exempt/CHANGELOG.md" <<'EOF'
- Added exact 3-strike failure recovery with FAILURE_HANDOFF.
EOF
cat >"$tmp/exempt/skills/implementaudit/SKILL.md" <<'EOF'
Andon escalation uses ANDON_PROBE, ANDON_ESCALATE, ANDON_HANDOFF.
EOF

bash scripts/check-no-terminal-cap.sh --scan-root "$tmp/exempt"

printf 'no-terminal-cap.test: ok\n'
