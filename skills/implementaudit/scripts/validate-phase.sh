#!/usr/bin/env bash
# validate-phase.sh — verify a phase spec has the required structure
#
# Usage: validate-phase.sh <path-to-phase-spec.md>
#
# Exits 0 if the spec has all required markers, sections, and non-placeholder content.
# Exits 1 with specific errors otherwise. Exits 2 for usage errors.

set -uo pipefail

if [ "${1:-}" = "--mutation-authority" ]; then
  phase_file="${2:-}"; shift 2 || true
  phase= step= repo_root= run_root=
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --phase) phase="${2:-}"; shift 2 ;;
      --step) step="${2:-}"; shift 2 ;;
      --repo-root) repo_root="${2:-}"; shift 2 ;;
      --run-root) run_root="${2:-}"; shift 2 ;;
      *) printf 'usage: validate-phase.sh --mutation-authority <phase-file> --step <N> --repo-root <repo-root> --run-root <run-root>\n' >&2; exit 2 ;;
    esac
  done
  case "$phase" in ''|*[!0-9]*) printf 'validate-phase: mutation authority phase must be a positive decimal\n' >&2; exit 1;; esac
  case "$step" in ''|*[!0-9]*) printf 'validate-phase: mutation authority step must be a positive decimal\n' >&2; exit 1;; esac
  [ "$phase" -gt 0 ] 2>/dev/null && [ "$step" -gt 0 ] 2>/dev/null || { printf 'validate-phase: mutation authority phase and step must be positive decimals\n' >&2; exit 1; }
  [ -n "$phase_file" ] && [ -n "$repo_root" ] && [ -n "$run_root" ] || { printf 'validate-phase: mutation authority requires phase, repo root and run root\n' >&2; exit 2; }
  bash "$0" "$phase_file" >/dev/null 2>&1 || { printf 'validate-phase: mutation authority requires an ordinary valid phase\n' >&2; exit 1; }
  if command -v python >/dev/null 2>&1; then py=(python)
  elif command -v python3 >/dev/null 2>&1; then py=(python3)
  elif command -v py >/dev/null 2>&1; then py=(py -3)
  else printf 'validate-phase: Python is required for mutation authority\n' >&2; exit 2; fi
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
  PYTHONDONTWRITEBYTECODE=1 "${py[@]}" -B - "$phase_file" "$phase" "$step" "$repo_root" "$run_root" "$roadmap_input" >"$phase_work/authority.json" <<'PY'
import hashlib,json,os,re,stat,sys
from pathlib import Path
phase_file,phase_text,step_text,repo_text,run_text,roadmap_input=sys.argv[1:]; phase_no=int(phase_text); step=int(step_text)
def die(s): print('validate-phase: mutation authority '+s,file=sys.stderr); raise SystemExit(1)
if any(part in ('.','..') for part in Path(phase_file).parts):
 die('phase path must be canonical without dot components')
repo=Path(os.path.abspath(repo_text)); run=Path(os.path.abspath(run_text)); phase=Path(os.path.abspath(phase_file))
try: run_rel=run.relative_to(repo).as_posix()
except ValueError: die('run root is outside supplied repository')
if phase != run/'phases'/f'phase-{phase_no}.md': die('phase path does not equal the run-root phase path')
for p in (phase, phase.parent, run):
 try:
  if stat.S_ISLNK(os.lstat(p).st_mode): die(f'custody path is a symlink: {p}')
 except OSError: die(f'custody path missing: {p}')
if not stat.S_ISREG(os.lstat(phase).st_mode): die('phase is not regular')
text=phase.read_text(encoding='utf-8')
def one(name):
 rows=re.findall(rf'(?m)^{re.escape(name)}:\s*(\S.*)$',text)
 if len(rows)!=1: die(f'expected exactly one {name}: field')
 return rows[0].strip()
pm=re.findall(r'(?m)^Phase:\s*([1-9][0-9]*)\b',text)
if len(pm)!=1 or int(pm[0])!=phase_no: die('Phase header does not equal requested phase')
if one('Run root')!=run_rel: die('Run root field does not equal supplied run root')
baseline=one('Baseline ref'); owner=one('Owner/source')
try: claim=(run/'.claimed').read_text(encoding='utf-8').splitlines()
except OSError: die('claim metadata is missing')
ids=[x.split('=',1)[1] for x in claim if x.startswith('claim_id=')]
if len(ids)!=1 or not re.fullmatch(r'[0-9a-f]{32}',ids[0]): die('claim metadata lacks one v2 claim_id')
roadmap=Path(roadmap_input)
if not roadmap.is_file() or len(re.findall(rf'(?m)^\|\s*{phase_no}\s*\|',roadmap.read_text(encoding='utf-8')))!=1: die('ROADMAP does not contain exactly one matching phase row')
def pathok(x):
 return isinstance(x,str) and bool(x) and not x.endswith('/') and not x.startswith('/') and '\\' not in x and not re.match(r'^[A-Za-z]:',x) and not any(ord(c)<32 for c in x) and all(y not in ('','.','..') for y in x.split('/'))
