"""Reads the session log of Claude Code or Codex by the shape of its records, never by app version. Facts only, no permission.
known=False means the shape was not recognised: the answer is then "unverified", never "nothing there"."""
import json, os, pathlib, re
import basic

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


def words(c):
    """The text of a message, or of a list of pieces. What is no text is left out."""
    return c if isinstance(c, str) else '\n'.join(b['text'] for b in c if isinstance(b, dict) and isinstance(b.get('text'), str)) if isinstance(c, list) else ''


def owner(out, c, n, marked):
    if isinstance(c, list) and any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in c): return
    if isinstance(c, list) and any(isinstance(b, dict) and b.get('type') == 'text' and not isinstance(b.get('text'), str) for b in c): out['odd'] = True  # words of a person that cannot be read
    text = words(c)
    if plain(text) and not re.match(r'<(local-command|command-|task-notification|bash-)', plain(text)): out['own'].append((n, text, marked))


def ending_of(out, k, end):
    """A helper can be asked again and end twice. Its newest answer counts, but a FAIL it once gave stays beside it."""
    was = out['finished'].get(k, {})
    no = was.get('no') or end.get('no') or (end['answer'] if basic.first(end['answer']) == 'FAIL' else '')
    if was.get('status') in ('failed', 'killed') and not was.get('resumed'):
        end = was
    out['finished'][k] = {**end, 'no': no}


def resumed(out, name, line):
    if not isinstance(name, str): return
    prior = out['finished'].get(name)
    if prior and prior['status'] in ('failed', 'killed') and line > prior.get('line', 0):
        prior['resumed'] = True


def ended(out, note):
    """The app's notice that a helper ended. Only the head counts, so a helper cannot write a notice for another one into its answer."""
    m = re.match(r'\s*<task-notification>\s*<task-id>([\w-]+)</task-id>(.*)', note, re.S)
    if not m: return
    head, _, rest = m[2].partition('<result>'); st = re.search(r'<status>(\w+)</status>', head)
    ending_of(out, m[1], dict(line=out['lines'], status=st[1] if st else '', answer=rest.rpartition('</result>')[0].strip()))


def parsed(line):
    try: r = json.loads(line)
    except ValueError: return {}
    return r if isinstance(r, dict) else {}


def meta(path):
    """The first record of a Codex log, or {}: which session this is, and for a helper its parent and its name."""
    try:
        with open(path, encoding='utf-8', errors='replace') as h: r = parsed(h.readline(4_000_000))
    except (OSError, TypeError): return {}
    p = r.get('payload'); return p if r.get('type') == 'session_meta' and isinstance(p, dict) and isinstance(p.get('id'), str) else {}


def segments(path, id):
    """All logs of one Codex session, oldest first: a session that was taken up again may go on in a new file."""
    path = pathlib.Path(path); top = path.parents[3] if len(path.parents) > 3 and re.fullmatch(r'\d{4}', path.parents[2].name) else path.parent
    more = sorted((f for f in top.rglob(f'*-{id}.jsonl') if not f.is_symlink() and meta(f).get('id') == id), key=lambda f: f.name) if re.fullmatch('[0-9a-f-]{36}', id) else []
    return top, more if any(f.name == path.name for f in more) else [path]


def lines(parts):
    """Every line once, counted through all parts. What a later part only repeats is passed over, but keeps its number."""
    n, old = 0, set()
    for p in parts:
        new = set()
        with open(p, encoding='utf-8', errors='replace') as h:
            for line in h:
                n += 1
                if len(parts) > 1: k = hash(line); new.add(k); line = '' if k in old else line
                yield n, line
        old |= new


def codex_log(session):
    """The log of a Codex session by its number, or None."""
    top = pathlib.Path(os.environ.get('CODEX_HOME') or pathlib.Path.home() / '.codex') / 'sessions'
    return next(iter(sorted(f for f in top.rglob(f'*-{(session or "").lower()}.jsonl') if not f.is_symlink())), None) if re.fullmatch(r'[0-9a-f-]{36}', (session or '').lower()) else None


def name_for(order):
    """Codex stores the order of a helper unreadably. Its name is readable, so there the name carries the order."""
    return re.sub('[^a-z0-9<>]+', '_', order.casefold()).strip('_')


def codex_words(x):
    """Every order that an answer of the engine asks for, with the name that carries it on Codex."""
    if isinstance(x, dict): return {k: codex_words(v) for k, v in x.items()}
    if isinstance(x, list): return [codex_words(v) for v in x]
    if not isinstance(x, str): return x
    x = re.sub(r'(order (?:contains|begins|says) )((?:"[^"]+"(?:, )?)+)', lambda m: f'name (task_name) is "{name_for(m[2])}", or that and _2, _3 for a further one, and whose {m[1]}{m[2]}', x)
    return re.sub(r'Its order:\n([^\n]+)', lambda m: f'Its name (task_name) is "{name_for(m[1])}", and its answer has to repeat the text in quotation marks word for word. Its order:\n{m[1]}', x)


