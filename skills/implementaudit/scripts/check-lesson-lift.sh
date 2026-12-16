#!/usr/bin/env bash
set -euo pipefail

fail() { printf 'check-lesson-lift: %s\n' "$*" >&2; exit 1; }

file="${1:-}"
[ -f "$file" ] || fail "record file not found: ${file:-<none>}"
repo_root="."
state_file="$file"
portable=no
shift
seen_root=no
seen_state=no
while [ "$#" -gt 0 ]; do
  case "$1" in
    --portable)
      [ "$portable" = no ] || fail "duplicate option: $1"
      portable=yes
      shift
      ;;
    --repo-root|--state-file)
      [ "$#" -ge 2 ] && [ -n "$2" ] && [[ $2 != --* ]] || fail "missing value for $1"
      if [ "$1" = --repo-root ]; then
        [ "$seen_root" = no ] || fail "duplicate option: $1"
        repo_root="$2"; seen_root=yes
      else
        [ "$seen_state" = no ] || fail "duplicate option: $1"
        state_file="$2"; seen_state=yes
      fi
      shift 2
      ;;
    *) fail "unknown option: $1" ;;
  esac
done
[ -f "$state_file" ] || fail "state file not found: $state_file"

quirk_threshold="${IMPLEMENTAUDIT_QUIRK_THRESHOLD:-2}"
case "$quirk_threshold" in
  0|2) ;;
  *) fail "IMPLEMENTAUDIT_QUIRK_THRESHOLD must be 0 or 2" ;;
