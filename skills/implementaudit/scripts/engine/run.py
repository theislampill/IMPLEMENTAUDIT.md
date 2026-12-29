"""Commands. The rules live here and in records.py, every change goes through store.event.
Free text is never read for meaning: only empty and placeholder text is refused."""
import argparse, ast, datetime, hashlib, json, os, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import blocks, export, hostlog, records, store
from model import COMMANDS, Line
from basic import digest, first, ident, is_model, linked, member, one_name, names, now, ordinary, safe, sha, text, when, whole
from store import Broken, Refused

def imports(rel, body):
    """Paths a Python file may import: module, package, name inside a package, relative import."""
    try: tree = ast.parse(body)
    except (SyntaxError, ValueError): return []
    out = []
    for x in ast.walk(tree):
        if isinstance(x, ast.Import): names = [(0, a.name) for a in x.names]
        elif isinstance(x, ast.ImportFrom): names = [(x.level, '.'.join(filter(None, (x.module, a)))) for a in ['', *(a.name for a in x.names)]]
        else: continue
        for level, name in names:
            parts = name.split('.') if name else []; base = pathlib.PurePosixPath(rel).parent
            for _ in range(level - 1): base = base.parent
            pre = (base.as_posix() + '/').replace('./', '', 1) if level else ''
            for k in range(0 if level else 1, len(parts) + 1): out += [pre + '/'.join([*parts[:k], '__init__.py'])] + ([pre + '/'.join(parts[:k]) + '.py'] if k else [])
    return out


RUNS = {'.py', '.sh', '.bash', '.ps1', '.bat', '.cmd', '.js', '.mjs', '.cjs', '.ts', '.rb', '.pl'}  # kinds of files that are run


def dynamic(node):
    if isinstance(node, ast.Import): return any(a.name.split('.')[0] in ('importlib', 'runpy') for a in node.names)
    if isinstance(node, ast.ImportFrom): return (node.module or '').split('.')[0] in ('importlib', 'runpy')
    name = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else ''
    return name in ('import_module', '__import__', 'exec', 'eval', 'runpy')


def check_files(root, command):
    """Files and folders named by the check, files named inside those files, and names that are not there yet. Returns them and what could not be followed."""
    todo, seen, dark = re.findall(r'[\w./\\-]+', command), {}, []; top = root.resolve(); inside = os.path.normcase(os.path.join(str(top), ''))
    words = {x.replace('\\', '/') for x in re.findall(r'''(?<![^\s'"=<>])[\w./\\-]+(?![^\s'";|&<>)])''', re.sub(r'''"[^"]*[\s(;][^"]*"|'[^']*[\s(;][^']*\'''', ' ', command))}  # a file that is not there yet counts only as a word of its own, not inside quoted code
    for w in {*re.findall(r'(?<!\S)-m\s+([\w.]+)', command), *(x for x in words if '.' in x and '/' not in x and not (top / x).exists())}:  # a Python module by its dotted name, also with a class or test behind it
        parts = w.strip('.').split('.'); found = [f for k in range(1, len(parts) + 1) for f in ('/'.join(parts[:k]) + '.py', *('/'.join([*parts[:k], x]) for x in ('__init__.py', '__main__.py'))) if (top / f).is_file()]
        if found: todo += found; words.discard(w)
    for w in todo:
        w = w.replace('\\', '/').rstrip('.'); p = pathlib.Path(os.path.abspath(top / w)) if w else top
        if p == top or not p.is_relative_to(top) or {'.git', '.IMPLEMENTAUDIT'} & set(p.relative_to(top).parts): continue
        if p.is_dir(): seen[p.relative_to(top).as_posix() + '/'] = p
        elif w in words and not p.exists() and re.search(r'\w\.(?=\w*[^\W\d])\w+$', w): seen[p.relative_to(top).as_posix()] = p
    named = {root, *(f if f.is_dir() else f.parent for f in seen.values())}; ways = [(w, None) for w in todo]; done, held = set(), {}

    def there(q):  # one look into each folder, not one for each name
        d, n = os.path.split(os.path.normcase(q))
        if d not in held:
            try: held[d] = {os.path.normcase(x) for x in os.listdir(d)}
            except (OSError, ValueError): held[d] = ()
        return n in held[d]

    while ways:
        w, by = ways.pop(); w = w.replace('\\', '/').rstrip('.')
        if not w: continue
        for base in (*named, *([by] if by else [])):
            if (base, w) in done: continue
            done.add((base, w))
            try:
                q = os.path.abspath(os.path.join(base, w))
                if q in done or not os.path.normcase(q).startswith(inside) or not there(q): continue  # nothing outside is looked up: //name would ask the network
                done.add(q); q = pathlib.Path(q)
                if not q.is_file(): continue
                p = q.resolve()
            except (OSError, ValueError): continue  # also a place of the computer that nobody may look into
            if q.is_relative_to(top) and linked(top, q): seen.setdefault(q.relative_to(top).as_posix(), q)  # the link is watched as well as its target
            if not p.is_relative_to(top): continue
            rel = p.relative_to(top).as_posix()
            if rel in seen or '.IMPLEMENTAUDIT' in rel: continue
            seen[rel] = p
            if by is None: named.add(p.parent)  # a file of the command itself: the check runs from the root or from beside it
            if p.stat().st_size >= 1_000_000: continue
            body = p.read_text(encoding='utf-8', errors='replace')
            if p.suffix.lower() not in RUNS and body[:2] != '#!': continue  # a text or data file is compared, the names in it are not followed
            ways += [(x, p.parent) for x in {*(x for w in re.findall(r'[\w./\\-]+', body) if '.' in w and len(w) < 1000 for x in re.findall(r'[\w./\\-]*\w\.\w+', w)), *(imports(rel, body) if p.suffix == '.py' else ())}]
            if p.suffix == '.py':
                try: parsed = ast.parse(body)
                except (SyntaxError, ValueError): dark.append(f'{rel} cannot be parsed')
                else:
                    if any(dynamic(node) for node in ast.walk(parsed)): dark.append(f'{rel} loads code by a computed name')
    return seen, dark


def path_name(v):
    if v.startswith('@') and '/' not in v and '\\' not in v: return '@' + ident(v[1:]).casefold()  # a shared thing that is no file: a port, a database, a device
    if not v.strip(): raise Refused('Name a file or folder in the project')
    p = os.path.normpath(v.replace('\\', '/')).replace('\\', '/')
    if p.startswith(('../', '/')) or p == '..' or ':' in p: raise Refused(f'{v} is outside the project')
    one_name(p)
    return './' + p if p.startswith('@') else p


def target_path(root, target):
    """A target may also be a name outside the project."""
    p = pathlib.Path(target)
    if p.is_absolute() and p.is_relative_to(root): target = p.relative_to(root).as_posix()
    try: return path_name(target)
    except Refused: return target


def same(a, b):
    if '@' in (a[:1], b[:1]): return a == b or a.startswith(b + '/') or b.startswith(a + '/')  # a shared thing that is no file; a folder may be called so too
    a, b = (os.path.normcase(os.path.normpath(x)).replace('\\', '/') for x in (a, b)); return a == b or a == '.' or b == '.' or a.startswith(b + '/') or b.startswith(a + '/')


# files of a task while a job of it still runs in the background
JOBS = "select distinct w.run,w.task,w.path,j.id job from writes w join jobs j on j.run=w.run and j.task=w.task and j.status='RUNNING' join runs r on r.id=w.run and r.status<>'CLOSED' where "


def binding(s, run):
    """One generation per binding, including those written by older engines."""
    owners, state = [], None
    for row in s.all("select kind,data from events where kind in ('run_opened','run_status','handed_over') order by seq"):
        d = json.loads(row['data'])
        if row['kind'] == 'handed_over':
            if d['run'] == run: state = d['state']
        elif d['id'] == run and 'session' in d:
            owners.append(d['session'])
            state = None
    return owners, state


def recover(run, generation, log, session):
    return f'run.py open {run} --session "{session}" --title "resume {run}" --log "{log}" --generation {generation} --force-takeover "return this run to this session"'


