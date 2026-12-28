"""validate-audit-implement-return.py: the two refusals that were lost after October. The other rules have their cases in tests/evidential-support-cases.py."""
import functools, importlib.util, json, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'tests/engine'))
import flow
SPEC = importlib.util.spec_from_file_location('old', ROOT / 'tests/evidential-support-cases.py'); old = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(old)


def ask(b, packet, result=None):
    args = []
    for name, v in dict(envelope=packet, **({'result': result, 'current-envelope': packet} if result else {})).items(): (b / f'{name}.json').write_text(json.dumps(v), encoding='utf-8'); args += ['--' + name, str(b / f'{name}.json')]
    r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(old.VALIDATOR), *args], capture_output=True, text=True, encoding='utf-8'); return json.loads(r.stdout)


def c01_evidence(b):
    """a claim for which the envelope names no evidence can come back as anything but supported"""
    p = old.envelope(); a = ask(b, p, old.result_for(p)); assert a['status'] == 'VALID', a; p['claims'][0]['evidence_ids'] = []; a = ask(b, p, old.result_for(p)); assert a['status'] == 'INVALID' and 'requires evidence' in a['error'], a
    for s in ('UNRESOLVED', 'CONDITIONAL', 'NOT_SUPPORTED'): a = ask(b, p, old.result_for(p, s)); assert a['status'] == 'VALID', (s, a)


def c02_release(b):
    """a claim that something is out or in place cannot be passed off as a claim of another kind, also with invisible signs in it"""
    for where in ('subject', 'claim'):
        for t in ('Version 0.4.1.0 is released.', 'The plugin has been published to the marketplace.', 'The fix is now live.', 'It was successfully deployed.', 'The skill is in\u200bstalled on both hosts.', 'The release succeeded.', 'The hook works in production.', 'All rows are already implemented.', 'We released v0.4.1.0 to production.', 'v0.4.1.0 shipped to users.', 'Deployment succeeded on main.', 'The package published cleanly.', 'The team has already merged it.', 'The site went live.'):
            p = old.envelope(); (p['subject'] if where == 'subject' else p['claims'][0])['proposition'] = t; a = ask(b, p); assert a['status'] == 'INVALID' and 'realised' in a['error'], (t, a)
        for t in ('The release notes name every changed file.', 'The plan says how the package will be installed.', 'The package is not published.', 'The release script stops at the first error.', 'The installed copy was read.', 'We have not released it.', 'The shipped hooks are read only.', 'The package installed by the test is removed.', 'We will publish it after the review.', 'Version 0.4.1.0 can be released.'):
            p = old.envelope(); (p['subject'] if where == 'subject' else p['claims'][0])['proposition'] = t; assert ask(b, p)['status'] == 'VALID', t
    p = old.envelope(old.RELEASE); p['claims'][0]['proposition'] = 'Version 0.4.1.0 is released.'; assert ask(b, p)['status'] == 'VALID'


def own(f):
    """The cases run at the same time, so each gets its own folder."""
    @functools.wraps(f)
    def g(b): p = b / f.__name__; p.mkdir(); f(p)
    return g


if __name__ == '__main__': flow.main({k: own(v) for k, v in globals().items() if k[:1] == 'c' and k[1:3].isdigit()})
