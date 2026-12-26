#!/usr/bin/env python3
"""Composed R0037 record dispositions; these controls grant no host authority."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('yield_cases', ROOT / 'tests/nonterminal-yield-cases.py')
yield_cases = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yield_cases)


P06_DONOR = '3dff0b36dde110c9922f41d5186ce90af22e5cd7'
P06_ARCHIVE = 'handoff/sol-dg17-20261122/p06-audit-fix'
P06_INPUTS = {
    'catalog-repaired.json': (165, 'b911b7c2d97e578db7721aa1ce21a4cc60f6a32225adbccbe4e8575199361ede'),
    'p06-final-observation.json': (2221, '58d5e9deea8d87b5a9996dd9fa842056d508b615a97080eb81976ff2908af705'),
    'audit-round1.md': (403, 'f43d0707cbf796d8e316dc3c4d7ded272fcaa38679da78eba95385b82b478862'),
    'audit-round2.md': (257, 'be42380c197ede45466c8ea2aed4861dd91a87db81983ea47df24bdfd2bd9f4b'),
}


def p06_input(name):
    size, digest = P06_INPUTS[name]
    raw = subprocess.check_output([
        'git', '--no-replace-objects', '-C', str(ROOT), 'cat-file',
        'blob', f'{P06_DONOR}:{P06_ARCHIVE}/{name}',
    ])
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('retained P06 input differs: ' + name)
    return raw


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--helper', type=Path, default=ROOT / 'skills/implementaudit/scripts/validate-run-root.sh')
    parser.add_argument('--repo-root', type=Path, default=Path.cwd())
    parser.add_argument('--r37-regressions-only', action='store_true')
    args = parser.parse_args()
    head = subprocess.check_output(['git', '-C', str(args.repo_root), 'rev-parse', 'HEAD'], text=True).strip()
    results = []
    with tempfile.TemporaryDirectory(prefix='turn-disposition-') as tmp:
        tmp = Path(tmp)
        def case(name, disposition, expected, change=None, contains='', hook=None, counterfactual=None, expected_exit=None):
            if args.r37_regressions_only and not name.startswith('r37-'): return
            root = tmp / name
            changes = {}
            if disposition == 'TERMINAL_CLOSURE':
                changes = {'Status': 'DONE', 'Audit object state': 'terminal verified closure'}
            elif disposition == 'AUDITED_HANDOFF':
                changes = {'Status': 'BLOCKED', 'Blocker': 'Owner request request-17 requires another executor',
                    'Containment': 'No dependent effect or terminal claim admitted',
                    'Next probe': 'Receive request-17 continuation authorization',
                    'Next action': 'Owner executor receives checkpoint C1 and revalidates inputs',
                    'Handoff basis': 'owner-request', 'Handoff evidence': 'evidence/owner-request.md'}
            yield_cases.write_case(root, changes)
            (root / 'evidence').mkdir(exist_ok=True)
            record = root / ('closure.md' if disposition == 'TERMINAL_CLOSURE' else 'handoff.md')
            if disposition == 'TERMINAL_CLOSURE':
                state = root / 'STATE.md'
                state.write_text(state.read_text() + '\n## Final closure checker inputs\n\n'
                    '| Input | Value |\n|---|---|\n| Superseded plans | none |\n'
                    '| Cycle-accounted plans | none |\n| Steer directory | ' + str(root) + ' |\n')
                roadmap = root / 'ROADMAP.md'
                roadmap.write_text(roadmap.read_text().replace('| pending |', '| done |'))
                phase = root / 'phases/phase-1.md'
                phase.write_text(phase.read_text().replace('- [ ]', '- [x]').replace('Status recorded here.', 'Status: done'))
                record.write_text('AUDIT_START\nRound: 1\nAUDIT_START_ANCHOR: ' + head + '\n'
                    'AUDIT_VERIFY\nAUDIT_VERIFY_ANCHOR: ' + head + '\n'
                    'REANCHOR_DISPOSITION: unchanged\nREANCHOR_EVIDENCE: none\n'
                    'equivalent_config_attempts: 1/1\nstochasticity_budget: none\n'
                    'terminal_qualification: QUALIFIED\n'
                    're_verified / (re_verified + trust_prior) = 1 / (1 + 0) = 1\n'
                    'claim: C1 | surface: source | status: verified | evidence-surface: source\n'
                    'AUDIT_COMPLETE\nIMPLEMENTAUDIT_RUN_COMPLETE\n')
            elif disposition == 'AUDITED_HANDOFF':
                (root / 'evidence/owner-request.md').write_text('request-17: Owner requests handoff to the receiving executor before completion.\n')
                record.write_text('packet_id: request-17\npacket_version: 1\npacket_content_hash: PLACEHOLDER\n'
                    'sender_run_id: composed-control\nhas_state_claims: no\nAUDIT_HANDOFF\n')
            extra = []
            if change:
                extra = change(root, record) or []
            if disposition == 'AUDITED_HANDOFF' and record.is_file() and not record.is_symlink():
                raw = record.read_bytes()
                body = b''.join(line for line in raw.splitlines(keepends=True) if not line.startswith(b'packet_content_hash:'))
                digest = hashlib.sha256(body).hexdigest().encode('ascii')
                record.write_bytes(raw.replace(b'packet_content_hash: PLACEHOLDER', b'packet_content_hash: ' + digest))
            selected_helper = args.helper
            if hook:
                skill = tmp / (name + '-skill')
                shutil.copytree(args.helper.parent.parent, skill)
                owners = skill / 'scripts'
                selected_helper = owners / args.helper.name
                consumer = owners / 'check-closure-surface.sh'
                consumer.write_text(consumer.read_text() + '\n' + hook + '\n')
            command = ['bash', str(selected_helper), '--turn-disposition', disposition, str(root)]
            if disposition != 'NONTERMINAL_YIELD':
                command += ['--closure-record' if disposition == 'TERMINAL_CLOSURE' else '--handoff-packet', str(record)]
            command += extra
            if counterfactual:
                def input_digests():
                    return {p.relative_to(root): hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in root.rglob('*') if p.is_file()}
                before = input_digests()
            completed = subprocess.run(command, cwd=args.repo_root, text=True, capture_output=True, timeout=30)
            output = completed.stdout + completed.stderr
            passed = (completed.returncode == 0) == expected and (not contains or contains in output)
            passed &= expected_exit is None or completed.returncode == expected_exit
            if name.startswith(('r37-bank-', 'phase-key-')) and not expected:
                passed &= not completed.stdout.strip() and 'no disposition' in completed.stderr
            if name == 'terminal-duplicate':
                passed &= (contains in completed.stderr.splitlines() and 'Traceback' not in completed.stderr
                           and 'no disposition' in completed.stderr and not completed.stdout.strip())
            if expected and completed.returncode == 0:
                try:
                    result = json.loads(completed.stdout.splitlines()[-1])
                    passed &= result['record_disposition'] == disposition and result['authority'] == 'NONE'
                    passed &= result['native_enforcement'] is False and result['effect_authority'] is False
                    passed &= 'stop_allowed' not in result and 'object_closed' not in result
                except (ValueError, KeyError, IndexError):
                    passed = False
            if counterfactual:
                assert input_digests() == before
                variant = command.copy()
                variant[1] = str(counterfactual)
                mutated = subprocess.run(variant, cwd=args.repo_root, text=True, capture_output=True, timeout=30)
                assert input_digests() == before
                admitted = json.loads(mutated.stdout) if mutated.returncode == 0 else {}
                passed &= (mutated.returncode == 0 and admitted.get('record_disposition') == disposition
                           and admitted.get('authority') == 'NONE' and admitted.get('effect_authority') is False)
                output += '\nCounterfactual: ' + mutated.stdout + mutated.stderr
            pid_record = root / 'closure.md.pids'
            if pid_record.is_file():
                for pid in pid_record.read_text().split():
                    status = Path('/proc') / pid / 'stat'
                    if status.exists() and status.read_text().split()[2] not in {'Z','X'}:
                        passed = False
                        output += '\nLaunched process remains active: ' + pid
            results.append({'case': name, 'expected_accept': expected, 'exit': completed.returncode,
                            'pass': bool(passed), 'output': output})
        def replace(path, old, new):
            path.write_text(path.read_text().replace(old, new))
        def chained_copy(phase, number):
            assert phase.count('# Phase 1') == phase.count('Depends on phases: none') == 1
            return phase.replace('# Phase 1', f'# Phase {number}').replace(
                'Depends on phases: none', f'Depends on phases: {number - 1}')
        def extra_phase(root, record, extra):
            phase = root/'phases/phase-1.md'
            (root/'phases/phase-2.md').write_text(chained_copy(phase.read_text(), 2))
            first = '| 1 | Fix greeting casing | none | done |'
            assert first in (root/'ROADMAP.md').read_text()
            replace(root/'ROADMAP.md', first, first + '\n| 2 | Update the readme | 1 | done |' + extra)
        for name, extra in (
                ('B-own-table-good', ''),
                ('B-road-row-in-own-section', '\n\n## Additional phases\n\n| 3 | Third phase | none | open |'),
                ('B-road-table-elsewhere', '\n\n## Execution\n\nOne more came later.\n\n| 3 | Third phase | 2 | open |')):
            case(name, 'TERMINAL_CLOSURE', not extra, lambda r,p: extra_phase(r,p,extra),
                 contains='ROADMAP names phase 3 but phases/phase-3.md is missing' if extra else '',
                 expected_exit=int(bool(extra)))

        def detached(root, record, gap, local='open', declared=False):
            road = root/'ROADMAP.md'
            text = road.read_text()
            phase = (root/'phases/phase-1.md').read_text()
            if record.name == 'handoff.md':
                text = text.replace('| pending |', '| done |')
                phase = phase.replace('Status recorded here.', 'Status: done').replace('- [ ]', '- [x]')
                (root/'phases/phase-1.md').write_text(phase)
            for n in (2, 3):
                body = chained_copy(phase, n)
                if n == 3:
                    body = body.replace('Status: done', 'Status: ' + local)
                (root/f'phases/phase-{n}.md').write_text(body)
            first = '| 1 | Fix greeting casing | none | done |'
            assert first in text
            third = '| 3 | Third phase | 2 | ' + ('done' if declared else 'open') + ' |'
            road.write_text(text.replace(first, first + '\n| 2 | Update the readme | 1 | done |\n\n' + gap + third))
            if record.name == 'handoff.md':
                # Preserve the exact unheaded row and gap as a structural veto.
                # Do not submit the handoff until the original prerequisite passes.
                rejected = subprocess.run(['bash', str(args.helper), str(root)], cwd=args.repo_root,
                                          text=True, capture_output=True, timeout=30)
                reason = ('strict resume mismatch: ROADMAP phase rows' if gap == 'One more:\n\n'
                          else 'table row without a heading row and a line of dashes above it')
                assert rejected.returncode == 1 and not rejected.stdout and reason in rejected.stderr, rejected
                # Restore the third row under the single live header, keeping
                # the intervening prose outside the table.
                detached_row = '\n\n' + gap + third
                assert road.read_text().count(detached_row) == 1
                replace(road, detached_row, '\n' + third + '\n\n' + gap)
                # The caller seals this packet only after the changes.
                sender = 'sender_run_id: composed-control\n'
                assert record.read_text().count(sender) == 1
                replace(record, sender, f'sender_run_id: {root.name}\npending_effects_disposition: Phase 3 remains open\n')
                subprocess.run(['bash', str(args.helper), str(root)], cwd=args.repo_root, check=True,
                               stdout=subprocess.DEVNULL, timeout=30)

        cure = 'put the row under a phase header or label the other table'
        for label, gap in (('sentence', 'One more:\n\n'), ('section', '## Additional phases\n\n'),
                           ('elsewhere', '## Execution\n\nOne more came later.\n\n')):
            case('detached-' + label, 'TERMINAL_CLOSURE', False,
                 lambda r,p: detached(r,p,gap), contains=cure, expected_exit=1)
            case('detached-handoff-' + label, 'AUDITED_HANDOFF', True,
                 lambda r,p: detached(r,p,gap), expected_exit=0)
        case('detached-done-file', 'TERMINAL_CLOSURE', False,
             lambda r,p: detached(r,p,'One more:\n\n','done'), contains=cure, expected_exit=1)
        for local in ('open','done'):
            case('detached-restored-' + local, 'TERMINAL_CLOSURE', False,
                 lambda r,p: detached(r,p,'| # | Phase | Depends on | Status |\n|---|---|---|---|\n',local,True),
                 contains='nonterminal declared phase' if local == 'open' else 'table "phases" stands twice', expected_exit=1)
        for label, block in (('issue', '| # | Issue | Owner | Status |\n|---|---|---|---|\n| 1 | Ticket | team | open |'),
                             ('example', '~~~example\n| 1 | Example | none | open |\n~~~')):
            case('detached-' + label, 'TERMINAL_CLOSURE', True,
                 lambda r,p: replace(r/'ROADMAP.md', 'Thinking file:', block + '\n\nThinking file:'), expected_exit=0)

        def phase_bank(root, record, rows, local):
            detached(root, record, '', local, True)
            replace(root/'ROADMAP.md', '| 3 | Third phase | 2 | done |', rows)

        for label, rows in (
                ('missing', ''),
                ('bullet', '- Phase 3: Third phase (open)'),
                ('bold', 'One more:\n\n| **3** | Third phase | 2 | open |'),
                ('other', '| Stage | Goal | State |\n|---|---|---|\n| 3 | Third phase | open |'),
                ('done-file', '')):
            case('bank-' + label, 'TERMINAL_CLOSURE', False,
                 lambda r,p: phase_bank(r,p,rows,'done' if label == 'done-file' else 'open'),
                 contains=cure if label == 'bold' else 'undeclared phase file: phases/phase-3.md', expected_exit=1)

        def finished_bank(root, record, mode):
            done = '| 3 | Third phase | 2 | done |'
            phase_bank(root, record, done, 'done')
            if mode == 'fix':
                (root/'phases/phase-1.fix.md').write_text('# Bounded fix for phase 1\n')
            elif mode == 'defer':
                replace(root/'ROADMAP.md', done, done.replace('done','deferred'))
                replace(root/'phases/phase-3.md', 'Status: done',
                        'Status: deferred\nOwner decision: defer the third phase')
            elif mode == 'dash':
                replace(root/'ROADMAP.md', done, done + '\n\n| - | note |\n| 3 | Another | 2 | open |')

        for mode in ('blank-line','fix','defer','dash'):
            case('bank-' + mode, 'TERMINAL_CLOSURE', mode != 'dash',
                 lambda r,p: finished_bank(r,p,mode), contains=cure if mode == 'dash' else '',
                 expected_exit=int(mode == 'dash'))

        def split_roadmap(root, record, shape):
            road = root/'ROADMAP.md'
            status = 'done' if record.name == 'closure.md' else 'pending'
            first = '| 1 | Fix greeting casing | none | ' + status + ' |'
            row = '| 2 | Check greeting | none | ' + ('pending' if shape == 'unfinished' else 'done') + ' |'
            if shape == 'duplicate':
                row = first
            elif shape in ('unrelated', 'numbered'):
                row = '| Issue | Reason |\n|---|---|\n| ' + ('7' if shape == 'numbered' else '#7') + ' | Review later |'
            elif shape != 'missing':
                source = (root/'phases/phase-1.md').read_text().replace('# Phase 1', '# Phase 2')
                if shape == 'unfinished':
                    source = source.replace('Status: done', 'Status: pending')
                (root/'phases/phase-2.md').write_text(source)
            assert first in road.read_text()
            replace(road, first, first + '\n \t\n\n' + row)
        for route in ('NONTERMINAL_YIELD', 'TERMINAL_CLOSURE'):
            for shape, diagnostic in (
                    ('missing', 'ROADMAP names phase 2 but phases/phase-2.md is missing'),
                    ('duplicate', 'duplicate declared phase 1'),
                    ('unfinished', 'nonterminal declared phase' if route == 'TERMINAL_CLOSURE' else ''),
                    ('numbered', 'ROADMAP names phase 7 but phases/phase-7.md is missing'),
                    ('complete', ''), ('unrelated', '')):
                case('road-gap-' + route + '-' + shape, route, not diagnostic,
                     lambda r,p: split_roadmap(r,p,shape), contains=diagnostic, expected_exit=int(bool(diagnostic)))
        claim = 'claim: C1 | surface: source | status: verified | evidence-surface: source'
        # Complete rows inside a real code block still reach their owners.
        def block(line):
            return "- ~~~text\n  " + line + "\n  ~~~"
        for correct in (True, False):
            suffix = 'accepted' if correct else 'refused'
            content = claim if correct else claim.replace('verified', 'verified | status: failed')
            case('report-block-' + suffix, 'TERMINAL_CLOSURE', correct,
                 lambda r, p: replace(p, claim, block(content)),
                 contains='' if correct else 'ambiguous closure claim field')
            anchor = 'AUDIT_VERIFY_ANCHOR: ' + head
            case('report-identity-' + suffix, 'TERMINAL_CLOSURE', correct,
                 lambda r, p: replace(p, anchor, block(anchor) if correct else '- ' + anchor),
                 contains='' if correct else 'required final audit identity missing: AUDIT_VERIFY_ANCHOR')
            def terminal_state(root, record):
                with (root/'STATE.md').open('a') as state:
                    state.write('\nIMPLEMENTAUDIT_RUN_COMPLETE\n' if correct else '\nAUDIT_COMPLETE: later\n')
            case('repeated-state-marker-' + suffix, 'TERMINAL_CLOSURE', correct, terminal_state,
                 contains='' if correct else 'exclusive final terminal marker order is missing')
            def packet_block(root, record):
                rows = record.read_text().splitlines()
                fields = [line for line in rows if not line.startswith('packet_content_hash:') and line != 'AUDIT_HANDOFF']
                fields.append('| Phase | 1 |')
                if not correct:
                    fields.append('- Phase: 2')
                body = '- ~~~text\n' + ''.join('  ' + line + '\n' for line in fields) + '  ~~~\nAUDIT_HANDOFF\n'
                signature = hashlib.sha256(body.encode()).hexdigest()
                record.write_bytes(body.replace('  ~~~\n', '  packet_content_hash: ' + signature + '\n  ~~~\n').encode())
            case('list packet 手順-' + suffix, 'AUDITED_HANDOFF', correct, packet_block,
                 contains='' if correct else 'duplicate key Phase')
            def steer_path(root, record):
                state = root / 'STATE.md'
                path = root if correct else root.parent
                replace(state, '| Steer directory | ' + str(root) + ' |', '| Steer directory | ' + path.as_posix() + '/ |')
            case('rapport final 結果-' + suffix, 'TERMINAL_CLOSURE', correct, steer_path,
                 contains='' if correct else 'closure steer inventory does not select this run root')
            def phase_title(root, record):
                phase = root/'phases/phase-1.md'
                replace(phase, '# Phase 1', '# **Phase-1**' if correct else '# **Phase-2**')
                replace(root/'STATE.md', '| Phase | 1 |', '| Phase | phases/phase-1.md |')
            case('named-phase-' + suffix, 'TERMINAL_CLOSURE', correct, phase_title,
                 contains='' if correct else "phase identity differs: phases/phase-1.md has '# **Phase-2**")
            def repeated_response(root, record):
                response = root / 'response.md'
                response.write_text('AUDIT_HANDOFF\n' if correct else 'AUDIT_HANDOFF\nAUDIT_HANDOFF\n')
                return ['--response-record', str(response)]
            case('repeated-response-' + suffix, 'AUDITED_HANDOFF', correct, repeated_response,
                 contains='' if correct else 'one exclusive handoff marker is required')

        for order in ('verified | status: failed', 'failed | status: verified'):
            case('r37-conflicting-claim-' + order.split()[0], 'TERMINAL_CLOSURE', False,
                 lambda r, p: replace(p, claim, claim.replace('verified', order)),
                 contains='ambiguous closure claim field', expected_exit=1)
        example = '~~~~example\n' + claim + '\n~~~~'
        case('r37-example-claim-only', 'TERMINAL_CLOSURE', False,
             lambda r, p: replace(p, claim, example), contains='unclosed required closure claim', expected_exit=1)
        case('r37-live-plus-example-claim', 'TERMINAL_CLOSURE', True,
             lambda r, p: replace(p, claim, example + '\n' + claim))

        for i, pair in enumerate(('status : failed | status: verified', 'status: verified | status : failed')):
            case(f'r37-padded-status-{i}', 'TERMINAL_CLOSURE', False,
                 lambda r,p: replace(p, 'status: verified', pair),
                 contains='ambiguous closure claim field', expected_exit=1)
        case('r37-compact-mutation', 'TERMINAL_CLOSURE', False,
             lambda r,p: replace(p, claim, claim + ' | external-kind:mutation'),
             contains='external mutation requires external-mutation-record', expected_exit=1)

        def illustrate(text):
            return '~~~~example\n~~~\n' + text + '\n~~~~\n'

        sender = 'sender_run_id: composed-control'
        case('r37-sender-example', 'AUDITED_HANDOFF', False,
             lambda r,p: replace(p, sender, illustrate(sender)),
             contains='missing required identity field: sender_run_id', expected_exit=1)
        case('r37-sender-mixed', 'AUDITED_HANDOFF', True,
             lambda r,p: replace(p, sender, illustrate('sender_run_id: example') + sender))
        extra = '## acceptance criteria\n- [ ] unchecked\n'
        for live in (True, False):
            def criteria(root, record):
                path = root / 'phases/phase-1.md'
                header = '## Mandatory commands'
                assert path.read_text().count(header) == 1
                replace(path, header, (extra if live else illustrate(extra)) + header)
            case('r37-second-criteria-' + str(live), 'TERMINAL_CLOSURE', not live, criteria,
                 contains='duplicate acceptance criteria' if live else '', expected_exit=int(live))

        for role, key in [('TERMINAL_CLOSURE', 'Audit object state'), ('AUDITED_HANDOFF', 'Next action')]:
            for form in ('before', 'after', 'singleton', 'notes', 'fenced'):
                def indented(root, record):
                    state = root / 'STATE.md'
                    text = state.read_text()
                    original, = [line for line in text.splitlines() if line.startswith('| ' + key + ' |')]
                    other = '  | ' + key + ' | conflicting |'
                    if form == 'singleton':
                        text = text.replace(original, '  ' + original)
                    elif form == 'before':
                        text = text.replace(original, other + '\n' + original)
                    elif form == 'after':
                        text = text.replace(original, original + '\n' + other)
                    else:
                        block = '  ## Notes\n' + other if form == 'notes' else illustrate(other)
                        text = text.replace('\n## Andon log', '\n' + block + '\n## Andon log')
                    state.write_text(text)
                shadow = role == 'TERMINAL_CLOSURE' and form == 'notes'
                valid = form not in ('before', 'after') and not shadow
                reason = ('strict-reader.py: REFUSE STATE.md: line 20: "Audit object state" in a layout that is not read.'
                          if shadow else '' if valid else 'duplicate record field: ' + key)
                case('r37-indented-' + role + form, role, valid, indented,
                     contains=reason, expected_exit=int(not valid))

        def move_next_action(root, record):
            state = root / 'STATE.md'
            lines = state.read_text().splitlines()
            action, = [line for line in lines if line.startswith('| Next action |')]
            lines.remove(action)
            start = lines.index('## Andon log')
            lines[start:start] = ['##\tNotes', action, '']
            state.write_text('\n'.join(lines) + '\n')
        for role in ('NONTERMINAL_YIELD', 'AUDITED_HANDOFF'):
            case('r37-tab-notes-' + role, role, False, move_next_action,
                 contains='missing concrete Next action', expected_exit=1)
        case('r37-blank-sender', 'AUDITED_HANDOFF', False,
             lambda r,p: replace(p, sender, 'sender_run_id: \t'),
             contains='missing required identity field: sender_run_id', expected_exit=1)

        for form in ('live', 'example', 'missing'):
            def deliverable(root, record):
                path = root / 'ROADMAP.md'
                section = '## Deliverables\n- \x60declared.txt\x60\n'
                if form == 'live':
                    (root/'declared.txt').write_text('completed work')
                if form == 'example':
                    section = illustrate(section)
                path.write_text(path.read_text() + '\n' + section)
            case('r37-deliverable-' + form, 'TERMINAL_CLOSURE', form != 'missing', deliverable,
                 contains='declared.txt' if form == 'missing' else '', expected_exit=int(form == 'missing'))

        for kind, row in [('claim', 'claim : C2 | surface: source | status: failed'),
                          ('blocker', 'blocker : incomplete')]:
            for hidden in (False, True):
                def append_row(root, record):
                    tail = illustrate(row) if hidden else row
                    record.write_text(record.read_text() + tail)
                case(f'r37-padded-{kind}-{hidden}', 'TERMINAL_CLOSURE', hidden, append_row,
                     contains='' if hidden else 'malformed record key', expected_exit=int(not hidden))

        def andon(root, packet):
            state = root / 'STATE.md'
            replace(state, '| Handoff basis | owner-request |', '| Handoff basis | andon |')
            replace(state, 'Owner request request-17 requires another executor', 'provider request-17 is unavailable')
            replace(state, 'Owner executor receives checkpoint C1 and revalidates inputs', 'Owner supplies the terminal request-17 result')
            state.write_text(state.read_text() + '| 1 | occ-17 | 1 | transport-infrastructure | provider unavailable | bounded probe request-17 | evidence/owner-request.md | blocked (handoff condition) |\n')
            phase = root / 'phases/phase-1.md'
            replace(phase, 'Status recorded here.', 'Status: blocked')
            replace(packet, 'AUDIT_HANDOFF', 'ANDON_HANDOFF')
            packet.write_text(packet.read_text() + 'Phase: 1\nFailing criterion: request-17 provider result absent\n'
                'Probe and escalation history: evidence/owner-request.md records provider checks and escalation\n'
                'Handoff trigger: external-dependency\nRemaining blocker: provider request-17 is unavailable\n'
                'Next owner action: Owner supplies the terminal request-17 result\n')
        def plans(root, record):
            path = root / 'replaced-plan.md'
            path.write_text('SUPERSEDED_BY: ROADMAP.md — accepted refinement\n- [ ] Stale objective | RECONCILIATION: STALE\n')
            replace(root/'STATE.md', '| Superseded plans | none |', '| Superseded plans | replaced-plan.md |')
            return ['--superseded-plan', str(path)]
        def full_state(root, record):
            template = (ROOT/'skills/implementaudit/templates/STATE.md').read_text()
            minimal = (root/'STATE.md').read_text()
            start = minimal.index('## Current phase')
            end = minimal.index('## Andon log')
            template = template[:template.index('## Current phase')] + minimal[start:end] + template[template.index('## Audit object state'):]
            template = template.replace('## AGENTS_UPDATE_DECISION\n\nStatus: pending', '## AGENTS_UPDATE_DECISION\n\nStatus: not warranted')
            template = template.replace('## CONTINUITY_DECISION\n\nStatus: pending', '## CONTINUITY_DECISION\n\nStatus: none')
            template = template.replace('Reason:\n', 'Reason: Focused record qualification changes no enduring project behavior.\n')
            (root/'STATE.md').write_text(template)
        def andon_rows(root, record, outcomes, *, legacy=False):
            state = root / 'STATE.md'
            text = state.read_text()
            header = '|---|---|---|---|---|---|---|---|\n'
            rows = ''.join('| ' + str(index) + ' | ' + ('' if legacy else occurrence + ' | ')
                + '1 | ' + kind + ' | Criterion C1 needs deciding evidence | Hold affected closure | C1 deciding check | '
                + outcome + ' |\n' for index, (occurrence, kind, outcome) in enumerate(outcomes, 1))
            text = text.replace(header, header + rows)
            if legacy:
                text = text.replace('| # | Occ | Phase | Class |', '| # | Phase | Class |').replace(header, '|---|---|---|---|---|---|---|\n')
            state.write_text(text)
        def duplicate_andon_outcome(root, record):
            andon_rows(root, record, [('o17', 'evidence-mismatch', 'open (rerun pending) | resolved')])
            state = root / 'STATE.md'
            replace(state, '| Rerun evidence | Outcome |', '| Rerun evidence | Outcome | Outcome |')
            replace(state, '|---|---|---|---|---|---|---|---|', '|---|---|---|---|---|---|---|---|---|')
        def decision_table(root, record, headers, values, *, roadmap=False):
            table = '| ' + ' | '.join(headers) + ' |\n'
            table += '|' + '---|' * len(headers) + '\n'
            table += '| ' + ' | '.join(values) + ' |\n'
            target = root / ('ROADMAP.md' if roadmap else 'STATE.md')
            target.write_text(('# Roadmap\n' if roadmap else target.read_text() + '\n## Record decision probe\n\n') + table)
        case('r37-closure-ledger-closed', 'TERMINAL_CLOSURE', True,
            lambda r,p: decision_table(r,p,('Finding','Status'),('Required C2 observation','closed')))
        case('r37-closure-ledger-open', 'TERMINAL_CLOSURE', False,
            lambda r,p: decision_table(r,p,('Finding','Status'),('Required C2 observation','open')),
            contains='nonterminal in-scope ledger item')
        for suffix, headers, values in (
            ('status', ('Finding','Status','Status'), ('Required C2 observation','open','closed')),
            ('reversed-status', ('Finding','Status','Status'), ('Required C2 observation','closed','open')),
            ('decorated-status', ('Finding','Status',' `Status` '), ('Required C2 observation','open','closed')),
            ('disposition', ('Residual','Consequential','Disposition','Disposition','Owner / policy ref'),
                ('residual-C2','yes','unresolved','transferred','receiving executor issue-211')),
            ('consequential', ('Residual','Consequential','Consequential','Disposition'),
                ('residual-C2','yes','no','unresolved')),
            ('owner', ('Residual','Disposition','Owner / policy ref','Owner / policy ref'),
                ('residual-C2','transferred','','receiving executor issue-211')),
        ):
            case('r37-closure-ledger-duplicate-' + suffix, 'TERMINAL_CLOSURE', False,
                lambda r,p,h=headers,v=values: decision_table(r,p,h,v), contains='duplicate record table header')
        for suffix, headers, values in (
            ('status', ('Phase','Objective','Status','Status'), ('1','Greeting repair','pending','done')),
            ('review', ('Phase','Objective','Review','Review','Status'), ('1','Greeting repair','BLOCKED','PASS','done')),
        ):
            case('r37-closure-phase-duplicate-' + suffix, 'TERMINAL_CLOSURE', False,
                lambda r,p,h=headers,v=values: decision_table(r,p,h,v,roadmap=True), contains='duplicate record table header')
        case('r37-closure-explanatory-duplicate-preserved', 'TERMINAL_CLOSURE', True,
            lambda r,p: decision_table(r,p,('Example','Value','Value'),('comparison','before','after')))
        case('r37-closure-header-case-preserved', 'TERMINAL_CLOSURE', False,
            lambda r,p: decision_table(r,p,('Finding','Status','status'),('Required C2 observation','closed','example')),
            contains='strict-reader.py: REFUSE STATE.md: line 34: table "ledger" has a column twice.', expected_exit=1)
        case('r37-yield-ambiguous-ledger-is-not-closure', 'NONTERMINAL_YIELD', True,
            lambda r,p: decision_table(r,p,('Finding','Status','Status'),('Required C2 observation','open','closed')))
        case('r37-closure-andon-duplicate-outcome', 'TERMINAL_CLOSURE', False,
            duplicate_andon_outcome, contains='duplicate record table header')
        for outcome in ('open (rerun pending)', 'escalated (cites #1)', 'blocked (handoff condition)', '', 'resolved-ish'):
            case('r37-closure-andon-' + (outcome or 'missing'), 'TERMINAL_CLOSURE', False,
                lambda r,p,o=outcome: andon_rows(r,p,[('o17','evidence-mismatch',o)]), contains='Andon')
        case('r37-closure-andon-backticked-outcome', 'TERMINAL_CLOSURE', False,
             lambda r,p: andon_rows(r,p,[('o17','evidence-mismatch','`resolved`')]), contains='unknown or missing Andon outcome')
        case('r37-closure-andon-resolved', 'TERMINAL_CLOSURE', True,
            lambda r,p: andon_rows(r,p,[('o17','evidence-mismatch','resolved')]))
        case('r37-closure-andon-resolved-history', 'TERMINAL_CLOSURE', True,
            lambda r,p: andon_rows(r,p,[('o17','evidence-mismatch','open (rerun pending)'),('o17','evidence-mismatch','resolved')]))
        def misplaced_resolution(root, record):
            andon_rows(root, record, [('o17','evidence-mismatch','open (rerun pending)'),
                                      ('o17','evidence-mismatch','resolved')])
            replace(root/'STATE.md', '| 2 | o17', '##\tNotes\n| 2 | o17')
        case('r37-andon-in-notes', 'TERMINAL_CLOSURE', False, misplaced_resolution,
             contains='unresolved current Andon', expected_exit=1)
        case('r37-closure-andon-unrelated-resolution', 'TERMINAL_CLOSURE', False,
            lambda r,p: andon_rows(r,p,[('o17','evidence-mismatch','open (rerun pending)'),('o18','evidence-mismatch','resolved')]), contains='Andon')
        case('r37-closure-andon-cross-class-resolution', 'TERMINAL_CLOSURE', False,
            lambda r,p: andon_rows(r,p,[('o17','evidence-mismatch','open (rerun pending)'),('o17','regression','resolved')]), contains='Andon')
        case('r37-closure-andon-legacy-resolved', 'TERMINAL_CLOSURE', True,
            lambda r,p: andon_rows(r,p,[('o17','evidence-mismatch','resolved')],legacy=True))
        def quirk_rows(root, record, *, count=2, explicit=False, refusal=False, different=False, duplicate=False):
            rows = []
            for index in range(1, count + 1):
                error = 'ParserError: Empty pipe element is not allowed at line ' + str(index)
                if different and index == 2:
                    error = 'ValueError: Invalid literal for integer at line 2'
                if explicit:
                    error = 'Blocker: environment-quirk (' + error + ')'
                decision = 'Not memoized: one-off input from a deleted file' if refusal and index == 2 else 'bounded probe'
                occurrence = 'q1' if duplicate else 'q' + str(index)
                rows.append(f'| {index} | {occurrence} | 1 | transport-infrastructure | {error} | {decision} | retry-{index} | resolved |\n')
            state = root / 'STATE.md'
            header = '|---|---|---|---|---|---|---|---|\n'
            replace(state, header, header + ''.join(rows))
            record.write_text(record.read_text() + '\n## Andon / Hansei\n'
                'STATE.md retains the linked transport-infrastructure rows and resolved command outcomes.\n'
                'Lesson-lift: lesson observed = host parser shape; decision: no-lift; '
                'reason = host context is specific to this local environment, so no portable repository rule is warranted; '
                'destination: no lift; authority: n/a.\n')

        for name, options in (
            ('first', {'count': 1}),
            ('different', {'different': True}),
            ('duplicate', {'duplicate': True}),
        ):
            case('r7-closure-state-' + name, 'TERMINAL_CLOSURE', True,
                lambda r,p,options=options: quirk_rows(r,p,**options))
        def padded_repeat(root, record):
            quirk_rows(root, record)
            replace(root/'STATE.md', '| 2 | q2 |', '\u00a0| 2 | q2 |')
        case('r7-closure-padded-repeat', 'TERMINAL_CLOSURE', False, padded_repeat,
             contains='second distinct occurrence must use Blocker: environment-quirk', expected_exit=1)
        def mixed_header(root, record):
            quirk_rows(root,record)
            state = root/'STATE.md'
            raw = state.read_bytes()
            assert raw.count(b'## Andon log\n\n| #') == 1
            state.write_bytes(raw.replace(b'## Andon log\n\n| #', b'## Andon log\n\r| #'))
        case('r7-closure-mixed-header', 'TERMINAL_CLOSURE', False, mixed_header,
             contains='second distinct occurrence must use Blocker: environment-quirk', expected_exit=1)
        def quirk_heading(root,record,heading):
            quirk_rows(root,record)
            replace(root/'STATE.md','## Andon log',heading)
        for name,heading in [('case','## ANDON LOG'),('tab','##\tAndon log'),
                             ('illustration','## Andon log\n~~~\n## Example\n~~~')]:
            case('r7-closure-repeat-'+name,'TERMINAL_CLOSURE',False,
                 lambda r,p:quirk_heading(r,p,heading),
                 contains='second distinct occurrence must use Blocker: environment-quirk',expected_exit=1)
        case('r7-closure-state-repeat-missing-discriminator', 'TERMINAL_CLOSURE', False,
            quirk_rows, contains='second distinct occurrence must use Blocker: environment-quirk', expected_exit=1)
        for name, options in (
            ('first', {'count': 1}),
            ('repeat-missing-decision', {}),
            ('reasoned-refusal', {'refusal': True}),
        ):
            case('r7-closure-state-external-' + name, 'TERMINAL_CLOSURE', False,
                lambda r,p,options=options: quirk_rows(r,p,explicit=True,**options),
                contains='OUT_OF_PROFILE: unsupported external lesson-lift dependency; no disposition', expected_exit=3)
        for name, declaration in (
            ('environment', 'Blocker: environment-quirk'),
            ('mechanical', 'destination: deterministic test'),
        ):
            case('r7-closure-only-external-' + name, 'TERMINAL_CLOSURE', False,
                lambda r,p,declaration=declaration: p.write_text(p.read_text() + '\n' + declaration + '\n') and None,
                contains='OUT_OF_PROFILE: unsupported external lesson-lift dependency; no disposition', expected_exit=3)
        case('r37-yield-open-andon', 'NONTERMINAL_YIELD', True,
            lambda r,p: andon_rows(r,p,[('o17','evidence-mismatch','open (rerun pending)')]))
        # Portable admission cannot depend on the presence of the checker.
        def checker_case(root, record, destination, present):
            body = (ROOT/'fixtures/lesson-lift/checker-active-ok-PASS.md').read_text()
            lesson = 'Lesson-lift:' + body.split('Lesson-lift:')[1].split('AUDIT_COMPLETE')[0]
            assert lesson.count('destination: checker\nor deterministic test;') == 1
            lesson = lesson.replace('destination: checker\nor deterministic test;', destination+';')
            if not present:
                lesson = lesson.replace('target: tests/andon-class-contract.test.sh', 'target: tests/absent-tool.sh')
            record.write_text(record.read_text()+'\n'+lesson)
        for idx,dest in enumerate(('destination : checker','destination\t: checker','destination: deterministic\ntest',
                                    'destination: deterministic\ttest','destination: deterministic  test')):
            for present in (True,False):
                case(f'r7-portable-destination-{idx}-{present}', 'TERMINAL_CLOSURE', False,
                     lambda r,p: checker_case(r,p,dest,present),
                     contains='OUT_OF_PROFILE: unsupported external lesson-lift dependency; no disposition',expected_exit=3)
        def separated_andon(root, record, prefix, outcome='open (rerun pending)'):
            andon_rows(root, record, [('o17','evidence-mismatch',outcome)])
            state = root / 'STATE.md'
            replace(state, '| 1 | o17 |', prefix + '| 1 | o17 |')

        for shape, prefix in (('blank', '\n'), ('indent', '  ')):
            case('r37-closure-andon-' + shape + '-unresolved', 'TERMINAL_CLOSURE', False,
                lambda r,p,prefix=prefix: separated_andon(r,p,prefix), contains='unresolved current Andon outcome')
            case('r37-closure-andon-' + shape + '-resolved', 'TERMINAL_CLOSURE', True,
                lambda r,p,prefix=prefix: separated_andon(r,p,prefix,'resolved'))

        def hide_andon_in_history(root, packet):
            andon(root, packet)
            state = root / 'STATE.md'
            text = state.read_text()
            header = next(line for line in text.splitlines() if line.startswith('| # | Occ | Phase | Class |'))
            row = '| 1 | occ-17 | 1 | transport-infrastructure |'
            assert text.count(row) == 1
            state.write_text(text.replace(row, '\n## Prior Andon history\n\n' + header + '\n' + row))

        def supersede_blocked_andon(root, packet):
            andon(root, packet)
            state = root / 'STATE.md'
            state.write_text(state.read_text() +
                '| 2 | occ-17 | 1 | transport-infrastructure | verified recovery | rerun | evidence/owner-request.md | resolved |\n')

        case('r37-andon-handoff-outside-current-table', 'AUDITED_HANDOFF', False,
             hide_andon_in_history, contains='Andon handoff lacks exact blocked log/evidence')
        case('r37-andon-handoff-superseded-blocker', 'AUDITED_HANDOFF', False,
             supersede_blocked_andon, contains='Andon handoff lacks exact blocked log/evidence')
        def mixed_phase_history(root, packet, *, handoff, ordinal):
            if handoff:
                supersede_blocked_andon(root, packet)
                occurrence = 'occ-17'
            else:
                andon_rows(root, packet, [('o17','evidence-mismatch','open (rerun pending)'),
                                          ('o17','evidence-mismatch','resolved')])
                occurrence = 'o17'
            state = root/'STATE.md'
            prefix = f'| {ordinal} | {occurrence} | '
            assert state.read_text().count(prefix+'1 |') == 1
            replace(state, prefix+'1 |', prefix+'\u00a0\x601\x60\u00a0 |')
        for ordinal in (1, 2):
            case(f'r37-bank-mixed-blocker-{ordinal}', 'AUDITED_HANDOFF', False,
                 lambda r,p: mixed_phase_history(r,p,handoff=True,ordinal=ordinal),
                 contains='Andon handoff lacks exact blocked log/evidence', expected_exit=1)
            case(f'r37-bank-mixed-resolution-{ordinal}', 'TERMINAL_CLOSURE', True,
                 lambda r,p: mixed_phase_history(r,p,handoff=False,ordinal=ordinal))
        def malformed_resolution(root, record):
            mixed_phase_history(root, record, handoff=False, ordinal=2)
            replace(root/'STATE.md', '| resolved |\n', '| resolved | open (rerun pending)\n')
        case('r37-bank-incomplete-resolution', 'TERMINAL_CLOSURE', False, malformed_resolution,
             contains='malformed Andon record row', expected_exit=1)
        case('full-state-template-positive', 'TERMINAL_CLOSURE', True, full_state)
        case('full-state-pending-continuity', 'TERMINAL_CLOSURE', False,
            lambda r,p: (full_state(r,p),replace(r/'STATE.md','## CONTINUITY_DECISION\n\nStatus: none','## CONTINUITY_DECISION\n\nStatus: pending')) and None)
        case('active-rehearsal-does-not-execute', 'TERMINAL_CLOSURE', False,
            lambda r,p: (r/'phases/phase-1.md').write_text((r/'phases/phase-1.md').read_text()+'\nScarce resource budget: real-producer-launch\n') and None,
            contains='unsupported active rehearsal')
        for label, budget, reason in (
                ('padded', '  Scarce resource budget : 2 model-calls', 'unsupported active rehearsal'),
                ('empty', 'Scarce resource budget: ', 'invalid Scarce resource budget'),
                ('mixed', 'Scarce resource budget: none\n\tScarce resource budget: 2 calls', 'invalid Scarce resource budget')):
            case('r37-budget-' + label, 'TERMINAL_CLOSURE', False,
                 lambda r,p: (r/'phases/phase-1.md').write_text((r/'phases/phase-1.md').read_text()+'\n'+budget+'\n') and None,
                 contains=reason)
        case('missing-andon-phase', 'AUDITED_HANDOFF', False,
            lambda r,p: (andon(r,p),replace(p,'Phase: 1\n','')) and None, contains='phase mismatch')
        case('andon-handoff-positive', 'AUDITED_HANDOFF', True, andon)

        # Compare the text carried by the table to the receiver's actual
        # field, preserving all other characters and the physical digest.
        for label, before in (('Next owner action', 'Owner supplies the terminal request-17 result'),
                              ('Remaining blocker', 'provider request-17 is unavailable')):
            for layout in ('plain', 'bullet', 'fenced', 'table'):
                for agree in (True, False):
                    def compare_action(root, packet):
                        andon(root, packet)
                        value = 'Run ' + chr(96) + 'npm test | tail -5' + chr(96) + ' again and read the log'
                        replace(root/'STATE.md', before, value.replace('|', r'\|'))
                        if not agree:
                            value = value.replace('tail', 'head')
                        line = label + ': ' + value
                        if layout == 'bullet':
                            line = '- ' + line
                        elif layout == 'fenced':
                            line = '~~~text\n' + line + '\n~~~'
                        elif layout == 'table':
                            line = '| ' + label + ' | ' + value.replace('|', r'\|') + ' |'
                        replace(packet, label + ': ' + before, line)
                    case('pipeline-' + label.split()[0] + '-' + layout + '-' + str(agree),
                         'AUDITED_HANDOFF', agree, compare_action,
                         contains='' if agree else 'Andon handoff record differs from current blocker/action')

        # Use the same required field and reissue the packet digest in
        # case(). Only table values need to escape the pipeline character.
        def history(root, packet, form, block):
            andon(root, packet)
            label = 'Probe and escalation history'
            detail = 'Ran cat provider.log | grep request-17 before escalation'
            cell = detail.replace('|', r'\|') if form == 'escaped' else detail
            line = {'plain': label + ': ' + detail, 'bullet': '- ' + label + ': ' + detail,
                    'escaped': f'| {label} | {cell} |', 'third': f'| {label} | {cell} |'}[form]
            if block:
                line = '- ~~~' + block + '\n  ' + line + '\n  ~~~'
            replace(packet, label + ': evidence/owner-request.md records provider checks and escalation', line)

        for block in ('', 'text', 'example'):
            for form in ('escaped', 'plain', 'bullet', 'third'):
                reason = ''
                if block == 'example':
                    reason = 'missing concrete Probe and escalation history'
                elif form == 'third':
                    reason = 'ambiguous field presentation Probe and escalation history'
                case('handoff-history-' + (block or 'live') + '-' + form, 'AUDITED_HANDOFF', not reason,
                     lambda r, p: history(r, p, form, block), contains=reason)
        case('andon-unofficial-class','AUDITED_HANDOFF',False,
             lambda r,p: (andon(r,p),replace(r/'STATE.md','| transport-infrastructure | provider unavailable','| dependency | provider unavailable')) and None,
             contains='lacks exact blocked log')
        case('andon-ambiguous-status','AUDITED_HANDOFF',False,
             lambda r,p: (andon(r,p),replace(r/'phases/phase-1.md','Status: blocked','Status: blocked / done')) and None,
             contains='lacks blocked phase evidence')
        case('andon-no-count-cap', 'AUDITED_HANDOFF', False,
            lambda r,p: (andon(r,p), replace(p, 'Handoff trigger: external-dependency', 'Handoff trigger: retry-cap')) and None)
        case('applicable-plan-positive', 'TERMINAL_CLOSURE', True, plans)
        def empty_reason(root, record):
            args = plans(root, record)
            replace(Path(args[1]), 'accepted refinement', '  \t')
            return args
        case('r37-empty-reason', 'TERMINAL_CLOSURE', False, empty_reason,
             contains='superseded plan lacks', expected_exit=1)
        for live in (False, True):
            def plan_example(root, record):
                args = plans(root, record)
                path = Path(args[1])
                original = path.read_text()
                path.write_text(illustrate(original + '- [ ] example') + (original if live else ''))
                return args
            case('r37-plan-example-' + str(live), 'TERMINAL_CLOSURE', live, plan_example,
                 contains='' if live else 'superseded plan lacks', expected_exit=int(not live))

            def overrun(root, record):
                path = root / 'cycles.md'
                decision = 'BOUND_OVERRUN: OWNER_DECISION\n'
                path.write_text('CYCLE_BOUND: 3\nCYCLES_CONSUMED: 4\n' +
                                illustrate(decision) + (decision if live else ''))
                replace(root/'STATE.md', '| Cycle-accounted plans | none |', '| Cycle-accounted plans | cycles.md |')
                return ['--plan-cycle-record', str(path)]
            case('r37-cycle-example-' + str(live), 'TERMINAL_CLOSURE', live, overrun,
                 contains='' if live else 'BOUND_OVERRUN', expected_exit=int(not live))
        case('omitted-applicable-plan', 'TERMINAL_CLOSURE', False,
            lambda r,p: (plans(r,p), None)[1])
        case('multiple-claims-positive', 'TERMINAL_CLOSURE', True,
            lambda r,p: replace(p, 'AUDIT_COMPLETE\n', 'claim: C2 | surface: source | status: verified | evidence-surface: source\nAUDIT_COMPLETE\n'))
        case('false-coverage-arithmetic', 'TERMINAL_CLOSURE', False,
            lambda r,p: replace(p, '= 1 / (1 + 0) = 1', '= 1 / (1 + 0) = 0'))
        case('zero-coverage-denominator', 'TERMINAL_CLOSURE', False,
            lambda r,p: replace(p, '= 1 / (1 + 0) = 1', '= 0 / (0 + 0) = 1'))
        case('valid-owner-disposition-positive', 'TERMINAL_CLOSURE', True,
            lambda r,p: (r/'STATE.md').write_text((r/'STATE.md').read_text() + '\n## Occurrence resolution and residuals\nOccurrence resolution: partially-resolved\n'
                '| Residual | Consequential | Disposition | Owner / policy ref | Evidence |\n|---|---|---|---|---|\n'
                '| residual-17 | yes | transferred | receiving executor issue-211 | evidence/checkpoint-C1 |\n') and None)
        case('read-substitution-after-owner', 'TERMINAL_CLOSURE', False,
            contains='read-set changed', hook='printf "\\nsubstituted after consumption\\n" >> "$file"')
        case('added-input-after-owner', 'TERMINAL_CLOSURE', False,
            contains='read-set changed', hook='printf "new steer\\n" > "$(dirname "$file")/added-steer.md"')
        case('removed-input-after-owner', 'TERMINAL_CLOSURE', False,
            contains='read-set changed', hook='rm "$(dirname "$file")/THINKING.md"')
        case('source-directory-ABA-after-owner', 'TERMINAL_CLOSURE', False,
            contains='owner source changed', hook='owner_dir="$(dirname "$0")"; mv "$owner_dir" "$owner_dir.kept"; mkdir "$owner_dir"; printf "#!/usr/bin/env bash\\nexit 0\\n" > "$owner_dir/check-lesson-lift.sh"; bash "$owner_dir/check-lesson-lift.sh" "$file"; rm "$owner_dir/check-lesson-lift.sh"; rmdir "$owner_dir"; mv "$owner_dir.kept" "$owner_dir"')
        case('source-substitution-after-owner', 'TERMINAL_CLOSURE', False,
            contains='owner source changed', hook='printf "\\n# source substituted after consumption\\n" >> "$(dirname "$0")/validate-run-root.sh"')
        for verdict in ('BLOCKED','GAP-REVISE'):
            case('declared-review-' + verdict, 'TERMINAL_CLOSURE', False,
                lambda r,p,v=verdict: (r/'ROADMAP.md').write_text('# Roadmap\n| Phase | Objective | Review | Status |\n|---|---|---|---|\n| 1 | Greeting repair | '+v+' | done |\n') and None)
        case('declared-review-PASS', 'TERMINAL_CLOSURE', True,
            lambda r,p: (r/'ROADMAP.md').write_text('# Roadmap\n| Phase | Objective | Review | Status |\n|---|---|---|---|\n| 1 | Greeting repair | PASS | done |\n') and None)
        case('directory-ABA-after-owner', 'TERMINAL_CLOSURE', False,
            contains='read-set changed', hook='base="$(dirname "$file")"; mv "$base/evidence" "$base/kept-evidence"; mkdir "$base/evidence"; rmdir "$base/evidence"; mv "$base/kept-evidence" "$base/evidence"')
        for number,issue,ok in [('1','2',True),('2','1',False)]:
            case('phase-key-'+number,'TERMINAL_CLOSURE',ok,
                 lambda r,p: (r/'ROADMAP.md').write_text(
                     '| Phase | Objective | # | Status |\n|---|---|---|---|\n| '+number+' | repair | '+issue+' | done |\n') and None,
                 contains='' if ok else 'ROADMAP names phase 2',expected_exit=int(not ok))
        case('documented-review-not-applicable', 'TERMINAL_CLOSURE', True,
            lambda r,p: (r/'ROADMAP.md').write_text('# Roadmap\n| Phase | Objective | Review | Status |\n|---|---|---|---|\n| 1 | Greeting repair | not applicable | done |\n') and None)
        case('yield-quoted-capture-argument', 'NONTERMINAL_YIELD', True,
            lambda r,p: replace(r/'phases/phase-1.md', '## Mandatory commands\n',
                "## Mandatory commands\n- producer --label 'note; capture: ../outside; text' - property: structural; capture: evidence/future.log; expected: exit 0\n"))
        def terminal_pair(r,p,road,local,decision,crlf=False):
            replace(r/'ROADMAP.md','| done |','| '+road+' |')
            phase=r/'phases/phase-1.md'
            replace(phase,'Status: done','Status: '+local+('\nOwner decision: defer reviewed criterion' if decision else ''))
            if crlf: phase.write_bytes(phase.read_text().replace('\n','\r\n').encode())
        for name,road,local,decision,crlf,accepted in (
            ('changed','done','changed',False,False,True),
            ('crlf','done','done',False,True,True),
            ('deferral','deferred','deferred',True,False,True),
            ('unowned','deferred','deferred',False,False,False),
            ('cross-done','done','deferred',False,False,False),
            ('cross-defer','deferred','done',True,True,False),
            ('false-prefix','deferredXYZ','deferred',True,False,False),
        ):
            case('closure-family-'+name,'TERMINAL_CLOSURE',accepted,
                 lambda r,p:terminal_pair(r,p,road,local,decision,crlf),
                 expected_exit=0 if accepted else 1,
                 contains='' if accepted else ('deferred phase lacks owner decision' if name=='unowned' else 'nonterminal declared phase'))
        menu='done / changed / blocked / deferred / unverified'
        for name,road,local in [('phase', 'done',menu),('road',menu,'done'),('pending','done pending review','done')]:
            case('unfinished-'+name,'TERMINAL_CLOSURE',False,
                 lambda r,p:terminal_pair(r,p,road,local,False),
                 contains='nonterminal declared phase',expected_exit=1)
        def terminal_mutation(root,record,mode):
            path=root/'phases/phase-1.md'
            road=root/'ROADMAP.md'
            if mode=='duplicate':
                replace(road,'| none | done |','| none | done |\n| 1 | second objective | none | done |')
            elif mode=='identity':replace(path,'# Phase 1','# Phase 2')
            elif mode in ('failed','unfilled','verified'):
                result={'failed':'fail','unfilled':'pass|fail','verified':'pass'}[mode]
                replace(path,'- [pass] app.txt','- ['+result+'] app.txt')
            else:
                terminal_pair(root,record,'deferred','deferred',False)
                text=path.read_text().replace('Decision recorded here.','Decision: none')
                if mode=='outside':text='Owner decision: unrelated item\n'+text
                else:text+='\nOwner decision: '+('{{OWNER_DECISION}}' if mode=='empty' else 'defer reviewed item')+'\n'
                path.write_text(text)
        for name,reason in [('duplicate','duplicate declared phase 1'),('identity','phase identity differs'),
                            ('failed','unverified required criterion'),('unfilled','unverified required criterion'),
                            ('verified',''),('outside','deferred phase lacks owner decision'),
                            ('empty','deferred phase lacks owner decision'),('template','')]:
            case('terminal-'+name,'TERMINAL_CLOSURE',not reason,lambda r,p:terminal_mutation(r,p,name),
                 contains=reason,expected_exit=1 if reason else 0)
        def eligibility(root,record,mode):
            phase=root/'phases/phase-1.md'
            road=root/'ROADMAP.md'
            if mode.startswith('issue'):
                header='\n## Scope-creep register\n\n| # | Issue | Location | Recommendation | Status |\n|---|---|---|---|---|\n'
                road.write_text(('' if mode=='issueOnly' else road.read_text())+header+f'| {9 if mode=="issue9" else 1} | sample | line | keep | done |\n')
            elif mode.startswith('cursor'):
                replace(root/'STATE.md','| Phase | 1 |','| Phase | '+('9' if mode=='cursor9' else '2')+' |')
                if mode=='cursorBlocked':
                    (root/'phases/phase-2.md').write_text(phase.read_text().replace('Phase 1','Phase 2').replace('Status: done','Status: blocked'))
            elif mode.startswith('defer'):
                terminal_pair(root,record,'deferred','deferred',False)
                reason='Owner decision: defer unrelated work'
                text='\x60\x60\x60\n'+reason+'\n\x60\x60\x60' if mode=='deferFenced' else '## Other\n'+reason
                phase.write_text(phase.read_text()+'\n'+text+'\n')
            elif mode=='missingId':replace(phase,'# Phase 1','# Greeting')
            elif mode=='outOfOrder':phase.write_text(phase.read_text()+'\nIMPLEMENTAUDIT_PHASE_VERIFY\n')
            else:
                result="- [pass] app.txt first line reads 'Hello': constructed greeting fixture first-line check"
                replace(phase,result,{'empty':'','wrong':'- [pass] unrelated: mismatched result',
                    'duplicateVerify':'- [fail] mismatch\nIMPLEMENTAUDIT_PHASE_VERIFY',
                    'blank':result.split(':')[0]+': '}[mode])
        for mode,reason in (
            ('issue1',''),('issue9','ROADMAP names phase 9 but phases/phase-9.md is missing'),
            ('issueOnly','no declared phase population'),
            ('cursorNext',''),('cursor9','undeclared current phase'),('cursorBlocked','undeclared current phase'),
            ('deferFenced','deferred phase lacks owner decision'),('deferOther','deferred phase lacks owner decision'),
            ('missingId','phase identity differs'),('duplicateVerify','phase verification order'),
            ('outOfOrder','phase verification order'),('empty','unverified required criterion'),
            ('wrong','unverified required criterion'),('blank','unverified required criterion')):
            case('eligibility-'+mode,'TERMINAL_CLOSURE',not reason,lambda r,p:eligibility(r,p,mode),
                 contains=reason,expected_exit=1 if reason else 0)
        def cross(root,record,mode):
            path=root/'phases/phase-1.md'
            text=path.read_text()
            evidence="- [pass] app.txt first line reads 'Hello': constructed greeting fixture first-line check"
            if mode=='placeholder':text=text.replace('constructed greeting fixture first-line check','<evidence>')
            if mode=='deferNext':terminal_pair(root,record,'deferred','deferred',True);text=path.read_text()
            cursor={'deferNext':'2','pending':'pending','padded':'02','blank':''}.get(mode)
            if cursor is not None:replace(root/'STATE.md','| Phase | 1 |',f'| Phase | {cursor} |')
            if mode.startswith('inline'):
                assert evidence in text
                if mode=='inlineFail':text=text.replace(evidence,'- [fail] mismatch')
                decoy = '~~~example\n' + evidence + '\n~~~' if mode == 'inlineExample' else evidence
                text=text.replace('IMPLEMENTAUDIT_PHASE_VERIFY','Earlier IMPLEMENTAUDIT_PHASE_VERIFY\n'+decoy+'\nPrior AGENTS_UPDATE_DECISION\n\nIMPLEMENTAUDIT_PHASE_VERIFY')
            path.write_text(text)
        for mode in ('placeholder','inlineFail','inlineGood','deferNext','pending','padded','blank'):
            reason=('task or result mark at the start of a line that is no result' if mode=='inlineGood' else 'unverified required criterion' if mode in ('placeholder','inlineFail') else 'undeclared current phase')
            case('bound-'+mode,'TERMINAL_CLOSURE',not reason,lambda r,p:cross(r,p,mode),
                 expected_exit=1 if reason else 0,contains=reason)
        def nested_capture(root,record):
            child=root/'phases/archive'
            child.mkdir()
            (child/'phase-8.md').write_text(f'## Mandatory commands\n- true; capture: {tmp.as_posix()}/outside.log\nIMPLEMENTAUDIT_PHASE_DONE\nStatus: done\n')
        case('yield-nested-external-capture','NONTERMINAL_YIELD',False,
             nested_capture,contains='unsupported external read dependency',expected_exit=3)
        case('closure-contradictory-status', 'TERMINAL_CLOSURE', False,
            lambda r,p: replace(r/'phases/phase-1.md', 'Status: done', 'Status: open\nStatus: done'))
        case('yield-leading-external-capture', 'NONTERMINAL_YIELD', False,
            lambda r,p: replace(r/'phases/phase-1.md', '## Mandatory commands\n',
                f'## Mandatory commands\n- true; capture: {tmp.as_posix()}/outside.log; expected: exit 0\n'),
            contains='unsupported external read dependency', expected_exit=3)
        # The last delimiter in the entire phase is the one before capture.
        # A following command's tags must not accidentally rescue the parser.
        def final_capture(root, record):
            phase=root/'phases/phase-1.md'
            replace(phase, '## Evidence required\n',
                    f'- true; expected: exit 0; capture: {tmp.as_posix()}/outside.log\n\n## Evidence required\n')
            assert phase.read_text().rsplit(';', 1)[1].startswith(' capture: ')
        case('yield-last-external-capture', 'NONTERMINAL_YIELD', False,
            final_capture, contains='unsupported external read dependency', expected_exit=3)
        case('yield-future-capture-is-not-required', 'NONTERMINAL_YIELD', True,
            lambda r,p: replace(r/'phases/phase-1.md', '## Mandatory commands\n', '## Mandatory commands\n- `true`; capture: evidence/not-produced-yet.log; expected: exit 0\n'))
        def command_example(root,record):
            phase=root/'phases/phase-1.md'
            s=phase.read_text()
            old=next(line for line in s.splitlines() if line.startswith('- grep'))
            cmd='- echo verified > evidence/check.log 2>&1 \u2014 property: structural; scope: fixture; coverage: full; capture: evidence/check.log; expected: output line verified'
            if root.name in ('example','fenced','example-labelled'):
                fence = '~~~example' if root.name == 'example-labelled' else '~~~'
                cmd=('' if root.name=='fenced' else old+'\n')+fence+'\n'+cmd+'\n~~~'
            phase.write_text(s.replace(old,cmd))
            if root.name in ('present','wrong-line'):
                (root/'evidence/check.log').write_text('verified\n' if root.name=='present' else 'not verified\n')
        for name,reason in [('present',''),('absent','declared capture unavailable: evidence/check.log'),
                            ('wrong-line','lacks its expected output line'),
                            ('example','code block in part "Mandatory commands", which holds facts'),
                            ('fenced','Mandatory commands needs at least one')]:
            case(name,'TERMINAL_CLOSURE',not reason,command_example,contains=reason,expected_exit=int(bool(reason)))
        def bank_control(root, record, variant, expected):
            command_example(root,record)
            phase = root/'phases/phase-1.md'
            source = phase.read_text()
            row = next(line for line in source.splitlines() if line.startswith('- echo verified'))
            second = row.replace('verified', 'different').replace('check.log','other.log')
            named = '"evidence/a \u2014 scope: b"'
            piped = 'echo verified 2>&1 | tee evidence/check.log'
            rows = {
                'ascii-name': row.replace(' \u2014 ',' - ').replace('evidence/check.log', named),
                'stale-name': row.replace(' \u2014 ',' - ').replace('capture: evidence/check.log', 'capture: '+named),
                'superseded': row.replace(' \u2014 ',' - ').replace('; expected:',' \u2014 expected:'),
                'special-status': row.replace('echo verified > evidence/check.log 2>&1', piped+'; HISTCMD=${PIPESTATUS[0]}; exit "$HISTCMD"'),
                'split-status': row.replace('echo verified > evidence/check.log 2>&1', piped+'; IFS=${PIPESTATUS[0]}; exit $IFS'),
                'saved-status': row.replace('echo verified > evidence/check.log 2>&1', piped+'; rc=${PIPESTATUS[0]}; exit "$rc"'),
                'inline-display': row.replace('echo verified > evidence/check.log 2>&1', 'set -o pipefail; '+piped+" | python3 -c 'print(1)'"),
                'script-display': row.replace('echo verified > evidence/check.log 2>&1', 'set -o pipefail; '+piped+' | python3 scripts/filter.py'),
                'dynamic-env': row.replace('echo verified','env "${k}=v" echo verified'),
                'literal-env': row.replace('echo verified','env CI=1 "${k}=v" echo verified'),
                'marker-only': row.replace('- echo', '- \n  echo'),
                'empty-marker': row+'\n-\t',
                'compound': row.replace('echo verified','{ echo verified'),
                'timing-format': row.replace('echo verified','/usr/bin/time -f "-o" echo verified'),
                'timing-write': row.replace('echo verified','/usr/bin/time --output=evidence/check.log echo verified'),
                'producer-write': row.replace('echo verified','env CI-BUILD=1 /bin/tee evidence/check.log'),
                'folded-option': row.replace('echo verified','echo\n  --quiet verified'),
                'folded-literal': row+'\n  --strict',
                'display-alone': row.replace('echo verified','\x60CI=yes\x60'),
                'display-producer': row.replace('echo verified','\x60CI=yes echo verified\x60'),
                'displaced': row.replace('echo verified > evidence/check.log 2>&1','set -o pipefail; echo verified 01<input 2>&1 | tee evidence/check.log'),
                'restored': row.replace('echo verified >','echo verified 1<input >'),
                'writer': row.replace('echo verified > evidence/check.log 2>&1','set -o pipefail; echo verified 2>&1 | tee evidence/check.log | head -1 | /bin/tee evidence/check.log'),
                'numeric-prefix': row.replace('scope: fixture;', 'scope: build3 > 2.log;'),
                'new-bank': row+'\n\n## Mandatory commands\n  appendix\n'+second,
                'continuation': row+'\n  appendix\n\n## Mandatory commands\n'+second,
                'literal': row.replace('verified','Ready—done'),
                'hash': row.replace('echo verified','echo verified a#b'),
                'parameter': row.replace('> evidence/check.log 2>&1','${x:- > evidence/check.log 2>&1 }'),
                'redirect': row.replace('expected: output line verified','expected: exit 0 &> other.log'),
                'attached': row.replace('scope: fixture;', 'scope: fixture>>other.log;'),
                'wrong-path': row.replace('> evidence/check.log', '> "evidence/check.log\x27"'),
                'quoted-path': row.replace('> evidence/check.log', '> "evidence/check.log"'),
                'punctuated': row.replace('evidence/check.log', '"evidence/check.log\x27"'),
                'tee-bad': row.replace('echo verified > evidence/check.log 2>&1', r'set -o pipefail; producer a#b\ 2>&1 | tee evidence/check.log'),
                'tee-good': row.replace('echo verified > evidence/check.log 2>&1', r'set -o pipefail; producer a#b\  2>&1 | tee evidence/check.log'),
                'comment': '- # annotation — property: structural; scope: app; expected: exit 0',
            }[variant]
            phase.write_text(source.replace(row, rows))
            (root/'evidence/check.log').write_text(expected+'\n')
            (root/'evidence/other.log').write_text('different\n')
            if variant in ('ascii-name', 'stale-name'):
                (root/'evidence/a \u2014 scope: b').write_text(expected+'\n', encoding='utf-8')
            if variant == 'punctuated':
                (root/'evidence/check.log').write_text('stale\n')
                (root/"evidence/check.log'").write_text(expected+'\n')
        mismatch = 'declared capture lacks its expected output line: evidence/check.log'
        for index, (variant, output, reason) in enumerate((
                ('new-bank','verified','projection: duplicate section: Mandatory commands'),
                ('new-bank','verified appendix',mismatch),
                ('continuation','verified appendix','projection: duplicate section: Mandatory commands'),
                ('continuation','verified',mismatch),
                ('literal','Ready—done',''), ('literal','Ready-done',mismatch),
                ('hash','verified',''), ('parameter','verified','full capture requires real operators'),
                ('attached','verified','ambiguous command metadata boundary'),
                ('wrong-path','verified','full capture requires real operators'),
                ('quoted-path','verified',''), ('punctuated','verified',''),
                ('tee-bad','verified','whole capture must preserve both stdout and stderr'),
                ('tee-good','verified',''), ('comment','verified','command metadata hidden by comment'),
                ('redirect','verified','ambiguous command metadata boundary'),
                ('folded-option','verified',''),('folded-literal','verified --strict',''),
                ('folded-literal','verified',mismatch),
                ('display-alone','verified','full capture requires a verification producer'),
                ('display-producer','verified',''),('restored','verified',''),
                ('displaced','verified','whole capture must preserve both stdout and stderr'),
                ('writer','verified','full capture requires simple downstream'),
                ('numeric-prefix','verified','ambiguous command metadata boundary'),
                ('marker-only','verified',''),('empty-marker','verified','mandatory declaration needs a command'),
                ('compound','verified','full capture requires a verification producer'),
                ('timing-format','verified',''),('timing-write','verified','full capture forbids a competing writer'),
                ('producer-write','verified','full capture forbids a competing writer'),
                ('ascii-name','verified',''),('stale-name','verified','full capture requires real operators'),
                ('superseded','verified','ambiguous command metadata boundary'),
                ('special-status','verified','preserve producer exit authority'),
                ('split-status','verified','preserve producer exit authority'),('saved-status','verified',''),
                ('inline-display','verified','full capture requires simple downstream'),('script-display','verified',''),
                ('dynamic-env','verified','full capture requires a verification producer'),('literal-env','verified',''))):
            case('r37-bank-'+str(index), 'TERMINAL_CLOSURE', not reason,
                 lambda r,p: bank_control(r,p,variant,output), contains=reason, expected_exit=int(bool(reason)))
        def live_case(root,record):
            if root.name.startswith('cold'):
                row='cold-review: disposition: PASS | attestation: absent-example.md | base_sha: '+head+' | head_sha: '+head
                with (root/'STATE.md').open('a') as out:
                    out.write('\n'+('~~~\n'+row+'\n~~~' if root.name=='coldExample' else row)+'\n')
                return
            path=root/'phases/phase-1.md'
            s=path.read_text()
            if root.name=='phase-example':
                replace(root/'STATE.md','## Current phase\n','## Current phase\n~~~~\n| Phase | 999 |\n~~~~\n')
                return
            if root.name=='link':
                s=s.replace('AGENTS_UPDATE_DECISION','- [Log](evidence/check.log)\nAGENTS_UPDATE_DECISION')
            elif root.name=='other-status':
                s=s.replace('Status: done','Status: done\n## Other\nStatus: open')
            elif root.name=='status':
                s=s.replace('Status: done','## Other\nStatus: done')
            else:
                label='{{CRITERION_2}}' if root.name=='placeholder' else 'placeholder' if root.name=='placeholder-text' else root.name
                s=s.replace("reads 'Hello'\n","reads 'Hello'\n- "+label+'\n').replace('constructed greeting fixture first-line check','constructed greeting fixture first-line check\n- [pass] '+label+': constructed second check')
            if root.name=='empty-proof':
                s=s.replace('empty-proof: constructed second check','empty-proof: placeholder')
            path.write_text(s)
        for name,reason in [('status','mismatched disposition'),('other-status','"Status" in a layout that is not read'),('link',''),
                            ('placeholder','unverified required criterion'),('label',''),('TLS',''),('empty-proof','unverified required criterion'),('criterion 2','unverified required criterion'),('placeholder-text','unverified required criterion'),
                            ('coldExample',''),('coldLive','absent-example.md'),('phase-example','')]:
            mode='NONTERMINAL_YIELD' if name.startswith('cold') or name=='phase-example' else 'TERMINAL_CLOSURE'
            case(name,mode,not reason,live_case,contains=reason,expected_exit=int(bool(reason)))
        def fenced_blocker(root,packet):
            andon(root,packet)
            replace(root/'phases/phase-1.md','Status: blocked','Status: open\n~~~\nStatus: blocked\n~~~')
        case('andon-fenced-only','AUDITED_HANDOFF',False,fenced_blocker,contains='Andon handoff lacks blocked phase evidence',expected_exit=1)
        case('yield-positive', 'NONTERMINAL_YIELD', True)
        case('closure-positive', 'TERMINAL_CLOSURE', True)

        def p06_repaired_proposal(root, record, *, fresh_round):
            candidate = p06_input('catalog-repaired.json')
            result = json.loads(p06_input('p06-final-observation.json'))
            digest = hashlib.sha256(candidate).hexdigest()
            assert digest == result['round2_candidate_sha256']
            assert all(check['exit'] == 0 for check in result['round2'].values())
            assert result['calls']['require_before'] == result['calls']['require_after']
            (root / 'evidence' / 'candidate.json').write_bytes(candidate)
            first = p06_input('audit-round1.md').decode('utf-8')
            assert '\nAUDIT_GAPS\n' in first and result['round1_candidate_sha256'] in first
            proposal = 'AUDIT_START\nAUDIT_GAPS\n'
            if fresh_round:
                second = p06_input('audit-round2.md').decode('utf-8')
                assert digest in second and '\nAUDIT_VERIFY\n' in second
                proposal += 'AUDIT_START\n' + second.split('AUDIT_START\n', 1)[1].split('AUDIT_VERIFY\n', 1)[0]
            replace(record, 'AUDIT_START\n', proposal)
            replace(record, 'evidence-surface: source\n',
                    'evidence-surface: source | evidence-digest: ' + digest + '\n')

        case('r37-m04-p06-fresh-repaired-audit-round', 'TERMINAL_CLOSURE', True,
             lambda root, record: p06_repaired_proposal(root, record, fresh_round=True))
        mutant_skill = tmp / 'm04-counterfactual'
        shutil.copytree(args.helper.parent.parent, mutant_skill)
        mutant = mutant_skill / 'scripts' / args.helper.name
        raw = mutant.read_bytes()
        guard = next(line for line in raw.splitlines(keepends=True)
                     if b"refuse('last audit round retains gaps or lacks verification')" in line)
        assert raw.count(guard) == 1
        mutant.write_bytes(raw.replace(guard, b''))
        case('r37-m04-p06-fresh-repaired-audit-round-withheld', 'TERMINAL_CLOSURE', False,
             lambda root, record: p06_repaired_proposal(root, record, fresh_round=False),
             contains='last audit round retains gaps or lacks verification', counterfactual=mutant)

        # o440: Terminal closure must preserve earlier adverse emissions and reject
        # duplicate/payload completion claims across live documents, while keeping
        # valid earlier gap/fix rounds, pre-completion warnings, and quoted/fenced text.
        case('o440-pre-start-gaps', 'TERMINAL_CLOSURE', False,
             lambda r, p: p.write_text('AUDIT_GAPS\n' + p.read_text()) and None,
             contains='final audit start/verify record is absent', expected_exit=1)
        case('o440-earlier-reversed-round', 'TERMINAL_CLOSURE', False,
             lambda r, p: p.write_text('AUDIT_START\nAUDIT_GAPS\nAUDIT_VERIFY\n' + p.read_text()) and None,
             contains='earlier audit round order is invalid', expected_exit=1)
        case('o440-duplicate-payload-audit-complete', 'TERMINAL_CLOSURE', False,
             lambda r, p: replace(p, 'AUDIT_COMPLETE\n', 'AUDIT_COMPLETE: secondary\nAUDIT_COMPLETE\n'),
             contains='exclusive final terminal marker order is missing', expected_exit=1)
        case('o440-duplicate-payload-run-complete', 'TERMINAL_CLOSURE', False,
             lambda r, p: replace(p, 'IMPLEMENTAUDIT_RUN_COMPLETE\n', 'IMPLEMENTAUDIT_RUN_COMPLETE: draft\nIMPLEMENTAUDIT_RUN_COMPLETE\n'),
             contains='exclusive final terminal marker order is missing', expected_exit=1)
        case('o440-response-payload-audit-complete', 'TERMINAL_CLOSURE', False,
             lambda r, p: ((r/'response.md').write_text('AUDIT_COMPLETE: secondary\n'), ['--response-record', str(r/'response.md')])[1],
             contains='exclusive final terminal marker order is missing', expected_exit=1)
        case('o440-payload-gaps-final-round', 'TERMINAL_CLOSURE', False,
             lambda r, p: replace(p, 'AUDIT_COMPLETE\n', 'AUDIT_GAPS: remaining\nAUDIT_COMPLETE\n'),
             contains='last audit round retains gaps or lacks verification', expected_exit=1)
        case('o440-warning-after-complete', 'TERMINAL_CLOSURE', False,
             lambda r, p: replace(p, 'IMPLEMENTAUDIT_RUN_COMPLETE\n', 'AUDIT_WARNING: late caveat\nIMPLEMENTAUDIT_RUN_COMPLETE\n'),
             contains='exclusive final terminal marker order is missing', expected_exit=1)
        case('o440-tab-gaps-final-round', 'TERMINAL_CLOSURE', False,
             lambda r, p: replace(p, 'AUDIT_COMPLETE\n', 'AUDIT_GAPS\tremaining: blocker\nAUDIT_COMPLETE\n'),
             contains='last audit round retains gaps or lacks verification', expected_exit=1)
        case('o440-nbsp-gaps-final-round', 'TERMINAL_CLOSURE', False,
             lambda r, p: replace(p, 'AUDIT_COMPLETE\n', 'AUDIT_GAPS: remaining\u00a0blocker\nAUDIT_COMPLETE\n'),
             contains='last audit round retains gaps or lacks verification', expected_exit=1)
        case('o440-tab-warning-after-complete', 'TERMINAL_CLOSURE', False,
             lambda r, p: replace(p, 'IMPLEMENTAUDIT_RUN_COMPLETE\n', 'AUDIT_WARNING\tlate caveat\nIMPLEMENTAUDIT_RUN_COMPLETE\n'),
             contains='exclusive final terminal marker order is missing', expected_exit=1)
        case('o440-nbsp-warning-after-complete', 'TERMINAL_CLOSURE', False,
             lambda r, p: replace(p, 'IMPLEMENTAUDIT_RUN_COMPLETE\n', 'AUDIT_WARNING: late\u00a0caveat\nIMPLEMENTAUDIT_RUN_COMPLETE\n'),
             contains='exclusive final terminal marker order is missing', expected_exit=1)
        case('o440-response-bare-completion-replay', 'TERMINAL_CLOSURE', False,
             lambda r, p: ((r/'response.md').write_text('IMPLEMENTAUDIT_RUN_COMPLETE\nAUDIT_COMPLETE\n'), ['--response-record', str(r/'response.md')])[1],
             contains='exclusive final terminal marker order is missing', expected_exit=1)
        case('o440-post-closure-phase-and-probe', 'TERMINAL_CLOSURE', False,
             lambda r, p: p.write_text(p.read_text() + 'IMPLEMENTAUDIT_PHASE_START\nANDON_PROBE\n') and None,
             contains='exclusive final terminal marker order is missing', expected_exit=1)
        case('o440-post-handoff-payload-verify', 'AUDITED_HANDOFF', False,
             lambda r, p: p.write_text(p.read_text() + 'AUDIT_VERIFY: post-handoff\n') and None,
             contains='post-handoff protocol event is forbidden', expected_exit=1)
        case('o440-post-handoff-payload-gaps', 'AUDITED_HANDOFF', False,
             lambda r, p: p.write_text(p.read_text() + 'AUDIT_GAPS\tpost-handoff\n') and None,
             contains='post-handoff protocol event is forbidden', expected_exit=1)
        case('o440-handoff-conflicting-response-marker', 'AUDITED_HANDOFF', False,
             lambda r, p: ((r/'response.md').write_text('ANDON_HANDOFF\n'), ['--response-record', str(r/'response.md')])[1],
             contains='one exclusive handoff marker is required', expected_exit=1)
        case('o440-valid-earlier-gap-fix-round', 'TERMINAL_CLOSURE', True,
             lambda r, p: p.write_text('AUDIT_START\nAUDIT_VERIFY\nAUDIT_GAPS\n' + p.read_text()) and None)
        case('o440-valid-earlier-payload-start-round', 'TERMINAL_CLOSURE', True,
             lambda r, p: p.write_text('AUDIT_START: round 1\nAUDIT_VERIFY\nAUDIT_GAPS\n' + p.read_text()) and None)
        case('o440-valid-quoted-and-fenced-adverse', 'TERMINAL_CLOSURE', True,
             lambda r, p: p.write_text('> AUDIT_GAPS\n~~~\nAUDIT_COMPLETE: secondary\nAUDIT_GAPS\n~~~\n' + p.read_text()) and None)
        case('o440-valid-warning-before-complete', 'TERMINAL_CLOSURE', True,
             lambda r, p: replace(p, 'AUDIT_COMPLETE\n', 'AUDIT_WARNING: trust-prior > 30%\nAUDIT_COMPLETE\n'))

        # o441: Cross-consumer command-to-metadata boundary in validate-run-root.sh phase_captures.
        def add_phase_command(root, row, create_log=False):
            phase = root / 'phases/phase-1.md'
            if create_log:
                (root / 'evidence/build.log').write_text('ok\n')
            phase.write_text(phase.read_text() + '\n## Mandatory commands\n\n- ' + row + '\n')
        case('o441-phase-capture-literal-dash-foreign', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "printf '%s' - MODE=x > evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: ../outside.log; expected: exit 0"),
             contains='foreign repository capture', expected_exit=3)
        case('o441-phase-capture-nested-dquote-param-foreign', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'printf \'%s\' > evidence/build.log 2>&1 "${x:-"a - property: fake"}" \u2014 capture: ../outside.log; expected: exit 0'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-nested-cmdsub-foreign', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'printf \'%s\' > evidence/build.log 2>&1 "$(printf "a - property: fake")" \u2014 capture: ../outside.log; expected: exit 0'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-greedy-omission-foreign', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "printf '%s' > evidence/build.log 2>&1 - omission: a \u2014 capture: ../outside.log; expected: exit 0"),
             contains='foreign repository capture', expected_exit=3)
        case('o441-phase-capture-literal-dash-valid', 'NONTERMINAL_YIELD', True,
             lambda r, p: add_phase_command(r, "printf '%s' - MODE=x > evidence/build.log 2>&1 \u2014 property: structural; scope: app; coverage: full; capture: evidence/build.log; expected: exit 0", create_log=True))
        case('o441-phase-capture-top-level-subshell-valid', 'NONTERMINAL_YIELD', True,
             lambda r, p: add_phase_command(r, "(cd app && true) && echo 'note - property: fake' \u2014 property: structural; scope: app; capture: evidence/build.log; expected: exit 0", create_log=True))
        case('o441-phase-capture-malformed-equals', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "printf '%s' > evidence/build.log 2>&1 - scope=x; capture: evidence/build.log; expected: exit 0"),
             contains='malformed command metadata field', expected_exit=1)
        case('o441-phase-capture-tail-shell-op', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "printf '%s' > evidence/build.log 2>&1; expected: exit 0 || git push origin main; capture: evidence/build.log"),
             contains='ambiguous command metadata boundary', expected_exit=1)
        case('o441-phase-capture-duplicate-property', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "printf '%s' > evidence/build.log 2>&1 \u2014 property: structural; property: behavioral; capture: evidence/build.log; expected: exit 0"),
             contains='duplicate property', expected_exit=1)
        case('o441-phase-capture-case-in-cmdsub-hide', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'printf \'%s\' "$(case x in a) echo "don\'t";; esac)" \u2014 capture: ../outside.log; expected: don\'t fail'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-case-in-cmdsub-ascii-hide', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'printf \'%s\' "$(case x in a) echo "don\'t";; esac)" - capture: ../outside.log; expected: don\'t fail; expected: exit 0'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-dbracket-regex-in-cmdsub-hide', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'printf \'%s\' "$([[ $x =~ ) ]] && echo "don\'t")" \u2014 capture: ../outside.log; expected: don\'t fail'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-dbracket-paren-in-cmdsub-hide', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'printf \'%s\' "$([[(a == a) && $x =~ ) ]] && echo "don\'t")" \u2014 capture: ../outside.log; expected: don\'t fail'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-literal-brace-param-foreign', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'echo "${x:-{a}" \u2014 capture: ../outside.log; expected: ok"}ok"'),
             contains='foreign repository capture', expected_exit=3)
        case('o441-phase-capture-dquote-backtick-escape-refused', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'echo "`echo \\"don\'t\\"`" \u2014 capture: ../outside.log; expected: don\'t fail`"'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-c3b1a-dquote-backtick-triple-bs', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'echo "`echo \\"a\\\\\\"b\\"`" \u2014 capture: ../outside.log; expected: \\"`"'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-c3b1b-dquote-backtick-unescaped-dq', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'echo "`echo \\"hi"`" \u2014 capture: ../outside.log; expected: \\"`"'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-c3b1c-unquoted-backtick-bs-dq', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'echo `echo "a\\\\"b"` \u2014 capture: ../outside.log; expected: `"'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-c3b1d-unquoted-backtick-bs-sq', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "echo `echo \\\\'` \u2014 capture: ../outside.log; expected: don't fail`"),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-c3b2-dquote-backtick-bs-sq', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'echo "`echo \\\'`" \u2014 capture: ../outside.log; expected: don\'t fail`"'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-c3b3-dparam-backtick', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, 'echo "${x:-`echo \\"don\'t\\"`}" \u2014 capture: ../outside.log; expected: don\'t fail`}"'),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-comment-quote-hide', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "echo ok # ' \u2014 capture: ../outside.log; expected: don't fail"),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-comment-param-boundary-hide', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "echo ok # ${x:- - capture: ../outside.log}"),
             contains='unresolved command quoting before evidence tags', expected_exit=1)
        case('o441-phase-capture-escaped-space-then-space-foreign', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "echo foo\\  \u2014 capture: ../outside.log; expected: exit 0"),
             contains='foreign repository capture', expected_exit=3)
        case('o441-phase-capture-escaped-space-before-emdash', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "echo foo\\ \u2014 capture: ../outside.log; expected: exit 0"),
             contains='ambiguous command metadata boundary', expected_exit=1)
        case('o441-phase-capture-template-braces-pipe', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "printf '%s' > evidence/build.log 2>&1 - expected: exit 0 {{a|publish|true}}; capture: evidence/build.log"),
             contains='ambiguous command metadata boundary', expected_exit=1)
        case('o441-phase-capture-ansic-untagged', 'NONTERMINAL_YIELD', False,
             lambda r, p: add_phase_command(r, "echo $'\\'' $(git push origin main) exit 0 \\'"),
             contains='unresolved command quoting before evidence tags', expected_exit=1)

        case('owner-handoff-positive', 'AUDITED_HANDOFF', True)
        for index, value in enumerate(('Run <command>', 'wait for it', 'Inspect src/a[0] with $TOOL')):
            def substitute(root, packet):
                replace(root/'STATE.md', 'Owner executor receives checkpoint C1 and revalidates inputs', value)
            case('r37-action-' + str(index), 'AUDITED_HANDOFF', index == 2, substitute,
                 contains='' if index == 2 else 'non-actionable Next action', expected_exit=int(index != 2))
        case('crlf-packet-positive', 'AUDITED_HANDOFF', True,
             lambda r,p: p.write_bytes(p.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')) and None)
        case('yield-cannot-downgrade-done', 'NONTERMINAL_YIELD', False,
             lambda r,p: replace(r/'STATE.md', '| IN_PHASE |', '| DONE |'))
        case('yield-terminal-response', 'NONTERMINAL_YIELD', False,
             lambda r,p: (p.write_text('AUDIT_COMPLETE\nIMPLEMENTAUDIT_RUN_COMPLETE\n'), ['--response-record', str(p)])[1])
        for label, marker, proof, conflict in (
                ('ascii', '  AUDIT_COMPLETE\t', True, True),
                ('nbsp', 'AUDIT_COMPLETE\u00a0', False, False),
                ('payload', 'AUDIT_COMPLETE: pending', False, True)):
            case('r37-marker-proof-' + label, 'TERMINAL_CLOSURE', proof,
                 lambda r,p: replace(p,'AUDIT_COMPLETE\n',marker+'\n'))
            case('r37-marker-conflict-' + label, 'NONTERMINAL_YIELD', not conflict,
                 lambda r,p: (p.write_text(marker+'\n'), ['--response-record', str(p)])[1])
        case('r37-handoff-nbsp','AUDITED_HANDOFF',False,
             lambda r,p: replace(p,'AUDIT_HANDOFF\n','AUDIT_HANDOFF\u00a0\n'))
        for label, extra, allowed in (
                ('legacy', 'FAILURE_HANDOFF', False),
                ('payload', 'ANDON_HANDOFF blocked', False),
                ('extra-audit', 'AUDIT_HANDOFF: more', False),
                ('quote', '> ANDON_HANDOFF', True),
                ('fence', '~~~\nFAILURE_HANDOFF\n~~~', True),
                ('filename', 'ANDON_HANDOFF.md', True)):
            case('r37-packet-exclusive-' + label,'AUDITED_HANDOFF',allowed,
                 lambda r,p: p.write_text(p.read_text()+extra+'\n') and None,
                 contains='' if allowed else 'one exclusive handoff marker is required')
        for label, message, valid in (
                ('payload', 'AUDIT_HANDOFF: blocked', False),
                ('space', 'ANDON_HANDOFF blocked', False),
                ('legacy', 'FAILURE_HANDOFF', False),
                ('filename', 'ANDON_HANDOFF.md', True),
                ('lowercase', 'andon_handoff', True),
                ('quote', '> AUDIT_HANDOFF', True),
                ('example', '~~~\nAUDIT_HANDOFF\n~~~', True)):
            case('r37-response-' + label, 'NONTERMINAL_YIELD', valid,
                 lambda r,p: (p.write_text(message+'\n'), ['--response-record', str(p)])[1],
                 contains='' if valid else 'requested yield cannot downgrade actual claims')
        case('mixed-markers', 'TERMINAL_CLOSURE', False,
             lambda r,p: p.write_text(p.read_text() + 'AUDIT_HANDOFF\n') and None)
        case('structural-green-unverified', 'TERMINAL_CLOSURE', False,
             lambda r,p: replace(p, '| status: verified |', '| status: unverified |'))
        case('missing-current-anchor', 'TERMINAL_CLOSURE', False,
             lambda r,p: replace(p, 'AUDIT_VERIFY_ANCHOR: ' + head + '\n', ''))
        case('wrong-final-order', 'TERMINAL_CLOSURE', False,
             lambda r,p: replace(p, 'AUDIT_COMPLETE\nIMPLEMENTAUDIT_RUN_COMPLETE', 'IMPLEMENTAUDIT_RUN_COMPLETE\nAUDIT_COMPLETE'))
        case('nonterminal-phase', 'TERMINAL_CLOSURE', False,
             lambda r,p: replace(r/'ROADMAP.md', '| done |', '| pending |'))
        case('unverified-criterion', 'TERMINAL_CLOSURE', False,
             lambda r,p: replace(r/'phases/phase-1.md', '- [x]', '- [ ]'))
        case('pending-child-success-is-not-closure', 'TERMINAL_CLOSURE', False,
             lambda r,p: replace(r/'STATE.md', '| terminal verified closure |', '| open; child RETURNED success, JOIN pending |'))
        case('handoff-packet-alone', 'AUDITED_HANDOFF', False,
             lambda r,p: replace(r/'STATE.md', '| Handoff evidence | evidence/owner-request.md |', ''))
        case('handoff-cannot-be-done', 'AUDITED_HANDOFF', False,
             lambda r,p: replace(r/'STATE.md', '| BLOCKED |', '| DONE |'))
        case('handoff-no-owner-source', 'AUDITED_HANDOFF', False,
             lambda r,p: replace(r/'STATE.md', '| Owner/source | issue207/211 governor |', ''))
        case('closure-unresolved-ledger', 'TERMINAL_CLOSURE', False,
             lambda r,p: (r/'deferrals.jsonl').write_text('{"ts":"2026-10-23T00:00:00Z","phase":"1","what":"required check","why":"blocked","owner":"owner","unblock":"access grant","disposition":"pending"}\n') and None)
        case('conflicting-response', 'AUDITED_HANDOFF', False,
             lambda r,p: ((r/'response.md').write_text('IMPLEMENTAUDIT_RUN_COMPLETE\n'), ['--response-record', str(r/'response.md')])[1])
        if hasattr(os,'mkfifo'):
            case('fifo-record', 'TERMINAL_CLOSURE', False,
                 lambda r,p: (p.unlink(), os.mkfifo(p)) and None)
            case('fifo-at-subordinate-open', 'TERMINAL_CLOSURE', False,
                 contains='owner read timed out; no disposition',
                 hook='rm "$file"; mkfifo "$file"; cat "$file" & reader_pid=$!; printf "%s %s\\n" "$$" "$reader_pid" > "${file}.pids"; wait "$reader_pid"')
        case('symlink-record', 'TERMINAL_CLOSURE', False,
             lambda r,p: (p.rename(r/'real-closure.md'), p.symlink_to('real-closure.md')) and None)

        # Keep the original population in order. These controls isolate the
        # illustrated result, illustrated command and real command boundary.
        case('bound-inlineExample', 'TERMINAL_CLOSURE', True,
             lambda r,p: cross(r,p,'inlineExample'), expected_exit=0)
        case('example-labelled', 'TERMINAL_CLOSURE', True, command_example, expected_exit=0)

        # Match the literal check.log row to the section break in both
        # controls. The other command remains active in the same bank.
        def single_bank(root, record, extend):
            command_example(root, record)
            path = root/'phases/phase-1.md'
            text = path.read_text()
            row, = [v for v in text.splitlines() if v.startswith('- echo verified')]
            second = row.replace('verified', 'different').replace('check.log', 'other.log')
            boundary = row + '\n\n## Evidence required\n'
            assert text.count(boundary) == 1
            note = '  appendix\n'
            replacement = second + '\n' + row + '\n' + (note if extend else '')
            replacement += '\n## Evidence required\n' + ('' if extend else note)
            path.write_text(text.replace(boundary, replacement, 1))
            (root/'evidence/check.log').write_text('verified appendix\n' if extend else 'verified\n')
            (root/'evidence/other.log').write_text('different\n')
        case('r37-single-bank-boundary', 'TERMINAL_CLOSURE', True,
             lambda r,p: single_bank(r,p,False), expected_exit=0)
        case('r37-single-bank-continuation', 'TERMINAL_CLOSURE', True,
             lambda r,p: single_bank(r,p,True), expected_exit=0)
    print(json.dumps({'passed':sum(r['pass'] for r in results),'total':len(results),'results':results}, indent=2))
    return 0 if all(r['pass'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
