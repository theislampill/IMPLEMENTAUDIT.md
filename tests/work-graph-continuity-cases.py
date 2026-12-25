#!/usr/bin/env python3
"""Finite repository-only transport controls on disposable Git/run fixtures.

Current engine code runs with exact historical six-source inputs.
These are constructed source/interface observations, not host continuity credit.
The existing claim/rotation owners create fixture receipts; no live controller is
inspected. Run from the repository root with PYTHONDONTWRITEBYTECODE=1.
"""
from __future__ import annotations

import sys
sys.dont_write_bytecode = True

import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import time
import unittest
from unittest import mock


ROOT = Path(__file__).absolute().parents[1]
SCRIPTS = ROOT / "skills/implementaudit/scripts"
TRANSPORT = ROOT / "scripts/work-graph-continuity-transport.py"
NAMES = ("claim-run.sh", "validate-run-root.sh", "claim-run-rotation.py",
         "rotate-canonical-state.py", "canonical_hot_projection.py", "canonical_custody.py")
EVIDENCE = Path(os.environ.get("R0035_TRANSPORT_EVIDENCE") or
                tempfile.mkdtemp(prefix="r0035-transport-evidence-")).absolute()
EVIDENCE.mkdir(parents=True, exist_ok=True)
os.environ["R0039_CLAIM_EVIDENCE_DIR"] = str(EVIDENCE / "constructed")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


HISTORICAL = load("transport_historical_inputs", ROOT / "tests/work-graph-historical-fixture.py")
_ENGINE = tempfile.TemporaryDirectory(prefix="transport-historical-engine-")
SOURCE_ROOT = HISTORICAL.copy_continuity_engine(Path(_ENGINE.name))
SCRIPTS = SOURCE_ROOT / "skills/implementaudit/scripts"
TRANSPORT = SOURCE_ROOT / "scripts/work-graph-continuity-transport.py"
OWNER = load("r0035_transport_source_owner", SOURCE_ROOT / "scripts/operational-evidence.py")
FIXTURES = load("r0035_transport_constructed_fixture",
                ROOT / "fixtures/canonical-state-rotation/claim_transaction_test.py")
FIXTURES.POST = SCRIPTS
ADAPTER = load("r0035_transport_host_probe", TRANSPORT) if TRANSPORT.exists() else None
REQUIRE_SUPPORTED_HOST = "--require-supported-host" in sys.argv
if REQUIRE_SUPPORTED_HOST:
    sys.argv.remove("--require-supported-host")
_HOST_STATUS = None


def snapshot(root):
    """Byte and mode census includes objects, refs, run state, and lease files."""
    return {str(path.relative_to(root)): (path.stat().st_mode & 0o7777,
                                         hashlib.sha256(path.read_bytes()).hexdigest())
            for path in sorted(root.rglob("*")) if path.is_file()}


def save_result(name, result):
    value = {key: (value.decode("utf-8", "backslashreplace") if isinstance(value, bytes) else value)
             for key, value in result.items()}
    (EVIDENCE / (name + ".json")).write_text(json.dumps(value, indent=2) + "\n")


_FIXTURE_LAUNCHER = r'''
import os, signal, subprocess, sys
status = subprocess.call(sys.argv[1:])
if status < 0:
    signum = -status
    if signum not in (signal.SIGKILL, signal.SIGSTOP):
        signal.signal(signum, signal.SIG_DFL)
    os.kill(os.getpid(), signum)
sys.exit(status)
'''


