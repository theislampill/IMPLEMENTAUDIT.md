#!/usr/bin/env bash
set -euo pipefail

# Lesson-lift routing record (#13): the PROTOCOL contract text and the
# scorer's five acceptance fixtures + negative control.

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

proto="skills/implementaudit/templates/PROTOCOL.md"
scorer="skills/implementaudit/scripts/check-lesson-lift.sh"
fx="fixtures/lesson-lift"
fail() { printf 'lesson-lift-contract: %s\n' "$*" >&2; exit 1; }

flat="$(tr '\n' ' ' < "$proto")"
printf '%s' "$flat" | grep -qi 'Lesson-lift routing record' \
  || fail "PROTOCOL missing the Lesson-lift routing record subsection"
printf '%s' "$flat" | grep -qi 'produces exactly ONE canonical lift record' \
  || fail "unification (one canonical record) missing"
printf '%s' "$flat" | grep -qi 'closure must never claim .*recurrence' \
  || fail "closure-must-not-claim-prevention rule missing"
printf '%s' "$flat" | grep -qi 'cheap to redo by hand.*insufficient' \
  || fail "insufficient-reason rule missing"
printf '%s' "$flat" | grep -qi \
  'mechanical destination is unavailable.*observed-pass activation.*executed-check evidence' \
  || fail "mechanical destination evidence gate missing"
printf '%s' "$flat" | grep -qi \
  'never pair a mechanical destination with.*unverified' \
  || fail "mechanical/unverified prohibition missing"
grep -Fq 'check-lesson-lift.sh <c> --repo-root <r> --state-file <selected-STATE>' "$proto" \
  || fail "final route omits authoritative STATE occurrence input"

pass_case() {
  bash "$scorer" "$fx/$1" --repo-root "$repo_root" >/dev/null 2>&1 \
    || fail "$1 expected PASS"
}
fail_case() {
  if bash "$scorer" "$fx/$1" --repo-root "$repo_root" >/dev/null 2>&1; then
    fail "$1 expected FAIL"
  fi
}

fail_case qualifying-no-record-FAIL.md
fail_case checker-active-mismatch-FAIL.md
fail_case easy-redo-noreason-FAIL.md
fail_case prevented-claim-FAIL.md
fail_case remediation-unenforced-FAIL.md
fail_case checker-active-no-red-FAIL.md
pass_case reasoned-nolift-PASS.md
pass_case oneoff-typo-PASS.md
pass_case checker-active-ok-PASS.md
pass_case adopted-unenforced-not-cited-PASS.md

# --- Fable review of PR #29: adversarial regressions -----------------------
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
adv_fail() {  # label, record-content
  printf '%s\n' "$2" > "$tmp/adv.md"
  if bash "$scorer" "$tmp/adv.md" --repo-root "$repo_root" >/dev/null 2>&1; then
    fail "$1 expected FAIL"
  fi
}
adv_pass() {
  printf '%s\n' "$2" > "$tmp/adv.md"
  bash "$scorer" "$tmp/adv.md" --repo-root "$repo_root" >/dev/null 2>&1 \
    || fail "$1 expected PASS"
}

lift_rec='IMPLEMENTAUDIT_PHASE_VERIFY
Hansei: governing-rule evidence (qualifying trigger).
Lesson-lift: lesson observed = x; decision: lift; reason = y; destination: checker or deterministic test; target: tests/andon-class-contract.test.sh; authority: repo; encoding written: yes; mechanically active: yes; installed current: n/a; recurrence class: regression.
AUDIT_COMPLETE'

# Hidden wordings of the forbidden prevention claim still fail.
adv_fail "hidden prevented-variant (worded)" \
  "$lift_rec
The recurrence has been prevented by this encoding."
adv_fail "hidden prevented-variant (prevents recurrence)" \
  "$lift_rec
This encoding prevents recurrence of the class."

adv_fail "qualifying prefix cannot stand for a decision" 'Hansei: qualifying trigger: recurrence.
Lesson-lift: lesson observed = selection;
~~~example
decision: lift; reason = illustration;
~~~
decision: no-lift; reason = ; destination: no lift; authority: n/a.'
adv_pass "illustration inside live record" 'Hansei: qualifying trigger: recurrence.
Lesson-lift: decision: no-lift;
~~~example
reason = ;
~~~
reason = specific to a temporary fixture; destination: no lift; authority: n/a.'
adv_fail "competing decisions in one record" 'Lesson-lift: decision: lift; decision: no-lift; reason = local.'
adv_fail "missing decision" 'Lesson-lift: lesson observed = trigger; reason = specific to the input.'

# Require the deciding diagnostic. A failure elsewhere in the record
# cannot stand in for the selected reason, decision or target.
lesson_refusal() {
  local cause="$1" example="$2" out rc=0
  printf '%s\n' "$example" > "$tmp/lesson-case.md"
  out=$(bash "$scorer" "$tmp/lesson-case.md" --repo-root "$repo_root" 2>&1) || rc=$?
  [[ $rc == 1 && $out == *"$cause"* ]] || fail "expected $cause, got $rc $out"
}
lesson_refusal 'insufficient' 'Lesson-lift: reason = easy to redo by hand; decision: no-lift; destination: no lift.'
adv_pass 'decision after reason' 'Lesson-lift: reason = isolated local input; decision: no-lift; destination: no lift.'
live="$(cat "$fx/checker-active-ok-PASS.md")"
# A second answer is still a field even after a complete first answer.
prefix='Lesson-lift: lesson observed = incomplete checker; decision: lift; reason = still in progress; destination: checker; authority: repo; encoding written: yes; mechanically active: no; enforcement state: ADOPTED_UNENFORCED; cited as countermeasure:'
adv_pass 'explicitly uncited' "$prefix no"
adv_pass 'ordinary prose after citation' "$prefix no
Discussion: the remaining work belongs to the repository owner."
for end in '' ';'; do
  for pair in 'no yes' 'yes no'; do
    read -r first second <<<"$pair"
    lesson_refusal 'competing Lesson-lift field: cited as countermeasure' "$prefix $first$end
cited as countermeasure: $second"
  done
done

# Keep each repeated-name input and its single-name control. Earlier
# content errors keep their own diagnostics, even for a repeated name.
duplicate_message='named twice in its paragraph. Write the record on one line or with one field on each line, and leave a blank line before other text'
portable_duplicate() {
  local rc=0 out
  out=$(bash "$scorer" "$tmp/lesson-case.md" --repo-root "$repo_root" --portable 2>&1) || rc=$?
  [[ $rc == 1 && $out == *"$duplicate_message"* ]] || fail "portable duplicate: $rc $out"
}
duplicate_case() {
  lesson_refusal "$duplicate_message" "$2"
  portable_duplicate
  adv_pass "$1 (one occurrence)" "$3"
}

