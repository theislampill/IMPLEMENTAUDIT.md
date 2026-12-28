"""The visible events of the work tree, made from what was just recorded. Nobody writes them by hand, so none can claim more than the record."""
import json, pathlib

HERE = pathlib.Path(__file__).resolve()
CHILD = dict(AUDIT_STATE='audit-state', AUDIT_ASSESS='audit-assess', AUDIT_IMPLEMENT='audit-implement', AUDIT_ANDON='audit-andon')


def source(child):
    """The text of an internal skill, as plugin or as single skill."""
    for p in (HERE.parents[3] / child / 'SKILL.md', HERE.parents[2] / 'internal-procedures' / f'{child}.md'):
        if p.is_file(): return p
    return HERE.parents[3] / child / 'SKILL.md'


def loaded(r, name, child):
    """Whether the app's log of this helper shows that it opened the skill. A helper that only heard of it did not load it."""
    p = pathlib.Path(r.bound['log']).with_suffix('') / 'subagents' / f'agent-{name}.jsonl'; asked, ends = set(), (f'{child}/SKILL.md', f'internal-procedures/{child}.md')
    if not p.is_file(): return False
    for line in p.read_text(encoding='utf-8', errors='replace').splitlines():
        try: c = (json.loads(line).get('message') or {}).get('content')
        except (ValueError, AttributeError): continue
        for b in c if isinstance(c, list) else []:
            if not isinstance(b, dict): continue
            if b.get('type') == 'tool_use':
                i = b.get('input') if isinstance(b.get('input'), dict) else {}; words = ' '.join(str(v) for v in i.values()).replace('\\', '/')
                if any(e in words for e in ends) or b.get('name') == 'Skill' and str(i.get('skill', '')).split(':')[-1] == child: asked.add(b.get('id'))
            if b.get('type') == 'tool_result' and b.get('tool_use_id') in asked and not b.get('is_error'): return True
    return False


def block(say, *steps, **k):
    """One block for each step, so that a reader sees every one, and one sentence."""
    return '\n\n'.join('```ini\n' + '\n'.join(f'{a}={" ".join(str(b).split())}' for a, b in x.items()) + '\n```' for x in steps or [k]) + f'\n\n{say}'


def opened(parent, name, child, why):
    return block(f"I'm opening the `{name}` holon for the `{child}` skill under `{parent}` to {why}.", PARENT_HOLON=parent, CHILD_TASK=name, CHILD_TASK_KIND='GOVERNED_CHILD_SKILL', CHILD_SKILL_SELECTED=child, STATUS='OPEN', LOAD='UNVERIFIED')


def route(r, parent, name, child, helper, why):
    yes = loaded(r, helper, child); head = dict(PARENT_HOLON=parent, CHILD_TASK=name, CHILD_SKILL_ROUTE=child, WORKER_TASK=helper)
    return block(f"I used the `{name}` holon with the `{child}` skill to {why}." if yes else f'Helper {helper} answered for `{name}`, but the log does not show that it read the `{child}` skill.',
                 dict(head, LOAD='VERIFIED' if yes else 'UNVERIFIED'), dict(head, STATUS='RETURNED', RESULT=helper), dict(head, RESULT=helper, ACCEPTED='YES'), dict(head, EVENT='JOIN', RESULT=helper, JOINED='YES', CONSUMING_PARENT=parent))


def show(r, cmd, a, out):
    run = r.id
    if cmd in ('task', 'start', 'return', 'accept', 'reject', 'lost', 'join'):
        t = r.task(a.id); up = t['parent'] or run; at = r.s.one('select * from attempts where run=? and task=? order by no desc limit 1', run, a.id)
        head = dict(PARENT_HOLON=up, CHILD_TASK=a.id, CHILD_TASK_KIND='ORDINARY_HOLARCHIC_CHILD_TASK')
        if cmd == 'task': return block(f"I'm opening the `{a.id}` holon for `{up}`: {t['title']}.", **head, STATUS='OPEN', PURPOSE=t['title'])
        result = f'{a.id}-{at["no"]}'
        if cmd == 'start': return block(f'Helper {at["worker"]} works on `{a.id}` for `{up}`, attempt {at["no"]}.', *([dict(head, STATUS='OPEN', ATTEMPT=at['no'])] if at['no'] > 1 else []), dict(head, STATUS='RUNNING', ATTEMPT=at['no'], WORKER_TASK=at['worker']))
        if cmd == 'lost': return block(f'The `{a.id}` holon ended without a return for `{up}`: {a.reason}', **head, STATUS='BLOCKED', ATTEMPT=at['no'], ACCEPTED='NO', JOINED='NO', CONSUMING_PARENT=up, CONSUMING_FRONTIER=run, PARENT_COMPLETE='NO')
        no = cmd == 'reject' or out.get('refused'); ok = cmd in ('accept', 'join') and not no
        say = f'I rejected `{result}` from `{a.id}` for `{up}` and kept the parent open.' if no else dict([('return', f'The `{a.id}` holon returned `{result}` to `{up}` for review.'), ('accept', f'I accepted `{result}` from `{a.id}` for `{up}`, checked by {at["checker"]}.'), ('join', f'I joined `{result}` from `{a.id}` into `{up}`.')])[cmd]
        return block(say, **head, **(dict(EVENT='JOIN') if cmd == 'join' and ok else {}), STATUS='RETURNED', RESULT=result, **(dict(DISPOSITION='REJECTED') if no else {}), ACCEPTED='YES' if ok else 'NO', JOINED='YES' if ok and cmd == 'join' else 'NO', CONSUMING_PARENT=up, CONSUMING_FRONTIER=run, PARENT_COMPLETE='NO')
    if cmd == 'replace': return block(f'`{a.id}` is replaced by {", ".join(a.into)}: {a.reason}', PARENT_HOLON=r.task(a.id)['parent'] or run, CHILD_TASK=a.id, STATUS='CLOSED', DISPOSITION='SUPERSEDED', SUCCESSORS=' '.join(a.into), ACCEPTED='NO', JOINED='NO')
    if cmd == 'andon': return opened(a.task, a.id, 'audit-andon', 'find the cause of: ' + a.cls)
    if cmd == 'andon-close': return block(f'Andon `{a.id}` is settled: {a.outcome}', CHILD_TASK=a.id, EVENT='ANDON_CLOSED', STATUS='CLOSED')
    if cmd == 'resume': return route(r, run, 'audit-state', 'audit-state', a.helper, 'compare the record with what is there')
    if cmd == 'helper' and a.purpose in CHILD:
        n = r.s.one('select task from andon where run=? and id=?', run, a.andon) if a.andon else None
        return route(r, n['task'] if n else a.task or run, a.andon or a.id, CHILD[a.purpose], a.id, 'answer: ' + a.reason)
    if cmd == 'close': return block(f'The `{run}` run is complete after its own checks and the join of all required parts.', PARENT_HOLON=run, STATUS='CLOSED', PARENT_COMPLETE='YES')
    return ''
