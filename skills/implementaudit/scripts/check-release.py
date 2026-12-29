"""Looks before and after something goes out to others. It asks the host itself instead of believing a note about it. It only reads,
stores no login and gives no permission.

python -I -B -X utf8 <skill>/scripts/check-release.py COMMAND ..
  push ROOT BRANCH [--plan FILE]          what a push of this branch starts by itself. With --plan: the plan holds exactly this line
  ready STATE.json FILE ..                these exact files are accepted work of the run, and a REVIEW of exactly this work passed
  published OWNER/REPO TAG --commit ID --asset FILE ..   the tag, the commit and every file are public, byte for byte
  object URL (--is field=value .. | --exists-only)        an issue, pull request, release, label or milestone, read back: it is this one and has these values
  anchored FILE COMMIT [--repo DIR] [--paths FILE]       the evidence is about this commit, or no listed path has changed since
  message FILE STATE.json                 every claim in a commit text has a verified claim of the run behind it
  same A B                                two built packages hold the same files

--host NAME   another GitHub server than github.com
--gh          ask with the program gh, for what is not public. The login stays with gh
Exit 0: yes. 1: no, with every reason. 2: it cannot be told, never read this as yes.
"""
import argparse, fnmatch, hashlib, importlib.util, json, pathlib, re, subprocess, sys, types, urllib.error, urllib.parse, urllib.request, zipfile

SPEC = importlib.util.spec_from_file_location('check_document', pathlib.Path(__file__).resolve().parent / 'check-document.py'); document = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(document)
FULL = r'[0-9a-f]{40}'


class Unknown(Exception): """It cannot be told."""


def text(path):
    p = pathlib.Path(path)
    if p.is_symlink() or not p.is_file(): raise Unknown(f'{path} is no plain file')
    if p.stat().st_size > 50_000_000: raise Unknown(f'{path} is larger than 50 MB')
    return p.read_text(encoding='utf-8-sig')


def digest(raw): return hashlib.sha256(raw).hexdigest()


def once(pairs):
    out = dict(pairs)
    if len(out) != len(pairs): raise Unknown('a name comes twice in the answer')
    return out


# --- what a push starts by itself

class Yaml:
    """The small part of YAML that workflow files use. Everything else stops the check, because a skipped line could hide an effect."""
    def __init__(s, path):
        s.path, s.nodes = path, []
        for n, line in enumerate(text(path).splitlines(), 1):
            head = line[:len(line) - len(line.lstrip())]; body = s.bare(line)
            if '\t' in head: s.stop(n, 'a tab as indentation')
            if body and body != '---': s.nodes.append((len(head), body, n))
    def stop(s, n, why): raise Unknown(f'{s.path}:{n}: {why}. What this workflow does cannot be told')
    @staticmethod
    def bare(line):
        q = None
        for i, c in enumerate(line):
            if c in '\'"': q = None if q == c else q or c
            if c == '#' and not q and (not i or line[i - 1].isspace()): return line[:i].strip()
        return line.strip()
    def value(s, v, n):
        v = v.strip()
        if v[:1] in ('*', '&', '{') or re.match(r'!\S*\s|!!|!<|[|>][-+\d]*$', v): s.stop(n, f'"{v}" is not supported')
        return v[1:-1] if len(v) > 1 and v[0] == v[-1] and v[0] in '\'"' else v
    def pair(s, body):
        m = re.fullmatch(r'''(?:"([^"]*)"|'([^']*)'|([\w-]+))\s*:(?:\s+(.*)|)''', body); return m and (next(g for g in m.groups()[:3] if g is not None), m[4] or '')
    def below(s, nodes, i):
        out = []
        for x in nodes[i + 1:]:
            if x[0] < nodes[i][0] or x[0] == nodes[i][0] and (not x[1].startswith('- ') or nodes[i][1].startswith('- ')): break  # a list may stand right below its key
            out.append(x)
        return out
    def map(s, nodes):
        """{key: (value, lines below it, line number)} of one level."""
        out = {}; at = min((x[0] for x in nodes), default=0)
        for i, (indent, body, n) in enumerate(nodes):
            if indent != at or body.startswith('- ') and out and not list(out.values())[-1][0]: continue
            p = s.pair(body)
            if not p: s.stop(n, f'"{body}" is no "key: value"')
            if p[0] in out: s.stop(n, f'"{p[0]}" comes twice')
            out[p[0]] = (p[1], s.below(nodes, i), n)
        return out
    def list(s, entry):
        v, nodes, n = entry; v = v.strip()
        if v.startswith('[') != v.endswith(']'): s.stop(n, 'a list that is not closed')
        if v.startswith('['): return [s.value(x, n) for x in re.findall(r'''\s*("[^"]*"|'[^']*'|[^,]+)\s*(?:,|$)''', v[1:-1]) if x.strip()]
        if v: return [s.value(v, n)] if ',' not in v else s.stop(n, f'"{v}" is not supported')
        out = []; at = min((x[0] for x in nodes), default=0)
        for indent, body, k in nodes:
            if indent != at: continue
            if not (m := re.fullmatch(r'-\s+(.+)', body)): s.stop(k, f'"{body}" is no list')
            out.append(s.value(m[1], k))
        return out


