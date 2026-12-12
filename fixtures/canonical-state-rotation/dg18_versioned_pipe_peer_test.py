#!/usr/bin/env python3
"""Actual pipe/ledger/window control of the explicitly constructed test peer.

The existing observation fixture supplies Windows identity, selected acquisition,
pre-OPEN and nomination seams. No canonical preparation/READY/claim/native award
is asserted by this small protocol control.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = PEER = OBS = NATIVE = None
ROWS = []

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

def descriptor(path):
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

class VersionedPeer(unittest.TestCase):
    def test_real_pipe_window_uses_actual_rpc_turn_and_exact_usage_fence(self):
        config = {'model': 'CONSTRUCTED-NO-MODEL-DISPATCH', 'modelProvider': 'constructed',
                  'cwd': '/constructed-no-model-work', 'sandbox': {'type': 'readOnly'},
                  'approvalPolicy': 'never', 'approvalsReviewer': 'user', 'reasoningEffort': 'high'}
        usage = {'inputTokens': 450000, 'outputTokens': 5, 'totalTokens': 450005,
                 'cachedInputTokens': 0, 'cacheWriteInputTokens': 0, 'reasoningOutputTokens': 0}
        child = """
import json,runpy,sys
from pathlib import Path
wire, advance, stimuli, mode, rollout=sys.argv[1:]
thread=json.loads(Path(stimuli).read_bytes())[-1]['params']['threadId']
config=Path(stimuli).with_name('effective-config.json')
usage=Path(stimuli).with_name('exact-usage.json')
config.write_text(json.dumps(CONFIG))
usage.write_text(json.dumps(USAGE))
sys.argv=[PEER,'--thread',thread,'--rollout',rollout,'--config',str(config),'--usage',str(usage),
          '--window','475000','--requests',str(Path(wire).with_name('requests.jsonl')),'--sent',wire]
runpy.run_path(PEER,run_name='__main__')
""".replace('CONFIG', repr(config)).replace('USAGE', repr(usage)).replace('PEER', repr(str(PEER)))
        case = OBS.ComposedOwner('test_actual_factory_transfer_and_window_health_reach_same_pipe_fence')
        with mock.patch.object(OBS, 'CHILD', child), case.composed() as (source, helper, producer, wire, _):
            loop = producer.loop
            same_process, same_pipes = loop.process, (loop._input, loop._output)
            case.transfer(source, helper, producer)
            loop.call('thread/resume', {'threadId': OBS.THREAD}, time.monotonic() + 5)
            nomination = OBS.binding()
            del nomination['turn_id']
            nomination['host']['effective_config_sha256'] = loop.window_config_digest_v2(config, producer.claim.canonical)
            params = {'threadId': OBS.THREAD, 'model': config['model'],
                      'input': [{'type': 'text', 'text': 'constructed transport health'}]}
            rollout = wire.parent/'profile'/'sessions'/('rollout-'+OBS.THREAD+'.jsonl')
            loop.verify_selected_window_v2(params, nomination, str(rollout), producer.claim.canonical)
            loop.arm_next_rotation_observation_v1(params, nomination, NATIVE.WindowStateV2)
            try:
                response = loop.call('turn/start', params, time.monotonic() + 5)
            except BaseException as error:
                raise AssertionError('actual owned-loop refusal: ' + repr(loop._failure)) from error
            identity = response['turn']['id']
            loop.wait_terminal(identity, time.monotonic() + 5)
            state = loop.native_state
            loop.call('thread/read', {'threadId': OBS.THREAD, 'includeTurns': False}, time.monotonic() + 5)
            fence = loop.rotation_observation_fence_v1(state)
            fence.verify()
            requests = [json.loads(raw) for raw in wire.with_name('requests.jsonl').read_bytes().splitlines()]
            request = next(row for row in requests if row['method'] == 'turn/start')
            sent = [json.loads(raw) for raw in wire.read_bytes().splitlines()]
            self.assertEqual(identity, 'constructed-health-' + str(request['id']))
            self.assertEqual(state._snapshot['usage'], usage)
            self.assertEqual(state._reported_window['model_context_window'], 475000)
            self.assertEqual(state._binding['turn_id'], identity)
            self.assertEqual(loop._wire.hexdigest(), hashlib.sha256(wire.read_bytes()).hexdigest())
            self.assertIs(loop.process, same_process)
            self.assertEqual((loop._input, loop._output), same_pipes)
            methods = [row.get('method') for row in sent]
            start = methods.index('rawResponse/completed')
            self.assertEqual(methods[start:start+3],
                             ['rawResponse/completed', 'thread/tokenUsage/updated', 'turn/completed'])
            self.assertEqual(requests[-1]['method'], 'thread/read')
            self.assertTrue(all(row.get('method') != 'item/started' or
                                row['params']['item']['type'] == 'agentMessage' for row in sent))
            ROWS.append({'actual_rpc_id': request['id'], 'actual_turn_id': identity,
                         'usage': usage, 'window': 475000, 'health_bp': state._health(),
                         'wire_bytes': loop._wire_bytes, 'wire_sha256': loop._wire.hexdigest(),
                         'same_popen_and_pipes': True, 'actual_read_fence': True, 'authority_ceiling': 'NONE'})

def main():
    global ROOT, PEER, OBS, NATIVE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root', required=True, type=Path)
    parser.add_argument('--peer', type=Path, default=Path(__file__).with_name('dg18_versioned_pipe_peer.py'))
    parser.add_argument('--json-out', required=True, type=Path)
    args, rest = parser.parse_known_args()
    ROOT, PEER = args.repo_root.resolve(strict=True), args.peer.resolve(strict=True)
    paths = [Path(__file__).resolve(), PEER,
             ROOT/'fixtures/canonical-state-rotation/native_observation_0174_test.py',
             ROOT/'skills/implementaudit/scripts/canonical_rotation_inputs.py']
    paths.extend(ROOT/'source-peers/native-runtime/prospective-or'/name for name in
                 ('compaction-source-owner-codex-app.py', 'owned_stdio_loop.py', 'owned_stdio_or_start.py'))
    paths.append(ROOT/'source-peers/native-runtime/skills/implementaudit/scripts/bounded_source_owner.py')
    paths.extend(ROOT/'skills/implementaudit/scripts'/name for name in ('claim-run-rotation.py', 'canonical_custody.py'))
    sources = [descriptor(path) for path in paths]
    OBS = load('dg18_peer_existing_observation_fixture', paths[2])
    NATIVE = load('dg18_peer_actual_native_inputs', paths[3])
    OBS.ROOT = OBS.BASE = ROOT
    OBS.NATIVE = NATIVE
    program = unittest.main(argv=[sys.argv[0], *rest], exit=False)
    unchanged = sources == [descriptor(path) for path in paths]
    result = {'schema': 'dg18.versioned-pipe-peer-controls.v1',
              'successful': program.result.wasSuccessful() and unchanged,
              'tests': program.result.testsRun, 'failures': len(program.result.failures),
              'errors': len(program.result.errors), 'source_unchanged': unchanged,
              'source': sources, 'observations': ROWS, 'native_qualification': False,
              'scope': __doc__}
    args.json_out.write_text(json.dumps(result, indent=2)+'\n')
    return 0 if result['successful'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
