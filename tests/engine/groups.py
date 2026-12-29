"""Rule groups A1 to A10: for every rule a case that is refused and one that passes.
usage: python -X utf8 tests/engine/groups.py SCRATCH [name ...]"""
import datetime, json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import flow
from flow import P, link

SOON = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=3)).strftime('%Y-%m-%dT%H:%M:%SZ')
FAR = '2099-01-01T00:00:00Z'
Q = ('--place', 'github.com/o/r', '--quote', 'you may do this for me')


def soon(s): return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=s)).strftime('%Y-%m-%dT%H:%M:%SZ')


def past(t):
    """Waits by the clock that the engine reads. A virtual machine may set it back."""
    while soon(0) <= t: time.sleep(.2)


def c30_fixes(b):
    """#18: a helper of an earlier run, a small-letter fail, a pause next to a broken database"""
    p = P(b, 'c30'); p.open(); p.task('T1'); p.agent('a1', 'Do task T1', done=True); p.finish('T1', 'a2'); p.ok('helper', 'a1', '--purpose', 'SIDE', '--reason', 'extra'); p.agent('late', 'Do task T1', done=True); p.ok('helper', 'late', '--purpose', 'SIDE', '--reason', 'extra'); p.shut()
    p.open('R2'); p.task('T1', '--reads-only'); p.no('before this run', 'start', 'T1', '--worker', 'late')
    p.ok('start', 'T1', '--worker', 'governor'); p.ok('return', 'T1', '--result', 'done it', '--check', 'read it', '--file', p.file('r.txt')); p.agent('f1', 'check T1', done=True, says='fail: wrong'); p.agent('f2', 'check T1', done=True); p.no('said FAIL', 'accept', 'T1', '--by', 'f2', '--reason', 'fine now')
    p.db.write_bytes(b'broken'); p.owner('pause'); p.owner('what is open?'); p.free('Paused by the owner')


def c31_a1(b):
    """A1: each criterion its own PASS with evidence; doubt behind PASS; empty file; link in the path"""
    p = P(b, 'c31'); p.open(); p.task('T1', '--criterion', 'C1=file is there', '--criterion', 'C2=has two lines'); p.agent('a1', 'Do task T1'); p.ok('start', 'T1', '--worker', 'a1'); p.end('a1')
    ret = lambda f: ('return', 'T1', '--result', 'written', '--check', 'read it', '--file', f)
    p.no('is empty', *ret(p.file('e.txt', ' \n'))); (p.base / 'out').mkdir(); (p.base / 'out/x.txt').write_text('x'); (p.cwd / 'real').mkdir(); p.file('real/x.txt'); link(p.cwd / 'real', p.cwd / 'ln'); p.no('is a link', *ret('ln/x.txt')); p.no('outside', *ret('../out/x.txt')); p.ok(*ret(p.file('T1.txt')))
    p.no('nothing about criterion C1', 'accept', 'T1', '--by', 'governor', '--reason', 'read it'); p.no('nothing about criterion C2', 'accept', 'T1', '--by', 'governor', '--reason', 'read it', '--criterion', 'C1=PASS it is there')
    p.no('is FAIL', 'accept', 'T1', '--by', 'governor', '--reason', 'read it', '--criterion', 'C1=PASS it is there', '--criterion', 'C2=FAIL one line'); p.no('says nothing', 'accept', 'T1', '--by', 'governor', '--reason', 'read it', '--criterion', 'C1=PASS', '--criterion', 'C2=PASS two')
    p.agent('k1', 'check T1', done=True, says='PASS\nC1: PASS saw it\nC2: PASS two lines\nI could not verify the second line.'); assert 'but also' in p.ok('accept', 'T1', '--by', 'k1', '--reason', 'checked')['read'][0]; p.ok('join', 'T1'); p.shut()
    q = P(b, 'c31b'); q.open(); q.task('T1', '--criterion', 'C1=works'); q.work('T1', 'a1'); q.agent('k1', 'check T1', done=True, says='PASS\nall good'); q.no('has to write a line', 'accept', 'T1', '--by', 'k1', '--reason', 'checked'); q.agent('k2', 'check T1', done=True, says='PASS\n- C1: PASS ran it, no test failed'); q.ok('accept', 'T1', '--by', 'k2', '--reason', 'checked')


