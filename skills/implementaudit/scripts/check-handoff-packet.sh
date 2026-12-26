#!/usr/bin/env bash
set -euo pipefail
# Exchange names and text with Git and Python as UTF-8, also on Windows.
export PYTHONUTF8=1

# Receiving-side handoff packet inspection (#15). Read-only. Verifies a
# packet's mechanically recomputable Class-1 claims against live state and
# enforces the three-class reconciliation contract.
#
#   check-handoff-packet.sh <packet-file> [--repo-root <dir>]
#     [--receiver-requires-reproduction]
#
# The packet is a small key: value document. Recognized keys:
#   packet_id, packet_version, packet_content_hash, sender_run_id,
#   subject_repo, claimed_tree, claimed_branch, claimed_clean (yes|no),
#   owner_acceptance (free text; Class-3, preserved verbatim),
#   has_state_claims (yes|no), handoff_state,
#   implementation_identity_present, frozen_denominator_present,
#   acceptance_oracle_present, reproduction_inputs_present,
#   evaluator_schema_semantics_present, prior_evidence_present,
#   rejected_non_evidence_present, authority_stop_boundaries_present,
#   exact_handoff_receipt_present, current_state_ref, provenance_ref,
#   pending_effects_disposition, authority_capability_ref, discrepancy_state,
#   receiver_live_verification
#   (yes|no; prior/rejected may be not-applicable)
#
identity=(packet_id packet_version packet_content_hash sender_run_id)
required=(implementation_identity_present frozen_denominator_present
          acceptance_oracle_present reproduction_inputs_present
          evaluator_schema_semantics_present authority_stop_boundaries_present
          exact_handoff_receipt_present)
references=(current_state_ref provenance_ref pending_effects_disposition
            authority_capability_ref discrepancy_state receiver_live_verification)
optional=(prior_evidence_present rejected_non_evidence_present)
declare -A recognized=()
for k in "${identity[@]}" "${required[@]}" "${references[@]}" "${optional[@]}" \
         subject_repo claimed_tree claimed_branch claimed_clean owner_acceptance has_state_claims handoff_state; do
  recognized[$k]=1
done

# Exit 0 = accept/proceed (with a one-line verification note or a
# "nothing mechanical to verify" note). Exit 1 = contradicted or unverifiable Class-1
# claim: a named abnormality is emitted and dependent execution BLOCKS.
# Class-3 owner authorization is always echoed verbatim, never recomputed.
fail() { printf 'check-handoff-packet: %s\n' "$*" >&2; exit 1; }

unverifiable() {
  printf 'check-handoff-packet: UNVERIFIABLE Class-1 claim: %s (Git observation failed)\n' "$1" >&2
  fail "abnormality class evidence-mismatch — receiver re-derivation unavailable; dependent execution BLOCKS until acknowledged (audit NOT restarted)"
}

pkt="${1:-}"
[ -f "$pkt" ] || fail "packet file not found: ${pkt:-<none>}"
shift
repo_root="."
receiver_requires_reproduction=no
while [ "$#" -gt 0 ]; do
  case "$1" in
    --repo-root)
      [ "$#" -ge 2 ] || fail "--repo-root requires a directory"
      repo_root="$2"
      shift 2
      ;;
    --receiver-requires-reproduction)
      receiver_requires_reproduction=yes
      shift
      ;;
    *) fail "unknown argument: $1" ;;
  esac
done

# Capture once before parsing: a later replacement of the supplied pathname
# must not substitute fields after their content hash has been verified. Bash
# read preserves trailing newlines; NUL is a delimiter and is refused rather
# than silently discarded. This small text format is bounded at 1 MiB.
packet_bytes=""
capture_packet() {
  local LC_ALL=C
  if IFS= read -r -d '' -n 1048577 packet_bytes < "$pkt"; then
    [ "${#packet_bytes}" -le 1048576 ] || fail "packet exceeds 1 MiB text limit"
    fail "malformed packet: NUL bytes are not permitted"
  fi
  [ -n "$packet_bytes" ] || fail "packet is empty or unreadable"
}
capture_packet

