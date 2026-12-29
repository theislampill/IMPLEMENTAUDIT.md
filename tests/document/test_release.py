"""check-release.py: what a push starts, whether the exact work was reviewed, and what the host really holds. The host is played here, one look at the real one stands in the release report."""
import contextlib, functools, hashlib, importlib.util, io, json, os, pathlib, subprocess, sys, zipfile
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'tests/engine'))
import flow
TOOL = ROOT / 'skills/implementaudit/scripts/check-release.py'


def tool(answers=None):
    """A copy of the program of its own for each case. answers: {address: bytes or object}, everything else is not there."""
    spec = importlib.util.spec_from_file_location('check_release', TOOL); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.asked = []
    def get(url, most=0):
        m.asked.append(url)
        if url not in (answers or {}): raise m.Unknown(f'{url} answers 404')
        v = answers[url]; return v if isinstance(v, bytes) else json.dumps(v).encode()
    m.get = get; return m


def ask(m, *a):
    """(exit code, everything it said). The commands are called directly, so that the cases can run at the same time."""
    bad = m.document.Faults(); say = []; m.print = lambda *x, **k: say.append(' '.join(map(str, x))); m.sys = type('S', (), dict(path=sys.path, stdout=io.TextIOWrapper(io.BytesIO()), stderr=io.TextIOWrapper(io.BytesIO())))
    return m.main([str(x) for x in a]), '\n'.join(say)


def yes(m, *a): c, t = ask(m, *a); assert c == 0, (c, t); return t
def no(want, m, *a): c, t = ask(m, *a); assert c == 1 and want in t, (c, t)
def cannot(want, m, *a): c, t = ask(m, *a); assert c == 2 and want in t, (c, t)


FLOW = 'name: x\non:\n  push:\n    branches: [main, "release/**"]\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - name: go\n        uses: "actions/deploy-pages@v4"\n'


def c01_push(b):
    """a push names every workflow it starts and a deployment by its effect; branch and tag filters count, words inside a step do not"""
    m = tool(); d = b / '.github/workflows'; assert 'effects: none' in yes(m, 'push', b, 'main'); d.mkdir(parents=True); f = d / 'x.yml'
    def eff(t, branch='main'): f.write_text(t); return yes(m, 'push', b, branch).split('effects: ')[1].split(' |')[0]
    both = 'deployment:github-pages,workflow-run:.github/workflows/x.yml'; run = 'workflow-run:.github/workflows/x.yml'
    assert eff(FLOW) == both and eff(FLOW, 'refs/heads/release/1/x') == both and eff(FLOW, 'other') == 'none'
    for pat, name, hit in (('release/*', 'release/v1/hotfix', 0), ('release/*', 'release/v1', 1), ('release/**', 'release/v1/hotfix', 1), ('*', 'a/b', 0), ('**', 'a/b', 1), ('v[12].[0-9]+', 'v1.25', 1), ('v[12].[0-9]+', 'v3.2', 0), ('mains?', 'main', 1), ('mains?', 'mainx', 0), ('a.b', 'axb', 0)):
        for key, want in (('branches', hit), ('branches-ignore', not hit)): assert eff(FLOW.replace('branches: [main, "release/**"]', f'{key}: ["{pat}"]'), name) == (both if want else 'none'), (key, pat, name)
    for on in ('on: push', 'on: [pull_request, push]', "'on':\n  push:", 'on:\n- push', 'on:\n  - push', 'on:\n  push: {}', 'on:\n  push:\n    branches:\n    - main', 'on:\n  push:\n    branches-ignore: [dev]', "on:\n  push:\n    branches: ['**', '!dev']", 'on:\n  push:\n    tags: [v1]\n    branches: [main] # both'): assert eff(on + '\njobs:\n  a:\n    steps:\n    - run: echo "uses: actions/deploy-pages@v4"\n') == run, on
    for on in ('on: workflow_dispatch', 'on:\n  workflow_call:\n    inputs:\n      push:\n        type: string', 'on:\n  push:\n    tags: [v1]', 'on:\n  push:\n    branches-ignore: [main]', "on:\n  push:\n    branches: ['**', '!main']"): assert eff(on + '\njobs:\n  a:\n    steps:\n    - run: x\n') == 'none', on
    assert eff('on: push\njobs:\n  a:\n    steps:\n    - run: |\n        uses: actions/deploy-pages@v4\n        odd line\n    - uses: actions/checkout@v4 # deploy-pages\n') == run


