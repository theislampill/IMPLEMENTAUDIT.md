#!/usr/bin/env python3
"""Admission of the outside owner's operation binding by its DIRECT child.

scripts/native-job-owner.py publishes IMPLEMENTAUDIT_OWNER_OPERATION_V1 to the
driver it creates: canonical JSON
  {schema: "implementaudit.native-owner-operation.v1", run_id, operation_id,
   owner_pid, owner_creation_filetime, performance_profile,
   started_monotonic_ns, deadline_monotonic_ns, cutoff_ms}
admit_owner_operation_v1() returns the validated object or raises
OwnerOperationRefused(code). On Windows every check is required:
  - the variable is present, strictly parsed (no duplicate keys, no NaN), in
    exact canonical form, with exactly the schema's keys and types;
  - deadline_monotonic_ns - started_monotonic_ns == cutoff_ms * 1_000_000;
  - started_monotonic_ns <= time.monotonic_ns() < deadline_monotonic_ns;
  - this process is in a Job (IsProcessInJob with a NULL Job handle);
  - this process's PARENT has pid == owner_pid and creation FILETIME ==
    owner_creation_filetime and was created before this process, so an ambient
    value copied into an unrelated process tree does not validate.

What this proves, and what it does not:
  - It validates ASSOCIATION with the owner process (direct parenthood by the
    exact owner identity, plus membership of some Job). It does NOT prove
    possession of, or membership in, the owner's Job specifically: the driver
    holds no Job handle by design and cannot name that Job.
  - Only the owner's direct child (the driver) can do the parent check.
    Descendants deeper than the driver cannot; they must receive the binding
    from the validated driver through an explicit, controlled path
    (forward_owner_operation_v1 gives the exact string to pass), never by
    re-validating an ambient environment value themselves.
  - The deadline is the ORIGINAL whole-operation deadline. Forwarding never
    widens anything: it is the same object, byte for byte.

Refusal codes: OWNER_OPERATION_REQUIRES_WINDOWS, OWNER_OPERATION_ABSENT,
OWNER_OPERATION_NOT_CANONICAL, OWNER_OPERATION_SCHEMA,
OWNER_OPERATION_CUTOFF_INCONSISTENT, OWNER_OPERATION_NOT_STARTED,
OWNER_OPERATION_EXPIRED, OWNER_OPERATION_NOT_IN_JOB,
OWNER_OPERATION_PARENT_MISMATCH.
Stdlib only; loadable by path.
"""
from __future__ import annotations

import json
import os
import time

OPERATION_ENV = "IMPLEMENTAUDIT_OWNER_OPERATION_V1"
OPERATION_SCHEMA = "implementaudit.native-owner-operation.v1"
PROFILES = frozenset({"windows-deterministic-canonical-operation-v1"})
INT_KEYS = ("owner_pid", "started_monotonic_ns", "deadline_monotonic_ns", "cutoff_ms")
KEYS = frozenset({"schema", "run_id", "operation_id", "owner_creation_filetime", "performance_profile"}
                 | set(INT_KEYS))


class OwnerOperationRefused(Exception):
    def __init__(self, code, detail=None):
        super().__init__(code if detail is None else "%s: %s" % (code, detail))
        self.code, self.detail = code, detail


def _no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def _reject_constant(token):
    raise ValueError("non-finite number")


