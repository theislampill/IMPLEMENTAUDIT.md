#!/usr/bin/env python3
"""Constructed mutation closure controls; no mutation producer or native effects.

Fresh ordinary claims and read-only consumers really execute. Target bytes are
created once. Mutation event histories and parameter-binding grants are modeled
data, not authentic completed operations or entitled production owner decisions.
Complete bounded evidence is emitted before temporary fixture cleanup, including
failure paths. Nothing from .git/config or the environment is archived.
"""
from __future__ import annotations
import argparse
import ast
import base64
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'skills/implementaudit'
PURE_NAMES = {'canonical', 'digest', 'simple_identity', 'utc_now', 'is_reparse',
              'path_identity', 'repo_relative', 'identity_rows', 'current_post_rows',
              'versioned_fence_fields', 'plan', 'observations', 'authority_record',
              'residue_row', 'result_record', 'journal_record'}
ENV = {k: v for k, v in os.environ.items() if not k.startswith(('GIT_', 'IMPLEMENTAUDIT_'))}
ENV.update(GIT_NO_LAZY_FETCH='1', PYTHONDONTWRITEBYTECODE='1', IMPLEMENTAUDIT_BASE='.IMPLEMENTAUDIT/runs')
ACTIVE = None
EMIT_BUNDLE = True


def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode('utf-8')

def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(value.encode('utf-8') if isinstance(value, str) else value)

def write_json(path, value):
    put(path, json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n')

def manifest(root):
    return {p.relative_to(root).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p.read_bytes())}
            for p in sorted(root.rglob('*')) if p.is_file()}

def call(out, label, argv, cwd, expected=None, timeout=55):
    argv = list(argv)
    if os.name == 'nt' and argv[0] == 'bash':
        argv[0] = r'C:\Program Files\Git\bin\bash.exe'
    result = subprocess.run([str(a) for a in argv], cwd=cwd, env=ENV,
                            capture_output=True, timeout=timeout)
    dest = out / 'calls' / label
    dest.mkdir(parents=True, exist_ok=False)
    put(dest / 'stdout.bin', result.stdout)
    put(dest / 'stderr.bin', result.stderr)
    record = {'label': label, 'argv': list(map(str, argv)), 'cwd': str(cwd),
              'exit': result.returncode, 'stdout_sha256': sha(result.stdout),
              'stderr_sha256': sha(result.stderr), 'scope': 'inert constructed source-property fixture'}
    write_json(dest / 'record.json', record)
    if expected is not None and result.returncode != expected:
        raise RuntimeError(f'{label}: setup/owner refusal {result.returncode}: ' + result.stderr.decode('utf-8', 'replace'))
    return result

def identity(path):
    """Closure custody identity; directory identity intentionally omits links."""
    info = path.lstat()
    if stat.S_ISDIR(info.st_mode):
        return {'kind': 'directory', 'device': info.st_dev, 'inode': info.st_ino}
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise RuntimeError('Fixture custody is not an ordinary unique file: ' + str(path))
    raw = path.read_bytes()
    return {'kind': 'regular', 'device': info.st_dev, 'inode': info.st_ino,
            'link_count': info.st_nlink, 'byte_length': len(raw), 'sha256': sha(raw)}

def producer_identity(path):
    """Exact incumbent read-only physical identity, distinct from custody."""
    source = (BASELINE / 'scripts/apply-observed-mutation.sh').read_text()
    code = source.split("<<'PY'\n", 1)[1].rsplit('\nPY', 1)[0]
    names = {'digest', 'is_reparse', 'path_identity'}
    nodes = [n for n in ast.parse(code).body if isinstance(n, ast.FunctionDef) and n.name in names]
    if {n.name for n in nodes} != names:
        raise RuntimeError('Pure identity whitelist differs')
    namespace = {'Path': Path, 'os': os, 'stat': stat, 'hashlib': hashlib}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), '<existing-pure-physical-identity>', 'exec'), namespace)
    return namespace['path_identity'](path)

def custody_identities(tx):
    values = {}
    for path in sorted(tx.rglob('*')):
        if path == tx / 'disposition.json':
            continue
        values[path.relative_to(tx).as_posix()] = identity(path)
    return values

def custody(tx):
    return sha(canonical(custody_identities(tx)))

def measured_subject(info, selected_return=None):
    run = Path(info['run']); tx = Path(info['tx'])
    return {'schema': 'implementaudit.observation-bound-mutation.closure-subject.v1',
            'run_root': str(run), 'claim_sha256': sha((run / '.claimed').read_bytes()),
            'transaction_id': info['transaction_id'], 'phase_authority': info['phase_projection'],
            'transaction_authority_sha256': sha((tx / 'authority.json').read_bytes()),
            'saved_result_sha256': sha((tx / 'result.json').read_bytes()),
            'journal_sha256': sha((tx / 'journal.json').read_bytes()) if (tx / 'journal.json').exists() else None,
            'transaction_custody_sha256': custody(tx), 'selected_live_return': selected_return}