# Classify physical records once. Only offsets, never transformed values,
# cross the parser boundary. Keep the original bytes for hashing and prose.
declare -A packet=()
packet_observed=()
packet_receiver=()
packet_fields() {
  local LC_ALL=C IFS=" " plan key begin end start size
  size=${#packet_bytes}
  # Count original CRLF widths before removing a line terminator for parsing.
  if ! plan="$(LC_ALL=C awk -v BINMODE=1 -v fields="${!recognized[*]}" -v size="$size" '
    BEGIN {
      offset=0
      n=split(fields,names," ");for(i=1;i<=n;i++) known[names[i]]=1
      n=split("Phase|Failing criterion|Probe and escalation history|Handoff trigger|Remaining blocker|Next owner action",names,/[|]/)
      for(i=1;i<=n;i++) receiver[tolower(names[i])]=names[i]
      pad="([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)"
      edge="(" pad "|[\140*_]|\357\273\277)"
      prefix="^(" edge "|[>|]|([-+]|[0-9]+[.)])" pad ")*"
    }
    function bad(reason) {
      print "ERROR malformed packet: " reason
      failed=1;exit 1
    }
    function trim(s) {sub("^" pad "+","",s);sub(pad "+$","",s);return s}
    function marker(s) {
      return s~/^[ \t]*((AUDIT|ANDON|FAILURE)_HANDOFF|AUDIT_(START|VERIFY|GAPS|WARNING|COMPLETE)|ANDON_(PROBE|ESCALATE)|IMPLEMENTAUDIT_(PHASE_(START|VERIFY|DONE)|PAUSE|RUN_COMPLETE|CONTINUITY_SAVED)|AGENTS_UPDATE_DECISION|CONTINUITY_DECISION)([ \t:]|$)/
    }
    function candidate(s, key) {
      sub(prefix,"",s)
      if(!match(s,/[:|]/))return ""
      key=substr(s,1,RSTART-1);sub(edge "+$","",key)
      return tolower(key)
    }
    # A fence may follow one list marker. Backticks that close again on
    # their own line are inline code and open nothing.
    function opener(s) {
      sub(/^([-*+]|[0-9]+[.])[ \t]*/,"",s)
      if(!match(s,/^(\140\140\140+|~~~+)/)) return ""
      info=trim(substr(s,RLENGTH+1))
      return s~/^\140/ && info~/\140/ ? "" : substr(s,1,RLENGTH)
    }
    function shown(s, v) {
      # Count separators on a copy. The packet and hash offsets stay physical.
      gsub(/\\[|]/,"x",s)
      return index(s,v ":")==1 || index(s,"- " v ":")==1 || s~("^[ \t]*[|][ \t]*" v "[ \t]*[|][^|]*[|][ \t]*$")
    }
    function physical(s, k,v,a,count,part,t,cells,raw,token,base,width) {
      count=split(s,a,/\r|\013|\014|[\034-\036]|\302\205|\342\200[\250\251]/)
      if(count>1)for(part=1;part<=count;part++) {
        t=a[part]
        if (offset==0 && part==1) sub(/^\357\273\277/,"",t)
        k=candidate(t)
        if(trim(t)~/^(\140\140\140|~~~)/ || marker(t) || k in receiver ||
           (k in known && (part>1 || k!="owner_acceptance")))
          bad("ambiguous logical line boundary")
      }
      t=s
      if (offset==0) sub(/^\357\273\277/,"",t)
      t=trim(t);width=length(s)
      if(fence=="") {
        if((fence=opener(t))!="") {example=tolower(info)=="example";indent=index(s,fence)-1;return}
      } else if(index(t,fence)==1 && t~/^(\140\140\140+|~~~+)$/) {fence="";pending=0;return}
      if(fence!="") {
        # A field counts here only in a form that is right outside a block,
        # a receiver field also in a list or a table. Every other line of
        # the block is text, and a block labelled example holds no field.
        k=candidate(s)
        if(k in known || k in receiver || marker(s))pending=1
        if(!example)for(v=indent;v>0 && s~/^[ \t]/;v--)s=substr(s,2)
        # A quoted phase table, as in ROADMAP.md, stays text.
        if(k=="phase" && tolower(s)~/^[ \t]*[|][ \t]*phase[ \t]*[|][ \t]*objective[ \t]*[|][ \t]*[^ \t|]/)return
        if(!example && k in receiver && s~("^[ \t]*[|][ \t]*" receiver[k] "[ \t]*[|]") && !shown(s,receiver[k]))
          bad("ambiguous field presentation " receiver[k])
        if(example || !((k in known && index(tolower(s),k ":")==1) || (k in receiver && shown(s,receiver[k])))) {
          if(k=="packet_content_hash")bad("hidden content hash")
          return
        }
      }
      k=candidate(s)
      if(k in receiver) {
        v=receiver[k]
        if(!shown(s,v))bad("ambiguous field presentation " v)
        if(seen[k]++)bad("duplicate key " v)
        gsub(/ /,"_",v)
        print "RECEIVER",offset,width,NR,v
        return
      }
      if(!(k in known))return
      if(index(tolower(s),k ":")!=1) {
        if(tolower(s)~("^" pad "*" k pad "*:"))bad("padded key " k " (malformed packet: ambiguous field presentation " k ")")
        bad("ambiguous field presentation " k)
      }
      if(seen[k]++)bad("duplicate key " k)
      raw=substr(s,length(k)+2)
      v=raw;sub(/^ +/,"",v)
      if(k=="packet_content_hash") {
        token=raw;sub("^" edge "+","",token);sub(edge "+$","",token)
        if(length(token)==64 && token~/^[0-9a-fA-F]+$/ &&
           (token!~/^[0-9a-f]+$/ || (raw!=token && raw!=" " token)))
          bad("non-bare SHA-256 packet_content_hash")
      }
      if(k!="owner_acceptance" && length(v) && !length(trim(v)))v=""
      print k,offset+width-length(v),length(v),offset,finish
    }
    {
      finish=offset+length($0)+1
      if(finish<=size)sub(/\r$/,"")
      physical($0)
      offset=finish
    }
    END {if(!failed) {if(pending)bad("unterminated fence");print "COMPLETE"}}
  ' <<<"$packet_bytes")"; then
    if [[ ${plan##*$'\n'} == 'ERROR '* ]]; then fail "${plan##*ERROR }"; fi
    fail "packet field evaluation failed"
  fi
  [[ $plan == COMPLETE || $plan == *$'\nCOMPLETE' ]] || fail "incomplete packet field evaluation"
  while read -r key begin size start end; do
    [[ $key != COMPLETE ]] || break
    if [[ $key == RECEIVER ]]; then
      [[ $begin =~ ^[0-9]+$ && $size =~ ^[0-9]+$ ]] || fail "invalid receiver projection"
      [[ $start =~ ^[1-9][0-9]*$ && $end =~ ^[a-zA-Z_]+$ ]] || fail "invalid receiver field"
      packet_receiver+=("${end//_/ }" "$start")
      packet_observed+=("$key" "${packet_bytes:begin:size}")
      continue
    fi
    [[ $key =~ ^[a-z_]+$ && ${recognized[$key]-} && $begin =~ ^[0-9]+$ && $size =~ ^[0-9]+$ && $start =~ ^[0-9]+$ && $end =~ ^[0-9]+$ ]] || fail "invalid packet projection"
    packet[$key]="${packet_bytes:begin:size}"
    packet_observed+=("$key" "${packet[$key]}")
    if [[ $key == packet_content_hash ]]; then hash_start=$start;hash_end=$end;fi
  done <<<"$plan"
}
packet_fields
# Packet identity is required.
for k in "${identity[@]}"; do
  [[ -n ${packet[$k]-} ]] || fail "packet missing required identity field: $k"
done

# Content-hash binding: when packet_content_hash is a sha256 (64 hex), it
# is RECOMPUTED over the packet bytes minus the packet_content_hash line
# — this is what makes identity and the verbatim Class-3 text tamper-
# evident (a rewritten authorization breaks the hash). A non-sha256 token
# cannot be verified and is said so out loud, never silently trusted
# (Fable review of PR #30).
phash="${packet[packet_content_hash]-}"
packet_hash_verified=no
if [[ $phash =~ ^[0123456789abcdef]{64}$ ]]; then
  if command -v sha256sum >/dev/null 2>&1; then hasher="sha256sum";
  elif command -v shasum >/dev/null 2>&1; then hasher="shasum -a 256";
  else hasher=""; fi
  if [ -z "$hasher" ] && [ "$receiver_requires_reproduction" = no ]; then
    # Direct inspection already needs Python. Verify the captured bytes
    # even when neither shell digest command is installed. Retain the
    # separate reproduction prerequisite and the original hash boundaries.
    live_hash="$(
      LC_ALL=C
      for python_name in python python3 'py -3'; do
        command -v "${python_name%% *}" >/dev/null 2>&1 || continue
        printf '%s%s' "${packet_bytes:0:hash_start}" "${packet_bytes:hash_end}" |
          $python_name -I -B -c 'import hashlib, sys; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())' && exit 0
      done
      exit 1
    )" || fail "cannot verify packet content hash"
    [ "$phash" = "$live_hash" ] || fail "packet content hash mismatch"
    packet_hash_verified=yes
  elif [ -n "$hasher" ]; then
    live_hash="$(LC_ALL=C; printf '%s%s' "${packet_bytes:0:hash_start}" "${packet_bytes:hash_end}" | $hasher | cut -d' ' -f1)"
    if [ "$phash" != "$live_hash" ]; then
      fail "packet content hash mismatch (claimed $phash, recomputed $live_hash) — packet identity or Class-3 content was altered after issue"
    fi
    packet_hash_verified=yes
  else
    printf 'check-handoff-packet: content hash not verifiable (no sha256 tool on host)\n'
  fi
else
  printf 'check-handoff-packet: content hash not verifiable (non-sha256 token) — identity binding rests on the issuer\n'
fi

# Class 3 (owner/authorization) is preserved verbatim, regardless of any
# Class-1 mismatch below.
owner="${packet[owner_acceptance]-}"
[ -n "$owner" ] && printf 'check-handoff-packet: Class-3 preserved verbatim: %s\n' "$owner"

# Receiver-relative READY boundary (R001F). The receiving continuation, not the
# sender, decides whether independent reproduction is required. In that mode a
# terminal handoff is incomplete unless its immutable implementation and
# acceptance-state bundle is explicitly carried. Ordinary implementation-only
# handoffs preserve the no-bundle cheap path.
if [ "$receiver_requires_reproduction" = yes ]; then
  handoff_state="${packet[handoff_state]-}"
  [ "${handoff_state^^}" = READY ] || \
    fail "RECEIVER_INCOMPLETE: reproduction-required handoff is not terminal READY"
  missing=""
  for k in "${required[@]}"; do
    value="${packet[$k]-}"
    [ "${value,,}" = yes ] || missing="$missing $k"
  done
  for k in "${references[@]}"; do
    value="$(printf '%s' "${packet[$k]-}" | LC_ALL=C awk '{gsub(/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+|([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+$/,"");print}')"
    if [[ $k == provenance_ref ]]; then provenance_view=$value; fi
    case "${value,,}" in
      ''|yes|no|true|false|present|absent|unknown) missing="$missing $k" ;;
    esac
  done
  for k in "${optional[@]}"; do
    value="${packet[$k]-}"
    case "${value,,}" in
      yes|not-applicable) : ;;
      *) missing="$missing $k" ;;
    esac
  done
  [ -z "$missing" ] || \
    fail "RECEIVER_INCOMPLETE: READY handoff lacks receiver-required acceptance state:$missing"
