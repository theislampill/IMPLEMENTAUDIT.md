"""Obeya: watch IMPLEMENTAUDIT tasks flip through their steps. Reads only the logs of threads you open, uses no AI.

  python -I -B -X utf8 obeya.py [LINK] [--once] [--tasks] [--store] [--board] [--all] [--plain] [--no-recent] [--seconds 1.3]
Starts empty. Paste a Codex thread link or a Claude Code session ID into the window: it says whether that thread is active and shows its tasks.
Threads you opened stay in a recent list until they have been silent for 24 hours. Open one window per thread to watch several.
Key 4 shows the run store of the thread: tasks, attempts, waits, Andons and where the blocks and the store differ.
Keys: up/down pick a task (also page up/down, home, end), left/right look at its earlier or later steps, enter open or close the picked card, 1 active, 2 needs andon, 3 finished (Tab goes round), a everything, c all cards big or small, r replay, b back to the start screen, q quit.
"""
import argparse, json, math, os, pathlib, re, shutil, stat, sys, textwrap, threading, time, unicodedata
HOME = pathlib.Path(os.environ.get('CODEX_HOME') or pathlib.Path.home() / '.codex') / 'sessions'
CLAUDE = pathlib.Path(os.environ.get('CLAUDE_CONFIG_DIR') or pathlib.Path.home() / '.claude') / 'projects'

def state_file():
    """The recent list belongs to the user. None, so no list, when that folder would be inside the program or the logs."""
    base = os.environ.get('LOCALAPPDATA') if os.name == 'nt' else os.environ.get('XDG_STATE_HOME')
    f = pathlib.Path(base or pathlib.Path.home() / ('AppData/Local' if os.name == 'nt' else '.local/state')) / 'obeya' / 'recent.json'
    try:
        real = f.resolve()
        mine = pathlib.Path(__file__).resolve().parent
        return None if not f.is_absolute() or f.is_symlink() or any((real.is_relative_to(x.resolve()) for x in (mine, HOME.parent, CLAUDE.parent))) else f
    except (OSError, RuntimeError):
        return None
Y, W, O, G, R, D, B, X = ('\x1b[93m', '\x1b[97m', '\x1b[38;5;209m', '\x1b[92m', '\x1b[91m', '\x1b[90m', '\x1b[1m', '\x1b[0m')
ANSI = re.compile('\\x1b\\[[0-9;?]*[A-Za-z]')
STEPS = ('OPEN', 'LOADED', 'RETURNED', 'ACCEPTED', 'JOINED')
UUID = re.compile('[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', re.I)
rgb = lambda r, g, b: f'\x1b[38;2;{r};{g};{b}m'
clean = lambda s: ''.join((c if c.isprintable() else ' ' for c in str(s)))

def epoch(s):
    import datetime
    d = datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))
    if d.tzinfo is None:
        raise ValueError('a time without a zone')
    return d.timestamp()

def ago(t, now):
    s = max(0, int(now - t))
    return f'{s}s' if s < 60 else f'{s // 60} min' if s < 3600 else f'{s // 3600}h {s % 3600 // 60:02}m'

def reached(f):
    """The steps this one block claims."""
    r = set()
    if f.get('STATUS') == 'OPEN' or f.get('EVENT') == 'DISPATCH':
        r.add('OPEN')
    if f.get('LOAD') == 'VERIFIED':
        r.add('LOADED')
    if f.get('STATUS') == 'RETURNED':
        r.add('RETURNED')
    if f.get('ACCEPTED') == 'YES':
        r.add('ACCEPTED')
    if f.get('JOINED') == 'YES':
        r.add('JOINED')
    return r
CLOSING = {'SUPERSEDED', 'REJECTED'}

def broke(f):
    """The word with which this block says that it ended without a usable result, or ''. BLOCKED_BY_OWNER counts as BLOCKED."""
    x = [m[0] for m in (re.match('(BLOCKED|REFUSED|FAILED)(?![A-Z0-9])', f.get(k, '')) for k in ('RESULT', 'STATUS')) if m]
    return '' if 'JOINED' in reached(f) else x[0].lower() if x else 'rejected' if f.get('DISPOSITION') == 'REJECTED' else ''

def named(name, tx):
    return re.search('(?<![\\w-])' + re.escape(name) + '(?![\\w-])', tx)

def blocks(tx):
    """The ini blocks of a message: ([(block, text after it)], all other text, number of quoted blocks). A block inside another fence is a quote."""
    out = []
    rest = []
    fence = ''
    mine = False
    cur = []
    for l in tx.splitlines():
        m = re.match(' {0,3}(`{3,}|~{3,})[ \\t]*(.*)$', l)
        if not fence and m and (not ('`' in m[2] and m[1][0] == '`')):
            fence = m[1]
            mine = fence == '```' and m[2].strip() == 'ini'
            cur = []
            if not mine:
                (out[-1][1] if out else rest).append(l)
        elif fence:
            end = m and m[1][0] == fence[0] and (len(m[1]) >= len(fence)) and (not m[2].strip())
            if mine and end:
                out.append((cur, []))
            elif mine:
                cur.append(l)
            else:
                (out[-1][1] if out else rest).append(l)
            if end:
                fence = ''
                mine = False
        else:
            (out[-1][1] if out else rest).append(l)
    return ([(a, '\n'.join(b)) for a, b in out], '\n'.join(rest + [l for _, b in out for l in b]), max(0, len(re.findall('```ini[ \\t]*\\r?\\n(?=[^`]*CHILD_TASK)', tx)) - len(out)))

class Task:

    # full: None automatic, True open, False closed
    def __init__(s, name, t):
        s.name = name
        s.opened = t
        s.frames = []
        s.at = 0
        s.flip = 0
        s.hold = False
        s.parent = None
        s.kids = []
        s.crew = set()
        s.hidden = 0
        s.seen = 0
        s.named = None
        s.pname = None
        s.doubt = ''
        s.attempt = 1
        s._now = (0, {})
        s.full = None
    last = property(lambda s: s.frames[-1][0])
    why = property(lambda s: next((f['PURPOSE'] for _, f, _ in s.frames if 'PURPOSE' in f), ''))

    @property
    def ended(s):
        """An OPEN after this is a new attempt."""
        return any((reached(f) & {'RETURNED', 'JOINED'} or f.get('DISPOSITION') in CLOSING or broke(f) for _, f, _ in s.frames))

    @property
    def broke(s):
        return next((t for t, f, _ in s.frames if broke(f)), s.last)

    @property
    def now(s):
        """What its blocks say together: a field keeps its last stated value, so a later note does not take an outcome back."""
        if s._now[0] != len(s.frames):
            f = {}
            for _, g, _ in s.frames:
                f.update(g)
            s._now = (len(s.frames), f)
        return s._now[1]

    @property
    def joined(s):
        return s.now.get('JOINED') == 'YES'

    @property
    def closed(s):
        """Closed without joining, by its own block. Only SUPERSEDED closes. A rejection leaves the need open, and any other word closes nothing."""
        return 'closed, replaced by a newer try' if s.now.get('DISPOSITION') == 'SUPERSEDED' and (not any(('JOINED' in reached(f) for _, f, _ in s.frames))) else ''

    def notes(s, upto):
        """Steps that do not fit together: [(step, words)]"""
        out = []
        cur = {}
        seen = False
        ill = ''
        said = {}
        for _, f, _ in s.frames[:upto + 1]:
            g = reached(f)
            late = 'JOINED' if 'JOINED' in g else 'ACCEPTED' if 'ACCEPTED' in g else ''
            for k, word in (('RESULT', 'result'), ('CONSUMING_FRONTIER', 'frontier')):
                if k not in f:
                    continue
                if late and cur.get(k, f[k]) != f[k]:
                    out.append((late, f'{late.lower()} {word} {f[k]}, but {cur[k]} was returned'))
                if not late or k not in cur:
                    cur[k] = f[k]
            if 'WORKER' in f:
                if 'RETURNED' in g and cur.get('WORKER', f['WORKER']) != f['WORKER']:
                    out.append(('RETURNED', f"returned by {f['WORKER']}, but {cur['WORKER']} had it"))
                cur['WORKER'] = f['WORKER']
            for k, step in (('LOAD', 'LOADED'), ('ACCEPTED', 'ACCEPTED'), ('JOINED', 'JOINED')):
                if k not in f:
                    continue
                yes = 'VERIFIED' if k == 'LOAD' else 'YES'
                if said.get(k) == yes != f[k]:
                    out.append((step, f'{k}={yes} before, but a later block says {k}={f[k]}'))
                said[k] = f[k]
            if 'JOINED' in g and f.get('ACCEPTED') == 'NO':
                out.append(('ACCEPTED', 'joined, but the same block says ACCEPTED=NO'))
            if f.get('EVENT') == 'JOIN' and f.get('JOINED', 'YES') != 'YES':
                out.append(('JOINED', f"a join, but the same block says JOINED={f['JOINED']}"))
            if late and f.get('STATUS') == 'OPEN':
                out.append((late, f'{late.lower()}, but the same block says OPEN'))
            x = broke({**f, 'JOINED': 'NO'})
            if late and (x or ill):
                out.append((late, f'{late.lower()}, but it was {x or ill} and no new try was opened'))
            # blocked without a return: the same worker may still return
            if x and (not (x == 'blocked' and 'RETURNED' not in g and ('RESULT' not in f))):
                ill = x
            if 'JOINED' in g:
                if not seen and f.get('PARENT_COMPLETE') == 'YES' and (f.get('EVENT') != 'JOIN'):
                    out.append(('NO JOIN', "its own join was never announced, only the parent's summary says so"))
                if f.get('EVENT') == 'JOIN' and 'RESULT' not in f:
                    out.append(('UNNAMED', f"its join does not say which result was joined, {cur['RESULT']} was returned before") if 'RESULT' in cur else ('NO RESULT', 'joined, but no block ever named the result'))
                if f.get('DISPOSITION') in CLOSING:
                    out.append(('JOINED', f"joined, but its own block also says {f['DISPOSITION']}"))
                seen = True
            elif seen and f.get('DISPOSITION') in CLOSING:
                out.append(('JOINED', f"joined, but a later block says {f['DISPOSITION']}"))
        return list(dict.fromkeys(out))

    @property
    def bad(s):
        """It ended without a usable result: blocked, refused, failed or rejected. '' if not, or if it was joined later."""
        return broke(s.now)

    @property
    def verdict(s):
        """What its steps say together, for its state and for its parent: 'wrong' = a step contradicts another block, 'gap' = joined with a step missing, 'joined', or ''."""
        n = len(s.frames) - 1
        v = {x for _, x in s.track(n)}
        return 'wrong' if 'odd' in v else '' if not s.joined else 'gap' if v != {'done'} or any((x == 'UNNAMED' for x, _ in s.notes(n))) else 'joined'

    @property
    def clash(s):
        return next((b for a, b in s.notes(len(s.frames) - 1) if a in STEPS or a == 'NO RESULT'), '')

    def track(s, upto):
        """done / skipped / waiting for each step, from the blocks shown so far"""
        fr = [f for _, f, _ in s.frames[:upto + 1]]
        odd = {k for k, _ in s.notes(upto)}
        got = [reached(f) for f in fr]
        skill = any(('CHILD_SKILL_SELECTED' in f or 'CHILD_SKILL_ROUTE' in f for _, f, _ in s.frames))
        top = max((STEPS.index(x) for g in got for x in g), default=-1)
        out = []
        for i, k in enumerate(STEPS):
            if k == 'LOADED' and (not skill):
                continue
            own = any((g and max(map(STEPS.index, g)) == i for g in got))
            out.append((k, 'odd' if k in odd or (k == 'JOINED' and 'NO RESULT' in odd) else 'skipped' if k == 'JOINED' and 'NO JOIN' in odd else 'done' if own else 'skipped' if i < top else 'wait'))
        return out

    def count(s):
        """step shown, furthest step reached so far, steps in total"""
        names = [n for n, _ in s.track(0)]
        far = lambda i: max((names.index(x) + 1 for _, f, _ in s.frames[:i + 1] for x in reached(f) if x in names), default=0)
        return (far(s.at), far(len(s.frames) - 1), len(names))

    def label(s):
        a, b, n = s.count()
        return f'step {a} of {b}, out of {n}'

    def move(s, d):
        """Look one block back or forward. Looking back stops the card from moving on by itself."""
        s.at = max(0, min(len(s.frames) - 1, s.at + d))
        s.hold = s.at < len(s.frames) - 1
        s.flip = time.time()

def memo(f):
    """While one picture is drawn nothing changes, so each answer is worked out once."""

    def g(s, *a):
        if s.seen_ is None:
            return f(s, *a)
        key = (f.__name__, *a)
        if key not in s.seen_:
            s.seen_[key] = f(s, *a)
        return s.seen_[key]
    return g
# the start screen reads in the background
LOCK = threading.RLock()

