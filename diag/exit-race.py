"""Throwaway. Repeats the timeout control and, at the moment its status read fails, records BOTH processes before any cleanup."""
import concurrent.futures as cf, json, os, runpy, subprocess, sys, time, unittest
from pathlib import Path
if sys.argv[2] == "one":
    g = runpy.run_path(sys.argv[1], run_name="probe"); case = g["FixtureConstructionControls"]("test_timeout_stops_constructor_and_pipe_holding_descendant"); G = type(case).test_timeout_stops_constructor_and_pipe_holding_descendant.__globals__
    real, start, seen, pids = Path.read_text, G["run_fixture_constructor"], [], []
    G["save_result"] = lambda *a: None
    def constructor(*a, **k):
        try: return start(*a, **k)
        except subprocess.TimeoutExpired as e: pids.extend(json.loads(e.output)["pids"]); raise
    def state(p):
        try:
            with open(f"/proc/{p}/status") as f: return next(l.split()[1] for l in f if l.startswith("State:"))
        except FileNotFoundError: return "absent"
        except ProcessLookupError: return "vanished-in-read"
    def read(path, *a, **k):
        try: return real(path, *a, **k)
        except ProcessLookupError:
            t = time.monotonic(); rows = [[state(p) for p in pids]]
            while time.monotonic() < t + 1 and any(x != "absent" for x in rows[-1]): time.sleep(.01); rows.append([state(p) for p in pids])
            seen.append(dict(at=pids.index(int(path.parts[2])), first=rows[0], last=rows[-1], seconds=round(time.monotonic() - t, 3))); raise
    G["run_fixture_constructor"] = constructor; Path.read_text = read
    r = unittest.TestResult(); case.run(r)
    out = "pass" if r.wasSuccessful() else (r.errors + r.failures)[0][1].strip().splitlines()[-1]
    print(json.dumps(dict(out=out, seen=seen))); sys.exit()
def one(_): return json.loads(subprocess.run([sys.executable, "-B", __file__, sys.argv[1], "one"], stdout=subprocess.PIPE, check=True).stdout)
with cf.ThreadPoolExecutor(24) as pool: rows = list(pool.map(one, range(int(sys.argv[2]))))
import collections
print("RACE", sys.argv[1], dict(collections.Counter(r["out"] for r in rows)))
hits = [h for r in rows for h in r["seen"]]
print("RACE reads that met a vanishing process:", len(hits), "| with a process still there one second later:", sum(any(x != "absent" for x in h["last"]) for h in hits), "| slowest", max([h["seconds"] for h in hits], default=0), "s")
for h in hits[:6]: print("RACE", h)