class Run:
    def __init__(self, s, session=None):
        self.s, self.root = s, s.root; self.bound = None; self.notes = []; self.hook_generation = None
        if session:
            self.bound = s.one('select * from sessions where session=?', session)
            if not self.bound: raise Refused(f'session {session} belongs to no run. First: run.py open')
            self.id = self.bound['run']; self.generation = len(binding(s, self.id)[0]); self._log = None; self.readers = set()
            self.tree = s.one('select tree from runs where id=?', self.id)['tree']; self.root = pathlib.Path(self.tree) if self.tree else s.root  # the files are read where the run works, the record lies in the main worktree

    @property
    def log(self):
        if self._log is None:
            self._log = hostlog.read(self.bound['log'], self.bound['session'])
            for row in self.s.all("select data from events where kind='answer_read' order by seq"):
                x = json.loads(row['data'])
                if x['run'] != self.id: continue
                self.readers.add(x['id'])
                f = self._log['finished'].get(x['original'])
                if not f or x['session'] != self.bound['session']: continue
                if x['decision'] == 'REFUSAL':
                    f['refused_answer'] = x['answer']
                    f['no'] = 'FAIL\n' + x['answer']
                elif x['answer'] == f['answer']: f['clear'] = True
            # the app only appends. Shorter than it already was: something was taken out, so nothing in it proves anything
            seen = max(self.bound['since'], self.bound['handled'], self.s.one("select coalesce(max(line),0) n from attempts where run=? and session=? and identity='HOST' and worker<>'governor'", self.id, self.bound['session'])['n'])
            if self._log['lines'] < seen: self._log['known'] = False
        return self._log

    def stale_binding(self, given):
        owners, _ = binding(self.s, self.id)
        sid = self.bound['session']
        return (self.generation != len(owners) or not self.s.one('select 1 from sessions where session=? and run=?', sid, self.id)
                or (owners.count(sid) > 1 if given is None else type(given) is not int or given != len(owners)))

    def owner(self, generation):
        if self.taken():
            command = recover(self.id, len(binding(self.s, self.id)[0]), self.bound['log'], self.bound['session'])
            raise Refused(f'session {self.taken()} took this run over. To take it back: {command}')
        if self.stale_binding(generation):
            raise Refused('Old or missing generation. Read status and repeat with --generation ' + str(len(binding(self.s, self.id)[0])))

    def live(self, cmd, generation=None):
        st = self.s.one('select status from runs where id=?', self.id)['status']
        if st == 'CLOSED': raise Refused('this run is closed')
        self.owner(generation)
        if st == 'PAUSED' and cmd != 'continue': raise Refused('this run is paused by the owner. When the owner wants to go on: run.py continue')

    def taken(self):
        x = self.s.one('select session from runs where id=?', self.id)['session']; return x if x != self.bound['session'] else ''

    def task(self, t):
        r = self.s.one('select * from tasks where run=? and id=?', self.id, t)
        if not r: raise Refused(f'there is no task {t}')
        return r

    def attempt(self, t, want):
        self.task(t); r = self.s.one('select * from attempts where run=? and task=? order by no desc limit 1', self.id, t)
        if not r or r['status'] not in want: raise Refused(f'{t}: the last attempt is {r["status"] if r else "missing"}, needed: {" or ".join(want)}')
        return r

    def used(self, name):
        """A helper serves once: one task as worker, one check, or one audit-state."""
        if name in self.readers: return True
        s = self.s; return bool(s.one('select 1 from attempts where run=? and (worker=? or checker=?)', self.id, name, name) or s.one('select 1 from compactions where run=? and helper=?', self.id, name) or s.one('select 1 from rounds where run=? and helper=?', self.id, name) or s.one("select 1 from helpers where run=? and id=? and (reason like 'checked the replacement of %' or reason like 'checked again: %' or reason like 'checked the words for %' or reason like 'checked the undo of %' or purpose='AUDIT_ANDON')", self.id, name))

    def who(self, name, order, after=0, verdict=None, names=(), grant=False):
        """HOST only if the app log shows this helper, started with this order. A helper that gives an answer must be new, ended properly and have said it itself."""
        ident(name)
        if name == 'governor':
            if verdict == 'PASS' and (odd := self.unread(order, after, names)): raise Refused(self.unclear(odd[0]))
            return 'HOST', ''
        if not self.log['known']: return 'UNVERIFIED', ''
        if self.used(name): raise Refused(f'helper {name} already served in this run, start a fresh one')
        a = self.log['agents'].get(name)
        if not a: raise Refused(f'the app log shows no helper {name} in this session')
        if not re.search(rf'\b{re.escape(order)}(?![\w-]|\.\w)', a['text'], re.I): raise Refused(f'helper {name} was not started for this: its order does not say "{order}"')
        if a['line'] <= self.bound['since']: raise Refused(f'helper {name} was started before this run was opened, start a fresh one')
        if verdict is None: return 'HOST', ''
        if a['line'] <= after: raise Refused(f'helper {name} was started too early for this, start a fresh one')
        f = self.log['finished'].get(name)
        if not f: raise Refused(f'helper {name} has not returned yet, wait for its answer')
        if f['status'] != 'completed' or not f['answer']: raise Refused(f'helper {name} ended without an answer ({f["status"] or "no status"}), start a fresh one')
        if verdict in ('FAIL', '') and f.get('no'): return 'HOST', f['no']
        if verdict and not first(f['answer']) and not f.get('no'):
            raise Refused(f'The answer of helper {name} does not begin with {verdict}. ' + self.unclear(name))
        if verdict and first(f['answer']) != verdict: raise Refused(f'the answer of helper {name} does not begin with {verdict}. It says: {f["answer"][:120]}' + ('. NONVERDICT means that it could not judge: neither yes nor no. Give a fresh helper what was missing, and record this one (helper {} --purpose SIDE)'.format(name) if first(f['answer']) == 'NONVERDICT' else ''))
        if verdict == 'PASS' and f.get('no'): raise Refused(f'helper {name} said FAIL first: {f["no"][:120]}. That stands, whatever it said later. Repair, then ask a fresh one')
        if verdict == 'PASS' and not grant and (odd := [k for k in self.unread(order, after, names) if k != name]): raise Refused(self.unclear(odd[0]))
        if verdict == 'PASS' and records.behind(f['answer']): self.notes.append(f'helper {name} said PASS, but also: "{records.behind(f["answer"])}". Read the whole answer before you build on it')
        return 'HOST', f['answer']

    def pending_plan(self):
        last = self.s.one("select verdict from rounds where run=? and kind='PLAN' order by no desc limit 1", self.id)
        if last and last['verdict'] == 'NONVERDICT':
            return 'PLAN NONVERDICT. Give a fresh reader the missing context. Use ' + records.assess(self, 'PLAN')
        return ''

    def plan_no(self):
        """The newest PLAN round, if it said FAIL. It stands until a newer round says PASS, whatever was changed in between."""
        p = self.s.one("select no,verdict from rounds where run=? and kind='PLAN' and verdict<>'NONVERDICT' order by no desc limit 1", self.id)
        return p['no'] if p and p['verdict'] == 'FAIL' else 0

    def denied(self, kinds=('plan', 'review', 'audit')):
        """Helpers that said FAIL about what stands now, and nobody recorded it as that."""
        p, q = records.pin(self), records.pin(self, 'PLAN')
        out = [f'helper {x} said FAIL about exactly this version and it is not recorded as a round' for k in kinds for x in self.said_no(k + ' round', self.bound['since'], (records.same(k.upper(), q if k == 'plan' else p),)) if not self.s.one('select 1 from rounds where run=? and helper=?', self.id, x)]
        return out if kinds == ('plan',) else out + [w for t in self.s.all("select task from attempts where run=? and status in('RETURNED','ACCEPTED','JOINED') order by task,no", self.id) for w in self.noes(t['task'])]

    def noes(self, t):
        """A FAIL about the present attempt stands, whoever asks another helper afterwards."""
        a = self.s.one("select * from attempts where run=? and task=? order by no desc limit 1", self.id, t); now_ = self.again(t)[2]
        def other(x): m = a['status'] == 'JOINED' and re.search(rf'\bcheck {re.escape(t)} version [0-9a-f]{{12}}', self.log['agents'][x]['text'], re.I); return m and m[0].casefold() != now_.casefold()  # said about contents that are no longer there
        return [f'helper {x} said FAIL about attempt {a["no"]} of {t}. That stands: ' + (f'reject {t} --by {x}, then a new attempt' if a['status'] in ('RETURNED', 'ACCEPTED') else f'reopen {t}') for x in self.said_no('check ' + t, self.after(a['line'], a['session'])) if not other(x)]

    def against(self, t):
        """All that keeps a finished piece from counting: the same for the join, for work that is confirmed again, and for the close."""
        return self.hindered(t) + self.noes(t)

    def hindered(self, t):
        """What keeps an accepted piece from its join and lies outside the piece itself. While there is any, the piece takes no place: what it waits for has to be able to start."""
        wait = self.unmet(t, 'needs') + self.unmet(t, 'effect') + self.parts(t); n = self.s.one("select id from andon where run=? and task=? and status='OPEN'", self.id, t)
        return ([f'cannot be joined before {", ".join(wait)}'] if wait else []) + ([f'Andon {n["id"]} of {t} is still open. Say first how it was settled: andon-close'] if n else []) + ([f'waits for {self.asked(t)}: wait-close first'] if self.asked(t) else [])

    def leave(self):
        """Another session or run goes on. What this session's log still says is written down now; later words in it belong to something else."""
        self.s.event('session_handled', session=self.bound['session'], handled=max(self.bound['handled'], self.log['lines']) if self.log['known'] else 1 << 40)
        return self.denied() + [f'helper {k} of session {self.bound["session"]} has no record' for k in self.view()['unrecorded']] if self.log['known'] else [f'the app log of session {self.bound["session"]} cannot be read. What its reviewers said is unverified']

    def after(self, line, session):
        """A line number means something only in the log of its own session. All that this session's log shows since it took the run comes after what others recorded."""
        return max(line, self.bound['since']) if session == self.bound['session'] else self.bound['since']

    def busy(self, order, after=0):
        """Helpers started with this order that have not returned."""
        x = self.asks(order); return [k for k, a in self.log['agents'].items() if k not in self.log['finished'] and a['line'] > max(after, self.bound['since']) and not self.used(k) and x.search(a['text'])]  # also one that is recorded already: it is still at work

    def asks(self, order): return re.compile(rf'\b{re.escape(order)}(?![\w-]|\.\w)', re.I)

    def sent(self, order, after=0):
        """Helpers started with this order that nothing in the record names yet."""
        x = self.asks(order)
        return [k for k, a in self.log['agents'].items() if a['line'] > max(after, self.bound['since']) and not self.used(k) and not self.s.one('select 1 from helpers where run=? and id=?', self.id, k) and x.search(a['text'])]

    def answered(self, order, after, names=()):
        """Helpers that were asked exactly this after that line."""
        o, *x = [w if hasattr(w, 'search') else re.compile(rf'(?<![\w.-]){re.escape(w)}(?![\w-]|\.\w)', re.I) for w in (order, *names)]
        return [k for k, a in self.log['agents'].items() if k not in self.readers and a['line'] > after and self.log['finished'].get(k) and o.search(a['text']) and all(p.search(a['text'] + '\n' + a['told']) for p in x)]

    def said_no(self, order, after, names=()):
        """Helpers whose answer to this check began with FAIL. A no stands: another helper or another question does not remove it."""
        return [k for k in self.answered(order, after, names) if self.log['finished'][k].get('no')]

    def reading_order(self, k):
        return 'resolve ' + hashlib.sha256((k + '\n' + self.log['finished'][k]['answer']).encode()).hexdigest()[:16]

    def unclear(self, k):
        answer = self.log['finished'][k]['answer']
        return (f'helper {k} gave no clear yes or no. Ask it again, or start a fresh reader. '
                f'Use helper <reader> --purpose CHECK --resolve {k} --reason "read the reply". '
                f'Its order:\n{self.reading_order(k)}\nIs this a refusal? Write REFUSAL or CLEAR alone on line 1. '
                f'On Codex repeat the whole answer below it.\n{answer}')

    def unread(self, order, after, names=()):
        """Helpers that answered this check, and nobody can tell whether it is a yes or a no: "FAILED: ..", "[FAIL]", "Verdict: FAIL". A clear reply or a fresh reading settles the hold."""
        return [k for k in self.answered(order, after, names) for f in [self.log['finished'][k]] if f['status'] == 'completed' and f['answer'].strip() and not f.get('no') and not f.get('clear') and not first(f['answer']) and not self.s.one('select 1 from attempts where run=? and worker=?', self.id, k)]

    def owed_line(self):
        """Log line of the newest owed compaction. Only a helper started after it can answer for it."""
        rows = [o['mark'] for o in self.s.all("select mark from compactions where run=? and session=? and status='OWED'", self.id, self.bound['session'])]
        return max([self.log['compactions'].get(m, int(m.rsplit('-', 1)[1]) if m.startswith('hook-compact-') else self.bound['since']) for m in rows + [m for m in self.log['compactions'] if self.log['compactions'][m] > self.bound['since']]] or [self.bound['since']])

    def steps(self, name):
        return hostlog.steps(self.log['files'].get(name) if self.log['codex'] else pathlib.Path(self.bound['log']).with_suffix('') / 'subagents' / f'agent-{name}.jsonl')

    def helper_saw(self, name):
        """What "status" really showed this helper, from its own log. None: that log is not there."""
        x = self.steps(name); return None if x is None else ''.join(t for _, t in x['got'] if '"ready"' in t and '"blocked"' in t and f'"run": "{self.id}"' in t)  # of this run: another chat of the project has its own

    def stale(self, t, no): return [w for _, w in self.moved(t, no)]

    def moved(self, t, no):
        """What an attempt rests on and what is no longer as it was: the evidence, and what happened to it."""
        seq = self.s.one('select max(seq) n from events')['n']; self.seen_ = self.seen_ if getattr(self, 'seen_', {}).get('') == seq else {'': seq}  # within one command and one state of the record a file is read once
        if (t, no) in self.seen_: return self.seen_[t, no]
        bad = self.seen_[t, no] = []
        for e in self.s.all("select * from evidence where run=? and task=? and no=? and superseded=''", self.id, t, no):
            try:
                if e['role'] == 'result': member(self.root, e['path'])
                is_ = digest(self.root, e['path'])
            except (Refused, OSError) as x: bad.append((e, f"{e['path']} is no longer good: {x}" if os.path.lexists(self.root / e['path']) else e['path'] + ' is gone')); continue
            if is_ != e['sha256']: bad.append((e, e['path'] + (' is gone' if is_ == 'ABSENT' else ' appeared' if e['sha256'] == 'ABSENT' else ' changed')))
        return bad

    def again(self, t):
        """The one rule for returned or finished work whose ground moved: what moved, whether a fresh check can settle it, the order for that check, and who still works on it."""
        at = self.s.one("select * from attempts where run=? and task=? and status in('RETURNED','JOINED') order by no desc limit 1", self.id, t); m = self.moved(t, at['no']) if at else []
        if not m: return m, False, f'check {t}', []
        see = hashlib.sha256()
        for e, w in m:
            try: see.update(f"{e['path']}\0{digest(self.root, e['path'])}\n".encode())
            except (Refused, OSError): see.update(w.encode())
        begun = [(x['task'], x['path']) for x in self.s.all("select w.task,w.path from writes w join tasks t on t.run=w.run and t.id=w.task where w.run=? and t.status='OPEN' and w.task<>?", self.id, t) if self.sent('task ' + x['task'])]  # its helper is at work, the start is not recorded yet
        hold = [f'{x} works on {p}' for x, p in dict.fromkeys([*((x, p) for x, p, _ in self.writers(t)), *begun]) if any(same(e['path'], p) for e, _ in m)]
        return m, all(e['role'] == 'check' for e, _ in m), f'check {t} version {see.hexdigest()[:12]}', hold

    def recheck(self, t, why):
        """Where a task stands that has to be checked again: the list it belongs to and the words for it."""
        m, can, order, hold = self.again(t); why = ', '.join([*([why] if why else []), *(w for _, w in m)]); back = self.s.one("select 1 from attempts where run=? and task=? and status='RETURNED'", self.id, t)
        if hold: return 'blocked', f'{t}: {why}, but {hold[0]}. Checked again after that'
        if m and not can: return 'ready', f'{t}: {why}. Its own result is another one now: ' + (f'reject it, then a new attempt (reject {t} --by governor --reason ..)' if back else 'reopen it')
        b = self.busy(order, 0)
        if b: return 'running', f'{t}: {b[-1]} checks it again'
        return 'ready', f'{t}: {why}. Have it checked again: a fresh helper whose order contains "{order}", then ' + ('accept' if back else 'confirm. Or reopen it')

    def fault(self, t):
        """The last attempt, if it failed and no audit-andon helper answered since. An attempt that only went stale has its cause already."""
        x = self.s.one("select no,status,reason from attempts a where run=? and task=? and no=(select max(no) from attempts where run=a.run and task=a.task)", self.id, t)
        if not x or x['status'] not in ('REJECTED', 'LOST') or x['reason'].startswith(('CHANGED after', 'built on an older')): return None
        looked = max([0, *(q for n in self.s.all('select id from andon where run=? and task=?', self.id, t) for q in self.s.seqs('helper_noted', run=self.id, purpose='AUDIT_ANDON', andon=n['id']))])
        return x if self.s.seqs('attempt_changed', run=self.id, task=t, no=x['no'], status=x['status'])[-1] > looked else None

    def tired(self, t):
        """Two attempts failed since somebody looked for the cause: a helper for the audit-andon of this task has answered."""
        if self.tries(t) < 2: return False
        last = max([0, *(q for n in self.s.all('select id from andon where run=? and task=?', self.id, t) for q in self.s.seqs('helper_noted', run=self.id, purpose='AUDIT_ANDON', andon=n['id']))])
        return sum(q > last for st in ('REJECTED', 'LOST') for q in self.s.seqs('attempt_changed', run=self.id, task=t, status=st)) > 1

    def stopped(self, t):
        """An open Andon stops its task, and what builds on it, until a helper has answered what the cause is. Not longer: the repair may be a task that builds on it."""
        x = self.s.one("select id,task from andon n where run=?1 and (task=?2 or task in (select needs from edges where run=?1 and task=?2 and kind='needs')) and status='OPEN' and not exists(select 1 from helpers h where h.run=n.run and h.andon=n.id and h.purpose='AUDIT_ANDON')", self.id, t)
        return f'is stopped by Andon {x["id"]}{"" if x["task"] == t else " on " + x["task"]} until its audit-andon helper has answered' if x else ''

    def twice(self, kind):
        """The same for reviews of one kind."""
        last = max([0, *self.s.seqs('helper_noted', run=self.id, purpose='AUDIT_ANDON')])
        for v, said in (('FAIL', 'failed'), ('NONVERDICT', 'ended without a verdict')):
            if sum(q > last for q in self.s.seqs('round_held', run=self.id, kind=kind, verdict=v)) > 1: return f'two {kind} rounds {said}. Another round alone does not help: open an Andon and find the cause first'
        return ''

    def andon_order(self, n):
        skill = blocks.source('audit-andon')
        return f'a fresh helper whose order contains "audit-andon for {n}", that it first reads {skill}, and what happened. When it has answered: helper <agent id> --purpose AUDIT_ANDON --andon {n} --reason ..'

    def finish(self):
        """What is still needed when every task is done: a last look at exactly this version, unless one single task was all there ever was and a fresh helper checked it."""
        own = self.s.one("select 1 from attempts where run=? and status='JOINED' and checker='governor'", self.id)
        more = self.s.one("select (select count(*) from tasks where run=?1)>1 or exists(select 1 from claims where run=?1) or exists(select 1 from effects where run=?1) or exists(select 1 from items where run=?1 and status in('DEFERRED','DECLINED')) n", self.id)['n']  # the check of the only task saw none of these
        if not own and not more and not records.review_file(self): return ''
        if not records.standing(self, 'AUDIT', records.pin(self)) and self.s.one("select 1 from rounds where run=? and kind='AUDIT' and verdict='PASS' and pin=?", self.id, records.pin(self)): return ''
        if (why := records.standing(self, 'AUDIT', records.pin(self))) and 'afresh' not in why[:60]: return why
        if self.twice('AUDIT'): return self.twice('AUDIT')
        last = self.s.one("select no,max from rounds where run=? and kind='AUDIT' order by no desc limit 1", self.id)
        if last and last['max'] and last['no'] >= last['max']: return f'the {last["max"]} AUDIT rounds that the plan gave itself are used up without a PASS. Ask the owner (item <id> --kind DECISION): another approach, or more rounds (round AUDIT --max <n> --quote "<the words of the owner>")'
        return f'the finished work needs a last independent review: {records.assess(self, "AUDIT")}'

    def late(self, t):
        """What a check reads and somebody changed after the work began. Whether the check ran before or after that cannot be seen from outside, so its checker is told."""
        at = self.s.one("select no from attempts where run=? and task=? and status='RETURNED' order by no desc limit 1", self.id, t)
        if not at: return []
        begun = datetime.datetime.fromisoformat(self.s.one('select at from events where seq=?', self.s.seqs('attempt_started', run=self.id, task=t, no=at['no'])[-1])['at'].replace('Z', '+00:00')).timestamp()
        mine = [x['path'] for x in self.s.all('select path from writes where run=? and task=?', self.id, t)]; read = [x['path'] for x in self.s.all("select path from evidence where run=? and task=? and no=? and role='check'", self.id, t, at['no'])]
        return [k for k in read if k[0] != '@' and not any(same(k, m) for m in mine) and (self.root / k).is_file() and (self.root / k).stat().st_mtime >= begun + 1]

    def order(self, t):
        c = [x['id'] for x in self.s.all('select id from criteria where run=? and task=?', self.id, t)]
        details = self.s.details('attempt_changed', run=self.id, task=t, status='RETURNED')
        info = details[-1].get('context', {}) if details else {}
        extra = ''
        if notes := records.missing_witness(self, t): extra += f'. Can these jobs be checked? {notes}'
        if info.get('changed_reads'):
            extra += f'. Declared inputs changed after start: {", ".join(info["changed_reads"])}. Run the check again and say if the result still holds'
        if info.get('not_followed'):
            extra += '. Check what these scripts load: ' + ', '.join(info['not_followed'])
        if info.get('reused'):
            extra += f'. Does this same file prove the work? {", ".join(info["reused"])}. Reason: {info["same_file"]}'
        return f'a fresh helper whose order contains "check {t}" and asks for PASS, FAIL or NONVERDICT (cannot judge) alone on the first line' + (' and a line "' + '", "'.join(f'{k}: PASS what was seen' for k in c) + '"' if c else '') + (f'. Tell it that {", ".join(late[:5])} changed after the work began, and let it run the check itself' if (late := self.late(t)) else '') + extra

    def view(self):
        """The one answer to "what now". Each line also knows what it is about (model.Line)."""
        s, i, v = self.s, self.id, dict(ready=[], running=[], waiting=[], blocked=[], open=[], done=[], optional=[], unrecorded=[], owed=[], log='known' if self.log['known'] else 'unverified')
        checking, late = [], []; busy = self.occupied(); room = s.one('select room from runs where id=?', i)['room']; back = self.undrained(); v['room'] = f'{len(busy)} of {room} places taken' + (f', {len(back)} more by work that waits for its check or join' if back else '')
        for o in s.all("select mark from compactions where run=? and session=? and status='OWED'", i, self.bound['session']): v['owed'].append(o['mark'])
        v['owed'] += [m for m in self.log['compactions'] if not s.one('select 1 from compactions where session=? and mark=?', self.bound['session'], m)]  # the app writes its mark after the start hook
        v['owed'] = [Line('compactions', m, 'OWED', f'audit-state after the compaction or takeover {m}') for m in v['owed']]
        no_plan = self.denied(('plan',)) and f"PLAN: {self.denied(('plan',))[0]}. Record it: round PLAN"
        begun = {x['goal'] for x in s.all('select distinct t.goal from tasks t join attempts a on a.run=t.run and a.task=t.id where t.run=?', i)}
        for t in s.all('select * from tasks where run=? order by id', i):
            if t['status'] in ('REPLACED', 'DONE') and self.asked(t['id']): v['waiting'].append(Line('tasks', t['id'], s.one("select kind from waits where run=? and task=? and status='OPEN' order by kind<>'QUESTION'", i, t['id'])['kind'], f"{t['id']}: {self.asked(t['id'])}"))
            if t['status'] == 'REPLACED': continue
            if t['status'] == 'DONE':
                v['done'].append(Line('tasks', t['id'], 'DONE', t['id']))
                if self.again(t['id'])[0]: k, w = self.recheck(t['id'], ''); v[k].append(Line('tasks', t['id'], 'DONE', w)); checking += self.busy(self.again(t['id'])[2])
                continue
            if t['status'] == 'OUTDATED' and (need := self.unmet(t['id'], 'needs') + self.unmet(t['id'], 'effect') + self.parts(t['id'])): late.append((1, t, 'blocked', f"{t['id']}: {t['reason']}. First {', '.join(need)}")); continue
            if t['status'] == 'OUTDATED': late.append((1, t, *self.recheck(t['id'], t['reason']))); continue
            a = s.one('select * from attempts where run=? and task=? order by no desc limit 1', i, t['id'])
            need = self.unmet(t['id'], 'needs'); last = self.unmet(t['id'], 'effect') + self.parts(t['id'])
            wait = s.one("select * from waits where run=? and task=? and status='OPEN'", i, t['id'])
            st = a['status'] if a else ''
            if st == 'RUNNING' and a['worker'] in self.log['finished']: item = ('ready', f"{t['id']}: helper {a['worker']} has ended ({self.log['finished'][a['worker']]['status'] or 'no status'}), record its return or its loss")
            elif st == 'RUNNING' and a['worker'] != 'governor' and self.log['known'] and a['worker'] not in self.log['agents']: item = ('ready', f"{t['id']}: helper {a['worker']} is not in this session, record its return or its loss")
            elif st == 'RUNNING': item = ('running' if a['worker'] != 'governor' else 'ready', f"{t['id']}: attempt {a['no']} by {a['worker']} is under way")
            elif st == 'RETURNED' and self.busy('check ' + t['id'], self.after(a['line'], a['session'])): checking += self.busy('check ' + t['id'], self.after(a['line'], a['session'])); item = ('running', f"{t['id']}: {checking[-1]} is checking attempt {a['no']}")
            elif st == 'RETURNED' and not wait and self.again(t['id'])[0]: item = self.recheck(t['id'], '')
            elif st == 'RETURNED' and not wait: item = ('ready', f"{t['id']}: check the return of attempt {a['no']}: {self.order(t['id'])}")
            elif st == 'ACCEPTED' and need + last: item = ('blocked', f"{t['id']}: is accepted, its last step waits for {', '.join(need + last)}")
            elif st == 'ACCEPTED' and wait and not (wait['probe'] and now() >= wait['probe']): item = ('waiting', f"{t['id']}: is accepted, then {wait['kind']} {wait['detail']}")
            elif st == 'ACCEPTED' and not wait and self.hindered(t['id']): item = ('blocked', f"{t['id']}: is accepted. {'; '.join(self.hindered(t['id']))}")
            elif st == 'ACCEPTED' and not wait and self.noes(t['id']): item = ('ready', f"{t['id']}: {'; '.join(self.noes(t['id']))}")
            elif st == 'ACCEPTED' and not wait: item = ('ready', f"{t['id']}: join the accepted attempt {a['no']}")
            elif wait and wait['probe'] and now() >= wait['probe']: item = ('ready', f"{t['id']}: look again at {wait['id']} ({wait['detail']}): wait-close, or wait-probe with a new time")
            elif wait: item = ('waiting', f"{t['id']}: {wait['kind']} {wait['detail']}")
            elif need: item = ('blocked', f"{t['id']}: needs {', '.join(need)}")
            elif self.parts(t['id']) and st in ('', 'REJECTED', 'LOST'): item = ('blocked', f"{t['id']}: first its parts {', '.join(self.parts(t['id']))}, then a look at the whole")
            elif self.stopped(t['id']): item = ('blocked', f"{t['id']}: {self.stopped(t['id'])}")
            elif t['budget'] and self.tries(t['id']) >= t['budget']: item = ('ready', f"{t['id']}: all {t['budget']} attempts are used. Open an Andon and replace the task")
            elif self.tired(t['id']): item = ('ready', f"{t['id']}: two attempts failed. Open an Andon for it and have the cause found before the next one")
            elif self.abroad(t['id']): item = ('waiting', f"{t['id']}: {self.abroad(t['id'])}")
            elif self.held(t['id'], busy, room): item = ('blocked', f"{t['id']}: {self.held(t['id'], busy, room)}")
            elif no_plan: item = ('blocked', f"{t['id']}: {no_plan}")
            elif pending := self.pending_plan(): item = ('blocked', f"{t['id']}: {pending}")
            elif self.plan_no(): item = ('blocked', f"{t['id']}: PLAN round {self.plan_no()} said FAIL, the plan has to change and pass first")
            else: item = ('ready', f"{t['id']}: {'try again after ' + st + ', and say the cause' if st in ('REJECTED', 'LOST') else 'start'}: {t['title']}")
            order = 0 if st == 'ACCEPTED' else 1 if st == 'RETURNED' else 2 if st == 'RUNNING' else 3 if t['goal'] in begun else 4
            late.append((order, t, *item))
        wait_ = {w['task']: w['kind'] for w in s.all("select task,kind from waits where run=? and status='OPEN' order by kind='QUESTION'", i)}
        must = {t['id'] for n, t, *_ in late if t['required'] or n < 3 or t['id'] in wait_}  # what is under way or waits for somebody has to be finished, optional or not, and so does all that it rests on. After a rejected or lost try it is optional again (c43)
        while more := {x for t in must for x in self.unmet(t, 'needs') + self.unmet(t, 'effect') + self.parts(t)} - must: must |= more
        for n, t, k, w in sorted(late, key=lambda x: x[0]): v[k if t['id'] in must else 'optional'].append(Line('tasks', t['id'], wait_.get(t['id'], 'OUTSIDE') if k == 'waiting' else 'STUCK' if k == 'ready' and 'Open an Andon' in w else self.stands(t), w))
        for n in s.all("select * from andon where run=? and status='OPEN' order by id", i):
            if not s.one("select 1 from waits where run=? and task=? and status='OPEN'", i, n['task']): 
                h = self.busy('audit-andon for ' + n['id']); checking += h; seen = self.s.one("select 1 from helpers where run=? and andon=? and purpose='AUDIT_ANDON'", i, n['id'])
                if seen and any(x.startswith(n['task'] + ': ') for x in v['running']): continue  # the repair is under way
                v['running' if h else 'ready'].append(Line('andon', n['id'], 'OPEN', f"{n['task']}: {h[-1]} looks for the cause of Andon {n['id']}" if h else f"{n['task']}: Andon {n['id']} ({n['class']}) is open, " + ('repair or replace the task, then andon-close' if seen else 'find the cause: ' + self.andon_order(n['id']))))
        for j in s.all("select * from jobs where run=? and status='RUNNING' order by id", i):
            if records.spent(s, i, j['id']):
                v['ready' if now() >= j['until'] else 'running'].append(Line('jobs', j['id'], 'RUNNING', f"job {j['id']}: no looks left. When it ends, use job-end"))
                continue
            w = records.overdue(j); v['ready' if w else 'running'].append(Line('jobs', j['id'], 'RUNNING', f"job {j['id']}: {w + ', job-look or job-end' if w else 'runs until ' + j['until']}"))
        for x in s.all("select * from items where run=? and status='OPEN' order by id", i): v['waiting' if x['kind'] == 'DECISION' else 'open'].append(Line('items', x['id'], x['kind'], f"{x['kind']} {x['id']}: {x['detail']}"))
        v['open'] += [Line('claims', x['id'], 'OPEN', f"claim {x['id']}: {x['detail']}") for x in s.all("select * from claims where run=? and status='OPEN' order by id", i)]
        for x in s.all("select * from effects where run=? and status in('INTENT','UNKNOWN') order by id", i):
            h = self.busy('check undo of ' + x['undoes']) if x['undoes'] else []; checking += h
            v['running' if h else 'ready'].append(Line('effects', x['id'], x['status'], f"{h[-1]} looks whether {x['undoes']} is undone, then effect-end {x['id']}" if h else f"effect {x['id']} is {x['status']}: look whether it happened, then effect-end"))
        for h in [h for k in ('grant', 'handoff', 'drop', 'decline', 'later', 'lift', 'decision') for h in self.busy('check ' + k)]: checking.append(h); v['running'].append(Line('helpers', h, 'RUNNING', f'{h} reads the words of the owner'))
        known = {r[0] for r in s.all('select worker from attempts where run=? union select id from helpers where run=? union select helper from compactions where run=? union select checker from attempts where run=? union select helper from rounds where run=?', i, i, i, i, i)}
        for k in ('plan', 'review', 'audit'):
            for h in self.busy(k + ' round'): checking.append(h); v['running'].append(Line('rounds', h, 'RUNNING', f'{h} holds the {k} round'))
        for k in ('audit-assess', 'audit-implement'):
            for h in self.busy(f'{k} for {i}'):
                if h not in known and h not in checking: checking.append(h); v['running'].append(Line('helpers', h, 'RUNNING', f'{h} works by {k}'))
        known.update(k for k, f in self.log['finished'].items() if f.get('clear'))
        v['unrecorded'] = [Line('helpers', k, 'UNRECORDED', k) for k, a in self.log['agents'].items() if a['line'] > self.bound['since'] and k not in known and k not in checking]
        named = ' '.join(v['running']); v['running'] += [Line('helpers', k, 'RUNNING', f'helper {k} is still running') for k, a in self.log['agents'].items() if a['line'] > self.bound['since'] and k in known and k not in self.log['finished'] and k not in named]
        v['tasks'] = {t['id']: self.stands(t) for t in s.all('select id,status from tasks where run=? order by id', i)}
        need = [t['status'] for t in s.all("select status from tasks where run=? and required=1 and status<>'REPLACED'", i)]; v['progress'] = f'{need.count("DONE")} of {len(need)} required tasks joined'
        return v

    def stands(self, t):
        """The one word for where a task stands: its own, or that of its last attempt."""
        a = self.s.one('select status from attempts where run=? and task=? order by no desc limit 1', self.id, t['id'])
        return a['status'] if a and t['status'] not in ('OUTDATED', 'REPLACED') else t['status']

    def answer(self):
        """What `status` says, and what its written copy says."""
        v = self.view(); st = self.s.one('select status from runs where id=?', self.id)['status']
        if st == 'OPEN' and v['done'] and not any(v[k] for k in ('ready', 'running', 'waiting', 'blocked', 'open', 'owed', 'unrecorded')): v['next'] = self.finish() or 'close'
        if self.taken(): v['taken_over_by'] = self.taken()
        v = dict(run=self.id, generation=self.generation, **v)
        return dict(v, works_in=self.tree + ('' if self.root.is_dir() else GONE)) if self.tree else v


    def ground(self, n, t):
        """Finished work holds the next task only while it is as it was joined. What the next task itself wrote does not count against it, and it wrote nothing before its first attempt."""
        at = self.s.one("select no from attempts where run=? and task=? and status='JOINED' order by no desc limit 1", self.id, n); mine = [x['path'] for x in self.s.all('select path from writes where run=? and task=?', self.id, t)] if self.s.one('select 1 from attempts where run=? and task=?', self.id, t) else []
        return bool(at) and any(not any(same(e['path'], m) for m in mine) for e, _ in self.moved(n, at['no']))

    def unmet(self, t, kind): return [e['needs'] for e in self.s.all("select e.needs,t.status from edges e join tasks t on t.run=e.run and t.id=e.needs where e.run=? and e.task=? and e.kind=?", self.id, t, kind) if e['status'] in ('OPEN', 'OUTDATED') or e['status'] == 'DONE' and self.ground(e['needs'], t)]

    def parts(self, t): return [x['id'] for x in self.s.all("select id,status from tasks where run=? and parent=? and required=1 and status<>'REPLACED'", self.id, t) if x['status'] != 'DONE' or self.ground(x['id'], t)]

    def asked(self, t): return ', '.join(f"{x['kind']} {x['id']} ({x['detail']})" for x in self.s.all("select * from waits where run=? and task=? and status='OPEN'", self.id, t))

    def tries(self, t): return self.s.one('select count(*) n from attempts where run=? and task=?', self.id, t)['n']

    def occupied(self, but=None):
        """Helpers that hold a place. Unknown is never free: without a readable log every recorded one counts."""
        if not self.log['known']: return [x['worker'] for x in self.s.all("select worker from attempts where run=? and status='RUNNING' and worker<>'governor'", self.id) if x['worker'] != but]
        return [k for k, a in self.log['agents'].items() if a['line'] > self.bound['since'] and k not in self.log['finished'] and k != but]

    def inputs(self, run, task):
        if not hasattr(self, '_inputs'):
            self._inputs = {(d['run'], d['id']): d.get('context', {}).get('reads', [])
                            for d in self.s.details('task_added')}
        return self._inputs.get((run, task), [])

    def paths(self, t):
        writes = [x['path'] for x in self.s.all('select path from writes where run=? and task=?', self.id, t)]
        target = target_path(self.root, self.task(t)['target'])
        return writes, [*self.inputs(self.id, t), target]

    def pending_effect(self, t):
        writes, reads = self.paths(t)
        for x in self.s.all("select run,id,target from effects where status in('INTENT','UNKNOWN') order by run,id"):
            target = target_path(self.root, x['target'])
            if (x['run'] == self.id and x['target'] == t) or any(same(m, target) for m in writes + reads):
                return f'waits for effect {x["id"]} in {x["run"]}. Check what happened, then effect-end {x["id"]} with --after and --witness. Use --status FAILED if it failed, or --status DONE with --exit <number, timeout or none> if it happened'
        return ''

    def reading(self, t, mine):
        if not mine: return ''
        active = self.s.all("""select a.run,a.task,t.target,a.status,a.worker,s.log,s.session from attempts a
            join tasks t on t.run=a.run and t.id=a.task join runs r on r.id=a.run join sessions s on s.session=r.session
            where r.status<>'CLOSED' and a.status in ('RUNNING','RETURNED','ACCEPTED','LOST')
            union all select j.run,j.task,t.target,'JOB','','','' from jobs j join tasks t on t.run=j.run and t.id=j.task where j.status='RUNNING'""")
        for x in active:
            local = x['run'] == self.id
            if x['status'] == 'LOST':
                log = self.log if local else hostlog.read(x['log'], x['session'])
                if x['worker'] not in log['agents'] or x['worker'] in log['finished']: continue
            elif local and (x['task'] == t or x['status'] in ('RETURNED', 'ACCEPTED') and self.rests_on(x['task'], t)): continue
            for path in [*self.inputs(x['run'], x['task']), target_path(self.root, x['target'])]:
                if any(same(m, path) for m in mine):
                    return f'waits for {x["task"]} in {x["run"]}, which reads {path}. Finish that work first'
        return ''

    def held(self, t, busy, room):
        """Why a ready task has to wait for something that is under way. Empty: it may start."""
        mine, reads = self.paths(t)
        if why := self.pending_effect(t): return why
        if way := [m for m in mine + self.inputs(self.id, t) if m[0] != '@' and linked(self.root, self.root / m)]: return f'goes through a link now: {way[0]}. Two tasks could write one file under two names. Take the link away, or replace the task by one that names the real place'
        for task, path, who in self.writers(t):
            if any(same(m, path) for m in mine): return f'waits for {task}{who}, which also writes {path}'
            if any(same(m, path) for m in reads): return f'waits for {task}{who}, which writes {path}. Finish it first'
        if why := self.reading(t, mine): return why
        if len(busy) >= room: return f'waits for a free place, {len(busy)} of {room} are taken'
        back = self.undrained()
        return f'waits for a free place, {len(busy)} of {room} are taken and {", ".join(back)} must be checked or joined first' if back and len(busy) + len(back) >= room else ''

    def undrained(self):
        """Returned work that nobody checks yet, and accepted work that can be joined now. Its place is free only when it is through: more work in front of a full check only makes the pile grow."""
        out = []
        for a in self.s.all("select * from attempts a where run=? and status in('RETURNED','ACCEPTED') and no=(select max(no) from attempts where run=a.run and task=a.task) order by task,no", self.id):
            if a['status'] == 'RETURNED' and not self.busy('check ' + a['task'], self.after(a['line'], a['session'])) and not self.asked(a['task']) or a['status'] == 'ACCEPTED' and not self.hindered(a['task']): out.append(a['task'])
        return out

    def writers(self, t):
        """Files in the hands of others: work under way or not joined yet, and a helper given up as lost that still runs."""
        out = []
        for x in self.s.all("select w.task,w.path,a.status,a.worker from writes w join attempts a on a.run=w.run and a.task=w.task where w.run=? and a.status in('RUNNING','RETURNED','ACCEPTED','LOST')", self.id):
            alive = x['status'] == 'LOST' and x['worker'] in self.log['agents'] and x['worker'] not in self.log['finished']
            if x['status'] == 'LOST' and not alive or x['task'] == t and not alive: continue
            if x['status'] in ('RETURNED', 'ACCEPTED') and self.rests_on(x['task'], t): continue  # its own last step waits for t
            out.append((x['task'], x['path'], f" (helper {x['worker']} still runs: stop it in the app. If it died with the app and no end of it is shown, go on in a new session)" if alive else ''))
        for x in self.s.all(JOBS + 'w.run=?', self.id):  # also its own from an earlier attempt, and one of a task that rests on it: the job reads or writes until it ends
            out.append((x['task'], x['path'], f" (its job {x['job']} still runs: job-end when it is over)"))
        return out

    def foreign(self):
        """What other unfinished runs of this project have in hand: run, task, path."""
        out, logs = [], {}
        for x in self.s.all("select w.run,w.task,w.path,a.status,a.worker,s.log,s.session from writes w join attempts a on a.run=w.run and a.task=w.task join runs r on r.id=w.run join sessions s on s.session=r.session where w.run<>? and r.status<>'CLOSED' and a.status in('RUNNING','RETURNED','ACCEPTED','LOST')", self.id):
            if x['status'] == 'LOST':  # given up there, and it may still be writing: the log of that run knows, as in writers()
                key = (x['log'], x['session'])
                if key not in logs: logs[key] = hostlog.read(*key)
                if x['worker'] not in logs[key]['agents'] or x['worker'] in logs[key]['finished']: continue
            out.append(x)
        return out + self.s.all(JOBS + 'w.run<>?', self.id)

    def abroad(self, t):
        """The same file in the hands of another unfinished run of this project. Only that run can let it go."""
        writes, reads = self.paths(t)
        mine = writes + reads
        for x in self.foreign():
            if any(same(m, x['path']) for m in mine): return f'waits for {x["task"]} of the other open run {x["run"]}, which also writes {x["path"]}. It is let go there, by a join or a loss'
        return ''

    def rests_on(self, a, b):
        return bool(self.s.one("with recursive e(a,b) as (select task,needs from edges where run=?1 and kind in('needs','effect') union select parent,id from tasks where run=?1 and parent is not null), w(b) as (select b from e where a=?2 union select e.b from w join e on e.a=w.b) select 1 from w where b=?3", self.id, a, b))

    def older(self, t, no):
        """What t rests on and what was joined again, or replaced after a join, since this attempt began. A first join is no change: a last step may wait for it."""
        s = self.s; begun = s.seqs('attempt_started', run=self.id, task=t, no=no)[-1]; back = (s.seqs('attempt_changed', run=self.id, task=t, no=no, status='RETURNED') or [begun])[0]
        def joins(x, seen=()):
            return s.seqs('attempt_changed', run=self.id, task=x, status='JOINED') + [q for e in s.all("select needs from edges where run=? and task=? and kind='replaces'", self.id, x) if e['needs'] not in seen for q in joins(e['needs'], (*seen, x))]
        on = s.all("select needs id,kind from edges where run=? and task=? and kind in('needs','effect') union select id,'part' from tasks where run=? and parent=?", self.id, t, self.id, t)
        near = {e['id'] for e in on}; far, todo = set(), list(near)  # what stands further back counts as well: a piece in between may have been confirmed, this one has not
        while todo:
            x = todo.pop()
            for e in s.all("select needs id from edges where run=? and task=? and kind in('needs','effect') union select id from tasks where run=? and parent=?", self.id, x, self.id, x):
                if e['id'] not in near | far: far.add(e['id']); todo.append(e['id'])
        return sorted({e['id'] for e in on if (j := sorted(joins(e['id']))) and j[-1] > begun and (e['kind'] == 'needs' or j[0] < back and len(j) > 1)} | {x for x in far if (j := sorted(joins(x))) and j[-1] > begun and len(j) > 1})

    def circle(self):
        x = self.s.one("with recursive e(a,b) as (select task,needs from edges where run=?1 and kind in('needs','effect') union select parent,id from tasks where run=?1 and parent is not null and status<>'REPLACED'), w(a,b) as (select a,b from e union select w.a,e.b from w join e on e.a=w.b) select a from w where a=b", self.id)
        if x: raise Refused(f'{x["a"]} would then need itself')

    def outdate(self, t):
        """Everything finished that was built on t has to be looked at again. The rest stays valid."""
        rows = self.s.all("with recursive e(a,b) as (select task,needs from edges where run=?1 and kind in('needs','effect') union select parent,id from tasks where run=?1 and parent is not null), w(a) as (select a from e where b=?2 union select e.a from w join e on e.b=w.a) select x.id from w join tasks x on x.run=?1 and x.id=w.a where x.status='DONE'", self.id, t)
        for x in rows: self.s.event('task_status', run=self.id, id=x['id'], status='OUTDATED', reason=f'{t}, on which it was built, changed', mark=self.log['lines'], mark_in=self.bound['session'])
        return [x['id'] for x in rows]

    def model(self, name):
        """Model that the app wrote into the log of this helper."""
        return ', '.join((self.steps(name) or {}).get('models', [])) or 'unknown'

    def handed(self):
        """Handed over in the words of the owner, and nothing was done in this run since."""
        h = self.s.one('select quote,state from handoffs where run=? order by no desc limit 1', self.id)
        return bool(h and h['quote']) and next(e['kind'] for e in self.s.all('select kind,data from events order by seq desc') if self.id in (json.loads(e['data']).get('run'), json.loads(e['data']).get('id'))) == 'handed_over'

    def pause(self):
        """A pause of the owner that was not handled yet, also if another message followed it."""
        seen = max(self.bound['handled'], (store.note('pause-seen', self.bound['session']) or {}).get('line', 0))  # second one: noticed while the database was broken
        return any(n > seen for n in self.log['pauses'])

    def set_pause(self):
        self.s.event('session_handled', session=self.bound['session'], handled=self.log['lines']); self.s.event('run_status', id=self.id, status='PAUSED')

    def owe(self, found_by):
        """Every compaction mark in the log since the session was bound is owed once."""
        new = [m for m in self.log['compactions'] if not self.s.one('select 1 from compactions where session=? and mark=?', self.bound['session'], m)]
        for m in new: self.s.event('compaction_owed', run=self.id, session=self.bound['session'], mark=m, found_by=found_by, status='OWED', helper='', summary='', bytes_read=0, bytes_returned=0)
        return new


