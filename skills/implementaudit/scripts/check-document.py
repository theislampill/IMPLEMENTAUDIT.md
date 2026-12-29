"""Checks a document before anybody builds on it. It judges the form, never whether the content is true, and gives no permission.

python -I -B -X utf8 <skill>/scripts/check-document.py KIND FILE [--repo-root DIR] [--state-file FILE]
  phase    the plan of one piece of work: header, steps, scope, STOP conditions, commands, evidence, numbers (templates/phase-goal.txt)
  spec     an audit spec: classification, owner, scope, criteria, way back, evidence plan
  report   a closing report: it has one verdict, and that is no negative one (templates/final-report.md)
  impact   what a changed requirement touches (templates/respec-impact-set.md)
  lesson   a closing record with a lesson: one decision with a reason, no promise that it never happens again, and an error of
           the computer or a tool that came twice has a written way round. The errors stand in the "## Andon log" of the file,
           or in --state-file: a ledger, or the state.json of a run

One reader for all kinds: what stands in a code block, a comment or a quotation is an example and never counts, a block that is
not closed is refused, and a value that only looks filled (placeholder, invisible signs, bare markup) counts as empty.
Exit 0: in order, warnings possible. 1: refused, every fault is named. 2: the file cannot be read.
"""
import argparse, html, json, os, pathlib, re, stat, sys, unicodedata

BLANK = {'\u115f', '\u1160', '\u2800', '\u3164', '\uffa0'}  # signs without a picture that count as letters or symbols
HOLE = re.compile(r'\{\{\s*(?:[A-Z][^{}]*|\.\.\.)\}\}')  # a place of a template that nobody filled in
PLACE = re.compile(r'\{\{|(?i:(?:tbd|fixme|xxx)\b|(?:todo|placeholder)\s*(?:[:(-]|$)|(?:n/a|\.\.\.|…)$)')


def read(path):
    """The text of an ordinary file of bearable size."""
    x = path.stat()
    if not stat.S_ISREG(x.st_mode): raise ValueError('that is no ordinary file')
    if x.st_size > 2_000_000: raise ValueError('larger than 2 MB, that is no document of this kind')
    return path.read_text(encoding='utf-8-sig')


class Faults(list):
    """All faults of a document, so that one look is enough."""
    def __init__(s): super().__init__(); s.warnings = []
    def __call__(s, text): s.append(text) if text not in s else None
    def warn(s, text): s.warnings.append(text)


def clean(v):
    """The text as an eye sees it: no invisible signs, one kind of space, ordinary letters."""
    v = unicodedata.normalize('NFKC', html.unescape(v))
    return ''.join(' ' if unicodedata.category(c) == 'Zs' else c for c in v if unicodedata.category(c) != 'Cf' and c not in BLANK)


def filled(v):
    """Says something, and all of it: more than markup, a checkbox or a placeholder."""
    return begun(v) and not HOLE.search(clean(v))


def begun(v):
    """Says something. A gap further on is a fault of its own and no reason to overlook the line."""
    v = re.sub(r'^\s*\[[ xX]?\]\s*', '', clean(v or '')); v = re.sub(r'<[^<>]*>', '', v).strip(' \t`*_~"\'')
    return any(c.isalnum() for c in v) and not PLACE.match(v)


def live(text, bad):
    """The lines that say something themselves. Lines of examples stay as empty lines, so that numbers of lines still fit."""
    text = text.replace('\r\n', '\n'); out, fence, after, inside = [], None, True, []  # inside: where the text of each open list point begins
    # a comment ends where it ends, also over several lines; inside a code block it is only text, so both are read in one pass
    note = False
    for n, line in enumerate(text.split('\n'), 1):
        if fence:
            if re.fullmatch(rf'[\s>]*{re.escape(fence[0])}{{{len(fence)},}}\s*', line): fence = None
            out.append(''); continue
        if note:
            if '-->' not in line: out.append(''); continue
            line = line.split('-->', 1)[1]; note = False
        line = re.sub(r'<!--.*?-->', '', line)
        if '<!--' in line: line = line.split('<!--', 1)[0]; note, start = True, n
        if m := re.match(r'(?:\s|>|(?:[-*+]|\d+[.)])\s)*(`{3,}|~{3,})(?!.*`)', line): fence, start = m[1], n; out.append(''); continue
        if re.match(r'\s{0,3}>', line): out.append(''); continue
        if line.strip():
            wide = line.expandtabs(4); at = len(wide) - len(wide.lstrip()); point = re.match(r'\s*(?:[-*+]|\d+[.)])\s+(?=\S)', wide)
            if after or point: inside = [i for i in inside if i <= at]
            if after and at >= (inside[-1] if inside else 0) + 4: out.append(''); continue
            if point: inside.append(point.end())
            after = False
        else: after = True
        out.append(line)
    if fence or note: bad(f'line {start}: this {"code block" if fence else "comment"} is never closed, so nobody can say what counts')
    return out


