"""The store: one SQLite file is the only home of control state. The only module that opens it.
Detects careless edits (hash chain, replay). It does not stop somebody who rewrites the whole chain."""
import contextlib, datetime, hashlib, json, os, pathlib, re, sqlite3, stat, sys
from model import STATES, allowed, may_change

SYSTEM = 'windows' if os.name == 'nt' else 'macos' if sys.platform == 'darwin' else 'linux'
MARK = dict(windows=0x49410001, linux=0x49410002, macos=0x49410003)  # application_id: readable without SQLite


class Refused(Exception):
    """A rule says no. The message says what to do instead."""


class Broken(Exception):
    """The store cannot be checked. Never the same as "all is well"."""


SCHEMA = """
create table meta(key text primary key, value text not null) strict;
create table events(seq integer primary key, at text not null, kind text not null, data text not null, prev text not null, hash text not null unique) strict;
create table runs(id text primary key, title text not null, status text not null {runs}, room integer not null check(room>0), session text not null, tree text not null) strict;
create table sessions(session text primary key, host text not null check(host in('claude-code','codex')), run text not null references runs(id), log text not null, since integer not null, handled integer not null, floor integer not null) strict;
create table helpers(run text not null references runs(id), id text not null, purpose text not null check(purpose in('CHECK','AUDIT_STATE','AUDIT_ASSESS','AUDIT_IMPLEMENT','AUDIT_ANDON','SIDE')), reason text not null, task text not null, andon text not null, primary key(run,id)) strict;
create table tasks(run text not null references runs(id), id text not null, title text not null, required integer not null check(required in(0,1)),
  target text not null, checker text not null, consumer text not null, capacity text not null,
  status text not null {tasks}, reason text not null, parent text, goal text not null, minutes integer not null, budget integer not null check(budget>=0), mark integer not null, mark_in text not null,
  primary key(run,id), foreign key(run,parent) references tasks(run,id)) strict;
create table writes(run text not null, task text not null, path text not null, primary key(run,task,path), foreign key(run,task) references tasks(run,id)) strict;
create table criteria(run text not null, task text not null, id text not null, detail text not null, primary key(run,task,id), foreign key(run,task) references tasks(run,id)) strict;
create table edges(run text not null, task text not null, needs text not null, kind text not null check(kind in('needs','effect','replaces')), primary key(run,task,needs,kind),
  foreign key(run,task) references tasks(run,id), foreign key(run,needs) references tasks(run,id)) strict;
create table attempts(run text not null, task text not null, no integer not null, worker text not null, identity text not null check(identity in('HOST','UNVERIFIED')),
  status text not null {attempts}, result text not null, check_text text not null, line integer not null, session text not null, answer text not null, checker text not null,
  checker_identity text not null check(checker_identity in('','HOST','UNVERIFIED')), reason text not null, model text not null, asked_model text not null, despite text not null, exit_code text not null, primary key(run,task,no), foreign key(run,task) references tasks(run,id)) strict;
create table evidence(run text not null, task text not null, no integer not null, path text not null, sha256 text not null, role text not null check(role in('result','check')), superseded text not null,
  primary key(run,task,no,path), foreign key(run,task,no) references attempts(run,task,no)) strict;
create table verdicts(run text not null, task text not null, no integer not null, criterion text not null, verdict text not null check(verdict in('PASS','FAIL')), evidence text not null,
  primary key(run,task,no,criterion), foreign key(run,task,no) references attempts(run,task,no), foreign key(run,task,criterion) references criteria(run,task,id)) strict;
create table items(run text not null references runs(id), id text not null, kind text not null check(kind in('INSTRUCTION','DECISION','FINDING','RESIDUAL')), detail text not null, source text not null,
  status text not null {items}, outcome text not null, task text not null, owner text not null, tracker text not null, primary key(run,id), check(status<>'DEFERRED' or (owner<>'' and tracker<>''))) strict;
create table claims(run text not null references runs(id), id text not null, detail text not null, status text not null {claims}, task text not null,
  seen integer not null, total integer not null, truncated integer not null check(truncated in(0,1)), reason text not null, primary key(run,id), check(status<>'VERIFIED' or (seen=total and total>0 and truncated=0 and task<>'')), check(status not in('PARTIAL','NOT_APPLICABLE') or reason<>'')) strict;
create table rounds(run text not null references runs(id), kind text not null check(kind in('PLAN','REVIEW','AUDIT')), no integer not null, max integer not null, pin text not null, helper text not null, verdict text not null check(verdict in('PASS','FAIL','NONVERDICT')), answer text not null,
  primary key(run,kind,no), check(max=0 or no<=max)) strict;
create table jobs(run text not null references runs(id), id text not null, task text not null, intent text not null, stop text not null, look integer not null, until text not null, rehearsal text not null,
  status text not null {jobs}, looked text not null, outcome text not null, primary key(run,id), foreign key(run,task) references tasks(run,id)) strict;
create table handoffs(run text not null references runs(id), no integer not null, session text not null, state text not null, reason text not null, quote text not null, branch text not null, head text not null, dirty text not null, primary key(run,no)) strict;
create table waits(run text not null references runs(id), id text not null, kind text not null check(kind in('QUESTION','OUTSIDE','BLOCKER')), detail text not null, task text not null, probe text not null,
  status text not null {waits}, primary key(run,id), foreign key(run,task) references tasks(run,id), check(kind='QUESTION' or probe<>'')) strict;
create table andon(run text not null, id text not null, task text not null, class text not null, detail text not null, status text not null {andon}, outcome text not null,
  primary key(run,id), foreign key(run,task) references tasks(run,id)) strict;
create table compactions(run text not null references runs(id), session text not null, mark text not null, found_by text not null check(found_by in('SessionStart','Stop','open')),
  status text not null {compactions}, helper text not null, summary text not null, bytes_read integer not null, bytes_returned integer not null, primary key(session,mark)) strict;
create table grants(run text not null references runs(id), id text not null, action text not null check(action in('commit','push','merge','tag','publish','delete','change')),
  target text not null, allowed integer not null check(allowed in(0,1)), until text not null, place text not null, quote text not null, reader text not null, line integer not null, session text not null, revoked text not null, revoked_line integer not null, revoked_in text not null, limits text not null, primary key(run,id)) strict;
create table effects(run text not null, id text not null, grant_id text not null, action text not null, target text not null, before text not null, after text not null, status text not null {effects}, witness text not null, given text not null, undo text not null, undoes text not null, reader text not null, line integer not null, session text not null,
  primary key(run,id), foreign key(run,grant_id) references grants(run,id), check(status not in('DONE','FAILED') or (after<>'' and witness<>''))) strict;
create trigger events_no_change before update on events begin select raise(abort,'events are append-only'); end;
create trigger events_no_delete before delete on events begin select raise(abort,'events are append-only'); end;
"""
for _t in STATES: SCHEMA = SCHEMA.replace('{' + _t + '}', allowed(_t))
TABLES = ('runs', 'sessions', 'tasks', 'edges', 'attempts', 'evidence', 'waits', 'andon', 'compactions', 'grants', 'helpers', 'writes', 'criteria', 'verdicts', 'items', 'claims', 'rounds', 'jobs', 'handoffs', 'effects')