def canonical_v1(binding):
    return json.dumps(binding, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def _check_shape(value):
    if type(value) is not dict or set(value) != KEYS or value["schema"] != OPERATION_SCHEMA:
        raise OwnerOperationRefused("OWNER_OPERATION_SCHEMA")
    if (type(value["run_id"]) is not str or not value["run_id"]
            or type(value["operation_id"]) is not str or not value["operation_id"]
            or not all(type(value[k]) is int and value[k] >= 0 for k in INT_KEYS)
            or value["owner_pid"] == 0 or value["cutoff_ms"] == 0
            or type(value["owner_creation_filetime"]) is not int
            or not (value["performance_profile"] is None or value["performance_profile"] in PROFILES)):
        raise OwnerOperationRefused("OWNER_OPERATION_SCHEMA")
    if value["deadline_monotonic_ns"] - value["started_monotonic_ns"] != value["cutoff_ms"] * 1_000_000:
        raise OwnerOperationRefused("OWNER_OPERATION_CUTOFF_INCONSISTENT")


# ------------------------------------------------------------------ kernel reads (Windows)
def _kernel32():
    import ctypes
    from ctypes import wintypes as W
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = W.HANDLE
    k32.IsProcessInJob.argtypes = (W.HANDLE, W.HANDLE, ctypes.POINTER(W.BOOL))
    k32.IsProcessInJob.restype = W.BOOL
    k32.OpenProcess.argtypes = (W.DWORD, W.BOOL, W.DWORD)
    k32.OpenProcess.restype = W.HANDLE
    k32.GetProcessTimes.argtypes = (W.HANDLE,) + (ctypes.POINTER(W.FILETIME),) * 4
    k32.GetProcessTimes.restype = W.BOOL
    k32.CloseHandle.argtypes = (W.HANDLE,)
    k32.CreateToolhelp32Snapshot.argtypes = (W.DWORD, W.DWORD)
    k32.CreateToolhelp32Snapshot.restype = W.HANDLE
    return ctypes, W, k32


def in_job_v1():
    """True/False for this process's membership of ANY Job; None when it cannot be read."""
    ctypes, W, k32 = _kernel32()
    value = W.BOOL(0)
    if not k32.IsProcessInJob(k32.GetCurrentProcess(), None, ctypes.byref(value)):
        return None
    return bool(value.value)


def process_identity_v1(pid):
    """{'pid', 'creation_filetime'} of a live process, or None when it cannot be opened."""
    ctypes, W, k32 = _kernel32()
    handle = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        times = [W.FILETIME() for _ in range(4)]
        if not k32.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]):
            return None
        return {"pid": pid, "creation_filetime": (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime}
    finally:
        k32.CloseHandle(handle)


def _parent_pid(pid):
    ctypes, W, k32 = _kernel32()

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [("dwSize", W.DWORD), ("cntUsage", W.DWORD), ("th32ProcessID", W.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", W.DWORD),
                    ("cntThreads", W.DWORD), ("th32ParentProcessID", W.DWORD),
                    ("pcPriClassBase", W.LONG), ("dwFlags", W.DWORD), ("szExeFile", W.WCHAR * 260)]
    first, following = k32.Process32FirstW, k32.Process32NextW
    first.argtypes = following.argtypes = (W.HANDLE, ctypes.POINTER(PROCESSENTRY32W))
    first.restype = following.restype = W.BOOL
    snapshot = k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if not snapshot or snapshot == W.HANDLE(-1).value:
        return None
    try:
        row = PROCESSENTRY32W()
        row.dwSize = ctypes.sizeof(row)
        ok = first(snapshot, ctypes.byref(row))
        while ok:
            if row.th32ProcessID == pid:
                return int(row.th32ParentProcessID)
            ok = following(snapshot, ctypes.byref(row))
        return None
    finally:
        k32.CloseHandle(snapshot)


def parent_identity_v1():
    """Identity of this process's parent as recorded at creation; None if the parent is gone or unreadable."""
    parent = _parent_pid(os.getpid())
    return None if parent is None else process_identity_v1(parent)


# ------------------------------------------------------------------ admission
def admit_owner_operation_v1(environ=os.environ, now_ns=None, *, in_job=None, parent=None):
    """Validated binding dict, or OwnerOperationRefused. `in_job`/`parent` are injectable for tests only."""
    if os.name != "nt" and (in_job is None or parent is None):
        raise OwnerOperationRefused("OWNER_OPERATION_REQUIRES_WINDOWS")
    raw = environ.get(OPERATION_ENV)
    if raw is None:
        raise OwnerOperationRefused("OWNER_OPERATION_ABSENT")
    try:
        value = json.loads(raw, object_pairs_hook=_no_duplicates, parse_constant=_reject_constant)
        canonical = canonical_v1(value)
    except (TypeError, ValueError) as exc:
        raise OwnerOperationRefused("OWNER_OPERATION_NOT_CANONICAL", type(exc).__name__)
    if canonical != raw:
        raise OwnerOperationRefused("OWNER_OPERATION_NOT_CANONICAL")
    _check_shape(value)
    now = time.monotonic_ns() if now_ns is None else now_ns
    if now < value["started_monotonic_ns"]:
        raise OwnerOperationRefused("OWNER_OPERATION_NOT_STARTED")
    if now >= value["deadline_monotonic_ns"]:
        raise OwnerOperationRefused("OWNER_OPERATION_EXPIRED")
    if (in_job or in_job_v1)() is not True:
        raise OwnerOperationRefused("OWNER_OPERATION_NOT_IN_JOB")
    observed = (parent or parent_identity_v1)()
    me = process_identity_v1(os.getpid()) if os.name == "nt" else None
    if (observed is None or observed.get("pid") != value["owner_pid"]
            or observed.get("creation_filetime") != value["owner_creation_filetime"]
            or (me is not None and not observed["creation_filetime"] < me["creation_filetime"])):
        raise OwnerOperationRefused("OWNER_OPERATION_PARENT_MISMATCH")
    return value


def forward_owner_operation_v1(binding):
    """The exact canonical string of an already-admitted binding, for a caller to pass explicitly to a child."""
    try:
        _check_shape(binding)
        return canonical_v1(binding)
    except (TypeError, ValueError) as exc:
        raise OwnerOperationRefused("OWNER_OPERATION_SCHEMA", type(exc).__name__)


def remaining_seconds_v1(binding, now_ns=None):
    """Seconds left before the ORIGINAL owner deadline (never a fresh allowance); may be negative."""
    now = time.monotonic_ns() if now_ns is None else now_ns
    return (binding["deadline_monotonic_ns"] - now) / 1e9
