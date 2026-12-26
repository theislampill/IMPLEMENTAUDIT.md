#!/usr/bin/env bash
set -euo pipefail
# Exchange names and text with Git and Python as UTF-8, also on Windows.
export PYTHONUTF8=1


fail() { printf 'check-closure-surface: %s\n' "$*" >&2; exit 1; }

# The disposition supervisor can make both closing reads of the native pair
# itself, around this process. It asks for that with a private request. A set
# value counts, also an empty one. Take it before any other owner starts. It
# has no role in another mode and never gets an ordinary result.
unset closing_request
closing_request="${IMPLEMENTAUDIT_CLOSING_PAIR+set:$IMPLEMENTAUDIT_CLOSING_PAIR}"
unset IMPLEMENTAUDIT_CLOSING_PAIR
export -n closing_request
if [ -n "$closing_request" ]; then
  [[ "$closing_request" =~ ^set:[0123456789abcdef]{32}$ && "${1:-}" != -* ]] || fail "unsupported closing request"
fi

py_cmd=()
ensure_python() {
  [ "${#py_cmd[@]}" -eq 0 ] || return 0
  if command -v python >/dev/null 2>&1; then py_cmd=(python)
  elif command -v python3 >/dev/null 2>&1; then py_cmd=(python3)
  elif command -v py >/dev/null 2>&1; then py_cmd=(py -3)
  else fail "python, python3, or py -3 is required for structured closure validation"
  fi
}

record_syntax() {
  cat <<'PY'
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
# END generated record syntax

def quoted(value):
    if isinstance(value,str) and ("\0" in value or "\\x" in value):
        return value.replace("\\","\\\\").replace("\0","\\x00")
    return value

def git_bash():
    bash = r"C:\Program Files\Git\bin\bash.exe"
    if not Path(bash).is_file():
        raise ValueError(r"this check starts the Bash of Git for Windows from C:\Program Files\Git; install Git for Windows in that default folder")
    return bash

def substantive(value):
    return bool(re.search(r"[^\s\x00-\x1f\x7f-\x9f]",value))

def invalid_assignment(values):
    # A serialized scalar must stay one value for the logical-line reader.
    return any(any(c in value for c in "\0\r\n\v\f\x1c\x1d\x1e\x85\u2028\u2029") for value in values.values())

def diagnostic(message):
    try:
        print(message)
    except UnicodeEncodeError:
        # Keep surrogateescaped input bytes. Only unpaired non-byte surrogates
        # need a printable fallback.
        raw = "".join(c if not 0xd800<=ord(c)<=0xdfff or 0xdc80<=ord(c)<=0xdcff
                      else ascii(c)[1:-1] for c in message)
        sys.stdout.buffer.write(raw.encode("utf-8","surrogateescape")+b"\n")

PY
}

if [ "${1:-}" = --residual-routing ]; then
  shift; [ "$#" -gt 0 ] || fail "--residual-routing requires one or more STATE ledgers"
  ensure_python
  { record_syntax; cat <<'PY'
import pathlib, re, sys
allowed = {"unresolved", "deferred", "transferred", "owner-assigned", "risk-accepted", "validated-resolved", "SUPERSEDED_BY_CONCURRENT_MUTATION"}
seen = {}
for name in sys.argv[1:]:
    path = pathlib.Path(name)
    if not path.is_file():
        raise SystemExit(f"check-closure-surface: residual ledger not found: {name}")
    run = str(path.resolve())
    for line in live_lines(path.read_text(encoding="utf-8-sig")):
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]]
        if len(cells) == 5 and cells[1] == "yes" and cells[2] in allowed:
            seen.setdefault(cells[0], []).append((run, cells[3]))
for identity, rows in seen.items():
    if len({run for run, _ in rows}) < 2:
        continue
    refs = [ref for _, ref in rows]
    if not any(re.search(r"(?:issue )?#\d+|/issues/\d+|tracker:[^ ]", ref, re.I) or re.fullmatch(r"owner-refusal:.+", ref, re.I) for ref in refs):
        raise SystemExit(f"check-closure-surface: repeated residual '{quoted(identity)}' has no durable tracker or owner refusal")
print("check-closure-surface: residual routing ok")
PY
  } | "${py_cmd[@]}" - "$@"
  exit $?
fi

if [ "${1:-}" = --automatic-effects ]; then
  shift
  [ "$#" -eq 4 ] \
    || fail "--automatic-effects requires <repo-root> <event> <ref> <mutation-plan>"
  effect_root="$1"; effect_event="$2"; effect_ref="$3"; effect_plan="$4"
  [ -d "$effect_root" ] || fail "automatic-effect repo root not found: $effect_root"
  [ -f "$effect_plan" ] || fail "automatic-effect mutation plan not found: $effect_plan"
  ensure_python
  "${py_cmd[@]}" - "$effect_root" "$effect_event" "$effect_ref" "$effect_plan" <<'PY'
import fnmatch
import pathlib
import re
import sys


root = pathlib.Path(sys.argv[1]).resolve()
event = sys.argv[2]
ref = sys.argv[3]
if ref.startswith("refs/heads/"):
    ref = ref[len("refs/heads/"):]
plan = pathlib.Path(sys.argv[4]).resolve()
workflow_root = root / ".github" / "workflows"
if event != "push" or not ref:
    raise SystemExit("check-closure-surface: automatic-effect preflight requires push and a nonempty branch ref")


def quoted(value):
    if isinstance(value,str) and ("\0" in value or "\\x" in value):
        return value.replace("\\","\\\\").replace("\0","\\x00")
    return value

def die(message):
    raise SystemExit(f"check-closure-surface: {message}")


def uncomment(line):
    quote = None
    result = []
    for char in line:
        if char in {"'", '"'}:
            if quote == char:
                quote = None
            elif quote is None:
                quote = char
        if char == "#" and quote is None:
            break
        result.append(char)
    return "".join(result).rstrip()


def scalar(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


key_pattern = re.compile(r'(?:(?:"([^"]*)")|(?:\'([^\']*)\')|([A-Za-z0-9_-]+))\s*:\s*(.*)')


def mapping_entry(text):
    match = key_pattern.fullmatch(text)
    if not match:
        return None
    key = next(group for group in match.groups()[:3] if group is not None)
    return key, match.group(4)


def unsupported_collection_scalar(value):
    value = value.strip()
    if value.startswith(("*", "&", "!!", "!<")):
        return True
    if re.match(r"^![^\s]*\s+", value):
        return True
    return re.fullmatch(r"[|>](?:[1-9][+-]?|[+-][1-9]?)?", value) is not None


def reject_unsupported_collection_scalar(value, label):
    if not unsupported_collection_scalar(value):
        return
    if label in {"branches", "branches-ignore"}:
        die("unsupported aliased/tagged/block branch-filter scalar")
    die("unsupported YAML trigger scalar")


def inline_list(value, label):
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        items = []
        buffer = []
        quote = None
        for char in value[1:-1]:
            if char in {"'", '"'}:
                if quote == char:
                    quote = None
                elif quote is None:
                    quote = char
            if char == "," and quote is None:
                item = "".join(buffer).strip()
                reject_unsupported_collection_scalar(item, label)
                item = scalar(item)
                if item:
                    items.append(item)
                buffer = []
            else:
                buffer.append(char)
        if quote is not None:
            die("unterminated quote in inline YAML list")
        item = "".join(buffer).strip()
        reject_unsupported_collection_scalar(item, label)
        item = scalar(item)
        if item:
            items.append(item)
        return items
    if value.startswith("[") or value.endswith("]"):
        die("malformed inline YAML list")
    if value.startswith(("{", "*", "&", "!")) or "," in value:
        die("unsupported YAML trigger scalar")
    return [scalar(value)] if value else []


def pattern_matches(patterns, branch):
    matched = False
    for pattern in patterns:
        negative = pattern.startswith("!")
        candidate = pattern[1:] if negative else pattern
        if fnmatch.fnmatchcase(branch, candidate):
            matched = not negative
    return matched


def yaml_nodes(path):
    raw_lines = path.read_text(encoding="utf-8").splitlines()
    nodes = []
    for number, line in enumerate(raw_lines, 1):
        prefix = line[:len(line) - len(line.lstrip())]
        if "\t" in prefix:
            die(f"workflow YAML uses tab indentation: {path}:{number}")
        text = uncomment(line).strip()
        if text and text != "---":
            nodes.append((len(prefix), text, number))
    return nodes


def child_block(nodes, index, parent_indent):
    result = []
    for node in nodes[index + 1:]:
        if node[0] <= parent_indent:
            break
        result.append(node)
    return result


def direct_mapping(nodes, label):
    if not nodes:
        return {}
    direct_indent = min(node[0] for node in nodes)
    entries = {}
    for index, (indent, text, number) in enumerate(nodes):
        if indent != direct_indent:
            continue
        parsed = mapping_entry(text)
        if parsed is None:
            die(f"malformed {label} mapping at line {number}: {quoted(text)}")
        key, value = parsed
        if key in entries:
            die(f"duplicate {label} key '{quoted(key)}'")
        entries[key] = (value, index, indent)
    return entries


def sequence_values(nodes, label):
    if not nodes:
        return []
    direct_indent = min(node[0] for node in nodes)
    values = []
    for indent, text, number in nodes:
        if indent != direct_indent:
            continue
        match = re.fullmatch(r"-\s*(.+)", text)
        if not match:
            die(f"malformed {label} sequence at line {number}: {quoted(text)}")
        value = match.group(1).strip()
        reject_unsupported_collection_scalar(value, label)
        values.append(scalar(value))
    return values


def list_value(nodes, entry, label):
    value, index, indent = entry
    if value:
        return inline_list(value, label)
    return sequence_values(child_block(nodes, index, indent), label)


def top_mapping(nodes, path):
    top = [node for node in nodes if node[0] == 0]
    entries = {}
    for node in top:
        parsed = mapping_entry(node[1])
        if parsed is None:
            die(f"malformed top-level workflow mapping: {path}:{node[2]}")
        key, value = parsed
        if key in entries:
            die(f"duplicate top-level workflow key '{quoted(key)}': {path}")
        entries[key] = (value, nodes.index(node), node[0])
    return entries


def trigger_matches(path, nodes):
    top = top_mapping(nodes, path)
    if "on" not in top:
        die(f"workflow has no top-level on mapping: {path}")
    on_value, on_index, on_indent = top["on"]
    if on_value:
        if on_value.startswith("{"):
            die(f"workflow trigger cannot be statically resolved: {path}")
        return event in inline_list(on_value, "trigger")

    block = child_block(nodes, on_index, on_indent)
    events = direct_mapping(block, "on")
    if event not in events:
        return False
    event_value, event_index, event_indent = events[event]
    if event_value and event_value not in {"{}", "null", "~"}:
        die(f"workflow {event} trigger cannot be statically resolved: {path}")

    event_block = child_block(block, event_index, event_indent)
    filters = direct_mapping(event_block, event)
    branch_filters = any(key in filters for key in {"branches", "branches-ignore"})
    tag_filters = any(key in filters for key in {"tags", "tags-ignore"})
    if tag_filters and not branch_filters:
        return False
    branches = list_value(event_block, filters["branches"], "branches") if "branches" in filters else None
    branches_ignore = list_value(event_block, filters["branches-ignore"], "branches-ignore") if "branches-ignore" in filters else []
    if branches is not None and (not branches or not pattern_matches(branches, ref)):
        return False
    if branches_ignore and pattern_matches(branches_ignore, ref):
        return False
    return True


def step_uses(nodes, path):
    top = top_mapping(nodes, path)
    if "jobs" not in top:
        return []
    jobs_value, jobs_index, jobs_indent = top["jobs"]
    if jobs_value:
        die(f"inline jobs mapping cannot be statically resolved: {path}")
    jobs_block = child_block(nodes, jobs_index, jobs_indent)
    jobs = direct_mapping(jobs_block, "jobs")
    uses = []
    for job, (job_value, job_index, job_indent) in jobs.items():
        if job_value:
            die(f"inline job mapping cannot be statically resolved: {path}:{quoted(job)}")
        job_block = child_block(jobs_block, job_index, job_indent)
        properties = direct_mapping(job_block, f"job {quoted(job)}")
        if "steps" not in properties:
            continue
        steps_value, steps_index, steps_indent = properties["steps"]
        if steps_value:
            die(f"inline steps cannot be statically resolved: {path}:{quoted(job)}")
        steps_block = child_block(job_block, steps_index, steps_indent)
        if not steps_block:
            continue
        step_indent = min(node[0] for node in steps_block)
        step_starts = [index for index, node in enumerate(steps_block) if node[0] == step_indent]
        for position, start in enumerate(step_starts):
            indent, text, number = steps_block[start]
            if not text.startswith("-"):
                die(f"malformed steps sequence at {path}:{number}")
            end = step_starts[position + 1] if position + 1 < len(step_starts) else len(steps_block)
            step_nodes = steps_block[start:end]
            remainder = text[1:].strip()
            fields = {}
            if remainder:
                parsed = mapping_entry(remainder)
                if parsed is None:
                    die(f"malformed step mapping at {path}:{number}")
                fields[parsed[0]] = parsed[1]
            child_nodes = step_nodes[1:]
            if child_nodes:
                for key, entry in direct_mapping(child_nodes, "step").items():
                    if key in fields:
                        die(f"duplicate step key '{quoted(key)}' at {path}:{number}")
                    fields[key] = entry[0]
            if "uses" in fields:
                raw_value = fields["uses"].strip()
                if raw_value.startswith(("*", "&", "!", "|", ">")):
                    die(f"unsupported aliased/tagged/block uses scalar at {path}:{number}")
                value = scalar(raw_value)
                if not value:
                    die(f"empty uses value at {path}:{number}")
                uses.append(value)
    return uses


def direct_effects(path, relative, nodes):
    effects = {f"workflow-run:{relative}"}
    if any(value.lower().startswith("actions/deploy-pages@") for value in step_uses(nodes, path)):
        effects.add("deployment:github-pages")
    return effects


workflows = []
effects = set()
for directory in (root / ".github", workflow_root):
    if directory.is_symlink():
        die(f"workflow directory must not be a symlink: {directory}")
if workflow_root.exists() and not workflow_root.is_dir():
    die(f"workflow path is not a directory: {workflow_root}")
if workflow_root.is_dir():
    for path in sorted(workflow_root.iterdir()):
        if path.suffix.lower() not in {".yml", ".yaml"}:
            continue
        if path.is_symlink():
            die(f"workflow must be a non-symlink regular file: {path}")
        if not path.is_file():
            die(f"workflow must be a regular file: {path}")
        try:
            resolved = path.resolve(strict=True)
            resolved.relative_to(root)
        except (OSError, ValueError):
            die(f"workflow escapes the canonical repository root: {path}")
        nodes = yaml_nodes(path)
        if trigger_matches(path, nodes):
            relative = path.relative_to(root).as_posix()
            workflows.append(relative)
            effects.update(direct_effects(path, relative, nodes))

plan_lines = plan.read_text(encoding="utf-8").splitlines()
records = [line for line in plan_lines if line.startswith("automatic-effect-preflight:")]
if len(records) != 1:
    if effects:
        die("automatic-effect-preflight record missing for matching workflow effects")
    die("automatic-effect-preflight trigger read missing")

segments = records[0].split("|")
segments[0] = segments[0][len("automatic-effect-preflight:"):]
fields = {}
order = []
for segment in segments:
    if ":" not in segment:
        die("automatic-effect-preflight has a malformed field")
    key, value = segment.split(":", 1)
    key, value = key.strip(), value.strip()
    if key in fields:
        die(f"automatic-effect-preflight has duplicate field '{quoted(key)}'")
    fields[key] = value
    order.append(key)
expected_order = ["event", "ref", "workflows", "effects", "post-state-readback", "excluded-outcomes"]
if order != expected_order:
    die("automatic-effect-preflight fields must use canonical order")
if fields["event"] != event or fields["ref"] != ref:
    die("automatic-effect-preflight event/ref does not match the authorized mutation")

expected_workflows = ",".join(sorted(workflows)) if workflows else "none"
expected_effects = ",".join(sorted(effects)) if effects else "none"
if fields["workflows"] != expected_workflows:
    die(f"automatic-effect-preflight workflows mismatch (expected {expected_workflows})")
if fields["effects"] != expected_effects:
    die(f"automatic-effect-preflight effects mismatch (expected {expected_effects})")

readbacks = {"workflow-runs@pushed-sha"} if workflows else set()
if any(effect.startswith("deployment:") for effect in effects):
    readbacks.add("deployments@pushed-sha")
expected_readback = ",".join(sorted(readbacks)) if readbacks else "trigger-read-only"
if fields["post-state-readback"] != expected_readback:
    die(f"automatic-effect-preflight readback mismatch (expected {expected_readback})")
excluded = fields["excluded-outcomes"].lower()
if not excluded:
    die("automatic-effect-preflight excluded-outcomes must be nonempty")
if any(effect.startswith("deployment:") for effect in effects) and "deployment" in excluded:
    die("automatic-effect-preflight excludes a configured deployment effect")
if any(effect.startswith("workflow-run:") for effect in effects) and re.search(r"(?:no|without)[ -]+workflow[ -]+run", excluded):
    die("automatic-effect-preflight excludes a configured workflow-run effect")
if effects and re.search(r"(?:no|without)[ -]+automatic[ -]+effects?", excluded):
    die("automatic-effect-preflight excludes configured automatic effects")
if any(effect.lower() in {item.strip() for item in excluded.split(",")} for effect in effects):
    die("automatic-effect-preflight excludes a configured automatic effect")
print("check-closure-surface: automatic effects ok")
PY
  exit $?
fi

file="${1:-}"
[ -f "$file" ] || fail "record file not found: ${file:-<none>}"
shift
impact_set=""
closure_evidence=()
selected_state=""
selected_roadmap=""
superseded_plans=()
steer_dir=""
plan_cycle_records=()
while [ "$#" -gt 0 ]; do
  case "$1" in
    --impact-set)
      [ "$#" -ge 2 ] || fail "--impact-set requires a file"
      impact_set="$2"; shift 2 ;;
    --closure-evidence)
      [ "$#" -ge 2 ] || fail "--closure-evidence requires a file"
      closure_evidence+=("$2"); shift 2 ;;
    --state-file)
      [ "$#" -ge 2 ] && [ -z "$selected_state" ] || fail "--state-file requires one selected STATE"
      selected_state="$2"; shift 2 ;;
    --roadmap-file)
      [ "$#" -ge 2 ] && [ -n "$2" ] && [ -z "$selected_roadmap" ] || fail "--roadmap-file requires one selected ROADMAP"
      selected_roadmap="$2"; shift 2 ;;
    --superseded-plan)
      [ "$#" -ge 2 ] || fail "--superseded-plan requires a file"
      superseded_plans+=("$2"); shift 2 ;;
    --steer-dir)
      [ "$#" -ge 2 ] || fail "--steer-dir requires a directory"
      steer_dir="$2"; shift 2 ;;
    --plan-cycle-record)
      [ "$#" -ge 2 ] || fail "--plan-cycle-record requires a file"
      plan_cycle_records+=("$2"); shift 2 ;;
    *) fail "unknown argument: $1" ;;
  esac
done