def glob(p, y):
    """A branch filter as GitHub reads it: * stops at a slash and ** does not, ? and + repeat the sign before them, [] is one sign."""
    out = ''
    for x in re.findall(r'\*\*|\\.|\[[^\[\]]+\]|.', p):
        if x in '?+' and not out or x in '[]': y.stop(1, f'the branch filter "{p}" is not supported')
        out += {'**': '.*', '*': '[^/]*'}.get(x) or (x if x in '?+' or x[0] == '[' else re.escape(x[-1]))
    try: return re.compile(out)
    except re.error: y.stop(1, f'the branch filter "{p}" is not supported')


def fits(patterns, branch, y):
    hit = False
    for p in patterns:
        if glob(p.removeprefix('!'), y).fullmatch(branch): hit = not p.startswith('!')
    return hit


def starts(y, branch):
    top = y.map(y.nodes)
    if 'on' not in top: y.stop(1, 'there is no "on:"')
    v, nodes, n = top['on']
    if v: return 'push' in y.list(top['on'])
    if nodes and nodes[0][1].startswith('- '): return 'push' in y.list(top['on'])
    events = y.map(nodes)
    if 'push' not in events: return False
    v, nodes, n = events['push']
    if v not in ('', '{}', 'null', '~'): y.stop(n, f'"{v}" is not supported')
    f = y.map(nodes)
    if {'tags', 'tags-ignore'} & set(f) and not {'branches', 'branches-ignore'} & set(f): return False
    return not ('branches' in f and not fits(y.list(f['branches']), branch, y) or 'branches-ignore' in f and fits(y.list(f['branches-ignore']), branch, y))


def uses(y):
    """The actions that the steps call."""
    out = []; v, nodes, n = y.map(y.nodes).get('jobs', ('', [], 0))
    if v: y.stop(n, 'jobs on one line')
    for name, (v, nodes, n) in y.map(nodes).items():
        if v: y.stop(n, 'a job on one line')
        job = y.map(nodes)
        if 'uses' in job: y.stop(job['uses'][2], f'the job {name} calls another workflow, and its effects are not in this file')
        v, steps, n = job.get('steps', ('', [], 0))
        if v: y.stop(n, 'steps on one line')
        at = min((x[0] for x in steps), default=0); first = [i for i, x in enumerate(steps) if x[0] == at]
        for i, end in zip(first, first[1:] + [len(steps)]):
            indent, body, n = steps[i]
            if not body.startswith('-'): y.stop(n, f'"{body}" is no step')
            inner = body[1:].lstrip(); deep = indent + len(body) - len(inner)
            step = y.map([(deep, inner, n), *steps[i + 1:end]] if inner else steps[i + 1:end])
            if 'uses' in step: out.append(y.value(step['uses'][0], step['uses'][2]) or y.stop(n, 'an empty "uses"'))
    return out


def effects(root, branch):
    root = pathlib.Path(root).resolve(); d = root / '.github/workflows'; flows, out = [], set()
    if not root.is_dir(): raise Unknown(f'{root} is no folder')
    for p in (root / '.github', d):
        if p.is_symlink() or p.exists() and not p.is_dir(): raise Unknown(f'{p} is no plain folder')
    for p in sorted(d.iterdir()) if d.is_dir() else []:
        if p.suffix.lower() not in ('.yml', '.yaml'): continue
        y = Yaml(p)
        if not starts(y, branch): continue
        flows.append(name := p.relative_to(root).as_posix()); out.add('workflow-run:' + name)
        if any(u.lower().startswith('actions/deploy-pages@') for u in uses(y)): out.add('deployment:github-pages')
    back = (['deployments@pushed-sha'] if 'deployment:github-pages' in out else []) + (['workflow-runs@pushed-sha'] if flows else [])
    return out, f'automatic-effect-preflight: event: push | ref: {branch} | workflows: {",".join(flows) or "none"} | effects: {",".join(sorted(out)) or "none"} | post-state-readback: {",".join(back) or "trigger-read-only"} | excluded-outcomes: '