class Doc:
    def __init__(s, text, bad): s.bad, s.lines = bad, live(text, bad); s.text = '\n'.join(s.lines)
    def section(s, name):
        """Lines below the heading of this name up to the next one of the same rank, or to a rule with the markers of a phase below it."""
        at = [i for i, x in enumerate(s.lines) if re.match(rf'##\s+(?:[\d.]+\s+)?{name}\s*(?:[/:(\u2013\u2014-].*|in transcript|#*\s*)$', clean(x), re.I)]
        if not at: return None
        if len(at) > 1: s.bad(f'the heading "## {name}" stands there {len(at)} times, so nobody can say which one counts')
        for end in range(at[0] + 1, len(s.lines)):
            if re.match(r'##?\s', s.lines[end]) or re.match(r'---\s*$', s.lines[end]) and next((x for x in s.lines[end + 1:] if x.strip()), '').startswith(MARKERS): return s.lines[at[0] + 1:end]
        return s.lines[at[0] + 1:]
    def items(s, name):
        """The points of a list, each with the lines that belong to it."""
        out, on = [], False
        for x in s.section(name) or []:
            if m := re.match(r'\s*[-*+]\s+(.*)', x): out.append(m[1].strip()); on = True
            elif x.strip() and on and x[:1].isspace(): out[-1] += ' ' + x.strip()
            elif x.strip(): on = False
        return [clean(x) for x in out]
    def field(s, name):
        """The one value of "Name: value" at the beginning of a line."""
        v = [m[1].strip() for x in s.lines if (m := re.match(rf'{name}:(.*)', clean(x), re.I))]
        if len(v) > 1: s.bad(f'duplicate field: {name}')
        return v[0] if v else None


def number(v):
    """12, 0012 and 1,000 are numbers, everything else is none."""
    v = clean(v).strip(); return int(v.replace(',', '')) if re.fullmatch(r'\d+|\d{1,3}(,\d{3})+', v, re.A) else None


MARKERS = ('IMPLEMENTAUDIT_PHASE_START', 'IMPLEMENTAUDIT_PHASE_VERIFY', 'AGENTS_UPDATE_DECISION', 'CONTINUITY_DECISION', 'IMPLEMENTAUDIT_PHASE_DONE')
EXPECTED = r'\b(expected|expects|exit 0|passes|pass|no errors|outputs?)\b'
FEW = lambda v: '; '.join(v[:3])


def phase(d, bad):
    for m in MARKERS:
        if not re.search(rf'\b{m}\b', d.text): bad(f'missing marker: {m}')
    for f in ('Run root', 'Baseline ref', 'Owner/source', 'Task', 'Type', 'Depends on phases'):
        v = d.field(f)
        if v is None: bad(f'missing field: {f}:')
        elif not filled(v): bad(f'field {f}: is not filled')
    if 'markdown fallback:' not in d.text.casefold(): bad('missing literal field `Markdown fallback:` (any value)')
    for x in ('Work', 'Current state excerpts', 'Acceptance criteria', 'Mandatory commands', 'Evidence required', 'Rollback', 'Maintenance notes'):
        if d.section(x) is None: bad(f'missing section: ## {x}')
    need = lambda name, sample: [x for x in d.items(name) if begun(x) and not re.search(sample, x, re.I)]
    for name, sample in (('Acceptance criteria', r'criterion \d'), ('Mandatory commands', r'command \d'), ('Evidence required', r'evidence \d'), ('Current state excerpts', r'^current state'), ('Maintenance notes', r'^maintenance note')):
        if d.section(name) is not None and not need(name, sample): bad(f'## {name} needs at least one non-placeholder `- ` list item')
    steps = [x for x in d.items('Implementation steps') if begun(x) and not re.search(r'step \d+ title', x, re.I)]; new = d.section('Implementation steps') is not None
    units(d, new, bad); reconstruct(d, new, steps, bad)
    if x := [y for y in d.lines if HOLE.search(clean(y))]: bad('a place of the template is not filled in: ' + FEW(x))
    rows = need('Mandatory commands', r'command \d')
    if rows: commands(rows, bad)
    for x in d.items('Evidence required'): census(x, bad)
    budget = d.field('Scarce resource budget')
    if budget and filled(budget) and clean(budget).casefold() != 'none':
        for f in ('Rehearsal receipt', 'Rehearsal launch', 'Rehearsal producer stub', 'Rehearsal command hash', 'Rehearsal terminal artifact', 'Rehearsal environment keys'):
            v = d.field(f)
            if not filled(v) or clean(v).casefold() == 'none': bad(f'a budget that is not none requires {f}:')
        if x := [y for y in re.split(r'[\s,;]+', clean(d.field('Rehearsal environment keys') or '')) if y and not re.fullmatch(r'[A-Za-z_]\w*', y)]: bad('Rehearsal environment keys: names only, never a value' + ('' if any('=' in y for y in x) else ': ' + ' '.join(x)))
        if filled(v := d.field('Rehearsal command hash')) and not re.search(r'\b[0-9a-f]{40,64}\b', clean(v), re.I): bad('Rehearsal command hash: no digest of the command')


def units(d, new, bad):
    ind, cls = d.field('unit_independence'), d.field('change_class'); n = sum(bool(re.match(r'Unit\s+\d+\s*:', x, re.I)) for x in d.items('Work'))
    if bool(ind) != bool(cls): return bad('unit_independence and change_class must be declared together')
    if not ind:
        if n >= 3: (bad if new else bad.warn)('3+ declared units require unit_independence and change_class' if new else 'WARNING legacy spec: 3+ unit declarations lack unit_independence and change_class')
        return
    if not re.fullmatch(r'independent|ordered\([^()]+\)', ind) or ind != 'independent' and not filled(ind[8:-1]): bad('unit_independence must be independent or ordered(<reason>)')
    if cls not in ('reversible-local', 'reversible-local-multi', 'reversible-deployed', 'irreversible-local', 'irreversible-external', 'unknown'): bad('invalid change_class')
    if cls.startswith('reversible-local') and re.search(r'\b(publish|release|deploy|docker\s+push|kubectl\s+apply|terraform\s+apply)\b', re.sub(r'\b(?:check|verify|validate|test|build)-[\w.-]+', '', '\n'.join(d.section('Mandatory commands') or [])), re.I): bad('reversible-local cannot authorize external mutation commands')
    if cls in ('irreversible-external', 'unknown') and re.search(r'\b(per\s+batch|amortiz\w*)\b', d.text, re.I): bad('irreversible-external keeps full ceremony per unit')


