#!/usr/bin/env bash
set -euo pipefail
# Exchange names and text with Git and Python as UTF-8, also on Windows.
export PYTHONUTF8=1

# Parameter-bound authorization drift (#12): auth `binds:` values/ranges must
# cover every consequential invocation parameter or the action default-denies.

fail() { printf 'check-authorization-binding: %s\n' "$*" >&2; exit 1; }
drift() {
  printf 'check-authorization-binding: AUTHORITY DRIFT (%s) — class owner-unclear/authority; STOP the governed action and request an owner decision\n' "$*" >&2
  exit 1
}

# Scarce-resource preflight rehearsal (#84).
if [ "${1:-}" = "--phase" ]; then
  phase=""; rehearsal=""; launch=""
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --phase) [ "$#" -ge 2 ] || fail "--phase requires a file"; phase="$2"; shift 2;;
      --rehearsal) [ "$#" -ge 2 ] || fail "--rehearsal requires a file"; rehearsal="$2"; shift 2;;
      --launch) [ "$#" -ge 2 ] || fail "--launch requires a file"; launch="$2"; shift 2;;
      *) fail "unknown rehearsal arg $1";;
    esac
  done
  [ -f "$phase" ] || fail "phase file not found: $phase"
  # A name counts only if it runs Python 3. The Microsoft Store leaves
  # stand-ins that run nothing, and Ubuntu has only the name python3.
  python_cmd=()
  for name in python python3 'py -3'; do
    command -v "${name%% *}" >/dev/null 2>&1 &&
      printf 'import sys\nraise SystemExit(sys.version_info[0] != 3)\n' | $name - >/dev/null 2>&1 &&
      { python_cmd=($name); break; }
  done
  [ "${#python_cmd[@]}" -gt 0 ] || fail "the rehearsal check needs Python 3 as python, python3 or py"
  "${python_cmd[@]}" - "$phase" "$rehearsal" "$launch" <<'PY'
import datetime as dt,hashlib,json,os
from pathlib import Path as P
import re,signal,socket,stat,subprocess,sys,tempfile,threading

def fail(message):
    print(f"check-authorization-binding: rehearsal rejected ({message})", file=sys.stderr); raise SystemExit(1)

def require(value, label):
    if not value: fail(label)

phase_path, rehearsal_path, launch_path = sys.argv[1:]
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
# END generated record syntax

fields=live_fields(live_lines(P(phase_path).read_text(encoding="utf-8-sig")))

def phase_value(name):
    values=fields.get(name.casefold(),[])
    require(len(values)==1 and values[0] and (name=="Scarce resource budget" or values[0].casefold()!="none"),f"invalid {name}")
    return values[0]

budget=budget_field(fields,fail)
require(budget is not None, "invalid Scarce resource budget")
if budget == "none":
    if rehearsal_path or launch_path:
        fail("a none budget accepts no rehearsal or launch artifact")
    print("check-authorization-binding: ok — scarce resource budget is none")
    raise SystemExit(0)
require(re.fullmatch(r"[1-9][0-9]* [^\s]+", budget), "invalid budget")
require(rehearsal_path and launch_path, "missing rehearsal or launch")

R,L,S,H,T,E = (
    phase_value(name) for name in ("Rehearsal receipt", "Rehearsal launch", "Rehearsal producer stub", "Rehearsal command hash", "Rehearsal terminal artifact", "Rehearsal environment keys"))
require(P(rehearsal_path).resolve() == P(R).resolve(), "rehearsal path differs from phase")
require(P(launch_path).resolve() == P(L).resolve(), "launch path differs from phase")

def quoted(value):
    if "\0" in value or "\\x" in value:
        return value.replace("\\","\\\\").replace("\0","\\x00")
    return value

def load_object(path, label):
    def reject_duplicate_members(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, f"duplicate {quoted(key)}")
            value[key] = item
        return value
    try: value = json.loads(P(path).read_text(encoding="utf-8"), object_pairs_hook=reject_duplicate_members)
    except (OSError, UnicodeError, ValueError) as exc: fail(f"invalid {label}: {exc}")
    require(type(value) is dict, f"invalid {label}")
    return value