def c32_a2(b):
    """A2, A4: instructions, decisions, findings and what remains"""
    p = P(b, 'c32'); p.owner('Please keep the old button blue'); p.open(); p.task('T1')
    p.no('did not write that', 'item', 'I1', '--kind', 'INSTRUCTION', '--detail', 'button', '--source', 'make the button red'); p.ok('item', 'I1', '--kind', 'INSTRUCTION', '--detail', 'button stays blue', '--source', 'keep the old button blue'); p.ok('item', 'F1', '--kind', 'FINDING', '--detail', 'typo in title', '--source', 'review'); p.ok('item', 'D1', '--kind', 'DECISION', '--detail', 'which name', '--source', 'T1')
    p.no('name the finished task', 'item-close', 'I1', '--status', 'DONE', '--outcome', 'kept', '--task', 'T1'); p.finish('T1', 'a1'); p.no('INSTRUCTION I1', 'close'); p.free('DECISION D1'); p.ok('item-close', 'I1', '--status', 'DONE', '--outcome', 'kept', '--task', 'T1')
    p.no('only the owner', 'item-close', 'D1', '--status', 'DONE', '--outcome', 'name is X'); p.owner('Call it Falcon please'); p.ok('item-close', 'D1', '--status', 'DONE', '--outcome', 'Falcon', '--quote', 'Call it Falcon'); p.blocked('FINDING F1')
    p.no('--owner and --tracker', 'item-close', 'F1', '--status', 'DEFERRED', '--outcome', 'later on'); p.no('only the owner', 'item-close', 'F1', '--status', 'DECLINED', '--outcome', 'not needed'); p.owner('Leave this for later'); p.ok('item-close', 'F1', '--status', 'DEFERRED', '--outcome', 'next release', '--owner', 'the owner', '--tracker', 'issue 7', '--quote', 'Leave this for later'); p.shut()


def c33_a3(b):
    """A3: a full claim needs full coverage"""
    p = P(b, 'c33'); p.open(); p.task('T1'); p.ok('claim', 'K1', '--detail', 'all files read'); p.finish('T1', 'a1'); p.no('claim K1', 'close'); full = ('claim-close', 'K1', '--status', 'VERIFIED', '--task', 'T1')
    p.no('PARTIAL', *full, '--seen', '3', '--total', '9'); p.no('PARTIAL', *full, '--seen', '9', '--total', '9', '--truncated'); p.no('PARTIAL', *full); p.no('not possible', *full, '--seen', '9', '--total', '3'); p.no('says nothing', 'claim-close', 'K1', '--status', 'PARTIAL', '--task', 'T1', '--seen', '3', '--total', '9'); p.ok(*full, '--seen', '9', '--total', '9'); p.shut()


