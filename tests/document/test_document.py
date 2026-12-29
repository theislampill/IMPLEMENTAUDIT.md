"""check-document.py: closed records and open prose. Each case changes one thing in a good document."""
import functools, json, pathlib, re, subprocess, sys, time
HERE = pathlib.Path(__file__).resolve(); ROOT = HERE.parents[2]; sys.path.insert(0, str(ROOT / 'tests/engine'))
import flow, importlib.util
TOOL = ROOT / 'skills/implementaudit/scripts/check-document.py'; SPEC = importlib.util.spec_from_file_location('check_document', TOOL); m = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(m)
GOOD = (ROOT / 'fixtures/phase-validation/valid-full-spec.md').read_text(encoding='utf-8')

def faults(kind, text, path=None):
    bad = m.Faults(); d = m.Doc(text, bad); d.path = path; getattr(m, 'routing' if kind=='lesson' else kind)(d, bad); return bad

def change(a, b, text=GOOD): assert a in text, a; return text.replace(a, b, 1)
def no(want, text, kind='phase', path=None): bad = faults(kind, text, path); assert any(want in x for x in bad), (want, list(bad))
def yes(text, kind='phase', path=None): bad = faults(kind, text, path); assert not bad, list(bad); return bad

def c01_parts(b):
    """a plan without one of its markers, fields or sections is refused, and all faults are named at once; hidden, quoted, commented or fenced parts do not count"""
    yes(GOOD)
    for f in ('run-root-example/phases/phase-1.md', 'phase-design/dmadv-greenfield-phase.md', 'e2e-mini-audit-loop/phase-1.md'): yes((ROOT / 'fixtures' / f).read_text(encoding='utf-8'))
    for x in m.MARKERS: no(x, GOOD.replace(x, 'GONE'))
    for f in ('Run root', 'Baseline ref', 'Owner/source', 'Task', 'Type', 'Depends on phases', 'Markdown fallback'):
        line = re.search(rf'(?m)^{f}:.*$', GOOD)[0]
        for new in ('', f'> {line}', f'<!-- {line} -->', f'```\n{line}\n```', f'\n    {line}'): no(f, change(line, new))
        if f != 'Markdown fallback':
            no('duplicate', change(line, line + '\n' + line))
            for v in ('{{X}}', 'TBD', '\u200b', '&nbsp;', '**', '<path>', '\u3164'): no('not filled', change(line, f'{f}: {v}'))
    for s in ('Work', 'Current state excerpts', 'Acceptance criteria', 'Mandatory commands', 'Evidence required', 'Rollback', 'Maintenance notes'): no(s, re.sub(rf'(?m)^## {s}.*$', '## Other', GOOD))
    assert len(faults('phase', '')) > 12; no('never closed', GOOD + '\n```\nend'); no('never closed', GOOD + '\n<!-- end')
    for s in ('Acceptance criteria', 'Mandatory commands', 'Evidence required', 'Current state excerpts', 'Maintenance notes'):
        for v in ('{{X}}', 'todo', '\u200b\u2060', '[ ] ', '<br>', '&nbsp;', '\u2800'): no(s, re.sub(rf'(?ms)^(## {s}[^\n]*\n).*?(?=^## )', lambda x: x[1] + f'\n- {v}\n\n', GOOD))

def c02_steps(b):
    """a step names its target and its own check with the expected result; wording is for review; scope and STOP conditions belong to this plan"""
    for x in ('negative-vague-steps', 'negative-multistep-no-per-step-verify', 'negative-boilerplate-stop'):
        t=(ROOT / f'fixtures/phase-validation/{x}.md').read_text(encoding='utf-8')
        if 'multistep' in x: no('verify:', t)
        else: yes(t)
    for v in ('update the relevant files', 'make it work', 'fix things', 'change it as needed', 'handle it appropriately'): yes(change('- Create src', f'- {v}\n- Create src'))
    no('exact target', change('target: src/app.ts', 'aim: src/app.ts')); no('not filled', change('target: src/app.ts (registerRoutes)', 'target: {{FILE}}')); no('verify:', change('verify: npm run build', 'verify: tbd'))
    no('Out of scope', re.sub('(?m)^Out of scope:.*$', '', GOOD)); no('Out of scope', re.sub('(?m)^Out of scope:.*$', 'Out of scope: tbd', GOOD)); no('STOP', re.sub('(?ms)^## STOP.*?(?=^## )', '', GOOD)); yes(re.sub('(?ms)(^## STOP[^\n]*\n).*?(?=^## )', lambda x: x[1] + '- Stop if something goes wrong.\n', GOOD))
    no('Implementation steps',re.sub('(?ms)^## Implementation steps.*?(?=^## Scope)', '', GOOD))

