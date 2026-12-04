"""Controls for the additive Claude Code compaction occurrence-source owner.

Every transcript here is a CONSTRUCTED fixture written by this test. Nothing
here is live Claude Code evidence or proof of a native occurrence.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'source-peers/native-runtime/skills/implementaudit/scripts'
OWNER = SCRIPTS / 'compaction-source-owner-claude-code.py'
BINDING = SCRIPTS / 'host-session-binding.py'
VERSION = '2.1.333'
SESSION = 'c0n57ruc-7ed0-4000-8000-000000000001'
OWNER_ID = 'constructed-owner'


def run(args, stdin=b''):
    process = subprocess.run([sys.executable, '-B', *map(str, args)], input=stdin, capture_output=True, timeout=120)
    return process


class Fixture:
    """CONSTRUCTED two-boundary Claude Code transcript plus an R003A H0 store."""

    def __init__(self, session=SESSION):
        self.base = Path(tempfile.mkdtemp(prefix='claude-compaction-CONSTRUCTED-')).resolve()
        self.session = session
        self.store = self.base / 'store'
        self.worktree = self.base / 'worktree'
        self.run_root = self.worktree / 'run'
        self.run_root.mkdir(parents=True)
        self.config = self.base / 'CONSTRUCTED-claude-config'
        self.project = self.config / 'projects' / 'C--CONSTRUCTED-project'
        self.project.mkdir(parents=True)
        self.transcript = self.project / (session + '.jsonl')
        self.counter = 0
        self.last = None

    def cleanup(self):
        shutil.rmtree(self.base, ignore_errors=True)

    # ---- H0
    def h0(self, host='claude', session=None, init=True):
        if init:
            p = run([BINDING, '--store', self.store, 'init', '--owner-id', OWNER_ID])
            assert p.returncode == 0, p.stdout + p.stderr
        p = run([BINDING, '--store', self.store, 'bind', *self.binding_args(host, session or self.session, 'G0001', 'constructed-continuity-1')])
        return p

    def binding_args(self, host, session, continuity, receipt):
        return ['--owner-id', OWNER_ID, '--host-id', host, '--host-session-id', session, '--controller-id', 'constructed-controller',
                '--claim-id', 'constructed-claim', '--explicit-run-root', self.run_root, '--repository-identity', self.worktree,
                '--git-common-directory-identity', self.worktree, '--worktree-identity', self.worktree,
                '--activation-event-id', 'constructed-activation', '--activation-receipt', 'constructed-activation-receipt',
                '--continuity-generation', continuity, '--continuity-receipt', receipt]

    def rebind(self):
        return run([BINDING, '--store', self.store, 'rebind', *self.binding_args('claude', self.session, 'G0002', 'constructed-continuity-2'),
                    '--expected-generation', 'G0001', '--reason', 'constructed-currentness-change'])

    # ---- transcript rows (CONSTRUCTED)
    def uuid(self):
        self.counter += 1
        return f'00000000-0000-4000-8000-{self.counter:012d}'

    def row(self, **fields):
        value = {'sessionId': self.session, 'version': VERSION, 'timestamp': f'2026-12-01T00:00:{self.counter % 60:02d}.000Z', 'isSidechain': False, **fields}
        return value

    def append(self, *rows, path=None, raw=None):
        with open(path or self.transcript, 'ab') as stream:
            for row in rows:
                stream.write((json.dumps(row) + '\n').encode())
            if raw is not None:
                stream.write(raw)

    def turn(self, text='constructed turn'):
        user = self.uuid()
        assistant = self.uuid()
        self.append(self.row(type='user', uuid=user, parentUuid=self.last, message={'role': 'user', 'content': text}),
                    self.row(type='assistant', uuid=assistant, parentUuid=user, message={'role': 'assistant', 'content': [{'type': 'text', 'text': 'ok'}]}))
        self.last = assistant

    def boundary(self, trigger='auto', with_reentry=True, session=None, version=VERSION, pre_tokens=900000):
        uuid = self.uuid()
        row = self.row(type='system', subtype='compact_boundary', uuid=uuid, parentUuid=None, logicalParentUuid=self.last, content='Conversation compacted',
                       level='info', isMeta=False, compactMetadata={'trigger': trigger, 'preTokens': pre_tokens, 'postTokens': 20000})
        row['version'] = version
        if session:
            row['sessionId'] = session
        self.append(row, {'type': 'data-flow-records', 'v': 1, 'sessionId': self.session, 'records': [], 'snapshot': False})
        if with_reentry:
            summary = self.uuid()
            self.append(self.row(type='user', uuid=summary, parentUuid=uuid, isCompactSummary=True, isVisibleInTranscriptOnly=True,
                                 message={'role': 'user', 'content': 'CONSTRUCTED summary'}))
            self.last = summary
            self.turn('constructed post-compaction re-entry')
        return uuid

    # ---- owner CLI
    def owner(self, action, request=None, session=None, extra=()):
        stdin = b'' if request is None else json.dumps(request).encode()
        p = run([OWNER, '--store', self.store, '--owner-id', OWNER_ID, '--session', session or self.session, *extra, action], stdin)
        return p.returncode, json.loads(p.stdout)

    def bind_h0(self):
        return self.owner('bind-h0', extra=('--transcript', self.transcript))

    def hook(self, event, session=None, transcript=None, **fields):
        payload = {'session_id': session or self.session, 'transcript_path': str(transcript or self.transcript), 'cwd': str(self.worktree), 'hook_event_name': event, **fields}
        p = run([OWNER, '--store', self.store, '--owner-id', OWNER_ID, 'hook'], json.dumps(payload).encode())
        assert p.returncode == 0 and p.stdout == b'', (p.returncode, p.stdout, p.stderr)
        return json.loads(p.stderr)

    def compaction(self, trigger='auto', **kw):
        pre = self.hook('PreCompact', trigger=trigger, custom_instructions='')
        uuid = self.boundary(trigger, **kw)
        start = self.hook('SessionStart', source='compact')
        return pre, uuid, start

    def two_boundaries(self, bind=True):
        if bind:
            assert self.h0().returncode == 0
        self.turn()
        code, value = self.bind_h0()
        assert code == 0, value
        self.first = self.compaction()
        self.turn('between compactions')
        self.second = self.compaction()
        code, status = self.owner('status')
        assert code == 0 and len(status['pending']) == 2, status
        self.items = [{'id': row['id'], 'version': 1, 'kind': 'COMPLETED_RESUMED_BOUNDARY'} for row in status['occurrences']]
        return status

    def child(self, agent, marker, result_line, agent_rows=None):
        tool = self.uuid()
        self.append(self.row(type='assistant', uuid=tool, parentUuid=self.last, message={'role': 'assistant', 'content': [
            {'type': 'tool_use', 'id': 'toolu_CONSTRUCTED', 'name': 'Agent', 'input': {'description': 'audit', 'prompt': 'Audit the first compaction.\n' + marker}}]}))
        self.last = tool
        path = self.transcript.parent / self.session / 'subagents' / f'agent-{agent}.jsonl'
        path.parent.mkdir(parents=True, exist_ok=True)
        first = self.uuid()
        final = self.uuid()
        base = {'sessionId': self.session, 'version': VERSION, 'timestamp': '2026-12-01T00:01:00.000Z', 'isSidechain': True, 'agentId': agent_rows or agent}
        self.append({**base, 'type': 'user', 'uuid': first, 'parentUuid': None, 'message': {'role': 'user', 'content': 'Audit the first compaction.\n' + marker}},
                    {**base, 'type': 'assistant', 'uuid': final, 'parentUuid': first, 'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': 'Audit done.\n' + result_line}]}},
                    path=path)
        return path, final

    def through_return(self, covered_line=None, bind=True):
        self.two_boundaries(bind)
        first = self.items[0]
        code, reserved = self.owner('reserve', {'child_id': 'audit-first', 'bounded_purpose': 'audit first compaction only', 'scope': [first]})
        assert code == 0, reserved
        line = 'IMPLEMENTAUDIT_COMPACTION_RESULT obligation={} status=SUCCEEDED covered={}'.format(reserved['obligation_digest'], covered_line or f"{first['id']}@1")
        self.child_path, final = self.child('aconstructed01', reserved['delivery_marker'], line)
        code, observed = self.owner('observe-child', {'child_id': 'audit-first', 'agent_id': 'aconstructed01'})
        assert code == 0, observed
        self.observation_id = observed['observation_id']
        self.final = final
        return self.owner('return', {'child_id': 'audit-first', 'observation_id': observed['observation_id'], 'result_row_uuid': final})


class ClaudeCompactionSourceCases(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()

    def tearDown(self):
        self.f.cleanup()

    def assertRefused(self, result, reason):
        code, value = result
        self.assertEqual(code, 2, value)
        self.assertIn(reason, value['reason'])

    def joined(self, bind=True):
        f = self.f
        code, returned = f.through_return(bind=bind)
        self.assertEqual(code, 0, returned)
        code, subject = f.owner('release-subject', {'child_id': 'audit-first', 'return_digest': returned['return_digest']})
        self.assertEqual(code, 0, subject)
        request = {'child_id': 'audit-first', 'return_digest': returned['return_digest'], 'acceptance': subject['subject_digest'], 'covered': [f.items[0]]}
        return returned, subject, request

    # ------------------------------------------------------------ positive
    def test_constructed_two_boundaries_first_only_join(self):
        f = self.f
        returned, subject, request = self.joined()
        code, joined = f.owner('join', request)
        self.assertEqual(code, 0, joined)
        self.assertEqual(joined['status'], 'JOINED_EVIDENCE_ONLY')
        self.assertEqual(joined['covered'], [f.items[0]])
        self.assertFalse(joined['host_producer_authenticated'])
        code, status = f.owner('status')
        self.assertEqual(status['pending'], [f.items[1]])
        self.assertEqual(status['covered'], [{'id': f.items[0]['id'], 'version': 1}])
        self.assertEqual(status['decision'], 'AUDIT_STATE_REQUIRED')
        self.assertEqual(f.owner('join', request), (0, joined))  # exact retry
        code, exported = f.owner('export')
        self.assertEqual(code, 0, exported)
        self.assertEqual(exported['pending']['pending_scope'], [f.items[1]])
        p = run([OWNER, '--check-transcripts', 'verify-export'], json.dumps(exported).encode())
        self.assertEqual(p.returncode, 0, p.stdout)
        cold = json.loads(p.stdout)
        self.assertEqual((cold['status'], cold['covered']), ('EXPORT_VERIFIED_COLD', [f.items[0]]))
        tampered = json.loads(json.dumps(exported))
        tampered['pending']['covered_scope'] = f.items
        p = run([OWNER, 'verify-export'], json.dumps(tampered).encode())
        self.assertEqual(p.returncode, 2)
        self.assertIn('EXPORT_DIGEST_MISMATCH', json.loads(p.stdout)['reason'])

    def test_occurrence_records_physical_locator_and_reentry(self):
        f = self.f
        f.two_boundaries()
        code, exported = f.owner('export')
        raw = f.transcript.read_bytes()
        for row in exported['pending']['observations']:
            boundary = row['proof']['boundary']
            line = raw[boundary['offset']:boundary['offset'] + boundary['bytes']]
            self.assertEqual(hashlib.sha256(line).hexdigest(), boundary['sha256'])
            self.assertEqual(json.loads(line)['uuid'], boundary['uuid'])
            self.assertEqual(raw[:boundary['offset']].count(b'\n') + 1, boundary['physical_line'])
            self.assertEqual((boundary['trigger'], boundary['preTokens']), ('auto', 900000))
            self.assertLess(boundary['offset'], row['proof']['reentry']['summary']['offset'])
            self.assertLess(row['proof']['reentry']['summary']['offset'], row['proof']['reentry']['resume']['offset'])
            self.assertIsNotNone(row['proof']['session_start_compact'])

    # ------------------------------------------------------------ refusals
    def test_cross_host_keys_never_collide(self):
        f = self.f
        self.assertEqual(f.h0().returncode, 0)
        codex = f.store / 'compaction-audits-v1' / hashlib.sha256(f.session.encode()).hexdigest() / 'pending.json'
        codex.parent.mkdir(parents=True)
        codex.write_bytes(b'{"constructed": "codex pending key with the same session id"}\n')
        before = codex.read_bytes()
        returned, subject, request = self.joined(bind=False)
        self.assertEqual(f.owner('join', request)[0], 0)
        self.assertEqual(codex.read_bytes(), before)
        claude = list((f.store / 'compaction-audits-v1' / 'hosts' / 'claude').glob('*/pending.json'))
        self.assertEqual(len(claude), 1)
        self.assertNotEqual(claude[0].parent, codex.parent)
        # A Codex H0 for the same session id in the same store is refused, not aliased.
        p = f.h0(host='codex', init=False)
        self.assertEqual(p.returncode, 2, p.stdout)

    def test_codex_h0_does_not_admit_claude(self):
        f = self.f
        self.assertEqual(f.h0(host='codex').returncode, 0)
        f.turn()
        self.assertRefused(f.bind_h0(), 'HOST_CUSTODY_UNAVAILABLE')

    def test_duplicate_event(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        self.assertEqual(f.hook('PreCompact', trigger='auto')['status'], 'PRECOMPACT_SIGNAL_RECORDED')
        self.assertIn('DUPLICATE_EVENT', f.hook('PreCompact', trigger='auto')['reason'])
        f.boundary()
        self.assertEqual(len(f.hook('SessionStart', source='compact')['registered']), 1)
        self.assertEqual(f.owner('scan')[1]['registered'], [])
        self.assertEqual(len(f.owner('status')[1]['pending']), 1)

    def test_unmatched_precompact_without_boundary_row(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        f.hook('PreCompact', trigger='auto')
        f.turn('no compaction row was ever written')
        outcome = f.hook('SessionStart', source='compact')
        self.assertEqual((outcome['status'], outcome['reason']), ('SCAN_REFUSED', 'UNMATCHED_PRECOMPACT_NO_BOUNDARY_ROW'))
        code, status = f.owner('status')
        self.assertEqual((status['pending'], len(status['unmatched_precompact_signals'])), ([], 1))
        self.assertEqual(f.owner('scan')[0], 2)

    def test_boundary_without_signal_not_inferred(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        f.boundary()
        code, value = f.owner('scan')
        self.assertEqual(value['refused'][0]['reason'], 'BOUNDARY_WITHOUT_PRECOMPACT_SIGNAL')
        self.assertEqual(f.owner('status')[1]['pending'], [])

    def test_manual_trigger_non_qualifying(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        pre, uuid, start = f.compaction('manual')
        self.assertIn('NON_QUALIFYING_MANUAL_TRIGGER', pre['reason'])
        self.assertEqual(start['refused'], [{'uuid': uuid, 'reason': 'NON_QUALIFYING_MANUAL_TRIGGER'}])
        code, status = f.owner('status')
        self.assertEqual(status['pending'], [])
        self.assertEqual(status['non_qualifying'][0]['uuid'], uuid)

    def test_foreign_session(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        other = 'f0re1gn0-0000-4000-8000-000000000002'
        self.assertIn('HOST_CUSTODY_UNAVAILABLE', f.hook('PreCompact', session=other, transcript=f.project / (other + '.jsonl'), trigger='auto')['reason'])
        self.assertIn('FOREIGN_TRANSCRIPT_LOCATION', f.hook('PreCompact', session=other, transcript=f.transcript, trigger='auto')['reason'])
        f.hook('PreCompact', trigger='auto')
        f.boundary(session=other)
        self.assertRefused(f.owner('scan'), 'FOREIGN_SESSION_ROW')
        self.assertEqual(f.owner('status')[1]['pending'], [])

    def test_boundary_before_h0_refused(self):
        f = self.f
        f.h0()
        f.turn()
        self.assertIn('NO_H0_ANCHOR', f.hook('PreCompact', trigger='auto')['reason'])
        uuid = f.boundary()
        f.bind_h0()
        f.hook('PreCompact', trigger='auto')
        f.turn('after H0, no new boundary')
        outcome = f.hook('SessionStart', source='compact')
        self.assertIn({'uuid': uuid, 'reason': 'BOUNDARY_BEFORE_H0_NO_RETROACTIVE_H0'}, outcome['refused'])
        code, status = f.owner('status')
        self.assertEqual((status['pending'], status['pre_h0_boundaries']), ([], [uuid]))

    def test_unbound_session_has_no_h0(self):
        f = self.f
        p = run([BINDING, '--store', f.store, 'init', '--owner-id', OWNER_ID])
        self.assertEqual(p.returncode, 0)
        f.turn()
        self.assertRefused(f.bind_h0(), 'HOST_CUSTODY_UNAVAILABLE')

    def test_stale_currentness_between_h0_and_join(self):
        f = self.f
        returned, subject, request = self.joined()
        p = f.rebind()
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertRefused(f.owner('join', request), 'H0_CURRENTNESS_CHANGED')
        self.assertRefused(f.owner('status'), 'H0_CURRENTNESS_CHANGED')

    def test_foreign_child(self):
        f = self.f
        returned, subject, request = self.joined()
        self.assertRefused(f.owner('join', {**request, 'child_id': 'not-reserved'}), 'FOREIGN_CHILD')
        self.assertRefused(f.owner('observe-child', {'child_id': 'not-reserved', 'agent_id': 'aconstructed01'}), 'FOREIGN_CHILD')

    def test_foreign_child_transcript(self):
        f = self.f
        f.two_boundaries()
        code, reserved = f.owner('reserve', {'child_id': 'audit-first', 'bounded_purpose': 'first', 'scope': [f.items[0]]})
        f.child('aconstructed02', reserved['delivery_marker'], 'x', agent_rows='asomeoneelse')
        self.assertRefused(f.owner('observe-child', {'child_id': 'audit-first', 'agent_id': 'aconstructed02'}), 'FOREIGN_CHILD_TRANSCRIPT')

    def test_wrong_covered_scope(self):
        f = self.f
        returned, subject, request = self.joined()
        self.assertRefused(f.owner('join', {**request, 'covered': [f.items[1]]}), 'WRONG_COVERED_SCOPE')
        self.assertRefused(f.owner('join', {**request, 'covered': f.items}), 'WRONG_COVERED_SCOPE')
        self.assertEqual(len(f.owner('status')[1]['pending']), 2)

    def test_child_claims_second_scope(self):
        g = Fixture()
        try:
            g.two_boundaries()
            code, reserved = g.owner('reserve', {'child_id': 'audit-first', 'bounded_purpose': 'first', 'scope': [g.items[0]]})
            line = 'IMPLEMENTAUDIT_COMPACTION_RESULT obligation={} status=SUCCEEDED covered={}@1,{}@1'.format(reserved['obligation_digest'], g.items[0]['id'], g.items[1]['id'])
            _, final = g.child('aconstructed03', reserved['delivery_marker'], line)
            code, observed = g.owner('observe-child', {'child_id': 'audit-first', 'agent_id': 'aconstructed03'})
            self.assertEqual(code, 0, observed)
            self.assertRefused(g.owner('return', {'child_id': 'audit-first', 'observation_id': observed['observation_id'], 'result_row_uuid': final}), 'WRONG_COVERED_SCOPE')
            self.assertRefused(g.owner('reserve', {'child_id': 'audit-other', 'bounded_purpose': 'x', 'scope': [g.items[0]]}), 'EXACT_BOUNDARY_SCOPE_REQUIRED')
        finally:
            g.cleanup()

    def test_duplicate_and_interrupted_writes(self):
        f = self.f
        code, returned = f.through_return()
        self.assertEqual(f.owner('return', {'child_id': 'audit-first', 'observation_id': f.observation_id, 'result_row_uuid': f.final}), (0, returned))
        self.assertRefused(f.owner('reserve', {'child_id': 'audit-first', 'bounded_purpose': 'different', 'scope': [f.items[0]]}), 'CONFLICTING_RESERVATION')
        state = next((f.store / 'compaction-audits-v1' / 'hosts' / 'claude').glob('*/pending.json'))
        # Interrupted atomic write: os.replace fails after the temp file is written.
        crash = ('import os,runpy,sys\n'
                 'def boom(*a, **k): raise OSError("CONSTRUCTED interruption")\n'
                 'os.replace = boom\n'
                 'sys.argv = sys.argv[1:]\n'
                 'runpy.run_path(sys.argv[0], run_name="__main__")\n')
        before = state.read_bytes()
        p = subprocess.run([sys.executable, '-B', '-c', crash, str(OWNER), '--store', str(f.store), '--owner-id', OWNER_ID, '--session', f.session, 'scan'], capture_output=True, timeout=120)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(state.read_bytes(), before)
        self.assertEqual([item.name for item in state.parent.iterdir() if item.name.startswith('.pending.json.')], [])
        self.assertEqual(f.owner('status')[0], 0)  # writer lock released, state coherent
        state.write_bytes(before[:len(before) // 2])
        self.assertRefused(f.owner('status'), 'PENDING_STATE_JSON')
        state.write_bytes(before)
        self.assertEqual(f.owner('status')[0], 0)

    def test_truncated_transcript(self):
        f = self.f
        f.two_boundaries()
        raw = f.transcript.read_bytes()
        f.append(raw=b'{"type":"user","partial')
        self.assertRefused(f.owner('scan'), 'TRANSCRIPT_TRUNCATED_OR_PARTIAL_TAIL')
        f.transcript.write_bytes(raw[:len(raw) // 2].rsplit(b'\n', 1)[0] + b'\n')
        self.assertRefused(f.owner('scan'), 'TRANSCRIPT_TRUNCATED')
        f.transcript.write_bytes(raw.replace(b'constructed turn', b'CONSTRUCTED edit', 1))
        self.assertRefused(f.owner('scan'), 'TRANSCRIPT_PREFIX_CHANGED')

    def test_unverified_dialect(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        f.hook('PreCompact', trigger='auto')
        f.boundary(version='2.1.999')
        self.assertRefused(f.owner('scan'), 'UNVERIFIED_DIALECT')
        g = Fixture()
        try:
            g.h0(); g.turn(); g.bind_h0()
            self.assertIn('UNVERIFIED_DIALECT', g.hook('PreCompact', trigger='sometimes')['reason'])
            g.hook('PreCompact', trigger='auto')
            g.boundary(trigger='sometimes')
            self.assertRefused(g.owner('scan'), 'UNVERIFIED_DIALECT')
        finally:
            g.cleanup()

    def test_join_requires_exact_acceptance(self):
        f = self.f
        returned, subject, request = self.joined()
        self.assertRefused(f.owner('join', {**request, 'acceptance': '0' * 64}), 'ACCEPTANCE_NOT_EXACT_SUBJECT')
        code, joined = f.owner('join', request)
        self.assertEqual(code, 0)
        self.assertRefused(f.owner('join', {**request, 'acceptance': '1' * 64}), 'ADMITTED_EPISODE_RETRY_DIFFERS')


    def test_boundary_binds_nearest_precompact_signal(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        abandoned = f.hook('PreCompact', trigger='auto')
        f.boundary(with_reentry=False)  # CONSTRUCTED: a boundary row that never re-enters
        real = f.hook('PreCompact', trigger='auto')
        uuid = f.boundary()
        outcome = f.hook('SessionStart', source='compact')
        self.assertEqual([item['uuid'] for item in outcome['registered']], [uuid])
        self.assertNotEqual(abandoned['transcript_bytes'], real['transcript_bytes'])
        code, exported = f.owner('export')
        self.assertEqual(code, 0, exported)
        proof = exported['pending']['observations'][0]['proof']
        self.assertEqual(proof['precompact_signal']['transcript_bytes'], real['transcript_bytes'])
        code, status = f.owner('status')
        self.assertEqual([item['transcript_bytes'] for item in status['unmatched_precompact_signals']], [abandoned['transcript_bytes']])

    def test_missed_session_start_not_borrowed_by_earlier_boundary(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        f.hook('PreCompact', trigger='auto')
        first = f.boundary()  # CONSTRUCTED: the SessionStart(compact) for this compaction is never delivered
        f.turn('between compactions')
        f.hook('PreCompact', trigger='auto')
        second = f.boundary()
        outcome = f.hook('SessionStart', source='compact')
        self.assertEqual([item['uuid'] for item in outcome['registered']], [first, second])
        code, exported = f.owner('export')
        rows = exported['pending']['observations']
        self.assertEqual([row['proof']['boundary']['uuid'] for row in rows], [first, second])
        self.assertIsNone(rows[0]['proof']['session_start_compact'])
        self.assertIsNotNone(rows[1]['proof']['session_start_compact'])

    def test_joined_retry_requires_current_h0(self):
        f = self.f
        returned, subject, request = self.joined()
        code, joined = f.owner('join', request)
        self.assertEqual(code, 0, joined)
        self.assertEqual(f.owner('join', request), (0, joined))
        p = f.rebind()
        self.assertEqual(p.returncode, 0, p.stdout)
        state = next((f.store / 'compaction-audits-v1' / 'hosts' / 'claude').glob('*/pending.json'))
        before = state.read_bytes()
        self.assertRefused(f.owner('join', request), 'H0_CURRENTNESS_CHANGED')
        self.assertRefused(f.owner('export'), 'H0_CURRENTNESS_CHANGED')
        self.assertEqual(state.read_bytes(), before)

    def test_interruption_after_episode_write_before_state_commit(self):
        f = self.f
        returned, subject, request = self.joined()
        state = next((f.store / 'compaction-audits-v1' / 'hosts' / 'claude').glob('*/pending.json'))
        episodes = state.parent / 'episodes'
        before = state.read_bytes()
        # CONSTRUCTED interruption: only the pending.json commit fails; the immutable episode file lands first.
        crash = ('import os,runpy,sys\n'
                 'real = os.replace\n'
                 'def boom(src, dst, *a, **k):\n'
                 '    if os.path.basename(str(dst)) == "pending.json": raise OSError("CONSTRUCTED interruption")\n'
                 '    return real(src, dst, *a, **k)\n'
                 'os.replace = boom\n'
                 'sys.argv = sys.argv[1:]\n'
                 'runpy.run_path(sys.argv[0], run_name="__main__")\n')
        p = subprocess.run([sys.executable, '-B', '-c', crash, str(OWNER), '--store', str(f.store), '--owner-id', OWNER_ID, '--session', f.session, 'join'],
                           input=json.dumps(request).encode(), capture_output=True, timeout=120)
        self.assertEqual(p.returncode, 2, p.stdout)
        self.assertEqual(state.read_bytes(), before)
        written = sorted(item.name for item in episodes.iterdir())
        self.assertEqual(len(written), 1)
        self.assertEqual([item.name for item in state.parent.iterdir() if item.name.startswith('.pending.json.')], [])
        self.assertEqual(len(f.owner('status')[1]['pending']), 2)
        code, joined = f.owner('join', request)
        self.assertEqual(code, 0, joined)
        self.assertEqual(sorted(item.name for item in episodes.iterdir()), written)
        self.assertEqual(Path(joined['episode']['path']).name, written[0])
        self.assertEqual(f.owner('status')[1]['pending'], [f.items[1]])


    # ---- CONSTRUCTED ordering controls (pending ID-sort vs occurrences offset-sort)

    def test_constructed_occurrences_offset_sorted_pending_id_sorted(self):
        """CONSTRUCTED fixture. After any write/load cycle save() emits state.observations
        with sort_keys=True, so outstanding() iterates in alphabetical-by-sha256-ID order.
        status.pending reflects that hash order, not transcript offset order. status.occurrences
        is explicitly sorted by proof.boundary.offset in status_value(); that is the correct
        basis for selecting the first occurrence. This test verifies both orderings.
        Every transcript here is a CONSTRUCTED fixture; none is live evidence.
        """
        f = self.f
        f.two_boundaries()
        code, status = f.owner('status')
        self.assertEqual(code, 0)
        self.assertEqual(len(status['pending']), 2)
        self.assertEqual(len(status['occurrences']), 2)
        # occurrences is explicitly sorted by transcript offset
        offsets = [x['offset'] for x in status['occurrences']]
        self.assertEqual(offsets, sorted(offsets))
        self.assertLess(offsets[0], offsets[1])
        # pending is sorted by ID string (hash order) after save/load; it may or may not
        # match offset order depending on the sha256 values of the boundary rows
        pending_ids = [x['id'] for x in status['pending']]
        self.assertEqual(pending_ids, sorted(pending_ids))
        # both fields cover the same occurrence set
        self.assertEqual(set(pending_ids), {x['id'] for x in status['occurrences']})
        # the correct first occurrence is occurrences[0], whose offset is smallest
        first_by_offset_id = status['occurrences'][0]['id']
        avail_map = {x['id']: x for x in status['available_scope']}
        self.assertIn(first_by_offset_id, avail_map)
        # reserve using the exact {id, version, kind} from available_scope (not hardcoded values)
        first = avail_map[first_by_offset_id]
        self.assertEqual(first['kind'], 'COMPLETED_RESUMED_BOUNDARY')
        code, reserved = f.owner('reserve', {'child_id': 'audit-offset-first', 'bounded_purpose': 'first by offset', 'scope': [first]})
        self.assertEqual(code, 0, reserved)
        self.assertEqual(reserved['obligation']['covered_boundary_versions'], [first])

    def test_constructed_first_by_offset_assigned_stops_selection(self):
        """CONSTRUCTED fixture. When the earliest occurrence by transcript offset is already
        assigned, the correct selection procedure identifies it as the first pending
        occurrence by offset, finds it in assigned_scope (not available_scope), reports its
        child_id, and stops without issuing a reserve call. The second occurrence remains
        available and untouched. No reserve call is issued for either occurrence here.
        Every transcript here is a CONSTRUCTED fixture; none is live evidence.
        """
        f = self.f
        f.two_boundaries()
        code, status = f.owner('status')
        self.assertEqual(code, 0)
        # use exact {id, version, kind} from available_scope, not hardcoded values
        avail_map = {x['id']: x for x in status['available_scope']}
        first_by_offset = avail_map[status['occurrences'][0]['id']]
        second_by_offset_id = status['occurrences'][1]['id']
        # reserve the first by offset to simulate the already-assigned state
        code, reserved = f.owner('reserve', {'child_id': 'audit-first', 'bounded_purpose': 'first only', 'scope': [first_by_offset]})
        self.assertEqual(code, 0, reserved)
        # re-read status: first by offset is now assigned, not available
        code, status2 = f.owner('status')
        self.assertEqual(code, 0)
        pending_map  = {x['id']: x for x in status2['pending']}
        avail_ids    = {x['id'] for x in status2['available_scope']}
        assigned_map = {x['id']: x for x in status2['assigned_scope']}
        # occurrences still lists both in offset order and both remain pending
        occ_ids = [x['id'] for x in status2['occurrences']]
        self.assertEqual(occ_ids, [first_by_offset['id'], second_by_offset_id])
        self.assertIn(first_by_offset['id'], pending_map)
        self.assertIn(second_by_offset_id, pending_map)
        # correct selection loop: finds the first pending occurrence by offset
        # it is in assigned_scope, not available_scope -> report and stop
        selected_id = None
        stop_reason = None
        for o in status2['occurrences']:
            if o['id'] not in pending_map:
                continue
            if o['id'] in avail_ids:
                selected_id = o['id']
            elif o['id'] in assigned_map:
                stop_reason = 'FIRST_PENDING_ASSIGNED'
                stop_child  = assigned_map[o['id']]['child_id']
            else:
                stop_reason = 'FIRST_PENDING_INCONSISTENT'
            break
        # first pending by offset is assigned: selection must stop, not fall through to second
        self.assertIsNone(selected_id)
        self.assertEqual(stop_reason, 'FIRST_PENDING_ASSIGNED')
        self.assertEqual(stop_child, 'audit-first')
        # second occurrence is still available and untouched (no reserve was issued for it)
        self.assertIn(second_by_offset_id, avail_ids)
        self.assertNotIn(second_by_offset_id, assigned_map)

    def test_unmatched_signal_not_counted_for_later_boundary(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        stale = f.hook('PreCompact', trigger='auto')
        f.boundary(with_reentry=False)  # CONSTRUCTED: the first boundary never re-enters, so its signal stays unmatched
        second = f.boundary()           # CONSTRUCTED: no PreCompact hook was delivered for this boundary
        outcome = f.hook('SessionStart', source='compact')
        self.assertEqual(outcome['registered'], [])
        self.assertIn({'uuid': second, 'reason': 'BOUNDARY_WITHOUT_PRECOMPACT_SIGNAL'}, outcome['refused'])
        code, status = f.owner('status')
        self.assertEqual(status['pending'], [])
        self.assertEqual([item['transcript_bytes'] for item in status['unmatched_precompact_signals']], [stale['transcript_bytes']])
        # The missing evidence stays unknown; a later boundary with its own signal still registers.
        fresh = f.hook('PreCompact', trigger='auto')
        third = f.boundary()
        outcome = f.hook('SessionStart', source='compact')
        self.assertEqual([item['uuid'] for item in outcome['registered']], [third])
        code, exported = f.owner('export')
        rows = exported['pending']['observations']
        self.assertEqual([row['proof']['boundary']['uuid'] for row in rows], [third])
        self.assertEqual(rows[0]['proof']['precompact_signal']['transcript_bytes'], fresh['transcript_bytes'])
        self.assertNotEqual(fresh['transcript_bytes'], stale['transcript_bytes'])

    def late_row(self):
        f = self.f
        row = f.row(type='user', uuid=f.uuid(), parentUuid=f.last, message={'role': 'user', 'content': 'CONSTRUCTED late row'})
        return (json.dumps(row) + '\n').encode(), row

    def test_hook_read_waits_for_partial_tail_then_reads_only_complete_rows(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        spec = importlib.util.spec_from_file_location('_claude_owner_under_test', OWNER)
        owner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(owner)
        wire, row = self.late_row()
        f.append(raw=wire[:20])
        calls = []

        def settle(_):
            calls.append(1)
            with open(f.transcript, 'ab') as stream:
                stream.write(wire[20:])
        seen = []
        original = owner.time.sleep
        owner.time.sleep = settle
        try:
            observed = owner.read_settled(f.transcript, lambda desc, item: seen.append(item))
        finally:
            owner.time.sleep = original
        self.assertEqual(len(calls), 1)
        self.assertEqual(seen[-1]['uuid'], row['uuid'])
        self.assertEqual(observed['bytes'], len(f.transcript.read_bytes()))
        # A read that never settles still refuses, and the pause is bounded.
        f.append(raw=wire[:20])
        calls.clear()
        owner.time.sleep = lambda _: calls.append(1)
        try:
            with self.assertRaises(owner.Refusal) as caught:
                owner.read_settled(f.transcript, lambda desc, item: None)
        finally:
            owner.time.sleep = original
        self.assertIn('TRANSCRIPT_TRUNCATED_OR_PARTIAL_TAIL', str(caught.exception))
        self.assertEqual(len(calls), owner.HOOK_READ_ATTEMPTS - 1)

    def test_persistent_partial_tail_records_no_signal(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        wire, row = self.late_row()
        f.append(raw=wire[:20])
        self.assertIn('TRANSCRIPT_TRUNCATED_OR_PARTIAL_TAIL', f.hook('PreCompact', trigger='auto')['reason'])
        code, status = f.owner('status')
        self.assertEqual((status['unmatched_precompact_signals'], status['signal_observations']), ([], 0))
        f.append(raw=wire[20:])
        self.assertEqual(f.hook('PreCompact', trigger='auto')['status'], 'PRECOMPACT_SIGNAL_RECORDED')
        self.assertEqual(f.owner('status')[1]['signal_observations'], 1)


    # CONSTRUCTED lifecycle orders. None of these transcripts or hook payloads is live evidence.
    def association(self, identifier, candidates):
        return {'id': identifier, 'basis': 'TEMPORAL_INTERVAL_ONLY', 'candidates': candidates,
                'host_event_identity': 'NOT_ESTABLISHED', 'abandoned_signal_exclusion': 'NOT_ESTABLISHED'}

    def test_missing_real_hook_is_not_distinguishable_from_abandoned_signal(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        only = f.hook('PreCompact', trigger='auto')  # abandoned, or the real hook: the interval cannot say
        uuid = f.boundary()
        outcome = f.hook('SessionStart', source='compact')
        self.assertEqual([item['uuid'] for item in outcome['registered']], [uuid])
        code, exported = f.owner('export')
        row = exported['pending']['observations'][0]
        proof = row['proof']
        self.assertEqual(proof['precompact_signal']['transcript_bytes'], only['transcript_bytes'])
        self.assertEqual(proof['precompact_association']['candidates'], [proof['precompact_signal']['event_sha256']])
        self.assertEqual(proof['precompact_association']['basis'], 'TEMPORAL_INTERVAL_ONLY')
        self.assertEqual((proof['precompact_association']['host_event_identity'], proof['precompact_association']['abandoned_signal_exclusion']),
                         ('NOT_ESTABLISHED', 'NOT_ESTABLISHED'))
        self.assertEqual(proof['precompact_association']['interval']['end_bytes'], proof['boundary']['offset'])
        code, status = f.owner('status')
        self.assertEqual(status['precompact_association'], [self.association(row['id'], 1)])

    def test_two_candidates_are_exposed_and_only_the_nearest_is_consumed(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        first = f.hook('PreCompact', trigger='auto')
        f.turn('constructed activity after the first delivery')
        second = f.hook('PreCompact', trigger='auto')
        f.boundary()
        f.hook('SessionStart', source='compact')
        code, exported = f.owner('export')
        proof = exported['pending']['observations'][0]['proof']
        self.assertEqual(len(proof['precompact_association']['candidates']), 2)
        self.assertEqual(proof['precompact_association']['candidates'][-1], proof['precompact_signal']['event_sha256'])
        self.assertEqual(proof['precompact_signal']['transcript_bytes'], second['transcript_bytes'])
        code, status = f.owner('status')
        self.assertEqual([item['transcript_bytes'] for item in status['unmatched_precompact_signals']], [first['transcript_bytes']])

    def test_release_subject_and_export_carry_the_association_limits(self):
        f = self.f
        returned, subject, request = self.joined()
        self.assertEqual(subject['subject']['precompact_association'], [self.association(f.items[0]['id'], 1)])
        self.assertEqual(f.owner('join', request)[0], 0)
        code, exported = f.owner('export')
        tampered = json.loads(json.dumps(exported))
        del tampered['pending']['observations'][0]['proof']['precompact_association']
        body = {key: item for key, item in tampered.items() if key != 'export_digest'}
        tampered['export_digest'] = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
        p = run([OWNER, 'verify-export'], json.dumps(tampered).encode())
        self.assertEqual(p.returncode, 2)
        self.assertIn('EXPORT_ASSOCIATION_INVALID', json.loads(p.stdout)['reason'])

    def test_session_start_before_reentry_is_corroborated_at_registration(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        f.hook('PreCompact', trigger='auto')
        uuid = f.boundary(with_reentry=False)
        started = f.hook('SessionStart', source='compact')  # fires before any re-entry row exists
        self.assertEqual((started['registered'], started['awaiting']), ([], [uuid]))
        summary = f.uuid()
        f.append(f.row(type='user', uuid=summary, parentUuid=uuid, isCompactSummary=True, isVisibleInTranscriptOnly=True,
                       message={'role': 'user', 'content': 'CONSTRUCTED summary'}))
        f.last = summary
        f.turn('constructed post-compaction re-entry')
        code, scanned = f.owner('scan')
        self.assertEqual([item['uuid'] for item in scanned['registered']], [uuid])
        code, exported = f.owner('export')
        self.assertIsNotNone(exported['pending']['observations'][0]['proof']['session_start_compact'])
        self.assertEqual(exported['late_corroboration'], {})

    def test_late_session_start_is_recorded_beside_the_immutable_observation(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        f.compaction()
        f.turn('between compactions')
        f.hook('PreCompact', trigger='auto')
        f.boundary()  # scan registers this boundary before its SessionStart(compact) arrives
        code, scanned = f.owner('scan')
        self.assertEqual((code, len(scanned['registered'])), (0, 1))
        code, status = f.owner('status')
        items = [{'id': row['id'], 'version': 1, 'kind': 'COMPLETED_RESUMED_BOUNDARY'} for row in status['occurrences']]
        code, reserved = f.owner('reserve', {'child_id': 'audit-first', 'bounded_purpose': 'first only', 'scope': [items[0]]})
        self.assertEqual(code, 0, reserved)
        line = 'IMPLEMENTAUDIT_COMPACTION_RESULT obligation={} status=SUCCEEDED covered={}@1'.format(reserved['obligation_digest'], items[0]['id'])
        _, final = f.child('aconstructed05', reserved['delivery_marker'], line)
        code, observed = f.owner('observe-child', {'child_id': 'audit-first', 'agent_id': 'aconstructed05'})
        self.assertEqual(code, 0, observed)
        code, returned = f.owner('return', {'child_id': 'audit-first', 'observation_id': observed['observation_id'], 'result_row_uuid': final})
        self.assertEqual(code, 0, returned)
        code, subject = f.owner('release-subject', {'child_id': 'audit-first', 'return_digest': returned['return_digest']})
        request = {'child_id': 'audit-first', 'return_digest': returned['return_digest'], 'acceptance': subject['subject_digest'], 'covered': [items[0]]}
        code, joined = f.owner('join', request)
        self.assertEqual(code, 0, joined)
        code, before = f.owner('export')
        self.assertEqual(before['late_corroboration'], {})
        self.assertIsNone(before['pending']['observations'][1]['proof']['session_start_compact'])
        late = f.hook('SessionStart', source='compact')
        self.assertEqual((late['status'], late['registered']), ('SCANNED', []))
        code, after = f.owner('export')
        second = after['pending']['observations'][1]
        self.assertEqual(list(after['late_corroboration']), [second['id']])
        entry = after['late_corroboration'][second['id']]
        self.assertEqual((entry['basis'], entry['initial_observation']), ('RECORDED_AFTER_REGISTRATION', 'UNCHANGED'))
        self.assertGreaterEqual(entry['session_start_compact']['transcript_bytes'], second['proof']['boundary']['offset'] + second['proof']['boundary']['bytes'])
        # No duplicate occurrence, no change to the observations, covered scope or the completed assignment.
        self.assertEqual(after['pending']['observations'], before['pending']['observations'])
        self.assertEqual(after['pending']['covered_scope'], before['pending']['covered_scope'])
        self.assertEqual(after['pending']['pending_scope'], before['pending']['pending_scope'])
        self.assertEqual(after['episode'], before['episode'])
        self.assertEqual(f.owner('join', request), (0, joined))
        self.assertEqual(f.owner('status')[1]['pending'], [items[1]])
        self.assertEqual(f.owner('scan')[1]['registered'], [])
        self.assertEqual(f.owner('export')[1]['late_corroboration'], after['late_corroboration'])
        p = run([OWNER, '--check-transcripts', 'verify-export'], json.dumps(after).encode())
        self.assertEqual(p.returncode, 0, p.stdout)


    # CONSTRUCTED cold-verification interval cases. The exports are forged from constructed fixtures.
    def sealed(self, value):
        body = {key: item for key, item in value.items() if key != 'export_digest'}
        value['export_digest'] = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
        return json.dumps(value).encode()

    def verify(self, value):
        p = run([OWNER, 'verify-export'], self.sealed(json.loads(json.dumps(value))))
        return p.returncode, json.loads(p.stdout)

    def test_cold_verification_bounds_late_session_start_by_the_next_boundary(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        f.hook('PreCompact', trigger='auto')
        f.boundary()  # registered by scan before any SessionStart(compact)
        self.assertEqual(len(f.owner('scan')[1]['registered']), 1)
        f.turn('between compactions')
        f.hook('PreCompact', trigger='auto')
        f.boundary()
        f.hook('SessionStart', source='compact')  # lands after the second boundary only
        code, exported = f.owner('export')
        first, second = exported['pending']['observations']
        self.assertEqual(exported['late_corroboration'], {})
        self.assertIsNone(first['proof']['session_start_compact'])
        self.assertIsNotNone(second['proof']['session_start_compact'])
        self.assertEqual(self.verify(exported)[0], 0)
        limit = second['proof']['boundary']['offset']
        forged = json.loads(json.dumps(exported))
        entry = {'session_start_compact': {'event_sha256': '0' * 64, 'transcript_bytes': limit},
                 'basis': 'RECORDED_AFTER_REGISTRATION', 'initial_observation': 'UNCHANGED'}
        forged['late_corroboration'] = {first['id']: entry}
        self.assertEqual(self.verify(forged)[0], 0)  # exactly at the next boundary row is inside the window
        entry['session_start_compact']['transcript_bytes'] = limit + 1
        code, value = self.verify(forged)
        self.assertEqual(code, 2)
        self.assertIn('EXPORT_LATE_CORROBORATION_INVALID', value['reason'])
        entry['session_start_compact']['transcript_bytes'] = first['proof']['boundary']['offset'] + first['proof']['boundary']['bytes'] - 1
        self.assertIn('EXPORT_LATE_CORROBORATION_INVALID', self.verify(forged)[1]['reason'])

    def test_cold_verification_bounds_on_time_session_start_by_the_next_boundary(self):
        f = self.f
        f.two_boundaries()
        code, exported = f.owner('export')
        first, second = exported['pending']['observations']
        self.assertEqual(self.verify(exported)[0], 0)
        forged = json.loads(json.dumps(exported))
        start = forged['pending']['observations'][0]['proof']['session_start_compact']
        start['transcript_bytes'] = second['proof']['boundary']['offset'] + 1
        code, value = self.verify(forged)
        self.assertEqual(code, 2)
        self.assertIn('EXPORT_SESSION_START_INTERVAL_INVALID', value['reason'])
        start['transcript_bytes'] = first['proof']['boundary']['offset']
        self.assertIn('EXPORT_SESSION_START_INTERVAL_INVALID', self.verify(forged)[1]['reason'])

    def test_cold_verification_keeps_the_limit_when_no_next_boundary_is_exported(self):
        f = self.f
        f.h0(); f.turn(); f.bind_h0()
        f.hook('PreCompact', trigger='auto')
        f.boundary()
        self.assertEqual(len(f.owner('scan')[1]['registered']), 1)
        f.hook('SessionStart', source='compact')
        code, exported = f.owner('export')
        row = exported['pending']['observations'][0]
        late = exported['late_corroboration'][row['id']]
        self.assertEqual(self.verify(exported)[0], 0)
        # No later boundary is in the export, so the upper bound is unavailable and stays unverified;
        # the lower bound is still enforced.
        forged = json.loads(json.dumps(exported))
        forged['late_corroboration'][row['id']]['session_start_compact']['transcript_bytes'] = late['session_start_compact']['transcript_bytes'] + 10 ** 6
        self.assertEqual(self.verify(forged)[0], 0)
        forged['late_corroboration'][row['id']]['session_start_compact']['transcript_bytes'] = row['proof']['boundary']['offset']
        self.assertIn('EXPORT_LATE_CORROBORATION_INVALID', self.verify(forged)[1]['reason'])


class ClaudeSourcePeerManifestCases(unittest.TestCase):
    def test_additive_peer_pins_and_codex_members_unchanged(self):
        manifest = json.loads((ROOT / 'source-peers/native-runtime/SOURCE_MANIFEST.json').read_bytes())
        rows = manifest['additive_host_source_peers']['files']
        self.assertEqual({Path(row['path']).name for row in rows}, {'compaction-source-owner-claude-code.py', 'claude-compaction-source.md'})
        for row in rows:
            raw = (ROOT / row['path']).read_bytes()
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), (row['bytes'], row['sha256']))
            self.assertNotIn(row['materialized_path'], [item['materialized_path'] for item in manifest['files']])
        for row in manifest['files']:
            raw = (ROOT / row['path']).read_bytes()
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), (row['bytes'], row['sha256']), row['path'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