def c_push(a, bad):
    branch = a.branch.removeprefix('refs/heads/')
    if not branch: raise Unknown('no branch is named')
    out, line = effects(a.root, branch); print(line + '<what must not happen, or none>')
    if not a.plan: return
    got = [x for x in document.live(text(a.plan), bad) if x.startswith('automatic-effect-preflight:')]
    if len(got) != 1: return bad(f'the plan has {len(got)} lines "automatic-effect-preflight:", one is needed')
    flat = lambda v: ' | '.join(x.strip() for x in v.split('|')); mine, _, no = flat(got[0]).partition('excluded-outcomes:')
    if mine.strip() != flat(line).partition('excluded-outcomes:')[0].strip(): bad('the plan does not name exactly what the push starts: ' + got[0])
    no = no.strip().casefold()
    if not no: bad('excluded-outcomes: is empty')
    for word, what in (('deployment', 'deployment:'), (r'(no|without)[ -]+workflow[ -]+run', 'workflow-run:'), (r'(no|without)[ -]+automatic[ -]+effects?', '')):
        if re.search(word, no) and any(e.startswith(what) for e in out): bad('the plan excludes something that the push does start: ' + no)
    if {x.strip() for x in no.split(',')} & {e.casefold() for e in out}: bad('the plan excludes something that the push does start: ' + no)


# --- the run behind a release

def run_state(path):
    """The file only names the run. What counts is the database beside it, and both have to say the same."""
    p = pathlib.Path(path).absolute(); said = text(path)
    if p.name != 'state.json' or len(p.parts) < 6 or p.parents[1].name != 'runs' or p.parents[2].name != '.IMPLEMENTAUDIT': raise Unknown(f'{path} is no state.json of a run in its project')
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / 'engine'))
    import export, records, store
    try:
        s = store.Store(p.parents[3])
        try: s.verify(); now = json.loads(export.render(s, p.parent.name)[1]); work = records.pin(types.SimpleNamespace(s=s, id=p.parent.name), 'REVIEW')
        finally: s.close()
        said = json.loads(said, object_pairs_hook=once); head = ('events', 'last', 'at')  # these also move with other runs
        if {k: v for k, v in said.items() if k not in head} != {k: v for k, v in now.items() if k not in head}: raise Unknown(f'{path} is not what the database says. Write it again with run.py export and look what was changed')
        if not now['runs']: raise Unknown(f'the database knows no run {p.parent.name}')
        return dict(now, work=work)  # which version a review has to be about, by the engine's own count
    except (store.Broken, OSError, ValueError, AttributeError) as e: raise Unknown(f'the run behind {path} cannot be read: {e}')


def c_ready(a, bad):
    s = run_state(a.state); joined = {(x['task'], x['no']) for x in s['attempts'] if x['status'] == 'JOINED'}
    pin = s['work']
    old = {(x['task'], x['no'], x['path']) for x in s['evidence'] if x['superseded']}; have = {x['sha256'] for x in s['evidence'] if x['role'] == 'result' and (x['task'], x['no']) in joined and (x['task'], x['no'], x['path']) not in old}
    for f in a.file:
        p = pathlib.Path(f)
        if p.is_symlink() or not p.is_file(): raise Unknown(f'{f} is no plain file')
        if digest(p.read_bytes()) not in have: bad(f'{f}: this exact file is no accepted and joined work of the run')
    for t in s['tasks']:
        if t['required'] and t['status'] not in ('DONE', 'REPLACED') and not a.open_task.count(t['id']): bad(f'{t["id"]} is still {t["status"]}. A task that only comes after this step is named with --open-task')
    last = [x for x in s['rounds'] if x['kind'] == 'REVIEW' and x['pin'] == pin]
    if not last: bad(f'no REVIEW has looked at exactly this work (version {pin})')
    elif last[-1]['verdict'] != 'PASS': bad(f'the last REVIEW of exactly this work said {last[-1]["verdict"]}')


SUGGESTED = '## Suggested Commit Message When No Commit Authorized'