def its_log(a):
    """The log of the session that wants to open a run. Looked at before anything is made."""
    path = a.log or (store.note('sessions', a.session) or {}).get('log') or hostlog.codex_log(a.session)
    if not path: raise Refused(f'session {a.session} is not known to the app. Leave --session out, in Claude Code the command knows it by itself. Elsewhere name the log of the session with --log')
    if pathlib.Path(path).stem != a.session and hostlog.meta(path).get('id') != a.session: raise Refused(f'{path} is not the log of session {a.session}')
    log = hostlog.read(path, a.session); a.codex = log['codex']
    return path, log


GONE = ': this folder is gone. Is its work in the folder you are in now? Then: run.py here --reason ..'


def do(a):
    if 'IMPLEMENTAUDIT_BASE' in os.environ:
        raise Refused('Runs live in <project>/.IMPLEMENTAUDIT/run.db. Unset IMPLEMENTAUDIT_BASE and retry in the project folder')
    here, home = store.trees(a.cwd or os.getcwd())
    store.BASE = a.cwd or ''; n = store.note('linked', a.session) if a.session and a.cmd != 'open' else None
    if n and os.path.isdir(n['root']) and not store.there(home / '.IMPLEMENTAUDIT' / 'run.db'): a.cwd = store.BASE = n['root']  # the agent may have changed its folder
    if a.cmd == 'restore':
        out = store.restore(a.cwd); s = store.Store(a.cwd)
        try:
            with s.write(): return dict(out, unknown=records.unknown(s))
        finally: s.close()
    if a.cmd == 'open':
        try: path, log = its_log(a)
        except Refused:
            try: store.Store(a.cwd).close()  # a damaged database is said first
            except FileNotFoundError: pass
            raise
    if a.cmd == 'open':  # what can be refused without a record is refused before one is made
        ident(a.run)
        if (a.force_takeover or a.generation) and not store.there(home / '.IMPLEMENTAUDIT' / 'run.db'):
            raise Refused('No run here. Go to the project folder or open a new run without takeover options')
        if a.state and not store.there(home / '.IMPLEMENTAUDIT' / 'run.db') and not store.there(home / '.IMPLEMENTAUDIT' / 'copy' / 'run.db'): raise Refused(f'no handover with this state belongs to {a.run}, and there is no such run here. Runs in this project: none')
    s = store.Store(a.cwd, create=a.cmd == 'open')
    try:
        chain = s.verify(moving=a.cmd == "here")  # every command: an emptied or edited table must never read as nothing open
        if a.cmd == 'here' and s.project_root() not in (None, s.root):
            return relocate(s, a)
        if a.cmd == 'verify': return dict(chain=chain, events=s.one('select count(*) n from events')['n'])
        if a.cmd == 'open':
            if a.codex and not all(re.fullmatch('[A-Za-z0-9]{1,20}', x) for x in (a.run, *(t['id'] for t in s.all("select id from tasks where run=? and status<>'REPLACED' union select id from andon where run=? and status='OPEN' union select id from grants where run=? union select id from effects where run=? and status<>'REVERTED' union select id from items where run=? and status='OPEN' and id not like 'takeover-%'", a.run, a.run, a.run, a.run, a.run)))): raise Refused(f'{a.run} and what is open in it: on Codex an id has letters and digits only, 20 at most, because the name of a helper carries it')
            with s.write():
                if s.one('select 1 from sessions where session=?', a.session) and s.one("select 1 from sessions x join runs r on r.id=x.run where x.session=? and r.session=x.session and r.status='OPEN'", a.session): raise Refused('this session already has an open run. Work in it, or close it')
                ident(a.run)
                old = s.one('select status from runs where id=?', a.run)
                if old and old['status'] == 'CLOSED': raise Refused('this run is closed, choose another id')
                owners, state = binding(s, a.run)
                generation = len(owners) + 1
                if not old and a.generation is not None: raise Refused('No such run. Open a new one without --generation')
                if a.generation is not None and a.generation != len(owners):
                    raise Refused('Old generation. Check the current owner before trying again: ' + recover(a.run, len(owners), path, a.session))
                if a.force_takeover and (a.state or not old): raise Refused('Use --force-takeover only for an existing run without --state')
                if old and old['status'] == 'OPEN' and not (a.state or a.force_takeover):
                    raise Refused('Use a fresh --state or ' + recover(a.run, len(owners), path, a.session))
                if not old: s.event('run_opened', id=a.run, title=a.title, status='OPEN', room=a.room or 4, session=a.session, context=records.identity(here), tree='' if here == home else str(here))
                if not old and any(p.exists() for p in (export.folder(s, a.run),)): raise Refused(f'there are already records under the name {a.run}, choose another id')
                if a.state and state != a.state: raise Refused(f'no handover with this state belongs to {a.run}' + ('. Get a fresh state or use ' + recover(a.run, len(owners), path, a.session) if old else ', and there is no such run here. Runs in this project: ' + (', '.join(x['id'] for x in s.all("select id from runs where status<>'CLOSED' and id<>? order by rowid", a.run)) or 'none')))
                records.promise(s, a.run, a.plan_file or [])
                known = s.one('select x.*,r.status,r.session owner from sessions x join runs r on r.id=x.run where x.session=?', a.session)
                if known and known['host'] != ('codex' if log['codex'] else 'claude-code'): raise Refused(f'session {a.session} is known here as one of {known["host"]}, this log is of another app')
                # what the owner said for an earlier run of this session gives no permission in this one
                left = {}
                if known and known['run'] != a.run and known['status'] == 'PAUSED' and known['owner'] == a.session: left[known['run']] = Run(s, a.session).leave()
                was = s.one('select x.session from runs r join sessions x on x.session=r.session and x.run=r.id where r.id=? and r.session<>?', a.run, a.session)
                if was: left[a.run] = Run(s, was['session']).leave()
                floor = 0 if not known else known['floor'] if known['run'] == a.run else min(s.one('select handled from sessions where session=?', a.session)['handled'], log['lines'])
                s.event('session_moved' if known else 'session_bound', session=text(a.session, 'session'), host='codex' if log['codex'] else 'claude-code', run=a.run, log=str(path), since=log['lines'], handled=log['lines'], floor=floor)
                found = lambda run, how, d: s.event('item_added', run=run, id=f"takeover-{s.one('select count(*) n from events')['n']}", kind='FINDING', detail=how + '; '.join(d), source='comparison at takeover', status='OPEN', outcome='', task='', owner='', tracker='')
                diff = (records.differences(s, a.run) if old else []) + left.pop(a.run, [])
                for k, d in left.items():
                    if d: found(k, 'left open when the session went on with another run: ', d)
                if old:
                    s.event('run_status', id=a.run, session=a.session, context=dict(generation=generation, reason=a.force_takeover, state=a.state), **(dict(room=a.room) if a.room else {})); x = Run(s, a.session)
                    diff += [f'{t["task"]}: {f}' for t in s.all("select task,no from attempts where run=? and status='JOINED'", a.run) for f in x.stale(t['task'], t['no'])]
                    if diff: found(a.run, 'not as it was handed over: ', diff)
                for m in log['compactions']:
                    if not s.one('select 1 from compactions where session=? and mark=?', a.session, m):  # before this run: nothing owed
                        s.event('compaction_owed', run=a.run, session=a.session, mark=m, found_by='SessionStart', status='JOINED', helper='', summary='before this run was opened', bytes_read=0, bytes_returned=0)
                if old: s.event('compaction_owed', run=a.run, session=a.session, mark=f"handover-{generation}-{a.session}-{log['lines']}", found_by='open', status='OWED', helper='', summary='', bytes_read=0, bytes_returned=0)
                export.write(s, a.run, Run(s, a.session))
            store.note('linked', a.session, dict(root=str(s.root))); show = {}
            if old: show = dict(show_in_chat_now=blocks.opened(a.run, 'audit-state', 'audit-state', 'compare the record with what is there')); blocks.keep(Run(s, a.session), show['show_in_chat_now'])
            far = s.backup()
            if not store.note('sessions', a.session): far = '. '.join(filter(None, ('UNPROTECTED: the hooks of this plugin did not start in this session, so nothing holds you at the end of a turn and nobody reports a compaction. Tell the user. ' + ('Codex starts them only after the user has allowed them under /hooks, once and again after each update' if log['codex'] else 'A session that began before the plugin was installed has none: start a new one, or look under /hooks') + '. Until then ask status yourself before you stop', far)))
            others = [x['id'] for x in s.all("select id from runs where id<>? and status<>'CLOSED'", a.run)]
            return dict(run=a.run, generation=generation, other_open_runs=others, **(dict(differences=diff) if diff else {}), log='known' if log['known'] else 'unverified', **(dict(warning=far) if far else {}), **show, next='a taken over run needs its audit-state first, see status' if old else 'add tasks', **({'older_runs': o} if not old and (o := store.older(a.cwd or os.getcwd())) else {}))
        r = Run(s, a.session); a.codex = r.bound['host'] == 'codex'
        if a.codex and a.cmd in ('task', 'andon', 'grant', 'effect', 'item') and not re.fullmatch('[A-Za-z0-9]{1,20}', a.id): raise Refused(f'{a.id}: on Codex an id has letters and digits only, 20 at most, because the name of a helper carries it')
        if a.cmd == 'status': v = r.answer(); del v['tasks']; n = len(v['done']) - 20; v['done'] = [*([f'{n} earlier ones, see state.json'] if n > 0 else []), *v['done'][-20:]]; b = store.board(s.root); return dict(v, board=b) if b else v  # what is read at every step stays small, however long the history
        tree = '' if here == home else str(here)
        if a.cmd == 'here': a.tree = tree if home == s.root else None
        elif not r.root.is_dir() and a.cmd not in ('export', 'plan', 'handoff', 'pause', 'continue', 'lost'): raise Refused(r.tree + GONE)
        elif a.cmd in ('return', 'effect-end') and home == s.root and here != r.root: raise Refused(f'{r.id} works in {r.root}, you are in {here}. A file of the same name there is another file. Go there, or bring the run here: run.py here --reason ..')
        if a.cmd == 'export':
            with s.write():
                r.owner(a.generation)  # The owner can still rebuild copies after close.
                return export.write(s, r.id, r)
        if a.cmd == 'plan':
            paths = records.plan_paths(s, r.id) | set(a.plan_file or [])
            if not paths - records.promised(s, r.id): return dict(done='plan', **records.c_plan(r, a))
        if a.cmd == 'return': a.found = check_files(r.root, a.check)  # may read many files, so not while others wait for the lock
        with s.write():
            r.live(a.cmd, a.generation)
            drift = export.drift(s, r.id)
            if a.cmd == 'plan': records.promise(s, r.id, records.plan_paths(s, r.id) | set(a.plan_file or []))
            out = CMD[a.cmd](r, a) or {}
            seen = blocks.show(r, a.cmd, a, out)
            if seen: out['show_in_chat_now'] = seen; blocks.keep(r, seen)
            try: export.write(s, r.id, r)  # under the same lock: of two commands the later one also writes last
            except (Refused, OSError) as e: out['export'] = f'NOT WRITTEN: {e}. The change itself is recorded, do not repeat it'
        far = s.backup() if a.cmd == 'close' else ''
        if r.notes: out['read'] = r.notes
        if drift or far: out['warning'] = '. '.join(filter(None, (drift and f'{drift} did not match the database. Editing the export changes nothing, it was written again', far)))
        return dict(done=a.cmd, **out)
    finally: s.close()