class Thread:

    def __init__(s, path, kind=None):
        s.path = path
        s.kind = kind or ('claude' if CLAUDE in path.parents else 'codex')
        s.app = 'Claude Code' if s.kind == 'claude' else 'Codex'
        s.calls = {}
        s.fault = {}
        s.silent = set()
        s.pos = 0
        s.head = s.tail = b''
        s.file = 0
        s.damaged = 0
        s.quoted = 0
        s.lost = ''
        s.seen_ = None
        s.notice = ''
        s.tasks = []
        s.workers = {}
        s.runs = {}
        s.ended = {}
        s.ids = {}
        s.logs = {}
        s.checked = 0
        s.error = ''
        s.window = []
        s.skill = None
        s.turn = None
        s.alive = 0
        s.busy = False
        s.title = title(path.stem[-36:]) if s.kind == 'codex' else ''
        s.child = path.parent.name == 'subagents'
        s.root = 'The agent'
        s.touched = 0

    def read(s):
        """Read complete new lines only. Returns the number of new blocks."""
        with LOCK:
            try:
                n = s.read_()
                s.lost = ''
                return n
            except OSError as e:
                s.lost = type(e).__name__
                raise

    def read_(s):
        n = 0
        with open(s.path, 'rb') as h:
            head = h.read(256)
            at = max(0, s.pos - 256)
            h.seek(at)
            was = os.fstat(h.fileno())
            # another file under the same name: nothing old may stay
            if was.st_size < s.pos or not head.startswith(s.head) or h.read(s.pos - at) != s.tail or (s.file and was.st_ino != s.file):
                busy = s.busy
                s.__init__(s.path, s.kind)
                s.busy = busy
                s.notice = 'The log was replaced, so it was read again from the start.'
            s.head = head
            s.file = was.st_ino
            h.seek(s.pos)
            for l in h:
                if not l.endswith(b'\n'):
                    break
                s.pos += len(l)
                s.tail = (s.tail + l[-256:])[-256:]
                if l.strip() and (not (l.startswith(b'{') and l.rstrip().endswith(b'}'))):
                    s.damaged += 1
                    continue
                if s.kind == 'claude':
                    try:
                        n += s.claude(l)
                    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
                        s.damaged += 1
                    continue
                m = re.match(b'\\{"timestamp":"([^"]+)"', l)
                try:
                    s.alive = max(s.alive, epoch(m[1].decode())) if m else s.alive
                except (ValueError, OverflowError):
                    s.damaged += 1
                    continue
                m = re.search(b'"payload":\\{"type":"(task_started|task_complete|turn_aborted)"', l[:220])
                if m:
                    s.turn = (m[1].decode(), s.alive)
                    s.error = ''
                    if m[1] == b'task_complete' and b'"error":{' in l:
                        try:
                            s.error = clean((json.loads(l)['payload'].get('error') or {}).get('message') or 'error')
                        except (ValueError, AttributeError):
                            s.error = 'error'
                if b'"session_meta"' in l[:120]:
                    s.child = b'"parent_thread_id":"' in l[:4000]
                if b'```ini' in l or b'"AgentMessage"' in l or b'SubAgentActivity' in l or (b'"collaboration"' in l):
                    try:
                        n += s.row(json.loads(l))
                    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
                        s.damaged += 1
                        continue
        return n

    def claude(s, l):
        """One line of a Claude Code log. Claude has no 'turn finished' line: the last message says why it stopped."""
        if b'"type":"custom-title"' in l[:200] or b'"type":"ai-title"' in l[:200]:
            o = json.loads(l)
            s.title = clean(o.get('customTitle') or o.get('aiTitle') or s.title)
            return 0
        # the app says that a background worker ended
        if l.startswith(b'{"type":"queue-operation"') and b'<task-notification>' in l:
            o = json.loads(l)
            x = o.get('content') if o.get('operation') == 'enqueue' else ''
            i = re.match('<task-notification>\\s*<task-id>([\\w-]+)</task-id>', x or '')
            m = i and re.search('<status>(\\w+)</status>', x)
            for w in [w for w, v in s.ids.items() if m and v == i[1] and (s.workers.get(w, ('idle',))[0] == 'run')]:
                q = epoch(o['timestamp'])
                s.workers[w] = ('idle', q)
                s.ended[w, s.runs[w]] = q
                if m[1] != 'completed':
                    s.fault[w, s.runs[w]] = m[1]
            return 0
        # the steps that the Stop hook of implementaudit showed, because the agent had not
        if b'"type":"hook_system_message"' in l and b'"hookEvent":"Stop"' in l and b'```ini' in l:
            try:
                o = json.loads(l)
                x = o['attachment']['content']
                l = json.dumps(dict(type='assistant', timestamp=o['timestamp'], message=dict(role='assistant', stop_reason='end_turn', content=[dict(type='text', text=x)])), separators=(',', ':')).encode()
            except (KeyError, TypeError, ValueError):
                return 0
        # bookkeeping, often very large
        if l.startswith(b'{"type":"') and (not l.startswith((b'{"type":"assistant"', b'{"type":"user"'))):
            return 0
        a = b'"type":"assistant"' in l
        u = not a and b'"type":"user"' in l
        if not (a or u) or (b'"isSidechain":true' in l and (not s.child)) or b'"isMeta":true' in l:
            return 0
        key = b'"timestamp":"'
        at = [re.match(b'[0-9T:.-]+Z', l[i + len(key):i + len(key) + 40]) for i in (l.find(key), l.rfind(key)) if i >= 0]
        at = [epoch(x[0].decode()) for x in at if x]
        if not at:
            return 0
        # a tool result may carry a time of its own
        t = at[0] if len(set(at)) == 1 else epoch(json.loads(l)['timestamp'])
        if u:
            # a summary the app wrote, not a new turn
            if b'"isCompactSummary":true' in l:
                return 0
            own = ''
            stop = b'"[Request interrupted by user'
            # only when the message itself starts with it, not when it is quoted
            if b'"<local-command' in l or b'"<command-name>' in l or stop in l:
                c = json.loads(l)['message']['content']
                own = c if isinstance(c, str) else next((x.get('text', '') for x in c if isinstance(x, dict) and x.get('type') == 'text'), '')
            if own.startswith(('<local-command', '<command-name>')):
                return 0
            s.alive = max(s.alive, t)
            s.turn = ('turn_aborted' if own.startswith('[Request interrupted by user') else 'task_started', t)
            s.error = ''
            if b'"tool_use_id"' in l and s.calls:
                s.returned(json.loads(l), t)
            return 0
        s.alive = max(s.alive, t)
        stop = re.search(b'"stop_reason":"(\\w+)"', l)
        bad = b'"isApiErrorMessage":true' in l
        ended = bad or (stop and stop[1] in (b'end_turn', b'stop_sequence', b'refusal'))
        s.turn = ('task_complete' if ended else 'task_started', t)
        s.error = 'the app reported an error' if bad else 'refused by the model' if stop and stop[1] == b'refusal' else ''
        n = 0
        if b'"type":"text"' not in l and b'"type":"tool_use"' not in l:
            return 0
        for c in json.loads(l)['message']['content']:
            if c.get('type') == 'text':
                n += s.say(c['text'], t)
            if c.get('type') == 'tool_use' and c['name'] in ('Agent', 'Task', 'SendMessage'):
                i = c['input']
                w = clean(i.get('name') or i.get('description') or '')[:40] if c['name'] != 'SendMessage' else next((k for k, v in s.ids.items() if v == i.get('to')), clean(i.get('to') or ''))
                if c['name'] == 'SendMessage' and w not in s.workers:
                    continue
                # a second worker with the same description
                if c['name'] != 'SendMessage' and s.workers.get(w, ('idle',))[0] == 'run':
                    n_ = 2
                    while s.workers.get(f'{w} #{n_}', ('idle',))[0] == 'run':
                        n_ += 1
                    w = f'{w} #{n_}'
                s.calls[c['id']] = w
                s.start(w, t)
                for k in s.window:
                    k.crew.add((w, s.runs[w]))
        return n

    def returned(s, o, t):
        """The answer to a worker call: its log ID, and whether it is already done."""
        for c in o['message']['content']:
            w = s.calls.get(c.get('tool_use_id')) if isinstance(c, dict) else None
            if not w:
                continue
            q = o.get('toolUseResult')
            q = q if isinstance(q, dict) else {}
            if q.get('agentId'):
                s.ids[w] = clean(q['agentId'])
            if q.get('status') == 'completed' or c.get('is_error'):
                s.workers[w] = ('idle', t)
                s.ended[w, s.runs[w]] = t

    def status(s, now):
        """From Codex's own log: is a turn running, and when was the last line written?"""
        q = ago(s.alive, now)
        kind = 'This is a worker thread. ' if s.child else ''
        if s.lost:
            return (f'{kind}UNCLEAR: the log cannot be read now ({s.lost}). This picture is {q} old.', 'odd')
        if s.alive - now > 120:
            return (f"{kind}UNCLEAR: the newest log line is dated ahead of this computer's clock.", 'odd')
        if not s.turn:
            return (kind + 'NOT STARTED: no turn in the log.', 'off')
        if s.turn[0] == 'task_started':
            if now - s.alive < 600:
                return (f'{kind}ACTIVE: working now, last sign of life {q} ago.', 'on')
            return (f'{kind}UNCLEAR: its turn never ended, but nothing was written for {q}.', 'odd')
        return (f"{kind}NOT ACTIVE: last turn {('was stopped' if s.turn[0] == 'turn_aborted' else 'ended with an error' if s.error else 'finished')} {ago(s.turn[1], now)} ago{(': ' + s.error[:80] if s.error else '')}.", 'off')

    def heat(s, now):
        """The same facts in short, for the recent list."""
        kind = s.status(now)[1]
        q = ago(s.alive, now)
        if kind == 'on':
            return ('still hot', f'{q} ago', 'hot')
        if kind == 'odd':
            return ('gone quiet, look?', f'mid-turn, silent for {q}', 'warm')
        return ('still warm', 'finished ' + q + ' ago', 'warm') if now - s.alive < 3600 else ('cold, continue?', 'finished ' + q + ' ago', 'cold')

    @memo
    def latest(s, name):
        """The newest attempt of every task with this name, by the parent it was announced under."""
        return {x.pname: x for x in s.tasks if x.name == name and (not x.doubt)}

    def which(s, name, f, t):
        """The attempt a block belongs to. A name alone is not enough: two parents may each have a child with the same name."""
        P = f.get('PARENT_HOLON') or f.get('CONSUMING_PARENT')
        L = s.latest(name)
        opening = 'OPEN' in reached(f)
        doubt = ''
        k = L.get(P)
        two = f.get('CONSUMING_PARENT') or P
        if two != P:
            doubt = f'names two parents, {P} and {two}'
        elif P and (not k):
            # opened without a parent, and now it names one
            k = L.pop(None, None)
            if not k and L and (not opening):
                doubt = f"names the parent {P}, but was opened under {' and '.join(map(str, L))}"
        elif not P and len(L) > 1:
            w = [x for x in L.values() if f.get('WORKER') and f['WORKER'].split('/')[-1] in (x.named or ())]
            k = w[0] if len(w) == 1 else None
            if not k and (not opening):
                doubt = f"could belong to {len(L)} tasks with this name, under {' and '.join((str(x or 'no parent') for x in L))}"
        elif not P and L:
            k = next(iter(L.values()))
        if doubt:
            k = next((x for x in s.tasks if x.name == name and x.doubt == doubt), None)
        if k and (not doubt) and (not opening) and (k.attempt > 1) and (not k.ended) and (f.get('DISPOSITION') in CLOSING) and any((x.name == name and x.pname == k.pname and (x.attempt == k.attempt - 1) and (not x.joined) and (not x.closed) for x in s.tasks)):
            doubt = f"{f['DISPOSITION']} could mean try {k.attempt - 1} or try {k.attempt}"
            k = next((x for x in s.tasks if x.name == name and x.doubt == doubt), None)
        if k and (not doubt) and opening and k.ended:
            new = Task(name, t)
            new.pname = k.pname if P is None else P
            new.attempt = k.attempt + 1
            s.tasks.append(new)
            return (new, True)
        if k:
            if P and (not doubt):
                k.pname = P
            return (k, False)
        k = Task(name, t)
        k.pname = P
        k.doubt = doubt
        s.tasks.append(k)
        return (k, True)

    def link(s, k):
        """Put a task under its parent. It never moves to another parent afterwards."""
        if k.parent or not k.pname or k.doubt:
            return
        L = list(s.latest(k.pname).values())
        if not L:
            # a recovery after a handover may hang under a task from the older thread
            if s.root == 'The agent' and k.frames[0][1].get('CHILD_TASK_KIND') != 'GOVERNED_CHILD_SKILL':
                s.root = k.pname
            return
        # two parents with that name: about() says so
        if len(L) > 1:
            return
        x = L[0]
        n = 0
        # never a circle, and never deeper than 64
        while x:
            if x is k or n > 63:
                return
            x = x.parent
            n += 1
        k.parent = L[0]
        L[0].kids.append(k)

    def start(s, w, t):
        s.silent.discard(w)
        if s.workers.get(w, ('idle',))[0] != 'run':
            s.runs[w] = s.runs.get(w, 0) + 1
        s.workers[w] = ('run', t)

    def verify(s, now):
        """A worker that the app stopped may send no end to its parent. Its log is not opened: only the time of that file counts."""
        if now - s.checked < 5:
            return
        s.checked = now
        for w, (state, alive) in list(s.workers.items()):
            if state != 'run':
                continue
            if not s.logs.get(w) and re.fullmatch('[\\w-]{1,64}', s.ids.get(w, '')):
                if s.kind == 'claude':
                    s.logs[w] = (s.path.parent if s.child else s.path.with_suffix('') / 'subagents') / f'agent-{s.ids[w]}.jsonl'
                else:
                    s.logs[w] = find(s.ids[w])
            try:
                alive = max(alive, s.logs[w].stat().st_mtime)
            except (OSError, KeyError, AttributeError):
                pass
            # no sign for an hour: unknown, not running
            (s.silent.add if now - alive > QUIET else s.silent.discard)(w)

    # the block names its worker: believe that
    def members(s, k):
        return {x for x in k.crew if x[0] in k.named} if k.named else k.crew

    def stopped_by_app(s, k):
        """Only what the parent's own log says about the end of a worker."""
        x = next((s.fault[w, n] for w, n in sorted(s.members(k)) if (w, n) in s.fault), '')
        return 'a worker was stopped by the app' if x == 'failed' else 'a worker was stopped' if x else ''

    def crew(s, k):
        """'work' = a worker is still on it, 'unknown' = started, but no sign of it for an hour, 'stopped' = all its workers stopped, '' = no worker known"""
        crew = s.members(k)
        if not crew:
            return ''
        run = [w for w, n in crew if s.runs.get(w) == n and s.workers.get(w, ('idle',))[0] == 'run']
        return 'stopped' if not run else 'work' if any((w not in s.silent for w in run)) else 'unknown'

    @memo
    def orphan(s, k, now):
        """Opened, never returned, and its workers stopped more than ten minutes ago."""
        return s.crew(k) == 'stopped' and (not k.closed) and (not s.broken(k)) and (not any((reached(f) & {'RETURNED', 'JOINED'} for _, f, _ in k.frames))) and (now - max([k.last] + [s.ended.get(x, 0) for x in s.members(k)]) > 600)

    @memo
    def cords(s):
        return [x for x in s.tasks if any(('audit-andon' in (f.get('CHILD_SKILL_SELECTED'), f.get('CHILD_SKILL_ROUTE')) for _, f, _ in x.frames))]

    @memo
    def cord(s, k):
        """The audit-andon task that was opened for this broken attempt, or None."""
        out = None
        twins = [x for x in s.latest(k.name).values() if x is not k and x.pname != k.pname]
        for x in s.cords():
            if x is k or x.opened < k.broke:
                continue
            named = any((f.get('ANDON_FOR') == k.name for _, f, _ in x.frames))
            if x.parent is k or (named and (not twins or x.pname == k.pname)):
                out = x
        return out

    @memo
    def heir(s, k):
        """Who has a broken task now: its audit-andon, or the next try. A successor of its parent does not count: that says nothing about this one."""
        x = s.cord(k)
        gone = lambda x: x.closed or x.bad or (s.crew(x) in ('stopped', 'unknown') and (not x.ended) and (s.alive - max([x.last] + [s.ended.get(c, 0) for c in s.members(x)]) > 600))
        y = s.retry(k)
        return y if y and (not gone(y)) else None if not x or x.joined or gone(x) else x

    @memo
    def andon(s, k):
        """Broken, and nobody has it. As soon as somebody does, that task is the active one and this one is finished. A diagnosis that ended without a fix or a next try hands it back."""
        why = k.doubt and 'unclear: ' + k.doubt or s.broken(k)
        if why and (not k.doubt):
            if s.heir(k):
                return ''
            if s.cord(k):
                return f'{why}, diagnosed by {s.cord(k).name}, but no fix or next try is visible'
        return why

    @memo
    def state(s, k, now):
        """Every task is in exactly one state. The tabs and their numbers come from here."""
        # it never leaves by age while the thread lives
        if s.andon(k):
            return 'andon' if now - max(k.last, s.alive) < DAY else 'quiet'
        if k.closed or k.joined or s.broken(k):
            return 'finished'
        return 'active' if not s.orphan(k, now) and (s.crew(k) == 'work' and now - s.alive < QUIET or now - k.last <= QUIET) else 'quiet'

    @memo
    def broken(s, k):
        """Why somebody should look at this task, or ''."""
        if k.closed:
            return ''
        if k.bad:
            return 'ended ' + k.bad
        done = k.joined
        both = next((f['DISPOSITION'] for _, f, _ in reversed(k.frames) if 'JOINED' in reached(f) and f.get('DISPOSITION') in CLOSING), '')
        if done and both:
            return 'both joined and ' + both.lower()
        if k.verdict == 'wrong':
            return k.clash
        if not done and s.stopped_by_app(k) and (s.crew(k) == 'stopped') and (not any(('RETURNED' in reached(f) for _, f, _ in k.frames))):
            return s.stopped_by_app(k)
        if done and any((not c.joined and (not c.closed) and (not s.retry(c)) for c in k.kids)):
            return 'joined before its children'
        return ''

    @memo
    def retry(s, k):
        """The next try: the same name opened again under the same parent."""
        return next((x for x in reversed(s.tasks) if x is not k and (not x.doubt) and (x.pname == k.pname) and (x.name == k.name) and (x.attempt > k.attempt)), None)

    @memo
    def maybe(s, k):
        """A later task under the same parent whose name differs only in its number. That is a hint, never a link."""
        split = lambda x: (x.rstrip('0123456789'), x[len(x.rstrip('0123456789')):])
        a, n = split(k.name)
        num = lambda d: (len(d.lstrip('0')), d.lstrip('0'))
        out = None
        for x in s.tasks if n else ():
            b, m = split(x.name)
            if not x.doubt and x.pname == k.pname and (x.opened > k.broke) and (b == a) and m and (num(m) > num(n)):
                out = x
        return out

    def follow(s, k, now):
        """What happened after it broke: (kind, words). Kinds: retry, seen, alone."""
        x = s.retry(k)
        if x:
            return ('retry', f"tried again as {x.name}, {('joined' if x.joined else s.andon(x) or 'still open')}")
        if s.maybe(k):
            return ('seen', f'{s.maybe(k).name} may be the next try, but nothing links them')
        if k.seen > k.last:
            return ('seen', f'{s.root} wrote about it {ago(k.seen, now)} ago')
        up = k.parent and (s.heir(k.parent) or s.maybe(k.parent))
        if up:
            return ('alone', f'its parent {k.parent.name} was followed by {up.name}, but nobody named this one')
        if k.parent and s.is_open(k.parent, now):
            return ('seen', f'its parent {k.parent.name} is still open')
        return ('alone', f"{(s.root + ' knows, ' if k.bad else '')}no follow-up seen for {ago(k.last, now)}")

    def verdict(s, now):
        """Does the person at the screen have to do something? (words, colour)"""
        kind = s.status(now)[1]
        if kind == 'odd':
            return (f'LOOK: {s.root} may be stuck, or its log cannot be trusted now. Open it in {s.app}.', R)
        if kind == 'off':
            return (f'LOOK: {s.root} has stopped. Open it in {s.app}, it may be done or waiting for you.', R)
        bad = s.view(2, now)
        old = [k.name for k in bad if now - k.last > 1800]
        if old:
            return (f"MAYBE ASK {s.root.upper()} about {', '.join(old[::-1])}: broken or unclear, and no audit-andon or next try is visible.", Y)
        if bad:
            return (f"JUST BROKE: {', '.join((k.name for k in bad[::-1]))}. Nobody has it yet, give it a moment.", Y)
        if now - s.alive > 120 and (not any((v[0] == 'run' and w not in s.silent for w, v in s.workers.items()))):
            return (f'QUIET FOR {ago(s.alive, now)}: a long command, or it waits for your answer. Obeya cannot see that.', Y)
        return (f'NOTHING BROKEN IS WAITING: {s.root} is working.', G)

    @memo
    def view(s, n, now):
        """The tasks of one view: 1 active, 2 needs andon, 3 finished, 0 everything. View 1 also has parents and fresh joins that are not active themselves."""
        if n == 1:
            return [k for k in s.tasks if s.is_open(k, now)]
        return [k for k in s.tasks if s.state(k, now) == ('andon' if n == 2 else 'finished')] if n else s.tasks

    @memo
    def is_open(s, k, now):
        """Shown among the active ones: active itself, just joined, or it has such a child."""
        return s.state(k, now) == 'active' or (k.joined and now - max(k.flip, k.last) < 20) or any((s.is_open(c, now) for c in k.kids))

    def row(s, o):
        y = o.get('payload') or {}
        i = y.get('item') or {}
        t = epoch(o['timestamp'])
        if y.get('type') == 'function_call' and y.get('namespace') == 'collaboration' and (y['name'] in ('followup_task', 'spawn_agent', 'send_message')):
            a = json.loads(y['arguments'])
            w = clean(a.get('target') or a.get('task_name')).split('/')[-1]
            if y['name'] != 'send_message':
                s.start(w, t)
            # workers contacted after a task was opened belong to it
            for k in s.window:
                k.crew.add((w, s.runs.get(w, 0)))
        if i.get('type') == 'SubAgentActivity' and i['kind'] in ('started', 'completed'):
            w = clean(i['agent_path']).split('/')[-1]
            s.ids[w] = clean(i.get('agent_thread_id') or '')
            if i['kind'] == 'started':
                s.start(w, t)
            else:
                s.workers[w] = ('idle', t)
                s.ended[w, s.runs.get(w, 0)] = t
        if i.get('type') != 'AgentMessage':
            return 0
        c = i['content']
        return s.say(c if isinstance(c, str) else ''.join((p.get('text', '') for p in c)), t)

    def say(s, tx, t):
        """Text the agent wrote: read its ini blocks."""
        n = 0
        fresh = []
        L, bare, quoted = blocks(tx)
        s.quoted += quoted
        for k in s.tasks if bare.strip() else ():
            # the parent wrote about it after it broke
            if named(k.name, bare) and s.andon(k):
                k.seen = t
        for m in L:
            f = dict(((clean(k.strip()), clean(v.strip())) for k, v in (x.split('=', 1) for x in m[0] if '=' in x)))
            if 'SKILL_SELECTED' in f:
                s.skill = (f['SKILL_SELECTED'], f.get('PURPOSE', ''))
                s.touched = t
                n += 1
                continue
            name = f.get('CHILD_TASK')
            if not name:
                continue
            say = '\n'.join((clean(x).strip() for x in re.split('\\n\\s*\\n', m[1].strip()))).replace('`', '').replace('**', '')
            k, new = s.which(name, f, t)
            if new:
                fresh.append(k)
            k.frames.append((t, f, say))
            k.named = (k.named or set()) | {f[x].split('/')[-1] for x in ('WORKER', 'WORKER_TASK') if x in f}
            s.link(k)
            s.touched = t
            n += 1
            if new and (not k.doubt):
                if s.root == name:
                    s.root = k.pname or 'The agent'
                for x in s.tasks:
                    # its children were announced first
                    if x.pname == name and x is not k and (k.attempt == 1 or not x.ended):
                        s.link(x)
        if fresh:
            s.window = fresh
        return n