def c02_unclear(b):
    """what cannot be read for certain is never taken as no effect: another workflow called by a job, aliases, tags, text blocks, tabs, double keys, links"""
    m = tool(); d = b / '.github/workflows'; d.mkdir(parents=True); f = d / 'x.yml'
    for t, w in ((FLOW.replace('    runs-on: ubuntu-latest\n    steps:', '    uses: ./.github/workflows/y.yml\n    needs:'), 'calls another workflow'), (FLOW.replace('[main, "release/**"]', '*names'), 'not supported'), (FLOW.replace('[main, "release/**"]', '[*names]'), 'not supported'), (FLOW.replace('release/**', 'v[1'), 'not supported'), (FLOW.replace('release/**', '+x'), 'not supported'), (FLOW.replace('[main, "release/**"]', '!!str main'), 'not supported'), (FLOW.replace('[main, "release/**"]', '>-\n      main'), 'not supported'), (FLOW.replace('[main, ', '[main, ').replace('"]', '"'), 'not closed'),
                 (FLOW.replace('"actions/deploy-pages@v4"', '*pages'), 'not supported'), (FLOW.replace('  push:', '  push: main, dev'), 'not supported'), (FLOW.replace('  push:', '\tpush:'), 'tab'), (FLOW + '  a:\n    steps:\n', 'comes twice'), (FLOW.replace('on:\n', 'when:\n'), 'no "on:"'), ('on: {push: {}}\n', 'not supported'), ('on: push\njobs: {a: {}}\n', 'one line'), ('on: push\njobs:\n  a:\n    steps: [{uses: x}]\n', 'one line')): f.write_text(t); cannot(w, m, 'push', b, 'main')
    f.unlink(); f.mkdir(); cannot('plain file', m, 'push', b, 'main'); f.rmdir()
    if os.name != 'nt': f.symlink_to(b / 'gone.yml'); cannot('plain file', m, 'push', b, 'main'); f.unlink(); d.rmdir(); (b / 'out').mkdir(); d.symlink_to(b / 'out'); cannot('plain folder', m, 'push', b, 'main')


def c03_plan(b):
    """the plan of a push holds exactly what the push starts, and excludes none of it; an example of the line does not count"""
    m = tool(); d = b / '.github/workflows'; d.mkdir(parents=True); (d / 'x.yml').write_text(FLOW); p = b / 'plan.md'; line = yes(m, 'push', b, 'main').split('<what')[0]
    def plan(t): p.write_text(t); return m, 'push', b, 'main', '--plan', p
    yes(*plan('# Plan\n' + line + 'none\n'))
    for t in ('# Plan\n', '```\n' + line + 'none\n```\n', '> ' + line + 'none\n', line + 'none\n' + line + 'none\n'): no('one is needed', *plan(t))
    no('is empty', *plan(line + '\n')); no('exactly', *plan(line.replace('deployment:github-pages,', '') + 'none')); no('exactly', *plan(line.replace('ref: main', 'ref: dev') + 'none'))
    for x in ('no workflow run', 'without automatic effects', 'deployment', 'x, deployment:github-pages'): no('excludes something', *plan(line + x))