def is_link(p):
    """A symbolic link, or a junction on Windows."""
    try: i = os.lstat(p)
    except OSError: return False
    return stat.S_ISLNK(i.st_mode) or bool(getattr(i, 'st_file_attributes', 0) & 0x400)


def there(p, kind='exists'):
    """Whether it is there and may be looked at. A locked folder counts as not there."""
    try: return getattr(p, kind)()
    except OSError: return False


def root_of(cwd): return trees(cwd)[1]


def trees(cwd):
    """The worktree around cwd, and the main one of its repository where the record lies, read from .git by hand. Without Git: cwd itself."""
    here = pathlib.Path(cwd).resolve()
    for d in (here, *here.parents):
        g = d / '.git'
        if g.is_dir(): return d, d
        if g.is_file():
            text = g.read_text(encoding='utf-8').strip()
            if text.startswith('gitdir:'):
                gd = (d / text[7:].strip()).resolve(); c = gd / 'commondir'
                if c.is_file():
                    common = (gd / c.read_text(encoding='utf-8').strip()).resolve()
                    if common.name == '.git': return d, common.parent
            return d, d
    return here, here  # never a parent: an old .IMPLEMENTAUDIT higher up would swallow foreign projects


def unseen(folder, *lines):
    """Git does not take the databases along. Lines of others stay."""
    p = folder / '.gitignore'
    if is_link(p): return
    had = p.read_text(encoding='utf-8') if p.exists() else ''; more = [x for x in lines if x not in had.split()]
    if more: p.write_text(had + ('\n' if had and not had.endswith('\n') else '') + '\n'.join(more) + '\n', encoding='utf-8', newline='\n')


