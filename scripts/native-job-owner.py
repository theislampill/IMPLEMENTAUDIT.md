#!/usr/bin/env python3
"""Outside sole Job owner for the adopted Windows simple containment scope.

The owner creates ONE unnamed kill-on-job-close Job (no breakaway, no limits),
starts the driver atomically inside it, takes a creation-bound census of every
member it can see, forces the Job at the cutoff or when members remain after
the driver exits, and attests RETIRED only from kernel evidence. It writes
exactly one record, at --record, and nothing else anywhere. It never joins the
Job, never passes the Job handle to anything, never reads the driver's stdio.

Usage:
  native-job-owner.py --run-id ID --operation-id ID --record PATH --cutoff-ms N
                      [--grace-ms N] [--retire-wait-ms N]
                      [--stdin PATH] [--stdout PATH] [--stderr PATH] [--cwd DIR]
                      -- DRIVER_ARGV...

Exit codes:
  0   RETIRED attested, FORCED not requested            (record written)
  10  RETIRED attested after FORCED (cutoff/residual)   (record written)
  20  INCOMPLETE: retirement could not be attested      (record written)
  30  REFUSED: no driver was created. Argument, platform, record-path, cwd,
      stdio and Job-setup refusals write nothing. A CreateProcess failure
      writes a record (driver null, RETIRED.reasons ["SPAWN_FAILED"]).
  40  RECORD WRITE FAILED: the record could not be created or fully written
      and fsynced. A partial file may remain at --record; it is not deleted
      and the write is not retried. A record path that appeared after the
      pre-spawn check is never overwritten (O_EXCL) and also gives 40.
  1   internal error (Python traceback): no record; the Job handle closes with
      this process and the kernel kills the family, as when the owner is killed.

Operation binding: the driver (and every descendant that inherits its
environment) receives IMPLEMENTAUDIT_OWNER_OPERATION_V1, canonical JSON
  {schema: "implementaudit.native-owner-operation.v1", run_id, operation_id,
   owner_pid, started_monotonic_ns, deadline_monotonic_ns, cutoff_ms}
where the monotonic values are time.monotonic_ns() readings (system-wide on
Windows and Linux), so any descendant computes remaining time as
deadline_monotonic_ns - time.monotonic_ns(). It is the ORIGINAL whole-operation
deadline: descendants must never start a fresh allowance. Any inherited value
is replaced. The same object is the record's "operation" field. It also carries
owner_creation_filetime (this owner's own creation FILETIME) and
performance_profile (null unless --profile). scripts/native-owner-binding.py
admits the binding in a direct child of this exact owner process.

--profile windows-deterministic-canonical-operation-v1 requires --cutoff-ms
60000 exactly (refused before spawn otherwise) and adds "measured_operation":
  elapsed_ns          operation start -> RETIRED attestation instant, exact
                      nanoseconds on the owner's perf_counter clock. The start
                      is the perf_counter sample taken adjacent to the
                      published started_monotonic_ns, before Job creation.
  elapsed_ms          elapsed_ns // 1_000_000 (floor), for display only
  start_to_spawn_ns   operation start -> just before driver creation (same
                      clock), so the pre-spawn share is visible, not hidden
  within_time         elapsed_ns <= 60_000_000_000 (decided on nanoseconds)
  peak_job_memory_bytes, within_memory   aggregate Job committed memory
                      (PeakJobMemoryUsed, no baseline subtraction) <= 201326592
  driver_process_peak the driver process's OWN lifetime peak, read with
                      K32GetProcessMemoryInfo on the creation-bound driver
                      handle only after it signaled: {peak_working_set_bytes,
                      peak_pagefile_bytes, source, observed_after_exit, error};
                      both values null with the error (winerror, or
                      DRIVER_NOT_EXITED / NO_DRIVER / ZERO_READING) when no
                      reading exists. Never guessed, never baseline-subtracted.
  within_helper_memory  peak_working_set_bytes <= 67108864, null when unknown
  bounds              the adopted bounds above
These are measured predicates only: no Job memory limit is set, nothing is
enforced and containment is unchanged. No value from the monotonic clock is
ever subtracted from a perf_counter value. Without --profile, cutoff_ms is a
general lifetime value and measured_operation is null.

A console control event (Ctrl+C / Ctrl+Break) is treated as "cutoff now":
FORCED reason CUTOFF with trigger INTERRUPT. If the owner is killed outright,
the kernel retires the family and no record exists: that is the adopted
behaviour and nothing here tries to compensate for it.

FORCED is an action/status record (what was requested, when, accounting
before, whether TerminateJobObject returned success). It is never an outcome.
RETIRED is attested only when spawning is closed (Job terminated, or the driver
exited and accounting reached zero), ActiveProcesses == 0, the Job PID list is
empty, and every held creation-bound handle is signaled within the bound.
Accounting reaches zero 5-29 ms before handles signal on the reference host,
so for members the owner holds a handle to, the handles are waited for, not
inferred. Members the owner never held a handle to (short-lived ones that
exited between polls, ones it could not open, ones past the member cap) are
NOT waited for: for them RETIRED rests on Job accounting and the PID list
alone, which can reach zero up to that lag before their process objects
signal. RETIRED.evidence.unheld_members states how many such members there
were (TotalProcesses - handles held; null when accounting is unavailable).
The join does not gate on it. RETIRED covers Job members only: processes
started outside the Job through brokers (services, WMI, COM, Task Scheduler)
are not members and are not covered.

A driver found not in the Job at creation is terminated (TerminateProcess on
the driver, then TerminateJobObject); that action is recorded in FORCED
(reason DRIVER_NOT_IN_JOB; terminate_returned is TerminateJobObject's result,
RETIRED.evidence.driver_terminate_process_returned the TerminateProcess
result) and RETIRED stays INCOMPLETE with reason DRIVER_NOT_IN_JOB.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import signal
import sys
import time

SCHEMA = "implementaudit.native-job-owner"
SCHEMA_VERSION = 1

EXIT_RETIRED = 0
EXIT_RETIRED_FORCED = 10
EXIT_INCOMPLETE = 20
EXIT_REFUSED = 30
EXIT_RECORD_WRITE_FAILED = 40

DEFAULT_GRACE_MS = 250
DEFAULT_RETIRE_WAIT_MS = 5000
DEFAULT_PID_LIST_CAPACITY = 64
POLL_MS = 20
MAX_PID_LIST_CAPACITY = 1 << 16
MAX_GROW_ATTEMPTS = 8
MAX_MEMBERS = 8192
MAX_CENSUS_ERRORS = 256
JOB_TERMINATE_EXIT_CODE = 0xDEAD

KILL_ON_JOB_CLOSE = 0x2000
BREAKAWAY_OK = 0x800
SILENT_BREAKAWAY_OK = 0x1000
ERROR_MORE_DATA = 234
STILL_ACTIVE = 259

FORCED_RESIDUAL = "RESIDUAL_MEMBERS_AFTER_DRIVER_EXIT"
FORCED_CUTOFF = "CUTOFF"
FORCED_DRIVER_NOT_IN_JOB = "DRIVER_NOT_IN_JOB"
OPERATION_ENV = "IMPLEMENTAUDIT_OWNER_OPERATION_V1"
OPERATION_SCHEMA = "implementaudit.native-owner-operation.v1"
# Optional measured performance profile. It changes NOTHING about containment (no Job limit is set):
# it requires --cutoff-ms 60000 and adds measured predicates against the adopted bounds to the record.
PROFILE_CANONICAL_OPERATION = "windows-deterministic-canonical-operation-v1"
PROFILE_BOUNDS = {PROFILE_CANONICAL_OPERATION: {"time_ms": 60000, "memory_bytes": 201326592,
                                                "helper_peak_working_set_bytes": 67108864}}
DRIVER_PEAK_SOURCE = "GetProcessMemoryInfo"
# Monotonic clock for every *_mono_ns field: QueryPerformanceCounter based. On the
# reference host time.monotonic_ns() ticks at ~15.6 ms, too coarse for the grace
# window and the 5-29 ms accounting-to-handle lag.
MONO_NS = time.perf_counter_ns


class Refusal(Exception):
    """Refused before any driver was created."""


class Member:
    """One Job member, bound to its creation time by the handle the owner holds."""
    __slots__ = ("pid", "handle", "creation", "image")

    def __init__(self, pid, handle, creation, image):
        self.pid, self.handle, self.creation, self.image = pid, handle, creation, image


# ------------------------------------------------------------------ kernel32
class Win32Api:
    """The only place that touches kernel32. Unit tests substitute a fake."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes as W

        self.C, self.W = ctypes, W
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        H, SIZE_T = W.HANDLE, ctypes.c_size_t
        self.SIZE_T = SIZE_T

        def fn(name, res, *args):
            f = getattr(k32, name)
            f.restype, f.argtypes = res, args
            return f

        class BASIC_LIMIT(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong),
                        ("PerJobUserTimeLimit", ctypes.c_longlong), ("LimitFlags", W.DWORD),
                        ("MinimumWorkingSetSize", SIZE_T), ("MaximumWorkingSetSize", SIZE_T),
                        ("ActiveProcessLimit", W.DWORD), ("Affinity", SIZE_T),
                        ("PriorityClass", W.DWORD), ("SchedulingClass", W.DWORD)]

        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [(n, ctypes.c_ulonglong) for n in
                        ("ReadOp", "WriteOp", "OtherOp", "ReadBytes", "WriteBytes", "OtherBytes")]

        class EXT_LIMIT(ctypes.Structure):
            _fields_ = [("Basic", BASIC_LIMIT), ("Io", IO_COUNTERS),
                        ("ProcessMemoryLimit", SIZE_T), ("JobMemoryLimit", SIZE_T),
                        ("PeakProcessMemoryUsed", SIZE_T), ("PeakJobMemoryUsed", SIZE_T)]

        class BASIC_ACCT(ctypes.Structure):
            _fields_ = [("TotalUserTime", ctypes.c_longlong), ("TotalKernelTime", ctypes.c_longlong),
                        ("ThisPeriodTotalUserTime", ctypes.c_longlong),
                        ("ThisPeriodTotalKernelTime", ctypes.c_longlong),
                        ("TotalPageFaultCount", W.DWORD), ("TotalProcesses", W.DWORD),
                        ("ActiveProcesses", W.DWORD), ("TotalTerminatedProcesses", W.DWORD)]

        class STARTUPINFOW(ctypes.Structure):
            _fields_ = [("cb", W.DWORD), ("lpReserved", W.LPWSTR), ("lpDesktop", W.LPWSTR),
                        ("lpTitle", W.LPWSTR), ("dwX", W.DWORD), ("dwY", W.DWORD),
                        ("dwXSize", W.DWORD), ("dwYSize", W.DWORD), ("dwXCountChars", W.DWORD),
                        ("dwYCountChars", W.DWORD), ("dwFillAttribute", W.DWORD),
                        ("dwFlags", W.DWORD), ("wShowWindow", W.WORD), ("cbReserved2", W.WORD),
                        ("lpReserved2", ctypes.c_void_p), ("hStdInput", H), ("hStdOutput", H),
                        ("hStdError", H)]

        class STARTUPINFOEXW(ctypes.Structure):
            _fields_ = [("StartupInfo", STARTUPINFOW), ("lpAttributeList", ctypes.c_void_p)]

        class PROCESS_INFORMATION(ctypes.Structure):
            _fields_ = [("hProcess", H), ("hThread", H), ("dwProcessId", W.DWORD),
                        ("dwThreadId", W.DWORD)]

        class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
            _fields_ = [("cb", W.DWORD), ("PageFaultCount", W.DWORD),
                        ("PeakWorkingSetSize", SIZE_T), ("WorkingSetSize", SIZE_T),
                        ("QuotaPeakPagedPoolUsage", SIZE_T), ("QuotaPagedPoolUsage", SIZE_T),
                        ("QuotaPeakNonPagedPoolUsage", SIZE_T), ("QuotaNonPagedPoolUsage", SIZE_T),
                        ("PagefileUsage", SIZE_T), ("PeakPagefileUsage", SIZE_T),
                        ("PrivateUsage", SIZE_T)]

        self.PROCESS_MEMORY_COUNTERS_EX = PROCESS_MEMORY_COUNTERS_EX
        self.EXT_LIMIT, self.BASIC_ACCT = EXT_LIMIT, BASIC_ACCT
        self.STARTUPINFOEXW, self.PROCESS_INFORMATION = STARTUPINFOEXW, PROCESS_INFORMATION
        P = ctypes.POINTER
        self.CreateJobObjectW = fn("CreateJobObjectW", H, ctypes.c_void_p, W.LPCWSTR)
        self.SetInformationJobObject = fn("SetInformationJobObject", W.BOOL, H, ctypes.c_int,
                                          ctypes.c_void_p, W.DWORD)
        self.QueryInformationJobObject = fn("QueryInformationJobObject", W.BOOL, H, ctypes.c_int,
                                            ctypes.c_void_p, W.DWORD, ctypes.c_void_p)
        self.TerminateJobObject = fn("TerminateJobObject", W.BOOL, H, W.UINT)
        self.IsProcessInJob = fn("IsProcessInJob", W.BOOL, H, H, P(W.BOOL))
        self.OpenProcess = fn("OpenProcess", H, W.DWORD, W.BOOL, W.DWORD)
        self.WaitForSingleObject = fn("WaitForSingleObject", W.DWORD, H, W.DWORD)
        self.TerminateProcess = fn("TerminateProcess", W.BOOL, H, W.UINT)
        self.GetExitCodeProcess = fn("GetExitCodeProcess", W.BOOL, H, P(W.DWORD))
        self.CloseHandle = fn("CloseHandle", W.BOOL, H)
        self.GetCurrentProcess = fn("GetCurrentProcess", H)
        self.GetProcessTimes = fn("GetProcessTimes", W.BOOL, H, *([P(W.FILETIME)] * 4))
        self.K32GetProcessMemoryInfo = fn("K32GetProcessMemoryInfo", W.BOOL, H, ctypes.c_void_p, W.DWORD)
        self.QueryFullProcessImageNameW = fn("QueryFullProcessImageNameW", W.BOOL, H, W.DWORD,
                                             W.LPWSTR, P(W.DWORD))
        self.InitializeProcThreadAttributeList = fn("InitializeProcThreadAttributeList", W.BOOL,
                                                    ctypes.c_void_p, W.DWORD, W.DWORD, P(SIZE_T))
        self.UpdateProcThreadAttribute = fn("UpdateProcThreadAttribute", W.BOOL, ctypes.c_void_p,
                                            W.DWORD, SIZE_T, ctypes.c_void_p, SIZE_T,
                                            ctypes.c_void_p, ctypes.c_void_p)
        self.DeleteProcThreadAttributeList = fn("DeleteProcThreadAttributeList", None,
                                                ctypes.c_void_p)
        self.CreateProcessW = fn("CreateProcessW", W.BOOL, W.LPCWSTR, W.LPWSTR, ctypes.c_void_p,
                                 ctypes.c_void_p, W.BOOL, W.DWORD, ctypes.c_void_p, W.LPCWSTR,
                                 ctypes.c_void_p, P(PROCESS_INFORMATION))

    def err(self):
        return self.C.get_last_error()

    # -- Job
    def create_job(self):
        """Unnamed, non-inheritable (NULL security attributes), KILL_ON_JOB_CLOSE only."""
        job = self.CreateJobObjectW(None, None)
        if not job:
            raise Refusal("CreateJobObjectW failed (%d)" % self.err())
        info = self.EXT_LIMIT()
        info.Basic.LimitFlags = KILL_ON_JOB_CLOSE
        if not self.SetInformationJobObject(job, 9, self.C.byref(info), self.C.sizeof(info)):
            error = self.err()
            self.CloseHandle(job)
            raise Refusal("SetInformationJobObject failed (%d)" % error)
        return job

    def job_limits(self, job):
        info = self.EXT_LIMIT()
        if not self.QueryInformationJobObject(job, 9, self.C.byref(info), self.C.sizeof(info), None):
            return None
        return {"limit_flags": int(info.Basic.LimitFlags),
                "peak_job_memory_bytes": int(info.PeakJobMemoryUsed)}

    def accounting(self, job):
        acct = self.BASIC_ACCT()
        if not self.QueryInformationJobObject(job, 1, self.C.byref(acct), self.C.sizeof(acct), None):
            return {"error": self.err()}
        return {"active": int(acct.ActiveProcesses), "total": int(acct.TotalProcesses),
                "terminated": int(acct.TotalTerminatedProcesses)}

    def query_pids(self, job, capacity):
        """('ok', pids) | ('more', assigned) | ('error', winerror)."""
        C, W = self.C, self.W

        class PID_LIST(C.Structure):
            _fields_ = [("Assigned", W.DWORD), ("InList", W.DWORD), ("Ids", self.SIZE_T * capacity)]

        buf = PID_LIST()
        if not self.QueryInformationJobObject(job, 3, C.byref(buf), C.sizeof(buf), None):
            error = self.err()
            if error == ERROR_MORE_DATA:
                return ("more", int(buf.Assigned))
            return ("error", error)
        if buf.Assigned > buf.InList:
            return ("more", int(buf.Assigned))
        return ("ok", [int(buf.Ids[i]) for i in range(buf.InList)])

    def terminate_job(self, job, code):
        ok = bool(self.TerminateJobObject(job, code))
        return ok, (None if ok else self.err())

    def in_job(self, process, job):
        value = self.W.BOOL(0)
        if not self.IsProcessInJob(process, job, self.C.byref(value)):
            return None
        return bool(value.value)

    # -- processes
    def creation(self, handle):
        times = [self.W.FILETIME() for _ in range(4)]
        if not self.GetProcessTimes(handle, *[self.C.byref(t) for t in times]):
            return None
        return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime

    def process_memory(self, handle):
        """('ok', {peak_working_set_bytes, peak_pagefile_bytes}) | ('error', winerror)."""
        counters = self.PROCESS_MEMORY_COUNTERS_EX()
        counters.cb = self.C.sizeof(counters)
        if not self.K32GetProcessMemoryInfo(handle, self.C.byref(counters), counters.cb):
            return ("error", self.err())
        return ("ok", {"peak_working_set_bytes": int(counters.PeakWorkingSetSize),
                       "peak_pagefile_bytes": int(counters.PeakPagefileUsage)})

    def image(self, handle):
        buf = self.C.create_unicode_buffer(32768)
        size = self.W.DWORD(32768)
        if not self.QueryFullProcessImageNameW(handle, 0, buf, self.C.byref(size)):
            return None
        return os.path.basename(buf.value)

    def open_member(self, job, pid):
        """('ok', Member) | ('not_member', None) | ('error', winerror)."""
        handle = self.OpenProcess(0x00100000 | 0x1000, False, pid)  # SYNCHRONIZE | QUERY_LIMITED
        if not handle:
            return ("error", self.err())
        if self.in_job(handle, job) is not True:  # PID reused outside the Job between list and open
            self.CloseHandle(handle)
            return ("not_member", None)
        return ("ok", Member(pid=pid, handle=handle, creation=self.creation(handle),
                             image=self.image(handle)))

    def wait(self, handle, ms):
        return self.WaitForSingleObject(handle, max(0, int(ms))) == 0

    def exit_code(self, handle):
        code = self.W.DWORD(0)
        if not self.GetExitCodeProcess(handle, self.C.byref(code)):
            return None
        if code.value == STILL_ACTIVE and not self.wait(handle, 0):
            return None
        return int(code.value)

    def terminate_process(self, handle, code):
        return bool(self.TerminateProcess(handle, code))

    def spawn(self, argv, job, stdio, cwd, environment):
        """CreateProcessW in the Job atomically (JOB_LIST), inheriting exactly the
        stdio handles (HANDLE_LIST), with the given environment mapping.
        Returns (handle, pid) or raises OSError."""
        import subprocess
        C = self.C
        cmd = C.create_unicode_buffer(subprocess.list2cmdline(argv))
        block = "".join("%s=%s\0" % (k, environment[k])
                        for k in sorted(environment, key=str.upper)) + "\0"
        env_buf = C.create_unicode_buffer(block, len(block))
        six = self.STARTUPINFOEXW()
        six.StartupInfo.cb = C.sizeof(six)
        six.StartupInfo.dwFlags = 0x100  # STARTF_USESTDHANDLES
        six.StartupInfo.hStdInput, six.StartupInfo.hStdOutput, six.StartupInfo.hStdError = stdio
        unique = sorted(set(int(h) for h in stdio))
        size = self.SIZE_T(0)
        self.InitializeProcThreadAttributeList(None, 2, 0, C.byref(size))
        attrs = C.create_string_buffer(size.value)
        if not self.InitializeProcThreadAttributeList(attrs, 2, 0, C.byref(size)):
            raise OSError(self.err(), "InitializeProcThreadAttributeList")
        try:
            handles = (self.W.HANDLE * len(unique))(*unique)
            if not self.UpdateProcThreadAttribute(attrs, 0, 0x00020002, C.byref(handles),
                                                  C.sizeof(handles), None, None):
                raise OSError(self.err(), "PROC_THREAD_ATTRIBUTE_HANDLE_LIST")
            jobs = (self.W.HANDLE * 1)(job)
            if not self.UpdateProcThreadAttribute(attrs, 0, 0x0002000D, C.byref(jobs),
                                                  C.sizeof(jobs), None, None):
                raise OSError(self.err(), "PROC_THREAD_ATTRIBUTE_JOB_LIST")
            six.lpAttributeList = C.cast(attrs, C.c_void_p)
            info = self.PROCESS_INFORMATION()
            # CREATE_NO_WINDOW | EXTENDED_STARTUPINFO_PRESENT | CREATE_UNICODE_ENVIRONMENT
            flags = 0x08000000 | 0x00080000 | 0x00000400
            if not self.CreateProcessW(None, cmd, None, None, True, flags, env_buf, cwd,
                                       C.byref(six), C.byref(info)):
                raise OSError(self.err(), "CreateProcessW")
        finally:
            self.DeleteProcThreadAttributeList(attrs)
        self.CloseHandle(info.hThread)
        return info.hProcess, int(info.dwProcessId)


