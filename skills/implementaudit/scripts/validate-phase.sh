#!/usr/bin/env bash
# validate-phase.sh — verify a phase spec has the required structure
#
# Usage: validate-phase.sh <path-to-phase-spec.md>
#
# Exits 0 if the spec has all required markers, sections, and non-placeholder content.
# Exits 1 on invalid input and 2 on usage errors or missing Python.

set -uo pipefail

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


def record_cells(line, padding=" \t\x60"):
    return [cell.strip(padding) for cell in line.strip(" \t").split("|")[1:-1]]

def phase_header(cells):
    names = [cell.casefold() for cell in cells]
    return names[:1] == ["phase"] or names[:2] == ["#", "phase"]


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
# END generated record syntax

PY
    cat
  } | "${py[@]}" -B - "$@"
}

if [ "${1:-}" = "--mutation-authority" ]; then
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
  observed="$(bash "$0" "$phase_file" --observe --digest 2>/dev/null)" &&
    [[ $observed =~ ^[0-9a-f]{64}$ ]] || { printf 'validate-phase: mutation authority requires an ordinary valid phase\n' >&2; exit 1; }
  phase_work="$(mktemp -d)" || exit 1
  trap 'rm -rf "$phase_work"' EXIT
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
  PYTHONDONTWRITEBYTECODE=1 phase_python "$phase_file" "$phase" "$step" "$repo_root" "$run_root" "$roadmap_input" "$observed" >"$phase_work/authority.json" <<'PY'
import hashlib,json,os,stat
phase_file,phase_text,step_text,repo_text,run_text,roadmap_input,observed=sys.argv[1:]; phase_no=int(phase_text); step=int(step_text)
def die(s): print('validate-phase: mutation authority '+s,file=sys.stderr); raise SystemExit(1)
if any(part in ('.','..') for part in Path(phase_file).parts):
 die('phase path must be canonical without dot components')
repo,run,phase=(Path(os.path.abspath(x)) for x in (repo_text,run_text,phase_file))
try: run_rel=run.relative_to(repo).as_posix()
except ValueError: die('run root is outside supplied repository')
if phase != run/'phases'/f'phase-{phase_no}.md': die('phase path does not equal the run-root phase path')
for p in (phase, phase.parent, run):
 try:
  if stat.S_ISLNK(os.lstat(p).st_mode): die(f'custody path is a symlink: {p}')
 except OSError: die(f'custody path missing: {p}')
if not stat.S_ISREG(os.lstat(phase).st_mode): die('phase is not regular')
raw=phase.read_bytes()
if hashlib.sha256(raw).hexdigest()!=observed: die('phase changed after observation')
text="\n".join(live_lines(raw.decode('utf-8'), boundaries=True))
def one(name,source=text):
 rows=[line for line in source.splitlines() if re.match(re.escape(name)+r'[ \t]*:',line,re.I)]
 if len(rows)!=1 or not rows[0].startswith(name+':') or not rows[0].partition(':')[2].strip():
  die(f'expected exactly one {name}: field')
 return rows[0].partition(':')[2].strip()
pm=re.match(r'([1-9][0-9]*)(?=\s|$)',one('Phase'))
if not pm or int(pm[1])!=phase_no:die('Phase header does not equal requested phase')
if one('Run root')!=run_rel: die('Run root field does not equal supplied run root')
baseline=one('Baseline ref'); owner=one('Owner/source')
try: claim=(run/'.claimed').read_text(encoding='utf-8').splitlines()
except OSError: die('claim metadata is missing')
ids=[x.split('=',1)[1] for x in claim if x.startswith('claim_id=')]
if len(ids)!=1 or not re.fullmatch(r'[0-9a-f]{32}',ids[0]): die('claim metadata lacks one v2 claim_id')
roadmap=Path(roadmap_input)
count=0
lines=list(live_lines(roadmap.read_text(encoding="utf-8"))) if roadmap.is_file() else []
# Retain the isolated headerless number/objective pair.
lines=[line.strip(" \t") for line in lines]
active=len(lines)==1 and bool(re.fullmatch(r"\|[ \t]*\d+[ \t]*\|[^|]+\|",lines[0]))
for line in lines:
 cells=record_cells(line)
 if not line.startswith("|"):active=False
 elif not active:active=phase_header(cells)
 elif cells[:1]==[str(phase_no)]:count+=1
