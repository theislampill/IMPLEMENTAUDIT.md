#!/usr/bin/env python3
"""R0037 TY records through the real run-root owner; no host-Stop claim."""
from __future__ import annotations

from contextlib import ExitStack
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import shlex
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "skills/implementaudit/scripts/validate-run-root.sh"


def inventory(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file() and not p.is_symlink()}


def write_case(root, changes=None, *, omit=(), suffix="", phase=True, legacy_andon=False):
    shutil.copytree(ROOT / "fixtures/run-root-example", root)
    values = {
        "Run root": str(root), "Phase": "1", "Status": "IN_PHASE",
        "Audit object state": "open", "Owner/source": "issue207/211 governor",
        "Last check": "Focused input validation completed at checkpoint C1",
        "Next action": "Run the remaining evidence-consumption control",
        "Authorization state": "Portable read-only qualification authorized by task grant",
        "Re-entry condition": "Re-read checkpoint C1 and verify current inputs before continuation",
        "Current checkpoint": "C1 input-validation boundary",
        "Last completed step": "Smoke A input validation",
    }
    values.update(changes or {})
    if phase and values["Status"] == "DONE":
        path = root / "phases/phase-1.md"
        path.write_text(path.read_text().replace('Criteria results, mandatory command outputs, cleanliness readback recorded here.', "- [pass] app.txt first line reads 'Hello': constructed greeting fixture first-line check"))
    rows = [f"| {key} | {value} |" for key, value in values.items() if key not in omit]
    (root / "STATE.md").write_text(
        "# State\n\n## Current phase\n\n| Field | Value |\n|---|---|\n"
        + "\n".join(rows)
        + "\n\n## Andon log\n\n"
          "| # | Occ | Phase | Class | Abnormality | Countermeasure | Rerun evidence | Outcome |\n"
          "|---|---|---|---|---|---|---|---|\n"
        + suffix, encoding="utf-8")
    if legacy_andon:
        state = root / "STATE.md"
        state.write_text(state.read_text().replace("| # | Occ | Phase | Class |", "| # | Phase | Class |"))
    if not phase:
        shutil.rmtree(root / "phases")
        (root / "ROADMAP.md").write_text("# Roadmap\nIntake decision remains open.\n")
    return root


# The generated parser consumes the script path before the embedded reader
# sees its operands. Select the exact physical consumer, never just its arity.
def late_yield_condition(root):
    return ('[ "$#" -eq 6 ] && [ "$1" = -B ] && [ "$2" = - ] '
            '&& [ "${3##*/}" = validate-run-root.sh ] '
            '&& [ "$5" = ' + shlex.quote(root.as_posix()) + ' ] '
            '&& [ "${6##*/}" = yield-phases ] && [ "$4" = "${6%/*}/STATE.md" ]')


def single_dependency_condition(root, mode):
    # An extra destination means capture, not the later single-file check.
    return ('[ "$#" -eq 8 ] && [ "$1" = -B ] && [ "$2" = - ] '
            '&& [ "${3##*/}" = validate-run-root.sh ] '
            '&& [ "$6" = ' + shlex.quote(root.as_posix()) + ' ] '
            '&& [ "$7" = ' + shlex.quote(mode) + ' ]')


# PATH wrappers see the physical arguments too. Read-set drift changes the
# live source. The FIFO probe instead races the file actually opened.
YIELD_WRAPPER_INPUTS = """\
args = sys.argv[1:]
boundary = None
if len(args) == 6 and args[:2] == ['-B', '-'] and Path(args[2]).name == 'validate-run-root.sh':
    state, middle, last = map(Path, args[3:])
    if state == last/'STATE.md' and middle == last/'ROADMAP.md':
        boundary, run = 'identity', last
    elif state.name == 'STATE.md' and last == state.parent/'yield-phases':
        boundary, run = 'predicate', middle
"""


def consumed_read_set_controls(parent, *, selected=None):
    """Changing an actually consumed dependency must revoke the yield result."""
    controls = []
    for name in ('PROTOCOL.md', 'THINKING.md', 'sidecars.md', 'tools.md', 'context.md'):
        controls.append((name, False, name, '', None))
    controls.extend([
        ('new-claim', False, '.claimed', 'mode=invalid\n', None),
        ('noncurrent-phase', False, 'phases/phase-2.md', '# Phase 99\n', 'phase'),
        ('done-phase-capture', False, 'evidence/completed.log', '', 'capture'),
        ('large-done-capture', False, 'evidence/completed.log', '', 'large-capture'),
        ('binary-done-capture', False, 'evidence/completed.log', '', 'binary-capture'),
        ('new-direct-record', False, 'late-steer.md', 'successor-review: invalid\n', None),
        ('unread-log', True, 'evidence/live-output.log', 'independent output changed\n', 'unread'),
        ('legacy-sibling', False, '../sibling/STATE.md', 'No sibling disposition remains.\n', 'sibling'),
        ('respec-replacement', False, 'evidence/replacement.txt', 'required marker removed\n', 'respec'),
        ('respec-trailing-yes', False, 'evidence/replacement.txt', 'required marker removed\n', 'respec-trailing-yes'),
        ('respec-trailing-path', False, 'evidence/replacement.txt', 'required marker removed\n', 'respec-trailing-path'),
    ])
    if selected is not None:
        assert selected <= {control[0] for control in controls}, 'unknown consumed-input selector'
        controls = [control for control in controls if control[0] in selected]
    for index, (name, want, target, replacement, setup) in enumerate(controls):
        respec = setup in {'respec', 'respec-trailing-yes', 'respec-trailing-path'}
        family = parent / ('consumed-' + str(index)); family.mkdir()
        root = write_case(family / 'root')
        if respec or setup in {'capture', 'large-capture', 'binary-capture', 'unread'}:
            (root / 'evidence').mkdir()
        if setup in {'phase', 'capture', 'large-capture', 'binary-capture'}:
            phase = (root / 'phases/phase-1.md').read_text().replace('Phase 1', 'Phase 2').replace('Phase: 1', 'Phase: 2')
            if setup in {'capture', 'large-capture', 'binary-capture'}:
                phase = phase.replace('Status recorded here.', 'Status: done').replace(
                    '## Mandatory commands\n', '## Mandatory commands\n- `true`; capture: evidence/completed.log; expected: exit 0\n')
                (root / 'evidence/completed.log').write_bytes(
                    b'x' * 1_000_017 if setup == 'large-capture' else b'\xffverified output\n' if setup == 'binary-capture' else b'verified completed output\n')
            (root / 'phases/phase-2.md').write_text(phase)
        if setup == 'unread':
            (root / target).write_text('independent output initial\n')
        if setup == 'sibling':
            (root / '.claimed').write_text('mode=full\ntemplates=STATE.md PROTOCOL.md ROADMAP.md THINKING.md sidecars.md tools.md context.md\n')
            sibling = family / 'sibling'; sibling.mkdir()
            (sibling / 'STATE.md').write_text('PARALLEL: independent accepted lane\n')
        if respec:
            (root / target).write_text('retained-marker\n')
            (root / 'respec-impact-set.md').write_text(
                'IMPLEMENTAUDIT_RESPEC_IMPACT_SET\nChange: bounded correction\nDeclared by: owner-17\n'
                'Population size: 1\nLiteral count: 1\nStem/dirname additional count: 0\n'
                'Enumeration method: literal + stem/dirname\nLiteral carriers: old-record\n'
                'Stem/dirname additional carriers: none\nReplacement: yes\nReplacement path: evidence/replacement.txt\n'
                '| # | Carrier | Kind | Status | Evidence |\n|---|---|---|---|---|\n'
                '| 1 | old-record | source | applied | deciding check-17 |\n'
                '## Invariants carried forward\n'
                '| # | Invariant | Enforced by | Present in replacement? | Evidence |\n|---|---|---|---|---|\n'
                '| 1 | retained marker | existing checker | yes | contains:retained-marker |\n')
        if setup in {'respec-trailing-yes', 'respec-trailing-path'}:
            impact = root / 'respec-impact-set.md'
            field = 'Replacement: yes' if setup == 'respec-trailing-yes' else 'Replacement path: evidence/replacement.txt'
            impact.write_text(impact.read_text().replace(field + '\n', field + '   \n'))
        command = ['bash', str(HELPER), '--nonterminal-yield', str(root)]
        baseline = subprocess.run(command, text=True, capture_output=True)
        assert baseline.returncode == 0, name + ': baseline failed: ' + baseline.stdout + baseline.stderr
        schedule = family / 'schedule.bash'; trigger = family / 'trigger'
        mutation = 'from pathlib import Path; Path(' + repr(str(root / target)) + ').write_text(' + repr(replacement) + ')'
        schedule.write_text('python() {\n'
            '  if ' + late_yield_condition(root) + '; then\n'
            '    command python -B -c ' + shlex.quote(mutation) + '\n'
            '    printf triggered > ' + shlex.quote(str(trigger)) + '\n'
            '  fi\n  command python "$@"\n}\nexport -f python\n')
        if respec:
            schedule.write_text('python() {\n'
                '  if [ "$#" -eq 2 ] && [ "$1" = - ] && [ "$2" = ' + shlex.quote(str(root / 'respec-impact-set.md')) + ' ]; then\n'
                '    command python "$@"; result=$?\n'
                '    command python -B -c ' + shlex.quote(mutation) + '\n'
                '    printf triggered > ' + shlex.quote(str(trigger)) + '\n'
                '    return "$result"\n'
                '  fi\n  command python "$@"\n}\nexport -f python\n')
        result = subprocess.run(command, text=True, capture_output=True,
            env=os.environ | {'BASH_ENV': str(schedule), 'PYTHONDONTWRITEBYTECODE': '1'})
        assert trigger.exists(), name + ': scheduled actual read boundary was not reached'
        assert (result.returncode == 0) == want, name + ': expected ' + str(want) + '\n' + result.stdout + result.stderr
        if not want:
            assert 'yield read-set' in result.stderr, name + ': wrong refusal: ' + result.stderr
        print('PASS consumed-read-set-' + name)
    return len(controls)


def dependency_profile_controls(parent):
    # Boundaries are portable input limits, never a native-host capability claim.
    root = write_case(parent / 'successor-profile')
    (root / 'current-review.md').write_text('successor-review: pending original owner validation\n')
    result = subprocess.run(['bash', str(HELPER), '--nonterminal-yield', str(root)], text=True, capture_output=True)
    assert result.returncode == 1 and 'live successor/non-verdict contract failed' in result.stderr, result.stdout + result.stderr
    print('PASS malformed-repository-review-record-refused')
    root = write_case(parent / 'direct-record-alias')
    target = parent / 'aliased-record.md'; target.write_text('Current ordinary record.\n')
    (root / 'live-review.md').symlink_to(target)
    result = subprocess.run(['bash', str(HELPER), '--nonterminal-yield', str(root)], text=True, capture_output=True)
    assert result.returncode != 0 and 'aliased yield read-set' in result.stderr, result.stdout + result.stderr
    print('PASS direct-scanned-record-alias-refused')
    return 2




