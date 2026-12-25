#!/usr/bin/env python3
"""Constructed pre-D/C-child/D/health transport; never a native/model launcher.

Each phase is selected by explicit fixture input text. The peer emits received
0.174 shapes through real Python pipes, including a child spawn and terminal
wait observation. CAP's physical source/route/accepted-JOIN seams are separate
and cannot be inferred from these synthetic messages.
"""
from __future__ import annotations
import copy
import importlib.util
import json
from pathlib import Path
import sys


def main():
    wire, sent, versioned, thread, child, rollout, mode = sys.argv[1:]
    wire, sent = Path(wire), Path(sent)
    spec = importlib.util.spec_from_file_location('_constructed_versioned_peer', versioned)
    peer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(peer)
    config = {'model': 'CONSTRUCTED-NO-MODEL-DISPATCH', 'modelProvider': 'constructed',
              'cwd': '/constructed', 'sandbox': {'type': 'readOnly'}, 'approvalPolicy': 'never',
              'approvalsReviewer': 'user', 'reasoningEffort': 'high'}
    usage = {'inputTokens': 450000, 'outputTokens': 5, 'totalTokens': 450005,
             'cachedInputTokens': 0, 'cacheWriteInputTokens': 0, 'reasoningOutputTokens': 0}

    def emit(value):
        raw = (json.dumps(value, separators=(',', ':')) + '\n').encode()
        with sent.open('ab') as stream:
            stream.write(raw)
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()

    def item(kind, identity, **values):
        return {'type': kind, 'id': identity, **values}

    def command(identity, status):
        return item('commandExecution', identity, status=status, command='read constructed task',
                    commandActions=[{'type': 'unknown', 'command': 'read constructed task'}],
                    cwd='/constructed', source='agent', aggregatedOutput=None,
                    durationMs=None, exitCode=None)

    for raw in sys.stdin.buffer:
        if len(raw) > 256 * 1024:
            raise ValueError('constructed request exceeds bound')
        request = json.loads(raw)
        with wire.open('ab') as stream:
            stream.write(raw)
        method = request['method']
        if method == 'initialized':
            continue
        if method == 'initialize':
            emit({'id': request['id'], 'result': {}})
            continue
        if method in ('thread/start', 'thread/resume', 'thread/read'):
            result = {'thread': {'id': thread, 'path': rollout}}
            if method != 'thread/read':
                result.update(copy.deepcopy(config))
            if method == 'thread/resume':
                result.update(collaborationMode={'mode': 'default', 'settings': {
                    'model': config['model'], 'reasoning_effort': config['reasoningEffort'],
                    'developer_instructions': None}}, initialTurnsPage=None)
            emit({'id': request['id'], 'result': result})
            continue
        if method != 'turn/start':
            raise ValueError('constructed peer does not support this request')
        identity = 'constructed-health-' + str(request['id'])
        active = peer.active_turn(identity)
        emit({'method': 'turn/started', 'params': {'threadId': thread, 'turn': active}})
        emit({'id': request['id'], 'result': {'turn': active}})
        phase = request['params']['input'][0]['text']

        def event(method, **values):
            emit({'method': method, 'params': {'threadId': thread, 'turnId': identity, **values}})

        def pair(started, completed):
            event('item/started', item=started, startedAtMs=1000)
            event('item/completed', item=completed, completedAtMs=2000, contentTokenCount=None)

        def child_pair(target, suffix=''):
            def collab(name, status, state, tool):
                return item('collabAgentToolCall', identity + '-' + name + suffix, status=status,
                    senderThreadId=thread, receiverThreadIds=[target], tool=tool,
                    agentsStates={target: {'status': state, 'message': 'constructed child return' if state == 'completed' else None}},
                    model=None, prompt=None, reasoningEffort=None)
            for name, tool, state in (('spawn', 'spawnAgent', 'running'), ('wait', 'wait', 'completed')):
                call = identity + '-' + name + '-raw' + suffix
                event('rawResponseItem/completed', item={'type': 'function_call', 'call_id': call,
                    'name': 'spawn_agent' if name == 'spawn' else 'wait', 'namespace': 'functions',
                    'arguments': json.dumps({'constructed': target}), 'status': 'completed',
                    'encrypted_content': None, 'encrypted_function_args': None,
                    'internal_chat_message_metadata_passthrough': {'turn_id': identity}})
                pair(collab(name, 'inProgress', 'running', tool), collab(name, 'completed', state, tool))
                event('rawResponseItem/completed', item={'type': 'function_call_output', 'call_id': call,
                    'output': json.dumps({'constructed_return': target}), 'namespace': 'functions'})

        if phase in ('ordinary-C', 'ordinary-D'):
            pair(command(identity + '-command', 'inProgress'), command(identity + '-command', 'completed'))
            compact = item('contextCompaction', identity + '-compact')
            event('item/started', item=compact, startedAtMs=1000)
            event('rawResponseItem/completed', item={'type': 'context_compaction', 'id': None,
                'encrypted_content': None, 'internal_chat_message_metadata_passthrough': {'turn_id': identity}})
            event('item/completed', item=compact, completedAtMs=2000, contentTokenCount=None)
            if mode == 'tool-after-boundary':
                pair(command(identity + '-late', 'inProgress'), command(identity + '-late', 'completed'))
        elif phase == 'C-only-audit':
            child_pair(child)
            if mode == 'second-child':
                child_pair(child + '-foreign', '-extra')
        elif phase == 'early-child':
            child_pair(child)
        for frame in peer.health_frames(thread, identity, usage, 475000):
            emit(frame)


if __name__ == '__main__':
    main()