def run_fixture_constructor(command, *, timeout=45):
    """Create the fixture below a small process, retaining the real memory gate.

    Linux peak RSS survives exec. The isolated intermediary must create a child
    after loading its small image; an exec-only wrapper retains the large test
    runner's peak. A private group keeps timeout/interruption cleanup complete
    for this trusted fixture constructor and its ordinary descendants.
    """
    with subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c",
                           _FIXTURE_LAUNCHER, *command],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                          start_new_session=True) as process:
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except BaseException as exc:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            stdout, stderr = process.communicate()
            if isinstance(exc, subprocess.TimeoutExpired):
                exc.output, exc.stderr = stdout, stderr
            raise
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def require_host():
    """Probe a disposable empty repository, never the local active controller."""
    global _HOST_STATUS
    if _HOST_STATUS is None:
        if ADAPTER is None:
            raise AssertionError("sealed six-source transport is not implemented")
        with tempfile.TemporaryDirectory(prefix="r0035-transport-host-") as directory:
            repository = Path(directory)
            if sys.platform == "linux" and Path("/usr/bin/git").exists():
                created = subprocess.run(["/usr/bin/git", "init", "-q", str(repository)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env={"PATH": "/usr/bin:/bin", "GIT_CONFIG_GLOBAL": os.devnull,
                                 "GIT_CONFIG_NOSYSTEM": "1"}, timeout=15, check=False)
                if created.returncode:
                    raise AssertionError(created.stderr.decode())
            sources = tuple((str(SCRIPTS / name), (SCRIPTS / name).read_bytes()) for name in NAMES)
            try:
                observed = ADAPTER.call_readonly_v1(OWNER, repository=str(repository),
                            sources=sources, arguments=("--current-controller",))
                # Empty controller population is the intended owner refusal;
                # mounted-source acquisition alone qualifies this host probe.
                if observed["returncode"] == 0 or not observed["closure"]:
                    raise AssertionError("empty fixture unexpectedly admitted a controller")
                _HOST_STATUS = dict(status="SUPPORTED_CONSTRUCTED_TRANSPORT", owner_exit=observed["returncode"])
            except ADAPTER.ContinuityTransportError as exc:
                if exc.code not in {"CONTINUITY_TRANSPORT_UNSUPPORTED_HOST", "CONTINUITY_TRANSPORT_UNAVAILABLE",
                                    "CONTINUITY_TRANSPORT_NAMESPACE_REFUSED", "CONTINUITY_TRANSPORT_TIMEOUT"}:
                    raise
                _HOST_STATUS = dict(status="UNSUPPORTED", refusal_code=exc.code,
                                    returncode=exc.returncode, stderr=exc.stderr.decode("utf-8", "replace"))
        save_result("host-capability", _HOST_STATUS)
        print("continuity transport host disposition: " + _HOST_STATUS["status"], file=sys.stderr)
        if _HOST_STATUS["status"] == "UNSUPPORTED":
            stderr = _HOST_STATUS["stderr"]
            diagnostic = dict(refusal_code=_HOST_STATUS["refusal_code"],
                              returncode=_HOST_STATUS["returncode"], stderr=stderr[:4096],
                              stderr_truncated=len(stderr) > 4096)
            print("continuity transport host refusal: " + json.dumps(
                diagnostic, sort_keys=True, ensure_ascii=True), file=sys.stderr)
    if _HOST_STATUS["status"] == "UNSUPPORTED":
        message = "UNSUPPORTED: " + _HOST_STATUS["refusal_code"]
        if REQUIRE_SUPPORTED_HOST:
            raise AssertionError(message)
        raise unittest.SkipTest(message + "; positive kernel/owner controls not qualified")


def exercise_python_startup(case, label, receipt):
    """An unchanged nested owner must not import Python source from repo cwd."""
    commands = (("--current-controller",),
                ("--require-current-continuity", FIXTURES.CONTROLLER),
                ("--verify-resume-receipt", receipt))
    expected = [case.fixture.claim(*arguments) for arguments in commands]
    for baseline in expected:
        case.assertEqual(baseline.returncode, 0, baseline.stderr)
    poison = case.fixture.repo / "datetime.py"
    case.assertFalse(poison.exists())
    poison.write_text("import os\nos.write(2,b'OUTSIDE_SIX_SOURCE_EXECUTED\\n')\n"
                      "raise RuntimeError('OUTSIDE_SIX_SOURCE_EXECUTED')\n")
    before = snapshot(case.fixture.repo)
    original = subprocess.Popen
    tracing = os.environ.get("R0035_TRANSPORT_TRACE") == "1"
    try:
        for arguments, baseline in zip(commands, expected):
            with case.subTest(command=arguments[0], fixture=label):
                trace = EVIDENCE / (label + "-startup-" + arguments[0][2:] + ".trace")
                def traced(command, **kwargs):
                    if tracing and Path(command[0]).name == "bwrap":
                        command = ["/usr/bin/strace", "-f", "-v", "-yy", "-s", "2048", "-o", str(trace),
                                   "-e", "trace=openat,execve,write", *command]
                    return original(command, **kwargs)
                with mock.patch.object(subprocess, "Popen", side_effect=traced):
                    observed = case.call(*arguments)
                save_result(label + "-cwd-module-" + arguments[0][2:], observed)
                case.assertEqual((observed["returncode"], observed["stdout"], observed["stderr"]),
                                 (baseline.returncode, baseline.stdout, baseline.stderr))
                if tracing:
                    lines = trace.read_text().splitlines()
                    case.assertFalse(any("openat(" in line and '<' + str(poison) + '>' in line for line in lines),
                                     "nested Python opened the repository marker module")
                    case.assertFalse(any("write(" in line and "OUTSIDE_SIX_SOURCE_EXECUTED" in line for line in lines))
                    binaries, wrappers = [], []
                    for line in lines:
                        match = re.search(r'\bexecve\("([^"]+)", \[', line)
                        if not match or not re.fullmatch(r"(?:cpython|python(?:3(?:\.\d+)?)?)", Path(match[1]).name):
                            continue
                        case.assertIn(match[1], ("/implementaudit-python/cpython", "/implementaudit-python/python",
                                                "/implementaudit-python/python3"), "unisolated host Python executed")
                        if match[1].endswith("/cpython"):
                            case.assertIn('["/implementaudit-python/cpython", "-I", "-S", "-B", ', line)
                            binaries.append(line)
                        else:
                            wrappers.append(line)
                    case.assertGreaterEqual(len(binaries), 2, "bootstrap and actual owner Python were not traced")
                    case.assertTrue(wrappers, "owner did not execute a private Python wrapper")
                    case.assertTrue({line.split()[0] for line in wrappers}.issubset(
                                    {line.split()[0] for line in binaries}), "wrapper did not exec the isolated alias")
                    if arguments[0] != "--current-controller":
                        narrowed = [line for line in binaries if '", "-", ' in line and '"PYTHON' not in line]
                        case.assertTrue(narrowed, "no actual nested validator Python after owner environment narrowing")
                        case.assertTrue(all('"PATH=/implementaudit-python:' in line for line in narrowed))
                    save_result(label + "-startup-executions-" + arguments[0][2:],
                                dict(python_execve=binaries, wrapper_execve=wrappers, poison_module_reads=0))
        case.assertEqual(snapshot(case.fixture.repo), before,
                         "startup read wrote bytecode, objects, refs, or run state")
    finally:
        poison.unlink()


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux fixture peak/group controls")
class FixtureConstructionControls(unittest.TestCase):
    def test_parent_peak_is_separate_and_child_excess_still_refuses(self):
        probe = r'''
import importlib.util, json, resource, sys
spec = importlib.util.spec_from_file_location("fixture_budget_owner", sys.argv[1])
helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
if sys.argv[2] == "child-excess":
    held = bytearray(80 * 1024 * 1024)
    for offset in range(0, len(held), 4096): held[offset] = 1
result = dict(peak_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
              budget_bytes=helper.calibration_contract_v1()["maximum_memory_bytes"])
try:
    helper._check_memory_budget()
except helper.RotationError as exc:
    result["refusal"] = str(exc); print(json.dumps(result)); sys.exit(1)
print(json.dumps(result))
'''
        command = [sys.executable, "-B", "-c", probe,
                   str(SCRIPTS / "rotate-canonical-state.py"), "ordinary"]
        held = bytearray(80 * 1024 * 1024)
        for offset in range(0, len(held), 4096):
            held[offset] = 1
        direct = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=45, check=False)
        fresh = run_fixture_constructor(command)
        excess = run_fixture_constructor([*command[:-1], "child-excess"])
        rows = [dict(exit=result.returncode, **json.loads(result.stdout))
                for result in (direct, fresh, excess)]
        save_result("fixture-construction-memory", dict(scope="DISPOSABLE_FIXTURE_ONLY", cases=rows))
        self.assertEqual([row["exit"] for row in rows], [1, 0, 1])
        self.assertTrue(all(row["budget_bytes"] == 67108864 for row in rows))
        self.assertLessEqual(rows[1]["peak_bytes"], 67108864)
        for row in (rows[0], rows[2]):
            self.assertGreater(row["peak_bytes"], 67108864)
            self.assertEqual(row["refusal"],
                             "process peak memory exceeds frozen bound; no publication authorised")

    def test_constructor_preserves_argv_streams_exit_and_signal(self):
        marker = "literal argument ; $() with spaces"
        code = "import sys; assert sys.argv[1] == " + repr(marker) + "; " \
               "sys.stdout.buffer.write(b'out\\x00\\xff'); " \
               "sys.stderr.buffer.write(b'err\\x00\\xfe'); sys.exit(23)"
        result = run_fixture_constructor([sys.executable, "-B", "-c", code, marker])
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (23, b"out\x00\xff", b"err\x00\xfe"))
        signalled = run_fixture_constructor([sys.executable, "-B", "-c",
                    "import os,signal; os.kill(os.getpid(),signal.SIGTERM)"])
        self.assertEqual(signalled.returncode, -signal.SIGTERM)

    def test_timeout_stops_constructor_and_pipe_holding_descendant(self):
        code = r'''
import json, os, subprocess, sys, time
descendant = subprocess.Popen([sys.executable, "-B", "-c", "import time; time.sleep(30)"])
print(json.dumps(dict(group=os.getpgrp(), pids=[os.getpid(), descendant.pid])), flush=True)
sys.stderr.write("constructor-ready\n"); sys.stderr.flush()
time.sleep(30)
'''
        with self.assertRaises(subprocess.TimeoutExpired) as caught:
            run_fixture_constructor([sys.executable, "-B", "-c", code], timeout=5)
        observed = json.loads(caught.exception.output)
        self.assertIn(b"constructor-ready\n", caught.exception.stderr)
        self.assertNotEqual(observed["group"], os.getpgrp())
        def running(pid):
            try:
                state = next(line for line in Path(f"/proc/{pid}/status").read_text().splitlines()
                             if line.startswith("State:"))
            except (FileNotFoundError, ProcessLookupError):
                return False
            return state.split()[1] not in ("Z", "X")
        try:
            deadline = time.monotonic() + 2
            while any(running(pid) for pid in observed["pids"]) and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertFalse(any(running(pid) for pid in observed["pids"]),
                             "timed-out constructor left a running descendant")
            save_result("fixture-construction-timeout", dict(
                scope="DISPOSABLE_FIXTURE_ONLY", running_descendants=0,
                stdout=caught.exception.output, stderr=caught.exception.stderr))
        finally:
            try:
                os.killpg(observed["group"], signal.SIGKILL)
            except ProcessLookupError:
                pass

    def _observe_termination(self, process, read_text=None):
        """Run the timeout test's own observation on this process, not on its constructor's."""
        expired = subprocess.TimeoutExpired("constructed", 5, stderr=b"constructor-ready\n",
                    output=json.dumps(dict(group=process.pid, pids=[process.pid])).encode())
        with mock.patch.dict(globals(), run_fixture_constructor=mock.Mock(side_effect=expired),
                             save_result=mock.Mock()):
            with mock.patch.object(Path, "read_text", read_text or Path.read_text):
                self.test_timeout_stops_constructor_and_pipe_holding_descendant()

    def test_termination_observation_separates_exit_survival_and_unknown(self):
        def start():
            process = subprocess.Popen([sys.executable, "-I", "-S", "-c", "import time; time.sleep(30)"],
                                       start_new_session=True)
            self.addCleanup(process.wait); self.addCleanup(process.kill)
            return process

        gone = start(); gone.kill(); gone.wait()
        self._observe_termination(gone)

        leaving, errors = start(), []
        def exits_between_open_and_read(path):
            with open(path) as status:
                leaving.kill(); leaving.wait()
                try:
                    return status.read()
                except OSError as exc:
                    errors.append(exc.errno); raise
        self._observe_termination(leaving, exits_between_open_and_read)
        self.assertEqual(errors[0], errno.ESRCH)

        with self.assertRaisesRegex(AssertionError, "left a running descendant"):
            self._observe_termination(start())

        def unreadable(path):
            raise PermissionError(errno.EACCES, "constructed unreadable status")
        with self.assertRaises(PermissionError):
            self._observe_termination(start(), unreadable)


