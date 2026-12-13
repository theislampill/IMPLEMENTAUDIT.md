#!/usr/bin/env bash
set -euo pipefail

fail() {
  printf 'check-marker-order: %s\n' "$*" >&2
  exit 1
}

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

if [ "$#" -eq 0 ]; then
  set -- \
    fixtures/simple-audit/EXPECTED-TRANSCRIPT-SKELETON.md \
    fixtures/simple-audit/EXPECTED-ANDON-RECOVERY-SKELETON.md \
    fixtures/simple-audit/EXPECTED-ANDON-HANDOFF-SKELETON.md
fi

if command -v python >/dev/null 2>&1; then
  py_cmd=(python)
elif command -v python3 >/dev/null 2>&1; then
  py_cmd=(python3)
elif command -v py >/dev/null 2>&1; then
  py_cmd=(py -3)
else
  fail "python, python3, or py -3 is required"
fi

"${py_cmd[@]}" - "$@" <<'PY'
import re, sys
from pathlib import Path

# BEGIN generated record syntax (scripts/record-syntax.py)
def iter_declarations(lines, blocks=None, boundaries=False):
    fence=""
    for index,line in enumerate(lines):
        m=re.match(r"^\s*(\x60{3,}|~{3,})(.*)$",line)
        if fence:
            if m and m[1].startswith(fence) and not m[2].strip():
                if blocks is not None:
                    blocks.append((language,"\n".join(content)))
                fence=""
            elif blocks is not None:
                content.append(line)
        elif m:
            fence,language,content=m[1],m[2].strip().lower(),[]
        else:
            yield index,line
            continue
        if boundaries:
            yield index,""
    if fence and blocks is not None:
        blocks.append((language,"\n".join(content)))

def live_lines(text, boundaries=False):
    for _,line in iter_declarations(text.splitlines(), boundaries=boundaries):
        yield line.lstrip(" \t") if re.match(r"^[ \t]+##[ \t]",line) else line


def protocol_claim(line):
    # Negative evidence only. Never confer completion from a payload.
    match = re.fullmatch(
        r"((?:AUDIT|ANDON|FAILURE)_HANDOFF|AUDIT_COMPLETE|IMPLEMENTAUDIT_RUN_COMPLETE)"
        r"(?:[ :][^\x00-\x08\x0a-\x1f\xa0]*)?", line.strip(" \t"))
    return match[1] if match else None
# END generated record syntax

phase_order = [
    "IMPLEMENTAUDIT_PHASE_START",
    "IMPLEMENTAUDIT_PHASE_VERIFY",
    "AGENTS_UPDATE_DECISION",
    "IMPLEMENTAUDIT_PHASE_DONE",
]
final_order = [
    "AUDIT_START",
    "AUDIT_VERIFY",
    "AUDIT_GAPS",
    "AUDIT_COMPLETE",
    "IMPLEMENTAUDIT_RUN_COMPLETE",
]
andon_order = [
    "ANDON_PROBE",
    "ANDON_ESCALATE",
    "ANDON_HANDOFF",
]


def positions(text, marker):
    out = []
    start = 0
    while True:
        idx = text.find(marker, start)
        if idx < 0:
            return out
        out.append(idx)
        start = idx + len(marker)


def first(text, marker):
    idx = text.find(marker)
    if idx < 0:
        raise SystemExit(f"{path}: missing marker {marker}")
    return idx


def transcript(lines):
    # Index emissions rather than mentions. Keep only the two evidence
    # labels needed by the escalation progress check, never their payloads.
    # A rejected terminal spelling must never get a second interpretation
    # as a generic event. Keep nonterminal boundaries even without an order
    # constraint (in particular a new warning ends escalation evidence).
    names = {name for name in phase_order + final_order + andon_order
             if protocol_claim(name) is None}
    names.update(("IMPLEMENTAUDIT_PAUSE", "AUDIT_WARNING"))
    pending = None
    for line in lines:
        value = line.strip(" \t")
        claim = protocol_claim(value)
        name = re.split(r"[ :\t]", value, maxsplit=1)[0]
        if claim:
            yield claim
        elif name in names:
            yield name
        elif value.startswith(("New evidence:", "Changed approach:")):
            label, _, detail = value.partition(":")
            pending = label + ":"
            if not detail.strip():
                continue
            yield pending
        elif pending and re.match(r"^[-*][ \t]+\S", value):
            yield pending
        pending = None