def c_message(a, bad):
    """One line says which verified claim the text rests on, or "none". Whether the words claim more than that is read by the reviewer."""
    raw = text(a.file); parts = re.split(rf'(?m)^{re.escape(SUGGESTED)}[ \t]*$', raw)
    if len(parts) > 2: return bad(f'"{SUGGESTED}" stands there {len(parts) - 1} times')
    if len(parts) == 2:  # a page that proposes a commit text: only what stands in the block goes with it
        m = re.match(r'(?ms)\s*^ {0,3}(`{3,}|~{3,})[^\n]*\n(.*?)^ {0,3}\1[ \t]*$(.*)', parts[1])
        if not m: return bad(f'under "{SUGGESTED}" no fenced block follows')
        if re.search(r'(?m)^ {0,3}(```|~~~)', re.split(r'(?m)^## ', m[3])[0]): return bad(f'under "{SUGGESTED}" stands more than one block')
        raw = m[2]
    marks = [x.strip() for x in re.findall(r'(?m)^Evidence anchor:(.*)$', raw)]
    if len(marks) != 1: return bad(f'the text has {len(marks)} lines "Evidence anchor: ..", exactly one is needed: claim:ID, or none')
    if marks[0] == 'none': return
    if not (x := re.fullmatch(r'claim:([\w.-]+)', marks[0])): return bad('an anchor is written "Evidence anchor: claim:ID" or "Evidence anchor: none": ' + marks[0])
    was = {y['id']: y['status'] for y in run_state(a.state)['claims']}.get(x[1])
    if was != 'VERIFIED': bad(f'claim {x[1]} is {(was or "unknown to the run").lower()}, not verified')


def git(repo, *a):
    r = subprocess.run(['git', '--no-replace-objects', '-C', str(repo), *a], capture_output=True)
    if r.returncode: raise Unknown('git: ' + r.stderr.decode(errors='replace').strip()[:300])
    return r.stdout


def c_anchored(a, bad):
    if not re.fullmatch(FULL, a.commit): return bad('the commit must be the full id of 40 signs')
    found = [m[1] for x in document.live(text(a.file), bad) for m in re.finditer(r'(?:^\s*(?:[-*]\s+)?\**Anchor:\**\s*`?|(?<![\w/.:@])@)([0-9a-f]{7,})\b', re.sub(r'\w+://\S*', '', x))]
    for x in found:
        if not re.fullmatch(FULL, x): bad(f'{x} is no full commit id')
    if bad: return
    if len(set(found)) != 1: return bad(f'the evidence names {len(set(found))} commits, exactly one is needed. Examples, quotations and links do not count')
    paths = [x.strip().replace('\\', '/') for x in text(a.paths).splitlines() if x.strip() and not x.lstrip().startswith('#')] if a.paths else []
    if a.paths and (not paths or any(p.startswith('/') or '..' in p.split('/') or p[1:2] == ':' for p in paths)): return bad('--paths names no path, or one outside the project')
    git(a.repo, 'cat-file', '-e', a.commit + '^{commit}')  # also where both ids are the same: a commit that is not here proves nothing
    if found[0] == a.commit: return
    if not a.paths: return bad(f'the evidence is about {found[0]}, not about {a.commit}: gather it again, or name the paths it depends on with --paths')
    git(a.repo, 'cat-file', '-e', found[0] + '^{commit}')
    changed = [x.decode('utf-8', 'surrogateescape') for x in git(a.repo, 'diff', '--no-renames', '--name-only', '-z', found[0], a.commit).split(b'\0') if x]
    if hit := [c for c in changed if any(c == p or fnmatch.fnmatchcase(c, p) or c.startswith(p.rstrip('/') + '/') for p in paths)]: bad('changed since the evidence was gathered: ' + ', '.join(hit[:20]))


# --- reading back from the host

class Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(s, req, fp, code, msg, headers, new):
        if not new.startswith('https://'): raise Unknown('the host sends us to an address without https')
        return super().redirect_request(req, fp, code, msg, headers, new)


def get(url, most=2_000_000):
    """One read without any login."""
    if not url.startswith('https://'): raise Unknown(f'{url} is not https')
    try:
        with urllib.request.build_opener(Safe).open(urllib.request.Request(url, headers={'User-Agent': 'check-release', 'Accept': 'application/vnd.github+json' if '/releases/download/' not in url else '*/*'}), timeout=60) as r: raw = r.read(most + 1)
    except urllib.error.HTTPError as e: raise Unknown(f'{url} answers {e.code}. It is not there, not public, or the host refuses for now')
    except (OSError, ValueError) as e: raise Unknown(f'{url} cannot be read: {e}')
    if len(raw) > most: raise Unknown(f'{url} is larger than expected')
    return raw


