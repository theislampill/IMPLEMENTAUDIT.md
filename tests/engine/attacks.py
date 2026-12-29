"""Neon's findings M01 to M11 about the first engine, each with its neighbours and with the way that must stay open.
usage: python -X utf8 tests/engine/attacks.py SCRATCH [name ...]"""
import json, os, pathlib, subprocess, sys, threading
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import flow
from flow import P, link
from old_cases import T, begin, ret

G = ('--action', 'push', '--target', 'main', '--place', 'github.com/o/r', '--until', '2099-01-01', '--quote')


def redo(p, t, aid): p.ok('reopen', t, '--reason', 'a mistake in it'); p.file(t + '.txt', 'new ' + aid); p.finish(t, aid, same_file='reran the check on the same file')


def accepted(p, t, aid): begin(p, t, aid); p.ok(*ret(t, p.file(t + '.txt'))); p.ok('accept', t, '--by', 'governor', '--reason', 'fine work')


def c80_quotes(b):
    """M01: words for a closed run give nothing in the next one, the opening words of each run do; taking a run back keeps its words"""
    p = P(b, 'c80'); p.owner('You may push main for the first run'); p.open(); p.task('T1'); p.ok('grant', 'G1', *G, 'You may push main'); p.finish('T1', 'a1'); p.shut(); p.owner('Now the second run, you may push the tag too'); p.open('R2'); was = 'not write that for this run'
    p.no(was, 'grant', 'G1', *G, 'You may push main'); p.no(was, 'item', 'I1', '--kind', 'INSTRUCTION', '--detail', 'push it', '--source', 'You may push main'); p.ok('item', 'I2', '--kind', 'FINDING', '--detail', 'odd thing', '--source', 'seen'); p.no(was, 'item-close', 'I2', '--status', 'DECLINED', '--outcome', 'no need', '--quote', 'You may push main'); p.ok('grant', 'G2', *G, 'you may push the tag too')
    q = P(b, 'c80', 'S2'); q.takeover('R2'); q.no(was, 'grant', 'G3', *G, 'you may push the tag too'); p.owner('Please work on something else'); p.ok('open', 'R3', '--title', 'third run', '--log', str(p.log)); p.no(was, 'grant', 'G4', *G, 'you may push the tag too'); p.ok('grant', 'G4', *G, 'work on something else')
    r = P(b, 'c80b'); r.owner('You may push main today'); r.open(); r.task('T1'); P(b, 'c80b', 'S2').takeover(); r.takeover(); r.ok('grant', 'G1', *G, 'You may push main today')


def c81_helpers(b):
    """M02: a helper of an earlier run is recorded for no purpose in the next"""
    p = P(b, 'c81'); p.open(); p.task('T1'); p.finish('T1', 'a1'); p.shut(); p.open('R2'); p.task('T2'); p.ok('andon', 'N1', '--task', 'T2', '--class', 'regression', '--detail', 'odd result')
    for w in ('CHECK', 'AUDIT_ANDON', 'AUDIT_ASSESS', 'SIDE'): p.no('before this run was opened', 'helper', 'a1', '--purpose', w, '--andon', 'N1', '--reason', 'used again')
    p.agent('a2', 'audit-andon for N1', done=True); p.ok('helper', 'a2', '--purpose', 'AUDIT_ANDON', '--andon', 'N1', '--reason', 'its cause')


def c82_model(b):
    """M03: only an Andon about the model, opened for this attempt, explains another model than asked"""
    p = P(b, 'c82'); p.open(); p.task('T1'); d = p.log.with_suffix('') / 'subagents'; d.mkdir(parents=True); acc = ('accept', 'T1', '--by', 'governor', '--reason', 'fine work')
    def go(aid): (d / f'agent-{aid}.jsonl').write_text(json.dumps(dict(type='assistant', message=dict(model='small-1', content=[]))) + '\n'); p.agent(aid, 'Do task T1'); p.ok('start', 'T1', '--worker', aid, '--model', 'big-9'); p.end(aid); p.ok(*ret('T1', p.file('T1.txt'), '--same-file', 'test the worker model'))
    p.ok('andon', 'N0', '--task', 'T1', '--class', 'evidence-mismatch', '--detail', 'odd result'); p.ok('andon-close', 'N0', '--outcome', 'nothing found'); go('a1'); p.no('for this attempt', *acc); p.ok('andon', 'N1', '--task', 'T1', '--class', 'impossible-criterion', '--detail', 'odd result'); p.no('for this attempt', *acc); p.ok('andon', 'N2', '--task', 'T1', '--class', 'evidence-mismatch', '--detail', 'the app took small-1'); p.ok('reject', 'T1', '--by', 'governor', '--reason', 'try big-9'); [(p.agent('j' + n, f'audit-andon for {n}', done=True, says='The app chose another model'), p.ok('helper', 'j' + n, '--purpose', 'AUDIT_ANDON', '--andon', n, '--reason', 'find the cause')) for n in ('N1', 'N2')]; go('a2'); p.no('for this attempt', *acc)
    p.ok('andon', 'N3', '--task', 'T1', '--class', 'evidence-mismatch', '--detail', 'the app took small-1 again'); p.ok(*acc)