def reconstruct(d, new, steps, bad):
    """Somebody who knows nothing but this file can do the work."""
    vague = [x for x in d.items('Work') + d.items('Implementation steps') if re.search(r'update the relevant files?|make it work|fix things|as needed\b|handle (it )?appropriately|the relevant modules?\b', x, re.I)]
    if vague: bad('vague step language is not executable by a fresh executor; name exact files/symbols and the precise change: ' + FEW(vague))
    if not new: return bad.warn('WARNING legacy spec: no ordered `## Implementation steps` section, see templates/phase-goal.txt')
    if not steps: bad('## Implementation steps needs at least one non-placeholder step item')
    path = r'[\w-]+[./][\w./\\-]+'
    if x := [s for s in steps if not (m := re.search(r'target:\s*([^;]*)', s, re.I)) or not filled(m[1]) or not re.search(r'`[^`]+`|' + path, m[1])]: bad('each implementation step names its exact target (file path, plus symbol when symbol precision is material): ' + FEW(x))
    if x := [s for s in steps if not (m := re.search(r'verify:\s*([^;]*)', s, re.I)) or not filled(m[1]) or not re.search(EXPECTED, s, re.I)]: bad('each implementation step carries its own verify: command with expected success shape: ' + FEW(x))
    if d.section('Scope boundaries') is None or not filled(d.field('Out of scope')): bad('new-format spec requires ## Scope boundaries with an `Out of scope:` line')
    stops = [x for x in d.items('STOP conditions') if begun(x) and not re.search('stop_condition', x, re.I)]
    if not stops: bad('new-format spec requires ## STOP conditions with at least one non-placeholder item')
    elif not any(re.search(r'`[^`]+`|' + path, x) for x in stops): bad('boilerplate STOP conditions do not reflect this phase\'s actual risks; tie at least one STOP to a concrete file, command, marker, or assumption of this phase')


FIELDS = ('claim', 'coverage', 'capture', 'range', 'omission', 'population_definition', 'population_size', 'examined_count', 'enumeration_source')
CENSUS = FIELDS[5:]


def fields(row, bad):
    """"name: value" between semicolons. Near misses are refused, not overlooked."""
    out = {}
    for part in row.split(';'):
        m = re.match(r'\s*([A-Za-z][A-Za-z0-9_ -]*?)(\s*)([:=])\s*(.*)$', part)
        if not m or (k := re.sub(r'[-\s]+', '_', m[1].casefold())) not in FIELDS: continue
        if m[3] != ':' or m[2] or m[1].casefold() != k: bad(f'malformed evidence field `{m[1]}{m[2]}{m[3]}`; use `{k}: <value>`')
        elif k in out: bad(f'duplicate evidence field `{k}:` in row: {row}')
        else: out[k] = m[4].strip()
    c = out.get('coverage', '').casefold()
    if 'coverage' in out and c not in ('full', 'partial'): bad('invalid coverage tag (allowed: full / partial): ' + row)
    if c == 'partial' and not all(filled(out.get(k)) for k in ('range', 'omission')): bad('`coverage: partial` requires explicit `range:` and `omission:`: ' + row)
    if c == 'full' and re.search(r'warning:\s*truncated output', row, re.I): bad('truncation marker contradicts `coverage: full`: ' + row)
    return out


def commands(rows, bad):
    if x := [r for r in rows if not re.search(EXPECTED + r'|last ~?10 lines', r, re.I)]: bad('## Mandatory commands items must include expected success shape; missing: ' + FEW(x))
    tag = lambda r: re.findall(r'property:\s*([\w-]*)', r, re.I); known = ('structural', 'behavioral', 'provenance')
    if x := [r for r in rows if any(t.casefold() not in known for t in tag(r))]: bad('invalid evidence property tag (allowed: structural / behavioral / provenance; authorization is a separate gate, not a property): ' + FEW(x))
    tagged = [r for r in rows if tag(r)]
    if tagged and len(tagged) < len(rows): bad('## Mandatory commands mixes tagged and untagged items; untagged: ' + FEW([r for r in rows if not tag(r)]))
    if not tagged: bad.warn('WARNING legacy spec: mandatory commands carry no `property:` evidence tags (structural / behavioral / provenance)')
    if x := [r for r in tagged if not (m := re.search(r'scope:\s*([^;]*)', r, re.I)) or not filled(m[1])]: bad('property-tagged command lacks `scope:` (the plain-language statement of what this check actually tests): ' + FEW(x))
    got = [(r, fields(r, bad)) for r in rows]; covered = [(r, f) for r, f in got if 'coverage' in f]
    if covered and len(covered) < len(got): bad('## Mandatory commands mixes coverage-tagged and untagged items; untagged: ' + FEW([r for r, f in got if 'coverage' not in f]))
    if not covered: bad.warn('WARNING legacy coverage bank: mandatory commands carry no `coverage: full|partial`')
    for r, f in covered: captured(r, f, bad)
    acts = [r for r in tagged if 'behavioral' in [t.casefold() for t in tag(r)]]; kind = lambda r: [v.casefold() for v in re.findall(r'acceptance:\s*([^\s;]*)', r, re.I)]
    if x := [r for r in acts if any(v not in ('free-text', 'non-textual') for v in kind(r))]: bad('bad `acceptance:`: ' + FEW(x))
    if any(kind(r) for r in acts) and (x := [r for r in acts if not kind(r)]): bad('missing `acceptance:`: ' + FEW(x))
    if acts and not any(kind(r) for r in acts): bad.warn('WARNING legacy acceptance bank')
    for k in ('paraphrase_control', 'inversion_control', 'forbidden_instruction_phrases'):
        if x := [r for r in acts if 'free-text' in kind(r) and not filled((re.search(rf'(?:^|;)\s*{k}:\s*([^;]*)', r, re.I) or ['', ''])[1])]: bad(f'missing `{k}:`: ' + FEW(x))