def c03_units(b):
    """three units need to say whether they depend on each other and how far a change can be taken back; the engine owns effects"""
    three = GOOD.replace('- Create src/', '- Unit 1: Create src/').replace('- Add tests/', '- Unit 2: Add tests/').replace('- Register route', '- Unit 3: Register route'); say = lambda i, c, t=three: change('Depends on phases: none', f'Depends on phases: none\nunit_independence: {i}\nchange_class: {c}', t)
    no('3+ declared units', three); yes(say('independent', 'reversible-local-multi')); yes(say('ordered(the route needs the handler)', 'reversible-local-multi'))
    for i in ('ordered', 'ordered()', 'ordered({{REASON}})', 'both'): no('unit_independence must', say(i, 'reversible-local'))
    no('invalid change_class', say('independent', 'low-risk')); no('together', change('Depends on phases: none', 'Depends on phases: none\nchange_class: unknown')); yes(change('- npm run build —', '- gh release create v1 —', say('independent', 'reversible-local'))); yes(change('## Work\n', '## Work\n\n- One review per batch.\n', say('independent', 'irreversible-external')))

def c04_commands(b):
    """a command says what it expects, what kind of proof it is and what it covers; a whole capture is whole, with errors and the real exit code"""
    tag = 'property: behavioral; scope: the app compiles from current sources; '
    no('expected success', change('expected: exit 0 with no errors\n- npm test', 'done\n- npm test')); no('mixes tagged', change(tag, '')); no('scope:', change('scope: the app compiles from current sources; ', '')); no('not filled', change('scope: the app compiles from current sources', 'scope: {{X}}'))
    for t in ('authorization', 'behaviorally', 'structurally'): no('invalid evidence property', change('property: behavioral', f'property: {t}'))
    assert any('legacy' in x for x in yes(re.sub(r'property: behavioral; scope: [^;]*; ', '', GOOD)).warnings); no('bad `acceptance:`', change(tag, tag + 'acceptance: yes; ')); no('missing `acceptance:`', change(tag, tag + 'acceptance: non-textual; '))
    row = lambda cmd, more='coverage: full; capture: a.log': re.sub(r'(?ms)(^## Mandatory commands[^\n]*\n).*?(?=^## )', lambda x: x[1] + f'\n- {cmd} — property: structural; scope: all of it; {more}; expected: exit 0\n\n', GOOD)
    for c in ('make > a.log 2>&1', 'make &> a.log', 'set -o pipefail; make 2>&1 | tee a.log', 'make 2>&1 | tee a.log; exit ${PIPESTATUS[0]}', 'make 2>&1 | tee a.log; rc=${PIPESTATUS[0]}; exit $rc', 'set -o pipefail; make 2>&1 | tee a.log | tail -5'): yes(row(c))
    for c, w in (('make', 'whole capture'), ('make > b.log 2>&1', 'whole capture'), ('make > a.log', 'both stdout'), ('make 2>&1 | tail -5 > a.log', 'before the truncating'), ('make 2>&1 | tee a.log', 'exit authority'), ('make 2>&1 | tee a.log; echo done; exit ${PIPESTATUS[0]}', 'exit authority'), ('make > a.log 2>&1; true', 'one verification'), ('make > a.log 2>&1 || true', 'one verification'), ('make > a.log 2>&1 &', 'one verification'), ('make *> a.log', 'PowerShell'), ('tail -5 x > a.log 2>&1', 'window')): no(w, row(c))
    for more, w in (('coverage: full; capture: tbd', 'capture:'), ('coverage: most; capture: a.log', 'invalid coverage'), ('coverage: partial; capture: a.log', 'diagnostic only'), ('coverage: partial; range: {{X}}; omission: the rest; capture: a.log', 'not filled'), ('coverage: partial; range: first half; omission: the rest; capture: a.log', 'diagnostic only'), ('coverage = full; capture: a.log', 'malformed'), ('coverage: full; coverage: full; capture: a.log', 'duplicate')): no(w, row('make > a.log 2>&1', more))

def c05_census(b):
    """compare count fields and explicit lists independently of claim text"""
    def row(claim, size='3', seen='3', src='git ls-files', cov='full'): return change('- Build command output', f'- claim: {claim}; coverage: {cov}; capture: a.log; population_definition: all tracked files; population_size: {size}; examined_count: {seen}; enumeration_source: {src}\n- Build command output')
    yes(row('all files pass')); yes(row('1,000 of 1000 pass', '1,000', '1000')); yes(row('a sample of 2 passes', '3', '2')); yes(row('all pass', src='explicit-list(a, b, c)')); yes(row('all issues read', src='gh issue list --limit 50'))
    for c in ('all files pass', 'every file passes', '3 of 3 pass', '3/3 pass', '1,000 of 1000 pass', '03 of 3 pass'): no('coverage', change('- Build command output', f'- claim: {c}\n- Build command output'))
    for a, w in ((dict(seen='4'), 'examined_count > population'), (dict(size='three'), 'integers'), (dict(size='-3'), 'integers'), (dict(size='1,00', seen='1,00'), 'integers'), (dict(size='0', seen='0'), '>= 1'), (dict(size='{{N}}'), 'not filled'), (dict(src='git ls-files | head -3'), 'truncate'), (dict(src='rg --files -m 3'), 'native result limit'), (dict(src='gh issue list'), '--limit'),
                 (dict(src='gh issue list --limit 3'), 'strictly greater'), (dict(src='explicit-list(a, b)'), 'member count'), (dict(src='explicit-list(a, a, b)'), 'duplicate'), (dict(src='explicit-list(a, , b)'), 'empty member'), (dict(src='I counted'), 'mechanical')): yes(row('all files pass', **a)) if w=='mechanical' else no(w, row('all files pass', **a))
    yes(row('all files pass',seen='2')); no('coverage', change('- Build command output', '- claim: 2 of 5 cases read, all other cases unresolved\n- Build command output'))

