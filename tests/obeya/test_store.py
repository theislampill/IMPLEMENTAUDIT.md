"""The run store in Obeya. usage: python -X utf8 tests/obeya/test_store.py SCRATCH [name ...]"""
import hashlib, json, os, pathlib, re, shutil, sqlite3, subprocess, sys, threading, time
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


ONE = threading.Lock()  # the tests share one environment


def look(p, w=110, h=60):
    with ONE: os.environ['IA_DATA'] = p.env['IA_DATA']; th = o.Thread(p.log, 'claude'); th.read(); th.store = o.Store(th); th.store.check(time.time())
    return th, '\n'.join(o.ANSI.sub('', x) for x in o.store_screen(th, w, h, time.time())[0])


def digest(p): return {str(f.relative_to(p.cwd)): (hashlib.sha256(f.read_bytes()).hexdigest(), f.stat().st_mtime_ns) for f in sorted(p.cwd.rglob('*')) if f.is_file()}


def c57_printed(b):
    """What the engine prints, Obeya understands: every printed block goes into the chat as it is; joined work, a second try, an Andon helper and a replaced task are read without a skipped or odd step"""
    p = make(b, 'a')
    def do(*a):
        out = p.ok(*a); show = out['show_in_chat_now']; assert show, a
        with open(p.log, 'a', encoding='utf-8', newline='') as h: h.write(json.dumps(dict(type='assistant', uuid=f'b{time.time_ns()}', isSidechain=False, timestamp=time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime()), message=dict(role='assistant', content=[dict(type='text', text=show)])), separators=(',', ':')) + '\n')
    def task(t): do('task', t, '--title', 'make ' + t, '--target', f'the file {t}.txt', '--checker', 'read it', '--consumer', 'the owner', '--capacity', 'one helper', '--goal', 'the trial', '--writes', t + '.txt')
    def work(t, w): p.agent(w, 'Do task ' + t, done=True); do('start', t, '--worker', w); p.file(t + '.txt', w); do('return', t, '--result', 'made it', '--check', 'looked', '--file', t + '.txt')
    p.open(); [task(t) for t in ('T1', 'T2', 'T3')]; work('T1', 'a1'); p.agent('k1', 'check T1', done=True, says='FAIL: too short'); do('reject', 'T1', '--by', 'k1', '--reason', 'too short'); work('T1', 'a2'); p.agent('k2', 'check T1', done=True); do('accept', 'T1', '--by', 'k2', '--reason', 'fine'); do('join', 'T1')
    p.agent('b1', 'Do task T2', done=True); do('start', 'T2', '--worker', 'b1'); do('lost', 'T2', '--reason', 'no answer'); do('andon', 'N1', '--task', 'T2', '--class', 'impossible-criterion', '--detail', 'cut badly'); p.agent('j1', 'audit-andon for N1', done=True, says='The cut is wrong')
    sub = pathlib.Path(p.log).with_suffix('') / 'subagents'; sub.mkdir(parents=True, exist_ok=True); (sub / 'agent-j1.jsonl').write_text('\n'.join(json.dumps(x) for x in (dict(message=dict(content=[dict(type='tool_use', id='u', name='Read', input=dict(file_path='/x/audit-andon/SKILL.md'))])), dict(message=dict(content=[dict(type='tool_result', tool_use_id='u', content='x')])))) + '\n', encoding='utf-8')
    do('helper', 'j1', '--purpose', 'AUDIT_ANDON', '--andon', 'N1', '--reason', 'find the cause'); p.agent('k3', 'check T2 replaced by T3', done=True); do('replace', 'T2', '--into', 'T3', '--reason', 'better cut', '--by', 'k3'); do('andon-close', 'N1', '--disposition', 'REPLACED', '--outcome', 'cut anew')
    th, _ = look(p); got = {f'{k.name}/{k.attempt}': (k.verdict, k.bad, bool(k.closed), k.clash) for k in th.tasks}
    assert got['T1/2'][:2] == ('joined', ''), got; assert got['N1/1'][0] == 'joined', got; assert [v for k, v in got.items() if k.startswith('T2')][-1][2], got; assert not any(v[3] or v[0] in ('wrong', 'gap') for v in got.values()), got


def c152_no_folder(b):
    """an open run whose folder is gone is still named; the ID of the Claude app is told apart from a session ID"""
    p = make(b, 'e'); p.open(); q = P(p.base.parent, 'x', SID + 'f'); q.ok('open', 'R2', '--title', 'the other', '--log', str(q.log)); t = look(p)[1]; assert 'R2 OPEN' in t, t; shutil.rmtree(p.cwd / '.IMPLEMENTAUDIT/runs/R2'); t = look(p)[1]; assert 'R2: its status.json is missing' in t, t
    r = subprocess.run([sys.executable, '-X', 'utf8', str(pathlib.Path(o.__file__)), 'local_01a20000-0000-7000-8000-0000000000aa', '--once'], capture_output=True, text=True, encoding='utf-8'); assert 'Claude app ID' in r.stdout + r.stderr, r


