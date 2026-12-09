#!/usr/bin/env python3
"""Offline stand-in for `codex app-server --listen stdio://`; never a model or network call.

Wire shapes are ASSUMPTIONS about Codex 0.174.0 taken from the existing strict
ledger (prospective owner:1238-1465) and existing fixtures; they are not
received host evidence. Usage: stub.py MODE SIDE_DIRECTORY ROLLOUT_PATH
Modes: normal, tool_item, compaction_item, silent_turn, linger, hold_pipe, hold_pipe_wake,
slow_start_hold (hold_pipe + slow_start), late_byte, respawn, frames,
startup, slow_start, unknown_notification, exit_now, leak_names, leak_method
(frames: after the turn/start reply, emit SIDE/frames.json verbatim; thread and
turn identities are taken from those frames. startup: normal plus the startup
remote-control/account notifications the strict ledger admits, carrying a
credential-shaped value that must never be journaled. slow_start: the thread/start
reply is withheld for 6 s so a short Stage-A grant expires first. unknown_notification:
a config/warning notification, with a credential-shaped parameter key, just before
the thread/start reply; the strict ledger refuses it. exit_now: exit 3 before reading
stdin. leak_names: the initialize result carries an email-shaped and a path-shaped key.
leak_method: an account-id-shaped notification method with an email-shaped parameter
key before the thread/start reply, which the strict ledger refuses). In every mode,
thread/name/set replies {} and then announces thread/name/updated, and a later
thread/read carries the name, as the named-initial launcher path expects (launcher:279-288).
raw_after_read: after the thread/read reply, write SIDE/raw.bin verbatim (malformed frames the
loop itself refuses), or exit if it holds exactly b'EXIT' (the host ending the connection).
raw_after_read_gate: the same adverse bytes, released only after SIDE/release-raw exists;
this gives the control a real clean pre-close snapshot before the adverse event.
no_usage: normal, but the turn carries no rawResponse/completed and no thread/tokenUsage/updated.
approval_request: after turn/started, a server-initiated approval request (id + method) the ledger refuses.
health_0174 / health_0174_tool: startup as normal; the turn frames use the 0.174 observation dialect the launcher
selects (rootTurnId, item clocks), with a commandExecution item in the _tool variant.
health_0174_raw_compaction: health_0174 plus one raw rawResponseItem/completed `context_compaction` payload.
health_0174_summary_compaction: health_0174 whose turn/completed summary items carry one `contextCompaction`.
name_reply_nonempty: thread/name/set replies {"name": ...} instead of {}. name_readback_wrong: thread/read carries a
name other than the one set.

Pre-server requirements (the launcher's model-free `... app-server --strict-config --print-startup-config` run; the
harness appends `--print-startup-config` after ROLLOUT): print the startup-config JSON once and exit 0, with
appServerVersion read from SIDE/release (default 0.175.0). Each run appends to SIDE/precheck.count. Modes:
precheck_forced_pin (managed featureRequirements {"plugins": true}), precheck_exit (exit 2), precheck_oversized
(more than 256 KiB of stdout), precheck_hang (no output, sleeps 60 s). Every other mode prints the null-requirements
shape. config/read (after initialized, before thread/start) replies with the effective configuration for the exact
requested cwd: features hooks/plugins/apps false, notify [], one explicitly disabled MCP definition (admitted).
config_features: apps true.
config_mcp: one enabled MCP server. config_remote: an unsolicited remoteControl/status/changed notification between
the config/read request and its reply (the strict ledger admits it once).
"""
import json
from pathlib import Path
import subprocess
import sys
import time

MODE, SIDE, ROLLOUT = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
# Rollout materialisation, orthogonal to MODE, from SIDE/rollout-materialize: absent = eager (the harness creates the
# file before launch; the stub never touches it); 'lazy' = no file at thread/start or thread/read (observed on
# Codex 0.175.0); created, parents included, when thread/name/set arrives (observed on 0.175.0) or when the
# first turn/start arrives (a stub control, not observed on the real binary); 'never' = never created.
MATERIALIZE = ((SIDE / 'rollout-materialize').read_text().strip()
               if (SIDE / 'rollout-materialize').exists() else 'eager')
