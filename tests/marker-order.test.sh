#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

cat >"$tmp/valid.md" <<'EOF'
IMPLEMENTAUDIT_PHASE_START
IMPLEMENTAUDIT_PHASE_VERIFY
AGENTS_UPDATE_DECISION
IMPLEMENTAUDIT_PHASE_DONE
AUDIT_START
AUDIT_VERIFY
AUDIT_COMPLETE
IMPLEMENTAUDIT_RUN_COMPLETE
EOF

bash scripts/check-marker-order.sh "$tmp/valid.md"
for invalid in \
  'AUDIT_VERIFY AUDIT_START AUDIT_VERIFY AUDIT_COMPLETE IMPLEMENTAUDIT_RUN_COMPLETE' \
  'IMPLEMENTAUDIT_PHASE_VERIFY IMPLEMENTAUDIT_PHASE_START IMPLEMENTAUDIT_PHASE_VERIFY' \
  'IMPLEMENTAUDIT_PHASE_START IMPLEMENTAUDIT_PHASE_DONE IMPLEMENTAUDIT_PAUSE' \
  'ANDON_PROBE ANDON_HANDOFF AUDIT_COMPLETE' 'FAILURE_HANDOFF AUDIT_COMPLETE'; do
  printf '%s\n' $invalid > "$tmp/invalid-order.md"
  if bash scripts/check-marker-order.sh "$tmp/invalid-order.md" > "$tmp/diagnostic" 2>&1; then
    echo "accepted invalid event sequence: $invalid" >&2
    exit 1
  fi
  grep -Eq 'before first|requires an active phase|handoff transcript must not also complete' "$tmp/diagnostic"
done
printf '%s\n' IMPLEMENTAUDIT_PHASE_START IMPLEMENTAUDIT_PHASE_DONE IMPLEMENTAUDIT_PHASE_START IMPLEMENTAUDIT_PAUSE > "$tmp/reopened.md"
bash scripts/check-marker-order.sh "$tmp/reopened.md"

for marker in AUDIT_HANDOFF ANDON_HANDOFF FAILURE_HANDOFF; do
  { printf '%s: x\302\240y\n' "$marker"; cat "$tmp/valid.md"; } > "$tmp/invalid-payload.md"
  bash scripts/check-marker-order.sh "$tmp/invalid-payload.md"
done
for block in AUDIT_WARNING AUDIT_VERIFY IMPLEMENTAUDIT_PHASE_DONE CONTINUITY_DECISION IMPLEMENTAUDIT_CONTINUITY_SAVED; do
  printf 'ANDON_PROBE\nANDON_ESCALATE\n%s\nNew evidence: unrelated\n' "$block" > "$tmp/boundary.md"
  if bash scripts/check-marker-order.sh "$tmp/boundary.md" > "$tmp/diagnostic" 2>&1; then
    echo "evidence leaked across $block" >&2
    exit 1
  fi
  grep -q 'ANDON_ESCALATE block lacks' "$tmp/diagnostic"
  printf 'ANDON_PROBE\nANDON_ESCALATE\n> %s\n~~~\n%s\n~~~\nNew evidence: local\n%s\n' "$block" "$block" "$block" > "$tmp/boundary.md"
  bash scripts/check-marker-order.sh "$tmp/boundary.md"
done
printf 'ANDON_HANDOFF\nANDON_PROBE\n' > "$tmp/reversed.md"
if bash scripts/check-marker-order.sh "$tmp/reversed.md" > "$tmp/diagnostic" 2>&1; then
  echo 'handoff before probe was admitted' >&2
  exit 1