def c145_by_hook(b):
    """The agent shows no block, the Stop hook does: Obeya reads them from the app's own record of the hook"""
    p = make(b, 'hook'); p.open(); p.ok('task', 'T1', '--title', 'make T1', '--target', 'the file T1.txt', '--checker', 'read it', '--consumer', 'the owner', '--capacity', 'one helper', '--goal', 'the trial', '--writes', 'T1.txt'); p.agent('a1', 'Do task T1'); p.ok('start', 'T1', '--worker', 'a1')
    assert not o.Thread(p.log, 'claude').tasks; out = p.hook('Stop'); assert '```ini' in out['systemMessage']
    with open(p.log, 'a', encoding='utf-8', newline='') as h: h.write(json.dumps(dict(parentUuid=None, isSidechain=False, attachment=dict(type='hook_system_message', content=out['systemMessage'], hookName='Stop', toolUseID='t', hookEvent='Stop'), type='attachment', uuid='h1', timestamp=time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime())), separators=(',', ':')) + '\n')
    th = look(p)[0]; assert [k.name for k in th.tasks] == ['T1'], [k.name for k in th.tasks]


def c50_states(b):
    """every word of the store, tree, helpers, waits, Andon, owed audit-state, pause; the run folder stays byte-identical"""
    p = make(b, 1); p.open(); p.task('T1'); p.task('T2', '--parent', 'T1'); p.task('T3', '--parent', 'T2'); [p.task(t) for t in ('T4', 'T5', 'T6', 'T7')]
    p.finish('T3', 'a3'); p.work('T2', 'a2'); p.ok('accept', 'T2', '--by', 'governor', '--reason', 'fine work'); p.work('T4', 'a4'); p.agent('a5', 'Do task T5'); p.ok('start', 'T5', '--worker', 'a5'); p.work('T6', 'a6'); p.ok('reject', 'T6', '--by', 'governor', '--reason', 'not good')
    for n in (1, 2): p.agent(f'l{n}', 'Do task T7'); p.ok('start', 'T7', '--worker', f'l{n}'); p.end(f'l{n}'); p.ok('lost', 'T7', '--reason', 'no answer')
    p.ok('andon', 'N1', '--task', 'T6', '--class', 'impossible-criterion', '--detail', 'odd result'); p.ok('wait', 'W1', '--kind', 'QUESTION', '--task', 'T7', '--detail', 'which colour'); p.compact(); p.hook('SessionStart', source='compact')
    was = digest(p); th, t = look(p); assert was == digest(p), 'the run folder changed'
    for x in ('OPEN R1: the trial', 'NOT STARTED T1', '└─ACCEPTED    T2', '  └─JOINED      T3', 'RETURNED    T4', 'RUNNING     T5 by a5', 'REJECTED    T6', 'LOST        T7 try 2', '1 of 7 required tasks joined', 'WAITS ON YOU 1', 'T7: QUESTION which colour', 'NEEDS A LOOK 2', 'Andon N1 (impossible-criterion) is open, find the cause', 'audit-state after the compaction', 'T6: is stopped by Andon N1', 'T5: attempt 1 by a5 is under way', 'T2: join the accepted attempt 1', 'T4: check the return'): assert x in t, (x, t)
    order = [t.index(x) for x in ('WAITS ON YOU', 'NEEDS A LOOK', 'RUNNING 1', 'CAN GO ON NOW', 'BLOCKED BY', 'ALL TASKS')]; assert order == sorted(order), t
    say(p, 'CHILD_TASK=audit-state-1 STATUS=OPEN'); p.agent('h1', 'audit-andon for N1', done=True); p.ok('helper', 'h1', '--purpose', 'AUDIT_ANDON', '--reason', 'find the cause', '--andon', 'N1', '--task', 'T6'); t = look(p)[1]; assert 'find the cause' not in t and 'repair or replace the task, then andon-close' in t and 'is stopped' not in t and 'audit-andon helper h1' in t, t
    th = look(p)[0]; th.ids['w'] = 'a5'; th.ended['w', 1] = time.time() + 5; assert any('by a5 is under way, and has ended since' in x for _, _, y in th.store.board() for x in y)
    p.owner('pause'); p.hook('Stop'); th, t = look(p); assert 'PAUSED R1' in t; m = '\n'.join(o.ANSI.sub('', x) for x in o.screen(th, 110, 40, time.time())[0]); assert 'RUN R1 PAUSED' in m and 'key 4' in m and '1 of 7 joined, 1 waits on you' in m, m


