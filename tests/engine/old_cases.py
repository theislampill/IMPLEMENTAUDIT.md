"""Promises of the retired tests that no other engine test names. See the map of retired cases.
usage: python -X utf8 tests/engine/old_cases.py SCRATCH [name ...]"""
import hashlib, json, os, pathlib, sqlite3, subprocess, sys, threading
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import flow
from flow import HERE, P, link

T = ('--title', 'work on it', '--target', 'the file', '--checker', 'read it', '--consumer', 'the owner', '--capacity', 'one', '--goal', 'the trial')


def ret(t, f, *a, check='read it'): return ('return', t, '--result', 'it is written', '--check', check, '--file', f, *a)


def begin(p, t, aid): p.agent(aid, f'Do task {t}'); p.ok('start', t, '--worker', aid); p.end(aid)


def files(p): return {str(f): (hashlib.sha256(f.read_bytes()).hexdigest(), f.stat().st_mtime_ns) for f in sorted(p.cwd.rglob('*')) if f.is_file()}


def git(p, *a): return subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=x@example.com', '-C', str(p.cwd), *a], check=True, capture_output=True, text=True).stdout


def same_after(p, was, *a, code=1, word=''):
    """A refused command leaves the project exactly as it was."""
    p.no(word, *a, code=code); now = files(p); assert now == was, [k for k in now if now[k] != was.get(k)]


def c60_folders(b):
    """D1: a folder behind a check: new, hidden, nested, removed, renamed or binary file; a name that was absent and appears; caches do not count"""
    for k, change in enumerate((lambda p: p.file('lib/new.txt'), lambda p: p.file('lib/.hidden'), lambda p: p.file('lib/deep/er/x.txt'), lambda p: (p.cwd / 'lib/a.txt').unlink(), lambda p: (p.cwd / 'lib/a.txt').rename(p.cwd / 'lib/b.txt'), lambda p: (p.cwd / 'lib/b.bin').write_bytes(b'\0\1'), lambda p: (p.cwd / 'lib/empty').mkdir(), lambda p: p.file('never.txt'))):
        p = P(b, f'c60-{k}'); p.open(); p.task('T1'); p.file('lib/a.txt'); (p.cwd / 'lib/b.bin').write_bytes(b'\0'); begin(p, 'T1', 'a1'); p.ok(*ret('T1', p.file('T1.txt'), check='scan lib and see that never.txt is not there')); p.file('lib/__pycache__/x.pyc'); change(p); p.no('CHANGED since', 'accept', 'T1', '--by', 'governor', '--reason', 'fine work')
    p = P(b, 'c60-ok'); p.open(); p.task('T1'); p.file('lib/a.txt'); begin(p, 'T1', 'a1'); assert 'lib/' in p.ok(*ret('T1', p.file('T1.txt'), check='scan lib'))['watched']; p.file('lib/__pycache__/x.pyc'); p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); p.ok('join', 'T1'); p.file('lib/late.txt'); p.no('lib/ changed', 'close')


def c61_kinds(b):
    """D2, D10: folder, hard link, pipe, file of another run as evidence; swapped for a link or deleted before accept, join and close; large and non-UTF-8 content"""
    p = P(b, 'c61'); p.open(); p.task('T1'); begin(p, 'T1', 'a1'); (p.cwd / 'dir').mkdir(); p.no('no ordinary file', *ret('T1', 'dir')); p.file('one.txt'); os.link(p.cwd / 'one.txt', p.cwd / 'two.txt'); p.no('second name', *ret('T1', 'two.txt')); p.no('records of a run', *ret('T1', '.IMPLEMENTAUDIT/runs/R1/STATE.md'))
    if hasattr(os, 'mkfifo'): os.mkfifo(p.cwd / 'pipe'); p.no('no ordinary file', *ret('T1', 'pipe'))
    (p.cwd / 'big.bin').write_bytes(b'\xff\xfe' * 6_000_000); p.ok(*ret('T1', 'big.bin')); p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); (p.cwd / 'big.bin').write_bytes(b'\xff\xfe' * 5_999_999 + b'xx'); p.no('CHANGED', 'join', 'T1')
    q = P(b, 'c61b'); q.open(); q.task('T1'); begin(q, 'T1', 'a1'); q.ok(*ret('T1', q.file('d/r.txt', 'content'))); (q.cwd / 'd').rename(q.cwd / 'e'); link(q.cwd / 'e', q.cwd / 'd'); q.no('is a link', 'accept', 'T1', '--by', 'governor', '--reason', 'fine work'); (q.cwd / 'd').rmdir() if os.name == 'nt' else (q.cwd / 'd').unlink(); (q.cwd / 'e').rename(q.cwd / 'd'); q.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); q.ok('join', 'T1'); (q.cwd / 'd/r.txt').unlink(); q.no('is gone', 'close')


