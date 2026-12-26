#!/usr/bin/env python3
"""strict-reader.py: a strict second reader for the record files of an implementaudit run. It only reads them; a line that looks like a record but is in no documented form is to be refused, not skipped. It replaces none of the project's other checks, and its READ lifts none of their refusals.
Limits: it checks structure, that is how the records are written and whether the facts in them fit together. No answer of it, not even "READ and complete", is an authorization for anything or a proof that the reported facts are true.
Part 1 (core.py) is the core. Part 2 (forms.py) only describes the allowed forms; the reader uses this description, and describe.py writes the forms out in words from the same one. No writer that fills in the files ships with it. Parts 3 and 4 (also forms.py) say what the facts decide, in one file and in several together.
KIND is impact, phase, state, closing, roadmap, grant, invocation, handoff, artifact, manifest or launch.
usage: strict-reader.py KIND FILE TEMPLATE_DIR[:DIR...]                              one file: its form and whether it is complete
       strict-reader.py form KIND FILE TEMPLATE_DIR                                one file: only its form
       strict-reader.py run RUN_FOLDER CLOSING_REPORT TEMPLATE_DIR                 a run that is closed: all files, and whether they fit together
       strict-reader.py close RUN_FOLDER CLOSING_REPORT TEMPLATE_DIR [STATE [PLAN]] the closing call: the report and the state of its run, before or after its end markers are written
       strict-reader.py surface CLOSING_REPORT TEMPLATE_DIR                        one report by itself, bound to no run: what it says must hold, but it closes and certifies nothing
       strict-reader.py hand RUN_FOLDER PACKET TEMPLATE_DIR                        a run that is handed over: STATE.md and the packet
       strict-reader.py go RUN_FOLDER TEMPLATE_DIR [PHASE]                         a run that goes on, or a phase that is to be changed
       strict-reader.py inspect RUN_FOLDER TEMPLATE_DIR                            a run that is only looked at, as before it is reconciled: what is open is named, nothing is allowed
       strict-reader.py stop RUN_FOLDER TEMPLATE_DIR                               a run that is only paused: what stands in its way is named
       strict-reader.py micro RUN_FOLDER TEMPLATE_DIR                              a run for one small repair: STATE.md alone
answers: 0 a line that begins with READ and says what was read; 1 refused, with line, reason and Fix, or "READ, not complete" with the reason; 2 could not check; 3 nothing to check. No line, another first word, or another number than 0 is no pass"""
import sys, re, os, unicodedata, hashlib, json

OFF = set()      # rules that a test has switched off after importing this module, to show that each of them is needed. A call always starts with none: no argument and no environment variable fills it
def on(rule): return rule not in OFF and rule.split('.')[0] not in OFF
class Refuse(Exception): pass
def refuse(n, what, fix=''): raise Refuse(('line %d: ' % n if n else '') + what + ('. Fix: ' + fix if fix else ''))

# ---------- bytes to lines: a byte-order mark and Windows line ends are read, the file is never rewritten
CTRL = re.compile('[\x00-\x08\x0b-\x1f\x7f\x85\u2028\u2029]')
def clean(s):
    """how a line looks: full-width forms as plain ones, no invisible or combining characters"""
    return s if s.isascii() else ''.join(c for c in unicodedata.normalize('NFKC', s) if unicodedata.category(c) not in ('Mn', 'Me', 'Cf') and c not in '\u115f\u1160\u3164\uffa0')
SEEN = []; NOTES = []; OVER = []      # what was read, what the caller should know besides, and a STATE.md that says its run is over
def load(path, raw=False, quiet=False):
    b = open(path, 'rb').read()
    if not quiet: SEEN.append([path, hashlib.sha256(b).hexdigest(), 0])
    return decode(b, raw)
def decode(b, raw=False):
    """the lines of a file. In front of the first bar of a whole table row the older table reader also passes over blanks such as U+00A0 and U+2003. They become ordinary blanks here, so that every later look sees the same row; nothing else in the line changes. Not in a log, not in a code block, and not directly below a list item, which would take the row in as its own text"""
    if b[:3] == b'\xef\xbb\xbf': b = b[3:]
    try: t = b.decode('utf-8')
    except UnicodeDecodeError: refuse(0, 'the file is not UTF-8')
    lines = t.split('\n')
    if lines and lines[-1] == '': lines.pop()
    out = []; block = item = None
    for i, l in enumerate(lines, 1):
        if l.endswith('\r'): l = l[:-1]
        if not raw and CTRL.search(l): refuse(i, 'control character inside the line', 'remove it')
        l = l.rstrip(' \t')
        m = not (raw or block or item) and re.match(r'\s+(?=\|.*\|$)', l)      # behind the check above \s can only be a horizontal blank
        if m: l = re.sub(r'[^\t]', ' ', m.group(0)) + l[m.end():]
        block = (None if closes(l, block) else block) if block else fence(l)
        item = LIST.match(l) or (item and l[:1] in (' ', '\t'))
        out.append(l)
    return out

# ---------- the physical form of a line
HEAD = re.compile(r'^(#{1,6})[ \t]+(.+?)[ \t]*#*$')
FIELD = re.compile(r'^([A-Za-z][^:|]{0,90}?):(?:[ \t]+(.*))?$')
FENCE = re.compile(r'^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(`{3,}|~{3,})(.*)$')
LIST = re.compile(r'[ \t]*(?:[-*+\u2022]|\d+[.)])(?:[ \t]|$)')
CODE = re.compile(r'(`+)(?!`).+?(?<!`)\1(?!`)')
CONFLICT = re.compile(r'(?:<{7,}|>{7,}|\|{7,})(?:[ \t]|$)|={7}$')
COMMENT = re.compile(r'<!--(?!.*-->)')
TAG = r'</?[A-Za-z][A-Za-z0-9]*(?:[ \t][^<>]*)?/?>'
FRONT = r'<!--|%s|#+(?=[ \t])|[-+\u2022\u2013\u2014](?=[ \t])|(?:\d+|[A-Za-z])[.)](?=[ \t])' % TAG
DECO = r'(?:[ \t>|\u2502\uff5c\u00a6*_`~"\u201c\u201d\u201e\u00ab\'\u2018\u2019({\[]|%s|\[[ xX]?\](?=[ \t]))*' % FRONT      # what may stand in front of a name
WORDS = 'x|v|[\u2713\u2714\u2717\u2718]|passed|pass|failed|fails|fail|failure|ok|done|open|pending|to[- ]?do|blocked|skipped|skip|error|partial|unverified|unresolved|in[- ]progress'
BOX = '[\u2610-\u2612\u2705\u274c\u274e\u2713\u2714\u2716-\u2718\u2b1b\u2b1c\u26d4]'
MARK = re.compile(r'^(?:[ \t>|\u2502\uff5c\u00a6*_~(]|[^\w\s\[](?=[ \t])|%s)*(?:\\?\[[ \t*_`]*(?:%s|)[ \t*_`]*\\?\](?!\()|%s)' % (FRONT, WORDS, BOX), re.I)      # a task or result mark at the start of a line, in any wrapper
INNER = re.compile(r'(?<![A-Za-z0-9\])])\[(?:[ \t]+|[ \t]*(?:%s)[ \t]*)\](?!\()|[\u2610-\u2612]' % WORDS, re.I)      # the same inside a line
SEP = re.compile(r'(?:[*_`~"\'\u2019\u201d)\]]|%s)*(?:[ \t]*(?:[:|=\uff5c\u2502\u00a6\u2190-\u21ff]|->|=>)|[ \t]+[-\u2013\u2014](?=[ \t]))|[*_`~"\'\u2019\u201d)\]]*(?:%s[ \t]*){2,}' % (TAG, TAG))      # what separates a name from its value
BARS = re.compile(r'(?<!\\)[|\u2502\uff5c\u00a6]')
OWN = re.compile(r'^([A-Za-z][^:=|\u2190-\u21ff]{0,90}?)[ \t]*(?::(?=[ \t]|$)|=(?=[ \t])|[\u2190-\u21ff]|->|=>)|^([A-Za-z][\w.-]*)=(?=[^\s=])')
def bare(c):
    """a cell or value that stands whole between code marks"""
    m = re.fullmatch(r'(`+)[ ]?([^`]+?)[ ]?\1', c); return m.group(2) if m else c
def value(rule, v): return bare(v) if getattr(rule, 'code', False) else v      # a value is kept and compared as its rule has read it
def cells(l):
    l = l.strip(' \t')
    if len(l) < 2 or not (l.startswith('|') and l.endswith('|')): return None
    return [c.strip() for c in re.split(r'(?<!\\)\|', l[1:-1])]
def dashes(l):
    cs = cells(l)
    return bool(cs) and all(re.fullmatch(r':?-+:?', c) for c in cs)
def norm(l): return ' '.join(l.split())
def unquoted(l): return re.sub(r"'[^']*'|\"[^\"]*\"", 'q', CODE.sub('q', l))      # without code and quotations
ALIKE = str.maketrans('\u0430\u0435\u043e\u0440\u0441\u0443\u0445\u0456\u0458\u0455\u0410\u0412\u0415\u041a\u041c\u041d\u041e\u0420\u0421\u0422\u0423\u0425\u0406\u0408\u0405\u03bf\u03b1\u03bd\u03b9\u0391\u0392\u0395\u0396\u0397\u0399\u039a\u039c\u039d\u039f\u03a1\u03a4\u03a5\u03a7\u0131', 'aeopcyxijsABEKMHOPCTYXIJSoaviABEZHIKMNOPTYXi')
def key(s): return re.sub(r'[\s_\-]+', ' ', clean(s).translate(ALIKE)).strip(' *`').casefold()      # names count by how they look
def fence(l):
    m = FENCE.match(l)
    return m.group(1) if m and not (m.group(1)[0] == '`' and '`' in m.group(2)) else None
def distance(a, b, limit):
    if abs(len(a) - len(b)) > limit: return limit + 1
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1): prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
        if min(row) > limit: return limit + 1
    return row[-1]
def near(a, b, least=8):
    """the same name in another spelling, or misspelled by one letter (by two in a long name) if it has at least so many letters"""
    a, b = key(a), key(b)
    if a == b: return True
    lim = 2 if len(b) >= 12 else 1 if len(b) >= least else 0
    return bool(lim) and distance(a, b, lim) <= lim

# ---------- the description of a kind of file
class Rec:
    """one-line record `name: value`; it counts wherever it stands. three: also "- name: value" and a table row with two cells. bars: `name: x | key: value`. same: it may be repeated with the same value. each: once in each section"""
    def __init__(s, rule=None, many=False, three=False, bars=False, same=False, each=False): s.rule, s.many, s.three, s.bars, s.same, s.each, s.rules = rule, many or each, three, bars, same, each, [rule]
def anytext(r): return all(x is None or getattr(x, 'say', '') == 'any text' for x in r.rules)
class Table:
    """free: columns that must be there, the others are free. keys: columns that decide something. who, what: a table elsewhere with both kinds of columns looks like this one"""
    def __init__(s, name, headers, row=None, free=None, keys=(), bare=False, who=None, what=()): s.name, s.headers, s.row, s.free, s.keys, s.bare, s.who, s.what = name, headers, row, free, tuple(keys or getattr(row, 'keys', ())), bare, who, what; s.known = {key(h): h for x in headers for h in x}
    def fits(s, hd): return any(hd == [key(h) for h in x] for x in s.headers) or bool(s.free and all(key(c) in hd for c in s.free))
    def like(s, hd): return bool(s.who and any(near(h, s.who) or h == key(s.who) + 's' for h in hd) and any(near(h, w, 5) for h in hd for w in s.what)) or any(len(set(hd) & {key(h) for h in x}) >= 3 and 2 * len(set(hd) & {key(h) for h in x}) >= len(x) for x in s.headers)
class Part:
    """begin: 'h' a heading of the kind's level, 'm' a marker line. notes: free text is allowed. strict: and it is looked at like the lines beside facts. own: fields with an own name are allowed. tail: what may stand behind the name in the heading. watch: a further look at every line that is no fact"""
    def __init__(s, name, begin='h', req=False, fields=None, own=False, tables=(), item=None, notes=False, only=None, lines=(), quotes=False, heads=False, tail=None, strict=False, exact=False, soft=False, watch=None):
        s.soft = soft; s.watch = watch; s.name, s.begin, s.req, s.fields, s.own, s.tables, s.item, s.notes, s.only, s.lines, s.quotes, s.heads, s.tail, s.strict, s.exact = name, begin, req, fields or {}, own, list(tables), item, notes, only, list(lines), quotes, heads, tail, strict, exact

def valid(r, v):
    for rule in [x for x in r.rules if x and getattr(x, 'say', '') != 'any text']:
        for x in (v, v.upper(), v.lower()):
            try: rule(x, 0, ''); return True
            except Refuse: pass
    return False
def fits(r, rest, row=False):
    """the text begins with a value that this name can have. row: it stands in a table, where a bar only separates cells"""
    rest = re.sub(TAG, '', re.sub('^' + DECO, '', rest))
    if r.bars: return bool((not row and BARS.search(rest)) or re.search(r'(?i)\b(?:%s)\b\W{0,4}(?:not[- ]|un)?(?:verified|applicable|resolved|deferred|transferred|%s)\b' % ('|'.join(getattr(r.rule, 'need', ()) or ('status', 'disposition')), WORDS), rest))
    if anytext(r): return False
    v = BARS.split(rest)[0].strip(' \t*_`~"\'.()[]{}')
    return any(x and valid(r, x) for x in (v, re.split(r'[,;.()]| - ', v)[0].strip(' \t*_`"\''), v.split(' ')[0].strip(',;.()*_`"\'')))
def begins(l, names, beside=False, row=False, inline=False):
    """the known name with which a line begins, whatever stands in front of it and behind it. A line that only mentions the name further on, or an ordinary word such as Status with a text that is no value of it, gives None. beside: the line stands beside facts, there every value counts"""
    t = re.sub('^' + DECO, '', clean(l)); m = SEP.search(t); head = (t[:m.start()] if m else t).strip(' \t*_`~"\'.:,;'); rest = t[m.end():] if m else ''
    for nm, r in names.items():
        if re.fullmatch(WORDS, head, re.I) and key(head) != key(nm): continue
        machine = bool(re.search('[_-]', nm)); several = machine or ' ' in nm; ok = m and near(head, nm, 4) and fits(r, rest, row)
        if ok or (m and near(head, nm) and (machine or (not r.bars and (several or beside)))) or (not rest and near(head, nm)): return nm
        w = t.split(None, len(key(nm).split()))
        if not r.bars and not inline and (machine or len(t.split()) <= len(key(nm).split()) + 3) and len(w) > len(key(nm).split()) and near(' '.join(w[:-1]).rstrip(',;(*_`"\''), nm) and (fits(r, w[-1]) or (re.search('[_-]', nm) and ' ' not in w[-1])): return nm
        if r.bars and w and near(w[0].rstrip(',;:'), nm) and len(w) > 1 and re.match(r'\S+[ \t]*[:,;|(]', w[-1]) and fits(r, w[-1], row): return nm
def marker(kind, l):
    """a protocol word that is not exact: with text behind it, in small letters, in a wrapper"""
    t = re.sub('^' + DECO + '[-*+>]*', '', clean(l)); m = re.match(r'([A-Za-z]+(?:[ _-][A-Za-z]+){1,4}?)[*_`~"\'.]*(?:[ \t]*(?:[:|=(,\u2190-\u21ff]|->)|[ \t]+[-\u2013\u2014][ \t]|$|%s)' % TAG, t)
    if not m or not ('_' in m.group(1) or m.group(1).upper() == m.group(1)) or key(m.group(1)) in kind.get('shipped', ()): return None
    return next((w for w in PROTOCOL if near(m.group(1), w) and l != w and not (w in kind['markers'] and kind['markers'][w].soft)), None)

def behind(kind, n, l):
    # `name: x | key: value` that does not begin its line
    m = on('LOOK.behind') and kind['whole'] and kind['whole'].search(CODE.sub('', l))
    if m: refuse(n, 'record "%s" stands behind other words' % m.group(1), 'write it on a line of its own, or mention it without its values')
def loose_bars(t):
    """number of table bars outside code; code marks at the very beginning are taken as a wrapper"""
    return len(BARS.findall(CODE.sub('', re.sub(r'^[^|\u2502\uff5c\u00a6A-Za-z0-9]*`+', '', t))))
STATEWORD = re.compile(r'[ \t*_`~"\[(]*(?:%s)[ \t*_`~"\])]*' % WORDS, re.I); DASHED = re.compile(r'[ \t>|]*:?-+:?[ \t]*(?:\|[ \t]*(?::?-+:?[ \t]*)?)+')
def stray(kind, p, n, l, beside):
    """a line that is no fact: what it may not look like. beside: it stands beside facts"""
    where = 'write it on one line, at the start of the line, as "%s: value"; for a remark choose other words'
    block = n in kind.get('inside', ()); beside = beside and not block      # a line of a block that is no example: only exact records count there
    if not block:
        if on('MARK.start') and MARK.match(clean(l)): refuse(n, 'task or result mark at the start of a line that is no result', kind.get('marks', 'write it as a sentence without the mark'))
        for rx, what in tuple(p.only or ()) + tuple(kind.get('only', ())):
            if rx.match(l): refuse(n, what)
    names = kind['known'] if beside else kind['deciding']; cs = cells(l)
    nm = on('LOOK.name') and begins(l, names, beside, cs is not None)
    if nm: refuse(n, '"%s" in a layout that is not read' % nm, where % nm if nm in kind['lines'] else 'write "Note:" for a remark only; keep one true Status in IMPLEMENTAUDIT_PHASE_DONE and resolve conflicts instead of hiding them' if (kind['name'], nm) == ('phase', 'Status') and p.name.startswith('own section') else 'write "%s" where the form has it; for a remark choose other words' % nm)
    for i in range(1, len(cs or ())):
        nm = on('LOOK.cell') and begins(' | '.join(cs[i:]), kind['lines'], False, True)
        if nm: refuse(n, 'record "%s" inside a table row' % nm, where % nm)
    if on('LOOK.marker') and not block and not (l[0] == '>' and (p.quotes or not beside)):
        mk = marker(kind, l) or (l if l in PROTOCOL else None)
        if mk: refuse(n, 'marker "%s" is not written exactly, or does not belong here' % mk, 'write a marker that the current protocol has for this file, alone on its line, or mention it inside a sentence')
    t = re.sub(r'(?:%s)+$' % TAG, '', re.sub('^' + DECO, '', clean(l))).strip(' \t*_`~"\':.#')
    q = on('LOOK.part') and not block and next((q for q in kind['parts'] if q.begin == 'h' and not q.notes and near(re.sub(r'[ \t]*[(\u2013\u2014:-].*$', '', t) if HEAD.match(l) else t, q.name, 5)), None)
    if q: refuse(n, 'the name of the part "%s" stands in another layout' % q.name, 'write "%s %s", or choose another title' % ('#' * kind['level'], q.name))
    if on('END.cover') and kind.get('cover') and re.search(r're_verified\W+re_verified', l): refuse(n, 'coverage line is not in the form that is read', 'write "re_verified / (re_verified + trust_prior) = A / (A + B) = C" with the counted numbers, alone on its line')
    if on('LOOK.bars') and cs is None and not block and (beside or p.tables) and loose_bars(clean(l)) >= (1 if beside else 2): refuse(n, 'line with table bars that is no row of a table', 'write it as a full row directly below its table, or without the bars')
    t = CODE.sub(lambda m: re.sub(r'[|\u2502\uff5c\u00a6]', ' ', m.group(0)), clean(l))
    if on('LOOK.bars') and cs is None and not block and (DASHED.fullmatch(t) or (len(BARS.findall(t)) >= 2 and any(STATEWORD.fullmatch(x) for x in BARS.split(t)))): refuse(n, 'table row without a bar at both ends', 'write it as a full row directly below its table, or as a sentence without bars')
    if p.watch and not block: p.watch(l, n, cs)
    q = cells(re.sub(r'^(?:[ \t>*+-]+|\d+[.)][ \t]+)+', '', l)) if cs is None and on('LOOK.bars') and not block else None
    q = q and next((x for y in [kind['pre']] + kind['parts'] for x in y.tables if x.fits([key(c) for c in q])), None)
    if q: refuse(n, 'table "%s" stands behind a quote or list mark' % q.name, 'write it without the mark where it belongs, or in a code block with the word example behind the opening fence')
    q = on('LOOK.item') and next((q for q in kind['parts'] if getattr(q.item, 'look', None) and q.item.look.match(clean(l).translate(ALIKE))), None)
    if q: refuse(n, 'list item of the part "%s" %s: %s' % (q.name, 'in a layout that is not read' if q is p else 'in another place', l[:50]), 'write %s below "%s %s", or a sentence' % (q.item.say, '#' * kind['level'], q.name))
    if not block: behind(kind, n, l)
    if not beside: return
    if on('LOOK.deep') and kind['deep']:
        m = kind['deep'].search(clean(l).translate(ALIKE).casefold())
        if m: refuse(n, 'line names "%s" beside facts' % m.group(1), 'write the record itself on one line, or move the note to a section of its own')
    t = clean(l)
    for m in SEP.finditer(t) if on('LOOK.behind') and cs is None else ():
        nm = begins(t[m.end():], kind['deciding'], inline=True)
        if nm: refuse(n, 'line holds the fact "%s" behind other words' % nm, 'write the fact alone where the form has it, or move the note to a section of its own')
        if MARK.match(t[m.end():]): refuse(n, 'task or result mark behind other words beside facts', 'write it as a sentence without the mark')
    for m in CODE.finditer(l) if on('LOOK.code') else ():
        x = m.group(0).strip('` '); before = clean(l[:m.start()]).rstrip(' \t"\'([{*_~')
        if (not before or re.search(r'[:=.)\u2013\u2014-]$', before)) and (MARK.match(x) or len(BARS.findall(x)) >= 3): refuse(n, 'fact between code marks beside facts', 'write it without them where the form has it, or as a sentence')
    if on('MARK.inner') and INNER.search(CODE.sub('', l)): refuse(n, 'task or result mark inside a line beside facts', 'write it as a sentence without the mark')
    t = re.sub('^' + DECO, '', clean(l)); own_name(kind, n, t)
    if cs and len(cs) == 2: own_name(kind, n, re.sub('[:=|]', ' ', cs[0]) + ':')
    for x in [x for q in [kind['pre']] + kind['parts'] for x in q.tables if x.who]:
        m = on('LOOK.row') and re.match(r'(%s)s?[ \t]+(?:[#"`]?[\w.-]+[*_`"]*){1,2}[ \t]*(?:[:=|]|[-\u2013\u2014>]+[ \t])' % re.escape(x.who), t, re.I)
        if m: refuse(n, 'row of the table "%s" written as a line' % x.name, 'write it as a row of the table, or as a sentence that does not begin with "%s"' % m.group(1))
def names(kind): return 'the names here are: ' + ', '.join(kind['lines']) + ('; and one line "name: value" for each name in binds' if kind['name'] == 'grant' else '') + '. Write anything else as a plain sentence'
def own_name(kind, n, t):
    """an own name beside facts must not sound like one that decides"""
    a = own_field(t) or ''
    if key(a) in kind.get('shipped', ()): return
    if on('OWN.machine') and re.fullmatch(r'[a-z0-9]+(?:_[a-z0-9]+)+', a) and (kind.get('closed') or set(a.split('_')) <= kind['words']): refuse(n, 'field "%s" is not known in this file' % a, names(kind) if kind['level'] == 0 else 'use one of the documented names, or an ordinary name with blanks for a remark')
    w = on('OWN.name') and 0 < len(a.split()) <= 6 and next((x for x in kind.get('decides', ()) if x in key(a).split()), None)
    if w: refuse(n, 'own field "%s" holds the word "%s", which decides something in this file' % (a[:40], w), kind.get('instead', {}).get(w) or 'choose another name, or move it to a section of its own')

# ---------- fixed boundaries: a heading of the kind's level or a marker line, nothing else
BLOCKS = 'documented'   # 'documented': in reports, packets and invocations the records in a block without the label example count. 'refuse': any other block beside facts is refused
def find_part(kind, text):
    f = key(text); return next((p for p in kind['parts'] if p.begin == 'h' and (f == key(p.name) or (p.tail and re.fullmatch(re.escape(key(p.name)) + p.tail, f)))), None)
def example(l): return FENCE.match(l).group(2).strip().casefold() == 'example' or (not on('BELONG.label') and FENCE.match(l).group(2).strip().casefold().startswith('example'))      # the whole label
def closes(l, c): t = l.strip(' \t'); return bool(t) and set(t) == {c[0]} and len(t) >= len(c)
def width(l): t = l.expandtabs(4); return len(t) - len(t.lstrip())
def plain_blocks(kind, lines):
    """reports, packets and invocations: in a block without the label example the records count, all other lines are notes. outside: rows that count only outside a block; in one they are refused, or named and left out"""
    out = list(lines); i = 0; inside = set()
    while i < len(out):
        c = fence(out[i])
        if c:
            w = FENCE.match(out[i]).start(1); j = i + 1
            while j < len(out) and not closes(out[j], c): j += 1
            if j == len(out): refuse(i + 1, 'code block is not closed', 'close it with %s' % c)
            if not example(out[i]):
                out[i] = out[j] = ''
                for k in range(i + 1, j):
                    out[k] = re.sub('^[ \t]{0,%d}' % w, '', out[k]); inside.add(k + 1); x = on('BELONG.block') and 'outside' in kind and kind['outside'](out[k], 'direct' in kind)
                    if x and x[1]: refuse(k + 1, 'record "%s" stands in a code block' % x[0], 'write it outside the block; if it only shows an example, write the word example behind the opening fence')
                    if x: out[k] = ''; NOTES.append('%s, line %d: the record %s stands in a code block, so it was not counted' % (kind['name'], k + 1, x[0]))
            i = j
        i += 1
    return out, dict(kind, inside=inside)
def split(kind, lines):
    segs = [(kind['pre'], 0, [])]; seen = {}; block = around = None; listed = False
    for n, l in enumerate(lines, 1):
        if around and n not in kind['inside']: segs.append((around, 0, [])); around = None      # behind the block the part around it goes on
        if block:
            if closes(l, block[0]): block = None
            elif on('BELONG.fence') and l and block[2] > 1 and width(l) < 2: refuse(n, 'line in a code block stands left of its fence', 'indent it like the fence, or close the block first')
            segs[-1][2].append((n, l)); continue
        if fence(l) and n not in kind.get('inside', ()):      # inside a block that counts it is text
            w = width(l)
            if on('BELONG.fence') and w > 3 and not listed: refuse(n, 'the fence of a code block stands too far to the right to be one', 'write it at the start of the line')
            block = (fence(l), n, w); segs[-1][2].append((n, l)); continue
        if on('LOOK.conflict') and CONFLICT.match(l) and n not in kind.get('inside', ()): refuse(n, 'mark of a merge conflict: ' + l[:30], 'settle the conflict and keep only the right lines' + ('; a title is written as "# Title"' if l[0] == '=' else ''))
        if l: listed = bool(LIST.match(l)) or (listed and l[0] in ' \t')
        h = kind['level'] and n in kind.get('inside', ()) and HEAD.match(l.strip(' \t'))
        if h: around = around or segs[-1][0]; segs.append((Part('code block: ' + h.group(2), notes=True), n, [(n, l)])); continue      # a heading in a block begins no part; up to the end of the block the text below it is a note
        w = l.strip() if l[:1] == ' ' and width(l) < 4 and not listed else ''
        if HEAD.match(w) or w in PROTOCOL: l = w
        if segs[-1][0].name in kind.get('indented', ()) and l and l[0] not in ' \t': segs.append((kind['pre'], n, []))
        p = None; m = HEAD.match(l)
        below = m and next((x for x in lines[n:] if x), '')
        if below in PROTOCOL and below == re.sub(r'^(?:[\d.)(]+[ \t]*|[*_`]+)+|[*_`:.]+$', '', m.group(2)): segs[-1][2].append((n, '')); continue      # a title of the marker below it
        if m and len(m.group(1)) == kind['level']:
            p = find_part(kind, m.group(2))
            if on('END.heading') and p is not None and p.exact and (m.group(2) != p.name or w): refuse(n, 'heading "%s" is not exactly "%s"' % (m.group(2), p.name), 'write "%s %s"' % ('#' * kind['level'], p.name))
            if p is not None and key(m.group(2)) != key(p.name) and (INNER.search(m.group(2)) or (kind['deep'] and kind['deep'].search(key(m.group(2))))): refuse(n, 'heading "%s" holds a fact behind the name of the part' % m.group(2)[:60], 'write "%s %s"' % ('#' * kind['level'], p.name))
            if p is None:
                t = re.sub(r'^(?:[\d.)(]+[ \t]*|[*_`]+)+|[*_`:.]+$', '', m.group(2))
                for q in kind['parts']:
                    if on('END.heading') and q.begin == 'h' and (not q.notes or q.tail is False) and ((q.item and re.search(r'\b%s\b' % re.escape(key(q.name)), key(t))) or near(t, q.name, 5) or re.match(re.escape(key(q.name)) + (r'[^\w/+]' if q.tail else r' ?[^\w/+ ]'), key(t))): refuse(n, 'heading "%s" is not exactly "%s"' % (m.group(2), q.name), 'write "%s %s" and put the rest below it, or choose another title' % ('#' * kind['level'], q.name))
                mk = on('LOOK.marker') and marker(kind, l)
                if mk: refuse(n, 'marker "%s" is written as a heading' % mk, 'write a marker that the current protocol has for this file, alone on its line, or choose another title')
                nm = on('LOOK.name') and begins(t, kind['deciding'], True)
                if nm: refuse(n, 'heading "%s" is the name of a fact' % m.group(2)[:50], 'write the fact as "%s: value" where the form has it, or choose another title' % nm)
                p = Part('own section: ' + m.group(2), notes=True)
        elif n not in kind.get('inside', ()):
            p = kind['markers'].get(l) or kind['markers'].get(next((w for w in kind.get('payload', ()) if re.match(w + '[ :\t]', l)), None))
            if p is not None and l != p.name: behind(kind, n, l)
        if p is not None and p.soft and not segs[-1][0].notes: p = None      # a printed message about an abnormality stands among notes only
        if p is None: segs[-1][2].append((n, l)); continue
        if p.name in seen and p.name not in kind.get('again', ()) and not p.name.startswith('own section'): refuse(n, 'part "%s" begins twice (first at line %d)' % (p.name, seen[p.name]), 'keep one')
        seen.setdefault(p.name, n); segs.append((p, n, []))
    if block: refuse(block[1], 'code block is not closed', 'close it with %s' % block[0])
    return segs

