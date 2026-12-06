"""One separately authorized startup on the prospective OR owned connection."""

import ast
import contextlib
import hashlib
import os
from pathlib import Path
import re
import subprocess
import threading
import time


OR_STAGE_A_GRANT_PIN = None
MAX_STAGE_A_SECONDS = 600


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _release_read(host, path, end):
    import http.client
    import json
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), 'OR_STAGE_A_DUPLICATE_RELEASE_FIELD')
        return result
    remaining = end - time.monotonic()
    require(remaining > 0, 'OR_STAGE_A_DEADLINE')
    connection = http.client.HTTPSConnection(host, timeout=min(remaining, 10))
    try:
        connection.request('GET', path, headers={'User-Agent': 'DG18-stable-readback',
                                                 'Cache-Control': 'no-cache'})
        response = connection.getresponse()
        require(response.status == 200, 'OR_STAGE_A_RELEASE_UNAVAILABLE')
        raw = response.read(2097153)
        require(0 < len(raw) <= 2097152 and time.monotonic() < end, 'OR_STAGE_A_RELEASE_BOUND')
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique), hashlib.sha256(raw).hexdigest()
    finally:
        connection.close()


def _current_release(binary, end):
    npm, npm_sha = _release_read('registry.npmjs.org', '/@openai%2fcodex/latest', end)
    gh, gh_sha = _release_read('api.github.com', '/repos/openai/codex/releases/latest', end)
    version = npm.get('version')
    require(npm.get('name') == '@openai/codex' and type(version) is str
            and re.fullmatch(r'[0-9]+[.][0-9]+[.][0-9]+', version)
            and gh.get('draft') is False and gh.get('prerelease') is False
            and gh.get('tag_name') == 'rust-v' + version
            and type(gh.get('assets')) is list, 'OR_STAGE_A_STABLE_DISAGREEMENT')
    assets = [a for a in gh['assets'] if a['name'] == 'codex-x86_64-pc-windows-msvc.exe']
    require(len(assets) == 1 and assets[0]['digest'] == 'sha256:' + binary['sha256']
            and assets[0]['size'] == binary['bytes'], 'OR_STAGE_A_CLI_IDENTITY')
    return dict(stable=version, image_sha256=binary['sha256'], npm_sha256=npm_sha,
                github_sha256=gh_sha, observed_ns=time.time_ns())


def _descriptor(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def _runner_template(raw):
    slots = [node.value for node in ast.parse(raw).body if isinstance(node, ast.Assign)
             and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
             and node.targets[0].id == 'OR_STAGE_A_GRANT_PIN']
    require(len(slots) == 1 and ast.literal_eval(slots[0]) == OR_STAGE_A_GRANT_PIN,
            'OR_STAGE_A_RUNNER_SELECTION_CHANGED')
    slot = slots[0]
    lines = raw.splitlines(keepends=True)
    start = sum(map(len, lines[:slot.lineno - 1])) + slot.col_offset
    end = sum(map(len, lines[:slot.end_lineno - 1])) + slot.end_col_offset
    return _descriptor(raw[:start] + b'None' + raw[end:])


def _held_pin(owner, stack, pin, maximum, *, image=False):
    require(type(pin) is dict and set(pin) == {'path', 'bytes', 'sha256'}, 'OR_STAGE_A_PIN_SHAPE')
    path = Path(pin['path'])
    require(path.is_absolute() and path.resolve(strict=True) == path, 'OR_STAGE_A_PIN_ALIAS')
    held = stack.enter_context(owner.PinnedFile(path, max_bytes=maximum))
    raw = None if image else held.read()
    actual = ({'bytes': path.stat().st_size, 'sha256': owner.native_held_image_sha256_v1(held)}
              if image else _descriptor(raw))
    require(pin == dict(actual, path=str(path)), 'OR_STAGE_A_PIN_CHANGED')
    return held, raw


_INITIAL_STAGE = 'implementaudit.or-owned-stdio-stage-a.initial-v1'


_NAMED_INITIAL = 'implementaudit.or-owned-stdio-stage-a.named-initial-v1'
_STARTUP_NAME = 'DG18 owned startup'


def _await_startup_name(loop, deadline):
    # The response and the announcement are independently delivered frames.
    # Use the sole reader's condition without issuing another request.
    with loop._condition:
        while True:
            loop._check()
            remaining = loop._budget(deadline)
            if loop.ledger._startup_name == 'announced':
                return
            require(loop.ledger._startup_name == 'requested', 'OR_STAGE_A_NAME_STATE')
            loop._condition.wait(remaining)


def _initial_profiles(owner, context, previous):
    import types
    path = Path(owner.__file__).absolute().with_name('read-canonical-pair.py')
    raw = owner.read_regular(path, max_bytes=31646)
    require(_descriptor(raw) == {'bytes': 31646, 'sha256': 'd98accc46e5894b613162ff724752969c368785d02f949dd4a518b4075a38c46'}, 'OR_STAGE_A_GUARD_READER_CHANGED')
    reader = types.ModuleType('_stage_a_canonical_reader')
    reader.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), reader.__dict__)
    pair = {}
    for role in ('STATE', 'ROADMAP'):
        name = role + '.md'
        pair[name] = owner.read_regular(context['run_root'] / name)
        require(hashlib.sha256(pair[name]).hexdigest() == previous[role.lower() + '_sha256'],
                'OR_STAGE_A_GUARD_PAIR_CHANGED')
    reader.guard_profiles(pair, pre_pointer=True)


