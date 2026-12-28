"""More promises of the retired tests, found while every case got its own line.
usage: python -X utf8 tests/engine/more_cases.py SCRATCH [name ...]"""
import json, os, pathlib, shutil, sqlite3, sys, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import flow
from flow import P
from groups import FAR, soon
from old_cases import T, begin, files, ret

G = lambda i, *a, q='You may push main now': ('grant', i, '--action', 'push', '--target', 'main', '--place', 'o/r', '--until', '2099-01-01', '--quote', q, *a)
MAY = ('may', 'push', '--target', 'main', '--place', 'o/r')


def c100_limits(b):
    """a permission with limits: inside passes, outside, left out, not named, twice, empty, other spelling and broken limits are refused; one grant lends nothing to another"""
    p = P(b, 'c100'); p.owner('You may push main now'); p.owner('And also push the tag please'); p.open()
    for bad in ('n=1..x..10', 'n=1..5..10', 'n=1....10', 'n=9..1', 'n=', 'n', '=5', 'N=1..5', 'n=a||b', 'n=1..'): p.no('limit', *G('G0', '--limit', bad))
    p.no('given twice', *G('G0', '--limit', 'n=1..5', '--limit', 'n=1..9')); p.no('has no limits', *G('G0', '--forbid', '--limit', 'n=1..5')); p.ok(*G('G1', '--limit', 'n=1..10', '--limit', 'to=alpha|beta', '--limit', 'k=-10..-1')); w = lambda n, t, k: [x for a in (n, t, k) if a for x in ('--with', a)]
    for n in ('n=1', 'n=7', 'n=10'): p.ok(*MAY, *w(n, 'to=beta', 'k=-7'))
    for n, t, k in (('n=0', 'to=alpha', 'k=-1'), ('n=11', 'to=alpha', 'k=-1'), ('n=5', 'to=alpha|beta', 'k=-1'), ('n=5', 'to=gamma', 'k=-1'), ('n=5', 'to=alpha', 'k=1'), ('n=5.0', 'to=alpha', 'k=-1'), ('n=５', 'to=alpha', 'k=-1')): p.no('is outside', *MAY, *w(n, t, k))
    p.no('has to be stated', *MAY, *w('n=5', 'to=alpha', None)); p.no('does not cover', *MAY); p.no('not part of it', *MAY, *w('n=5', 'to=alpha', 'k=-1'), '--with', 'force=yes'); p.no('small letters', *MAY, *w('N=5', 'to=alpha', 'k=-1')); p.no('given twice', *MAY, *w('n=5', 'to=alpha', 'k=-1'), '--with', 'n=6')
    p.no('has to be stated', 'effect', 'E1', '--grant', 'G1', '--undo', 'push the old commit', '--before', 'main is abc'); p.ok(*G('G2', q='And also push the tag please')); p.ok(*MAY); p.no('does not cover', *MAY, '--with', 'n=5'); p.no('does not cover this', 'effect', 'E1', '--grant', 'G1', '--undo', 'push the old commit', '--before', 'main is abc'); p.ok('effect', 'E1', '--grant', 'G1', '--undo', 'push the old commit', '--before', 'main is abc', *w('n=5', 'to=alpha', 'k=-1'))


def c101_same_words(b):
    """words of the owner give one permission once: not again after it was revoked, not under a second name; words from before the revocation do not count either, newer ones do"""
    p = P(b, 'c101'); p.owner('Yes, main may be pushed by you'); p.owner('You may push main now'); p.open(); p.ok(*G('G1')); p.no('already stood behind G1', *G('G2')); p.ok('revoke', 'G1', '--reason', 'the owner said stop'); p.no('was revoked', *G('G2')); p.no('was revoked', *G('G2', q='Yes, main may be pushed')); p.no('no permission', *MAY); p.owner('Fine, now you may push it after all'); p.ok(*G('G2', q='now you may push it after all')); p.ok(*MAY); p.no('is not in force', 'effect', 'E1', '--grant', 'G1', '--undo', 'push the old commit', '--before', 'main is abc')


def c102_questions(b):
    """a task whose question is open is neither started nor joined, and no run closes over an open question, also of a finished task"""
    p = P(b, 'c102'); p.open(); p.task('T1'); W = lambda i, t: ('wait', i, '--kind', 'QUESTION', '--task', t, '--detail', 'which colour'); p.ok(*W('W1', 'T1')); p.agent('a1', 'Do task T1'); p.no('waits for QUESTION W1', 'start', 'T1', '--worker', 'a1'); p.ok('wait-close', 'W1'); p.ok('start', 'T1', '--worker', 'a1'); p.ok(*W('W2', 'T1')); p.end('a1'); p.ok(*ret('T1', p.file('T1.txt'))); p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); p.no('waits for QUESTION W2', 'join', 'T1'); p.free('which colour'); p.ok('wait-close', 'W2'); p.ok('join', 'T1'); p.ok(*W('W3', 'T1')); p.no('which colour', 'close'); p.free('which colour'); p.ok('wait-close', 'W3'); p.ok('close')