def captured(row, f, bad):
    """The whole output goes into the named file and the exit code of the checked program survives."""
    cmd = row.split(' — ', 1)[0]; want = f.get('capture', '').strip('\'"')
    if not filled(want): return bad('coverage-tagged mandatory command lacks a concrete `capture:` file: ' + row)
    if re.search(r'(?<!\S)\*>\s*\S+', cmd): return bad('PowerShell `*>` requires explicit shell context; use the cross-shell `> capture 2>&1` form in phase rows: ' + row)
    hits = [m for m in re.finditer(r'(?<!\S)(1?>|&>)[ \t]*(?!&\d)([^;\s]+)|(?<!\S)tee[ \t]+([^;|\s]+)', cmd, re.I) if (m[2] or m[3]).strip('\'"') == want]
    if not hits: return bad('`coverage: full` requires whole capture; add whole-output capture redirection to the declared `capture:` file: ' + row)
    pipes = list(re.finditer(r'(?<!\|)\|(?!\|)', cmd)); cut = re.search(r'\|\s*(?:tail|head|Select-Object)\b|(?:^|[;&]\s*)(?:tail|head)\b|(?:^|\s)-Tail\s+\d+\b|Select-Object\s+-Last\b', cmd, re.I)
    if cut and pipes and not any(m.start() < cut.start() for m in hits): return bad('whole capture must write the declared file before the truncating stage: ' + row)
    if not any(m[1] == '&>' or m[1] and re.match(r'\s+2>&1(?=\s|;|\||$)', cmd[m.end():]) or m[3] and re.search(r'2>&1\s*\|\s*$', cmd[:m.start()]) for m in hits): return bad('whole capture must preserve both stdout and stderr in the declared file: ' + row)
    kept = r';\s*(?:exit\s+["\']?\$\{PIPESTATUS\[0\]\}["\']?|(\w+)\s*=\s*\$\{PIPESTATUS\[0\]\}\s*;\s*exit\s+["\']?\$\{?\1\}?["\']?)'
    if pipes and not re.search(r'set\s+-[a-z]*o\s+pipefail', cmd[:pipes[0].start()], re.I) and not ((m := re.search(kept, cmd[pipes[-1].end():])) and ';' not in cmd[pipes[-1].end():][:m.start()]): return bad('preserve producer exit authority: enable `set -o pipefail` before the first pipe or immediately preserve `${PIPESTATUS[0]}` as the exit verdict: ' + row)
    one = re.sub(kept + r'\s*$', '', re.sub(r'^set\s+-[a-z]*o\s+pipefail\s*;\s*', '', cmd.strip(), flags=re.I))
    if re.search(r'(?<![>&])&(?![>&])|;|&&|\|\|', one): return bad('a coverage-full row permits one verification producer, optional leading pipefail setup, and immediate PIPESTATUS exit propagation only: ' + row)
    if cut and not pipes: return bad('mandatory command captures only a tail/head window instead of whole output: ' + row)
    if f['coverage'].casefold() == 'partial': bad('mandatory commands require `coverage: full`; partial capture is diagnostic only: ' + row)


ENUMERATES = r'(?:git\s+(?:ls-tree|ls-files)\b|rg\s+--files\b|find\b|fd\b|os\.walk\s*\(|(?:pathlib\.)?path\s*\(.+\)\.(?:glob|rglob)\s*\(|glob(?:\.glob)?\s*\(|gh\s+\S+\s+list\b|get-childitem\b)'