# ------------------------------------------------------------------ census
def query_pid_list(api, job, capacity):
    """Query the Job PID list, growing the buffer on overflow.
    Returns (kind, value, capacity, overflows): ('ok', pids) or ('error', detail)."""
    overflows = 0
    for _ in range(MAX_GROW_ATTEMPTS):
        kind, value = api.query_pids(job, capacity)
        if kind == "ok":
            return "ok", sorted(value), capacity, overflows
        if kind != "more":
            return "error", {"kind": "PID_LIST_QUERY_FAILED", "winerror": value}, capacity, overflows
        overflows += 1
        capacity = min(MAX_PID_LIST_CAPACITY, max(capacity * 2, int(value) + 16))
    return "error", {"kind": "PID_LIST_OVERFLOW_UNRESOLVED", "winerror": ERROR_MORE_DATA}, \
        capacity, overflows


class Census:
    """Creation-bound census of Job members. A failed query never erases
    earlier observations; the last valid live observation is kept apart from
    the terminal query made at attestation."""

    def __init__(self, api, job=None, initial_capacity=DEFAULT_PID_LIST_CAPACITY,
                 clock=MONO_NS):
        self.api, self.job, self.clock = api, job, clock
        self.capacity = max(1, int(initial_capacity))
        self.members = []
        self.by_pid = {}  # pid -> Member; a held handle pins the PID, so no reuse while held
        self.unopened = {}
        self.errors = []
        self.errors_dropped = 0
        self.polls = 0
        self.overflows = 0
        self.last_valid_live = None

    def error(self, entry):
        entry = dict(entry, mono_ns=self.clock())
        if len(self.errors) < MAX_CENSUS_ERRORS:
            self.errors.append(entry)
        else:
            self.errors_dropped += 1

    def add(self, member):
        self.members.append(member)
        self.by_pid[member.pid] = member
        if member.pid in self.unopened:
            self.unopened[member.pid]["opened_later"] = True

    def poll(self, live=True):
        self.polls += 1
        kind, value, self.capacity, overflows = query_pid_list(self.api, self.job, self.capacity)
        self.overflows += overflows
        if kind != "ok":
            self.error(value)
            return False
        if live:
            self.last_valid_live = {"pids": list(value), "mono_ns": self.clock(),
                                    "wall_ns": time.time_ns()}
        for pid in value:
            if pid in self.by_pid:
                continue
            if len(self.members) >= MAX_MEMBERS:
                self.error({"kind": "MEMBER_CAP_REACHED", "pid": pid})
                continue
            status, result = self.api.open_member(self.job, pid)
            if status == "ok":
                self.add(result)
                continue
            entry = self.unopened.setdefault(pid, {"pid": pid, "error": None, "attempts": 0,
                                                   "opened_later": False})
            entry["attempts"] += 1
            entry["error"] = "NOT_MEMBER_AT_OPEN" if status == "not_member" else result
        return True