# ---------- reading
def record(kind, l):
    """a typed line in a documented form -> (name, value), else None"""
    m = re.match(r'^(- )?([A-Za-z0-9][^:|]{0,90}?):(?:[ \t]+(.*))?$', l)
    if m and m.group(2) in kind['lines'] and (not m.group(1) or kind['lines'][m.group(2)].three): return m.group(2), m.group(3) or ''
    cs = cells(l)
    if cs and len(cs) == 2 and cs[0] in kind['lines'] and kind['lines'][cs[0]].three: return cs[0], cs[1]
def own_field(l):
    m = OWN.match(l); a = m and (m.group(1) or m.group(2)); return a if a and len(a.split()) <= 6 else None
def sentence(l):
    """begins with a letter, digit, bracket, quotation mark or code; no bar outside code, no list mark, no `name:`"""
    t = CODE.sub('x', l); return bool(re.match(r'[("\'\u201c\u201e\u00ab\[*_]{0,3}[^\W_]', t) and '|' not in t and not LIST.match(l) and not own_field(t))
def take(kind, l, n, F):
    nm, v = record(kind, l); q = kind['lines'][nm]; g = F['#lines']['fields']
    m = on('END.second') and not q.bars and kind['level'] == 0 and re.search(r'\|[ \t]*(%s)[ \t]*:' % '|'.join(map(re.escape, kind['lines'])), v)
    if m: refuse(n, 'line holds two facts, "%s" and "%s"' % (nm, m.group(1)), 'write each on a line of its own')
    if on('LOOK.code') and kind['level'] == 0 and not kind.get('raw') and re.search('[_.]', nm) and nm != 'grant_quote' and re.fullmatch(r'(`+)[^`]*\1|\*\*(?![/.])[^*]+(?<![/.])\*\*', v.strip()): refuse(n, 'the value of "%s" stands between marks' % nm, 'write the value without them')
    if q.rule: q.rule(v, n, nm); v = value(q.rule, v)
    old = next((x for x in g if key(x) == key(nm)), None)      # the same name in another spelling is the same name
    if old and not q.many and not (q.same and v == g[old][0]): refuse(n, '"%s" stands twice (first at line %d)' % (nm, F['#lines']['at'][old]), 'keep one')
    if q.each and nm in F['#here']: refuse(n, '"%s" stands twice in one section' % nm, 'keep one')
    F['#here'].add(nm); g.setdefault(nm, []).append(v); F['#lines']['at'].setdefault(nm, n)
def empty(): return {'fields': {}, 'tables': {}, 'items': [], 'own': 0, 'notes': 0, 'at': {}}
def inert(kind, p, block):
    """is a block without a label only a note between the facts of one of these three parts? It opens and closes with the same bare fence at the start of the line, and each line in it is a heading, or a sentence or own field that could stand there without the fence too. `stray` looks at them for the fields, columns and inputs of this part and for the records that count anywhere; a field that only another part has says nothing here. Rows, list items, marks, markers, the name of a part with facts and any other line keep the refusal"""
    a = block[0][1]
    if p.name not in ('Andon log', 'Occurrence resolution and residuals', 'IMPLEMENTAUDIT_PHASE_DONE') or not re.fullmatch('`{3,}|~{3,}', a) or block[-1][1] != a: return False
    own = dict(known(dict(kind, pre=p, parts=[])), pre=kind['pre'], parts=kind['parts'], shipped=())      # the names of this part, but the titles, tables and items of all parts
    for n, l in block[1:-1]:
        if not l or set(l) == {a[0]}: continue      # a shorter fence is text; one as long would have closed the block
        if record(kind, l) or not (HEAD.match(l) or sentence(l) or (p.own and own_field(l))): return False
        try: stray(own, p, n, l, True)
        except Refuse: return False
    return True
def read_part(kind, p, seg, std, F):
    F['#here'] = set(); f = F.setdefault(p.name, empty()); f['first'] = f.get('first') or next((x for _, x in seg if x), ''); i = 0; last = said = -9; cut = 0; beside = not p.notes or p.strict
    while i < len(seg):
        n, l = seg[i]
        if not l: i += 1; continue
        if fence(l) and n not in kind.get('inside', ()):
            j = i + 1; c = fence(l)
            while not closes(seg[j][1], c): j += 1
            if on('BELONG.graph') and FENCE.match(l).group(2).strip() in COUNTED:
                try: g = json.loads('\n'.join(x[1] for x in seg[i + 1:j]))
                except ValueError: g = None
                if not isinstance(g, dict) or F.get('#graph'): refuse(n, 'the block "%s" %s' % (FENCE.match(l).group(2).strip(), 'stands twice' if isinstance(g, dict) else 'holds no JSON object'), 'keep one block with the graph as JSON; give any other block the label example or text')
                F['#graph'] = n
            if kind.get('bare'): refuse(n, 'code block in a file that only holds bare lines', 'write one path per line and nothing else')
            if (not p.notes or (f['tables'] and on('BELONG.block'))) and not example(l) and FENCE.match(l).group(2).strip() not in COUNTED and tuple(norm(x[1]) for x in seg[i:j + 1]) not in std['blocks'] and not inert(kind, p, seg[i:j + 1]): refuse(n, 'code block in part "%s", which holds facts' % p.name, 'move it to a part for notes, or write the word example behind the opening fence')
            x = on('BELONG.block') and 'live' in kind and not example(l) and tuple(norm(x[1]) for x in seg[i:j + 1]) not in std['blocks'] and kind['live'](seg[i + 1:j])
            if x: F.setdefault('#fenced', x); NOTES.append('%s, line %d: a row of the phase table stands in a code block, so it was not counted; before files are changed the block needs the label example' % (kind['name'], x))
            f['notes'] += 1; i = j + 1; continue
        if kind.get('cut') and l.strip(' \t') == '---': cut = n
        if cut and p.begin and (not p.notes or getattr(p.item, 'look', None) and p.item.look.match(clean(l).translate(ALIKE))) and (LIST.match(l) or l.lstrip(' \t')[:1] == '|' or (FIELD.match(l) or l) != l and FIELD.match(l).group(1) in p.fields) and on('BELONG.cut'): refuse(n, 'record behind the line of dashes in line %d, which ends the part "%s"' % (cut, p.name), 'move it above that line, or give it a heading of its own')
        if HEAD.match(l) and l[1] != '#' and n not in kind.get('inside', ()): F['#titles'].append((n, HEAD.match(l).group(2)))
        if on('END.comment') and COMMENT.search(CODE.sub('', l)): refuse(n, 'comment over several lines', 'write each comment on one line')
        if record(kind, l) and not (n in kind.get('inside', ()) and kind['lines'][record(kind, l)[0]].bars and not re.search(r'\|[ \t]*[\w-]+[ \t]*:', l)): take(kind, l, n, F); last = n; i += 1; continue
        if l in kind.get('ends', ()) and n not in kind.get('inside', ()): F['#markers'].append((l, n)); i += 1; continue
        if kind.get('cover') and kind['cover'].match(l): F['#cover'] += 1; i += 1; continue
        if l.lstrip(' \t').startswith('|') and (n not in kind.get('inside', ()) or (on('BELONG.block') and counts(kind, seg, i, F))): i = read_table(kind, p, seg, i, f, F); last = seg[i - 1][0]; continue
        m = FIELD.match(l)
        if m and m.group(1) in p.fields and n not in kind.get('inside', ()):
            k, v = m.group(1), m.group(2) or ''
            if k in f['fields']: refuse(n, 'field "%s" stands twice in part "%s"' % (k, p.name), 'keep one')
            if p.fields[k]: p.fields[k](v, n, k); last = n
            f['fields'][k] = [value(p.fields[k], v)]; f['at'][k] = n; i += 1; continue
        if p.item and (p.item(l, n, f, seg, i) if p.item is command else p.item(l, n, f)):
            last = n; i += 1
            while p.item.folds and i < len(seg) and seg[i][1][:1] in (' ', '\t') and not LIST.match(seg[i][1]) and not fence(seg[i][1]):
                if seg[i][1].strip() == '---' and not p.item.whole(f['items'][-1][-1], n): break      # the row ends here for its owner: what stands below completes nothing
                nm = on('LOOK.name') and begins(seg[i][1], kind['known'], True)
                if nm or MARK.match(seg[i][1]): refuse(seg[i][0], 'indented line would be read as a part of the item above: ' + seg[i][1].strip()[:40], 'write it at the start of the line where it belongs')
                p.item.fold(seg[i][1].strip(), seg[i][0], f); last = seg[i][0]; i += 1
            if on('MARK.inner') and p.item.folds and INNER.search(unquoted(f['items'][-1][-1])): refuse(n, 'task or result mark inside a list item: ' + l[:60], 'put it between code marks if it belongs to a command, else write a sentence without the mark')
            if p.item.folds and not p.item.whole(f['items'][-1][-1], n): refuse(n, 'list item is not in the form of this part: ' + l[:60], 'write ' + p.item.say)
            continue
        if SHIPPED.match(l): i += 1; continue
        if any(rx.match(l) for rx in p.lines): f.setdefault('said', []).append(l); i += 1; continue
        if norm(l) in std['lines'] or any(rx.fullmatch(norm(l)) for rx in std['filled']): i += 1; said = n; continue
        if l in PROTOCOL and n in kind.get('inside', ()): NOTES.append('%s, line %d: the marker %s stands in a code block, so it was not counted' % (kind['name'], n, l))
        stray(kind, p, n, l, beside)
        if kind['name'] == 'phase' and p.name.startswith('own section') and STATUS.match(clean(l)): F.setdefault('#status', n)      # parse judges it, because the true Status may stand further down
        if on('BELONG.below') and last == n - 1 and (sentence(l) or l[0] in ' \t') and not (l in PROTOCOL and n in kind.get('inside', ())) and not (F.get('#loose') == last and sentence(l)): refuse(n, 'text directly below a record', 'write the record on one line, or put a blank line before a note')
        if m and p.notes and m.group(1) in kind.get('head', ()): F.setdefault('#strayed', {}).setdefault(m.group(1), n)
        if p.notes or (p.quotes and l[0] == '>') or (p.heads and HEAD.match(l)) or re.fullmatch(r'<!--.*-->', l): f['notes'] += 1; i += 1; continue
        if own_field(l) and p.own: f['own'] += 1; i += 1; said = n; continue
        if sentence(l): f['notes'] += 1; i += 1; said = n; continue
        why = 'indented line' if l[0] in ' \t' else 'quoted line' if l[0] == '>' else 'list item' if LIST.match(l) else 'heading' if HEAD.match(l) else 'line'
        refuse(n, '%s that is no record in part "%s": %s' % (why, p.name, l[:50]), names(kind) if kind['level'] == 0 else 'write the values on the Evidence line' if p.name == 'IMPLEMENTAUDIT_PHASE_DONE' and LIST.match(l) and max(f['at'], key=f['at'].get, default='') == 'Evidence' else 'write a plain sentence, or move it to a section of its own')

STATUS = re.compile('(?:' + LIST.pattern + r')?[ \t]*[*_]{0,3}status[*_]{0,3}[ \t]*:[*_]{0,3}(?=[ \t]|$)', re.I)      # a field with this name, also as a list item or in bold type, whatever its value says
def counts(kind, seg, i, F):
    """a row in a block without the label example: it counts if it begins a table, or if it has the columns or the length of a known one. Any other line with a bar is text there"""
    cs = cells(seg[i][1]); T = [t for q in [kind['pre']] + kind['parts'] for t in q.tables]
    return bool(cs and T) and (i + 1 < len(seg) and dashes(seg[i + 1][1]) or any(t.fits([key(c) for c in cs]) or len(F['#head'].get(t.name, ())) == len(cs) for t in T))
def indent(F, t, n, l):
    if l[0] != '|': F['#shift'].setdefault(t.name, n)      # the first row of this table that does not begin its line
def read_table(kind, p, seg, i, f, F):
    n, l = seg[i]; cs = cells(l); parts = [kind['pre']] + kind['parts']
    if cs is None:
        if p.notes: stray(kind, p, n, l, False); f['notes'] += 1; return i + 1
        refuse(n, 'table row is not closed', 'end the row with "|"')
    hd = [key(c) for c in cs]; under = i + 1 < len(seg) and dashes(seg[i + 1][1]); own = None
    for q in parts:
        for t in q.tables:
            if not t.fits(hd): continue
            if q is p or t in p.tables or own is None: own = t
    if own is None and not under:      # a further row of the table above, also behind a blank line or a sentence
        for t in p.tables:
            if t.bare and len(cs) == 2 and t.name not in F['#tables'] and cs[0] in t.keys: F['#tables'][t.name] = n; F['#head'][t.name] = [key(h) for h in t.headers[0]]; f['tables'][t.name] = []
        for t in reversed([t for q in parts for t in q.tables]):
            if t.name in f['tables'] and len(F['#head'][t.name]) == len(cs): indent(F, t, n, l); add_row(kind, p, t, F['#head'][t.name], cs, n, f['tables'][t.name]); return i + 1
        stray(kind, p, n, l, not p.notes or p.strict)
        if p.notes and F.get('#own') == (p.name, len(cs)): f['notes'] += 1; return i + 1      # a further row of an own table
        if 'sample' in kind and kind['sample'](kind, p, seg, i, F): f['notes'] += 1; return i + 1      # a single row that the description of this file takes for a note; every look above has passed it
        if not p.notes or on('LOOK.bars'): refuse(n, 'table row without a heading row and a line of dashes above it', 'put the row directly below its table, or write a sentence without bars')
    if own is None:
        t = on('OWN.table') and next((t for q in parts for t in q.tables if t.like(hd)), None) if under else None
        if t: refuse(n, 'table looks like "%s" but has other columns' % t.name, 'use the columns ' + ' | '.join(t.headers[0]) + ', or name the columns of your own table differently')
        if not p.notes and not (i + 2 < len(seg) and record(kind, seg[i + 2][1])): refuse(n, 'table without a known heading row in part "%s"' % p.name, 'use the table of the template, or a section of its own')
        for x in cs if p.strict else (): own_name(kind, n, re.sub('[:=|]', ' ', x) + ':')
        stray(kind, p, n, l, p.strict); f['notes'] += 1; F['#own'] = p.name, len(cs)
        if not under: return i + 1
    else:
        if not under: refuse(n, 'heading row without a line of dashes below it', 'write the line of dashes, as in | --- | --- |')
        if own.name in F['#tables'] and not (p.name in kind.get('again', ()) and n > F['#tables'][own.name] and not any(seg[0][0] <= F['#tables'][own.name] for _ in seg[:1])): refuse(n, 'table "%s" stands twice (first at line %d)' % (own.name, F['#tables'][own.name]), 'keep one')
        if len(set(hd)) != len(hd): refuse(n, 'table "%s" has a column twice' % own.name)
        for c in cs:
            if on('LOOK.column') and re.search('[*_`]', c) and key(c) in own.known: refuse(n, 'column "%s" is not written exactly' % c, 'write "%s"' % own.known[key(c)])
            if key(c) not in [key(h) for x in own.headers for h in x]: own_name(kind, n, re.sub('[:=|]', ' ', c) + ':')
        F['#tables'][own.name] = n; F['#head'][own.name] = hd; f['tables'].setdefault(own.name, []); indent(F, own, n, l)
    i += 2
    while i < len(seg):
        j = i
        while j < len(seg) and not seg[j][1]: j += 1
        if j >= len(seg) or not seg[j][1].lstrip(' \t').startswith('|') or (j > i and j + 1 < len(seg) and dashes(seg[j + 1][1])): break
        rn, rl = seg[j]; rc = cells(rl); i = j + 1
        if own: indent(F, own, rn, rl); add_row(kind, p, own, hd, rc, rn, f['tables'][own.name])
        elif record(kind, rl): take(kind, rl, rn, F)
        else: stray(kind, p, rn, rl, p.strict)
    if own is None and kind['name'] == 'phase' and p.notes and not p.strict and not any(t.fits(hd) or t.like(hd) for k in KINDS.values() for q in [k['pre']] + k['parts'] for t in q.tables): F['#loose'] = seg[i - 1][0]      # a table among notes that is like no table of any kind of file holds no record, so a sentence may follow its last row
    return i
def add_row(kind, p, t, hd, rc, n, rows):
    if rc is None: refuse(n, 'table row is not closed', 'end the row with "|"')
    if len(rc) != len(hd): refuse(n, 'table row has %d cells, the heading row has %d' % (len(rc), len(hd)), r'write \| for a bar inside a cell')
    if len(hd) == 2 or any(fits(r, ' | '.join(rc[1:]), True) for x, r in kind['lines'].items() if r.bars and near(rc[0], x)):
        nm = on('LOOK.cell') and begins(' | '.join(rc), kind['lines'], True, True)
        if nm: refuse(n, 'record "%s" stands in the table "%s"' % (nm, t.name), 'write it as a line "%s: value"' % nm)
    row = dict(zip(hd, map(bare, rc))); old = kind.get('legacy_open'); seen = row
    if old and (kind['name'], t.name) == ('state', 'andon') and rc[hd.index('outcome')] in tuple(old['allowed']): seen = dict(row, outcome='open (rerun pending)'); old['lines'].append(n)      # only a caller in the same process can hand this over: the rules of the row see its old word as open, the row itself is kept as it is written
    if t.row: t.row(seen, n, rows)
    rows.append(as_written(t, hd, rc, row))
class Row(dict):
    """a table row by its columns. written: a cell of it as it stands in the file"""
    written = {}
WRITTEN = {'andon': 'rerun evidence', 'epochs': 'notes', 'instructions': 'status evidence'}      # the cells of STATE.md that as_written looks at
FILENAME = re.compile(r'(?:\.?\w(?:[\w.@+-]*[\w@+-])?/)*\.?\w(?:[\w.@+-]*[\w@+-])?\.[A-Za-z]\w*', re.A)      # beyond doubt one relative path: no blank, no empty part, no "." or ".." as a part, and an ending
def as_written(t, hd, rc, row):
    """the row; if this cell holds nothing but one such path in a single pair of code marks without padding, it is kept with its marks too, because the caller compares it as it is written. An instruction does so only as a satisfied one-shot-action"""
    k = WRITTEN.get(t.name)
    if k in hd and FILENAME.fullmatch(row[k]) and rc[hd.index(k)] == '`%s`' % row[k] and (t.name != 'instructions' or (row['kind'], row['status']) == ('one-shot-action', 'satisfied')): row = Row(row); row.written = {k: rc[hd.index(k)]}
    return row

COUNTED = ('implementaudit-work-graph',)      # a documented block that another checker reads
SHIPPED = re.compile(r'Runtime copy target: `[^`|]+`$')      # the first line of every template
def template_text(kind, tdirs):
    """lines and code blocks of the shipped templates; they may stand word for word"""
    out = {'lines': set(kind.get('known_text', ())), 'blocks': set(), 'filled': [], 'names': set()}
    for d in tdirs.split(os.pathsep if os.pathsep == ';' and ';' in tdirs else ':') if not re.match(r'[A-Za-z]:[/\\]', tdirs) else [tdirs]:
        try: L = load(os.path.join(d, kind['template']), quiet=True) if kind.get('template') else []
        except Refuse: continue
        i = 0; par = []
        while i < len(L):
            if fence(L[i]):
                j = i + 1
                while j < len(L) and not closes(L[j], fence(L[i])): j += 1
                out['blocks'].add(tuple(norm(x) for x in L[i:j + 1])); i = j + 1; continue
            if own_field(L[i]): out['names'].add(key(own_field(L[i])))
            if L[i] and '{{' not in L[i] and not L[i].startswith('|') and not record(kind, L[i]) and not (HEAD.match(L[i]) and len(HEAD.match(L[i]).group(1)) == kind['level']) and L[i] not in PROTOCOL and not re.match(r'^- \[|^Status:|^Decision:', L[i]): out['lines'].add(norm(L[i])); par.append(norm(L[i]))
            else:
                par = []; w = re.split(r'\{\{[^{}]*\}\}', norm(L[i]))      # a line of the template with its placeholders filled in
                if len(w) > 1 and L[i][:1] in '#<' and not HEAD.match(L[i]) or (len(w) > 1 and re.match(r'#[ \t]{2,}|# [a-z]', L[i])): out['filled'].append(re.compile(r'[^|\[\]]*?'.join(re.escape(x) for x in w)))
            if len(par) > 1: out['lines'].add(' '.join(par))      # a paragraph of the template written on one line
            i += 1
    return out

def read_raw(kind, lines, F):
    """a log or report: every line is text, only the typed records count; a record in another layout or in a code block is refused"""
    p = kind['pre']; f = F.setdefault(p.name, empty()); block = None; shown = False; marks = []
    for n, whole in enumerate(lines, 1):
        if '\x00' in whole: refuse(n, 'the line holds a zero byte', 'remove it')
        if block and closes(whole, block): block = None; marks = []; continue
        if not block and fence(whole): block = fence(whole); shown = example(whole); continue
        if block and shown: F['#shown'].add(n)
        if on('LOOK.conflict') and CONFLICT.match(whole) and whole[0] != '=': marks.append((n, whole[:30]))
        if marks and (not block or n == len(lines)): refuse(marks[0][0], 'mark of a merge conflict: ' + marks[0][1], 'settle the conflict and keep only the right lines')      # a block that is never closed hides nothing
        for l in whole.split('\r'):
            if not l: continue
            if record(kind, l) and '\r' not in whole:
                nm, v = record(kind, l)
                if block and v not in F['#lines']['fields'].get(nm, ()) and not (shown and nm in F['#lines']['fields'] and nm not in kind.get('single', ())): refuse(n, 'record "%s" stands in a code block' % nm, 'put the real line above this example, or leave the value out of it' if shown else 'write it outside the block; if it only shows an example, write the word example behind the opening fence')
                if not block: take(kind, l, n, F)
                continue
            nm = on('LOOK.name') and not (HEAD.match(l) and key(HEAD.match(l).group(2)) in map(key, kind['lines'])) and begins(l, kind['known'])      # a title may be the bare name
            if nm: refuse(n, 'record "%s" in a layout that is not read' % nm, 'write "%s: value" at the start of the line; in a log put a blank and a letter before it' % nm)
            f['notes'] += 1
    kind['check'](lines, F)
    return F

def read(kind, path, tdirs, unfilled=False):
    # unfilled: rows of the template that still hold their placeholders are left out
    try:
        L = load(path, kind.get('raw'))
        if kind['name'] == 'state' and any(re.match(r'\|[ \t]*Status[ \t]*\|[ \t`]*DONE\b|(?:AUDIT|IMPLEMENTAUDIT_RUN)_COMPLETE$', l) for l in L): OVER.append(path)
        f = parse(kind, ['' if unfilled and l.startswith('|') and '{{' in l else l for l in L], tdirs)
    except Refuse as e: e.file = os.path.basename(path) + ': '; raise
    SEEN[-1][2] = len(f['#markers']) + sum(sum(map(len, p['fields'].values())) + sum(map(len, p['tables'].values())) + len(p['items']) for p in f.values() if isinstance(p, dict) and 'tables' in p)
    return f
def parse(kind, lines, tdirs):
    std = template_text(kind, tdirs); kind['shipped'] = std['names']
    if 'more' in kind: kind = known(dict(kind, lines=dict(kind['lines'], **kind['more'](lines))))
    if kind.get('blocks') == 'text' and BLOCKS == 'documented': lines, kind = plain_blocks(kind, lines)
    if 'alias' in kind: lines = kind['alias'](lines)
    F = {'#lines': empty(), '#tables': {}, '#head': {}, '#markers': [], '#titles': [], '#here': set(), '#cover': 0, '#size': len(lines), '#shift': {}, '#shown': set(), '#last': next((l for l in reversed(lines) if l.strip()), '')}
    if kind.get('first') and lines and lines[0] != kind['first']: refuse(1, 'the first line must be %s' % kind['first'])
    if kind.get('raw'): return read_raw(kind, lines, F)
    if kind['name'] == 'state' and lines[:1] == [FRAME]: kind = dict(kind, again=kind['again'] + ('Context epochs and instruction applicability',))
    for p, n, seg in split(kind, lines):
        if p.begin == 'm' and n: F['#markers'].append((p.name, n))      # 0: the part goes on behind a block
        read_part(kind, p, seg, std, F)
    if on('LOOK.name') and F.get('#status') and 'Status' in F.get('IMPLEMENTAUDIT_PHASE_DONE', empty())['fields']: refuse(F['#status'], 'a further "Status" stands in a section of its own', 'keep one true Status in IMPLEMENTAUDIT_PHASE_DONE, and write "Note:" for a remark only')
    return F
def known(kind):
    """the lists that the look rule uses, computed from the description"""
    parts = [kind['pre']] + kind['parts']; F = dict(kind['lines'])
    def add(k, rule):
        if k in kind['lines']: return
        if k not in F: F[k] = Rec(rule)
        elif rule not in F[k].rules: F[k].rules.append(rule)
    for p in parts:
        for k, r in p.fields.items(): add(k, r)
        for k in getattr(p.item, 'names', ()): add(k, None)
        for t in p.tables:
            for k in t.keys: add(k, (getattr(t.row, 'rules', None) or {}).get(k))
    kind['words'] = {w for k in F if re.fullmatch('[a-z0-9_]+', k) for w in k.split('_')}
    kind['known'] = F; kind['deciding'] = {k: r for k, r in F.items() if k in kind['lines'] or not anytext(r)}
    whole = [re.escape(k) for k, r in kind['lines'].items() if r.bars]
    kind['whole'] = re.compile(r'(?<=[^\s>*+-])[^\w|]*[ \t](?:[^\w|]*)(%s)[ \t]*:[ \t]+[^|]*\|[ \t]*[\w-]+[ \t]*:' % '|'.join(whole)) if whole else None
    deep = [r'[\s_-]+'.join(re.escape(w) for w in key(k).split()) for k, r in F.items() if re.search('[ _-]', k)]
    kind['deep'] = re.compile(r'(?<![\w-])(%s)(?:[*_`~"\')\]]*)[ \t]*[:|=]' % '|'.join(sorted(deep, key=len, reverse=True))) if deep else None
    return kind