def modeled_pending(repo, run, projection, out):
    """Reuse only existing pure serializers; recorded effects are not executed."""
    helper = (BASELINE / 'scripts/apply-observed-mutation.sh').read_text()
    code = helper.split("<<'PY'\n", 1)[1].rsplit('\nPY', 1)[0]
    tree = ast.parse(code)
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in PURE_NAMES]
    if {n.name for n in nodes} != PURE_NAMES:
        raise RuntimeError('Pure serializer whitelist differs')
    g = {'Path': Path, 'datetime': datetime, 'timezone': timezone, 'json': json,
         'hashlib': hashlib, 'os': os, 'stat': stat, 'empty_effect_digest': sha(b'[]'),
         'REPO': repo, 'RUN': run, 'SOURCE': repo / 'app.txt', 'DESTINATION': None,
         'source_name': 'app.txt', 'destination_name': None, 'operation': 'replace',
         'args': SimpleNamespace(phase=1, step=1), 'preimage_data': b'hello\n',
         'candidate_data': b'Hello\n', 'protected_route_requested': False,
         'fence_disposition': 'NOT_APPLICABLE',
         'COORDINATION_SCOPE': 'GOVERNED_HELPER_ROUTED_WRITERS_ONLY'}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), '<existing-pure-record-serializers>', 'exec'), g)
    raw_claim = (run / '.claimed').read_bytes()
    claim = dict(line.split('=', 1) for line in raw_claim.decode().splitlines())
    tid = claim['claim_id'] + '-p1-s1'; tx = run / 'mutation-transactions' / tid
    tx.mkdir(parents=True)
    paths = {'TX_PARENT': tx.parent, 'TX': tx, 'AUTHORITY': tx / 'authority.json',
             'JOURNAL': tx / 'journal.json', 'JOURNAL_TMP': tx / 'journal.tmp',
             'RESULT': tx / 'result.json', 'RESULT_TMP': tx / 'result.tmp',
             'DISPOSITION': tx / 'disposition.json', 'BACKUP': tx / 'backup.bin',
             'STAGE': tx / 'stage.bin', 'LOCK_ROOT': repo / '.IMPLEMENTAUDIT/.r36-locks',
             'LOCK_PARENT': repo / '.IMPLEMENTAUDIT', 'RELEASED_LOCK_ROOT': tx / 'released-locks'}
    paths['LOCK_GATE'] = paths['LOCK_ROOT'] / 'namespace.gate'
    g.update(paths)
    g.update(claim=claim, claim_bytes=raw_claim, claim_id=claim['claim_id'],
             transaction_id=tid, authority_projection=projection, planned_map={}, actual=[])
    pre_id = g['path_identity'](out / 'preimage.bin'); current_id = g['path_identity'](repo / 'app.txt')
    g['pre_rows'] = [{'path': 'app.txt', 'identity': pre_id}]
    g['candidate_rows'] = [{'path': 'app.txt', 'identity': {'kind': 'regular',
        **g['simple_identity'](b'Hello\n'), 'device': 0, 'inode': 0, 'link_count': 0}}]
    locks = [paths['LOCK_ROOT'] / (sha(k.encode()) + '.lock') for k in sorted(
        ['app.txt', f"object:{pre_id['device']}:{pre_id['inode']}"])]
    g['lock_paths'] = locks
    g['released_locks'] = {p: paths['RELEASED_LOCK_ROOT'] / p.name for p in locks}
    start = code.index('plan(SOURCE, ["source"]'); end = code.index('\ndef acquire_window_gate():', start)
    exec(compile(code[start:end], '<existing-pure-effect-plan>', 'exec'), g)
    put(paths['AUTHORITY'], g['canonical'](g['authority_record']()) + b'\n')

    def event(path, effect, before=None, after=None):
        row = {'sequence': len(g['actual']) + 1, 'scope': 'repo', 'path': g['repo_relative'](path),
               'effect': effect, 'before': before, 'after': after, 'outcome': 'applied'}
        if effect not in g['allowed'][('repo', row['path'])]:
            raise RuntimeError('Modeled effect is outside the existing plan')
        g['actual'].append(row)

    absent = {'kind': 'absent'}
    event(tx.parent, 'mkdir', absent, g['path_identity'](tx.parent)); event(run, 'fsync')
    event(tx, 'mkdir', absent, g['path_identity'](tx)); event(tx.parent, 'fsync')
    for verb in ('create', 'write', 'fsync'):
        event(paths['AUTHORITY'], verb, absent, g['path_identity'](paths['AUTHORITY']))
    event(tx, 'fsync'); event(repo / 'app.txt', 'replace', pre_id, current_id); event(repo, 'fsync')
    put(paths['JOURNAL'], g['canonical'](g['journal_record']('COMMITTED', (), g['actual'])) + b'\n')
    journal_id = g['path_identity'](paths['JOURNAL'])
    for verb in ('create', 'write', 'fsync'):
        event(paths['JOURNAL_TMP'], verb, absent, journal_id)
    event(paths['JOURNAL_TMP'], 'replace', journal_id, absent)
    event(paths['JOURNAL'], 'replace', absent, journal_id); event(tx, 'fsync')
    put(paths['RESULT'], g['canonical'](g['result_record'](
        'RECOVERY_REQUIRED', 'RESIDUE_RETAINED', [paths['JOURNAL']], g['actual'])) + b'\n')
    # The independent incumbent oracle receives a separate modeled live return.
    # The saved record remains its exact earlier serialization prefix.
    result_id = g['path_identity'](paths['RESULT'])
    for verb in ('create', 'write', 'fsync'):
        event(paths['RESULT'], verb, absent, result_id)
    event(tx, 'fsync', g['path_identity'](tx), g['path_identity'](tx))
    put(out / 'constructed-live-result.json', g['canonical'](g['result_record'](
        'RECOVERY_REQUIRED', 'RESIDUE_RETAINED', [paths['JOURNAL']], g['actual'])) + b'\n')
    return tid, tx

def load_info(out):
    info = json.loads((out / 'fixture-info.json').read_bytes())
    if manifest(Path(info['skill'])) != info['candidate_manifest']:
        raise RuntimeError('Frozen staged candidate changed')
    return info