def c34_a5_a9(b):
    """A5, A9: rounds have a limit, a review holds for one version, a FAIL stands, budget of attempts, model, other runs"""
    p = P(b, 'c34'); p.open(); p.task('T1', '--budget', '2'); p.task('T2'); p.finish('T2', 'x1')
    for n in (1, 2): p.work('T1', f'a{n}', same_file='reran the check on the same file'); p.ok('reject', 'T1', '--by', 'governor', '--reason', 'wrong again')
    p.blocked('all 2 attempts are used'); p.agent('a3', 'Do task T1'); p.no('attempts are used', 'start', 'T1', '--worker', 'a3'); p.end('a3'); p.ok('helper', 'a3', '--purpose', 'SIDE', '--reason', 'too many')
    p.ok('andon', 'N1', '--task', 'T1', '--class', 'impossible-criterion', '--detail', 'task is wrong'); p.task('T3'); p.agent('k1', 'check T1: does T3 cover it?', done=True); p.ok('replace', 'T1', '--into', 'T3', '--reason', 'clearer', '--by', 'k1'); p.ok('andon-close', 'N1', '--disposition', 'REPLACED', '--outcome', 'replaced by T3'); p.finish('T3', 'a4')
    p.no('last independent review', 'close'); order = p.review('r1', 'FAIL: title missing'); p.no('fresh helper', 'round', 'AUDIT', '--by', 'governor'); assert p.ok('round', 'AUDIT', '--by', 'r1', '--max', '2')['verdict'] == 'FAIL'
    p.review('r2'); p.no('about exactly this version', 'round', 'AUDIT', '--by', 'r2'); p.ok('helper', 'r2', '--purpose', 'SIDE', '--reason', 'asked too early')
    p.ok('reopen', 'T3', '--reason', 'title missing'); p.file('T3.txt', 'new'); p.agent('a5', 'Do task T3'); p.ok('start', 'T3', '--worker', 'a5'); p.end('a5'); p.ok('return', 'T3', '--result', 'title added', '--check', 'read it', '--file', 'T3.txt'); p.ok('accept', 'T3', '--by', 'governor', '--reason', 'title is there'); p.ok('join', 'T3')
    assert p.review('r3') != order; p.ok('round', 'AUDIT', '--by', 'r3'); p.shut()
    q = P(b, 'c34b'); q.open(); q.task('T1'); q.work('T1', 'a1'); q.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); q.ok('join', 'T1')
    for n in (1, 2): q.task(f'S{n}'); q.finish(f'S{n}', f's{n}'); q.review(f'r{n}', 'FAIL: no'); q.ok('round', 'AUDIT', '--by', f'r{n}', '--max', '2')
    q.task('S3'); q.finish('S3', 's3'); q.review('r3'); q.no('are used up', 'round', 'AUDIT', '--by', 'r3'); q.no('Only the owner raises', 'round', 'AUDIT', '--by', 'r3', '--max', '3'); q.owner('One more round is fine with me'); q.no('two AUDIT rounds failed', 'round', 'AUDIT', '--by', 'r3', '--max', '3', '--quote', 'One more round is fine'); q.ok('andon', 'NR', '--task', 'S3', '--class', 'evidence-mismatch', '--detail', 'two reviews failed'); q.ok('andon-close', 'NR', '--outcome', 'the cause was removed'); q.ok('round', 'AUDIT', '--by', 'r3', '--max', '3', '--quote', 'One more round is fine'); q.shut()
    m = P(b, 'c34m'); m.open(); m.task('T1'); d = m.log.with_suffix('') / 'subagents'; d.mkdir(parents=True); (d / 'agent-a1.jsonl').write_text(json.dumps(dict(type='assistant', message=dict(model='small-1', content=[]))) + '\n'); m.agent('a1', 'Do task T1'); m.ok('start', 'T1', '--worker', 'a1', '--model', 'big-9'); m.end('a1'); m.ok('return', 'T1', '--result', 'written', '--check', 'read it', '--file', m.file('T1.txt')); m.no('the app says small-1', 'accept', 'T1', '--by', 'governor', '--reason', 'fine work'); m.ok('andon', 'N1', '--task', 'T1', '--class', 'evidence-mismatch', '--detail', 'smaller model used'); m.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work')
    o = P(b, 'c34m', 'S2'); assert o.open('R2')['other_open_runs'] == ['R1']


def c35_a6(b):
    """A6: background jobs, next look, rehearsal; waits with a time"""
    p = P(b, 'c35'); p.open(); p.task('T1'); p.task('T0'); j = lambda i, *a, stop='kill pid 77', until=FAR, look='30': ('job', i, '--task', 'T1', '--intent', 'long test', '--stop', stop, '--look', look, '--until', until, *a)
    p.no('programs of others', *j('J1', stop='taskkill /IM python.exe')); p.no('programs of others', *j('J1', stop='pkill python')); p.no('in the past', *j('J1', until='2020-01-01T00:00:00Z')); p.no('not a time', *j('J1', until='tomorrow')); p.no('small rehearsal', *j('J1', '--scarce', '--rehearsal', 'T0')); p.finish('T0', 'a0')
    p.ok(*j('J1', '--scarce', '--rehearsal', 'T0')); p.ok('wait', 'W1', '--kind', 'QUESTION', '--task', 'T1', '--detail', 'which colour'); p.free('job J1'); end = soon(8); p.ok(*j('J2', until=end)); p.no('when to look again', 'wait', 'W2', '--kind', 'OUTSIDE', '--task', 'T0', '--detail', 'quota'); past(end); p.blocked('job J2: its time is over'); p.ok('job-look', 'J2', '--until', FAR); p.free('job J2'); p.no('job J1', 'close'); p.ok('job-end', 'J1', '--status', 'ENDED', '--outcome', 'green', '--no-witness', 'no file kept'); p.ok('job-end', 'J2', '--status', 'STOPPED', '--outcome', 'not needed any more', '--no-witness', 'no file kept'); p.no('no running job', 'job-end', 'J2', '--status', 'ENDED', '--outcome', 'twice')
    p.ok('wait-close', 'W1'); p.ok('wait', 'W3', '--kind', 'OUTSIDE', '--task', 'T1', '--detail', 'quota', '--probe', (end := soon(8))); p.free('quota'); past(end); p.blocked('look again at W3'); p.ok('wait-probe', 'W3', '--probe', FAR); p.free('quota')