def c58_answer(b):
    """the first screen is the engine's answer: gone or broken it is said, the stored tasks stay; another run in the project is no reason to call this copy old; one that is finished says what is next"""
    p = make(b, 6); p.open(); p.task('T1'); p.finish('T1', 'a1'); f = p.cwd / '.IMPLEMENTAUDIT/runs/R1/status.json'; good = f.read_bytes(); t = look(p)[1]; assert 'all required work is joined: the finished work needs a last independent review' in t and '1 of 1 required' in t, t
    for x in (b'{', b'[]', b'{"run":"R1"}', good.replace(b'"entries": [', b'"entries": [7,')): f.write_bytes(x); t = look(p)[1]; assert 'cannot be read' in t and 'JOINED      T1' in t.replace('DONE        T1', 'JOINED      T1') and 'CAN GO ON' not in t, (x, t)
    f.unlink(); assert 'status.json, the answer of the engine, is missing' in look(p)[1]; f.write_bytes(good); q = P(p.base.parent, 'x', SID + 'b'); q.ok('open', 'R2', '--title', 'another one', '--log', str(q.log)); q.task('U1'); t = look(p)[1]; assert 'this copy' not in t and 'R1' in t, t


def c59_project(b):
    """all runs of the project and its message board on every screen: open, closed, behind and broken ones, also for a thread without a run; broken, locked or foreign boards give a note and hold nothing up"""
    from more_cases import told
    p = make(b, 7); p.open(); p.task('T1'); q = P(p.base.parent, 'x', SID + 'c'); q.ok('open', 'R2', '--title', 'the other', '--log', str(q.log)); q.task('U1'); q.ok('wait', 'W1', '--task', 'U1', '--kind', 'QUESTION', '--detail', 'red or blue'); t = look(p)[1]
    assert 'OTHER RUNS' in t and 'R2 OPEN  0 of 1 required' in t and '1 waits on you' in t and 'MESSAGE BOARD' not in t and 'R1 OPEN' not in t, t
    root = p.cwd / '.IMPLEMENTAUDIT'; f = root / 'runs/R2/status.json'; old = f.read_bytes(); q.task('U2'); f.write_bytes(old); assert 'behind, ' in look(p)[1]; f.write_bytes(re.sub(rb'"last": ?"[0-9a-f]+"', b'"last": "' + b'0' * 64 + b'"', old)); assert 'does not belong to this state' in look(p)[1]; f.write_bytes(b'{'); assert 'R2: its status.json is missing or cannot be read' in look(p)[1]; f.write_bytes(old.replace(b'"OPEN"', b'"CLOSED"', 1)); assert '1 closed' in look(p)[1]
    told(p, 'anna', 'post', '--kind', 'QUESTION', '--subject', 'which \u202eport', '--body', 'x', '--about', 'task:R1/T1'); told(p, 'ben', 'post', '--kind', 'REQUEST', '--subject', 'look at R2', '--body', 'x', '--about', 'run:R2'); told(p, 'ben', 'post', '--kind', 'NOTE', '--subject', 'just so', '--body', 'x', '--about', 'run:R1')
    th, t = look(p); assert '2 unanswered, 1 of them about this run, 3 messages' in t, t
    def view(wide, asked): s = th.store; s.wide_, s.asked = wide, asked; s.around(); return '\n'.join(o.ANSI.sub('', x) for x in o.store_screen(th, 110, 60, time.time(), talk=True)[0])
    assert [sum(x in view(*w) for x in ('which', 'look at R2', 'just so')) for w in ((0, 1), (1, 1), (0, 0), (1, 0))] == [1, 2, 2, 3] and 'no permission' in view(0, 1) and '\u202e' not in view(1, 0)
    import sqlite3 as q3; c = q3.connect(root / 'board.db'); c.execute('drop trigger m_keep1'); c.execute("update message set at='not-a-date' where id=3"); c.commit(); c.close(); x = view(1, 0); assert 'its time is damaged' in x and 'look at R2' in x
    log = p.base / (SID + 'd.jsonl'); log.write_text(json.dumps(dict(type='user', uuid='u', isSidechain=False, cwd=str(p.cwd), message=dict(role='user', content='hi'))) + '\n', encoding='utf-8')
    class Q: pass
    z = Q(); z.log, z.env = log, p.env; t = look(z)[1]; assert 'R1 OPEN' in t and '2 unanswered' in t and 'about this run' not in t, t
    r = root / 'run.db'; good = r.read_bytes(); r.write_bytes(good[:68] + (0x49410003).to_bytes(4, 'big') + good[72:]); t = look(z)[1]; assert 'belongs to the other operating system' in t and 'R1 OPEN' in t, t; r.write_bytes(good)
    db = root / 'board.db'; c = q3.connect(db, isolation_level=None); c.execute('begin exclusive'); at = time.time(); t = look(p)[1]; assert 'locked' in t and 'R1' in t and time.time() - at < 3, t; c.execute('rollback'); c.close(); db.write_bytes(b'nonsense' * 50); assert 'damaged' in look(p)[1]


