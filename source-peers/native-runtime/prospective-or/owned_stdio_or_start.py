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


_RELEASE = r'[0-9]+[.][0-9]+[.][0-9]+'
_ASSET = 'codex-x86_64-pc-windows-msvc.exe'


def _tagged_release(binary, release, end):
    """Positive official origin for the exact selected release; never a "latest" query.

    Publication of another release is a separate currency observation and does not change this image's
    evidence. A failed or unreachable read is a pre-spawn refusal, never accepted origin."""
    import http.client
    require(type(release) is str and re.fullmatch(_RELEASE, release), 'OR_STAGE_A_COMPATIBILITY_RESULT')
    tag = 'rust-v' + release
    try:
        gh, gh_sha = _release_read('api.github.com', '/repos/openai/codex/releases/tags/' + tag, end)
    except (OSError, http.client.HTTPException) as exc:
        raise ValueError('OR_STAGE_A_TAGGED_RELEASE_UNREACHABLE') from exc
    require(type(gh) is dict and gh.get('draft') is False and gh.get('prerelease') is False
            and gh.get('tag_name') == tag and type(gh.get('assets')) is list,
            'OR_STAGE_A_TAGGED_RELEASE_NOT_STABLE')
    assets = [a for a in gh['assets'] if type(a) is dict and a.get('name') == _ASSET]
    require(len(assets) == 1 and assets[0].get('digest') == 'sha256:' + binary['sha256']
            and type(assets[0].get('size')) is int and assets[0]['size'] == binary['bytes'],
            'OR_STAGE_A_CLI_IDENTITY')
    return dict(release=release, tag=tag, repository='openai/codex', asset=_ASSET,
                image_sha256=binary['sha256'], github_sha256=gh_sha, observed_ns=time.time_ns())


def _compatibility(source, binary, record):
    """The CSO's pure release admission; an absent owner or unexpected result refuses (no literal fallback)."""
    resolve = getattr(source, 'require_owned_stdio_release_v1', None)
    grammar = getattr(source, 'owned_stdio_observation_grammar_v1', None)
    require(callable(resolve) and callable(grammar), 'OR_STAGE_A_COMPATIBILITY_OWNER_ABSENT')
    result = resolve(binary, record, purpose='startup')
    require(type(result) is dict and set(result) == {'cli_version', 'compatibility_sha256',
                                                     'observation_profile', 'config_contract'}
            and type(result['cli_version']) is str and re.fullmatch(_RELEASE, result['cli_version'])
            and type(result['compatibility_sha256']) is str
            and re.fullmatch('[0-9a-f]{64}', result['compatibility_sha256'])
            and result['config_contract'] == 'DG18-OWNED-STDIO-CONFIG-V1'
            and type(result['observation_profile']) is dict
            and set(result['observation_profile']) == {'schema', 'grammar_id', 'compatibility_sha256'}
            and result['observation_profile']['schema'] == 'implementaudit.codex-observation-selection.v1'
            and result['observation_profile']['compatibility_sha256'] == result['compatibility_sha256'],
            'OR_STAGE_A_COMPATIBILITY_RESULT')
    require(grammar(result['observation_profile']) is not None, 'OR_STAGE_A_COMPATIBILITY_RESULT')
    return result


