"""The conditions of JOINT.md section C with made-up app logs. Real commands and hooks, each as its own process.
usage: python -X utf8 tests/flow.py SCRATCH [name ...]"""
import concurrent.futures, hashlib, json, os, pathlib, shutil, sqlite3, subprocess, sys, time, traceback, uuid, tempfile
HERE = pathlib.Path(__file__).resolve().parents[2] / 'skills/implementaudit/scripts/engine'


class P:
    def __init__(self, base, name, sid='S1', cwd=None):
        self.base = base / name; self.cwd = pathlib.Path(cwd) if cwd else self.base / 'project'; self.cwd.mkdir(parents=True, exist_ok=True)
        self.sid = sid; self.log = self.base / f'{sid}.jsonl'; self.env = dict(os.environ, IA_DATA=str(self.base / 'data'), IA_WAIT='1', PYTHONDONTWRITEBYTECODE='1')
        for k in ('IA_SESSION', 'CLAUDE_CODE_SESSION_ID', 'IA_PLACE'): self.env.pop(k, None)
        if not self.log.exists(): self.owner('Please do the work')

    def rec(self, **r):
        with open(self.log, 'a', encoding='utf-8') as h: h.write(json.dumps(dict(uuid=str(uuid.uuid4()), isSidechain=False, version='2.1.353', **r)) + '\n')

    def owner(self, t): self.rec(type='user', message=dict(role='user', content=t), origin=dict(kind='human'))

    def queued(self, t, **o): self.rec(type='attachment', attachment=dict(type='queued_command', prompt=t, commandMode='prompt', **{'origin': dict(kind='human'), **o}))

    def compact(self): self.rec(type='system', subtype='compact_boundary', content='Conversation compacted')

    def agent(self, aid, order, done=False, says='PASS: looked at it'):
        c = 'toolu_' + aid
        self.rec(type='assistant', message=dict(role='assistant', content=[dict(type='tool_use', id=c, name='Agent', input=dict(description='x', prompt=order))]))
        self.rec(type='user', message=dict(role='user', content=[dict(type='tool_result', tool_use_id=c, content='ok')]), toolUseResult=dict(isAsync=True, status='async_launched', agentId=aid))
        if done: self.end(aid, says)

    def end(self, aid, says='PASS: looked at it', status='completed'): self.rec(type='user', origin=dict(kind='task-notification'), message=dict(role='user', content=f'<task-notification>\n<task-id>{aid}</task-id>\n<status>{status}</status>\n<result>{says}</result>\n</task-notification>'))

    def saw(self, aid, text):
        f = self.log.with_suffix('') / 'subagents' / f'agent-{aid}.jsonl'; f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(dict(type='user', message=dict(role='user', content=[dict(type='tool_result', content=text)]))) + '\n', encoding='utf-8')

    def looked(self, aid): self.saw(aid, self.raw('status').stdout)  # what every real helper leaves behind

    def raw(self, *a, **env):
        if a[0] == 'return' and '--exit' not in a: a += ('--exit', 'none')
        if a[0] == 'effect-end' and '--exit' not in a and 'DONE' in a and not getattr(self, 'plain', False): a += ('--exit', '0')
        r = self.run(*a, **env); self.more = getattr(self, 'more', 0) + 1; h = f'auto{self.sid}{self.more}'  # what the engine asks for before it says yes is done here, unless a test looks at just that
        if getattr(self, 'plain', False) or not r.returncode: return r
        if a[0] in ('grant', 'replace', 'handoff', 'item-close', 'revoke') and 'a fresh helper reads the words' in r.stderr: self.agent(h, r.stderr.split('Its order:\n')[1], done=True); return self.run(*a, '--by', h, **env)
        if a[0] == 'start' and 'If the cause is clear, say it' in r.stderr: return self.run(*a, '--class', 'slip ' + h, '--because', 'a slip, done again with care', **env)
        if a[0] == 'andon-close' and 'nobody has looked for the cause' in r.stderr: self.agent(h, f'audit-andon for {a[1]}: what happened', done=True, says='The cause is the order'); x = self.run('helper', h, '--purpose', 'AUDIT_ANDON', '--andon', a[1], '--reason', 'looked for the cause'); assert not x.returncode, x.stderr; return self.run(*a, **env)
        return r

    def run(self, *a, **env):
        if hasattr(self, 'generation') and a[0] != 'open' and '--generation' not in a: a += ('--generation', str(self.generation))
        return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'run.py'), '--cwd', str(self.cwd), '--session', self.sid, *a], capture_output=True, text=True, encoding='utf-8', env=dict(self.env, **env), timeout=50)

    def ok(self, *a):
        r = self.raw(*a); assert r.returncode == 0, f'{a}: {r.stderr or r.stdout}'; return json.loads(r.stdout)

    def no(self, word, *a, code=1):
        r = self.raw(*a); assert r.returncode == code and word.casefold() in r.stderr.casefold(), f'expected refusal "{word}" for {a}, got rc={r.returncode} {r.stderr or r.stdout}'; return r.stderr

    def hook(self, name, sid=None, **x):
        if hasattr(self, 'generation'): x.setdefault('generation', self.generation)
        i = dict(session_id=sid or self.sid, transcript_path=str(self.log), cwd=str(self.cwd), hook_event_name=name, **x)
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'hooks.py')], input=json.dumps(i), capture_output=True, text=True, encoding='utf-8', env=self.env, timeout=50)
        assert r.returncode == 0, r.stderr; return json.loads(r.stdout) if r.stdout.strip() else None

    def blocked(self, word):
        o = self.hook('Stop'); assert o and o.get('decision') == 'block' and word.casefold() in o['reason'].casefold(), f'expected a refused stop with "{word}", got {o}'

    def free(self, word=None):
        o = self.hook('Stop'); assert not (o and o.get('decision')) and (word is None or word.casefold() in (o or {}).get('systemMessage', '').casefold()), f'expected a free stop with "{word}", got {o}'

    def file(self, n, t='x'): p = self.cwd / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, encoding='utf-8'); return n

    def open(self, run='R1'): return self.ok('open', run, '--title', 'the trial', '--log', str(self.log))

    def takeover(self, run='R1'):
        out = self.ok('open', run, '--title', 'the trial', '--log', str(self.log), '--force-takeover', 'old session ended')
        self.generation = out['generation']
        return out

    def task(self, i, *a): return self.ok('task', i, '--title', 'work on ' + i, '--target', i + '.txt', '--checker', 'read the file', '--consumer', 'the owner', '--capacity', 'one helper', *([] if '--goal' in a else ['--goal', 'the trial']), *([] if '--writes' in a or '--reads-only' in a else ['--writes', i + '.txt']), *a)

    def work(self, i, aid, check='test -f README', file=None, same_file=None):
        self.agent(aid, f'Do task {i}: write the file'); self.ok('start', i, '--worker', aid); self.end(aid)
        return self.ok('return', i, '--result', 'the file is written', '--check', check, '--file', self.file(file or i + '.txt'), *(['--same-file', same_file] if same_file else []))

    def finish(self, i, aid, **k): self.work(i, aid, **k); self.ok('accept', i, '--by', 'governor', '--reason', 'read it, the content is right'); self.ok('join', i)

    def review(self, aid, says='PASS: looked at every file', kind='AUDIT', *a):
        c = sqlite3.connect(self.db); run = c.execute('select run from sessions where session=?', (self.sid,)).fetchone()[0]; n = c.execute('select count(*) from rounds where run=? and kind=?', (run, kind.upper())).fetchone()[0]
        sys.path.insert(0, str(HERE)); import records, types; q = types.SimpleNamespace(id=run, s=types.SimpleNamespace(root=self.cwd, all=lambda s, *a: c.execute(s, a).fetchall())); c.row_factory = sqlite3.Row; order = f'{kind.lower()} round {n + 1} of {run} version {records.pin(q, "PLAN" if kind.upper() == "PLAN" else "AUDIT")}'; f = c.execute("select no,verdict from rounds where run=? and kind=? and verdict<>'NONVERDICT' order by no desc limit 1", (run, kind.upper())).fetchone(); order += f' after FAIL {f[0]}' if f and f[1] == 'FAIL' and kind.upper() != 'PLAN' else ''; c.close(); self.agent(aid, order, done=True, says=says); return order

    def shut(self):
        """Closes, with the last review where the engine asks for one."""
        r = self.raw('close')
        if r.returncode and 'stays open. the finished work needs a last' in r.stdout + r.stderr and ' | ' not in r.stdout + r.stderr: self.last = getattr(self, 'last', 0) + 1; h = f'last{self.sid}{self.last}'; self.review(h); self.ok('round', 'AUDIT', '--by', h)
        elif not r.returncode: return json.loads(r.stdout)
        return self.ok('close')

    @property
    def db(self): return self.cwd / '.IMPLEMENTAUDIT' / 'run.db'