# ==================== part 2: the allowed forms ====================
HANDOFF_MARKERS = ('AUDIT_HANDOFF', 'ANDON_HANDOFF', 'FAILURE_HANDOFF')
PROTOCOL = ('AUDIT_START', 'AUDIT_VERIFY', 'AUDIT_GAPS', 'AUDIT_COMPLETE', 'IMPLEMENTAUDIT_RUN_COMPLETE', *HANDOFF_MARKERS, 'IMPLEMENTAUDIT_PHASE_START', 'IMPLEMENTAUDIT_PHASE_VERIFY', 'IMPLEMENTAUDIT_PHASE_DONE', 'AGENTS_UPDATE_DECISION', 'CONTINUITY_DECISION', 'IMPLEMENTAUDIT_PAUSE', 'IMPLEMENTAUDIT_RESPEC_IMPACT_SET')
def one_of(*vals, fold=False, code=True):
    """code: the value may stand between code marks. Not where today's check only knows the plain word"""
    ok = {v.casefold() for v in vals} if fold else set(vals)
    def v(x, n, k):
        x = bare(x) if code else x
        if (x.casefold() if fold else x) not in ok: refuse(n, '"%s" has the value "%s"' % (k, x[:60]), 'use one of: ' + v.say)
    v.code = code; v.say = ' / '.join('"%s" (not filled in)' % x if ' / ' in x else x for x in vals) + ', without code marks' * (not code); return v
REMARK = r'(?:: \S.*| \(.*\)| [-\u2013\u2014] \S.*)'
def word(x): return bare(re.sub(REMARK + '$', '', bare(x)))      # the word in front of its remark, with or without code marks
def status(*vals, advice=''):
    """the state of a phase; a remark may follow behind a colon, in brackets or behind a dash, but not behind a word that finishes the phase. advice: what the refusal of such a remark says besides"""
    f = one_of(*vals, fold=True)
    def v(x, n, k):
        w = word(x)
        try: f(w if w.casefold() not in FIN + ('deferred',) else x, n, k)
        except Refuse as e:
            if not advice or w.casefold() not in FIN: raise
            raise Refuse('%s. %s' % (e, advice)) from None
    v.code = True; v.say = f.say + '; behind a word that leaves the phase open a remark may follow, as in `blocked: waits for \u2026` or `blocked (\u2026)`'; return v
def rx(pattern, what, code=True):
    """code: the value may stand between code marks. Not where today's check would then take it for something else"""
    def v(x, n, k):
        x = bare(x) if code else x
        if not re.fullmatch(pattern, x): refuse(n, '"%s" has the value "%s"' % (k, x[:60]), 'write ' + what)
    v.code = code; v.say = what; return v
def nonempty(x, n, k):
    if not x.strip(): refuse(n, '"%s" has no value on its line' % k, 'write the value on the same line')
nonempty.say = 'any text'
def cols(**rules):
    """value rules for the columns of a table; the key is the column name in lower case with _ for a blank"""
    def row(r, n, rows):
        for k, f in rules.items():
            k = k.replace('_', ' ')
            if k in r: f(r[k], n, k)
    row.keys = tuple(k.replace('_', ' ') for k in rules); row.rules = {k.replace('_', ' '): f for k, f in rules.items()}; return row
SHA = rx(r'[0-9a-f]{40}', 'a full commit id of 40 characters'); HASH = rx(r'[0-9a-f]{64}', 'a SHA-256 of 64 characters'); INT = rx(r'[0-9]{1,9}', 'a number, without code marks', code=False); YN = one_of('yes', 'no', fold=True)
def bars(*need, first=r'\S.*', values={}):
    """`<id> | key: value | key: value`: every part has a name, no name twice, the needed ones are there"""
    def v(x, n, k):
        if on('END.second') and '\\|' in x: refuse(n, '"%s" holds an escaped bar' % k, 'write "/" or a word; the bar separates the parts of a record')
        s = ([''] if first is None else []) + [p.strip() for p in x.split('|')]; names = []
        if first is None: pass
        elif not re.fullmatch(first, s[0]) or (on('END.second') and any(re.search(r'(?i)\b%s\b[ \t]*[:=]' % re.escape(a), s[0]) for a in need)): refuse(n, '"%s" begins with "%s"' % (k, s[0][:40]), 'begin with its id, then " | name: value"')
        for p in s[1:]:
            m = re.match(r'([A-Za-z][A-Za-z0-9_-]*):[ \t]+(\S.*)$', p)
            if not m: refuse(n, '"%s" has a part that is not "name: value": %s' % (k, p[:40]), 'write every part between the bars as "name: value"')
            names.append(m.group(1))
            if m.group(1) in values and on('END.word'): values[m.group(1)](m.group(2), n, '%s … %s' % (k, m.group(1)))
            w = on('END.second') and next((a for a in need if re.search(r'(?i)(?<![\w-])%s[ \t]*[:=]' % re.escape(a), CODE.sub('', m.group(2)))), None)
            if w: refuse(n, '"%s" has a second "%s" inside the part "%s"' % (k, w, m.group(1)), 'keep one, each in a part of its own')
        for a in names:
            if names.count(a) > 1: refuse(n, '"%s" names "%s" twice' % (k, a), 'keep one')
            w = on('LOOK.name') and next((b for b in need if a != b and near(a, b, 5)), None)
            if w: refuse(n, '"%s" has the part "%s", which is not exactly "%s"' % (k, a, w), 'write "%s: value"' % w)
        for a in need:
            if a not in names: refuse(n, '"%s" has no "%s"' % (k, a), 'add "%s: value"' % a)
    v.need = need; v.say = ('`name: value | name: value | …`' if first is None else '`<id> | name: value | …`') + ', no name twice' + (', needs ' + ', '.join(need) if need else '') + ''.join('; %s: %s' % (a, r.say) for a, r in values.items()); return v
def items(pattern, what, folds=False, whole=None, inner=False):
    r = re.compile(pattern)
    def f(l, n, fa):
        if not LIST.match(l): return False
        m = r.match(l)
        if on('MARK.start') and (MARK.match(l) if '\\[' not in pattern or not m else MARK.match('- ' + (m.group(m.lastindex) or ''))): refuse(n, 'task or result mark in a part without results: ' + l[:60], 'results belong below IMPLEMENTAUDIT_PHASE_VERIFY')
        if not m: refuse(n, 'list item is not in the form of this part: ' + l[:60], 'write ' + what)
        if on('MARK.inner') and inner and INNER.search(unquoted(m.group(m.lastindex or 0))): refuse(n, 'task or result mark inside a list item: ' + l[:60], 'put it between code marks, or write a sentence without the mark')
        fa['items'].append(tuple(x or '' for x in m.groups()) if folds else m.groups()); return True
    def fold(t, n, fa): fa['items'][-1] = fa['items'][-1][:-1] + (((fa['items'][-1][-1] or '') + ' ' + t).strip(),)
    f.say = what; f.folds = folds; f.fold = fold; f.whole = whole; return f
def plain(f): f.folds = False; return f

# ---------- impact set
def carrier(r, n, rows):
    if r['#'] != str(len(rows) + 1): refuse(n, 'carrier number is "%s", expected %d' % (r['#'], len(rows) + 1), 'number the rows 1, 2, 3')
    if not re.fullmatch(r'applied|owner-assigned|out-of-scope\([^)]+\)|deferred\((?:deferred|transferred|owner-assigned|risk-accepted|validated-resolved):[^)]*[^)\s][^)]*\)', r['status']): refuse(n, 'carrier status "%s"' % r['status'], 'use applied / out-of-scope(reason) / owner-assigned / deferred(WORD: ref) with one of the words deferred, transferred, owner-assigned, risk-accepted, validated-resolved')
    if not r['carrier'] or not r['evidence']: refuse(n, 'carrier row has an empty cell', 'fill Carrier and Evidence')
carrier.say = 'numbered 1, 2, 3; Carrier and Evidence are filled; Status: applied / owner-assigned / out-of-scope(reason) / deferred(WORD: ref), where WORD is deferred, transferred, owner-assigned, risk-accepted or validated-resolved'
NUM = {'Population size': INT, 'Literal count': INT, 'Stem/dirname additional count': INT, 'Replacement': one_of('yes', 'no', code=False)}
IMPACT = dict(name='impact', level=2, template='respec-impact-set.md', first='IMPLEMENTAUDIT_RESPEC_IMPACT_SET', lines={}, pre=Part('(before the first part)', 'pre'), parts=[
 Part('IMPLEMENTAUDIT_RESPEC_IMPACT_SET', 'm', req=True, fields={k: NUM.get(k, nonempty) for k in ('Change', 'Declared by', 'Population size', 'Enumeration method', 'Literal carriers', 'Literal count', 'Stem/dirname additional carriers', 'Stem/dirname additional count', 'Replacement', 'Replacement path')},
      tables=[Table('carriers', [['#', 'Carrier', 'Kind', 'Status', 'Evidence']], carrier, who='Carrier', what=('Status',))]),
 Part('Invariants carried forward', req=True, tables=[Table('invariants', [['#', 'Invariant', 'Enforced by', 'Present in replacement?', 'Evidence']], cols(**{'present_in_replacement?': one_of('yes')}), who='Invariant', what=('Present in replacement?',))])], decides=('status', 'replacement'))

# ---------- phase file
FIN = ('done', 'changed', 'verified', 'pass', 'complete', 'completed', 'closed'); UNF = ('blocked', 'deferred', 'unverified', 'open', 'pending', 'in progress', 'todo')
PH = {k: nonempty for k in ('Phase', 'Task', 'Type', 'Run root', 'Baseline ref', 'Owner/source', 'Audit object', 'Auditing operation', 'Terminal object state to prove', 'Thinking ref', 'Mandatory commands', 'Scarce resource budget', 'Rehearsal receipt', 'Rehearsal launch',
 'Rehearsal producer stub', 'Rehearsal command hash', 'Rehearsal terminal artifact', 'Rehearsal environment keys', 'Acceptance criteria', 'Evidence required', 'Depends on phases', 'unit_independence', 'change_class')}
PH['Scarce resource budget'] = rx(r'none|[1-9]\d* \S+', '"none" or "<number> <resource>"'); PH['unit_independence'] = rx(r'independent|ordered\(.+\)', '"independent" or "ordered(reason)"')
def step_fields_ok(body):
    """has the text behind "Step N: " the fields target:, change:, verify: and expected: in this order, each once and with a letter or digit behind it? Needs only re.
    A name counts at the start, behind ";" and behind a dash (en, em, or "-" and "--" between blanks; a no-break space is a blank). In code marks, quotes or brackets it is text, and so it is anywhere else"""
    def hide(m): return re.sub(r'[\W_]', '.', m.group(0))      # its words stay, but nothing in it separates
    text = re.sub(r'''(`+)(?!`).+?(?<!`)\1(?!`)|(?<!\w)(?:"(?:\\.|[^"\\])*"|'[^']*')(?!\w)|[\u201c\u201e][^\u201c\u201d]*[\u201c\u201d]''', hide, body); n = 1
    while n: text, n = re.subn(r'\([^()]*\)|\[[^\[\]]*\]|\{[^{}]*\}', hide, text)      # brackets from the inside out
    name = r'[*_]{0,3}(target|change|verify|expected):'; at = list(re.finditer(r'(?:^|;|[\u2013\u2014]|(?<!\S)--?(?=\s))\s*' + name, text))
    values = [text[a.end():b] for a, b in zip(at, [m.start() for m in at[1:]] + [len(text)])]
    return [m.group(1) for m in at] == ['target', 'change', 'verify', 'expected'] and all(re.match(r'[^;]*?[^\W_]', v) and not re.match(r'\s*' + name, v) for v in values)
def step(l, n, f):
    l = re.sub('^-\u00a0[ \t\u00a0]*', '- ', l); m = re.match(r'- Step (\d+): (.+)$', l)
    if not m:
        if LIST.match(l): refuse(n, 'list item is no step: ' + l[:50], 'write "- Step N: title — target: …; change: …; verify: …; expected: …"')
        return False
    if int(m.group(1)) != len(f['items']) + 1: refuse(n, 'step number %s, expected %d' % (m.group(1), len(f['items']) + 1), 'number the steps 1, 2, 3')
    if not step_fields_ok(m.group(2)): refuse(n, 'step %s has not target, change, verify and expected in this order' % m.group(1), 'write "- Step N: title — target: …; change: …; verify: …; expected: …" on one line')
    if on('MARK.inner') and INNER.search(unquoted(m.group(2))): refuse(n, 'task or result mark inside a step: ' + l[:60], 'write the step without the mark')
    f['items'].append(m.groups()); return True
step.say = '"- Step N: title \u2014 target: \u2026; change: \u2026; verify: \u2026; expected: \u2026" on one line, numbered 1, 2, 3'
plain(step); step.look = re.compile('^' + DECO + r'Step[ \t]+\d+[ \t]*[:.)].*\btarget:.*\bchange:', re.I)
BAD = r'(?:fail(?:ed|s|ure)?|pending|open|blocked|unverified|unresolved|skipped|partial|to[- ]?do|not (?:run|tested|checked|verified|done))'
LIKE = re.compile(r'[ \t]*[^\w\s>|\[(`"\'*][ \t]'); RESLINK = re.compile(r'[ \t]*(?:[-*+\u2022]|\d+[.)])[ \t]*\[[ \t]*(?:%s)[ \t]*\]\(' % WORDS, re.I)
def result(l, n, f):
    w = CODE.sub('x', l)
    if on('MARK.words') and (LIST.match(l) or LIKE.match(l)) and (re.search(r':[ \t]*[*_]*(?:FAIL(?:ED)?|BLOCKED|PENDING|SKIPPED)[*_.]*[ \t]*\(.*\)$', w) or re.match(r'(?i)[ \t]*\S+[ \t]+[*_`~"(]*(?:\[?%s\]?|PASS(?:ED)?)(?:[*_`~")]*[ \t]*(?:[:\u2013\u2014-]|$))' % BAD, l) or re.match(r'[ \t]*\S+[ \t]+[*_]*(?:FAIL(?:ED)?|PASS(?:ED)?|BLOCKED|PENDING|SKIPPED)\b', l) or re.search(r'(?i):[ \t]*[*_`]*%s[*_`.]*$' % BAD, w) or re.match(r'[ \t]*\S+[ \t]+[*_`~"]+\[[^\]]*\](?!\()', l)): refuse(n, 'result line is not in the form the checker reads: ' + l[:50], 'write "- [pass] <criterion>: <evidence>" or "- [fail] <criterion>: <evidence>"')
    if not MARK.match(l) and not re.match(r'[ \t]*[-*+][ \t]*\[(?![^\]]*\]\()', l) and not RESLINK.match(l): return False
    if not on('MARK.start') and not re.match(r'[ \t]*[-*+][ \t]*\[', l): return False
    m = re.match(r'- \[(pass|fail|pending|pass\|fail)\] (\S.*)$', l)      # only pass counts as passed
    if not m: refuse(n, 'result line is not in the form the checker reads: ' + l[:50], 'write "- [pass] <criterion>: <evidence>" or "- [fail] <criterion>: <evidence>"')
    if on('END.second') and INNER.search(CODE.sub('', m.group(2))): refuse(n, 'two results on one line', 'give each result its own line')
    f['items'].append(m.groups()); return True
result.say = '"- [pass] <criterion>: <evidence>", one for each criterion in the same order; [fail], [pending] and [pass|fail] are read too, but only [pass] counts as passed'
plain(result)
def loose_result(l, n, cs):
    # a cell counts if it is a result, not if it tells about one ("fails, exit 1")
    if on('MARK.words') and any(re.fullmatch(r'(?i)[*_`~"]*(?:\[[ \t]*%s[ \t]*\].*|%s[*_`~".]*(?:[ \t]*\(.*\))?[*_`.]*)' % (BAD, BAD), x) or MARK.match(x) for x in cs or ()): refuse(n, 'a result in a table is not read', 'write "- [fail] <criterion>: <evidence>" on a line of its own')
    if on('MARK.words') and INNER.search(CODE.sub('', l)): refuse(n, 'result inside a line: ' + l[:60], 'write "- [fail] <criterion>: <evidence>" on a line of its own, or put the mark between code marks')
def unit(l, n, f):
    m = re.match(r'[ \t]*-[ \t]+Unit[ \t]+\d+[ \t]*:[ \t]*(.*)$', l, re.I)
    if m: f['items'].append(m.groups())
    return bool(m)
unit.say = '"- Unit N: text"; from three units on the header needs unit_independence and change_class'
plain(unit); unit.look = re.compile('^' + DECO + r'[-*+]?Unit[ \t_-]*\d+\\?' + SEP.pattern, re.I)
ROW = ('claim', 'evidence', 'coverage', 'capture', 'range', 'omission', 'population_definition', 'population_size', 'examined_count', 'enumeration_source')
CAPTURE = re.compile(r'''capture:\s*(?:"[^"]*"|'[^']*')(?=\s*(?:;|$))''', re.I)      # a quoted capture is one file name and its text is data. As the owner of these fields reads it (_segments), it closes at the next quote of its kind, and only blanks may follow before the field ends; any other quote hides nothing
def claim_row(l, n, f):
    if not re.match(r'- claim: \S', l): return False
    seen = []; end = 0
    for m in re.finditer(r'(?<![\w-])(%s)[ \t]*[:=]' % '|'.join(ROW), CODE.sub(lambda x: 'x' * len(x.group(0)), l), re.I) if on('END.second') else ():
        a = m.group(1)
        if m.start() < end: continue      # a word of that file name
        if a in seen or l[m.start() - 2:m.end() + 1] != ('; ' if seen else '- ') + a + ': ': refuse(n, 'claim row holds "%s" twice, or not as "; %s: value"' % (a, a), 'write "- claim: text; evidence: text; coverage: full; capture: file", each name once')
        seen.append(a); q = CAPTURE.match(l, m.start()); end = q.end() if q else end
    if on('END.second') and l.endswith(';'): refuse(n, 'claim row goes on behind its last ";"', 'write the whole row on one line')
    f['items'].append((l[2:],)); return True
claim_row.say = '"- claim: text; name: value; …" with the names %s, each once' % ', '.join(ROW[1:])
plain(claim_row); claim_row.look = re.compile('^' + DECO + r'[-*+]?(?:claim|coverage|capture|population_definition|population_size|examined_count|enumeration_source)\\?' + SEP.pattern, re.I)
COMMAND = items(r'-(?: (\S.*))?$', '"- command \u2014 property: \u2026; \u2026; expected: \u2026" with these names in small letters; a remark is a plain sentence without a list mark', folds=True, inner=True)
COMMAND_NAMES = 'property|scope|expected|claim|coverage|capture|range|omission|acceptance|population_definition|population_size|examined_count|enumeration_source|paraphrase_control|inversion_control|forbidden_instruction_phrases'
COMMAND_TAIL = re.compile(r'\s[\u2014-]\s+(?=(?:%s)\s*[:=])|;\s*(?=(?:property|coverage|capture|expected)\s*[:=])' % COMMAND_NAMES, re.I)      # here the fields of a command begin, as their owner reads them (COMMAND_METADATA_BOUNDARY); each further one stands behind ";"
def small(x):
    """a copy of the command, only to look at, with the names of its fields in small letters, because their owner compares them so (shared_fields); and these names as they are written, each with its separator. Every other word stays as it is, and what stands between quotation or code marks is text, no field"""
    t = re.sub(r'''(`+)(?!`).+?(?<!`)\1(?!`)|"(?:\\.|[^"\\])*"|(?<!\w)'[^']*'(?!\w)|[\u201c\u201e][^\u201c\u201d]*[\u201c\u201d]''', 'x', x); m = COMMAND_TAIL.search(t); a = m.end() if m else len(t); have = []
    def name(k): have.append((k.group(2), k.group(3))); return k.group(1) + k.group(2).lower()
    return t[:a] + re.sub(r'((?:^|;)\s*)(%s)(?=(\s*[:=]))' % COMMAND_NAMES, name, t[a:], flags=re.I), have
def expects(x, n):
    """does the command say what is expected? A row with all names in small letters is judged as ever. "Expected" counts too, but only as a field with a value, in a row where every name has its colon directly behind it. With a capital letter in any name, no name may stand twice"""
    t, have = small(x); low = [a.lower() for a, _ in have]
    if not re.search(r'\bexpected: ?\S', x) and not (re.search(r'\bexpected: ?[^\s;]', t) and all(s == ':' for _, s in have)): return False
    two = next((a for a in low if low.count(a) > 1), None) if low != [a for a, _ in have] else None
    if two: refuse(n, 'command holds "%s" twice; small and capital letters count as the same name' % two, 'keep one')
    return True
ROW_FIELD = re.compile(r'(?<![\w:-])(?:property|scope|expected|claim|coverage|capture|range|omission|acceptance)\s*:(?=\s|$)', re.I)      # a field anywhere in a command row, as the owner of these rows looks for it
ROW_END = re.compile(r'##\s|---$')      # a line that ends a command row for that owner, also when it is indented
def fields_below(x, n, seg, i):
    """x is a command without a field on its own line: does one stand in the indented lines below it? They are the lines that read_part folds, up to one that ends the row; here they are only looked at. If such a line ends the row, it must be complete before it"""
    t = x; j = i + 1
    while j < len(seg) and seg[j][1][:1] in (' ', '\t') and not (LIST.match(seg[j][1]) or fence(seg[j][1]) or ROW_END.match(seg[j][1].strip())): t += ' ' + seg[j][1].strip(); j += 1
    return j > i + 1 and not ROW_FIELD.match(x) and bool(ROW_FIELD.search(t) or COMMAND_TAIL.search(t)) and (j == len(seg) or not ROW_END.match(seg[j][1].strip()) or expects(t, n))
def command(l, n, f, seg=(), i=0):
    # behind "- [ ]", "*", "+", ">" or a number it is a command if it has one of the fields, in small or in capital letters. They may also begin in the indented lines below it; then a box holds a blank, x, X or nothing
    m = re.match(r'(?:-[ \t]+\[[ \txX]?\]|[*+>]|\d+\.)[ \t]+(\S.*)$', l); x = m.group(1) if m else ''
    own = any(re.match(r'\S.*(?<![\w-])(?:property|scope|expected|claim|coverage|capture|range|omission|acceptance):', t) for t in (x, small(x)[0])) or (x and not re.match(r'-[ \t]+\[\t', l) and fields_below(x, n, seg, i))
    return COMMAND('- ' + x if own else l, n, f)
command.say = '"- command \u2014 property: \u2026; \u2026; expected: \u2026"; these names in small letters; a long one may go on in indented lines. Instead of "-" also "- [ ]", "*", "+", ">" or "1.", if the line has one of these fields'
command.look = re.compile(r'.*(?<![\w-])property: ?\S.*;[ \t]*(?:scope|expected|acceptance|coverage|capture): ?\S')
command.folds, command.fold, command.whole = True, COMMAND.fold, expects
ANDON = [Part(x, 'm', notes=True, soft=True, watch=loose_result) for x in ('ANDON_PROBE', 'ANDON_ESCALATE', 'ANDON_HANDOFF')] + [
 Part('Andon:', 'm', notes=True, soft=True, watch=loose_result, lines=[re.compile(r'(?:Status|Class|Blocker|Failing check|Owner/source|Next concrete action):(?: .*)?$')])]
def bold_phase(lines):
    # the label of the phase line may be in bold type; above the first part only
    top = next((i for i, l in enumerate(lines) if l.startswith('## ')), len(lines))
    return [re.sub(r'^(?:(?:\*\*|__)Phase(?::(?:\*\*|__)|(?:\*\*|__):)[ \t\u00a0]*|Phase:\u00a0[ \t\u00a0]*)(?=\S)', 'Phase: ', l) for l in lines[:top]] + lines[top:]
PHASE = dict(name='phase', head=PH, alias=bold_phase, level=2, folds=True, cut=True, again=tuple(p.name for p in ANDON), template='phase-goal.txt', lines={k: Rec(nonempty, many=True, bars=True) for k in ('external-kind', 'external-mutation-record', 'artifact-identity', 'collision-receipt', 'external-evidence')}, pre=Part('(before the first part)', 'pre', fields=dict(PH), notes=True, lines=[re.compile('Reconciliation status:.*')]), parts=[
 Part('IMPLEMENTAUDIT_PHASE_START', 'm', req=True, fields=PH, own=True, lines=[re.compile('Reconciliation status:.*')]),
 Part('Why', notes=True), Part('Current state excerpts', notes=True), Part('Work', req=True, notes=True, item=unit),
 Part('Implementation steps', req=True, tail=r' \(.*\)', item=step, lines=[re.compile(r'^  mutation-authority: \{.*\}$')]),
 Part('Scope boundaries', req=True, notes=True, fields={'Mutation scope': rx(r'\{"in": ?\[.*\], ?"out": ?\[.*\]\}', '{"in":["path"],"out":["path"]}')}), Part('STOP conditions', req=True, notes=True, tail=r' \(.*\)'),
 Part('Acceptance criteria', req=True, tail=r' \(.*\)', item=items(r'- (?:\[([ xX])\] )?(\S.*)$', '"- criterion" or "- [ ] criterion" or "- [x] criterion"', inner=True)),
 Part('Mandatory commands', req=True, tail=r' \(.*\)', item=command),
 Part('Evidence required', req=True, notes=True, tail=r' in transcript| \(.*\)', item=claim_row), Part('Rollback / defer path', req=True, notes=True), Part('Maintenance notes', notes=True),
 Part('IMPLEMENTAUDIT_PHASE_VERIFY', 'm', item=result, notes=True, watch=loose_result, lines=[re.compile('Reconciliation:.*')]), *[Part(x, 'm', notes=True, fields={'Decision': None}) for x in ('AGENTS_UPDATE_DECISION', 'CONTINUITY_DECISION')],
 *ANDON, Part('IMPLEMENTAUDIT_PHASE_DONE', 'm', fields={'Status': status(*FIN, *UNF, 'done / changed / blocked / deferred / unverified', advice='If the whole phase passed, move the remark to Evidence. Otherwise reopen the phase'), 'Evidence': None, 'Follow-up': None, 'Owner decision': nonempty}, own=True)], decides=('status', 'outcome', 'result', 'verdict'), marks='results belong below IMPLEMENTAUDIT_PHASE_VERIFY as "- [pass] <criterion>: <evidence>"; elsewhere write a sentence without the mark')

# ---------- STATE.md
CUR = ('Run root', 'Phase', 'Status', 'Audit object state', 'Route', 'Owner/source', 'Baseline ref', 'Last check', 'Next action', 'Continuity decision', 'Authorization state', 'Blocker', 'Containment', 'Next probe', 'Re-entry condition', 'Handoff basis', 'Handoff evidence',
 'Current checkpoint', 'Last completed step', 'Pause reason', 'Resume point', 'Pause trigger', 'Pause phase context', 'Stop source', 'Interruption point', 'Interruption log', 'Pending decision')
PAUSED = {'Phase': rx(r'[1-9]\d*.*', 'the number of the phase, more text may follow'), 'Status': one_of('paused at boundary', 'paused mid-step'), 'Last completed step': nonempty, 'STATE.md': rx(r'updated|not updated \(.+\)', 'updated / not updated (reason)')}
def current(r, n, rows):
    k = r['field']
    if not k: refuse(n, 'row without a field name', 'fill the Field cell')
    if any(near(x['field'], k, 5) for x in rows): refuse(n, 'field "%s" stands twice in "Current phase"' % k, 'keep one row')
    for q in CUR:
        if k != q and near(k, q, 5): refuse(n, 'field "%s" is not exactly "%s"' % (k, q), 'write "%s"' % q)
    if k not in CUR: own_name(STATE, n, k + ':')
    if k == 'Status': one_of('open', 'READY_TO_DISPATCH', 'IN_PHASE', 'PAUSED', 'BLOCKED', 'INTERRUPTED', 'DONE')(r['value'], n, k)
    if k == 'Pause trigger': one_of('clarification', 'owner-authority', 'external-wait', 'user-interruption')(r['value'], n, k)
    if k == 'Pause phase context': one_of('IN_PROGRESS', 'OUTSIDE_PHASE')(r['value'], n, k)
    if k == 'Audit object state' and near(r['value'], 'terminal verified closure') and r['value'] != 'terminal verified closure': refuse(n, 'value "%s"' % r['value'], 'write "terminal verified closure"')
current.rules = {'Status': one_of('open', 'READY_TO_DISPATCH', 'IN_PHASE', 'PAUSED', 'BLOCKED', 'INTERRUPTED', 'DONE'), 'Pause trigger': one_of('clarification', 'owner-authority', 'external-wait', 'user-interruption'), 'Pause phase context': one_of('IN_PROGRESS', 'OUTSIDE_PHASE'), 'Audit object state': (lambda r: lambda x, n, k: r(x, n, k))(one_of('open', 'terminal verified closure'))}
current.say = 'no field twice; a closed run has the audit object state "terminal verified closure" in exactly these words'
@plain
def inputs(l, n, f):
    if not LIST.match(l): return False
    m = re.match(r'- (Superseded plans|Cycle-accounted plans|Closure evidence|Steer directory): (\S.*)$', l)
    if not m: refuse(n, 'list item is none of the four checker inputs: ' + l[:50], 'write "- <name of the input>: <its paths, or none>", or move it to a section of its own')
    if any(x[0] == m.group(1) for x in f['items']): refuse(n, 'input "%s" stands twice' % m.group(1), 'keep one')
    f['items'].append(m.groups()); return True
