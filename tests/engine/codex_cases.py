"""Runs on made-up Codex logs, by the record shapes of real ones (0.177 to 0.180). Real commands, each as its own process."""
import json, os, sqlite3, pathlib, re, subprocess, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import flow
from flow import HERE, P
sys.path.insert(0, str(HERE)); import hostlog

ME = '01a20000-0000-7000-8000-0000000000aa'


class C(P):
    """The same moves as in flow.P, written the way Codex writes them."""
    def __init__(self, base, name):
        self.n = 0; self.ids = {}; self.day = base / name / 'codex/sessions/2026/12/28'; self.day.mkdir(parents=True, exist_ok=True); self.top = self.day / f'rollout-2026-12-28T10-00-00-{ME}.jsonl'
        self.put(self.top, 'session_meta', id=ME, session_id=ME, cwd='x', cli_version='0.180.0')
        super().__init__(base, name, sid=ME); self.log = self.top; self.owner('Please do the work'); self.env['CODEX_HOME'] = str(base / name / 'codex')

    def put(self, f, kind, **p):
        with open(f, 'a', encoding='utf-8') as h: h.write(json.dumps(dict(timestamp='2026-12-28T10:00:00Z', type=kind, payload=p), ensure_ascii=False) + '\n')

    def rec(self, **r): pass

    def owner(self, t, who='user'): self.put(self.top, 'response_item', type='message', role='user', content=[dict(type='input_text', text=t)], internal_chat_message_metadata_passthrough=dict(content_item_metadata=[dict(provenance=dict(type=who))]))

    def compact(self): self.n += 1; self.put(self.top, 'compacted', compaction_response_id=f'resp_{self.n}', message='')

    def spawn(self, name, done=False, says='PASS: looked at it'):
        self.n += 1; c = f'call_{self.n}'; kid = f'01a2b981-0000-7000-8000-{self.n:012d}'; f = self.day / f'rollout-2026-12-28T10-01-{self.n:02d}-{kid}.jsonl'; self.ids[name] = f
        self.put(self.top, 'response_item', type='function_call', name='spawn_agent', call_id=c, arguments=json.dumps(dict(task_name=name, message='gAAAAB' + 'x' * 300, fork_turns='none')))
        self.put(self.top, 'response_item', type='function_call_output', call_id=c, output=json.dumps(dict(task_name='/root/' + name)))
        self.put(f, 'session_meta', id=kid, parent_thread_id=ME, agent_path='/root/' + name); self.put(f, 'event_msg', type='task_started', turn_id='t'); self.put(f, 'turn_context', model='gpt-x')
        if done: self.back(name, says)
        return name

    def back(self, name, says='PASS: looked at it'): self.put(self.ids[name], 'event_msg', type='task_complete', last_agent_message=says)

    def used(self, name, words, answer, code=0):
        self.put(self.ids[name], 'response_item', type='custom_tool_call', call_id='u1', name='exec', input=words); self.put(self.ids[name], 'response_item', type='custom_tool_call_output', call_id='u1', output=[dict(type='input_text', text=json.dumps(dict(exit_code=code, output=answer)))])

    def run(self, *a, **env): return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'run.py'), '--cwd', str(self.cwd), '--session', self.sid, *a], capture_output=True, text=True, encoding='utf-8', env=dict(self.env, **env), timeout=50)

    def name(self, text): return re.search(r'name \(task_name\) is "(\w+)"', text)[1]