def c51_differ(b):
    """agreement, each kind of contradiction with both sides, and a block that is newer than the store"""
    p = make(b, 2); p.open(); [p.task(t) for t in ('T1', 'T2', 'T3')]; old = time.time() - 60
    say(p, 'CHILD_TASK=T1 STATUS=OPEN', old); p.work('T1', 'a1'); say(p, 'CHILD_TASK=T1 STATUS=RETURNED RESULT=FINAL ACCEPTED=NO JOINED=NO', old); assert '≠' not in look(p)[1]
    say(p, 'CHILD_TASK=T1 STATUS=RETURNED ACCEPTED=YES JOINED=YES', old); assert '≠ T1: block says JOINED, store says RETURNED' in look(p)[1]
    say(p, 'CHILD_TASK=T2 STATUS=OPEN', old); say(p, 'CHILD_TASK=T2 STATUS=RETURNED ACCEPTED=YES', old); assert '≠ T2: block says ACCEPTED, store says no attempt' in look(p)[1]
    p.finish('T3', 'a3'); say(p, 'CHILD_TASK=T3 STATUS=OPEN', old); say(p, 'CHILD_TASK=T3 STATUS=BLOCKED RESULT=BLOCKED', old); th, t = look(p); assert '≠ T3: block says BLOCKED, store says JOINED' in t, t; assert '3 differ' in o.ANSI.sub('', th.store.line(time.time()))
    p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); p.ok('join', 'T1'); assert 'T1: block' not in look(p)[1]; p.task('T4'); say(p, 'CHILD_TASK=T4 STATUS=RUNNING ATTEMPT=1', time.time() + 30); assert '? T4: block says OPEN, not in the store yet' in look(p)[1]


def c52_damage(b):
    """old copy, half-written, missing; database locked, damaged, missing, of another system: said, never repaired"""
    p = make(b, 3); p.open(); p.task('T1'); f = p.cwd / '.IMPLEMENTAUDIT/runs/R1/state.json'; old = f.read_bytes(); p.task('T2'); new = f.read_bytes(); assert 'this copy' not in look(p)[1]
    f.write_bytes(old); assert 'this copy is behind: ' in look(p)[1]; f.write_bytes(new); th = look(p)[0]; f.write_bytes(new[:200]); th.store.looked = 0; assert th.store.check(time.time()) and 'last good picture' in th.store.note and th.store.run; assert 'cannot be read' in look(p)[1]; f.unlink(); assert 'Run store not found' in look(p)[1]; f.write_bytes(new)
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


def c54_audit(b):
    """O01 O03: the audit-state helper is known by the field for the chosen skill; a block that says joined about outdated work is named; a takeover is named"""
    p = make(b, 7); p.open(); p.task('T1'); p.task('T2', '--needs', 'T1'); p.finish('T1', 'a1'); p.finish('T2', 'a2'); old = time.time() - 60; say(p, 'CHILD_TASK=T2 STATUS=OPEN', old); say(p, 'CHILD_TASK=T2 STATUS=RETURNED ACCEPTED=YES JOINED=YES', old); assert '≠' not in look(p)[1]
    p.ok('reopen', 'T1', '--reason', 'found a fault'); assert '≠ T2: block says JOINED, store says OUTDATED' in look(p)[1]; p.compact(); p.hook('SessionStart', source='compact'); m = 'audit-state after the compaction'; assert m in look(p)[1]
    say(p, 'CHILD_TASK=post_compaction_capture CHILD_TASK_KIND=GOVERNED_CHILD_SKILL CHILD_SKILL_SELECTED=audit-state STATUS=OPEN'); p.agent('s1', 'audit-state for R1', done=True, says='T1 is open again, T2 is outdated and waits for T1'); p.looked('s1'); p.ok('resume', '--helper', 's1'); assert m not in look(p)[1]; assert 'taken over' not in look(p)[1]
    P(p.base.parent, 'x', SID + '9').takeover(); th = look(p)[0]; assert 'taken over by session 11111111' in '\n'.join(o.ANSI.sub('', x) for x in o.screen(th, 160, 40, time.time())[0])


