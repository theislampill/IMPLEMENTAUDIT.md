"""SessionStart and Stop. Input: the app's JSON on stdin. Never blocks a tool, never stops a helper."""
import json, os, pathlib, re, sys
if sys.version_info < (3, 11): sys.exit('Python 3.11 is needed')  # the line that starts this file then tries the next one
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import blocks, export, hostlog, run, store
from store import Broken, Refused

TOOL = f'{pathlib.Path(sys.executable).stem} -I -B -X utf8 "{pathlib.Path(__file__).resolve().parent / "run.py"}"'


LIMIT = 50_000_000


def given(raw):
    """The app's input, or a plain error. Nothing half-read is used."""
    if len(raw) > LIMIT: raise ValueError('it is too large')
    def once(pairs):
        d = dict(pairs)
        if len(d) != len(pairs): raise ValueError('it names one thing twice')
        return d
    d = json.loads(raw.decode('utf-8'), object_pairs_hook=once)
    if not isinstance(d, dict) or not isinstance(d.get('session_id'), str) or not d['session_id'].strip(): raise ValueError('it names no session')
    for k in ('transcript_path', 'cwd', 'hook_event_name'):
        if d.get(k) is not None and not isinstance(d[k], str): raise ValueError(f'{k} is no text')
    if d.get('hook_event_name') not in ('SessionStart', 'Stop'): raise ValueError('it is for no event that is handled here')
    return d


def linked(i):
    """The run of this session, or None for an ordinary chat."""
    n = store.note('linked', i['session_id']); cwd = n['root'] if n else i.get('cwd') or os.getcwd()
    local = i.get('cwd') or os.getcwd()
    if store.there(store.root_of(local) / '.IMPLEMENTAUDIT' / 'run.db'): cwd = local
    try: s = store.Store(cwd)
    except FileNotFoundError:
        if n: raise Broken('the database is gone and there is no copy') from None
        return None
    except Broken:
        if n: raise
        return None
    try: s.check_root()
    except Refused as e:
        s.close()
        raise Broken(str(e)) from e
    try: r = run.Run(s, i['session_id'])
    except Refused:
        try:
            if n: s.verify(); raise Broken('the database does not know this session any more, though a run was opened in it') from None
        finally: s.close()
        return None
    except BaseException: s.close(); raise
    r.hook_generation = i.get('generation')
    if i.get('transcript_path'): r.bound = dict(r.bound, log=i['transcript_path'])
    if not n and not r.taken() and not r.stale_binding(r.hook_generation):
        store.note('linked', i['session_id'], dict(root=str(s.root)))
    return r


def start(i):
    log = i.get('transcript_path') or (store.note('sessions', i['session_id']) or {}).get('log', '')
    try: r = linked(i)
    except Broken as e: return say(f'IMPLEMENTAUDIT CANNOT CHECK its run: {e}')
    if not r:
        store.note('sessions', i['session_id'], dict(log=log))
        return old_runs(i)
    s = r.s
    try:
        if s.one('select status from runs where id=?', r.id)['status'] != 'OPEN': return None
        if r.taken(): return say(f'Run {r.id} was taken over by session {r.taken()}. Change nothing in it from here.')
        with s.write():
            if s.one('select status from runs where id=?', r.id)['status'] != 'OPEN' or r.taken(): return None  # it ended, or went to another session, while this start waited for the database
            if r.stale_binding(r.hook_generation): return say('Old or missing generation. Check run.py status before working.')
            store.note('sessions', i['session_id'], dict(log=log))
            r.owe('SessionStart')
            if i.get('source') == 'compact' and not r.view()['owed']:  # the app says so and its log does not yet, or never
                s.event('compaction_owed', run=r.id, session=i['session_id'], mark=f"hook-compact-{s.one('select count(*) n from events')['n']}-{r.log['lines']}", found_by='SessionStart', status='OWED', helper='', summary='', bytes_read=0, bytes_returned=0)
            export.write(s, r.id, r)
        s.verify(); s.backup(); v = r.view(); owed = v['owed']; ready = v['ready'] and 'Ready: ' + ' | '.join(v['ready'][:5]) + (f' | and {len(v["ready"]) - 5} more' if len(v['ready']) > 5 else '') + '.'
        RUN = f'{TOOL} --session {i["session_id"]}'
        if not owed and i.get('source') != 'compact': return say(' '.join(filter(None, (f'Run {r.id} is open.', ready, f'State: {RUN} status', store.board(s.root)))), r.bound['host'] == 'codex')
        return say(f'Run {r.id} is open and the conversation was compacted. Nothing is on hold: running helpers go on, do not stop or restart them. '
                   f'Do this first: {audit(r, RUN)}', r.bound['host'] == 'codex')
    except Broken as e: return say(f'IMPLEMENTAUDIT CANNOT CHECK its run: {e}')
    finally: s.close()


