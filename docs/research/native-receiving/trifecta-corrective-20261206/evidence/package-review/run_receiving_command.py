#!/usr/bin/env python3
"""Retain exact command, exit, stdout and stderr for a bounded receiving step."""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

BASE = Path('/workspace/scratch/28f6f8f7c32b')
REPO = BASE / 'IMPLEMENTAUDIT.md'
OUT = BASE / 'evidence/package-review/logs'
OUT.mkdir(exist_ok=True)
label, *command = sys.argv[1:]
if not label.replace('-', '').replace('_', '').isalnum() or not command:
    raise SystemExit('safe label and explicit command required')
receipt_path = OUT / (label + '.json')
if receipt_path.exists():
    raise SystemExit('receipt exists; preserve prior attempts and choose a new label')
env = dict(os.environ)
env['PATH'] = str(BASE / 'build-env/bin') + os.pathsep + env['PATH']
env['PYTHONDONTWRITEBYTECODE'] = '1'
env['GIT_OPTIONAL_LOCKS'] = '0'
receipt = {'command': command, 'cwd': str(REPO),
           'environment_overrides': {'PATH_prefix': str(BASE / 'build-env/bin'),
                                     'PYTHONDONTWRITEBYTECODE': '1', 'GIT_OPTIONAL_LOCKS': '0'},
           'started_utc': datetime.now(timezone.utc).isoformat()}
start = time.monotonic()
try:
    result = subprocess.run(command, cwd=REPO, env=env, capture_output=True, timeout=60)
    stdout, stderr = result.stdout, result.stderr
    receipt.update({'exit_code': result.returncode, 'timeout': False})
except subprocess.TimeoutExpired as exc:
    stdout, stderr = exc.stdout or b'', exc.stderr or b''
    receipt.update({'exit_code': None, 'timeout': True})
receipt['elapsed_seconds'] = round(time.monotonic() - start, 6)
receipt['completed_utc'] = datetime.now(timezone.utc).isoformat()
for stream, data in [('stdout', stdout), ('stderr', stderr)]:
    path = OUT / (label + '.' + stream + '.log')
    path.write_bytes(data)
    receipt[stream + '_path'] = str(path)
receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
sys.stdout.flush()
sys.stdout.buffer.write(stdout)
sys.stderr.buffer.write(stderr)
sys.exit(0 if receipt['exit_code'] == 0 and not receipt['timeout'] else 1)