def c56_replaced(b):
    """S03: a task that was replaced before anyone began it is no contradiction to its old block; so is one that was only admitted; one that its block calls running and nobody began is"""
    p = make(b, 9); p.open(); p.task('T1'); p.task('T2'); p.task('T9'); old = time.time() - 60; say(p, 'CHILD_TASK=T1 STATUS=OPEN', old); say(p, 'CHILD_TASK=T9 STATUS=OPEN', old); say(p, 'CHILD_TASK=T8 STATUS=OPEN', old); p.task('T8'); say(p, 'CHILD_TASK=T9 STATUS=RUNNING ATTEMPT=1 WORKER_TASK=a9', old); p.ok('andon', 'N1', '--task', 'T1', '--class', 'impossible-criterion', '--detail', 'the wrong task'); p.agent('k1', 'check T1: is it covered by T2', done=True); p.ok('replace', 'T1', '--into', 'T2', '--by', 'k1', '--reason', 'T2 does it all'); t = look(p)[1]
    assert 'T1: block' not in t and 'T8: block' not in t and 'T9: block says OPEN, store says no attempt' in t, t


def c55_shape(b):
    """O02 O04: a state.json with any part missing or of another type, a link, a pipe or a folder in its place: said, no crash, nothing foreign shown, no waiting"""
    p = make(b, 8); p.open(); p.task('T1'); p.finish('T1', 'a1'); f = p.cwd / '.IMPLEMENTAUDIT/runs/R1/state.json'; good = json.loads(f.read_text(encoding='utf-8')); m = 'cannot be read'
    for k in good:
        for v in (None, 7, [7], [{}]): d = dict(good); d[k] = v; f.write_text(json.dumps(d), encoding='utf-8'); look(p)
        d = dict(good); del d[k]; f.write_text(json.dumps(d), encoding='utf-8'); look(p)
    for k in ('last', 'tasks', 'attempts', 'andon', 'waits', 'helpers', 'compactions'): d = dict(good); del d[k]; f.write_text(json.dumps(d), encoding='utf-8'); assert m in look(p)[0].store.note, k
    f.unlink(); f.mkdir(); assert 'no plain file' in look(p)[0].store.note; f.rmdir(); text = json.dumps(good); f.write_text(text, encoding='utf-8'); assert not look(p)[0].store.note
    if os.name == 'nt':
        r = f.parent; r.rename(p.base / 'away'); subprocess.run(['cmd', '/c', 'mklink', '/J', str(r), str(p.base / 'away')], check=True, capture_output=True); assert 'no plain file' in look(p)[0].store.note
    else:
        g = p.base / 'away.json'; f.rename(g); f.symlink_to(g); assert 'no plain file' in look(p)[0].store.note; f.unlink(); os.mkfifo(f); assert 'no plain file' in look(p)[0].store.note; f.unlink(); f.write_text(text, encoding='utf-8'); p.db.rename(p.base / 'away.db'); os.mkfifo(p.db); assert 'it is not opened' in look(p)[0].store.note


def c60_worktree(b):
    """a thread that works in a linked worktree finds the run in the main folder, also without the engine's own note about the session"""
   
    p = P(b, 'c58'); g = lambda *a: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', *a], cwd=p.cwd, check=True, capture_output=True); g('init', '-q'); p.file('a'); g('add', '.'); g('commit', '-qm', 'x'); g('worktree', 'add', '-q', '../wt')
    q = P(b, 'c58', cwd=p.base / 'wt'); q.open(); q.task('T1'); shutil.rmtree(pathlib.Path(q.env['IA_DATA']) / 'linked'); q.rec(type='user', cwd=str(q.cwd / 'sub'), message=dict(role='user', content='go on'))
    (p.base / '.IMPLEMENTAUDIT/runs').mkdir(parents=True)  # a foreign one higher up
    th, page = look(q); assert th.store.root and pathlib.Path(th.store.root).resolve() == p.cwd.resolve(), th.store.root; assert 'T1' in page, page
    s = p.cwd / 'sub'; s.mkdir(); (s / '.git').write_text('gitdir: ../.git/modules/sub\n'); q.rec(type='user', cwd=str(s), message=dict(role='user', content='go on')); th, page = look(q); assert pathlib.Path(th.store.root).resolve() == p.cwd.resolve(), th.store.root  # a submodule


if __name__ == '__main__': flow.main({k: v for k, v in globals().items() if k[:1] == 'c' and k[1:3].isdigit()})