esac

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
# Remove a file signature only before the first physical line is screened.
content="$(LC_ALL=C awk 'NR==1 {sub(/^\357\273\277/,"")} {print}' < "$file" | live_record /dev/stdin lesson)" || fail "lesson input read failed"
# Determine field ownership once. A field after a wrapped semicolon
# belongs to this record only if it uses the same recognized vocabulary.
# Keep recorded values and target names literal. A separate structural
# view preserves existing checks on surrounding prose. Pass complete UTF-8
# alternatives without changing the caller's character classes.
horizontal=$'\302\240|\341\232\200|\342\200\200|\342\200\201|\342\200\202|\342\200\203|\342\200\204|\342\200\205|\342\200\206|\342\200\207|\342\200\210|\342\200\211|\342\200\212|\342\200\257|\342\201\237|\343\200\200'
policy="$(awk -v horizontal="$horizontal" -v portable="$portable" '
  function trim(s) {gsub(/^[ \t]+|[ \t]+$/,"",s);return s}
  function label(s, key) {
    s=tolower(trim(s))
    if (s~/^(lesson observed|reason)[ \t]*=/) sub(/=.*/,"",s)
    else if (s~/^(decision|destination|target|authority|encoding written|mechanically active|active|installed current|enforcement state|recurrence class|cited as countermeasure|red exercise)[ \t]*:/) sub(/:.*/,"",s)
    else return ""
    key=trim(s)
    return key=="active" ? "mechanically active" : key
  }
  function reject(msg) {print "ERROR " msg;exit}
  # The exercise is a recorded literal invocation, never a shell program.
  # Keep argument text distinct from a separate final observed exit.
  function route(text) {
    text=tolower(trim(text))
    gsub(/[ \t]+/," ",text)
    sub(/\.$/,"",text)
    return text=="no-lift" ? "no lift" : text
  }
  function profile(mechanical) {
    if(portable=="yes" && fragment) {print "FRAGMENT";exit}
    if(portable=="yes" && mechanical) {print "EXTERNAL";exit}
  }
  function external(text) {
    return text~/^(checker|deterministic[ -]test|checker or deterministic test|checker-or-deterministic-test)$/
  }
  function invocation(text, word, quote, endquote, count, token) {
    while(length(text)) {
      quote=substr(text,1,1)
      if(quote=="\"" || quote=="\047") {
        text=substr(text,2)
        endquote=index(text,quote)
        if(!endquote)return 0
        word=substr(text,1,endquote-1)
        text=substr(text,endquote+1)
        if(text!="" && text!~/^[ \t]/)return 0
      } else {
        if(!match(text,/^[a-z0-9_.\/\\:+@%=-]+/))return 0
        word=substr(text,1,RLENGTH)
        text=substr(text,RLENGTH+1)
        if(text!="" && text!~/^[ \t]/)return 0
      }
      if(!count && (word!~/^[a-z0-9_.\/\\][a-z0-9_.\/\\:+ -]*$/ || word!~/[a-z0-9]/))return 0
      # Interpret results and placeholders on whole dequoted words too.
      # An option such as --expected-exit=0 is still argument data.
      if(word~/^--expected-exit([=: \t]|$)/)return 0
      token=trim(word)
      if(!count && (token!=word || (word~/[ \t]/ && word!~/[\/\\]/) ||
         (word~/:/ && word!~/^[a-z]:[\/\\][^:]+$/)))return 0
      if(token~/^(expected|expect|expectation|pending|unverified|unknown|todo|tbd|none|n\/a)([ \t:]|$)/ ||
         token~/^exit([=: \t]|$)/ || token~/(^|[ \t(])exit[ =:\t]+[0-9]/)return 0
      count++
      text=trim(text)
    }
    return count>0
  }
  {
    # A structural view discovers even a disguised header. Never use
    # substituted bytes for the selected record or its physical target.
    view=$0
    unusual=gsub(horizontal, " ", view)
    raw=trim($0)
    line=tolower(trim(view))
    if(line!~/^no-lift:/) scan=scan " " trim(view)
    if(line~/^lesson-lift:/) {
      n++; active=1; sub(/^[^:]*:/,"",raw)
    } else if(line~/^(#|$|no-lift:|audit_|implementaudit_|[-*+][ \t]+destination[ \t]*:)/ ||
              (previous!="" && previous!~/;$/ && line~/^destination[ \t]*:/) ||
              (previous~/;$/ && !label(view))) active=0
    if(active) {
      if(unusual) invalid_space=1
      record=record " " raw; previous=trim(raw)
    } else if(sub(/^([-*+][ \t]+)?destination[ \t]*:/,"",line) && external(route(line))) fragment=1
  }
  END {
    if(invalid_space) reject("non-ASCII horizontal whitespace in Lesson-lift record")
    if(n>1) reject("found " n " Lesson-lift records — one qualifying lesson produces exactly ONE canonical record")
    if(!n) {
      if(tolower(scan)~/qualifying trigger:|recurrence|governing[ -]rule|repeated (manual )?workaround|high consequence|cross-project reuse|owner request/)
        reject("qualifying lesson closed without a Lesson-lift routing record")
      profile(0)
      exit
    }
    bad="checker destination claims ACTIVE without a recorded red exercise (violating check must exit nonzero)"
    count=split(record,fields,/;/)
    for(i=1;i<=count;i++) {
      key=label(fields[i])
      if(!key) continue
      # Semicolons delimit fields even inside a quoted word. A broken
      # exercise cannot introduce a second decision through its tail.
      if(key=="red exercise") {
        segment=fields[i]
        gsub(/"[^"]*"|\047[^\047]*\047/,"",segment)
        if(segment~/["\047]/) reject(bad)
      }
      if(seen[key]++) {
        if(key=="reason" || key=="decision") reject("missing or ambiguous lift/no-lift decision with an empty reason or competing reasons")
        reject("competing Lesson-lift field: " key)
      }
      sub(/^[^=:]*[=:]/,"",fields[i])
      value[key]=trim(fields[i])
    }
    decision=tolower(value["decision"])
    reason=tolower(value["reason"])
    if(decision!~/^(lift|no-lift)$/ || reason!~/[[:alnum:]]/)
      reject("missing or ambiguous lift/no-lift decision with an empty reason or competing reasons")
    if(decision=="no-lift" && reason~/(^|[^[:alnum:]_])(easy|cheap|trivial)[ \t]+to[ \t]+redo[ \t]+by[ \t]+hand([^[:alnum:]_]|$)/)
      reject("no-lift reason is insufficient — record a substantive reason")
    destination=route(value["destination"])
    if(!seen["destination"] && decision=="no-lift") destination="no lift"
    mechanical=external(destination)
    if((decision=="no-lift")!=(destination=="no lift"))
      reject("inconsistent lesson decision and destination")
    if(seen["target"] && (value["target"]~/^([\/\\]|[a-zA-Z]:)/ ||
       value["target"]~/(^|[\/\\])\.\.([\/\\]|$)/))
      reject("lesson target must be repository-relative without parent traversal")
    if(!mechanical) {
      if(destination!~/^(no lift|current run only|project docs|project agents\.md\/claude\.md|project agents\.md|project claude\.md|template|reusable skill or command|implementaudit product issue|owner-authorized cross-project continuity)$/)
        reject("missing or unknown lesson destination")
      if(seen["target"] || seen["red exercise"] || tolower(value["mechanically active"])=="yes" || tolower(value["enforcement state"])=="active")
        reject("inconsistent lesson decision and destination")
      profile(0)
      exit
    }
    # Only this owner interprets selected fields. The portable consumer
    # must decline an external input before any target or host-note read.
    state=tolower(value["enforcement state"])
    active_claim=tolower(value["mechanically active"])
    citation=tolower(value["cited as countermeasure"])
    written=tolower(value["encoding written"])
    installed=tolower(value["installed current"])
    if(active_claim~/^unverified/ || state~/^unverified/ ||
       written~/^unverified/ || installed~/^unverified/)
      reject("unverified mechanical destination")
    if(state=="adopted_unenforced" && active_claim=="no") {
      if(citation!="no") reject("ADOPTED_UNENFORCED requires explicit uncited disposition")
      profile(1)
      exit
    }
    if(active_claim!="yes" || state!="active")
      reject("checker destination claims active without enforcement state ACTIVE")
    if(written!="yes" || (installed!="yes" && installed!="n/a"))
      reject("active checker requires written encoding and current or inapplicable installation")
    if(citation!="" && citation!="no" && citation!="yes")
      reject("unverified mechanical citation")
    if(active_claim=="yes") {
      if(!value["target"]) reject("checker destination claims active but names no target file")
      exercise=value["red exercise"]
      # Match the result on original bytes, before folding invocation words.
      if(!match(exercise,/[ \t]+exit(=| |: )[1-9][0-9]*$/) || RSTART<=1) reject(bad)
      result=substr(exercise,RSTART)
      command=trim(substr(exercise,1,RSTART-1))
      if(sub(/[ \t]+--expected-exit=[0-9]+$/,"",command) && result!~/^ exit=/) reject(bad)
      if(!invocation(tolower(command))) reject(bad)
      profile(1)
      print "TARGET " value["target"]
    }
  }
' <<<"$content")" || fail "record scan failed"
case "$policy" in
  "ERROR non-ASCII horizontal whitespace in Lesson-lift record") fail "${policy#ERROR }" ;;
esac
screened="$(awk -v horizontal="$horizontal" '{gsub(horizontal," "); print}' <<<"$content")" || fail "record scan failed"
flat="${screened//$'\n'/ }"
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
# The qualifying scan ignores `No-lift:` disposition lines: the one-off
# disposition describing itself ("no recurrence expected") must not
# trigger the ceremony the disposition exists to avoid (Fable review of
# PR #29).
if grep -Eqi '^[[:space:]]*no-lift:.*\b(easy|cheap|trivial) to redo by hand' <<<"$screened"; then
  fail "no-lift reason is insufficient — record a substantive reason"
fi

case "$policy" in
  FRAGMENT) echo EXTERNAL; exit 3 ;;
  EXTERNAL) exit 3 ;;
  "ERROR "*) fail "${policy#ERROR }" ;;
  "TARGET "*) target="${policy#TARGET }"
    [ -f "$repo_root/$target" ] && [ -s "$repo_root/$target" ] || fail "claimed-vs-active mismatch: destination is a checker/test claimed active, but target '$target' is missing/empty" ;;
esac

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

  quirk_rows="$(live_record "$state_file" | LC_ALL=C awk -F"|" '
    {line=$0; gsub(/^[ \t]+|[ \t]+$/,"",line)}
    line~/^##[ \t]/ {in_andon=tolower(line)~/^##[ \t]+andon log$/;modern=0;next}
    in_andon && /^\|/ {
      gsub(/[ \t]*\|[ \t]*/, "|", line)
      if (tolower(line) ~ /^\|#\|occ\|phase\|class\|/) {modern=1;next}
      if (!modern || line !~ /^\|[0-9]+\|/) next
      if (NF!=10 || $NF!="") exit 1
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
      [ "$portable" != yes ] || exit 3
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
        ' < "$host_notes")"
      fi
      [ "$note_count" -eq 1 ] \
        || fail "environment-quirk signature '$signature' must have exactly one host-note row (found $note_count)"
    fi
  done
fi

printf 'check-lesson-lift: ok\n'