def c_task(r, a):
    ident(a.id)
    if a.id == 'governor': raise Refused('this name is taken')
    for f in ('target', 'checker', 'consumer', 'capacity', 'goal'):
        if not getattr(a, f): raise Refused(f'{a.id} is not admitted: --{f} is missing')
    if bool(a.writes) == bool(a.reads_only): raise Refused(f'{a.id}: name every file or folder it writes (--writes), or say --reads-only')
    if a.parent and r.task(a.parent)['status'] != 'OPEN': raise Refused(f'{a.parent} is {r.task(a.parent)["status"]}, it takes no new parts')
    reads = sorted({path_name(p) for p in a.reads or []})
    if any(p.startswith('@') for p in reads): raise Refused('Use --reads for files and folders. Reserve shared resources with --writes @name')
    r.s.event('task_added', context=dict(reads=reads), run=r.id, id=a.id, parent=a.parent, goal=a.goal, minutes=max(a.minutes, 0), budget=a.budget, mark=0, mark_in='', title=a.title, required=0 if a.optional else 1, target=a.target, checker=a.checker,
              consumer=a.consumer, capacity=a.capacity, status='OPEN', reason=a.optional or '')
    for p in {path_name(x) for x in a.writes or []} | set(reads):
        if p[0] != '@' and linked(r.root, r.root / p): raise Refused(f'{p} goes through a link. Name the real place, so that two tasks on one file are seen')
    for p in sorted({path_name(x) for x in a.writes or []}): r.s.event('write_named', run=r.id, task=a.id, path=p)
    for c in a.criterion or []:
        k, _, d = c.partition('='); r.s.event('criterion_added', run=r.id, task=a.id, id=ident(k.strip()), detail=text(d, 'criterion'))
    for kind, L in (('needs', a.needs), ('effect', a.effect_needs)):
        for n in L or []:
            if r.task(n)['status'] == 'REPLACED': raise Refused(f'{n} was replaced, name its successors')
            r.s.event('edge_added', run=r.id, task=a.id, needs=n, kind=kind)
    r.circle()