def census(row, bad):
    """Who says "all" names the whole set, how it was counted, and that all of it was looked at."""
    f = fields(row, bad); claim = f.get('claim', '')
    rest = re.sub(r'(?:^|(?<=[,;.!?]))\s*(?:with\s+)?all\s+(?:other|remaining)\s+(?:mappings|members|records|items|cases|rows|files|inputs|results)\s+(?:(?:are|remain)\s+)?(?:unresolved|unexamined|unknown)(?=\s*[.!?]?\s*$)', '', claim, flags=re.I)
    whole = bool(re.search(r'\b(?:all|every|complete|no\s+remaining|none\s+remaining)\b', rest, re.I) or any(number(a) is not None and number(a) == number(b) for a, b in re.findall(r'(?<![\d,.])(\d[\d,]*)\s*(?:of|/)\s*(\d[\d,]*)(?![\d.])', claim)))
    if not any(k in f for k in CENSUS):
        if whole: bad('census claim requires non-placeholder `population_definition:`, `population_size:`, `examined_count:`, and `enumeration_source:` on the same evidence row')
        return
    if x := [k for k in CENSUS if not filled(f.get(k))]: return bad('census field group is incomplete; missing: ' + ', '.join(x))
    full = f.get('coverage', '').casefold()
    if not full or not filled(f.get('capture')): return bad('census claim requires `coverage: full` and a concrete `capture:`' if whole else 'census field group requires `coverage: full|partial` and a concrete `capture:`')
    if whole and full != 'full': return bad('census claim requires `coverage: full`; partial capture cannot establish a complete denominator')
    size, seen = number(f['population_size']), number(f['examined_count'])
    if size is None or seen is None: return bad('census `population_size:` and `examined_count:` must be integers')
    if size < 1: return bad('census counts must use population_size >= 1 and examined_count >= 0')
    if seen > size: return bad('census claim is invalid when examined_count > population_size')
    if whole and seen < size: return bad('census claim is invalid when examined_count < population_size; rewrite it as an honest M-of-N claim')
    src = f['enumeration_source'].strip()
    if m := re.fullmatch(r'command\((.*)\)', src, re.I): src = m[1].strip()
    if m := re.fullmatch(r'`(.*)`', src): src = m[1].strip()
    if re.search(r'(?<!\|)\|(?!\|)|(?:^|\s)-Tail\s+\d+\b|Select-Object\s+-Last\b', src, re.I): return bad('census enumeration_source cannot truncate or pipe the enumerated set')
    if re.search(r'(?:^|\s)(?:--max-results|--max-count|-m)(?:=|\s)|(?:^|\s)-quit(?:\s|$)', src, re.I): return bad('census enumeration_source contains a native result limit')
    if re.match(r'gh\s+\S+\s+list\b', src, re.I):
        m = re.search(r'(?:^|\s)--limit(?:=|\s+)(\d+)\b', src, re.I)
        if not m: return bad('gh list census requires an explicit --limit above the declared population')
        if int(m[1]) <= size: return bad('gh list --limit must be strictly greater than population_size')
    if m := re.fullmatch(r'explicit[- ]list\s*(?:\((.*)\)|\[(.*)\]|:\s*(.+))', src, re.I):
        who = [x.strip() for x in next(g for g in m.groups() if g is not None).split(',')]
        if not all(filled(x) for x in who): return bad('census explicit list contains an empty member')
        if len(set(who)) < len(who): return bad('census explicit list contains duplicate members')
        if len(who) != size: bad('census enumerated member count does not match population_size')
    elif not re.match(ENUMERATES, src, re.I): bad('census `enumeration_source:` must name a mechanical command or explicit list')


def spec(d, bad):
    t = '\n'.join(x for x in map(clean, d.lines) if ':' not in x or not PLACE.match(x.split(':', 1)[1].strip(' *_`')))  # "Scope: TBD" names no scope
    for label, p in (('classification', r'classification:\s*(greenfield|brownfield|mixed)|task classification'), ('owner/source', 'owner/source|owner source'), ('scope', 'scope'), ('non-scope', 'non-scope|out of scope'), ('constraints/invariants', 'constraints|invariants'),
                     ('acceptance criteria', 'acceptance criteria'), ('rollback/removal path', 'rollback|removal path'), ('evidence plan', 'evidence plan'), ('generated artifact plan', 'generated artifact|generated[- ]surface'), ('Graphify sidecar status', 'graphify'),
                     ('ActiveGraph sidecar status', 'activegraph'), ('release/provenance gate status', 'release/provenance|release gate|provenance gate')):
        if not re.search(p, t, re.I): bad(f'missing {label}')
    if re.search(r'generic autonomous\s+build runner|one paste\s+and done|plan and\s+ship anything', t, re.I): bad('contains generic-runner framing')


def impact(d, bad):
    if not d.text.strip().startswith('IMPLEMENTAUDIT_RESPEC_IMPACT_SET\n'): bad('missing IMPLEMENTAUDIT_RESPEC_IMPACT_SET marker')
    v = {}
    for k in ('Change', 'Declared by', 'Population size', 'Enumeration method', 'Literal count', 'Stem/dirname additional count', 'Literal carriers', 'Stem/dirname additional carriers', 'Replacement', 'Replacement path'):
        v[k] = d.field(k)
        if not filled(v[k]): bad(f'{k} must occur exactly once with a value')
    if len(bad): return
    size, lit, stem = (number(v[k]) for k in ('Population size', 'Literal count', 'Stem/dirname additional count'))
    if None in (size, lit, stem): return bad('population and enumeration counts must be integers')
    if size < 1: bad('population must be positive')
    if v['Enumeration method'] != 'literal + stem/dirname': bad('Enumeration method must be literal + stem/dirname')
    got = []
    for k, n in (('Literal carriers', lit), ('Stem/dirname additional carriers', stem)):
        x = [] if v[k] == 'none' else [i.strip() for i in v[k].split(',')]
        if len(x) != n or not all(filled(i) for i in x): bad(f'{k}: {len(x)} named, but the count says {n}')
        got += x
    if len(got) != len(set(got)): bad('a carrier is named twice: the second method lists only additions')
    if lit + stem != size: bad('two-method counts do not reconcile to Population size')
    def table(head):
        """The rows below one table head, up to the first line that is no row."""
        at = next((i for i, x in enumerate(d.lines) if [c.strip() for c in x.strip().strip('|').split('|')] == head), None)
        if at is None: return bad('missing table header: | ' + ' | '.join(head) + ' |') or []
        rows = []
        for x in d.lines[at + 1:]:
            if not x.startswith('|'): break
            c = [i.strip() for i in x.strip().strip('|').split('|')]
            if not all(re.fullmatch(r':?-+:?', i) for i in c): rows.append(c)
        for n, c in enumerate(rows, 1):
            if len(c) != 5 or c[0] != str(n) or not all(filled(i) for i in c[1:3]): bad(f'row {n} below "{head[1]}" needs five cells, its number, and filled second and third cells')
        return [c for c in rows if len(c) == 5]
    rows = table(['#', 'Carrier', 'Kind', 'Status', 'Evidence'])
    if len(rows) != size: bad(f'carrier row count {len(rows)} does not match Population size {size}')
    if len({c[1] for c in rows}) != len(rows): bad('duplicate carrier')
    if {c[1] for c in rows} != set(got): bad('two-method carrier union does not equal the carrier table')
    for _, name, _, status, proof in rows:
        m = re.fullmatch(r'applied|owner-assigned|out-of-scope\(([^)]+)\)|deferred\((?:deferred|transferred|owner-assigned|risk-accepted|validated-resolved):\s*([^)]+)\)', status)
        if not m or not all(filled(g) for g in m.groups() if g is not None): bad(f"carrier {name}: invalid or empty Status '{status}'")
        if not filled(proof) or proof == 'none': bad(f'carrier {name}: terminal Status requires Evidence')
    rows = table(['#', 'Invariant', 'Enforced by', 'Present in replacement?', 'Evidence'])
    if v['Replacement'] not in ('yes', 'no'): return bad('Replacement must be yes or no')
    if v['Replacement'] == 'no':
        if v['Replacement path'] != 'none': bad('Replacement path must be none when Replacement is no')
        if rows: bad('invariants carried forward need a replacement that can be read')
        return
    if not rows: bad('replacement requires at least one invariant carried forward')
    p = d.path.parent / v['Replacement path']
    if not p.is_file(): return bad(f"replacement file is not inspectable: {v['Replacement path']}")
    text = '\n'.join(live(read(p), bad))
    for _, name, _, there, proof in rows:
        mark = proof.removeprefix('contains:').strip() if proof.startswith('contains:') else ''
        if there != 'yes' or not filled(mark): bad(f'invariant {name}: replacement presence and Evidence `contains:<words>` are required')
        elif mark not in text: bad(f'invariant {name}: declared marker is absent from replacement')


