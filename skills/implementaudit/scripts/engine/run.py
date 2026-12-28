"""Commands. The rules live here and in records.py, every change goes through store.event.
Free text is never read for meaning: only empty and placeholder text is refused."""
import argparse, ast, datetime, json, os, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import export, hostlog, store
from basic import ident, member, names, now, sha, text, when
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


def check_files(root, command):
    """Files named by the check, and files named inside those files. Limit: names built at run time are not seen."""
    todo, seen = re.findall(r'[\w./\\-]+', command), {}
    while todo:
        w = todo.pop().replace('\\', '/').rstrip('.')
        for base in (root, *{f.parent for f in seen.values()}):
            try: p = (base / w).resolve()
            except (OSError, ValueError): continue
            if w and p.is_file() and p.is_relative_to(root.resolve()):
                rel = p.relative_to(root.resolve()).as_posix()
                if rel not in seen and '.IMPLEMENTAUDIT' not in rel:
                    seen[rel] = p
                    if p.stat().st_size < 1_000_000: 
                        body = p.read_text(encoding='utf-8', errors='replace'); todo += re.findall(r'[\w./\\-]*\w\.\w+', body)
                        if p.suffix == '.py': todo += imports(rel, body)
    return seen


class Run:
    def __init__(self, s, session=None):
        self.s, self.root = s, s.root; self.bound = None
        if session:
            self.bound = s.one('select * from sessions where session=?', session)
            if not self.bound: raise Refused(f'session {session} belongs to no run. First: run.py open')
            self.id = self.bound['run']; self._log = None

    @property
    def log(self):
        if self._log is None: self._log = hostlog.read(self.bound['log'])
        return self._log

    def live(self, cmd):
        st = self.s.one('select status from runs where id=?', self.id)['status']
        if st == 'CLOSED': raise Refused('this run is closed')
        if st == 'PAUSED' and cmd != 'continue': raise Refused('this run is paused by the owner. When the owner wants to go on: run.py continue')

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
        s = self.s; return bool(s.one('select 1 from attempts where run=? and (worker=? or checker=?)', self.id, name, name) or s.one('select 1 from compactions where run=? and helper=?', self.id, name) or s.one("select 1 from helpers where run=? and id=? and reason like 'checked the replacement of %'", self.id, name))

    def who(self, name, order, after=0, verdict=None):
        """HOST only if the app log shows this helper, started with this order. A helper that gives an answer must be new, ended properly and have said it itself."""
        ident(name)
        if name == 'governor': return 'HOST', ''
        if self.used(name): raise Refused(f'helper {name} already served in this run, start a fresh one')
        if not self.log['known']: return 'UNVERIFIED', ''
        a = self.log['agents'].get(name)
        if not a: raise Refused(f'the app log shows no helper {name} in this session')
        if not re.search(rf'\b{re.escape(order)}(?![\w-]|\.\w)', a['text'], re.I): raise Refused(f'helper {name} was not started for this: its order does not say "{order}"')
        if a['line'] <= self.bound['since']: raise Refused(f'helper {name} was started before this run was opened, start a fresh one')
        if verdict is None: return 'HOST', ''
        if a['line'] <= after: raise Refused(f'helper {name} was started too early for this, start a fresh one')
        f = self.log['finished'].get(name)
        if not f: raise Refused(f'helper {name} has not returned yet, wait for its answer')
        if f['status'] != 'completed' or not f['answer']: raise Refused(f'helper {name} ended without an answer ({f["status"] or "no status"}), start a fresh one')
        if verdict and not re.match(rf'\W*{verdict}\b', f['answer'], re.I): raise Refused(f'the answer of helper {name} does not begin with {verdict}. It says: {f["answer"][:120]}')
        return 'HOST', f['answer']

    def busy(self, order, after=0):
        """Helpers started with this order that have not returned."""
        x = re.compile(rf'\b{re.escape(order)}(?![\w-]|\.\w)', re.I)
        return [k for k, a in self.log['agents'].items() if a['line'] > max(after, self.bound['since']) and k not in self.log['finished'] and not self.used(k) and x.search(a['text'])]

    def said_no(self, order, after, names=()):
        """Helpers whose answer to this check began with FAIL. A no stands: another helper or another question does not remove it."""
        x = [re.compile(rf'(?<![\w.-]){re.escape(w)}(?![\w-]|\.\w)', re.I) for w in (order, *names)]
        return [k for k, a in self.log['agents'].items() if a['line'] > after and re.match(r'\W*FAIL\b', self.log['finished'].get(k, {}).get('answer', ''), re.I) and all(p.search(a['text']) for p in x)]

    def owed_line(self):
        """Log line of the newest owed compaction. Only a helper started after it can answer for it."""
        rows = [o['mark'] for o in self.s.all("select mark from compactions where run=? and session=? and status='OWED'", self.id, self.bound['session'])]
        return max([self.log['compactions'].get(m, self.bound['since']) for m in rows + [m for m in self.log['compactions'] if self.log['compactions'][m] > self.bound['since']]] or [self.bound['since']])

    def helper_saw(self, name):
        """What "status" really showed this helper, from its own log. None: that log is not there."""
        p = pathlib.Path(self.bound['log']).with_suffix('') / 'subagents' / f'agent-{name}.jsonl'
        if not p.is_file(): return None
        out = ''
        for line in p.read_text(encoding='utf-8', errors='replace').splitlines():
            try: c = (json.loads(line).get('message') or {}).get('content')
            except (ValueError, AttributeError): continue
            for b in c if isinstance(c, list) else []:
                if isinstance(b, dict) and b.get('type') == 'tool_result' and not b.get('is_error'):
                    t = b.get('content'); t = t if isinstance(t, str) else '\n'.join(x.get('text', '') for x in t or [] if isinstance(x, dict))
                    if '"ready"' in t and '"blocked"' in t: out += t
        return out

    def stale(self, t, no):
        bad = []
        for e in self.s.all('select * from evidence where run=? and task=? and no=?', self.id, t, no):
            p = self.root / e['path']
            if not p.is_file(): bad.append(e['path'] + ' is gone')
            elif sha(p) != e['sha256']: bad.append(e['path'] + ' changed')
        return bad

    def view(self):
        """The one answer: ready, running, waiting, lost, unrecorded, owed, done."""
        s, i, v = self.s, self.id, dict(ready=[], running=[], waiting=[], blocked=[], done=[], optional=[], unrecorded=[], owed=[], log='known' if self.log['known'] else 'unverified')
        checking = []
        for o in s.all("select mark from compactions where run=? and session=? and status='OWED'", i, self.bound['session']): v['owed'].append(o['mark'])
        v['owed'] += [m for m in self.log['compactions'] if not s.one('select 1 from compactions where session=? and mark=?', self.bound['session'], m)]  # the app writes its mark after the start hook
        v['owed'] = [f'audit-state after the compaction or takeover {m}' for m in v['owed']]
        for t in s.all('select * from tasks where run=? order by rowid', i):
            if t['status'] == 'REPLACED': continue
            if t['status'] == 'DONE': v['done'].append(t['id']); continue
            a = s.one('select * from attempts where run=? and task=? order by no desc limit 1', i, t['id'])
            need = [e['needs'] for e in s.all("select e.needs,t.status from edges e join tasks t on t.run=e.run and t.id=e.needs where e.run=? and e.task=? and e.kind='needs'", i, t['id']) if e['status'] == 'OPEN']
            wait = s.one("select * from waits where run=? and task=? and status='OPEN'", i, t['id'])
            st = a['status'] if a else ''
            if st == 'RUNNING' and a['worker'] in self.log['finished']: item = ('ready', f"{t['id']}: helper {a['worker']} has ended ({self.log['finished'][a['worker']]['status'] or 'no status'}), record its return or its loss")
            elif st == 'RUNNING' and a['worker'] != 'governor' and self.log['known'] and a['worker'] not in self.log['agents']: item = ('ready', f"{t['id']}: helper {a['worker']} is not in this session, record its return or its loss")
            elif st == 'RUNNING': item = ('running' if a['worker'] != 'governor' else 'ready', f"{t['id']}: attempt {a['no']} by {a['worker']} is under way")
            elif st == 'RETURNED' and self.busy('check ' + t['id'], a['line']): checking += self.busy('check ' + t['id'], a['line']); item = ('running', f"{t['id']}: {checking[-1]} is checking attempt {a['no']}")
            elif st == 'RETURNED': item = ('ready', f"{t['id']}: check the return of attempt {a['no']}")
            elif st == 'ACCEPTED': item = ('ready', f"{t['id']}: join the accepted attempt {a['no']}")
            elif wait: item = ('waiting', f"{t['id']}: {wait['kind']} {wait['detail']}")
            elif need: item = ('blocked', f"{t['id']}: needs {', '.join(need)}")
            else: item = ('ready', f"{t['id']}: {'try again after ' + st if st in ('REJECTED', 'LOST') else 'start'}: {t['title']}")
            v[item[0] if t['required'] else 'optional'].append(item[1])
        for n in s.all("select * from andon where run=? and status='OPEN'", i):
            if not s.one("select 1 from waits where run=? and task=? and status='OPEN'", i, n['task']): v['ready'].append(f"{n['task']}: Andon {n['id']} ({n['class']}) is open, repair or replace the task")
        known = {r[0] for r in s.all('select worker from attempts where run=? union select id from helpers where run=? union select helper from compactions where run=? union select checker from attempts where run=?', i, i, i, i)}
        v['unrecorded'] = [k for k, a in self.log['agents'].items() if a['line'] > self.bound['since'] and k not in known and k not in checking]
        named = ' '.join(v['running']); v['running'] += [f'helper {k} is still running' for k, a in self.log['agents'].items() if a['line'] > self.bound['since'] and k in known and k not in self.log['finished'] and k not in named]
        return v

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