fi
grep -q 'requires a preceding ANDON_PROBE' "$tmp/diagnostic"
for sequence in \
  'AUDIT_VERIFY AUDIT_COMPLETE:pending IMPLEMENTAUDIT_RUN_COMPLETE' \
  'AUDIT_VERIFY AUDIT_COMPLETE:pending IMPLEMENTAUDIT_RUN_COMPLETE AUDIT_COMPLETE' \
  'AUDIT_VERIFY AUDIT_COMPLETE AUDIT_COMPLETE IMPLEMENTAUDIT_RUN_COMPLETE' \
  'AUDIT_COMPLETE AUDIT_VERIFY IMPLEMENTAUDIT_RUN_COMPLETE' \
  'AUDIT_VERIFY AUDIT_GAPS AUDIT_START AUDIT_COMPLETE AUDIT_VERIFY IMPLEMENTAUDIT_RUN_COMPLETE' \
  'AUDIT_VERIFY AUDIT_GAPS AUDIT_START AUDIT_VERIFY AUDIT_COMPLETE AUDIT_GAPS'; do
  printf '%s\n' AUDIT_START $sequence > "$tmp/final-round.md"
  if bash scripts/check-marker-order.sh "$tmp/final-round.md" >"$tmp/diagnostic" 2>&1; then
    echo "invalid final order accepted: $sequence" >&2
    exit 1
  fi
  grep -Eq 'bare completion|out of final audit order|repeated AUDIT_COMPLETE' "$tmp/diagnostic"
done

for data in 'ANDON_HANDOFF.md' 'andon_handoff' '> AUDIT_HANDOFF' $'~~~\nAUDIT_HANDOFF\n~~~'; do
  { printf '%s\n' "$data"; cat "$tmp/valid.md"; } > "$tmp/mention.md"
  bash scripts/check-marker-order.sh "$tmp/mention.md"
done
for live in 'AUDIT_HANDOFF: blocked' 'ANDON_HANDOFF blocked' 'FAILURE_HANDOFF'; do
  { printf '%s\n' "$live"; cat "$tmp/valid.md"; } > "$tmp/conflict.md"
  if bash scripts/check-marker-order.sh "$tmp/conflict.md" > "$tmp/diagnostic" 2>&1; then
    echo 'live handoff allowed with completion' >&2
    exit 1
  fi
  grep -q 'handoff transcript must not also complete' "$tmp/diagnostic"
done

cat >"$tmp/wrong-final-order.md" <<'EOF'
IMPLEMENTAUDIT_PHASE_START
IMPLEMENTAUDIT_PHASE_VERIFY
AGENTS_UPDATE_DECISION
IMPLEMENTAUDIT_PHASE_DONE
AUDIT_START
IMPLEMENTAUDIT_RUN_COMPLETE
AUDIT_COMPLETE
EOF

if bash scripts/check-marker-order.sh "$tmp/wrong-final-order.md" >/dev/null 2>&1; then
  printf 'marker-order.test: expected wrong final order to fail\n' >&2
  exit 1
fi

cat >"$tmp/handoff-and-complete.md" <<'EOF'
AUDIT_START
AUDIT_VERIFY
AUDIT_HANDOFF
AUDIT_COMPLETE
IMPLEMENTAUDIT_RUN_COMPLETE
EOF

if bash scripts/check-marker-order.sh "$tmp/handoff-and-complete.md" >/dev/null 2>&1; then
  printf 'marker-order.test: expected handoff plus completion to fail\n' >&2
  exit 1
fi

cat >"$tmp/failure-and-complete.md" <<'EOF'
FAILURE_HANDOFF
AUDIT_COMPLETE
IMPLEMENTAUDIT_RUN_COMPLETE
EOF

if bash scripts/check-marker-order.sh "$tmp/failure-and-complete.md" >/dev/null 2>&1; then
  printf 'marker-order.test: expected legacy failure handoff plus completion to fail\n' >&2
  exit 1
fi

cat >"$tmp/andon-and-complete.md" <<'EOF'
ANDON_PROBE
ANDON_HANDOFF
AUDIT_COMPLETE
IMPLEMENTAUDIT_RUN_COMPLETE
EOF

if bash scripts/check-marker-order.sh "$tmp/andon-and-complete.md" >/dev/null 2>&1; then
  printf 'marker-order.test: expected Andon handoff plus completion to fail\n' >&2
  exit 1
fi

cat >"$tmp/andon-skip-probe.md" <<'EOF'
IMPLEMENTAUDIT_PHASE_START
ANDON_HANDOFF
EOF

if bash scripts/check-marker-order.sh "$tmp/andon-skip-probe.md" >/dev/null 2>&1; then
  printf 'marker-order.test: expected Andon handoff without probe to fail\n' >&2
  exit 1
