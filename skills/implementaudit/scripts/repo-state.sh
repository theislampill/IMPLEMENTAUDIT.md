#!/usr/bin/env bash
# Read-only Git census.

set -uo pipefail

in_git_repo() {
  git rev-parse --is-inside-work-tree >/dev/null 2>&1
}

baseline_ok() {
  local baseline="${1:-}"
  [ -n "$baseline" ] || return 1
  [ "$baseline" = "no-git" ] && return 1
  git rev-parse --verify --quiet "${baseline}^{commit}" >/dev/null 2>&1
}

cmd_deliverable() {
  local baseline="$1"
  local path="$2"

  if in_git_repo && baseline_ok "$baseline"; then
    # Git can collapse a missing intermediate directory in the pathspec.
    if [ -e "$path" ]; then
      local untracked
      untracked="$(git --literal-pathspecs ls-files --others --exclude-standard -- "$path" 2>/dev/null | head -1 || true)"
      if [ -n "$untracked" ]; then
        printf 'present - untracked new file (%s)\n' "$untracked"
        return 0
      fi

      local stat
      stat="$(git --literal-pathspecs diff --stat "$baseline" -- "$path" 2>/dev/null || true)"
      if [ -n "$stat" ]; then
        printf 'present - changed vs baseline (%s)\n' \
          "$(printf '%s' "$stat" | tail -1 | sed 's/^[[:space:]]*//')"
      else
        printf 'present - exists, unchanged since baseline\n'
      fi
      return 0
    fi

    local deleted
    deleted="$(git --literal-pathspecs ls-files --deleted -- "$path" 2>/dev/null | head -1 || true)"
    if [ -n "$deleted" ]; then
      printf 'missing - tracked file deleted since baseline (%s)\n' "$deleted"
      return 1
    fi

    local tracked
    tracked="$(git --literal-pathspecs ls-files -- "$path" 2>/dev/null | head -1 || true)"
    if [ -n "$tracked" ]; then
      printf 'missing - tracked path not present on disk (%s)\n' "$tracked"
      return 1
    fi

    printf 'missing\n'
    return 1
  fi

  if [ -e "$path" ]; then
    printf 'present - exists on disk (baseline unavailable)\n'
    return 0
  fi
  printf 'missing\n'
  return 1
}

# Keep census exclusions visible.
note_excluded() {
  if [ "$1" -gt 0 ]; then
    printf 'repo-state: excluded %d run-root path(s) under .IMPLEMENTAUDIT/ from evidence\n' "$1" >&2
  fi
}

census_baseline() {
  if in_git_repo && baseline_ok "$2"; then
    return 0
  fi
  printf 'repo-state: %s baseline unavailable\n' "$1" >&2
  return 1
}

# Git lists new files only below the folder it is called in. The census is about the whole tree, so it starts at the top.
at_top() { local top; top="$(git rev-parse --show-toplevel)" && cd -- "$top"; }