def board(root):
    """One line if this project has a message board. It is never opened here: what stands on it decides nothing."""
    return 'This project has a message board: scripts/board.py --help. Look there before you choose the next goal and before you close, never as a checker or reviewer.' if there(root / '.IMPLEMENTAUDIT' / 'board.db', 'is_file') else ''


def older(cwd):
    """One line about runs of version 0.4.0 or before, or ''. They are only looked at: their files have no common form, so none is counted, judged or changed here."""
    names = {}
    for top in {root_of(cwd), pathlib.Path(cwd).resolve()}:
        d = top / '.IMPLEMENTAUDIT' / 'runs'; all_ = [d.parent]  # the folder itself: before 0.4.0 one run lay there without a folder of its own
        try: all_ += () if is_link(d) or is_link(d.parent) or not d.is_dir() else d.iterdir()
        except OSError: pass
        for x in all_:
            try:  # one locked folder hides no other run
                f = [x / n for n in ('STATE.md', 'ROADMAP.md') if (x / n).is_file() and not is_link(x / n)]
                if not f or is_link(x) or (x / 'state.json').exists(): continue
                with f[0].open(encoding='utf-8', errors='replace') as h: head = h.read(20000)
                head = re.split(r'(?m)^##\s', re.sub(r'(?s)<!--.*?(-->|\Z)|^ {0,3}(```|~~~).*?(^ {0,3}\2|\Z)', '', head, flags=re.M)); head = head[0] if re.search(r'(?mi)^\|\s*status\s*\|', head[0]) else ''.join(head[:2])  # its own status stands in the first table, later ones are about something else
                if not re.search(r'(?mi)^\|\s*status\s*\|\s*`?done`?\s*\|', head): names['(the folder .IMPLEMENTAUDIT itself)' if x == d.parent else x.name] = max(p.stat().st_mtime for p in f)
            except OSError: continue
    if not names: return ''
    last = sorted(names, key=names.get, reverse=True); shown = ', '.join(json.dumps(n, ensure_ascii=False)[:80] for n in last[:3])
    return f'{len(names)} run(s) of an older version lie in .IMPLEMENTAUDIT and are not marked as done, the newest: {shown}. They stay as they are. To go on with one: open a new run, name the old one in its title, have its finished parts looked at afresh and make its open ones tasks.'


def data_dir():
    v = os.environ.get('IA_DATA')  # not the plugin folder of the app: only hooks are told about it, the agent's commands and Obeya are not
    return pathlib.Path(v) if v else pathlib.Path.home() / '.implementaudit'


def _far(root): return data_dir() / 'copies' / hashlib.sha256(os.path.normcase(str(root)).encode()).hexdigest()[:20] / 'run.db'


def place(cwd):
    """The one function that decides where the file lives."""
    root = root_of(cwd)
    far = _far(root); near = root / '.IMPLEMENTAUDIT' / 'copy' / 'run.db'  # near: only for a host that locks the home folder
    copy = near if there(near, 'is_file') and not is_link(near) and not is_link(near.parent) and _steps(near) > _steps(far) else far  # the one with more steps, whatever the clock says
    return root, root / '.IMPLEMENTAUDIT' / 'run.db', copy


