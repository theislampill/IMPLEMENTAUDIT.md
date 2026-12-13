#!/usr/bin/env bash
set -euo pipefail

fail() { printf 'check-lesson-lift: %s\n' "$*" >&2; exit 1; }

file="${1:-}"
[ -f "$file" ] || fail "record file not found: ${file:-<none>}"
repo_root="."
state_file="$file"
shift
while [ "$#" -gt 0 ]; do
  [ "$#" -ge 2 ] && [ -n "$2" ] || fail "missing value for $1"
  case "$1" in
    --repo-root) repo_root="$2" ;;
    --state-file) state_file="$2" ;;
    *) fail "unknown option: $1" ;;
  esac
  shift 2
done
[ -f "$state_file" ] || fail "state file not found: $state_file"

quirk_threshold="${IMPLEMENTAUDIT_QUIRK_THRESHOLD:-2}"
case "$quirk_threshold" in
  0|2) ;;
  *) fail "IMPLEMENTAUDIT_QUIRK_THRESHOLD must be 0 or 2" ;;
esac

live_record() {
  awk '
    {
      line=$0
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", line)
      if (fence!="") {
        if(index(line,fence)==1 && line~/^(````*|~~~~*)$/) fence=""
        next
      }
      if(match(line,/^(````*|~~~~*)/)) {fence=substr(line,1,RLENGTH);next}
    }
    {print}
  ' "$1"
}
content="$(live_record "$file")" || fail "lesson input read failed"
flat="${content//$'\n'/ }"
mentions() { grep -qiE "$1" <<<"$flat" || { [ "$?" -eq 1 ] || fail "record scan failed"; return 1; }; }

# 1. Forbidden closure claim: prevention is future evidence. Worded
# variants count too — "the recurrence has been prevented" and "prevents
# recurrence" are the same claim in disguise (Fable review of PR #29);
# intent forms ("meant/intended to prevent", "without preventing") are
# not claims and stay legal.
if mentions 'recurrence[ _-]?prevented|prevented recurrence|will not recur|cannot recur|recurrence[^.]{0,60}\b(prevented|averted)\b|\bprevents\b[^.]{0,40}\brecurrence'; then
  fail "closure claims recurrence prevented — prevention is future evidence, not a closure-time claim"
fi

# One canonical record: two Lesson-lift records in one closure are
# competing records, which the contract forbids (Fable review of PR #29).
record_count="$(printf '%s\n' "$content" | grep -ciE '^Lesson-lift:' || true)"
if [ "${record_count:-0}" -gt 1 ]; then
  fail "found $record_count Lesson-lift records — one qualifying lesson produces exactly ONE canonical record"
fi

# The qualifying scan ignores `No-lift:` disposition lines: the one-off
# disposition describing itself ("no recurrence expected") must not
# trigger the ceremony the disposition exists to avoid (Fable review of
# PR #29).
qual_scan="$(printf '%s\n' "$content" | awk 'tolower($0)!~/^no-lift:/'  | tr '\n' ' ')"
if [ "$record_count" -eq 0 ] && grep -qiE 'qualifying trigger:|recurrence|governing rule|governing-rule|repeated (manual )?workaround|high consequence|cross-project reuse|owner request' <<<"$qual_scan"; then
  # A one-off no-lift disposition line is the ONLY exception, and it does
  # not qualify. A qualifying lesson with no routing record fails.
  fail "qualifying lesson closed without a Lesson-lift routing record"
fi

# 2. No-lift reason quality.
if mentions '(no-lift|no lift)[^.]*\b(easy|cheap|trivial) to redo by hand'; then
  fail "no-lift reason 'easy/cheap to redo by hand' is insufficient — record a substantive reason"
fi
# A no-lift DECISION inside a Lesson-lift record requires a non-empty
# reason — an empty `reason =` field is a bare "no" (Fable review of
# PR #29). The one-off `No-lift:` disposition line is not a record and
# is exempt.
if mentions 'Lesson-lift:.*decision: *no-lift'; then
  reason_val="$(printf '%s' "$flat" | { grep -ioE 'reason *= *[^;]*' || true; } | head -n1 | sed -E 's/^[Rr]eason *= *//; s/^ +//; s/ +$//')"
  if [[ ! $reason_val =~ [[:alnum:]] ]]; then
    fail "no-lift decision with an empty reason — rejecting a lift requires a recorded reason"
  fi
