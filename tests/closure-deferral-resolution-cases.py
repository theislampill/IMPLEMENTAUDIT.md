#!/usr/bin/env python3
"""Exact append/history receiving controls; constructed records confer no authority."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OWNERS = ROOT / 'skills/implementaudit/scripts'
spec = importlib.util.spec_from_file_location('yield_cases', ROOT / 'tests/nonterminal-yield-cases.py')
yield_cases = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yield_cases)
HEAD = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
CLAIM = 'claim: C1 | surface: source | status: verified | evidence-surface: source\n'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def replace(path, old, new):
    text = path.read_text()
    assert old in text, old
    path.write_text(text.replace(old, new))


def base(root):
    yield_cases.write_case(root, {'Status': 'DONE', 'Audit object state': 'terminal verified closure'})
    state = root / 'STATE.md'
    state.write_text(state.read_text() + '\n## Occurrence resolution and residuals\n\n'
        'Occurrence resolution: resolved\n\n'
        '| Residual | Consequential | Disposition | Owner / policy ref | Evidence |\n'
        '|---|---|---|---|---|\n'
        '| item-a | yes | validated-resolved | received-source-17 | proof.txt |\n'
        '\n## Final closure checker inputs\n\n| Input | Value |\n|---|---|\n'
        '| Superseded plans | none |\n| Cycle-accounted plans | none |\n'
        '| Closure evidence | none |\n| Steer directory | ' + str(root) + ' |\n')
    replace(root / 'ROADMAP.md', '| pending |', '| done |')
    replace(root / 'phases/phase-1.md', '- [ ]', '- [x]')
    replace(root / 'phases/phase-1.md', 'Status recorded here.', 'Status: done')
    (root / 'closure.md').write_text('AUDIT_START\nRound: 1\nAUDIT_START_ANCHOR: ' + HEAD + '\n'
        'AUDIT_VERIFY\nAUDIT_VERIFY_ANCHOR: ' + HEAD + '\nREANCHOR_DISPOSITION: unchanged\n'
        'REANCHOR_EVIDENCE: none\nequivalent_config_attempts: 1/1\nstochasticity_budget: none\n'
        'terminal_qualification: QUALIFIED\n'
        're_verified / (re_verified + trust_prior) = 1 / (1 + 0) = 1\n' + CLAIM
        + 'AUDIT_COMPLETE\nIMPLEMENTAUDIT_RUN_COMPLETE\n')
    (root / 'proof.txt').write_text('Constructed control: deciding evidence received for item-a.\n')


def append_pair(root, *, disposition='validated-resolved', cr=False,
                old_ts='2026-12-07T01:00:00Z', new_ts='2026-12-08T02:00:00Z'):
    old = dict(ts=old_ts, phase='1', what='item-a', why='await deciding evidence',
               owner='this-run', unblock='receive exact result', disposition='pending')
    new = old | dict(ts=new_ts, why='deciding evidence received', owner='owner',
                     unblock='policy: received-source-17', disposition=disposition)
    rows = [json.dumps(row, separators=(',', ':')).encode() + (b'\r' if cr else b'') for row in (old, new)]
    # A blank physical line and an EOF-terminated append exercise exact positions.
    (root / 'deferrals.jsonl').write_bytes(rows[0] + b'\n\n' + rows[1])
    values = dict(run=str(root), phase='1', decision_line='1', decision_sha256=sha(rows[0]),
                  resolution_line='3', resolution_sha256=sha(rows[1]), disposition=disposition,
                  owner=new['owner'], unblock=new['unblock'], evidence_sha256=sha((root / 'proof.txt').read_bytes()))
    (root / 'authority.txt').write_text('source: received-source-17\nissued_at: 2026-12-08\n'
        'grant_quote: Constructed scope binding, not an authentic owner act.\nscope: exact item-a assignment\n'
        'action: dispose-deferral\nbinds: ' + ','.join(values) + '\n'
        + ''.join(key + ': ' + value + '\n' for key, value in values.items()))
    row = ('deferral-resolution: pair-a | decision-line: 1 | decision-sha256: ' + sha(rows[0])
        + ' | resolution-line: 3 | resolution-sha256: ' + sha(rows[1])
        + ' | authority-file: authority.txt | authority-sha256: ' + sha((root / 'authority.txt').read_bytes())
        + ' | evidence-file: proof.txt | evidence-sha256: ' + values['evidence_sha256'] + '\n')
    with (root / 'closure.md').open('a') as handle:
        handle.write(row)
    if disposition != 'validated-resolved':
        replace(root / 'STATE.md', '| validated-resolved |', '| ' + disposition + ' |')


def history(root, *, residual='none'):
    (root / 'history.txt').write_text('Prior received quotation:\n> Status: IN PROGRESS\nCurrent status: COMPLETE\n')
    with (root / 'closure.md').open('a') as handle:
        handle.write('resolved-history: old-a | evidence-file: history.txt | evidence-sha256: '
            + sha((root / 'history.txt').read_bytes()) + ' | first-line: 2 | last-line: 2'
            + ' | resolution-file: proof.txt | resolution-sha256: ' + sha((root / 'proof.txt').read_bytes())
            + ' | residual: ' + residual + '\n')
    replace(root / 'STATE.md', '| Closure evidence | none |', '| Closure evidence | history.txt |')
    return ['history.txt']


def main():
    results = []
    pending = 'closure evidence retains a pending or in-progress marker'
    digest = 'receiving dependency digest differs'
    unresolved = 'unresolved consequential residual'
    assignment = "nonterminal disposition 'pending' blocks closure"
    reasons = {
        'outside-residual-': 'differs from the unique selected STATE residual',
        'pair-with-stale-history': digest,
        'unpadded-predating-append': 'predates the decision',
        'illustrative-': 'expected one selected STATE residual section',
        'assignment-fenced-': assignment,
        'history-fenced-': pending,
        'neighbor-': unresolved,
        'params': 'run(bound-without-value-or-range)',
        'only': 'run(unbound)',
        'unpaired': assignment,
        'wrong-row-hash': 'deferral exact row identity differs',
        'wrong-selected-state': unresolved,
        'blank-separated-conflict': 'differs from the unique selected STATE residual',
        'wrong-authority-hash': digest,
        'wrong-bound-scope': 'phase(=1 vs bound 2)',
        'compact-grant-date': 'invalid authority date',
        'duplicate-pair': 'duplicate deferral-resolution identity',
        'indented-pair': 'deferral-resolution must use its exact unindented key',
        'pair-pending-proof-': pending,
        'history-pending-proof-': pending,
        'current-unresolved-quote': 'differs from the unique terminal selected STATE residual',
        'non-quote-span': 'distinct Markdown quotation lines only',
        'stale-history-hash': digest,
        'mixed-current-and-history': pending,
        'unmarked-current-quote': pending,
        'pending-then-complete': pending,
        'complete-then-pending': pending,
        'omitted-inventory-evidence': 'applicable closure evidence inventory differs',
    }
    with tempfile.TemporaryDirectory(prefix='deferral-resolution-') as temporary:
        parent = Path(temporary).resolve()
        def case(name, want, setup=None, change=None, terminal=False):
            root = parent / name
            base(root)
            evidence = setup(root) if setup else []
            if change:
                change(root)
            command = (['bash', str(OWNERS / 'validate-run-root.sh'), '--turn-disposition', 'TERMINAL_CLOSURE',
                        str(root), '--closure-record', str(root / 'closure.md')] if terminal else
                       ['bash', str(OWNERS / 'check-closure-surface.sh'), str(root / 'closure.md'), '--state-file', str(root / 'STATE.md')])
            for evidence_name in evidence or []:
                command += ['--closure-evidence', str(root / evidence_name)]
            before = yield_cases.inventory(root)
            result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=30)
            assert before == yield_cases.inventory(root), name + ': input mutation'
            detail = name + '\n' + result.stdout + result.stderr
            assert result.returncode == (0 if want else 1), detail
            if not want:
                if name == 'neighbor-illustrative':
                    reason = 'strict-reader.py: REFUSE STATE.md: line 31: code block in part "Occurrence resolution and residuals", which holds facts'
                else:
                    reason, = [v for prefix, v in reasons.items() if name.startswith(prefix)]
                assert reason in result.stderr, detail
            if terminal and want:
                observed = json.loads(result.stdout.splitlines()[-1])
                assert observed['authority'] == 'NONE' and observed['effect_authority'] is False
            results.append(name)

        case('absent', True)
        case('empty', True, lambda r: (r / 'deferrals.jsonl').write_bytes(b''))
        def combined(root):
            append_pair(root)
            return history(root)
        case('pair-with-history', True, combined)
        case('pair-with-history-terminal', True, combined, terminal=True)
        case('pair-with-stale-history', False, combined,
             lambda r: replace(r / 'history.txt', 'COMPLETE', 'IN PROGRESS'))
        case('exact-pair', True, append_pair)
        case('exact-cr-payload', True, lambda r: append_pair(r, cr=True))
        case('unpadded-predating-append', False, lambda r: append_pair(r,
             old_ts='2026-11-01T00:00:00Z', new_ts='2026-2-01T00:00:00Z'))
        case('legacy-unpadded-later-append', True, lambda r: append_pair(r,
             old_ts='2026-2-01T00:00:00Z', new_ts='2026-11-01T00:00:00Z'))
        def carrier_crlf(root):
            path = root / 'closure.md'
            raw = path.read_bytes()
            at = raw.rindex(b'\n', 0, len(raw) - 1) + 1
            path.write_bytes(raw[:at] + raw[at:].replace(b'\n', b'\r\n'))
        case('crlf-pair-carrier', True, append_pair, carrier_crlf)
        case('legitimate-deferred', True, lambda r: append_pair(r, disposition='deferred'))
        case('actual-terminal-pair', True, append_pair, terminal=True)
        for composed in (False, True):
            for label, heading in [('tab', '##\tNotes'), ('indent', '  ## Notes'),
                                   ('fenced', '~~~~\n##\tNotes\n~~~~')]:
                def separate(root):
                    replace(root/'STATE.md', '| item-a | yes |', heading + '\n| item-a | yes |')
                case(f'outside-residual-{label}-{composed}', label == 'fenced',
                     append_pair, separate, terminal=composed)
        def illustrative(root):
            path=root/'STATE.md'
            replace(path,'## Occurrence resolution and residuals','~~~\n## Occurrence resolution and residuals')
            replace(path,'Occurrence resolution: resolved\n','')
            replace(path,'\n## Final closure checker inputs','\n~~~\n## Final closure checker inputs')
        for composed in (False,True):
            case('illustrative-'+str(composed),False,append_pair,illustrative,terminal=composed)
        def fenced_binding(root):
            path=root/'closure.md'
            lines=path.read_text().splitlines(True)
            path.write_text(''.join('~~~\n'+line+'~~~\n' if line.startswith(
                ('deferral-resolution:','resolved-history:')) else line for line in lines))
        for label,setup in [('assignment',append_pair),('history',history)]:
            for mode in (False,True):
                case(label+'-fenced-'+str(mode),False,setup,fenced_binding,terminal=mode)
        for name,sep in [('adjacent',''),('blank','\n'),('prose','\nExplanation\n'),
                         ('resolved','\n'),('illustrative','~~~\n'),('indented','  '),('indented-live','  ')]:
            def extra(root, name=name, sep=sep):
                line='| item-b | yes | unresolved | other-source | other.txt |\n'
                if name in ('resolved','indented-live'):line=line.replace('unresolved','validated-resolved')
                if name=='illustrative':line+='~~~\n'
                replace(root/'STATE.md','proof.txt |\n\n## Final','proof.txt |\n'+sep+line+'\n## Final')
            if name == 'illustrative':
                unlabelled_neighbor = extra
            case('neighbor-'+name,name in ('resolved','indented-live'),append_pair,extra,terminal=True)
        def grant_example(root):
            target=root/'authority.txt'
            digest=sha(target.read_bytes())
            pre,sep,tail=target.read_text().partition('binds: ')
            assert sep and tail
            data=sep+tail
            if root.name.startswith('params'):
                data=data.replace('run: ','~~~\nrun: ',1)+'~~~\n'
            elif root.name.startswith('dup'):
                data=data+'~~~\n'+data+'~~~\n'
            else:
                data='~~~\n'+data+'~~~\n'
            target.write_text(pre+data)
            replace(root/'closure.md',digest,sha(target.read_bytes()))
        for mode in (True,False):
            for label in ('params','dup','only'):
                case(label+str(mode),label=='dup',append_pair,grant_example,terminal=mode)
        case('unpaired', False, append_pair, lambda r: replace(r / 'closure.md', 'deferral-resolution:', 'undeclared-resolution:'))
        case('wrong-row-hash', False, append_pair, lambda r: replace(r / 'closure.md', 'decision-sha256: ', 'decision-sha256: 0'))
        case('wrong-selected-state', False, append_pair, lambda r: replace(r / 'STATE.md', '| validated-resolved |', '| unresolved |'), terminal=True)
        case('blank-separated-conflict', False, append_pair, lambda r: replace(r / 'STATE.md', '\n## Final closure',
            '\n\n| item-a | yes | unresolved | other-source | other.txt |\n\n## Final closure'))
        case('wrong-authority-hash', False, append_pair, lambda r: replace(r / 'authority.txt', 'phase: 1', 'phase: 2'))
        def wrong_bound_scope(root):
            old = sha((root / 'authority.txt').read_bytes())
            replace(root / 'authority.txt', 'phase: 1', 'phase: 2')
            replace(root / 'closure.md', old, sha((root / 'authority.txt').read_bytes()))
        case('wrong-bound-scope', False, append_pair, wrong_bound_scope)
        def compact_date(root):
            old = sha((root / 'authority.txt').read_bytes())
            replace(root / 'authority.txt', 'issued_at: 2026-12-08', 'issued_at: 20261208')
            replace(root / 'closure.md', old, sha((root / 'authority.txt').read_bytes()))
        case('compact-grant-date', False, append_pair, compact_date)
        case('duplicate-pair', False, append_pair, lambda r: (r / 'closure.md').write_text(
            (r / 'closure.md').read_text() + (r / 'closure.md').read_text().splitlines()[-1] + '\n'))
        case('indented-pair', False, append_pair, lambda r: replace(r / 'closure.md', '\ndeferral-resolution:', '\n deferral-resolution:'))
        case('historical-quote', True, history)
        case('crlf-history-carrier', True, history, carrier_crlf)
        def pending_proof(root):
            old = sha((root / 'proof.txt').read_bytes())
            (root / 'proof.txt').write_text('Current status: IN PROGRESS\n')
            new = sha((root / 'proof.txt').read_bytes())
            replace(root / 'closure.md', old, new)
            if (root / 'authority.txt').exists():
                authority_hash = sha((root / 'authority.txt').read_bytes())
                replace(root / 'authority.txt', old, new)
                replace(root / 'closure.md', authority_hash, sha((root / 'authority.txt').read_bytes()))
        case('pair-pending-proof-direct', False, append_pair, pending_proof)
        case('pair-pending-proof-composed', False, append_pair, pending_proof, terminal=True)
        case('history-pending-proof-direct', False, history, pending_proof)
        case('history-pending-proof-composed', False, history, pending_proof, terminal=True)
        case('current-resolved-quote', True, lambda r: history(r, residual='item-a'), terminal=True)
        case('current-unresolved-quote', False, lambda r: history(r, residual='item-a'),
             lambda r: replace(r / 'STATE.md', '| validated-resolved |', '| unresolved |'))
        case('non-quote-span', False, history, lambda r: replace(r / 'closure.md', 'last-line: 2', 'last-line: 3'))
        case('stale-history-hash', False, history, lambda r: replace(r / 'history.txt', 'COMPLETE', 'IN PROGRESS'))
        def mixed_current(root):
            old = sha((root / 'history.txt').read_bytes())
            replace(root / 'history.txt', 'COMPLETE', 'IN PROGRESS')
            replace(root / 'closure.md', old, sha((root / 'history.txt').read_bytes()))
        case('mixed-current-and-history', False, history, mixed_current)
        case('unmarked-current-quote', False, history, lambda r: replace(r / 'closure.md', 'resolved-history:', 'quoted-history:'))
        def two_files(root, reverse=False):
            (root / 'pending.txt').write_text('Status: IN PROGRESS\n')
            names = ['pending.txt', 'proof.txt']
            if reverse:
                names.reverse()
            replace(root / 'STATE.md', '| Closure evidence | none |', '| Closure evidence | ' + ','.join(names) + ' |')
            return names
        case('pending-then-complete', False, two_files)
        case('complete-then-pending', False, lambda r: two_files(r, True), terminal=True)
        case('omitted-inventory-evidence', False, history,
             lambda r: replace(r / 'STATE.md', '| Closure evidence | history.txt |', '| Closure evidence | none |'), terminal=True)

        # Keep the original unlabelled record above. Only the opening fence
        # changes in the positive control. A live conflict must still count.
        def labelled_neighbor(root):
            unlabelled_neighbor(root)
            state = root / 'STATE.md'
            opening = '~~~\n| item-b |'
            assert state.read_text().count(opening) == 1
            replace(state, opening, '~~~example\n| item-b |')

        def outside_conflict(root):
            labelled_neighbor(root)
            state = root / 'STATE.md'
            live = '| item-a | yes | validated-resolved |'
            assert state.read_text().count(live) == 1
            replace(state, live, '| item-a | yes | unresolved |')

        case('neighbor-example', True, append_pair, labelled_neighbor, terminal=True)
        case('neighbor-outside-conflict', False, append_pair, outside_conflict, terminal=True)
    print('closure-deferral-resolution-cases: ok (' + str(len(results)) + ' inert direct/composed controls)')


if __name__ == '__main__':
    main()