# ------------------------------------------------------------------ attestation
def unheld_members(total_processes, handles_held):
    """Job members the owner never held a handle to: TotalProcesses - handles held; None if accounting failed."""
    if type(total_processes) is not int:
        return None
    return max(0, total_processes - handles_held)


def attest(api, job, members, spawn_closed_by, bound_ms, clock=MONO_NS):
    """Decide RETIRED from kernel evidence. Held handles are waited for first
    (bounded), then the terminal accounting and PID-list queries are made."""
    start = clock()
    deadline = start + int(bound_ms) * 1_000_000
    unsignaled = []
    for member in members:
        remaining_ms = max(0, math.ceil((deadline - clock()) / 1_000_000))
        if not api.wait(member.handle, remaining_ms):
            unsignaled.append({"pid": member.pid, "creation": member.creation})
    handle_wait_ms = (clock() - start) // 1_000_000
    accounting = api.accounting(job)
    while accounting.get("active") not in (0, None) and clock() < deadline:
        time.sleep(0.005)
        accounting = api.accounting(job)
    kind, pids, _, _ = query_pid_list(api, job, DEFAULT_PID_LIST_CAPACITY)
    reasons = []
    if spawn_closed_by is None:
        reasons.append("SPAWN_NOT_CLOSED")
    if "error" in accounting:
        reasons.append("ACCOUNTING_UNAVAILABLE")
    elif accounting.get("active") != 0:
        reasons.append("ACTIVE_PROCESSES_NONZERO")
    if kind != "ok":
        reasons.append("PID_LIST_UNAVAILABLE")
    elif pids:
        reasons.append("PID_LIST_NONEMPTY")
    if unsignaled:
        reasons.append("HELD_HANDLES_UNSIGNALED_AT_BOUND")
    total = accounting.get("total")
    return {
        "attested": not reasons,
        "status": "RETIRED" if not reasons else "INCOMPLETE",
        "reasons": reasons,
        "evidence": {
            "spawn_closed_by": spawn_closed_by,
            "accounting": accounting,
            "pid_list": pids if kind == "ok" else None,
            "pid_list_error": None if kind == "ok" else pids,
            "handles_waited": len(members),
            # Members never held (never waited for): their retirement rests on accounting + PID list only.
            "unheld_members": unheld_members(total, len(members)),
            "unsignaled_handles": unsignaled,
            "handle_wait_ms": int(handle_wait_ms),
            "bound_ms": int(bound_ms),
        },
    }