inputs.say = '"- <name of the input>: <its paths, or none>", each once: Superseded plans, Cycle-accounted plans, Closure evidence, Steer directory'
def input_row(r, n, rows):
    one_of('Superseded plans', 'Cycle-accounted plans', 'Closure evidence', 'Steer directory')(r['input'], n, 'Input')
    if any(x['input'] == r['input'] for x in rows): refuse(n, 'input "%s" stands twice' % r['input'], 'keep one')
input_row.say = 'the four inputs of the closing check, each once'
OUT = rx(r'resolved|escalated \(cites #\d+(?:, ?#\d+)*\)|blocked \(.+\)|open \(rerun pending\)', 'resolved / escalated (cites #N) / blocked (handoff condition) / open (rerun pending)')
W = ('unresolved', 'pending', 'deferred', 'transferred', 'owner-assigned', 'risk-accepted', 'validated-resolved'); DISP = rx(r'(?:%s)(?: \([^()]+\))?|SUPERSEDED_BY_CONCURRENT_MUTATION' % '|'.join(W), ' / '.join(W) + ', a remark in brackets may follow; or SUPERSEDED_BY_CONCURRENT_MUTATION')
IDENT = rx(r'requested_model: \S[^|]* \| actual_model: \S[^|]* \| evidence: (?:self-report|host-event:\S+) \| claims: (?:bound|IDENTITY_UNBOUND)', 'requested_model: … | actual_model: … | evidence: self-report (or host-event:<id>) | claims: bound (or IDENTITY_UNBOUND)')
EXT = {k: Rec(nonempty, many=True, bars=True) for k in ('artifact-identity', 'collision-receipt', 'external-evidence', 'external-kind', 'external-mutation-record', 'external-authorization-grant', 'publication-identity', 'blocker', 'lane-status', 'successor-review')}
MANY = {'claim': bars('status', values={'status': one_of('verified', 'not-applicable', 'unverified', 'failed')}), 'residual': bars('disposition', values={'disposition': DISP, 'consequential': YN}), 'reanchor-finding': bars('disposition', values={'disposition': one_of('reanchored')}), 'resource-exhausted': bars(), 'automatic-effect-preflight': bars('event', 'ref', 'workflows', 'effects', 'post-state-readback', 'excluded-outcomes', first=None), 'deferral-resolution': bars(), 'resolved-history': bars(), 'mutation-return': bars('exit')}
LEDGER = Table('ledger', [['#', 'Finding', 'Priority', 'Action', 'Status', 'Evidence', 'Depends on', 'Follow-up'], ['#', 'Finding', 'Priority', 'Owner/source', 'Action', 'Status', 'Evidence', 'Follow-up']], cols(status=nonempty), free=('Finding', 'Status'), who='Finding', what=('Status',))
def instr(r, n, rows):
    for k, v in instr.rules.items(): v(r[k.casefold()], n, k)
    if r['instr'] and any(x['instr'] == r['instr'] for x in rows): refuse(n, 'instruction "%s" stands twice' % r['instr'], 'keep one row for each instruction and change its Status')
instr.say = 'each instruction once'
instr.rules = {'Kind': one_of('one-shot-action', 'standing-constraint', 'standing-authorization', 'persistent-objective', 'query-or-information-request'), 'Status': one_of('active', 'satisfied', 'superseded', 'revoked', 'expired', 'ambiguous')}
INSTR = Table('instructions', [['Instr', 'Reference', 'Kind', 'Authority', 'Subject', 'Issued epoch', 'Status', 'Status evidence', 'Supersedes/by', 'Scope end']], instr)
CURRENT = Table('current', [['Field', 'Value']], current, keys=CUR, bare=True, who='Field', what=('Value',))
inputs.names = ('Superseded plans', 'Cycle-accounted plans', 'Closure evidence', 'Steer directory')
def open_ends(lines):
    # the rows "Next action" and of the current epoch may lack the bar at their end, the epoch also its cell for notes
    e = next((m.group(1) for l in lines for m in [re.match(r'Current epoch:[ \t]*(\w+)$', l)] if m), 'none')
    lines = [l + ' |' if cells(l) is None and re.match(r'\|[ \t]*(?:Next action|%s)[ \t]*\|[ \t]*\S' % re.escape(e), l) else l for l in lines]
    return [l + ' |' if re.match('[A-Za-z]', e) and re.match(r'\|[ \t]*%s[ \t]*\|' % re.escape(e), l) and len(cells(l)) == 5 else l for l in lines]
def sample(kind, p, seg, i, F):
    """is this row "Next action" below "## Notes" only a sample? It is set in from the margin and stands alone in that section, so nothing there gives it another meaning; the table "Current phase" above it says the Status, the Phase and a next action itself, so the row replaces nothing; and the run is not over, so no closure rests on passing over it. Its text is plain: no value of a field that decides, no phase, no end and no word that decides something in this file. Every other row stays refused, also "Audit object state": a run is closed on that field, and a sample of it cannot be told from a state that was written in the wrong place"""
    n, l = seg[i]; cs = cells(l); v = cs[-1]; live = {r['field']: r['value'] for r in F.get('Current phase', empty())['tables'].get('current', [])}
    if p.name != 'own section: Notes' or l[0] == '|' or len(cs) != 2 or cs[0] != 'Next action' or sum(bool(x) for _, x in seg) != 1: return False
    if live.get('Status', 'DONE') == 'DONE' or F['#last'].endswith('_COMPLETE') or not live.get('Phase') or NIL.fullmatch(live.get('Next action', '')): return False
    if not sentence(v) or 'phase' in key(v) or linked(v) != '' or ending(v, True) or any(fits(r, v, True) for r in FIXED.values()) or set(re.findall(r'\w+', key(v))) & set(kind['decides']): return False
    try: stray(kind, p, n, v, True)
    except Refuse: return False
    NOTES.append('%s, line %d: the row "Next action" below "## Notes" is a note, so it was not counted; the table "Current phase" says the next action' % (kind['name'], n)); return True
FRAME = '# Derivative native guard input'      # read-canonical-pair.py writes this view: the current epoch in front, then the kept lines of the old STATE.md
STATE = dict(name='state', alias=open_ends, again=('Occurrence resolution and residuals',), level=2, template='STATE.md', ends=('AUDIT_COMPLETE', 'IMPLEMENTAUDIT_RUN_COMPLETE', *HANDOFF_MARKERS),
 lines=dict(EXT, **{k: Rec(v, many=True, bars=True) for k, v in MANY.items()}, **{'Commit authorized': Rec(YN), 'Push authorized': Rec(YN), 'Tag/release/publication/provenance authorized': Rec(YN), 'Current epoch': Rec(rx(r'G(?!0000)[0-9A-F]{4}|e\d+', 'G and four uppercase hexadecimal digits, as in G0001 (older files: e01)')),
  'Occurrence resolution': Rec(one_of('not-applicable', 'unresolved', 'partially-resolved', 'resolved'), each=True), 'model-identity': Rec(IDENT, many=True, bars=True), 'cold-review': Rec(bars('disposition', 'attestation', 'base_sha', 'head_sha', first=None), many=True, bars=True), 'SUPERSEDED_BY': Rec(nonempty), 'PARALLEL': Rec(nonempty, many=True), 'Mechanism-replacement decision': Rec(nonempty, many=True)}),
 pre=Part('(before the first part)', 'pre', notes=True, tables=[CURRENT, INSTR]), parts=[
 Part('Current phase', req=True, tables=[CURRENT], own=True), Part('Audit object state', own=True),
 Part('Runtime artifacts', notes=True, tail=r'\W.*', tables=[Table('artifacts', [['Artifact', 'Status', 'Notes']])]),
 Part('Ledger', own=True, tables=[LEDGER]),
 Part('Andon log', own=True, req=True, tables=[Table('andon', [['#', 'Occ', 'Phase', 'Class', 'Abnormality', 'Countermeasure', 'Rerun evidence', 'Outcome'], ['#', 'Phase', 'Class', 'Abnormality', 'Countermeasure', 'Rerun evidence', 'Outcome']], cols(outcome=OUT), who='Abnormality', what=('Outcome',))]),
 Part('Occurrence resolution and residuals', own=True, fields={'Final closure checker inputs': rx('', 'the inputs below it, one on each line')}, tail=r'\W.*', item=inputs, tables=[Table('residuals', [['Residual', 'Consequential', 'Disposition', 'Owner / policy ref', 'Evidence']], cols(consequential=one_of('yes', 'no', fold=True), disposition=DISP), who='Residual', what=('Disposition', 'Consequential'))]),
 Part('Final closure checker inputs', own=True, item=inputs, tables=[Table('inputs', [['Input', 'Value']], input_row)]),
 Part('Execution identity', notes=True),
 Part('Context epochs and instruction applicability', own=True, tail=r'\W.*', tables=[Table('epochs', [['Epoch', 'Boundary provenance', 'Established at', 'Repo identity', 'Reconciled', 'Notes']]),
      INSTR]),
 Part('AGENTS_UPDATE_DECISION', own=True, fields={'Status': one_of('pending', 'updated', 'not warranted', 'OWNER DECISION'), 'Reason': None, 'Scope': None, 'Evidence location': None}),
 Part('CONTINUITY_DECISION', own=True, fields={'Status': one_of('pending', 'none', 'updated', 'deferred', 'OWNER DECISION'), 'Reason': None, 'Destination': None, 'Evidence boundary': None}),
 Part('Local git trace', notes=True, own=True, strict=True), Part('Run terminal disposition', notes=True), Part('IMPLEMENTAUDIT_PAUSE', 'm', fields=PAUSED, own=True)], decides=('status', 'outcome', 'disposition', 'authorized', 'authorised', 'authorization', 'authorisation', 'approved', 'allowed', 'permitted'), sample=sample)

# ---------- closing report
ONCE = {'AUDIT_START_ANCHOR': SHA, 'AUDIT_VERIFY_ANCHOR': SHA, 'REANCHOR_DISPOSITION': one_of('unchanged', 'per-finding'), 'REANCHOR_EVIDENCE': one_of('none', 'structured-rows'), 'equivalent_config_attempts': rx(r'\d+/\d+', 'two numbers, as in 1/1'),
 'stochasticity_budget': rx(r'\d+|none', 'a number or none'), 'stochasticity_budget_anchor': SHA, 'stochasticity_budget_path': nonempty, 'terminal_qualification': one_of('QUALIFIED', 'PROVISIONAL', code=False)}
COVER = re.compile(r'^re_verified / \(re_verified \+ trust_prior\) = \d+ / \(\d+ \+ \d+\) = (?:\d+/\d+|\d+(?:\.\d+)?)$')
def outside(l, direct):
    """a row that the checks read only outside a code block: its name, and whether it is refused in one. Any line that begins with one of the first two names is an attempt at such a row (check-closure-surface.sh 2607-2612), valid or not. The other two are read for the whole run only (validate-run-root.sh 1698-1702), where nothing but `lane-status: executed` alone may stand; the direct call just names them"""
    m = re.match(r'\s*(?:(deferral-resolution|resolved-history)\b|(successor-review|lane-status):)', l, re.I)
    return m and (m.group(1) or m.group(2), bool(m.group(1)) or not (direct or l.strip() == 'lane-status: executed'))
CLOSING = dict(name='closing', level=2, template='final-report.md', ends=HANDOFF_MARKERS, again=('AUDIT_START', 'AUDIT_VERIFY', 'AUDIT_GAPS'), cover=COVER, blocks='text', outside=outside, payload=('AUDIT_START', 'AUDIT_VERIFY', 'AUDIT_GAPS'),
 lines=dict(EXT, **{k: Rec(v) for k, v in ONCE.items()}, **{k: Rec(v, many=True, bars=True) for k, v in MANY.items()}),
 pre=Part('(before the first part)', 'pre', notes=True), parts=[Part(m, 'm', req=m != 'AUDIT_GAPS', notes=True) for m in ('AUDIT_START', 'AUDIT_VERIFY', 'AUDIT_GAPS', 'AUDIT_COMPLETE', 'IMPLEMENTAUDIT_RUN_COMPLETE')] + [Part(m, 'm', notes=True) for m in ('AGENTS_UPDATE_DECISION', 'CONTINUITY_DECISION')] + [Part('Verdict', notes=True, tail=False), Part('Findings Ledger', own=True, tables=[LEDGER])], decides=('status', 'outcome', 'disposition'), only=[(re.compile(r'(?!claim:).*\b(?:population_size|examined_count)`?: *`?\d'), 'census numbers stand outside a claim row; write them in the row "claim: <id> | …", as "| coverage: full | population_size: N | examined_count: N"')])
KINDS = {'impact': IMPACT, 'phase': PHASE, 'state': STATE, 'closing': CLOSING}

# ---------- permission files: a grant and the parameters of a call
def real_date(x, n, k):
    import datetime
    try: datetime.date.fromisoformat(x if re.fullmatch(r'\d{4}-\d\d-\d\d', x) else '?')
    except ValueError: refuse(n, '"%s" has the value "%s"' % (k, x[:40]), 'write a real date as 2026-01-31')
def bound_names(x, n, k):
    if not x: refuse(n, '"binds" has no value on its line', 'write the names of the bound parameters; leave the whole line out if the permission binds none')
    v = x.split(',')
    for a in v:
        if not re.fullmatch(r'[A-Za-z0-9_-]+', a): refuse(n, '"binds" holds "%s"' % a[:40], 'write only names with commas between them and no blank, as in "binds: repo,branch", and give each name its own line "repo: value"')
        if v.count(a) > 1: refuse(n, '"binds" names "%s" twice' % a, 'keep one')
bound_names.say = 'names with commas between them and no blank, as in "repo,branch"; each name needs its own line "name: value"'; real_date.say = 'a real date as 2026-01-31'
TEXT = rx(r'-?\d+\.\.-?\d+|(?!.*\.\.)(?!`[^`]*`$)[^|\s](?:[^|]*[^|\s])?(?:\|[^|\s](?:[^|]*[^|\s])?)*', 'a value, a choice "a|b" or a range "1..10", without code marks', code=False)
def RANGE(x, n, k):
    TEXT(x, n, k); m = re.fullmatch(r'(-?\d+)\.\.(-?\d+)', x)
    if m and int(m.group(1)) > int(m.group(2)): refuse(n, '"%s" has the range "%s", which runs backwards' % (k, x), 'write the smaller number first')
RANGE.say = TEXT.say
def grant_names(lines):
    b = ''; block = None
    for l in lines:
        if block: block = None if closes(l, block) else block
        elif fence(l): block = fence(l)
        elif l.startswith('binds:'): b = l[6:].strip(); break
    return {a: Rec(RANGE) for a in b.split(',') if re.fullmatch(r'[A-Za-z0-9_-]+', a) and a not in GRANT['lines']}
def param_names(lines): return {m.group(1): Rec(nonempty) for l in lines for m in re.finditer(r'(?:^|\|)[ \t]*(param\.[A-Za-z0-9_-]+):', l)}
ONLY = dict(quotes=True, heads=True)
GRANT = dict(name='grant', level=0, decides=('status', 'state', 'revoked', 'expired', 'superseded', 'withdrawn'), parts=[], pre=Part('(the whole file)', 'pre', **ONLY), more=grant_names, lines={'source': Rec(nonempty), 'issued_at': Rec(real_date), 'grant_quote': Rec(nonempty), 'scope': Rec(nonempty),
 'lifecycle': Rec(one_of('standing-authorization')), 'action': Rec(nonempty), 'binds': Rec(bound_names)})
INVOKE = dict(name='invocation', level=0, parts=[], pre=Part('(the whole file)', 'pre', **ONLY), more=param_names, blocks='text', lines={'action': Rec(nonempty), 'command': Rec(nonempty)})
INVOKE['pre'].only = [(re.compile(r'(?!#{1,6}[ \t]+[A-Za-z ]+$)' + DECO + r'param[._ \t-]', re.I), 'parameter in a layout that is not read; write "param.<name>: <value>" at the start of the line, the name with letters, digits, _ or -')]

# ---------- handoff packet
YES = one_of('yes', 'no'); YNA = one_of('yes', 'no', 'not-applicable'); T = nonempty
TRIGGER = one_of('owner-decision', 'unsafe-scope', 'missing-authorization', 'external-dependency', 'irreproducibility', 'missing-tool-or-access', 'no-bounded-countermeasure')
HANDOFF = dict(name='handoff', level=0, closed=True, parts=[], blocks='text', ends=('AUDIT_HANDOFF', 'ANDON_HANDOFF'), pre=Part('(the whole file)', 'pre', only=[(re.compile(r'(?:AUDIT|ANDON|FAILURE|IMPLEMENTAUDIT)_[A-Z_]+(?![\w./-])'), 'line begins with a protocol word but is no marker')], own=True, notes=True, strict=True, **ONLY), decides=('status', 'outcome'), lines=dict(
 {'packet_id': Rec(T), 'packet_version': Rec(T), 'sender_run_id': Rec(T), 'subject_repo': Rec(T), 'owner_acceptance': Rec(T), 'claimed_branch': Rec(rx(r'\S+', 'one branch name')), 'claimed_tree': Rec(rx(r'[0-9a-fA-F]{40}', 'a full tree id of 40 characters')),
  'packet_content_hash': Rec(rx(r'[0-9a-f]{64}|(?!(?i:(?:sha-?256[:=])?[0-9a-f]{32,})$)(?!\S*[0-9A-Za-z]{40})[^\s`]+', 'the SHA-256 of 64 small characters, without code marks (one other word is read too, but proves nothing)', code=False)), 'claimed_clean': Rec(YES), 'has_state_claims': Rec(YES), 'handoff_state': Rec(rx(r'[A-Za-z][A-Za-z_-]*', 'one word; only READY counts as ready')),
  'current_state_ref': Rec(rx(r'git:HEAD|git:[0-9a-fA-F]{40}|file:(?!\.{1,2}(?:/|#))[^/#\s][^/#]*(?:/(?!\.{1,2}(?:/|#))[^/#]+)*#sha256=[0-9a-fA-F]{64}', 'git:HEAD, git:<40 characters> or file:<path>#sha256=<64 characters>'))},
 **{k + '_present': Rec(YES) for k in ('implementation_identity', 'frozen_denominator', 'acceptance_oracle', 'reproduction_inputs', 'evaluator_schema_semantics', 'authority_stop_boundaries', 'exact_handoff_receipt')},
 **{k + '_present': Rec(YNA) for k in ('prior_evidence', 'rejected_non_evidence')},
 **{k: Rec(T) for k in ('provenance_ref', 'pending_effects_disposition', 'authority_capability_ref', 'discrepancy_state', 'receiver_live_verification')},
 **{'Phase': Rec(rx(r'(?:Phase )?[1-9]\d*(?:(?: of [1-9]\d*)?(?: ?[:(\u2013\u2014-].*)?)', 'the number of the phase, as in "2" or "2 of 3 — Name"'), three=True), 'Handoff trigger': Rec(TRIGGER, three=True)}, **{k: Rec(T, three=True) for k in ('Failing criterion', 'Probe and escalation history', 'Remaining blocker', 'Next owner action')}))

# ---------- evidence: a report bound to a commit, the list of files it depends on, the note of a long-running command
def anchors(lines, F):
    """today's check takes the first `Anchor: <id>` or `@<id>` of the whole text. It must be the one that is read as the anchor, and never one out of an example"""
    v = F['#lines']['fields'].setdefault('Anchor', []); at = F['#lines']['at'].get('Anchor', 0); first = shown = None
    for n, l in enumerate(lines, 1):
        for m in re.finditer(r'(?:Anchor: *|@)([0-9a-f]{7,})', l):
            if len(m.group(1)) != 40: refuse(n, 'commit id "%s" has not 40 characters' % m.group(1)[:44], 'write the full commit id')
            if on('END.anchor') and first is None and v and m.group(1) != v[0]: refuse(n, 'another commit id stands above the Anchor line and would be taken for it' if n < at else 'the Anchor line in line %d is not read by the check, this commit id would be taken for it' % at, 'put the Anchor line first, with one blank behind the colon')
            if on('END.anchor') and not v and not m.group(0).startswith('@'): refuse(n, 'anchor inside a line', 'write "Anchor: <commit id>" at the start of a line')
            if v or n not in F['#shown']: first = first or m.group(1)
            elif not first: shown = shown or (n, m.group(1))
    if on('END.anchor') and shown and shown[1] != first: refuse(shown[0], 'today\'s check would take the commit id in this example for the anchor', 'write the line "Anchor: <commit id>" above the example; an example binds nothing')
    if on('END.anchor') and v and not first: refuse(at, 'the Anchor line is not in the form that is read', 'write "Anchor: <commit id>" with one blank behind the colon')
    for n, l in enumerate(lines, 1):
        if on('END.anchor') and re.match(r'Bound-Surfaces-SHA256:', l) and not re.fullmatch('Bound-Surfaces-SHA256: [0-9a-f]{64}', l): refuse(n, 'the digest line is not in the form that is read', 'write one blank behind the colon and 64 characters')
    if not v and first: v.append(first)
    if not v: del F['#lines']['fields']['Anchor']
ARTIFACT = dict(name='artifact', says='evidence; only its anchor and its digest line were read', level=0, raw=True, check=anchors, single=('Bound-Surfaces-SHA256',), parts=[], lines={'Anchor': Rec(rx(r'[0-9a-f]{40}', 'a full commit id of 40 characters, without code marks', code=False), same=True), 'Bound-Surfaces-SHA256': Rec(rx(r'[0-9a-f]{64}', 'a SHA-256 of 64 small characters, without code marks', code=False))}, pre=Part('(the whole file)', 'pre', notes=True))
PATHLINE = re.compile(r'^[ \t]*(?![/\\]|[A-Za-z]:)(?!(?:.*[/\\])?\.\.(?:[/\\]|$))(?!(?:[-*+\u2022\u00b7\u25e6\u2023\u25aa\u2013\u2014]|\d+[.)])\s)(?!(?=[^#].*[ ])(?!.*[/\\])(?!.*\.[A-Za-z0-9]{1,8}$))(?!.*[<>])(?![|!~\']|#[ \t#])(?!.*(?:[,;:]|[ \t]#|[`"|]|\]\(|[ \t][\u2013\u2014-][ \t]|  |\t))\S.*$')
@plain
def pathline(l, n, f):
    if re.match(r'#(?:[ \t#]|$)', l): f['notes'] += 1; return True
    if not PATHLINE.match(l) or clean(l.strip()[:1] + l.strip()[-1:]) == '' or not clean(l.strip()[:1]) or not clean(l.strip()[-1:]): refuse(n, 'line is no path or glob relative to the repository: ' + l[:50], 'write one path per line without list mark, quotation marks or remark')
    f['items'].append((l.strip(),)); return True
pathline.say = 'one path or glob on each line, relative to the repository, without list mark, quotation marks or remark; a line that begins with "#" and a name is a path too, also with a blank in it ("#manual notes"), and only Git can tell whether it is there; "# " begins a remark'
MANIFEST = dict(name='manifest', level=0, bare=True, parts=[], lines={}, pre=Part('(the whole file)', 'pre', item=pathline))
SEC = rx(r'0*\d{1,9}[smhd]?', 'a time such as 90, 90s, 10m or 2h')
def quoted(p): return re.compile(r'(?P<q>["\'`]?)(?:%s)(?P=q)' % p)
SURF = r'(?:(?![/\\]|[A-Za-z]:)[^\s,{}"\'`]+?|"[^,{}"\'`]+"|\'[^,{}"\'`]+\'|`[^,{}"\'`]+`)'
WIN = {'surfaces': re.compile(r'\[\s*%s(?:\s*,\s*%s)*\s*\]' % (SURF, SURF)), 'opened_at': quoted('[0-9a-f]{40}|none'), 'closed_at': quoted('[0-9a-f]{40}|none'), 'chain': re.compile(r'[^\s"\'`]+|"[^"\'`]+"|\'[^"\'`]+\'|`[^"\'`]+`'), 'state': quoted('prepared|open|closed'),
 'opening_identity_receipt': quoted(r'[^\s"\'`/\\]+'), 'opening_identity_sha256': quoted('[0-9a-f]{64}|none'), 'closing_identity_receipt': quoted(r'[^\s"\'`/\\]+'), 'closing_identity_sha256': quoted('[0-9a-f]{64}|none')}
@plain
def window(l, n, f):
    m = re.match(r'[ \t]+(- )?([A-Za-z_0-9]+):[ \t]+(\S.*)$', l)
    if not m or m.group(2) not in WIN or bool(m.group(1)) != (m.group(2) == 'surfaces'): refuse(n, 'line of the verification window that is not read: ' + l.strip()[:50], 'begin each group with "  - surfaces: [a, b]" and give the other fields below it, indented')
    if not WIN[m.group(2)].fullmatch(m.group(3)): refuse(n, '"%s" has the value "%s"' % (m.group(2), m.group(3)[:50]), 'put a name with a blank between quotation marks' if ' ' in m.group(3) else 'see the form of the verification window')
    if m.group(1):
        f['items'].append({})
        for x in m.group(3).strip()[1:-1].split(','):
            x = x.strip().strip('"\'`').strip()
            if re.match(r'[/\\]|[A-Za-z]:', x) or '..' in re.split(r'[/\\]', x) or x in ('', '.'): refuse(n, 'surface "%s" lies outside the repository or names nothing' % x[:50], 'write a path or glob relative to the repository')
    elif not f['items']: refuse(n, '"%s" stands before the first "- surfaces:"' % m.group(2), 'begin with "  - surfaces: [a, b]"')
    if m.group(2) in f['items'][-1]: refuse(n, '"%s" stands twice in one group' % m.group(2), 'keep one')
    f['items'][-1][m.group(2)] = m.group(3); return True
def window_line(x, n, k): refuse(n, 'the verification window begins with a line of its own', 'write "verification_window:" alone on its line')
window_line.say = 'alone on its line, the groups stand below it'
window.say = '"  - surfaces: [a, b]" begins a group; below it, indented, each at most once: opened_at and closed_at (a commit id or none), chain, state (prepared / open / closed), opening_identity_receipt and closing_identity_receipt (a file name), opening_identity_sha256 and closing_identity_sha256 (or none)'
LAUNCH = dict(name='launch', level=0, indented=('verification_window:',), parts=[Part('verification_window:', 'm', item=window)], pre=Part('(the whole file)', 'pre', own=True, only=[(re.compile('^' + DECO + r'(?:verification[ _-]window|%s)[ \t*_`]*[:=]' % '|'.join(WIN), re.I), 'line of a verification window stands outside it or in another layout')], **ONLY),
 lines=dict({k: Rec(T) for k in ('command', 'owner/source', 'expected completion marker', 'expected_completion_marker', 'abort containment plan', 'abort_containment_plan')}, report_cadence_justification=Rec(), poll_budget=Rec(rx(r'[1-9]\d*', 'a number')), terminal_signal=Rec(rx(r'\S+', 'one word')),
 expected_duration=Rec(SEC), transport_timeout=Rec(SEC), verification_window=Rec(window_line), launch_mode=Rec(one_of('inline', 'detached')), report_cadence=Rec(one_of('per-item', 'on-failure-and-terminal', 'terminal-only'))))

# ---------- ROADMAP.md
ROADSTATE = status('open', 'ready', 'ready_to_dispatch', 'in_phase', 'in progress', 'in_progress', 'pending', 'paused', 'blocked', 'interrupted', 'dispatchable', 'finding_closure_pending', 'audit_handoff', 'handoff', 'unverified', 'deferred', 'active', 'todo', 'stale', 'drifted', 'fixed independently', 'rejected', *FIN)
REVIEW = rx(r'|PASS|(?:pending|GAP-REVISE|BLOCKED|OWNER DECISION|not[- ]applicable)' + REMARK + '?', 'PASS / GAP-REVISE / BLOCKED / OWNER DECISION / not applicable / pending, or leave the cell empty; a reason may follow behind a colon, but not behind PASS')
def phase_row(r, n, rows):
    k = next(iter(r))
    if k not in ('phase', '#'): refuse(n, 'the first column of the phase table is "%s"' % k, 'begin the table with "Phase" (its number) or with "#"')
    rx(r'[1-9]\d*', 'the number of the phase')(r[k], n, k)
    if any(x[k] == r[k] for x in rows): refuse(n, 'phase %s stands twice' % r[k], 'keep one row')
    ROADSTATE(r['status'], n, 'Status')
    if 'review' in r: REVIEW(r['review'], n, 'Review')