# Repeated document targets are text. They cannot hide an answer
# that changes the routing decision or takes credit for an absent check.
documents='Lesson-lift:
lesson observed: the setup differs per machine
decision: lift
reason: the guide did not name the version
destination: project docs
target: docs/setup.md'
adv_pass "two reference documents" "$documents
target: docs/upgrade.md"
for targets in "$documents" "$documents
target: docs/upgrade.md"; do
  lesson_refusal "ambiguous lift/no-lift decision" "$targets
decision: no-lift"
done
adv_pass "unrelated following sentence" "$prefix no
The work goes on."
lesson_refusal 'competing Lesson-lift field: cited as countermeasure' "$prefix no
The work goes on.
cited as countermeasure: yes"
ready='Lesson-lift: lesson observed = parser error; decision: lift; reason = avoid recurrence; destination: checker; target: tests/andon-class-contract.test.sh; authority: repo; encoding written: yes; mechanically active: yes; installed current: n/a; enforcement state: ACTIVE; red exercise: bash tests/andon-class-contract.test.sh exit=1; recurrence class: regression.'
adv_pass "following reason in prose" "$ready
- Reason: dates were parsed in local time"
duplicate_case "different kind of decision" "$ready
Decision: ship after review" "$ready"
lesson_refusal 'ambiguous lift/no-lift decision' "$ready
decision: no-lift"
for answer in 'mechanically active: no' 'enforcement state: ADOPTED_UNENFORCED'; do
  lesson_refusal 'competing Lesson-lift field:' "$ready
$answer"
done

# A checker claim outside a valid documentation record must still reach
# the portable and direct readers, including when its fields span lines.
adv_pass "documentation without checker credit" "$documents
cited as countermeasure: yes"
for detail in 'cited as countermeasure: yes' $'mechanically active: no\nenforcement state: ADOPTED_UNENFORCED\ncited as countermeasure: yes'; do
  lesson_refusal 'a checker or test is claimed without a readable record' "$documents
destination: checker
$detail"
  portable_duplicate
done
for text in 'decision: no-lift; reason = one-off typo' 'decision: no-lift (one-off)' $'The work goes on.\ndecision: no-lift'; do
  lesson_refusal 'ambiguous lift/no-lift decision' "$documents
$text"
done
duplicate_case "statement below the record" "$documents
The work goes on.
Decision: ship after review" "$documents"
wrapped_checker="Lesson-lift: lesson observed = incomplete checker; decision: lift; reason = in progress; destination: checker;
target: tests/dates.sh; authority: repo; encoding written: yes; mechanically active: no; enforcement state: ADOPTED_UNENFORCED; cited as countermeasure: no;"
adv_pass "target repeated as text" "$wrapped_checker
target: tests/dates.sh"
lesson_refusal 'competing Lesson-lift field: mechanically active' "$wrapped_checker
target: tests/dates.sh; mechanically active: yes; enforcement state: ACTIVE"
for answer in 'mechanically active: yes' 'enforcement state: ACTIVE'; do
  lesson_refusal 'competing Lesson-lift field:' "$prefix no
The work goes on.
$answer"
done

# Repeating the destination cannot truncate a checker or create one.
twice='Lesson-lift:
lesson observed: parser error
decision: lift
reason: dates were parsed in local time
destination: checker
destination: checker
target: tests/dates.sh
authority: repo
encoding written: yes
mechanically active: no
enforcement state: ADOPTED_UNENFORCED
cited as countermeasure: no'
duplicate_case "repeated checker destination" "$twice" "${twice/$'destination: checker\n'/}"
lesson_refusal 'ADOPTED_UNENFORCED requires explicit uncited disposition' "${twice% no} yes"
duplicate_case "duplicate text without credit" "$documents
destination: checker" "$documents"
for field in 'enforcement state: ACTIVE' 'red exercise: bash tests/dates.sh exit=1'; do
  lesson_refusal 'inconsistent lesson decision and destination' "$documents
destination: checker
$field"
done
duplicate_case "ordinary verb" "$documents
Decision: lift the upload limit to 20 MB after review" "$documents"
duplicate_case "activity note" "$prefix no
The work goes on.
Active: phase 2, closing the report" "$prefix no"
for line in 'The work goes on.' 'No-lift: the heading typo was a one-off'; do
  lesson_refusal 'competing Lesson-lift field: mechanically active' "$prefix no
$line
mechanically active: yes"
done
active_answer="${ready%; recurrence class:*}; cited as countermeasure: no"
adv_pass 'active checker answer' "$active_answer"
lesson_refusal 'competing Lesson-lift field: cited as countermeasure' "$active_answer
The work goes on.
cited as countermeasure: yes"

# A note or punctuation cannot turn a second answer into ordinary prose.
for note in '- one-off typo' 'because it was a one-off'; do
  lesson_refusal 'ambiguous lift/no-lift decision' "$documents
decision: no-lift $note"
done
for answer in 'mechanically active: not yet' 'enforcement state: not active' 'enforcement state: inactive'; do
  lesson_refusal 'competing Lesson-lift field:' "$ready
$answer"
done
lesson_refusal 'competing Lesson-lift field: cited as countermeasure' "$prefix no
cited as countermeasure: \"yes\""
duplicate_case "checker mentioned without taking credit" "$documents
destination: checker
mechanically active: no
cited as countermeasure: no" "$documents"
for detail in 'mechanically active: yes.' 'cited as countermeasure: yes (see the log)' 'cited as countermeasure: **yes**' $'mechanically active: no\nenforcement state: ADOPTED_UNENFORCED\ncited as countermeasure: yes.'; do
  lesson_refusal 'a checker or test is claimed without a readable record' "$documents
destination: checker
$detail"
  portable_duplicate
done

# Finished documentation rows take no fields from a following line.
guide='Lesson-lift: lesson observed = the setup differs per machine; decision: lift; reason = the guide did not name the version; destination: project docs; target: docs/setup.md; authority: repo; encoding written: yes; mechanically active: n/a; installed current: n/a'
for extra in '- Decision: lift (owner)' 'Active: no' 'decision: no-lift'; do
  adv_pass "annotation after a complete documentation row" "$guide
$extra"
done
lesson_refusal 'a checker or test is claimed without a readable record' "$guide
destination: checker
cited as countermeasure: yes"

# A deciding field can appear only once, even with the same answer.
duplicate_case 'repeat active status' "$ready
mechanically active: yes" "$ready"
duplicate_case 'repeat lift decision' "$ready
The work goes on.
Decision: lift" "$ready"
duplicate_case 'repeat uncited status' "$prefix no
cited as countermeasure: no" "$prefix no"
lesson_refusal 'ambiguous lift/no-lift decision' "$ready
The work goes on.
decision: no-lift"
duplicate_case 'host migration note' "$ready
Decision: lift-and-shift the old host after review" "$ready"
# The first word behind the label is the answer, whatever follows it.
adv_pass 'status of unrelated work in its own paragraph' "$ready

Active: no blockers remain"
lesson_refusal 'put a blank line before text that is no part of it' "$ready
Active: no blockers remain"
for note in ' - it runs on every push' ' — verified on CI' ' since May'; do
  lesson_refusal 'competing Lesson-lift field: mechanically active' "$prefix no