def c06_spec(b):
    """an audit spec names each of its parts, not only in an example"""
    ok = (ROOT / 'fixtures/audit-spec/valid-mixed.md').read_text(encoding='utf-8'); yes(ok, 'spec')
    for f in sorted((ROOT / 'fixtures/audit-spec').glob('invalid-*.md')): assert faults('spec', f.read_text(encoding='utf-8')), f.name
    no('missing', '```\n' + ok.replace('```', '') + '\n```', 'spec'); yes('One paste and done.\n'+ok,'spec'); no('item', ok + '\nOne paste and done.', 'spec')

NEGATIVE = """FAILURE: two tests red|Failing: two|Fails: two|**FAILURE**: two tests red|Failures: 0/5 passed|Failures: none of the fixes worked|Final verdict: blocked|Incomplete: C2|Inconclusive.|Failure – two red|Failure (two tests red)|FAIL: two|Failed: two|Not proven.|Unverified.|_FAILED_|_Not proven._|__FAILURE__: two red|FAILURE -- two tests red|Failure − two red|Result: FAILED|**Outcome:** blocked|Audit verdict: FAILED|Verdict (final): not proven|1. FAILED: two tests are red|Verdict: 1. FAILED|<b>FAILED</b>|<!-- result --> FAILED|Verdict: ❌|**Verdict:** ✗|Incomplete (C2 open)|Verdict (FAILED)|Failures: 0 of 12 fixed|Failures: none fixed|Incomplete: 0/3|Incomplete: 0 of 3 phases|State one verdict: blocked.|State one verdict: unverified|FAIL<br>Checksum mismatch|FAIL&nbsp;Checksum mismatch|Failures: 0.5% (1 of 200)|Failures: none found, 2 suspected|Failures: 0 of 12, run aborted|Failures: 0/5, but 2 remain|Incomplete: none; blocked on C2|<FAILED>|<blocked>|<not proven>|<!-- FAILED: two tests are red -->""".split('|')
POSITIVE = """Proven.|Verified.|Fail-closed gate proven|Failures: none|Failures: 0|**Failures:** none|Failures (none)|Failures: none remain|Failing test repaired; proven|Failure to start is handled; proven|Fails closed on missing input; proven|Incomplete coverage was fixed; proven|Failure-tolerant gate proven|Failures: none found|Failures: none observed; proven|Failures: 0 of 12 tests|Failures: 0/12|Failures: 0 / 12 checks|Failures: 0 %|Failures: no failures|Failing: 0 of 9|Incomplete: none|Incomplete: 0|Inconclusive - none.|Verdict: ✅|Result: proven|Outcome as planned; proven|Results are in evidence/a.log; proven|Proven with deferrals: C4""".split('|')

def c07_report(b):
    """prose cannot supply a stamp, examples cannot replace it"""
    page = lambda v: f'# Final report\n\n## Verdict\n\n{v}\n\n## Goal\n\nGreeting fixed.\n'
    for v in NEGATIVE: assert faults('report', page(v)), v
    for v in POSITIVE: assert faults('report',page(v)); yes(page('Verdict-stamp: 1 | checked')+v,'report')
    for lead in ('---\n', '***\n\n', '<!-- the verdict -->\n', '```example\nProven.\n```\n', 'Verdict:\n', '**Final verdict**\n\n', '<!-- a --> <!-- b -->\n', '<br>\n', '&nbsp;\n', '\xa0\n', '>\n', '...\n', '───\n', '**Result:**\n', '### Outcome\n', 'Verdict (final):\n', '<b>Verdict</b>\n', '<a id="verdict"></a>\n', '\U0001f4cb Verdict\n', 'Verdict: ✅\n\n', '**Verdict:** ✅\n', 'State one verdict:\n', 'State one verdict: proven, proven with deferrals, blocked, or unverified.\n\n'):
        assert faults('report', page(lead + 'FAILED: two tests are red')), lead; assert faults('report',page(lead+'Proven.'))
    for v in ('Proven.\nNot run on macOS.', 'Proven.\nFailures: none\nFailed attempts are listed below.', 'Proven.\n\nFAILED attempts: 2 before the fix', 'Proven.\n```example\nFAILED\n```', '```example\nFAILED: sample\n```\nProven.', '<!-- FAILED: old draft -->\nProven.', 'Proven.\n' + '- ' * 200 + 'x'): assert faults('report',page(v))
    for v in ('', '{{VERDICT}}', 'State one verdict: proven, proven with deferrals, blocked, or unverified.', 'Proven.\n\n## Verdict\n\nFailed'): assert faults('report', page(v)), v
    at = time.time(); yes(page('Verdict-stamp: 1 | failure' + '*' * 200000 + 'handling proven'), 'report'); assert faults('report', page('failure' + '*' * 200000)) and faults('report', page('*' * 200000 + 'failed')) and time.time() - at < 5