def link(real, name):
    if os.name == 'nt': subprocess.run(['cmd', '/c', 'mklink', '/J', str(name), str(real)], check=True, capture_output=True)
    else: name.symlink_to(real, target_is_directory=True)


def c01_flow(b):
    """1, 3, 12: three tasks, a rejection, a loss, a replacement, admission, lazy stop, close"""
    p = P(b, 'c01'); p.open()
    p.no('--checker is missing', 'task', 'T0', '--title', 'a thing', '--target', 'x.txt', '--consumer', 'owner', '--capacity', 'one', '--goal', 'the trial', '--reads-only')
    p.no('says nothing', 'task', 'T0', '--title', 'a thing', '--target', 'x.txt', '--checker', 'TODO', '--consumer', 'owner', '--capacity', 'one', '--goal', 'the trial', '--reads-only')
    p.task('T1'); p.task('T2'); p.task('T3', '--needs', 'T1', 'T2'); p.blocked('T1: start')
    p.no('needs T1', 'start', 'T3', '--worker', 'governor')
    p.work('T1', 'a1'); p.no('own work', 'accept', 'T1', '--by', 'a1', '--reason', 'looks right to me'); p.ok('reject', 'T1', '--by', 'governor', '--reason', 'the second line is wrong'); p.blocked('T1: try again')
    p.finish('T1', 'a2', same_file='reran the check on the same file')
    p.agent('a3', 'Do task T2 now'); p.ok('start', 'T2', '--worker', 'a3'); p.free('a3 is under way'); p.end('a3'); p.blocked('has ended'); p.ok('lost', 'T2', '--reason', 'ended without a file')
    p.ok('andon', 'AN1', '--task', 'T2', '--class', 'impossible-criterion', '--detail', 'the task is two tasks'); p.task('T4'); p.task('T5'); p.agent('k0', 'check T2: is it wrong?', done=True); p.no('does not name T4, T5', 'replace', 'T2', '--into', 'T4', 'T5', '--reason', 'one file per task', '--by', 'k0'); p.no('already served', 'replace', 'T2', '--into', 'T4', 'T5', '--reason', 'one file per task', '--by', 'a3'); p.ok('helper', 'k0', '--purpose', 'CHECK', '--reason', 'asked too little')
    p.agent('kf', 'check T2 into T4 and T5', done=True, says='FAIL: T5 is missing a part'); p.no('does not begin with PASS', 'replace', 'T2', '--into', 'T4', 'T5', '--reason', 'one file per task', '--by', 'kf'); p.ok('helper', 'kf', '--purpose', 'CHECK', '--reason', 'said no'); p.agent('kz', 'check T2: do T4 and T5 cover it?', done=True); p.no('said FAIL about replacing T2', 'replace', 'T2', '--into', 'T4', 'T5', '--reason', 'one file per task', '--by', 'kz'); p.ok('helper', 'kz', '--purpose', 'SIDE', '--reason', 'asked once more'); p.task('T9'); p.agent('k1', 'check T2: do T4, T5 and T9 cover it?', done=True)
    p.ok('replace', 'T2', '--into', 'T4', 'T5', 'T9', '--reason', 'one file per task', '--by', 'k1')
    v = p.ok('status'); assert any('T3: needs' in x and 'T4' in x for x in v['blocked']), v
    p.no('is REPLACED', 'start', 'T2', '--worker', 'governor'); p.no('only out of an open Andon', 'replace', 'T3', '--into', 'T4', '--reason', 'better plan', '--by', 'k1')
    p.no('was replaced', 'task', 'T6', '--title', 'late one', '--target', 'x.txt', '--checker', 'read it', '--consumer', 'owner', '--capacity', 'one', '--goal', 'the trial', '--reads-only', '--needs', 'T2')
    p.work('T4', 'a4'); p.agent('n4', 'check T4', done=True, says='FAIL: half of it'); p.no('said FAIL about attempt 1 of T4', 'accept', 'T4', '--by', 'governor', '--reason', 'I think it is fine'); p.ok('reject', 'T4', '--by', 'n4', '--reason', 'half of it'); p.finish('T4', 'a4b', same_file='reran the check on the same file'); p.finish('T9', 'a9'); p.finish('T5', 'a5')
    v = p.ok('status'); assert any('AN1' in x for x in v['ready']), v
    p.ok('andon-close', 'AN1', '--disposition', 'REPLACED', '--outcome', 'T4 and T5 took over')
    v = p.ok('status'); assert any(x.startswith('T3: start') for x in v['ready']), v
    p.no('stays open', 'close'); p.finish('T3', 'a6'); p.blocked('last independent review'); p.no('last independent review', 'close'); p.review('rv'); p.ok('round', 'AUDIT', '--by', 'rv'); p.blocked('Finish with'); p.shut(); p.free(); p.ok('verify')