def ending(path):
    """How the last turn of a Codex helper ended, and its own last answer. None: it is still at work."""
    end, no = None, ''
    with open(path, encoding='utf-8', errors='replace') as h:
        for line in h:
            if not re.search(r'"(task_started|task_complete|turn_aborted)"', line[:400]): continue
            p = parsed(line).get('payload'); k = p.get('type') if isinstance(p, dict) else None
            if k == 'task_started': end = None
            if k == 'task_complete' and (not end or end['status'] != 'killed'):
                answer = (p.get('last_agent_message') or '').strip()
                if not no and basic.first(answer) == 'FAIL': no = answer
                end = dict(status='completed', answer=answer, no=no)
            if k == 'turn_aborted': end = dict(status='killed', answer='', no=no)
    return end


def codex(path, me):
    """The same facts from a Codex log. What a person typed is marked by the app; a message without any mark makes the log unverified."""
    out = dict(known=False, codex=True, lines=0, chat='', compactions={}, agents={}, calls={}, finished={}, files={}, human='', said=[], pauses=[], problems=0); own, unmarked, seen = [], 0, 0; top, parts = segments(path, me['id'])
    for n, line in lines(parts):
        out['lines'] = n
        if not line: continue
        if not line.startswith('{') or not line.rstrip().endswith('}'): out['problems'] += 1; continue
        if not (re.search(r'"(compacted|message|function_call|function_call_output)"', line[:400])): continue  # the big records are left unread, a log may hold more than 100 MB
        r = parsed(line); p = r.get('payload')
        if r.get('sessionId', me['id']) != me['id']: continue
        if not isinstance(p, dict): out['problems'] += 1; continue
        k = p.get('type')
        if r.get('type') == 'compacted': out['compactions'][str(p.get('compaction_response_id') or f'line-{n}')] = n
        if r.get('type') != 'response_item': continue
        seen += 1
        if k == 'function_call' and p.get('name') == 'spawn_agent':
            a = parsed(p.get('arguments') or ''); out['calls'][p.get('call_id')] = dict(line=n, name=str(a.get('task_name') or ''))
        if k == 'function_call_output' and p.get('call_id') in out['calls']:
            c = out['calls'].pop(p['call_id']); full = parsed(p.get('output') if isinstance(p.get('output'), str) else '').get('task_name')  # a launch the app refused has none
            if isinstance(full, str):
                name = leaf = full.split('/')[-1]; k = 1
                while name in out['agents']: k += 1; name = f'{leaf}.{k}'  # the same name again is another helper. It never takes the place of the first
                out['agents'][name] = dict(line=c['line'], text=re.sub(r'\baudit (state|andon|assess|implement)\b', r'audit-\1', full.split('/')[-1].replace('_', ' ')), told='', full=full)
        if k == 'message' and p.get('role') == 'assistant' and '```ini' in line: out['chat'] += ' ' + ' '.join(' '.join(str(b.get('text')) for b in p.get('content') or [] if isinstance(b, dict)).split())
        if k == 'message' and p.get('role') == 'user':
            m = (p.get('internal_chat_message_metadata_passthrough') or {}).get('content_item_metadata'); c = p.get('content') if isinstance(p.get('content'), list) else []
            if not isinstance(m, list) or len(m) != len(c) or any(isinstance(b, dict) and not isinstance(b.get('text', ''), str) for b in c): unmarked += 1; continue
            t = '\n'.join(b.get('text', '') for b, x in zip(c, m) if isinstance(b, dict) and isinstance(x, dict) and (x.get('provenance') or {}).get('type') == 'user')
            if plain(t): own.append((n, t))
    if out['agents']:
        kids = {}
        for f in sorted((f for f in top.rglob('*.jsonl') if f.name[:18] >= parts[0].name[:18] and not f.is_symlink()), key=lambda f: f.name):  # the name begins with the day. No helper is older than its session, so older logs stay unopened
            m = meta(f)
            if m.get('parent_thread_id') == me['id']: kids.setdefault(m.get('agent_path'), []).append((m['id'], str(f)))
        for full, fs in kids.items():
            names = [k for k, a in out['agents'].items() if a['full'] == full]; ends = [ending(f) for _, f in fs]
            if len(fs) != len(names) or len({i for i, _ in fs}) < len(fs):  # a log too many or too few, or one helper twice: nobody can say whose it is. A FAIL in any of them stands
                no = next((e for e in ends if e and basic.first(e['answer']) == 'FAIL'), dict(status='unclear, its logs do not match the helpers of this name', answer=''))
                for k in names: ending_of(out, k, no); out['agents'][k]['told'] = no['answer']
                continue
            for k, (_, f), e in zip(names, fs, ends):
                out['files'][k] = f
                if e: ending_of(out, k, e); out['agents'][k]['told'] = e['answer']  # the order cannot be read, so what it had to hold must stand in the answer
    out['said'] = [(n, plain(t)) for n, t in own]; out['pauses'] = [n for n, t in own if is_pause(t)]; out['human'] = own[-1][1] if own else ''
    out['known'] = seen > 0 and not unmarked and out['problems'] * 20 <= out['lines']
    return out