fi

# Resolve only the receiver-required current-state identity. Other acceptance
# semantics and Class-3 authority remain receiver obligations, never commands
# to evaluate. Keep the historical claimed_tree key's HEAD-commit meaning.
verify_receiver_reference() {
  [ "$receiver_requires_reproduction" = yes ] || return 0
  [ "$packet_hash_verified" = yes ] || \
    fail "RECEIVER_INCOMPLETE: reproduction requires a verified SHA-256 packet binding"
  local current_ref live_commit provenance
  printf '%s' "$claimed_tree" | grep -qiE '^[0-9a-f]{40}$' || \
    fail "RECEIVER_INCOMPLETE: current_state_ref requires a full claimed_tree commit identity"
  current_ref="${packet[current_state_ref]-}"
  case "$current_ref" in
    git:HEAD) : ;;
    git:*)
      [ "${current_ref,,}" = "git:${claimed_tree,,}" ] || \
        fail "RECEIVER_INCOMPLETE: current_state_ref must name the exact claimed commit"
      ;;
    file:*)
      # A name counts only if it runs Python 3: the Windows installer has no
      # python3, and the Microsoft Store leaves stand-ins that run nothing.
      local name python_cmd=()
      for name in python3 python 'py -3'; do
        command -v "${name%% *}" >/dev/null 2>&1 &&
          printf 'import sys\nraise SystemExit(sys.version_info[0] != 3)\n' | $name -I - >/dev/null 2>&1 &&
          { python_cmd=($name); break; }
      done
      [ "${#python_cmd[@]}" -gt 0 ] || \
        fail "RECEIVER_INCOMPLETE: safe file reference verification requires Python 3 as python3, python or py"
      "${python_cmd[@]}" -I - "$repo_root" "$current_ref" "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/canonical_custody.py" <<'PY'