def c02_compaction(b):
    """2, 3: a running helper goes on; a missed SessionStart is found by Stop; thin audit-state"""
    p = P(b, 'c02'); p.open(); p.task('T1'); p.task('T2', '--needs', 'T1'); p.agent('a1', 'Do task T1'); p.ok('start', 'T1', '--worker', 'a1'); p.compact()
    o = p.hook('SessionStart', source='compact'); assert 'audit-state for R1' in o['hookSpecificOutput']['additionalContext']
    assert p.ok('status')['running'], 'the helper was touched'; p.blocked('audit-state')
    p.no('fresh helper', 'resume', '--helper', 'governor', '--summary', 'T1 T2'); p.agent('s0', 'audit-state for R10: read the state'); p.blocked('audit-state'); p.ok('helper', 's0', '--purpose', 'SIDE', '--reason', 'wrong run'); p.agent('s1', 'audit-state for R1: read the state'); p.free('join its answer'); p.no('not returned', 'resume', '--helper', 's1'); p.end('s1', 'T1 runs, all fine'); p.blocked('audit-state')
    p.no('no log of its own', 'resume', '--helper', 's1'); p.looked('s1'); p.no('does not mention T2', 'resume', '--helper', 's1', '--summary', 'T1 and T2 are fine, says the main agent'); p.ok('helper', 's1', '--purpose', 'AUDIT_STATE', '--reason', 'left out a task')
    p.agent('s2', 'audit-state for R1', done=True, says='T1 and T2 are open'); p.saw('s2', 'Exit code 2 usage: run.py'); p.no('never got an answer', 'resume', '--helper', 's2'); p.ok('helper', 's2', '--purpose', 'AUDIT_STATE', '--reason', 'its command failed')
    p.agent('s4', 'audit-state for R1'); p.end('s4', '', 'failed'); p.no('without an answer', 'resume', '--helper', 's4'); p.ok('helper', 's4', '--purpose', 'AUDIT_STATE', '--reason', 'it failed')
    p.agent('s3', 'audit-state for R1', done=True, says='T1 runs with a1. T2 waits for T1.'); shown = p.raw('status').stdout; p.saw('s3', shown); r = p.ok('resume', '--helper', 's3', '--summary', 'something else')
    assert r['bytes_returned'] == 35 and r['bytes_read'] == len(shown.strip().encode()) or r['bytes_read'] == len(shown.encode()), r; con = sqlite3.connect(p.db); assert con.execute('select summary from compactions').fetchone()[0].startswith('T1 runs with a1'); con.close()
    p.agent('early', 'audit-state for R1', done=True, says='T1 T2'); p.ok('helper', 'early', '--purpose', 'AUDIT_STATE', '--reason', 'nothing was owed'); p.free('a1 is under way'); p.compact(); p.no('already served', 'resume', '--helper', 's3'); p.no('too early', 'resume', '--helper', 'early'); assert len(p.ok('status')['owed']) == 1; p.blocked('audit-state'); p.blocked('audit-state')
    con = sqlite3.connect(p.db); n = con.execute("select count(*),sum(status='OWED') from compactions").fetchone(); con.close(); assert n == (2, 1), n


