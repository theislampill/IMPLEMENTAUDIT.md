"""Commands for what stands around the tasks: instructions, findings, claims, reviews, jobs, permissions, outside effects, handover, plan.
Same rule as run.py: every change is an event, and a refusal says what to do instead."""
import datetime, hashlib, json, os, pathlib, re, subprocess
import blocks, export, hostlog
from basic import one_name, first, ident, is_model, linked, member, names, sha, now, now_at, text, when
from store import Refused, is_link, there

BROAD = re.compile(r'\b(pkill|killall)\b|taskkill\b.*\s/im\b|stop-process\b.*-name\b|kill\s+-9\s+-1\b|\|\s*(stop-process|kill|spps)\b|win32_process\b.*\bname\b.*\b(terminate|invoke-cimmethod|remove-ciminstance|remove-wmiobject|delete)\b', re.I)
def no(answer): return first(answer) in ('FAIL', 'NONVERDICT')  # an answer that says no


def quoted(r, q):
    """The owner's own words, found in the app log. Returns the line and what stands around them, so that a cut-off quote shows."""
    w = hostlog.plain(text(q, 'quote')).casefold()
    if len(w) < 8: raise Refused(f'"{q}" is too short to be recognised, quote the whole sentence of the owner')
    hit = [(n, said) for n, said in r.log['said'] if n > r.bound['floor'] and w in said.casefold()]
    if not hit: raise Refused('the owner did not write that for this run in this session. Quote the exact words. What was said for an earlier run does not count here')
    n, said = hit[-1]; at = said.casefold().index(w); return n, said[max(0, at - 200):at + len(w) + 200]


def wants(r, a, head, what, ask='An order to do the work is no such wish.'):
    """The owner's words let work go undone. What they mean is no question for a program: a fresh helper reads them, with all that the owner wrote since."""
    line, said = quoted(r, a.quote); since = r.after(line, r.bound['session']); whole = ' / '.join(x for n, x in r.log['said'] if n >= line)
    if len(whole) > 6000: whole = whole[:4000] + ' [...] ' + whole[-2000:]
    if not a.by: raise Refused(f'a fresh helper reads the words of the owner first, then the same command with --by <agent id>. Its order:\n{head}\nThe owner wrote, oldest first: "{whole}"\nDoes the owner ask for exactly this ("{what}"), and does nothing written later take it back? {ask} PASS, FAIL or NONVERDICT (cannot judge) alone on the first line.')
    if a.by == 'governor': raise Refused('a fresh helper reads the words of the owner, not the main agent')
    if r.who(a.by, head, since, 'PASS')[0] != 'HOST': raise Refused('the app log cannot be read, so nobody can see what the owner wants')
    told = hostlog.plain(r.log['agents'][a.by]['told']).casefold()
    if whole.casefold() not in told or hostlog.plain(what).casefold() not in told: raise Refused(f'the {"answer" if r.log["codex"] else "order"} of helper {a.by} does not hold all that the owner wrote and "{what}". Start a fresh one with the order as it is given now')
    if no := [x for x in r.said_no(head, since) if x != a.by]: raise Refused(f'helper {no[0]} read the same words and said FAIL. That stands: ask the owner')
    r.s.event('helper_noted', run=r.id, id=a.by, purpose='CHECK', reason='checked the words for ' + head, task='', andon=''); return line, said


def c_item(r, a):
    if a.kind == 'INSTRUCTION': a.source = 'owner, log line {}: {}'.format(*quoted(r, a.source))
    r.s.event('item_added', run=r.id, id=ident(a.id), kind=a.kind, detail=a.detail, source=a.source, status='OPEN', outcome='', task='', owner='', tracker='')


def c_item_close(r, a):
    x = r.s.one('select * from items where run=? and id=?', r.id, a.id)
    if not x or x['status'] != 'OPEN': raise Refused(f'there is no open item {a.id}')
    if a.decision and a.status != 'DEFERRED': raise Refused('Use --decision only for DEFERRED. Omit it for other outcomes')
    if a.status == 'DEFERRED' and not (a.owner and a.tracker): raise Refused('what is left for later needs --owner and --tracker')
    if a.status == 'DECLINED' or x['kind'] == 'DECISION' and a.status == 'DONE':
        if not a.quote: raise Refused('only the owner decides this: --quote with the owner\'s words')
        if a.status == 'DECLINED': wants(r, a, f'check decline {a.id}', f'{a.id} is not to be done')
        else: wants(r, a, f'check decision {a.id}', f'{x["detail"]}: {a.outcome}', 'Words about something else, or that leave the question open, are no such decision.')
    if a.status == 'DEFERRED':
        if bool(a.quote) == bool(a.decision): raise Refused('Give --quote with the words of the owner or --decision <id> for this deferral')
        if a.quote: wants(r, a, f'check later {a.id}', f'{a.id} is to be done later')
        else:
            done = r.s.one("select 1 from items where run=? and id=? and kind='DECISION' and status='DONE'", r.id, a.decision)
            if not done and not live_grant(r, a.decision):
                raise Refused('Use --decision with a DONE decision or a permission in force in this run, or give --quote')
            a.outcome += f' [decision {a.decision}]'
    if a.status == 'DONE' and x['kind'] in ('INSTRUCTION', 'FINDING', 'RESIDUAL'):
        if not a.task or r.task(a.task)['status'] != 'DONE': raise Refused('name the finished task that settles it: --task')
    r.s.event('item_settled', run=r.id, id=a.id, status=a.status, outcome=a.outcome + (' [owner, log line {}: {}]'.format(*quoted(r, a.quote)) if a.quote else ''), task=a.task or '', owner=a.owner or '', tracker=a.tracker or '')


def c_claim(r, a): r.s.event('claim_added', run=r.id, id=ident(a.id), detail=a.detail, status='OPEN', task='', seen=0, total=0, truncated=0, reason='')


