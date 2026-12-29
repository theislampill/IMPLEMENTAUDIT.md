#!/usr/bin/env python3
"""Run every test of this repository, each in its own process, several at once.

tests/TESTS.tsv names every .sh and .py file below tests/ and says how it runs:
  run            started here
  cases          started here, once for each `def cNN_name(b)` in it
  by <file>      started by that test
  part of <file> no test of its own, that file loads it
  off <reason>   not started, counted and named at the end
A file on disk that the table does not name is an error, and so is a line without its file.
A test says that it left something out with a line that begins with SKIP.

usage: python scripts/run-tests.py [--list] [--jobs N] [name ...]
"""
import argparse, concurrent.futures, os, pathlib, re, shutil, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parents[1]


def table(root):
    """[(file, how)], or every reason why table and disk do not agree."""
    rows, wrong = {}, []
    for n, line in enumerate((root / 'tests/TESTS.tsv').read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#'): continue
        name, _, how = line.partition('\t'); word, _, rest = how.partition(' ')
        if how not in ('run', 'cases') and not (how.startswith(('by ', 'part of ', 'off ')) and rest.strip()): wrong.append(f'TESTS.tsv line {n}: {how!r} is no way to run a test')
        if name in rows: wrong.append(f'TESTS.tsv line {n}: {name} stands there twice')
        rows[name] = how
    disk = {p.relative_to(root / 'tests').as_posix() for p in (root / 'tests').rglob('*') if p.suffix in ('.sh', '.py') and '__pycache__' not in p.parts}
    wrong += [f'{x} is on disk and not in TESTS.tsv' for x in sorted(disk - set(rows))] + [f'{x} is in TESTS.tsv and not on disk' for x in sorted(set(rows) - disk)]
    for name, how in rows.items():
        for lead in ('by ', 'part of '):
            if how.startswith(lead) and name in disk:
                by = how[len(lead):]
                if by not in disk: wrong.append(f'{name}: {by} is no test')
                elif not re.search(rf'(?<![\w-]){re.escape(pathlib.PurePosixPath(name).stem)}(?![\w-])', (root / 'tests' / by).read_text(encoding='utf-8', errors='replace')): wrong.append(f'{name}: {by} does not name it')
    return rows, wrong


def bash():
    """On Windows the bash of Git, never the one that starts Linux."""
    git = shutil.which('git') if os.name == 'nt' else None
    for p in [x / 'bin/bash.exe' for x in pathlib.Path(git).resolve().parents] if git else []:
        if p.is_file(): return str(p)
    return shutil.which('bash')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('names', nargs='*'); a.add_argument('--list', action='store_true'); a.add_argument('--jobs', type=int, default=min(14, os.cpu_count() or 4)); a.add_argument('--root', default=str(ROOT)); a.add_argument('--timeout', type=int, default=900); a = a.parse_args()
    root = pathlib.Path(a.root).resolve(); rows, wrong = table(root); jobs = []
    for name, how in rows.items():
        if how not in ('run', 'cases') or not (root / 'tests' / name).is_file(): continue
        cases = re.findall(r'(?m)^def (c\d+\w*)\(b\)', (root / 'tests' / name).read_text(encoding='utf-8')) if how == 'cases' else ['']
        if not cases: wrong.append(f'{name} holds no case')
        if how == 'cases': wrong += [f'{name}: {x} looks like a case, but nothing starts it. A case is written `def {x}(b):`' for x in re.findall(r'(?m)^[ \t]*(?:async +)?def (c\d+\w*)', (root / 'tests' / name).read_text(encoding='utf-8')) if x not in cases]
        jobs += [(name, c) for c in cases]
    unknown = [n for n in a.names if not any(n in f'{x} {c}' for x, c in jobs)]
    every = len(jobs)
    if a.names: jobs = [j for j in jobs if any(n in f'{j[0]} {j[1]}' for n in a.names)]
    for w in wrong + [f'no test is called {n}' for n in unknown]: print('WRONG', w)
    if a.list: [print(*j) for j in jobs]; return bool(wrong or unknown)
    t0 = time.time(); sh = bash()

    def go(job):
        name, case = job; f = root / 'tests' / name; t = time.time()
        with tempfile.TemporaryDirectory(prefix='ia-', ignore_cleanup_errors=True) as d:
            cmd = [sh, str(f)] if f.suffix == '.sh' else [sys.executable, '-X', 'utf8', '-B', str(f), *([d, case] if case else [])]
            if not cmd[0]: return job, 'FAIL', 'there is no bash', 0
            try: r = subprocess.run(cmd, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=a.timeout); out = r.stdout.decode('utf-8', 'replace'); ok = r.returncode == 0
            except subprocess.TimeoutExpired as e: out, ok = (e.stdout or b'').decode('utf-8', 'replace') + f'\nno end within {a.timeout} s', False
        return job, 'PASS' if ok else 'FAIL', out, time.time() - t

    bad = skipped = 0
    with concurrent.futures.ThreadPoolExecutor(max(1, a.jobs)) as pool:
        for (name, case), word, out, took in pool.map(go, jobs):
            left = re.findall(r'(?m)^(?:SKIP|.*: SKIP\b|.*\bskipped=[1-9]).*', out); skipped += len(left); bad += word == 'FAIL'; print(word, name, case, f'{took:.1f}s', flush=True)
            for x in left: print('    ' + x)
            if word == 'FAIL': print('    ' + '\n    '.join(out.strip().splitlines()[-25:]))
    off = [f'{n}: {h[4:]}' for n, h in rows.items() if h.startswith('off ')]
    for x in off: print('OFF', x)
    print(f'{len(jobs) - bad} of {len(jobs)} pass, {bad} fail, {skipped} parts skipped, {len(off)} files off, {every - len(jobs)} not chosen, {len(wrong)} errors in the table, {sys.platform}, {time.time() - t0:.0f} s')
    return bool(bad or wrong or unknown or not jobs)


if __name__ == '__main__': sys.exit(main())