def terminal_profile(repo, run, out):
    """Use the existing terminal fixture family without replacing a real claim."""
    spec = importlib.util.spec_from_file_location('mutation_yield_cases', ROOT / 'tests/nonterminal-yield-cases.py')
    producer = importlib.util.module_from_spec(spec); spec.loader.exec_module(producer)
    staging = out / 'profile-stage'
    producer.write_case(staging, {'Status': 'DONE', 'Audit object state': 'terminal verified closure',
        'Next action': 'Receive the exact constructed source-property result'})
    for path in sorted(staging.rglob('*')):
        if path.is_file() and path.name != '.claimed':
            put(run / path.relative_to(staging), path.read_bytes().replace(str(staging).encode(), str(run).encode()))
    shutil.rmtree(staging)  # This exact temporary data staging directory only.
    phase = run / 'phases/phase-1.md'
    text = phase.read_text()
    text = text.replace('IMPLEMENTAUDIT_PHASE_START\n', 'IMPLEMENTAUDIT_PHASE_START\nPhase: 1 of 1\n')
    text = re.sub(r'(?m)^Run root:.*$', 'Run root: ' + run.relative_to(repo).as_posix(), text)
    needle = '- Step 1: Fix the greeting casing'
    lines = text.splitlines()
    matching = [i for i, line in enumerate(lines) if line.startswith(needle)]
    if len(matching) != 1:
        raise RuntimeError('Existing exact phase fixture step differs')
    lines.insert(matching[0] + 1, '  mutation-authority: {"operation":"replace","source":"app.txt","destination":null}')
    text = '\n'.join(lines) + '\n'
    text = text.replace('In scope: app.txt', 'In scope: app.txt\nMutation scope: {"in":["app.txt"],"out":["README.md"]}')
    put(phase, text.replace('- [ ]', '- [x]').replace('Status recorded here.', 'Status: done'))
    roadmap = run / 'ROADMAP.md'; put(roadmap, roadmap.read_text().replace('| pending |', '| done |'))
    state = run / 'STATE.md'
    put(state, state.read_text() + '\n## Final closure checker inputs\n\n| Input | Value |\n|---|---|\n'
        '| Superseded plans | none |\n| Cycle-accounted plans | none |\n'
        '| Closure evidence | none |\n| Steer directory | ' + str(run) + ' |\n')
    head = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], env=ENV, text=True).strip()
    put(run / 'closure.md', 'AUDIT_START\nRound: 1\nAUDIT_START_ANCHOR: ' + head + '\n'
        'AUDIT_VERIFY\nAUDIT_VERIFY_ANCHOR: ' + head + '\nREANCHOR_DISPOSITION: unchanged\n'
        'REANCHOR_EVIDENCE: none\nequivalent_config_attempts: 1/1\nstochasticity_budget: none\n'
        'terminal_qualification: QUALIFIED\nre_verified / (re_verified + trust_prior) = 1 / (1 + 0) = 1\n'
        'claim: fixture-source | surface: source | status: verified | evidence-surface: source\n'
        'AUDIT_COMPLETE\nIMPLEMENTAUDIT_RUN_COMPLETE\n')


def no_change_record(repo, run, projection):
    """Exact existing no-effect v2 envelope; no producer operation is invoked."""
    claim = dict(line.split('=', 1) for line in (run / '.claimed').read_text().splitlines())
    physical = producer_identity(repo / projection['source'])
    virtual = dict(physical, device=0, inode=0, link_count=0)
    return {'schema': 'implementaudit.observation_bound_mutation.v2', 'transaction_id': None,
        'claim_id': claim['claim_id'], 'phase': projection['phase'], 'step': projection['step'],
        'authority_binding_sha256': projection['authority_binding_sha256'],
        'coordination_scope': 'GOVERNED_HELPER_ROUTED_WRITERS_ONLY', 'operation': projection['operation'],
        'status': 'NO_CHANGE', 'reason_code': 'NONE', 'source_path': projection['source'],
        'destination_path': projection['destination'],
        'pre_identities': [{'path': projection['source'], 'identity': physical}],
        'candidate_identities': [{'path': projection['source'], 'identity': virtual}],
        'post_identities': [{'path': projection['source'], 'identity': physical}],
        'planned_effect_set': [], 'planned_effect_set_sha256': sha(b'[]'), 'actual_effect_set': [], 'residue': []}


def install_constructed_binding(info):
    """A mechanical positive control; this record is explicitly no owner act."""
    out, run, tx = (Path(info[key]) for key in ('out', 'run', 'tx'))
    subject = measured_subject(info); subject_hash = sha(canonical(subject))
    source = 'constructed-313-parameter-binding-control'
    unblock = 'Receive this exact modeled fixture record for the bounded source-property test only.'
    evidence = b'Constructed source-property deciding evidence received. No original operation or production owner act is asserted.\n'
    values = {'claim_id': info['claim_id'], 'transaction_id': info['transaction_id'], 'subject_sha256': subject_hash,
        'disposition': 'validated-resolved', 'unblock_sha256': sha(unblock.encode()), 'evidence_sha256': sha(evidence)}
    grant = ('source: ' + source + '\nissued_at: 2026-12-08\n'
        'grant_quote: Constructed parameter-binding control only; no authentic owner act.\n'
        'scope: This exact constructed fixture subject only\naction: dispose-mutation-residue\n'
        'binds: ' + ','.join(values) + '\n' + ''.join(key + ': ' + value + '\n' for key, value in values.items())).encode()
    put(run / 'resolution/owner-grant.txt', grant); put(run / 'resolution/evidence.md', evidence)
    disposition = {'schema': 'implementaudit.observation-bound-mutation.disposition.v1',
        'transaction_id': info['transaction_id'], 'subject_sha256': subject_hash, 'disposition': 'validated-resolved',
        'unblock': unblock, 'authority_file': 'resolution/owner-grant.txt', 'authority_sha256': sha(grant),
        'evidence_file': 'resolution/evidence.md', 'evidence_sha256': sha(evidence)}
    put(tx / 'disposition.json', canonical(disposition) + b'\n')
    state = run / 'STATE.md'
    put(state, state.read_text() + '\n## Occurrence resolution and residuals\n\nOccurrence resolution: resolved\n\n'
        '| Residual | Consequential | Disposition | Owner / policy ref | Evidence |\n'
        '|---|---|---|---|---|\n| ' + info['transaction_id'] + ' | yes | validated-resolved | ' + source
        + ' | resolution/evidence.md |\n')
    write_json(out / 'SUBJECT-FOR-ROOT-ACT.json', subject)  # Subject only; no act is asserted.
    write_json(out / 'SUBJECT-DIGEST.json', {'subject_sha256': subject_hash})
    write_json(out / 'TX-CUSTODY-IDENTITIES.json', custody_identities(tx))