def c04_ready(b):
    """a package goes out only when these exact bytes are joined work and the last REVIEW of exactly this work passed"""
    e = flow.P(b, 'ready'); e.open(); e.task('T1'); e.finish('T1', 'a1'); s = json.loads((e.cwd / '.IMPLEMENTAUDIT/runs/R1/state.json').read_text(encoding='utf-8')); row = next(x for x in s['evidence'] if x['role'] == 'result'); f = b / 'pkg'; f.write_bytes((e.cwd / row['path']).read_bytes()); st = b / 'state.json'; m = tool()
    def go(**k): m.run_state = lambda _: dict(s, work=pin, **k); return m, 'ready', st, f
    pin = 'a' * 12
    ok = dict(kind='REVIEW', pin=pin, verdict='PASS'); no('no REVIEW', *go()); yes(*go(rounds=[ok])); no('said FAIL', *go(rounds=[ok, dict(ok, verdict='FAIL')])); no('no REVIEW', *go(rounds=[dict(ok, pin='0' * 12), dict(ok, kind='PLAN')]))
    no('still OPEN', *go(rounds=[ok], tasks=s['tasks'] + [dict(s['tasks'][0], id='T2', status='OPEN')])); yes(*go(rounds=[ok], tasks=s['tasks'] + [dict(s['tasks'][0], id='T2', status='OPEN')]), '--open-task', 'T2')
    chk = next((x for x in s['evidence'] if x['role'] == 'result'), None); no('no accepted', *go(rounds=[ok], evidence=[dict(x, role='check') if x is chk else x for x in s['evidence']]))  # what only checked the work is no delivery
    f.write_text('other'); no('no accepted', *go(rounds=[ok]))
    # the real thing: what counts is the database, a copy written by hand is not believed
    m = tool(); real = e.cwd / '.IMPLEMENTAUDIT/runs/R1/state.json'; f.write_bytes((e.cwd / row['path']).read_bytes()); no('no REVIEW', m, 'ready', real, f); e.review('v1', kind='REVIEW'); e.ok('round', 'REVIEW', '--by', 'v1'); yes(m, 'ready', real, f); good = real.read_text(encoding='utf-8')
    st.write_text(good, encoding='utf-8'); cannot('no state.json', m, 'ready', st, f); real.write_text(good.replace('v1', 'v2'), encoding='utf-8'); cannot('not what the database says', m, 'ready', real, f); real.write_text('{}'); (b / 'msg').write_text('Fix\n\nEvidence anchor: claim:C1\n'); cannot('not what the database says', m, 'message', b / 'msg', real)
    e.ok('export'); yes(m, 'ready', real, f); e.db.write_bytes(b'nonsense' * 500); cannot('cannot be read', m, 'ready', real, f)


