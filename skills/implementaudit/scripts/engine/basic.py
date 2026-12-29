"""Small checks that every command uses."""
import datetime, hashlib, os, pathlib, re, stat, unicodedata
from store import Refused, is_link

EMPTY = {'tbd', 'todo', 'to do', 'continue', 'fixme', 'xxx', 'placeholder', 'none', 'nil', 'na', 'n a'}  # marks of a field nobody filled in, as the whole value. Whether a real sentence says enough is for a reader


VERDICTS = ('PASS', 'FAIL', 'NONVERDICT')
END = r'[ \t\u00a0]*(?:[\r\n]|$|[\u2013\u2014])|[.:!\u3002\uff1a\uff01]'  # what may follow a yes: the end of the line, a dash, a full stop, a colon, an exclamation mark


def first(answer, words=VERDICTS):
    """The closed part of an answer: its first word. The one place that turns an answer into a closed value. No program reads what comes behind it.
    A yes counts in capitals only, and only when the line ends there or one of the marks in END follows: "PASS, FAIL or NONVERDICT? FAIL" is no yes. A no counts however it is written (c30). '' is an answer that nobody can read: it is neither, and Run.unread holds the check."""
    m = re.match(r'[\s*_`#>]*([A-Za-z]+)([*_`]*)(.?)', answer or '', re.S)
    if not m: return ''
    w, mark, x = m[1], m[2], m[3]
    if w.upper() in words and w.upper() not in ('PASS', 'UNFOUNDED'): return w.upper() if x not in ('/', '|', '-', '\\') and (mark or x in ('', '\t', '\n', '\r') or unicodedata.category(x)[0] in 'PSZ') and not (mark[:1] == '_' and x.isalnum()) else ''
    return w if w in words and re.match(END, answer[m.end(2):]) else ''


def text(v, name):
    bare = ' '.join(re.findall(r'\w+', (v or '').casefold()))
    if len(bare.replace(' ', '')) < 2 or bare in EMPTY or re.fullmatch(r'\s*<[^>]*>\s*', v): raise Refused(f'{name}: "{v}" says nothing that can be checked')
    return safe(v, name).strip()


def safe(v, name):
    if len(v) > 20000: raise Refused(f'{name}: longer than 20000 characters. Put it into a file and name the file')
    if re.search(r'[\x00-\x08\x0b-\x1f\x7f\ud800-\udfff]', v.replace('\r\n', '\n')): raise Refused(f'{name}: holds control characters or broken text')
    return v


def ident(v):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', v or ''): raise Refused(f'"{v}" is not a usable id: letters, digits, dot, dash')
    return v


def ordinary(p, name=None):
    """Only a plain file with one name can be proof: no folder, pipe or device, no second name through which it changes unseen."""
    i = os.lstat(p); name = name or p.name
    if not stat.S_ISREG(i.st_mode): raise Refused(f'{name} is no ordinary file')
    if i.st_nlink > 1: raise Refused(f'{name} has a second name (hard link), copy it')


def sha(p):
    """Whole content, in pieces. Refused if the file changes or is replaced meanwhile."""
    mark = lambda i: (i.st_ino, i.st_size, i.st_mtime_ns); h = hashlib.sha256()
    if not stat.S_ISREG(os.stat(p).st_mode): raise Refused(f'{p.name} is no ordinary file')
    with open(p, 'rb') as f:
        was = mark(os.fstat(f.fileno()))
        while part := f.read(1 << 20): h.update(part)
        now_ = mark(os.fstat(f.fileno()))
    if was != now_ or mark(os.stat(p)) != was: raise Refused(f'{p.name} changed while it was read, try again when nobody writes to it')
    return h.hexdigest()


SKIP = {'.git', '.IMPLEMENTAUDIT', '__pycache__'}


def now_at(p):
    """What lies at a path, in one word that changes when it changes. Links are named, not followed; a pipe or device is never opened."""
    if not os.path.lexists(p): return 'ABSENT'
    if is_link(p): return 'link ' + os.readlink(p)
    return sha(p) if p.is_file() else 'folder' if p.is_dir() else 'special'


def unread(e): raise Refused(f'{e.filename} cannot be read, so nobody can say what is in it')