def _check_initial(owner, context, grant):
    """No fallback from a managed root. Bind the entire typed pre-pointer read."""
    old = grant['expected_old']
    require(type(old) is dict and set(old) == {'controller', 'pointer', 'marker', 'invalidation'}
            and old['pointer'] is None and old['marker'] is None
            and old['controller'] == context['controller_oid']
            and owner.authorities(context) == old, 'OR_STAGE_A_INITIAL_AUTHORITY_CHANGED')
    snapshot = owner.resolve_pre_pointer_guards(context)
    previous = snapshot['predecessor']
    _initial_profiles(owner, context, previous)
    require(snapshot['schema'] == 'implementaudit.pre-pointer-guard-read.v1'
            and previous['receipt_schema'] == 'implementaudit.continuity-receipt.v2'
            and previous['pointer_oid'] is None and previous['migration_marker_oid'] is None
            and previous['head'] == grant['candidate'] and previous['tree'] == grant['tree']
            and previous['receipt_ref'] + '@' + previous['receipt_oid'] == grant['receipt_token']
            and previous['controller_oid'] == old['controller']
            and all(previous[k] == context[k] for k in ('controller', 'claim_id', 'run_root_identity'))
            and previous['invalidation_oid'] == (old['invalidation'] or 'none')
            and hashlib.sha256(owner.canonical(snapshot)).hexdigest() == grant['initial_guard_sha256']
            and owner.authorities(context) == old, 'OR_STAGE_A_INITIAL_BINDING_CHANGED')