r = load_object(rehearsal_path, "REHEARSAL_TERMINAL")
launch = load_object(launch_path, "launch record")
require(set(r) == set("rehearsed_command_hash stub_identity stubbed_components env_keys_present terminal_artifact_path exit_code disposition timestamp".split()), "invalid REHEARSAL_TERMINAL fields")
require(set(launch) == set("argv env_keys_present terminal_artifact_path launch_records metered_calls".split()), "invalid launch fields")

def text(value): return type(value) is str and bool(value)
def strings(value): return type(value) is list and bool(value) and all(text(item) for item in value)
def env(value): return strings(value) and value == sorted(value) and len(value) == len(set(value)) and all(re.fullmatch(r"[A-Z_][A-Z0-9_]*", item) for item in value)

require(text(r["rehearsed_command_hash"]) and re.fullmatch(r"[0-9a-f]{64}", r["rehearsed_command_hash"]), "invalid rehearsed_command_hash")
require(text(r["stub_identity"]), "invalid stub_identity")
require(strings(r["stubbed_components"]) and len(r["stubbed_components"]) == len(set(r["stubbed_components"])), "invalid stubbed_components")
require(env(r["env_keys_present"]), "invalid receipt env_keys_present")
require(text(r["terminal_artifact_path"]), "invalid receipt terminal_artifact_path")
require(type(r["exit_code"]) is int, "invalid exit_code")
require(r["disposition"] in {"PASS", "PASS_WITH_SCOPE_GAP", "FAIL"}, "invalid disposition")
require(text(r["timestamp"]) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z", r["timestamp"]), "invalid timestamp")
try:
    dt.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00"))
except ValueError:
    fail("invalid timestamp")

require(strings(launch["argv"]), "invalid argv")
require(env(launch["env_keys_present"]), "invalid launch env_keys_present")
require(text(launch["terminal_artifact_path"]), "invalid launch terminal_artifact_path")
for key in ("launch_records", "metered_calls"):
    require(type(launch[key]) is int and launch[key] >= 0, f"invalid {key}")
require(launch["metered_calls"] == 0, "rehearsal must consume zero metered calls")

if r["env_keys_present"] != launch["env_keys_present"] or r["terminal_artifact_path"] != launch["terminal_artifact_path"]: fail("receipt/launch identity mismatch")
h = hashlib.sha256(json.dumps({"argv": launch["argv"], "env_keys_present": sorted(launch["env_keys_present"])}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()
if r["rehearsed_command_hash"] != h or H != h: fail("command hash mismatch")
if P(T).resolve() != P(launch["terminal_artifact_path"]).resolve() or E != ",".join(launch["env_keys_present"]): fail("phase identity mismatch")
if r["exit_code"] != 0 or r["disposition"] == "FAIL": fail("nonzero or failed rehearsal")

components = r["stubbed_components"]
if "producer" not in components: fail("producer not stubbed")
extras = [item for item in components if item != "producer"]
if not extras:
    if r["disposition"] != "PASS" or components != ["producer"]: fail("invalid PASS components")
else:
    if r["disposition"] != "PASS_WITH_SCOPE_GAP": fail("scope-gap disposition required")
    residuals = fields.get("residual risk",[])
    missing = [item for item in extras if not any(re.search(r"(?<![\w.-])"+re.escape(item)+r"(?![\w-]|\.\w)",line) for line in residuals)]
    if missing: fail(f"residual risk omits {missing}")

stub_raw = os.environ.get("IMPLEMENTAUDIT_REHEARSAL_PRODUCER_STUB")
if not stub_raw: fail("missing producer stub")
s = P(stub_raw)
if s.resolve() != P(S).resolve(): fail("producer stub differs from phase")
if not s.is_file() or not os.access(s, os.X_OK): fail("invalid producer stub")
if r["stub_identity"] != "sha256:" + hashlib.sha256(s.read_bytes()).hexdigest(): fail("producer identity mismatch")

t = P(launch["terminal_artifact_path"])
if not t.parent.is_dir(): fail("missing terminal parent")

def require_absent_terminal(stage):
    try:
        existing = t.lstat()
    except FileNotFoundError:
        return
    kind = "symlink" if stat.S_ISLNK(existing.st_mode) else "existing owner"
    fail(f"terminal exists {stage}: {kind}")

require_absent_terminal("before wrapper execution")

# Both untrusted transport legs share one cleanup budget.  Their process trees
# are isolated so a timeout cannot strand a wrapper or substitutable producer.
PROCESS_TIMEOUT_SECONDS = 5

def bounded_diagnostic(raw):
    text = raw.decode("utf-8", errors="replace")[-4096:]
    return re.sub(r"(?im)^([A-Z_]*(?:TOKEN|SECRET|PASSWORD|API_KEY)[A-Z_]*=).*?$", r"\1<redacted>", text)

def terminate_process_tree(process):
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    else:
        try: os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError: pass

class BoundedProcessTimeout(Exception): pass

def run_bounded_process(command, env, label, timeout=PROCESS_TIMEOUT_SECONDS):
    options = {"env": env, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE}
    if os.name == "nt": options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else: options["start_new_session"] = True
    process = subprocess.Popen(command, **options)
    try:
        _, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        terminate_process_tree(process)
        _, stderr = process.communicate()
        detail = bounded_diagnostic(stderr)
        raise BoundedProcessTimeout(f"{label} timed out after {timeout}s" + (f": {detail}" if detail else ""))
    return process.returncode, stderr

bridge_fd, bridge_raw = tempfile.mkstemp(prefix=".implementaudit-rehearsal-mediator-bridge-", dir=t.parent)
os.close(bridge_fd)
bridge_path = P(bridge_raw)

mediator = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
mediator.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
mediator.bind(("127.0.0.1", 0))
mediator.listen(1)
mediator.settimeout(PROCESS_TIMEOUT_SECONDS + 1)
mediator_endpoint = f"127.0.0.1:{mediator.getsockname()[1]}"
bridge_path.write_text(f'''#!/usr/bin/env python3
import json,socket
h,p={mediator_endpoint!r}.rsplit(":",1)
with socket.create_connection((h,int(p)),timeout={PROCESS_TIMEOUT_SECONDS + 1}) as c:
 c.settimeout({PROCESS_TIMEOUT_SECONDS + 1})
 c.sendall(b"IMPLEMENTAUDIT_REHEARSAL_MEDIATOR\\n");r=json.loads(c.recv(1024))
raise SystemExit(r["exit_code"])
''', encoding="utf-8")
bridge_path.chmod(0o700)
mediated = {}

def run_bounded_stub():
    try:
        connection, _ = mediator.accept()
        with connection:
            connection.settimeout(PROCESS_TIMEOUT_SECONDS + 1)
            if connection.recv(64) != b"IMPLEMENTAUDIT_REHEARSAL_MEDIATOR\n":
                raise ValueError("invalid mediator request")
            command = ([sys.executable, str(s)] if s.suffix.casefold() == ".py" else [str(s)])
            result, _ = run_bounded_process(command, stub_env, "producer")
            mediated["exit_code"] = result
            connection.sendall(json.dumps({"exit_code": result}).encode("utf-8"))
    except Exception as exc:
        mediated["error"] = str(exc)

mediator_thread = threading.Thread(target=run_bounded_stub, daemon=True)
mediator_thread.start()

safe_parent_keys = {"COMSPEC", "PATH", "PATHEXT", "SYSTEMROOT", "SystemDrive", "SystemRoot", "TEMP", "TMP", "WINDIR"}
run_env = {key: os.environ[key] for key in safe_parent_keys if key in os.environ}
for key in launch["env_keys_present"]:
    run_env[key] = ""
stub_env = dict(run_env)
run_env.update({
    "IMPLEMENTAUDIT_REHEARSAL_PRODUCER_STUB": str(bridge_path),
})
try:
    try:
        completed, wrapper_stderr = run_bounded_process(launch["argv"], run_env, "wrapper", PROCESS_TIMEOUT_SECONDS + 2)
    except BoundedProcessTimeout as exc:
        fail(str(exc))
    except OSError as exc:
        fail(f"wrapper could not execute: {exc}")
finally:
    mediator_thread.join(PROCESS_TIMEOUT_SECONDS + 1)
    mediator.close()
    bridge_path.unlink(missing_ok=True)
if "error" in mediated: fail(f"mediator failed: {mediated['error']}")
if mediator_thread.is_alive() or "exit_code" not in mediated: fail("wrapper did not traverse mediator")
if mediated["exit_code"] != 0: fail(f"producer exited {mediated['exit_code']}")
if completed != 0:
    detail = bounded_diagnostic(wrapper_stderr)
    fail(f"wrapper exited {completed}" + (f": {detail}" if detail else ""))

require_absent_terminal("when publishing the rehearsal terminal")
try:
    terminal_fd = os.open(t, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except FileExistsError: fail("terminal appeared before publication")
with os.fdopen(terminal_fd, "w", encoding="utf-8") as terminal_file:
    terminal_file.write(json.dumps(r, indent=2) + "\n")
published = t.lstat()
if not stat.S_ISREG(published.st_mode) or published.st_nlink != 1: fail("terminal lost exclusive identity")
observed = load_object(str(t), "execution terminal")
if observed != r: fail("terminal receipt mismatch")

print("check-authorization-binding: ok — wrapper transport, mediated stub, and terminal receipt are bound")
PY
  exit $?
fi

auth=""; inv=""; state=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --auth) auth="$2"; shift 2;;
    --invocation) inv="$2"; shift 2;;
    --state) state="$2"; shift 2;;
    *) fail "unknown arg $1";;
  esac