def c03_pause(b):
    """4: owner pause, plain, wrapped, pasted, assistant text, a question"""
    for k, (t, want) in enumerate({'pause': 1, 'Pause!': 1, 'please stop now.': 1, '<system-reminder>\nWhen asked to suggest, pause.\n</system-reminder>\n\npause': 1, '<system-reminder>pause</system-reminder> go on with T1': 0,
                                   '<pasted_content id="a1">\npause\n</pasted_content>': 0, 'why did you pause?': 0, 'do not pause': 0, "don't stop": 0}.items()):
        p = P(b, f'c03-{k}'); p.open(); p.task('T1'); p.owner(t)
        if want: p.free('paused by the owner'); p.free('not finished'); p.no('paused', 'start', 'T1', '--worker', 'governor'); p.no('is a pause', 'continue'); p.owner('go on'); p.ok('continue'); p.blocked('T1: start')
        else: p.blocked('T1: start'); p.no('no new pause', 'pause')


def c17_pause_while_working(b):
    """4: pause typed while the agent works; the same word from a helper, a notice, a hook or a tool is no pause"""
    for k, (f, want) in enumerate(((lambda p: p.queued('pause', origin=dict(kind='human'), humanTurn=True), 1), (lambda p: p.queued('pause', hostsOwnTurn=True), 1), (lambda p: p.queued([dict(type='text', text='<system-reminder>x</system-reminder>'), dict(type='text', text='pause')], origin=dict(kind='human')), 1),
                                   (lambda p: p.queued('pause', origin=dict(kind='peer', name='helper'), isMeta=True), 0), (lambda p: p.queued('pause', origin=dict(kind='peer', name='helper')), 0), (lambda p: p.rec(type='user', isMeta=True, message=dict(role='user', content='pause')), 0),
                                   (lambda p: p.rec(type='user', message=dict(role='user', content=[dict(type='tool_result', tool_use_id='t', content='pause')]), toolUseResult='pause'), 0), (lambda p: p.rec(type='assistant', message=dict(role='assistant', content=[dict(type='text', text='pause')])), 0),
                                   (lambda p: p.rec(type='attachment', attachment=dict(type='queued_command', commandMode='task-notification', prompt='pause', origin=dict(kind='task-notification'))), 0))):
        p = P(b, f'c17-{k}'); p.open(); p.task('T1'); f(p)
        if want: p.rec(type='user', message=dict(role='user', content=[dict(type='tool_result', tool_use_id='t', content='x')]), toolUseResult={}); p.free('paused by the owner')
        else: p.blocked('T1: start')


def c04_identity(b):
    """5: unrecorded helper, made-up helper, second name"""
    p = P(b, 'c04'); p.open(); p.task('T1'); p.agent('ghost', 'look around'); p.blocked('ghost'); p.end('ghost'); p.ok('helper', 'ghost', '--purpose', 'SIDE', '--reason', 'read the docs only')
    p.no('no helper nobody', 'start', 'T1', '--worker', 'nobody'); p.no('was not started for this', 'start', 'T1', '--worker', 'ghost'); p.no('no helper nobody', 'helper', 'nobody', '--purpose', 'SIDE', '--reason', 'made up')
    p.ok('start', 'T1', '--worker', 'governor'); p.blocked('governor is under way'); p.ok('return', 'T1', '--result', 'written', '--check', 'read it', '--file', p.file('T1.txt'))
    p.no('own work', 'accept', 'T1', '--by', 'governor', '--reason', 'fine by me'); p.no('no helper checker2', 'accept', 'T1', '--by', 'checker2', '--reason', 'fine by me'); p.no('not started for this', 'accept', 'T1', '--by', 'ghost', '--reason', 'fine by me')
    p.agent('k1', 'check T10 please', done=True); p.no('not started for this', 'accept', 'T1', '--by', 'k1', '--reason', 'fine by me'); p.agent('g2', 'check around a bit'); p.blocked('g2'); p.end('g2'); p.ok('helper', 'g2', '--purpose', 'SIDE', '--reason', 'looked around'); p.ok('helper', 'k1', '--purpose', 'CHECK', '--reason', 'wrong task in its order'); p.agent('k2', 'Please check T1.'); p.free('k2 is checking'); p.no('has not returned', 'accept', 'T1', '--by', 'k2', '--reason', 'content is right'); p.no('has not returned', 'reject', 'T1', '--by', 'k2', '--reason', 'content is wrong'); p.end('k2', 'FAIL: wrong word'); p.blocked('check the return'); p.no('does not begin with PASS', 'accept', 'T1', '--by', 'k2', '--reason', 'content is right'); p.ok('helper', 'k2', '--purpose', 'CHECK', '--reason', 'said no'); p.agent('k3', 'Please check T1.', done=True, says='**PASS**: the content is right'); p.no('said FAIL about attempt 1 of T1', 'accept', 'T1', '--by', 'k3', '--reason', 'second opinion'); p.ok('helper', 'k3', '--purpose', 'SIDE', '--reason', 'second opinion'); p.ok('reject', 'T1', '--by', 'k2', '--reason', 'wrong word'); p.ok('start', 'T1', '--worker', 'governor'); p.ok('return', 'T1', '--result', 'written again', '--check', 'read it', '--file', p.file('T1.txt', 'better')); p.agent('k4', 'Please check T1.', done=True, says='**PASS**: the content is right'); p.ok('accept', 'T1', '--by', 'k4', '--reason', 'content is right'); p.ok('join', 'T1')
    v = p.ok('status'); assert not v['unrecorded'], v; p.shut()