def tree(p):
    """One digest for all names and contents below a folder, hidden files too."""
    h, n = hashlib.sha256(), 0
    for d, sub, files in os.walk(p, onerror=unread):
        sub[:] = sorted(x for x in sub if x not in SKIP and not is_link(os.path.join(d, x)))
        for f in sorted(os.listdir(d)):
            q = pathlib.Path(d, f)
            if f in SKIP or q.is_dir() and not is_link(q): continue
            n += 1
            if n > 20000: raise Refused(f'{p.name} holds more than 20000 files, name a smaller folder in the check')
            h.update(f'{q.relative_to(p).as_posix()}\0{now_at(q)}\n'.encode('utf-8', 'surrogatepass'))
        h.update(('\0'.join(sub) + '\n').encode('utf-8', 'surrogatepass'))
    return h.hexdigest()


def digest(root, k):
    """What a watched path holds now: a folder ends with a slash, ABSENT is an answer too."""
    p = root / k; d = tree(p) if k.endswith('/') and p.is_dir() else 'folder ' + tree(p) if p.is_dir() else sha(p) if p.is_file() else now_at(p)
    return hashlib.sha256(f'link {p.resolve()} {d}'.encode('utf-8', 'surrogatepass')).hexdigest() if linked(root, p) else d  # the same bytes behind a link are not the same file


def linked(root, p):
    return any(is_link(q) for q in (p, *p.parents) if q != root and q.is_relative_to(root))


def one_name(p):
    """Windows opens one file under several names. Only its plain name is taken."""
    for x in re.split(r'[\\/]', str(p)) if os.name == 'nt' else ():
        if ':' in x or x not in ('.', '..') and x != x.rstrip('. ') or re.search(r'~\d', x) or re.match(r'(con|prn|aux|nul|com\d|lpt\d)(\.|$)', x, re.I): raise Refused(f'{p}: "{x}" is no plain file name on Windows')


def member(root, name):
    """A real, filled file inside the project. No part of the way to it may be a link."""
    if '..' in pathlib.PurePath(name).parts:
        raise Refused(f'{name}: parent steps may lead outside the project. Give the evidence path from the root without ..')
    root = root.resolve(); p = pathlib.Path(os.path.abspath(root / name))
    if not p.is_relative_to(root) or p == root: raise Refused(f'{name} is outside the project')
    if os.name == 'nt' and ':' in str(p.relative_to(root)): raise Refused(f'{name} is no plain file name')
    for q in (p, *p.parents):
        if q == root: break
        if is_link(q): raise Refused(f'{name}: {q.name} is a link, name the real file')
    if not os.path.lexists(p): raise Refused(f'evidence file {name} does not exist')
    p = p.resolve()  # the long name, spelled as it is on the disk
    if '.implementaudit' in str(p.relative_to(root)).casefold().replace('\\', '/').split('/'): raise Refused(f'{name} belongs to the records of a run, it is no evidence')
    ordinary(p, name)
    with open(p, 'rb') as f: filled = any(part.strip() for part in iter(lambda: f.read(1 << 20), b''))
    if not filled: raise Refused(f'evidence file {name} is empty')
    return p


def when(v, name):
    """A real time with a zone, as UTC text that sorts."""
    try:
        t = datetime.datetime.fromisoformat((v or '').replace('Z', '+00:00'))
        if t.tzinfo is None: raise ValueError
    except ValueError: raise Refused(f'{name}: "{v}" is not a time like 2026-12-31T18:00:00Z') from None
    return t.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def whole(least):
    """A plain whole number on the command line."""
    def number(v):
        if not re.fullmatch(r'\d{1,9}', v, re.A) or int(v) < least: raise ValueError
        return int(v)
    return number


def now(): return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def is_model(asked, shown):
    """Whole parts of the name, and behind it only numbers: opus is claude-opus-5-6, small-1 is not small-10, gpt-5.4 is not gpt-5.4-mini."""
    return all(re.search(rf'(?<![a-z0-9]){re.escape(asked)}(?:[-.@:]v?\d+)*(?:\[\w+\])?$', x, re.I) for x in shown.split(', '))


def names(word, body):
    """The id stands in the text as a word of its own."""
    return re.search(rf'(?<![\w.-]){re.escape(word)}(?![\w-]|\.\w)', body, re.I)