done
[ -z "$state" ] || [ -f "$state" ] || fail "STATE file not found: $state"

live_record() {
  LC_ALL=C awk -v blocks="${2:-}" '
    function unpad(v) {
      sub(/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+/, "", v)
      sub(/([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+$/, "", v)
      return v
    }
    # A fence may follow one list marker. Backticks that close again on
    # their own line are inline code and open nothing.
    function opener(s) {
      sub(/^([-*+]|[0-9]+[.])[ \t]*/,"",s)
      if (!match(s,/^(````*|~~~~*)/)) return ""
      info=unpad(substr(s,RLENGTH+1))
      return s~/^`/ && info~/`/ ? "" : substr(s,1,RLENGTH)
    }
    function show(raw) {
      # Quote SOH and NUL as distinct non-word pairs before shell transfer.
      gsub(/\001/,"\001\003",raw);gsub(/\000/,"\001\002",raw)
      print raw
    }
    function emit(raw, s, n) {
      s=unpad(raw)
      if (f!="") {
        if (index(s,f)==1 && s~/^(````*|~~~~*)$/) f=""
        else if (blocks && !example) {
          # Text may be indented as far as the fence that opened its block.
          for (n=indent; n>0 && raw~/^[ \t]/; n--) raw=substr(raw,2)
          show(raw)
        }
        return
      }
      if ((f=opener(s))!="") {
        example=tolower(info)=="example";indent=index(raw,f)-1
        return
      }
      show(raw)
    }
    {
      if (NR==1) sub(/^\357\273\277/,"")
      sub(/\r$/,"")
      n=split($0,parts,/\r|\013|\014|[\034-\036]|\302\205|\342\200[\250\251]/)
      if(!n)emit("")
      for(i=1;i<=n;i++)emit(parts[i])
    }
  ' < "$1"
}
if [ -n "$state" ]; then state_rows="$(live_record "$state")" || fail "STATE read failed"; fi

# Durable intake mode (#137). An ungranted STATE stays cheap default-deny.
# A claimed authorization supplies the full record -> STATE -> invocation
# chain; partial carriers fail closed.
if [ -n "$state" ] && [ -z "$auth$inv" ]; then
  grant="$(LC_ALL=C awk '
    function fold(s) {gsub(/\304[\260\261]/,"i",s);gsub(/\305\277/,"s",s);return tolower(s)}
    {s=fold($0);gsub(/([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)/," ",s)}
    s~/^.+ authorized: *yes *$/ || (s~/[|] *standing-authorization *[|]/ && s~/[|] *active *[|]/) {required=1}
    END {print required ? "required" : "absent"}
  ' <<<"$state_rows")" || fail "cannot evaluate durable STATE"
  case "$grant" in
    required) fail "missing grant source for authorized STATE action";;
    absent) ;;
    *) fail "incomplete durable STATE observation";;
  esac
  printf 'check-authorization-binding: ok — durable STATE is default deny\n'
  exit 0