def c_claim_close(r, a):
    if not r.s.one("select 1 from claims where run=? and id=? and status='OPEN'", r.id, a.id): raise Refused(f'there is no open claim {a.id}')
    if min(a.seen, a.total) < 0 or a.seen > a.total: raise Refused(f'{a.seen} of {a.total} is not possible')
    if a.status in ('VERIFIED', 'PARTIAL') and (not a.task or r.task(a.task)['status'] != 'DONE'): raise Refused('name the finished task that shows it: --task')
    if a.status == 'VERIFIED' and (a.seen != a.total or not a.total or a.truncated): raise Refused(f'{a.seen} of {a.total} looked at{", output cut off" if a.truncated else ""}: that is PARTIAL, not VERIFIED')
    r.s.event('claim_settled', run=r.id, id=a.id, status=a.status, task=a.task or '', seen=a.seen, total=a.total, truncated=1 if a.truncated else 0, reason=text(a.reason, 'reason') if a.reason or a.status != 'VERIFIED' else '')


def review_file(r):
    top = export.own(export.folder(r.s, r.id))
    if any(there(top / name) for name in ('AUDIT.md', 'REVIEW.md', 'audit-review.md', 'cold-review.md', 'stage-6.i.md')): return True
    for name in ('reviews', 'audit-reviews'):
        folder = top / name
        if linked(top, folder): return True
        if there(folder, 'is_dir') and any(p.is_file() for p in folder.rglob('*')): return True
    return False


def promised(s, run):
    return {path for row in s.all("select data from events where kind='plan_promised'")
            for x in [json.loads(row[0])] if x['run'] == run for path in x['paths']}


def plan_paths(s, run):
    top = export.own(export.folder(s, run))
    phases = top / 'phases'
    paths = [top / 'THINKING.md']
    if not linked(top, phases): paths.extend(phases.rglob('*'))
    return {p.relative_to(top).as_posix() for p in paths if not linked(top, p) and there(p, 'is_file')}


def promise(s, run, paths):
    new = set()
    for name in paths:
        name = name.replace('\\', '/')
        one_name(name)
        if ':' in name or any(x in ('', '.', '..') for x in name.split('/')) or name.casefold() in ('state.md', 'state.json', 'status.json'):
            raise Refused('Use --plan-file with a path inside the run folder, such as phases/one.md')
        new.add(name)
    new -= promised(s, run)
    if new: s.event('plan_promised', run=run, paths=sorted(new))


def plan_files(r):
    top = export.own(export.folder(r.s, r.id))
    for name in sorted(plan_paths(r.s, r.id) | promised(r.s, r.id)):
        p = top / name
        try: value = hashlib.sha256(p.read_bytes()).hexdigest() if not linked(top, p) and there(p, 'is_file') else 'MISSING'
        except OSError: value = 'MISSING'
        yield [name, value]


def require_plan(r):
    missing = [name for name, value in plan_files(r) if value == 'MISSING']
    if missing: raise Refused(f'Restore these planning files under {export.folder(r.s, r.id)} and retry: {", ".join(missing)}')


def pin(r, kind='AUDIT'):
    """The exact thing that a review is about. For PLAN the tasks and how they hang together. Else two halves: the joined work, then what is settled in the record.
    A PASS holds for both halves. A FAIL stands for the first: only joined work answers it, no change in the record does (same)."""
    if kind == 'PLAN':
        q = ("select id,title,required,target,checker,consumer,capacity,coalesce(parent,''),goal,status='REPLACED' from tasks where run=? order by id", 'select task,id,detail from criteria where run=? order by 1,2', 'select task,path from writes where run=? order by 1,2', 'select task,needs,kind from edges where run=? order by 1,2,3')
        reads = sorted((d['id'], paths) for row in r.s.all("select data from events where kind='task_added'")
                       if (d := json.loads(row[0]))['run'] == r.id and (paths := d.get('context', {}).get('reads')))
        return hashlib.sha256(json.dumps([[tuple(x) for x in r.s.all(y, r.id)] for y in q] + reads + list(plan_files(r))).encode()).hexdigest()[:12]
    rows = r.s.all("select e.task,e.no,e.path,e.sha256 from evidence e join attempts a on a.run=e.run and a.task=e.task and a.no=e.no where e.run=? and a.status='JOINED' order by 1,2,3", r.id)
    q = ("select id,status,required from tasks where run=? and status in('DONE','REPLACED') order by 1", "select * from claims where run=? and status<>'OPEN' order by id", "select * from items where run=? and status<>'OPEN' order by id", "select id,grant_id,status,after,witness from effects where run=? and status not in('INTENT','UNKNOWN') order by id")  # only what is settled: a finding that is written down changes nothing yet
    half = lambda *y: hashlib.sha256(json.dumps([[tuple(x) for x in z] for z in y]).encode()).hexdigest()[:6]
    return half(rows, r.s.all("select task,no from attempts where run=? and status='JOINED' order by 1,2", r.id)) + half(*(r.s.all(z, r.id) for z in q))


def same(kind, p):
    """What a FAIL is about, as a word to find in an order: the whole version of a plan, else the half that is the joined work."""
    return p if kind == 'PLAN' else re.compile(rf'(?<![\w.-])version {p[:6]}[0-9a-f]{{6}}(?![\w-]|\.\w)')


WORK = 'Repair first: only work that is checked and joined answers it, no change in the record and no other reviewer. A repair without a file is a task too,'


def round_order(r, kind):
    n = r.s.one('select max(no) n from rounds where run=? and kind=?', r.id, kind)['n'] or 0
    last = r.s.one("select no,verdict from rounds where run=? and kind=? and verdict<>'NONVERDICT' order by no desc limit 1", r.id, kind)  # who reviews after a FAIL is told that there was one
    return n + 1, f'{kind.lower()} round {n + 1} of {r.id} version {pin(r, kind)}' + (f' after FAIL {last["no"]}' if kind != 'PLAN' and last and last['verdict'] == 'FAIL' else '')


def assess(r, kind):
    """The whole order for a reviewer, with the skill that it works by."""
    prior = r.s.one('select no,verdict,pin from rounds where run=? and kind=? order by no desc limit 1', r.id, kind)
    notes_from = ''
    if prior and prior['verdict'] == 'NONVERDICT' and prior['pin'] == pin(r, kind):
        notes_from = f'. Address the notes of {kind} round {prior["no"]} (NONVERDICT, rounds in state.json)'
    return f'a fresh helper whose order contains "{round_order(r, kind)[1]}", that it first reads {blocks.source("audit-assess")}, what exactly it reviews{" and what that round objected to (rounds in state.json)" if " after FAIL " in round_order(r, kind)[1] else ""}, and asks for PASS, FAIL or NONVERDICT (cannot judge) alone on the first line, then: round {kind} --by <agent id>' + (f'. Can these jobs be checked? {notes}' if (notes := missing_witness(r)) else '') + notes_from