Active: yes$note"
done
lesson_refusal 'competing Lesson-lift field: mechanically active' "$ready
mechanically active:
no"
for row in "$prefix no" "$prefix no; recurrence class: date parsing"; do
  adv_pass 'status without credit' "$row
The checker is not active yet."
  for claim in 'The checker is now active: yes' 'We list it in the report as cited as countermeasure: yes'; do
    lesson_refusal 'ADOPTED_UNENFORCED requires explicit uncited disposition' "$row
$claim"
  done
done
duplicate_case 'same answer in italics' "$prefix no
cited as countermeasure: _no_" "$prefix no"
local_lesson='Lesson-lift:
lesson observed: the guide had a typo
decision: no-lift
reason: a one-off typo
destination: no lift'
adv_pass 'local lesson' "$local_lesson"
for answer in '**lift** - other guides have it too' '`lift` - other guides have it too' '"lift", says the owner' '(lift)'; do
  lesson_refusal 'ambiguous lift/no-lift decision' "$local_lesson
decision: $answer"
done
mixed='Lesson-lift: lesson observed = the setup differs per machine; decision: lift
reason: the guide did not name the version
destination: project docs'
adv_pass 'row continued with one field on each line' "$mixed"
lesson_refusal 'ambiguous lift/no-lift decision' "$mixed
decision: no-lift"

# A line that begins with another label adds nothing to the record.
unproven="${ready/ red exercise: bash tests\/andon-class-contract.test.sh exit=1;/}"
adv_pass 'exercise in a field of its own' "$unproven
red exercise: bash tests/andon-class-contract.test.sh exit=1"
for label in 'Discussion: it has not failed yet;' 'Test log: it ran;' '- Note: it ran;' '> Note: it ran;'; do
  lesson_refusal 'without a recorded red exercise' "$unproven
$label red exercise: bash tests/andon-class-contract.test.sh exit=1"
done
lesson_refusal 'ambiguous lift/no-lift decision' "${ready/ decision: lift;/}
Note: the owner agreed; decision: lift"
summary="${prefix%; cited as countermeasure:}; recurrence class: date parsing"
adv_pass 'citation answered below the row' "$summary
cited as countermeasure: no"
lesson_refusal 'ADOPTED_UNENFORCED requires explicit uncited disposition' "$summary
Summary: cited as countermeasure: yes
cited as countermeasure: no"
lesson_refusal 'a checker or test is claimed without a readable record' "$guide
destination: checker
Active: yes"
lesson_refusal 'competing Lesson-lift field: mechanically active' "$ready
Active: no"
lesson_refusal 'ambiguous lift/no-lift decision' 'Lesson-lift:
lesson observed: the guide had a typo
decision: no-lift
decision: lift because other guides have it too
reason: a one-off typo
destination: no lift'

# A wrapped field name or reason continues the same record.
wrapped_status="${prefix/enforcement state/enforcement$'\n'state}"
split_answer="${prefix/mechanically active: no/mechanically active:$'\n'no} no"
duplicate_case 'same answer as the wrapped field' "$split_answer
mechanically active: no" "$split_answer"
lesson_refusal 'competing Lesson-lift field: mechanically active' "$split_answer
mechanically active: yes"
adv_pass 'wrapped enforcement state' "$wrapped_status no"
lesson_refusal 'ADOPTED_UNENFORCED requires explicit uncited disposition' "$wrapped_status yes"
for wrapped_row in "${ready/enforcement state/enforcement$'\n'state}" \
    "${ready/red exercise/red$'\n'exercise}" \
    "${ready/avoid recurrence/avoid recurrence.$'\n'It runs on every push}" \
    "${ready/parser error/the parser read dates in local time.$'\n'It failed only near midnight}"; do
  adv_pass 'wrapped active checker row' "$wrapped_row"
  lesson_refusal 'without a recorded red exercise' "${wrapped_row/exit=1/exit=0}"
done

for row in "$guide" "$documents" "$documents
The work goes on."; do
  for name in 'checker (tests/dates.sh)' '**checker**' 'checker, see tests/dates.sh'; do
    lesson_refusal 'a checker or test is claimed without a readable record' "$row
destination: $name
cited as countermeasure: \"yes\""
    portable_duplicate
  done
done

# Later answers in this paragraph must reach the same decision as
# the fields above, even after an unrelated label or a sentence.
for note in 'audit_job handles validation.' 'audit_note: still in progress' 'implementaudit_job is pending.' 'Note: not wired yet'; do
  lesson_refusal 'competing Lesson-lift field: mechanically active' "$prefix no
$note
mechanically active: yes"
  duplicate_case 'same answer after a note' "$prefix no
$note
mechanically active: no" "$prefix no"
  lesson_refusal 'competing Lesson-lift field: mechanically active' "$ready
$note
mechanically active: no"
  lesson_refusal 'inconsistent lesson decision and destination' "$documents
destination: checker
$note
enforcement state: ACTIVE"
done
adv_pass 'separate status paragraph' "$ready

mechanically active: no"
duplicate_case 'uncredited checker with a note' "$documents
destination: checker
Note: not wired yet" "$documents"
adv_pass 'field after a separate label' "$unproven
Note: first observed locally
red exercise: bash tests/andon-class-contract.test.sh exit=1"

reason_row='Lesson-lift:
lesson observed: the guide had a typo
decision: no-lift
reason = a one-off typo
destination: no lift'
adv_pass 'one substantive decision reason' "$reason_row"
lesson_refusal 'competing reasons' "$reason_row
reason: cheap to redo by hand"
for line in 'installed current: no' 'installed/deployed copy current: no' 'encoding written: no'; do
  lesson_refusal 'competing Lesson-lift field:' "$ready
$line"
done
duplicate_case 'same installation status' "$ready
installed current: n/a" "$ready"

# A new field after a repeated one must not swallow the next line.
continued='Lesson-lift:
lesson observed: the setup differs per machine;
decision: lift;
reason: the guide did not name the version;
destination: project docs;
target: docs/setup.md;
destination: checker; authority: repo'
duplicate_case 'no checker credit after authority' "$continued
mechanically active: no" "$documents"
lesson_refusal 'a checker or test is claimed without a readable record' "$continued
mechanically active: yes"
lesson_refusal 'inconsistent lesson decision and destination' "$continued
enforcement state: ACTIVE"

# Citing a checker beside a documentation record still needs proof.
for record in "$documents
Note: destination: checker" "$documents
Note: the new check has destination: checker; enforcement state: ADOPTED_UNENFORCED" 'Lesson-lift: lesson observed = the setup differs per machine; decision: lift
decision: lift; reason = the guide did not name the version; destination: project docs
destination: checker
enforcement state: ADOPTED_UNENFORCED'; do
  duplicate_case 'mention without credit' "$record
cited as countermeasure: no" "$documents"
  lesson_refusal 'a checker or test is claimed without a readable record' "$record