def c103_short_log(b):
    """an app log that lost lines is unverified and closes nothing"""
    p = P(b, 'c103'); p.open(); p.task('T1'); p.finish('T1', 'a1'); t = p.log.read_text(encoding='utf-8'); p.log.write_text(t.splitlines(True)[0], encoding='utf-8'); assert p.ok('status')['log'] == 'unverified'; p.no('unverified', 'close'); p.log.write_text(t, encoding='utf-8'); p.ok('close')


def c104_looks(b):
    """a job is looked at as often as was said, not more"""
    p = P(b, 'c104'); p.open(); p.task('T1'); p.ok('job', 'J1', '--task', 'T1', '--intent', 'long test', '--stop', 'kill pid 77', '--look', '30', '--until', FAR); [p.no('one look every 30 minutes', 'job-look', 'J1') for _ in range(3)]; p.no('look', 'job', 'J2', '--task', 'T1', '--intent', 'long test', '--stop', 'kill pid 77', '--until', FAR, code=2)


def c105_first(b):
    """many first starts at once from one project give one database with every run in it; a title cannot steer the folder"""
    s = [P(b, 'c105', f'S{n}') for n in range(8)]; [x.env.update(IA_WAIT='30') for x in s]; r = {}
    def go(n): r[n] = s[n].raw('open', f'R{n}', '--title', '../../evil', '--log', str(s[n].log))
    t = [threading.Thread(target=go, args=(n,)) for n in range(8)]; [x.start() for x in t]; [x.join() for x in t]; assert all(x.returncode == 0 for x in r.values()), [x.stderr for x in r.values() if x.returncode]; d = s[0].cwd / '.IMPLEMENTAUDIT/runs'; assert sorted(x.name for x in d.iterdir()) == [f'R{n}' for n in range(8)]; assert not list(b.rglob('evil*')); s[0].ok('verify')
    s[0].task('T0'); assert 'T0' not in json.dumps(s[1].ok('status')); s[1].no('no task T0', 'start', 'T0', '--worker', 'governor'); s[1].hook('SessionStart', source='resume'); assert 'T0' in json.dumps(s[0].ok('status'))


def c106_copied(b):
    """a database carried into another project proves nothing there: the takeover names what is missing, and nothing closes"""
    p = P(b, 'c106'); p.open(); p.task('T1'); p.task('T2'); p.finish('T1', 'a1'); q = P(b, 'c106x', 'S2'); shutil.copytree(p.cwd / '.IMPLEMENTAUDIT', q.cwd / '.IMPLEMENTAUDIT'); d = q.open()['differences']; assert any('T1.txt is gone' in x for x in d), d; q.no('T1.txt', 'close')


def c107_whole(b):
    """status, export and audit-state name every task of a large run, in each state, whatever the order they came in; nothing is cut; no secret of the environment is kept"""
    p = P(b, 'c107'); p.env['MY_SECRET_TOKEN'] = 'tok-5ecret-77'; p.open(); names = [f'T{n:02}' for n in range(40)]; s = sqlite3.connect
    sys.path.insert(0, str(flow.HERE)); import store; w = store.Store(p.cwd); p.task('T00'); t = dict(w.one("select * from tasks where id='T00'"))
    with w.write():
        for n in reversed(names[1:]): w.event('task_added', **dict(t, id=n, title='long title ' * 20 + n))
        w.event('edge_added', run='R1', task='T05', needs='T04', kind='needs')
    w.close(); v = p.ok('status'); have = [x.split(':')[0] for k in ('ready', 'blocked') for x in v[k]]; assert sorted(have) == names and 'T05: needs T04' in v['blocked'] and all(('title ' + n) in x for x in v['ready'] for n in [x[:3]] if n != 'T00'), v
    p.ok('export'); md, js = ((p.cwd / '.IMPLEMENTAUDIT/runs/R1' / n).read_text(encoding='utf-8') for n in ('STATE.md', 'state.json')); assert all(n in md for n in names) and len(json.loads(js)['tasks']) == 40; assert not [f for f in p.base.rglob('*') if f.is_file() and b'tok-5ecret-77' in f.read_bytes()]