def c12_absent(b):
    """a report that calls something impossible names two really different looks with their evidence and the try to prove the opposite; every blocker says what is held and what can go on"""
    page = lambda row: f'## Verdict\n\nVerdict-stamp: 1 | deferred\n\n## Open\n\n{row}\n'; good = 'blocker: B1 | blocked_scope: publish | unblocked_work: docs | negative-capability: true | probe_methods: cli, api | probe_evidence: cli::command=>a.log; api::http=>b.log | falsification_attempted: tried the older version'
    yes(page(good), 'report'); yes(page('- ' + good), 'report'); yes(page('```\nblocker: x\n```'), 'report'); yes(page('blocker: B2 | blocked_scope: x | unblocked_work: none | justification: one file only'), 'report')
    for a, c, w in (('blocked_scope: publish | ', '', 'blocked_scope'), ('docs', 'none', 'justification'), ('docs', 'tbd', 'unblocked_work'), ('cli, api', 'cli', 'two or more'), ('cli, api', 'cli, web', 'two or more'), ('; api::http=>b.log', '', 'two or more'), ('=>b.log', '=>none', 'two or more'), ('api::http', 'api::command', 'kinds of method'), ('b.log', 'A.log', 'evidence are the same'), ('cli, api | probe_evidence: cli::command=>a.log; api', 'cli, CLI | probe_evidence: cli::command=>a.log; cli', 'methods are the same'), ('tried the older version', 'none', 'falsification'), ('capability: true', 'capability: maybe', 'true or false'), (' | falsif', ' | terminal: blocked-non-verdict | falsif', 'next_probe_or_abandon')): no(w, page(change(a, c, good)), 'report')

def c13_no_way_round(b):
    """what an audit found: a second heading of the same name, a rule in the middle, a no with a label or in markup, a placeholder in the middle of a line and an example below a list never slip through"""
    page = lambda v, before='': f'# R\n\n{before}## Verdict\n\n{v}\n\n## Goal\n\nDone.\n'
    no('Verdict-stamp', page('FAILED: all broken', '## Earlier Verdict Notes\n\nProven.\n\n'), 'report'); no('Verdict-stamp',page('Proven.', '## Earlier Verdict Notes\n\nFailed.\n\n'), 'report')
    for v in ('Status: FAILED', 'Disposition: BLOCKED', 'Overall: unverified', 'Closure status: failed', 'NO_GO: two gates red', 'NO-GO', 'NOT_PROVEN', 'NOT_READY', 'Not met', '<mark>FAILED</mark>', '<h3>FAILED</h3>', '<font color="red">Blocked</font>'): no('Verdict-stamp', page(v), 'report')
    for v in ('Status: proven', 'Overall: Proven with deferrals.', '<mark>Proven</mark>', 'PROVEN_WITH_DEFERRALS', 'No go-live issue is open; proven'): no('Verdict-stamp', page(v), 'report')
    no('duplicate region', GOOD + '\n## Mandatory commands\n\n- gh release create v1\n'); no('duplicate region', GOOD + '\n## Evidence required\n\n- claim: all\n')
    more = lambda x: re.sub(r'(?ms)^(## Evidence required[^\n]*\n.*?)(?=^## )', lambda m: m[1] + x + '\n\n', GOOD); assert more('') != GOOD; no('item',more('---')); assert faults('phase', more('---\n\n- claim: all 500 files pass'))
    three = lambda c: change('Depends on phases: none', 'Depends on phases: none\nunit_independence: independent\nchange_class: reversible-local', change('- npm run build —', f'- {c} —'))
    for c in ('python scripts/check-release.py message a b', 'bash scripts/verify-release-notes.sh', 'bash scripts/build-release-asset.sh'): yes(three(c))
    for c in ('bash deploy.sh', 'npm publish', 'gh release create v1', 'python scripts/check-release.py x && npm publish'): yes(three(c))
    task = re.search('(?m)^Task:.*$', GOOD)[0]
    for v in ('see {{TASK_NAME}}', 'fixme', 'one {{...}}'): no('not filled', change(task, 'Task: ' + v))
    for v in ('TODO: fill this later', 'TBD by the owner', 'Build the todo list view', 'Todo list with filters', 'Render {{ name }} in the template engine'): yes(change(task, 'Task: ' + v))
    yes(change('target: src/app.ts (registerRoutes)', 'target: wherever')); yes(change('target: src/app.ts (registerRoutes)', 'target: `registerRoutes`'))
    for a in ('- npm run build —', '- Create src', 'src/app.ts (registerRoutes)'): no('not filled', change(a, a + ' {{MORE}}'))
    end = 'IMPLEMENTAUDIT_PHASE_DONE'; cut = GOOD.replace(end, 'GONE')
    for x in ('- a\n\n        ' + end, '1. a\n   - b\n\n            ' + end, '- a\n\ntext\n\n    ' + end, '- a\n\n\t\t' + end): no(end, cut + '\n' + x + '\n')
    for x in ('- a\n\n  ' + end, '- a\n\n    ' + end, '- a\n  - b\n\n    ' + end, '- a\n    ' + end): no(end,cut + '\n' + x + '\n')
    good = (ROOT / 'fixtures/audit-spec/valid-mixed.md').read_text(encoding='utf-8'); yes(good, 'spec'); assert faults('spec', re.sub(r'(?m):[ \t]+\S.*$', ': TBD', good)), 'a spec of TBD passed'