import sys
import os
import hashlib
import re
import stat
from pathlib import Path

directories = []

def identity(info):
    return info.st_dev, info.st_ino, info.st_mode

def common_identity(info):
    # Windows has a creation time as st_ctime for a path and, from CPython
    # 3.12, a change time for an open file. Between the two leave it out.
    return identity(info) + (info.st_size, info.st_mtime_ns)

def file_identity(info):
    return common_identity(info) + (info.st_ctime_ns,)

def verify_windows_reference(parts, wanted):
    # Reuse the source-bound NTFS handle owner; it grants no state authority.
    import ctypes
    import msvcrt
    import types
    source = Path(sys.argv[3])
    before = os.lstat(source)
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or getattr(before, "st_file_attributes", 0) & 0x400):
        raise ValueError("unsafe canonical custody source")
    # Open the loader source itself without following a final reparse point,
    # retaining read-only/no-delete sharing through capture and pin checking.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
                       ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    create.restype = ctypes.c_void_p
    handle = create(str(source), 0x80000000, 1, None, 3, 0x00200000, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel.CloseHandle(handle)
        raise
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        if (common_identity(before) != common_identity(opened)
                or not stat.S_ISREG(opened.st_mode)
                or getattr(opened, "st_file_attributes", 0) & 0x400):
            raise ValueError("canonical custody source changed before capture")
        raw = stream.read(48071)
        after = os.fstat(stream.fileno())
    if (file_identity(before) != file_identity(os.lstat(source))
            or file_identity(opened) != file_identity(after)
            or len(raw) != 48070
            or hashlib.sha256(raw).hexdigest() != '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e'):
        raise ValueError("canonical custody source identity mismatch")
    custody = types.ModuleType("_handoff_canonical_custody")
    custody.__file__ = str(source)
    exec(compile(raw, str(source), "exec"), custody.__dict__)
    parts = [custody.component(part) for part in parts]
    parent = Path(sys.argv[1]).absolute().joinpath(*parts[:-1])
    with custody.Directory(parent) as directory:
        with custody.File(directory, parts[-1], maximum=sys.maxsize) as state:
            digest = hashlib.sha256()
            for chunk in iter(lambda: os.read(state.fd, 1024 * 1024), b""):
                digest.update(chunk)
            state.verify()
            if digest.hexdigest() != wanted:
                raise ValueError("current state digest mismatch")

try:
    match = re.fullmatch(r"file:(.+)#sha256=([0-9a-fA-F]{64})", sys.argv[2])
    if match is None:
        raise ValueError("file reference needs a SHA-256 binding")
    parts = match[1].split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError("file reference must stay beneath the receiver root")
    if os.name == "nt":
        verify_windows_reference(parts, match[2].lower())
        sys.exit(0)
    # Open each component relative to an already opened directory. No symlink
    # check/open race, path traversal, device/FIFO read, or command evaluation.
    if (os.open not in os.supports_dir_fd or
            os.stat not in os.supports_dir_fd or
            os.stat not in os.supports_follow_symlinks):
        raise NotImplementedError("host cannot safely open and re-stat relative paths")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open(sys.argv[1], directory_flags)
    directories.append((None, sys.argv[1], directory))
    for part in parts[:-1]:
        child = os.open(part, directory_flags, dir_fd=directory)
        directories.append((directory, part, child))
        directory = child
    fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                 dir_fd=directory)
    with os.fdopen(fd, "rb") as state:
        before = os.fstat(state.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("current state must be a regular file")
        digest = hashlib.sha256()
        for chunk in iter(lambda: state.read(1024 * 1024), b""):
            digest.update(chunk)
        after = os.fstat(state.fileno())
        if file_identity(before) != file_identity(after):
            raise ValueError("current state changed during verification")
        if digest.hexdigest() != match[2].lower():
            raise ValueError("current state digest mismatch")
        # An open descriptor survives renaming. Recheck the live file and its
        # whole naming chain while retaining the captured descriptors, so a
        # replaced file, parent, or receiver root cannot validate old bytes.
        named = os.stat(parts[-1], dir_fd=directory, follow_symlinks=False)
        if file_identity(named) != file_identity(after):
            raise ValueError("current state path no longer names captured bytes")
        for parent, name, opened in reversed(directories):
            named = os.stat(name, dir_fd=parent, follow_symlinks=False)
            if identity(named) != identity(os.fstat(opened)):
                raise ValueError("current state naming chain changed")
        if file_identity(os.fstat(state.fileno())) != file_identity(after):
            raise ValueError("current state changed during final identity check")
except (AttributeError, NotImplementedError):
    print("check-handoff-packet: RECEIVER_INCOMPLETE: safe file reference "
          "verification is unavailable on this host", file=sys.stderr)
    sys.exit(1)
except (OSError, ValueError):
    print("check-handoff-packet: RECEIVER_INCOMPLETE: current_state_ref is "
          "missing, unsafe, changed, or digest-mismatched", file=sys.stderr)
    sys.exit(1)
finally:
    for _, _, directory in reversed(directories):
        os.close(directory)
PY
      ;;
    *) fail "RECEIVER_INCOMPLETE: unsupported or unbound current_state_ref" ;;
  esac
  live_commit="$(git -C "$repo_root" rev-parse --verify HEAD 2>/dev/null)" || \
    fail "RECEIVER_INCOMPLETE: current repository commit is unavailable"
  [ "${claimed_tree,,}" = "$live_commit" ] || \
    fail "RECEIVER_INCOMPLETE: current_state_ref commit is stale"
  provenance=$provenance_view
  case "$provenance" in
    [pP][aA][cC][kK][eE][tT]:*)
      [ "${provenance#*:}" = "${packet[packet_id]-}" ] || \
        fail "RECEIVER_INCOMPLETE: provenance_ref names a different packet"
      ;;
  esac
}

