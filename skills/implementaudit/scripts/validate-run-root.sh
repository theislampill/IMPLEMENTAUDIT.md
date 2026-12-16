#!/usr/bin/env bash

set -uo pipefail

err_count=0
err() {
  printf 'validate-run-root: ERROR: %s\n' "$*" >&2
  err_count=$((err_count + 1))
}
warn() { printf 'validate-run-root: WARNING: %s\n' "$*" >&2; }
has_non_whitespace() { LC_ALL=C grep -q '[^[:space:]]' "$1" 2>/dev/null; }

require_python() {
  if command -v python >/dev/null 2>&1; then python_cmd=(python)
  elif command -v python3 >/dev/null 2>&1; then python_cmd=(python3)
  elif command -v py >/dev/null 2>&1; then python_cmd=(py -3)
  else printf 'validate-run-root: Python required for %s\n' "$1" >&2; exit 2; fi
}

# Every caller takes its own fresh read. The descriptor checks and byte
# limits are shared, never a prior observation or authorization.
live_record_syntax() {
  cat <<'PY'
import re,sys
from pathlib import Path, PurePosixPath
cold_row = re.compile(
    r"^cold-review: disposition: (PASS|GAP-REVISE|BLOCKED|OWNER DECISION) "
    r"\| attestation: ([A-Za-z0-9._/-]+) "
    r"\| base_sha: ([0-9a-f]{40}) \| head_sha: ([0-9a-f]{40})$"
)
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


def andon_cells(line):
    # A decision row must have two complete borders. Keep every interior
    # column, including empty cells. Data never selects its own layout.
    row = line.strip()
    if not row.startswith("|") or not row.endswith("|") or len(row)<2:
        return None
    return [cell.strip() for cell in row[1:-1].split("|")]

def andon_header(cells):
    if not cells or cells[0]!="#":
        return None
    names=tuple(cell.lower() for cell in cells)
    modern=("#","occ","phase","class","abnormality")
    tail=("countermeasure","rerun evidence","outcome")
    if names in (modern, modern+tail, ("#",)+modern[2:]+tail):
        return names
    return None


def record_cells(line, padding=" \t\x60"):
    return [cell.strip(padding) for cell in line.strip(" \t").split("|")[1:-1]]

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

def phase_identity(lines, number, required=True):
    # Consume only live lines selected by this physical reader. Numeric
    # headings and labels must agree even when one valid label is present.
    seen = False
    for line in lines:
        match = re.match(r"^\s*(?:Phase\s*:\s*|#\s+Phase\s+)(.*)$", line, re.I)
        if not match:
            continue
        label = phase_value(match[1])
        if not label:
            continue
        token = phase_value(label.split(None, 1)[0])
        value = phase_selector(token)
        if value is not None:
            if value != number:
                return False
            seen = True
    return seen or not required

def phase_member(relative):
    # Preserve the actual spelling for reads and digest binding.
    components = [os.path.normcase(part) for part in relative.split("/")]
    if len(components) == 2 and components[0] == "phases":
        match = re.fullmatch(r"phase-(.+)\.md", components[1])
        if match:
            return phase_selector(match[1])
    return None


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
            destination = "pipe" if pipe else "capture"
            if stage.stream_bindings(pipe, fail) != (destination, destination):
                fail(streams)
            for redirect, operand in stage.redirects:
                if redirect.start < cut and not redirect.endswith("<"):
                    fail("full capture requires direct redirection or the first tee without competing redirections")

        p = self.parts
        if any(t.raw == "*" and op(n, ">") and t.end == n.start for t, n in zip(p, p[1:])):
            fail("PowerShell `*>` requires explicit shell context; use the cross-shell `> capture 2>&1` form in phase rows")
        setup = (len(p) >= 4 and p[0].raw == "set" and re.fullmatch("-[eu]*o", p[1].raw)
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
        elif active and re.match(r"^-(?:[ \t]|$)", text):
            if current is not None:
                yield current
            current = text[1:].strip()
        elif active and current is not None and text and line[:1].isspace():
            current += (" " if current else "") + text
    if current is not None:
        yield current



def protocol_claim(line):
    # Negative evidence only. Never confer completion from a payload.
    match = re.fullmatch(
        r"((?:AUDIT|ANDON|FAILURE)_HANDOFF|AUDIT_COMPLETE|IMPLEMENTAUDIT_RUN_COMPLETE)"
        r"(?:[ :][^\x00-\x08\x0a-\x1f\xa0]*)?", line.strip(" \t"))
    return match[1] if match else None
# END generated record syntax

def phase_records(lines):
    # Each physical owner supplies its own live lines. Bind the layout
    # before projecting either phase operand. Never infer Occ from width.
    section=""
    width=None
    for line in lines:
        if line.startswith(("## ", "##\t")):
            section=line[3:].strip(" \t").lower()
            width=None
        elif section in ("","current phase","andon log") and line.lstrip().startswith("|"):
            line=line.lstrip()
            cells=line.split("|")
            if section=="andon log" and len(cells)>2:
                if cells[1].strip()=="#":
                    layout=andon_header(andon_cells(line))
                    width=len(layout) if layout and len(layout) in (7,8) else None
                elif width and cells[1].strip().isdigit():
                    phase_column=3 if width==8 else 2
                    if len(cells)>phase_column:
                        cells[phase_column]=phase_value(cells[phase_column])
            elif len(cells)==4 and cells[1].strip(" \t\x60")=="Phase":
                cells[2]=phase_value(cells[2])
            line="|".join(cells)
        yield section,width,line

def record_rows(lines,title="## Current phase",padding=" \t\x60",*,preamble=False):
    target=title[3:].casefold()
    if preamble and not any(section==target for section,_,_ in phase_records(lines)):
        target=""
    for section,width,line in phase_records(lines):
        if section==target and line.startswith("|"):
            yield record_cells(line,padding)

def andon_entries(lines):
    for section,width,line in phase_records(lines):
        if section!="andon log" or not line.startswith("|"):
            continue
        cells=andon_cells(line)
        if cells and cells[0].isdigit() and width and len(cells)==width:
            yield cells

PY
}
record_reader() {
  cat <<'PY'
import hashlib,os,stat
from contextlib import nullcontext
def read_member(path,textual=True,snapshot=None):
    path=path.absolute()
    for node in (path,*path.parents):
        info=node.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:
            raise ValueError('aliased yield read-set member')
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or (textual and info.st_size>1_000_000):
        raise ValueError('unsafe yield read-set member')
    signature=lambda x:[x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns]
    if snapshot is not None:snapshot.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as handle, (snapshot.open('wb') if snapshot is not None else nullcontext()) as copied:
        opened=os.fstat(handle.fileno())
        if not stat.S_ISREG(opened.st_mode):
            raise ValueError('nonregular yield read-set member after open')
        digest=hashlib.sha256()
        if textual:
            data=handle.read(1_000_001);digest.update(data)
            if copied is not None:copied.write(data)
        else:
            # A consumed capture is fingerprinted as bytes. Its native owner
            # decides content applicability; no text encoding or log-size cap.
            data=None
            while True:
                chunk=handle.read(65536)
                if not chunk:break
                digest.update(chunk)
                if copied is not None:copied.write(chunk)
        closed=os.fstat(handle.fileno())
    if (textual and len(data)>1_000_000) or not signature(info)==signature(opened)==signature(closed)==signature(path.lstat()):
        raise ValueError('yield read-set changed during capture')
    return data,(tuple(signature(closed)),digest.hexdigest())
PY
}

# Both disposition and DONE consume logical phase rows from the same
# pinned validator. The standalone continuity transport has no phase helper.
phase_parser() {
  live_record_syntax
  cat <<'PY'
import os,shlex

def table_rows(text, *, unique_headers=False, decision_columns=(), cell_padding=' \t`',phases=False):
    header=None
    for line in text.splitlines():
        line=line.lstrip(" \t")
        if not line.startswith('|'):
            if line.startswith(('## ', '##\t')) or not header or not decision:
                header=None
            continue
        cells=record_cells(line,cell_padding)
        if cells and all(re.fullmatch(r':?-+:?',c) for c in cells):continue
        if header is None:
            if phases:cells=[c.title() for c in cells]
            if phases and not phase_header(cells):continue
            # Require unique decision keys without changing explanatory tables.
            names=set(cells)
            decision=any(set(columns)<=names for columns in decision_columns)
            if (phases or unique_headers or decision) and len(cells)!=len(names):raise ValueError('duplicate record table header')
            header=cells;continue
        if len(cells)!=len(header):raise ValueError('malformed record table')
        yield dict(zip(header,cells))


def phase_rows(text):
    return table_rows("\n".join(live_lines(text)),phases=True)

def done_block(text):
    parts=re.split(r"(?m)^IMPLEMENTAUDIT_PHASE_DONE[ \t]*\r?$",text)
    if len(parts)>2:raise ValueError("ambiguous phase status")
    return re.split(r"(?m)^#+\s|^---\s*$",parts[-1])[0] if len(parts)>1 else ""

def phase_status(text):
    values=re.findall(r"(?m)^Status:[ \t]*(.*)$",done_block(text))
    if len(values)>1:
        raise ValueError("ambiguous phase status")
    return values[0].strip().lower() if values else ""

def family(status):
    if re.match(r"^(done|changed|verified|pass|focused pass|complete|completed|closed)( |$)|^complete;",status):
        return "done"
    if re.match(r"^deferred\b",status):
        return "deferred"
    if status in "open ready ready_to_dispatch in_phase paused blocked interrupted pending dispatchable finding_closure_pending audit_handoff handoff unverified".split() or re.match(r"in[ _]progress( |$)",status):
        return "open"

def live_review(text):
    for line in live_lines(text):
        if re.match(r"^\s*(successor-review|lane-status)\s*:",line,re.I):
            if not re.fullmatch(r"lane-status:\s*executed\s*",line):return True
    return False

def phase_captures(source,root,seen=None):
    rows=mandatory_commands(source.splitlines())
    if seen is None:seen=set()
    def bad_command_row(message):
        raise ValueError(message)
    for row in rows:
        declaration = Declaration(row, bad_command_row, receiving=True)
        fields, capture = declaration.fields, declaration.capture
        if fields.get("coverage","").casefold() == "full" and not capture:
            raise ValueError("full capture requires a nonempty literal target")
        match=re.fullmatch(r"output\s+line(?:\s+(.*))?",fields.get("expected",""),re.I)
        if match and not (match[1] and capture):
            raise ValueError("expected output line requires capture and literal")
        if capture:
            base, local, target, key = declaration.location(root)
            outside = declaration.foreign(root)
            if target and outside:
                # A repository-relative spelling may only name the selected run.
                raise ValueError("unsupported external read dependency: foreign "+outside+" capture")
            if key in seen:
                raise ValueError("duplicate capture")
            seen.add(key)
            if match and (not local.startswith("evidence/") or
                          any(x in ("",".","..") for x in re.split(r"[/\\]",local))):
                raise ValueError("expected output requires canonical run-local evidence")
            # Classify the bound recorder operand before the exemption,
            # with or without a coverage field. A literal file stays observed.
            if fields.get("coverage","").casefold() == "full":
                operand = declaration.whole(bad_command_row, legacy=not match)
                if not match and declaration.legacy_reference(operand):
                    target = None
            elif not match and declaration.historical():
                target = None
            yield capture,target,match[1] if match else ""
PY
}

# Portable record-owner composition. No host, authority or lifecycle control.
if [ "${1:-}" = "--turn-disposition" ]; then
  shift
  require_python "disposition records"
  { record_reader; phase_parser; cat <<'PYDISPOSITION'
import argparse,concurrent.futures,json,shutil,signal,subprocess,tempfile,threading,time

def refuse(message):
    raise ValueError(message)
class OwnerTimeout(Exception):
    # Owner timeout says nothing about the record or its profile.
    pass
def safe_read(path):
    return read_member(Path(os.path.abspath(path)))
def inventory(directory):
    if not stat.S_ISDIR(Path(directory).lstat().st_mode):refuse('non-directory read-set root')
    entries={};total=0
    for parent,dirs,files in os.walk(directory,followlinks=False):
        info=Path(parent).lstat()
        if not stat.S_ISDIR(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:refuse('changed inventory directory')
        entries[str(parent)]=('directory',info.st_dev,info.st_ino,info.st_mtime_ns,info.st_ctime_ns)
        for name in dirs+files:
            path=Path(parent)/name;info=path.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:
                refuse('aliased inventory member: '+str(path))
            if name in dirs:
                if not stat.S_ISDIR(info.st_mode): refuse('changed inventory directory')
            else:
                total+=info.st_size
                if total>16_000_000:refuse('unsupported read-set byte budget')
                entries[str(path)]=safe_read(path)[1]
            if len(entries)>4096: refuse('unsupported read-set size')
    return entries

live=[];gate=threading.Lock() # stop actions of running owners
def windows_owner(command,env=None):
    # Start only in a kill-on-close job; never fall back to an uncontained owner.
    import ctypes
    kernel=ctypes.WinDLL('kernel32');handle=ctypes.c_void_p
    kernel.CreateJobObjectW.restype=handle
    kernel.AssignProcessToJobObject.argtypes=[handle,handle];kernel.TerminateJobObject.argtypes=[handle,ctypes.c_uint]
    kernel.CloseHandle.argtypes=[handle];kernel.QueryInformationJobObject.argtypes=[handle,ctypes.c_int,handle,ctypes.c_ulong,handle]
    kernel.SetInformationJobObject.argtypes=[handle,ctypes.c_int,handle,ctypes.c_ulong]
    job=kernel.CreateJobObjectW(None,None)
    if not job:refuse('unsupported Windows owner containment')
    process=None;owned=False;stop=None
    try:
        limits=(ctypes.c_ulong*(20+2*ctypes.sizeof(handle)))();limits[4]=0x2000 # KILL_ON_JOB_CLOSE; no breakaway.
        if not kernel.SetInformationJobObject(job,9,limits,ctypes.sizeof(limits)):
            refuse('unsupported Windows owner containment')
        with tempfile.TemporaryFile(mode='w+') as out,tempfile.TemporaryFile(mode='w+') as err:
            process=subprocess.Popen(command,env=env,stdout=out,stderr=err,creationflags=subprocess.CREATE_NEW_PROCESS_GROUP|4) # CREATE_SUSPENDED
            owned=bool(kernel.AssignProcessToJobObject(job,int(process._handle)))
            if not owned:refuse('unsupported Windows owner containment')
            def stop():
                kernel.TerminateJobObject(job,1)
                if process.poll() is None:process.kill()
            live.append(stop)
            deadline=time.monotonic()+10;count=(ctypes.c_ulong*12)()
            ctypes.WinDLL('ntdll').NtResumeProcess(handle(int(process._handle)))
            try:
                process.wait(timeout=10)
                # Completion requires an empty job (active-process count[10]).
                while owned:
                    if kernel.QueryInformationJobObject(job,1,count,48,None) and not count[10]:break
                    if time.monotonic()>deadline:raise subprocess.TimeoutExpired(command,10)
                    time.sleep(0.01)
            except subprocess.TimeoutExpired:
                stop()
                raise OwnerTimeout('packaged owner read timed out')
            out.seek(0);err.seek(0)
            return process.returncode,out.read(),err.read()
    except OSError as exc:
        refuse('unsupported Windows owner setup: '+str(exc))
    finally:
        with gate:
            if stop in live:live.remove(stop)
        try:
            if owned:kernel.TerminateJobObject(job,1)
            if process is not None:
                if process.poll() is None:process.kill()
                try:process.wait(timeout=2)
                except subprocess.TimeoutExpired:raise OwnerTimeout('packaged owner read timed out')
        finally:kernel.CloseHandle(job)

def run(command,allowed=(0,)):
    # This bounds a read-only helper, never the governor's audit/retry lifecycle.
    if os.name=='nt' and command[0]=='bash':
        # Windows SearchPath can choose System32/bash.exe (WSL) before PATH.
        # Use the same explicit Git Bash owner as read-canonical-pair.py.
        command=[str(Path(r'C:\Program Files\Git')/'bin/bash.exe'),
                 *(value.replace('\\','/') if re.match(r'^[A-Za-z]:\\',value) else value for value in command[1:])]
    # Private temporary directory, removed after the owner; never through a link or a replaced directory.
    home=tempfile.mkdtemp()
    try:
        made=os.lstat(home);env=dict(os.environ,TMPDIR=home,TMP=home,TEMP=home)
        if os.name=='nt':result=subprocess.CompletedProcess(command,*windows_owner(command,env))
        else:
            process=subprocess.Popen(command,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
            stop=lambda:process.poll() is None and os.killpg(process.pid,signal.SIGKILL)
            live.append(stop)
            try:
                stdout,stderr=process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                try:os.killpg(process.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                try:process.communicate(timeout=2)
                except subprocess.TimeoutExpired:
                    process.stdout.close();process.stderr.close()
                raise OwnerTimeout('packaged owner read timed out')
            finally:
                with gate:live.remove(stop)
            result=subprocess.CompletedProcess(command,process.returncode,stdout,stderr)
    finally:
        deadline=time.monotonic()+2
        while time.monotonic()<deadline:
            try:
                info=os.lstat(home)
                if getattr(info,'st_file_attributes',0)&0x400 or not os.path.samestat(info,made):break
            except (OSError,NameError):break
            shutil.rmtree(home,ignore_errors=True);time.sleep(0.01)
    if os.path.lexists(home):refuse('unsupported owner temporary directory')
    if result.returncode not in allowed:
        refuse('packaged owner refused: '+Path(command[1]).name+'\n'+result.stdout+result.stderr)
    return result

def fields(text,section=None):
    if section:
        blocks=re.findall(r'(?ims)^##[ \t]+'+re.escape(section)+r'[ \t]*\n(.*?)(?=^##[ \t]|\Z)',text)
        if len(blocks)!=1: refuse('expected one '+section+' section')
        text=blocks[0]
    result={}
    for line in text.splitlines():
        cells=[x.strip(' \t`') for x in line.split('|')[1:-1]] if line.lstrip().startswith('|') else []
        match=re.match(r'^(?:- )?([^:]+):\s*(.*)$',line)
        if len(cells)==2 and cells[0] not in {'Field','Input'} and not cells[0].startswith('---'):
            key,value=cells
        elif match and '|' not in line: key,value=match.groups();value=value.strip(' \t`')
        else: continue
        if key in result: refuse('duplicate record field: '+key)
        result[key]=value
    return result

def concrete(value):
    return bool(value and len(value.strip())>3 and value.lower() not in {'none','unknown','pending','todo','tbd','continue','wait'})
def filled(value):
    return concrete(value) and criterion(value)

def criterion(label):
    return bool(label and "{{" not in label and not re.fullmatch(r"<[^>]*>|tbd|todo|n/a|none|unknown|pending|placeholder|criterion [0-9]+|work bullet|command [0-9]+|evidence [0-9]+|why one sentence|one.?line.?task",label,re.I))

def needed(mapping,key):
    value=mapping.get(key,'')
    if not concrete(value): refuse('missing concrete '+key)
    return value

def current_andon_rows(state):
    for section,width,line in phase_records(state.splitlines()):
        if section=="andon log" and line.startswith("|"):
            cells=andon_cells(line)
            if not cells or (cells[0].isdigit() and len(cells)!=width):
                refuse("malformed Andon record row")
    state="\n".join(line for _,_,line in phase_records(state.splitlines()))
    sections=[body for title,_,body in
              (part.partition('\n') for part in re.split(r'(?m)^##[ \t]+',state)[1:])
              if title.strip(" \t").lower()=='andon log']
    if len(sections)!=1:refuse('expected one current Andon log')
    # Match normal readiness: keep pipe rows across blank and prose lines.
    table='\n'.join(line.lstrip() for line in sections[0].splitlines() if line.lstrip().startswith('|'))
    latest={};row_ids=set()
    for row in table_rows(table, unique_headers=True, cell_padding=None):
        fields_lower={name.lower():value for name,value in row.items()}
        if len(fields_lower)!=len(row):refuse('duplicate record table header')
        if not {'#','phase','class','outcome','rerun evidence'}<=fields_lower.keys():
            refuse('malformed Andon outcome record')
        number=fields_lower['#']
        if not re.fullmatch(r'[1-9][0-9]*',number) or number in row_ids:refuse('ambiguous Andon row identity')
        row_ids.add(number)
        outcome=fields_lower['outcome']
        if outcome not in {'resolved','open (rerun pending)','blocked (handoff condition)'} and not re.fullmatch(r'escalated \(cites #[1-9][0-9]*(?:, #[1-9][0-9]*)*\)',outcome):
            refuse('unknown or missing Andon outcome')
        occurrence=fields_lower.get('occ')
        if occurrence is not None and not occurrence:refuse('missing Andon occurrence identity')
        key=('occ',occurrence,fields_lower['phase'],fields_lower['class']) if occurrence is not None else ('legacy-row',number)
        latest[key]=fields_lower
    return latest.values()


try:
    parser=argparse.ArgumentParser(prog='validate-run-root.sh --turn-disposition')
    parser.add_argument('disposition',choices=['TERMINAL_CLOSURE','AUDITED_HANDOFF','NONTERMINAL_YIELD'])
    parser.add_argument('run_root')
    for name in ('closure-record','handoff-packet','response-record'):parser.add_argument('--'+name)
    for name in ('superseded-plan','plan-cycle-record','closure-evidence'):parser.add_argument('--'+name,action='append',default=[])
    helper=Path(os.path.abspath(sys.argv[1]));args=parser.parse_args(sys.argv[2:]);owner=helper.parent
    root=Path(os.path.abspath(args.run_root))
    for node in (root,*root.parents):
        info=node.lstat()
        if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:refuse('unsafe run-root directory ancestry')
    bound_members=None
    def contained(raw,optional=False):
        if any(p in {'.','..'} for p in re.split(r'[/\\]',str(raw))):refuse('lexical path alias')
        path=Path(raw);path=path if path.is_absolute() else root/path
        try:path.relative_to(root)
        except ValueError:refuse('unsupported external read dependency: '+str(path))
        if optional and not os.path.lexists(path):return path
        if bound_members is not None and path.relative_to(root).as_posix() not in bound_members:refuse('unsupported unmapped canonical record dependency: '+str(path))
        safe_read(path)
        return path
    closure=contained(args.closure_record) if args.closure_record else None
    packet=contained(args.handoff_packet) if args.handoff_packet else None
    response=contained(args.response_record) if args.response_record else None
    if args.disposition=='TERMINAL_CLOSURE' and (not closure or packet):refuse('closure requires only --closure-record')
    if args.disposition=='AUDITED_HANDOFF' and (not packet or closure):refuse('handoff requires only --handoff-packet')
    if args.disposition=='NONTERMINAL_YIELD' and (closure or packet or args.superseded_plan or args.plan_cycle_record or args.closure_evidence):refuse('yield cannot consume closure/handoff inputs')
    if args.disposition!='TERMINAL_CLOSURE' and (args.superseded_plan or args.plan_cycle_record or args.closure_evidence):refuse('plan and evidence inputs apply only to closure')
    plans=[contained(p) for p in args.superseded_plan];cycles=[contained(p) for p in args.plan_cycle_record]
    evidence=[contained(p) for p in args.closure_evidence]
    # Capture siblings and their template dependencies only for a claimed root.
    read_root=root.parent if (root/'.claimed').exists() else root
    def source_identity():
        return inventory(owner.parent) # Packaged directory identities, references, templates and executable source.
    before=inventory(read_root);source_before=source_identity()
    review_owner=None;review_owner_before=None
    with tempfile.TemporaryDirectory(prefix='disposition-pair-') as tmp:
        pair=Path(tmp)/'pair';pair.mkdir()
        reader=[sys.executable,'-B',str(owner/'read-canonical-pair.py'),'--run-root',str(root),'--output',str(pair),'--native-guards']
        ahead=None
        if args.disposition=='NONTERMINAL_YIELD':
            # Read yield beside selection; receive it in serial refusal order.
            # Bind the review owner first so its guard spans the read.
            review_path=owner.parents[2]/'scripts/check-cold-review-contract.sh' # source repo
            try:review_first=[safe_read(review_path)[1] if os.path.lexists(review_path) else None]
            except (OSError,ValueError):review_first=[]
            ahead=concurrent.futures.ThreadPoolExecutor(1).submit(run,['bash',str(helper),'--nonterminal-yield',str(root)],(0,3))
        selected=run(reader,allowed=(0,3))
        state_path=pair/'native-STATE.md' if selected.returncode==0 else root/'STATE.md'
        roadmap_path=pair/'native-ROADMAP.md' if selected.returncode==0 else root/'ROADMAP.md'
        state="\n".join(live_lines(safe_read(state_path)[0].decode("utf-8")));roadmap=safe_read(roadmap_path)[0].decode('utf-8')
        current=fields("\n".join(line for _,_,line in phase_records(state.splitlines())),'Current phase')
        def live_text(raw):
            return "\n".join(live_lines(raw.decode()))
        documents=[state]+[live_text(safe_read(p)[0]) for p in (closure,packet,response) if p]
        # Positive proof is deliberately narrower than conflict detection.
        markers=lambda text:re.findall(r'(?m)^[ \t]*(AUDIT_START|AUDIT_VERIFY|AUDIT_GAPS|AUDIT_COMPLETE|IMPLEMENTAUDIT_RUN_COMPLETE|AUDIT_HANDOFF|ANDON_HANDOFF)[ \t]*$',text)
        claims=[protocol_claim(line) for text in documents for line in text.splitlines()]
        terminal=any(m in claims for m in ('AUDIT_COMPLETE','IMPLEMENTAUDIT_RUN_COMPLETE')) or current.get('Status')=='DONE' or current.get('Audit object state','').startswith('terminal')
        handoff=any(m in claims for m in ('AUDIT_HANDOFF','ANDON_HANDOFF','FAILURE_HANDOFF'))
        if terminal and handoff:refuse('conflicting terminal and handoff claims')
        if args.disposition=='NONTERMINAL_YIELD' and (terminal or handoff):refuse('requested yield cannot downgrade actual claims')
        if args.disposition=='TERMINAL_CLOSURE' and (not terminal or handoff):refuse('closure claim mismatch')
        if args.disposition=='AUDITED_HANDOFF' and (not handoff or terminal):refuse('handoff claim mismatch')
        # Native owners retain optional repo-only and active replay admission.
        record_root=pair/'native-records' if selected.returncode==0 else root
        if selected.returncode==0:
            bound_members={p.relative_to(record_root).as_posix() for p in record_root.rglob('*') if p.is_file()}
            for path in [p for p in (closure,packet,response) if p]+plans+cycles+evidence:contained(path)
            if closure and (root/'deferrals.jsonl').exists():contained('deferrals.jsonl')
            for path in root.glob('*'):
                if path.suffix.lower()=='.md' and ('steer' in path.name.lower() or 'advisory' in path.name.lower()):contained(path)
        direct_records=[safe_read(p)[0].decode('utf-8') for p in record_root.glob('*.md')]
        if any(map(live_review,direct_records)):
            if args.disposition!='NONTERMINAL_YIELD':refuse('unsupported repository-only review dependency')
            review_owner=owner.parents[2]/'scripts/check-cold-review-contract.sh'  # source repo checker; absent from installed skill by design
            try:review_owner_before=safe_read(review_owner)[1] if os.path.lexists(review_owner) else None
            except (OSError,ValueError) as exc:refuse('unsupported repository review owner: '+str(exc))
            if ahead and review_first!=[review_owner_before]:refuse('unsupported repository review owner changed during disposition validation')
        def live_phase(phase):
            return "\n".join(live_lines(safe_read(phase)[0].decode()))
        def checked_phase(number):
            phase=contained('phases/phase-'+number+'.md')
            phase_text=live_phase(phase)
            if not phase_identity(phase_text.splitlines(),number):refuse("phase identity differs")
            if budget_field(live_fields(phase_text.splitlines()),refuse) not in (None,'none'):
                refuse('unsupported active rehearsal dependency')
            run(['bash',str(owner/'validate-phase.sh'),str(phase),'--observe'])
            return phase_text
        for phase in (root/'phases').rglob('phase-*.md'):
            # Check dependencies here; their owner decides DONE captures.
            contained(phase)
            phase_text=live_phase(phase)
            for raw,target,_ in phase_captures(phase_text,root):
                contained(target or raw,optional=True)
        if args.disposition!='NONTERMINAL_YIELD':
            repo=run(['git','rev-parse','--show-toplevel']).stdout.strip()
            git_identity=lambda:tuple(run(command).stdout for command in (['git','-C',repo,'rev-parse','HEAD'],['git','-C',repo,'rev-parse','--abbrev-ref','HEAD'],['git','-C',repo,'status','--porcelain']))
            repo_before=git_identity()
        structural=ahead.result() if ahead else run(['bash',str(helper),str(root)])
        if structural.returncode==3:refuse('unsupported yield read-set profile: '+structural.stderr.strip())
        if closure:
            text=live_text(safe_read(closure)[0]);data=fields(text)
            if closure.parent!=root:refuse('closure record must be a run-root sibling of deferrals.jsonl')
            if current.get('Status')!='DONE' or current.get('Audit object state')!='terminal verified closure':refuse('closure requires DONE and terminal verified closure')
            audit_order={'AUDIT_START':0,'AUDIT_START:payload':0,'AUDIT_VERIFY':1,'AUDIT_VERIFY:payload':1,'AUDIT_GAPS':2,'AUDIT_COMPLETE':3,'IMPLEMENTAUDIT_RUN_COMPLETE':4}
            post_terminal_markers={'IMPLEMENTAUDIT_PHASE_START','IMPLEMENTAUDIT_PHASE_VERIFY','AGENTS_UPDATE_DECISION','IMPLEMENTAUDIT_PHASE_DONE','IMPLEMENTAUDIT_PAUSE','ANDON_PROBE','ANDON_ESCALATE','ANDON_HANDOFF','AUDIT_WARNING','CONTINUITY_DECISION','IMPLEMENTAUDIT_CONTINUITY_SAVED'}
            closure_claims=[c for line in text.splitlines() if (c:=protocol_claim(line))]
            non_closure_docs=[state]+[live_text(safe_read(p)[0]) for p in (packet,response) if p]
            # Keep bare positive proof for the final round while matching
            # check-marker-order.sh [ :\t] delimiter semantics on round/post-terminal events.
            sequence=[];seen_complete=False;post_complete_adverse=False
            for line in text.splitlines():
                stripped=line.strip(' \t')
                if not stripped:continue
                head_tok=re.split(r'[ :\t]',stripped,maxsplit=1)[0]
                if stripped in ('AUDIT_START','AUDIT_VERIFY','AUDIT_GAPS','AUDIT_COMPLETE','IMPLEMENTAUDIT_RUN_COMPLETE','AUDIT_HANDOFF','ANDON_HANDOFF'):
                    sequence.append(stripped)
                    if stripped=='AUDIT_COMPLETE':seen_complete=True
                elif head_tok=='AUDIT_START':
                    sequence.append('AUDIT_START:payload')
                elif head_tok=='AUDIT_GAPS':
                    sequence.append('AUDIT_GAPS')
                elif head_tok=='AUDIT_VERIFY':
                    sequence.append('AUDIT_VERIFY:payload')
                elif seen_complete and head_tok in post_terminal_markers:
                    post_complete_adverse=True
            if (post_complete_adverse or sequence[-2:]!=['AUDIT_COMPLETE','IMPLEMENTAUDIT_RUN_COMPLETE'] or sequence.count('AUDIT_COMPLETE')!=1 or sequence.count('IMPLEMENTAUDIT_RUN_COMPLETE')!=1
                    or closure_claims!=['AUDIT_COMPLETE','IMPLEMENTAUDIT_RUN_COMPLETE']
                    or any(protocol_claim(line) in ('AUDIT_COMPLETE','IMPLEMENTAUDIT_RUN_COMPLETE') for doc in non_closure_docs for line in doc.splitlines())):
                refuse('exclusive final terminal marker order is missing')
            if 'AUDIT_START' not in sequence or 'AUDIT_VERIFY' not in sequence or sequence[0] not in ('AUDIT_START','AUDIT_START:payload'):refuse('final audit start/verify record is absent')
            last_start=max(i for i,m in enumerate(sequence) if m=='AUDIT_START')
            if sequence[last_start:]!=['AUDIT_START','AUDIT_VERIFY','AUDIT_COMPLETE','IMPLEMENTAUDIT_RUN_COMPLETE']:refuse('last audit round retains gaps or lacks verification')
            rank=-1
            for marker in sequence[:last_start]:
                if marker in ('AUDIT_START','AUDIT_START:payload'):rank=0;continue
                next_rank=audit_order.get(marker,-1)
                if next_rank<rank:refuse('earlier audit round order is invalid')
                rank=next_rank
            for key in ('AUDIT_START_ANCHOR','AUDIT_VERIFY_ANCHOR','REANCHOR_DISPOSITION','REANCHOR_EVIDENCE','equivalent_config_attempts','stochasticity_budget','terminal_qualification'):
                if not data.get(key):refuse('required final audit identity missing: '+key)
            if data['terminal_qualification']!='QUALIFIED':refuse('final candidate is not QUALIFIED')
            coverage=re.findall(r'(?m)^re_verified / \(re_verified \+ trust_prior\) = ([0-9]+) / \(([0-9]+) \+ ([0-9]+)\) = ([01](?:\.[0-9]+)?|[0-9]+/[0-9]+)\s*$',text)
            if len(coverage)!=1:refuse('one concrete coverage calculation is required')
            numerator,fresh,prior=map(int,coverage[0][:3])
            from fractions import Fraction
            if numerator!=fresh or fresh+prior<=0 or abs(Fraction(coverage[0][3])-Fraction(fresh,fresh+prior))>Fraction(1,10000):refuse('coverage arithmetic does not match its nonzero population')
            claim_rows=[line for line in text.splitlines() if line.startswith('claim:')]
            if not claim_rows:refuse('unclosed required closure claim')
            for row in claim_rows:
                values={}
                for part in row.split("|"):
                    key,sep,value=part.strip().partition(":")
                    if sep and key.strip().lower() in ("claim","surface","status","evidence-surface","coverage","capture","evidence"):
                        if key!=key.strip().lower() or key in values:refuse("ambiguous closure claim field")
                        values[key]=value.strip()
                if values.get("status") not in ("verified","not-applicable"):refuse('unclosed required closure claim')
                if values.get("coverage")=="full":
                    for name in ("capture","evidence"):
                        value=values.get(name,"")
                        if not value or "://" in value:continue
                        if value.startswith("\x60") and value.endswith("\x60"):value=value[1:-1]
                        contained(value,optional=name=="evidence")
            # Dynamic publication retrieval needs its own authorized receiver.
            if re.search(r'(?m)^publication-identity:|^claim:.*\|\s*surface:\s*publication\b',text):refuse('unsupported dynamic publication dependency')
            for rel in re.findall(r'(?:evidence-file|record-file|readback-file):\s*([^|\n]+)',text):contained(rel.strip())
            for line in text.splitlines():
                if re.match(r'(?i)^(deferral-resolution|resolved-history)\b',line):
                    for rel in re.findall(r'(?:authority-file|resolution-file):\s*([^|\n]+)',line):contained(rel.strip())
            # Discover the actual transaction namespace before map admission;
            # an omitted canonical JSON member must not erase a known duty.
            transaction_root=root/'mutation-transactions'
            if os.path.lexists(transaction_root):
                if not transaction_root.is_dir():refuse('mutation transaction namespace is not a directory')
                for transaction in transaction_root.iterdir():
                    if not transaction.is_dir():refuse('mutation transaction entry is not a directory')
                    for member in transaction.rglob('*'):
                        if member.is_file():contained(member)
                    for name in ('authority.json','result.json'):contained(transaction/name)
                    disposition=transaction/'disposition.json'
                    if disposition.exists():
                        assignment=json.loads(safe_read(disposition)[0])
                        if not isinstance(assignment,dict):refuse('malformed mutation disposition')
                        for key in ('authority_file','evidence_file'):
                            if not isinstance(assignment.get(key),str):refuse('missing mutation disposition dependency')
                            contained(assignment[key])
            inventory_sections=re.findall(r'(?ms)^(?:##[ \t]+Final closure checker inputs|Final closure checker inputs:)[ \t]*\n(.*?)(?=^##[ \t]|\Z)',state)
            if len(inventory_sections)!=1:refuse('expected one Final closure checker inputs inventory')
            inventory_fields=fields(inventory_sections[0])
            for key,provided in (('Superseded plans',plans),('Cycle-accounted plans',cycles)):
                raw=inventory_fields.get(key)
                if raw is None:refuse('missing Final closure checker inputs: '+key)
                declared=[] if raw=='none' else [contained(p.strip(' `')) for p in raw.split(',')]
                if sorted(map(str,provided))!=sorted(map(str,declared)) or len(set(provided))!=len(provided):refuse('applicable plan inventory differs from supplied inputs')
            raw=inventory_fields.get('Closure evidence','none') # Existing zero-input records stay valid.
            declared=[] if raw=='none' else [contained(p.strip(' `')) for p in raw.split(',')]
            if sorted(map(str,evidence))!=sorted(map(str,declared)) or len(set(evidence))!=len(evidence):refuse('applicable closure evidence inventory differs from supplied inputs')
            if inventory_fields.get('Steer directory') not in {str(root),'<run-root>'}:refuse('closure steer inventory does not select this run root')
            phases=list(phase_rows(roadmap))
            if not phases:refuse('no declared phase population')
            numbers={}
            for row in phases:
                review=row.get('Review')
                if review is not None and review not in {'PASS','not applicable','not-applicable'} and not re.fullmatch(r'not[- ]applicable: .+',review):refuse('nonterminal declared phase review')
                number=phase_number(row.values())
                if not re.fullmatch(r'[1-9][0-9]*',number):refuse('unsupported phase identity')
                if number in numbers:refuse("duplicate terminal phase")
                numbers[number]=row.get("Status","").lower()
                phase_text=checked_phase(number)
                status=numbers[number]
                completed={"done","changed","verified","pass","complete","completed","closed"}
                local=phase_status(phase_text)
                if status=="deferred" and local==status:
                    decision=fields(done_block(phase_text)).get("Owner decision")
                    if not filled(decision):refuse("deferred phase lacks owner decision")
                elif status not in completed or local not in completed:
                    refuse("nonterminal declared phase or mismatched disposition")
                else:
                    parts=re.split(r"(?m)^(IMPLEMENTAUDIT_PHASE_(?:START|VERIFY|DONE)|AGENTS_UPDATE_DECISION|CONTINUITY_DECISION)[ \t]*$",phase_text)
                    if parts[1::2]!="IMPLEMENTAUDIT_PHASE_START IMPLEMENTAUDIT_PHASE_VERIFY AGENTS_UPDATE_DECISION CONTINUITY_DECISION IMPLEMENTAUDIT_PHASE_DONE".split():
                        refuse("phase verification order")
                    results=parts[4]
                    criteria=re.split(r"(?im)^[ \t]*##[ \t]+Acceptance criteria\b.*$",parts[2])
                    if len(criteria)!=2:refuse("missing or duplicate acceptance criteria")
                    section=re.split(r"(?m)^[ \t]*(?:##[ \t]+|---[ \t]*$)",criteria[1])[0]
                    items=re.findall(r"(?m)^\s*-\s+(.+)$",section)
                    verdicts=re.findall(r"(?im)^[ \t]*-[ \t]*\[([^]\n]+)\](?!\()[ \t]*(.*)$",results)
                    if not items or len(items)!=len(verdicts):refuse("phase has unverified required criterion")
                    for item,(verdict,detail) in zip(items,verdicts):
                        label=re.sub(r"^\[[xX]\]\s*","",item).strip()+":"
                        if item.startswith("[ ]") or verdict.lower()!="pass" or not criterion(label[:-1]) or not detail.startswith(label) or not filled(detail[len(label):].strip()):
                            refuse("phase has unverified required criterion")
            cursor=phase_value(current.get("Phase",""))
            last=max(numbers,key=int)
            if cursor not in numbers and (cursor!=str(int(last)+1) or numbers[last]=="deferred" or (root/"phases"/("phase-"+cursor+".md")).exists()):
                refuse("undeclared current phase")
            for verdict in re.findall(r'(?m)^cold-review: disposition: ([^|]+)',state):
                if verdict.strip()!='PASS':refuse('nonterminal current cold-review disposition')
            for section,allowed in (('AGENTS_UPDATE_DECISION',{'updated','not warranted','OWNER DECISION'}),('CONTINUITY_DECISION',{'none','updated','deferred','OWNER DECISION'})):
                if re.search(r'(?m)^##[ \t]+'+section+r'\s*$',state) and fields(state,section).get('Status') not in allowed:refuse('nonterminal '+section)
            if any(row['outcome']!='resolved' for row in current_andon_rows(state)):
                refuse('unresolved current Andon outcome prevents terminal closure')
            for row in table_rows(state, decision_columns=(('Finding','Status'),('Consequential',),('Disposition',))):
                if 'Finding' in row and 'Status' in row and row['Status'].lower() not in {'closed','done','verified','resolved','not-applicable','deferred'}:refuse('nonterminal in-scope ledger item')
                if row.get('Consequential','').lower()=='yes' and row.get('Disposition') in {'pending','unresolved',''}:refuse('unresolved consequential residual')
                if row.get('Disposition') in {'deferred','transferred','owner-assigned','risk-accepted'} and not concrete(row.get('Owner / policy ref')):refuse('residual lacks owner/policy disposition')
            deliverables=re.findall(r'(?ms)^##[ \t]+Deliverables[ \t]*\n(.*?)(?=^##[ \t]+|\Z)',"\n".join(live_lines(roadmap)))
            for block in deliverables:
                for line in block.splitlines():
                    if not line.strip():continue
                    match=re.fullmatch(r'- `([^`]+)`',line)
                    if not match:refuse('unsupported deliverable declaration; requires one literal path per bullet')
                    if not safe_read(contained(match[1]))[0].strip():refuse('empty declared deliverable')
            if re.search(r'environment-quirk',state,re.I) or re.search(r'environment-quirk',text,re.I):refuse('unsupported external lesson-lift dependency')
            lesson=run(['bash',str(owner/'check-lesson-lift.sh'),str(closure),'--portable','--repo-root',repo,'--state-file',str(state_path)],allowed=(0,3))
            if lesson.returncode==3:refuse('unsupported external lesson-lift dependency')
            command=['bash',str(owner/'check-closure-surface.sh'),str(closure),'--steer-dir',str(root),'--state-file',str(state_path)]
            for flag,paths in (('--superseded-plan',plans),('--plan-cycle-record',cycles),('--closure-evidence',evidence)):
                for path in paths:command.extend([flag,str(path)])
            run(command)
        if packet:
            packet_raw=safe_read(packet)[0];text=live_text(packet_raw);data=fields(text)
            if current.get('Status')!='BLOCKED' or current.get('Audit object state')!='open':refuse('handoff requires BLOCKED/open state')
            for key in ('Blocker','Owner/source','Next action','Re-entry condition'):needed(current,key)
            check_action(current['Next action'], 'Next action', refuse)
            evidence=contained(needed(current,'Handoff evidence'))
            if not safe_read(evidence)[0].strip():refuse('empty handoff evidence')
            if not re.fullmatch(r'[0-9a-f]{64}',data.get('packet_content_hash','')):refuse('handoff requires exact SHA-256 packet content hash')
            # Only physical LF terminates the hash record. Preserve every
            # other byte, including CRLF, prose and an unterminated final row.
            body=re.sub(br'(?im)^packet_content_hash:[^\n]*(?:\n|\Z)',b'',packet_raw)
            if hashlib.sha256(body).hexdigest()!=data['packet_content_hash']:refuse('handoff packet digest mismatch')
            # Establish physical structure before interpreting receiver obligations.
            run(['bash',str(owner/'check-handoff-packet.sh'),str(packet),'--repo-root',repo])
            packet_markers=markers(text)
            packet_claims=[claim for line in text.splitlines() if (claim:=protocol_claim(line))]
            non_packet_docs=[state]+[live_text(safe_read(p)[0]) for p in (closure,response) if p]
            if (len(packet_markers)!=1 or packet_markers[0] not in {'AUDIT_HANDOFF','ANDON_HANDOFF'}
                    or packet_claims!=packet_markers
                    or any(protocol_claim(line) in ('AUDIT_HANDOFF','ANDON_HANDOFF','FAILURE_HANDOFF') for doc in non_packet_docs for line in doc.splitlines())):
                refuse('one exclusive handoff marker is required')
            handoff_post_markers={'AUDIT_START','AUDIT_VERIFY','AUDIT_GAPS','AUDIT_WARNING','IMPLEMENTAUDIT_PHASE_START','IMPLEMENTAUDIT_PHASE_VERIFY','AGENTS_UPDATE_DECISION','IMPLEMENTAUDIT_PHASE_DONE','IMPLEMENTAUDIT_PAUSE','ANDON_PROBE','ANDON_ESCALATE','CONTINUITY_DECISION','IMPLEMENTAUDIT_CONTINUITY_SAVED'}
            seen_handoff=False
            for line in text.splitlines():
                stripped=line.strip(' \t')
                if not stripped:continue
                if stripped==packet_markers[0]:
                    seen_handoff=True;continue
                if seen_handoff and re.split(r'[ :\t]',stripped,maxsplit=1)[0] in handoff_post_markers:
                    refuse('post-handoff protocol event is forbidden')
            if current.get('Handoff basis')=='owner-request':
                if packet_markers[0]!='AUDIT_HANDOFF':refuse('owner-request handoff is AUDIT_HANDOFF')
            elif current.get('Handoff basis')=='andon':
                for key in ('Failing criterion','Probe and escalation history','Handoff trigger','Remaining blocker','Next owner action'):needed(data,key)
                if data.get('Handoff trigger') not in {'owner-decision','unsafe-scope','missing-authorization','external-dependency','irreproducibility','missing-tool-or-access','no-bounded-countermeasure'}:refuse('not an existing Andon handoff condition')
                if not re.fullmatch(r'[1-9][0-9]*',data.get('Phase','')) or data.get('Phase')!=current.get('Phase'):refuse('Andon handoff phase mismatch')
                if data['Remaining blocker']!=current['Blocker'] or data['Next owner action']!=current['Next action']:refuse('Andon handoff record differs from current blocker/action')
                if phase_status(checked_phase(data["Phase"]))!="blocked":refuse('Andon handoff lacks blocked phase evidence')
                if not any(row['phase']==data['Phase'] and row['outcome']=='blocked (handoff condition)'
                           and row['class'] in "failed-criterion regression hung-command substituted-command owner-unclear generated-artifact-mismatch stale-sidecar policy-conflict impossible-criterion evidence-mismatch transport-infrastructure misplacement false-closure".split()
                           and row['rerun evidence']==current['Handoff evidence'] for row in current_andon_rows(state)):
                    refuse('Andon handoff lacks exact blocked log/evidence')
            else:refuse('handoff basis must be owner-request or andon')
        if selected.returncode==0:run(reader+['--verify-current'])
        if review_owner is not None:
            try:review_owner_after=safe_read(review_owner)[1] if os.path.lexists(review_owner) else None
            except (OSError,ValueError) as exc:refuse('unsupported repository review owner: '+str(exc))
            if review_owner_before!=review_owner_after:refuse('unsupported repository review owner changed during disposition validation')
        if before!=inventory(read_root):refuse('read-set changed during disposition validation')
        if source_before!=source_identity():refuse('packaged owner source changed during validation')
        if args.disposition!='NONTERMINAL_YIELD' and repo_before!=git_identity():refuse('repository identity changed during disposition validation')
    print(json.dumps({'record_disposition':args.disposition,'authority':'NONE','native_enforcement':False,'effect_authority':False,'scope':'constructed record validation; authentic lifecycle acceptance not established'},sort_keys=True))
except (OwnerTimeout,OSError,UnicodeError,ValueError,ZeroDivisionError) as exc:
    outside=not isinstance(exc,OwnerTimeout) and str(exc).startswith('unsupported ')
    kind='OWNER_TIMEOUT' if isinstance(exc,OwnerTimeout) else ('OUT_OF_PROFILE' if outside else 'RECORD_REFUSED')
    print('validate-run-root: '+kind+': '+str(exc)+'; no disposition',file=sys.stderr)
    raise SystemExit(3 if outside else 1)
finally:
    # An owner started ahead and not consumed must not outlive this command.
    with gate:
        for stop in live:
            try:stop()
            except OSError:pass
PYDISPOSITION
  } | "${python_cmd[@]}" -B - "${BASH_SOURCE[0]}" "$@"
  exit $?
fi

if [ "${1:-}" = "--claim-only" ] || [ "${1:-}" = "--claim-custody-only" ]; then
  claim_scope="$1"
  run_arg="${2:-}"; [ "${3:-}" = "--repo-root" ] && repo_arg="${4:-}" || repo_arg=""
  [ -n "$run_arg" ] && [ -n "$repo_arg" ] && [ "$#" -eq 4 ] || { printf 'usage: validate-run-root.sh --claim-only <run-root> --repo-root <repo-root>\n' >&2; exit 2; }
  require_python "strict claim validation"
  exec "${python_cmd[@]}" -I -B - "$run_arg" "$repo_arg" "$claim_scope" <<'PY'
import datetime,os,re,stat,subprocess,sys
from pathlib import Path
run_arg,repo_arg,claim_scope=sys.argv[1:]
def die(s): print('validate-run-root: '+s,file=sys.stderr); raise SystemExit(1)
def canon(p): return os.path.normcase(os.path.abspath(p))
def unsafe(p):
 try: st=os.lstat(p)
 except OSError: die(f'custody path missing: {p}')
 return stat.S_ISLNK(st.st_mode) or bool(getattr(st,'st_file_attributes',0)&0x400)
def lexical_path(raw,base,label):
 if '\x00' in raw: die(f'{label} contains NUL')
 parts=re.split(r'[/\\]+',raw)
 if any(part in ('.','..') for part in parts): die(f'{label} contains a lexical dot alias')
 p=Path(raw)
 if not p.is_absolute():
  if base is None: die(f'{label} must be absolute')
  p=base/p
 chain=Path(p.anchor)
 for part in p.parts[1:]:
  chain=chain/part
  if unsafe(chain): die(f'{label} custody path is symlink/reparse: {chain}')
 return p
repo=lexical_path(repo_arg,None,'repo root')
run=lexical_path(run_arg,repo,'run root')
if not repo.is_dir(): die('repo root is not a regular custody directory')
try:
 top=subprocess.check_output(['git','-C',str(repo),'rev-parse','--show-toplevel'],text=True).strip()
 common=subprocess.check_output(['git','-C',str(repo),'rev-parse','--git-common-dir'],text=True).strip()
except subprocess.CalledProcessError: die('repo root is not a Git worktree')
if canon(top)!=canon(repo): die('supplied repo root is not the canonical Git worktree')
common=common if os.path.isabs(common) else os.path.join(str(repo),common)
try: rel=run.relative_to(repo)
except ValueError: die('run root is outside repository')
for p in [repo,*[repo/Path(*rel.parts[:i]) for i in range(1,len(rel.parts)+1)]]:
 if unsafe(p): die(f'custody path is symlink/reparse: {p}')
if not run.is_dir(): die('run root is not a directory')
claim=run/'.claimed'
if unsafe(claim) or not stat.S_ISREG(os.lstat(claim).st_mode): die('.claimed is not a regular custody file')
rows=claim.read_text(encoding='utf-8').splitlines()
if any(not x or '=' not in x for x in rows): die('.claimed has blank or malformed key')
pairs=[x.split('=',1) for x in rows]; keys=[x[0] for x in pairs]
want=['schema','claim_id','claimed_at_utc','mode','templates','repo_root','git_common_dir','run_base','run_root','run_name']
if keys!=want: die('.claimed v2 keys/order do not match strict schema')
d=dict(pairs)
if d['schema']!='implementaudit.run-claim.v2' or not re.fullmatch(r'[0-9a-f]{32}',d['claim_id']): die('.claimed v2 schema or claim_id invalid')
try:
 if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z',d['claimed_at_utc']): raise ValueError
 datetime.datetime.strptime(d['claimed_at_utc'],'%Y-%m-%dT%H:%M:%SZ')
except ValueError: die('.claimed claimed_at_utc is not RFC3339 UTC whole seconds')
if d['mode']!='full' or d['run_base']!='.IMPLEMENTAUDIT/runs': die('.claimed mode/base is not R0024 strict custody')
if canon(d['repo_root'])!=canon(repo) or canon(d['git_common_dir'])!=canon(common): die('.claimed repository or common-dir custody drift')
if d['run_root']!=rel.as_posix() or d['run_name']!=run.name or len(rel.parts)!=3 or rel.parts[:2]!=('.IMPLEMENTAUDIT','runs'): die('.claimed run identity drift')
if not re.fullmatch(r'[a-z0-9][a-z0-9-]*-[A-Za-z0-9]{6}',d['run_name']): die('.claimed run name is not claim-run shaped')
templates='STATE.md PROTOCOL.md ROADMAP.md THINKING.md sidecars.md tools.md context.md'
if d['templates']!=templates: die('.claimed template promise drift')
for name in templates.split():
 p=run/name
 if claim_scope=='--claim-custody-only' and not os.path.lexists(p): continue
 if unsafe(p) or not stat.S_ISREG(os.lstat(p).st_mode): die(f'claimed template is not regular custody: {name}')
print('validate-run-root: claim ok' if claim_scope=='--claim-only' else
      'validate-run-root: claim custody only; initialization/currentness not asserted')
PY
  exit $?
fi

case "${1:-}" in
  --graph-freshness|--graph-scope|--graph-parent) require_python "graph checks" ;;
esac

if [ "${1:-}" = "--graph-scope" ] || [ "${1:-}" = "--graph-parent" ]; then
  graph_mode="$1"
  if { [ "$graph_mode" = "--graph-scope" ] && [ "$#" -lt 4 ]; } || \
     { [ "$graph_mode" = "--graph-parent" ] && [ "$#" -ne 5 ]; }; then
    printf 'usage: validate-run-root.sh %s <catalog.json> <repo-root> %s\n' \
      "$graph_mode" "$([ "$graph_mode" = "--graph-scope" ] && printf '<path> [path...]' || printf '<scope> <miss|ambiguity|cross-scope|relation-omission>')" >&2
    exit 2
  fi
  shift
  "${python_cmd[@]}" - "$graph_mode" "$@" <<'PY'
import fnmatch, hashlib, json, os, re, subprocess, sys
from pathlib import Path, PurePosixPath

mode, catalog_arg, repo_arg, *args = sys.argv[1:]
repo = Path(repo_arg).resolve()

def stop(message, status=1):
    print(f"validate-run-root: {message}", file=sys.stderr)
    raise SystemExit(status)

def sha(path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as exc:
        stop(f"cannot hash {path}: {exc}", 2)

def covers(row, path):
    root = row["root"]
    return ((root == "." or path.startswith(root + "/")) and
            any(fnmatch.fnmatchcase(path, p) for p in row["include"]) and
            not any(fnmatch.fnmatchcase(path, p) for p in row["exclude"]))

def inside(path, root):
    return path == root or root in path.parents

def sidecar(value, kind, base=None):
    path = Path(value)
    path = path if path.is_absolute() or base is None else base / path
    path, resolved = Path(os.path.abspath(path)), path.resolve()
    if path.is_symlink() or inside(path, repo) or inside(resolved, repo):
        stop(f"invalid graph catalogue: {kind} path is inside repo or is a symlink: {path}")
    return resolved

def unsafe(path):
    return path.is_symlink() or not inside(path.resolve(), repo)

def git_paths(*args):
    return set(subprocess.check_output(["git", "-C", str(repo), "ls-files", *args]).decode("utf-8").split("\0"))

def unique(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("duplicate JSON member")
    return value

def exact(value, names):
    return isinstance(value, dict) and set(value) == set(names.split())

config_names = (".graphifyignore", ".gitignore", ".graphifyinclude")

def scope_root(value):
    if (not isinstance(value, str) or "\\" in value or str(PurePosixPath(value)) != value or
            value != "." and (value.startswith("/") or ".." in PurePosixPath(value).parts)):
        raise ValueError("scope root")
    path = repo if value == "." else repo / value
    if (not path.is_dir() or not inside(path.resolve(), repo) or
            any(part.is_symlink() for part in (path, *path.parents) if inside(part, repo))):
        raise ValueError("scope root")
    return path

def config_keys(root):
    rel = root.relative_to(repo)
    dirs = [repo.joinpath(*rel.parts[:i]) for i in range(len(rel.parts) + 1)]
    return sorted((d / name).relative_to(repo).as_posix() for d in dirs for name in config_names)

catalog_path = sidecar(catalog_arg, "catalogue")

try:
    payload = json.loads(catalog_path.read_text(encoding="utf-8"), object_pairs_hook=unique)
except (OSError, UnicodeError, ValueError) as exc:
    stop(f"invalid graph catalogue: {exc}")

hex40, hex64 = re.compile(r"^[0-9a-fA-F]{40}$"), re.compile(r"^[0-9a-fA-F]{64}$")
try:
    if not exact(payload, "schema scopes"):
        raise ValueError("catalogue members")
    rows = payload["scopes"]
    if type(payload.get("schema")) is not int or payload["schema"] != 1 or not isinstance(rows, list) or not rows:
        raise ValueError("schema/scopes")
    scopes = {}
    for row in rows:
        if not exact(row, "name parent root include exclude file_count files config graph graph_sha256 build"):
            raise ValueError("scope members")
        name = row["name"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", name) or name in scopes:
            raise ValueError("scope name")
        include, exclude, files = row["include"], row["exclude"], row["files"]
        build, config, root = row["build"], row["config"], scope_root(row["root"])
        if not exact(build, "commit tool version mode llm rules_sha256 scope_sha256"):
            raise ValueError(f"scope {name} build members")
        if (not isinstance(include, list) or not include or
                not isinstance(exclude, list) or
                not all(isinstance(p, str) for p in include + exclude)):
            raise ValueError(f"scope {name}")
        rules_sha = hashlib.sha256(json.dumps([sorted(include), sorted(exclude)], separators=(",", ":")).encode()).hexdigest()
        patterns = include + exclude
        if (include != sorted(set(include)) or exclude != sorted(set(exclude)) or
                not all(p and not p.startswith("/") and ".." not in PurePosixPath(p).parts for p in patterns) or
                not isinstance(files, dict) or row["file_count"] != len(files) or
                type(row["file_count"]) is not int or row["file_count"] < 0 or
                not all(isinstance(p, str) and hex64.fullmatch(v or "") for p, v in files.items()) or
                list(files) != sorted(files) or
                not all(covers(row, p) for p in files) or
                not isinstance(config, dict) or list(config) != config_keys(root) or
                not all(v is None or (isinstance(v, str) and hex64.fullmatch(v)) for v in config.values()) or
                not isinstance(row["graph"], str) or not hex64.fullmatch(row["graph_sha256"] or "") or
                row.get("parent") is not None and not isinstance(row.get("parent"), str) or
                not hex40.fullmatch(build.get("commit", "")) or
                not all(isinstance(build.get(k), str) and build[k] for k in ("tool", "version", "mode")) or
                build.get("rules_sha256") != rules_sha or
                build.get("llm") is not False):
            raise ValueError(f"scope {name}")
        contract_build = dict(build)
        del contract_build["scope_sha256"]
        contract = {
            "name": name,
            "parent": row.get("parent"),
            "root": row["root"],
            "include": include,
            "exclude": exclude,
            "file_count": row["file_count"],
            "files": files,
            "config": config,
            "build": contract_build,
        }
        scope_sha = hashlib.sha256(json.dumps(
            contract, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        if build.get("scope_sha256") != scope_sha:
            raise ValueError(f"scope {name}")
        scopes[name] = row
    for name, row in scopes.items():
        parent = row.get("parent")
        if parent is not None:
            parent_row = scopes.get(parent)
            if (parent_row is None or not inside(scope_root(row["root"]), scope_root(parent_row["root"])) or
                    not set(row["files"]) < set(parent_row["files"]) or
                    not all(covers(parent_row, path) for path in row["files"])):
                raise ValueError(f"parent {name}")
        seen = {name}
        while parent is not None:
            if parent in seen:
                raise ValueError(f"parent cycle {name}")
            seen.add(parent)
            parent = scopes[parent].get("parent")
    for commit in {row["build"]["commit"] for row in rows}:
        if subprocess.call(["git", "-C", str(repo), "merge-base", "--is-ancestor", commit, "HEAD"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL):
            raise ValueError(f"build commit {commit}")
except (AttributeError, KeyError, TypeError, ValueError) as exc:
    stop(f"invalid graph catalogue: {exc}")

def normalise(value):
    value = str(value).replace("\\", "/").removeprefix("./")
    if (not value or Path(value).is_absolute() or re.match(r"^[A-Za-z]:/", value) or
            ".." in PurePosixPath(value).parts or value == ".git" or value.startswith(".git/")):
        stop(f"invalid query path: {value}", 2)
    return value

relation_omission = False
if mode == "--graph-scope":
    paths = [normalise(p) for p in args]
    candidates = [r for r in rows if all(covers(r, p) for p in paths)]
    if not candidates:
        stop("graph-route: wrong/overbroad-scope fallback=deterministic-live-file-census broaden=false llm=false")
    selected = min(candidates, key=lambda r: (r["file_count"], r["name"]))
    reason = "smallest-cover"
else:
    current, reason = args
    if current not in scopes:
        stop(f"unknown graph scope: {current}")
    if reason == "relation-omission":
        relation_omission, selected = True, scopes[current]
    elif reason not in {"miss", "ambiguity", "cross-scope"}:
        stop(f"invalid broadening reason: {reason}", 2)
    else:
        if scopes[current].get("parent") is None:
            stop(f"scope has no declared parent: {current}")
        selected = scopes[scopes[current]["parent"]]
        reason = f"parent:{reason}"

check_rows = ([selected] if relation_omission else [scopes[current], selected]) if mode == "--graph-parent" else [selected]
for selected in check_rows:
    graph = sidecar(selected["graph"], "graph", catalog_path.parent)
    if not graph.is_file():
        stop(f"stale-sidecar: missing graph {selected['name']}")
    try:
        graph_bytes = graph.read_bytes()
    except OSError as exc:
        stop(f"cannot read graph {graph}: {exc}", 2)
    if hashlib.sha256(graph_bytes).hexdigest().lower() != selected["graph_sha256"].lower():
        stop(f"stale-sidecar: graph-digest {selected['name']}")
    try:
        graph_payload = json.loads(graph_bytes, object_pairs_hook=unique)
    except (UnicodeError, ValueError):
        stop(f"stale-sidecar: invalid graph {selected['name']}")
    if (not isinstance(graph_payload, dict) or
            not isinstance(graph_payload.get("nodes"), list) or
            not isinstance(graph_payload.get("links", graph_payload.get("edges")), list) or
            not isinstance(graph_payload.get("graph"), dict)):
        stop(f"stale-sidecar: invalid graph {selected['name']}")
    if graph_payload["graph"].get("implementaudit_scope_sha256") != selected["build"]["scope_sha256"]:
        stop(f"stale-sidecar: graph-scope-binding {selected['name']}")
    sources = []
    for node in graph_payload["nodes"]:
        source = node.get("source_file") if isinstance(node, dict) else None
        if (not isinstance(source, str) or "\\" in source or
                str(PurePosixPath(source)) != source or source.startswith("/") or
                ".." in PurePosixPath(source).parts):
            stop(f"stale-sidecar: graph-population {selected['name']}")
        sources.append(source if selected["root"] == "." else f"{selected['root']}/{source}")
    if set(sources) != set(selected["files"]):
        stop(f"stale-sidecar: graph-population {selected['name']}")

    for rel, expected_digest in selected["config"].items():
        path = repo / rel
        if unsafe(path):
            stop(f"stale-sidecar: unsafe-path {rel}")
        if path.exists() and not path.is_file():
            stop(f"stale-sidecar: config-drift {rel}")
        actual = sha(path) if path.is_file() else None
        if actual != expected_digest:
            stop(f"stale-sidecar: config-drift {rel}")

    root = scope_root(selected["root"])
    for rel in config_keys(root):
        path = repo / rel
        active = path.is_file() and any(line.strip() and not line.lstrip().startswith("#") for line in path.read_text(encoding="utf-8", errors="ignore").splitlines())
        if active and (path.name == ".graphifyinclude" or path.parent != repo):
            stop(f"stale-sidecar: unsupported-config {rel}")
    ignore = ".graphifyignore" if selected["config"][".graphifyignore"] else ".gitignore"
    if selected["config"][ignore] and any("**" in rule and not rule.lstrip().startswith(("#", "!")) for rule in (repo / ignore).read_text(encoding="utf-8", errors="ignore").splitlines()):
        stop(f"stale-sidecar: unsupported-ignore-pattern {ignore}")

    try:
        exclude = [f"--exclude-from={repo / ignore}"] if selected["config"][ignore] else []
        output = git_paths("--cached", "--others", "-z", *exclude)
        if exclude:
            output -= git_paths("--cached", "-i", "-z", *exclude)
    except (OSError, subprocess.CalledProcessError, UnicodeError) as exc:
        stop(f"cannot census graph scope: {exc}", 2)
    covered = [p for p in output if p and covers(selected, p)]
    for rel in covered:
        path = repo / rel
        if unsafe(path):
            stop(f"stale-sidecar: unsafe-path {rel}")
    current = sorted(p for p in covered if (repo / p).is_file())
    expected = selected["files"]
    new = sorted(set(current) - set(expected))
    deleted = sorted(set(expected) - set(current))
    if new:
        stop(f"stale-sidecar: new {new[0]}")
    if deleted:
        stop(f"stale-sidecar: deleted {deleted[0]}")
    if mode == "--graph-scope" and any(p not in expected for p in paths):
        stop("graph-route: wrong/overbroad-scope query-path-not-indexed fallback=deterministic-live-file-census broaden=false llm=false")
    for rel in current:
        if sha(repo / rel).lower() != expected[rel].lower():
            stop(f"stale-sidecar: changed {rel}")

if relation_omission:
    print("graph-route: extractor/relation-model omission fallback=deterministic-live-file-census broaden=false llm=false")
    raise SystemExit(0)
build = selected["build"]
print(
    f"graph-scope: {selected['name']} graph={graph} files={selected['file_count']} "
    f"reason={reason} build={build['commit']} tool={build['tool']}@{build['version']} "
    f"mode={build['mode']} llm=false"
)
PY
  exit $?
fi

if [ "${1:-}" = "--graph-freshness" ]; then
  if [ "$#" -ne 3 ]; then
    printf 'usage: validate-run-root.sh --graph-freshness <graph.json> <repo-root>\n' >&2
    exit 2
  fi

  graph_path="$2"
  repo_path="$3"
  [ -f "$graph_path" ] || {
    printf 'validate-run-root: graph freshness input is not a file: %s\n' "$graph_path" >&2
    exit 2
  }

  built_at_commit="$("${python_cmd[@]}" - "$graph_path" <<'PY'
import json
import sys

path = sys.argv[1]
try:
    with open(path, encoding="utf-8") as handle:
        payload = json.load(handle)
except (OSError, UnicodeError, json.JSONDecodeError) as exc:
    sys.stderr.write(f"validate-run-root: invalid graph freshness input: {exc}\n")
    raise SystemExit(1)

value = payload.get("built_at_commit")
if not isinstance(value, str) or not value:
    sys.stderr.write("validate-run-root: graph.json has no string built_at_commit\n")
    raise SystemExit(1)
sys.stdout.write(value + "\n")
PY
)"
  parse_status=$?
  [ "$parse_status" -eq 0 ] || exit 1

  if ! printf '%s\n' "$built_at_commit" | grep -Eq '^[0-9a-fA-F]{40}$'; then
    printf 'validate-run-root: graph.json built_at_commit must be one full 40-hex commit SHA\n' >&2
    exit 1
  fi

  live_head="$(git -C "$repo_path" rev-parse HEAD 2>/dev/null)" || {
    printf 'validate-run-root: cannot resolve git rev-parse HEAD for %s\n' "$repo_path" >&2
    exit 2
  }

  if [ "$(printf '%s' "$built_at_commit" | tr '[:upper:]' '[:lower:]')" != \
       "$(printf '%s' "$live_head" | tr '[:upper:]' '[:lower:]')" ]; then
    printf 'validate-run-root: stale-sidecar: built_at_commit %s != git rev-parse HEAD %s\n' \
      "$built_at_commit" "$live_head" >&2
    exit 1
  fi
  exit 0
fi

# BEGIN generated live-record filter
live_record() {
  LC_ALL=C awk -v policy="${2:-lines}" '
    function unpad(v) {
      sub(/^([ \t]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+/, "", v)
      sub(/([ \t]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+$/, "", v)
      return v
    }
    function emit(raw, line, cells, n, j) {
      line=unpad(raw)
      if (fence!="") {
        if(index(line,fence)==1 && line~/^(````*|~~~~*)$/) fence=""
        if(policy!="lesson") print ""
        return
      }
      if(match(line,/^(````*|~~~~*)/)) {
        fence=substr(line,1,RLENGTH)
        if(policy!="lesson") print ""
        return
      }
      if (policy!="lesson" && line~/^\|/) {
        n=split(line,cells,/\|/)
        for(j=1;j<=n;j++) {
          cell=unpad(cells[j])
          # Only the modern repair evidence field treats code padding as
          # presentation. Never reinterpret a path, outcome or owner tag.
          if(policy=="repairs" && n==10 && j==8) {
            while(sub(/^`+/, "", cell) || sub(/`+$/, "", cell)) cell=unpad(cell)
          }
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
# END generated live-record filter

check_recurrence_decision() {
  local ledger="$1" findings
  findings="$(live_record "$ledger" repairs | LC_ALL=C awk -F'|' '
    function trim(v) { gsub(/^[ \t]+|[ \t]+$/, "", v); return v }
    function owner_source(v, rest, path, n) {
      # A prior-owner/source annotation is not a repair field. Never let
      # an ambiguous path replace the last applicable owner.
      while(match(v,/(^|[ \t;(,])owner\/source[ \t]*=[ \t]*/)) {
        v=substr(v,RSTART+RLENGTH)
        path=v
        sub(/[ \t;,)]+.*$/, "", path)
        if (++n>1 || path=="") {invalid_owner=1;return ""}
      }
      if (!n) return ""
      gsub(/\\/, "/", path)
      # Collapse internal empty components while retaining a UNC prefix.
      while (match(path,/[^/]\/\/+/))
        path=substr(path,1,RSTART) "/" substr(path,RSTART+RLENGTH)
      while (sub(/^\.\//, "", path) || sub(/\/\.\//,"/",path)) {}
      if(path=="" || path=="." || path=="-" || path~/(^|\/)\.\.(\/|$)/) {invalid_owner=1;return ""}
      return path
    }
    function repair_complete(evidence,outcome) {
      if(tolower(trim(evidence))~/^(-|none|pending|todo|tbd|unknown|n\/a|not applicable)?$/) return 0
      return outcome=="resolved" || outcome=="open (rerun pending)" ||
        outcome=="blocked (handoff condition)" ||
        outcome~/^escalated \(cites #[1-9][0-9]*(, #[1-9][0-9]*)*\)$/
    }
    { mark=trim($0) }
    /^Mechanism-replacement decision:/ {
      if ($0 ~ /^Mechanism-replacement decision:[ \t]*(replace-mechanism|continue|escalate-to-convergence-mode)[ \t]*\([^()]*[[:alnum:]][^()]*\)[ \t]*$/) {
        valid_decision[NR]=1
      } else {
        invalid=invalid " " NR
      }
    }
    /^[ \t]*AUDIT_COMPLETE[ \t]*$/ {
      if (audit_complete_line == 0) audit_complete_line=NR
    }
    mark~/^##[ \t]/ {in_andon=tolower(trim(substr(mark,4)))=="andon log";new_format=0;next}
    in_andon && tolower(mark) ~ /^\|[ \t]*#[ \t]*\|[ \t]*occ[ \t]*\|[ \t]*phase[ \t]*\|[ \t]*class[ \t]*\|/ {
      new_format=1; next
    }
    in_andon && new_format && mark~/^\|[[:space:]]*[0-9]+[[:space:]]*\|/ {
      if (NF!=10 || $NF!="") {invalid_row=1;next}
      occ=trim($3); cls=trim($5)
      if (occ == "" || cls == "") next
      key=cls SUBSEP occ
      if (!(key in seen)) {
        seen[key]=1
        count[cls]++
        last_line[cls]=NR
      }
      owner=owner_source($7)
      if (owner!="" && repair_complete(trim($8),trim($9))) {
        previous_owner[cls]=last_owner[cls]
        last_owner[cls]=owner
        last_line[cls]=NR
      }
    }
    END {
      for (cls in count) {
        if (count[cls] < 3 || last_owner[cls] == "" || previous_owner[cls] != last_owner[cls]) continue
        found=0
        for (line in valid_decision) {
          if ((line + 0) > last_line[cls] &&
              (audit_complete_line == 0 || (line + 0) < audit_complete_line)) found=1
        }
        if (!found) missing=missing " " cls
      }
      if (invalid_owner) print "ambiguous Andon repair owner/source"
      if (invalid_row) print "malformed Andon record row in recurrence ledger"
      if (invalid!="") print "invalid Mechanism-replacement decision: line(s)" invalid " (allowed: replace-mechanism (<what>) / continue (<justification>) / escalate-to-convergence-mode (<shared invariant>))"
      if (missing!="") print "Andon class(es)" missing " reached 3 distinct linked occurrences with the last 2 repairs on one owner/source; add a following Mechanism-replacement decision:"
    }')" || { err "Andon ledger read failed"; return; }
  [ -z "$findings" ] || err "$findings"
}

intent_value() {
  awk -v key="$2:" 'index($0,key)==1 && !seen {seen=1;sub(/^[^:]*:[[:space:]]*/,"");print}' < "$1"
}
duration_seconds() {
  [[ "$1" =~ ^([0-9]+)([smhd]?)$ ]] || return
  case "${BASH_REMATCH[2]}" in '') m=1;; s) m=1;; m) m=60;; h) m=3600;; d) m=86400;; esac
  printf '%s\n' "$((BASH_REMATCH[1] * m))"
}
process_identity_matches() {
  "${python_cmd[@]}" - "$@" <<'PY'
import json,sys
p,l,i,b,c=sys.argv[1:]
try:
 x=json.load(open(p,encoding="utf-8"))
except (OSError,UnicodeError,json.JSONDecodeError): raise SystemExit(1)
if isinstance(x,dict): x=[x]
keys={"lane_id","host_os","host_boot_id","pid","process_creation_time"}
ok=any(isinstance(r,dict) and keys<=r.keys() and r["lane_id"]==l and isinstance(r["host_os"],str) and r["host_os"] and str(r["pid"])==i and r["host_boot_id"]==b and r["process_creation_time"]==c for r in x)
raise SystemExit(not ok)
PY
}
window_source() {
  cat <<'PYWINDOW'
import os,re,stat
from pathlib import Path

def window_entries(lines):
    """Only syntax and physical positions. Each caller owns its evidence checks."""
    result=[]
    inside=False
    keys={"opened_at","closed_at","chain","state","opening_identity_receipt",
          "opening_identity_sha256","closing_identity_receipt","closing_identity_sha256"}
    for index,raw in enumerate(lines):
        text=(raw.splitlines() or [""])[0]
        view=text.lstrip("\ufeff")
        if re.match(r"""(?i)^\s*['"`]?verification[_ -]?window['"`]?\s*:""",view):
            if text!="verification_window:" or inside or result:
                raise ValueError("malformed or repeated verification_window header")
            inside=True
            continue
        if re.match(r"^\s*-\s*surfaces\s*:",view):
            m=re.fullmatch(r"(\s+)-\s+surfaces:\s*\[(.*)\]\s*",text)
            if not inside or not m:raise ValueError("malformed verification_window entry")
            surfaces=[item.strip().strip("'\"\x60") for item in m[2].split(",")]
            if any(not s.strip() for s in surfaces):
                raise ValueError("empty verification_window surface")
            result.append(dict(surfaces=surfaces,lines={},indent=m[1]+"  "))
            continue
        if not view.strip():continue
        if inside and not view[0].isspace():
            if not result:raise ValueError("empty verification_window block")
            inside=False
        if not inside:
            if re.match(r"^\s+(opened_at|closed_at|(?:opening|closing)_identity_(?:receipt|sha256))\s*:",view):
                raise ValueError("orphan verification_window field")
            continue
        field=re.fullmatch(r"\s+([a-z0-9_]+):\s*(.*?)\s*",text)
        if not field or field[1] not in keys or not result:
            raise ValueError("malformed verification_window field or entry")
        key,value=field.groups()
        entry=result[-1]
        if key in entry["lines"]:
            raise ValueError(f"verification_window entry contains duplicate key: {key}")
        if value[:1] and value[0] in "'\"\x60":
            if len(value)<2 or value[-1]!=value[0]:raise ValueError("unpaired verification_window quote")
            value=value[1:-1]
        entry[key]=value
        entry["lines"][key]=index
    if inside and not result:raise ValueError("empty verification_window block")
    for number,entry in enumerate(result,1):
        if entry.get("state") not in ("prepared","open","closed"):
            raise ValueError(f"verification_window entry {number} is incomplete or invalid")
    return result

def linked(path):
    info=path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info,"st_file_attributes",0)&0x400)

def window_regular(path):
    try:
        info=path.lstat()
        return stat.S_ISREG(info.st_mode) and info.st_nlink==1 and not linked(path)
    except OSError:return False

def retired(folder,source):
    if linked(source) or linked(source.parent) or not all(
        window_regular(source/name) for name in ("launch-intent.md","chain-status.txt","chain.done")):
        return False
    status=folder/'chain-status.txt'
    intent=folder/'launch-intent.md'
    if linked(folder) or linked(folder.parent) or not all(map(window_regular,(intent,status,folder/'chain.done'))):return False
    terminal=None
    exits=[]
    for line in status.read_text(encoding="utf-8").splitlines():
        token=re.fullmatch(r"(?:state:[ \t]*)?(running|succeeded|failed|aborted|terminal-state-unverified|contaminated|infrastructure-failed)",line.strip())
        if token:
            if terminal:return False
            if token[1]!="running":terminal=token[1]
        code=re.fullmatch(r"exit[ \t]*[=:][ \t]*([0-9]+)",line.strip())
        if code:exits.append(code[1])
    if terminal not in ("succeeded","failed") or len(exits)!=1:return False
    if (terminal=="succeeded")!=bool(re.fullmatch("0+",exits[0])):return False
    windows=window_entries(intent.read_bytes().decode("utf-8").splitlines(keepends=True))
    return all(w["state"]=="closed" and re.fullmatch("[a-f0-9]{40}",w.get("closed_at","")) for w in windows)
PYWINDOW
}

check_background_chains() {
  local root="$1" state="$2" chain source_chain id intent status budget signal expected timeout mode cadence why es ts polls line pid boot created rc
  [ -d "$root/background" ] || return
  local content_only=() observed_chains=() overruns=()
  # Temporary copy pathnames must not masquerade as an owned process selector.
  [ "$nonterminal_yield" != yes ] || content_only=(-h)
  local hidden
  for chain in "$root"/background/* "$root"/background/.[!.]* "$root"/background/..?*; do
    [ -d "$chain" ] || continue; id="${chain##*/}"
    hidden=no
    if [[ $id == .* ]]; then
      hidden=yes
      if [ ! -e "$chain/launch-intent.md" ] && [ ! -L "$chain/launch-intent.md" ]; then continue; fi
    elif [[ $id =~ @[0123456789abcdef]{40}$ ]]; then
      err "background/$id reserved background chain ID"; continue
    fi
    source_chain="$chain"
    [ "$hidden" = yes ] || observed_chains+=("$id")
    if [ "$nonterminal_yield" = yes ]; then
      # Read the original owner's grammar from safe copies. Rechecks below bind
      # the original paths; a later FIFO swap cannot block the shell consumers.
      # Display IDs can collide (for example after trailing-newline removal).
      # Each original chain needs private completion/status/recursive copies.
      chain="$(mktemp -d "$validation_snapshots/background.XXXXXXXX")" \
        || { err "yield read-set background snapshot allocation failed"; continue; }
      yield_track_dependency --capture "$source_chain/launch-intent.md" "$chain/launch-intent.md" \
        || { err "yield read-set background intent capture failed"; continue; }
    fi
    intent="$chain/launch-intent.md"; status="$chain/chain-status.txt"
    [ -f "$intent" ] || { err "background/$id missing launch-intent.md"; continue; }
    if [ "$hidden" = yes ]; then
      if [ "$nonterminal_yield" = yes ]; then
        yield_track_dependency --background-presence "$source_chain/chain.done" "$chain/chain.done" &&
          yield_track_dependency --background-status "$source_chain/chain-status.txt" "$status" ||
          { err "yield read-set hidden chain capture failed"; continue; }
      fi
      if ! retirement="$({ window_source; cat <<'PYRETIRED'
import sys
try:
    if retired(Path(sys.argv[1]),Path(sys.argv[2])):print("retired")
except (OSError,ValueError) as exc:
    print(str(exc),file=sys.stderr)
PYRETIRED
      } | "${python_cmd[@]}" - "$chain" "$source_chain")" || [ "$retirement" != retired ]; then
        err "background/$id live dot-prefixed background chain"
      fi
      continue
    fi
    local normalized flags
    normalized="$(mktemp -d "$validation_snapshots/supervision.XXXXXXXX")" ||
      { err "background/$id supervision normalization allocation failed"; continue; }
    if [ "$nonterminal_yield" = yes ]; then
      yield_track_dependency --ordinary "$source_chain" "$normalized" ||
        { err "yield read-set background supervision normalization failed"; continue; }
    else
      yield_read_identity --ordinary-direct "$source_chain" "$normalized" >/dev/null ||
        { err "background/$id supervision normalization failed"; continue; }
    fi
    intent="$normalized/launch-intent.md"; status="$normalized/chain-status.txt"
    if ! IFS= read -r flags < "$normalized/result" || [[ "$flags " != "complete "* ]] || [ ! -f "$intent" ]; then
      err "background/$id incomplete supervision normalization"; continue
    fi
    if [[ " $flags " == *" closed "* ]]; then
      if [ "$nonterminal_yield" = yes ]; then
        yield_track_dependency --background-presence "$source_chain/chain.done" "$chain/chain.done" \
          || { err "yield read-set background completion capture failed"; continue; }
      fi
      [ -f "$chain/chain.done" ] \
        || err "background/$id closed verification window lacks chain.done"
      if [[ " $flags " == *" invalid "* ]]; then
        err "background/$id closed verification window lacks a full-SHA closed_at"
      fi
    fi
    if [ "$root_done" = yes ] &&
       [[ " $flags " == *" open "* ]]; then
      err "background/$id verification window remains open at run-root closure"
    fi
    # Consume the captured intent and reconcile its classification.
    if grep -E '^(poll_budget|terminal_signal|expected_duration|transport_timeout|launch_mode|report_cadence):' -- "$intent" >/dev/null; then
      [[ " $flags " == *" modern "* ]] || { err "background/$id inconsistent supervision intent"; continue; }
    elif [ "$?" -eq 1 ] && [[ " $flags " != *" modern "* ]]; then
      warn "background/$id legacy launch intent; #81 checks skipped"; continue
    else
      err "background/$id incomplete supervision intent"; continue
    fi
    if ! { budget="$(intent_value "$intent" poll_budget)" && signal="$(intent_value "$intent" terminal_signal)" &&
           expected="$(intent_value "$intent" expected_duration)" && timeout="$(intent_value "$intent" transport_timeout)" &&
           mode="$(intent_value "$intent" launch_mode)" && cadence="$(intent_value "$intent" report_cadence)" &&
           why="$(intent_value "$intent" report_cadence_justification)"; }; then
      err "background/$id incomplete supervision intent"; continue
    fi
    [ -n "$cadence" ] || cadence=on-failure-and-terminal
    [[ "$budget" =~ ^[1-9][0-9]*$ ]] || err "background/$id invalid poll_budget"
    [[ "$signal" =~ ^[^[:space:]]+$ ]] || err "background/$id invalid terminal_signal"
    case "$mode" in inline|detached);; *) err "background/$id invalid launch_mode";; esac
    case "$cadence" in per-item|on-failure-and-terminal|terminal-only);; *) err "background/$id invalid report_cadence";; esac
    [ "$cadence" != per-item ] || [[ "$why" =~ [[:alnum:]] ]] || err "background/$id per-item cadence lacks justification"
    es="$(duration_seconds "$expected" 2>/dev/null || :)"; ts="$(duration_seconds "$timeout" 2>/dev/null || :)"
    [ -n "$es" ] || err "background/$id invalid expected_duration"; [ -n "$ts" ] || err "background/$id invalid transport_timeout"
    if [ -n "$es" ] && [ -n "$ts" ] && [ "$mode" = inline ] && [ "$es" -ge "$ts" ]; then err "background/$id inline launch meets/exceeds ceiling"; fi
    [[ " $flags " == *" status "* ]] || continue
    [ -f "$status" ] || { err "background/$id missing normalized status"; continue; }
    if [ "$nonterminal_yield" = yes ]; then
      yield_track_dependency --background-scan "$source_chain" "$chain" \
        || { err "yield read-set background scan capture failed"; continue; }
    fi
    polls="$(grep -c '^probe:' -- "$status" 2>/dev/null || :)"
    if [[ "$budget" =~ ^[1-9][0-9]*$ ]] && [ "$polls" -gt "$budget" ]; then
      overruns+=("${source_chain##*/}" "$budget")
    fi
    local reports
    # Consume every normalized report. Require a terminal result even
    # when no report applies, independently of the evaluator exit.
    if ! reports="$(awk '
      /^report: item=/ {item=1; if (/outcome=/ && !/outcome=failure([ |]|$)/) narrated=1}
      END {print narrated ? "success" : item ? "item" : "none"}
    ' < "$status")" || [[ ! $reports =~ ^(success|item|none)$ ]]; then
      err "background/$id incomplete report observation"
    elif [ "$cadence" = on-failure-and-terminal ] && [ "$reports" = success ]; then err "background/$id default cadence narrated success"
    elif [ "$cadence" = terminal-only ] && [ "$reports" != none ]; then err "background/$id terminal-only narrated item"; fi
    awk '/^checkpoint:/{c=NR}/^wait: blocking/{if(!c||c>=NR)b=1}END{exit b}' < "$status" || err "background/$id wait lacks checkpoint"
    if grep -R -E "Name[[:space:]]*=[[:space:]]*['\"][^'\"]*\\.exe|pkill[[:space:]]+-f|taskkill([.]exe)?[[:space:]].*/IM|Get-CimInstance[[:space:]]+Win32_Process" -- "$chain" >/dev/null; then
      err "background/$id broad kill authority"
    elif [ "$?" -ne 1 ]; then err "background/$id incomplete process scan"; fi
    local selection
    if ! selection="$(
      { grep -R "${content_only[@]}" -E 'Get-Process([[:space:]]|$)' -- "$chain" || [ "$?" -eq 1 ]; } |
      LC_ALL=C awk '
      /Get-Process([[:space:]]|$)/ && !/Get-Process[[:space:]]+-Id([[:space:]]|$)/ {broad=1}
      END {print broad ? "broad" : "complete"}
    ' "$intent" "$status" -)"; then
      err "background/$id incomplete Get-Process evaluation"
    elif [ "$selection" = broad ]; then err "background/$id broad Get-Process"
    elif [ "$selection" != complete ]; then err "background/$id incomplete Get-Process result"; fi
    while IFS= read -r line; do
      pid="$(sed -n 's/.*pid=\([0-9][0-9]*\).*/\1/p' <<<"$line")"; boot="$(sed -n 's/.*host_boot_id=\([^ |]*\).*/\1/p' <<<"$line")"; created="$(sed -n 's/.*process_creation_time=\([^ |]*\).*/\1/p' <<<"$line")"
      if [ -z "$pid" ] || [ -z "$boot" ] || [ -z "$created" ] || [ ! -f "$chain/process-started.json" ]; then err "background/$id kill lacks process-started.json identity"; continue; fi
      if process_identity_matches "$chain/process-started.json" "$id" "$pid" "$boot" "$created"; then :; else rc=$?; [ "$rc" -eq 2 ] && err "background/$id python required for kill ledger" || err "background/$id kill identity not ledger-owned"; fi
    done < <(grep '^kill:' -- "$status" 2>/dev/null || :)
  done
  if (( ${#overruns[@]} )); then
    # One unambiguous budget may use historical bare evidence. Distinct
    # overruns at the same budget need attributable chain records.
    if ! { live_record_syntax; cat <<'PY'
# Attribution is determined over observed chains, not only the subset
# exceeding its budget. A named non-overrun cannot become bare evidence.
population_end=3+int(sys.argv[2])
known=set(sys.argv[3:population_end])
args=iter(sys.argv[population_end:])
chains=list(zip(args,args))
entries={}
import unicodedata
def folded_parts(value):
    return [unicodedata.normalize("NFC",p).casefold()
            for p in value.replace("\\","/").split("/") if p not in ("",".")]

def presentations(value):
    for spelling in (value,value.replace("\x60","")):
        yield spelling
        yield re.sub(r"\s+@", "@", spelling)

def contains(parts,other):
    return bool(other) and any(parts[i:i+len(other)]==other for i in range(len(parts)-len(other)+1))

def collides(forms,bound=None):
    for spelling in forms:
        if "\\" not in spelling:continue
        folded=folded_parts(spelling)
        for observed in known:
            if "\\" not in observed or observed==bound:continue
            if bound and contains(bound.split("\\"),observed.split("\\")):continue
            for candidate in presentations(observed):
                if contains(folded,folded_parts(candidate)):return True
    return False

def reference_chain(value,scope=False):
    # Preserve original spellings until both exact ownership and ambiguity
    # have been decided. Folded components never grant identity.
    forms=set()
    def bind(name):
        # Untransformed exact POSIX components outrank folded twins.
        # A shorter binding must not discard a distinct normalized literal.
        if not anchored and not wrapped and exact==name:return name
        if anchored or wrapped:
            aliases={unicodedata.normalize("NFC",p).casefold()
                     for k in known if k!=name and "\\" not in k for p in presentations(k)}
            for form in forms:
                parts=folded_parts(form)
                if parts[:1]==["background"]:parts=parts[1:]
                if len(parts)==1 and parts[0] in aliases:return ""
        return "" if collides(forms,name) else name
    literal=[p for p in value.split("/") if p not in ("",".")]
    if literal[:1]==["background"]:literal=literal[1:]
    exact=literal[0] if len(literal)==1 else None
    anchored=wrapped=False
    while value:
        forms.update(presentations(value))
        if value in known:return bind(value)
        if not value.startswith(("/","\\")) and not re.match("[A-Za-z]:",value):
            for path in (value,value.replace("\\","/")):
                relative=[p for p in path.split("/") if p not in ("",".")]
                if relative[:1]==["background"]:relative=relative[1:]
                if len(relative)==1 and relative[0] in known:return bind(relative[0])
        anchor=re.fullmatch(r"(.+?)\s*@[a-fA-F0-9]{40}",value)
        if anchor and not scope and not anchored:
            anchored=True
            value=anchor[1].strip()
        elif value.startswith("\x60") and value.endswith("\x60") and not wrapped:
            wrapped=True
            value=value[1:-1].strip()
        else:break
    if not value or "\x60" in value or value.startswith(("/","\\")) or re.match("[A-Za-z]:",value):return ""
    parts=[p for p in value.split("/") if p not in ("",".")]
    first=int(bool(parts) and parts[0]=="background")
    if first<len(parts) and parts[first] in known:
        tail="/".join(parts[first+1:]).replace("\\","/")
        parts=parts[:first+1]+[p for p in tail.split("/") if p not in ("",".")]
    else:
        parts=[p for p in value.replace("\\","/").split("/") if p not in ("",".")]
    if not parts or ".." in parts:return ""
    index=int(parts[0]=="background")
    if index==len(parts):return ""
    named=parts[index]
    if named in known:
        suffix=parts[index+1:]
        if scope and suffix:return ""
        if any(p.casefold()=="background" or not re.fullmatch(r"[\w.+-]+",p) for p in suffix):return ""
        return bind(named)
    if index or scope or collides(forms):return ""
    if any(not re.fullmatch(r"[\w.+-]+",p) or p.casefold()=="background" for p in parts):return ""
    aliases={unicodedata.normalize("NFC",form).casefold() for k in known for form in presentations(k)}
    if any(p in aliases for spelling in forms for p in folded_parts(spelling)):return ""
    if parts[-1] in ("chain-status.txt","chain.done","launch-intent.md","process-started.json"):return ""
    return None
for cells in andon_entries(Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()):
    if cells[-5]!="hung-command":continue
    body=" ".join(cells[-4].lower().split())
    match=re.fullmatch(r"(?:blocker: *)?supervision-overrun \(poll_budget ([1-9][0-9]*) exceeded\)",body)
    if not match:continue
    tags=re.findall(r"(?:^|;)\s*blocked_scope\s*[:=]\s*([^;]*)",cells[-3],re.I)
    if len(tags)>1:continue
    # Older rows can use the exact chain ID as the entire evidence
    # reference. Substrings and unscoped repeated budgets never bind it.
    scope=reference_chain(tags[0].strip(),True) if tags else None
    reference=reference_chain(cells[-2])
    if reference is not None:
        if reference not in known or scope is not None and scope!=reference:continue
        scope=reference
    if scope is not None and scope not in known:continue
    entries.setdefault(match[1],set()).add(scope)
for chain,budget in chains:
    evidence=entries.get(budget,set())
    if chain in evidence:continue
    if None in evidence and sum(b==budget for _,b in chains)==1:continue
    raise SystemExit(1)
PY
    } | "${python_cmd[@]}" -B - "$state" "${#observed_chains[@]}" "${observed_chains[@]}" "${overruns[@]}"; then
      err "background poll_budget exceeded without matching hung-command Andon"
    fi
  fi
}

check_done_phase_captures() {
  local phase capture target expected_line snapshot
  { phase_parser; cat <<'PY'
root,roadmap=map(Path,sys.argv[1:3])
root=Path(os.path.abspath(root))
active_number = None
if sys.argv[3]=="full" and Path(sys.argv[6]).is_file():
    current = {}
    for cells in record_rows(Path(sys.argv[6]).read_text(encoding="utf-8").splitlines(),preamble=True):
        if len(cells)==2 and cells[0] in ("Phase", "Status"):
            if cells[0] in current:
                raise ValueError("duplicate Current phase field: "+cells[0])
            current[cells[0]] = cells[1]
    try:
        selected_number = phase_selector(phase_value(current.get("Phase","")))
    except ValueError as exc:
        raise ValueError("undeclared current phase: "+str(exc)) from exc
    if current.get("Status") == "IN_PHASE":
        if not selected_number:
            raise ValueError("active phase must identify its specification")
        active_number = selected_number
logical_root=Path(sys.argv[5]) if sys.argv[5] else root
if not logical_root.is_absolute() or ".." in logical_root.parts:
    raise ValueError("invalid retained run identity")
fallback={}
phases_dir=root/"phases"
def is_rep(p):
    if p.is_symlink():return True
    try:return bool(getattr(p.lstat(),"st_file_attributes",0)&0x400)
    except OSError:return False
if is_rep(phases_dir):raise ValueError("unsupported external read dependency: aliased phase")
# Absence does not waive a declared phase. Only a pristine, unfilled
# planning template may stand alone before dispatch.
bank_present=os.path.lexists(phases_dir)
if bank_present and not phases_dir.is_dir():
    raise ValueError("phase bank is not a directory")
required=set()
if roadmap.is_file():
    for row in phase_rows(roadmap.read_text(encoding="utf-8")):
        n=phase_number(row.values())
        if n.isdigit():
            if not bank_present and sys.argv[4]=="undispatched":
                continue
            pfile=phases_dir/("phase-"+n+".md")
            required.add(pfile)
            if is_rep(pfile):raise ValueError("unsupported external read dependency: aliased phase")
            if not pfile.is_file():raise ValueError("ROADMAP names phase "+n+" but phases/phase-"+n+".md is missing")
        if n.isdigit() and n in fallback:raise SystemExit("duplicate declared phase "+n)
        fallback[n]=family(row.get("Status","").lower())
if active_number:
    active_path = phases_dir / ("phase-"+active_number+".md")
    if is_rep(active_path):
        raise ValueError("unsupported external read dependency: aliased phase")
    if not active_path.is_file():
        raise ValueError("active phase specification is missing")
    required.add(active_path)
if sys.argv[3]!="full" or not bank_present:sys.exit(0)
captures=set()
real_root=os.path.realpath(root)
def retained_member(target):
    # Logical containment has already been checked. Rebase the spelling,
    # not just its normalized key. Never follow the original path or let a
    # parent component lead out of the held tree, even transiently.
    def parts(path):
        value = os.fspath(path)
        if os.altsep:
            value = value.replace(os.altsep, os.sep)
        drive, tail = os.path.splitdrive(value)
        if not tail.startswith(os.sep):
            raise ValueError("retained capture requires an absolute anchor")
        return os.path.normcase(drive), tail.split(os.sep)
    drive, raw = parts(target)
    expected, prefix = parts(logical_root)
    if drive != expected:
        raise ValueError("retained capture drive differs")
    cursor = 0
    for name in prefix:
        if not name:
            continue
        while cursor < len(raw) and raw[cursor] in ("", "."):
            cursor += 1
        if cursor == len(raw) or os.path.normcase(raw[cursor]) != os.path.normcase(name):
            raise ValueError("retained capture traverses outside its held root")
        cursor += 1
    suffix = raw[cursor:]
    if not suffix or suffix[-1] in ("", ".", ".."):
        raise ValueError("retained capture spelling requires a directory")
    held = root
    for component in suffix[:-1]:
        if component in ("", "."):
            continue
        if component == "..":
            if held == root:
                raise ValueError("retained capture traverses outside its held root")
            held = held.parent
        else:
            held = held / component
            if not held.is_relative_to(root) or is_rep(held) or not held.is_dir():
                raise ValueError("retained capture requires a traversable directory")
    # Keep the physical spelling through the final file and alias checks.
    return str(root) + os.sep + os.sep.join(suffix)

def walk_error(exc):
    raise ValueError("cannot enumerate phase bank: "+str(exc)) from exc
found_phases=set()
for parent_dir,dirs,files in os.walk(phases_dir,followlinks=False,onerror=walk_error):
    dirs.sort();files.sort()
    pdir=Path(parent_dir)
    for d in dirs:
        if is_rep(pdir/d):raise ValueError("unsupported external read dependency: aliased phase")
    for fn in files:
        if is_rep(pdir/fn):raise ValueError("unsupported external read dependency: aliased phase")
        name=os.path.normcase(fn)
        if name.startswith("phase-") and name.endswith(".md"):
            entry=pdir/fn
            phase_selector(name[6:-3])
            if entry in found_phases:raise ValueError("ambiguous phase identity")
            found_phases.add(entry)
if not required.issubset(found_phases):
    raise ValueError("declared phase not observed during phase walk")
for phase in sorted(found_phases):
    if is_rep(phase):raise ValueError("unsupported external read dependency: aliased phase")
    logical_phase=os.path.join(real_root,os.path.relpath(os.path.abspath(phase),root))
    if os.path.normcase(os.path.realpath(phase))!=os.path.normcase(logical_phase):
        raise ValueError("unsupported external read dependency: aliased phase")
    if not phase.is_file():raise ValueError("observed phase is not a regular file")
    if phase.lstat().st_nlink!=1:raise ValueError("unsupported external read dependency: aliased phase")
    text="\n".join(live_lines(phase.read_text(encoding="utf-8")))
    selected=phase_selector(phase.stem[6:])
    if selected and not phase_identity(text.splitlines(), selected, required=bool(active_number and phase==active_path)):
        raise ValueError("phase identity differs")
    state=family(phase_status(text)) or fallback.get(phase.stem[6:])
    if state!="done":continue
    for capture,target,literal in phase_captures(text,logical_root,captures):
        if target:
            if sys.argv[5]:
                # Only the logical membership check sees the original root.
                # Never follow the original target to acquire snapshot data.
                target=retained_member(target)
            # Logical containment is decided above. The declared spelling must
            # also resolve to that place: a link at the file, on the way to it
            # or behind a parent segment would read elsewhere.
            logical=os.path.join(os.path.realpath(root),os.path.relpath(os.path.abspath(target),root))
            if os.path.normcase(os.path.realpath(target))!=os.path.normcase(logical):
                raise ValueError("unsupported external read dependency: aliased capture")
            # A second name for the same file is an alias as well.
            if os.path.isfile(target) and os.lstat(target).st_nlink!=1:
                raise ValueError("unsupported external read dependency: aliased capture")
            for value in (phase.name,capture,target,literal):
                if "\0" in value:raise ValueError("invalid phase evidence")
                sys.stdout.buffer.write(value.encode()+b"\0")
PY
  } | "${python_cmd[@]}" -B - "$run_root" "$roadmap" "$mode" "$bank_state" "$retained_identity" "$live_state" > "$validation_snapshots/captures" ||
    { err "invalid phase evidence"; return; }
  while IFS= read -r -d '' phase && IFS= read -r -d '' capture &&
        IFS= read -r -d '' target && IFS= read -r -d '' expected_line; do
    if [ -n "$expected_line" ]; then
      snapshot="$validation_snapshots/phase-output-line"
      if [ "$nonterminal_yield" = yes ]; then
        yield_track_dependency --capture "$target" "$snapshot" || { err "yield read-set DONE capture failed: $capture"; continue; }
      else
        yield_read_identity --capture "$target" "$snapshot" >/dev/null || { err "DONE phase $(basename "$phase") declared capture unavailable: $capture"; continue; }
      fi
      if ! LC_ALL=C grep -Fqx -- "$expected_line" "$snapshot"; then
        err "DONE phase $(basename "$phase") declared capture lacks its expected output line: $capture"
      fi
      continue
    fi
    if ! yield_track_dependency --capture "$target"; then
      err "yield read-set DONE capture failed: $capture"; continue
    fi
    if [ ! -f "$target" ]; then
      err "DONE phase $(basename "$phase") declared capture is missing: $capture"
    elif ! has_non_whitespace "$target"; then
      err "DONE phase $(basename "$phase") declared capture is blank: $capture"
    fi
  done < "$validation_snapshots/captures"
}

mode=full
retained_identity=
if [ "${1:-}" = --retained-run ]; then
  [ "$#" = 3 ] && [ -n "$2" ] && [[ $3 != -* ]] || exit 2
  retained_identity="$2"
  shift 2
fi
nonterminal_yield=no
if [ "${1:-}" = "--micro" ]; then
  mode=micro
  shift
elif [ "${1:-}" = "--ledger" ]; then
  mode=ledger
  shift
elif [ "${1:-}" = "--nonterminal-yield" ]; then
  nonterminal_yield=yes
  shift
fi
run_root="${1:-}"
if [ -z "$run_root" ] || { [ "$nonterminal_yield" = yes ] && [ "$#" -ne 1 ]; }; then
  if [ "$mode" = micro ]; then
    printf 'usage: validate-run-root.sh --micro <run-root>\n' >&2
  elif [ "$mode" = ledger ]; then
    printf 'usage: validate-run-root.sh --ledger <markdown-ledger>\n' >&2
  elif [ "$nonterminal_yield" = yes ]; then
    printf 'usage: validate-run-root.sh --nonterminal-yield <run-root>\n' >&2
  else
    printf 'usage: validate-run-root.sh <run-root>\n' >&2
  fi
  exit 2
fi
[ "$mode" != ledger ] || {
  [ -f "$run_root" ] || { printf 'validate-run-root: not a file: %s\n' "$run_root" >&2; exit 2; }
  check_recurrence_decision "$run_root"
  if [ "$err_count" -gt 0 ]; then
    printf 'validate-run-root: %d error(s)\n' "$err_count" >&2
    exit 1
  fi
  printf 'validate-run-root: ok\n'
  exit 0
}
[ -d "$run_root" ] || { printf 'validate-run-root: not a directory: %s\n' "$run_root" >&2; exit 2; }

# Claim-owned canonical selection precedes every native STATE/ROADMAP guard.
# The original legacy parser remains intact; typed projection custody alone
# cannot discharge an unmapped native semantic guard.
state="$run_root/STATE.md"
roadmap="$run_root/ROADMAP.md"
canonical_record_root="$run_root"
canonical_roots=()
canonical_snapshots=()
reader="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/read-canonical-pair.py"
validation_snapshots="$(mktemp -d)" || exit 1
trap 'wait 2>/dev/null; rm -rf "$validation_snapshots"' EXIT
require_python "canonical selection"
canonical_selection() {
  local selected_root="$1" output="$2"
  PYTHONDONTWRITEBYTECODE=1 "${python_cmd[@]}" -B "$reader" --run-root "$selected_root" --output "$output" --native-guards
}
mkdir "$validation_snapshots/pair" || exit 1
canonical_selection "$run_root" "$validation_snapshots/pair"
selection_rc=$?
case "$selection_rc" in
  0)
    state="$validation_snapshots/pair/native-STATE.md"
    roadmap="$validation_snapshots/pair/native-ROADMAP.md"
    canonical_record_root="$validation_snapshots/pair/native-records"
    canonical_roots+=("$run_root")
    canonical_snapshots+=("$validation_snapshots/pair")
    ;;
  3) : ;; # Physical absence/unbound structural legacy profile; no currentness claim.
  *) err "canonical pair selection refused; root compatibility fallback is forbidden"; exit 1 ;;
esac


# Selected-record consistency for the additive yield mode. This is read evidence,
# not controller/host currentness. Legacy records otherwise have no final pair
# token, so a stable individual late read would miss earlier structural drift.
yield_read_identity() {
  { record_reader; live_record_syntax; window_source; cat <<'PYIDENTITY'
import json
state,roadmap,root=map(Path,sys.argv[1:4])
operation=sys.argv[4:]
records={}
def supervision(folder,destination,tracked):
    # Observe each required input once per pass. The yield owner authenticates
    # original paths and repeats the observation at its existing drift boundary.
    def take(path):
        if tracked:return read(path)
        if not path.is_file():raise ValueError("nonregular supervision input")
        with path.open("rb") as source:data=source.read(1_000_001)
        if len(data)>1_000_000:raise ValueError("oversized supervision input")
        return data.decode("utf-8")
    def normalized(text):
        if "\0" in text:raise ValueError("NUL in supervision input")
        return "".join(line+"\n" for line in text.removeprefix("\ufeff").splitlines())
    intent=take(folder/"launch-intent.md")
    windows=window_entries(intent.splitlines(keepends=True))
    live=normalized(intent)
    modern=re.search(r"(?m)^(poll_budget|terminal_signal|expected_duration|transport_timeout|launch_mode|report_cadence):",live)
    status=folder/"chain-status.txt"
    current=None
    if modern:
        if os.path.lexists(status):current=normalized(take(status))
        elif tracked:records[str(status.absolute())]=None
    if destination is None:return
    def publish(name,data):
        with (destination/name).open("xb") as output:output.write(data.encode("utf-8"))
    publish("launch-intent.md",live)
    if current is not None:publish("chain-status.txt",current)
    flags=set()
    if modern:flags.add("modern")
    if current is not None:flags.add("status")
    for item in windows:
        flags.add(item["state"])
        if item["state"]=="closed" and not re.fullmatch("[a-f0-9]{40}",item.get("closed_at","")):
            flags.add("invalid")
    publish("result"," ".join(["complete",*sorted(flags)])+"\n")
class Unsupported(ValueError): pass
def read(path,textual=True,snapshot=None):
    data,identity=read_member(path,textual,snapshot)
    records[str(path.absolute())]=identity
    return data.decode("utf-8") if textual else ""
def optional(path):
    if not os.path.lexists(path):
        records[str(path.absolute())]=None
        return ''
    return read(path)
def presence(path):
    if not os.path.lexists(path): records[str(path.absolute())]=None; return
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:
        raise ValueError('unsafe yield read-set presence dependency')
    records[str(path.absolute())]=['present-file',info.st_dev,info.st_ino]
def background_directory(path):
    for node in (path,*path.parents):
        info=node.lstat()
        if not stat.S_ISDIR(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:
            raise ValueError('unsafe yield read-set background directory')
    return path.lstat()
def background_namespace(path):
    key='background-chains:'+str(path.absolute())
    if not os.path.lexists(path):records[key]=None;return
    info=background_directory(path);chains=[]
    for child in sorted(path.iterdir()):
        entry=child.lstat()
        if stat.S_ISLNK(entry.st_mode) or getattr(entry,'st_file_attributes',0)&0x400:
            raise ValueError('aliased yield read-set background chain')
        if stat.S_ISDIR(entry.st_mode):
            if child.name.startswith('.') and not os.path.lexists(child/'launch-intent.md'):continue
            chains.append([str(child),entry.st_dev,entry.st_ino])
    records[key]=[[info.st_dev,info.st_ino],chains]
def background_scan(path,snapshot=None):
    info=background_directory(path);children=sorted(path.iterdir())
    records['background-members:'+str(path.absolute())]=[
        [info.st_dev,info.st_ino,info.st_mtime_ns,info.st_ctime_ns],[p.name for p in children]]
    for child in children:
        entry=child.lstat();target=snapshot/child.name if snapshot is not None else None
        if stat.S_ISDIR(entry.st_mode):background_scan(child,target)
        else:read(child,textual=False,snapshot=target)
def members(directory,pattern,recursive=False):
    if not os.path.lexists(directory):
        records['members:'+str(directory)+':'+pattern]=None
        return []
    if not stat.S_ISDIR(directory.lstat().st_mode) or directory.is_symlink():
        raise ValueError('unsafe yield read-set directory')
    if recursive:
        selected=sorted(p for p in directory.rglob(pattern) if p.is_file() and not p.is_symlink())
    else:
        selected=sorted(p for p in directory.glob(pattern) if p.is_file() or p.is_symlink())
    records['members:'+str(directory)+':'+pattern]=[str(p) for p in selected]
    return selected
def successor_review(path,snapshot=None,*,capture=False):
    # This read map is qualified only for the exact repository checker below.
    # Its semantic parser remains the sole owner of row/schema acceptance.
    references=set();expected={}
    if snapshot is not None and capture:snapshot.mkdir(parents=True,exist_ok=True)
    direct=members(path,'*.md')
    for source in direct:
        text=read(source,snapshot=snapshot/source.name if snapshot is not None and capture else None)
        expected[source.name]=records[str(source.absolute())][1]
        for line in live_lines(text):
            if line.startswith('successor-review:'):
                file_fields={'predecessor_packet_scope_file','packet_scope_file'}
                finding_fields={'provisional_findings_carried'}
            elif line.startswith('lane-status:'):
                file_fields=set();finding_fields={'provisional_findings'}
            else:continue
            for part in line.split('|')[1:]:
                key,separator,value=part.partition(':');key=key.strip();value=value.strip()
                if not separator:continue
                if key in file_fields:references.add(value)
                elif key in finding_fields and value!='none':
                    references.update(ref.strip().split('#',1)[0] for ref in value.split(','))
    for raw in sorted(references):
        pure=PurePosixPath(raw)
        if pure.is_absolute() or '..' in pure.parts or '.' in pure.parts or ':' in raw or '\\' in raw:
            raise ValueError('unsafe yield read-set successor reference')
        relative=Path(*pure.parts)
        source=path/relative
        read(source,textual=False,snapshot=snapshot/relative if snapshot is not None and capture else None)
        expected[relative.as_posix()]=records[str(source.absolute())][1]
    if snapshot is not None:
        # Expected members and bytes come from the original safe reads, never
        # from parsing the private copy. A copied row cannot hide a dependency.
        if [p.name for p in members(snapshot,'*.md')]!=[p.name for p in direct]:
            raise ValueError('successor snapshot direct membership differs from source capture')
        info=snapshot.lstat()
        records['successor-snapshot:'+str(snapshot.absolute())]=[info.st_dev,info.st_ino]
        for relative,digest in sorted(expected.items()):
            copied=snapshot/relative
            read(copied,textual=False)
            if records[str(copied.absolute())][1]!=digest:
                raise ValueError('successor snapshot bytes differ from source capture')
try:
    if operation:
        kind,raw,*destination=operation;path=Path(raw)
        if len(destination)>1:raise ValueError('invalid yield snapshot destination')
        snapshot=Path(destination[0]) if destination else None
        if kind=='--successor-owner':
            try:read(path,snapshot=snapshot)
            except (OSError,ValueError) as exc:
                raise Unsupported('repository successor review owner unavailable: '+str(exc))
            if records[str(path.absolute())][1]!='a24b4c83640f8a52c931bc5463841852f8897b8d6f35073e2afae4f11fd15a4c':
                raise Unsupported('repository successor review owner bytes are not qualified')
        elif kind in {'--successor-review','--successor-review-current'}:
            if snapshot is None:raise ValueError('successor snapshot destination is required')
            successor_review(path,snapshot,capture=kind=='--successor-review')
        elif kind=='--capture':read(path,textual=False,snapshot=snapshot)
        elif kind in ('--ordinary','--ordinary-direct'):supervision(path,snapshot,kind=='--ordinary')
        elif kind=='--background-status':
            if os.path.lexists(path):read(path,textual=False,snapshot=snapshot)
            else:records[str(path.absolute())]=None
        elif kind=='--background-presence':
            background_directory(path.parent);presence(path)
            if os.path.lexists(path):
                if path.lstat().st_nlink!=1:raise ValueError('aliased yield read-set completion presence')
                if snapshot is not None:snapshot.touch()
        elif kind=='--background-scan':background_scan(path,snapshot)
        elif kind=='--optional':optional(path)
        elif kind=='--presence':presence(path)
        elif kind=='--respec':
            # Select the same normalized fields and path as the respec owner.
            lines=read(path).splitlines()
            def field(name):
                prefix=name+':'
                values=[line[len(prefix):].strip() for line in lines if line.startswith(prefix)]
                if len(values)!=1 or not values[0]:raise ValueError('ambiguous respec dependency field: '+name)
                return values[0]
            if field('Replacement')=='yes':
                replacement=Path(field('Replacement path'))
                if not replacement.is_absolute():replacement=path.parent/replacement
                read(replacement,textual=False)
        else:raise ValueError('unknown yield read-set operation')
    else:
        text=read(state);read(roadmap)
        for name in ('PROTOCOL.md','THINKING.md','sidecars.md','tools.md','context.md'):
            read(root/name)
        optional(root/'.claimed');optional(root/'.controller')
        # The structural owner scans every phase and every direct Markdown
        # record, but not arbitrary nested evidence or still-producing logs.
        for path in members(root/'phases','phase-*.md',recursive=True):read(path)
        record_root=state.parent/'native-records' if state.name=='native-STATE.md' else root
        for path in members(record_root,'*.md'):
            read(path)
        # Match the late Current phase parser, including backtick normalization.
        lines=list(live_lines(text))
        for line in lines:
            match=cold_row.fullmatch(line)
            if match:
                rel=PurePosixPath(match[2])
                if rel.is_absolute() or ".." in rel.parts:raise ValueError("unsafe cold-review attestation")
                path=record_root/rel
                if str(path.absolute()) not in records:read(path,textual=False)
        for cells in record_rows(lines):
            if len(cells)==2 and cells[0]=='Phase':
                selected=phase_selector(phase_value(cells[1]))
                if selected:
                    read(root/'phases'/('phase-'+selected+'.md'))
        if (root/'.claimed').is_file():
            siblings=sorted(str(p) for p in root.parent.iterdir()
                            if not p.name.startswith('.') and p.is_dir() and p!=root)
            records['sibling-members:'+str(root.parent)]=siblings
        background_namespace(root/'background')
    sys.stdout.write(json.dumps(records,sort_keys=True,separators=(',',':'))+'\n')
except Unsupported as exc:
    sys.stderr.write('validate-run-root: OUT_OF_PROFILE: unsupported yield read-set dependency: '+str(exc)+'; no yield disposition\n')
    raise SystemExit(3)
except (OSError,ValueError) as exc:
    sys.stderr.write('validate-run-root: yield read-set unavailable: '+str(exc)+'\n')
    raise SystemExit(1)
PYIDENTITY
  } | "${python_cmd[@]}" -B - "$state" "$roadmap" "$run_root" "$@"
}
yield_initial_identity=""
yield_dependency_modes=(); yield_dependency_paths=(); yield_dependency_identities=(); yield_dependency_snapshots=()
yield_track_dependency() {
  [ "$nonterminal_yield" = yes ] || return 0
  local identity mode="$1" snapshot=""
  identity="$(yield_read_identity "$@")" || return $?
  if [ "$mode" = --successor-review ]; then
    mode=--successor-review-current; snapshot="$3"
  fi
  yield_dependency_modes+=("$mode"); yield_dependency_paths+=("$2")
  yield_dependency_identities+=("$identity"); yield_dependency_snapshots+=("$snapshot")
}
if [ "$nonterminal_yield" = yes ]; then
  yield_initial_identity="$(yield_read_identity)"
  capture_rc=$?
  if [ "$capture_rc" -ne 0 ]; then
    [ "$capture_rc" -ne 3 ] || exit 3
    err "yield read-set capture failed"; exit 1
  fi
fi

claim="$run_root/.claimed"
claim_mode=""
# Read up to four siblings at once: custody, canonical selection, then STATE.
# Receive results in sibling order to preserve serial refusal precedence.
sibling_paths=(); sibling_pids=()
sibling_start() {
  local n=${#sibling_paths[@]}; local work="$validation_snapshots/sibling.$n"
  sibling_paths+=("$1")
  [ "$n" -lt 4 ] || wait "${sibling_pids[$((n-4))]}" 2>/dev/null
  ( sibling_capture() { # stage, operation, path
      local identity
      [ "$nonterminal_yield" = yes ] || return 0
      identity="$(yield_read_identity "$2" "$3")" || { printf '%s %s\n' "$1" "${rc-}" >"$work.result"; exit; }
      printf '%s' "$identity" >"$work.$1"
    }
    sibling_capture claim --optional "$1/.claimed"
    sibling_capture controller --optional "$1/.controller"
    mkdir "$work" || { echo snapshot >"$work.result"; exit; }
    canonical_selection "$1" "$work"; rc=$?
    case "$rc" in
      0) sibling_capture state --capture "$work/native-STATE.md" ;;
      3) sibling_capture state --capture "$1/STATE.md" ;;
    esac
    printf 'done %s\n' "$rc" >"$work.result" ) >"$work.out" 2>"$work.err" &
  sibling_pids[$n]=$!
}
sibling_track() { # mode, path, captured identity: recorded as yield_track_dependency records it
  [ "$nonterminal_yield" = yes ] || return 0
  local identity=""
  IFS= read -r -d '' identity <"$3"
  yield_dependency_modes+=("$1"); yield_dependency_paths+=("$2")
  yield_dependency_identities+=("$identity"); yield_dependency_snapshots+=("")
}
if [ -f "$claim" ]; then
  for sibling in "$(dirname "$run_root")"/*; do
    [ -d "$sibling" ] || continue
    [ "$sibling" = "$run_root" ] || sibling_start "$sibling"
  done
fi
if [ "$mode" = micro ] && [ ! -f "$claim" ]; then
  err "micro root is missing .claimed metadata"
fi
if [ -f "$claim" ]; then
  claim_mode="$(awk -F= '$1 == "mode" { print substr($0, index($0, "=") + 1); exit }' < "$claim")"
  case "$claim_mode" in
    full|micro) : ;;
    *) err ".claimed has invalid mode '$claim_mode' (expected full or micro)" ;;
  esac
  if [ "$claim_mode" = micro ] && [ "$mode" != micro ]; then
    err ".claimed records mode=micro; validate this declared narrowing with --micro"
  elif [ "$claim_mode" = full ] && [ "$mode" = micro ]; then
    err ".claimed records mode=full; --micro cannot narrow a full claim"
  fi

  claimed_templates="$(awk -F= '$1 == "templates" { print substr($0, index($0, "=") + 1); exit }' < "$claim")"
  for f in $claimed_templates; do
    yield_track_dependency --presence "$run_root/$f" || err "yield read-set claimed-artifact capture failed"
    [ -f "$run_root/$f" ] || err "claimed $f is missing — sentinel/artifact drift"
  done
fi

live_state="$validation_snapshots/live"
if [ -f "$state" ]; then
    { live_record_syntax; cat <<'PY'
lines=list(live_lines(Path(sys.argv[1]).read_text(encoding="utf-8")))
# Normalize only the two operands of the phase applicability test.
# The structural owner still checks exact status, table shape, class,
# occurrence and resolution. Other consumers retain the original lines.
readiness=[line for _,_,line in phase_records(lines)]
import os
Path(os.environ["READINESS_SNAPSHOT"]).write_bytes("\n".join(readiness).encode())
sys.stdout.buffer.write("\n".join(lines).encode())
PY
    } | READINESS_SNAPSHOT="$validation_snapshots/readiness" "${python_cmd[@]}" -B - "$state" > "$live_state" || exit 1
fi
root_done=no
state_flags=""
if [ -f "$state" ]; then
  # Use one selected Andon table for both structural checks and readiness.
  legacy=0
  if [ "$selection_rc" -eq 3 ] && [ ! -e "$claim" ] && [ ! -L "$claim" ]; then legacy=1; fi
  if ! readiness_error="$(
    LC_ALL=C awk -F'|' -v legacy="$legacy" -v mode="$mode" '
    function trim(value) {
      sub(/^[[:space:]]+/, "", value)
      sub(/[[:space:]]+$/, "", value)
      return value
    }
    /^##[ \t]/ {
      section = tolower(trim(substr($0, 4)))
      if (section == "current phase") sections++
      if (section == "andon log") andon_sections++
      next
    }
    trim($1) != "" || NF < 2 { next }
    {
      field=$2
      gsub(/^[[:space:]\x60]+|[[:space:]\x60]+$/, "", field)
      if (section=="runtime artifacts" || section=="") {
        value=$3
        gsub(/^[[:space:]\x60]+|[[:space:]\x60]+$/, "", value)
        if (tolower(value)=="complete" && field~/^<run-root>\/[A-Za-z]+\.md$/) artifacts=artifacts " " field
      }
    }
    section == "current phase" || (legacy && section == "") {
      table = section == "" ? "legacy" : "current"
      if (field == "Phase" || field == "Status") {
        seen[table,field]++
        if (NF != 4 || trim($4) != "") malformed[table] = 1
        fields[table,field] = trim($3)
      }
    }
    section == "andon log" && trim($2) == "#" {
      andon_headers++
      heading = ""
      for (column = 3; column < NF; column++) {
        label = tolower(trim($column))
        if (index(heading "|", "|" label "|")) duplicate_andon_header = label
        heading = heading "|" label
      }
      standard = "|phase|class|abnormality|countermeasure|rerun evidence|outcome"
      with_occurrence = heading == "|occ" standard
      if (trim($NF) != "" || (!with_occurrence && heading != standard)) bad_table = 1
      next
    }
    section == "andon log" {
      row_id = trim($2)
      if (mode == "full") {
        separator = NF > 3 && trim($NF) == ""
        for (column = 2; separator && column < NF; column++)
          separator = trim($column) ~ /^:?-+:?$/
        if (separator) next
        if (row_id !~ /^[1-9][0-9]*$/ || row_ids["row:" row_id]++) {
          ambiguous_row = 1
          next
        }
      }
      if (row_id !~ /^[0-9]+$/) next
      if (andon_headers != 1) bad_table = 1
      if (NF != (with_occurrence ? 10 : 9) || trim($NF) != "") malformed_andon=1
      phase = trim($(with_occurrence ? 4 : 3))
      occurrence = trim($3)
      class = trim($5)
      if (with_occurrence && occurrence == "") missing_occ = missing_occ " " row_id
      if (with_occurrence && class != "" && class !~ /^[A-Za-z-]+$/) bad_class = bad_class " " row_id
      key = with_occurrence ? "occ" SUBSEP occurrence SUBSEP phase SUBSEP class : "legacy" SUBSEP row_id
      occurrence_phase[key] = phase
      unresolved[key] = trim($(with_occurrence ? 9 : 8)) != "resolved"
    }
    END {
      if (andon_sections == 1 && andon_headers == 1 && duplicate_andon_header != "") {
        print "duplicate record table header: " duplicate_andon_header
        exit
      }
      if (andon_sections != 1 || andon_headers != 1 || bad_table) {
        print "STATE.md requires one Andon log section with one supported table"
        exit
      }
      if (ambiguous_row) {
        print "STATE.md ambiguous Andon row identity"
        exit
      }
      if (missing_occ != "") print "STATE.md Andon log rows missing an Occ occurrence id:" missing_occ
      if (bad_class != "") print "STATE.md Andon log rows with a non-single-token Class:" bad_class
      if (malformed_andon) {
        print "malformed Andon record row: expected exact durable log row"
        exit
      }
      if (mode != "full" || missing_occ != "" || bad_class != "") exit
      status = fields["current","Status"]
      ready_phase = fields["current","Phase"]
      # Allow structural inspection of the unclaimed legacy state.
      if (legacy && !sections && seen["legacy","Status"] == 1 && seen["legacy","Phase"] <= 1 &&
          !malformed["legacy"] && fields["legacy","Status"] != "READY_TO_DISPATCH")
        status = fields["legacy","Status"]
      else if (sections != 1 || seen["current","Phase"] != 1 || seen["current","Status"] != 1 || malformed["current"]) {
        print "STATE.md requires one Current phase record with unique Phase and Status fields"
        exit
      }
      if (status !~ /^(open|READY_TO_DISPATCH|IN_PHASE|PAUSED|BLOCKED|INTERRUPTED|DONE)$/)
        print "STATE.md Status is not a contract token: " status
      else if (status=="DONE") print "DONE" artifacts
      else if (status=="open" && sections==1 && ready_phase=="") print "UNDISPATCHED"
      else if (status == "READY_TO_DISPATCH")
        for (key in unresolved) {
          phase = occurrence_phase[key]
          if (!unresolved[key]) continue
          if (ready_phase ~ /^[1-9][0-9]*$/ && phase ~ /^[1-9][0-9]*$/ && ("p" phase) != ("p" ready_phase)) continue
          print "current Andon occurrence prevents dispatch from READY_TO_DISPATCH"
          break
        }
    }
  ' < "$validation_snapshots/readiness")"; then
    err "could not read STATE.md Current phase and Andon records"
  elif [ "$readiness_error" = UNDISPATCHED ]; then
    state_flags=UNDISPATCHED
  elif [[ $readiness_error == DONE* ]]; then
    root_done=yes
    state_flags="$readiness_error"
  elif [ -n "$readiness_error" ]; then
    err "$readiness_error"
  fi
fi
if [ "$mode" = micro ]; then
  [ -f "$state" ] || err "missing required artifact: STATE.md"
else
  template_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../templates" && pwd)"
  for f in STATE.md PROTOCOL.md; do
    artifact_path="$run_root/$f"; [ "$f" != STATE.md ] || artifact_path="$state"
    if [ ! -f "$artifact_path" ]; then err "missing required artifact: $f"
    elif ! has_non_whitespace "$artifact_path"; then err "required artifact is blank: $f"; fi
  done
  for f in ROADMAP.md THINKING.md sidecars.md tools.md context.md; do
    artifact_path="$run_root/$f"; [ "$f" != ROADMAP.md ] || artifact_path="$roadmap"
    if [ ! -f "$artifact_path" ]; then err "missing planning artifact: $f (required for dispatched phase runs)"
    elif ! has_non_whitespace "$artifact_path"; then err "planning artifact is blank: $f"; fi
    if [ "$root_done" = yes ] && [[ $state_flags == *"<run-root>/$f"* ]] &&
       [ -f "$artifact_path" ] &&
       cmp -s "$artifact_path" "$template_dir/$f"; then
      err "planning artifact remains an unfilled template at DONE: $f"
    fi
  done
fi

bank_state=required
if [ "$mode" = full ] && [ "$state_flags" = UNDISPATCHED ] && [ ! -e "$run_root/phases" ] &&
   cmp -s "$roadmap" "$template_dir/ROADMAP.md"; then
  bank_state=undispatched
fi
if [ "$mode" = full ] || [ -d "$run_root/phases" ] || [ -L "$run_root/phases" ] || [ -e "$run_root/phases" ] || [ -n "${WINDIR:-}" ]; then
  check_done_phase_captures
fi

if [ -f "$state" ]; then
  check_recurrence_decision "$live_state"

  if [ "$mode" = micro ]; then
    terminal_line="$(awk 'NF { last=$0 } END { print last }' < "$live_state")"
    case "$terminal_line" in
      AUDIT_COMPLETE|AUDIT_HANDOFF|ANDON_HANDOFF) : ;;
      IMPLEMENTAUDIT_RUN_COMPLETE)
        grep -qx 'AUDIT_COMPLETE' "$live_state" || err "STATE.md ends with IMPLEMENTAUDIT_RUN_COMPLETE but has no preceding AUDIT_COMPLETE"
        ;;
      *) err "micro STATE.md final nonblank line is not a terminal marker (AUDIT_COMPLETE / IMPLEMENTAUDIT_RUN_COMPLETE / AUDIT_HANDOFF / ANDON_HANDOFF)" ;;
    esac

    # A link is an entry of the root as much as a file is.
    if find "$run_root/phases" \( -type f -o -type l \) -name 'phase-*.md' -print -quit 2>/dev/null | grep -q .; then
      err "micro root contains phase specs; phased dispatch requires a full run root"
    fi
    if [ -f "$roadmap" ]; then
      { live_record_syntax; cat <<'PY'
for line in live_lines(Path(sys.argv[1]).read_text(encoding="utf-8")):
    print(line)
PY
      } | "${python_cmd[@]}" -B - "$roadmap" > "$validation_snapshots/micro-roadmap" || exit 1
      if grep -Eq '^[[:space:]]*\|[[:space:]]*[0-9]+[[:space:]]*\|' "$validation_snapshots/micro-roadmap"; then
        err "micro root contains a ROADMAP phase table; phased dispatch requires a full run root"
      fi
    fi
    if grep -Eq '^[[:space:]]*(Stage 6\.i|Stage 6\.2|Independent cold-review disposition|Review disposition):' "$live_state"; then
      err "micro root contains a Stage 6.i (legacy 6.2) disposition; executor-facing review requires a full run root"
    fi
    extra_micro_files="$(cd "$run_root" && find . \( -type f -o -type l \) \
      ! -path './.claimed' ! -path './STATE.md' ! -path './deferrals.jsonl' \
      -print 2>/dev/null || true)"
    if [ -n "$extra_micro_files" ]; then
      err "micro root contains undeclared extra payload: $(printf '%s' "$extra_micro_files" | tr '\n' ' ')"
    fi
    if grep -Eqi '(second-order|higher-order) retrospective.*(reduced|waived|fewer) obligations' "$live_state"; then
      err "retrospective meta-tier cannot reduce governed-run obligations"
    fi
  fi
fi


if [ -f "$claim" ]; then
  run_base="$(dirname "$run_root")"
  for sibling in "$run_base"/*; do
    [ -d "$sibling" ] || continue
    [ "$sibling" = "$run_root" ] && continue
    sibling_state="$sibling/STATE.md"
    sibling_slot=""
    for i in "${!sibling_paths[@]}"; do [ "${sibling_paths[$i]}" != "$sibling" ] || sibling_slot="$i"; done
    # A sibling that appeared after the early start is read here, as before.
    [ -n "$sibling_slot" ] || { sibling_slot=${#sibling_paths[@]}; sibling_start "$sibling"; }
    sibling_snapshot="$validation_snapshots/sibling.$sibling_slot"
    wait "${sibling_pids[$sibling_slot]}" 2>/dev/null
    [ ! -s "$sibling_snapshot.out" ] || cat "$sibling_snapshot.out"
    [ ! -s "$sibling_snapshot.err" ] || cat "$sibling_snapshot.err" >&2
    read -r sibling_result sibling_rc 2>/dev/null <"$sibling_snapshot.result" || sibling_result=snapshot
    [ "$sibling_result" != claim ] || { err "yield read-set sibling claim capture failed"; continue; }
    sibling_track --optional "$sibling/.claimed" "$sibling_snapshot.claim"
    [ "$sibling_result" != controller ] || { err "yield read-set sibling controller capture failed"; continue; }
    sibling_track --optional "$sibling/.controller" "$sibling_snapshot.controller"
    [ "$sibling_result" != snapshot ] || exit 1
    case "$sibling_rc" in
      0) sibling_state="$sibling_snapshot/native-STATE.md"
         canonical_roots+=("$sibling")
         canonical_snapshots+=("$sibling_snapshot") ;;
      3) : ;;
      *) err "sibling canonical selection refused: $(basename "$sibling")"; continue ;;
    esac
    [ "$sibling_result" != state ] || { err "yield read-set sibling STATE capture failed"; continue; }
    sibling_track --capture "$sibling_state" "$sibling_snapshot.state"
    if [ ! -f "$sibling_state" ] || ! live_record "$sibling_state" | LC_ALL=C awk '
      { if (/^((AUDIT_|IMPLEMENTAUDIT_RUN_)?COMPLETE|(AUDIT_|ANDON_)?HANDOFF|(SUPERSEDED_BY|PARALLEL):[[:space:]]+[^[:space:]].*)$/) found=1 }
      END {if(!found)exit 1}
    '; then
      err "newly claimed root has undispositioned sibling: $(basename "$sibling")"
    fi
  done
fi

# #87 execution identity is prospective. Legacy roots without a row remain
# valid. New rows use the sibling-harness vocabulary exactly once; a requested
# versus actual mismatch is transport, never an independent/bound executor.
# #86 receives the same canonical identity rows for cold attestations.
if [ -f "$state" ]; then
  {
    if ! cold_error="$({ live_record_syntax; cat <<'PY'
import subprocess
repository_run,state,root=map(Path,sys.argv[1:])
root=root.resolve()
lines=list(live_lines(state.read_text(encoding="utf-8")))
if not any(re.match(r"(?i)^\s*(model-identity|cold-review)\s*:",line) for line in lines):
    raise SystemExit(0)

def die(message):
    print(message)
    raise SystemExit(1)


identity_re = re.compile(
    r"model-identity: requested_model: ([^|\s][^|]*) \| actual_model: ([^|\s][^|]*) \| "
    r"evidence: (self-report|host-event:[^|\s][^|]*) \| claims: (bound|IDENTITY_UNBOUND)")
transport = [(row[-2],row[-4]) for row in andon_entries(lines)
             if len(row) in (7,8) and row[-5]=="transport-infrastructure"]
def matching(rows, label):
    return [line for line in rows if re.match(r'^\s*'+label+r'\s*:',line,re.I)]

identities = []
for line in matching(lines,"model-identity"):
    parsed = identity_re.fullmatch(line)
    if not parsed:
        die("STATE.md model-identity row must use exact requested_model / actual_model / evidence / claims grammar")
    requested, actual, evidence, claims = (v.strip() for v in parsed.groups())
    if requested == actual:
        if claims != "bound":
            die("STATE.md equal requested_model/actual_model must keep claims bound")
    else:
        if claims != "IDENTITY_UNBOUND":
            die("STATE.md model substitution must mark claims IDENTITY_UNBOUND")
        if not transport:
            die("STATE.md model substitution requires a transport-infrastructure Andon row")
        incident = f"model substitution: {requested} -> {actual}"
        if not any(token == evidence and (token != "self-report" or why == incident)
                   for token, why in transport):
            die("STATE.md model substitution evidence must bind the transport-infrastructure Andon evidence cell")
    identities.append((requested, actual, claims))

exact = matching(lines, "cold-review")
if any(not line.startswith("cold-review:") for line in exact):
    die("STATE.md cold-review rows must use exact lowercase column-zero grammar")

keys = (
    "reviewer_identity", "requested_model", "actual_model",
    "authoring_context_reuse", "other_reviewer_output_seen",
    "base_sha", "head_sha",
)

for line in exact:
    match = cold_row.fullmatch(line)
    if not match:
        die("STATE.md cold-review row must use exact disposition and attestation grammar")
    disposition, rel, declared_base, declared_head = match.groups()
    pure = PurePosixPath(rel)
    if pure.is_absolute() or ".." in pure.parts or "." in pure.parts or ":" in rel or "\\" in rel:
        die("cold-review attestation path must be safe and run-root-relative")
    artifact_path = root / pure
    artifact = artifact_path.resolve()
    if not artifact.is_relative_to(root):
        die("cold-review attestation escapes the run root")
    if not artifact_path.is_file() or artifact_path.is_symlink():
        die("cold-review attestation must resolve to a regular non-symlink file")
    report = list(live_lines(artifact.read_text(encoding="utf-8")))
    if report.count("Reviewer attestation:") != 1:
        die("cold-review artifact requires exactly one Reviewer attestation header")
    start = report.index("Reviewer attestation:")+1
    values = {}
    for index, key in enumerate(keys,start):
        found = matching(report, r"-\s*"+key)
        if len(found)!=1 or not found[0].startswith("- "+key+":"):
            die(f"cold-review attestation requires exactly one exact {key} field")
        if index>=len(report) or report[index]!=found[0]:
            die("cold-review attestation fields must form one exact ordered header block")
        values[key] = found[0].partition(":")[2].strip()
        if not values[key]:
            die(f"cold-review attestation {key} is empty")
    for key in ("authoring_context_reuse", "other_reviewer_output_seen"):
        if values[key] not in {"yes", "no"}:
            die(f"cold-review {key} must be yes or no")
    if values["authoring_context_reuse"] == "yes":
        die("authoring-context reuse labels self-critique and cannot discharge cold review")
    # The exact STATE row already requires full lowercase commit IDs.
    if values["base_sha"] != declared_base or values["head_sha"] != declared_head:
        die("cold-review attestation base/head must match the STATE review identity")

    if matching(report,"Report state") != ["Report state: FINAL"]:
        die("cold-review artifact requires exactly one Report state: FINAL")

    matches = [claims for requested,actual,claims in identities
               if requested==values["requested_model"] and actual==values["actual_model"]]
    if len(matches)!=1:
        die("cold-review attestation model pair must match one canonical STATE model-identity row")
    if disposition=="PASS" and matches[0]!="bound":
        die("cold-review PASS requires bound requested_model and actual_model identity")

    allowed = {"PASS", "GAP-REVISE", "BLOCKED", "OWNER DECISION"}
    nonempty = [item for item in report if item.strip()]
    terminal = [item for item in report if item in allowed]
    if len(terminal) != 1 or not nonempty or nonempty[-1] != disposition:
        die("cold-review artifact requires one exact final disposition matching STATE")
    for item in report:
        match = re.match(r"^\s*(Verdict|Disposition|cold-review-disposition)\s*:", item, re.I)
        if match:
            if not item.startswith(("Verdict:", "Disposition:", "cold-review-disposition:")):
                die(f"cold-review artifact {match[1]} rows require exact grammar")
            if item.partition(":")[2].strip()!=disposition:
                die("cold-review artifact contains a contradictory disposition")

    def git(*args):
        return subprocess.run(["git","-C",str(repository_run),*args],capture_output=True,text=True)
    if git("rev-parse","--show-toplevel").returncode:
        die("cold-review identity requires a containing Git repository")
    for key, sha in (("base_sha", declared_base), ("head_sha", declared_head)):
        resolved = git("cat-file", "-t", sha)
        if resolved.returncode != 0 or resolved.stdout.strip() != "commit":
            die(f"cold-review {key} does not resolve to a commit")
    if declared_base == declared_head:
        die("cold-review base_sha must strictly precede head_sha")
    ancestry = git("merge-base", "--is-ancestor", declared_base, declared_head)
    if ancestry.returncode != 0:
        die("cold-review base_sha must be an ancestor of head_sha")
PY
    } | "${python_cmd[@]}" - "$run_root" "$state" "$canonical_record_root")"; then
      [ -n "$cold_error" ] || cold_error="cold-review attestation validation failed"
      err "$cold_error"
    fi
  }
fi

# The repository-side #86 successor/non-verdict parser is mandatory whenever a
# live record root carries those prospective rows. Direct Markdown files are
# the record surface; nested installs, frozen repositories, and fixture corpora
# retain their own custody and must not activate the current root's parser.
# Installed consumers without the repo checker still fail closed for an actual
# direct live row instead of silently treating the contract as optional.
review_required="$(
  { phase_parser; cat <<'PY'
required=any(live_review(p.read_text(encoding="utf-8"))
             for p in Path(sys.argv[1]).glob("*.md") if p.is_file() and not p.is_symlink())
sys.stdout.write("1" if required else "0")
PY
  } | "${python_cmd[@]}" -B - "$canonical_record_root"
)" || err "cannot receive direct review records"
if [ "$review_required" = 1 ]; then
  validator_repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." 2>/dev/null && pwd || true)"
  live_cold_checker="$validator_repo_root/scripts/check-cold-review-contract.sh" # source repo checker; absent from installed skill by design
  if [ -z "$validator_repo_root" ] || [ ! -f "$live_cold_checker" ] || [ -L "$live_cold_checker" ]; then
    if [ "$nonterminal_yield" = yes ]; then
      printf 'validate-run-root: OUT_OF_PROFILE: repository successor review owner unavailable; no yield disposition\n' >&2
      exit 3
    fi
    err "live successor/non-verdict rows require the repository cold-review checker"
  else
    review_snapshot="$validation_snapshots/review"
    qualified="$review_snapshot/check-cold-review-contract.sh"
    cold_records="$canonical_record_root"
    verify_review_owner() {
      mkdir "$review_snapshot" || return 1
      if [ "$nonterminal_yield" != yes ]; then
        yield_read_identity --successor-owner "$live_cold_checker" "$qualified" >/dev/null
        return $?
      fi
      cold_records="$review_snapshot/records"
      yield_track_dependency --successor-owner "$live_cold_checker" "$qualified" &&
        yield_track_dependency --successor-owner "$qualified" &&
        yield_track_dependency --successor-review "$canonical_record_root" "$cold_records"
    }
    if verify_review_owner; then
      bash "$qualified" --repo-root "$validator_repo_root" --run-root "$cold_records" >/dev/null ||
        err "live successor/non-verdict contract failed"
    else
      capture_rc=$?
      if [ "$nonterminal_yield" = yes ] && [ "$capture_rc" = 3 ]; then exit 3; fi
      err "successor review capture failed"
    fi
  fi
fi

# Check the selected epoch, instructions, residuals and anchor lengths in one
# structural observation. Claim still owns progress intent and receipt.
if [ -f "$state" ]; then
  awk -F'|' -v native="$selection_rc" '
    BEGIN {id_count=0}
    function trim(v) {gsub(/^[ \t]+|[ \t]+$/, "", v);return v}
    function bad(msg,id) {print "validate-run-root: STATE.md " msg ": " id > "/dev/stderr";failed=1}
    {
      line=$0
      while (match(line,/@[0-9a-f]{7,}/)) {
        if (RLENGTH!=41) bad("evidence anchor(s) not full 40-hex SHAs",substr(line,RSTART,RLENGTH))
        line=substr(line,RSTART+RLENGTH)
      }
    }
    /^Current epoch: / {epoch=substr($0,16);epochs++}
    /^##[ \t]/ {
      active=tolower($0)~/^##[ \t]+context epochs and instruction applicability/
      residual=tolower($0)~/^##[ \t]+occurrence resolution and residuals/
      if (active) required=1
      if (residual) check_resolution=1
      next
    }
    residual && /^Occurrence resolution:/ {
      if (++resolutions>1 || $0!~/^Occurrence resolution:[ \t]*(not-applicable|unresolved|partially-resolved|resolved)$/)
        bad("invalid Occurrence resolution",$0)
    }
    residual && /^[ \t]*\|/ {
      r=trim($2); d=trim($4)
      if (r=="Residual" || r~/^-*$/) next
      if (d!~/^(unresolved|deferred|transferred|owner-assigned|risk-accepted|validated-resolved|SUPERSEDED_BY_CONCURRENT_MUTATION)$/)
        bad("residual row(s) with invalid disposition",r)
      if (d~/^(transferred|risk-accepted)$/ && trim($5)~/^-*$/)
        bad("residual row(s) with transferred/risk-accepted but no owner/policy ref",r)
    }
    active && /^[ \t]*\|/ {
      id=trim($2)
      if (id~/^[eGg]/) {
        if (id!~/^(e[1-9][0-9]*|G[0-9A-F]{4})$/ || id=="G0000") bad("malformed durable generation identities",id)
        else {owner[id_count]=trim($3);note[id_count]=trim($7);ids[id_count++]=id}
      }
      if (id~/^i[0-9]+$/) {
        k=trim($4);s=trim($8)
        if (k!~/^(one-shot-action|standing-constraint|standing-authorization|persistent-objective|query-or-information-request)$/ ||
            s!~/^(active|satisfied|superseded|revoked|expired|ambiguous)$/) bad("instruction row(s) with invalid kind/status token",id)
        if (s~/^(satisfied|superseded|revoked|expired)$/ && trim($9)~/^-*$/)
          bad("instruction row(s) with terminal status but no status evidence",id)
      }
    }
    END {
      if (check_resolution && !resolutions) bad("missing Occurrence resolution","STATE.md")
      if (required && (epochs!=1 || epoch!~/^(e[1-9][0-9]*|G[0-9A-F]{4})$/ || epoch=="G0000"))
        bad("Current epoch must be a positive legacy eNN identity or canonical G plus uppercase HEX4",epoch)
      for (i=0;i<id_count;i++) {
        e=ids[i];p=owner[i]
        if (p~/^(host-reported-compaction|new-session|handoff-resume|manual-resume|inferred-context-gap)$/)continue
        if (p=="ordinary-progress" && e~/^G/ && e!="G0001")continue
        if (native==0) {
          if (p=="canonical-state-rotation" && (e!=epoch || note[i]=="native pointer JOIN"))continue
          if (p=="erroneous-invalidation-correction" && e==epoch && note[i]=="native pointer JOIN")continue
        }
        bad("epoch row(s) with invalid boundary provenance",e)
      }
      if (failed) exit 1
    }' < "$live_state" || err "state evidence validation failed"
fi

check_background_chains "$run_root" "$validation_snapshots/readiness"

# R0037's additive record predicate shares the selected canonical pair and the
# ordinary structural checks above. It neither binds a host session nor grants
# Stop, currentness, effect, handoff or closure authority. Native callers must
# establish their authentic binding/currentness through the existing owners.
if [ "$nonterminal_yield" = yes ] && [ "$err_count" -eq 0 ]; then
  if ! { record_reader; live_record_syntax; cat <<'PY'
state, root = map(Path, sys.argv[1:])

def refuse(reason):
    raise SystemExit("validate-run-root: nonterminal yield refused: " + reason)

def read_regular(path):
    try:
        return live_lines(read_member(path)[0].decode("utf-8"))
    except (OSError, ValueError) as exc:
        refuse("unreadable record: " + str(exc))

lines = list(read_regular(state))
if sum(bool(re.fullmatch(r'##[ \t]+Current phase[ \t]*',line,re.I)) for line in lines) != 1:
    refuse("exactly one Current phase section is required")
fields = {}
for cells in record_rows(lines):
    if len(cells) != 2:
        refuse("malformed Current phase row")
    key, value = cells
    if key == 'Field' or re.fullmatch(r'[-:]+', key or ' '):
        continue
    if key in fields:
        refuse("duplicate Current phase field: " + key)
    fields[key] = value

def required(key):
    value = fields.get(key, '')
    if value.strip(' <>[]').lower() in placeholders or not value.strip():
        refuse("missing concrete " + key)
    return value

def action(key):
    check_action(required(key), key, refuse)

status = required('Status')
if status not in {'open', 'READY_TO_DISPATCH', 'IN_PHASE', 'PAUSED', 'BLOCKED', 'INTERRUPTED'}:
    refuse("status is not nonterminal")
if required('Audit object state') != 'open':
    refuse("audit object is not explicitly open")
for key in ('Phase', 'Last check', 'Owner/source', 'Authorization state', 'Re-entry condition'):
    required(key)
action('Next action')
if any(protocol_claim(line) for line in lines):
    refuse("terminal or handoff claim cannot use the yield predicate")

phase = required('Phase')
try:
    numbered = phase_selector(phase)
except ValueError as error:
    refuse(str(error))
if numbered:
    phase_path = root / 'phases' / ('phase-' + phase + '.md')
    if not phase_path.parent.is_dir() or phase_path.parent.is_symlink():
        refuse("current phase directory is absent or aliased")
    phase_lines = read_regular(phase_path)
    try:
        if not phase_identity(phase_lines, numbered):
            refuse("current phase specification identity differs")
    except ValueError as error:
        refuse(str(error))
elif status == 'IN_PHASE':
    refuse("active phase must identify its specification")

if status == 'IN_PHASE':
    required('Current checkpoint')
    required('Last completed step')
elif status == 'PAUSED':
    required('Pause reason')
    required('Resume point')
    trigger = required('Pause trigger')
    if trigger not in {'clarification', 'owner-authority', 'external-wait', 'user-interruption'}:
        refuse("unknown pause trigger")
    if trigger == 'external-wait':
        required('Blocker')
        required('Containment')
        action('Next probe')
    if trigger == 'user-interruption':
        context = required('Pause phase context')
        if context not in {'IN_PROGRESS', 'OUTSIDE_PHASE'}:
            refuse("unknown pause phase context")
        # Phase specs contain START/DONE template anchors before execution.
        # Applicability is an explicit supplied fact, not inferred chronology.
        if context == 'OUTSIDE_PHASE':
            if 'IMPLEMENTAUDIT_PAUSE' in lines:
                refuse("out-of-phase user pause cannot fabricate an in-phase pause record")
        else:
            if not numbered:
                refuse("in-progress user pause requires a numbered phase")
            if lines.count('IMPLEMENTAUDIT_PAUSE') != 1:
                refuse("user interruption requires its existing pause record")
            start = lines.index('IMPLEMENTAUDIT_PAUSE') + 1
            block = lines[start:start + 4]
            if (len(block) != 4 or block[0] != 'Phase: ' + phase
                    or block[1] not in {'Status: paused at boundary', 'Status: paused mid-step'}
                    or not block[2].startswith('Last completed step: ')
                    or block[2].split(':', 1)[1].strip().lower() in placeholders
                    or block[3] != 'STATE.md: updated'):
                refuse("pause record is incomplete, foreign or not durable")
            if ('Last completed step' in fields
                    and block[2].split(':', 1)[1].strip() != fields['Last completed step']):
                refuse("pause record contradicts the current last completed step")
elif status == 'BLOCKED':
    required('Blocker')
    required('Containment')
    action('Next probe')
elif status == 'INTERRUPTED':
    source = required('Stop source')
    point = required('Interruption point')
    log_id = required('Interruption log')
    matching = [row for row in andon_entries(lines) if row[0]==log_id]
    def exact_phrase(value, text):
        return re.search(r'(?<![A-Za-z0-9_.:@+/-])' + re.escape(value)
                         + r'(?![A-Za-z0-9_.:@+/-])', text) is not None
    row = matching[0] if len(matching) == 1 else []
    # Only rows matching the selected header can reach this point.
    phase_index, text_index = (2, 4) if len(row) == 8 else (1, 3)
    try:
        interruption_number = phase_selector(phase_value(row[phase_index])) if len(row) in (7, 8) else None
    except ValueError as error:
        refuse(str(error))
    if (len(row) not in {7, 8} or not exact_phrase(source, row[text_index])
            or not exact_phrase(point, row[text_index])
            or interruption_number != numbered):
        refuse("owner stop/interruption point lacks its exact durable log row")
else:
    required('Pending decision')

sys.stdout.write('validate-run-root: nonterminal yield record ok (source-only; host enforcement unavailable)\n')
PY
  } | "${python_cmd[@]}" -B - "$state" "$run_root"; then
    err "nonterminal-yield predicate failed"
  fi
fi

if [ -f "$run_root/respec-impact-set.md" ]; then
  yield_track_dependency --respec "$run_root/respec-impact-set.md" || err "yield read-set respec replacement capture failed"
  respec_checker="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/check-respec-impact-set.sh"
  respec_output="$(bash "$respec_checker" "$run_root/respec-impact-set.md" 2>&1)" \
    || err "respec-impact-set.md invalid: $respec_output"
fi

if [ "$err_count" -eq 0 ]; then
  for i in "${!canonical_roots[@]}"; do
    PYTHONDONTWRITEBYTECODE=1 "${python_cmd[@]}" -B "$reader" --run-root "${canonical_roots[$i]}" \
      --output "${canonical_snapshots[$i]}" --native-guards --verify-current \
      || err "canonical inputs changed before native validation completed"
  done
fi

if [ "$nonterminal_yield" = yes ] && [ "$err_count" -eq 0 ]; then
  yield_final_identity="$(yield_read_identity)" || err "yield read-set recheck failed"
  [ "$yield_initial_identity" = "$yield_final_identity" ] || err "yield read-set changed during validation"
  recheck_pids=()
  for i in "${!yield_dependency_paths[@]}"; do
    dependency_arguments=("${yield_dependency_modes[$i]}" "${yield_dependency_paths[$i]}")
    if [ -n "${yield_dependency_snapshots[$i]}" ]; then
      dependency_arguments+=("${yield_dependency_snapshots[$i]}")
    fi
    # Scheduling only: every dependency is still re-read and compared, four
    # at a time; the outcomes are consumed below in the original order.
    [ "$i" -lt 4 ] || wait "${recheck_pids[$((i-4))]}" 2>/dev/null
    ( dependency_identity="$(yield_read_identity "${dependency_arguments[@]}")"
      capture_rc=$?
      [ "${yield_dependency_identities[$i]}" = "$dependency_identity" ]
      printf '%s %s\n' "$capture_rc" "$?" >"$validation_snapshots/recheck.$i" ) 2>"$validation_snapshots/recheck.$i.err" &
    recheck_pids[$i]=$!
  done
  for i in "${!yield_dependency_paths[@]}"; do
    wait "${recheck_pids[$i]}" 2>/dev/null
    [ ! -s "$validation_snapshots/recheck.$i.err" ] || cat "$validation_snapshots/recheck.$i.err" >&2
    read -r capture_rc dependency_changed 2>/dev/null <"$validation_snapshots/recheck.$i" || { capture_rc=1; dependency_changed=1; }
    if [ "$capture_rc" -ne 0 ]; then
      [ "$capture_rc" -ne 3 ] || exit 3
      err "yield read-set dependency recheck failed"
    fi
    [ "$dependency_changed" = 0 ] || err "yield read-set consumed dependency changed during validation"
  done
fi

if [ "$err_count" -gt 0 ]; then
  printf 'validate-run-root: %d error(s)\n' "$err_count" >&2
  exit 1
fi
if [ -n "$retained_identity" ]; then
  printf 'validate-run-root: retained observation ok\n'
  exit 0
fi
printf 'validate-run-root: ok\n'
