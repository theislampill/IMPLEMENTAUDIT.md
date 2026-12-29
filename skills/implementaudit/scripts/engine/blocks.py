"""The visible events of the work tree, made from what was just recorded. Nobody writes them by hand, so none can claim more than the record."""
import pathlib, re

import store

HERE = pathlib.Path(__file__).resolve()
CHILD = dict(AUDIT_STATE='audit-state', AUDIT_ASSESS='audit-assess', AUDIT_IMPLEMENT='audit-implement', AUDIT_ANDON='audit-andon')


def source(child):
    """The text of an internal skill, as plugin or as single skill."""
    for p in (HERE.parents[3] / child / 'SKILL.md',):
        if p.is_file(): return p
    return HERE.parents[3] / child / 'SKILL.md'


def loaded(r, name, child):
    """Whether the app's log of this helper shows that it opened the skill. A helper that only heard of it did not load it."""
    x = r.steps(name)
    if not x: return False
    asked = {i for i, skill, words in x['asked'] if f'{child}/SKILL.md' in re.sub(r'[\\/]+', '/', words) or skill.split(':')[-1] == child}
    return any(i in asked for i, _ in x['got'])


def block(say, *steps, **k):
    """One block for each step, so that a reader sees every one, and one sentence."""
    return '\n\n'.join('```ini\n' + '\n'.join(f'{a}={" ".join(str(b).split())}' for a, b in x.items()) + '\n```' for x in steps or [k]) + f'\n\n{say}'


def keep(r, seen):
    """What was printed and may not have reached the user yet. The Stop hook shows what is missing."""
    store.note('blocks', r.bound['session'], [*(store.note('blocks', r.bound['session']) or []), seen][-400:])


def unseen(sid, log):
    """The kept blocks that no message of the agent held. They are shown once."""
    flat = lambda t: ' '.join(t.split()); out = [b for t in store.note('blocks', sid) or [] for b in re.findall(r'```ini\n.*?\n```', t, re.S) if flat(b) not in log['chat']]
    if len(store.note('blocks', sid) or []) == 400: out.insert(0, 'There were more steps than fit here, the earlier ones are only in the record.')
    store.note('blocks', sid, False)
    return '\n\n'.join(dict.fromkeys(out))


def opened(parent, name, child, why):
    return block(f"I'm opening the `{name}` holon for the `{child}` skill under `{parent}` to {why}.", PARENT_HOLON=parent, CHILD_TASK=name, CHILD_TASK_KIND='GOVERNED_CHILD_SKILL', CHILD_SKILL_SELECTED=child, STATUS='OPEN', LOAD='UNVERIFIED')


def route(r, parent, name, child, helper, why, first=False):
    """first: nobody showed yet that it was opened."""
    yes = loaded(r, helper, child); head = dict(PARENT_HOLON=parent, CHILD_TASK=name, CHILD_SKILL_ROUTE=child, WORKER_TASK=helper)
    return block(f"I used the `{name}` holon with the `{child}` skill to {why}." if yes else f'Helper {helper} answered for `{name}`, but the log does not show that it read the `{child}` skill.',
                 *([dict(PARENT_HOLON=parent, CHILD_TASK=name, CHILD_TASK_KIND='GOVERNED_CHILD_SKILL', CHILD_SKILL_SELECTED=child, STATUS='OPEN')] if first else []), dict(head, LOAD='VERIFIED' if yes else 'UNVERIFIED'), dict(head, STATUS='RETURNED', RESULT=helper), dict(head, RESULT=helper, ACCEPTED='YES'), dict(head, EVENT='JOIN', RESULT=helper, JOINED='YES', CONSUMING_PARENT=parent))