def slow(b, ch):
    """A long line is judged within seconds and never hangs the check."""
    f = b / 'long.md'; f.write_text(ch * 20000 + '\n', encoding='utf-8'); subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(TOOL), 'report', str(f)], capture_output=True, timeout=20)

def c14_dressed(b):
    """only plain blocker records count; the target of a lesson lies inside the project and is no link"""
    page = lambda row: f'## Verdict\n\nVerdict-stamp: 1 | deferred\n\n## Open\n\n{row}\n'; rest = 'B1 | negative-capability: true | blocked_scope: auth | unblocked_work: docs'
    for row in ('- **Blocker:** ' + rest, '**Blocker**: ' + rest, '| Blocker: ' + rest + ' |', '1. _blocker_: ' + rest, '* `blocker:` ' + rest, '- <b>Blocker:</b> ' + rest): no('malformed', page(row), 'report')
    no('malformed',page('- **Blocker:** B1 | **blocked_scope:** auth | unblocked_work: docs'), 'report')
    for ch in ('_', '*', '`', 'a', 'a ', '| '): slow(b, ch)
    (b / 'p').mkdir(); (b / 'out.sh').write_text('x'); (b / 'p/in.sh').write_text('x'); f = b / 'p/l.md'
    for target, want in (('in.sh', 0), ('../out.sh', 1), (str(b / 'out.sh'), 1), ('gone.sh', 1)):
        f.write_text(f'Lesson-lift: lesson observed = x; decision: lift; reason: it came twice; destination: checker; target: {target}; enforcement state: ACTIVE; mechanically active: yes; red exercise: bad input exit 1\n', encoding='utf-8')
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(TOOL), 'lesson', str(f), '--repo-root', str(b / 'p')], capture_output=True, text=True, encoding='utf-8'); assert r.returncode == want, (target, r.stderr)

def c08_impact(b):
    """a changed requirement: both ways of searching together give exactly the listed places, each with an end and a proof; a replacement really holds what it must keep"""
    def doc(rows, lit, stem='none', rep='no', path='none', inv='', size=None):
        n = lambda x: 0 if x == 'none' else x.count(',') + 1; return f'IMPLEMENTAUDIT_RESPEC_IMPACT_SET\nChange: A -> B\nDeclared by: issue 77\nPopulation size: {size or n(lit) + n(stem)}\nEnumeration method: literal + stem/dirname\nLiteral carriers: {lit}\nLiteral count: {n(lit)}\nStem/dirname additional carriers: {stem}\nStem/dirname additional count: {n(stem)}\nReplacement: {rep}\nReplacement path: {path}\n\n| # | Carrier | Kind | Status | Evidence |\n|---|---|---|---|---|\n{rows}\n\n## Invariants carried forward\n\n| # | Invariant | Enforced by | Present in replacement? | Evidence |\n|---|---|---|---|---|\n{inv}\n'
    one = '| 1 | a.py | code | applied | diff:a |'; two = one + '\n| 2 | b.json | doc | deferred(risk-accepted: policy-7) | policy-7 |'; p = b / 'impact.md'; go = lambda *a, **k: (doc(*a, **k), 'impact', p)
    yes(*go(one, 'a.py')); yes(*go(two, 'a.py', 'b.json'))
    for w, g in (('row count', go(one, 'a.py', 'b.json')), ('union', go(two, 'a.py', 'c.json')), ('named twice', go(two, 'a.py', 'a.py')), ('reconcile', go(one, 'a.py', size=2)), ('carrier a.py: invalid', go(one.replace('applied', ''), 'a.py')), ('invalid', go(one.replace('applied', 'owner-decision'), 'a.py')), ('invalid', go(one.replace('applied', 'out-of-scope({{WHY}})'), 'a.py')), ('requires Evidence', go(one.replace('diff:a', 'none'), 'a.py')), ('at least one invariant', go(one, 'a.py', rep='yes', path='new.md'))): no(w, *g)
    inv = '| 1 | mark4 | tests/x.sh | yes | contains:mark4 |'; f = b / 'new.md'; f.write_text('has mark4 inside'); yes(*go(one, 'a.py', rep='yes', path='new.md', inv=inv)); f.write_text('```\nmark4\n```\n'); no('absent', *go(one, 'a.py', rep='yes', path='new.md', inv=inv)); f.unlink(); no('not inspectable', *go(one, 'a.py', rep='yes', path='new.md', inv=inv)); no('marker', 'Change: x', 'impact', p)