def archived(thread):
    return any((HOME.parent / 'archived_sessions').glob(f'*{thread}*'))

def find(thread):
    """The log of this one thread. Looks at file names only."""
    if not re.fullmatch('[\\w-]{8,64}', thread or ''):
        return None
    return UUID.fullmatch(thread) and next(iter(sorted(HOME.glob(f'*/*/*/*-{thread}.jsonl'), reverse=True)), None) or next(CLAUDE.glob(f'*/{thread}.jsonl'), None) or next(CLAUDE.glob(f'*/*/subagents/agent-{thread}.jsonl'), None)

def title(thread):
    out = ''
    try:
        for l in open(HOME.parent / 'session_index.jsonl', encoding='utf8'):
            if thread not in l:
                continue
            try:
                o = json.loads(l)
                if o['id'] == thread:
                    out = clean(o['thread_name'])
            except (ValueError, KeyError, TypeError):
                continue
    except (OSError, ValueError):
        pass
    return out

RANK = dict(RUNNING=1, RETURNED=2, ACCEPTED=3, JOINED=4)
MARKS = {0x49410001: 'nt', 0x49410002: 'linux', 0x49410003: 'darwin'}

def short(t):
    """The engine's line without the order that the agent copies."""
    return re.sub(r'(: a|\. Start a) fresh helper whose order contains .*', ': a fresh helper is needed', t, flags=re.S)