cited as countermeasure: yes"
  portable_duplicate
done

# An ATX heading starts a new paragraph even without a blank line.
for heading in '## Phase 2 commands' '## 2. Commands' '## Open work'; do
  lesson_refusal 'without a recorded red exercise' "$unproven
$heading
red exercise: bash tests/dates.sh exit=1"
  duplicate_case 'status in a different section' "$ready
$heading
Active: no blockers remain" "$ready

$heading
Active: no blockers remain"
done
lesson_refusal 'competing Lesson-lift field: mechanically active' "$ready
#followup is still part of this paragraph
mechanically active: no"
duplicate_case 'numbered boundary' "$ready
#42 tracks the follow-up
mechanically active: no" "$ready

#42 tracks the follow-up
mechanically active: no"

# Keep a documentation citation separate from another paragraph. A
# sentence crediting a checker in the same paragraph still counts.
for docs in "$documents
cited as countermeasure: yes" "$guide; cited as countermeasure: yes"; do
  for separate in "$docs

The next lesson has destination: checker." "Note: destination: checker

$docs" "$docs
## Open work
- Phase 3 may add a lesson with destination: checker for the version pin."; do
    if [[ $separate == *"## Open work"* ]]; then
      duplicate_case 'heading without a blank line' "$separate" "$docs

## Open work
- Phase 3 may add a lesson with destination: checker for the version pin."
      continue
    fi
    adv_pass 'independent documentation citation' "$separate"
    bash "$scorer" "$tmp/adv.md" --repo-root "$repo_root" --portable >/dev/null ||
      fail 'independent documentation citation on the portable route'
  done
done
for record in "$continued" "${continued/authority: repo/recurrence class: wiring}" "$documents
destination: checker
authority: repo"; do
  duplicate_case 'uncited checker in a sentence' "$record
The new check is cited as countermeasure: no" "$documents"
  lesson_refusal 'a checker or test is claimed without a readable record' "$record
The new check is cited as countermeasure: yes"
  portable_duplicate
done

# A field mentioned in the reason is part of its value, not a claim.
mentioned='Lesson-lift:
lesson observed: new contributors left the field empty
decision: lift
reason: the guide did not say when to write destination: checker
destination: project docs
target: docs/setup.md
cited as countermeasure: yes'
adv_pass 'field name in an ordinary reason' "$mentioned"
opening='Lesson-lift: lesson observed = the setup differs per machine; decision: lift; destination: project docs; cited as countermeasure: yes
reason: the guide did not name the version'
duplicate_case 'second reason naming a checker' "$opening
- Reason: the new check has destination: checker and is not wired yet" "$opening
- Reason: the new check is not wired yet"
split_claim="$documents
encoding written: yes
mechanically active: no
enforcement state: ADOPTED_UNENFORCED
cited as countermeasure: yes"
duplicate_case 'checker named across a line break' "$split_claim
- Reason: the new check has destination:
checker and is not wired yet" "$split_claim
- Reason: the new check is not wired yet"
duplicate_case 'target names another destination' "${opening/; cited/; target: docs\/setup.md; cited}
target: tests/dates.sh (destination: checker)" "${opening/; cited/; target: docs\/setup.md; cited}
target: docs/upgrade.md"

# Document targets are descriptive, even on one line and in either order.
two_docs='Lesson-lift: lesson observed = the setup differs per machine; decision: lift; reason = the guide did not name the version; destination: project docs; target: docs/setup.md; target: docs/upgrade.md'
adv_pass 'two document targets on one line' "$two_docs"
for extra in 'tests/dates.sh (destination: checker, mechanically active: yes)' \
             'tests/dates.sh (destination: checker); encoding written: yes; mechanically active: no; enforcement state: ADOPTED_UNENFORCED; cited as countermeasure: yes'; do
  lesson_refusal 'a checker or test is claimed without a readable record' "${two_docs%docs/upgrade.md}$extra"
  rc=0
  out=$(bash "$scorer" "$tmp/lesson-case.md" --repo-root "$repo_root" --portable 2>&1) || rc=$?
  [[ $rc == 3 && $out == *EXTERNAL* ]] || fail "portable inline claim: $rc $out"
done
adv_pass 'inline second target without credit' "${two_docs%docs/upgrade.md}tests/dates.sh (destination: checker, mechanically active: no)"
adv_pass 'citation is separate from a name in a target' "${two_docs%docs/upgrade.md}tests/dates.sh (destination: checker); cited as countermeasure: yes"
adv_pass 'documentation citation on its own line' "$documents; target: tests/dates.sh (destination: checker)
cited as countermeasure: yes"
adv_pass 'inline pair below the label' "$documents; target: docs/other.md
cited as countermeasure: yes"
short="${two_docs%%; target:*}"
for line in '' $'## Notes\n'; do
  duplicate_case 'descriptive field after value collection' "$short
${line}target: docs/setup.md
target: tests/dates.sh (destination: checker)" "$short
${line}target: docs/setup.md
target: docs/other.md"
done
adv_pass 'two targets before the document destination' "${two_docs/ destination: project docs;/}; destination: project docs"
for route in checker 'deterministic test'; do
  single="${ready/destination: checker/destination: $route}"
  adv_pass "one target for a $route" "$single"
  lesson_refusal 'competing Lesson-lift field: target' "${single/; authority:/; target: tests\/lesson-lift-contract.test.sh; authority:}"
  # Another target on a line of its own competes too, since only the
  # first one is looked up. The same one again is text.
  for rows in "$single" "${single//; /$'\n'}"; do
    for mark in '' '- ' '> '; do
      lesson_refusal 'competing Lesson-lift field: target' "$rows
${mark}target: tests/not-present.sh"
    done
    adv_pass "same target again for a $route" "$rows
target: tests/andon-class-contract.test.sh"
    for suffix in "'" "."; do
      lesson_refusal 'competing Lesson-lift field: target' "$rows
target: tests/andon-class-contract.test.sh$suffix"
    done
    for quote in "'" '"' '*' '**' '`'; do
      adv_pass "paired target for a $route" "$rows
target: ${quote}tests/andon-class-contract.test.sh$quote"
    done
  done
done

for text in '- Reason: the new check has destination: checker and is not wired yet' \
            'target: tests/dates.sh (destination: checker)' \
            'lesson observed: the new check has destination: checker'; do
  duplicate_case 'second description without credit' "$documents
$text
cited as countermeasure: no" "$documents
cited as countermeasure: no"
  for body in "$documents
$text
cited as countermeasure: yes" "$documents
cited as countermeasure: yes
$text"; do
    lesson_refusal 'a checker or test is claimed without a readable record' "$body"
    portable_duplicate
  done