TAG = re.compile(r'</?[a-z][^<>]*>', re.I)
LABEL = re.compile(r'(?:state one verdict|(?:\w+ )?(?:verdict|result|outcome|status|disposition|closure|conclusion)|overall)(?: \((?:final|[^()]*verdict)\))?')
NO = r'(?:fail|failed|blocked|unverified|unproven|rejected|unmet|no[ -]?go|not (?:proven|verified|tested|passed|done|ready|completed?|met|accepted|approved))'


def negative(v):
    """A verdict that says no. "Failures: none" and "fail-closed gate proven" do not."""
    if m := re.match(r'(failures?|failing|fails|incomplete|inconclusive)(?!-\w)\s*[:(-]+\s*(.*)$', v):
        none = r'(?:none|no failures|0(?: ?%)?' + (r'| ?0 ?(?:of|/) ?\d+(?: (?:tests?|checks?|cases?|files?|criteria))?' if m[1][0] == 'f' else '') + r')(?: (?:found|observed|remain|left))?\)?\.?(?:\s*;\s*(?:proven|verified)\.?)?'
        return not re.fullmatch(none, m[2].strip())
    return bool(re.match(NO + r'\b(?!-\w)', v) or re.fullmatch(r'(?:failures?|failing|fails|incomplete|inconclusive)', v.strip(' .!')))


def absent(row, bad):
    """Who says that something is impossible or missing has looked in two really different ways and tried to prove the opposite."""
    f = {}
    for part in row.split('|'):
        k, _, v = part.partition(':'); k = k.strip().casefold()
        if k in f: bad(f'blocker: {k}: comes twice')
        f[k] = v.strip()
    name = f['blocker']; need = lambda k, why: filled(f.get(k)) and f[k].casefold() != 'none' or bad(f'blocker {name}: {why} needs {k}:')
    need('blocked_scope', 'it'); need('unblocked_work', 'it') if f.get('unblocked_work', '').casefold() != 'none' else need('justification', 'unblocked_work: none')
    if f.get('terminal', '').casefold() == 'blocked-non-verdict': need('next_probe_or_abandon', 'blocked-non-verdict')
    if (says := f.get('negative-capability', 'false').casefold()) not in ('true', 'false'): bad(f'blocker {name}: negative-capability: is true or false')
    if says != 'true': return
    need('falsification_attempted', 'negative-capability'); ways = [x.strip().casefold() for x in f.get('probe_methods', '').split(',')]
    proof = [re.fullmatch(r'([^:;=]+)::([a-z0-9][a-z0-9-]*)=>(.+)', x.strip(), re.I) for x in f.get('probe_evidence', '').split(';')]
    if len(ways) < 2 or not all(map(filled, ways)) or not all(proof) or [m[1].strip().casefold() for m in proof] != ways or not all(filled(m[3]) and m[3].strip().casefold() != 'none' for m in proof): return bad(f'blocker {name}: negative-capability needs two or more probe_methods: and for each one `method::kind=>evidence` in probe_evidence:')
    for i, what in ((1, 'methods'), (2, 'kinds of method'), (3, 'evidence')):
        if len({clean(m[i]).strip().casefold() for m in proof}) < len(proof): bad(f'blocker {name}: the {what} are the same, that is one look and not two')