def failed(r, kind, p): return [x['helper'] for x in r.s.all("select helper from rounds where run=? and kind=? and substr(pin,1,?)=? and verdict='FAIL' order by no", r.id, kind, *((12, p) if kind == 'PLAN' else (6, p[:6])))]


def appeal(r, against):
    """'' when the only FAIL about this version was found to be wrong: an Andon, and a helper that judged the objection and not the work. A second FAIL has no appeal."""
    if not against: return ''
    no = f'reviewer {against[-1]} said FAIL about exactly this version. Repair first, asking another reviewer does not remove it. '
    if len(against) > 1: return no + 'It is the second FAIL about it, there is no appeal'
    order = f'audit-andon on the FAIL of {against[0]}'
    if r.log['codex']: n = r.s.one('select no,pin from rounds where run=? and helper=?', r.id, against[0]); order = f'fail {n["no"]} {n["pin"]}'  # the name of a helper has to stay short there
    answer = hostlog.plain(r.log['finished'].get(against[0], {}).get('answer', '')).casefold()
    if not answer: return no + 'Its answer is not in the log of this session, so its objection cannot be judged here: repair, or ask the owner'
    judged = {k: m for k, x in r.log['agents'].items() if order.casefold() in x['text'].casefold() for m in [first(r.log['finished'].get(k, {}).get('answer', ''), ('UNFOUNDED', 'FOUNDED'))] if m}
    if 'FOUNDED' in judged.values(): return no + 'A helper judged the objection and found it right. That stands'
    if any(answer in hostlog.plain(r.log['agents'][k]['told']).casefold() and r.s.one("select 1 from helpers h join andon n on n.run=h.run and n.id=h.andon where h.run=? and h.id=? and h.purpose='AUDIT_ANDON' and n.status='CLOSED'", r.id, k) for k in judged): return ''  # one and the same helper saw the whole answer, judged it, and stands in the record
    return no + f'If the reviewer was plainly wrong: open an Andon, and a fresh helper judges the objection, not the work. Its order contains "audit-andon for <Andon>", "{order}" and the whole answer of the reviewer; UNFOUNDED or FOUNDED stands alone on its first line.' + (' After it the helper repeats the whole answer of the reviewer word for word.' if r.log['codex'] else '') + f' After UNFOUNDED close the Andon and have the version reviewed afresh. This is possible once'


def standing(r, kind, p):
    """The one answer to: does a FAIL still stand about this version? Asked by status, by the Stop hook and by close."""
    bad = failed(r, kind, p)
    if not bad: return ''
    if why := appeal(r, bad): return (why if kind == 'PLAN' else why.replace('Repair first,', WORK, 1)).replace('reviewer ' + bad[-1], f'{kind} round {r.s.one("select no from rounds where run=? and kind=? and helper=?", r.id, kind, bad[-1])["no"]} by {bad[-1]}', 1)
    return '' if r.s.one("select 1 from rounds where run=? and kind=? and pin=? and verdict='PASS' and no>(select max(no) from rounds where run=?1 and kind=?2 and helper=?4)", r.id, kind, p, bad[-1]) else f'to be reviewed afresh: the FAIL of {bad[-1]} was unfounded, but no {kind} round has passed since'


def budget(r, old, value, quote, started, flag):
    if not value or value == old: return old, None
    if not started: return value, None
    if not old or value < old:
        raise Refused(f'The limit is fixed at {old or "unlimited"}. Omit {flag} to keep it')
    if not quote: raise Refused(f'The limit is {old}. Only the owner raises it. Repeat with --quote and the words of the owner')
    line, words = quoted(r, quote)
    return value, dict(session=r.bound['session'], line=line, words=words)


def c_round(r, a):
    if a.kind == 'PLAN':
        promise(r.s, r.id, plan_paths(r.s, r.id))
        require_plan(r)
    no, order = round_order(r, a.kind); p = pin(r, a.kind)
    old = r.s.one('select max from rounds where run=? and kind=? order by no desc limit 1', r.id, a.kind); limit = old['max'] if old else 0  # 0: no limit. A limit is what the plan gave itself
    limit, authority = budget(r, limit, a.max, a.quote, old, '--max')
    if limit and no > limit: raise Refused(f'the {limit} rounds that the plan gave itself are used up. Ask the owner: another approach, or a higher limit with --max and --quote')
    against = failed(r, a.kind, p)
    if why := appeal(r, against): raise Refused(why if a.kind == 'PLAN' else why.replace('Repair first,', WORK, 1))
    if r.twice(a.kind): raise Refused(r.twice(a.kind))
    if a.by == 'governor': raise Refused(f'not the main agent reviews, but {assess(r, a.kind)}')
    late = a.by in r.said_no(a.kind.lower() + ' round', r.bound['since'], (same(a.kind, p),))  # a FAIL about this work is recorded as that, also when the record moved on since it was asked
    who, said = r.who(a.by, a.kind.lower() + ' round' if late else order, r.bound['since'], '')
    no_ = [x for x in r.said_no(a.kind.lower() + ' round', r.bound['since'], (same(a.kind, p),)) if x != a.by and x not in against]
    if no_: raise Refused(f'helper {no_[0]} said FAIL about exactly this version. That stands: record it with round {a.kind} --by {no_[0]}, repair, and have the new version reviewed')
    if who != 'HOST': raise Refused('the app log cannot be read, a review cannot be recorded')
    m = r.model(a.by)
    a.model = a.model or r.log['agents'][a.by].get('model') or ''  # what the launch itself asked for
    if a.model and not is_model(a.model, m): raise Refused(f'the review was asked of {a.model}, the app says {m}. It does not count: record the helper (helper {a.by} --purpose SIDE) and ask a new one')
    v = (said, first(said))
    if not v[1]: raise Refused(f'the answer of helper {a.by} does not begin with PASS, FAIL or NONVERDICT, in capitals and alone. ' + r.unclear(a.by))
    if v[1] == 'PASS' and (odd := [x for x in r.unread(a.kind.lower() + ' round', r.bound['since'], (same(a.kind, p),)) if x != a.by]): raise Refused(r.unclear(odd[0]))
    if v[1].upper() == 'PASS' and behind(said): r.notes.append(f'the reviewer said PASS, but also: "{behind(said)}". Read the whole answer before you build on it')
    r.s.event('round_held', context=authority, run=r.id, kind=a.kind, no=no, max=limit, pin=p, helper=a.by, verdict=v[1].upper(), answer=said)
    if v[1].upper() == 'NONVERDICT': r.notes.append('the reviewer could not judge. That is no pass and no fail: give the next one what was missing')
    return dict(verdict=v[1].upper(), **(dict(next=assess(r, a.kind)) if v[1] == 'NONVERDICT' else {}), left=limit - no if limit else 'no limit', model=m)


