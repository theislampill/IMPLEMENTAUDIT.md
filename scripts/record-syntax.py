"""Emit only pure record interpretation into separately transported readers.

No file access, identity, custody or decision is shared by the projections.
Physical reads, authorization and the R-0023 oracles stay with their owners.
"""
import argparse
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/implementaudit/scripts"
TARGETS = {
    SKILL / "validate-run-root.sh": ("declarations", "report_records", "andon", "tables", "roadmap", "actions", "phase_fields", "command_rows", "claims"),
    SKILL / "claim-run-rotation.py": ("declarations", "tables", "actions"),
    SKILL / "validate-phase.sh": ("declarations", "tables", "roadmap", "phase_fields", "command_rows"),
    SKILL / "check-closure-surface.sh": ("declarations", "report_records"),
    SKILL / "check-authorization-binding.sh": ("declarations", "phase_fields"),
    ROOT / "scripts/check-cold-review-contract.sh": ("declarations", "andon"),
    ROOT / "scripts/check-marker-order.sh": ("declarations", "claims"),
}

declarations = r"""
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
"""

report_records = r"""
_REPORT_ROW = (
    r"\s*(?:claim|blocker|resource-exhausted|residual|reanchor-finding|external-mutation-record"
    r"|external-authorization-grant|external-evidence|artifact-identity|collision-receipt"
    r"|publication-identity|mutation-return)\s*:.*\|\s*[A-Za-z][A-Za-z0-9_ -]*:\s*\S")
_REPORT_FIELD = (
    r"\s*(?:(?:AUDIT_START_ANCHOR|AUDIT_VERIFY_ANCHOR|REANCHOR_DISPOSITION|REANCHOR_EVIDENCE"
    r"|equivalent_config_attempts|stochasticity_budget(?:_anchor|_path)?|terminal_qualification)\s*:"
    r"|re_verified\s*/\s*\(\s*re_verified\s*\+\s*trust_prior\s*\)\s*=)\s*\S")
def report_record(line):
    # A complete record line of a closure report counts in a code block
    # too. Every other line there, such as a quoted log, is text.
    return bool(re.match(_REPORT_ROW,line,re.I) or re.match(_REPORT_FIELD,line))
"""

andon = r"""
def andon_cells(line):
    # A decision row must have two complete borders. Keep every interior
    # column, including empty cells. Data never selects its own layout.
    # An escaped pipe is text of its cell.
    row = line.strip()
    if not row.startswith("|") or not re.search(r"(?<!\\)\|$",row) or len(row)<2:
        return None
    return [cell.strip() for cell in re.split(r"(?<!\\)\|",row[1:-1])]

def andon_header(cells):
    if not cells or cells[0]!="#":
        return None
    names=tuple(cell.lower() for cell in cells)
    modern=("#","occ","phase","class","abnormality")
    tail=("countermeasure","rerun evidence","outcome")
    if names in (modern, modern+tail, ("#",)+modern[2:]+tail):
        return names
    return None
"""

tables = r"""
def record_cells(line, padding=" \t\x60"):
    # An escaped pipe is text of its cell and keeps its spelling.
    return [cell.strip(padding) for cell in re.split(r"(?<!\\)\|",line.strip(" \t"))[1:-1]]

def phase_header(cells):
    names = [cell.casefold() for cell in cells]
    return names[:1] == ["phase"] or names[:2] == ["#", "phase"]

def phase_value(value):
    # Record padding is not part of a phase number. Never apply this
    # interpretation to a physical filename, Status or occurrence ID.
    return re.sub(r"^[\s\x60]+|[\s\x60]+$", "", value)

def phase_selector(token):
    # Classify the whole selector before filtering for numbered work.
    # Non-numeric prephase names are not mandatory file references.
    if re.fullmatch(r"[1-9][0-9]*", token):
        return token
    if token.isnumeric() or re.fullmatch(r"[+-]?\d+(?:\.\d+)?", token):
        raise ValueError("unsupported phase identity")
    return None

def phase_number(cells):
    # Both supported header shapes put the identity first. A later #
    # column is ordinary metadata, never a second identity selector.
    token = phase_value(next(iter(cells), ""))
    phase_selector(token)
    return token

_PHASE_EDGE = r"[\s\x60*_\x22\x27\u2018\u2019\u201c\u201d]*"
_PHASE_NAME = re.compile(_PHASE_EDGE + r"(?:(?:phases[/\\])?(phase)[\s_-]*" + _PHASE_EDGE + r")?(\d+)(\.\d)?", re.I)

def phase_named(value, heading=False):
    # The phase that a Phase cell, a "Phase:" line or a heading names: the
    # number at its beginning, also behind "phase" and in bold type,
    # backticks or quotation marks. The rest is free text. Every other cell
    # is a prephase name.
    match = _PHASE_NAME.match(value)
    if match and (match[1] or not heading):
        if re.fullmatch(r"[1-9][0-9]*", match[2]) and not match[3]:
            return match[2]
        if match[1] and not heading:
            return None
        raise ValueError("unsupported phase identity")
    return None if heading else phase_selector(phase_value(value))

def phase_identity(lines, number, required=True):
    # Consume only live lines selected by this physical reader. A title and
    # a label must agree even when one valid label is present. A heading
    # below level 1 can name the phase; about another one it is plain text.
    seen = False
    for line in lines:
        label = re.match(r"^\s*[*_]{0,3}Phase[*_]{0,3}\s*:(.*)$", line, re.I)
        title = None if label else re.match(r"^\s*(#{1,6})\s+(.*)$", line)
        if not label and not title:
            continue
        below = bool(title and len(title[1]) > 1)
        try:
            value = phase_named(label[1] if label else title[2], heading=not label)
        except ValueError:
            if not below:
                raise
            continue
        if value is not None:
            if value == number:
                seen = True
            elif not below:
                return False
    return seen or not required

def phase_member(relative):
    # Preserve the actual spelling for reads and digest binding.
    components = [os.path.normcase(part) for part in relative.split("/")]
    if len(components) == 2 and components[0] == "phases":
        match = re.fullmatch(r"phase-(.+)\.md", components[1])
        if match:
            return phase_selector(match[1])
    return None
"""