def c09_program(b):
    """the program itself: 0 in order, 1 refused with all faults, 2 not readable; nothing is written"""
    run = lambda *a: subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(TOOL), *map(str, a)], capture_output=True, text=True, encoding='utf-8'); f = b / 'p.md'; f.write_text(GOOD, encoding='utf-8'); r = run('phase', f); assert r.returncode == 0 and 'nothing more' in r.stdout, r.stderr
    f.write_bytes(GOOD.replace('\n', '\r\n').encode('utf-8-sig')); assert run('phase', f).returncode == 0; f.write_text('x'); r = run('phase', f); assert r.returncode == 1 and r.stderr.count('REFUSED:') > 12; f.write_bytes(b'\xff\xfe\x00'); assert run('phase', f).returncode == 2 and run('phase', b / 'none').returncode == 2 and run('phase', b).returncode == 2 and [x.name for x in b.iterdir()] == ['p.md']

def c10_lesson(b):
    """one routing record, with free prose outside it"""
    path = b / 'l.md'; path.write_text('x')
    def look(text, state=None): bad = m.Faults(); d = m.Doc(text, bad); d.path = path; d.root = b; d.state = state or path; path.write_text(text, encoding='utf-8'); m.routing(d, bad); return list(bad)
    good = 'Qualifying trigger: recurrence\nLesson-lift: decision: no-lift; reason: the tool is gone; destination: no lift\n'; second = 'Lesson-lift: decision: lift; reason: x; destination: template\n'
    assert not look(good) and not look('A typo was fixed.\nNo-lift: one-off typo\n')
    for t, w in ((good + second, 'exactly ONE'), (good + 'Lesson-\nlift: decision: lift; reason: x\n', 'malformed'), (good + '\nLesson-lift:\n  decision: lift; reason: x\n', 'exactly ONE'), (good + '## Notes\nSo the recurrence is prevented.\n', 'prevented'), (good + '## Notes\nSo the recur\u200brence is pre\u2060vented.\n', 'prevented'), (good.replace('the tool is gone', '\u200b'), 'reason: not filled'), (good.replace('the tool is gone', '{{REASON}}'), 'reason: not filled'), (good.replace('the tool is gone', 'cheap to redo by hand'), 'insufficient'), ('Qualifying trigger: recurrence\n', 'without a Lesson-lift')):
        if w in ('prevented','insufficient'): assert not look(t)
        else: assert any(w in x for x in look(t)), (t,look(t))
    for ex in ('```\n' + second + 'recurrence prevented\n```\n', '> ' + second, '<!-- ' + second + '-->\n'): assert not look(good + ex), ex; assert any('without a Lesson-lift' in x for x in look('Qualifying trigger: recurrence\n' + ex)), ex
    act = 'Lesson-lift: decision: lift; reason: x; destination: checker; target: t.py; mechanically active: yes; enforcement state: ACTIVE; red exercise: bad file, exit 1\n'; assert any('missing/empty' in x for x in look(act)); (b / 't.py').write_text('x'); assert not look(act); assert any('red exercise' in x for x in look(act.replace('exit 1', 'exit 0'))); assert any('target: not filled' in x for x in look(act.replace('t.py', '')))

def c11_quirk(b):
    """an error of the computer that came twice has a written way round, once for all worktrees of the project, or a reason why not; it is read from a run's own state.json too"""
    (b / '.git').mkdir(); f = b / 'state.json'; path = b / 'l.md'; path.write_text('')
    def look(*rows): f.write_text(json.dumps({'andon': [dict(id=f'A{n}', **{'class': c}, detail=w, outcome=o) for n, (c, w, o) in enumerate(rows)]})); bad = m.Faults(); d = m.Doc('', bad); d.path = path; d.root = b; d.state = f; m.routing(d, bad); return list(bad)
    t = 'transport-infrastructure'; q = lambda: 'Blocker: environment-quirk (parsererror empty pipe)'; one = (t, q(), 'again'); way = (t, q(), 'Workaround: a script file'); assert not look(one) and not look(one, (t, 'Blocker: environment-quirk (TypeError: other)', 'x'))
    assert any('without Workaround' in x for x in look(one, (t, q(), 'again'))) and not look(one, (t, q(), 'Not memoized: gone with the next version')) and any('nonempty reason' in x for x in look(one, (t, q(), 'Not memoized: \u200b'))) and any('must use Class' in x for x in look(one, ('test-verification', q(), 'x')))
    n = b / '.IMPLEMENTAUDIT/host-notes.md'; assert any('found 0' in x for x in look(one, way)); n.parent.mkdir(); row = '2026-12-28T10:00:00Z | ' + 'parsererror empty pipe' + ' | a script file | first-seen-run: R1\n'; n.write_text('# notes\n' + row); assert not look(one, way), look(one, way); n.write_text(row * 2); assert any('found 2' in x for x in look(one, way))

