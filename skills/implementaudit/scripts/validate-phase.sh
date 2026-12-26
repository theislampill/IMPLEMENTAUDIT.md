#!/usr/bin/env bash
# validate-phase.sh — verify a phase spec has the required structure
#
# Usage: validate-phase.sh <path-to-phase-spec.md>
#
# Exits 0 if the spec has all required markers, sections, and non-placeholder content.
# Exits 1 on invalid input and 2 on usage errors or missing Python.

set -uo pipefail
# Exchange names and text with Git and Python as UTF-8, also on Windows.
export PYTHONUTF8=1

py=()
if command -v python >/dev/null 2>&1; then py=(python)
elif command -v python3 >/dev/null 2>&1; then py=(python3)
elif command -v py >/dev/null 2>&1; then py=(py -3)
fi

# Keep blank boundaries so an example cannot attach authority to a prior Step.
phase_python() {
  { cat <<'PY'
import re,sys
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

# END generated record syntax

def strict_read(script_dir, args, inputs, facts=None):
    """Load the verified reader once. A missing result cannot authorize a caller."""
    import hashlib, os, stat
    from pathlib import Path
    path = Path(script_dir).absolute() / "strict-reader.py"
    size = 215351
    try:
        initial = path.lstat()
        if (not stat.S_ISREG(initial.st_mode) or initial.st_size != size
                or getattr(initial, "st_file_attributes", 0) & 1024):
            raise ValueError("missing or invalid regular source")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags | getattr(os, "O_NOFOLLOW", 0)), "rb") as handle:
            if not os.path.samestat(initial, os.fstat(handle.fileno())):
                raise ValueError("source changed")
            source = handle.read(size + 1)
        if hashlib.sha256(source).hexdigest() != "d334b4d28389d81ae68e0157de93acd44c3de48e0f930b7e54c4fb9a95992452":
            raise ValueError("unexpected reader bytes")
        unit = {"__name__": "strict_records", "__file__": str(path)}
        exec(compile(source, str(path), "exec"), unit)
        return unit["check_observation"](args, inputs, facts or {}, source)
    except (Exception, SystemExit) as exc:
        raise ValueError("strict-reader.py: " + str(exc)) from exc

def phase_capture(path):
 import os,stat
 info=path.lstat()
 if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or getattr(info,'st_file_attributes',0)&1024:
  die(f'unsafe validation input: {path}')
 def stamp(st):
  return [st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_nlink,st.st_ctime_ns]
 fd=os.open(path,os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
 with os.fdopen(fd,'rb') as stream:
  opened=stamp(os.fstat(fd))
  if stamp(info)[:-1]!=opened[:-1]:die(f'validation input changed: {path}')
  data=stream.read(info.st_size+1)
  if len(data)!=info.st_size or opened!=stamp(os.fstat(fd)) or stamp(info)!=stamp(path.lstat()):
   die(f'validation input changed: {path}')
 return data,opened

def phase_bank(folder):
 import stat
 for p in sorted(folder.iterdir()):
  info=p.lstat()
  if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&1024:
   die(f'unsafe phase bank member: {p}')
  if stat.S_ISDIR(info.st_mode):yield from phase_bank(p)
  elif p.suffix.lower()=='.md':yield p

def current_fields(state_bytes):
 current=True
 fields={'Phase':[],'Status':[]}
 for line in live_lines(state_bytes.decode('utf-8-sig')):
  if line.startswith(('## ','##\t')):
   current=line[3:].strip(' \t').lower()=='current phase'
  elif current and line.lstrip().startswith('|'):
   cells=record_cells(line)
   if len(cells)==2 and cells[0] in fields:fields[cells[0]].append(cells[1])
 return fields

class PhaseSections:
    """Own section boundaries, numbered steps and their immediately attached fields."""
    names = ("Work", "Current state excerpts", "Acceptance criteria", "Mandatory commands",
             "Evidence required", "Maintenance notes", "Rollback", "Implementation steps",
             "Scope boundaries", "STOP conditions")
    free = {"Implementation steps", "Scope boundaries", "STOP conditions"}

    def __init__(self, lines):
        self.banks = {}
        self.steps = {}
        self.step_text = {}
        self.scopes = []
        self.errors = []
        body = None
        section = prior = None
        for line in lines:
            token = line.strip(" \t")
            near = line.strip()
            if near.startswith("##") and not near.startswith("###"):
                if (not near[2:].strip() or not token.startswith("##") or
                        re.match(r"^##\s*[^\S \t]", token)):
                    self.errors.append("malformed section heading")
            if near == "---" and token != near:
                self.errors.append("malformed section boundary")
                # Keep the current section. The separator cannot contribute a
                # bullet or connect a step to authority on the following line.
                prior = None
                continue
            title = re.fullmatch(r"##[ \t]+(.+)", token)
            if token == "---" or (title and title[1].strip()):
                body = section = prior = None
                if title:
                    for name in self.names:
                        pattern = re.escape(name) + ("" if name in self.free else r"\b")
                        if re.match(r"(?ai:"+re.escape(name)+")"+("" if name in self.free else r"\b"), title[1]):
                            section = name
                            group = self.banks.setdefault(name, [])
                            if group:self.errors.append("duplicate section: "+name)
                            body = []
                            group.append(body)
                            break
                        if re.match(pattern, title[1], re.I):
                            self.errors.append("non-ASCII section name: "+name)
                continue
            if body is not None:body.append(line)
            if re.match(r"^\s*mutation-authority\s*:",line,re.I):
                match = re.fullmatch(r"  mutation-authority:[ \t]*(\{.*\})[ \t]*",line)
                if not match or prior is None:
                    self.errors.append("expected one immediate mutation-authority line")
                else:self.steps[prior] = match[1]
            if re.match(r"^\s*Mutation scope\s*:",line,re.I):
                if line.startswith("Mutation scope:") and section == "Scope boundaries":
                    self.scopes.append(line)
                    if len(self.scopes)>1 or not line.partition(":")[2].strip():
                        self.errors.append("expected exactly one Mutation scope: field")
                elif not re.match(r"^[ \t]+Mutation scope:",line):
                    self.errors.append("expected exactly one Mutation scope: field")
            prior = None
            if section == "Implementation steps":
                match = re.match(r"^-\s+Step\s+([1-9][0-9]*):",line)
                if match and not re.fullmatch(r"step [0-9]+ title",line[match.end():].strip(),re.I|re.A):
                    prior = match[1]
                    if prior in self.steps:self.errors.append("Step numbers are not unique")
                    self.steps[prior] = None
                    self.step_text[prior] = line[match.end():]

    def require_unambiguous(self, refuse):
        if self.errors:refuse(self.errors[0])

    def sections(self,name):
        return self.banks.get(name, ())


PY
    cat
  } | "${py[@]}" -B - "$@"
}

if [[ ${1:-} == --mutation-authority || ${1:-} == --mutation-observation || ${1:-} == --mutation-live ]]; then
  mutation_mode="$1"
  phase_file="${2:-}"; shift 2 || true
  phase= step= repo_root= run_root=
  while [ "$#" -gt 0 ]; do
    [ "$#" -ge 2 ] || { printf 'validate-phase: missing value for %s\n' "$1" >&2; exit 2; }
    case "$1" in
      --phase) phase="${2:-}"; shift 2 ;;
      --step) step="${2:-}"; shift 2 ;;
      --repo-root) repo_root="${2:-}"; shift 2 ;;
      --run-root) run_root="${2:-}"; shift 2 ;;
      *) printf 'usage: validate-phase.sh --mutation-authority <phase-file> --step <N> --repo-root <repo-root> --run-root <run-root>\n' >&2; exit 2 ;;
    esac
  done
  for n in "$phase" "$step"; do
    [[ $n =~ ^[0-9]+$ ]] && [ "$n" -gt 0 ] 2>/dev/null || { printf 'validate-phase: mutation authority phase and step must be positive decimals\n' >&2; exit 1; }
  done
  [ -n "$phase_file" ] && [ -n "$repo_root" ] && [ -n "$run_root" ] || { printf 'validate-phase: mutation authority requires phase, repo root and run root\n' >&2; exit 2; }
  [ "${#py[@]}" -gt 0 ] || { printf 'validate-phase: Python is required for mutation authority\n' >&2; exit 2; }
  phase_work="$(mktemp -d)" || exit 1
  trap 'rm -rf "$phase_work"' EXIT
  observed="$(bash "$0" "$phase_file" --observe --digest 2>"$phase_work/observation")" &&
    [[ $observed =~ ^[0-9a-f]{64}$ ]] || {
      while IFS= read -r reason; do
        if [[ $reason == 'validate-phase: projection: '* ]]; then printf '%s\n' "$reason" >&2; fi
      done < "$phase_work/observation"
      printf 'validate-phase: mutation authority requires an ordinary valid phase\n' >&2
      exit 1
    }
  phase_snapshot="$phase_work/pair"
  mkdir "$phase_snapshot" || exit 1
  reader="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/read-canonical-pair.py"
  PYTHONDONTWRITEBYTECODE=1 "${py[@]}" -B "$reader" --run-root "$run_root" --output "$phase_snapshot" --native-guards
  reader_rc=$?
  case "$reader_rc" in
    0) roadmap_input="$phase_snapshot/native-ROADMAP.md" ;;
    3) roadmap_input="$run_root/ROADMAP.md" ;;
    *) printf 'validate-phase: canonical pair selection refused; root fallback is forbidden\n' >&2; exit 1 ;;
  esac
  PYTHONDONTWRITEBYTECODE=1 phase_python "$phase_file" "$phase" "$step" "$repo_root" "$run_root" "$roadmap_input" "$observed" "$mutation_mode" "$reader" >"$phase_work/authority.json" <<'PY'
