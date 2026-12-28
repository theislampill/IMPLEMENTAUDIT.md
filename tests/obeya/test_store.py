"""The run store in Obeya. usage: python -X utf8 tests/obeya/test_store.py SCRATCH [name ...]"""
import hashlib, json, os, pathlib, sqlite3, subprocess, sys, time
HERE = pathlib.Path(__file__).resolve(); sys.path[:0] = [str(HERE.parents[1] / 'engine'), str(HERE.parents[2] / 'skills/implementaudit/scripts')]
import flow, obeya as o
from flow import P
SID = '11111111-2222-3333-4444-55555555555'


def make(b, n):
    """A run with a session id of the real shape, and the block writer."""
    d = b / f'p{n}'; d.mkdir(); return P(d, 'x', SID + str(n))


def say(p, text, at=None):
    block = '```ini\n' + text.replace(' ', '\n') + '\n```'
    r = dict(type='assistant', uuid=f'b{time.time_ns()}', isSidechain=False, timestamp=time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime(at or time.time())), message=dict(role='assistant', content=[dict(type='text', text=block)]))
    with open(p.log, 'a', encoding='utf-8', newline='') as h: h.write(json.dumps(r, separators=(',', ':')) + '\n')  # as the app writes it, without spaces


def look(p, w=110, h=60):
    os.environ['IA_DATA'] = p.env['IA_DATA']; th = o.Thread(p.log, 'claude'); th.read(); th.store = o.Store(th); th.store.check(time.time()); return th, '\n'.join(o.ANSI.sub('', x) for x in o.store_screen(th, w, h, time.time())[0])


def digest(p): return {str(f.relative_to(p.cwd)): (hashlib.sha256(f.read_bytes()).hexdigest(), f.stat().st_mtime_ns) for f in sorted(p.cwd.rglob('*')) if f.is_file()}


def c50_states(b):
    """every word of the store, tree, helpers, waits, Andon, owed audit-state, pause; the run folder stays byte-identical"""
    p = make(b, 1); p.open(); p.task('T1'); p.task('T2', '--parent', 'T1'); p.task('T3', '--parent', 'T2'); [p.task(t) for t in ('T4', 'T5', 'T6', 'T7')]
    p.finish('T3', 'a3'); p.work('T2', 'a2'); p.ok('accept', 'T2', '--by', 'governor', '--reason', 'fine work'); p.work('T4', 'a4'); p.agent('a5', 'Do task T5'); p.ok('start', 'T5', '--worker', 'a5'); p.work('T6', 'a6'); p.ok('reject', 'T6', '--by', 'governor', '--reason', 'not good')
    for n in (1, 2): p.agent(f'l{n}', 'Do task T7'); p.ok('start', 'T7', '--worker', f'l{n}'); p.end(f'l{n}'); p.ok('lost', 'T7', '--reason', 'no answer')
    p.ok('andon', 'N1', '--task', 'T6', '--class', 'plan', '--detail', 'odd result'); p.ok('wait', 'W1', '--kind', 'QUESTION', '--task', 'T7', '--detail', 'which colour'); p.compact(); p.hook('SessionStart', source='compact')
    was = digest(p); th, t = look(p); assert was == digest(p), 'the run folder changed'
    for x in ('OPEN R1: the trial', 'NOT STARTED T1', '└─ACCEPTED    T2', '  └─JOINED      T3', 'RETURNED    T4', 'RUNNING     T5 by a5', 'REJECTED    T6', 'LOST        T7 try 2', 'waits: W1 QUESTION for T7: which colour', 'Andon N1 on T6 (plan)', 'audit-state owed', '! Andon N1 on T6 is open and has no audit-andon helper', '! T7: its last two attempts', '! an audit-state is owed'): assert x in t, (x, t)
    say(p, 'CHILD_TASK=audit-state-1 STATUS=OPEN'); p.agent('h1', 'audit-andon for T6', done=True); p.ok('helper', 'h1', '--purpose', 'AUDIT_ANDON', '--reason', 'find the cause', '--andon', 'N1', '--task', 'T6'); t = look(p)[1]; assert 'no audit-andon' not in t and '! an audit-state' not in t and 'audit-andon helper h1' in t, t
    p.owner('pause'); p.hook('Stop'); th, t = look(p); assert 'PAUSED R1' in t; m = '\n'.join(o.ANSI.sub('', x) for x in o.screen(th, 110, 40, time.time())[0]); assert 'RUN R1 PAUSED' in m and 'key 4' in m and '1 LOST' in m, m


