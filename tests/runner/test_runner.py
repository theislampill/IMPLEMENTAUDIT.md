"""The runner goes red for a failing, a missing, an unlisted, an empty and an unending test, and counts what was left out."""
import pathlib, subprocess, sys, tempfile
RUN = pathlib.Path(__file__).resolve().parents[2] / 'scripts/run-tests.py'


def go(files, table, *args):
    with tempfile.TemporaryDirectory() as d:
        for n, x in files.items(): f = pathlib.Path(d, 'tests', n); f.parent.mkdir(parents=True, exist_ok=True); f.write_text(x, encoding='utf-8', newline='\n')
        pathlib.Path(d, 'tests/TESTS.tsv').write_text('\n'.join(table) + '\n', encoding='utf-8'); r = subprocess.run([sys.executable, '-X', 'utf8', str(RUN), '--root', d, *args], capture_output=True, text=True, encoding='utf-8'); return r.returncode, r.stdout + r.stderr


good = {'a.test.sh': 'echo fine\n', 'b.py': 'print("fine")\n', 'e/c.py': 'import sys\ndef c01_x(b): pass\ndef c02_y(b): pass\nassert sys.argv[2] in ("c01_x", "c02_y")\n', 'h.py': 'X = 1\n'}; good['b.py'] += '# loads h\n'; t = ['a.test.sh\trun', 'b.py\trun', 'e/c.py\tcases', 'h.py\tpart of b.py']
c, o = go(good, t); assert c == 0 and '4 of 4 pass' in o, o
for files, table, word in (
        ({**good, 'a.test.sh': 'exit 3\n'}, t, '1 fail'), ({**good, 'e/c.py': good['e/c.py'].replace('c02_y")', 'other")')}, t, 'FAIL e/c.py c02_y'),
        ({k: v for k, v in good.items() if k != 'b.py'}, t, 'b.py is in TESTS.tsv and not on disk'), ({**good, 'new.py': ''}, t, 'new.py is on disk and not in TESTS.tsv'),
        ({**good, 'e/c.py': 'pass\n'}, t, 'holds no case'), (good, t[:3] + ['h.py\tpart of a.test.sh'], 'does not name it'), (good, t[:3] + ['h.py\toff '], 'no way to run'), (good, t + [t[0]], 'twice'), ({**good, 'e/c.py': good['e/c.py'] + 'def c03_z(b, extra=1): pass\n'}, t, 'c03_z looks like a case')):
    c, o = go(files, table); assert c and word in o, (word, o)
c, o = go({**good, 'a.test.sh': 'sleep 30\n'}, t, '--timeout', '1', 'a.test'); assert c and 'no end within' in o, o
c, o = go({**good, 'a.test.sh': 'echo "SKIP no fifo here"\n'}, t[:3] + ['h.py\toff old store']); assert c == 0 and '1 parts skipped, 1 files off' in o and 'OFF h.py: old store' in o, o
c, o = go(good, t, 'nothing'); assert c and 'no test is called nothing' in o, o
c, o = go(good, t, 'a.test'); assert c == 0 and '1 of 1 pass' in o and '3 not chosen' in o, o
print('PASS the runner')
