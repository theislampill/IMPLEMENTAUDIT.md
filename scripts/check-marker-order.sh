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
def iter_declarations(lines, blocks=None, boundaries=False, records=None):
    # A fence may follow one list marker. Backticks that close again on
    # their own line are inline code and open nothing. A caller may name
    # the complete records that still count in a block not labelled example.
    fence=""
    for index,line in enumerate(lines):
        m=re.match(r"^\s*(\x60{3,}|~{3,})(.*)$" if fence else
                   r"^\s*(?:(?:[-*+]|[0-9]+[.])[ \t]*)?(\x60{3,}|~{3,})(.*)$",line)
        if fence:
            if m and m[1].startswith(fence) and not m[2].strip():
                if blocks is not None:
                    blocks.append((language,"\n".join(content)))
                fence=""
            else:
                if blocks is not None:
                    content.append(line)
                text=re.sub(r"^[ \t]{0,%d}" % indent,"",line)
                if records and language!="example" and records(text):
                    yield index,text
                    continue
        elif m and not (m[1][0]=="\x60" and "\x60" in m[2]):
            fence,language,content,indent=m[1],m[2].strip().lower(),[],m.start(1)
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


def transcript(lines):
    # Index emissions rather than mentions. Keep only the two evidence
    # labels needed by the escalation progress check, never their payloads.
    # A rejected terminal spelling must never get a second interpretation
    # as a generic event. Keep nonterminal boundaries even without an order
    # constraint (in particular a new warning ends escalation evidence).
    names = {name for name in phase_order + final_order + andon_order
             if protocol_claim(name) is None}
    names.update(("IMPLEMENTAUDIT_PAUSE", "AUDIT_WARNING",
                  "CONTINUITY_DECISION", "IMPLEMENTAUDIT_CONTINUITY_SAVED"))
    pending = None
    for line in lines:
        value = line.strip(" \t")
        claim = protocol_claim(value)
        name = re.split(r"[ :\t]", value, maxsplit=1)[0]
        if claim:
            yield claim, value == claim
        elif name in names:
            yield name, True
        elif value.startswith(("New evidence:", "Changed approach:")):
            label, _, detail = value.partition(":")
            pending = label + ":"
            if not detail.strip():
                continue
            yield pending, True
        elif pending and re.match(r"^[-*][ \t]+\S", value):
            yield pending, True
        pending = None


for arg in sys.argv[1:]:
    path = Path(arg)
    blocks = []
    events = list(transcript(line for _,line in iter_declarations(
        path.read_text(encoding="utf-8").splitlines(), blocks)))
    # The worked transcript fixtures use fenced text as their entire
    # protocol carrier. A live transcript never imports an example.
    if not any(name not in ("New evidence:", "Changed approach:") for name, _ in events):
        events = list(transcript(line for language, body in blocks
                                 if language == "text" for line in body.splitlines()))
    rows = [name for name, _ in events]

    # Legacy marker spelling from pre-v0.2.9.0 transcripts: same exclusivity rule.
    if "AUDIT_COMPLETE" in rows or "IMPLEMENTAUDIT_RUN_COMPLETE" in rows:
        for marker, label in (("AUDIT_HANDOFF", ""), ("ANDON_HANDOFF", "Andon "),
                              ("FAILURE_HANDOFF", "failure ")):
            if marker in rows:
                raise SystemExit(f"{path}: {label}handoff transcript must not also complete")
    for name in ("AUDIT_COMPLETE", "IMPLEMENTAUDIT_RUN_COMPLETE", "AUDIT_HANDOFF"):
        if rows.count(name) > 1:
            raise SystemExit(f"{path}: repeated {name}")

    # Order the actual emissions within each round. Optional events may
    # separate two required events, but cannot hide a reversed pair.
    phase_rank = audit_rank = -1
    saw_phase_start = saw_audit_start = False
    probing = phase_started = completed = handed_off = False
    for name, exact in events:
        if name == "IMPLEMENTAUDIT_PHASE_START":
            if completed or handed_off:
                raise SystemExit(f"{path}: phase round after terminal emission")
            if not saw_phase_start and phase_rank >= 0:
                raise SystemExit(f"{path}: phase event before first phase start")
            saw_phase_start = True
            phase_rank, probing, phase_started = -1, False, True
        if name == "IMPLEMENTAUDIT_PAUSE":
            if completed or handed_off:
                raise SystemExit(f"{path}: {name} after terminal emission")
            if not phase_started:
                raise SystemExit(f"{path}: IMPLEMENTAUDIT_PAUSE requires an active phase")
        if name in phase_order:
            if completed or handed_off:
                raise SystemExit(f"{path}: {name} after terminal emission")
            rank = phase_order.index(name)
            if rank < phase_rank:
                raise SystemExit(f"{path}: {name} out of phase order")
            phase_rank = rank
            if name == "IMPLEMENTAUDIT_PHASE_DONE":
                phase_started = False
        if name == "ANDON_PROBE":
            if completed or handed_off:
                raise SystemExit(f"{path}: {name} after terminal emission")
            probing = True
        if name in ("ANDON_ESCALATE", "ANDON_HANDOFF"):
            if completed or handed_off:
                raise SystemExit(f"{path}: {name} after terminal emission")
            if not probing:
                raise SystemExit(f"{path}: {name} requires a preceding ANDON_PROBE")
        if name in ("ANDON_HANDOFF", "IMPLEMENTAUDIT_PHASE_DONE"):
            probing = False
        if name == "AUDIT_HANDOFF":
            if completed:
                raise SystemExit(f"{path}: audit handoff after completion")
            handed_off = True
            probing = False
        if name == "FAILURE_HANDOFF" and (completed or handed_off):
            raise SystemExit(f"{path}: {name} after terminal emission")
        if name == "AUDIT_START":
            if not saw_audit_start and audit_rank >= 0:
                raise SystemExit(f"{path}: audit event before first audit start")
            saw_audit_start = True
            if completed or handed_off:
                raise SystemExit(f"{path}: audit round after terminal emission")
            audit_rank = -1
            probing = False
        if name in final_order:
            if handed_off:
                raise SystemExit(f"{path}: {name} after AUDIT_HANDOFF")
            rank = final_order.index(name)
            if rank < audit_rank:
                raise SystemExit(f"{path}: {name} out of final audit order")
            audit_rank = rank
        if name in ("AUDIT_WARNING", "CONTINUITY_DECISION", "IMPLEMENTAUDIT_CONTINUITY_SAVED") and (completed or handed_off):
            raise SystemExit(f"{path}: {name} after terminal emission")
        # The skeleton also uses AUDIT_GAPS with Remaining: none.
        # Its presence affects order. The closure owner judges disposition.
        if name == "AUDIT_COMPLETE":
            if not exact or handed_off:
                raise SystemExit(f"{path}: expected bare completion without an audit handoff")
            completed = True
            probing = False
        if name == "IMPLEMENTAUDIT_RUN_COMPLETE" and (not exact or not completed):
            raise SystemExit(f"{path}: AUDIT_COMPLETE must precede IMPLEMENTAUDIT_RUN_COMPLETE")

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

print("check-marker-order: ok")
PY