def c62_changing(b):
    """D2: a file that is being written while it is read is refused, in the function that every command uses"""
    sys.path.insert(0, str(HERE)); import basic
    f = b / 'c62.bin'; f.write_bytes(b'x' * 3_000_000); real = open; n = []
    def slow(*a, **k):
        h = real(*a, **k)
        class H:
            def __enter__(s): return s
            def __exit__(s, *x): h.close()
            fileno = h.fileno
            def read(s, k):
                if not n: n.append(1); real(f, 'ab').write(b'y')
                return h.read(k)
        return H()
    basic.open = slow
    try: basic.sha(f); raise AssertionError('accepted')
    except basic.Refused as e: assert 'changed while it was read' in str(e)
    finally: del basic.open
    assert basic.sha(f) == hashlib.sha256(f.read_bytes()).hexdigest()


def c63_taken(b):
    """D3: after a takeover the older session writes nothing, its Stop is free, it can take back; two takeovers at once leave one owner"""
    p = P(b, 'c63'); p.open(); p.task('T1'); q = P(b, 'c63', 'S2'); q.takeover(); was = files(p)
    for a in (('task', 'T2', *T, '--reads-only'), ('start', 'T1', '--worker', 'governor'), ('grant', 'G', '--action', 'push', '--target', 'main', '--place', 'x/y', '--until', '2099-01-01', '--quote', 'Please do the work'), ('close',)): same_after(p, was, *a, word='took this run over')
    p.free('taken over by session S2'); assert p.ok('status')['taken_over_by'] == 'S2'; assert 'taken over' in p.hook('SessionStart', source='resume')['hookSpecificOutput']['additionalContext']; q.blocked('audit-state'); p.takeover(); q.no('took this run over', 'task', 'T2', *T, '--reads-only'); p.blocked('audit-state')
    s = [P(b, 'c63', f'X{n}') for n in range(3)]; t = [threading.Thread(target=x.raw, args=('open', 'R1', '--title', 'the trial', '--log', str(x.log), '--force-takeover', 'previous session ended')) for x in s]; [x.start() for x in t]; [x.join() for x in t]; assert sum('taken_over_by' not in x.ok('status') for x in s) == 1


def c64_handover(b):
    """D4: commit, branch, uncommitted files and evidence are compared at takeover; a hostile repository runs nothing; the index stays; no git is said"""
    p = P(b, 'c64'); git(p, 'init', '-q', '-b', 'main'); p.file('.gitattributes', '* filter=evil\n'); p.file('a.txt'); git(p, 'add', '.'); git(p, 'commit', '-qm', 'one'); bad = p.cwd / 'ran.txt'; cmd = f'touch "{bad.as_posix()}"'
    for k in ('core.fsmonitor', 'filter.evil.clean', 'filter.evil.process'): git(p, 'config', k, cmd)
    p.open(); p.task('T1'); p.task('T2'); p.finish('T1', 'a1'); p.ok('wait', 'W1', '--kind', 'QUESTION', '--task', 'T2', '--detail', 'which colour'); p.file('a.txt', 'changed'); i = (p.cwd / '.git/index').read_bytes(); p.env['GIT_DIR'] = str(b / 'nowhere'); h = p.ok('handoff', '--reason', 'context is full'); assert (p.cwd / '.git/index').read_bytes() == i and not bad.exists()
    q = P(b, 'c64', 'S2'); assert 'differences' not in q.ok('open', 'R1', '--title', 'the trial', '--log', str(q.log), '--state', h['state']); assert not bad.exists()
    for k in ('core.fsmonitor', 'filter.evil.clean', 'filter.evil.process'): git(p, 'config', '--unset', k)
    git(p, 'checkout', '-qb', 'other'); git(p, 'add', 'a.txt'); git(p, 'commit', '-qm', 'two'); p.file('T1.txt', 'other'); d = P(b, 'c64', 'S3').takeover()['differences']; assert [x.split(':')[0] for x in d] == ['branch', 'commit', 'uncommitted files', 'T1'], d; s = P(b, 'c64', 'S3').ok('status'); assert any('FINDING takeover-' in x for x in s['open']), s
    n = P(b, 'c64n'); n.open(); n.task('T1'); n.ok('wait', 'W1', '--kind', 'QUESTION', '--task', 'T1', '--detail', 'which colour'); n.ok('handoff', '--reason', 'context is full'); assert 'unverified' in P(b, 'c64n', 'S2').takeover()['differences'][0]


