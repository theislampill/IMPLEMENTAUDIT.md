#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

# 1. The live repo must pass.
bash scripts/check-validation-registry.sh

# 2. A test on disk missing from the canonical registry must fail.
mkdir -p "$tmp/drift/tests" "$tmp/drift/scripts" "$tmp/drift/.github/workflows"
printf '#!/usr/bin/env bash\ntrue\n' > "$tmp/drift/tests/covered.test.sh"
printf '#!/usr/bin/env bash\ntrue\n' > "$tmp/drift/tests/orphan.test.sh"
printf '#!/usr/bin/env bash\ntrue\n' > "$tmp/drift/tests/docs-portal.test.sh"
printf 'bash tests/covered.test.sh\nbash tests/docs-portal.test.sh\n' > "$tmp/drift/scripts/verify-package.sh"
printf 'run: bash scripts/verify-package.sh\n' > "$tmp/drift/.github/workflows/validate.yml"

if bash scripts/check-validation-registry.sh --repo-root "$tmp/drift" >/dev/null 2>&1; then
  printf 'validation-registry.test: expected orphan test to fail parity\n' >&2
  exit 1
fi

# 3. A require_file-only mention must not count as execution.
mkdir -p "$tmp/require-only/tests" "$tmp/require-only/scripts" "$tmp/require-only/.github/workflows"
printf '#!/usr/bin/env bash\ntrue\n' > "$tmp/require-only/tests/covered.test.sh"
printf '#!/usr/bin/env bash\ntrue\n' > "$tmp/require-only/tests/orphan.test.sh"
printf '#!/usr/bin/env bash\ntrue\n' > "$tmp/require-only/tests/docs-portal.test.sh"
printf 'bash tests/covered.test.sh\nbash tests/docs-portal.test.sh\nrequire_file tests/orphan.test.sh\n' > "$tmp/require-only/scripts/verify-package.sh"
printf 'run: bash scripts/verify-package.sh\n' > "$tmp/require-only/.github/workflows/validate.yml"

if bash scripts/check-validation-registry.sh --repo-root "$tmp/require-only" >/dev/null 2>&1; then
  printf 'validation-registry.test: expected require_file-only test mention to fail\n' >&2
  exit 1
fi

# 4. Complete package registry plus one canonical CI route must pass.
printf 'bash tests/covered.test.sh\nbash tests/orphan.test.sh\nbash tests/docs-portal.test.sh\n' > "$tmp/drift/scripts/verify-package.sh"
printf 'run: bash scripts/verify-package.sh\n' > "$tmp/drift/.github/workflows/validate.yml"
bash scripts/check-validation-registry.sh --repo-root "$tmp/drift"

# 5. CI-only direct coverage must not exempt a test from package-registry parity.
mkdir -p "$tmp/ci-only/tests" "$tmp/ci-only/scripts" "$tmp/ci-only/.github/workflows"
printf '#!/usr/bin/env bash\ntrue\n' > "$tmp/ci-only/tests/covered.test.sh"
printf '#!/usr/bin/env bash\ntrue\n' > "$tmp/ci-only/tests/docs-portal.test.sh"
printf 'bash tests/covered.test.sh\n' > "$tmp/ci-only/scripts/verify-package.sh"
printf 'run: bash tests/covered.test.sh\nrun: bash tests/docs-portal.test.sh\n' > "$tmp/ci-only/.github/workflows/validate.yml"

if bash scripts/check-validation-registry.sh --repo-root "$tmp/ci-only" >/dev/null 2>&1; then
  printf 'validation-registry.test: expected CI-only test to fail package parity\n' >&2
  exit 1
fi

# 6. CI must reach the canonical registry.
printf 'true\n' > "$tmp/drift/.github/workflows/validate.yml"
if bash scripts/check-validation-registry.sh --repo-root "$tmp/drift" >/dev/null 2>&1; then
  printf 'validation-registry.test: expected missing canonical CI route to fail\n' >&2
  exit 1
fi