def driver_process_peak(api, handle):
    """The driver's own lifetime peak, read only after its creation-bound handle signaled. Never guessed."""
    peak = {"peak_working_set_bytes": None, "peak_pagefile_bytes": None, "source": DRIVER_PEAK_SOURCE,
            "observed_after_exit": False, "error": None}
    if handle is None:
        peak["error"] = "NO_DRIVER"
        return peak
    if not api.wait(handle, 0):
        peak["error"] = "DRIVER_NOT_EXITED"
        return peak
    peak["observed_after_exit"] = True
    status, value = api.process_memory(handle)
    if status != "ok":
        peak["error"] = value
    elif not all(type(value[k]) is int and value[k] > 0
                 for k in ("peak_working_set_bytes", "peak_pagefile_bytes")):
        peak["error"] = "ZERO_READING"
    else:
        peak.update(value)
    return peak


def measured_operation(profile, start_mono, spawn_mono, attested_mono, peak_job, driver_peak):
    """Measured predicates on one clock (perf_counter): start_mono is the operation-start sample.

    within_time is decided on exact nanoseconds; elapsed_ms is floor(elapsed_ns / 1e6), display only."""
    bounds = dict(PROFILE_BOUNDS[profile])
    elapsed_ns = attested_mono - start_mono
    working_set = driver_peak["peak_working_set_bytes"]
    return {
        "elapsed_ns": elapsed_ns, "elapsed_ms": elapsed_ns // 1_000_000,
        "start_to_spawn_ns": None if spawn_mono is None else spawn_mono - start_mono,
        "peak_job_memory_bytes": peak_job, "bounds": bounds,
        "within_time": elapsed_ns <= bounds["time_ms"] * 1_000_000,
        "within_memory": peak_job is not None and peak_job <= bounds["memory_bytes"],
        "driver_process_peak": driver_peak,
        "within_helper_memory": None if working_set is None
        else working_set <= bounds["helper_peak_working_set_bytes"]}