fi

cat >"$tmp/andon-wrong-order.md" <<'EOF'
ANDON_ESCALATE
ANDON_PROBE
EOF

if bash scripts/check-marker-order.sh "$tmp/andon-wrong-order.md" >/dev/null 2>&1; then
  printf 'marker-order.test: expected escalate-before-probe to fail\n' >&2
  exit 1
fi

cat >"$tmp/andon-escalation-valid.md" <<'EOF'
IMPLEMENTAUDIT_PHASE_START
ANDON_PROBE
ANDON_ESCALATE
New evidence: rerun output diverges from the criterion's required evidence
ANDON_HANDOFF
IMPLEMENTAUDIT_PHASE_VERIFY
AGENTS_UPDATE_DECISION
IMPLEMENTAUDIT_PHASE_DONE
AUDIT_START
AUDIT_VERIFY
AUDIT_HANDOFF
EOF

bash scripts/check-marker-order.sh "$tmp/andon-escalation-valid.md"

cat >"$tmp/andon-escalate-no-progress.md" <<'EOF'
ANDON_PROBE
ANDON_ESCALATE
retrying the same countermeasure with no new evidence
ANDON_HANDOFF
EOF

if bash scripts/check-marker-order.sh "$tmp/andon-escalate-no-progress.md" >/dev/null 2>&1; then
  printf 'marker-order.test: expected escalate without progress fields to fail\n' >&2
  exit 1
fi

cat >"$tmp/wrong-phase-order.md" <<'EOF'
IMPLEMENTAUDIT_PHASE_START
IMPLEMENTAUDIT_PHASE_DONE
AGENTS_UPDATE_DECISION
AUDIT_COMPLETE
IMPLEMENTAUDIT_RUN_COMPLETE
EOF

if bash scripts/check-marker-order.sh "$tmp/wrong-phase-order.md" >/dev/null 2>&1; then
  printf 'marker-order.test: expected wrong phase order to fail\n' >&2
  exit 1
fi

cat >"$tmp/pause-valid.md" <<'EOF'
IMPLEMENTAUDIT_PHASE_START
IMPLEMENTAUDIT_PAUSE
Phase: 1
Status: paused at boundary
EOF

bash scripts/check-marker-order.sh "$tmp/pause-valid.md"

cat >"$tmp/pause-no-start.md" <<'EOF'
IMPLEMENTAUDIT_PAUSE
Phase: 1
EOF

if bash scripts/check-marker-order.sh "$tmp/pause-no-start.md" >/dev/null 2>&1; then
  printf 'marker-order.test: expected pause without phase start to fail\n' >&2
  exit 1
fi

cat >"$tmp/gaps-after-complete.md" <<'EOF'
AUDIT_START
AUDIT_VERIFY
AUDIT_COMPLETE
AUDIT_GAPS
EOF

if bash scripts/check-marker-order.sh "$tmp/gaps-after-complete.md" >/dev/null 2>&1; then
  printf 'marker-order.test: expected AUDIT_GAPS after AUDIT_COMPLETE to fail\n' >&2
  exit 1
fi

# A corrected audit starts a fresh nonterminal round before its sole closure.
cat >"$tmp/two-round-valid.md" <<'EOF'
AUDIT_START
AUDIT_VERIFY
AUDIT_GAPS
AUDIT_START
AUDIT_VERIFY
AUDIT_COMPLETE
IMPLEMENTAUDIT_RUN_COMPLETE
EOF

bash scripts/check-marker-order.sh "$tmp/two-round-valid.md"

cat >"$tmp/two-round-wrong-final-order.md" <<'EOF'
AUDIT_START
AUDIT_VERIFY
AUDIT_GAPS
AUDIT_START
AUDIT_VERIFY
IMPLEMENTAUDIT_RUN_COMPLETE
AUDIT_COMPLETE
EOF

if bash scripts/check-marker-order.sh "$tmp/two-round-wrong-final-order.md" >/dev/null 2>&1; then
  printf 'marker-order.test: expected wrong final order after correction to fail\n' >&2
  exit 1
fi