def prepare(out, temporary):
    out.mkdir()
    repo = temporary / 'fixture-repository'
    put(out / 'harness-source.py', Path(__file__).read_bytes())
    write_json(out / 'candidate-source-manifest.json', manifest(BASELINE))
    call(out, 'setup-01-clone', ['git', 'clone', '--quiet', '--shared', '--no-checkout', ROOT, repo], temporary, 0)
    minted = call(out, 'setup-02-ordinary-claim', ['bash', BASELINE / 'scripts/claim-run.sh',
        'constructed-313-closure-regression'], repo, 0).stdout.decode().strip()
    run = repo / minted; claim_raw = (run / '.claimed').read_bytes()
    put(out / 'genuine-new-claim.txt', claim_raw)
    terminal_profile(repo, run, out)
    if (repo / 'app.txt').exists():
        raise RuntimeError('Disposable target must initially be absent')
    put(repo / 'app.txt', b'Hello\n')  # Initial creation only, never a mutation producer.
    put(out / 'preimage.bin', b'hello\n'); put(out / 'candidate.bin', b'Hello\n')
    call(out, 'setup-03-claim-validation', ['bash', BASELINE / 'scripts/validate-run-root.sh',
        '--claim-only', run, '--repo-root', repo], repo, 0)
    projection = json.loads(call(out, 'setup-04-phase-validation', ['bash', BASELINE / 'scripts/validate-phase.sh',
        '--mutation-authority', run / 'phases/phase-1.md', '--phase', '1', '--step', '1',
        '--repo-root', repo, '--run-root', run], repo, 0).stdout)
    tid, tx = modeled_pending(repo, run, projection, out)
    incumbent = (ROOT / 'tests/observation-bound-mutation-integrity.test.sh').read_text()
    at = incumbent.index('label,status,operation,source,dest,pre,candidate,post,post_identities,phase,step,out_path,fixture_root=sys.argv[1:]')
    start = incumbent.rfind("<<'PY'\n", 0, at) + len("<<'PY'\n")
    end = incumbent.index('\nPY\n}', at)
    put(out / 'original-v2-oracle.py', incumbent[start:end] + '\n')
    simple = lambda raw: {'sha256': sha(raw), 'byte_length': len(raw)}
    oracle = call(out, 'setup-05-incumbent-r36-oracle', [sys.executable, '-B', out / 'original-v2-oracle.py',
        'constructed-313-closure', 'RECOVERY_REQUIRED', 'replace', 'app.txt', '-', json.dumps(simple(b'hello\n')),
        json.dumps(simple(b'Hello\n')), json.dumps(simple(b'Hello\n')), json.dumps({'app.txt': simple(b'Hello\n')}),
        '1', '1', out / 'constructed-live-result.json', repo], repo, 0)
    info = {'status': 'CONSTRUCTED SOURCE-PROPERTY ONLY', 'tmp': str(temporary), 'out': str(out),
        'repo': str(repo), 'run': str(run), 'tx': str(tx), 'skill': str(BASELINE), 'transaction_id': tid,
        'claim_id': tid.split('-p')[0], 'phase_projection': projection, 'candidate_manifest': manifest(BASELINE),
        'target_identity': identity(repo / 'app.txt'), 'mutation_producer_invoked': False,
        'native_initialization_invoked': False, 'authentic_historical_transaction': False,
        'authentic_owner_act': False, 'independent_incumbent_r36_oracle_exit': oracle.returncode}
    write_json(out / 'fixture-info.json', info)
    shutil.copytree(run, out / 'staged-input-bytes')
    install_constructed_binding(info)
    return info