# Only the captured packet is supplied. No implicit run or adjacent STATE.
# The old parser records key/value pairs in order, with the physical row
# where it checked receiver presentation only. NUL cannot occur in a packet.
check_packet_reader() {
  local LC_ALL=C name owner reply cmd=()
  for name in python python3 'py -3'; do
    command -v "${name%% *}" >/dev/null 2>&1 &&
      printf 'import sys\nraise SystemExit(sys.version_info[0] != 3)\n' | $name -I - >/dev/null 2>&1 &&
      { cmd=($name); break; }
  done
  [ "${#cmd[@]}" -gt 0 ] || fail "strict packet inspection requires Python 3"
  owner="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || fail "cannot locate packet reader"
  reply="$(printf '%s\0' "$packet_bytes" "${packet_observed[@]}" |
    "${cmd[@]}" -I -X utf8 -c "$(cat <<'PY'
import os, sys
from pathlib import Path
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
try:
    script_dir, packet = map(os.path.abspath,sys.argv[1:3])
    raw, *fields = sys.stdin.buffer.read().split(b"\0")
    if len(raw)!=int(sys.argv[3]) or fields.pop()!=b"" or len(fields)!=int(sys.argv[4]) or len(fields)%2:
        raise ValueError("incomplete packet input")
    values = [v.decode("utf-8") for v in fields]
    receiver = [(k,int(n)) for k,n in zip(sys.argv[7::2],sys.argv[8::2])]
    if len(receiver)!=values[::2].count("RECEIVER"):
        raise ValueError("incomplete receiver projection")
    facts = dict(receiver=receiver,packet_fields=list(zip(values[::2],values[1::2])),
                 hash_verified=sys.argv[5]=="yes", reproduction=sys.argv[6]=="yes")
    result = strict_read(script_dir,["handoff",packet,str(Path(script_dir).parent/"templates")],
                         {packet:raw},facts=facts)
    if not result: raise ValueError("missing packet reader result")
    sys.stdout.buffer.write(b"CHECKED")
except (OSError, ValueError) as exc:
    raise SystemExit("check-handoff-packet: "+str(exc))
PY
)" "$owner" "$pkt" "${#packet_bytes}" "${#packet_observed[@]}" "$packet_hash_verified" "$receiver_requires_reproduction" "${packet_receiver[@]}")" ||
    fail "strict packet inspection failed"
  [ "$reply" = CHECKED ] || fail "incomplete packet inspection"
  printf 'check-handoff-packet: packet-only inspection; run binding and authority remain receiver obligations\n'
  [ "$receiver_requires_reproduction" = yes ] || return 0
  printf 'check-handoff-packet: RECEIVER_ACCEPTANCE_STATE=COMPLETE — current-state identity verified; semantic/authority acceptance remains receiver-owned\n'
}

