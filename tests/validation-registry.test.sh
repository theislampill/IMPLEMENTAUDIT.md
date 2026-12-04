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
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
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


def fixture_repo(name):
    repo = WORK / name
    (repo / "scripts").mkdir(parents=True)
    (repo / "tests").mkdir()
    lines = []
    for number in range(1, 92):
        relative = "tests/fixture-%03d.test.sh" % number
        (repo / relative).write_text("#!/usr/bin/env bash\nprintf 'fixture-only\\n'\n")
        lines.append("bash " + relative)
    (repo / law.REGISTRY).write_text("\n".join(lines) + "\n")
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
names = list(law.FORBIDDEN_NAMES) + [prefix + "ADVERSARIAL" for prefix in law.FORBIDDEN_PREFIXES]
names += ["PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONWARNINGS",
          "PYTHONDONTWRITEBYTECODE", "PYTHONNOUSERSITE", "BASH_FUNC_poison%%"]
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
             ["plan", "--head", head, "--registry-sha256", digest, "--ordinals", ordinal_text, "extra"]):
    with mock.patch("sys.stderr"):
        refuses(lambda: law._arguments(args), "open operation/extra argv accepted")

# Inspect real registry derivation only, under the labelled synthetic envelope.
# No real selected wrapper or production host admission is attempted here.
actual = law._derive_selection(ROOT, git(ROOT, "rev-parse", "HEAD").decode().strip(),
                              hashlib.sha256((ROOT / law.REGISTRY).read_bytes()).hexdigest(), ordinal_text)
checked(len(actual["rows"]) == 10 and actual["population"] == 91, "actual selection inspection differs")
print("validation-registry.test: LAW synthetic admission/derivation ok (%d assertions)" % checks)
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