def c83_fail_stands(b):
    """M04: close is refused over a FAIL about exactly this version, one task or two, any kind, recorded or hidden as a side helper; a repaired version closes"""
    p = P(b, 'c83'); p.open(); p.task('T1'); p.finish('T1', 'a1'); p.review('r1', says='FAIL: a flaw'); p.no('r1', 'close'); p.ok('helper', 'r1', '--purpose', 'SIDE', '--reason', 'only a look'); p.no('not recorded as a round', 'close'); redo(p, 'T1', 'a2'); p.shut()
    q = P(b, 'c83b'); q.open(); q.task('T1'); q.finish('T1', 'a1'); q.review('r1', says='FAIL: a flaw'); q.ok('round', 'AUDIT', '--by', 'r1'); q.no('said FAIL about exactly this version', 'close'); redo(q, 'T1', 'a2'); q.shut()
    s = P(b, 'c83c'); s.open(); [s.task(t) for t in ('T1', 'T2')]; s.finish('T1', 'a1'); s.finish('T2', 'a2'); s.review('r1'); s.ok('round', 'AUDIT', '--by', 'r1'); s.review('r2', kind='review', says='FAIL: a hole'); s.ok('round', 'REVIEW', '--by', 'r2'); s.no('REVIEW round 1 by r2 said FAIL', 'close')


def c84_words(b):
    """M05: AUDIT_HANDOFF is true only while nothing happened since the handover; AUDIT_COMPLETE is false in a paused run"""
    p = P(b, 'c84'); p.open(); p.task('T1'); stop = lambda w: json.dumps(p.hook('Stop', last_assistant_message=w)); p.ok('wait', 'W1', '--kind', 'QUESTION', '--task', 'T1', '--detail', 'which colour'); p.ok('handoff', '--reason', 'context is full'); assert 'says' not in stop('AUDIT_HANDOFF') and 'says' not in stop('AUDIT_HANDOFF'); p.ok('item', 'I1', '--kind', 'FINDING', '--detail', 'odd thing', '--source', 'seen'); assert 'says AUDIT_HANDOFF' in stop('AUDIT_HANDOFF'); p.ok('handoff', '--reason', 'context is full'); assert 'says' not in stop('AUDIT_HANDOFF'); p.ok('wait-close', 'W1'); assert 'says AUDIT_HANDOFF' in stop('AUDIT_HANDOFF')
    p.owner('pause'); assert 'paused' in stop('ok'); assert 'says AUDIT_COMPLETE' in stop('AUDIT_COMPLETE') and 'block' not in stop('AUDIT_COMPLETE'); assert 'says' not in stop('I wait.')


def c85_optional(b):
    """M06: optional work that something begun or required rests on is shown as work to do; other optional work holds nothing up"""
    O = ('--optional', 'nice to have'); p = P(b, 'c85'); p.open(); p.task('O2', *O); p.task('O1', *O, '--effect-needs', 'O2', '--writes', 's.txt'); p.task('T1', '--writes', 's.txt'); p.task('O3', *O); begin(p, 'O1', 'a1'); p.ok(*ret('O1', p.file('s.txt'))); p.ok('accept', 'O1', '--by', 'governor', '--reason', 'fine work'); v = p.ok('status'); assert any('O2: start' in x for x in v['ready']) and any('O1:' in x for x in v['blocked']) and len(v['optional']) == 1, v
    p.finish('O2', 'a2'); p.ok('join', 'O1'); p.finish('T1', 'a3', file='T1.txt'); p.review('r1'); p.ok('round', 'AUDIT', '--by', 'r1'); p.shut()
    q = P(b, 'c85b'); q.open(); q.task('O1', *O); q.task('T1', '--needs', 'O1'); assert any('O1: start' in x for x in q.ok('status')['ready'])