claimed_repo="${packet[subject_repo]-}"
claimed_branch="${packet[claimed_branch]-}"
claimed_tree="${packet[claimed_tree]-}"
claimed_clean="${packet[claimed_clean]-}"
# A sender's denial cannot erase a populated Class-1 claim. Only a genuinely
# empty claim population may skip the existing live comparisons below.
# The flag neither suppresses nor manufactures a mechanical claim.
if [ -z "$claimed_repo$claimed_branch$claimed_tree$claimed_clean" ]; then
  verify_receiver_reference
  check_packet_reader
  printf 'check-handoff-packet: nothing mechanical to verify (no Class-1 state claims)\n'
  exit 0
fi

# Class 1: recompute continuation-critical state and compare.
render_text() {
  local LC_ALL=C text="$1"
  if [[ $text == *'\x'* ]]; then text="${text//\\/\\\\}"; fi
  printf '%s' "$text"
}
note=""

if [ -n "$claimed_repo" ]; then
  live_repo="$(git -C "$repo_root" rev-parse --show-toplevel 2>/dev/null)" || unverifiable subject_repo
  live_repo="$(basename "$live_repo")"
  case "$claimed_repo" in
    */"$live_repo"|"$live_repo") : ;;
    *) note+=" subject_repo(claimed=$(render_text "$claimed_repo") live=$live_repo)";;
  esac
