from pathlib import Path
import datetime, hashlib, json, os, signal, subprocess, time

repo = Path('/home/agent/r0034-recovered/api-source')
root = Path('/workspace/scratch/34f8ffa007da/recovery-after-outage/api-publication')
python = '/workspace/scratch/87798bd8c04f/diagnostics/build-venv/bin/python'
environment = dict(os.environ)
environment['PATH'] = str(Path(python).parent) + ':' + environment['PATH']
environment['PYTHONDONTWRITEBYTECODE'] = '1'
environment['TMPDIR'] = '/home/agent/r0034-recovered/test-tmp'

def identity():
    return {key: subprocess.check_output(['git', *args], cwd=repo, text=True).strip()
            for key, args in [('commit', ['rev-parse', 'HEAD']), ('tree', ['rev-parse', 'HEAD^{tree}']),
                              ('status', ['status', '--porcelain'])]}

before = identity()
assert before == {'commit': '2ff3c94fe495a7ed2d399973f249eb06541c74be',
                  'tree': '01ac1ebb3c96f9cf4be177eda5db40c6368eab9d', 'status': ''}, before
argv = [python, '-I', '-B', 'scripts/package-contract.py', '--build', str(root / 'artifacts')]
record = {'argv': argv, 'before': before,
          'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
started = time.monotonic()
with (root / 'build.stdout').open('wb') as out, (root / 'build.stderr').open('wb') as err:
    process = subprocess.Popen(argv, cwd=repo, env=environment, stdout=out, stderr=err, start_new_session=True)
    record['pid'] = process.pid
    try:
        record['returncode'] = process.wait(timeout=900)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
        record.update(returncode=process.returncode, timeout=True)
record['seconds'] = round(time.monotonic() - started, 3)
record['after'] = identity()
record['source_unchanged'] = record['before'] == record['after']
for suffix in ('stdout', 'stderr'):
    data = (root / ('build.' + suffix)).read_bytes()
    record[suffix] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
(root / 'BUILD.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record), flush=True)
raise SystemExit(0 if record['returncode'] == 0 and record['source_unchanged'] else 1)
