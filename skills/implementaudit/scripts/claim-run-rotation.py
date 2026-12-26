#!/usr/bin/env python3
"""Private implementation of claim-run's canonical-generation authority.

The public owner is claim-run.sh. This companion owns its ref, epoch, receipt,
and migration operations; the projection helper has no such authority. A private
module boundary is not authentication against arbitrary same-principal code.
"""
from __future__ import annotations

import argparse
import contextlib
import contextvars
import copy
import errno
import functools
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import threading
import types

def _claim_load_identity_v1(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _claim_load_cross_api_identity_v1(info):
    # Same qualified path/descriptor distinction as the public shell capture.
    # Preserve ctime in each same-API comparison; never erase a mutation check.
    if (os.name == 'nt' and sys.platform == 'win32'
            and sys.implementation.name == 'cpython'
            and sys.version_info[:2] >= (3, 12)):
        birthtime = getattr(info, 'st_birthtime_ns', None)
        attributes = getattr(info, 'st_file_attributes', None)
        if type(birthtime) is not int or type(attributes) is not int:
            raise ImportError('Windows load identity metadata is unavailable')
        return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
                info.st_size, info.st_mtime_ns, birthtime, attributes)
    return _claim_load_identity_v1(info)


def _claim_load_capture_unchanged_v1(before, opened, after, current):
    return (_claim_load_identity_v1(before) == _claim_load_identity_v1(current)
            and _claim_load_identity_v1(opened) == _claim_load_identity_v1(after)
            and _claim_load_cross_api_identity_v1(before)
                == _claim_load_cross_api_identity_v1(opened)
                == _claim_load_cross_api_identity_v1(after)
                == _claim_load_cross_api_identity_v1(current))


# Bind the load snapshot to the actual executing module code, before any owner
# read. A newly sampled disk hash alone must never relabel an older instance.
def _capture_claim_load_identity_v1(executing_code):
    path = Path(__file__).absolute()
    before = os.lstat(path)
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or getattr(before, 'st_file_attributes', 0) & 0x400):
        raise ImportError('executing claim code has no ordinary physical source')
    flags = (os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
             | getattr(os, 'O_NONBLOCK', 0))
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        opened = os.fstat(stream.fileno())
        if _claim_load_cross_api_identity_v1(opened) != _claim_load_cross_api_identity_v1(before):
            raise ImportError('executing claim code source changed before load binding')
        raw = stream.read(512 * 1024 + 1)
        after = os.fstat(stream.fileno())
    current = os.lstat(path)
    if (not _claim_load_capture_unchanged_v1(before, opened, after, current) or len(raw) != before.st_size
            or len(raw) > 512 * 1024):
        raise ImportError('executing claim code source changed during load binding')
    compiled = compile(raw, executing_code.co_filename, 'exec', dont_inherit=True,
                       optimize=sys.flags.optimize)
    if compiled != executing_code:
        raise ImportError('executing claim code differs from the physical load snapshot')
    return (str(path), len(raw), hashlib.sha256(raw).hexdigest())


try:
    _CLAIM_LOAD_IDENTITY_V1 = _capture_claim_load_identity_v1(sys._getframe().f_code)
except (ImportError, OSError) as exc:
    if __name__ != '__main__':
        raise
    # A traceback can reopen the replaced source path while rendering lines.
    # The public shell must report refusal without that second, blocking read.
    print('claim-run.sh: companion source ' + str(exc), file=sys.stderr)
    raise SystemExit(1)


# Private substrate is exact-source bound; it owns no transaction authority.
def _windows_custody():
    import types
    path = Path(__file__).absolute().with_name("canonical_custody.py")
    before = os.lstat(path)
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or getattr(before, "st_file_attributes", 0) & 0x400):
        raise ImportError("canonical custody substrate is aliased or nonregular")
    flags = (os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
             | getattr(os, 'O_NONBLOCK', 0))
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if _claim_load_cross_api_identity_v1(opened) != _claim_load_cross_api_identity_v1(before):
            raise ImportError("canonical custody substrate source identity mismatch")
        raw = stream.read(48071)
        after = os.fstat(stream.fileno())
    current = os.lstat(path)
    digest = hashlib.sha256(raw).hexdigest()
    if (not _claim_load_capture_unchanged_v1(before, opened, after, current)
            or len(raw) != 48070
            or digest != '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e'):
        raise ImportError("canonical custody substrate source identity mismatch")
    module_name = "_canonical_custody_" + digest
    if module_name in sys.modules:
        return sys.modules[module_name]
    module = types.ModuleType(module_name)
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    sys.modules[module_name] = module
    return module


_CUSTODY = _windows_custody()
_WINDOWS = _CUSTODY if os.name == "nt" else None


sys.dont_write_bytecode = True
ZERO = "0" * 40
OID = re.compile(r"[0-9a-f]{40}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
CONTROLLER = re.compile(r"[a-z0-9][a-z0-9-]{0,47}\Z")
EPOCH = re.compile(r"G[0-9A-F]{4}\Z")
BOUNDARIES = {"host-reported-compaction", "new-session", "handoff-resume",
              "manual-resume", "inferred-context-gap"}
POINTER_SCHEMA = "implementaudit.current-generation.v1"
RECEIPT_SCHEMA = "implementaudit.continuity-receipt.v3"
MARKER_SCHEMA = "implementaudit.current-generation-migration.v1"
TRANSITION_SCHEMA = "implementaudit.rotation-transition.v1"
NATIVE_TRANSITION_SCHEMA = "implementaudit.native-resume-transition.v1"
C02_TRANSITION_SCHEMA = "implementaudit.c02-correction-transition.v1"
C02_BOUNDARY = "erroneous-invalidation-correction"
POINTER_KEYS = {"schema", "controller", "claim_id", "run_root_identity",
                "projection_generation_id", "continuity_epoch", "invalidation_oid",
                "predecessor_receipt_ref_oid", "expected_receipt_ref_schema",
                "projection_schema", "state_sha256", "roadmap_sha256",
                "protected_manifest_sha256", "archive_manifest_sha256", "exact_next_action"}
MAX_BYTES = 64 * 1024 * 1024
_PROJECTION_MODULE_BYTES = 210410
_PROJECTION_MODULE_SHA256 = '9669726c58b289c3c51b91f2c9de72094a9467fcad82cdc70e9fce6163d9d3a8'
_TYPED_PAIR_MODULE_BYTES = 71521
_TYPED_PAIR_MODULE_SHA256 = '0bdcdfdb7806f3567184e7e32153f7382f91f0c6cab86c0ba0677f49037d6df7'


_CLAIM_IDENTITY_FIELDS = ('controller', 'claim_id', 'run_root_identity')

class RotationError(RuntimeError):
    pass


class NativeClaimUncertain(RotationError):
    pass


class CustodyError(RotationError):
    """Writer/path identity uncertainty; do not start automatic compensation."""


class LegacyRoute(Exception):
    """Physical absence of both migration authorities, not a generic error."""


def _sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")

def _canonical_digest(value):
    return _sha256(canonical(value))



def propose_c02_correction_v1(observed, decision, prior_decisions):
    """Pure existing-owner proposal, never producer, event or effect admission.

    Physical occurrence/census custody, issuer entitlement and applicability
    remain indispensable owner inputs. Hash equality cannot establish them.
    This interface changes no CLI, receipt schema, ref or F0-F9 ordering.
    """
    observation_keys = {'schema', 'controller', 'claim_id', 'run_root_identity', 'pointer_oid',
                        'receipt_oid', 'marker_oid', 'invalidation_oid', 'event_id', 'boundary', 'later_boundaries'}
    decision_keys = {'schema', 'issuer', 'grant_sha256', 'evidence_sha256', 'kind',
                     'observation_sha256', 'decision_id'}

    def validate(observation, proposal):
        if (type(observation) is not dict or set(observation) != observation_keys
                or observation['schema'] != 'implementaudit.c02-observation.v1'
                or type(proposal) is not dict or set(proposal) != decision_keys
                or proposal['schema'] != 'implementaudit.c02-decision-proposal.v1'
                or proposal['kind'] != 'ERRONEOUS_INVALIDATION'):
            raise RotationError('unknown or incomplete C02 observation/decision proposal')
        if (not isinstance(observation['controller'], str) or not CONTROLLER.fullmatch(observation['controller'])
                or not isinstance(observation['claim_id'], str) or not re.fullmatch(r'[0-9a-f]{32}', observation['claim_id'])
                or not isinstance(observation['run_root_identity'], str)
                or not re.fullmatch(r'\.IMPLEMENTAUDIT/runs/[a-z0-9][a-z0-9-]*-[A-Za-z0-9]{6}', observation['run_root_identity'])
                or observation['boundary'] not in BOUNDARIES
                or not isinstance(observation['event_id'], str) or not observation['event_id']
                or not isinstance(proposal['issuer'], str) or not proposal['issuer']):
            raise RotationError('C02 issuer, run, claim or event identity is incomplete')
        for key in ('pointer_oid', 'receipt_oid', 'marker_oid', 'invalidation_oid'):
            if not isinstance(observation[key], str) or not OID.fullmatch(observation[key]):
                raise RotationError('C02 requires a complete exact expected-old authority tuple')
        for key in ('grant_sha256', 'evidence_sha256', 'observation_sha256', 'decision_id'):
            if not isinstance(proposal[key], str) or not SHA256.fullmatch(proposal[key]):
                raise RotationError('C02 requires exact grant, evidence and observation identities')
        later = observation['later_boundaries']
        if type(later) is not list or len(later) > 4096:
            raise RotationError('C02 later-boundary census is missing or unbounded')
        events, oids = {observation['event_id']}, {observation['invalidation_oid']}
        for row in later:
            if (type(row) is not dict or set(row) != {'event_id', 'invalidation_oid', 'boundary'}
                    or not isinstance(row['event_id'], str) or not row['event_id']
                    or not isinstance(row['invalidation_oid'], str) or not OID.fullmatch(row['invalidation_oid'])
                    or row['event_id'] in events or row['invalidation_oid'] in oids
                    or row['boundary'] not in BOUNDARIES):
                raise RotationError('C02 later-boundary identity is ambiguous or malformed')
            events.add(row['event_id'])
            oids.add(row['invalidation_oid'])
        unsigned = {key: value for key, value in proposal.items() if key != 'decision_id'}
        if (proposal['observation_sha256'] != _canonical_digest(observation)
                or proposal['decision_id'] != _canonical_digest(unsigned)):
            raise RotationError('C02 proposal is not bound to its complete original observation')

    validate(observed, decision)
    if type(prior_decisions) is not list or len(prior_decisions) > 4096:
        raise RotationError('C02 prior-decision census is missing or unbounded')
    status = 'OWNER_ADMISSION_REQUIRED'
    for row in prior_decisions:
        if type(row) is not dict or set(row) != {'observation', 'decision'}:
            raise RotationError('C02 prior decision is malformed')
        validate(row['observation'], row['decision'])
        if row['observation']['invalidation_oid'] == observed['invalidation_oid']:
            if row != {'observation': observed, 'decision': decision}:
                raise RotationError('C02 replay or conflicting adjudication requires owner reconciliation')
            status = 'EXACT_RETRY_NO_EFFECT'
    if observed['later_boundaries']:
        status = 'SUPERSEDED_NEWER_BOUNDARY_NO_EFFECT'
    return {'status': status, 'decision_id': decision['decision_id'],
            'expected_old': {key: observed[key] for key in ('controller', 'claim_id', 'run_root_identity',
                             'pointer_oid', 'receipt_oid', 'marker_oid', 'invalidation_oid')},
            'retained_original': {'event_id': observed['event_id'], 'invalidation_oid': observed['invalidation_oid']},
            'authority_ceiling': 'NO_EFFECT_AUTHORITY'}


def decode_json(raw):
    def pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                raise RotationError("duplicate JSON member")
            result[key] = value
        return result
    try:
        value = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(RotationError("nonfinite JSON")))
    except (UnicodeError, ValueError) as exc:
        raise RotationError("invalid UTF-8 JSON") from exc
    if canonical(value) != raw:
        raise RotationError("noncanonical JSON bytes")
    return value


def fixed_git():
    return _CUSTODY.fixed_git(RotationError("fixed platform Git is unavailable"))


def git_environment():
    # Reused donor boundary: no inherited GIT_*, hooks, loader or shell overrides.
    if os.name == "nt":
        executable = Path(fixed_git())
        root = executable.parents[2] if executable.parent.parent.name in {"ucrt64", "mingw64"} else executable.parents[1]
        search = [str(Path(sys.executable).parent), str(executable.parent), str(root / "cmd"),
                  str(root / "bin"), str(root / "usr/bin"), r"C:\Windows\System32"]
        result = {"SystemRoot": r"C:\Windows", "WINDIR": r"C:\Windows"}
    else:
        search = [str(Path(sys.executable).parent), "/usr/bin", "/bin", "/usr/local/bin"]
        result = {}
    result.update(_CUSTODY.git_environment(os.pathsep.join(search), os.devnull, os.name == "nt"))
    return result


def git_process(repo, *args, input_bytes=None):
    # -m describes the entire transaction. Use it only for the NUL-framed
    # unchanged HEAD guard, never for a real move or a verify of absence.
    if (args == ("update-ref", "--stdin", "-z") and input_bytes and
            re.search(rb"\0update HEAD\0(?!0{40}\0)([0-9a-f]{40})\0\1\0", input_bytes)):
        args += ("-m", "IMPLEMENTAUDIT guarded ref transaction (HEAD unchanged)")
    try:
        return subprocess.run([fixed_git(), "--no-replace-objects", "-C", str(repo), "-c", f"core.hooksPath={os.devnull}", *args],
                              input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env=git_environment(), timeout=30, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RotationError("Git operation has unknown effect") from exc


def git(repo, *args, input_bytes=None):
    result = git_process(repo, *args, input_bytes=input_bytes)
    if result.returncode:
        raise RotationError("Git operation failed: " + args[0])
    return result.stdout


# An ephemeral exact forwarded operation, never an environment-selected grant.
_FORWARDED_OWNER_OPERATION_V1 = contextvars.ContextVar('claim_forwarded_owner_operation_v1', default=None)


def _check_forwarded_owner_operation_v1():
    operation = _FORWARDED_OWNER_OPERATION_V1.get()
    if operation is not None:
        operation.check()


def _with_forwarded_owner_operation_v1(function):
    @functools.wraps(function)
    def invoke(*args, **kwargs):
        forwarded = kwargs.get('_owner_operation_v1')
        if forwarded is None:
            if _FORWARDED_OWNER_OPERATION_V1.get() is not None:
                raise RotationError('active owner operation must be explicitly forwarded')
            return function(*args, **kwargs)
        helper = projection_helper()
        with helper._owner_operation_scope_v1(forwarded) as operation:
            token = _FORWARDED_OWNER_OPERATION_V1.set(operation)
            try:
                return function(*args, **kwargs)
            finally:
                _FORWARDED_OWNER_OPERATION_V1.reset(token)
    return invoke


def _scoped_git(function):
    @functools.wraps(function)
    def invoke(context, *args, **kwargs):
        with _CUSTODY.git_scope(context['repo'], fixed_git(), git_environment()):
            return function(context, *args, **kwargs)
    return invoke


def unsafe(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def safe_chain(path, *, allow_missing=False):
    path = Path(path)
    if _WINDOWS is not None:
        _WINDOWS.absolute_path(path)
        current = path
        while True:
            try:
                with _WINDOWS.Directory(current):
                    pass
                return
            except NotADirectoryError:
                with _WINDOWS.Directory(current.parent) as parent:
                    with _WINDOWS.File(parent, current.name):
                        pass
                return
            except FileNotFoundError:
                if not allow_missing or current == Path(current.anchor):
                    raise
                current = current.parent
    if not path.is_absolute() or any(part in (".", "..") for part in path.parts):
        raise RotationError("custody path is not canonical absolute")
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current /= part
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            if allow_missing:
                return
            raise RotationError("custody path is missing")
        if unsafe(info):
            raise RotationError("symlink or reparse custody is forbidden")
        if current != path and not stat.S_ISDIR(info.st_mode):
            raise RotationError("custody ancestor is not a directory")


def snapshot(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_ctime_ns, info.st_mtime_ns)


class DirectoryPin:
    """Retain every ancestor via no-follow openat, relative to its held parent.
    Unlike lstat alone this prevents path redirection outside the tree.
    Recheck the full canonical chain before returning proof."""
    def __init__(self, path, *, create=False):
        self.path = Path(path)
        self.nodes = []
        self.closed = False
        self.native = None
        if _WINDOWS is not None:
            try:
                self.native = _WINDOWS.Directory(path, create=create, create_root=self.path.anchor)
            except OSError as exc:
                raise CustodyError(str(exc)) from exc
            return
        if (os.name != "posix" or not hasattr(os, "O_DIRECTORY") or not hasattr(os, "O_NOFOLLOW")
                or os.open not in os.supports_dir_fd or os.stat not in os.supports_dir_fd
                or os.mkdir not in os.supports_dir_fd):
            raise CustodyError("native retained-directory capability is unsupported on this host")
        if not self.path.is_absolute() or any(part in (".", "..") for part in self.path.parts):
            raise CustodyError("retained directory path is not canonical absolute")
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
        try:
            fd = os.open(self.path.anchor, flags)
            self.nodes.append((None, self.path.anchor, fd, self.identity(os.fstat(fd))))
            # Each completed check also precedes the next descriptor-relative open.
            self.verify()
            for name in self.path.parts[1:]:
                parent = self.nodes[-1][2]
                try:
                    fd = os.open(name, flags, dir_fd=parent)
                except FileNotFoundError:
                    if not create:
                        raise
                    try:
                        os.mkdir(name, mode=0o700, dir_fd=parent)
                    except FileExistsError:
                        pass
                    fd = os.open(name, flags, dir_fd=parent)
                info = os.fstat(fd)
                self.nodes.append((parent, name, fd, self.identity(info)))
                self.verify()
        except BaseException:
            self.close()
            raise

    @staticmethod
    def identity(info):
        if not stat.S_ISDIR(info.st_mode) or unsafe(info):
            raise CustodyError("retained ancestor is not a native directory")
        return (info.st_dev, info.st_ino, info.st_mode)

    @property
    def fd(self):
        if self.native is not None:
            return self.native
        return self.nodes[-1][2]

    def verify(self):
        if self.native is not None:
            try:
                return self.native.verify()
            except OSError as exc:
                raise CustodyError(str(exc)) from exc
        if self.closed:
            raise CustodyError("retained directory observation was already closed")
        for parent, name, fd, identity in self.nodes:
            current = os.stat(name, dir_fd=parent, follow_symlinks=False) if parent is not None else os.lstat(name)
            if self.identity(current) != identity or self.identity(os.fstat(fd)) != identity:
                raise CustodyError("canonical ancestor was replaced, renamed or redirected")

    def close(self):
        if self.native is not None:
            self.native.close()
            self.closed = True
            return
        for _, _, fd, _ in reversed(self.nodes):
            os.close(fd)
        self.nodes = []
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        try:
            if exc_type is None:
                self.verify()
        finally:
            self.close()


class PinnedFile:
    def __init__(self, path, *, max_bytes=MAX_BYTES, _parents=None):
        self.path = Path(path)
        parent = self.path.parent
        self.owns_directory = _parents is None
        if _parents is None:
            self.directory = DirectoryPin(parent)
        else:
            pins, stack = _parents
            if parent not in pins:
                pins[parent] = stack.enter_context(DirectoryPin(parent))
            self.directory = pins[parent]
            if type(self.directory) is not DirectoryPin or self.directory.path != parent:
                raise CustodyError("wrong retained ref directory")
            self.directory.verify()
        self.fd = None
        self.native = None
        self.max_bytes = max_bytes
        try:
            if _WINDOWS is not None:
                try:
                    self.native = _WINDOWS.File(self.directory.native, self.path.name, maximum=max_bytes)
                except OSError as exc:
                    raise CustodyError(str(exc)) from exc
                return
            before = os.stat(self.path.name, dir_fd=self.directory.fd, follow_symlinks=False)
            if unsafe(before) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > max_bytes:
                raise CustodyError("input is not a bounded single-link regular file")
            flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_CLOEXEC", 0)
            self.fd = os.open(self.path.name, flags, dir_fd=self.directory.fd)
            self.identity = snapshot(before)
            self.verify()
        except BaseException:
            self.close()
            raise

    def verify(self):
        if self.native is not None:
            try:
                return self.native.verify()
            except OSError as exc:
                raise CustodyError(str(exc)) from exc
        self.directory.verify()
        current = os.stat(self.path.name, dir_fd=self.directory.fd, follow_symlinks=False)
        if snapshot(current) != self.identity or snapshot(os.fstat(self.fd)) != self.identity:
            raise CustodyError("retained file identity, mode, link count or change time drifted")

    def read(self):
        if self.native is not None:
            try:
                return self.native.read()
            except OSError as exc:
                raise CustodyError(str(exc)) from exc
        self.verify()
        os.lseek(self.fd, 0, os.SEEK_SET)
        chunks = []
        size = 0
        while True:
            chunk = os.read(self.fd, min(1024 * 1024, self.max_bytes + 1 - size))
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
            if size > self.max_bytes:
                raise CustodyError("retained input exceeded its bounded read")
        self.verify()
        if size != os.fstat(self.fd).st_size:
            raise CustodyError("retained input size changed during read")
        return b"".join(chunks)

    def close(self):
        if self.native is not None:
            self.native.close()
            self.native = None
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
        if self.owns_directory:
            self.directory.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        try:
            if exc_type is None:
                self.verify()
        finally:
            self.close()


def read_regular(path, *, max_bytes=MAX_BYTES):
    with PinnedFile(path, max_bytes=max_bytes) as pinned:
        return pinned.read()


def release_selected_dg18_v1(pending, owner):
    """In-process selected CLAIM path. CAP still owns entitlement and publication."""
    deadline = time.monotonic() + 5
    if owner._verify_claim_load_identity_v1.__globals__ is not globals():
        raise RotationError("foreign executing CLAIM")
    with projection_helper().discharge_counter(deadline) if sys.platform == 'linux' else contextlib.nullcontext():
        return pending.advance_selected_dg18_d_audit_v1('RELEASED', claim_owner=owner, deadline=deadline)


def ref_path(repo, ref, *, with_common=False):
    if not re.fullmatch(r"refs/implementaudit/[A-Za-z0-9._/-]+", ref) or ".." in ref or "//" in ref:
        raise RotationError("ref is outside exact authority namespace")
    args = ("--git-common-dir",) if with_common else ()
    rows = git(repo, "rev-parse", "--path-format=absolute", "--git-path", ref, *args).decode().splitlines()
    if len(rows) != 1 + len(args) or not all(Path(row).is_absolute() for row in rows):
        raise CustodyError("unexpected ref routing")
    path = Path(rows[0])
    safe_chain(path, allow_missing=True)
    return (path, Path(rows[1])) if with_common else path


def read_ref(repo, ref):
    try:
        observed = _CUSTODY.current_ref(repo, ref)
    except OSError as exc:
        raise CustodyError(str(exc)) from exc
    if observed is not NotImplemented:
        return observed
    path, common = ref_path(repo, ref, with_common=True)
    loose = read_regular(path, max_bytes=4096) if os.path.lexists(path) else None
    safe_chain(common)
    packed = common / "packed-refs"
    packed_bytes = read_regular(packed) if os.path.lexists(packed) else None
    symbolic = git_process(repo, "symbolic-ref", "-q", ref)
    if symbolic.returncode == 0:
        raise RotationError("symbolic authority ref is forbidden")
    result = git_process(repo, "show-ref", "--verify", "--hash", ref)
    if result.returncode == 0:
        try:
            oid = result.stdout.decode("ascii").strip()
        except UnicodeError as exc:
            raise RotationError("authority ref is malformed") from exc
        if not OID.fullmatch(oid):
            raise RotationError("authority ref is malformed")
        if loose is not None and loose != (oid + "\n").encode():
            raise RotationError("loose authority ref is not one exact object ID line")
        return oid
    if os.path.lexists(path):
        raise RotationError("authority ref is physically present but broken")
    if packed_bytes is not None:
        for line in packed_bytes.splitlines():
            if not line.startswith((b"#", b"^")) and line.split(b" ", 1)[-1] == ref.encode():
                raise RotationError("packed authority ref is broken")
    return None


def refs_match(repo, expected):
    return read_refs(repo, expected) == expected


def read_refs(repo, refs):
    names = list(refs)
    authority_names = [name for name in names if name != 'HEAD']
    try:
        if os.name == 'posix' and _CURRENT_JOIN_REF_SCOPE_V1.get() is not None:
            observed = _current_join_ref_census_v1(repo, authority_names)
        else:
            observed = _CUSTODY.current_refs(repo, authority_names)
            if observed is NotImplemented and os.name == 'posix':
                observed = projection_helper().read_posix_ref_population(repo, authority_names)
    except OSError as exc:
        raise CustodyError(str(exc)) from exc
    if observed is NotImplemented:
        observed = {name: read_ref(repo, name) for name in authority_names}
    if 'HEAD' in names:
        observed['HEAD'] = _git_text(repo, 'rev-parse', 'HEAD')
    return observed


def read_blob(repo, oid):
    if not isinstance(oid, str) or not OID.fullmatch(oid):
        raise RotationError("blob identity is invalid")
    try:
        with _CUSTODY.git_scope(repo, fixed_git(), git_environment()) as scope:
            raw = scope.object(oid, MAX_BYTES)
    except OSError as exc:
        raise RotationError(str(exc)) from exc
    return raw


def _archive_mismatch(context, pointer, prepared):
    return (pointer['archive_manifest_sha256'] != prepared['archive_manifest_sha256']
            or pointer['exact_next_action'] != prepared['exact_next_action']
            or read_ref(context['repo'], prepared['archive_ref']) != prepared['archive_manifest_oid'])


def _json_blob(repo, oid):
    return decode_json(read_blob(repo, oid))


def _git_text(repo, *args, **options):
    return git(repo, *args, **options).decode().strip()


def _owner_bash():
    if os.name != "nt":
        return "/bin/bash"
    shell = r"C:\Program Files\Git\bin\bash.exe"
    if not os.path.isfile(shell):
        raise CustodyError(r"this check starts Git and Bash of Git for Windows from C:\Program Files\Git; install Git for Windows in that default folder")
    return shell


def owner_call(repo, *args):
    shell = _owner_bash()
    result = subprocess.run([shell, str(Path(__file__).with_name("claim-run.sh")), *args],
                            cwd=repo, env=git_environment(), stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=30, check=False)
    if result.returncode:
        raise RotationError("claim-run predecessor/custody verification refused")
    return result.stdout


def discover(controller):
    if not CONTROLLER.fullmatch(controller):
        raise RotationError("controller identity is invalid")
    repo = Path(_git_text(Path.cwd(), "rev-parse", "--path-format=absolute", "--show-toplevel"))
    safe_chain(repo)
    if git(repo, "rev-parse", "--show-object-format") != b"sha1\n":
        raise RotationError("this pointer schema requires a SHA-1 Git object store")
    storage = git_process(repo, "config", "--get", "extensions.refStorage")
    if storage.returncode not in (0, 1) or (storage.returncode == 0 and storage.stdout.strip() not in (b"", b"files")):
        raise RotationError("this authority reader requires the qualified files ref backend")
    raw = owner_call(repo, "--current-controller", controller)
    fields = raw.decode("utf-8", "strict").rstrip("\n").split("\t")
    if len(fields) != 4 or fields[0] != controller or Path(fields[1]) != repo:
        raise RotationError("claim-run custody did not resolve one exact worktree")
    root = Path(fields[2])
    safe_chain(root)
    rel = root.relative_to(repo).as_posix()
    if not re.fullmatch(r"\.IMPLEMENTAUDIT/runs/[a-z0-9][a-z0-9-]*-[A-Za-z0-9]{6}", rel):
        raise RotationError("run custody is not a strict claimed root")
    cref = f"refs/implementaudit/controllers/{controller}"
    coid = read_ref(repo, cref)
    expected = f"implementaudit.controller-current.v1\t{controller}\t{fields[3]}\t{fields[2]}\n".encode()
    if coid is None or read_blob(repo, coid) != expected:
        raise RotationError("controller ref does not bind the claimed root")
    return {"repo": repo, "run_root": root, "controller": controller,
            "claim_id": fields[3], "run_root_identity": rel, "controller_ref": cref,
            "controller_oid": coid, "custody_output": raw,
            "pointer_ref": f"refs/implementaudit/current-generations/{controller}",
            "marker_ref": f"refs/implementaudit/current-generation-migrations/{controller}",
            "invalidation_ref": f"refs/implementaudit/continuity-invalidations/{controller}"}


def authorities(context):
    names = ("controller", "pointer", "marker", "invalidation")
    observed = read_refs(context['repo'], [context[name + '_ref'] for name in names])
    return {name: observed[context[name + '_ref']] for name in names}


def managed(context):
    observed = authorities(context)
    if observed['controller'] != context['controller_oid']:
        raise RotationError("controller custody changed")
    if observed['pointer'] is None and observed['marker'] is None:
        raise LegacyRoute()
    return observed


def projection_helper():
    """Verify and execute one captured buffer from the selected physical sibling."""
    expected_bytes = globals().get("_PROJECTION_MODULE_BYTES")
    expected_digest = globals().get("_PROJECTION_MODULE_SHA256")
    if (type(expected_bytes) is not int or not 0 < expected_bytes <= MAX_BYTES
            or type(expected_digest) is not str or not SHA256.fullmatch(expected_digest)):
        raise RotationError("projection helper source binding is invalid")
    path = Path(__file__).with_name("rotate-canonical-state.py").absolute()
    raw = read_regular(path, max_bytes=expected_bytes)
    if len(raw) != expected_bytes or _sha256(raw) != expected_digest:
        raise RotationError("projection helper source differs from selected owner")
    # Equal code in another installation must not reuse that installation's
    # __file__ or its independently selected native input owner.
    name = "_claim_owned_rotation_projection_" + _sha256(os.fsencode(path) + b'\0' + raw)
    if name not in sys.modules:
        _exec_typed_module(name, path, compile(raw, str(path), "exec"))
    module = sys.modules[name]
    for name in ("prepare_canonical_draft", "prepare_native_resume_draft",
                 "finalize_canonical_projection", "read_canonical_generation",
                 "verify_canonical_archive", "archive_retention_guards",
                 "read_posix_ref_population"):
        if not callable(getattr(module, name, None)):
            raise RotationError("projection helper interface is incomplete")
    return module


def _load_typed_pair_module():
    """Load the exact pure preparer independently of any compiler selection."""
    path = Path(__file__).with_name("canonical_typed_pair.py").absolute()
    raw = read_regular(path, max_bytes=_TYPED_PAIR_MODULE_BYTES + 1)
    if len(raw) != _TYPED_PAIR_MODULE_BYTES or _sha256(raw) != _TYPED_PAIR_MODULE_SHA256:
        raise RotationError("SOURCE_PIN_MISMATCH: typed pair module differs from selected owner")
    key = "_claim_owned_typed_pair_" + _sha256(os.fsencode(path) + b"\0" + raw)
    if key not in sys.modules:
        # Keep exec(compile(raw, ...)) literal here: helper reachability checks this capture shape.
        module = types.ModuleType(key)
        module.__file__ = str(path)
        module.__package__ = ""
        sys.modules[key] = module
        try:
            exec(compile(raw, str(path), "exec"), module.__dict__)
        except BaseException:
            sys.modules.pop(key, None)
            raise
    return sys.modules[key]


def _exec_typed_module(key, path, code):
    module = types.ModuleType(key)
    module.__file__ = str(path)
    module.__package__ = ""
    sys.modules[key] = module
    try:
        exec(code, module.__dict__)
    except BaseException:
        sys.modules.pop(key, None)
        raise
    return module


_TYPED_COMPILER_PATH = "skills/implementaudit/scripts/compile-work-graph.py"  # source repo identity
_TYPED_COMPILER_SCHEMA = "implementaudit.typed-compiler-source.v1"
# Historical source-v1 and admission-v2 keep their sealed allocation.
_TYPED_COMPILER_LIMIT = 262144
_TYPED_ADMISSION_SCHEMA = 'implementaudit.typed-compiler-admission.v3'
_TYPED_ADMISSION_LIMITS = {
    'implementaudit.typed-compiler-admission.v2': 262144,
    _TYPED_ADMISSION_SCHEMA: 524288,
}
_TYPED_PROVISIONER_PATH = 'scripts/native-entry-provision.py'
# Independent pre-start owner. It contains no static CLAIM/compiler identity.
_TYPED_PROVISIONER_TEMPLATE_BYTES = 60956
_TYPED_PROVISIONER_TEMPLATE_SHA256 = '8aec8b9716607c0a35e713d12634260c5c5826019e6fe51be1d0c439bf75752a'


def _typed_blob_oid(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def _selector_template(raw, selector, error, ast, *, optional=False):
    values = [node.value for node in ast.parse(raw).body if isinstance(node, ast.Assign)
              and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
              and node.targets[0].id == selector]
    if optional and not values:
        return None
    if len(values) != 1:
        raise RotationError(error)
    value = values[0]
    pin = ast.literal_eval(value)
    lines = raw.splitlines(keepends=True)
    start = sum(map(len, lines[:value.lineno - 1])) + value.col_offset
    end = sum(map(len, lines[:value.end_lineno - 1])) + value.end_col_offset
    return pin, raw[:start] + b'None' + raw[end:]


def _typed_provisioner_slot(raw):
    import ast
    return _selector_template(raw, 'TYPED_COMPILER_SELECTION_PIN', 'compiler owner selector is not one literal', ast)


def _typed_admission_limit(record):
    if (type(record) is not dict or type(record.get('schema')) is not str
            or record['schema'] not in _TYPED_ADMISSION_LIMITS):
        raise RotationError('compiler admission allocation schema')
    return _TYPED_ADMISSION_LIMITS[record['schema']]


def _check_typed_compiler_admission(record):
    """Versioned source decision; historical validation never uses today's pin."""
    keys = {'schema', 'target_repo', 'source_commit', 'source_tree', 'variant', 'source_path',
            'source_blob', 'source_mode', 'materialized_path', 'manifest', 'owner_decision_locator',
            'issuer', 'bytes', 'sha256'}
    if (type(record) is not dict or set(record) != keys
            or type(record['schema']) is not str or record['schema'] not in _TYPED_ADMISSION_LIMITS
            or record['variant'] not in ('canonical', 'route-materialized')
            or record['source_mode'] not in ('100644', '100755')
            or record['materialized_path'] != _TYPED_COMPILER_PATH):
        raise RotationError('compiler admission schema or variant')
    if (type(record['bytes']) is not int or not 0 < record['bytes'] <= _typed_admission_limit(record)
            or type(record['sha256']) is not str or not SHA256.fullmatch(record['sha256'])):
        raise RotationError('invalid typed compiler source identity')
    for name in ('source_commit', 'source_tree', 'source_blob'):
        if type(record[name]) is not str or not OID.fullmatch(record[name]):
            raise RotationError('compiler admission Git identity')
    for name in ('target_repo', 'owner_decision_locator'):
        if type(record[name]) is not str or not 0 < len(record[name]) <= 2048:
            raise RotationError('compiler admission owner binding')
        field(record[name], 'compiler admission ' + name)
    issuer = record['issuer']
    if (type(issuer) is not dict or set(issuer) != {'path', 'bytes', 'sha256'}
            or issuer['path'] != _TYPED_PROVISIONER_PATH or type(issuer['bytes']) is not int
            or not 0 < issuer['bytes'] <= 512 * 1024 or type(issuer['sha256']) is not str
            or not SHA256.fullmatch(issuer['sha256'])):
        raise RotationError('compiler admission issuer identity')
    route = record['variant'] == 'route-materialized'
    if record['source_path'] != ('source-peers/route-graph/' if route else '') + _TYPED_COMPILER_PATH:
        raise RotationError('compiler admission source path')
    manifest = record['manifest']
    if not route:
        if manifest is not None:
            raise RotationError('canonical compiler cannot use a route manifest')
    elif (type(manifest) is not dict or set(manifest) != {'path', 'blob_oid', 'bytes', 'sha256'}
            or manifest['path'] != 'source-peers/route-graph/SOURCE_MANIFEST.json'
            or type(manifest['blob_oid']) is not str or not OID.fullmatch(manifest['blob_oid'])
            or type(manifest['bytes']) is not int or not 0 < manifest['bytes'] <= 256 * 1024
            or type(manifest['sha256']) is not str or not SHA256.fullmatch(manifest['sha256'])):
        raise RotationError('compiler admission manifest identity')
    return record


def _typed_committed_compiler(context, record):
    """Recover the selected Git bytes without replace refs, ambient Git or code execution."""
    repo, commit = context['repo'], record['source_commit']
    if (git(repo, 'cat-file', '-t', commit) != b'commit\n'
            or _git_text(repo, 'rev-parse', commit + '^{tree}') != record['source_tree']):
        raise RotationError('selected source commit/tree differs')

    def member(path, oid, maximum, mode=None):
        rows = git(repo, 'ls-tree', commit, '--', path).decode().splitlines()
        if len(rows) != 1 or '\t' not in rows[0]:
            raise RotationError('selected committed member is missing')
        meta, name = rows[0].split('\t', 1)
        parts = meta.split()
        if (len(parts) != 3 or parts[0] not in ('100644', '100755')
                or parts[1:] != ['blob', oid] or name != path
                or (mode is not None and parts[0] != mode)
                or not 0 < int(git(repo, 'cat-file', '-s', oid)) <= maximum):
            raise RotationError('selected committed member identity differs')
        return read_blob(repo, oid)

    raw = member(record['source_path'], record['source_blob'], _typed_admission_limit(record), record['source_mode'])
    if (len(raw), _sha256(raw)) != (record['bytes'], record['sha256']):
        raise RotationError('selected committed compiler differs')
    manifest = record['manifest']
    if manifest is not None:
        mraw = member(manifest['path'], manifest['blob_oid'], 256 * 1024)
        if (len(mraw), _sha256(mraw)) != (manifest['bytes'], manifest['sha256']):
            raise RotationError('selected committed manifest differs')
        # The selected blob is immutable; reject duplicate keys as the issuer does.
        def unique(rows):
            value = {}
            for key, item in rows:
                if key in value:
                    raise RotationError('duplicate compiler manifest field')
                value[key] = item
            return value
        value = json.loads(mraw, object_pairs_hook=unique)
        if (type(value) is not dict or type(value.get('files')) is not list
                or not all(type(row) is dict for row in value['files'])):
            raise RotationError('selected compiler manifest population is malformed')
        rows = [row for row in value['files'] if row.get('materialized_path') == _TYPED_COMPILER_PATH]
        if (value.get('schema') != 'implementaudit.repository-source-peer-manifest.v1'
                or len(rows) != 1 or any(rows[0].get(k) != record[v] for k, v in
                    (('path', 'source_path'), ('bytes', 'bytes'), ('sha256', 'sha256'), ('mode', 'source_mode')))):
            raise RotationError('selected compiler manifest row differs')
    return raw


@contextlib.contextmanager
def _typed_compiler_admission(context):
    """Read only the fixed native pre-start owner's protected literal selection.

    This is the existing owner-domain boundary, not a signature for arbitrary
    same-user writes. Environment, facts and the compiler cannot select it.
    """
    with contextlib.ExitStack() as held:
        try:
            owner = held.enter_context(PinnedFile(context['repo'] / _TYPED_PROVISIONER_PATH,
                                                  max_bytes=512 * 1024))
            owner_raw = owner.read()
            pin, template = _typed_provisioner_slot(owner_raw)
            if (len(template), _sha256(template)) != (
                    _TYPED_PROVISIONER_TEMPLATE_BYTES, _TYPED_PROVISIONER_TEMPLATE_SHA256):
                raise TypedPublicationRefusal('COMPILER_OWNER_UNTRUSTED', 'pre-start template differs')
            if pin is None:
                raise TypedPublicationRefusal('COMPILER_ADMISSION_MISSING', 'pre-start owner is unselected')
            if (type(pin) is not dict or set(pin) != {'path', 'bytes', 'sha256'}
                    or type(pin['path']) is not str or not 0 < len(pin['path']) <= 2048
                    or any(ord(c) < 32 or ord(c) == 127 for c in pin['path'])
                    or not Path(pin['path']).is_absolute()
                    or '..' in Path(pin['path']).parts or type(pin['bytes']) is not int
                    or not 0 < pin['bytes'] <= 8192 or type(pin['sha256']) is not str
                    or not SHA256.fullmatch(pin['sha256'])):
                raise RotationError('pre-start compiler selection pin is malformed')
            selected = held.enter_context(PinnedFile(Path(pin['path']), max_bytes=8192))
            raw = selected.read()
            if (len(raw), _sha256(raw)) != (pin['bytes'], pin['sha256']):
                raise TypedPublicationRefusal('COMPILER_ADMISSION_UNTRUSTED', 'fixed owner selection differs')
            record = _check_typed_compiler_admission(decode_json(raw))
            if record['target_repo'] != str(context['repo']):
                raise TypedPublicationRefusal('COMPILER_ADMISSION_UNTRUSTED', 'selection belongs to another target')
            if record['issuer'] != {'path': _TYPED_PROVISIONER_PATH, 'bytes': len(template),
                                     'sha256': _sha256(template)}:
                raise TypedPublicationRefusal('COMPILER_OWNER_UNTRUSTED', 'record issuer differs')
            _typed_committed_compiler(context, record)
            identity = {'compiler_bytes': record['bytes'], 'compiler_sha256': record['sha256'],
                        'compiler_admission_sha256': pin['sha256'], 'compiler_selection': record,
                        'compiler_admission_path': pin['path'], 'compiler_admission_blob': _typed_blob_oid(raw),
                        'compiler_owner_sha256': _sha256(owner_raw),
                        'compiler_owner_blob': _typed_blob_oid(owner_raw)}
            admission = dict(record=record, identity=identity, retained=(owner, selected),
                             raw=raw, owner_raw=owner_raw)
            owner.verify(); selected.verify()
        except TypedPublicationRefusal:
            raise
        except FileNotFoundError as exc:
            raise TypedPublicationRefusal('COMPILER_ADMISSION_MISSING', 'fixed owner or selection absent') from exc
        except (OSError, RotationError, ValueError, TypeError, KeyError, SyntaxError, RecursionError) as exc:
            raise TypedPublicationRefusal('COMPILER_ADMISSION_INVALID', str(exc)) from exc
        yield admission
        owner.verify(); selected.verify()


def _typed_compiler_record(length, digest):
    if (type(length) is not int or not 0 < length <= _TYPED_COMPILER_LIMIT
            or not isinstance(digest, str) or not SHA256.fullmatch(digest)):
        raise RotationError("invalid typed compiler source identity")
    return {"schema": _TYPED_COMPILER_SCHEMA, "path": _TYPED_COMPILER_PATH,
            "bytes": length, "sha256": digest}


def _load_typed_compiler(admission, *, execute=True):
    """Execute only the admitted buffer; landed retries verify without executing."""
    record = _check_typed_compiler_admission(admission['record'])
    source = Path(__file__).absolute().with_name("compile-work-graph.py")
    try:
        safe_chain(source)
        before = os.lstat(source)
        if unsafe(before) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise RotationError("compiler must be a regular single-link owner sibling")
    except (OSError, RotationError) as exc:
        raise TypedPublicationRefusal("COMPILER_PATH_REFUSED", str(exc)) from exc
    if before.st_size != record['bytes']:
        raise TypedPublicationRefusal("COMPILER_LENGTH_MISMATCH", "compiler length differs from admission")
    with contextlib.ExitStack() as stack:
        try:
            pinned = stack.enter_context(PinnedFile(source, max_bytes=_typed_admission_limit(record)))
            buffer = pinned.read()
            if len(buffer) != record['bytes']:
                raise TypedPublicationRefusal("COMPILER_LENGTH_MISMATCH", "captured compiler length differs")
            digest = _sha256(buffer)
            if digest != record['sha256']:
                raise TypedPublicationRefusal("COMPILER_SHA_MISMATCH", "captured compiler SHA-256 differs")
            key = "_claim_owned_typed_compiler_" + _sha256(os.fsencode(source) + b"\0" + buffer)
            code = compile(buffer, str(source), "exec", dont_inherit=True) if execute else None
            pinned.verify()
            for selected in admission['retained']:
                selected.verify()
            if snapshot(os.lstat(source)) != snapshot(before):
                raise CustodyError("compiler changed after its path was selected")
        except TypedPublicationRefusal:
            raise
        except (OSError, RotationError) as exc:
            raise TypedPublicationRefusal("COMPILER_CAPTURE_CHANGED", str(exc)) from exc
        if execute and key not in sys.modules:
            _exec_typed_module(key, source, code)
        try:
            stack.close()
        except (OSError, RotationError) as exc:
            sys.modules.pop(key, None)
            raise TypedPublicationRefusal("COMPILER_CAPTURE_CHANGED", str(exc)) from exc
    return (sys.modules[key] if execute else None), admission['identity']


def typed_pair_helper(context, admission):
    typed = _load_typed_pair_module()
    compiler, identity = _load_typed_compiler(admission)
    return typed, compiler, identity


def epoch_number(value):
    if not isinstance(value, str) or not EPOCH.fullmatch(value) or value == "G0000":
        raise RotationError("epoch is not canonical G0001 through GFFFF")
    return int(value[1:], 16)


def next_epoch(value):
    number = epoch_number(value) + 1
    if number > 65535:
        raise RotationError("epoch namespace is exhausted")
    return f"G{number:04X}"


def canonical_epoch(value):
    if isinstance(value, str) and re.fullmatch(r"e[1-9][0-9]{0,4}", value):
        number = int(value[1:])
        if number <= 65535:
            return f"G{number:04X}"
    epoch_number(value)
    return value


def field(value, label):
    if not isinstance(value, str) or not value or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise RotationError(label + " is not an exact nonempty wire field")
    return value


def tsv(raw, count, *, terminal_lf=True):
    if not isinstance(raw, bytes):
        raise RotationError("wire object is not bytes")
    if terminal_lf:
        if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
            raise RotationError("wire object requires exactly one terminal LF")
        raw = raw[:-1]
    text = raw.decode("utf-8", "strict")
    fields = text.split("\t")
    if len(fields) != count:
        raise RotationError("wire object field count mismatch")
    return [field(item, "wire member") for item in fields]


def receipt_ref(context, epoch):
    epoch_number(epoch)
    return f"refs/implementaudit/continuity-receipts/{context['controller']}/{epoch}"


def split_receipt_token(context, token):
    field(token, "receipt token")
    if token.count("@") != 1:
        raise RotationError("receipt token is not exact ref@oid")
    ref, oid = token.split("@")
    if not OID.fullmatch(oid) or ref != receipt_ref(context, ref.rsplit("/", 1)[-1]):
        raise RotationError("receipt token is outside controller epoch custody")
    return ref, oid


def read_receipt(context, token):
    ref, oid = split_receipt_token(context, token)
    if read_ref(context['repo'], ref) != oid:
        raise RotationError("receipt ref no longer names its exact retained object")
    raw = read_blob(context['repo'], oid)
    schema = raw.split(b"\t", 1)[0]
    if schema == b"implementaudit.continuity-receipt.v2":
        row = tsv(raw, 12)
        names = ("schema", "controller", "controller_oid", "claim_id", "head", "tree",
                 "state_sha256", "roadmap_sha256", "invalidation_oid", "boundary",
                 "continuity_epoch", "exact_next_action")
    elif schema == RECEIPT_SCHEMA.encode():
        row = tsv(raw, 14)
        names = ("schema", "controller", "claim_id", "run_root_identity", "continuity_epoch",
                 "invalidation_oid", "pointer_ref", "pointer_oid", "state_sha256", "roadmap_sha256",
                 "protected_manifest_sha256", "archive_manifest_sha256", "exact_next_action",
                 "predecessor_receipt_ref_oid")
    else:
        raise RotationError("rotation requires a source-owned v2 or original v3 receipt")
    record = dict(zip(names, row))
    if (record['controller'] != context['controller'] or record['claim_id'] != context['claim_id']
            or ref != receipt_ref(context, record['continuity_epoch'])):
        raise RotationError("receipt identity does not bind this claim and epoch")
    for key in ("state_sha256", "roadmap_sha256"):
        if not SHA256.fullmatch(record[key]):
            raise RotationError("receipt pair digest is malformed")
    if record['schema'] == RECEIPT_SCHEMA:
        for key in ("protected_manifest_sha256", "archive_manifest_sha256"):
            if not SHA256.fullmatch(record[key]):
                raise RotationError("receipt manifest digest is malformed")
        if (record['run_root_identity'] != context['run_root_identity']
                or record['pointer_ref'] != context['pointer_ref']
                or not OID.fullmatch(record['pointer_oid'])
                or not OID.fullmatch(record['invalidation_oid'])):
            raise RotationError("receipt pointer custody is malformed")
        split_receipt_token(context, record['predecessor_receipt_ref_oid'])
    elif (record['controller_oid'] != context['controller_oid']
          or record['boundary'] not in BOUNDARIES | {"ordinary-progress"}
          or any(not OID.fullmatch(record[key]) for key in ("head", "tree"))
          or (record['invalidation_oid'] != "none" and not OID.fullmatch(record['invalidation_oid']))):
        raise RotationError("v2 predecessor binding is malformed or transferred")
    if record.get("boundary") == "ordinary-progress":
        _check_progress_receipt(context, record, oid)
    return record


def _read_pointer(context, oid):
    return validate_pointer(context, _json_blob(context['repo'], oid))


def _matches_transition(pointer, transition):
    return all(pointer[key] == transition[key] for key in (
        "controller", "claim_id", "run_root_identity", "projection_generation_id", "continuity_epoch",
        "invalidation_oid", "predecessor_receipt_ref_oid", "expected_receipt_ref_schema"))


def validate_pointer(context, value):
    if type(value) is not dict or set(value) != POINTER_KEYS or value['schema'] != POINTER_SCHEMA:
        raise RotationError("pointer is not the exact original current-generation schema")
    for key in _CLAIM_IDENTITY_FIELDS:
        if value[key] != context[key]:
            raise RotationError("pointer identity does not bind this owner")
    epoch_number(value['projection_generation_id'])
    epoch_number(value['continuity_epoch'])
    if (not isinstance(value['invalidation_oid'], str) or not OID.fullmatch(value['invalidation_oid'])
            or value['projection_schema'] != "implementaudit.protected-projection.v2"
            or value['expected_receipt_ref_schema'] != {
                "ref": receipt_ref(context, value['continuity_epoch']), "schema": RECEIPT_SCHEMA}):
        raise RotationError("pointer transition envelope is malformed")
    split_receipt_token(context, value['predecessor_receipt_ref_oid'])
    for key in ("state_sha256", "roadmap_sha256", "protected_manifest_sha256", "archive_manifest_sha256"):
        if not isinstance(value[key], str) or not SHA256.fullmatch(value[key]):
            raise RotationError("pointer manifest or pair hash is malformed")
    field(value['exact_next_action'], "exact next action")
    return value


def invalidation_record(context, oid):
    if oid is None:
        return None
    row = tsv(read_blob(context['repo'], oid), 6)
    if row[:4] != ["implementaudit.continuity-invalidation.v1", context['controller'],
                   context['controller_oid'], context['claim_id']]:
        raise RotationError("invalidation is outside the current claim")
    if row[4] not in BOUNDARIES | {"canonical-state-rotation", C02_BOUNDARY, "ordinary-progress"}:
        raise RotationError("invalidation boundary is unsupported")
    return {"boundary": row[4], "event": row[5], "oid": oid}


def epoch_ref(context, epoch):
    epoch_number(epoch)
    return f"refs/implementaudit/state-archives/{context['controller']}/epochs/{epoch}"


def anchor_ref(context, oid):
    if not isinstance(oid, str) or not OID.fullmatch(oid):
        raise RotationError("retention object identity is malformed")
    return f"refs/implementaudit/state-archives/{context['controller']}/objects/{oid}"


def _retain_ref(guards, ref, oid):
    if guards.setdefault(ref, oid) != oid:
        raise RotationError('HISTORY_REF_CHANGED: one retained ref acquired two identities')


def require_anchor(context, oid, closing=None):
    ref = anchor_ref(context, oid)
    if read_ref(context['repo'], ref) != oid:
        raise RotationError("historical object lacks its exact retained anchor")
    raw = read_blob(context['repo'], oid)
    if closing is not None:
        closing[ref] = oid
    return raw


def epoch_material(record):
    material = dict(record)
    material['transition'] = dict(record['transition'], invalidation_oid=None)
    return material


def validate_epoch(context, record, expected_epoch, *, closing=None):
    keys = {"schema", "transition", "prepared", "controller_oid", "expected_pointer_oid",
            "expected_marker_oid", "failed_epoch_oid", "failed_pointer_oid"}
    progress = type(record) is dict and record.get('schema') == 'implementaudit.ordinary-progress-epoch.v1'
    if progress:
        keys.add('progress_review')
    correction = type(record) is dict and record.get('schema') == 'implementaudit.c02-correction-epoch.v1'
    if correction:
        keys.add('c02_admission')
    if (type(record) is not dict or set(record) != keys
            or record['schema'] not in {"implementaudit.rotation-epoch.v1", "implementaudit.native-resume-epoch.v1",
                                        "implementaudit.c02-correction-epoch.v1", "implementaudit.ordinary-progress-epoch.v1"}):
        raise RotationError("allocated epoch descriptor is malformed")
    native = record['schema'] == "implementaudit.native-resume-epoch.v1"
    transition = record['transition']
    keys = {"schema", "controller", "claim_id", "run_root_identity", "projection_generation_id",
            "continuity_epoch", "boundary", "invalidation_oid", "predecessor_receipt_ref_oid",
            "expected_receipt_ref_schema", "transition_kind", "payload_source",
            "failed_transition_epoch", "failed_transition_generation", "failed_transition_receipt_ref_oid", "head", "tree"}
    if (type(transition) is not dict or set(transition) != keys
            or transition['schema'] != ("implementaudit.ordinary-progress-transition.v1" if progress else
                                      C02_TRANSITION_SCHEMA if correction else NATIVE_TRANSITION_SCHEMA if native else TRANSITION_SCHEMA)):
        raise RotationError("owner transition is malformed")
    for key in _CLAIM_IDENTITY_FIELDS:
        if transition[key] != context[key]:
            raise RotationError("epoch descriptor owner changed")
    if (record['controller_oid'] != context['controller_oid']
            or transition['continuity_epoch'] != expected_epoch
            or transition['boundary'] not in ({"ordinary-progress"} if progress else {C02_BOUNDARY} if correction else BOUNDARIES if native else {"canonical-state-rotation"})
            or transition['expected_receipt_ref_schema'] != {
                "ref": receipt_ref(context, expected_epoch), "schema": RECEIPT_SCHEMA}
            or any(not isinstance(transition[key], str) or not OID.fullmatch(transition[key])
                   for key in ("head", "tree", "invalidation_oid"))):
        raise RotationError("epoch descriptor transition binding changed")
    prepared = record['prepared']
    predecessor = prepared['predecessor']
    source_epoch = predecessor['continuity_epoch']
    source_generation = predecessor.get("projection_generation_id", source_epoch)
    failed_epoch, failed_generation = next_epoch(source_epoch), next_epoch(source_generation)
    if progress or native or correction:
        kind = "ordinary-progress" if progress else "native-resume" if native else "c02-correction"
        if transition['transition_kind'] != kind:
            raise RotationError("epoch operation differs from transition")
        expected = (failed_epoch, failed_generation, "preimage", None, None, None, None)
        if (prepared.get("schema") != "implementaudit." + kind + "-prepared.v1"
                or predecessor['receipt_schema'] != RECEIPT_SCHEMA
                or record['expected_pointer_oid'] is None or record['expected_marker_oid'] is None
                or record['expected_pointer_oid'] != predecessor['pointer_oid']
                or record['expected_marker_oid'] != predecessor['migration_marker_oid']):
            raise RotationError("native resume lacks its exact migrated source and permanent marker")
    elif transition['transition_kind'] == "rotation":
        expected = (failed_epoch, failed_generation, "draft", None, None, None, None)
    elif transition['transition_kind'] == "recovery":
        expected = (next_epoch(failed_epoch), next_epoch(failed_generation), "preimage",
                    failed_epoch, failed_generation, record['failed_epoch_oid'], record['failed_pointer_oid'])
        if not isinstance(record['failed_epoch_oid'], str) or not OID.fullmatch(record['failed_epoch_oid']):
            raise RotationError("recovery lacks the retained failed allocation")
        failed, failed_oid = read_epoch(context, failed_epoch, require_rotation=True, closing=closing)
        if (failed_oid != record['failed_epoch_oid'] or failed['transition']['transition_kind'] != "rotation"
                or failed['prepared'] != prepared):
            raise RotationError("recovery replaced the exact failed allocation or archived preimage")
    else:
        raise RotationError("epoch transition kind is unsupported")
    actual = (transition['continuity_epoch'], transition['projection_generation_id'],
              transition['payload_source'], transition['failed_transition_epoch'],
              transition['failed_transition_generation'], record['failed_epoch_oid'], record['failed_pointer_oid'])
    source_receipt = predecessor['receipt_ref'] + "@" + predecessor['receipt_oid']
    failed_receipt = transition['failed_transition_receipt_ref_oid']
    if failed_receipt is not None:
        failed_ref, failed_receipt_oid = split_receipt_token(context, failed_receipt)
        if transition['transition_kind'] != "recovery" or failed_ref != receipt_ref(context, failed_epoch):
            raise RotationError("failed receipt does not bind the one failed allocation")
        failed_pointer = _read_pointer(context, record['failed_pointer_oid'])
        receipt_matches_pointer(context, read_receipt(context, failed_receipt), failed_pointer, record['failed_pointer_oid'])
        if (failed_pointer['continuity_epoch'] != failed_epoch
                or failed_pointer['projection_generation_id'] != failed_generation
                or failed_pointer['invalidation_oid'] != failed['transition']['invalidation_oid']
                or failed_pointer['predecessor_receipt_ref_oid'] != source_receipt):
            raise RotationError("failed receipt predecessor or generation was substituted")
    if (actual != expected or prepared['generation_id'] != failed_generation
            or transition['predecessor_receipt_ref_oid'] != (failed_receipt or source_receipt)):
        raise RotationError("epoch did not follow the exact source and failure algebra")
    invalidation = invalidation_record(context, transition['invalidation_oid'])
    if native or correction or progress:
        old_pointer = _read_pointer(context, record['expected_pointer_oid'])
        receipt_matches_pointer(context, read_receipt(context, source_receipt), old_pointer, record['expected_pointer_oid'])
        if (invalidation is None or invalidation['boundary'] != transition['boundary']
                or transition['invalidation_oid'] == old_pointer['invalidation_oid']
                or old_pointer['continuity_epoch'] != source_epoch
                or old_pointer['projection_generation_id'] != source_generation
                or old_pointer['invalidation_oid'] != predecessor['invalidation_oid']):
            raise RotationError("native resume does not bind its distinct retained native occurrence and prior pointer")
        if progress:
            _validate_progress_review(context, record)
        if correction:
            _c02_validate_admission_record_v1(context, record)
            event = 'c02-correction/' + record['c02_admission']['correction_record_oid'] + '/' + expected_epoch
            if invalidation != {'boundary': C02_BOUNDARY, 'event': event, 'oid': transition['invalidation_oid']}:
                raise RotationError('C02 epoch does not bind its distinct fresh correction invalidation')
    else:
        event = "canonical-state-rotation/" + expected_epoch + "/" + _sha256(canonical(epoch_material(record)))
        if invalidation != {"boundary": "canonical-state-rotation", "event": event, "oid": transition['invalidation_oid']}:
            raise RotationError("epoch does not bind the real allocated invalidation")
    for key in ("expected_pointer_oid", "expected_marker_oid", "failed_pointer_oid"):
        if record[key] is not None and (not isinstance(record[key], str) or not OID.fullmatch(record[key])):
            raise RotationError("epoch prior authority identity is malformed")
    return record


def read_epoch(context, epoch, *, require_rotation=False, closing=None):
    oid = read_ref(context['repo'], epoch_ref(context, epoch))
    if oid is None:
        raise RotationError("current generation has no retained owner allocation")
    record = decode_json(require_anchor(context, oid, closing))
    if require_rotation and (type(record) is not dict or type(record.get("transition")) is not dict
                             or record['transition'].get("transition_kind") != "rotation"):
        raise RotationError("the declared failed allocation must be one original rotation")
    validated = validate_epoch(context, record, epoch, closing=closing)
    if closing is not None:
        _retain_ref(closing, epoch_ref(context, epoch), oid)
        source = record['prepared']['predecessor']
        _retain_ref(closing, source['receipt_ref'], source['receipt_oid'])
        transition = record['transition']
        if transition['transition_kind'] == 'recovery':
            token = transition['failed_transition_receipt_ref_oid']
            receipt = split_receipt_token(context, token)[1] if token else None
            _retain_ref(closing, receipt_ref(context, transition['failed_transition_epoch']), receipt)
            for retained in (receipt, record['failed_pointer_oid']):
                if retained:
                    require_anchor(context, retained, closing)
    if 'progress_review' in record:
        for retained in _progress_evidence(record['progress_review']):
            require_anchor(context, retained, closing)
    if record['schema'] == 'implementaudit.c02-correction-epoch.v1':
        require_anchor(context, record['c02_admission']['source_oid'], closing)
        require_anchor(context, record['c02_admission']['grant_oid'], closing)
    return validated, oid


def publication_ref(context, epoch):
    return epoch_ref(context, epoch) + "-publication"


def _typed_publication_ref(context, epoch):
    epoch_number(epoch)
    return f"refs/implementaudit/typed-pair-publications/{context['controller']}/{epoch}"


def read_publication(context, record, epoch_oid, *, absent=False):
    transition = record['transition']
    ref = publication_ref(context, transition['continuity_epoch'])
    oid = read_ref(context['repo'], ref)
    if oid is None:
        if absent:
            return None, None
        raise RotationError("generation has no exact retained publication intent")
    intent = decode_json(require_anchor(context, oid))
    expected = {"schema": "implementaudit.rotation-publication.v1", "controller": context['controller'],
                "claim_id": context['claim_id'], "run_root_identity": context['run_root_identity'],
                "continuity_epoch": transition['continuity_epoch'], "epoch_oid": epoch_oid,
                "pointer_ref": context['pointer_ref'], "expected_pointer_oid": record['expected_pointer_oid']}
    if type(intent) is not dict or set(intent) != set(expected) | {"pointer_oid"}:
        raise RotationError("publication intent schema is malformed")
    if any(intent[key] != value for key, value in expected.items()):
        raise RotationError("publication intent changed its epoch, owner or expected-old")
    pointer = _read_pointer(context, intent['pointer_oid'])
    for key in ("continuity_epoch", "projection_generation_id", "invalidation_oid", "predecessor_receipt_ref_oid"):
        if pointer[key] != transition[key]:
            raise RotationError("publication intent substituted its allocated successor")
    require_anchor(context, intent['pointer_oid'])
    return intent, oid


def verify_generation(context, pointer):
    validate_pointer(context, pointer)
    result = projection_helper().read_canonical_generation(context['repo'], context['run_root'], pointer)
    _check_generation_files(context, pointer, result)
    return result


def _check_generation_files(context, pointer, result):
    generation = context['run_root'] / "state-generations" / pointer['projection_generation_id']
    safe_chain(generation)
    for role in ("state", "roadmap"):
        path = Path(result[role + "_path"])
        if path != generation / (role.upper() + ".md"):
            raise RotationError("helper returned a component outside immutable generation custody")
        raw = read_regular(path)
        if raw != result[role + "_bytes"] or _sha256(raw) != pointer[role + "_sha256"]:
            raise RotationError("canonical component readback mismatch")
    for name, key, manifest in (("protected-state.json", "protected_manifest_sha256", "protected_manifest"),
                                ("archive-manifest.json", "archive_manifest_sha256", "archive_manifest")):
        raw = read_regular(generation / name)
        if (not raw.endswith(b"\n") or _sha256(raw) != pointer[key]
                or decode_json(raw[:-1]) != result[manifest]):
            raise RotationError("canonical manifest readback mismatch")


def _verify_generation_with_retention_v1(context, pointer, prepared):
    """One fixed-owner generation read and its complete retained ref census."""
    validate_pointer(context, pointer)
    helper = projection_helper()
    reader = getattr(helper, 'read_canonical_generation_with_retention_v1', None)
    if not callable(reader):
        raise RotationError('selected projection helper lacks the generation retention companion')
    evidence = reader(context['repo'], context['run_root'], pointer)
    if type(evidence) is not dict or set(evidence) != {'generation', 'retention_guards'}:
        raise RotationError('generation retention companion result is malformed')
    result = evidence['generation']
    if (type(result) is not dict or set(result) != {'state_bytes', 'roadmap_bytes', 'protected_manifest',
            'archive_manifest', 'state_path', 'roadmap_path'}
            or any(type(result[role + '_bytes']) is not bytes or not isinstance(result[role + '_path'], (str, Path))
                   for role in ('state', 'roadmap'))
            or any(type(result[name]) is not dict for name in ('protected_manifest', 'archive_manifest'))):
        raise RotationError('generation retention companion pair is malformed')
    _check_generation_files(context, pointer, result)
    guards = _checked_archive_retention_guards_v1(context, prepared, evidence['retention_guards'])
    return result, guards


def receipt_matches_pointer(context, receipt, pointer, pointer_oid):
    expected = {"schema": RECEIPT_SCHEMA, "pointer_ref": context['pointer_ref'], "pointer_oid": pointer_oid}
    expected.update({key: pointer[key] for key in ("controller", "claim_id", "run_root_identity", "continuity_epoch",
                     "invalidation_oid", "state_sha256", "roadmap_sha256", "protected_manifest_sha256",
                     "archive_manifest_sha256", "exact_next_action", "predecessor_receipt_ref_oid")})
    if receipt != expected:
        raise RotationError("v3 receipt does not join the exact pointer and pair")


def _marker_binding(context, marker_oid):
    row = tsv(read_blob(context['repo'], marker_oid), 10, terminal_lf=False)
    if (row[:4] != [MARKER_SCHEMA, context['controller'], context['claim_id'], context['run_root_identity']]
            or row[5:7] != [context['pointer_ref'], POINTER_SCHEMA] or row[9] != "true"
            or row[7] != receipt_ref(context, row[4]) or not OID.fullmatch(row[8])):
        raise RotationError("permanent first-migration marker is malformed")
    return row


def verify_marker(context, marker_oid, current_pointer, closing=None):
    row = _marker_binding(context, marker_oid)
    receipt = read_receipt(context, row[7] + "@" + row[8])
    if receipt['schema'] != RECEIPT_SCHEMA:
        raise RotationError("migration marker is not bound to an original v3 receipt")
    pointer = _read_pointer(context, receipt['pointer_oid'])
    receipt_matches_pointer(context, receipt, pointer, receipt['pointer_oid'])
    if pointer['continuity_epoch'] != row[4] or epoch_number(row[4]) > epoch_number(current_pointer['continuity_epoch']):
        raise RotationError("migration marker is ahead of current generation")
    for oid in (marker_oid, row[8], receipt['pointer_oid'], pointer['invalidation_oid']):
        require_anchor(context, oid, closing)
    genesis, _ = read_epoch(context, pointer['continuity_epoch'], closing=closing)
    if genesis['expected_marker_oid'] is not None:
        raise RotationError("permanent marker does not name a first migration")
    return row


def _read_generation_evidence_v1(context, observed, *, current=False, _current_read=None):
    """Exact immutable receipt/pointer history; this private read grants no currentness."""
    if observed['pointer'] is None:
        raise RotationError("STOP_NO_ROOT_FALLBACK: marker without current pointer")
    pointer = _read_pointer(context, observed['pointer'])
    if (current or _current_read is not None) and pointer['invalidation_oid'] != observed['invalidation']:
        raise RotationError("current generation is stale after a newer boundary")
    if observed['marker'] is None:
        raise RotationError("FIRST_MIGRATION_INCOMPLETE: no ordinary currentness before marker")
    closing = {}
    record, epoch_oid = read_epoch(context, pointer['continuity_epoch'], closing=closing)
    intent, intent_oid = read_publication(context, record, epoch_oid)
    if intent['pointer_oid'] != observed['pointer']:
        raise RotationError("current pointer is not the exact retained publication intent")
    transition = record['transition']
    if not _matches_transition(pointer, transition):
        raise RotationError('pointer is not the allocated owner transition')
    if (_git_text(context['repo'], "rev-parse", "HEAD") != transition['head']
            or _git_text(context['repo'], "rev-parse", "HEAD^{tree}") != transition['tree']):
        raise RotationError("candidate HEAD or tree changed after continuity admission")
    pred = read_receipt(context, pointer['predecessor_receipt_ref_oid'])
    expected_predecessor_epoch = (transition['failed_transition_epoch'] if transition['failed_transition_receipt_ref_oid']
                                  else record['prepared']['predecessor']['continuity_epoch'])
    if pred['continuity_epoch'] != expected_predecessor_epoch:
        raise RotationError("source receipt is not the archived predecessor")
    prepared = record['prepared']
    if _archive_mismatch(context, pointer, prepared):
        raise RotationError("pointer is not bound to its original retained archive")
    pair, history_guards = _verify_generation_with_retention_v1(context, pointer, prepared)
    ref = pointer['expected_receipt_ref_schema']['ref']
    oid = read_ref(context['repo'], ref)
    if oid is None:
        raise RotationError("current generation has no terminal v3 receipt")
    receipt_matches_pointer(context, read_receipt(context, ref + "@" + oid), pointer, observed['pointer'])
    if record['expected_marker_oid'] is None:
        # At genesis the joined epoch, receipt, pointer and invalidation
        # are the marker's own evidence. All four anchors close below.
        marker = _marker_binding(context, observed['marker'])
        if marker[4] != pointer['continuity_epoch'] or marker[8] != oid:
            raise RotationError("first terminal JOIN marker must name this terminal receipt")
    else:
        marker = verify_marker(context, observed['marker'], pointer, closing)
        if record['expected_marker_oid'] != observed['marker']:
            raise RotationError("permanent migration marker was replaced")
    anchors = {anchor_ref(context, value): value for value in (
        observed['pointer'], observed['marker'], observed['invalidation'], pointer['invalidation_oid'],
        oid, epoch_oid, prepared['predecessor']['receipt_oid'])}
    if not refs_match(context['repo'], anchors):
        raise RotationError("historical object lacks its exact retained anchor")
    for retained in anchors.values():
        read_blob(context['repo'], retained)
    # Recheck every retained anchor after opening the objects, including
    # the publication intent and the first migration's historical evidence.
    closing.update(anchors)
    closing[anchor_ref(context, intent_oid)] = intent_oid
    closing.update(history_guards)
    closing['HEAD'] = transition['head']
    closing[publication_ref(context, pointer['continuity_epoch'])] = intent_oid
    _retain_ref(closing, marker[7], marker[8])
    _retain_ref(closing, ref, oid)
    verify_custody(context)
    if authorities(context) != observed or not refs_match(context['repo'], closing):
        raise RotationError("currentness authorities changed during readback")
    result = dict(pair, pointer=pointer, pointer_oid=observed['pointer'], marker_oid=observed['marker'],
                  receipt_token=ref + "@" + oid, epoch_oid=epoch_oid)
    if _current_read is not None:
        # Output from this completed owner JOIN, never supplied evidence. The
        # private witness is admitted by require_current_generation_join_v1.
        _current_read._capture_join_v1(_CURRENT_GENERATION_ISSUER_V1, context, result,
            observed, record, closing)
    return result


@_scoped_git
def require_current_generation_join_v1(context, *, _current_read=None):
    # Return unused compiler heap before the bounded read. Peak RSS never resets.
    if sys.platform == 'linux':
        import ctypes
        trim = getattr(ctypes.CDLL(None), 'malloc_trim', None)
        if trim:
            trim(ctypes.c_size_t(0))
    with _current_join_reference_scope_v1(context['repo']):
        if _current_read is not None:
            _check_current_generation_mint_v1(_current_read, context)
        return _read_generation_evidence_v1(context, managed(context), current=True, _current_read=_current_read)


@contextlib.contextmanager
def native_lock(path, *, blocking):
    """A checked process-owned one-byte gate; process death releases the lease."""
    if _WINDOWS is not None:
        with _WINDOWS.lock(path, blocking=blocking):
            yield
        return
    path = Path(path)
    with DirectoryPin(path.parent, create=True) as directory:
        flags = os.O_RDWR | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NONBLOCK", 0)
        created = False
        before = None
        try:
            fd = os.open(path.name, flags | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory.fd)
            created = True
        except FileExistsError:
            before = os.stat(path.name, dir_fd=directory.fd, follow_symlinks=False)
            if (unsafe(before) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size != 1):
                raise CustodyError("coordination gate is not a single-link one-byte regular file")
            fd = os.open(path.name, flags, dir_fd=directory.fd)
        locked = False
        try:
            opened = os.fstat(fd)
            if not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1 or unsafe(opened):
                raise CustodyError("coordination gate opened an unsafe object")
            if before is not None and snapshot(before) != snapshot(opened):
                raise CustodyError("coordination gate changed while opening")
            directory.verify()
            if created:
                if opened.st_size != 0 or os.write(fd, b"\0") != 1:
                    raise CustodyError("coordination gate creation was incomplete")
                os.fsync(fd)
                opened = os.fstat(fd)
            os.lseek(fd, 0, os.SEEK_SET)
            if os.read(fd, 2) != b"\0":
                raise CustodyError("coordination gate has an unsupported format")
            identity = snapshot(opened)
            def verify():
                directory.verify()
                current = os.stat(path.name, dir_fd=directory.fd, follow_symlinks=False)
                if snapshot(current) != identity or snapshot(os.fstat(fd)) != identity:
                    raise CustodyError("coordination gate was replaced or changed")
            verify()
            import fcntl
            deadline = time.monotonic() + (30 if blocking else 0)
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    locked = True
                    break
                except OSError as exc:
                    if exc.errno not in {errno.EAGAIN, errno.EACCES, errno.EDEADLK}:
                        raise
                    if not blocking or time.monotonic() >= deadline:
                        raise RotationError("another owner holds the rotation or namespace lease") from exc
                    time.sleep(0.02)
            verify()
            yield
            verify()
        finally:
            if locked:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)


_RECEIVING_LEASE = contextvars.ContextVar('current_receiving_lease', default=None)


@contextlib.contextmanager
def rotation_lease(context):
    common = Path(_git_text(context['repo'], "rev-parse", "--path-format=absolute", "--git-common-dir"))
    safe_chain(common)
    # This shared Git-common lease serializes rotations across linked worktrees.
    # Native boundaries take only namespace.gate and therefore can preempt it.
    with native_lock(common / "implementaudit-r0039-rotation.gate", blocking=False), contextlib.ExitStack() as stack:
        stack.callback(_RECEIVING_LEASE.reset, _RECEIVING_LEASE.set((context, {}, stack)))
        yield


def namespace_gate(context):
    return native_lock(context['repo'] / ".IMPLEMENTAUDIT/.r36-locks/namespace.gate", blocking=True)


class RetainedInputs:
    """Retain source file and ancestor handles across F2 and authority writes."""
    def __init__(self, paths):
        self.items = []
        try:
            for path in paths:
                pinned = PinnedFile(path)
                self.items.append([pinned, None])
                self.items[-1][1] = hashlib.sha256(pinned.read()).digest()
            self.verify()
        except BaseException:
            self.close()
            raise

    def verify(self):
        for pinned, digest in self.items:
            # The POSIX read itself checks the held chain before and after I/O.
            if pinned.native is not None:
                pinned.verify()
            if hashlib.sha256(pinned.read()).digest() != digest:
                raise CustodyError("retained source bytes drifted")

    def close(self):
        for pinned, _ in self.items:
            pinned.close()
        self.items = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        try:
            if exc_type is None:
                self.verify()
        finally:
            self.close()


class CASFailure(RotationError):
    pass


class _NativePublicationInputs:
    """Compose source custody with the selected native owner's live checkpoints.

    Checkpoint races are UNKNOWN, never a successful native qualification. The
    fixed producer must also supply exclusive host custody and its atomic source
    revision integration before production admission; this wrapper grants none.
    """
    def __init__(self, retained, native_guard):
        self.retained, self.native_guard = retained, native_guard

    def verify(self):
        self.retained.verify()
        self.native_guard.verify()

    def ref_guards_v1(self):
        return self.native_guard.ref_guards_v1()

    def verified_ref_guards_v1(self):
        """One retained/native preflight; guard extraction performs verification."""
        self.retained.verify()
        return self.ref_guards_v1()

    def before_effect(self):
        self.verify()
        return self.native_guard.before_effect()

    def after_effect(self, checkpoint):
        self.native_guard.after_effect(checkpoint)
        self.retained.verify()


def write_blob(context, raw):
    _check_forwarded_owner_operation_v1()
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise RotationError("authority blob is outside bounded bytes")
    oid = _git_text(context['repo'], "hash-object", "-w", "--stdin", input_bytes=raw)
    if read_blob(context['repo'], oid) != raw:
        raise RotationError("written authority blob failed exact readback")
    _check_forwarded_owner_operation_v1()
    return oid


def retention_updates(context, oids):
    updates = {}
    for oid in sorted(set(item for item in oids if item is not None and item != "none")):
        read_blob(context['repo'], oid)
        ref = anchor_ref(context, oid)
        old = read_ref(context['repo'], ref)
        if old not in (None, oid):
            raise RotationError("retained object anchor was substituted")
        if old is None:
            updates[ref] = (oid, None)
    return updates


def update_refs(context, updates, guards, *, observation=None, claim_recheck=None, claim_started=None):
    """One expected-old Git transaction; classify effect by exact readback.

    The short gate cooperates with original main writers. The Git verify commands
    also fence concurrent ref writers that do not take that gate. No environment
    variable is treated as evidence of ownership or an already-held lock.
    """
    _check_forwarded_owner_operation_v1()
    repo = context['repo']
    guards = dict(guards, **_dependency_refs(context))
    if set(updates) & set(guards):
        raise RotationError("transaction contains overlapping guard and mutation refs")
    for ref, (new, old) in updates.items():
        ref_path(repo, ref)
        if not OID.fullmatch(new) or (old is not None and not OID.fullmatch(old)):
            raise RotationError("transaction OID is malformed")
    with namespace_gate(context):
        if isinstance(observation, _NativePublicationInputs):
            source_guards = observation.verified_ref_guards_v1()
            if set(source_guards) & set(updates) or any(
                    ref in guards and guards[ref] != oid for ref, oid in source_guards.items()):
                raise RotationError("native source/grant ref overlaps or conflicts with canonical CAS")
            guards = dict(guards, **source_guards)
        elif observation is not None:
            observation.verify()
        expected = dict(guards)
        expected.update({ref: old for ref, (_, old) in updates.items()})
        if not refs_match(repo, expected):
            raise CASFailure("expected-old authority or namespace guard changed")
        chunks = [b"start\0"]
        for ref, oid in sorted(guards.items()):
            if ref == "HEAD" and oid is not None and oid != ZERO:
                # A committed verify can log HEAD as deleted. Keep both locks
                # and log the unchanged value using the same expected old OID.
                if type(oid) is not str or not OID.fullmatch(oid):
                    raise RotationError("invalid HEAD guard")
                chunks.append(b"update HEAD\0" + (oid.encode() + b"\0") * 2)
            else:
                chunks.append(b"verify " + ref.encode() + b"\0" + (oid or ZERO).encode() + b"\0")
        for ref, (new, old) in sorted(updates.items()):
            chunks.append(b"update " + ref.encode() + b"\0" + new.encode() + b"\0" + (old or ZERO).encode() + b"\0")
        chunks.extend((b"prepare\0", b"commit\0"))
        failure = None
        checkpoint = (observation.before_effect()
                      if isinstance(observation, _NativePublicationInputs) else None)
        cas_attempted = False
        try:
            if claim_recheck is not None:
                claim_recheck()
            _check_forwarded_owner_operation_v1()
            if '_receiving' in context and _receiving_guard(context).items() - guards.items():
                raise CASFailure('receiving decision changed')
            if claim_started is not None:
                claim_started()
            try:
                cas_attempted = True
                result = git_process(repo, "update-ref", "--stdin", "-z", input_bytes=b"".join(chunks))
                if result.returncode:
                    failure = CASFailure("Git refused the expected-old transaction")
            except RotationError as exc:
                failure = exc
        finally:
            if checkpoint is not None:
                observation.after_effect(checkpoint)
            if claim_recheck is not None and cas_attempted:
                try:
                    claim_recheck()
                except Exception as exc:
                    raise NativeClaimUncertain('claim CAS attempted with uncertain cutoff, reconcile before retry') from exc
        # A process exit code alone never establishes whether publication landed.
        after = read_refs(repo, expected)
        landed = all(after[ref] == new for ref, (new, _) in updates.items())
        intact = all(after[ref] == oid for ref, oid in guards.items())
        if not landed or not intact:
            raise CASFailure("publication did not have one exact verified effect") from failure
        if observation is not None:
            observation.verify()
        _check_forwarded_owner_operation_v1()


# Transient synchronization owned by the EXISTING producer. Not an issuer,
# currentness store, service, or alternate ref writer. No ResetEvent operation.
def _native_sync_api_v1():
    if os.name != 'nt':
        raise RotationError('native cancellation requires the qualified Windows host')
    import ctypes
    from ctypes import wintypes as W
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    declarations = {
        'CreateEventW': (W.HANDLE, (ctypes.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR)),
        'SetEvent': (W.BOOL, (W.HANDLE,)),
        'WaitForSingleObject': (W.DWORD, (W.HANDLE, W.DWORD)),
        'CloseHandle': (W.BOOL, (W.HANDLE,)),
        'OpenProcess': (W.HANDLE, (W.DWORD, W.BOOL, W.DWORD)),
        'GetCurrentProcess': (W.HANDLE, ()),
        'DuplicateHandle': (W.BOOL, (W.HANDLE, W.HANDLE, W.HANDLE,
                          ctypes.POINTER(W.HANDLE), W.DWORD, W.BOOL, W.DWORD)),
    }
    for name, (restype, argtypes) in declarations.items():
        function = getattr(k, name)
        function.restype, function.argtypes = restype, argtypes
    return ctypes, W, k


class NativeCancellationSignalV1:
    """Sticky unnamed manual-reset event; only the producer receives modify rights."""
    def __init__(self, reservation_id):
        self.c, self.W, self.k = _native_sync_api_v1()
        self.handle = self.k.CreateEventW(None, True, False, None)
        if not self.handle:
            raise RotationError('native producer cancellation event is unavailable')
        self.descriptor = {'schema': 'implementaudit.native-cancellation.v1',
            'producer_process': native_process_identity_v1(os.getpid()),
            'event_handle': int(self.handle), 'reservation_id': reservation_id}

    def signal(self):
        # FIRST action at every ingress/revocation hook. No reservation lock,
        # file/Git read, namespace gate, or currentness operation precedes this.
        if not self.handle or not self.k.SetEvent(self.handle):
            raise RotationError('native cancellation signal failed; contain owned host')

    def check(self):
        if not self.handle or self.k.WaitForSingleObject(self.handle, 0) != 258:
            raise RotationError('native producer reservation is already cancelled or closed')

    def close(self):
        # Explicit disposal only after durable terminalization / consumer exit.
        # Closing is never a reset and never makes an old reservation usable.
        handle, self.handle = self.handle, None
        if handle and not self.k.CloseHandle(handle):
            raise RotationError('native cancellation producer handle cleanup failed')


class NativeCancellationWaitV1:
    """Duplicate the exact live producer object with SYNCHRONIZE rights only.

    Numeric JSON is not a capability: producer PID/birth/image is independently
    checked, DuplicateHandle obtains the actual object from that process, and
    NtQueryObject verifies Event type. The successful durable CLAIMED CAS binds
    the exact consuming PID/birth and transaction. Other consumers cannot reset
    this event and cannot replay CLAIMED after that executor exits.
    """
    def __init__(self, descriptor, producer_process, reservation_id):
        self.c, self.W, self.k = _native_sync_api_v1()
        self.handle = None
        if (type(descriptor) is not dict or set(descriptor) !=
                {'schema', 'producer_process', 'event_handle', 'reservation_id'}
                or descriptor['schema'] != 'implementaudit.native-cancellation.v1'
                or descriptor['producer_process'] != producer_process
                or descriptor['reservation_id'] != reservation_id
                or type(descriptor['event_handle']) is not int or not 0 < descriptor['event_handle'] < 2**64
                or native_process_identity_v1(producer_process['pid']) != producer_process):
            raise RotationError('native cancellation descriptor is unbound or stale')
        self.producer_process = dict(producer_process)
        process = self.k.OpenProcess(0x0040 | 0x1000, False, producer_process['pid'])
        if not process:
            raise RotationError('native cancellation producer cannot be held')
        try:
            duplicate = self.W.HANDLE()
            # Deliberately no EVENT_MODIFY_STATE, no DUPLICATE_SAME_ACCESS,
            # and no inheritable handle. The child can only wait/check.
            if not self.k.DuplicateHandle(process, descriptor['event_handle'], self.k.GetCurrentProcess(),
                    self.c.byref(duplicate), 0x00100000, False, 0):
                raise RotationError('native cancellation object cannot be duplicated')
            self.handle = duplicate.value
        finally:
            self.k.CloseHandle(process)
        try:
            self._event_type()
            self.check()
        except BaseException:
            self.close()
            raise

    def _event_type(self):
        c = self.c
        class UnicodeString(c.Structure):
            _fields_ = [('length', self.W.USHORT), ('maximum', self.W.USHORT), ('buffer', c.c_void_p)]
        query = c.WinDLL('ntdll').NtQueryObject
        query.argtypes = (self.W.HANDLE, self.W.ULONG, c.c_void_p, self.W.ULONG, c.POINTER(self.W.ULONG))
        query.restype = c.c_long
        buffer = c.create_string_buffer(4096)
        needed = self.W.ULONG()
        if query(self.handle, 2, buffer, len(buffer), c.byref(needed)) != 0:
            raise RotationError('native cancellation object type unavailable')
        name = UnicodeString.from_buffer(buffer)
        start = c.addressof(buffer)
        if (name.length % 2 or not start <= (name.buffer or 0) <= start + len(buffer) - name.length
                or c.wstring_at(name.buffer, name.length // 2) != 'Event'):
            raise RotationError('native cancellation handle is not an Event')

    def check(self):
        # Check the independent sticky signal BEFORE slower process/ref reads.
        if not self.handle or self.k.WaitForSingleObject(self.handle, 0) != 258:
            raise RotationError('native reservation cancelled or cancellation handle invalid')
        if native_process_identity_v1(self.producer_process['pid']) != self.producer_process:
            raise RotationError('native cancellation producer died or was replaced')
        if self.k.WaitForSingleObject(self.handle, 0) != 258:
            raise RotationError('native reservation cancelled during liveness read')

    def close(self):
        handle, self.handle = self.handle, None
        if handle and not self.k.CloseHandle(handle):
            raise RotationError('native cancellation consumer handle cleanup failed')


def native_held_image_sha256_v1(pinned):
    """Hash the existing held descriptor in <=1MiB buffers; never read() the image."""
    pinned.verify()
    fd = pinned.native.fd if pinned.native is not None else pinned.fd
    expected_size = os.fstat(fd).st_size
    if not 0 <= expected_size <= 512 * 1024 * 1024:
        raise RotationError('native image exceeds the admitted file bound')
    os.lseek(fd, 0, os.SEEK_SET)
    digest, count = hashlib.sha256(), 0
    while True:
        chunk = os.read(fd, 1024 * 1024)
        if not chunk:
            break
        count += len(chunk)
        if count > expected_size:
            raise RotationError('native image grew during streaming hash')
        digest.update(chunk)
    pinned.verify()
    if count != expected_size or os.fstat(fd).st_size != expected_size:
        raise RotationError('native image changed during streaming hash')
    return digest.hexdigest()


# Reuse only the existing claim's completed predecessor read inside its SAME
# operation/custody. This is not producer admission or a currentness cache.
_NATIVE_PREDECESSOR_BINDING_V1 = None


def _verify_claim_load_identity_v1():
    path = Path(__file__).absolute()
    raw = read_regular(path, max_bytes=512 * 1024)
    if (str(path), len(raw), _sha256(raw)) != _CLAIM_LOAD_IDENTITY_V1:
        raise RotationError('executing claim source differs from its bound load identity')
    return raw


_CURRENT_GENERATION_ISSUER_V1 = object()
_CURRENT_GENERATION_READ_V1 = contextvars.ContextVar('claim_current_generation_read_v1', default=None)


_CURRENT_JOIN_REF_SCOPE_V1 = contextvars.ContextVar('current_join_ref_scope_v1', default=None)


def _verify_current_join_ref_scope_v1(repo, selected):
    if (type(selected) is not tuple or len(selected) != 4
            or _CURRENT_JOIN_REF_SCOPE_V1.get() is not selected
            or selected[0] != Path(repo).absolute()
            or selected[1] is None
            or selected[1] is not _CUSTODY._GIT_SCOPE.get()
            or selected[1].repo != selected[0]
            or selected[2] != threading.get_ident()
            or type(selected[3]) is not PinnedFile
            or selected[3].path != Path(__file__).absolute().with_name('canonical_custody.py')):
        raise CustodyError('current JOIN ref census escaped its actual owner custody')
    # The existing loader admits these exact bytes before executing or reusing
    # the digest-named module. Keep that same source held throughout this JOIN.
    if _sha256(selected[3].read()) != _CUSTODY.__name__[len('_canonical_custody_'):]:
        raise CustodyError('current JOIN ref census custody source differs from its admitted module')


@contextlib.contextmanager
def _current_join_reference_scope_v1(repo):
    if os.name != 'posix':
        yield
        return
    scope = _CUSTODY._GIT_SCOPE.get()
    if scope is None or scope.repo != Path(repo).absolute():
        raise CustodyError('current JOIN ref census requires its existing owner Git scope')
    with PinnedFile(Path(__file__).absolute().with_name('canonical_custody.py'), max_bytes=65536) as held:
        selected = (Path(repo).absolute(), scope, threading.get_ident(), held)
        token = _CURRENT_JOIN_REF_SCOPE_V1.set(selected)
        try:
            _verify_current_join_ref_scope_v1(repo, selected)
            yield
        finally:
            try:
                _verify_current_join_ref_scope_v1(repo, selected)
            finally:
                _CURRENT_JOIN_REF_SCOPE_V1.reset(token)


def _current_join_ref_census_v1(repo, refs):
    selected = _CURRENT_JOIN_REF_SCOPE_V1.get()
    _verify_current_join_ref_scope_v1(repo, selected)
    reader = _PosixCurrentGenerationRefScopeV1(selected[1])
    try:
        return reader.refs(refs)
    finally:
        try:
            reader.close()
        finally:
            _verify_current_join_ref_scope_v1(repo, selected)


class _PosixCurrentGenerationRefScopeV1(_CUSTODY.GitReadScope):
    """One current-read fence on held POSIX routing inputs. The substrate
    still checks ref syntax, Git bounds and both population observations.
    Public readers and object handling are unchanged."""
    def __init__(self, owner_scope):
        if (os.name != 'posix' or owner_scope is None
                or _CUSTODY._GIT_SCOPE.get() is not owner_scope):
            raise CustodyError('current ref observation lacks its active owner Git custody')
        super().__init__(owner_scope.repo, owner_scope.executable, owner_scope.environment)
        self._owner_scope, self._owner_thread = owner_scope, threading.get_ident()

    def _native_ref_custody(self):
        if (_CUSTODY._GIT_SCOPE.get() is not self._owner_scope
                or threading.get_ident() != self._owner_thread):
            raise CustodyError('current ref observation escaped its owner Git custody')
        result, rows = self._begin_routes(CustodyError, 'current')
        if result is None:
            return
        common, git_dir = Path(rows[0]), Path(rows[1])
        for path in dict.fromkeys((self.repo, common, git_dir)):
            self.native_handles.append(DirectoryPin(path))
        # The same routing inputs as the existing native reader stay held.
        # Only genuine absence is optional; aliases and special files refuse.
        for path in (self.repo / '.git', git_dir / 'commondir', common / 'config'):
            required = path == self.repo / '.git' or path == git_dir / 'commondir' and git_dir != common
            try:
                held = DirectoryPin(path)
            except FileNotFoundError:
                if required:
                    raise CustodyError('Git routing input disappeared before custody')
                continue
            except NotADirectoryError:
                try:
                    held = PinnedFile(path, max_bytes=64 * 1024 * 1024)
                except FileNotFoundError:
                    if required:
                        raise CustodyError('Git routing input changed during custody')
                    continue
            self.native_handles.append(held)
        self._finish_routes(result, common, CustodyError, 'current', 'current ref')

    def _loose_refs(self, refs):
        # Share only pinned ancestry within this half of a bounded census.
        result = {}
        with contextlib.ExitStack() as stack:
            parents = {}, stack
            for ref in refs:
                try:
                    with PinnedFile(self.common / ref, max_bytes=4096, _parents=parents) as held:
                        result[ref] = held.read()
                except FileNotFoundError:
                    result[ref] = None
        return result

    @staticmethod
    def optional_file(path, maximum):
        try:
            return read_regular(path, max_bytes=maximum)
        except FileNotFoundError:
            return None


class _CurrentGenerationReadV1:
    """Borrow one actual original14 JOIN inside owner custody. No serialized
    credential, callback or cache. Opening and closing use separate JOINs."""
    __slots__ = ('_context', '_scope', '_thread', '_namespace', '_retained', '_joined',
                 '_guards', '_tree', '_current', '_closed', '_generation', '_seal')

    def __init__(self, issuer, context, retained, generation):
        if issuer is not _CURRENT_GENERATION_ISSUER_V1 or type(retained) is not RetainedInputs:
            raise RotationError('current generation observation requires its actual source owner')
        self._context = dict(context)
        self._scope, self._thread = _CUSTODY._GIT_SCOPE.get(), threading.get_ident()
        # The existing fixed BSO loader executes exact bytes in an unregistered
        # ModuleType. Bind that actual executing globals/class instance rather
        # than adding a new sys.modules registration or inter-call cache.
        self._namespace = globals()
        if (self._scope is None or self._scope.repo != context['repo'].absolute()
                or type(self) is not _CurrentGenerationReadV1):
            raise RotationError('current generation observation lacks existing owner Git custody')
        self._retained, self._generation = retained, generation
        self._joined = self._guards = self._tree = self._current = None
        self._seal = None
        self._closed = False

    def _identity_v1(self):
        value = dict(self._joined)
        for role in ('state', 'roadmap'):
            raw = value[role + '_bytes']
            value[role + '_bytes'] = [len(raw), _sha256(raw)]
            value[role + '_path'] = str(value[role + '_path'])
        return hashlib.sha256(canonical([value, self._guards, self._tree,
                                        self._current.decode('utf-8', 'strict')])).digest()

    def _physical_v1(self):
        if (self._closed or _CURRENT_GENERATION_READ_V1.get() is not self
                or self._thread != threading.get_ident() or _CUSTODY._GIT_SCOPE.get() is not self._scope
                or self._namespace is not globals() or type(self) is not _CurrentGenerationReadV1
                or type(self._retained) is not RetainedInputs):
            raise RotationError('current generation observation escaped its owner invocation')
        if self._joined is not None and self._identity_v1() != self._seal:
            raise RotationError('provisional current generation observation was mutated')
        held = {item.path: digest.hex() for item, digest in self._retained.items}
        required = set(retained_generation_paths(self._context, self._generation))
        if (not required.issubset(held)
                or held.get(Path(__file__).absolute()) != _CLAIM_LOAD_IDENTITY_V1[2]
                or held.get(Path(__file__).absolute().with_name('canonical_custody.py'))
                    != _CUSTODY.__name__[len('_canonical_custody_'):]):
            raise RotationError('current generation observation has no retained exact source and pair')
        self._retained.verify()

    def _capture_join_v1(self, issuer, context, joined, observed, record, history_guards):
        if issuer is not _CURRENT_GENERATION_ISSUER_V1:
            raise RotationError('foreign current generation observation issuer')
        _check_current_generation_mint_v1(self, context)
        pointer, transition = joined['pointer'], record['transition']
        if self._generation != context['run_root'] / 'state-generations' / pointer['projection_generation_id']:
            raise RotationError('current generation changed before retained owner observation')
        receipt = read_receipt(context, joined['receipt_token'])
        receipt_matches_pointer(context, receipt, pointer, joined['pointer_oid'])
        invalidation = invalidation_record(context, pointer['invalidation_oid'])
        if receipt['schema'] != RECEIPT_SCHEMA or invalidation is None:
            raise RotationError('current generation observation requires an original14 current boundary')
        guards = dict(history_guards)
        guards.update(owner_guards(context, observed))
        current = {'controller_id':context['controller'], 'repository_identity':str(context['repo']),
            'explicit_run_root':str(context['run_root']), 'claim_id':context['claim_id'],
            'continuity_receipt':joined['receipt_token'], 'continuity_generation':pointer['continuity_epoch'],
            'controller_record_oid':context['controller_oid'], 'boundary_kind':invalidation['boundary'],
            'boundary_event_id':invalidation['event'], 'next_action':pointer['exact_next_action']}
        # Keep the one existing JOIN result, not a second archive or byte buffer.
        # Bytes are immutable; consumers receive defensive copies of its mappings.
        self._joined, self._guards, self._tree = joined, guards, transition['tree']
        self._current = canonical(current)
        self._seal = self._identity_v1()
        self.verify_v1()

    def verify_v1(self):
        self._physical_v1()
        if self._joined is None or self._guards is None or self._current is None:
            raise RotationError('current generation observation has no completed owner JOIN')
        if os.name == 'posix':
            # This fresh adapter exists only for this one sealed ref census.
            # Close all routing handles even on refusal; no values or Git
            # processes survive into another fence or current-generation read.
            selected = _PosixCurrentGenerationRefScopeV1(self._scope)
            try:
                observed = selected.refs([name for name in self._guards if name != 'HEAD'])
            finally:
                selected.close()
            if 'HEAD' in self._guards:
                observed['HEAD'] = _git_text(self._context['repo'], 'rev-parse', 'HEAD')
        else:
            observed = read_refs(self._context['repo'], self._guards)
        if (observed != self._guards
                or _git_text(self._context['repo'], 'rev-parse', 'HEAD^{tree}') != self._tree):
            raise RotationError('current generation observation authority, history or candidate changed')
        verify_custody(self._context)

    def joined_generation_v1(self):
        self._physical_v1()
        if self._joined is None:
            raise RotationError('current generation observation has no completed owner JOIN')
        return copy.deepcopy(self._joined)

    def current_controller_bytes_v1(self):
        self._physical_v1()
        if self._current is None:
            raise RotationError('current generation observation has no current controller projection')
        return self._current

    def _close_v1(self, issuer):
        if issuer is not _CURRENT_GENERATION_ISSUER_V1:
            raise RotationError('foreign current generation observation close')
        self._closed = True
        self._retained = self._joined = self._guards = self._current = self._seal = None


def _check_current_generation_mint_v1(read, context):
    if type(read) is not _CurrentGenerationReadV1 or read._context != context or read._joined is not None:
        raise RotationError('current generation observation cannot accept supplied or reused JOIN evidence')
    read._physical_v1()


def _checked_current_generation_read_v1(read, context):
    if type(read) is not _CurrentGenerationReadV1 or read._context != context:
        raise RotationError('current generation observation is foreign to its fixed owner')
    read.verify_v1()
    return read


@contextlib.contextmanager
def current_generation_observation_v1(context):
    """Each original14 view holds files from before its full JOIN through use.
    The owner checks physical state, refs, candidate and currentness afresh.
    Never accept a caller's JOIN, census or controller projection."""
    _verify_claim_load_identity_v1()
    if (type(context) is not dict or _CUSTODY._GIT_SCOPE.get() is None
            or discover(context.get('controller', '')) != context):
        raise RotationError('current generation observation requires exact current owner custody')
    observed = managed(context)
    if observed['pointer'] is None:
        raise RotationError('current generation observation has no original14 pointer')
    pointer = _read_pointer(context, observed['pointer'])
    generation = context['run_root'] / 'state-generations' / pointer['projection_generation_id']
    paths = retained_generation_paths(context, generation)
    with RetainedInputs(paths) as retained:
        view = _CurrentGenerationReadV1(_CURRENT_GENERATION_ISSUER_V1, context, retained, generation)
        token = _CURRENT_GENERATION_READ_V1.set(view)
        try:
            # The completed JOIN captures and verifies this view immediately
            # before returning; no caller runs between that fence and yield.
            require_current_generation_join_v1(context, _current_read=view)
            yield view
            view.verify_v1()
        finally:
            view._close_v1(_CURRENT_GENERATION_ISSUER_V1)
            _CURRENT_GENERATION_READ_V1.reset(token)


class _NativePredecessorReadV1:
    def __init__(self, context):
        import threading
        _verify_claim_load_identity_v1()  # BEFORE the first canonical owner read.
        self._thread = threading.get_ident()
        self._scope = _CUSTODY._GIT_SCOPE.get()
        if self._scope is None or self._scope.repo != context['repo'].absolute():
            raise RotationError('native predecessor reuse requires existing claim Git custody')
        self._context = dict(context)
        # Mint only by performing the actual existing owner read. Caller JSON
        # and a matching hash cannot manufacture this operation-local witness.
        self._raw = canonical(resolve_predecessor(context))
        self._retained = None
        self._used = self._closed = False

    def predecessor(self):
        return decode_json(self._raw)

    def _physical(self):
        import threading
        if (self._closed or self._thread != threading.get_ident()
                or _CUSTODY._GIT_SCOPE.get() is not self._scope
                or type(self._retained) is not RetainedInputs):
            raise RotationError('native predecessor read escaped its existing operation custody')
        predecessor, context = self.predecessor(), self._context
        held = {item.path: digest.hex() for item, digest in self._retained.items}
        if held.get(Path(__file__).absolute()) != _CLAIM_LOAD_IDENTITY_V1[2]:
            raise RotationError('retained claim code differs from the executing load identity')
        required = set(retained_owner_paths(context))
        required.update(context['repo'] / predecessor[role + '_path'] for role in ('state', 'roadmap'))
        if not required.issubset(held) or any(
                held[context['repo'] / predecessor[role + '_path']] != predecessor[role + '_sha256']
                for role in ('state', 'roadmap')):
            raise RotationError('native predecessor owner/code or exact source bytes are not retained')
        self._retained.verify()
        fresh = _FRESH_NATIVE_OPERATION_V1.get()
        if os.name == 'posix' and fresh is not None and fresh[0] == context:
            fresh[1].verify_git_routing_v1(context,self._scope)
        else:
            self._scope._native_ref_custody()  # Exact historical Windows custody.

    def verify(self):
        if _NATIVE_PREDECESSOR_BINDING_V1 is not self:
            raise RotationError('native predecessor read is not the active existing-owner binding')
        self._physical()
        predecessor, context = self.predecessor(), self._context
        guards = dict(predecessor_guards(context, predecessor), HEAD=predecessor['head'])
        if (not refs_match(context['repo'], guards)
                or _git_text(context['repo'], 'rev-parse', 'HEAD^{tree}') != predecessor['tree']):
            raise RotationError('native predecessor live authority or candidate changed')

    def take(self, controller):
        if self._used or controller != self._context['controller']:
            raise RotationError('native predecessor read is consumed or foreign')
        self.verify()
        self._used = True
        return dict(self._context), self.predecessor()


@contextlib.contextmanager
def _native_predecessor_scope_v1(read, retained):
    """Share the actual fixed owner instance, not caller verifier functions."""
    global _NATIVE_PREDECESSOR_BINDING_V1
    if (type(read) is not _NativePredecessorReadV1 or type(retained) is not RetainedInputs
            or _NATIVE_PREDECESSOR_BINDING_V1 is not None or read._retained is not None):
        raise RotationError('native predecessor reuse requires the exact existing owner and retained input types')
    read._retained = retained
    read._physical()
    path = Path(__file__).absolute()
    raw = _verify_claim_load_identity_v1()
    name = '_native_existing_claim_receiver_' + _sha256(os.fsencode(path) + b'\0' + raw)
    module = sys.modules.get(__name__)
    if module is None or module.__dict__ is not globals() or Path(module.__file__).absolute() != path:
        raise RotationError('existing claim module identity is unavailable')
    previous = sys.modules.get(name)
    if previous is not None and previous is not module:
        raise RotationError('native predecessor cannot substitute another existing receiver instance')
    sys.modules[name] = module
    _NATIVE_PREDECESSOR_BINDING_V1 = read
    try:
        yield read
    finally:
        _NATIVE_PREDECESSOR_BINDING_V1 = None
        read._closed = True
        read._retained = None
        if previous is None:
            sys.modules.pop(name, None)


# Proposed addition to the EXISTING claim-run-rotation.py, not a new controller.
# Never select from CLI/env/STATE/caller JSON. Existing private profile adoption
# pins its provider artifact; public accepting-core bytes contain no private
# repo/issuer/episode literal. Only the governed private pin expression may vary
# from this source-owner template. Actual episode/grant data comes AFTER OPEN.
_NATIVE_SOURCE_OWNER_TEMPLATE_SHA256 = '8d6e51fcd82ab3d236c5b6707129228a73483fcb7700825c42b0fb797cef9ebf'
_NATIVE_WINDOW_TEMPLATE_SHA256 = 'b94a5a1e443beb2492aaa061aa1be50f3e541634312b7a8ebdfe8ede1e6aac23'
_NATIVE_OR_SOURCE_OWNER_TEMPLATE_SHA256 = '3d10e2cdedb66427b7dc20ac159aa493ac288f584499000515ef54adb2c3a6cd'
_NATIVE_SOURCE_OWNER_TEMPLATE_SHA256S = {_NATIVE_SOURCE_OWNER_TEMPLATE_SHA256, '5e10f2e36842c7f5dcfe5a131da43c502e9f36b0d1d727ca9bdb4412bde4c523'}
_NATIVE_PRIVATE_PROFILE_V1 = None
_NATIVE_PRIVATE_OWNER_V1 = None
_NATIVE_INPUT_RESOLVED_V1 = None
_NATIVE_INPUT_BINARY_PIN_V1 = None


def _owned_source_template_pin_v1(raw, declaration_error, ast):
    """Read the single source-owned selector and bind its normalized template."""
    pin, normalized = _selector_template(raw, 'OWNED_STDIO_SELECTION_PIN', declaration_error, ast)
    return pin, _sha256(normalized)


def _source_provider_pin_invalid_v1(pin):
    """The common physical provider shape; callers retain selection authority."""
    return (type(pin) is not dict or set(pin) != {'path', 'bytes', 'sha256'}
            or type(pin['path']) is not str or not Path(pin['path']).is_absolute()
            or type(pin['bytes']) is not int or not 0 < pin['bytes'] <= 256 * 1024
            or type(pin['sha256']) is not str or not SHA256.fullmatch(pin['sha256']))


def _h0_mechanical_source_template_v1(raw):
    """Recognize one reviewed mechanical source; grant no rotation input.

    This profile exercises physical prior/retry occurrences only. Its private
    selector is never an authentic usage/context-health issuer or C02 input
    owner. Existing stdio templates still use their separate original path.
    """
    import ast
    try:
        selected = _selector_template(raw, 'MECHANICAL_SELECTION_PIN',
                                      'mechanical source selector is not one declared literal', ast, optional=True)
    except (ValueError, TypeError):
        raise RotationError('mechanical source selector is not a literal') from None
    if selected is None:
        return False
    pin, normalized = selected
    if _sha256(normalized) != '5bb21eed89945a8da97857f980b1f85a06dc07df47b25475b9173f23e82ce8f8':
        raise RotationError('mechanical source differs from the reviewed template')
    if pin is not None and _source_provider_pin_invalid_v1(pin):
        raise RotationError('mechanical source selector is malformed')
    return True


def _private_native_input_selection_v1(context):
    """Existing source-owned provider selection, through authenticated repo custody.

    Not used by historical canonical readers. No __file__-relative fallback and
    no caller module/path. Before executing private code, normalize only the one
    literal OWNED_STDIO_SELECTION_PIN and require the exact reviewed template.
    Retain physical producer/provider files through the live canonical CAS.
    """
    global _NATIVE_PRIVATE_PROFILE_V1, _NATIVE_PRIVATE_OWNER_V1
    if _NATIVE_PRIVATE_PROFILE_V1 is not None:
        repo, selected, held = _NATIVE_PRIVATE_PROFILE_V1
        if context['repo'] != repo:
            raise RotationError('private native profile cannot cross repository custody')
        for item in held:
            item.verify()
        return selected
    # Same materialized physical owner as pending/observation/export. The peer
    # is the reviewed template source, never a second executing policy owner.
    # This companion requires separate governed provisioning in the source repo.
    path = context['repo'] / 'skills/implementaudit/scripts/compaction-source-owner-codex-app.py'  # source repo owner
    if not path.exists():
        return None
    held = []
    try:
        import ast
        producer = PinnedFile(path, max_bytes=512 * 1024)
        held.append(producer)
        raw = producer.read()
        pin, normalized_digest = _owned_source_template_pin_v1(
            raw, 'private native selector is not one declared literal', ast)
        if normalized_digest not in {_NATIVE_WINDOW_TEMPLATE_SHA256, _NATIVE_OR_SOURCE_OWNER_TEMPLATE_SHA256} and _h0_mechanical_source_template_v1(raw):
            return None  # Mechanical H0 never becomes an authentic rotation-input owner.
        if normalized_digest not in (
                _NATIVE_SOURCE_OWNER_TEMPLATE_SHA256S | {_NATIVE_OR_SOURCE_OWNER_TEMPLATE_SHA256, _NATIVE_WINDOW_TEMPLATE_SHA256}):
            raise RotationError('private native owner differs from the reviewed source template')
        if pin is None:
            return None
        if (_source_provider_pin_invalid_v1(pin)):
            raise RotationError('private native provider pin is malformed')
        provider = PinnedFile(Path(pin['path']), max_bytes=256 * 1024)
        held.append(provider)
        payload = provider.read()
        if len(payload) != pin['bytes'] or _sha256(payload) != pin['sha256']:
            raise RotationError('private native provider differs from its governed pin')
        name = '_native_private_owner_' + _sha256(os.fsencode(path) + b'\0' + raw)
        module = types.ModuleType(name)
        module.__file__ = str(path)
        exec(compile(raw, str(path), 'exec', dont_inherit=True), module.__dict__)
        selected = module.rotation_input_owner_selection_v1()
        if selected is None:
            return None
        if (selected.get('producer_sha256') != _sha256(raw)
                or selected.get('provider_selection_sha256') != pin['sha256']):
            raise RotationError('private owner returned a different physical source or provider')
        if selected['source_owner'] == 'codex-owned-stdio-window-v2':
            if normalized_digest != _NATIVE_WINDOW_TEMPLATE_SHA256:
                raise RotationError('native window requires reviewed window-specific provider')
            data = decode_json(payload)
            release = PinnedFile(Path(pin['path']).with_name('selected-stable-release.json'), max_bytes=16384)
            held.append(release)
            _verify_selected_release_v2(data, release.read())
            if selected['owner_decision_locator'].startswith('sha256:'):
                decision = PinnedFile(Path(pin['path']).with_name('window-issuer-decision.json'), max_bytes=16384)
                held.append(decision)
                _window_entitlement_v2(selected, data['window_activation'], decision.read())
        _NATIVE_PRIVATE_PROFILE_V1 = (context['repo'], selected, tuple(held))
        _NATIVE_PRIVATE_OWNER_V1 = module
        held = []
        return selected
    finally:
        for item in reversed(held):
            item.close()


def _maintenance_ref(context):
    return 'refs/implementaudit/dg18-maintenance-denials/' + context['controller']


def _dg18_maintenance_effect_v1(context, method, *args, **operands):
    denial = read_ref(context['repo'], _maintenance_ref(context))
    if denial:
        historical = projection_helper()._hot_projection_module
        try:
            discharged = historical.read_retained_dg18_discharge_v1(
                types.SimpleNamespace(**globals()), context, denial)
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise RotationError('DG18_MAINTENANCE_DISCHARGE_REFUSED: ' + str(error)) from error
        if discharged is not None:
            return discharged
    selected = _private_native_input_selection_v1(context)
    effect = getattr(_NATIVE_PRIVATE_OWNER_V1, 'dg18_maintenance_effect_v1', None) if selected else None
    if effect is None:
        if read_ref(context['repo'], _maintenance_ref(context)):
            raise RotationError('DG18_MAINTENANCE_OWNER_ABSENT_OR_HISTORICAL')
        return None
    _native_selection_v1(context)
    try:
        return effect(types.SimpleNamespace(**globals()), context, method, *args, **operands)
    finally:
        _private_native_input_selection_v1(context)


def _dg18_unheld_effect_v1(context):
    if read_ref(context['repo'], _maintenance_ref(context)):
        result = _dg18_maintenance_effect_v1(context, 'read_selected_dg18_rotation_hold_v1')
        if not result or result.get('status') != 'DG18_MAINTENANCE_DISCHARGED':
            raise RotationError('DG18_MAINTENANCE_FRESH_EFFECT_REFUSED')


def native_input_revision_refs_v1(context):
    if not CONTROLLER.fullmatch(context['controller']):
        raise RotationError('invalid native input controller')
    return {'source': 'refs/implementaudit/rotation-input-sources/' + context['controller'],
            'grant': 'refs/implementaudit/rotation-input-grants/' + context['controller']}


def native_process_identity_v1(pid):
    """Kernel PID/birth/image/liveness, never a PID or JSON assertion alone.

    This exact proposed producer is Windows-only. A different platform requires
    an independently qualified process-custody implementation.
    """
    if os.name != 'nt' or type(pid) is not int or pid <= 0:
        raise RotationError('native input process custody is unsupported')
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.GetProcessTimes.argtypes = (wintypes.HANDLE, *([ctypes.POINTER(wintypes.FILETIME)] * 4))
    kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                 ctypes.POINTER(wintypes.DWORD))
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        raise RotationError('selected native producer process is absent')
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        code = wintypes.DWORD()
        size = wintypes.DWORD(32768)
        image = ctypes.create_unicode_buffer(size.value)
        if (not kernel.GetProcessTimes(handle, *[ctypes.byref(value) for value in times])
                or not kernel.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != 259
                or not kernel.QueryFullProcessImageNameW(handle, 0, image, ctypes.byref(size))):
            raise RotationError('selected native producer process custody failed')
        return {'pid': pid, 'creation_filetime': (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime,
                'image': str(Path(image.value).resolve(strict=True))}
    finally:
        kernel.CloseHandle(handle)


def _native_selection_v1(context):
    selected = _private_native_input_selection_v1(context)
    required = {'repo', 'controller', 'claim_id', 'run_root_identity', 'issuer', 'source_owner',
                'source_contract_sha256', 'provider_selection_sha256',
                'producer_sha256', 'owner_decision_locator'}
    if selected is None:
        raise RotationError('NATIVE_INPUT_EXISTING_OWNER_SELECTION_ABSENT')
    if (type(selected) is not dict or type(selected.get('repo')) is not str
            or not Path(selected['repo']).is_absolute()
            or str(Path(selected['repo'])) != selected['repo']
            or any(part in {'.', '..'} for part in selected['repo'].replace('\\', '/').split('/'))
            or str(Path(selected['repo']).resolve(strict=True)) != selected['repo']):
        raise RotationError('native input repository spelling must be exact canonical absolute custody')
    if (type(selected) is not dict or set(selected) != required
            or any(type(value) is not str or not value for value in selected.values())
            or Path(selected['repo']).resolve(strict=True) != context['repo'].resolve(strict=True)
            or any(selected[key] != context[key] for key in _CLAIM_IDENTITY_FIELDS)
            or any(not SHA256.fullmatch(selected[key]) for key in
                   ('source_contract_sha256', 'provider_selection_sha256', 'producer_sha256'))):
        raise RotationError('native input fixed owner selection does not match the actual claim')
    return selected


def _hold_native_input_image_v1(image_path, expected_sha256):
    global _NATIVE_INPUT_BINARY_PIN_V1
    if _NATIVE_INPUT_BINARY_PIN_V1 is None:
        held = PinnedFile(image_path, max_bytes=512 * 1024 * 1024)
        try:
            if native_held_image_sha256_v1(held) != expected_sha256:
                raise RotationError('actual native process image differs from the admitted binary')
        except BaseException:
            held.close()
            raise
        _NATIVE_INPUT_BINARY_PIN_V1 = held
    if _NATIVE_INPUT_BINARY_PIN_V1.path != image_path:
        raise RotationError('selected native process image path changed')
    _NATIVE_INPUT_BINARY_PIN_V1.verify()


# Inert scheduling in the EXISTING input-source namespace. No input/currentness
# authority exists until the unchanged source/grant/lease/publisher gates pass.
_NATIVE_PREPARATION_SCHEMA_V1 = 'implementaudit.native-input-preparation.v1'
_NATIVE_PREPARATION_WAIT_MS = 30000
_NATIVE_PREPARATION_CONSUMER_V1 = None
_NATIVE_PREPARATION_PRODUCER_V1 = None
import threading as _native_preparation_threading
_NATIVE_PREPARATION_SLOT_V1 = _native_preparation_threading.RLock()
_NATIVE_PREPARATION_KEYS_V1 = {'schema', 'phase', 'reservation_id', 'selection',
    'consumer_sha256', 'producer_process', 'host_process',
    'cancellation', 'created_wall_ms', 'created_monotonic_ns',
    'deadline_wall_ms', 'deadline_monotonic_ns', 'prior_grant_oid', 'previous_response_id'}
_NATIVE_PREPARATION_REQUEST_KEYS_V1 = {'registration_oid', 'executor', 'subject',
    'source_bytes', 'source_tokens', 'prepared_wall_ms', 'prepared_monotonic_ns'}
_NATIVE_PREPARATION_SOURCE_KEYS_V1 = {'registration_oid', 'request_oid', 'executor',
    'consumer_sha256', 'prepared_wall_ms', 'prepared_monotonic_ns',
    'observation_after_wall_ms', 'observation_after_monotonic_ns', 'previous_response_id'}


def _native_preparation_clock_v1():
    return time.time_ns() // 1000000, time.monotonic_ns()


def _native_preparation_process_v1(value):
    if (type(value) is not dict or set(value) != {'pid', 'creation_filetime', 'image'}
            or type(value['pid']) is not int or value['pid'] <= 0
            or type(value['creation_filetime']) is not int or value['creation_filetime'] <= 0
            or type(value['image']) is not str or not Path(value['image']).is_absolute()
            or native_process_identity_v1(value['pid']) != value):
        raise RotationError('native preparation process is foreign, dead or reused')


def _native_preparation_read_v1(context, oid):
    raw = read_blob(context['repo'], oid)
    if len(raw) > 16384:
        raise RotationError('native preparation record exceeds its bound')
    return decode_json(raw)


def _native_preparation_heads_v1(context, refs):
    # Cooperate with the existing writer gate; never retry a failed custody read.
    with namespace_gate(context):
        return read_refs(context['repo'], refs)


def _native_preparation_validate_v1(context, record, selected, *, requested=False):
    expected = _NATIVE_PREPARATION_KEYS_V1 | (_NATIVE_PREPARATION_REQUEST_KEYS_V1 if requested else set())
    if (type(record) is not dict or set(record) != expected
            or record['schema'] != _NATIVE_PREPARATION_SCHEMA_V1
            or record['phase'] != ('REQUESTED' if requested else 'REGISTERED')
            or record['selection'] != selected
            or type(record['reservation_id']) is not str or not re.fullmatch('[0-9a-f]{32}', record['reservation_id'])
            or record['consumer_sha256'] != _sha256(_verify_claim_load_identity_v1())
            or record['prior_grant_oid'] is not None and (type(record['prior_grant_oid']) is not str
                or not OID.fullmatch(record['prior_grant_oid']))
            or record['previous_response_id'] is not None and (type(record['previous_response_id']) is not str
                or re.fullmatch('resp_[A-Za-z0-9_-]+', record['previous_response_id']) is None)):
        raise RotationError('native preparation source, profile, code or record differs')
    _native_preparation_process_v1(record['producer_process'])
    _native_preparation_process_v1(record['host_process'])
    if selected.get('source_owner') == 'codex-owned-stdio-window-v2':
        _held_window_activation_v2(context, selected, processes=(
            record['producer_process'], record['host_process']))
    for key in ('created_wall_ms', 'created_monotonic_ns', 'deadline_wall_ms', 'deadline_monotonic_ns'):
        if type(record[key]) is not int or record[key] < 0:
            raise RotationError('native preparation scheduling clock is malformed')
    wall, mono = _native_preparation_clock_v1()
    if (record['deadline_wall_ms'] - record['created_wall_ms'] != _NATIVE_PREPARATION_WAIT_MS
            or record['deadline_monotonic_ns'] - record['created_monotonic_ns'] != _NATIVE_PREPARATION_WAIT_MS * 1000000
            or not record['created_wall_ms'] <= wall <= record['deadline_wall_ms']
            or not record['created_monotonic_ns'] <= mono <= record['deadline_monotonic_ns']):
        raise RotationError('native preparation scheduling interval expired or changed')
    cancel = record['cancellation']
    if (type(cancel) is not dict or set(cancel) != {'schema', 'producer_process', 'event_handle', 'reservation_id'}
            or cancel['schema'] != 'implementaudit.native-cancellation.v1'
            or cancel['producer_process'] != record['producer_process']
            or cancel['reservation_id'] != record['reservation_id']
            or type(cancel['event_handle']) is not int or not 0 < cancel['event_handle'] < 2**64):
        raise RotationError('native preparation event ownership differs')
    if requested:
        _native_preparation_process_v1(record['executor'])
        if (type(record['registration_oid']) is not str or not OID.fullmatch(record['registration_oid'])
                or type(record['subject']) is not dict
                or set(record['subject']) != {'controller', 'claim_id', 'run_root_identity',
                                               'receipt_token', 'state_sha256', 'roadmap_sha256'}
                or any(record['subject'][key] != context[key] for key in _CLAIM_IDENTITY_FIELDS)
                or any(type(value) is not str or not 0 < len(value) <= 1024 for value in record['subject'].values())
                or any(type(record[key]) is not int or not 0 <= record[key] <= 2**63 - 1
                       for key in ('source_bytes', 'source_tokens'))
                or type(record['prepared_wall_ms']) is not int or type(record['prepared_monotonic_ns']) is not int
                or not record['created_wall_ms'] <= record['prepared_wall_ms'] <= wall
                or not record['created_monotonic_ns'] <= record['prepared_monotonic_ns'] <= mono):
            raise RotationError('native preparation request binding is malformed')


def _native_preparation_cancel_record_v1(context, owned_oids):
    ref = native_input_revision_refs_v1(context)['source']
    with _CUSTODY.git_scope(context['repo'], fixed_git(), git_environment()):
        old = read_ref(context['repo'], ref)
        if old is None or old not in owned_oids:
            return  # Never overwrite READY/CLAIMED or another owner's record.
        record = _native_preparation_read_v1(context, old)
        if record.get('schema') != _NATIVE_PREPARATION_SCHEMA_V1 or record.get('phase') not in {'REGISTERED', 'REQUESTED'}:
            return
        oid = write_blob(context, canonical(dict(record, phase='CANCELLED')))
        update_refs(context, {ref: (oid, old)}, {})  # Inert denial; no archive/epoch refs.


class NativeInputPreparationV1:
    """Owned producer's one-shot scheduling capability; never an input/grant.

    The selected source observes an already-running or independently scheduled
    legitimate host turn. This rendezvous NEVER starts a model/API turn.
    This object can register, receive one prepared request and constrain a later
    genuine source. It cannot manufacture a NativeInputState or extend a grant.
    """
    def __init__(self, context, host_process):
        self.context, self.selected = context, dict(_native_selection_v1(context))
        if (type(host_process) is not subprocess.Popen or host_process.poll() is not None
                or host_process.stdin is None or host_process.stdout is None):
            raise RotationError('native preparation requires the existing live owned host')
        import secrets
        self.reservation_id = secrets.token_hex(16)
        self.host = native_process_identity_v1(host_process.pid)
        self.producer = native_process_identity_v1(os.getpid())
        self.cancellation = NativeCancellationSignalV1(self.reservation_id)
        self.registration = self.registration_oid = self.request = self.request_oid = None
        self.accepted_at = None
        self._bound = self._closed = False
        self._bound_source = None
        self._producer = None
        self._owned_observation = False
        self._window_attempted = False
        self._window_issued = None
        self._lock = _native_preparation_threading.RLock()

    def _check(self):
        self.cancellation.check()
        if self._closed or _native_selection_v1(self.context) != self.selected:
            raise RotationError('native preparation is closed or selection changed')
        _native_preparation_process_v1(self.producer)
        _native_preparation_process_v1(self.host)
        if self.registration is not None:
            _native_preparation_validate_v1(self.context, self.registration, self.selected)
        if self._producer is not None:
            self._producer.check()

    def register(self):
        global _NATIVE_PREPARATION_PRODUCER_V1
        with self._lock:
            try:
                with _NATIVE_PREPARATION_SLOT_V1:
                    if _NATIVE_PREPARATION_PRODUCER_V1 not in (None, self):
                        raise RotationError('another producer preparation is active')
                    _NATIVE_PREPARATION_PRODUCER_V1 = self
                return self._register()
            except BaseException:
                self.cancel_now()
                raise

    def _register(self):
        self._check()
        if self.registration is not None:
            raise RotationError('native preparation registration cannot be replayed')
        refs = native_input_revision_refs_v1(self.context)
        with _CUSTODY.git_scope(self.context['repo'], fixed_git(), git_environment()):
            previous = _native_preparation_heads_v1(self.context, refs.values())
            old = previous[refs['source']]
            response = None
            if old is not None:
                value = _json_blob(self.context['repo'], old)
                resolved = value.get('phase') == 'CLOSED' and value.get('resolution', {}).get('status') == 'EXACT_CANONICAL_JOIN_VERIFIED'
                if (value.get('schema') not in {'implementaudit.native-rotation-source.v3', 'implementaudit.native-rotation-source.v4', 'implementaudit.native-rotation-source.v5'}
                        or value.get('phase') not in {'REVOKED', 'CLOSED'}
                        or 'transaction_id' in value and not resolved):
                    raise RotationError('prior native source or preparation requires owner reconciliation')
                response = value.get('exact_usage', {}).get('response_id')
            wall, mono = _native_preparation_clock_v1()
            record = {'schema': _NATIVE_PREPARATION_SCHEMA_V1, 'phase': 'REGISTERED',
                'reservation_id': self.reservation_id, 'selection': dict(self.selected),
                'consumer_sha256': _sha256(_verify_claim_load_identity_v1()),
                'producer_process': self.producer, 'host_process': self.host,
                'cancellation': self.cancellation.descriptor,
                'created_wall_ms': wall, 'created_monotonic_ns': mono,
                'deadline_wall_ms': wall + _NATIVE_PREPARATION_WAIT_MS,
                'deadline_monotonic_ns': mono + _NATIVE_PREPARATION_WAIT_MS * 1000000,
                'prior_grant_oid': previous[refs['grant']], 'previous_response_id': response}
            _native_preparation_validate_v1(self.context, record, self.selected)
            if len(canonical(record)) > 16384:
                raise RotationError('native preparation registration exceeds its bound')
            self.registration = record  # Sticky before any potentially issued write.
            oid = write_blob(self.context, canonical(record))
            self.registration_oid = oid
            updates = {refs['source']: (oid, old)}  # No canonical archive/epoch before input.
            update_refs(self.context, updates, {refs['grant']: previous[refs['grant']],
                self.context['controller_ref']: self.context['controller_oid']})
        return {'status': 'INERT_REGISTERED_NO_INPUT_OR_CURRENTNESS', 'reservation_id': self.reservation_id}

    def wait_request(self):
        with self._lock:
            return self._wait_request()

    def _wait_request(self):
        if self.registration is None or self.request is not None or self.accepted_at is not None:
            raise RotationError('native preparation request is absent or already consumed')
        try:
            while True:
                self._check()
                _native_preparation_validate_v1(self.context, self.registration, self.selected)
                refs = native_input_revision_refs_v1(self.context)
                heads = _native_preparation_heads_v1(self.context, refs.values())
                if heads[refs['source']] != self.registration_oid:
                    break
                if heads[refs['grant']] != self.registration['prior_grant_oid']:
                    raise RotationError('native preparation prior grant changed before request')
                time.sleep(.01)
            request = _native_preparation_read_v1(self.context, heads[refs['source']])
            _native_preparation_validate_v1(self.context, request, self.selected, requested=True)
            if (request['registration_oid'] != self.registration_oid
                    or {key: request[key] for key in _NATIVE_PREPARATION_KEYS_V1} != dict(self.registration, phase='REQUESTED')
                    or heads[refs['grant']] != self.registration['prior_grant_oid']):
                raise RotationError('native preparation request or prior grant was substituted')
            self.request, self.request_oid = request, heads[refs['source']]
            self.accepted_at = _native_preparation_clock_v1()
            return {'status': 'INERT_REQUEST_OBSERVED_NO_INPUT_OR_CURRENTNESS',
                    'action': 'AWAIT_INDEPENDENT_FRESH_EVENT_NEVER_START_MODEL_OR_API_TURN',
                    'subject': dict(request['subject']), 'source_bytes': request['source_bytes'],
                    'source_tokens': request['source_tokens'], 'executor': dict(request['executor'])}
        except BaseException:
            self.cancel_now()
            raise

    def source_parts(self, native_state, grant):
        with self._lock:
            try:
                return self._source_parts(native_state, grant)
            except BaseException:
                self.cancel_now()
                raise

    def _source_parts(self, native_state, grant):
        self._check()
        if self.request is None or self.accepted_at is None or self._bound:
            raise RotationError('native preparation has no unused actual request')
        if self.selected['source_owner'] == 'codex-owned-stdio-window-v2' and (
                self._window_issued is None or self._window_issued != canonical(grant)):
            raise RotationError('window grant did not originate from this accepted request')
        _native_preparation_process_v1(self.request['executor'])
        self._bound = True  # A refused observation cannot retry this rendezvous.
        binding, exact, window = native_state._binding, native_state._snapshot, native_state._reported_window
        wall, mono = self.accepted_at
        if (binding['subject'] != self.request['subject']
                or (binding['source_bytes'], binding['source_tokens']) != (self.request['source_bytes'], self.request['source_tokens'])
                or exact is None or window is None
                or exact['received_at_unix_ms'] <= wall or native_state._received_monotonic_ns <= mono
                or window['received_at_unix_ms'] <= wall or window['received_monotonic_ns'] <= mono
                or exact['response_id'] == self.registration['previous_response_id']
                or type(grant.get('not_before_unix_ms')) is not int
                or type(grant.get('expires_at_unix_ms')) is not int
                or not wall <= grant['not_before_unix_ms'] < grant['expires_at_unix_ms'] <= grant['not_before_unix_ms'] + 30000):
            self.cancel_now()
            raise RotationError('native preparation requires a new raw/window and fresh unchanged grant after request')
        return self.reservation_id, self.cancellation

    def bind_source(self, snapshot):
        self._check()
        if not self._bound or self.request is None or self.accepted_at is None or self._bound_source is not None:
            raise RotationError('native preparation source is not bound')
        metadata = {key: self.request[key] for key in
                    ('registration_oid', 'executor', 'consumer_sha256', 'prepared_wall_ms', 'prepared_monotonic_ns')}
        metadata.update(request_oid=self.request_oid, observation_after_wall_ms=self.accepted_at[0],
                        observation_after_monotonic_ns=self.accepted_at[1],
                        previous_response_id=self.registration['previous_response_id'])
        version = 'v5' if 'terminal_receipt' in snapshot else 'v4'
        value = dict(snapshot, schema='implementaudit.native-rotation-source.' + version, preparation=metadata)
        self._bound_source = canonical(value)
        return value

    def check_publish(self, heads):
        self._check()
        _native_preparation_process_v1(self.request['executor'])
        refs = native_input_revision_refs_v1(self.context)
        if (heads != {refs['source']: self.request_oid, refs['grant']: self.registration['prior_grant_oid']}
                or _native_preparation_read_v1(self.context, self.request_oid) != self.request):
            raise RotationError('native preparation request changed before READY')

    def cancel_now(self):
        if self.cancellation.handle is not None:
            self.cancellation.signal()

    def close(self):
        global _NATIVE_PREPARATION_PRODUCER_V1
        if self._closed:
            return
        try:
            self.cancel_now()
            _native_preparation_cancel_record_v1(self.context, {self.registration_oid, self.request_oid})
        finally:
            self._closed = True
            self.cancellation.close()
            with _NATIVE_PREPARATION_SLOT_V1:
                if _NATIVE_PREPARATION_PRODUCER_V1 is self:
                    _NATIVE_PREPARATION_PRODUCER_V1 = None


def native_preparation_for_owned_stdio_v1(runtime, producer, context, source_path, *, owned_observation=False):
    """Thin selected-source entry; schedules no native/model/API operation."""
    selected = _native_selection_v1(context)
    expected = context['repo'] / 'skills/implementaudit/scripts/compaction-source-owner-codex-app.py'  # source repo: private native source owner
    if (Path(source_path).absolute() != expected or type(runtime) is not tuple or len(runtime) != 5
            or _NATIVE_PRIVATE_PROFILE_V1 is None
            or json.loads(_NATIVE_PRIVATE_PROFILE_V1[2][1].read()) != runtime[0]):
        raise RotationError('preparation requires the actual selected live source owner')
    provider = runtime[0]
    dependencies = provider.get('producer_dependencies', {})
    pins = {'runner': provider.get('capture_producer_pin'),
        **{key: dependencies.get(name) for key, name in
           (('loop', 'owned_stdio_loop.py'), ('claim', 'claim-run-rotation.py'),
            ('helper', 'bounded_source_owner.py'), ('source_owner', 'compaction-source-owner-codex-app.py'))}}
    window = selected.get('source_owner') == 'codex-owned-stdio-window-v2'
    if window and owned_observation is not True:
        raise RotationError('window preparation requires owned observation')
    template = (_NATIVE_WINDOW_TEMPLATE_SHA256 if window else
                _NATIVE_OR_SOURCE_OWNER_TEMPLATE_SHA256 if owned_observation is True
                else _NATIVE_SOURCE_OWNER_TEMPLATE_SHA256)
    # The selected executing owner and the unselected producer copy are distinct
    # existing roles. Bind both to their held provider pins, never a caller path.
    if (any(type(pin) is not dict for pin in pins.values()) or producer.pins != pins
            or type(producer.claim) is not types.ModuleType
            or producer.claim.__dict__ is not globals()
            or producer.loop._live_producer is not producer
            or producer.producer_identity != native_process_identity_v1(os.getpid())
            or pins['source_owner']['sha256'] != template
            or _sha256(_NATIVE_PRIVATE_PROFILE_V1[2][0].read()) != selected['producer_sha256']):
        raise RotationError('native preparation producer differs from its selected dependency closure')
    producer.check()  # Existing loaded-code/process/source custody; no send.
    result = NativeInputPreparationV1(context, producer.process)
    result._producer = producer
    result._owned_observation = owned_observation is True
    return result


def _native_preparation_producer_v1(context):
    current = _NATIVE_PREPARATION_PRODUCER_V1
    if current is not None and (type(current) is not NativeInputPreparationV1 or current.context != context or current._closed):
        raise RotationError('native preparation belongs to another owner/context')
    return current


def native_rotation_parts_v1(context, state, grant):
    current = _native_preparation_producer_v1(context)
    if current is not None:
        return current.source_parts(state, grant)
    import secrets
    identity = secrets.token_hex(16)
    return identity, NativeCancellationSignalV1(identity)


def bind_native_preparation_v1(context, snapshot):
    current = _native_preparation_producer_v1(context)
    return current.bind_source(snapshot) if current is not None else snapshot


def native_preparation_prior_v1(context, heads):
    current = _native_preparation_producer_v1(context)
    if current is None:
        return False
    current.check_publish(heads)
    return True


def _native_preparation_source_v1(context, source, grant):
    if (type(source) is not dict or type(grant) is not dict or type(source.get('preparation')) is not dict
            or type(source.get('exact_usage')) is not dict or type(source.get('reported_window')) is not dict
            or type(source['exact_usage'].get('response_id')) is not str
            or type(source.get('observed_monotonic_ns')) is not int
            or type(source['reported_window'].get('received_monotonic_ns')) is not int
            or any(type(source[k].get('received_at_unix_ms')) is not int for k in ('exact_usage','reported_window'))
            or not {'consumer_sha256','not_before_unix_ms','expires_at_unix_ms'} <= set(grant)):
        raise RotationError('malformed native preparation observation')
    value = source['preparation']
    if (type(value) is not dict or set(value) != _NATIVE_PREPARATION_SOURCE_KEYS_V1
            or any(type(value[key]) is not str or not OID.fullmatch(value[key]) for key in ('registration_oid', 'request_oid'))
            or value['consumer_sha256'] != grant['consumer_sha256']
            or any(type(value[key]) is not int or value[key] < 0 for key in
                ('prepared_wall_ms', 'prepared_monotonic_ns', 'observation_after_wall_ms', 'observation_after_monotonic_ns'))
            or value['observation_after_wall_ms'] < value['prepared_wall_ms']
            or value['observation_after_monotonic_ns'] < value['prepared_monotonic_ns']
            or value['previous_response_id'] is not None and (type(value['previous_response_id']) is not str
                or re.fullmatch('resp_[A-Za-z0-9_-]+', value['previous_response_id']) is None)
            or source['exact_usage']['received_at_unix_ms'] <= value['observation_after_wall_ms']
            or source['observed_monotonic_ns'] <= value['observation_after_monotonic_ns']
            or source['reported_window']['received_at_unix_ms'] <= value['observation_after_wall_ms']
            or source['reported_window']['received_monotonic_ns'] <= value['observation_after_monotonic_ns']
            or source['exact_usage']['response_id'] == value['previous_response_id']
            or type(grant['not_before_unix_ms']) is not int or type(grant['expires_at_unix_ms']) is not int
            or not value['observation_after_wall_ms'] <= grant['not_before_unix_ms']
                < grant['expires_at_unix_ms'] <= grant['not_before_unix_ms'] + 30000):
        raise RotationError('prepared native source is not strictly newer than its actual request')
    _native_preparation_process_v1(value['executor'])


class _NativePreparationConsumerV1:
    def __init__(self, context, read, retained, subject, source_bytes, source_tokens):
        if (type(read) is not _NativePredecessorReadV1 or _NATIVE_PREDECESSOR_BINDING_V1 is not read
                or read._retained is not retained or type(retained) is not RetainedInputs
                or read._context != context):
            raise RotationError('native preparation requires the actual local retained predecessor')
        self.context, self.read, self.retained = context, read, retained
        self.subject, self.counts = dict(subject), (source_bytes, source_tokens)
        self.selected = dict(_native_selection_v1(context))
        self.request_oid = None
        self.registration_oid = None
        self.ready_heads = None
        self.cancel = None
        self.closed = False

    def verify(self):
        if self.closed or _native_selection_v1(self.context) != self.selected:
            raise RotationError('native preparation consumer closed or source/profile changed')
        self.retained.verify()
        self.read.verify()
        if projection_helper()._native_subject(self.read.predecessor()) != self.subject:
            raise RotationError('native preparation canonical subject changed')

    def request_and_wait(self, record, heads):
        self.verify()
        refs = native_input_revision_refs_v1(self.context)
        _native_preparation_validate_v1(self.context, record, self.selected)
        if heads[refs['grant']] != record['prior_grant_oid']:
            raise RotationError('native preparation prior grant changed')
        self.registration, self.registration_oid = record, heads[refs['source']]
        self.cancel = NativeCancellationWaitV1(record['cancellation'], record['producer_process'], record['reservation_id'])
        # Existing retained-image pinning is source-independent for this exact
        # already-live host. Later process/path/custody checks remain unchanged.
        native = projection_helper().native_inputs_module_v1()
        activation = (_held_window_activation_v2(self.context, self.selected)
                      if self.selected['source_owner'] == 'codex-owned-stdio-window-v2' else None)
        _hold_native_input_image_v1(Path(record['host_process']['image']),
            activation['host']['binary_sha256'] if activation else native.NATIVE_BINARY_SHA256)
        self.verify()
        wall, mono = _native_preparation_clock_v1()
        request = dict(record, phase='REQUESTED', registration_oid=self.registration_oid,
            executor=native_process_identity_v1(os.getpid()), subject=self.subject,
            source_bytes=self.counts[0], source_tokens=self.counts[1],
            prepared_wall_ms=wall, prepared_monotonic_ns=mono)
        _native_preparation_validate_v1(self.context, request, self.selected, requested=True)
        self.request = request
        self.request_oid = write_blob(self.context, canonical(request))
        updates = {refs['source']: (self.request_oid, self.registration_oid)}
        guards = predecessor_guards(self.context, self.read.predecessor())
        guards[refs['grant']] = record['prior_grant_oid']
        self.cancel.check()
        update_refs(self.context, updates, guards)
        # The durable inert CAS is the notification; no foreign Event is writable.
        while True:
            self.cancel.check()
            _native_preparation_validate_v1(self.context, record, self.selected)
            current = _native_preparation_heads_v1(self.context, refs.values())
            # A gate/OS call may return after the scheduling deadline. Its wait
            # never renews eligibility or any later source/grant freshness clock.
            _native_preparation_validate_v1(self.context, record, self.selected)
            if current[refs['source']] == self.request_oid:
                if current[refs['grant']] != record['prior_grant_oid']:
                    raise RotationError('native preparation grant changed before READY')
                time.sleep(.01)
                continue
            source = _json_blob(self.context['repo'], current[refs['source']])
            if (type(source) is not dict or source.get('schema') not in {'implementaudit.native-rotation-source.v4', 'implementaudit.native-rotation-source.v5'}
                    or source.get('phase') != 'READY' or current[refs['grant']] is None):
                raise RotationError('native preparation request was replaced without prepared READY')
            grant = _json_blob(self.context['repo'], current[refs['grant']])
            self.ready_heads = current
            self.verify_ready(source, grant, current)
            self.verify()  # Local canonical recheck; JSON supplied no read authority.
            _native_preparation_validate_v1(self.context, record, self.selected)
            return

    def verify_ready(self, source, grant, heads):
        self.cancel.check()
        value = source.get('preparation')
        if (source.get('schema') not in {'implementaudit.native-rotation-source.v4', 'implementaudit.native-rotation-source.v5'} or source.get('phase') != 'READY'
                or source.get('reservation_id') != self.registration['reservation_id']
                or source.get('producer_process') != self.registration['producer_process']
                or source.get('host_process') != self.registration['host_process']
                or source.get('cancellation') != self.registration['cancellation']
                or type(value) is not dict or value.get('request_oid') != self.request_oid
                or value.get('registration_oid') != self.registration_oid
                or value.get('executor') != self.request['executor']
                or value.get('previous_response_id') != self.registration['previous_response_id']
                or any(value.get(key) != self.request[key] for key in ('consumer_sha256','prepared_wall_ms','prepared_monotonic_ns'))
                or type(source.get('binding')) is not dict or source['binding'].get('subject') != self.subject
                or (source['binding'].get('source_bytes'), source['binding'].get('source_tokens')) != self.counts
                or self.ready_heads != heads):
            raise RotationError('native preparation READY is foreign, replaced or replayed')
        _native_preparation_source_v1(self.context, source, grant)

    def close(self, failed):
        if self.closed:
            return
        self.closed = True
        try:
            if failed and self.request_oid is not None:
                _native_preparation_cancel_record_v1(self.context, {self.request_oid})
        finally:
            if self.cancel is not None:
                self.cancel.close()


@contextlib.contextmanager
def _native_preparation_scope_v1(context, read, retained, subject, source_bytes, source_tokens):
    global _NATIVE_PREPARATION_CONSUMER_V1
    fresh = _FRESH_NATIVE_OPERATION_V1.get()
    if fresh is not None:
        active_context, source = fresh
        if active_context is not context:
            raise RotationError('fresh native preparation crossed existing owner context')
        read.verify(); retained.verify(); source.verify()
        source.prepare_v1(subject,source_bytes,source_tokens,read.predecessor())
        yield source
        source.verify()
        return
    if _NATIVE_PREPARATION_CONSUMER_V1 is not None:
        raise RotationError('native preparation consumer cannot be nested or replayed')
    selected = _native_selection_v1(context)
    refs = native_input_revision_refs_v1(context)
    heads = _native_preparation_heads_v1(context, refs.values())
    if heads[refs['source']] is None:
        raise RotationError('native input source or inert preparation is absent')
    record = _json_blob(context['repo'], heads[refs['source']])
    if record.get('schema') == 'implementaudit.native-rotation-source.v3' and record.get('phase') == 'READY':
        yield None  # Legacy immediate READY retains ALL existing freshness gates.
        return
    _native_preparation_validate_v1(context, record, selected)
    consumer = _NativePreparationConsumerV1(context, read, retained, subject, source_bytes, source_tokens)
    failed = True
    try:
        consumer.request_and_wait(record, heads)
        _NATIVE_PREPARATION_CONSUMER_V1 = consumer
        yield consumer
        failed = False
    finally:
        _NATIVE_PREPARATION_CONSUMER_V1 = None
        consumer.close(failed)


def _native_preparation_require_consumer_v1(context, source, grant, heads, *, claimed=False):
    if source.get('schema') not in {'implementaudit.native-rotation-source.v4', 'implementaudit.native-rotation-source.v5'}:
        return
    current = _NATIVE_PREPARATION_CONSUMER_V1
    if (type(current) is not _NativePreparationConsumerV1 or current.closed or current.context != context
            or source['reservation_id'] != current.registration['reservation_id']
            or source['preparation']['request_oid'] != current.request_oid
            or source['preparation']['executor'] != native_process_identity_v1(os.getpid())):
        raise RotationError('prepared native input requires its actual one-shot local consumer')
    current.cancel.check()
    if claimed:
        refs = native_input_revision_refs_v1(context)
        if (source.get('ready_oid') != current.ready_heads[refs['source']]
                or heads[refs['grant']] != current.ready_heads[refs['grant']]
                or source.get('executor') != current.request['executor']):
            raise RotationError('prepared native input claim changed its original consumer or READY')
    else:
        current.verify_ready(source, grant, heads)
        current.verify()



def _window_entitlement_v2(selected, activation, raw):
    """Only the operator-selected profile can pin an issuance decision."""
    digest = _sha256(raw)
    if selected['owner_decision_locator'] != 'sha256:' + digest:
        raise RotationError('window issuer decision is not selected')
    expected = dict(schema='implementaudit.window-issuer-entitlement.v2',
        effect='ISSUE_FOR_CURRENT_ACCEPTED_PREPARATION_ONLY', issuer=selected['issuer'],
        activation_sha256=_canonical_digest(activation),
        source_contract_sha256=selected['source_contract_sha256'],
        template_sha256=_NATIVE_WINDOW_TEMPLATE_SHA256,
        consumer_sha256=_sha256(_verify_claim_load_identity_v1()),
        **{k:selected[k] for k in ('repo','controller','claim_id','run_root_identity')})
    if raw != canonical(expected):
        raise RotationError('window issuer decision differs from held scope')
    return expected


def _require_window_entitlement_v2(selected, activation):
    if _NATIVE_PRIVATE_PROFILE_V1 is None or len(_NATIVE_PRIVATE_PROFILE_V1[2]) != 4:
        raise RotationError('window source lacks held issuer decision')
    return _window_entitlement_v2(selected, activation, _NATIVE_PRIVATE_PROFILE_V1[2][3].read())


def _issue_prepared_window_v2(preparation, episode_digest):
    """One-shot issuance by the selected physical owner. No caller grant or timing input."""
    context = preparation.context
    if (_native_preparation_producer_v1(context) is not preparation or not preparation._owned_observation
            or preparation.request is None or preparation.accepted_at is None or preparation._bound
            or preparation._window_attempted or type(episode_digest) is not str
            or not SHA256.fullmatch(episode_digest)):
        raise RotationError('no unused selected window request')
    preparation._window_attempted = True
    selected = _native_selection_v1(context)
    activation = _held_window_activation_v2(context, selected)
    held = _NATIVE_PRIVATE_PROFILE_V1[2]
    if len(held) != 4 or selected['source_owner'] != 'codex-owned-stdio-window-v2':
        raise RotationError('window issuance requires independent operator entitlement')
    decision = _window_entitlement_v2(selected, activation, held[3].read())
    request = preparation.request
    def current():
        refs = native_input_revision_refs_v1(context)
        preparation.check_publish(_native_preparation_heads_v1(context, refs.values()))
        _native_preparation_validate_v1(context, request, selected, requested=True)
    current()
    _measure_window_request_v2(context, request, held[1].path.with_name('cl100k_base.tiktoken'))
    current()
    wall, mono = _native_preparation_clock_v1()
    end = min(request['deadline_wall_ms'], wall + (request['deadline_monotonic_ns'] - mono) // 1000000,
              wall + 30000)
    if (not preparation.accepted_at[0] <= wall < end or mono < preparation.accepted_at[1]
            or request['consumer_sha256'] != decision['consumer_sha256']):
        raise RotationError('window issuance outside accepted preparation')
    grant = dict(schema='implementaudit.native-rotation-owner-grant.v2', status='ACTIVE',
        episode_binding_sha256=episode_digest, request_oid=preparation.request_oid,
        consumer_sha256=decision['consumer_sha256'], activation_sha256=decision['activation_sha256'],
        subject=request['subject'], not_before_unix_ms=wall, expires_at_unix_ms=end,
        **{k:activation[k] for k in ('thread_id','host','budget_policy','tokenizer')},
        **{k:selected[k] for k in ('issuer','source_owner','source_contract_sha256',
            'provider_selection_sha256','producer_sha256','owner_decision_locator')})
    nomination = dict(grant_sha256=_canonical_digest(grant),
        **{k:grant[k] for k in ('activation_sha256','thread_id','host','budget_policy','tokenizer',
                              'issuer','producer_sha256','subject')},
        **{k:activation[k] for k in ('channel','semantic_contract_sha256')},
        **{k:request[k] for k in ('source_bytes','source_tokens')})
    preparation._window_issued = canonical(grant)
    return decode_json(canonical(nomination))


def _measure_window_request_v2(context, request, encoding_path):
    """Independently measure the prepared pair. The sender cannot nominate counts."""
    helper = projection_helper()
    before = resolve_predecessor(context)
    if request['subject'] != helper._native_subject(before):
        raise RotationError('window request differs from current predecessor')
    components = []
    try:
        for role in ('STATE', 'ROADMAP'):
            path = helper._source_path(context['repo'], context['run_root'],
                                       before[role.lower() + '_path'], role)
            raw, _ = helper.read_regular(path, context['run_root'], role, require_owner_write=False)
            if helper.sha256(raw) != before[role.lower() + '_sha256']:
                raise RotationError('window source changed during measurement')
            components.append(raw)
        with PinnedFile(encoding_path, max_bytes=1681126) as pinned:
            tokens = sum(helper.count_rotation_tokens_v1(pinned.read(), tuple(components)))
            pinned.verify()
    except helper.RotationError as exc:
        raise RotationError('window source or tokenizer could not be authenticated') from exc
    if (request['source_bytes'] != sum(map(len, components)) or request['source_tokens'] != tokens
            or resolve_predecessor(context) != before):
        raise RotationError('window measurement or currentness changed')
    return before


def _match_window_activation_v2(native, binding, activation):
    """Compare only to the held selected provider, never an activation from the event."""
    native.validate_window_shape_v2(binding)
    keys = ('issuer','thread_id','host','budget_policy','tokenizer','channel','semantic_contract_sha256')
    identity = _CLAIM_IDENTITY_FIELDS
    if (type(activation) is not dict
            or set(activation) != set(keys + identity) | {'schema','release_evidence_sha256'}
            or activation['schema'] != 'implementaudit.selected-native-window.v2'
            or type(activation['release_evidence_sha256']) is not str
            or not SHA256.fullmatch(activation['release_evidence_sha256'])
            or binding['activation_sha256'] != _canonical_digest(activation)
            or any(canonical(activation[k]) != canonical(binding[k]) for k in keys)
            or any(activation[k] != binding['subject'][k] for k in identity)):
        raise RotationError('native window differs from held activation')


def _verify_selected_release_v2(provider, raw, *, processes=None):
    """Verify the operator's retained release readback. Does not discover latest or grant authority."""
    import datetime
    activation = provider.get('window_activation')
    if (type(activation) is not dict or type(activation.get('host')) is not dict
            or type(raw) is not bytes or not 0 < len(raw) <= 16384
            or _sha256(raw) != activation.get('release_evidence_sha256')):
        raise RotationError('release readback differs from governed activation')
    try:
        record = json.loads(raw.decode('ascii'))
        if type(record) is not dict or json.dumps(record,indent=2).encode('ascii') != raw.replace(b'\r\n',b'\n'):
            raise ValueError
        stamp = datetime.datetime.fromisoformat(record['utc'])
        if processes is not None:
            # A new producer must obtain a new operator selection before starting its host.
            # Compare exact Windows FILETIME ticks. Historical reads have no live pair.
            producer, child = processes
            origin = datetime.datetime(1601, 1, 1, tzinfo=datetime.timezone.utc)
            elapsed = stamp - origin
            observed = ((elapsed.days * 86400 + elapsed.seconds) * 1000000 + elapsed.microseconds) * 10
            start, launch = producer['creation_filetime'], child['creation_filetime']
            if (type(start) is not int or type(launch) is not int
                    or not 0 < start < observed < launch <= time.time_ns() // 100 + 116444736000000000
                    or child['image'] != provider['native_executable']['path']
                    or producer['pid'] == child['pid']):
                raise ValueError
        version = record['stable']
        exe = provider['native_executable']
        host = activation['host']
        fields = {'utc','scope','release','stable','windows_path','sha256','observed','controls'}
        if provider.get('schema') == 'implementaudit.codex-owned-stdio-provider-selection.v3':
            # The selected CSO admits bounded runtime acquisition. This readback
            # binds its exact image/record; it asserts no observed support or grant.
            compatibility = provider.get('native_compatibility')
            artifact = compatibility.get('artifact') if type(compatibility) is dict else None
            if (set(record) != fields | {'schema','compatibility_sha256'}
                    or record['schema'] != 'implementaudit.codex-runtime-release-selection.v1'
                    or record['scope'] != 'FRESH_CODEX_IMAGE_SELECTION_FOR_RUNTIME_ADMISSION_NO_HOST_OR_ROTATION_GRANT'
                    or record['controls'] != 'unreceived images and prerelease refused; runtime compatibility checked at use'
                    or type(artifact) is not dict or set(artifact) != {'release','platform','bytes','sha256'}
                    or compatibility.get('schema') != 'implementaudit.codex-owned-stdio-compatibility.v2'
                    or artifact['release'] != version or artifact['platform'] != 'windows-x86_64'
                    or type(exe) is not dict or type(exe.get('bytes')) is not int
                    or type(artifact['bytes']) is not int or not 0 < artifact['bytes'] == exe['bytes']
                    or artifact['sha256'] != exe['sha256']
                    or record['compatibility_sha256'] != _sha256(json.dumps(compatibility,
                        sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii'))):
                raise ValueError
        elif (set(record) != fields
                or record['scope'] != 'FRESH_CODEX_CLI_SELECTION_ONLY_NO_HOST_OR_ROTATION_GRANT'
                or record['controls'] != 'older and prerelease refused'):
            raise ValueError
        if (stamp.utcoffset() != datetime.timedelta(0) or stamp.timestamp() > time.time()
                or not re.fullmatch(r'[0-9]+[.][0-9]+[.][0-9]+',version)
                or record['release'] != 'https://github.com/openai/codex/releases/tag/rust-v'+version
                or record['observed'] != ['codex-cli '+version]*4
                or not SHA256.fullmatch(record['sha256']) or host['name'] != 'codex'
                or version != provider['cli_version'] or version != host['version']
                or provider['native_version'] != 'codex-cli '+version
                or record['windows_path'] != exe['path']
                or record['sha256'] != exe['sha256'] or record['sha256'] != host['binary_sha256']):
            raise ValueError
    except (KeyError, TypeError, ValueError, OverflowError, OSError) as exc:
        raise RotationError('stable selection readback failed') from exc


def _held_window_activation_v2(context, selected, *, processes=None):
    """The private template, provider bytes and selection are held by the claim reader."""
    if _NATIVE_PRIVATE_PROFILE_V1 is None:
        raise RotationError('native window provider not held')
    repo, identity, held = _NATIVE_PRIVATE_PROFILE_V1
    if repo != context['repo'] or identity != selected:
        raise RotationError('native window selection changed')
    raw = held[1].read()
    if _sha256(raw) != selected['provider_selection_sha256']:
        raise RotationError('native window provider changed')
    provider = decode_json(raw)
    if len(held) not in (3, 4):
        raise RotationError('native window requires held release evidence')
    _verify_selected_release_v2(provider, held[2].read(), processes=processes)
    activation = provider.get('window_activation')
    if activation is None:
        return None
    if (provider.get('schema') not in ('implementaudit.codex-owned-stdio-provider-selection.v2',
                                     'implementaudit.codex-owned-stdio-provider-selection.v3')
            or type(activation) is not dict or type(activation.get('host')) is not dict
            or activation.get('thread_id') != provider['root_thread_id']
            or activation['host'].get('name') != 'codex'
            or activation['host'].get('version') != provider['cli_version']
            or activation['host'].get('binary_sha256') != provider['native_executable']['sha256']
            or activation.get('semantic_contract_sha256') != selected['source_contract_sha256']
            or any(activation.get(k) != selected[k] for k in ('issuer','controller','claim_id','run_root_identity'))):
        raise RotationError('native window provider identity mismatch')
    return activation


_WINDOW_EXTRA_V2 = {'terminal_receipt','health_semantics','authority_ceiling','context_health_bp'}
_WINDOW_FIELDS_V2 = _WINDOW_EXTRA_V2 | {'binding','observed_monotonic_ns','exact_usage','reported_window','cutoff_revision'}


def _restore_window_state_v2(native, payload, grant):
    """Recompute measurement only. No selection, owner, reservation or grant authority."""
    import copy
    fields = {'binding','observed_monotonic_ns','exact_usage','reported_window','cutoff_revision',
              'terminal_receipt','context_health_bp','authority_ceiling','health_semantics'}
    if type(payload) is not dict or set(payload) != fields:
        raise RotationError('unexpected native window payload')
    data = copy.deepcopy(payload)
    binding = data.pop('binding')
    native.validate_window_shape_v2(binding)
    data['first_mono_ns'] = data.pop('observed_monotonic_ns')
    observation = dict(binding, **data)
    native.verify_frozen_codex_window_v2(observation, binding, time.time_ns() // 1000000)
    state = native.WindowStateV2(binding)
    state._snapshot = data['exact_usage']
    state._reported_window = data['reported_window']
    state._terminal_receipt = data['terminal_receipt']
    state._received_monotonic_ns = data['first_mono_ns']
    state._revision = data['cutoff_revision']
    state._quiescent = True
    with state._signal_lock:
        native.recheck_window_v2(state, observation, grant['not_before_unix_ms'], grant['expires_at_unix_ms'])
    return state


def _validate_native_revision_v1(context, source, grant, native, *, claimed=False):
    """Consume an already-admitted owner's revision; hashes do not mint authority."""
    selected = _native_selection_v1(context)
    r2 = type(source) is dict and source.get('schema') == 'implementaudit.native-rotation-source.v5'
    prepared_source = r2 or type(source) is dict and source.get('schema') == 'implementaudit.native-rotation-source.v4'
    activation = _held_window_activation_v2(context, selected) if r2 or selected.get('source_owner') == 'codex-owned-stdio-window-v2' else None
    if r2 != (activation is not None) or r2 != (selected.get('source_owner') == 'codex-owned-stdio-window-v2'):
        raise RotationError('native window provider downgrade or cross-version source')
    base = {'schema', 'phase', 'binding', 'exact_usage', 'reported_window', 'cutoff_revision',
            'observed_monotonic_ns', 'reservation_id', 'producer_process', 'host_process',
            'source_owner', 'source_contract_sha256', 'provider_selection_sha256', 'episode_binding_sha256',
            'cancellation'}
    if (type(source) is not dict or set(source) != base | (_WINDOW_EXTRA_V2 if r2 else set()) | ({'preparation'} if prepared_source else set()) | ({'executor', 'transaction_id', 'ready_oid'} if claimed else set())
            or source['schema'] != ('implementaudit.native-rotation-source.v5' if r2 else 'implementaudit.native-rotation-source.v4' if prepared_source else 'implementaudit.native-rotation-source.v3')
            or source['phase'] != ('CLAIMED' if claimed else 'READY')
            or type(source['reservation_id']) is not str or not re.fullmatch('[0-9a-f]{32}', source['reservation_id'])
            or any(source[key] != selected[key] for key in
                   ('source_owner', 'source_contract_sha256', 'provider_selection_sha256'))):
        raise RotationError('native input source is absent, foreign, revoked, or already consumed')
    binding, exact = source['binding'], source['exact_usage']
    if r2:
        _match_window_activation_v2(native, binding, activation)
        _require_window_entitlement_v2(selected, activation)
    else:
        native._validate_binding(binding)
    grant_fields = {'schema', 'status', 'issuer', 'source_owner', 'source_contract_sha256',
                    'provider_selection_sha256', 'episode_binding_sha256', 'producer_sha256',
                    'consumer_sha256', 'subject', 'host', 'budget_policy', 'tokenizer',
                    'not_before_unix_ms', 'expires_at_unix_ms', 'owner_decision_locator'}
    if r2:
        grant_fields |= {'activation_sha256','thread_id','request_oid'}
        if (type(grant) is not dict or grant.get('activation_sha256') != binding['activation_sha256']
                or grant.get('thread_id') != binding['thread_id']
                or type(source.get('preparation')) is not dict
                or grant.get('request_oid') != source['preparation'].get('request_oid')):
            raise RotationError('window issuer grant differs from selected request')
    if (type(grant) is not dict or set(grant) != grant_fields
            or grant['schema'] != ('implementaudit.native-rotation-owner-grant.v2' if r2 else 'implementaudit.native-rotation-owner-grant.v1') or grant['status'] != 'ACTIVE'
            or any(grant[key] != selected[key] for key in
                   ('issuer', 'source_owner', 'source_contract_sha256', 'provider_selection_sha256',
                    'producer_sha256', 'owner_decision_locator'))
            or type(grant['episode_binding_sha256']) is not str or not SHA256.fullmatch(grant['episode_binding_sha256'])
            or source['episode_binding_sha256'] != grant['episode_binding_sha256']
            or grant['consumer_sha256'] != _sha256(read_regular(Path(__file__).absolute()))
            or any(grant[key] != binding[key] for key in ('issuer', 'producer_sha256', 'subject', 'host', 'budget_policy', 'tokenizer'))
            or binding['semantic_contract_sha256'] != selected['source_contract_sha256']
            or binding['grant_sha256'] != _canonical_digest(grant)):
        raise RotationError('actual native source, issuer grant, semantics, or consumer code differ')
    if prepared_source:
        _native_preparation_source_v1(context, source, grant)
    now_wall, now_mono = time.time_ns() // 1000000, time.monotonic_ns()
    if (type(grant['not_before_unix_ms']) is not int or type(grant['expires_at_unix_ms']) is not int
            or not grant['not_before_unix_ms'] <= now_wall <= grant['expires_at_unix_ms']
            or type(source['observed_monotonic_ns']) is not int
            or not 0 <= now_mono - source['observed_monotonic_ns'] <= 30000000000):
        raise RotationError('native source monotonic cutoff or issuer grant is not current')
    if (type(exact) is not dict or set(exact) != {'thread_id','turn_id','response_id','usage',
            'received_at_unix_ms','stream_revision'}):
        raise RotationError('incomplete exact usage record')
    parsed = native.parse_exact_usage_v1({'method': 'rawResponse/completed', 'params': {
        'threadId': exact['thread_id'], 'turnId': exact['turn_id'], 'responseId': exact['response_id'],
        'usage': exact['usage']}}, binding['thread_id'], binding['turn_id'], exact['received_at_unix_ms'], exact['stream_revision'])
    if (parsed != exact or type(source['cutoff_revision']) is not int
            or source['cutoff_revision'] <= exact['stream_revision']
            or not 0 <= now_wall - exact['received_at_unix_ms'] <= min(30000, binding['budget_policy']['maximum_age_ms'])):
        raise RotationError('native exact-event cutoff is stale, future or unbound')
    if r2:
        _restore_window_state_v2(native, {k:source[k] for k in _WINDOW_FIELDS_V2}, grant)
    else:
        native.validate_reported_window_v1(source['reported_window'], binding, exact, source['cutoff_revision'])
    if (source['reported_window']['received_at_unix_ms'] > now_wall
            or not source['observed_monotonic_ns'] <= source['reported_window']['received_monotonic_ns'] <= now_mono):
        raise RotationError('native reported window has a foreign receipt clock')
    for key in ('producer_process', 'host_process'):
        record = source[key]
        if type(record) is not dict or set(record) != {'pid', 'creation_filetime', 'image'} or native_process_identity_v1(record['pid']) != record:
            raise RotationError('native source process died, changed or was reused')
    _hold_native_input_image_v1(Path(source['host_process']['image']), binding['host']['binary_sha256'])
    if claimed and (source['executor'] != native_process_identity_v1(os.getpid())
                    or type(source['transaction_id']) is not str or type(source['ready_oid']) is not str
                    or not re.fullmatch('[0-9a-f]{32}', source['transaction_id']) or not OID.fullmatch(source['ready_oid'])):
        raise RotationError('native input consumption belongs to a different or interrupted executor')


def _revision_plan(snapshot, grant, source_ref, grant_ref, old_source, old_grant, ceiling):
    source, authority = canonical(snapshot), canonical(grant)
    return dict(source_bytes=source, grant_bytes=authority, authority_ceiling=ceiling,
                updates={source_ref: (_typed_blob_oid(source), old_source),
                         grant_ref: (_typed_blob_oid(authority), old_grant)})


def prepare_native_source_update_v1(context, snapshot, grant, *, expected_source_oid, expected_grant_oid):
    """Pure plan for the EXISTING claim writer, after actual source/issuer verification.

    Called only by the admitted owned-stdio source owner, not exposed as a caller
    JSON CLI. READY comes from the actual reader callback; REVOKED is published
    before any dispatch/injection and on disconnect/finally. Old objects remain
    under the existing retained-object anchors. No new storage service is added.
    """
    refs = native_input_revision_refs_v1(context)
    if (type(snapshot) is not dict or snapshot.get('schema') not in {'implementaudit.native-rotation-source.v3', 'implementaudit.native-rotation-source.v4', 'implementaudit.native-rotation-source.v5'}
            or snapshot.get('phase') not in {'READY', 'REVOKED', 'CLOSED'}
            or type(grant) is not dict or grant.get('schema') != ('implementaudit.native-rotation-owner-grant.v2' if snapshot.get('schema') == 'implementaudit.native-rotation-source.v5' else 'implementaudit.native-rotation-owner-grant.v1')
            or any(value is not None and not OID.fullmatch(value) for value in (expected_source_oid, expected_grant_oid))):
        raise RotationError('native source revision plan is malformed')
    return _revision_plan(snapshot, grant, refs['source'], refs['grant'], expected_source_oid,
                          expected_grant_oid, 'INERT_OWNER_UPDATE_PLAN_NO_ADMISSION')


def reconcile_native_publication_v1(context, reservation_id):
    """Close only a real exact canonical JOIN; absent/partial F2-F5 is STOP.

    Never overwrites an archive, turns CLAIMED back into READY, infers success
    from child exit, or invents a recovery generation. A failed read leaves the
    one-shot consumption intact for the existing owner's manual reconciliation.
    """
    _native_selection_v1(context)
    refs = native_input_revision_refs_v1(context)
    source_oid = read_ref(context['repo'], refs['source'])
    source = _json_blob(context['repo'], source_oid)
    if (source.get('reservation_id') != reservation_id or 'transaction_id' not in source
            or source.get('phase') not in {'CLAIMED', 'REVOKED'}):
        raise RotationError('native reservation has no exact issued consumption to reconcile')
    joined = require_current_generation_join_v1(context)
    observation = joined.get('archive_manifest', {}).get('native_input', {}).get('observation')
    if (type(observation) is not dict
            or any(observation.get(key) != value for key, value in source['binding'].items())
            or observation.get('exact_usage') != source['exact_usage']
            or observation.get('reported_window') != source.get('reported_window')
            or observation.get('cutoff_revision') != source['cutoff_revision']):
        raise RotationError('STOP_NATIVE_SOURCE_CLAIM_HAS_NO_EXACT_ACCEPTED_PUBLICATION')
    resolved = dict(source, phase='CLOSED', resolution={
        'status': 'EXACT_CANONICAL_JOIN_VERIFIED', 'pointer_oid': joined['pointer_oid'],
        'receipt_token': joined['receipt_token'], 'epoch_oid': joined['epoch_oid'],
        'authority_ceiling': 'EFFECT_READBACK_ONLY_NO_NATIVE_QUALIFICATION'})
    oid = write_blob(context, canonical(resolved))
    updates = retention_updates(context, [oid, source_oid])
    updates[refs['source']] = (oid, source_oid)
    # Fence the exact authority tuple that earned JOIN. Never adopt newer
    # controller/invalidation heads merely because pointer/marker stayed equal.
    observed = {'controller': context['controller_oid'], 'pointer': joined['pointer_oid'],
                'marker': joined['marker_oid'], 'invalidation': joined['pointer']['invalidation_oid']}
    if authorities(context) != observed:
        raise RotationError('canonical outcome changed during native source reconciliation')
    guards = owner_guards(context, observed)
    receipt_ref_value, receipt_oid = joined['receipt_token'].split('@')
    guards[receipt_ref_value] = receipt_oid
    update_refs(context, updates, guards)
    return resolved['resolution']


def _resolve_native_input_state_v1(native, controller):
    """Fresh CLI: consume one durable source revision, preserving both clocks.

    This is the fixed receiver selected by canonical_rotation_inputs.py. No
    observe() call re-stamps a retained event. CLAIMED survives process death;
    another CLI cannot reconstruct it as READY. Partial/unknown results require
    existing-owner reconciliation; a new genuine source event is a new episode.
    """
    global _NATIVE_INPUT_RESOLVED_V1
    if type(controller) is not str or not CONTROLLER.fullmatch(controller):
        raise native.NativeInputError('NATIVE_INPUT_EXISTING_OWNER_SELECTION_ABSENT')
    fresh = _FRESH_NATIVE_OPERATION_V1.get()
    if fresh is not None:
        context, source = fresh
        if controller != context['controller']:
            raise native.NativeInputError('FRESH_NATIVE_FOREIGN_CONTROLLER')
        return source.resolve_v1(native,controller)
    waiter = None
    effect = None
    def mark_attempt():
        nonlocal effect
        effect = 'attempted'
    try:
        if _NATIVE_INPUT_RESOLVED_V1 is not None:
            state, context, expected, source, grant, waiter = _NATIVE_INPUT_RESOLVED_V1
            if context['controller'] != controller:
                raise RotationError('native input cannot cross its actual selected controller')
            effect = 'confirmed'
            waiter.check()  # Independent signal before any Git/namespace work.
            effect = 'cached_readback'
            if not refs_match(context['repo'], expected):
                raise RotationError('native source or grant head changed')
            effect = 'confirmed'
            _validate_native_revision_v1(context, source, grant, native, claimed=True)
            _native_preparation_require_consumer_v1(context, source, grant, expected, claimed=True)
            waiter.check()
            return state
        borrowed = _NATIVE_PREDECESSOR_BINDING_V1
        if borrowed is None:
            context, predecessor = discover(controller), None
        elif type(borrowed) is _NativePredecessorReadV1:
            context, predecessor = borrowed.take(controller)
        else:
            raise RotationError('native predecessor binding is not the existing owner read')
        _native_selection_v1(context)
        refs = native_input_revision_refs_v1(context)
        heads = read_refs(context['repo'], refs.values())
        if any(value is None for value in heads.values()):
            raise RotationError('native source or grant revision is absent')
        source = _json_blob(context['repo'], heads[refs['source']])
        grant = _json_blob(context['repo'], heads[refs['grant']])
        _validate_native_revision_v1(context, source, grant, native)
        _native_preparation_require_consumer_v1(context, source, grant, heads)
        waiter = NativeCancellationWaitV1(source['cancellation'], source['producer_process'], source['reservation_id'])
        if predecessor is None:
            predecessor = resolve_predecessor(context)
        helper = projection_helper()
        if source['binding']['subject'] != helper._native_subject(predecessor):
            raise RotationError('native source names a different canonical pair or receipt')
        import secrets
        claimed = dict(source, phase='CLAIMED', ready_oid=heads[refs['source']],
                       executor=native_process_identity_v1(os.getpid()), transaction_id=secrets.token_hex(16))
        def recheck_claim():
            waiter.check()
            _validate_native_revision_v1(context, source, grant, native)
            waiter.check()
        check_claim = recheck_claim if source['schema'] == 'implementaudit.native-rotation-source.v5' else None
        if check_claim:
            check_claim()
        _dg18_maintenance_effect_v1(context, 'spend_selected_dg18_rotation_once_v1', canonical(claimed),
            source_ref=refs['source'], expected_source_oid=heads[refs['source']], grant_oid=heads[refs['grant']])
        oid = write_blob(context, canonical(claimed))
        updates = retention_updates(context, [oid, *heads.values()])
        updates[refs['source']] = (oid, heads[refs['source']])
        guards = predecessor_guards(context, predecessor)
        guards[refs['grant']] = heads[refs['grant']]
        waiter.check()
        update_refs(context, updates, guards, claim_recheck=check_claim, claim_started=mark_attempt)
        # update_refs verified the entire transaction. Later cancellation cannot undo consumption.
        effect = 'confirmed'
        waiter.check()
        expected = {refs['source']: oid, refs['grant']: heads[refs['grant']]}
        effect = 'rechecking'
        if not refs_match(context['repo'], expected):
            raise RotationError('native source consumption has an unknown effect; reconcile before retry')
        effect = 'confirmed'
        _validate_native_revision_v1(context, claimed, grant, native, claimed=True)
        if borrowed is not None:
            borrowed.verify()  # Fresh full tuple after acquisition; never a cached authority.
        if source['schema'] == 'implementaudit.native-rotation-source.v5':
            state = _restore_window_state_v2(native, {k:source[k] for k in _WINDOW_FIELDS_V2}, grant)
            state._verified_window_interval = grant['not_before_unix_ms'], grant['expires_at_unix_ms']
        else:
            state = native.NativeInputState(source['binding'])
            state._snapshot = source['exact_usage']
            state._reported_window = source['reported_window']
            state._received_monotonic_ns = source['observed_monotonic_ns']
            state._revision = source['cutoff_revision']
            state._quiescent = True
        state._native_revision_guards = expected
        state._native_cancellation_wait = waiter
        _NATIVE_INPUT_RESOLVED_V1 = (state, context, expected, claimed, grant, waiter)
        return state
    except (RotationError, native.NativeInputError, OSError, KeyError, TypeError, ValueError) as exc:
        if waiter is not None and _NATIVE_INPUT_RESOLVED_V1 is None:
            waiter.close()
        if effect == 'cached_readback':
            raise native.NativeInputOutcomeUnknown('NATIVE_CLAIM_CONFIRMED_CURRENT_HEADS_UNKNOWN_RECONCILIATION_REQUIRED') from exc
        if effect == 'confirmed':
            raise native.NativeInputError('NATIVE_CLAIM_CONFIRMED_VALIDATION_FAILED_RECONCILIATION_REQUIRED') from exc
        if effect is not None or isinstance(exc, (NativeClaimUncertain, native.NativeInputOutcomeUnknown)):
            raise native.NativeInputOutcomeUnknown('NATIVE_CLAIM_OUTCOME_UNKNOWN_RECONCILIATION_REQUIRED') from exc
        raise native.NativeInputError('NATIVE_INPUT_DURABLE_SOURCE_UNAVAILABLE_OR_CONSUMED') from exc


def owner_guards(context, observed, *, exclude=()):
    return {context[key + "_ref"]: observed[key]
            for key in ("controller", "pointer", "marker", "invalidation") if key not in exclude}


# Proposed private addition to claim-run-rotation.py. No new public grant input.
import contextvars as _c02_contextvars
import threading as _c02_threading


class C02MaterializationUnknown(RotationError):
    """An attempted effect raced withdrawal or has uncertain completion."""


_C02_LIVE_OPERATION_V1 = _c02_contextvars.ContextVar('claim_owned_c02_operation', default=None)
_C02_SELECTED_SOURCE_V1 = _c02_contextvars.ContextVar('claim_c02_selected_source', default=None)
_C02_SOURCE_CUSTODY_V1 = _c02_contextvars.ContextVar('claim_c02_source_custody', default=None)


def _resolve_c02_materializer_capabilities_v1(context, request):
    """Fixed actual-owner seam, never a caller callback or JSON permission.

    The existing owned-stdio source currently supplies held physical prefixes
    and compaction/resume summaries. It does not yet supply the authoritative
    mapping of all native boundaries/adjudications to a complete live interval.
    Neither that missing fact nor an actual scoped issuer is invented here.
    Only the existing selected source owner may wire its concrete live census
    and issuer leases here after their actual admission. Production stays shut.
    """
    selected = _C02_SELECTED_SOURCE_V1.get()
    if selected is None:
        raise RotationError('C02_COMPLETE_ORDERED_INTERVAL_AND_SCOPED_ISSUER_LEASE_UNAVAILABLE')
    _, source, issuer = selected
    source.verify(); issuer.verify()
    return source, issuer


def _c02_materializer_selection_v1(context):
    live = _C02_SELECTED_SOURCE_V1.get()
    selected = live[0] if live is not None else _C02_ADMITTED_OWNER_SELECTION_V1
    keys = {'repo', 'controller', 'claim_id', 'run_root_identity', 'census_owner',
            'issuer', 'source_contract_locator', 'owner_decision_locator'}
    if (type(selected) is not dict or set(selected) != keys
            or any(not isinstance(value, str) or not value for value in selected.values())
            or Path(selected['repo']) != context['repo'] or not Path(selected['repo']).is_absolute()
            or any(selected[key] != context[key] for key in _CLAIM_IDENTITY_FIELDS)):
        raise RotationError('C02 actual scoped owner selection is unavailable or foreign')
    safe_chain(context['repo'])
    return selected


def _c02_require_live_operation_v1(context):
    operation = _C02_LIVE_OPERATION_V1.get()
    if operation is None or operation.context is not context:
        raise RotationError('C02 accepting effect requires the existing owned-stdio live operation')
    operation.verify()
    return operation


class _C02PublicationInputs(_NativePublicationInputs):
    """The existing update_refs checkpoint ABI, with an independently live veto."""
    def __init__(self, retained, operation):
        self.retained, self.operation = retained, operation

    def verify(self):
        self.operation.verify()
        if self.retained is not None:
            self.retained.verify()
        self.operation.verify()

    def ref_guards_v1(self):
        self.operation.verify()
        return (self.retained.ref_guards_v1()
                if isinstance(self.retained, _NativePublicationInputs) else {})

    def verified_ref_guards_v1(self):
        # C02's live source/issuer checks intervene between native checks.
        # Preserve their order instead of coalescing across that boundary.
        self.verify()
        return self.ref_guards_v1()

    def before_effect(self):
        self.verify()
        prior = self.retained.before_effect() if isinstance(self.retained, _NativePublicationInputs) else None
        return prior, self.operation.checkpoint()

    def after_effect(self, checkpoint):
        prior, stamp = checkpoint
        self.operation.after_effect(stamp)
        if prior is not None:
            self.retained.after_effect(prior)
        if self.retained is not None:
            self.retained.verify()
        self.operation.after_effect(stamp)


def _c02_compose_live_inputs_v1(context, retained):
    operation = _c02_require_live_operation_v1(context)
    if isinstance(retained, _C02PublicationInputs):
        if retained.operation is not operation:
            raise RotationError('C02 live operation changed')
        return retained
    return _C02PublicationInputs(retained, operation)


@_scoped_git
def _c02_withdraw_owned_revision_v1(context, role, owned_oids):
    """One-way denial only; never overwrite another reservation or revive one."""
    refs = _c02_owner_revision_refs_v1(context)
    ref = refs['grant_ref' if role == 'issuer' else 'ref']
    old = read_ref(context['repo'], ref)
    if old is None or old not in owned_oids:
        return
    value = _json_blob(context['repo'], old)
    if role == 'issuer':
        if value.get('revoked') is True:
            return
        value['revoked'] = True
    else:
        if value.get('census_complete') is False:
            return
        value.update(census_complete=False, ordering='WITHDRAWN_NO_ADMISSION')
    oid = write_blob(context, canonical(value))
    updates = retention_updates(context, [old, oid])
    updates[ref] = (oid, old)
    # This denial must not inherit the accepting operation's now-invalid guard.
    try:
        update_refs(context, updates, {context['controller_ref']: context['controller_oid']})
    except CASFailure:
        current = read_ref(context['repo'], ref)
        if current == oid:
            return
        if current not in owned_oids:
            return  # A different revision is never overwritten by this cleanup.
        raise


class _C02OwnedOperation:
    def __init__(self, context, token, decision, source, issuer):
        self.context, self.token = context, token
        self._source_custody = _C02_SOURCE_CUSTODY_V1.get()
        self.decision_bytes = canonical(decision)
        self.source, self.issuer = source, issuer
        for capability, names in ((source, ('verify', 'checkpoint', 'census')),
                                  (issuer, ('verify', 'checkpoint', 'grant'))):
            if callable(capability) or any(not callable(getattr(capability, name, None)) for name in names):
                raise RotationError('C02 actual owner lease interface is incomplete; booleans are not authority')
        self._lock = _c02_threading.Lock()
        self.invalidated = _c02_threading.Event()
        self._reason = None
        self._closed = False
        self._source_intents, self._grant_intents = set(), set()
        self._initial = (source.checkpoint(), issuer.checkpoint())
        self.verify()

    def verify(self):
        if self._source_custody is not None:
            self._source_custody.verify()
        with self._lock:
            if self._reason is not None or self._closed:
                raise RotationError('C02 owner operation invalidated: ' + str(self._reason or 'closed'))
        self.source.verify()
        self.issuer.verify()
        if (self.source.checkpoint(), self.issuer.checkpoint()) != self._initial:
            raise RotationError('C02 source or issuer lease revision advanced')
        with self._lock:
            if self._reason is not None or self._closed:
                raise RotationError('C02 owner operation changed while verified')

    def checkpoint(self):
        self.verify()
        return self._initial

    def after_effect(self, stamp):
        try:
            self.verify()
            if stamp != self._initial:
                raise RotationError('C02 publication checkpoint was substituted')
        except BaseException as exc:
            raise C02MaterializationUnknown('C02 effect raced source/issuer withdrawal; exact readback required') from exc

    def register_intent(self, source_oid, grant_oid):
        # Intent is recorded before CAS, so a landed-but-unknown write cannot be
        # forgotten because a post-CAS success flag was never set.
        with self._lock:
            self._source_intents.add(source_oid)
            self._grant_intents.add(grant_oid)

    def cancel_now(self, reason='SOURCE_ADVANCED'):
        if reason not in {'SOURCE_ADVANCED', 'CONNECTION_LOST', 'ISSUER_WITHDRAWN', 'SOURCE_CLOSED'}:
            raise RotationError('unknown C02 owner signal')
        # Signal-only first pass. No Git, source read, callback or blocking cleanup.
        with self._lock:
            self._reason = reason
            self.invalidated.set()

    def signal(self, reason):
        self.cancel_now(reason)
        with self._lock:
            source_oids, grant_oids = set(self._source_intents), set(self._grant_intents)
        if reason == 'ISSUER_WITHDRAWN':
            _c02_withdraw_owned_revision_v1(self.context, 'issuer', grant_oids)
        else:
            _c02_withdraw_owned_revision_v1(self.context, 'source', source_oids)

    def before_context_request(self, method):
        self.signal('SOURCE_ADVANCED')
        raise RotationError('C02 reservation withdrawn before context dispatch; reacquire outside this operation')

    def after_native_record(self):
        self.signal('SOURCE_ADVANCED')

    def disconnect(self):
        self.signal('CONNECTION_LOST')

    def issuer_withdrawn(self):
        self.signal('ISSUER_WITHDRAWN')


_FRESH_NATIVE_OPERATION_V1 = _c02_contextvars.ContextVar('claim_fresh_native_operation', default=None)


def _selected_provider(held, expected, module, *, c02):
    import ast
    producer = held.enter_context(PinnedFile(expected, max_bytes=512 * 1024))
    raw = producer.read()
    pin, template = _owned_source_template_pin_v1(
        raw, 'C02 selected owner has no unique fixed provider declaration' if c02 else
        'fresh native provider declaration is not unique', ast)
    if template not in _NATIVE_SOURCE_OWNER_TEMPLATE_SHA256S:
        raise RotationError('C02 materialized owner differs from the shared reviewed source template' if c02 else
                            'fresh native source differs from reviewed template')
    if _source_provider_pin_invalid_v1(pin):
        raise RotationError('C02 actual provider is not selected' if c02 else 'fresh native fixed provider pin is invalid')
    provider = held.enter_context(PinnedFile(Path(pin['path']), max_bytes=256 * 1024))
    payload = provider.read()
    if len(payload) != pin['bytes'] or _sha256(payload) != pin['sha256']:
        raise RotationError('C02 provider differs from its governed pin' if c02 else 'fresh native fixed provider changed')
    if c02:
        custody = held.enter_context(RetainedInputs([expected, Path(pin['path'])]))
        name = 'get_selected_c02_materializer_v1'
    else:
        custody = producer, provider
        name = 'get_selected_fresh_rotation_v1'
    getter = getattr(module, name, None)
    compiled = compile(raw, str(expected), 'exec', dont_inherit=True)
    code = next((item for item in compiled.co_consts if isinstance(item, types.CodeType)
                 and item.co_name == name), None)
    if (type(getter) is not types.FunctionType or code is None or getter.__closure__ is not None
            or getter.__globals__ is not module.__dict__
            or getter.__code__.replace(co_filename=str(expected)) != code):
        raise RotationError('C02 source getter is not the fixed reviewed source function' if c02 else
                            'fresh native getter is not the fixed physical function')
    return getter, custody


@contextlib.contextmanager
def fresh_canary_native_operation_v1(context, *, _selected_source_owner):
    """Actual selected current-native source in this one existing owner process.

    This does not reopen the historical Windows durable-receiver profile. The
    fixed getter is verified against the governed physical template and provider.
    The source itself owns the live pipe, issuer, clocks and source/grant CAS.
    """
    if _FRESH_NATIVE_OPERATION_V1.get() is not None:
        raise RotationError('fresh native operation cannot nest')
    expected = context['repo'] / 'skills/implementaudit/scripts/compaction-source-owner-codex-app.py'  # source repo: separately provisioned current-native owner
    if (type(_selected_source_owner) is not types.ModuleType or
            Path(_selected_source_owner.__file__).absolute() != expected):
        raise RotationError('fresh native source must be the physical materialized owner')
    with contextlib.ExitStack() as held:
        getter, (producer, provider) = _selected_provider(held, expected, _selected_source_owner, c02=False)
        source=getter(context)
        token=_FRESH_NATIVE_OPERATION_V1.set((context,source))
        try:
            yield source
            producer.verify(); provider.verify(); source.verify()
        finally:
            _FRESH_NATIVE_OPERATION_V1.reset(token)


@contextlib.contextmanager
def c02_owned_operation_v1(context, invalidation_token, decision, *, _selected_source_owner=None):
    """Use the same materialized, template-bound existing owner as native OR."""
    selected_token = custody_token = None
    with contextlib.ExitStack() as held:
        if _selected_source_owner is not None:
            # Admission binds the separately provisioned source repo companion.
            expected = context['repo'] / 'skills/implementaudit/scripts/compaction-source-owner-codex-app.py'  # source repo owner
            if (type(_selected_source_owner) is not types.ModuleType
                    or Path(_selected_source_owner.__file__).absolute() != expected
                    or _C02_SELECTED_SOURCE_V1.get() is not None):
                raise RotationError('C02 binding must come from the existing materialized source owner')
            getter, retained = _selected_provider(held, expected, _selected_source_owner, c02=True)
            binding = getter(context, decision)
            selected_token = _C02_SELECTED_SOURCE_V1.set(binding)
            custody_token = _C02_SOURCE_CUSTODY_V1.set(retained)
        try:
            with _c02_acquired_operation_v1(context, invalidation_token, decision) as operation:
                yield operation
        finally:
            if custody_token is not None:
                _C02_SOURCE_CUSTODY_V1.reset(custody_token)
            if selected_token is not None:
                _C02_SELECTED_SOURCE_V1.reset(selected_token)

@contextlib.contextmanager
def _c02_acquired_operation_v1(context, invalidation_token, decision):
    _c02_materializer_selection_v1(context)
    exact_authority_token(context, 'invalidation', invalidation_token)
    if _C02_LIVE_OPERATION_V1.get() is not None:
        raise RotationError('nested C02 owner operation is forbidden')
    request = {key: context[key] for key in _CLAIM_IDENTITY_FIELDS}
    request.update(invalidation_token=invalidation_token, decision_id=decision.get('decision_id'))
    source, issuer = _resolve_c02_materializer_capabilities_v1(context, request)
    operation = _C02OwnedOperation(context, invalidation_token, decision, source, issuer)
    token = _C02_LIVE_OPERATION_V1.set(operation)
    try:
        yield operation
        operation.verify()
    except BaseException:
        # Preserve the original error. Cleanup never restores the old authority.
        try:
            operation.signal('SOURCE_CLOSED')
        except BaseException:
            pass
        raise
    finally:
        with operation._lock:
            operation._closed = True
        _C02_LIVE_OPERATION_V1.reset(token)


def _c02_project_owned_interval_v1(context, interval, original):
    """Validate metadata from the actual source lease; never infer absent events."""
    keys = {'schema', 'source_owner', 'source_cutoff', 'subject', 'interval_start', 'interval_end',
            'complete', 'covered_boundary_kinds', 'covers_adjudications', 'events'}
    selected = _c02_materializer_selection_v1(context)
    if (type(interval) is not dict or set(interval) != keys
            or interval['schema'] != 'implementaudit.c02-owned-interval.v1'
            or interval['source_owner'] != selected['census_owner']
            or interval['subject'] != {key: context[key] for key in _CLAIM_IDENTITY_FIELDS}
            or interval['complete'] is not True or interval['covers_adjudications'] is not True
            or interval['covered_boundary_kinds'] != sorted(BOUNDARIES)
            or not isinstance(interval['source_cutoff'], str) or not interval['source_cutoff']
            or type(interval['interval_start']) is not int or type(interval['interval_end']) is not int
            or not 0 <= interval['interval_start'] <= interval['interval_end']
            or type(interval['events']) is not list or not 0 < len(interval['events']) <= 4096):
        raise RotationError('C02 complete all-boundary/adjudication source interval is unavailable')
    previous = interval['interval_start'] - 1
    found = False
    later, prior, event_ids, native_oids, decisions = [], [], set(), set(), set()
    guards = {}
    for row in interval['events']:
        if (type(row) is not dict or type(row.get('sequence')) is not int
                or not previous < row['sequence'] <= interval['interval_end']):
            raise RotationError('C02 source order is unknown, duplicated or reversed')
        previous = row['sequence']
        if row.get('kind') == 'native-boundary':
            if set(row) != {'sequence', 'kind', 'event_id', 'invalidation_oid', 'boundary'}:
                raise RotationError('C02 source boundary descriptor is malformed')
            event = {key: row[key] for key in ('event_id', 'invalidation_oid', 'boundary')}
            if row['event_id'] in event_ids or row['invalidation_oid'] in native_oids or row['boundary'] not in BOUNDARIES:
                raise RotationError('C02 source boundary is ambiguous or unsupported')
            actual = invalidation_record(context, row['invalidation_oid'])
            if actual != {'event': row['event_id'], 'oid': row['invalidation_oid'], 'boundary': row['boundary']}:
                raise RotationError('C02 source boundary does not bind the retained native object')
            require_anchor(context, row['invalidation_oid'])
            guards[anchor_ref(context, row['invalidation_oid'])] = row['invalidation_oid']
            event_ids.add(row['event_id']); native_oids.add(row['invalidation_oid'])
            if event == original:
                found = True
            elif found:
                later.append(event)
        elif row.get('kind') == 'adjudication':
            if set(row) != {'sequence', 'kind', 'record_oid'} or row['record_oid'] in decisions:
                raise RotationError('C02 source adjudication descriptor is ambiguous')
            record = _c02_read_correction_v1(context, row['record_oid'])
            if record['observation']['invalidation_oid'] == original['invalidation_oid'] and not found:
                raise RotationError('C02 adjudication precedes its source-mapped erroneous event')
            prior.append({'observation': record['observation'], 'decision': record['decision']})
            decisions.add(row['record_oid'])
            guards[anchor_ref(context, row['record_oid'])] = row['record_oid']
        else:
            raise RotationError('C02 source interval has an unclassified owner event')
    if not found:
        raise RotationError('C02 exact erroneous event is absent from the admitted source interval')
    local, local_guards = _c02_retained_decisions_v1(context)
    if decisions != {oid for _, oid in local}:
        raise RotationError('C02 source census omitted or invented retained adjudications')
    guards.update(local_guards)
    return {'schema': 'implementaudit.c02-owner-snapshot.v1', 'source_owner': interval['source_owner'],
            'source_cutoff': interval['source_cutoff'], 'ordering': 'SOURCE_OWNER_COMPLETE_SEQUENCE',
            'census_complete': True, 'erroneous_event': original, 'later_boundaries': later,
            'prior_decisions': prior}, guards


@_scoped_git
def materialize_c02_owner_revisions_v1(context, invalidation_token, decision, *, correction_record_oid=None):
    """Publish admitted existing-owner facts through the sole claim writer.

    No source snapshot, grant, callback or approval flag is accepted from CLI.
    Complete ordered facts and the conditional issuer decision come from the
    two live capabilities selected by the existing owner. This changes only
    the already registered C02 revision heads and retained-object anchors.
    """
    operation = _c02_require_live_operation_v1(context)
    if operation.token != invalidation_token or operation.decision_bytes != canonical(decision):
        raise RotationError('C02 materialization substituted its selected operation')
    with rotation_lease(context):
        _superseding_action(context)
        source = native_resume_source(context)
        predecessor, observed = source['predecessor'], source['observed']
        event_oid = exact_authority_token(context, 'invalidation', invalidation_token)
        if observed['invalidation'] != event_oid:
            raise CASFailure('newer native boundary preempted C02 materialization')
        event = invalidation_record(context, event_oid)
        original = {'event_id': event['event'], 'invalidation_oid': event_oid, 'boundary': event['boundary']}
        refs = _c02_owner_revision_refs_v1(context)
        old = read_refs(context['repo'], refs.values())
        request = {key: context[key] for key in _CLAIM_IDENTITY_FIELDS}
        request.update(context=context, invalidation_token=invalidation_token, decision_id=decision['decision_id'],
            code_sha256=_sha256(read_regular(Path(__file__).absolute())),
            projection_code_sha256=_sha256(read_regular(Path(__file__).absolute().with_name('rotate-canonical-state.py'))),
            correction_record_oid=correction_record_oid,
            effect='C02_FRESH_TRANSITION' if correction_record_oid is not None else 'APPEND_ONLY_NO_CURRENTNESS')
        snapshot, history_guards = _c02_project_owned_interval_v1(context, operation.source.census(request), original)
        observation = {'schema': 'implementaudit.c02-observation.v1',
            **{key: context[key] for key in _CLAIM_IDENTITY_FIELDS},
            'pointer_oid': observed['pointer'], 'receipt_oid': predecessor['receipt_oid'],
            'marker_oid': observed['marker'], **original, 'later_boundaries': snapshot['later_boundaries']}
        proposal = propose_c02_correction_v1(observation, decision, snapshot['prior_decisions'])
        if snapshot['later_boundaries']:
            raise RotationError('C02 source census has a newer applicable boundary; no materialization')
        correction = None
        if correction_record_oid is not None:
            correction = _c02_read_correction_v1(context, correction_record_oid)
            if correction['observation'] != observation or correction['decision'] != decision:
                raise RotationError('C02 conditional successor substituted its original accepted append')
            request['fresh_scope'] = _c02_fresh_grant_scope_v1(context, correction, correction_record_oid,
                                                           predecessor, snapshot['source_cutoff'])
        request.update(source_cutoff=snapshot['source_cutoff'],
                       expected_old=getattr(operation.source, 'expected_old', None))
        grant = operation.issuer.grant(request)
        snapshot['grant'] = decode_json(canonical(grant))
        plan = prepare_c02_owner_revision_update_v1(context, snapshot, grant,
            expected_source_oid=old[refs['ref']], expected_grant_oid=old[refs['grant_ref']])
        source_oid, grant_oid = plan['updates'][refs['ref']][0], plan['updates'][refs['grant_ref']][0]
        locator = dict(ref=refs['ref'], oid=source_oid, grant_ref=refs['grant_ref'], grant_oid=grant_oid)
        if correction is None:
            _c02_verify_grant_v1(snapshot, request, observation, decision)
        else:
            _c02_admission_material_v1(context, correction, correction_record_oid, predecessor,
                                      snapshot, locator, request['code_sha256'], request['projection_code_sha256'])
        operation.verify()
        guards = owner_guards(context, observed)
        guards.update({predecessor['receipt_ref']: predecessor['receipt_oid'], 'HEAD': predecessor['head']})
        guards.update(history_guards)
        if old == {refs['ref']: source_oid, refs['grant_ref']: grant_oid}:
            operation.verify()
            if read_refs(context['repo'], {**guards, **old}) != {**guards, **old}:
                raise CASFailure('C02 exact materialization retry changed during readback')
            return {'status': 'EXACT_REVISION_RETRY_NO_EFFECT', 'source_oid': source_oid, 'grant_oid': grant_oid,
                    'effect': request['effect'], 'currentness_restored': False}
        operation.register_intent(source_oid, grant_oid)
        if write_blob(context, plan['source_bytes']) != source_oid or write_blob(context, plan['grant_bytes']) != grant_oid:
            raise RotationError('C02 materialized revision bytes changed')
        updates = retention_updates(context, [source_oid, grant_oid, *old.values()])
        updates.update(plan['updates'])
        try:
            update_refs(context, updates, guards, observation=_c02_compose_live_inputs_v1(context, None))
            operation.verify()
            current = read_refs(context['repo'], refs.values())
            if current != {refs['ref']: source_oid, refs['grant_ref']: grant_oid}:
                raise CASFailure('C02 materialized revisions changed during readback')
        except BaseException as exc:
            try:
                current = read_refs(context['repo'], refs.values())
            except BaseException:
                # The issued CAS may have landed. Failed reconciliation is not
                # evidence of no effect and must not demote UNKNOWN to a plain
                # custody/read error that a caller could treat as retryable.
                current = None
            landed = current is not None and (current.get(refs['ref']) == source_oid
                                              or current.get(refs['grant_ref']) == grant_oid)
            if current is None or landed or isinstance(exc, C02MaterializationUnknown):
                try:
                    operation.signal('SOURCE_CLOSED')
                except BaseException:
                    pass
                error = C02MaterializationUnknown('C02 materialization outcome retained for exact reconciliation; no success')
                error.revision_readback = current
                raise error from exc
            raise
        require_anchor(context, source_oid); require_anchor(context, grant_oid)
        return {'status': 'OWNER_REVISIONS_MATERIALIZED', 'source_oid': source_oid, 'grant_oid': grant_oid,
                'effect': request['effect'], 'currentness_restored': False}


# Inert until the repository owner explicitly selects the existing adjudication
# role for one reviewed qualification subject. Never populate from CLI, env,
# STATE, caller configuration, or a fixture. The actual decision is external
# owner authority; this fixed receiver selection is not itself an issuer grant.
_C02_ADMITTED_OWNER_SELECTION_V1 = None


def _c02_owner_revision_refs_v1(context):
    if not isinstance(context.get('controller'), str) or not CONTROLLER.fullmatch(context['controller']):
        raise RotationError('C02 revision roles require an existing explicit controller')
    return {'ref': 'refs/implementaudit/continuity-adjudication-sources/' + context['controller'],
            'grant_ref': 'refs/implementaudit/continuity-adjudication-grants/' + context['controller']}


def prepare_c02_owner_revision_update_v1(context, snapshot, grant, *, expected_source_oid, expected_grant_oid):
    """Pure revision-update plan, NOT source/issuer admission or a publisher.

    The existing claim owner may consume this only after verifying the actual
    existing native-source facts and the scoped repository-owner decision. It
    must materialize/retain both objects using write_blob/retention_updates and
    publish with update_refs plus the exact live owner tuple. Revocation may
    independently update the grant head; no long source/decision work takes the
    namespace gate. This helper does not allocate refs or accept authority.
    """
    refs = _c02_owner_revision_refs_v1(context)
    if (type(snapshot) is not dict or snapshot.get('schema') != 'implementaudit.c02-owner-snapshot.v1'
            or type(grant) is not dict or snapshot.get('grant') != grant
            or grant.get('schema') not in {'implementaudit.c02-issuer-grant.v1', 'implementaudit.c02-fresh-transition-grant.v1'}
            or any(value is not None and (not isinstance(value, str) or not OID.fullmatch(value))
                   for value in (expected_source_oid, expected_grant_oid))):
        raise RotationError('C02 revision proposal is malformed; no authority is inferred')
    return _revision_plan(snapshot, grant, refs['ref'], refs['grant_ref'], expected_source_oid,
                          expected_grant_oid, 'INERT_REVISION_PLAN_NO_EFFECT_AUTHORITY')


def _resolve_c02_source_owner_v1(context, request):
    """Consume fixed existing-owner selection and independently live revisions.

    These are claim-owned roles in the existing Git store, not new event/pending
    storage or a second currentness writer. Actual source and issuer verification
    precede their publication; a true boolean or caller hash cannot establish it.
    """
    selected = _c02_materializer_selection_v1(context)
    if selected is None:
        raise RotationError('C02 source-owner admission unavailable: actual scoped owner selection required')
    keys = {'repo', 'controller', 'claim_id', 'run_root_identity', 'census_owner',
            'issuer', 'source_contract_locator', 'owner_decision_locator'}
    if (type(selected) is not dict or set(selected) != keys
            or any(not isinstance(value, str) or not value for value in selected.values())
            or any(selected[key] != context[key] or request.get(key) != context[key]
                   for key in _CLAIM_IDENTITY_FIELDS)
            or request.get('effect') not in {'APPEND_ONLY_NO_CURRENTNESS', 'C02_FRESH_TRANSITION'}):
        raise RotationError('C02 request is outside the fixed admitted episode')
    try:
        selected_repo = Path(selected['repo'])
        same_repo = selected_repo.is_absolute() and selected_repo == context['repo']
        if same_repo:
            safe_chain(selected_repo)
    except OSError as exc:
        raise RotationError('C02 selected repository custody is unavailable') from exc
    if not same_repo:
        raise RotationError('C02 selected repository custody changed')
    locator = _c02_owner_revision_refs_v1(context)
    source_oid = read_ref(context['repo'], locator['ref'])
    grant_oid = read_ref(context['repo'], locator['grant_ref'])
    if source_oid is None or grant_oid is None:
        raise RotationError('C02 actual source or issuer revision has not been admitted')
    snapshot = _json_blob(context['repo'], source_oid)
    grant = _json_blob(context['repo'], grant_oid)
    if (type(snapshot) is not dict or snapshot.get('source_owner') != selected['census_owner']
            or type(grant) is not dict or grant.get('issuer') != selected['issuer']
            or snapshot.get('grant') != grant):
        raise RotationError('C02 actual source owner, issuer or independently current grant disagree')
    if (read_ref(context['repo'], locator['ref']) != source_oid
            or read_ref(context['repo'], locator['grant_ref']) != grant_oid):
        raise RotationError('C02 source or issuer revision changed during resolution')
    # Existing consumers enforce census, scope, applicability, code and revocation
    # and CAS-fence both heads. No caller-provided accepting callback exists.
    return dict(locator, oid=source_oid, grant_oid=grant_oid)


def _c02_source_census_v1(context, invalidation_token, decision, *, effect='APPEND_ONLY_NO_CURRENTNESS'):
    """Resolve an owner snapshot, then verify bytes and revision outside the gate."""
    _c02_require_live_operation_v1(context)
    oid = exact_authority_token(context, "invalidation", invalidation_token)
    original = invalidation_record(context, oid)
    if original is None or original['boundary'] not in BOUNDARIES:
        raise RotationError("C02 requires one exact original native invalidation")
    request = {key: context[key] for key in _CLAIM_IDENTITY_FIELDS}
    request.update(invalidation_token=invalidation_token, event_id=original['event'],
                   decision_id=decision.get('decision_id') if type(decision) is dict else None,
                   code_sha256=_sha256(read_regular(Path(__file__).absolute())),
                   effect=effect)
    if effect == 'C02_FRESH_TRANSITION':
        request['projection_code_sha256'] = _sha256(read_regular(Path(__file__).absolute().with_name('rotate-canonical-state.py')))
    locator = _resolve_c02_source_owner_v1(context, request)
    if (type(locator) is not dict or set(locator) != {'ref', 'oid', 'grant_ref', 'grant_oid'}
            or any(not isinstance(locator[key], str) for key in locator)
            or not OID.fullmatch(locator['oid']) or not OID.fullmatch(locator['grant_oid'])
            or locator['ref'] == locator['grant_ref']):
        raise RotationError("C02 source owner returned no exact live revision locator")
    if (read_ref(context['repo'], locator['ref']) != locator['oid']
            or read_ref(context['repo'], locator['grant_ref']) != locator['grant_oid']):
        raise RotationError("C02 source or issuer grant revision changed before census read")
    source = _json_blob(context['repo'], locator['oid'])
    grant = _json_blob(context['repo'], locator['grant_oid'])
    keys = {'schema', 'source_owner', 'source_cutoff', 'ordering', 'census_complete',
            'erroneous_event', 'later_boundaries', 'prior_decisions', 'grant'}
    if (type(source) is not dict or set(source) != keys
            or source['schema'] != 'implementaudit.c02-owner-snapshot.v1'
            or source['census_complete'] is not True
            or source['ordering'] != 'SOURCE_OWNER_COMPLETE_SEQUENCE'
            or not isinstance(source['source_owner'], str) or not source['source_owner']
            or not isinstance(source['source_cutoff'], str) or not source['source_cutoff']
            or type(source['later_boundaries']) is not list or len(source['later_boundaries']) > 4096
            or type(source['prior_decisions']) is not list or len(source['prior_decisions']) > 4096):
        raise RotationError("C02 source census is incomplete or its ordering/cutoff is unknown")
    if source['grant'] != grant:
        raise RotationError('C02 source snapshot does not bind the current actual issuer grant revision')
    expected_event = {'event_id': original['event'], 'invalidation_oid': oid, 'boundary': original['boundary']}
    if source['erroneous_event'] != expected_event:
        raise RotationError("C02 census substituted the exact original invalidation")
    # Order comes only from the admitted source owner. OIDs are never timestamps.
    seen_events, seen_oids = {original['event']}, {oid}
    for row in source['later_boundaries']:
        if (type(row) is not dict or set(row) != set(expected_event)
                or not isinstance(row['event_id'], str) or not row['event_id']
                or not isinstance(row['invalidation_oid'], str) or not OID.fullmatch(row['invalidation_oid'])
                or row['event_id'] in seen_events or row['invalidation_oid'] in seen_oids
                or row['boundary'] not in BOUNDARIES):
            raise RotationError("C02 later applicable boundary census is ambiguous")
        actual = invalidation_record(context, row['invalidation_oid'])
        if actual != {'event': row['event_id'], 'oid': row['invalidation_oid'], 'boundary': row['boundary']}:
            raise RotationError("C02 later boundary differs from its retained native event")
        require_anchor(context, row['invalidation_oid'])
        seen_events.add(row['event_id'])
        seen_oids.add(row['invalidation_oid'])
    if (read_ref(context['repo'], locator['ref']) != locator['oid']
            or read_ref(context['repo'], locator['grant_ref']) != locator['grant_oid']):
        raise RotationError("C02 source or issuer grant revision changed during census read")
    return source, locator, request


def _c02_verify_grant_v1(source, request, observed, decision):
    """Check a grant resolved by the owner; a caller SHA alone grants nothing."""
    grant = source['grant']
    scope = {key: observed[key] for key in ('controller', 'claim_id', 'run_root_identity',
             'pointer_oid', 'receipt_oid', 'marker_oid', 'invalidation_oid', 'event_id')}
    if (type(grant) is not dict or set(grant) != {'schema', 'issuer', 'scope', 'kind', 'effect', 'code_sha256', 'revoked'}
            or grant['schema'] != 'implementaudit.c02-issuer-grant.v1'
            or grant['issuer'] != decision['issuer'] or grant['scope'] != scope
            or grant['kind'] != decision['kind'] or grant['effect'] != request['effect']
            or grant['code_sha256'] != request['code_sha256'] or grant['revoked'] is not False
            or _canonical_digest(grant) != decision['grant_sha256']):
        raise RotationError("C02 issuer grant is missing, revoked, or outside exact scope/code/applicability")


def _is_c02_record(record):
    return (type(record) is dict and set(record) == {'schema', 'observation', 'decision', 'source', 'expected_old', 'currentness'}
            and record['schema'] == 'implementaudit.c02-correction-record.v1'
            and record['currentness'] == 'DISABLED_PENDING_OWNER_PROTOCOL')


def _c02_retained_decisions_v1(context):
    """Read append-only decisions in existing object custody, without OID ordering."""
    prefix = f"refs/implementaudit/state-archives/{context['controller']}/objects/"
    raw = git(context['repo'], 'for-each-ref', '--format=%(refname) %(objectname)', prefix)
    rows = raw.decode('ascii', 'strict').splitlines()
    if len(rows) > 16384:
        raise RotationError("C02 retained-decision census exceeds the bounded source scan")
    records, guards = [], {}
    for row in rows:
        ref, oid = row.split(' ')
        if ref != anchor_ref(context, oid) or read_ref(context['repo'], ref) != oid:
            raise RotationError("C02 object custody census changed or has a substituted anchor")
        data = read_blob(context['repo'], oid)
        if b'"schema":"implementaudit.c02-correction-record.v1"' not in data:
            continue
        record = decode_json(data)
        if type(record) is not dict or record.get('schema') != 'implementaudit.c02-correction-record.v1':
            continue
        if not _is_c02_record(record):
            raise RotationError("retained C02 correction record is malformed")
        propose_c02_correction_v1(record['observation'], record['decision'], [])
        if any(record['observation'][key] != context[key] for key in _CLAIM_IDENTITY_FIELDS):
            raise RotationError("retained C02 decision belongs to another claim")
        records.append((record, oid))
        guards[ref] = oid
    return records, guards


@_scoped_git
def prepare_c02_correction_v1(context, invalidation_token, decision):
    """Inert source-owned census/admission preparation; no ref or blob writes.

    Production remains fail closed until its actual source-owner resolver is
    admitted. Even an admitted grant here permits only append-only adjudication;
    it cannot reinstate a receipt or supply fresh continuity transition semantics.
    """
    source, locator, request = _c02_source_census_v1(context, invalidation_token, decision)
    live = managed(context)
    joined = _read_generation_evidence_v1(context, live)
    receipt, receipt_oid = split_receipt_token(context, joined['receipt_token'])
    event = source['erroneous_event']
    observed = {'schema': 'implementaudit.c02-observation.v1',
                **{key: context[key] for key in _CLAIM_IDENTITY_FIELDS},
                'pointer_oid': live['pointer'], 'receipt_oid': receipt_oid, 'marker_oid': live['marker'],
                **event, 'later_boundaries': source['later_boundaries']}
    local, local_guards = _c02_retained_decisions_v1(context)
    prior = source['prior_decisions'] + [{'observation': row['observation'], 'decision': row['decision']} for row, _ in local]
    proposal = propose_c02_correction_v1(observed, decision, prior)
    _c02_verify_grant_v1(source, request, observed, decision)
    if live['invalidation'] != event['invalidation_oid']:
        raise CASFailure("C02 original invalidation was preempted by a newer boundary")
    expected = owner_guards(context, live)
    expected[receipt] = receipt_oid
    expected[locator['ref']] = locator['oid']
    expected[locator['grant_ref']] = locator['grant_oid']
    expected.update(local_guards)
    record = {'schema': 'implementaudit.c02-correction-record.v1', 'observation': observed,
              'decision': decision, 'source': dict(locator, source_owner=source['source_owner'], source_cutoff=source['source_cutoff']),
              'expected_old': dict(proposal['expected_old'], controller_oid=live['controller'], receipt_ref=receipt),
              'currentness': 'DISABLED_PENDING_OWNER_PROTOCOL'}
    raw = canonical(record)
    record_oid = _typed_blob_oid(raw)
    existing = [oid for row, oid in local if row['observation']['invalidation_oid'] == event['invalidation_oid']]
    if len(existing) > 1:
        raise RotationError("C02 conflicting duplicate adjudication requires owner reconciliation")
    if not refs_match(context['repo'], expected):
        raise CASFailure("C02 expected-old or source/grant revision changed during preparation")
    return {'schema': 'implementaudit.c02-prepared-correction.v1', 'invalidation_token': invalidation_token,
            'decision': decision, 'record': record, 'record_oid': record_oid, 'guards': expected,
            'existing_record_oid': existing[0] if existing else None, 'status': proposal['status'],
            'authority_ceiling': 'INERT_PREPARATION_NO_EFFECT_AUTHORITY'}


@_scoped_git
def publish_c02_correction_v1(context, prepared):
    """Append once through claim-run custody; never change currentness authorities.

    The existing rotation lease serializes correction decisions. Evidence is
    resolved and checked before update_refs takes the short namespace gate;
    native boundaries remain free to arrive and their exact ref preempts CAS.
    The live source revision guard also fences grant revocation at publication.
    """
    keys = {'schema', 'invalidation_token', 'decision', 'record', 'record_oid', 'guards',
            'existing_record_oid', 'status', 'authority_ceiling'}
    if (type(prepared) is not dict or set(prepared) != keys
            or prepared['schema'] != 'implementaudit.c02-prepared-correction.v1'
            or prepared['authority_ceiling'] != 'INERT_PREPARATION_NO_EFFECT_AUTHORITY'):
        raise RotationError("C02 publication requires one exact inert preparation")
    with rotation_lease(context), RetainedInputs(retained_owner_paths(context)) as observation:
        observation = _c02_compose_live_inputs_v1(context, observation)
        fresh = prepare_c02_correction_v1(context, prepared['invalidation_token'], prepared['decision'])
        # Local append evidence can appear after a crashed call; source/grant and
        # original expected-old bindings must still be identical on exact retry.
        for key in ('record', 'record_oid'):
            if fresh[key] != prepared[key]:
                raise CASFailure("C02 source, grant, or expected-old preparation changed")
        if fresh['status'] == 'SUPERSEDED_NEWER_BOUNDARY_NO_EFFECT':
            return {'status': fresh['status'], 'record_oid': fresh['existing_record_oid'], 'currentness_restored': False}
        if fresh['existing_record_oid'] is not None:
            require_anchor(context, fresh['existing_record_oid'])
            return {'status': 'EXACT_RETRY_NO_EFFECT', 'record_oid': fresh['existing_record_oid'], 'currentness_restored': False}
        _superseding_action(context)
        record_oid = write_blob(context, canonical(fresh['record']))
        if record_oid != fresh['record_oid']:
            raise RotationError("C02 correction object differs from its inert preparation")
        retained = [record_oid, fresh['record']['observation']['invalidation_oid'], fresh['record']['source']['oid'],
                    fresh['record']['source']['grant_oid']]
        updates = retention_updates(context, retained)
        guards = dict(fresh['guards'])
        for oid in retained:
            ref = anchor_ref(context, oid)
            if ref not in updates:
                guards[ref] = oid
        update_refs(context, updates, guards, observation=observation)
        require_anchor(context, record_oid)
        if read_blob(context['repo'], record_oid) != canonical(fresh['record']):
            raise RotationError("C02 append did not retain its exact correction bytes")
        return {'status': 'APPENDED_NO_CURRENTNESS', 'record_oid': record_oid, 'currentness_restored': False}


def _c02_read_correction_v1(context, oid):
    require_anchor(context, oid)
    record = _json_blob(context['repo'], oid)
    if not _is_c02_record(record):
        raise RotationError('C02 transition lacks an exact append-only correction record')
    proposal = propose_c02_correction_v1(record['observation'], record['decision'], [])
    expected = dict(proposal['expected_old'], controller_oid=context['controller_oid'])
    receipt = record['expected_old'].get('receipt_ref') if type(record['expected_old']) is dict else None
    if (not isinstance(receipt, str) or record['expected_old'] != dict(expected, receipt_ref=receipt)
            or any(expected[key] != context[key] for key in _CLAIM_IDENTITY_FIELDS)
            or record['observation']['later_boundaries']):
        raise RotationError('C02 correction record has changed or superseded expected-old bindings')
    split_receipt_token(context, receipt + '@' + expected['receipt_oid'])
    require_anchor(context, expected['invalidation_oid'])
    original = invalidation_record(context, expected['invalidation_oid'])
    if original != {'oid': expected['invalidation_oid'], 'event': record['observation']['event_id'], 'boundary': record['observation']['boundary']}:
        raise RotationError('C02 correction does not retain its exact erroneous occurrence')
    custody = record['source']
    if type(custody) is not dict or set(custody) != {'ref', 'oid', 'grant_ref', 'grant_oid', 'source_owner', 'source_cutoff'}:
        raise RotationError('C02 correction lacks its original source custody')
    ref_path(context['repo'], custody['ref'])
    ref_path(context['repo'], custody['grant_ref'])
    require_anchor(context, custody['oid'])
    require_anchor(context, custody['grant_oid'])
    original_source = _json_blob(context['repo'], custody['oid'])
    if (type(original_source) is not dict or original_source.get('schema') != 'implementaudit.c02-owner-snapshot.v1'
            or original_source.get('census_complete') is not True
            or original_source.get('ordering') != 'SOURCE_OWNER_COMPLETE_SEQUENCE'
            or original_source.get('source_owner') != custody['source_owner']
            or original_source.get('source_cutoff') != custody['source_cutoff']
            or original_source.get('later_boundaries') != [] or type(original_source.get('grant')) is not dict):
        raise RotationError('C02 original source snapshot is incomplete or substituted')
    if read_blob(context['repo'], custody['grant_oid']) != canonical(original_source['grant']):
        raise RotationError('C02 original issuer grant object differs from retained source admission')
    original_code = original_source['grant'].get('code_sha256')
    if not isinstance(original_code, str) or not SHA256.fullmatch(original_code):
        raise RotationError('C02 original source has no exact companion code binding')
    _c02_verify_grant_v1(original_source, {'code_sha256': original_code, 'effect': 'APPEND_ONLY_NO_CURRENTNESS'},
                         record['observation'], record['decision'])
    return record


def _c02_fresh_grant_scope_v1(context, correction, oid, predecessor, source_cutoff):
    expected = correction['expected_old']
    bindings = {'controller_oid': predecessor['controller_oid'], 'pointer_oid': predecessor['pointer_oid'],
                'receipt_oid': predecessor['receipt_oid'], 'receipt_ref': predecessor['receipt_ref'],
                'marker_oid': predecessor['migration_marker_oid']}
    if (predecessor['receipt_schema'] != RECEIPT_SCHEMA
            or any(expected[key] != value for key, value in bindings.items())
            or any(predecessor[key] != context[key] for key in _CLAIM_IDENTITY_FIELDS)
            or expected['invalidation_oid'] == predecessor['invalidation_oid']):
        raise RotationError('C02 fresh transition substituted its exact migrated predecessor')
    scope = {key: expected[key] for key in ('controller', 'claim_id', 'run_root_identity',
             'controller_oid', 'pointer_oid', 'receipt_oid', 'marker_oid')}
    scope.update(correction_record_oid=oid, corrected_invalidation_oid=expected['invalidation_oid'],
                 projection_generation_id=next_epoch(predecessor['projection_generation_id']),
                 continuity_epoch=next_epoch(predecessor['continuity_epoch']), source_cutoff=source_cutoff)
    return scope


def _c02_admission_material_v1(context, correction, oid, predecessor, source, locator, code_sha256, projection_code_sha256):
    keys = {'schema', 'source_owner', 'source_cutoff', 'ordering', 'census_complete',
            'erroneous_event', 'later_boundaries', 'prior_decisions', 'grant'}
    if (type(source) is not dict or set(source) != keys or source.get('schema') != 'implementaudit.c02-owner-snapshot.v1'
            or source.get('census_complete') is not True or source.get('ordering') != 'SOURCE_OWNER_COMPLETE_SEQUENCE'
            or not isinstance(source.get('source_cutoff'), str) or not source['source_cutoff']
            or not isinstance(source.get('source_owner'), str) or not source['source_owner']
            or source.get('later_boundaries') != [] or type(source.get('prior_decisions')) is not list
            or {'observation': correction['observation'], 'decision': correction['decision']} not in source['prior_decisions']
            or source.get('erroneous_event') != {key: correction['observation'][key] for key in ('event_id', 'invalidation_oid', 'boundary')}):
        raise RotationError('C02 fresh transition requires a complete source census including its prior adjudication')
    propose_c02_correction_v1(correction['observation'], correction['decision'], source['prior_decisions'])
    scope = _c02_fresh_grant_scope_v1(context, correction, oid, predecessor, source['source_cutoff'])
    grant = source.get('grant')
    if (type(grant) is not dict or set(grant) != {'schema', 'issuer', 'scope', 'effect', 'code_sha256', 'projection_code_sha256', 'revoked'}
            or grant['schema'] != 'implementaudit.c02-fresh-transition-grant.v1'
            or not isinstance(grant['issuer'], str) or not grant['issuer']
            or grant['scope'] != scope or grant['effect'] != 'C02_FRESH_TRANSITION' or grant['revoked'] is not False
            or not isinstance(code_sha256, str) or not SHA256.fullmatch(code_sha256)
            or not isinstance(projection_code_sha256, str) or not SHA256.fullmatch(projection_code_sha256)
            or grant['code_sha256'] != code_sha256 or grant['projection_code_sha256'] != projection_code_sha256):
        raise RotationError('C02 fresh-transition grant is missing, revoked, or outside exact scope/code/applicability')
    return {'schema': 'implementaudit.c02-transition-admission.v1', 'correction_record_oid': oid,
            'corrected_invalidation_oid': scope['corrected_invalidation_oid'], 'source_ref': locator['ref'],
            'source_oid': locator['oid'], 'source_cutoff': source['source_cutoff'], 'source_owner': source['source_owner'],
            'grant_ref': locator['grant_ref'], 'grant_oid': locator['grant_oid'],
            'grant_sha256': _canonical_digest(grant), 'grant_issuer': grant['issuer'],
            'code_sha256': code_sha256, 'projection_code_sha256': projection_code_sha256}


def _c02_fresh_admission_v1(context, correction_oid, predecessor):
    correction = _c02_read_correction_v1(context, correction_oid)
    token = context['invalidation_ref'] + '@' + correction['observation']['invalidation_oid']
    source, locator, request = _c02_source_census_v1(context, token, correction['decision'], effect='C02_FRESH_TRANSITION')
    return _c02_admission_material_v1(context, correction, correction_oid, predecessor, source, locator,
                                       request['code_sha256'], request['projection_code_sha256'])


def _c02_validate_admission_record_v1(context, record):
    """Historical admission bytes, not a live revocation or fresh effect grant."""
    admission = record['c02_admission']
    keys = {'schema', 'correction_record_oid', 'corrected_invalidation_oid', 'source_ref', 'source_oid',
            'source_cutoff', 'source_owner', 'grant_ref', 'grant_oid', 'grant_sha256', 'grant_issuer', 'code_sha256', 'projection_code_sha256'}
    if (type(admission) is not dict or set(admission) != keys
            or admission['schema'] != 'implementaudit.c02-transition-admission.v1'):
        raise RotationError('C02 epoch admission is malformed')
    correction = _c02_read_correction_v1(context, admission['correction_record_oid'])
    source = _json_blob(context['repo'], admission['source_oid'])
    expected = _c02_admission_material_v1(context, correction, admission['correction_record_oid'], record['prepared']['predecessor'],
        source, {'ref': admission['source_ref'], 'oid': admission['source_oid'],
                 'grant_ref': admission['grant_ref'], 'grant_oid': admission['grant_oid']}, admission['code_sha256'], admission['projection_code_sha256'])
    ref_path(context['repo'], admission['source_ref'])
    ref_path(context['repo'], admission['grant_ref'])
    if (admission != expected or record['prepared'].get('correction_record_oid') != admission['correction_record_oid']
            or record['transition']['invalidation_oid'] == admission['corrected_invalidation_oid']
            or read_blob(context['repo'], admission['grant_oid']) != canonical(source['grant'])):
        raise RotationError('C02 epoch replaced correction provenance or reused its erroneous invalidation')


def _c02_transition_grant_guards_v1(context, record):
    """Refresh actual owner evidence before, never while holding, namespace.gate."""
    expected = record['c02_admission']
    fresh = _c02_fresh_admission_v1(context, expected['correction_record_oid'], record['prepared']['predecessor'])
    if fresh != expected:
        raise CASFailure('C02 fresh-transition source or grant revision changed')
    guards = {fresh['source_ref']: fresh['source_oid'], fresh['grant_ref']: fresh['grant_oid']}
    for oid in (fresh['correction_record_oid'], fresh['corrected_invalidation_oid'], fresh['source_oid'], fresh['grant_oid']):
        guards[anchor_ref(context, oid)] = oid
    return guards


def transition_guards(context, observed, record, epoch_oid, *, exclude=(), intent_oid=None):
    guards = owner_guards(context, observed, exclude=exclude)
    prepared, transition = record['prepared'], record['transition']
    guards.update({"HEAD": transition['head'], epoch_ref(context, transition['continuity_epoch']): epoch_oid,
                   prepared['archive_ref']: prepared['archive_manifest_oid'],
                   prepared['predecessor']['receipt_ref']: prepared['predecessor']['receipt_oid']})
    guards.update(archive_retention_guards(context, prepared))
    if intent_oid is not None:
        guards[publication_ref(context, transition['continuity_epoch'])] = intent_oid
    if transition['failed_transition_receipt_ref_oid']:
        ref, oid = split_receipt_token(context, transition['failed_transition_receipt_ref_oid'])
        guards[ref] = oid
    if transition['transition_kind'] == 'ordinary-progress':
        guards.update(_progress_maintenance(context))
        guards[_typed_publication_ref(context, transition['continuity_epoch'])] = None
        for oid in (epoch_oid, *_progress_evidence(record['progress_review']), transition['invalidation_oid']):
            guards[anchor_ref(context, oid)] = oid
    if transition['transition_kind'] == 'c02-correction':
        guards.update(_c02_transition_grant_guards_v1(context, record))
    return guards


def resolve_predecessor(context):
    observed = authorities(context)
    if observed['controller'] != context['controller_oid']:
        raise RotationError("controller custody changed")
    if observed['pointer'] is not None or observed['marker'] is not None:
        joined = require_current_generation_join_v1(context)
        token = joined['receipt_token']
        state_path, road_path = joined['state_path'], joined['roadmap_path']
        generation = joined['pointer']['projection_generation_id']
    else:
        token = owner_call(context['repo'], "--require-current-continuity", context['controller']).decode().strip()
        state_path, road_path = context['run_root'] / "STATE.md", context['run_root'] / "ROADMAP.md"
        generation = token.split("@", 1)[0].rsplit("/", 1)[-1]
    receipt = read_receipt(context, token)
    ref, oid = split_receipt_token(context, token)
    head = _git_text(context['repo'], "rev-parse", "HEAD")
    tree = _git_text(context['repo'], "rev-parse", "HEAD^{tree}")
    if receipt['schema'] != RECEIPT_SCHEMA and (receipt['head'], receipt['tree']) != (head, tree):
        raise RotationError("legacy source receipt binds another candidate")
    for role, path in (("state", state_path), ("roadmap", road_path)):
        if _sha256(read_regular(path)) != receipt[role + "_sha256"]:
            raise RotationError("current source pair differs from its real receipt")
    if receipt['invalidation_oid'] != (observed['invalidation'] or "none") or authorities(context) != observed:
        raise RotationError("source currentness changed during admission")
    return {"controller": context['controller'], "claim_id": context['claim_id'],
            "run_root_identity": context['run_root_identity'], "controller_oid": context['controller_oid'],
            "receipt_ref": ref, "receipt_oid": oid, "receipt_schema": receipt['schema'],
            "projection_generation_id": generation, "continuity_epoch": receipt['continuity_epoch'],
            "invalidation_oid": receipt['invalidation_oid'], "pointer_ref": context['pointer_ref'],
            "pointer_oid": observed['pointer'], "migration_marker_oid": observed['marker'],
            "head": head, "tree": tree, "exact_next_action": receipt['exact_next_action'],
            "state_sha256": receipt['state_sha256'], "roadmap_sha256": receipt['roadmap_sha256'],
            "state_path": Path(state_path).relative_to(context['repo']).as_posix(),
            "roadmap_path": Path(road_path).relative_to(context['repo']).as_posix()}


def native_resume_source(context):
    """Read a prior immutable JOIN only beneath one distinct native invalidation."""
    observed = managed(context)
    invalidation = invalidation_record(context, observed['invalidation'])
    if invalidation is None or invalidation['boundary'] not in BOUNDARIES:
        raise RotationError("PRE_RESUME_EVIDENCE requires a retained pending native boundary")
    joined = _read_generation_evidence_v1(context, observed)
    pointer = joined['pointer']
    if pointer['invalidation_oid'] == observed['invalidation']:
        raise RotationError("native boundary is already consumed by the current generation")
    ref, oid = split_receipt_token(context, joined['receipt_token'])
    predecessor = {"controller": context['controller'], "claim_id": context['claim_id'],
                   "run_root_identity": context['run_root_identity'], "controller_oid": context['controller_oid'],
                   "receipt_ref": ref, "receipt_oid": oid, "receipt_schema": RECEIPT_SCHEMA,
                   "projection_generation_id": pointer['projection_generation_id'],
                   "continuity_epoch": pointer['continuity_epoch'], "invalidation_oid": pointer['invalidation_oid'],
                   "pointer_ref": context['pointer_ref'], "pointer_oid": joined['pointer_oid'],
                   "migration_marker_oid": joined['marker_oid'],
                   "head": _git_text(context['repo'], "rev-parse", "HEAD"),
                   "tree": _git_text(context['repo'], "rev-parse", "HEAD^{tree}"),
                   "exact_next_action": pointer['exact_next_action'],
                   "state_sha256": pointer['state_sha256'], "roadmap_sha256": pointer['roadmap_sha256'],
                   "state_path": Path(joined['state_path']).relative_to(context['repo']).as_posix(),
                   "roadmap_path": Path(joined['roadmap_path']).relative_to(context['repo']).as_posix()}
    record, _ = read_epoch(context, pointer['continuity_epoch'])
    if ((predecessor['head'], predecessor['tree']) != (record['transition']['head'], record['transition']['tree'])
            or authorities(context) != observed):
        raise RotationError("native resume evidence changed during source resolution")
    return {"joined": joined, "observed": observed, "predecessor": predecessor, "invalidation": invalidation}


def exact_authority_token(context, name, token):
    if (not isinstance(token, str) or token.count("@") != 1
            or token.split("@")[0] != context[name + "_ref"] or not OID.fullmatch(token.split("@")[1])):
        raise RotationError("native resume requires an exact " + name + " ref@oid token")
    return token.split("@")[1]


def bound_native_resume_source(context, pointer_token, invalidation_token):
    pointer_oid = exact_authority_token(context, "pointer", pointer_token)
    invalidation_oid = exact_authority_token(context, "invalidation", invalidation_token)
    source = native_resume_source(context)
    if source['observed']['pointer'] != pointer_oid or source['observed']['invalidation'] != invalidation_oid:
        raise RotationError("native resume source tokens are stale or mismatched")
    return source


def _checked_archive_retention_guards_v1(context, prepared, guards):
    """Check the fixed helper's complete census with fresh owner readbacks."""
    prefix = f"refs/implementaudit/state-archives/{context['controller']}/"
    if (type(guards) is not dict or guards.get(prepared['archive_ref']) != prepared['archive_manifest_oid']
            or len(canonical(guards)) > MAX_BYTES):
        raise RotationError("archive retention census is malformed or does not bind its exact root")
    for ref, oid in guards.items():
        if (not isinstance(ref, str) or not ref.startswith(prefix)
                or not re.fullmatch(r"(?:G[0-9A-F]{4}|objects/[0-9a-f]{40})", ref[len(prefix):])
                or not isinstance(oid, str) or not OID.fullmatch(oid)
                or ("/objects/" in ref and ref.rsplit("/", 1)[-1] != oid)):
            raise RotationError("archive retention census drifted or escaped declared history custody")
        read_blob(context['repo'], oid)
    if not refs_match(context['repo'], guards):
        raise RotationError("archive retention census drifted or escaped declared history custody")
    return guards


@_scoped_git
def archive_retention_guards(context, prepared):
    """Fence one fresh fixed-helper retention read in its actual owner custody."""
    with _current_join_reference_scope_v1(context['repo']):
        reader = getattr(projection_helper(), 'read_archive_retention_for_publication_v1', None)
        if not callable(reader):
            raise RotationError('selected projection helper lacks the publication retention companion')
        guards = reader(context['repo'], context['controller'],
                    prepared['archive_ref'], prepared['archive_manifest_sha256'])
        return _checked_archive_retention_guards_v1(context, prepared, guards)


def verify_custody(context):
    expected = "\t".join((context['controller'], str(context['repo']), str(context['run_root']), context['claim_id'])) + "\n"
    if owner_call(context['repo'], "--current-controller", context['controller']) != context.get("custody_output", expected.encode()):
        raise CustodyError("native claim custody changed during the operation")
    if read_ref(context['repo'], context['controller_ref']) != context['controller_oid']:
        raise CustodyError("controller custody changed during the operation")


_GENERATION_FILES = ('STATE.md', 'ROADMAP.md', 'protected-state.json', 'archive-manifest.json', 'generation-manifest.json')


def retained_owner_paths(context):
    return [context['run_root'] / ".claimed", *(Path(__file__).absolute().with_name(name) for name in
            ("claim-run.sh", "claim-run-rotation.py", "rotate-canonical-state.py", "canonical_hot_projection.py",
             "canonical_custody.py"))]


def retained_generation_paths(context, generation):
    return retained_owner_paths(context) + [generation / name for name in _GENERATION_FILES]


def predecessor_guards(context, predecessor):
    return {context['controller_ref']: predecessor['controller_oid'],
            context['pointer_ref']: predecessor['pointer_oid'],
            context['marker_ref']: predecessor['migration_marker_oid'],
            context['invalidation_ref']: None if predecessor['invalidation_oid'] == "none" else predecessor['invalidation_oid'],
            predecessor['receipt_ref']: predecessor['receipt_oid']}


def validate_prepared(context, prepared, predecessor, *, progress_action=None):
    if type(prepared) is not dict or prepared.get("triggered") is not True:
        raise RotationError("projection helper did not return a prepared transaction")
    generation = next_epoch(predecessor['projection_generation_id'])
    if (prepared['predecessor'] != predecessor or prepared['generation_id'] != generation
            or prepared['source_state_sha256'] != predecessor['state_sha256']
            or prepared['source_roadmap_sha256'] != predecessor['roadmap_sha256']
            or prepared['exact_next_action'] != (predecessor['exact_next_action'] if progress_action is None else progress_action)
            or (progress_action is not None) != (prepared.get("schema") == "implementaudit.ordinary-progress-prepared.v1")
            or prepared['archive_ref'] != f"refs/implementaudit/state-archives/{context['controller']}/{generation}"):
        raise RotationError("prepared projection substituted the source or its successor")
    raw = canonical(prepared)  # Crash recovery must not depend on Python objects or handles.
    if len(raw) > MAX_BYTES:
        raise RotationError("prepared descriptor exceeds bounded retention")
    if read_ref(context['repo'], prepared['archive_ref']) != prepared['archive_manifest_oid']:
        raise RotationError("archive manifest ref failed exact readback")
    archive = read_blob(context['repo'], prepared['archive_manifest_oid'])
    if _sha256(archive) != prepared['archive_manifest_sha256']:
        raise RotationError("archive manifest identity differs from prepared bytes")
    archive_retention_guards(context, prepared)


def allocate_epoch(context, prepared, observed, *, failed=None, failed_oid=None, observation=None):
    predecessor = prepared['predecessor']
    recovery = failed is not None
    epoch = next_epoch(predecessor['continuity_epoch'])
    generation = next_epoch(predecessor['projection_generation_id'])
    if recovery:
        epoch, generation = next_epoch(epoch), next_epoch(generation)
    failed_receipt = None
    if recovery:
        failed_ref = receipt_ref(context, failed['transition']['continuity_epoch'])
        failed_receipt_oid = read_ref(context['repo'], failed_ref)
        if failed_receipt_oid is not None:
            if observed['pointer'] is None or observed['pointer'] == failed['expected_pointer_oid']:
                raise RotationError("failed-epoch receipt exists without its exact failed pointer")
            failed_pointer = _read_pointer(context, observed['pointer'])
            failed_receipt = failed_ref + "@" + failed_receipt_oid
            receipt_matches_pointer(context, read_receipt(context, failed_receipt), failed_pointer, observed['pointer'])
            for key in ("continuity_epoch", "projection_generation_id", "invalidation_oid", "predecessor_receipt_ref_oid"):
                if failed_pointer[key] != failed['transition'][key]:
                    raise RotationError("available failed receipt substituted an owner transition")
    ref = receipt_ref(context, epoch)
    if read_ref(context['repo'], ref) is not None or read_ref(context['repo'], epoch_ref(context, epoch)) is not None:
        raise RotationError("fresh epoch or receipt ref was already allocated")
    transition = {"schema": TRANSITION_SCHEMA, "controller": context['controller'], "claim_id": context['claim_id'],
                  "run_root_identity": context['run_root_identity'], "projection_generation_id": generation,
                  "continuity_epoch": epoch, "boundary": "canonical-state-rotation", "invalidation_oid": None,
                  "predecessor_receipt_ref_oid": failed_receipt or predecessor['receipt_ref'] + "@" + predecessor['receipt_oid'],
                  "expected_receipt_ref_schema": {"ref": ref, "schema": RECEIPT_SCHEMA},
                  "transition_kind": "recovery" if recovery else "rotation",
                  "payload_source": "preimage" if recovery else "draft",
                  "failed_transition_epoch": failed['transition']['continuity_epoch'] if recovery else None,
                  "failed_transition_generation": failed['transition']['projection_generation_id'] if recovery else None,
                  "failed_transition_receipt_ref_oid": failed_receipt,
                  "head": predecessor['head'], "tree": predecessor['tree']}
    record = {"schema": "implementaudit.rotation-epoch.v1", "transition": transition, "prepared": prepared,
              "controller_oid": context['controller_oid'], "expected_pointer_oid": observed['pointer'],
              "expected_marker_oid": observed['marker'], "failed_epoch_oid": failed_oid,
              "failed_pointer_oid": observed['pointer'] if recovery and observed['pointer'] != failed['expected_pointer_oid'] else None}
    event = "canonical-state-rotation/" + epoch + "/" + _canonical_digest(record)
    invalidation = ("\t".join(("implementaudit.continuity-invalidation.v1", context['controller'],
                              context['controller_oid'], context['claim_id'], "canonical-state-rotation", event)) + "\n").encode()
    invalidation_oid = write_blob(context, invalidation)
    transition['invalidation_oid'] = invalidation_oid
    validate_epoch(context, record, epoch)
    if recovery:
        projection_helper().check_recovery_output(context['repo'], context['run_root'], prepared, transition)
    epoch_oid = write_blob(context, canonical(record))
    updates = retention_updates(context, [*observed.values(), predecessor['receipt_oid'],
                                         prepared['archive_manifest_oid'], invalidation_oid, epoch_oid, failed_oid,
                                         failed_receipt.split("@")[1] if failed_receipt else None])
    updates[context['invalidation_ref']] = (invalidation_oid, observed['invalidation'])
    updates[epoch_ref(context, epoch)] = (epoch_oid, None)
    guards = owner_guards(context, observed, exclude=("invalidation",))
    guards[predecessor['receipt_ref']] = predecessor['receipt_oid']
    guards['HEAD'] = predecessor['head']
    guards[prepared['archive_ref']] = prepared['archive_manifest_oid']
    guards.update(archive_retention_guards(context, prepared))
    if failed_receipt:
        failed_ref, failed_receipt_oid = split_receipt_token(context, failed_receipt)
        guards[failed_ref] = failed_receipt_oid
    update_refs(context, updates, guards, observation=observation)
    return record, epoch_oid


def allocate_native_resume_epoch(context, prepared, source, *, observation=None):
    predecessor, observed = source['predecessor'], source['observed']
    if predecessor != prepared['predecessor']:
        raise RotationError("migrated preparation predecessor differs from the selected source")
    epoch = next_epoch(predecessor['continuity_epoch'])
    ref = receipt_ref(context, epoch)
    if read_ref(context['repo'], ref) is not None or read_ref(context['repo'], epoch_ref(context, epoch)) is not None:
        raise RotationError("NATIVE_RESUME_ALLOCATION_EXISTS: retained partial publication requires inspection")
    return _allocate_migrated_epoch(context, prepared, observed, 'native-resume',
                                    source['invalidation']['boundary'], observed['invalidation'], observation)


def allocate_c02_correction_epoch(context, prepared, source, admission, *, observation=None):
    predecessor, observed = source['predecessor'], source['observed']
    if predecessor != prepared['predecessor']:
        raise RotationError("migrated preparation predecessor differs from the selected source")
    fresh = _c02_fresh_admission_v1(context, admission['correction_record_oid'], predecessor)
    if fresh != admission or observed['invalidation'] != admission['corrected_invalidation_oid']:
        raise CASFailure('C02 source or grant changed before its fresh allocation')
    epoch = next_epoch(predecessor['continuity_epoch'])
    ref = receipt_ref(context, epoch)
    if any(read_ref(context['repo'], item) is not None for item in (ref, epoch_ref(context, epoch), publication_ref(context, epoch))):
        raise RotationError('C02_TRANSITION_ALLOCATION_EXISTS: retained partial publication requires inspection')
    event = 'c02-correction/' + admission['correction_record_oid'] + '/' + epoch
    raw = ('\t'.join(('implementaudit.continuity-invalidation.v1', context['controller'],
                     context['controller_oid'], context['claim_id'], C02_BOUNDARY, event)) + '\n').encode()
    invalidation_oid = write_blob(context, raw)
    return _allocate_migrated_epoch(context, prepared, observed, 'c02-correction',
                                    C02_BOUNDARY, invalidation_oid, observation, admission=admission)


def _allocate_migrated_epoch(context, prepared, observed, kind, boundary, invalidation_oid,
                             observation, *, admission=None, review=None):
    pred = prepared['predecessor']
    epoch = next_epoch(pred['continuity_epoch'])
    transition = projection_helper()._successor_transition(pred, kind, boundary, invalidation_oid)
    record = dict(schema="implementaudit." + kind + "-epoch.v1", transition=transition, prepared=prepared,
                  controller_oid=context['controller_oid'], expected_pointer_oid=observed['pointer'],
                  expected_marker_oid=observed['marker'], failed_epoch_oid=None, failed_pointer_oid=None)
    guards = owner_guards(context, observed)
    guards.update({"HEAD": pred['head'], pred['receipt_ref']: pred['receipt_oid']})
    retained = [*observed.values(), pred['receipt_oid'], invalidation_oid]
    if kind == "ordinary-progress":
        record['progress_review'] = review
        retained.extend(_progress_evidence(review))
        guards.update(_progress_slots(context, epoch))
        guards.pop(epoch_ref(context, epoch))
    elif kind == "c02-correction":
        record['c02_admission'] = admission
        correction = admission['correction_record_oid']
        retained.extend([prepared['archive_manifest_oid'], admission['source_oid'], admission['grant_oid'], correction])
        guards.update({admission['source_ref']: admission['source_oid'],
                       admission['grant_ref']: admission['grant_oid'], anchor_ref(context, correction): correction})
    elif kind == "native-resume":
        retained.append(prepared['archive_manifest_oid'])
    else:
        raise RotationError("unknown migrated allocation")
    validate_epoch(context, record, epoch)
    oid = write_blob(context, canonical(record))
    updates = retention_updates(context, retained + [oid])
    updates[epoch_ref(context, epoch)] = (oid, None)
    if kind != "native-resume":
        updates[context['invalidation_ref']] = (invalidation_oid, guards.pop(context['invalidation_ref']))
    guards.update(archive_retention_guards(context, prepared))
    if kind == "ordinary-progress":
        guards.update(_progress_maintenance(context))
    update_refs(context, updates, guards, observation=observation)
    return record, oid


def stage_observation(context, record, pointer_oid):
    observed = authorities(context)
    if observed['controller'] != context['controller_oid'] or observed['invalidation'] != record['transition']['invalidation_oid']:
        raise RotationError("NEWER_BOUNDARY_PREEMPTED_ROTATION: retain the native boundary and stop")
    if observed['pointer'] != pointer_oid or observed['marker'] != record['expected_marker_oid']:
        raise CASFailure("rotation pointer or permanent marker changed")
    if (_git_text(context['repo'], "rev-parse", "HEAD") != record['transition']['head']
            or _git_text(context['repo'], "rev-parse", "HEAD^{tree}") != record['transition']['tree']):
        raise RotationError("candidate changed during rotation")
    return observed


def _pending_progress_phase(record, observed, intent):
    """Classify an unreceipted allocation under the original live authority."""
    transition = record['transition']
    prior = record['expected_pointer_oid']
    if (transition['transition_kind'] != 'ordinary-progress' or not prior
            or observed['controller'] != record['controller_oid']
            or observed['marker'] != record['expected_marker_oid'] or not observed['marker']
            or observed['invalidation'] != transition['invalidation_oid']):
        raise RotationError('ordinary progress preempted; reconcile retained allocation')
    if intent is None:
        if observed['pointer'] == prior:
            return 'ALLOCATED'
    elif intent['pointer_oid'] != prior:
        if observed['pointer'] == prior:
            return 'INTENT'
        if observed['pointer'] == intent['pointer_oid']:
            return 'POINTER'
    raise RotationError('unreceipted progress pointer conflicts with retained intent')


def _resume_progress(context, record, oid, observation):
    tr, prepared = record['transition'], record['prepared']
    repo = context['repo']
    epoch = tr['continuity_epoch']
    verify_custody(context)
    _dg18_unheld_effect_v1(context)
    intent, intent_oid = read_publication(context, record, oid, absent=True)
    observed = authorities(context)
    phase = _pending_progress_phase(record, observed, intent)
    stage_observation(context, record, observed['pointer'])
    pred = prepared['predecessor']
    validate_prepared(context, prepared, pred, progress_action=record['progress_review']['manifest']['preview']['exact_next_action'])
    previous = validate_pointer(context, _json_blob(repo, record['expected_pointer_oid']))
    verify_marker(context, observed['marker'], previous)
    verify_generation(context, previous)
    observation.verify()
    guards = transition_guards(context, observed, record, oid, intent_oid=intent_oid)
    guards.update({receipt_ref(context, epoch): None, publication_ref(context, epoch): intent_oid,
                   _typed_publication_ref(context, epoch): None})
    if not refs_match(repo, guards):
        raise RotationError('progress custody changed during reconciliation')
    if phase == 'ALLOCATED':
        return complete_epoch(context, record, oid, observation=observation, resume_progress=True)
    pointer_oid = intent['pointer_oid']
    pointer = validate_pointer(context, _json_blob(repo, pointer_oid))
    if (pointer['archive_manifest_sha256'] != prepared['archive_manifest_sha256']
            or pointer['exact_next_action'] != prepared['exact_next_action']):
        raise RotationError('retained progress pointer does not match allocation')
    verify_generation(context, pointer)
    return _finish_publication(context, record, oid, pointer, pointer_oid, intent_oid, observation,
                               pointer_landed=phase == 'POINTER')


def complete_epoch(context, record, epoch_oid, *, observation=None, resume_progress=False):
    transition, prepared = record['transition'], record['prepared']
    stage_observation(context, record, record['expected_pointer_oid'])
    final = projection_helper().finalize_canonical_projection(
        context['repo'], context['run_root'], prepared, transition,
        **({"resume_progress": True} if resume_progress else {}))
    pointer = validate_pointer(context, final['pointer'])
    if Path(final['generation_dir']) != context['run_root'] / "state-generations" / transition['projection_generation_id']:
        raise RotationError("final generation directory is outside exact custody")
    if not _matches_transition(pointer, transition):
        raise RotationError('finalized pointer substituted the owner transition')
    if (pointer['archive_manifest_sha256'] != prepared['archive_manifest_sha256']
            or pointer['exact_next_action'] != prepared['exact_next_action']):
        raise RotationError("finalized pointer substituted preserved bindings")
    verify_generation(context, pointer)
    pointer_oid = write_blob(context, canonical(pointer))
    observed = stage_observation(context, record, record['expected_pointer_oid'])
    intent = {"schema": "implementaudit.rotation-publication.v1", "controller": context['controller'],
              "claim_id": context['claim_id'], "run_root_identity": context['run_root_identity'],
              "continuity_epoch": transition['continuity_epoch'], "epoch_oid": epoch_oid,
              "pointer_ref": context['pointer_ref'], "pointer_oid": pointer_oid,
              "expected_pointer_oid": record['expected_pointer_oid']}
    intent_oid = write_blob(context, canonical(intent))
    updates = retention_updates(context, [pointer_oid, intent_oid, epoch_oid, *observed.values()])
    updates[publication_ref(context, transition['continuity_epoch'])] = (intent_oid, None)
    guards = transition_guards(context, observed, record, epoch_oid)
    if transition['transition_kind'] == 'ordinary-progress':
        guards[receipt_ref(context, transition['continuity_epoch'])] = None
    update_refs(context, updates, guards, observation=observation)
    return _finish_publication(context, record, epoch_oid, pointer, pointer_oid, intent_oid, observation)


def _finish_publication(context, record, epoch_oid, pointer, pointer_oid, intent_oid, observation, *,
                        pointer_landed=False):
    transition = record['transition']
    if not pointer_landed:
        observed = stage_observation(context, record, record['expected_pointer_oid'])
        updates = {context['pointer_ref']: (pointer_oid, record['expected_pointer_oid'])}
        guards = transition_guards(context, observed, record, epoch_oid, exclude=("pointer",), intent_oid=intent_oid)
        if transition['transition_kind'] == 'ordinary-progress':
            guards[receipt_ref(context, transition['continuity_epoch'])] = None
        update_refs(context, updates, guards, observation=observation)
    # A fresh resolved read is mandatory after CAS; the finalizer's PASS is not a receipt.
    verify_generation(context, pointer)
    observed = stage_observation(context, record, pointer_oid)
    receipt = [RECEIPT_SCHEMA, context['controller'], context['claim_id'], context['run_root_identity'],
               pointer['continuity_epoch'], pointer['invalidation_oid'], context['pointer_ref'], pointer_oid,
               pointer['state_sha256'], pointer['roadmap_sha256'], pointer['protected_manifest_sha256'],
               pointer['archive_manifest_sha256'], pointer['exact_next_action'], pointer['predecessor_receipt_ref_oid']]
    receipt_oid = write_blob(context, ("\t".join(receipt) + "\n").encode())
    ref = pointer['expected_receipt_ref_schema']['ref']
    updates = retention_updates(context, [receipt_oid])
    updates[ref] = (receipt_oid, None)
    update_refs(context, updates, transition_guards(context, observed, record, epoch_oid, intent_oid=intent_oid), observation=observation)
    token = ref + "@" + receipt_oid
    receipt_matches_pointer(context, read_receipt(context, token), pointer, pointer_oid)
    if observed['marker'] is None:
        marker = [MARKER_SCHEMA, context['controller'], context['claim_id'], context['run_root_identity'],
                  pointer['continuity_epoch'], context['pointer_ref'], POINTER_SCHEMA, ref, receipt_oid, "true"]
        marker_oid = write_blob(context, "\t".join(marker).encode())
        observed = stage_observation(context, record, pointer_oid)
        updates = retention_updates(context, [marker_oid])
        updates[context['marker_ref']] = (marker_oid, None)
        guards = transition_guards(context, observed, record, epoch_oid, exclude=("marker",), intent_oid=intent_oid)
        guards[ref] = receipt_oid
        update_refs(context, updates, guards, observation=observation)
    joined = require_current_generation_join_v1(context)
    if joined['pointer_oid'] != pointer_oid or joined['receipt_token'] != token:
        raise RotationError("terminal currentness JOIN did not bind this completed transaction")
    return {"status": {"recovery": "RECOVERED_PRIOR", "rotation": "ROTATED", "native-resume": "RESUMED",
                       "ordinary-progress": "PUBLISHED", "c02-correction": "CORRECTED_FRESH"}[transition['transition_kind']],
            "receipt_token": token, "pointer_token": context['pointer_ref'] + "@" + pointer_oid,
            "continuity_epoch": transition['continuity_epoch'], "marker_oid": joined['marker_oid']}


def recover_failed_epoch(context, failed, failed_oid):
    verify_custody(context)
    observed = authorities(context)
    transition = failed['transition']
    if observed['controller'] != context['controller_oid']:
        raise RotationError("controller changed; no compensation outside current custody")
    if transition['transition_kind'] != "rotation":
        raise RotationError("recovery outcome is uncertain; a recovery epoch cannot be reused")
    expected = failed['expected_pointer_oid']
    if observed['pointer'] != expected:
        intent, intent_oid = read_publication(context, failed, failed_oid, absent=True)
        ours = intent is not None and observed['pointer'] == intent['pointer_oid']
        if not ours:
            winner = require_current_generation_join_v1(context)
            return {"status": "VERIFIED_WINNER", "receipt_token": winner['receipt_token'],
                    "pointer_token": context['pointer_ref'] + "@" + winner['pointer_oid'],
                    "marker_oid": winner['marker_oid']}
    if observed['invalidation'] != transition['invalidation_oid']:
        raise RotationError("NEWER_BOUNDARY_PREEMPTED_ROTATION: no compensation over another event")
    if observed['marker'] != failed['expected_marker_oid']:
        if (failed['expected_marker_oid'] is not None or observed['marker'] is None
                or observed['pointer'] is None):
            raise RotationError("permanent marker changed outside the failed first migration")
        pointer = _read_pointer(context, observed['pointer'])
        verify_marker(context, observed['marker'], pointer)
    prepared = failed['prepared']
    validate_prepared(context, prepared, prepared['predecessor'])
    read_receipt(context, prepared['predecessor']['receipt_ref'] + "@" + prepared['predecessor']['receipt_oid'])
    with RetainedInputs(retained_owner_paths(context)) as observation:
        record, epoch_oid = allocate_epoch(context, prepared, observed, failed=failed, failed_oid=failed_oid, observation=observation)
        try:
            return complete_epoch(context, record, epoch_oid, observation=observation)
        except Exception as exc:
            raise RotationError("recovery did not reach pointer+receipt+marker currentness; retained allocation requires inspection") from exc


@_scoped_git
def _selected_or_contract(context, helper):
    fresh = _FRESH_NATIVE_OPERATION_V1.get()
    if fresh is not None:
        if context != fresh[0]:
            raise RotationError('foreign active native operation')
        return helper.fresh_canary_or_calibration_contract_v1()
    selected = _native_selection_v1(context)
    if selected['source_owner'] == 'codex-owned-stdio-window-v2':
        if _held_window_activation_v2(context, selected) is None:
            raise RotationError('window owner requires a held activation')
        return helper.window_calibration_r2()
    return helper.full_or_calibration_contract_v1()


@_with_forwarded_owner_operation_v1
@_scoped_git
def run_canonical_rotation_v1(context, owner_map_path, calibration, *, tokenizer_encoding=None, native_input=False,
                              archive_profile=None, successor_output_profile=None, _owner_operation_v1=None):
    if type(native_input) is not bool:
        raise RotationError("native input selection must be explicit")
    if native_input and tokenizer_encoding is None:
        raise RotationError("native input selection requires the exact offline tokenizer encoding")
    if archive_profile is not None and archive_profile not in ('pointer-v2', 'group-v1'):
        raise RotationError('unknown hot archive representation')
    if successor_output_profile is not None and successor_output_profile != 'pooled-pair-v1':
        raise RotationError('unknown successor output profile')
    with rotation_lease(context):
        _superseding_action(context)
        predecessor_read = _NativePredecessorReadV1(context) if native_input else None
        predecessor = predecessor_read.predecessor() if predecessor_read is not None else resolve_predecessor(context)
        owner_map_path = Path(owner_map_path)
        if not owner_map_path.is_absolute():
            owner_map_path = context['run_root'] / owner_map_path
        if not owner_map_path.is_relative_to(context['run_root']):
            raise RotationError("owner map is outside the claimed run root")
        paths = [*retained_owner_paths(context), context['repo'] / predecessor['state_path'],
                 context['repo'] / predecessor['roadmap_path']]
        # The cheap path need not possess an owner map. Triggered preparation itself
        # validates it, and an existing map is held for the entire transaction.
        if os.path.lexists(owner_map_path):
            paths.append(owner_map_path)
        if native_input:
            paths.append(Path(__file__).absolute().with_name('canonical_rotation_inputs.py'))
        with RetainedInputs(paths) as observation, contextlib.ExitStack() as native_scope:
            generation = next_epoch(predecessor['projection_generation_id'])
            helper = projection_helper()
            token_input = {}
            if archive_profile is not None:
                token_input['profile'] = archive_profile
            if successor_output_profile is not None:
                token_input['successor_output_profile'] = successor_output_profile
            if _owner_operation_v1 is not None:
                token_input['_owner_operation_v1'] = _owner_operation_v1
            if tokenizer_encoding is not None:
                # Data only: retained exact encoding bytes, never caller code or
                # a caller-authored count/context-health envelope.
                token_input['tokenizer_bytes'] = read_regular(Path(tokenizer_encoding).absolute())
            native_lease = None
            if native_input:
                if (calibration not in helper._live_or_calibrations_v1()
                        or calibration != _selected_or_contract(context, helper)):
                    raise RotationError("native input requires the exact complete OR policy")
                source = tuple(read_regular(context['repo'] / predecessor[key + '_path'])
                               for key in ('state', 'roadmap'))
                if any(_sha256(raw) != predecessor[key + '_sha256']
                       for key, raw in zip(('state', 'roadmap'), source)):
                    raise RotationError("native input source differs from exact predecessor")
                if archive_profile is not None or any(re.search(br'"protected_row_encoding"\s*:', raw) for raw in source):
                    helper._select_archive_profile({'bodies': helper._preliminary_pair_v1(*source)}, archive_profile)
                source_bytes = sum(map(len, source))
                source_tokens = sum(helper.count_rotation_tokens_v1(token_input['tokenizer_bytes'], source))
                native_subject = helper._native_subject(predecessor)
                native_scope.enter_context(_native_predecessor_scope_v1(predecessor_read, observation))
                native_scope.enter_context(_native_preparation_scope_v1(
                    context, predecessor_read, observation, native_subject, source_bytes, source_tokens))
                native_lease = native_scope.enter_context(helper.native_inputs_module_v1().rotation_input_lease_v1(
                    native_subject, source_bytes, source_tokens))
                token_input['native_observation'] = native_lease
            preparation_args = (context['repo'], context['run_root'], context['controller'], generation,
                                owner_map_path, predecessor, calibration)
            preparation_options = dict(token_input, _before_archive=lambda: _dg18_maintenance_effect_v1(
                context, 'read_selected_dg18_rotation_hold_v1'))
            try:
                prepared = helper.prepare_canonical_draft(*preparation_args, **preparation_options)
            except Exception as exc:
                if type(exc) is not getattr(helper, '_CompletePreparationV1', None):
                    raise
                target = next_epoch(predecessor['continuity_epoch'])
                if any(read_ref(context['repo'], ref) is not None for ref in
                       (epoch_ref(context, target), publication_ref(context, target), receipt_ref(context, target))):
                    raise RotationError('retained allocation requires its existing recovery owner') from exc
                observation.verify()
                guards = predecessor_guards(context, predecessor)
                if not refs_match(context['repo'], guards):
                    raise RotationError('preparation predecessor changed before complete read') from exc
                prepared = helper._read_complete_preparation_v1(*preparation_args, **preparation_options)
            observation.verify()
            if type(prepared) is dict and prepared.get("triggered") is False:
                if not refs_match(context['repo'], predecessor_guards(context, predecessor)):
                    raise RotationError("source changed during cheap-path admission")
                result = {"status": "NOT_TRIGGERED", "receipt_token": predecessor['receipt_ref'] + "@" + predecessor['receipt_oid']}
                if native_lease is not None:
                    helper._verify_live_native_lease(native_lease, predecessor, source_bytes, source_tokens)
                    result.update(input_scope=('BYTES_TOKENS_AND_NATIVE_REMAINING_WINDOW'
                                               if calibration == helper.window_calibration_r2()
                                               else 'BYTES_TOKENS_AND_CONFIGURED_HEADROOM'),
                                  context_health_semantics=prepared['native_input']['observation']['health_semantics'],
                                  context_health_bp=prepared['context_health_bp'],
                                  live_bytes=prepared['live_bytes'], live_tokens=prepared['live_tokens'])
                elif tokenizer_encoding is not None:
                    result.update(input_scope='BYTES_AND_TOKENS', context_health='UNAVAILABLE',
                                  live_bytes=prepared['live_bytes'], live_tokens=prepared['live_tokens'])
                return result
            validate_prepared(context, prepared, predecessor)
            if not refs_match(context['repo'], predecessor_guards(context, predecessor)):
                raise RotationError("source boundary or authority changed during F2")
            observed = authorities(context)
            if native_lease is not None:
                def publish(selected, native_guard):
                    if selected != prepared['native_input']['observation']:
                        raise RotationError("prepared native input differs from admitted observation")
                    custody = _NativePublicationInputs(observation, native_guard)
                    custody.verify()
                    record, epoch_oid = allocate_epoch(context, prepared, observed, observation=custody)
                    return complete_epoch(context, record, epoch_oid, observation=custody)
                # A source race after publisher entry may have an effect. Preserve
                # that UNKNOWN and its epoch; do not silently compensate or retry.
                return native_lease.admit(native_subject, source_bytes, source_tokens, publish)
            record, epoch_oid = allocate_epoch(context, prepared, observed, observation=observation)
            try:
                return complete_epoch(context, record, epoch_oid, observation=observation)
            except CustodyError:
                raise
            except Exception as exc:
                observation.verify()
                try:
                    _check_forwarded_owner_operation_v1()
                    return recover_failed_epoch(context, record, epoch_oid)
                except Exception as recovery_exc:
                    raise RotationError(str(recovery_exc)) from exc


def _fresh_transition_paths(context, epoch, predecessor, kind):
    if any(read_ref(context['repo'], ref) is not None for ref in
           (epoch_ref(context, epoch), publication_ref(context, epoch), receipt_ref(context, epoch))):
        raise RotationError(kind + '_ALLOCATION_EXISTS: retained partial publication requires inspection')
    generation = context['run_root'] / 'state-generations' / predecessor['projection_generation_id']
    return retained_generation_paths(context, generation)


@_scoped_git
def resume_native_generation_v1(context, boundary, epoch, pointer_token, invalidation_token):
    if boundary not in BOUNDARIES:
        raise RotationError("native resume requires one original native boundary")
    epoch = canonical_epoch(epoch)
    expected_pointer = exact_authority_token(context, "pointer", pointer_token)
    expected_invalidation = exact_authority_token(context, "invalidation", invalidation_token)
    with rotation_lease(context):
        try:
            joined = require_current_generation_join_v1(context)
        except RotationError:
            pass
        else:
            record, _ = read_epoch(context, joined['pointer']['continuity_epoch'])
            transition = record['transition']
            if (transition['transition_kind'] == "native-resume" and transition['continuity_epoch'] == epoch
                    and transition['boundary'] == boundary and transition['invalidation_oid'] == expected_invalidation
                    and record['expected_pointer_oid'] == expected_pointer):
                return {"status": "ALREADY_RESUMED", "receipt_token": joined['receipt_token'],
                        "pointer_token": context['pointer_ref'] + "@" + joined['pointer_oid'],
                        "continuity_epoch": epoch, "marker_oid": joined['marker_oid']}
            raise RotationError("native resume tokens do not identify one exact completed native successor")
        _superseding_action(context)
        _dg18_unheld_effect_v1(context)
        source = bound_native_resume_source(context, pointer_token, invalidation_token)
        predecessor = source['predecessor']
        if boundary != source['invalidation']['boundary'] or epoch != next_epoch(predecessor['continuity_epoch']):
            raise RotationError("native resume boundary or next epoch differs from the retained source")
        paths = _fresh_transition_paths(context, epoch, predecessor, 'NATIVE_RESUME')
        with RetainedInputs(paths) as observation:
            prepared = projection_helper().prepare_native_resume_draft(context['repo'], context['run_root'],
                        context['controller'], next_epoch(predecessor['projection_generation_id']), predecessor,
                        native_boundary=source['invalidation']['boundary'])
            observation.verify()
            validate_prepared(context, prepared, predecessor)
            if authorities(context) != source['observed']:
                raise RotationError("newer boundary or source authority preempted native resume preparation")
            record, epoch_oid = allocate_native_resume_epoch(context, prepared, source, observation=observation)
            try:
                return complete_epoch(context, record, epoch_oid, observation=observation)
            except CustodyError:
                raise
            except Exception as exc:
                raise RotationError("NATIVE_RESUME_INCOMPLETE: retained native allocation requires inspection; " + str(exc)) from exc


@_scoped_git
def run_c02_correction_v1(context, correction_record_oid):
    """Private fresh C02 transition; unavailable without the actual owner binding.

    The append-only decision never itself restores currentness. An independent
    scoped fresh-transition grant is resolved before preparation/allocation and
    each publication stage. Partial allocations stop for explicit inspection;
    they are neither native resume nor automatic rotation compensation.
    """
    with rotation_lease(context):
        correction = _c02_read_correction_v1(context, correction_record_oid)
        try:
            joined = require_current_generation_join_v1(context)
        except CustodyError:
            raise
        except RotationError:
            pass
        else:
            prior, _ = read_epoch(context, joined['pointer']['continuity_epoch'])
            if (prior['transition']['transition_kind'] != 'c02-correction'
                    or prior['c02_admission']['correction_record_oid'] != correction_record_oid):
                raise RotationError('C02 record does not identify the exact current corrected successor')
            guards = _c02_transition_grant_guards_v1(context, prior)
            # Owner resolution can admit a newer native event while it runs.
            # Even a no-effect retry must not return the now-stale receipt.
            current = require_current_generation_join_v1(context)
            if (current['pointer_oid'] != joined['pointer_oid'] or current['receipt_token'] != joined['receipt_token']
                    or not refs_match(context['repo'], guards)):
                raise CASFailure('C02 exact retry currentness or grant revision changed during readback')
            return {'status': 'ALREADY_CORRECTED', 'receipt_token': joined['receipt_token'],
                    'pointer_token': context['pointer_ref'] + '@' + joined['pointer_oid'],
                    'continuity_epoch': joined['pointer']['continuity_epoch'], 'marker_oid': joined['marker_oid']}
        _superseding_action(context)
        _dg18_unheld_effect_v1(context)
        source = native_resume_source(context)
        predecessor = source['predecessor']
        if source['observed']['invalidation'] != correction['observation']['invalidation_oid']:
            raise CASFailure('C02 correction was preempted by a newer genuine boundary')
        admission = _c02_fresh_admission_v1(context, correction_record_oid, predecessor)
        epoch = next_epoch(predecessor['continuity_epoch'])
        paths = _fresh_transition_paths(context, epoch, predecessor, 'C02_TRANSITION')
        with RetainedInputs(paths) as observation:
            observation = _c02_compose_live_inputs_v1(context, observation)
            helper = projection_helper()
            prepare = getattr(helper, 'prepare_c02_correction_draft', None)
            if not callable(prepare):
                raise RotationError('C02 projection preparation interface is unavailable')
            prepared = prepare(context['repo'], context['run_root'], context['controller'],
                               next_epoch(predecessor['projection_generation_id']), predecessor, correction)
            observation.verify()
            validate_prepared(context, prepared, predecessor)
            if authorities(context) != source['observed']:
                raise CASFailure('C02 source authority changed during inert draft preparation')
            record, epoch_oid = allocate_c02_correction_epoch(context, prepared, source, admission, observation=observation)
            try:
                return complete_epoch(context, record, epoch_oid, observation=observation)
            except CustodyError:
                raise
            except Exception as exc:
                raise RotationError('C02_TRANSITION_INCOMPLETE: retained allocation requires inspection; ' + str(exc)) from exc


@_scoped_git
def recover_rotation_v1(context):
    with rotation_lease(context):
        observed = authorities(context)
        if observed['controller'] != context['controller_oid']:
            raise RotationError("recovery controller custody changed")
        try:
            joined = require_current_generation_join_v1(context)
        except (RotationError, LegacyRoute):
            pass
        else:
            return {"status": "ALREADY_CURRENT", "receipt_token": joined['receipt_token'],
                    "pointer_token": context['pointer_ref'] + "@" + joined['pointer_oid'],
                    "marker_oid": joined['marker_oid']}
        _superseding_action(context)
        invalidation = invalidation_record(context, observed['invalidation'])
        if invalidation is None or invalidation['boundary'] != "canonical-state-rotation":
            raise RotationError("no recoverable owned rotation invalidation; native boundary remains authoritative")
        match = re.fullmatch(r"canonical-state-rotation/(G[0-9A-F]{4})/([0-9a-f]{64})", invalidation['event'])
        if not match:
            raise RotationError("rotation invalidation has no exact retained epoch")
        record, oid = read_epoch(context, match[1])
        if record['transition']['invalidation_oid'] != observed['invalidation']:
            raise RotationError("recovery epoch is not the current invalidation")
        return recover_failed_epoch(context, record, oid)


@_scoped_git
def invalidate_current_generation_v1(context, boundary, event, *, _expected_old=None, _observation=None):
    if boundary not in BOUNDARIES:
        raise RotationError("public invalidation requires a native boundary, not a rotation claim")
    field(event, "physical boundary event")
    observed = managed(context)
    if _expected_old is not None and observed != _expected_old:
        raise CASFailure("controlled C02 fault was preempted by a genuine boundary")
    raw = ("\t".join(("implementaudit.continuity-invalidation.v1", context['controller'],
                      context['controller_oid'], context['claim_id'], boundary, event)) + "\n").encode()
    oid = _typed_blob_oid(raw)
    # A physical occurrence has one boundary kind. Reuse existing append-only
    # object anchors to distinguish exact retry from conflicting provenance;
    # neither an observer nor another event/currentness store is introduced.
    for kind in sorted((BOUNDARIES | {"canonical-state-rotation", C02_BOUNDARY}) - {boundary}):
        other = ("\t".join(("implementaudit.continuity-invalidation.v1", context['controller'],
                            context['controller_oid'], context['claim_id'], kind, event)) + "\n").encode()
        other_oid = _typed_blob_oid(other)
        retained = read_ref(context['repo'], anchor_ref(context, other_oid))
        if retained is not None:
            require_anchor(context, other_oid)
        if retained is not None or observed['invalidation'] == other_oid:
            raise RotationError("physical boundary occurrence has conflicting retained boundary kinds")
    if observed['invalidation'] == oid:
        return context['invalidation_ref'] + "@" + oid
    # The source owner's stronger behavior is preserved: a genuinely newer event
    # is admitted even while the previous receipt is stale. No require-current here.
    if read_ref(context['repo'], anchor_ref(context, oid)) is not None:
        raise RotationError("historical boundary occurrence cannot be replayed as new")
    if write_blob(context, raw) != oid:
        raise RotationError("native invalidation bytes changed before publication")
    updates = retention_updates(context, [*observed.values(), oid])
    updates[context['invalidation_ref']] = (oid, observed['invalidation'])
    update_refs(context, updates, owner_guards(context, observed, exclude=("invalidation",)), observation=_observation)
    return context['invalidation_ref'] + "@" + oid


def _model_component_v1(state, roadmap, component):
    helper = projection_helper()
    helper._check_memory_budget(len(state) + len(roadmap))
    try:
        raw = helper._hot_projection_module._v2_model_view_pair(
            state, roadmap, component, helper._hot_projection_module.PROTECTED_EXPANSION_LIMIT)
    except ValueError as exc:
        raise RotationError(str(exc)) from exc
    helper._check_memory_budget()
    return raw


@_scoped_git
def read_component(context, component, expected_pointer=None, *, model_view=False):
    if component not in {"STATE", "ROADMAP"}:
        raise RotationError("canonical component must be STATE or ROADMAP")
    if type(model_view) is not bool:
        raise RotationError('model view selection must be explicit')
    try:
        managed(context)
    except LegacyRoute:
        if expected_pointer not in (None, "none"):
            raise RotationError("legacy reader expected-pointer mismatch")
        if model_view:
            before = resolve_pre_pointer_guards(context)
            pair = [read_regular(context['run_root'] / (role + '.md')) for role in ('STATE', 'ROADMAP')]
            if any(_sha256(raw) != before['predecessor'][role.lower() + '_sha256']
                   for role, raw in zip(('STATE', 'ROADMAP'), pair)):
                raise RotationError('typed model read differs from the exact verified pair')
            result = _model_component_v1(*pair, component)
            if resolve_pre_pointer_guards(context) != before:
                raise RotationError('typed predecessor changed during model read')
            return result
        token = owner_call(context['repo'], "--require-current-continuity", context['controller'])
        raw = read_regular(context['run_root'] / (component + ".md"))
        if owner_call(context['repo'], "--require-current-continuity", context['controller']) != token:
            raise RotationError("legacy pair changed during separate read")
        return raw
    joined = require_current_generation_join_v1(context)
    if expected_pointer is not None and expected_pointer != context['pointer_ref'] + "@" + joined['pointer_oid']:
        raise RotationError("current pointer changed between separate reads")
    if model_view:
        state, roadmap = joined['state_bytes'], joined['roadmap_bytes']
        del joined
        return _model_component_v1(state, roadmap, component)
    return joined[component.lower() + "_bytes"]


def _generation_outputs(context, joined):
    generation = context['run_root'] / "state-generations" / joined['pointer']['projection_generation_id']
    return {"receipt_token": joined['receipt_token'], "marker_oid": joined['marker_oid'],
            "state_path": str(joined['state_path']), "roadmap_path": str(joined['roadmap_path']),
            "protected_manifest_path": str(generation / "protected-state.json"),
            "archive_manifest_path": str(generation / "archive-manifest.json"), "pointer": joined['pointer']}


@_scoped_git
def resolve_generation(context):
    joined = require_current_generation_join_v1(context)
    return {"schema": "implementaudit.canonical-generation-resolution.v1", "controller": context['controller'],
            "claim_id": context['claim_id'], "run_root_identity": context['run_root_identity'],
            "pointer_token": context['pointer_ref'] + "@" + joined['pointer_oid'],
            **_generation_outputs(context, joined)}


@_scoped_git
def resolve_retained_predecessor_v1(context, receipt_token, expected_current):
    """Observe one reachable original14 link; grant no historical currentness.

    The actual current JOIN selects the genealogy. Supplied tokens are only
    exact selectors. Historical allocation/source HEAD bindings are verified
    through their retained generation manifest, not relabelled as live HEAD.
    """
    _verify_claim_load_identity_v1()
    requested_ref, _ = split_receipt_token(context, receipt_token)
    split_receipt_token(context, expected_current)
    requested_epoch = epoch_number(requested_ref.rsplit('/', 1)[-1])
    paths = retained_owner_paths(context) + [Path(__file__).absolute().with_name(name) for name in
            ('validate-run-root.sh', 'canonical_rotation_inputs.py', 'read-canonical-pair.py')]
    with RetainedInputs(paths) as sources, contextlib.ExitStack() as generation_custody:
        _verify_claim_load_identity_v1()
        opening = require_current_generation_join_v1(context)
        if opening['receipt_token'] != expected_current:
            raise RotationError('HISTORY_CURRENT_TIP_MISMATCH: expected current receipt changed')
        observed = managed(context)
        if (observed['pointer'] != opening['pointer_oid'] or observed['marker'] != opening['marker_oid']
                or observed['invalidation'] != opening['pointer']['invalidation_oid']):
            raise RotationError('HISTORY_CURRENT_TIP_MISMATCH: current authorities changed')
        if requested_epoch > epoch_number(opening['pointer']['continuity_epoch']):
            raise RotationError('HISTORY_UNREACHABLE: requested receipt is beyond the actual current tip')
        guards = owner_guards(context, observed)
        guards['HEAD'] = _git_text(context['repo'], 'rev-parse', 'HEAD')
        head_tree = _git_text(context['repo'], 'rev-parse', 'HEAD^{tree}')
        held_generations = set()

        def guard(ref, oid):
            _retain_ref(guards, ref, oid)

        def anchor(oid):
            if oid is not None:
                require_anchor(context, oid)
                guard(anchor_ref(context, oid), oid)

        def receipt_read(token):
            record = read_receipt(context, token)
            ref, oid = split_receipt_token(context, token)
            guard(ref, oid)
            anchor(oid)
            return record

        def hold_generation(generation):
            if generation not in held_generations:
                directory = context['run_root'] / 'state-generations' / generation
                generation_custody.enter_context(RetainedInputs([directory / name for name in _GENERATION_FILES]))
                held_generations.add(generation)

        # A failed first-migration receipt may predate the permanent marker.
        # Verify that marker against the real current tip, never assert that an
        # earlier retained receipt completed a historical terminal JOIN.
        marker = verify_marker(context, opening['marker_oid'], opening['pointer'])
        marker_epoch = epoch_number(marker[4])
        genesis_receipt = receipt_read(marker[7] + '@' + marker[8])
        genesis, genesis_oid = read_epoch(context, marker[4])
        guard(epoch_ref(context, marker[4]), genesis_oid)
        for oid in (opening['marker_oid'], genesis_oid, genesis_receipt['pointer_oid'],
                    genesis_receipt['invalidation_oid'], genesis['failed_epoch_oid'], genesis['failed_pointer_oid']):
            anchor(oid)
        if genesis['failed_epoch_oid'] is not None:
            guard(epoch_ref(context, genesis['transition']['failed_transition_epoch']), genesis['failed_epoch_oid'])
        if genesis['transition']['failed_transition_receipt_ref_oid'] is not None:
            receipt_read(genesis['transition']['failed_transition_receipt_ref_oid'])

        candidate_token = opening['receipt_token']
        selected = None
        # Current tip plus at most 64 actual predecessor edges. Recovery may
        # skip an unreceipted failed allocation; do not synthesize that receipt.
        for _ in range(65):
            receipt = receipt_read(candidate_token)
            if receipt['schema'] != RECEIPT_SCHEMA:
                raise RotationError('HISTORY_UNREACHABLE: original14 genealogy ended before the requested receipt')
            candidate_epoch = epoch_number(receipt['continuity_epoch'])
            if candidate_epoch < requested_epoch:
                raise RotationError('HISTORY_UNREACHABLE: requested receipt is not an actual predecessor')
            pointer_oid = receipt['pointer_oid']
            pointer = _read_pointer(context, pointer_oid)
            receipt_matches_pointer(context, receipt, pointer, pointer_oid)
            record, epoch_oid = read_epoch(context, receipt['continuity_epoch'])
            intent, intent_oid = read_publication(context, record, epoch_oid)
            if intent['pointer_oid'] != pointer_oid:
                raise RotationError('HISTORY_PUBLICATION_MISMATCH: retained receipt has another publication')
            transition, prepared = record['transition'], record['prepared']
            if not _matches_transition(pointer, transition):
                raise RotationError('HISTORY_ALLOCATION_MISMATCH: retained pointer differs from its allocation')
            if record['expected_marker_oid'] is not None:
                if record['expected_marker_oid'] != opening['marker_oid']:
                    raise RotationError('HISTORY_MARKER_MISMATCH: permanent marker was replaced')
            elif candidate_epoch > marker_epoch:
                raise RotationError('HISTORY_MARKER_MISMATCH: later allocation omitted the permanent marker')
            if _archive_mismatch(context, pointer, prepared):
                raise RotationError('HISTORY_ARCHIVE_MISMATCH: retained pointer changed its source archive')
            for ref, oid in archive_retention_guards(context, prepared).items():
                guard(ref, oid)
            hold_generation(pointer['projection_generation_id'])
            if transition['failed_transition_receipt_ref_oid'] is not None:
                hold_generation(transition['failed_transition_generation'])
            verify_generation(context, pointer)
            directory = context['run_root'] / 'state-generations' / pointer['projection_generation_id']
            manifest_raw = read_regular(directory / 'generation-manifest.json')
            if not manifest_raw.endswith(b'\n'):
                raise RotationError('HISTORY_SOURCE_MISMATCH: generation manifest framing differs')
            manifest = decode_json(manifest_raw[:-1])
            if manifest['prepared'] != prepared or manifest['transition'] != transition:
                raise RotationError('HISTORY_SOURCE_MISMATCH: archive/source transition differs from owner allocation')
            predecessor_token = pointer['predecessor_receipt_ref_oid']
            predecessor = receipt_read(predecessor_token)
            expected_epoch = (transition['failed_transition_epoch'] if transition['failed_transition_receipt_ref_oid']
                              else prepared['predecessor']['continuity_epoch'])
            if (predecessor['continuity_epoch'] != expected_epoch
                    or epoch_number(expected_epoch) >= candidate_epoch):
                raise RotationError('HISTORY_PREDECESSOR_MISMATCH: predecessor is not the actual earlier source receipt')
            receipt_read(prepared['predecessor']['receipt_ref'] + '@' + prepared['predecessor']['receipt_oid'])
            guard(epoch_ref(context, receipt['continuity_epoch']), epoch_oid)
            guard(publication_ref(context, receipt['continuity_epoch']), intent_oid)
            for oid in (pointer_oid, receipt['invalidation_oid'], epoch_oid, intent_oid,
                        record['expected_pointer_oid'], record['expected_marker_oid'],
                        record['failed_epoch_oid'], record['failed_pointer_oid']):
                anchor(oid)
            if record['failed_epoch_oid'] is not None:
                guard(epoch_ref(context, transition['failed_transition_epoch']), record['failed_epoch_oid'])
            if record['schema'] == 'implementaudit.c02-correction-epoch.v1':
                # Retained admission bytes only. Do not require or confer a
                # fresh grant through the effect-owning transition_guards.
                for key in ('source_oid', 'grant_oid', 'correction_record_oid', 'corrected_invalidation_oid'):
                    anchor(record['c02_admission'][key])
            if candidate_token == receipt_token:
                selected = {'schema': 'implementaudit.retained-continuity-predecessor-observation.v1',
                    'receipt_domain': 'ORIGINAL14', 'controller': context['controller'],
                    'claim_id': context['claim_id'], 'run_root_identity': context['run_root_identity'],
                    'current_receipt_token': opening['receipt_token'],
                    'current_pointer_token': context['pointer_ref'] + '@' + opening['pointer_oid'],
                    'receipt_token': candidate_token, 'continuity_epoch': receipt['continuity_epoch'],
                    'pointer_token': context['pointer_ref'] + '@' + pointer_oid,
                    'predecessor_receipt_token': predecessor_token,
                    'authority_ceiling': 'HISTORICAL_LINK_ONLY',
                    'grants': {'currentness': False, 'effect': False, 'native': False}}
                break
            candidate_token = predecessor_token
        if selected is None:
            raise RotationError('HISTORY_UNREACHABLE: requested receipt exceeds the bounded actual genealogy')
        closing = require_current_generation_join_v1(context)
        if (closing['receipt_token'] != opening['receipt_token'] or closing['pointer'] != opening['pointer']
                or closing['pointer_oid'] != opening['pointer_oid'] or closing['marker_oid'] != opening['marker_oid']
                or authorities(context) != observed or not refs_match(context['repo'], guards)
                or _git_text(context['repo'], 'rev-parse', 'HEAD^{tree}') != head_tree):
            raise RotationError('HISTORY_READ_CHANGED: current tip or historical custody changed during observation')
        verify_custody(context)
        _verify_claim_load_identity_v1()
        sources.verify()
        return selected


@_scoped_git
def resolve_resume_generation(context):
    source = native_resume_source(context)
    joined, observed = source['joined'], source['observed']
    return {"schema": "implementaudit.native-resume-source.v1", "status": "PRE_RESUME_EVIDENCE",
            "controller": context['controller'], "claim_id": context['claim_id'],
            "run_root_identity": context['run_root_identity'],
            "pointer_token": context['pointer_ref'] + "@" + observed['pointer'],
            "invalidation_token": context['invalidation_ref'] + "@" + observed['invalidation'],
            "boundary": source['invalidation']['boundary'],
            "next_continuity_epoch": next_epoch(joined['pointer']['continuity_epoch']),
            "next_projection_generation_id": next_epoch(joined['pointer']['projection_generation_id']),
            **_generation_outputs(context, joined)}


@_scoped_git
def read_resume_component(context, component, pointer_token, invalidation_token, *, model_view=False):
    if component not in {"STATE", "ROADMAP"}:
        raise RotationError("native resume component must be STATE or ROADMAP")
    if type(model_view) is not bool:
        raise RotationError('model view selection must be explicit')
    source = bound_native_resume_source(context, pointer_token, invalidation_token)
    if model_view:
        state, roadmap = source['joined']['state_bytes'], source['joined']['roadmap_bytes']
        del source
        return _model_component_v1(state, roadmap, component)
    return source['joined'][component.lower() + "_bytes"]


# Initialization is an additive claim-owner transition, not a currentness
# shortcut. Legacy controller/receipt schemas and normal readers stay intact.
_INITIALIZATION_SCHEMA = 'implementaudit.controller-initialization.v1'
_INITIALIZATION_BOUND_SCHEMA = 'implementaudit.controller-initialization-bound.v1'
_INITIALIZATION_TEMPLATES = ('STATE.md', 'PROTOCOL.md', 'ROADMAP.md', 'THINKING.md',
                             'sidecars.md', 'tools.md', 'context.md')
_INITIALIZATION_VALIDATOR_BYTES = 225122
_INITIALIZATION_VALIDATOR_SHA256 = 'c3a6389255a38a3027c47283298855d309e46dc68be296ac1228c38a89293573'
_INITIALIZATION_SOURCE_PINS = {
    'validate-phase.sh': (142039, 'e14af0f88a5396cffb1fd8894921b88d959784e82cf38165b3e8b494f002b31b'),
    'record_syntax.py': (63108, '66ec34db75018f457892c6e5108950d914302e279c701a25bab274ec6783d40c'),
    'strict-reader.py': (222104, '36a97592cc2f9cb5087aea617444056faa0f89116f32bd12e2a72e32c55c6114'),
    'phase-goal.txt': (13099, 'a3bbd43bfac8acef43d1468837256aaea196c1c33b41aab6b0e391a0a576d5c7'),
}


def _initialization_context(controller, run):
    if not isinstance(controller, str) or not CONTROLLER.fullmatch(controller):
        raise RotationError('controller identity is invalid')
    if not isinstance(run, str) or not re.fullmatch(
            r'\.IMPLEMENTAUDIT/runs/[a-z0-9][a-z0-9-]*-[A-Za-z0-9]{6}', run):
        raise RotationError('initialization requires the exact relative claimed root')
    repo = Path(_git_text(Path.cwd(), 'rev-parse', '--path-format=absolute', '--show-toplevel'))
    common = Path(_git_text(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir'))
    safe_chain(repo); safe_chain(common); safe_chain(repo / run)
    if git(repo, 'rev-parse', '--show-object-format') != b'sha1\n':
        raise RotationError('initialization requires the qualified SHA-1 object store')
    storage = git_process(repo, 'config', '--get', 'extensions.refStorage')
    if storage.returncode not in (0, 1) or storage.stdout.strip() not in (b'', b'files'):
        raise RotationError('initialization requires the qualified files ref backend')
    return {'repo': repo, 'common': common, 'run_root': repo / run,
            'run_root_identity': run, 'controller': controller,
            'controller_ref': 'refs/implementaudit/controllers/' + controller}


def _initialization_sources():
    owner = Path(__file__).absolute().parent
    names = ('claim-run.sh', 'claim-run-rotation.py', 'canonical_custody.py',
             'validate-run-root.sh', 'read-canonical-pair.py', 'validate-phase.sh',
             'check-respec-impact-set.sh', 'rotate-canonical-state.py',
             'canonical_hot_projection.py', 'canonical_rotation_inputs.py',
             'record_syntax.py', 'strict-reader.py')
    paths = [owner / name for name in names]
    paths += [owner.parent / 'templates' / name for name in _INITIALIZATION_TEMPLATES]
    paths.append(owner.parent / 'templates' / 'phase-goal.txt')
    optional = owner.parents[2] / 'scripts/check-cold-review-contract.sh'  # source repo: optional cold-review checker
    if os.path.lexists(optional):
        paths.append(optional)
    rows = []
    for path in paths:
        try:
            raw = read_regular(path, max_bytes=1024 * 1024)
        except CustodyError as exc:
            raise CustodyError(f'{path.name}: {exc}') from exc
        rows.append({'path': str(path), 'bytes': len(raw), 'mode': stat.S_IMODE(os.lstat(path).st_mode),
                     'sha256': _sha256(raw)})
    captured = {path.name: (row['bytes'], row['sha256']) for path, row in zip(paths, rows)}
    if captured.get('validate-run-root.sh') != (_INITIALIZATION_VALIDATOR_BYTES, _INITIALIZATION_VALIDATOR_SHA256):
        raise RotationError('initialization validator differs from the paired owner source')
    for name, identity in _INITIALIZATION_SOURCE_PINS.items():
        if captured.get(name) != identity:
            raise RotationError('initialization source differs from the paired owner: ' + name)
    return rows, paths


def _initialization_validation_process(context, name, arguments):
    import tempfile
    owner = Path(__file__).absolute().parent
    rows, paths = _initialization_sources()
    expected = context.get('_initialization_source_rows', rows)
    if rows != expected:
        raise RotationError('initialization validator source differs before execution')
    # Execute captured, authenticated owner bytes, not a second lookup of a
    # mutable source path. Preserve the source layout for sibling helpers and
    # templates; keep inline Python away from task-supplied import roots.
    with RetainedInputs(paths) as retained, tempfile.TemporaryDirectory(
            prefix='implementaudit-initialization-source-') as temporary:
        base = Path(temporary)
        copied_owner = base / 'source/skills/implementaudit/scripts'
        for path, row in zip(paths, rows):
            if path.parent == owner:
                copied = copied_owner / path.name
            elif path.parent == owner.parent / 'templates':
                copied = copied_owner.parent / 'templates' / path.name
            else:
                copied = base / 'source/scripts' / path.name
            raw = read_regular(path, max_bytes=1024 * 1024)
            if len(raw) != row['bytes'] or _sha256(raw) != row['sha256']:
                raise CustodyError('initialization validator capture changed before execution')
            copied.parent.mkdir(parents=True, exist_ok=True)
            copied.write_bytes(raw)
            copied.chmod(row['mode'])
        empty = base / 'empty'
        empty.mkdir()
        retained.verify()
        shell = _owner_bash()
        env = git_environment()
        if os.name == "nt":
            # Git Bash otherwise defaults to the installation's unwritable /tmp.
            scratch = base / 'scratch'
            scratch.mkdir()
            env.update(TMPDIR=scratch.as_posix(), TEMP=str(scratch), TMP=str(scratch))
        result = subprocess.run([shell, str(copied_owner / name), *arguments],
                                cwd=empty, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=30, check=False)
        retained.verify()
        return result


def _initialization_validator(context, scope, root):
    arguments = ([scope, str(root), '--repo-root', str(context['repo'])]
                 if scope else ['--retained-run', str(context['run_root']), str(root)])
    result = _initialization_validation_process(context, 'validate-run-root.sh', arguments)
    if result.returncode:
        detail = result.stderr[-4096:].decode('utf-8', 'replace')
        raise RotationError('initialization validation refused: ' + detail.strip())
    if not scope and result.stdout != b'validate-run-root: retained observation ok\n':
        raise RotationError('initialization validation refused: invalid retained run answer')


def _initialization_claim(context):
    _initialization_validator(context, '--claim-custody-only', context['run_root'])
    raw = read_regular(context['run_root'] / '.claimed', max_bytes=16384)
    claim = dict(line.split('=', 1) for line in raw.decode('utf-8', 'strict').splitlines())
    marker = read_regular(context['run_root'] / '.controller', max_bytes=128)
    if marker != ('controller_id=' + context['controller'] + '\n').encode():
        raise RotationError('initialization controller marker does not bind the explicit controller')
    context['claim_id'] = claim['claim_id']
    context['initialization_ref'] = ('refs/implementaudit/controller-initializations/' +
                                     context['controller'] + '/' + context['claim_id'])
    context['activation_ref'] = ('refs/implementaudit/controller-initialization-bindings/' +
                                context['controller'] + '/' + context['claim_id'])
    return _sha256(raw)


def _initialization_guards(context):
    c = context['controller']
    refs = [context['controller_ref'], 'HEAD']
    refs += ['refs/implementaudit/' + kind + '/' + c for kind in
             ('current-generations', 'current-generation-migrations', 'continuity-invalidations')]
    return read_refs(context['repo'], refs)


def _initialization_predecessor(context, oid, expected):
    if oid is None:
        if expected:
            raise RotationError('initialization expected a predecessor which is absent')
        return 'NONE'
    row = tsv(read_blob(context['repo'], oid), 4)
    if (not expected or row[:3] != ['implementaudit.controller-current.v1',
                                  context['controller'], expected]):
        raise RotationError('initialization predecessor is not the exact expected claim')
    prior = Path(row[3])
    if not prior.is_absolute() or '/.IMPLEMENTAUDIT/runs/' not in row[3]:
        raise RotationError('initialization predecessor run identity is malformed')
    repo_text, rel_tail = row[3].rsplit('/.IMPLEMENTAUDIT/runs/', 1)
    prior_context = dict(context, repo=Path(repo_text), run_root=prior,
                         run_root_identity='.IMPLEMENTAUDIT/runs/' + rel_tail)
    safe_chain(prior)
    common = Path(_git_text(prior_context['repo'], 'rev-parse', '--path-format=absolute', '--git-common-dir'))
    if common != context['common']:
        raise RotationError('initialization predecessor is foreign Git-common custody')
    if _initialization_claim(prior_context) != _sha256(read_regular(prior / '.claimed')) or prior_context['claim_id'] != expected:
        raise RotationError('initialization predecessor claim changed')
    missing = [name for name in _INITIALIZATION_TEMPLATES if not os.path.lexists(prior / name)]
    if not missing:
        return 'INITIALIZED_PREDECESSOR'
    prefix = 'refs/implementaudit/continuity-receipts/' + context['controller'] + '/'
    if git(context['repo'], 'for-each-ref', '--format=%(refname)', prefix).strip():
        raise RotationError('incomplete predecessor has prior continuity receipts; recovery is not initialization')
    if any(oid is not None for ref, oid in _initialization_guards(context).items()
           if ref not in {context['controller_ref'], 'HEAD'}):
        raise RotationError('incomplete predecessor has established boundary or migration authority')
    return 'LEGACY_INCOMPLETE_NO_RECEIPTS'


def prepare_controller_initialization(controller, expected, run):
    context = _initialization_context(controller, run)
    sources, paths = _initialization_sources()
    context['_initialization_source_rows'] = sources
    claim_sha = _initialization_claim(context)
    guards = _initialization_guards(context)
    if any(guards['refs/implementaudit/' + kind + '/' + controller] is not None
           for kind in ('current-generations', 'current-generation-migrations')):
        raise RotationError('initialization cannot replace established canonical migration authority')
    predecessor = _initialization_predecessor(context, guards[context['controller_ref']], expected)
    record = {'schema': _INITIALIZATION_SCHEMA, 'controller': controller,
              'claim_id': context['claim_id'], 'run_root_identity': run,
              'repo_root': str(context['repo']), 'git_common_dir': str(context['common']),
              'claim_sha256': claim_sha, 'source': sources, 'guards': guards,
              'source_tree': _git_text(context['repo'], 'rev-parse', 'HEAD^{tree}'),
              'predecessor_kind': predecessor, 'expected_predecessor_claim': expected or None,
              'authority_ceiling': 'INITIALIZATION_ONLY_NO_EXECUTION_OR_CONTINUITY'}
    with RetainedInputs(paths + [context['run_root'] / '.claimed', context['run_root'] / '.controller']) as retained:
        if _initialization_sources()[0] != sources:
            raise RotationError('initialization source changed before preparation')
        oid = write_blob(context, canonical(record))
        update_refs(context, {context['initialization_ref']: (oid, None)},
                    guards, observation=retained)
    return context['initialization_ref'] + '@' + oid


def _initialization_record(context, token=None):
    claim_sha = _initialization_claim(context)
    ref = context['initialization_ref']
    oid = read_ref(context['repo'], ref)
    if oid is None or (token is not None and token != ref + '@' + oid):
        raise RotationError('initialization token is absent, stale, copied or belongs to another claim')
    record = _json_blob(context['repo'], oid)
    keys = {'schema', 'controller', 'claim_id', 'run_root_identity', 'repo_root', 'git_common_dir',
            'claim_sha256', 'source', 'guards', 'source_tree', 'predecessor_kind',
            'expected_predecessor_claim', 'authority_ceiling'}
    if type(record) is not dict or set(record) != keys or record['schema'] != _INITIALIZATION_SCHEMA:
        raise RotationError('initialization record is not the closed source-owned schema')
    expected = dict(controller=context['controller'], claim_id=context['claim_id'],
                    run_root_identity=context['run_root_identity'], repo_root=str(context['repo']),
                    git_common_dir=str(context['common']), claim_sha256=claim_sha,
                    authority_ceiling='INITIALIZATION_ONLY_NO_EXECUTION_OR_CONTINUITY')
    if any(record[key] != value for key, value in expected.items()):
        raise RotationError('initialization record has foreign or changed claim custody')
    sources, paths = _initialization_sources()
    if sources != record['source']:
        raise RotationError('initialization source differs from the prepared source')
    context['_initialization_source_rows'] = sources
    if (_git_text(context['repo'], 'rev-parse', 'HEAD') != record['guards'].get('HEAD') or
            _git_text(context['repo'], 'rev-parse', 'HEAD^{tree}') != record['source_tree']):
        raise RotationError('initialization repository source changed')
    return record, oid, paths


def inspect_controller_initialization(controller, run):
    context = _initialization_context(controller, run)
    record, oid, _ = _initialization_record(context)
    bound = read_ref(context['repo'], context['activation_ref'])
    return {'schema': 'implementaudit.controller-initialization-inspection.v1',
            'controller': controller, 'claim_id': context['claim_id'], 'run_root': run,
            'initialization_token': context['initialization_ref'] + '@' + oid,
            'binding_record_oid': bound, 'current_controller_oid': read_ref(context['repo'], context['controller_ref']),
            'missing_files': [name for name in _INITIALIZATION_TEMPLATES
                              if not os.path.lexists(context['run_root'] / name)],
            'prepared_source_head': record['guards']['HEAD'], 'predecessor_kind': record['predecessor_kind'],
            'authority_ceiling': 'EVIDENCE_ONLY_NO_EXECUTION_OR_CONTINUITY'}


def _initialization_population(root):
    rows = []
    directories = []
    def unreadable(error):
        raise RotationError('cannot enumerate initialization population') from error
    for base, subdirs, names in os.walk(root, followlinks=False, onerror=unreadable):
        relative = Path(base).relative_to(root)
        if len(relative.parts) > 12:
            raise RotationError('initialization directory depth exceeds the bounded profile')
        with DirectoryPin(Path(base)):
            directories.append(relative.as_posix())
        if len(directories) > 64:
            raise RotationError('initialization directory count exceeds the bounded profile')
        for name in sorted(subdirs):
            with DirectoryPin(Path(base) / name):
                pass
        for name in sorted(names):
            path = Path(base) / name
            with PinnedFile(path, max_bytes=1024 * 1024) as pinned:
                raw = pinned.read()
                rows.append({'path': path.relative_to(root).as_posix(), 'bytes': len(raw),
                             'mode': stat.S_IMODE(os.lstat(path).st_mode),
                             'sha256': _sha256(raw)})
            if len(rows) > 256 or sum(row['bytes'] for row in rows) > 16 * 1024 * 1024:
                raise RotationError('initialization file population exceeds the bounded profile')
    return {'directories': sorted(directories), 'files': sorted(rows, key=lambda row: row['path'])}


class _InitializationInputs:
    def __init__(self, context, source_paths, population, record, token):
        self.context, self.population = context, population
        self.record, self.token = record, token
        self.retained = RetainedInputs(source_paths + [context['run_root'] / row['path'] for row in population['files']])

    def verify(self):
        self.retained.verify()
        if _initialization_record(self.context, self.token)[0] != self.record:
            raise CustodyError('initialization claim, prepared source or repository identity drifted')
        if _initialization_population(self.context['run_root']) != self.population:
            raise CustodyError('initialization population was added, removed, aliased or changed')

    def close(self):
        self.retained.close()


# BEGIN generated record syntax (scripts/record-syntax.py)
def iter_declarations(lines, blocks=None, boundaries=False, records=None):
    # A fence may follow one list marker. Backticks that close again on
    # their own line are inline code and open nothing. A caller may name
    # the complete records that still count in a block not labelled example.
    fence=""
    for index,line in enumerate(lines):
        m=re.match(r"^\s*(\x60{3,}|~{3,})(.*)$" if fence else
                   r"^\s*(?:(?:[-*+]|[0-9]+[.])[ \t]*)?(\x60{3,}|~{3,})(.*)$",line)
        if fence:
            if m and m[1].startswith(fence) and not m[2].strip():
                if blocks is not None:
                    blocks.append((language,"\n".join(content)))
                fence=""
            else:
                if blocks is not None:
                    content.append(line)
                text=re.sub(r"^[ \t]{0,%d}" % indent,"",line)
                if records and language!="example" and records(text):
                    yield index,text
                    continue
        elif m and not (m[1][0]=="\x60" and "\x60" in m[2]):
            fence,language,content,indent=m[1],m[2].strip().lower(),[],m.start(1)
        else:
            yield index,line
            continue
        if boundaries:
            yield index,""
    if fence and blocks is not None:
        blocks.append((language,"\n".join(content)))

def live_lines(text, boundaries=False):
    for _,line in iter_declarations(text.splitlines(), boundaries=boundaries):
        yield line.lstrip(" \t") if re.match(r"^[ \t]+##[ \t]",line) else line


def record_cells(line, padding=" \t\x60"):
    # An escaped pipe is text of its cell and keeps its spelling.
    return [cell.strip(padding) for cell in re.split(r"(?<!\\)\|",line.strip(" \t"))[1:-1]]

def phase_header(cells):
    names = [cell.casefold() for cell in cells]
    return names[:1] == ["phase"] or names[:2] == ["#", "phase"]

def phase_value(value):
    # Record padding is not part of a phase number. Never apply this
    # interpretation to a physical filename, Status or occurrence ID.
    return re.sub(r"^[\s\x60]+|[\s\x60]+$", "", value)

def phase_selector(token):
    # Classify the whole selector before filtering for numbered work.
    # Non-numeric prephase names are not mandatory file references.
    if re.fullmatch(r"[1-9][0-9]*", token):
        return token
    if token.isnumeric() or re.fullmatch(r"[+-]?\d+(?:\.\d+)?", token):
        raise ValueError("unsupported phase identity")
    return None

def phase_number(cells):
    # Both supported header shapes put the identity first. A later #
    # column is ordinary metadata, never a second identity selector.
    token = phase_value(next(iter(cells), ""))
    phase_selector(token)
    return token

_PHASE_EDGE = r"[\s\x60*_\x22\x27\u2018\u2019\u201c\u201d]*"
_PHASE_NAME = re.compile(_PHASE_EDGE + r"(?:(?:phases[/\\])?(phase)[\s_-]*" + _PHASE_EDGE + r")?(\d+)(\.\d)?", re.I)

def phase_named(value, heading=False):
    # The phase that a Phase cell, a "Phase:" line or a heading names: the
    # number at its beginning, also behind "phase" and in bold type,
    # backticks or quotation marks. The rest is free text. Every other cell
    # is a prephase name.
    match = _PHASE_NAME.match(value)
    if match and (match[1] or not heading):
        if re.fullmatch(r"[1-9][0-9]*", match[2]) and not match[3]:
            return match[2]
        if match[1] and not heading:
            return None
        raise ValueError("unsupported phase identity")
    return None if heading else phase_selector(phase_value(value))

def phase_identity(lines, number, required=True):
    # Consume only live lines selected by this physical reader. A title and
    # a label must agree even when one valid label is present. A heading
    # below level 1 can name the phase; about another one it is plain text.
    seen = False
    for line in lines:
        label = re.match(r"^\s*[*_]{0,3}Phase[*_]{0,3}\s*:(.*)$", line, re.I)
        title = None if label else re.match(r"^\s*(#{1,6})\s+(.*)$", line)
        if not label and not title:
            continue
        below = bool(title and len(title[1]) > 1)
        try:
            value = phase_named(label[1] if label else title[2], heading=not label)
        except ValueError:
            if not below:
                raise
            continue
        if value is not None:
            if value == number:
                seen = True
            elif not below:
                return False
    return seen or not required

def phase_member(relative):
    # Preserve the actual spelling for reads and digest binding.
    components = [os.path.normcase(part) for part in relative.split("/")]
    if len(components) == 2 and components[0] == "phases":
        match = re.fullmatch(r"phase-(.+)\.md", components[1])
        if match:
            return phase_selector(match[1])
    return None


placeholders = {'', '-', 'none', 'pending', 'todo', 'tbd', 'unknown', 'n/a', 'not applicable'}
def check_action(value, key, refuse):
    value = value.lower()
    if re.sub(r"\s+", " ", value.strip(" \t<>[]{}().,;:!?\x60")) in placeholders:
        refuse("missing concrete "+key)
    # Record concreteness is not a closed English verb grammar or proof of
    # semantic sufficiency. Reject unresolved templates and bare continuations.
    ignored = {'a', 'an', 'and', 'at', 'for', 'from', 'it', 'now', 'of', 'on', 'or', 'that', 'the', 'then', 'this', 'to', 'with'} | placeholders
    words = re.findall(r'[a-z0-9]+|[^\W_a-z0-9]+', value)
    # Many scripts put no space between words. There a longer run of
    # letters outside ASCII is a phrase.
    phrase = re.search(r'[^\W\d_\x00-\x7f]{4,}', value)
    # Recognized placeholders remain unresolved inside paths or with suffixes.
    # Indexed expressions, parameterized tests and shell variables stay literal.
    token = r'(?:command|target|path|file|name|value|action|probe|todo|tbd)'
    # A Markdown link such as [file](phases/phase-1.md) names its target.
    template = r'<\s*' + token + r'\s*>|(?<![\w$])(?:\[\s*' + token + r'\s*\](?!\()|\{\s*' + token + r'\s*\})'
    if (re.search(template, value) or not phrase and (
            len(words) < 2 or not any(word not in ignored for word in words[1:]))):
        refuse("non-actionable " + key)
# END generated record syntax

def _live_record_lines(raw):
    return live_lines(raw.decode())

def _current_fields(raw, legacy=False):
    text = '\n'.join(_live_record_lines(raw))
    sections = re.findall(r'(?ims)^[ \t]*##[ \t]+Current phase[ \t]*\n(.*?)(?=^[ \t]*##[ \t]|\Z)', text)
    if not sections and legacy:
        sections=[text]
    if len(sections)!=1:
        raise RotationError('initialization requires one Current phase')
    fields = [re.split(r'(?<!\\)\|', line.strip()) for line in sections[0].splitlines() if line.lstrip().startswith('|')]
    def value(name):
        found = [row for row in fields if row[1].strip(' \t\x60') == name]
        # The bar at the end of a row may be missing.
        if len(found) != 1 or len(found[0]) not in (3, 4) or len(found[0]) == 4 and found[0][-1]:
            raise RotationError('initialized STATE requires one exact ' + name + ' row')
        return found[0][2].strip(' \t\x60').strip()
    return value


def _require_live_epoch(state, epoch, boundary, head, tree):
    """Fresh issuance only. Never reinterpret archived receipts."""
    # claim-run.sh --require-current-continuity selects every physical
    # header via sed, then strips trailing newlines in command substitution.
    # A last-match receipt cannot be relied on if discovery sees another
    # epoch. Check these same retained bytes before any blob or ref write.
    physical = [line[len(b'Current epoch: '):] for line in state.split(b'\n')
                if line.startswith(b'Current epoch: ')]
    if physical != [epoch.encode('ascii')]:
        raise RotationError('legacy resume requires one discoverable physical epoch')
    lines = list(_live_record_lines(state))
    section = 'context epochs and instruction applicability'
    scoped = any(re.match(r'^##[ \t]', line) for line in lines)
    active = not scoped
    preamble = True
    headers, rows = [], []
    count = 0
    for line in lines:
        if re.match(r'^##[ \t]', line):
            preamble = False
            active = line[3:].strip().casefold() == section
            count += active
        elif re.match(r'^[ \t]*current epoch[ \t]*:', line, re.I):
            # Typed projections put the header before all sections. The
            # authoring template places it with the live epoch table.
            headers.append((preamble or active, line))
        elif active and line.lstrip().startswith('|'):
            # The notes may be missing or contain a bar.
            cells = [cell.strip(" \t\x60") for cell in line.strip(" \t").strip("|").split("|")]
            if cells[:1] == [epoch]:
                rows.append(cells)
    if ((scoped and count != 1) or headers != [(True, 'Current epoch: ' + epoch)]
            or len(rows) != 1 or len(rows[0]) < 5 or rows[0][1] != boundary
            or rows[0][4] != 'yes'
            or not {head, tree} <= set(re.findall(r'(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])', rows[0][3]))):
        raise RotationError('legacy resume requires one live reconciled epoch for this source')


def _phase_members(paths):
    members = {}
    for path in paths:
        try:
            number = phase_member(path)
        except ValueError as error:
            raise RotationError(str(error)) from error
        if number is not None:
            if number in members:
                raise RotationError('ambiguous retained phase identity')
            members[number] = path
    return members


def _validate_retained_phases(context, target, paths):
    for path in sorted(_phase_members(paths).values()):
        result = _initialization_validation_process(
            context, 'validate-phase.sh', [str(target / path), '--observe', '--retained-run',
                                            str(context['run_root'])])
        if result.returncode:
            raise RotationError('initialization phase validation refused: ' +
                                result.stderr[-4096:].decode('utf-8', 'replace').strip())
        if result.stdout != b'validate-phase: retained observation ok\n':
            raise RotationError('initialization phase validation refused: invalid retained phase answer')


def _validate_initialized_content(context, population):
    import tempfile
    root = context['run_root']
    for name in _INITIALIZATION_TEMPLATES:
        raw = read_regular(root / name, max_bytes=1024 * 1024)
        if not raw.strip() or '\x00' in raw.decode('utf-8', 'strict'):
            raise RotationError('initialized template is blank or malformed: ' + name)
    value = _current_fields(read_regular(root / 'STATE.md'))
    if (value('Run root') != context['run_root_identity'] or
            value('Baseline ref') != _git_text(context['repo'], 'rev-parse', 'HEAD')):
        raise RotationError('initialized STATE does not bind the real run and source baseline')
    if value('Status') not in {'open', 'READY_TO_DISPATCH', 'PAUSED', 'BLOCKED', 'INTERRUPTED'}:
        raise RotationError('initialization requires a truthful nonterminal initial state')
    try:
        phase = phase_named(value('Phase'))
    except ValueError:
        phase = None
    if not re.fullmatch(r'[1-9][0-9]*', phase or ''):
        raise RotationError('initialization requires the actual initial phase')
    if phase not in _phase_members(row['path'] for row in population['files']):
        raise RotationError('initialization lacks its actual declared phase specification')
    phase_rows = []
    columns = None
    for line in _live_record_lines(read_regular(root / 'ROADMAP.md')):
        line = line.strip(' \t')
        if not line.startswith('|'):
            columns = None
            continue
        cells = record_cells(line)
        header = [c.title() for c in cells]
        if phase_header(cells):
            columns = header
            continue
        if columns and phase_number(cells) == phase:
            if len(cells) != len(columns) or len(cells) < 3 or columns.count('Status') != 1:
                raise RotationError('initialized roadmap phase row is malformed')
            phase_rows.append(cells)
            status = cells[columns.index('Status')]
            if not cells[1] or status.lower() not in {'open', 'pending', 'ready', 'ready_to_dispatch', 'blocked', 'paused', 'interrupted'}:
                raise RotationError('initialized roadmap lacks a real nonterminal initial phase')
    if len(phase_rows) != 1:
        raise RotationError('initialized roadmap must identify exactly one declared initial phase')
    action = value('Next action').lower()
    def invalid_action(message):
        raise RotationError('initialization requires the actual bounded next action')
    if len(action) < 8:
        invalid_action('short action')
    check_action(action, 'Next action', invalid_action)
    # The unchanged structural validator must not mistake a pending controller
    # hint for current authority. Validate an exact safely received content copy,
    # with only the two custody hints excluded; retain/recheck every original.
    with tempfile.TemporaryDirectory(prefix='implementaudit-initialization-validation-') as temporary:
        target = Path(temporary)
        for relative in population['directories']:
            (target / relative).mkdir(parents=True, exist_ok=True)
        for row in population['files']:
            if row['path'] in {'.claimed', '.controller'}:
                continue
            raw = read_regular(root / row['path'], max_bytes=1024 * 1024)
            if len(raw) != row['bytes'] or _sha256(raw) != row['sha256']:
                raise CustodyError('initialization copy differs from the retained input')
            (target / row['path']).write_bytes(raw)
            (target / row['path']).chmod(row['mode'])
        _initialization_validator(context, '', target)
        _validate_retained_phases(context, target, (row['path'] for row in population['files']))
    _initialization_validator(context, '--claim-only', root)


def activate_controller_initialization(controller, run, token):
    context = _initialization_context(controller, run)
    record, oid, source_paths = _initialization_record(context, token)
    population = _initialization_population(context['run_root'])
    observation = _InitializationInputs(context, source_paths, population, record, token)
    try:
        observation.verify()
        _validate_initialized_content(context, population)
        observation.verify()
        raw = ('implementaudit.controller-current.v1\t' + controller + '\t' +
               context['claim_id'] + '\t' + context['run_root'].as_posix() + '\n').encode()
        coid = write_blob(context, raw)
        bound = {'schema': _INITIALIZATION_BOUND_SCHEMA, 'initialization_token': token,
                 'controller_oid': coid, 'run_population': population,
                 'structural_validation': 'EXACT_CONTENT_EXISTING_FULL_VALIDATOR',
                 'authority_ceiling': 'ELIGIBLE_FOR_NORMAL_CURRENTNESS_ONLY'}
        previous = read_ref(context['repo'], context['activation_ref'])
        if previous is not None:
            if read_blob(context['repo'], previous) != canonical(bound) or read_ref(context['repo'], context['controller_ref']) != coid:
                raise RotationError('initialization was changed, superseded or already bound to different content')
            observation.verify()
            return dict(bound, status='EXACT_RETRY_NO_EFFECT', binding_record_oid=previous)
        if _initialization_guards(context) != record['guards']:
            raise RotationError('initialization expected-old source/controller/boundary changed')
        _initialization_predecessor(context, record['guards'][context['controller_ref']],
                                    record['expected_predecessor_claim'])
        bound_oid = write_blob(context, canonical(bound))
        guards = dict(record['guards'])
        old = guards.pop(context['controller_ref'])
        guards[context['initialization_ref']] = oid
        update_refs(context, {context['controller_ref']: (coid, old),
                              context['activation_ref']: (bound_oid, None)},
                    guards, observation=observation)
        return dict(bound, status='BOUND_ELIGIBLE_FOR_NORMAL_CURRENTNESS', binding_record_oid=bound_oid)
    finally:
        observation.close()


def resolve_pre_pointer_guards(context):
    """Validation-only read of a typed v2 predecessor. No generation is created."""
    before = resolve_predecessor(context)
    if (before['pointer_oid'] is not None or before['migration_marker_oid'] is not None
            or before['receipt_schema'] != 'implementaudit.continuity-receipt.v2'):
        raise RotationError('pre-pointer validation requires current root v2')
    repo, run = context['repo'], context['run_root']
    helper = projection_helper()
    pair = [read_regular(run / name) for name in ('STATE.md', 'ROADMAP.md')]
    raw, _ = helper.read_regular(run / 'owner-map.json', run, 'owner map', require_owner_write=False)
    index = helper._json(raw, 'owner map')
    if (type(index) is not dict or set(index) != {'schema','owner_map'}
            or index['schema'] != 'implementaudit.rotation-owner-map.v2'):
        raise RotationError('expected complete typed predecessor owner map')
    artifacts, _ = helper._artifacts(repo, run, helper._preliminary_artifacts(*pair),
                                      source_bytes=sum(map(len,pair)) + len(raw))
    parsed = helper._parse(*pair, index['owner_map'], artifacts,
                           expansion_limit=helper._protected_expansion_limit_v1(raw, artifacts))
    helper._validate_predecessor_binding(parsed, before)
    helper._verify_retained_archives(repo, parsed)
    if any(body['transition'] is not None for body in parsed['bodies'].values()):
        raise RotationError('pre-pointer root must not assert a transition')
    if resolve_predecessor(context) != before:
        raise RotationError('pre-pointer predecessor changed')
    return dict(schema='implementaudit.pre-pointer-guard-read.v1', predecessor=before,
                owner_map_sha256=_sha256(raw),
                artifacts={k:_sha256(v) for k,v in artifacts.items()})


# Typed-pair publication (DG18). Pure derivation lives in canonical_typed_pair.py;
# this owner keeps every effect: blobs, expected-old refs, run files, lease and
# readback. The expected-zero v2 receipt CAS is the only visibility point.
class TypedPublicationRefusal(RotationError):
    def __init__(self, code, detail=''):
        self.code = code
        super().__init__(code + (': ' + detail if detail else ''))


def _typed_receipts(context):
    prefix = 'refs/implementaudit/continuity-receipts/' + context['controller'] + '/'
    rows = git(context['repo'], 'for-each-ref', '--format=%(refname)', prefix).decode().split()
    return {ref.rsplit('/', 1)[-1]: ref for ref in rows if EPOCH.fullmatch(ref.rsplit('/', 1)[-1])
            and ref == receipt_ref(context, ref.rsplit('/', 1)[-1])}


def _typed_intent_claim(context, oid):
    """Claim id of a retained intent blob, or None when it is not readable as one."""
    if oid is None:
        return None
    try:
        record = _json_blob(context['repo'], oid)
    except (RotationError, ValueError):
        return None
    return record.get('claim_id') if type(record) is dict and type(record.get('claim_id')) is str else None


def _typed_read_intent(context, typed, epoch):
    """Return (ref oid, this claim's pending record or None, this claim's chain).

    An intent written by another (superseded) claim of the controller is
    historical: it is never pending, never replayed and never widens the
    allowed set. Only the ref oid is returned, as the T2 expected-old value.
    """
    oid = read_ref(context['repo'], _typed_publication_ref(context, epoch))
    if oid is None:
        return None, None, []
    chain, current = [], oid
    while current is not None and len(chain) < 64:
        claim = _typed_intent_claim(context, current)
        if claim is not None and claim != context['claim_id']:
            break
        try:
            record = typed.check_intent_record(_json_blob(context['repo'], current),
                                               context['controller'], context['claim_id'],
                                               context['run_root_identity'], epoch)
            _verify_retained_typed_compiler(context, record)
        except (RotationError, ValueError, TypeError, KeyError, SyntaxError, RecursionError) as exc:
            raise TypedPublicationRefusal('INTENT_MALFORMED', str(exc)) from exc
        chain.append(record)
        current = record['supersedes_intent_oid']
    return oid, (chain[0] if chain else None), chain


_TYPED_ORPHAN = re.compile(r'\.typed-pair-[0-9a-f]{32}\.tmp')


def _typed_files(context):
    # A killed _typed_replace_run_file can leave its own temp file; it is not run content.
    population = _initialization_population(context['run_root'])
    return {row['path']: read_regular(context['run_root'] / row['path'], max_bytes=1024 * 1024)
            for row in population['files'] if not _TYPED_ORPHAN.fullmatch(row['path'])}


def _typed_clear_orphans(context):
    """Under the rotation lease no publisher is live, so its own temp names are orphans."""
    root = context['run_root']
    with DirectoryPin(root) as pin:
        for name in sorted(pin.native.names() if pin.native is not None else os.listdir(pin.fd)):
            if not _TYPED_ORPHAN.fullmatch(name):
                continue
            left = _typed_leaf(pin, name)
            pin.verify()
            if left is None or _typed_leaf(pin, name) != left:
                continue
            if pin.native is not None:
                os.unlink(root / name)
            else:
                os.unlink(name, dir_fd=pin.fd)
        pin.verify()


def _typed_sources(compiler_identity):
    return {'claim_sha256': _CLAIM_LOAD_IDENTITY_V1[2], 'module_sha256': _TYPED_PAIR_MODULE_SHA256,
            'projection_sha256': _PROJECTION_MODULE_SHA256, **compiler_identity}


def _verify_retained_typed_compiler(context, intent):
    """Read old evidence from retained blobs, never today's installed compiler.

    Legacy v1 records remain readable at their original evidence ceiling. Only
    v2 records bind an independently selected admission for a current retry.
    """
    sources = intent['sources']
    digest = sources['compiler_sha256']
    if intent['schema'] == 'implementaudit.typed-pair-publication.v1':
        if 'compiler_bytes' in sources:
            record = _typed_compiler_record(sources['compiler_bytes'], digest)
            if _canonical_digest(record) != sources['compiler_admission_sha256']:
                raise RotationError('retained legacy compiler identity differs')
        return
    record = _check_typed_compiler_admission(sources['compiler_selection'])
    if (sources['compiler_bytes'], digest) != (record['bytes'], record['sha256']):
        raise RotationError('retained compiler tuple differs from selection')
    repo = context['repo']

    def retained(oid, maximum):
        if not 0 < int(git(repo, 'cat-file', '-s', oid)) <= maximum:
            raise RotationError('retained compiler source exceeds bound')
        return read_blob(repo, oid)

    raw = retained(sources['compiler_admission_blob'], 8192)
    if (decode_json(raw) != record or _sha256(raw) != sources['compiler_admission_sha256']):
        raise RotationError('retained admission blob differs')
    compiler = retained(record['source_blob'], _typed_admission_limit(record))
    if (len(compiler), _sha256(compiler)) != (record['bytes'], digest):
        raise RotationError('retained compiler blob differs')
    owner = retained(sources['compiler_owner_blob'], 512 * 1024)
    pin, template = _typed_provisioner_slot(owner)
    if (_sha256(owner) != sources['compiler_owner_sha256']
            or record['issuer'] != {'path': _TYPED_PROVISIONER_PATH, 'bytes': len(template),
                                     'sha256': _sha256(template)}
            or pin != {'path': sources['compiler_admission_path'], 'bytes': len(raw),
                       'sha256': sources['compiler_admission_sha256']}):
        raise RotationError('retained compiler owner selection differs')
    manifest = record['manifest']
    if manifest is not None:
        mraw = retained(manifest['blob_oid'], 256 * 1024)
        if (len(mraw), _sha256(mraw)) != (manifest['bytes'], manifest['sha256']):
            raise RotationError('retained route manifest differs')



def _typed_native_checkpoints(context, typed, chp, intent):
    """Acquire immutable CAP operands through the already admitted native owner.

    Never execute CAP, accept an environment/file selector, or ask for current
    native health. Once T2 retained the exact operands, recovery uses those Git
    blobs so a retired source/store is not revived as current authority.
    """
    stages = ('W0', 'K1', 'K2', 'K3')
    identifiers = {stage: chp.NATIVE_CHECKPOINT_FILES[stage][0] for stage in stages}
    retained = intent and intent['candidate']['artifact_blobs']
    if retained and all(identifier in retained for identifier in identifiers.values()):
        result = {}
        for stage, identifier in identifiers.items():
            oid = retained[identifier]
            if not 0 < int(git(context['repo'], 'cat-file', '-s', oid)) <= 1024 * 1024:
                raise TypedPublicationRefusal('NATIVE_CHECKPOINT_ARTIFACT_BOUND_OR_COLLISION', stage)
            result[stage] = read_blob(context['repo'], oid)
        return result, {}
    # Existing fixed source template/provider admission; no new selector slot.
    _native_selection_v1(context)
    repository, selected_owner, selected_inputs = _NATIVE_PRIVATE_PROFILE_V1
    if repository != context['repo'] or len(selected_inputs) < 2:
        raise TypedPublicationRefusal('NATIVE_CHECKPOINT_OWNER_ABSENT')
    selected = decode_json(selected_inputs[1].read())
    pointer = selected.get('pending_owner')
    if (type(pointer) is not dict or set(pointer) != {'store', 'session_id', 'owner_id'}
            or pointer['session_id'] != selected.get('root_thread_id')
            or selected.get('episode_owner', {}).get('repository') != str(context['repo'])
            or selected.get('episode_owner', {}).get('controller') != context['controller']):
        raise TypedPublicationRefusal('NATIVE_CHECKPOINT_OWNER_ABSENT', 'fixed pending/episode owner differs')
    store = Path(pointer['store'])
    if not store.is_absolute() or str(store.resolve(strict=True)) != str(store):
        raise TypedPublicationRefusal('NATIVE_CHECKPOINT_OWNER_ABSENT', 'store alias')
    sources, result = {}, {}
    with contextlib.ExitStack() as stack:
        marker = stack.enter_context(PinnedFile(store / 'owner.json', max_bytes=16384))
        marker_raw = marker.read()
        if chp._v2_native_json(marker_raw) != {'schema': 'implementaudit.host-session-binding-store.v1',
                'owner_id': pointer['owner_id'], 'trusted': True, 'enabled': True}:
            raise TypedPublicationRefusal('NATIVE_CHECKPOINT_OWNER_ABSENT', 'untrusted store owner')
        sources[marker.path] = _sha256(marker_raw)
        key = _sha256(pointer['session_id'].encode('utf-8'))
        parent = store / 'compaction-audits-v1' / key / 'native-checkpoints-v1'
        holders = [marker]
        for stage in stages:
            held = stack.enter_context(PinnedFile(parent / (stage + '.json'), max_bytes=1024 * 1024))
            holders.append(held)
            raw = held.read()
            record = chp._v2_native_json(raw)
            if (record.get('owner') != {'store': str(store), 'owner_id': pointer['owner_id'],
                    'session_id': pointer['session_id'], 'repository': str(context['repo']),
                    'controller': context['controller']}
                    or record.get('selection_sha256') != selected_owner['provider_selection_sha256']
                    or {key.replace('\\', '/'): value for key, value in record.get('code_pins', {}).items()}.get(
                        'implementaudit/scripts/compaction-source-owner-codex-app.py') != selected_owner['producer_sha256']
                    or record.get('lifetime', {}).get('producer_capture_pin') != selected.get('producer_capture_pin')):
                raise TypedPublicationRefusal('NATIVE_CHECKPOINT_OWNER_ABSENT', 'foreign retained CAP receipt')
            result[stage] = raw
            sources[held.path] = _sha256(raw)
        for held in (*holders, *selected_inputs):
            held.verify()
        for held in selected_inputs:
            sources[held.path] = _sha256(held.read())
    return result, sources


def _typed_observe(context, typed, rcs, facts, compiler_identity):
    """Authorised reads only: refs, blobs and run-root bytes for the pure preparer."""
    repo, controller = context['repo'], context['controller']
    observed = authorities(context)
    if observed['controller'] != context['controller_oid']:
        raise TypedPublicationRefusal('CONTROLLER_DRIFT', 'controller custody changed')
    receipts = _typed_receipts(context)
    obs = {'controller': controller, 'claim_id': context['claim_id'],
           'run_root_identity': context['run_root_identity'], 'controller_oid': context['controller_oid'],
           'pointer_oid': observed['pointer'], 'marker_oid': observed['marker'],
           'invalidation': invalidation_record(context, observed['invalidation']),
           'head': _git_text(repo, 'rev-parse', 'HEAD'),
           'tree': _git_text(repo, 'rev-parse', 'HEAD^{tree}'),
           'receipts': sorted(receipts.values()), 'sources': _typed_sources(compiler_identity),
           'files': _typed_files(context)}
    if facts['kind'] == 'INITIAL':
        target = 'G0001'
    elif receipts:
        latest = max(receipts, key=epoch_number)
        target = next_epoch(latest)
    else:
        raise TypedPublicationRefusal('PREDECESSOR_NOT_CURRENT_OR_NOT_STALE_BY_ONE_INVALIDATION', 'no receipt')
    intent_oid, intent, chain = _typed_read_intent(context, typed, target)
    pending = intent is not None and read_ref(repo, receipt_ref(context, target)) is None
    obs['pending_intent'] = intent if pending else None
    obs['prior_candidates'] = [{row['path']: row['sha256'] for row in record['candidate']['files']}
                               for record in chain]
    files = obs['files']
    blob = lambda oid: read_blob(repo, oid)
    if facts['kind'] == 'INITIAL':
        ref = ('refs/implementaudit/controller-initialization-bindings/' + controller + '/' + context['claim_id'])
        boid = read_ref(repo, ref)
        obs['binding'] = None if boid is None else {'oid': boid, 'record': decode_json(blob(boid)), 'ref': ref}
        token = obs['binding'] and obs['binding']['record'].get('initialization_token')
        obs['initialization'] = (decode_json(blob(token.rsplit('@', 1)[1]))
                                 if isinstance(token, str) and '@' in token else None)
        if pending:
            obs['preimage'] = {'STATE.md': blob(intent['predecessor']['state_blob']),
                               'ROADMAP.md': blob(intent['predecessor']['roadmap_blob'])}
        else:
            obs['preimage'] = {name: files.get(name, b'') for name in ('STATE.md', 'ROADMAP.md')}
        return obs, target, intent_oid, intent
    token = receipts[latest] + '@' + read_ref(repo, receipts[latest])
    record = read_receipt(context, token)
    if pending:
        before = intent['predecessor']
        state, roadmap = blob(before['state_blob']), blob(before['roadmap_blob'])
        owner_map = blob(before['owner_map_blob']) if before['owner_map_blob'] else b''
        artifacts = {key: blob(oid) for key, oid in before['artifact_blobs'].items()}
    else:
        state, roadmap, owner_map = (files.get(name, b'') for name in ('STATE.md', 'ROADMAP.md', 'owner-map.json'))
        try:
            declared = rcs._preliminary_artifacts(state, roadmap)
        except rcs.RotationError as exc:
            raise TypedPublicationRefusal('PREDECESSOR_NOT_CURRENT_OR_NOT_STALE_BY_ONE_INVALIDATION', str(exc)) from exc
        artifacts = {}
        for row in declared:
            if type(row) is not dict or row.get('role') == 'CONTINUITY_RECEIPT':
                continue
            if row.get('locator') not in files:
                raise TypedPublicationRefusal('PREDECESSOR_NOT_CURRENT_OR_NOT_STALE_BY_ONE_INVALIDATION',
                                              'declared artifact absent: ' + str(row.get('locator')))
            artifacts[row['artifact_id']] = files[row['locator']]
    try:
        receipt_id = next(row['artifact_id'] for row in rcs._preliminary_artifacts(state, roadmap)
                          if row.get('role') == 'CONTINUITY_RECEIPT')
    except (rcs.RotationError, StopIteration, AttributeError) as exc:
        raise TypedPublicationRefusal('PREDECESSOR_NOT_CURRENT_OR_NOT_STALE_BY_ONE_INVALIDATION',
                                      'predecessor receipt declaration') from exc
    artifacts[receipt_id] = blob(token.split('@')[1])
    obs.update(predecessor={'receipt': record, 'receipt_token': token, 'state': state, 'roadmap': roadmap,
                            'owner_map': owner_map, 'artifacts': artifacts},
               target_receipt_oid=read_ref(repo, receipt_ref(context, target)))
    if facts.get('native_episode') == 'DERIVE':
        obs['native_checkpoints'], obs['native_checkpoint_sources'] = _typed_native_checkpoints(
            context, typed, rcs._hot_projection_module, intent if pending else None)
        obs['native_checkpoint_run_root'] = str(context['run_root'])
    return obs, target, intent_oid, intent


def _typed_prepare(context, facts_path, *, selection, raw=None):
    typed, compiler, compiler_identity = selection
    rcs = projection_helper()
    if raw is None:
        raw = read_regular(Path(facts_path).absolute(), max_bytes=typed.MAX_FACTS_BYTES + 1)
    facts = typed.parse_facts(raw, compiler)
    obs, target, intent_oid, intent = _typed_observe(context, typed, rcs, facts, compiler_identity)
    candidate = typed.prepare(raw, obs, projection=rcs, compiler=compiler)
    if candidate['target_epoch'] != target:
        raise TypedPublicationRefusal('TARGET_EPOCH_NOT_NEXT', candidate['target_epoch'])
    obs['validator_source_rows'], obs['loaded_sources'] = _typed_closure(compiler_identity, rcs)
    return typed, compiler, facts, obs, candidate, intent_oid, intent


def _typed_closure(compiler_identity, rcs):
    """The selected source closure: validator/helper rows bound to the loaded owner identities."""
    try:
        rows = _initialization_sources()[0]
        owner = Path(__file__).absolute().parent
        for name in ('canonical_typed_pair.py', 'compile-work-graph.py'):
            path = owner / name
            raw = read_regular(path, max_bytes=1024 * 1024)
            rows.append({'path': str(path), 'bytes': len(raw), 'mode': stat.S_IMODE(os.lstat(path).st_mode),
                         'sha256': _sha256(raw)})
    except RotationError as exc:
        raise TypedPublicationRefusal('SOURCE_PIN_MISMATCH', str(exc)) from exc
    launcher = next(row['sha256'] for row in rows if Path(row['path']).name == 'claim-run.sh')
    # The exact source identities this derivation executed (captured-buffer loads).
    loaded = {'claim-run-rotation.py': _CLAIM_LOAD_IDENTITY_V1[2],
              'claim-run.sh': launcher,
              'canonical_custody.py': _CUSTODY.__name__[len('_canonical_custody_'):],
              'rotate-canonical-state.py': _PROJECTION_MODULE_SHA256,
              'canonical_hot_projection.py': rcs._HOT_PROJECTION_MODULE_SHA256,
              'canonical_typed_pair.py': _TYPED_PAIR_MODULE_SHA256,
              'compile-work-graph.py': compiler_identity['compiler_sha256']}
    for row in rows:
        if Path(row['path']).name in loaded and row['sha256'] != loaded[Path(row['path']).name]:
            raise TypedPublicationRefusal('SOURCE_PIN_MISMATCH', 'validator source row differs from the loaded '
                                          'derivation source: ' + Path(row['path']).name)
    return rows, loaded


def _typed_retained(context, expected, sources=None):
    """Pin run files and owner sources; bind each pin to the exact bytes derived from.

    Run files must equal the bytes the candidate was derived from, and every
    retained source capture must equal the identity the derivation loaded.
    """
    sources = sources or {}
    paths = [context['run_root'] / path for path in sorted(expected)] + list(sources)
    retained = RetainedInputs(paths)
    digests = [digest.hex() for _, digest in retained.items]
    for digest, path in zip(digests, sorted(expected)):
        if digest != _sha256(expected[path]):
            retained.close()
            raise TypedPublicationRefusal('FOREIGN_RUN_FILE', 'run file changed after derivation: ' + path)
    for digest, (path, loaded) in zip(digests[len(expected):], sources.items()):
        if digest != loaded:
            retained.close()
            raise TypedPublicationRefusal('SOURCE_PIN_MISMATCH', 'retained source differs from the loaded '
                                          'derivation source: ' + Path(path).name)
    return retained


def _typed_owner_sources(obs):
    owner = Path(__file__).absolute().parent
    paths = {owner / name: digest for name, digest in sorted(obs['loaded_sources'].items())}
    sources = obs['sources']
    paths[Path(sources['compiler_selection']['target_repo']) / _TYPED_PROVISIONER_PATH] = sources['compiler_owner_sha256']
    paths[Path(sources['compiler_admission_path'])] = sources['compiler_admission_sha256']
    paths.update(obs.get('native_checkpoint_sources', {}))
    return paths


def _typed_leaf(pin, name):
    """Identity of one run-root child through the retained directory, or None."""
    try:
        info = (os.lstat(pin.path / name) if pin.native is not None
                else os.stat(name, dir_fd=pin.fd, follow_symlinks=False))
    except FileNotFoundError:
        return None
    if unsafe(info) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise TypedPublicationRefusal('FOREIGN_RUN_FILE', 'aliased or nonregular ' + name)
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, stat.S_IMODE(info.st_mode)


def _typed_leaf_read(pin, name, expected):
    """Read the exact object `expected` names, opened relative to the retained directory."""
    if pin.native is not None:
        with _WINDOWS.File(pin.native, name, maximum=1024 * 1024) as handle:
            raw, opened = handle.read(), handle.stat()
        same = (opened.st_ino, opened.st_size) == (expected[1], expected[2])
    else:
        flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, 'O_CLOEXEC', 0)
        descriptor = os.open(name, flags, dir_fd=pin.fd)
        try:
            opened = os.fstat(descriptor)
            chunks = []
            while sum(map(len, chunks)) <= 1024 * 1024:
                chunk = os.read(descriptor, 1024 * 1024)
                if not chunk:
                    break
                chunks.append(chunk)
            raw = b''.join(chunks)
        finally:
            os.close(descriptor)
        same = (opened.st_dev, opened.st_ino, opened.st_size) == expected[:3]
    if not same or _typed_leaf(pin, name) != expected:
        raise TypedPublicationRefusal('FOREIGN_RUN_FILE', name + ' changed while it was read')
    return raw


def _typed_replace_run_file(context, name, allowed, raw):
    """Replace one owned run file only from an allowed predecessor/candidate state.

    The run root and every ancestor stay retained (DirectoryPin) from the
    preimage check through temp creation, replacement, cleanup and readback, so
    a switched ancestor cannot redirect the effect. The allowed preimage is the
    exact object read; it must still occupy the name immediately before replace.
    """
    root = context['run_root']
    with DirectoryPin(root) as pin:
        before = _typed_leaf(pin, name)
        if before is not None:
            current = _typed_leaf_read(pin, name, before)
            if current == raw:
                return 'UNCHANGED'
            if _sha256(current) not in allowed:
                raise TypedPublicationRefusal('FOREIGN_RUN_FILE', name + ' is outside the retained allowed set')
            mode = before[4]
        elif None in allowed:
            mode = 0o644
        else:
            raise TypedPublicationRefusal('FOREIGN_RUN_FILE', name + ' is absent')
        temporary = '.typed-pair-' + os.urandom(16).hex() + '.tmp'
        pin.verify()
        if pin.native is not None:
            with _WINDOWS.File(pin.native, temporary, create=True, writable=True,
                               maximum=1024 * 1024) as handle:
                handle.write(raw, mode | stat.S_IWUSR)
                created = handle.stat().st_ino
        else:
            flags = (os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | getattr(os, 'O_CLOEXEC', 0))
            descriptor = os.open(temporary, flags, mode, dir_fd=pin.fd)
            try:
                remaining = memoryview(raw)
                while remaining:
                    remaining = remaining[os.write(descriptor, remaining):]
                os.fsync(descriptor)
                created = os.fstat(descriptor).st_ino
            finally:
                os.close(descriptor)
        try:
            with contextlib.ExitStack() as stack:
                if _RECEIVING_LEASE.get() is not None or context.get('_progress_leaves'):
                    stack.enter_context(namespace_gate(context))
                    stack.enter_context(_receiving_file_effect(context, _receiving_guard(context)))
                pin.verify()
                if _typed_leaf(pin, name) != before:
                    raise TypedPublicationRefusal('FOREIGN_RUN_FILE', name + ' changed before replacement')
                if '_receiving_deadline' in context:
                    context['_receiving_deadline']()
                if pin.native is not None:
                    os.replace(root / temporary, root / name)
                else:
                    os.replace(temporary, name, src_dir_fd=pin.fd, dst_dir_fd=pin.fd)
        finally:
            left = _typed_leaf(pin, temporary)
            if left is not None and left[1] == created:
                if pin.native is not None:
                    os.unlink(root / temporary)
                else:
                    os.unlink(temporary, dir_fd=pin.fd)
        pin.verify()
        after = _typed_leaf(pin, name)
        if after is None or after[1] != created or _typed_leaf_read(pin, name, after) != raw:
            raise CustodyError('typed run file readback differs: ' + name)
    return 'WRITTEN'


def _typed_validate_native_view(context, views, files):
    import tempfile
    if not context.get('_initialization_source_rows'):
        raise TypedPublicationRefusal('SOURCE_PIN_MISMATCH', 'no selected validator source closure')
    with tempfile.TemporaryDirectory(prefix='implementaudit-typed-native-view-') as temporary:
        target = Path(temporary)
        for path, raw in sorted(files.items()):
            if path in ('.claimed', '.controller', 'owner-map.json', 'WORK_GRAPH.json'):
                continue
            destination = target / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(views['STATE'] if path == 'STATE.md' else
                                    views['ROADMAP'] if path == 'ROADMAP.md' else raw)
        try:
            _initialization_validator(context, '', target)
            _validate_retained_phases(context, target, files)
        except RotationError as exc:
            raise TypedPublicationRefusal('NATIVE_VIEW_INVALID', str(exc)) from exc


def _typed_guards(context, obs, facts, target):
    guards = {context['controller_ref']: context['controller_oid'], context['pointer_ref']: None,
              context['marker_ref']: None,
              context['invalidation_ref']: None if obs['invalidation'] is None else obs['invalidation']['oid'],
              'HEAD': obs['head']}
    if facts['kind'] == 'INITIAL':
        guards[obs['binding']['ref']] = obs['binding']['oid']
    else:
        ref, oid = obs['predecessor']['receipt_token'].split('@')
        guards[ref] = oid
    return guards


def _typed_readback(context, candidate):
    result = resolve_pre_pointer_guards(context)
    if canonical(result) != canonical(candidate['preview']):
        raise TypedPublicationRefusal('PREVIEW_BINDING_MISMATCH', 'published root differs from its prepared preview')
    return result


def _progress_route(context, facts):
    if facts['kind'] != 'UPDATE' or facts['expected'].get('boundary') != 'ordinary-progress':
        return False
    heads = authorities(context)
    if (heads['pointer'] is None) != (heads['marker'] is None):
        raise RotationError('incomplete migration requires reconciliation')
    return heads['pointer'] is not None


def _progress_manifest(predecessor, raw, preview, sources):
    return dict(schema='implementaudit.progress-review.v1', predecessor=predecessor,
                facts_sha256=_sha256(raw), preview=preview, sources=sources,
                authority_ceiling='NO_CURRENTNESS_AUTHORITY')


def _check_progress_receipt(context, receipt, oid):
    """Historical binding only. Never recurse through the shell currentness reader."""
    repo, epoch = context['repo'], receipt['continuity_epoch']
    number = epoch_number(epoch)
    if number < 2 or receipt['invalidation_oid'] == "none":
        raise RotationError("ordinary progress requires a prior receipt and event")
    previous = receipt_ref(context, "G%04X" % (number - 1))
    prior_oid = read_ref(repo, previous)
    if prior_oid is None:
        raise RotationError("ordinary progress predecessor is missing")
    typed = _load_typed_pair_module()
    intent_oid, intent, _ = _typed_read_intent(context, typed, epoch)
    event = invalidation_record(context, receipt['invalidation_oid'])
    typed.check_progress_binding(intent, receipt, oid, previous + "@" + prior_oid, event)
    expected = {previous: prior_oid, receipt_ref(context, epoch): oid,
                _typed_publication_ref(context, epoch): intent_oid, anchor_ref(context, intent_oid): intent_oid}
    if not refs_match(repo, expected):
        raise RotationError("ordinary progress custody changed during readback")


def _validate_progress_review(context, record):
    prepared = record['prepared']
    predecessor, facts = prepared['predecessor'], prepared['progress_facts']
    review = record['progress_review']
    manifest = review['manifest']
    raw = read_blob(context['repo'], review['facts_oid'])
    if (set(review) != {'manifest', 'manifest_sha256', 'facts_oid'}
            or raw not in (canonical(facts), canonical(facts) + b'\n')
            or manifest != _progress_manifest(predecessor, raw, manifest['preview'], manifest['sources'])
            or _canonical_digest(manifest) != review['manifest_sha256']
            or manifest['preview']['exact_next_action'] != prepared['exact_next_action']
            or manifest['preview']['facts_digest'] != _canonical_digest(facts)
            or predecessor['controller_oid'] != context['controller_oid']
            or facts['expected']['controller_oid'] != context['controller_oid']):
        raise RotationError('ordinary progress review or source changed')
    tr, event = projection_helper().progress_transition(predecessor, facts)
    if tr != record['transition'] or read_blob(context['repo'], tr['invalidation_oid']) != event:
        raise RotationError('ordinary progress event or transition changed')
    _verify_retained_typed_compiler(context, manifest)


def _progress_evidence(review):
    sources = review['manifest']['sources']
    selection = sources['compiler_selection']
    return [review['facts_oid'], sources['compiler_admission_blob'], sources['compiler_owner_blob'],
            selection['source_blob'], *([selection['manifest']['blob_oid']] if selection['manifest'] is not None else [])]


def receiving_leaf_gate(context):
    return native_lock(context['repo'] / '.IMPLEMENTAUDIT/.r36-locks/receiving-leaf.gate', blocking=True)


def receiving_ref(context):
    return 'refs/implementaudit/receiving/' + context['controller']


def _dependency_refs(context):
    scope = _RECEIVING_LEASE.get()
    return scope[1] if scope and scope[0] is context else {}


@contextlib.contextmanager
def _receiving_file_effect(context, refs):
    with receiving_leaf_gate(context):
        if not refs_match(context['repo'], refs):
            raise TypedPublicationRefusal('RECEIVING_REQUIRED')
        if '_receiving_deadline' in context:
            context['_receiving_deadline']()
        yield


def _bind_receiving_cut(context, refs):
    scope = _RECEIVING_LEASE.get()
    if not scope or scope[0] is not context:
        raise RotationError('receiving check outside its owned lease')
    scope[1].update(refs)
    gate = projection_helper()._RECEIVING
    effect = functools.partial(_receiving_file_effect, context, refs) if refs[receiving_ref(context)] else contextlib.nullcontext
    scope[2].callback(gate.reset, gate.set((refs, effect)))


def _receiving_guard(context):
    check = context.get('_receiving')
    return check() if check else (_dependency_refs(context) or {receiving_ref(context): None})


def _superseding_action(context):
    """Fence independent authority-changing work against the enrolled operation."""
    ref = receiving_ref(context)
    oid = read_ref(context['repo'], ref)
    refs = {ref: oid}
    if oid:
        record = _json_blob(context['repo'], oid)
        if record['phase'] != 'received':
            raise TypedPublicationRefusal('RECEIVING_REQUIRED')
        refs.update(dict.fromkeys(record['fields']['vetoes']))
        if not refs_match(context['repo'], refs):
            raise TypedPublicationRefusal('RECEIVING_REQUIRED')
    _bind_receiving_cut(context, refs)


def _check_receiving(context):
    receiving = _receiving_guard(context)
    if not refs_match(context['repo'], receiving):
        raise TypedPublicationRefusal('RECEIVING_REQUIRED')


def _progress_maintenance(context):
    ref = _maintenance_ref(context)
    current = read_ref(context['repo'], ref)
    if current is not None:
        _dg18_unheld_effect_v1(context)
        if read_ref(context['repo'], ref) != current:
            raise RotationError('maintenance changed during admission')
    return {ref: current, **_receiving_guard(context)}


def _progress_slots(context, target):
    return {name: None for name in (epoch_ref(context, target), publication_ref(context, target),
                                    receipt_ref(context, target), _typed_publication_ref(context, target))}


@_scoped_git
def _progress_review(context, facts, raw, identity):
    pred = resolve_predecessor(context)
    target = facts['expected']['target_epoch']
    slots = _progress_slots(context, target)
    if not refs_match(context['repo'], slots):
        raise TypedPublicationRefusal('PROGRESS_INCOMPLETE', 'inspect retained successor records before retry')
    helper = projection_helper()
    preview = helper.prepare_progress_draft(context['repo'], context['run_root'], context['controller'],
                                            next_epoch(pred['projection_generation_id']), pred, facts, preview=True)
    guards = dict(predecessor_guards(context, pred), **slots)
    guards['HEAD'] = pred['head']
    if not refs_match(context['repo'], guards):
        raise TypedPublicationRefusal('STALE_CANDIDATE', 'progress changed during preview')
    return _progress_manifest(pred, raw, preview, _typed_sources(identity))


def _allocate_progress(context, prepared, review, observation):
    pred = prepared['predecessor']
    tr, event = projection_helper().progress_transition(pred, prepared['progress_facts'])
    if write_blob(context, event) != tr['invalidation_oid']:
        raise RotationError('ordinary progress event digest changed')
    observed = dict(controller=pred['controller_oid'], pointer=pred['pointer_oid'],
                    marker=pred['migration_marker_oid'], invalidation=pred['invalidation_oid'])
    return _allocate_migrated_epoch(context, prepared, observed, 'ordinary-progress',
                                    tr['boundary'], tr['invalidation_oid'], observation, review=review)


def _typed_result(target, digest, **fields):
    return dict(fields, schema='implementaudit.typed-pair-publication-result.v1',
                target_epoch=target, manifest_sha256=digest, authority_ceiling='NO_CURRENTNESS_AUTHORITY')


@_scoped_git
def _publish_progress(context, facts, raw, expected, stack):
    target = facts['expected']['target_epoch']
    if read_ref(context['repo'], receipt_ref(context, target)) is not None:
        joined = require_current_generation_join_v1(context)
        record, _ = read_epoch(context, target)
        review = record.get('progress_review')
        if (joined['pointer']['continuity_epoch'] != target or not review
                or review['manifest_sha256'] != expected or read_blob(context['repo'], review['facts_oid']) != raw):
            raise TypedPublicationRefusal('EPOCH_ALREADY_RECEIPTED', target)
        return _typed_result(target, expected, status='EXACT_RETRY_NO_EFFECT',
                             receipt_token=joined['receipt_token'], warnings=[])
    _check_receiving(context)
    if '_receiving' in context:
        _bind_receiving_cut(context, _receiving_guard(context))
    _dg18_unheld_effect_v1(context)
    admission = stack.enter_context(_typed_compiler_admission(context))
    typed, compiler, identity = typed_pair_helper(context, admission)
    facts = typed.parse_facts(raw, compiler)
    pending = read_ref(context['repo'], epoch_ref(context, target))
    if pending is None:
        manifest = _progress_review(context, facts, raw, identity)
    else:
        record, oid = read_epoch(context, target)
        review = record.get('progress_review')
        if (oid != pending or not review or review['manifest_sha256'] != expected
                or read_blob(context['repo'], review['facts_oid']) != raw
                or review['manifest']['sources'] != _typed_sources(identity)):
            raise TypedPublicationRefusal('STALE_CANDIDATE', 'different pending progress operation')
        manifest = review['manifest']
    if _canonical_digest(manifest) != expected:
        raise TypedPublicationRefusal('STALE_CANDIDATE', 'ordinary progress preview changed')
    pred = manifest['predecessor']
    helper = projection_helper()
    _, loaded = _typed_closure(identity, helper)
    paths = _typed_owner_sources(dict(loaded_sources=loaded, sources=manifest['sources']))
    folder = context['run_root'] / 'state-generations' / pred['projection_generation_id']
    for name in _GENERATION_FILES:
        path = folder / name
        paths[path] = _sha256(read_regular(path))
    observation = stack.enter_context(_typed_retained(context, {}, paths))
    if pending is not None:
        result = _resume_progress(context, record, oid, observation)
    else:
        if resolve_predecessor(context) != pred:
            raise TypedPublicationRefusal('STALE_CANDIDATE', 'progress predecessor changed')
        archive_guards = _progress_slots(context, target)
        archive_guards.update(_progress_maintenance(context))
        archive_guards.update({context['controller_ref']: context['controller_oid'], 'HEAD': pred['head']})
        prepared = helper.prepare_progress_draft(context['repo'], context['run_root'], context['controller'],
                                                 next_epoch(pred['projection_generation_id']), pred, facts,
                                                 owner_guards=lambda: dict(archive_guards, **_receiving_guard(context)))
        validate_prepared(context, prepared, pred, progress_action=manifest['preview']['exact_next_action'])
        for body in (admission['raw'], admission['owner_raw']):
            write_blob(context, body)
        review = dict(manifest=manifest, manifest_sha256=expected, facts_oid=write_blob(context, raw))
        record, oid = _allocate_progress(context, prepared, review, observation)
        result = complete_epoch(context, record, oid, observation=observation)
    return _typed_result(target, expected, **dict(result, warnings=[]))


def _typed_progress_guards(context, guards, updates, raw, expected, intent_oid):
    """T2 publishes the private invalidation and intent in the same CAS."""
    oid = write_blob(context, raw)
    if oid != expected:
        raise TypedPublicationRefusal('INVALIDATION_DRIFT', 'progress object changed')
    check = dict(guards)
    ref = context['invalidation_ref']
    old = check.pop(ref)
    updates[ref] = (oid, old)
    updates.update(retention_updates(context, [old, oid]))
    # Independently retain the entire exact intent in the same transaction.
    # A replaced publication ref cannot authenticate its own replacement.
    updates[anchor_ref(context, intent_oid)] = (intent_oid, None)
    return check


def publish_typed_pair_v1(context, facts_path, expected_candidate):
    if not isinstance(expected_candidate, str) or not SHA256.fullmatch(expected_candidate):
        raise TypedPublicationRefusal('FACTS_SCHEMA', 'expected candidate is not a sha256')
    stack = contextlib.ExitStack()
    try:
        stack.enter_context(rotation_lease(context))
    except (OSError, RotationError) as exc:
        stack.close()
        raise TypedPublicationRefusal('PUBLICATION_LEASE_HELD', str(exc)) from exc
    with stack:
        typed = _load_typed_pair_module()
        raw = read_regular(Path(facts_path).absolute(), max_bytes=typed.MAX_FACTS_BYTES + 1)
        # Only the canonical envelope is needed to locate a retained intent.
        # The already-published raw facts are matched byte-for-byte below; no
        # current compiler (even a newly owner-selected one) executes on retry.
        try:
            facts = decode_json(raw[:-1] if raw.endswith(b'\n') else raw)
            target = facts['expected']['target_epoch']
            if (len(raw) > typed.MAX_FACTS_BYTES or facts['schema'] != typed.FACTS_SCHEMA
                    or facts['kind'] not in ('INITIAL', 'UPDATE')
                    or type(target) is not str or not EPOCH.fullmatch(target) or target == 'G0000'):
                raise RotationError('invalid facts envelope')
        except (RotationError, TypeError, KeyError, RecursionError) as exc:
            raise TypedPublicationRefusal('FACTS_SCHEMA', str(exc)) from exc
        cut = context.get('_publication_cut')
        if cut is not None and not refs_match(context['repo'], cut):
            raise TypedPublicationRefusal('RECEIVING_REQUIRED', 'publication cut changed after dispatch')
        if _progress_route(context, facts):
            return _publish_progress(context, facts, raw, expected_candidate, stack)
        intent_oid, intent, _ = _typed_read_intent(context, typed, target)
        landed = read_ref(context['repo'], receipt_ref(context, target))
        if landed is not None:  # T4 already happened for this epoch
            if (intent is not None and intent['candidate']['manifest_sha256'] == expected_candidate
                    and intent['candidate']['predicted_receipt_oid'] == landed
                    and intent['candidate']['facts_sha256'] == _sha256(raw)
                    and intent['kind'] == facts['kind']):
                if intent['schema'] != typed.INTENT_SCHEMA:
                    raise TypedPublicationRefusal('LEGACY_INTENT_NO_CURRENT_ADMISSION',
                                                  'retained v1 evidence is not independent retry authority')
                admission = stack.enter_context(_typed_compiler_admission(context))
                compiler_identity = admission['identity']
                if intent['sources'] != _typed_sources(compiler_identity):
                    raise TypedPublicationRefusal('COMPILER_RETRY_ADMISSION_CHANGED',
                                                  'retry source selection differs from retained intent')
                _load_typed_compiler(admission, execute=False)
                result = resolve_pre_pointer_guards(context)
                if _canonical_digest(result) != intent['candidate']['guard_preview_sha256']:
                    raise TypedPublicationRefusal('EPOCH_ALREADY_RECEIPTED', target + ' was superseded')
                _, loaded = _typed_closure(compiler_identity, projection_helper())
                _typed_retained(context, {}, _typed_owner_sources(
                    {'loaded_sources': loaded, 'sources': intent['sources']})).close()
                _typed_clear_orphans(context)
                return _typed_result(target, expected_candidate, status='EXACT_RETRY_NO_EFFECT',
                        receipt_token=receipt_ref(context, target) + '@' + landed,
                        intent_token=_typed_publication_ref(context, target) + '@' + intent_oid)
            if facts['kind'] == 'INITIAL' and intent is None:
                raise TypedPublicationRefusal('RECEIPT_EXISTS', receipt_ref(context, target))
            raise TypedPublicationRefusal('EPOCH_ALREADY_RECEIPTED', target)
        progress = facts['expected']['boundary'] == typed.PROGRESS
        if not progress:
            _superseding_action(context)
        admission = stack.enter_context(_typed_compiler_admission(context))
        if intent is not None and intent['candidate']['manifest_sha256'] == expected_candidate:
            if (intent['schema'] != typed.INTENT_SCHEMA
                    or intent['sources'] != _typed_sources(admission['identity'])):
                raise TypedPublicationRefusal('COMPILER_RETRY_ADMISSION_CHANGED',
                                              'pending exact retry cannot reselect source authority')
            if intent['candidate']['facts_sha256'] != _sha256(raw):
                raise TypedPublicationRefusal('STALE_CANDIDATE', 'pending exact retry facts differ')
        selection = typed_pair_helper(context, admission)
        # T0: re-derive from the live state; the reviewed manifest must be exact.
        try:
            typed, compiler, facts, obs, candidate, intent_oid, intent = _typed_prepare(
                context, facts_path, selection=selection, raw=raw)
        except typed.TypedPairRefusal as exc:
            if exc.code in typed.DRIFT_CODES:
                raise TypedPublicationRefusal('STALE_CANDIDATE(' + exc.code + ')', str(exc)) from exc
            raise
        if candidate['manifest_sha256'] != expected_candidate:
            raise TypedPublicationRefusal('STALE_CANDIDATE', 'manifest ' + candidate['manifest_sha256'])
        guards = _typed_guards(context, obs, facts, target)
        if progress:
            _check_receiving(context)
            guards.update(_progress_maintenance(context))
        guards[receipt_ref(context, target)] = None
        intent_ref = _typed_publication_ref(context, target)
        observed_files = obs['files']
        # Before any effect: retained run files and sources equal what this derivation used.
        _typed_retained(context, observed_files, _typed_owner_sources(obs)).close()
        # The typed derivation retains its complete closure above. The native
        # view validator executes the unchanged initialization population only.
        typed_only = {str(Path(__file__).absolute().with_name(name)) for name in
                      ('canonical_typed_pair.py', 'compile-work-graph.py')}
        rows = obs['validator_source_rows']
        if len([row for row in rows if row['path'] in typed_only]) != 2:
            raise TypedPublicationRefusal('SOURCE_PIN_MISMATCH', 'typed derivation descriptor population changed')
        context['_initialization_source_rows'] = [row for row in rows if row['path'] not in typed_only]
        new_intent_required = intent is None or intent['candidate']['manifest_sha256'] != candidate['manifest_sha256']
        if new_intent_required:
            predecessor_artifacts = (obs['predecessor']['artifacts'] if facts['kind'] == 'UPDATE' else {})
            record = typed.intent_record(candidate, predecessor_artifacts=predecessor_artifacts,
                                         supersedes=intent_oid)
            _dg18_maintenance_effect_v1(context, 'bind_selected_dg18_publication_v1', canonical(record),
                intent_ref=intent_ref, expected_intent_oid=intent_oid, receipt_ref=receipt_ref(context, target))
        _typed_clear_orphans(context)
        _typed_validate_native_view(context, candidate['native_views'], observed_files)
        if new_intent_required:
            # T1: loose objects only.
            for value in (*candidate['files_before'].values(), *candidate['files'].values(),
                          *candidate['artifacts'].values(), *predecessor_artifacts.values(),
                          admission['raw'], admission['owner_raw']):
                write_blob(context, value)
            new_intent = write_blob(context, canonical(record))
            updates = {intent_ref: (new_intent, intent_oid)}
            updates.update(retention_updates(context, typed.intent_oids(record) + [intent_oid]))
            t2_guards = guards
            if progress:
                t2_guards = _typed_progress_guards(
                    context, guards, updates, typed.progress_invalidation(facts, dict(obs, facts_raw=raw)),
                    record['invalidation_oid'], new_intent)
            # T2: retained publication intent; no currentness.
            retained = _typed_retained(context, observed_files, _typed_owner_sources(obs))
            try:
                update_refs(context, updates, t2_guards, observation=retained)
            except CASFailure as exc:
                if t2_guards is not guards or read_ref(context['repo'], intent_ref) != new_intent:
                    raise TypedPublicationRefusal('STALE_CANDIDATE', 'intent CAS: ' + str(exc)) from exc
            finally:
                retained.close()
            intent_oid = new_intent
            if progress:
                guards[context['invalidation_ref']] = record['invalidation_oid']
        guards[intent_ref] = intent_oid
        if progress:
            guards[anchor_ref(context, intent_oid)] = intent_oid
            if not refs_match(context['repo'], guards):
                raise TypedPublicationRefusal('STALE_CANDIDATE', 'progress custody changed before replacement')
        # T3: owned files in fixed order; never over bytes outside the allowed set.
        for name in candidate['write_order']:
            for selected in admission['retained']:
                selected.verify()
            allowed = set(candidate['allowed'].get(name, ()))
            if name not in candidate['files_before']:
                allowed.add(None)
            _typed_replace_run_file(context, name, allowed, candidate['files'][name])
        # T4: the single visibility point.
        disk = {role: read_regular(context['run_root'] / (role + '.md')) for role in ('STATE', 'ROADMAP')}
        continuity = candidate['bodies']['STATE']['continuity']
        identity = candidate['bodies']['STATE']['payload']['identity']['value']
        action = candidate['bodies']['STATE']['payload']['continuation']['value']['next_action']
        if typed.predict_receipt(identity, context['controller_oid'], disk, continuity, action) != candidate['receipt']:
            raise TypedPublicationRefusal('FOREIGN_RUN_FILE', 'on-disk pair differs from the prepared candidate')
        receipt_oid = write_blob(context, candidate['receipt'])
        written = dict(observed_files)
        written.update(candidate['files'])
        del guards[receipt_ref(context, target)]
        try:
            retained = _typed_retained(context, written, _typed_owner_sources(obs))
            try:
                update_refs(context, {receipt_ref(context, target): (receipt_oid, None)}, guards,
                            observation=retained)
            finally:
                retained.close()
        except (CASFailure, CustodyError, TypedPublicationRefusal) as exc:
            now = read_ref(context['repo'], receipt_ref(context, target))
            if now is None:
                code = 'STALE_CANDIDATE' if isinstance(exc, CASFailure) else 'FOREIGN_RUN_FILE'
                raise TypedPublicationRefusal(code, 'receipt CAS: ' + str(exc)) from exc
            if now != receipt_oid:
                raise TypedPublicationRefusal('RECEIPT_CONFLICT', now) from exc
        # T5: exact readback and structural validation of the published native view.
        _typed_readback(context, candidate)
        _typed_validate_native_view(context, candidate['native_views'], _typed_files(context))
        return _typed_result(target, candidate['manifest_sha256'], status='PUBLISHED',
                receipt_token=receipt_ref(context, target) + '@' + receipt_oid,
                intent_token=intent_ref + '@' + intent_oid, warnings=candidate['warnings'])


def prepare_typed_pair_v1(context, facts_path, output):
    output = Path(output).absolute()
    runs = (context['repo'] / '.IMPLEMENTAUDIT/runs').absolute()
    if output == runs or runs in output.parents:
        raise TypedPublicationRefusal('FACTS_SCHEMA', 'output must be outside .IMPLEMENTAUDIT/runs')
    with _typed_compiler_admission(context) as admission, DirectoryPin(output) as pinned:
        if os.listdir(output):
            raise TypedPublicationRefusal('FACTS_SCHEMA', 'output directory is not empty')
        selection = typed_pair_helper(context, admission)
        typed, compiler, identity = selection
        raw = read_regular(Path(facts_path).absolute(), max_bytes=typed.MAX_FACTS_BYTES + 1)
        facts = typed.parse_facts(raw, compiler)
        if _progress_route(context, facts):
            manifest = _progress_review(context, facts, raw, identity)
            body = canonical(manifest)
            candidate = dict(target_epoch=facts['expected']['target_epoch'],
                             manifest_sha256=_sha256(body), warnings=[])
            rows = {'candidate-manifest.json': body, 'progress-facts.json': raw}
        else:
            typed, _, _, _, candidate, _, _ = _typed_prepare(context, facts_path, selection=selection, raw=raw)
            rows = dict(candidate['files'])
            rows.update({'receipt.predicted': candidate['receipt'], 'candidate-manifest.json': candidate['manifest_bytes'],
                         'native-STATE.md': candidate['native_views']['STATE'],
                         'native-ROADMAP.md': candidate['native_views']['ROADMAP']})
        for name, raw in sorted(rows.items()):
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
            with os.fdopen(os.open(output / name, flags, 0o644), 'wb') as stream:
                stream.write(raw)
        pinned.verify()
    return {'schema': 'implementaudit.typed-pair-preparation.v1', 'status': 'PREPARED',
            'target_epoch': candidate['target_epoch'], 'manifest_sha256': candidate['manifest_sha256'],
            'warnings': candidate['warnings'], 'authority_ceiling': 'NO_CURRENTNESS_AUTHORITY'}


def _typed_pending_resume_block(context):
    prefix = 'refs/implementaudit/typed-pair-publications/' + context['controller'] + '/'
    for ref in git(context['repo'], 'for-each-ref', '--format=%(refname)', prefix).decode().split():
        epoch = ref.rsplit('/', 1)[-1]
        if EPOCH.fullmatch(epoch) and read_ref(context['repo'], receipt_ref(context, epoch)) is not None:
            continue
        claim = _typed_intent_claim(context, read_ref(context['repo'], ref))
        if claim is None or claim == context['claim_id']:  # a superseded claim's intent is historical
            raise RotationError('typed publication pending; legacy resume refused: ' + ref)


@_scoped_git
def resume_legacy_continuity_v1(context, boundary, epoch):
    """Own the original v2 receipt effect under the shared publication lease.

    The public shell must never fall back to an unlocked receipt writer after
    this process exits. Legacy roots keep their original wire/epoch grammar;
    selected compiler admission is not required for this legacy operation.
    """
    if boundary not in BOUNDARIES:
        raise RotationError('legacy resume requires one original boundary')
    epoch = canonical_epoch(epoch)
    with rotation_lease(context):
        _typed_pending_resume_block(context)
        observed = authorities(context)
        if (observed['controller'] != context['controller_oid']
                or observed['pointer'] is not None or observed['marker'] is not None):
            raise RotationError('legacy resume custody changed or migration authority is present')
        invalidation = invalidation_record(context, observed['invalidation'])
        if invalidation is not None and invalidation['boundary'] != boundary:
            raise RotationError('legacy resume boundary differs from current invalidation')
        root = context['run_root']
        paths = [root / name for name in ('STATE.md', 'ROADMAP.md', '.claimed', '.controller')]
        paths.append(Path(__file__).absolute().with_name('canonical_typed_pair.py'))
        with RetainedInputs(paths) as held:
            state, roadmap = (held.items[index][0].read() for index in (0, 1))
            head = _git_text(context['repo'], 'rev-parse', 'HEAD')
            tree = _git_text(context['repo'], 'rev-parse', head + '^{tree}')
            # Reuse the existing byte-faithful implementation of the shell's
            # last-match-wins AWK grammar; no compiler selection or migration.
            # On Windows the sed and awk of Git Bash, which check the receipt,
            # drop a carriage return. Elsewhere they keep it, and so does this.
            seen = state.replace(b'\r\n', b'\n') if os.name == 'nt' else state
            action = _load_typed_pair_module().awk_next_action(seen, epoch, boundary, head, tree)
            if action is None:
                raise RotationError('legacy resume epoch/next-action evidence is incomplete')
            if _current_fields(state,legacy=True)('Next action') != action:
                raise RotationError('legacy receipt differs from live Next action')
            _require_live_epoch(seen, epoch, boundary, head, tree)
            def invalid_action(message):
                raise RotationError('legacy receipt requires a concrete live Next action')
            check_action(action, 'Next action', invalid_action)
            field(action, 'legacy exact next action')
            row = ['implementaudit.continuity-receipt.v2', context['controller'],
                   context['controller_oid'], context['claim_id'], head, tree,
                   _sha256(state), _sha256(roadmap),
                   observed['invalidation'] or 'none', boundary, epoch, action]
            raw = ('\t'.join(row) + '\n').encode('utf-8')
            ref = receipt_ref(context, epoch)
            _superseding_action(context)
            _dg18_unheld_effect_v1(context)
            oid = write_blob(context, raw)
            guards = {context[name + '_ref']: observed[name]
                      for name in ('controller', 'pointer', 'marker', 'invalidation')}
            guards['HEAD'] = head
            update_refs(context, {ref: (oid, None)}, guards, observation=held)
            return {'receipt_token': ref + '@' + oid}


def _write_canonical(result):
    sys.stdout.buffer.write(canonical(result) + b'\n')
    return 0


def _typed_pair_main(args):
    parser = argparse.ArgumentParser(prog='claim-run.sh --' + {
        'typed-prepare': 'prepare-typed-pair', 'typed-publish': 'publish-typed-pair'}[args.command])
    if args.command == 'typed-prepare' and args.arguments[:1] == ['--check-native']:
        parser.add_argument('--check-native', required=True)
        options = parser.parse_args(args.arguments)
        typed = _load_typed_pair_module()
        raw = read_regular(Path(options.check_native).absolute() / 'STATE.md', max_bytes=1024 * 1024)
        return _write_canonical(typed.check_native(raw))
    parser.add_argument('--facts', required=True)
    parser.add_argument('--output' if args.command == 'typed-prepare' else '--expected-candidate', required=True)
    options = parser.parse_args(args.arguments)
    context = discover(args.controller)
    result = (prepare_typed_pair_v1(context, options.facts, options.output) if args.command == 'typed-prepare'
              else publish_typed_pair_v1(context, options.facts, options.expected_candidate))
    return _write_canonical(result)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("require", "verify", "progress-check", "resume", "invalidate", "read", "read-role", "pre-pointer-guards", "resolve", "resolve-retained-predecessor",
                                           "resolve-resume", "read-resume", "rotate", "recover",
                                           "c02-prepare", "c02-append", "c02-apply",
                                           "initialization-prepare", "initialization-inspect", "initialization-activate",
                                           "typed-prepare", "typed-publish"))
    parser.add_argument("controller")
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    if args.command.startswith('initialization-'):
        if args.command == 'initialization-prepare':
            if len(args.arguments) != 2:
                raise RotationError('initialization preparation requires expected claim and exact run root')
            token = prepare_controller_initialization(args.controller, *args.arguments)
            print('claim-run.sh: initialization pending; token=' + token + '; no currentness authority', file=sys.stderr)
            return 0
        initialization = argparse.ArgumentParser(prog='claim-run.sh --' + args.command)
        initialization.add_argument('--run-root', required=True)
        if args.command == 'initialization-activate':
            initialization.add_argument('--expected-initialization', required=True)
        options = initialization.parse_args(args.arguments)
        result = (activate_controller_initialization(args.controller, options.run_root, options.expected_initialization)
                  if args.command == 'initialization-activate' else
                  inspect_controller_initialization(args.controller, options.run_root))
        return _write_canonical(result)
    if args.command in ("typed-prepare", "typed-publish"):
        return _typed_pair_main(args)
    context = discover(args.controller)
    if args.command == "progress-check":
        if len(args.arguments) != 1:
            raise RotationError("expected one progress receipt")
        receipt = read_receipt(context, args.arguments[0])
        if (receipt.get("boundary") != "ordinary-progress"
                or authorities(context) != dict(controller=context['controller_oid'], pointer=None,
                                                marker=None, invalidation=receipt['invalidation_oid'])):
            raise RotationError("ordinary progress was superseded")
        return 0
    if args.command == "resolve-retained-predecessor":
        reader = argparse.ArgumentParser(prog="claim-run.sh --resolve-retained-continuity-predecessor")
        reader.add_argument("--receipt", required=True)
        reader.add_argument("--expected-current", required=True)
        options = reader.parse_args(args.arguments)
        result = resolve_retained_predecessor_v1(context, options.receipt, options.expected_current)
        return _write_canonical(result)
    if args.command in {"c02-prepare", "c02-append", "c02-apply"}:
        correction = argparse.ArgumentParser(prog="claim-run.sh " + {
            "c02-prepare": "--prepare-c02-correction", "c02-append": "--append-c02-correction",
            "c02-apply": "--apply-c02-correction"}[args.command])
        if args.command == "c02-apply":
            correction.add_argument("--correction-record", required=True)
            options = correction.parse_args(args.arguments)
            result = run_c02_correction_v1(context, options.correction_record)
        else:
            correction.add_argument("--expected-invalidation", required=True)
            correction.add_argument("--decision", required=True)
            options = correction.parse_args(args.arguments)
            # Caller bytes are a bounded proposal, never a source locator or grant.
            # The fixed existing-owner resolver supplies and CAS-fences both.
            decision = decode_json(read_regular(Path(options.decision).absolute(), max_bytes=65536))
            prepared = prepare_c02_correction_v1(context, options.expected_invalidation, decision)
            result = (publish_c02_correction_v1(context, prepared)
                      if args.command == "c02-append" else prepared)
        return _write_canonical(result)
    if args.command in ("read-resume", "read-role"):
        resume = args.command == "read-resume"
        reader = argparse.ArgumentParser(prog="claim-run.sh " + ("--read-resume-state" if resume else "--read-canonical-state"))
        reader.add_argument("--role", required=True, choices=("STATE", "ROADMAP"))
        reader.add_argument("--expected-pointer", required=resume)
        if resume:
            reader.add_argument("--expected-invalidation", required=True)
        reader.add_argument("--model-view", action="store_true")
        options = reader.parse_args(args.arguments)
        if resume:
            raw = read_resume_component(context, options.role, options.expected_pointer,
                                        options.expected_invalidation, model_view=options.model_view)
        else:
            raw = read_component(context, options.role, options.expected_pointer, model_view=options.model_view)
        sys.stdout.buffer.write(raw)
        return 0
    no_args = {
        "resolve-resume": (resolve_resume_generation, "resume evidence resolution does not accept additional arguments"),
        "pre-pointer-guards": (resolve_pre_pointer_guards, "pre-pointer read does not accept extra arguments"),
        "resolve": (resolve_generation, "resolve does not accept additional arguments"),
        "recover": (recover_rotation_v1, "recover does not accept additional arguments"),
    }
    if args.command in no_args:
        function, message = no_args[args.command]
        if args.arguments:
            raise RotationError(message)
        return _write_canonical(function(context))
    if args.command == "read":
        if len(args.arguments) != 3 or args.arguments[1] != "--expected-pointer":
            raise RotationError("read requires component and exact expected pointer")
        sys.stdout.buffer.write(read_component(context, args.arguments[0], args.arguments[2]))
        return 0
    if args.command == "rotate":
        rotation = argparse.ArgumentParser(prog="claim-run.sh --rotate-canonical-state")
        rotation.add_argument("--owner-map", required=True)
        rotation.add_argument("--tokenizer-encoding", help="exact offline cl100k_base encoding; requires tiktoken 0.13.0")
        rotation.add_argument("--native-input", action="store_true",
                              help="require the admitted existing-owner native input lease; no caller observations")
        rotation.add_argument("--archive-profile", choices=("pointer-v2", "group-v1"),
                              help="keyed source archive choice; compact sources require group-v1")
        rotation.add_argument("--successor-output-profile", choices=("pooled-pair-v1",),
                              help="explicit versioned 131072-byte combined STATE/ROADMAP successor budget")
        options = rotation.parse_args(args.arguments)
        if options.native_input and not options.tokenizer_encoding:
            rotation.error("--native-input requires --tokenizer-encoding")
        helper = projection_helper()
        calibration = (_selected_or_contract(context, helper) if options.native_input
                       else helper.token_calibration_contract_v1() if options.tokenizer_encoding
                       else helper.calibration_contract_v1())
        result = run_canonical_rotation_v1(context, Path(options.owner_map), calibration,
                                         tokenizer_encoding=options.tokenizer_encoding, native_input=options.native_input,
                                         archive_profile=options.archive_profile,
                                         successor_output_profile=options.successor_output_profile)
        return _write_canonical(result)
    if args.command == "resume":
        _typed_pending_resume_block(context)
        if len(args.arguments) != 4:
            raise RotationError("native resume requires boundary, next epoch and both exact authority tokens")
        try:
            managed(context)
        except LegacyRoute:
            if any(args.arguments[2:]):
                raise RotationError('migrated resume tokens cannot route through legacy continuity')
            result = resume_legacy_continuity_v1(context, *args.arguments[:2])
        else:
            result = resume_native_generation_v1(context, *args.arguments)
        print(result['receipt_token'])
        return 0
    managed(context)
    if args.command == "invalidate":
        if len(args.arguments) != 2:
            raise RotationError("invalidation requires boundary and physical event")
        print(invalidate_current_generation_v1(context, *args.arguments))
        return 0
    result = require_current_generation_join_v1(context)
    if args.command == "verify" and args.arguments != [result['receipt_token']]:
        raise RotationError("receipt does not name the current generation")
    print(result['receipt_token'])
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except LegacyRoute:
        raise SystemExit(3)
    except (RuntimeError, OSError, UnicodeError, ValueError, KeyError, TypeError) as exc:
        print("claim-run.sh: " + str(exc), file=sys.stderr)
        raise SystemExit(1)
