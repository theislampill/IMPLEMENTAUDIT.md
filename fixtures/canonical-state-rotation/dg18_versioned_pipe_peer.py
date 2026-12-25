#!/usr/bin/env python3
"""Explicit constructed Python transport for the received 0.174 observation dialect.

This is a test peer, never a Codex/model launcher or an authority issuer. It
emits synthetic observations through the actual owned pipe reader. The actual
loop assigns each RPC id; the peer derives a distinct turn id from that received
id. Usage/window values and effective configuration are explicit fixture inputs.
No completion receipt, preparation, READY object, grant or claim is fabricated.

Only initialize/initialized, thread start/resume/read and one-turn health traffic
are supported. No child, tool or compaction event is emitted. The health suffix
is rawResponse/completed, matching thread/tokenUsage/updated, turn/completed;
the caller must then issue the actual closing thread/read.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import sys


USAGE_KEYS = frozenset(('inputTokens', 'outputTokens', 'totalTokens',
                       'cachedInputTokens', 'cacheWriteInputTokens', 'reasoningOutputTokens'))
CONFIG_KEYS = frozenset(('activePermissionProfile', 'approvalPolicy', 'approvalsReviewer', 'cwd',
                        'disabledPluginIds', 'instructionSources', 'model', 'modelProvider',
                        'multiAgentMode', 'reasoningEffort', 'runtimeWorkspaceRoots', 'sandbox', 'serviceTier'))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def checked_usage(value):
    require(type(value) is dict and set(value) == USAGE_KEYS, 'fixture usage must have the exact six counters')
    require(all(type(count) is int and 0 <= count < 2**63 for count in value.values()),
            'fixture usage counters must be nonnegative integers')
    require(value['inputTokens'] + value['outputTokens'] == value['totalTokens'], 'fixture usage total mismatch')
    require(value['cachedInputTokens'] <= value['inputTokens'] and
            value['cacheWriteInputTokens'] <= value['inputTokens'] and
            value['reasoningOutputTokens'] <= value['outputTokens'], 'fixture usage subset mismatch')
    return copy.deepcopy(value)


def checked_config(value):
    required = {'model', 'modelProvider', 'cwd', 'sandbox', 'approvalPolicy', 'approvalsReviewer'}
    require(type(value) is dict and required <= set(value) <= CONFIG_KEYS,
            'fixture effective configuration is incomplete or has unknown fields')
    require(type(value['model']) is str and bool(value['model']), 'fixture model is required')
    return copy.deepcopy(value)


def active_turn(identity):
    return {'id': identity, 'rootTurnId': identity, 'status': 'inProgress', 'items': [],
            'itemsView': 'notLoaded', 'startedAt': 1, 'completedAt': None, 'durationMs': None, 'error': None}


def health_frames(thread, identity, usage, window):
    """Return synthetic wire observations, preserving the received modern shapes."""
    usage = checked_usage(usage)
    require(type(window) is int and 0 < window < 2**63 and usage['totalTokens'] <= window,
            'fixture model window is invalid')
    require(type(thread) is str and bool(thread) and type(identity) is str and bool(identity),
            'fixture thread and turn identities are required')
    item_id = identity + '-agent'

    def event(method, **params):
        return {'method': method, 'params': {'threadId': thread, 'turnId': identity, **params}}

    final_item = {'type': 'agentMessage', 'id': item_id, 'text': 'constructed health output',
                  'phase': 'final_answer', 'completedAtMs': 2000}
    terminal = dict(active_turn(identity), status='completed', items=[final_item], itemsView='summary',
                    completedAt=2, durationMs=1000)
    return [
        event('item/started', item={'type': 'agentMessage', 'id': item_id, 'text': '',
              'phase': 'partial_answer', 'moderation': None, 'memoryCitation': None,
              'delivery': None, 'questions': None}, startedAtMs=1000),
        event('item/agentMessage/delta', itemId=item_id, delta='constructed health output'),
        event('item/completed', item=copy.deepcopy(final_item), completedAtMs=2000,
              contentTokenCount=usage['outputTokens']),
        event('rawResponseItem/completed', item={'type': 'message', 'role': 'assistant',
              'content': [{'type': 'output_text', 'text': 'constructed health output'}],
              'status': 'completed', 'id': None, 'encrypted_content': None, 'phase': 'final_answer',
              'internal_chat_message_metadata_passthrough': {'turn_id': identity}}),
        event('rawResponse/completed', responseId='resp_' + identity, usage=copy.deepcopy(usage),
              usageMetadata=None),
        event('thread/tokenUsage/updated', tokenUsage={'last': copy.deepcopy(usage),
              'total': copy.deepcopy(usage), 'modelContextWindow': window}),
        {'method': 'turn/completed', 'params': {'threadId': thread, 'turn': terminal}},
    ]


def run_peer(*, thread, rollout, config, usage, window, requests, sent, turn_prefix='constructed-health-'):
    config, usage = checked_config(config), checked_usage(usage)
    require(type(thread) is str and bool(thread) and type(rollout) is str and bool(rollout),
            'fixture thread and physical rollout path are required')
    require(type(turn_prefix) is str and bool(turn_prefix), 'fixture turn prefix is required')
    health_frames(thread, turn_prefix + 'validation', usage, window)
    seen = set()

    def emit(value):
        raw = (json.dumps(value, separators=(',', ':'), ensure_ascii=False) + '\n').encode('utf-8')
        with sent.open('ab') as stream:
            stream.write(raw)
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()

    for raw in sys.stdin.buffer:
        require(len(raw) <= 256 * 1024, 'fixture request frame bound')
        with requests.open('ab') as stream:
            stream.write(raw)
        request = json.loads(raw)
        require(type(request) is dict and type(request.get('method')) is str, 'fixture request shape')
        method = request['method']
        if method == 'initialized':
            require(set(request) == {'method'}, 'fixture initialized must be the actual owner notification')
            continue
        params = request.get('params')
        require(type(params) is dict, 'fixture request parameters are required')
        require(set(request) == {'id', 'method', 'params'} and type(request['id']) is int and
                request['id'] not in seen, 'fixture RPC identity must be a new actual integer')
        seen.add(request['id'])
        if method == 'initialize':
            result = {}
        elif method in ('thread/start', 'thread/resume', 'thread/read'):
            require(method == 'thread/start' or params.get('threadId') == thread, 'fixture thread changed')
            result = {'thread': {'id': thread, 'path': rollout}}
            if method != 'thread/read':
                result.update(copy.deepcopy(config))
            if method == 'thread/resume':
                result.update(collaborationMode={'mode': 'default', 'settings': {
                    'model': config['model'], 'reasoning_effort': config.get('reasoningEffort'),
                    'developer_instructions': None}}, initialTurnsPage=None)
        elif method == 'turn/start':
            require(set(params) == {'threadId', 'model', 'input'} and params['threadId'] == thread and
                    params['model'] == config['model'] and type(params['input']) is list,
                    'fixture health request differs from selected thread/model')
            identity = turn_prefix + str(request['id'])
            active = active_turn(identity)
            emit({'method': 'turn/started', 'params': {'threadId': thread, 'turn': active}})
            result = {'turn': active}
        else:
            raise ValueError('fixture unsupported method: ' + method)
        emit({'id': request['id'], 'result': result})
        if method == 'turn/start':
            for frame in health_frames(thread, identity, usage, window):
                emit(frame)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--thread', required=True)
    parser.add_argument('--rollout', required=True)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--usage', required=True, type=Path)
    parser.add_argument('--window', required=True, type=int)
    parser.add_argument('--requests', required=True, type=Path)
    parser.add_argument('--sent', required=True, type=Path)
    parser.add_argument('--turn-prefix', default='constructed-health-')
    args = parser.parse_args(argv)
    run_peer(thread=args.thread, rollout=args.rollout, config=json.loads(args.config.read_bytes()),
             usage=json.loads(args.usage.read_bytes()), window=args.window, requests=args.requests,
             sent=args.sent, turn_prefix=args.turn_prefix)


if __name__ == '__main__':
    main()