class HostIndependentControls(unittest.TestCase):
    def test_command_allowlist_refuses_writers_without_host_execution(self):
        self.assertIsNotNone(ADAPTER)
        for command in ("--rotate-canonical-state", "--recover-canonical-state", "--resume-controller",
                        "--invalidate-continuity", "--read-resume-state", "--observe-current-continuity"):
            with self.subTest(command=command):
                with self.assertRaises(ADAPTER.ContinuityTransportError) as caught:
                    ADAPTER.call_readonly_v1(OWNER, repository="unused", sources=(), arguments=(command, "fixture"))
                self.assertEqual(caught.exception.code, "CONTINUITY_TRANSPORT_COMMAND_REFUSED")
                self.assertIsNone(caught.exception.returncode)

    def test_exact_source_population_rejects_omissions_extras_and_foreign_paths(self):
        self.assertIsNotNone(ADAPTER)
        sources = tuple((str(SCRIPTS / name), (SCRIPTS / name).read_bytes()) for name in NAMES)
        for bad in ((), sources[:-1], sources + sources[:1], list(sources),
                    ((str(ROOT / NAMES[0]), sources[0][1]),) + sources[1:]):
            with self.subTest(population=len(bad)):
                with self.assertRaises(ADAPTER.ContinuityTransportError):
                    ADAPTER._sources(OWNER, bad, SCRIPTS)

    def test_windows_and_missing_host_tool_are_typed_refusals(self):
        self.assertIsNotNone(ADAPTER)
        with mock.patch.object(sys, "platform", "win32"):
            with self.assertRaises(ADAPTER.ContinuityTransportError) as caught:
                ADAPTER.call_readonly_v1(OWNER, repository="unused", sources=(), arguments=("--current-controller",))
        self.assertEqual(caught.exception.code, "CONTINUITY_TRANSPORT_UNSUPPORTED_HOST")
        with mock.patch.object(Path, "resolve", side_effect=FileNotFoundError("constructed absent tool")):
            with self.assertRaises(ADAPTER.ContinuityTransportError) as caught:
                ADAPTER._trusted("bwrap")
        self.assertEqual(caught.exception.code, "CONTINUITY_TRANSPORT_UNAVAILABLE")


class TransportControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_host()
        # Execution fixtures stay outside workspace synchronisation. A source
        # synchronizer replacing an inode is correctly a custody refusal, not a
        # transport regression. Durable observations still use EVIDENCE.
        cls.temp = tempfile.TemporaryDirectory(prefix="r0035-transport-controls-", dir="/tmp")
        cls.base = Path(cls.temp.name)
        cls.fixture = FIXTURES.Fixture(persistent_repo=cls.base / "legacy")
        cls.checkout = cls.base / "source-checkout"
        cls.source_dir = cls.checkout / "skills/implementaudit/scripts"
        cls.source_dir.mkdir(parents=True)
        for name in NAMES:
            shutil.copy2(SCRIPTS / name, cls.source_dir / name)
        cls.adapter_path = cls.checkout / "scripts/work-graph-continuity-transport.py"
        cls.adapter_path.parent.mkdir()
        if TRANSPORT.exists():
            shutil.copy2(TRANSPORT, cls.adapter_path)
            cls.transport = load("r0035_transport_under_test", cls.adapter_path)
        else:
            cls.transport = None
        cls.sources = tuple((str(cls.source_dir / name), (cls.source_dir / name).read_bytes())
                            for name in NAMES)

    @classmethod
    def tearDownClass(cls):
        cls.fixture.close()
        cls.temp.cleanup()

    def call(self, *arguments, sources=None, repository=None):
        self.assertIsNotNone(self.transport, "sealed six-source continuity transport is not implemented")
        return self.transport.call_readonly_v1(OWNER, repository=str(repository or self.fixture.repo),
                  sources=self.sources if sources is None else sources, arguments=tuple(arguments))

    def test_01_old_transport_reopens_the_wrong_companion_path(self):
        # Preserve the exact historical two-source failure at its original bytes.
        # The captured current launcher has a separately bound refusal below.
        with tempfile.TemporaryDirectory(dir=self.base) as temporary:
            root = Path(temporary)
            claim = (ROOT / "fixtures/work-graph-continuity/claim-run-pre-captured-v1.sh").read_bytes()
            validate = (SCRIPTS / NAMES[1]).read_bytes()
            self.assertEqual((len(claim), hashlib.sha256(claim).hexdigest()),
                             (17368, "50e2417a05007b34f38417fb891c8e6f806c7df25d008659939f2dc08b2a0383"))
            self.assertEqual((len(validate), hashlib.sha256(validate).hexdigest()),
                             (61001, "d8b046b5417dce13ed66a5ac5fffaf3d18fae40c97d42aef8b38470500d575a6"))
            (root / NAMES[0]).write_bytes(claim)
            (root / NAMES[1]).write_bytes(validate)
            command = ["/usr/bin/bash", "-c", OWNER._NATIVE_R0011_CHILD_BOOTSTRAP,
                       "implementaudit-r0035-current", str(root / NAMES[0]), str(root / NAMES[1]),
                       hashlib.sha256(claim).hexdigest(), hashlib.sha256(validate).hexdigest(),
                       "--require-current-continuity", FIXTURES.CONTROLLER]
            run = subprocess.run(command, cwd=self.fixture.repo, env={"PATH": "/usr/bin:/bin",
                                  "PYTHONDONTWRITEBYTECODE": "1"}, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, timeout=30, check=False)
            self.assertEqual(run.returncode, 2)
            self.assertIn(b"./claim-run-rotation.py", run.stderr)
            save_result("old-transport-preimage", dict(argv=command, returncode=run.returncode,
                                                       stdout=run.stdout, stderr=run.stderr))

    def test_01b_selected_captured_shell_refuses_missing_companion(self):
        # The exact captured-launcher specimen must refuse before companion execution.
        # This is separate from the historical Python missing-file exit above.
        with tempfile.TemporaryDirectory(dir=self.base) as temporary:
            root = Path(temporary)
            claim = (ROOT / "fixtures/work-graph-continuity/claim-run-captured-v1.sh").read_bytes()
            validate = (SCRIPTS / NAMES[1]).read_bytes()
            self.assertEqual((len(claim), hashlib.sha256(claim).hexdigest()),
                             (21636, "35232762fdd76d000bcca774a0f6f53f3d26dfb9229d9795d397b81d7ef8483e"))
            (root / NAMES[0]).write_bytes(claim)
            (root / NAMES[1]).write_bytes(validate)
            command = ["/usr/bin/bash", "-c", OWNER._NATIVE_R0011_CHILD_BOOTSTRAP,
                       "implementaudit-r0035-current", str(root / NAMES[0]), str(root / NAMES[1]),
                       hashlib.sha256(claim).hexdigest(), hashlib.sha256(validate).hexdigest(),
                       "--require-current-continuity", FIXTURES.CONTROLLER]
            run = subprocess.run(command, cwd=self.fixture.repo, env={"PATH": "/usr/bin:/bin",
                                  "PYTHONDONTWRITEBYTECODE": "1"}, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, timeout=30, check=False)
            self.assertEqual(run.returncode, 1)
            self.assertEqual(run.stdout, b"")
            self.assertIn(b"claim-run.sh: companion source ", run.stderr)
            self.assertIn(b"No such file or directory: 'claim-run-rotation.py'", run.stderr)
            save_result("current-transport-missing-companion", dict(argv=command, returncode=run.returncode,
                                                       stdout=run.stdout, stderr=run.stderr))

    def test_02_legacy_owner_outputs_and_repository_bytes_are_preserved(self):
        before = snapshot(self.fixture.repo)
        prior_closure = None
        for arguments in (("--current-controller",),
                          ("--require-current-continuity", FIXTURES.CONTROLLER),
                          ("--verify-resume-receipt", self.fixture.receipt)):
            with self.subTest(command=arguments[0]):
                expected = self.fixture.claim(*arguments)
                observed = self.call(*arguments)
                save_result("legacy-" + arguments[0][2:], observed)
                self.assertEqual(observed["returncode"], expected.returncode, observed["stderr"].decode())
                self.assertEqual(observed["stdout"], expected.stdout)
                self.assertEqual(observed["stderr"], expected.stderr)
                self.assertEqual(observed["returncode"], 0)
                closure = observed["closure"]
                self.assertEqual(closure["schema"], "implementaudit.continuity-source-closure.v2")
                self.assertEqual(closure["repository"], str(self.fixture.repo))
                self.assertEqual(tuple(row["name"] for row in closure["members"]), NAMES)
                self.assertTrue(all(row["readonly"] and row["links"] == 1
                                    and row["seals"] == 15 for row in closure["members"]))
                self.assertEqual(closure["startup"], dict(profile="ISOLATED_CPYTHON_V1", isolated=True,
                                                        no_site=True, dont_write_bytecode=True))
                if prior_closure is not None:
                    self.assertEqual(closure, prior_closure, "closure identity includes ephemeral process state")
                prior_closure = closure
        self.assertEqual(snapshot(self.fixture.repo), before,
                         "readonly transport changed refs, objects, leases, or run/source state")

    def test_03_exact_readonly_command_domain(self):
        # A future broad pass-through must not expose any writer or extra argv.
        bad = [(), ("--current-controller", FIXTURES.CONTROLLER),
               ("--current-controller", "extra", "extra"),
               ("--require-current-continuity",), ("--verify-resume-receipt",),
               ("--require-current-continuity", FIXTURES.CONTROLLER, "extra"),
               ("--verify-resume-receipt", self.fixture.receipt, "extra"),
               ("--require-current-continuity", "--rotate-canonical-state"),
               ("--verify-resume-receipt", "not-a-receipt")]
        bad += [(command, FIXTURES.CONTROLLER) for command in
                ("--rotate-canonical-state", "--recover-canonical-state", "--resume-controller",
                 "--invalidate-continuity", "--read-resume-state", "--read-current-state",
                 "--observe-current-continuity", "--controller")]
        before = snapshot(self.fixture.repo)
        for arguments in bad:
            with self.subTest(arguments=arguments):
                with self.assertRaises(self.transport.ContinuityTransportError) as caught:
                    self.call(*arguments)
                self.assertEqual(caught.exception.code, "CONTINUITY_TRANSPORT_COMMAND_REFUSED")
        self.assertEqual(snapshot(self.fixture.repo), before)

    def test_04_population_aliases_and_unqualified_bytes_refuse(self):
        foreign = self.base / "foreign.py"
        foreign.write_bytes(self.sources[2][1])
        bad = [self.sources[:-1], self.sources + (self.sources[0],),
               self.sources[:2] + ((str(foreign), self.sources[2][1]),) + self.sources[3:],
               self.sources[:2] + ((self.sources[2][0], self.sources[2][1] + b"\n"),) + self.sources[3:],
               list(self.sources)]
        for sources in bad:
            with self.subTest(population=repr(sources)[:120]):
                with self.assertRaises(self.transport.ContinuityTransportError):
                    self.call("--current-controller", sources=sources)
        for name in ("claim-run-rotation.py", "canonical_custody.py"):
            path = self.source_dir / name
            original = path.read_bytes()
            mode = path.stat().st_mode & 0o7777
            for kind in ("symlink", "hardlink", "mode"):
                with self.subTest(name=name, alias=kind):
                    try:
                        if kind == "symlink":
                            path.unlink(); path.symlink_to(foreign)
                        elif kind == "hardlink":
                            path.unlink(); os.link(foreign, path)
                        else:
                            path.chmod(mode ^ 0o111)
                        with self.assertRaises(self.transport.ContinuityTransportError):
                            self.call("--current-controller")
                    finally:
                        path.unlink()
                        path.write_bytes(original)
                        path.chmod(mode)

    def test_05_kernel_seals_are_enforced_and_descriptors_close(self):
        # Omitting WRITE/GROW/SHRINK/SEAL must allow one of these real kernel
        # mutations, even if the parent keeps reporting the expected digest.
        import fcntl
        original = subprocess.Popen
        seen = []
        def inspect(command, **kwargs):
            if Path(command[0]).name == "bwrap":
                for index, item in enumerate(command):
                    if item != "--file":
                        continue
                    fd = int(command[index + 1])
                    self.assertEqual(fcntl.fcntl(fd, 1034), 15)
                    for action in (lambda: os.pwrite(fd, b"x", 0),
                                   lambda: os.ftruncate(fd, 0),
                                   lambda: os.ftruncate(fd, os.fstat(fd).st_size + 1),
                                   lambda: fcntl.fcntl(fd, 1033, 0)):
                        with self.assertRaises(OSError) as caught:
                            action()
                        self.assertEqual(caught.exception.errno, errno.EPERM)
                    seen.append(fd)
            return original(command, **kwargs)
        with mock.patch.object(subprocess, "Popen", side_effect=inspect):
            result = self.call("--current-controller")
        self.assertEqual(result["returncode"], 0, result["stderr"])
        self.assertEqual(len(seen), 8, "six owner sources and two isolated-startup wrappers must be sealed")
        observation = json.loads(result["transport_stderr"].split(b"\t", 1)[1])
        self.assertEqual(tuple(row["name"] for row in observation["startup_members"]), ("python", "python3"))
        self.assertTrue(all(row["readonly"] and row["links"] == 1 and row["mode"] == 0o755
                            for row in observation["startup_members"]))
        save_result("kernel-source-and-startup-seals", result)
        for fd in seen:
            with self.assertRaises(OSError) as caught:
                os.fstat(fd)
            self.assertEqual(caught.exception.errno, errno.EBADF)

    def test_06_source_parent_replacement_does_not_redirect_nested_reads(self):
        original = subprocess.Popen
        parent = self.source_dir.parents[1]
        retained = parent.with_name("skills-retained")
        fired = []
        def replace(command, **kwargs):
            if Path(command[0]).name == "bwrap":
                parent.rename(retained)
                self.source_dir.mkdir(parents=True)
                for name in NAMES:
                    (self.source_dir / name).write_text("SOURCE_REPLACEMENT_EXECUTED\n")
                fired.append(True)
            return original(command, **kwargs)
        try:
            with mock.patch.object(subprocess, "Popen", side_effect=replace):
                with self.assertRaises(self.transport.ContinuityTransportError) as caught:
                    self.call("--require-current-continuity", FIXTURES.CONTROLLER)
            self.assertEqual(fired, [True])
            self.assertEqual(caught.exception.returncode, 0, caught.exception.stderr)
            self.assertEqual(caught.exception.stdout.decode().strip(), self.fixture.receipt)
            self.assertNotIn(b"SOURCE_REPLACEMENT_EXECUTED", caught.exception.stderr)
        finally:
            if fired:
                shutil.rmtree(parent)
                retained.rename(parent)

    def test_07_repository_replacement_refuses_after_held_cwd_execution(self):
        original = subprocess.Popen
        repo = self.fixture.repo
        retained = repo.with_name("legacy-retained")
        fired = []
        def replace(command, **kwargs):
            if Path(command[0]).name == "bwrap":
                repo.rename(retained)
                repo.mkdir()
                fired.append(True)
            return original(command, **kwargs)
        try:
            with mock.patch.object(subprocess, "Popen", side_effect=replace):
                with self.assertRaises(self.transport.ContinuityTransportError) as caught:
                    self.call("--require-current-continuity", FIXTURES.CONTROLLER)
            self.assertEqual(fired, [True])
            self.assertEqual(caught.exception.returncode, 0, caught.exception.stderr)
            self.assertEqual(caught.exception.code, "CONTINUITY_TRANSPORT_SOURCE_CHANGED")
        finally:
            if fired:
                repo.rmdir()
                retained.rename(repo)

    def test_08_unsupported_host_and_missing_bwrap_refuse_before_execution(self):
        with mock.patch.object(sys, "platform", "win32"):
            with self.assertRaises(self.transport.ContinuityTransportError) as caught:
                self.call("--current-controller")
        self.assertEqual(caught.exception.code, "CONTINUITY_TRANSPORT_UNSUPPORTED_HOST")
        original = Path.resolve
        def absent(path, *args, **kwargs):
            if str(path) == "/usr/bin/bwrap":
                raise FileNotFoundError("constructed missing host bwrap")
            return original(path, *args, **kwargs)
        with mock.patch.object(Path, "resolve", new=absent):
            with self.assertRaises(self.transport.ContinuityTransportError) as caught:
                self.call("--current-controller")
        self.assertEqual(caught.exception.code, "CONTINUITY_TRANSPORT_UNAVAILABLE")
        self.assertIsNone(caught.exception.returncode)

    def test_09_currentness_drift_and_owner_stderr_are_preserved(self):
        state = self.fixture.run_root / "STATE.md"
        raw = state.read_bytes()
        try:
            state.write_bytes(raw + b"\nchanged after receipt\n")
            result = self.call("--require-current-continuity", FIXTURES.CONTROLLER)
            self.assertNotEqual(result["returncode"], 0)
            self.assertEqual(result["stdout"], b"")
        finally:
            state.write_bytes(raw)
        marker_ref = "refs/implementaudit/current-generation-migrations/" + FIXTURES.CONTROLLER
        try:
            self.fixture.malformed_marker()
            expected = self.fixture.claim("--require-current-continuity", FIXTURES.CONTROLLER)
            observed = self.call("--require-current-continuity", FIXTURES.CONTROLLER)
            self.assertNotEqual(observed["returncode"], 0)
            self.assertTrue(observed["stderr"])
            self.assertEqual((observed["returncode"], observed["stdout"], observed["stderr"]),
                             (expected.returncode, expected.stdout, expected.stderr))
            save_result("owner-refusal-with-stderr", observed)
        finally:
            self.fixture.git("update-ref", "-d", marker_ref)

    def test_10_cwd_alias_and_foreign_repository_refuse(self):
        link = self.base / "repository-alias"
        link.symlink_to(self.fixture.repo, target_is_directory=True)
        for repository in (link, self.fixture.run_root):
            with self.subTest(repository=repository):
                with self.assertRaises(self.transport.ContinuityTransportError):
                    self.call("--current-controller", repository=repository)

    def test_11_nested_python_ignores_repository_cwd_modules(self):
        exercise_python_startup(self, "legacy", self.fixture.receipt)