# 7. A canonical route plus direct test duplication must fail.
printf 'run: bash scripts/verify-package.sh\nrun: bash tests/covered.test.sh\n' > "$tmp/drift/.github/workflows/validate.yml"
if bash scripts/check-validation-registry.sh --repo-root "$tmp/drift" >/dev/null 2>&1; then
  printf 'validation-registry.test: expected duplicate direct CI test route to fail\n' >&2
  exit 1
fi

# 8. A fixed system interpreter must not inherit a moving hosted image.
cat > "$tmp/drift/.github/workflows/validate.yml" <<'YAML'
jobs:
  package:
    runs-on: ubuntu-latest
    steps:
      - run: /usr/bin/python3.12 -I -S -B scripts/qualify-work-graph-c5-setup.py
      - run: bash scripts/verify-package.sh
YAML
if bash scripts/check-validation-registry.sh --repo-root "$tmp/drift" >/dev/null 2>&1; then
  printf 'validation-registry.test: floating image accepted for fixed Python 3.12 prerequisites\n' >&2
  exit 1
fi
sed 's/ubuntu-latest/ubuntu-24.04/' "$tmp/drift/.github/workflows/validate.yml" > "$tmp/fixed.yml"
cp "$tmp/fixed.yml" "$tmp/drift/.github/workflows/validate.yml"
bash scripts/check-validation-registry.sh --repo-root "$tmp/drift"
sed 's/ubuntu-24.04/ubuntu-26.04/' "$tmp/fixed.yml" > "$tmp/drift/.github/workflows/validate.yml"
if bash scripts/check-validation-registry.sh --repo-root "$tmp/drift" >/dev/null 2>&1; then
  printf 'validation-registry.test: incompatible image accepted for fixed Python 3.12 prerequisites\n' >&2
  exit 1
fi

# 9. LAW route controls use an explicitly synthetic envelope and disposable Git.
# They do not admit this host, execute selected real wrappers, provision, or gain
# native credit. The original eight scenarios above are retained byte-for-byte.
if command -v python3 >/dev/null 2>&1; then
  law_python=(python3)
else
  law_python=(python)
fi
"${law_python[@]}" -I -S -B - "$repo_root" "$tmp" <<'LAW_PY'
import os
import subprocess
import sys