fi

if [ -n "$claimed_branch" ]; then
  live_branch="$(git -C "$repo_root" rev-parse --abbrev-ref HEAD 2>/dev/null)" || unverifiable claimed_branch
  [ "$claimed_branch" = "$live_branch" ] || note+=" branch(claimed=$(render_text "$claimed_branch") live=$live_branch)"
fi

if [ -n "$claimed_tree" ]; then
  # Full-SHA equality only: a prefix (even 39 chars) is never confirmed
  # tree identity — short tokens are display, not authority (#4; Fable
  # review of PR #30 found a 4-char prefix was accepted).
  if ! printf '%s' "$claimed_tree" | grep -qiE '^[0-9a-f]{40}$'; then
    note+=" tree(claimed=$(render_text "$claimed_tree") — not a full 40-hex SHA; short identity is never confirmed)"
  else
    live_tree="$(git -C "$repo_root" rev-parse HEAD 2>/dev/null)" || unverifiable claimed_tree
    if [ "${claimed_tree,,}" != "$live_tree" ]; then
      note+=" tree(claimed=$claimed_tree live=$live_tree)"
    fi
  fi
fi

if [ -n "$claimed_clean" ]; then
  live_status="$(git -C "$repo_root" status --porcelain 2>/dev/null)" || unverifiable claimed_clean
  if [ -z "$live_status" ]; then live_clean=yes; else live_clean=no; fi
  [ "${claimed_clean,,}" = "$live_clean" ] || note+=" clean(claimed=$(render_text "$claimed_clean") live=$live_clean)"
fi

if [ -n "$note" ]; then
  printf 'check-handoff-packet: CONTRADICTED Class-1 claim(s):%s\n' "$note" >&2
  printf 'check-handoff-packet: abnormality class evidence-mismatch — receiver re-derivation WINS; dependent execution BLOCKS until acknowledged (audit NOT restarted)\n' >&2
  exit 1
fi

verify_receiver_reference
check_packet_reader
printf 'check-handoff-packet: verified — Class-1 claims confirmed against live state; proceed\n'