def _validate_scope(owner, context, grant):
    fields = {'schema', 'operation', 'effect', 'owner_decision_locator', 'operator',
              'runner_process', 'runner_template', 'subject', 'candidate', 'tree',
              'expected_old', 'receipt_token', 'binary', 'profile', 'profile_config',
              'producer_pins', 'initialize', 'thread_start', 'expires_at_ms', 'maximum_seconds'}
    initial = type(grant) is dict and grant.get('schema') in (_INITIAL_STAGE, _NAMED_INITIAL)
    if initial:
        fields.add('initial_guard_sha256')
    require(type(grant) is dict and set(grant) == fields
            and (initial or grant['schema'] == 'implementaudit.or-owned-stdio-stage-a.v2')
            and grant['effect'] == ('ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION'
                                    if grant['schema'] == _NAMED_INITIAL else 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION')
            and type(grant['operation']) is str and re.fullmatch('[A-Za-z0-9-]{1,80}', grant['operation'])
            and all(type(grant[key]) is str and grant[key] for key in ('owner_decision_locator', 'operator'))
            and type(grant['expires_at_ms']) is int and type(grant['maximum_seconds']) is int
            and 0 < grant['maximum_seconds'] <= MAX_STAGE_A_SECONDS,
            'OR_STAGE_A_GRANT_SCOPE')
    subject = {key: context[key] for key in ('controller', 'claim_id', 'run_root_identity')}
    require(grant['subject'] == dict(subject, repository=str(context['repo']))
            and owner.native_process_identity_v1(os.getpid()) == grant['runner_process'],
            'OR_STAGE_A_SUBJECT_OR_OPERATOR_PROCESS_CHANGED')
    for key, revision in (('candidate', 'HEAD'), ('tree', 'HEAD^{tree}')):
        require(owner.git(context['repo'], 'rev-parse', revision).decode().strip() == grant[key],
                'OR_STAGE_A_CANDIDATE_CHANGED')
    if initial:
        _check_initial(owner, context, grant)
    else:
        joined = owner.require_current_generation_join_v1(context)
        require(joined['receipt_token'] == grant['receipt_token']
                and owner.managed(context) == grant['expected_old']
                and joined['pointer_oid'] == grant['expected_old']['pointer']
                and joined['marker_oid'] == grant['expected_old']['marker'], 'OR_STAGE_A_PREIMAGE_CHANGED')
    thread = grant['thread_start']
    require(type(grant['initialize']) is dict and type(thread) is dict
            and set(thread) == {'cwd', 'model', 'modelProvider', 'sandbox', 'approvalPolicy', 'experimentalRawEvents'}
            and thread['cwd'] == str(context['repo']) and thread['sandbox'] == 'read-only'
            and thread['approvalPolicy'] == 'never' and thread['experimentalRawEvents'] is True
            and all(type(thread[key]) is str and thread[key] for key in ('model', 'modelProvider')),
            'OR_STAGE_A_RPC_SCOPE')


@contextlib.contextmanager
def open_owned_or_stage_a_v1(owner, source, context, *, emit):
    """Yield an unadmitted producer and its actual startup facts while both pipes stay held."""
    require(OR_STAGE_A_GRANT_PIN is not None, 'OR_STAGE_A_GRANT_UNSELECTED')
    require(os.name == 'nt', 'OR_STAGE_A_REQUIRES_WINDOWS')
    with contextlib.ExitStack() as stack:
        grant_handle, raw = _held_pin(owner, stack, OR_STAGE_A_GRANT_PIN, 64 * 1024)
        grant = owner.decode_json(raw)
        _validate_scope(owner, context, grant)
        remaining = (grant['expires_at_ms'] - time.time_ns() // 1_000_000) / 1000
        require(remaining > 0, 'OR_STAGE_A_EXPIRED')
        end = time.monotonic() + min(remaining, grant['maximum_seconds'])
        binary = grant['binary']
        image_handle, _ = _held_pin(owner, stack, binary, 512 * 1024 * 1024, image=True)
        profile = Path(grant['profile'])
        require(profile.is_absolute() and profile.resolve(strict=True) == profile and profile.is_dir()
                and profile.parent == context['repo'].parent and profile.name == 'profile',
                'OR_STAGE_A_PROFILE_ALIAS')
        owner.safe_chain(profile)
        require(Path(grant['profile_config']['path']) == profile / 'config.toml', 'OR_STAGE_A_CONFIG_LOCATION')
        config_handle, _ = _held_pin(owner, stack, grant['profile_config'], 128 * 1024)
        runner = Path(__file__).absolute()
        runner_handle = stack.enter_context(owner.PinnedFile(runner, max_bytes=128 * 1024))
        runner_bytes = runner_handle.read()
        require(_runner_template(runner_bytes) == grant['runner_template'], 'OR_STAGE_A_RUNNER_CHANGED')
        peers = grant['producer_pins']
        source_path = Path(source.__file__).absolute()
        paths = {'source_owner': source_path, 'helper': source_path.with_name('bounded_source_owner.py'),
                 'loop': source_path.with_name('owned_stdio_loop.py'), 'claim': Path(owner.__file__).absolute()}
        require(type(peers) is dict and set(peers) == set(paths), 'OR_STAGE_A_DEPENDENCY_POPULATION')
        handles = [grant_handle, image_handle, config_handle, runner_handle]
        for name, path in paths.items():
            require(Path(peers[name]['path']) == path, 'OR_STAGE_A_DEPENDENCY_LOCATION')
            held, _ = _held_pin(owner, stack, peers[name], 512 * 1024)
            handles.append(held)
        pins = dict(peers, runner=dict(_descriptor(runner_bytes), path=str(runner)))
        environment = {key: value for key, value in os.environ.items()
                       if key.casefold() in {'systemroot', 'windir', 'systemdrive', 'comspec', 'temp', 'tmp'}}
        environment['CODEX_HOME'] = str(profile)

        def check():
            for held in handles:
                held.verify()
            if grant.get('schema') in (_INITIAL_STAGE, _NAMED_INITIAL):
                _check_initial(owner, context, grant)
                require(time.time_ns() // 1000000 < grant['expires_at_ms'], 'OR_STAGE_A_EXPIRED')
            else:
                require(owner.managed(context) == grant['expected_old'], 'OR_STAGE_A_PREIMAGE_ADVANCED')
            require(time.monotonic() < end, 'OR_STAGE_A_DEADLINE')
            return min(end, time.monotonic() + 30)

        check()
        attempt = profile / ('.or-stage-a-start-' + grant['operation'])
        require(not attempt.exists(), 'OR_STAGE_A_ALREADY_ATTEMPTED')
        current = _current_release(binary, end)
        check()
        require(time.time_ns() // 1000000 < grant['expires_at_ms'], 'OR_STAGE_A_EXPIRED')
        with attempt.open('xb') as receipt:
            receipt.write((grant['operation'] + '\n').encode('ascii'))
            receipt.write(owner.canonical(current))
            receipt.flush()
            os.fsync(receipt.fileno())
        check()
        require(time.time_ns() // 1000000 < grant['expires_at_ms'], 'OR_STAGE_A_EXPIRED')
        process = subprocess.Popen([binary['path'], 'app-server', '--listen', 'stdio://'],
                                   cwd=context['repo'], env=environment, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
        producer = None

        def expire():
            try:
                if producer is not None:
                    producer.cancel_now()
            finally:
                if process.poll() is None:
                    process.kill()

        watchdog = threading.Timer(max(0, end - time.monotonic()), expire)
        watchdog.daemon = True
        try:
            watchdog.start()
            producer = source.own_live_stdio_process_v1(process, pins, emit=emit)
            require(producer.process_identity['image'] == binary['path'], 'OR_STAGE_A_LIVE_IMAGE_CHANGED')
            loop = producer.loop
            loop.call('initialize', grant['initialize'], check())
            loop.notify('initialized', {}, check())
            start = loop.call('thread/start', grant['thread_start'], check())
            thread = start['thread']['id']
            named = grant.get('schema') == _NAMED_INITIAL
            if named:
                loop.ledger.arm_startup_name(thread)
                require(loop.call('thread/name/set', {'threadId': thread, 'name': _STARTUP_NAME}, check()) == {},
                        'OR_STAGE_A_NAME_REPLY')
                _await_startup_name(loop, check())
            read = loop.call('thread/read', {'threadId': thread, 'includeTurns': False}, check())
            if named:
                require(read['thread']['id'] == thread and read['thread']['name'] == _STARTUP_NAME,
                        'OR_STAGE_A_NAME_READBACK')
            facts = loop.live_acquisition_facts_v1()
            path = Path(facts['source_path'])
            require(path.is_absolute() and path.resolve(strict=True) == path
                    and path.is_relative_to(profile / 'sessions')
                    and path.name.endswith('-' + facts['thread_id'] + '.jsonl'), 'OR_STAGE_A_SOURCE_NAMESPACE')
            owner.safe_chain(path)
            check()
            producer.check()
            yield producer, facts
        finally:
            try:
                if producer is not None:
                    try:
                        producer.loop.close(time.monotonic() + 5)
                    finally:
                        producer.finish()
                else:
                    if process.poll() is None:
                        process.kill()
                    process.wait(timeout=5)
                    process.stdin.close()
                    process.stdout.close()
            finally:
                watchdog.cancel()