program = r'''
import ast
import contextlib
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
from unittest import mock

ROOT = Path(sys.argv[1])
WORK = Path(sys.argv[2]) / "law-controls"
WORK.mkdir()
HELPER = ROOT / "scripts/qualify-law-source.py"
PYTHON = [sys.executable, "-I", "-S", "-B"]
CLEAN = dict(os.environ)
spec = importlib.util.spec_from_file_location("law_source_fixture", HELPER)
law = importlib.util.module_from_spec(spec)
spec.loader.exec_module(law)
checks = 0


def checked(condition, message):
    global checks
    if not condition:
        raise AssertionError(message)
    checks += 1


def refuses(call, message):
    try:
        call()
    except (law.Refusal, UnicodeError, FileNotFoundError, SystemExit):
        checked(True, message)
        return
    raise AssertionError(message)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], env=CLEAN, stderr=subprocess.PIPE)


def commit(repo):
    git(repo, "add", ".")
    git(repo, "-c", "user.name=LAW fixture", "-c", "user.email=law@example.invalid",
        "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")


def fixture_repo(name, bodies=None):
    repo = WORK / name
    (repo / "scripts").mkdir(parents=True)
    (repo / "tests").mkdir()
    lines = []
    for number in range(1, 92):
        relative = "tests/fixture-%03d.test.sh" % number
        body = (bodies or {}).get(number, "printf 'fixture-only\\n'\n")
        (repo / relative).write_text("#!/usr/bin/env bash\nset -euo pipefail\n" + body)
        lines.append("bash " + relative)
    (repo / law.REGISTRY).write_text("\n".join(lines) + "\n")
    owners = [law.HELPER, law.OBSERVER, law.CHECKER, law.SETUP,
              "tests/work-graph-continuity-cases.py", "requirements-release.txt",
              ".github/workflows/validate.yml", "scripts/check-validation-registry.sh"]
    for relative in owners:
        target = repo / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / relative).read_bytes())
    workflow = ROOT / ".github/workflows/qualify-law-source.yml"
    (repo / ".github/workflows/qualify-law-source.yml").write_bytes(
        workflow.read_bytes() if workflow.exists() else b"# synthetic source fixture only\n")
    (repo / ".gitignore").write_text("ignored-*\n__pycache__/\n")
    (repo / "tracked.txt").write_text("original\n")
    git(repo, "init", "-q")
    commit(repo)
    return repo


def selection(repo):
    raw = (repo / law.REGISTRY).read_bytes()
    return law._derive_selection(repo, git(repo, "rev-parse", "HEAD").decode().strip(),
                                 hashlib.sha256(raw).hexdigest(), ",".join(map(str, law.ORDINALS)))


# Each real refused name/prefix, including empty values, fails before effects.
poison = WORK / "poison.sh"
sentinel = WORK / "poison-executed"
poison.write_text("printf poison > '" + str(sentinel) + "'\n")
startup = WORK / "startup"
startup.mkdir()
(startup / "sitecustomize.py").write_text("open(" + repr(str(sentinel)) + ", 'w').write('startup')\n")
expected_prefixes = ("IMPLEMENTAUDIT_", "R0035_", "R0039_", "R36_", "SHELL_CUSTODY_",
                     "SHELL_OBSERVER_", "SHELL_BINDER_", "SHELL_CAPTURE_", "BASH_FUNC_",
                     "GIT_", "LD_", "DYLD_", "REPRO_", "C5_CASE_")
expected_names = ("PYTHON", "BASH_ENV", "ENV", "BASHOPTS", "SHELLOPTS", "CDPATH", "BASH_XTRACEFD",
                  "CODEX_SESSION_ID", "PLUGIN_ROOT", "PLUGIN_DATA", "GCONV_PATH", "PAGER",
                  "FIXTURE_CAPTURE_SENTINEL", "COLOREDLOGS_AUTO_INSTALL", "CODEX_THREAD_ID")
checked(law.FORBIDDEN_PREFIXES == expected_prefixes and law.FORBIDDEN_NAMES == expected_names,
        "reviewed admission policy changed")
names = list(expected_names) + [prefix + "ADVERSARIAL" for prefix in expected_prefixes]
names += ["PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONWARNINGS",
          "PYTHONDONTWRITEBYTECODE", "PYTHONNOUSERSITE", "BASH_FUNC_poison%%",
          "R0039_EXACT_USAGE_PROBE", "R0039_TOKENIZER_ENCODING", "R0039_OCCURRENCE_FRONTIER",
          "R0039_OCCURRENCE_INPUTS", "R0039_ISSUER_FIFO_CHILD", "R0039_CLAIM_RETAIN_ARTIFACTS",
          "R0039_CLAIM_EVIDENCE_DIR", "R0035_TRANSPORT_EVIDENCE", "R0035_TRANSPORT_TRACE",
          "R36_HELPER", "R36_SELF_STATUS", "R0035_ACTUAL_EFFECT_RECEIVING_EVIDENCE",
          "R0035_PENDING_EVIDENCE_ROOT", "R0039_C02_READER_EVIDENCE", "R0039_C02_TEST_TMPDIR",
          "SHELL_CUSTODY_WORK", "SHELL_CUSTODY_EVIDENCE", "SHELL_CUSTODY_SOURCE",
          "R0039_C02_READER_FROZEN_SCRIPTS"]
output = WORK / "platform-output"
output.touch()
for name in names:
    for value in ("", "LAW_POISON_VALUE_MUST_NOT_BE_PRINTED"):
        envelope = dict(CLEAN, GITHUB_OUTPUT=str(output), RUNNER_TEMP=str(WORK))
        envelope[name] = value
        if name in ("BASH_ENV", "ENV") and value:
            envelope[name] = str(poison)
        elif name == "PYTHONPATH" and value:
            envelope[name] = str(startup)
        elif name == "BASH_FUNC_poison%%" and value:
            envelope[name] = "() { . '" + str(poison) + "'; }"
        result = subprocess.run(PYTHON + [str(HELPER), "prepare"], env=envelope,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        checked(result.returncode == 2 and result.stdout == b"", "poison was admitted: " + name)
        checked(result.stderr == ("qualify-law-source: refused ambient names: " + name + "\n").encode(),
                "admission diagnostics must contain names only: " + name)
        checked(not sentinel.exists() and output.read_bytes() == b"", "admission produced effects")
        checked(not list(WORK.glob("law-source-*")), "admission allocated owned storage")

repo = fixture_repo("registry")
selected = selection(repo)
checked([row["ordinal"] for row in selected["rows"]] == list(law.ORDINALS), "ten ordered rows were not derived")
checked([row["argv"] for row in selected["rows"]] ==
        [["bash", "tests/fixture-%03d.test.sh" % number] for number in law.ORDINALS], "derived argv differs")
registry = repo / law.REGISTRY
original = registry.read_bytes()
head = selected["head"]
digest = selected["registry"]["sha256"]
ordinal_text = selected["ordinal_text"]
refuses(lambda: law._derive_selection(repo, head, "0" * 64, ordinal_text), "wrong registry digest accepted")
refuses(lambda: law._derive_selection(repo, "0" * 40, digest, ordinal_text), "wrong HEAD accepted")
for raw in ("", "0", "01", "20,20", "20,41,40,69,72,73,83,85,89,90", ordinal_text + ",91",
            "-1", "92", "20;true", ordinal_text + " "):
    with mock.patch.object(law, "_git", side_effect=AssertionError("invalid ordinal reached Git")):
        refuses(lambda: law._derive_selection(repo, head, digest, raw), "bad ordinals accepted")
bad_lines = ("bash tests/fixture-001.test.sh; touch SENTINEL", " bash tests/fixture-001.test.sh",
             "bash tests/../tests/fixture-001.test.sh", "bash tests//fixture-001.test.sh",
             "bash /tests/fixture-001.test.sh", "bash tests/fixture-001.test.sh --case other",
             "bash tests/fixture-002.test.sh", "sh tests/fixture-001.test.sh")
for bad in bad_lines:
    registry.write_bytes(original.replace(b"bash tests/fixture-001.test.sh", bad.encode(), 1))
    refuses(lambda: selection(repo), "registry grammar/path/duplicate accepted: " + bad)
registry.write_bytes(original + b"\xff")
refuses(lambda: selection(repo), "non-UTF-8 registry accepted")
registry.write_bytes(original)
wrapper = repo / "tests/fixture-020.test.sh"
wrapper_bytes = wrapper.read_bytes()
wrapper.unlink()
wrapper.symlink_to(repo / "tests/fixture-021.test.sh")
refuses(lambda: selection(repo), "symlink wrapper accepted")
wrapper.unlink()
wrapper.write_bytes(wrapper_bytes)
git(repo, "rm", "--cached", "--", "tests/fixture-020.test.sh")
refuses(lambda: selection(repo), "untracked wrapper accepted")
git(repo, "add", "tests/fixture-020.test.sh")
for args in (["arbitrary"], ["plan", "--command-file", "commands.json"],
             ["plan", "--head", head, "--registry-sha256", digest, "--ordinals", ordinal_text, "extra"],
             ["plan", "--head", head, "--head", head, "--registry-sha256", digest, "--ordinals", ordinal_text]):
    with mock.patch("sys.stderr"):
        refuses(lambda: law._arguments(args), "open operation/extra argv accepted")

# Inspect real registry derivation only, under the labelled synthetic envelope.
# No real selected wrapper or production host admission is attempted here.
actual = law._derive_selection(ROOT, git(ROOT, "rev-parse", "HEAD").decode().strip(),
                              hashlib.sha256((ROOT / law.REGISTRY).read_bytes()).hexdigest(), ordinal_text)
checked(len(actual["rows"]) == 10 and actual["population"] == 91, "actual selection inspection differs")
print("validation-registry.test: LAW synthetic admission/derivation ok (%d assertions)" % checks)


def envelope(name, bodies=None):
    repo = fixture_repo(name, bodies)
    selected = selection(repo)
    source, _raw = law._source_state(repo, selected)
    law._require_clean(source, selected)
    outside = WORK / (name + "-evidence")
    outside.mkdir()
    scratch = outside / "tmp"
    scratch.mkdir()
    return repo, selected, source, outside, scratch


real_resources = law._resources
def fixture_resources(repo, scratch):
    measured = real_resources(repo, scratch)
    measured["fixture_envelope"] = "SYNTHETIC_API_ADMISSION_ONLY_NO_HOST_QUALIFICATION"
    measured["actual_observed_apis"] = dict(measured["apis"])
    # These simple fixture bodies do not consume seals. The local interpreter
    # may omit seal constants; do not change production's actual refusal.
    measured["apis"] = {name: True for name in measured["apis"]}
    return measured


def sequence(fixture, resources=fixture_resources):
    repo, selected, source, outside, scratch = fixture
    qualification = outside / "qualification"
    qualification.mkdir()
    with mock.patch.object(law, "_resources", side_effect=resources):
        status = law._observe_sequence(repo, selected, source, qualification, scratch)
    return status, qualification


def no_completion(directory):
    for name in ("result.json", "chain.done", "closing", "closing-source.json",
                 "launch-intent.closed.md", "window-result.json", "qualification.done"):
        checked(not (directory / name).exists(), "premature completion: " + name)


class Sink:
    def __init__(self, base, mode, events=None, path=None):
        self.base, self.mode, self.events, self.path = base, mode, events, path
        self.raised = False

    def write(self, data):
        if self.mode == "write":
            self.base.write(data[:1])
            raise OSError("fixture write failure")
        return self.base.write(data[:13] if self.mode == "partial" else data)

    def flush(self):
        if self.mode == "flush":
            raise OSError("fixture flush failure")
        self.base.flush()
        if self.events is not None:
            self.events.append(("flush", str(self.path)))

    def close(self):
        self.base.close()
        if self.events is not None:
            self.events.append(("close", str(self.path)))
        if self.mode == "close" and not self.raised:
            self.raised = True
            raise OSError("fixture close failure")

    def fileno(self):
        return self.base.fileno()


# Independent byte oracles exercise real pipes and forced partial sink writes.
payload_out = bytes(range(256)) * 513
payload_err = b"\xff\x00stderr\xfe\n" * 791
command = PYTHON + ["-c", "import os; os.write(1, bytes(range(256))*513); os.write(2, b'\\xff\\x00stderr\\xfe\\n'*791)"]
real_sink = law._open_sink
with mock.patch.object(law, "_open_sink", side_effect=lambda path: Sink(real_sink(path), "partial")):
    captured = law._capture(command, ROOT, CLEAN, WORK / "partial-write")
for name, expected in (("stdout", payload_out), ("stderr", payload_err)):
    received = (WORK / "partial-write" / (name + ".bin")).read_bytes()
    checked(received == expected, "partial-write capture lost or decoded binary bytes")
    checked(captured["streams"][name]["bytes"] == len(expected) and
            captured["streams"][name]["sha256"] == hashlib.sha256(expected).hexdigest(), "independent stream receipt differs")
checked(captured["returncode"] == 0 and captured["primary_exit_observed"], "primary exit was not observed")

# Write/flush/close faults occur after real wrapper dispatch, not in setup.
for mode in ("write", "flush", "close"):
    fixture = envelope("sink-" + mode)
    def fault_sink(path, mode=mode):
        base = real_sink(path)
        return Sink(base, mode) if "/process/" in str(path) and path.name.startswith("stdout") else base
    with mock.patch.object(law, "_open_sink", side_effect=fault_sink):
        status, qualification = sequence(fixture)
    checked(status == 2, "sink fault was treated as ordinary wrapper failure")
    no_completion(qualification / "row-20")
    checked((qualification / "row-20/process/stdout.bin.partial").exists(),
            "failed capture was not reached/retained: " + (qualification / "aggregate.incomplete.json").read_text())
    checked(not (qualification / "row-40").exists() and not (qualification / "aggregate.done").exists(),
            "sink failure continued or completed aggregate")

fixture = envelope("read-failure")
real_popen, real_read = law.subprocess.Popen, law.os.read
active = set()
def reading_popen(argv, *args, **kwargs):
    process = real_popen(argv, *args, **kwargs)
    if argv == fixture[1]["rows"][0]["argv"]:
        active.update((process.stdout.fileno(), process.stderr.fileno()))
    return process
def failed_read(descriptor, size):
    if descriptor in active:
        raise OSError("fixture pipe read failure")
    return real_read(descriptor, size)
with mock.patch.object(law.subprocess, "Popen", side_effect=reading_popen), mock.patch.object(law.os, "read", side_effect=failed_read):
    status, qualification = sequence(fixture)
checked(status == 2 and not (qualification / "row-40").exists(), "read failure continued")
no_completion(qualification / "row-20")
print("validation-registry.test: LAW binary partial-write and sink/read faults ok (%d assertions)" % checks)


# Test-only subreaping owns the actual forked pipe holders, including after a
# deliberately interrupted driver. Production does not adopt descendants.
libc = ctypes.CDLL(None, use_errno=True)
checked(libc.prctl(36, 1, 0, 0, 0) == 0, "fixture subreaper setup failed")
child_program = r"""
import json, os, pathlib, sys, time
control = pathlib.Path(sys.argv[1]); mode = sys.argv[2]
os.write(1, b'primary\x00\xff\n'); os.write(2, b'error\x00\xfe\n')
pid = os.fork()
if pid:
    os._exit(7)
if mode == 'stdout-first': os.close(1)
if mode == 'stderr-first': os.close(2)
(control / 'descendant.partial').write_text(json.dumps({'pid': os.getpid()}))
(control / 'descendant.partial').rename(control / 'descendant.json')
deadline = time.monotonic() + 30
while not (control / 'release').exists():
    if time.monotonic() >= deadline: os._exit(98)
    time.sleep(0.01)
try:
    if mode != 'stdout-first': os.write(1, b'late\x00\xfd\n')
    if mode != 'stderr-first': os.write(2, b'later\x00\xfc\n')
except BrokenPipeError:
    pass
os._exit(0)
"""
driver_program = r"""
import importlib.util, json, os, pathlib, subprocess, sys, threading
helper, repo, outside, control = map(pathlib.Path, sys.argv[1:])
spec=importlib.util.spec_from_file_location('law_fixture_driver',helper)
law=importlib.util.module_from_spec(spec); spec.loader.exec_module(law)
head=law._git(repo,'rev-parse','HEAD').decode().strip()
selected=law._derive_selection(repo,head,law._sha((repo/law.REGISTRY).read_bytes()),','.join(map(str,law.ORDINALS)))
source,raw=law._source_state(repo,selected)
row=selected['rows'][0]
real_popen=law.subprocess.Popen; real_read=law.os.read; descriptors={}
def notify(name,data='observed'):
    (control/name).write_text(data)
def popen(argv,*args,**kwargs):
    process=real_popen(argv,*args,**kwargs)
    if argv == row['argv']:
        descriptors[process.stdout.fileno()]='stdout'
        descriptors[process.stderr.fileno()]='stderr'
        def exited(): notify('primary-exit',str(process.wait()))
        threading.Thread(target=exited,daemon=True).start()
    return process
def read(fd,size):
    data=real_read(fd,size)
    if fd in descriptors and data == b'': notify(descriptors[fd]+'-eof')
    return data
law.subprocess.Popen=popen; law.os.read=read
try:
    result=law._observe_row(repo,selected,source,row,outside/'row-20',outside/'tmp',law._resources(repo,outside/'tmp'))
except KeyboardInterrupt:
    notify('interrupted'); raise SystemExit(17)
else:
    notify('driver-done',json.dumps(result))
"""


def await_event(path, driver):
    deadline = time.monotonic() + 20
    while not path.exists():
        if driver.poll() is not None or time.monotonic() >= deadline:
            raise AssertionError("missing handshake: " + str(path))
        time.sleep(0.01)


def reap_owned(pid):
    deadline = time.monotonic() + 10
    while True:
        received, status = os.waitpid(pid, os.WNOHANG)
        if received:
            checked(os.waitstatus_to_exitcode(status) == 0, "owned fixture descendant failed")
            return
        if time.monotonic() >= deadline:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
            raise AssertionError("owned descendant did not finish after release")
        time.sleep(0.01)


for mode in ("both-open", "stdout-first", "stderr-first", "interrupted"):
    control = WORK / ("handshake-" + mode)
    control.mkdir()
    child_mode = "both-open" if mode == "interrupted" else mode
    fixture = envelope("pipes-" + mode, {20: "exec python3 -I -S -B tests/delayed.py '" + str(control) + "' " + child_mode + "\n"})
    repo, _selected, _source, outside, scratch = fixture
    (repo / "tests/delayed.py").write_text(child_program)
    commit(repo)
    driver = subprocess.Popen(PYTHON + ["-c", driver_program, str(HELPER), str(repo), str(outside), str(control)],
                              env=CLEAN, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    child_pid = None
    try:
        await_event(control / "descendant.json", driver)
        child_pid = json.loads((control / "descendant.json").read_text())["pid"]
        await_event(control / "primary-exit", driver)
        checked((control / "primary-exit").read_text() == "7", "primary actual exit handshake differs")
        if mode in ("stdout-first", "stderr-first"):
            await_event(control / (mode.split("-")[0] + "-eof"), driver)
        no_completion(outside / "row-20")
        checked(driver.poll() is None, "capture returned while a pipe holder remained")
        if mode == "interrupted":
            driver.send_signal(signal.SIGINT)
            stdout, stderr = driver.communicate(timeout=10)
            checked(driver.returncode == 17 and (control / "interrupted").exists(), "interruption was not received")
            no_completion(outside / "row-20")
            checked((outside / "row-20/process/stdout.bin.partial").exists() and
                    (outside / "row-20/process/stderr.bin.partial").exists(), "interrupted partial captures missing")
            (control / "release").touch()
        else:
            (control / "release").touch()
            stdout, stderr = driver.communicate(timeout=20)
            checked(driver.returncode == 0, "delayed-EOF driver failed: " + stderr.decode(errors="replace"))
            result = json.loads((outside / "row-20/result.json").read_text())
            expected = {"stdout": b"primary\x00\xff\n", "stderr": b"error\x00\xfe\n"}
            if mode != "stdout-first": expected["stdout"] += b"late\x00\xfd\n"
            if mode != "stderr-first": expected["stderr"] += b"later\x00\xfc\n"
            for stream, raw in expected.items():
                checked((outside / ("row-20/process/" + stream + ".bin")).read_bytes() == raw,
                        "delayed binary stream differs")
                checked(result["streams"][stream]["sha256"] == hashlib.sha256(raw).hexdigest(), "delayed stream hash differs")
            checked(result["returncode"] == 7 and all(result["streams"][stream]["eof"] for stream in expected),
                    "primary/EOF conjunction differs")
            checked((outside / "row-20/qualification.done").exists(), "valid failed wrapper lost source closure")
        reap_owned(child_pid)
        child_pid = None
    finally:
        (control / "release").touch(exist_ok=True)
        if driver.poll() is None:
            os.killpg(driver.pid, signal.SIGKILL)
            driver.communicate(timeout=10)
        if child_pid is not None:
            reap_owned(child_pid)
print("validation-registry.test: LAW real delayed-descendant, both EOF orders, interruption ok (%d assertions)" % checks)
'''

# A deliberately constructed test envelope, never an ambient repair or hosted
# qualification. The actual parent environment is neither changed nor admitted.
fixture_environment = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                       "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1"}
result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", program, sys.argv[1], sys.argv[2]],
                        env=fixture_environment, check=False)
raise SystemExit(result.returncode)
LAW_PY

printf 'validation-registry.test: ok\n'