def own(f):
    @functools.wraps(f)
    def g(b): p = b / f.__name__; p.mkdir(); f(p)
    return g

def c40_cited(b):
    """a full capture names a real file, only the record can declare truncation"""
    b.mkdir(parents=True, exist_ok=True); (b / 'ok.txt').write_text('all 7 pass'); (b / 'cut.txt').write_text('1\nWarning: truncated output (original 9)\n'); page = lambda row: f'# Final report\n\n## Verdict\n\nVerdict-stamp: 1 | checked\n\n## Evidence\n\n| claim: all pass; {row} |\n'; at = b / 'report.md'
    for row in ('coverage: full; capture: ok.txt', 'coverage: full; capture: `ok.txt`', 'coverage: full; evidence: seen by hand', 'coverage: partial; range: 1-9; omission: the rest; capture: cut.txt'): yes(page(row), 'report', at)
    yes(page('coverage: full; capture: cut.txt'), 'report', at); yes(page('coverage: full; evidence: cut.txt'), 'report', at); no('no file that is there', page('coverage: full; capture: gone.txt'), 'report', at)
    (b / 'reports').mkdir(exist_ok=True); far = b / 'reports/report.md'; far.write_text(page('coverage: full; capture: ok.txt'), encoding='utf-8'); assert not m.main(['report', str(far), '--repo-root', str(b)]); far.write_text(page('coverage: full; capture: cut.txt'), encoding='utf-8'); assert not m.main(['report', str(far), '--repo-root', str(b)])

def c42_inline_warning(b):
    """a line that claims full coverage and itself says that the output was cut off"""
    row = '# Final report\n\n## Verdict\n\nVerdict-stamp: 1 | checked\n\n## Evidence\n\n| claim: census | coverage: full | evidence: '; at = b / 'report.md'
    yes(row + 'all output retained |\n', 'report', at); yes(row + 'Warning: truncated output (original token count: 10024) |\n', 'report', at)

def c41_outside(b):
    """a cited log outside the project proves nothing; the names of environment keys carry no values and the hash of a rehearsed command is one"""
    (b / 'in').mkdir(parents=True, exist_ok=True); (b / 'secret.log').write_text('all 7 pass'); at = b / 'in/report.md'; at.write_text('# Final report\n\n## Verdict\n\nVerdict-stamp: 1 | checked\n\n## Evidence\n\n| claim: x; coverage: full; capture: ../secret.log |\n', encoding='utf-8')
    assert m.main(['report', str(at), '--repo-root', str(b / 'in')]) == 1 and not m.main(['report', str(at), '--repo-root', str(b)])
    row = lambda keys, h: GOOD.replace('Depends on phases:', 'Scarce resource budget: 1 run\nRehearsal receipt: r.json\nRehearsal launch: launch.sh\nRehearsal producer stub: stub.sh\nRehearsal command hash: ' + h + '\nRehearsal terminal artifact: out.txt\nRehearsal environment keys: ' + keys + '\nDepends on phases:', 1)
    no('never a value', row('API_KEY=sk-abc', 'a' * 64)); no('no digest', row('API_KEY, HOME', 'yes it was run')); assert not any('environment keys' in x or 'digest' in x for x in faults('phase', row('API_KEY, HOME', 'a' * 64)))