def show(r, cmd, a, out):
    run = r.id
    if cmd in ('task', 'start', 'return', 'accept', 'reject', 'lost', 'join'):
        t = r.task(a.id); up = t['parent'] or run; at = r.s.one('select * from attempts where run=? and task=? order by no desc limit 1', run, a.id)
        head = dict(PARENT_HOLON=up, CHILD_TASK=a.id, CHILD_TASK_KIND='ORDINARY_HOLARCHIC_CHILD_TASK')
        if cmd == 'task': return block(f"I'm opening the `{a.id}` holon for `{up}`: {t['title']}.", **head, STATUS='OPEN', PURPOSE=t['title'])
        result = f'{a.id}-{at["no"]}'
        if cmd == 'start': return block(f'Helper {at["worker"]} works on `{a.id}` for `{up}`, attempt {at["no"]}.' + (f' The last one failed ({a.cls}): {a.because}' if a.because and at['no'] > 1 else ''), *([dict(head, STATUS='OPEN', ATTEMPT=at['no'])] if at['no'] > 1 else []), dict(head, STATUS='RUNNING', ATTEMPT=at['no'], WORKER_TASK=at['worker']))
        if cmd == 'lost': return block(f'The `{a.id}` holon ended without a return for `{up}`: {a.reason}', **head, STATUS='BLOCKED', ATTEMPT=at['no'], ACCEPTED='NO', JOINED='NO', CONSUMING_PARENT=up, CONSUMING_FRONTIER=run, PARENT_COMPLETE='NO')
        no = cmd == 'reject' or out.get('refused'); ok = cmd in ('accept', 'join') and not no
        say = f'I rejected `{result}` from `{a.id}` for `{up}` and kept the parent open.' if no else dict([('return', f'The `{a.id}` holon returned `{result}` to `{up}` for review.'), ('accept', f'I accepted `{result}` from `{a.id}` for `{up}`, checked by {at["checker"]}.'), ('join', f'I joined `{result}` from `{a.id}` into `{up}`.')])[cmd]
        return block(say, **head, **(dict(EVENT='JOIN') if cmd == 'join' and ok else {}), STATUS='RETURNED', RESULT=result, **(dict(DISPOSITION='REJECTED') if no else {}), ACCEPTED='YES' if ok else 'NO', JOINED='YES' if ok and cmd == 'join' else 'NO', CONSUMING_PARENT=up, CONSUMING_FRONTIER=run, PARENT_COMPLETE='NO')
    if cmd == 'replace' and not a.into: return block(f'The owner took `{a.id}` out: {a.reason}', PARENT_HOLON=r.task(a.id)['parent'] or run, CHILD_TASK=a.id, STATUS='CLOSED', DISPOSITION='SUPERSEDED', SUCCESSORS='NONE', ACCEPTED='NO', JOINED='NO')
    if cmd == 'replace': return block(f'`{a.id}` is replaced by {", ".join(a.into)}: {a.reason}', PARENT_HOLON=r.task(a.id)['parent'] or run, CHILD_TASK=a.id, STATUS='CLOSED', DISPOSITION='SUPERSEDED', SUCCESSORS=' '.join(a.into), ACCEPTED='NO', JOINED='NO')
    if cmd == 'andon': return opened(a.task, a.id, 'audit-andon', 'find the cause of: ' + a.cls)
    if cmd == 'andon-close': return block(f'Andon `{a.id}` is settled: {a.outcome}', CHILD_TASK=a.id, EVENT='ANDON_CLOSED', STATUS='CLOSED')
    if cmd == 'resume': return route(r, run, 'audit-state', 'audit-state', a.helper, 'compare the record with what is there')
    if cmd == 'helper' and a.purpose in CHILD and not r.log['finished'][a.id]['answer']: return block(f'Helper {a.id} ended without an answer for the `{CHILD[a.purpose]}` skill: {a.reason}', PARENT_HOLON=run, CHILD_TASK=a.andon or a.id, CHILD_SKILL_ROUTE=CHILD[a.purpose], WORKER_TASK=a.id, STATUS='BLOCKED', ACCEPTED='NO', JOINED='NO')
    if cmd == 'helper' and a.purpose == 'AUDIT_STATE' and r.s.one("select 1 from compactions where run=? and status='OWED'", run): return block(f'The answer of helper {a.id} for `audit-state` was not taken over, the look is still owed: {a.reason}', PARENT_HOLON=run, CHILD_TASK=a.id, CHILD_SKILL_ROUTE='audit-state', WORKER_TASK=a.id, STATUS='RETURNED', RESULT=a.id, DISPOSITION='REJECTED', ACCEPTED='NO', JOINED='NO')
    if cmd == 'helper' and a.purpose in CHILD:
        n = r.s.one('select task from andon where run=? and id=?', run, a.andon) if a.andon else None
        return route(r, n['task'] if n else a.task or run, a.andon or a.id, CHILD[a.purpose], a.id, 'answer: ' + a.reason, a.purpose in ('AUDIT_ASSESS', 'AUDIT_IMPLEMENT'))
    if cmd == 'round': return route(r, run, f'{a.kind.lower()}-round-{r.s.one("select max(no) n from rounds where run=? and kind=?", run, a.kind)["n"]}', 'audit-assess', a.by, f'review this version: {out["verdict"]}', True)
    if cmd == 'close': return block(f'The `{run}` run is complete after its own checks and the join of all required parts.', PARENT_HOLON=run, STATUS='CLOSED', PARENT_COMPLETE='YES')
    return ''