def c10_whole_tree(b):
    """the census of changes is about the whole project, also when it is asked from a folder inside it"""
    import runpy; root = pathlib.Path(__file__).resolve().parents[2]; bash = runpy.run_path(str(root / 'scripts/run-tests.py'))['bash'](); sh = lambda w, *a: subprocess.run(a, cwd=w, check=True, capture_output=True, text=True).stdout
    g = lambda *a: sh(b, 'git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a); g('init', '-q'); g('commit', '-q', '--allow-empty', '-m', 'x'); one = g('rev-parse', 'HEAD').strip(); (b / 'part').mkdir(); (b / 'out.txt').write_text('OUT\n'); (b / 'part/in.txt').write_text('IN\n')
    for w in (b, b / 'part'):
        for c, want in (('changed-files', ['out.txt', 'part/in.txt']), ('added-lines', ['OUT', 'IN'])): got = sh(w, bash, (root / 'skills/implementaudit/scripts/repo-state.sh').as_posix(), c, one).split(); assert got == want, (w.name, c, got)


def c05_message(b):
    """a commit text says in one line which verified claim it rests on, or none; no word of the text decides anything, in no language"""
    m = tool(); f, st = b / 'msg', b / 'state.json'; m.run_state = lambda _: dict(claims=[dict(id='C1', status='VERIFIED'), dict(id='C2', status='OPEN')]); H = '## Suggested Commit Message When No Commit Authorized\n\n'
    def go(t): f.write_text(t, encoding='utf-8'); return m, 'message', f, st
    for w in ('Tests pass', 'Alle Tests bestanden', 'Words only', '12 files', 'テスト合格'):
        for x in (' claim:C1', ' claim:C1 ', '  claim:C1', ' none'): yes(*go(f'{w}\n\nEvidence anchor:{x}\nCo-Authored-By: Opus 5 <x@y>\n'))
        no('has 0 lines', *go(w + '\n')); no('has 2 lines', *go(f'{w}\n\nEvidence anchor: claim:C1\nEvidence anchor: claim:C1\n'))
    no('not verified', *go('Fixed\n\nEvidence anchor: claim:C2\n')); no('unknown to the run', *go('Fixed\n\nEvidence anchor: claim:C9\n')); no('is written', *go('Fixed\n\nEvidence anchor: C1\n'))
    B = '```\nFix\n\nEvidence anchor: claim:C1\n```\n'; yes(*go('# Report\n' + H + B + '\n## Next\n```\nother\n```\n')); yes(*go(H + '~~~text\nFix\n## part\nEvidence anchor: none\n~~~\n'))
    no('has 0 lines', *go('Evidence anchor: claim:C1\n' + H + '```\nFix 2 files\n```\n')); no('no fenced block', *go(H + 'Fix\n' + B)); no('more than one block', *go(H + B + B)); no('2 times', *go(H + B + H + B))


def c06_anchored(b):
    """evidence is about one full commit; examples, quotations, numbered examples and links are no anchor; after a change it holds only when none of its paths changed, a rename counts"""
    g = lambda *a: subprocess.run(['git', '-C', str(b), '-c', 'user.name=t', '-c', 'user.email=t@t', *a], check=True, capture_output=True, text=True).stdout.strip(); g('init', '-q'); (b / 'src').mkdir(); (b / 'src/a').write_text('1' * 200); (b / 'doc').write_text('1'); (b / 'foo[1].py').write_text('1'); g('add', '.'); g('commit', '-qm', 'x'); one = g('rev-parse', 'HEAD'); (b / 'doc').write_text('2'); (b / 'foo[1].py').write_text('2'); g('commit', '-qam', 'y'); two = g('rev-parse', 'HEAD'); g('mv', 'src/a', 'b'); g('commit', '-qm', 'z'); three = g('rev-parse', 'HEAD')
    m = tool(); f, p = b / 'e.md', b / 'paths'; p.write_text('# mine\nsrc\n')
    def go(t, c=one, *k): f.write_text(t); return m, 'anchored', f, c, '--repo', b, *k
    cannot('git:', *go('Anchor: ' + 'd' * 40, 'd' * 40))
    for t in (f'Anchor: {one}\n', f'- Anchor: `{one}`\n', f'checked at @{one} twice, @{one}\n'): yes(*go(t))
    for t in (f'```\nAnchor: {one}\n```\n', f'1. ```\n   Anchor: {one}\n   ```\n', f'> Anchor: {one}\n', f'<!-- Anchor: {one} -->\n', f'see https://x.org/@{one}\n', f'x@{one}\n', 'nothing\n', f'Anchor: {one}\nAnchor: {two}\n'): no('exactly one is needed', *go(t))
    no('full commit', *go(f'Anchor: {one[:12]}\n')); no('full commit', *go(f'Anchor: {one}ab\n')); no('full id', *go(f'Anchor: {one}\n', one[:12])); no('gather it again', *go(f'Anchor: {one}\n', two)); (b / 'odd').write_text('../outside\n'); no('outside the project', *go(f'Anchor: {one}\n', one, '--paths', b / 'odd')); yes(*go(f'Anchor: {one}\n', two, '--paths', p)); no('src/a', *go(f'Anchor: {one}\n', three, '--paths', p)); cannot('git', *go(f'Anchor: {one}\n', 'a' * 40, '--paths', p)); p.write_text('foo[1].py\n'); no('foo[1].py', *go(f'Anchor: {one}\n', two, '--paths', p)); p.write_text('../x\n'); no('outside', *go(f'Anchor: {one}\n', two, '--paths', p))


API = 'https://api.github.com/repos/o/r/'; WEB = 'https://github.com/o/r/'


def c07_object(b):
    """an issue, pull request, release, label or milestone is read from the host itself; another object, a missing field or another value is a no, an odd address cannot be told"""
    base = dict(number=7, html_url=WEB + 'issues/7', state='closed', user=dict(login='x'), locked=False, body=None); run = lambda v, *k, u='issues/7', a='issues/7': (tool({API + a: v}), 'object', WEB + u, *(k or ('--exists-only',)))
    missing = tool({API + 'issues/7': base})
    cannot('--is', missing, 'object', WEB + 'issues/7')
    assert not missing.asked
    yes(*run(base, '--is', 'state=closed', '--is', 'user.login=x', '--is', 'locked=false', '--is', 'body=null')); yes(*run(dict(base, html_url='https://github.com/O/R/issues/7')))
    for v, w in ((dict(base, number=8), 'number 8'), (dict(base, html_url=WEB + 'issues/8'), 'another object'), (dict(base, html_url=WEB + 'pull/7'), 'another object'), (dict(base, html_url='https://github.com/o/q/issues/7'), 'another object'), (dict(base, html_url='https://evil.com/o/r/issues/7'), 'another object'), ({k: v for k, v in base.items() if k != 'html_url'}, 'another object'), ({k: v for k, v in base.items() if k != 'number'}, 'number None')): no(w, *run(v))
    for x in (':0', ':', ':443', '/x', '?a=1', '#c'): no('another object', *run(dict(base, html_url=WEB.replace('.com', '.com' + x if x[0] == ':' else '.com') + 'issues/7' + ('' if x[0] == ':' else x))))
    yes(*run(dict(base, url=API + 'issues/7', repository_url=API[:-1]))); no('another object', *run(dict(base, repository_url='https://api.github.com/repos/o/q'))); no('another object', *run(dict(base, url='https://api.github.com/repos/o/q/issues/7'))); no('another object', *run(dict(base, url=API + 'issues/8')))
    R = dict(tag_name='v1', html_url=WEB + 'releases/tag/v1', id=5); at = dict(u='releases/tag/v1', a='releases/tags/v1'); yes(*run(dict(R, url=API + 'releases/5'), **at)); no('another object', *run(dict(R, url=API + 'releases/6'), **at))
    no('state is "closed"', *run(base, '--is', 'state=open')); no('no field', *run(base, '--is', 'merged=true')); no('locked is false', *run(base, '--is', 'locked=False'))
    yes(*run(dict(number=9, html_url=WEB + 'pull/9', merged=True), '--is', 'merged=true', u='pull/9', a='pulls/9')); yes(*run(dict(name='a/b', url=API + 'labels/a%2Fb'), u='labels/a%2Fb', a='labels/a%2Fb')); yes(*run(dict(tag_name='v1', html_url=WEB + 'releases/tag/v1'), u='releases/tag/v1', a='releases/tags/v1'))
    for u in ('http://github.com/o/r/issues/7', 'https://x@github.com/o/r/issues/7', 'https://github.com:443/o/r/issues/7', WEB + 'issues/7?x', WEB + 'issues/7#c', WEB + 'issues/7/', WEB + 'issues/07', WEB + 'wiki/7', 'https://ghe.x/o/r/issues/7', 'https://github.com/o/r/../q/issues/7'): cannot('plain address', tool(), 'object', u)
    yes(tool({'https://ghe.x/api/v3/repos/o/r/issues/7': dict(base, html_url='https://ghe.x/o/r/issues/7')}), 'object', 'https://ghe.x/o/r/issues/7', '--host', 'ghe.x', '--exists-only'); cannot('404', tool(), 'object', WEB + 'issues/7', '--exists-only'); cannot('comes twice', tool({API + 'issues/7': b'{"number":7,"number":8}'}), 'object', WEB + 'issues/7', '--exists-only'); cannot('single object', tool({API + 'issues/7': []}), 'object', WEB + 'issues/7', '--exists-only')
    spec = importlib.util.spec_from_file_location('real', TOOL); real = importlib.util.module_from_spec(spec); spec.loader.exec_module(real)
    for u in ('http://localhost/', 'file:///etc/passwd'):
        try: real.get(u); assert 0
        except real.Unknown as e: assert 'not https' in str(e)


def c08_published(b):
    """a release is out when tag, commit, state and every file are the ones meant, and everybody can load the same bytes"""
    c = 'a' * 40; raw = b'package'; f = b / 'p.zip'; f.write_bytes(raw); asset = dict(name='p.zip', size=7, state='uploaded', digest='sha256:' + hashlib.sha256(raw).hexdigest()); rel = dict(tag_name='v1', html_url=WEB + 'releases/tag/v1', draft=False, assets=[asset])
    host = {API + 'git/ref/tags/v1': dict(ref='refs/tags/v1', object=dict(type='tag', sha='b' * 40)), API + 'git/tags/' + 'b' * 40: dict(object=dict(type='commit', sha=c)), API + 'releases/tags/v1': rel, WEB + 'releases/download/v1/p.zip': raw}; go = lambda more={}, commit=c: (tool({**host, **more}), 'published', 'o/r', 'v1', '--commit', commit, '--asset', f); r = lambda **k: {API + 'releases/tags/v1': dict(rel, **k)}
    assert '7 bytes' in yes(*go()); yes(*go({API + 'git/ref/tags/v1': dict(ref='refs/tags/v1', object=dict(type='commit', sha=c))})); yes(*go(r(assets=[dict(asset, digest=None)]))); yes(*go(r(id=5, url=API + 'releases/5')))
    no('p.zip twice', *go(r(assets=[dict(asset, size=8), asset]))); no('another release', *go(r(id=5, url=API + 'releases/6'))); no('another release', *go(r(id=5, url='https://example.com/repos/o/r/releases/5')))
    for more, w in ((r(draft=True), 'draft'), (r(tag_name='v2'), 'another release'), (r(html_url=WEB + 'releases/tag/v2'), 'another release'), (r(assets=[]), 'not in the release'), (r(assets=[asset, dict(asset, name='x')]), 'nobody named'), (r(assets=[dict(asset, size=8)]), '8 bytes'), (r(assets=[dict(asset, state='starter')]), 'starter'), (r(assets=[dict(asset, digest='sha256:0')]), 'host names'), ({WEB + 'releases/download/v1/p.zip': b'pXckage'}, 'everybody can load'), ({API + 'git/ref/tags/v1': dict(ref='refs/tags/v10', object=dict(type='commit', sha=c))}, 'refs/tags/v10'), ({API + 'git/tags/' + 'b' * 40: dict(object=dict(type='tree', sha=c))}, 'tree')): no(w, *go(more))
    no('not ' + 'c' * 40, *go(commit='c' * 40)); no('full id', *go(commit='abc')); cannot('404', tool(), 'published', 'o/r', 'v1', '--commit', c, '--asset', f); cannot('no plain file', tool(host), 'published', 'o/r', 'v1', '--commit', c, '--asset', b / 'gone')


def c09_same(b):
    """two builds are the same when every file has the same name, mode and bytes"""
    def z(n, files, mode=0o644):
        with zipfile.ZipFile(b / n, 'w') as x:
            for k, v in files: i = zipfile.ZipInfo(k); i.external_attr = mode << 16; x.writestr(i, v)
        return b / n
    m = tool(); a = z('a', [('x', '1'), ('y', '2')]); yes(m, 'same', a, z('b', [('y', '2'), ('x', '1')])); no('x differs', m, 'same', a, z('c', [('x', '3'), ('y', '2')])); no('y is only in', m, 'same', a, z('d', [('x', '1')])); no('differs', m, 'same', a, z('e', [('x', '1'), ('y', '2')], 0o755)); (b / 'n').write_text('x'); cannot('zip', m, 'same', a, b / 'n')


def own(f):
    """The cases run at the same time, so each gets its own folder."""
    @functools.wraps(f)
    def g(b): p = b / f.__name__; p.mkdir(); f(p)
    return g


if __name__ == '__main__': flow.main({k: own(v) for k, v in globals().items() if k[:1] == 'c' and k[1:3].isdigit()})