def successor_review_controls(parent, *, selected=None):
    """A repository review may yield only through its unchanged semantic owner."""
    checker = ROOT / 'scripts/check-cold-review-contract.sh'
    def fixture(name):
        root = write_case(parent/('review-' + name), {
            'Status': 'INTERRUPTED', 'Stop source': 'owner-event-17',
            'Interruption point': 'Smoke A input validation', 'Interruption log': '1',
            'Next action': 'Wait for owner-event-17 continuation authorization'}, suffix=
            '| 1 | o1 | 1 | transport-infrastructure | owner-event-17 at Smoke A input validation | Hold affected review | checkpoint C1 | open (rerun pending) |\n')
        inputs = root/'review-inputs'; inputs.mkdir()
        prior = inputs/'predecessor.md'; current = inputs/'successor.md'
        prior.write_text('review-packet-scope: scope: alpha,beta | technique: bounded-read | evidence_mode: inline\n')
        current.write_text('review-packet-scope: scope: alpha | technique: bounded-read | evidence_mode: reference\n')
        (inputs/'findings.md').write_text('# finding-a\n\nfinding-record: id: finding-a | status: provisional\n\nOne concrete input remains to be checked.\n')
        digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
        record = root/'review-record.md'
        record.write_text(
            'lane-status: status: REVIEWER_RUNTIME_NON_VERDICT | predecessor_failure_origin: transport-infrastructure | failure_determinism: content-deterministic | origin_detail: receiver-interruption | predecessor_occurrence: o1 | provisional_findings: review-inputs/findings.md#finding-a | substantive_verdict_consumed: no\n'
            'successor-review: attempt: 1 | predecessor_failure_origin: transport-infrastructure | failure_determinism: content-deterministic | origin_detail: receiver-interruption | predecessor_occurrence: o1 | predecessor_packet_scope_file: review-inputs/predecessor.md | predecessor_packet_scope_sha256: ' + digest(prior) +
            ' | packet_scope_file: review-inputs/successor.md | packet_scope_sha256: ' + digest(current) +
            ' | packet_alteration: scope-narrowed+evidence-by-reference | andon_class: transport-infrastructure | provisional_findings_carried: review-inputs/findings.md#finding-a\n')
        return root, record, prior, current

    def run(root, mode='direct', environment=None):
        arguments = {'owner': ['bash', str(checker), '--run-root'], 'structural': ['bash', str(HELPER)],
                     'direct': ['bash', str(HELPER), '--nonterminal-yield'],
                     'composed': ['bash', str(HELPER), '--turn-disposition', 'NONTERMINAL_YIELD']}[mode]
        command = arguments + [str(root)]
        # Private-copy schedules and the validator need the same owned temp root,
        # including in CI environments that do not export TMPDIR.
        process = subprocess.Popen(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True, env=os.environ | {'PYTHONDONTWRITEBYTECODE': '1', 'TMPDIR': str(parent)} | (environment or {}))
        try: stdout, stderr = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL); process.communicate()
            raise AssertionError(root.name + ': review consumer blocked')
        return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)

    def accepted(result, name, code=0, reason=''):
        assert result.returncode == code and reason in result.stderr, name + ': ' + result.stdout + result.stderr
    def wanted(name): return selected is None or name in selected
    count = 0
    stable = [
        ('interrupted-resumed', 0, ''), ('transient-unchanged', 0, ''), ('fenced-example', 0, ''),
        ('bad-digest', 1, 'packet_scope_sha256 does not match'),
        ('dropped-finding', 1, 'replacement packet did not carry'),
        ('unaltered-deterministic', 1, 'materially unaltered packet'),
        ('foreign-occurrence', 1, 'predecessor_occurrence must resolve'),
        ('data-is-not-header', 1, 'predecessor_occurrence must resolve'),
        ('invalid-finding', 1, 'exact finding-record'),
    ]
    for name, code, reason in stable:
        if not wanted(name): continue
        root, record, prior, current = fixture(name)
        if name == 'bad-digest':
            record.write_text(record.read_text().replace(hashlib.sha256(current.read_bytes()).hexdigest(), '0'*64))
        elif name == 'dropped-finding':
            record.write_text(record.read_text().replace('provisional_findings_carried: review-inputs/findings.md#finding-a', 'provisional_findings_carried: none'))
        elif name in {'transient-unchanged', 'unaltered-deterministic'}:
            previous = hashlib.sha256(current.read_bytes()).hexdigest(); current.write_bytes(prior.read_bytes())
            record.write_text(record.read_text().replace(previous, hashlib.sha256(current.read_bytes()).hexdigest()).replace('packet_alteration: scope-narrowed+evidence-by-reference', 'packet_alteration: none'))
            if name == 'transient-unchanged': record.write_text(record.read_text().replace('content-deterministic', 'transient'))
        elif name in ('foreign-occurrence','data-is-not-header'):
            if name == 'data-is-not-header':
                state = root/'STATE.md'
                state.write_text(state.read_text().replace('Hold affected review | checkpoint C1', 'Occ | Class') +
                                 '\n| 2 | o3 | 1 | regression | separate failure | o2 | transport-infrastructure | resolved |\n')
            record.write_text(record.read_text().replace('predecessor_occurrence: o1', 'predecessor_occurrence: o2'))
        elif name == 'invalid-finding':
            path = root/'review-inputs/findings.md'; path.write_text(path.read_text().replace('status: provisional', 'status: resolved'))
        elif name == 'fenced-example':
            (root/'example.md').write_text('```text\nsuccessor-review: packet_scope_file: absent-example.md\n```\n')
        before = inventory(root)
        for mode in ('owner', 'structural', 'direct', 'composed'):
            accepted(run(root, mode), name + ' ' + mode, code, reason)
        assert inventory(root) == before, name + ': reader changed source inputs'
        if name == 'interrupted-resumed':
            state = root/'STATE.md'
            state.write_text(state.read_text().replace('| Status | INTERRUPTED |', '| Status | IN_PHASE |').replace(
                'Wait for owner-event-17 continuation authorization', 'Validate the carried provisional finding before redispatch'))
            before = inventory(root)
            for mode in ('owner', 'structural', 'direct', 'composed'): accepted(run(root, mode), name + ' resumed ' + mode)
            assert inventory(root) == before, name + ': resumed reader changed source inputs'
        count += 1; print('PASS successor-review-' + name)

    drift = [
        ('prior-packet-drift', 'review-inputs/predecessor.md', 'altered prior packet\n', 1),
        ('current-packet-drift', 'review-inputs/successor.md', 'altered current packet\n', 1),
        ('finding-drift', 'review-inputs/findings.md', 'finding no longer provisional\n', 1),
        ('direct-record-created', 'new-review.md', 'successor-review: invalid\n', 1),
        ('unread-log-drift', 'logs/live.log', 'independent output changed\n', 0),
    ]
    for name, target, replacement, code in drift:
        if not wanted(name): continue
        root, _, _, _ = fixture(name)
        if name == 'unread-log-drift':
            (root/'logs').mkdir(); (root/target).write_text('independent output\n')
        accepted(run(root), name + ' baseline')
        trigger = parent/(name + '-trigger'); schedule = parent/(name + '-schedule.bash')
        mutation = 'from pathlib import Path;Path(' + repr(str(root/target)) + ').write_text(' + repr(replacement) + ')'
        schedule.write_text('bash() {\n  case "$1" in */check-cold-review-contract.sh)\n'
            '    command bash "$@"; result=$?\n    command python -B -c ' + shlex.quote(mutation) + '\n'
            '    printf triggered > ' + shlex.quote(str(trigger)) + '\n    return "$result";;\n  esac\n  command bash "$@"\n}\nexport -f bash\n')
        result = run(root, environment={'BASH_ENV': str(schedule)})
        assert trigger.exists(), name + ': actual semantic checker did not return'
        accepted(result, name, code, 'yield read-set' if code else '')
        count += 1; print('PASS successor-review-' + name)

    for name, shape in (('packet-symlink', 'symlink'), ('packet-hardlink', 'hardlink'), ('finding-fifo', 'fifo')):
        if not wanted(name): continue
        if shape == 'fifo' and not hasattr(os, 'mkfifo'): continue
        root, _, _, current = fixture(name)
        target = root/'review-inputs/findings.md' if shape == 'fifo' else current
        retained = target.with_suffix('.retained'); target.rename(retained)
        if shape == 'symlink': target.symlink_to(retained)
        elif shape == 'hardlink': os.link(retained, target)
        else: os.mkfifo(target)
        accepted(run(root), name, 1, 'yield read-set')
        count += 1; print('PASS successor-review-' + name)

    # The private records are a distinct consumed surface. Exercise both the
    # original-to-copy binding and the final currentness check through the owner.
    snapshots = [
        ('private-finding-substitution-direct', 'direct', 'before',
         'p=s/"review-inputs/findings.md";p.write_text(p.read_text().replace("status: resolved","status: provisional"))', 1),
        ('private-finding-substitution-composed', 'composed', 'before',
         'p=s/"review-inputs/findings.md";p.write_text(p.read_text().replace("status: resolved","status: provisional"))', 1),
        ('private-redirected-dependency', 'direct', 'before',
         'p=s/"review-inputs/findings.md";(s/"review-inputs/redirected.md").write_bytes(p.read_bytes());p.unlink();p=s/"review-record.md";p.write_text(p.read_text().replace("review-inputs/findings.md#finding-a","review-inputs/redirected.md#finding-a"))', 1),
        ('private-direct-created', 'direct', 'after',
         '(s/"later.md").write_text("# Later direct record"+chr(10))', 1),
        ('private-state-missing', 'composed', 'after', '(s/"STATE.md").unlink()', 1),
        ('private-finding-replaced', 'composed', 'after',
         'p=s/"review-inputs/findings.md";q=p.with_name("replacement.pending");q.write_bytes(p.read_bytes());q.replace(p)', 1),
        ('private-finding-changed', 'direct', 'after',
         'p=s/"review-inputs/findings.md";p.write_text(p.read_text()+chr(10)+"# Changed private finding"+chr(10))', 1),
        ('private-finding-fifo', 'direct', 'after',
         'p=s/"review-inputs/findings.md";p.unlink();os.mkfifo(p)', 1),
        ('private-unread-log', 'direct', 'after',
         '(s/"logs").mkdir();(s/"logs/live.log").write_text("unread private output"+chr(10))', 0),
    ]
    for name, mode, boundary, mutation, code in snapshots:
        if not wanted(name): continue
        if name == 'private-finding-fifo' and not hasattr(os, 'mkfifo'): continue
        root, _, _, _ = fixture(name)
        if name.startswith('private-finding-substitution'):
            path = root/'review-inputs/findings.md'; path.write_text(path.read_text().replace('status: provisional', 'status: resolved'))
        before = inventory(root)
        trigger = parent/(name + '-trigger'); schedule = parent/(name + '-schedule.bash')
        source = 'from pathlib import Path;import os,sys;s=Path(sys.argv[1]).parent/"records";' + mutation
        mutate = '    command python -B -c ' + shlex.quote(source) + ' "$1" || return $?\n'
        schedule.write_text('bash() {\n  case "$1" in "${TMPDIR}/"*/check-cold-review-contract.sh)\n' +
            (mutate if boundary == 'before' else '') + '    command bash "$@"; result=$?\n' +
            (mutate if boundary == 'after' else '') + '    printf "%s\\n" "$result" > ' + shlex.quote(str(trigger)) +
            '\n    return "$result";;\n  esac\n  command bash "$@"\n}\nexport -f bash\n')
        result = run(root, mode, {'BASH_ENV': str(schedule)})
        assert trigger.exists() and trigger.read_text().strip() == '0', name + ': actual semantic checker did not accept its consumed snapshot'
        accepted(result, name, code, 'yield read-set' if code else '')
        assert inventory(root) == before, name + ': private mutation changed original inputs'
        count += 1; print('PASS successor-review-' + name)

    name = 'private-finding-before-binding'
    if wanted(name):
        root, _, _, _ = fixture(name)
        finding = root/'review-inputs/findings.md'
        finding.write_text(finding.read_text().replace('status: provisional', 'status: resolved'))
        before = inventory(root)
        wrapper = parent/(name + '-python'); wrapper.mkdir()
        trigger = parent/(name + '-trigger'); owner_trigger = parent/(name + '-owner-trigger')
        python = wrapper/'python'
        python.write_text('\n'.join([
            '#!' + sys.executable, 'from pathlib import Path', 'import os,sys',
            'args=[a for a in sys.argv[1:] if a != "-B"]',
            'if "--successor-review" in args:',
            '    source=sys.stdin.read();prior_lstat=Path.lstat;trigger=Path(' + repr(str(trigger)) + ')',
            '    def scheduled_lstat(path,*rest,**kw):',
            '        p=Path(path)',
            '        if p.parts[-3:]==("records","review-inputs","findings.md") and str(p).startswith(os.environ["TMPDIR"]+os.sep) and not trigger.exists():',
            '            assert "status: resolved" in p.read_text()',
            '            p.write_text(p.read_text().replace("status: resolved","status: provisional"))',
            '            trigger.write_text("substituted before first private read")',
            '        return prior_lstat(p,*rest,**kw)',
            '    Path.lstat=scheduled_lstat;sys.argv=args',
            '    exec(compile(source,"<unchanged-private-capture>","exec"),{"__name__":"__main__"})',
            'else:', '    os.execv(sys.executable,[sys.executable]+sys.argv[1:])', '']))
        python.chmod(0o700)
        schedule = parent/(name + '-schedule.bash')
        schedule.write_text('bash() {\n  case "$1" in "${TMPDIR}/"*/check-cold-review-contract.sh)\n'
            '    printf reached > ' + shlex.quote(str(owner_trigger)) + ';;\n  esac\n  command bash "$@"\n}\nexport -f bash\n')
        result = run(root, environment={'PATH': str(wrapper) + os.pathsep + os.environ['PATH'], 'BASH_ENV': str(schedule)})
        assert trigger.exists(), name + ': first private-file read was not reached'
        assert not owner_trigger.exists(), name + ': substituted input reached the semantic owner'
        accepted(result, name, 1, 'successor snapshot bytes differ from source capture')
        assert inventory(root) == before, name + ': original inputs changed'
        count += 1; print('PASS successor-review-' + name)

    # Reject unqualified private owner bytes before Bash can execute them.
    for name, mode, mutation in (
        ('unqualified-owner-before-execution', 'direct', 'p.write_text("#!/usr/bin/env bash\\nprintf UNQUALIFIED_CODE_EXECUTED >&2\\n")'),
        ('missing-owner-before-execution', 'composed', 'p.unlink()'),
    ):
        if not wanted(name): continue
        root, _, _, _ = fixture(name)
        trigger = parent/(name + '-trigger'); schedule = parent/(name + '-schedule.bash')
        source = 'from pathlib import Path;import sys;p=Path(sys.argv[1]);' + mutation
        schedule.write_text('python() {\n  if ' + single_dependency_condition(root, '--successor-owner') +
            ' && [ ! -f ' + shlex.quote(str(trigger)) + ' ]; then\n'
            '    case "$8" in "${TMPDIR}/"*/check-cold-review-contract.sh)\n'
            '      command python -B -c ' + shlex.quote(source) + ' "$8"\n'
            '      printf triggered > ' + shlex.quote(str(trigger)) + ';;\n    esac\n  fi\n  command python "$@"\n}\nexport -f python\n')
        result = run(root, mode, {'BASH_ENV': str(schedule)})
        assert trigger.exists(), name + ': private owner qualification boundary was not reached'
        accepted(result, name, 3, 'OUT_OF_PROFILE')
        assert 'UNQUALIFIED_CODE_EXECUTED' not in result.stdout + result.stderr, name + ': unqualified code executed'
        count += 1; print('PASS successor-review-' + name)

    # Mutate only private executed-owner copies, never the repository checker.
    # The semantic checker first returns a genuine result; changed/missing code
    # at the final boundary must revoke the qualified profile in both routes.
    for name, mode, mutation in (('executed-owner-changed', 'direct', 'p.write_text(p.read_text()+"\\n# changed after execution\\n")'),
                                 ('executed-owner-missing', 'composed', 'p.unlink()')):
        if not wanted(name): continue
        root, _, _, _ = fixture(name)
        trigger = parent/(name + '-trigger'); schedule = parent/(name + '-schedule.bash')
        source = 'from pathlib import Path;import sys;p=Path(sys.argv[1]);' + mutation
        schedule.write_text('bash() {\n  case "$1" in "${TMPDIR}/"*/check-cold-review-contract.sh)\n'
            '    command bash "$@"; result=$?\n    command python -B -c ' + shlex.quote(source) + ' "$1"\n'
            '    printf triggered > ' + shlex.quote(str(trigger)) + '\n    return "$result";;\n  esac\n  command bash "$@"\n}\nexport -f bash\n')
        result = run(root, mode, {'BASH_ENV': str(schedule)})
        assert trigger.exists(), name + ': qualified private owner was not consumed'
        accepted(result, name, 3, 'OUT_OF_PROFILE')
        count += 1; print('PASS successor-review-' + name)
    if selected is not None: assert count == len(selected), 'unknown or unavailable successor-review selector'
    return count