def c140_codex_way(b):
    """The golden path on Codex: the log is found by the session number, the engine says how each helper has to be called, and takes no other"""
    p = C(b, 'c140'); p.plain = True; r = p.ok('open', 'R1', '--title', 'the trial'); assert r['log'] == 'known', r
    p.no('letters and digits only', 'task', 'T-1', '--title', 'one more look', '--reads-only'); p.task('T1'); p.task('T2'); p.task('T10')
    p.no('no helper do_task_t1', 'start', 'T1', '--worker', 'do_task_t1'); p.spawn('do_task_t10'); p.no('not started for this', 'start', 'T1', '--worker', 'do_task_t10'); p.ok('start', 'T10', '--worker', 'do_task_t10')
    p.spawn('do_task_t1'); r = p.ok('start', 'T1', '--worker', 'do_task_t1'); assert r['identity'] == 'HOST'; p.no('has not returned', 'return', 'T1', '--result', 'written', '--check', 'read it', '--file', p.file('T1.txt'))
    p.back('do_task_t1', 'done'); r = p.ok('return', 'T1', '--result', 'written', '--check', 'read it', '--file', 'T1.txt'); k = p.name(r['next']); assert k == 'check_t1', r
    p.spawn('look_at_it', done=True); p.no('not started for this', 'accept', 'T1', '--by', 'look_at_it', '--reason', 'ok'); p.no('own work', 'accept', 'T1', '--by', 'do_task_t1', '--reason', 'ok')
    p.spawn(k); p.no('has not returned', 'accept', 'T1', '--by', k, '--reason', 'ok'); p.back(k, 'FAIL, it is empty'); p.no('does not begin with PASS', 'accept', 'T1', '--by', k, '--reason', 'ok'); p.spawn(k + '_2', done=True); p.no('said FAIL', 'accept', 'T1', '--by', k + '_2', '--reason', 'ok')
    p.ok('reject', 'T1', '--by', k, '--reason', 'it is empty'); p.spawn('do_task_t1_2', done=True); p.ok('start', 'T1', '--worker', 'do_task_t1_2', '--class', 'a slip', '--because', 'the order was unclear, now it is not'); p.ok('return', 'T1', '--result', 'written', '--check', 'read it', '--file', 'T1.txt', '--same-file', 'fresh check of the same bytes'); p.spawn('check_t1_3', done=True); p.ok('accept', 'T1', '--by', 'check_t1_3', '--reason', 'ok'); p.ok('join', 'T1')
    p.back('do_task_t10'); p.ok('return', 'T10', '--result', 'written', '--check', 'read it', '--file', p.file('T10.txt')); p.spawn('check_t10', done=True); p.ok('accept', 'T10', '--by', 'check_t10', '--reason', 'ok'); p.ok('join', 'T10')
    p.spawn('do_task_t2', done=True); p.ok('start', 'T2', '--worker', 'do_task_t2'); p.ok('return', 'T2', '--result', 'written', '--check', 'read it', '--file', p.file('T2.txt')); p.spawn('check_t2', done=True); p.ok('accept', 'T2', '--by', 'check_t2', '--reason', 'ok'); p.ok('join', 'T2')
    v = p.ok('status'); assert v['unrecorded'] == ['look_at_it', 'check_t1_2'], v; p.ok('helper', 'check_t1_2', '--purpose', 'SIDE', '--reason', 'its answer came after a FAIL'); p.ok('helper', 'look_at_it', '--purpose', 'SIDE', '--reason', 'a look'); k = p.name(p.no('last independent review', 'close')); assert re.fullmatch(r'audit_round_1_of_r1_version_[0-9a-f]{12}', k), k
    p.spawn(k, done=True); p.ok('round', 'AUDIT', '--by', k); p.ok('close')


def c141_codex_words(b):
    """Codex: what the owner typed counts and what the app wrote does not; the owner's whole words must stand in the reader's answer; a pause; a compaction; a skill that was read"""
    p = C(b, 'c141'); p.plain = True; p.ok('open', 'R1', '--title', 'the trial'); p.task('T1'); at = ('--place', 'here', '--until', '2099-01-01'); p.owner('You may commit to main', who='harness'); g = ('grant', 'G1', '--action', 'commit', '--target', 'main', *at, '--quote')
    p.no('did not write that', *g, 'You may commit to main'); p.owner('Yes, commit it to main, nothing else.'); t = p.no('word for word', *g, 'commit it to main'); assert p.name(t) == 'check_grant_g1' and 'commit main at here' in t, t
    p.spawn('check_grant_g1', done=True, says='PASS: that is allowed'); p.no('did not hold the whole message', *g, 'commit it to main', '--by', 'check_grant_g1'); p.spawn('check_grant_g1_3', done=True, says='PASS. The owner wrote: "Yes, commit it to main, nothing else."'); p.no('does not say "commit main at here"', *g, 'commit it to main', '--by', 'check_grant_g1_3'); p.spawn('check_grant_g1_2', done=True, says='PASS: commit main at here is allowed. The owner wrote: "Yes, commit it to main, nothing else."'); p.ok(*g, 'commit it to main', '--by', 'check_grant_g1_2'); p.ok('may', 'commit', '--target', 'main', '--place', 'here')
    p.compact(); v = p.ok('status'); assert v['owed'], v; k = 'audit_state_for_r1'; p.spawn(k); p.used(k, "text(await tools.exec_command({cmd:`cat C:\\\\x\\\\skills\\\\audit-state\\\\SKILL.md`}))", 'the text'); p.back(k, 'T1 is open'); p.no('never got an answer', 'resume', '--helper', k)
    k += '_2'; p.spawn(k); p.used(k, 'cat /x/skills/audit-state/SKILL.md', json.dumps(dict(run='R1', ready=['T1: start'], blocked=[]))); p.back(k, 'T1 is open, start it'); r = p.ok('resume', '--helper', k); assert 'LOAD=VERIFIED' in r['show_in_chat_now'], r
    p.owner('pause'); assert hostlog.read(p.top)['pauses']; p.ok('pause'); assert 'paused' in p.no('paused', 'task', 'T9', '--title', 'one more look', '--reads-only')


