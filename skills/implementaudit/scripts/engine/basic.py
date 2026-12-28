"""Small checks that every command uses."""
import datetime, hashlib, os, pathlib, re
from store import Refused, is_link

EMPTY = set('tbd todo na none nil pending unknown evidence xxx fixme placeholder later reason detail test asdf same'.split()) | {'n a', 'not run', 'to do', 'good place to pause', 'long session', 'needs more time', 'taking a break'}


def text(v, name):
    bare = ' '.join(re.findall(r'\w+', (v or '').casefold()))
    if len(bare.replace(' ', '')) < 2 or bare in EMPTY or re.fullmatch(r'\s*<[^>]*>\s*', v): raise Refused(f'{name}: "{v}" says nothing that can be checked')
    return v.strip()


def ident(v):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', v or ''): raise Refused(f'"{v}" is not a usable id: letters, digits, dot, dash')
    return v


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def member(root, name):
    """A real, filled file inside the project. No part of the way to it may be a link."""
    root = root.resolve(); p = pathlib.Path(os.path.abspath(root / name))
    if not p.is_relative_to(root) or p == root: raise Refused(f'{name} is outside the project')
    for q in (p, *p.parents):
        if q == root: break
        if is_link(q): raise Refused(f'{name}: {q.name} is a link, name the real file')
    if not p.is_file(): raise Refused(f'evidence file {name} does not exist')
    if not p.read_bytes().strip(): raise Refused(f'evidence file {name} is empty')
    return p


def when(v, name):
    """A real time with a zone, as UTC text that sorts."""
    try:
        t = datetime.datetime.fromisoformat((v or '').replace('Z', '+00:00'))
        if t.tzinfo is None: raise ValueError
    except ValueError: raise Refused(f'{name}: "{v}" is not a time like 2026-12-31T18:00:00Z') from None
    return t.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def now(): return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def names(word, body):
    """The id stands in the text as a word of its own."""
    return re.search(rf'(?<![\w.-]){re.escape(word)}(?![\w-]|\.\w)', body, re.I)