def background_read_set_controls(parent, *, selected=None):
    """Actual background consumers select bytes; ignored logs cannot revoke yield."""
    def fixture(name, kind):
        root = write_case(parent / ('background-' + name))
        chain = root / 'background/chain-17'
        if kind == 'absent':
            return root, chain
        chain.mkdir(parents=True)
        intent = 'command: legacy-owned-job\n'
        if kind in {'no-status', 'modern', 'owned'}:
            intent += ('poll_budget: 3\nterminal_signal: chain.done\n'
                       'expected_duration: 90m\ntransport_timeout: 10m\nlaunch_mode: detached\n')
        if kind == 'closed':
            intent += ('verification_window:\n  - surfaces: [bounded-input]\n'
                       '    closed_at: 0123456789abcdef0123456789abcdef01234567\n    state: closed\n')
            (chain / 'chain.done').touch()
        (chain / 'launch-intent.md').write_text(intent)
        (chain / 'logs').mkdir()
        (chain / 'logs/output.log').write_text('task-owned output\n')
        if kind in {'modern', 'owned'}:
            (chain / 'chain-status.txt').write_text('checkpoint: C1\nwait: blocking | signal=chain.done\n')
        if kind == 'owned':
            (chain / 'chain-status.txt').write_text(
                'kill: pid=123 | host_boot_id=boot-1 | process_creation_time=2026-08-06T01:02:03Z\n')
            (chain / 'process-started.json').write_text(json.dumps({
                'lane_id': 'chain-17', 'host_os': 'windows', 'host_boot_id': 'boot-1',
                'pid': 123, 'process_creation_time': '2026-08-06T01:02:03Z'}))
        return root, chain

    def run(root, arguments=('--nonterminal-yield',), environment=None):
        command = ['bash', str(HELPER), *arguments, str(root)]
        process = subprocess.Popen(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True, env=os.environ | {'PYTHONDONTWRITEBYTECODE': '1'} | (environment or {}))
        try:
            stdout, stderr = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            raise AssertionError(root.name + ': background read blocked instead of returning a disposition')
        return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)

    count = 0
    def wanted(name):
        return selected is None or name in selected
    def accepted(result, name, code=0, reason=''):
        assert result.returncode == code and reason in result.stderr, name + ': ' + result.stdout + result.stderr

    # Admission must preserve the original structural owner, including its
    # closed-window, broad-kill and process-identity negatives.
    stable = [
        ('legacy', 'legacy', '', 0, ''),
        ('closed', 'closed', '', 0, ''),
        ('no-status', 'no-status', '', 0, ''),
        ('modern', 'modern', '', 0, ''),
        ('owned-kill', 'owned', '', 0, ''),
        ('missing-completion', 'closed', "(chain/'chain.done').unlink()", 1, 'closed verification window lacks chain.done'),
        ('nested-broad-kill', 'modern', "(chain/'logs/output.log').write_text('pkill -f unsafe-name\\n')", 1, 'broad kill authority'),
        ('foreign-process', 'owned', "(chain/'process-started.json').write_text('{}')", 1, 'kill identity not ledger-owned'),
        ('owned-process-selector', 'modern', "(chain/'logs/output.log').write_text('Get-Process -Id 123\\n')", 0, ''),
        ('snapshot-prefix-command', 'modern', "(chain/'logs/output.log').write_text('Get-Process unsafe-name\\n')", 1, 'broad Get-Process'),
        ('large-binary-log', 'modern', "(chain/'logs/output.log').write_bytes(b'\\xff' + b'x'*1_000_017)", 0, ''),
    ]
    for name, kind, setup, code, reason in stable:
        if not wanted(name): continue
        root, chain = fixture(name, kind)
        exec(setup)
        environment = {}
        if name == 'snapshot-prefix-command':
            temporary = parent / 'Get-Process -Id 123'; temporary.mkdir()
            environment['TMPDIR'] = str(temporary)
        before = inventory(root)
        accepted(run(root, (), environment), name + ' structural', code, reason)
        accepted(run(root, environment=environment), name, code, reason)
        if name in {'legacy', 'modern'}:
            accepted(run(root, ('--turn-disposition', 'NONTERMINAL_YIELD')), name + ' composed')
        assert inventory(root) == before, name + ': background validator mutated its inputs'
        count += 1; print('PASS background-' + name)

    # Distinct source names can share the original owner's display ID because
    # command substitution strips trailing newlines. Copies must remain private
    # to each source chain; completion/status presence cannot cross between them.
    for name, kind, second_name, code in (
        ('multi-chain-complete', 'closed', 'lane-a\n', 0),
        ('distinct-chain-missing-completion', 'closed', 'lane-b', 1),
        ('colliding-name-missing-completion', 'closed', 'lane-a\n', 1),
        ('colliding-name-no-status', 'modern', 'lane-a\n', 0),
    ):
        if not wanted(name): continue
        root, chain = fixture(name, kind)
        first = chain.with_name('lane-a'); chain.rename(first)
        second = first.with_name(second_name); shutil.copytree(first, second)
        if name == 'multi-chain-complete':
            shutil.copytree(first, first.with_name('lane-a\n\n'))
        elif kind == 'closed':
            (second/'chain.done').unlink()
        else:
            (second/'chain-status.txt').unlink()
            (second/'logs/output.log').write_text('pkill -f intentionally-unread\n')
        before = inventory(root)
        results = [run(root, arguments) for arguments in
                   ((), ('--nonterminal-yield',), ('--turn-disposition', 'NONTERMINAL_YIELD'))]
        observed = [{'code': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr} for r in results]
        assert [r.returncode for r in results] == [code]*3, name + ': ' + json.dumps(observed)
        if code:
            assert all('closed verification window lacks chain.done' in r.stderr for r in results), observed
        assert inventory(root) == before, name + ': validator mutated a source chain'
        count += 1; print('PASS background-' + name)

    # Schedule changes after the actual background function has returned, at
    # the existing late predicate boundary. Every relevant byte/presence/name
    # change must revoke admission; irrelevant output changes must not.
    drift = [
        ('intent-drift', 'legacy', "(chain/'launch-intent.md').write_text('command: changed-job\\n')", 1),
        ('completion-removed', 'closed', "(chain/'chain.done').unlink()", 1),
        ('completion-bytes-unread', 'closed', "(chain/'chain.done').write_text('presence-only change\\n')", 0),
        ('status-created', 'no-status', "(chain/'chain-status.txt').write_text('running\\n')", 1),
        ('status-drift', 'modern', "(chain/'chain-status.txt').write_text('probe: 1\\n')", 1),
        ('nested-bytes-drift', 'modern', "(chain/'logs/output.log').write_text('changed output\\n')", 1),
        ('nested-member-created', 'modern', "(chain/'logs/late.log').write_text('late output\\n')", 1),
        ('process-identity-drift', 'owned', "(chain/'process-started.json').write_text('{}')", 1),
        ('legacy-log-unread', 'legacy', "(chain/'logs/output.log').write_text('pkill -f ignored-log\\n')", 0),
        ('no-status-log-unread', 'no-status', "(chain/'logs/output.log').write_text('pkill -f ignored-log\\n')", 0),
        ('chain-created', 'legacy', "p=root/'background/chain-18';p.mkdir();(p/'launch-intent.md').write_text('command: new-job\\n')", 1),
        ('chain-removed', 'legacy', "chain.rename(root/'background/.retired-chain')", 1),
        ('background-created', 'absent', "(root/'background').mkdir()", 1),
    ]
    for name, kind, mutation, code in drift:
        if not wanted(name): continue
        root, chain = fixture(name, kind)
        accepted(run(root), name + ' baseline')
        trigger = parent / (name + '-trigger')
        schedule = parent / (name + '-schedule.bash')
        source = 'from pathlib import Path;root=Path(' + repr(str(root)) + ');chain=Path(' + repr(str(chain)) + ');' + mutation
        schedule.write_text('python() {\n'
            '  if ' + late_yield_condition(root) + '; then\n'
            '    command python -B -c ' + shlex.quote(source) + '\n'
            '    printf triggered > ' + shlex.quote(str(trigger)) + '\n'
            '  fi\n  command python "$@"\n}\nexport -f python\n')
        result = run(root, environment={'BASH_ENV': str(schedule)})
        assert trigger.exists(), name + ': real post-consumption boundary was not reached'
        accepted(result, name, code, 'yield read-set' if code else '')
        count += 1; print('PASS background-' + name)

    unsafe = [
        ('intent-symlink', 'legacy', 'launch-intent.md', 'symlink'),
        ('intent-hardlink', 'legacy', 'launch-intent.md', 'hardlink'),
        ('completion-symlink', 'closed', 'chain.done', 'symlink'),
        ('completion-hardlink', 'closed', 'chain.done', 'hardlink'),
        ('nested-symlink', 'modern', 'logs/output.log', 'symlink'),
        ('chain-symlink', 'modern', '.', 'symlink'),
    ]
    if hasattr(os, 'mkfifo'):
        unsafe += [('status-fifo', 'modern', 'chain-status.txt', 'fifo'),
                   ('nested-fifo', 'modern', 'logs/output.log', 'fifo')]
    for name, kind, raw, shape in unsafe:
        if not wanted(name): continue
        root, chain = fixture(name, kind)
        target = chain / raw
        retained = parent / (name + '-original')
        target.rename(retained)
        if shape == 'symlink': target.symlink_to(retained, target_is_directory=retained.is_dir())
        elif shape == 'hardlink': os.link(retained, target)
        else: os.mkfifo(target)
        result = run(root)
        accepted(result, name, 1, 'yield read-set')
        count += 1; print('PASS background-' + name)

    if hasattr(os, 'mkfifo'):
        for kind in ('legacy', 'no-status'):
            name = kind + '-fifo-unread'
            if not wanted(name): continue
            root, chain = fixture(name, kind)
            (chain/'logs/output.log').unlink(); os.mkfifo(chain/'logs/output.log')
            accepted(run(root), name)
            count += 1; print('PASS background-' + name)
        # Replace original source with a FIFO precisely before real grep would
        # consume it. The safely captured bytes may be read; final recheck must
        # refuse the changed source without entering the FIFO.
        for name, kind, target, condition in (
            ('intent-consumer-fifo', 'legacy', 'launch-intent.md', '[[ "${@: -1}" = */launch-intent.md ]]'),
            ('recursive-consumer-fifo', 'modern', 'logs/output.log', '[ "${1:-}" = -R ]'),
        ):
            if not wanted(name): continue
            root, chain = fixture(name, kind)
            trigger = parent / (name + '-trigger')
            schedule = parent / (name + '-schedule.bash')
            mutation = ('from pathlib import Path;import os;p=Path(' + repr(str(chain/target)) +
                        ');p.rename(p.with_name(p.name+".original"));os.mkfifo(p)')
            schedule.write_text('grep() {\n  if ' + condition + ' && [ ! -f ' + shlex.quote(str(trigger)) + ' ]; then\n'
                '    command python -B -c ' + shlex.quote(mutation) + '\n'
                '    printf triggered > ' + shlex.quote(str(trigger)) + '\n'
                '  fi\n  command grep "$@"\n}\nexport -f grep\n')
            result = run(root, environment={'BASH_ENV': str(schedule)})
            assert trigger.exists(), name + ': real grep boundary was not reached'
            accepted(result, name, 1, 'yield read-set')
            count += 1; print('PASS background-' + name)
    if selected is not None:
        assert count == len(selected), 'unknown or unavailable background selector'
    return count