roadmap = r"""
def roadmap_lines(lines):
    # A blank can precede another numbered row or a new table.
    gap=False
    for line in lines:
        if not line.strip():
            gap=True
            continue
        if gap and not re.match(r"^[ \t]*\|[ \t\x60]*[0-9]",line):yield ""
        gap=False
        yield line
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
    words = re.findall(r'[a-z0-9]+|[^\W_a-z0-9]+', value)
    # Many scripts put no space between words. There a longer run of
    # letters outside ASCII is a phrase.
    phrase = re.search(r'[^\W\d_\x00-\x7f]{4,}', value)
    # Recognized placeholders remain unresolved inside paths or with suffixes.
    # Indexed expressions, parameterized tests and shell variables stay literal.
    token = r'(?:command|target|path|file|name|value|action|probe|todo|tbd)'
    # A Markdown link such as [file](phases/phase-1.md) names its target.
    template = r'<\s*' + token + r'\s*>|(?<![\w$])(?:\[\s*' + token + r'\s*\](?!\()|\{\s*' + token + r'\s*\})'
    if (re.search(template, value) or not phrase and (
            len(words) < 2 or not any(word not in ignored for word in words[1:]))):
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
_COMMAND_TAIL_DASH_BOUNDARY = re.compile(
    r"\s+[\u2014-]\s+(?=(?:" + COMMAND_METADATA_TAGS + r")\s*[:=])",
    re.I,
)
_COMMAND_TAIL_TEMPLATE_ENUMS = {
    "property": "{{structural|behavioral|provenance}}",
    "coverage": "{{full|partial}}",
    "acceptance": "{{free-text|non-textual}}",
}
_QUOTED_CAPTURE = re.compile(r"\s*capture:\s*(['\"\x60])", re.I)
_CAPTURE_CLOSE = {"'": re.compile(r"(?<!\w)'|'(?!\w)"), '"': re.compile('"'), "\x60": re.compile("\x60")}
_HIDDEN_FIELD = re.compile(r";\s*(?:" + COMMAND_METADATA_TAGS + r")\s*[:=]", re.I)
_FIELD_END = re.compile(r"\s*(?=;|$)")
_BOUNDARY_ERROR = "ambiguous command metadata boundary"
_EVIDENCE_TAG = re.compile(r"(?:property|coverage|capture|expected)\s*[:=]", re.I)
_QUOTE_ERROR = "unresolved command quoting before evidence tags"
variable = "\x00"
_ASSIGN = re.compile(r"[A-Za-z_]\w*(?:\[[a-zA-Z0-9_ +*/%-]+\])?\+?=")
_IO = re.compile(r"&>>?|(?:[0-9]+|\{[a-zA-Z_]\w*\})?(?:<<<|<<-?|[<>]&|>>|<>|>\||>|<)")
_CONTROL = re.compile(r"&&|\|\||\|&|[&;|()]")
_PARAM = re.compile(r"\$(?:[a-zA-Z_]\w*|[0-9*@#?$!-]|\{[^}'\x60\"$\\\u2014]+\}|\([a-zA-Z0-9_./:-]+\))")
_SCALAR = re.compile(r"\$(?:[a-zA-Z_]\w*|[0-9*#?$!-]|\{(?:[a-zA-Z_]\w*|[0-9]+|\*)(?::?[-+=?][^{}]*)?\})")

class Lexeme(str):
    # Value is never used to infer kind. Keep exact spelling and half-open
    # source offsets even for empty strings, mixed quoting and fd prefixes.
    def __new__(cls, source, start, end, kind, value=None):
        raw = source[start:end]
        token = super().__new__(cls, raw if value is None else value)
        token.start, token.end, token.raw, token.kind = start, end, raw, kind
        token.unstable = token.substitution = token.assignment = False
        return token

def _segments(tail):
    # The one owner of field extent. A quoted capture value is one file
    # name and its text is data. It closes at its first matching quote; an
    # apostrophe inside a word is data too. Only blanks may separate the
    # closing quote from the field end. A name that holds an apostrophe
    # has a second reading in which a quote is stray. It then holds no
    # separator followed by a field label, so both readings have the same
    # fields. Anything else leaves the extent undecided: quoted is None.
    cursor = 0
    while cursor < len(tail):
        opened = _QUOTED_CAPTURE.match(tail, cursor)
        close = opened and _CAPTURE_CLOSE[opened[1]].search(tail, opened.end())
        ended = close and _FIELD_END.match(tail, close.end())
        if (ended and opened[1] in tail[opened.end():close.start()]
                and (_HIDDEN_FIELD.search(tail, opened.end(), close.start())
                     or re.search(r"[&|<>]|\$\(", tail[opened.end():close.start()]))):
            ended = None
        end = ended.end() if ended else tail.find(";", cursor)
        if end == -1:
            end = len(tail)
        yield cursor, end, bool(ended) if ended or not opened else None
        cursor = end + 1

# Classified shells/keywords/launchers (complementing `options`, `_SHELL`, `_INTERPRETER`)
# and external action/goal words that must never pair with an apostrophe-exposed unquoted `—`.
_APOSTROPHE_CLASSIFIED_PRODUCERS = frozenset(
    "pwsh powershell cmd publish deploy release eval exec xargs nohup timeout builtin "
    "source . if then else while until for case coproc nice ionice stdbuf setsid "
    "chrt taskset flock doas busybox".split()
)
_APOSTROPHE_ACTION_WORDS = frozenset(
    "publish deploy release upload push apply send-email delete destroy merge tag install".split()
)
_TAG_STAGE = re.compile(r"(?:" + COMMAND_METADATA_TAGS + r")\s*:", re.I)
# Text that the command reading could run, expand or redirect.
_RUNS = re.compile(r"[;|&()<>$\x60\\#*?\[{]")
def _canonical(item, start):
    # Every canonical separator in a legacy tail is a candidate. Its
    # command reading decides whether it is live, by shell quoting. The
    # field extent of this provisional tail does not: a quote in an
    # earlier value can open a capture there and hide the separator.
    # Each candidate maps to the opening quote of the decided quoted
    # capture name that holds it, if one does.
    tail, found = item[start:], {}
    for left, right, quoted in _segments(tail):
        name = start + _QUOTED_CAPTURE.match(tail, left).end() - 1 if quoted else None
        for candidate in _COMMAND_EM_BOUNDARY.finditer(tail, left, right):
            found[start + candidate.start("delim")] = name
    return found

def _tokens(item, refuse):
    # The first live ASCII or semicolon boundary owns the row unless a
    # canonical separator after it is live in the command reading.
    parts, fallback, canonical, superseded, fallback_declares = [], None, None, False, False
    names, opened_names, named = (), set(), False
    i, n = 0, len(item)
    if any(ord(c) < 32 and c != "\t" for c in item):
        refuse(_QUOTE_ERROR)
    if item.startswith("\x60"):
        stop = item.find("\x60", 1)
        if (stop < 2 or not item[1:stop].strip() or not re.fullmatch(r"[\w./:=+@% -]+", item[1:stop])
                or item[stop+1:stop+2] not in ("", " ", "\t", ";")):
            refuse(_QUOTE_ERROR)
        # Blank just the two display delimiters in the lexical view.
        # Every token still indexes the original row at the same offsets.
        item = " " + item[1:stop] + " " + item[stop+1:]
    while i < n:
        if named and i > max(canonical):
            # Every candidate was text of a capture name and none is left.
            # The first boundary owns the row. Its tail is field text.
            return fallback
        boundary = COMMAND_METADATA_BOUNDARY.match(item, i)
        if boundary:
            declares = bool(_EVIDENCE_TAG.match(item, boundary.end()))
            if fallback is None:
                canonical = boundary["delim"] != "\u2014" and _canonical(item, boundary.end())
                if not canonical:
                    return parts, i, boundary.end()
                fallback, superseded, fallback_declares = (parts[:], i, boundary.end()), declares, declares
                names = set(canonical.values()) - {None}
                named = None not in canonical.values()
            elif boundary.start("delim") in canonical:
                name = canonical[boundary.start("delim")]
                tail_parts = parts[len(fallback[0]):]
                ran_before = any(
                    (t.kind == "stop" and t.raw != ";") or t.kind == "io" or t.substitution
                    for t in tail_parts
                )
                has_semi = any(t.kind == "stop" and t.raw == ";" for t in tail_parts)
                same_stage_split = (
                    name is not None
                    and not has_semi
                    and sum(1 for t in tail_parts if t.kind == "word" and t.end > name) > 1
                )
                untagged_tail_stage = False
                if name is not None and has_semi:
                    stages_after, cur = [], []
                    for t in tail_parts:
                        if t.kind == "stop" and t.raw == ";":
                            stages_after.append(cur)
                            cur = []
                        else:
                            cur.append(t)
                    stages_after.append(cur)
                    for st in stages_after[1:]:
                        if not st or not _TAG_STAGE.match(item, st[0].start):
                            untagged_tail_stage = True
                            break
                classified_producer = False
                if name is not None and fallback[0]:
                    for tok in fallback[0]:
                        if tok.kind == "word" and not tok.assignment:
                            if tok.unstable or tok.substitution or variable in tok:
                                classified_producer = True
                                break
                            base_exe = re.sub(r"\.exe$", "", tok.rsplit("/", 1)[-1].rsplit("\\", 1)[-1].lower())
                            base_exe = {"mvnw": "mvn", "gradlew": "gradle", "gmake": "make"}.get(base_exe, base_exe)
                            if (base_exe in options or base_exe in _APOSTROPHE_CLASSIFIED_PRODUCERS
                                    or _INTERPRETER.fullmatch(base_exe) or base_exe in _SHELL):
                                classified_producer = True
                                break
                action_in_tail = (
                    name is not None
                    and any(
                        t.kind == "word" and (
                            t.lower() in _APOSTROPHE_ACTION_WORDS
                            or t.lower().split(":")[-1] in _APOSTROPHE_ACTION_WORDS
                        )
                        for t in tail_parts
                    )
                )
                if (name is None or name not in opened_names or ran_before
                        or same_stage_split or not fallback_declares
                        or untagged_tail_stage or classified_producer or action_in_tail
                        or _RUNS.search(item, name + 1, i)):
                    # Superseded text is command text. A row cannot both state
                    # an evidence contract there and replace it after the
                    # separator. A capture name is such a statement, and its
                    # opening quote must keep that same role in command lexing.
                    if superseded or name is not None:
                        refuse(_BOUNDARY_ERROR)
                    return parts, i, boundary.end()
                # The separator is text of a quoted capture name whose opening
                # quote opened in command lexing, with nothing runnable before it.
            else:
                superseded |= declares
        if item[i] in " \t":
            while i < n and item[i] in " \t":
                i += 1
            continue
        if item[i] == "#":
            if named:
                # The command reading ends here, so no later separator is live.
                return fallback
            hidden = COMMAND_METADATA_BOUNDARY.search(item, i)
            comment = item[i:hidden.start() if hidden else n]
            # A hidden boundary can interrupt a parameter. Consume complete
            # expansions with the word grammar, without promoting any of
            # the comment to live syntax (including an apparent status).
            for pos, char in enumerate(comment):
                if char in "'\"\x60\\" or (char == "$" and comment[pos+1:pos+2] in ("{", "(")
                                           and not _PARAM.match(comment, pos)):
                    refuse(_QUOTE_ERROR)
            if hidden:
                if re.search(r"(?:^|;)\s*coverage\s*:", item[hidden.end():], re.I):
                    refuse("full capture requires direct redirection or the first tee without competing redirections")
                refuse("command metadata hidden by comment")
            if not parts:
                refuse("comment cannot supply a mandatory command")
            break
        op = None if item.startswith("<run-root>/", i) else _IO.match(item, i)
        control = None if op else _CONTROL.match(item, i)
        if op or control:
            end = (op or control).end()
            parts.append(Lexeme(item, i, end, "io" if op else "stop"))
            i = end
            continue
        start, literal, quote = i, [], ""
        unstable = substitution = False
        assignment = _ASSIGN.match(item, i)
        if assignment:
            literal.append(assignment[0])
            i = assignment.end()
        while i < n:
            c = item[i]
            if not quote and i == start and item.startswith("<run-root>/", i):
                literal.append("<run-root>/")
                i += len("<run-root>/")
                continue
            if not quote and c in " \t;|&()<>":
                break
            i += 1
            if quote == c:
                quote = ""
            elif quote == "'":
                literal.append(c)
            elif c == "\\":
                if i == n:
                    refuse(_QUOTE_ERROR)
                if quote and item[i] not in '\\$"\x60':
                    literal.append(c)
                if not quote and (sep := COMMAND_METADATA_BOUNDARY.match(item, i)) and sep.start("delim") == i+1:
                    refuse(_BOUNDARY_ERROR)
                literal.append(item[i])
                i += 1
            elif not quote and c in "'\"":
                quote = c
                if i - 1 in names:
                    opened_names.add(i - 1)
            elif c == "\x60" and not quote and i - 1 in names:
                quote = c
                opened_names.add(i - 1)
            elif c == "\x60":
                refuse(_QUOTE_ERROR)
            elif c == "$":
                param = _PARAM.match(item, i-1)
                if param:
                    substitution |= param[0].startswith("$(")
                    unstable |= not quote or not _SCALAR.fullmatch(param[0])
                    literal.append(variable)
                    i = param.end()
                elif item[i:i+1] in ("{", "(", "[") or not quote and item[i:i+1] in ("'", '"'):
                    refuse(_QUOTE_ERROR)
                else:
                    literal.append(c)
            else:
                unstable |= not quote and (c in "*?{[" or c == "~" and i == start+1)
                literal.append(c)
        if quote:
            if named:
                # The command reading cannot end at any separator that
                # follows an open quote, so none of them is live.
                return fallback
            refuse(_QUOTE_ERROR)
        word = Lexeme(item, start, i, "word", "".join(literal))
        word.assignment = bool(assignment)
        word.unstable, word.substitution = unstable, substitution
        parts.append(word)
    return fallback or (parts, n, n)

# Text consists of literal runs, path placeholders, quoted literal spans
# and numeric comparisons. Only exact template alternatives may contain
# bare pipes. Parentheses in explanatory text are ordinary punctuation.
_TEXT_ATOM = re.compile(
    r'(?P<comparison>(?<!\S)[+-]?[0-9]+(?:\.[0-9]+)?[ \t]+[<>]=?[ \t]+[+-]?[0-9]+(?:\.[0-9]+)?(?!\S))|<run-root>/|'
    r'"(?:[^"$\\]|\\.|\$(?!\())*"|(?<!\w)\'[^\']*\'|\'[^\'<>&|$]*\'|\\[^<>&|$]|[^\s<>&|$\'"\\]+|[ \t]+|\$(?!\()|[\'"]|\\$')
def _metadata(tail, refuse, receiving):
    fields = {}
    # A whole quoted path may contain literal separators. Do not let
    # punctuation in prose (e.g. an apostrophe) swallow a later field.
    for cursor, end, quoted in _segments(tail):
        segment = tail[cursor:end]
        if quoted is None or not quoted and _COMMAND_TAIL_DASH_BOUNDARY.search(segment):
            refuse(_BOUNDARY_ERROR)
        segment = segment.strip()
        if not segment:
            refuse("ambiguous command metadata segment")
        m = re.fullmatch(r"([A-Za-z][A-Za-z0-9_ -]*?)\s*([:=])\s*(.*)", segment)
        if not m:
            refuse("ambiguous command metadata segment")
        name, sep, value = m.groups()
        key = re.sub(r"[-\s]+", "_", name.casefold())
        if key not in COMMAND_METADATA_NAMES:
            refuse("ambiguous command metadata field: " + name)
        if not quoted and value != _COMMAND_TAIL_TEMPLATE_ENUMS.get(key):
            pos = 0
            while pos < len(value):
                token = _TEXT_ATOM.match(value, pos)
                if not token or key == "capture" and token.lastgroup == "comparison":
                    refuse(_BOUNDARY_ERROR)
                pos = token.end()
        if sep != ":" or m.start(2) != len(name) or name.casefold() != key:
            refuse("malformed command metadata field" if receiving else
                   f"malformed evidence field `{name}{sep}`; use `{key}: <value>`")
        if key in fields:
            refuse("duplicate " + key if receiving else
                   f"duplicate evidence field `{key}:` in row: {tail}")
        fields[key] = value
    # Whole-tail POSIX quote parity check: an unmatched quote in an earlier
    # segment cannot flip quoting so that a shell operator or command
    # substitution in a later segment looks quoted per-field while unquoted
    # across the metadata tail.
    q = None
    for cursor, end, quoted in _segments(tail):
        seg = tail[cursor:end]
        m = re.fullmatch(r"([A-Za-z][A-Za-z0-9_ -]*?)\s*([:=])\s*(.*)", seg.strip())
        key = re.sub(r"[-\s]+", "_", m[1].casefold())
        val = m[3]
        if not quoted and val == _COMMAND_TAIL_TEMPLATE_ENUMS.get(key):
            continue
        pos = 0
        while pos < len(val):
            if q is None:
                c_match = _TEXT_ATOM.match(val, pos)
                if c_match and c_match.lastgroup == "comparison":
                    pos = c_match.end()
                    continue
                if val.startswith("<run-root>/", pos):
                    pos += 11
                    continue
                ch = val[pos]
                if ch == "\\":
                    if pos + 1 < len(val) and val[pos + 1] in "<>&|$":
                        refuse(_BOUNDARY_ERROR)
                    pos += 2 if pos + 1 < len(val) else 1
                elif ch in "'\"":
                    q = ch
                    pos += 1
                elif ch in "<>&|" or val.startswith("$(", pos):
                    refuse(_BOUNDARY_ERROR)
                else:
                    pos += 1
            elif q == "'":
                if val[pos] == "'":
                    q = None
                pos += 1
            else:
                ch = val[pos]
                if ch == "\\":
                    pos += 2 if pos + 1 < len(val) else 1
                elif ch == '"':
                    q = None
                    pos += 1
                elif val.startswith("$(", pos):
                    refuse(_BOUNDARY_ERROR)
                else:
                    pos += 1
    return fields

# Options before the executable or action. Preserve case in option names.
options = {
    "env": ("- -i --ignore-environment", "-u --unset -C --chdir"),
    "time": ("-p -a -v --verbose --append --portability", "-f --format -o --output"),
    "command": ("-p", ""),
    "sudo": ("-n -E -H -S -k -b --non-interactive --preserve-env", "-g --group -u --user -h --host -C -D --chdir -p --prompt"),
    "git": ("-p -P --paginate --no-pager --bare --no-optional-locks --no-replace-objects", "-C -c --git-dir --work-tree --namespace --config-env"),
    "docker": ("-D --debug --tls --tlsverify", "--context -c --config -H --host -l --log-level"),
    "kubectl": ("--insecure-skip-tls-verify", "-n --namespace --context --cluster --kubeconfig --user --server -s --as --as-group --request-timeout"),
    "gh": ("", "-R --repo --hostname"),
    "terraform": ("", "-chdir"),
    "npm": ("-s --silent -g --global --workspaces", "--prefix --workspace -w --registry --userconfig"),
    "pnpm": ("-r --recursive -s --silent", "-C --dir --filter --registry"),
    "yarn": ("--silent --offline", "--cwd --registry"),
    "cargo": ("-q --quiet -v --verbose --locked --frozen --offline", "--config --color"),
    "poetry": ("-q --quiet -v --verbose --no-interaction", "-C --directory -P --project"),
    "twine": ("", ""),
}

# These build drivers accept multiple targets. Options with arguments
# must not hide a later goal or promote a directory to a goal.
build = {
    "make": ("-s --silent -k --keep-going -n --dry-run -j --jobs", "-C --directory -f --file"),
    "mvn": ("-B --batch-mode -q --quiet -o --offline -U", "-f --file -P -D -pl -s"),
    "gradle": ("--no-daemon --offline -q --quiet", "-p --project-dir -P -D"),
}
options.update(build)
actions = {"publish", "deploy", "release"}

def unresolved(selector):
    return selector is None or bool(selector and (selector.unstable or variable in selector))

def verb(tool, words, build_state=None, invocation=None):
    flags, values = (s.split() for s in options[tool])
    terminated = False
    while True:
        while not terminated and words and words[-1].startswith("-") and (
                build_state is None or build_state["options"]):
            opt = words.pop()
            if opt.unstable:
                return None
            if opt == "--" or tool == "env" and opt == "-":
                # The bare env dash is its last option, like `--`.
                terminated = True
                if invocation is not None:
                    invocation.options.append((tool, opt, None, None))
                if build_state is not None:
                    build_state["options"] = False
                break
            key, operand, value = opt, None, None
            if opt in flags or tool == "make" and re.fullmatch(r"-j[0-9]+", opt):
                pass
            elif opt in values:
                if not words:
                    return None
                value = operand = words.pop()
                if operand.unstable:
                    return None
            else:
                for key in values:
                    if opt.startswith(key + "=") and len(key) > 2:
                        value = opt[len(key)+1:]
                        break
                    if len(key) == 2 and opt.startswith(key) and opt[2:].replace(variable, ""):
                        value = opt[2:]
                        break
                else:
                    return None
                operand = opt
            if invocation is not None:
                invocation.options.append((tool, opt, operand, value))
                if tool == "time" and key in ("-o", "--output"):
                    invocation.writers.append((tool, operand, value))
        if tool not in ("env", "sudo", "time"):
            return words.pop() if words else ""
        bound = False
        while words:
            arg = words[-1]
            if tool == "time":
                if not (arg.assignment or arg.raw == "!"):
                    break
            elif tool == "env":
                # env interprets name=value after quote removal. Neither
                # punctuation nor an indexed spelling denotes an executable.
                if "=" not in arg:
                    break
                # A leading expansion can still spell an option while
                # options remain possible. Its role is then unresolved.
                if not terminated and arg.startswith(variable):
                    return None
            elif not re.match(r"[A-Za-z_]\w*\+?=", arg):
                break
            if tool != "time" and arg.unstable:
                return None
            invocation.prefixes.append((tool, words.pop()))
            bound = True
            # sudo resumes option parsing after each assignment.
            terminated |= tool != "sudo"
            if tool == "time" and arg.raw == "!":
                invocation.negated = True
        if not (bound and not terminated and words and words[-1].startswith("-")):
            break
    return words.pop() if words else ""

class Invocation:
    # A command position is a role, independent of spelling, quoting or
    # display. Bind each operand exactly once before selecting the tool.
    def __init__(self, parts):
        self.parts = parts
        self.redirects, argv = [], []
        self.prefixes, self.options, self.wrappers, self.writers = [], [], [], []
        self.negated = self.compound = False
        self.tool, self.executable, self.args = None, None, ()
        pending, opaque = None, False
        for t in parts:
            # Bind every redirect before an opaque word decides the tool.
            opaque |= t.substitution or t.kind == "io" and "<<" in t
            if pending is not None:
                if t.kind != "word":
                    # A redirect with no word opens no file. Nothing before
                    # it in the stage counts as a recording.
                    self.redirects = []
                    return
                self.redirects.append((pending, t))
                pending = None
            elif t.kind == "io":
                pending = t
            elif t.kind == "word":
                argv.append(t)
            else:
                return
        if pending is not None:
            self.redirects = []
        if pending is not None or opaque:
            return
        argv.reverse()
        while argv and (argv[-1].assignment or argv[-1].raw in ("!", "{", "}")):
            prefix = argv.pop()
            self.prefixes.append(("shell", prefix))
            self.negated |= prefix.raw == "!"
            self.compound |= prefix.raw in ("{", "}")
        if not argv:
            self.tool = ""
            return
        exe = argv.pop()
        while exe and not unresolved(exe):
            tool = re.sub(r"\.exe$", "", exe.replace("\\", "/").rsplit("/", 1)[-1].lower())
            if tool not in ("env", "sudo", "time", "command"):
                self.tool, self.executable, self.args = tool, exe, tuple(reversed(argv))
                if tool == "tee":
                    # tee without file operands may simply copy stdin.
                    parsing = True
                    for arg in self.args:
                        if parsing and arg == "--":
                            parsing = False
                        elif not (parsing and arg in ("-a", "-i", "--append", "--ignore-interrupts")):
                            self.writers.append((tool, arg, arg))
                return
            self.wrappers.append(exe)
            exe = verb(tool, argv, invocation=self)
            # An option-shaped word after the operands is never a program.
            if exe is not None and exe.startswith("-"):
                exe = None

    def stream_bindings(self, pipe, fail):
        # Start with the pipeline connection, then apply redirects in
        # lexical order. Duplication snapshots a destination, not an alias.
        fd = {"1": "pipe" if pipe else "stdout", "2": "stderr"}
        for t, operand in self.redirects:
            if re.fullmatch(r"(?:[0-9]+|\{[a-zA-Z_]\w*\})?<", t):
                fd[t[:-1].lstrip("0") or "0"] = "input"
            elif t in (">", "1>"):
                fd["1"] = "capture"
            elif t == "&>":
                fd["1"] = fd["2"] = "capture"
            elif t == "2>&" and operand.raw == "1":
                fd["2"] = fd["1"]
            else:
                fail("full capture requires direct redirection or the first tee without competing redirections")
        return fd["1"], fd["2"]


# A saved status needs a name Bash never maintains. Every variable Bash
# documents is upper case except `auto_resume` and `histchars`, so a
# carrier is a lower-case name other than those two.
_CARRIER = re.compile(r"(?!(?:auto_resume|histchars)$)[a-z][a-z0-9_]*")
# Redirections whose word Bash opens as an output file. A descriptor
# duplication, an input and a read-write open never record a producer.
_FILE_OUTPUT = re.compile(r"&>>?|>&|(?:[0-9]+|\{[a-zA-Z_]\w*\})?(?:>>|>\||>)")
# A display has two positive modes. One is a filter from this closed set
# that can only read. The other is a program runner with one fixed script
# file: an interpreter or shell names it first, a stream language by `-f`.
# Either is named plainly or from a system directory, and so is the
# recorder. Every other component of the stage is read. An enumerated
# wrapper may stand before the program with options from the table below,
# which change no directory, program text or output file. An assignment
# and every other option are refused.
_FILTER = frozenset("cat cut egrep fgrep fold grep head nl rev tac tail tr wc".split())
_INTERPRETER = re.compile(r"(?:python|pypy|perl|ruby|php|lua|luajit|tclsh|node|nodejs|deno|bun|rscript|julia|groovy|osascript|py)[0-9.]*")
_SHELL = frozenset(("sh", "bash", "dash", "zsh", "ksh"))
_STREAM_LANGUAGE = re.compile(r"[gmn]?awk|g?sed")
# Options that carry no program text, module, file or command.
_PYTHON_FLAGS = frozenset("-B -E -I -O -OO -P -S -b -bb -q -s -u".split())
_SHELL_FLAGS = frozenset(("-e", "-u", "-x", "-eu"))
_SED_FLAGS = frozenset("-E -n -r -s -u -z --posix --quiet --silent".split())
# Display wrapper options and their required operand rules. Every tuple element
# of `stage.options` `(tool, option, operand, value)` is validated explicitly.
_DISPLAY_FLAGS = {
    "env": frozenset(("-", "--", "-i", "--ignore-environment")),
    "sudo": frozenset(("--", "-n", "--non-interactive")),
    "command": frozenset(("--", "-p")),
    "time": frozenset(("--", "-p", "--portability")),
}
_DISPLAY_VALUE_OPTS = {
    "env": (("-u", "--unset"), re.compile(r"[A-Za-z0-9_.][A-Za-z0-9_.-]*")),
    "sudo": (("-g", "--group", "-u", "--user"), re.compile(r"[A-Za-z0-9_.][A-Za-z0-9_.-]*|#[0-9]+")),
    "command": ((), None),
    "time": (("-f", "--format"), re.compile(r".+")),
}
_PLAIN_WRAPPER = re.compile(r"(?:(?:/usr)?/bin/)?(?:env|sudo|time)")
# Wrappers guaranteed to start their program when named cleanly. `command` is a
# shell builtin (bare only); `sudo` can decline and `time` can be missing.
_DRAIN_WRAPPERS = frozenset(("env", "/bin/env", "/usr/bin/env", "command"))
_DRAIN_CAT = frozenset(("cat", "/bin/cat", "/usr/bin/cat"))
_DRAIN_TAIL = frozenset(("tail", "/bin/tail", "/usr/bin/tail"))
_DRAIN_TAIL_MAX = 2147483647
# An assignment a display may carry has a plain value: a name, never a
# path from the root or through a parent and never program text. Its
# name is a setting that only tells a program how to present output.
# Before a filter `env` may also take a name that is no variable name.
_PLAIN = r"(?:[A-Za-z0-9_@+,-][A-Za-z0-9_.@+,-]*(?:/[A-Za-z0-9_+-]+)*)?"
_PRESENTATION = re.compile(r"(?:CI|COLUMNS|LANG|LC_[A-Z]+|LINES|NO_COLOR|TERM|TZ)=" + _PLAIN)
_VARIABLE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_OPERAND = re.compile(r"[^=]+=" + _PLAIN)
# A wrapper option that moves the directory a script path is read from.
_MOVES_DIRECTORY = {"env": re.compile(r"-C|--chdir"), "sudo": re.compile(r"-D|--chdir")}
_PLAIN_PROGRAM = re.compile(r"(?:(?:/usr)?/bin/)?([A-Za-z0-9_.+-]+)")
_PLAIN_TEE = re.compile(r"(?:(?:/usr)?/bin/)?tee")
# A script file inside the tree: a relative path of ordinary names.
_SCRIPT_FILE = re.compile(r"(?:\./)?(?:(?!\.\.?/)[A-Za-z0-9_.@][A-Za-z0-9_.@+-]*/)*(?!\.\.?$)[A-Za-z0-9_.@][A-Za-z0-9_.@+-]*")

# What cuts the output or the exit status in the program text of a shell: a
# pipe, a list, a background job, a tail window.
_TAIL_WINDOW = re.compile(r"(?i)(?<!\S)-tail\s*:?\s*[0-9]")
_CUTS = re.compile(r"(?i)[|;]|(?<![&>])&(?![&>])|(?<![\w-])-tail\s*:?\s*[0-9]|\bselect-object\b[^|;]*\s-last\b")

def shell_operands(words):
    # Whether a POSIX shell takes program text, and its words behind the
    # options. Each `o` among the letters takes a name from the next words.
    text = False
    while words and re.match(r"[-+].", words[0]):
        option, words = words[0], words[1:]
        if option == "--":
            break
        if re.fullmatch(r"[-+][A-Za-z]+", option):
            text |= option[0] == "-" and "c" in option
            words = words[option.lower().count("o"):]
        elif option in ("--rcfile", "--init-file"):
            words = words[1:]
    return text, words

_POWERSHELL_FLAGS = ("help", "interactive", "login", "mta", "noexit", "nologo", "noninteractive", "noprofile", "noprofileloadtime", "sta")
def powershell_operands(name, words):
    # The same for PowerShell, which takes any beginning of an option's name.
    while words and (option := re.fullmatch(r"(?:--?|/)([A-Za-z]+)", words[0])):
        key, words = option[1].lower(), words[1:]
        if "command".startswith(key) or key in ("commandwithargs", "cwa"):
            return True, words
        if "file".startswith(key):
            return False, words
        if words and not words[0].startswith("-") and not any(flag.startswith(key) for flag in _POWERSHELL_FLAGS):
            words = words[1:]
    # Windows PowerShell also takes a quoted text without an option.
    return name == "powershell" and " " in "".join(words[:1]), words

_SSH_OPTION = re.compile(r"-[46AaCfGgKkMNnqsTtVvXxYy]*(?:([BbcDEeFIiJLlmOoPpQRSWw])(.*))?", re.S)
def ssh_operands(words):
    # The words that ssh runs on the other host (None: no call of ssh). Its
    # options stand on both sides of the host.
    host = False
    while words:
        option = _SSH_OPTION.fullmatch(words[0])
        if option:
            words = words[2 if option[1] and not option[2] else 1:]
        elif words[0] == "--":
            words = words[1:]
        elif host:
            break
        elif re.search(r"^-|[\s|;&]", words[0]):
            return None
        else:
            host, words = True, words[1:]
    return words

# Programs that start another one: the number of operands before it (None: a
# further word decides) and the options that take the next word or, after
# "*", those that do not. There an unlisted long option counts both ways,
# except these.
_WITH_VALUE = frozenset((
    "--cache-dir --color --config-file --config-setting --container --default-index --directory --entrypoint --env --env-file "
    "--exclude-newer --extra --extra-index-url --file --find-links --group --index --index-url --label --link-mode --mount --name "
    "--namespace --network --no-binary-package --no-build-package --no-extra --no-group --only-group --package --platform --project "
    "--publish --python --user --volume --with --with-editable --with-requirements --workdir").split())
_PACKAGES = "-C -p -w --dir --filter --package --prefix --workspace"
_KUBECTL = options["kubectl"][1] + (" -v --as-uid --cache-dir --certificate-authority --client-certificate --client-key --kuberc --password "
    "--profile --profile-output --tls-server-name --token --username --v --vmodule")
_STARTERS = dict.fromkeys(("cross-env", "dotenv run", "hatch run", "nohup", "rye run", "setsid"), (0, ""))
_STARTERS.update(dict.fromkeys(("bun x", "bunx", "npm exec", "npm x", "npx"), (0, _PACKAGES)))
_STARTERS.update(dict.fromkeys(("pnpm dlx", "pnpm exec"), (0, "-C -F -p --dir --filter --package --prefix --resume-from")))
_STARTERS.update(dict.fromkeys(("yarn dlx", "yarn exec"), (0, "-p --cwd --package")))
_STARTERS.update((name, (0, options[name][1])) for name in ("env", "time", "command"))
_STARTERS.update({
    "sudo": (0, options["sudo"][1] + " -R -T -U -r -t --chroot --close-from --command-timeout --other-user --role --type"),
    "bundle": (None, "--gemfile"), "bundle exec": (0, "--gemfile"),
    "poetry": (None, "-C -P --directory --project"), "poetry run": (0, "-C -P --directory --project"),
    "doas": (0, "-C -u"), "exec": (0, "-a"), "ionice": (0, "-c -n --class --classdata"), "nice": (0, "-n --adjustment"),
    "stdbuf": (0, "-e -i -o --error --input --output"), "timeout": (1, "-k -s --kill-after --signal"),
    "wsl": (0, "-d -u --cd --distribution --shell-type --user"),
    "xargs": (0, "-E -I -L -P -a -d -n -s --arg-file --delimiter --max-args --max-chars --max-procs"),
    "dotenv": (0, "-e -f -v --file"), "hatch": (None, "-e -p --cache-dir --config --data-dir --env --project"),
    "pdm": (None, "-c --config"), "pdm run": (0, "-p --project"), "pipenv": (None, "--pypi-mirror --python"), "pipenv run": (0, "--pypi-mirror --python"),
    "uv": (None, "--allow-insecure-host --cache-dir --color --config-file --directory --project"),
    "uv run": (0, "* -U -m -n -q -s -v --active --all-extras --all-groups --all-packages --compile-bytecode --dev --exact --frozen "
                  "--gui-script --isolated --locked --managed-python --module --native-tls --no-build --no-cache --no-config "
                  "--no-default-groups --no-dev --no-editable --no-env-file --no-index --no-managed-python --no-progress --no-project "
                  "--no-python-downloads --no-sources --no-sync --offline --only-dev --quiet --refresh --reinstall --script --upgrade --verbose"),
    "uvx": (0, "-c -p -w --constraints --from --index --python --with --with-editable --with-requirements"),
    "docker": (None, options["docker"][1] + " --cdi-spec-dir --cgroup-manager --connection --conmon --events-backend --hooks-dir --identity "
        "--imagestore --module --network-cmd-path --network-config-dir --out --root --runroot --runtime --runtime-flag --ssh "
        "--storage-driver --storage-opt --tlscacert --tlscert --tlskey --tmpdir --url --volumepath"),
    "docker exec": (1, "* -D -d -i -l -r -t --detach --interactive --latest --privileged --tty"),
    "docker run": (1, "* -D -P -d -i -q -r -t --detach --disable-content-trust --init --interactive --no-healthcheck --oom-kill-disable "
                      "--privileged --publish-all --quiet --read-only --rm --sig-proxy --tty"),
    "docker compose": (None, "-f -p --ansi --env-file --file --parallel --profile --progress --project-directory --project-name"),
    "docker compose exec": (1, "* -T -d -i -t --detach --interactive --no-TTY --no-tty --privileged --tty"),
    "docker compose run": (1, "* -P -T -d -i -q -t --build --detach --interactive --no-TTY --no-deps --no-tty --quiet --quiet-build "
                              "--quiet-pull --remove-orphans --rm --service-ports --tty --use-aliases"),
    "kubectl": (None, _KUBECTL), "kubectl exec": (1, _KUBECTL + " -c -f --container --filename --pod-running-timeout"),
})
_PROGRAM_ALIASES = {"gmake": "make", "gradlew": "gradle", "luajit": "lua", "mvnw": "mvn", "nodejs": "node", "oc": "kubectl",
           "podman": "docker", "py": "python", "pypy": "python", "tofu": "terraform"}

_FIND_RUNS = ("-exec", "-execdir", "-ok", "-okdir")

def program_name(word):
    return re.sub(r"\.exe$", "", word.replace("\\", "/").rsplit("/", 1)[-1].lower())

def behind_option(words, values):
    # The words behind an option and its value.
    option, names = words[0], values.split()
    others = names[:1] == ["*"]
    takes = "=" not in option and (option in names) != others
    if option not in names and re.match(r"-[^-].", option):
        # Of joined letters the first one with a value takes the rest,
        # or the next word if it is the last one.
        takes = next((at for at, letter in enumerate(option) if at and ("-" + letter in names) != others), 0) == len(option) - 1
    return words[2 if takes else 1:]

def operands_behind(words, values=""):
    # The words from the first operand on.
    while words and words[0].startswith("-") and words[0] != "--":
        words = behind_option(words, values)
    return words[1:] if words[:1] == ["--"] else words

def operand_readings(words, values):
    # The same, once for each way to read an unknown long option.
    readings, left = [], {len(words): words}
    while left:
        words = left.pop(max(left))
        if not words or not words[0].startswith("-") or words[0] == "--":
            readings.append(operands_behind(words))
            continue
        ways = [behind_option(words, values)]
        if values.startswith("*") and words[0].startswith("--") and words[0] not in _WITH_VALUE.union(values.split()):
            ways.append(words[1:])
        left.update((len(way), way) for way in ways)
    return readings

def program_started(tool, words):
    # The name of a program with its verb, the words left, and for each
    # reading the words of the program that it starts (None: it starts
    # none).
    while True:
        count, values = _STARTERS.get(tool, (None, options.get(tool, ("", ""))[1]))
        readings = operand_readings(words, values)
        before, words = words[:len(words)-len(readings[0])], readings[0]
        if words and any((name + " ").startswith(tool + " " + words[0] + " ") for name in _STARTERS):
            tool, words = tool + " " + words[0], words[1:]
        elif count is None:
            return tool, words, None
        else:
            other = []
            for rest in readings:
                if tool != "kubectl exec":
                    rest = rest[count:]
                elif "--" in rest:
                    rest = rest[rest.index("--"):]
                elif "--" not in before:
                    # Its options stand on both sides of the pod.
                    rest = operands_behind(rest[count:], values)
                other.append(rest[1:] if rest[:1] == ["--"] else rest)
            named = {"docker exec": r"--latest$|-[^-]*l", "kubectl exec": r"--filename\b|-[^-]*f"}.get(tool)
            if named and any(re.match(named, option) for option in before):
                # podman takes the latest container and kubectl the pod of a
                # file.
                other += readings
            return tool, words, other

def programs_run(words):
    # The places of a command's own program and of each one that it starts.
    places, left = set(), [words]
    while left:
        rest = left.pop()
        while rest and re.match(r"[A-Za-z_]\w*=", rest[0]):
            rest = rest[1:]
        place = len(words) - len(rest)
        if not rest or place in places:
            continue
        places.add(place)
        tool, rest = program_name(rest[0]), rest[1:]
        if tool == "find":
            left += [rest[at+1:] for at, word in enumerate(rest) if word in _FIND_RUNS]
            continue
        if tool in ("docker-compose", "podman-compose"):
            tool, rest = "docker", ["compose", *rest]
        left += program_started(_PROGRAM_ALIASES.get(tool, tool), rest)[2] or []
    return places

def shell_texts(words):
    # Each program text that a command hands to a shell, with the position
    # of the shell. A POSIX shell with -c counts behind every program, the
    # others only where they are run, since an argument can have the same
    # name. A relative path behind another program names a file.
    runs = programs_run(words)
    for i, word in enumerate(words):
        path = word.replace("\\", "/")
        name = program_name(word)
        rest = words[i+1:]
        if i and "/" in path and not re.match(r"/|[A-Za-z]:", path):
            continue
        if name in _SHELL:
            text, rest = shell_operands(rest)
            if text:
                yield i, rest[:1]
        elif i not in runs:
            continue
        elif name in ("pwsh", "powershell"):
            text, rest = powershell_operands(name, rest)
            if text:
                yield i, rest
        elif name == "cmd":
            at = next((j for j, arg in enumerate(rest) if re.match(r"(?i)//?c", arg)), None)
            if at is not None:
                yield i, [re.sub(r"(?i)^//?c", "", rest[at]), *rest[at+1:]]
        elif name == "ssh":
            text = ssh_operands(rest)
            if text or text is None and not i:
                yield i, text or rest

def capture_name(value):
    # The declared file name without its one pair of outer quotes.
    return value[1:-1] if len(value) >= 2 and value[0] in "'\"\x60" and value[-1] == value[0] else value

def capture_repository(root):
    # The selected run's repository, from the last run marker in its path.
    # A flat legacy root ends at the marker itself.
    for bank in (root, *root.parents):
        if os.path.normcase(bank.name) == os.path.normcase(".IMPLEMENTAUDIT"):
            return bank.parent.as_posix()
    return ""

def capture_location(name, root):
    # Logical anchor only. Containment, existence, link handling and
    # snapshot identity still belong to the physical evidence owner.
    if os.sep == "\\":
        # Git Bash spells the drive as the first folder.
        name = re.sub(r"^/([A-Za-z])(?=/)", r"\1:", name)
    local = name.removeprefix("<run-root>/")
    spelled = name.replace("\\", "/") if os.sep == "\\" else name
    repo = capture_repository(root)
    base = root
    parts = spelled.split("/")
    marker = os.path.normcase(".IMPLEMENTAUDIT")
    if (repo and not os.path.isabs(name)
            and any(os.path.normcase(part) == marker for part in parts[:-1])
            and not name.startswith("<run-root>/")
            and not os.path.normcase(spelled).startswith((os.path.normcase("evidence/"), os.path.normcase("./evidence/")))):
        base = Path(repo)
    target = os.path.join(base, local)
    return base, local, target, os.path.normcase(os.path.abspath(target))

def capture_foreign(name, root):
    # Which boundary a capture outside the selected run crosses, if any.
    # Another run is foreign even when a flat root lexically contains it.
    key = Path(capture_location(name, root)[3])
    inside = key.is_relative_to(root)
    repo = capture_repository(root)
    runs = Path(repo) / ".IMPLEMENTAUDIT" / "runs"
    if repo and key.is_relative_to(runs) and len(key.relative_to(runs).parts) > 1:
        run = runs / key.relative_to(runs).parts[0]
        return None if inside and Path(root).is_relative_to(run) else "run"
    return None if inside else "repository"

class Declaration:
    def __init__(self, item, refuse, receiving=False):
        self.source = item
        parts, stop, tail = _tokens(item, refuse)
        self.command, self.parts = item[:stop], tuple(parts)
        starts = [-1]+[i for i, part in enumerate(parts) if part.kind == "stop"]+[len(parts)]
        self.stages = tuple(Invocation(self.parts[left+1:right])
                            for left, right in zip(starts, starts[1:]) if left+1 < right)
        self.at = {stage.parts[0].start: stage for stage in self.stages}
        if not parts:
            refuse("mandatory declaration needs a command")
        self.fields = _metadata(item[tail:], refuse, receiving)
        self.capture = capture_name(self.fields.get("capture", ""))

    def location(self, root):
        return capture_location(self.capture, root)

    def foreign(self, root):
        return capture_foreign(self.capture, root)

    def legacy_reference(self, operand):
        # A historical unresolved variable never establishes a file read.
        if variable not in operand or operand.raw not in (self.capture, '"'+self.capture+'"'):
            return False
        return bool(re.fullmatch(r"\$(?:[A-Za-z_]\w*|\{[A-Za-z_]\w*\})/[\w./+-]+", self.capture))

    def historical(self):
        # Outside the full grammar, only a word that a live output redirect
        # or tee names as its file can be an unresolved historical recorder.
        for stage in self.stages:
            named = [operand for redirect, operand in stage.redirects if _FILE_OUTPUT.fullmatch(redirect)]
            if stage.tool == "tee":
                named += [operand for writer, operand, _ in stage.writers if writer == "tee"]
            if any(map(self.legacy_reference, named)):
                return True
        return False

    def whole(self, refuse, legacy=False):
        def fail(reason):
            refuse(reason + ": " + self.source)
        def op(t, value):
            return t.kind != "word" and t.raw == value
        def fixed(t):
            return t.kind == "word" and not t.unstable and variable not in t
        def joined(seq):
            return len(seq) >= 2 and op(seq[0], "2>&") and seq[1].raw == "1"
        def saves(t):
            if legacy and t.kind == "word" and self.legacy_reference(t):
                return True
            return fixed(t) and t == self.capture
        def expansion(t, value):
            return t.raw in (value, '"' + value + '"')
        def script(name):
            # One file inside the tree, by a relative path of ordinary
            # names. A scheme, a device, an option and a bare word such
            # as `eval` are not one.
            return bool(_SCRIPT_FILE.fullmatch(name)) and bool(re.search(r"/|\.\w+$", name))
        def runner(stage):
            # Program text belongs in one fixed script file, not in the row.
            tool, args = stage.tool, list(reversed(stage.args))
            if _STREAM_LANGUAGE.fullmatch(tool):
                files, awk = [], tool.endswith("awk")
                while args:
                    arg = args.pop()
                    if arg in ("-f", "--file") and args and fixed(args[-1]):
                        files.append(str(args.pop()))
                    elif arg.startswith("--file=") and fixed(arg):
                        files.append(arg[7:])
                    elif awk and arg in ("-F", "-v") and args and fixed(args[-1]) and (arg == "-F" or re.match(r"[A-Za-z_]\w*=", args[-1])):
                        args.pop()
                    elif not (fixed(arg) and (re.fullmatch(r"-F.+", arg) if awk else arg in _SED_FLAGS)):
                        return False
                return len(files) == 1 and script(files[0])
            flags = _SHELL_FLAGS if tool in _SHELL else _PYTHON_FLAGS if tool.startswith("py") else ()
            while args and fixed(args[-1]) and (args[-1] in flags or tool == "py" and re.fullmatch(r"-[0-9][0-9.]*", args[-1])):
                args.pop()
            if tool in ("deno", "bun") and args and args[-1] == "run" and fixed(args[-1]):
                args.pop()
            return bool(args) and fixed(args[-1]) and script(args[-1])
        def inert(owner, word, runs):
            # A listed presentation setting with a plain value. Before a
            # filter, also an `env` operand with a plain value whose name
            # is no variable name. No loader reads such a name, and a
            # plain value cannot define a shell function.
            if variable in word or word.unstable or word.substitution:
                return False
            return bool(_PRESENTATION.fullmatch(word) or owner == "env" and not runs and _OPERAND.fullmatch(word) and not _VARIABLE.match(word))
        def wrapper_ok(wrapper):
            return fixed(wrapper) and (wrapper.raw == "command" or bool(_PLAIN_WRAPPER.fullmatch(wrapper.raw)))
        def option_ok(tool, option, operand, value):
            if option in _DISPLAY_FLAGS[tool] and operand is None and value is None:
                return True
            names, pattern = _DISPLAY_VALUE_OPTS[tool]
            if not names or operand is None or value is None or not fixed(operand):
                return False
            matched = (option in names
                       or any(len(k) == 2 and option.startswith(k) for k in names)
                       or any(len(k) > 2 and option.startswith(k + "=") for k in names))
            return matched and bool(pattern.fullmatch(value))
        def display(stage, words):
            # Read every component of the invocation: wrappers, wrapper options
            # and their operands/values, prefixes, executable spelling, args,
            # redirects, writers, negation and compound syntax.
            if stage is None or not stage.tool:
                fail("full capture requires simple downstream display stages")
            if stage.compound:
                fail("full capture requires simple downstream display stages outside compound syntax")
            if stage.writers:
                fail("full capture requires simple downstream display stages without a competing writer")
            runs = stage.tool in _SHELL or _INTERPRETER.fullmatch(stage.tool) or _STREAM_LANGUAGE.fullmatch(stage.tool)
            if runs and stage.tool not in _SHELL and not runner(stage):
                fail("full capture requires simple downstream display stages without inline code")
            at = next((i for i, t in enumerate(words) if t is stage.executable), None)
            named = at is not None and _PLAIN_PROGRAM.fullmatch(stage.executable.raw)
            program_case = bool(named and (named[1] == "Rscript" if stage.tool == "rscript" else named[1] == stage.tool))
            if (not program_case or stage.redirects or stage.negated
                    or not all(wrapper_ok(wrapper) for wrapper in stage.wrappers)
                    or not all(inert(owner, word, runs) for owner, word in stage.prefixes)
                    or any(t.kind != "word" for t in words)
                    or not all(option_ok(tool, option, operand, value) for tool, option, operand, value in stage.options)
                    or not (runner(stage) if runs else stage.tool in _FILTER)):
                fail("full capture requires simple downstream display stages")
            return stage, [] if runs else words[at:]
        def drains(stage, words):
            # Reads all of its input whatever arrives: `cat` alone, or `tail`
            # with a bounded positive line count, behind plain `env` or builtin
            # `command` only (`command` is a shell builtin and cannot follow an
            # external wrapper such as `env`). Every wrapper and option operand
            # is already validated by `display`.
            if not words or not all(wrapper.raw in _DRAIN_WRAPPERS for wrapper in stage.wrappers):
                return False
            seen_external = False
            for wrapper in stage.wrappers:
                if wrapper.raw == "command":
                    if seen_external:
                        return False
                else:
                    seen_external = True
            exe = stage.executable.raw
            if exe in _DRAIN_CAT:
                return not stage.args
            if exe in _DRAIN_TAIL and stage.args and all(fixed(a) and a.raw == a for a in stage.args):
                m = re.fullmatch(r"-(?:n ?)?([1-9][0-9]{0,9})", " ".join(a.raw for a in stage.args))
                return bool(m) and 1 <= int(m[1]) <= _DRAIN_TAIL_MAX
            return False
        def handed(stage):
            # Program text for a shell, and a window of Get-Content.
            words = [str(word) for word in (stage.executable, *stage.args)]
            for i, word in enumerate(words):
                if re.fullmatch(r"(?i)get-content|gc", word) and _TAIL_WINDOW.search(" ".join(words[i+1:])):
                    fail("mandatory command captures only a tail/head window instead of whole output")
            if any(_CUTS.search(" ".join(text)) for _, text in shell_texts(words)):
                fail("full capture cannot follow a pipe, a list or a tail window in the program text of a shell; put these commands into a script file")

        def producer(first, cut, pipe):
            if first is None or first.kind == "stop" or first.start not in self.at:
                fail("full capture requires a verification producer")
            stage = self.at[first.start]
            if stage.compound:
                fail("full capture requires a verification producer outside compound syntax")
            if stage.writers:
                fail("full capture forbids a competing writer")
            if stage.negated:
                fail("negation inverts the producer exit authority")
            if (not stage.tool or stage.executable.start >= cut or
                    stage.executable.raw in ("if", "then", "else", "while", "until", "for", "case", "function", "[[", "coproc")
                    or stage.tool == "set" and "pipefail" in stage.args):
                fail("full capture requires a verification producer")
            if stage.tool in ("tail", "head", "select-object"):
                fail("mandatory command captures only a tail/head window instead of whole output")
            handed(stage)
            destination = "pipe" if pipe else "capture"
            if stage.stream_bindings(pipe, fail) != (destination, destination):
                fail(streams)
            for redirect, operand in stage.redirects:
                if redirect.start < cut and not redirect.endswith("<"):
                    fail("full capture requires direct redirection or the first tee without competing redirections")

        p = self.parts
        if any(t.raw == "*" and op(n, ">") and t.end == n.start for t, n in zip(p, p[1:])):
            fail("PowerShell `*>` requires explicit shell context; use the cross-shell `> capture 2>&1` form in phase rows")
        setup = (len(p) >= 4 and p[0].raw == "set" and re.fullmatch("-[A-Za-z]*o", p[1].raw)
                 and p[2].raw == "pipefail" and op(p[3], ";"))
        if setup:
            p = p[4:]
        pipes = [i for i, t in enumerate(p) if op(t, "|")]
        status = False
        if pipes and len(p) >= 3 and op(p[-3], ";") and p[-2].raw == "exit":
            code = "${PIPESTATUS[0]}"
            if expansion(p[-1], code):
                p, status = p[:-3], True
            elif len(p) >= 5 and op(p[-5], ";") and p[-4].assignment:
                name, _, value = p[-4].raw.partition("=")
                quoted = ('"$'+name+'"', '"${'+name+'}"')
                # Bash reads `IFS` and never writes it, so it carries a
                # status that a quoted expansion keeps whole.
                if (value in (code, '"'+code+'"') and (_CARRIER.fullmatch(name) and p[-1].raw in ("$"+name, "${"+name+"}", *quoted)
                                                         or name == "IFS" and p[-1].raw in quoted)):
                    p, status = p[:-5], True
        if pipes and not (setup or status):
            i = pipes[0]+1
            if i < len(p) and p[i].kind == "word" and p[i].lower() in ("head", "tail", "select-object"):
                fail("whole capture must write the declared file before the truncating stage")
            fail("preserve producer exit authority with pipefail before the first pipe or immediate PIPESTATUS[0]")
        if any(t.kind == "stop" and t not in ("|", "(", ")") for t in p):
            fail("full capture permits one verification producer")
        if any(t.substitution for t in p):
            fail("full capture requires a verification producer outside command substitution")
        missing = "full capture requires real operators; coverage: full requires whole capture; add whole-output capture redirection to the declared file"
        streams = "whole capture must preserve both stdout and stderr in the declared file"
        if pipes:
            k = pipes[0]
            stages = [p[a+1:b] for a, b in zip(pipes, pipes[1:]+[len(p)])]
            recorder = stages[0]
            recording = self.at.get(recorder[0].start) if recorder else None
            if (not recording or recording.tool != "tee" or
                    not _PLAIN_TEE.fullmatch(recording.executable.raw) or
                    recording.executable is not recorder[0]):
                if any(s and s[0].lower() in ("head", "tail", "select-object") for s in stages):
                    fail("whole capture must write the declared file before the truncating stage")
                fail(missing)
            if len(recorder) != 2 or not saves(recorder[1]) or recorder[1].startswith("-"):
                fail(missing)
            if k < 2 or not joined(p[k-2:k]):
                fail(streams)
            shown = [display(self.at.get(words[0].start) if words else None, words) for words in stages[1:]]
            if status and not all(drains(stage, words) for stage, words in shown):
                # A display that stops reading ends the recorder early, and
                # a saved producer status cannot see that even if pipefail was set earlier.
                prefix = "saved status overrides pipefail; " if setup else ""
                fail(prefix + "a display that may stop reading requires pipefail to preserve recorder completion")
            producer(p[0], p[k-2].start, True)
            return recorder[1]
        else:
            for i, t in enumerate(p[:-1]):
                if t.kind == "io" and t in (">", "1>", "&>") and saves(p[i+1]):
                    end = i + 2
                    if t != "&>":
                        if not joined(p[end:]):
                            fail(streams)
                        end += 2
                    producer(p[0], t.start, False)
                    if any(t.kind == "stop" or t.kind == "io" and not t.endswith("<") for t in p[end:]):
                        fail("full capture requires direct redirection or the first tee without competing redirections")
                    return p[i+1]
            fail(missing)

# After "-" every item is a command row. After "*", "+", ">" or a number
# an item with an evidence field is the same row; without one it is a note.
_ROW_MARK = re.compile(r"(?:(?P<dash>-)|>[ \t]*(?:(?:[-*+]|[0-9]+[.])[ \t]+)?|(?:[*+]|[0-9]+[.])(?=[ \t]|$))(?(dash)(?=[ \t]|$))[ \t]*")
_ROW_CHECKBOX = re.compile(r"\[[ xX]?\](?:[ \t]+|$)")
_ROW_FIELD = re.compile(r"(?<![\w:-])(?:property|scope|expected|claim|coverage|capture|range|omission|acceptance)\s*:(?=\s|$)", re.I)

def _row_has_field(text):
    return bool(_ROW_FIELD.search(text) or COMMAND_METADATA_BOUNDARY.search(text))

def mandatory_commands(lines):
    # A new section owns no continuation until it supplies an item.
    active = False
    current, dash = None, False
    def complete():
        return current is not None and (dash or _row_has_field(current))
    for line in lines:
        text = line.strip()
        heading = re.match(r"^##\s+", text)
        if heading or text == "---":
            if complete():
                yield current
            current = None
            active = bool(heading and re.match(r"^##\s+Mandatory commands\b", text, re.I))
            continue
        if not active or not text:
            continue
        mark = _ROW_MARK.match(text)
        if mark and not mark["dash"] and line[:1].isspace() and current is not None:
            # An indented redirect, sum or enumeration continues its row. It
            # begins another one only with its own first field behind a dash.
            field = COMMAND_METADATA_BOUNDARY.search(text)
            if not (field and field["delim"] and _row_has_field(current)):
                mark = None
        if mark:
            if complete():
                yield current
            dash = bool(mark["dash"])
            current = _ROW_CHECKBOX.sub("", text[mark.end():], count=1).strip() if _ROW_CHECKBOX.match(text, mark.end()) else text[mark.end():].strip()
        elif current is not None and line[:1].isspace():
            current += (" " if current else "") + text
    if complete():
        yield current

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


# The standalone ledger and lesson owner must work without Python.
# Normalize row indentation, never the bytes of a decision or field.
shell_filter = r"""
live_record() {
  LC_ALL=C awk -v policy="${2:-lines}" '
    function unpad(v) {
      sub(/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+/, "", v)
      sub(/([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+$/, "", v)
      return v
    }
    # A fence may follow one list marker. Backticks that close again on
    # their own line are inline code and open nothing.
    function opener(s) {
      sub(/^([-*+]|[0-9]+[.])[ \t]*/,"",s)
      if(!match(s,/^(````*|~~~~*)/) || (s~/^`/ && substr(s,RLENGTH+1)~/`/)) return ""
      return substr(s,1,RLENGTH)
    }
    function emit(raw, line, cells, n, j) {
      line=unpad(raw)
      if (fence!="") {
        if(index(line,fence)==1 && line~/^(````*|~~~~*)$/) fence=""
        if(policy!="lesson") print ""
        return
      }
      if((fence=opener(line))!="") {
        if(policy!="lesson") print ""
        return
      }
      if (policy!="lesson" && line~/^\|/) {
        # An escaped pipe is text of its cell. A file separator, which ends
        # a line, can stand for it here.
        gsub(/\\[|]/,"\034",line)
        n=split(line,cells,/\|/)
        for(j=1;j<=n;j++) {
          cell=unpad(cells[j])
          # Only the modern repair evidence field treats code padding as
          # presentation. Never reinterpret a path, outcome or owner tag.
          if(policy=="repairs" && n==10 && j==8) {
            while(sub(/^`+/, "", cell) || sub(/`+$/, "", cell)) cell=unpad(cell)
          }
          gsub(/\034/,"\\|",cell)
          printf "%s%s", (j==1 ? "" : "|"), cell
        }
        print ""
      } else {
        print raw
      }
    }
    {
      # LF delimits Awk input. Consume CRLF once and split the remaining
      # physical boundaries exactly as the UTF-8 splitlines readers do.
      sub(/\r$/, "")
      count=split($0, parts, /\r|\013|\014|[\034-\036]|\302\205|\342\200[\250\251]/)
      if(!count) emit("")
      for(i=1;i<=count;i++) emit(parts[i])
    }
  ' < "$1"
}
"""


COMMAND_SOURCE = (
    "# Generated by scripts/record-syntax.py for the phase and run validators.\n"
    + command_rows + "# End of generated command rows.\n"
).encode("utf-8")


def command_loader():
    # The shell supplies its own path as the first private operand. Remove it
    # before the existing programs interpret their original CLI arguments.
    raw = COMMAND_SOURCE
    return r"""
def _load_command_rows():
    import hashlib, os, stat
    source = Path(sys.argv.pop(1)).absolute().with_name("record_syntax.py")
    try:
        info = source.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_size != @SIZE@
                or getattr(info, "st_file_attributes", 0) & 1024):
            raise ValueError("expected regular generated file of @SIZE@ bytes")
        fd = os.open(source, os.O_RDONLY | getattr(os, "O_BINARY", 0) |
                     getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(fd, "rb") as opened:
            if not os.path.samestat(info, os.fstat(fd)):
                raise ValueError("source changed")
            data = opened.read(@READ@)
        if hashlib.sha256(data).hexdigest() != "@SHA@":
            raise ValueError("wrong version")
    except (OSError, ValueError) as error:
        print("record_syntax.py: cannot verify generated command parser:", error, file=sys.stderr)
        raise SystemExit(2)
    exec(compile(data, str(source), "exec"), globals())
_load_command_rows()
del _load_command_rows
""".replace("@SIZE@", str(len(raw))).replace("@READ@", str(len(raw)+1)).replace(
        "@SHA@", hashlib.sha256(raw).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    stale = []
    shared = SKILL / "record_syntax.py"
    if shared.is_symlink():
        raise SystemExit("symlinked generated command parser")
    if not shared.is_file() or shared.read_bytes() != COMMAND_SOURCE:
        if args.write:
            shared.write_bytes(COMMAND_SOURCE)
        else:
            stale.append(str(shared.relative_to(ROOT)))
    for path, parts in TARGETS.items():
        content = path.read_bytes().decode("utf-8")
        if content.count(START) != 1 or content.count(END) != 1:
            raise SystemExit(f"missing or duplicate syntax projection in {path}")
        before, rest = content.split(START)
        current, after = rest.split(END)
        # Only the run validator needs the sibling. Keep the complete phase
        # validator projection inline and independently transportable.
        expected = "\n".join(
            command_loader() if path.name == "validate-run-root.sh" and part == "command_rows"
            else globals()[part] for part in parts
        )
        if current != expected:
            if args.write:
                path.write_bytes((before + START + expected + END + after).encode())
            else:
                stale.append(str(path.relative_to(ROOT)))
    for name in ("check-lesson-lift.sh", "validate-run-root.sh"):
        path = SKILL / name
        content = path.read_bytes().decode("utf-8")
        start, end = "# BEGIN generated live-record filter", "# END generated live-record filter"
        if content.count(start) != 1 or content.count(end) != 1:
            raise SystemExit(f"missing or duplicate live-record projection in {path}")
        before, current = content.split(start)
        current, after = current.split(end)
        if current != shell_filter:
            if args.write:
                path.write_bytes((before + start + shell_filter + end + after).encode())
            else:
                stale.append(str(path.relative_to(ROOT)))
    if stale:
        raise SystemExit("stale record syntax: " + ", ".join(stale))


if __name__ == "__main__":
    main()