done
adv_pass 'two document references without a checker' "$documents
target: docs/next.md
cited as countermeasure: yes"
duplicate_case 'destination repeated after wrapped credit' "$documents
destination: checker
cited as countermeasure:
yes" "$documents
cited as countermeasure: yes"
duplicate_case 'opening line credit' 'Lesson-lift: lesson observed = the setup differs per machine; decision: lift; destination: project docs; cited as countermeasure: yes
reason: the guide did not name the version
destination: checker' "$mentioned"
duplicate_case 'wrapped second destination' "$documents
cited as countermeasure: yes
destination:
checker" "$documents
cited as countermeasure: yes"

# A repeated name anywhere in a note counts. Keep existing faults first.
for value in 'Active: yes' 'installed/deployed copy current: n/a' 'encoding written: yes' 'enforcement state: ACTIVE' 'red exercise: bash tests/andon-class-contract.test.sh exit=1' 'decision: lift' 'destination: checker'; do
  duplicate_case "field mentioned in a note" "$ready
Note: $value" "$ready"
done
duplicate_case 'uncited checker' "$prefix no
Summary: cited as countermeasure: no" "$prefix no"
duplicate_case 'reason in a note' "$local_lesson
Note: reason: a one-off typo" "$local_lesson"
adv_pass 'one-line exception' "$guide
Decision: no-lift"
duplicate_case 'destination in a note beside a finished line' "$guide
Note: destination: project docs" "$guide"
lesson_refusal 'claimed-vs-active mismatch' "${ready/target: tests\/andon-class-contract.test.sh/target: tests\/not-present.sh}
Active: yes"

# A name by itself is not a claim. Check credit inside the same part,
# including unlabelled text, without combining unrelated descriptions.
check_part() {
  local example="$1" message="$2" neutral
  neutral="${example/, mechanically active: yes)/)}"
  neutral="${neutral/, cited as countermeasure: yes)/)}"
  [[ $neutral != "$example" ]] || fail "missing credit in part control"
  lesson_refusal "$message" "$example"
  adv_pass 'checker name without credit' "$neutral"
}
check_part 'Lesson-lift: lesson observed = the setup differs per machine; decision: lift; reason = the guide did not name the version; destination: project docs; target: docs/setup.md (destination: checker, mechanically active: yes)' 'a checker or test is claimed without a readable record'
check_part 'Lesson-lift: lesson observed = the setup differs per machine; decision: lift; reason = the guide did not name the new check (destination: checker, mechanically active: yes); destination: project docs; target: docs/setup.md' 'a checker or test is claimed without a readable record'
check_part 'Lesson-lift: lesson observed = the setup differs per machine; decision: lift; reason = the guide did not name the version; destination: project docs; target: docs/setup.md; see the new check (destination: checker, mechanically active: yes)' 'a checker or test is claimed without a readable record'
check_part 'Lesson-lift: lesson observed = the setup differs per machine; decision: lift; reason = the guide did not name the old check (destination: checker, cited as countermeasure: yes); destination: checker; authority: repo; encoding written: yes; mechanically active: no; enforcement state: ADOPTED_UNENFORCED; cited as countermeasure: no' 'ADOPTED_UNENFORCED requires explicit uncited disposition'
lesson_refusal 'a checker or test is claimed without a readable record' "$documents (destination: checker, cited as countermeasure: yes)"
adv_pass 'active checker already has proof' "${ready/avoid recurrence/avoid recurrence (destination: checker, mechanically active: yes)}"
lesson_refusal 'a checker or test is claimed without a readable record' "$local_lesson; see (destination: deterministic test, active: yes)"
adv_pass 'test mentioned without credit' "$local_lesson; see (destination: deterministic test)"

# The count sees fields assembled after a wrap and after a repeated
# label. A later description cannot disguise a second deciding name.
flowing="${ready/avoid recurrence/dates were parsed in local
time}"
duplicate_case 'wrapped authority' "$flowing
authority: repo, wiring still open (mechanically active: no)" "$flowing
authority: repo, wiring still open"
wrapped_docs='Lesson-lift: lesson observed = the setup differs per machine; decision: lift; destination: project docs; encoding written: yes; mechanically active: no; enforcement state: ADOPTED_UNENFORCED; cited as countermeasure: yes; reason = the guide did not
name the version; target: docs/setup.md'
duplicate_case 'target after a wrapped reason' "$wrapped_docs
target: tests/dates.sh (destination: checker)" "$wrapped_docs
target: docs/upgrade.md"
duplicate_case 'authority after a repeated target' "$documents
target: docs/upgrade.md; authority: repo
authority: repo for tests/dates.sh (destination: checker)" "$documents
target: docs/upgrade.md; authority: repo
authority: repo for tests/dates.sh"

# The order of document targets does not change an unenforced citation.
for description in 'target: tests/dates.sh (destination: checker)' \
                   'target: tests/dates.sh (destination: checker); target: docs/setup.md' \
                   'see tests/dates.sh (destination: checker)'; do
  example="$short; $description; encoding written: yes; mechanically active: no; enforcement state: ADOPTED_UNENFORCED; cited as countermeasure: yes"
  lesson_refusal 'a checker or test is claimed without a readable record' "$example"
  adv_pass 'mention of an uncited checker' "${example%yes}no"
done
local_claim="$short; target: tests/dates.sh (destination: checker, enforcement state: ADOPTED_UNENFORCED, cited as countermeasure: yes)"
lesson_refusal 'a checker or test is claimed without a readable record' "$local_claim"
adv_pass 'inline checker explicitly uncited' "${local_claim%yes)}no)"

# The last step reads the words of the whole text outside code blocks,
# as the 0.4.0 release did. It does not ask where the words stand. Only
# an active checker with its proof can be credited. A record with
# another destination can cite only itself.
unproven='a checker or test is claimed without a readable record'
unenforced='ADOPTED_UNENFORCED remediation cited as a countermeasure'
whole_text() {  # label, message, text that refuses, twin without the claim
  local rc=0
  lesson_refusal "$2" "$3"
  bash "$scorer" "$tmp/lesson-case.md" --repo-root "$repo_root" --portable >/dev/null 2>&1 || rc=$?
  [[ $rc == 3 ]] || fail "$1, portable: $rc"
  adv_pass "$1, control" "$4"
}
twice="$wrapped_docs
target: docs/upgrade.md; authority: repo
authority: repo for tests/dates.sh"
whole_text 'claim behind a repeated label' "$unenforced" "$twice (destination: checker)" "$twice"
for name in '`checker`' '**checker**' deterministic-test; do
  example="$short; target: docs/setup.md; target: tests/dates.sh (destination: $name); encoding written: yes; mechanically active: no; enforcement state: ADOPTED_UNENFORCED; cited as countermeasure:"
  whole_text "destination: $name" "$unenforced" "$example yes" "$example no"
done
example='Lesson-lift: lesson observed = new contributors left the field empty; decision: lift; reason = the guide did not say when to write destination: checker; destination: project docs; target: docs/setup.md; mechanically active: no; cited as countermeasure:'
whole_text 'name in a reason' "$unproven" "$example yes" "$example no"
example='Lesson-lift: lesson observed = the new check has destination: checker; decision: lift; reason = it has been running since Monday; destination: project docs; target: docs/setup.md'
whole_text 'name and credit in two fields' "$unproven" "${example/running/mechanically active: yes}" "$example"
whole_text 'credit in bold type' "$unproven" "$short; target: docs/setup.md (**destination:** checker, **active:** yes)" "$short; target: docs/setup.md (**destination:** checker)"
whole_text 'credit in the next paragraph' "$unproven" "$prefix no