if count!=1:die('ROADMAP does not contain exactly one matching phase row')
def pathok(x):
 return isinstance(x,str) and '\\' not in x and not re.match(r'^[A-Za-z]:',x) and not any(ord(c)<32 for c in x) and all(y not in ('','.','..') for y in x.split('/'))
def section(name):
 blocks=re.findall(r'(?ms)^[ \t]*##[ \t]+'+name+r'\b(.*?)(?=^[ \t]*##[ \t]+|^[ \t]*---[ \t]*$|\Z)',text)
 if len(blocks)!=1:die('expected one '+name+' section')
 return blocks[0]
scope_line=one('Mutation scope',section('Scope boundaries'))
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
text=section('Implementation steps')
steps=re.findall(r'(?m)^- Step[ \t]+([1-9][0-9]*):',text)
if len(steps)!=len(set(steps)): die('Step numbers are not unique')
rows=re.findall(rf'(?m)^- Step[ \t]+{step}:.*\n  mutation-authority:[ \t]*(\{{[^\r\n]*\}})[ \t]*$',text)
if len(rows)!=1: die('requested Step must carry exactly one immediate mutation-authority line')
if len(re.findall(r'(?m)^[ \t]*mutation-authority:',text))!=len(re.findall(r'(?m)^- Step[ \t]+[1-9][0-9]*:.*\n  mutation-authority:',text)):
 die('detached mutation-authority line')
auth=parse('mutation-authority',rows[0])
if type(auth)!=dict or list(auth)!=['operation','source','destination']: die('mutation-authority keys/order must be operation, source, destination')
op,source,dest=auth['operation'],auth['source'],auth['destination']
if op not in {'replace','patch','delete','move'} or not pathok(source): die('invalid operation or source')
if (op=='move' and (not pathok(dest) or dest==source)) or (op!='move' and dest is not None): die('invalid destination')
if any(x not in scope['in'] or x in scope['out'] for x in (source,dest) if x is not None): die('authority paths are outside Mutation scope')
receipt={'phase':phase_no,'step':step,'run_root':run_rel,**auth,'mutation_scope':scope}
binding={'schema':'implementaudit.phase-mutation-authority-binding.v1','claim_id':ids[0],'owner_source':owner,'baseline_ref':baseline,**receipt}
def encode(data,sort=False):return json.dumps(data,separators=(',',':'),ensure_ascii=False,sort_keys=sort)
digest=hashlib.sha256(encode(binding,True).encode()).hexdigest()
sys.stdout.write(encode({'schema':'implementaudit.phase-mutation-authority.v1',**receipt,'authority_binding_sha256':digest})+'\n')
PY
  authority_rc=$?
  [ "$authority_rc" -eq 0 ] || exit "$authority_rc"
  if [ "$reader_rc" -eq 0 ]; then
    PYTHONDONTWRITEBYTECODE=1 "${py[@]}" -B "$reader" --run-root "$run_root" --output "$phase_snapshot" \
      --native-guards --verify-current || exit 1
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

content="$(phase_python "$phase_file" <<'PY'
import hashlib,os,shlex

phase_bytes = Path(sys.argv[1]).read_bytes()
text = "\n".join(live_lines(phase_bytes.decode("utf-8", errors="replace"), boundaries=True))

def die(message):
    sys.stderr.write("validate-phase: " + message + "\n")
    raise SystemExit(1)

def field(name):
    found = re.findall(rf"(?mi)^[ \t]*{re.escape(name)}[ \t]*:[ \t]*(.*)$", text)
    if len(found) > 1:
        die(f"duplicate field: {name}")
    if found and not found[0].strip():
        die(f"empty field: {name}")
    return found[0].strip() if found else None