def behind(said):
    """What stands behind the word PASS, always shown, never judged: whether it takes the yes back is for the one who reads it."""
    rest = ' '.join(re.sub(r'^[\s*_`#>]*PASS[*_`]*[.:,;!]?', '', said).split())
    return rest if len(rest) < 400 else f'{rest[:400]} .. ({len(rest)} characters in all)'


def c_job(r, a):
    r.task(a.task)
    if BROAD.search(a.stop): raise Refused('that would also stop programs of others. Name the one process: its number or its task id')
    until = when(a.until, 'until')
    if until <= now(): raise Refused('--until lies in the past')
    if a.look < 1: raise Refused('--look is the number of minutes between two looks')
    if a.scarce and (not a.rehearsal or r.task(a.rehearsal)['status'] != 'DONE'): raise Refused('a job that uses up something scarce needs a finished small rehearsal: --rehearsal <task>')
    r.s.event('job_started', context=dict(max_looks=a.max_looks), run=r.id, id=ident(a.id), task=a.task, intent=a.intent, stop=a.stop, look=a.look, until=until, rehearsal=a.rehearsal or '', status='RUNNING', looked=now(), outcome='')


def job_details(s, run, name):
    start = s.details('job_started', run=run, id=name)[0]
    steps = s.details('job_changed', run=run, id=name)
    info = dict(max_looks=start.get('context', {}).get('max_looks'), looks=sum('looked' in d for d in steps),
                closed_at='', witness='', sha256='', no_witness='')
    if steps: info.update(steps[-1].get('context', {}))
    return info


def spent(s, run, name):
    info = job_details(s, run, name)
    return info['max_looks'] is not None and info['looks'] >= info['max_looks']


def missing_witness(r, task=None):
    notes = []
    for j in r.s.all("select id,task from jobs where run=? and status<>'RUNNING' order by id", r.id):
        if task and j['task'] != task: continue
        why = job_details(r.s, r.id, j['id'])['no_witness']
        if why: notes.append(f"Job {j['id']} has no witness: {why}")
    return '. '.join(notes)


def c_job_look(r, a):
    j = r.s.one("select * from jobs where run=? and id=? and status='RUNNING'", r.id, a.id)
    if not j: raise Refused(f'there is no running job {a.id}')
    if spent(r.s, r.id, a.id): raise Refused(f'No looks left. When it ends, use job-end {a.id} with --witness or --no-witness')
    if not overdue(j): raise Refused(f'you said one look every {j["look"]} minutes, the last was at {j["looked"]}. Looking more often does not make it faster')
    x = dict(looked=now())
    if a.until:
        x['until'] = when(a.until, 'until')
        if x['until'] <= now(): raise Refused('--until lies in the past')
    r.s.event('job_changed', run=r.id, id=a.id, **x)


def c_job_end(r, a):
    if not r.s.one("select 1 from jobs where run=? and id=? and status='RUNNING'", r.id, a.id): raise Refused(f'there is no running job {a.id}')
    if bool(a.witness) == bool(a.no_witness):
        raise Refused('Give either --witness with the saved file or --no-witness with the reason there is no file')
    proof = dict(closed_at=now(), no_witness=a.no_witness or '')
    if a.witness:
        p = member(r.root, a.witness)
        proof.update(witness=p.relative_to(r.root.resolve()).as_posix(), sha256=sha(p))
    r.s.event('job_changed', run=r.id, id=a.id, status=a.status, outcome=a.outcome, context=proof)
    return proof


def overdue(j):
    t = datetime.datetime.fromisoformat(j['looked'].replace('Z', '+00:00')) + datetime.timedelta(minutes=j['look'])
    return 'its time is over' if now() >= j['until'] else 'the next look is due' if now() >= t.strftime('%Y-%m-%dT%H:%M:%SZ') else ''


def pairs(L, name):
    """name=value, each name once and spelled exactly one way."""
    d = {}
    for x in L or []:
        k, eq, v = x.partition('=')
        if not eq or not re.fullmatch(r'[a-z][a-z0-9_.-]*', k, re.A) or not v.strip(): raise Refused(f'--{name} {x}: write name=value, the name in small letters, the value not empty')
        if k in d: raise Refused(f'--{name}: {k} is given twice')
        d[k] = v.strip()
    return d


def limits(L):
    """What a permission allows for each value: a|b, or whole numbers from..to."""
    d = pairs(L, 'limit')
    for k, v in d.items():
        if k == 'times' and not re.fullmatch(r'[1-9]\d{0,5}', v, re.A): raise Refused(f'--limit times={v} is no limit. times says how often it may be done: times=1 for once')
        if k == 'times': continue
        m = re.fullmatch(r'(-?\d{1,15})\.\.(-?\d{1,15})', v, re.A)
        if m and int(m[1]) <= int(m[2]): continue
        if m or '..' in v or not all(x.strip() for x in v.split('|')): raise Refused(f'--limit {k}={v} is no limit. Use {k}=1..10 or {k}=one|other')
    return d


def within(v, limit):
    m = re.fullmatch(r'(-?\d+)\.\.(-?\d+)', limit, re.A)
    return bool(re.fullmatch(r'-?\d{1,15}', v, re.A)) and int(m[1]) <= int(v) <= int(m[2]) if m else v in [x.strip() for x in limit.split('|')]


def exact_scope(prompt, what):
    """A longer limit or another 'with' is a different request."""
    _, found, rest = prompt.partition(what)
    return bool(found and not rest.startswith(' with ') and (not rest or rest[0] in ' ").,;:!?'))