def do(a):
    n = store.note('linked', a.session) if a.session and a.cmd != 'open' else None
    if n and os.path.isdir(n['root']): a.cwd = n['root']  # the agent may have changed its folder
    if a.cmd == 'restore': return store.restore(a.cwd)
    s = store.Store(a.cwd, create=a.cmd == 'open')
    try:
        if a.cmd == 'verify': return dict(chain=s.verify(), events=s.one('select count(*) n from events')['n'])
        if a.cmd == 'open':
            path = a.log or (store.note('sessions', a.session) or {}).get('log')
            if not path: raise Refused('the app log of this session is not known, give --log')
            if pathlib.Path(path).stem != a.session: raise Refused(f'{path} is not the log of session {a.session}')
            log = hostlog.read(path)
            with s.write():
                if s.one('select 1 from sessions where session=?', a.session) and s.one("select 1 from sessions x join runs r on r.id=x.run where session=? and r.status='OPEN'", a.session): raise Refused('this session already has an open run. Work in it, or close it')
                ident(a.run)
                old = s.one('select status from runs where id=?', a.run)
                if old and old['status'] == 'CLOSED': raise Refused('this run is closed, choose another id')
                if not old: s.event('run_opened', id=a.run, title=text(a.title, 'title'), status='OPEN')
                known = s.one('select 1 from sessions where session=?', a.session)
                s.event('session_moved' if known else 'session_bound', session=text(a.session, 'session'), host='claude-code', run=a.run, log=str(path), since=log['lines'], handled=log['lines'])
                for m in log['compactions']:
                    if not s.one('select 1 from compactions where session=? and mark=?', a.session, m):  # before this run: nothing owed
                        s.event('compaction_owed', run=a.run, session=a.session, mark=m, found_by='SessionStart', status='JOINED', helper='', summary='before this run was opened', bytes_read=0, bytes_returned=0)
                if old and s.one("select 1 from tasks where run=? and status='OPEN'", a.run): s.event('compaction_owed', run=a.run, session=a.session, mark=f"handover-{a.session}-{log['lines']}", found_by='open', status='OWED', helper='', summary='', bytes_read=0, bytes_returned=0)
            store.note('linked', a.session, dict(root=str(s.root))); s.backup(); export.write(s, a.run); return dict(run=a.run, log='known' if log['known'] else 'unverified', next='a taken over run needs its audit-state first, see status' if old else 'add tasks')
        r = Run(s, a.session)
        if a.cmd == 'status': return r.view()
        if a.cmd == 'export': return export.write(s, r.id)
        with s.write():
            r.live(a.cmd); drift = export.drift(s, r.id); out = CMD[a.cmd](r, a) or {}; export.write(s, r.id)
        if a.cmd == 'close': s.backup()
        if drift: out['warning'] = f'{drift} did not match the database. Editing the export changes nothing, it was written again'
        return dict(done=a.cmd, **out)
    finally: s.close()