import hashlib,json,os,stat
phase_file,phase_text,step_text,repo_text,run_text,roadmap_input,observed,mode,reader=sys.argv[1:]; phase_no=int(phase_text); step=int(step_text)
def die(s): print('validate-phase: mutation authority '+s,file=sys.stderr); raise SystemExit(1)
if any(part in ('.','..') for part in Path(phase_file).parts):
 die('phase path must be canonical without dot components')
repo,run,phase=(Path(os.path.abspath(x)) for x in (repo_text,run_text,phase_file))
try: run_rel=run.relative_to(repo).as_posix()
except ValueError: die('run root is outside supplied repository')
if phase != run/'phases'/f'phase-{phase_no}.md': die('phase path does not equal the run-root phase path')
for p in (phase, phase.parent, run):
 try:
  info = os.lstat(p)
  if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
   die(f'custody path is a symlink or reparse point: {p}')
 except OSError: die(f'custody path missing: {p}')
if not stat.S_ISREG(os.lstat(phase).st_mode): die('phase is not regular')
# Private observations bind the exact operands used by the historical
# projection. Native views have fresh snapshot inodes at every invocation.
private=mode!='--mutation-authority'
live=mode=='--mutation-live'
roadmap=Path(roadmap_input).absolute()
native=roadmap.name=='native-ROADMAP.md'
state=roadmap.with_name('native-STATE.md' if native else 'STATE.md')
inputs={}
identities={}
def observe(path):
 if not private:return path.read_bytes()
 temporary=path in (state,roadmap,roadmap.parent/'resolution.json') and native
 data,opened=phase_capture(path)
 name=path.name if temporary else path.relative_to(run).as_posix()
 identities[name]=[hashlib.sha256(data).hexdigest(),[] if temporary else opened]
 if name not in ('.claimed','resolution.json'):inputs[str(path)]=data
 return data
raw=observe(phase)
if hashlib.sha256(raw).hexdigest()!=observed: die('phase changed after observation')
text="\n".join(live_lines(raw.decode('utf-8-sig'), boundaries=True))
def one(name,source=text):
 rows=[line for line in source.splitlines() if re.match(re.escape(name)+r'[ \t]*:',line,re.I)]
 if len(rows)!=1 or not rows[0].startswith(name+':') or not rows[0].partition(':')[2].strip():
  die(f'expected exactly one {name}: field')
 return rows[0].partition(':')[2].strip()
# The label may be in bold type, as phase_identity reads it.
text=re.sub(r'(?m)^([*_]{1,3})Phase(?::\1|\1[ \t]*:)','Phase:',text)
try:named=phase_named(one('Phase',text))
except ValueError:named=None
if named!=str(phase_no):die('Phase header does not equal requested phase')
try:
 if not phase_identity(text.splitlines(),str(phase_no)):die('phase identity differs')
except ValueError as error:die(str(error))
if one('Run root')!=run_rel: die('Run root field does not equal supplied run root')
baseline=one('Baseline ref'); owner=one('Owner/source')
try: claim=observe(run/'.claimed').decode('utf-8').splitlines()
except OSError: die('claim metadata is missing')
ids=[x.split('=',1)[1] for x in claim if x.startswith('claim_id=')]
if len(ids)!=1 or not re.fullmatch(r'[0-9a-f]{32}',ids[0]): die('claim metadata lacks one v2 claim_id')
blocks=[]
physical=observe(roadmap).decode("utf-8-sig").splitlines() if roadmap.is_file() else []
lines=[line for _,line in iter_declarations(physical,blocks=blocks)]

def phase_matches(rows, fenced=False):
 # Retain the isolated headerless number/objective pair.
 active=len(rows)==1 and bool(re.fullmatch(r"\|[ \t]*\d+[ \t]*\|(?:[^|\\]|\\.)+\|",rows[0].strip(" \t")))
 other_table=False
 count=0
 physical_rows=list(roadmap_lines(rows))
 for i,raw in enumerate(physical_rows):
  line=raw.strip(" \t")
  if not line.startswith("|") and line.lstrip().startswith("|"):
   die("use ordinary ROADMAP table delimiters at column one")
  cells=record_cells(line)
  if not line.startswith("|"):
   active=other_table=False
   continue
  if not active:
   active=phase_header(cells)
   if active or other_table:continue
   # Outside the isolated pair, an unheaded row can veto but not grant.
   match=re.match(r"^\|[ \t]*([0-9]+)[ \t]*\|",line)
   if not match:
    # A note or separator alone cannot exempt later numbered rows.
    rule=record_cells(physical_rows[i+1]) if i+1<len(physical_rows) else []
    other_table=(len(cells)>1 and len(rule)==len(cells) and
                 (cells[0]=="#" or any(c.isalpha() for c in cells[0])) and
                 all(re.fullmatch(r":?-+:?",cell) for cell in rule))
    continue
   number=match[1]
  else:
   try: number=phase_number(cells)
   except ValueError as error: die(str(error))
   if not number:continue
  if fenced or raw[0].isspace():
   die("write each live ROADMAP phase row at column one outside code blocks; label an example block example")
  if number==str(phase_no):
   if not active:die('ROADMAP does not contain exactly one matching phase row')
   count+=1
 return count

if phase_matches(lines)!=1:die('ROADMAP does not contain exactly one matching phase row')
for label,body in blocks:
 if label!="example":phase_matches(body.splitlines(),fenced=True)
def pathok(x):
 return isinstance(x,str) and '\\' not in x and not re.match(r'^[A-Za-z]:',x) and not any(ord(c)<32 for c in x) and all(y not in ('','.','..') for y in x.split('/'))
layout=PhaseSections(text.splitlines())
layout.require_unambiguous(die)
scope_line=one('Mutation scope',"\n".join(layout.scopes))
def unique_pairs(pairs):
 d={}
 for k,v in pairs:
  if k in d: raise ValueError('duplicate JSON key')
  d[k]=v
 return d
def parse(name,line):
 try:return json.loads(line,object_pairs_hook=unique_pairs)
 except ValueError:die(name+' is not unique-key JSON')
scope=parse('Mutation scope',scope_line)
if type(scope)!=dict or list(scope)!=['in','out'] or not all(isinstance(scope.get(k),list) for k in ('in','out')): die('Mutation scope keys must be exactly in, out')
for k in ('in','out'):
 if not all(pathok(x) for x in scope[k]) or scope[k]!=sorted(set(scope[k]),key=str.encode): die(f'Mutation scope {k} paths must be unique sorted literals')
selected=layout.steps.get(str(step))
if selected is None:die('requested Step must carry exactly one immediate mutation-authority line')
auth=parse('mutation-authority',selected)
if type(auth)!=dict or list(auth)!=['operation','source','destination']: die('mutation-authority keys/order must be operation, source, destination')
op,source,dest=auth['operation'],auth['source'],auth['destination']
if op not in {'replace','patch','delete','move'} or not pathok(source): die('invalid operation or source')
if (op=='move' and (not pathok(dest) or dest==source)) or (op!='move' and dest is not None): die('invalid destination')
if any(x not in scope['in'] or x in scope['out'] for x in (source,dest) if x is not None): die('authority paths are outside Mutation scope')
def step_fields_ok(body):
    """has the text behind "Step N: " the fields target:, change:, verify: and expected: in this order, each once and with a letter or digit behind it? Needs only re.
    A name counts at the start, behind ";" and behind a dash (en, em, or "-" and "--" between blanks; a no-break space is a blank). In code marks, quotes or brackets it is text, and so it is anywhere else"""
    def hide(m): return re.sub(r'[\W_]', '.', m.group(0))      # its words stay, but nothing in it separates
    text = re.sub(r'''(`+)(?!`).+?(?<!`)\1(?!`)|(?<!\w)(?:"(?:\\.|[^"\\])*"|'[^']*')(?!\w)|[\u201c\u201e][^\u201c\u201d]*[\u201c\u201d]''', hide, body); n = 1
    while n: text, n = re.subn(r'\([^()]*\)|\[[^\[\]]*\]|\{[^{}]*\}', hide, text)      # brackets from the inside out
    name = r'[*_]{0,3}(target|change|verify|expected):'; at = list(re.finditer(r'(?:^|;|[\u2013\u2014]|(?<!\S)--?(?=\s))\s*' + name, text))
    values = [text[a.end():b] for a, b in zip(at, [m.start() for m in at[1:]] + [len(text)])]
    return [m.group(1) for m in at] == ['target', 'change', 'verify', 'expected'] and all(re.match(r'[^;]*?[^\W_]', v) and not re.match(r'\s*' + name, v) for v in values)