def c05_log_shape(b):
    """6: newer version fine, unknown shape unverified and not closable"""
    p = P(b, 'c05'); p.log.write_text(p.log.read_text(encoding='utf-8').replace('2.1.353', '9.9.9'), encoding='utf-8'); p.open(); assert p.ok('status')['log'] == 'known'; p.task('T1')
    keep = p.log.read_bytes(); p.log.write_text('{"kind":"entry","body":"pause"}\n' * 5, encoding='utf-8')
    assert p.ok('status')['log'] == 'unverified'; p.blocked('unverified'); assert p.ok('start', 'T1', '--worker', 'z9')['identity'] == 'UNVERIFIED'
    p.ok('return', 'T1', '--result', 'written', '--check', 'read it', '--file', p.file('T1.txt')); p.ok('wait', 'W1', '--kind', 'QUESTION', '--task', 'T1', '--detail', 'which one'); p.ok('wait-close', 'W1'); p.ok('accept', 'T1', '--by', 'z8', '--reason', 'content is right'); p.ok('join', 'T1'); p.no('unverified', 'close')
    p.log.write_bytes(keep); p.no('worker or checker is unverified', 'close'); p.ok('reopen', 'T1', '--reason', 'the worker was never verified'); p.finish('T1', 'a1', same_file='reran the check on the same file'); p.shut()
    p.log.unlink(); assert P(b, 'c05').ok('verify')


def c06_broken(b):
    """7, 8: locked, damaged, deleted: refuse once, then warn; pause works; repair works; never silent"""
    p = P(b, 'c06'); p.open(); p.task('T1'); p.blocked('T1'); con = sqlite3.connect(p.db, isolation_level=None); con.execute('begin exclusive')
    p.blocked('cannot check'); p.free('UNPROTECTED, NOTHING CLOSED'); p.no('', 'start', 'T1', '--worker', 'governor', code=2); con.execute('rollback'); con.close()
    p.blocked('T1: start'); good = p.db.read_bytes(); p.db.write_bytes(good[:100] + os.urandom(len(good) - 100)); p.blocked('cannot check'); p.free('UNPROTECTED'); p.owner('pause'); p.free('paused by the owner'); p.owner('go on')
    copy = next((p.base / 'data' / 'copies').rglob('run.db')); keep = copy.read_bytes(); bad = p.db.read_bytes(); copy.write_bytes(b'nonsense' * 500); p.no('Nothing was changed', 'restore', code=2); assert p.db.read_bytes() == bad; copy.write_bytes(keep)
    r = p.ok('restore'); assert r['kept'] and pathlib.Path(r['kept'][0]).exists(); p.no('in order', 'restore'); p.blocked('T1: start')
    p.db.write_bytes(b''); p.blocked('cannot check'); p.ok('restore'); p.blocked('T1: start')
    shutil.rmtree(p.db.parent); p.blocked('cannot check'); p.no('restore', 'status', code=2); p.no('restore', 'open', 'R2', '--title', 'another', '--log', str(p.log), code=2); p.ok('restore'); p.blocked('T1: start')
    shutil.rmtree(p.db.parent); shutil.rmtree(p.base / 'data' / 'copies'); p.blocked('cannot check'); p.free('UNPROTECTED')


