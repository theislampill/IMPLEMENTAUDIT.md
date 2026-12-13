"""Emit only pure record interpretation into separately transported readers.

No file access, identity, custody or decision is shared by the projections.
Physical reads, authorization and the R-0023 oracles stay with their owners.
"""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/implementaudit/scripts"
TARGETS = {
    SKILL / "validate-run-root.sh": ("declarations", "tables", "actions", "phase_fields", "command_rows", "claims"),
    SKILL / "claim-run-rotation.py": ("declarations", "tables", "actions"),
    SKILL / "validate-phase.sh": ("declarations", "tables", "phase_fields", "command_rows"),
    SKILL / "check-closure-surface.sh": ("declarations",),
    SKILL / "check-authorization-binding.sh": ("declarations", "phase_fields"),
    ROOT / "scripts/check-cold-review-contract.sh": ("declarations",),
    ROOT / "scripts/check-marker-order.sh": ("declarations", "claims"),
}

declarations = r"""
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
"""

tables = r"""
def record_cells(line, padding=" \t\x60"):
    return [cell.strip(padding) for cell in line.strip(" \t").split("|")[1:-1]]

def phase_header(cells):
    names = [cell.casefold() for cell in cells]
    return names[:1] == ["phase"] or names[:2] == ["#", "phase"]
"""

actions = r"""
placeholders = {'', '-', 'none', 'pending', 'todo', 'tbd', 'unknown', 'n/a', 'not applicable'}
def check_action(value, key, refuse):
    value = value.lower()
    if re.sub(r"\s+", " ", value.strip(" \t<>[]{}().,;:!?\x60")) in placeholders:
        refuse("missing concrete "+key)
    # Record concreteness is not a closed English verb grammar or proof of
    # semantic sufficiency. Reject unresolved templates and bare continuations.
    ignored = {'a', 'an', 'and', 'at', 'for', 'from', 'it', 'now', 'of', 'on', 'or', 'that', 'the', 'then', 'this', 'to', 'with'} | placeholders
    words = re.findall(r'[a-z0-9]+', value)
    # Recognized placeholders remain unresolved inside paths or with suffixes.
    # Indexed expressions, parameterized tests and shell variables stay literal.
    token = r'(?:command|target|path|file|name|value|action|probe|todo|tbd)'
    template = r'<\s*' + token + r'\s*>|(?<![\w$])(?:\[\s*' + token + r'\s*\]|\{\s*' + token + r'\s*\})'
    if (re.search(template, value)
            or len(words) < 2 or not any(word not in ignored for word in words[1:])):
        refuse("non-actionable " + key)
"""

phase_fields = r"""
def live_fields(lines):
    result = {}
    for line in lines:
        key, sep, value = line.partition(":")
        if sep:
            result.setdefault(key.strip(" \t").casefold(), []).append(value.strip(" \t"))
    return result

def budget_field(fields, refuse):
    values = fields.get("scarce resource budget", [])
    if len(values) > 1 or values == [""]:
        refuse("invalid Scarce resource budget")
    return values[0] if values else None
"""