def _bash():
    # Windows SearchPath can choose System32/bash.exe (WSL) before PATH. Use the
    # same explicit Git Bash owner as the validator and read-canonical-pair.py.
    return str(Path(r'C:\Program Files\Git') / 'bin/bash.exe') if os.name == 'nt' else 'bash'


def _bounded(command, *, cwd=None, environment=None, seconds=120):
    """Run a real owner; an unbounded wait is a failed control, never a pass."""
    options = ({'start_new_session': True} if os.name == 'posix'
               else {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP})
    process = subprocess.Popen(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd,
        env=os.environ | {'PYTHONDONTWRITEBYTECODE': '1'} | (environment or {}), **options)
    try:
        stdout, stderr = process.communicate(timeout=seconds)
    except subprocess.TimeoutExpired:
        if os.name == 'posix':
            os.killpg(process.pid, signal.SIGKILL)
        else:
            subprocess.run([str(Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'System32/taskkill.exe'),
                            '/PID', str(process.pid), '/T', '/F'], capture_output=True)
        raise AssertionError('owner did not return inside the control bound: ' + ' '.join(command[1:4]))
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def claimed_family(parent, count):
    """Claim, author and activate real controller-bound roots through the maintained owners.

    Constructed source evidence only: a private repository, the existing claim
    owner and the existing initialization author. Siblings are dispositioned and
    activated first; the target is last and then records ordinary progress.
    """
    repo = parent / 'claimed-family'; repo.mkdir()
    environment = {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'}
    def owner(arguments):
        result = _bounded(arguments, cwd=str(repo), environment=environment)
        assert result.returncode == 0, 'claimed fixture owner refused: ' + ' '.join(arguments[1:5]) + '\n' + result.stdout + result.stderr
        return result.stdout
    for arguments in (['init', '-q', '-b', 'main', '.'], ['config', 'user.name', 'yield-fixture'],
                      ['config', 'user.email', 'fixture@invalid.example'], ['config', 'core.autocrlf', 'false']):
        owner(['git', *arguments])
    (repo / 'README.md').write_bytes(b'constructed fixture repository\n')
    (repo / '.gitignore').write_bytes(b'.IMPLEMENTAUDIT/\n')
    owner(['git', 'add', 'README.md', '.gitignore'])
    owner(['git', 'commit', '-q', '-m', 'constructed fixture'])
    claim = (ROOT / 'skills/implementaudit/scripts/claim-run.sh').as_posix()
    spec = importlib.util.spec_from_file_location('yield_fixture_author',
                                                  ROOT / 'fixtures/controller-initialization/author_checkpoint.py')
    author = importlib.util.module_from_spec(spec); spec.loader.exec_module(author)
    roots = {}
    for index in [*range(1, count), 0]:
        controller = 'yield-family-' + str(index)
        relative = owner([_bash(), claim, '--controller', controller, 'root' + str(index)]).strip().splitlines()[-1]
        root = repo / relative; state = root / 'STATE.md'
        author.author(str(repo), relative, str(ROOT),
                      'Constructed claimed root ' + str(index) + ' for the composed yield control',
                      'Run the remaining evidence-consumption control')
        if index:
            state.write_bytes(state.read_bytes().rstrip(b'\n')
                              + b'\n\nPARALLEL: Distinct constructed sibling with its own controller.\n')
        token = json.loads(owner([_bash(), claim, '--inspect-controller-initialization', controller,
                                  '--run-root', relative]))['initialization_token']
        owner([_bash(), claim, '--activate-controller', controller, '--run-root', relative,
               '--expected-initialization', token])
        if not index:
            # Initialization requires a truthful initial state. Progress is a
            # later ordinary checkpoint of the same controller-bound root.
            text = state.read_bytes().decode('utf-8')
            for key, value in (('Status', 'IN_PHASE'), ('Owner/source', 'issue207/211 governor'),
                               ('Last check', 'Focused input validation completed at checkpoint C1'),
                               ('Authorization state', 'Portable read-only qualification authorized by task grant')):
                rows = [line for line in text.splitlines() if line.startswith('| ' + key + ' |')]
                assert len(rows) == 1, key + ': authored current-phase field is missing or ambiguous'
                text = text.replace(rows[0], '| ' + key + ' | ' + value + ' |', 1)
            anchor = [line for line in text.splitlines() if line.startswith('| Authorization state |')][0]
            text = text.replace(anchor + '\n', anchor + '\n'
                + '| Re-entry condition | Re-read checkpoint C1 and verify current inputs before continuation |\n'
                + '| Current checkpoint | C1 input-validation boundary |\n'
                + '| Last completed step | Smoke A input validation |\n', 1)
            state.write_bytes(text.encode('utf-8'))
        roots[index] = root
    return repo, roots[0], [roots[index] for index in range(1, count)]


def windows_containment_controls(parent):
    """A failed job boundary must never start the real owner uncontained."""
    if os.name != 'nt':
        print('SKIP Windows containment controls: non-Windows host')
        return 0
    import ast
    import ctypes
    import threading
    from unittest import mock

    source = HELPER.read_text().split("<<'PYDISPOSITION'\n", 1)[1].split('\nPYDISPOSITION', 1)[0]
    definitions = [node for node in ast.parse(source).body
                   if isinstance(node, (ast.FunctionDef, ast.ClassDef))
                   and node.name in {'refuse', 'OwnerTimeout', 'windows_owner'}]
    namespace = dict(os=os, subprocess=subprocess, tempfile=tempfile, time=time,
                     Path=Path, live=[], gate=threading.Lock())
    exec(compile(ast.Module(body=definitions, type_ignores=[]), str(HELPER), 'exec'), namespace)
    original_dll, original_popen = ctypes.WinDLL, subprocess.Popen
    original_temporary_file = tempfile.TemporaryFile
    failures = []

    class Call:
        def __init__(self, function): self.function = function
        def __call__(self, *args): return self.function(*args)

    for failure in (None, 'CreateJobObjectW', 'SetInformationJobObject', 'AssignProcessToJobObject',
                    'TemporaryFile', 'Popen', 'AssignProcessToJobObjectError'):
        label = failure or 'owned-positive'
        marker = parent / (label + '.started')
        processes, jobs, containment = [], [], []
        kernel = original_dll('kernel32')
        kernel.CreateJobObjectW.restype = ctypes.c_void_p
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel.GetHandleInformation.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]

        def create(*args):
            if failure == 'CreateJobObjectW': return None
            job = kernel.CreateJobObjectW(*args)
            if job: jobs.append(job)
            return job

        class Kernel:
            CreateJobObjectW = Call(create)
            def __getattr__(self, name):
                if name == 'AssignProcessToJobObject' and failure == 'AssignProcessToJobObjectError':
                    def unavailable(*args): raise OSError('injected assignment failure')
                    return Call(unavailable)
                if name == failure: return Call(lambda *args: 0)
                return getattr(kernel, name)

        def dll(name, *args, **kwargs):
            return Kernel() if name == 'kernel32' else original_dll(name, *args, **kwargs)

        def launch(*args, **kwargs):
            limits = ctypes.create_string_buffer(144 if ctypes.sizeof(ctypes.c_void_p) == 8 else 112)
            assert jobs and kernel.QueryInformationJobObject(jobs[-1], 9, ctypes.byref(limits), len(limits), None)
            containment.append(int.from_bytes(limits.raw[16:20], 'little') == 0x2000)
            if failure == 'Popen': raise OSError('injected process creation failure')
            process = original_popen(*args, **kwargs)
            processes.append(process)
            return process

        def temporary_file(*args, **kwargs):
            if failure == 'TemporaryFile': raise OSError('injected temporary file failure')
            return original_temporary_file(*args, **kwargs)

        command = [sys.executable, '-I', '-B', '-c',
                   'from pathlib import Path;import sys;Path(sys.argv[1]).write_text("started")', str(marker)]
        error = None; result = None
        began = time.monotonic()
        try:
            with mock.patch.object(ctypes, 'WinDLL', side_effect=dll), \
                    mock.patch.object(subprocess, 'Popen', side_effect=launch), \
                    mock.patch.object(tempfile, 'TemporaryFile', side_effect=temporary_file):
                try: result = namespace['windows_owner'](command)
                except (ValueError, OSError) as exc: error = exc
            if failure:
                assert isinstance(error, ValueError) and str(error).startswith('unsupported Windows owner '), \
                    'containment failure was not refused: ' + repr((error, result))
                assert not marker.exists(), 'owner executed after containment failed'
                if failure in {'CreateJobObjectW', 'SetInformationJobObject', 'TemporaryFile', 'Popen'}:
                    assert not processes, 'owner created without a job handle'
            else:
                assert error is None and result[0] == 0 and marker.read_text() == 'started', (error, result)
            assert time.monotonic() - began < 5, 'containment failure exceeded bounded cleanup'
            assert all(containment), 'owner started without kill-on-close containment'
            assert all(process.poll() is not None for process in processes), 'suspended owner survived refusal'
            assert not namespace['live'], 'owner cleanup remained registered'
            flags = ctypes.c_ulong()
            assert all(not kernel.GetHandleInformation(job, ctypes.byref(flags)) for job in jobs), \
                'owner left a job handle open'
            print('PASS Windows-owner-' + label)
        except AssertionError as exc:
            failures.append(label + ': ' + str(exc))
            print('FAIL Windows-owner-' + label + ': ' + str(exc))
        finally:
            # These are only handles returned by this control's real Popen.
            for process in processes:
                if process.poll() is None: process.kill()
                process.wait(timeout=2)
            for job in jobs:
                flags = ctypes.c_ulong()
                if kernel.GetHandleInformation(job, ctypes.byref(flags)): kernel.CloseHandle(job)
    assert not failures, '\n'.join(failures)
    return 7