# ------------------------------------------------------------------ record
def encode_record(record):
    return (json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                       allow_nan=False) + "\n").encode("ascii")


def write_record(path, data):
    """O_EXCL create, full write, fsync. Never deletes, never retries."""
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o644)
    except OSError as exc:
        print("native-job-owner: record not created at %s: %s" % (path, exc), file=sys.stderr)
        return False
    ok = True
    try:
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            view = view[written:]
        os.fsync(fd)
    except OSError as exc:
        ok = False
        print("native-job-owner: record write failed at %s (a partial file may remain): %s"
              % (path, exc), file=sys.stderr)
    finally:
        try:
            os.close(fd)
        except OSError as exc:
            ok = False
            print("native-job-owner: record close failed at %s: %s" % (path, exc), file=sys.stderr)
    return ok


# ------------------------------------------------------------------ CLI
class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refusal(message)


def _int(minimum):
    def parse(text):
        value = int(text, 10)
        if value < minimum:
            raise ValueError(text)
        return value
    parse.__name__ = "integer>=%d" % minimum
    return parse


def parse_args(argv):
    if "--" not in argv:
        raise Refusal("missing '--' before the driver argv")
    split = argv.index("--")
    own, driver = argv[:split], argv[split + 1:]
    if not driver or not driver[0]:
        raise Refusal("empty driver argv")
    parser = _Parser(prog="native-job-owner.py", add_help=False)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--operation-id", required=True)
    parser.add_argument("--record", required=True)
    parser.add_argument("--cutoff-ms", required=True, type=_int(1))
    parser.add_argument("--grace-ms", type=_int(0), default=DEFAULT_GRACE_MS)
    parser.add_argument("--retire-wait-ms", type=_int(1), default=DEFAULT_RETIRE_WAIT_MS)
    parser.add_argument("--stdin", default=os.devnull)
    parser.add_argument("--stdout", default=os.devnull)
    parser.add_argument("--stderr", default=os.devnull)
    parser.add_argument("--cwd", default=None)
    parser.add_argument("--profile", default=None)
    # internal test hook: initial Job PID-list buffer capacity
    parser.add_argument("--x-pid-list-initial-capacity", type=_int(1),
                        default=DEFAULT_PID_LIST_CAPACITY, help=argparse.SUPPRESS)
    opts = parser.parse_args(own)
    if not opts.run_id or not opts.operation_id:
        raise Refusal("run id and operation id must be non-empty")
    if opts.profile is not None:
        if opts.profile not in PROFILE_BOUNDS:
            raise Refusal("unknown --profile %r" % opts.profile)
        if opts.cutoff_ms != PROFILE_BOUNDS[opts.profile]["time_ms"]:
            raise Refusal("--profile %s requires --cutoff-ms %d exactly"
                          % (opts.profile, PROFILE_BOUNDS[opts.profile]["time_ms"]))
    opts.driver = driver
    return opts