def c_task(r, a):
    ident(a.id)
    if a.id == 'governor': raise Refused('this name is taken')
    for f in ('target', 'checker', 'consumer', 'capacity'):
        if not getattr(a, f): raise Refused(f'{a.id} is not admitted: --{f} is missing')
    r.s.event('task_added', run=r.id, id=a.id, title=text(a.title, 'title'), required=0 if a.optional else 1, target=text(a.target, 'target'), checker=text(a.checker, 'checker'),
              consumer=text(a.consumer, 'consumer'), capacity=text(a.capacity, 'capacity'), status='OPEN', reason=text(a.optional, 'reason for optional') if a.optional else '')
    for n in a.needs or []:
        if r.task(n)['status'] == 'REPLACED': raise Refused(f'{n} was replaced, name its successors')
        r.s.event('edge_added', run=r.id, task=a.id, needs=n, kind='needs')


def c_start(r, a):
    t = r.task(a.id)
    if t['status'] != 'OPEN': raise Refused(f'{a.id} is {t["status"]}')
    last = r.s.one('select * from attempts where run=? and task=? order by no desc limit 1', r.id, a.id)
    if last and last['status'] not in ('REJECTED', 'LOST'): raise Refused(f'{a.id}: attempt {last["no"]} is {last["status"]}')
    open_ = [e['needs'] for e in r.s.all("select e.needs,t.status from edges e join tasks t on t.run=e.run and t.id=e.needs where e.run=? and e.task=? and e.kind='needs'", r.id, a.id) if e['status'] == 'OPEN']  # REPLACED: its successors were added as needs
    if open_: raise Refused(f'{a.id} needs {", ".join(open_)} first')
    who = r.who(a.worker, 'task ' + a.id)[0]
    r.s.event('attempt_started', run=r.id, task=a.id, no=last['no'] + 1 if last else 1, worker=a.worker, identity=who, status='RUNNING', result='', check_text='', line=r.log['lines'], answer='', checker='', checker_identity='', reason='')
    return dict(identity=who)