def c86_older(b):
    """M07: work built on an older version of what it needs, effect or part, cannot be joined, also by the main agent; a first join is no change"""
    for k, rel in (('needs', ('--needs', 'T1')), ('effect', ('--effect-needs', 'T1'))):
        p = P(b, 'c86' + k); p.open(); p.task('T1'); p.finish('T1', 'a1'); p.task('T2', *rel); p.ok('start', 'T2', '--worker', 'governor'); p.ok(*ret('T2', p.file('T2.txt'))); p.agent('k1', 'check T2', done=True); p.ok('accept', 'T2', '--by', 'k1', '--reason', 'fine work'); redo(p, 'T1', 'a2'); p.no('older version of T1', 'join', 'T2'); assert any('T2: try again' in x for x in p.ok('status')['ready']); p.finish('T2', 'a3', same_file='reran the check on the same file')
    p = P(b, 'c86p'); p.open(); p.task('M'); p.task('C', '--parent', 'M'); p.finish('C', 'a1'); accepted(p, 'M', 'a2'); redo(p, 'C', 'a3'); p.no('older version of C', 'join', 'M')
    p = P(b, 'c86f'); p.open(); p.task('T1'); p.task('T2', '--effect-needs', 'T1'); accepted(p, 'T2', 'a1'); p.finish('T1', 'a2'); p.ok('join', 'T2')
    p = P(b, 'c86r'); p.open(); p.task('T1'); p.finish('T1', 'a1'); p.task('T2', '--effect-needs', 'T1'); accepted(p, 'T2', 'a2'); p.ok('reopen', 'T1', '--reason', 'a mistake in it'); p.ok('andon', 'N1', '--task', 'T1', '--class', 'impossible-criterion', '--detail', 'odd result'); p.task('T3'); p.agent('k1', 'check T1: is it covered by T3', done=True); p.ok('replace', 'T1', '--into', 'T3', '--by', 'k1', '--reason', 'smaller'); p.finish('T3', 'a3'); p.no('older version of T3', 'join', 'T2')


def c87_closed(b):
    """M08: a settled Andon or wait stays as it was settled; an unknown one is refused"""
    p = P(b, 'c87'); p.open(); p.task('T1'); p.ok('andon', 'N1', '--task', 'T1', '--class', 'regression', '--detail', 'odd result'); p.ok('andon-close', 'N1', '--outcome', 'the first cause'); p.no('no open Andon N1', 'andon-close', 'N1', '--outcome', 'another cause'); p.no('no open Andon N9', 'andon-close', 'N9', '--outcome', 'another cause'); assert 'the first cause' in (p.cwd / '.IMPLEMENTAUDIT/runs/R1/state.json').read_text(encoding='utf-8'); p.ok('wait', 'W1', '--kind', 'QUESTION', '--task', 'T1', '--detail', 'which colour'); p.ok('wait-close', 'W1'); p.no('no open wait W1', 'wait-close', 'W1'); p.no('no open wait W9', 'wait-close', 'W9')


def c88_links(b):
    """M09: a result, a watched file or the copy of the database that turns into a link is seen, also with the same bytes behind it"""
    p = P(b, 'c88'); p.open(); p.task('T1'); p.file('lib/check.py', 'x = 1\n'); begin(p, 'T1', 'a1'); p.ok(*ret('T1', p.file('d/r.txt'), check='python lib/check.py')); acc = ('accept', 'T1', '--by', 'governor', '--reason', 'fine work')
    def swap(n): (p.cwd / n).rename(p.cwd / (n + '2')); link(p.cwd / (n + '2'), p.cwd / n)
    def back(n): (p.cwd / n).rmdir() if os.name == 'nt' else (p.cwd / n).unlink(); (p.cwd / (n + '2')).rename(p.cwd / n)
    swap('d'); p.no('is a link', *acc); back('d'); swap('lib'); p.no('lib/check.py changed', *acc); back('lib'); p.ok(*acc); p.ok('join', 'T1')
    q = P(b, 'c88b'); q.file('real/check.py', 'x = 1\n'); q.file('other/check.py', 'x = 1\n'); link(q.cwd / 'real', q.cwd / 'lib'); q.open(); q.task('T1'); begin(q, 'T1', 'a1'); assert {'lib/check.py', 'real/check.py'} <= set(q.ok(*ret('T1', q.file('r.txt'), check='python lib/check.py'))['watched']); (q.cwd / 'lib').rmdir() if os.name == 'nt' else (q.cwd / 'lib').unlink(); link(q.cwd / 'other', q.cwd / 'lib'); q.no('lib/check.py changed', *acc)
    c = q.base / 'data/copies'; q.db.write_bytes(b'broken' * 99); c.rename(q.base / 'elsewhere'); inner = next((q.base / 'elsewhere').iterdir()); c.mkdir(); link(inner, c / inner.name); q.no('is a link', 'restore', code=2)