phase_row.say = 'the first column holds the number of the phase, no number twice'
PHASES = Table('phases', [['Phase', 'Objective', 'Owner/source', 'Depends on', 'Smoke A', 'Smoke B', 'Review', 'Status'], ['#', 'Phase', 'Depends on', 'Status']], phase_row, free=('Phase', 'Status'), keys=('Status', 'Review'), who='Phase', what=('Status', 'State', 'Review'))
phase_row.rules = {'Status': ROADSTATE, 'Review': REVIEW}
def phase_line(seg):
    """the first row of the phase table in a block: below its heading row, or a numbered row below none. The rows of another table are none"""
    own = True
    for i, (n, l) in enumerate(seg):
        if i + 1 < len(seg) and dashes(seg[i + 1][1]): own = PHASES.fits([key(c) for c in cells(l) or ()])
        elif own and re.match(r'[ \t]*\|[ \t]*`*[1-9]\d*`*[ \t]*\|', l): return n
ROADMAP = dict(name='roadmap', live=phase_line, level=2, template='ROADMAP.md', lines={}, pre=Part('(before the first part)', 'pre', notes=True, tables=[PHASES]),
 only=[(re.compile('^' + DECO + r'deliverables?[ \t*_`]*:[ \t]*\S', re.I), 'deliverable outside "## Deliverables"')],
 parts=[Part('Phases', tables=[PHASES], own=True), Part('Deliverables', exact=True, item=items(r'- `((?!(?:.*[/\\])?\.{1,2}(?:[/\\]|`))[^`]+)`$', '"- `path`", one path on each line'))], decides=('status', 'review', 'outcome', 'depend', 'depends', 'dependency', 'dependencies'), instead={x: 'write the column as "Depends on"' for x in ('depend', 'depends', 'dependency', 'dependencies')})
KINDS.update(roadmap=ROADMAP, grant=GRANT, invocation=INVOKE, handoff=HANDOFF, artifact=ARTIFACT, manifest=MANIFEST, launch=LAUNCH)

# ==================== part 3: what the facts decide (beside the other checkers; it replaces none of them) ====================
def imp_decide(f):
    h = f['IMPLEMENTAUDIT_RESPEC_IMPACT_SET']; rows = h['tables'].get('carriers'); inv = f['Invariants carried forward']['tables'].get('invariants'); g = {k: v[0] for k, v in h['fields'].items()}
    for k in IMPACT['parts'][0].fields:
        if k not in g: return 'field "%s" is missing' % k
    if rows is None or inv is None: return 'a table is missing'
    if g['Replacement path'] != 'none' and bare(g['Replacement path']).casefold() == 'none': return 'Replacement path is "%s". Fix: write none, in small letters and without code marks' % g['Replacement path']
    if len(rows) != int(g['Population size']): return 'Population size is %s but the table has %d rows' % (g['Population size'], len(rows))
    if int(g['Literal count']) + int(g['Stem/dirname additional count']) != len(rows): return 'the two counts are not the number of rows'
    if (g['Replacement'] == 'yes') == (g['Replacement path'] == 'none'): return 'Replacement is "%s", but Replacement path is "%s"' % (g['Replacement'], g['Replacement path'][:60])
    if (g['Replacement'] == 'yes') != bool(inv): return 'Replacement: %s does not fit the invariants table' % g['Replacement']
def phase_decide(f):
    d = f.get('IMPLEMENTAUDIT_PHASE_DONE')
    for k in f['(before the first part)']['fields']:
        if k in f['IMPLEMENTAUDIT_PHASE_START']['fields']: return 'header line "%s" stands before IMPLEMENTAUDIT_PHASE_START too' % k
    h = head(f)
    for k in ('Task', 'Type', 'Run root', 'Baseline ref', 'Owner/source', 'Depends on phases'):
        if k not in h: return 'header line "%s" is missing%s' % (k, '; line %d has it in a section of its own, where it is a note; write it below IMPLEMENTAUDIT_PHASE_START' % f['#strayed'][k] if k in f.get('#strayed', {}) else '')
    if not f['Acceptance criteria']['items'] or not f['Implementation steps']['items'] or not f['Mandatory commands']['items']: return 'steps, criteria or commands are missing'
    return d and outcome(f)                            # without this part: a plan that was not run yet
def reruns(crit, res):
    """the results that count while a run goes on, and the criteria of which a failure is passed over there, because a later [pass] for the same criterion settles it. A result belongs to the longest criterion with which it begins, word for word; directly behind that stand `:`, in a failure also ` -> `, and then the evidence, which in the [pass] is more than `pending`. A criterion that is listed twice settles nothing. If what remains is not one [pass] for each criterion in their order, every result counts as it stands. Only the form is looked at; it proves nothing, and the file keeps all its rows"""
    names = [t for _, t in crit]; keep = []; good = set(); gone = set()
    def whose(x, seps=(':',)):
        t = max((t for t in names if x.startswith(t)), key=len, default=''); s = next((s for s in seps if t and x.startswith(t + s)), '')
        return (t, x[len(t + s):].strip()) if s else ('', '')
    for kind, x in reversed(res):
        t, e = whose(x, (':', ' -> ') if kind == 'fail' else (':',))
        if kind == 'fail' and e and t in good and names.count(t) == 1: gone.add(t); continue
        if kind == 'pass' and not re.fullmatch('(?i)pending|', bare(e)): good.add(t)
        keep.insert(0, (kind, x))
    return (keep, [t for t in names if t in gone]) if [(kind, whose(x)[0]) for kind, x in keep] == [('pass', t) for t in names] else (res, [])
def outcome(f, final=True):
    """why this finished phase is not proven. final: as it is judged by itself, while it is to be changed and for every closing: an empty box keeps its criterion open, and every failure counts. Else the result alone decides about a criterion with an empty box, where `pending` is no evidence, and a failure that was settled counts no more (reruns)"""
    d = f['IMPLEMENTAUDIT_PHASE_DONE']; h = head(f); crit = f.get('Acceptance criteria', empty())['items']; res = f.get('IMPLEMENTAUDIT_PHASE_VERIFY', empty())['items']
    if not final: res = reruns(crit, res)[0]
    if not crit: return 'it has no acceptance criteria'
    st = d['fields'].get('Status', [''])[0].casefold()
    if st not in FIN: return 'phase status is "%s"' % st
    for i, (mark, text) in enumerate(crit):
        if mark == ' ' and final: return 'criterion is still open: ' + text[:40]
        if i >= len(res): return 'criterion has no result: ' + text[:40]
        if res[i][0] != 'pass' or not res[i][1].startswith(text + ':') or (on('NEED.evidence') and not res[i][1][len(text) + 1:].strip()) or (mark == ' ' and re.fullmatch('(?i)pending|', bare(res[i][1][len(text) + 1:].strip()))): return 'result does not pass the criterion: ' + text[:40]
    if len(res) > len(crit): return 'a result belongs to no criterion: ' + res[len(crit)][1][:40]
    for k, x in (('Acceptance criteria', crit), ('Mandatory commands', f.get('Mandatory commands', empty())['items'])):
        if on('NEED.count') and re.match(r'[`*_]*\d+\b', h.get(k, [''])[0]) and int(re.search(r'\d+', h[k][0]).group(0)) != len(x): return 'the header says %s: %s, the part has %d' % (k, h[k][0], len(x))
    for p in ('AGENTS_UPDATE_DECISION', 'CONTINUITY_DECISION') if on('NEED.decision') else ():
        x = f.get(p, empty())['fields'].get('Decision', ['-'])[0]
        if re.fullmatch('(?i)pending|', bare(x)) or ' / ' in x: return 'the phase is "%s", but the decision below %s is not made: "%s"' % (st, p, x)
    x = [('ANDON_HANDOFF', '')] if 'ANDON_HANDOFF' in f else [('Status: ' + v, ' of the last Andon block') for v in told(f, 'Andon:', 'Status')[-1:] if re.match('(?i)[*_`]*(?:open|blocked)', v)]
    v = (told(f, 'IMPLEMENTAUDIT_PHASE_VERIFY', 'Reconciliation') or told(f, 'IMPLEMENTAUDIT_PHASE_START', 'Reconciliation status') or told(f, '(before the first part)', 'Reconciliation status'))[-1:]
    x += [('Reconciliation: ' + y, '') for y in v if ' / ' not in y and re.match(r'(?i)[*_`]*(?:blocked|in[ _-]progress|todo|stale|drifted)\b', y)]
    if x and on('SAME.done'): return 'the phase is "%s", but the same file has "%s"%s. Fix: correct the one that is wrong; if it was settled later, write that as a sentence instead' % (st, *x[0])
def waived(f):
    """what is passed over in a finished phase while the run goes on: each empty box, and each criterion with a failure that was settled. If anything else is wrong it names nothing, and the reason of `outcome` stands"""
    if outcome(f, False): return
    crit = f['Acceptance criteria']['items']
    for mark, text in crit:
        if mark == ' ': yield 'the box of its criterion "%s" is still open; settle it before the run is closed' % text[:40]
    for text in reruns(crit, f['IMPLEMENTAUDIT_PHASE_VERIFY']['items'])[1]: yield 'its criterion "%s" has a failed result above the one that settles it; closing still needs exactly one result for each criterion, in their order' % text[:40]
def told(f, part, name): return [x.split(':', 1)[1].strip() for x in f.get(part, empty()).get('said', []) if x.split(':', 1)[0] == name]      # lines of a part that may stand there several times
def table(f, name): return [r for p in f.values() if isinstance(p, dict) and 'tables' in p for r in p['tables'].get(name, [])]
def field(f, part, name): return f.get(part, empty())['fields'].get(name, [''])[0]
def now(f): return {r['field']: r['value'] for r in table(f, 'current')}
def open_rows(f): return [r for r in {(r['occ'], r['phase'], r['class']) if r.get('occ') else id(r): r for r in table(f, 'andon')}.values() if r['outcome'] != 'resolved']      # the last row of an occurrence counts; without an occurrence every row does
SETTLED = ('closed', 'done', 'verified', 'resolved', 'not-applicable', 'deferred')      # of a finding; "changed" finishes a phase, not a finding
def named(v): return {a.strip(): bare(b.strip()) for a, colon, b in (x.partition(':') for x in v.split('|')) if colon}      # a first cell without a colon is an id, not a field
def put_off(x):
    """the residual that defers a claim which says itself that it is unverified; a result word, "none" or nothing defers nothing, and neither does the id in front of the first bar"""
    p = named(x.partition('|')[2]); r = p.get('residual', ''); return r if p['status'] == 'unverified' and re.match(r'(?i)(?!(?:none|no|nothing|n/?a|not[- ]applicable|unknown|tbd|%s)\b)\w' % WORDS, r) else ''
def open_lines(f, deferred=False, own={}):
    # claim and residual lines, findings of a ledger: in a report and in STATE.md. deferred: a claim that is put off may stand. own: what the claims without a residual say themselves about not being finished (unfinished); only surface passes it
    v = f['#lines']['fields'] if on('SAME.lines') else {}
    for x in v.get('claim', []):
        p = named(x); p = [p.get(k, '') for k in ('coverage', 'population_size', 'examined_count')]
        if p[0].casefold() == 'full' and p[1] != p[2]: yield 'claim "%s" says coverage: full, but population_size is "%s" and examined_count "%s"' % (x.split('|')[0].strip(), p[1], p[2])
        s = named(x)['status']; basis, lack = own.get(x, ('', ''))
        if s not in ('verified', 'not-applicable') and not (deferred and (put_off(x) or basis)): yield 'claim "%s" has the status "%s"' % (x.split('|')[0].strip(), s) + ('; it may stand here only with the residual that defers it' + (', or if its own record says that it is not finished, but ' + lack if lack else '')) * (deferred and s == 'unverified')
    for x in v.get('residual', []):
        if named(x).get('consequential', '').casefold() != 'no' and named(x)['disposition'].split(' (')[0] in ('pending', 'unresolved'): yield 'residual "%s" is unresolved' % x.split('|')[0].strip()
    for r in table(f, 'ledger'):
        if r['status'].casefold() not in SETTLED: yield 'finding "%s" of the ledger is "%s"; a finished one is one of: %s' % (r['finding'][:60], r['status'], ', '.join(SETTLED))
def still_open(f):
    """every item of STATE.md that is not finished"""
    for r in open_rows(f): yield 'Andon row %s (%s) has the outcome "%s"' % (r['#'], r.get('occ') or r['abnormality'], r['outcome'])
    yield from open_lines(f)
    for r in table(f, 'residuals'):
        if r['consequential'].casefold() == 'yes' and r['disposition'].split(' (')[0] in ('pending', 'unresolved', ''): yield 'residual "%s" is unresolved' % r['residual'][:60]
def state_decide(f):
    cur = now(f)
    if cur.get('Status') != 'DONE': return 'Status is "%s", not DONE' % cur.get('Status')
    if cur.get('Audit object state') != 'terminal verified closure': return 'audit object state is not "terminal verified closure"'
    for x in still_open(f): return x
    have = [i[0] for p in ('Occurrence resolution and residuals', 'Final closure checker inputs') for i in f.get(p, empty())['items']] + [r['input'] for r in table(f, 'inputs')]
    for x in inputs.names:
        if x == 'Closure evidence' and x not in have: NOTES.append('STATE.md has no input "Closure evidence" (its template was older than v0.4.1.0), so none may be given to the closing check'); continue
        if on('NEED.inputs') and have.count(x) != 1: return 'the input "%s" of the closing check is there %d times, it needs once below "Final closure checker inputs"' % (x, have.count(x))
    if on('NEED.inputs') and 'Final closure checker inputs' not in f and 'Final closure checker inputs' not in f.get('Occurrence resolution and residuals', empty())['fields']: return 'the line "Final closure checker inputs:" is missing above the inputs'
    two = f.get('CONTINUITY_DECISION', empty())['fields'].get('Status', [''])[0]
    if on('SAME.twice') and two and cur.get('Continuity decision', two) != two: return 'the continuity decision is "%s" in the table and "%s" in its own part' % (cur['Continuity decision'], two)
    for p, ok in (('AGENTS_UPDATE_DECISION', ('updated', 'not warranted', 'OWNER DECISION')), ('CONTINUITY_DECISION', ('none', 'updated', 'deferred', 'OWNER DECISION'))):
        if p in f and f[p]['fields'].get('Status', [''])[0] not in ok: return p + ' is still open'
    for v in f['#lines']['fields'].get('cold-review', []):
        if not v.startswith('disposition: PASS |'): return 'cold review is not PASS'
LEFT = []      # what a right file still lacks before it closes a run
def closing_gaps(f):
    for k in ('AUDIT_START_ANCHOR', 'AUDIT_VERIFY_ANCHOR', 'REANCHOR_DISPOSITION', 'REANCHOR_EVIDENCE', 'equivalent_config_attempts', 'stochasticity_budget', 'terminal_qualification'):
        if k not in f['#lines']['fields']: yield '"%s"' % k
    if not f['#cover']: yield 'coverage line'
def closing_decide(f):
    x = next(closing_gaps(f), None); return x + ' is missing' if x else closing_faults(f)
def closing_faults(f, final=True, alone=False, own={}):
    """final: a run is closed with it. Until then a report may be PROVISIONAL and have no claim row, but what it says must hold. alone: it is bound to no run; then a claim may be put off, unless the report calls itself QUALIFIED. own: as in open_lines"""
    v = f['#lines']['fields']
    if final and v.get('terminal_qualification', ['QUALIFIED'])[0] != 'QUALIFIED': return 'terminal_qualification is not QUALIFIED'
    if f['#cover'] > 1: return 'the coverage line is there %d times, it needs once' % f['#cover']
    if any(m in HANDOFF_MARKERS for m, _ in f['#markers']): return 'a handoff marker stands in a closing report'
    if final and not v.get('claim'): return 'no claim row'
    x = f.get('Verdict', {}).get('first', '')
    if on('SAME.done') and re.match(r'(?i)\W*(?:(?:the )?verdict\b\W*(?:is\b\W*)?)?(?:not\b|un(?:verified|proven)|blocked|failed|fail(?!\w|-\w))', x): return '%s, but its verdict is "%s"' % ('the report closes the run' if final else 'the report is read as a positive result' if alone else 'this call is made to close a run', x[:60])
    for x in open_lines(f, alone and v.get('terminal_qualification') != ['QUALIFIED'], own): return x
DECIDE ={'impact': imp_decide, 'phase': phase_decide, 'state': state_decide, 'closing': closing_decide}
def grant_decide(f):
    v = f['#lines']['fields']
    if not v and on('NEED.content'): return NOTHING + 'no permission record'
    have = ('source', 'issued_at', 'grant_quote', 'scope')
    for k in (have if 'lifecycle' in v and on('NEED.grant') else ()) + ('action',):
        if k not in v: return '"%s" is missing' % k
    x = [k for k in have + ('lifecycle',) if k not in v]
    if x: NOTES.append('the record does not name: %s; without them it is no standing permission' % ', '.join(x))
    for a in (v.get('binds', [''])[0].split(',') if v.get('binds', [''])[0] else []):
        if a not in v: return '"binds" names "%s" but the line "%s: value" is missing' % (a, a)
def handoff_decide(f):
    x = f['#lines']['fields'].get('packet_content_hash', [''])[0]
    if x and not re.fullmatch('[0-9a-f]{64}', x): LEFT.append('packet_content_hash is no SHA-256, so it proves nothing: the packet can be read, not relied on')
    v = f['#lines']['fields']
    if not v and on('NEED.content'): return NOTHING + 'no field of a packet'
    for k in ('packet_id', 'packet_version', 'packet_content_hash', 'sender_run_id'):
        if k not in v: return '"%s" is missing' % k
    if len(f['#markers']) > 1: return 'more than one handoff marker'
def artifact_decide(f): return None if 'Anchor' in f['#lines']['fields'] else 'no Anchor line'
def manifest_decide(f): return None if f.get('(the whole file)', empty())['items'] else NOTHING + 'no path'
def invoke_decide(f): return None if any(k.startswith('param.') for k in f['#lines']['fields']) or not on('NEED.content') else NOTHING + 'no parameter'
def road_decide(f):
    if 'phases' not in f['#tables']: return 'the phase table is missing'
    if not table(f, 'phases') and on('NEED.content'): return NOTHING + 'the phase table has no row'
    if 'Deliverables' in f and not f['Deliverables']['items']: return '"## Deliverables" names no path'
    for r in table(f, 'phases'):
        if r['status'].casefold() not in FIN + ('deferred',): return 'phase %s is "%s"' % (r[next(iter(r))], r['status'])
        if unreviewed(r): return unreviewed(r)
def unreviewed(r): return on('SAME.done') and group(r['status']) == 'finished' and not re.fullmatch('PASS|not[- ]applicable(?:: .+)?', r.get('review', 'PASS')) and 'phase %s is finished, but its review is "%s"; it needs PASS or "not applicable: <reason>"' % (r[next(iter(r))], r['review'])
def launch_decide(f):
    if not f['#lines']['fields'] and not f.get('verification_window:', empty())['items'] and on('NEED.content'): return NOTHING + 'no field of a launch sheet'
    v = f['#lines']['fields']
    if v.get('report_cadence') == ['per-item'] and not v.get('report_cadence_justification', [''])[0]: return 'the cadence "per-item" needs a justification'
    if 'verification_window:' in f and not f['verification_window:']['items'] and on('NEED.content'): return 'the verification window is empty'
    for g in f.get('verification_window:', empty())['items']:
        if 'state' not in g: return 'a group of the window has no state'
DECIDE.update(roadmap=road_decide, grant=grant_decide, invocation=invoke_decide, handoff=handoff_decide, artifact=artifact_decide, manifest=manifest_decide, launch=launch_decide)
NOTHING = 'nothing to check: '
def finish(kind):
    kind['markers'] = {p.name: p for p in kind['parts'] if p.begin == 'm'}; known(kind)
    for p in kind['parts'] + [kind['pre']]:
        if p.item: assert hasattr(p.item, 'folds'), kind['name']
    inner = DECIDE[kind['name']]
    def decide(f):
        if not f['#size'] and on('NEED.content'): return NOTHING + 'the file is empty'
        for p in kind.get('parts', ()):
            if p.req and p.name not in f: return 'required part "%s" is missing' % p.name
        return inner(f)
    kind['decide'] = decide
for _k in KINDS.values(): finish(_k)

# ==================== part 4: facts that stand in several files, compared when a run is closed or handed over ====================
def group(s): s = s.casefold(); return 'finished' if s in FIN else 'deferred' if s == 'deferred' else 'not finished'
def needs(v, where):
    """the phases on which a phase depends"""
    v = bare(v.strip())
    if v.casefold() == 'none' or re.fullmatch('[-\u2013\u2014]', v): return frozenset()
    v = re.sub(r'(?i)(?:^phases[ \t]+|(?<![\w-])phase[ -])(?=\d)', '', v)      # "Phase 1, Phase 2", "Phases 1, 2"
    if not re.fullmatch(r'[1-9]\d*(?:, ?[1-9]\d*)*', v): raise Refuse('%s has the dependencies "%s". Fix: write the numbers of the phases, as in "1, 2", or "none"' % (where, v[:40]))
    return frozenset(re.split(', ?', v))
def by_number(road): return {r[next(iter(r))]: r for r in table(road, 'phases')}
EDGE = r'[\s`*_"\'\u2018\u2019\u201c\u201d]*'; NAMED = EDGE + r'(?:phases[/\\])?phase[\s_-]*' + EDGE + r'\d'
def number(v):
    # 2, `2`, "Phase 2 of 3", "phases/phase-2.md": the number; "1.5", "01", "#1" and words are no number of a phase
    m = re.match(EDGE + r'(?:(?:phases[/\\])?phase[\s_-]*' + EDGE + r')?(\d+)(\.\d)?', v, re.I); return m.group(1) if m and not m.group(2) and m.group(1)[0] != '0' else bare(v)
def linked(v):
    """the phase that a cell points to: its number; "" if it names none; None if that is not clear, as in "1, 2" or "1-3" """
    m = re.match(EDGE + r'(?:(?:phases[/\\])?phases?[\s_-]*' + EDGE + r')?#?0*(\d+(?:\.\d+)*)(?:\.md)?' + EDGE + r'(?:(?:of\s+|/\s*)\d+' + EDGE + r')?', v, re.I)
    if m: return None if re.match(r'(?:[^\w\s(:]|(?:and|or|to)\b)?\s*(?:phases?[\s_-]*)?#?\d', v[m.end():], re.I) else m.group(1)
    d = re.findall(r'\d+', v); return d[0] if len(d) == 1 else None if d and 'phase' in v.casefold() else ''
def total(v):
    m = re.match(EDGE + r'(?:(?:phases[/\\])?phase[\s_-]*' + EDGE + r')?\d+(?:\.md)?' + EDGE + r'(?:of\s+|/\s*)(\d+)', v, re.I); return m and m.group(1)
def head(f): return {**f.get('(before the first part)', empty())['fields'], **f.get('IMPLEMENTAUDIT_PHASE_START', empty())['fields']}
def needed(f): return head(f).get('Depends on phases', [''])[0]
def stand(rows, phases):
    """the status of each phase: its file decides, ROADMAP.md only while there is no file"""
    return {k: word(field(phases[k], 'IMPLEMENTAUDIT_PHASE_DONE', 'Status') or 'open') if k in phases else word(r['status']) for k, r in rows.items()}
def superseded_names(state):
    """the plans that STATE.md names below "Superseded plans", in its order and as it writes them: relative to the run folder. It opens no file"""
    v = [i[1] for p in ('Occurrence resolution and residuals', 'Final closure checker inputs') for i in state.get(p, empty())['items'] if i[0] == 'Superseded plans'] + [r['value'] for r in table(state, 'inputs') if r['input'] == 'Superseded plans']
    return [x for x in [x.strip(' `') for y in v for x in y.split(',')] if x not in ('', 'none')]
def replaced(root, state):
    # each of these plans says itself what replaced it (plan-lifecycle.md 381)
    out = set()
    for x in superseded_names(state):
        p = os.path.normpath(os.path.join(root, x))
        if not os.path.isfile(p): raise Refuse('STATE.md names "%s" as a replaced plan, but there is no such file in the run folder' % x)
        if not any(l.startswith('SUPERSEDED_BY: ') for l in load(p)): raise Refuse('STATE.md names "%s" as a replaced plan, but the file has no line "SUPERSEDED_BY: <path> \u2014 <reason>"' % x)
        out.add(os.path.normcase(p))
    return out
UNLISTED = 'ROADMAP.md does not list a phase for the file '
def files(root, road, going=False, old=()):
    """the phase files and the phase table name the same phases"""
    rows = by_number(road); P = os.path.join(root, 'phases')
    for k in rows:
        if not going and not os.path.isfile(os.path.join(P, 'phase-%s.md' % k)): return 'ROADMAP.md lists phase %s but phases/phase-%s.md is missing' % (k, k)
    for d, _, names in sorted(os.walk(P)):
        for x in sorted(names):
            m = re.fullmatch(r'(?i)phase[-_ ]?(.*)\.md', x)
            if not m or re.fullmatch(r'phase-(%s)\.fix\.md' % '|'.join(rows), x) or (d == P and m.group(1) in rows and x == 'phase-%s.md' % m.group(1)) or os.path.normcase(os.path.normpath(os.path.join(d, x))) in old: continue      # a fix plan of a listed phase is documented
            if on('SAME.files'): return UNLISTED + 'phases/%s; add its row, or name it below "Superseded plans" in STATE.md if another plan replaced it (a phase that was dropped keeps its row as deferred, with the owner decision in its file)' % os.path.relpath(os.path.join(d, x), P).replace(os.sep, '/')
def shared(root, road, state, phases, going=False):
    """every fact that stands in several files: rule, fact, who decides and what it says, the values that fit, then the other place, its value and how it is written.
    The folder decides its own name, ROADMAP.md which phases there are, the file of a phase its status and its needs, STATE.md everything else"""
    rows = by_number(road); name = os.path.basename(os.path.abspath(root)); last = max(rows, key=int, default=''); cur = now(state); st = stand(rows, phases); p = number(cur.get('Phase', ''))
    def end(v): return re.split(r'[/\\]', bare(v).rstrip('/\\'))[-1]
    for k in phases:
        r = rows[k]; f = 'phases/phase-%s.md' % k; h = head(phases[k]); own = st[k]
        for x in h.get('Phase', []) + [t for _, t in phases[k]['#titles'] if re.match(NAMED, t, re.I)]: yield 'SAME.count', 'number of the phase', 'the name of the file', k, {k}, f, number(x), x
        for x in h.get('Phase', []):
            if total(x): yield 'SAME.count', 'number of phases', 'ROADMAP.md', str(len(rows)), {str(i) for i in range(int(k), max(len(rows), int(last)) + 1)}, f, total(x), x      # a plan may have grown since the file was written
        yield 'SAME.status', 'status of phase ' + k, f, own, {group(own)} | ({'not finished'} if going and group(own) == 'finished' else set()), 'ROADMAP.md', group(r['status']), r['status']      # the table may lag behind the file (templates/ROADMAP.md 92-95)
        if 'depends on' in r and (r['depends on'] and needed(phases[k]) or not going): yield 'SAME.needs', 'dependencies of phase ' + k, f, h['Depends on phases'][0], {needs(h['Depends on phases'][0], f)}, 'ROADMAP.md', needs(r['depends on'], 'phase %s in ROADMAP.md' % k), r['depends on']
        if h.get('Run root'): yield 'SAME.root', 'run root', 'the folder itself', name, {name}, f, end(h['Run root'][0]), h['Run root'][0]
    if cur.get('Run root'): yield 'SAME.root', 'run root', 'the folder itself', name, {name}, 'STATE.md', end(cur['Run root']), cur['Run root']
    yield 'SAME.current', 'current phase', 'ROADMAP.md', 'the phases %s' % ', '.join(rows) if rows else 'no phase at all', set(rows) | ({str(int(last) + 1)} if last and group(st[last]) == 'finished' else set()) | ({p} if going and not re.search(r'\d', p) else set()), 'STATE.md', p, cur.get('Phase', '')
def compare(facts):
    for rule, fact, who, says, fit, place, value, text in facts:
        t = '%s: %s has "%s", but %s says "%s"' % (fact, place, text[:60], who, says[:60])
        if value in fit or not on(rule): continue
        if rule == 'SAME.needs': return t + '; they must say the same: find out which one is wrong'
        if rule != 'SAME.root': return t + ', and that decides'
        NOTES.append(t)      # no document demands that it fits, and shipped examples name another run