def old_runs(i):
    """Only where this version has no record yet, so that nobody is told "no run" beside an unfinished one."""
    cwd = i.get('cwd') or os.getcwd(); here = store.root_of(cwd) / '.IMPLEMENTAUDIT'
    if (here / 'run.db').exists(): return None
    o = store.older(cwd); return say('IMPLEMENTAUDIT: ' + o) if o else None


def audit(r, RUN):
    skill = blocks.source('audit-state'); show = blocks.opened(r.id, 'audit-state', 'audit-state', 'compare the record with what is there')
    return (f'start one fresh helper whose order begins "audit-state for {r.id}": it first reads {skill}, then runs exactly `{RUN} status` and answers with the id of every open task, and in at most 150 further words what matters and the next step. '
            f'When it has returned: {RUN} resume --helper <agent id>. Show this before you start it:\n{show}')


def say(t, codex=False): t = hostlog.codex_words(t) if codex else t; return dict(hookSpecificOutput=dict(hookEventName='SessionStart', additionalContext=t))


def stop(i):
    sid = i['session_id']
    try:
        r = linked(i)
        if not r: return None
        try:
            out = decide(r, i.get('last_assistant_message'))
            if r.taken() or r.stale_binding(r.hook_generation): return out
            seen = blocks.unseen(sid, r.log)
            if r.bound['host'] == 'codex' and out: out = hostlog.codex_words(out)
            if seen: out = dict(out or {}, systemMessage='\n\n'.join(filter(None, ((out or {}).get('systemMessage'), seen))))
        finally: r.s.close()
        store.note('refused', sid, False); return out
    except Exception as e:  # nothing here may turn into a silent pass
        log = hostlog.read(i.get('transcript_path'), sid)
        seen = (store.note('pause-seen', sid) or {}).get('line', 0)
        if any(n > seen for n in log['pauses']) or hostlog.is_pause(log['human']): store.note('pause-seen', sid, dict(line=log['lines'])); return dict(systemMessage=f'Paused by the owner. IMPLEMENTAUDIT could not check its run: {e}')
        if store.note('refused', sid) or not store.note('refused', sid, dict(why=str(e))): return dict(systemMessage=f'IMPLEMENTAUDIT: UNPROTECTED, NOTHING CLOSED. The run could not be checked: {e}')
        return dict(decision='block', reason=f'IMPLEMENTAUDIT cannot check its run: {e}. Try the repair (`{TOOL} --session {sid} restore`), then stop again. Do not claim that the run is finished.')


def claimed(r, said):
    """Closing words, alone on a line, that the store does not confirm. They can only make a stop fail, never help it."""
    if not isinstance(said, str): return ''
    said = re.sub(r'(?ms)^ {0,3}(```|~~~).*?^ {0,3}\1', '', said); w = set(re.findall(r'(?m)^[ \t*`]*(AUDIT_COMPLETE|IMPLEMENTAUDIT_RUN_COMPLETE|AUDIT_HANDOFF|ANDON_HANDOFF)[ \t*`]*$', said))
    if w & {'AUDIT_HANDOFF', 'ANDON_HANDOFF'}:  # true only while nothing happened in this run after the handover and nothing can go on
        last = [e['kind'] for e in r.s.all('select kind,data from events order by seq desc') if r.id in (json.loads(e['data']).get('run'), json.loads(e['data']).get('id'))][:1]; v = r.view()
        if r.handed() or last == ['handed_over'] and not (v['ready'] or v['unrecorded'] or v['owed']): w -= {'AUDIT_HANDOFF', 'ANDON_HANDOFF'}
    return ', '.join(sorted(w))