INTERRUPTED = []


def _on_console_event(signum, frame):
    INTERRUPTED.append(signum)


def _open_stdio(opts):
    """Open the driver's stdio. Returns (fds, handles). Raises Refusal."""
    import msvcrt
    binary = getattr(os, "O_BINARY", 0)
    fds = []
    try:
        fds.append(os.open(opts.stdin, os.O_RDONLY | binary))
        out_flags = os.O_WRONLY | os.O_APPEND | binary
        create = lambda p: 0 if os.path.normcase(p) == os.path.normcase(os.devnull) else os.O_CREAT
        fds.append(os.open(opts.stdout, out_flags | create(opts.stdout), 0o644))
        if os.path.normcase(os.path.abspath(opts.stderr)) == os.path.normcase(os.path.abspath(opts.stdout)):
            fds.append(fds[1])
        else:
            fds.append(os.open(opts.stderr, out_flags | create(opts.stderr), 0o644))
    except OSError as exc:
        for fd in set(fds):
            os.close(fd)
        raise Refusal("cannot open driver stdio: %s" % exc)
    handles = []
    for fd in fds:
        handle = msvcrt.get_osfhandle(fd)
        os.set_handle_inheritable(handle, True)  # inherited only through HANDLE_LIST
        handles.append(handle)
    return fds, handles