class Store:
    """The run store of the chosen thread, as its last written copy state.json shows it. Never written, locked for writing, or repaired."""

    def __init__(s, th):
        s.th = th
        s.root = None
        s.looked = 0
        s.stamp = None
        s.run = None
        s.says = None
        s.note = ''
        s.runs = []
        s.far = 0
        s.talk = None
        s.shut = ''
        s.wide_ = False
        s.asked = True

    def main(s, p):
        """The main worktree of the repository around p: the record is kept there, whatever lies in the folders above."""
        for d in (p, *p.parents):
            g = d / '.git'
            if g.is_file():
                gd = (d / g.read_text(encoding='utf-8').strip().removeprefix('gitdir:').strip()).resolve()
                if not (gd / 'commondir').is_file():  # a submodule
                    return []
                c = (gd / (gd / 'commondir').read_text(encoding='utf-8').strip()).resolve()
                return [c.parent] if c.name == '.git' else []
            if g.is_dir():
                return [d]
        return []

    def home(s):
        """The project folder: the engine's own note about this session, otherwise a folder in the thread's log that holds a run."""
        import hashlib
        i = s.th.path.stem[-36:]
        base = pathlib.Path(os.environ.get('IA_DATA') or pathlib.Path.home() / '.implementaudit')
        try:
            r = pathlib.Path(json.loads((base / 'linked' / (hashlib.sha256(i.encode()).hexdigest()[:24] + '.json')).read_text(encoding='utf-8'))['root'])
            if (r / '.IMPLEMENTAUDIT').is_dir():
                return r
        except (OSError, ValueError, KeyError, TypeError):
            pass
        try:
            with open(s.th.path, 'rb') as h:
                part = h.read(65536)
                h.seek(max(0, os.fstat(h.fileno()).st_size - 262144))
                part += h.read()
        except OSError:
            return None
        for m in reversed(list(dict.fromkeys(re.findall(b'"cwd": ?("(?:[^"\\\\]|\\\\.)*")', part)))):
            try:
                p = pathlib.Path(json.loads(m))
                for q in (*s.main(p), p, *p.parents):
                    if (q / '.IMPLEMENTAUDIT' / 'runs').is_dir() or any(os.path.lexists(q / '.IMPLEMENTAUDIT' / n) for n in ('run.db', 'board.db')):
                        return q
            except (OSError, ValueError):
                continue
        return None

    def check(s, now):
        """Looks again once a second. True if the picture changed."""
        if now - s.looked < 1:
            return False
        s.looked = now
        s.root = s.root or s.home()
        if not s.root:
            return False
        new = s.own()
        if now - s.far >= 3:
            s.far = now
            s.around()
        return new

    def own(s):
        """The run of this thread."""
        i = s.th.path.stem[-36:]
        files = []
        odd = []
        try:
            for f in (s.root / '.IMPLEMENTAUDIT' / 'runs').glob('*/state.json'):
                if not s.plain(f):
                    odd.append(f.parent.name)
                    continue
                x = f.stat()
                q = f.with_name('status.json')
                files.append((str(f), x.st_mtime_ns, x.st_size, q.stat().st_mtime_ns if s.plain(q) else 0))
        except OSError:
            pass
        db = s.root / '.IMPLEMENTAUDIT' / 'run.db'
        try:
            x = db.stat()
            stamp = (sorted(files), x.st_mtime_ns, x.st_size, odd)
        except OSError:
            stamp = (sorted(files), 0, 0, odd)
        if stamp == s.stamp:
            return False
        found = []
        bad = []
        for f, _, _, _ in files:
            try:
                d = json.loads(pathlib.Path(f).read_text(encoding='utf-8'))
                if any(x['session'] == i for x in d['sessions']):
                    s.sound(d)
                    found.append(d)
            except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError):
                bad.append(pathlib.Path(f).parent.name)
        s.stamp = stamp
        if found:
            s.run = max(found, key=lambda d: d['events'])
            s.says = s.answer(s.run, s.says)
            s.note = s.behind(db, s.run)
            if not s.says:
                s.note = ' '.join(filter(None, (s.note, 'status.json, the answer of the engine, is missing or cannot be read. Only the stored tasks are shown.')))
        elif s.run:
            s.note = 'state.json cannot be read now, this is the last good picture.'
        elif bad:
            s.note = f"the state.json of {', '.join(sorted(bad))} cannot be read."
        elif odd:
            s.note = f"the state.json of {', '.join(sorted(odd))} is a link or no plain file, it is not opened."
        return True

    def around(s):
        """The other runs of this project and its message board, each as last written. What cannot be read is shown as that and never left out."""
        import sqlite3
        top = s.root / '.IMPLEMENTAUDIT'
        mine = s.run['runs'][0]['id'] if s.run else ''
        try:
            names = sorted(p.name for p in (top / 'runs').iterdir() if os.path.isdir(p))
        except OSError:
            names = []
        db = None
        s.shut = s.closed(top / 'run.db')
        if not s.shut:
            try:
                db = sqlite3.connect((top / 'run.db').resolve().as_uri() + '?mode=ro', uri=True, timeout=0.1)
            except sqlite3.Error:
                s.shut = 'the database cannot be read'
        if db:
            try:
                names = sorted({*names, *(str(x[0]) for x in db.execute('select id from runs'))})
            except sqlite3.Error:
                pass
        s.runs = []
        for n in names:
            if n == mine:
                continue
            f = top / 'runs' / n / 'status.json'
            try:
                if not s.plain(f):
                    raise OSError
                x = json.loads(f.read_text(encoding='utf-8'))
                if x['run'] != n or not isinstance(x['events'], int) or not all(isinstance(x[k], str) for k in ('title', 'status', 'progress', 'at', 'last')) or not all(isinstance(e[k], str) for e in x['entries'] for k in ('bucket', 'thing', 'state')):
                    raise TypeError
                epoch(x['at'])
            except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
                s.runs.append(dict(run=n, broken=True))
                continue
            x['note'] = ''
            if not s.shut:
                try:
                    same, n = s.later(db, x['run'], x['events'], x['last'])
                    x['note'] = f'behind, {n} later events' if same and n else '' if same else 'does not belong to this state of the database'
                except (sqlite3.Error, TypeError) as e:
                    s.shut = 'the database is locked now' if 'locked' in str(e) else 'the database cannot be read'
            s.runs.append(x)
        if db:
            db.close()
        s.talk = None
        if os.path.lexists(top / 'board.db'):
            here = str(pathlib.Path(__file__).resolve().parent)
            if here not in sys.path:
                sys.path.insert(0, here)
            try:
                import board
                s.talk = board.summary(s.root, mine, s.wide_, s.asked)
            except Exception as e:  # whatever is wrong with the board, the run is still shown
                s.talk = str(e) or type(e).__name__

    def later(s, con, run, events, last):
        """(the copy fits the database, how many events of this run came after it)"""
        same = con.execute('select hash from events where seq=?', (events,)).fetchone()
        n = con.execute("select count(*) from events where seq>? and (json_extract(data,'$.run')=? or kind like 'run_%' and json_extract(data,'$.id')=?)", (events, run, run)).fetchone()[0]
        return bool(same and same[0] == last), n

    def others(s, now):
        """Lines about the other runs and the message board, for every view of the run."""
        out = []
        if s.runs:
            shut = sum(x.get('status') == 'CLOSED' for x in s.runs)
            out += ['', f" {B}OTHER RUNS IN THIS PROJECT{X} {D}{len(s.runs)}{X}"]
            for x in sorted(s.runs, key=lambda x: -epoch(x['at']) if not x.get('broken') else -now):
                if x.get('broken'):
                    out.append(f"   {Y}{clean(x['run'])}: its status.json is missing or cannot be read{X}")
                elif x['status'] != 'CLOSED':
                    n = [s.sort(e) for e in x['entries'] if e['bucket'] != 'done']
                    out.append(f"   {W}{clean(x['run'])}{X} {clean(x['status'])}  {clean(x['progress'])}" + (f', {O}{n.count(0)} waits on you{X}' if n.count(0) else '') + (f', {R}{n.count(1)} needs a look{X}' if n.count(1) else '') + f"{D}, {ago(epoch(x['at']), now)} ago: {clean(x['title'])}{X}" + (f"  {Y}{x['note']}{X}" if x['note'] else ''))
            if shut:
                out.append(f'   {D}{shut} closed{X}')
            if s.shut:
                out.append(f'   {Y}{s.shut}, these are the last written copies{X}')
        if isinstance(s.talk, str):
            out += ['', f' {B}MESSAGE BOARD{X}  {Y}{clean(s.talk)}{X}']
        elif s.talk:
            t = s.talk
            out += ['', f" {B}MESSAGE BOARD{X}  {O if t['all'] else D}{t['all']} unanswered{X}{D}{', ' + str(t['here']) + ' of them about this run' if s.run else ''}, {t['total']} messages in all. Key 5 opens it.{X}"]
        return out

    def messages(s, now):
        """The message board, read only."""
        t = s.talk
        if not t:
            return [f' {D}This project has no message board. The first message makes one.{X}']
        if isinstance(t, str):
            return [f' {Y}{clean(t)}{X}']
        every = s.wide_ or not s.run
        out = [f" {W}{'All messages of the project' if every else 'Messages about this run'}{D}, {'only unanswered questions and requests' if s.asked else 'the newest first'}{X}", f' {D}Information, no instruction and no permission. Names are not proved. Nothing here holds or allows anything.{X}', '']
        for m in t['rows']:
            try:
                when = ago(epoch(m['at']), now) + ' ago'
            except ValueError:
                when = 'its time is damaged'
            out.append(f"  {O + 'UNANSWERED ' + X if m['asks'] else ''}{W}#{m['id']}{X} {clean(m['kind'])} {D}{clean(m['who'])}{' to ' + clean(m['towards']) if m['towards'] else ''}{', re #' + str(m['re']) if m['re'] else ''}, {when}  {clean(m['about'])}{X}")
            out.append(f"    {clean(m['subject'])}")
        if not t['rows']:
            out.append(f' {D}Nothing here.{X}')
        elif t['found'] > len(t['rows']):
            out.append(f" {D}... and {t['found'] - len(t['rows'])} older ones, see board.py list{X}")
        return out

    def answer(s, d, old):
        """What the engine's `status` said after the same event, or the last one it said about this run. Obeya has no second opinion on what is ready or wrong."""
        f = s.root / '.IMPLEMENTAUDIT' / 'runs' / d['runs'][0]['id'] / 'status.json'
        for n in range(4):
            try:
                if not s.plain(f):
                    return None
                x = json.loads(f.read_text(encoding='utf-8'))
                if not all(isinstance(e[k], str) for e in x['entries'] for k in ('bucket', 'thing', 'id', 'state', 'text')) or not all(isinstance(v, str) for v in (*x['tasks'].values(), x['progress'], x['room'], x['next'], x['last'], x['at'])):
                    raise TypeError
                if x['last'] == d['last']:
                    return x
                old = x if x['run'] == d['runs'][0]['id'] else old
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                pass
            # the two files are written one after the other
            time.sleep(0.02)
        return old if old and old.get('run') == d['runs'][0]['id'] else None

    def plain(s, p):
        """A real file inside the project, no link on the way. Anything else could show foreign data or never answer."""
        try:
            for q in (p, *p.parents):
                x = os.lstat(q)
                if q == s.root:
                    return stat.S_ISREG(os.lstat(p).st_mode)
                if stat.S_ISLNK(x.st_mode) or getattr(x, 'st_reparse_tag', 0):
                    return False
        except OSError:
            pass
        return False

    def sound(s, d):
        """Raises if something that is shown is missing or has another type."""
        epoch(d['at'])
        want = dict(runs='id title status', sessions='session', tasks='id title status', attempts='task no status worker', andon='id task class detail status', waits='id kind task detail status', helpers='id purpose task andon', compactions='mark status')
        for k, names in want.items():
            for x in d[k]:
                if not all(isinstance(x[n], int if n == 'no' else str) for n in names.split()):
                    raise TypeError(k)
        for x in d['tasks']:
            x['parent'], x['required']
        for x in d['waits']:
            x['probe']
        if not d['runs'] or not isinstance(d['events'], int) or not isinstance(d['last'], str):
            raise TypeError('runs')

    def closed(s, db):
        """Why the database is not opened, or ''."""
        if os.path.lexists(db) and not s.plain(db):
            return 'the database is a link or no plain file, it is not opened'
        try:
            with open(db, 'rb') as h:
                head = h.read(72)
        except OSError:
            return 'the database is not there'
        kind = MARKS.get(int.from_bytes(head[68:72], 'big'))
        if head[:15] != b'SQLite format 3' or not kind:
            return 'the database is damaged'
        if kind != ('nt' if os.name == 'nt' else sys.platform):
            return 'the database belongs to the other operating system'
        return ''

    def behind(s, db, d):
        """Compares the last event with the database. In words, or ''."""
        import sqlite3
        if why := s.closed(db):
            return why + ', this is its last written copy.'
        try:
            con = sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True, timeout=0.2)
            try:
                same, later = s.later(con, d['runs'][0]['id'], d['events'], d['last'])
            finally:
                con.close()
        except (sqlite3.Error, TypeError) as e:
            return ('the database is locked now' if 'locked' in str(e) else 'the database cannot be read') + ', this is its last written copy.'
        if not same:
            return 'this copy does not belong to this state of the database.'
        # another run in the same project also adds events
        return f"this copy is behind: {later} later events of this run are only in the database." if later else ''

    def tries(s, t):
        return sorted((a for a in s.run['attempts'] if a['task'] == t), key=lambda a: a['no'])

    def word(s, t):
        """Where a task stands, in the engine's word."""
        return (s.says or {}).get('tasks', {}).get(t['id'], t['status'])

    def odd(s):
        """Where a block and the store say different things. Both sides, no judgement."""
        out = []
        end = epoch(s.run['at'])
        ids = {t['id'].upper(): t['id'] for t in s.run['tasks']}
        cards = {}
        for k in s.th.tasks:
            if k.name.upper() in ids and k.frames:
                cards[ids[k.name.upper()]] = k
        for t, k in cards.items():
            here = s.word(next(x for x in s.run['tasks'] if x['id'] == t))
            here = here if s.tries(t) or here != 'OPEN' else 'no attempt'
            got = k.now
            says = 'JOINED' if got.get('JOINED') == 'YES' else 'ACCEPTED' if got.get('ACCEPTED') == 'YES' else (broke(got) or '').upper() or ('RETURNED' if got.get('STATUS') == 'RETURNED' else 'RUNNING')
            if here in ('OUTDATED', 'REPLACED') and says != 'JOINED':
                continue
            if here == 'no attempt' and says == 'RUNNING' and not {'ATTEMPT', 'WORKER_TASK'} & set(got) and got.get('STATUS') == 'OPEN':  # admitted, not begun: both say the same
                continue
            if says == here or RANK.get(says, 0) and RANK.get(says, 0) < RANK.get(here, 0):
                continue
            if says in ('REJECTED', 'BLOCKED', 'REFUSED', 'FAILED') and here in ('REJECTED', 'LOST'):
                continue
            if says == 'RUNNING' and here in ('REJECTED', 'LOST'):
                continue
            late = k.last > end
            out.append((late, f"{t}: block says {'OPEN' if says == 'RUNNING' else says}, " + ('not in the store yet' if late else f'store says {here}')))
        return out

    def sort(s, e):
        """The place of one entry of the engine on the screen."""
        b = e['bucket']
        wrong = e['thing'] in ('andon', 'compactions') or e['state'] in ('STUCK', 'UNKNOWN', 'UNRECORDED')
        return 0 if e['state'] in ('QUESTION', 'DECISION') else 1 if wrong and b != 'running' else dict(running=2, ready=3, waiting=4, blocked=5, open=6, optional=7).get(b, 1)

    def board(s):
        """[(heading, colour, lines)], what matters most first. The sorting is the engine's; here it only gets its order."""
        if not s.says:
            return []
        E = s.says['entries']
        gone = {s.th.ids.get(w, w) for (w, _), t in s.th.ended.items() if t > epoch(s.says['at'])}
        busy = {a['task']: a['worker'] for a in s.run['attempts'] if a['status'] == 'RUNNING'}
        out = [('WAITS ON YOU', O, []), ('NEEDS A LOOK', R, []), ('RUNNING', W, []), ('CAN GO ON NOW', Y, []), ('WAITS FOR SOMETHING OUTSIDE', D, []), ('BLOCKED BY OTHER WORK', D, []), ('TO SETTLE BEFORE THE END', D, []), ('OPTIONAL', D, [])]
        for e in E:
            b = e['bucket']
            if b == 'done':
                continue
            n = s.sort(e)
            text = e['text'] if e['state'] != 'UNRECORDED' else f"helper {e['id']} is not recorded"
            text = short(text)
            out[n][2].append(text + (', and has ended since' if b == 'running' and busy.get(e['id']) in gone else ''))
        if s.says['next']:
            out[3 if s.says['next'] == 'close' else 1][2].append('all required work is joined: ' + short(s.says['next']))
        return [x for x in out if x[2]]

    def line(s, now):
        """One line for the main picture."""
        if not s.run:
            return f' {Y}RUN STORE: {clean(s.note)}{X}' if s.note else ''
        r = s.run
        st = r['runs'][0]['status']
        n = {}
        for t in r['tasks']:
            if t['status'] != 'REPLACED':
                w = s.word(t)
                n[w] = n.get(w, 0) + 1
        if s.says:
            n = {k.lower(): len(x) for k, _, x in s.board()[:4]}
        c = dict(OPEN=G, PAUSED=Y).get(st, D)
        odd = sum(not late for late, _ in s.odd())
        other = r['runs'][0].get('session', '')
        gone = f"  {Y}taken over by session {clean(str(other))[:8]}{D}" if other and other != s.th.path.stem[-36:] else ''
        return f" {D}RUN {W}{clean(r['runs'][0]['id'])} {c}{clean(st)}{D} (key 4)" + gone + '  ' + (clean(s.says['progress'].replace(' required tasks', '')) + ', ' if s.says else '') + ', '.join(f'{v} {clean(k)}' for k, v in n.items()) + (f'  {R}{odd} differ from the blocks{D}' if odd else '') + f"  event {r['events']}, {ago(epoch(r['at']), now)} ago{X}"

    def lines(s, now):
        """The whole store view."""
        if not s.root and not s.run:
            return [f' {Y}Run store not found.{D} This thread has no run, or its folder is not on this computer.']
        if not s.run:
            return [f" {Y}{clean(s.note) or 'Run store not found: no run in that folder names this thread.'}"] + s.others(now)
        r = s.run
        head = r['runs'][0]
        st = head['status']
        out = [f" {B}{dict(OPEN=G, PAUSED=Y).get(st, D)}{clean(st)}{X} {W}{clean(head['id'])}: {clean(head['title'])}", f" {D}Last event {r['events']}, {ago(epoch(r['at']), now)} ago. The store's own words; a status here is no proof that the work is good."]
        if s.note:
            out.append(f' {Y}{clean(s.note)}')
        out += [f' {R}≠ {clean(x)}' if not late else f' {Y}? {clean(x)}' for late, x in s.odd()]
        if s.says:
            out.append(f" {W}{clean(s.says['progress'])}{D}, {clean(s.says['room'])}{X}")
        for name, c, x in s.board():
            out += ['', f' {c}{B}{name}{X} {D}{len(x)}{X}'] + [f'   {c if c != D else ""}{clean(y)}{X}' for y in x]
        out += s.others(now) + ['', f' {B}ALL TASKS{X}']
        ids = {t['id'] for t in r['tasks']}
        color = dict(RUNNING=W, RETURNED=O, REJECTED=R, LOST=R, ACCEPTED=Y, JOINED=G, OUTDATED=Y)

        def walk(up, pre, seen):
            kids = [t for t in r['tasks'] if (t['parent'] == up if up else t['parent'] not in ids)]
            for n, t in enumerate(kids):
                if t['id'] in seen:
                    continue
                end = n == len(kids) - 1
                a = s.tries(t['id'])
                w = s.word(t)
                word = 'NOT STARTED' if w == 'OPEN' else w
                more = ''.join((f" try {a[-1]['no']}" if a and a[-1]['no'] > 1 else '', f" by {a[-1]['worker']}" if a else '', '' if t['required'] else ', optional'))
                out.append(f" {D}{pre + ('└─' if end else '├─') if up else ''}{color.get(w, D)}{clean(word):<11}{X} {W}{clean(t['id'])}{D}{clean(more)}  {clean(t['title'])}")
                for h in r['helpers']:
                    if h['task'] == t['id'] and h['purpose'].startswith('AUDIT'):
                        out.append(f" {D}{pre if up else ''}     {clean(h['purpose']).lower().replace('_', '-')} helper {clean(h['id'])}")
                walk(t['id'], pre + ('  ' if end else '│ ') if up else '', seen | {t['id']})
        walk(None, '', frozenset())
        loose = [h for h in r['helpers'] if h['purpose'].startswith('AUDIT') and h['task'] not in ids]
        out += [f" {D}{clean(h['purpose']).lower().replace('_', '-')} helper {clean(h['id'])}{(' for Andon ' + clean(h['andon'])) if h['andon'] else ''}" for h in loose]
        return out