def c65_exit(b):
    """D5, D9: a check that failed, was killed or timed out is no pass, whatever the words say; the expected text must stand in the file"""
    p = P(b, 'c65'); p.open(); p.task('T1')
    for n, x in enumerate(('1', '-9', 'timeout', '137')):
        if n in (2,): p.agent('ax', 'Do task T1'); p.no('two attempts failed', 'start', 'T1', '--worker', 'ax'); p.ok('helper', 'ax', '--purpose', 'SIDE', '--reason', 'started too soon'); p.ok('andon', 'N1', '--task', 'T1', '--class', 'failed-criterion', '--detail', 'the check fails'); p.ok('andon-close', 'N1', '--disposition', 'DIAGNOSED_ONLY', '--outcome', 'the check was repaired')
        begin(p, 'T1', f'a{n}'); p.ok(*ret('T1', p.file('T1.txt', 'all good, 0 failed'), '--exit', x, '--same-file', 'same output with a different exit')); p.no('That is no pass', 'accept', 'T1', '--by', 'governor', '--reason', 'looks good'); p.ok('reject', 'T1', '--by', 'governor', '--reason', 'check failed')
    p.ok('andon', 'N2', '--task', 'T1', '--class', 'hung-command', '--detail', 'fails again'); p.ok('andon-close', 'N2', '--disposition', 'DIAGNOSED_ONLY', '--outcome', 'repaired once more'); begin(p, 'T1', 'b1'); p.no('exit', *ret('T1', 'T1.txt', '--exit', 'fine'), code=2); p.no('does not stand', *ret('T1', 'T1.txt', '--exit', '0', '--expect', 'T1.txt=12 passed')); p.no('does not exist', *ret('T1', 'T1.txt', '--exit', '0', '--expect', 'other.txt=12')); p.file('T1.txt', 'x\n12 passed\n'); p.ok(*ret('T1', 'T1.txt', '--exit', '0', '--expect', 'T1.txt=12 passed')); p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work')


def c66_grants(b):
    """D6: revoked grant, the other one stays; only the owner lifts what is forbidden; an unknown effect blocks the same target under any id"""
    p = P(b, 'c66'); p.owner(' '.join(f'Yes, you may do {i} for me.' for i in ('G1', 'G2', 'G3'))); p.open(); g = lambda i, *a: p.ok('grant', i, '--action', 'push', '--target', i, '--place', 'github.com/o/r', '--until', '2099-01-01', '--quote', f'you may do {i} for me', *a); may = lambda t: ('may', 'push', '--target', t, '--place', 'github.com/o/r')
    g('G1'); g('G2'); p.ok('revoke', 'G1', '--reason', 'not needed any more'); p.no('no permission', *may('G1')); p.ok(*may('G2')); p.no('no grant G1 in force', 'revoke', 'G1', '--reason', 'once more'); p.no('no permission', 'effect', 'E0', '--grant', 'G1', '--undo', 'put the old commit back', '--before', 'main is abc'); g('G3', '--forbid'); p.no('only the owner', 'revoke', 'G3', '--reason', 'it is in the way'); p.owner('G3 is allowed again from now on'); p.ok('revoke', 'G3', '--reason', 'owner said so', '--quote', 'G3 is allowed again')
    p.ok('effect', 'E1', '--grant', 'G2', '--undo', 'put the old commit back', '--before', 'main is abc'); p.no('E1 is still INTENT', 'effect', 'E2', '--grant', 'G2', '--undo', 'put the old commit back', '--before', 'main is abc'); p.no('unique', 'grant', 'G2', '--action', 'push', '--target', 'x1', '--place', 'github.com/o/r', '--until', '2099-01-01', '--quote', 'G3 is allowed again')


