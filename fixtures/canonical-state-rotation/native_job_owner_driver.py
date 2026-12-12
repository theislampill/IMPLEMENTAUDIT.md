#!/usr/bin/env python3
"""Test-only driver for native_job_owner_test.py; never product code.

Usage: native_job_owner_driver.py MODE WORKDIR [key=value ...]

Driver modes (run under scripts/native-job-owner.py):
  clean        report ready, wait for WORKDIR/go, exit 0
  grandchild   spawn a sleeping child, report, wait for go, exit 0 (child left)
  block        spawn a sleeping child, report, block forever in a pipe read
  fail_child   spawn a sleeping child, report, wait for go, exit 3 (child left)
  many         report, wait for go, run many short-lived children, exit 0
  breakaway    try CREATE_BREAKAWAY_FROM_JOB, report the outcome, wait for go, exit 0
  probe        scan own handle table for Job handles, SetEvent(canary=VALUE),
               report, wait for go, exit 0
  result_block write WORKDIR/RESULT.json (run_id=, operation_id=, a completed status and
               the owner binding read from the environment), report, block
  openv        read IMPLEMENTAUDIT_OWNER_OPERATION_V1 here and in a grandchild,
               report both readings, wait for go, exit 0
Helper modes (children / controls):
  sleep        sleep 300 s
  short        exit 0 at once
  setevent     SetEvent(canary=VALUE) and report into WORKDIR/setevent.json
  scan         scan own handle table for Job handles, report into WORKDIR/scan.json
  envprobe     report the operation variable and time.monotonic_ns() into WORKDIR/envprobe.json
  admitprobe   run scripts/native-owner-binding.py admission, report into WORKDIR/admitprobe.json
Driver mode admit: run the admission, report it in ready.json, wait for go, exit 0.

Every report is written as WORKDIR/<name>.json through a temporary file and
os.replace, so the test never reads a torn report.
"""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
import subprocess
import sys
import time

K32 = ctypes.WinDLL('kernel32', use_last_error=True)
K32.GetCurrentProcess.restype = wintypes.HANDLE
K32.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
K32.GetProcessTimes.restype = wintypes.BOOL
K32.QueryInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                          wintypes.DWORD, ctypes.c_void_p)
K32.QueryInformationJobObject.restype = wintypes.BOOL
K32.SetEvent.argtypes = (wintypes.HANDLE,)
K32.SetEvent.restype = wintypes.BOOL
K32.IsProcessInJob.argtypes = (wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL))
K32.IsProcessInJob.restype = wintypes.BOOL

CREATE_NO_WINDOW = 0x08000000
CREATE_BREAKAWAY_FROM_JOB = 0x01000000
GO_TIMEOUT_S = 60.0


def creation_of(handle):
    times = [wintypes.FILETIME() for _ in range(4)]
    if not K32.GetProcessTimes(wintypes.HANDLE(int(handle)), *[ctypes.byref(t) for t in times]):
        return None
    return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime


def in_any_job():
    value = wintypes.BOOL(0)
    if not K32.IsProcessInJob(K32.GetCurrentProcess(), None, ctypes.byref(value)):
        return None
    return bool(value.value)


def report(workdir, name, obj):
    final = os.path.join(workdir, name + '.json')
    tmp = final + '.%d.tmp' % os.getpid()
    with open(tmp, 'w', encoding='utf-8') as handle:
        json.dump(obj, handle, sort_keys=True)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, final)


def spawn_helper(mode, **extra):
    argv = [sys.executable, '-I', os.path.abspath(__file__), mode, '.']
    argv += ['%s=%s' % item for item in extra.items()]
    return subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)


def wait_go(workdir):
    path = os.path.join(workdir, 'go')
    end = time.monotonic() + GO_TIMEOUT_S
    while time.monotonic() < end:
        if os.path.exists(path):
            return
        time.sleep(0.01)
    os._exit(99)


def block_forever():
    read_end, write_end = os.pipe()
    while True:
        os.read(read_end, 1)  # never returns: this process holds the write end


def scan_job_handles():
    found = []
    # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION is exactly 48 bytes; any other
    # length fails with ERROR_BAD_LENGTH even on a real Job handle.
    buffer = ctypes.create_string_buffer(48)
    for value in range(4, 1 << 16, 4):
        if K32.QueryInformationJobObject(wintypes.HANDLE(value), 1, buffer, 48, None):
            found.append(value)
    return found