def c_start(r, a):
    records.require_plan(r)
    t = r.task(a.id)
    if t['status'] != 'OPEN': raise Refused(f'{a.id} is {t["status"]}')
    if r.denied(('plan',)): raise Refused('; '.join(r.denied(('plan',))) + '. Record it: round PLAN')
    if pending := r.pending_plan(): raise Refused(pending)
    if r.plan_no(): raise Refused(f'PLAN round {r.plan_no()} said FAIL. Nothing new starts until the plan is changed and a new round says PASS: a helper whose order contains "{records.round_order(r, "PLAN")[1]}"')
    w = r.asked(a.id)
    if w: raise Refused(f'{a.id} waits for {w}: wait-close first')
    last = r.s.one('select * from attempts where run=? and task=? order by no desc limit 1', r.id, a.id)
    if last and last['status'] not in ('REJECTED', 'LOST'): raise Refused(f'{a.id}: attempt {last["no"]} is {last["status"]}')
    open_ = r.unmet(a.id, 'needs')  # REPLACED: its successors were added as needs
    if open_: raise Refused(f'{a.id} needs {", ".join(open_)} first')
    limit, authority = records.budget(r, t['budget'], a.budget, a.quote, last, '--budget')
    if limit and r.tries(a.id) >= limit:
        raise Refused(f'{a.id}: all {limit} attempts are used. Open an Andon and replace the task or ask the owner for a higher --budget with --quote')
    if limit != t['budget']: r.s.event('task_status', run=r.id, id=a.id, budget=limit, context=authority)
    if r.stopped(a.id): raise Refused(f'{a.id} {r.stopped(a.id)}')
    if r.tired(a.id): raise Refused(f'{a.id}: two attempts failed and nobody looked for the cause since. First: andon <id> --task {a.id}, and an answer of its audit-andon helper')
    bad = r.fault(a.id); andon = f'open an Andon: andon <id> --task {a.id}, its audit-andon helper looks for the cause'
    if bad and not (a.cls and a.because): raise Refused(f'attempt {bad["no"]} of {a.id} failed: {bad["reason"]}. If the cause is clear, say it: start with --class <kind of fault> --because "<the cause, and what is different now>". If it is not clear, {andon}')
    if bad:
        text(a.cls, 'class'); text(a.because, 'because'); seen = [x['id'] for x in r.s.all('select id,class c from andon where run=?', r.id) if sort(x['c']) == sort(a.cls)] + [x['source'] for x in r.s.all("select source,detail from items where run=? and id like 'cause-%'", r.id) if x['detail'].startswith(sort(a.cls) + ': ')]
        if seen: raise Refused(f'"{a.cls}" happened before in this run ({", ".join(seen[:3])}). The same fault again has a deeper cause: {andon}')
    why = r.abroad(a.id) or r.held(a.id, r.occupied(a.worker), r.s.one('select room from runs where id=?', r.id)['room'])
    if why: raise Refused(f'{a.id} {why}')
    who = r.who(a.worker, 'task ' + a.id)[0]
    rest = [x['id'] for x in r.s.all("select t.id from tasks t join attempts x on x.run=t.run and x.task=t.id where t.run=? and t.goal<>? and x.status in('RETURNED','ACCEPTED')", r.id, t['goal'])]
    inputs = {k: digest(r.root, k) for k in r.inputs(r.id, a.id)}
    r.s.event('attempt_started', context=dict(inputs=inputs), run=r.id, task=a.id, no=last['no'] + 1 if last else 1, worker=a.worker, identity=who, status='RUNNING', result='', check_text='', line=r.log['lines'], session=r.bound['session'], answer='', checker='', checker_identity='', reason='', model='unknown', asked_model=a.model or r.log['agents'].get(a.worker, {}).get('model') or '', despite='', exit_code='')
    if bad: r.s.event('item_added', run=r.id, id=f'cause-{a.id}-{bad["no"]}', kind='RESIDUAL', detail=f'{sort(a.cls)}: {a.because}', source=f'attempt {a.id}-{bad["no"]}', status='DONE', outcome='recorded', task='', owner='', tracker='')
    return dict(identity=who, **(dict(warning=f'finish first: {", ".join(rest)} of another goal is not joined yet') if rest else {}))


