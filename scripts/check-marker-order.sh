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
    names = phase_order + final_order + andon_order + ["IMPLEMENTAUDIT_PAUSE"]
    for line in lines:
        value = line.strip(" \t")
        claim = protocol_claim(value)
        if claim:
            yield claim
        elif value.partition(":")[0].partition(" ")[0] in names:
            yield value.partition(":")[0].partition(" ")[0]
        elif value.startswith(("New evidence:", "Changed approach:")):
            yield value.partition(":")[0] + ":"


for arg in sys.argv[1:]:
    path = Path(arg)
    blocks = []
    rows = list(transcript(line for _,line in iter_declarations(
        path.read_text(encoding="utf-8").splitlines(), blocks)))
    # The worked transcript fixtures use fenced text as their entire
    # protocol carrier. A live transcript never imports an example.
    if not any(row in phase_order + final_order + andon_order or protocol_claim(row)
               or row == "IMPLEMENTAUDIT_PAUSE" for row in rows):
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
        if marker in text and "ANDON_PROBE" not in text:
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
    block_boundaries = (
        "ANDON_PROBE",
        "ANDON_ESCALATE",
        "ANDON_HANDOFF",
        "IMPLEMENTAUDIT_PHASE",
        "AUDIT_",
    )
    for start in positions(text, "ANDON_ESCALATE"):
        search_from = start + len("ANDON_ESCALATE")
        end = len(text)
        for marker in block_boundaries:
            idx = text.find(marker, search_from)
            if 0 <= idx < end:
                end = idx
        block = text[start:end]
        if "New evidence:" not in block and "Changed approach:" not in block:
            raise SystemExit(
                f"{path}: ANDON_ESCALATE block lacks 'New evidence:' or "
                f"'Changed approach:' (route to ANDON_HANDOFF conditions instead)"
            )

    for earlier, later in zip(final_order, final_order[1:]):
        if earlier in text and later in text and first(text, earlier) > first(text, later):
            raise SystemExit(f"{path}: {earlier} must precede {later}")

print("check-marker-order: ok")
PY