SHARED_FIELD_NAMES = {
    "claim", "coverage", "capture", "range", "omission", "acceptance",
    "population_definition", "population_size", "examined_count",
    "enumeration_source",
}



lines = text.splitlines()
PLACEHOLDERS = r"^\{\{|^tbd$|^todo$|^n/a$|^placeholder$|"

def sections(name, continuation=True, free=False):
    bank = None
    boundary = r"\b" if name == "Work" or continuation and not free else ""
    for line in lines:
        value = line.strip()
        if re.match(r"^##\s+", value):
            if bank is not None:
                yield bank
            bank = [value] if re.match(r"^##\s+" + name + boundary, value, re.I) else None
        elif bank is not None:
            if (continuation or name == "Maintenance notes") and value == "---":
                yield bank
                bank = None
            else:
                bank.append(line)
    if bank is not None:
        yield bank

def section_items(name, continuation=True, free=False):
    items = []
    for bank in sections(name, continuation, free):
        start = len(items)
        for line in bank:
            value = line.strip()
            if value.startswith("-"):
                items.append(value[1:].strip())
            elif len(items)>start and value and continuation and (free or line[:1].isspace()):
                items[-1] += " " + value
    return [item for item in items if item] if free else items

new_format = any(sections("Implementation steps", free=True))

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
    PLACEHOLDER = re.compile(
        PLACEHOLDERS + r"^command [0-9]+$",
        re.IGNORECASE,
    )
    def shared_fields(item, names=SHARED_FIELD_NAMES):
        """Parse the #74/#79 evidence-row fields once and reject near misses."""
        result = {}
        for raw_segment in item.split(";"):
            segment = raw_segment.strip()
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
                die(f"duplicate evidence field `{normalized}:` in row: {item}")
            result[normalized] = raw_value.strip()
        return result


    def usable(raw):
        return bool(raw) and not raw.startswith("{{") and raw.casefold() not in {
            "tbd", "todo", "n/a", "placeholder"}


    def require_coverage_shape(item, fields):
        coverage = fields.get("coverage", "").casefold()
        if "coverage" in fields and coverage not in {"full", "partial"}:
            die("invalid coverage tag (allowed: full / partial): " + item)
        if coverage == "partial":
            missing = [name for name in ("range", "omission")
                       if not usable(fields.get(name, ""))]
            if missing:
                die("`coverage: partial` requires explicit `range:` and "
                    "`omission:`: " + item)
        if coverage == "full" and re.search(
                r"warning:\s*truncated output", item, re.I):
            die("truncation marker contradicts `coverage: full`: " + item)

    # #3: tag every new command with its tested property and scope. Authorization
    # is separate. A completely untagged legacy bank receives a warning.

    CONTROL_FIELDS = ("paraphrase_control", "inversion_control", "forbidden_instruction_phrases")
    COMMAND_FIELDS = SHARED_FIELD_NAMES.union(CONTROL_FIELDS, {"property", "scope", "expected"})


    def command_row(item):
        # Split outside quoted arguments only at a supported metadata tag boundary.
        command, tail = split_command_row(item, die)
        return command, shared_fields(tail, COMMAND_FIELDS) if tail else {}


    change_class = field("change_class")
    local = change_class in {"reversible-local", "reversible-local-multi", "irreversible-local"}
    # This is a declaration check. Never evaluate any part of the command.
    # Keep lexical adjacency (an IO number must touch its redirect) and
    # distinguish quoted data from control operators before removing quotes.
    token = re.compile(
        r"""(?P<space>[ \t]+)|(?P<stop>&&|\|\||\|&|&(?!>)|[;|()])"""
        r"""|(?P<io>&>>?|(?:[0-9]+|\{[a-zA-Z_]\w*\})?(?:[<>]&|>>|<>|>|<))"""
        r"""|(?P<arg>(?:\$\{[^}'"$\\\x60]*\}|\$(?!\{)|[^$ \t\n'"\\;&|()<>]|\\.|'[^']*'|"(?:[^"\\]|\\.)*")+)""")
    # Options before the executable or action. Preserve case in option names.
    options = {
        "env": ("-i --ignore-environment -0 --null", "-u --unset -C --chdir"),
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

    assignment = r"[A-Za-z_]\w*(?:\[[^\]]*\])?\+?="

    # Preserve literal fragments. A quoted scalar can contribute an empty
    # string but a separate quoted operand still takes up one argument.
    # A splice or unsupported expansion has no such cardinality guarantee.
    scalar = re.compile(
        r"\$(?:[a-zA-Z_]\w*|[0-9*#?$!-]|\{(?:[a-zA-Z_]\w*|[0-9]+|\*)"
        r"(?::?[-+=?][^$\x60{}\"\\']*)?\})")
    variable = "\x00"  # sentinel only, never a literal selector

    class Word(str):
        """Literal option shape, with a sentinel for each scalar expansion."""
        def __new__(cls, raw, following):
            literal, quote, pos = [], "", 0
            unstable = variable in raw
            substitution = False
            while pos < len(raw):
                c = raw[pos]
                pos += 1
                if quote == "'":
                    if c == "'":
                        quote = ""
                    else:
                        literal.append(c)
                elif c == "\\" and pos < len(raw):
                    if quote and raw[pos] not in '\\$"\x60':
                        literal.append(c)
                    literal.append(raw[pos])
                    pos += 1
                elif c == '"' or (not quote and c == "'"):
                    quote = "" if quote else c
                elif c == "$":
                    part = scalar.match(raw, pos - 1)
                    next_char = raw[pos:pos+1] or following
                    if next_char == "(" or (not quote and next_char == "'"):
                        substitution = True
                    if not part and next_char == "{":
                        depth, scan, inner = 1, pos + 1, []
                        while scan < len(raw) and depth > 0:
                            ch = raw[scan]
                            if ch == "$" and raw[scan + 1:scan + 2] == "{":
                                depth += 1
                                inner.append("$")
                                scan += 2
                                continue
                            if ch == "}":
                                depth -= 1
                                if depth == 0:
                                    break
                            inner.append(ch)
                            scan += 1
                        if depth != 0 or any(ch in "\"'$\x60\\" for ch in inner):
                            substitution = True
                    if not part and not (next_char and next_char in "@{[(") and not (
                            not quote and next_char in ("'", '"')):
                        literal.append(c)
                        continue
                    if not quote or not part:
                        unstable = True
                    if part:
                        pos = part.end()
                    literal.append(variable)
                else:
                    substitution |= c == "\x60"
                    unstable |= not quote and c in "*?{["
                    literal.append(c)
            value = super().__new__(cls, "".join(literal))
            value.unstable = unstable or bool(quote)
            value.substitution = substitution
            return value

    def unresolved(selector):
        return selector is None or bool(selector and (selector.unstable or variable in selector))

    def verb(tool, words, build_state=None):
        flags, values = (s.split() for s in options[tool])
        while words and words[-1].startswith("-") and (
                build_state is None or build_state["options"]):
            opt = words.pop()
            if opt.unstable:
                return None
            if opt == "--":
                if build_state is not None:
                    build_state["options"] = False
                break
            if opt in flags:
                continue
            if tool == "make" and re.fullmatch(r"-j[0-9]+", opt):
                continue
            if opt in values and words:
                if words.pop().unstable:
                    return None
            elif not any(opt.startswith(k + "=") or
                         (len(k) == 2 and opt.startswith(k) and opt[2:].replace(variable, ""))
                         for k in values):
                return None
        if tool in ("env", "sudo", "time"):
            while words and (re.match(assignment, words[-1]) or
                             (tool == "time" and words[-1] == "!")):
                if tool != "time" and words[-1].unstable:
                    return None
                words.pop()
        return words.pop() if words else ""

    def classify(words):
        words.reverse()
        while words and (words[-1] in ("!", "{", "}") or re.match(assignment, words[-1])):
            words.pop()
        if not words:
            return False
        executable = words.pop()
        while True:
            if not executable or unresolved(executable):
                return True
            tool = re.sub(r"\.exe$", "", os.path.basename(executable).lower())
            if tool not in ("env", "command", "time", "sudo"):
                break
            executable = verb(tool, words)
            if executable == "":
                return bool(words)
        if tool in ("sh", "bash", "dash", "zsh", "ksh", "pwsh", "powershell", "cmd"):
            # A named script remains supported. Inline or stdin code is opaque.
            while words and words[-1] in ("-e", "-u", "-x", "-eu", "--noprofile", "--norc"):
                words.pop()
            return (not words or unresolved(words[-1]) or words[-1].startswith("-") or
                    tool == "cmd" and words[-1].startswith("/"))
        if tool in ("publish", "deploy", "release", "eval", "exec", "xargs", "nohup", "timeout", "builtin",
                    "source", ".", "if", "then", "else", "while", "until", "for", "case"):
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

    def external(command):
        pos, words, target = 0, [], False
        while pos < len(command):
            match = token.match(command, pos)
            if not match:
                die("unresolved command quoting")
            pos = match.end()
            if match["space"]:
                continue
            if match["arg"]:
                word = Word(match["arg"], command[pos:pos+1])
                if word.substitution:
                    return True
                if not target:
                    words.append(word)
                target = False
            elif target:
                return True
            elif match["io"]:
                target = True
            else:
                if classify(words):
                    return True
                words = []
        return target or classify(words)

    items = []
    covered = []
    tagged = []
    for item in mandatory_commands(lines):
        command, fields = command_row(item)
        if local and external(command):
            die(f"{change_class} cannot authorize external mutation commands")
        if not command or PLACEHOLDER.search(command):
            continue
        items.append(item)
        if "property" in fields or "coverage" in fields:
            if not usable(fields.get("expected")):
                die("tagged mandatory command needs expected success shape: " + item)
        elif not re.search(r"\b(expected|expects|exit 0|passes|pass|no errors|outputs?|last ~?10 lines)\b", item, re.I):
            die("mandatory command needs expected success shape: " + item)
        require_coverage_shape(item, fields)
        if "coverage" in fields:
            covered.append((item, command, fields))
        if "property" not in fields:
            continue
        tagged.append(item)
        kind = fields["property"].casefold()
        if kind not in {"structural", "behavioral", "provenance"}:
            die("invalid evidence property tag (authorization is a separate gate): " + item)
        if not usable(fields.get("scope")):
            die("property-tagged command lacks `scope:`: " + item)
        if kind == "behavioral":
            acceptance = fields.get("acceptance", "").casefold()
            if not acceptance:
                die("missing `acceptance:`: " + item)
            if acceptance not in {"free-text", "non-textual"}:
                die("bad `acceptance:`: " + item)
            if acceptance == "free-text":
                for key in CONTROL_FIELDS:
                    if not usable(fields.get(key)):
                        die(f"missing `{key}:`: " + item)

    if not items:
        die("## Mandatory commands needs at least one non-placeholder list item")
    for group, label, legacy in ((tagged, "tagged", "spec"), (covered, "coverage-tagged", "coverage bank")):
        if not group:
            sys.stderr.write(f"validate-phase: WARNING legacy {legacy} - new commands require property, scope and coverage\n")
        elif len(group) != len(items):
            die(f"## Mandatory commands mixes {label} and untagged items")

    WHOLE_CAPTURE = re.compile(
        r"(?<!\S)(?P<operator>1?>|&>)[ \t]*"
        r"(?!&[0-9])(?P<target>[^;\s]+)",
        re.IGNORECASE,
    )
    TEE_CAPTURE = re.compile(
        r"(?<!\S)tee[ \t]+(?P<target>[^;|\s]+)")
    PIPELINE = re.compile(r"(?<!\|)\|(?!\|)")
    WINDOW_EXCERPT = re.compile(
        r"\|\s*(?:tail|head)\b|\|\s*Select-Object\b|"
        r"(?:^|[;&]\s*)(?:tail|head)\b|(?:^|\s)-Tail\s+\d+\b|"
        r"Select-Object\s+-Last\b",
        re.IGNORECASE,
    )
    PIPEFAIL = re.compile(r"^set\s+-[eu]*o\s+pipefail\s*;\s*")
    # Only an immediate expansion can carry the producer status. Single
    # quotes would pass a literal to exit, and blanks around = are not assignment.
    STATUS = re.compile(
        r';\s*(?:(?P<var>[a-zA-Z_]\w*)=(?P<q>"?)\$\{PIPESTATUS\[0\]\}(?P=q)\s*;\s*)?'
        r'exit\s+(?P<quote>"?)\$(?(var)(?:\{(?P=var)\}|(?P=var))|\{PIPESTATUS\[0\]\})(?P=quote)\s*$')


    def producer_end(match, syntax):
        # Only live separators remain whitespace in syntax. Return the
        # actual descriptor span so producer selection cannot rediscover
        # a different join by matching raw, possibly escaped whitespace.
        if match.re is WHOLE_CAPTURE:
            if match.group("operator") == "&>" or re.match(
                    r"[ \t]+2>&1(?=[ \t;|]|$)", syntax[match.end():]):
                return match.start()
            return None
        join = re.search(r"(?<!\S)2>&1[ \t]*\|[ \t]*$", syntax[:match.start()])
        return join.start() if join else None

    def matches_target(match, command, target):
        operand = command[match.start("target"):match.end("target")]
        try:
            words = shlex.split(operand, comments=False)
        except ValueError:
            return False
        return words == [target] and not (match.re is TEE_CAPTURE and target.startswith("-"))


    root = Path(sys.argv[1]).absolute().parent.parent
    captures = set()
    for item, command, fields in covered:
        value = fields["coverage"].casefold()
        # Mask literal punctuation for operator checks only. Always match
        # the capture target against the original bytes at the same offsets.
        top, balanced, opaque, comment = _command_top_level(command)
        if opaque or not balanced:
            die("unresolved command quoting before evidence tags")
        syntax = "".join("_" if not top[i] and (c in "|;>&" or c.isspace()) else c
                         for i, c in enumerate(command))
        capture_value = fields.get("capture", "")
        if not usable(capture_value):
            die('coverage-tagged mandatory command lacks a concrete `capture:` file: ' + item)
        if re.search(r"(?<!\S)\*>[ \t]*\S+", syntax):
            die('PowerShell `*>` requires explicit shell context; use the cross-shell `> capture 2>&1` form in phase rows: ' + item)
        target = declared_capture(capture_value)
        if not usable(target):
            die("full capture requires a nonempty literal target")
        key = os.path.normcase(os.path.normpath(root / target.removeprefix("<run-root>/")))
        if key in captures:
            die("mandatory commands must not share a capture file")
        captures.add(key)
        matches = [m for pattern in (WHOLE_CAPTURE, TEE_CAPTURE)
                   for m in pattern.finditer(syntax) if top[m.start()]
                   and matches_target(m, command, target)]
        if not matches:
            die("full capture requires real operators; coverage: full requires whole capture; add whole-output capture redirection to the declared file: " + item)
        pipes = list(PIPELINE.finditer(syntax))
        window = WINDOW_EXCERPT.search(syntax)
        if window and pipes and not any(m.start() < window.start() for m in matches):
            die("whole capture must write the declared file before the truncating stage: " + item)
        capture = next(((m, end) for m in matches
                        if (end := producer_end(m, syntax)) is not None), None)
        if capture is None:
            die("whole capture must preserve both stdout and stderr in the declared file: " + item)
        capture, end = capture
        setup = PIPEFAIL.match(syntax)
        status = STATUS.search(syntax)
        if pipes and not (setup or status and status.start() >= pipes[-1].end()):
            die("preserve producer exit authority with pipefail before the first pipe or immediate PIPESTATUS[0]: " + command)
        start = setup.end() if setup else 0
        working = syntax[start:status.start() if status else None]
        if re.search(r";|&&|\|\||(?<![>&])&(?![>&])", working):
            die("full capture permits one verification producer: " + item)
        # Bind the producer, before any filter. The run-root placeholder is data.
        tee = capture.re is TEE_CAPTURE
        redirects = 1 if tee or capture["operator"] == "&>" else 2
        producer = command[start:end]
        try:
            producer = re.sub(r"^(?:time\s+(?:-p\s+)?(?:--\s+)?)*", "", producer)
            if re.match(r"!(?=\s|$)", producer):
                die("negation inverts the producer exit authority")
            # Shell input operators do not require surrounding whitespace.
            # Quoted text is one word. Refuse unsupported compound prefixes.
            atom = r"""(?:'[^']*'|"(?:\\.|[^"\\])*"|\\.|[^\s'"\x60\\<>()])"""
            prefix = re.compile(rf"(?:{assignment}{atom}*|(?:\d*|\{{[A-Za-z_]\w*\}})<\s*{atom}+)\s*")
            pos = 0
            while part := prefix.match(producer, pos):
                if re.search(r"\$\{",re.sub(r"""'[^']*'|"(?:\\.|[^"\\])*" """.rstrip(),"",part[0])):
                    die("full capture requires a verification producer outside expansion prefixes")
                pos = part.end()
            executable = re.match(atom+"+",producer[pos:])
            if not executable or not shlex.split(executable[0])[0] or re.match(r"^\$|^\x22\$",executable[0]):
                die("full capture requires a verification producer")
            commented = comment is not None
        except ValueError:
            die('full capture requires an unquoted operator')
        if (commented or syntax[:capture.start()].count("|") != int(tee) or
                (tee and not re.match(r"\s*([|;]|$)", command[capture.end():])) or
                syntax.replace("<run-root>/", "").count(">") != redirects):
            die('full capture requires direct redirection or the first tee without competing redirections')
        if window and not pipes:
            die('mandatory command captures only a tail/head window instead of whole output: ' + item)
        if value == "partial":
            die('mandatory commands require `coverage: full`; partial capture is diagnostic only: ' + item)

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
    PLACEHOLDER = re.compile(
        PLACEHOLDERS + r"step [0-9]+ title|stop_condition",
        re.IGNORECASE,
    )

    work_items = section_items("Work", free=True)
    step_items_raw = section_items("Implementation steps", free=True)
    vague_hits = [i for i in work_items + step_items_raw if VAGUE.search(i)]
    if vague_hits:
        die("vague step language is not executable by a fresh executor; name exact files/symbols and the precise change: "
            + "; ".join(vague_hits[:3]))

    if not new_format:
        sys.stderr.write(
            "validate-phase: WARNING legacy spec — no ordered `## Implementation "
            "steps` section; newly authored specs carry ordered steps with "
            "per-step verification (see templates/phase-goal.txt)\n")
        return

    steps = [i for i in step_items_raw if not PLACEHOLDER.search(i)]
    if not steps:
        die("## Implementation steps needs at least one non-placeholder step item")

    PATHISH = re.compile(r"[\w-]+[./][\w./\\-]+")
    bad_target = [s for s in steps
                  if not (re.search(r"target:\s*\S", s, re.IGNORECASE)
                          and PATHISH.search(s))]
    if bad_target:
        die("each implementation step names its exact target (file path, plus symbol when symbol precision is material): "
            + "; ".join(bad_target[:3]))

    EXPECTED = re.compile(
        r"\b(expected|expects|exit 0|passes|pass|no errors|outputs?)\b",
        re.IGNORECASE,
    )
    no_verify = [s for s in steps
                 if not (re.search(r"verify:\s*\S", s, re.IGNORECASE)
                         and EXPECTED.search(s))]
    if no_verify:
        die("each implementation step carries its own verify: command with expected success shape — commands only at the end of the phase do not reconstruct multi-step work: "
            + "; ".join(no_verify[:3]))

    if (not re.search(r"(?mi)^##\s+Scope boundaries", text)
            or not re.search(r"(?mi)^Out of scope:", text)):
        die("new-format spec requires ## Scope boundaries with an `Out of scope:` line")

    stop_items = [i for i in section_items("STOP conditions", free=True)
                  if not PLACEHOLDER.search(i)]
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
    if not any(sections(required)):
        label = "Rollback / defer path" if required == "Rollback" else required
        sys.stderr.write(f"validate-phase: missing section: ## {label}\n")
        failed = True
for section, placeholders in (
    ("Acceptance criteria", r"criterion [0-9]|work bullet|command [0-9]|evidence [0-9]|why one sentence|one.?line.?task"),
    ("Current state excerpts", "current state"),
    ("Evidence required", "evidence [0-9]"),
    ("Maintenance notes", "maintenance note"),
):
    if not any(item and not re.search(PLACEHOLDERS + placeholders, item, re.I)
               for item in section_items(section, continuation=False)):
        sys.stderr.write(f"validate-phase: ## {section} needs at least one non-placeholder list item\n")
        failed = True
for check in (check_units, check_commands, check_steps):
    try:
        check()
    except SystemExit as exc:
        if exc.code:
            failed = True
budget = budget_field(live_fields(lines), die)
# Export the decision with this observation. Do not rediscover its trigger
# through a second, narrower shell expression or read the file again here.
sys.stdout.buffer.write(hashlib.sha256(phase_bytes).hexdigest().encode() + b"\n" +
                        (b"inactive\n" if budget in (None, "none") else b"active\n") + text.encode())
sys.exit(failed)
PY
)" || err "phase content validation failed"
observed="${content%%$'\n'*}"
content="${content#*$'\n'}"
budget="${content%%$'\n'*}"
content=$'\n'"${content#*$'\n'}"

