"""Exact historical test inputs and physical engines; no current acceptance.

Only fixture construction selects these bytes. Acquisition never repairs or
restores a subject. Current source/engine refusal tests use ROOT explicitly.
"""
import atexit
import gzip
import hashlib
import importlib.util
import io
import json
from runpy import run_path
from pathlib import Path
import shutil
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
COLLECTION = ROOT / "test-support/work-graph-registry"
MANIFEST = json.loads((COLLECTION / "original117-manifest.json").read_bytes())
assert MANIFEST["source_commit"] == "cbb616cc7e0f9abafebe9bbdeee202ede7feb94e"
assert MANIFEST["scope"] == "HISTORICAL_INPUTS_ONLY_NOT_CURRENT_ACCEPTANCE"
# Previously unchanged files absent from the original fixture manifest.
# Retain exact cbb616cc bytes without editing that manifest or its source pins.
SUPPLEMENTAL = {
    # Pre-L4 exact body; the current packaged repo-state.sh gained interrupt-after-check.
    "skills/implementaudit/scripts/repo-state.sh": {
        "specimen": "shared-successor-retained/skills/implementaudit/scripts/repo-state.sh", "bytes": 22629,
        "sha256": "b2220d0627c5e66d106bb3ce8a9daafb5310b87643b9281d63db5a5aa886df3b", "mode": 0o644,
    },
    "skills/implementaudit/scripts/validate-phase.sh": {
        "specimen": "original117-validators/validate-phase.sh", "bytes": 45816,
        "sha256": "07b2e04ba9aefffc572ac9cf60ecddf88654a26590aaa045dadf464da7bc7dab", "mode": 0o755,
    },
    "skills/implementaudit/scripts/check-closure-surface.sh": {
        "specimen": "original117-validators/check-closure-surface.sh", "bytes": 94842,
        "sha256": "ba994fed1fb6c5d4688627bd31a577e7ce6fec5f6214fa3cc1093c9b70337ed7", "mode": 0o644,
    },
    "tests/validation-registry.test.sh": {
        "specimen": "original117-registry/tests/validation-registry.test.sh", "bytes": 3683,
        "sha256": "ac9459ec5485ae550251924f0e2365dec0ff86859e2b74fca44bebdcd752250e", "mode": 0o644,
    },
    "scripts/check-validation-registry.sh": {
        "specimen": "original117-registry/scripts/check-validation-registry.sh", "bytes": 2299,
        "sha256": "c7c6b0f26111c44c4caaf5e1ffc20979e48cc15ca83600f3fea16514e9d02fee", "mode": 0o644,
    },
    "scripts/run-work-graph-verifier.sh": {
        "specimen": "original117-runner/run-work-graph-verifier.sh", "bytes": 14452,
        "sha256": "532b06dbe91298bf71d44c88ecf20186adc93b4e3fb16ee2c4d12bc2edee45ff", "mode": 0o644,
    },
    "scripts/work-graph-completion.py": {
        "specimen": "original117-completion/work-graph-completion.py", "bytes": 27353,
        "sha256": "1a73009c7085c66797d9310258b2b1d723f304a0034cbc6a7ce16e1c97283b92", "mode": 0o644,
    },
}
# The original105 source tuple selected this exact runner before the default
# carrier descriptor repair. It remains separate from both original117 and
# current variable source bytes, and is selected only while building fixtures.
ORIGINAL105_RUNNER = dict(specimen="original105-runner/run-work-graph-verifier.sh",
    bytes=15266, sha256="6f6d2bdbcf8350d6b370d37a5e15f4ddb73d336b5bc42d941540f3269613150f")
ORIGINAL96_CLAIM_CHECKER = dict(
    specimen="composite-prefix23-before-evolved-docs/check-public-claim-boundaries.sh.gz",
    bytes=13010, sha256="7187805b0d8be133244dda1057339b828de41a2799fa4bb3f8a045e75438c9ee")
# Last-green integration source, 51416b2f, before the Evolved docs merge.
BOUNDED_HISTORICAL_PORTAL = dict(
    specimen="composite-prefix23-before-evolved-docs/portal-source.tar.gz",
    bytes=150273, sha256="fb484664547f782b2bf50e48facf07b7c75780fe781ea0dfbe21158c5b222d21")
ENGINE_NAMES = ("scripts/qualify-work-graph-verifier.py",
                "scripts/run-work-graph-verifier.sh",
                "skills/implementaudit/scripts/compile-work-graph.py",
                "scripts/qualify-work-graph-finite-leaf.py",
                "test-support/r5-verifier-scan-history/v12-source/scripts/qualify-work-graph-prefix.py",
                "test-support/r5-shared-successor-prefix-history/v16-source/scripts/qualify-work-graph-prefix.py",
                "test-support/r5-stage-b-compiler-c5-history/v20-source/scripts/qualify-work-graph-prefix.py",
                "scripts/qualify-work-graph-prefix.py")


def original(name):
    record = MANIFEST["files"][name] if name in MANIFEST["files"] else SUPPLEMENTAL[name]
    relative = Path(record["specimen"])
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("invalid historical specimen path")
    raw = (COLLECTION / relative).read_bytes()
    if len(raw) != record["bytes"] or hashlib.sha256(raw).hexdigest() != record["sha256"]:
        raise ValueError("historical specimen changed: " + name)
    return raw


def input_bytes(name):
    """Pinned historical specimens; all other inputs are current variable data."""
    return original(name) if name in MANIFEST["files"] or name in SUPPLEMENTAL else (ROOT / name).read_bytes()