fi
if [ -n "$state" ] && { [ -z "$auth" ] || [ -z "$inv" ]; }; then
  fail "durable intake requires --auth and --invocation"
fi
[ -f "$auth" ] || fail "auth file not found: $auth"
[ -f "$inv" ] || fail "invocation file not found: $inv"

# Compare each contributing grant to its own active row. Only the selected
# grant supplies invocation bounds. No other source can lend its parameters.
set -f
# Bash test parses decimal integers and rejects operands outside intmax_t.
valid_range() {
  local LC_ALL=C
  [[ $1 =~ ^-?[0-9]+\.\.-?[0-9]+$ ]] &&
    [ "${1%%..*}" -le "${1#*..}" ] 2>/dev/null
}
valid_bound() {
  local LC_ALL=C pad=$'([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)'
  [[ -n $1 && ! "|$1|" =~ \|$pad*\| ]]
}
# live_record quotes SOH as SOH ETX and zero as SOH STX. Render each
# operand separately while the two spellings are still distinguishable.
render_operand() {
  local LC_ALL=C text="$1"
  if [[ $text == *$'\001\002'* || $text == *'\x'* ]]; then
    text="${text//\\/\\\\}"
    text="${text//$'\001\002'/\\x00}"
  fi
  printf '%s' "${text//$'\001\003'/$'\001'}"
}
read_grant() {
  local record="$1" name spec key
  if [ ! -f "$record" ]; then
    # STATE paths have already been decoded. CLI paths keep their spelling.
    if [[ ${2-} == state && $record == *'\x'* ]]; then record="${record//\\/\\\\}"; fi
    fail "auth file not found: $record"
  fi
  grant="$(live_record "$record")" || fail "authorization read failed"
  if [ -n "$state" ]; then
    for key in source issued_at grant_quote scope lifecycle action; do
      [ -n "$(value "$key")" ] || fail "missing grant source metadata: $key"
    done
    [ "$(value lifecycle)" = standing-authorization ] || fail "authorization lifecycle must be standing-authorization"
    [[ $(value issued_at) =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || fail "authorization issued_at must be YYYY-MM-DD"
  fi
  names="$(value binds)"
  for name in ${names//,/ }; do
    spec="$(value "$name")"
    [[ $record == "$auth" ]] || {
      valid_bound "$spec" && { [[ $spec != *..* ]] || valid_range "$spec"; }
    } || fail "malformed authorization: contributing bound parameter '$(render_operand "$name")' lacks a value or range"
  done
}
value() {
  LC_ALL=C awk -v key="${1//\\/\\\\}" '
  function fold(s) {gsub(/\304[\260\261]/,"i",s);gsub(/\305\277/,"s",s);return tolower(s)}
    index(fold($0),fold(key) ":")==1 {
      sub(/^[^:]*:([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*/, "");sub(/([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)*$/, "");v=$0;n++
    }
    END {if(n>1)exit 1; if(n) print v}' <<<"${2-$grant}" || fail "malformed authorization: duplicate or unreadable key $(render_operand "$1")"
}
read_grant "$auth"
binds="$names"
selected="$grant"

if [ -n "$state" ]; then
  inconsistent() { fail "AUTHORIZATION INCONSISTENT ($*)"; }
  owner_grants="$(LC_ALL=C awk -F "|" '
    function fold(s) {gsub(/\304[\260\261]/,"i",s);gsub(/\305\277/,"s",s);return tolower(s)}
    {
      s=fold($0);gsub(/([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)/," ",s)
      selected=(s~/[|] *standing-authorization *[|]/ && s~/[|] *active *[|]/)
      for(i=3;i<=9;i++)gsub(/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+|([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+$/, "", $i)
      if(selected && (NF<11 || fold($4)!="standing-authorization" || fold($8)!="active" || $5==""))exit 1
      if(NF>=11 && fold($4)=="standing-authorization")
        print $5 "|" $3 "|" $6 "|" fold($8) "|" $9
    }' <<<"$state_rows")" || inconsistent "unreadable grant rows"
  # Keep Unicode letters inside words even if the caller uses the C locale.
  # Only the already matched owner action can set these flags.
  # Every English form of an action word counts, in any letter case. A word
  # that only contains one, such as stage or prerelease, does not.
  trace_action() {
    local LC_ALL=C.UTF-8 action forms='tag(s|ged|ging)?|releas(e|es|ed|ing)|publish(es|ed|ing)?|publications?|provenance'
    action="$(printf '%s' "$1" | LC_ALL=C tr 'A-Z' 'a-z')"
    action="${action//[Ⓐ-ⓩ🄰-🅉🅐-🅩🅰-🆉]/.}"
    [[ $action =~ (^|[^[:alnum:]])commit(s|ted|ting)?([^[:alnum:]]|$) ]] && commit=yes
    [[ $action =~ (^|[^[:alnum:]])push(es|ed|ing)?([^[:alnum:]]|$) ]] && push=yes
    [[ $action =~ (^|[^[:alnum:]])($forms)([^[:alnum:]]|$) ]] && release=yes
    return 0
  }
  found=no; commit=no; push=no; release=no
  while IFS="|" read -r issuer ref action status record; do
    [[ $issuer == owner ]] || continue
    [[ $status == active ]] || continue
    [ -n "$record" ] || inconsistent "missing active grant"
    [[ $record != *$'\001\002'* ]] || inconsistent "invalid grant path"
    record="${record//$'\001\003'/$'\001'}"
    matches=0
    while IFS="|" read -r authority source subject lifecycle path; do
      [[ $authority == owner ]] || continue
      [[ $path != *$'\001\002'* ]] || inconsistent "invalid grant path"
      path="${path//$'\001\003'/$'\001'}"
      [[ $source == "$ref" && $subject == "$action" && ( $path == "$record" || $path -ef $record ) ]] || continue
      [[ $lifecycle == active && $matches == 0 ]] || inconsistent "duplicate or withdrawn active grant"
      matches=1
    done <<<"$owner_grants"
    [[ $matches == 1 ]] || inconsistent "unreadable active grant"
    read_grant "$record" state
    [[ $(value source) == "$ref" && $(value action) == "$action" ]] || inconsistent "grant metadata differs from STATE"
    if [ "$record" = "$auth" ]; then
      [[ $found == no && $grant == "$selected" ]] || inconsistent "ambiguous or changed selected grant"
      found=yes
    fi
    trace_action "$action"
  done <<<"$owner_grants"
  [ "$found" = yes ] || inconsistent "STATE lacks one active source-bound authorization row"
  grant="$state_rows"
  for label in Commit Push 'Tag/release/publication/provenance'; do
    case "$label" in Commit) expected=$commit;; Push) expected=$push;; *) expected=$release;; esac
    flag="$(value "$label authorized")" || inconsistent "duplicate authorization flag"
    # Bash 3.2 cannot change the case of a value itself.
    [ "$(printf '%s' "$flag" | LC_ALL=C tr 'A-Z' 'a-z')" = "$expected" ] || inconsistent "$label authorized: $(render_operand "$flag"), active source grants: $expected"
  done
fi
grant="$selected"

in_range() {  # value, spec
  local v="$1" spec="$2"
  [[ -n $v ]] || return 1
  case "$spec" in
    *..*) local lo="${spec%%..*}" hi="${spec##*..}"
          valid_range "$spec" || return 1
          [ "$v" -ge "$lo" ] 2>/dev/null && [ "$v" -le "$hi" ] 2>/dev/null ;;
    *) [[ $v != *"|"* && "|$spec|" == *"|$v|"* ]] ;;
  esac
}

# A parameter counts in every code block that is not labelled example.
invocation="$(live_record "$inv" blocks)" || fail "invocation read failed"
drifted=""
supplied=","
while IFS= read -r line; do
  [[ $line == [pP][aA][rR][aA][mM].* ]] || continue
  [[ $line =~ ^param\.([a-zA-Z0-9_-]+):[\ ]*(.*)$ ]] || fail "malformed invocation: expected param.name: value"
  short="${BASH_REMATCH[1]}"
  supplied+="$short,"
  # Read both operands with the same edge rules. Preserve interior bytes.
  v="$(value "param.$short" "$line")" || fail "cannot read invocation value"
  case ",$binds," in
    *",$short,"*) : ;;
    *) drifted="$drifted $short(unbound)"; continue;;
  esac
  spec="$(value "$short")"
  if ! valid_bound "$spec"; then
    drifted="$drifted $short(bound-without-value-or-range)"
  elif ! in_range "$v" "$spec"; then
    drifted="$drifted $short(=$(render_operand "$v") vs bound $(render_operand "$spec"))"
  fi
done <<<"$invocation"

for k in ${binds//,/ }; do
  [[ $supplied == *",$k,"* ]] \
    || drifted="$drifted $(render_operand "$k")(bound-but-unsupplied — runtime value unknown; defaults are never implicitly adopted)"
done

[ -z "$drifted" ] || drift "$drifted"
printf 'check-authorization-binding: ok — all consequential parameters bound and in range\n'