def decide(r, said=None):
    RUN = f'{TOOL} --session {r.bound["session"]}'
    s = r.s; s.verify(); st = s.one('select status from runs where id=?', r.id)['status']
    if st == 'CLOSED': return None
    if r.taken(): return dict(systemMessage=f'Run {r.id} was taken over by session {r.taken()}. This session no longer works on it.')
    if st == 'PAUSED': false = claimed(r, said); return dict(systemMessage=f'Run {r.id} is paused, not finished.' + (f' The last message says {false}, that is not true.' if false else ''))
    with s.write():
        if r.taken() or s.one('select status from runs where id=?', r.id)['status'] != 'OPEN': return None
        if r.stale_binding(r.hook_generation):
            note = f'Old or missing generation. Check run.py status. Use --generation {r.generation} on commands or hand off to a fresh session.'
            if r.hook_generation is None and r.view()['owed'] and not r.pause():
                return dict(decision='block', reason=note + ' Join the audit-state with resume first.')
            return dict(systemMessage=note)
        drift = export.drift(s, r.id); r.owe('Stop'); pause = r.pause()
        if pause: r.set_pause()
        export.write(s, r.id, r)
    s.backup(); v = r.view(); false = claimed(r, said)
    if pause: return dict(systemMessage='. '.join([f'Run {r.id} is paused by the owner, not finished', *([drift + ' did not match the database and was written again'] if drift else []), *([f'The last message says {false}, that is not true'] if false else [])]))
    if r.handed() and not v['unrecorded'] and not v['owed'] and not false: return dict(systemMessage=f'Run {r.id} was handed over because the owner wanted it, it is not finished. ' + '; '.join(v['ready'] + v['running'] + v['waiting']))
    why = [f'Your last message says {false}, the store does not. Take that back in your next message'] if false else []
    reading = r.busy('audit-state for ' + r.id, r.owed_line())
    notes = ([f'{drift} did not match the database and was written again'] if drift else []) + (['The app log could not be read: helpers and an owner pause are UNVERIFIED (the owner can interrupt with Esc)'] if v['log'] != 'known' else [])
    if v['owed'] and reading: v['running'].append(f'audit-state helper {reading[-1]} is reading the state; join its answer when it returns'); v['unrecorded'] = [k for k in v['unrecorded'] if k not in reading]
    elif v['owed']: why.append('A compaction or a takeover needs its audit-state: ' + audit(r, RUN))
    if v['unrecorded']: why.append('Helpers without a record: ' + ', '.join(v['unrecorded']) + f'. Record each: {RUN} start, or {RUN} helper <id> --purpose CHECK|AUDIT_ASSESS|AUDIT_IMPLEMENT|AUDIT_ANDON|SIDE --reason ...')
    if v['ready']: why.append('Ready work: ' + ' | '.join(v['ready']))
    if v['open'] and not v['running'] and not v['waiting'] and not v['blocked']: why.append('Still open: ' + ' | '.join(v['open']))
    if not why and not v['running'] and not v['waiting']:
        why.append('Nothing runs and nothing can start: ' + ' | '.join(v['blocked']) if v['blocked'] else (f'All required tasks are done, but {r.finish()}' if r.finish() else f'All required tasks are done. Finish with {RUN} close') if v['done'] else 'The run has no tasks yet')
    if why: return dict(decision='block', reason=f'Run {r.id} is not finished. ' + ' || '.join(why + notes) + '. If the owner wants a stop now, the owner writes: pause')
    return dict(systemMessage=f'Run {r.id} goes on later. ' + '; '.join(v['running'] + v['waiting'] + notes))


if __name__ == '__main__':
    for f in (sys.stdin, sys.stdout): f.reconfigure(encoding='utf-8')
    try: data = given(sys.stdin.buffer.read(LIMIT + 1))
    except Exception as e: out = dict(systemMessage=f'IMPLEMENTAUDIT: UNPROTECTED, NOTHING CHECKED. The input of the app could not be read: {e}')
    else:
        if os.path.isdir(data.get('cwd') or ''): store.BASE = data['cwd']
        out = (stop if data.get('hook_event_name') == 'Stop' else start)(data)
    if out: print(json.dumps(out, ensure_ascii=False))