def interlock_containment_controls(parent):
    """The Stop interlock's own owner must refuse, never start uncontained."""
    if os.name != 'nt':
        print('SKIP Windows interlock containment controls: non-Windows host')
        return 0
    import ctypes
    from unittest import mock

    spec = importlib.util.spec_from_file_location('yield_stop_owner',
                                                  ROOT / 'skills/implementaudit/scripts/host-stop-interlock.py')
    stop = importlib.util.module_from_spec(spec); spec.loader.exec_module(stop)
    original_dll, original_popen = ctypes.WinDLL, subprocess.Popen
    failures = []

    class Call:
        def __init__(self, function): self.function = function
        def __call__(self, *args): return self.function(*args)

    for failure in (None, 'CreateJobObjectW', 'SetInformationJobObject', 'AssignProcessToJobObject', 'Popen'):
        label = failure or 'owned-positive'
        marker = parent / ('interlock-' + label + '.started')
        processes, jobs, containment = [], [], []
        kernel = original_dll('kernel32')
        kernel.CreateJobObjectW.restype = ctypes.c_void_p
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel.GetHandleInformation.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        kernel.QueryInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p,
                                                     ctypes.c_ulong, ctypes.c_void_p]

        def create(*args):
            if failure == 'CreateJobObjectW': return None
            job = kernel.CreateJobObjectW(*args)
            if job: jobs.append(job)
            return job

        class Kernel:
            CreateJobObjectW = Call(create)
            def __getattr__(self, name):
                if name == failure: return Call(lambda *args: 0)
                return getattr(kernel, name)

        def dll(name, *args, **kwargs):
            return Kernel() if name == 'kernel32' else original_dll(name, *args, **kwargs)

        def launch(*args, **kwargs):
            limits = ctypes.create_string_buffer(144 if ctypes.sizeof(ctypes.c_void_p) == 8 else 112)
            assert jobs and kernel.QueryInformationJobObject(jobs[-1], 9, limits, len(limits), None)
            containment.append(int.from_bytes(limits.raw[16:20], 'little') == 0x2000)
            if failure == 'Popen': raise OSError('injected process creation failure')
            process = original_popen(*args, **kwargs)
            processes.append(process)
            return process

        command = [sys.executable, '-I', '-B', '-c',
                   'from pathlib import Path;import sys;Path(sys.argv[1]).write_text("started")', str(marker)]
        error = None; result = None
        began = time.monotonic()
        try:
            with mock.patch.object(ctypes, 'WinDLL', side_effect=dll), \
                    mock.patch.object(subprocess, 'Popen', side_effect=launch):
                try: result = stop.windows_owner(command, cwd=str(parent), env=dict(os.environ), timeout=10)
                except (stop.InterlockUnavailable, OSError) as exc: error = exc
            if failure:
                assert isinstance(error, OSError if failure == 'Popen' else stop.InterlockUnavailable), \
                    'containment failure was not refused: ' + repr((error, result))
                assert not marker.exists(), 'owner executed after containment failed'
                if failure != 'AssignProcessToJobObject':
                    assert not processes, 'owner created without a configured job'
            else:
                assert error is None and result.returncode == 0 and marker.read_text() == 'started', (error, result)
            assert time.monotonic() - began < 5, 'containment failure exceeded bounded cleanup'
            assert all(containment), 'owner started without kill-on-close containment'
            assert all(process.poll() is not None for process in processes), 'suspended owner survived refusal'
            flags = ctypes.c_ulong()
            assert all(not kernel.GetHandleInformation(job, ctypes.byref(flags)) for job in jobs), \
                'owner left a job handle open'
            print('PASS Windows-interlock-owner-' + label)
        except AssertionError as exc:
            failures.append(label + ': ' + str(exc))
            print('FAIL Windows-interlock-owner-' + label + ': ' + str(exc))
        finally:
            # These are only handles returned by this control's real Popen.
            for process in processes:
                if process.poll() is None: process.kill()
                process.wait(timeout=2)
            for job in jobs:
                flags = ctypes.c_ulong()
                if kernel.GetHandleInformation(job, ctypes.byref(flags)): kernel.CloseHandle(job)
    # The owner's job gets a private temporary directory. A terminated job
    # cannot run its own exit handlers, so the owner removes that directory,
    # and only that directory, on every path.
    foreign = parent / 'interlock-temporary-foreign'; foreign.mkdir()
    sentinel = foreign / 'sentinel'; sentinel.write_text('kept')
    seen = parent / 'interlock-temporary.seen'
    prefix = ('import os,subprocess,sys,tempfile,time\nhome=tempfile.gettempdir()\n'
              'open(sys.argv[1],"w").write(home)\nopen(os.path.join(home,"left"),"w").write("x")\n')
    holder = 'import sys,time\nheld=open(sys.argv[1],"w")\ntime.sleep(30)\n'
    for label, body, bound in (
            ('positive', '', 10),
            ('timeout', 'subprocess.Popen([sys.executable,"-I","-B","-c",%r,os.path.join(home,"held")])\n'
                        'time.sleep(30)\n' % holder, 2),
            ('replaced', 'os.remove(os.path.join(home,"left"));os.rmdir(home)\n'
                         'import _winapi;_winapi.CreateJunction(sys.argv[2],home)\n', 10)):
        lease = parent / ('interlock-temporary-' + label); lease.mkdir()
        error = None; result = None; began = time.monotonic()
        try:
            with mock.patch.object(tempfile, 'tempdir', str(lease)):
                try:
                    result = stop.windows_owner([sys.executable, '-I', '-B', '-c', prefix + body, str(seen), str(foreign)],
                                                cwd=str(parent), env=dict(os.environ), timeout=bound)
                except (stop.InterlockUnavailable, subprocess.TimeoutExpired) as exc: error = exc
            elapsed = time.monotonic() - began
            home = Path(seen.read_text())
            assert home.parent == lease, 'owner did not receive a private temporary directory: ' + str(home)
            left = sorted(path.name for path in lease.iterdir())
            if label == 'positive':
                assert error is None and result.returncode == 0, (error, result)
            elif label == 'timeout':
                assert isinstance(error, subprocess.TimeoutExpired) and elapsed < 2 + 5, (error, elapsed)
            else:
                assert isinstance(error, stop.InterlockUnavailable), \
                    'replaced temporary directory was not refused: ' + repr((error, result))
                assert left == [home.name] and os.path.isdir(home), 'replaced temporary directory entry was removed'
                os.rmdir(home)  # the junction itself, created by this control
            if label != 'replaced':
                assert not left, 'owner left temporary entries: ' + repr(left)
            assert sentinel.read_text() == 'kept' and sorted(path.name for path in foreign.iterdir()) == ['sentinel'], \
                'cleanup reached outside the owner temporary directory'
            print('PASS Windows-interlock-owner-temporary-' + label)
        except AssertionError as exc:
            failures.append('temporary-' + label + ': ' + str(exc))
            print('FAIL Windows-interlock-owner-temporary-' + label + ': ' + str(exc))
    assert not failures, '\n'.join(failures)
    return 8