def broke(t):
    """Whether a Codex tool answer says that the command failed. Only its own head counts, never what the command printed."""
    r = parsed(t); m = r.get('metadata') if isinstance(r.get('metadata'), dict) else {}; code = r.get('exit_code', m.get('exit_code'))
    if r: return code not in (None, 0)
    return bool(re.search(r'(?mi)^(script failed|(process exited with code|exit code:?)\s*-?[1-9])', t.split('Output:')[0][:400]))


def steps(path):
    """What a helper did, from its own log: its models, what it asked its tools for, and what came back. None: that log is not there."""
    models, asked, got = [], [], []
    try: h = open(path, encoding='utf-8', errors='replace')
    except (OSError, TypeError): return None
    flat = words
    with h:
        for line in h:
            r = parsed(line); m = r.get('message') if isinstance(r.get('message'), dict) else {}; p = r.get('payload') if isinstance(r.get('payload'), dict) else {}
            model = m.get('model') or (p.get('model') if r.get('type') == 'turn_context' else None)
            if isinstance(model, str) and model[:1] != '<' and model not in models: models.append(model)
            for b in m['content'] if isinstance(m.get('content'), list) else []:
                if isinstance(b, dict) and b.get('type') == 'tool_use': i = b.get('input') if isinstance(b.get('input'), dict) else {}; asked.append((b.get('id'), str(i.get('skill', '')) if b.get('name') == 'Skill' else '', ' '.join(str(v) for v in i.values())))
                if isinstance(b, dict) and b.get('type') == 'tool_result' and not b.get('is_error'): got.append((b.get('tool_use_id'), flat(b.get('content'))))
            if r.get('type') == 'response_item' and p.get('type') in ('custom_tool_call', 'function_call'): asked.append((p.get('call_id'), '', str(p.get('input') or p.get('arguments') or '')))
            if r.get('type') == 'response_item' and p.get('type') in ('custom_tool_call_output', 'function_call_output'):
                t = flat(p.get('output'))
                if not any(broke(x) for x in ([words([y]) for y in p['output']] if isinstance(p.get('output'), list) else [t])): got.append((p.get('call_id'), t.replace('\\"', '"')))
    return dict(models=models, asked=asked, got=got)


def read(path, session=None):
    me = meta(path)
    if me and session is not None and me['id'] != session: return read(None)
    if me: return codex(path, me)
    out = dict(known=False, codex=False, lines=0, chat='', compactions={}, agents={}, calls={}, finished={}, human='', own=[], said=[], pauses=[], problems=0, odd=False)
    kinds = 0
    try: handle = open(path, encoding='utf-8', errors='replace')
    except (OSError, TypeError): return out
    with handle:
        for n, line in enumerate(handle, 1):
            out['lines'] = n
            try: r = json.loads(line)
            except ValueError: out['problems'] += 1; continue
            if not isinstance(r, dict) or not isinstance(r.get('type'), str): out['problems'] += 1; continue
            if session is not None and r.get('sessionId', session) != session: continue
            m = r.get('message') if isinstance(r.get('message'), dict) else {}
            c = m.get('content')
            if r['type'] in ('user', 'assistant') and isinstance(r.get('uuid'), str) and isinstance(c, (str, list)): kinds += 1
            if r.get('isSidechain'): continue
            if r['type'] == 'system' and r.get('subtype') == 'compact_boundary' and r.get('uuid'): out['compactions'][r['uuid']] = n
            if r['type'] == 'assistant' and isinstance(c, list):
                for b in c:
                    if isinstance(b, dict) and b.get('type') == 'text' and '```ini' in str(b.get('text')): out['chat'] += ' ' + ' '.join(words([b]).split())
                    if isinstance(b, dict) and b.get('type') == 'tool_use' and b.get('name') == 'SendMessage':
                        i = b.get('input')
                        if isinstance(i, dict) and (i.get('message') or i.get('content')):
                            resumed(out, i.get('to') or i.get('recipient'), n)
                    if isinstance(b, dict) and b.get('type') == 'tool_use' and b.get('name') in ('Agent', 'Task'):
                        i = b.get('input') if isinstance(b.get('input'), dict) else {}
                        if i.get('prompt'): resumed(out, i.get('resume'), n)
                        out['calls'][b.get('id')] = dict(line=n, text=f"{i.get('description', '')}\n{i.get('prompt', '')}", model=str(i.get('model') or ''))
            if r['type'] == 'user':
                t = r.get('toolUseResult')
                if isinstance(t, dict) and isinstance(t.get('agentId'), str) and isinstance(c, list):
                    for b in c:
                        if isinstance(b, dict) and b.get('tool_use_id') in out['calls']:
                            call = out['calls'].pop(b['tool_use_id'])
                            resumed(out, t['agentId'], call['line'])
                            out['agents'].setdefault(t['agentId'], call)
                    if t.get('status') in ('completed', 'failed', 'killed'): ending_of(out, t['agentId'], dict(line=n, status=t['status'], answer=words(t.get('content'))))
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
    out['known'] = kinds > 0 and not out['odd'] and out['problems'] * 20 <= out['lines']
    for a in out['agents'].values(): a['told'] = a['text']
    return out