for arg in sys.argv[1:]:
    path = Path(arg)
    blocks = []
    rows = list(transcript(line for _,line in iter_declarations(
        path.read_text(encoding="utf-8").splitlines(), blocks)))
    # The worked transcript fixtures use fenced text as their entire
    # protocol carrier. A live transcript never imports an example.
    if not any(row not in ("New evidence:", "Changed approach:") for row in rows):
        rows = list(transcript(line for language, body in blocks
                               if language == "text" for line in body.splitlines()))
    text = "\n".join(rows)

    if "AUDIT_HANDOFF" in text and "IMPLEMENTAUDIT_RUN_COMPLETE" in text:
        raise SystemExit(f"{path}: handoff transcript must not also complete")
    if "ANDON_HANDOFF" in text and "IMPLEMENTAUDIT_RUN_COMPLETE" in text:
        raise SystemExit(f"{path}: Andon handoff transcript must not also complete")
    # Legacy marker spelling from pre-v0.2.9.0 transcripts: same exclusivity rule.
    if "FAILURE_HANDOFF" in text and "IMPLEMENTAUDIT_RUN_COMPLETE" in text:
        raise SystemExit(f"{path}: failure handoff transcript must not also complete")
    for marker in ("ANDON_ESCALATE", "ANDON_HANDOFF"):
        if marker in rows and ("ANDON_PROBE" not in rows or
                               rows.index("ANDON_PROBE") > rows.index(marker)):
            raise SystemExit(f"{path}: {marker} requires a preceding ANDON_PROBE")

    if "IMPLEMENTAUDIT_PAUSE" in text:
        starts = positions(text, "IMPLEMENTAUDIT_PHASE_START")
        pause = first(text, "IMPLEMENTAUDIT_PAUSE")
        if not starts or min(starts) > pause:
            raise SystemExit(
                f"{path}: IMPLEMENTAUDIT_PAUSE requires a preceding IMPLEMENTAUDIT_PHASE_START"
            )
    if "IMPLEMENTAUDIT_RUN_COMPLETE" in text:
        audit_done = first(text, "AUDIT_COMPLETE")
        run_done = first(text, "IMPLEMENTAUDIT_RUN_COMPLETE")
        if not audit_done < run_done:
            raise SystemExit(f"{path}: AUDIT_COMPLETE must precede IMPLEMENTAUDIT_RUN_COMPLETE")

    for order in (phase_order, andon_order):
        for earlier, later in zip(order, order[1:]):
            earlier_positions = positions(text, earlier)
            later_positions = positions(text, later)
            if earlier_positions and later_positions and min(later_positions) < min(earlier_positions):
                raise SystemExit(f"{path}: {earlier} must precede {later}")

    # Fixture-scoped escalation-progress rule: each ANDON_ESCALATE block must
    # show progress via "New evidence:" or "Changed approach:". If neither can
    # be truthfully filled, the protocol routes to ANDON_HANDOFF condition
    # evaluation instead of escalating. Block = text from the marker to the
    # next marker (lightweight segmentation, not a transcript parser).
    for start, row in enumerate(rows):
        if row != "ANDON_ESCALATE":
            continue
        if rows[start+1:start+2] not in (["New evidence:"], ["Changed approach:"]):
            raise SystemExit(
                f"{path}: ANDON_ESCALATE block lacks 'New evidence:' or "
                f"'Changed approach:' (route to ANDON_HANDOFF conditions instead)"
            )

    for earlier, later in zip(final_order, final_order[1:]):
        if earlier in text and later in text and first(text, earlier) > first(text, later):
            raise SystemExit(f"{path}: {earlier} must precede {later}")

print("check-marker-order: ok")
PY