def c_return(r, a):
    at = r.attempt(a.id, ('RUNNING',)); files = {}
    if at['worker'] != 'governor' and r.log['known']:
        f = r.log['finished'].get(at['worker'])
        if not f: raise Refused(f'helper {at["worker"]} has not returned yet')
        if f['status'] in ('failed', 'killed'): raise Refused(f'helper {at["worker"]} ended as {f["status"]}: record it as lost')
    for f in a.file or []: p = member(r.root, f); files[p.relative_to(r.root.resolve()).as_posix()] = (p, 'result')
    if not files: raise Refused('a return needs at least one --file that exists')
    found = check_files(r.root, text(a.check, 'check'))
    for k, p in found.items(): files.setdefault(k, (p, 'check'))
    for k, (p, role) in files.items(): r.s.event('evidence_added', run=r.id, task=a.id, no=at['no'], path=k, sha256=sha(p), role=role)
    r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='RETURNED', result=text(a.result, 'result'), check_text=text(a.check, 'check'))
    return dict(watched=sorted(files))


def c_accept(r, a):
    at = r.attempt(a.id, ('RETURNED',))
    if a.by == at['worker']: raise Refused('nobody accepts their own work')
    who, said = r.who(a.by, 'check ' + a.id, at['line'], 'PASS')
    no = r.said_no('check ' + a.id, at['line'])
    if no: raise Refused(f'helper {no[0]} said FAIL about this attempt. That stands: reject {a.id} --by {no[0]}, then a new attempt')
    bad = r.stale(a.id, at['no'])
    if bad: raise Refused('CHANGED since the return: ' + ', '.join(bad))
    r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='ACCEPTED', checker=a.by, checker_identity=who, answer=said, reason=text(a.reason, 'reason'))
    return dict(checker_identity=who)