def admission():
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                        'scripts', 'native-owner-binding.py')
    spec = importlib.util.spec_from_file_location('native_owner_binding_probe', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    raw = os.environ.get(module.OPERATION_ENV)
    try:
        binding = module.admit_owner_operation_v1()
    except module.OwnerOperationRefused as exc:
        return {'ok': False, 'code': exc.code, 'raw': raw}
    return {'ok': True, 'code': None, 'binding': binding,
            'forwarded': module.forward_owner_operation_v1(binding), 'raw': raw}


def operation_reading():
    return {'raw': os.environ.get('IMPLEMENTAUDIT_OWNER_OPERATION_V1'),
            'monotonic_ns': time.monotonic_ns()}


def main(argv):
    mode, workdir = argv[1], argv[2]
    kv = dict(item.split('=', 1) for item in argv[3:])
    if mode == 'sleep':
        time.sleep(300)
        return 0
    if mode == 'short':
        return 0
    if mode == 'admitprobe':
        report(workdir, 'admitprobe', admission())
        return 0
    if mode == 'envprobe':
        report(workdir, 'envprobe', operation_reading())
        return 0
    if mode == 'setevent':
        ok = bool(K32.SetEvent(wintypes.HANDLE(int(kv['canary']))))
        report(workdir, 'setevent', {'setevent_returned': ok, 'error': ctypes.get_last_error()})
        return 0
    if mode == 'scan':
        report(workdir, 'scan', {'job_handles': scan_job_handles()})
        return 0

    me = {'pid': os.getpid(), 'creation': creation_of(K32.GetCurrentProcess()),
          'in_any_job': in_any_job(), 'children': [], 'mode': mode}
    keep = []
    if mode in ('grandchild', 'block', 'fail_child'):
        child = spawn_helper('sleep')
        keep.append(child)
        me['children'].append({'pid': child.pid, 'creation': creation_of(child._handle)})
    if mode == 'breakaway':
        try:
            child = subprocess.Popen([sys.executable, '-I', os.path.abspath(__file__), 'sleep', '.'],
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL,
                                     creationflags=CREATE_BREAKAWAY_FROM_JOB | CREATE_NO_WINDOW)
        except OSError as exc:
            me['breakaway'] = {'refused': True, 'winerror': getattr(exc, 'winerror', None)}
        else:
            keep.append(child)
            me['breakaway'] = {'refused': False, 'pid': child.pid,
                               'creation': creation_of(child._handle)}
    if mode == 'probe':
        me['job_handles'] = scan_job_handles()
        ok = bool(K32.SetEvent(wintypes.HANDLE(int(kv['canary']))))
        me['canary'] = {'setevent_returned': ok, 'error': ctypes.get_last_error()}
    if mode == 'admit':
        me['admit'] = admission()
    if mode == 'openv':
        child = subprocess.run([sys.executable, '-I', os.path.abspath(__file__), 'envprobe', workdir],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=60)
        with open(os.path.join(workdir, 'envprobe.json'), encoding='utf-8') as handle:
            grandchild = json.load(handle)
        me['operation_env'] = {'driver': operation_reading(), 'grandchild': grandchild,
                               'grandchild_rc': child.returncode}
    if mode == 'result_block':
        fd = os.open(os.path.join(workdir, 'RESULT.json'), os.O_WRONLY | os.O_CREAT | os.O_EXCL)
        raw = os.environ.get('IMPLEMENTAUDIT_OWNER_OPERATION_V1')  # the owner's canonical binding, as published
        os.write(fd, (json.dumps({'run_id': kv['run_id'], 'operation_id': kv['operation_id'],
                                  'status': kv.get('status', 'COMPLETED_ONE_BOUNDED_ENTRY'), 'unknown': [],
                                  'interrupted': False, 'operation': json.loads(raw) if raw else None,
                                  'operation_sha256': hashlib.sha256(raw.encode('ascii')).hexdigest() if raw else None,
                                  'driver_status': 'done'}, sort_keys=True) + '\n').encode())
        os.fsync(fd)
        os.close(fd)
    report(workdir, 'ready', me)
    if mode in ('block', 'result_block'):
        block_forever()
    wait_go(workdir)
    if mode == 'many':
        count = int(kv.get('count', '30'))
        done = 0
        while done < count:
            batch = [spawn_helper('short') for _ in range(min(10, count - done))]
            for child in batch:
                child.wait()
            done += len(batch)
        report(workdir, 'many', {'children_run': done})
    if mode == 'fail_child':
        os._exit(3)
    os._exit(0)  # leave any child behind: no wait, no cleanup


if __name__ == '__main__':
    sys.exit(main(sys.argv))