def c_return(r, a):
    at = r.attempt(a.id, ('RUNNING',)); files = {}
    if at['worker'] != 'governor' and r.log['known']:
        f = r.log['finished'].get(at['worker'])
        if not f: raise Refused(f'helper {at["worker"]} has not returned yet')
        if f['status'] in ('failed', 'killed'): raise Refused(f'helper {at["worker"]} ended as {f["status"]}: record it as lost')
        if a.exit == '0' and records.no(f['answer']): raise Refused(f'helper {at["worker"]} says itself that it did not work: "{f["answer"][:120]}". Return it with the real --exit, or record it as lost')
    for f in a.file or []:
        p = member(r.root, f)
        k = p.relative_to(r.root.resolve()).as_posix()
        if k in files: raise Refused(f'{k} appears twice. Name it once with --file')
        files[k] = (p, 'result')
    if not files: raise Refused('a return needs at least one --file that exists')
    mine = [x['path'] for x in r.s.all('select path from writes where run=? and task=?', r.id, a.id)]
    for k in files:
        for task, path, who in [*r.writers(a.id), *((x['task'], x['path'], f' of the other open run {x["run"]}') for x in r.foreign())]:
            if same(k, path) and not any(same(k, m) for m in mine): raise Refused(f'{k} is in the hands of {task}{who}, {a.id} never said that it writes there')
    found, dark = a.found
    for x in a.expect or []:
        f, _, want = x.partition('='); p = files.get(member(r.root, f.strip()).relative_to(r.root.resolve()).as_posix())
        if not p or not want.strip() or not re.search(rb'(?<!\w)' + re.escape(want.strip().encode()) + rb'(?!\w)' if re.match(r'\w', want.strip()) and re.search(r'\w\Z', want.strip()) else re.escape(want.strip().encode()), p[0].read_bytes()): raise Refused(f'{f}: "{want.strip()}" does not stand in this result file')
    inputs = r.s.details('attempt_started', run=r.id, task=a.id, no=at['no'])[-1].get('context', {}).get('inputs', {})
    for k in inputs:
        if linked(r.root, r.root / k): raise Refused(f'{k} now crosses a link. Restore the real path or record the attempt as lost')
        files.setdefault(k, (r.root / k, 'check'))
    for k, p in found.items(): files.setdefault(k, (p, 'check'))
    reused, changed = [], []
    for k, (p, role) in files.items():
        h = sha(p) if role == 'result' else digest(r.root, k)
        if k in inputs and inputs[k] != h: changed.append(k)
        if role == 'result':
            prior = r.s.one("""select e.task,e.no from evidence e join attempts a using(run,task,no)
                where e.run=? and e.path=? and e.sha256=? and e.role='result'
                and (e.task<>? or a.status='REJECTED') order by e.task,e.no limit 1""", r.id, k, h, a.id)
            if prior: reused.append(f'{k} from {prior["task"]} attempt {prior["no"]}')
        r.s.event('evidence_added', run=r.id, task=a.id, no=at['no'], path=k, sha256=h, role=role, superseded='')
    if reused and not a.same_file:
        raise Refused('Same result: ' + ', '.join(reused) + '. Return new evidence or explain with --same-file "reason for reuse"')
    context = dict(reused=reused, same_file=a.same_file) if reused else {}
    if changed: context['changed_reads'] = changed
    if dark: context['not_followed'] = dark
    r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='RETURNED', context=context, line=r.log['lines'], session=r.bound['session'], result=a.result, check_text=a.check, exit_code=a.exit, model='governor' if at['worker'] == 'governor' else r.model(at['worker']))
    note = ['no exit code was recorded: the checker has to run the check itself'] if a.exit == 'none' else []
    if whole_ := [k for k, (p, role) in files.items() if role == 'check' and p.is_dir()]: note.append(f'the check reads all of {", ".join(whole_[:3])}: any new file there makes this task be checked again. For one small task name the files it is about, and keep the whole folder for the task that puts the parts together')
    return dict(watched=sorted(files), **(dict(changed_reads=changed) if changed else {}), next=r.order(a.id), **(dict(note='. '.join(note)) if note else {}), **(dict(not_followed=dark) if dark else {}))


def judge(r, a, at, said):
    """Every named criterion needs its own PASS with evidence, in the checker's own words."""
    own = {}
    for c in a.criterion or []:
        k, _, d = c.partition('=')
        if k.strip() in own: raise Refused(f'criterion {k.strip()} is given twice')
        own[k.strip()] = d.strip()
    for c in r.s.all('select * from criteria where run=? and task=?', r.id, a.id):
        lines = list(re.finditer(rf'(?im)^\W*{re.escape(c["id"])}\W+(PASS|FAIL)\b[ \t:,.–-]*(.*)$', said)); m = next((x for x in lines if x[1].upper() == 'FAIL'), lines[0] if lines else None) if said else re.fullmatch(r'(PASS|FAIL)\b[ :,.-]*(.*)', own.get(c['id'], ''), re.I | re.S)
        if not m: raise Refused(f'{a.id}: nothing about criterion {c["id"]} ({c["detail"]}). ' + (f'The checker has to write a line "{c["id"]}: PASS" with what it saw' if said else f'Give --criterion "{c["id"]}=PASS what you saw"'))
        if m[1].upper() == 'FAIL': raise Refused(f'{a.id}: criterion {c["id"]} is FAIL ({m[2].strip()[:100]}). Reject the attempt')
        r.s.event('verdict_given', run=r.id, task=a.id, no=at['no'], criterion=c['id'], verdict='PASS', evidence=text(m[2], f'evidence for {c["id"]}'))


def c_accept(r, a):
    at = r.attempt(a.id, ('RETURNED',))
    if a.by == at['worker']: raise Refused('nobody accepts their own work')
    if at['exit_code'] not in ('0', 'none'): raise Refused(f'{a.id}: its check ended with {at["exit_code"]}. That is no pass, reject the attempt')
    moved, can, order, hold = r.again(a.id)
    if moved and (hold or not can or a.by == 'governor' or order.casefold() not in r.log['agents'].get(a.by, {}).get('text', '').casefold()): raise Refused('CHANGED since the return: ' + r.recheck(a.id, '')[1])
    who, said = r.who(a.by, order, r.after(at['line'], at['session']), 'PASS')
    if r.noes(a.id): raise Refused('; '.join(r.noes(a.id)))
    if at['asked_model'] and not is_model(at['asked_model'], at['model']):
        begun = r.s.seqs('attempt_started', run=r.id, task=a.id, no=at['no'])[-1]; about = [n['id'] for n in r.s.all('select id,class from andon where run=? and task=?', r.id, a.id) if n['class'] in ('evidence-mismatch', 'model', 'model swapped')]
        if not any(q > begun for n in about for q in r.s.seqs('andon_opened', run=r.id, id=n)): raise Refused(f'{a.id} was to be done by {at["asked_model"]}, the app says {at["model"]}. Open an Andon with --class evidence-mismatch for this attempt first')
    if a.by == 'governor' and at['worker'] != 'governor' and records.no(r.log['finished'].get(at['worker'], {}).get('answer')): raise Refused(f'the worker itself said "{r.log["finished"][at["worker"]]["answer"][:120]}". Only a fresh helper can say otherwise')
    judge(r, a, at, said)
    for e, _ in moved: r.s.event('evidence_renewed', run=r.id, task=a.id, no=at['no'], path=e['path'], sha256=digest(r.root, e['path']))
    r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='ACCEPTED', checker=a.by, checker_identity=who, answer=said, reason=a.reason, despite='')
    return dict(checker_identity=who)


def c_reject(r, a):
    at = r.attempt(a.id, ('RETURNED', 'ACCEPTED')); moved, check, *_ = r.again(a.id)  # a result that is another one now is taken back, not judged: whoever made it may do that
    if a.by == at['worker'] and not (moved and not check): raise Refused('nobody judges their own work')
    who, said = r.who(a.by, 'check ' + a.id, r.after(at['line'], at['session']), 'FAIL')
    r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='REJECTED', checker=a.by, checker_identity=who, answer=said, reason=a.reason)
    n = r.s.one("select count(*) n from attempts where run=? and task=? and status='REJECTED'", r.id, a.id)['n']
    return dict(next=f'open an Andon: {n} rejections. andon <id> --task {a.id}' if n > 1 else f'cause clear: start {a.id} with --class and --because. Not clear, or it happened before: andon <id> --task {a.id}')


def c_lost(r, a):
    at = r.attempt(a.id, ('RUNNING',)); r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='LOST', reason=a.reason); return dict(next=f'cause clear: start {a.id} with --class and --because. Not clear, or it happened before: andon <id> --task {a.id}')


def c_join(r, a):
    at = r.attempt(a.id, ('ACCEPTED',))
    if r.against(a.id): raise Refused(f'{a.id}: ' + '; '.join(r.against(a.id)))
    old = r.older(a.id, at['no'])
    if old: r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='REJECTED', reason='built on an older version of ' + ', '.join(old)); return dict(refused='built on an older version of ' + ', '.join(old), next='start the next attempt')
    bad = r.stale(a.id, at['no'])
    if bad: r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='REJECTED', reason='CHANGED after acceptance: ' + ', '.join(bad)); return dict(refused='CHANGED after acceptance: ' + ', '.join(bad), next='start the next attempt')
    for e in r.s.all("select o.task,o.no,o.path from evidence n join evidence o on o.run=n.run and o.path=n.path and o.task<>n.task and o.sha256<>n.sha256 and o.role='result' and o.superseded='' join attempts x on x.run=o.run and x.task=o.task and x.no=o.no and x.status='JOINED' where n.run=? and n.task=? and n.no=? and n.role='result'", r.id, a.id, at['no']):
        if not a.over: raise Refused(f'{e["path"]} was already joined by {e["task"]} with another content. If this is meant: --over "why the newer one holds"')
        r.s.event('evidence_superseded', run=r.id, task=e['task'], no=e['no'], path=e['path'], superseded=f'{a.id}: {a.over}')
    r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='JOINED'); r.s.event('task_status', run=r.id, id=a.id, status='DONE', mark=r.log['lines'], mark_in=r.bound['session'])


def c_reopen(r, a):
    """The way back when a finished task turns out stale or unverified."""
    t = r.task(a.id); at = r.attempt(a.id, ('JOINED',))
    if t['status'] not in ('DONE', 'OUTDATED'): raise Refused(f'{a.id} is {t["status"]}')
    r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='REJECTED', reason=a.reason); r.s.event('task_status', run=r.id, id=a.id, status='OPEN')
    again = [x['id'] for x in r.s.all("select id from claims where run=? and task=? and status in('VERIFIED','PARTIAL')", r.id, a.id)]; items = [x['id'] for x in r.s.all("select id from items where run=? and task=? and status='DONE'", r.id, a.id)]
    for x in again: r.s.event('claim_settled', run=r.id, id=x, status='OPEN')
    for x in items: r.s.event('item_settled', run=r.id, id=x, status='OPEN')
    return dict(next='start the next attempt', check_again=r.outdate(a.id), open_again=again + items)


def c_confirm(r, a):
    """An outdated task still holds: a fresh helper has checked it against the change."""
    t = r.task(a.id); at = r.attempt(a.id, ('JOINED',))
    moved, can, order, hold = r.again(a.id)
    if t['status'] not in ('OUTDATED', 'DONE') or t['status'] == 'DONE' and not moved: raise Refused(f'{a.id} is {t["status"]}, nothing about it has to be checked again')
    if hold: raise Refused(f'{hold[0]}, check {a.id} again after that')
    if moved and not can: raise Refused('reopen it: ' + ', '.join(w for _, w in moved))
    if r.against(a.id): raise Refused(f'{a.id}: ' + '; '.join(r.against(a.id)))
    since = max([r.after(t['mark'], t['mark_in']), *(r.after(x['mark'], x['mark_in']) for x in r.s.all("select t.mark,t.mark_in from tasks t where t.run=?1 and (t.parent=?2 or t.id in(select needs from edges where run=?1 and task=?2 and kind in('needs','effect')))", r.id, a.id))])  # the checker must have seen the repaired work
    if a.by == 'governor' or r.who(a.by, order, since, 'PASS')[0] != 'HOST': raise Refused('a fresh helper has to check it, seen in the app log')
    for e, _ in moved: r.s.event('evidence_renewed', run=r.id, task=a.id, no=at['no'], path=e['path'], sha256=digest(r.root, e['path']))
    r.s.event('helper_noted', run=r.id, id=a.by, purpose='CHECK', reason='checked again: ' + a.id, task=a.id, andon='')
    r.s.event('task_status', run=r.id, id=a.id, status='DONE', mark=r.log['lines'], mark_in=r.bound['session'], reason=a.reason)


def sort(cls):
    """One kind of fault, however it is written: left-out word, Left_Out Word."""
    k = re.sub(r'[\W_]+', ' ', cls.casefold()).strip()
    if not k: raise Refused('--class names the kind of fault in words')
    return k


ANDON_CLASSES = (
    'failed-criterion', 'regression', 'hung-command', 'substituted-command', 'owner-unclear',
    'generated-artifact-mismatch', 'stale-sidecar', 'policy-conflict', 'impossible-criterion',
    'evidence-mismatch', 'transport-infrastructure', 'misplacement', 'false-closure')