def grant_history(r, since, whole, base, what, head, by):
    """The first scope in the order belongs to this reader. Quoted replies follow it."""
    notes = []
    base, what = hostlog.plain(base), hostlog.plain(what)
    for k in r.answered('check grant', since):
        if k == by: continue
        f = r.log['finished'][k]
        answer = f.get('refused_answer') or f.get('no') or f['answer']
        if not f.get('no') and (first(answer) or not answer or f['status'] != 'completed' or f.get('clear')): continue
        agent = r.log['agents'][k]
        told = agent['told'].split('\nEarlier answer from ', 1)[0]
        scope = hostlog.plain(told).replace(whole, '', 1) if r.log['codex'] else hostlog.plain(told)
        if whole not in hostlog.plain(told) or base not in scope or not r.asks(base).search(scope):
            if not (r.log['codex'] and r.asks(head).search(agent['text'])): continue
            # The same Codex name with no readable scope cannot prove a change.
            same = True
        else:
            same = exact_scope(scope, what)
        if by and same:
            if f.get('no'): raise Refused(f'helper {k} read the same words and said FAIL. That stands. Ask the owner for new words or ask about different limits')
            raise Refused(r.unclear(k))
        if by and answer not in r.log['agents'].get(by, {}).get('told', ''):
            raise Refused(f'Start a fresh reader with the whole earlier answer from {k}. Repeat grant without --by for the order')
        notes.append(f'\nEarlier answer from {k}:\n{answer}')
    return ''.join(notes)


def same_place(stored, key):
    return (stored.lower() if '/' in stored else stored) == key


def place_key(place):
    """Keep local names exact. A repository address has three parts."""
    place = place.strip()
    if not any(c in place for c in ('/', '\\', '.', '|')): return place
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]*/[A-Za-z0-9][\w.-]*/[A-Za-z0-9_.-]+', place, re.A) or place.split('/')[-1] in ('.', '..'):
        raise Refused('Give --place host/owner/repo, for example github.com/example/project')
    return place.lower()


def c_grant(r, a):
    a.place = place_key(a.place)
    try:
        if not re.fullmatch(r'\d{4}-\d\d-\d\d', a.until, re.A): raise ValueError
        datetime.date.fromisoformat(a.until)
    except ValueError: raise Refused(f'{a.until} is not a real date, use YYYY-MM-DD') from None
    line, said = quoted(r, a.quote); lim = limits(a.limit)
    if a.forbid and lim: raise Refused('what is forbidden has no limits, it is forbidden')
    for g in r.s.all('select * from grants where run=? and action=? and target=? and allowed=1', r.id, a.action, a.target.strip()) if not a.forbid else []:
        if not same_place(g['place'], a.place): continue
        if (g['line'], g['session']) == (line, r.bound['session']) or g['revoked'] and line <= r.after(g['revoked_line'], g['revoked_in']): raise Refused(f'these words of the owner already stood behind {g["id"]}{", which was revoked" if g["revoked"] else ""}. A new permission needs new words')
    reader = ''
    if not a.forbid:  # what the words mean is no question for a program: somebody who did not ask for the permission reads them
        ident(a.id)
        base = f'{a.action} {a.target} at {a.place}'
        what = base + ''.join(f' with {k}={v}' for k, v in sorted(lim.items()))
        head = f'check grant {a.id}' if r.log['codex'] else f'check grant: {what}'
        whole = next(x for n, x in r.log['said'] if n == line)
        since = r.after(line, r.bound['session'])
        if not a.by: history = grant_history(r, since, whole, base, what, head, None)
        if not a.by: raise Refused(f'a fresh helper reads the words of the owner first, then the same command with --by <agent id>. Its order:\n{head}\nThe owner wrote: "{whole}"\nDo these words allow this action on this target at this place ("{what}"), and nothing in them forbids it? The permission ends at {a.until}; that date and conditions after "with" only narrow it and need not stand in the words. Do they allow it only once, or a number of times, and no "times=" stands there? Then the answer is FAIL. Say whether this action can be undone. If this action cannot be undone and --irreversible is not stated, answer FAIL. Flag stated: {"yes" if a.irreversible else "no"}. PASS, FAIL or NONVERDICT (cannot judge) alone on the first line.{history}')
        if a.by == 'governor': raise Refused('a fresh helper reads the words of the owner, not the main agent')
        reader, _ = r.who(a.by, head, since, 'PASS', grant=True)
        if reader != 'HOST': raise Refused('the app log cannot be read, a permission cannot be recorded')
        prompt = r.log['agents'][a.by]['told'].split('\nEarlier answer from ', 1)[0]
        if whole not in hostlog.plain(prompt): raise Refused(f'the order of helper {a.by} did not hold the whole message of the owner. Start a fresh one with the order as it was given')
        if not exact_scope(hostlog.plain(prompt), hostlog.plain(what)): raise Refused(f'the {"answer" if r.log["codex"] else "order"} of helper {a.by} does not say "{what}", so nobody can see which permission it judged. Start a fresh one with the order as it was given')
        grant_history(r, since, whole, base, what, head, a.by)
        reader = a.by; r.s.event('helper_noted', run=r.id, id=a.by, purpose='CHECK', reason='checked the words for ' + a.id, task='', andon='')
    r.s.event('grant_recorded', context=dict(irreversible=a.irreversible), run=r.id, id=ident(a.id), action=a.action, target=a.target, place=a.place, allowed=0 if a.forbid else 1, until=a.until, quote=said, reader=reader, line=line, session=r.bound['session'], revoked='', revoked_line=0, revoked_in='', limits=json.dumps(lim, sort_keys=True, ensure_ascii=False))


def c_revoke(r, a):
    g = r.s.one("select * from grants where run=? and id=? and revoked=''", r.id, a.id)
    if not g: raise Refused(f'there is no grant {a.id} in force')
    if not g['allowed']:
        if not a.quote: raise Refused('only the owner lifts what is forbidden: --quote')
        if quoted(r, a.quote)[0] <= r.after(g['line'], g['session']): raise Refused('these words are not newer than the ban itself. Only new words of the owner lift it')
        wants(r, a, f'check lift {a.id}', f'{g["action"]} {g["target"]} at {g["place"]} is no longer forbidden', 'Repeating the ban, or allowing something else, is no such wish.')
    r.s.event('grant_revoked', run=r.id, id=a.id, revoked=a.reason, revoked_line=r.log['lines'], revoked_in=r.bound['session'])