def owner_timeout_controls(parent, *, selected=None):
    """An owner that cannot finish inside its fixed bound is not a refused record."""
    def wanted(name): return selected is None or name in selected
    helper = HELPER.as_posix(); count = 0
    def composed(root, *, cwd=None, environment=None):
        return _bounded([_bash(), helper, '--turn-disposition', 'NONTERMINAL_YIELD', root.as_posix()],
                        cwd=cwd, environment=environment)
    if wanted('forced-owner-timeout'):
        # Hold only the inner owner's late yield predicate past the unchanged
        # ten-second bound. The record itself is the ordinary valid positive.
        root = write_case(parent / 'forced-owner-timeout')
        state = root / 'STATE.md'; state.write_bytes(state.read_bytes().replace(b'\r\n', b'\n'))
        schedule = parent / 'forced-owner-timeout.bash'; trigger = parent / 'forced-owner-timeout.trigger'
        schedule.write_bytes(('python() {\n'
            '  if ' + late_yield_condition(root) + '; then\n'
            '    case "$4" in */STATE.md) printf reached > ' + shlex.quote(trigger.as_posix()) + '; sleep 14 ;; esac\n'
            '  fi\n  ' + shlex.quote(Path(sys.executable).as_posix()) + ' "$@"\n}\nexport -f python\n').encode())
        before = inventory(root)
        # The command's whole temporary area is a private lease: whatever is
        # left in it after the return was left by this command's owners.
        lease = parent / 'forced-owner-timeout-temporary'; lease.mkdir()
        result = composed(root, environment={'BASH_ENV': schedule.as_posix(),
                                             **dict.fromkeys(('TMPDIR', 'TMP', 'TEMP'), str(lease))})
        assert trigger.exists(), 'forced-owner-timeout: scheduled owner boundary was not reached\n' + result.stdout + result.stderr
        assert result.returncode == 1 and result.stdout == '', 'forced-owner-timeout: an unfinished owner must still block\n' + result.stdout + result.stderr
        assert result.stderr == 'validate-run-root: OWNER_TIMEOUT: packaged owner read timed out; no disposition\n', \
            'forced-owner-timeout: unfinished owner misreported as a record finding: ' + result.stderr
        assert inventory(root) == before, 'forced-owner-timeout: validator mutated its inputs'
        # Output files of just-terminated processes can outlive the return by
        # milliseconds; a directory the killed owner made never goes by itself.
        settle = time.monotonic() + 2
        while any(lease.iterdir()) and time.monotonic() < settle: time.sleep(0.05)
        left = sorted(path.name for path in lease.iterdir())
        assert not left, 'forced-owner-timeout: the timed-out owner left temporary entries: ' + repr(left)
        count += 1; print('PASS owner-timeout-is-not-record-refusal')
    if wanted('interlock-timeout-reason'):
        spec = importlib.util.spec_from_file_location('yield_stop_reason',
                                                      ROOT / 'skills/implementaudit/scripts/host-stop-interlock.py')
        stop = importlib.util.module_from_spec(spec); spec.loader.exec_module(stop)
        receipt = Path('native-stop-receipt.json')
        refused = stop.block_reason(receipt, None,
            'validate-run-root: RECORD_REFUSED: requested yield cannot downgrade actual claims; no disposition\n')
        unfinished = stop.block_reason(receipt, None,
            'validate-run-root: OWNER_TIMEOUT: packaged owner read timed out; no disposition\n')
        outer = stop.block_reason(receipt, {'type': 'TimeoutExpired', 'phase': 'record_validation'}, '')
        other = stop.block_reason(receipt, {'type': 'InterlockUnavailable', 'phase': 'record_validation'},
            'validate-run-root: OWNER_TIMEOUT: packaged owner read timed out; no disposition\n')
        assert 'correct the actual refusal' in refused and 'OWNER_TIMEOUT' not in refused, refused
        assert unfinished == outer and 'OWNER_TIMEOUT' in unfinished and 'correct the actual refusal' not in unfinished \
            and 'do not alter the record' in unfinished and str(receipt) in unfinished, unfinished
        assert other == refused, 'a non-timeout interlock failure must keep the existing refusal instruction'
        count += 1; print('PASS interlock-timeout-reason-is-distinct-and-blocking')
    if wanted('claimed-multi-root-composed'):
        repo, target, siblings = claimed_family(parent, 3)
        direct = _bounded([_bash(), helper, '--nonterminal-yield', target.as_posix()], cwd=str(repo))
        assert direct.returncode == 0 and 'nonterminal yield record ok' in direct.stdout, \
            'claimed-multi-root: direct owner refused the constructed valid record\n' + direct.stdout + direct.stderr
        before = {str(root): inventory(root) for root in (target, *siblings)}
        result = composed(target, cwd=str(repo))
        assert 'RECORD_REFUSED' not in result.stderr and 'OUT_OF_PROFILE' not in result.stderr \
            and result.stderr.count('no disposition') <= 1, \
            'claimed-multi-root: valid record reported as a record finding: ' + result.stderr
        assert result.returncode == 0 and json.loads(result.stdout).get('record_disposition') == 'NONTERMINAL_YIELD', \
            'claimed-multi-root: valid record received no disposition inside the unchanged owner bound: ' + result.stdout + result.stderr
        assert before == {str(root): inventory(root) for root in (target, *siblings)}, \
            'claimed-multi-root: composed validator mutated a claimed root'
        count += 1; print('PASS claimed-multi-root-composed-yield')
    if wanted('timeout-orphan-no-survivor'):
        # The held owner also leaves a grandchild whose own parent has already
        # exited and which inherited the owner's output handles. A kill that
        # follows parent links cannot find it. The unchanged bound must still
        # return promptly and must end that grandchild too.
        root = write_case(parent / 'timeout-orphan')
        state = root / 'STATE.md'; state.write_bytes(state.read_bytes().replace(b'\r\n', b'\n'))
        schedule = parent / 'timeout-orphan.bash'; program = parent / 'timeout-orphan.py'
        identity = parent / 'timeout-orphan.pid'; beat = parent / 'timeout-orphan.beat'
        program.write_bytes(b'import os,sys,time\n'
                            b'open(sys.argv[1],"w").write(str(os.getpid()))\n'
                            b'for n in range(450):\n'
                            b'    open(sys.argv[2],"w").write(str(n));time.sleep(0.1)\n'
                            b'open(sys.argv[2],"w").write("finished")\n')
        real = shlex.quote(Path(sys.executable).as_posix())
        schedule.write_bytes(('python() {\n'
            '  if ' + late_yield_condition(root) + '; then\n'
            '    case "$4" in */STATE.md) ( ' + real + ' -B ' + shlex.quote(program.as_posix()) + ' '
            + shlex.quote(identity.as_posix()) + ' ' + shlex.quote(beat.as_posix()) + ' & ); sleep 14 ;; esac\n'
            '  fi\n  ' + real + ' "$@"\n}\nexport -f python\n').encode())
        before = inventory(root); began = time.monotonic()
        result = composed(root, environment={'BASH_ENV': schedule.as_posix()})
        elapsed = time.monotonic() - began
        assert identity.exists(), 'timeout-orphan: scheduled owner boundary was not reached\n' + result.stdout + result.stderr
        seen = beat.read_bytes(); time.sleep(1.0); alive = beat.read_bytes() != seen
        if alive:
            # End only the process this control created, then fail below.
            if os.name == 'posix':
                try: os.kill(int(identity.read_bytes()), signal.SIGKILL)
                except ProcessLookupError: pass
            else:
                subprocess.run([str(Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'System32/taskkill.exe'),
                                '/PID', identity.read_bytes().decode(), '/F'], capture_output=True)
        assert result.returncode == 1 and result.stdout == '' and result.stderr == \
            'validate-run-root: OWNER_TIMEOUT: packaged owner read timed out; no disposition\n', \
            'timeout-orphan: unfinished owner must block with the fixed reason\n' + result.stdout + result.stderr
        assert elapsed < 15, 'timeout-orphan: validator returned %.1f s after start; the ten-second owner bound ' \
            'plus five seconds was exceeded (grandchild heartbeat %s)' % (elapsed, seen.decode())
        assert not alive and seen != b'finished', \
            'timeout-orphan: the grandchild outlived the owner bound (heartbeat %s)' % seen.decode()
        assert inventory(root) == before, 'timeout-orphan: validator mutated its inputs'
        count += 1; print('PASS owner-timeout-returns-and-leaves-no-descendant')
    if wanted('concurrent-serial-precedence'):
        # Sibling selections and dependency rechecks may overlap, but what is
        # reported must be what the one-at-a-time order reports. Each case holds
        # the earlier member so that a later member finishes first.
        fresh = parent / 'concurrent-serial-precedence'; fresh.mkdir()
        repo, target, siblings = claimed_family(fresh, 3)
        first, second = sorted(siblings, key=lambda path: path.name)
        real = shlex.quote(Path(sys.executable).as_posix())
        def direct(name=None, body=''):
            environment = None
            if name:
                schedule = parent / (name + '.bash')
                schedule.write_bytes(('python() {\n' + body + '  ' + real + ' "$@"\n}\nexport -f python\n').encode())
                environment = {'BASH_ENV': schedule.as_posix()}
            return _bounded([_bash(), helper, '--nonterminal-yield', target.as_posix()], cwd=str(repo), environment=environment)
        def outcome(result): return (result.returncode, result.stdout, result.stderr)
        def held(root): return ('  if [ "${3:-}" = --run-root ]; then case "$4" in */' + root.name + ') sleep 3 ;; esac; fi\n')
        disposition = b'\n\nPARALLEL: Distinct constructed sibling with its own controller.\n'
        before = {str(root): inventory(root) for root in (target, *siblings)}
        # Final recheck: the earlier dependency fails late and plainly, a later
        # one is out of profile at once. The earlier failure is still reported
        # first, and the out-of-profile exit then ends the run as before.
        marks = [(parent / ('serial-precedence-mark-' + str(n))).as_posix() for n in (1, 2)]
        result = direct('serial-precedence-recheck',
            '  if ' + single_dependency_condition(target, '--optional') + '; then\n'
            '    case "$8" in\n'
            '      */' + first.name + '/.claimed) if [ -e ' + shlex.quote(marks[0]) + ' ]; then sleep 2; return 1; fi; : > ' + shlex.quote(marks[0]) + ' ;;\n'
            '      */' + second.name + '/.claimed) if [ -e ' + shlex.quote(marks[1]) + ' ]; then return 3; fi; : > ' + shlex.quote(marks[1]) + ' ;;\n'
            '    esac\n'
            '  fi\n')
        assert outcome(result) == (3, 'validate-run-root: nonterminal yield record ok (source-only; host enforcement unavailable)\n',
            'validate-run-root: ERROR: yield read-set dependency recheck failed\n'
            'validate-run-root: ERROR: yield read-set consumed dependency changed during validation\n'), \
            'serial-precedence: recheck outcomes must be consumed in dependency order\n' + result.stdout + result.stderr
        assert before == {str(root): inventory(root) for root in (target, *siblings)}, \
            'serial-precedence: recheck validator mutated a claimed root'
        # Late drift: two consumed sibling files change after their capture and
        # before the final recheck. Both changes are still found and reported.
        drift = [first / 'STATE.md', second / '.claimed']
        kept = [path.read_bytes() for path in drift]
        result = direct('serial-precedence-drift',
            '  if ' + late_yield_condition(target) + '; then\n'
            '    case "$4" in */STATE.md) '
            + ' '.join("printf '\\n' >> " + shlex.quote(path.as_posix()) + ';' for path in drift) + ' ;; esac\n'
            '  fi\n')
        changed = [path.read_bytes() for path in drift]
        for path, data in zip(drift, kept): path.write_bytes(data)
        assert changed == [data + b'\n' for data in kept], \
            'serial-precedence: scheduled late drift boundary was not reached exactly once'
        assert outcome(result) == (1, 'validate-run-root: nonterminal yield record ok (source-only; host enforcement unavailable)\n',
            'validate-run-root: ERROR: yield read-set consumed dependency changed during validation\n' * 2
            + 'validate-run-root: 2 error(s)\n'), \
            'serial-precedence: late drift of consumed sibling files must still be refused\n' + result.stdout + result.stderr
        assert before == {str(root): inventory(root) for root in (target, *siblings)}, \
            'serial-precedence: drift control did not restore the claimed roots'
        original = {}
        for sibling in (first, second):
            state = sibling / 'STATE.md'; original[sibling] = state.read_bytes()
            assert original[sibling].count(disposition) == 1, 'serial-precedence: constructed sibling disposition is missing'
            state.write_bytes(original[sibling].replace(disposition, b'\n'))
        before = {str(root): inventory(root) for root in (target, *siblings)}
        plain = direct()
        assert outcome(plain) == (1, '', ''.join('validate-run-root: ERROR: newly claimed root has undispositioned sibling: '
            + sibling.name + '\n' for sibling in (first, second)) + 'validate-run-root: 2 error(s)\n'), \
            'serial-precedence: two refusing siblings must be reported in sibling order\n' + plain.stdout + plain.stderr
        for name, root in (('held-first', first), ('held-second', second)):
            result = direct('serial-precedence-' + name, held(root))
            assert outcome(result) == outcome(plain), \
                'serial-precedence: ' + name + ' changed the reported refusals\n' + result.stdout + result.stderr
        result = composed(target, cwd=str(repo))
        assert outcome(result) == (1, '', 'validate-run-root: RECORD_REFUSED: packaged owner refused: validate-run-root.sh\n'
            + plain.stdout + plain.stderr + '; no disposition\n'), \
            'serial-precedence: composed owner must report the same ordered refusals\n' + result.stdout + result.stderr
        assert before == {str(root): inventory(root) for root in (target, *siblings)}, \
            'serial-precedence: validator mutated a claimed root'
        for sibling in (first, second): (sibling / 'STATE.md').write_bytes(original[sibling])
        count += 1; print('PASS concurrent-schedule-keeps-serial-refusal-precedence')
    if wanted('timely-exit-lingering-descendant'):
        # The owner itself finishes well inside the bound, but it leaves a
        # running descendant that inherited its output. Before the output went
        # to files, the open pipe kept such an owner from counting as complete.
        # It must still not count, and the descendant must not outlive the bound.
        root = write_case(parent / 'lingering-descendant')
        state = root / 'STATE.md'; state.write_bytes(state.read_bytes().replace(b'\r\n', b'\n'))
        schedule = parent / 'lingering-descendant.bash'; program = parent / 'lingering-descendant.py'
        identity = parent / 'lingering-descendant.pid'; beat = parent / 'lingering-descendant.beat'
        program.write_bytes(b'import os,sys,time\n'
                            b'open(sys.argv[1],"w").write(str(os.getpid()))\n'
                            b'for n in range(450):\n'
                            b'    open(sys.argv[2],"w").write(str(n));time.sleep(0.1)\n'
                            b'open(sys.argv[2],"w").write("finished")\n')
        real = shlex.quote(Path(sys.executable).as_posix())
        schedule.write_bytes(('python() {\n'
            '  if ' + late_yield_condition(root) + '; then\n'
            '    case "$4" in */STATE.md) ( ' + real + ' -B ' + shlex.quote(program.as_posix()) + ' '
            + shlex.quote(identity.as_posix()) + ' ' + shlex.quote(beat.as_posix()) + ' & ) ;; esac\n'
            '  fi\n  ' + real + ' "$@"\n}\nexport -f python\n').encode())
        before = inventory(root); began = time.monotonic()
        result = composed(root, environment={'BASH_ENV': schedule.as_posix()})
        elapsed = time.monotonic() - began
        assert identity.exists(), 'lingering-descendant: scheduled owner boundary was not reached\n' + result.stdout + result.stderr
        while not beat.exists() and time.monotonic() - began < elapsed + 5: time.sleep(0.1)
        seen = beat.read_bytes(); time.sleep(1.0); alive = beat.read_bytes() != seen
        if alive:
            # End only the process this control created, then fail below.
            if os.name == 'posix':
                try: os.kill(int(identity.read_bytes()), signal.SIGKILL)
                except ProcessLookupError: pass
            else:
                subprocess.run([str(Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'System32/taskkill.exe'),
                                '/PID', identity.read_bytes().decode(), '/F'], capture_output=True)
        assert result.returncode == 1 and result.stdout == '' and result.stderr == \
            'validate-run-root: OWNER_TIMEOUT: packaged owner read timed out; no disposition\n', \
            'lingering-descendant: an owner whose descendant is still running must block with the fixed reason\n' \
            + result.stdout + result.stderr
        assert elapsed < 15, 'lingering-descendant: validator returned %.1f s after start; the ten-second owner bound ' \
            'plus five seconds was exceeded (descendant heartbeat %s)' % (elapsed, seen.decode())
        assert not alive and seen != b'finished', \
            'lingering-descendant: the descendant outlived the owner bound (heartbeat %s)' % seen.decode()
        assert inventory(root) == before, 'lingering-descendant: validator mutated its inputs'
        count += 1; print('PASS timely-owner-exit-with-running-descendant-is-not-complete')
    if selected is not None:
        assert count == len(selected), 'unknown or unavailable owner-timeout selector'
    return count