def order(st, need):
    """a finished phase needs finished phases, all of them listed and none waiting for itself"""
    for k in st:
        for x in sorted(need[k] - set(st), key=int): return 'phase %s depends on phase %s, which ROADMAP.md does not list' % (k, x)
    left = dict(need)
    while left:
        free = [k for k in left if not left[k] & set(left)]
        if not free: return 'the phases %s wait for each other; correct the dependencies in ROADMAP.md and in their files' % ', '.join(sorted(left, key=int))
        for k in free: del left[k]
    for k, v in st.items():
        for x in sorted(need[k], key=int):
            if group(v) == 'finished' and group(st[x]) != 'finished': return 'phase %s is "%s", but phase %s, on which it depends, is "%s"; if phase %s does not need it, correct its dependencies in both files and say who decided that' % (k, v, x, st[x], k)
DRIFT = bars('live-digest-file', 'live-file-sha256', 'live-digest', 'disposition', values={'live-file-sha256': HASH, 'live-digest': HASH})      # the identity row of a publication that has changed
NIL = re.compile(r'(?i)[\W_]*(?:(?:no|0|zero|n/?a|not[- ](?:applicable|known)|unknown|unspecified|tbd|to[- ]?do|pending|yes|some|partial|all|full|complete|everything)[\W_]*|(?:none|nothing)\b(?! of\b).*|(?:no|not|0|zero)\b(?:\W+\w+){0,2}\W+(?:omi|miss|lost|trunc)\w*.*)?|.*\{\{.*|\W*<[^<>]*>\W*')      # a range or an omission that says nothing, or that nothing is missing
VERDICT = re.compile('(?i)(?:^' + DECO + r'(?:(?:the|our|final|overall|audit|closing)[ \t]+)*|\|[ \t*_`]*)verdict\b')
def own_basis(x, v, rows):
    """why an unverified claim without a residual may stand in a report that is only looked at: its own record says that it is not finished. Either its coverage is partial and it says what is there and what is missing, or it is a publication that has changed, kept as SUPERSEDED in the one identity row with its id. Else a Refuse that says what the record lacks. rows: the records outside of code blocks; one in a block may be an illustration that the older check did not judge. Whether the digests and a named capture are what the rows say is for the caller; evidence may be prose or an address and stays with a manual review, as in the older check. Nothing is opened here"""
    def of(y): return y.split('|')[0].strip()
    i = of(x); p = named(x.partition('|')[2]); ids = [of(y) for y in v['claim']]; drift = v.get('publication-identity', []); mine = [r for r in drift if of(r) == i]; says = []
    if ids.count(i) > 1: refuse(0, 'its id stands in %d claim rows' % ids.count(i))
    for r in drift:
        if of(r) not in ids: refuse(0, 'the publication-identity row "%s" belongs to no claim row' % of(r)[:60])
    if len(mine) > 1: refuse(0, 'it has %d publication-identity rows' % len(mine))
    if ('claim', x) not in rows or any(('publication-identity', r) not in rows for r in mine): refuse(0, 'its row or its publication-identity row stands in a code block')
    for r in mine:
        q = named(r.partition('|')[2])
        if q.get('disposition') != 'SUPERSEDED': refuse(0, 'the disposition of its publication-identity row is "%s", not SUPERSEDED' % q.get('disposition', '')[:40])
        DRIFT(r, 0, 'publication-identity')
        if p.get('surface') != 'publication' or not re.fullmatch('[0-9a-f]{64}', p.get('evidence-digest', '')): refuse(0, 'its row lacks "surface: publication" or the evidence-digest that was superseded')
        if p['evidence-digest'] == q['live-digest']: refuse(0, 'its evidence-digest is still the live-digest, so nothing was superseded')
        says.append('its publication-identity row says SUPERSEDED, live-digest-file: ' + q['live-digest-file'])
    if p.get('coverage', '').casefold() == 'partial':
        if p['coverage'] != 'partial' or NIL.fullmatch(p.get('range', '')) or NIL.fullmatch(p.get('omission', '')): refuse(0, '"coverage: partial" needs a "range" that says what is there and an "omission" that says what is missing')
        if p.get('population_size', '') == p.get('examined_count', '-'): refuse(0, 'it says coverage: partial, but also that its whole population was examined')
        if '://' in p.get('capture', ''): refuse(0, 'its capture is an address, not a local file')
        says.append(', '.join('%s: %s' % (k, p[k]) for k in ('coverage', 'range', 'omission', 'capture', 'evidence') if k in p))
    if not says: refuse(0, 'it has neither "coverage: partial" with a range and an omission nor, for a publication, an identity row with the disposition SUPERSEDED')
    return ', '.join(says) + ', not checked against any file here'
def unfinished(f, text):
    """for each unverified claim that names no residual: (the basis in its own record, '') or ('', what that record lacks). Nothing at all if the report has a verdict, a qualification, an end or a handoff, also in a code block without the label example: such a report says more than that something was looked at. text: the lines of the file"""
    v = f['#lines']['fields']; L = list(labelled(enumerate(text, 1))); rows = [record(CLOSING, l) for _, l, b in L if not b]; own = {}
    if 'terminal_qualification' in v or any(b != 'example' and (ending(l, True) or VERDICT.search(clean(l))) for _, l, b in L): return own
    for x in v.get('claim', []):
        p = named(x.partition('|')[2])
        if p['status'] != 'unverified' or 'residual' in p: continue      # a residual is judged by put_off alone
        try: own[x] = own_basis(x, v, rows), ''
        except Refuse as e: own[x] = '', str(e)
    return own
def surface(report, tdirs):
    """one report by itself, as in a direct call that names no run. Its markers may be missing, but an end marker is a claim that needs the whole form. What it says must hold; only a claim that is openly put off, or whose own record says that it is not finished (own_basis), may stand; these are counted and named with the reason. Nothing is closed or certified"""
    text = []; f = read(dict(KINDS['closing'], direct=True, more=lambda lines: text.extend(lines) or {}), report, tdirs); v = f['#lines']['fields']; end = [m for m in ('AUDIT_COMPLETE', 'IMPLEMENTAUDIT_RUN_COMPLETE') if m in f]; out = [m for m, _ in f['#markers'] if m in CLOSING['ends']]
    own = {} if end or out else unfinished(f, text)      # "more" adds no name here, it only hands over the lines, so that the file is not read twice
    d = KINDS['closing']['decide'](f) if end else not out and closing_faults(f, False, True, own)
    if d: return d
    if on('NEED.content') and not (end or out or v or f['#cover'] or table(f, 'ledger')): return NOTHING + 'no record of a closing report'
    stay = [x for x in v.get('claim', []) if named(x)['status'] == 'unverified']
    LEFT.append('the report has %s: it hands over, and it closes and certifies nothing' % out[0] if out else 'it was compared with no run, so it closes and certifies nothing')
    LEFT.append('inspection only, no closure, and no authority for anything; unverified claims: %d' % len(stay))
    if out: NOTES.extend('open in the report: ' + x for x in open_lines(f))
    else: LEFT.extend('claim "%s" stays unverified (%s)' % (x.split('|')[0].strip(), 'residual: ' + put_off(x) if put_off(x) else own.get(x, ('', ''))[0] or 'it gives no reason') for x in stay)
def close(root, report, tdirs, chosen='', plan=''):
    """the direct call of the closing check. What a report claims must hold, whatever STATE.md says; only a handoff marker says that it closes nothing. The end markers are written after this check, so they may be missing"""
    at = chosen or os.path.join(root, 'STATE.md'); f = read(dict(KINDS['closing'], direct=True), report, tdirs); state = read(KINDS['state'], at, tdirs); end = [p.name for p in CLOSING['parts'] if p.name in ('AUDIT_COMPLETE', 'IMPLEMENTAUDIT_RUN_COMPLETE') and p.name in f]
    s = now(state).get('Status'); road = plan or (os.path.join(root, 'ROADMAP.md') if s == 'DONE' else '')
    NOTES.append(('compared: the report %s, the state %s (Status %s) and %s' % (report, at, s, 'the plan ' + road if road else 'no plan, because none was named')).replace(os.sep, '/'))
    if s != 'DONE':
        if end and on('SAME.end'): return 'the report has %s, but STATE.md says %s' % (end[0], now(state).get('Status'))
        out = [m for m, _ in f['#markers'] if m in CLOSING['ends']]; d = not out and closing_faults(f, False) or plan and compare(shared(root, read(KINDS['roadmap'], plan, tdirs), state, {}, True))
        if d: return d
        replaced(root, state)      # an open run names its replaced plans too: they are read here as on the other routes, so one that is missing or not marked as replaced is refused and never counts as none
        NOTES.extend('open in the report: ' + x for x in (open_lines(f) if out else [closing_faults(f)]) if x)
        LEFT.append(('the report has %s, and ' % out[0] if out else '') + 'STATE.md says %s: this report closes nothing' % now(state).get('Status')); return
    kept = SEEN[::-1]; SEEN.clear(); gaps = [p.name for p in CLOSING['parts'] if p.req and p.name not in f] + [x for x in closing_gaps(f)]
    if gaps and not end: LEFT.append('the report is not complete yet, it has no ' + ', '.join(gaps))
    return run(root, report, tdirs, chosen, plan, early=bool(gaps) and not end, have=(state, f, kept))
def run(root, report, tdirs, chosen='', plan='', *, early=False, have=()):
    """have: STATE.md, the report and what was noted when they were read, if that was done already; no file is read twice"""
    road = read(KINDS['roadmap'], plan or os.path.join(root, 'ROADMAP.md'), tdirs); state, last, kept = have or (read(KINDS['state'], chosen or os.path.join(root, 'STATE.md'), tdirs), None, []); SEEN.extend(kept); phases = {}
    facts = [('ROADMAP.md', 'roadmap', road), ('STATE.md', 'state', state), (os.path.basename(report), 'closing', last or read(KINDS['closing'], report, tdirs))]
    d = road_decide(road) or files(root, road, False, replaced(root, state))
    if d: return d if d.startswith(NOTHING) else 'ROADMAP.md: ' + d if not d.startswith('ROADMAP') else d
    for k, r in by_number(road).items():
        n = 'phases/phase-%s.md' % k
        try: phases[k] = read(KINDS['phase'], os.path.join(root, n), tdirs)
        except Refuse as e: raise Refuse('%s: %s' % (n, e))
        if r['status'].casefold() != 'deferred': facts.append((n, 'phase', phases[k]))
        elif on('NEED.owner') and group(field(phases[k], 'IMPLEMENTAUDIT_PHASE_DONE', 'Status') or 'open') == 'deferred' and not field(phases[k], 'IMPLEMENTAUDIT_PHASE_DONE', 'Owner decision'): return n + ': the phase is deferred, but names no "Owner decision: ..." below its status'
    for n, k, f in facts:
        d = (closing_faults if early and k == 'closing' else KINDS[k]['decide'])(f)
        if d: return n + ': ' + d
        if k == 'phase' and 'IMPLEMENTAUDIT_PHASE_DONE' not in f: return n + ': the phase has no IMPLEMENTAUDIT_PHASE_DONE'
    for k in phases:
        if not needed(phases[k]): return 'phases/phase-%s.md does not say on which phases it depends' % k
    d = compare(shared(root, road, state, phases)) or (on('SAME.order') and order(stand(by_number(road), phases), {k: needs(needed(p), k) for k, p in phases.items()})) or unsettled(state, root, tdirs) or epoch(state)
    NOTES.extend(remarks(state, by_number(road))); unread(root); return d
def ended(road, state, phases, st, whole, phase=''):
    """every phase that says it is finished is judged as finished while the run goes on too, also one that the current phase does not need. Until the run is DONE an empty box alone and a failure that was settled are no reasons there (waived), but they stay reasons in the phase that is to be changed"""
    for k, p in phases.items() if on('SAME.end') else ():
        d = group(st[k]) == 'finished' and (KINDS['phase']['decide'] if whole else outcome)(p)
        if d and (whole or k == phase or outcome(p, False)): return 'phases/phase-%s.md says that the phase is "%s", but: %s' % (k, st[k], d)
    if whole and on('SAME.end'):
        d = road_decide(road); d = 'ROADMAP.md: ' + d if d else KINDS['state']['decide'](state)
        if d: return 'STATE.md says that the run is DONE, but: ' + d
def reviews(state, row):
    """the reviews that have not passed: the one of the plan in ROADMAP.md and every cold-review line of STATE.md; with each, whether it forbids to begin (references/plan-lifecycle.md 183-190) or is only not there yet"""
    for who, x in [('the review of its plan', row.get('review', 'PASS'))] + [('a cold-review line of STATE.md', named(v)['disposition']) for v in state['#lines']['fields'].get('cold-review', [])]:
        w = word(x).upper().replace('-', ' ')
        if w not in ('PASS', 'NOT APPLICABLE'): yield '%s is "%s"' % (who, word(x)), w not in ('', 'PENDING')
def stop(root, tdirs, chosen='', plan=''): return go(root, tdirs, '', chosen, plan, halt=True)      # a pause
def inspect(root, tdirs, phase='', chosen='', plan=''):
    """a look at a run that is not reconciled yet: it names what is open and allows nothing. The arguments are those of go, but there is no phase to change"""
    if phase: refuse(0, 'inspect only looks, so it judges no change of phase %s' % phase, 'leave the phase out, or ask go')
    LEFT.append('nothing may go on, be changed, handed over or closed on this answer'); return go(root, tdirs, '', chosen, plan, halt=True)
def go(root, tdirs, phase='', chosen='', plan='', *, halt=False):
    """may this unfinished run go on, and may this phase be changed? Nothing has to be finished but what the phase needs; what says that it is finished must be so. halt: the run is only paused or looked at, so what stands in its way is named"""
    state = read(KINDS['state'], chosen or os.path.join(root, 'STATE.md'), tdirs); cur = now(state); s = cur.get('Status', ''); p = number(cur.get('Phase', '')); plans = s == 'open' and not re.search(r'\d', p) and not phase; new = plans and not os.path.lexists(os.path.join(root, 'phases'))
    road = read(KINDS['roadmap'], plan or os.path.join(root, 'ROADMAP.md'), tdirs, new); rows = by_number(road); phases = {}; need = {}
    d = whole(state, plans); loose = '' if d else files(root, road, new, replaced(root, state))
    if loose and plans and loose.startswith(UNLISTED): LEFT.append(loose); loose = ''      # the plan is still being written; the run does not begin before the lists agree
    if d or loose: return d or loose
    if new or not p: NOTES.append('the run has only begun: it has no phase files and no current phase yet' if new else 'STATE.md names no current phase yet; write it before phase 1 begins')
    for k, r in rows.items():
        n = 'phases/phase-%s.md' % k
        if os.path.isfile(os.path.join(root, n)):
            try: phases[k] = read(KINDS['phase'], os.path.join(root, n), tdirs)
            except Refuse as e: raise Refuse('%s: %s' % (n, e))
            v = needed(phases[k])
            if not v and not plans: return n + ' does not say on which phases it depends'
            if not v: NOTES.append(n + ' is not filled in: it does not say on which phases it depends'); v = 'none'
        else:
            v = r.get('depends on') or 'none'
            if on('SAME.files') and group(r['status']) == 'finished': return 'ROADMAP.md says that phase %s is "%s", but %s is missing' % (k, r['status'], n)
        need[k] = needs(v, n)
    st = stand(rows, phases); d = compare(shared(root, road, state, phases, True))
    if d: return d
    ends = [m for m, _ in state['#markers'] if m.endswith('_COMPLETE')]; first = [x for x in (epoch(state), on('SAME.end') and s != 'DONE' and ends and 'STATE.md says %s, but also has the line %s' % (s, ends[-1])) if x]      # what is settled before any file is changed; an epoch that is not reconciled also keeps the run from going on
    d = on('SAME.order') and order(st, need) or unsettled(state, root, tdirs) or (not halt and epoch(state)); x = d or (phase and first and first[0]) or onward(road, state, phases, st, need, rows, phase)
    if x and not halt and (d or phase or s != 'BLOCKED'): return x
    if x: LEFT.append('not everything fits; before the run goes on: ' + x)
    LEFT.extend('before any file is changed: ' + y for y in first)
    LEFT.extend(unreviewed(r) + '. The closing check will refuse that' for r in rows.values() if unreviewed(r))
    for k, x in [(k, x) for k, f in phases.items() if s != 'DONE' and group(st[k]) == 'finished' for x in waived(f)]:      # while the run goes on, an empty box in a finished phase other than the current one is only a note; every other reason stays, and closing still refuses the box
        (NOTES if not halt and k != p and x.startswith('the box of its criterion "') else LEFT).append('phase %s is finished, but %s. The closing check will refuse that' % (k, x))
    if s == 'BLOCKED': LEFT.append('STATE.md says BLOCKED: nothing goes on before the blocker is settled')
    if s != 'DONE' and state['#markers'] and not ends: NOTES.append('STATE.md says %s, but also has the line %s' % (s, state['#markers'][-1][0]))
    NOTES.extend('still open in STATE.md: ' + x for x in still_open(state)); NOTES.extend(remarks(state, rows)); unread(root)
def onward(road, state, phases, st, need, rows, phase):
    # what forbids that the run goes on, or that this phase changes files
    cur = now(state); s = cur.get('Status', ''); p = number(cur.get('Phase', ''))
    if phase and on('SAME.current') and not p == phase == linked(cur.get('Phase', '')): return 'STATE.md names "%s" as the current phase, not %s' % (cur.get('Phase', ''), phase)
    k = phase or (p if s != 'DONE' else '')
    d = ended(road, state, phases, st, s == 'DONE', phase)
    if d: return d
    if phase and on('SAME.status') and (s != 'IN_PHASE' or group(st.get(k, '')) == 'finished'): return 'no change now: STATE.md says %s, and phase %s is "%s"' % (s, k, st.get(k, 'not listed')) + '; files are changed only while STATE.md says IN_PHASE' * (s != 'IN_PHASE')
    if phase and on('SAME.current') and k not in rows: return 'no change now: ROADMAP.md does not list phase %s; its row and its file come first' % k
    if phase and on('LOOK.bars') and 'phases' in road['#shift']: return 'ROADMAP.md: line %d: a blank stands in front of a row of the phase table. Fix: write the row at the start of its line' % road['#shift']['phases']
    if phase and '#fenced' in road: return 'ROADMAP.md: line %d: row of the phase table in a code block. Fix: write it in the phase table; if it only shows an example, write the word example behind the opening fence' % road['#fenced']
    if s in ('READY_TO_DISPATCH', 'IN_PHASE') and on('SAME.current') and not re.search(r'\d', p): return 'STATE.md says %s, but its current phase "%s" has no number' % (s, cur['Phase'])
    if k in rows:
        if k not in phases: return 'STATE.md says %s for phase %s, but phases/phase-%s.md is missing' % (s, k, k)
        if on('SAME.status') and s in ('READY_TO_DISPATCH', 'IN_PHASE') and st[k].casefold() in ('blocked', 'deferred'): return 'STATE.md says %s, but phases/phase-%s.md says "%s"; correct the one that is wrong' % (s, k, st[k])
        for t, no in reviews(state, rows[k]) if on('NEED.review') and group(st[k]) != 'finished' else ():
            if no and (phase or s in ('READY_TO_DISPATCH', 'IN_PHASE')): return 'phase %s cannot go on: %s; it may begin when the review is PASS' % (k, t)
            if no: LEFT.append('phase %s may not begin yet: %s' % (k, t))
            elif phase or s == 'READY_TO_DISPATCH': NOTES.append('phase %s: %s, so no review has passed it; whether it needs one was not judged' % (k, t))
        for x in sorted(need[k], key=int) if on('SAME.order') else ():
            if group(st[x]) != 'finished': return 'phase %s cannot go on: phase %s, on which it depends, is "%s"' % (k, x, st[x]) + ('; if phase %s does not need it, correct its dependencies in both files and say who decided that' % k) * (group(st[x]) == 'deferred')
            for r in open_rows(state):
                if linked(r['phase']) is None: return 'phase %s cannot go on: the open Andon row %s names "%s", not one phase, so nobody can see whether phase %s, on which it depends, is settled' % (k, r['#'], r['phase'], x)
                if linked(r['phase']) == x: return 'phase %s cannot go on: phase %s, on which it depends, has the open Andon row %s; settle that row first, or go back to phase %s' % (k, x, r['#'], x)
def micro(root, tdirs):
    state = read(KINDS['state'], os.path.join(root, 'STATE.md'), tdirs); m = [x for x, _ in state['#markers']]
    if not table(state, 'andon'): return NOTHING + 'STATE.md has no Andon row'
    if not m or state['#last'] != m[-1]: return 'STATE.md does not end with its marker'
    if m[-1] == 'IMPLEMENTAUDIT_RUN_COMPLETE' and 'AUDIT_COMPLETE' not in m[:-1]: return 'AUDIT_COMPLETE is missing above IMPLEMENTAUDIT_RUN_COMPLETE'
    if m[-1] in ('AUDIT_COMPLETE', 'IMPLEMENTAUDIT_RUN_COMPLETE'):
        if set(m) & set(HANDOFF_MARKERS): return 'a handoff marker stands above the end of a finished run'
        for x in still_open(state): return x
    for x in ('phases', 'ROADMAP.md'):
        if x == 'phases' and os.path.lexists(os.path.join(root, x)) or x == 'ROADMAP.md' and os.path.isfile(os.path.join(root, x)) and table(read(KINDS['roadmap'], os.path.join(root, x), tdirs), 'phases'): return 'a micro run has no phases, but there is %s' % x
    NOTES.extend('still open in STATE.md: ' + x for x in still_open(state)); unread(root)
def hand(root, packet, tdirs, chosen=''):
    state = read(KINDS['state'], chosen or os.path.join(root, 'STATE.md'), tdirs); f = read(KINDS['handoff'], packet, tdirs); v = {k: x[0] for k, x in f['#lines']['fields'].items()}; cur = now(state); left = list(still_open(state))
    def same(x): return bare(x.replace('\\|', '|'))
    d = whole(state) or ('STATE.md says that the run is finished; a finished run is closed, not handed over' if on('SAME.done') and 'DONE' in cur.get('Status', '') + ('DONE' if cur.get('Audit object state') == 'terminal verified closure' else '') else '') or handoff_decide(f) or ('' if f['#markers'] or not on('NEED.marker') else 'the packet has no AUDIT_HANDOFF or ANDON_HANDOFF on a line of its own') or compare([('SAME.packet', b, 'STATE.md', cur[b], {same(cur[b]) if a != 'Phase' else number(cur[b])}, 'the packet', same(v[a]) if a != 'Phase' else number(v[a]), v[a]) for a, b in (('Phase', 'Phase'), ('Remaining blocker', 'Blocker'), ('Next owner action', 'Next action')) if a in v and b in cur])
    if d: return d
    if on('SAME.packet') and not re.fullmatch('[0-9a-f]{64}', v['packet_content_hash']): return 'the packet has "packet_content_hash: %s", no SHA-256' % v['packet_content_hash'][:40]
    d = unsettled(state, root, tdirs); ready = v.get('handoff_state') == 'READY'; row = {}; p = os.path.join(root, 'ROADMAP.md')
    if d: return d
    x = [k for k in v if k.endswith('_present') and v[k] == 'no']
    if on('SAME.open') and x and ready: return 'the packet says "handoff_state: READY" and "%s: no"' % x[0]
    if on('NEED.review') and ready and os.path.isfile(p):
        try: row = by_number(read(KINDS['roadmap'], p, tdirs)).get(number(cur.get('Phase', '')), {})
        except Refuse as e: LEFT.append('ROADMAP.md could not be read, so the review of the phase was not looked at (%s)' % e)
    for t, no in reviews(state, row) if on('NEED.review') else ():
        if no and ready: return 'the packet says "handoff_state: READY", but phase "%s" may not begin yet: %s' % (cur.get('Phase', ''), t)
        NOTES.append('phase "%s" may not begin yet: %s' % (cur.get('Phase', ''), t) if no else t)
    if epoch(state): LEFT.append('before any file is changed: ' + epoch(state))
    left += ['the occurrence is "%s"' % x for x in state['#lines']['fields'].get('Occurrence resolution', []) if bare(x) in ('unresolved', 'partially-resolved')]
    no = {'discrepancy_state': r'(?i)(?:none|no|nothing|not|n/?a|0|zero|clean)\b.*|', 'Remaining blocker': r'(?i)(?:none|no|nothing|n/?a|not applicable|0|zero|clean|[-\u2013\u2014])?(?: (?:known|left|open|remaining|blockers?))*[ \t]*(?:[.,;:(\u2013\u2014-].*)?'}
    says = {k: bool(re.fullmatch(p, bare(v[k]))) for k, p in no.items() if k in v}
    if on('SAME.open') and left and says and all(says.values()): return 'the packet says "%s: %s", but in STATE.md %s' % (next(iter(says)), v[next(iter(says))], left[0])
    if cur.get('Blocker') and 'Remaining blocker' not in v: NOTES.append('the packet has no "Remaining blocker"; STATE.md names: ' + cur['Blocker'][:80])
    NOTES.extend('still open in STATE.md: ' + x for x in left); unread(root)
def whole(state, new=False):
    # what every STATE.md has. While a run is planned (Status open) it has no current phase yet; older files have the table without its heading
    for q in STATE['parts'] if on('NEED.state') else ():
        if q.req and q.name not in state and not (q.name == 'Current phase' and now(state)): return 'STATE.md: required part "%s" is missing' % q.name
    for k in ('Status', 'Phase') if on('NEED.state') else ():
        if not now(state).get(k) and not (new and k == 'Phase'): return 'STATE.md does not say the ' + k
CLASSES = 'failed-criterion regression hung-command substituted-command owner-unclear generated-artifact-mismatch stale-sidecar policy-conflict impossible-criterion evidence-mismatch transport-infrastructure misplacement false-closure'.split()      # references/transcript-contract.md
def remarks(state, rows):
    cur = now(state); v = state['#lines']['fields']; done = cur.get('Status') == 'DONE'
    for r in table(state, 'andon'):
        if bare(r['class']) not in CLASSES: yield 'Andon row %s has the class "%s", which is none of the official ones' % (r['#'], r['class'])
        if re.search(r'\d', number(r['phase'])) and number(r['phase']) not in rows: yield 'Andon row %s names the phase "%s", which ROADMAP.md does not list' % (r['#'], r['phase'])
    if done and not re.fullmatch('(?i)(?:none|no|n/?a|-|not applicable)?[.]?', cur.get('Blocker', '')): yield 'the run is DONE and still names a blocker: ' + cur['Blocker'][:80]
    for x in v.get('Occurrence resolution', []):
        if done and bare(x) in ('unresolved', 'partially-resolved'): yield 'the audit is finished, but the occurrence is "%s"' % x
    if done and cur.get('Continuity decision') == 'pending': yield 'the continuity decision in the table is still "pending"'
    if done and 'SUPERSEDED_BY' in v: yield 'the run is DONE and says that another run replaced it'
    for r in table(state, 'instructions'):
        if r['status'] == 'ambiguous' or done and r['status'] == 'active' and r['kind'] == 'one-shot-action': yield 'the instruction %s (%s) is still "%s"' % (r['instr'], r['kind'], r['status'])
ACTS = {'Commit authorized': 'commit(?:s|ted|ting)?', 'Push authorized': 'push(?:es|ed|ing)?', 'Tag/release/publication/provenance authorized': 'tag(?:s|ged|ging)?|releas(?:e|es|ed|ing)|publish(?:es|ed|ing)?|publications?|provenance'}      # the forms of these words that check-authorization-binding.sh counts, and no others
def meant(t): return re.sub(r'(?i)(?:\b(?:no|not|never|without|except)|n[\'’]t)\s+(?:(?:commit|push|tag|releas|publi[sc]|provenance)\w*[\s,/]*(?:(?:and|or|nor)\s+)?)+', ' ', t)      # "commit, but do not push" is no grant to push
def about(k, t): return re.search(r'(?<![^\W_])(?:%s)(?![^\W_])' % ACTS[k], meant(t).translate({n: n + 32 for n in range(65, 91)}))      # whole words, A-Z read like a-z: "pushbutton" is no push
def grant_path(root, text):
    """where the record of a grant lies. text is the whole Status evidence of its row, taken as a path from the run folder and as one from the project, the folder that holds .IMPLEMENTAUDIT. "" if neither has such a file, also if it really lies outside both; a Refuse if each has one of its own. No other folder is searched and no name is guessed. A caller that has read the files already puts its own lookup in the place of this function; no other line looks for a record"""
    run = top = os.path.abspath(root); found = set()
    while top != os.path.dirname(top) and os.path.normcase(os.path.basename(top)) != os.path.normcase('.IMPLEMENTAUDIT'): top = os.path.dirname(top)
    bases = [run] + ([os.path.dirname(top)] if top != os.path.dirname(top) else []); real = [os.path.join(os.path.realpath(b), '') for b in bases]
    for p in [os.path.realpath(y) for y in [os.path.join(b, text) for b in bases] if os.path.isfile(y)]:
        found.update([os.path.join(b, p[len(q):]) for b, q in zip(bases, real) if os.path.normcase(p).startswith(os.path.normcase(q))][:1])      # one file has one path here, however it was named
    if len(found) > 1: raise Refuse('the path "%s" is ambiguous: the run folder and the project each have such a file' % text[:120])
    return found.pop() if found else ''