def c36_a7(b):
    """A7: outside effects: permission, unknown stays unknown, no blind repeat"""
    p = P(b, 'c36'); p.open(); p.owner('Yes, you may do this for me.'); p.task('T1'); p.finish('T1', 'a1'); g = lambda i, act, *a: p.ok('grant', i, '--action', act, '--target', 'main', '--until', '2099-01-01', *Q, *a)
    p.no('no grant', 'effect', 'E1', '--grant', 'G1', '--undo', 'put the old commit back', '--before', 'main is abc'); g('G1', 'push'); g('G2', 'merge', '--forbid'); p.no('forbidden', 'effect', 'E2', '--grant', 'G2', '--undo', 'put the old commit back', '--before', 'open pull request'); p.ok('effect', 'E1', '--grant', 'G1', '--undo', 'put the old commit back', '--before', 'main is abc'); p.blocked('effect E1 is INTENT'); p.ok('effect-end', 'E1', '--status', 'UNKNOWN'); p.blocked('effect E1 is UNKNOWN'); p.no('E1 is still UNKNOWN', 'effect', 'E3', '--grant', 'G1', '--undo', 'put the old commit back', '--before', 'main is abc'); p.no('E1 is UNKNOWN', 'close')
    p.no('saved proof', 'effect-end', 'E1', '--status', 'DONE'); p.no('does not exist', 'effect-end', 'E1', '--status', 'DONE', '--after', 'main is def', '--witness', 'nothing.txt'); p.ok('effect-end', 'E1', '--status', 'DONE', '--after', 'main is def', '--witness', p.file('proof.txt')); p.no('no open effect', 'effect-end', 'E1', '--status', 'FAILED', '--after', 'main is abc', '--witness', 'proof.txt'); p.shut()


def c37_a8(b):
    """A8: ready work blocks the handover; the packet is computed; the next session owes audit-state"""
    p = P(b, 'c37'); p.open(); p.task('T1'); p.no('no way out', 'handoff', '--reason', 'context is full'); p.ok('wait', 'W1', '--kind', 'QUESTION', '--task', 'T1', '--detail', 'which colour'); h = p.ok('handoff', '--reason', 'context is full'); assert any('which colour' in x for x in h['open']['waiting'])
    q = P(b, 'c37', 'S2'); q.no('no handover with this state', 'open', 'R1', '--title', 'x1', '--log', str(q.log), '--state', '0' * 64); q.ok('open', 'R1', '--title', 'x1', '--log', str(q.log), '--state', h['state']); q.blocked('audit-state'); q.no('no way out', 'handoff', '--reason', 'context is full')


def c38_parts(b):
    """A10: parts and wholes, preparing while the last step waits, circles"""
    p = P(b, 'c38'); p.open(); p.task('T0'); p.task('T1', '--effect-needs', 'T0'); p.task('P1', '--parent', 'T1'); p.task('P2', '--parent', 'P1'); p.no('need itself', 'task', 'P3', '--title', 'part', '--target', 'the file', '--checker', 'read', '--consumer', 'owner', '--capacity', 'one', '--goal', 'g1', '--writes', 'P3.txt', '--parent', 'T1', '--needs', 'T1')
    p.work('T1', 'a1'); p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); v = p.ok('status'); assert any('last step waits for T0, P1' in x for x in v['blocked']), v; p.no('before T0, P1', 'join', 'T1'); p.finish('T0', 'a0'); p.no('before P1', 'join', 'T1'); p.work('P1', 'a2'); p.ok('accept', 'P1', '--by', 'governor', '--reason', 'fine work'); p.no('before P2', 'join', 'P1'); p.finish('P2', 'a3'); p.ok('join', 'P1'); p.ok('join', 'T1'); p.no('takes no new parts', 'task', 'P9', '--title', 'part', '--target', 'the file', '--checker', 'read', '--consumer', 'owner', '--capacity', 'one', '--goal', 'g1', '--reads-only', '--parent', 'T1'); assert p.ok('plan')['open'] == 0


