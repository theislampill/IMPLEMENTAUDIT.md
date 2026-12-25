"""Run each named test of one file in its own fresh process, a few at a time.

The per-process memory bound needs one interpreter per test. It does not need
the processes to wait for each other: every test owns its temporary folder.
Output and results stay in name order, and every name is run and counted.
"""
from concurrent.futures import ThreadPoolExecutor
import os
import subprocess
import sys

# The hosted machine has four processors. One stays free, because some tests
# hold a second process to a ten second limit.
AT_ONCE = max(1, min(3, (os.cpu_count() or 1) - 1))


def failures(path, names, at_once=AT_ONCE):
    def run(name):
        return subprocess.run([sys.executable, "-B", str(path), name], stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    failed = []
    with ThreadPoolExecutor(at_once) as pool:
        for name, result in zip(names, pool.map(run, names), strict=True):
            for stream, data in ((sys.stdout, result.stdout), (sys.stderr, result.stderr)):
                stream.flush()
                stream.buffer.write(data)
                stream.buffer.flush()
            if result.returncode != 0:
                failed.append(name)
    return failed