mechanically active: yes" "$prefix no

The wiring is planned."
example='> The new check has destination:
> checker and is mechanically active: yes.'
whole_text 'claim across a quoted line end' "$unproven" "$example

$two_docs" "${example/mechanically active: yes/not wired yet}

$two_docs"
# A dotless i and a long s count as i and s, whatever the locale is.
example="$two_docs

The new check has destination: checker and is act"$'\304\261ve'
for locale in C C.UTF-8; do
  LC_ALL=$locale whole_text "two letters outside ASCII, $locale" "$unproven" "$example"$': ye\305\277.' "$example."
done
example="$two_docs

The old page was interactive: yes, and a later lift may use destination: checker."
whole_text 'word that ends in active' "$unproven" "$example" "${example/interactive: yes/interactive}"
example="$two_docs; cited as countermeasure: yes

A later lift may use destination: checker."
whole_text 'second citation beside a cited document' "$unproven" "$example

The link check is cited as countermeasure: yes." "$example"
# A line below a finished record gives it no citation of its own.
example="${two_docs%; target*}; authority: repo
and the guide is now read by a check"
whole_text 'citation on a line below a finished record' "$unproven" "$example; cited as countermeasure: yes

A later lift may use destination: checker." "$example

A later lift may use destination: checker."
example="${ready%.}; cited as countermeasure: yes"
lesson_refusal "$unenforced" "${example/avoid recurrence/the check moved from enforcement state: ADOPTED_UNENFORCED to ACTIVE}"
adv_pass 'history of a proven checker in other words' "${example/avoid recurrence/the check was not enforced until this week}"

# A label ends the preceding reason. A reason line immediately under its
# own label is still part of it, including when the label is decorated.
adv_pass "separate discussion" $'- **No-lift:** one-off typo\nDiscussion: easy to redo by hand'
lesson_refusal 'no-lift reason is insufficient' $'- **No-lift:** one-off typo\nreason: easy to redo by hand'
lesson_refusal 'no-lift reason is insufficient' $'No-lift:\n> easy to redo by hand'
adv_pass 'quoted no-lift reason' $'No-lift:\n> one-off typo'
# Only a plain label, also behind a list mark, keeps its text out of the
# search for a trigger. Behind other forms 0.4.0 reads it too.
untraced='qualifying lesson closed without a Lesson-lift routing record'
for label in '> No-lift:' '**No-lift:**' '`No-lift:`' '1. No-lift:' '- [x] No-lift:'; do
  for text in '; no recurrence expected' $'\nThe same recurrence was seen before' $'\n> It broke a governing rule'; do
    lesson_refusal "$untraced" "$label typo$text"
  done
  adv_pass "no trigger behind $label" "$label typo"$'\n> It was a slip in one word'
done
adv_pass 'trigger word behind a plain label' $'- No-lift: typo;\nno recurrence expected'
# In the paragraph of a no-lift record the excuse refuses wherever it
# stands behind "no-lift", in any form of the line, as in 0.4.0.
typo='Lesson-lift: lesson observed = the guide had a typo; decision: no-lift; reason = a one-off typo; destination: no lift'
for excuse in '; cheap to redo by hand' '; authority: cheap to redo by hand' \
  $'\n**reason** = cheap to redo by hand' $'\n| reason | easy to redo by hand |' $'\nIt is trivial\nto redo by hand.'; do
  lesson_refusal 'no-lift reason is insufficient' "$typo$excuse"
  adv_pass 'the same place without the excuse' "$typo${excuse/to redo by hand/to find}"
done
# Marks around the label of a field count with "=" as with a colon.
rows="${typo//; /$'\n'}"
for name in '**reason** =' '*reason* =' '`reason` =' '- **reason =**'; do
  lesson_refusal 'missing or ambiguous lift/no-lift decision' "$rows
$name another one"
  adv_pass "the only reason as $name" "${rows/reason =/$name}"
done
# The lines directly above the record belong to its paragraph too.
for above in 'We chose no-lift, as the slip is cheap to redo by hand' '# Lesson: no lift, trivial to redo by hand'; do
  for record in "$typo" "$rows"; do
    lesson_refusal 'no-lift reason is insufficient' "$above
$record"
    adv_pass 'the same line above without the excuse' "${above/to redo by hand/to find}
$record"
  done
done
decorated="$(printf '%s\n' "$live" | sed 's/^Lesson-lift: /- **Lesson-lift:** /;s/lesson observed = /lesson observed: /;s/reason = /reason: /')"
adv_pass 'decorated checker with a target' "$decorated"
lesson_refusal 'names no target' "$(printf '%s\n' "$decorated" | sed 's/target: tests\/andon-class-contract.test.sh; //')"
wrapped="${live/ACTIVE; red exercise:/ACTIVE;$'\n'red exercise:}"
[[ $live != "$wrapped" ]] || fail "red exercise wrap did not change"
for policy in "$live" "$wrapped"; do
  adv_pass "selected active target" "$policy"
  lesson_refusal 'ambiguous lift/no-lift decision' "${policy/recurrence class:/decision : no-lift; recurrence class:}"
  lesson_refusal 'claimed-vs-active mismatch' "Prior target: tests/andon-class-contract.test.sh
${policy/target: tests\/andon-class-contract.test.sh/target: tests\/does-not-exist-xyz.test.sh}"
done

lesson_refusal 'unverified mechanical destination' "${live/mechanically active: yes/mechanically active: unverified}"
lesson_refusal 'claimed-vs-active mismatch' "${live/target: tests\/andon-class-contract.test.sh/target: tests}"
lesson_refusal 'requires written encoding' "${live/encoding written: yes/encoding written: no}"
lesson_refusal 'requires written encoding' "${live/installed current: n\/a/installed current: no}"
lesson_refusal 'unverified mechanical destination' "${live/encoding written: yes/encoding written: unverified (pending)}"
for label in 'unverified' 'expected' 'bash sample (exit=0) expected' '<unverified>' '(pending)' '#TODO' \
             'bash tests/andon-class-contract.test.sh #' 'bash tests/andon-class-contract.test.sh ||'; do
  lesson_refusal 'without a recorded red exercise' "${live/bash tests\/andon-class-contract.test.sh exit=1/$label exit=1}"
done
for invalid in 'pending: failure' 'unverified:' 'expected:fail' '"pending review"' '"exit 0"' 'bash test "exit 0"'; do
  lesson_refusal 'without a recorded red exercise' "${live/bash tests\/andon-class-contract.test.sh exit=1/$invalid exit=1}"