def _conservative_config(raw):
    # Exact tagged ConfigToml/ConfigProfile keys, parsed before the attempt or
    # process start. Traverse all named profiles: no inherited hook/MCP route.
    require(type(raw) is bytes and len(raw) <= 128 * 1024, 'OBSERVATION_0174_CONFIG_BOUND')
    try:
        import tomllib
    except ImportError as exc:
        raise ValueError('OBSERVATION_0174_TOML_READER_REQUIRED') from exc
    try:
        config = tomllib.loads(raw.decode('utf-8'))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ValueError('OBSERVATION_0174_CONFIG_PARSE') from exc
    profiles = config.get('profiles', {})
    selected = config.get('profile')
    require(type(profiles) is dict and (selected is None or type(selected) is str and selected in profiles),
            'OBSERVATION_0174_CONFIG_PROFILE')
    stack = [(config, False)]
    while stack:
        node, features = stack.pop()
        for key, value in node.items():
            if key == 'features':
                require(type(value) is dict, 'OBSERVATION_0174_CONFIG_FEATURES')
            if features and (key in {'hooks','codex_hooks','plugin_hooks','plugins','apps','connectors'} or 'mcp' in key):
                require(value is False, 'OBSERVATION_0174_SIDE_CHANNEL_CONFIGURED')
            elif key in {'hooks','mcp_servers','plugins','apps','marketplaces'}:
                require(type(value) is dict and not value, 'OBSERVATION_0174_SIDE_CHANNEL_CONFIGURED')
            elif key == 'notify':
                require(type(value) is list and not value, 'OBSERVATION_0174_SIDE_CHANNEL_CONFIGURED')
            elif key == 'config_file':
                # An external agent configuration is not part of this held
                # profile_config object and cannot supply hidden extensions.
                raise ValueError('OBSERVATION_0174_EXTERNAL_CONFIG_UNQUALIFIED')
            if type(value) is dict:
                stack.append((value, key == 'features'))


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
# Successor schemas: each adds exactly `native_compatibility` to its historical population. Historical
# schemas keep their parsing (field population and effect) but are refused before any launch attempt.
_SUCCESSORS = {'implementaudit.or-owned-stdio-stage-a.v3': 'implementaudit.or-owned-stdio-stage-a.v2',
               'implementaudit.or-owned-stdio-stage-a.initial-v2': _INITIAL_STAGE,
               'implementaudit.or-owned-stdio-stage-a.named-initial-v2': _NAMED_INITIAL}