def store_screen(th, w, h, now, off=0, talk=False):
    """The store view as a full picture. Returns (lines, how far down)."""
    w = min(w, 110)
    if w < 40 or h < 10:
        return (tight(w, h), 0)
    body = []
    for x in th.store.messages(now) if talk else th.store.lines(now):
        text = ANSI.sub('', x)
        if wide(text) <= w or '─' in text[:12]:
            body.append(x)
        else:
            hue = re.match('\\s*((?:\x1b\\[[0-9;]*m)*)', x)[1]
            lead = ' ' * (len(text) - len(text.lstrip()))
            body += [lead + ('  ' if n else '') + hue + y + X for n, y in enumerate(fold_(text.strip(), w - 6))]
    room = h - 4
    off = max(0, min(off, len(body) - room))
    foot = f" {D}{min(len(body), off + room)} of {len(body)} lines.  ↑↓ move  {'a this run or all  u unanswered or all  4 the run' if talk else '1 2 3 or b: tasks as announced  5 messages'}  q quit"
    name = 'MESSAGE BOARD' if talk else 'THE RUN'
    L = [cut(f' {B}{W}{name}{X}{D}  read only', w), ''] + [cut(x, w) for x in body[off:off + room]]
    return ([pad(x, w) for x in L] + [''] * (h - 1 - len(L)) + [cut(foot, w)], off)

class Recent:
    """Threads the user opened. One that was silent for 24 hours leaves the list."""
    DAY = 86400

    def __init__(s, path):
        s.path = path
        s.th = {}
        s.files = {}
        s.gone = set()

    def ids(s):
        if not s.path:
            return []
        try:
            return [i for i in json.loads(s.path.read_text('utf8')) if isinstance(i, str) and UUID.fullmatch(i)]
        except (OSError, ValueError, TypeError):
            return []

    def save(s, change):
        """Read again just before writing, because other windows use the same list."""
        if not s.path:
            return
        with LOCK:
            n = s.path.with_suffix(f'.{os.getpid()}.tmp')
            try:
                s.path.parent.mkdir(parents=True, exist_ok=True)
                for _ in range(5):
                    try:
                        n.write_text(json.dumps(change(s.ids())[:9]), 'utf8')
                        os.replace(n, s.path)
                        return
                    except OSError:
                        time.sleep(0.05)
            except OSError:
                return
            finally:
                try:
                    n.unlink(missing_ok=True)
                except OSError:
                    pass

    def add(s, i, th):
        if time.time() - th.alive < s.DAY:
            s.th[i] = th
            s.gone.discard(i)
            s.save(lambda L: [i] + [x for x in L if x != i])

    def check(s):
        """Runs in the background. A thread that was not opened in this window is not read: only its file time counts."""
        for i in s.ids():
            try:
                th = s.th.get(i)
                if th:
                    if not th.busy:
                        th.read()
                    alive = th.alive
                else:
                    p = find(i)
                    if not p:
                        s.gone.add(i)
                        continue
                    alive = p.stat().st_mtime
                    s.files[i] = (alive, title(i) or ('Claude Code' if CLAUDE in p.parents else 'Codex') + ' thread ' + i[:8])
                if time.time() - alive >= s.DAY:
                    s.gone.add(i)
            except OSError:
                continue
        if s.gone & set(s.ids()):
            s.save(lambda L: [x for x in L if x not in s.gone])

    def rows(s, now):
        """[(id, name, words, detail, heat)]"""

        def row(i):
            if i in s.th:
                return (i, s.th[i].title, *s.th[i].heat(now))
            if i not in s.files:
                return (i, '', 'checking', '', 'cold')
            a, n = s.files[i]
            w, h = ('still hot', 'hot') if now - a < 600 else ('still warm', 'warm') if now - a < 3600 else ('cold, continue?', 'cold')
            return (i, n, w, f'last written {ago(a, now)} ago', h)
        return [row(i) for i in s.ids() if i not in s.gone]

def wide(s):
    """Columns on the screen. Chinese and emoji take two, accents none."""
    s = ANSI.sub('', s)
    return len(s) if s.isascii() else sum((0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in s))

def fold_(s, w, **k):
    """Break text into lines of w columns."""
    if wide(s) == len(s):
        return textwrap.wrap(s, w, **k)
    out = ['']
    for c in s:
        if wide(out[-1] + c) > w:
            out.append('')
        out[-1] += c
    return [x.strip() for x in out if x.strip()]

def cut(s, w):
    out = ''
    n = 0
    for p in re.split('(\\x1b\\[[0-9;?]*[A-Za-z])', s):
        if ANSI.fullmatch(p):
            out += p
        elif p.isascii():
            out += p[:max(0, w - n)]
            n += len(p)
        else:
            for c in p:
                n += wide(c)
                if n > w:
                    break
                out += c
    return out + X

def pad(s, w):
    s = cut(s, w)
    return s + ' ' * (w - wide(s))

def tight(w, h):
    return [cut(x, w) for x in (['Obeya needs a', 'bigger window.'] + [''] * h)[:h]]