def main():
    if sys.argv[1:] == ['--windows-containment-controls']:
        with tempfile.TemporaryDirectory(prefix='.owner-containment-', dir=ROOT) as temporary:
            windows_containment_controls(Path(temporary))
        return
    cases = []
    # A valid current progress record must pass; missing mode is an explicit
    # feature-gap assertion on the old owner, never an accidental import error.
    cases.append(("TY5-progress", True, {}, {}, ""))
    pause = {"Status": "PAUSED", "Pause reason": "Clarification of target dataset is required",
             "Resume point": "Input selection before processing",
             "Pause trigger": "clarification", "Next action": "Ask the owner which dataset is intended"}
    cases.append(("TY1-required-clarification", True, pause, {}, ""))
    cases.append(("TY2-owner-authority-wait", True, pause | {
        "Pause trigger": "owner-authority", "Pause reason": "Publication authority is absent",
        "Authorization state": "Publication not authorized; no effect performed",
        "Next action": "Request the exact publication grant from the owner"}, {}, ""))
    blocked = {"Status": "BLOCKED", "Blocker": "external-job-27 has no terminal output",
               "Containment": "No dependent effect or completion claim is admitted",
               "Next probe": "Read external-job-27 terminal status after its owner update",
               "Next action": "Inspect external-job-27 after the owner update"}
    cases.append(("TY3-external-dependency", True, blocked, {}, ""))
    cases.append(("suffixed-probe-template", False, blocked | {"Next probe": "Read <path>/external-job-27.json"}, {}, ""))
    pause_record = ("\nIMPLEMENTAUDIT_PAUSE\nPhase: 1\nStatus: paused at boundary\n"
                    "Last completed step: Smoke A input validation\nSTATE.md: updated\n")
    cases.append(("TY4-user-pause", True, pause | {"Pause trigger": "user-interruption", "Pause phase context": "IN_PROGRESS"}, {}, pause_record))
    interruption = {"Status": "INTERRUPTED", "Stop source": "owner-event-17",
                    "Interruption point": "Smoke A input validation", "Interruption log": "1",
                    "Next action": "Wait for owner-event-17 continuation authorization"}
    log = "| 1 | i17 | 1 | input-contract | owner-event-17 at Smoke A input validation | Hold affected work | checkpoint C1 | open (rerun pending) |\n"
    cases.append(("TY4-owner-interruption", True, interruption, {}, log))
    intake = {"Phase": "intake", "Status": "open", "Pending decision": "Which of two input datasets is intended",
              "Last check": "not-yet-run: input dataset identity needs the owner answer",
              "Next action": "Ask the owner to select the input dataset"}
    cases.append(("TY5-open-intake", True, intake, {"phase": False}, ""))
    cases.append(("TY5-ready-dispatch", True, {"Status": "READY_TO_DISPATCH", "Pending decision": "Dispatch the reviewed phase1 verifier"}, {}, ""))
    for field in ("Last check", "Next action", "Owner/source", "Authorization state", "Re-entry condition",
                  "Current checkpoint", "Last completed step", "Audit object state", "Phase"):
        cases.append(("TY6-missing-" + field, False, {}, {"omit": (field,)}, ""))
    for value in ("", "none", "pending", "TODO", "run it", "continue", "wait for it"):
        cases.append(("TY6-vague-next-" + repr(value), False, {"Next action": value}, {}, ""))
    cases.extend([
        ("terminal-object-not-yield", False, {"Audit object state": "terminal verified closure"}, {}, ""),
        ("done-is-not-yield", False, {"Status": "DONE"}, {}, ""),
        ("bare-paused", False, {"Status": "PAUSED"}, {}, ""),
        ("bare-blocked", False, {"Status": "BLOCKED"}, {}, ""),
        ("bare-interrupted", False, {"Status": "INTERRUPTED"}, {}, ""),
        ("open-without-decision", False, {"Status": "open"}, {}, ""),
        ("ready-without-decision", False, {"Status": "READY_TO_DISPATCH"}, {}, ""),
        ("user-pause-record-missing", False, pause | {"Pause trigger": "user-interruption", "Pause phase context": "IN_PROGRESS"}, {}, ""),
        ("user-pause-foreign-phase", False, pause | {"Pause trigger": "user-interruption", "Pause phase context": "IN_PROGRESS"}, {}, pause_record.replace("Phase: 1", "Phase: 2")),
        ("user-pause-state-not-updated", False, pause | {"Pause trigger": "user-interruption", "Pause phase context": "IN_PROGRESS"}, {}, pause_record.replace("STATE.md: updated", "STATE.md: not updated")),
        ("interruption-log-absent", False, interruption, {}, ""),
        ("interruption-log-foreign", False, interruption, {}, log.replace("owner-event-17", "owner-event-18")),
        ("blocker-no-containment", False, blocked, {"omit": ("Containment",)}, ""),
        ("blocker-no-probe", False, blocked, {"omit": ("Next probe",)}, ""),
        ("missing-phase-spec", False, {}, {"phase": False}, ""),
    ])
    # Independent review found these counterexamples after the first 45 passed.
    cases.extend([
        ("interruption-prefix-is-foreign", False, interruption | {"Stop source": "owner-event-1"}, {}, log),
        ("interruption-suffix-is-foreign", False, interruption | {"Stop source": "event-17"}, {}, log),
        ("interruption-phase-is-foreign", False, interruption, {}, log.replace("| i17 | 1 |", "| i17 | 2 |")),
        ("interruption-duplicate-row", False, interruption, {}, log + log),
        ("interruption-legacy-row", True, interruption, {"legacy_andon": True}, log.replace("| 1 | i17 |", "| 1 |")),
        ("concrete-check-action", True, {"Next action": "Check external-job-27 terminal status"}, {}, ""),
        ("concrete-execute-action", True, {"Next action": "Execute tests/run-root-validation.test.sh and inspect its exit status"}, {}, ""),
        ("concrete-unfamiliar-action", True, {"Next action": "Recalculate case-27 checksum from its retained bytes"}, {}, ""),
        ("unresolved-command-template", False, {"Next action": "Run <command>"}, {}, ""),
        ("unresolved-target-template", False, {"Next action": "Check [target]"}, {}, ""),
        ("concrete-indexed-action", True, {"Next action": "Inspect external-job-27 JSON field records[0].id before resuming phase 1"}, {}, ""),
        ("concrete-parametrized-test-action", True, {"Next action": "Run pytest tests/test_config.py::test_load[linux] and inspect its exit status"}, {}, ""),
        ("concrete-braced-shell-action", True, {"Next action": "Inspect the output from printf '%s' {a,b} in case 27"}, {}, ""),
        ("unresolved-braced-command-template", False, {"Next action": "Run {command}"}, {}, ""),
        ("suffixed-command-template", False, {"Next action": "Run <command>.sh"}, {}, ""),
        ("suffixed-target-template", False, {"Next action": "Check [target]/status"}, {}, ""),
        ("embedded-path-template", False, {"Next action": "Read evidence/<path>/status.json"}, {}, ""),
        ("concrete-comparator", True, {"Next action": "Check that sample_count < expected_count for case-27"}, {}, ""),
        ("concrete-keyed-index", True, {"Next action": "Inspect records[path].id for case-27"}, {}, ""),
        ("concrete-shell-variable", True, {"Next action": "Inspect ${path}/case-27.json before resuming"}, {}, ""),
        ("quoted-phase-identity", True, {"Phase": "`1`"}, {}, ""),
        ("pause-conflicting-last-step", False, pause | {"Pause trigger": "user-interruption", "Pause phase context": "IN_PROGRESS"}, {},
         pause_record.replace("Last completed step: Smoke A input validation", "Last completed step: Step 11 phase verification")),
        ("pause-without-redundant-table-step", True, pause | {"Pause trigger": "user-interruption", "Pause phase context": "IN_PROGRESS"},
         {"omit": ("Last completed step",)}, pause_record),
    ])
    outside = pause | {"Pause trigger": "user-interruption", "Pause phase context": "OUTSIDE_PHASE",
                       "Phase": "intake", "Last check": "not-yet-run: owner paused before dispatch",
                       "Pause reason": "Owner paused intake before selecting the target",
                       "Resume point": "Resume input selection after the owner returns"}
    cases.extend([
        ("user-pause-before-intake-dispatch", True, outside,
         {"phase": False, "omit": ("Current checkpoint", "Last completed step")}, ""),
        ("user-pause-planned-numbered-phase", True, outside | {"Phase": "1"},
         {"omit": ("Current checkpoint", "Last completed step")}, ""),
        ("user-pause-outside-phase-rejects-fabricated-marker", False, outside,
         {"phase": False}, pause_record.replace("Phase: 1", "Phase: intake")),
        ("user-pause-context-missing", False, pause | {"Pause trigger": "user-interruption"}, {}, pause_record),
        ("user-pause-context-unknown", False, pause | {"Pause trigger": "user-interruption", "Pause phase context": "UNKNOWN"}, {}, pause_record),
        ("user-pause-active-context-requires-numbered-phase", False, outside | {"Pause phase context": "IN_PROGRESS"},
         {"phase": False}, pause_record.replace("Phase: 1", "Phase: intake")),
    ])
    external = pause | {"Pause trigger": "external-wait", "Pause reason": "external-job-27 terminal output is missing",
                        "Blocker": blocked["Blocker"], "Containment": blocked["Containment"],
                        "Next probe": blocked["Next probe"]}
    cases.append(("external-pause-complete", True, external, {}, ""))
    for missing in ("Blocker", "Containment", "Next probe"):
        cases.append(("external-pause-missing-" + missing, False, external, {"omit": (missing,)}, ""))
    for marker in ("AUDIT_COMPLETE", "IMPLEMENTAUDIT_RUN_COMPLETE", "AUDIT_HANDOFF", "ANDON_HANDOFF"):
        cases.append(("marker-cannot-use-yield-" + marker, False, {}, {}, "\n" + marker + "\n"))
    fifo_count = 0
    dependency_count = 0
    with ExitStack() as cleanup:
        parent = Path(cleanup.enter_context(tempfile.TemporaryDirectory(prefix="r37-yield-")))
        # The Bash race schedules intercept and invoke `python`. Keep those
        # hooks reachable on POSIX hosts that expose the interpreter as python3.
        if os.name == "posix" and shutil.which("python") is None:
            python3 = shutil.which("python3")
            if python3 is None:
                raise RuntimeError("yield test requires python or python3 on PATH")
            bin_dir = Path(tempfile.mkdtemp(prefix="hook-python-", dir=parent))
            (bin_dir / "python").symlink_to(Path(python3).resolve(strict=True))
            original_path = os.environ["PATH"]
            cleanup.callback(os.environ.__setitem__, "PATH", original_path)
            os.environ["PATH"] = str(bin_dir) + os.pathsep + original_path
        dependency_count = (consumed_read_set_controls(parent) + dependency_profile_controls(parent)
                            + background_read_set_controls(parent) + successor_review_controls(parent)
                            + owner_timeout_controls(parent) + windows_containment_controls(parent)
                            + interlock_containment_controls(parent))
        # Hold the specification and the log fixed while varying only the
        # selector. Cover the direct reader and its disposition consumer.
        for index, (selector, edit, reason) in enumerate((
                ("1", "", ""), ("\x601\x60", "", ""), ("0", "", "unsupported phase identity"),
                ("01", "", "unsupported phase identity"), ("\x6002\x60", "", "unsupported phase identity"),
                ("\u0662", "", "unsupported phase identity"),
                ("1", "\nPhase: 02\n", "unsupported phase identity"),
                ("1", "\nPhase: 2\n", "phase identity differs"),
                ("1", "\nPhase:\u00a02\n", "phase identity differs"),
                ("1", "\nphase : \x602\x60\n", "phase identity differs"),
                ("1", "\n# Phase\u200302\n", "unsupported phase identity"),
                ("\u00a01\u2003", "\nPhase:\u00a01\n", ""),
                ("1", "\n~~~\nPhase:\u00a02\n~~~\n", ""),
                ("1", "\n~~~\nPhase: 02\n~~~\n", ""))):
            for legacy in (True,False):
                rec = log.replace("| 1 | i17 |", "| 1 |") if legacy else log
                selected = write_case(parent / f"identity-{index}-{legacy}",
                                      interruption | {"Phase": selector}, legacy_andon=legacy, suffix=rec)
                phase_path = selected/'phases/phase-1.md'
                if edit:
                    phase_path.write_text(phase_path.read_text()+edit)
                before = inventory(selected)
                for mode in (["--nonterminal-yield"], ["--turn-disposition","NONTERMINAL_YIELD"]):
                    result = subprocess.run(["bash", str(HELPER), *mode, str(selected)], text=True,
                                            capture_output=True, timeout=30)
                    assert result.returncode == int(bool(reason)), (index,mode,result)
                    if reason:
                        assert reason in result.stderr and not result.stdout.strip(), (index,mode,result)
                    elif mode[0] == "--turn-disposition":
                        assert json.loads(result.stdout)["record_disposition"] == "NONTERMINAL_YIELD"
                    assert inventory(selected) == before
        print("PASS numeric selector and live heading contrasts (56 observations)")
        for index, (values, legacy, rec, reason) in enumerate((
                (intake | {"Phase":"\u00a0\x60intake\x60\u00a0"}, False, "", ""),
                (intake | {"Phase":"\u00a0\x60 \x60\u00a0"}, False, "", "missing concrete Phase"),
                (intake | {"Phase":"\u2003pending\u2003"}, False, "", "missing concrete Phase"),
                (interruption, False, log.replace("i17", "2"), ""),
                (interruption, True, log.replace("i17", "2"), "exact durable log row"))):
            selected = write_case(parent / f"scope-{index}", values, legacy_andon=legacy,
                                  phase=bool(rec), suffix=rec)
            before = inventory(selected)
            for mode in (["--nonterminal-yield"], ["--turn-disposition","NONTERMINAL_YIELD"]):
                result = subprocess.run(["bash", str(HELPER), *mode, str(selected)], text=True,
                                        capture_output=True, timeout=30)
                assert result.returncode == int(bool(reason)), (index, mode, result)
                if reason:
                    assert reason in result.stderr and not result.stdout.strip(), (index, mode, result)
                elif mode[0] == "--turn-disposition":
                    assert json.loads(result.stdout)["record_disposition"] == "NONTERMINAL_YIELD"
                assert inventory(selected) == before
        print("PASS phase presence and Andon layout contrasts (10 observations)")
        # Keep the inherited parser controls above. These governing twins
        # bind a canonical class, separator and data row to each header.
        for legacy in (True, False):
            for number, suffix, reason in (("1", "", ""), ("2", "", "exact durable log row"),
                                           ("1", " extra", "malformed Andon record row")):
                event = log.replace("i17 | 1 | input-contract", f"o17 | {number} | failed-criterion")
                if legacy:
                    event = event.replace("| o17 |", "|")
                selected = write_case(parent / f"layout-{legacy}-{number}-{bool(suffix)}", interruption,
                                      legacy_andon=legacy, suffix=event.rstrip()+suffix+"\n")
                if legacy:
                    state = selected/'STATE.md'
                    state.write_text(state.read_text().replace("|"+"---|"*8, "|"+"---|"*7))
                width = 7 if legacy else 8
                lines = (selected/'STATE.md').read_text().splitlines()[-3:]
                assert all(line.count("|") == width+1 for line in lines) and "failed-criterion" in lines[-1]
                before = inventory(selected)
                for mode in (["--nonterminal-yield"], ["--turn-disposition","NONTERMINAL_YIELD"]):
                    result = subprocess.run(["bash", str(HELPER), *mode, str(selected)], text=True,
                                            capture_output=True, timeout=30)
                    assert result.returncode == int(bool(reason)), (legacy, number, mode, result)
                    if reason:
                        assert reason in result.stderr and not result.stdout.strip(), result
                    elif mode[0] == "--turn-disposition":
                        assert json.loads(result.stdout)["record_disposition"] == "NONTERMINAL_YIELD"
                    assert inventory(selected) == before
        print("PASS canonical Andon layout twins (12 observations)")
        for index, (name, want, changes, kwargs, suffix) in enumerate(cases):
            root = write_case(parent / str(index), changes, suffix=suffix, **kwargs)
            before = inventory(root)
            result = subprocess.run(["bash", str(HELPER), "--nonterminal-yield", str(root)],
                                    text=True, capture_output=True, env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"})
            if (result.returncode == 0) != want:
                raise AssertionError(f"{name}: expected {'accept' if want else 'refuse'}, exit={result.returncode}\n{result.stdout}{result.stderr}")
            assert inventory(root) == before, f"{name}: read-only validator mutated run artifacts"
            if want:
                assert "nonterminal yield record ok" in result.stdout, f"{name}: generic structural success substituted for yield validation"
            print(f"PASS {name}")
        root = write_case(parent / "duplicate")
        state = root / "STATE.md"
        state.write_text(state.read_text().replace("| Status | IN_PHASE |", "| Status | IN_PHASE |\n| Status | PAUSED |"))
        result = subprocess.run(["bash", str(HELPER), "--nonterminal-yield", str(root)], capture_output=True)
        assert result.returncode != 0, "duplicate current status admitted"
        print("PASS duplicate-current-status")
        root = write_case(parent / "symlink")
        state = root / "STATE.md"
        target = parent / "aliased-state.md"
        state.rename(target)
        state.symlink_to(target)
        result = subprocess.run(["bash", str(HELPER), "--nonterminal-yield", str(root)], capture_output=True)
        assert result.returncode != 0, "symlink STATE admitted"
        print("PASS symlink-state")
        # Schedule a real temporary-record mutation between the two consumer
        # stages. The wrapper selects only the late predicate's argv shape;
        # it grants no authority and is never installed into a user environment.
        race = write_case(parent / "legacy-read-drift")
        wrapper = parent / "bin"
        wrapper.mkdir()
        trigger = parent / "mutation-triggered"
        python = wrapper / "python"
        python.write_text("\n".join([
            "#!" + sys.executable, "from pathlib import Path", "import os,sys",
            YIELD_WRAPPER_INPUTS,
            "if boundary == 'predicate':",
            "    state=run/'STATE.md'",
            "    state.write_text(state.read_text().replace('## Andon log','## Removed Andon log'))",
            "    Path(" + repr(str(trigger)) + ").write_text('observed')",
            "os.execv(" + repr(sys.executable) + ", [" + repr(sys.executable) + "] + sys.argv[1:])", ""
        ]))
        python.chmod(0o700)
        environment = os.environ | {"PATH": str(wrapper) + os.pathsep + os.environ["PATH"]}
        result = subprocess.run(["bash", str(HELPER), "--nonterminal-yield", str(race)],
                                text=True, capture_output=True, env=environment)
        assert trigger.exists(), "mutation schedule did not reach the late consumer"
        assert result.returncode != 0 and "yield read-set changed" in result.stderr, result.stdout + result.stderr
        print("PASS legacy-structural-yield-read-drift")
        # Both spellings accepted by the actual table consumer must select the
        # same phase member for the before/after read-set comparison.
        phase_wrapper = parent / "phase-bin"
        phase_wrapper.mkdir()
        python = phase_wrapper / "python"
        python.write_text("\n".join([
            "#!" + sys.executable, "from pathlib import Path", "import os,sys,subprocess",
            YIELD_WRAPPER_INPUTS,
            "if boundary == 'predicate':",
            "    result=subprocess.run([sys.executable]+sys.argv[1:])",
            "    phase=run/'phases/phase-1.md'",
            "    phase.write_text(phase.read_text()+'\\nPhase: 99\\n')",
            "    (run/'schedule-triggered').write_text(str(result.returncode))",
            "    raise SystemExit(result.returncode)",
            "os.execv(sys.executable,[sys.executable]+sys.argv[1:])", ""
        ]))
        python.chmod(0o700)
        environment = os.environ | {"PATH": str(phase_wrapper) + os.pathsep + os.environ["PATH"]}
        for label, phase in (("plain", "1"), ("quoted", "`1`")):
            race = write_case(parent / (label + "-phase-read-drift"), {"Phase": phase})
            result = subprocess.run(["bash", str(HELPER), "--nonterminal-yield", str(race)],
                                    text=True, capture_output=True, env=environment)
            assert (race / "schedule-triggered").read_text() == "0", "phase mutation must follow a successful predicate"
            assert result.returncode != 0 and "yield read-set changed" in result.stderr, result.stdout + result.stderr
            print("PASS " + label + "-phase-read-drift")
        # The regular-file lstat can race an actual FIFO replacement. Exercise
        # both new open sites without altering the source being executed.
        if hasattr(os, "mkfifo"):
            for stage, boundary in (("initial", "identity"), ("predicate", "predicate")):
                race = write_case(parent / (stage + "-fifo-race"))
                wrapper = parent / (stage + "-fifo-bin")
                wrapper.mkdir()
                trigger = parent / (stage + "-fifo-trigger.json")
                python = wrapper / "python"
                python.write_text("\n".join([
                    "#!" + sys.executable, "from pathlib import Path", "import os,sys,json",
                    YIELD_WRAPPER_INPUTS,
                    "if boundary == " + repr(boundary) + " and run == Path(" + repr(str(race)) + "):",
                    "    source=sys.stdin.read();prior_open=os.open",
                    "    trigger=Path(" + repr(str(trigger)) + ")",
                    "    def scheduled_open(path,flags,*rest,**kw):",
                    "        if str(path)==str(state) and not trigger.exists():",
                    "            state.rename(state.with_suffix('.regular-preimage'))",
                    "            os.mkfifo(state)",
                    "            trigger.write_text(json.dumps({'scheduled':True,'nonblock':bool(flags & getattr(os,'O_NONBLOCK',0))}))",
                    "        return prior_open(path,flags,*rest,**kw)",
                    "    os.open=scheduled_open;sys.argv=args[1:]",
                    "    exec(compile(source,'<unchanged-yield-consumer>','exec'),{'__name__':'__main__'})",
                    "else:",
                    "    os.execv(sys.executable,[sys.executable]+sys.argv[1:])", ""
                ]))
                python.chmod(0o700)
                process = subprocess.Popen(["bash", str(HELPER), "--nonterminal-yield", str(race)],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True,
                    env=os.environ | {"PATH": str(wrapper) + os.pathsep + os.environ["PATH"]})
                try:
                    stdout, stderr = process.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.communicate()
                    raise AssertionError(stage + " FIFO replacement blocked the read instead of refusing")
                observed = json.loads(trigger.read_text())
                assert observed == {"scheduled": True, "nonblock": True}, observed
                expected = "yield read-set unavailable" if stage == "initial" else "nonterminal yield refused"
                assert process.returncode != 0 and expected in stderr and "nonregular" in stderr, stdout + stderr
                if stage == "initial":
                    assert "yield read-set capture failed" in stderr, stderr
                fifo_count += 1
                print("PASS " + stage + "-fifo-replacement-refused")
            # At the same predicate boundary, replace the live file instead.
            # The retained predicate can finish, but the live recheck must refuse.
            race = write_case(parent / "live-predicate-fifo-race")
            live = race / "STATE.md"
            trigger = parent / "live-predicate-fifo-trigger"
            wrapper = parent / "live-predicate-fifo-bin"
            wrapper.mkdir()
            python = wrapper / "python"
            python.write_text("\n".join([
                "#!" + sys.executable, "from pathlib import Path", "import os,sys",
                YIELD_WRAPPER_INPUTS,
                "if boundary == 'predicate' and run == Path(" + repr(str(race)) + "):",
                "    live=run/'STATE.md'",
                "    assert state != live and state.is_file()",
                "    live.rename(live.with_suffix('.regular-preimage'))",
                "    os.mkfifo(live)",
                "    Path(" + repr(str(trigger)) + ").write_text(str(live))",
                "os.execv(sys.executable,[sys.executable]+sys.argv[1:])", ""
            ]))
            python.chmod(0o700)
            result = _bounded(["bash", str(HELPER), "--nonterminal-yield", str(race)],
                              environment={"PATH": str(wrapper) + os.pathsep + os.environ["PATH"]}, seconds=5)
            assert trigger.read_text() == str(live) and live.is_fifo() and live.with_suffix(".regular-preimage").is_file()
            assert result.returncode == 1 and "yield read-set unavailable: unsafe yield read-set member" in result.stderr \
                and "yield read-set recheck failed" in result.stderr, result.stdout + result.stderr
            fifo_count += 1
            print("PASS live-predicate-fifo-replacement-refused")
        else:
            print("SKIP FIFO race controls: host has no mkfifo")
    print(f"nonterminal-yield-cases: ok ({len(cases) + 5 + fifo_count + dependency_count} record controls; native Stop UNVERIFIED)")


if __name__ == "__main__":
    main()