def _schema(grant):
    """(historical-equivalent schema, successor?) for a grant; unknown values map to themselves."""
    schema = grant.get('schema') if type(grant) is dict else None
    successor = type(schema) is str and schema in _SUCCESSORS
    return (_SUCCESSORS[schema] if successor else schema), successor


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
    raw = owner.read_regular(path, max_bytes=33954)
    require(_descriptor(raw) == {'bytes': 33954, 'sha256': '0b7f541fe8950cff7706a9fa7082fe5177700c5a92d8d5d4a019107dbcbbbedb'}, 'OR_STAGE_A_GUARD_READER_CHANGED')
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
    schema, successor = _schema(grant)
    initial = type(grant) is dict and schema in (_INITIAL_STAGE, _NAMED_INITIAL)
    if initial:
        fields.add('initial_guard_sha256')
    if successor:
        fields.add('native_compatibility')
    require(type(grant) is dict and set(grant) == fields
            and (initial or schema == 'implementaudit.or-owned-stdio-stage-a.v2')
            and grant['effect'] == ('ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION'
                                    if schema == _NAMED_INITIAL else 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION')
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
    if successor:
        # The consumed grammar needs the experimental surface and every notification it consumes.
        capabilities = grant['initialize'].get('capabilities')
        require(type(capabilities) is dict and capabilities.get('experimentalApi') is True
                and capabilities.get('optOutNotificationMethods', []) == [], 'OR_STAGE_A_RPC_SCOPE')


class OrStdioCustodyV1:
    """The one prospective-OR cleanup custody, published BEFORE spawn, worker start and observer install.

    state: ARMED -> ATTACHED -> STOP_REQUESTED -> RELEASED (monotonic; `transitions` keeps each entry time).
    spawn: NOT_ADMITTED -> MAY_HAVE_OCCURRED -> ATTACHED (kept apart from state: a stop can precede attach).
    The first stop seals launch admission; stop is idempotent and never needs close(). The finalizer is the
    launcher (standalone OR) or the health driver, which finalizes in its own bounded stdio step (an outside
    owner retires any inherited holder after the driver exits). RELEASED only when no stream release is pending
    and no producer pin is outstanding; a live worker releases its own stream on exit.
    """

    STATES = ('ARMED', 'ATTACHED', 'STOP_REQUESTED', 'RELEASED')
    FINALIZE_SECONDS = 2.0

    def __init__(self, deadline):
        self._lock = threading.RLock()
        self.deadline = deadline
        self.state, self.transitions = 'ARMED', [('ARMED', time.monotonic())]
        self.spawn, self.launch_sealed, self.finalizer = 'NOT_ADMITTED', False, 'LAUNCHER'
        self.stop_reasons, self.cleanup_errors = [], []
        self.body_failure = self.first_interrupt = None
        self.process = self.producer = self.loop = self.stdio = self.finalized = None
        self.pins_outstanding = []

    def _advance(self, state):
        if self.STATES.index(state) > self.STATES.index(self.state):
            self.state = state
            self.transitions.append((state, time.monotonic()))

    def delegate_finalization_v1(self, owner):
        with self._lock:
            require(owner in ('LAUNCHER', 'HEALTH_DRIVER') and self.state == 'ARMED'
                    and self.spawn == 'NOT_ADMITTED', 'OR_STAGE_A_CUSTODY_DELEGATION')
            self.finalizer = owner

    def admit_launch_v1(self):
        with self._lock:
            require(not self.launch_sealed and self.spawn == 'NOT_ADMITTED', 'OR_STAGE_A_CUSTODY_LAUNCH_SEALED')
            self.spawn, self.launch_sealed = 'MAY_HAVE_OCCURRED', True  # One launch per custody.

    def attach_v1(self, process):
        """Immediately on Popen's return; recorded even after a stop so the unwind still reaches it."""
        with self._lock:
            require(self.spawn == 'MAY_HAVE_OCCURRED' and self.process is None, 'OR_STAGE_A_CUSTODY_ATTACH')
            self.process, self.stdio = process, (process.stdin, process.stdout)
            process._or_custody_v1 = self  # Carried across the unchanged producer-factory signature.
            self.spawn = 'ATTACHED'
            self._advance('ATTACHED')
            return process

    def bind_v1(self, producer, loop):
        """The producer and its initialized loop, BEFORE either worker starts; refused once stop is requested."""
        with self._lock:
            require(self.state == 'ATTACHED' and self.loop is None and self.process is not None
                    and getattr(loop, 'process', None) is self.process, 'OR_STAGE_A_CUSTODY_BIND_REFUSED')
            self.producer, self.loop = producer, loop

    def request_stop_v1(self, reason):
        with self._lock:
            self.stop_reasons.append(reason)
            self.launch_sealed = True
            self._advance('STOP_REQUESTED')
            producer, loop = self.producer, self.loop
        interrupt = None
        for name, action in (('cancel', getattr(producer, 'cancel_now', None)),
                             ('loop_stop', getattr(loop, 'request_stop_v1', None))):
            if callable(action):  # Each step is attempted: an interrupt in cancel never skips the loop stop.
                try:
                    error = action()
                except BaseException as exc:
                    error = exc
                    if interrupt is None and not isinstance(exc, Exception):
                        interrupt = exc
                if isinstance(error, BaseException):
                    self.cleanup_errors.append(name + ':' + repr(error)[:300])
        if interrupt is not None:
            raise interrupt  # The first interrupt, by identity, after every step ran.

    def finalize_v1(self, deadline):
        """Idempotent bounded finalizer; the loop's own, else direct release when no worker ever existed."""
        with self._lock:
            if self.state == 'RELEASED':
                return self.finalized
            if self.state != 'STOP_REQUESTED':
                stop = True
            else:
                stop = False
        interrupt = None
        if stop:
            try:
                self.request_stop_v1('FINALIZE')
            except BaseException as exc:  # Recorded by the stop; the release below still runs, then it re-raises.
                interrupt = exc
        try:
            return self._release_v1(deadline)
        finally:
            if interrupt is not None:
                raise interrupt

    def _release_v1(self, deadline):
        loop, process = self.loop, self.process
        if loop is not None:
            evidence = dict(loop.finalize_v1(deadline), owner='LOOP')
        else:
            errors = []
            for stream in (self.stdio or ()):
                if stream is not None and not stream.closed:
                    try:
                        stream.close()
                    except (OSError, ValueError) as exc:
                        errors.append(repr(exc)[:200])
            still_open = [stream is not None and not stream.closed for stream in (self.stdio or ())]
            evidence = {'owner': 'NO_STDIO_OWNER' if process is not None else 'NOTHING_ATTACHED',
                        'eof_observed': False, 'eof_by_cutoff': False,
                        'release_pending': any(still_open),  # A failed close stays outstanding.
                        'release_errors': errors,
                        'read_end_open': bool(self.stdio and self.stdio[1] is not None and not self.stdio[1].closed),
                        'reader_started': False, 'writer_started': False}
        # A producer pin whose single close failed (e.g. in finish() during an unwind) is never retried: it is
        # reported with its close error and keeps custody from RELEASED.
        report = getattr(self.producer, 'outstanding_pins_v1', None)
        outstanding = []
        if callable(report):
            try:
                outstanding = list(report())
            except Exception as exc:
                outstanding = [{'pin': '?', 'close_error': {'type': type(exc).__name__,
                                                            'error': 'outstanding_pins_v1:' + repr(exc)[:200]}}]
        evidence['pins_outstanding'] = outstanding
        with self._lock:
            self.finalized, self.pins_outstanding = evidence, outstanding
            if not evidence.get('release_pending') and not outstanding:
                self._advance('RELEASED')
        return evidence

    def report_v1(self):
        with self._lock:
            loop, finalized = self.loop, self.finalized
        if finalized is not None and self.state == 'STOP_REQUESTED' and loop is not None:
            try:
                if not loop.eof_evidence_v1()['release_pending'] and not self.pins_outstanding:  # Released since.
                    with self._lock:
                        self._advance('RELEASED')
            except Exception as exc:
                self.cleanup_errors.append('report:' + repr(exc)[:200])
        start = self.transitions[0][1]
        return {'state': self.state, 'spawn': self.spawn, 'launch_sealed': self.launch_sealed,
                'finalizer': self.finalizer, 'transitions': [[s, round(t - start, 3)] for s, t in self.transitions],
                'stop_reasons': list(self.stop_reasons), 'cleanup_errors': list(self.cleanup_errors),
                'body_failure': self.body_failure, 'first_interrupt': self.first_interrupt,
                'pins_outstanding': list(self.pins_outstanding),
                'host_pid': getattr(self.process, 'pid', None), 'loop_bound': loop is not None}


def _unwind_v1(custody, producer, body, watchdog):
    """Every exit of the launcher context. Each step is attempted; returns the exception to raise, or None.

    The body's own exception wins when it is an interrupt (None returned: it keeps propagating). Otherwise the
    first cleanup interrupt wins by identity, then the first ordinary cleanup error; every other failure is
    recorded once in the custody report."""
    errors = []

    def step(action):
        try:
            action()
        except BaseException as exc:
            errors.append(exc)
            custody.cleanup_errors.append(repr(exc)[:300])

    # The producer bound in custody, even when the factory never returned it (an interrupt between bind and
    # return, e.g. during observer installation); else the one the factory returned without binding.
    bound = custody.producer if custody.producer is not None else producer

    def release_host():
        process, loop = custody.process, custody.loop
        if loop is None and bound is not None:  # A factory that returned without binding custody (as before).
            loop = getattr(bound, 'loop', None)
        if loop is not None:
            loop.close(time.monotonic() + 5)
        elif process is not None:
            if process.poll() is None:
                process.kill()
            process.wait(timeout=5)

    step(lambda: custody.request_stop_v1('LAUNCHER_UNWIND'))
    step(release_host)
    if bound is not None:
        step(bound.finish)  # Idempotent: pins already released are not released twice.
    if custody.finalizer == 'LAUNCHER':
        step(lambda: custody.finalize_v1(time.monotonic() + custody.FINALIZE_SECONDS))
    step(watchdog.cancel)
    if body is not None:
        custody.body_failure = repr(body)[:300]
    interrupts = [exc for exc in errors if not isinstance(exc, Exception)]
    if body is not None and not isinstance(body, Exception):
        custody.first_interrupt = custody.first_interrupt or repr(body)[:300]
        return None
    if interrupts:
        custody.first_interrupt = custody.first_interrupt or repr(interrupts[0])[:300]
        return interrupts[0]
    if body is None and errors:
        return errors[0]
    return None


@contextlib.contextmanager
def open_owned_or_stage_a_v1(owner, source, context, *, emit):
    """Yield an unadmitted producer and its actual startup facts while both pipes stay held."""
    require(OR_STAGE_A_GRANT_PIN is not None, 'OR_STAGE_A_GRANT_UNSELECTED')
    require(os.name == 'nt', 'OR_STAGE_A_REQUIRES_WINDOWS')
    with contextlib.ExitStack() as stack:
        grant_handle, raw = _held_pin(owner, stack, OR_STAGE_A_GRANT_PIN, 64 * 1024)
        grant = owner.decode_json(raw)
        _validate_scope(owner, context, grant)
        schema, successor = _schema(grant)
        # A historical grant keeps its parsing, but carries no selected compatibility: it is never a route
        # around current admission. Refused before any image hold, attempt marker or spawn.
        require(successor, 'OR_STAGE_A_COMPATIBILITY_REQUIRED')
        remaining = (grant['expires_at_ms'] - time.time_ns() // 1_000_000) / 1000
        require(remaining > 0, 'OR_STAGE_A_EXPIRED')
        end = time.monotonic() + min(remaining, grant['maximum_seconds'])
        operation_deadline = getattr(source, 'operation_deadline_v1', None)
        if type(operation_deadline) in (int, float):  # Only a monotonic instant; other sources carry none.
            end = min(end, operation_deadline)  # An outside owner's deadline (less its reserve) is never extended.
        binary = grant['binary']
        image_handle, _ = _held_pin(owner, stack, binary, 512 * 1024 * 1024, image=True)
        profile = Path(grant['profile'])
        # An explicit, owner-selected existing home (not necessarily the adjacent default): canonical,
        # nonaliased directory, safe physical chain, held exact config, explicit child CODEX_HOME and the
        # one-shot attempt marker are the guards; no home is created, selected or authenticated here.
        require(profile.is_absolute() and profile.resolve(strict=True) == profile and profile.is_dir(),
                'OR_STAGE_A_PROFILE_ALIAS')
        owner.safe_chain(profile)
        require(Path(grant['profile_config']['path']) == profile / 'config.toml', 'OR_STAGE_A_CONFIG_LOCATION')
        config_handle, config_raw = _held_pin(owner, stack, grant['profile_config'], 128 * 1024)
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
            if schema in (_INITIAL_STAGE, _NAMED_INITIAL):
                _check_initial(owner, context, grant)
                require(time.time_ns() // 1000000 < grant['expires_at_ms'], 'OR_STAGE_A_EXPIRED')
            else:
                require(owner.managed(context) == grant['expected_old'], 'OR_STAGE_A_PREIMAGE_ADVANCED')
            require(time.monotonic() < end, 'OR_STAGE_A_DEADLINE')
            return min(end, time.monotonic() + 30)

        check()
        # Cleanup custody is published BEFORE spawn; spawn and everything after it run inside the guard.
        custody = OrStdioCustodyV1(end)
        adopt = getattr(source, 'adopt_or_custody_v1', None)
        if callable(adopt):
            adopt(custody)  # The health driver finalizes in its own stdio step (delegation precedes spawn).
        producer = body = None

        def expire():
            # The grant bound requests custody stop itself, even while the caller is still inside its step.
            try:
                custody.request_stop_v1('GRANT_WATCHDOG')
            finally:
                process = custody.process
                if process is not None and process.poll() is None:
                    process.kill()

        watchdog = threading.Timer(max(0, end - time.monotonic()), expire)
        watchdog.daemon = True
        try:
            attempt = profile / ('.or-stage-a-start-' + grant['operation'])
            require(not attempt.exists(), 'OR_STAGE_A_ALREADY_ATTEMPTED')
            # Pure CSO admission of the held record, before attempt consumption and spawn. Every selected
            # successor descriptor gets the conservative config checks; origin is the exact release tag.
            admitted = _compatibility(source, binary, grant['native_compatibility'])
            observation_profile = admitted['observation_profile']
            _conservative_config(config_raw)
            current = dict(_tagged_release(binary, admitted['cli_version'], end),
                           cli_version=admitted['cli_version'],
                           compatibility_sha256=admitted['compatibility_sha256'])
            check()
            require(time.time_ns() // 1000000 < grant['expires_at_ms'], 'OR_STAGE_A_EXPIRED')
            with attempt.open('xb') as receipt:
                receipt.write((grant['operation'] + '\n').encode('ascii'))
                receipt.write(owner.canonical(current))
                receipt.flush()
                os.fsync(receipt.fileno())
            check()
            require(time.time_ns() // 1000000 < grant['expires_at_ms'], 'OR_STAGE_A_EXPIRED')
            watchdog.start()
            custody.admit_launch_v1()
            process = custody.attach_v1(subprocess.Popen(
                [binary['path'], 'app-server', '--listen', 'stdio://'], cwd=context['repo'], env=environment,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW))
            producer = source.own_live_stdio_process_v1(process, pins, emit=emit, observation_profile=observation_profile)
            require(producer.process_identity['image'] == binary['path'], 'OR_STAGE_A_LIVE_IMAGE_CHANGED')
            loop = producer.loop
            loop.call('initialize', grant['initialize'], check())
            loop.notify('initialized', {}, check())
            start = loop.call('thread/start', grant['thread_start'], check())
            thread = start['thread']['id']
            named = schema == _NAMED_INITIAL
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
        except BaseException as error:
            body = error
            raise
        finally:
            # Consumed on EVERY exit, standalone included. A raise here replaces the in-flight exception, so
            # it happens only when the body's own exception must not win (see _unwind_v1).
            pending = _unwind_v1(custody, producer, body, watchdog)
            if pending is not None:
                raise pending