cmd_changed_files() (
  local baseline="$1" paths excluded=0 file
  at_top || return $?
  census_baseline changed-files "$baseline" || return $?
  paths="$(
    {
      git diff --no-renames --name-only -z "$baseline" HEAD || exit $?
      git diff --cached --no-renames --name-only -z "$baseline" || exit $?
      git diff --no-renames --name-only -z "$baseline" || exit $?
      git ls-files --full-name --others --exclude-standard -z || exit $?
    } | while IFS= read -r -d '' file; do
      case "$file" in
        .IMPLEMENTAUDIT|.IMPLEMENTAUDIT/*) printf 'x %q\n' "$file" ;;
        *[[:cntrl:]\\\'\"]*) printf 'p %q\n' "$file" ;;
        *) printf 'p %s\n' "$file" ;;
      esac
    done | LC_ALL=C sort -u
  )" || return $?
  while IFS= read -r file; do
    case "$file" in
      'x '*) excluded=$((excluded + 1)) ;;
      'p '*) printf '%s\n' "${file#p }" ;;
    esac
  done <<< "$paths"
  note_excluded "$excluded"
)

cmd_added_lines() (
  local baseline="$1"
  at_top || return $?
  census_baseline added-lines "$baseline" || return $?
  local scratch physical here excluded=0 file code
  local committed_paths=() index_paths=()
  local diff_format=(--no-color --no-ext-diff --no-textconv --word-diff=none --no-renames --patch
    --output-indicator-new=+ --output-indicator-old=- '--output-indicator-context= ')
  scratch="$(mktemp -d)" || return $?
  trap 'rm -rf -- "$scratch"' EXIT
  here="$(pwd -P)" || return $?
  physical="$(cd -- "$scratch" && pwd -P)" || return $?

  # Publish only a complete census.
  git diff --cached --relative --no-renames --name-only -z -- . >"$scratch/paths" || return $?
  while IFS= read -r -d '' file; do
    case "$file" in .IMPLEMENTAUDIT|.IMPLEMENTAUDIT/*) continue ;; esac
    committed_paths+=("$file")
  done <"$scratch/paths"
  git diff --relative --no-renames --name-only -z -- . >"$scratch/paths" || return $?
  while IFS= read -r -d '' file; do
    case "$file" in .IMPLEMENTAUDIT|.IMPLEMENTAUDIT/*) continue ;; esac
    index_paths+=("$file")
  done <"$scratch/paths"
  {
    git diff "${diff_format[@]}" "$baseline" -- . ':(exclude).IMPLEMENTAUDIT' || return $?
    if [ "${#committed_paths[@]}" -gt 0 ]; then
      git --literal-pathspecs diff "${diff_format[@]}" "$baseline" HEAD -- "${committed_paths[@]}" || return $?
    fi
    if [ "${#index_paths[@]}" -gt 0 ]; then
      git --literal-pathspecs diff "${diff_format[@]}" --cached "$baseline" -- "${index_paths[@]}" || return $?
    fi
  } >"$scratch/patch" || return $?
  awk '
    /^diff --/ { in_hunk = 0 }
    /^@@ / { in_hunk = 1 }
    in_hunk && /^\+/ { print substr($0, 2) }
  ' "$scratch/patch" >"$scratch/added" || return $?

  git ls-files --others --exclude-standard -z >"$scratch/paths" || return $?
  while IFS= read -r -d '' file; do
    case "$file" in
      .IMPLEMENTAUDIT/*) excluded=$((excluded + 1)); continue ;;
    esac
    case "$here/$file" in "$physical/"*) continue ;; esac
    [ ! -L "$file" ] && [ -f "$file" ] || continue
    if LC_ALL=C grep -Iq . -- "$file"; then
      awk '1' <"$file" || return $?
    else
      code=$?
      [ "$code" -eq 1 ] || return "$code"
    fi
  done <"$scratch/paths" >>"$scratch/added" || return $?
  cat "$scratch/added" || return $?
  note_excluded "$excluded"
)

cmd_ignored_artifact() {
  local surface="$1" artifact="$2" digest_record="$3" authority_baseline="$4"
  case "$surface" in
    source)
      printf 'ignored-artifact: not-applicable for source surface\n'
      return 0
      ;;
    package|release) : ;;
    *) printf 'repo-state: ignored-artifact surface must be source, package, or release\n' >&2; return 2;;
  esac
  case "$artifact" in
    /*|[A-Za-z]:*|../*|*/../*)
      printf 'repo-state: ignored artifact must be repository-relative: %s\n' "$artifact" >&2
      return 1
      ;;
  esac
  case "$digest_record" in
    ''|/*|[A-Za-z]:*|../*|*/../*|./*|*/./*|*//*|*:*)
      printf 'repo-state: published digest record must be repository-relative: %s\n' "$digest_record" >&2
      return 1
      ;;
  esac
  printf '%s' "$authority_baseline" | grep -qE '^[0-9a-f]{40}$' || {
    printf 'repo-state: authority baseline must be a full 40-hex commit SHA\n' >&2
    return 1
  }
  in_git_repo && baseline_ok "$authority_baseline" || {
    printf 'repo-state: authority baseline is not a local commit: %s\n' "$authority_baseline" >&2
    return 1
  }
  git merge-base --is-ancestor "$authority_baseline" HEAD 2>/dev/null || {
    printf 'repo-state: authority baseline is not an ancestor of HEAD: %s\n' "$authority_baseline" >&2
    return 1
  }
  [ -f "$artifact" ] && [ ! -L "$artifact" ] || {
    printf 'repo-state: ignored artifact must be a regular non-symlink file: %s\n' "$artifact" >&2
    return 1
  }
  [ -f "$digest_record" ] && [ ! -L "$digest_record" ] || {
    printf 'repo-state: published digest record must be a regular non-symlink file: %s\n' "$digest_record" >&2
    return 1
  }
  if in_git_repo && ! git check-ignore -q -- "$artifact"; then
    printf 'repo-state: %s is not ignored; use normal deliverable evidence\n' "$artifact" >&2
    return 1
  fi
  if git ls-files --error-unmatch -- "$artifact" >/dev/null 2>&1; then
    printf 'repo-state: ignored artifact must be untracked: %s\n' "$artifact" >&2
    return 1
  fi
  git cat-file -e "${authority_baseline}:${digest_record}" 2>/dev/null || {
    printf 'repo-state: published digest record is not tracked at authority baseline %s: %s\n' \
      "$authority_baseline" "$digest_record" >&2
    return 1
  }
  git ls-files --error-unmatch -- "$digest_record" >/dev/null 2>&1 || {
    printf 'repo-state: published digest record is not tracked now: %s\n' "$digest_record" >&2
    return 1
  }
  git diff --quiet "$authority_baseline" -- "$digest_record" 2>/dev/null || {
    printf 'repo-state: published digest record differs from authority baseline: %s\n' "$digest_record" >&2
    return 1
  }
  cmp -s -- "$digest_record" <(git cat-file blob "${authority_baseline}:${digest_record}") || {
    printf 'repo-state: published digest record bytes are not authority-baseline bytes: %s\n' "$digest_record" >&2
    return 1
  }
  if command -v python >/dev/null 2>&1; then py_cmd=(python)
  elif command -v python3 >/dev/null 2>&1; then py_cmd=(python3)
  elif command -v py >/dev/null 2>&1; then py_cmd=(py -3)
  else printf 'repo-state: python is required for ignored-artifact\n' >&2; return 2
  fi
  "${py_cmd[@]}" - "$artifact" "$digest_record" "$surface" "$authority_baseline" <<'PY'
import hashlib
import pathlib
import re
import sys

artifact = pathlib.Path(sys.argv[1])
record = pathlib.Path(sys.argv[2])
surface = sys.argv[3]
authority_baseline = sys.argv[4]
key = artifact.as_posix()
matches = []
seen_paths = set()
for number, line in enumerate(record.read_text(encoding="utf-8").splitlines(), 1):
    if not line:
        continue
    match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
    if not match:
        print(f"repo-state: malformed published digest row {number}", file=sys.stderr)
        raise SystemExit(1)
    normalized = match.group(2).replace("\\", "/")
    if normalized in seen_paths:
        print(f"repo-state: duplicate published digest path {normalized}", file=sys.stderr)
        raise SystemExit(1)
    seen_paths.add(normalized)
    if normalized == key:
        matches.append(match.group(1))
if len(matches) != 1:
    print(f"repo-state: published digest record requires exactly one row for {key}", file=sys.stderr)
    raise SystemExit(1)
observed = hashlib.sha256(artifact.read_bytes()).hexdigest()
if observed != matches[0]:
    print(f"repo-state: stale ignored {surface} artifact {key}: observed={observed} published={matches[0]}", file=sys.stderr)
    raise SystemExit(1)
print(f"ignored-artifact: current | surface={surface} | path={key} | sha256={observed} | authority-baseline={authority_baseline}")
PY
}

cmd_commit_message() {
  local message_file="$1" ledger_linked="$2"
  [ -f "$message_file" ] && [ ! -L "$message_file" ] || {
    printf 'repo-state: commit-message input must be a regular non-symlink file: %s\n' "$message_file" >&2
    return 1
  }
  local py_cmd
  if command -v python >/dev/null 2>&1; then py_cmd=(python)
  elif command -v python3 >/dev/null 2>&1; then py_cmd=(python3)
  elif command -v py >/dev/null 2>&1; then py_cmd=(py -3)
  else printf 'repo-state: python is required for commit-message\n' >&2; return 2
  fi
  "${py_cmd[@]}" - "$message_file" "$ledger_linked" <<'PY'
import re
import sys
import unicodedata
from pathlib import Path

message = Path(sys.argv[1]).read_text(encoding="utf-8")
ledger_linked = sys.argv[2] == "yes"
lines = message.splitlines()
subject = lines[0].strip() if lines else ""
body = "\n".join(lines[1:]).strip()

conventional = re.fullmatch(
    r"(?P<type>[a-z][a-z0-9-]*)(?:\([^)\r\n]+\))?(?P<bang>!)?:\s+\S.*",
    subject,
)
class_b = (
    ledger_linked
    or conventional is None
    or conventional.group("type") in {"feat", "fix", "perf", "revert"}
    or conventional.group("bang") == "!"
    or re.search(r"(?m)^BREAKING CHANGE:\s+\S", body) is not None
)

if class_b and not body:
    print("repo-state: commit-message Class B requires a non-empty body", file=sys.stderr)
    raise SystemExit(1)

sha_tokens = re.findall(r"(?<![0-9a-f])[0-9a-f]{7,40}(?![0-9a-f])", body)
has_sha = any(
    len(token) == 40
    or (any(ch.isdigit() for ch in token) and any(ch in "abcdef" for ch in token))
    for token in sha_tokens
)
has_path_line = re.search(
    r"(?<![A-Za-z0-9_./:-])(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.[A-Za-z0-9_.-]+:[1-9][0-9]*\b",
    body,
) is not None
has_test_path = re.search(
    r"(?<![A-Za-z0-9_./:-])(?:fixtures|tests)/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_-]+\.[A-Za-z0-9_.-]+",
    body,
) is not None
sentinels = {"tbd", "todo", "none", "n/a", "na", "not-applicable", "unknown", "pending"}
# Use a second spelling only to veto placeholders, never to supply evidence.
reserved_gap = re.compile('[\u2065\ufff0-\ufff8\U000e0000\U000e0002-\U000e001f'
                           '\U000e0080-\U000e00ff\U000e01f0-\U000e0fff]').fullmatch
def wording(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text)
                   if not reserved_gap(c) and unicodedata.category(c) not in ("Mn", "Me", "Cf")
                   and not unicodedata.combining(c)
                   and c not in "\u115f\u1160\u3164\uffa0")

url = re.compile(r"\b[A-Za-z][A-Za-z0-9+.-]*://\S+")

def command_text(line):
    line = re.sub(r"(?im)^[ \t]*Evidence:[ \t]*", "", line)
    line = re.sub(r"<[^>\n]*>", " TBD ", line)
    line = url.sub(" TBD ", line)
    return re.sub(r"(?<![A-Za-z0-9_./:-])-\S+", " TBD ", line)

command_name = re.compile(
    r"(?im)(?<![A-Za-z0-9_./:<-])"
    r"((?!-)(?:/?[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]*[A-Za-z_][A-Za-z0-9_.-]*)"
    r"(?![A-Za-z0-9_./-]|:/)"
)
command_anchor = re.compile(
    command_name.pattern + r"[^\n]*\b(exit)(?:[ \t]+|:[ \t]*)[0-9]+(?=\s|$|[),;]|\.(?![0-9]))"
)

def excluded_command(name):
    key = name.lower()
    return key in sentinels or key.rsplit("/", 1)[-1] in sentinels

def compared_line(raw):
    # Mask URL spans in the comparison only. Preserve literal text outside
    # them so folding adjacent prose cannot supply a command.
    if url.search(wording(raw)):
        offsets = [i for i, char in enumerate(raw) for _ in wording(char)]
        pieces, start = [], 0
        for match in url.finditer(wording(raw)):
            pieces.extend((raw[start:offsets[match.start()]], " TBD "))
            start = offsets[match.end() - 1] + 1
        raw = "".join(pieces) + raw[start:]

    # Use command-name boundaries even where a label, option or punctuation
    # touches a word. Fold only the label and excluded names. Turning other
    # prose into ASCII could manufacture a command ahead of a placeholder.
    out, token = [], []
    for char in raw + " ":
        view = wording(char)
        if not view or re.fullmatch(r"[A-Za-z0-9_./-]+", view):
            token.append(char)
            continue
        original = "".join(token)
        token.clear()
        word = wording(original)
        if not word: original = ""  # A standalone mark cannot shield the Evidence label.
        if view == ":" and word.lower() == "evidence":
            out.append("Evidence:")
        else:
            out.append(word if excluded_command(word) else original)
            out.append(char)
    return "".join(out)

def named_command(raw):
    line = command_text(raw)
    match = command_anchor.search(line)
    if not match:
        return False
    names = [match[1]]
    # A mark may split TBD after T. Preserve the literal exit boundary.
    if not line.isascii():
        compared = command_name.search(wording(line[:match.start(2)]))
        if compared:
            names.append(compared[1])
    if not raw.isascii():
        # Compare before stripping Evidence or masking an option that
        # may be the end of not-applicable. Keep the exit boundary.
        spaced = re.sub(r"(?i)\b(?=exit(?:[ \t]+|:[ \t]*)[0-9])", " ", raw)
        compared = command_anchor.search(command_text(compared_line(spaced)))
        if not compared:
            return False
        names.append(compared[1])
    return not any(excluded_command(name) for name in names)

has_command_exit = any(named_command(line) for line in body.split("\n"))
has_occurrences = re.search(
    r"(?im)\boccurrences:\s*[0-9]+(?=\s|$|[),;]|\.(?![0-9]))",
    body,
) is not None
landed_values = re.findall(
    r"(?im)\b(?:anchor|hunk):\s*([^\s<]+)(?=\s|$)",
    body,
)
has_landed = any(
    value.lower().rstrip(".,;") not in sentinels
    and wording(value).strip()
    and wording(value).lower().rstrip(".,;") not in sentinels
    for value in landed_values
)
has_anchor = has_sha or has_path_line or has_test_path or has_command_exit or has_occurrences or has_landed
if class_b and not has_anchor:
    print("repo-state: commit-message Class B requires an evidence anchor", file=sys.stderr)
    raise SystemExit(1)

has_issue = re.search(r"(?<![A-Za-z0-9])#[1-9][0-9]*\b", body) is not None
direct_row_values = re.findall(
    r"(?im)^\s*(?:finding|ledger-row|andon-row|andon):\s*([A-Za-z0-9][A-Za-z0-9._-]*)(\S*)",
    body,
)
linkage_row_values = re.findall(
    r"(?im)^\s*linkage:\s*(?:ledger-row|andon):\s*([A-Za-z0-9][A-Za-z0-9._-]*)(\S*)",
    body,
)
row_values = direct_row_values + linkage_row_values
has_row = any(
    value.lower() not in sentinels
    and (any(ch.isdigit() for ch in value) or "-" in value)
    # Check the entire spelling up to the same row boundary after folding.
    # Only the original match can supply a row identifier.
    and re.split(r"[^a-z0-9._-]", wording(value + tail).lower(), 1)[0] not in sentinels
    for value, tail in row_values
)
if ledger_linked and not (has_issue or has_row):
    print(
        "repo-state: commit-message --ledger-linked requires finding, issue, ledger-row, or Andon linkage",
        file=sys.stderr,
    )
    raise SystemExit(1)

print(
    "commit-message: class={} | body={} | anchor={} | ledger-linked={}".format(
        "B" if class_b else "M",
        "present" if body else "absent",
        "present" if has_anchor else "not-required",
        "yes" if ledger_linked else "no",
    )
)
PY
}

subcommand="${1:-}"
shift 2>/dev/null || true

case "$subcommand" in
  commit-message)
    [ "$#" -ge 1 ] && [ "$#" -le 2 ] || {
      printf 'usage: repo-state.sh commit-message <message-file> [--ledger-linked]\n' >&2
      exit 2
    }
    ledger_linked=no
    if [ "$#" -eq 2 ]; then
      [ "$2" = "--ledger-linked" ] || {
        printf 'usage: repo-state.sh commit-message <message-file> [--ledger-linked]\n' >&2
        exit 2
      }
      ledger_linked=yes
    fi
    cmd_commit_message "$1" "$ledger_linked"
    ;;
  ignored-artifact)
    [ "$#" -eq 4 ] || {
      printf 'usage: repo-state.sh ignored-artifact <source|package|release> <artifact> <published-digest-record> <authority-baseline>\n' >&2
      exit 2
    }
    cmd_ignored_artifact "$1" "$2" "$3" "$4"
    ;;
  deliverable)
    [ "$#" -ge 2 ] || {
      printf 'usage: repo-state.sh deliverable <baseline> <path>\n' >&2
      exit 2
    }
    cmd_deliverable "$1" "$2"
    ;;
  changed-files)
    [ "$#" -ge 1 ] || {
      printf 'usage: repo-state.sh changed-files <baseline>\n' >&2
      exit 2
    }
    cmd_changed_files "$1"
    ;;
  added-lines)
    [ "$#" -ge 1 ] || {
      printf 'usage: repo-state.sh added-lines <baseline>\n' >&2
      exit 2
    }
    cmd_added_lines "$1"
    ;;
  ""|-h|--help|help)
    cat >&2 <<'EOF'
repo-state.sh - evaluate complete working-tree state vs a baseline commit.

  repo-state.sh deliverable   <baseline> <path>
  repo-state.sh changed-files <baseline>
  repo-state.sh added-lines   <baseline>
  repo-state.sh commit-message <message-file> [--ledger-linked]
  repo-state.sh ignored-artifact <source|package|release> <artifact> <published-digest-record> <authority-baseline>

Use a single baseline revision. Do not use a two-dot commit range for final
audit or cleanliness checks, because ranges miss staged, unstaged, and
untracked work. Invalid baselines and non-git directories degrade to
existence-only deliverable checks.
EOF
    exit 2
    ;;
  *)
    printf "repo-state.sh: unknown subcommand '%s'\n" "$subcommand" >&2
    exit 2
    ;;
esac