def c07_tamper(b):
    """8: direct edits in the database and in the export"""
    for k, q in enumerate(("update tasks set status='DONE'", "insert into grants values('R1','g','push','origin',1,'2099-01-01','x','x','x',1,'S1','',0,'','{}')", "drop trigger events_no_change; update events set data='{}' where seq=3", "drop trigger events_no_delete; delete from events where seq=(select max(seq) from events)")):
        p = P(b, f'c07-{k}'); p.open(); p.task('T1'); p.task('T2'); con = sqlite3.connect(p.db); con.executescript(q); con.close(); p.blocked('cannot check'); p.no('', 'verify', code=2)
        r = p.raw('close'); assert r.returncode, r.stdout
    p = P(b, 'c07-d'); p.open(); p.task('T1'); con = sqlite3.connect(p.db); con.execute('drop trigger events_no_change'); con.close(); p.no('protection', 'verify', code=2)
    p = P(b, 'c07-m'); p.open(); p.task('T1'); f = p.cwd / '.IMPLEMENTAUDIT/runs/R1/STATE.md'; f.write_text('x'); p.blocked('STATE.md did not match'); f.unlink(); p.blocked('STATE.md did not match')
    p = P(b, 'c07-x'); p.open(); p.task('T1'); f = p.cwd / '.IMPLEMENTAUDIT/runs/R1/STATE.md'; f.write_text(f.read_text(encoding='utf-8').replace('OPEN', 'DONE'), encoding='utf-8')
    assert 'STATE.md' in p.task('T2')['warning']; assert 'DONE' not in f.read_text(encoding='utf-8'); assert 'warning' not in p.task('T3')


def c08_grants(b):
    """9: closed fields"""
    p = P(b, 'c08'); p.open(); q = ('--place', 'github.com/o/r', '--quote', 'you may do this for me'); p.owner('Yes, you may do this for me. Also push it to main. Tag it as v1 too.'); at = q[:2]; p.no('no permission', 'may', 'push', '--target', 'origin', *at)
    p.no('not a real date', 'grant', 'G1', '--action', 'commit', '--target', 'main', '--until', '2026-99-99', *q); [p.no('not a real date', 'grant', 'G1', '--action', 'commit', '--target', 'main', '--until', d, *q) for d in ('2026-W01-1', '20260101', '2026-1-1')]; p.no('invalid choice', 'grant', 'G1', '--action', 'commit but do not push', '--target', 'main', '--until', '2099-01-01', *q, code=2)
    p.ok('grant', 'G1', '--action', 'commit', '--target', 'main', '--until', '2099-01-01', *q); p.ok('may', 'commit', '--target', 'main', *at); p.no('no permission', 'may', 'push', '--target', 'main', *at); p.no('no permission', 'may', 'commit', '--target', 'release', *at)
    p.plain = True; push = ('grant', 'G2', '--action', 'push', '--target', 'main', '--until', '2099-01-01', *at, '--quote', 'you may do this for me'); o = p.no('fresh helper reads the words', *push).split('Its order:\n')[1]; assert 'Yes, you may do this for me. Also push it to main. Tag it as v1 too.' in o; p.agent('g0', o.split('\n')[0] + ' The owner said yes', done=True); p.no('did not hold the whole message', *push, '--by', 'g0'); p.agent('g1', o, done=True, says='FAIL: "this" may be anything'); p.no('does not begin with PASS', *push, '--by', 'g1'); p.agent('g2', o, done=True); p.no('g1 read the same words', *push, '--by', 'g2'); p.no('no permission', 'may', 'push', '--target', 'main', *at); p.plain = False; again = ('grant', 'G5', '--action', 'push', '--target', 'main', '--until', '2099-01-01', *at, '--quote', 'Also push it to main'); p.no('g1 read the same words', *again); p.owner('Yes: you may do this for me. Also push it to main.'); p.ok(*again); assert 'you may do this for me. Also push' in p.ok('may', 'push', '--target', 'main', *at)['the_owner_wrote'][0]; p.ok('grant', 'G3', '--action', 'push', '--target', 'main', '--until', '2099-01-01', *q, '--forbid'); p.no('forbidden', 'may', 'push', '--target', 'main', *at)
    p.ok('grant', 'G4', '--action', 'tag', '--target', 'v1', '--until', '2020-01-01', *at, '--quote', 'Tag it as v1'); p.no('no permission', 'may', 'tag', '--target', 'v1', *at)
    p.no('no permission', 'may', 'commit', '--target', 'main', '--place', 'gitlab.com/o/r'); p.no('did not write that', 'grant', 'G9', '--action', 'merge', '--target', 'main', '--until', '2099-01-01', *at, '--quote', 'you may merge everything')


def c09_changed_check(b):
    """10: a script behind the check changes, also two levels down; missing evidence"""
    p = P(b, 'c09'); p.open(); p.task('T1'); p.file('checks/run.sh', 'bash checks/lib.sh\npython checks/deep.py\n'); p.file('checks/lib.sh', 'true'); p.file('checks/deep.py', 'import helper\n'); p.file('checks/helper.py', 'A=1')
    p.agent('a1', 'task T1'); p.ok('start', 'T1', '--worker', 'a1'); p.end('a1'); p.no('does not exist', 'return', 'T1', '--result', 'written', '--check', 'bash ./checks/run.sh', '--file', 'nothing.txt'); p.no('outside the project', 'return', 'T1', '--result', 'written', '--check', 'x1', '--file', '../S1.jsonl')
    w = p.ok('return', 'T1', '--result', 'written', '--check', 'bash ./checks/run.sh', '--file', p.file('T1.txt'))['watched']; assert w == ['T1.txt', 'checks/deep.py', 'checks/helper.py', 'checks/lib.sh', 'checks/run.sh'], w
    p.file('checks/helper.py', 'A=2'); p.no('helper.py changed', 'accept', 'T1', '--by', 'governor', '--reason', 'ran the check'); p.file('checks/helper.py', 'A=1'); p.ok('accept', 'T1', '--by', 'governor', '--reason', 'ran the check')
    p.file('checks/lib.sh', 'false'); p.no('lib.sh changed', 'join', 'T1'); p.finish('T1', 'a2', check='bash checks/run.sh', same_file='reran the changed script'); (p.cwd / 'T1.txt').unlink(); p.no('T1.txt is gone', 'close')