for marker in IMPLEMENTAUDIT_PHASE_START IMPLEMENTAUDIT_PHASE_VERIFY \
              AGENTS_UPDATE_DECISION CONTINUITY_DECISION IMPLEMENTAUDIT_PHASE_DONE; do
  [[ $content == *"$marker"* ]] || err "missing marker: $marker"
done
shopt -s nocasematch
for field in "Run root" "Baseline ref" Owner/source Task Type "Depends on phases"; do
  [[ $content == *$'\n'"$field:"* ]] || err "missing field: $field:"
done
[[ $content == *"Markdown fallback:"* ]] || err "missing literal field: Markdown fallback:"
shopt -u nocasematch

# ---------------------------------------------------------------------------
# Final verdict
# ---------------------------------------------------------------------------
if (( errors > 0 )); then
  printf 'validate-phase: %d error(s); see templates/phase-goal.txt in the skill directory for the canonical filled shape\n' "$errors" >&2
  exit 1
fi

phase_values() {
  sed -nE "s/^[[:blank:]]*$1[[:blank:]]*:[[:blank:]]*(.*[^[:blank:]])?[[:blank:]]*$/\\1/Ip" <<<"$content"
}
[[ $budget == active || $budget == inactive ]] || fail "missing budget observation"
if [[ $budget == active ]]; then
  [[ ${2:-} != --observe ]] || fail "observation cannot rehearse a scarce resource"
  phase_field() {
    local value
    value="$(phase_values "$1")" || exit 1
    [[ -n $value && $value != *$'\n'* ]] || fail "non-none budget requires one $1"
    [[ $value != none ]] || fail "non-none scarce budget requires $1"
    printf '%s\n' "$value"
  }
  rehearsal="$(phase_field 'Rehearsal receipt')" || exit 1
  launch="$(phase_field 'Rehearsal launch')" || exit 1
  producer_stub="$(phase_field 'Rehearsal producer stub')" || exit 1
  for field in 'command hash' 'terminal artifact' 'environment keys'; do phase_field "Rehearsal $field" >/dev/null; done
  IMPLEMENTAUDIT_REHEARSAL_PRODUCER_STUB="$producer_stub" \
    bash "$script_dir/check-authorization-binding.sh" --phase "$phase_file" --rehearsal "$rehearsal" --launch "$launch" ||
    fail "rehearsal failed; repair manually and re-run"
fi

if [[ ${2:-} == --observe && ${3:-} == --digest ]]; then
  printf '%s\n' "$observed"
else
  printf 'validate-phase: ok\n'
fi