def _steps(path):
    """How many steps a copy holds, -1 if it cannot be read."""
    if not there(path, 'is_file'): return -1
    try:
        con = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
        try: return con.execute('select count(*) from events').fetchone()[0]
        finally: con.close()
    except sqlite3.Error: return -1


def _last(path, seq=None):
    """Number and hash of the last step of a copy, or of this one. None if it cannot be read."""
    if not there(path, 'is_file'): return None
    try:
        con = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
        try: return con.execute('select seq,hash from events where ?1 is null or seq=?1 order by seq desc limit 1', (seq,)).fetchone()
        finally: con.close()
    except sqlite3.Error: return None


def _known(con):
    own = con.execute("select value from meta where key='owner_os'").fetchone()
    if not own or own[0] != SYSTEM: raise Broken('the database has no valid owner entry')
    v = con.execute("select value from meta where key='schema'").fetchone()
    if not v or v[0] != '1': raise Broken(f'the database has schema version {v[0] if v else "none"}, this engine knows only 1. Nothing was changed. Use the matching version of the plugin')


def _raw(path):
    con = sqlite3.connect(path, timeout=float(os.environ.get('IA_WAIT', '5')), isolation_level=None)
    con.row_factory = sqlite3.Row
    try:
        for p in ('foreign_keys=on', 'recursive_triggers=on', 'synchronous=full'): con.execute('pragma ' + p)
    except sqlite3.Error: con.close(); raise
    return con


def _hash(prev, seq, at, kind, data):
    return hashlib.sha256('\n'.join((prev, str(seq), at, kind, data)).encode()).hexdigest()