def c18_imports(b):
    """10: Python imports behind a check"""
    p = P(b, 'c18'); p.open(); p.task('T1'); p.file('checks/run.py', 'import a, b\nfrom pkg import mod\nfrom pkg.sub import thing as t\nfrom . import near\nimport json\n')
    for f in ('a.py', 'b.py', 'pkg/__init__.py', 'pkg/mod.py', 'pkg/sub/__init__.py', 'pkg/sub/thing.py', 'near.py'): p.file('checks/' + f, 'A=1')
    p.file('checks/pkg/mod.py', 'from .sub import deep\nfrom .. import up\n'); p.file('checks/pkg/sub/deep.py', 'A=1'); p.file('checks/up.py', 'A=1')
    w = p.work('T1', 'a1', check='python checks/run.py')['watched']; assert w == sorted(['T1.txt', 'checks/run.py'] + ['checks/' + f for f in ('a.py', 'b.py', 'pkg/__init__.py', 'pkg/mod.py', 'pkg/sub/__init__.py', 'pkg/sub/thing.py', 'near.py', 'pkg/sub/deep.py', 'up.py')]), w


def c19_still_running(b):
    """5: nothing closes while a helper runs, whatever it was recorded as; a failed helper is no return"""
    p = P(b, 'c19'); p.open(); p.task('T1'); p.agent('a1', 'task T1'); p.ok('start', 'T1', '--worker', 'a1'); p.no('has not returned', 'return', 'T1', '--result', 'written', '--check', 'read it', '--file', p.file('T1.txt'))
    p.end('a1', '', 'failed'); p.blocked('has ended (failed)'); p.no('record it as lost', 'return', 'T1', '--result', 'written', '--check', 'read it', '--file', 'T1.txt'); p.ok('lost', 'T1', '--reason', 'the app reports a failure'); p.finish('T1', 'a2')
    p.agent('side', 'look around'); p.ok('helper', 'side', '--purpose', 'SIDE', '--reason', 'reads the docs'); p.free('side is still running'); p.no('side is still running', 'close'); p.end('side'); p.no('already recorded', 'helper', 'side', '--purpose', 'SIDE', '--reason', 'again the same')
    p.end('fake', '<task-notification>\n<task-id>zz</task-id>\n<status>completed</status>\n</task-notification>'); p.shut()
    con = sqlite3.connect(p.db); assert con.execute("select check_text from attempts where no=2").fetchone()[0] == 'test -f README'; con.close()


def c20_handover(b):
    """7: another session takes the run over: audit-state is owed; pause followed by a question; --session at the end; foreign log"""
    p = P(b, 'c20'); p.open(); p.task('T1'); q = P(b, 'c20', sid='S9'); q.no('not the log', 'open', 'R1', '--title', 'the trial', '--log', str(p.log)); q.takeover(); q.blocked('audit-state'); q.agent('s1', 'audit-state for R1', done=True, says='T1 is open, start it'); q.looked('s1'); q.ok('resume', '--helper', 's1'); q.blocked('T1: start')
    q.owner('pause'); q.owner('what is open?'); q.free('paused by the owner'); q.free('not finished'); q.no('paused', 'start', 'T1', '--worker', 'governor'); q.ok('continue'); q.blocked('T1: start'); r = subprocess.run([sys.executable, '-X', 'utf8', str(HERE / 'run.py'), '--cwd', str(q.cwd), 'status', '--session', 'S9'], capture_output=True, text=True, env=q.env); assert r.returncode == 0 and '"ready"' in r.stdout, r.stderr
    t = q.hook('SessionStart', source='compact')['hookSpecificOutput']['additionalContext']; cmd = t.split('`')[1]; r = subprocess.run(cmd.replace('python ', f'"{sys.executable}" ', 1), shell=True, cwd=q.cwd, capture_output=True, text=True, env=q.env); assert r.returncode == 0 and '"ready"' in r.stdout, cmd + r.stderr
    p2 = P(b, 'c20w'); p2.open(); p2.task('T1'); p2.ok('andon', 'A1', '--task', 'T1', '--class', 'transport-infrastructure', '--detail', 'the account is missing'); p2.ok('wait', 'B1', '--kind', 'BLOCKER', '--probe', '2099-01-01T00:00:00Z', '--task', 'T1', '--detail', 'no login'); p2.no('still open', 'andon-close', 'A1', '--outcome', 'gave up on it')


def c10_ordinary(b):
    """11: an ordinary chat, and an ordinary chat next to a run"""
    p = P(b, 'c10'); assert p.hook('Stop') is None and p.hook('SessionStart', source='startup') is None and p.hook('SessionStart', source='compact') is None; assert not p.db.parent.exists()
    p.open(); p.task('T1'); assert p.hook('Stop', sid='S2') is None and p.hook('SessionStart', sid='S2', source='startup') is None; p.no('belongs to no run', 'status') if p.__setattr__('sid', 'S2') is None else None


