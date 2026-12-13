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
    r"\s+(?P<delim>[\u2014-])\s+(?=(?:" + COMMAND_METADATA_TAGS + r")\s*[:=])"
    r"|(?P<semi>;)\s*(?=(?:property|coverage|capture|expected)\s*[:=])",
    re.I,
)
_COMMAND_EM_BOUNDARY = re.compile(
    r"\s+(?P<delim>\u2014)\s+(?=(?:" + COMMAND_METADATA_TAGS + r")\s*[:=])",
    re.I,
)
_COMMAND_TAIL_SHELL_OP = re.compile(
    r">>|<<|<>|>&|&&|\|\||(?<![|])\|(?![|])|&>|(?<![&>])&(?![&>])|\$\(|<\(|>\("
    r"|[<>](?!=)(?=[ \t]*[^\s=])"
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
_SIMPLE_CMDSUB_CHARS = set(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_./:-"
)
_MD_CODE_FORBIDDEN = set("\"'\\$`#;\u2014")

def _command_top_level(text):
    # Bounded declarative command scanner (no open-world POSIX/bash sublanguage
    # simulation): tracks single quotes, double quotes with POSIX escapes, flat
    # scalar/indexed ${...} without nested quotes/escapes/substitutions, single-
    # word $(...) for local-class diagnostic parity, and inert index-0 Markdown
    # inline-code spans. Unsupported nested/compound/backtick/ANSI-C/comment-
    # quote constructs set opaque=True and fail closed.
    n = len(text)
    top = [False] * n
    frames = []
    i = 0
    opaque = False
    hash_pos = None
    param_len = 0
    cmdsub_len = 0
    while i < n:
        c = text[i]
        top[i] = not frames
        if frames and frames[-1] == "'":
            if c == "'":
                frames.pop()
            i += 1
            continue
        if frames and frames[-1] == "${":
            if c == "}":
                if param_len == 0:
                    opaque = True
                frames.pop()
                i += 1
                continue
            if c in "\"'$\\`\u2014":
                opaque = True
            param_len += 1
            i += 1
            continue
        if frames and frames[-1] == "$(":
            if c == ")":
                if cmdsub_len == 0:
                    opaque = True
                frames.pop()
                i += 1
                continue
            if c not in _SIMPLE_CMDSUB_CHARS:
                opaque = True
            cmdsub_len += 1
            i += 1
            continue
        if frames and frames[-1] == '"':
            if c == "\\":
                if i + 1 < n:
                    i += 2
                    continue
                opaque = True
                i += 1
                continue
            if c == '"':
                frames.pop()
                i += 1
                continue
            if c == "$" and i + 1 < n and text[i + 1] == "{":
                frames.append("${")
                param_len = 0
                i += 2
                continue
            if c == "$" and i + 1 < n and text[i + 1] == "(":
                frames.append("$(")
                cmdsub_len = 0
                i += 2
                continue
            if c == "`":
                opaque = True
                i += 1
                continue
            i += 1
            continue
        if hash_pos is not None:
            if c in "\"'\\`":
                opaque = True
            elif c == "$" and i + 1 < n and text[i + 1] in "('":
                opaque = True
        if c == "#" and (i == 0 or (top[i - 1] and text[i - 1] in " \t;|&()<>")):
            if hash_pos is None:
                hash_pos = i
            i += 1
            continue
        if c == "\\":
            if i + 1 < n:
                i += 2
                continue
            opaque = True
            i += 1
            continue
        if c == "$" and i + 1 < n and text[i + 1] == "'":
            opaque = True
            i += 2
            continue
        if c == "'":
            frames.append("'")
            i += 1
            continue
        if c == '"':
            frames.append('"')
            i += 1
            continue
        if c == "$" and i + 1 < n and text[i + 1] == "{":
            frames.append("${")
            param_len = 0
            i += 2
            continue
        if c == "$" and i + 1 < n and text[i + 1] == "(":
            frames.append("$(")
            cmdsub_len = 0
            i += 2
            continue
        if c == "`":
            if i == 0:
                j = text.find("`", 1)
                if (j > 1 and (j + 1 == n or text[j + 1] in " \t;")
                        and not any(ch in _MD_CODE_FORBIDDEN for ch in text[1:j])
                        and not COMMAND_METADATA_BOUNDARY.search(text[1:j])):
                    top[0] = False
                    i = j + 1
                    continue
            opaque = True
            i += 1
            continue
        i += 1
    return top, (not frames), opaque, hash_pos

def _match_split_pos(m, top):
    dpos = m.start("delim") if ("delim" in m.re.groupindex and m.start("delim") >= 0) else m.start()
    if not top[dpos]:
        return None
    pos = m.start()
    while pos < dpos and not top[pos]:
        pos += 1
    if dpos > m.start() and pos == dpos:
        return -1
    return pos

def _validate_command_tail(tail, refuse):
    # Every semicolon-separated segment in a metadata tail must be a supported
    # tag declaration with no shell control operators or nested metadata dashes.
    if _COMMAND_TAIL_DASH_BOUNDARY.search(tail):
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
            operators = val.replace("<run-root>/", "ROOT/")
            if norm != "capture":
                operators = re.sub(r"(?<=\d)[ \t]+[<>][ \t]+(?=\d)", " ", operators)
            if _COMMAND_TAIL_SHELL_OP.search(operators):
                refuse("ambiguous command metadata boundary")

def mandatory_commands(lines):
    # A new section owns no continuation until it supplies a bullet.
    active = False
    current = None
    for line in lines:
        text = line.strip()
        heading = re.match(r"^##\s+", text)
        if heading or text == "---":
            if current is not None:
                yield current
            current = None
            active = bool(heading and re.match(r"^##\s+Mandatory commands\b", text, re.I))
        elif active and text.startswith("-"):
            if current is not None:
                yield current
            current = text[1:].strip()
        elif active and current is not None and text and line[:1].isspace():
            current += " " + text
    if current is not None:
        yield current

def declared_capture(value):
    # Metadata is a literal path with at most one enclosing pair. A quote
    # inside the pair (including a final apostrophe) belongs to the name.
    if len(value) >= 2 and value[0] in "'\"\x60" and value[-1] == value[0]:
        return value[1:-1]
    return value

def split_command_row(item, refuse):
    # Split only at a top-level boundary introducing a supported metadata tag.
    # Canonical em-dash boundaries take precedence over ASCII dash/semicolon.
    if not callable(refuse):
        raise TypeError("command row requires a refusal handler")
    top, item_balanced, item_opaque, hash_pos = _command_top_level(item)
    em_matches = []
    for m in _COMMAND_EM_BOUNDARY.finditer(item):
        sp = _match_split_pos(m, top)
        if sp == -1:
            refuse("ambiguous command metadata boundary")
        elif sp is not None and sp >= 0:
            em_matches.append((sp, m))
    all_matches = list(COMMAND_METADATA_BOUNDARY.finditer(item))
    top_matches = []
    for m in all_matches:
        sp = _match_split_pos(m, top)
        if sp == -1:
            refuse("ambiguous command metadata boundary")
        elif sp is not None and sp >= 0:
            top_matches.append((sp, m))
    if len(em_matches) > 1:
        refuse("ambiguous command metadata boundary")
    chosen_pair = em_matches[0] if em_matches else (top_matches[0] if top_matches else None)
    if chosen_pair is not None:
        split_pos, chosen = chosen_pair
        command = item[:split_pos]
        tail = item[chosen.end():]
        cmd_top, cmd_balanced, cmd_opaque, cmd_hash = _command_top_level(command)
        if not cmd_balanced or cmd_opaque:
            refuse("unresolved command quoting before evidence tags")
        if cmd_hash is not None:
            if any((not cmd_top[m.start()]) and m.start() > cmd_hash for m in COMMAND_METADATA_BOUNDARY.finditer(command)):
                refuse("unresolved command quoting before evidence tags")
            if re.search(r"(?:^|;)\s*coverage\s*:", tail, re.I):
                refuse("full capture requires direct redirection or the first tee without competing redirections")
            refuse("command metadata hidden by comment")
        _validate_command_tail(tail, refuse)
        return command, tail
    if item_opaque or (all_matches and not item_balanced):
        refuse("unresolved command quoting before evidence tags")
    if hash_pos is not None and any(m.start() > hash_pos for m in all_matches):
        refuse("unresolved command quoting before evidence tags")
    if hash_pos is not None and not item[:hash_pos].strip():
        refuse("comment cannot supply a mandatory command")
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