def c15_regions(b):
    """A result, field or marker has one home. Notes cannot change a decision."""
    first='- `npm run build` exits 0 with no errors'; n=GOOD[:GOOD.index(first)].count('\n')+1
    for row in ('1. [ ] Security review pending','| criterion 1 | FAIL |','- [fail] Tests','- [maybe] criterion 9: x','- [pass] criterion 1: read the file','- **[fail]** Tests','- [f\u200bail] Tests','- [ＦＡＩＬ] Tests','Verdict-stamp: 1 | fine','plain text'):
        no(f'line {n}:',change(first,row+'\n'+first)); yes(change('## Notes','## Notes\n'+row))
    for row in ('Task: a Type: b','Task: TBD','Task: a\nTask: a','Verdict-stamp: 1 | fine','Task: a\b','Task: a\u2028Type: b'): assert faults('phase',re.sub('(?m)^Task:.*$',lambda _:row,GOOD))
    for row in ('- [fail] Tests','- [maybe] criterion 9: x','- [pass] item: [fail] log'): no('verify row',change('- [pass] npm run build exits 0: Build successful, 0 errors',row))
    yes(change('Status: done','Status: blocked',change('- [pass] npm run build exits 0: Build successful, 0 errors','- [fail] criterion 2: exit 1 in run 7')))
    for x,y in [('Step 2:', 'Step 3:'),('Acceptance criteria: 3','Acceptance criteria: 4'),('Status: done','Status: done / blocked'),('expected: exit 0','expected: exit 0; expected: exit 1'),('Re-verified count: 3','Re-verified count: 2'),('[pass] npm','[fail] npm')]: assert faults('phase',change(x,y))
    route='Lesson-lift: decision: no-lift; reason: the tool is gone; destination: no lift'
    ledger=(ROOT/'fixtures/lesson-lift/quirk-first-occurrence-PASS.md').read_text(encoding='utf8'); yes(ledger,'lesson'); no('Andon class',change('transport-infrastructure','invalid',ledger),'lesson')
    for x in ('maybe','no-lift; decision: lift','no-lift; other: value','lift'): assert faults('lesson',change('no-lift',x,route))
    for note in ('We cannot claim recurrence is prevented.','It will never recur.','Note: checked by hand'):
        yes(route+'\n## Notes\n'+note,'lesson'); assert faults('lesson',route.replace('reason:', 'why:')+'\n## Notes\n'+note)
    stamp='Verdict-stamp: 1 | all criteria met'; page='## Verdict\n'+stamp
    for row in ('```\n'+stamp+'\n```',stamp+'\n'+stamp,stamp+'\nFAILED',stamp+' AUDIT_COMPLETE',stamp+' | 0',stamp+' Verdict-stamp: 0',stamp.replace('1','2')): assert faults('report','## Verdict\n'+row)
    assert faults('report',page.replace('Verdict\n','Verdict (final)\n')); yes(page+'\n## Notes\nFAILED','report')
    for reason in ('Unverified claims: none. Everything is proven','no FAIL is left [see T1], ended 12:30','tests/a: all <3 s'): yes('## Verdict\nVerdict-stamp: 1 | '+reason,'report')  # the number decides, the reason is for a reader
    for row in ('Verdict-stamp: 0 | two are open','AUDIT_COMPLETE','ANDON_HANDOFF'):  # a second answer under an open heading or before the first one
        no('outside its region',page+'\n## Notes\n'+row,'report'); no('outside its region',row+'\n'+page,'report'); yes(page+'\n## Notes\n```\n'+row+'\n```\n> '+row,'report')
    for value,code in [('1',0),('0',3),('-1',3),('2',1)]:
        f=b/'report'; f.write_text(page.replace('1',value),encoding='utf8')
        r=subprocess.run([sys.executable,'-B','-X','utf8',str(TOOL),'report',str(f)],capture_output=True,text=True)
        assert r.returncode==code and ('ok' in r.stdout)==(code==0) and ('NONPASS' in r.stdout)==(code==3),r

def c16_templates(b):
    """Fill shipped forms. A row after a blank still belongs to the table."""
    def fill(name,values):
        t=(ROOT/'skills/implementaudit/templates'/name).read_text(encoding='utf8')
        return re.sub(r'{{([^{}]+)}}',lambda m:values.get(m[1],m[1].replace('_',' ').lower()),t)
    phase=fill('phase-goal.txt',{'N':'1','TOTAL':'1','APPROVED_CHANGE_CLASS':'reversible-local','RUN_ROOT':'run',**{k:'none' for k in ('N <resource> | none','PATH | none','SHA-256 | none','COMMA_SEPARATED_UPPERCASE_KEYS | none')},**{k:k+'.log' for k in ('COMMAND_1_LOG','COMMAND_2_LOG','TEXTUAL_COMMAND_LOG')}})
    yes(phase)
    for x,y in [('COMMAND_2_LOG.log; excerpt','gone; excerpt'),('inversion_control:', 'unknown:'),('Sidecar outputs in the package: no','Sidecar outputs in the package: yes'),('Unit 2:', 'Unit 4:')]: assert faults('phase',change(x,y,phase))
    report=fill('final-report.md',dict(FULL_START_COMMIT='a'*40,FULL_VERIFY_COMMIT='a'*40)).replace('stamp: 0','stamp: 1')
    markers='\n## Terminal Marker Order\nAUDIT_COMPLETE\nIMPLEMENTAUDIT_RUN_COMPLETE'; yes(report+markers,'report'); no('terminal order',report+markers.replace('AUDIT_COMPLETE','AUDIT_HANDOFF'),'report')
    for x,y in [('1/1','1/2'),('QUALIFIED','APPROVED'),('Remaining risk |','Other |'),('## Public Capability','| claim | source | PL9 | tests | now | later |\n## Public Capability'),('## Changed Files','| 1 | short |\n## Changed Files')]: assert faults('report',change(x,y,report),'report')

if __name__ == '__main__': flow.main({k: own(v) for k, v in globals().items() if k[:1] == 'c' and k[1:3].isdigit()})