def c39_room(b):
    """A10: free places and writers; both rules together with zero, one and unknown helpers"""
    p = P(b, 'c39'); p.ok('open', 'R1', '--title', 'the trial', '--log', str(p.log), '--room', '1'); p.task('T1', '--writes', 'src'); p.task('T2', '--writes', 'src/a.py'); p.task('T3', '--reads-only'); p.no('name every file', 'task', 'T9', '--title', 'late', '--target', 'the file', '--checker', 'read', '--consumer', 'owner', '--capacity', 'one', '--goal', 'g1')
    p.blocked('T1: start'); p.agent('a1', 'Do task T1'); p.ok('start', 'T1', '--worker', 'a1'); p.free('a1 is under way'); v = p.ok('status')['blocked']; assert 'T2: waits for T1' in v[0] and 'waits for a free place' in v[1], v; p.agent('a2', 'Do task T3'); p.no('free place', 'start', 'T3', '--worker', 'a2'); p.blocked('Helpers without a record: a2'); p.end('a2'); p.ok('helper', 'a2', '--purpose', 'SIDE', '--reason', 'started too early')
    p.end('a1'); p.ok('return', 'T1', '--result', 'written', '--check', 'read it', '--file', p.file('src/b.py')); p.agent('a3', 'Do task T2'); p.no('also writes', 'start', 'T2', '--worker', 'a3'); p.end('a3'); p.ok('helper', 'a3', '--purpose', 'SIDE', '--reason', 'started too early'); p.blocked('T1: check'); p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); p.ok('join', 'T1'); p.blocked('T2: start')
    p.agent('a4', 'Do task T2'); p.ok('start', 'T2', '--worker', 'a4'); p.log.write_text('{"type":"strange"}\n'); p.ok('lost', 'T2', '--reason', 'log is gone'); p.ok('start', 'T2', '--worker', 'a5'); p.no('free place', 'start', 'T3', '--worker', 'a6'); p.ok('lost', 'T2', '--reason', 'log is gone'); p.ok('start', 'T3', '--worker', 'a6')
    q = P(b, 'c39b'); q.open(); q.task('T1', '--writes', 'src'); q.agent('z1', 'Do task T1'); q.ok('start', 'T1', '--worker', 'z1'); q.ok('lost', 'T1', '--reason', 'no answer for long'); q.agent('z2', 'Do task T1'); q.no('z1 still runs', 'start', 'T1', '--worker', 'z2'); q.end('z1'); q.ok('start', 'T1', '--worker', 'z2')
    q.task('T2', '--reads-only'); q.agent('z3', 'Do task T2'); q.ok('start', 'T2', '--worker', 'z3'); q.end('z3'); q.no('in the hands of T1', 'return', 'T2', '--result', 'found it', '--check', 'read it', '--file', q.file('src/a.py')); q.ok('return', 'T2', '--result', 'found it', '--check', 'read it', '--file', q.file('report.txt'))


def c43_no_false_wait(b):
    """A10: a task never waits for a file whose holder waits for it; begun optional work is finished; a held task alone never lets the agent stop"""
    p = P(b, 'c43'); p.open(); p.task('T2', '--writes', 'a.txt'); p.task('T1', '--writes', 'a.txt', '--effect-needs', 'T2'); p.work('T1', 'a1', file='b.txt'); p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); p.blocked('T2: start'); p.finish('T2', 'a2', file='a.txt'); p.ok('join', 'T1')
    q = P(b, 'c43b'); q.open(); q.task('O1', '--writes', 'a.txt', '--optional', 'nice to have'); q.task('T2', '--writes', 'a.txt'); q.work('O1', 'a1', file='a.txt'); q.blocked('O1: check the return'); q.ok('reject', 'O1', '--by', 'governor', '--reason', 'not good'); q.blocked('T2: start'); v = q.ok('status'); assert any('O1' in x for x in v['optional']), v