# o440: AUDIT_HANDOFF is terminal for audit/phase/warning/probe emissions,
# separately from phase-local ANDON_HANDOFF.
for invalid in \
  'AUDIT_START AUDIT_HANDOFF AUDIT_VERIFY' \
  'AUDIT_START AUDIT_VERIFY AUDIT_HANDOFF AUDIT_GAPS' \
  'AUDIT_HANDOFF AUDIT_VERIFY' \
  'AUDIT_START AUDIT_VERIFY AUDIT_HANDOFF AUDIT_WARNING' \
  'AUDIT_START AUDIT_VERIFY AUDIT_HANDOFF IMPLEMENTAUDIT_PHASE_START' \
  'AUDIT_START AUDIT_VERIFY AUDIT_HANDOFF ANDON_PROBE' \
  'AUDIT_START AUDIT_VERIFY AUDIT_COMPLETE IMPLEMENTAUDIT_RUN_COMPLETE AUDIT_WARNING' \
  'AUDIT_START AUDIT_VERIFY AUDIT_COMPLETE IMPLEMENTAUDIT_RUN_COMPLETE IMPLEMENTAUDIT_PHASE_START' \
  'AUDIT_START AUDIT_VERIFY AUDIT_COMPLETE IMPLEMENTAUDIT_RUN_COMPLETE ANDON_PROBE' \
  'AUDIT_START AUDIT_VERIFY AUDIT_HANDOFF CONTINUITY_DECISION' \
  'AUDIT_START AUDIT_VERIFY AUDIT_HANDOFF FAILURE_HANDOFF' \
  'AUDIT_START AUDIT_VERIFY AUDIT_COMPLETE IMPLEMENTAUDIT_RUN_COMPLETE IMPLEMENTAUDIT_CONTINUITY_SAVED'; do
  printf '%s\n' $invalid > "$tmp/post-terminal.md"
  if bash scripts/check-marker-order.sh "$tmp/post-terminal.md" > "$tmp/diagnostic" 2>&1; then
    echo "accepted post-terminal sequence: $invalid" >&2
    exit 1
  fi
  grep -Eq 'after AUDIT_HANDOFF|after terminal emission' "$tmp/diagnostic"
done

# Unclosed ANDON_PROBE must not authorize post-terminal ANDON_ESCALATE/ANDON_HANDOFF.
printf 'ANDON_PROBE\nAUDIT_START\nAUDIT_VERIFY\nAUDIT_HANDOFF\nANDON_ESCALATE\nNew evidence: post-handoff\nANDON_HANDOFF\n' > "$tmp/post-handoff-andon.md"
if bash scripts/check-marker-order.sh "$tmp/post-handoff-andon.md" > "$tmp/diagnostic" 2>&1; then
  echo "accepted post-handoff ANDON_ESCALATE/ANDON_HANDOFF" >&2
  exit 1
fi
grep -q 'after terminal emission' "$tmp/diagnostic"

printf 'ANDON_PROBE\nAUDIT_START\nAUDIT_VERIFY\nAUDIT_COMPLETE\nIMPLEMENTAUDIT_RUN_COMPLETE\nANDON_ESCALATE\nNew evidence: post-completion\n' > "$tmp/post-complete-andon.md"
if bash scripts/check-marker-order.sh "$tmp/post-complete-andon.md" > "$tmp/diagnostic" 2>&1; then
  echo "accepted post-completion ANDON_ESCALATE" >&2
  exit 1
fi
grep -q 'after terminal emission' "$tmp/diagnostic"

for valid in \
  'AUDIT_START AUDIT_VERIFY AUDIT_HANDOFF' \
  'AUDIT_START AUDIT_VERIFY AUDIT_GAPS AUDIT_HANDOFF'; do
  printf '%s\n' $valid > "$tmp/valid-handoff.md"
  bash scripts/check-marker-order.sh "$tmp/valid-handoff.md"
done
printf 'AUDIT_START\nAUDIT_VERIFY\nAUDIT_WARNING: trust-prior > 30%%\nAUDIT_COMPLETE\nIMPLEMENTAUDIT_RUN_COMPLETE\n' > "$tmp/valid-warning.md"
bash scripts/check-marker-order.sh "$tmp/valid-warning.md"

printf 'marker-order.test: ok\n'