def bar(tr):
    m = dict(done=G + '●', odd=R + '≠', skipped=Y + '?', wait=D + '○')
    return (D + ' ── ').join((f"{m[v]} {(W if v == 'done' else Y if v == 'skipped' else R if v == 'odd' else D)}{k.lower()}" for k, v in tr)) + X

def value(v):
    return (G if v == 'YES' else O if v in ('NO', 'UNVERIFIED', 'PARTIAL') else R if v in ('BLOCKED', 'REFUSED', 'FAILED') else W) + v

def kids(k):
    """What became of a parent's children, in words. Each is counted once, as what its own blocks say."""
    if not k.kids:
        return ''
    many = lambda n: f"{n} {('child' if n == 1 else 'children')}"
    n = dict.fromkeys(('joined', 'gap', 'wrong', 'retried', 'closed', 'bad', 'open'), 0)
    bad = {}
    for c in k.kids:
        v = c.verdict
        x = v if c.joined else 'closed' if c.closed else 'retried' if any((y.name == c.name and y.attempt > c.attempt for y in k.kids)) else 'bad' if v or c.bad else 'open'
        n[x] += 1
        if x == 'bad':
            w = c.bad or 'with a contradiction'
            bad[w] = bad.get(w, 0) + 1
    m = len(k.kids)
    if n['joined'] == m:
        return f"{G}{('its child' if m == 1 else f'all {m} children')} joined{X}"
    out = []
    if n['wrong']:
        out.append(f"{R}{many(n['wrong'])} joined with a contradiction{X}")
    left = n['open'] + n['bad']
    if k.joined and left:
        out.append(f'{R}already joined, but {many(left)} did not{X}')
    else:
        if n['bad']:
            out.append(f"{R}{many(n['bad'])} ended {([*bad][0] if len(bad) == 1 else 'without a usable result: ' + ', '.join((f'{v} {w}' for w, v in bad.items())))}{X}")
        if n['open']:
            out.append(f"{Y}waiting for {many(n['open'])}{('' if n['open'] == m else f' of {m}')}{X}")
    if n['gap']:
        out.append(f"{Y}{many(n['gap'])} joined with a step missing{X}")
    if n['joined']:
        out.append(f"{G}{many(n['joined'])} joined{X}")
    if n['retried']:
        out.append(f"{D}{n['retried']} earlier {('try' if n['retried'] == 1 else 'tries')} without a join{X}")
    if n['closed']:
        out.append(f"{D}{n['closed']} replaced{X}")
    return ', '.join(out)

def path(th, k):
    """From the root down to this task."""
    out = []
    while k:
        out.insert(0, k.name)
        top = k.pname
        k = k.parent
    return [top or th.root] + out

def about(th, k, now):
    """What the camera says about this task, next to what the lead agent announced."""
    end = k.at == len(k.frames) - 1
    notes = ''.join((f'{R}{x}{X}  ' for _, x in k.notes(k.at)))
    if k.doubt:
        return f'{R}unclear: {k.doubt}{X}'
    if k.closed and end:
        return notes + f'{Y}{k.closed}{X}'
    why = th.broken(k) if end else ''
    if why:
        x, y = (th.cord(k), th.retry(k))
        if x and (not th.heir(k)):
            return notes + f'{R}{why}{X}, {Y}diagnosed by {x.name}, but no fix or next try is visible{X}'
        if x:
            return notes + f"{Y}{why}, handed to audit-andon {x.name}{X}  {G}{('andon joined' if x.joined else 'andon closed' if x.closed else 'andon ' + x.bad if x.bad else 'andon open')}{(', next try ' + y.name if y else '')}{X}"
        if y:
            return notes + f'{Y}{why}{X}  {G}{th.follow(k, now)[1]}{X}'
        a, b = th.follow(k, now)
        return notes + f'{R}{why}, audit-andon not fired{X}' + f'  {dict(seen=D, alone=Y)[a]}{b}{X}'
    if len(th.latest(k.pname or '')) > 1 and (not k.parent):
        notes += f'{Y}two tasks are named {k.pname}, so its parent is unclear{X}  '
    if 'JOINED' in reached(k.frames[k.at][1]) or any(('RETURNED' in reached(f) for _, f, _ in k.frames)):
        return notes
    if th.orphan(k, now):
        return notes + Y + 'its worker stopped, never closed' + X
    c = th.crew(k)
    return notes + (G + 'worker running' + X if c == 'work' else Y + 'worker state unknown, no sign of it for an hour' + X if c == 'unknown' else Y + 'worker stopped, waiting for ' + th.root + X if c else Y + 'announced ' + ago(k.opened, now) + ' ago, no worker seen' + X if now - k.last > 600 and (not k.kids) and (not k.closed) else '')

def glow(k, f, now):
    """A card lights up when it moves a step: warm for a step, green for a join, and fades out."""
    s = 1 - (now - k.flip) / 1.6
    if not 0 < s <= 1:
        return ''
    a, b = ((74, 222, 128) if 'JOINED' in reached(f) else (251, 191, 36), (110, 110, 110))
    return rgb(*(int(y + (x - y) * s) for x, y in zip(a, b)))

def big(th, k, w, now, sel, inn, most=2):
    t, f, say = k.frames[k.at]
    i = w - 4
    E = glow(k, f, now) or (W if sel else D)
    h = f" {('▶ ' if sel else '')}{k.name}{inn} "
    e = f" {('looking back, ' if k.hold else '')}{k.label()}, {ago(t, now)} ago "
    h = ANSI.sub('', cut(h, max(4, w - 6 - len(e))))
    a = [E + '╭─' + B + W + h + X + E + '─' * max(0, w - 4 - wide(h) - len(e)) + (Y if k.hold else E) + e + E + '─╮' + X]
    body = [bar(k.track(k.at))]
    if k.why:
        body.append(D + k.why)
    x = '  '.join(filter(None, (about(th, k, now), kids(k))))
    if x:
        body.append(x)
    body.append('')
    body += [Y + a_ + D + '=' + value(b) for a_, b in f.items() if a_ not in ('CHILD_TASK', 'PURPOSE')]
    if say:
        L = fold_(say.split('\n')[0], i)
        k.hidden = max(0, len(L) - most)
        L = L[:most]
        if k.hidden or '\n' in say:
            z = ' … shift+↓ for more'
            L[-1] = L[-1] if len(L[-1]) + len(z) <= i else L[-1][:i - len(z)].rsplit(' ', 1)[0]
            L[-1] += D + z
        body.append('')
        body += [W + x for x in L]
    return a + [E + '│ ' + pad(b, i) + E + ' │' + X for b in body] + [E + '╰' + '─' * (w - 2) + '╯' + X]

def small(th, k, w, now, sel, inn):
    x = '  '.join(filter(None, (about(th, k, now), kids(k))))
    a, b, n = k.count()
    t = ago(k.frames[k.at][0], now)
    s = f"{(W + '▶' if sel else ' ')}{B}{W}{k.name}{X}{D}{inn}  {bar(k.track(k.at))}  {(Y + 'looking back, ' if k.hold else D)}"
    e = f'{k.label()}, {t} ago'
    if wide(s + e) > w:
        e = f'{a}/{n}, {t}'
    return [cut(s + e, w), cut(f"   {(x + '  ' if x else '')}{D}{k.why or k.frames[k.at][2]}", w)]

def reader(th, k, w, h, now, off):
    """One task on the whole screen, with all of its text. Returns the lines and how far it is scrolled."""
    w = min(w, 110)
    if w < 40 or h < 10:
        return (tight(w, h), 0)
    i = w - 4
    t, f, say = k.frames[k.at]
    fold = lambda c, s: [c + x for x in fold_(s, i) or ['']]
    L = fold(D, ' › '.join(path(th, k))) + ['', B + W + k.name, bar(k.track(k.at)), f"{(Y + 'looking back, ' if k.hold else D)}{k.label()}, {ago(t, now)} ago"]
    if k.why:
        L += [''] + fold(W, k.why)
    x = about(th, k, now)
    if x:
        L.append(x)
    if k.parent or k.kids:
        step = lambda c: c.track(len(c.frames) - 1)
        at = lambda c: next((n.lower() for n, v in reversed(step(c)) if v == 'done'), '?')
        L.append('')
        if k.parent:
            L.append(f'{D}inside  {W}{k.parent.name}{D}, {at(k.parent)}')
        if k.kids:
            L.append(kids(k))
            L += [f"  {V}{('└─' if c is k.kids[-1] else '├─')} {W}{c.name}{D}, {at(c)}" for c in k.kids]
    L += [''] + [z for a, b in f.items() for z in fold('', f'{a}={b}')]
    for q in say.split('\n') if say else ():
        L += [''] + fold(W, q)
    # colour the block lines
    for n, l in enumerate(L):
        m = re.fullmatch('([A-Z_]+)=(.*)', l)
        if m:
            L[n] = Y + m[1] + D + '=' + value(m[2])
    room = max(1, h - 2)
    off = max(0, min(off, len(L) - room))
    more = len(L) - room - off
    return ([pad('  ' + x, w) for x in L[off:off + room]] + [''] * (room - len(L[off:off + room])) + ['', cut(f" {D}{(f'↓ {more} more lines' if more > 0 else 'end of text')}   shift+↑↓ or wheel scroll  ←→ step  esc close", w)], off)
V = rgb(167, 139, 250)
QUIET = 3600
DAY = 86400
VIEWS = {1: 'ACTIVE', 2: 'NEEDS ANDON', 3: 'FINISHED', 0: 'EVERYTHING'}

def screen(th, *a, **k):
    if th.seen_ is not None:
        return screen_(th, *a, **k)
    th.seen_ = {}
    try:
        return screen_(th, *a, **k)
    finally:
        th.seen_ = None

def screen_(th, w, h, now, scroll=0, tiny=False, every=True, note='', sel=None, view=None):
    view = (0 if every else 1) if view is None else view
    every = view == 0
    w = min(w, 110)
    if w < 40 or h < 10:
        return (tight(w, h), [])
    run = sorted((k for k, v in th.workers.items() if v[0] == 'run' and k not in th.silent))
    lost = sum((v[0] == 'run' and k in th.silent for k, v in th.workers.items()))
    T = th.tasks
    V_ = {n: th.view(n, now) for n in VIEWS}
    opened = V_[1]
    alarm = V_[2]
    own = sum((th.state(k, now) == 'active' for k in T))
    orph = sum((th.orphan(k, now) for k in T))
    still = sum((th.state(k, now) == 'quiet' for k in T))
    say, kind = th.status(now)
    beat = rgb(*(int(c * (0.65 + 0.35 * math.sin(now * 3))) for c in (74, 222, 128))) if kind == 'on' else dict(off=R, odd=Y)[kind]
    top = [cut(f' {beat}● {dict(on=G, off=R, odd=Y)[kind]}{B}{say}', w), cut(' {1}{0}'.format(*th.verdict(now)), w), cut(f' {B}{W}{th.title or th.root}', w)]
    if th.skill and h > 15:
        top += [' ' + D + x for x in fold_(': '.join(th.skill), w - 2)[:2 if h > 30 else 1]]
    tab = lambda n: f'\x1b[7m{(R if n == 2 and alarm else G if n == 3 else W)} {n} {VIEWS[n]} {(own if n == 1 else len(V_[n]))} {X}' if n == view else f'{(R if n == 2 and alarm else D)} {n} {VIEWS[n]} {(own if n == 1 else len(V_[n]))} {X}'
    top += [cut(' ' + ' '.join((tab(n) for n in (1, 2, 3))) + '' + (f'  {W}EVERYTHING {len(T)}' if every else f'  {D}{still} quiet, a shows them' if still else ''), w), cut(f" {D}{len(run)} worker{'s' * (len(run) != 1)} running: {G}{', '.join(run) or '-'}{(f'{D}, {lost} unknown' if lost else '')}" if kind == 'on' or not run else f" {D}{len(run)} workers were never marked as finished: {', '.join(run)}", w)]
    # small window: the tabs stay, the details go
    if h < 14:
        top.pop()
    if alarm and view != 2 and (h > 11):
        top.append(cut(f" {R}ANDON{D} {W}{', '.join((k.name for k in sorted(alarm, key=lambda k: -k.last)))}{D}, press 2 for what happens next", w))
    if every and h > 11:
        top.append(cut(f" {D}{sum((th.state(k, now) == 'quiet' for k in T))} went quiet without an end, {orph} of them never closed after their worker stopped, thread {th.path.stem[-36:][:8]}, last block {(ago(th.touched, now) if th.touched else '-')} ago", w))
    store = getattr(th, 'store', None)
    if store and h > 11 and (x := store.line(now)):
        top.append(cut(x, w))
    odd = ' '.join(filter(None, (th.notice, f'{th.damaged} damaged lines in the log were skipped.' if th.damaged else '', f'{th.quoted} quoted ini blocks were not counted.' if th.quoted else '')))
    if odd:
        top.append(cut(f' {Y}{odd}', w))
    top.append('')
    news = lambda k: max([k.last] + [news(c) for c in k.kids])
    room = h - len(top) - 2
    rec = sorted(V_[view], key=lambda k: (news(k), k.parent is None), reverse=True)
    total = len(rec)
    rec = rec[min(scroll, max(0, len(rec) - 1)):]
    pick = []
    # a card opened by hand gets its room first
    if sel in rec and sel.full:
        rec.remove(sel)
        rec.insert(0, sel)

    def depth(k):
        n = 0
        while k.parent:
            k = k.parent
            n += 1
        return n
    # newest get a full card, the rest two lines, while there is room
    for k in rec:
        a = (th, k, w - min(depth(k), 4) * 3, now, k is sel, (f', try {k.attempt}' if k.attempt > 1 else '') + (' (not active, kept for its children)' if view == 1 and th.state(k, now) != 'active' and (not (k.joined and now - max(k.flip, k.last) < 20)) else ''))
        c = big(*a) if (k.full if k.full is not None else not tiny and view < 2 and (len(pick) < 6)) else small(*a)
        if len(c) > room:
            c = small(*a)
        if len(c) > room:
            break
        k.isbig = len(c) > 2
        pick.append((k, c, a))
        room -= len(c)
    shown = {}
    # free lines go to texts that were cut, the picked card first
    for k, c, a in sorted(pick, key=lambda x: x[0] is not sel):
        n = k.hidden if k.isbig else 0
        if n and room > 0:
            c = big(*a, most=2 + min(n, room))
            room -= min(n, room)
        shown[k] = c
    for k in shown:
        if k.parent and k.parent not in shown:
            shown[k] = [cut(x, w) for x in (big if k.isbig else small)(th, k, w - min(depth(k), 4) * 3, now, k is sel, (f', try {k.attempt}' if k.attempt > 1 else '') + f' (inside {k.parent.name})')][:len(shown[k])]
    # a fixed order, also for tasks opened in the same second
    order = []
    body = []
    place = {k: n for n, k in enumerate(T)}

    def walk(k, first='', rest='', deep=0):
        order.append(k)
        sub = sorted((c for c in k.kids if c in shown), key=place.get)
        c = shown[k]
        # the line to the children starts under the parent's name
        if sub and len(c) == 2:
            c = [c[0], f' {V}│{X}' + c[1][2:]]
        body.extend(((V + (rest if n else first) + X if first else '') + l for n, l in enumerate(c)))
        for q in sub:
            end = q is sub[-1]
            g = rest if deep < 4 else rest[:-3]
            walk(q, g + (' └─' if end else ' ├─'), g + ('   ' if end else ' │ '), deep + 1)
    for k in sorted((k for k in shown if k.parent not in shown), key=lambda k: (dict(alone=0, seen=1, retry=2)[th.follow(k, now)[0]], -k.last, place[k]) if view == 2 else (0, place[k])):
        walk(k)
    where = cut(f" {D}{' › '.join(path(th, sel)[:-1])} › {W}{sel.name}", w) if sel in shown else ''
    if not total:
        body = [f" {(G if view == 2 else D)}{dict(enumerate(['No tasks yet.', 'No active tasks.', 'Nothing needs andon.', 'Nothing finished yet.']))[view]}{(f' {still} went quiet without an end, press a to see them.' if still and view == 1 else '')}"]
    foot = cut(f' {Y}{note}' if note else f" {D}{len(pick)} of {total} shown.  ↑↓ task  ←→ step  {'1 2 3'} view  shift+↓ read  enter size  c sizes  a all  b back  q quit", w)
    return ([pad(x, w) for x in top + body] + [''] * (h - 2 - len(top) - len(body)) + [where, foot], order)