def c51_differ(b):
    """agreement, each kind of contradiction with both sides, and a block that is newer than the store"""
    p = make(b, 2); p.open(); [p.task(t) for t in ('T1', 'T2', 'T3')]; old = time.time() - 60
    say(p, 'CHILD_TASK=T1 STATUS=OPEN', old); p.work('T1', 'a1'); say(p, 'CHILD_TASK=T1 STATUS=RETURNED RESULT=FINAL ACCEPTED=NO JOINED=NO', old); assert '≠' not in look(p)[1]
    say(p, 'CHILD_TASK=T1 STATUS=RETURNED ACCEPTED=YES JOINED=YES', old); assert '≠ T1: block says JOINED, store says RETURNED' in look(p)[1]
    say(p, 'CHILD_TASK=T2 STATUS=OPEN', old); say(p, 'CHILD_TASK=T2 STATUS=RETURNED ACCEPTED=YES', old); assert '≠ T2: block says ACCEPTED, store says no attempt' in look(p)[1]
    p.finish('T3', 'a3'); say(p, 'CHILD_TASK=T3 STATUS=OPEN', old); say(p, 'CHILD_TASK=T3 STATUS=BLOCKED RESULT=BLOCKED', old); th, t = look(p); assert '≠ T3: block says BLOCKED, store says JOINED' in t, t; assert '3 differ' in o.ANSI.sub('', th.store.line(time.time()))
    p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); p.ok('join', 'T1'); assert 'T1: block' not in look(p)[1]; p.task('T4'); say(p, 'CHILD_TASK=T4 STATUS=OPEN', time.time() + 30); assert '? T4: block says OPEN, not in the store yet' in look(p)[1]


def c52_damage(b):
    """old copy, half-written, missing; database locked, damaged, missing, of another system: said, never repaired"""
    p = make(b, 3); p.open(); p.task('T1'); f = p.cwd / '.IMPLEMENTAUDIT/runs/R1/state.json'; old = f.read_bytes(); p.task('T2'); new = f.read_bytes(); assert 'this copy' not in look(p)[1]
    f.write_bytes(old); assert 'this copy is at event' in look(p)[1]; f.write_bytes(new); th = look(p)[0]; f.write_bytes(new[:200]); th.store.looked = 0; assert th.store.check(time.time()) and 'last good picture' in th.store.note and th.store.run; assert 'cannot be read' in look(p)[1]; f.unlink(); assert 'Run store not found' in look(p)[1]; f.write_bytes(new)
    con = sqlite3.connect(p.db, isolation_level=None); con.execute('begin exclusive'); assert 'locked now' in look(p)[1]; con.execute('rollback'); con.close(); good = p.db.read_bytes()
    x = bytearray(good); x[68:72] = (0x49410002 if os.name == 'nt' else 0x49410001).to_bytes(4, 'big'); p.db.write_bytes(x); assert 'other operating system' in look(p)[1]; p.db.write_bytes(b'broken'); assert 'damaged' in look(p)[1] and p.db.read_bytes() == b'broken'; p.db.unlink(); assert 'is not there' in look(p)[1] and not p.db.exists()


def c53_find(b):
    """found by the engine's note, else by the folder in the log; no run: the window is as before; hostile text stays text"""
    p = make(b, 4); p.open(); T = ('--target', 'the file', '--checker', 'read it', '--consumer', 'the owner', '--capacity', 'one', '--goal', 'the trial', '--reads-only'); evil = 'evil \x1b[2J\x07 title ' + 'long ' * 60; p.no('control characters', 'task', 'T1', '--title', evil, *T); p.ok('task', 'T1', '--title', 'plain title', *T)
    sys.path.insert(0, str(flow.HERE)); import store; w = store.Store(p.cwd)  # past the check of the command: Obeya must not rely on it
    with w.write(): t = dict(w.one("select * from tasks where id='T1'")); w.event('task_added', **dict(t, id='T2', title=evil))
    w.close(); p.ok('export'); assert 'evil' in look(p)[1]; raw = o.store_screen(look(p)[0], 80, 20, time.time())[0]; assert not any('\x1b[2J' in x or '\x07' in x for x in raw)
    for w, h in ((40, 10), (80, 24), (200, 60)): L = o.store_screen(look(p)[0], w, h, time.time())[0]; assert len(L) == h and all(o.wide(o.ANSI.sub('', x)) <= w for x in L), (w, h)
    import shutil; shutil.rmtree(p.base / 'data/linked'); assert 'not found' in look(p)[1]; p.rec(type='user', cwd=str(p.cwd / 'sub'), message=dict(role='user', content='hello there')); assert 'OPEN R1' in look(p)[1]
    q = make(b, 5); th, t = look(q); assert 'Run store not found' in t; m = o.screen(th, 100, 40, 1e9)[0]; del th.store; assert m == o.screen(th, 100, 40, 1e9)[0]


if __name__ == '__main__': flow.main({k: v for k, v in globals().items() if k[:1] == 'c' and k[1:3].isdigit()})
