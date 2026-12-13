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
from pathlib import Path, PurePosixPath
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
    "tests/cold-review-contract.test.sh": {
        "specimen": "original73-review/tests/cold-review-contract.test.sh", "bytes": 13130,
        "sha256": "a8ae7ee4004f594ef05be735e8e4ec702354ee1ff3b6adcef5b2e8d3f5e97d52", "mode": 0o644,
    },
    "scripts/check-cold-review-contract.sh": {
        "specimen": "original73-review/scripts/check-cold-review-contract.sh", "bytes": 23652,
        "sha256": "9f762b1e602154bd37d561b3564ad58720934467f26a760a8cffec29727e55d1", "mode": 0o644,
    },
    # Exact original73 programs before the G08 process-history evidence correction.
    "scripts/check-audit-object-routing-contract.sh": {
        "specimen": "original73-audit-object-contract/scripts/check-audit-object-routing-contract.sh", "bytes": 22071,
        "sha256": "def461d7fea840fcbed399b3c278fcae3307c5013ea14e47539e6744dde39a50", "mode": 0o644,
    },
    "tests/audit-object-routing-contract.test.sh": {
        "specimen": "original73-audit-object-contract/tests/audit-object-routing-contract.test.sh", "bytes": 18135,
        "sha256": "7b816cf5a9fc1f346d9dfd098972fa71f65019511321f3b58f6229f91d1565a9", "mode": 0o644,
    },
    # Exact checker/wrapper before generated standalone inventory metadata handling.
    "scripts/check-installed-payload-self-contained.sh": {
        "specimen": "standalone-inventory-scanner-v1/scripts/check-installed-payload-self-contained.sh", "bytes": 4372,
        "sha256": "228ab1ed29c50d7916cca4e82b0696d42314c6a4efb3b2a7bdd43b5a3bfd70b8", "mode": 0o644,
    },
    "tests/installed-payload-self-contained.test.sh": {
        "specimen": "standalone-inventory-scanner-v1/tests/installed-payload-self-contained.test.sh", "bytes": 5401,
        "sha256": "842e9c7063a40fca12816feb0cbc5484b5954e913dac1af5cc767d517251f9a0", "mode": 0o644,
    },
    # Pre-L4 exact body; the current packaged repo-state.sh gained interrupt-after-check.
    "skills/implementaudit/scripts/repo-state.sh": {
        "specimen": "shared-successor-retained/skills/implementaudit/scripts/repo-state.sh", "bytes": 22629,
        "sha256": "b2220d0627c5e66d106bb3ce8a9daafb5310b87643b9281d63db5a5aa886df3b", "mode": 0o644,
    },
    # Exact original117 wrapper before the current evidence-anchor fixture expansion.
    "tests/commit-message-contract.test.sh": {
        "specimen": "original117-commit-message/tests/commit-message-contract.test.sh", "bytes": 3906,
        "sha256": "1ae951cc68bac704d5771e5d91bece6fab0f8793b1f0b79956f403ef03e27c7c", "mode": 0o644,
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
    "tests/lean-discipline.test.sh": {
        "specimen": "original117-qualification/tests/lean-discipline.test.sh", "bytes": 9724,
        "sha256": "bef7d7bda08172f7a8aa709db10003a8709d9448bf552bf8b2fba157c1a30b3c", "mode": 0o644,
    },
    "fixtures/semantic-preservation/test-cases.sh": {
        "specimen": "original117-qualification/fixtures/semantic-preservation/test-cases.sh", "bytes": 3388,
        "sha256": "d1e398c230f2762c10580409d4ffb6a47ce64075dff6b641ea1d322b769c7194", "mode": 0o644,
    },
    # Exact cbb616cc evaluator before R0021's separately bound guidance restoration.
    "fixtures/semantic-preservation/evaluate.py": {
        "specimen": "original117-semantic-preservation/fixtures/semantic-preservation/evaluate.py", "bytes": 29583,
        "sha256": "e0dbc9006ff8be8cb312e3f0cd9eeba6507a73cba2a4011112f860b2381cb895", "mode": 0o644,
    },
    "fixtures/e2e-mini-audit-loop/phase-1.md": {
        "specimen": "original117-qualification/fixtures/e2e-mini-audit-loop/phase-1.md", "bytes": 5194,
        "sha256": "44a48a1a22e8bb7a783aa0b4c3608e2d75afe4ad4d74ac720931f759b7cde06b", "mode": 0o644,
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
# The complete original117 fixtures Git tree is selected explicitly by
# TerminalAdmission and native-integration AdmissionCases. Artifact names and
# validation remain unchanged. Other operands/current engines stay separately
# selected; this is no checkout reconstruction or current-source acceptance.
ORIGINAL117_TERMINAL_FIXTURES = dict(
    manifest=dict(specimen="original117-terminal-fixtures-manifest.json", bytes=187407,
                  sha256="cd0f17b447d922368f8f50b750c91bef2df9e83e0214ac727cda04333822a288"),
    archive=dict(specimen="original117-terminal-fixtures.tar.gz", bytes=742897,
                 sha256="41f58a2d4efa28bfb00d6d252e4cd0dcb6c30767c90b031c5ebfdc01752e352f"),
    tar_bytes=4126720,
    tar_sha256="9eef79066e2e5fe068ca2c1a418e3caffdd19e3f035efab0271d5da8bc16b24f")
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


def _terminal_fixture_artifacts():
    """Read both fixed envelopes before interpreting their complete population."""
    source = ORIGINAL117_TERMINAL_FIXTURES
    raw = {}
    for kind in ("manifest", "archive"):
        row = source[kind]
        with (COLLECTION / row["specimen"]).open("rb") as stream:
            raw[kind] = stream.read(row["bytes"] + 1)
        if len(raw[kind]) != row["bytes"] or hashlib.sha256(raw[kind]).hexdigest() != row["sha256"]:
            raise ValueError("historical terminal " + kind + " specimen changed")

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("historical terminal manifest duplicate key")
            result[key] = value
        return result

    manifest = json.loads(raw["manifest"], object_pairs_hook=unique)
    with gzip.GzipFile(fileobj=io.BytesIO(raw["archive"]), mode="rb") as stream:
        body = stream.read(source["tar_bytes"] + 1)
    if len(body) != source["tar_bytes"] or hashlib.sha256(body).hexdigest() != source["tar_sha256"]:
        raise ValueError("historical terminal archive body changed")
    return manifest, body


def _terminal_fixture_population(manifest, body):
    """Validate every selected member before a destination can be written."""
    header = dict(schema="implementaudit.historical-terminal-fixtures.v1",
        scope="HISTORICAL_FIXTURES_TREE_ONLY_NOT_CURRENT_ACCEPTANCE",
        source_commit=MANIFEST["source_commit"],
        source_tree="471704013df55215bb8249dcf72ae20f62c2f54e",
        fixtures_tree="0a910fcd5bfe9836694954bd41aa0487b1eae0cc",
        source_selection="Complete git ls-tree -r fixtures population at existing original117 source; no per-file removals or substitutions. Git does not retain untracked files or empty directories.",
        file_count=588, total_bytes=3569155,
        archive=dict(path=ORIGINAL117_TERMINAL_FIXTURES["archive"]["specimen"],
                     bytes=742897, sha256="41f58a2d4efa28bfb00d6d252e4cd0dcb6c30767c90b031c5ebfdc01752e352f"),
        archive_raw_tar_sha256=ORIGINAL117_TERMINAL_FIXTURES["tar_sha256"])
    if (type(manifest) is not dict or set(manifest) != {*header, "files", "directories"}
            or any(manifest[key] != value for key, value in header.items())
            or type(manifest["file_count"]) is not int or type(manifest["total_bytes"]) is not int):
        raise ValueError("historical terminal manifest source or schema changed")

    def canonical(name, *, directory=False):
        if (type(name) is not str or "\\" in name or "\0" in name
                or PurePosixPath(name).as_posix() != name
                or any(part in ("", ".", "..") for part in name.split("/"))
                or not (name.startswith("fixtures/") or directory and name == "fixtures")):
            raise ValueError("historical terminal member path is not canonical")
        return name

    rows, directories = manifest["files"], manifest["directories"]
    if type(rows) is not list or len(rows) != 588 or type(directories) is not list:
        raise ValueError("historical terminal manifest population changed")
    files = {}
    for row in rows:
        if (type(row) is not dict or set(row) != {"path", "mode", "kind", "git_blob", "bytes", "sha256"}
                or row["mode"] not in ("100644", "100755") or row["kind"] != "blob"
                or type(row["bytes"]) is not int or row["bytes"] < 0
                or any(type(row[key]) is not str or len(row[key]) != length
                       or any(char not in "0123456789abcdef" for char in row[key])
                       for key, length in (("git_blob", 40), ("sha256", 64)))):
            raise ValueError("historical terminal manifest member shape changed")
        name = canonical(row["path"])
        if name in files:
            raise ValueError("historical terminal manifest duplicate member")
        files[name] = row
    expected_directories = {parent.as_posix() for name in files
                            for parent in PurePosixPath(name).parents if parent.as_posix() != "."}
    if (list(files) != sorted(files) or sum(row["bytes"] for row in rows) != manifest["total_bytes"]
            or [canonical(name, directory=True) for name in directories] != sorted(expected_directories)
            or len(directories) != 163 or set(files) & set(directories)):
        raise ValueError("historical terminal manifest complete population changed")
    contents = {}
    with tarfile.open(fileobj=io.BytesIO(body), mode="r:") as archive:
        members = archive.getmembers()
        names = [canonical(member.name, directory=member.isdir()) for member in members]
        if (archive.pax_headers or len(names) != len(set(names))
                or set(names) != set(files) | set(directories)):
            raise ValueError("historical terminal archive member population changed")
        offset = 0
        for member in members:
            if (member.offset != offset or member.offset_data != offset + 512
                    or member.pax_headers or member.linkname or member.sparse is not None
                    or (member.uid, member.gid, member.uname, member.gname, member.mtime) != (0, 0, "", "", 0)):
                raise ValueError("historical terminal archive member metadata changed")
            offset += 512 + (member.size + 511) // 512 * 512
            if member.name in expected_directories:
                if (member.type, member.mode, member.size) != (tarfile.DIRTYPE, 0o755, 0):
                    raise ValueError("historical terminal archive directory type or mode changed")
                continue
            row = files[member.name]
            if (member.type, member.mode, member.size) != (tarfile.REGTYPE, int(row["mode"], 8) & 0o777, row["bytes"]):
                raise ValueError("historical terminal archive file type, mode or size changed")
            with archive.extractfile(member) as stream:
                raw = stream.read(row["bytes"] + 1)
            if (len(raw) != row["bytes"] or hashlib.sha256(raw).hexdigest() != row["sha256"]
                    or hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != row["git_blob"]):
                raise ValueError("historical terminal archive member bytes changed")
            contents[member.name] = raw
        if len(body) - offset < 1024 or any(body[offset:]):
            raise ValueError("historical terminal archive trailing population changed")
    return directories, files, contents


def copy_original117_admission_fixtures(destination):
    """Construct the complete tree for explicit source-admission consumers only."""
    destination = Path(destination)
    target = destination / "fixtures"
    if destination.is_symlink() or not destination.is_dir() or target.exists() or target.is_symlink():
        raise ValueError("historical terminal fixtures require a fresh destination")
    directories, files, contents = _terminal_fixture_population(*_terminal_fixture_artifacts())
    # No destination writes precede complete envelope/member validation.
    for name in directories:
        path = destination / name
        path.mkdir(mode=0o755)
        path.chmod(0o755)
    for name, raw in contents.items():
        path = destination / name
        with path.open("xb") as stream:
            stream.write(raw)
        path.chmod(int(files[name]["mode"], 8) & 0o777)


def copy_original117_terminal_fixtures(destination):
    """Preserve the existing terminal construction entry and all its guards."""
    return copy_original117_admission_fixtures(destination)


# Runtime 0.4.1 moved these programs; historical selections keep the exact predecessor bytes.
V041_PREDECESSORS = {
    ('scripts/verify-package.sh', 'ea132140d64d2714f5a54356c4b79cd05dd2b32017c38cd2307115adc7ec6978'): 'test-support/v041-predecessor/scripts/verify-package.sh',
    ('scripts/check-skill-layout-contract.sh', 'b73e014aa4727d064108515fd959f1d9efb799b2afa1d02f0e7677bd51d02988'): 'test-support/v041-predecessor/scripts/check-skill-layout-contract.sh',
    ('tests/skill-layout-contract.test.sh', '1139d5406839aec5ebdfd82eb0ad63ec9f3c5404cabf3a6c377af0db4a546a7e'): 'test-support/v041-predecessor/tests/skill-layout-contract.test.sh',
}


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
    elif (name, expected) in V041_PREDECESSORS:
        raw = (ROOT / V041_PREDECESSORS[name, expected]).read_bytes()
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