def c_andon(r, a):
    if a.cls not in ANDON_CLASSES: raise Refused('Put details in --detail. Choose --class from ' + ', '.join(ANDON_CLASSES))
    r.task(a.task); r.s.event('andon_opened', context=dict(session=r.bound['session'], line=r.log['lines']), run=r.id, id=ident(a.id), task=a.task, **{'class': a.cls}, detail=a.detail, status='OPEN', outcome='')
    return dict(next=r.andon_order(a.id))


def c_andon_close(r, a):
    n = r.s.one("select task from andon where run=? and id=? and status='OPEN'", r.id, a.id)
    if not n: raise Refused(f'there is no open Andon {a.id}')
    if r.s.one("select 1 from waits where run=? and task=? and kind='BLOCKER' and status='OPEN'", r.id, n['task']): raise Refused(f'a blocker of {n["task"]} is still open: wait-close first')
    if not r.s.one("select 1 from helpers where run=? and andon=? and purpose='AUDIT_ANDON'", r.id, a.id): raise Refused(f'nobody has looked for the cause of {a.id} yet: {r.andon_order(a.id)}')
    c = r.s.one('select class from andon where run=? and id=?', r.id, a.id)['class']; k = sum(sort(x['class']) == sort(c) for x in r.s.all('select class from andon where run=?', r.id))
    if k > 2 and not a.decision:
        raise Refused(f'"{c}" happened {k} times in this run. Use --decision REPLACE_MECHANISM, ESCALATE_OWNER or CONTINUE_WITH_APPROVAL')
    if a.decision == 'REPLACE_MECHANISM' and not a.mechanism:
        raise Refused('Name the replacement with --mechanism')
    approval = None
    if a.decision == 'CONTINUE_WITH_APPROVAL':
        if not a.quote: raise Refused('Give --quote with the owner’s words approving this choice, or use --decision ESCALATE_OWNER')
        approval = records.wants(r, a, f'check decision {a.id}', f'continue after {a.id} ({c}): {a.outcome}')
    elif a.quote: raise Refused('Use --quote only with --decision CONTINUE_WITH_APPROVAL')
    opened = r.s.seqs('andon_opened', run=r.id, id=a.id)[-1]
    task = n['task']
    failed = max([0] + [q for status in ('LOST', 'REJECTED') for q in r.s.seqs('attempt_changed', run=r.id, task=task, status=status)])
    passed = max([0] + r.s.seqs('attempt_changed', run=r.id, task=task, status='ACCEPTED'))
    if failed > passed and not a.disposition:
        if approval:
            if not a.repair_by: raise Refused('Retry the task, use --disposition DIAGNOSED_ONLY, or name a separate repair checker with --repair-by')
            a.by = a.repair_by
        context = json.loads(r.s.one('select data from events where seq=?', opened)['data']).get('context')
        since = r.after(context['line'], context['session']) if context else r.bound['since']
        order = f'check Andon {a.id} event {opened}'
        if not a.by or a.by == 'governor' or r.who(a.by, order, since, 'PASS')[0] != 'HOST':
            raise Refused(f'Have a fresh helper check the repair. Its order contains "{order}". Use --by <id> after PASS, retry the task, or use --disposition DIAGNOSED_ONLY, REPLACED or DEFERRED')
        if r.said_no(order, since): raise Refused('The repair check failed. Retry the task or use --disposition DIAGNOSED_ONLY')
        r.s.event('helper_noted', run=r.id, id=a.by, purpose='CHECK', reason='checked again: ' + order, task=task, andon=a.id)
    outcome = (f'[{a.disposition}] ' if a.disposition else '') + a.outcome
    if a.mechanism: outcome += f' [mechanism: {a.mechanism}]'
    if a.decision: outcome += f' [{a.decision}]'
    if approval: outcome += f' [owner, log line {approval[0]}: {approval[1]}]'
    r.s.event('andon_closed', run=r.id, id=a.id, status='CLOSED', outcome=outcome, context=dict(decision=a.decision, approval=approval))
    if a.decision == 'ESCALATE_OWNER':
        name = f'owner-{opened}'
        while r.s.one('select 1 from waits where run=? and id=?', r.id, name): name += 'x'
        r.s.event('wait_opened', run=r.id, id=name, kind='QUESTION', detail=f'{name}: Owner decision on {a.id}: {a.outcome}', task=task, status='OPEN', probe='')
        return dict(wait=name, next=f'Ask the owner about {a.id}. After the answer use wait-close {name}')


def c_replace(r, a):
    t = r.task(a.id)
    if t['status'] != 'OPEN': raise Refused(f'{a.id} is {t["status"]}')
    wait = r.s.one("select id from waits where run=? and task=? and status='OPEN' order by id", r.id, a.id)
    if wait: raise Refused(f'{a.id} has an open wait. Settle it first with wait-close {wait["id"]}')
    if why := r.pending_effect(a.id): raise Refused(f'{a.id} {why}')
    if bool(a.into) == bool(a.quote) or a.into and not a.by: raise Refused('either --into <tasks> --by <checker>, or --quote with the words of the owner who does not want it done')
    if a.quote: return dropped(r, a, t)
    if not r.s.one("select 1 from andon where run=? and task=? and status='OPEN'", r.id, a.id): raise Refused(f'{a.id}: a task is replaced only out of an open Andon')
    if a.by == 'governor': raise Refused('a different helper has to check the replacement: its order says "check ' + a.id + '" and names ' + ', '.join(a.into) + (', and its answer names them too' if r.log['codex'] else ''))
    if r.who(a.by, 'check ' + a.id, r.bound['since'], 'PASS', a.into)[0] != 'HOST': raise Refused('the app log cannot be read, a replacement cannot be checked now')
    lost = [n for n in a.into if not re.search(rf'(?<![\w.-]){re.escape(n)}(?![\w-]|\.\w)', r.log['agents'][a.by]['told'])]
    if lost: raise Refused(f'the {"answer" if r.log["codex"] else "order"} of helper {a.by} does not name {", ".join(lost)}, so nobody checked that they cover {a.id}')
    no = r.said_no('check ' + a.id, r.bound['since'], a.into) + [k for k in r.said_no('check ' + a.id, r.bound['since']) if r.log['codex'] and not r.used(k)]  # there a FAIL that names no task may be about this set
    if no: raise Refused(f'helper {no[0]} said FAIL about replacing {a.id} by {", ".join(a.into)}. That stands: add what is missing as a further task and have the new set checked, or ask the owner (wait --kind QUESTION)')
    for n in a.into:
        x = r.task(n)
        if n == a.id or x['status'] != 'OPEN' or (t['required'] and not x['required']) or x['parent'] != t['parent']: raise Refused(f'{n} cannot take over {a.id}: it must be open, as required as {a.id}, and part of the same task')
        r.s.event('edge_added', run=r.id, task=n, needs=a.id, kind='replaces')
    settled(r, a.id); lost = [n for k in ('needs', 'effect') for n in r.unmet(a.id, k) if n not in a.into and not any(r.rests_on(x, n) for x in a.into)]
    if lost: r.notes.append(f'{a.id} waited for {", ".join(lost)}, nothing that takes it over does. If that still matters, admit it with --needs')
    for e in r.s.all("select task,kind from edges where run=? and needs=? and kind in('needs','effect')", r.id, a.id):
        for n in a.into:
            if e['task'] != n and not r.s.one("select 1 from edges where run=? and task=? and needs=? and kind=?", r.id, e['task'], n, e['kind']): r.s.event('edge_added', run=r.id, task=e['task'], needs=n, kind=e['kind'])
    if not r.s.one('select 1 from helpers where run=? and id=?', r.id, a.by): r.s.event('helper_noted', run=r.id, id=a.by, purpose='CHECK', reason='checked the replacement of ' + a.id, task=a.id, andon='')
    r.s.event('task_status', run=r.id, id=a.id, status='REPLACED', reason=a.reason); r.circle()


def settled(r, t):
    """Nothing of a task may still be under way when it goes."""
    if r.parts(t): raise Refused(f'{t} still has open parts: {", ".join(r.parts(t))}. Settle them first')
    last = r.s.one('select * from attempts where run=? and task=? order by no desc limit 1', r.id, t)
    if last and last['status'] in ('RUNNING', 'RETURNED', 'ACCEPTED'): raise Refused(f'{t}: settle attempt {last["no"]} first ({last["status"]})')


def dropped(r, a, t):
    """The owner does not want this task done, or not now. What rests on it is decided first."""
    records.quoted(r, a.quote); settled(r, a.id)
    rest = [x['id'] for x in r.s.all("select t.id from edges e join tasks t on t.run=e.run and t.id=e.task where e.run=? and e.needs=? and e.kind in('needs','effect') and t.status in('OPEN','OUTDATED')", r.id, a.id)]
    if rest: raise Refused(f'{", ".join(rest)} still needs {a.id}. Settle that with the owner first')
    if r.s.one("select 1 from andon where run=? and task=? and status='OPEN'", r.id, a.id) or r.asked(a.id): raise Refused(f'{a.id} still has an open Andon or wait. Close it first')
    line, said = records.wants(r, a, f'check drop {a.id}', f'task {a.id} is not to be done now')
    r.s.event('task_status', run=r.id, id=a.id, status='REPLACED', reason=f'{a.reason} [owner, log line {line}: {said}]')


def c_wait(r, a):
    r.task(a.task)
    if a.kind == 'BLOCKER' and not r.s.one("select 1 from andon where run=? and task=? and status='OPEN'", r.id, a.task): raise Refused('a blocker needs an open Andon for the same task')
    r.s.event('wait_opened', run=r.id, id=ident(a.id), kind=a.kind, detail=a.detail, task=a.task, status='OPEN', probe=probe(a))


def probe(a):
    if a.kind == 'QUESTION' and not a.probe: return ''
    if not a.probe: raise Refused('say when to look again: --probe 2026-12-31T18:00:00Z')
    p = when(a.probe, 'probe')
    if p <= now(): raise Refused('--probe lies in the past')
    return p


def c_wait_probe(r, a):
    x = r.s.one("select kind from waits where run=? and id=? and status='OPEN'", r.id, a.id)
    if not x: raise Refused(f'there is no open wait {a.id}')
    a.kind = x['kind']; r.s.event('wait_probed', run=r.id, id=a.id, probe=probe(a))


def c_wait_close(r, a):
    if not r.s.one("select 1 from waits where run=? and id=? and status='OPEN'", r.id, a.id): raise Refused(f'there is no open wait {a.id}')
    r.s.event('wait_closed', run=r.id, id=a.id, status='CLOSED')


def c_helper(r, a):
    if a.id not in r.log['agents']: raise Refused(f'the app log shows no helper {a.id}')
    if r.log['agents'][a.id]['line'] <= r.bound['since']: raise Refused(f'helper {a.id} was started before this run was opened, start a fresh one')
    if r.s.one('select 1 from helpers where run=? and id=?', r.id, a.id): raise Refused(f'helper {a.id} is already recorded')
    if a.resolve:
        k = a.resolve
        f = r.log['finished'].get(k)
        if not f or f['status'] != 'completed' or not f['answer'] or k not in r.log['agents'] or r.log['agents'][k]['line'] <= r.bound['since']:
            raise Refused('Name a helper with a completed answer in this run')
        if f.get('no'): raise Refused('FAIL stands. Record the refusal and repair or ask the owner')
        if first(f['answer']): raise Refused('No unclear answer remains. Use a fresh checker')
        if a.purpose != 'CHECK' or a.id == 'governor': raise Refused(r.unclear(k))
        who, answer = r.who(a.id, r.reading_order(k), r.log['agents'][k]['line'], '')
        if who != 'HOST' or f['answer'] not in r.log['agents'][a.id]['told']: raise Refused('Give the reader the whole answer. ' + r.unclear(k))
        decision = answer.split('\n', 1)[0]
        if decision not in ('CLEAR', 'REFUSAL'): raise Refused('CLEAR or REFUSAL alone on the first line. ' + r.unclear(k))
        if decision == 'CLEAR':
            for other in r.answered(r.reading_order(k), r.log['agents'][k]['line']):
                reply = r.log['finished'][other]
                if (reply['status'] == 'completed' and reply['answer'].split('\n', 1)[0] == 'REFUSAL'
                        and f['answer'] in r.log['agents'][other]['told'] and not r.used(other)):
                    raise Refused(f'Record the refusal first: helper {other} --purpose CHECK --resolve {k} --reason "read the reply"')
        if decision == 'CLEAR' and f.get('clear'): raise Refused('Already clear. Use a separate helper for the verdict')
        r.s.event('answer_read', run=r.id, session=r.bound['session'], id=a.id, purpose='CHECK', reason=a.reason,
                  task='', andon='', original=k, answer=f['answer'], decision=decision)
        return dict(reading=decision, next='Record FAIL for ' + k if decision == 'REFUSAL' else 'A separate checker must give the verdict')
    if a.task: r.task(a.task)
    if a.andon and not r.s.one('select 1 from andon where run=? and id=?', r.id, a.andon): raise Refused(f'there is no Andon {a.andon}')
    if a.purpose == 'AUDIT_ANDON' and a.andon and r.s.one('select status from andon where run=? and id=?', r.id, a.andon)['status'] != 'OPEN': raise Refused(f'Andon {a.andon} is closed. Open a new one for a new fault')
    if a.purpose == 'AUDIT_ANDON' and not a.andon: raise Refused('name the Andon it works on: --andon')
    if a.purpose == 'AUDIT_ANDON' and first(r.who(a.id, 'audit-andon for ' + a.andon, 0, '')[1]) == 'NONVERDICT': raise Refused(f'helper {a.id} could not say what the cause is. Record it as SIDE and give a fresh one what was missing')
    if a.purpose in blocks.CHILD and a.id not in r.log['finished']: raise Refused(f'helper {a.id} has not returned yet, there is nothing to record')
    r.s.event('helper_noted', run=r.id, id=a.id, purpose=a.purpose, reason=a.reason, task=a.task or '', andon=a.andon or '')
    if a.purpose == 'SIDE' and (m := re.search(r'\bDo task ([\w.-]*\w)', r.log['agents'][a.id].get('text', ''))) and r.s.one('select 1 from tasks where run=? and id=?', r.id, m[1]): r.s.event('item_added', run=r.id, id='side-' + a.id, kind='RESIDUAL', detail=f'helper {a.id} was sent to do task {m[1]} and is called a side matter: {a.reason}', source='helper ' + a.id, status='DONE', outcome='recorded', task='', owner='', tracker='')