class Store:
    def __init__(self, cwd, create=False):
        self.root, self.path, self.copy = place(cwd); self.con = None
        for p in (self.path.parent, self.path):
            if is_link(p): raise Broken(f'{p} is a link. The database must be a real file inside the project')
        gone = not there(self.path)
        if (gone or not self.path.stat().st_size) and there(self.copy): raise Broken(f'the database {self.path} is {"gone" if gone else "empty"}, a copy exists. Repair: run.py restore')
        if gone:
            if not create: raise FileNotFoundError(self.path)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if self.path.parent.name == '.IMPLEMENTAUDIT':
                unseen(self.path.parent, 'run.db*')
        ahead = _last(self.copy)  # before the database is opened: another command may be writing, and the copy never runs ahead of it
        try:
            if self.path.exists():
                who = owner_of(self.path)  # before SQLite touches it: another system must not even repair it
                if who not in (None, SYSTEM): raise Broken(f'this database belongs to {who}, this is {SYSTEM}. Use the export, or work from {who}')
            self.con = _raw(self.path)
            if self.con.execute('pragma journal_mode=delete').fetchone()[0] != 'delete': raise Broken('the database is not in rollback mode')
            if create:
                with self.write():
                    if not self.con.execute("select 1 from sqlite_master where name='meta'").fetchone():
                        for s in _statements(SCHEMA): self.con.execute(s)
                        self.con.execute(f'pragma application_id={MARK[SYSTEM]}')
                        self.con.execute("insert into meta values('owner_os',?),('schema','1')", (SYSTEM,))
            _known(self.con)
            if ahead:
                mine = self.con.execute('select seq,hash from events order by seq desc limit 1').fetchone()
                if mine and mine['seq'] < ahead[0] and _last(self.copy, mine['seq']) == tuple(mine): raise Broken(f'the database ends at step {mine["seq"]}, its copy knows {ahead[0]}: an older state was put back. Repair: run.py restore')
        except (sqlite3.Error, OSError) as e:
            self.close(); raise Broken(f'the database cannot be read: {e}. Repair: run.py restore') from e
        except Broken:
            self.close(); raise

    def close(self):
        if self.con: self.con.close(); self.con = None

    @contextlib.contextmanager
    def write(self):
        try: self.con.execute('begin immediate')
        except sqlite3.Error as e: raise Broken(f'the database cannot be written: {e}') from e
        try:
            yield; self.con.execute('commit')
        except BaseException as e:
            if self.con.in_transaction: self.con.execute('rollback')
            if isinstance(e, sqlite3.IntegrityError): raise Refused(f'the record does not fit: {e}') from e
            if isinstance(e, sqlite3.Error): raise Broken(f'the database failed: {e}') from e
            raise

    def all(self, q, *a):
        try: return self.con.execute(q, a).fetchall()
        except sqlite3.Error as e: raise Broken(f'the database cannot be read: {e}') from e

    def one(self, q, *a):
        r = self.all(q, *a); return r[0] if r else None

    def seqs(self, kind, /, **want):
        """Numbers of the events of this kind with these values, oldest first. The order of events decides, not the clock and not the log."""
        return [e['seq'] for e in self.all('select seq,data from events where kind=? order by seq', kind) if want.items() <= json.loads(e['data']).items()]

    def details(self, kind, /, **want):
        """Extra fields live in the event so earlier databases keep their shape."""
        return [d for row in self.all('select data from events where kind=? order by seq', kind)
                if want.items() <= (d := json.loads(row['data'])).items()]

    def event(self, kind, /, **data):
        """Only inside write(). Appends the event and applies it."""
        last = self.con.execute('select seq,hash from events order by seq desc limit 1').fetchone()
        seq, prev = (last['seq'] + 1, last['hash']) if last else (1, '')
        at = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        if not self.project_root(): data['project_root'] = str(self.root)
        text = json.dumps(data, sort_keys=True, ensure_ascii=False)
        self.con.execute('insert into events values(?,?,?,?,?,?)', (seq, at, kind, text, prev, _hash(prev, seq, at, kind, text)))
        apply(self.con, kind, data)

    def project_root(self):
        row = self.one("select value from meta where key='root'")
        return pathlib.Path(row[0]) if row else None

    def check_root(self):
        old = self.project_root()
        if old and old != self.root:
            raise Refused(f'This database belongs to {old}. If the project moved, run.py here --reason "project folder moved"')

    def verify(self, moving=False):
        """Chain, then a replay of all events compared with every table, all seen at one moment: another command may be writing."""
        if self.con.in_transaction: return self._verify(moving)
        try: self.con.execute('begin')
        except sqlite3.Error as e: raise Broken(f'the database cannot be checked: {e}') from e
        try: return self._verify(moving)
        finally:
            if self.con.in_transaction: self.con.execute('rollback')

    def _verify(self, moving):
        prev, mem = '', sqlite3.connect(':memory:', isolation_level=None); mem.row_factory = sqlite3.Row; mem.execute('pragma foreign_keys=on')
        for s in _statements(SCHEMA): mem.execute(s)
        try:
            if self.con.execute('pragma integrity_check').fetchone()[0] != 'ok': raise Broken('the database file is damaged. Repair: run.py restore')
            shape = [sorted(tuple(r) for r in c.execute("select type,name,sql from sqlite_master where name not like 'sqlite_%'")) for c in (self.con, mem)]
            if shape[0] != shape[1]: raise Broken('the tables or their protection were changed')
            for n, e in enumerate(self.all('select * from events order by seq'), 1):
                if e['seq'] != n or e['prev'] != prev or e['hash'] != _hash(prev, n, e['at'], e['kind'], e['data']): raise Broken(f'event {e["seq"]} was changed or is missing')
                try: apply(mem, e['kind'], json.loads(e['data']))
                except Refused as x: raise Broken(f'event {n} could never have been recorded: {x}') from x
                prev = e['hash']
            root = mem.execute("select value from meta where key='root'").fetchone()
            if self.project_root() != (pathlib.Path(root[0]) if root else None):
                raise Broken('project root changed without an event. Repair: run.py restore')
            if not moving: self.check_root()
            for t in TABLES:
                a, b = (sorted(tuple(r) for r in c.execute('select * from ' + t)) for c in (self.con, mem))
                if a != b: raise Broken(f'table {t} was changed without an event')
        except sqlite3.Error as e: raise Broken(f'the database cannot be checked: {e}') from e
        finally: mem.close()
        return prev

    def backup(self):
        """Returns a warning when the copy could not go where it is safe."""
        home = _far(self.root)
        try: self._copy_to(home); return ''
        except (OSError, sqlite3.Error) as e: why = e
        near = self.path.parent / 'copy' / 'run.db'
        if is_link(near.parent): raise Broken(f'{near.parent} is a link. No copy was made')
        unseen(self.path.parent, 'copy/'); self._copy_to(near)
        return f'the second copy of the database lies inside the project ({near}), because {home.parent} cannot be written ({why}). Whoever deletes .IMPLEMENTAUDIT deletes both'

    def _copy_to(self, copy):
        copy.parent.mkdir(parents=True, exist_ok=True); tmp = copy.with_name(f'run.{os.getpid()}.tmp')
        try:
            to = sqlite3.connect(tmp)
            try: self.con.backup(to)
            finally: to.close()
            os.replace(tmp, copy)
        finally: tmp.unlink(missing_ok=True)
        self.copy = copy