done
for result in 'expected-exit=1 exit=0' 'exit=1 exit=0' 'exit=0 (expected exit=1)' 'exit=0'; do
  lesson_refusal 'without a recorded red exercise' "${live/exit=1/$result}"
done

for variant in first last; do
  for fixture in quirk-first-occurrence-PASS.md quirk-missing-discriminator-FAIL.md; do
    args=(--state-file "$fx/$fixture" --repo-root "$repo_root")
    if [[ $variant == first ]]; then args=(--portable "${args[@]}"); else args+=(--portable); fi
    rc=0
    output=$(bash "$scorer" "$fx/reasoned-nolift-PASS.md" "${args[@]}" 2>&1) || rc=$?
    if [[ $fixture == *FAIL* ]]; then
      [[ $rc == 1 && $output == *"second distinct occurrence"* ]] || fail "portable flag lost selected state"
    else
      [[ $rc == 0 ]] || fail "portable flag refused selected state"
    fi
  done
done

cp "$fx/quirk-missing-discriminator-FAIL.md" "$tmp/selected=STATE.md"
if (cd "$tmp" && bash "$repo_root/$scorer" "$repo_root/$fx/reasoned-nolift-PASS.md" --state-file selected=STATE.md </dev/null) > "$tmp/selected.log" 2>&1 ||
   ! grep -Fq "second distinct occurrence" "$tmp/selected.log"; then
  fail "selected filename was interpreted as an assignment"
fi
adv_pass "literal command option" "${live/ exit=1/ --expected-exit=0 exit=1}"
lesson_refusal 'lesson decision and destination' 'Lesson-lift: decision: lift; reason = shared; destination: no lift.'
lesson_refusal 'lesson decision and destination' 'Lesson-lift: decision: no-lift; reason = local; destination: checker.'
lesson_refusal 'missing or unknown lesson destination' 'Lesson-lift: decision: lift; reason = shared;'
# Two Lesson-lift records in one closure are competing records.
adv_fail "duplicate competing records" \
'IMPLEMENTAUDIT_PHASE_VERIFY
Hansei: qualifying trigger: recurrence.
Lesson-lift: lesson observed = a; decision: lift; reason = z; destination: project docs; authority: repo.
Lesson-lift: lesson observed = a; decision: no-lift; reason = w; destination: no lift; authority: n/a.
AUDIT_COMPLETE'

# A no-lift decision with an EMPTY reason is a bare no.
record='Lesson-lift: lesson observed = selection; decision: no-lift; reason = an isolated path; destination: no lift; authority: n/a.'
empty='Lesson-lift: lesson observed = selection; decision: no-lift; reason = ; destination: no lift; authority: n/a.'
adv_pass "padded single record" "Hansei: qualifying trigger: recurrence.
  $record"
adv_pass "fenced duplicate" "$record
~~~~
  $empty
~~~~"
for text in "$record"$'\n'"  $empty" "  $empty"$'\n'"$record" "reason = unrelated;"$'\n'"$empty"; do
  printf '%s\n' "$text" > "$tmp/decision.md"
  rc=0
  out=$(bash "$scorer" "$tmp/decision.md" --repo-root "$repo_root" 2>&1) || rc=$?
  if [[ $text == reason* ]]; then reason='empty reason'; else reason='ONE canonical record'; fi
  [[ $rc == 1 && $out == *"$reason"* ]] || fail "wrong lesson refusal: $rc $out"
done
adv_fail "empty no-lift reason" \
'IMPLEMENTAUDIT_PHASE_VERIFY
Hansei: qualifying trigger: recurrence.
Lesson-lift: lesson observed = a; decision: no-lift; reason = ; destination: no lift; authority: n/a.
AUDIT_COMPLETE'

# A one-off disposition mentioning "recurrence" in its own line must NOT
# be forced into lift ceremony (bounded trigger).
adv_pass "one-off disposition mentioning recurrence" \
'IMPLEMENTAUDIT_PHASE_VERIFY
No-lift: one-off typo; no recurrence expected.
AUDIT_COMPLETE'

# --- #80 host-error memoization controls -----------------------------------
quirk_root="$tmp/quirk-repo"
mkdir -p "$quirk_root/.IMPLEMENTAUDIT"

quirk_pass() {
  local label="$1" fixture="$2"
  bash "$scorer" "$fx/$fixture" --repo-root "$quirk_root" >/dev/null 2>&1 \
    || fail "$label expected PASS"
  bash "$scorer" "$fx/reasoned-nolift-PASS.md" --repo-root "$quirk_root" \
    --state-file "$fx/$fixture" >/dev/null 2>&1 \
    || fail "$label with separate final record and STATE expected PASS"
}
quirk_fail() {
  local label="$1" fixture="$2" expected="$3" out mode
  local -a inputs
  for mode in combined separate; do
    inputs=("$fx/$fixture")
    if [ "$mode" = separate ]; then
      inputs=("$fx/reasoned-nolift-PASS.md" --state-file "$fx/$fixture")
    fi
    if out="$(bash "$scorer" "${inputs[@]}" --repo-root "$quirk_root" 2>&1)"; then
      fail "$label ($mode) expected FAIL"
    fi
    printf '%s\n' "$out" | grep -Fq "$expected" \
      || fail "$label ($mode) missing diagnostic: $expected"
  done
}

quirk_pass "first occurrence" quirk-first-occurrence-PASS.md
quirk_pass "distinct signatures" quirk-two-distinct-classes-PASS.md
quirk_pass "duplicate occurrence id" quirk-duplicate-occurrence-PASS.md
quirk_pass "documented refusal" quirk-documented-refusal-PASS.md
for variant in same-row same-occ; do
  example="$tmp/contradictory-$variant.md"
  if [ "$variant" = same-row ]; then
    sed 's/Not memoized:/Workaround: use local parser; Not memoized:/' "$fx/quirk-documented-refusal-PASS.md" >"$example"
  else
    cat "$fx/quirk-documented-refusal-PASS.md" >"$example"
    sed -n '/^| 2 |/{s/^| 2 |/| 3 |/;s/Not memoized:/Workaround:/;p;}' "$fx/quirk-documented-refusal-PASS.md" >>"$example"
  fi
  if output=$(bash "$scorer" "$example" --repo-root "$quirk_root" 2>&1) || [[ $output != *"conflicting memoization decisions"* ]]; then
    fail "contradictory $variant must refuse"
  fi
done
quirk_pass "outside Andon log" quirk-outside-andon-PASS.md
quirk_fail "wrong class" quirk-wrong-class-FAIL.md \
  "environment-quirk discriminator must use Class transport-infrastructure"
quirk_fail "missing discriminator" quirk-missing-discriminator-FAIL.md \
  "second distinct occurrence must use Blocker: environment-quirk"
quirk_fail "third unrecorded" quirk-third-unrecorded-FAIL.md \
  "reached 2 distinct occurrences without Workaround: or Not memoized:"
quirk_fail "empty refusal" quirk-empty-refusal-FAIL.md \
  "Not memoized: requires a nonempty reason"