sm=re.search(r'(?ms)^##\s+Scope boundaries\b(.*?)(?=^##\s+|^---\s*$|\Z)',text)
if not sm: die('Scope boundaries section is missing')
rows=re.findall(r'(?m)^Mutation scope:\s*(\{[^\r\n]*\})\s*$',sm.group(1))
if len(rows)!=1: die('expected exactly one Mutation scope line')
def unique_pairs(pairs):
 d={}
 for k,v in pairs:
  if k in d: raise ValueError('duplicate JSON key')
  d[k]=v
 return d
try: scope=json.loads(rows[0],object_pairs_hook=unique_pairs)
except (json.JSONDecodeError,ValueError): die('Mutation scope is not unique-key JSON')
if list(scope)!=['in','out'] or not all(isinstance(scope.get(k),list) for k in ('in','out')): die('Mutation scope keys must be exactly in, out')
for k in ('in','out'):
 if not all(pathok(x) for x in scope[k]) or len(scope[k])!=len(set(scope[k])) or scope[k]!=sorted(scope[k],key=lambda x:x.encode()): die(f'Mutation scope {k} paths must be unique sorted literals')
steps=re.findall(r'(?m)^- Step\s+([1-9][0-9]*):',text)
if len(steps)!=len(set(steps)): die('Step numbers are not unique')
rows=re.findall(rf'(?m)^- Step\s+{step}:.*\n  mutation-authority:\s*(\{{[^\r\n]*\}})\s*$',text)
if len(rows)!=1: die('requested Step must carry exactly one immediate mutation-authority line')
try: auth=json.loads(rows[0],object_pairs_hook=unique_pairs)
except (json.JSONDecodeError,ValueError): die('mutation-authority is not unique-key JSON')
if list(auth)!=['operation','source','destination']: die('mutation-authority keys/order must be operation, source, destination')
op,source,dest=auth['operation'],auth['source'],auth['destination']
if op not in {'replace','patch','delete','move'} or not pathok(source): die('invalid operation or source')
if (op=='move' and (not pathok(dest) or dest==source)) or (op!='move' and dest is not None): die('invalid destination')
if source not in scope['in'] or source in scope['out'] or (dest is not None and (dest not in scope['in'] or dest in scope['out'])): die('authority paths are outside Mutation scope')
binding={'schema':'implementaudit.phase-mutation-authority-binding.v1','claim_id':ids[0],'run_root':run_rel,'phase':phase_no,'step':step,'owner_source':owner,'baseline_ref':baseline,'operation':op,'source':source,'destination':dest,'mutation_scope':scope}
digest=hashlib.sha256(json.dumps(binding,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
print(json.dumps({'schema':'implementaudit.phase-mutation-authority.v1','phase':phase_no,'step':step,'run_root':run_rel,'operation':op,'source':source,'destination':dest,'mutation_scope':scope,'authority_binding_sha256':digest},separators=(',',':'),ensure_ascii=False))
PY
  authority_rc=$?
  [ "$authority_rc" -eq 0 ] || exit "$authority_rc"
  if [ "$reader_rc" -eq 0 ]; then
    PYTHONDONTWRITEBYTECODE=1 "${py[@]}" -B "$reader" --run-root "$run_root" --output "$phase_snapshot" \
      --native-guards --verify-current || exit 1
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
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

errors=0

err() {
  printf 'validate-phase: ERROR: %s\n' "$*" >&2
  errors=$((errors + 1))
}

# ---------------------------------------------------------------------------
# Marker checks (required transcript anchors)
# ---------------------------------------------------------------------------
for marker in \
  IMPLEMENTAUDIT_PHASE_START \
  IMPLEMENTAUDIT_PHASE_VERIFY \
  AGENTS_UPDATE_DECISION \
  CONTINUITY_DECISION \
  IMPLEMENTAUDIT_PHASE_DONE
do
  grep -q "$marker" "$phase_file" || err "missing marker: $marker"
done

# ---------------------------------------------------------------------------
# Inline field checks (must appear in the IMPLEMENTAUDIT_PHASE_START block)
# ---------------------------------------------------------------------------
for field in \
  "Run root:" \
  "Baseline ref:" \
  "Owner/source:" \
  "Task:" \
  "Type:"
do
  grep -qi "^${field}" "$phase_file" || err "missing field: $field"
done

# Depends on phases must be present (even if value is "none")
grep -qi "^Depends on phases:" "$phase_file" || err "missing field: Depends on phases"

# ---------------------------------------------------------------------------
# Section checks (## headings)
# ---------------------------------------------------------------------------
for section in \
  "Work" \
  "Current state excerpts" \
  "Acceptance criteria" \
  "Mandatory commands" \
  "Evidence required" \
  "Rollback" \
  "Maintenance notes"
do
  grep -qi "^## .*${section}" "$phase_file" || err "missing section: ## ${section}"
done

# Rollback / defer path section
grep -qi "^## Rollback" "$phase_file" || err "missing section: ## Rollback / defer path"

# Graphify / ActiveGraph / Markdown fallback status
grep -qi "Markdown fallback:" "$phase_file" || err "missing literal field \`Markdown fallback:\` (any value) - see the sidecar status block in templates/phase-goal.txt"

# ---------------------------------------------------------------------------
# Python checks: non-placeholder content validation
# ---------------------------------------------------------------------------
if command -v python >/dev/null 2>&1; then
  py_cmd=(python)
elif command -v python3 >/dev/null 2>&1; then
  py_cmd=(python3)
elif command -v py >/dev/null 2>&1; then
  py_cmd=(py -3)
else
  py_cmd=()
fi

if [ "${#py_cmd[@]}" -gt 0 ]; then
  # Validate one phase image. Keep legacy list and continuation rules distinct.
  "${py_cmd[@]}" - "$phase_file" <<'PY' || err "phase content validation failed"
import re, shlex, sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")

def die(message):
    sys.stderr.write("validate-phase: " + message + "\n")
    raise SystemExit(1)

def field(name):
    found = re.findall(rf"(?mi)^{re.escape(name)}:\s*(\S.*)$", text)
    if len(found) > 1:
        die(f"duplicate field: {name}")
    return found[0].strip() if found else None

def section_text(name):
    found = re.search(
        rf"(?ms)^##\s+{name}\b(.*?)(?=^##\s+|^---\s*$|\Z)", text)
    return found.group(1) if found else ""

SHARED_FIELD_NAMES = {
    "claim", "coverage", "capture", "range", "omission", "acceptance",
    "population_definition", "population_size", "examined_count",
    "enumeration_source",
}



lines = text.splitlines()
new_format = bool(re.search(r"(?mi)^##\s+Implementation steps", text))
PLACEHOLDERS = r"^\{\{|^tbd$|^todo$|^n/a$|^placeholder$|"

def section_items(name, continuation=True, free=False):
    items = []
    active = False
    boundary = r"\b" if name == "Work" or continuation and not free else ""
    for line in lines:
        value = line.strip()
        if re.match(r"^##\s+" + name + boundary, value, re.I):
            active = True
        elif active:
            if re.match(r"^##\s+", value) or (
                    (continuation or name == "Maintenance notes") and value == "---"):
                break
            if value.startswith("-"):
                items.append(value[1:].strip())
            elif items and value and continuation and (free or line[:1].isspace()):
                items[-1] += " " + value
    return [item for item in items if item] if free else items

def check_units():
    independence = field("unit_independence")
    change_class = field("change_class")


    unit_count = len(re.findall(
        r"(?mi)^\s*-\s+Unit\s+\d+\s*:", section_text("Work")))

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

    external_command = re.compile(
        r"(?i)\b(publish|release|deploy|docker\s+push|kubectl\s+apply|terraform\s+apply)\b")
    if change_class in {"reversible-local", "reversible-local-multi"} \
            and external_command.search(section_text("Mandatory commands")):
        die("reversible-local cannot authorize external mutation commands")

    if change_class in {"irreversible-external", "unknown"} and re.search(
            r"(?i)\b(per\s+batch|one\s+review\s+per\s+batch|amortiz\w*)\b", text):
        die("irreversible-external keeps full ceremony per unit")

def check_commands():
    PLACEHOLDER = re.compile(
        PLACEHOLDERS + r"command [0-9]",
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

    missing_expected = []
    items = [item for item in section_items("Mandatory commands")
             if item and not PLACEHOLDER.search(item)]
    for item in items:
        if not re.search(
                r"\b(expected|expects|exit 0|passes|pass|no errors|outputs?|"
                r"last ~?10 lines)\b", item, re.I):
            missing_expected.append(item)

    if not items:
        die('## Mandatory commands needs at least one non-placeholder `- <command>` list item (bare lines are not counted)')
    if missing_expected:
        die('## Mandatory commands items must include expected success shape; missing: ' + '; '.join(missing_expected[:3]))

    # #3: tag every new command with its tested property and scope. Authorization
    # is separate. A completely untagged legacy bank receives a warning.

    CONTROL_FIELDS = ("paraphrase_control", "inversion_control", "forbidden_instruction_phrases")
    COMMAND_FIELDS = SHARED_FIELD_NAMES.union(CONTROL_FIELDS, {"property", "scope"})


    def command_row(item):
        # Split outside quoted arguments. The old mini-loop uses an ASCII dash.
        for boundary in re.finditer(r"\s+[\u2014-]\s+(?=[\w -]+\s*[:=])|;\s*(?=(?:property|coverage)\s*[:=])", item, re.I):
            command = item[:boundary.start()]
            try:
                shlex.split(command)
            except ValueError:
                continue
            return command, shared_fields(item[boundary.end():], COMMAND_FIELDS)
        if re.search(r"\s[\u2014-]\s+property:", item, re.I):
            die("unresolved command quoting before evidence tags")
        return item, {}


    rows = {item: command_row(item) for item in items}
    mandatory_rows = [(item, rows[item][1]) for item in items]
    def bank(key, label, warning, required):
        tagged = [row for row in mandatory_rows if key in row[1]]
        if not tagged:
            print(f"validate-phase: WARNING legacy {warning} - new commands require {required}", file=sys.stderr)
        elif len(tagged) != len(items):
            missing = [i for i, fields in mandatory_rows if key not in fields]
            die(f"## Mandatory commands mixes {label} and untagged items; require {required}: " + "; ".join(missing[:3]))
        return tagged

    for item, fields in bank("property", "tagged", "spec", "property and scope"):
        if fields["property"].casefold() not in {"structural", "behavioral", "provenance"}:
            die("invalid evidence property tag (allowed: structural / behavioral / provenance; authorization is a separate gate, not a property): " + item)
        if not usable(fields.get("scope")):
            die("property-tagged command lacks `scope:` (what this check tests): " + item)

    for item, fields in mandatory_rows:
        require_coverage_shape(item, fields)
    covered = bank("coverage", "coverage-tagged", "coverage bank", "coverage: full|partial and a capture file")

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


    def captures_all_streams(match, command):
        if match.re is WHOLE_CAPTURE:
            if match.group("operator") == "&>":
                return True
            return bool(re.match(
                r"\s+2>&1(?=\s|;|\||$)", command[match.end():]))
        prefix = command[:match.start()]
        return bool(re.search(r"(?<!\S)2>&1\s*\|\s*$", prefix))


    def has_one_verification_producer(command, pipes):
        setup = PIPEFAIL.match(command)
        status = STATUS.search(command)
        if pipes and not (setup or status and status.start() >= pipes[-1].end()):
            die('preserve producer exit authority: enable set -o pipefail before the first pipe or immediately preserve ${PIPESTATUS[0]} as the exit verdict: ' + command)
        start = setup.end() if setup else 0
        end = status.start() if status else None
        working = command[start:end]
        background = re.search(r"(?<![>&])&(?![>&])", working)
        return not background and all(
            token not in working for token in (";", "&&", "||"))


    captures = set()
    for item, fields in covered:
        value = fields["coverage"].casefold()
        command = rows[item][0]
        # Mask literal punctuation for operator checks only. Always match
        # the capture target against the original bytes at the same offsets.
        syntax = re.sub(r"""(?<!\S)(?:'[^']*'|"[^"$\\\x60]*")(?=\s|$)""",
                         lambda m: re.sub(r"[|;>&]", "_", m[0]), command)
        capture_value = fields.get("capture", "")
        if not usable(capture_value):
            die('coverage-tagged mandatory command lacks a concrete `capture:` file: ' + item)
        if re.search(r"(?<!\S)\*>[ \t]*\S+", command):
            die('PowerShell `*>` requires explicit shell context; use the cross-shell `> capture 2>&1` form in phase rows: ' + item)
        target = capture_value.strip("'\"")
        key = re.sub(r"^(?:<run-root>/)?(?:\./)?", "", target)
        if key in captures:
            die("mandatory commands must not share a capture file")
        captures.add(key)
        matches = [m for pattern in (WHOLE_CAPTURE, TEE_CAPTURE)
                   for m in pattern.finditer(command)
                   if m["target"].strip("'\"") == target]
        if not matches:
            die("coverage: full requires whole capture; add whole-output capture redirection to the declared file: " + item)
        pipes = list(PIPELINE.finditer(syntax))
        window = WINDOW_EXCERPT.search(syntax)
        if window and pipes and not any(m.start() < window.start() for m in matches):
            die("whole capture must write the declared file before the truncating stage: " + item)
        capture = next((m for m in matches if captures_all_streams(m, command)), None)
        if not capture:
            die("whole capture must preserve both stdout and stderr in the declared file: " + item)
        if not has_one_verification_producer(syntax, pipes):
            die('a coverage-full row permits one verification producer, optional leading pipefail setup, and immediate PIPESTATUS exit propagation only: ' + item)
        # Bind the producer, before any filter. The run-root placeholder is data.
        tee = capture.re is TEE_CAPTURE
        redirects = 1 if tee or capture["operator"] == "&>" else 2
        prefix = command[:capture.start()]
        try:
            producer = PIPEFAIL.sub("", prefix)
            if tee:
                producer = re.sub(r"2>&1\s*\|\s*$", "", producer)
            producer = re.sub(r"^(?:time\s+(?:-p\s+)?(?:--\s+)?)*", "", producer)
            if re.match(r"!(?=\s|$)", producer):
                die("negation inverts the producer exit authority")
            words = shlex.split(producer)
            if not any(word and not re.match(r"[a-zA-Z_]\w*=", word) for word in words):
                die("full capture requires a verification producer")
            commented = shlex.split(command, comments=True) != shlex.split(command)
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

    free_text = []
    for item, fields in mandatory_rows:
        if fields.get("property", "").casefold() != "behavioral":
            continue
        acceptance = fields.get("acceptance", "").casefold()
        if not acceptance:
            die('missing `acceptance:`: ' + item)
        if acceptance not in {"free-text", "non-textual"}:
            die('bad `acceptance:`: ' + item)
        if acceptance == "free-text":
            free_text.append((item, fields))
    for field in CONTROL_FIELDS:
        missing = [item for item, fields in free_text if not usable(fields.get(field))]
        if missing:
            sys.stderr.write(
                f"validate-phase: missing `{field}:`: "
                + "; ".join(missing[:3]) + "\n")
            raise SystemExit(1)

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
for section, placeholders in (
    ("Acceptance criteria", r"criterion [0-9]|work bullet|command [0-9]|evidence [0-9]|why one sentence|one.?line.?task"),
    ("Current state excerpts", "current state"),
    ("Evidence required", "evidence [0-9]"),
    ("Maintenance notes", "maintenance note"),
):
    if not any(item and not re.search(PLACEHOLDERS + placeholders, item, re.I)
               for item in section_items(section, continuation=False)):
        print(f"validate-phase: ## {section} needs at least one non-placeholder list item", file=sys.stderr)
        failed = True
for check in (check_units, check_commands, check_steps):
    try:
        check()
    except SystemExit as exc:
        if exc.code:
            failed = True
sys.exit(failed)
PY

fi

# ---------------------------------------------------------------------------
# Final verdict
# ---------------------------------------------------------------------------
if (( errors > 0 )); then
  printf 'validate-phase: %d error(s); see templates/phase-goal.txt in the skill directory for the canonical filled shape\n' "$errors" >&2
  exit 1
fi

budget="$(sed -nE 's/^Scarce resource budget:[[:space:]]*(.*[^[:space:]])?[[:space:]]*$/\1/p' "$phase_file")"
if [ -n "$budget" ] && [ "$budget" != "none" ]; then
  phase_field() {
    local name="$1" values
    values="$(sed -nE "s/^${name}:[[:space:]]*(.*[^[:space:]])?[[:space:]]*$/\\1/p" "$phase_file")"
    [ "$(printf '%s\n' "$values" | sed '/^$/d' | wc -l)" -eq 1 ] || fail "non-none budget requires one ${name}"
    values="$(printf '%s\n' "$values" | sed '/^$/d')"
    [ "$values" != "none" ] || fail "non-none scarce budget requires ${name}"
    printf '%s\n' "$values"
  }
  rehearsal="$(phase_field 'Rehearsal receipt')"
  launch="$(phase_field 'Rehearsal launch')"
  producer_stub="$(phase_field 'Rehearsal producer stub')"
  for field in 'Rehearsal command hash' 'Rehearsal terminal artifact' 'Rehearsal environment keys'; do phase_field "$field" >/dev/null; done
  IMPLEMENTAUDIT_REHEARSAL_PRODUCER_STUB="$producer_stub" \
    "$script_dir/check-authorization-binding.sh" --phase "$phase_file" --rehearsal "$rehearsal" --launch "$launch" ||
    fail "rehearsal failed; repair manually and re-run"
fi

printf 'validate-phase: ok\n'