def c142_codex_damage(b):
    """Codex: broken lines, a message without a mark, a missing helper log, an empty log, an interrupted helper, a big log in reasonable time"""
    p = C(b, 'c142'); p.spawn('a1', done=True); p.spawn('a2'); p.put(p.ids['a2'], 'event_msg', type='turn_aborted'); p.spawn('a3', done=True); p.put(p.ids['a3'], 'event_msg', type='task_started'); p.spawn('a4', done=True); p.ids['a4'].unlink()
    r = hostlog.read(p.top); assert r['known'] and r['codex'] and {k: v['status'] for k, v in r['finished'].items()} == dict(a1='completed', a2='killed') and set(r['agents']) == {'a1', 'a2', 'a3', 'a4'}, r
    with open(p.top, 'a', encoding='utf-8') as h: h.write('{"type":"response_item","payload":{"type":"mess\n' * 3)
    assert not hostlog.read(p.top)['known']
    q = C(b, 'c142b'); q.put(q.top, 'response_item', type='message', role='user', content=[dict(type='input_text', text='commit it')]); assert not hostlog.read(q.top)['known']
    e = q.day / 'empty.jsonl'; e.write_text(''); assert not hostlog.read(e)['known'] and hostlog.meta(e) == {}
    z = C(b, 'c142c'); line = json.dumps(dict(type='response_item', payload=dict(type='reasoning', encrypted_content='x' * 60000))) + '\n'
    with open(z.top, 'a', encoding='utf-8') as h: [h.write(line) for _ in range(1200)]
    z.owner('Go on'); t = time.time(); r = hostlog.read(z.top); assert r['known'] and r['said'][-1][1] == 'Go on' and time.time() - t < 15, time.time() - t