def c89_rounds(b):
    """M10: there is no limit of its own. One that the plan gave itself holds, and only the owner raises it"""
    p = P(b, 'c89'); p.owner('Take five rounds if you need them'); p.open(); p.task('T1'); p.finish('T1', 'a1'); p.review('r1'); assert p.ok('round', 'AUDIT', '--by', 'r1', '--max', '2')['left'] == 1; p.review('r2'); p.no('only the owner raises it', 'round', 'AUDIT', '--by', 'r2', '--max', '99'); p.no('did not write that', 'round', 'AUDIT', '--by', 'r2', '--max', '5', '--quote', 'Take fifty rounds'); assert p.ok('round', 'AUDIT', '--by', 'r2', '--max', '5', '--quote', 'Take five rounds')['left'] == 3


def c90_confirm(b):
    """M11: who confirms outdated work has started after the repair, for needs, effects and parts, and also after a repair in a later round"""
    for k, rel in (('n', ('--needs', 'T1')), ('e', ('--effect-needs', 'T1'))):
        p = P(b, 'c90' + k); p.open(); p.task('T1'); p.finish('T1', 'a1'); p.task('T2', *rel); p.finish('T2', 'a2'); con = lambda h: ('confirm', 'T2', '--by', h, '--reason', 'still holds'); p.ok('reopen', 'T1', '--reason', 'a mistake in it'); p.agent('k0', 'check T2 against T1', done=True); p.file('T1.txt', 'new'); p.finish('T1', 'a3', same_file='reran the check on the same file'); p.no('too early', *con('k0')); p.agent('k1', 'check T2 against T1', done=True); p.ok('andon', 'N1', '--task', 'T1', '--class', 'failed-criterion', '--detail', 'wrong twice'); p.ok('andon-close', 'N1', '--outcome', 'cause found'); redo(p, 'T1', 'a4'); p.no('too early', *con('k1')); p.agent('k2', 'check T2 against T1', done=True); p.ok(*con('k2'))
    p = P(b, 'c90p'); p.open(); p.task('M'); p.task('C', '--parent', 'M'); p.finish('C', 'a1'); p.finish('M', 'a2'); p.ok('reopen', 'C', '--reason', 'a mistake in it'); p.agent('k0', 'check M against C', done=True); p.file('C.txt', 'new'); p.finish('C', 'a3', same_file='reran the check on the same file'); p.no('too early', 'confirm', 'M', '--by', 'k0', '--reason', 'still holds')


def c91_moment(b):
    """the full check of every command sees one moment: many readers while others write report no damage"""
    p = P(b, 'c91'); p.open(); out = []
    def one(n): out.append(p.raw('task', f'W{n}', *T, '--reads-only') if n % 2 else p.raw('status'))
    t = [threading.Thread(target=one, args=(n,)) for n in range(16)]; [x.start() for x in t]; [x.join() for x in t]; bad = [r.stderr for r in out if r.returncode and 'locked' not in r.stderr]; assert not bad, bad; odd = [r.stdout for r in out if 'did not match' in r.stdout or 'NOT WRITTEN' in r.stdout]; assert not odd, odd; assert 'warning' not in p.ok('verify'); f = p.cwd / '.IMPLEMENTAUDIT/runs/R1/state.json'; t = f.read_bytes(); p.ok('export'); assert f.read_bytes() == t, 'an older export was written last'


def c92_floor(b):
    """E01: after another session took the run, its owner's words give nothing in the next run of the first session; words said after that do; the same after a pause"""
    p = P(b, 'c92'); p.owner('You may start'); p.open(); p.task('T1'); p.owner('You may push main today'); P(b, 'c92', 'S2').takeover(); p.open('R2'); p.no('not write that for this run', 'grant', 'G1', *G, 'You may push main today'); p.owner('Now you may push the tag'); p.ok('grant', 'G1', *G, 'you may push the tag')
    p.owner('Push the docs as well'); p.owner('pause'); p.hook('Stop'); p.open('R3'); p.no('not write that for this run', 'grant', 'G2', *G, 'Push the docs as well')