def c44_no_stands(b):
    """A1, A5, A9: a reviewer's unrecorded FAIL stands; doubt is shown at every yes; claims open again with their task"""
    p = P(b, 'c44'); p.open(); p.task('T1'); p.task('T2'); p.ok('claim', 'K1', '--detail', 'all files read'); p.finish('T1', 'a1'); p.finish('T2', 'a2'); p.ok('claim-close', 'K1', '--status', 'VERIFIED', '--task', 'T1', '--seen', '2', '--total', '2')
    p.review('r1', 'FAIL: T2 is thin'); p.ok('helper', 'r1', '--purpose', 'SIDE', '--reason', 'a look at it'); p.review('r2'); p.no('r1 said FAIL', 'round', 'AUDIT', '--by', 'r2'); assert p.ok('reopen', 'T1', '--reason', 'was wrong')['open_again'] == ['K1']; p.no('claim K1', 'close')
    q = P(b, 'c44b'); q.open(); q.task('T1'); q.task('T2'); q.ok('andon', 'N1', '--task', 'T1', '--class', 'impossible-criterion', '--detail', 'too big'); q.agent('k1', 'check T1: does T2 cover it?', done=True, says='PASS. The second half was not checked.'); assert 'but also' in q.ok('replace', 'T1', '--into', 'T2', '--reason', 'one is enough', '--by', 'k1')['read'][0]


def c45_words(b):
    """R11: closing words in the last message that the store does not confirm"""
    p = P(b, 'c45'); p.open(); p.task('T1'); p.ok('wait', 'W1', '--kind', 'QUESTION', '--task', 'T1', '--detail', 'which colour'); stop = lambda t: p.hook('Stop', last_assistant_message=t)
    assert 'says AUDIT_COMPLETE' in stop('All fine.\n\nAUDIT_COMPLETE\n')['reason']; assert 'decision' not in stop('I will write AUDIT_COMPLETE at the end.'); assert 'decision' not in stop('Example:\n```\nAUDIT_COMPLETE\n```\n'); assert 'AUDIT_HANDOFF' in stop('**AUDIT_HANDOFF**')['reason']; p.ok('handoff', '--reason', 'context is full'); assert 'decision' not in stop('AUDIT_HANDOFF')
    p.owner('pause'); o = stop('AUDIT_COMPLETE'); assert 'decision' not in o and 'not true' in o['systemMessage'], o


def c47_one_folder(b):
    """hooks, commands and Obeya share one notes folder, also when the app gives a plugin folder to hooks only"""
    p = P(b, 'c47'); [p.env.pop(k, None) for k in ('IA_DATA', 'CLAUDE_PLUGIN_DATA')]; h = p.base / 'home'; h.mkdir(); p.env.update(HOME=str(h), USERPROFILE=str(h)); tool = p.env; p.env = dict(tool, CLAUDE_PLUGIN_DATA=str(p.base / 'plugin'))
    p.hook('SessionStart', source='startup'); app, p.env = p.env, tool; p.ok('open', 'R1', '--title', 'the trial'); p.task('T1'); p.env = app; p.blocked('T1: start'); p.env = tool; p.db.write_bytes(b'broken'); p.ok('restore'); p.ok('verify'); assert not (p.base / 'plugin').exists()


def c46_schema(b):
    """17, 9: the database itself refuses a value outside its list, also past the commands"""
    import sqlite3
    p = P(b, 'c46'); p.open(); p.task('T1'); con = sqlite3.connect(p.db); con.execute('pragma foreign_keys=on')
    for q in ("update runs set status='MAYBE'", "update tasks set status='ALMOST'", "insert into andon values('R1','N','T1','c','d','PERHAPS','')", "insert into claims values('R1','K','d','VERIFIED','T1',3,9,0,'')", "insert into claims values('R1','K','d','VERIFIED','T1',9,9,1,'')", "insert into items values('R1','I','FINDING','d','s','DEFERRED','o','','','')", "insert into waits values('R1','W','OUTSIDE','d','T1','','OPEN')", "insert into verdicts values('R1','T1',1,'C1','PENDING','e')", "update events set data='{}'", "delete from events"):
        try: con.execute(q); raise AssertionError('accepted: ' + q)
        except sqlite3.DatabaseError: con.rollback()
    con.close(); p.ok('verify')


def c40_order(b):
    """A10: finish first; a new goal gives a warning, never a refusal"""
    p = P(b, 'c40'); p.open(); p.task('A1'); p.task('A2'); p.task('B1', '--goal', 'second goal'); p.task('B0', '--goal', 'third goal'); p.work('A1', 'a1'); v = p.ok('status')['ready']; assert [x[:2] for x in v] == ['A1', 'A2', 'B0', 'B1'], v; p.agent('b1', 'Do task B1'); assert 'A1' in p.ok('start', 'B1', '--worker', 'b1')['warning']; p.ok('accept', 'A1', '--by', 'governor', '--reason', 'fine work'); assert p.ok('status')['ready'][0].startswith('A1: join'); p.ok('join', 'A1'); p.agent('a2', 'Do task A2'); assert 'warning' not in p.ok('start', 'A2', '--worker', 'a2')


