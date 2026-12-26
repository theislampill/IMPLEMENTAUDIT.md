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
      sub(/^([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+/, "", v)
      sub(/([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+$/, "", v)
      return v
    }
    # A fence may follow one list marker. Backticks that close again on
    # their own line are inline code and open nothing.
    function opener(s) {
      sub(/^([-*+]|[0-9]+[.])[ \t]*/,"",s)
      if(!match(s,/^(````*|~~~~*)/) || (s~/^`/ && substr(s,RLENGTH+1)~/`/)) return ""
      return substr(s,1,RLENGTH)
    }
    function emit(raw, line, cells, n, j) {
      line=unpad(raw)
      if (fence!="") {
        if(index(line,fence)==1 && line~/^(````*|~~~~*)$/) fence=""
        if(policy!="lesson") print ""
        return
      }
      if((fence=opener(line))!="") {
        if(policy!="lesson") print ""
        return
      }
      if (policy!="lesson" && line~/^\|/) {
        # An escaped pipe is text of its cell. A file separator, which ends
        # a line, can stand for it here.
        gsub(/\\[|]/,"\034",line)
        n=split(line,cells,/\|/)
        for(j=1;j<=n;j++) {
          cell=unpad(cells[j])
          # Only the modern repair evidence field treats code padding as
          # presentation. Never reinterpret a path, outcome or owner tag.
          if(policy=="repairs" && n==10 && j==8) {
            while(sub(/^`+/, "", cell) || sub(/`+$/, "", cell)) cell=unpad(cell)
          }
          gsub(/\034/,"\\|",cell)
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
# Validate the entire physical input before selecting any UTF-8 records.
valid_input() {
  LC_ALL=C awk '
    function invalid_utf8(s) {
      if (s !~ /[\200-\377]/) return 0
      # Consume only complete shortest-form scalars, excluding surrogates.
      gsub(/[\302-\337][\200-\277]|(\340[\240-\277]|[\341-\354\356\357][\200-\277]|\355[\200-\237])[\200-\277]|(\360[\220-\277]|[\361-\363][\200-\277]|\364[\200-\217])[\200-\277][\200-\277]/,"",s)
      return s ~ /[\200-\377]/
    }
    invalid_utf8($0) {exit 1}
  ' < "$1" || fail "invalid UTF-8 or unreadable lesson input"
}
valid_input "$file"
if [[ $state_file != "$file" ]]; then valid_input "$state_file"; fi
# Remove a file signature only before the first physical line is screened.
views="$(mktemp -d)" || fail "cannot allocate lesson views"
trap 'rm -f -- "$views"/{content,screened,flat,reasons}; rm -d -- "$views"' EXIT
LC_ALL=C awk 'NR==1 {sub(/^\357\273\277/,"")} {print}' < "$file" | live_record /dev/stdin lesson > "$views/content" || fail "lesson input read failed"
# Determine field ownership once. A field after a wrapped semicolon
# belongs to this record only if it uses the same recognized vocabulary.
# Keep recorded values and target names literal. A separate structural
# view preserves existing checks on surrounding prose. Pass complete UTF-8
# alternatives without changing the caller's character classes.
horizontal=$'\037|\302\240|\341\232\200|\342\200\200|\342\200\201|\342\200\202|\342\200\203|\342\200\204|\342\200\205|\342\200\206|\342\200\207|\342\200\210|\342\200\211|\342\200\212|\342\200\257|\342\201\237|\343\200\200'
# Bash classifies Unicode locally. The enclosed Latin letters below
# are symbols even on hosts whose locale calls them alphanumeric.
lesson_text() {
  local LC_ALL=C.UTF-8 text="$1" kind="$2" gap=$'[ \t]+'
  text="${text//[Ⓐ-ⓩ🄰-🅉🅐-🅩🅰-🆉]/.}"
  if [[ $kind == line ]]; then
    [[ ! $text =~ (^|[^[:alnum:]_])(easy|cheap|trivial)${gap}to${gap}redo${gap}by${gap}hand ]] ||
      fail "no-lift reason is insufficient — record a substantive reason"
    return 0
  fi
  [[ $text =~ [[:alnum:]] ]] || return 1
  if [[ $kind == no-lift && $text =~ (^|[^[:alnum:]_])(easy|cheap|trivial)${gap}to${gap}redo${gap}by${gap}hand([^[:alnum:]_]|$) ]]; then
    fail "no-lift reason is insufficient — record a substantive reason"
  fi
  return 0
}
policy="$(NO_LIFT="$views/reasons" LC_ALL=C awk -v horizontal="$horizontal" -v portable="$portable" '
  function trim(s) {gsub(/^[ \t]+|[ \t]+$/,"",s);return s}
  # The names of the fields, also as templates/PROTOCOL.md words them.
  function label(s, key) {
    s=tolower(trim(s))
    if (s~/^(lesson observed|reason)[ \t]*[=:]/) sub(/[=:].*/,"",s)
    else if (s~/^(decision|destination|target|authority|encoding written|mechanically active|active|installed current|enforcement state|recurrence class|cited as countermeasure|red exercise)[ \t]*:/) sub(/:.*/,"",s)
    else if (s~/^(lift\/no-lift decision|authority required|encoding mechanically active|installed(\/deployed)? copy current|(the )?recurrence class this encoding prevents|later prevention evidence)[ \t]*:/) sub(/:.*/,"",s)
    else return ""
    key=trim(s)
    if(key=="active" || key=="encoding mechanically active") return "mechanically active"
    if(key=="lift/no-lift decision") return "decision"
    if(key=="authority required") return "authority"
    if(key~/copy current$/) return "installed current"
    return key~/recurrence class/ ? "recurrence class" : key
  }
  function reject(msg) {print "ERROR " msg hint;exit}
  # Count deciding names separately from the interpretation of values.
  # The count lasts to the next blank line even when a heading ends a value.
  function count_name(key) {
    # Track descriptive names too, even after value collection stops.
    # Only repeated() decides which counts can refuse the record.
    if(key!="") names[records,key]++
  }
  function count_names(s, lead, count, parts, i, piece) {
    s=tolower(s)
    if(lead) {
      count=split(s,parts,/;/)
      for(i=1;i<=count;i++) count_name(label(plain(trim(parts[i]))))
      return
    }
    while(match(s,/(^|[^a-z])((decision|destination|encoding written|active|installed current|copy current|enforcement state|cited as countermeasure|red exercise|reason)[*_\140 \t]*:)/)) {
      piece=substr(s,RSTART,RLENGTH);s=substr(s,RSTART+RLENGTH)
      gsub(/[*_\140]/,"",piece);sub(/^[^a-z]/,"",piece)
      if(piece~/^copy current/) piece="installed " piece
      count_name(label(piece))
    }
  }
  # The first line of a field names it at its start. A line that names the
  # field again is text beside the record, so names count anywhere in it.
  function count_line(s, key) {
    key=label(s)
    # A continuation can supply a field after a semicolon. Conversely,
    # the paragraph remembers names even when value collection has ended.
    if(key=="" || (!names[records,key] && !(key in have))) {count_names(s,key!="");return}
    count_name(key);sub(/^[^=:]*[=:]/,"",s);count_names(s)
  }
  function repeated(number, decision) {
    if(names[number,"destination"]>1) return 1
    if(whole[number]) return 0
    return (names[number,"decision"]>1 || names[number,"encoding written"]>1 ||
      names[number,"mechanically active"]>1 || names[number,"installed current"]>1 ||
      names[number,"enforcement state"]>1 || names[number,"cited as countermeasure"]>1 ||
      names[number,"red exercise"]>1 || (decision=="no-lift" && names[number,"reason"]>1))
  }
  # The exercise is a recorded literal invocation, never a shell program.
  # Keep argument text distinct from a separate final observed exit.
  function route(text) {
    text=tolower(trim(text))
    gsub(/[ \t]+/," ",text)
    sub(/\.$/,"",text)
    if(text~/^`[^`]+`$/) text=substr(text,2,length(text)-2)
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
  function nonmechanical(text) {
    return text~/^(no lift|current run only|project docs|project agents\.md\/claude\.md|project agents\.md|project claude\.md|template|reusable skill or command|implementaudit product issue|owner-authorized cross-project continuity)$/
  }
  # A value of a closed set, a target or an observed exit is whole. Other
  # values are free text, which may go on in the next line.
  function complete(key, value) {
    value=tolower(trim(value))
    if(key=="destination") return nonmechanical(route(value)) || external(route(value))
    if(key=="target") return value~/^[^ \t]+$/
    if(key=="red exercise") return value~/[ \t]exit(=| |: )[1-9][0-9]*$/
    if(key=="enforcement state") return value~/^(active|adopted_unenforced)$/
    return key~/^(decision|encoding written|mechanically active|installed current|cited as countermeasure)$/ &&
      value~/^(lift|no-lift|yes|no|n\/a)$/
  }
  # What ends an open record besides a new field: a list item, a table
  # row, a quote below an unquoted record, a line below a whole value, or
  # text that names another destination.
  function ends_record(s) {
    return s~/^([-*+]|[0-9]+[.)])([ \t]|$)/ || s~/^\|/ || (s~/^>/ && !cited) ||
      (("destination" in have) && tolower(s)~/[^a-z]destination[*_` \t]*:/) ||
      (finished && !(last_key=="destination" && tolower(s)~/^or deterministic[ \t-]+test/))
  }
  # Has the open record all that its destination needs?
  function enough() {
    return ("decision" in have) && ("reason" in have) && ("destination" in have) &&
      (have["destination"]=="plain" || ("red exercise" in have) || ("cited as countermeasure" in have))
  }
  # A new field has the same meaning after a repeated label as it does
  # at the start of a line. Keep the last value for wrapped fields.
  function remember(key, field) {
    have[key]=1;last_key=key;last_value=field
    sub(/^[^=:]*[=:]/,"",last_value)
    if(key=="destination" && nonmechanical(route(last_value))) have[key]="plain"
  }
  # Text outside the records: 1 if it names a checker or a test as the
  # destination, 2 if it also credits one.
  function claims(text) {
    if(text!~/destination[*_` \t]*:[*_` \t]*(checker|deterministic[ \t-]+test)([^a-z]|$)/) return 0
    return text~/(^|[^a-z])(active|cited as countermeasure)[*_\140 \t]*:[*_\140"\047 \t]*yes([^a-z]|$)/ ? 2 : 1
  }
  # Does the text cite an unenforced one, or name a target that no active
  # record has proven?
  function stray(text, name) {
    if(text~/adopted_unenforced/ && text~/cited as countermeasure[*_` \t]*:[*_` \t]*yes([^a-z]|$)/) return 1
    while(match(text,/(^|[^a-z])target[*_` \t]*:[*_` \t]*[^ \t;,*`]+/)) {
      name=substr(text,RSTART,RLENGTH);text=substr(text,RSTART+RLENGTH)
      sub(/^[^:]*:[*_` \t]*/,"",name)
      if(!(name in proven)) return 1
    }
    return 0
  }
  function unrouted(mark) {
    hint=""
    reject("a checker or test is claimed without a readable record. Write one line: " mark "Lesson-lift: lesson observed = <lesson>; decision: lift; reason = <reason>; destination: checker; target: <file>; authority: <owner>; encoding written: yes; mechanically active: yes; installed current: n/a; enforcement state: ACTIVE; red exercise: <command> exit=1")
  }
  # Read a label in bold type or backticks, or behind list, number and
  # quote marks, as the plain label.
  function plain(s, mark, head, tail, i) {
    while(sub(/^>[ \t]*/,"",s) || sub(/^([-*+]|[0-9]+[.)])[ \t]+/,"",s) || sub(/^\[[ xX]\][ \t]+/,"",s)) {}
    if(match(s,/^[*_`]+/)) {
      mark=substr(s,1,RLENGTH);head=substr(s,RLENGTH+1)
      i=index(head,mark)
      if(i>1) {
        tail=substr(head,i+length(mark));head=substr(head,1,i-1)
        if(head~/:/ || tail~/^[ \t]*:/ || label(head tail)) s=head tail
      }
    }
    return s
  }
  # What ends an open No-lift field: a list item, a table row, or a label
  # of one to four words. An address, a drive or a time is no label.
  function ends_reason(s, view) {
    view=plain(s)
    if(below_label && tolower(view)~/^reason[ \t]*[:=]/) return 0
    return s~/^([-*+]|[0-9]+[.)])([ \t]|$)/ || s~/^\|/ || labelled(view)
  }
  function labelled(s) {
    return s~/^[^ \t:|]+([ \t]+[^ \t:|]+)?([ \t]+[^ \t:|]+)?([ \t]+[^ \t:|]+)?:([ \t]|$)/
  }
  function finish_reason() {
    if (!in_reason)return
    gsub(/\001/,"\001\003",reason_text);gsub(/\000/,"\001\002",reason_text)
    print reason_text > ENVIRON["NO_LIFT"]
    in_reason=0;reason_text=""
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
      if(index(word,"\000"))return 0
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
    literal=tolower(raw)
    starts=tolower(plain(raw))~/^no[- ]lift[ \t]*:/
    # A hash in ordinary prose (such as an issue number) is not a heading.
    if(starts || raw=="" || (raw~/^#+([ \t]|$)/ && raw!~/^#######/))finish_reason()
    else if(in_reason && ends_reason(raw))finish_reason()
    below_label=starts
    # Only a plain label, also behind a list mark, frees its field from the
    # search for a trigger. Behind another label or from a quoted line on,
    # the text is also read for its own trigger.
    if(starts) {in_reason=1;traced=literal!~/^([-*+] )?no[- ]lift:/;literal=tolower(plain(raw))}
    if(in_reason) {
      if(raw~/^>/) traced=1
      if(traced) scan=scan " " trim(view)
      last=match(literal,/\.([ \t]|$)/)
      # Match gaps on the selected reason, after deciding literal field edges.
      piece=(last ? substr(literal,1,last) : literal)
      gsub(horizontal," ",piece)
      reason_text=reason_text " " piece
      if(last)finish_reason()
    } else scan=scan " " trim(view)
    # The word reason names a field even though its value uses an equals sign.
    # An editor may break a record that stands on one line. Then the name of
    # a field can go on here, and after a full stop the text of the lesson or
    # the reason. No other line completes a record that ended before it.
    piece=record[records];sub(/^.*;/,"",piece);piece=trim(piece)
    joined=raw;sub(/;.*/,"",joined);joined=piece " " trim(joined)
    broken=active && piece!="" && !label(piece) && label(joined)
    open_text=flow && !enough() && last_key~/^(lesson observed|reason)$/ && tolower(record[records])!~/decision[ \t]*:[ \t]*no-lift/
    # A line that begins with another label adds nothing to the record.
    front=plain(raw);sub(/;.*/,"",front)
    unknown=!broken && labelled(front) && !label(front)
    foreign=!broken && !label(raw) && (literal~/^[a-z][a-z0-9_-]*:([ \t]|$)/ || (row && unknown))
    # A field may stand on its own line, also as a list item. A row that
    # already has all its fields takes none from the lines below it. It is
    # no such row if one of its fields began on a line of its own.
    # Ending a value does not end the paragraph. In particular, names
    # beginning with audit_ or implementaudit_ can be ordinary notes.
    if(line=="" || line~/^#+[ \t]*[0-9]/ || (line~/^#+([ \t]|$)/ && line!~/^#######/)) paragraph=0
    field=(paragraph && !broken) ? label(plain(raw)) : ""
    if(paragraph && (!field || !active || field in have)) crowded[records]=1
    if(line=="") {counting=0;block++}
    else around[block]=around[block] " " line
    if(counting) {
      if(broken) count_names(joined substr(raw,index(raw ";",";")),1)
      else count_line(plain(raw))
    }
    # Keep both halves of a separate claim within this paragraph.
    # A sentence may continue a free-text field or stand on its own.
    # A first description can quote a field name. A repeat is text
    # beside the record and must still be checked for checker credit.
    if(paragraph && (!field || field=="destination" || field in have) && claims(line)) checker_named[records]=1
    if(paragraph && line~/(^|[^a-z])(active|cited as countermeasure)[*_\140 \t]*:[*_\140"\047 \t]*yes([^a-z]|$)/) credited[records]=1
    shown=raw;sub(/^#+[ \t]+/,"",shown);shown=plain(shown)
    if(line~/^lesson-lift:/) {
      n++; opens(raw); sub(/^[^:]*:/,"",raw); flow=trim(raw)!=""
    } else if(tolower(shown)~/^lesson-lift[ \t]*:/ && tolower(shown)~/[^a-z](decision|destination)[*_` \t]*:/) {
      # In another form the label opens a record only with a decision or a
      # destination behind it. Otherwise the line is prose.
      opens(raw); raw=shown; sub(/^[^:]*:/,"",raw); flow=trim(raw)!=""
    } else if(field && field in have) {
      # Prose can end a value without erasing an answer in this paragraph.
      # Inspect every segment even when the leading label is ordinary text.
      count=split(plain(raw),parts,/;/)
      for(i=1;i<=count;i++) {
        key=label(parts[i])
        if(!settled && key) {
          if(!(key in have) || (answers(key,parts[i]) && differs(key,parts[i]))) {
            record[records]=record[records] ";" parts[i]
            remember(key,parts[i])
            previous=trim(parts[i]);finished=complete(last_key,last_value)
          } else if(key=="reason") repeated_reason[records]=1
          else if(key=="target" && !same_target(place(parts[i]),place(record[records])))
            other_target[records]=1
        }
      }
      outside=outside " " line
      next
    } else if(field && !settled && line!~/^#/) {
      # A foreign label owns no lesson fields. The next recognized
      # label can still supply a field in this paragraph.
      active=1
      if(record[records]!~/^[ \t]*$/ && record[records]!~/;[ \t]*$/) record[records]=record[records] ";"
      raw=plain(raw)
    } else if(starts || foreign || (previous~/\.$/ && !open_text) || (field && settled) ||
              line~/^(#|$|no-lift:|audit_|implementaudit_|[-*+][ \t]+destination[ \t]*:)/ ||
              (previous!="" && previous!~/;$/ && line~/^destination[ \t]*:/) ||
              (previous~/;$/ && !label(view))) active=0
    else if(active && (ends_record(raw) || unknown)) {
      # In a record with one field on each line, a line with an unknown
      # label is one more field, which the checks below ignore.
      if(!row && !enough() && (raw~/^([-*+]|[0-9]+[.)])[ \t]/ || labelled(plain(raw)))) {
        record[records]=record[records] ";";raw=plain(raw);sub(/;.*/,"",raw);last_key=last_value=""
      } else active=0
    }
    if(active) {
      if(unusual) invalid_space=1
      record[records]=record[records] " " raw; previous=trim(raw)
      count=split(raw,fields,/;/);named=0
      if(broken) fields[1]=joined
      for(i=1;i<=count;i++) {
        if(key=label(fields[i])) {
          named++;remember(key,fields[i])
        } else if(i==1) last_value=last_value " " fields[i]
        else if(trim(fields[i])!="") last_key=last_value=""
        if(last_key=="destination" && nonmechanical(route(last_value))) have["destination"]="plain"
      }
      if(named>1) row=1
      if(NR==opening) {
        whole[records]=settled=enough() && have["destination"]=="plain"
        # No line below a finished record adds a citation to it.
        cites[records]=!settled || ("cited as countermeasure" in have)
        counting=1;home[records]=block;count_names(raw,1)
      }
      finished=previous!~/;$/ && complete(last_key,last_value)
    } else {
      outside=outside " " line
      if(sub(/^([-*+][ \t]+)?destination[ \t]*:/,"",line) && external(route(line))) fragment=1
    }
  }
  # Is this repeated field a second answer to the decision or about the
  # checker? The first word behind the label tells it, whatever follows.
  # A label with nothing behind it cannot be read as the same answer.
  function answers(key, text) {
    if(key=="encoding written" || key=="installed current") return 1
    if(key~/^(decision|mechanically active|enforcement state|cited as countermeasure)$/ && text~/^[^:]*:[ \t]*$/) return 1
    if(key=="decision") return answer(text)~/^(lift|no-lift)$/
    # The short label can start a note such as "Active: phase 2".
    if(tolower(trim(text))~/^active[ \t]*:/) return answer(text)~/^(yes|no|unverified|n\/a)$/
    sub(/^[^:]*:/,"",text)
    return key~/^(mechanically active|enforcement state|cited as countermeasure)$/ && trim(text)!=""
  }
  # Compare with the assembled value, including a word on the next line.
  function differs(key, text, fields, count, i) {
    count=split(record[records],fields,/;/)
    for(i=1;i<=count;i++)
      if(label(fields[i])==key) return answer(fields[i])!=answer(text)
    return 0
  }
  # Preserve the first target exactly as judge passes it to file lookup.
  function place(text, fields, count, i) {
    count=split(text,fields,/;/)
    for(i=1;i<=count;i++) if(label(fields[i])=="target") {
      text=fields[i];sub(/^[^:]*:/,"",text)
      return trim(text)
    }
    return ""
  }
  # A repeated label may quote the selected path. No unmatched punctuation
  # or trailing period is formatting, and the selected filename stays literal.
  function same_target(copy, path, mark, n) {
    if(copy==path) return 1
    n=(length(copy)-length(path))/2
    if(n<1 || n!=int(n)) return 0
    mark=substr(copy,1,n)
    return mark~/^([*\140"\047]|\*\*)$/ && copy==(mark path mark)
  }
  # The first word of an answer without its marks. The same word again is
  # no second answer.
  function answer(text) {
    text=tolower(text);sub(/^[^:]*:[*_\140"\047( \t]*/,"",text)
    sub(/^no[ \t]+lift([^a-z0-9_-]|$)/,"no-lift ",text)
    match(text,/^[a-z_\/-]*/);text=substr(text,1,RLENGTH)
    sub(/[_-]+$/,"",text);return text
  }
  function opens(s) {
    records++;paragraph=active=1;previous="";split("",have);cited=s~/^>/
    opening=NR;row=finished=settled=flow=0;last_key=last_value=""
  }
  END {
    finish_reason()
    if(invalid_space) reject("unsupported horizontal whitespace in Lesson-lift record")
    if(n>1) reject("found " n " Lesson-lift records — one qualifying lesson produces exactly ONE canonical record")
    # A checker or test that no readable record routes is never credited.
    late=claims(outside)
    if(late>(records>0)) fragment=1
    if(!records) {
      if(late>1 && portable!="yes") unrouted("")
      if(tolower(scan)~/qualifying trigger:|recurrence|governing[ -]rule|repeated (manual )?workaround|high consequence|cross-project reuse|owner request/)
        reject("qualifying lesson closed without a Lesson-lift routing record")
      profile(0)
      exit
    }
    for(r=1;r<=records;r++) judge(record[r],r)
    hint=""
    # Text beside the records may repeat a proven target, but not add one.
    if(late>1 && portable!="yes" && (!proofs || stray(outside))) unrouted("- ")
  }
  function judge(text, number, i, key, segment, count, fields, seen, value, decision, reason, destination, mechanical, state, active_claim, citation, written, installed, bad, exercise, result, command, again, part_active, part_cited, part_checker, part_unenforced) {
    split("",seen);split("",value)
    hint=crowded[number] ? ". Write the lesson on one line or one field on each line, and put a blank line before text that is no part of it" : ""
    bad="checker destination claims ACTIVE without a recorded red exercise (violating check must exit nonzero)"
    count=split(text,fields,/;/)
    for(i=1;i<=count;i++) {
      # Check each part before discarding unnamed text or extra targets.
      # A name and a credit in different descriptions are not one claim.
      segment=tolower(fields[i])
      if(segment~/destination: *(checker|deterministic test)([^a-z]|$)/) {
        part_checker=1
        if(segment~/(^|[^a-z])active: *yes([^a-z]|$)/) part_active=1
        if(segment~/cited as countermeasure: *yes([^a-z]|$)/) {
          part_cited=1
          if(segment~/(enforcement state: *adopted_unenforced|mechanically active: *no)([^a-z]|$)/)
            part_unenforced=1
        }
      }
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
        # Beside a destination that is no checker or test it is plain text.
        if(key=="target") {again=1;continue}
        if(key=="reason" || key=="decision") reject("missing or ambiguous lift/no-lift decision with an empty reason or competing reasons")
        reject("competing Lesson-lift field: " key)
      }
      sub(/^[^=:]*[=:]/,"",fields[i])
      value[key]=trim(fields[i])
    }
    if(index(value["red exercise"],"\000"))reject(bad)
    decision=tolower(value["decision"])
    if(repeated(number,decision)) print "DUPLICATE"
    reason=tolower(value["reason"])
    if(decision=="no-lift" && repeated_reason[number])
      reject("missing or ambiguous lift/no-lift decision with an empty reason or competing reasons")
    if(decision!~/^(lift|no-lift)$/)
      reject("missing or ambiguous lift/no-lift decision with an empty reason or competing reasons")
    # Behind "no-lift", up to a full stop, the 0.4.0 release refused the
    # excuse whatever stands around it. That still holds between the blank
    # lines above and below the record.
    if(decision=="no-lift" && around[home[number]]~/no[- ]lift[^.]*[^a-z0-9_](easy|cheap|trivial) to redo by hand/)
      reject("no-lift reason is insufficient — record a substantive reason")
    gsub(/\001/,"\001\003",reason);gsub(/\000/,"\001\002",reason)
    print "REASON " decision " " reason
    destination=route(value["destination"])
    if(!seen["destination"] && decision=="no-lift") destination="no lift"
    mechanical=external(destination)
    # Only the first target is looked up. So another one competes, on the
    # same line or on a line of its own.
    if(mechanical && (again || other_target[number]))
      reject("competing Lesson-lift field: target")
    if((decision=="no-lift")!=(destination=="no lift"))
      reject("inconsistent lesson decision and destination")
    if(mechanical && seen["target"] && (value["target"]~/^([\/\\]|[a-zA-Z]:)/ ||
       value["target"]~/(^|[\/\\])\.\.([\/\\]|$)/))
      reject("lesson target must be repository-relative without parent traversal")
    if(!mechanical) {
      if(!nonmechanical(destination))
        reject("missing or unknown lesson destination")
      # A note or a repeated destination cannot change this record, but
      # a checker named there still needs proof if another line credits it.
      if(part_active || part_unenforced || (checker_named[number] && credited[number]) ||
         (part_checker && (tolower(value["enforcement state"])=="adopted_unenforced" ||
                           tolower(value["mechanically active"])=="no") &&
          tolower(value["cited as countermeasure"])=="yes")) {
        fragment=1
        if(portable!="yes") unrouted("- ")
      }
      # A target is free text here, such as the document that changed.
      if(seen["red exercise"] || tolower(value["mechanically active"])=="yes" || tolower(value["enforcement state"])=="active")
        reject("inconsistent lesson decision and destination")
      if(cites[number] && tolower(value["cited as countermeasure"])~/^[*_\140"\047> \t]*yes/) print "CITED"
      profile(0)
      return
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
      # The text beside the record must not cite it either.
      if(citation!="no" || part_active || part_cited || credited[number] || outside~/cited as countermeasure[*_` \t]*:[*_` \t]*yes([^a-z]|$)/) reject("ADOPTED_UNENFORCED requires explicit uncited disposition")
      profile(1)
      return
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
      if(sub(/[ \t]+--expected-exit=[0-9]+$/,"",command) && result!~/^[ \t]+exit=/) reject(bad)
      if(!invocation(tolower(command))) reject(bad)
      if(index(value["target"],"\000")) reject("lesson target contains a zero byte")
      profile(1)
      proofs++;proven[tolower(value["target"])]=1
      print "TARGET " value["target"]
    }
  }
' < "$views/content")" || fail "record scan failed"
rows="$policy"; policy=""; targets=""; duplicate=no; own_credit=0
while IFS= read -r row; do
  case "$row" in
    "REASON "*) reason=${row#REASON }
      lesson_text "${reason#* }" "${reason%% *}" ||
        fail "missing or ambiguous lift/no-lift decision with an empty reason or competing reasons" ;;
    DUPLICATE) duplicate=yes ;;
    CITED) own_credit=$((own_credit + 1)) ;;
    "TARGET "*) targets+="${row#TARGET }"$'\n' ;;
    ?*) policy="$row" ;;
  esac
done <<<"$rows"
case "$policy" in
  "ERROR unsupported horizontal whitespace in Lesson-lift record") fail "${policy#ERROR }" ;;
esac
LC_ALL=C awk -v horizontal="$horizontal" '{gsub(horizontal," "); print}' < "$views/content" > "$views/screened" || fail "record scan failed"
tr '\n' ' ' < "$views/screened" > "$views/flat" || fail "record scan failed"
prevention_claim() {
  local LC_ALL=C.UTF-8 text pattern
  # Use whole scalars for both endpoints and the distance between them.
  # Preserve the two non-ASCII case variants in the prevention vocabulary.
  # A zero or an enclosed Latin symbol is one non-word, non-period unit.
  text="$(LC_ALL=C awk '
    {
      gsub(/\305\277/,"s");gsub(/\304\261/,"i")
      gsub(/\000|\342\222[\266-\277]|\342\223[\200-\251]|\360\237\204[\260-\277]|\360\237\205[\200-\211\220-\251\260-\277]|\360\237\206[\200-\211]/,"!")
      print tolower($0)
    }
  ' < "$views/flat")" || fail "record scan failed"
  pattern='recurrence[ _-]?prevented|prevented recurrence|will not recur|cannot recur'
  # A required word edge inside a gap consumes one of its characters.
  # For a one-character gap, the same character supplies both edges.
  pattern+='|recurrence[^.]{0,59}[^[:alnum:]_.](prevented|averted)($|[^[:alnum:]_])'
  pattern+='|(^|[^[:alnum:]_])prevents[^[:alnum:]_.]([^.]{0,38}[^[:alnum:]_.])?recurrence'
  [[ $text =~ $pattern ]] || { [ "$?" -eq 1 ] || fail "record scan failed"; return 1; }
}

# 1. Forbidden closure claim: prevention is future evidence. Worded
# variants count too — "the recurrence has been prevented" and "prevents
# recurrence" are the same claim in disguise (Fable review of PR #29);
# intent forms ("meant/intended to prevent", "without preventing") are
# not claims and stay legal.
if prevention_claim; then
  fail "closure claims recurrence prevented — prevention is future evidence, not a closure-time claim"
fi

# One canonical record: two Lesson-lift records in one closure are
# competing records, which the contract forbids (Fable review of PR #29).
# The qualifying scan ignores `No-lift:` disposition lines: the one-off
# disposition describing itself ("no recurrence expected") must not
# trigger the ceremony the disposition exists to avoid (Fable review of
# PR #29).
if [[ -f "$views/reasons" ]]; then
  while IFS= read -r line; do lesson_text "$line" line; done < "$views/reasons"
fi

# Last, the words of the whole text outside code blocks. What the claim
# test of the 0.4.0 release refused there is refused here too, except
# beside an active record that is proven above. Marks and line ends
# between the words make no difference. This test only adds refusals.
says() {
  LC_ALL=C grep -qiE "$1" <<<"$whole" || { [ "$?" -eq 1 ] || fail "record scan failed"; return 1; }
}
unproven() {
  [[ $portable == no ]] || { echo EXTERNAL; exit 3; }
  fail "$1"
}
last_test() {
  local whole cited colon credits=0 mark='[*_`"'\''>[:blank:]]'
  colon="$mark*:$mark*"
  cited="cited$mark+as$mark+countermeasure${colon}yes"
  # A long s and a dotless i count as s and i here too, in every locale.
  whole="$(tr -d '\000' < "$views/flat" | LC_ALL=C sed $'s/\305\277/s/g;s/\304\261/i/g')" || fail "record scan failed"
  says "destination$colon(checker|deterministic(-|$mark)+test)" || return 0
  if says "$cited"; then
    if says "enforcement$mark+state${colon}ADOPTED_UNENFORCED|mechanically$mark+active${colon}no"; then
      unproven "ADOPTED_UNENFORCED remediation cited as a countermeasure"
    fi
    credits="$(LC_ALL=C grep -oiE "$cited" <<<"$whole" | wc -l)" || fail "record scan failed"
  fi
  # An active record that is proven above may be credited. A record with
  # another destination may cite itself, but no checker in the text.
  [[ -z ${targets//$'\n'/} ]] || return 0
  if (( credits > own_credit )) || says "active${colon}yes"; then
    unproven "a checker or test is claimed without a readable record. Write one line: - Lesson-lift: lesson observed = <lesson>; decision: lift; reason = <reason>; destination: checker; target: <file>; authority: <owner>; encoding written: yes; mechanically active: yes; installed current: n/a; enforcement state: ACTIVE; red exercise: <command> exit=1"
  fi
}

# All existing refusal reasons take precedence. Portable callers may
# decline an external dependency without reading it.
require_unique_fields() {
  [[ $duplicate == no ]] || fail "a field of the Lesson-lift record is named twice in its paragraph. Write the record on one line or with one field on each line, and leave a blank line before other text"
}
case "$policy" in
  FRAGMENT|EXTERNAL)
    require_unique_fields
    if [[ $policy == FRAGMENT ]]; then echo EXTERNAL; fi
    exit 3 ;;
  "ERROR "*) fail "${policy#ERROR }" ;;
esac
while IFS= read -r target; do
  [[ -n $target ]] || continue
  if [ ! -f "$repo_root/$target" ] || [ ! -s "$repo_root/$target" ]; then
    if [[ $target == *'\x'* ]]; then target="${target//\\/\\\\}"; fi
    fail "claimed-vs-active mismatch: destination is a checker/test claimed active, but target '$target' is missing/empty"
  fi
done <<<"$targets"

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

  quirk_rows="$(LC_ALL=C awk 'NR==1 {sub(/^\357\273\277/,"")} {print}' < "$state_file" |
    live_record /dev/stdin | LC_ALL=C awk '
    BEGIN {titles["andon log"]="Andon log"}
    /##/ {
      h=$0;gsub(/^[ \t]+|[ \t]+$/,"",h)
      if (h~/^##[ \t]/) {
        name=h;sub(/^##[ \t]+/,"",name)
        if (tolower(name) in titles) {print $0;next}
      }
      gsub(/([ \t\037]|\302\240|\341\232\200|\342\200[\200-\212\257]|\342\201\237|\343\200\200)+/," ",h);gsub(/^ | $/,"",h)
      if (sub(/^## /,"",h)) {
        gsub(/\304[\260\261]/,"i",h);gsub(/\305\277/,"s",h);gsub(/\342\204\252/,"k",h)
        if (tolower(h) in titles) {
          print "STATE.md unsupported section heading: " titles[tolower(h)] > "/dev/stderr"
          exit 1
        }
      }
    }
    {print}
    ' | LC_ALL=C awk -F"|" '
    bad_header {next}
    # An escaped pipe is text of its cell. No line holds a file separator.
    {gsub(/\\[|]/,"\034"); line=$0; sub(/^[ \t]+/,"",line)}
    line~/^##[ \t]/ {in_andon=tolower(line)~/^##[ \t]+andon log[ \t]*$/;modern=0;next}
    in_andon && /^\|/ {
      gsub(/[ \t]*\|[ \t]*/, "|", line)
      if ($2=="#") {
        modern=tolower(line)=="|#|occ|phase|class|abnormality|countermeasure|rerun evidence|outcome|"
        if (!modern && tolower(line)!~/^\|#\|(occ\|phase\|class\|abnormality|phase\|class\|abnormality\|countermeasure\|rerun evidence\|outcome)\|$/) {bad_header=1;next}
        next
      }
      if (!modern || line !~ /^\|[0-9]+\|/) next
      if (NF!=10 || $NF!="") exit 1
      # Preserve occurrence equality and non-word signature boundaries in shell.
      gsub(/\001/,"\001\003",line);gsub(/\000/,"\001\002",line);gsub(/\034/,"\001\004",line)
      print line
    }
    END {if (bad_header) print "unsupported Andon table header"}
  ')" || fail "cannot read STATE occurrence rows"

  [[ "$quirk_rows" != *"unsupported Andon table header" ]] || fail "unsupported Andon table header"
  has_quirk_label() {
    local LC_ALL=C gap=$'([ \t]|'"$horizontal"')*'
    [[ ${1,,} =~ blocker:${gap}environment-quirk${gap}\( ]]
  }
  while IFS='|' read -r _ row_num occ phase class abnormality countermeasure rerun outcome _rest; do
    has_discriminator=0
    if has_quirk_label "$abnormality"; then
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
      if ! lesson_text "${value%%;*}" memo; then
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

require_unique_fields
last_test
printf 'check-lesson-lift: ok\n'