for step_number, body in layout.step_text.items():
    if not step_fields_ok(body.lstrip()):
        die(f'step {step_number} has not target, change, verify and expected in this order')
receipt={'phase':phase_no,'step':step,'run_root':run_rel,**auth,'mutation_scope':scope}
binding={'schema':'implementaudit.phase-mutation-authority-binding.v1','claim_id':ids[0],'owner_source':owner,'baseline_ref':baseline,**receipt}
def encode(data,sort=False):return json.dumps(data,separators=(',',':'),ensure_ascii=False,sort_keys=sort)
digest=hashlib.sha256(encode(binding,True).encode()).hexdigest()
projection={'schema':'implementaudit.phase-mutation-authority.v1',**receipt,'authority_binding_sha256':digest}
if private:
 before=list(phase_bank(phase.parent))
 if phase not in before:die('requested phase is absent from the phase bank')
 for p in before:
  if p!=phase:observe(p)
 if native:observe(roadmap.parent/'resolution.json')
 state_bytes=observe(state)
 if live:
  # The current table may precede its first heading in an older run.
  # Neither an admissible resume nor READY_TO_DISPATCH permits a write.
  fields=current_fields(state_bytes)
  if fields['Status']!=['IN_PHASE'] or len(fields['Phase'])!=1 or phase_named(fields['Phase'][0])!=str(phase_no):
   die('live mutation requires IN_PHASE and the requested current phase')
  script_dir=Path(reader).absolute().parent
  argv=['go',str(run),str(script_dir.parent/'templates'),str(phase_no),str(state),str(roadmap)]
  try:
   answer=strict_read(script_dir,argv,inputs,{'reference_stamps':identities})
   if not answer.startswith('READ and complete (going on with the run): the form is right and the facts fit;'):
    die('strict reader did not confirm the active mutation')
  except ValueError as error:die(str(error))
 if before!=list(phase_bank(phase.parent)):die('phase bank changed during validation')
 projection={'projection':projection,'inputs':identities,'owner_source':owner,'baseline_ref':baseline,'live':live}
sys.stdout.write(encode(projection)+'\n')
PY
  authority_rc=$?
  [ "$authority_rc" -eq 0 ] || exit "$authority_rc"
  if [ "$reader_rc" -eq 0 ]; then
    PYTHONDONTWRITEBYTECODE=1 "${py[@]}" -B "$reader" --run-root "$run_root" --output "$phase_snapshot" \
      --native-guards --verify-current || exit 1
  elif [[ "$mutation_mode" != --mutation-authority ]]; then
    PYTHONDONTWRITEBYTECODE=1 "${py[@]}" -B "$reader" --run-root "$run_root" --output "$phase_snapshot" \
      --native-guards --verify-current
    [[ $? == 3 ]] || { printf 'validate-phase: mutation pair selection changed\n' >&2; exit 1; }
  fi
  # Preserve the actual phase path for capture validation. Recheck the
  # original bytes after pair receiving and before exposing any JSON.
  if ! actual="$("${py[@]}" -B -c 'import hashlib, pathlib, sys
phase = pathlib.Path(sys.argv[1])
if phase.is_symlink() or not phase.is_file():
    sys.exit(1)
sys.stdout.buffer.write(hashlib.sha256(phase.read_bytes()).hexdigest().encode("ascii"))' "$phase_file")" ||
     [[ ! $actual =~ ^[0-9a-f]{64}$ ]]; then
    printf 'validate-phase: mutation authority final phase read unavailable\n' >&2
    exit 1
  fi
  if [[ $actual != "$observed" ]]; then
    printf 'validate-phase: mutation authority phase changed before publication\n' >&2
    exit 1
  fi
  cat "$phase_work/authority.json"
  exit 0
fi

fail() {
  printf 'validate-phase: %s\n' "$*" >&2
  exit 1
}

phase_file="${1:-}"
[ -n "$phase_file" ] || { printf 'usage: validate-phase.sh <phase-file> | --explain\n' >&2; exit 2; }

if [ "$phase_file" = "--explain" ]; then
  cat <<'EXPLAIN'