def c_reject(r, a):
    at = r.attempt(a.id, ('RETURNED',))
    if a.by == at['worker']: raise Refused('nobody judges their own work')
    who, said = r.who(a.by, 'check ' + a.id, at['line'], 'FAIL')
    r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='REJECTED', checker=a.by, checker_identity=who, answer=said, reason=text(a.reason, 'reason'))
    n = r.s.one("select count(*) n from attempts where run=? and task=? and status='REJECTED'", r.id, a.id)['n']
    return dict(next=f'open an Andon: {n} rejections' if n > 1 else 'start the next attempt')


def c_lost(r, a):
    at = r.attempt(a.id, ('RUNNING',)); r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='LOST', reason=text(a.reason, 'reason')); return dict(next='start the next attempt')


def c_join(r, a):
    at = r.attempt(a.id, ('ACCEPTED',)); bad = r.stale(a.id, at['no'])
    if bad: r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='REJECTED', reason='CHANGED after acceptance: ' + ', '.join(bad)); return dict(refused='CHANGED after acceptance: ' + ', '.join(bad), next='start the next attempt')
    r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='JOINED'); r.s.event('task_status', run=r.id, id=a.id, status='DONE')


def c_reopen(r, a):
    """The way back when a finished task turns out stale or unverified."""
    t = r.task(a.id); at = r.attempt(a.id, ('JOINED',))
    if t['status'] != 'DONE': raise Refused(f'{a.id} is {t["status"]}')
    r.s.event('attempt_changed', run=r.id, task=a.id, no=at['no'], status='REJECTED', reason=text(a.reason, 'reason')); r.s.event('task_status', run=r.id, id=a.id, status='OPEN'); return dict(next='start the next attempt')


def c_andon(r, a):
    r.task(a.task); r.s.event('andon_opened', run=r.id, id=ident(a.id), task=a.task, **{'class': text(a.cls, 'class')}, detail=text(a.detail, 'detail'), status='OPEN', outcome='')


def c_andon_close(r, a):
    n = r.s.one('select task from andon where run=? and id=?', r.id, a.id)
    if n and r.s.one("select 1 from waits where run=? and task=? and kind='BLOCKER' and status='OPEN'", r.id, n['task']): raise Refused(f'a blocker of {n["task"]} is still open: wait-close first')
    r.s.event('andon_closed', run=r.id, id=a.id, status='CLOSED', outcome=text(a.outcome, 'outcome'))


def c_replace(r, a):
    t = r.task(a.id)
    if t['status'] != 'OPEN': raise Refused(f'{a.id} is {t["status"]}')
    if not r.s.one("select 1 from andon where run=? and task=? and status='OPEN'", r.id, a.id): raise Refused(f'{a.id}: a task is replaced only out of an open Andon')
    if a.by == 'governor': raise Refused('a different helper has to check the replacement: its order says "check ' + a.id + '" and names ' + ', '.join(a.into))
    if r.who(a.by, 'check ' + a.id, r.bound['since'], 'PASS')[0] != 'HOST': raise Refused('the app log cannot be read, a replacement cannot be checked now')
    lost = [n for n in a.into if not re.search(rf'(?<![\w.-]){re.escape(n)}(?![\w-]|\.\w)', r.log['agents'][a.by]['text'])]
    if lost: raise Refused(f'the order of helper {a.by} does not name {", ".join(lost)}, so nobody checked that they cover {a.id}')
    no = r.said_no('check ' + a.id, r.bound['since'], a.into)
    if no: raise Refused(f'helper {no[0]} said FAIL about replacing {a.id} by {", ".join(a.into)}. That stands: add what is missing as a further task and have the new set checked, or ask the owner (wait --kind QUESTION)')
    for n in a.into:
        x = r.task(n)
        if n == a.id or x['status'] != 'OPEN' or (t['required'] and not x['required']): raise Refused(f'{n} cannot take over {a.id}: it must be open and as required as {a.id}')
        r.s.event('edge_added', run=r.id, task=n, needs=a.id, kind='replaces')
    for e in r.s.all("select task from edges where run=? and needs=? and kind='needs'", r.id, a.id):
        for n in a.into:
            if e['task'] != n and not r.s.one("select 1 from edges where run=? and task=? and needs=? and kind='needs'", r.id, e['task'], n): r.s.event('edge_added', run=r.id, task=e['task'], needs=n, kind='needs')
    ring = r.s.one("with recursive w(a,b) as (select task,needs from edges where run=? and kind='needs' union select w.a,e.needs from w join edges e on e.run=? and e.task=w.b and e.kind='needs') select a from w where a=b", r.id, r.id)
    if ring: raise Refused(f'{ring["a"]} would then need itself')
    last = r.s.one('select * from attempts where run=? and task=? order by no desc limit 1', r.id, a.id)
    if last and last['status'] in ('RUNNING', 'RETURNED', 'ACCEPTED'): raise Refused(f'{a.id}: settle attempt {last["no"]} first ({last["status"]})')
    if not r.s.one('select 1 from helpers where run=? and id=?', r.id, a.by): r.s.event('helper_noted', run=r.id, id=a.by, purpose='CHECK', reason='checked the replacement of ' + a.id)
    r.s.event('task_status', run=r.id, id=a.id, status='REPLACED', reason=text(a.reason, 'reason'))