def qualify(out, info):
    global ACTIVE, EMIT_BUNDLE
    args = SimpleNamespace(suite_name='ordinary', emit_evidence_bundle=True, case=[], consumer='both')
    repo, run, tx, skill = (Path(info[k]) for k in ('repo', 'run', 'tx', 'skill'))
    if not tx.is_relative_to(run):
        raise RuntimeError('Only the explicitly created disposable fixture is mutable')
    suite = out / args.suite_name; suite.mkdir(exist_ok=False)
    ACTIVE = (out, suite); EMIT_BUNDLE = args.emit_evidence_bundle
    put(suite / 'runner-source.py', Path(__file__).read_bytes())
    write_json(suite / 'SELECTED-SOURCE.json', {'skill': str(skill),
        'candidate_manifest': info['candidate_manifest'],
        'source_config': info.get('selected_source_config'),
        'fixture_subject_sha256': sha(canonical(measured_subject(info)))})
    source_before = manifest(BASELINE)
    claim_before = (run / '.claimed').read_bytes()
    target_before = identity(repo / 'app.txt')
    baseline = {p.relative_to(run).as_posix(): p.read_bytes() for p in run.rglob('*') if p.is_file()}
    baseline_state = (out / 'staged-input-bytes/STATE.md').read_bytes()
    parking = Path(info['tmp']) / ('parking-' + args.suite_name); parking.mkdir()
    records = []
    moved = []

    def park(path):
        if path.exists():
            destination = parking / ('item-' + str(len(moved)))
            path.rename(destination)
            moved.append((path, destination))

    def restore():
        while moved:
            original, parked = moved.pop()
            original.parent.mkdir(parents=True, exist_ok=True)
            if original.exists():
                raise RuntimeError('Parked fixture identity was unexpectedly replaced')
            parked.rename(original)
        for p in list(run.rglob('*')):
            if p.is_file() and p.relative_to(run).as_posix() not in baseline:
                p.unlink()  # Only newly authored data in this exact private fixture.
        for name, raw in baseline.items():
            if name != '.claimed':
                put(run / name, raw)
        if (run / '.claimed').read_bytes() != claim_before or identity(repo / 'app.txt') != target_before:
            raise RuntimeError('Genuine claim or initially created target changed')

    def load(name='result.json'):
        return json.loads((tx / name).read_bytes())

    def save(value, name='result.json'):
        put(tx / name, canonical(value) + b'\n')

    def no_disposition():
        park(tx / 'disposition.json')
        put(run / 'STATE.md', baseline_state)

    def append_event(result, path, effect, before=None, after=None):
        result['actual_effect_set'].append({'sequence': len(result['actual_effect_set']) + 1,
            'scope': 'repo', 'path': path, 'effect': effect, 'before': before,
            'after': after, 'outcome': 'applied'})

    def clean_record():
        no_disposition()
        record = load(); record.update(status='COMMITTED', reason_code='NONE', residue=[])
        append_event(record, (tx / 'journal.json').relative_to(repo).as_posix(), 'unlink',
                     identity(tx / 'journal.json'), {'kind': 'absent'})
        park(tx / 'journal.json')
        save(record)
        return record

    def live_return(record, code):
        raw = canonical(record) + b'\n'
        put(run / 'captures/live-result.json', raw)
        text = (run / 'closure.md').read_text()
        text += ('mutation-return: fixture-live | evidence-file: captures/live-result.json | '
                 'evidence-sha256: ' + sha(raw) + ' | exit: ' + str(code) + '\n')
        put(run / 'closure.md', text)

    def observe(name, mutate, want, diagnostic='', *, direct_state=None, terminal=True):
        if args.case and name not in args.case:
            return
        modes = ('direct', 'terminal') if terminal else ('direct',)
        modes = tuple(mode for mode in modes if args.consumer == 'both' or mode == args.consumer)
        if not modes:
            return
        restore(); mutate()
        case = suite / 'cases' / name; case.mkdir(parents=True)
        shutil.copytree(run, case / 'input-bytes')
        before = manifest(run)
        physical_before = {p.relative_to(run).as_posix(): identity(p) for p in sorted(run.rglob('*'))}
        write_json(case / 'OBSERVED-CUSTODY.json', {'actual_run': str(run),
            'actual_transaction': str(tx), 'claim_identity': identity(run / '.claimed'),
            'target_identity': identity(repo / 'app.txt'), 'run_population': physical_before,
            'transaction_subtree': custody_identities(tx) if tx.exists() else None,
            'scope': 'actual physical observations of this constructed fixture, not an original failed operation'})
        for mode in modes:
            state = direct_state() if direct_state else run / 'STATE.md'
            argv = (['bash', skill / 'scripts/check-closure-surface.sh', run / 'closure.md',
                     '--steer-dir', run, '--state-file', state] if mode == 'direct' else
                    ['bash', skill / 'scripts/validate-run-root.sh', '--turn-disposition',
                     'TERMINAL_CLOSURE', run, '--closure-record', run / 'closure.md'])
            result = call(suite, name + '-' + mode, argv, repo)
            combined = (result.stdout + result.stderr).decode('utf-8', 'replace')
            physical_after = {p.relative_to(run).as_posix(): identity(p) for p in sorted(run.rglob('*'))}
            stable = (before == manifest(run) and physical_before == physical_after
                      and identity(repo / 'app.txt') == target_before)
            record = {'case': name, 'consumer': mode, 'exit': result.returncode,
                      'expected_pass': want, 'required_diagnostic': diagnostic,
                      'expected_result': (result.returncode == 0) == want and (not diagnostic or diagnostic in combined),
                      'input_bytes_unchanged': stable, 'target_unchanged': identity(repo / 'app.txt') == target_before,
                      'scope': 'constructed record validation; no historical or native effect acceptance'}
            records.append(record)
            write_json(case / (mode + '-result.json'), record)
            write_json(suite / 'PARTIAL-RESULTS.json', records)
            if not stable:
                raise RuntimeError('Receiver changed fixture bytes: ' + name)

    def no_tx():
        park(tx)
        put(run / 'STATE.md', baseline_state)

    observe('clean-no-transaction', no_tx, True)
    observe('ordinary-saved-clean-no-completion-proof', clean_record, True)
    observe('active-committed-journal-pending', no_disposition, False, 'unresolved mutation residue')

    def saved_clean_live_failure():
        saved = clean_record(); live = copy.deepcopy(saved)
        result_rel = (tx / 'result.json').relative_to(repo).as_posix()
        temporary_rel = (tx / 'result.tmp').relative_to(repo).as_posix()
        for verb in ('create', 'write', 'fsync'):
            append_event(live, temporary_rel, verb)
        append_event(live, temporary_rel, 'replace', after={'kind': 'absent'})
        append_event(live, result_rel, 'replace')
        live.update(status='ROLLBACK_FAILED_WITH_RESIDUE', reason_code='RESULT_PERSISTENCE_FAILURE')
        live['residue'] = [{'scope': 'repo', 'path': p.relative_to(repo).as_posix(),
                            'identity': producer_identity(p), 'custody': 'run-owner-required'} for p in (tx, tx / 'result.json')]
        live_return(live, 75)

    observe('saved-committed-matching-live-failure', saved_clean_live_failure, False, 'unresolved mutation residue')
    observe('constructed-parameter-binding-disposition', lambda: None, True)

    def modeled_proof_provenance(proof):
        # This is a counterfactual mechanical binding, not the actual root act.
        evidence = run / 'resolution/evidence.md'; put(evidence, proof)
        source = 'constructed-313-shared-evidence-control'
        grant_path = run / 'resolution/owner-grant.txt'
        lines = grant_path.read_text().splitlines()
        replacements = {'source': source, 'grant_quote': 'Constructed parameter-binding control only; no actual owner act.',
                        'evidence_sha256': sha(evidence.read_bytes())}
        grant = '\n'.join(key + ': ' + replacements[key] if (key := line.partition(':')[0]) in replacements else line
                          for line in lines) + '\n'
        put(grant_path, grant)
        d = load('disposition.json')
        d.update(authority_sha256=sha(grant_path.read_bytes()), evidence_sha256=sha(evidence.read_bytes()))
        save(d, 'disposition.json')
        state = (run / 'STATE.md').read_text()
        old_source = next(line.split(':', 1)[1].strip() for line in baseline['resolution/owner-grant.txt'].decode().splitlines()
                          if line.startswith('source:'))
        put(run / 'STATE.md', state.replace('| ' + old_source + ' |', '| ' + source + ' |'))

    observe('counterfactual-bound-proof-live-pending',
            lambda: modeled_proof_provenance('Current status: IN PROGRESS\n'), False, 'pending')

    def resolved_quotation():
        modeled_proof_provenance('Prior received quotation:\n> Status: IN PROGRESS\nCurrent status: COMPLETE\n')
        raw = (run / 'resolution/evidence.md').read_bytes()
        resolution = b'Constructed interpretation of this exact quotation as retained history.\n'
        put(run / 'resolution/history-resolution.txt', resolution)
        text = (run / 'closure.md').read_text()
        text += ('resolved-history: fixture-residue-history | evidence-file: resolution/evidence.md | evidence-sha256: '
                 + sha(raw) + ' | first-line: 2 | last-line: 2 | resolution-file: resolution/history-resolution.txt'
                 + ' | resolution-sha256: ' + sha(resolution) + ' | residual: none\n')
        put(run / 'closure.md', text)

    observe('counterfactual-bound-proof-resolved-quotation', resolved_quotation, True)

    def wrong_disposition(field, value):
        d = load('disposition.json'); d[field] = value; save(d, 'disposition.json')

    observe('wrong-subject', lambda: wrong_disposition('subject_sha256', '0' * 64), False, 'complete current subject')
    observe('wrong-transaction', lambda: wrong_disposition('transaction_id', 'unrelated-transaction'), False, 'complete current subject')

    def wrong_source():
        d = load(); d['source_path'] = 'undeclared.txt'; save(d)

    observe('wrong-target-source', wrong_source, False, 'exact phase grant')

    def wrong_phase():
        d = load(); d['phase'] = 2; save(d)

    observe('wrong-phase', wrong_phase, False, 'phase-2.md')

    def grant_example(duplicate):
        p = run / 'resolution/owner-grant.txt'
        pre, sep, rest = p.read_text().partition('binds: ')
        assert sep and rest
        live = sep + rest
        put(p, pre + (live if duplicate else '') + '~~~\n' + live + '~~~\n')
        d = load('disposition.json')
        d['authority_sha256'] = sha(p.read_bytes())
        save(d, 'disposition.json')

    observe('fenced-assignment', lambda: grant_example(False), False, 'AUTHORITY DRIFT')
    observe('live-plus-example', lambda: grant_example(True), True)

    def wrong_owner_source():
        p = run / 'resolution/owner-grant.txt'; text = p.read_text()
        text = '\n'.join('source: different-not-entitled-source' if line.startswith('source:') else line for line in text.splitlines()) + '\n'
        put(p, text); d = load('disposition.json'); d['authority_sha256'] = sha(p.read_bytes()); save(d, 'disposition.json')

    observe('wrong-owner-source', wrong_owner_source, False, 'selected STATE')

    def changed_auxiliary():
        put(tx / 'backup.bin', b'additional constructed custody item\n')

    observe('changed-auxiliary-stale-disposition', changed_auxiliary, False, 'complete current subject')

    def wrong_selected():
        state = (run / 'STATE.md').read_text().replace('| yes | validated-resolved |', '| yes | unresolved |')
        put(run / 'selected-wrong-state.md', state)

    observe('wrong-selected-state-shadow-good', wrong_selected, False, 'selected STATE',
            direct_state=lambda: run / 'selected-wrong-state.md', terminal=False)

    def good_selected_bad_shadow():
        put(run / 'selected-good-state.md', baseline['STATE.md'])
        put(run / 'STATE.md', baseline['STATE.md'].replace(b'| yes | validated-resolved |', b'| yes | unresolved |'))

    observe('good-selected-state-shadow-wrong', good_selected_bad_shadow, True,
            direct_state=lambda: run / 'selected-good-state.md', terminal=False)

    def no_change(existing, adverse=None):
        record = load()
        if not existing:
            no_tx()
        else:
            no_disposition()
        record.update(transaction_id=None, status='NO_CHANGE', reason_code='NONE',
                      planned_effect_set=[], planned_effect_set_sha256=sha(b'[]'), actual_effect_set=[], residue=[])
        record['pre_identities'] = [{'path': 'app.txt', 'identity': identity(repo / 'app.txt')}]
        if adverse in ('pre_identities','candidate_identities'):
            record[adverse]=[]
        elif adverse=='post':
            record['post_identities'][0]['identity']['sha256']='0'*64
        elif adverse=='reason':
            record['reason_code']='PREIMAGE_DRIFT'
        elif adverse=='transaction':
            record['transaction_id']=info['transaction_id']
        live_return(record, 0)

    observe('genuine-shape-no-change-no-transaction', lambda: no_change(False), True)
    observe('same-step-no-change-does-not-erase-pending', lambda: no_change(True), False, 'existing transaction')

    for mode in ('pre_identities','candidate_identities','post','reason','transaction'):
        observe('inconsistent-no-change-'+mode, lambda mode=mode: no_change(False,mode),
                False, 'inconsistent NO_CHANGE')

    def replay_return(prior_clean):
        record = clean_record() if prior_clean else load()
        if not prior_clean:
            no_disposition()
        record = copy.deepcopy(record)
        record.update(status='CONFLICT_REBASE', reason_code='PHASE_AUTHORITY_IN_PROGRESS_OR_REPLAY',
                      planned_effect_set=[], planned_effect_set_sha256=sha(b'[]'), actual_effect_set=[], residue=[])
        record['pre_identities'] = [{'path': 'app.txt', 'identity': identity(repo / 'app.txt')}]
        live_return(record, 65)

    observe('same-step-replay-keeps-prior-clean-scope', lambda: replay_return(True), True)
    observe('same-step-replay-does-not-erase-pending', lambda: replay_return(False), False, 'unresolved mutation residue')

    def missing_plan_row():
        saved = clean_record(); authority = load('authority.json')
        rows = [row for row in saved['planned_effect_set'] if 'stage' not in row['roles']]
        for record in (saved, authority):
            record['planned_effect_set'] = rows; record['planned_effect_set_sha256'] = sha(canonical(rows))
        save(authority, 'authority.json'); save(saved)

    observe('self-consistent-plan-omits-stage', missing_plan_row, False, 'plan')

    def later_object_stat_key():
        saved = clean_record(); authority = load('authority.json')
        source_lock = sha(b'app.txt') + '.lock'
        old = next(Path(row['path']).name for row in saved['planned_effect_set']
                   if 'path-lock' in row['roles'] and Path(row['path']).name != source_lock)
        new = '1' * 64 + '.lock'
        rows = copy.deepcopy(saved['planned_effect_set'])
        for row in rows:
            row['path'] = row['path'].replace(old, new)
        rows.sort(key=lambda row: (row['scope'], row['path']))
        for record in (saved, authority):
            record['planned_effect_set'] = rows; record['planned_effect_set_sha256'] = sha(canonical(rows))
        saved.update(status='CONFLICT_REBASE', reason_code='PREIMAGE_DRIFT', actual_effect_set=saved['actual_effect_set'][:8])
        save(authority, 'authority.json'); save(saved)

    observe('later-object-stat-key-differs-from-earlier-preimage', later_object_stat_key, True)

    def lock_cleanup(restored):
        saved = clean_record()
        lock = next(row['path'] for row in saved['planned_effect_set'] if 'path-lock' in row['roles'])
        released = (tx / 'released-locks' / Path(lock).name).relative_to(repo).as_posix()
        absent = {'kind': 'absent'}; directory = {'kind': 'directory', 'device': 0, 'inode': 17, 'link_count': 1}
        append_event(saved, lock, 'mkdir', absent, directory)
        append_event(saved, lock, 'replace', directory, absent)
        append_event(saved, released, 'replace', absent, directory)
        if restored:
            append_event(saved, released, 'replace', directory, absent)
            append_event(saved, lock, 'replace', absent, directory)
        save(saved)

    observe('matched-lock-release', lambda: lock_cleanup(False), True)
    observe('restored-public-lock-retains-duty', lambda: lock_cleanup(True), False, 'unresolved mutation residue')

    def rollback_backup(unobserved):
        saved = clean_record(); authority = load('authority.json')
        # Model an attempted different candidate and restoration of the current
        # initial target bytes. Neither the target nor a backup is replaced.
        pre = producer_identity(repo / 'app.txt')
        candidate = {'kind': 'regular', 'device': 0, 'inode': 0, 'link_count': 0,
                     'sha256': sha(b'HELLO\n'), 'byte_length': len(b'HELLO\n')}
        saved.update(status='MUTATION_FAILED_ROLLED_BACK', reason_code='IO_FAILURE')
        saved['pre_identities'] = [{'path': 'app.txt', 'identity': pre}]
        saved['candidate_identities'] = [{'path': 'app.txt', 'identity': candidate}]
        authority['observations']['preimage'] = {k: pre[k] for k in ('sha256', 'byte_length')}
        authority['observations']['candidate'] = {k: candidate[k] for k in ('sha256', 'byte_length')}
        # Keep the creation prefix, then model the actual current producer's
        # source displacement and link/unlink backup restoration event shapes.
        # No actual producer operation is invoked. Null after is deliberately
        # counterfactual incomplete observation, not an emitted successful unlink.
        saved['actual_effect_set'] = saved['actual_effect_set'][:8]
        backup = (tx / 'backup.bin').relative_to(repo).as_posix()
        append_event(saved, 'app.txt', 'replace', pre, {'kind': 'absent'})
        append_event(saved, backup, 'replace', {'kind': 'absent'}, pre)
        append_event(saved, '.', 'fsync')
        append_event(saved, tx.relative_to(repo).as_posix(), 'fsync')
        linked = dict(pre, link_count=2)
        append_event(saved, 'app.txt', 'link', {'kind': 'absent'}, linked)
        append_event(saved, '.', 'fsync')
        append_event(saved, backup, 'unlink', linked, None if unobserved else {'kind': 'absent'})
        append_event(saved, tx.relative_to(repo).as_posix(), 'fsync')
        save(authority, 'authority.json'); save(saved)

    observe('rollback-restored-backup-is-absent', lambda: rollback_backup(False), True)
    observe('rollback-backup-null-after-retains-duty', lambda: rollback_backup(True), False,
            'unresolved mutation residue')

    restore()
    load_info(out)
    if manifest(skill) != info['candidate_manifest']:
        raise RuntimeError('Selected frozen source changed during observations')
    unchanged = source_before == manifest(BASELINE)
    if not unchanged:
        raise RuntimeError('Current product source changed')
    summary = {'status': 'SOURCE-PROPERTY QUALIFICATION ONLY', 'results': records,
               'mismatches': [r for r in records if not r['expected_result']],
               'source_unchanged': unchanged, 'target_unchanged': identity(repo / 'app.txt') == target_before,
               'native_initialization_or_effect_invoked': False, 'authentic_owner_act': False, 'mutation_producer_invoked': False,
               'canonical_actual_selection': 'NOT EXECUTED; native initialization excluded and local owner profile unsupported',
               'historical_authenticity': False}
    write_json(suite / 'RESULTS.json', summary)
    print(json.dumps({'observations': len(records), 'mismatches': len(summary['mismatches']),
                      'source_unchanged': unchanged, 'actual_canonical_selection': False}))
    return not summary['mismatches']