class Keys:
    """Key presses straight from the Windows console: names for arrows, text for the rest."""
    NAMES = {38: 'up', 40: 'down', 37: 'left', 39: 'right', 33: 'pgup', 34: 'pgdn', 36: 'home', 35: 'end'}
    VT = {'1;2A': 'less', '1;2B': 'more', 'A': 'up', 'B': 'down', 'D': 'left', 'C': 'right', 'H': 'home', 'F': 'end', '5~': 'pgup', '6~': 'pgdn'}

    def __init__(s):
        import ctypes as C, ctypes.wintypes as T

        class Key(C.Structure):
            _fields_ = [('down', T.BOOL), ('count', T.WORD), ('vk', T.WORD), ('scan', T.WORD), ('char', C.c_wchar), ('state', T.DWORD)]

        class Rec(C.Structure):
            _fields_ = [('type', T.WORD), ('key', Key)]
        s.C, s.T, s.Rec = (C, T, Rec)
        s.k = C.WinDLL('kernel32')
        s.k.GetStdHandle.restype = T.HANDLE
        s.h = T.HANDLE(s.k.GetStdHandle(-10))

    def close(s):
        pass

    def read(s):
        out = []
        n = s.T.DWORD()
        while s.k.GetNumberOfConsoleInputEvents(s.h, s.C.byref(n)) and n.value:
            b = (s.Rec * 256)()
            if not s.k.ReadConsoleInputW(s.h, b, 256, s.C.byref(n)):
                break
            for e in b[:n.value]:
                if e.type != 1 or not e.key.down:
                    continue
                if e.key.vk in s.NAMES and e.key.char == '\x00':
                    out += [{'up': 'less', 'down': 'more'}.get(s.NAMES[e.key.vk], s.NAMES[e.key.vk]) if e.key.state & 16 else s.NAMES[e.key.vk]] * max(1, e.key.count)
                elif e.key.char != '\x00':
                    out += [e.key.char] * max(1, e.key.count)
        return s.join(out)

    @classmethod
    def join(c, keys):
        """Some terminals send arrows as ESC [ A. Single characters are joined into one text."""
        out = []
        txt = ''
        for k in keys + ['']:
            if len(k) == 1:
                txt += k
                continue
            for i, x in enumerate(re.split('\\x1b[\\[O](1;2[AB]|[ABCDHF]|[56]~)', txt)):
                if x:
                    out.append(c.VT[x] if i % 2 else ('text', x))
            txt = ''
            if k:
                out.append(k)
        return out

class TerminalKeys(Keys):
    """Linux and macOS."""

    def __init__(s):
        import select, termios, tty
        if not sys.stdin.isatty():
            raise SystemExit('Obeya needs a terminal. For one picture use: LINK --once')
        s.select, s.termios = (select.select, termios)
        s.old = termios.tcgetattr(0)
        tty.setcbreak(0)

    def read(s):
        data = b''
        while s.select([0], [], [], 0)[0]:
            x = os.read(0, 4096)
            # the terminal is gone
            if not x:
                raise KeyboardInterrupt
            data += x
        return s.join(list(data.decode('utf8', 'replace')))

    def close(s):
        s.termios.tcsetattr(0, s.termios.TCSADRAIN, s.old)
LOGO = (' ██████╗ ██████╗ ███████╗██╗   ██╗ █████╗ ', '██╔═══██╗██╔══██╗██╔════╝╚██╗ ██╔╝██╔══██╗', '██║   ██║██████╔╝█████╗   ╚████╔╝ ███████║', '██║   ██║██╔══██╗██╔══╝    ╚██╔╝  ██╔══██║', '╚██████╔╝██████╔╝███████╗   ██║   ██║  ██║', ' ╚═════╝ ╚═════╝ ╚══════╝   ╚═╝   ╚═╝  ╚═╝')
RAMP = ((94, 234, 212), (96, 165, 250), (167, 139, 250), (244, 114, 182), (251, 191, 36))

def tint(x, light=1.0):
    """A colour along the ramp, x from 0 to 1."""
    x = max(0, min(0.9999, x)) * (len(RAMP) - 1)
    i = int(x)
    f = x - i
    return tuple((int(max(0, min(255, (a + (b - a) * f) * light + max(0, light - 1) * 90))) for a, b in zip(RAMP[i], RAMP[i + 1])))