def c_resume(r, a):
    """Joins the thin audit-state. The text comes from the app's notice about the helper, not from the main agent."""
    r.owe('Stop'); owed = r.s.all("select * from compactions where run=? and status='OWED'", r.id)  # also what a former session still owed: this look comes after it
    if not owed: raise Refused('no audit-state is owed')
    if a.helper == 'governor': raise Refused('a fresh helper reads the state, not the main agent')
    who, said = r.who(a.helper, 'audit-state for ' + r.id, r.owed_line(), '')
    if who != 'HOST': raise Refused('the app log cannot be read, the audit-state cannot be joined')
    seen = r.helper_saw(a.helper)
    if not seen: raise Refused(f'helper {a.helper} ' + ('has no log of its own, so nobody can tell whether it looked' if seen is None else 'never got an answer from "status"') + '. Start a fresh one')
    missing = [t['id'] for t in r.s.all("select id from tasks where run=? and status in('OPEN','OUTDATED')", r.id) if not re.search(rf'(?<![\w.-]){re.escape(t["id"])}(?![\w-]|\.\w)', said)]
    if missing: raise Refused('the answer of the helper does not mention ' + ', '.join(missing) + '. It has to name every open task, also one that came after its look or that the app cut off. Start a fresh one')
    size = len(seen.encode())
    for o in owed: r.s.event('compaction_joined', session=o['session'], mark=o['mark'], status='JOINED', helper=a.helper, summary=said, bytes_read=size, bytes_returned=len(said.encode()))
    return dict(bytes_read=size, bytes_returned=len(said.encode()))


def c_pause(r, a):
    if not r.pause(): raise Refused('the owner wrote no new pause')
    r.set_pause()


def relocate(s, a):
    """Move the project record. A session still needs open to take over any run."""
    with s.write():
        old = s.project_root()
        if not old or old == s.root: raise Refused('This project is already here. Check status')
        if old.exists() and not a.replace_original:
            raise Refused(f'{old} still exists. Work there, or repeat here --reason "use this copy" --replace-original to use this copy instead')
        bound = s.one('select run from sessions where session=?', a.session)
        if bound: Run(s, a.session).owner(a.generation)
        elif a.generation is not None: raise Refused('This session has no run here. Record the move without --generation, then use open')
        s.event('project_moved', project_root=str(s.root), previous=str(old), session=a.session,
                reason=a.reason, replace_original=a.replace_original)
        differences = []
        if bound:
            r = Run(s, a.session)
            for t in s.all("select task,no from attempts where run=? and status in('RETURNED','ACCEPTED','JOINED')", r.id):
                differences += [f'{t["task"]}: {f}' for f in r.stale(t['task'], t['no'])]
    if bound: store.note('linked', a.session, dict(root=str(s.root)))
    warning = s.backup()
    return dict(done='here', works_in=str(s.root), differences=differences, next='status' if bound else 'open',
                **(dict(warning=warning) if warning else {}))


def c_here(r, a):
    """The run goes on in another worktree of the same repository. What was proven is compared with the files that lie there."""
    if a.tree is None: raise Refused(f'this folder is no worktree of {r.s.root}')
    if a.tree == r.tree: raise Refused('the run already works here')
    if a.tree != r.tree and (x := r.s.all("select task from attempts where run=? and status='RUNNING'", r.id)): raise Refused('still at work in the other folder: ' + ', '.join(y['task'] for y in x))
    r.s.event('run_status', id=r.id, tree=a.tree); r.tree, r.root = a.tree, pathlib.Path(a.tree) if a.tree else r.s.root
    r.s.event('item_added', run=r.id, id=f"here-{r.s.one('select count(*) n from events')['n']}", kind='RESIDUAL', detail=f'the run went on in {r.root}: {a.reason}', source='here', status='DONE', outcome='recorded', task='', owner='', tracker='')
    return dict(works_in=str(r.root), differences=[f'{t["task"]}: {f}' for t in r.s.all("select task,no from attempts where run=? and status in('RETURNED','ACCEPTED','JOINED')", r.id) for f in r.stale(t['task'], t['no'])])


def c_continue(r, a):
    if hostlog.is_pause(r.log['human']): raise Refused('the last message of the owner is a pause')
    r.s.event('session_handled', session=r.bound['session'], handled=r.log['lines']); r.s.event('run_status', id=r.id, status='OPEN')


def c_close(r, a):
    records.require_plan(r)
    project = records.project(r.s, r.id)
    checker = None
    if project['drift']:
        drift = 'Git drift: ' + ', '.join(project['drift'])
        order = 'check drift ' + hashlib.sha256(json.dumps(project['current'], sort_keys=True).encode()).hexdigest()[:16]
        if a.by and a.by != 'governor':
            if r.who(a.by, order, r.bound['since'], 'PASS')[0] != 'HOST' or r.said_no(order, r.bound['since']):
                raise Refused(drift + '. Resolve the failed check or state what remains with close --remainder "..."')
            checker = a.by
            r.s.event('helper_noted', run=r.id, id=checker, purpose='CHECK', reason='checked again: ' + order, task='', andon='')
        elif not a.remainder:
            raise Refused(drift + f'. Ask a fresh helper whether the work holds here. Its order contains "{order}". Use close --by <id> after PASS, or close --remainder "what remains"')
        r.notes.append(drift)
    r.owe('Stop'); r.s.verify(); v = r.view(); bad = []
    if r.pause(): raise Refused('the owner wrote pause')
    for k in ('owed', 'ready', 'running', 'waiting', 'blocked', 'unrecorded', 'open'):
        if v[k]: bad.append(f'{k}: ' + '; '.join(v[k]))
    if v['log'] != 'known': bad.append('the app log is unverified')
    if not v['done']: bad.append('nothing is done')
    for t in r.s.all("select a.* from attempts a join tasks t on t.run=a.run and t.id=a.task where a.run=? and a.status='JOINED'", r.id):
        if 'UNVERIFIED' in (t['identity'], t['checker_identity']): bad.append(f'{t["task"]}: worker or checker is unverified')
    if r.finish(): bad.append(r.finish())
    p = records.pin(r); q = records.pin(r, 'PLAN')
    bad += [w for k in ('PLAN', 'REVIEW', 'AUDIT') if (w := records.standing(r, k, q if k == 'PLAN' else p))]
    if r.plan_no() and not any(x.startswith('PLAN round') for x in bad): bad.append(f'PLAN round {r.plan_no()} said FAIL and no newer round says PASS')
    bad += r.denied()
    if bad: raise Refused('the run stays open. ' + ' | '.join(bad))
    r.s.event('session_handled', session=r.bound['session'], handled=r.log['lines'])
    if records.identity(r.root) != project['current']: raise Refused('Git changed during close. Check the new branch and commit and retry close')
    if Run(r.s, r.bound['session']).log != r.log:
        raise Refused('The app log changed during close. Run status, handle new work or a pause, then retry close')
    if notes := records.missing_witness(r): r.notes.append(notes)
    r.s.event('run_status', id=r.id, status='CLOSED', context=dict(project['current'], remainder=a.remainder, checker=checker))


CMD = {k[2:].replace('_', '-'): f for k, f in [*vars(records).items(), *globals().items()] if k.startswith('c_')}


def exit_code(v):
    """How the check ended: a number, timeout, or none if it was no command."""
    if not re.fullmatch(r'-?\d{1,10}|timeout|none', v, re.A): raise ValueError
    return v


class Once(argparse.Action):
    """Of two values for one option the first would vanish without a word. Options that take several are marked as such."""
    def __call__(self, p, space, v, option=None):
        if option and self.dest in p.given: p.error(f'{option} is given twice')
        p.given.add(self.dest); setattr(space, self.dest, v)


def parser():
    p = argparse.ArgumentParser(prog='run.py', allow_abbrev=False); p.given = set(); p.register('action', None, Once); p.register('action', 'store', Once); p.add_argument('--cwd', default=os.getcwd()); p.add_argument('--session', default=os.environ.get('IA_SESSION') or os.environ.get('CLAUDE_CODE_SESSION_ID') or os.environ.get('CODEX_THREAD_ID'))
    p.add_argument('--generation', type=whole(1))
    q = p.add_subparsers(dest='cmd', required=True)
    def add(n, *pos, **opt):
        x = q.add_parser(n, allow_abbrev=False, help=COMMANDS[n], description=COMMANDS[n]); x.given = p.given; x.register('action', None, Once); x.register('action', 'store', Once); x.add_argument('--session', default=argparse.SUPPRESS)
        x.add_argument('--generation', type=whole(1), default=argparse.SUPPRESS)
        for y in pos: x.add_argument(y)
        for k, v in opt.items(): v = dict(dict(dest=k), **v); x.add_argument('--' + v.pop('flag', k.replace('_', '-')), **v)
        return x
    R = dict(required=True)
    N = dict(type=whole(0), default=0); many = dict(action='append'); yes = dict(action='store_true')
    add('open', 'run', title=R, log={}, state={}, force_takeover={}, room=dict(type=whole(1)), plan_file=many)
    add('task', 'id', title=R, target={}, checker={}, consumer={}, capacity={}, goal={}, writes=dict(nargs='+'), reads=dict(action='extend', nargs='+'), reads_only=yes, parent={}, needs=dict(nargs='*'), effect_needs=dict(nargs='*'), criterion=many, minutes=N, budget=dict(type=whole(1), default=0), optional=dict(metavar='REASON'))
    add('start', 'id', worker=R, model={}, because={}, budget=dict(type=whole(1)), quote={}, **{'class': dict(dest='cls')}); add('return', 'id', result=R, check=R, file=dict(action='extend', nargs='+'), same_file={}, expect=many, exit=dict(required=True, type=exit_code)); add('accept', 'id', by=R, reason=R, criterion=many); add('reject', 'id', by=R, reason=R)
    add('lost', 'id', reason=R); add('join', 'id', over={}); add('confirm', 'id', by=R, reason=R); add('reopen', 'id', reason=R); add('andon', 'id', task=R, detail=R, **{'class': dict(required=True, dest='cls')}); add('andon-close', 'id', outcome=R, mechanism={}, decision=dict(choices=['REPLACE_MECHANISM', 'ESCALATE_OWNER', 'CONTINUE_WITH_APPROVAL']), quote={}, repair_by={}, disposition=dict(choices=['DIAGNOSED_ONLY', 'REPLACED', 'DEFERRED']), by={})
    add('replace', 'id', into=dict(nargs='+'), reason=R, by={}, quote={}); add('wait', 'id', kind=dict(required=True, choices=['QUESTION', 'OUTSIDE', 'BLOCKER']), task=R, detail=R, probe={}); add('wait-probe', 'id', probe=R); add('wait-close', 'id')
    add('helper', 'id', purpose=dict(required=True, choices=['CHECK', 'AUDIT_STATE', 'AUDIT_ASSESS', 'AUDIT_IMPLEMENT', 'AUDIT_ANDON', 'SIDE']), reason=R, task={}, andon={}, resolve={}); add('resume', helper=R, summary={})
    add('grant', 'id', by={}, action=dict(required=True, choices=['commit', 'push', 'merge', 'tag', 'publish', 'delete', 'change']), target=R, place=R, until=R, quote=R, forbid=yes, irreversible=yes, limit=many); add('may', 'action', target=R, place=R, given=dict(action='append', flag='with')); add('revoke', 'id', reason=R, quote={}, by={})
    pick = lambda *c: dict(required=True, choices=c)
    add('item', 'id', kind=pick('INSTRUCTION', 'DECISION', 'FINDING', 'RESIDUAL'), detail=R, source=R); add('item-close', 'id', status=pick('DONE', 'DEFERRED', 'DECLINED'), outcome=R, task={}, owner={}, tracker={}, quote={}, by={}, decision={})
    add('claim', 'id', detail=R); add('claim-close', 'id', status=pick('VERIFIED', 'PARTIAL', 'NOT_APPLICABLE'), task={}, seen=N, total=N, truncated=yes, reason={})
    x = add('round', by=R, max=dict(type=whole(1)), quote={}, model={}); x.add_argument('kind', choices=['PLAN', 'REVIEW', 'AUDIT'])
    add('job', 'id', task=R, intent=R, stop=R, look=dict(type=whole(1), required=True), until=R, scarce=yes, rehearsal={}, max_looks=dict(type=whole(0))); add('job-look', 'id', until={}); add('job-end', 'id', status=pick('ENDED', 'STOPPED'), outcome=R, witness={}, no_witness={})
    add('effect', 'id', grant=R, before=R, undo=R, irreversible=yes, undoes={}, given=dict(action='append', flag='with')); add('effect-end', 'id', status=pick('DONE', 'FAILED', 'UNKNOWN'), exit={}, after={}, witness={}, by={}); add('handoff', reason=R, quote={}, by={}); add('here', reason=R, replace_original=yes); add('plan', plan_file=many); add('close', by={}, remainder={})
    for n in ('pause', 'continue', 'status', 'export', 'verify', 'restore'): add(n)
    return p


PLAIN = set('found undoes cmd cwd id resolve run action kind status purpose session log state worker by helper task parent andon needs effect_needs into until probe exit file plan_file writes reads expect limit given rehearsal witness summary'.split())


def main(argv=None):
    for f in (sys.stdout, sys.stderr): f.reconfigure(encoding='utf-8')
    a = parser().parse_args(argv)
    if a.cmd not in ('verify', 'restore') and not a.session: print('REFUSED: --session is missing', file=sys.stderr); return 1
    try:
        for k, v in vars(a).items():  # one rule for all that is typed. What is not named here is words that somebody has to be able to check
            see = safe if k in PLAIN else text
            if isinstance(v, str): setattr(a, k, see(v, k))
            elif isinstance(v, list): setattr(a, k, [see(x, k) for x in v])
        out = do(a); out = hostlog.codex_words(out) if getattr(a, 'codex', False) else out; print(json.dumps(out, ensure_ascii=False, indent=1))
        if out.get('refused'): print('REFUSED:', out['refused'], file=sys.stderr); return 1  # recorded as a rejected attempt, and no success
        return 0
    except Refused as e: print('REFUSED:', hostlog.codex_words(str(e)) if getattr(a, 'codex', False) else e, file=sys.stderr); return 1
    except FileNotFoundError: print(' '.join(filter(None, ('REFUSED: this project has no run. First: run.py open.', store.older(a.cwd or os.getcwd())))), file=sys.stderr); return 1
    except Broken as e: print('CANNOT CHECK:', e, file=sys.stderr); return 2


if __name__ == '__main__': sys.exit(main())