def cited(d, bad):
    """A saved log that a row cites as complete is opened: it has to be there and not cut off."""
    for row in d.lines:
        if not re.search(r'\bcoverage:\s*full\b', row, re.I): continue
        if re.search(r'warning:\s*truncated output', row, re.I): bad('`coverage: full`, but the same line says that the output was cut off')
        for name, f in re.findall(r'\b(capture|evidence):\s*(`[^`]+`|[^;|]+)', row, re.I):
            f = f.strip().strip('`'); there = cut = False
            for p in (pathlib.Path(d.path or '.').parent / f, getattr(d, 'root', pathlib.Path('.')) / f):  # beside the report, or from the top of the project
                try:
                    if '://' in f or not p.is_file() or p.is_symlink() or not any(p.resolve().is_relative_to(x.resolve()) for x in (pathlib.Path(d.path or '.').parent, getattr(d, 'root', pathlib.Path('.')))): continue
                    with open(p, 'rb') as h: there, cut = True, any(re.search(rb'warning:\s*truncated output', x, re.I) for x in h)
                    break
                except (OSError, ValueError): continue
            if name.casefold() == 'capture' and not there: bad(f'`capture:` names no file that is there: {f}')
            if cut: bad(f'`coverage: full`, but {f} says itself that it was cut off')


def report(d, bad):
    """The first line below "## Verdict" that says something is the verdict."""
    cited(d, bad)
    for x in d.lines:
        x = re.sub(r'[*`]|(?<![A-Za-z0-9])_|_(?![A-Za-z0-9])', '', re.sub(r'^[\s|]*(?:(?:[-*+]|\d+[.)])\s+)?', '', TAG.sub('', clean(x))))  # bold names are the same names
        if re.match('blocker:', x, re.I): absent(x, bad)
    if sum(bool(re.match(r'##\s+Verdict\s*$', clean(x), re.I)) for x in d.lines) != 1: return bad('a closing report has exactly one heading "## Verdict"')
    lines = [y for x in d.section('Verdict') for y in re.split(r'<br\s*/?>', x, flags=re.I)]; good = False
    for raw in lines:
        v = re.sub('[❌✗✘✖]', ' failed ', re.sub('[✅✔✓]', ' +++ ', TAG.sub('', raw))); v = re.sub(r'(?<=[^\W_])_(?=[^\W_])', ' ', re.sub(r'[\u2010-\u2015\u2212]', '-', clean(v)).casefold()); v = ' '.join(re.sub(r'[*_`#>~<|]', '', v).split())
        for _ in range(3):  # "Final verdict: 1. ..." has marks and a label in front
            v = re.sub(r'^(?:\W|\d+[.)] )+(?=\w)', '', v) if '+++' not in v else v
            if m := LABEL.match(v):
                rest = v[m.end():]
                if re.match(r'\s*(?:[:(-]|$)', rest): v = rest.lstrip(' :(-')
        if '+++' in v: good, v = True, v.replace('+++', '').strip(' :.-')
        if not any(c.isalnum() for c in v) or v.startswith('proven, proven with deferrals, blocked, or unverified'): continue
        if negative(v): bad(f'the report closes the work, but its verdict is "{raw.strip()[:160]}"')
        elif not filled(v) or '{{' in raw: bad('the verdict is not filled')
        return
    if not good: bad('there is no verdict below "## Verdict"')


def lesson(d, bad):
    """What was learned goes to exactly one place, and closing never promises that something cannot come back."""
    lines = [re.sub(r'^\W+', '', clean(x)) for x in d.lines]; flat = re.sub(r'(?<=\w)- (?=\w)', '-', ' '.join(' '.join(lines).split()))
    if re.search(r'recurrence[ _-]?prevented|prevented recurrence|will not recur|cannot recur|recurrence[^.]{0,60}\b(prevented|averted)\b|\bprevents\b[^.]{0,40}\brecurrence', flat, re.I): bad('closure claims recurrence prevented: prevention is future evidence, not a closure-time claim')
    marks = list(re.finditer(r'\blesson-\s?lift\W*:', flat, re.I)); start = sum(bool(re.match(r'lesson-lift\W*:', x, re.I)) for x in lines); parts = [flat[m.start():n] for m, n in zip(marks, [m.start() for m in marks[1:]] + [len(flat)])]; n = max(start, sum(bool(re.search(r'\bdecision\W*:', p, re.I)) for p in parts))
    if n > 1: bad(f'found {n} Lesson-lift records: one qualifying lesson produces exactly ONE canonical record')
    said = ' '.join(x for x in lines if not re.match('no-lift:', x, re.I))
    if not n and re.search(r'qualifying trigger:|recurrence|governing[ -]rule|repeated (manual )?workaround|high consequence|cross-project reuse|owner request', said, re.I): bad('qualifying lesson closed without a Lesson-lift routing record')
    if re.search(r'(no-lift|no lift)[^.]*\b(easy|cheap|trivial) to redo by hand', flat, re.I): bad("no-lift reason 'easy/cheap to redo by hand' is insufficient: record a substantive reason")
    rec = next((p for p in parts if re.search(r'\bdecision\W*:', p, re.I)), ''); has = lambda p: re.search(p, rec, re.I)
    if has(r'decision\W*: *no-lift') and not filled((has(r'\breason *[=:] *([^;]*)') or ['', ''])[1]): bad('no-lift decision with an empty reason: rejecting a lift requires a recorded reason')
    if has(r'destination: *(checker|deterministic test)'):
        if re.search(r'cited as countermeasure: *yes', flat, re.I) and has('enforcement state: *ADOPTED_UNENFORCED|mechanically active: *no'): bad('ADOPTED_UNENFORCED remediation cited as a countermeasure')
        if has(r'\bactive: *yes'):
            target = (has(r'\btarget: *([^ ;,]+)') or ['', ''])[1].strip('`')
            if not has('enforcement state: *ACTIVE'): bad('checker destination claims active without enforcement state ACTIVE')
            if not filled(target): bad('checker destination claims active but names no target file')
            elif not (p := (d.root / target).resolve()).is_relative_to(d.root.resolve()) or (d.root / target).is_symlink(): bad(f"target '{target}' lies outside the project or is a link")
            elif not p.is_file() or not p.stat().st_size: bad(f"claimed-vs-active mismatch: destination is a checker/test claimed active, but target '{target}' is missing/empty")
            if not has(r'red exercise: *[^;]+exit[ =:]+[1-9]'): bad('checker destination claims ACTIVE without a recorded red exercise (violating check must exit nonzero)')
    quirks(d, bad)


