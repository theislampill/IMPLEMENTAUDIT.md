"""One separately authorized startup on the prospective OR owned connection."""

import ast
import base64
import contextlib
import contextvars
import hashlib
import json
import math
import os
from os import path as _os_path  # Bound at import: a caller substituting `os` keeps the path checks.
from pathlib import Path
import queue
import re
import stat
import subprocess
from subprocess import TimeoutExpired as _TimeoutExpired  # Kept when a caller substitutes the module.
import sys
import threading
import time
import types


OR_STAGE_A_GRANT_PIN = None
MAX_STAGE_A_SECONDS = 600
MAX_INSTALLATION_RECEIPT_BYTES = 64 * 1024
MAX_STARTUP_REQUIREMENTS_BYTES = 256 * 1024
# The model-free pre-server requirements read: its own bound, ending this reserve before the grant window's end,
# then a finite retirement grace (kill, exit and pipe EOF). That cleanup of the precheck child may complete just
# after the grant expiry; it is not a strict pre-expiry guarantee. The subsequent check() still refuses any regular
# server launch after expiry, and the watchdog and the outside owner are unchanged.
STARTUP_REQUIREMENTS_SECONDS = 20.0
STARTUP_REQUIREMENTS_RETIRE_SECONDS = 0.5  # Kill-and-reap reserve before the window end; cleanup may overrun it.
# Root overrides applied before any subcommand: hooks/plugins/apps disabled before startup, no notify program.
ROOT_OVERRIDES = ('--disable', 'hooks', '--disable', 'plugins', '--disable', 'apps', '-c', 'notify=[]')
# Same held image, cwd, CODEX_HOME and stripped environment; only the startup mode differs. No --listen/--stdio.
STARTUP_REQUIREMENTS_ARGUMENTS = ROOT_OVERRIDES + ('app-server', '--strict-config', '--print-startup-config')
APP_SERVER_ARGUMENTS = ROOT_OVERRIDES + ('app-server', '--strict-config', '--listen', 'stdio://')
CURRENT_CONFIG_CONTRACT = 'DG18-OWNED-STDIO-CONFIG-V2'
ATTEMPT_SCHEMA = 'implementaudit.or-owned-stdio-attempt.v2'
ADMISSION_SCHEMA = 'implementaudit.or-owned-stdio-admission.v1'
# Refusal stages AFTER the one-shot attempt marker (consumed, never retried, no thread created).
PRE_SERVER_POLICY_REFUSED = 'PRE_SERVER_POLICY_REFUSED'
PRE_THREAD_CONFIG_REFUSED = 'PRE_THREAD_CONFIG_REFUSED'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


class StageAAdmissionRefusal(ValueError):
    """A refusal after the attempt marker was written and before any thread exists.

    The operation is spent (`attempt_consumed`); the vendor image may already have run (the pre-server
    requirements read loads ordinary auth/policy), so this is never a zero-effect or retryable refusal."""

    attempt_consumed = True

    def __init__(self, stage, reason, observation=None):
        super().__init__(stage + ':' + reason)
        self.admission_stage, self.reason = stage, reason
        self.observation = observation


def _static_reason(text):
    """Only a static refusal code is ever retained; anything else (values, messages) is not copied."""
    return text if type(text) is str and re.fullmatch('[A-Z][A-Z0-9_]{0,95}', text) else 'UNCLASSIFIED'


def _strict_json(raw, reason):
    """UTF-8 JSON without duplicate keys, NaN/Infinity constants or non-finite (overflowing) numbers."""
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), reason)
        return result

    def finite(text):
        value = float(text)
        require(math.isfinite(value), reason)
        return value

    def constant(_name):
        raise ValueError(reason)
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_float=finite,
                          parse_constant=constant)
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise ValueError(reason) from exc


_RELEASE = r'[0-9]+[.][0-9]+[.][0-9]+'
_CURRENT_OWNERS = ('require_owned_stdio_release_v1', 'owned_stdio_observation_grammar_v1',
                   'require_owned_stdio_installation_receipt_v1', 'owned_stdio_startup_requirements_v2',
                   'owned_stdio_runtime_configuration_v2')