def no_number(x): raise ValueError(f'{x} is no number of JSON')


def api(a, path):
    if a.gh:
        r = subprocess.run(['gh', 'api', '--method', 'GET', '--hostname', a.host, path], capture_output=True, stdin=subprocess.DEVNULL, timeout=90)
        if r.returncode: raise Unknown(f'gh cannot read {path}: ' + r.stderr.decode(errors='replace').strip()[:200])
        raw = r.stdout
    else: raw = get((f'https://api.{a.host}/' if a.host == 'github.com' else f'https://{a.host}/api/v3/') + path)
    try: v = json.loads(raw.decode('utf-8'), object_pairs_hook=once, parse_constant=no_number)
    except ValueError as e: raise Unknown(f'{path}: the answer is no JSON: {e}')
    if not isinstance(v, dict): raise Unknown(f'{path}: the answer is no single object')
    return v


KIND = {'issues': ('issues', 'number', r'[1-9]\d*'), 'pull': ('pulls', 'number', r'[1-9]\d*'), 'milestone': ('milestones', 'number', r'[1-9]\d*'), 'labels': ('labels', 'name', r'[^/]+'), 'releases/tag': ('releases/tags', 'tag_name', r'.+')}
NAME = r'[A-Za-z0-9][\w.-]*'


def parts(url, host):
    """(owner/repo, kind, id) of the page of one object. Nothing may be added to the address."""
    m = re.fullmatch(rf'https://{re.escape(host)}/({NAME}/{NAME})/({"|".join(KIND)})/([^?#\s]+)', url, re.A)
    if not m or not re.fullmatch(KIND[m[2]][2], m[3], re.A): raise Unknown(f'{url} is not the plain address of an issue, pull request, release, label or milestone on {host}')
    return m[1], m[2], urllib.parse.unquote(m[3], errors='strict')


def home(a, repo): return (f'https://api.{a.host}/' if a.host == 'github.com' else f'https://{a.host}/api/v3/') + f'repos/{repo}'


def c_object(a, bad):
    repo, kind, ident = parts(a.url, a.host)
    if bool(a.values) == a.exists_only: raise Unknown('Use --is field=value or --exists-only for identity alone')
    if any('=' not in v or not v.partition('=')[0].strip() for v in a.values): raise Unknown('Use --is field=value')
    place, key, _ = KIND[kind]; v = api(a, f'repos/{repo}/{place}/{urllib.parse.quote(ident, safe="")}')
    if str(v.get(key)) != ident: bad(f'the host answered with {key} {v.get(key)}, not {ident}')
    if kind == 'labels': there = v.get('url', '').casefold() == f'{home(a, repo)}/labels/{urllib.parse.quote(ident, safe="")}'.casefold()
    else:
        try: r, k, i = parts(v.get('html_url', ''), a.host); there = (r.casefold(), k, i) == (repo.casefold(), kind, ident)
        except Unknown: there = False
        own = f'{home(a, repo)}/releases/{v.get("id")}' if kind == 'releases/tag' else f'{home(a, repo)}/{place}/{ident}'  # its own address and that of its repository, where the host gives them
        there = there and all(not v.get(f) or str(v[f]).casefold() == w.casefold() for f, w in (('url', own), ('repository_url', home(a, repo))))
    if not there: bad(f'the host answered with another object: {v.get("html_url") or v.get("url")}')
    for want in a.values:
        name, eq, value = want.partition('='); x = v
        if not eq: raise Unknown(f'--is {want}: write field=value')
        for step in name.split('.'):
            if not isinstance(x, dict) or step not in x: bad(f'the answer has no field {name}'); break
            x = x[step]
        else:
            if (x if isinstance(x, str) else json.dumps(x)) != value: bad(f'{name} is {json.dumps(x)[:200]}, not {value}')
    if not bad: print(f'{a.url}: ' + (', '.join(a.values) or 'is there'))