def granted(r, rows, root, tdirs):
    """what an active grant row is about, and why it proves nothing ("" if it does prove that). It is about the action of the record that its Status evidence names, else about its Subject if that names one of the three; "" if neither tells. rows: every standing-authorization row, also those that are over. The reasons come in the order of check-authorization-binding.sh, and in its words where it has some"""
    x = r['status evidence']; who = x[:120]; p = bad = ''; twin = None; f = {}; v = {}
    try:
        p = x and grant_path(root, x)
        twin = next((o for o in rows if o is not r and o['authority'] == 'owner' and (o['reference'], o['subject']) == (r['reference'], r['subject']) and (o['status evidence'] == x or (p and o['status evidence'] and grant_path(root, o['status evidence']) == p))), None)
    except Refuse as e: bad = str(e)
    if p:
        try: f = read(KINDS['grant'], p, tdirs); v = f['#lines']['fields']
        except Refuse as e: bad = bad or 'malformed authorization: %s: %s' % (who, e)
        if 'action' not in v: SEEN.pop()      # no record of a grant
    t = meant(r['subject']); a = v['action'][0] if 'action' in v else t if any(about(k, t) for k in ACTS) else ''
    if r['authority'] != 'owner': return a, 'its Authority is "%s", not owner' % r['authority'][:60]
    if not x: return a, 'missing active grant: its Status evidence is empty'
    if twin: return a, 'duplicate or withdrawn active grant: row %s (%s) has the same Reference, Subject and record' % (twin['instr'], twin['status'])
    if bad or not p: return a, bad or 'auth file not found: %s (only the run folder and the project count)' % who
    for k in ('source', 'issued_at', 'grant_quote', 'scope', 'lifecycle', 'action'):
        if k not in v: return a, 'missing grant source metadata: ' + k
    bad = grant_decide(f)
    if bad: return a, 'malformed authorization: %s: %s' % (who, bad)
    if (bare(v['source'][0]), bare(v['action'][0])) != (r['reference'], r['subject']): return a, 'grant metadata differs from STATE: the record has the source "%s" and the action "%s", the row has the Reference "%s" and the Subject "%s"' % tuple(y[:60] for y in (v['source'][0], v['action'][0], r['reference'], r['subject']))
    return a, ''
def unsettled(state, root, tdirs):
    """templates/STATE.md 223-233: `yes` comes only from an active owner row whose record proves it. Of the rows about this action none may be wrong, also not beside a right one; a row about something else neither helps nor harms. Without a yes no record is looked for"""
    v = state['#lines']['fields']; yes = [k for k in ACTS if on('SAME.grant') and bare(v.get(k, [''])[0]).casefold() == 'yes']
    rows = [r for r in table(state, 'instructions') if yes and r['kind'] == 'standing-authorization']; G = [(r, *granted(r, rows, root, tdirs)) for r in rows if r['status'] == 'active']
    for k in yes:
        if all(a and not about(k, a) for _, a, _ in G): return 'STATE.md says "%s: yes", but no active standing-authorization row grants it%s. Fix: add the row of the grant, or write no' % (k, ''.join('; row %s is about "%s"' % (r['instr'], a[:60]) for r, a, _ in G))
        mine = [x for x in G if about(k, x[1]) or about(k, x[0]['subject'])]; pick = [x for x in mine if x[0]['authority'] in ('owner', '')] or mine or [x for x in G if not x[1]]      # a grant of somebody else is not the owner's; one that names nobody is unclear
        r, _, bad = next((x for x in pick if x[2]), ({}, '', ''))
        if bad: return 'STATE.md says "%s: yes", but %srow %s does not prove it: %s%s' % (k, '' if mine else 'neither the Subject nor the record of an active standing-authorization row says that it is about this; ', r['instr'], bad, '' if '. Fix: ' in bad else '. Fix: let the row name in Status evidence only the path of a complete record, in Reference its source and in Subject its action, and keep that row once; or write no')
def epoch(state):
    """templates/PROTOCOL.md, continuity boundaries: nothing is changed or closed before the files were compared with the real state. A first epoch with an empty table has no boundary behind it and needs no row"""
    e = state['#lines']['fields'].get('Current epoch', [''])[0]; T = table(state, 'epochs'); x = [r for r in T if r['epoch'] == e]
    if not on('NEED.epoch') or (not T and (not e or re.fullmatch('G0001|e0*1', e))): return ''
    if not e: return 'STATE.md has a table of epochs, but no line "Current epoch: <name>"'
    if not x: return 'the current epoch "%s" has no row in its table, so nobody can see whether the files were compared with the real state' % e
    for r in x:
        if r['reconciled'].casefold() != 'yes': return 'the current epoch %s has "Reconciled: %s"; compare the files with the real state first, then write yes' % (e, r['reconciled'])
    if len({r['repo identity'] for r in x}) > 1 and (1, FRAME[2:]) not in state['#titles']: return 'the current epoch "%s" has rows with different repo identities; keep the one that is right' % e
    return ''
def unread(root):
    """which files of the run were not looked at"""
    seen = {os.path.realpath(p) for p, _, _ in SEEN}; rest = [os.path.relpath(os.path.join(d, x), root).replace(os.sep, '/') for d, _, names in sorted(os.walk(root)) for x in sorted(names) if os.path.realpath(os.path.join(d, x)) not in seen]
    md = [x for x in rest if x.endswith('.md')]
    if rest: NOTES.append('not read: ' + ', '.join(md[:20] + (['%d more .md files' % (len(md) - 20)] if len(md) > 20 else []) + (['%d other files' % (len(rest) - len(md))] if len(rest) > len(md) else [])))

# ---------- a pause while the files do not read in full. No word of the command line: the official yield imports pause_read and calls it after stop or micro has answered 1. Nothing that goes on, hands over or closes may call it
FIXED = {k: Rec(r) for k, r in current.rules.items()}; HALTS = CUR[CUR.index('Blocker'):]      # fields of "Current phase" that say whether and how a run stands still: those with fixed values, and those that hold text
LOCAL = ('Andon log', 'Execution identity')      # these parts tell of single events and phases, and PROTOCOL.md wants the interruption point in the Andon log: a phase or a blocker named there is not said of the run
GOES_ON = re.compile(r'[*_~`"\'“”’)\]]*[ \t]*(?:[^\W\d_A-Z]|(?:MUST|SHALL|SHOULD|MAY|CAN|CANNOT|IS|ARE|WILL)\b)')      # behind a marker: the words of a sentence
def ending(l, state):
    """the marker in this line that ends the run or hands it over: alone, in bold type, as a title, behind a result mark, misspelled, or with a remark behind it. In a quotation, a table row, an open task or a sentence it is only named. state: the line is from STATE.md, where the real marker belongs; in the other files a list item, an indented line and code marks only name it too"""
    t = re.sub('<!--.*?-->', '', clean(l)).strip(' \t')
    if re.match(r'(?i)[>|]|\W*(?:\[[ \t]*(?:open|pending|to[- ]?do)?[ \t]*\]|[☐⬜])', t) or (not state and (l[:1] in ' \t`' or LIST.match(l))): return None
    t = re.sub('^' + DECO, '', MARK.sub('', t))
    for w in STATE['ends']:
        m = re.match(r'([A-Za-z]+(?:[ _-][A-Za-z]+){%d})(?![_-]?[A-Za-z0-9])(.*)' % w.count('_'), t)
        if m and ('_' in m.group(1) or m.group(1).isupper()) and near(m.group(1), w) and not GOES_ON.match(m.group(2)) and (state or not re.match(r'[ \t]+[A-Z][a-z]', m.group(2))): return w      # in a plan "AUDIT_COMPLETE Criteria" is a title about it
def labelled(seg):
    """lines with their number and the label of the code block in which they stand: '' outside of one, 'example', or 'text' for any other. The fences belong to their block"""
    c = b = ''
    for n, l in seg:
        if c: yield n, l, b; c = '' if closes(l, c) else c
        elif fence(l): c = fence(l); b = 'example' if example(l) else 'text'; yield n, l, b
        else: yield n, l, ''
def first_block(seg):
    """the numbers of the lines of a code block without a label, if it is the first thing in this part. No line of a block counts in STATE.md, so a pause passes over it as over one with the label example. Its bounds must be beyond doubt: two equal fences, each alone at the start of its line, and nothing like a fence between them. Any other block is none of these"""
    i = next((i for i, (_, l) in enumerate(seg) if l), 0); j = next((j for j in range(i + 1, len(seg)) if FENCE.match(seg[j][1])), 0)
    return {n for n, _ in seg[i:j + 1]} if j and re.fullmatch('`{3,}|~{3,}', seg[i][1]) and seg[i][1] == seg[j][1] else set()
def at_rest(lines, tdirs):
    """the table "Current phase" of STATE.md and the lines of a pause block, read as strictly as in every other call, but for a plain code block in front of that table (first_block). The rest of the file is not certified, but each of its lines is looked at: none may say a field of a pause once more, begin a second such table, or leave open where this part begins and ends"""
    lines = open_ends(lines); ours = ('Current phase', 'IMPLEMENTAUDIT_PAUSE'); part = {}; keep = set(); hidden = 0; over = 'a run that is over is closed or handed over, not paused'
    kind = dict(STATE, deciding=FIXED, deep=None, shipped={key(w) for w in PROTOCOL if w not in STATE['ends'] + ours}, parts=[q if q.name in ours else Part(q.name, q.begin, notes=True, fields=q.fields) for q in STATE['parts']])
    kind['again'] = [q.name for q in kind['parts'] if q.name not in ours]      # only what decides here has to stand once and under its exact name
    for p, at, seg in split(kind, lines):
        title = [(at, lines[at - 1], '')] if at and (p.name in ours or p.name.startswith('own section')) else []; quiet = first_block(seg) if p.name == ours[0] else ()
        for n, l, b in title + list(labelled(seg)):
            m = FIELD.match(l); part[n] = p, 'example' if n in quiet else b
            if (p.name == ours[0] and n not in quiet) or (p.name == ours[1] and not b and (n == at or (m and m.group(1) in PAUSED))): keep.add(n)
    if not any(p.name == ours[0] for p, _ in part.values()): keep |= {n for n, (p, b) in part.items() if p is STATE['pre'] and not b and lines[n - 1].lstrip(' \t')[:1] == '|'}      # older files have the table without its heading
    f = parse(STATE, [l if n in keep else '' for n, l in enumerate(lines, 1)], tdirs); cur = now(f); top = f['#tables'].get('current', 0); row = {bare(c[0]): n for n in keep for c in [cells(lines[n - 1])] if c}
    def bad(k, what, fix=''): refuse(row.get(k, top), what, fix)
    def tells(v): return '{{' not in v and not re.fullmatch(r'(?i)\W*(?:(?:none|no|nothing|n/?a|not[- ]applicable|unknown|tbd|to[- ]?do|pending)\b\W*)?|\W*<[^<>]*>\W*', v)
    s = cur.get('Status', ''); o = cur.get('Audit object state', ''); x = f.get(ours[1], empty()); block = {k: v[0] for k, v in x['fields'].items()}
    if not s: bad('Status', 'STATE.md has no table "Current phase" that says the Status', 'write the table of the template below "## Current phase"')
    if s == 'DONE': bad('Status', 'the Status is DONE', over)
    if re.search(r'(?i)\b(?:terminal|clos(?:ed|ure)|completed?|done|finished|hand(?:ed|off))\b', o) and not re.match(r'(?i)\W*(?:open|not|in progress)\b', o): bad('Audit object state', 'the audit object state does not say that the run is open', 'write open if it is; ' + over)
    for k, v in cur.items():
        if k not in ('Next action', 'Next probe', 'Re-entry condition', 'Resume point') and ending(v, True): bad(k, '"%s" names a handoff or an end' % k, over)      # "Handoff basis" and "Handoff evidence" may be filled in: a reason or a request hands nothing over, a marker in them does
    for k in {'PAUSED': ('Pause reason', 'Resume point', 'Pause trigger'), 'BLOCKED': ('Blocker',)}.get(s, ()):
        if not tells(cur.get(k, '')): bad(k, 'the Status is %s, but "%s" says nothing' % (s, k), 'write there what is true')
    if not cur.get('Phase') and s != 'open' and cur.get('Pause phase context') != 'OUTSIDE_PHASE': bad('Phase', 'the table "Current phase" does not say the Phase')
    if number(block.get('Phase', cur.get('Phase', ''))) != number(cur.get('Phase', '')): refuse(x['at']['Phase'], 'the pause block names another phase than the table "Current phase"', 'correct the one that is wrong, or take an old block out')
    if block.get('STATE.md', '').startswith('not'): refuse(x['at']['STATE.md'], 'the pause block says that STATE.md is not updated', 'update the table "Current phase" first')
    for n in sorted(part):
        p, b = part[n]; l = lines[n - 1]; c = (cells(l) or cells(l + '|')) if l.lstrip(' \t')[:1] == '|' else None; hd = [key(y) for y in c or ()]
        if not b and '-->' in l: hidden = 0
        if not b and COMMENT.search(CODE.sub('', l)): hidden = n
        if hidden and n in keep: refuse(hidden, 'a comment over several lines reaches into the part "Current phase" or the pause block', 'write each comment on one line')
        if n in keep or b == 'example': continue
        how = 'if the code block only shows an example, write the word example behind its opening fence' if b else 'keep it in the one table below "## Current phase", and write a remark as a sentence'
        if c and (CURRENT.fits(hd) or CURRENT.like(hd)): refuse(n, 'a second table with the columns Field and Value', how)
        if (b and len(hd) != 2) or (c and n < len(lines) and dashes(lines[n])) or (not c and FIELD.match(l) and FIELD.match(l).group(1) in p.fields): continue      # text in a block, the heading row of another table, a field that belongs to its part
        t = MARK.sub('', clean(l)); u = re.sub('^' + DECO, '', t); m = SEP.search(u); name = (u[:m.start()] if m else u).strip(' \t*_`~"\'.:,;#'); rest = u[m.end():].strip(' \t|*_`') if m else ''; pair = not c or len(c) == 2
        if not c and not rest and near(name, ours[0], 5): refuse(n, 'the name of the part "Current phase" stands in another layout', 'keep the one title "## Current phase"')
        if pair and p.name not in LOCAL and (key(name) == 'current phase' or (key(name) == 'phase' and re.search(r'\d', cur.get('Phase', '')))) and re.search(r'\d', rest) and number(rest) != number(cur.get('Phase', '')): refuse(n, 'this line names another phase than the table "Current phase"', how)
        if re.match('handoff state|run (?:terminal disposition|status|state)', key(name)) and (ending(rest, True) or re.match(r'(?i)\W*(?:ready|done|closed|completed?|terminal)\b', rest)): refuse(n, 'this line names a handoff or an end', over)
        k = begins(t, FIXED, row=bool(c)) or (pair and rest and next((k for k in HALTS if near(name, k) and (p.name not in LOCAL or re.match('Pause|Resume|Handoff|Pending', k))), None))
        if k: refuse(n, '"%s" stands outside the table "Current phase"' % k, how)
    return cur
def pause_read(state_path, documents, tdirs):
    """every field of the table "Current phase" with its value, if STATE.md says beyond doubt that the run only stands still and no document says that it is over or handed over; else Refuse, with file and line. It allows nothing but the pause itself: what else is wrong in the files stays refused everywhere else, and nothing here certifies it.
    documents: absolute path -> bytes of STATE.md (its key is state_path), of the ROADMAP.md in use if there is one, and of the phase files. Only the templates in tdirs are read from disk. Before the fields are given back, every document was looked at to its last line, also behind the line that stopped the full reading.
    The caller still judges what cannot be seen here: whether a document is missing or has changed, whether the current phase is the right one, and the other rows that each Status needs. An error that is no Refuse is no answer"""
    if state_path not in documents: refuse(0, 'STATE.md is not among the documents, so nothing says how the run stands')
    plain = dict(name='text', level=0, pre=Part('(the whole file)', 'pre', notes=True), parts=[], markers={}, deciding={}, deep=None); cur = None
    for path in sorted(documents, key=lambda y: (y != state_path, y)):
        try:
            lines = decode(documents[path])
            for n, l, b in labelled(split(plain, lines)[0][2]):
                w = not b and ending(l, path == state_path)
                if w: refuse(n, 'the marker %s stands here: it ends or hands over, it does not pause' % w, 'if the line only names the marker, write it inside a sentence')
            if path == state_path: cur = at_rest(lines, tdirs)
        except Refuse as e: raise Refuse('%s: %s' % (os.path.basename(path), e)) from None
    return cur

MODES = {'run': 'closing the run', 'close': 'the closing call', 'surface': 'surface inspection, bound to no run', 'hand': 'handing the run over', 'go': 'going on with the run', 'inspect': 'only a look, no permission', 'stop': 'pausing the run', 'micro': 'a micro run'}
def main(a):
    """0 right and complete, 1 refused, 2 could not check, 3 nothing to check. A crash is never a pass."""
    SEEN.clear(); NOTES.clear(); LEFT.clear(); OVER.clear(); what = a[0] if a else ''; form = what == 'form'
    try:
        if what in MODES: d = globals()[what](*a[1:]); what = MODES[what]
        else:
            if form: a = a[1:]; what = a[0]
            kind = KINDS[a[0]]; f = read(kind, a[1], a[2] if len(a) > 2 else ''); d = kind['decide'](f); what = kind.get('says', what)
            if what == 'phase' and 'IMPLEMENTAUDIT_PHASE_DONE' not in f: what = 'phase, not finished yet'
            if form and d and not d.startswith(NOTHING): d = None
    except Refuse as e: d = None; r = 'REFUSE ' + (getattr(e, 'file', '') if what in MODES else '') + str(e)
    except Exception as e: print('COULD NOT CHECK: %s: %s' % (type(e).__name__, str(e)[:200])); return 2
    else: r = None if not d else 'NOTHING TO CHECK: ' + d[len(NOTHING):] if d.startswith(NOTHING) else 'READ, not complete: ' + d
    if r: print(r + '. If you do not know a value, do not make one up: check it, or leave it open' + '. If this run was finished earlier, leave its files as they are' * bool(OVER)); return 3 if r.startswith('NOTHING') else 1
    try: told = report()
    except Exception as e: print('COULD NOT CHECK: %s: %s' % (type(e).__name__, str(e)[:200])); return 2
    print('READ' + ' and complete' * ('not finished' not in what and not LEFT) + ' (%s): the form is right and %s; whether they are true was not checked' % (what, '; '.join(LEFT) or ('the facts fit' if len(SEEN) > 1 else 'nothing that this form judges is open; its facts were compared with no other file')) if not form else 'READ (%s): the form is right; whether it is complete was not judged' % what)
    print(told); return 0
def report():
    # what was read: every file with its number of records, one hash of them all, one of this program
    here = [os.path.dirname(os.path.abspath(p)) for p, _, _ in SEEN]; top = os.path.commonpath(here) if len({os.path.splitdrive(x)[0] for x in here}) == 1 else ''
    names = [(os.path.relpath(os.path.abspath(p), top) if top else os.path.abspath(p)).replace(os.sep, '/') for p, _, _ in SEEN]
    return '\n'.join(['  ' + x for x in NOTES] + ['  read: ' + ', '.join('%s (%d records)' % (n, x[2]) for n, x in zip(names, SEEN)),
        '  sha256 of these files %s, of this reader %s' % (hashlib.sha256(''.join('%s  %s\n' % (x[1], n) for n, x in sorted(zip(names, SEEN))).encode()).hexdigest(), hashlib.sha256(open(__file__, 'rb').read()).hexdigest())])
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))