class MigratedControls(unittest.TestCase):
    call = TransportControls.call

    @classmethod
    def setUpClass(cls):
        require_host()
        import signal
        import time

        fixture_directory = Path(tempfile.mkdtemp(prefix="r0035-transport-migrated-", dir="/tmp"))
        retirement = dict(confirmed=True, retained=False, cleaned=False,
                          group_observed=False, direct_reaped=False, unreaped_child=None)
        # Retain an unconfirmed handle on this selected class so Popen's
        # destructor cannot silently release the unreaped PID/PGID anchor.
        cls._constructor_retirement = retirement

        def cleanup_fixture():
            if retirement["cleaned"] or retirement["retained"] or not retirement["confirmed"]:
                return
            shutil.rmtree(fixture_directory)
            retirement["cleaned"] = True

        cls.addClassCleanup(cleanup_fixture)

        def construct_fixture(arguments):
            # Spawn from a lightweight parent; an exec-only relay would retain
            # the process-history peak that the unchanged rotation owner checks.
            relay = (
                "import os,signal,subprocess,sys\n"
                "child=subprocess.run(sys.argv[1:],check=False)\n"
                "code=child.returncode\n"
                "if code < 0:\n"
                "    signum=-code\n"
                "    if signum not in (signal.SIGKILL,signal.SIGSTOP):\n"
                "        signal.signal(signum,signal.SIG_DFL)\n"
                "    os.kill(os.getpid(),signum)\n"
                "    os._exit(128+signum)\n"
                "raise SystemExit(code)\n")

            class FixtureInterrupted(BaseException):
                pass

            child = None
            work_deadline = None
            streams = []
            prior = {}
            interrupted = []
            anchor = None
            ownership_lost = False
            built = None
            output = error = b""
            failures = {name: [] for name in ("work", "retirement", "receiving", "diagnostic",
                                               "capture_close", "handler_restore")}
            last_group = None
            incomplete = None
            stranded = False
            stdout_path = fixture_directory / "constructor.stdout"
            stderr_path = fixture_directory / "constructor.stderr"

            def record_interrupt(signum, _frame):
                # Recording cannot raise through Popen before its handle exists,
                # or abandon cleanup when another interrupt arrives.
                if not interrupted:
                    interrupted.append(signum)

            def remaining(deadline):
                value = deadline - time.monotonic()
                if value <= 0:
                    raise TimeoutError("fixture lifecycle deadline expired")
                return value

            def process_stat(pid, deadline):
                remaining(deadline)
                raw = (Path("/proc") / str(pid) / "stat").read_bytes()
                remaining(deadline)
                split = raw.rfind(b")")
                fields = raw[split + 2:].split()
                if split < 0 or len(fields) < 20 or int(raw.split(b"(", 1)[0]) != pid:
                    raise RuntimeError("incomplete fixture process observation")
                return dict(pid=pid, state=fields[0].decode("ascii"), parent=int(fields[1]),
                            group=int(fields[2]), session=int(fields[3]), start=int(fields[19]))

            def identity(row):
                return tuple(row[key] for key in ("pid", "parent", "group", "session", "start"))

            def owned_anchor(deadline):
                nonlocal anchor, ownership_lost
                remaining(deadline)
                if ownership_lost:
                    raise RuntimeError("fixture relay is no longer an owned unreaped child")
                try:
                    observed = os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                except ChildProcessError:
                    ownership_lost = True
                    raise RuntimeError("fixture relay is no longer an owned unreaped child")
                remaining(deadline)
                row = process_stat(child.pid, deadline)
                if (row["parent"], row["group"], row["session"]) != (os.getpid(), child.pid, child.pid):
                    ownership_lost = True
                    raise RuntimeError("fixture relay parent/group/session identity changed")
                if anchor is None:
                    anchor = identity(row)
                elif identity(row) != anchor:
                    ownership_lost = True
                    raise RuntimeError("fixture relay identity changed")
                return row, observed

            def group_observation(deadline):
                owned_anchor(deadline)
                members = {}
                remaining(deadline)
                paths = list(Path("/proc").iterdir())
                remaining(deadline)
                for path in paths:
                    remaining(deadline)
                    if not path.name.isdecimal():
                        continue
                    # A vanished or unreadable enumerated PID invalidates this
                    # pass; it is never interpreted as a complete empty group.
                    row = process_stat(int(path.name), deadline)
                    if row["group"] == child.pid:
                        if row["session"] != child.pid:
                            raise RuntimeError("fixture group/session identity changed")
                        members[row["pid"]] = row
                owned_anchor(deadline)
                if child.pid not in members:
                    raise RuntimeError("fixture relay missing from complete group observation")
                remaining(deadline)
                return members

            def kill_owned_group(deadline):
                owned_anchor(deadline)
                remaining(deadline)
                os.killpg(child.pid, signal.SIGKILL)
                remaining(deadline)

            def receive(stream, deadline):
                remaining(deadline)
                stream.seek(0)
                chunks = []
                while True:
                    remaining(deadline)
                    raw = stream.read(65536)
                    remaining(deadline)
                    if not raw:
                        return b"".join(chunks)
                    chunks.append(raw)

            try:
                try:
                    stdout = stdout_path.open("w+b"); streams.append(stdout)
                    stderr = stderr_path.open("w+b"); streams.append(stderr)
                    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
                        prior[signum] = signal.getsignal(signum)
                        if prior[signum] != signal.SIG_IGN:
                            signal.signal(signum, record_interrupt)
                    if interrupted:
                        raise FixtureInterrupted(interrupted[0])
                    child = subprocess.Popen([sys.executable, "-B", "-c", relay, *arguments],
                        stdout=stdout, stderr=stderr,
                        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), start_new_session=True)
                    retirement["unreaped_child"] = child
                    retirement["confirmed"] = False
                    work_deadline = time.monotonic() + 45
                    while True:
                        if interrupted:
                            raise FixtureInterrupted(interrupted[0])
                        if time.monotonic() >= work_deadline:
                            raise subprocess.TimeoutExpired(arguments, 45)
                        _, observed = owned_anchor(work_deadline)
                        if observed is not None:
                            break
                        time.sleep(min(0.05, remaining(work_deadline)))
                except BaseException as caught:
                    if (isinstance(caught, TimeoutError) and work_deadline is not None
                            and time.monotonic() >= work_deadline):
                        caught = subprocess.TimeoutExpired(arguments, 45)
                    failures["work"].append(caught)

                if child is not None:
                    cleanup_deadline = time.monotonic() + 5
                    previous = None
                    signaled = False
                    try:
                        # Never poll/communicate/wait before reconciliation.
                        # The owned unreaped relay reserves this PID/PGID.
                        while True:
                            remaining(cleanup_deadline)
                            if failures["work"] and not signaled:
                                kill_owned_group(cleanup_deadline)
                                signaled = True
                            try:
                                members = group_observation(cleanup_deadline)
                            except (OSError, ValueError, RuntimeError) as caught:
                                incomplete = repr(caught)
                                previous = None
                                if ownership_lost:
                                    raise
                            else:
                                last_group = members
                                executing = [row for row in members.values() if row["state"] not in ("Z", "X")]
                                if executing:
                                    stranded = stranded or not failures["work"]
                                    kill_owned_group(cleanup_deadline)
                                    signaled = True
                                    previous = None
                                elif members == previous:
                                    owned_anchor(cleanup_deadline)
                                    retirement["group_observed"] = True
                                    code = child.wait(timeout=remaining(cleanup_deadline))
                                    retirement["direct_reaped"] = True
                                    retirement["unreaped_child"] = None
                                    remaining(cleanup_deadline)
                                    retirement["confirmed"] = True
                                    break
                                else:
                                    previous = members
                            time.sleep(min(0.02, remaining(cleanup_deadline)))
                    except BaseException as caught:
                        failures["retirement"].append(caught)

                    if retirement["confirmed"]:
                        try:
                            output = receive(stdout, cleanup_deadline)
                            error = receive(stderr, cleanup_deadline)
                            built = subprocess.CompletedProcess(arguments, code, output, error)
                            if stranded and code == 0 and not failures["work"]:
                                failures["work"].append(RuntimeError(
                                    "fixture constructor stranded an executing descendant"))
                        except BaseException as caught:
                            failures["receiving"].append(caught)
            finally:
                # No I/O or restoration error can skip the later cancellation
                # decision. Keep distinct outcomes instead of relabeling them.
                for stream in streams:
                    try:
                        stream.close()
                    except BaseException as caught:
                        failures["capture_close"].append(caught)
                for signum, disposition in prior.items():
                    try:
                        signal.signal(signum, disposition)
                    except BaseException as caught:
                        failures["handler_restore"].append(caught)

            for caught in failures["work"]:
                if isinstance(caught, subprocess.TimeoutExpired):
                    caught.output, caught.stderr = output, error
            retirement["retained"] = (not retirement["confirmed"] or bool(interrupted)
                or any(failures.values()) or built is not None and built.returncode != 0)
            try:
                record = dict(confirmed=retirement["confirmed"], retained=retirement["retained"],
                    group_observed_nonwriting=retirement["group_observed"],
                    direct_relay_reaped=retirement["direct_reaped"],
                    relay_pid=None if child is None else child.pid, anchor=anchor,
                    last_group_observation=last_group, last_incomplete_observation=incomplete,
                    observation="TWO_STABLE_COMPLETE_GROUP_CENSUSES_ONLY_Z_OR_X_BEFORE_DIRECT_REAP",
                    other_zombies="OBSERVED_NON_WRITING_NOT_CLAIMED_REAPED",
                    stranded_members_observed=stranded,
                    outcomes={name: [repr(value) for value in values] for name, values in failures.items()},
                    pending_signals=list(interrupted), stdout=str(stdout_path), stderr=str(stderr_path))
                (fixture_directory / "constructor-retirement.json").write_text(json.dumps(record, indent=2) + "\n")
            except BaseException as caught:
                failures["diagnostic"].append(caught)
                retirement["retained"] = True

            # The final decision follows handler restoration and guarded close /
            # diagnostic operations. Failed or cancelled construction retains its
            # captures, so rmtree cannot mask either failure or signal replay.
            if interrupted:
                retirement["retained"] = True
                try:
                    print("fixture construction interrupted; retained " + str(fixture_directory)
                          + "; outcomes=" + repr({name: [repr(x) for x in values]
                                                   for name, values in failures.items()}),
                          file=sys.stderr, flush=True)
                except BaseException:
                    pass
                try:
                    signal.raise_signal(interrupted[0])
                except (KeyboardInterrupt, SystemExit):
                    raise
                except BaseException as caught:
                    raise FixtureInterrupted(interrupted[0]) from caught
                raise FixtureInterrupted(interrupted[0])
            errors = [value for values in failures.values() for value in values]
            if errors:
                primary = errors[0]
                for name, values in failures.items():
                    for value in values:
                        if value is not primary:
                            primary.add_note(name + ": " + repr(value))
                primary.add_note("fixture and captures retained at " + str(fixture_directory))
                raise primary
            return built

        # Keep fixture construction in its own ordinary process: the unchanged
        # rotation owner enforces a 64-MiB peak budget, while this test runner has
        # already imported the large operational reader. Do not weaken that gate.
        construction = r'''
import sys
sys.dont_write_bytecode=True
import importlib.util,json,pathlib
spec=importlib.util.spec_from_file_location("constructed_owner_fixture",sys.argv[1])
fixture=importlib.util.module_from_spec(spec); sys.modules[spec.name]=fixture; spec.loader.exec_module(fixture)
fixture.POST=pathlib.Path(sys.argv[3])
subject=fixture.RealHelperIntegration(); subject.persistent_repo=pathlib.Path(sys.argv[2])
try:
    subject.setUp(); rotated=subject.rotate()
    if rotated["status"]!="ROTATED": raise RuntimeError("fixture did not migrate")
    print(json.dumps(dict(repo=str(subject.fixture.repo),run_root=str(subject.fixture.run_root),receipt=rotated["receipt_token"])))
finally:
    subject.doCleanups()
'''
        arguments = [sys.executable, "-B", "-c", construction,
                     str(ROOT / "fixtures/canonical-state-rotation/claim_transaction_test.py"),
                     str(fixture_directory / "repo"), str(SCRIPTS)]
        built = construct_fixture(arguments)
        if built.returncode:
            raise AssertionError(built.stderr.decode())
        data = json.loads(built.stdout)
        cls.fixture = FIXTURES.Fixture.__new__(FIXTURES.Fixture)
        cls.fixture.directory = None
        cls.fixture.repo = Path(data["repo"])
        cls.fixture.scripts = cls.fixture.repo / "skills/implementaudit/scripts"
        cls.fixture.run_root = Path(data["run_root"])
        cls.receipt = data["receipt"]
        cls.source_dir = cls.fixture.scripts
        # The owner's fixture uses copyfile; restore canonical Git source modes
        # in this disposable checkout before the transport's observation starts.
        for name in NAMES:
            shutil.copystat(SCRIPTS / name, cls.source_dir / name)
        adapter = cls.fixture.repo / "scripts/work-graph-continuity-transport.py"
        adapter.parent.mkdir()
        shutil.copy2(TRANSPORT, adapter)
        cls.transport = load("r0035_transport_migrated_under_test", adapter)
        cls.sources = tuple((str(cls.source_dir / name), (cls.source_dir / name).read_bytes())
                            for name in NAMES)

    def test_11_actual_migrated_owners_use_the_closed_readonly_siblings(self):
        before = snapshot(self.fixture.repo)
        original = subprocess.Popen
        trace = EVIDENCE / "migrated-require.trace"
        tracing = os.environ.get("R0035_TRANSPORT_TRACE") == "1"
        def traced(command, **kwargs):
            if tracing and Path(command[0]).name == "bwrap":
                command = ["/usr/bin/strace", "-f", "-yy", "-s", "1024", "-o", str(trace),
                           "-e", "trace=openat,execve", *command]
            return original(command, **kwargs)
        for arguments in (("--current-controller",),
                          ("--require-current-continuity", FIXTURES.CONTROLLER),
                          ("--verify-resume-receipt", self.receipt)):
            expected = self.fixture.claim(*arguments)
            with mock.patch.object(subprocess, "Popen", side_effect=traced):
                result = self.call(*arguments)
            self.assertEqual((result["returncode"], result["stdout"], result["stderr"]),
                             (expected.returncode, expected.stdout, expected.stderr), result["stderr"])
            self.assertEqual(result["returncode"], 0)
            save_result("migrated-" + arguments[0][2:], result)
        # The last trace is verify: it traverses the same complete migrated
        # generation/archive source closure as require. Count actual open calls,
        # excluding paths merely mentioned in process argv or metadata JSON.
        if tracing:
            lines = trace.read_text().splitlines()
            for name in NAMES:
                count = sum("openat(" in line and '<' + str(self.source_dir / name) + '>' in line
                            for line in lines)
                self.assertGreaterEqual(count, 2, "no nested source read after bootstrap: " + name)
        self.assertEqual(snapshot(self.fixture.repo), before,
                         "migrated readonly reads changed Git, leases, or protected run bytes")

    def test_12_each_source_replaced_after_sealing_never_executes_changed_bytes(self):
        original = subprocess.Popen
        for index, name in enumerate(NAMES):
            with self.subTest(source=name):
                path, raw = self.sources[index]
                path = Path(path)
                mode = path.stat().st_mode & 0o7777
                fired = []
                def changed(command, **kwargs):
                    if Path(command[0]).name == "bwrap":
                        path.write_text("echo SOURCE_CHANGED_EXECUTED >&2; exit 93\n" if name.endswith(".sh")
                                        else "import sys; sys.stderr.write('SOURCE_CHANGED_EXECUTED'); sys.exit(93)\n")
                        fired.append(True)
                    return original(command, **kwargs)
                try:
                    with mock.patch.object(subprocess, "Popen", side_effect=changed):
                        with self.assertRaises(self.transport.ContinuityTransportError) as caught:
                            self.call("--require-current-continuity", FIXTURES.CONTROLLER)
                    self.assertEqual(fired, [True])
                    self.assertEqual(caught.exception.returncode, 0, caught.exception.stderr)
                    self.assertEqual(caught.exception.stdout.decode().strip(), self.receipt)
                    self.assertNotIn(b"SOURCE_CHANGED_EXECUTED", caught.exception.stderr)
                    save_result("changed-before-exec-" + name, dict(returncode=caught.exception.returncode,
                                stdout=caught.exception.stdout, stderr=caught.exception.stderr,
                                refusal_code=caught.exception.code))
                finally:
                    path.write_bytes(raw)
                    path.chmod(mode)

    def test_13_nested_python_ignores_repository_cwd_modules(self):
        exercise_python_startup(self, "migrated", self.receipt)