# Claims and blockers are live records. Operation transcripts, commit
# blocks and raw pending-evidence checks retain their own input grammar.
# In the report itself a complete record line also counts in a code block
# that is not labelled example. The process search keeps its wider view.
live_record() { # [kill|report]
  LC_ALL=C awk -v kill="$([ "${1:-}" != kill ] || echo 1)" -v report="$([ "${1:-}" != report ] || echo 1)" '
    function unpad(v) {
      sub(/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+/, "", v)
      sub(/([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+$/, "", v)
      return v
    }
    function invalid_utf8(s) {
      if (s !~ /[\200-\377]/) return 0
      # Consume only complete shortest-form scalars, excluding surrogates.
      gsub(/[\302-\337][\200-\277]|(\340[\240-\277]|[\341-\354\356\357][\200-\277]|\355[\200-\237])[\200-\277]|(\360[\220-\277]|[\361-\363][\200-\277]|\364[\200-\217])[\200-\277][\200-\277]/,"",s)
      return s ~ /[\200-\377]/
    }
    # A fence may follow one list marker. Backticks that close again on
    # their own line are inline code and open nothing.
    function opener(s) {
      if (!kill) sub(/^([-*+]|[0-9]+[.])[ \t]*/,"",s)
      if (!match(s,/^(````*|~~~~*)/)) return ""
      info=substr(s,RLENGTH+1)
      if (!kill && s~/^`/ && info~/`/) return ""
      return substr(s,1,RLENGTH)
    }
    function record(s) {
      if (s~/^[ \t]*((AUDIT_START_ANCHOR|AUDIT_VERIFY_ANCHOR|REANCHOR_DISPOSITION|REANCHOR_EVIDENCE|equivalent_config_attempts|stochasticity_budget|stochasticity_budget_anchor|stochasticity_budget_path|terminal_qualification)[ \t]*:|re_verified[ \t]*\/[ \t]*\([ \t]*re_verified[ \t]*[+][ \t]*trust_prior[ \t]*\)[ \t]*=)[ \t]*[^ \t]/) return 1
      return tolower(s)~/^[ \t]*(claim|blocker|resource-exhausted|residual|reanchor-finding|external-mutation-record|external-authorization-grant|external-evidence|artifact-identity|collision-receipt|publication-identity|mutation-return)[ \t]*:.*[|][ \t]*[a-z][a-z0-9_ -]*:[ \t]*[^ \t]/
    }
    function emit(raw, s, i) {
      s=unpad(raw)
      if (f!="") {
        if (index(s,f)==1 && s~/^(````*|~~~~*)$/) {
          if (kill && !example) print raw
          f="";pending=""
        } else if (kill && example) pending=pending raw "\n"
        else if (kill) print raw
        else if (report && !example) {
          for (i=indent;i>0 && raw~/^[ \t]/;i--) raw=substr(raw,2)
          if (record(raw)) print raw
        }
        return
      }
      if ((f=opener(s))!="") {
        example=tolower(unpad(info))=="example"
        indent=index(raw,f)-1
        if (!kill) return
        if (example) {pending=raw "\n";return}
      }
      print raw
    }
    {
      if (invalid_utf8($0)) {print "check-closure-surface: invalid UTF-8 input" > "/dev/stderr";exit 1}
      if (NR==1) sub(/^\357\273\277/,"")
      sub(/\r$/,"")
      n=split($0,parts,/\r|\013|\014|[\034-\036]|\302\205|\342\200[\250\251]/)
      if(!n)emit("")
      for(i=1;i<=n;i++)emit(parts[i])
    }
    END {printf "%s",pending}
  '
}
views="$(mktemp -d)" || fail "cannot allocate closure views"
trap 'rm -f -- "$views"/{live,keys,jobs,budget,plan,unchecked,steer,report,state,decisions,claims,identity,obligations} "$views"/old.[0-9]*; rm -d -- "$views"' EXIT
live=$views/live
# Keep the original path for relative dependencies, physical identity and
# custody checks. All projections, including the final reader, use this copy.
report_source=$views/report
cat < "$file" > "$report_source" || fail "cannot read closure records"
live_record report < "$report_source" > "$live" || fail "cannot read closure records"

# #78 blocker rows are prospective and coexist with legacy claim-only records.
# Scope and still-runnable work are always explicit. A negative-capability
# assertion needs two case-normalized method identities, distinct method
# classes, and evidence bound to every method. Repeating or merely renaming a
# probe never manufactures confidence.
record_pad=$'([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)'
# Validate live rows once. Hand structured reads to their existing owners.
checks="$(CHECK_CLAIMS="$views/claims" CHECK_DECISIONS="$views/decisions" CHECK_JOBS="$views/jobs" LC_ALL=C awk -F"|" '
  function fold(s) {gsub(/\304[\260\261]/,"i",s);gsub(/\305\277/,"s",s);return tolower(s)}
  function shown(v) {
      if (index(v,"\000") || index(v,"\\x")) {
        gsub(/\\/,"&&",v)
        gsub(/\000/,"\\x00",v)
      }
      return v
    }
  function bad(reason) { failed=1; print "check-closure-surface: " id reason > "/dev/stderr"; exit 1 }
  function substantive(v) {
    gsub(/[\000-\040\177]|\302[\200-\240]|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200/,"",v)
    return length(v)>0
  }
  function need(k) { if (!substantive(f[k]) || f[k]=="none") bad("requires " k) }
  function owned(kind,k) {
    if(kind=="claim")return k~/^(claim|surface|status|evidence-surface|coverage|range|omission|capture|evidence)$/
    if(k~/^(probe_evidence|terminal|blocker)$/)return 1
    if(kind=="resource-exhausted")return k~/^(resource-exhausted|class|reported_reset|backoff_probe_at|next_probe_at|capacity_probe)$/
    return k~/^(blocked_scope|unblocked_work|justification|negative-capability|probe_methods|falsification_attempted|next_probe_or_abandon)$/
  }
  function utc(v) {
    gsub(/[0-9]/,"0",v)
    return v=="0000-00-00T00:00:00Z"
  }
  BEGIN {
    n=split("source generated-artifact package installed-payload running-local-service deployed-service api user-visible publication",names," ")
    for(i=1;i<=n;i++)rank[names[i]]=i
  }
  /^publication-identity:/ {publication=1}
  fold($0)~/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*(claim|resource-exhausted|blocker)([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*:/ {
    id=""
    if ($0!~/^(claim|resource-exhausted|blocker):/) bad("malformed record key: " shown($1))
    for(k in f)delete f[k]
    split($1,a,":"); kind=a[1]; projection=""
    for(i=1;i<=NF;i++) {
      at=index($i,":")
      if (at && index(substr($i,at+1),"\000")) bad(kind " field " shown(substr($i,1,at-1)) " contains NUL")
    }
    for(i=1;i<=NF;i++) {
      part=$i
      sub(/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+/,"",part)
      at=index(part,":")
      if (kind=="claim" && fold(part)~/^coverage([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*[:=]/ && part!~/^coverage:/) bad("malformed coverage field; use coverage: full|partial")
      if (!at)continue
      raw=substr(part,1,at-1)
      k=fold(raw)
      sub(/([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+$/,"",k)
      if(!owned(kind,k))continue
      if(raw!=k)bad("malformed " k " field")
      if(k in f)bad("duplicate " k " field")
      if(kind=="blocker" && substr(part,at+1)!~/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)/)bad("malformed blocker field " k)
      f[k]=substr(part,at+1)
      gsub(/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+|([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+$/,"",f[k])
      # Record values before optional lookups create absent fields. Each
      # comes from one pipe-delimited cell, so no value contains a pipe.
      if(kind=="claim")projection=projection k ":" f[k] "|"
    }
    if(kind=="claim")print projection > ENVIRON["CHECK_CLAIMS"]
    print $0 > ENVIRON["CHECK_DECISIONS"]
    if (!substantive(f[kind]))bad(kind " row has no identity")
    id=kind " " shown(f[kind]) ": "
    if(kind=="resource-exhausted") {
      if(f["class"]!="transport-infrastructure")bad("class must be transport-infrastructure")
      if(f["blocker"]!=kind)bad("blocker must be resource-exhausted")
      reset=substr(f["reported_reset"],1,20); backoff=f["backoff_probe_at"]
      if(!utc(reset) || substr(f["reported_reset"],21)!=" ADVISORY")bad("reported_reset must be canonical UTC and labelled ADVISORY")
      if(!utc(backoff))bad("invalid backoff_probe_at")
      if(f["next_probe_at"]!=(backoff<reset?backoff:reset))bad("next_probe_at must equal min(reported_reset, backoff_probe_at)")
      need("probe_evidence")
      pair=f["capacity_probe"] ":" f["terminal"]
      if(pair!="succeeded:resumed" && pair!="failed:blocked")bad("completed capacity probe must govern resumption")
    } else if(kind=="blocker") {
      if(!substantive(f["blocked_scope"]) || !substantive(f["unblocked_work"]))bad("requires blocked_scope and unblocked_work")
      if(f["unblocked_work"]=="none")need("justification")
      if(f["negative-capability"]=="true") {
        need("probe_methods");need("probe_evidence");need("falsification_attempted")
        print "probe|" f[kind] "|" f["probe_methods"] "|" f["probe_evidence"] > ENVIRON["CHECK_JOBS"]
      } else if(f["negative-capability"]!="" && f["negative-capability"]!="false")bad("negative-capability must be true or false")
      if(f["terminal"]=="blocked-non-verdict")need("next_probe_or_abandon")
    } else {
      rows++
      if(seen[f[kind]]++)bad("duplicate Claim-ID")
      status=f["status"];surface=f["surface"];level=f["evidence-surface"]
      if(surface=="publication")publication=1
      if(!(surface in rank))bad("unknown required surface " shown(surface))
      if(status!~/^(verified|failed|unverified|not-applicable)$/)bad("invalid verification status " shown(status))
      if("coverage" in f) {
        covered++
        if(f["coverage"]=="partial") {
          if(!substantive(f["range"]) || !substantive(f["omission"]))bad("partial coverage requires range and omission")
          if(status=="verified")bad("partial coverage cannot support verified closure")
        } else if(f["coverage"]=="full") {
          if(fold($0)~/warning:([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*truncated output/)bad("truncation marker contradicts coverage full")
          if("capture" in f && !substantive(f["capture"]))bad("empty capture locator")
          if(f["capture"]!="" || f["evidence"]!="")print "capture|" f["capture"] "|" f["evidence"] > ENVIRON["CHECK_JOBS"]
        } else bad("invalid coverage (expected full or partial)")
      }
      if(status=="verified") {
        if(level=="")bad("verified with no evidence-surface")
        if(!(level in rank))bad("unknown evidence-surface " shown(level))
        if(rank[level]<rank[surface])bad("layer promotion: lower-layer evidence")
      }
    }
  }
  END {
    if(failed)exit 1
    id=""
    if(!rows)bad("no closure claim rows found")
    if(covered && covered!=rows)bad("closure record mixes coverage-tagged and untagged claim rows")
    print "rows|" (publication+0) "|" rows
  }
' < "$live")" || exit 1
rows="${checks##*|}"
if [ -s "$views/jobs" ]; then
  ensure_python
  "${py_cmd[@]}" -c "$(cat <<'PY'
from pathlib import Path
import os, re, sys
base = Path(sys.argv[1]).resolve().parent

def quoted(value):
    if isinstance(value,str) and ("\0" in value or "\\x" in value):
        return value.replace("\\","\\\\").replace("\0","\\x00")
    return value

def capture(value,required):
    if not value:return
    if value.startswith(chr(96)) and value.endswith(chr(96)):value=value[1:-1]
    if os.name=="nt":value=re.sub(r"^/([A-Za-z])(?=/)",r"\1:",value)
    path = Path(value)
    if not path.is_absolute():path = base / path
    try:
        local = "://" not in value and path.is_file()
    except (OSError,ValueError):
        local = False
    if not local:
        if required:raise ValueError("capture must name an available local regular file")
        return  # Legacy evidence may be prose or an external identifier.
    with path.open("rb") as stream:
        if any(re.search(rb"warning:"+rb"(?:\s|\x1f|\xc2\xa0|\xe1\x9a\x80|\xe2\x80[\x80-\x8a\xaf]|\xe2\x81\x9f|\xe3\x80\x80)"+rb"*truncated output",line,re.I) for line in stream):
            raise ValueError("truncation marker in cited capture contradicts coverage full")

def substantive(value):
    return bool(re.search(r"[^\s\x00-\x1f\x7f-\x9f]",value))

def probes(names,proof):
    methods = [v.strip().casefold() for v in names.split(",")]
    entries = proof.split(";")
    if len(set(methods))!=len(methods) or len(methods)<2 or not all(map(substantive,methods)):
        raise ValueError("requires at least two nonempty probe methods distinct after case normalization")
    if len(entries)!=len(methods):
        raise ValueError("probe evidence must bind exactly one entry to every method")
    classes,values = set(),set()
    for name,entry in zip(methods,entries):
        m = re.fullmatch(r"([^:;=]+)::([a-z0-9][a-z0-9-]*)=>(.+)",entry.strip())
        if not m or not substantive(m[3]) or m[1].strip().casefold()!=name:
            raise ValueError("probe evidence requires method::method-class=>evidence in probe_methods order")
        classes.add(m[2])
        values.add(m[3].strip().casefold())
    if len(classes)!=len(methods) or len(values)!=len(methods) or values & {"","none"}:
        raise ValueError("probe method classes and evidence must be distinct and checkable")

for line in sys.stdin.buffer:
    job,*args=line.decode("utf-8").rstrip("\r\n").split("|")
    try:
        if job=="probe":probes(*args[1:])
        elif job=="capture":
            capture(args[0],True)
            capture(args[1],False)
        elif job!="rows":raise ValueError("unexpected validation request")
    except (OSError,ValueError) as exc:
        label="blocker "+quoted(args[0])+": " if job=="probe" else ""
        raise SystemExit(f"check-closure-surface: {label}{exc}")
PY
)" "$file" < "$views/jobs"
fi

# Project structured declarations separately from literal operation blocks.
closure_python() {
  ensure_python
  {
    record_syntax
    cat <<'PY'
import hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path

def die(message):
    diagnostic(message)
    raise SystemExit(1)

class DuplicateKey(ValueError):
    pass


class NonStandardConstant(ValueError):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKey(key)
        result[key] = value
    return result


def reject_constant(value):
    raise NonStandardConstant(value)


path = os.path.abspath(sys.argv[1])
try:original = Path(sys.argv.pop()).read_text(encoding="utf-8-sig").splitlines()
except UnicodeDecodeError:die("invalid UTF-8 input")

blocks,lines,headings = [],[],[]
for index,line in iter_declarations(original,blocks,records=report_record):
    lines.append(line)
    if line=="## Suggested Commit Message When No Commit Authorized":headings.append(index)

def parse_segments(line, prefix, label, expected_fields=None):
    first,*parts = line.split("|")
    identity = first[len(prefix):].strip()
    if not substantive(identity):
        die(f"{label} has no identity")
    values = {}
    for part in parts:
        key, sep, value = part.partition(":")
        key = key.strip()
        if not sep:
            die(f"{label} {quoted(identity)}: malformed field '{quoted(part.strip())}'")
        if key in values:
            die(f"{label} {quoted(identity)}: duplicate field '{quoted(key)}'")
        values[key] = value.strip()
    if expected_fields is not None:
        for key in expected_fields:
            if key not in values:
                die(f"{label} {quoted(identity)}: missing {key}")
        for key in values:
            if key not in expected_fields:
                die(f"{label} {quoted(identity)}: unexpected field '{quoted(key)}'")
        if isinstance(expected_fields,list) and list(values)!=expected_fields:
            die(f"{label} {quoted(identity)}: fields must use the canonical one-line order")
        if isinstance(expected_fields,tuple) and not all(map(substantive,values.values())):
            die(f"{label} {quoted(identity)}: requires nonempty fields")
    return identity,values

PY
    cat
  } | "${py_cmd[@]}" - "$file" "$@" "$report_source"
}

# #89 publication identity is prospective and deterministic. A publication
# claim is never kept verified merely because its label still resolves: the
# evidence digest must equal a hash-bound current-digest receipt. Drift is
# retained explicitly as SUPERSEDED.
# The summary includes the parsed publication surface and any dangling identity.
if [[ ${checks##*$'\n'} == 'rows|1|'* ]]; then
  if ! publication_error="$(closure_python <<'PY'
import signal
base = Path(path).resolve().parent
sha_re = re.compile(r"[0-9a-f]{64}")

claims: dict[str, dict[str, str]] = {}
identities: dict[str, dict[str, str]] = {}
for raw in lines:
    for kind, rows in (("claim",claims), ("publication-identity",identities)):
        if not raw.startswith(kind+":"):
            continue
        claim_id, values = parse_segments(raw,kind+":","publication identity")
        if kind in values:
            die(f"publication identity duplicate field: {kind}")
        if kind=="claim" and values.get("surface")!="publication":
            continue
        if claim_id in rows:
            die(f"duplicate publication {kind} id")
        rows[claim_id] = {kind:claim_id,**values}

if set(claims) != set(identities):
    missing = sorted(set(claims) - set(identities))
    dangling = sorted(set(identities) - set(claims))
    die(f"publication identity rows must match publication claims; missing={missing} dangling={dangling}")

local_identity = {
    "publication-identity",
    "live-digest-file",
    "live-file-sha256",
    "live-digest",
    "disposition",
}
hosted_fields = (
    "publication-kind", "release-id", "tag", "asset-id", "asset-name",
    "asset-size", "asset-digest", "candidate-root", "qualified-repository",
    "qualified-commit", "qualified-tree", "qualified-package-file",
    "qualification-record-sha256", "release-url", "asset-url",
    "download-url", "public-readback-sha256", "disposition",
)
hosted_identity = {"publication-identity", *hosted_fields}
for claim_id, claim in claims.items():
    identity = identities[claim_id]
    def verify_disposition(current,kind):
        if evidence_digest==current:
            if identity["disposition"]!="verified":
                die(f"claim {quoted(claim_id)}: stable {kind} digest must use disposition verified")
        elif claim.get("status")=="verified" or identity["disposition"]!="SUPERSEDED":
            die(f"claim {quoted(claim_id)}: {kind} digest drift is SUPERSEDED and cannot remain verified")
    evidence_digest = claim.get("evidence-digest", "")
    if not sha_re.fullmatch(evidence_digest):
        die(f"claim {quoted(claim_id)}: publication evidence-digest must be lowercase SHA-256")
    publication_kind = claim.get("publication-kind", "local-digest")
    if publication_kind not in {"local-digest", "hosted-release-asset"}:
        die(f"claim {quoted(claim_id)}: publication-kind must be local-digest or hosted-release-asset")

    if publication_kind == "hosted-release-asset":
        if set(identity) != hosted_identity or identity.get("publication-kind") != publication_kind:
            if set(identity) == local_identity:
                die(f"claim {quoted(claim_id)}: hosted release asset requires release/tag/asset/qualification/public-readback identity")
            die(f"claim {quoted(claim_id)}: hosted release asset requires checker-captured public evidence and a qualification record")
        if any(not re.fullmatch(r"\S+", identity[key]) for key in ("release-id", "tag", "asset-id")):
            die(f"claim {quoted(claim_id)}: hosted release identity token is empty or malformed")
        asset_name = identity["asset-name"]
        if not asset_name or Path(asset_name).name != asset_name or "/" in asset_name or "\\" in asset_name:
            die(f"claim {quoted(claim_id)}: asset-name must be a bare filename")
        if not re.fullmatch(r"[0-9]+", identity["asset-size"]) or not sha_re.fullmatch(identity["asset-digest"]):
            die(f"claim {quoted(claim_id)}: hosted asset size or digest is malformed")
        if any(not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", identity[key]) for key in ("qualified-commit", "qualified-tree")):
            die(f"claim {quoted(claim_id)}: qualified commit or tree identity is malformed")

        candidate_arg = Path(identity["candidate-root"])
        if not candidate_arg.is_absolute() or candidate_arg.is_symlink():
            die(f"claim {quoted(claim_id)}: candidate-root must be an absolute non-symlink directory")
        try:
            candidate_root = candidate_arg.resolve(strict=True)
        except OSError:
            die(f"claim {quoted(claim_id)}: candidate-root does not resolve")
        if not candidate_root.is_dir():
            die(f"claim {quoted(claim_id)}: candidate-root is not a directory")

        def candidate_path(key, label, directory=False):
            name = identity[key]
            noun = "directory" if directory else "file"
            if not name or Path(name).name != name or "/" in name or "\\" in name:
                die(f"claim {quoted(claim_id)}: {key} must be a contained bare {noun}")
            path = candidate_root / name
            if path.is_symlink() or not (path.is_dir() if directory else path.is_file()):
                die(f"claim {quoted(claim_id)}: {label} is missing or not a regular contained {noun}")
            return path

        repository = candidate_path("qualified-repository", "qualified repository", True)
        git_command = ["git", "--no-replace-objects", "-C", str(repository), "rev-parse"]
        commit = identity["qualified-commit"]
        resolved = subprocess.run(
            [*git_command, "--verify", f"{commit}^{{commit}}"], capture_output=True, text=True
        ).stdout.strip()
        if resolved != commit:
            die(f"claim {quoted(claim_id)}: qualified commit '{commit}' does not resolve in qualified repository")
        actual_tree = subprocess.run(
            [*git_command, f"{commit}^{{tree}}"], capture_output=True, text=True
        ).stdout.strip()
        if identity["qualified-tree"] != actual_tree:
            die(
                f"claim {quoted(claim_id)}: qualified tree '{identity['qualified-tree']}' "
                f"does not match commit tree '{actual_tree}'"
            )

        package_file = candidate_path("qualified-package-file", "qualified package")
        package_data = package_file.read_bytes()
        measured_size = len(package_data)
        measured_digest = hashlib.sha256(package_data).hexdigest()
        if int(identity["asset-size"]) != measured_size:
            die(
                f"claim {quoted(claim_id)}: asset-size '{identity['asset-size']}' "
                f"does not match measured size '{measured_size}'"
            )
        if identity["asset-digest"] != measured_digest:
            die(f"claim {quoted(claim_id)}: asset-digest does not match measured digest '{measured_digest}'")
        qualification_name = os.environ.get("IMPLEMENTAUDIT_QUALIFICATION_RECORD", "")
        qualification_arg = Path(qualification_name)
        if not qualification_arg.is_absolute() or qualification_arg.suffix != ".json":
            die(f"claim {quoted(claim_id)}: authority qualification record must be an absolute JSON path")
        try:
            qualification = qualification_arg.resolve(strict=True)
            qualification.relative_to(candidate_root)
        except ValueError:
            pass
        except OSError:
            die(f"claim {quoted(claim_id)}: authority qualification record does not resolve")
        else:
            die(f"claim {quoted(claim_id)}: qualification record must be outside the declared candidate root")
        try:
            qualification.relative_to(base)
        except ValueError:
            pass
        else:
            die(f"claim {quoted(claim_id)}: qualification record must be outside the evaluated record tree")
        if qualification_arg.is_symlink() or not qualification.is_file():
            die(f"claim {quoted(claim_id)}: authority qualification record is not a regular file")
        qualification_data = qualification.read_bytes()
        qualification_sha = identity["qualification-record-sha256"]
        if not sha_re.fullmatch(qualification_sha) or hashlib.sha256(qualification_data).hexdigest() != qualification_sha:
            die(f"claim {quoted(claim_id)}: qualification record SHA-256 mismatch")
        try:
            qualification_payload = json.loads(
                qualification_data.decode("utf-8"),
                object_pairs_hook=unique_object,
                parse_constant=reject_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            die(f"claim {quoted(claim_id)}: qualification record is not valid unique-key UTF-8 JSON")
        expected_qualification = {
            "candidate_root": identity["candidate-root"],
            "qualified_commit": commit, "qualified_tree": actual_tree,
            "package_name": asset_name, "package_size": measured_size,
            "package_digest": measured_digest,
        }
        if (
            type(qualification_payload) is not dict
            or type(qualification_payload.get("package_size")) is not int
            or qualification_payload != expected_qualification
        ):
            die(f"claim {quoted(claim_id)}: qualification record does not bind commit/tree/package identity")

        release_match = re.fullmatch(
            rf"https://api\.github\.com/repos/([^/?#]+)/([^/?#]+)/releases/{re.escape(identity['release-id'])}",
            identity["release-url"],
        )
        if not release_match:
            die(f"claim {quoted(claim_id)}: release-url does not bind repository and release-id")
        owner, repo = release_match.groups()
        if identity["asset-url"] != f"https://api.github.com/repos/{owner}/{repo}/releases/assets/{identity['asset-id']}":
            die(f"claim {quoted(claim_id)}: asset-url does not bind repository and asset-id")
        expected_download_url = (
            f"https://github.com/{owner}/{repo}/releases/download/"
            f"{identity['tag']}/{identity['asset-name']}"
        )
        if identity["download-url"] != expected_download_url:
            die(f"claim {quoted(claim_id)}: download-url does not bind repository, tag, and asset-name")

        transport_name = os.environ.get("IMPLEMENTAUDIT_PUBLIC_CAPTURE_TRANSPORT", "")
        if transport_name:
            transport_arg = Path(transport_name)
            if not transport_arg.is_absolute():
                die(f"claim {quoted(claim_id)}: authority capture transport must be absolute")
        else:
            system_root = Path(os.environ.get("SystemRoot", ""))
            defaults = ([system_root / "System32" / "curl.exe"]
                        if os.name == "nt" and system_root.is_absolute()
                        else [Path("/usr/bin/curl"), Path("/usr/local/bin/curl")])
            transport_arg = next((path for path in defaults if path.is_file()), None)
            if transport_arg is None:
                die(f"claim {quoted(claim_id)}: checker-controlled public capture transport is unavailable")
        try:
            transport = transport_arg.resolve(strict=True)
            transport.relative_to(candidate_root)
        except ValueError:
            pass
        except OSError:
            die(f"claim {quoted(claim_id)}: checker-controlled public capture transport is invalid")
        else:
            die(f"claim {quoted(claim_id)}: public capture transport must be outside the declared candidate root")
        if transport_arg.is_symlink() or not transport.is_file():
            die(f"claim {quoted(claim_id)}: checker-controlled public capture transport is invalid")

        def windows_job(process):
            if os.name != "nt":
                return None
            import ctypes
            from ctypes import wintypes

            class BasicLimits(ctypes.Structure):
                _fields_ = [
                    ("PerProcessUserTimeLimit", ctypes.c_int64),
                    ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wintypes.DWORD),
                    ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t),
                    ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t),
                    ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD),
                ]

            class IoCounters(ctypes.Structure):
                _fields_ = [(name, ctypes.c_uint64) for name in (
                    "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                    "ReadTransferCount", "WriteTransferCount", "OtherTransferCount",
                )]

            class ExtendedLimits(ctypes.Structure):
                _fields_ = [
                    ("BasicLimitInformation", BasicLimits), ("IoInfo", IoCounters),
                    ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t),
                ]

            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.CreateJobObjectW.restype = wintypes.HANDLE
            job = kernel.CreateJobObjectW(None, None)
            if not job:
                raise OSError(ctypes.get_last_error(), "CreateJobObjectW")
            limits = ExtendedLimits()
            limits.BasicLimitInformation.LimitFlags = 0x2000
            if not kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
                kernel.CloseHandle(job)
                raise OSError(ctypes.get_last_error(), "SetInformationJobObject")
            if not kernel.AssignProcessToJobObject(job, wintypes.HANDLE(int(process._handle))):
                kernel.CloseHandle(job)
                raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject")
            return kernel, job

        def taskkill_tree(pid):
            system_root = Path(os.environ.get("SystemRoot", ""))
            taskkill = system_root / "System32" / "taskkill.exe"
            if system_root.is_absolute() and taskkill.is_file():
                try:
                    subprocess.run(
                        [str(taskkill), "/PID", str(pid), "/T", "/F"],
                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL, timeout=10,
                    )
                except (OSError, subprocess.TimeoutExpired):
                    pass

        def capture(url, label):
            with tempfile.TemporaryFile() as output:
                flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
                try:
                    process = subprocess.Popen(
                        [str(transport), "--fail", "--silent", "--show-error", "--location",
                         "--proto", "=https", "--max-filesize", "1048576",
                         "--max-time", "30", url],
                        stdin=subprocess.DEVNULL, stdout=output,
                        stderr=subprocess.DEVNULL, creationflags=flags,
                        start_new_session=os.name != "nt",
                    )
                except OSError:
                    die(f"claim {quoted(claim_id)}: {label} capture failed")
                try:
                    job = windows_job(process)
                except OSError:
                    if os.name == "nt":
                        taskkill_tree(process.pid)
                    else:
                        os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                    die(f"claim {quoted(claim_id)}: {label} process-tree custody failed")
                timed_out = False
                try:
                    process.wait(timeout=35)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    if os.name == "nt":
                        taskkill_tree(process.pid)
                    else:
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                finally:
                    if job is not None:
                        job[0].CloseHandle(job[1])
                    elif os.name != "nt":
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        if os.name == "nt":
                            taskkill_tree(process.pid)
                        process.kill()
                        process.wait()
                if timed_out:
                    die(f"claim {quoted(claim_id)}: {label} capture failed")
                size = output.tell()
                if size > 1048576:
                    die(f"claim {quoted(claim_id)}: captured {label} exceeds 1048576 bytes")
                if process.returncode:
                    die(f"claim {quoted(claim_id)}: {label} capture failed")
                output.seek(0)
                return output.read()

        readback_data = capture(identity["release-url"], "public readback")
        captured_asset = capture(identity["download-url"], "public asset")
        if captured_asset != package_data:
            die(f"claim {quoted(claim_id)}: captured public asset bytes do not match qualified package")
        readback_sha = identity["public-readback-sha256"]
        if not sha_re.fullmatch(readback_sha) or hashlib.sha256(readback_data).hexdigest() != readback_sha:
            die(f"claim {quoted(claim_id)}: public readback SHA-256 mismatch")
        try:
            payload = json.loads(
                readback_data.decode("utf-8"), object_pairs_hook=unique_object,
                parse_constant=reject_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            die(f"claim {quoted(claim_id)}: public readback is not valid unique-key UTF-8 JSON")
        public_keys = (
            "release_id", "tag", "asset_id", "asset_name", "asset_size",
            "asset_digest", "qualified_commit", "qualified_tree", "release_url",
            "asset_url", "download_url",
        )
        if type(payload) is not dict or set(payload) != set(public_keys):
            die(f"claim {quoted(claim_id)}: public readback must contain the exact release/asset/qualification fields")
        if type(payload["asset_size"]) is not int or payload["asset_size"] < 0:
            die(f"claim {quoted(claim_id)}: public readback field type is invalid")
        for public_key in public_keys:
            identity_key = public_key.replace("_", "-")
            expected = int(identity[identity_key]) if public_key == "asset_size" else identity[identity_key]
            if payload[public_key] != expected:
                die(
                    f"claim {quoted(claim_id)}: public readback {public_key} '{quoted(payload[public_key])}' "
                    f"does not match identity '{quoted(identity[identity_key])}'"
                )

        verify_disposition(identity["asset-digest"],"hosted asset")
        continue

    if set(identity) != local_identity:
        die(f"claim {quoted(claim_id)}: publication identity fields must be exactly {sorted(local_identity)}")
    live_digest = identity["live-digest"]
    file_digest = identity["live-file-sha256"]
    if not sha_re.fullmatch(live_digest) or not sha_re.fullmatch(file_digest):
        die(f"claim {quoted(claim_id)}: live digest fields must be lowercase SHA-256")
    name = identity["live-digest-file"]
    if not substantive(name) or Path(name).name != name or "/" in name or "\\" in name:
        die(f"claim {quoted(claim_id)}: live-digest-file must be a contained bare filename")
    live_file = base / name
    if not live_file.is_file() or live_file.is_symlink():
        die(f"claim {quoted(claim_id)}: live digest file is missing or not a regular contained file")
    data = live_file.read_bytes()
    if hashlib.sha256(data).hexdigest() != file_digest:
        die(f"claim {quoted(claim_id)}: live digest file SHA-256 mismatch")
    try:
        observed = data.decode("ascii").strip()
    except UnicodeDecodeError:
        die(f"claim {quoted(claim_id)}: live digest file must contain ASCII SHA-256")
    if not sha_re.fullmatch(observed) or observed != live_digest:
        die(f"claim {quoted(claim_id)}: live digest field does not match the bound file")
    verify_disposition(live_digest,"publication")
PY
  )"; then
    fail "$publication_error"
  fi
fi

# #87 closure identity fields are prospective. Once any field is present, the
# complete exact grammar is mandatory. Start/verify drift cannot close as
# unchanged, and repeated equivalent draws require a declared sampling budget.
LC_ALL=C awk '{gsub(/\304[\260\261]/,"i");gsub(/\305\277/,"s");print}' < "$live" > "$views/keys" ||
  fail "cannot classify closure keys"
if LC_ALL=C grep -aEi '^'"$record_pad"'*(AUDIT_START_ANCHOR|AUDIT_VERIFY_ANCHOR|REANCHOR_DISPOSITION|REANCHOR_EVIDENCE|equivalent_config_attempts|stochasticity_budget|stochasticity_budget_anchor|stochasticity_budget_path|terminal_qualification)'"$record_pad"'*:' < "$views/keys" >/dev/null; then
  exact_value() {
    LC_ALL=C awk -v key="$1" -v optional="${2:-}" '
  function fold(s) {gsub(/\304[\260\261]/,"i",s);gsub(/\305\277/,"s",s);return tolower(s)}
      index($0,":") {
        label=substr($0,1,index($0,":")-1)
        gsub(/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+|([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+$/,"",label)
        if(fold(label)==fold(key)) {
          if(index($0,"\000") || ++n>1 || index($0,key ": ")!=1)exit 1
          print substr($0,length(key)+3)
        }
      }
      END {if(!n && !optional)exit 1}
    ' < "$live" || fail "$1 requires unique exact column-zero grammar"
  }
  start_anchor="$(exact_value AUDIT_START_ANCHOR)"
  verify_anchor="$(exact_value AUDIT_VERIFY_ANCHOR)"
  disposition="$(exact_value REANCHOR_DISPOSITION)"
  reanchor_evidence="$(exact_value REANCHOR_EVIDENCE)"
  [[ $start_anchor =~ ^[0-9a-f]{40}$ && $verify_anchor =~ ^[0-9a-f]{40}$ ]] || fail "audit anchors must be full lowercase 40-hex SHAs"
  current_head="$(git rev-parse HEAD 2>/dev/null)" || fail "cannot receive current HEAD"
  [ "$verify_anchor" = "$current_head" ] \
    || fail "AUDIT_VERIFY_ANCHOR must equal current HEAD"
  git cat-file -e "${start_anchor}^{commit}" 2>/dev/null \
    || fail "AUDIT_START_ANCHOR must resolve to a local commit"
  if [ "$start_anchor" = "$verify_anchor" ]; then
    [ "$disposition" = unchanged ] \
      || fail "equal closure anchors require REANCHOR_DISPOSITION: unchanged"
    [ "$reanchor_evidence" = none ] \
      || fail "unchanged closure anchors require REANCHOR_EVIDENCE: none"
    if LC_ALL=C grep -aEqi '^'"$record_pad"'*reanchor-finding:' < "$live" \
      || LC_ALL=C grep -aEqi '^'"$record_pad"'*residual:.*\|'"$record_pad"'*disposition:'"$record_pad"'*SUPERSEDED_BY_CONCURRENT_MUTATION('"$record_pad"'*\||'"$record_pad"'*$)' < "$live"; then
      fail "unchanged closure anchors cannot carry reanchor-finding or concurrent-mutation residual rows"
    fi
  else
    [ "$disposition" = per-finding ] \
      || fail "moved closure anchor requires REANCHOR_DISPOSITION: per-finding"
    [ "$reanchor_evidence" = structured-rows ] \
      || fail "moved closure anchor requires REANCHOR_EVIDENCE: structured-rows"
    if ! reanchor_error="$(closure_python "$verify_anchor" <<'PY'
import pathlib
record = Path(path).resolve()
verify = sys.argv[2]
claim_ids = []
for line in lines:
    if line.startswith("claim:"):
        identity = line.split("|", 1)[0][len("claim:"):].strip()
        claim_ids.append(identity)

near_rows = [line for line in lines if re.match(r"^\s*(reanchor-finding|residual)\s*:", line, re.I)]
exact_rows = [line for line in lines if line.startswith("reanchor-finding:") or line.startswith("residual:")]
if len(near_rows) != len(exact_rows):
    die("reanchor finding/residual rows must use exact lowercase column-zero grammar")

found = {}
for line in exact_rows:
    if line.startswith("reanchor-finding:"):
        identity, values = parse_segments(
            line, "reanchor-finding:", "reanchor-finding", ("disposition", "evidence-file", "evidence-sha256")
        )
        if values["disposition"] != "reanchored":
            die(f"reanchor-finding {quoted(identity)}: disposition must be reanchored")
    else:
        if not re.search(r"\|[ \t\x1f\xa0\u1680\u2000-\u200a\u202f\u205f\u3000]*disposition:[ \t\x1f\xa0\u1680\u2000-\u200a\u202f\u205f\u3000]*SUPERSEDED_BY_CONCURRENT_MUTATION[ \t\x1f\xa0\u1680\u2000-\u200a\u202f\u205f\u3000]*(?:\||$)",line,re.I|re.ASCII):
            continue
        identity, values = parse_segments(
            line, "residual:", "residual", ("consequential", "disposition", "evidence-file", "evidence-sha256")
        )
        if values["consequential"] != "yes" or values["disposition"] != "SUPERSEDED_BY_CONCURRENT_MUTATION":
            die(f"residual {quoted(identity)}: requires consequential yes and SUPERSEDED_BY_CONCURRENT_MUTATION")
    if identity in found:
        die(f"finding {quoted(identity)}: duplicate re-anchor disposition")
    found[identity] = values

if set(found) != set(claim_ids) or len(found) != len(claim_ids):
    die("moved closure requires exactly one structured re-anchor or consequential residual row per claim")

base = record.parent.resolve()
for identity, values in found.items():
    rel = values["evidence-file"]
    pure = pathlib.PurePosixPath(rel.replace("\\", "/"))
    if pure.is_absolute() or ".." in pure.parts or re.match(r"^[A-Za-z]:", rel):
        die(f"finding {quoted(identity)}: unsafe evidence-file")
    evidence = (base / pathlib.Path(*pure.parts)).resolve()
    try:
        evidence.relative_to(base)
    except ValueError:
        die(f"finding {quoted(identity)}: evidence-file escapes the record directory")
    if not evidence.is_file() or evidence.is_symlink():
        die(f"finding {quoted(identity)}: evidence-file must resolve to a regular non-symlink file")
    data = evidence.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if not re.fullmatch(r"[0-9a-f]{64}", values["evidence-sha256"]) or digest != values["evidence-sha256"]:
        die(f"finding {quoted(identity)}: evidence SHA-256 mismatch")
    text = [line for line in live_lines(data.decode("utf-8-sig")) if re.match(r"(?i)^\s*(anchor|finding|disposition)\s*:",line)]
    required_lines = {
        f"Anchor: {verify}",
        f"Finding: {identity}",
        f"Disposition: {values['disposition']}",
    }
    if len(text) != len(required_lines) or set(text) != required_lines:
        die(f"finding {quoted(identity)}: evidence artifact is not bound to finding, disposition, and VERIFY anchor")
PY
)"; then
      [ -n "$reanchor_error" ] || reanchor_error="structured re-anchor validation failed"
      fail "$reanchor_error"
    fi
  fi

  attempts="$(exact_value equivalent_config_attempts)"
  terminal_qualification="$(exact_value terminal_qualification)"
  budget="$(exact_value stochasticity_budget no)"
  budget_anchor="$(exact_value stochasticity_budget_anchor no)"
  budget_path="$(exact_value stochasticity_budget_path no)"
  printf '%s\0' "$start_anchor" "$verify_anchor" "$disposition" "$reanchor_evidence" \
    "$attempts" "$terminal_qualification" "$budget" "$budget_anchor" "$budget_path" > "$views/identity"
  [[ $attempts =~ ^[1-9][0-9]*/(0|[1-9][0-9]*)$ ]] \
    || fail "equivalent_config_attempts must be N_total/N_passing"
  total="${attempts%%/*}"
  passing="${attempts##*/}"
  [ "$passing" -le "$total" ] \
    || fail "equivalent_config_attempts passing count exceeds total"
  case "$terminal_qualification" in QUALIFIED|PROVISIONAL) : ;;
    *) fail "terminal_qualification must be QUALIFIED or PROVISIONAL" ;;
  esac
  if [[ -z $budget || $budget == none ]]; then
    [[ -z $budget_anchor$budget_path ]] || fail "stochasticity_budget_anchor/path require a numeric stochasticity_budget"
    budget=1
  else
    [[ $budget =~ ^[1-9][0-9]*$ ]] || fail "stochasticity_budget must be none or a positive integer"
    [[ $budget_anchor == "$start_anchor" ]] || fail "stochasticity_budget must be predeclared at AUDIT_START_ANCHOR"
    case "$budget_path" in
      ''|/*|*\\*|*:*|*/|.|..|./*|../*|*/./*|*/../*) fail "stochasticity_budget_path must be a safe repo-relative path";;
    esac
    blob="$start_anchor:$budget_path"
    [[ $(git cat-file -t "$blob") == blob ]] || fail "stochasticity_budget_path must identify a tracked file at AUDIT_START_ANCHOR"
    git cat-file blob "$blob" | live_record > "$views/budget" || fail "cannot read budget declaration"
    declared=$(live="$views/budget" exact_value stochasticity_budget) && [[ $declared == "$budget" ]] || fail "stochasticity budget is not present in its tracked start-anchor declaration"
  fi
  if [[ $terminal_qualification == QUALIFIED ]]; then
    [ "$passing" -gt 0 ] || fail "a zero-pass equivalent configuration cannot be QUALIFIED"
    [ "$total" -le "$budget" ] || fail "repeated equivalent attempts without an adequate predeclared budget must be PROVISIONAL"
  elif [[ $attempts == 1/1 ]]; then
    fail "single 1/1 attempt is QUALIFIED, not PROVISIONAL"
  fi
fi

# #78 plan-cycle accounting is explicit only when a plan declares it. `none`
# carries no implicit cap. A numeric overrun needs a recorded OWNER_DECISION.
if [ "${#plan_cycle_records[@]}" -gt 0 ]; then
  ensure_python
  for cycle_file in "${plan_cycle_records[@]}"; do
    [ -f "$cycle_file" ] || fail "plan cycle record not found: $cycle_file"
    if ! cycle_error="$(file="$cycle_file" report_source="$cycle_file" closure_python <<'PY'
def values(key):
    near = [line for line in lines if re.match(rf"^\s*{re.escape(key)}\s*:", line, re.I)]
    exact = [line.split(":", 1)[1].strip() for line in lines
             if line.startswith(key + ":")]
    if len(near) != len(exact):
        raise SystemExit(f"{key} must use exact uppercase grammar")
    if len(exact) != 1:
        raise SystemExit(f"{key} must appear exactly once")
    return exact[0]

for line in lines:
    control=re.match(r"^\s*(CYCLE_BOUND|CYCLES_CONSUMED|BOUND_OVERRUN)\s*:",line,re.I)
    if control and not line.startswith(control[1].upper()+":"):
        raise SystemExit(f"{control[1].upper()} must use exact uppercase grammar")
bound = values("CYCLE_BOUND")
consumed_text = values("CYCLES_CONSUMED")
if not re.fullmatch(r"[0-9]+", consumed_text):
    raise SystemExit("CYCLES_CONSUMED must be a nonnegative integer")
consumed = int(consumed_text)
if bound == "none":
    pass
elif re.fullmatch(r"[0-9]+", bound):
    if consumed > int(bound) and values("BOUND_OVERRUN") != "OWNER_DECISION":
        raise SystemExit("declared cycle-bound overrun requires BOUND_OVERRUN: OWNER_DECISION")
else:
    raise SystemExit("CYCLE_BOUND must be none or a nonnegative integer")
PY
)"; then
      [ -n "$cycle_error" ] || cycle_error="plan cycle validation failed"
      fail "$cycle_file: $cycle_error"
    fi
  done
fi

# #88 external-state schemas are prospective: only the new record prefixes,
# explicit #88 claim fields, and schema headings enter this validator. Existing
# claim rows and the source-to-publication rank ladder above retain their behavior.
if LC_ALL=C grep -aEi '^'"$record_pad"'*(external-mutation-record|external-authorization-grant|artifact-identity|collision-receipt|external-evidence)'"$record_pad"'*:|external-(kind|mutation|mutation-record|authorization-grant)'"$record_pad"'*:|^## Suggested Commit Message When No Commit Authorized$' < "$views/keys" >/dev/null; then
  if ! schema_error="$(closure_python "$(dirname "${BASH_SOURCE[0]}")/check-authorization-binding.sh" <<'PY'
import ast, datetime as dt, shlex, urllib.parse
authorization_helper = os.path.abspath(sys.argv[2])

def token_in(command, token):
    return re.search(r"(?<![A-Za-z0-9_-])" + re.escape(token) + r"(?![A-Za-z0-9_-])", command) is not None


def valid_timestamp(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        return False
    try:
        dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    return True


def scalar_text(value):
    if isinstance(value, (dict, list)):
        return None
    if value is True:
        return "true"
    if value is False:
        return "false"
    if value is None:
        return "null"
    return str(value)


DIRECT_ACTIONS = {
    "issue": {"close", "reopen", "edit", "comment", "delete"},
    "pr": {"merge", "close", "reopen", "edit", "comment", "review"},
    "label": {"create", "edit", "delete"},
    "release": {"create", "edit", "delete"},
}


def literal_shell_text(text, runner):
    """Accept literal arguments without confusing quoted prose with execution."""
    quote = None
    escaped = False
    for character in text:
        if character in "\r\n":
            return False
        if escaped:
            escaped = False
            continue
        if quote == "'":
            if character == "'":
                quote = None
            continue
        if character == "\\" and runner == "bash":
            escaped = True
            continue
        if quote == '"':
            if character == '"':
                quote = None
            elif character in "$`":
                return False
            continue
        if character in "'\"":
            quote = character
        elif character in ";&|`<>$(){}" or (runner == "powershell" and character in "@[]"):
            return False
    return quote is None and not escaped


def command_context(command, runner):
    """Read literal execution context; never borrow this checker's environment."""
    context = {}
    if runner == "python":
        try:
            expression = ast.parse(command, mode="eval").body
            if not isinstance(expression, ast.Call) or not isinstance(expression.func, ast.Attribute):
                return None
            if not (isinstance(expression.func.value, ast.Name) and expression.func.value.id == "subprocess" and expression.func.attr == "run"):
                return None
            if len(expression.args) != 1:
                return None
            argv = ast.literal_eval(expression.args[0])
            if not isinstance(argv, (list, tuple)) or not argv or not all(isinstance(item, str) for item in argv):
                return None
            keywords = {}
            for item in expression.keywords:
                if item.arg is None or item.arg in keywords:
                    return None
                keywords[item.arg] = ast.literal_eval(item.value)
            if set(keywords) - {"capture_output", "text", "check", "env"} or keywords.get("capture_output") is not True:
                return None
            if any(type(keywords[key]) is not bool for key in ("text", "check") if key in keywords):
                return None
            context = keywords.get("env", {})
            if not isinstance(context, dict) or set(context) - {"GH_HOST", "GH_REPO"} or not all(isinstance(v, str) and v for v in context.values()):
                return None
            return list(argv), context
        except (SyntaxError, ValueError, TypeError):
            return None

    text = command.strip()
    if runner == "powershell":
        while text.startswith("$env:"):
            match = re.match(r'''^\$env:(GH_HOST|GH_REPO)\s*=\s*(['"])([A-Za-z0-9._/-]+)\2\s*;\s*''', text)
            if not match or match[1] in context:
                return None
            context[match[1]] = match[3]
            text = text[match.end():]
        if text.startswith("& "):
            text = text[2:].lstrip()
    if not literal_shell_text(text, runner):
        return None
    try:
        argv = shlex.split(text, posix=True)
    except ValueError:
        return None
    if runner == "bash":
        while argv and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", argv[0]):
            key, value = argv.pop(0).split("=", 1)
            if key not in {"GH_HOST", "GH_REPO"} or key in context or not value:
                return None
            context[key] = value
    return argv, context


def readback_argv(command, runner):
    parsed = command_context(command, runner)
    return parsed[0] if parsed else None


def normalized_host(host):
    if not isinstance(host, str) or len(host) > 253 or not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?", host):
        raise ValueError("unresolved or unsupported host")
    if any(not part or part.startswith("-") or part.endswith("-") for part in host.split(".")):
        raise ValueError("invalid host")
    return host.lower()


def normalized_repository(repository):
    if not isinstance(repository, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("unresolved or unsupported repository")
    if any(part in {".", ".."} for part in repository.split("/")):
        raise ValueError("invalid repository")
    return repository.lower()


def repository_selector(selector, context):
    parts = selector.split("/")
    if len(parts) == 3:
        host, repository = parts[0], "/".join(parts[1:])
    elif len(parts) == 2:
        host, repository = context.get("GH_HOST"), selector
    else:
        raise ValueError("repository selector must resolve HOST/OWNER/REPO")
    return normalized_host(host), normalized_repository(repository)


def endpoint_parts(path, host):
    """Exact REST repository-object path, without suffix or descendant matches."""
    parts = path.removeprefix("/").split("/")
    if len(parts) < 3 or parts[0] != "repos":
        raise ValueError("readback endpoint is not a repository object")
    repository = normalized_repository("/".join(parts[1:3]))
    tail = parts[3:]
    if not tail:
        return host, repository, "repository", "", "repository"
    resources = {"issues": "issue", "pulls": "pr", "milestones": "milestone", "labels": "label"}
    if len(tail) == 2 and tail[0] in resources:
        identity = urllib.parse.unquote(tail[1], errors="strict")
        if not identity or identity in {".", ".."} or (tail[0] != "labels" and not re.fullmatch(r"[0-9]+", identity)):
            raise ValueError("invalid object identifier")
        return host, repository, resources[tail[0]], identity, "id"
    if len(tail) == 2 and tail[0] == "releases" and re.fullmatch(r"[0-9]+", tail[1]):
        return host, repository, "release", tail[1], "id"
    if len(tail) == 3 and tail[:2] == ["releases", "tags"] and tail[2]:
        return host, repository, "release", urllib.parse.unquote(tail[2], errors="strict"), "tag"
    if len(tail) == 3 and tail[:2] == ["releases", "assets"] and re.fullmatch(r"[0-9]+", tail[2]):
        return host, repository, "release-asset", tail[2], "id"
    raise ValueError("unsupported or descendant object endpoint")


def object_url(value):
    if not isinstance(value, str) or re.search(r"[\s\x00-\x1f\x7f]|%(?![0-9A-Fa-f]{2})", value):
        raise ValueError("malformed object URL")
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.netloc.lower() != parsed.hostname.lower() or parsed.query or parsed.fragment:
        raise ValueError("unsupported object URL")
    host = normalized_host(parsed.hostname)
    if host == "api.github.com":
        return endpoint_parts(parsed.path, "github.com")
    if parsed.path.startswith("/api/v3/"):
        if host == "github.com":
            raise ValueError("public GitHub does not use a GHES API path")
        return endpoint_parts(parsed.path[len("/api/v3/" ):], host)
    parts = parsed.path.removeprefix("/").split("/")
    if len(parts) < 2:
        raise ValueError("object URL omits repository")
    repository = normalized_repository("/".join(parts[:2]))
    tail = parts[2:]
    if not tail:
        return host, repository, "repository", "", "repository"
    if len(tail) == 2 and tail[0] in {"issues", "pull", "milestone"} and re.fullmatch(r"[0-9]+", tail[1]):
        return host, repository, {"issues": "issue", "pull": "pr", "milestone": "milestone"}[tail[0]], tail[1], "id"
    if len(tail) >= 3 and tail[:2] == ["releases", "tag"]:
        return host, repository, "release", urllib.parse.unquote("/".join(tail[2:]), errors="strict"), "tag"
    if len(tail) == 2 and tail[0] == "labels" and tail[1]:
        return host, repository, "label", urllib.parse.unquote(tail[1], errors="strict"), "id"
    raise ValueError("unsupported object URL path")


def parse_readonly_options(arguments, value_flags, switch_flags, boolean_flags=()):
    parsed = []
    seen = set()
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        flag, equals, value = argument.partition("=")
        if flag in boolean_flags:
            if equals and value not in {"true", "false"}:
                return None
            value = value if equals else "true"
        elif flag in value_flags:
            if not equals:
                index += 1
                if index >= len(arguments):
                    return None
                value = arguments[index]
            if not value:
                return None
        elif argument in switch_flags:
            flag, value = argument, None
        else:
            return None
        canonical = "--repo" if flag == "-R" else flag
        if canonical in seen:
            return None
        seen.add(canonical)
        parsed.append((canonical, value))
        index += 1
    return parsed


def target_token(token, kind):
    if token.startswith("https://"):
        destination = object_url(token)
        if destination[2] != kind:
            raise ValueError("target URL kind conflicts")
        return destination[3], destination[:2]
    if not token or token.startswith("-"):
        raise ValueError("invalid target token")
    return token, None


def api_query_identity(endpoint, options, context):
    hostname = dict(options).get("--hostname")
    if endpoint.startswith("https://"):
        identity = object_url(endpoint)
        if not (endpoint.lower().startswith("https://api.github.com/") or "/api/v3/" in endpoint):
            raise ValueError("API query requires an API URL")
        if hostname and normalized_host(hostname) != identity[0]:
            raise ValueError("API hostname conflicts with endpoint")
        return identity
    if "?" in endpoint or "#" in endpoint or re.search(r"%(?![0-9A-Fa-f]{2})", endpoint):
        raise ValueError("unsupported API endpoint")
    return endpoint_parts(endpoint, normalized_host(hostname or context.get("GH_HOST")))


def readback_projection(options, kind, expected_field, payload, api=False):
    selected = dict(options)
    if any(flag in selected for flag in {"--template", "--web", "--paginate", "--slurp", "--include", "--verbose"}):
        raise ValueError("readback changes the object representation")
    if "--jq" in selected and selected["--jq"] != ".":
        raise ValueError("readback projection may not fabricate or reshape an object")
    if api:
        return
    fields = selected.get("--json", "").split(",")
    if not fields or any(not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", field) for field in fields) or len(set(fields)) != len(fields):
        raise ValueError("readback requires an explicit unique JSON field projection")
    requested = set(fields)
    identifiers = {"issue": "number", "pr": "number", "release": "tagName"}
    if kind not in identifiers or identifiers[kind] not in requested:
        raise ValueError("readback projection omits the object identifier")
    if "url" not in requested and not (kind == "release" and {"apiUrl", "databaseId"}.issubset(requested)):
        raise ValueError("readback projection omits the destination identity")
    if expected_field is not None and expected_field not in requested:
        raise ValueError("readback projection omits the checked field")
    if payload is not None and not set(payload).issubset(requested):
        raise ValueError("captured object contains fields the query did not request")


def readback_query(command, runner, kind, target_id, require_destination=False, expected_field=None, payload=None):
    parsed = command_context(command, runner)
    if not parsed:
        raise ValueError("unsupported readback command")
    argv, context = parsed
    if len(argv) >= 4 and argv[:3] in [["gh", "issue", "view"], ["gh", "pr", "view"], ["gh", "release", "view"]]:
        actual_id, url_destination = target_token(argv[3], argv[1])
        if argv[1] != kind or actual_id != target_id:
            raise ValueError("readback target conflicts")
        options = parse_readonly_options(argv[4:], {"--json", "--jq", "--template", "--repo", "-R"}, {"--comments", "--web"})
    elif kind == "label" and argv[:3] == ["gh", "label", "list"]:
        options = parse_readonly_options(argv[3:], {"--search", "--json", "--jq", "--template", "--limit", "--order", "--sort", "--repo", "-R"}, {"--web"})
        if options is None or [v for k, v in options if k == "--search"] != [target_id]:
            raise ValueError("label search is not exact")
        url_destination = None
    elif len(argv) >= 3 and argv[:2] == ["gh", "api"]:
        options = parse_readonly_options(argv[3:], {"--jq", "--template", "--hostname", "--cache"}, {"--paginate", "--slurp", "--include", "--verbose"})
        if options is None:
            raise ValueError("unsupported API readback options")
        if require_destination:
            readback_projection(options, kind, expected_field, payload, api=True)
        # Shape checking precedes evidence diagnostics; no hostname is inferred
        # for the later destination join from this non-evidentiary placeholder.
        query_context = context if require_destination else {**context, "GH_HOST": context.get("GH_HOST", "shape.invalid")}
        identity = api_query_identity(argv[2], options, query_context)
        if identity[2:4] != (kind, target_id):
            raise ValueError("API readback target conflicts")
        return identity[:2]
    else:
        raise ValueError("unsupported readback query")
    if options is None:
        raise ValueError("unsupported readback options")
    if require_destination:
        readback_projection(options, kind, expected_field, payload)
    return command_destination(options, context, url_destination) if require_destination else None


def approved_readback_query(command, runner, target_kind, target_id):
    try:
        readback_query(command, runner, target_kind, target_id)
        return True
    except (ValueError, UnicodeError):
        return False


def effective_mutation(command, runner):
    argv = readback_argv(command, runner)
    if not argv or len(argv) < 4 or argv[0] != "gh" or argv[1] not in DIRECT_ACTIONS or argv[2] not in DIRECT_ACTIONS[argv[1]]:
        return None
    try:
        target_id, _ = target_token(argv[3], argv[1])
    except (ValueError, UnicodeError):
        return None
    return argv[2], argv[1], target_id


def command_destination(options, context, url_destination=None):
    selector = dict(options).get("--repo")
    selected = repository_selector(selector, context) if selector else None
    if url_destination:
        if selected and selected != url_destination:
            raise ValueError("target URL conflicts with repository selector")
        return url_destination
    if selected:
        return selected
    if "GH_REPO" not in context:
        raise ValueError("execution repository is unresolved")
    return repository_selector(context["GH_REPO"], context)


def mutation_destination(command, runner):
    argv, context = command_context(command, runner)
    kind, action = argv[1:3]
    _, url_destination = target_token(argv[3], kind)
    # Exact option arities prevent a body/comment containing --repo from being
    # mistaken for an effective selector. Unsupported forms are not guessed.
    values = {"--repo", "-R"}
    switches = set()
    if action in {"close", "reopen"}:
        values |= {"--comment", "-c", "--reason", "-r"}
        switches |= {"--delete-branch", "-d"}
    elif action == "delete":
        switches |= {"--yes", "-y", "--cleanup-tag"}
    elif action in {"edit", "create"}:
        values |= {"--title", "-t", "--body", "-b", "--body-file", "-F", "--add-assignee", "--remove-assignee", "--add-label", "--remove-label", "--add-project", "--remove-project", "--milestone", "-m", "--base", "-B", "--color", "-c", "--description", "-d", "--name", "-n", "--notes", "--notes-file", "--notes-start-tag", "--target", "--discussion-category", "--latest", "--draft", "--prerelease"}
        switches |= {"--remove-milestone", "--force", "-f", "--generate-notes", "--verify-tag", "--fail-on-no-commits"}
    elif action == "comment":
        values |= {"--body", "-b", "--body-file", "-F"}
        switches |= {"--edit-last", "--create-if-none", "--delete-last", "--yes"}
    elif action == "review":
        values |= {"--body", "-b", "--body-file", "-F"}
        switches |= {"--approve", "-a", "--comment", "-c", "--request-changes", "-r"}
    elif action == "merge":
        values |= {"--author-email", "--body", "-b", "--body-file", "-F", "--match-head-commit", "--subject", "-t"}
        switches |= {"--admin", "--auto", "--delete-branch", "--disable-auto", "--merge", "-m", "--rebase", "-r", "--squash", "-s"}
    booleans = {"--latest", "--draft", "--prerelease"} if kind == "release" and action in {"edit", "create"} else set()
    values -= booleans
    options = parse_readonly_options(argv[4:], values, switches, booleans)
    if options is None:
        raise ValueError("unsupported or conflicting mutation options")
    return command_destination(options, context, url_destination)


def received_object_destination(payload, kind, target_id, expected_destination):
    identifiers = {"issue": ["number"], "pr": ["number"], "milestone": ["number"], "label": ["name"], "release": ["tag_name", "tagName"], "release-asset": ["id"]}[kind]
    supplied = [payload[key] for key in identifiers if key in payload]
    if not supplied or any(isinstance(value, (dict, list, bool)) or str(value) != target_id for value in supplied):
        raise ValueError("returned object identifier is absent or conflicting")
    object_seen = False
    for key in ("url", "html_url", "apiUrl", "repository_url"):
        if key not in payload:
            continue
        identity = object_url(payload[key])
        if identity[:2] != expected_destination:
            raise ValueError(f"returned {key} destination conflicts")
        if key == "repository_url":
            if identity[2] != "repository":
                raise ValueError("returned repository_url is not a repository")
            continue
        if identity[2] != kind:
            raise ValueError(f"returned {key} kind conflicts")
        expected_id = target_id
        if kind == "release" and identity[4] == "id":
            numeric_ids = []
            for identifier in ("databaseId", "id"):
                if identifier not in payload:
                    continue
                value = payload[identifier]
                if type(value) in {int, str} and re.fullmatch(r"[0-9]+", str(value)):
                    numeric_ids.append(str(value))
                elif identifier == "databaseId" or not isinstance(value, str):
                    raise ValueError("returned release numeric identifier is invalid")
            if not numeric_ids or len(set(numeric_ids)) != 1:
                raise ValueError("returned release URL lacks its numeric id")
            expected_id = numeric_ids[0]
        if identity[3] != expected_id:
            raise ValueError(f"returned {key} object identity conflicts")
        object_seen = True
    if not object_seen:
        raise ValueError("returned object URL is absent")


def authorization_destination(grant_id, grant, destination, kind, target_id):
    keys = {key.strip() for key in grant["binds"].split(",")}
    if not {"host", "repository", "target_kind", "target_id"}.issubset(keys):
        raise ValueError("grant must bind host,repository,target_kind,target_id")
    normalized = dict(grant)
    # Preserve existing literal alternatives; the generic owner decides
    # membership against the one actual destination, not the joined spelling.
    normalized["host"] = "|".join(normalized_host(value) for value in grant.get("host", "").split("|"))
    normalized["repository"] = "|".join(normalized_repository(value) for value in grant.get("repository", "").split("|"))
    # Existing generic authority owner remains the only range/default-deny
    # implementation. This derivative keeps original metadata and other binds.
    invocation = {"host": destination[0], "repository": destination[1], "target_kind": kind, "target_id": target_id}
    if "action" in keys:
        invocation["action"] = grant["action"]
    if invalid_assignment(normalized) or invalid_assignment(invocation):
        raise ValueError(f"authorization grant {quoted(grant_id)}: multiline assignment outside supported profile")
    with tempfile.TemporaryDirectory(prefix="implementaudit-external-binding-") as temporary:
        auth_path = os.path.join(temporary, "authorization.txt")
        invocation_path = os.path.join(temporary, "invocation.txt")
        with open(auth_path, "w", encoding="utf-8") as handle:
            handle.write("".join(f"{key}: {value}\n" for key, value in normalized.items()))
        with open(invocation_path, "w", encoding="utf-8") as handle:
            handle.write("".join(f"param.{key}: {value}\n" for key, value in invocation.items()))
        command = ["bash", authorization_helper, "--auth", auth_path, "--invocation", invocation_path]
        if os.name == "nt":
            # Use the Git Bash reader, as for assignment evidence below.
            command = [git_bash(), *(value.replace("\\", "/") for value in command[1:])]
        result = subprocess.run(command, capture_output=True)
        if result.returncode:
            raise ValueError(f"authorization grant {quoted(grant_id)}: effective destination is not authorized")


def captured_python_mutation(node):
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
        return False
    if not (isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess" and node.func.attr == "run"):
        return False
    if not node.args or not isinstance(node.args[0], (ast.List, ast.Tuple)):
        return False
    prefix = node.args[0].elts[:3]
    if len(prefix) != 3 or not all(isinstance(item, ast.Constant) and isinstance(item.value, str) for item in prefix):
        return False
    executable, kind, action = [item.value for item in prefix]
    if executable != "gh" or kind not in DIRECT_ACTIONS or action not in DIRECT_ACTIONS[kind]:
        return False
    return any(item.arg is None or item.arg in {"stdout", "stderr"} or (item.arg == "capture_output" and not (isinstance(item.value, ast.Constant) and item.value.value is False)) for item in node.keywords)


def checked_python_result(statement, variable, in_loop):
    def actual_return(node):
        return isinstance(node, ast.Attribute) and node.attr == "returncode" and isinstance(node.value, ast.Name) and node.value.id == variable
    if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
        call = statement.value
        return isinstance(call.func, ast.Attribute) and call.func.attr == "check_returncode" and isinstance(call.func.value, ast.Name) and call.func.value.id == variable and not call.args and not call.keywords
    if not isinstance(statement, ast.If) or statement.orelse:
        return False
    condition = statement.test
    nonzero = actual_return(condition)
    if isinstance(condition, ast.Compare) and len(condition.ops) == 1 and len(condition.comparators) == 1:
        nonzero = actual_return(condition.left) and isinstance(condition.ops[0], ast.NotEq) and isinstance(condition.comparators[0], ast.Constant) and condition.comparators[0].value == 0
    if not nonzero or not statement.body:
        return False
    last = statement.body[-1]
    # Exact original O4 print(...); break remains admitted. A nested/dead
    # condition or a merely printed token does not create a failure guard.
    return isinstance(last, ast.Raise) or (in_loop and isinstance(last, ast.Break)) or (
        isinstance(last, ast.Expr) and isinstance(last.value, ast.Call)
        and isinstance(last.value.func, ast.Attribute)
        and isinstance(last.value.func.value, ast.Name)
        and last.value.func.value.id == "sys" and last.value.func.attr == "exit"
        and len(last.value.args) == 1 and isinstance(last.value.args[0], ast.Constant)
        and type(last.value.args[0].value) is int and last.value.args[0].value != 0
    )


def check_python_block(code):
    try:
        tree = ast.parse(code)
    except SyntaxError:
        raise ValueError("unsupported Python mutation block syntax")

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        captured = any(item.arg is None or item.arg in {"stdout", "stderr"} or (item.arg == "capture_output" and not (isinstance(item.value, ast.Constant) and item.value.value is False)) for item in node.keywords)
        if not captured:
            continue
        if not (isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess" and node.func.attr == "run" and node.args and isinstance(node.args[0], (ast.List, ast.Tuple))):
            raise ValueError("unsupported captured Python invocation")
        prefix = node.args[0].elts[:3]
        if len(prefix) != 3 or not all(isinstance(item, ast.Constant) and isinstance(item.value, str) for item in prefix):
            raise ValueError("unresolved captured Python operation prefix")
        executable, kind, action = [item.value for item in prefix]
        if executable != "gh":
            raise ValueError("unsupported captured Python executable")
        if kind not in DIRECT_ACTIONS or action not in DIRECT_ACTIONS[kind]:
            # Only known read-only gh forms may be outside the mutation check.
            if (kind, action) not in {("issue", "view"), ("pr", "view"), ("release", "view"), ("label", "list")}:
                if kind != "api":
                    raise ValueError("unsupported captured Python operation")
                try:
                    argv = ast.literal_eval(node.args[0])
                except (ValueError, TypeError):
                    raise ValueError("unresolved captured Python API operation")
                if parse_readonly_options(argv[3:], {"--jq", "--template", "--hostname", "--cache"}, {"--paginate", "--slurp", "--include", "--verbose"}) is None:
                    raise ValueError("unsupported captured Python API mutation")
        if any(item.arg == "shell" and not (isinstance(item.value, ast.Constant) and item.value.value is False) for item in node.keywords):
            raise ValueError("unsupported captured Python shell invocation")


    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.List, ast.Tuple)) or len(node.elts) < 3:
            continue
        prefix = node.elts[:3]
        if not all(isinstance(item, ast.Constant) and isinstance(item.value, str) for item in prefix):
            continue
        executable, kind, action = [item.value for item in prefix]
        if executable != "gh" or kind not in DIRECT_ACTIONS or action not in DIRECT_ACTIONS[kind]:
            continue
        parent = parents.get(node)
        if not (isinstance(parent, ast.Call) and parent.args and parent.args[0] is node and isinstance(parent.func, ast.Attribute) and isinstance(parent.func.value, ast.Name) and parent.func.value.id == "subprocess" and parent.func.attr == "run"):
            raise ValueError("unsupported Python mutation invocation")

    def statements(body, in_loop=False):
        for index, statement in enumerate(body):
            calls = [node for node in ast.walk(statement) if captured_python_mutation(node)]
            if not calls:
                continue
            if isinstance(statement, ast.For):
                try:
                    values = ast.literal_eval(statement.iter)
                except (ValueError, TypeError):
                    raise ValueError("unsupported captured mutation loop")
                if not isinstance(values, (list, tuple)) or statement.orelse:
                    raise ValueError("unsupported captured mutation loop")
                statements(statement.body, in_loop=True)
                continue
            if len(calls) != 1 or not isinstance(statement, (ast.Assign, ast.Expr)) or statement.value is not calls[0]:
                raise ValueError("unsupported captured mutation control flow")
            call = calls[0]
            keyword_names = [item.arg for item in call.keywords]
            if None in keyword_names or len(keyword_names) != len(set(keyword_names)):
                raise ValueError("ambiguous captured mutation options")
            if any(item.arg == "check" and isinstance(item.value, ast.Constant) and item.value.value is True for item in call.keywords):
                continue
            variable = None
            if isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name):
                variable = statement.targets[0].id
            following = body[index + 1] if index + 1 < len(body) else None
            if not variable or not checked_python_result(following, variable, in_loop):
                raise ValueError("captured Python mutation lacks its actual same-block returncode check")
    statements(tree.body)


def check_operation_blocks():
    if not mutation_records:
        return
    for language, code in blocks:
        if language in {"python", "py", "python3"}:
            check_python_block(code)
            continue
        executable_lines = [line.strip() for line in code.splitlines() if line.strip() and not line.lstrip().startswith("#")]
        if language not in {"powershell", "pwsh", "ps1"}:
            if re.search(r"\bgh\b", code) and re.search(r"\b(?:close|reopen|edit|comment|delete|merge|review|create)\b", code):
                raise ValueError("supplied mutation block has an unsupported checked-return grammar")
            continue
        index = 0
        while index < len(executable_lines):
            line = executable_lines[index]
            invocation = re.sub(r"^\$[A-Za-z_][A-Za-z0-9_]*\s*=\s*", "", line)
            invocation = re.sub(r"\s+(?:\*>|[12]?>)\s*\$null\s*$", "", invocation)
            parsed = command_context(invocation, "powershell")
            if not parsed:
                raise ValueError("unsupported compound PowerShell operation statement")
            argv, _ = parsed
            if not argv:
                index += 1
                continue
            effect = effective_mutation(invocation, "powershell")
            if effect:
                following = executable_lines[index + 1] if index + 1 < len(executable_lines) else ""
                if not re.fullmatch(r'''(?i)if\s*\(\s*\$LASTEXITCODE\s+-ne\s+0\s*\)\s*\{\s*(?:throw\s+[^{};]+|exit\s+[1-9][0-9]*)\s*;?\s*\}''', following):
                    raise ValueError("PowerShell mutation lacks its actual same-block LASTEXITCODE check")
                index += 2
                continue
            if argv[0].lower() not in {"write-output", "write-host"}:
                # Unknown captured/suppressed operations are not nonmutating
                # merely because a textual gh prefix failed to match.
                readonly = len(argv) >= 3 and argv[:3] in [["gh", "issue", "view"], ["gh", "pr", "view"], ["gh", "release", "view"], ["gh", "label", "list"]]
                if argv[:2] == ["gh", "api"] and len(argv) >= 3:
                    readonly = parse_readonly_options(argv[3:], {"--jq", "--template", "--hostname", "--cache"}, {"--paginate", "--slurp", "--include", "--verbose"}) is not None
                if not readonly:
                    raise ValueError("unsupported PowerShell operation")
            index += 1


def external_label(value):
    # Match the S11 pre-gate, then require the exact original key.
    return value.translate({304:105,305:105,383:115}).lower()

records = {k:[] for k in ("external-mutation-record","external-authorization-grant","artifact-identity","collision-receipt","external-evidence")}
for line in lines:
    label=external_label(line.partition(":")[0].strip())
    if label in records and ":" in line:
        if not line.startswith(label+":"):
            die(f"malformed {label} row (key must be exactly lowercase '{label}:')")
        records[label].append(line)

def selected(kind, label, keys):
    for line in records[kind]:
        yield parse_segments(line,kind+":",label,keys)

claims = {}
external_keys = {"external-kind", "external-mutation", "external-mutation-record", "external-authorization-grant"}
for line in lines:
    if not line.startswith("claim:"):
        continue
    first,*parts = line.split("|")
    claim_id = first[6:].strip()
    fields = {}
    for part in parts:
        key, sep, value = part.strip().partition(":")
        if not sep:continue
        key = key.strip()
        if external_label(key) in external_keys:
            if key not in external_keys:
                die(f"claim {quoted(claim_id)}: malformed external field {ascii(key)}")
            if key in fields:
                die(f"claim {quoted(claim_id)}: duplicate field '{key}'")
        fields.setdefault(key,value.strip())
    claims[claim_id] = fields

mutation_fields = [
    "runner", "target-kind", "target-id", "mutation-command",
    "mutation-exit", "mutation-evidence", "readback-command",
    "readback-exit", "readback-file", "readback-sha256",
    "readback-field", "expected-value", "observed-value",
    "readback-evidence",
]
mutation_records = {}
mutation_effects = {}
mutation_payloads = {}
record_dir = os.path.realpath(os.path.dirname(path))
target_kinds = {"issue", "pr", "milestone", "label", "release", "release-asset"}

grant_fields = ["record-file", "record-sha256"]
authorization_grants = {}
for grant_id, fields in selected("external-authorization-grant", "external authorization grant", grant_fields):
    if grant_id in authorization_grants:
        die(f"duplicate external-authorization-grant ID '{quoted(grant_id)}'")
    record_name = fields["record-file"]
    if not substantive(record_name) or os.path.basename(record_name) != record_name or "/" in record_name or "\\" in record_name:
        die(f"authorization grant {quoted(grant_id)}: record-file must be a bare relative filename")
    record_path = os.path.join(record_dir, record_name)
    if os.path.islink(record_path) or not os.path.isfile(record_path):
        die(f"authorization grant {quoted(grant_id)}: record-file is missing, symlinked, or non-regular")
    record_data = open(record_path, "rb").read()
    record_sha = fields["record-sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", record_sha) or hashlib.sha256(record_data).hexdigest() != record_sha:
        die(f"authorization grant {quoted(grant_id)}: record SHA-256 is malformed or mismatched")
    try:
        rows = [raw.split(":", 1) for raw in record_data.decode("utf-8-sig").splitlines() if raw.strip()]
    except UnicodeDecodeError:
        die(f"authorization grant {quoted(grant_id)}: record-file must be UTF-8")
    if any(len(row) != 2 for row in rows):
        die(f"authorization grant {quoted(grant_id)}: record line is malformed")
    pairs = [(key.strip(), value.strip()) for key, value in rows]
    grant = dict(pairs)
    required = {"source", "grant_quote", "lifecycle", "action", "binds", "target_kind", "target_id"}
    if (len(grant) != len(pairs) or any(not grant.get(key) for key in required)
            or not substantive(grant["source"]) or not substantive(grant["grant_quote"])
            or grant["lifecycle"] != "standing-authorization"):
        die(f"authorization grant {quoted(grant_id)}: grant source or binding metadata is incomplete")
    bound_keys = [key.strip() for key in grant["binds"].split(",") if key.strip()]
    if len(bound_keys) != len(set(bound_keys)) or not {"target_kind", "target_id"}.issubset(bound_keys):
        die(f"authorization grant {quoted(grant_id)}: binds must uniquely include target_kind,target_id")
    if grant["target_kind"] not in target_kinds or not substantive(grant["target_id"]) or not re.fullmatch(r"\S+", grant["target_id"]):
        die(f"authorization grant {quoted(grant_id)}: target binding is invalid")
    authorization_grants[grant_id] = grant

for record_id, fields in selected("external-mutation-record", "external mutation", mutation_fields):
    if record_id in mutation_records:
        die(f"duplicate external-mutation-record ID '{quoted(record_id)}'")
    mutation_records[record_id] = fields

    runner = fields["runner"]
    if runner not in {"python", "bash", "powershell"}:
        die(f"external mutation {quoted(record_id)}: invalid runner '{quoted(runner)}'")
    target_kind = fields["target-kind"]
    if target_kind not in target_kinds:
        die(f"external mutation {quoted(record_id)}: invalid target-kind '{quoted(target_kind)}'")
    target_id = fields["target-id"]
    if not substantive(target_id) or not re.fullmatch(r"\S+", target_id):
        die(f"external mutation {quoted(record_id)}: target-id must be one nonempty token")
    mutation_command = fields["mutation-command"]
    readback_command = fields["readback-command"]
    if re.search(r"\becho\b", mutation_command, re.IGNORECASE):
        die(f"external mutation {quoted(record_id)}: mutation-command cannot use echo as evidence")
    effect = effective_mutation(mutation_command, runner)
    if effect is None:
        die(f"external mutation {quoted(record_id)}: mutation-command is not an approved structural mutation")
    effective_action, effective_kind, effective_id = effect
    if effective_kind != target_kind or effective_id != target_id:
        die(
            f"external mutation {quoted(record_id)}: mutation-command effective target "
            f"{effective_kind} '{quoted(effective_id)}' does not match declared {target_kind} '{quoted(target_id)}'"
        )
    mutation_effects[record_id] = effect
    if runner == "python" and "subprocess.run" not in mutation_command:
        die(f"external mutation {quoted(record_id)}: python mutation-command must use subprocess.run")
    if fields["mutation-exit"] != "0":
        die(f"external mutation {quoted(record_id)}: mutation-exit must be 0, got '{quoted(fields['mutation-exit'])}'")
    if not substantive(fields["mutation-evidence"]):
        die(f"external mutation {quoted(record_id)}: mutation-evidence must be nonempty")

    if mutation_command == readback_command:
        die(f"external mutation {quoted(record_id)}: readback-command must be distinct from mutation-command")
    if re.search(r"\becho\b", readback_command, re.IGNORECASE):
        die(f"external mutation {quoted(record_id)}: readback-command cannot use echo")
    if not approved_readback_query(readback_command, runner, target_kind, target_id):
        die(f"external mutation {quoted(record_id)}: readback-command is not an approved read-only {target_kind} query")
    if fields["readback-exit"] != "0":
        die(f"external mutation {quoted(record_id)}: readback-exit must be 0, got '{quoted(fields['readback-exit'])}'")
    if not substantive(fields["readback-evidence"]):
        die(f"external mutation {quoted(record_id)}: readback-evidence must be nonempty")
    if fields["readback-evidence"] == fields["mutation-evidence"]:
        die(f"external mutation {quoted(record_id)}: readback-evidence must differ from mutation-evidence")

    witness_name = fields["readback-file"]
    if not re.fullmatch(r"[^/\\]+\.json", witness_name) or witness_name in {".", ".."}:
        die(f"external mutation {quoted(record_id)}: readback-file must be a bare relative JSON basename, got '{quoted(witness_name)}'")
    witness_path = os.path.abspath(os.path.join(record_dir, witness_name))
    try:
        contained = os.path.commonpath([record_dir, witness_path]) == record_dir
    except ValueError:
        contained = False
    if not contained:
        die(f"external mutation {quoted(record_id)}: readback-file escapes the record directory")
    if os.path.islink(witness_path):
        die(f"external mutation {quoted(record_id)}: readback-file '{witness_name}' must not be a symlink")
    if not os.path.isfile(witness_path):
        die(f"external mutation {quoted(record_id)}: readback-file '{quoted(witness_name)}' is not a regular file")
    canonical_witness = os.path.realpath(witness_path)
    try:
        canonical_contained = os.path.commonpath([record_dir, canonical_witness]) == record_dir
    except ValueError:
        canonical_contained = False
    if not canonical_contained:
        die(f"external mutation {quoted(record_id)}: canonical readback-file escapes the record directory")

    expected_sha = fields["readback-sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha):
        die(f"external mutation {quoted(record_id)}: readback-sha256 must be 64 lowercase hex")
    try:
        with open(canonical_witness, "rb") as witness:
            witness_bytes = witness.read()
    except OSError:
        die(f"external mutation {quoted(record_id)}: readback-file '{witness_name}' is not readable")
    actual_sha = hashlib.sha256(witness_bytes).hexdigest()
    if actual_sha != expected_sha:
        die(f"external mutation {quoted(record_id)}: readback SHA-256 does not match {witness_name}")

    readback_field = fields["readback-field"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", readback_field):
        die(f"external mutation {quoted(record_id)}: readback-field must name one top-level field")
    try:
        payload = json.loads(
            witness_bytes.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
    except DuplicateKey as error:
        die(f"external mutation {quoted(record_id)}: readback JSON contains duplicate object key '{quoted(error.args[0])}'")
    except NonStandardConstant as error:
        die(f"external mutation {quoted(record_id)}: readback JSON contains non-standard constant '{error.args[0]}'")
    except (UnicodeError, json.JSONDecodeError):
        die(f"external mutation {quoted(record_id)}: readback-file is not valid UTF-8 JSON")
    if not isinstance(payload, dict):
        die(f"external mutation {quoted(record_id)}: readback JSON must be a top-level object")
    if readback_field not in payload:
        die(f"external mutation {quoted(record_id)}: readback JSON has no top-level field '{readback_field}'")
    parsed = scalar_text(payload[readback_field])
    if parsed is None:
        die(f"external mutation {quoted(record_id)}: readback field '{readback_field}' must be scalar")
    observed = fields["observed-value"]
    expected = fields["expected-value"]
    if parsed != observed:
        die(f"external mutation {quoted(record_id)}: parsed readback field '{readback_field}' value '{quoted(parsed)}' does not match observed '{quoted(observed)}'")
    if observed != expected:
        die(f"external mutation {quoted(record_id)}: observed value '{quoted(observed)}' does not match expected '{quoted(expected)}'")
    if not substantive(observed):
        die(f"external mutation {quoted(record_id)}: expected-value and observed-value must be nonempty")
    mutation_payloads[record_id] = payload


referenced_grants = set()
for claim_id, fields in claims.items():
    if external_keys.isdisjoint(fields):
        continue
    kind = fields.get("external-kind")
    if kind not in {"observation", "mutation"}:
        die(f"claim {quoted(claim_id)}: verified external surface requires external-kind observation or mutation")
    if kind=="observation":
        if fields.get("external-mutation")=="true":
            die(f"claim {quoted(claim_id)}: external-mutation true requires external-kind mutation")
        continue
    for key, candidates in (("external-mutation-record",mutation_records),("external-authorization-grant",authorization_grants)):
        if not fields.get(key):
            die(f"claim {quoted(claim_id)}: external mutation requires {key}")
        if fields[key] not in candidates:
            die(f"claim {quoted(claim_id)}: {key} '{quoted(fields[key])}' does not resolve exactly once")
    grant_id = fields["external-authorization-grant"]
    referenced_grants.add(grant_id)
    grant = authorization_grants[grant_id]
    action,kind,target = mutation_effects[fields["external-mutation-record"]]
    for key,label,value in (("action","action",action),("target_kind","target kind",kind),("target_id","target",target)):
        if grant[key]!=value:
            die(f"authorization grant {quoted(grant_id)}: {key} '{quoted(grant[key])}' does not bind mutation {label} '{quoted(value)}'")

# Join only after the original structural/integrity/authority diagnostics.
for claim_id, claim in claims.items():
    if claim.get("external-kind") != "mutation":
        continue
    record_id = claim["external-mutation-record"]
    fields = mutation_records[record_id]
    grant_id = claim["external-authorization-grant"]
    _, kind, target_id = mutation_effects[record_id]
    try:
        destination = mutation_destination(fields["mutation-command"], fields["runner"])
        readback_destination = readback_query(fields["readback-command"], fields["runner"], kind, target_id, require_destination=True, expected_field=fields["readback-field"], payload=mutation_payloads[record_id])
        if destination != readback_destination:
            raise ValueError("mutation and readback destinations conflict")
        received_object_destination(mutation_payloads[record_id], kind, target_id, destination)
        authorization_destination(grant_id, authorization_grants[grant_id], destination, kind, target_id)
    except (ValueError, UnicodeError, OSError) as error:
        die(f"external mutation {quoted(record_id)}: destination binding rejected ({error})")
try:
    check_operation_blocks()
except ValueError as error:
    die(f"external mutation block: {error}")


unused_grants = sorted(set(authorization_grants) - referenced_grants)
if unused_grants:
    die(f"external authorization grant rows must be referenced by mutation claims; dangling={unused_grants}")


artifact_fields = ["sha256"]
artifacts = {}
for name, fields in selected("artifact-identity", "artifact identity", artifact_fields):
    digest = fields["sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        die(f"artifact identity '{quoted(name)}': sha256 must be 64 lowercase hex")
    artifacts.setdefault(name, []).append(digest)


receipt_fields = ["hashes", "reason"]
receipts = {}
for name, fields in selected("collision-receipt", "collision receipt", receipt_fields):
    if name in receipts:
        die(f"duplicate collision-receipt for '{quoted(name)}'")
    hashes = fields["hashes"].split(",") if fields["hashes"] else []
    if any(not re.fullmatch(r"[0-9a-f]{64}", item) for item in hashes):
        die(f"collision receipt '{quoted(name)}': hashes must be comma-separated 64 lowercase hex values")
    if len(hashes) != len(set(hashes)):
        die(f"collision receipt '{quoted(name)}' hash set does not exactly match observed hashes")
    if not substantive(fields["reason"]):
        die(f"collision receipt '{quoted(name)}': reason must be nonempty")
    receipts[name] = set(hashes)


for name, hashes in artifacts.items():
    observed_hashes = set(hashes)
    if len(observed_hashes) > 1 and name not in receipts:
        die(f"artifact identity '{quoted(name)}' has {len(observed_hashes)} distinct hashes but no collision receipt")
    if name in receipts and receipts[name] != observed_hashes:
        die(f"collision receipt '{quoted(name)}' hash set does not exactly match observed hashes")
for name in receipts:
    if name not in artifacts or len(set(artifacts[name])) < 2:
        die(f"collision receipt '{quoted(name)}' does not name an observed collision")


external_evidence_fields = [
    "bytes", "mtime", "liveness", "still-producing", "use",
    "closure-bytes", "closure-mtime",
]
evidence_ids = set()
for evidence_id, fields in selected("external-evidence", "external evidence", external_evidence_fields):
    if evidence_id in evidence_ids:
        die(f"duplicate external-evidence ID '{quoted(evidence_id)}'")
    evidence_ids.add(evidence_id)
    if not re.fullmatch(r"[0-9]+", fields["bytes"]):
        die(f"external evidence {quoted(evidence_id)}: bytes must be a nonnegative integer")
    if not valid_timestamp(fields["mtime"]):
        die(f"external evidence {quoted(evidence_id)}: invalid mtime '{quoted(fields['mtime'])}' (expected RFC3339 UTC whole-second timestamp)")
    if fields["liveness"] not in {"snapshot", "terminal"}:
        die(f"external evidence {quoted(evidence_id)}: invalid liveness '{quoted(fields['liveness'])}'")
    if fields["still-producing"] not in {"true", "false"}:
        die(f"external evidence {quoted(evidence_id)}: still-producing must be true or false")
    if fields["use"] not in {"orientation", "terminal"}:
        die(f"external evidence {quoted(evidence_id)}: use must be orientation or terminal")
    closure_bytes = fields["closure-bytes"]
    closure_mtime = fields["closure-mtime"]
    if closure_bytes != "none" and not re.fullmatch(r"[0-9]+", closure_bytes):
        die(f"external evidence {quoted(evidence_id)}: closure-bytes must be a nonnegative integer or none")
    if closure_mtime != "none" and not valid_timestamp(closure_mtime):
        die(f"external evidence {quoted(evidence_id)}: invalid closure-mtime '{quoted(closure_mtime)}'")
    if fields["use"] == "terminal":
        if fields["still-producing"] == "true":
            die(f"external evidence {quoted(evidence_id)}: still-producing snapshot cannot support terminal use")
        if closure_bytes == "none" or closure_mtime == "none":
            die(f"external evidence {quoted(evidence_id)}: terminal use requires closure bytes and mtime")
        if closure_bytes != fields["bytes"] or closure_mtime != fields["mtime"]:
            die(f"external evidence {quoted(evidence_id)}: closure re-stat does not match original bytes and mtime")


if len(headings) > 1:
    die("proposed commit message: duplicate canonical headings")
if headings:
    lines = original
    index = headings[0] + 1
    while index < len(lines) and not lines[index].strip():
        index += 1
    if index >= len(lines) or not re.fullmatch(r"```[A-Za-z0-9_-]*", lines[index]):
        die("proposed commit message: missing fenced block boundaries")
    index += 1
    block = []
    while index < len(lines) and lines[index] != "```":
        block.append(lines[index])
        index += 1
    if index >= len(lines):
        die("proposed commit message: missing fenced block boundaries")
    block_text = "\n".join(block)
    makes_claim = bool(re.search(r"[0-9]|\b(?:pass|fail|fixed|verified|closed|refuted|machine-checked)\b", block_text, re.IGNORECASE))
    anchors = []
    malformed_anchor = False
    for block_line in block:
        if "Evidence anchor:" not in block_line:
            continue
        match = re.fullmatch(r"Evidence anchor: claim:([A-Za-z0-9._-]+)", block_line)
        if match:
            anchors.append(match.group(1))
        else:
            malformed_anchor = True
    if malformed_anchor and not makes_claim:
        die("proposed commit message: exactly one well-formed Evidence anchor is allowed")
    if makes_claim and (malformed_anchor or len(anchors) != 1):
        die("proposed commit message: digit or verdict claim requires exactly one Evidence anchor: claim:<Claim-ID>")
    if anchors:
        if malformed_anchor or len(anchors) != 1:
            die("proposed commit message: exactly one well-formed Evidence anchor is allowed")
        claim_id = anchors[0]
        if claim_id not in claims:
            die(f"proposed commit message: Evidence anchor claim '{quoted(claim_id)}' is unresolved")
        claim = claims[claim_id]
        if claim.get("status") != "verified":
            die(f"proposed commit message: Evidence anchor claim '{quoted(claim_id)}' is not verified")
        if claim.get("evidence-surface") not in {"source", "generated-artifact", "package", "installed-payload", "running-local-service", "deployed-service", "api", "user-visible", "publication"}:
            die(f"proposed commit message: Evidence anchor claim '{quoted(claim_id)}' has no checkable evidence surface")
PY
)"; then
    [ -n "$schema_error" ] || schema_error="external-state schema validation failed without a diagnostic"
    fail "$schema_error"
  fi
fi

# Known mutation residue constrains this same closure owner. This read-only
# join does not establish durable completion or perform a recovery effect.
mutation_run="${steer_dir:-$(dirname "$file")}"
# Both closure routes select the same live residual table. Each caller
# retains its own physical read, identity checks and final observation.
residual_python() {
  { record_syntax; cat <<'PY'
import datetime as dt
import hashlib,json,math,os,re,stat,subprocess,sys,tempfile
from pathlib import Path
views = Path(sys.argv.pop())

def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            refuse("duplicate JSON key: " + quoted(key))
        result[key] = value
    return result


def decode(raw):
    def finite(value):
        number = float(value)
        if not math.isfinite(number):
            refuse("nonfinite JSON number")
        return number
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_float=finite,
                      parse_constant=lambda value: refuse("nonfinite JSON"))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def common(info):
    # Windows has a creation time as st_ctime for a path and, from CPython
    # 3.12, a change time for an open file. Compare it only within one kind.
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size, info.st_mtime_ns)


def signature(info):
    return (*common(info), info.st_ctime_ns)


def no_alias(path):
    for node in (path, *path.parents):
        info = node.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            refuse("aliased receiving input: " + str(path))


def read(path, optional=False, limit=None):
    path = Path(os.path.abspath(path))
    if optional and not os.path.lexists(path):
        if path in snapshots and snapshots[path] is not None:
            refuse("receiving input disappeared")
        snapshots[path] = None
        return None
    no_alias(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        refuse("nonregular receiving input: " + str(path))
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as handle:
        opened = os.fstat(handle.fileno())
        if not stat.S_ISREG(opened.st_mode):
            refuse("nonregular opened receiving input")
        if limit is not None and opened.st_size>limit:
            refuse("oversized closing input")
        raw = handle.read() if limit is None else handle.read(limit+1)
        if limit is not None and len(raw)>limit:
            refuse("oversized closing input")
        after = os.fstat(handle.fileno())
    if (common(before) != common(opened) or signature(opened) != signature(after)
            or signature(before) != signature(path.lstat())):
        refuse("receiving input changed during read")
    value = (raw, signature(after))
    if path in snapshots and snapshots[path] != value:
        refuse("receiving input changed during receiving")
    snapshots[path] = value
    return raw


def retained(path, name, limit=None):
    # Keep the physical checks and final observations. Never act on a later
    # version of the report or a different selected residual table.
    observed = read(path,limit=limit)
    copy = views / name
    if name == "state" and not copy.exists():
        with copy.open("xb") as output:
            output.write(observed)
    raw = copy.read_bytes()
    if observed != raw:
        refuse("receiving input changed during receiving")
    return raw


def relative(name):
    if not isinstance(name, str) or not name or "\\" in name or any(c in name for c in "\x00\r\n") or Path(name).is_absolute() or any(x in {"", ".", ".."} for x in name.split("/")):
        refuse("receiving dependency requires a literal run-relative path")
    return root / name


def exact_file(name, expected):
    if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected):
        refuse("receiving input requires an exact SHA-256")
    if isinstance(name, str) and not substantive(name):
        refuse("receiving input requires a substantive filename")
    raw=read(relative(name))
    if digest(raw)!=expected or not raw.strip():
        refuse("receiving dependency digest differs or evidence is empty")
    return raw


def run(command):
    if os.name == "nt" and str(command[0]) == "bash":
        command = [git_bash(), *(str(value).replace("\\", "/") for value in command[1:])]
    result = subprocess.run(list(map(str, command)), capture_output=True, timeout=10)
    if result.returncode:
        # The child owns the message and its encoding. Only the envelope is ours.
        sys.stdout.buffer.write(b"receiving owner refused: " + result.stdout.rstrip(b"\r\n")
                                + b" " + result.stderr.rstrip(b"\r\n") + b"\n")
        raise SystemExit(1)
    import io
    return io.TextIOWrapper(io.BytesIO(result.stdout)).read()


def bind_assignment(helper,name,values):
    if invalid_assignment(values):
        refuse("multiline assignment outside supported profile")
    with tempfile.TemporaryDirectory(prefix="assignment-") as directory:
        invocation=Path(directory)/"invocation.txt"
        invocation.write_text("".join(f"param.{k}: {v}\n" for k,v in values.items()),encoding="utf-8")
        # Project only live parameters from the re-observed, hash-bound grant.
        grant=Path(directory)/"grant.txt"
        # The direct reader consumes one signature. Re-emit it on the
        # projection so a second literal character survives that boundary.
        original=read(relative(name))
        codec="utf-8-sig" if original.startswith(b"\xef\xbb\xbf") else "utf-8"
        selected=live_lines(original.decode(codec),boundaries=True)
        grant.write_bytes(("\n".join(selected)+"\n").encode(codec))
        run(["bash",helper,"--auth",grant,"--invocation",invocation])


def authority_fields(raw,action):
    keys={"source","issued_at","grant_quote","scope","action"}
    data={}
    for line in live_lines(raw.decode("utf-8-sig")):
        key,sep,value=line.partition(":")
        key=key.casefold()
        if key in keys:
            if not sep or key in data or not value.strip() or (key in {"source","grant_quote","scope"} and not substantive(value)):
                refuse("ambiguous authority metadata")
            data[key]=value.strip()
    if data.keys()!=keys or data["action"]!=action:
        refuse("missing authority metadata or wrong action")
    date=data["issued_at"]
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",date):
        refuse("invalid authority date")
    try:dt.date.fromisoformat(date)
    except ValueError:refuse("invalid authority date")
    return data


def declarations_for(text,kind):
    # A decision about the past stays text in a code block. A returned
    # mutation counts there as every other record of the report does.
    records=report_record if kind=="mutation-return" else None
    return (line for _,line in iter_declarations(text.removeprefix("\ufeff").splitlines(),records=records)
            if re.match(r"(?i)^\s*"+kind+r"\b",line))


def bindings(text,kind,keys):
    seen=set()
    rows=[]
    for line in declarations_for(text,kind):
        if not line.startswith(kind+":"):
            refuse(kind+" must use its exact unindented key")
        fields={}
        for part in line.split("|"):
            key,sep,value=part.strip().partition(":")
            if not sep or key in fields or not value.strip() or (key=="residual" and not substantive(value)):
                refuse("malformed or duplicate "+kind+" field")
            fields[key]=value.strip()
        if fields.keys()!=keys or not re.fullmatch(r"[A-Za-z0-9._-]+",fields[kind]):
            refuse(kind+" requires the exact binding fields")
        if fields[kind] in seen:
            refuse("duplicate "+kind+" identity")
        seen.add(fields[kind])
        rows.append(fields)
    return rows


def residual_table(raw, fail):
    active=False
    sections=0
    header=["Residual","Consequential","Disposition","Owner / policy ref","Evidence"]
    found=False
    rows=[]
    selected=list(live_lines(raw.decode("utf-8-sig")))
    titles={name.lower():name for name in ['Occurrence resolution and residuals']}
    for heading in selected:
        if "##" not in heading:
            continue
        if re.fullmatch(r"##[ \t]+(?:"+"|".join(titles)+r")[ \t]*",heading,re.ASCII|re.I):
            continue
        folded=re.sub(r"[ \t\x1f\xa0\u1680\u2000-\u200a\u202f\u205f\u3000]+"," ",heading).strip(" ")
        if folded.startswith("## "):
            title=folded[3:].translate({304:105,305:105,383:115,8490:107})
            if title.isascii() and title.lower() in titles:
                fail("STATE.md unsupported section heading: "+titles[title.lower()])
    for line in selected:
        if line.startswith(("## ","##\t")):
            active=bool(re.fullmatch(r"##[ \t]+Occurrence resolution and residuals[ \t]*",line,re.I|re.ASCII))
            sections+=active
        elif active and line.lstrip().startswith("|"):
            cells=[v.strip() for v in re.split(r"(?<!\\)\|",re.sub(r"^\|+|(?<!\\)\|+$","",line.strip()))]
            if cells==header:
                if found:fail("duplicate selected STATE residual table")
                found=True
            elif found and not all(re.fullmatch(r":?-+:?",v) for v in cells):
                if len(cells)!=len(header):fail("ambiguous selected STATE residual row")
                rows.append(dict(zip(header,cells)))
    if sections!=1:fail("expected one selected STATE residual section")
    return rows
PY
    cat
  } | "${py_cmd[@]}" -I -X utf8 - "$@" "$views"
}

# Select obligations from the same live declarations as their receivers.
# This necessary condition admits candidate key starts, including splitlines boundaries,
# Unicode space and the non-ASCII i/s variants of case-insensitive keys.
# Only declarations_for selects obligations or interprets live records.
obligations=
possible="$(LC_ALL=C awk '
  {
    if (NR==1) sub(/^\357\273\277/,"")
    n=split($0,parts,/\r|\013|\014|[\034-\036]|\302\205|\342\200[\250\251]/)
    for(i=1;i<=n;i++){
      key=tolower(parts[i])
      sub(/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*/,"",key)
      gsub(/\304[\260\261]/,"i",key)
      gsub(/\305\277/,"s",key)
      if(key~/^(mutation-return|deferral-resolution|resolved-history)([^a-z0-9_]|$)/) found=1
    }
  }
  END {print (found ? "yes" : "no")}
' < "$report_source")" || fail "closure input read failed"
if [ "$possible" = yes ]; then
  ensure_python
  obligations="$(residual_python "$report_source" <<'PYSELECT'
try:
    text = Path(sys.argv[1]).read_bytes().decode("utf-8")
except (OSError,UnicodeError):
    raise SystemExit(1)
selected = {kind:rows for kind in ("mutation-return","deferral-resolution","resolved-history")
            if (rows:=list(declarations_for(text,kind)))}
(views/"obligations").write_bytes(json.dumps(selected).encode())
print("SELECTED",*selected)
PYSELECT
)" || fail "closure input read failed"
  case "$obligations" in SELECTED|"SELECTED "*) ;; *) fail "closure input read failed" ;; esac
else
  [ "$possible" = no ] || fail "closure input read failed"
fi

if [ -e "$mutation_run/mutation-transactions" ] || [ -L "$mutation_run/mutation-transactions" ] || [[ $obligations == *mutation-return* ]]; then
  ensure_python
  mutation_owner="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  if ! mutation_receiving="$(residual_python "$mutation_run" "$file" "$selected_state" "$mutation_owner" <<'PYMUTATION'
from pathlib import PurePosixPath
root, closure, selected_state, owner = (Path(os.path.abspath(p)) if p else None for p in sys.argv[1:])
snapshots = {}
directories = {}
proof_evidence = set()
held = {"RECOVERY_REQUIRED", "ROLLBACK_CONFLICT", "ROLLBACK_FAILED_WITH_RESIDUE", "POST_COMMIT_DRIFT", "UNKNOWN"}
exits = {"COMMITTED": 0, "NO_CHANGE": 0, "REJECTED_NO_MUTATION": 64, "CONFLICT_REBASE": 65,
         "MUTATION_FAILED_NO_STATE_CHANGE": 70, "MUTATION_FAILED_ROLLED_BACK": 71,
         "POST_STATE_MISMATCH_ROLLED_BACK": 72, "RECOVERY_REQUIRED": 73, "ROLLBACK_CONFLICT": 74,
         "ROLLBACK_FAILED_WITH_RESIDUE": 75, "POST_COMMIT_DRIFT": 76, "UNSUPPORTED_OWNER_DECISION": 77, "UNKNOWN": 78}
terminal = {"deferred", "transferred", "owner-assigned", "risk-accepted", "validated-resolved"}


def refuse(message):
    raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def children(path, optional=False):
    if optional and not os.path.lexists(path):
        value = None
    else:
        no_alias(path)
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode):
            refuse("mutation namespace is not a directory")
        value = (signature(info), tuple(sorted(p.name for p in path.iterdir())))
    if path in directories and directories[path] != value:
        refuse("mutation namespace changed during receiving")
    directories[path] = value
    return [] if value is None else [path / name for name in value[1]]


def transaction_custody(tx):
    # Bind the actual retained auxiliary population, excluding only the selected
    # disposition itself so its creation has no self-referential digest.
    identities = {}
    todo = [tx]
    while todo:
        directory = todo.pop()
        for path in children(directory):
            if path == tx / "disposition.json":
                continue
            no_alias(path)
            info = path.lstat()
            name = path.relative_to(tx).as_posix()
            if stat.S_ISDIR(info.st_mode):
                identities[name] = {"kind": "directory", "device": info.st_dev, "inode": info.st_ino}
                todo.append(path)
            else:
                raw = read(path)
                identities[name] = {"kind": "regular", "device": info.st_dev, "inode": info.st_ino,
                    "link_count": info.st_nlink, "byte_length": len(raw), "sha256": digest(raw)}
    return digest(canonical(identities))


result_keys = set("schema transaction_id claim_id phase step authority_binding_sha256 coordination_scope operation status reason_code source_path destination_path pre_identities candidate_identities post_identities planned_effect_set planned_effect_set_sha256 actual_effect_set residue".split())
authority_keys = set("schema transaction_id created_at_utc claim phase operation source destination observations planned_effect_set planned_effect_set_sha256".split())
journal_keys = set("schema transaction_id authority_sha256 status pre_identities candidate_identities current_identities planned_effect_set_sha256 actual_effect_set residue updated_at_utc".split())


def shape(record, family, keys, result=False):
    if not isinstance(record, dict) or record.get("schema") not in {family + ".v2", family + ".v3"}:
        refuse("unsupported mutation record schema")
    extra = set()
    if record["schema"].endswith(".v3"):
        extra = {"identity_bindings", "authority_publication_guard", "generation_fence_disposition"}
        if result:
            extra |= {"retry_permitted", "terminal_closure_claim"}
            if record.get("retry_permitted") is not False or record.get("terminal_closure_claim") != ("PROHIBITED" if record.get("status") == "UNKNOWN" else "NOT_ASSERTED"):
                refuse("protected mutation retry/closure constraint differs")
        if not isinstance(record.get("identity_bindings"), dict) or not isinstance(record.get("generation_fence_disposition"), str):
            refuse("malformed protected mutation identity")
        bindings = record["identity_bindings"]
        if set(bindings) != {"operation", "attempt", "effect", "controller", "generation", "target"}:
            refuse("protected mutation identity namespaces differ")
        if record["generation_fence_disposition"] not in {"NOT_EVALUATED", "NOT_APPLICABLE", "UNKNOWN", "REJECTED", "VERIFIED"}:
            refuse("unknown protected mutation fence disposition")
        guard = record["authority_publication_guard"]
        if guard is not None:
            if not isinstance(guard, dict) or set(guard) != {"state", "method", "git_common_dir", "expected_refs", "head_symbolic_ref", "scope", "remaining_lock_paths"} or guard["state"] not in {"NOT_APPLICABLE", "PLANNED", "HELD", "RELEASED", "RELEASE_UNCERTAIN"} or guard["method"] != "GIT_VERIFY_ONLY_PREPARED_TRANSACTION" or guard["scope"] != "GOVERNED_HELPER_ROUTED_WRITERS_ONLY" or not isinstance(guard["expected_refs"], dict) or not isinstance(guard["remaining_lock_paths"], list):
                refuse("malformed protected mutation guard evidence")
    if set(record) != keys | extra:
        refuse("mutation record fields differ from its version")


def plan(record):
    rows = record["planned_effect_set"]
    if not isinstance(rows, list) or digest(canonical(rows)) != record["planned_effect_set_sha256"]:
        refuse("mutation effect-plan digest differs")
    allowed = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"scope", "path", "roles", "allowed_effects", "retention"}:
            refuse("malformed mutation planned effect")
        scopes = {"repo", "git-common"} if record["schema"].endswith(".v3") else {"repo"}
        if row["scope"] not in scopes or not isinstance(row["path"], str) or not row["path"]:
            refuse("mutation planned effect scope differs")
        key = (row["scope"], row["path"])
        if key in allowed or not all(isinstance(row[k], list) and all(isinstance(v, str) for v in row[k]) and row[k] == sorted(set(row[k])) for k in ("roles", "allowed_effects")):
            refuse("ambiguous mutation planned effect")
        allowed[key] = set(row["allowed_effects"])
        if row["scope"] == "git-common":
            expected = ({"create", "unlink", "lock-attempt"}, "transient") if row["roles"] == ["authority-ref-lock"] else ({"mkdir"}, "durable") if row["roles"] == ["authority-ref-directory"] else None
            if expected is None or (allowed[key], row["retention"]) != expected:
                refuse("protected mutation auxiliary plan differs")
    if rows != sorted(rows, key=lambda row: (row["scope"], row["path"])):
        refuse("mutation plan order differs from its producer")
    return allowed


def identity(value, nullable=False):
    if value is None and nullable:
        return
    if not isinstance(value, dict) or value.get("kind") not in {"absent", "regular", "directory", "symlink", "other"}:
        refuse("malformed mutation physical identity")
    keys = {"kind"} if value["kind"] == "absent" else {"kind", "device", "inode", "link_count"}
    if value["kind"] == "regular":
        keys |= {"sha256", "byte_length"}
        if not isinstance(value.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", value["sha256"]):
            refuse("mutation identity digest differs")
    if set(value) != keys or any(type(value[key]) is not int or value[key] < 0 for key in keys & {"device", "inode", "link_count", "byte_length"}):
        refuse("mutation physical identity fields differ")


def effects(record, allowed):
    if not isinstance(record["actual_effect_set"], list) or not isinstance(record["residue"], list):
        refuse("mutation effect/residue population is not a list")
    for index, row in enumerate(record["actual_effect_set"], 1):
        if not isinstance(row, dict) or set(row) != {"sequence", "scope", "path", "effect", "before", "after", "outcome"}:
            refuse("malformed mutation observed effect")
        outcomes = {"applied", "not-applied"}
        if record["schema"].endswith(".v3") and row["scope"] == "git-common" and row["effect"] == "lock-attempt":
            outcomes.add("unknown")
        if type(row["sequence"]) is not int or row["sequence"] != index or row["outcome"] not in outcomes or row["effect"] not in allowed.get((row["scope"], row["path"]), ()):
            refuse("mutation observed effect differs from its plan")
        identity(row["before"], True)
        identity(row["after"], True)
    seen = set()
    for row in record["residue"]:
        if not isinstance(row, dict) or set(row) != {"scope", "path", "identity", "custody"} or row["scope"] != "repo" or row["custody"] != "run-owner-required" or not isinstance(row["identity"], dict):
            refuse("malformed mutation residue identity/custody")
        key = (row["scope"], row["path"])
        if key not in allowed or key in seen:
            refuse("mutation residue escapes or duplicates its plan")
        seen.add(key)
        identity(row["identity"])


def unsettled_auxiliary(record):
    # A saved result excludes its own later publication. Inspect other
    # source-defined cleanup duties without requiring that impossible suffix.
    by_path = {}
    for row in record["actual_effect_set"]:
        if row["outcome"] == "unknown":
            return True
        if row["outcome"] == "applied":
            by_path.setdefault((row["scope"], row["path"]), []).append(row)
    cleanup_roles = {"path-lock", "journal", "backup", "stage", "journal-temp", "result-temp", "authority-ref-lock"}
    for row in record["planned_effect_set"]:
        if not cleanup_roles.intersection(row["roles"]):
            continue
        occupied = False
        for event in by_path.get((row["scope"], row["path"]), []):
            # replace can either remove or restore this path. Receive its
            # observation, including coalesced roles, instead of its verb.
            if isinstance(event["after"], dict):
                occupied = event["after"]["kind"] != "absent"
            elif event["effect"] != "fsync":
                occupied = True
        if occupied:
            return True
    return False


def protected_hold(record):
    if not record or not record["schema"].endswith(".v3"):
        return False
    guard = record["authority_publication_guard"]
    return record["generation_fence_disposition"] in {"UNKNOWN", "REJECTED"} or bool(guard and
        (guard["state"] in {"PLANNED", "HELD", "RELEASE_UNCERTAIN"} or guard["remaining_lock_paths"]))


def required_repo_plan(run_relative, transaction_id, source, destination, supplied):
    lock_root = '.IMPLEMENTAUDIT/.r36-locks'
    tx_parent = run_relative + '/mutation-transactions'
    tx = tx_parent + '/' + transaction_id
    expected = {}
    ranks = {'input': 0, 'transient': 1, 'durable': 2, 'conditional-residue': 3}

    def add(path, roles, effects, retention):
        row = expected.setdefault(path, {'roles': set(), 'allowed_effects': set(), 'retention': retention})
        row['roles'].update(roles); row['allowed_effects'].update(effects)
        if ranks[retention] > ranks[row['retention']]:
            row['retention'] = retention

    add(source, ['source'], ['link', 'replace', 'unlink', 'fsync'], 'input')
    add(str(PurePosixPath(source).parent), ['source-parent'], ['fsync'], 'durable')
    if destination is not None:
        add(destination, ['destination', 'residue'], ['link', 'unlink', 'fsync'], 'conditional-residue')
        add(str(PurePosixPath(destination).parent), ['destination-parent'], ['fsync'], 'durable')
    add(run_relative, ['transaction-parent'], ['fsync'], 'durable')
    add(tx_parent, ['transaction-dir'], ['mkdir', 'rmdir', 'fsync'], 'durable')
    add(tx, ['transaction-dir'], ['mkdir', 'rmdir', 'fsync'], 'durable')
    add(tx + '/authority.json', ['authority'], ['create', 'write', 'unlink', 'fsync'], 'durable')
    add(tx + '/journal.json', ['journal', 'residue'], ['create', 'write', 'replace', 'unlink', 'fsync'], 'conditional-residue')
    add(tx + '/journal.tmp', ['journal-temp'], ['create', 'write', 'replace', 'unlink', 'fsync'], 'transient')
    add(tx + '/result.json', ['result'], ['create', 'write', 'replace', 'fsync'], 'durable')
    add(tx + '/result.tmp', ['result-temp'], ['create', 'write', 'replace', 'fsync'], 'transient')
    add(tx + '/disposition.json', ['disposition'], [], 'durable')
    add(tx + '/backup.bin', ['backup', 'residue'], ['link', 'replace', 'unlink', 'fsync'], 'conditional-residue')
    add(tx + '/stage.bin', ['stage', 'residue'], ['create', 'write', 'link', 'unlink', 'fsync'], 'conditional-residue')
    add(tx + '/released-locks', ['released-lock-root'], ['mkdir', 'fsync'], 'durable')
    add(lock_root, ['lock-root'], ['mkdir', 'fsync'], 'durable')
    add(lock_root + '/namespace.gate', ['lock-namespace-gate'], ['create', 'write', 'fsync'], 'durable')
    add('.IMPLEMENTAUDIT', ['lock-parent'], ['fsync'], 'durable')
    names = [source] + ([destination] if destination is not None else [])
    named = {lock_root + '/' + hashlib.sha256(name.encode('utf-8')).hexdigest() + '.lock' for name in names}
    declared = {row['path'] for row in supplied if row['scope'] == 'repo' and 'path-lock' in row['roles']}
    if not named <= declared or any(not re.fullmatch(re.escape(lock_root) + r'/[0-9a-f]{64}\.lock', path) for path in declared):
        raise ValueError('source/destination lock families are missing or malformed')
    opaque = declared - named
    if len(opaque) > 1:
        raise ValueError('unexpected additional object-lock families')
    if not opaque:
        # The original planner coalesces equal path strings. A permitted literal
        # filename can itself equal an object:<device>:<inode> key; do not make
        # this legal overlap impossible. This is shape, not runtime identity.
        aliases = {lock_root + '/' + hashlib.sha256(name.encode('utf-8')).hexdigest() + '.lock'
                   for name in names if re.fullmatch(r'object:[0-9]+:[0-9]+', name)}
        if not aliases:
            raise ValueError('required opaque object-lock family is missing')
    for lock in sorted(declared):
        released = tx + '/released-locks/' + PurePosixPath(lock).name
        add(lock, ['path-lock', 'residue'], ['mkdir', 'replace', 'fsync'], 'transient')
        add(lock + '/owner', ['lock-owner', 'residue'], ['create', 'write', 'fsync'], 'transient')
        add(released, ['released-lock-record'], ['replace', 'fsync'], 'durable')
        add(released + '/owner', ['released-lock-owner'], [], 'durable')
    rows = [{'scope': 'repo', 'path': path, 'roles': sorted(row['roles']),
             'allowed_effects': sorted(row['allowed_effects']), 'retention': row['retention']}
            for path, row in sorted(expected.items())]
    actual = [row for row in supplied if row['scope'] == 'repo']
    if rows != actual:
        raise ValueError('required current-producer repo plan differs')
    return rows

def required_protected_plan(authority):
    rows = [row for row in authority["planned_effect_set"] if row["scope"] == "git-common"]
    if not authority["schema"].endswith(".v3"):
        return
    guard = authority["authority_publication_guard"]
    if guard is None:
        if rows:
            refuse("protected auxiliary plan lacks its recorded guard")
        return
    if guard["git_common_dir"] is None:
        if rows or guard["expected_refs"]:
            refuse("protected auxiliary plan lacks its bound common directory")
        return
    common = Path(os.path.abspath(guard["git_common_dir"]))
    if os.path.normcase(str(common)) != os.path.normcase(os.path.abspath(claim["git_common_dir"])):
        refuse("protected auxiliary common directory differs from claim")
    expected = {}
    for ref in guard["expected_refs"]:
        if not isinstance(ref, str) or not (ref == "HEAD" or ref.startswith("refs/")) or any(c in ref for c in "\x00\r\n"):
            refuse("unsupported protected reference name")
        raw = run(["git", "-C", repo, "rev-parse", "--path-format=absolute", "--git-path", ref + ".lock"]).strip()
        lock = Path(os.path.abspath(raw))
        try:
            relative_lock = lock.relative_to(common)
        except ValueError:
            refuse("protected reference lock escapes its common directory")
        expected[relative_lock.as_posix()] = (["authority-ref-lock"], ["create", "lock-attempt", "unlink"], "transient")
        parent = relative_lock.parent
        while str(parent) != ".":
            expected[parent.as_posix()] = (["authority-ref-directory"], ["mkdir"], "durable")
            parent = parent.parent
    wanted = [{"scope": "git-common", "path": path, "roles": value[0], "allowed_effects": value[1], "retention": value[2]}
              for path, value in sorted(expected.items())]
    if rows != wanted:
        refuse("protected auxiliary population differs from its recorded refs")


phases = {}
def phase_projection(phase, step):
    if type(phase) is not int or phase < 1 or type(step) is not int or step < 1:
        refuse("mutation phase/step is invalid")
    key = (phase, step)
    if key not in phases:
        path = root / "phases" / ("phase-" + str(phase) + ".md")
        read(path)
        phases[key] = decode(run(["bash", owner / "validate-phase.sh", "--mutation-authority", path,
            "--phase", phase, "--step", step, "--repo-root", repo, "--run-root", root]).encode())
    return phases[key]


def result_binding(record):
    shape(record, "implementaudit.observation_bound_mutation", result_keys, True)
    projection = phase_projection(record["phase"], record["step"])
    if record["claim_id"] != claim["claim_id"] or record["coordination_scope"] != "GOVERNED_HELPER_ROUTED_WRITERS_ONLY" or record["status"] not in exits or not isinstance(record["reason_code"], str) or not record["reason_code"]:
        refuse("mutation claim/scope/status differs")
    for source, target in (("authority_binding_sha256", "authority_binding_sha256"), ("operation", "operation"), ("source_path", "source"), ("destination_path", "destination")):
        if record[source] != projection[target]:
            refuse("mutation result differs from the exact phase grant")
    if record["schema"].endswith(".v3"):
        bindings = record["identity_bindings"]
        if bindings["operation"] != {"kind": "operation", **{key: record[key] for key in ("operation", "source_path", "destination_path")}} or bindings["attempt"] != {"kind": "attempt", **{key: record[key] for key in ("transaction_id", "claim_id", "phase", "step", "authority_binding_sha256")}} or bindings["effect"] != {"kind": "effect-plan", "planned_effect_set_sha256": record["planned_effect_set_sha256"]}:
            refuse("protected mutation namespaces disagree with actual record")
    effects(record, plan(record))
    for key in ("pre_identities", "candidate_identities", "post_identities"):
        rows = record[key]
        if not isinstance(rows, list) or any(not isinstance(row, dict) or set(row) != {"path", "identity"} or not isinstance(row["path"], str) or not isinstance(row["identity"], dict) for row in rows) or len({row["path"] for row in rows}) != len(rows):
            refuse("malformed mutation target identity population")
        for row in rows:
            identity(row["identity"])
    if [row["path"] for row in record["pre_identities"]] not in ([], [record["source_path"]]) or [row["path"] for row in record["candidate_identities"]] not in ([], [record["source_path"]]):
        refuse("mutation target preimage/candidate scope differs")
    expected_post = [record["source_path"]] + ([record["destination_path"]] if record["destination_path"] is not None else [])
    actual_post = [row["path"] for row in record["post_identities"]]
    # An early refusal can observe an unsafe move destination as unresolved.
    # Its phase grant still names that destination; it settles no old duty.
    no_effect_refusal = not record["actual_effect_set"] and not record["residue"] and record["status"] in {
        "REJECTED_NO_MUTATION", "CONFLICT_REBASE", "UNSUPPORTED_OWNER_DECISION", "MUTATION_FAILED_NO_STATE_CHANGE"}
    replay_refusal = record["status"] == "CONFLICT_REBASE" and record["reason_code"] == "PHASE_AUTHORITY_IN_PROGRESS_OR_REPLAY"
    omitted_unsafe_destination = record["operation"] == "move" and actual_post == [record["source_path"]] and no_effect_refusal and (record["transaction_id"] is None or replay_refusal)
    if actual_post != expected_post and not omitted_unsafe_destination:
        refuse("mutation post-target population differs")
    if record["status"]=="NO_CHANGE":
        identities=[row["identity"] for key in ("pre_identities","candidate_identities","post_identities") for row in record[key]]
        if (record["transaction_id"] is not None or record["operation"]!="replace"
                or record["reason_code"]!="NONE" or len(identities)!=3
                or any(item["kind"]!="regular" for item in identities)
                or len({(item["sha256"],item["byte_length"]) for item in identities})!=1):
            refuse("inconsistent NO_CHANGE")
    return projection


def state_residual(transaction):
    if selected_state is None:
        refuse("mutation disposition requires the already selected STATE")
    rows=residual_table(retained(selected_state,"state"),refuse)
    matches = [row for row in rows if row["Residual"] == transaction]
    if len(matches) != 1:
        refuse("mutation disposition requires one exact selected STATE residual")
    return matches[0]


try:
    population = children(root / "mutation-transactions", optional=True)
    closure_text = retained(closure,"report").decode("utf-8")
    declarations=bindings(closure_text,"mutation-return",{"mutation-return","evidence-file","evidence-sha256","exit"})
    if not population and not declarations:
        raise SystemExit(0)
    repo = Path(run(["git", "-C", root, "rev-parse", "--show-toplevel"]).strip())
    run(["bash", owner / "validate-run-root.sh", "--claim-only", root, "--repo-root", repo])
    claim_bytes = read(root / ".claimed")
    claim = {}
    for line in claim_bytes.decode("utf-8").splitlines():
        key, separator, value = line.partition("=")
        if not separator or key in claim:
            refuse("ambiguous mutation run claim")
        claim[key] = value
    returns, null_returns, null_steps = {}, [], set()
    for fields in declarations:
        raw = exact_file(fields["evidence-file"], fields["evidence-sha256"])
        record = decode(raw)
        result_binding(record)
        if not re.fullmatch(r"[0-9]+", fields["exit"]) or int(fields["exit"]) != exits[record["status"]]:
            refuse("mutation returned exit/status differs")
        binding = {"sha256": digest(raw), "exit": int(fields["exit"])}
        if record["transaction_id"] is None:
            key = (record["phase"], record["step"])
            if key in null_steps:
                refuse("duplicate selected no-transaction return")
            null_steps.add(key)
            null_returns.append(record)
        elif record["transaction_id"] in returns:
            refuse("duplicate selected mutation return for transaction")
        else:
            returns[record["transaction_id"]] = (record, binding)
    tx_names = {path.name for path in population}
    for record in null_returns:
        transaction = claim["claim_id"] + "-p" + str(record["phase"]) + "-s" + str(record["step"])
        if record["planned_effect_set"] or record["actual_effect_set"] or record["residue"] or transaction in tx_names:
            refuse("null mutation return cannot discharge an existing transaction")
        if record["status"] in held or protected_hold(record) or record["status"] not in {"NO_CHANGE", "REJECTED_NO_MUTATION", "CONFLICT_REBASE", "UNSUPPORTED_OWNER_DECISION", "MUTATION_FAILED_NO_STATE_CHANGE"}:
            refuse("selected no-transaction return retains an unresolved mutation duty")
    for tx in population:
        members = children(tx)
        custody_hash = transaction_custody(tx)
        authority_raw = read(tx / "authority.json")
        saved_raw = read(tx / "result.json")
        journal_raw = read(tx / "journal.json", optional=True)
        authority, saved = decode(authority_raw), decode(saved_raw)
        shape(authority, "implementaudit.observation-bound-mutation.authority", authority_keys)
        projection = result_binding(saved)
        transaction = claim["claim_id"] + "-p" + str(saved["phase"]) + "-s" + str(saved["step"])
        if tx.name != transaction or saved["transaction_id"] != transaction or authority["transaction_id"] != transaction:
            refuse("mutation transaction identity differs")
        expected_claim = {key: claim[key] for key in ("claim_id", "repo_root", "git_common_dir", "run_root")}
        expected_claim["claim_sha256"] = digest(claim_bytes)
        if authority["claim"] != expected_claim or authority["phase"] != {key: projection[key] for key in ("phase", "step", "authority_binding_sha256")}:
            refuse("mutation authority differs from genuine claim/phase")
        if any(authority[key] != projection[key] for key in ("operation", "source", "destination")) or authority["planned_effect_set"] != saved["planned_effect_set"] or authority["planned_effect_set_sha256"] != saved["planned_effect_set_sha256"]:
            refuse("mutation authority operation/targets/effect plan differs")
        allowed = plan(authority)
        required_repo_plan(claim["run_root"], transaction, authority["source"], authority["destination"], authority["planned_effect_set"])
        required_protected_plan(authority)
        if [row["path"] for row in saved["pre_identities"]] != [saved["source_path"]] or [row["path"] for row in saved["candidate_identities"]] != ([] if saved["operation"] == "delete" else [saved["source_path"]]):
            refuse("retained mutation transaction lacks its complete target inputs")
        if [row["path"] for row in saved["post_identities"]] != [saved["source_path"]] + ([saved["destination_path"]] if saved["destination_path"] is not None else []):
            refuse("retained mutation transaction lacks its complete post-target population")
        journal = decode(journal_raw) if journal_raw is not None else None
        if journal is not None:
            shape(journal, "implementaudit.observation-bound-mutation.journal", journal_keys)
            if journal["transaction_id"] != transaction or journal["authority_sha256"] != digest(authority_raw) or journal["planned_effect_set_sha256"] != saved["planned_effect_set_sha256"] or any(journal[key] != saved[key] for key in ("pre_identities", "candidate_identities")):
                refuse("mutation journal identity differs")
            effects(journal, allowed)
        live = returns.pop(transaction, None)
        if live:
            live_record = live[0]
            replay = live_record["status"] == "CONFLICT_REBASE" and live_record["reason_code"] == "PHASE_AUTHORITY_IN_PROGRESS_OR_REPLAY" and not live_record["actual_effect_set"] and not live_record["residue"]
            keys = ("transaction_id", "claim_id", "phase", "step", "authority_binding_sha256", "operation", "source_path", "destination_path")
            if not replay:
                keys += ("planned_effect_set", "planned_effect_set_sha256", "pre_identities", "candidate_identities")
            for key in keys:
                if live_record[key] != saved[key]:
                    refuse("mutation returned identity differs from saved transaction")
            if not replay and live_record["actual_effect_set"][:len(saved["actual_effect_set"])] != saved["actual_effect_set"]:
                refuse("mutation saved effects are not the returned prefix")
        reasons = saved["status"] in held or bool(saved["residue"]) or journal is not None or unsettled_auxiliary(saved)
        reasons |= any(path.name in {"journal.tmp", "result.tmp", "backup.bin", "stage.bin"} for path in members)
        reasons |= bool(live and (live[0]["status"] in held or live[0]["residue"] or unsettled_auxiliary(live[0])))
        reasons |= protected_hold(saved) or protected_hold(journal) or bool(live and protected_hold(live[0]))
        disposition_raw = read(tx / "disposition.json", optional=True)
        if not reasons and disposition_raw is None:
            continue # No known hold; this is not durable-publication proof.
        if not reasons:
            refuse("mutation disposition names no identified pending/residue duty")
        if saved["schema"].endswith(".v3") or authority["schema"].endswith(".v3") or (journal and journal["schema"].endswith(".v3")) or (live and live[0]["schema"].endswith(".v3")):
            refuse("protected mutation duty requires its actual protected reconciliation owner")
        if disposition_raw is None:
            refuse("unresolved mutation residue: " + transaction)
        subject = {"schema": "implementaudit.observation-bound-mutation.closure-subject.v1", "run_root": str(root),
            "claim_sha256": digest(claim_bytes), "transaction_id": transaction, "phase_authority": projection,
            "transaction_authority_sha256": digest(authority_raw), "saved_result_sha256": digest(saved_raw),
            "journal_sha256": digest(journal_raw) if journal_raw is not None else None,
            "transaction_custody_sha256": custody_hash,
            "selected_live_return": live[1] if live else None}
        disposition = decode(disposition_raw)
        if not isinstance(disposition, dict) or set(disposition) != {"schema", "transaction_id", "subject_sha256", "disposition", "unblock", "authority_file", "authority_sha256", "evidence_file", "evidence_sha256"} or disposition["schema"] != "implementaudit.observation-bound-mutation.disposition.v1":
            refuse("malformed mutation disposition")
        if disposition["transaction_id"] != transaction or disposition["subject_sha256"] != digest(canonical(subject)) or disposition["disposition"] not in terminal or not isinstance(disposition["unblock"], str) or not substantive(disposition["unblock"]):
            refuse("mutation disposition does not bind the complete current subject")
        if relative(disposition["authority_file"]).is_relative_to(tx):
            refuse("mutation source grant must be outside its own transaction custody digest")
        evidence = exact_file(disposition["evidence_file"], disposition["evidence_sha256"])
        proof_evidence.add(relative(disposition["evidence_file"]))
        grant = exact_file(disposition["authority_file"], disposition["authority_sha256"])
        metadata=authority_fields(grant,"dispose-mutation-residue")
        residual = state_residual(transaction)
        if residual["Disposition"] != disposition["disposition"] or residual["Evidence"] != disposition["evidence_file"] or residual["Owner / policy ref"] != metadata["source"] or residual["Consequential"] not in {"yes", "no"}:
            refuse("mutation disposition differs from selected STATE owner/evidence")
        values = {"claim_id": claim["claim_id"], "transaction_id": transaction, "subject_sha256": digest(canonical(subject)),
            "disposition": disposition["disposition"], "unblock_sha256": digest(disposition["unblock"].encode("utf-8")),
            "evidence_sha256": digest(evidence)}
        bind_assignment(owner/"check-authorization-binding.sh",disposition["authority_file"],values)
        # Actual entitlement and unblock meaning require independent receiving.
        # This record join never performs recovery or establishes an effect.
    if returns:
        refuse("selected mutation return lacks its original retained transaction")
    for path, value in list(snapshots.items()):
        read(path, optional=value is None)
    for path, value in list(directories.items()):
        children(path, optional=value is None)
    for path in sorted(proof_evidence):
        # The Bash relay requires literal LF and accepts forward-slash Windows
        # paths; text stdout can otherwise translate its delimiter to CRLF.
        sys.stdout.buffer.write((path.as_posix() + "\n").encode("utf-8"))
except (OSError, ValueError, TypeError, KeyError, UnicodeError, subprocess.TimeoutExpired) as error:
    diagnostic(str(error))
    raise SystemExit(1)
PYMUTATION
)"; then
    fail "mutation residue receiving: ${mutation_receiving:-owner returned no diagnostic}"
  fi
  while IFS= read -r mutation_evidence; do
    [ -z "$mutation_evidence" ] || closure_evidence+=("$mutation_evidence")
  done <<< "$mutation_receiving"
fi

# #78 retains every decision and receives only an explicit, entitled resolving
# append through the existing STATE residual and authorization owners.
deferrals_file="$(dirname "$file")/deferrals.jsonl"
# A report outside its run folder answers for the ledger of that run too.
steer_deferrals=
if [ -n "$steer_dir" ] && { [ -e "$steer_dir/deferrals.jsonl" ] || [ -L "$steer_dir/deferrals.jsonl" ]; } &&
   ! [ "$steer_dir/deferrals.jsonl" -ef "$deferrals_file" ]; then
  steer_deferrals="$steer_dir/deferrals.jsonl"
  if ! [ -e "$deferrals_file" ] && ! [ -L "$deferrals_file" ]; then
    deferrals_file="$steer_deferrals"; steer_deferrals=
  fi
fi
if [ -e "$deferrals_file" ] || [ -L "$deferrals_file" ] || [ "${#closure_evidence[@]}" -gt 0 ] || [[ $obligations == *deferral-resolution* || $obligations == *resolved-history* ]]; then
  if [ -e "$deferrals_file" ] || [ -L "$deferrals_file" ]; then
    [ -f "$deferrals_file" ] && [ ! -L "$deferrals_file" ] \
      || fail "deferrals ledger must be a regular non-symlink file: $deferrals_file"
  fi
  for closure_evidence_file in "${closure_evidence[@]}"; do
    [ -f "$closure_evidence_file" ] || fail "closure evidence not found: $closure_evidence_file"
  done
  ensure_python
  for deferrals_file in "$deferrals_file" ${steer_deferrals:+"$steer_deferrals"}; do
  deferral_error=""
  authority_helper="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/check-authorization-binding.sh"
  if ! deferral_error="$(LEDGER_ONLY="$([ "$deferrals_file" != "$steer_deferrals" ] || echo 1)" residual_python "$deferrals_file" "$file" "$selected_state" "$authority_helper" "${closure_evidence[@]}" <<'PY'
path, closure, selected_state, authority_helper, *evidence_paths = sys.argv[1:]
root = Path(os.path.abspath(closure)).parent
keys = ["ts", "phase", "what", "why", "owner", "unblock", "disposition"]
allowed = {"pending", "unresolved", "deferred", "transferred", "owner-assigned", "risk-accepted", "validated-resolved"}
owners = {"this-run", "executor", "owner", "other"}
held = {"pending", "unresolved"}
snapshots = {}


def die(message):
    diagnostic(message)
    raise SystemExit(1)


# Every observation is fresh. Reuse the mutation reader's stronger
# signature, with the error disposition and snapshots of this consumer.
refuse=die


records = {}
ledger = Path(path).read_bytes() if os.path.lexists(path) else b""
for number, raw in enumerate(ledger.split(b"\n"), 1):
    if not raw.strip():
        continue
    try:
        row = decode(raw)
    except (UnicodeError, json.JSONDecodeError) as error:
        die(f"row {number}: invalid UTF-8 JSON: {error}")
    if not isinstance(row, dict) or list(row) != keys:
        die(f"row {number}: keys must use the canonical order")
    if (not all(isinstance(row[key], str) and row[key].strip() for key in keys)
            or not all(substantive(row[key]) for key in ("what", "why", "unblock"))):
        die(f"row {number}: every field must be a nonempty string")
    if not row["phase"].isdigit():
        die(f"row {number}: phase must be a nonnegative integer string")
    try:
        dt.datetime.strptime(row["ts"], "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        die(f"row {number}: ts must be RFC3339 UTC whole seconds")
    if row["owner"] not in owners:
        die(f"row {number}: invalid owner '{quoted(row['owner'])}'")
    if row["disposition"] not in allowed:
        die(f"row {number}: invalid disposition '{quoted(row['disposition'])}'")
    if row["disposition"] == "risk-accepted" and not row["unblock"].startswith("policy:"):
        die(f"row {number}: risk-accepted requires a policy: reference")
    if row["disposition"] == "transferred" and row["owner"] == "this-run":
        die(f"row {number}: transferred disposition must name a receiving owner")
    # Physical line number plus exact payload bytes, removing only the LF.
    # A later LF appended to an unterminated final row changes no old payload.
    records[number] = (row, digest(raw))

if os.environ.get("LEDGER_ONLY"):
    # The rows of the report belong to the ledger beside it.
    for number, (row, _) in records.items():
        if row["disposition"] in held:
            die(f"row {number}: nonterminal disposition '{row['disposition']}' blocks closure")
    raise SystemExit

wanted = {"deferral-resolution", "decision-line", "decision-sha256", "resolution-line",
          "resolution-sha256", "authority-file", "authority-sha256", "evidence-file", "evidence-sha256"}
closure_text = (views/"report").read_bytes().decode("utf-8")
declarations=bindings(closure_text,"deferral-resolution",wanted)

def selected_residuals():
    if not selected_state:
        die("resolution requires the already selected --state-file")
    return residual_table(retained(selected_state,"state"),die)

residuals = selected_residuals() if declarations else []
if declarations:
    if read(path) != ledger or read(closure).decode("utf-8") != closure_text:
        die("deferral input changed before resolution receiving")

resolved, used = set(), set()
deciding_evidence = set()
# Decisions name files of the run that holds the ledger.
record_root, root = root, Path(os.path.abspath(path)).parent
for fields in declarations:
    if not all(re.fullmatch(r"[1-9][0-9]*", fields[key]) for key in ("decision-line", "resolution-line")):
        die("deferral line identities must be positive physical line numbers")
    old_number, new_number = int(fields["decision-line"]), int(fields["resolution-line"])
    if old_number not in records or new_number not in records or new_number <= old_number:
        die("deferral resolution must name an existing later append")
    old, old_hash = records[old_number]
    new, new_hash = records[new_number]
    if old_hash != fields["decision-sha256"] or new_hash != fields["resolution-sha256"]:
        die("deferral exact row identity differs")
    if old["disposition"] not in held or new["disposition"] in held:
        die("deferral pair must join one held decision to a terminal assignment")
    if old_number in resolved or new_number in used:
        die("ambiguous reused deferral decision or resolving append")
    if old["phase"] != new["phase"] or old["what"] != new["what"] or dt.datetime.strptime(new["ts"], "%Y-%m-%dT%H:%M:%SZ") < dt.datetime.strptime(old["ts"], "%Y-%m-%dT%H:%M:%SZ"):
        die("deferral resolution changed its phase/item or predates the decision")
    matches = [row for row in residuals if row["Residual"] == old["what"]]
    if len(matches) != 1 or matches[0]["Disposition"] != new["disposition"]:
        die("deferral resolution differs from the unique selected STATE residual")
    residual = matches[0]
    if residual["Consequential"] not in {"yes", "no"} or residual["Evidence"] != fields["evidence-file"]:
        die("deferral resolution evidence differs from selected STATE")
    evidence = exact_file(fields["evidence-file"], fields["evidence-sha256"])
    deciding_evidence.add(relative(fields["evidence-file"]))
    authority = exact_file(fields["authority-file"], fields["authority-sha256"])
    metadata=authority_fields(authority,"dispose-deferral")
    if metadata["source"] != residual["Owner / policy ref"]:
        die("deferral authority differs from selected STATE owner/policy")
    # This receives the existing owner's assignment; it does not mint authority.
    # Actual actor/policy applicability and the evidence's meaning need receiving.
    values = {
        "run": str(root), "phase": old["phase"], "decision_line": str(old_number),
        "decision_sha256": old_hash, "resolution_line": str(new_number),
        "resolution_sha256": new_hash, "disposition": new["disposition"],
        "owner": new["owner"], "unblock": new["unblock"],
        "evidence_sha256": digest(evidence),
    }
    bind_assignment(authority_helper,fields["authority-file"],values)
    resolved.add(old_number)
    used.add(new_number)
root = record_root

for number, (row, _) in records.items():
    if row["disposition"] in held and number not in resolved:
        die(f"row {number}: nonterminal disposition '{row['disposition']}' blocks closure")

# Only an exact declared historical quotation is exempt. Every other byte in
# every supplied evidence file retains the ordinary current-pending predicate.
history_keys = {"resolved-history", "evidence-file", "evidence-sha256", "first-line",
                "last-line", "resolution-file", "resolution-sha256", "residual"}
histories=bindings(closure_text,"resolved-history",history_keys)

deciding_evidence.update(relative(fields["resolution-file"]) for fields in histories)
declared = {Path(os.path.abspath(name)) for name in evidence_paths} | deciding_evidence
omitted = {}
if histories and read(closure).decode("utf-8") != closure_text:
    die("closure input changed before history receiving")
for fields in histories:
    evidence_path = relative(fields["evidence-file"])
    if evidence_path not in declared:
        die("resolved-history evidence is not explicitly declared")
    if fields["evidence-file"] == fields["resolution-file"]:
        die("resolved-history requires separate resolution evidence")
    raw = exact_file(fields["evidence-file"], fields["evidence-sha256"])
    exact_file(fields["resolution-file"], fields["resolution-sha256"])
    lines = raw.removeprefix(b"\xef\xbb\xbf").split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    if not all(re.fullmatch(r"[1-9][0-9]*", fields[key]) for key in ("first-line", "last-line")):
        die("resolved-history requires positive physical line bounds")
    first, last = int(fields["first-line"]), int(fields["last-line"])
    if not 1 <= first <= last <= len(lines):
        die("resolved-history line bounds are outside the evidence")
    covered = omitted.setdefault(evidence_path, set())
    for number in range(first, last + 1):
        if number in covered or not re.match(rb"^ {0,3}>", lines[number - 1]):
            die("resolved-history must bind distinct Markdown quotation lines only")
        covered.add(number)
    if fields["residual"] != "none":
        if not residuals:
            residuals = selected_residuals()
        matches = [row for row in residuals if row["Residual"] == fields["residual"]]
        if len(matches) != 1 or matches[0]["Disposition"] not in allowed - held:
            die("resolved-history differs from the unique terminal selected STATE residual")
        if matches[0]["Evidence"] != fields["resolution-file"] or not substantive(matches[0]["Owner / policy ref"]):
            die("resolved-history resolution evidence differs from selected STATE")

pad = rb"(?:\s|\x1f|\xc2\xa0|\xe1\x9a\x80|\xe2\x80[\x80-\x8a\xaf]|\xe2\x81\x9f|\xe3\x80\x80)"
pending = re.compile(rb"(^|[|:]|"+pad+rb")(Pending\.|remains pending|IN PROGRESS|TBD)([|]|"+pad+rb"|$)", re.I | re.M)
for evidence_path in sorted(declared):
    # Existing ordinary declarations need no hash-bound history profile.
    # The composer independently protects its complete run-root read set.
    raw = read(evidence_path) if evidence_path in omitted or evidence_path in deciding_evidence else evidence_path.read_bytes()
    # Exemptions are bound to the original physical rows above.
    current = b"\n".join(line for number, line in enumerate(raw.removeprefix(b"\xef\xbb\xbf").split(b"\n"), 1)
                         if number not in omitted.get(evidence_path, ()))
    if pending.search(current):
        die("closure evidence retains a pending or in-progress marker: " + str(evidence_path))
for filename in list(snapshots):
    read(filename)
PY
)"; then
    [ -n "$deferral_error" ] || deferral_error="deferrals ledger validation failed without a diagnostic"
    [ "$deferrals_file" != "$steer_deferrals" ] || deferral_error="$deferrals_file: $deferral_error"
    fail "deferrals.jsonl: $deferral_error"
  fi
  done
fi
# Preserve operation blocks and unclosed input. Only a complete block
# explicitly labelled example is illustrative for process selection.
selection="$(live_record kill < "$report_source" | LC_ALL=C awk '
    function fold(s) {gsub(/\304[\260\261]/,"i",s);gsub(/\305\277/,"s",s);return tolower(s)}
    function broad_selector(text, pos,left,right,width) {
      # Keep byte positions stable while recognizing the S11 variants.
      text=tolower(text)
      while ((pos=match(text,/get-proce(s|\305\277)(s|\305\277)/))) {
        width=RLENGTH
        left=substr(text,1,pos-1)
        right=substr(text,pos+width)
        # PowerShell prints its own command name in an error. No form with
        # a mark directly behind the name selects a process.
        if (left!~/[A-Za-z0-9_-]$/ && right!~/^[A-Za-z0-9_-]/ &&
            right!~/^([:.,\]]|[ \t]+:)/ && !(left~/`$/ && right~/^`/) &&
            fold(right)!~/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+-id(([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)|:|$)/) return 1
        # Retain the final neighbor when the next match is adjacent.
        text=substr(text,pos+width-1)
      }
      return 0
    }
  /Name([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*=([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*[\047"][^\047"]*\.exe|pkill([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+-f|taskkill([.]exe)?([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200).*\/IM|Get-CimInstance([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+Win32_Process/ {image=1}
  { n=split($0,logical,/\r|\013|\014|[\034-\036]|\302\205|\342\200[\250\251]/)
        for (i=1;i<=n;i++) if (broad_selector(logical[i])) broad=1
      }
  END {print image ? "image" : broad ? "broad" : "complete"}
')" || fail "cannot evaluate process selection"
case "$selection" in
  image) fail "kill authority uses executable name, image, pattern, or broad host-process enumeration instead of process-started.json identity";;
  broad) fail "kill authority uses broad Get-Process enumeration without -Id";;
  complete) ;;
  *) fail "incomplete process selection";;
esac
if [ -n "$impact_set" ]; then
  checker="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/check-respec-impact-set.sh"
  ensure_python
  bash "$checker" "$impact_set" 2>&1 >/dev/null |
    "${py_cmd[@]}" -c 'import sys
s=sys.stdin.buffer.read()
sys.stderr.buffer.write(s.replace(b"\\",b"\\\\").replace(b"\0",b"\\x00") if b"\0" in s or b"\\x" in s else s)' \
    || fail "impact set is not terminal"
fi

plan_count=0
for plan in "${superseded_plans[@]}"; do
  [ -f "$plan" ] || fail "superseded plan not found: $plan"
  cat < "$plan" > "$views/old.$plan_count" || fail "cannot read superseded plan: $plan"
  plan_count=$((plan_count+1))
  live_record < "$views/old.$((plan_count-1))" > "$views/plan" || fail "cannot read superseded plan: $plan"
  LC_ALL=C awk '
    function fold(s) {gsub(/\304[\260\261]/,"i",s);gsub(/\305\277/,"s",s);return tolower(s)}
    {s=$0;gsub(/([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)/," ",s)}
    fold(s)~/^ *superseded_by *:/ {n++}
    match(s,/^SUPERSEDED_BY: [^ \000][^\000]* — +/) {
      reason=substr(s,RLENGTH+1)
      gsub(/[\000-\040\177]|\302[\200-\237]/,"",reason)
      if(length(reason))valid=1
    }
    END {exit !(n==1 && valid)}
  ' < "$views/plan" || fail "superseded plan lacks SUPERSEDED_BY path and reason: $plan"
  LC_ALL=C awk '
    function shown(v) {
      if (index(v,"\000") || index(v,"\\x")) {
        gsub(/\\/,"&&",v)
        gsub(/\000/,"\\x00",v)
      }
      return v
    }
    /^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*-([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+\[([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)\]/ && !/\|([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*RECONCILIATION:([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*(STALE|TODO|BLOCKED)([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*$/ && !found {
      print NR ":" shown($0);found=1
    }
  ' < "$views/plan" > "$views/unchecked" || fail "cannot evaluate superseded plan: $plan"
  if [ -s "$views/unchecked" ]; then
    printf 'check-closure-surface: superseded plan has unchecked item without reconciliation: ' >&2
    cat < "$views/unchecked" >&2
    exit 1
  fi
done

if [ -n "$steer_dir" ]; then
  [ -d "$steer_dir" ] || fail "steer directory not found: $steer_dir"
  undeclared=0
  while IFS= read -r -d '' steer; do
    live_record < "$steer" > "$views/steer" || fail "cannot read steer: $steer"
    declared="$(LC_ALL=C awk '
      {
        s=$0
        gsub(/([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+/," ",s)
        if (tolower(s)~/^supersedes: .*[^ \000]/) found=1
      }
      END { print found+0 }
    ' < "$views/steer")" || fail "cannot read steer: $steer"
    if [[ $declared == 0 ]]; then
      undeclared=$((undeclared + 1))
    fi
  done < <(find "$steer_dir" -maxdepth 1 -type f \( -iname '*steer*.md' -o -iname '*advisory*.md' \) -print0)
  if [ "$undeclared" -gt 2 ]; then
    printf 'check-closure-surface: warning: %d steer/advisory artifacts lack declared precedence\n' "$undeclared" >&2
  fi
fi
# Run the additional refusal gate only after every existing closing owner.
# It has no role in --automatic-effects or --residual-routing.
ensure_python
reader_owner="$(cd "$(dirname "$BASH_SOURCE")" && pwd)" || fail "cannot locate closing reader"
reader_result="$(residual_python "$reader_owner" "$file" "$steer_dir" "$selected_state" "$selected_roadmap" \
    "$rows" "$obligations" "${closing_request:+supervised}" "${superseded_plans[@]}" <<'PYCLOSE'
def strict_read(script_dir, args, inputs, facts=None):
    """Load the verified reader once. A missing result cannot authorize a caller."""
    import hashlib, os, stat
    from pathlib import Path
    path = Path(script_dir).absolute() / "strict-reader.py"
    size = 222104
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
        if hashlib.sha256(source).hexdigest() != "36a97592cc2f9cb5087aea617444056faa0f89116f32bd12e2a72e32c55c6114":
            raise ValueError("unexpected reader bytes")
        unit = {"__name__": "strict_records", "__file__": str(path)}
        exec(compile(source, str(path), "exec"), unit)
        return unit["check_observation"](args, inputs, facts or {}, source)
    except (Exception, SystemExit) as exc:
        raise ValueError("strict-reader.py: " + str(exc)) from exc
def refuse(message):
    raise ValueError(message)


def phase_bank(root):
    bank = {}
    base = root/"phases"
    if os.path.lexists(base):
        no_alias(base)
        total = 1
        for parent, dirs, files in os.walk(base,onerror=refuse):
            total += len(dirs)+len(files)
            if total>4096:
                refuse("unsupported phase bank size")
            for name in dirs:
                no_alias(Path(parent)/name)
            for name in files:
                if re.fullmatch(r"phase[-_ ]?.*\.md",name,re.I):
                    path = Path(parent)/name
                    bank[path] = signature(path.lstat())
    return bank


def select_pair(directory,verify):
    argv = [sys.executable,"-I",str(owner/"read-canonical-pair.py"),
            "--run-root",str(root),"--output",str(directory),"--native-guards"]
    result = subprocess.run(argv+(["--verify-current"] if verify else []),timeout=10)
    if result.returncode==3 and not verify:
        return False
    if result.returncode:
        refuse("canonical closing pair unavailable or changed")
    return True


def selection():
    # An absent root pair must not silently become a different decision.
    names = (".controller",".claimed") if chosen else (".controller",".claimed","STATE.md","ROADMAP.md")
    return {name:signature((root/name).lstat()) for name in names if os.path.lexists(root/name)}


def micro_payload(root):
    import datetime
    def fail(error):
        raise error
    seen={}
    for folder, dirs, names in os.walk(root, onerror=fail, followlinks=False):
        parent=Path(folder)
        for name in dirs+names:
            p=parent/name
            info=p.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info,"st_file_attributes",0)&1024:
                refuse("aliased micro payload")
            if p==root/"phases" or (not stat.S_ISDIR(info.st_mode) and
                    (parent!=root or name not in (".claimed","STATE.md","deferrals.jsonl")
                     or not stat.S_ISREG(info.st_mode))):
                refuse("unexpected micro closing payload: "+str(p))
            seen[p]=signature(info)
    data=read(root/".claimed",limit=1000000)
    # A claim is a line file written by claim-run.sh. Detect a possible
    # micro declaration broadly, but never let another line separator
    # create fields the run validator did not see.
    rows=data.decode("utf-8").splitlines()
    lf="\n".join(rows).encode("utf-8")
    if data not in (lf,lf+b"\n"):refuse("invalid micro declaration: separate claim fields with LF")
    if not all("=" in x and "\0" not in x for x in rows):refuse("invalid micro claim")
    pairs=[x.split("=",1) for x in rows]
    names=[k for k,v in pairs]
    legacy=["claimed_at_utc","mode","templates"]
    v2=["schema","claim_id",*legacy,"repo_root","git_common_dir","run_base","run_root","run_name"]
    meta=dict(pairs)
    if (names not in (legacy,v2) or meta["mode"]!="micro" or meta["templates"]!="STATE.md"
            or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",meta["claimed_at_utc"])):
        refuse("invalid micro declaration or template promise")
    datetime.datetime.strptime(meta["claimed_at_utc"],"%Y-%m-%dT%H:%M:%SZ")
    if names==v2:
        def git_path(option):
            result=subprocess.run(["git","-C",str(root),"rev-parse","--path-format=absolute",option],
                                  capture_output=True,timeout=10)
            if result.returncode:refuse("cannot verify micro repository")
            return Path(os.fsdecode(result.stdout).rstrip("\r\n"))
        repo=git_path("--show-toplevel")
        if os.name=="nt":
            for key in ("run_base","run_root"):
                meta[key]=re.sub(r"^/([A-Za-z])(?=/)",r"\1:",meta[key])
        base=Path(meta["run_base"])
        if (meta["schema"]!="implementaudit.run-claim.v2" or
                not re.fullmatch("[0-9a-f]{32}",meta["claim_id"]) or
                Path(meta["repo_root"])!=repo or Path(meta["git_common_dir"])!=git_path("--git-common-dir") or
                not meta["run_base"] or not meta["run_root"] or
                ".." in base.parts or ".." in Path(meta["run_root"]).parts or
                (repo/base/root.name)!=root or (repo/Path(meta["run_root"]))!=root or
                meta["run_name"]!=root.name or not re.fullmatch("[a-z0-9][a-z0-9-]*-[A-Za-z0-9]{6}",root.name)):
            refuse("micro claim differs from the selected run")
    return seen

def check(pair):
    before = selection()
    state, roadmap = chosen, plan
    native = shadow = None
    if supervised and not (projection and steer==report.parent and plan==chosen.parent/"native-ROADMAP.md"
                           and before.keys()=={".controller",".claimed"}):
        refuse("unsupported supervised closing selection")
    # An explicit direct selection judges that exact view. A native view
    # needs its verified pair. A typed source can never stand in for it.
    if projection:
        native = state.parent.parent if records_view else state.parent
        if supervised:
            # The supervisor verifies this pair right before and after us.
            read(native/"resolution.json",limit=1_000_000)
        else:
            select_pair(native,True)
    elif ".controller" in before or ".claimed" in before:
        if select_pair(pair,False):
            if state:
                if roadmap:
                    refuse("a shadow cannot replace the native closing pair")
                # A direct, deliberately selected shadow only answers for its
                # own residuals. Never join it to a different generation.
                shadow = state
            else:
                native = pair
    if native:
        names = native/"native-records" if records_view else native
        prefix = "" if records_view else "native-"
        if state and state!=names/(prefix+"STATE.md"):
            refuse("selected state differs from native guard projection")
        state, expected = names/(prefix+"STATE.md"), names/(prefix+"ROADMAP.md")
    else:
        state, expected = state or root/"STATE.md", root/"ROADMAP.md"
    if roadmap and (not chosen or roadmap!=expected):
        refuse("selected roadmap differs from closing pair")
    micro = (not (plans or native or shadow or plan) and
             report==state==root/"STATE.md" and ".claimed" in before and
             any(row=="mode=micro" for row in read(root/".claimed",limit=1000000).decode("utf-8").splitlines()))
    if micro:
        population=micro_payload(root)
    bound = not shadow and bool(chosen or native or before)
    limit = 1_000_000 if bound or shadow else None
    raw = retained(report,"report",limit)
    inputs = {str(report):raw}
    def add(path,data):
        key = str(path)
        if key in inputs and inputs[key]!=data:
            refuse("conflicting bytes for one closing input")
        inputs[key] = data
        if bound and (len(inputs)>4096 or sum(map(len,inputs.values()))>16_000_000):
            refuse("unsupported closing read-set size")
    for index,path in enumerate(plans):
        add(path,retained(path,"old."+str(index),limit))
    fields = ("AUDIT_START_ANCHOR","AUDIT_VERIFY_ANCHOR","REANCHOR_DISPOSITION",
              "REANCHOR_EVIDENCE","equivalent_config_attempts","terminal_qualification",
              "stochasticity_budget","stochasticity_budget_anchor","stochasticity_budget_path")
    identity = {}
    if (views/"identity").exists():
        values = (views/"identity").read_text(encoding="utf-8").split("\0")
        if values.pop() or len(values)!=len(fields):
            refuse("incomplete closure identity projection")
        identity = dict(zip(fields,values))
    decisions = (views/"decisions").read_text(encoding="utf-8").splitlines()
    claims = []
    for line in (views/"claims").read_text(encoding="utf-8").splitlines():
        if not line.endswith("|"):
            refuse("incomplete claim fields")
        claims.append(dict(cell.split(":",1) for cell in line[:-1].split("|")))
    if len([line for line in decisions if line.startswith("claim:")])!=len(claims) or len(claims)!=int(count):
        refuse("incomplete claim projection")
    obligation_rows = decode((views/"obligations").read_bytes()) if obligations else {}
    if list(obligation_rows)!=obligations.split()[1:]:
        refuse("incomplete closing obligation projection")
    facts = dict(report_rows=decisions,claims=claims,identity=identity,obligations=list(obligation_rows),
                 obligation_rows=obligation_rows,run_root=str(root) if bound else None,
                 selected_state=str(state) if bound else None,
                 selected_roadmap=str(roadmap or expected) if bound else None,
                 superseded_plans=list(map(str,plans)))
    args = ["surface",str(report),templates]
    if bound or shadow:
        selected = (views/"state").exists()
        state_bytes = retained(state,"state",limit)
        state_facts = dict(selected_state=str(state))
        if selected:
            state_facts["residuals"] = residual_table(state_bytes,refuse)
    if micro:
        # One retained STATE plays both roles. The report form compares
        # every original claim, and the micro owner judges completion.
        add(state,state_bytes)
        if any(r["status"] not in ("verified","not-applicable") for r in claims):
            refuse("unsettled micro claim")
        facts.update(run_root=None,selected_state=None,selected_roadmap=None)
        args=["form","closing",str(report),templates]
        bank={}
        state_facts["micro_close"]=True
        checked=strict_read(str(owner),["micro",str(root),templates],inputs,facts=state_facts)
        if not checked.startswith("READ and complete (a micro run)"):
            refuse("missing positive micro observation")
    elif bound:
        add(state,state_bytes)
        facts.update(state_facts)
        roadmap = roadmap or expected
        add(roadmap,read(roadmap,limit=limit))
        if supervised and os.environ.get("IMPLEMENTAUDIT_OBSERVED_INPUTS")!=" ".join(
                digest(inputs[str(path)]) for path in (report,state,roadmap)):
            refuse("closing inputs differ from their supervisor")
        bank = phase_bank(root)
        for path in sorted(bank):
            add(path,read(path,limit=limit))
        if native:
            for path in (report,*bank,*plans):
                # A report in this verified view must also match its live sibling.
                if path==report and path.parent==native/"native-records":
                    mapped = root/path.name
                else:
                    mapped = native/"native-records"/path.relative_to(root)
                if read(mapped,limit=limit)!=inputs[str(path)]:
                    refuse("closing input differs from selected native record")
        args = ["close",str(root),str(report),templates,str(state),str(roadmap)]
    verdict=strict_read(str(owner),args,inputs,facts=facts)
    if not verdict:
        refuse("missing closing reader result")
    open_report = False
    if args[0]=="close":
        open_report = facts.get("open_report")
        if type(open_report) is not bool:
            refuse("missing closing inspection scope")
    limited=[]
    if not bound or open_report:
        for item in claims:
            # On an open bound report, a cited partial capture must be
            # readable even when its claim records failure.
            if not open_report and item.get("status")!="unverified":
                continue
            if shadow and not item.get("residual"):
                refuse("unverified claims require a bound disposition on a selected state")
            if item.get("coverage")=="partial":
                if "capture" in item:
                    value=item["capture"]
                    if value.startswith(chr(96)) and value.endswith(chr(96)):
                        value=value[1:-1]
                    if not value or "://" in value:
                        refuse("partial capture must name a readable local file")
                    if os.name=="nt":
                        value=re.sub(r"^/([A-Za-z])(?=/)",r"\1:",value)
                    # This is availability, never evidence of full coverage.
                    path=report.parent/Path(value)
                    no_alias(path)
                    st=path.lstat()
                    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:
                        refuse("nonregular partial capture")
                    flags=os.O_RDONLY|getattr(os,"O_BINARY",0)|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)
                    with os.fdopen(os.open(path,flags),"rb") as stream:
                        if common(os.fstat(stream.fileno()))!=common(st):
                            refuse("partial capture changed")
                        stream.read(1)
                        if signature(st)!=signature(path.lstat()):
                            refuse("partial capture changed")
                reason="partial coverage"
            elif item.get("residual"):
                reason="deferred"
            else:
                reason="superseded or otherwise unverified"
            limited.append((item["claim"],reason))
    if shadow:
        if not strict_read(str(owner),["form","state",str(state),templates],
                           {str(state):state_bytes},facts=state_facts):
            refuse("missing selected state inspection")
    if (native or shadow) and not supervised:
        select_pair(native or pair,True)
    if selection()!=before:
        refuse("closing input selection changed")
    if micro and micro_payload(root)!=population:
        refuse("micro closing payload changed")
    if bound and phase_bank(root)!=bank:
        refuse("closing phase bank changed")
    for path in list(snapshots):
        read(path,limit=limit)
    if shadow:
        return b"SELECTED"
    if not bound:
        return b"SURFACE " + json.dumps(limited,ensure_ascii=True).encode("ascii")
    return b"OPEN" if open_report else b"PENDING" if supervised else b"CHECKED"


try:
    owner,report,steer,chosen,plan = (Path(os.path.abspath(p)) if p else None for p in sys.argv[1:6])
    count,obligations,supervised = sys.argv[6:9]
    plans = [Path(os.path.abspath(p)) for p in sys.argv[9:]]
    # The documented direct call selects the STATE and ROADMAP twins
    # under native-records, retaining the actual run as the steering root.
    records_view = (not supervised and steer and chosen and chosen.parent!=steer
                    and chosen.name=="STATE.md" and chosen.parent.name=="native-records"
                    and os.path.lexists(chosen.parent.parent/"resolution.json"))
    projection = records_view or (chosen and chosen.name=="native-STATE.md" and os.path.lexists(chosen.parent/"resolution.json"))
    root = steer or (chosen.parent if chosen and not projection else report.parent)
    if chosen and not projection and chosen.parent!=root:
        refuse("selected state does not belong to closing root")
    if not chosen and steer and steer!=report.parent and any(os.path.lexists(report.parent/name)
            for name in ("STATE.md","ROADMAP.md",".controller",".claimed")):
        refuse("ambiguous closing roots, supply the selected state")
    templates = str(owner.parent/"templates")
    snapshots = {}
    with tempfile.TemporaryDirectory(dir=views) as directory:
        result = check(Path(directory))
    sys.stdout.buffer.write(result)
except (OSError,ValueError,subprocess.TimeoutExpired) as exc:
    raise SystemExit("check-closure-surface: "+str(exc))
PYCLOSE
)" || fail "strict closing inspection failed"
if [ -n "$closing_request" ]; then
  # The supervisor still owes its last pair read. This is no closing result.
  [ "$reader_result" = PENDING ] || fail "incomplete closing inspection"
  printf 'IA-closing-pending %s %d\n' "${closing_request#set:}" "$rows"
  exit 42
fi
case "$reader_result" in
  SELECTED) printf 'check-closure-surface: explicit report and state inspection only, no run binding\n';;
  SURFACE\ *) printf 'check-closure-surface: inspection only, no closure; unverified claims: %s\n' "${reader_result#SURFACE }"; exit 0;;
  OPEN) printf 'check-closure-surface: inspection only, the run remains open\n' || exit 1;;
  CHECKED) ;;
  *) fail "incomplete closing inspection";;
esac
printf 'check-closure-surface: ok (%d claim row(s))\n' "$rows"