def preserve(out: Path, suite: Path, *, emit=False):
    entries = {}
    selected = ('genuine-new-claim.txt', 'candidate-source-manifest.json', 'fixture-info.json',
                'SUBJECT-FOR-ROOT-ACT.json', 'SUBJECT-DIGEST.json', 'TX-CUSTODY-IDENTITIES.json', 'installed-act-receipt.json',
                'ACT-RECEIVED.json', 'harness-source.py', 'preimage.bin', 'candidate.bin',
                'constructed-live-result.json', 'original-v2-oracle.py')
    candidates = [(out / name, 'setup/' + name) for name in selected if (out / name).is_file()]
    for directory, prefix in ((out / 'calls', 'setup/calls'), (suite / 'cases', 'cases'),
                              (suite / 'calls', 'calls')):
        if directory.exists():
            candidates += [(path, prefix + '/' + path.relative_to(directory).as_posix())
                           for path in sorted(directory.rglob('*')) if path.is_file()]
    for name in ('RESULTS.json', 'PARTIAL-RESULTS.json', 'FAILURE.json', 'runner-source.py', 'SELECTED-SOURCE.json'):
        if (suite / name).is_file():
            candidates.append((suite / name, name))
    for path, name in candidates:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or '.git' in Path(name).parts:
            raise RuntimeError('Unsafe or excluded evidence member: ' + str(path))
        if name in entries:
            raise RuntimeError('Duplicate evidence member: ' + name)
        entries[name] = path.read_bytes()
    manifest = {'schema': 'implementaudit.commission03.inert-evidence-manifest.v1',
                'lane': '313-ordinary',
                'scope': 'constructed record inputs/results; constructed parameter-binding grant only; no authentic owner act; no historical/native effect acceptance',
                'members': {name: {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
                            for name, raw in sorted(entries.items())}}
    entries['MANIFEST.json'] = (json.dumps(manifest, indent=2) + '\n').encode('utf-8')
    archive = suite / 'INERT-EVIDENCE.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for name, raw in sorted(entries.items()):
            member = zipfile.ZipInfo(name, date_time=(2026, 12, 8, 0, 0, 0))
            member.external_attr = 0o100644 << 16
            member.compress_type = zipfile.ZIP_DEFLATED
            bundle.writestr(member, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    raw = archive.read_bytes()
    receipt = {'schema': 'implementaudit.commission03.inert-evidence-bundle.v1',
               'lane': '313-ordinary', 'format': 'zip+base64', 'bytes': len(raw),
               'sha256': hashlib.sha256(raw).hexdigest(), 'entries': len(entries),
               'uncompressed_bytes': sum(map(len, entries.values())),
               'historical_authenticity': False, 'native_effect': False}
    (suite / 'INERT-EVIDENCE-RECEIPT.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'inert_evidence_receipt': receipt}), flush=True)
    if emit:
        print('COMMISSION03_INERT_EVIDENCE_BEGIN ' + json.dumps(receipt, separators=(',', ':')), flush=True)
        text = base64.b64encode(raw).decode('ascii')
        for start in range(0, len(text), 120):
            print(text[start:start + 120], flush=True)
        print('COMMISSION03_INERT_EVIDENCE_END', flush=True)
    return receipt


def main():
    global ROOT, BASELINE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=ROOT)
    parser.add_argument('--evidence-dir', type=Path)
    args = parser.parse_args()
    ROOT = args.source_root.resolve(); BASELINE = ROOT / 'skills/implementaudit'
    with tempfile.TemporaryDirectory(prefix='closure-mutation-inert-') as temp:
        temporary = Path(temp).resolve(); out = temporary / 'evidence'
        try:
            info = prepare(out, temporary)
            if not qualify(out, info):
                raise RuntimeError('Constructed mutation closure control mismatches; see exact retained results')
        except Exception as error:
            out.mkdir(exist_ok=True)
            suite = ACTIVE[1] if ACTIVE else out / 'ordinary'
            suite.mkdir(exist_ok=True)
            write_json(suite / 'FAILURE.json', {'error_type': type(error).__name__, 'message': str(error),
                'status': 'INCOMPLETE; no qualification award'})
            raise
        finally:
            suite = ACTIVE[1] if ACTIVE else out / 'ordinary'
            suite.mkdir(parents=True, exist_ok=True)
            preserve(out, suite, emit=True)  # Full named receipt + base64 ZIP before cleanup.
            if args.evidence_dir:
                target = args.evidence_dir.resolve() / '313-ordinary'
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(out, target)


if __name__ == '__main__':
    main()