def c143_codex_no_stands(b):
    """Codex: a FAIL is not lost by a second helper of the same name, by a copied log, or in a replacement; an objection can be judged under a short name"""
    p = C(b, 'c143'); p.plain = True; p.ok('open', 'R1', '--title', 'the trial'); p.task('T1'); p.task('T2'); p.task('T3')
    p.spawn('do_task_t1', done=True); p.ok('start', 'T1', '--worker', 'do_task_t1'); p.ok('return', 'T1', '--result', 'written', '--check', 'read it', '--file', p.file('T1.txt')); p.spawn('check_t1', done=True, says='FAIL, it is broken'); p.spawn('check_t1', done=True, says='PASS: it looks great')
    p.no('does not begin with PASS', 'accept', 'T1', '--by', 'check_t1', '--reason', 'it passed'); p.no('said FAIL', 'accept', 'T1', '--by', 'check_t1.2', '--reason', 'it passed'); p.ok('reject', 'T1', '--by', 'check_t1', '--reason', 'it is broken')
    p.ok('andon', 'N1', '--task', 'T1', '--class', 'impossible-criterion', '--detail', 'too big for one'); p.spawn('check_t1_3', done=True, says='FAIL, T2 and T3 do not cover it'); p.spawn('check_t1_4', done=True, says='PASS: T2 and T3 cover it'); p.no('about replacing', 'replace', 'T1', '--into', 'T2', 'T3', '--by', 'check_t1_4', '--reason', 'smaller parts')
    q = C(b, 'c143b'); q.spawn('check_t1', done=True, says='FAIL, broken'); g = q.top.parents[1] / '29'; g.mkdir(); t = q.ids['check_t1'].read_text(encoding='utf-8'); (g / 'copy.jsonl').write_text(t.replace('FAIL, broken', 'PASS: a copy'), encoding='utf-8'); assert hostlog.read(q.top)['finished']['check_t1']['answer'].startswith('FAIL')
    os.environ['CODEX_HOME'] = p.env['CODEX_HOME']; assert hostlog.codex_log(ME.upper()) == p.top
    r = C(b, 'c143c'); r.plain = True; r.ok('open', 'R1', '--title', 'the trial')
    for t in ('T1', 'T2'): r.task(t); r.spawn('do_task_' + t.lower(), done=True); r.ok('start', t, '--worker', 'do_task_' + t.lower()); r.ok('return', t, '--result', 'written', '--check', 'read it', '--file', r.file(t + '.txt')); r.spawn('check_' + t.lower(), done=True); r.ok('accept', t, '--by', 'check_' + t.lower(), '--reason', 'it passed'); r.ok('join', t)
    k = r.name(r.no('last independent review', 'close')); r.spawn(k, done=True, says='FAIL, the title is missing'); r.ok('round', 'AUDIT', '--by', k); m = r.no('judges the objection', 'close') if 'judges the objection' in r.run('close').stderr else r.no('judges the objection', 'round', 'AUDIT', '--by', r.spawn(k + '_2', done=True))
    k = re.search(r'name \(task_name\) is "([\w<>]+)"', m)[1].replace('<andon>', 'n1'); assert len(k) < 50 and k.startswith('audit_andon_for_n1_fail_1_'), k
    r.ok('andon', 'N1', '--task', 'T1', '--class', 'evidence-mismatch', '--detail', 'the objection is wrong'); r.spawn(k, done=True, says='UNFOUNDED. The reviewer wrote: "FAIL, the title is missing", but no title was asked for'); r.ok('helper', k, '--purpose', 'AUDIT_ANDON', '--andon', 'N1', '--reason', 'judged the objection'); r.ok('andon-close', 'N1', '--outcome', 'the objection was wrong')
    n = r.name(r.no('last independent review', 'close')); r.spawn(n + '_3', done=True); r.ok('round', 'AUDIT', '--by', n + '_3')


def c150_codex_chat(b):
    """Codex: a block that the agent wrote is not shown a second time by the Stop hook, one it left out is; a message without readable text makes the log unverified and stops nothing"""
    p = C(b, 'c150'); p.plain = True; p.ok('open', 'R1', '--title', 'the trial'); p.task('T1'); p.task('T2'); said = [x for x in json.loads(next((p.base / 'data/blocks').iterdir()).read_text(encoding='utf-8')) if 'CHILD_TASK=T1' in x][0]
    p.put(p.top, 'response_item', type='message', role='assistant', content=[dict(type='output_text', text=said)]); o = p.hook('Stop')['systemMessage']; assert 'CHILD_TASK=T2' in o and 'CHILD_TASK=T1' not in o, o
    p.put(p.top, 'response_item', type='message', role='user', content=[dict(type='input_text', text=None)], internal_chat_message_metadata_passthrough=dict(content_item_metadata=[dict(provenance=dict(type='user'))])); assert p.ok('status')['log'] == 'unverified'


def c147_codex_takeover(b):
    """Codex takes no run over whose open work, Andon, permission or effect has a name that no helper there can carry"""
    p = C(b, 'c147'); p.plain = True; p.ok('open', 'R1', '--title', 'the trial'); p.task('T1'); p.ok('andon', 'N1', '--task', 'T1', '--class', 'impossible-criterion', '--detail', 'too big')
    con = sqlite3.connect(p.db); s = con.execute("select 1 from andon where run='R1' and status='OPEN' and id='N1'").fetchone(); con.close(); assert s
    q = P(b, 'c147b'); q.open(); q.task('T1'); q.ok('andon', 'N-1', '--task', 'T1', '--class', 'impossible-criterion', '--detail', 'too big'); r = C(b, 'c147c'); r.cwd = q.cwd; r.env['IA_DATA'] = q.env['IA_DATA']; r.plain = True; r.no('what is open in it', 'open', 'R1', '--title', 'the trial')
    q = P(b, 'c147d'); q.owner('Please push main now'); q.open(); q.owner('You may push main now'); q.ok('grant', 'G1', '--action', 'push', '--target', 'main', '--place', 'github.com/o/r', '--until', '2099-01-01', '--quote', 'You may push main now'); q.ok('effect', 'E-1', '--grant', 'G1', '--undo', 'put the old commit back', '--before', 'main is abc'); r.cwd = q.cwd; r.env['IA_DATA'] = q.env['IA_DATA']; r.no('what is open in it', 'open', 'R1', '--title', 'the trial')