def paint(cells, w):
    """[(character, colour or None)] centred on w columns"""
    out = ' ' * max(0, (w - len(cells)) // 2)
    old = None
    for c, k in cells:
        if k != old and c != ' ':
            out += X if k is None else rgb(*k)
            old = k
        out += c
    return pad(out + X, w)
ease = lambda x: 1 - (1 - max(0, min(1, x))) ** 3

def holarchy(t, cols, rows):
    """Circles within circles, drawn with braille dots. Each circle is a whole that carries smaller wholes."""
    W, H = (cols * 2, rows * 4)
    px = {}
    R0 = min(W / 2, H / 2) - 1
    cx, cy = (W / 2, H / 2)

    def dot(x, y, c):
        x = round(x)
        y = round(y)
        if 0 <= x < W and 0 <= y < H:
            px[x, y] = c

    def ring(x, y, rad, hue, grow, light, spin=0):
        n = max(8, int(rad * 7))
        for i in range(int(n * grow)):
            a = 2 * math.pi * i / n + spin
            dot(x + rad * math.cos(a), y + rad * math.sin(a), tint(hue + 0.12 * math.sin(a + t), light * (0.72 + 0.4 * math.sin(a - t * 1.6))))
    ring(cx, cy, R0, 0.12, ease(t / 1.1), 1, -math.pi / 2)
    for i in range(3):
        g = ease((t - 0.45 - i * 0.16) / 0.8)
        if not g:
            continue
        a = t * 0.45 + i * 2 * math.pi / 3
        r1 = R0 * 0.55 * g
        x, y = (cx + r1 * math.cos(a), cy + r1 * math.sin(a))
        rad = R0 * 0.3
        ring(x, y, rad, 0.38 + i * 0.13, g, 1.05, a)
        for k in range(3):
            q = ease((t - 1.0 - i * 0.12 - k * 0.1) / 0.6)
            if not q:
                continue
            b = -t * 1.3 + k * 2 * math.pi / 3 + i
            xx, yy = (x + rad * 0.55 * q * math.cos(b), y + rad * 0.55 * q * math.sin(b))
            ring(xx, yy, max(1.0, rad * 0.24), 0.72 + k * 0.12, q, 1.15)
    g = ease((t - 0.2) / 0.6)
    ring(cx, cy, max(1, R0 * 0.1 * (1 + 0.12 * math.sin(t * 2.4))), 0.95, g, 1.2)
    bits = ((1, 8), (2, 16), (4, 32), (64, 128))
    out = []
    for r in range(rows):
        row = []
        for c in range(cols):
            b = 0
            k = None
            for y in range(4):
                for x in (0, 1):
                    q = px.get((c * 2 + x, r * 4 + y))
                    if q:
                        b |= bits[y][x]
                        k = q
            row.append((chr(10240 + b), k) if b else (' ', None))
        out.append(row)
    return out

def logo(t):
    n = len(LOGO[0])
    edge = (t - 0.7) / 0.9 * (n + 8)
    sweep = (t - 1.7) % 5 / 1.1 * (n + 16) - 8 if t > 1.7 else -99
    out = []
    for y, l in enumerate(LOGO):
        row = []
        for x, c in enumerate(l):
            d = edge - x - y * 0.7
            if c == ' ' or d < 0:
                row.append((' ', None))
                continue
            # it condenses out of dust
            if d < 5:
                row.append(('░▒▓█'[min(3, int(d / 1.3))], tint(x / n, 1.5)))
                continue
            row.append((c, tint(x / n, (1.0 if c == '█' else 0.55) + 0.8 * max(0, 1 - abs(x + y * 0.7 - sweep) / 4))))
        out.append(row)
    return out

def empty(w, h, note, t=99.0, recent=(), at=0):
    """The start screen. Nothing is shown until a thread is chosen."""
    L = []
    big = w >= len(LOGO[0]) + 4 and h >= 16
    room = h - 1 - (8 if big else 2) - 6 - (len(recent) + 2 if recent else 0)
    if room >= 6:
        rows = min(room, 20)
        L += [''] + [paint(r, w) for r in holarchy(t, min(w - 2, rows * 2 + 4), rows)]
    L += [''] + ([paint(r, w) for r in logo(t)] if big else [paint([(c, tint(i / 5, 1.1)) for i, c in enumerate('OBEYA')], w)]) + ['']
    row = []
    for i, (k, v) in enumerate((('LOGS', 'READ_ONLY'), ('AI', 'NONE'), ('RECENT', str(len(recent))), ('HOT', str(sum((x[4] == 'hot' for x in recent)))), ('STATUS', 'READY'))):
        if t > 1.5 + i * 0.22 and len(row) + len(k) + len(v) + 4 < w:
            row += [(' ', None)] * (3 if row else 0) + [(c, (250, 204, 21)) for c in k] + [('=', (110, 110, 120))] + [(c, (74, 222, 128) if v == 'READY' else (235, 235, 240)) for c in v]
    L += [paint(row, w), '']
    ask = 'Paste a Codex or Claude Code thread link'
    n = max(0, int((t - 2.4) * 40))
    ink = lambda c: [(x, (235, 235, 240)) for x in c]
    L.append(paint(ink(ask[:n]) + ([('▌' if t % 1 < 0.55 else ' ', tint(0.12, 1.2))] if n else []), w))
    L.append(paint([(c, (251, 191, 36)) for c in note] if note else [(c, (105, 105, 115)) for c in 'codex://threads/...  or  a Claude session ID'] if n > len(ask) else [], w))
    if recent and n > len(ask):
        L += ['', paint([(c, (105, 105, 115)) for c in 'or open a recent one'], w)]
        m = min(w - 4, 96)
        for i, (_, name, say, more, kind) in enumerate(recent):
            f = 0.7 + 0.3 * math.sin(t * 5 + i) if kind == 'hot' else 1
            c = tuple((int(v * f) for v in dict(hot=(255, 120, 50), warm=(251, 191, 36), cold=(96, 165, 250))[kind]))
            me = i == at
            s = [say, more]
            a = f"{('▶' if me else ' ')} {i + 1}  ● "
            z = '  '.join(s)
            b = (name or _[:8])[:max(8, m - len(a) - len(z) - 2)]
            L.append(paint([(x, c if x == '●' else (235, 235, 240) if me else (150, 150, 160)) for x in a + b.ljust(m - len(a) - len(z))] + [(x, c if j < len(s[0]) else (120, 120, 130)) for j, x in enumerate(z)], w))
    L = L[:h - 1]
    return [pad(x, w) for x in L] + [''] * (h - 1 - len(L)) + [paint([(c, (105, 105, 115)) for c in ('↑↓ and enter, or its number, to open   ' if recent else '') + 'q quit'], w) if n > len(ask) else '']

def settle(scroll, sel, show):
    """Never scroll further than needed: go back while that only adds tasks to the page."""
    while scroll > 0 and len((a := show(scroll - 1, sel))) > len(show(scroll, sel)) and (sel is None or sel in a):
        scroll -= 1
    return scroll

def pick(up, sel, scroll, n, show):
    """The next task up or down, and how far the list is scrolled for it. show(scroll,sel) = the tasks on the screen."""
    v = show(scroll, sel)
    d = -1 if up else 1
    if not v:
        return (sel, 0)
    i = v.index(sel) if sel in v else len(v) - 1 if not up or sel else len(v)
    if 0 <= i + d < len(v):
        return (v[i + d], scroll)
    at = scroll
    # scroll until another task appears
    while 0 <= at - d < n:
        at -= d
        fresh = [k for k in show(at, sel) if k not in v]
        if fresh:
            new = fresh[0 if up else -1]
            while new not in show(at, new) and at + 1 < n:
                at += 1
            return (new, at)
    # nothing more that way: the list stays as it is
    return (sel or v[0], scroll) if up else (None, 0)

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('link', nargs='?')
    a.add_argument('--plain', action='store_true', help='no opening animation')
    a.add_argument('--no-recent', action='store_true', help='remember nothing, write no file')
    a.add_argument('--all', action='store_true')
    a.add_argument('--once', action='store_true')
    a.add_argument('--store', action='store_true', help='begin with the run, also when the thread has none')
    a.add_argument('--board', action='store_true', help='begin with the message board of the project')
    a.add_argument('--tasks', action='store_true', help='begin with the announced tasks, also when the thread has a run')
    a.add_argument('--seconds', type=float, default=1.3)
    o = a.parse_args()
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    size = lambda: shutil.get_terminal_size((100, 40))

    def load(link):
        """(thread, message)"""
        m = UUID.search(link)
        if not m:
            return (None, 'That is not a thread link: ' + clean(link)[:40])
        i = m[0].lower()
        if link[:m.start()].endswith('local_'):
            return (None, f'{i[:8]}: that is a Claude app ID, please paste the session ID.')
        p = find(i)
        if not p:
            return (None, f'{i[:8]}: that thread is archived. Open it from the archive in Codex first.' if archived(i) else f'{i[:8]}: no log found on this computer.')
        th = recent.th.get(i) or Thread(p)
        th.busy = True
        try:
            th.read()
            th.verify(time.time())
        except OSError as e:
            th.busy = False
            return (None, f'{i[:8]}: its log cannot be read ({type(e).__name__}).')
        if not o.once:
            recent.add(i, th)
            sys.stdout.write(f'\x1b]0;Obeya: {th.title or i[:8]}\x07')
        for k in th.tasks:
            k.at = len(k.frames) - 1
        if not hasattr(th, 'store'):
            th.store = Store(th)
        th.store.check(time.time())
        return (th, '' if th.tasks else 'This thread has no task blocks yet. They will appear here.')
    recent = Recent(None if o.no_recent else state_file())
    th = None
    note = ''
    view = 0 if o.all else 1
    if o.link:
        th, note = load(o.link)
    if o.once:
        if not th:
            raise SystemExit(note or 'Give a thread link.')
        if o.board:
            print('\n'.join(store_screen(th, size()[0], max(size()[1], 2 * len(th.store.messages(time.time())) + 5), time.time(), talk=True)[0]))
        elif o.store or th.store.run and not (o.tasks or o.all):
            s = size()
            print('\n'.join(store_screen(th, s[0], max(s[1], len(th.store.lines(time.time())) + 5), time.time())[0]))
        else:
            print('\n'.join(screen(th, *size(), time.time(), view=view)[0]))
        return
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise SystemExit('Obeya needs a terminal. For one picture use: LINK --once')
    keys = Keys() if os.name == 'nt' else TerminalKeys()
    # switches on colours in the old Windows console
    if os.name == 'nt':
        import ctypes
        K = ctypes.WinDLL('kernel32')
        K.GetStdHandle.restype = ctypes.c_void_p
        out = ctypes.c_void_p(K.GetStdHandle(-11))
        mode = ctypes.c_ulong()
        if K.GetConsoleMode(out, ctypes.byref(mode)):
            K.SetConsoleMode(out, mode.value | 4)
    typed = ''
    when = 0
    scroll = 0
    tiny = False
    sel = None
    vis = []
    until = time.time() + 15
    at = 0
    rows = []

    def watch():
        while True:
            if not th:
                recent.check()
            time.sleep(2)
    threading.Thread(target=watch, daemon=True).start()
    born = time.time() - (99 if o.plain else 0)
    reading = False
    # a run is the first thing to see: the engine's answer, the announced blocks are the detail
    talk = o.board
    board = talk or o.store or bool(th and th.store.run and not (o.tasks or o.all))
    off = 0

    def show():
        nonlocal off
        if th and board:
            L, off = store_screen(th, *size(), time.time(), off, talk)
            return (L, vis)
        if th and reading and sel:
            L, off = reader(th, sel, *size(), time.time(), off)
            return (L, [])
        return main_screen()

    def main_screen():
        return screen(th, *size(), time.time(), scroll, tiny, False, note, sel, view) if th else (empty(*size(), note, time.time() - born, rows, at), [])

    def play():
        v = show()[1]
        for k in v:
            k.at = 0
            k.flip = time.time()
            k.hold = False
        return v

    def pick_(up):
        nonlocal scroll, sel
        if th:
            sel, scroll = pick(up, sel, scroll, len(th.view(view, time.time())), lambda a, b: screen(th, *size(), time.time(), a, tiny, False, note, b, view)[1])

    def picked():
        nonlocal sel
        v = show()[1]
        if sel not in v:
            sel = max(v, key=lambda x: x.last, default=None)
        return sel
    try:
        vis = play()
        sys.stdout.write('\x1b[?1049h\x1b[?25l')
        old = None
        while True:
            now = time.time()
            if th:
                n = len(th.tasks)
                was = th.tasks
                try:
                    th.store.check(now)
                    th.read()
                    th.verify(now)
                except OSError:
                    pass
                # the log was replaced
                if th.tasks is not was:
                    sel = None
                    scroll = 0
                    reading = False
                    n = 0
                for k in th.tasks[n:]:
                    k.flip = now
                # one step at a time, never skip a frame
                for k in th.tasks:
                    if k.at < len(k.frames) - 1 and (not k.hold) and (now - k.flip >= o.seconds):
                        k.at += 1
                        k.flip = now
            # started with a link: a short opening, any key skips it
            if th and now - born < 2.9:
                got = keys.read()
                if got:
                    born = 0
                    continue
                s = size()
                sys.stdout.write('\x1b[H' + '\r\n'.join((l + '\x1b[K' for l in empty(*s, note, min(2.35, now - born)))))
                sys.stdout.flush()
                old = None
                time.sleep(0.04)
                if time.time() - born >= 2.9:
                    vis = play()
                continue
            if not th:
                rows = recent.rows(now)
                at = max(0, min(at, len(rows) - 1))
            for k in keys.read():
                if not th and k in ('up', 'down', 'home', 'end'):
                    at = max(0, min(len(rows) - 1, dict(up=at - 1, down=at + 1, home=0, end=99)[k]))
                elif th and board and k[0] != 'text':
                    page = size()[1] - 4
                    off = max(0, off + dict(up=-1, less=-1, down=1, more=1, pgup=-page, pgdn=page, home=-9999, end=9999).get(k, 0))
                elif th and reading and (k[0] != 'text'):
                    page = size()[1] - 4
                    if k in ('left', 'right'):
                        sel.move(-1 if k == 'left' else 1)
                        off = 0
                    elif k == 'less' and (not off):
                        reading = False
                    else:
                        off = max(0, off + dict(up=-1, less=-1, down=1, more=1, pgup=-page, pgdn=page, home=-9999, end=9999)[k])
                elif k == 'more':
                    reading = bool(th and picked())
                    off = 0
                elif k == 'less':
                    pass
                elif k in ('up', 'down'):
                    pick_(k == 'up')
                elif k in ('pgup', 'pgdn'):
                    for _ in range(max(1, len(vis) - 1)):
                        pick_(k == 'pgup')
                elif k == 'home':
                    if th:
                        see = lambda a, b: screen(th, *size(), now, a, tiny, False, note, b, view)[1]
                        scroll = settle(max(0, len(th.view(view, now)) - 1), None, see)
                        sel = next(iter(see(scroll, None)), None)
                elif k == 'end':
                    scroll = 0
                    sel = None
                elif k in ('left', 'right'):
                    if picked():
                        sel.move(-1 if k == 'left' else 1)
                else:
                    typed += k[1]
                    when = now
            # keys pressed fast after each other, no paste
            quick = len(typed) < 5 and set(typed.lower()) <= set('abcmnqru12345 \t\r\n\x1b\x03')
            # wait for the rest of a paste before acting on a letter
            if UUID.search(typed) or (typed and now - when > (0.15 if quick else 0.8)):
                k, typed = (typed[0], typed[1:]) if quick else (typed, '')
                c = k[0].lower()
                if not th and len(k) == 1 and (c in '\r\n' and rows or (c in '123456789' and 0 < int(c) <= len(rows))):
                    k = rows[at if c in '\r\n' else int(c) - 1][0]
                if len(set(k)) > 1:
                    new, note = load(k)
                    until = now + 15
                    if new and th and (th is not new):
                        th.busy = False
                    if new:
                        th = new
                        board = talk or o.store or bool(th.store.run and not (o.tasks or o.all))
                        off = 0
                        born = 0
                        reading = False
                        scroll = 0
                        sel = None
                        vis = play()
                elif c == '5' and th:
                    talk = not (board and talk)
                    board = True
                    reading = False
                    off = 0
                elif board and talk and th and c in 'au':
                    if c == 'a':
                        th.store.wide_ = not th.store.wide_
                    else:
                        th.store.asked = not th.store.asked
                    th.store.around()
                    off = 0
                elif c == '4' and th or board and th and c in 'b\x1b':
                    board = talk or not board
                    talk = False
                    reading = False
                    off = 0
                elif board and th and c in 'mcr \r\n':
                    pass
                elif reading and c in 'bm \r\n\x1b':
                    reading = False
                elif c == 'm' and th:
                    reading = bool(picked())
                    off = 0
                elif c in 'q\x03' or (c == '\x1b' and (not th)):
                    return
                elif c in 'b\x1b' and th:
                    th.busy = False
                    th = None
                    note = ''
                    at = 0
                    born = now - 9
                    sys.stdout.write('\x1b]0;Obeya\x07')
                elif not th:
                    pass
                elif c == 'c':
                    tiny = not tiny
                    for x in th.tasks:
                        x.full = None
                # open or close only the picked card
                elif c in ' \r\n':
                    if picked():
                        sel.full = not sel.isbig
                elif c in '123\ta':
                    board = False
                    view = int(c) if c.isdigit() else view % 3 + 1 if c == '\t' else 0 if view else 1
                    scroll = 0
                    sel = None
                    reading = False
                elif c == 'r':
                    vis = play()
            if now > until:
                note = ''
            if th and scroll and (not reading):
                scroll = settle(min(scroll, max(0, len(th.view(view, now)) - 1)), sel, lambda a, b: screen(th, *size(), now, a, tiny, False, note, b, view)[1])
            s = size()
            lines, vis = show()
            new = (s, lines)
            if new != old:
                sys.stdout.write(('\x1b[2J' if not old or old[0] != s else '') + '\x1b[H' + '\r\n'.join((l + '\x1b[K' for l in lines)))
                sys.stdout.flush()
                old = new
            time.sleep(0.1 if th else 0.05)
    except KeyboardInterrupt:
        pass
    finally:
        keys.close()
        sys.stdout.write('\x1b[?25h\x1b[?1049l' + X)
if __name__ == '__main__':
    main()
