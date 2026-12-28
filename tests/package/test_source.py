"""Where a plugin commit and a zip come from. usage: python -X utf8 tests/package/test_source.py"""
import importlib.util, json, pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[2]; TOOL = ROOT / 'scripts/package-contract.py'


def main():
    spec = importlib.util.spec_from_file_location('pc', TOOL); pc = importlib.util.module_from_spec(spec); sys.modules['pc'] = pc; spec.loader.exec_module(pc); bad = []
    def ok(name, x): print('PASS' if x else 'FAIL', name); bad.append(name) if not x else None
    def no(name, word, f, *a, **k):
        try: f(*a, **k)
        except pc.ContractError as e: ok(name, word in str(e)) or (word in str(e) or print('   ', e))
        else: ok(name, False)
    with tempfile.TemporaryDirectory(prefix='pc-', ignore_cleanup_errors=True) as d:
        d = pathlib.Path(d)
        def copy(name, crlf):
            r = d / name; g = lambda *a, i=None: subprocess.run(['git', '-C', str(r), *a], input=i, capture_output=True, check=True).stdout.decode().strip(); r.mkdir(); g('init', '-q')
            for k, v in (('user.name', 't'), ('user.email', 't@example.invalid'), ('core.autocrlf', 'true' if crlf else 'false'), ('commit.gpgsign', 'false')): g('config', k, v)
            for p in ('skills', 'hooks', 'package', '.claude-plugin', '.codex-plugin', '.agents'): shutil.copytree(ROOT / p, r / p, ignore=shutil.ignore_patterns('__pycache__'))
            for p in ('.gitattributes', 'LICENSE', 'README.md'):
                if (ROOT / p).is_file(): shutil.copyfile(ROOT / p, r / p)
            return r, g
        def commit(g, m): g('add', '-A'); g('-c', 'core.safecrlf=false', 'commit', '-qm', m); return g('rev-parse', 'HEAD')
        r, g = copy('a', False); old = commit(g, 'one'); c = pc.validate_contract(r); k = pc.plugin_commit(r, c); pc.verify_plugin_commit(r, c, k); ok('the same source gives the same commit, without a parent', pc.plugin_commit(r, c) == k and not g('show', '-s', '--format=%P', k))
        src = dict(commit=old, tree=g('show', '-s', '--format=%T', old), worktree_state='clean')
        (r / 'README.md').write_text('later text\n', encoding='utf-8'); commit(g, 'a text outside'); pc.verify_plugin_commit(r, c, k); pc.verify_source_binding(r, src, c, True); ok('a later commit outside the payload keeps it good', True)
        no('wrong tree', 'source tree', pc.verify_source_binding, r, dict(src, tree='0' * 40), c, True); no('dirty source', 'dirty', pc.verify_source_binding, r, dict(src, worktree_state='dirty'), c, True)
        made = g('commit-tree', k + '^{tree}', '-p', 'HEAD', '-m', 'x'); no('a commit with a parent', 'has a parent', pc.verify_plugin_commit, r, c, made)
        (r / 'README.md').write_text('not committed\n', encoding='utf-8'); no('dirty folder now', 'dirty', pc.verify_plugin_commit, r, c, k); g('checkout', '-q', '--', '.')
        f = r / 'skills/audit-state/SKILL.md'; f.write_text(f.read_text(encoding='utf-8') + '\nmore\n', encoding='utf-8', newline='\n'); commit(g, 'payload'); no('the payload changed since', 'changed after', pc.verify_source_binding, r, src, c, True); no('old plugin commit', 'members', pc.verify_plugin_commit, r, c, k)
        m = r / '.agents/plugins/marketplace.json'; m.write_text('{"completely":"broken"}', encoding='utf-8'); no('a broken Codex marketplace', 'names no commit', pc.validate_contract, r); g('checkout', '-q', '--', '.')
        q = r / '.claude-plugin/marketplace.json'; x = json.loads(q.read_text(encoding='utf-8')); x['plugins'][0]['source'] = dict(source='url', url=pc.REPOSITORY_URL, sha='1' * 40); q.write_text(json.dumps(x), encoding='utf-8'); no('the marketplaces name different commits', 'both marketplaces', pc.validate_contract, r)
        trees = []
        for name, crlf in (('lf', False), ('crlf', True)):
            r, g = copy(name, crlf)
            if crlf:
                for f in (r / 'skills').rglob('*.py'): f.write_bytes(f.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
            trees.append({n: x for n, x, _ in pc.artifact_payload_entries(r, 'canonical_plugin', c)} if commit(g, 'x') else 0)
        ok('line endings of the checkout change nothing', trees[0] == trees[1])
    print(f'{len(bad)} failed'); return bool(bad)


if __name__ == '__main__': sys.exit(main())