validate-phase: a filled phase spec requires —
  markers: IMPLEMENTAUDIT_PHASE_START, IMPLEMENTAUDIT_PHASE_VERIFY,
           AGENTS_UPDATE_DECISION, CONTINUITY_DECISION, IMPLEMENTAUDIT_PHASE_DONE
  header fields: Task, Type, Run root, Baseline ref, Owner/source,
                 Audit object, Depends on phases
  sections: ## Current state excerpts; ## Work;
            ## Acceptance criteria (>=1 non-placeholder `- [ ]` item);
            ## Mandatory commands (>=1 non-placeholder `- <command>` list item
            with expected success shape);
            ## Evidence required (>=1 non-placeholder `- <evidence>` item);
            ## Rollback / defer path; ## Maintenance notes
  reconstructibility (#50): vague step language always fails; newly authored
            specs carry ## Implementation steps (ordered, each step with
            target: exact file/symbol, verify: command, expected shape),
            ## Scope boundaries with Out of scope:, and plan-specific
            ## STOP conditions; specs without ordered steps pass as legacy
            with a warning
  unit sizing (#83): new specs with 3+ `- Unit N:` items carry
            `unit_independence` and approved `change_class`; legacy specs warn
  local class: select literal executables and verbs after redirects and
            supported env, sudo, command and time options. Reject opaque
            wrappers, unresolved selectors and external actions. See
            planning-depth.md for scope. Require separate runtime authority.
  lossless capture (#74): newly authored mandatory-command rows carry
            `coverage: full`, a matching whole-output `capture:` path, and no
            live tail/head pipeline; historical rows pass with a warning
  census discipline (#79): `claim:` evidence rows using completeness
            language carry full-capture plus population/count/enumerator
            metadata; honest samples stay partial-corpus claims
  sidecar status: literal `Markdown fallback:` field (any value)
Canonical filled examples (source repo only): fixtures/run-root-example/phases/phase-1.md (brownfield)
and (source repo only) fixtures/phase-design/dmadv-greenfield-phase.md (greenfield);
the blank skeleton ships as templates/phase-goal.txt.
EXPLAIN
  exit 0
fi

[ -f "$phase_file" ] || fail "phase file not found: $phase_file"
[ "${#py[@]}" -gt 0 ] || { printf 'validate-phase: Python is required for phase validation\n' >&2; exit 2; }
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

errors=0

err() {
  printf 'validate-phase: ERROR: %s\n' "$*" >&2
  errors=$((errors + 1))
}

# Retained observation only. This mode cannot issue a digest or a grant.
snapshot_identity=
if [[ ${3:-} == --retained-run ]]; then
  [[ $# == 4 && $2 == --observe && -n $4 ]] || fail "invalid retained observation"
  snapshot_identity="$4"
fi
content="$(phase_python "$phase_file" "$snapshot_identity" "${3:-}" "$(cd "$script_dir" && printf '%s\n' *)" "$script_dir" "${2:-}" <<'PY'
import hashlib,os

def _is_reparse(p):
    if p.is_symlink():
        return True
    try:
        return bool(getattr(p.lstat(), "st_file_attributes", 0) & 0x400)
    except OSError:
        return False

def _phase_run_root_and_anchor(abs_p):
    # Compare components with the same host semantics as the authority
    # path. Keep the spelling for physical reads. A nearer phase bank can
    # narrow the logical root but never shorten the outer alias walk.
    banks = [p for p in abs_p.parents if os.path.normcase(p.name) == "phases"]
    if not banks:
        return abs_p.parent.parent, None
    nearest = banks[0]
    walk = banks[-1]
    for bank in banks:
        parent = bank.parent
        if (os.path.normcase(parent.name) == os.path.normcase(".IMPLEMENTAUDIT")
                or (os.path.normcase(parent.parent.name) == "runs" and
                    os.path.normcase(parent.parent.parent.name) == os.path.normcase(".IMPLEMENTAUDIT"))):
            walk = bank
            break
    return nearest.parent, walk

def _run_after_walk(abs_p, fallback, walk):
    # A directory named phases inside a selected run may itself be a
    # plain grouping directory. Prefer the closest actual run boundary
    # within the walk. Never adopt a sibling or read a marker's payload.
    if walk is None:
        return fallback
    for bank in abs_p.parents:
        if os.path.normcase(bank.name) != "phases":
            continue
        candidate = bank.parent
        # Any run marker prevents ascent. In particular a legacy projection
        # can have a claim and roadmap without STATE. This narrows the
        # boundary only, never granting authority from marker presence.
        if any(os.path.lexists(candidate / n) for n in (".claimed", "ROADMAP.md", "STATE.md")):
            return candidate
        if bank == walk:
            break
    return fallback

raw_arg = sys.argv[1]
phase_path = Path(raw_arg)
abs_phase_path = Path(os.path.abspath(raw_arg))
run_root_anchor, phases_anchor = _phase_run_root_and_anchor(abs_phase_path)
if _is_reparse(phase_path):
    raise SystemExit("validate-phase: unsupported external read dependency: aliased phase")
real_raw = os.path.normcase(os.path.realpath(raw_arg))
real_abs = os.path.normcase(os.path.realpath(str(abs_phase_path)))
if real_raw != real_abs:
    raise SystemExit("validate-phase: unsupported external read dependency: aliased phase")
if phases_anchor is not None:
    cur = abs_phase_path
    while True:
        if _is_reparse(cur):
            raise SystemExit("validate-phase: unsupported external read dependency: aliased phase")
        if cur == phases_anchor:
            break
        cur = cur.parent
    run_root_anchor = _run_after_walk(abs_phase_path, run_root_anchor, phases_anchor)
    real_root = os.path.realpath(str(run_root_anchor))
    logical_phase = os.path.join(real_root, os.path.relpath(str(abs_phase_path), str(run_root_anchor)))
    if real_raw != os.path.normcase(logical_phase):
        raise SystemExit("validate-phase: unsupported external read dependency: aliased phase")
if ".." in phase_path.parts:
    raw_cur = Path(os.getcwd()) if not os.path.isabs(raw_arg) else Path(os.path.splitdrive(raw_arg)[0] + os.sep)
    norm_anchor = os.path.normcase(str(run_root_anchor))
    for part in phase_path.parts:
        if part in ("", os.sep, "/", "."):
            continue
        if part == "..":
            raw_cur = raw_cur.parent
            continue
        raw_cur = raw_cur / part
        if _is_reparse(raw_cur):
            if phases_anchor is None or Path(os.path.normcase(os.path.abspath(str(raw_cur)))).is_relative_to(Path(norm_anchor)):
                raise SystemExit("validate-phase: unsupported external read dependency: aliased phase")
if phase_path.is_file() and phase_path.lstat().st_nlink != 1:
    raise SystemExit("validate-phase: unsupported external read dependency: aliased phase")

def die(message):
    sys.stderr.write("validate-phase: " + message + "\n")
    raise SystemExit(1)

# The historical observation and digest feed bare projections and
# disposition checks. Retained publication instead needs a strict form.
ordinary = sys.argv[6] != "--observe"
if ordinary or sys.argv[2]:
    phase_bytes, phase_stamp = phase_capture(phase_path)
else:
    phase_bytes = phase_path.read_bytes()
try:
    text = "\n".join(live_lines(phase_bytes.decode("utf-8-sig"), boundaries=True))
except UnicodeDecodeError:
    raise SystemExit("validate-phase: phase must be UTF-8")

def quoted(value):
    if isinstance(value,str) and ("\0" in value or "\\x" in value):
        return value.replace("\\","\\\\").replace("\0","\\x00")
    return value

def field(name):
    found = re.findall(rf"(?mi)^[ \t]*{re.escape(name)}[ \t]*:[ \t]*(.*)$", text)
    if len(found) > 1:
        die(f"duplicate field: {name}")
    if found and not found[0].strip():
        die(f"empty field: {name}")
    return found[0].strip() if found else None

SHARED_FIELD_NAMES = {
    "claim", "coverage", "capture", "range", "omission",
    "population_definition", "population_size", "examined_count",
    "enumeration_source",
}



lines = text.splitlines()
def placeholder(value, words):
    # A value is a placeholder only as a whole. A real record can mention
    # such a word. An item that begins with an unfilled field is not filled.
    return value.startswith("{{") or bool(re.fullmatch(
        r"(?:\[[ x]\]\s*)?(?:step\s+[0-9]+\s*:\s*)?(?:tbd|todo|n/a|placeholder|" + words + r")\s*[.:]?", value, re.I))

layout = PhaseSections(lines)
sections = layout.sections

def section_items(name, continuation=True, free=False):
    items = []
    for bank in sections(name):
        start = len(items)
        for line in bank:
            value = line.strip()
            if value.startswith("-"):
                items.append(value[1:].strip())
            elif len(items)>start and value and continuation and (free or line[:1].isspace()):
                items[-1] += " " + value
    return [item for item in items if item] if free else items

new_format = bool(sections("Implementation steps"))

def check_units():
    independence = field("unit_independence")
    change_class = field("change_class")


    unit_count = sum(len(re.findall(r"(?mi)^\s*-\s+Unit\s+\d+\s*:", "\n".join(bank)))
                     for bank in sections("Work"))

    if bool(independence) != bool(change_class):
        die("unit_independence and change_class must be declared together")

    if unit_count >= 3 and not independence:
        if new_format:
            die("3+ declared units require unit_independence and change_class")
        sys.stderr.write(
            "validate-phase: WARNING legacy spec — 3+ unit declarations lack "
            "unit_independence and change_class; newly authored specs require both\n")
        return

    if not independence:
        return

    if not (independence == "independent"
            or re.fullmatch(r"ordered\([^()\r\n]+\)", independence)):
        die("unit_independence must be independent or ordered(<reason>)")

    approved = set("reversible-local reversible-local-multi reversible-deployed "
                   "irreversible-local irreversible-external unknown".split())
    if change_class not in approved:
        die("invalid change_class")

    if change_class in {"irreversible-external", "unknown"} and re.search(
            r"(?i)\b(per\s+batch|one\s+review\s+per\s+batch|amortiz\w*)\b", text):
        die("irreversible-external keeps full ceremony per unit")

def check_commands():
    def shared_fields(item, names=SHARED_FIELD_NAMES):
        """Parse the #74/#79 evidence-row fields once and reject near misses."""
        result = {}
        for left, right, quoted_capture in _segments(item):
            # Field extent has one owner. An undecided quoted capture is
            # never read as a shorter value.
            if quoted_capture is None:
                die("ambiguous command metadata boundary: " + quoted(item))
            segment = item[left:right].strip()
            match = re.match(
                r"^([A-Za-z][A-Za-z0-9_ -]*?)\s*([:=])\s*(.*)$", segment)
            if not match:
                continue
            raw_name, separator, raw_value = match.groups()
            normalized = re.sub(r"[-\s]+", "_", raw_name.casefold())
            if normalized not in names:
                continue
            raw_prefix = segment[:match.start(2)]
            if separator != ":" or raw_prefix != raw_prefix.rstrip() or \
                    raw_name.casefold() != normalized:
                die(f"malformed evidence field `{raw_name}{separator}`; "
                    f"use `{normalized}: <value>`")
            if normalized in result:
                die(f"duplicate evidence field `{normalized}:` in row: {quoted(item)}")
            result[normalized] = raw_value.strip()
        if "capture" in result:
            result["capture"] = capture_name(result["capture"])
            contained(result["capture"], item)
        return result


    def usable(raw):
        return bool(raw) and not raw.startswith("{{") and raw.casefold() not in {
            "tbd", "todo", "n/a", "placeholder"}


    def require_coverage_shape(item, fields):
        coverage = fields.get("coverage", "").casefold()
        if "coverage" in fields and coverage not in {"full", "partial"}:
            die("invalid coverage tag (allowed: full / partial): " + quoted(item))
        if coverage == "partial":
            missing = [name for name in ("range", "omission")
                       if not usable(fields.get(name, ""))]
            if missing:
                die("`coverage: partial` requires explicit `range:` and "
                    "`omission:`: " + quoted(item))
        if coverage == "full" and re.search(
                r"warning:\s*truncated output", item, re.I):
            die("truncation marker contradicts `coverage: full`: " + quoted(item))

    # #3: tag every new command with its tested property and scope. Authorization
    # is separate. A completely untagged legacy bank receives a warning.

    CONTROL_FIELDS = ("paraphrase_control", "inversion_control", "forbidden_instruction_phrases")
    change_class = field("change_class")
    local = change_class in {"reversible-local", "reversible-local-multi", "irreversible-local"}
    # A local class also refuses a command that names an outside action:
    # deploy, publish or release as a word or between colons and hyphens,
    # docker push, kubectl apply, terraform apply, or a file of such a name
    # that the command runs, in any letter case. An option, a word with a
    # capital letter, a file that is not run and an operand of a program in
    # OPERANDS_ONLY name none.
    OPERANDS_ONLY = frozenset(
        "[ awk basename cat cd chmod cmp cp cut diff dirname dotnet du echo egrep fgrep file find git grep head jq "
        "less ln ls md5sum mkdir mv printf pytest readlink realpath rg rm rmdir sed sha256sum sort stat tail tar "
        "test touch tree uniq unzip wc zip".split())
    # Interpreters: options that take the next word, and the letters of
    # those that run a text or only check the syntax.
    INTERPRETERS = {
        "bun": ("-c -r --config --cwd --env-file --preload", "ep"),
        "deno": ("-L -c --config --import-map --lock --log-level", ""),
        "lua": ("-l", "e"),
        "node": ("-C -r --conditions --env-file --experimental-loader --import --loader --require --title", "cep"),
        "perl": ("-C -D -F -I -M -m -x", "Ece"),
        "php": ("-c -d -z", "lr"),
        "python": ("-W -X --check-hash-based-pycs", "c"),
        "ruby": ("-C -E -I -r", "ce"),
        "ts-node": ("-O -P -r --compilerOptions --cwd --project --require", "ep"),
        "tsx": ("-r --import --require --tsconfig", "cep"),
    }
    READS_CLUSTER = frozenset("api-resources api-versions auth cluster-info config describe diff explain get logs top version wait".split())
    PACKAGE_VERBS = frozenset("add audit ci i info install list ls outdated pack remove t test uninstall view why".split())
    # Behind these options `release` is a kind of build or a folder.
    BUILD_OPTION = re.compile(r"--?(?:[Cbco]|(?i:build-?type|config(?:uration)?|flavou?r|mode|out(?:put)?(?:-?dir)?|preset|profile|variant))")

    def bare(word):
        # Without the version of a package or the arguments of a task.
        return re.sub(r"(?<=.)(?:@[\w.^~-]*|\[[^\]]*\])$", "", word)

    def action_word(word):
        # In //ops:deploy or @acme/web:deploy a folder or package stands in front.
        word = re.sub(r"^[\w@./-]*/[\w.-]*(?=:)", "", bare(word))
        return not re.search(r"[/\\=\s]|\.\w+$", word) and any(part in actions for part in re.split(r"[:-]", word))

    def action_file(word):
        # A program, script, playbook or workflow file, with or without an ending.
        name = bare(word).replace("\\", "/").rsplit("/", 1)[-1].lower()
        stem, ending, _ = name.partition(".")
        return not re.search(r"\.(?:spec|tests?)\.\w+$", name) and (
            stem in actions or stem.partition("-")[0] in ("deploy", "publish") or not ending and action_word(name))

    def acts_remotely(word):
        # A workflow or a playbook. Any word of its name counts, as in npm-publish.yml.
        return not actions.isdisjoint(re.split(r"\W+", word.lower()))

    def names_action(words):
        # Main text such as "npm run deploy" can stand in one argument.
        return any(action_word(part) for before, word in zip(["", *words], words) if not word.startswith("-")
                   and not (word == "release" and BUILD_OPTION.fullmatch(before)) for part in word.split())

    def simple_commands(text):
        # The simple commands in the program text of a shell.
        for part in re.split(r"[;|&()\n]+", text):
            words = re.sub(r"['\"$\x60]", " ", part).split()
            while words and words[0] in ("!", "{", "do", "else", "if", "then", "until", "while"):
                words.pop(0)
            if words:
                yield words

    def outward(words):
        while words and re.match(r"[A-Za-z_]\w*=", words[0]):
            words = words[1:]
        if not words:
            return False
        if action_file(words[0]):
            return True
        tool, rest = program_name(words[0]), words[1:]
        if tool in ("docker-compose", "podman-compose"):
            tool, rest = "docker", ["compose", *rest]
        interpreter = (_INTERPRETER.fullmatch(tool) or tool in ("ts-node", "tsx")) and rest[:1] != ["x"]
        if interpreter:
            tool = re.sub(r"[0-9.]+$", "", tool)
        tool = _PROGRAM_ALIASES.get(tool, tool)
        if tool == "find" and (runs := [at for at, word in enumerate(rest) if word in _FIND_RUNS]):
            return any(outward(rest[at+1:]) for at in runs)
        if tool == "git" and operands_behind(rest, options["git"][1])[:1] == ["flow"]:
            return "publish" in rest
        if tool in OPERANDS_ONLY:
            return False
        texts = list(shell_texts(words))
        if any(outward(command) for _, text in texts for command in simple_commands(" ".join(text))):
            return True
        if any(at == 0 for at, _ in texts) or tool == "ssh":
            return False
        if tool in _SHELL or tool in ("pwsh", "powershell"):
            _, rest = shell_operands(rest) if tool in _SHELL else powershell_operands(tool, rest)
            cut = rest.index("--") if "--" in rest else len(rest)
            return (any(map(action_file, rest[:cut][:1])) or tool in _SHELL and names_action(rest[1:cut])
                    or outward(rest[cut+1:]))
        if interpreter:
            values, ends = INTERPRETERS.get(tool, ("", "e"))
            while rest and (rest[0].startswith("-") or tool in ("bun", "deno") and rest[0] == "run"):
                option = rest[0]
                for at, letter in enumerate(option[1:] if option[1:2] != "-" else "", 2):
                    if tool == "python" and letter == "m":
                        return outward(option[at:].split() + rest[1:])
                    if letter in ends:
                        return False
                    if "-" + letter in values.split():
                        break
                if option in ("--check", "--eval", "--print"):
                    return False
                rest = rest[1:] if option == "run" else behind_option(rest, values)
            return any(map(action_file, rest[:1])) or names_action(rest)
        if tool == "ansible-playbook":
            return (not {"--syntax-check", "--check", "-C", "--list-hosts", "--list-tasks", "--list-tags"} & set(rest)
                    and any(acts_remotely(word) for word in rest if not word.startswith("-")))
        if tool in build:
            values = build[tool][1]
            while rest := operands_behind(rest, values):
                if action_word(rest[0]):
                    return True
                rest = rest[1:]
            return False
        # Follow the words of the program to the one that it starts.
        whole = rest
        key, rest, other = program_started(tool, rest)
        if other is not None:
            # npm exec, npx, pnpm exec and yarn exec also take a whole command as text.
            texts = [word[7:] for word in whole if word.startswith("--call=")]
            if tool in ("npm", "npx", "pnpm", "yarn"):
                texts += [command.pop(0) for command in other if command and " " in command[0]]
            return any(map(outward, other)) or any(outward(command) for text in texts for command in simple_commands(text))
        if tool == "gh":
            if rest[:2] == ["workflow", "run"]:
                named = operands_behind(rest[2:], "-F -R -f -r --field --raw-field --ref --repo")[:1]
                return any(map(acts_remotely, named))
            return rest[:1] == ["release"] and operands_behind(rest[1:], "-R --repo")[:1] not in (
                [], ["view"], ["list"], ["download"], ["verify"], ["verify-asset"])
        if tool == "docker":
            words = key.split()[1:] + rest
            return words[:1] == ["push"] or words[:1] in (["compose"], ["image"], ["stack"]) and words[1:2] in (["push"], ["deploy"])
        if tool == "kubectl":
            return rest[:1] == ["apply"] or not READS_CLUSTER & set(rest[:1]) and names_action(rest)
        if tool == "terraform":
            return rest[:1] == ["apply"]
        if tool in ("npm", "pnpm", "yarn"):
            return not PACKAGE_VERBS & set(rest[:1]) and names_action(rest[:rest.index("--")] if "--" in rest else rest)
        parts = " ".join(whole).split()
        return names_action(whole) or any(pair in (("docker", "push"), ("kubectl", "apply"), ("terraform", "apply"))
                                          for pair in zip(map(program_name, parts), parts[1:]))

    def readings(stage):
        # The words of a stage, and once more with each backslash outside
        # quotation marks as the separator of a Windows path.
        words = (stage.executable, *stage.args)
        yield [str(word) for word in words]
        yield [word.raw.replace("\\", "/") if re.fullmatch(r"[\w.:~@+\\/-]+", word.raw) else str(word) for word in words]

    # The scripts of this skill, in the spellings that its documents print.
    SHIPPED = re.compile(
        r"(?:\$\{IMPLEMENTAUDIT_SKILL_DIR(?::-(?:[^${}\s]*/)?skills/implementaudit)?\}|\$IMPLEMENTAUDIT_SKILL_DIR|"
        r"(?:(?:~|\$HOME|\$\{HOME\}|[A-Za-z]:)?/|\./)?(?:(?!\.\.?/)[^/$\x60\"'*?\[\]{}~<>|&;\x00-\x1f]+/)*skills/implementaudit)"
        r"/scripts/([^/]+)")
    def shipped(word):
        spelled = word.raw.replace('"', "") if variable in word else word.replace("\\", "/")
        match = SHIPPED.fullmatch(spelled)
        return bool(match) and match[1] in sys.argv[4].split()

    # Another script of a local class is a file inside the tree. Its path can
    # have spaces and letters outside ASCII. Windows PowerShell joins its
    # words, so a space ends the name there, and it reads dashes and
    # quotation marks outside ASCII as its own.
    TREE_SCRIPT = re.compile(r"(?:\./)?(?:(?!\.\.?/)[^\s/:*?\"<>|~$+\x00-\x1f\x7f-][^/:*?\"<>|\x00-\x1f\x7f]*/)*"
                             r"(?!\.\.?$)[^\s/:*?\"<>|~$+\x00-\x1f\x7f-][^/:*?\"<>|\x00-\x1f\x7f]*")

    # This is a declaration check. Never evaluate any part of the command.
    # Keep lexical adjacency (an IO number must touch its redirect) and
    # distinguish quoted data from control operators before removing quotes.
    def classify(stage):
        if stage.tool is None:
            return True
        tool = stage.tool
        # A drive-relative executable has an implicit per-drive directory.
        # It is neither a classified bare name nor a fixed directory path.
        if any(exe and re.match(r"^[A-Za-z]:(?![/\\])", exe)
               for exe in (*stage.wrappers, stage.executable)):
            return True
        words = list(reversed(stage.args))
        if tool in ("sh", "bash", "dash", "zsh", "ksh", "pwsh", "powershell", "cmd"):
            # A named script inside the tree remains supported. Inline code,
            # a device, any other path and a moved directory are opaque.
            # Each family has its own command line. A POSIX option belongs
            # to a POSIX shell: PowerShell reads `-e` as encoded code.
            posix = tool in ("sh", "bash", "dash", "zsh", "ksh")
            flags = ("-e", "-u", "-x", "-eu", "--noprofile", "--norc") if posix else ("--noprofile",) if tool == "pwsh" else ()
            while words and words[-1] in flags:
                words.pop()
            moved = any(wrapper in _MOVES_DIRECTORY and _MOVES_DIRECTORY[wrapper].match(option)
                        for wrapper, option, _, _ in stage.options)
            # Windows PowerShell joins its operands into command text.
            # Require an unambiguous command start, not a numeric expression
            # or splat. Explicit ./ disambiguates a digit-leading directory.
            # A backslash can name a module command. Later words have a
            # bounded alphabet, not a guarantee of verbatim argv delivery.
            # cmd without /c reads stdin and /c is outside this grammar.
            name = words[-1].replace("\\", "/") if words else ""
            if tool == "powershell":
                name = re.sub(r"[^\x00-\x7f\s\u2010-\u201f]", "x", name)
            inline = tool == "cmd" or (tool == "powershell" and (
                not words or "/" not in name
                or not re.match(r"(?:[A-Za-z_]|[.](?![0-9]))", name)
                or ("\\" in words[-1] and not words[-1].lower().endswith(".ps1"))
                or not all(re.fullmatch(r"[A-Za-z0-9_./\\=:-]+", word) for word in words[:-1])))
            if posix and words and shipped(words[-1]):
                # A command that the script starts is judged by itself.
                behind = stage.args[len(stage.args)-len(words)+1:]
                return moved or "--" in behind and classify(Invocation(behind[behind.index("--")+1:]))
            return (not words or unresolved(words[-1]) or moved or inline or
                    not (_SCRIPT_FILE if tool == "powershell" else TREE_SCRIPT).fullmatch(name))
        if tool in ("publish", "deploy", "release", "eval", "exec", "xargs", "nohup", "timeout", "builtin",
                    "source", ".", "if", "then", "else", "while", "until", "for", "case", "coproc",
                    "nice", "ionice", "stdbuf", "setsid", "chrt", "taskset", "flock", "doas", "busybox"):
            # A keyword or a launcher that runs its operand hides the real
            # program. This list is finite. Other launchers stay unknown.
            return True
        tool = {"mvnw": "mvn", "gradlew": "gradle", "gmake": "make"}.get(tool, tool)
        if tool not in options:
            return False
        if tool in build:
            # Option termination applies to every subsequent goal of this
            # invocation. Only a new executable starts a new option list.
            state = {"options": True}
            while words:
                goal = verb(tool, words, state)
                if goal is None or (goal and goal.unstable):
                    return True
                if re.match(r"[A-Za-z_]\w*(?:[+:?]?=)", goal):
                    continue
                if unresolved(goal) or goal.lower().split(":")[-1] in actions:
                    return True
            return False
        action = verb(tool, words)
        if ((tool == "docker" and action in ("image", "stack", "compose")) or
                (tool in ("npm", "pnpm", "yarn") and action in ("run", "run-script"))):
            action = verb(tool, words)
        if unresolved(action):
            return True
        action = action.lower()
        if tool == "gh" and action == "release":
            return verb(tool, words) not in ("view", "list", "download", "verify", "verify-asset")
        return (action in actions or
                tool == "twine" and action == "upload" or
                tool == "git" and action == "send-email" or
                tool in ("git", "docker") and action == "push" or
                tool in ("kubectl", "terraform") and action == "apply")

    items = []
    covered = []
    tagged = []
    root = run_root_anchor
    if sys.argv[2]:
        # The retained directory supplies the bytes, not the path identity.
        logical = Path(sys.argv[2])
        if not logical.is_absolute() or ".." in logical.parts:
            die("invalid retained run identity")
        if phase_member(abs_phase_path.relative_to(abs_phase_path.parent.parent).as_posix()) is None:
            die("retained observation requires a numbered phase")
        root = logical
    def contained(capture, item):
        # The same logical anchor that DONE uses. Physical checks stay there.
        outside = capture_foreign(capture, root) if usable(capture) else None
        if outside:
            die("unsupported external read dependency: foreign " + outside + " capture: " + quoted(item))
    def declaration_error(message):
        die(quoted(message))
    command_lines = (line for bank in sections("Mandatory commands")
                     for line in ("## Mandatory commands", *bank))
    for item in mandatory_commands(command_lines):
        row = Declaration(item, declaration_error)
        command, fields = row.command, row.fields
        if local and any(classify(stage) or stage.tool and any(map(outward, readings(stage))) for stage in row.stages):
            die(f"{change_class} cannot authorize external mutation commands\n"
                f"validate-phase: refused command row: {quoted(item)} (a command that this check cannot read refuses too)")
        if not command or placeholder(command, "command [0-9]+"):
            continue
        items.append(item)
        contained(row.capture, item)
        if "property" in fields or "coverage" in fields:
            if not usable(fields.get("expected")):
                die("tagged mandatory command needs expected success shape: " + quoted(item))
        elif not re.search(r"\b(expected|expects|exit 0|passes|pass|no errors|outputs?|last ~?10 lines)\b", item, re.I):
            die("mandatory command needs expected success shape: " + quoted(item))
        require_coverage_shape(item, fields)
        if "coverage" in fields:
            covered.append(row)
        if "property" not in fields:
            continue
        tagged.append(item)
        kind = fields["property"].casefold()
        if kind not in {"structural", "behavioral", "provenance"}:
            die("invalid evidence property tag (authorization is a separate gate): " + quoted(item))
        if not usable(fields.get("scope")):
            die("property-tagged command lacks `scope:`: " + quoted(item))
        if kind == "behavioral":
            acceptance = fields.get("acceptance", "").casefold()
            if not acceptance:
                die("missing `acceptance:`: " + quoted(item))
            if acceptance not in {"free-text", "non-textual"}:
                die("bad `acceptance:`: " + quoted(item))
            if acceptance == "free-text":
                for key in CONTROL_FIELDS:
                    if not usable(fields.get(key)):
                        die(f"missing `{key}:`: " + quoted(item))

    if not items:
        die("## Mandatory commands needs at least one non-placeholder list item")
    for group, label, legacy in ((tagged, "tagged", "spec"), (covered, "coverage-tagged", "coverage bank")):
        if not group:
            sys.stderr.write(f"validate-phase: WARNING legacy {legacy} - new commands require property, scope and coverage\n")
        elif len(group) != len(items):
            die(f"## Mandatory commands mixes {label} and untagged items")

    captures = set()
    for row in covered:
        item, fields, target = row.source, row.fields, row.capture
        value = fields["coverage"].casefold()
        if not usable(fields.get("capture", "")):
            die('coverage-tagged mandatory command lacks a concrete `capture:` file: ' + quoted(item))
        if not usable(target):
            die("full capture requires a nonempty literal target")
        key = row.location(root)[3]
        if key in captures:
            die("mandatory commands must not share a capture file")
        captures.add(key)
        row.whole(declaration_error)
        if value == "partial":
            die('mandatory commands require `coverage: full`; partial capture is diagnostic only: ' + quoted(item))

    # #79: complete claims need lossless capture and a mechanical denominator.
    # Supplying those fields for a sample does not make it a census.
    CENSUS_FIELDS = (
        "population_definition", "population_size", "examined_count",
        "enumeration_source",
    )
    CENSUS_WORD = re.compile(
        r"\b(?:all|every|complete|no\s+remaining|none\s+remaining)\b", re.I)
    # Only a terminal residual clause is exempt; later assertions remain visible.
    RESIDUAL_CLAUSE = re.compile(
        r"(?:^|(?<=[,;.!?]))\s*(?:with\s+)?all\s+"
        r"(?:other|remaining)\s+"
        r"(?:mappings|members|records|items|cases|rows|files|inputs|results)\s+"
        r"(?:(?:are|remain)\s+)?(?:unresolved|unexamined|unknown)"
        r"(?=\s*[.!?]?\s*$)", re.I)
    N_OF_N = re.compile(r"\b(\d+)\s+of\s+\1\b|\b(\d+)\s*/\s*\2\b", re.I)
    MECHANICAL = re.compile(
        r"^(?:git\s+(?:ls-tree|ls-files)\b|"
        r"rg\s+--files\b|find\b|fd\b|os\.walk\s*\(|"
        r"(?:pathlib\.)?path\s*\(.+\)\.(?:glob|rglob)\s*\(|"
        r"glob(?:\.glob)?\s*\(|gh\s+\S+\s+list\b|get-childitem\b)", re.I)
    TRUNCATING_ENUMERATOR = re.compile(
        r"(?<!\|)\|(?!\|)|(?:^|\s)-Tail\s+\d+\b|"
        r"Select-Object\s+-Last\b",
        re.I,
    )
    NATIVE_ENUMERATOR_LIMIT = re.compile(
        r"(?:^|\s)(?:--max-results|--max-count|-m)(?:=|\s)|"
        r"(?:^|\s)-quit(?:\s|$)",
        re.I,
    )


    def explicit_members(source):
        match = re.fullmatch(
            r"explicit[- ]list\s*(?:\((.*)\)|\[(.*)\]|:\s*(.+))", source,
            re.I)
        if not match:
            return None
        payload = next(group for group in match.groups() if group is not None)
        members = [member.strip() for member in payload.split(",")]
        if not members or any(not member for member in members):
            die("census explicit list contains an empty member")
        if len(members) != len(set(members)):
            die("census explicit list contains duplicate members")
        return members

    for item in section_items("Evidence required"):
        fields = shared_fields(item)
        require_coverage_shape(item, fields)
        claim = fields.get("claim", "")
        census_claim = bool(claim and (
            CENSUS_WORD.search(RESIDUAL_CLAUSE.sub("", claim)) or N_OF_N.search(claim)))
        census_present = [name for name in CENSUS_FIELDS if name in fields]

        if census_present and len(census_present) != len(CENSUS_FIELDS):
            missing = [name for name in CENSUS_FIELDS if not usable(
                fields.get(name, ""))]
            die("census field group is incomplete; missing: " + ", ".join(missing))

        if census_claim and not census_present:
            die("census claim requires non-placeholder `population_definition:`, "
                "`population_size:`, `examined_count:`, and "
                "`enumeration_source:` on the same evidence row")

        if not census_present:
            continue

        missing = [name for name in CENSUS_FIELDS
                   if not usable(fields.get(name, ""))]
        if missing:
            die("census field group is incomplete; missing: " + ", ".join(missing))

        coverage = fields.get("coverage", "").casefold()
        if not usable(fields.get("capture", "")) or not coverage:
            if census_claim:
                die("census claim requires `coverage: full` and a concrete "
                    "`capture:`")
            die("census field group requires `coverage: full|partial` and a "
                "concrete `capture:`")
        if census_claim and coverage != "full":
            die("census claim requires `coverage: full`; partial capture cannot "
                "establish a complete denominator")

        if not fields["population_size"].isdigit() or \
                not fields["examined_count"].isdigit():
            die("census `population_size:` and `examined_count:` must be integers")
        population_size = int(fields["population_size"])
        examined_count = int(fields["examined_count"])
        if population_size < 1 or examined_count < 0:
            die("census counts must use population_size >= 1 and "
                "examined_count >= 0")
        if examined_count > population_size:
            die("census claim is invalid when examined_count > population_size")
        if census_claim and examined_count < population_size:
            die("census claim is invalid when examined_count < population_size; "
                "rewrite it as an honest M-of-N claim")

        if any(int(m[1] or m[2]) != population_size for m in N_OF_N.finditer(claim)):
            die("census claim count differs from population_size")
        source = fields["enumeration_source"].strip()
        if source.casefold().startswith("command(") and source.endswith(")"):
            source = source[len("command("):-1].strip()
        if source.startswith("`") and source.endswith("`"):
            source = source[1:-1].strip()
        if TRUNCATING_ENUMERATOR.search(source):
            die("census enumeration_source cannot truncate or pipe the enumerated set")
        if NATIVE_ENUMERATOR_LIMIT.search(source):
            die("census enumeration_source contains a native result limit")
        if re.match(r"^gh\s+\S+\s+list\b", source, re.I):
            limit = re.search(r"(?:^|\s)--limit(?:=|\s+)(\d+)\b", source, re.I)
            if not limit:
                die("gh list census requires an explicit --limit above the "
                    "declared population")
            if int(limit.group(1)) <= population_size:
                die("gh list --limit must be strictly greater than population_size")
        members = explicit_members(source)
        if members is not None and len(members) != population_size:
            die("census enumerated member count does not match population_size")
        if members is None and not MECHANICAL.search(source):
            die("census `enumeration_source:` must name a mechanical command or "
                "explicit list")

def check_steps():
    VAGUE = re.compile(
        r"update the relevant files?|make it work|fix things|as needed\b|"
        r"handle (it )?appropriately|the relevant modules?\b",
        re.IGNORECASE,
    )

    work_items = section_items("Work", free=True)
    step_items_raw = section_items("Implementation steps", free=True)
    vague_hits = [i for i in work_items + step_items_raw if VAGUE.search(i)]
    if vague_hits:
        die("vague step language is not executable by a fresh executor; name exact files/symbols and the precise change: "
            + "; ".join(map(quoted, vague_hits[:3])))

    if not new_format:
        sys.stderr.write(
            "validate-phase: WARNING legacy spec — no ordered `## Implementation "
            "steps` section; newly authored specs carry ordered steps with "
            "per-step verification (see templates/phase-goal.txt)\n")
        return

    steps = [i for i in step_items_raw if not placeholder(i, "step [0-9]+ title")]
    if not steps:
        die("## Implementation steps needs at least one non-placeholder step item")

    PATHISH = re.compile(r"[\w-]+[./][\w./\\-]+")
    bad_target = [s for s in steps
                  if not (re.search(r"target:\s*\S", s, re.IGNORECASE)
                          and PATHISH.search(s))]
    if bad_target:
        die("each implementation step names its exact target (file path, plus symbol when symbol precision is material): "
            + "; ".join(map(quoted, bad_target[:3])))

    EXPECTED = re.compile(
        r"\b(expected|expects|exit 0|passes|pass|no errors|outputs?)\b",
        re.IGNORECASE,
    )
    no_verify = [s for s in steps
                 if not (re.search(r"verify:\s*\S", s, re.IGNORECASE)
                         and EXPECTED.search(s))]
    if no_verify:
        die("each implementation step carries its own verify: command with expected success shape — commands only at the end of the phase do not reconstruct multi-step work: "
            + "; ".join(map(quoted, no_verify[:3])))

    if not any(re.match(r"^Out of scope:",line,re.I|re.A)
               for bank in sections("Scope boundaries") for line in bank):
        die("new-format spec requires ## Scope boundaries with an `Out of scope:` line")

    stop_items = [i for i in section_items("STOP conditions", free=True)
                  if not placeholder(i, "stop_condition")]
    if not stop_items:
        die("new-format spec requires ## STOP conditions with at least one non-placeholder item")
    GENERIC_STOP = re.compile(
        r"^(stop )?(if )?(something|anything) (goes wrong|fails|breaks)\.?$"
        r"|^(stop )?(if )?(an )?unexpected errors? occurs?\.?$"
        r"|^stop (if|when) (there is|you see) (a problem|an error)\.?$",
        re.IGNORECASE,
    )
    ANCHORED = re.compile(r"`[^`]+`|[\w-]+[./][\w./\\-]+")
    if (all(GENERIC_STOP.match(i) for i in stop_items)
            or not any(ANCHORED.search(i) for i in stop_items)):
        die("boilerplate STOP conditions do not reflect this phase's actual risks; tie at least one STOP to a concrete file, command, marker, or assumption of this phase")

failed = False
for required in ("Work", "Current state excerpts", "Acceptance criteria",
                 "Mandatory commands", "Evidence required", "Maintenance notes", "Rollback"):
    if not sections(required):
        label = "Rollback / defer path" if required == "Rollback" else required
        sys.stderr.write(f"validate-phase: missing section: ## {label}\n")
        failed = True
for section, placeholders in (
    ("Acceptance criteria", r"criterion [0-9]+|work bullet(?: [0-9]+)?|command [0-9]+|evidence [0-9]+|why one sentence|one.?line.?task"),
    ("Current state excerpts", "current state(?: [0-9]+)?"),
    ("Evidence required", "evidence [0-9]+"),
    ("Maintenance notes", "maintenance note(?: [0-9]+)?"),
):
    if not any(item and not placeholder(item, placeholders)
               for item in section_items(section, continuation=False)):
        sys.stderr.write(f"validate-phase: ## {section} needs at least one non-placeholder list item\n")
        failed = True
for check in (check_units, check_commands, check_steps):
    try:
        check()
    except SystemExit as exc:
        if exc.code:
            failed = True
if not failed and sys.argv[2]:
    try:
        selected = phase_member(abs_phase_path.relative_to(abs_phase_path.parent.parent).as_posix())
        if not selected or not phase_identity(lines, selected):
            die("retained phase identity differs")
    except ValueError as error:
        die(str(error))
budget = budget_field(live_fields(lines), die)
# Only export decisions and validated single-line values to the shell.
# Keep the digest bound to the physical input, including any literal NUL.
missing = []
for marker in ("IMPLEMENTAUDIT_PHASE_START", "IMPLEMENTAUDIT_PHASE_VERIFY",
               "AGENTS_UPDATE_DECISION", "CONTINUITY_DECISION", "IMPLEMENTAUDIT_PHASE_DONE"):
    if marker not in text:
        missing.append("missing marker: " + marker)
for name in ("Run root", "Baseline ref", "Owner/source", "Task", "Type", "Depends on phases"):
    if not re.search("^" + re.escape(name) + ":", text, re.M | re.I | re.ASCII):
        missing.append("missing field: " + name + ":")
if not re.search("Markdown fallback:", text, re.I | re.ASCII):
    missing.append("missing literal field: Markdown fallback:")

active = budget not in (None, "none")
if sys.argv[3]=="--digest" or active:
    layout.require_unambiguous(lambda reason: die("projection: "+reason))
values = []
problem = ""
if active:
    for suffix in ("receipt", "launch", "producer stub", "command hash", "terminal artifact", "environment keys"):
        key = "Rehearsal " + suffix
        pattern = re.compile(r"^[ \t]*" + re.escape(key) + r"[ \t]*:(.*)$", re.I | re.ASCII)
        entries = [m[1].strip(" \t") for line in lines if (m := pattern.fullmatch(line))]
        if len(entries) != 1 or not entries[0] or "\x00" in entries[0]:
            problem = "non-none budget requires one " + key
            break
        if entries[0] == "none":
            problem = "non-none scarce budget requires " + key
            break
        values.append(entries[0])

def check_current_phase(scripts, templates, number):
    # Preserve the logical run. Only the pair selector may substitute
    # native views. A staged observation is never sent through discovery.
    import subprocess, tempfile
    root = run_root_anchor
    with tempfile.TemporaryDirectory(prefix="phase-pair-") as tmp:
        pair = Path(tmp).absolute()
        command = [sys.executable, "-X", "utf8", "-I", "-B", str(scripts / "read-canonical-pair.py"),
                   "--run-root", str(root), "--native-guards", "--output", str(pair)]

        def select(*extra):
            try:
                result = subprocess.run([*command, *extra], stdout=subprocess.PIPE, timeout=120)
            except subprocess.TimeoutExpired:
                die("canonical pair selection timed out")
            if result.returncode not in (0, 3) or result.stdout:
                die("canonical pair selection refused; root fallback is forbidden")
            return result.returncode

        mode = select()
        state = pair / "native-STATE.md" if mode == 0 else root / "STATE.md"
        roadmap = pair / "native-ROADMAP.md" if mode == 0 else root / "ROADMAP.md"
        captured = {abs_phase_path: (phase_bytes, phase_stamp)}
        members = None
        if mode == 3 and not os.path.lexists(state):
            if active or os.path.lexists(root / ".controller"):
                die("cannot identify the current phase without STATE.md")
            print("validate-phase: no selected STATE.md, phase file only; cannot dispatch", file=sys.stderr)
        else:
            captured[state] = phase_capture(state)
            fields = current_fields(captured[state][0])
            phases = fields["Phase"]
            current = phase_named(phases[0]) if len(phases) == 1 else None
            working = any(x in ("READY_TO_DISPATCH", "IN_PHASE") for x in fields["Status"])
            if len(phases) > 1 or (working and not current):
                die("cannot identify one current phase in STATE.md")
            if current != number:
                if active:
                    die("rehearsal requires the current phase")
                print("validate-phase: phase file only; STATE.md does not select it for dispatch", file=sys.stderr)
            if current == number:
                if not phase_identity(lines, number):
                    die("current phase identity differs")
                captured[roadmap] = phase_capture(roadmap)
                members = list(phase_bank(abs_phase_path.parent))
                if abs_phase_path not in members:
                    die("requested phase is absent from the phase bank")
                for path in members:
                    if path != abs_phase_path:
                        captured[path] = phase_capture(path)
                # Empty phase selects continuation/dispatch, never R4's write.
                answer = strict_read(scripts, ["go", str(root), templates, "", str(state), str(roadmap)],
                                     {str(p): data for p, (data, _) in captured.items()})
                blocked = ("READ (going on with the run): the form is right and STATE.md says BLOCKED: "
                           "nothing goes on before the blocker is settled; whether they are true was not checked")
                if fields["Status"] == ["BLOCKED"]:
                    if active or answer.partition("\n")[0] != blocked:
                        die("BLOCKED permits only confirmed inspection without rehearsal")
                    print("validate-phase: BLOCKED, inspection only. Dispatch is prohibited.", file=sys.stderr)
                elif not answer.startswith("READ and complete (going on with the run): the form is right and the facts fit;"):
                    die("strict reader did not confirm the current phase")
        if select("--verify-current") != mode:
            die("canonical pair selection changed during phase validation")
        if state not in captured and os.path.lexists(state):
            die("STATE.md appeared during phase validation")
        if members is not None and list(phase_bank(abs_phase_path.parent)) != members:
            die("phase bank changed during validation")
        for path, observation in captured.items():
            if path != abs_phase_path and phase_capture(path) != observation:
                die("phase validation input changed: " + str(path))

# Success reports compatibility only. Neither form nor continuation is a grant.
if not failed and not missing and not problem and (ordinary or (sys.argv[2] and not active)):
    scripts = Path(sys.argv[5]).absolute()
    templates = str(scripts.parent / "templates")
    try:
        answer = strict_read(scripts, ["form", "phase", str(abs_phase_path), templates],
                             {str(abs_phase_path): phase_bytes})
        if not answer.startswith(("READ (phase): the form is right;", "READ (phase, not finished yet): the form is right;")):
            die("strict reader did not confirm phase form")
        if ordinary and phases_anchor is not None:
            selected = phase_member(abs_phase_path.relative_to(run_root_anchor).as_posix())
            if selected:
                check_current_phase(scripts, templates, selected)
        if phase_capture(phase_path) != (phase_bytes, phase_stamp):
            die("phase changed during validation")
    except (OSError, ValueError) as error:
        die(str(error))

output = [hashlib.sha256(phase_bytes).hexdigest(), "active" if active else "inactive",
          str(len(missing)), *missing, problem or "ok"]
if active and not problem:
    output.extend(values[:3])
sys.stdout.buffer.write(("\n".join(output) + "\n").encode())
sys.exit(failed)
PY
)" || err "phase content validation failed"
if (( errors > 0 )) && [[ -z $content ]]; then
  exit 1
fi
observation=()
while IFS= read -r line; do observation+=("$line"); done <<<"$content"
observed="${observation[0]-}"
budget="${observation[1]-}"
count="${observation[2]-}"
[[ $observed =~ ^[0-9a-f]{64}$ && ( $budget == active || $budget == inactive ) &&
   $count =~ ^([0-9]|1[0-2])$ && ${#observation[@]} -ge 4+count ]] || fail "missing budget observation"
for ((i=0; i<count; i++)); do err "${observation[3+i]}"; done
if (( errors > 0 )); then
  printf 'validate-phase: %d error(s); see templates/phase-goal.txt in the skill directory for the canonical filled shape\n' "$errors" >&2
  exit 1
fi

if [[ $budget == active ]]; then
  [[ ${2:-} != --observe ]] || fail "observation cannot rehearse a scarce resource"
  [[ ${observation[3]} == ok ]] || fail "${observation[3]}"
  [[ ${#observation[@]} == 7 ]] || fail "missing budget observation"
  IMPLEMENTAUDIT_REHEARSAL_PRODUCER_STUB="${observation[6]}" \
    bash "$script_dir/check-authorization-binding.sh" --phase "$phase_file" --rehearsal "${observation[4]}" --launch "${observation[5]}" ||
    fail "rehearsal failed; repair manually and re-run"
fi

if [[ ${2:-} == --observe && ${3:-} == --digest ]]; then
  printf '%s\n' "$observed"
else
  if [[ -n "$snapshot_identity" ]]; then
    printf 'validate-phase: retained observation ok\n'
  else
    printf 'validate-phase: ok\n'
  fi
fi