BASE = ''  # the project folder of this call, where it is not the current one


def note(kind, session, value=None):
    """Small notes outside the database: which log and which project belong to a session, and whether an unreadable database was already refused once. In a sandbox that locks the home folder they lie beside the database. False: written nowhere."""
    name = pathlib.Path(kind, hashlib.sha256(session.encode()).hexdigest()[:24] + '.json'); near = root_of(BASE or os.getcwd()) / '.IMPLEMENTAUDIT'
    at = [data_dir() / name, *([near / 'copy' / name] if near.is_dir() and not is_link(near) and not is_link(near / 'copy') else [])]
    if value is None:
        for p in sorted((p for p in at if there(p, 'is_file')), key=lambda p: -p.stat().st_mtime_ns):
            try: return json.loads(p.read_text(encoding='utf-8'))
            except (OSError, ValueError): pass
        return None
    for p in at:
        try:
            if value is False: p.unlink(missing_ok=True); continue
            p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(value), encoding='utf-8')
            if p != at[0]: unseen(near, 'copy/')
            return True
        except OSError: pass
    return False


def owner_of(path):
    if not stat.S_ISREG(os.lstat(path).st_mode): raise Broken(f'{path} must be a regular file. Move the special entry aside before restore')
    with open(path, 'rb') as h: head = h.read(72)
    return next((k for k, v in MARK.items() if head[68:72] == v.to_bytes(4, 'big')), None)


def restore(cwd):
    """Checks everything first and only then moves the damaged file aside."""
    root, path, copy = place(cwd); near = path.parent / 'copy' / 'run.db'; far = _far(root); copies = [copy, *(p for p in (far, near) if p != copy and there(p, 'is_file'))]
    for p in (path.parent, path, *(x for c in copies for x in (c.parent, c))):
        if is_link(p): raise Broken(f'{p} is a link. Nothing was changed')
    if not there(copy): raise Refused('there is no copy to restore')
    for f in (path, *copies):
        if there(f) and owner_of(f) not in (None, SYSTEM): raise Broken(f'{f} belongs to {owner_of(f)}, this is {SYSTEM}. Nothing was changed')
    if there(path):
        try:
            s = Store(cwd)
            try: s.verify()
            finally: s.close()
        except Broken as e:
            if 'locked' in str(e): raise Refused('the database is only locked by another command. Wait and try again') from e
        else: raise Refused('the database is in order, there is nothing to restore')
    path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_name(f'run.db.new-{os.getpid()}'); bad = []
    try:
        for c in copies:
            tmp.unlink(missing_ok=True)
            try:
                src, dst = sqlite3.connect(c.as_uri() + '?mode=ro', uri=True), sqlite3.connect(tmp)
                try: src.backup(dst)
                finally: src.close(); dst.close()
                s = Store.__new__(Store); s.root = root; s.con = _raw(tmp)
                try: _known(s.con); s.verify(); n = s.one('select count(*) n from events')['n']
                finally: s.close()
                break
            except (Broken, sqlite3.Error) as e: bad.append(f'{c}: {e}')
        else: raise Broken(f'the copy is damaged too ({"; ".join(bad)}). Nothing was changed')
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'); kept = []
        for old in (path, path.with_name('run.db-journal')):
            if old.exists(): new = old.with_name(f'{old.name}.damaged-{stamp}'); os.replace(old, new); kept.append(str(new))
        os.replace(tmp, path)
        for c in copies[:len(bad)]: new = c.with_name(f'{c.name}.damaged-{stamp}'); os.replace(c, new); kept.append(str(new))  # a damaged copy with more steps would call the restored state too old
    finally: tmp.unlink(missing_ok=True)
    return dict(restored=str(path), events=n, kept=kept, **(dict(warning=f'a damaged copy was left out, later steps may be missing: {"; ".join(bad)}') if bad else {}))