def _compatibility(source, binary, record):
    """The CSO's pure release admission; an absent owner or unexpected result refuses (no literal fallback).

    Every CSO function the current direct runtime checks use must exist before the attempt is consumed."""
    require(all(callable(getattr(source, name, None)) for name in _CURRENT_OWNERS),
            'OR_STAGE_A_COMPATIBILITY_OWNER_ABSENT')
    resolve, grammar = source.require_owned_stdio_release_v1, source.owned_stdio_observation_grammar_v1
    result = resolve(binary, record, purpose='startup')
    require(type(result) is dict and set(result) == {'cli_version', 'compatibility_sha256',
                                                     'observation_profile', 'config_contract'}
            and type(result['cli_version']) is str and re.fullmatch(_RELEASE, result['cli_version'])
            and type(result['compatibility_sha256']) is str
            and re.fullmatch('[0-9a-f]{64}', result['compatibility_sha256'])
            and result['config_contract'] == CURRENT_CONFIG_CONTRACT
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


def _held_image(owner, stack, binary):
    """Resolve the configured command to its FINAL executable (links/junctions followed, strict), hold exactly
    that file for the operation and measure the held bytes. Only this held final path is ever spawned."""
    require(type(binary) is dict and set(binary) == {'path', 'bytes', 'sha256'} and type(binary['path']) is str,
            'OR_STAGE_A_PIN_SHAPE')
    configured = Path(binary['path'])
    require(configured.is_absolute(), 'OR_STAGE_A_PIN_ALIAS')
    final = configured.resolve(strict=True)
    require(final.is_absolute() and final.is_file(), 'OR_STAGE_A_IMAGE_NOT_REGULAR')
    held = stack.enter_context(owner.PinnedFile(final, max_bytes=512 * 1024 * 1024))
    actual = {'bytes': final.stat().st_size, 'sha256': owner.native_held_image_sha256_v1(held)}
    require(actual == {key: binary[key] for key in ('bytes', 'sha256')}, 'OR_STAGE_A_PIN_CHANGED')
    return held, final, actual


def _held_installation_receipt(owner, stack, source, record, image):
    """Hold the exact installation receipt the selected record pins, for the whole operation.

    Bytes/sha256 equal the pin; strict JSON; the CSO's pure receipt validator binds it to the record's
    artifact; the measured held image equals that artifact. Never fetched, never created here."""
    origin = record.get('origin') if type(record) is dict else None
    pin = origin.get('receipt') if type(origin) is dict else None
    require(type(pin) is dict and set(pin) == {'path', 'bytes', 'sha256'} and type(pin['path']) is str
            and type(pin['bytes']) is int and 0 < pin['bytes'] <= MAX_INSTALLATION_RECEIPT_BYTES
            and type(pin['sha256']) is str, 'OR_STAGE_A_INSTALLATION_RECEIPT_PIN')
    path = Path(pin['path'])
    require(path.is_absolute() and str(path) == pin['path'], 'OR_STAGE_A_INSTALLATION_RECEIPT_ALIAS')
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise ValueError('OR_STAGE_A_INSTALLATION_RECEIPT_ABSENT') from exc
    require(resolved == path and path.is_file(), 'OR_STAGE_A_INSTALLATION_RECEIPT_ALIAS')
    held = stack.enter_context(owner.PinnedFile(path, max_bytes=MAX_INSTALLATION_RECEIPT_BYTES))
    raw = held.read()
    require(_descriptor(raw) == {'bytes': pin['bytes'], 'sha256': pin['sha256']},
            'OR_STAGE_A_INSTALLATION_RECEIPT_CHANGED')
    receipt = _strict_json(raw, 'OR_STAGE_A_INSTALLATION_RECEIPT_JSON')
    artifact = record['artifact']
    try:
        received = source.require_owned_stdio_installation_receipt_v1(artifact, receipt)
    except ValueError as exc:
        raise ValueError('OR_STAGE_A_INSTALLATION_RECEIPT_REFUSED:' + _static_reason(str(exc))) from exc
    require(received == artifact and all(type(image[key]) is type(artifact[key]) and image[key] == artifact[key]
                                         for key in ('bytes', 'sha256')),
            'OR_STAGE_A_IMAGE_DIFFERS_FROM_RECEIVED_ARTIFACT')
    return held, dict(pin)


def _kill_quietly(process):
    try:
        if process.poll() is None:
            process.kill()
    except OSError:
        pass


def _startup_requirements(source, image, cwd, environment, end, cli_version, track):
    """One bounded model-free `--print-startup-config` run of the held image; returns its CSO projection.

    Requires bounded stdout, exit 0 and observed retirement (exit plus pipe EOF/release) before regular startup.
    Raw stdout/stderr are never kept: only the CSO projection, the byte count and sha256 of stdout."""
    started = time.monotonic()
    limit = min(end - STARTUP_REQUIREMENTS_RETIRE_SECONDS, started + STARTUP_REQUIREMENTS_SECONDS)
    observation = {'stdout_bytes': 0, 'stdout_sha256': None, 'exit_code': None, 'timed_out': False,
                   'output_bound_exceeded': False, 'retired': False, 'elapsed_ms': None}

    def refuse(reason):
        observation['elapsed_ms'] = round((time.monotonic() - started) * 1000)
        raise StageAAdmissionRefusal(PRE_SERVER_POLICY_REFUSED, reason, dict(observation))
    if limit <= started:
        refuse('OR_STAGE_A_STARTUP_REQUIREMENTS_DEADLINE')
    process = subprocess.Popen([str(image), *STARTUP_REQUIREMENTS_ARGUMENTS], cwd=cwd, env=environment,
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    track(process)
    chunks, state = [], {'bytes': 0, 'eof': False, 'over': False, 'error': None}
    stream = process.stdout

    def drain():
        try:
            while True:
                chunk = stream.read1(65536) if hasattr(stream, 'read1') else stream.read(65536)
                if not chunk:
                    state['eof'] = True
                    return
                state['bytes'] += len(chunk)
                if state['bytes'] > MAX_STARTUP_REQUIREMENTS_BYTES:
                    state['over'] = True
                    return
                chunks.append(chunk)
        except (OSError, ValueError) as exc:
            state['error'] = type(exc).__name__
    reader = threading.Thread(target=drain, daemon=True, name='startup-requirements-reader')
    try:
        reader.start()
        reader.join(max(0.0, limit - time.monotonic()))
        observation['timed_out'] = reader.is_alive()
        if observation['timed_out'] or state['over']:
            _kill_quietly(process)
        grace = time.monotonic() + STARTUP_REQUIREMENTS_RETIRE_SECONDS
        try:
            code = process.wait(timeout=max(0.0, grace - time.monotonic()))
        except _TimeoutExpired:
            _kill_quietly(process)
            try:
                code = process.wait(timeout=max(0.05, grace - time.monotonic()))
            except _TimeoutExpired:
                code = None
        reader.join(max(0.0, grace - time.monotonic()))
        if not reader.is_alive():  # The reader no longer uses the read end: release it here.
            stream.close()
        observation.update(exit_code=code, retired=code is not None and not reader.is_alive() and stream.closed,
                           output_bound_exceeded=state['over'], stdout_bytes=state['bytes'])
    finally:
        _kill_quietly(process)  # Never left running on any exit of this step.
    raw = b''.join(chunks)
    observation['stdout_sha256'] = hashlib.sha256(raw).hexdigest() if not state['over'] else None
    if observation['timed_out']:
        refuse('OR_STAGE_A_STARTUP_REQUIREMENTS_TIMEOUT')
    if state['over']:
        refuse('OR_STAGE_A_STARTUP_REQUIREMENTS_OUTPUT_BOUND')
    if not observation['retired']:
        refuse('OR_STAGE_A_STARTUP_REQUIREMENTS_NOT_RETIRED')
    if code != 0:
        refuse('OR_STAGE_A_STARTUP_REQUIREMENTS_EXIT')
    if state['error'] is not None or not state['eof']:
        refuse('OR_STAGE_A_STARTUP_REQUIREMENTS_READ')
    if not raw:
        refuse('OR_STAGE_A_STARTUP_REQUIREMENTS_EMPTY')
    try:
        document = _strict_json(raw, 'OR_STAGE_A_STARTUP_REQUIREMENTS_JSON')
    except ValueError:
        refuse('OR_STAGE_A_STARTUP_REQUIREMENTS_JSON')
    try:
        projection = source.owned_stdio_startup_requirements_v2(document, cli_version)
    except ValueError as exc:
        refuse(_static_reason(str(exc)))
    observation['elapsed_ms'] = round((time.monotonic() - started) * 1000)
    return dict(observation, requirements=projection)


# A not-yet-created rollout path component: plain names only (no trailing dot/space, stream, device or wildcard form).
_SOURCE_PART = re.compile('[A-Za-z0-9][A-Za-z0-9._-]{0,254}(?<![.])')


def stage_a_source_path_v1(owner, profile, source_path, thread_id, *, require_materialized=False):
    """The rollout source namespace: the file's byte size when it exists, None when not yet materialized.

    Exists: a regular, singly-linked, non-reparse file that strictly resolves to itself, in a directory that passes
    owner.safe_chain (the file is never opened: the live host holds it for writing). Absent (Codex
    0.175.0 defers creation past thread/start): its lexically normal path, and the deepest existing ancestor (inside
    `sessions`, or the home itself while `sessions` is absent) is a non-reparse directory that strictly resolves to
    itself and passes the same owner.safe_chain. Any other shape, alias or reparse is OR_STAGE_A_SOURCE_NAMESPACE."""
    reason = 'OR_STAGE_A_SOURCE_NAMESPACE'
    profile = Path(profile)
    sessions, path = profile / 'sessions', Path(source_path)
    require(type(source_path) is str and type(thread_id) is str and thread_id and path.is_absolute()
            and '..' not in path.parts and _os_path.normpath(str(path)) == str(path)
            and path.is_relative_to(sessions) and path != sessions
            and path.name.endswith('-' + thread_id + '.jsonl'), reason)

    def plain(info, kind):
        return kind(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400
    try:
        if _os_path.lexists(path):
            info = path.lstat()
            require(plain(info, stat.S_ISREG) and info.st_nlink == 1 and path.resolve(strict=True) == path, reason)
            # The live host holds its rollout open for writing; opening the file itself here is a sharing
            # violation (WinError 32, observed on 0.175.0, operation dg18-stagea-diag-20261209-3). The file is
            # checked by metadata only; the chain is proven through its directory.
            owner.safe_chain(path.parent)
            return info.st_size  # The one validated lstat: never a second, unchecked lookup of the name.
        require(not require_materialized, 'OR_STAGE_A_SOURCE_NOT_MATERIALIZED')
        ancestor = path
        while not _os_path.lexists(ancestor):
            require(_SOURCE_PART.fullmatch(ancestor.name) is not None and ancestor != profile, reason)
            ancestor = ancestor.parent
        require((ancestor.is_relative_to(sessions) or ancestor == profile and not _os_path.lexists(sessions))
                and plain(ancestor.lstat(), stat.S_ISDIR) and ancestor.resolve(strict=True) == ancestor, reason)
    except OSError as exc:
        raise ValueError(reason) from exc
    owner.safe_chain(ancestor)
    return None


def _admission_path(profile, operation):
    return profile / ('.or-stage-a-admission-' + operation + '.json')


def _write_admission(owner, path, record):
    """The separate identity-bound admission sidecar; written once ('xb'), fsynced. Never the sealed capture."""
    raw = owner.canonical(record) + b'\n'
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return _descriptor(raw)


_INITIAL_STAGE = 'implementaudit.or-owned-stdio-stage-a.initial-v1'


_NAMED_INITIAL = 'implementaudit.or-owned-stdio-stage-a.named-initial-v1'
# The managed (pointer/marker) route with the named-initial route's naming steps. Successor-only: no historical
# named managed form exists, so it is its own equivalent; population, guards and wire are v3's plus the naming.
_NAMED_MANAGED = 'implementaudit.or-owned-stdio-stage-a.named-v3'
_NAMED = (_NAMED_INITIAL, _NAMED_MANAGED)
# Successor schemas: each adds exactly `native_compatibility` to its historical population. Historical
# schemas keep their parsing (field population and effect) but are refused before any launch attempt.
_SUCCESSORS = {'implementaudit.or-owned-stdio-stage-a.v3': 'implementaudit.or-owned-stdio-stage-a.v2',
               'implementaudit.or-owned-stdio-stage-a.initial-v2': _INITIAL_STAGE,
               'implementaudit.or-owned-stdio-stage-a.named-initial-v2': _NAMED_INITIAL,
               _NAMED_MANAGED: _NAMED_MANAGED}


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
    path = Path(owner.__file__).absolute().with_name('read-canonical-pair.py')
    raw = owner.read_regular(path, max_bytes=31958)
    require(_descriptor(raw) == {'bytes': 31958, 'sha256': 'e3ad048dfb6b128800edc62ba9cd8c41fa9d5fe1bd8d917f9fb82c6fc9f8be70'}, 'OR_STAGE_A_GUARD_READER_CHANGED')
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


# The typed pre-pointer guard read runs in ONE persistent claim-only child per operation. The claim's projection
# helper refuses when the CALLING process's peak working set exceeds the frozen memory bound; the launcher's own
# process (the health driver, with the producer modules loaded) can exceed it, the claim-only child does not. The
# gate is unchanged and is evaluated by the process that performs the read. Only this read moves; every comparison
# over its result, the authority reads and the profile check stay in this process.
INITIAL_GUARD_READ_SECONDS = 60.0  # Per read; also never past the grant window (see _InitialGuardReaderV1).
INITIAL_GUARD_REPLY_BYTES = 1024 * 1024  # One reply line, newline included.
INITIAL_GUARD_RETIRE_SECONDS = 2.0  # stdin EOF, then wait; killed if still alive.
_GUARD_REPLY_ERROR_TEXT = 2000
_GUARD_POPEN, _GUARD_PIPE, _GUARD_DEVNULL = subprocess.Popen, subprocess.PIPE, subprocess.DEVNULL  # Import-bound.
_GUARD_NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
_GUARD_CHILD_CODE = r'''
import base64, hashlib, importlib.util, re, sys
sys.dont_write_bytecode = True
out, requests = sys.stdout.buffer, sys.stdin.buffer
sys.stdout = sys.stderr  # Only reply() writes the protocol stream.


def reply(line):
    out.write(line + b'\n')
    out.flush()


def failure(number, exc):
    rotation = any(kind.__name__ == 'RotationError' for kind in type(exc).__mro__)
    text = str(exc)[:2000].encode('utf-8', 'replace')
    reply(b'ERR ' + number + (b' R ' if rotation else b' X ')
          + type(exc).__name__.encode('ascii', 'replace')[:100] + b' ' + base64.b64encode(text))


class ClaimBytesChanged(Exception):
    """Not a claim refusal: the bytes this process read are not the parent's pinned claim bytes."""


try:
    path, controller, pinned = sys.argv[1], sys.argv[2], sys.argv[3]
    with open(path, 'rb') as stream:
        raw = stream.read()
    if hashlib.sha256(raw).hexdigest() != pinned:  # Checked before compile: other bytes never execute.
        raise ClaimBytesChanged('claim bytes read differ from the pinned sha256')
    spec = importlib.util.spec_from_file_location('_stage_a_guard_reader_claim', path)
    claim = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = claim
    exec(compile(raw, path, 'exec'), claim.__dict__)
    context, setup = claim.discover(controller), None
except Exception as exc:
    setup = exc
while True:
    request = re.fullmatch(rb'R ([1-9][0-9]{0,17})\n', requests.readline())
    if request is None:
        break
    number = request.group(1)  # Echoed in the one reply to this request.
    if setup is not None:
        failure(number, setup)
        continue
    try:
        snapshot = claim.resolve_pre_pointer_guards(context)
        reply(b'OK ' + number + b' ' + base64.b64encode(claim.canonical(snapshot)))
    except Exception as exc:
        failure(number, exc)
'''
_ACTIVE_GUARD_READER = contextvars.ContextVar('or_stage_a_initial_guard_reader', default=None)


@contextlib.contextmanager
def _guard_reader_bound(reader):
    """Binds the operation's reader around a call that may reach _check_initial; nothing else selects it."""
    token = _ACTIVE_GUARD_READER.set(reader)
    try:
        yield
    finally:
        _ACTIVE_GUARD_READER.reset(token)


class _InitialGuardReaderV1:
    """One lazily started, bounded claim-only guard-reader child for one launcher operation.

    Started at the first read only (never once its window has expired), after the claim file it loads (the owner's
    own `__file__`) is held and equals the grant's claim producer pin; the child refuses bytes whose sha256 differs
    from the held pin's. One numbered request line `R <n>`, one reply line echoing `<n>`. Any timeout, EOF,
    malformed, stale, unrequested or oversize reply, or exit kills it and refuses `OR_STAGE_A_INITIAL_GUARD_READER`;
    it is never restarted. close() (stdin EOF, bounded wait, kill, bounded drain join) is registered on the
    launcher's ExitStack BEFORE the spawn; the watchdog also kills it. It is never the host process and never enters
    the custody record. `deadline` is an outside owner's monotonic deadline, bounding reads from the first."""

    def __init__(self, owner, context, grant, stack, deadline=None):
        self.owner, self.context, self.grant, self.stack = owner, context, grant, stack
        self.process, self.end, self.reads, self.failed = None, deadline, 0, False
        self._lines, self._registered, self._drain_thread = queue.Queue(), False, None

    def record(self):
        return {'spawned': self.process is not None, 'reads': self.reads}

    def _window(self):
        remaining = (self.grant['expires_at_ms'] - time.time_ns() // 1_000_000) / 1000
        if self.end is not None:
            remaining = min(remaining, self.end - time.monotonic())
        return min(INITIAL_GUARD_READ_SECONDS, remaining)

    def _refuse(self):
        self.failed = True
        if self.process is not None:
            _kill_quietly(self.process)  # A failed reader is not asked to exit: it is killed, then reaped.
        self.close()
        raise ValueError('OR_STAGE_A_INITIAL_GUARD_READER')

    def _start(self):
        peers = self.grant.get('producer_pins')
        pin = peers.get('claim') if type(peers) is dict else None
        claim = Path(self.owner.__file__).absolute()
        require(type(pin) is dict and type(pin.get('path')) is str and Path(pin['path']) == claim,
                'OR_STAGE_A_DEPENDENCY_LOCATION')
        _, raw = _held_pin(self.owner, self.stack, pin, 512 * 1024)  # Held for the operation; exact pinned bytes.
        pinned = hashlib.sha256(raw).hexdigest()  # The child executes only bytes with this digest.
        isolate = getattr(self.owner, 'git_environment', None)
        require(callable(isolate), 'OR_STAGE_A_INITIAL_GUARD_READER')
        environment = {key: value for key, value in os.environ.items()
                       if key.casefold() in {'systemroot', 'windir', 'systemdrive', 'comspec', 'temp', 'tmp'}}
        for key, value in isolate().items():  # The claim's own Git-isolating child environment wins.
            environment = {k: v for k, v in environment.items() if k.casefold() != key.casefold()}
            environment[key] = value
        if not self._registered:
            self.stack.callback(self.close)  # Before the spawn: every exit of the launcher reaches it.
            self._registered = True
        self.process = _GUARD_POPEN(
            [sys.executable, '-I', '-B', '-c', _GUARD_CHILD_CODE, str(claim), self.context['controller'], pinned],
            cwd=str(self.context['repo']), env=environment, stdin=_GUARD_PIPE, stdout=_GUARD_PIPE,
            stderr=_GUARD_DEVNULL, creationflags=_GUARD_NO_WINDOW)
        self._drain_thread = threading.Thread(target=self._drain, args=(self.process.stdout,), daemon=True,
                                              name='initial-guard-reader')
        self._drain_thread.start()

    def _drain(self, stream):
        try:
            while True:
                line = stream.readline(INITIAL_GUARD_REPLY_BYTES + 1)
                self._lines.put(line)
                if not line.endswith(b'\n'):
                    return
        except (OSError, ValueError):
            self._lines.put(b'')

    def read(self, owner, context):
        if self.failed:
            raise ValueError('OR_STAGE_A_INITIAL_GUARD_READER')
        require(owner is self.owner and context is self.context, 'OR_STAGE_A_INITIAL_GUARD_READER')
        # ONE absolute deadline per read, fixed before any spawn or write: an expired window spawns nothing, and the
        # spawn, request write and flush are inside the bound, never added on top of it.
        bound = self._window()
        deadline = time.monotonic() + bound
        if bound <= 0:
            self._refuse()
        if self.process is None:
            self._start()
        if not self._lines.empty():
            self._refuse()  # A line nobody requested is never taken as a later request's reply.
        self.reads += 1
        number = b'%d' % self.reads  # Strictly increasing; the reply must echo it.
        try:
            self.process.stdin.write(b'R ' + number + b'\n')
            self.process.stdin.flush()
            line = self._lines.get(timeout=max(0.0, deadline - time.monotonic()))
        except (OSError, ValueError, queue.Empty):
            self._refuse()
        if not line.endswith(b'\n') or len(line) > INITIAL_GUARD_REPLY_BYTES:
            self._refuse()
        fields = line[:-1].split(b' ')
        snapshot = failure = None
        try:
            if fields[0] == b'OK' and len(fields) == 3 and fields[1] == number:
                snapshot = _strict_json(base64.b64decode(fields[2], validate=True), 'OR_STAGE_A_INITIAL_GUARD_READER')
                require(type(snapshot) is dict, 'OR_STAGE_A_INITIAL_GUARD_READER')
            elif (fields[0] == b'ERR' and len(fields) == 5 and fields[1] == number and fields[2] in (b'R', b'X')
                  and re.fullmatch(b'[A-Za-z_][A-Za-z0-9_]{0,99}', fields[3])):
                name, text = fields[3].decode('ascii'), base64.b64decode(fields[4], validate=True).decode('utf-8')
                require(len(text) <= _GUARD_REPLY_ERROR_TEXT, 'OR_STAGE_A_INITIAL_GUARD_READER')
                # Not a claim refusal (X): the reader itself is not trusted further.
                require(fields[2] == b'R', 'OR_STAGE_A_INITIAL_GUARD_READER')
                failure = name, text
            else:
                raise ValueError('OR_STAGE_A_INITIAL_GUARD_READER')
        except (ValueError, UnicodeDecodeError):
            self._refuse()
        if failure is not None:
            name, text = failure
            base = getattr(owner, 'RotationError', None)
            require(isinstance(base, type) and issubclass(base, Exception), 'OR_STAGE_A_INITIAL_GUARD_READER')
            kind = getattr(owner, name, None)
            kind = kind if isinstance(kind, type) and issubclass(kind, base) else base
            try:
                error = kind(text)
            except Exception:
                error = base(text)
            if type(error) is not base and str(error) != text:
                error = base(text)
            raise error  # The claim's refusal, its class name and message as the in-process read raised it.
        previous = snapshot.get('predecessor') if type(snapshot) is dict else None
        if not (type(previous) is dict and all(key in previous and previous[key] == context[key]
                                               for key in ('controller', 'claim_id', 'run_root_identity'))):
            self._refuse()  # Bound to the parent's context identity on every reply.
        return snapshot

    def close(self):
        process = self.process
        if process is None:
            return
        try:
            if process.stdin is not None and not process.stdin.closed:
                process.stdin.close()
        except (OSError, ValueError):
            pass
        try:
            process.wait(timeout=INITIAL_GUARD_RETIRE_SECONDS)
        except _TimeoutExpired:
            _kill_quietly(process)
            try:
                process.wait(timeout=INITIAL_GUARD_RETIRE_SECONDS)
            except _TimeoutExpired:
                pass
        finally:
            _kill_quietly(process)
            # A descendant may still hold the pipe's write end, leaving the drain blocked in readline() while it
            # holds the reader lock: join it with a bound and close stdout only once it has finished, so this
            # close never waits on that lock.
            drain = self._drain_thread
            if drain is not None:
                drain.join(INITIAL_GUARD_RETIRE_SECONDS)
            if drain is None or not drain.is_alive():
                try:
                    process.stdout.close()
                except (OSError, ValueError):
                    pass


def _initial_guard_snapshot(owner, context):
    """The typed pre-pointer read: through the operation's guard-reader child whenever one is bound (always inside
    open_owned_or_stage_a_v1). Unbound, only a non-module owner object (a direct unit-test stub of _check_initial)
    reads in process; the real claim owner is always a module and is refused."""
    reader = _ACTIVE_GUARD_READER.get()
    if reader is not None:
        return reader.read(owner, context)
    require(not isinstance(owner, types.ModuleType), 'OR_STAGE_A_INITIAL_GUARD_READER')
    return owner.resolve_pre_pointer_guards(context)


def _check_initial(owner, context, grant):
    """No fallback from a managed root. Bind the entire typed pre-pointer read."""
    old = grant['expected_old']
    require(type(old) is dict and set(old) == {'controller', 'pointer', 'marker', 'invalidation'}
            and old['pointer'] is None and old['marker'] is None
            and old['controller'] == context['controller_oid']
            and owner.authorities(context) == old, 'OR_STAGE_A_INITIAL_AUTHORITY_CHANGED')
    snapshot = _initial_guard_snapshot(owner, context)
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
            and (initial or schema in ('implementaudit.or-owned-stdio-stage-a.v2', _NAMED_MANAGED))
            and grant['effect'] == ('ONE_NAMED_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION'
                                    if schema in _NAMED else 'ONE_OR_STARTUP_WITHOUT_MODEL_OR_ROTATION')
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
        operation_deadline = getattr(source, 'operation_deadline_v1', None)
        if type(operation_deadline) not in (int, float):  # Only a monotonic instant; other sources carry none.
            operation_deadline = None
        # The operation's one guard-reader child (initial schemas only; started lazily at the first read). The
        # outside owner's deadline bounds it from the first read, before `end` exists.
        reader = _InitialGuardReaderV1(owner, context, grant, stack, operation_deadline)
        with _guard_reader_bound(reader):
            _validate_scope(owner, context, grant)
        schema, successor = _schema(grant)
        # A historical grant keeps its parsing, but carries no selected compatibility: it is never a route
        # around current admission. Refused before any image hold, attempt marker or spawn.
        require(successor, 'OR_STAGE_A_COMPATIBILITY_REQUIRED')
        remaining = (grant['expires_at_ms'] - time.time_ns() // 1_000_000) / 1000
        require(remaining > 0, 'OR_STAGE_A_EXPIRED')
        end = time.monotonic() + min(remaining, grant['maximum_seconds'])
        if operation_deadline is not None:
            end = min(end, operation_deadline)  # An outside owner's deadline (less its reserve) is never extended.
        reader.end = end
        binary = grant['binary']
        # The ordinary command resolved to its final executable; that held file is measured and spawned.
        image_handle, image, image_actual = _held_image(owner, stack, binary)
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
                with _guard_reader_bound(reader):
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
        prechecks = []  # The pre-server requirements process, killed by the watchdog like the regular host.

        def expire():
            # The grant bound requests custody stop itself, even while the caller is still inside its step.
            try:
                custody.request_stop_v1('GRANT_WATCHDOG')
            finally:
                for process in (reader.process, custody.process, *prechecks):
                    try:  # Each independently: a failure killing one never skips the others.
                        if process is not None and process.poll() is None:
                            process.kill()
                    except Exception:
                        pass

        watchdog = threading.Timer(max(0, end - time.monotonic()), expire)
        watchdog.daemon = True
        admission, admission_path, admission_written = None, _admission_path(profile, grant['operation']), False

        def record_admission(stage, reason=None, loop=None, facts=None):
            """The one admission sidecar for a consumed attempt: stage, both argv, projections, bindings."""
            nonlocal admission_written
            value = dict(admission, stage=stage, refusal=reason,
                         host_process=None if producer is None else producer.process_identity,
                         initial_guard_reader=reader.record())
            if facts is not None:
                value.update(thread_id=facts['thread_id'], wire_prefix_sha256=facts['wire_prefix_sha256'],
                             wire_prefix_bytes=facts['wire_prefix_bytes'],
                             source_materialized_at_startup=facts['source_materialized_at_startup'])
            elif loop is not None:
                with loop._state_lock:
                    value.update(wire_prefix_sha256=loop._wire.hexdigest(), wire_prefix_bytes=loop._wire_bytes)
            admission_written = True
            return _write_admission(owner, admission_path, value)

        try:
            attempt = profile / ('.or-stage-a-start-' + grant['operation'])
            require(not attempt.exists() and not admission_path.exists(), 'OR_STAGE_A_ALREADY_ATTEMPTED')
            # Pure CSO selection of the held v2 record, then the HELD installation receipt it pins, both before
            # attempt consumption and spawn. No network read of any kind; the conservative config checks remain.
            record = grant['native_compatibility']
            admitted = _compatibility(source, binary, record)
            observation_profile = admitted['observation_profile']
            receipt_handle, receipt_pin = _held_installation_receipt(owner, stack, source, record, image_actual)
            handles.append(receipt_handle)
            _conservative_config(config_raw)
            cwd = grant['thread_start']['cwd']
            argv = {'startup_requirements': [str(image), *STARTUP_REQUIREMENTS_ARGUMENTS],
                    'app_server': [str(image), *APP_SERVER_ARGUMENTS]}
            image_record = dict(image_actual, path=str(image), configured_path=binary['path'])
            current = {'schema': ATTEMPT_SCHEMA, 'cli_version': admitted['cli_version'],
                       'compatibility_sha256': admitted['compatibility_sha256'], 'image': image_record,
                       'installation_receipt': receipt_pin, 'argv': argv, 'observed_ns': time.time_ns()}
            check()
            require(time.time_ns() // 1000000 < grant['expires_at_ms'], 'OR_STAGE_A_EXPIRED')
            # The one-shot attempt is consumed HERE, before the vendor image runs at all (the pre-server
            # requirements read below already executes it). Every later refusal is a spent, unretried attempt.
            with attempt.open('xb') as receipt:
                receipt.write((grant['operation'] + '\n').encode('ascii'))
                receipt.write(owner.canonical(current))
                receipt.flush()
                os.fsync(receipt.fileno())
            marker = _descriptor(attempt.read_bytes())
            admission = {'schema': ADMISSION_SCHEMA, 'operation': grant['operation'],
                         'grant_sha256': OR_STAGE_A_GRANT_PIN.get('sha256'),'cli_version': admitted['cli_version'],
                         'selection_sha256': admitted['compatibility_sha256'], 'image': image_record,
                         'installation_receipt': receipt_pin, 'attempt_receipt': dict(marker, path=str(attempt)),
                         'cwd': cwd, 'codex_home': str(profile), 'argv': argv, 'startup_requirements': None,
                         'runtime_configuration': None, 'thread_id': None, 'authority_ceiling': 'NONE'}
            check()
            require(time.time_ns() // 1000000 < grant['expires_at_ms'], 'OR_STAGE_A_EXPIRED')
            watchdog.start()
            # Pre-server managed-policy check: same held image/cwd/CODEX_HOME/environment, model-free, inside this
            # operation's deadline; retired before regular startup. A refusal here never spawns the app-server.
            try:
                admission['startup_requirements'] = _startup_requirements(
                    source, image, context['repo'], environment, end, admitted['cli_version'], prechecks.append)
            except StageAAdmissionRefusal as refusal:
                admission['startup_requirements'] = refusal.observation
                raise
            check()
            custody.admit_launch_v1()
            process = custody.attach_v1(subprocess.Popen(
                argv['app_server'], cwd=context['repo'], env=environment,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW))
            producer = source.own_live_stdio_process_v1(process, pins, emit=emit, observation_profile=observation_profile)
            require(producer.process_identity['image'] == str(image), 'OR_STAGE_A_LIVE_IMAGE_CHANGED')
            loop = producer.loop
            # One guard check bounds the whole handshake. The real host emits its startup notifications
            # (observed: remoteControl/status/changed, account/updated) on its own clock after the initialize
            # reply; a multi-second guard read between the reply and 'initialized' let them arrive before the
            # client had notified, which the source owner rightly refuses (operation dg18-stagea-diag-20261209-1).
            handshake = check()
            loop.call('initialize', grant['initialize'], handshake)
            loop.notify('initialized', {}, handshake)
            # Effective configuration for the EXACT thread/start cwd, through the same sole reader and ledger,
            # before any thread exists. Its projection is required before thread/start is sent.
            try:
                configuration = loop.call('config/read', {'cwd': cwd, 'includeLayers': True}, check())
            except Exception as exc:
                # The sole reader's first recorded failure is the ledger's own refusal of the reply (a static
                # code); a later disconnect reason never replaces it. Nothing else of the reply is retained.
                first = getattr(loop, '_failure', None)
                reason = _static_reason(str(first)) if isinstance(first, ValueError) else 'UNCLASSIFIED'
                if reason == 'UNCLASSIFIED':
                    reason = _static_reason(getattr(loop.ledger, '_failure', None))
                raise StageAAdmissionRefusal(PRE_THREAD_CONFIG_REFUSED, reason if reason != 'UNCLASSIFIED'
                                             else 'OR_STAGE_A_CONFIG_READ_FAILED') from exc
            try:
                admission['runtime_configuration'] = source.owned_stdio_runtime_configuration_v2(configuration, cwd)
            except ValueError as exc:
                raise StageAAdmissionRefusal(PRE_THREAD_CONFIG_REFUSED, _static_reason(str(exc))) from exc
            require(grant['thread_start']['cwd'] == cwd, 'OR_STAGE_A_RPC_SCOPE')
            start = loop.call('thread/start', grant['thread_start'], check())
            thread = start['thread']['id']
            named = schema in _NAMED  # named-initial-v2 or named-v3; never v3/v2 (unnamed).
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
            # 0.175.0 reports the rollout path at thread/start but has not yet created the file.
            size = stage_a_source_path_v1(owner, profile, facts['source_path'], facts['thread_id'])
            facts = dict(facts, source_materialized_at_startup=size is not None)
            check()
            producer.check()
            record_admission('ADMITTED', facts=facts)
            yield producer, facts
        except BaseException as error:
            body = error
            if admission is not None and not admission_written:
                # A consumed attempt that ended before admission completed: its stage, never a raw message.
                stage = getattr(error, 'admission_stage', None) or 'FAILED_AFTER_ATTEMPT'
                reason = getattr(error, 'reason', None) if stage != 'FAILED_AFTER_ATTEMPT' else type(error).__name__
                try:
                    record_admission(stage, _static_reason(reason) if stage != 'FAILED_AFTER_ATTEMPT' else reason,
                                     loop=getattr(producer, 'loop', None))
                except Exception as exc:  # Never replaces the body's exception; the readback reports absence.
                    custody.cleanup_errors.append('admission_sidecar:' + type(exc).__name__)
            raise
        finally:
            # Consumed on EVERY exit, standalone included. A raise here replaces the in-flight exception, so
            # it happens only when the body's own exception must not win (see _unwind_v1).
            pending = _unwind_v1(custody, producer, body, watchdog)
            if pending is not None:
                raise pending