# The caller creates a fresh module namespace for each verified observation.
# All document decisions and inventory lookups use that caller's retained set.
def check_observation(args, inputs, facts, source):
    import contextlib, io, stat, types
    host = os
    def key(p):
        return host.path.normcase(host.path.abspath(p))
    held = {}
    for path, data in inputs.items():
        if not host.path.isabs(path) or not isinstance(data, bytes) or key(path) in held:
            raise ValueError("ambiguous or missing input capture")
        held[key(path)] = data
    if not held:
        raise ValueError("empty input capture")
    members = {}
    bank = key(host.path.join(args[1], "phases"))
    if facts.get("bank") is False and any(p.startswith(bank + host.sep) for p in held):
        raise ValueError("captured phases under missing bank")
    spelling = {}
    for original in inputs:
        actual, name = host.path.split(original)
        parent = key(actual)
        spelling[parent] = actual
        members.setdefault(parent, []).append(name)

    def walk(directory):
        top = key(directory)
        for parent, names in members.items():
            if parent == top or parent.startswith(top + host.sep):
                yield spelling[parent] if parent != top else directory, [], names

    # Absence is a decision too. The caller enumerates every phase and
    # supplies the bank observation even when it is empty. Selected native
    # views remain the only source of canonical records.
    mode = args[0]
    micro_close = facts.pop("micro_close", False)
    inspection = facts.pop("inspect_pending", False)
    if type(inspection) is not bool or inspection and (micro_close or not (
            mode == "go" and facts.get("route") == "resume" and len(args)==6 and not args[3]
            or mode == "micro" and facts.get("route") == "micro")):
        raise ValueError("invalid open-record inspection")
    if micro_close and mode != "micro":
        raise ValueError("invalid micro observation")
    mapped = {}
    run = key(args[1])
    road = key(host.path.join(run, "ROADMAP.md"))
    complete_bank = mode in ("go", "stop", "run", "micro")
    if mode == "hand":
        mapped[road] = key(facts["pair"][1])

    def present(path):
        target = mapped.get(key(path), key(path))
        if target in held:
            return True
        if complete_bank and host.path.dirname(target) == bank and re.fullmatch(
                r"phase-[0-9]+\.md", host.path.basename(target)):
            return False
        if target == road and mode == "micro" and (micro_close or facts.get("selected",(None,False))[1] is None):
            return False
        raise ValueError("uncaptured file inquiry: " + str(path))

    def exists(path):
        target = key(path)
        if target == bank and complete_bank:
            if micro_close:
                return False
            if mode == "go" and not facts and bank in members:
                return True
            if type(facts.get("bank")) is not bool:
                raise ValueError("missing phase bank observation")
            return facts["bank"]
        if target in held or target in members:
            return True
        raise ValueError("uncaptured existence inquiry: " + str(path))


    # Supplement the primary observation only with references named by its
    # selected STATE. Never search arbitrary ancestors. The observation owner
    # keeps custody, including negative observations and mutation witnesses.
    from pathlib import Path
    base = Path(host.path.abspath(args[1]))
    # The project holds the nearest .IMPLEMENTAUDIT in the run's own path, the
    # run folder included, as in grant_path. Names alone decide, no lookup.
    home = next((p for p in (base, *base.parents)
                 if host.path.normcase(p.name) == host.path.normcase(".IMPLEMENTAUDIT")), None)
    repo = base if home is None else home.parent
    catalogue = facts.pop("inventory", None)
    paths = {}
    extra = facts.pop("reference_stamps", None)
    granted_paths = {}
    native = None
    if mode in ("go", "stop", "hand", "close", "run"):
        which = 3 if mode=="stop" else 4
        if len(args)>which and Path(args[which]).name == "native-STATE.md":
            native = Path(args[which]).parent / "native-records"
    readings = {}
    def stamp(st):
        return [st.st_dev, st.st_ino, st.st_mode, st.st_size,
                st.st_mtime_ns, st.st_nlink, st.st_ctime_ns]

    def witness(path):
        try:
            st = host.lstat(path)
        except FileNotFoundError:
            return None
        if getattr(st, "st_file_attributes", 0) & 1024 or stat.S_ISLNK(st.st_mode):
            raise ValueError("aliased referenced record")
        if stat.S_ISDIR(st.st_mode):
            return [st.st_dev, st.st_ino, st.st_mode]
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_size > 1000000:
            raise ValueError("unsafe or oversized referenced record")
        return stamp(st)

    def bounded(top, path):
        # The one custody of a file read here: real folders from top on, no
        # link, one identity until verify_references. None if it is absent.
        folder = top
        for part in path.relative_to(top).parts:
            identity = witness(folder)
            if identity is None:
                paths[folder] = None
                return None
            if len(identity) != 3 or paths.setdefault(folder, identity) != identity:
                raise ValueError("reference directory changed or absent")
            folder = folder / part
        identity = witness(path)
        paths[path] = identity
        if identity is None:
            return None
        if len(identity) != 7:
            raise ValueError("referenced record is not a regular file")
        flags = host.O_RDONLY | getattr(host, "O_BINARY", 0) | getattr(host, "O_NONBLOCK", 0)
        with host.fdopen(host.open(path, flags | getattr(host, "O_NOFOLLOW", 0)), "rb") as fh:
            opened = stamp(host.fstat(fh.fileno()))
            if opened[:6] != identity[:6]:
                raise ValueError("referenced record changed before reading")
            data = fh.read(opened[3] + 1)
            if len(data) != opened[3] or stamp(host.fstat(fh.fileno())) != opened or witness(path) != identity:
                raise ValueError("referenced record changed while reading")
        return data, opened

    # A close may name the same STATE by its place among the mapped records.
    # Beside a pair resolution it must be that view of this very run. Without
    # one the name is arbitrary and selects no native view.
    if mode == "close" and native is None and len(args) > 4:
        mapped_state = Path(host.path.abspath(args[4]))
        pair = mapped_state.parent.parent
        if (key(mapped_state) == key(pair / "native-records" / "STATE.md") and key(mapped_state.parent) != run
                and (resolution := bounded(pair, pair / "resolution.json")) is not None):
            twin = bounded(pair, pair / "native-STATE.md")
            try:
                value = json.loads(resolution[0])
                value = value.get("predecessor", value)      # the form before the first pointer
                ours = run.endswith(host.path.normcase("/" + value["run_root_identity"]))
            except (ValueError, KeyError, TypeError, AttributeError):
                ours = False
            if not ours or twin is None or twin[0] != held.get(key(mapped_state)):
                raise ValueError("selected native view does not match this run")
            native = mapped_state.parent

    matched = set()
    def mirrored(path, grant):
        # Why the selected native view does not hold this record, or "". It
        # decides also for a file that the caller already holds or lists. Only
        # a reference is held to it. The phase bank stays with the physical
        # run, and so does a superseded plan in it, but never a grant.
        name = key(path)
        if (native is None or name in matched or not path.is_relative_to(base)
                or not grant and path.is_relative_to(base / "phases")):
            return ""
        copy = bounded(native, native / path.relative_to(base))
        if copy is None:
            return "record absent from selected native view"
        if copy[0] != held[name]:
            return "record differs from selected native view"
        matched.add(name)
        return ""

    def capture(path):
        name = key(path)
        if name in held:
            return True
        if name in readings:
            return readings[name] is not None
        if catalogue is not None and path.is_relative_to(base):
            if str(path) not in catalogue:
                # A spelling alias or an excluded control cannot substitute
                # for a retained record. The inventory owner verifies absence.
                if any(key(candidate) == name for candidate in catalogue):
                    raise ValueError("noncanonical referenced record")
                readings[name] = None
                return False
            data = catalogue[str(path)]
            if not isinstance(data, bytes):
                raise ValueError("missing captured record")
            held[name] = data
            return True
        if len(readings) >= 4096:
            raise ValueError("too many referenced records")
        record = bounded(repo, path)
        if record is None:
            readings[name] = None
            return False
        data, opened = record
        if sum(len(v) for v in readings.values() if v is not None) + len(data) > 16000000:
            raise ValueError("referenced records exceed read budget")
        if extra is not None:
            extra["@record/"+path.relative_to(repo).as_posix()] = [hashlib.sha256(data).hexdigest(), opened]
        readings[name] = held[name] = data
        return True

    def referenced(text, grant):
        nonlocal grant_fault
        if not isinstance(text, str) or not text or any(ord(c) < 32 for c in text):
            raise ValueError("invalid referenced record")
        p = Path(text)
        if ".." in p.parts or p.drive and not p.is_absolute() or any(":" in s for s in p.parts[1 if p.drive else 0:]):
            raise ValueError("reference escapes the selected run")
        options = [base / p]
        if grant and base != repo and not p.is_absolute():
            options.append(repo / p)
        found = {}
        fault = ""
        for path in options:
            if not path.is_relative_to(repo if grant else base):
                raise ValueError("reference outside observation scope")
            if capture(path):
                fault = mirrored(path, grant) or fault
                found[key(path)] = path
        if len(found) > 1:
            fault = "ambiguous referenced record"
        if fault:
            # Ambiguous, unmapped or different: no such record proves a grant.
            # A pause may still go on, as if there were none. grant_fault then
            # keeps its answer at the separate, limited one below.
            if not grant or mode != "stop" or facts.get("yield_fields") is None:
                raise ValueError(fault)
            grant_fault = True
            return ""
        if not found:
            return ""
        return str(next(iter(found.values())))

    def verify_references():
        for path, prior in paths.items():
            if witness(path) != prior:
                raise ValueError("reference changed during validation")

    def bound_grant(run_root, name):
        if key(run_root) != run:
            raise ValueError("different grant root")
        if not name:
            return ""
        if name not in granted_paths:
            raise ValueError("uncaptured grant reference")
        return granted_paths[name]

    files = types.SimpleNamespace(**vars(host.path))
    files.isfile = present
    files.lexists = exists
    files.realpath = host.path.abspath
    view = types.SimpleNamespace(**vars(host))
    view.path = files
    view.walk = walk
    templates = host.path.join(host.path.dirname(__file__), host.pardir, "templates")
    allowed = {key(host.path.join(templates, name)): sig for name, sig in {'final-report.md': [4529, '41c759592ec29199ceeb9b655f39ba0abe28054c8bc8615d7c6ebfabb33bcb97'], 'phase-goal.txt': [13099, 'a3bbd43bfac8acef43d1468837256aaea196c1c33b41aab6b0e391a0a576d5c7'], 'respec-impact-set.md': [1211, '458a1092a800fb019c1960db6ecbde2cd48d65c8c79f81c9c71c5d912bca689d'], 'ROADMAP.md': [3512, 'abdaec32627231b55b545849cbac3176f499f74359aeece9af0a2a866ad2543a'], 'STATE.md': [10979, '97db320b9ff7c4550aab3983c2e0209cc235d144ef3ef66cf7c85d93ebe162bc']}.items()}
    def supplied(path, mode):
        if mode != "rb":
            raise ValueError("only binary reads are supported")
        absolute = mapped.get(key(path), key(path))
        if absolute == key(__file__):
            return io.BytesIO(source)
        if absolute in allowed:
            info = host.lstat(path)
            if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
                raise ValueError("unsafe template")
            with io.open(path, "rb") as handle:
                data = handle.read(allowed[absolute][0] + 1)
            if hashlib.sha256(data).hexdigest() != allowed[absolute][1]:
                raise ValueError("template differs from reader")
            return io.BytesIO(data)
        if absolute not in held:
            raise ValueError("uncaptured input " + str(path))
        return io.BytesIO(held[absolute])

    parent = host.environ.get("IMPLEMENTAUDIT_OBSERVED_INPUTS")
    if parent is not None and args[0] in ("close","closing","handoff","surface"):
        parent_paths = [args[2],args[4],args[5]] if args[0] == "close" else [args[1]]
        if parent != " ".join(hashlib.sha256(held[key(p)]).hexdigest() for p in parent_paths):
            raise ValueError("selected inputs differ from parent observation")
    parsed = {}
    interpret = read
    old_take, old_plans = take, replaced
    def record_event(kind, line, n, F):
        outcome = old_take(kind, line, n, F)
        if kind["name"] in ("closing", "handoff"):
            name, _ = record(kind, line)
            accepted = F["#lines"]["fields"][name][-1]
            F["#lines"].setdefault("observations", []).append((name, accepted, n, line))
        return outcome
    def remember_plans(root, state):
        result = old_plans(root, state)
        state["#superseded_plans"] = frozenset(key(p) for p in result)
        return result
    def observe(kind, path, *rest, **kwargs):
        legacy = None
        if inspection and kind["name"] == "state" and key(path) == key(facts["selected"][0]):
            # These spellings describe an outstanding obligation. Keep the
            # exact cells for comparison and never turn one into a resolution.
            legacy = {"lines": [], "allowed": ("open","unresolved") if mode=="micro" else ("open",)}
            kind = dict(kind, legacy_open=legacy)
        result = interpret(kind, path, *rest, **kwargs)
        if legacy and legacy["lines"]:
            current = now(result)
            markers = [k for k,_ in result["#markers"]]
            if mode == "micro":
                allowed = (len(markers) == 1 and markers[0] in ("AUDIT_HANDOFF", "ANDON_HANDOFF")
                           and result["#last"] == markers[0]
                           and current.get("Status","BLOCKED") == "BLOCKED"
                           and current.get("Audit object state","open") == "open")
            else:
                allowed = (not markers and current.get("Status") in ("IN_PHASE","PAUSED","BLOCKED","INTERRUPTED","open")
                           and current.get("Audit object state") == "open")
            if not allowed:
                raise Refuse("STATE.md line %d: an old open outcome cannot prove completion" % legacy["lines"][0])
            NOTES.append("STATE.md line %d: old outcome still open; no completion or permission granted" % legacy["lines"][0])
        if kind["name"] == "state":
            if mode in ("stop","go","run","hand") or (
                    mode == "close" and now(result).get("Status") == "DONE"):
                flags = result["#lines"]["fields"]
                if any(bare(flags.get(k, [""])[0]).casefold() == "yes" for k in ACTS):
                    grants = [r for r in table(result, "instructions")
                              if r["kind"] == "standing-authorization"]
                    keys = {(r["reference"], r["subject"]) for r in grants if r["status"] == "active"}
                    for row in grants:
                        if (row["status"] == "active" or (row["authority"] == "owner" and
                                (row["reference"], row["subject"]) in keys)):
                            name = row["status evidence"]
                            if name and name not in granted_paths:
                                granted_paths[name] = referenced(name, True)
                if mode != "hand":
                    for old in superseded_names(result):
                        if old and old != "none" and not referenced(old, False):
                            raise ValueError("superseded plan is missing")
            result["#run_root"] = key(args[1])
            result["#held_paths"] = frozenset(held)
            result["#resume_route"] = "micro" if args[0] == "micro" else "resume"
            if facts.get("route") in ("resume","micro"):
                result["#bank"] = files.lexists(bank)
        if kind["name"] == "handoff":
            result["#packet_bytes"] = held[key(path)]
        if kind["name"] == "closing":
            result["#held_paths"] = frozenset(held)
            result["#run_root"] = key(args[1]) if args[0] == "close" else None
        if kind["name"] != "grant":
            parsed[key(path)] = (kind["name"], result)
        return result

    grant_fault = False
    original_check = unsettled
    def observe_grants(*args):
        nonlocal grant_fault
        issue = original_check(*args)
        grant_fault = bool(issue) or grant_fault
        return issue
    globals().update(unsettled=observe_grants, grant_path=bound_grant, os=view, open=supplied, read=observe, take=record_event, replaced=remember_plans)
    OFF.clear()
    answer = io.StringIO()
    with contextlib.redirect_stdout(answer):
        status = main(args)
    verify_references()
    message = answer.getvalue()
    first = message.partition("\n")[0]
    mode = args[0]
    pause_fields = facts.pop("yield_fields", None)
    marked = set()
    if pause_fields is not None and status == 0:
        statuses = facts.pop("yield_phases", facts.get("phases", {}))
        for p, old in statuses.items():
            phase = parsed.get(key(p))
            if phase and phase[0]=="phase" and old and old!=bare(old):
                actual = field(phase[1], "IMPLEMENTAUDIT_PHASE_DONE", "Status").strip().lower()
                if actual and actual == bare(old):
                    marked.add(key(p))
    if pause_fields is not None:
        if mode != "stop" or facts.get("route") not in ("resume", "stop"):
            raise ValueError("invalid yield request")
        if type(status) is int and first and (status == 1 or (status == 0 and grant_fault and first.startswith(("READ (", "READ and complete (")))):
            # This is a separate positive check, never an interpretation of
            # the diagnostic. In particular, status 2 (cannot check) is fatal.
            chosen = args[3]
            docs = {p: data for p, data in inputs.items()
                    if p in (chosen, args[4]) or key(p).startswith(bank + host.sep)}
            try:
                pause = pause_read(chosen, docs, args[2])
            except Refuse as exc:
                raise ValueError("stop not confirmed: " + str(exc)) from exc
            if type(pause) is not dict or not pause:
                raise ValueError("no verified stop observation")
            if "Phase" in pause:
                pause["Phase"] = number(pause["Phase"]) or pause["Phase"]
            if pause != pause_fields:
                raise ValueError("pause fields differ between the two readings")
            # The diagnostic is evidence, never a control flag. Only give
            # the stable location and class to the hook, not private prose.
            location = re.search(r'\b(STATE\.md|ROADMAP\.md|phase-[0-9]+\.md): line ([0-9]+):', first)
            issue = ("unreadable record in " + location[1] + " line " + location[2]
                     if location else "record checks incomplete")
            if grant_fault:
                issue = "unverified authorization record"
            elif not location:
                if "status of phase" in first: issue = "phase status disagreement"
                elif "does not list a phase" in first: issue = "unlisted phase file"
            return {"pause_only": issue + ". Full run records not certified. Correct before continuing."}
    # Distinguish an actual negative from a loader or observation failure.
    # Neither can grant continuation. The structural owner still raises below.
    if mode == "go" and type(status) is int and status == 1 and first:
        facts["record_refused"] = True
    if type(status) is not int or status != 0 or not parsed or not first.startswith(("READ (", "READ and complete (")):
        raise ValueError(first or "no verified reading")
    if mode == "surface" and not first.startswith("READ (surface inspection, bound to no run)"):
        raise ValueError("missing limited inspection result")
    if mode in ("run", "hand", "micro", "closing") and not first.startswith("READ and complete ("):
        raise ValueError("no completion proof for " + mode)
    if micro_close:
        micro_state = parsed[key(facts["selected_state"])][1]
        marks = [k for k, _ in micro_state["#markers"]]
        if (not marks or marks[-1] not in ("AUDIT_COMPLETE", "IMPLEMENTAUDIT_RUN_COMPLETE")
                or any(k in ("AUDIT_HANDOFF","ANDON_HANDOFF") for k in marks)
                or any(still_open(micro_state))):
            raise ValueError("micro report has no settled terminal disposition")
    if mode == "go" and len(args) > 3 and args[3]:
        current = now(parsed[key(args[4])][1])
        if current.get("Status") != "IN_PHASE" or number(current.get("Phase", "")) != str(args[3]):
            raise ValueError("live change requires matching IN_PHASE")
    if facts.get("route") in {"resume", "micro"}:
        compare_resume(parsed, facts, marked, going=(mode == "go"))
    elif facts.get("route") in {"run", "stop", "hand"}:
        compare_turn(parsed, facts)
    else:
        if mode in ("handoff", "close", "closing", "surface") and not facts:
            raise ValueError("missing legacy decision")
        compare_observation(parsed, facts)
        if mode == "close":
            # Use the selected STATE that supplied the compared facts.
            status = now(parsed[key(facts["selected_state"])][1]).get("Status")
            if not status:
                raise ValueError("missing run status for closing inspection")
            facts["open_report"] = status != "DONE"
    if marked:
        return {"pause_only": "code marks around phase status in " +
                ", ".join(sorted(host.path.basename(p) for p in marked)) +
                ". Full run records not certified. Correct before continuing."}
    return message

def compare_resume(parsed, facts, marked=(), *, going=False):
    """R1. Compare actual selected records; the route owners decide readiness."""
    import os

    def require(condition, label):
        if not condition:
            raise ValueError("strict resume mismatch: " + label)

    def key(path):
        require(type(path) is str and os.path.isabs(path), "expected absolute input path")
        return os.path.normcase(os.path.abspath(path))

    def cells(name, widths):
        rows = table(state, name)
        require(all(len(row) in widths for row in rows), name + " row width")
        # add_row preserves the validated header order, including legacy
        # Andon rows without Occ. open_ends has already filled missing Notes.
        # as_written kept the one cell that may hold a path between backticks.
        # Put it back as written; the comparison of every cell stays exact.
        return [tuple({**row, **getattr(row, "written", {})}.values()) for row in rows]

    required = {"route", "root", "selected", "current", "epoch", "epochs", "instructions",
                "cold", "andon", "markers", "roadmap", "phases", "superseded", "bank"}
    require(type(facts) is dict and set(facts) == required, "comparison inputs")
    route, pair = facts["route"], facts["selected"]
    require(route in ("resume", "micro") and type(pair) is tuple and len(pair) == 2,
            "route or selected pair")
    root = key(facts["root"])
    state_path = key(pair[0])
    require(state_path in parsed and parsed[state_path][0] == "state", "selected STATE")
    state = parsed[state_path][1]
    require(state["#resume_route"] == route and state["#run_root"] == root, "route or root")
    held = state["#held_paths"]
    require(set(parsed) <= held, "uncaptured reading")
    require(type(facts["bank"]) is bool and facts["bank"] is state["#bank"], "phase directory")
    if not facts["bank"]:
        folder = os.path.join(root, "phases") + os.sep
        require(not any(p.startswith(folder) for p in held), "member of absent phase directory")
    current = [(r["field"], number(r["value"]) if r["field"] == "Phase" else r["value"])
               for r in table(state, "current")
               if r["field"] in ("Run root", "Phase", "Status", "Audit object state")]
    require(facts["current"] == current, "Current phase")
    fields = state["#lines"]["fields"]
    require(facts["epoch"] == fields.get("Current epoch", []), "Current epoch")
    require(facts["epochs"] == cells("epochs", (6,)), "epoch table")
    require(facts["instructions"] == cells("instructions", (10,)), "instruction table")
    require(facts["cold"] == fields.get("cold-review", []), "cold-review rows")
    original, decoded = facts["andon"], cells("andon", (7, 8))
    # Classify a specific input refusal only when all rows match except
    # whole-cell code marks on the outcome. The raw equality veto remains.
    if (going and route == "resume" and type(original) is list and original != decoded
            and len(original) == len(decoded) and all(
                type(row) is tuple and len(row) == len(other)
                and row[:-1] == other[:-1] and type(row[-1]) is str
                and bare(row[-1]) == other[-1]
                for row, other in zip(original, decoded))):
        facts["record_refused"] = True
    require(original == decoded, "Andon log")
    markers = [name for name, _ in state["#markers"] if name != "IMPLEMENTAUDIT_PAUSE"]
    require(facts["markers"] == markers, "terminal markers")

    old = facts["superseded"]
    require(type(old) is frozenset and old <= held, "superseded plan captures")
    require(type(facts["phases"]) is dict, "phase inventory")
    if route == "micro":
        require(pair[1] is None and len(parsed) == 1 and facts["roadmap"] == []
                and not facts["phases"] and not old, "micro scope")
        return

    road_path = key(pair[1])
    require(road_path in parsed and parsed[road_path][0] == "roadmap", "selected ROADMAP")
    require(old == state.get("#superseded_plans"), "superseded plan membership")
    roadmap = [(next(iter(row.values())), row["status"], row.get("depends on"), row.get("review"))
               for row in table(parsed[road_path][1], "phases")]
    require(facts["roadmap"] == roadmap, "ROADMAP phase rows")
    # Planning can precede creating the first phase file. Compare every
    # declared member present in the retained set, including open ones.
    declared = {key(os.path.join(root, "phases", "phase-" + n + ".md")) for n, *_ in roadmap}
    require(len(declared) == len(roadmap), "duplicate declared phase")
    expected = declared & held
    require(set(parsed) == {state_path, road_path} | expected
            and all(parsed[p][0] == "phase" for p in expected), "declared phase readings")
    caller = {key(p): status for p, status in facts["phases"].items()}
    require(len(caller) == len(facts["phases"]) and set(caller) == expected, "phase inventory")
    for path in expected:
        status = field(parsed[path][1], "IMPLEMENTAUDIT_PHASE_DONE", "Status")
        require((bare(caller[path]) if path in marked else caller[path]) == status.strip().lower(), "phase status " + os.path.basename(path))

def compare_observation(parsed, facts):
    """Compare the successful legacy owner's projection with this reader's events."""
    import hashlib, os, re

    def require(condition, label):
        if not condition:
            raise ValueError("strict observation mismatch: " + label)

    def key(path):
        require(type(path) is str and os.path.isabs(path), "expected absolute input path")
        return os.path.normcase(os.path.abspath(path))

    def single(kind):
        matches = [(path, doc) for path, (name, doc) in parsed.items() if name == kind]
        require(len(matches) == 1, "expected one " + kind)
        return matches[0]

    def records(doc):
        # Events come from successful take() calls. The per-name fields alone
        # cannot establish the order of interleaved, repeated records.
        lines = doc["#lines"]
        events = lines.get("observations")
        require(type(events) is list and events, "missing record observations")
        grouped, first, previous = {}, {}, 0
        for name, value, n, line in events:
            require(type(n) is int and previous < n <= doc["#size"], "record order")
            require(all(type(s) is str for s in (name, value, line)), "record type")
            grouped.setdefault(name, []).append(value)
            first.setdefault(name, n)
            previous = n
        require(grouped == lines["fields"] and first == lines["at"], "record population")
        return events

    def check_state():
        path, state = single("state")
        require(path == key(facts["selected_state"]), "selected STATE")
        if "residuals" in facts:
            columns = ("Residual", "Consequential", "Disposition", "Owner / policy ref", "Evidence")
            rows = table(state, "residuals")
            require(all(set(row) == {c.lower() for c in columns} for row in rows),
                    "STATE residual columns")
            require(facts["residuals"] == [{c: row[c.lower()] for c in columns} for row in rows],
                    "STATE residual rows")
        return state

    require(type(facts) is dict, "invalid comparison input")
    if not facts:
        return
    if "packet_fields" in facts:
        require(set(facts) == {"packet_fields", "receiver", "hash_verified", "reproduction"}
                and len(parsed) == 1, "packet scope")
        _, packet = single("handoff")
        raw = packet["#packet_bytes"]
        physical = raw.split(b"\n")
        fields, receiver = [], []
        events = records(packet)
        values = packet["#lines"]["fields"]
        require(all(len(v) == 1 for v in values.values()), "duplicate packet field")
        for name, value, n, _ in events:
            require(name in HANDOFF["lines"] and n <= len(physical), "packet field")
            if HANDOFF["lines"][name].three:
                # The presentation guard judges the name and physical line,
                # leaving the receiver value's grammar to the strict reader.
                row = physical[n - 1]
                if n < len(physical) and row.endswith(b"\r"):
                    row = row[:-1]
                fields.append(("RECEIVER", row.decode("utf-8")))
                receiver.append((name, n))
            else:
                # Check the exact first reading of every field, including
                # Class-3 prose. The typed field grammar omits horizontal
                # padding only.
                row = physical[n - 1].decode("utf-8")
                if n < len(physical) and row.endswith("\r"):
                    row = row[:-1]
                label, colon, tail = row.partition(":")
                require(colon and label.lstrip(" \t") == name, "packet field location")
                bare = tail.strip(" \t")
                # The original owner drops leading spaces only. Outside
                # Class-3 prose it reads padding alone as no value.
                reading = tail.lstrip(" ") if bare or name == "owner_acceptance" else ""
                # That owner refuses padding on the readings selected here, so
                # trimming must not hide it: the typed value has to equal the
                # reading as it stands.
                if name == "subject_repo":
                    # Only the last path component meets the live repository.
                    exact = reading.rpartition("/")[2] != bare.rpartition("/")[2]
                elif name == "packet_content_hash":
                    exact = re.fullmatch("[0-9a-f]{64}", bare)
                elif name in ("handoff_state", "current_state_ref") or name.endswith("_present"):
                    exact = facts["reproduction"]
                else:
                    exact = name in ("claimed_branch", "claimed_tree", "claimed_clean")
                require(value == (reading if exact else bare), "packet field value")
                fields.append((name, reading))
        require(fields == facts["packet_fields"], "packet fields or order")
        require(receiver == facts["receiver"] and all(type(n) is int for _, n in facts["receiver"]),
                "receiver field names or positions")
        require(all(k in values for k in ("packet_id", "packet_version", "sender_run_id",
                                          "packet_content_hash")), "packet identity")
        token = values["packet_content_hash"][0]
        digest = bool(re.fullmatch("[0-9a-f]{64}", token))
        require(facts["hash_verified"] is digest, "packet digest verification")
        if digest:
            n = packet["#lines"]["at"]["packet_content_hash"]
            # Omit just this occurrence, including its LF if present. Keep
            # every other byte even for mixed endings and an unterminated tail.
            start = sum(len(row) + 1 for row in physical[:n - 1])
            end = start + len(physical[n - 1]) + 1
            require(hashlib.sha256(raw[:start] + raw[end:]).hexdigest() == token,
                    "packet content hash")
        require(type(facts["reproduction"]) is bool, "receiver reproduction mode")
        if facts["reproduction"]:
            require(digest and values.get("handoff_state", [""])[0].upper() == "READY",
                    "reproduction needs a verified READY packet")
            # The original owner binds a packet-relative reference, trimmed at
            # its edges only, to the untrimmed packet_id. A tab kept in both
            # agrees there but not with the typed ID, so all three must match.
            source = values.get("provenance_ref", [""])[0].strip()
            if re.match("[pP][aA][cC][kK][eE][tT]:", source):
                require(dict(fields)["packet_id"] == values["packet_id"][0] == source[7:],
                        "packet provenance identity")
        return

    if "report_rows" not in facts:
        require(set(facts) - {"residuals"} == {"selected_state"} and len(parsed) == 1,
                "unknown observation scope")
        check_state()
        return

    required = {"report_rows", "claims", "identity", "obligations", "obligation_rows", "superseded_plans",
                "run_root", "selected_state", "selected_roadmap"}
    require(set(facts) - {"residuals"} == required, "closing scope")
    _, report = single("closing")
    events = records(report)
    values = report["#lines"]["fields"]

    def rows(kinds):
        return [line for name, _, _, line in events if name in kinds]

    def same_rows(old, strict, label):
        # decode() discards only horizontal end padding here. Do not
        # reconstruct records from their values or parse the report again.
        require(type(old) is list and all(type(row) is str for row in old)
                and [row.rstrip(" \t") for row in old] == strict, label)

    require("claim" in values, "missing claim")
    same_rows(facts["report_rows"], rows(("claim", "blocker", "resource-exhausted")),
              "report rows or order")
    # The AWK owner supplies only its actual fields, before missing-key
    # lookups. Use the reader's own claim interpretation from open_lines().
    shared = {"status", "surface", "evidence-surface", "coverage", "range",
              "omission", "capture", "evidence"}
    claims = []
    for value in values["claim"]:
        claim = {"claim": value.split("|", 1)[0].strip()}
        claim.update((k, v) for k, v in named(value).items() if k in shared)
        # The owner projects a capture or evidence cell as written, and takes
        # the locator out of one pair of backticks only to open it. named() has
        # already done so. Compare the written cell where both name exactly the
        # same locator; every other field keeps its direct comparison.
        cell = {a.strip(): b.strip() for a, colon, b in
                (x.partition(":") for x in value.split("|")) if colon}
        for k in ("capture", "evidence"):
            if claim.get(k) and cell.get(k) == "`" + claim[k] + "`":
                claim[k] = cell[k]
        claims.append(claim)
    require(facts["claims"] == claims, "claim fields")
    labels = ("AUDIT_START_ANCHOR", "AUDIT_VERIFY_ANCHOR", "REANCHOR_DISPOSITION",
              "REANCHOR_EVIDENCE", "equivalent_config_attempts", "terminal_qualification",
              "stochasticity_budget", "stochasticity_budget_anchor", "stochasticity_budget_path")
    identity = {}
    if any(k in values for k in labels):
        for k in labels:
            if k in values:
                require(len(values[k]) == 1 and values[k][0], "invalid " + k)
            identity[k] = values.get(k, [""])[0]
    require(facts["identity"] == identity, "closing identity")
    kinds = ("mutation-return", "deferral-resolution", "resolved-history")
    selected = [k for k in kinds if k in values]
    require(facts["obligations"] == selected, "closing obligation selection")
    bindings = facts["obligation_rows"]
    require(type(bindings) is dict and set(bindings) == set(selected), "closing obligation keys")
    for kind in selected:
        same_rows(bindings[kind], rows((kind,)), kind + " rows or order")

    plans = facts["superseded_plans"]
    require(type(plans) is list, "superseded plan list")
    paths = {key(p) for p in plans}
    require(len(paths) == len(plans) and paths <= report["#held_paths"], "superseded plan captures")
    if facts["run_root"] is None:
        # Standalone plan checks belong to the original owner. This reader
        # cannot establish cross-run agreement in the absence of a run.
        require(report["#run_root"] is None and len(parsed) == 1 and "residuals" not in facts
                and facts["selected_state"] is None and facts["selected_roadmap"] is None,
                "unexpected closing inputs")
        return
    require(key(facts["run_root"]) == report["#run_root"], "closing root")
    require(all(k in ("state", "roadmap", "phase", "closing") for k, _ in parsed.values()),
            "unexpected run input")
    state = check_state()
    require(single("roadmap")[0] == key(facts["selected_roadmap"]), "selected ROADMAP")
    require(state.get("#superseded_plans") == paths, "superseded plan membership")


def compare_turn(parsed, facts):
    def expect(ok, name):
        if not ok:
            raise ValueError("turn disposition readings differ: " + name)
    def record(path, kind):
        entry = parsed.get(os.path.normcase(os.path.abspath(path)))
        expect(entry and entry[0] == kind, kind)
        return entry[1]
    route = facts["route"]
    selected, plan = facts["pair"]
    state = record(selected, "state")
    def compare_fields(source, old, new, rules):
        for name, project in rules.items():
            label = name + " in " + source + " (validate-run-root fields vs strict-reader)"
            if name not in old:
                if name in new:
                    detail = "missing from fields"
                    if any("\\|" in v for v in new[name]):
                        detail += ", escaped pipe in strict value"
                    expect(False, label + ": " + detail)
                continue
            expect(name in new and len(new[name]) == 1,
                   label + ": strict value missing or repeated")
            value = new[name][0]
            selected = project(value) if project else value
            if old[name] != selected:
                detail = "different text"
                if chr(96) in value or chr(96) in old[name]:
                    detail = "code marks or padding differ"
                elif "\\|" in value or "\\|" in old[name]:
                    detail = "escaped pipe differs"
                expect(False, label + ": " + detail)

    # The old parser has already projected Phase via phase_cell. Applying
    # number() to both would silently repair a different caller projection.
    compare_fields("STATE Current phase", facts["current"],
                   {k: [v] for k, v in now(state).items()}, {
        "Phase": number, "Status": None, "Audit object state": None,
        "Handoff basis": None, "Blocker": None, "Owner/source": None,
        "Next action": None, "Re-entry condition": None,
    })
    if route == "hand":
        packet = record(facts["record"], "handoff")
        sender = facts["sender"]
        if sender is not None:
            expect(packet["#lines"]["fields"].get("sender_run_id") in ([sender[0]], [sender[1]]),
                   "sender claim identity")
        expect(now(state).get("Run root") == facts["current"].get("Run root"), "sender root")
        values = packet["#lines"]["fields"]
        # Only the four receiver prose values permit whole-value code
        # marks here. The strict reader already decodes Phase and trigger.
        compare_fields("handoff packet", facts["packet"], values, {
            "packet_id": None, "packet_version": None, "packet_content_hash": None,
            "sender_run_id": None, "Phase": None, "Handoff trigger": None,
            "Failing criterion": bare, "Probe and escalation history": bare,
            "Remaining blocker": bare, "Next owner action": bare,
        })
        expect([v[0] for v in packet["#markers"]] == facts["markers"], "handoff markers")
        return
    road = record(plan, "roadmap")
    if route == "run":
        report = record(facts["record"], "closing")
        statuses = {n: r["status"].lower() for n, r in by_number(road).items()}
        expect(statuses == facts["status"], "declared phases and statuses")
        paths = {os.path.normcase(os.path.abspath(p)) for p in facts["plans"]}
        expect(len(paths) == len(facts["plans"]) and state.get("#superseded_plans") == paths,
               "superseded plans")
        ends = [m for m in facts["claims"] if m in ("AUDIT_COMPLETE", "IMPLEMENTAUDIT_RUN_COMPLETE")]
        expect([m for m, _ in report["#markers"] if m in ends] == ends, "terminal markers")
    else:
        expect(route == "stop", "unsupported decision")