def c67_shared(b):
    """D7, D8: a named shared thing blocks its second user; no join with an open Andon; the third Andon of one class needs a mechanism; others go on"""
    p = P(b, 'c67'); p.open(); p.task('T1', '--writes', '@port-80'); p.task('T2', '--writes', '@Port-80'); p.task('T3', '--writes', '@db', 'src'); p.work('T1', 'a1'); v = p.ok('status'); assert any('T2: waits for T1' in x for x in v['blocked']) and any('T3: start' in x for x in v['ready']), v
    p.ok('andon', 'N1', '--task', 'T1', '--class', 'misplacement', '--detail', 'odd result'); p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); p.no('Andon N1 of T1 is still open', 'join', 'T1'); p.ok('andon-close', 'N1', '--outcome', 'the port was right'); p.ok('join', 'T1'); p.ok('start', 'T3', '--worker', 'governor')
    for n in (2, 3): p.ok('andon', f'N{n}', '--task', 'T2', '--class', 'misplacement', '--detail', 'odd result')
    p.no('happened 3 times', 'andon-close', 'N2', '--outcome', 'patched it'); p.ok('andon-close', 'N2', '--outcome', 'patched it', '--decision', 'REPLACE_MECHANISM', '--mechanism', 'one port table for all')


def c68_input(b):
    """D11: broken input of the app is said, never a traceback or a silent pass; numbers, control characters, over-long and Arabic text"""
    p = P(b, 'c68'); p.open(); ok = json.dumps(dict(session_id='S1', transcript_path=str(p.log), cwd=str(p.cwd), hook_event_name='Stop')); was = files(p)
    for raw in ('', '{', '[]', '7', 'null', '{"session_id": 5}', '{"session_id": ""}', '{"hook_event_name": "Stop"}', ok[:-1] + ', "session_id": "S2"}', ok.replace(json.dumps(str(p.cwd)), '["x"]'), '\udcff'):
        r = subprocess.run([sys.executable, '-I', '-B', str(HERE / 'hooks.py')], input=raw.encode('utf-8', 'surrogateescape'), capture_output=True, env=p.env, timeout=50); assert r.returncode == 0 and 'NOTHING CHECKED' in json.loads(r.stdout)['systemMessage'] and not r.stderr, (raw, r)
    for a in (('--budget', '0'), ('--budget', '-1'), ('--budget', '1.5'), ('--budget', 'nan'), ('--minutes', '1e9'), ('--minutes', '9' * 30)): same_after(p, was, 'task', 'T1', *T, '--reads-only', *a, code=2)
    same_after(p, was, 'task', 'T1', *T[:1], 'a\x07b c', *T[2:], '--reads-only', word='control characters'); same_after(p, was, 'task', 'T1', *T[:1], 'long ' * 5000, *T[2:], '--reads-only', word='longer than'); same_after(p, was, 'task', '../T1', *T, '--reads-only', word='not a usable id')
    p.ok('task', 'T1', *T[:1], 'عمل صالح | **x** <b>\n## runs', *T[2:], '--reads-only'); d = p.cwd / '.IMPLEMENTAUDIT/runs/R1'; assert 'عمل صالح | **x** <b>\n## runs' == json.loads((d / 'state.json').read_text(encoding='utf-8'))['tasks'][0]['title']; assert (d / 'STATE.md').read_text(encoding='utf-8').count('\n## runs') == 1; p.ok('verify')