def c_wait(r, a):
    r.task(a.task)
    if a.kind == 'BLOCKER' and not r.s.one("select 1 from andon where run=? and task=? and status='OPEN'", r.id, a.task): raise Refused('a blocker needs an open Andon for the same task')
    r.s.event('wait_opened', run=r.id, id=ident(a.id), kind=a.kind, detail=text(a.detail, 'detail'), task=a.task, status='OPEN')


def c_wait_close(r, a): r.s.event('wait_closed', run=r.id, id=a.id, status='CLOSED')


def c_helper(r, a):
    if a.id not in r.log['agents']: raise Refused(f'the app log shows no helper {a.id}')
    if r.s.one('select 1 from helpers where run=? and id=?', r.id, a.id): raise Refused(f'helper {a.id} is already recorded')
    r.s.event('helper_noted', run=r.id, id=a.id, purpose=a.purpose, reason=text(a.reason, 'reason'))


def c_resume(r, a):
    """Joins the thin audit-state. The text comes from the app's notice about the helper, not from the main agent."""
    r.owe('Stop'); owed = r.s.all("select * from compactions where run=? and session=? and status='OWED'", r.id, r.bound['session'])
    if not owed: raise Refused('no audit-state is owed')
    if a.helper == 'governor': raise Refused('a fresh helper reads the state, not the main agent')
    who, said = r.who(a.helper, 'audit-state for ' + r.id, r.owed_line(), '')
    if who != 'HOST': raise Refused('the app log cannot be read, the audit-state cannot be joined')
    seen = r.helper_saw(a.helper)
    if seen == '': raise Refused(f'helper {a.helper} never got an answer from "status", start a fresh one')
    missing = [t['id'] for t in r.s.all("select id from tasks where run=? and status='OPEN'", r.id) for x in [rf'(?<![\w.-]){re.escape(t["id"])}(?![\w-]|\.\w)'] if (seen is None or re.search(x, seen)) and not re.search(x, said)]
    if missing: raise Refused('the answer of the helper does not mention ' + ', '.join(missing) + '. Start a fresh one')
    size = -1 if seen is None else len(seen.encode())
    for o in owed: r.s.event('compaction_joined', session=o['session'], mark=o['mark'], status='JOINED', helper=a.helper, summary=said, bytes_read=size, bytes_returned=len(said.encode()))
    return dict(bytes_read=size if size >= 0 else 'not measured', bytes_returned=len(said.encode()))


def c_grant(r, a):
    try:
        if not re.fullmatch(r'\d{4}-\d\d-\d\d', a.until, re.A): raise ValueError
        datetime.date.fromisoformat(a.until)
    except ValueError: raise Refused(f'{a.until} is not a real date, use YYYY-MM-DD') from None
    r.s.event('grant_recorded', run=r.id, id=ident(a.id), action=a.action, target=text(a.target, 'target'), allowed=0 if a.forbid else 1, until=a.until)


def c_may(r, a):
    today = datetime.date.today().isoformat(); g = r.s.all('select * from grants where run=? and action=? and target=? and until>=?', r.id, a.action, a.target, today)
    if any(not x['allowed'] for x in g): raise Refused(f'{a.action} to {a.target} is forbidden')
    if not g: raise Refused(f'there is no permission to {a.action} to {a.target}')
    return dict(allowed=[x['id'] for x in g])