command_rows = r"""
COMMAND_METADATA_TAGS = (
    r"property|scope|expected|claim|coverage|capture|range|omission|acceptance"
    r"|population[_\s-]+definition|population[_\s-]+size|examined[_\s-]+count"
    r"|enumeration[_\s-]+source|paraphrase[_\s-]+control|inversion[_\s-]+control"
    r"|forbidden[_\s-]+instruction[_\s-]+phrases"
)
COMMAND_METADATA_NAMES = {
    "property", "scope", "expected", "claim", "coverage", "capture", "range",
    "omission", "acceptance", "population_definition", "population_size",
    "examined_count", "enumeration_source", "paraphrase_control",
    "inversion_control", "forbidden_instruction_phrases",
}
COMMAND_METADATA_BOUNDARY = re.compile(
    r"\s+[\u2014-]\s+(?=(?:" + COMMAND_METADATA_TAGS + r")\s*[:=])"
    r"|;\s*(?=(?:property|coverage|capture|expected)\s*[:=])",
    re.I,
)
_COMMAND_EM_BOUNDARY = re.compile(
    r"\s+\u2014\s+(?=(?:" + COMMAND_METADATA_TAGS + r")\s*[:=])",
    re.I,
)
_COMMAND_TAIL_SHELL_OP = re.compile(
    r"&&|\|\||(?<![|])\|(?![|])|(?<![&>])&(?![&>])|\$\(|<\(|>\("
)
_COMMAND_TAIL_DASH_BOUNDARY = re.compile(
    r"\s+[\u2014-]\s+(?=(?:" + COMMAND_METADATA_TAGS + r")\s*[:=])",
    re.I,
)
_COMMAND_TAIL_TEMPLATE_ENUMS = {
    "property": "{{structural|behavioral|provenance}}",
    "coverage": "{{full|partial}}",
    "acceptance": "{{free-text|non-textual}}",
}

def _command_top_level(text):
    # Single-pass POSIX-aware quote/expansion nesting scan; avoids shlex desync
    # on nested "${x:-"..."}" / "$(... "...")" / "`...\"...\"`" constructs.
    n = len(text)
    top = [False] * n
    frames = []
    i = 0
    ansi_c = False
    complex_pos = None
    while i < n:
        c = text[i]
        top[i] = not frames
        if frames and frames[-1] == "'":
            if c == "'":
                frames.pop()
            i += 1
            continue
        if frames and frames[-1] == 'd`"':
            if c == "\\" and i + 1 < n and text[i + 1] == '"':
                frames.pop()
                i += 2
                continue
            if c == "\\" and i + 1 < n:
                i += 2
                continue
            i += 1
            continue
        if frames and frames[-1] == "d`":
            if c == "\\" and i + 1 < n:
                nxt = text[i + 1]
                if nxt == '"':
                    frames.append('d`"')
                    i += 2
                    continue
                if nxt == "`" and complex_pos is None:
                    complex_pos = i
                if nxt in ("`", "\\", "$"):
                    i += 2
                    continue
            if c == '"':
                if complex_pos is None:
                    complex_pos = i
            if c == "`":
                frames.pop()
                i += 1
                continue
            if c == "'":
                frames.append("'")
                i += 1
                continue
            if c == "#" and (i == 0 or text[i - 1] in " \t;|&({`"):
                if complex_pos is None:
                    complex_pos = i
            if text[i:i + 4] == "case" and (i == 0 or text[i - 1] in " \t;|&({`") and (i + 4 < n and text[i + 4] in " \t;|&()\"'$"):
                if complex_pos is None:
                    complex_pos = i
            if text[i:i + 2] == "[[" and (i == 0 or text[i - 1] in " \t;|&({`") and (i + 2 < n and text[i + 2] in " \t"):
                if complex_pos is None:
                    complex_pos = i
            if c == "$" and i + 1 < n and text[i + 1] == "'":
                ansi_c = True
                frames.append("'")
                i += 2
                continue
            if c == "$" and i + 1 < n and text[i + 1] in "{(":
                frames.append("${" if text[i + 1] == "{" else "$(")
                i += 2
                continue
            i += 1
            continue
        if frames and frames[-1] == '"':
            if c == "\\" and i + 1 < n:
                i += 2
                continue
            if c == '"':
                frames.pop()
                i += 1
                continue
            if c == "$" and i + 1 < n and text[i + 1] in "{(":
                frames.append("d${" if text[i + 1] == "{" else "$(")
                i += 2
                continue
            if c == "`":
                frames.append("d`")
                i += 1
                continue
            i += 1
            continue
        in_sub = bool(frames and frames[-1] in ("$(", "(", "`"))
        if (not frames or in_sub) and c == "#" and (i == 0 or text[i - 1] in " \t;|&({`"):
            if complex_pos is None:
                complex_pos = i
        if in_sub:
            if text[i:i + 4] == "case" and (i == 0 or text[i - 1] in " \t;|&({`") and (i + 4 < n and text[i + 4] in " \t;|&()\"'$"):
                if complex_pos is None:
                    complex_pos = i
            elif text[i:i + 2] == "[[" and (i == 0 or text[i - 1] in " \t;|&({`") and (i + 2 < n and text[i + 2] in " \t"):
                if complex_pos is None:
                    complex_pos = i
        if c == "\\" and i + 1 < n:
            if frames and frames[-1] == "`" and text[i + 1] == "`" and complex_pos is None:
                complex_pos = i
            i += 2
            continue
        if c == "$" and i + 1 < n and text[i + 1] == "'":
            ansi_c = True
            frames.append("'")
            i += 2
            continue
        if c == "'" and not (frames and frames[-1] == "d${"):
            frames.append("'")
            i += 1
            continue
        if c == '"':
            frames.append('"')
            i += 1
            continue
        if c == "$" and i + 1 < n and text[i + 1] in "{(":
            frames.append("${" if text[i + 1] == "{" else "$(")
            i += 2
            continue
        if c == "`":
            if frames and frames[-1] == "`":
                frames.pop()
            else:
                frames.append("`")
            i += 1
            continue
        if c == "}" and frames and frames[-1] in ("${", "d${"):
            frames.pop()
            i += 1
            continue
        if c == "(" and frames and frames[-1] in ("$(", "("):
            frames.append("(")
            i += 1
            continue
        if c == ")" and frames and frames[-1] in ("$(", "("):
            frames.pop()
            i += 1
            continue
        if c == ")" and not (frames and frames[-1] in ("$(", "(")):
            if complex_pos is None:
                complex_pos = i
        i += 1
    return top, (not frames), ansi_c, complex_pos

def _validate_command_tail(tail, refuse):
    # Every semicolon-separated segment in a metadata tail must be a supported
    # tag declaration with no shell control operators or nested metadata dashes.
    if _COMMAND_TAIL_DASH_BOUNDARY.search(tail) or "\u2014" in tail:
        refuse("ambiguous command metadata boundary")
    for raw_seg in tail.split(";"):
        seg = raw_seg.strip()
        if not seg:
            continue
        m = re.match(r"^([A-Za-z][A-Za-z0-9_ -]*?)\s*([:=])\s*(.*)$", seg)
        if not m:
            refuse("ambiguous command metadata segment")
        norm = re.sub(r"[-\s]+", "_", m.group(1).casefold())
        if norm not in COMMAND_METADATA_NAMES:
            refuse("ambiguous command metadata field: " + m.group(1))
        val = m.group(3).strip()
        if val != _COMMAND_TAIL_TEMPLATE_ENUMS.get(norm):
            if _COMMAND_TAIL_SHELL_OP.search(val):
                refuse("ambiguous command metadata boundary")

def split_command_row(item, refuse=None):
    # Split only at a top-level boundary introducing a supported metadata tag.
    # Canonical em-dash boundaries take precedence over ASCII dash/semicolon.
    top, item_balanced, item_ansi_c, complex_pos = _command_top_level(item)
    if item_ansi_c and refuse is not None:
        refuse("unresolved command quoting before evidence tags")
    em_matches = [m for m in _COMMAND_EM_BOUNDARY.finditer(item) if top[m.start()]]
    all_matches = list(COMMAND_METADATA_BOUNDARY.finditer(item))
    top_matches = [m for m in all_matches if top[m.start()]]
    if refuse is not None and complex_pos is not None:
        if any((not top[m.start()]) and m.start() > complex_pos for m in all_matches):
            refuse("unresolved command quoting before evidence tags")
    if len(em_matches) > 1:
        if refuse is not None:
            refuse("ambiguous command metadata boundary")
        return item, ""
    chosen = em_matches[0] if em_matches else (top_matches[0] if top_matches else None)
    if chosen is not None:
        command = item[:chosen.start()]
        tail = item[chosen.end():]
        _, cmd_balanced, cmd_ansi_c, _ = _command_top_level(command)
        if not cmd_balanced or cmd_ansi_c:
            if refuse is not None:
                refuse("unresolved command quoting before evidence tags")
            return item, ""
        if refuse is not None:
            _validate_command_tail(tail, refuse)
        return command, tail
    if all_matches and refuse is not None:
        if not item_balanced or item_ansi_c:
            refuse("unresolved command quoting before evidence tags")
    return item, ""
"""

claims = r"""
def protocol_claim(line):
    # Negative evidence only. Never confer completion from a payload.
    match = re.fullmatch(
        r"((?:AUDIT|ANDON|FAILURE)_HANDOFF|AUDIT_COMPLETE|IMPLEMENTAUDIT_RUN_COMPLETE)"
        r"(?:[ :][^\x00-\x08\x0a-\x1f\xa0]*)?", line.strip(" \t"))
    return match[1] if match else None
"""

START = "# BEGIN generated record syntax (scripts/record-syntax.py)"
END = "# END generated record syntax"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    stale = []
    for path, parts in TARGETS.items():
        content = path.read_bytes().decode("utf-8")
        if content.count(START) != 1 or content.count(END) != 1:
            raise SystemExit(f"missing or duplicate syntax projection in {path}")
        before, rest = content.split(START)
        current, after = rest.split(END)
        expected = "\n".join(globals()[part] for part in parts)
        if current != expected:
            if args.write:
                path.write_bytes((before + START + expected + END + after).encode())
            else:
                stale.append(str(path.relative_to(ROOT)))
    if stale:
        raise SystemExit("stale record syntax: " + ", ".join(stale))


if __name__ == "__main__":
    main()