def c69_planted(b):
    """D12, D13: modules planted in the project or PYTHONPATH are never loaded, a script behind a check is never run; what cannot be followed is named"""
    p = P(b, 'c69'); trap = f'open({str(b / "trap.txt")!r}, "a").write("x")\n'
    for m in ('json', 'sqlite3', 'datetime', 'store', 'export', 'sitecustomize', 'argparse'): p.file(m + '.py', trap)
    p.env['PYTHONPATH'] = str(p.cwd); p.open(); p.task('T1'); run = lambda *c, **k: subprocess.run(c, cwd=p.cwd, env=p.env, capture_output=True, text=True, encoding='utf-8', **k); o = p.hook('SessionStart', source='compact')['hookSpecificOutput']['additionalContext'].split('`')[1]; r = run(*[sys.executable if x == 'python' else x.strip('"') for x in o.split()]) if ' ' not in str(HERE) else None; assert not r or r.returncode == 0, r
    begin(p, 'T1', 'a1'); p.file('check.py', trap + 'import importlib\nimportlib.import_module("x" + "y")\n'); p.file('odd.py', 'def (\n'); w = p.ok(*ret('T1', p.file('T1.txt'), check='python check.py odd.py'))['not_followed']; assert len(w) == 2 and 'computed name' in w[0] + w[1] and 'cannot be parsed' in w[0] + w[1], w; assert not (b / 'trap.txt').exists()


def c70_export(b):
    """D14: the export goes through no link and over nobody's files"""
    p = P(b, 'c70'); p.file('.IMPLEMENTAUDIT/runs/R1/STATE.md', 'an old record'); p.no('already records', 'open', 'R1', '--title', 'the trial', '--log', str(p.log)); assert (p.cwd / '.IMPLEMENTAUDIT/runs/R1/STATE.md').read_text() == 'an old record'; p.open('R2'); out = b / 'c70-out'; d = p.cwd / '.IMPLEMENTAUDIT/runs/R2'; d.rename(out); was = (out / 'STATE.md').read_bytes(); link(out, d); p.no('is a link', 'task', 'T1', *T, '--reads-only'); assert (out / 'STATE.md').read_bytes() == was


def c71_reading(b):
    """commands that only read write nothing, clear nothing, and say the same twice; no run: nothing is created"""
    p = P(b, 'c71'); p.no('no run', 'status'); p.hook('Stop'); assert not (p.cwd / '.IMPLEMENTAUDIT').exists(); p.open(); p.task('T1'); p.compact(); p.hook('SessionStart', source='compact'); was = files(p); x = [p.raw(*c).stdout for c in (('status',), ('plan',), ('verify',)) for _ in (1, 2)]; assert x[0] == x[1] and x[2] == x[3] and x[4] == x[5] and 'audit-state' in x[0]; assert files(p) == was


def c72_compactions(b):
    """an audit-state from before the second compaction does not clear it; repeated hooks owe nothing twice; another session's or helper's marks do not count"""
    p = P(b, 'c72'); p.open(); p.task('T1'); p.compact(); [p.hook('SessionStart', source='compact') for _ in range(3)]; assert len(p.ok('status')['owed']) == 1; p.agent('h1', 'audit-state for R1', done=True, says='T1 is open, start it next'); p.compact(); assert len(p.ok('status')['owed']) == 2; p.no('too early', 'resume', '--helper', 'h1'); p.ok('helper', 'h1', '--purpose', 'AUDIT_STATE', '--reason', 'came too early')
    p.agent('h2', 'audit-state for R1', done=True, says='T1 is open, start it next'); p.looked('h2'); p.ok('resume', '--helper', 'h2'); assert not p.ok('status')['owed']; p.hook('SessionStart', source='compact'); assert len(p.ok('status')['owed']) == 1
    p.agent('later', 'audit-state for R1', done=True, says='T1 is open'); p.looked('later'); p.ok('resume', '--helper', 'later')
    q = P(b, 'c72', 'S9'); q.compact(); assert not p.ok('status')['owed']; p.no('no audit-state is owed', 'resume', '--helper', 'h3')