def c_published(a, bad):
    if not re.fullmatch(f'{NAME}/{NAME}', a.repository, re.A): raise Unknown('write the repository as OWNER/REPO')
    if not re.fullmatch(FULL, a.commit): return bad('the commit must be the full id of 40 signs')
    tag = urllib.parse.quote(a.tag, safe=''); x = api(a, f'repos/{a.repository}/git/ref/tags/{tag}')
    if x.get('ref') != f'refs/tags/{a.tag}': bad(f'the host answered with {x.get("ref")}')
    o = x['object']
    for _ in range(5):
        if o['type'] != 'tag': break
        o = api(a, f'repos/{a.repository}/git/tags/{o["sha"]}')['object']
    if (o['type'], o['sha']) != ('commit', a.commit): bad(f'the tag {a.tag} is {o["type"]} {o["sha"]}, not {a.commit}')
    r = api(a, f'repos/{a.repository}/releases/tags/{tag}'); page = f'https://{a.host}/{a.repository}/releases/'
    if r.get('tag_name') != a.tag or str(r.get('html_url')).casefold() != (page + 'tag/' + a.tag).casefold(): bad(f'the host answered with another release: {r.get("html_url")}')
    if r.get('url') and str(r['url']).casefold() != f'{home(a, a.repository)}/releases/{r.get("id")}'.casefold(): bad(f'the host answered with another release: {r["url"]}')
    if r.get('draft') is not False: bad('the release is a draft, nobody else sees it')
    there = {}
    for y in r.get('assets') or []:
        if y['name'] in there: bad(f'the release holds {y["name"]} twice')
        there[y['name']] = y
    mine = {pathlib.Path(f).name: f for f in a.asset}
    if len(mine) < len(a.asset): raise Unknown('two of the named files have the same name')
    for n in sorted(set(there) - set(mine)): bad(f'the release also holds {n}, which nobody named')
    for n, f in mine.items():
        p = pathlib.Path(f)
        if p.is_symlink() or not p.is_file(): raise Unknown(f'{f} is no plain file')
        raw = p.read_bytes(); y = there.get(n)
        if not y: bad(f'{n} is not in the release'); continue
        if y.get('state') != 'uploaded' or y.get('size') != len(raw): bad(f'{n}: the host has {y.get("size")} bytes ({y.get("state")}), the file {len(raw)}')
        elif y.get('digest') not in (None, 'sha256:' + digest(raw)): bad(f'{n}: the host names {y["digest"]}, the file is sha256:{digest(raw)}')
        elif get(f'{page}download/{tag}/{urllib.parse.quote(n)}', len(raw)) != raw: bad(f'{n}: what everybody can load is not this file')
        else: print(f'{n}: public, {len(raw)} bytes, sha256 {digest(raw)}')


def c_same(a, bad):
    def look(f):
        try:
            with zipfile.ZipFile(f) as z:
                if len(set(z.namelist())) != len(z.namelist()): raise Unknown(f'{f} holds a name twice')
                return {i.filename: (i.external_attr >> 16, digest(z.read(i))) for i in z.infolist()}
        except (OSError, zipfile.BadZipFile) as e: raise Unknown(f'{f}: {e}')
    x, y = look(a.a), look(a.b)
    for n in sorted(set(x) | set(y)):
        if x.get(n) != y.get(n): bad(f'{n} ' + ('is only in ' + (a.a if n in x else a.b) if (n in x) != (n in y) else 'differs'))


def main(argv=None):
    for f in (sys.stdout, sys.stderr): f.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False); sub = p.add_subparsers(dest='cmd', required=True)
    def add(name, *plain, **more):
        q = sub.add_parser(name, allow_abbrev=False)
        for x in plain: q.add_argument(x)
        for k, v in more.items(): q.add_argument(*((k,) if k == 'file' else ('--' + k.replace('_', '-'),)), **v)
        return q
    host = dict(host=dict(default='github.com'), gh=dict(action='store_true'))
    add('push', 'root', 'branch', plan={}); add('ready', 'state', file=dict(nargs='+'), open_task=dict(action='append', default=[])); add('message', 'file', 'state'); add('same', 'a', 'b'); add('anchored', 'file', 'commit', repo=dict(default='.'), paths={})
    add('published', 'repository', 'tag', commit=dict(required=True), asset=dict(action='append', required=True), **host); add('object', 'url', exists_only=dict(action='store_true'), **{'is': dict(action='append', default=[], dest='values')}, **host)
    a = p.parse_args(argv); bad = document.Faults()
    try: globals()['c_' + a.cmd](a, bad)
    except (Unknown, OSError, KeyError, TypeError, UnicodeError, subprocess.TimeoutExpired) as e: print(f'CANNOT BE TOLD: {type(e).__name__ + ": " if not isinstance(e, Unknown) else ""}{e}', file=sys.stderr); return 2
    for x in bad: print('NO:', x, file=sys.stderr)
    if not bad: print(f'{a.cmd} ok')
    return bool(bad)


if __name__ == '__main__': sys.exit(main())