class CurrentCoreControls(unittest.TestCase):
    """Actual current-core ordinary reads; no native18 or original14 admission."""
    call = TransportControls.call

    @classmethod
    def setUpClass(cls):
        require_host()
        cls.temp = tempfile.TemporaryDirectory(prefix="current-core-read-controls-", dir="/tmp")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.base = Path(cls.temp.name)
        cls.fixture = FIXTURES.Fixture(seed_receipt=False, persistent_repo=cls.base / "repo",
                                       source_scripts=ROOT / "skills/implementaudit/scripts")
        cls.addClassCleanup(cls.fixture.close)
        cls.source_dir = cls.fixture.scripts
        cls.names = NAMES + ("canonical_rotation_inputs.py", "canonical_typed_pair.py", "read-canonical-pair.py")
        for name in cls.names:
            shutil.copy2(ROOT / "skills/implementaudit/scripts" / name, cls.source_dir / name)
        cls.fixture.write_state("G0001", "new-session")
        made = cls.fixture.claim("--resume-controller", FIXTURES.CONTROLLER,
                                 "--boundary", "new-session", "--epoch", "G0001")
        if made.returncode:
            raise AssertionError(made.stderr.decode())
        cls.fixture.receipt = made.stdout.decode().strip()
        scripts = cls.fixture.repo / "scripts"
        scripts.mkdir()
        for name in ("work-graph-continuity-transport.py", "operational-evidence.py",
                     "operational_query_policy.py"):
            shutil.copy2(ROOT / "scripts" / name, scripts / name)
        shutil.copy2(ROOT / "skills/implementaudit/scripts/compile-work-graph.py",
                     cls.source_dir / "compile-work-graph.py")
        cls.adapter_path = scripts / "work-graph-continuity-transport.py"
        cls.transport = load("current_core_transport_under_test", cls.adapter_path)
        cls.owner = load("current_core_receiving_owner", scripts / "operational-evidence.py")
        cls.sources = tuple((str(cls.source_dir / name), (cls.source_dir / name).read_bytes())
                            for name in cls.names)

    def test_actual_three_read_commands_match_direct_current_owner(self):
        before = snapshot(self.fixture.repo)
        for arguments in (("--current-controller",),
                          ("--require-current-continuity", FIXTURES.CONTROLLER),
                          ("--verify-resume-receipt", self.fixture.receipt)):
            with self.subTest(command=arguments[0]):
                direct = self.fixture.claim(*arguments)
                observed = self.call(*arguments)
                self.assertEqual((observed["returncode"], observed["stdout"], observed["stderr"]),
                                 (direct.returncode, direct.stdout, direct.stderr))
                self.assertEqual(observed["returncode"], 0)
                self.assertEqual(tuple(row["name"] for row in observed["closure"]["members"]), self.names)
                self.assertTrue(all(row["readonly"] and row["links"] == 1 and row["seals"] == 15
                                    for row in observed["closure"]["members"]))
                save_result("current-core-" + arguments[0][2:], observed)
        self.assertEqual(snapshot(self.fixture.repo), before)

    def test_unsupported_observe_and_writers_refuse_before_launch(self):
        before = snapshot(self.fixture.repo)
        for arguments in (("--observe-current-continuity",), ("--rotate-canonical-state",),
                          ("--resume-controller", FIXTURES.CONTROLLER), ("--controller", "new"),
                          ("--current-controller", "extra")):
            with self.subTest(arguments=arguments), mock.patch.object(subprocess, "Popen") as child:
                with self.assertRaises(self.transport.ContinuityTransportError) as caught:
                    self.call(*arguments)
                self.assertEqual(caught.exception.code, "CONTINUITY_TRANSPORT_COMMAND_REFUSED")
                child.assert_not_called()
        self.assertEqual(snapshot(self.fixture.repo), before)

    def test_exact_current_source_closure_has_no_windows_or_historical_credit(self):
        profiles = self.transport.source_profiles_for_helpers_v1(self.sources[0][1], self.sources[1][1])
        self.assertEqual(len(profiles), 1)
        self.assertTrue(all(row[3] is not None for row in profiles[0]))
        self.assertNotIn(profiles[0], self.transport.ORIGINAL14_SOURCE_PROFILES_V1)
        self.assertNotEqual(profiles[0], self.transport.SOURCE_PROFILE_V1)
        bad = [self.sources[:-1], self.sources + self.sources[:1], tuple(reversed(self.sources))]
        bad += [self.sources[:i] + ((path, raw + b"\n"),) + self.sources[i + 1:]
                for i, (path, raw) in enumerate(self.sources)]
        for sources in bad:
            with self.subTest(population=len(sources)), mock.patch.object(subprocess, "Popen") as child:
                with self.assertRaises(self.transport.ContinuityTransportError):
                    self.call("--current-controller", sources=sources)
                child.assert_not_called()

    def test_each_source_changed_after_sealing_is_not_executed_or_accepted(self):
        original = subprocess.Popen
        for name, (spelling, raw) in zip(self.names, self.sources):
            with self.subTest(source=name):
                path = Path(spelling); mode = path.stat().st_mode & 0o7777; fired = []
                def changed(command, **kwargs):
                    if Path(command[0]).name == "bwrap":
                        marker = (b"echo CORE_SOURCE_CHANGED_EXECUTED >&2; exit 93\n" if name.endswith(".sh")
                                  else b"raise RuntimeError('CORE_SOURCE_CHANGED_EXECUTED')\n")
                        path.write_bytes(marker + b" " * (len(raw) - len(marker)))
                        fired.append(True)
                    return original(command, **kwargs)
                try:
                    with mock.patch.object(subprocess, "Popen", side_effect=changed):
                        with self.assertRaises(self.transport.ContinuityTransportError) as caught:
                            self.call("--require-current-continuity", FIXTURES.CONTROLLER)
                    self.assertEqual(fired, [True])
                    self.assertEqual(caught.exception.code, "CONTINUITY_TRANSPORT_SOURCE_CHANGED")
                    self.assertEqual(caught.exception.returncode, 0, caught.exception.stderr)
                    self.assertEqual(caught.exception.stdout.decode().strip(), self.fixture.receipt)
                    self.assertNotIn(b"CORE_SOURCE_CHANGED_EXECUTED", caught.exception.stderr)
                finally:
                    path.write_bytes(raw); path.chmod(mode)

    def test_current_owner_ignores_cwd_python_source(self):
        exercise_python_startup(self, "current-core", self.fixture.receipt)

    def test_actual_posix_closure_is_received_at_fixed_current_paths(self):
        observed = self.call("--current-controller")
        raw = self.adapter_path.read_bytes()
        value = dict(schema="implementaudit.native-continuity-closure.v1", execution=observed["closure"],
                     transport=dict(path=str(self.adapter_path), bytes=len(raw),
                                    sha256=hashlib.sha256(raw).hexdigest(),
                                    mode=self.adapter_path.stat().st_mode & 0o7777))
        pair = dict(zip(("claim_sha256", "validate_sha256"),
                        (hashlib.sha256(raw).hexdigest() for _, raw in self.sources[:2])))
        compiler = self.source_dir / "compile-work-graph.py"
        self.owner._native_check_continuity_closure_v1(value, self.fixture.repo, compiler, pair)
        for edit in (lambda v: v["execution"]["members"].pop(),
                     lambda v: v["execution"]["members"][0].update(path="/foreign/claim-run.sh"),
                     lambda v: v["execution"]["members"][0].update(seals=0),
                     lambda v: v["execution"].update(custody="WINDOWS_HELD_FILES_V1")):
            mutant = json.loads(json.dumps(value)); edit(mutant)
            with self.assertRaises(self.owner.OperationalEvidenceError):
                self.owner._native_check_continuity_closure_v1(mutant, self.fixture.repo, compiler, pair)


if __name__ == "__main__":
    unittest.main(verbosity=2)
