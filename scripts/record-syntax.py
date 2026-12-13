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
import shlex

COMMAND_METADATA_TAGS = (
    r"property|scope|expected|claim|coverage|capture|range|omission|acceptance"
    r"|population[_\s-]+definition|population[_\s-]+size|examined[_\s-]+count"
    r"|enumeration[_\s-]+source|paraphrase[_\s-]+control|inversion[_\s-]+control"
    r"|forbidden[_\s-]+instruction[_\s-]+phrases"
)
COMMAND_METADATA_BOUNDARY = re.compile(
    r"\s+[\u2014-]\s+(?=(?:" + COMMAND_METADATA_TAGS + r")\s*[:=])"
    r"|;\s*(?=(?:property|coverage|capture|expected)\s*[:=])",
    re.I,
)

def split_command_row(item, refuse=None):
    # Split only at an unquoted boundary introducing a supported metadata tag.
    # Literal dashes followed by unknown words or assignments remain command data.
    saw_boundary = False
    for boundary in COMMAND_METADATA_BOUNDARY.finditer(item):
        saw_boundary = True
        command = item[:boundary.start()]
        try:
            shlex.split(command)
        except ValueError:
            continue
        return command, item[boundary.end():]
    if saw_boundary and refuse is not None:
        try:
            shlex.split(item)
        except ValueError:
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