def c93_fail_left(b):
    """E05: a FAIL filed as something else stops the handover; a session that takes over without one finds it as an open finding, for a review and for a check"""
    p = P(b, 'c93'); p.open(); p.task('T1'); p.finish('T1', 'a1'); p.task('T2'); p.work('T2', 'a2'); p.review('r1', 'FAIL: wrong'); p.ok('helper', 'r1', '--purpose', 'SIDE', '--reason', 'just a look')
    p.agent('k1', 'check T2', done=True, says='FAIL: wrong'); p.ok('helper', 'k1', '--purpose', 'SIDE', '--reason', 'just a look')
    q = P(b, 'c93', 'S2'); d = ' '.join(q.takeover()['differences']); assert 'helper r1 said FAIL' in d and 'k1 said FAIL about attempt 1 of T2' in d, d; q.no('takeover-', 'close')
    p = P(b, 'c93b'); p.open(); p.task('T1'); p.finish('T1', 'a1'); p.review('r1', 'FAIL: wrong'); p.ok('helper', 'r1', '--purpose', 'SIDE', '--reason', 'just a look'); p.no('hides no FAIL', 'handoff', '--reason', 'context is full'); p.log.rename(p.log.with_suffix('.old')); assert 'cannot be read' in ' '.join(P(b, 'c93b', 'S2').takeover()['differences'])


def c94_contents(b):
    """E02: other contents under the same names are seen at takeover: changed, new and staged files"""
    for n, f in enumerate(('a.txt', 'new.txt', 'staged.txt')):
        p = P(b, f'c94{n}'); git = lambda *a: subprocess.run(['git', '-C', str(p.cwd), '-c', 'user.name=x', '-c', 'user.email=x@example.invalid', '-c', 'core.autocrlf=false', *a], check=True, capture_output=True)
        git('init', '-q'); [p.file(x, 'one') for x in ('a.txt', 'staged.txt')]; git('add', 'a.txt', 'staged.txt'); git('commit', '-qm', 'x'); p.open(); p.task('T1'); p.ok('wait', 'W1', '--kind', 'QUESTION', '--task', 'T1', '--detail', 'which colour')
        [p.file(x, 'two') for x in ('a.txt', 'new.txt', 'staged.txt')]; git('add', 'staged.txt'); p.file('staged.txt', 'work'); state = p.ok('handoff', '--reason', 'context is full')['state']; p.file(f, 'six')
        if f == 'staged.txt': git('add', f); p.file(f, 'work')
        d = P(b, f'c94{n}', 'S2').ok('open', 'R1', '--title', 'R1', '--state', state, '--log', str(P(b, f'c94{n}', 'S2').log)).get('differences', []); assert any('uncommitted files' in x for x in d), (f, d)


def c95_small(b):
    """E03 E04 E06 E07: empty or odd owner, tracker, model; a hook for another event; an open Andon stops confirm; a folder where a file was missing"""
    p = P(b, 'c95'); p.open(); p.task('T1'); p.task('T2', '--needs', 'T1'); p.ok('item', 'I1', '--kind', 'FINDING', '--detail', 'odd thing', '--source', 'seen')
    for o, t in (('   ', 'issue 7'), ('Sam Lee', 'none'), ('evil\x07', 'issue 7')): p.no('', 'item-close', 'I1', '--status', 'DEFERRED', '--outcome', 'next release', '--owner', o, '--tracker', t)
    p.agent('a1', 'Do task T1'); p.no('control char', 'start', 'T1', '--worker', 'a1', '--model', 'bad\x07')
    for e in ({}, dict(hook_event_name='PreToolUse')): x = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(flow.HERE / 'hooks.py')], input=json.dumps(dict(session_id='S1', **e)).encode(), capture_output=True, env=p.env); assert b'NOTHING CHECKED' in x.stdout.upper(), x
    p.finish('T1', 'a2'); p.finish('T2', 'a3'); p.ok('reopen', 'T1', '--reason', 'found a fault'); p.finish('T1', 'a4', same_file='reran the check on the same file'); p.ok('andon', 'N1', '--task', 'T2', '--class', 'regression', '--detail', 'odd result'); p.agent('k1', 'check T2', done=True); p.no('Andon N1', 'confirm', 'T2', '--by', 'k1', '--reason', 'still holds')
    p.task('T3'); p.agent('a5', 'Do task T3'); p.ok('start', 'T3', '--worker', 'a5'); p.end('a5'); p.file('out3.txt', 'x'); p.ok(*ret('T3', 'out3.txt', check='test ! -e ghost.txt')); (p.cwd / 'ghost.txt').mkdir(); p.no('ghost.txt', 'accept', 'T3', '--by', 'governor', '--reason', 'fine work')


if __name__ == '__main__': flow.main({k: v for k, v in globals().items() if k[:1] == 'c' and k[1:3].isdigit()})