fi

# Repeated host/tool failures reuse the existing transport-infrastructure
# class. At the governed second distinct occurrence, record one machine-local
# workaround or explicitly decline memoization. Duplicate rows for one Occ id
# count once, matching the run-root recurrence walker's occurrence semantics.
if [ "$quirk_threshold" -eq 2 ]; then
  normalize_quirk_signature() {
    printf '%s\n' "$1" \
      | tr '[:upper:]' '[:lower:]' \
      | sed -E \
          -e "s@[[:space:]]+at[[:space:]]+['\"]?[a-z]:[\\\\/].*([[:space:]]+(line|column|col)[[:space:]]*[:=#]?[[:space:]]*[0-9]+)?['\"]?[[:space:]]*\$@ @g" \
          -e "s@[[:space:]]+at[[:space:]]+['\"]?/.*([[:space:]]+(line|column|col)[[:space:]]*[:=#]?[[:space:]]*[0-9]+)?['\"]?[[:space:]]*\$@ @g" \
          -e 's@([[:space:]]+at[[:space:]]+)?[a-z]:\\[^ )|,;]+@ @g' \
          -e 's@([[:space:]]+at[[:space:]]+)?/([^ /|,;]+/)*[^ )|,;]+@ @g' \
          -e 's/[0-9]{4}-[0-9]{2}-[0-9]{2}[t ][0-9]{2}:[0-9]{2}:[0-9]{2}([.,][0-9]+)?(z|[+-][0-9]{2}:[0-9]{2})?/ /g' \
          -e 's/\b(pid|process)[[:space:]]*[:=#]?[[:space:]]*[0-9]+\b/ /g' \
          -e 's/\b(line|column|col)[[:space:]]*[:=#]?[[:space:]]*[0-9]+\b/ /g' \
          -e 's/:[0-9]+(:[0-9]+)?\b/ /g' \
          -e 's/\b[0-9a-f]{6,}\b/ /g' \
          -e "s/'//g" \
          -e "s/[^a-z0-9]+/ /g" \
      | awk '{
          for (i = 1; i <= NF; i++) {
            if ($i ~ /(error|exception)$/) {
              last = i + 6; if (last > NF) last = NF
              out = $i
              for (j = i + 1; j <= last; j++) out = out " " $j
              print out
              exit
            }
          }
        }'
  }

  declare -A quirk_occurrences=()
  declare -A quirk_counts=()
  declare -A quirk_repeat_key=()
  declare -A quirk_discriminator=()
  declare -A quirk_decision=()

  quirk_rows="$(live_record "$state_file" | awk '
    {line=$0; gsub(/^[[:space:]]+|[[:space:]]+$/,"",line)}
    /^## / {in_andon=tolower(line)~/^##[[:space:]]+andon log$/;next}
    in_andon && /^[[:space:]]*\|/ {
      gsub(/[[:space:]]*\|[[:space:]]*/, "|", line)
      print line
    }
  ')" || fail "cannot read STATE occurrence rows"

  while IFS='|' read -r _ row_num occ phase class abnormality countermeasure rerun outcome _rest; do
    has_discriminator=0
    if [[ ${abnormality,,} =~ blocker:[[:space:]]*environment-quirk[[:space:]]*\( ]]; then
      [ "$class" = transport-infrastructure ] || fail "environment-quirk discriminator must use Class transport-infrastructure"
      has_discriminator=1
      raw_signature="${abnormality#*(}"
      raw_signature="${raw_signature%)*}"
    else
      [ "$class" = transport-infrastructure ] || continue
      raw_signature="$abnormality"
    fi
    signature="$(normalize_quirk_signature "$raw_signature")"
    [ -n "$signature" ] || continue
    occurrence_key="$signature|$occ"
    if [ -z "${quirk_occurrences[$occurrence_key]+x}" ]; then
      quirk_occurrences[$occurrence_key]=1
      quirk_counts[$signature]="$(( ${quirk_counts[$signature]:-0} + 1 ))"
      if [ "${quirk_counts[$signature]}" -eq "$quirk_threshold" ]; then
        quirk_repeat_key[$signature]="$occurrence_key"
      fi
    fi
    [ "$has_discriminator" -eq 1 ] && quirk_discriminator[$occurrence_key]=1
    for label in Workaround 'Not memoized'; do
      [[ $countermeasure == *"$label:"* ]] || continue
      value="${countermeasure##*"$label:"}"
      if [[ ! ${value%%;*} =~ [[:alnum:]] ]]; then
        [ "$label" != Workaround ] || fail "Workaround: requires nonempty text"
        fail "Not memoized: requires a nonempty reason"
      fi
      if [[ ${quirk_decision[$occurrence_key]:-$label} != "$label" ]]; then
        fail "conflicting memoization decisions for the same occurrence"
      fi
      quirk_decision[$occurrence_key]="$label"
    done
  done <<< "$quirk_rows"

  for signature in "${!quirk_repeat_key[@]}"; do
    repeat_key="${quirk_repeat_key[$signature]}"
    [ -n "${quirk_discriminator[$repeat_key]+x}" ] \
      || fail "second distinct occurrence must use Blocker: environment-quirk"
    decision="${quirk_decision[$repeat_key]:-}"
    [ -n "$decision" ] || fail "environment-quirk signature '$signature' reached 2 distinct occurrences without Workaround: or Not memoized:"
    if [ "$decision" = Workaround ]; then
      shared_root="$repo_root"
      if common_dir="$(git -C "$repo_root" rev-parse --git-common-dir 2>/dev/null)"; then
        shared_root="$(unset CDPATH; cd -- "$repo_root" && cd -- "$(dirname -- "$common_dir")" && pwd -P)"
      fi
      host_notes="$shared_root/.IMPLEMENTAUDIT/host-notes.md"
      note_count=0
      if [ -f "$host_notes" ]; then
        note_count="$(awk -F'|' -v wanted="$signature" '
          /^[[:space:]]*#/ || /^[[:space:]]*$/ { next }
          NF == 4 {
            for (i=1;i<=4;i++) gsub(/^[[:space:]]+|[[:space:]]+$/, "", $i)
            if ($1!="" && tolower($2)==wanted && $3!="" &&
                $4~/^first-seen-run:[[:space:]]*[^[:space:]]/) count++
          }
          END { print count + 0 }
        ' "$host_notes")"
      fi
      [ "$note_count" -eq 1 ] \
        || fail "environment-quirk signature '$signature' must have exactly one host-note row (found $note_count)"
    fi
  done
fi

# 3. checker/test destination claimed active => target must be non-empty and
# exercised red once. Until then the encoding is ADOPTED_UNENFORCED and cannot
# be cited as a countermeasure.
if mentions 'destination: *(checker or deterministic test|checker|deterministic test)'; then
  if mentions 'enforcement state: *ADOPTED_UNENFORCED|mechanically active: *no'; then
    ! mentions 'cited as countermeasure: *yes' || fail "ADOPTED_UNENFORCED remediation cited as a countermeasure"
  fi
  if mentions 'mechanically active: *yes|active: *yes'; then
    mentions 'enforcement state: *ACTIVE' \
      || fail "checker destination claims active without enforcement state ACTIVE"
    target="$(printf '%s' "$content" | { grep -ioE 'target: *[^ ;,]+' || true; } | head -n1 | sed 's/[Tt]arget: *//')"
    [ -n "$target" ] || fail "checker destination claims active but names no target file"
    tpath="$repo_root/$target"
    if [ ! -s "$tpath" ]; then
      fail "claimed-vs-active mismatch: destination is a checker/test claimed active, but target '$target' is missing/empty"
    fi
    mentions 'red exercise: *[^;]+exit[ =:]+[1-9][0-9]*' \
      || fail "checker destination claims ACTIVE without a recorded red exercise (violating check must exit nonzero)"
  fi
fi

printf 'check-lesson-lift: ok\n'
