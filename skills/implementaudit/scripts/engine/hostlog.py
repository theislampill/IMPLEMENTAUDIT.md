"""Reads a Claude Code session log by the shape of its records, never by app version. Facts only, no permission.
known=False means the shape was not recognised: the answer is then "unverified", never "nothing there"."""
import json, re

PAUSE = {a + b for a in ('pause', 'stop', 'please pause', 'please stop', 'pause the run', 'stop the run', 'pause work', 'stop work') for b in ('', ' now', ' please', ' for now', ' here')}


def plain(text):
    """Only the app's own hidden prefix is removed. Pasted text stays marked, so a pasted "pause" is not the owner's."""
    text = re.sub(r'<system-reminder>.*?</system-reminder>', ' ', text, flags=re.S)
    return ' '.join(text.split())


def is_pause(text):
    return re.sub(r'[\s.!,]+', ' ', plain(text).casefold()).strip() in PAUSE


def typed(x, r):
    """Typed by a person, as far as the app says: marked human, or without any mark. Notices, helpers, hooks, replays and errors carry another mark."""
    if any(r.get(k) or x.get(k) for k in ('isMeta', 'isCompactSummary', 'isReplay', 'isVisibleInTranscriptOnly', 'isApiErrorMessage', 'sourceToolAssistantUUID', 'parentToolUseID')) or 'toolUseResult' in r or r.get('promptSource') in ('hook', 'system'): return False
    o = x.get('origin'); return o is None or isinstance(o, dict) and o.get('kind') == 'human'


def owner(out, c, n, marked):
    if isinstance(c, list) and any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in c): return
    text = c if isinstance(c, str) else '\n'.join(b.get('text', '') for b in c if isinstance(b, dict) and b.get('type') == 'text') if isinstance(c, list) else ''
    if plain(text) and not re.match(r'<(local-command|command-|task-notification|bash-)', plain(text)): out['own'].append((n, text, marked))


def ended(out, note):
    """The app's notice that a helper ended. Only the head counts, so a helper cannot write a notice for another one into its answer."""
    m = re.match(r'\s*<task-notification>\s*<task-id>([\w-]+)</task-id>(.*)', note, re.S)
    if not m: return
    head, _, rest = m[2].partition('<result>'); st = re.search(r'<status>(\w+)</status>', head)
    out['finished'][m[1]] = dict(status=st[1] if st else '', answer=rest.rpartition('</result>')[0].strip())


def read(path):
    out = dict(known=False, lines=0, compactions={}, agents={}, calls={}, finished={}, human='', own=[], said=[], pauses=[], problems=0)
    kinds = 0
    try: handle = open(path, encoding='utf-8', errors='replace')
    except (OSError, TypeError): return out
    with handle:
        for n, line in enumerate(handle, 1):
            out['lines'] = n
            try: r = json.loads(line)
            except ValueError: out['problems'] += 1; continue
            if not isinstance(r, dict) or not isinstance(r.get('type'), str): out['problems'] += 1; continue
            m = r.get('message') if isinstance(r.get('message'), dict) else {}
            c = m.get('content')
            if r['type'] in ('user', 'assistant') and isinstance(r.get('uuid'), str) and isinstance(c, (str, list)): kinds += 1
            if r.get('isSidechain'): continue
            if r['type'] == 'system' and r.get('subtype') == 'compact_boundary' and r.get('uuid'): out['compactions'][r['uuid']] = n
            if r['type'] == 'assistant' and isinstance(c, list):
                for b in c:
                    if isinstance(b, dict) and b.get('type') == 'tool_use' and b.get('name') in ('Agent', 'Task'):
                        i = b.get('input') if isinstance(b.get('input'), dict) else {}
                        out['calls'][b.get('id')] = dict(line=n, text=f"{i.get('description', '')}\n{i.get('prompt', '')}")
            if r['type'] == 'user':
                t = r.get('toolUseResult')
                if isinstance(t, dict) and isinstance(t.get('agentId'), str) and isinstance(c, list):
                    for b in c:
                        if isinstance(b, dict) and b.get('tool_use_id') in out['calls']:
                            out['agents'].setdefault(t['agentId'], out['calls'].pop(b['tool_use_id']))
                    if t.get('status') in ('completed', 'failed', 'killed'): out['finished'][t['agentId']] = dict(status=t['status'], answer='\n'.join(b.get('text', '') for b in t.get('content') or [] if isinstance(b, dict)))
                elif isinstance(c, list):
                    for b in c:  # a launch the app refused never became a helper
                        if isinstance(b, dict) and b.get('type') == 'tool_result' and b.get('is_error'): out['calls'].pop(b.get('tool_use_id'), None)
                if typed(r, r): owner(out, c, n, bool(r.get('origin')))
            q = r.get('attachment') if r['type'] == 'attachment' else None  # typed while the agent was working
            if isinstance(q, dict) and q.get('type') == 'queued_command' and q.get('commandMode') == 'prompt' and typed(q, r): owner(out, q.get('prompt'), n, bool(q.get('origin')))
            note = r.get('content') if r['type'] == 'queue-operation' else c if isinstance(c, str) else ''
            if isinstance(note, str) and not (isinstance(r.get('origin'), dict) and r['origin'].get('kind') == 'human'): ended(out, note)
    own = out.pop('own'); real = [x for x in own if x[2]] or own  # the app marks what a person typed. Unmarked text counts only in a session where nothing is marked, driven by a program
    out['said'] = [(n, plain(t)) for n, t, _ in real]; out['pauses'] = [n for n, t, _ in real if is_pause(t)]; out['human'] = real[-1][1] if real else ''
    out['known'] = kinds > 0 and out['problems'] * 20 <= out['lines']
    return out
