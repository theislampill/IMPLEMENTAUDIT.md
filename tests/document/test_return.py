"""validate-audit-implement-return.py: a claim without evidence, and the closed classes. The other rules have their cases in tests/evidential-support-cases.py."""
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
    """the chosen class decides, in the envelope and in the answer: classes are never mixed, a release needs its exact candidate and its currentness. What a sentence means is no question for this program"""
    def bad(p, *r): a = ask(b, p, *r); assert a['status'] == 'INVALID', a
    for branch, other in ((old.NONRELEASE, old.RELEASE), (old.RELEASE, old.NONRELEASE)):
        p = old.envelope(branch); p['claims'][0]['proposition'] = 'The trials do not show that version 0.4.1.0 is released.'; good = old.result_for(p, legacy='established' if branch == old.RELEASE else None); assert ask(b, p, good)['status'] == 'VALID'; bad(p, dict(good, subject_class=other)); p['claims'][0]['subject_class'] = other; bad(p)
    p = old.envelope(old.RELEASE); del p['candidate']; bad(p); p = old.envelope(old.RELEASE); p['release_currentness'] = 'NOT_APPLICABLE'; bad(p); p = old.envelope(); p['release_currentness'] = 'VERIFIED'; bad(p)


def own(f):
    """The cases run at the same time, so each gets its own folder."""
    @functools.wraps(f)
    def g(b): p = b / f.__name__; p.mkdir(); f(p)
    return g


if __name__ == '__main__': flow.main({k: own(v) for k, v in globals().items() if k[:1] == 'c' and k[1:3].isdigit()})