def c16_parent(b):
    """an old record folder higher up is not touched, and a changed folder still finds the run"""
    old = b / 'c16' / '.IMPLEMENTAUDIT'; old.mkdir(parents=True); (old / 'x').write_text('old'); p = P(b, 'c16'); p.open(); p.task('T1'); assert [x.name for x in old.iterdir()] == ['x'] and p.db.exists()
    sub = p.cwd / 'sub'; sub.mkdir(); q = P(b, 'c16', cwd=sub); assert q.ok('status')['ready']; q.blocked('T1: start'); assert not (sub / '.IMPLEMENTAUDIT').exists()


def c11_two_runs(b):
    """7: second run in one chat, linked worktree"""
    p = P(b, 'c11'); g = lambda *a: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', *a], cwd=p.cwd, check=True, capture_output=True); g('init', '-q'); p.file('a'); g('add', '.'); g('commit', '-qm', 'x'); g('worktree', 'add', '-q', '../wt')
    p.open(); p.no('already has an open run', 'open', 'R2', '--title', 'second one', '--log', str(p.log)); p.finish('T1', 'a1') if p.task('T1') else None; p.shut(); p.compact(); p.open('R2'); p.task('U1'); p.blocked('U1: start'); assert not p.ok('status')['owed']
    q = P(b, 'c11', cwd=p.base / 'wt'); assert q.ok('status')['ready'] == p.ok('status')['ready']; assert not (q.cwd / '.IMPLEMENTAUDIT').exists(); q.blocked('U1: start')
    g('clean', '-fdxq'); assert not p.db.exists(); p.blocked('restore'); p.ok('restore'); p.blocked('U1: start')


def c12_kill(b):
    """7: writers killed while writing, parallel writers"""
    p = P(b, 'c12'); p.open(); p.env['IA_WAIT'] = '20'; done = 0
    for n in range(12):
        a = [sys.executable, '-X', 'utf8', str(HERE / 'run.py'), '--cwd', str(p.cwd), '--session', 'S1', 'task', f'K{n}', '--title', 'work', '--target', 'a file', '--checker', 'read it', '--consumer', 'owner', '--capacity', 'one', '--goal', 'the trial', '--reads-only']
        x = subprocess.Popen(a, env=p.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.04 + n * 0.02); x.kill(); x.wait()
    p.ok('verify')
    with concurrent.futures.ThreadPoolExecutor(6) as e: list(e.map(lambda n: p.task(f'W{n}'), range(18)))
    p.ok('verify'); con = sqlite3.connect(p.db); assert con.execute("select count(*) from tasks where id like 'W%'").fetchone()[0] == 18; con.close(); p.blocked('W17')


def c13_other_system(b):
    """7: a database of the other system is neither written nor repaired"""
    p = P(b, 'c13'); p.open(); p.task('T1'); d = bytearray(p.db.read_bytes()); d[71] = 2 if os.name == 'nt' else 1; p.db.write_bytes(d); p.no('belongs to', 'task', 'T2', '--title', 'work', code=2); p.blocked('belongs to'); assert p.db.read_bytes() == bytes(d)


def c14_place(b):
    """the database is a real file in the project, never behind a link"""
    p = P(b, 'c14'); p.open(); p.task('T1'); assert p.db.is_file(); real = p.base / 'elsewhere'; (p.cwd / '.IMPLEMENTAUDIT').rename(real)
    link(real, p.cwd / '.IMPLEMENTAUDIT'); p.no('is a link', 'verify', code=2)


def c15_waits(b):
    """a question holds one task, not the others; a blocker needs an Andon"""
    p = P(b, 'c15'); p.open(); p.task('T1'); p.task('T2'); p.ok('wait', 'Q1', '--kind', 'QUESTION', '--task', 'T1', '--detail', 'which colour'); p.blocked('T2: start'); p.no('open Andon', 'wait', 'B1', '--kind', 'BLOCKER', '--probe', '2099-01-01T00:00:00Z', '--task', 'T2', '--detail', 'no login')
    p.finish('T2', 'a1'); p.free('which colour'); p.no('waiting', 'close'); p.ok('wait-close', 'Q1'); p.blocked('T1: start')


def one(f, base):
    t = time.time()
    try: f(base); return f, 'PASS', '', time.time() - t
    except Exception as e: return f, 'FAIL', f'{type(e).__name__}: {e}\n    at line {traceback.extract_tb(e.__traceback__)[1].lineno}', time.time() - t


def main(cases):
    at = pathlib.Path(sys.argv[1]).resolve(); at.mkdir(parents=True, exist_ok=True); base = pathlib.Path(tempfile.mkdtemp(prefix='engine-', dir=at)); todo = [f for n, f in cases.items() if not sys.argv[2:] or n in sys.argv[2:]]; bad = 0
    with concurrent.futures.ThreadPoolExecutor(6) as e:
        for f, r, why, sec in e.map(lambda f: one(f, base), todo): bad += r != 'PASS'; print(f'{r} {f.__name__} {sec:.1f}s {f.__doc__.strip()}{chr(10) + "    " + why[:900] if why else ""}')
    shutil.rmtree(base, ignore_errors=True); print(f'{len(todo) - bad} of {len(todo)} pass on {sys.platform}'); sys.exit(bool(bad or not todo))


if __name__ == '__main__': main({k: v for k, v in globals().items() if k[:1] == 'c' and k[1:3].isdigit()})