def input_mode(name):
    if name in MANIFEST["files"] or name in SUPPLEMENTAL:
        return (MANIFEST["files"].get(name) or SUPPLEMENTAL[name])["mode"]
    return (ROOT / name).stat().st_mode & 0o777


def copy_input(name, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(input_bytes(name))
    destination.chmod(input_mode(name))


def copy_bounded_historical_portal(destination):
    """Materialize the pre-merge portal for a disposable historical positive."""
    source = BOUNDED_HISTORICAL_PORTAL
    with (COLLECTION / source["specimen"]).open("rb") as stream:
        raw = stream.read(source["bytes"] + 1)
    if len(raw) != source["bytes"] or hashlib.sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError("historical portal specimen changed")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        members = [item for item in archive.getmembers()
                   if item.name == "docs/portal" or item.name.startswith("docs/portal/")]
        archive.extractall(destination, members=members, filter="data")


def selected_input_bytes(name, expected):
    """Use retained specimens only for their explicit source selections."""
    if name == "scripts/run-work-graph-verifier.sh" and expected == ORIGINAL105_RUNNER["sha256"]:
        raw = (COLLECTION / ORIGINAL105_RUNNER["specimen"]).read_bytes()
        if len(raw) != ORIGINAL105_RUNNER["bytes"]:
            raise ValueError("fixture does not supply selected source pin: " + name)
    elif name == "scripts/check-public-claim-boundaries.sh" and expected == ORIGINAL96_CLAIM_CHECKER["sha256"]:
        with gzip.open(COLLECTION / ORIGINAL96_CLAIM_CHECKER["specimen"], "rb") as stream:
            raw = stream.read(ORIGINAL96_CLAIM_CHECKER["bytes"] + 1)
        if len(raw) != ORIGINAL96_CLAIM_CHECKER["bytes"]:
            raise ValueError("fixture does not supply selected source pin: " + name)
    else:
        raw = input_bytes(name)
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("fixture does not supply selected source pin: " + name)
    return raw


def populate_pins(destination, contract):
    """Call only at construction, after copies; never during snapshot or run."""
    pins = dict(contract["programs"], **contract.get("pinned_data", {}),
                **{"scripts/verify-package.sh": MANIFEST["files"]["scripts/verify-package.sh"]["sha256"]})
    for name, expected in pins.items():
        raw = selected_input_bytes(name, expected)
        target = Path(destination) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        target.chmod(input_mode(name))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(Path(path).read_bytes(), str(path), "exec"), module.__dict__)
    return module


_read_omitted_history = run_path(str(Path(__file__).with_name("retained_history_fixture.py")))[
    "read_omitted_history"]


def engine_input(name):
    """Read a checkout member or an exact archived engine input for scratch."""
    path = ROOT / name
    try:
        return path.read_bytes(), path.stat().st_mode & 0o777
    except FileNotFoundError:
        return _read_omitted_history(ROOT, name)


def copy_engine(destination, *, current=False):
    """Copy the current engine with exact prefix and runner selections."""
    destination = Path(destination)
    for name in ENGINE_NAMES:
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not current and name == "scripts/qualify-work-graph-prefix.py":
            raw = original(name)
            mode = (ROOT / name).stat().st_mode & 0o777
        elif not current and name == "scripts/run-work-graph-verifier.sh":
            raw = selected_input_bytes(name, ORIGINAL105_RUNNER["sha256"])
            mode = (ROOT / name).stat().st_mode & 0o777
        else:
            raw, mode = engine_input(name)
        path.write_bytes(raw)
        path.chmod(mode)
    return destination


def copy_continuity_engine(destination):
    """Current compiler/receiver/transport over the exact historical six sources."""
    destination = Path(destination)
    for name in ("scripts/operational-evidence.py", "scripts/operational_query_policy.py",
                 "scripts/work-graph-continuity-transport.py",
                 "skills/implementaudit/scripts/compile-work-graph.py"):
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / name).read_bytes())
        path.chmod((ROOT / name).stat().st_mode & 0o777)
    for name in ("claim-run.sh", "validate-run-root.sh", "claim-run-rotation.py",
                 "rotate-canonical-state.py", "canonical_hot_projection.py", "canonical_custody.py"):
        copy_input("skills/implementaudit/scripts/" + name,
                   destination / "skills/implementaudit/scripts" / name)
    return destination


def copy_readme_engine(destination):
    """Current fixed loader/owner tested against its complete exact selected closure."""
    destination = Path(destination)
    loader = load("historical_loader_catalog", ROOT / "scripts/load-work-graph-readme-effect.py")
    for name in (*loader.PINS, loader.LOADER):
        raw = input_bytes(name) if name in loader.PINS else (ROOT / name).read_bytes()
        if name in loader.PINS and hashlib.sha256(raw).hexdigest() != loader.PINS[name]:
            raise ValueError("historical README engine pin mismatch: " + name)
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        path.chmod((ROOT / name).stat().st_mode & 0o777)
    return destination


_engine_directory = tempfile.TemporaryDirectory(prefix="r0035-historical-fixture-engine-")
atexit.register(_engine_directory.cleanup)
ENGINE_ROOT = copy_engine(Path(_engine_directory.name))
Q = load("historical_input_current_qualifier", ENGINE_ROOT / ENGINE_NAMES[0])
P = load("historical_prefix_dependency", ENGINE_ROOT / ENGINE_NAMES[-1])