if '--print-startup-config' in sys.argv[4:]:
    with (SIDE / 'precheck.count').open('a', encoding='utf-8') as _count:
        _count.write(MODE + '\n')
    _release = (SIDE / 'release').read_text().strip() if (SIDE / 'release').exists() else '0.175.0'
    if MODE == 'precheck_hang':
        time.sleep(60)
        sys.exit(0)
    if MODE == 'precheck_oversized':
        sys.stdout.write('{"appServerVersion":"' + _release + '","padding":"' + 'x' * (300 * 1024) + '"}\n')
        sys.stdout.flush()
        sys.exit(0)
    _requirements = {'featureRequirements': {'plugins': True}} if MODE == 'precheck_forced_pin' else None
    sys.stdout.write(json.dumps({'appServerVersion': _release, 'configRequirements': {
        'supportsIndependentSpeedModes': True, 'requirements': _requirements}}) + '\n')
    sys.stdout.flush()
    sys.exit(2 if MODE == 'precheck_exit' else 0)
THREAD = '0193a8d0-0000-7000-8000-00000000c0de'


def materialize():
    if MATERIALIZE == 'lazy' and not Path(ROLLOUT).exists():
        Path(ROLLOUT).parent.mkdir(parents=True, exist_ok=True)
        Path(ROLLOUT).write_bytes(b'{"type":"session_meta","payload":{"id":"' + THREAD.encode() + b'"}}\n')


TURN = 'turn-stub-1'
NAME = None
FRAMES = json.loads((SIDE / 'frames.json').read_text()) if MODE == 'frames' else None
if FRAMES:
    THREAD, TURN = FRAMES[0]['params']['threadId'], FRAMES[0]['params']['turnId']
CONFIG = {'model': 'stub-model', 'modelProvider': 'openai', 'cwd': str(SIDE), 'sandbox': {'type': 'readOnly'},
          'approvalPolicy': 'never', 'approvalsReviewer': 'user', 'reasoningEffort': 'medium'}
# Fake, credential-shaped (JWT form). Present only to prove the driver never journals values.
FAKE_SECRET = 'eyJhbGciOiJub25lIn0.eyJzdWIiOiJzdHViLWZpeHR1cmUifQ.c3R1Yi1zaWduYXR1cmU'
# Fake personal-data-shaped NAMES (not values): they must never be journaled or published as names.
EMAIL_NAME, PATH_NAME, ACCOUNT_METHOD = 'alice.secret@example.com', 'C:/Users/victim/profile/auth.json', 'acct_9f8e7d/updated'


def send(value):
    sys.stdout.write(json.dumps(value, separators=(',', ':')) + '\n')
    sys.stdout.flush()


def note(name, text):
    with (SIDE / name).open('a', encoding='utf-8') as stream:
        stream.write(text + '\n')


def sleeper(**streams):
    child = subprocess.Popen([sys.executable, '-B', '-c', 'import time; time.sleep(60)'], **streams)
    note('grandchild.pid', str(child.pid))


# respawn: a descendant chain that ignores any grace; each generation starts its successor, then
# lives 0.4 s. Bounded at 400 generations so a broken retirement cannot leave it running for long.
RESPAWN = r'''
import subprocess, sys, time
generation, side = int(sys.argv[1]), sys.argv[2]
with open(side + '/respawn.pids', 'a') as stream:
    stream.write('%d %d\n' % (generation, __import__('os').getpid()))
if generation < 400:
    subprocess.Popen([sys.executable, '-B', '-c', sys.argv[3], str(generation + 1), side, sys.argv[3]],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(0.4)
'''

LATE_BYTE = r'''
import os, sys, time
flag, end = sys.argv[1], time.monotonic() + 30
while not os.path.exists(flag) and time.monotonic() < end:
    time.sleep(0.01)
time.sleep(0.2)  # Lands while close() joins the reader (after it set _closing).
sys.stdout.write('x')
sys.stdout.flush()
time.sleep(60)
'''