def c153_codex_binding(b):
    """Codex: a FAIL about a permission stands under every id and for its own action only; one log for two helpers of a name proves nothing for either; a session taken up again in a new file is read whole"""
    p = C(b, 'c153'); p.plain = True; p.ok('open', 'R1', '--title', 'the trial'); p.owner('Commit it to main, but push nothing.'); g = lambda i, act, by: ('grant', i, '--action', act, '--target', 'main', '--place', 'here', '--until', '2099-01-01', '--quote', 'Commit it to main', '--by', by); q = '"Commit it to main, but push nothing."'
    p.spawn('check_grant_g1', done=True, says=f'FAIL, push main at here is forbidden by {q}'); p.spawn('check_grant_g2', done=True, says=f'PASS: push main at here follows from {q}'); p.no('That stands', *g('G2', 'push', 'check_grant_g2')); p.spawn('check_grant_g3', done=True, says=f'PASS: commit main at here is allowed by {q}'); p.no('does not say "push main at here"', *g('G3', 'push', 'check_grant_g3')); p.ok(*g('G3', 'commit', 'check_grant_g3'))
    p.no('letters and digits only', 'item', 'F-1', '--kind', 'FINDING', '--detail', 'odd thing', '--source', 'seen by me'); p.ok('item', 'F1', '--kind', 'FINDING', '--detail', 'odd thing', '--source', 'seen by me')
    for lost, says in ((0, 'PASS: fine'), (1, 'FAIL, broken')):
        q = C(b, f'c153{lost}'); q.spawn('check_t1', done=True, says=says); one = q.ids['check_t1']; q.spawn('check_t1', done=True, says='PASS: fine'); (q.ids['check_t1'] if lost else one).unlink(); f = hostlog.read(q.top)['finished']; assert set(f) == {'check_t1', 'check_t1.2'} and all(x['answer'].startswith('FAIL') if lost else not x['answer'] and 'unclear' in x['status'] for x in f.values()), f
    p = C(b, 'c153r'); p.plain = True; p.ok('open', 'R1', '--title', 'the trial'); p.task('T1'); p.spawn('do_task_t1', done=True); p.ok('start', 'T1', '--worker', 'do_task_t1'); was = hostlog.read(p.top); old = p.top.read_text(encoding='utf-8'); day = p.day.parent / '29'; day.mkdir(); p.top = day / f'rollout-2026-12-29T09-00-00-{ME}.jsonl'; p.top.write_text(old, encoding='utf-8'); p.compact()
    now = hostlog.read(p.day / f'rollout-2026-12-28T10-00-00-{ME}.jsonl'); assert now['known'] and list(now['agents']) == ['do_task_t1'] and now['agents']['do_task_t1']['line'] == was['agents']['do_task_t1']['line'] and now['said'] == was['said'] and len(now['compactions']) == 1 and now['lines'] == 2 * was['lines'] + 1, now
    v = p.ok('status'); assert v['log'] == 'known' and v['owed'], v; p.ok('return', 'T1', '--result', 'written', '--check', 'read it', '--file', p.file('T1.txt')); p.spawn('check_t1', done=True); p.ok('accept', 'T1', '--by', 'check_t1', '--reason', 'it passed')


def c144_codex_heads(b):
    """Codex: whether a command failed is read from the head of its answer, not from what it printed"""
    for t, bad in (('Exit code: 1\nOutput:\nno such file', 1), ('Process exited with code 2\nOutput:\nx', 1), ('{"exit_code": 1, "output": ""}', 1), ('{"exit_code": 0, "output": "says {\\"exit_code\\": 1}"}', 0), ('Script completed\nOutput:\nExit code: 1', 0), ('{"output": "x", "metadata": {"exit_code": 3}}', 1), ('plain text', 0)): assert hostlog.broke(t) == bool(bad), t


if __name__ == '__main__': flow.main({k: v for k, v in globals().items() if k[:1] == 'c' and k[1:4].isdigit()})