def signature(v):
    """The first word that names an error and six more, without places, numbers and times."""
    v = v.lower()
    for p in (r'\s+at\s+[\'"]?(?:[a-z]:[\\/]|/).*$', r'(\s+at\s+)?[a-z]:\\[^ )|,;]+', r'(\s+at\s+)?/([^ /|,;]+/)*[^ )|,;]+', r'\d{4}-\d\d-\d\d[t ]\d\d:\d\d:\d\d([.,]\d+)?(z|[+-]\d\d:\d\d)?', r'\b(pid|process|line|column|col)\s*[:=#]?\s*\d+\b', r':\d+(:\d+)?\b', r'\b[0-9a-f]{6,}\b'): v = re.sub(p, ' ', v)
    w = re.sub('[^a-z0-9]+', ' ', v.replace("'", '')).split(); at = next((i for i, x in enumerate(w) if x.endswith(('error', 'exception'))), None); return '' if at is None else ' '.join(w[at:at + 7])


def occurrences(d):
    """[(id, class, what happened, what was done)] from a run's state.json or from the Andon table of a ledger."""
    if d.state.suffix == '.json': return [(x['id'], x['class'], x['detail'], x['outcome']) for x in json.loads(read(d.state))['andon']]
    rows = [[c.strip() for c in x.strip().strip('|').split('|')] for x in (d if d.state == d.path else Doc(read(d.state), d.bad)).section('Andon log') or [] if x.lstrip().startswith('|')]
    return [(c[1], c[3], c[4], c[5]) for c in rows if len(c) >= 8]


def quirks(d, bad):
    """The same error of computer or tool for the second time: a way round is written down once for this computer, or it is said why not."""
    most = os.environ.get('IMPLEMENTAUDIT_QUIRK_THRESHOLD', '2')
    if most not in ('0', '2'): return bad('IMPLEMENTAUDIT_QUIRK_THRESHOLD must be 0 or 2')
    if most == '0': return
    seen = {}
    for occ, cls, what, done in occurrences(d):
        mark = re.search(r'Blocker:\s*environment-quirk\s*\((.*)\)', what, re.I)
        if mark and cls != 'transport-infrastructure': bad('environment-quirk discriminator must use Class transport-infrastructure')
        for k, text in (('Workaround:', 'requires nonempty text'), ('Not memoized:', 'requires a nonempty reason')):
            if k in done and not filled(done.split(k, 1)[1].split(';')[0]): bad(f'{k} {text}')
        if (mark or cls == 'transport-infrastructure') and (sign := signature(mark[1] if mark else what)):
            x = seen.setdefault(sign, {}).setdefault(occ, set()); x |= {k for k, yes in (('class', cls == 'transport-infrastructure'), ('mark', mark), ('way', 'Workaround:' in done), ('why', 'Not memoized:' in done)) if yes}
    for sign, occs in seen.items():
        if len(occs) < 2: continue
        x = list(occs.values())[1]
        if 'class' not in x: bad('second distinct occurrence must use Class transport-infrastructure')
        elif 'mark' not in x: bad('second distinct occurrence must use Blocker: environment-quirk')
        elif not x & {'way', 'why'}: bad(f"environment-quirk signature '{sign}' reached 2 distinct occurrences without Workaround: or Not memoized:")
        elif 'why' not in x:
            f = family(d.root) / '.IMPLEMENTAUDIT/host-notes.md'; rows = [[c.strip() for c in y.split('|')] for y in f.read_text(encoding='utf-8').splitlines() if y.strip()[:1] != '#'] if f.is_file() else []
            n = sum(len(c) == 4 and all(map(filled, c[:3])) and c[1].lower() == sign and bool(re.match(r'first-seen-run:\s*\S', c[3])) for c in rows)
            if n != 1: bad(f"environment-quirk signature '{sign}' must have exactly one host-note row (found {n})")


def family(root):
    """The main folder of a repository, which all its worktrees share."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / 'engine')); from store import root_of
    return root_of(root)


def main(argv=None):
    for f in (sys.stdout, sys.stderr): f.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('kind', choices=('phase', 'spec', 'report', 'impact', 'lesson')); p.add_argument('file'); p.add_argument('--repo-root', default='.'); p.add_argument('--state-file'); a = p.parse_args(argv); path = pathlib.Path(a.file); bad = Faults()
    try:
        d = Doc(read(path), bad); d.path = path; d.root = pathlib.Path(a.repo_root); d.state = pathlib.Path(a.state_file or a.file); {'phase': phase, 'spec': spec, 'report': report, 'impact': impact, 'lesson': lesson}[a.kind](d, bad)
    except (OSError, ValueError, KeyError, TypeError) as e: print(f'CANNOT CHECK {a.file}: {e}', file=sys.stderr); return 2
    for x in bad.warnings: print(x, file=sys.stderr)
    for x in bad: print('REFUSED:', x, file=sys.stderr)
    if not bad: print(f'{a.kind} ok: {a.file}. The form is in order, nothing more')
    return bool(bad)


if __name__ == '__main__': sys.exit(main())