def _statements(text):
    part = ''
    for line in text.strip().splitlines():
        part += line + '\n'
        if sqlite3.complete_statement(part): yield part; part = ''


INSERT = dict(run_opened='runs', session_bound='sessions', task_added='tasks', edge_added='edges', attempt_started='attempts', evidence_added='evidence',
              wait_opened='waits', andon_opened='andon', compaction_owed='compactions', grant_recorded='grants', helper_noted='helpers', write_named='writes', criterion_added='criteria', verdict_given='verdicts',
              item_added='items', claim_added='claims', round_held='rounds', job_started='jobs', handed_over='handoffs', effect_intended='effects')
CHANGE = dict(run_status=('runs', ('id',)), session_handled=('sessions', ('session',)), session_moved=('sessions', ('session',)), task_status=('tasks', ('run', 'id')), attempt_changed=('attempts', ('run', 'task', 'no')),
              wait_closed=('waits', ('run', 'id')), andon_closed=('andon', ('run', 'id')), compaction_joined=('compactions', ('session', 'mark')), item_settled=('items', ('run', 'id')), claim_settled=('claims', ('run', 'id')),
              job_changed=('jobs', ('run', 'id')), effect_settled=('effects', ('run', 'id')), effect_reverted=('effects', ('run', 'id')), evidence_superseded=('evidence', ('run', 'task', 'no', 'path')), evidence_renewed=('evidence', ('run', 'task', 'no', 'path')), wait_probed=('waits', ('run', 'id')), grant_revoked=('grants', ('run', 'id')))


def apply(con, kind, d):
    """The only code that fills the tables."""
    if 'project_root' in d:
        d = dict(d)
        con.execute("insert or replace into meta values('root',?)", (d.pop('project_root'),))
    if kind == 'project_moved': return
    if kind == 'plan_promised':
        if not con.execute('select 1 from runs where id=?', (d['run'],)).fetchone(): raise Refused('No run for this plan')
        return  # The paths live in the event.
    if 'context' in d:
        d = dict(d)
        del d['context']
    if kind == 'answer_read':
        # Keep the reading in the event. The helper still serves only once.
        kind, d = 'helper_noted', {k: d[k] for k in ('run', 'id', 'purpose', 'reason', 'task', 'andon')}
    if kind in INSERT: con.execute(f'insert into {INSERT[kind]}({",".join(d)}) values({",".join("?" * len(d))})', tuple(d.values())); return
    if kind not in CHANGE: raise Refused('unknown event ' + kind)
    table, keys = CHANGE[kind]; new = [k for k in d if k not in keys]
    if 'status' in new:
        was = con.execute(f'select status from {table} where {" and ".join(k + "=?" for k in keys)}', [d[k] for k in keys]).fetchone()
        if was and not may_change(table, was[0], d['status']): raise Refused(f'{kind}: {table} do not go from {was[0]} to {d["status"]}')
    n = con.execute(f'update {table} set {",".join(k + "=?" for k in new)} where {" and ".join(k + "=?" for k in keys)}', [d[k] for k in new] + [d[k] for k in keys]).rowcount
    if n != 1: raise Refused(f'{kind}: no such record')