def c41_outdated(b):
    """A10: a changed result outdates what was built on it, nothing else; two writers of one file need a reason"""
    p = P(b, 'c41'); p.open(); p.task('T1'); p.task('T2', '--needs', 'T1'); p.task('T3', '--needs', 'T2'); p.task('U1'); [p.finish(t, 'w' + t) for t in ('T1', 'T2', 'T3', 'U1')]; r = p.ok('reopen', 'T1', '--reason', 'a mistake in it'); assert r['check_again'] == ['T2', 'T3'], r; p.blocked('T1: try again'); v = p.ok('status'); assert 'U1' in v['done'] and 'T2' not in v['done']
    p.agent('k0', 'check T2 against the new T1', done=True); p.no('before T1', 'confirm', 'T2', '--by', 'k0', '--reason', 'still holds'); p.file('T1.txt', 'new'); p.agent('n1', 'Do task T1'); p.ok('start', 'T1', '--worker', 'n1'); p.end('n1'); p.ok('return', 'T1', '--result', 'mended', '--check', 'read it', '--file', 'T1.txt'); p.ok('accept', 'T1', '--by', 'governor', '--reason', 'fine work'); p.ok('join', 'T1')
    p.no('fresh helper', 'confirm', 'T2', '--by', 'governor', '--reason', 'still holds'); p.no('too early', 'confirm', 'T2', '--by', 'k0', '--reason', 'still holds'); p.ok('helper', 'k0', '--purpose', 'CHECK', '--reason', 'came before the repair'); p.agent('k1', 'check T2 against the new T1', done=True); p.ok('confirm', 'T2', '--by', 'k1', '--reason', 'still holds'); p.no('already served', 'confirm', 'T3', '--by', 'k1', '--reason', 'still holds'); p.ok('reopen', 'T3', '--reason', 'does not hold'); p.blocked('T3: try again')
    q = P(b, 'c41b'); q.open(); q.task('T1', '--writes', 's.txt'); q.finish('T1', 'a1', file='s.txt'); q.task('T2', '--writes', 's.txt', '--needs', 'T1'); q.agent('a2', 'Do task T2'); q.ok('start', 'T2', '--worker', 'a2'); q.end('a2'); q.ok('return', 'T2', '--result', 'extended', '--check', 'read it', '--file', q.file('s.txt', 'longer')); q.ok('accept', 'T2', '--by', 'governor', '--reason', 'fine work'); q.no('already joined by T1', 'join', 'T2'); q.ok('join', 'T2', '--over', 'T2 extends the file of T1'); q.review('r1'); q.ok('round', 'AUDIT', '--by', 'r1'); q.shut()


def c42_plan(b):
    """A10: longest chain, unknown without times; four skills by name; unknown options"""
    p = P(b, 'c42'); p.open(); p.task('T1', '--minutes', '10'); p.task('T2', '--needs', 'T1', '--minutes', '20'); p.task('T3', '--minutes', '30'); r = p.ok('plan'); assert r['longest_chain'] == ['T1', 'T2'] and r['minutes']['longest_chain'] == 30 and r['minutes']['at_least'] == 0.5, r; p.task('T4'); assert p.ok('plan')['minutes'] == 'unknown'
    p.agent('h1', 'audit-andon for N1', done=True); p.no('name the Andon', 'helper', 'h1', '--purpose', 'AUDIT_ANDON', '--reason', 'cause'); p.ok('andon', 'N1', '--task', 'T1', '--class', 'impossible-criterion', '--detail', 'odd result'); p.no('no Andon N7', 'helper', 'h1', '--purpose', 'AUDIT_ANDON', '--reason', 'cause', '--andon', 'N7'); p.ok('helper', 'h1', '--purpose', 'AUDIT_ANDON', '--reason', 'cause', '--andon', 'N1', '--task', 'T1'); p.no('unrecognized', 'status', '--no-such-option', code=2); assert not list(p.cwd.glob('--*'))


if __name__ == '__main__': flow.main({k: v for k, v in globals().items() if k[:1] == 'c' and k[1:3].isdigit()})