def live_grant(r, name):
    g = r.s.one('select * from grants where run=? and id=? and allowed=1', r.id, name)
    if not g: return False
    try: return name in permitted(r, g['action'], g['target'], g['place'], decision=True)
    except Refused: return False


def permitted(r, action, target, place, given=None, decision=False):
    place = place_key(place)
    g = [x for x in r.s.all("select * from grants where run=? and action=? and target=? and until>=? and revoked=''",
                            r.id, action, target, datetime.date.today().isoformat()) if same_place(x['place'], place)]
    if any(not x['allowed'] for x in g): raise Refused(f'{action} to {target} at {place} is forbidden')
    if not g: raise Refused(f'there is no permission to {action} to {target} at {place}')
    d, why = pairs(given, 'with'), []
    for x in g:
        lim = json.loads(x['limits']); times = lim.pop('times', ''); odd = r.s.one("select id from effects where run=? and grant_id=? and status='UNKNOWN'", r.id, x['id']); used = r.s.one("select count(*) n from effects where run=? and grant_id=? and not (status='FAILED' and (reader<>'' or undoes<>''))", r.id, x['id'])['n']; bad = ([f'it was given for {times} time(s) and is used up'] if times and used >= int(times) else []) + ([f'nobody knows how its effect {odd["id"]} ended, look first'] if odd else []) + [f'{k} is not part of it' for k in d if k not in lim] + [f'{k} has to be stated (--with {k}=...)' for k in lim if not decision and k not in d] + [f'{k}={d[k]} is outside {lim[k]}' for k in lim if k in d and not within(d[k], lim[k])]
        if times and used >= int(times) and (f := r.s.one("select id from effects where run=? and grant_id=? and status='FAILED' and reader='' and undoes=''", r.id, x['id'])): bad.append(f'{f["id"]} failed, but part of it may have happened. Its use comes back when a fresh helper has seen that nothing did: effect-end {f["id"]} --status FAILED with --after, --witness and --by')
        if bad: why.append(f'{x["id"]}: {", ".join(bad)}')
    ok = [x['id'] for x in g if not any(w.startswith(x['id'] + ': ') for w in why)]
    if not ok: raise Refused('the permission does not cover this. ' + ' | '.join(why))
    return ok


def unknown(s):
    """After a backup was put back, nobody knows what was done since under a permission that is in force. That is said for each as an effect of unknown outcome: until somebody has looked, it counts as used and is not repeated. The permission itself ends: how often it was used, and whether it was taken back, is lost. New words of the owner are needed."""
    out = []
    for g in s.all("select g.* from grants g join runs r on r.id=g.run where r.status<>'CLOSED' and g.allowed=1 and g.revoked='' and g.until>=? order by g.run,g.id", datetime.date.today().isoformat()):
        i = f'backup-{s.one("select count(*) n from events")["n"]}'; out.append(f'{g["run"]}: effect {i} under {g["id"]}')
        s.event('effect_intended', run=g['run'], undoes='', reader='', line=0, session=g['session'], id=i, grant_id=g['id'], action=g['action'], target=g['target'], before='not known: the record was put back from a backup, and what was done since is not in it', after='', status='UNKNOWN', witness='', given='{}', undo='')
        s.event('grant_revoked', run=g['run'], id=g['id'], revoked='the record was put back from a backup', revoked_line=g['line'], revoked_in=g['session'])
    return out


def c_may(r, a):
    ok = permitted(r, a.action, a.target, a.place, a.given); return dict(allowed=ok, the_owner_wrote=[r.s.one('select quote from grants where run=? and id=?', r.id, g)['quote'] for g in ok])


def c_effect(r, a):
    g = r.s.one('select * from grants where run=? and id=?', r.id, a.grant)
    if not g: raise Refused(f'there is no grant {a.grant}')
    open_ = r.s.one("select e.id,e.status from effects e join grants x on x.run=e.run and x.id=e.grant_id where e.run=? and e.action=? and e.target=? and (x.place=?4 or (instr(x.place,'/') and lower(x.place)=lower(?4))) and e.status in('INTENT','UNKNOWN')", r.id, g['action'], g['target'], g['place'])
    if open_: raise Refused(f'{open_["id"]} is still {open_["status"]}: look whether it happened and settle it first, never repeat blindly')
    if a.grant not in permitted(r, g['action'], g['target'], g['place'], a.given): raise Refused(f'grant {a.grant} is not in force or does not cover this')
    grant = r.s.details('grant_recorded', run=r.id, id=a.grant)[0]
    irreversible = a.irreversible or grant.get('context', {}).get('irreversible', False)
    if g['action'] in ('publish', 'tag') or irreversible:
        version = pin(r, 'REVIEW')
        last = r.s.one("select verdict from rounds where run=? and kind='REVIEW' and pin=? order by no desc limit 1", r.id, version)
        if why := standing(r, 'REVIEW', version): raise Refused(why)
        if denied := r.denied(('review',)): raise Refused('; '.join(denied) + '. Record the answer and repair before REVIEW')
        if not last or last['verdict'] != 'PASS':
            raise Refused('A current whole REVIEW must pass first: ' + assess(r, 'REVIEW'))
        for row in r.s.all("select task,no from attempts where run=? and status='JOINED'", r.id):
            if changed := r.stale(row['task'], row['no']):
                raise Refused('Evidence changed since REVIEW: ' + ', '.join(changed) + '. Restore it or reopen the task and repeat REVIEW')
    if a.undoes:
        u = r.s.one('select * from effects where run=? and id=?', r.id, a.undoes)
        if not u or u['status'] not in ('DONE', 'FAILED'): raise Refused(f'{a.undoes} is {u["status"] if u else "unknown here"}. Only a settled effect is undone: look first what is there')
    r.s.event('effect_intended', context=dict(irreversible=irreversible), run=r.id, undoes=a.undoes or '', reader='', line=r.log['lines'], session=r.bound['session'], id=ident(a.id), grant_id=a.grant, action=g['action'], target=g['target'], before=a.before, after='', status='INTENT', witness='', given=json.dumps(pairs(a.given, 'with'), sort_keys=True, ensure_ascii=False), undo=a.undo)