def c108_race(b):
    """two helpers for one task, two effects on one permission, the same return twice at once: exactly one wins"""
    p = P(b, 'c108'); p.owner('You may push main now'); p.open(); p.env['IA_WAIT'] = '30'; p.task('T1'); p.agent('a1', 'Do task T1'); p.agent('a2', 'Do task T1'); p.ok(*G('G1'))
    def both(*cmds):
        out = [None] * len(cmds); t = [threading.Thread(target=lambda n=n, c=c: out.__setitem__(n, p.raw(*c))) for n, c in enumerate(cmds)]; [x.start() for x in t]; [x.join() for x in t]; assert sorted(x.returncode for x in out) == [0, 1], out; return [x.returncode for x in out].index(0)
    n = both(('start', 'T1', '--worker', 'a1'), ('start', 'T1', '--worker', 'a2')); p.end(f'a{n + 1}'); p.file('T1.txt'); both(ret('T1', 'T1.txt'), ret('T1', 'T1.txt')); E = lambda i: ('effect', i, '--grant', 'G1', '--undo', 'push the old commit', '--before', 'main is abc'); both(E('E1'), E('E2')); p.ok('verify')


def c109_paths(b):
    """names of files: outside the project in every spelling is refused, .. inside is the same file, names in Arabic and with spaces work; the engine itself opens no network"""
    p = P(b, 'c109'); p.open(); p.task('T1'); (p.base / 'out.txt').write_text('x'); begin(p, 'T1', 'a1')
    for f in ('../out.txt', 'sub/../../out.txt', str(p.base / 'out.txt'), *(['C:\\Windows\\win.ini', '\\Windows\\win.ini', 'C:win.ini'] if os.name == 'nt' else ['/etc/passwd'])): p.no('', *ret('T1', f))
    for f in ('../out.txt', '/other/x.txt', 'C:\\other', '../up'): p.no('outside', 'task', 'T2', *T, '--writes', f)
    p.file('عمل صالح/تقرير نهائي.txt', 'محتوى'); (p.cwd / 'sub').mkdir(); assert 'عمل صالح/تقرير نهائي.txt' in p.ok(*ret('T1', 'sub/../عمل صالح/تقرير نهائي.txt'))['watched']; p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); p.ok('join', 'T1'); p.file('عمل صالح/تقرير نهائي.txt', 'آخر'); p.no('changed', 'close')
    import ast; used = {n.split('.')[0] for f in flow.HERE.glob('*.py') for x in ast.walk(ast.parse(f.read_text(encoding='utf-8'))) if isinstance(x, (ast.Import, ast.ImportFrom)) for n in ([a.name for a in x.names] if isinstance(x, ast.Import) else [x.module or ''])}; assert not used & {'socket', 'urllib', 'http', 'ssl', 'ftplib', 'smtplib', 'asyncio', 'requests'}, used


def c110_plan(b):
    """a rejected plan starts nothing new until it changed and a new round passes; a review by another model than asked does not count; an outside effect says first how it is undone"""
    p = P(b, 'c110'); p.owner('You may push main now'); p.open(); p.task('T1'); p.task('T2'); d = p.log.with_suffix('') / 'subagents'; d.mkdir(parents=True); say = lambda h, m: (d / f'agent-{h}.jsonl').write_text(json.dumps(dict(type='assistant', message=dict(model=m, content=[]))) + '\n')
    p.review('r1', 'FAIL: T2 has no test', 'PLAN'); p.ok('round', 'PLAN', '--by', 'r1'); p.agent('a1', 'Do task T1'); p.no('PLAN round 1 said FAIL', 'start', 'T1', '--worker', 'a1'); p.review('r2', kind='PLAN'); p.no('exactly this version', 'round', 'PLAN', '--by', 'r2'); p.ok('helper', 'r2', '--purpose', 'SIDE', '--reason', 'asked too early')
    p.task('T3', '--needs', 'T2'); say('r3', 'small-1'); p.review('r3', kind='PLAN'); p.no('the app says small-1', 'round', 'PLAN', '--by', 'r3', '--model', 'big-9'); p.ok('helper', 'r3', '--purpose', 'SIDE', '--reason', 'wrong model'); say('r4', 'big-9-x'); p.review('r4', kind='PLAN'); assert p.ok('round', 'PLAN', '--by', 'r4', '--model', 'big-9')['model'] == 'big-9-x'; p.ok('start', 'T1', '--worker', 'a1')
    p.ok(*G('G1')); p.no('undo', 'effect', 'E1', '--grant', 'G1', '--before', 'main is abc', code=2)


if __name__ == '__main__': flow.main({k: v for k, v in globals().items() if k[:1] == 'c' and k[1:4].isdigit()})
