"""Readable copy of a run. Written, never read back as state. A changed copy is reported."""
import hashlib, json, os, time
import model
from store import TABLES, Refused, is_link


def folder(s, run): return s.root / '.IMPLEMENTAUDIT' / 'runs' / run


def render(s, run, project=None):
    import records
    project = project or records.project(s, run)
    n = s.one('select count(*) n, max(hash) h from events')['n']; last, at = s.one('select hash,at from events order by seq desc limit 1')
    out = [f'# Run {run}', '', 'Written by run.py from the database. Editing this file changes nothing.', '', f'Events: {n}. Last event: {last} at {at}', '']
    out += ['Git and plan: ' + json.dumps(project, ensure_ascii=False), '']
    data = dict(project=project)
    for t in TABLES:
        rows = [dict(r) for r in s.all(f'select * from {t} where {"id" if t == "runs" else "run"}=? order by rowid', run)]
        if t == 'jobs':
            for row in rows: row.update(records.job_details(s, run, row['id']))
        if t == 'tasks':
            reads = {d['id']: d.get('context', {}).get('reads', []) for d in s.details('task_added', run=run)}
            if any(reads.values()):
                for row in rows: row['reads'] = reads[row['id']]
        data[t] = rows
        if not rows: continue
        cols = [c for c in rows[0] if c != 'run']; cell = lambda v: str(v).replace('\\', '\\\\').replace('|', '\\|').replace('\n', ' ')
        out += [f'## {t}', '', '| ' + ' | '.join(cols) + ' |', '|' + '---|' * len(cols)] + ['| ' + ' | '.join(cell(r[c]) for c in cols) + ' |' for r in rows] + ['']
    body = '\n'.join(out)
    return body + '\nsha256 of the text above: ' + hashlib.sha256(body.encode()).hexdigest() + '\n', json.dumps(dict(events=n, last=last, at=at, **data), ensure_ascii=False, indent=1) + '\n'


def swap(tmp, to):
    for n in range(20):  # Windows refuses while a reader holds the old file
        try: return os.replace(tmp, to)
        except PermissionError:
            if n == 19: raise
            time.sleep(.05)


def own(d):
    for p in (d.parent, d, d / 'STATE.md', d / 'state.json', d / 'status.json'):
        if is_link(p): raise Refused(f'{p} is a link. The export is written only into the project itself')
    return d


def answer(s, r, project=None):
    """The answer of `status` at this event, for readers such as Obeya. It also rests on the app's log and the clock, so it is not compared later."""
    v = r.answer(); w = s.one('select title,status from runs where id=?', r.id); e = s.one('select seq,hash,at from events order by seq desc limit 1')
    return json.dumps(dict(run=r.id, project=project, title=w['title'], status=w['status'], events=e['seq'], last=e['hash'], at=e['at'], progress=v['progress'], room=v['room'], log=v['log'], tasks=v['tasks'], next=v.get('next', ''), taken_over_by=v.get('taken_over_by', ''), entries=model.entries(v)), ensure_ascii=False, indent=1) + '\n'


def write(s, run, r):
    import records
    d = own(folder(s, run))
    project = records.project(s, run)
    d.mkdir(parents=True, exist_ok=True); md, js = render(s, run, project)
    for name, body in (('STATE.md', md), ('state.json', js), ('status.json', answer(s, r, project))):  # a reader never sees half a file
        tmp = d / f'.{name}.{os.getpid()}.tmp'
        try: tmp.write_text(body, encoding='utf-8', newline='\n'); swap(tmp, d / name)
        finally: tmp.unlink(missing_ok=True)
    return dict(written=str(d), project=project)


def drift(s, run):
    """Compares with what the database would write now. Export and database are written together, so a difference is an edit, or a crash between the two."""
    d = own(folder(s, run)); md, js = render(s, run)
    return ', '.join(n for n, want in (('STATE.md', md), ('state.json', js)) if not (d / n).is_file() or (d / n).read_bytes() != want.encode())