def seen(r, a, order, since):
    """Somebody who did not do it looked whether an effect is as it is said to be."""
    if a.by == 'governor': raise Refused('a fresh helper looks, not the main agent')
    if r.who(a.by, order, since, 'PASS')[0] != 'HOST': raise Refused('the app log cannot be read, this effect cannot be confirmed')
    if hostlog.plain(a.after).casefold() not in hostlog.plain(r.log['agents'][a.by]['told']).casefold(): raise Refused(f'the order of helper {a.by} did not say what is said to be there now. Start a fresh one with the order as it was given')
    if no := [x for x in r.said_no(order, since) if x != a.by]: raise Refused(f'helper {no[0]} looked and said FAIL. That stands: settle it as UNKNOWN or as what it is')
    r.s.event('helper_noted', run=r.id, id=a.by, purpose='CHECK', reason='checked the effect ' + a.id, task='', andon='')


def c_effect_end(r, a):
    e = r.s.one("select * from effects where run=? and id=? and (status in('INTENT','UNKNOWN') or status='FAILED' and reader='' and undoes='' and ?='FAILED')", r.id, a.id, a.status)
    if not e: raise Refused(f'there is no open effect {a.id}')
    if a.status != 'UNKNOWN':
        if not (a.after and a.witness): raise Refused('say what is there now (--after) and name the saved proof (--witness file). If you do not know: --status UNKNOWN')
        p = member(r.root, a.witness); a.witness = f'{a.witness} sha256:{hashlib.sha256(p.read_bytes()).hexdigest()}'
    if a.status == 'FAILED' and not e['undoes'] and (a.by or e['status'] == 'FAILED'):
        order = f'check failed effect {a.id}'; since = r.after(e['line'], e['session'])
        if not a.by: raise Refused(f'a fresh helper looks first whether really nothing of it happened, then the same command with --by <agent id>. Its order:\n{order}\nIt was to {e["action"]} {e["target"]}. Before it was: "{e["before"]}"\nIt is said to be now: "{a.after}"\nLook for yourself. Did no part of it happen? PASS, FAIL or NONVERDICT (cannot judge) alone on the first line, and what you saw.')
        seen(r, a, order, since)
    if a.status == 'DONE' and not e['undoes']:
        if not re.fullmatch(r'\d{1,10}|timeout|none', a.exit or ''): raise Refused('how did the command end? --exit <number>, timeout, or none when there was no command')
        if a.exit != '0':  # it may have happened all the same, and only somebody who did not do it says so
            order = f'check effect {a.id}'; since = r.after(e['line'], e['session'])
            if not a.by: raise Refused(f'the command did not end with 0, so a fresh helper looks first whether it really happened, then the same command with --by <agent id>. Its order:\n{order}\nIt was to {e["action"]} {e["target"]}. Before it was: "{e["before"]}"\nIt is said to be now: "{a.after}"\nLook for yourself what is there now. Is that so? PASS, FAIL or NONVERDICT (cannot judge) alone on the first line, and what you saw.')
            seen(r, a, order, since)
        a.after = f'{a.after} (exit {a.exit})'
    if e['undoes'] and a.status == 'DONE':  # an undo procedure is no undo: somebody else compares what is there now with what was there before
        u = r.s.one('select * from effects where run=? and id=?', r.id, e['undoes']); order = f'check undo of {u["id"]}'; since = r.after(e['line'], e['session'])
        if not a.by: raise Refused(f'a fresh helper looks first whether the old state is really back, then the same command with --by <agent id>. Its order:\n{order}\nBefore it was: "{u["before"]}"\nLook for yourself what is there now. Is that state back? PASS, FAIL or NONVERDICT (cannot judge) alone on the first line, and what you saw.')
        if a.by == 'governor': raise Refused('a fresh helper looks, not the main agent')
        if r.who(a.by, order, since, 'PASS')[0] != 'HOST': raise Refused('the app log cannot be read, an undo cannot be confirmed')
        if hostlog.plain(u['before']).casefold() not in hostlog.plain(r.log['agents'][a.by]['told']).casefold(): raise Refused(f'the order of helper {a.by} did not say what was there before. Start a fresh one with the order as it was given')
        no = [x for x in r.said_no(order, since) if x != a.by]
        if no: raise Refused(f'helper {no[0]} looked and said FAIL. That stands: effect-end {a.id} --status FAILED, then another undo')
        r.s.event('helper_noted', run=r.id, id=a.by, purpose='CHECK', reason='checked the undo of ' + u['id'], task='', andon=''); r.s.event('effect_reverted', run=r.id, id=u['id'], status='REVERTED')
    if e['undoes'] and a.status == 'FAILED': r.s.event('item_added', run=r.id, id=f'undo-{a.id}', kind='FINDING', detail=f'{e["undoes"]} is not undone: {a.after}', source=f'effect {a.id}', status='OPEN', outcome='', task='', owner='', tracker='')
    r.s.event('effect_settled', run=r.id, id=a.id, reader=a.by or '', status=a.status, after=a.after or '', witness=a.witness or '')


def contents(top, status):
    """What git calls changed or new, each with what is in it now. Links are named, not followed."""
    out, parts, size = [], iter(status.split(b'\0')), 0
    for x in parts:
        if not x: continue
        if x[:1] in b'RC' or x[1:2] in b'RC': out.append(next(parts, b''))
        p = top / os.fsdecode(x[3:])
        size += os.lstat(p).st_size if os.path.lexists(p) else 0
        if size > 1 << 31: raise Refused('more than 2 GiB is not committed')
        out += [x, os.fsencode(now_at(p))]
    return b'\0'.join(out)


def git_program(root):
    """The first git on the search path that does not lie in the project: Windows would look there first."""
    for d in os.environ.get('PATH', '').split(os.pathsep):
        p = pathlib.Path(d.strip('"'), 'git.exe' if os.name == 'nt' else 'git')
        if p.is_absolute() and p.is_file() and os.access(p, os.X_OK) and not p.resolve().is_relative_to(root.resolve()): return str(p)
    raise OSError('no git')


