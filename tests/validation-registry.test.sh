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
import re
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
    (repo / ".github/workflows/qualify-law-source.yml").write_bytes(workflow.read_bytes())
    (repo / ".gitignore").write_text("ignored-*\n__pycache__/\n")
    (repo / "tracked.txt").write_text("original\n")
    git(repo, "init", "-q")
    commit(repo)
    return repo


def selection(repo):
    raw = (repo / law.REGISTRY).read_bytes()
    return law._derive_selection(repo, git(repo, "rev-parse", "HEAD").decode().strip(),
                                 hashlib.sha256(raw).hexdigest(), ",".join(map(str, law.ORDINALS)))


# Admission must precede every non-bootstrap import, independently of argparse.
helper_ast = ast.parse(HELPER.read_text())
gate_index = next(index for index, node in enumerate(helper_ast.body)
                  if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                  and isinstance(node.value.func, ast.Name) and node.value.func.id == "_admit_environment")
before_imports = [alias.name for node in helper_ast.body[:gate_index]
                  if isinstance(node, ast.Import) for alias in node.names]
checked(before_imports == ["os", "sys"] and not any(isinstance(node, ast.ImportFrom)
        for node in helper_ast.body[:gate_index]), "non-bootstrap import precedes admission")
import_sentinel = WORK / "later-import"
hook_program = (
    "import os,sys\n"
    "def hook(event,args):\n"
    " if event == 'import' and args[0] not in ('os','sys'):\n"
    "  with open(" + repr(str(import_sentinel)) + ", 'wb') as stream: stream.write(args[0].encode())\n"
    "  raise RuntimeError('fixture import boundary reached')\n"
    "sys.addaudithook(hook)\n"
    "exec(compile(" + repr(HELPER.read_bytes()) + ", '<synthetic-import>', 'exec'), "
    "{'__name__':'synthetic_law_import','__file__':" + repr(str(HELPER)) + "})\n"
)
blocked = subprocess.run(PYTHON + ["-c", hook_program], env=dict(CLEAN, R0039_EXACT_USAGE_PROBE=""),
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
checked(blocked.returncode == 2 and not import_sentinel.exists(), "refusal reached later imports")
allowed = subprocess.run(PYTHON + ["-c", hook_program], env=CLEAN,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
checked(allowed.returncode != 0 and import_sentinel.read_bytes() == b"argparse", "import sentinel did not discriminate")
import_sentinel.unlink()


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
try:
    law._derive_selection(repo, head, digest, ordinal_text)
except law.Refusal as error:
    checked(str(error) == "registry byte identity differs", "identity was not checked before decoding")
else:
    raise AssertionError("wrong digest plus invalid UTF-8 was accepted")
registry.write_bytes(original.replace(b"bash tests/fixture-001.test.sh\nbash tests/fixture-002.test.sh",
                                     b"bash tests/fixture-002.test.sh\nbash tests/fixture-001.test.sh"))
refuses(lambda: law._derive_selection(repo, head, digest, ordinal_text), "reordered bytes accepted under old pin")
for separator in (b"\r\n", b"\x0b"):
    registry.write_bytes(original.replace(b"\n", separator))
    refuses(lambda: selection(repo), "noncanonical registry line separator accepted")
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
for kind in ("missing", "directory"):
    wrapper.unlink()
    if kind == "directory": wrapper.mkdir()
    refuses(lambda: selection(repo), "missing/nonregular wrapper accepted")
    if wrapper.exists(): wrapper.rmdir()
    wrapper.write_bytes(wrapper_bytes)
alias = WORK / "wrapper-hardlink"
os.link(wrapper, alias)
refuses(lambda: selection(repo), "hard-linked wrapper alias accepted")
alias.unlink()
tests_target = WORK / "linked-tests-target"
(repo / "tests").rename(tests_target)
(repo / "tests").symlink_to(tests_target, target_is_directory=True)
refuses(lambda: selection(repo), "symlink directory component accepted")
(repo / "tests").unlink()
tests_target.rename(repo / "tests")
refuses(lambda: law._physical("/" + str(WORK), directory=True), "double-leading-slash alias accepted")
real_derivation_popen = law.subprocess.Popen
def metadata_only(argv, *args, **kwargs):
    checked(argv[0] == "git" and not kwargs.get("shell", False), "derivation launched a non-metadata command")
    return real_derivation_popen(argv, *args, **kwargs)
with mock.patch.object(law.subprocess, "Popen", side_effect=metadata_only):
    selection(repo)
for args in (["arbitrary"], ["plan", "--command-file", "commands.json"],
             ["plan", "--head", head, "--registry-sha256", digest, "--ordinals", ordinal_text, "extra"],
             ["plan", "--head", head, "--head", head, "--registry-sha256", digest, "--ordinals", ordinal_text]):
    with mock.patch("sys.stderr"):
        refuses(lambda: law._arguments(args), "open operation/extra argv accepted")

# Actual candidate mapping is a separate implementation receipt. Permanent
# controls use synthetic registries, so a future unrelated registry revision
# does not fail this canonical test merely because this hosted route is pinned.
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
        if self.mode == "discard":
            return len(data)  # Private adverse sink: claimed writes lose bytes.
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
for mode in ("discard", "write", "flush", "close"):
    fixture = envelope("sink-" + mode)
    def fault_sink(path, mode=mode):
        base = real_sink(path)
        return Sink(base, mode) if "/process/" in str(path) and path.name.startswith("stdout") else base
    with mock.patch.object(law, "_open_sink", side_effect=fault_sink):
        status, qualification = sequence(fixture)
    checked(status == 2, "sink fault failed to stop: mode=" + mode + " status=" + str(status) +
            " first_result=" + ((qualification / "row-20/result.json").read_text()
                                if (qualification / "row-20/result.json").exists() else "absent"))
    no_completion(qualification / "row-20")
    checked((qualification / "row-20/process/stdout.bin.partial").exists(),
            "failed capture was not reached/retained: " + (qualification / "aggregate.incomplete.json").read_text())
    checked(not (qualification / "row-40").exists() and not (qualification / "aggregate.done").exists(),
            "sink failure continued or completed aggregate")
    reason = json.loads((qualification / "aggregate.incomplete.json").read_text())["reason"]
    checked(reason == ("capture stream readback differs from received pipe bytes" if mode == "discard"
                       else "fixture " + mode + " failure"), "unrelated refusal satisfied sink control")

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
checked(json.loads((qualification / "aggregate.incomplete.json").read_text())["reason"] ==
        "fixture pipe read failure" and (qualification / "row-20/process/stdout.bin.partial").exists(),
        "unrelated refusal satisfied pipe-read control")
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


def raises(expected, call, message):
    try:
        call()
    except expected as error:
        checked(True, message)
        return error
    raise AssertionError(message)


authored_body = r"""
mkdir -p "$TMPDIR/loader"
printf 'VALUE = "authored-python"\n' > "$TMPDIR/loader/authored_probe.py"
printf 'printf authored-bash > "$TMPDIR/bash-seen"\n' > "$TMPDIR/authored-startup"
export REPRO_CAPTURE_SOURCE=authored-repro C5_CASE_ZIP=authored-c5 R0035_TRANSPORT_TRACE=authored-trace
export FIXTURE_CAPTURE_SENTINEL=authored-sentinel RES_OCC=authored-occ RES_ROWS=authored-rows ANDON_EVENT=authored-event
export BASH_ENV="$TMPDIR/authored-startup" ENV="$TMPDIR/authored-startup"
export PYTHONPATH="$TMPDIR/loader" GIT_CONFIG_GLOBAL="$TMPDIR/authored.gitconfig"
git config --global law.fixture authored-git
bash -c 'test "$(cat "$TMPDIR/bash-seen")" = authored-bash'
python3 - <<'AUTHORED_PY'
import os, pathlib, subprocess, authored_probe
expected = {'REPRO_CAPTURE_SOURCE':'authored-repro','C5_CASE_ZIP':'authored-c5',
            'R0035_TRANSPORT_TRACE':'authored-trace','FIXTURE_CAPTURE_SENTINEL':'authored-sentinel',
            'RES_OCC':'authored-occ','RES_ROWS':'authored-rows','ANDON_EVENT':'authored-event'}
assert all(os.environ[name] == value for name,value in expected.items())
assert authored_probe.VALUE == 'authored-python'
assert os.environ['BASH_ENV'] == os.environ['ENV']
assert subprocess.check_output(['git','config','--global','law.fixture']).strip() == b'authored-git'
pathlib.Path(os.environ['TMPDIR'],'authored-inputs-observed').write_text('all authored children effective')
AUTHORED_PY
"""
fixture = envelope("lifecycle", {20: "exit 7\n", 40: authored_body,
                                85: "printf transient > .host-claim-fixture.md\nrm .host-claim-fixture.md\n"})
repo, selected, source, outside, scratch = fixture
platform_output = outside / "platform-output"
platform_output.touch()
owned_env = dict(RUNNER_TEMP=str(outside), GITHUB_OUTPUT=str(platform_output))
setup_calls = []
def setup_spy(argv, cwd, environment, directory):
    setup_calls.append((list(argv), dict(environment)))
    directory.mkdir(mode=0o700)
    # Reproduce the hosted failure only at this private no-process seam.
    # Source qualification must reach its other prerequisites without this call.
    release_install = ["python", "-m", "pip", "install", "--disable-pip-version-check", "--no-deps",
                       "--requirement", "requirements-release.txt"]
    status = 1 if list(argv) == release_install else 0
    if status:
        print("validation-registry.test: SYNTHETIC_DENIED_RELEASE_INSTALL exit 1; no installer executed", flush=True)
    result = dict(argv=list(argv), returncode=status, scope="SYNTHETIC_COMMAND_SPY_NO_PROCESS_EXECUTION")
    return result, law._store_json(directory / "result.json", result)
with mock.patch.dict(os.environ, owned_env), mock.patch.object(law, "_resources", side_effect=fixture_resources), \
        mock.patch.object(law, "_command", side_effect=setup_spy):
    checked(law._prepare(repo, selected) == 0, "private fixed-setup spy did not complete")
owned_root = next(outside.glob("law-source-*"))
expected_setup = [
    ["sudo", "apt-get", "update"], ["sudo", "apt-get", "install", "--yes", "ripgrep"],
    ["sudo", "/usr/bin/python3.12", "-I", "-S", "-B", law.SETUP, "--provision-hosted-launcher", "--offline"],
    ["sudo", "--preserve-env=GITHUB_ACTIONS,RUNNER_ENVIRONMENT", "/usr/bin/python3.12", "-I", "-S", "-B", law.SETUP,
     "--provision-hosted-bwrap-policy"],
    ["/usr/bin/python3.12", "-I", "-S", "-B", "-c",
     'import runpy; runpy.run_path("tests/work-graph-continuity-cases.py")["require_host"]()', "--require-supported-host"],
]
checked([item[0] for item in setup_calls] == expected_setup, "fixed prerequisite argv/order differs")
checked(all(item[1]["PATH"] == CLEAN["PATH"] for item in setup_calls[:2]) and
        all(item[1]["PATH"].startswith("/usr/bin:/bin:") for item in setup_calls[2:]), "prerequisite PATH transition differs")
checked(not (owned_root / "setup/zopfli").exists(), "source prerequisites attempted release-only compressor installation")
with mock.patch.dict(os.environ, owned_env):
    loaded_root, owner = law._load_owned(repo, str(owned_root), selected["head"], selected["registry"]["sha256"], ordinal_text)
    checked(loaded_root == owned_root, "owned storage readback differs")
    marker = owned_root / "setup/setup.done"
    marker_bytes = marker.read_bytes()
    marker.write_bytes(b"wrong-binding\n")
    refuses(lambda: law._observe(repo, owned_root, owner), "wrong setup marker accepted")
    checked(not (owned_root / "qualification").exists(), "setup refusal opened qualification")
    marker.write_bytes(marker_bytes)
    with mock.patch.object(law, "_resources", side_effect=fixture_resources):
        status = law._observe(repo, owned_root, owner)
    checked(status == 1, "ordinary first-row failure did not keep aggregate nonzero")
    aggregate_path = owned_root / "qualification/aggregate.json"
    aggregate = json.loads(aggregate_path.read_text())
    checked([row["ordinal"] for row in aggregate["rows"]] == list(law.ORDINALS), "aggregate lost selected rows")
    checked(aggregate["state"] == "FAILED" and aggregate["rows"][0]["returncode"] == 7 and
            all(row["state"] == "PASSED" for row in aggregate["rows"][1:]), "ordinary failure suppressed independent rows")
    checked((owned_root / "tmp/authored-inputs-observed").exists(), "fixture-authored inputs were filtered")
    for ordinal in (20, 40, 85, 89, 90):
        row_dir = owned_root / ("qualification/row-" + str(ordinal))
        checked((row_dir / "qualification.done").exists(), "valid window did not close")
        for label in ("opening", "closing"):
            state = json.loads((row_dir / (label + "-source.json")).read_text())
            checked(state["normal"]["bytes"] == state["ignored"]["bytes"] == 0 and
                    state["host_claim_fixture_absent"], "bookend did not retain full clean fixture absence")
    with mock.patch.object(law, "_observe_sequence", side_effect=AssertionError("reused dispatch")):
        raises(FileExistsError, lambda: law._observe(repo, owned_root, owner), "qualification reuse accepted")
    refuses(lambda: law._load_owned(repo, str(owned_root), "0" * 40, selected["registry"]["sha256"], ordinal_text),
            "wrong source binding accepted")
    with mock.patch.dict(os.environ, {"GITHUB_RUN_ID": "synthetic-other-run"}):
        refuses(lambda: law._load_owned(repo, str(owned_root), selected["head"], selected["registry"]["sha256"], ordinal_text),
                "foreign workflow binding accepted")
    refuses(lambda: law._load_owned(repo, str(owned_root) + "/.", selected["head"], selected["registry"]["sha256"], ordinal_text),
            "owned path lexical alias accepted")
    (owned_root / "tmp").rename(owned_root / "tmp-original")
    (owned_root / "tmp").symlink_to(scratch, target_is_directory=True)
    refuses(lambda: law._load_owned(repo, str(owned_root), selected["head"], selected["registry"]["sha256"], ordinal_text),
            "owned child symlink accepted")
    (owned_root / "tmp").unlink()
    (owned_root / "tmp-original").rename(owned_root / "tmp")
    final_calls = []
    def final_spy(argv, cwd, environment, directory):
        final_calls.append(list(argv))
        return {"returncode": 7}, {"scope": "SYNTHETIC_FINALIZER_NO_PROCESS"}
    with mock.patch.object(law, "_command", side_effect=final_spy):
        checked(law._finalize(repo, owned_root, owner) == 1, "finalizer nonzero status was hidden")
    checked(final_calls == [["sudo", "--preserve-env=GITHUB_ACTIONS,RUNNER_ENVIRONMENT", "/usr/bin/python3.12",
                            "-I", "-S", "-B", law.SETUP, "--finalize-hosted-bwrap-policy"]], "finalizer argv differs")
with mock.patch.dict(os.environ, dict(owned_env, RUNNER_TEMP=str(repo))):
    refuses(lambda: law._allocate(repo, selected, source), "overlapping output parent accepted")

# Setup failure is recorded without dispatching a selected row or final marker.
fixture = envelope("setup-failure")
repo, selected, source, outside, scratch = fixture
output = outside / "platform-output"
output.touch()
failed_calls = []
def failing_setup(argv, cwd, environment, directory):
    failed_calls.append(list(argv))
    return {"returncode": 7}, {"scope": "SYNTHETIC_SETUP_FAILURE_NO_PROCESS"}
with mock.patch.dict(os.environ, dict(RUNNER_TEMP=str(outside), GITHUB_OUTPUT=str(output))), \
        mock.patch.object(law, "_resources", side_effect=fixture_resources), mock.patch.object(law, "_command", side_effect=failing_setup):
    refuses(lambda: law._prepare(repo, selected), "failed setup continued")
failed_root = next(outside.glob("law-source-*"))
refused_rows = json.loads((failed_root / "setup/setup.incomplete.json").read_text())["rows"]
checked(failed_calls == expected_setup[:1] and all(row["state"] == "NOT_RUN" for row in refused_rows) and
        len(refused_rows) == 10 and not (failed_root / "qualification").exists() and
        not (failed_root / "setup/setup.done").exists(), "global setup failure did not retain ten NOT_RUN rows")
print("validation-registry.test: LAW owned lifecycle, fixed argv, authored inputs and failed-row continuation ok (%d assertions)" % checks)


# Full unchanged instruments reject dirty, ignored, index and receipt changes.
for kind in ("opening-dirty", "opening-ignored", "tracked", "ignored", "fixture-residue", "index", "receipt", "chain", "opening-checker"):
    name = "window-" + kind
    proof = WORK / (name + "-evidence/qualification/row-85/opening/stdout.bin")
    bodies = {85: "printf changed > tracked.txt\n"} if kind == "tracked" else {}
    if kind == "ignored": bodies[85] = "printf ignored > ignored-residue\n"
    if kind == "fixture-residue": bodies[85] = "printf residue > .host-claim-fixture.md\n"
    if kind == "index": bodies[85] = "git update-index --assume-unchanged tracked.txt\n"
    if kind == "receipt": bodies[85] = "printf drift >> '" + str(proof) + "'\n"
    fixture = envelope(name, bodies)
    repo, selected, source, outside, scratch = fixture
    if kind == "opening-dirty": (repo / "ordinary-debris").write_text("debris")
    if kind == "opening-ignored": (repo / "ignored-debris").write_text("debris")
    real_store, real_intent = law._store_bytes, law._intent
    def changed_store(path, data, **kwargs):
        receipt = real_store(path, data, **kwargs)
        if kind == "chain" and path.name == "chain.done" and path.parent.name == "row-85":
            path.unlink()
        return receipt
    def changed_intent(*args, **kwargs):
        raw = real_intent(*args, **kwargs)
        return raw.replace(b"chain: row-20", b"chain: wrong-chain") if kind == "opening-checker" else raw
    with mock.patch.object(law, "_store_bytes", side_effect=changed_store), mock.patch.object(law, "_intent", side_effect=changed_intent):
        status, qualification = sequence(fixture)
    incomplete = json.loads((qualification / "aggregate.incomplete.json").read_text())
    checked(status == 2 and [row["ordinal"] for row in incomplete["rows"]] == list(law.ORDINALS) and
            not (qualification / "aggregate.done").exists(), "window/source failure did not retain full incomplete population")
    stopped = 20 if kind.startswith("opening-") else 85
    checked(not (qualification / ("row-" + str(stopped)) / "qualification.done").exists(), "invalid window qualified")
    checked(not (qualification / ("row-40" if stopped == 20 else "row-89")).exists(), "window failure continued later dispatch")
    if kind in ("receipt", "chain", "opening-checker"):
        check_dir = qualification / ("row-20/opening-checker" if kind == "opening-checker" else "row-85/closing-checker")
        checked(json.loads((check_dir / "result.json").read_text())["returncode"] != 0,
                "unchanged real checker did not supply the refusal")

# Normal result and chain publication failures also withhold closing observation.
for failed_name in ("result.json", "chain.done"):
    fixture = envelope("record-" + failed_name.replace(".", "-"))
    real_store = law._store_bytes
    def fail_record(path, raw, **kwargs):
        if path.parent.name == "row-20" and path.name == failed_name:
            raise OSError("fixture normal record publication failed")
        return real_store(path, raw, **kwargs)
    with mock.patch.object(law, "_store_bytes", side_effect=fail_record):
        status, qualification = sequence(fixture)
    checked(status == 2 and not (qualification / "row-40").exists() and
            not (qualification / "row-20/closing-source.json").exists() and
            not (qualification / "row-20/chain.done").exists(), "record failure published or closed prematurely")
print("validation-registry.test: LAW full-source, real-checker and publication failure controls ok (%d assertions)" % checks)


# A measured 73-only refusal persists before a later, real fixture invocation.
name = "low-fd"
refusal_path = WORK / (name + "-evidence/qualification/row-73/not-run.json")
later_body = "python3 - '" + str(refusal_path) + "' <<'RECEIVE_REFUSAL'\n" + r"""
import hashlib,json,pathlib,sys
raw=pathlib.Path(sys.argv[1]).read_bytes();record=json.loads(raw)
assert record['state']=='NOT_RUN' and record['process_started'] is False and record['window_opened'] is False
assert 'returncode' not in record and 'streams' not in record
print(hashlib.sha256(raw).hexdigest())
RECEIVE_REFUSAL
"""
fixture = envelope(name, {73: "touch \"$TMPDIR/73-executed\"\nexit 9\n", 83: later_body})
events = []
real_sink, real_fsync, real_receipt, real_row = law._open_sink, law.os.fsync, law._file_receipt, law._observe_row
def observed_sink(path):
    base = real_sink(path)
    return Sink(base, "normal", events, path) if path.name == "not-run.json.partial" else base
def observed_fsync(fd):
    path = os.readlink("/proc/self/fd/" + str(fd))
    result = real_fsync(fd)
    if "low-fd-evidence/qualification" in path:
        events.append(("fsync", path))
    return result
def observed_receipt(path):
    result = real_receipt(path)
    if Path(path).name.startswith("not-run.json"):
        events.append(("readback", str(path)))
    return result
def observed_row(repo, selected, source, row, directory, scratch, measured):
    if row["ordinal"] == 83:
        partial = str(refusal_path) + ".partial"
        required = [("fsync", str(refusal_path.parent.parent)), ("flush", partial), ("fsync", partial),
                    ("close", partial), ("readback", partial), ("fsync", str(refusal_path.parent)),
                    ("readback", str(refusal_path))]
        positions = [events.index(event) for event in required]
        checked(positions == sorted(positions), "durable refusal events did not precede later admission")
        checked(set(path.name for path in refusal_path.parent.iterdir()) == {"not-run.json"},
                "73 fabricated execution or closing evidence")
        events.append(("next-row", str(directory)))
    return real_row(repo, selected, source, row, directory, scratch, measured)
with mock.patch.object(law.resource, "getrlimit", return_value=(64, 64)), \
        mock.patch.object(law, "_open_sink", side_effect=observed_sink), mock.patch.object(law.os, "fsync", side_effect=observed_fsync), \
        mock.patch.object(law, "_file_receipt", side_effect=observed_receipt), mock.patch.object(law, "_observe_row", side_effect=observed_row):
    status, qualification = sequence(fixture)
aggregate = json.loads((qualification / "aggregate.json").read_text())
refusal = json.loads(refusal_path.read_text())
refusal_digest = hashlib.sha256(refusal_path.read_bytes()).hexdigest()
checked(status == 1 and aggregate["state"] == "FAILED" and len(aggregate["rows"]) == 10,
        "73 refusal disappeared from aggregate failure")
checked(aggregate["rows"][5]["state"] == "NOT_RUN" and aggregate["rows"][5]["record"]["sha256"] == refusal_digest and
        all(row["state"] == "PASSED" for row in aggregate["rows"][6:]), "independent later rows were suppressed")
checked(refusal["measurement"]["nofile"] == {"soft": 64, "hard": 64} and
        refusal["measurement"]["fd_census"]["count"] > 0 and refusal["required_new_descriptors"] == 2197,
        "refusal lost actual returned measurement/source demand")
checked((qualification / "row-83/process/stdout.bin").read_bytes() == (refusal_digest + "\n").encode() and
        not (fixture[4] / "73-executed").exists(), "later fixture did not independently receive refusal or 73 executed")

for failure in ("write", "flush", "file-fsync", "close", "readback", "binding", "leaf-fsync", "parent-fsync"):
    fixture = envelope("refusal-" + failure)
    target = fixture[3] / "qualification/row-73"
    real_sink, real_sync, real_receipt, real_fsync = law._open_sink, law._sync_directory, law._file_receipt, law.os.fsync
    def failing_sink(path):
        base = real_sink(path)
        return Sink(base, failure) if path.name == "not-run.json.partial" and failure in ("write", "flush", "close") else base
    def failing_sync(path):
        if (failure == "leaf-fsync" and path == target) or (failure == "parent-fsync" and path == target.parent):
            raise OSError("fixture refusal directory fsync failed")
        return real_sync(path)
    def failing_receipt(path):
        receipt = real_receipt(path)
        name = Path(path).name
        if (failure == "readback" and name == "not-run.json.partial") or (failure == "binding" and name == "not-run.json"):
            receipt["sha256"] = "0" * 64
        return receipt
    def failing_fsync(fd):
        if failure == "file-fsync" and os.readlink("/proc/self/fd/" + str(fd)).endswith("/not-run.json.partial"):
            raise OSError("fixture refusal file fsync failed")
        return real_fsync(fd)
    with mock.patch.object(law.resource, "getrlimit", return_value=(64, 64)), \
            mock.patch.object(law, "_open_sink", side_effect=failing_sink), mock.patch.object(law, "_sync_directory", side_effect=failing_sync), \
            mock.patch.object(law, "_file_receipt", side_effect=failing_receipt), mock.patch.object(law.os, "fsync", side_effect=failing_fsync):
        status, qualification = sequence(fixture)
    checked(status == 2 and not (qualification / "row-83").exists() and not (qualification / "aggregate.done").exists(),
            "failed refusal persistence allowed continuation: " + failure)
    checked(not any((target / name).exists() for name in ("process", "opening", "result.json", "chain.done", "qualification.done")),
            "failed refusal fabricated 73 execution")
    incomplete = json.loads((qualification / "aggregate.incomplete.json").read_text())
    checked([row["ordinal"] for row in incomplete["rows"]] == list(law.ORDINALS) and
            all(row["state"] == "NOT_RUN" for row in incomplete["rows"][6:]), "refusal infrastructure stop lost later rows")

# Exercise the other two actual parent-entry boundaries, not sequence()'s fixture mkdir.
fixture = envelope("allocation-parent-fsync")
repo, selected, source, outside, scratch = fixture
output = outside / "platform-output"
output.touch()
real_sync = law._sync_directory
def allocation_sync(path):
    if path == outside: raise OSError("fixture RUNNER_TEMP fsync failed")
    return real_sync(path)
with mock.patch.dict(os.environ, dict(RUNNER_TEMP=str(outside), GITHUB_OUTPUT=str(output))), \
        mock.patch.object(law, "_sync_directory", side_effect=allocation_sync):
    raises(OSError, lambda: law._allocate(repo, selected, source), "owned root parent fsync was ignored")
checked(output.read_bytes() == b"", "failed owned root durability published ownership")
with mock.patch.dict(os.environ, dict(RUNNER_TEMP=str(outside), GITHUB_OUTPUT=str(output))):
    root, owner = law._allocate(repo, selected, source)
    summary = law._store_json(root / "setup/setup.json", {"scope": "SYNTHETIC_SETUP_RECORD_NO_PROCESS"})
    law._store_bytes(root / "setup/setup.done", (summary["sha256"] + "\n").encode())
    def qualification_sync(path):
        if path == root: raise OSError("fixture owned root fsync failed")
        return real_sync(path)
    with mock.patch.object(law, "_sync_directory", side_effect=qualification_sync), \
            mock.patch.object(law, "_observe_sequence", side_effect=AssertionError("unsafe sequence launch")):
        raises(OSError, lambda: law._observe(repo, root, owner), "qualification parent fsync was ignored")
    checked(list((root / "qualification").iterdir()) == [], "failed qualification durability dispatched rows")

for failure in ("shared-api", "resource-error"):
    fixture = envelope("resource-" + failure)
    def unavailable(repo, scratch):
        measured = fixture_resources(repo, scratch)
        if failure == "shared-api": measured["apis"]["fork"] = False
        return measured
    context = mock.patch.object(law.resource, "getrlimit", side_effect=OSError("fixture resource observation failed")) \
        if failure == "resource-error" else contextlib.nullcontext()
    with context:
        status, qualification = sequence(fixture, unavailable)
    measured = json.loads((qualification / "resources-before-20.json").read_text())
    incomplete = json.loads((qualification / "aggregate.incomplete.json").read_text())
    checked(status == 2 and all(row["state"] == "NOT_RUN" for row in incomplete["rows"]) and
            not any(qualification.glob("row-*")), "global resource failure allowed continuation")
    checked(bool(measured["errors"]) if failure == "resource-error" else not measured["apis"]["fork"],
            "resource error/measurement was not retained")
print("validation-registry.test: LAW durable73 continuation, each persistence stop, parent entries and shared holds ok (%d assertions)" % checks)


# The pre-checkout bootstrap is executable proof of the same admission policy.
# No optional YAML dependency, setup command, action or hosted operation runs.
workflow = (ROOT / ".github/workflows/qualify-law-source.yml").read_text()
parts = re.split(r"(?m)^      - name: ", workflow)
header, steps = parts[0], parts[1:]
checked(len(steps) == 6, "workflow gained or lost an executable/action step")
checked("name: LAW partial source qualification\n" in header and
        re.search(r"on:\n  pull_request:\n    types: \[synchronize\]", header) is not None,
        "workflow event/name boundary differs")
checked(header.split("permissions:\n", 1)[1].split("\n\n", 1)[0].strip() == "contents: read",
        "workflow permissions exceed contents read")
checked(re.findall(r"(?m)^  ([a-z][a-z0-9-]+):", header.split("jobs:\n", 1)[1]) == ["law-source-observations"] and
        "github.event.pull_request.number == 328 &&" in header and
        "github.event.pull_request.head.repo.full_name == github.repository" in header and
        "runs-on: ubuntu-24.04" in header, "workflow job/PR/repository/image boundary differs")
checked(re.search(r"LAW_REGISTRY_SHA256: [0-9a-f]{64}\n", header) is not None and
        'LAW_ORDINALS: "20,40,41,69,72,73,83,85,89,90"' in header, "workflow selection request is not closed")
checked(re.search(r"LAW_REGISTRY_SHA256: ([0-9a-f]{64})\n", header).group(1) ==
        hashlib.sha256((ROOT / law.REGISTRY).read_bytes()).hexdigest(),
        "workflow registry pin does not bind the actual canonical registry bytes")
for forbidden in ("pull_request_target", "workflow_dispatch", "continue-on-error", "id-token:", "contents: write",
                  "write-all", "secrets.", "verify-package.sh", "bash tests/", "sudo ", "unset "):
    checked(forbidden not in workflow, "workflow broadened route: " + forbidden)
checked("id: admission" in steps[0] and "uses:" not in steps[0] and
        "shell: /usr/bin/python3.12 -I -S -B {0}" in steps[0], "first executable step is not isolated Python admission")
checked("uses: actions/checkout@v4" in steps[1] and
        "ref: ${{ github.event.pull_request.head.sha }}" in steps[1] and
        "fetch-depth: 0" in steps[1] and "persist-credentials: false" in steps[1], "checkout is not exact PR head with full noncredential history")


def run_block(step):
    lines = step.splitlines()
    start = lines.index("        run: |") + 1
    result = []
    for line in lines[start:]:
        if line and not line.startswith("          "):
            break
        result.append(line[10:] if line else "")
    return "\n".join(result) + "\n"


bootstrap = run_block(steps[0])
bootstrap_ast = ast.parse(bootstrap)
def policy_ast(tree):
    names = {"FORBIDDEN_PREFIXES", "FORBIDDEN_NAMES", "PYTHON_SUPPRESSION"}
    return ast.dump(ast.Module(body=[node for node in tree.body
                    if (isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id in names
                                                            for target in node.targets))
                    or (isinstance(node, ast.FunctionDef) and node.name == "_admit_environment")], type_ignores=[]))
checked(policy_ast(bootstrap_ast) == policy_ast(helper_ast), "bootstrap/helper policy or predicate diverged")
bootstrap_gate = next(index for index, node in enumerate(bootstrap_ast.body)
                      if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                      and isinstance(node.value.func, ast.Name) and node.value.func.id == "_admit_environment")
checked([alias.name for node in bootstrap_ast.body[:bootstrap_gate] if isinstance(node, ast.Import)
         for alias in node.names] == ["os", "sys"] and
        not any(isinstance(node, (ast.ImportFrom, ast.With)) for node in bootstrap_ast.body[:bootstrap_gate]),
        "bootstrap performed other imports or output allocation before admission")
bootstrap_output = WORK / "bootstrap-platform-output"
bootstrap_output.touch()
for name in names:
    for value in ("", "LAW_POISON_VALUE_MUST_NOT_BE_PRINTED"):
        environment = dict(CLEAN, GITHUB_OUTPUT=str(bootstrap_output))
        environment[name] = value
        result = subprocess.run(PYTHON + ["-c", bootstrap], env=environment,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        checked(result.returncode == 2 and result.stdout == b"" and
                result.stderr == ("qualify-law-source: refused ambient names: " + name + "\n").encode(),
                "bootstrap refused differently from helper: " + name)
        checked(bootstrap_output.read_bytes() == b"", "refused bootstrap emitted admission")
for suppression_present in (False, True):
    environment = {"PATH": CLEAN["PATH"], "GITHUB_OUTPUT": str(bootstrap_output)}
    if suppression_present:
        environment.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    result = subprocess.run(PYTHON + ["-c", bootstrap], env=environment,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    checked(result.returncode == 0 and bootstrap_output.read_bytes() == b"admitted=true\n",
            "clean synthetic bootstrap did not emit actual admission")
    bootstrap_output.write_bytes(b"")

# Execute only Python argument construction with execv privately intercepted.
constructed = []
request_environment = dict(LAW_EXPECTED_HEAD="a" * 40, LAW_REGISTRY_SHA256="b" * 64,
                           LAW_ORDINALS=ordinal_text, LAW_OWNED_ROOT=str(WORK / "owned-request"))
for step, operation in zip(steps[2:5], ("prepare", "observe", "finalize")):
    checked("shell: /usr/bin/python3.12 -I -S -B {0}" in step, "helper invocation starts an unadmitted shell")
    block = run_block(step)
    checked("${{" not in block, "workflow expression interpolated into Python source")
    calls = []
    with mock.patch.dict(os.environ, request_environment), mock.patch.object(os, "execv", side_effect=lambda executable, argv: calls.append((executable, argv))):
        exec(compile(block, "<synthetic-workflow-argv>", "exec"), {})
    expected = ["/usr/bin/python3.12", "-I", "-S", "-B", "scripts/qualify-law-source.py", operation,
                "--head", request_environment["LAW_EXPECTED_HEAD"], "--registry-sha256", request_environment["LAW_REGISTRY_SHA256"],
                "--ordinals", ordinal_text]
    if operation != "prepare": expected += ["--owned-root", request_environment["LAW_OWNED_ROOT"]]
    checked(calls == [("/usr/bin/python3.12", expected)], "workflow helper argv is not closed")
    constructed.append(calls[0][1][5])
checked(constructed == ["prepare", "observe", "finalize"], "workflow does not observe exactly once")
base_gate = "always() && steps.admission.outputs.admitted == 'true' && steps.preparation.outputs.owned == 'true'"
checked("id: finalization" in steps[4] and "if: ${{ " + base_gate + " }}" in steps[4],
        "finalizer lacks actual admission and ownership gates")
checked("if: ${{ " + base_gate + " && steps.finalization.outputs.upload_admitted == 'true' }}" in steps[5] and
        "uses: actions/upload-artifact@v4" in steps[5] and "if-no-files-found: error" in steps[5],
        "upload lacks current admission/ownership or missing-file failure")
checked("name: law-source-observations-${{ github.run_id }}-${{ github.run_attempt }}" in steps[5] and
        "${{ steps.preparation.outputs.setup }}" in steps[5] and "${{ steps.preparation.outputs.qualification }}" in steps[5] and
        "outputs.root" not in steps[5] and "tmp" not in steps[5], "upload includes unowned/general temporary evidence")
with mock.patch.dict(os.environ, {"GITHUB_SHA": "1" * 40, "GITHUB_WORKFLOW_SHA": "2" * 40,
                                  "GITHUB_WORKFLOW_REF": "fixture/workflow@refs/pull/328/merge"}):
    identity = law._workflow_identity()
checked(identity["GITHUB_SHA"] != identity["GITHUB_WORKFLOW_SHA"] and
        identity["GITHUB_WORKFLOW_REF"].endswith("refs/pull/328/merge"), "event merge and executed workflow identities were conflated")
print("validation-registry.test: LAW bootstrap parity and complete workflow contract ok (%d assertions)" % checks)
'''

# A deliberately constructed test envelope, never an ambient repair or hosted
# qualification. The actual parent environment is neither changed nor admitted.
fixture_environment = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                       "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1"}
result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", program, sys.argv[1], sys.argv[2]],
                        env=fixture_environment, check=False)
raise SystemExit(result.returncode)
LAW_PY

# 10. The parts route is another way to run the same registry, never a second
# list. Constructed registries exercise the real mapper, runner and join.
"${law_python[@]}" -B - "$repo_root" "$tmp" <<'PARTS_PY'
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys

ROOT, WORK = Path(sys.argv[1]), Path(sys.argv[2]) / "parts"
spec = importlib.util.spec_from_file_location("parts", ROOT / "scripts/partition-verify-package.py")
parts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parts)
for name in parts.RUN_VARIABLES:
    os.environ[name] = "fixture-1"
checks = 0


def checked(condition, message):
    global checks
    if not condition:
        raise AssertionError(message)
    checks += 1


def refuses(call, message, diagnostic):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            call()
    except parts.Refusal as error:
        checked(diagnostic in str(error), message + ": wrong reason: " + str(error))
        return
    raise AssertionError(message)


# Real registry: every part count allocates every command exactly once, and no
# recorded duration (absent, foreign, wrong type) can change that population.
raw, graph = parts.mapped(ROOT)
# Commands before the first mapped one belong to the prelude, which every part runs.
tail = raw.decode()[raw.decode().index("bash scripts/generate-readme-diagrams.sh --check\n"):]
everything = re.findall(r"(?m)^bash ((?:tests|scripts)/\S+)", tail)
checked([name.split(":")[1] for name in parts.commands(graph)] == everything, "mapped commands differ from the registry")
for seconds in (parts.durations(ROOT), {}, {"COMMAND:tests/foreign.test.sh:0": 9000.0}):
    for count in (1, 2, 7, parts.MAXIMUM_PARTS):
        chosen, _ = parts.allocate(graph, count, seconds)
        checked(sorted(sum(chosen, [])) == sorted(parts.commands(graph)), "allocation changed the population")
    checked(1 <= parts.useful_parts(graph, seconds) <= parts.MAXIMUM_PARTS, "unusable part count")
for count in (0, -1, parts.MAXIMUM_PARTS + 1, True):
    refuses(lambda: parts.allocate(graph, count, {}), "accepted part count %r" % (count,), "unsupported part count")

# Constructed repository with four commands.
repo = WORK / "repo"
for name in (parts.COMPILER, parts.RUNNER):
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / name, repo / name)
(repo / "tests").mkdir()
names = ("a", "b", "c")
for name in names:
    (repo / ("tests/%s.test.sh" % name)).write_text("echo ran-%s\n" % name)
(repo / "scripts/generate-readme-diagrams.sh").write_text("echo ran-diagrams\n")
registry = repo / parts.REGISTRY
registry.write_text("#!/usr/bin/env bash\nset -euo pipefail\necho prelude\n\n"
                    "bash scripts/generate-readme-diagrams.sh --check\n"
                    + "".join("bash tests/%s.test.sh\n" % n for n in names)
                    + "\ngit diff --check\n\nprintf 'verify-package: ok\\n'\n")


def git(*arguments):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *arguments],
                   check=True, stdout=subprocess.DEVNULL)


# As in this repository, Git forgives line endings in shell files.
(repo / ".gitattributes").write_text("*.sh text eol=lf\n")
(repo / "empty").write_bytes(b"")
git("init", "-q")
git("add", ".")
git("commit", "-qm", "fixture")


def run(count, where, only=None):
    codes = []
    for part in range(count):
        if only is None or part in only:
            process = subprocess.run([sys.executable, str(ROOT / "scripts/partition-verify-package.py"),
                                      "--repo-root", str(repo), "run", "--part", str(part), "--parts", str(count),
                                      "--out", str(where)], capture_output=True, text=True,
                                     env={k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"})
            checked(not list(repo.rglob("__pycache__")), "the split left cached files in the package")
            checked("verify-package: ok" not in process.stdout, "a part printed the complete-registry marker")
            codes.append((process.returncode, process.stdout))
    return codes


def deliver(where, count=2):
    """What download-artifact leaves: one folder for each uploaded artifact."""
    target = Path(str(where) + "-delivered")
    for part in range(count):
        source = where / ("receipt-%d.json" % part)
        if source.exists():
            (target / ("receipt-fixture-1-%d" % part)).mkdir(parents=True)
            shutil.copy(source, target / ("receipt-fixture-1-%d" % part) / source.name)
    return target


produced = WORK / "good"
outcome = run(2, produced)
good = deliver(produced)
checked([code for code, _ in outcome] == [0, 0], "valid parts did not pass")
printed = "".join(text for _, text in outcome)
checked(all(printed.count("ran-" + n) == 1 for n in names + ("diagrams",)), "a command ran other than once")
checked(printed.count("prelude\n") == 2, "every part must execute the composed prelude")
checked(parts.join(repo, 2, good, "success")[0] == 4, "complete receipts were refused")
refuses(lambda: parts.run_part(repo, 0, 2, produced), "receipt overwritten", "already exists")

for result in ("failure", "cancelled", "skipped", ""):
    refuses(lambda: parts.join(repo, 2, good, result), "joined after " + repr(result), "did not finish successfully")


def altered(label, diagnostic, change):
    where = WORK / ("bad-" + label.replace(" ", "-"))
    shutil.copytree(good, where)
    change(where)
    refuses(lambda: parts.join(repo, 2, where, "success"), label, diagnostic)


def at(where, part):
    return where / ("receipt-fixture-1-%d" % part) / ("receipt-%d.json" % part)


def field(name, change, part=1):
    def edit(where):
        path = at(where, part)
        value = json.loads(path.read_text())
        value[name] = change(value[name])
        path.write_text(json.dumps(value))
    return edit


altered("missing delivery", "missing or foreign", lambda w: shutil.rmtree(at(w, 1).parent))
altered("empty delivery", "exactly its own receipt", lambda w: at(w, 1).unlink())
altered("second delivery of one receipt", "missing or foreign",
        lambda w: shutil.copytree(at(w, 1).parent, w / "receipt-fixture-1-extra"))
altered("delivery from another attempt", "missing or foreign",
        lambda w: at(w, 1).parent.rename(w / "receipt-fixture-2-1"))
altered("merged deliveries", "missing or foreign", lambda w: [
    (shutil.copy(at(w, n), w), shutil.rmtree(at(w, n).parent)) for n in (0, 1)])
altered("misplaced receipt", "exactly its own receipt",
        lambda w: shutil.copy(at(w, 0), at(w, 1).parent))
altered("duplicated part", "different", lambda w: shutil.copy(at(w, 0), at(w, 1)))
altered("unreadable receipt", "unreadable", lambda w: at(w, 1).write_text("{"))


def written(change, part=0):
    def edit(where):
        path = at(where, part)
        text = path.read_text()
        path.write_text(change(text))
        checked(path.read_text() != text, "the control changed nothing")
    return edit


for label, first in (("repeated exit", '"exit": 1,'), ("repeated trace", '"trace": [],'),
                     ("repeated commit", '"commit": "%s",' % ("0" * 40))):
    altered(label, "unreadable", written(lambda text, first=first: text.replace("{", "{" + first, 1)))
altered("repeated attempt", "unreadable", written(
    lambda text: text.replace('"GITHUB_RUN_ATTEMPT":', '"GITHUB_RUN_ATTEMPT": "9", "GITHUB_RUN_ATTEMPT":', 1)))
for number in ("Infinity", "NaN", "1e999"):
    altered("elapsed " + number, "unreadable", written(
        lambda text, number=number: re.sub(r'("elapsed_seconds": )[0-9.]+', lambda m: m[1] + number, text)))


def linked(make):
    def edit(where):
        outside = where.parent / (where.name + "-outside")
        at(where, 1).rename(outside)
        make(outside, at(where, 1))
    return edit


altered("receipt behind a link", "a link or not a file", linked(lambda real, name: name.symlink_to(real)))
altered("receipt with a second name", "a link or not a file", linked(lambda real, name: os.link(real, name)))
altered("delivery behind a link", "exactly its own receipt", lambda w: (
    at(w, 1).parent.rename(w.parent / "linked-delivery"), at(w, 1).parent.symlink_to(w.parent / "linked-delivery")))
altered("extra field", "malformed", lambda w: at(w, 1).write_text(
    json.dumps(dict(json.loads(at(w, 1).read_text()), note="x"))))
altered("failed part", "did not pass", field("exit", lambda v: 1))
altered("boolean exit", "did not pass", field("exit", lambda v: False))
altered("other commit", "different commit", field("commit", lambda v: "0" * 40))
altered("other tree", "different tree", field("tree", lambda v: "0" * 40))
altered("other registry", "different registry_sha256", field("registry_sha256", lambda v: "0" * 64))
altered("other attempt", "different run", field("run", lambda v: dict(v, GITHUB_RUN_ATTEMPT="2")))
altered("other part count", "different parts", field("parts", lambda v: 3))
altered("other allocation", "different allocated", field("allocated", lambda v: v[:-1]))
altered("skipped command", "trace", field("trace", lambda v: v[:2] + v[4:]))
altered("unfinished command", "trace", field("trace", lambda v: v[:3] + v[4:]))
altered("repeated command", "trace", field("trace", lambda v: v[:4] + v[2:]))
altered("reordered commands", "trace", field("trace", lambda v: v[4:6] + v[2:4] + v[:2] + v[6:]))
altered("unfinished part", "trace", field("trace", lambda v: v[:-1]))

# A command that changes a tracked file, or leaves a new one, fails its part even
# though every command returned zero and the commit is unchanged.
for label, line in (("a later test replaced", "echo true > tests/c.test.sh\n"),
                    ("a hidden change", "git update-index --assume-unchanged tests/c.test.sh\necho true > tests/c.test.sh\n"),
                    ("changed line endings", "printf 'echo ran-c\\r\\n' > tests/c.test.sh\n"),
                    ("a changed mode", "chmod +x tests/c.test.sh\n"),
                    ("a change only in the index", "cp tests/c.test.sh kept; echo true > tests/c.test.sh; "
                     "git add tests/c.test.sh; cat kept > tests/c.test.sh; rm kept\n"),
                    ("a deleted file", "rm tests/a.test.sh\n"),
                    ("a new file", "echo x > left-behind\n")):
    (repo / "tests/a.test.sh").write_text("echo ran-a\n" + line)
    git("commit", "-qam", label)
    where = WORK / label.replace(" ", "-")
    refuses(lambda: parts.run_part(repo, 0, 1, where), "accepted a part with " + label, "after the part ran")
    checked(not (where / "receipt-0.json").exists(), "left a receipt after " + label)
    git("update-index", "--no-assume-unchanged", "tests/c.test.sh")
    git("reset", "-q", "--hard")
    (repo / "left-behind").unlink(missing_ok=True)
# A pipe has the mode and the apparent size of an empty file. It must refuse
# unopened: opening it would wait for a writer until the alarm ends the test.
(repo / "empty").unlink()
os.mkfifo(repo / "empty", 0o644)
signal.alarm(60)
refuses(lambda: parts.run_part(repo, 0, 2, WORK / "pipe"), "ran on a pipe", "before the part ran: empty")
signal.alarm(0)
checked(not (WORK / "pipe").exists(), "left output for a pipe")
(repo / "empty").unlink()
git("checkout", "-q", "--", ".")
(repo / "tests/b.test.sh").write_text("echo changed-before\n")
refuses(lambda: parts.run_part(repo, 0, 2, WORK / "dirty"), "ran on changed source", "before the part ran")
git("checkout", "-q", "--", ".")
(repo / "tests/a.test.sh").write_text("echo ran-a\n")
git("commit", "-qam", "clean again")

# A failing or killed test fails its own part, and its receipt cannot join.
(repo / "tests/b.test.sh").write_text("exit 7\n")
git("commit", "-qam", "failing test")
failing = WORK / "failing"
checked(sorted(code for code, _ in run(2, failing)) == [0, 7], "a failing test did not fail exactly its part")
refuses(lambda: parts.join(repo, 2, deliver(failing), "success"), "joined a failing test", "did not pass")
refuses(lambda: parts.join(repo, 2, good, "success"), "joined receipts from an earlier commit", "different commit")

# A test on disk that the registry does not name refuses before anything runs.
(repo / "tests/orphan.test.sh").write_text("true\n")
git("add", ".")
git("commit", "-qm", "unregistered test")
refuses(lambda: parts.run_part(repo, 0, 2, WORK / "orphan"), "ran with an unregistered test", "population mismatch")
git("rm", "-q", "tests/orphan.test.sh")
registry.write_text(registry.read_text().replace("bash tests/c.test.sh\n", "bash tests/c.test.sh\n" * 2))
git("commit", "-qam", "twice registered test")
refuses(lambda: parts.run_part(repo, 0, 2, WORK / "twice"), "ran with a twice registered test", "")

# The workflow may only prepare the machine as validate.yml does, run parts and join.
serial = (ROOT / ".github/workflows/validate.yml").read_text()
split = (ROOT / ".github/workflows/validate-parts.yml").read_text()


def workflow_problems(text):
    problems = []
    first, last = "      - name: Check out repository\n", "      - name: Validate package-owner JSON\n"
    setup = serial[serial.index(first):serial.index("      - name: Verify package contract\n")]
    if last not in setup or text.count(setup) != 1:
        problems.append("setup differs from validate.yml")
    if re.search(r"tests/[A-Za-z0-9_.-]+\.test\.sh|scripts/verify-package\.sh$", text.split("jobs:")[1], re.M):
        problems.append("names a test or the registry directly")
    after = text.replace(setup, "")
    for line in ("run: python scripts/partition-verify-package.py run --part ${{ matrix.part }} "
                 "--parts ${{ needs.plan.outputs.parts }} ",
                 "part: ${{ fromJSON(needs.plan.outputs.matrix) }}",
                 "    if: always()\n    needs: [plan, part]\n",
                 '--needed "${{ needs.part.result }}"'):
        if after.count(line) != 1:
            problems.append("missing or repeated: " + line.strip())
    source = re.search(r"^          ref: .*$", setup, re.M).group()
    if text.count("actions/checkout@") != 3 or text.count(source) != 3:
        problems.append("the jobs may check out different commits")
    if "merge-multiple" in after or after.count("path: ${{ runner.temp }}/receipts\n") != 1:
        problems.append("deliveries are merged before the join sees them")
    if "continue-on-error" in after or "|| true" in after:
        problems.append("a part or the join may fail quietly")
    return problems


checked(workflow_problems(split) == [], workflow_problems(split))
for label, before, after in (
        ("setup drift", "tiktoken==0.13.0", "tiktoken==0.13.1"),
        ("direct test", "      - name: Run this part of the registry\n",
         "      - run: bash tests/routing.test.sh\n      - name: Run this part of the registry\n"),
        ("skippable join", "    if: always()\n    needs: [plan, part]\n", "    needs: [plan, part]\n"),
        ("unchecked part result", "needs.part.result", "'success' || needs.part.result"),
        ("fixed matrix", "${{ fromJSON(needs.plan.outputs.matrix) }}", "[0, 1, 2, 3]"),
        ("join on another commit", split[split.index("  joined:"):], re.sub(
            r"        with:\n          ref: .*\n", "", split[split.index("  joined:"):], count=1)),
        ("merged deliveries", "          path: ${{ runner.temp }}/receipts\n",
         "          path: ${{ runner.temp }}/receipts\n          merge-multiple: true\n"),
        ("quiet part", "      - name: Run this part of the registry\n",
         "      - name: Run this part of the registry\n        continue-on-error: true\n")):
    changed = split.replace(before, after)
    checked(changed != split and workflow_problems(changed), "workflow control accepted: " + label)
print("validation-registry.test: parts route ok (%d checks)" % checks)
PARTS_PY

printf 'validation-registry.test: ok\n'