def operation_binding(opts, started_monotonic_ns, owner_creation_filetime):
    return {"schema": OPERATION_SCHEMA, "run_id": opts.run_id, "operation_id": opts.operation_id,
            "owner_pid": os.getpid(), "owner_creation_filetime": owner_creation_filetime,
            "performance_profile": opts.profile, "started_monotonic_ns": started_monotonic_ns,
            "deadline_monotonic_ns": started_monotonic_ns + opts.cutoff_ms * 1_000_000,
            "cutoff_ms": opts.cutoff_ms}


def driver_environment(operation):
    environment = {k: v for k, v in os.environ.items() if k.upper() != OPERATION_ENV}
    environment[OPERATION_ENV] = json.dumps(operation, sort_keys=True, separators=(",", ":"),
                                            ensure_ascii=True)
    return environment


def run(opts, api):
    start_wall, start_mono, published_mono = time.time_ns(), MONO_NS(), time.monotonic_ns()
    deadline = start_mono + opts.cutoff_ms * 1_000_000
    operation = operation_binding(opts, published_mono, api.creation(api.GetCurrentProcess()))
    record_path = os.path.abspath(opts.record)
    if os.path.lexists(record_path):
        raise Refusal("record path already exists: %s" % record_path)
    if not os.path.isdir(os.path.dirname(record_path)):
        raise Refusal("record directory does not exist: %s" % os.path.dirname(record_path))
    if opts.cwd is not None and not os.path.isdir(opts.cwd):
        raise Refusal("cwd is not a directory: %s" % opts.cwd)

    job = api.create_job()
    owner_in_job = api.in_job(api.GetCurrentProcess(), job)
    if owner_in_job is not False:
        raise Refusal("owner membership in its own Job is not provably false")
    limits = api.job_limits(job) or {"limit_flags": None, "peak_job_memory_bytes": None}
    flags = limits["limit_flags"] or 0
    if flags != KILL_ON_JOB_CLOSE:
        raise Refusal("Job limit flags read back as %r" % limits["limit_flags"])
    fds, stdio = _open_stdio(opts)

    record = {
        "schema": SCHEMA, "schema_version": SCHEMA_VERSION,
        "run_id": opts.run_id, "operation_id": opts.operation_id,
        "owner": {"pid": os.getpid(), "in_job": owner_in_job},
        "job": {"named": False, "kill_on_job_close": bool(flags & KILL_ON_JOB_CLOSE),
                "breakaway_ok": bool(flags & BREAKAWAY_OK),
                "silent_breakaway_ok": bool(flags & SILENT_BREAKAWAY_OK),
                "limit_flags": limits["limit_flags"]},
        "driver": None, "spawn_error": None,
        "cutoff": {"cutoff_ms": opts.cutoff_ms, "grace_ms": opts.grace_ms,
                   "retire_wait_ms": opts.retire_wait_ms, "deadline_mono_ns": deadline},
        "timestamps": {"start_wall_ns": start_wall, "start_mono_ns": start_mono,
                       "driver_exit_wall_ns": None, "driver_exit_mono_ns": None,
                       "attested_wall_ns": None, "attested_mono_ns": None},
        "FORCED": None,
        "operation": operation,
        "measured_operation": None,
    }
    census = Census(api, job, opts.x_pid_list_initial_capacity)
    record["_spawn_mono"] = MONO_NS()  # just before driver creation; removed before the record is written
    try:
        hproc, pid = api.spawn(opts.driver, job, stdio, opts.cwd, driver_environment(operation))
    except OSError as exc:
        hproc = None
        record["spawn_error"] = {"winerror": int(exc.args[0]) if exc.args else None,
                                 "stage": exc.args[1] if len(exc.args) > 1 else None}
    finally:
        for fd in set(fds):
            os.close(fd)

    if hproc is None:
        acct = api.accounting(job)
        record["RETIRED"] = {"attested": False, "status": "INCOMPLETE", "reasons": ["SPAWN_FAILED"],
                             "evidence": {"spawn_closed_by": None, "accounting": acct,
                                          "unheld_members": unheld_members(acct.get("total"), 0)}}
        return finish(record, census, api, job, record_path, EXIT_REFUSED)

    driver = Member(pid=pid, handle=hproc, creation=api.creation(hproc), image=api.image(hproc))
    in_job = api.in_job(hproc, job)
    record["driver"] = {"pid": pid, "creation": driver.creation, "image": driver.image,
                        "in_job_at_create": in_job, "exit_code": None}
    census.add(driver)
    extra_reasons = []
    driver_terminated = None
    spawn_closed_by = None
    if in_job is not True:
        # The driver escaped the Job: end it directly, then the Job. Recorded as a FORCED action; never RETIRED.
        requested_mono = MONO_NS()
        forced = {"reason": FORCED_DRIVER_NOT_IN_JOB, "trigger": None,
                  "requested_wall_ns": time.time_ns(), "requested_mono_ns": requested_mono,
                  "offset_ms": (requested_mono - start_mono) // 1_000_000,
                  "accounting_before": api.accounting(job),
                  "exit_code_used": JOB_TERMINATE_EXIT_CODE}
        driver_terminated = api.terminate_process(hproc, JOB_TERMINATE_EXIT_CODE)
        ok, error = api.terminate_job(job, JOB_TERMINATE_EXIT_CODE)
        forced["terminate_returned"], forced["terminate_error"] = ok, error
        record["FORCED"] = forced
        spawn_closed_by = "TerminateJobObject" if ok else None
        extra_reasons.append(FORCED_DRIVER_NOT_IN_JOB)

    trigger = None
    driver_exited = False
    while not extra_reasons:
        if INTERRUPTED:
            trigger = "INTERRUPT"
            break
        now = MONO_NS()
        if now >= deadline:
            trigger = "DEADLINE"
            break
        try:
            if api.wait(hproc, min(POLL_MS, math.ceil((deadline - now) / 1_000_000))):
                driver_exited = True
                break
            census.poll()
        except KeyboardInterrupt:
            INTERRUPTED.append("KeyboardInterrupt")

    if driver_exited:
        record["timestamps"]["driver_exit_wall_ns"] = time.time_ns()
        record["timestamps"]["driver_exit_mono_ns"] = MONO_NS()
        census.poll()
        grace_end = min(MONO_NS() + opts.grace_ms * 1_000_000, deadline)
        while True:
            accounting = api.accounting(job)
            if accounting.get("active") == 0:
                spawn_closed_by = "DRIVER_EXIT_ACCOUNTING_ZERO"
                break
            if INTERRUPTED:
                trigger = "INTERRUPT"
                break
            if MONO_NS() >= grace_end:
                trigger = "DEADLINE" if MONO_NS() >= deadline else None
                break
            census.poll()
            time.sleep(0.01)

    if spawn_closed_by is None and not extra_reasons:
        census.poll()
        requested_mono = MONO_NS()
        forced = {"reason": FORCED_CUTOFF if trigger else FORCED_RESIDUAL, "trigger": trigger,
                  "requested_wall_ns": time.time_ns(), "requested_mono_ns": requested_mono,
                  "offset_ms": (requested_mono - start_mono) // 1_000_000,
                  "accounting_before": api.accounting(job),
                  "exit_code_used": JOB_TERMINATE_EXIT_CODE}
        ok, error = api.terminate_job(job, JOB_TERMINATE_EXIT_CODE)
        forced["terminate_returned"], forced["terminate_error"] = ok, error
        record["FORCED"] = forced
        if ok:
            spawn_closed_by = "TerminateJobObject"
        census.poll(live=False)  # hold handles on members still listed while dying

    retired = attest(api, job, census.members, spawn_closed_by, opts.retire_wait_ms)
    record["_attested_mono"] = MONO_NS()  # the RETIRED attestation instant
    if opts.profile is not None:
        record["_driver_peak"] = driver_process_peak(api, hproc)
    if extra_reasons:
        retired["reasons"] = extra_reasons + retired["reasons"]
        retired["attested"], retired["status"] = False, "INCOMPLETE"
        retired["evidence"]["driver_terminate_process_returned"] = driver_terminated
    record["RETIRED"] = retired
    record["driver"]["exit_code"] = api.exit_code(hproc)
    if not retired["attested"]:
        code = EXIT_INCOMPLETE
    else:
        code = EXIT_RETIRED_FORCED if record["FORCED"] else EXIT_RETIRED
    return finish(record, census, api, job, record_path, code)