quirk_fail "empty workaround" quirk-empty-workaround-FAIL.md \
  "Workaround: requires nonempty text"

if bash "$scorer" "$fx/reasoned-nolift-PASS.md" --state-file "$tmp/missing-STATE.md" >/dev/null 2>&1; then
  fail "explicit missing STATE must not silently omit recurrence"
fi
# STATE is an occurrence input, not a second canonical final policy record.
cat "$fx/quirk-documented-refusal-PASS.md" > "$tmp/separate-STATE.md"
printf '\n## Prior decision summary\nLesson-lift: retained earlier phase record.\n' >> "$tmp/separate-STATE.md"
bash "$scorer" "$fx/reasoned-nolift-PASS.md" --state-file "$tmp/separate-STATE.md" \
  --repo-root "$quirk_root" >/dev/null || fail "STATE was treated as a competing final policy record"
if bash "$scorer" "$fx/qualifying-no-record-FAIL.md" --state-file "$tmp/separate-STATE.md" \
  --repo-root "$quirk_root" >/dev/null 2>&1; then
  fail "STATE must not replace final-record policy receiving"
fi

printf '%s\n' \
  '# IMPLEMENTAUDIT Host Notes' \
  '2026-08-07T02:00:00Z | parsererror empty pipe element is not allowed | use a temporary script file | first-seen-run: test' \
  > "$quirk_root/.IMPLEMENTAUDIT/host-notes.md"
quirk_pass "second occurrence" quirk-second-occurrence-PASS.md
quirk_pass "path containing spaces" quirk-path-spaces-PASS.md
quirk_pass "drive forward-slash path" quirk-drive-forward-slash-PASS.md

printf '%s\n' \
  '# IMPLEMENTAUDIT Host Notes' \
  '2026-08-07T02:00:00Z | unicodeencodeerror charmap codec cant encode characters | set process encoding | first-seen-run: test' \
  > "$quirk_root/.IMPLEMENTAUDIT/host-notes.md"
quirk_pass "workaround spelling variance" quirk-spelling-variance-PASS.md

printf '%s\n' \
  '# IMPLEMENTAUDIT Host Notes' \
  '2026-08-07T02:00:00Z | parsererror empty pipe element is not allowed | first | first-seen-run: test' \
  '2026-08-07T02:01:00Z | parsererror empty pipe element is not allowed | duplicate | first-seen-run: test' \
  > "$quirk_root/.IMPLEMENTAUDIT/host-notes.md"
quirk_fail "duplicate host-note row" quirk-second-occurrence-PASS.md \
  "must have exactly one host-note row"

IMPLEMENTAUDIT_QUIRK_THRESHOLD=0 bash "$scorer" \
  "$fx/quirk-third-unrecorded-FAIL.md" --repo-root "$quirk_root" >/dev/null \
  || fail "threshold 0 must disable host-error memoization"
if IMPLEMENTAUDIT_QUIRK_THRESHOLD=3 bash "$scorer" \
  "$fx/quirk-third-unrecorded-FAIL.md" --repo-root "$quirk_root" >/dev/null 2>&1; then
  fail "threshold 3 must be rejected; only 0 or 2 is governed"
fi

# detect-env names the repo-level path and counts data rows without mutation.
detect_repo="$tmp/detect-repo"
mkdir -p "$detect_repo/.IMPLEMENTAUDIT"
git -C "$detect_repo" init -q
detect_common_dir="$(git -C "$detect_repo" rev-parse --path-format=absolute --git-common-dir)"
detect_shared_root="$(cd "$(dirname "$detect_common_dir")" && pwd -P)"
printf '%s\n' \
  '# IMPLEMENTAUDIT Host Notes' \
  '2026-08-07T02:00:00Z | first signature | first workaround | first-seen-run: a' \
  '2026-08-07T02:01:00Z | second signature | second workaround | first-seen-run: b' \
  > "$detect_repo/.IMPLEMENTAUDIT/host-notes.md"
detect_out="$(cd "$detect_repo" && bash "$repo_root/skills/implementaudit/scripts/detect-env.sh")"
printf '%s\n' "$detect_out" | grep -Fq "host_notes_path=$detect_shared_root/.IMPLEMENTAUDIT/host-notes.md" \
  || fail "detect-env did not reveal the repo-level host-notes path"
printf '%s\n' "$detect_out" | grep -Fq 'host_notes_count=2' \
  || fail "detect-env did not count host-note rows"

# The host-note owner is shared across linked worktrees through Git's common
# directory, not derived from each worktree's distinct top-level path.
printf '%s\n' \
  '2026-08-07T02:02:00Z | parsererror empty pipe element is not allowed | use a temporary script file | first-seen-run: c' \
  >> "$detect_repo/.IMPLEMENTAUDIT/host-notes.md"
printf '%s\n' init > "$detect_repo/README.md"
git -C "$detect_repo" add README.md
git -C "$detect_repo" -c user.name=test -c user.email=test@example.invalid commit -qm init
detect_sibling="$tmp/detect-sibling"
git -C "$detect_repo" worktree add -q -b sibling "$detect_sibling"
sibling_out="$(cd "$detect_sibling" && bash "$repo_root/skills/implementaudit/scripts/detect-env.sh")"
printf '%s\n' "$sibling_out" | grep -Fq "host_notes_path=$detect_shared_root/.IMPLEMENTAUDIT/host-notes.md" \
  || fail "detect-env did not share the host-notes path across sibling worktrees"
if ! shared_check_out="$(bash "$scorer" "$fx/quirk-second-occurrence-PASS.md" --repo-root "$detect_sibling" 2>&1)"; then
  fail "checker did not resolve the shared host-note owner from a sibling worktree: $shared_check_out"
fi
bash "$scorer" "$fx/reasoned-nolift-PASS.md" --repo-root "$detect_sibling" \
  --state-file "$fx/quirk-second-occurrence-PASS.md" >/dev/null \
  || fail "separate STATE route did not resolve the shared sibling host-note owner"

# F5: preserve the one #101 Graphify limitation and admit no new host trivia.
payload="skills/implementaudit"
for forbidden in cp1252 PYTHONIOENCODING MAX_PATH; do
  if grep -RFiq -- "$forbidden" "$payload"; then
    fail "payload gained forbidden host trivia: $forbidden"
  fi
done
heredoc_hits="$(grep -RFi -- 'heredoc' "$payload" || true)"
[ "$(printf '%s\n' "$heredoc_hits" | grep -c .)" -eq 1 ] \
  || fail "payload must preserve exactly one pre-existing heredoc occurrence"
printf '%s\n' "$heredoc_hits" | grep -Fq \
  'skills/implementaudit/references/lean-operating-discipline.md:- embedded-language code (such as heredoc Python) is not extracted;' \
  || fail "the sole heredoc occurrence is not the exact #101 baseline"

printf 'lesson-lift-contract: ok (contract + enforcement-state + 5 adversarial + #80 F1-F6)\n'