def c73_returns(b):
    """a second, late or foreign return and a second start change nothing; a new attempt is needed after a loss"""
    p = P(b, 'c73'); p.open(); p.task('T1'); p.task('T2'); p.agent('a1', 'Do task T1'); p.ok('start', 'T1', '--worker', 'a1'); was = files(p); same_after(p, was, 'start', 'T1', '--worker', 'a2', word='is RUNNING'); same_after(p, was, 'task', 'T1', *T, '--reads-only', word='unique'); same_after(p, was, 'start', 'T9', '--worker', 'a2', word='no task T9'); same_after(p, was, 'task', 'T4', *T, '--reads-only', '--needs', 'T9', word='no task T9')
    p.ok('lost', 'T1', '--reason', 'no answer'); p.end('a1'); p.file('T1.txt'); was = files(p); same_after(p, was, *ret('T1', 'T1.txt'), word='needed: RUNNING'); p.agent('a2', 'Do task T1'); p.ok('start', 'T1', '--worker', 'a2'); p.no('has not returned', *ret('T1', 'T1.txt')); p.end('a2'); p.ok(*ret('T1', 'T1.txt')); was = files(p); same_after(p, was, *ret('T1', 'T1.txt'), word='needed: RUNNING'); same_after(p, was, *ret('T2', 'T1.txt'), word='missing'); same_after(p, was, 'start', 'T2', '--worker', 'a2', word='already served')


def c74_store(b):
    """unknown schema version, emptied tables, an event of another run's file, a folder in its place: refused and left as they are; a half-written log line is no record"""
    def case(k, f):
        p = P(b, f'c74-{k}'); p.open(); p.task('T1'); f(p); was = p.db.read_bytes() if p.db.is_file() else None; r = p.raw('status'); assert r.returncode == 2 and 'Traceback' not in r.stderr, (k, r); p.blocked('cannot check'); assert was is None or p.db.read_bytes() == was, k
    def sql(q): return lambda p: (lambda c: (c.executescript(q), c.close()))(sqlite3.connect(p.db))
    def other(p): q = P(b, 'c74-o'); q.open(); q.task('T7'); c = sqlite3.connect(p.db); c.executescript('drop trigger events_no_change;'); x = sqlite3.connect(q.db).execute('select data,hash from events order by seq desc limit 1').fetchone(); c.execute('update events set data=?,hash=? where seq=(select max(seq) from events)', x); c.commit(); c.close()
    case('version', sql("update meta set value='99' where key='schema'")); case('empty', sql('pragma foreign_keys=off; delete from tasks')); case('spliced', other); case('folder', lambda p: (p.db.unlink(), p.db.mkdir()))
    p = P(b, 'c74-l'); p.open(); p.task('T1'); p.agent('a1', 'Do task T1'); p.ok('start', 'T1', '--worker', 'a1'); t = p.log.read_text(encoding='utf-8'); p.end('a1'); full = p.log.read_text(encoding='utf-8'); p.log.write_text(full[:len(t) + 60], encoding='utf-8'); p.free('a1 is under way'); p.log.write_text(full, encoding='utf-8'); p.blocked('has ended')


def c75_places(b):
    """one project under other spellings, from inside, without git; a moved project keeps its proof"""
    p = P(b, 'c75'); p.open(); p.task('T1'); p.finish('T1', 'a1'); (p.cwd / 'sub/deep').mkdir(parents=True); at = lambda c: subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'run.py'), '--cwd', str(c), '--session', 'S1', 'verify'], capture_output=True, text=True, env=p.env, cwd=b)
    first = at(p.cwd).stdout; ways = [p.cwd / 'sub/deep', p.cwd / 'sub/..', os.path.relpath(p.cwd, b), *([str(p.cwd).upper(), str(p.cwd).replace('\\', '/')] if os.name == 'nt' else [])]; assert '"events"' in first and all(at(w).stdout == first for w in ways), [at(w) for w in ways]
    new = p.base / 'moved'; p.cwd.rename(new); p.cwd = new; import shutil; shutil.rmtree(p.base / 'data/linked')
    p.no('here', 'verify')
    p.ok('here', '--reason', 'the project moved')
    p.ok('verify'); p.shut()


if __name__ == '__main__': flow.main({k: v for k, v in globals().items() if k[:1] == 'c' and k[1:3].isdigit()})