if MODE == 'linger':
    sleeper(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
elif MODE in ('hold_pipe', 'slow_start_hold'):
    sleeper(stdin=subprocess.DEVNULL, stdout=sys.stdout, stderr=subprocess.DEVNULL)
elif MODE == 'hold_pipe_wake':
    # Holds stdout, then writes one line 6 s later (after a 4 s close has timed out) and keeps holding.
    child = subprocess.Popen([sys.executable, '-B', '-c', 'import sys, time; time.sleep(6); '
                              'sys.stdout.write("late\\n"); sys.stdout.flush(); time.sleep(60)'],
                             stdin=subprocess.DEVNULL, stdout=sys.stdout, stderr=subprocess.DEVNULL)
    note('grandchild.pid', str(child.pid))
elif MODE == 'late_byte':
    # Holds stdout; writes ONE byte as soon as the harness signals that close() has started, keeps holding.
    child = subprocess.Popen([sys.executable, '-B', '-c', LATE_BYTE, str(SIDE / 'close-started')],
                             stdin=subprocess.DEVNULL, stdout=sys.stdout, stderr=subprocess.DEVNULL)
    note('grandchild.pid', str(child.pid))
elif MODE == 'respawn':
    child = subprocess.Popen([sys.executable, '-B', '-c', RESPAWN, '1', str(SIDE), RESPAWN],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    note('grandchild.pid', str(child.pid))

if MODE == 'exit_now':
    sys.exit(3)

for line in sys.stdin:
    message = json.loads(line)
    method = message.get('method')
    note('received.log', method)
    if method == 'initialized':
        continue
    if method == 'initialize':
        result = {'userAgent': 'stub/0.174.0'}
        if MODE == 'leak_names':
            result.update({EMAIL_NAME: {'acct_9f8e7d': 'v'}, PATH_NAME: 'p'})
        send({'id': message['id'], 'result': result})
        if MODE == 'startup':
            send({'method': 'remoteControl/status/changed', 'params': {
                'installationId': 'stub-installation', 'serverName': 'stub-server', 'status': 'disabled'}})
    elif method == 'config/read':
        if MODE == 'config_remote':
            send({'method': 'remoteControl/status/changed', 'params': {
                'installationId': 'stub-installation', 'serverName': 'stub-server', 'status': 'disabled'}})
        features = {'hooks': False, 'plugins': False, 'apps': MODE == 'config_features'}
        servers = ({'stub-mcp': {'command': 'stub-mcp', 'enabled': True}} if MODE == 'config_mcp'
                   else {'disabled-mcp': {'command': 'stub-mcp', 'enabled': False}})
        send({'id': message['id'], 'result': {
            'config': {'features': features, 'notify': [], 'mcp_servers': servers, 'model': 'stub-model',
                       'cwd': message['params']['cwd']},
            'origins': {}, 'layers': [{'name': 'user', 'version': 'stub'}]}})
    elif method == 'thread/start':
        if MODE in ('slow_start', 'slow_start_hold'):
            time.sleep(6)
        if MODE == 'startup':  # Before the reply: the ledger admits routing only while thread/start is open.
            send({'method': 'account/updated', 'params': {'authMode': 'chatgpt', 'planType': 'stubplan',
                                                          'reason': 'workspaceRoutingReady'}})
            send({'method': 'account/rateLimits/updated', 'params': {'rateLimits': {
                'limitId': FAKE_SECRET, 'planType': 'stubplan', 'primary': {'usedPercent': 1}}}})
        if MODE == 'leak_method':
            send({'method': ACCOUNT_METHOD, 'params': {EMAIL_NAME: 'x', PATH_NAME: 'y'}})
        if MODE == 'unknown_notification':  # Not admitted by the strict ledger: startup fails here.
            send({'method': 'config/warning', 'params': {'summary': 'x', FAKE_SECRET: 'x'}})
        send({'id': message['id'], 'result': dict(CONFIG, thread={'id': THREAD, 'path': ROLLOUT})})
        send({'method': 'thread/started', 'params': {'thread': {'id': THREAD}}})
    elif method == 'thread/name/set':
        NAME = message['params']['name']
        materialize()  # Before the reply: 0.175.0 materialises the rollout when the thread is named.
        send({'id': message['id'], 'result': {'name': NAME} if MODE == 'name_reply_nonempty' else {}})
        send({'method': 'thread/name/updated', 'params': {'threadId': THREAD, 'threadName': NAME}})
    elif method == 'thread/read':
        thread = {'id': THREAD, 'path': ROLLOUT}
        if NAME is not None:
            thread['name'] = NAME + ' (other)' if MODE == 'name_readback_wrong' else NAME
        send({'id': message['id'], 'result': {'thread': thread}})
        if MODE in ('raw_after_read', 'raw_after_read_gate'):
            if MODE == 'raw_after_read_gate':
                deadline = time.monotonic() + 5
                while not (SIDE / 'release-raw').exists():
                    if time.monotonic() >= deadline:
                        raise RuntimeError('fixture raw-frame release was not delivered within five seconds')
                    time.sleep(0.005)
            raw = (SIDE / 'raw.bin').read_bytes()
            if raw == b'EXIT':
                sys.exit(0)
            sys.stdout.buffer.write(raw)
            sys.stdout.buffer.flush()
    elif method == 'turn/start':
        note('turn-start.count', '1')
        materialize()
        if MODE == 'silent_turn':
            continue  # Delivered; reply never arrives. The owner must not resend.
        if MODE == 'frames':
            send({'id': message['id'], 'result': {'turn': {'id': TURN, 'status': 'inProgress', 'items': []}}})
            for frame in FRAMES:
                send(frame)
            continue
        usage = {'inputTokens': 72, 'outputTokens': 3, 'totalTokens': 75, 'cachedInputTokens': 1,
                 'cacheWriteInputTokens': 0, 'reasoningOutputTokens': 1}
        if MODE.startswith('health_0174'):
            clock = int(time.time() * 1000)
            turn = {'id': TURN, 'rootTurnId': TURN, 'status': 'inProgress', 'items': []}
            send({'id': message['id'], 'result': {'turn': turn}})
            send({'method': 'turn/started', 'params': {'threadId': THREAD, 'turn': turn}})
            if MODE == 'health_0174_tool':
                send({'method': 'item/started', 'params': {'threadId': THREAD, 'turnId': TURN, 'startedAtMs': clock,
                                                             'item': {'type': 'commandExecution', 'id': 'item-forbidden'}}})
                continue
            for item in ({'type': 'userMessage', 'id': 'item-user', 'content': []},
                         {'type': 'agentMessage', 'id': 'item-agent', 'text': 'OK'}):
                send({'method': 'item/started', 'params': {'threadId': THREAD, 'turnId': TURN, 'item': item,
                                                             'startedAtMs': clock}})
                send({'method': 'item/completed', 'params': {'threadId': THREAD, 'turnId': TURN, 'item': item,
                                                               'completedAtMs': clock}})
            # Compaction shapes are the reviewer's counterexample inputs (evidence/host-compat/contract/
            # native-v2-receiving health-compaction-{raw,summary}_compaction-input.json), ids rebound to this stub.
            if MODE == 'health_0174_raw_compaction':  # Raw payload only; no typed item, no terminal summary.
                send({'method': 'rawResponseItem/completed', 'params': {'threadId': THREAD, 'turnId': TURN,
                      'item': {'type': 'context_compaction', 'id': None, 'encrypted_content': None,
                               'internal_chat_message_metadata_passthrough': {'turn_id': TURN}}}})
            send({'method': 'rawResponse/completed', 'params': {'threadId': THREAD, 'turnId': TURN,
                                                                  'responseId': 'resp_stub_1', 'usage': usage}})
            send({'method': 'thread/tokenUsage/updated', 'params': {'threadId': THREAD, 'turnId': TURN,
                  'tokenUsage': {'last': usage, 'total': usage, 'modelContextWindow': 272000}}})
            # Terminal summary only: a contextCompaction item in turn/completed's items, never a live item pair.
            terminal = dict(turn, status='completed')
            if MODE == 'health_0174_summary_compaction':
                terminal.update(itemsView='summary', items=[
                    {'completedAtMs': clock, 'id': 'item-agent', 'phase': 'final_answer', 'text': 'OK',
                     'type': 'agentMessage'},
                    {'id': 'compact-summary', 'type': 'contextCompaction'}])
            send({'method': 'turn/completed', 'params': {'threadId': THREAD, 'turn': terminal}})
            continue
        send({'id': message['id'], 'result': {'turn': {'id': TURN, 'status': 'inProgress', 'items': []}}})
        send({'method': 'turn/started', 'params': {'threadId': THREAD, 'turn': {'id': TURN, 'status': 'inProgress'}}})
        if MODE in ('tool_item', 'compaction_item'):
            kind = 'commandExecution' if MODE == 'tool_item' else 'contextCompaction'
            send({'method': 'item/started', 'params': {'threadId': THREAD, 'turnId': TURN,
                                                         'item': {'type': kind, 'id': 'item-forbidden'}}})
            continue
        if MODE == 'approval_request':
            send({'id': 'server-approval-1', 'method': 'item/commandExecution/requestApproval',
                  'params': {'threadId': THREAD, 'turnId': TURN, 'itemId': 'item-forbidden'}})
            continue
        for kind, item in (('userMessage', 'item-user'), ('agentMessage', 'item-agent')):
            send({'method': 'item/started', 'params': {'threadId': THREAD, 'turnId': TURN,
                                                         'item': {'type': kind, 'id': item}}})
            send({'method': 'item/completed', 'params': {'threadId': THREAD, 'turnId': TURN,
                                                           'item': {'type': kind, 'id': item}}})
        if MODE != 'no_usage':
            send({'method': 'rawResponse/completed', 'params': {'threadId': THREAD, 'turnId': TURN,
                                                                  'responseId': 'resp_stub_1', 'usage': usage}})
            send({'method': 'thread/tokenUsage/updated', 'params': {'threadId': THREAD, 'turnId': TURN,
                  'tokenUsage': {'last': usage, 'total': usage, 'modelContextWindow': 272000}}})
        send({'method': 'turn/completed', 'params': {'threadId': THREAD, 'turn': {'id': TURN, 'status': 'completed'}}})
    else:
        send({'id': message['id'], 'result': {}})