def repo(root, identity=False):
    """Branch, commit and a digest of what is not committed. Looks only: no lock, no hook, no program named by the repository."""
    root = pathlib.Path(root)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')} | dict(GIT_TERMINAL_PROMPT='0')
    def git(*a, extra=()):
        x = subprocess.run([program, '--no-optional-locks', '-c', 'core.fsmonitor=false', '-c', f'core.hooksPath={os.devnull}', *extra, '-C', str(root), *a], capture_output=True, env=env, timeout=30, stdin=subprocess.DEVNULL)
        return x.stdout if x.returncode == 0 else None
    try:
        program = git_program(root); head = git('rev-parse', '--verify', 'HEAD')
        if identity:
            branch = git('symbolic-ref', '-q', '--short', 'HEAD')
            if not branch and not head: return dict(branch='unverified', commit='unverified')
            return dict(branch=branch.decode('utf8', 'replace').strip() if branch else 'NONE', commit=head.decode().strip() if head else 'NONE')
        if head is None: return dict(branch='unverified', head='unverified', dirty='unverified')
        off = [y for k in (git('config', '--name-only', '--get-regexp', r'^filter\..*\.(clean|process)$') or b'').decode('utf-8', 'replace').split('\n') if k for y in ('-c', k + '=')]
        dirty = git('status', '--porcelain', '-z', '--untracked-files=all', '--ignore-submodules=all', '--', '.', ':(exclude).IMPLEMENTAUDIT', extra=off)
        if dirty:  # the names alone would not show another content
            index = git('diff-index', '--cached', '--raw', '-z', '--no-ext-diff', '--ignore-submodules=all', 'HEAD', extra=off); top = git('rev-parse', '--show-toplevel'); dirty = contents(pathlib.Path(os.fsdecode(top.rstrip(b'\r\n'))), dirty) + index if index is not None and top else None
        return dict(branch=(git('symbolic-ref', '-q', '--short', 'HEAD') or b'no branch').decode('utf-8', 'replace').strip(), head=head.decode().strip(), dirty='unverified' if dirty is None else hashlib.sha256(dirty).hexdigest() if dirty else 'clean')
    except (OSError, subprocess.SubprocessError, Refused):
        if identity: return dict(branch='unverified', commit='unverified')
        return dict(branch='unverified', head='unverified', dirty='unverified')


def identity(root):
    if not there(pathlib.Path(root) / '.git'): return dict(branch='NONE', commit='NONE')
    return repo(root, identity=True)


def project(s, run):
    context = {kind: x['context'] for kind, data in s.all("select kind,data from events where kind in ('run_opened','run_status') order by seq")
               for x in [json.loads(data)] if x['id'] == run and 'context' in x and 'generation' not in x['context']}
    root = s.one('select tree from runs where id=?', run)['tree'] or s.root
    base = context.get('run_opened')
    current = identity(root)
    drift = [f'{k} was {base[k]}, now {v}' for k, v in current.items() if base and (base[k] != v or v == 'unverified')]
    return dict(base=base, current=current, drift=drift, plan_files=sorted(promised(s, run)),
                closure=context.get('run_status'))


def differences(s, run):
    """What is not as the last handover left it, and proof that changed since."""
    out = []; h = s.one('select * from handoffs where run=? order by no desc limit 1', run)
    if h:
        t = s.one('select tree from runs where id=?', run)['tree']; n = repo(t or s.root)
        for k, w in (('branch', 'branch'), ('head', 'commit'), ('dirty', 'uncommitted files')):
            if 'unverified' in (h[k], n[k]): out.append(f'{w}: unverified, git could not be read')
            elif h[k] != n[k]: out.append(f'{w}: was {h[k]}, is {n[k]}')
    return out


def c_handoff(r, a):
    said = wants(r, a, f'check handoff {r.id}', f'hand over run {r.id} now, with work still open')[1] if a.quote else ''; v = r.view()
    here = ([] if a.quote else v['ready']) + v['unrecorded'] + v['owed']
    if here: raise Refused('a handover is no way out of work that can go on now: ' + '; '.join(here) + ('' if a.quote else '. If the owner wants the handover now: --quote with the owner\'s words'))
    if r.denied(): raise Refused('a handover hides no FAIL: ' + '; '.join(r.denied()))
    n = r.s.one('select max(no) n from handoffs where run=?', r.id)['n'] or 0; state = r.s.one('select hash from events order by seq desc limit 1')['hash']
    r.s.event('handed_over', run=r.id, no=n + 1, session=r.bound['session'], state=state, reason=a.reason, quote=said, **repo(r.root))
    return dict(run=r.id, state=state, open={k: v[k] for k in ('ready', 'running', 'waiting', 'blocked', 'open') if v[k]}, next=f'in the new session: open {r.id} --title "{r.id}" --state {state}. Its first step is audit-state')


def c_plan(r, a):
    """Shape of the open work. Nothing is guessed: without times the length in minutes is unknown."""
    T = {t['id']: t for t in r.s.all("select * from tasks where run=? and status in('OPEN','OUTDATED')", r.id)}
    need = {t: set() for t in T}
    for e in r.s.all("select task,needs from edges where run=? and kind in('needs','effect')", r.id):
        if e['task'] in T and e['needs'] in T: need[e['task']].add(e['needs'])
    for t in T.values():
        if t['parent'] in T: need[t['parent']].add(t['id'])
    best = {}
    def chain(t, w):
        if (t, w) not in best: best[t, w] = max(([*chain(n, w), t] for n in need[t]), key=lambda c: sum(T[x]['minutes'] if w else 1 for x in c), default=[t])
        return best[t, w]
    longest = max((chain(t, False) for t in T), key=len, default=[]); timed = bool(T) and all(t['minutes'] for t in T.values())
    slow = max((chain(t, True) for t in T), key=lambda c: sum(T[x]['minutes'] for x in c), default=[]) if timed else []
    total = sum(t['minutes'] for t in T.values()); path = sum(T[x]['minutes'] for x in slow); v = r.view()
    return dict(open=len(T), longest_chain=longest, minutes=dict(all_work=total, longest_chain=path, chain=slow, at_least=round(path / total, 2)) if timed else 'unknown', room=v['room'], ready=v['ready'], waiting=v['waiting'], review=f'before the first start of a plan that matters: {assess(r, "PLAN")}')