def finish(record, census, api, job, record_path, code):
    record["timestamps"]["attested_wall_ns"] = time.time_ns()
    record["timestamps"]["attested_mono_ns"] = MONO_NS()
    record["members"] = [{"pid": m.pid, "creation": m.creation, "image": m.image,
                          "exit_code": api.exit_code(m.handle)} for m in census.members]
    record["unopened_members"] = sorted(census.unopened.values(), key=lambda e: e["pid"])
    accounting = record["RETIRED"]["evidence"].get("accounting") or {}
    total = accounting.get("total")
    record["census"] = {
        "polls": census.polls, "pid_list_capacity": census.capacity,
        "pid_list_overflows": census.overflows,
        "history_complete": total == len(census.members),
        "total_processes": total, "handles_held": len(census.members),
        "last_valid_live": census.last_valid_live, "errors_dropped": census.errors_dropped,
    }
    record["census_errors"] = census.errors
    limits = api.job_limits(job)
    record["peak_job_memory_bytes"] = limits["peak_job_memory_bytes"] if limits else None
    spawn_mono = record.pop("_spawn_mono", None)
    attested_mono = record.pop("_attested_mono", None) or record["timestamps"]["attested_mono_ns"]
    driver_peak = record.pop("_driver_peak", None)
    profile = record["operation"]["performance_profile"]
    if profile is not None:
        record["measured_operation"] = measured_operation(
            profile, record["timestamps"]["start_mono_ns"], spawn_mono, attested_mono,
            record["peak_job_memory_bytes"], driver_peak or driver_process_peak(api, None))
    if not write_record(record_path, encode_record(record)):
        return EXIT_RECORD_WRITE_FAILED
    return code


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if os.name != "nt":
        print("native-job-owner: refused: Windows only; nothing was started", file=sys.stderr)
        return EXIT_REFUSED
    try:
        opts = parse_args(argv)
        for name in ("SIGINT", "SIGBREAK"):
            signal.signal(getattr(signal, name), _on_console_event)
        return run(opts, Win32Api())
    except Refusal as exc:
        print("native-job-owner: refused before spawn: %s" % exc, file=sys.stderr)
        return EXIT_REFUSED


if __name__ == "__main__":
    sys.exit(main())