def c_pause(r, a):
    if not r.pause(): raise Refused('the owner wrote no new pause')
    r.set_pause()


def c_continue(r, a):
    if hostlog.is_pause(r.log['human']): raise Refused('the last message of the owner is a pause')
    r.s.event('session_handled', session=r.bound['session'], handled=r.log['lines']); r.s.event('run_status', id=r.id, status='OPEN')


def c_close(r, a):
    r.owe('Stop'); r.s.verify(); v = r.view(); bad = []
    if r.pause(): raise Refused('the owner wrote pause')
    for k in ('owed', 'ready', 'running', 'waiting', 'blocked', 'unrecorded'):
        if v[k]: bad.append(f'{k}: ' + '; '.join(v[k]))
    if v['log'] != 'known': bad.append('the app log is unverified')
    if not v['done']: bad.append('nothing is done')
    for t in r.s.all("select a.* from attempts a join tasks t on t.run=a.run and t.id=a.task where a.run=? and a.status='JOINED'", r.id):
        for f in r.stale(t['task'], t['no']): bad.append(f'{t["task"]}: {f}')
        if 'UNVERIFIED' in (t['identity'], t['checker_identity']): bad.append(f'{t["task"]}: worker or checker is unverified')
    if bad: raise Refused('the run stays open. ' + ' | '.join(bad))
    r.s.event('run_status', id=r.id, status='CLOSED')


CMD = {k[2:].replace('_', '-'): f for k, f in list(globals().items()) if k.startswith('c_')}


def parser():
    p = argparse.ArgumentParser(prog='run.py', allow_abbrev=False); p.add_argument('--cwd', default=os.getcwd()); p.add_argument('--session', default=os.environ.get('IA_SESSION') or os.environ.get('CLAUDE_CODE_SESSION_ID'))
    q = p.add_subparsers(dest='cmd', required=True)
    def add(n, *pos, **opt):
        x = q.add_parser(n, allow_abbrev=False); x.add_argument('--session', default=argparse.SUPPRESS)
        for y in pos: x.add_argument(y)
        for k, v in opt.items(): x.add_argument('--' + k.replace('_', '-'), **v)
    R = dict(required=True)
    add('open', 'run', title=R, log={}); add('task', 'id', title=R, target={}, checker={}, consumer={}, capacity={}, needs=dict(nargs='*'), optional=dict(metavar='REASON'))
    add('start', 'id', worker=R); add('return', 'id', result=R, check=R, file=dict(action='append')); add('accept', 'id', by=R, reason=R); add('reject', 'id', by=R, reason=R)
    add('lost', 'id', reason=R); add('join', 'id'); add('reopen', 'id', reason=R); add('andon', 'id', task=R, detail=R, **{'class': dict(required=True, dest='cls')}); add('andon-close', 'id', outcome=R)
    add('replace', 'id', into=dict(nargs='+', required=True), reason=R, by=R); add('wait', 'id', kind=dict(required=True, choices=['QUESTION', 'OUTSIDE', 'BLOCKER']), task=R, detail=R); add('wait-close', 'id')
    add('helper', 'id', purpose=dict(required=True, choices=['CHECK', 'AUDIT_STATE', 'SIDE']), reason=R); add('resume', helper=R, summary={})
    add('grant', 'id', action=dict(required=True, choices=['commit', 'push', 'merge', 'tag', 'publish', 'delete']), target=R, until=R, forbid=dict(action='store_true')); add('may', 'action', target=R)
    for n in ('pause', 'continue', 'close', 'status', 'export', 'verify', 'restore'): add(n)
    return p


def main(argv=None):
    for f in (sys.stdout, sys.stderr): f.reconfigure(encoding='utf-8')
    a = parser().parse_args(argv)
    if a.cmd not in ('verify', 'restore') and not a.session: print('REFUSED: --session is missing', file=sys.stderr); return 1
    try: print(json.dumps(do(a), ensure_ascii=False, indent=1)); return 0
    except Refused as e: print('REFUSED:', e, file=sys.stderr); return 1
    except FileNotFoundError: print('REFUSED: this project has no run. First: run.py open', file=sys.stderr); return 1
    except Broken as e: print('CANNOT CHECK:', e, file=sys.stderr); return 2


if __name__ == '__main__': sys.exit(main())
