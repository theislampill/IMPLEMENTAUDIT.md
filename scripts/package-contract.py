#!/usr/bin/env python3
"""Validate the canonical IMPLEMENTAUDIT package identity and fixed budgets."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import posixpath
import re
import shutil
import stat
import subprocess
import sys
import time
import zipfile
import zlib
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from pathlib import PurePosixPath
from typing import Any


CONTRACT_PATH = Path("package/implementaudit-package.json")
C02_SOURCE_GROUPS = {
    "native-runtime": (
        "bounded_file_custody.py",
        "bounded_native_reader.py",
        "bounded_source_owner.py",
        "codex-recovery-native-reader.py",
        "compaction-audit-pending.py",
        "compaction-prior-mcp.py",
        "compaction-prior-protocol.py",
        "compaction-result-observation.py",
        "compaction-source-owner-codex-app.py",
        "owned_stdio_capture.py",
        "owned_stdio_loop.py",
        "route-obligations.md",
    ),
    "route-graph": ("route-transaction.py", "route_request_policy.py"),
}
C02_CORE_SCRIPTS = (
    "canonical_custody.py", "canonical_hot_projection.py", "canonical_rotation_inputs.py",
    "claim-run.sh", "claim-run-rotation.py", "compile-work-graph.py", "host-session-binding.py",
    "read-canonical-pair.py", "rotate-canonical-state.py", "validate-run-root.sh",
)
PROSPECTIVE_OR_PEERS = {
    "compaction-source-owner-codex-app.py": (
        189440, "3d10e2cdedb66427b7dc20ac159aa493ac288f584499000515ef54adb2c3a6cd",
    ),
    "owned_stdio_loop.py": (
        18733, "6b69bf799489cbb73b575cb1c932e81a8431f3542bc5758bdf33b6a043a72ebf",
    ),
}
EXPECTED_REQUIRED_SKILLS = [
    "implementaudit",
    "audit-state",
    "audit-assess",
    "audit-implement",
    "audit-andon",
]
EXPECTED_INTERNAL_SKILLS = [
    {"name": "audit-state", "maintainer_only": False, "directly_invocable": False},
    {"name": "audit-assess", "maintainer_only": False, "directly_invocable": False},
    {"name": "audit-implement", "maintainer_only": True, "directly_invocable": False},
    {"name": "audit-andon", "maintainer_only": False, "directly_invocable": True},
]
EXPECTED_SHARED_ROOTS = [
    "skills/implementaudit/references",
    "skills/implementaudit/scripts",
    "skills/implementaudit/templates",
]
EXPECTED_MANIFESTS = {
    "codex": ".codex-plugin/plugin.json",
    "claude": ".claude-plugin/plugin.json",
}
EXPECTED_PUBLISHER = {"name": "theislampill"}
EXPECTED_MARKETPLACE = {
    "name": "implementaudit",
    "owner": EXPECTED_PUBLISHER,
}
EXPECTED_PROJECTIONS = {
    "canonical_plugin": {
        "artifact": "IMPLEMENTAUDIT.plugin.zip",
        "layout": "plugin-root",
    },
    "standalone_compatibility": {
        "artifact": "IMPLEMENTAUDIT.skill",
        "layout": "flattened-skill",
    },
}
# Retain the R0021 declaration exactly. A prospective amendment does not
# relabel measurements or failures evaluated against that historical budget.
HISTORICAL_BUDGETS = {
    "canonical_plugin": {
        "artifact_role": "canonical_plugin",
        "measurement": "final_deterministic_compressed_bytes",
        "p0_baseline_bytes": 257985,
        "prototype_added_raw_bytes": 11263,
        "zip_path_header_allowance_bytes": 2504,
        "rounding_unit_bytes": 65536,
        "cap_bytes": 327680,
        "owner": "R0021",
        "reviewed_work_order_sha256": (
            "a79eecd328da14874f4dd305ac35541f77ef3153a1d36cd814a457c4cd821db1"
        ),
        "locked_before_builder_change": True,
    },
    "standalone_compatibility": {
        "artifact_role": "standalone_compatibility",
        "measurement": "final_deterministic_compressed_bytes",
        "p0_baseline_bytes": 257985,
        "prototype_added_raw_bytes": 9465,
        "zip_path_header_allowance_bytes": 222,
        "rounding_unit_bytes": 65536,
        "cap_bytes": 327680,
        "owner": "R0021",
        "reviewed_work_order_sha256": (
            "a79eecd328da14874f4dd305ac35541f77ef3153a1d36cd814a457c4cd821db1"
        ),
        "locked_before_builder_change": True,
    },
}
R0039_BUDGETS = {
    role: {
        "artifact_role": role,
        "measurement": "final_deterministic_compressed_bytes",
        "rounding_unit_bytes": 65536,
        "cap_bytes": 393216,
        "reserve_bytes": 2000,
        "owner": "R0039",
    }
    for role in EXPECTED_PROJECTIONS
}
R003A_BUDGETS = {
    role: {**budget, "cap_bytes": 458752, "owner": "R003A"}
    for role, budget in R0039_BUDGETS.items()
}
EXPECTED_BUDGET_REVISION = {
    "revision": 6,
    "applicability": "prospective",
    "owner": "PR255_COMPOSITE",
    "supersedes_revision": 5,
    "owner_approval": {
        "path": "package/budgets/pr255-v6-owner-approval.md",
        "sha256": "473e69644d4ff99d125c9569971c87cc8c90d0510a6991eed35ef00bf7e80b86"
    }
}
PR255_V4_BUDGETS = {
    role: {**budget, "cap_bytes": 589824, "owner": "PR255_COMPOSITE"}
    for role, budget in R003A_BUDGETS.items()
}
# The canonical reserve exception was specific to revision 5.
PR255_V5_BUDGETS = {
    **PR255_V4_BUDGETS,
    "canonical_plugin": {**PR255_V4_BUDGETS["canonical_plugin"], "reserve_bytes": 1240},
}
EXPECTED_BUDGETS = {
    role: {**budget, "cap_bytes": 655360}
    for role, budget in PR255_V4_BUDGETS.items()
}
TEXT_SUFFIXES = {".md", ".txt", ".sh", ".json", ".yaml", ".yml"}
INVENTORY_NAME = "IMPLEMENTAUDIT_INVENTORY.json"
PACKAGE_NAME = "IMPLEMENTAUDIT_PACKAGE.json"
BLOCKED_PARTS = {
    ".git",
    ".IMPLEMENTAUDIT",
    ".github",
    "docs",
    "fixtures",
    "tests",
    "graphify-out",
    ".graphify",
    ".activegraph",
    "tmp",
    "temp",
    "dist",
}
BLOCKED_NAMES = {"graph.json", "quickstart_demo_run.db"}
BLOCKED_SUFFIXES = (".log", ".tmp", ".db", ".sqlite", ".sqlite3", ".jsonl")


class ContractError(ValueError):
    """A package contract or projection violates the reviewed invariant."""


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ContractError(f"missing required JSON file: {path.as_posix()}") from exc
    except json.JSONDecodeError as exc:
        raise ContractError(f"invalid JSON in {path.as_posix()}: {exc}") from exc
    if not isinstance(value, dict):
        raise ContractError(f"JSON root must be an object: {path.as_posix()}")
    return value


def require_equal(label: str, observed: Any, expected: Any) -> None:
    if observed != expected:
        raise ContractError(f"{label}: expected {expected!r}, got {observed!r}")


def skill_runtime_version(skill_path: Path) -> str:
    skill_name = skill_path.parent.name
    try:
        text = skill_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ContractError(f"missing required skill: {skill_path.as_posix()}") from exc
    frontmatter = re.match(r"---\n(?P<body>.*?)\n---\n", text, re.S)
    if not frontmatter:
        raise ContractError(f"{skill_name} SKILL.md has no YAML frontmatter")
    version = re.search(
        r'(?m)^\s+version:\s*["\']?([^"\'\n]+)["\']?\s*$',
        frontmatter.group("body"),
    )
    if not version:
        raise ContractError(f"{skill_name} SKILL.md metadata.version is missing")
    return version.group(1).strip()


def validate_manifest(
    root: Path, manifest_path: str, contract: dict[str, Any]
) -> None:
    manifest = load_json(root / manifest_path)
    expected = {
        "name": contract["package_name"],
        "version": contract["runtime_version"],
        "description": contract["description"],
        "skills": "./skills/",
        "author": contract["publisher"],
    }
    observed_projection = {key: manifest.get(key) for key in expected}
    require_equal(f"{manifest_path} content", observed_projection, expected)


def validate_contract(root: Path) -> dict[str, Any]:
    contract = load_json(root / CONTRACT_PATH)
    require_equal("schema_version", contract.get("schema_version"), 1)
    require_equal("logical_package", contract.get("logical_package"), "IMPLEMENTAUDIT_PLUGIN")
    require_equal("package_name", contract.get("package_name"), "implementaudit")
    require_equal("publisher", contract.get("publisher"), EXPECTED_PUBLISHER)
    require_equal("marketplace", contract.get("marketplace"), EXPECTED_MARKETPLACE)
    require_equal("runtime_version", contract.get("runtime_version"), "0.4.0")
    require_equal("release_family", contract.get("release_family"), "v0.4.0.0")
    require_equal("public_governor", contract.get("public_governor"), "implementaudit")
    require_equal("public_entrypoint", contract.get("public_entrypoint"), "/implementaudit")
    require_equal("required_skills", contract.get("required_skills"), EXPECTED_REQUIRED_SKILLS)
    require_equal("internal_skills", contract.get("internal_skills"), EXPECTED_INTERNAL_SKILLS)
    require_equal(
        "shared_resource_roots",
        contract.get("shared_resource_roots"),
        EXPECTED_SHARED_ROOTS,
    )
    require_equal("host_manifests", contract.get("host_manifests"), EXPECTED_MANIFESTS)
    require_equal(
        "generated_projections",
        contract.get("generated_projections"),
        EXPECTED_PROJECTIONS,
    )
    require_equal(
        "budget_revision", contract.get("budget_revision"), EXPECTED_BUDGET_REVISION
    )
    require_equal("budget_history", contract.get("budget_history"),
                  {"1": HISTORICAL_BUDGETS, "2": R0039_BUDGETS, "3": R003A_BUDGETS,
                   "4": PR255_V4_BUDGETS, "5": PR255_V5_BUDGETS})
    require_equal("budgets", contract.get("budgets"), EXPECTED_BUDGETS)
    require_equal(
        "generic_activegraph_dependency",
        contract.get("generic_activegraph_dependency"),
        False,
    )

    observed_skills = sorted(
        path.parent.name
        for path in (root / "skills").glob("*/SKILL.md")
        if path.is_file()
    )
    require_equal(
        "model-facing skill population",
        observed_skills,
        sorted(contract["required_skills"]),
    )
    for skill_name in contract["required_skills"]:
        version = skill_runtime_version(root / f"skills/{skill_name}/SKILL.md")
        require_equal(
            f"{skill_name} runtime version",
            version,
            contract["runtime_version"],
        )

    for manifest_path in EXPECTED_MANIFESTS.values():
        validate_manifest(root, manifest_path, contract)
    marketplace = load_json(root / ".claude-plugin/marketplace.json")
    require_equal(
        ".claude-plugin/marketplace.json content",
        marketplace,
        {
            "name": contract["marketplace"]["name"],
            "owner": contract["marketplace"]["owner"],
            "description": contract["description"],
            "plugins": [
                {
                    "name": contract["package_name"],
                    "description": contract["description"],
                    "source": "./",
                }
            ],
        },
    )
    for shared_root in EXPECTED_SHARED_ROOTS:
        if not (root / shared_root).is_dir():
            raise ContractError(f"missing shared resource root: {shared_root}")
    return contract


def normalized_bytes(path: Path) -> bytes:
    data = path.read_bytes()
    if path.suffix.lower() in TEXT_SUFFIXES:
        return data.replace(b"\r\n", b"\n")
    return data


def blocked_path(relative: PurePosixPath) -> bool:
    text = relative.as_posix()
    return (
        any(part in BLOCKED_PARTS for part in relative.parts)
        or relative.name in BLOCKED_NAMES
        or text.startswith(".env")
        or text.endswith(BLOCKED_SUFFIXES)
    )


def git_output(root: Path, *args: str) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(root), *args],
            text=True,
            encoding="utf-8",
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ContractError(f"cannot resolve Git source identity: {' '.join(args)}") from exc


def source_identity(root: Path) -> dict[str, str]:
    status = git_output(root, "status", "--porcelain", "--untracked-files=all")
    return {
        "commit": git_output(root, "rev-parse", "HEAD"),
        "tree": git_output(root, "show", "-s", "--format=%T", "HEAD"),
        "worktree_state": "clean" if not status else "dirty",
    }


def materialize_c02_source(root: Path, target: Path, *, prospective_or: bool = False) -> None:
    """Place only the pinned, unselected C02 peer dependencies in a fresh checkout."""
    target = target.absolute()
    if target != target.resolve(strict=True) or target == root or root in target.parents:
        raise ContractError("C02 source target must be a separate physical checkout")
    scripts = target / "skills/implementaudit/scripts"
    for path in (target, target / ".git", scripts.parent.parent, scripts.parent, scripts,
                 scripts.parent / "references"):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ContractError(f"C02 source directory is aliased or unavailable: {path.name}")
    if Path(git_output(target, "rev-parse", "--show-toplevel")) != target:
        raise ContractError("C02 source target is not its checkout root")
    source = source_identity(root)
    expected = dict(source, worktree_state="clean")
    require_equal("C02 source target", source_identity(target), expected)

    def committed(path: str) -> bytes:
        return subprocess.check_output(
            ["git", "-C", str(root), "cat-file", "blob", f"{source['commit']}:{path}"],
            stderr=subprocess.DEVNULL,
        )

    def capture_existing_policy(path: Path, body: bytes) -> tuple[Any, Any, bytes]:
        """Receive a bounded existing policy without taking write ownership."""
        def identity(info: os.stat_result) -> tuple[int, ...]:
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or getattr(info, "st_file_attributes", 0) & 0x400):
                raise ContractError("C02 reused ordinary policy is aliased or not a regular file")
            return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
                    info.st_mtime_ns, info.st_ctime_ns)

        def cross_api_identity(info: os.stat_result) -> tuple[int, ...]:
            # Reuse the exact qualified claim-owner distinction. CPython
            # 3.12.10 on Windows reports path birth time as ctime, while a
            # descriptor reports ChangeTime. Both same-API ctimes remain bound.
            if (os.name == "nt" and sys.platform == "win32"
                    and sys.implementation.name == "cpython"
                    and sys.version_info[:3] == (3, 12, 10)):
                birthtime = getattr(info, "st_birthtime_ns", None)
                attributes = getattr(info, "st_file_attributes", None)
                if type(birthtime) is not int or type(attributes) is not int:
                    raise ContractError("C02 Windows policy identity metadata is unavailable")
                return identity(info)[:-1] + (birthtime, attributes)
            return identity(info)

        try:
            before = path.lstat()
            opening_identity = identity(before)
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
            descriptor = os.open(path, flags | getattr(os, "O_BINARY", 0))
            with os.fdopen(descriptor, "rb") as stream:
                opened = os.fstat(stream.fileno())
                descriptor_identity = identity(opened)
                if cross_api_identity(opened) != cross_api_identity(before):
                    raise ContractError("C02 reused ordinary policy changed before capture")
                raw = stream.read(len(body) + 1)
                closed = os.fstat(stream.fileno())
            after = path.lstat()
        except OSError as exc:
            raise ContractError("C02 reused ordinary policy is unavailable or changed") from exc
        if (opening_identity != identity(after) or descriptor_identity != identity(closed)
                or cross_api_identity(before) != cross_api_identity(closed)
                or cross_api_identity(before) != cross_api_identity(after) or raw != body):
            raise ContractError("C02 reused ordinary policy changed during capture")
        return opening_identity, descriptor_identity, raw

    for name in C02_CORE_SCRIPTS:
        if (scripts / name).read_bytes() != committed(f"skills/implementaudit/scripts/{name}"):
            raise ContractError(f"C02 target core bytes differ from the candidate: {name}")
    selected = []
    reused = []
    for group, names in C02_SOURCE_GROUPS.items():
        prefix = f"source-peers/{group}/"
        manifest = json.loads(committed(prefix + "SOURCE_MANIFEST.json"))
        require_equal("C02 peer manifest schema", manifest["schema"],
                      "implementaudit.repository-source-peer-manifest.v1")
        for name in names:
            folder = "references" if name == "route-obligations.md" else "scripts"
            relative = f"skills/implementaudit/{folder}/{name}"
            matches = [row for row in manifest["files"] if row["materialized_path"] == relative]
            if len(matches) != 1 or matches[0]["path"] != prefix + relative:
                raise ContractError(f"C02 peer member is missing or ambiguous: {name}")
            row = matches[0]
            source_path = row["path"]
            member_pin = (row["bytes"], row["sha256"])
            if prospective_or and group == "native-runtime" and name in PROSPECTIVE_OR_PEERS:
                source_path = f"{prefix}prospective-or/{name}"
                member_pin = PROSPECTIVE_OR_PEERS[name]
            body = committed(source_path)
            if (len(body), hashlib.sha256(body).hexdigest()) != member_pin:
                raise ContractError(f"C02 peer member differs from its manifest: {name}")
            if row["mode"] not in {"100644", "100755"}:
                raise ContractError(f"C02 peer member mode is invalid: {name}")
            pins = {"compaction-source-owner-codex-app.py": {
                        "OWNED_STDIO_SELECTION_PIN", "NONPROTECTED_SELECTION_PIN",
                        "ORDINARY_SELECTION_PIN", "MECHANICAL_SELECTION_PIN"},
                    "owned_stdio_capture.py": {"C02_CAPTURE_GRANT_PIN"}}.get(name)
            if pins:
                for declaration in ast.parse(body).body:
                    if (isinstance(declaration, ast.Assign) and len(declaration.targets) == 1
                            and isinstance(declaration.targets[0], ast.Name)
                            and declaration.targets[0].id in pins):
                        if not isinstance(declaration.value, ast.Constant) or declaration.value.value is not None:
                            raise ContractError("C02 source template includes a live selection")
                        pins.remove(declaration.targets[0].id)
                if pins:
                    raise ContractError("C02 source template lacks a fixed selection slot")
            path = target / relative
            if os.path.lexists(path):
                if name != "route_request_policy.py":
                    raise ContractError(f"C02 peer member destination already exists: {name}")
                if committed(relative) != body:
                    raise ContractError("C02 current ordinary policy differs from its exact source peer")
                reused.append((path, body, capture_existing_policy(path, body)))
                continue
            selected.append((path, body, int(row["mode"], 8) & 0o777))
    require_equal("C02 source target before materialization", source_identity(target), expected)
    written = []
    try:
        for path, body, mode in selected:
            with path.open("xb") as output:
                item = os.fstat(output.fileno())
                written.append((path, (item.st_dev, item.st_ino)))
                output.write(body)
                if os.name != "nt":
                    os.fchmod(output.fileno(), mode)
        for path, body, _ in selected:
            info = path.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or getattr(info, "st_file_attributes", 0) & 0x400 or path.read_bytes() != body):
                raise ContractError(f"C02 peer readback differs: {path.name}")
        for path, body, opening in reused:
            if capture_existing_policy(path, body) != opening:
                raise ContractError("C02 reused ordinary policy closing capture differs")
        require_equal("C02 source head after materialization", git_output(target, "rev-parse", "HEAD"),
                      source["commit"])
    except BaseException:
        for path, identity in reversed(written):
            try:
                info = path.lstat()
            except FileNotFoundError:
                continue
            if (info.st_dev, info.st_ino) == identity and stat.S_ISREG(info.st_mode):
                path.unlink()
        raise
    selection = "prospective OR" if prospective_or else "C02"
    print(f"package-contract: materialized {len(selected)} unselected {selection} source members at {source['commit']}")


def inventory_bytes(
    role: str,
    contract: dict[str, Any],
    identity: dict[str, str],
    entries: list[tuple[str, bytes, int]],
) -> bytes:
    members = [
        {
            "path": path,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        for path, data, _mode in sorted(entries, key=lambda row: row[0])
    ]
    value = {
        "schema": contract["inventory_contract"]["format"],
        "artifact_role": role,
        "package_name": contract["package_name"],
        "runtime_version": contract["runtime_version"],
        "release_family": contract["release_family"],
        "public_governor": contract["public_governor"],
        "required_skills": contract["required_skills"],
        "internal_skills": contract["internal_skills"],
        "source": identity,
        "members": members,
    }
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")


class _BuildLocalZopfli:
    """Reuse exact canonical inputs for one build, never across build calls.

    Retained source plus zlib-stream bytes are limited to 8 MiB, with at most
    256 entries of fixed-shape metadata. Other option sets and input types go
    straight to the native provider. Every ZIP member still independently
    checks both round trips in CanonicalZopfliCompressor, including cache hits.
    """

    MAX_BYTES = 8 * 1024**2
    MAX_ENTRIES = 256
    _OPTIONS = (("numiterations", 15), ("blocksplitting", 1),
                ("blocksplittinglast", 0), ("blocksplittingmax", 15))

    def __init__(self, zopfli_module: Any):
        self._native = zopfli_module
        self._entries: dict[tuple, bytes] = {}
        self._retained_bytes = 0

    def compress(self, source: bytes, **options: Any) -> bytes:
        if (type(source) is not bytes or len(options) != len(self._OPTIONS)
                or any(type(options.get(name)) is not int or options[name] != value
                       for name, value in self._OPTIONS)):
            return self._native.compress(source, **options)
        # Python's dictionary resolves hash collisions by full bytes/tuple
        # equality; no digest stands in for the exact source or parameters.
        key = (source, tuple(sorted(options.items())))
        if key in self._entries:
            return self._entries[key]
        stream = self._native.compress(source, **options)
        if type(stream) is not bytes:
            return stream
        size = len(source) + len(stream)
        if size <= self.MAX_BYTES:
            while (len(self._entries) >= self.MAX_ENTRIES
                   or self._retained_bytes + size > self.MAX_BYTES):
                oldest = next(iter(self._entries))
                removed = self._entries.pop(oldest)
                self._retained_bytes -= len(oldest[0]) + len(removed)
            self._entries[key] = stream
            self._retained_bytes += size
        return stream

    def clear(self) -> None:
        self._entries.clear()
        self._retained_bytes = 0


class CanonicalZopfliCompressor:
    """Buffer one ZIP member and emit deterministic raw method-8 DEFLATE."""

    def __init__(self, zopfli_module: Any):
        self.buffer = bytearray()
        self.zopfli_module = zopfli_module

    def compress(self, data: bytes) -> bytes:
        self.buffer.extend(data)
        return b""

    def flush(self) -> bytes:
        source = bytes(self.buffer)
        stream = self.zopfli_module.compress(
            source,
            numiterations=15,
            blocksplitting=1,
            blocksplittinglast=0,
            blocksplittingmax=15,
        )
        raw = stream[2:-4]
        if zlib.decompress(stream) != source or zlib.decompress(raw, wbits=-15) != source:
            raise ContractError("zopfli round-trip validation failed")
        return raw


def require_zopfli() -> Any:
    try:
        import zopfli.zlib as zopfli_zlib
    except ImportError as exc:
        raise ContractError(
            "release build requires zopfli 0.2.3.post1; "
            "run: python -m pip install --no-deps --requirement requirements-release.txt"
        ) from exc
    try:
        observed = version("zopfli")
    except PackageNotFoundError as exc:
        raise ContractError("release build cannot resolve the zopfli package version") from exc
    require_equal("zopfli version", observed, "0.2.3.post1")
    return zopfli_zlib


def archive_timestamp() -> tuple[int, int, int, int, int, int]:
    try:
        epoch = int(os.environ.get("SOURCE_DATE_EPOCH", "315532800"))
    except ValueError as exc:
        raise ContractError("SOURCE_DATE_EPOCH must be an integer") from exc
    stamp = time.gmtime(epoch)[:6]
    if not 1980 <= stamp[0] <= 2107:
        raise ContractError("SOURCE_DATE_EPOCH is outside the ZIP timestamp range")
    return stamp


def zip_info(path: str, mode: int, stamp: tuple[int, int, int, int, int, int]) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(path, date_time=stamp)
    info.create_system = 3
    info.create_version = 20
    info.extract_version = 20
    info.external_attr = (stat.S_IFREG | mode) << 16
    info.internal_attr = 0
    info.compress_type = zipfile.ZIP_DEFLATED
    info.flag_bits = 0
    info.extra = b""
    info.comment = b""
    return info


def write_archive(path: Path, entries: list[tuple[str, bytes, int]], zopfli_module: Any) -> None:
    entries = sorted(entries, key=lambda row: row[0])
    names = [row[0] for row in entries]
    if len(names) != len(set(names)):
        raise ContractError("archive entries contain duplicate paths")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    stdlib_get_compressor = getattr(zipfile, "_get_compressor", None)
    if not callable(stdlib_get_compressor):
        raise ContractError("unsupported Python zipfile compressor interface")

    def canonical_get_compressor(compress_type: int, compresslevel: int | None = None) -> Any:
        if compress_type == zipfile.ZIP_DEFLATED:
            return CanonicalZopfliCompressor(zopfli_module)
        return stdlib_get_compressor(compress_type, compresslevel)

    zipfile._get_compressor = canonical_get_compressor
    try:
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, strict_timestamps=True) as zf:
            stamp = archive_timestamp()
            for name, data, mode in entries:
                zf.writestr(zip_info(name, mode, stamp), data)
    finally:
        zipfile._get_compressor = stdlib_get_compressor


# The ordinary package is a readable build-time projection of existing source owners.
# No projection logic or source decoder is executed by installed skills.

ORDINARY_ROUTE_OWNER = Path("source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py")
ORDINARY_POLICY_OWNER = ORDINARY_ROUTE_OWNER.with_name("route_request_policy.py")
ORDINARY_ROUTE_ROOTS = {
    "command_decide", "command_decide_transaction", "command_check",
    "command_observe_current", "command_admit_current", "command_consume",
    "command_open", "command_return", "command_complete", "command_replay",
    "command_admit_transaction", "command_provision_andon_receiver",
    "parse_args", "main", "_load_route_request_policy", "_capture_route_load_identity_v1",
}
ORDINARY_RECOVERY_BOUNDARIES = {
    "command_observe_recovery_custody", "command_prepare_recovery_capsule_v3",
    "command_abandon_recovery_v1", "command_recovery_transaction_v1",
    "validate_recovery_abandonment_v1", "recovery_record_header_v1",
    "recovery_attempt_evidence_record_v1", "recovery_attempt_admission_record_v1",
    "validate_recovery_packet_v3",
}
ORDINARY_RESOLVER_BOUNDARIES = {
    "_legacy_child_delivery_bytes", "_legacy_verify_selected_standalone_package",
}
ORDINARY_COMPILER_BOUNDARIES = {
    "_native_continuity", "_native_source_snapshot", "_native_current_source_reader_v1",
    "_acquire_native_read_set", "_native_route_scope_module_v1",
}
ORDINARY_COMPILER_PRIVATE_APIS = {
    "_native_validate_node", "_native_validate_context", "_native_validate_binding",
    "_compile_native_documents_v1",
}


def _projection_targets(node: ast.AST) -> set[str]:
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    return {item.id for target in targets for item in ast.walk(target) if isinstance(item, ast.Name)}


def _projection_start(node: ast.AST) -> int:
    return min([node.lineno] + [item.lineno for item in getattr(node, "decorator_list", ())])


def _manifest_source(root: Path, path: Path) -> bytes:
    group = path.parts[1]
    manifest = load_json(root / "source-peers" / group / "SOURCE_MANIFEST.json")
    require_equal("ordinary source-peer manifest schema", manifest.get("schema"),
                  "implementaudit.repository-source-peer-manifest.v1")
    rows = [row for row in manifest["files"] if row["path"] == path.as_posix()]
    if len(rows) != 1:
        raise ContractError(f"ordinary source owner is missing or ambiguous: {path}")
    raw = normalized_bytes(root / path)
    require_equal(f"ordinary source owner identity: {path}",
                  (len(raw), hashlib.sha256(raw).hexdigest()), (rows[0]["bytes"], rows[0]["sha256"]))
    return raw


ORDINARY_CLAIM_ACQUISITION_BOUNDARIES = {
    "_native_preparation_scope_v1",
    "_resolve_native_input_state_v1",
    "_c02_acquired_operation_v1",
}
# Keep the shipped adapter entry and the unrelated pre-existing helper.
ORDINARY_CLAIM_RETAINED_PRIVATE_DEFINITIONS = {"_resolve_native_input_state_v1", "_mkdir_safe"}
ORDINARY_CLAIM_HISTORY_READERS = {
    "_c02_read_correction_v1", "_c02_retained_decisions_v1",
    "_c02_admission_material_v1", "_c02_validate_admission_record_v1",
    "_read_generation_evidence_v1", "resolve_retained_predecessor_v1",
}


def ordinary_claim_projection(raw: bytes) -> bytes:
    """Keep ordinary claim APIs; refuse three separately admitted acquisitions.

    The full normal source remains the admitted repository-composition owner.
    This ordinary archive profile keeps every custody/cancellation interface,
    inert planner, currentness and historical correction reader. It does not
    acquire a live native input or C02 operation. The final C02 selection keeps
    its public materializer's exact entry and refusal, not its unreachable
    native effect body. No runtime loader is added.
    """
    tree = ast.parse(raw)
    nodes = list(tree.body)
    lines = raw.splitlines(keepends=True)
    definition_types = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    indices = {}
    for index, node in enumerate(nodes):
        if isinstance(node, definition_types):
            indices[node.name] = index
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            indices.update({name: index for name in _projection_targets(node)})
    public = {node.name for node in nodes if isinstance(node, definition_types)
              and not node.name.startswith("_")}
    roots = public | ORDINARY_CLAIM_RETAINED_PRIVATE_DEFINITIONS | ORDINARY_CLAIM_HISTORY_READERS
    if len(public) != 105 or not roots | ORDINARY_CLAIM_ACQUISITION_BOUNDARIES <= indices.keys():
        raise ContractError("ordinary claim public/acquisition profile changed; receive the owner contract")

    boundaries = {}

    def exact_until(name, first):
        node = nodes[indices[name]]
        return b"".join(lines[_projection_start(node)-1:first-1])

    # Retain the existing fresh-context foreignness and read/custody checks.
    # The boundary is immediately before prepare_v1, not the public context
    # manager or a promise that all native source verification is unavailable.
    name = "_native_preparation_scope_v1"
    node = nodes[indices[name]]
    fresh = [item for item in node.body if isinstance(item, ast.If)
             and ast.dump(item.test) == ast.dump(ast.parse("fresh is not None", mode="eval").body)]
    if len(fresh) != 1:
        raise ContractError("ordinary native preparation fresh branch changed")
    prepare = [item for item in fresh[0].body if isinstance(item, ast.Expr)
               and isinstance(item.value, ast.Call) and isinstance(item.value.func, ast.Attribute)
               and item.value.func.attr == "prepare_v1"]
    if len(prepare) != 1:
        raise ContractError("ordinary native preparation acquisition changed")
    boundaries[name] = exact_until(name, prepare[0].lineno) + (
        "        raise RotationError('NATIVE_INPUT_EXISTING_OWNER_SELECTION_ABSENT')\n"
        "    if _NATIVE_PREPARATION_CONSUMER_V1 is not None:\n"
        "        raise RotationError('native preparation consumer cannot be nested or replayed')\n"
        "    _native_selection_v1(context)\n"
        "    raise RotationError('NATIVE_INPUT_EXISTING_OWNER_SELECTION_ABSENT')\n"
        "    yield  # Preserve the existing lazy context-manager protocol.\n\n\n"
    ).encode()

    # The fixed adapter still receives the existing typed refusal. Preserve
    # its invalid-controller and foreign fresh-controller checks before it.
    name = "_resolve_native_input_state_v1"
    node = nodes[indices[name]]
    fresh = [item for item in node.body if isinstance(item, ast.If)
             and ast.dump(item.test) == ast.dump(ast.parse("fresh is not None", mode="eval").body)]
    if len(fresh) != 1:
        raise ContractError("ordinary native receiver fresh branch changed")
    acquire = [item for item in fresh[0].body if isinstance(item, ast.Return)
               and isinstance(item.value, ast.Call) and isinstance(item.value.func, ast.Attribute)
               and item.value.func.attr == "resolve_v1"]
    if len(acquire) != 1:
        raise ContractError("ordinary native receiver acquisition changed")
    boundaries[name] = exact_until(name, acquire[0].lineno) + (
        "    raise native.NativeInputError('NATIVE_INPUT_DURABLE_SOURCE_UNAVAILABLE_OR_CONSUMED')\n\n\n"
    ).encode()

    # This public source-bound context has already verified its physical
    # source, existing selection and invalidation. Stop where the actual
    # live capabilities would be received, before minting a claim operation.
    name = "_c02_acquired_operation_v1"
    node = nodes[indices[name]]
    acquire = [item for item in node.body if isinstance(item, ast.Assign)
               and isinstance(item.value, ast.Call) and isinstance(item.value.func, ast.Name)
               and item.value.func.id == "_resolve_c02_materializer_capabilities_v1"]
    if len(acquire) != 1 or _projection_targets(acquire[0]) != {"source", "issuer"}:
        raise ContractError("ordinary C02 capability acquisition changed")
    boundaries[name] = exact_until(name, acquire[0].lineno) + (
        "    raise RotationError('C02_COMPLETE_ORDERED_INTERVAL_AND_SCOPED_ISSUER_LEASE_UNAVAILABLE')\n"
        "    yield  # Preserve the existing lazy context-manager protocol.\n\n\n"
    ).encode()
    boundary_trees = {name: ast.parse(value) for name, value in boundaries.items()}

    selected = {indices[name] for name in roots}
    # Preserve every top-level initialization, constant and import. A private
    # data name is not evidence that its historical/public domain is unused.
    selected.update(index for index, node in enumerate(nodes)
                    if not isinstance(node, definition_types))

    def references(node):
        subject = (boundary_trees[node.name] if isinstance(node, definition_types)
                   and node.name in boundaries else node)
        return {item.id for item in ast.walk(subject)
                if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Load)}

    while True:
        more = {indices[name] for index in selected for name in references(nodes[index])
                if name in indices}
        if more <= selected:
            break
        selected |= more
    chunks = []
    for index, node in enumerate(nodes):
        if index not in selected:
            continue
        start = _projection_start(node)-1
        end = _projection_start(nodes[index+1])-1 if index+1 < len(nodes) else len(lines)
        section = b"".join(lines[0 if index == 0 else start:end])
        chunks.append(boundaries.get(getattr(node, "name", None), section))
    result = b"".join(chunks)
    first_line, remainder = result.split(b"\n", 1)
    result = first_line + b"\n" + (
        "# Generated ordinary claim profile; full repository owner remains authoritative.\n"
        "# Full owner SHA-256: " + hashlib.sha256(raw).hexdigest() + "\n"
    ).encode() + remainder
    # These three private declarations and the thread import serve only the
    # already-closed acquisitions above. Full source/composed owners keep them.
    closed_data = {
        "_NATIVE_INPUT_RESOLVED_V1": (33, "6616f52a2964cd69435fefd563c70bd2f133609ec73b99fded001ba90ce652b6"),
        "_NATIVE_INPUT_BINARY_PIN_V1": (35, "ff4b471d84e42bcb4ee0661ae5cb6040d5d7842cd16c14bd21a98947310a1943"),
        "_NATIVE_PREPARATION_SOURCE_KEYS_V1": (244, "8023bae6eac3afaa8cb6411f092785bfd197d833795353fae751ddd0ce87ac1b"),
    }
    generated = ast.parse(result)
    generated_lines = result.splitlines(keepends=True)
    declarations = [node for node in generated.body if isinstance(node, ast.Assign)
                    and _projection_targets(node) & closed_data.keys()]
    if len(declarations) != len(closed_data):
        raise ContractError("ordinary closed-acquisition data declarations changed")
    targets = {id(item) for node in declarations for item in node.targets}
    if any(isinstance(item, ast.Name) and item.id in closed_data and id(item) not in targets
           for item in ast.walk(generated)):
        raise ContractError("ordinary closed-acquisition data regained a consumer")
    if any(isinstance(item, ast.Constant) and type(item.value) is str
           and any(name in item.value for name in (*closed_data, "_c02_threading"))
           for item in ast.walk(generated)):
        raise ContractError("ordinary acquisition data has an indirect consumer")
    for node in sorted(declarations, key=lambda node: node.lineno, reverse=True):
        names = _projection_targets(node)
        if len(names) != 1:
            raise ContractError("ordinary acquisition data shares an assignment")
        name = next(iter(names))
        part = b"".join(generated_lines[node.lineno-1:node.end_lineno])
        require_equal("ordinary closed acquisition declaration", (len(part), hashlib.sha256(part).hexdigest()),
                      closed_data[name])
        del generated_lines[node.lineno-1:node.end_lineno]
    result = b"".join(generated_lines)
    if (result.count(b"import threading as _c02_threading\n") != 1
            or any(isinstance(item, ast.Name) and item.id == "_c02_threading" for item in ast.walk(generated))):
        raise ContractError("ordinary C02 thread dependency regained a consumer")
    result = result.replace(b"import threading as _c02_threading\n", b"", 1)
    generated = ast.parse(result)
    generated_definitions = {node.name: node for node in generated.body if isinstance(node, definition_types)}
    for name in public | ORDINARY_CLAIM_HISTORY_READERS:
        if (name not in generated_definitions
                or ast.dump(generated_definitions[name]) != ast.dump(nodes[indices[name]])):
            raise ContractError("ordinary claim changed a retained public/history body: " + name)
    return _ordinary_claim_interval_projection(result)


def _ordinary_claim_interval_projection(raw: bytes) -> bytes:
    """Select C02 interval/census effects behind the already-closed acquisition.

    The public materializer first requires its operation-local live capability.
    The ordinary acquisition cannot issue that capability. Preserve 104 public
    bodies; the materializer retains its signature, docstring, decorator, entry
    and refusal. All full owners, history and existing-effect readers remain.
    """
    tree = ast.parse(raw)
    lines = raw.splitlines(keepends=True)
    definitions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    pins = {
        "_c02_project_owned_interval_v1": (4531, "3a7ffba1c823d3d4bd5a58f098446553cd5c69ddc49e518794029baaf248c7ff"),
        "_c02_acquired_operation_v1": (684, "aac6482adc96619b93acfc32ccc278482986b883ed202075b66a7166b631e8b6"),
        "_c02_require_live_operation_v1": (297, "7ee99625eb3542f0d499c911ec8612443bef34a012823758d8bcae05422016f9"),
        "materialize_c02_owner_revisions_v1": (7063, "a3b967de2c7e39c7e13e3aebcdc5dc99df95c043027adb51aa1599cda643f4e1"),
        "_c02_source_census_v1": (4634, "f2761f266b30a04292fbd66ff138bab1bef66ea195b8c9ff201658e42a04c92b"),
        "_resolve_c02_source_owner_v1": (2863, "fd582563db44e3cbbc8c45b94587d43f83487691808d07ecf862e550165744f5"),
        "prepare_c02_correction_v1": (3035, "63a1b26cdbaf2aa0d86567a8d3e1fea58021585ba5517069aa4245ad1d30447f"),
        "_c02_fresh_admission_v1": (554, "4579e27d2abb6b891a89b382f2c7d21778052da7f5502c54f477979ceddb155b"),
    }
    for name, pin in pins.items():
        if name not in definitions:
            raise ContractError("ordinary C02 interval source owner is absent")
        node = definitions[name]
        part = b"".join(lines[_projection_start(node)-1:node.end_lineno])
        require_equal("ordinary C02 interval exact source: " + name,
                      (len(part), hashlib.sha256(part).hexdigest()), pin)
    live = "_C02_LIVE_OPERATION_V1"
    declarations = [node for node in tree.body if isinstance(node, ast.Assign)
                    and _projection_targets(node) == {live}]
    expected = ast.parse(live + " = _c02_contextvars.ContextVar('claim_owned_c02_operation', default=None)").body[0]
    if len(declarations) != 1 or ast.dump(declarations[0]) != ast.dump(expected):
        raise ContractError("ordinary C02 live-operation initialization changed")
    parents = {id(child): node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    reads = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Name) or node.id != live:
            continue
        if node is declarations[0].targets[0]:
            continue
        parent = parents.get(id(node))
        call = parents.get(id(parent))
        if (not isinstance(node.ctx, ast.Load) or not isinstance(parent, ast.Attribute)
                or parent.attr != "get" or not isinstance(call, ast.Call)
                or call.func is not parent or call.args or call.keywords):
            raise ContractError("ordinary C02 live operation regained a setter or alias")
        reads.append(node)
    allowed_reads = [node for name in ("_c02_acquired_operation_v1", "_c02_require_live_operation_v1")
                     for node in ast.walk(definitions[name]) if isinstance(node, ast.Name) and node.id == live]
    if len(reads) != 2 or {id(node) for node in reads} != {id(node) for node in allowed_reads}:
        raise ContractError("ordinary C02 live operation gained an unsupported consumer")
    consumers = {
        "_c02_project_owned_interval_v1": ("materialize_c02_owner_revisions_v1",),
        "_c02_source_census_v1": ("prepare_c02_correction_v1", "_c02_fresh_admission_v1"),
        "_resolve_c02_source_owner_v1": ("_c02_source_census_v1",),
    }
    for name, callers in consumers.items():
        uses = [node for node in ast.walk(tree) if isinstance(node, ast.Name) and node.id == name]
        caller_uses = [node for caller in callers for node in ast.walk(definitions[caller])
                       if isinstance(node, ast.Name) and node.id == name]
        if len(uses) != len(callers) or {id(node) for node in uses} != {id(node) for node in caller_uses}:
            raise ContractError("ordinary C02 observer gained an unsupported consumer: " + name)
    if any(isinstance(node, ast.Constant) and type(node.value) is str
           and any(name in node.value for name in (live, *consumers)) for node in ast.walk(tree)):
        raise ContractError("ordinary C02 selection has an indirect consumer")
    node = definitions["_c02_project_owned_interval_v1"]
    # Preserve the private signature and explanatory docstring. The same live
    # capability check supplies the original refusal; an unexpected return
    # remains closed rather than interpreting caller-supplied interval facts.
    refusal = b"    raise RotationError('C02 accepting effect requires the existing owned-stdio live operation')\n"
    edits = [(node.body[1].lineno-1, node.end_lineno, [
        b"    _c02_require_live_operation_v1(context)\n",
        refusal,
    ])]
    # Both exact owners begin with a docstring and the actual live-operation
    # guard. Keep those bytes, including the materializer's assignment and
    # Git-scope decorator; neither native tail can run in this source profile.
    for name in ("_c02_source_census_v1", "materialize_c02_owner_revisions_v1"):
        node = definitions[name]
        edits.append((node.body[2].lineno-1, node.end_lineno, [refusal]))
    # The removed census tail was this private resolver's sole consumer. Its
    # complete source and constructed repository controls remain authoritative.
    node = definitions["_resolve_c02_source_owner_v1"]
    edits.append((_projection_start(node)-1, node.end_lineno, []))
    for first, end, replacement in sorted(edits, reverse=True):
        lines[first:end] = replacement
    result = b"".join(lines)
    ast.parse(result)
    return result


# Build-time selections for the two existing artifact roles. These functions
# join the existing package owner; they are never loaded by an installed skill.

def canonical_claim_shell_projection(raw: bytes) -> bytes:
    """Keep default host selection; explicitly refuse the absent Pro adapter."""
    text = raw.decode("utf-8")
    specifications = (
        ("# Proposed, unapplied R0034 private-view", "run_claim_python()",
         (5592, "ba040195200bbe91196618157f4c0fd905011f3c170c04544cecd301b7196dcb"), ""),
        ("run_claim_python()", "select_claim_python()",
         (232, "ab570c3d09d4c512cb93115f013234d807c7da94543f41a3387a493f3e60139b"),
         'run_claim_python() {\n  local selected="$1"; shift\n'
         '  [ "${IMPLEMENTAUDIT_PYTHON_PROFILE+x}" != x ] || return 1\n'
         '  "$selected" "$@"\n}\n\n'),
        ('  if [ "${IMPLEMENTAUDIT_PYTHON_PROFILE+x}" = x ]; then',
         "  # Inspect executable identity",
         (487, "8ceb2e878b55d677ec2825885034db57f615624d459eba43189cbed333ae666b"),
         '  [ "${IMPLEMENTAUDIT_PYTHON_PROFILE+x}" != x ] || return 1\n'),
        ('if [ "${1:-}" = --inspect-runtime-profile ]; then', "controller='' supersede=''",
         (310, "1784bc482bf3cf0f5eb800dd6675c8b430ddf8d1b72da8d71a3627c70db57646"),
         'if [ "${1:-}" = --inspect-runtime-profile ]; then\n  exit 1\nfi\n\n'),
    )
    for start, end, identity, replacement in specifications:
        if text.count(start) != 1 or text.count(end) != 1:
            raise ContractError("canonical claim profile source boundary changed")
        first, last = text.index(start), text.index(end)
        part = text[first:last].encode("utf-8")
        require_equal("canonical claim exact profile source", (len(part), hashlib.sha256(part).hexdigest()), identity)
        text = text[:first] + replacement + text[last:]
    # Controllerless/micro dispatch does not call the interpreter selector.
    # Refuse a selected unavailable profile before that dispatch can allocate.
    if text.count("set -u\n") != 1:
        raise ContractError("canonical shell startup boundary changed")
    text = text.replace("set -u\n", "set -u\n[ \"${IMPLEMENTAUDIT_PYTHON_PROFILE+x}\" != x ] || exit 1\n", 1)
    return text.encode("utf-8")


def canonical_claim_environment_projection(raw: bytes) -> bytes:
    """Do not propagate an unavailable optional profile; leave default env exact."""
    tree = ast.parse(raw)
    definitions = [node for node in tree.body
                   if isinstance(node, ast.FunctionDef) and node.name == "git_environment"]
    if len(definitions) != 1:
        raise ContractError("canonical claim environment owner changed")
    predicate = ast.parse('os.name == "posix" and "IMPLEMENTAUDIT_PYTHON_PROFILE" in os.environ', mode="eval").body
    branches = [node for node in definitions[0].body
                if isinstance(node, ast.If) and ast.dump(node.test) == ast.dump(predicate)]
    if len(branches) != 1:
        raise ContractError("canonical claim profile propagation boundary changed")
    branch = branches[0]
    lines = raw.splitlines(keepends=True)
    part = b"".join(lines[branch.lineno-1:branch.end_lineno])
    require_equal("canonical claim exact profile propagation", (len(part), hashlib.sha256(part).hexdigest()),
                  (705, "7838f4c595b0e5bace3d6fda0f26e423505234550c1d8bb78547df2f54b832d2"))
    lines[branch.lineno-1:branch.end_lineno] = [
        b'    if "IMPLEMENTAUDIT_PYTHON_PROFILE" in os.environ:\n'
        b'        raise RotationError("runtime profile is unavailable in canonical plugin")\n'
    ]
    return b"".join(lines)


def canonical_route_host_projection(raw: bytes) -> bytes:
    """Keep common trust/currentness; refuse the role's absent optional adapter."""
    tree = ast.parse(raw)
    definitions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    predicate = ast.parse('"IMPLEMENTAUDIT_PYTHON_PROFILE" in os.environ', mode="eval").body
    lines = raw.splitlines(keepends=True)
    replacements = []
    for name, identity in (
        ("trusted_host_executable", (2632, "dab5c0e45f1cb7bebf67590f851a81dcd999e3669761c3ca2a99d2f634f0edb0")),
        ("pure_route_environment", (455, "54a99784a6dc67761929c9167fb22ba86465ac96923f8ba6c754bb8cbe6f8ed6")),
    ):
        if name not in definitions:
            raise ContractError("canonical route host owner changed")
        branches = [node for node in definitions[name].body
                    if isinstance(node, ast.If) and ast.dump(node.test) == ast.dump(predicate)]
        if len(branches) != 1:
            raise ContractError("canonical route optional profile boundary changed")
        branch = branches[0]
        part = b"".join(lines[branch.lineno-1:branch.end_lineno])
        require_equal("canonical route exact profile source", (len(part), hashlib.sha256(part).hexdigest()), identity)
        replacements.append((branch.lineno-1, branch.end_lineno))
    for first, last in sorted(replacements, reverse=True):
        lines[first:last] = [b'    if "IMPLEMENTAUDIT_PYTHON_PROFILE" in os.environ:\n'
                             b'        fail("runtime profile is unavailable in canonical plugin")\n']
    return b"".join(lines)


def ordinary_claim_pair(root: Path, role: str) -> dict[str, bytes]:
    """Derive each artifact's actual physical shell/companion from current owners."""
    if role not in {"canonical_plugin", "standalone_compatibility"}:
        raise ContractError("unknown ordinary helper artifact role")
    directory = root / "skills/implementaudit/scripts"
    full_companion = normalized_bytes(directory / "claim-run-rotation.py")
    companion = ordinary_claim_projection(full_companion)
    shell = normalized_bytes(directory / "claim-run.sh")
    if role == "canonical_plugin":
        companion = canonical_claim_environment_projection(companion)
        shell = canonical_claim_shell_projection(shell)
    old = (f"expected_bytes = {len(full_companion)}\nexpected_sha256 = \""
           + hashlib.sha256(full_companion).hexdigest() + "\"\n").encode()
    new = (f"expected_bytes = {len(companion)}\nexpected_sha256 = \""
           + hashlib.sha256(companion).hexdigest() + "\"\n").encode()
    if shell.count(old) != 1:
        raise ContractError("ordinary claim shell does not bind its current full companion")
    shell = shell.replace(old, new, 1)
    return {"claim-run.sh": shell, "claim-run-rotation.py": companion}


def ordinary_route_projection(root: Path, *, artifact_role: str | None = None) -> bytes:
    """Select the declared ordinary source profile, preserving exact owner bodies.

    This is deterministic build-time source selection. The output is readable
    Python, with no runtime decoder, generated dispatch owner or source search.
    Full repository native/history/executable domains remain in the full owner.
    """
    raw = _manifest_source(root, ORDINARY_ROUTE_OWNER)
    tree = ast.parse(raw)
    lines = raw.splitlines(keepends=True)
    definitions = {node.name: node for node in tree.body
                   if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
    # Retain this exact existing-owner initialization before policy startup.
    # Other top-level control flow is not part of this declaration projection.
    load_initializers = [node for node in tree.body if isinstance(node, ast.Try)
        and any(isinstance(item, ast.Assign)
                and _projection_targets(item) == {"_ROUTE_LOAD_IDENTITY_V1"}
                for item in node.body)]
    if len(load_initializers) != 1:
        raise ContractError("ordinary route load initialization is absent or ambiguous")
    load_initializer = load_initializers[0]
    boundaries = ORDINARY_RECOVERY_BOUNDARIES | ORDINARY_RESOLVER_BOUNDARIES
    if not ORDINARY_ROUTE_ROOTS | boundaries <= definitions.keys():
        raise ContractError("ordinary route source profile entries changed")
    edges = {name: {item.id for item in ast.walk(node) if isinstance(item, ast.Name)} & definitions.keys()
             for name, node in definitions.items()}
    selected = set(ORDINARY_ROUTE_ROOTS)
    pending = list(selected)
    while pending:
        for name in edges[pending.pop()] - boundaries - selected:
            selected.add(name)
            pending.append(name)
    used_boundaries = set().union(*(edges[name] & boundaries for name in selected))
    if not {"_r0039_original14_current_view_v1", "original14_retained_predecessor_v1",
            "validated_v3_predecessor"} <= selected:
        raise ContractError("ordinary projection lost its existing historical/current readers")
    if "read_current_route_scope_v1" in selected:
        raise ContractError("repository C03 acquisition entered the ordinary source profile")
    assignments = [node for node in tree.body if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))]
    names = set().union(*({item.id for item in ast.walk(definitions[name]) if isinstance(item, ast.Name)}
                         for name in selected))
    retained_assignments = set()
    while True:
        added = [index for index, node in enumerate(assignments)
                 if index not in retained_assignments and _projection_targets(node) & names]
        if not added:
            break
        for index in added:
            retained_assignments.add(index)
            names.update(item.id for item in ast.walk(assignments[index]) if isinstance(item, ast.Name))
    assignment_ids = {id(assignments[index]) for index in retained_assignments}
    pair = {}
    for name in ("claim-run.sh", "claim-run-rotation.py"):
        data = normalized_bytes(root / "skills/implementaudit/scripts" / name)
        pair[name] = (len(data), hashlib.sha256(data).hexdigest())
    literal = {}
    owner_pairs = []
    for node in assignments:
        targets = _projection_targets(node)
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, TypeError):
            continue
        for name in targets:
            if not isinstance(node, ast.AugAssign):
                literal[name] = value
        if targets & {"_R0039_RETAINED_PREDECESSOR_OWNER_V1", "_R0039_RETAINED_PREDECESSOR_OWNERS_V1"}:
            owner_pairs.extend([value] if isinstance(value, dict) else value)
    if pair not in owner_pairs or literal.get("_R0034_PRIVATE_PROFILE_CLAIM_V1") != pair["claim-run.sh"]:
        raise ContractError("ordinary selected current helper pair lacks its exact full-owner source profile")
    resolver = normalized_bytes(root / "skills/implementaudit/scripts/resolve-internal-skill.py")
    require_equal("ordinary captured resolver profile", literal.get("_R0034_RESOLVER_CAPTURE_SOURCE_V1"),
                  (len(resolver), hashlib.sha256(resolver).hexdigest()))
    references = ("routing.md", "continuity.md", "transcript-contract.md", "host-session-binding.md")
    require_equal("ordinary instruction owner domain", literal.get("_R0034_ORDINARY_REFERENCE_NAMES_V1"), references)
    require_equal("repository instruction owner domain", literal.get("_R0033_PACKAGE_REFERENCE_NAMES_V1"),
                  ("route-obligations.md",))
    if artifact_role is not None:
        artifact_pair = ordinary_claim_pair(root, artifact_role)
        pair = {name: (len(data), hashlib.sha256(data).hexdigest())
                for name, data in artifact_pair.items()}
    replacements = {
        "_R0039_RETAINED_PREDECESSOR_OWNER_V1": pair,
        "_R0039_RETAINED_PREDECESSOR_OWNERS_V1": (pair,),
        "_R0034_PRIVATE_PROFILE_CLAIM_V1": (None if artifact_role == "canonical_plugin" else pair["claim-run.sh"]),
        "_R0033_PACKAGE_REFERENCE_NAMES_V1": references,
    }
    emitted = set()
    chunks = [("#!/usr/bin/env python3\n# Generated by scripts/package-contract.py; edit the full R0033 owner and regenerate.\n"
               "# Full owner SHA-256: " + hashlib.sha256(raw).hexdigest() + "\n").encode()]

    def exact(node):
        return b"".join(lines[_projection_start(node)-1:node.end_lineno])

    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)) or (
                isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                and type(node.value.value) is str):
            chunk = exact(node)
        elif node is load_initializer:
            chunk = exact(node)
        elif id(node) in assignment_ids:
            replaced = _projection_targets(node) & replacements.keys()
            if replaced:
                if len(replaced) != 1:
                    raise ContractError("ordinary source profile has a mixed assignment")
                name = next(iter(replaced))
                if name in emitted:
                    continue
                chunk = (name + " = " + repr(replacements[name]) + "\n").encode()
                emitted.add(name)
            else:
                chunk = exact(node)
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            if node.name in selected:
                chunk = exact(node)
            elif node.name in used_boundaries:
                header = b"".join(lines[node.lineno-1:node.body[0].lineno-1])
                if not header.rstrip().endswith(b":"):
                    raise ContractError("ordinary boundary has an unsupported source header")
                message = ("ordinary package requires its qualified current resolver capture source; "
                           "preserve older selection for the complete repository owner"
                           if node.name in ORDINARY_RESOLVER_BOUNDARIES else
                           "ordinary package does not select repository-native recovery composition: " + node.name
                           + "; preserve custody for the entitled repository owner")
                chunk = header + ("    fail(" + repr(message) + ', decision="PENDING")\n').encode()
            else:
                continue
        else:
            continue
        chunks.append(chunk + b"\n\n")
    chunks.append(b'if __name__ == "__main__":\n    sys.exit(main())\n')
    result = b"".join(chunks)
    if artifact_role == "canonical_plugin":
        result = canonical_route_host_projection(result)
    # Repository-only bodies supplied these imports. They are not ordinary
    # APIs or namespace lookups; leave every selected function/constant intact.
    generated = ast.parse(result)
    unused = {"copy", "datetime", "math"}
    if any((isinstance(item, ast.Name) and item.id in unused)
           or (isinstance(item, ast.Constant) and type(item.value) is str and item.value in unused)
           for item in ast.walk(generated)):
        raise ContractError("ordinary route import regained a consumer")
    for declaration in (b"import copy\n", b"from datetime import datetime\n", b"import math\n"):
        if result.count(declaration) != 1:
            raise ContractError("ordinary route import declaration changed")
        result = result.replace(declaration, b"", 1)
    ast.parse(result)
    return result


# Explicit ordinary specialization of one source-owned observation helper.
# Native acquisition is already nonreturning in this package profile; retain
# the exact full-source helper in repository/native composition.
ORDINARY_COMPILER_OBSERVATION_OWNER_V1 = (10956, '5513d3617cce1a1647e00c26f9b741ebe64e422544f95d226c60d9c9bc94d2c5')
ORDINARY_COMPILER_OBSERVATION_REPOSITORY_IFS = (
    "repo_root is not None",
    "repo_root is not None and any(node['route_scopes'] for node in preliminary['nodes'])",
    "route_available",
    "_episode_outputs is not None and receiver_binding is not None and combined_route_read",
    "episode is not None",
    "route_observation is not None and _route_observation_value(route_observation) != acquired_route",
    "route_observation is not None and route_observation.receiver_binding != receiver_binding",
    "repo_root is not None and not shared_currentness and _native_continuity(repo_root, run_root, **source_output) != before",
    "producer is not None and not combined_route_read",
    "producer is not None",
)


def _ordinary_compiler_observation_projection(raw: bytes) -> bytes:
    """Select the exact constructed path after the already-closed native gate.

    This is one reviewed owner-body selection, not a general control-flow
    optimizer. Keep every other generated definition and every source byte
    outside the ten explicitly inapplicable branches. No runtime flag or
    alternative acquisition path is introduced.
    """
    tree = ast.parse(raw)
    definitions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    name = "_observe_native_run_current_sources_v1"
    if name not in definitions or "_native_continuity" not in definitions:
        raise ContractError("ordinary compiler observation owner is absent")
    continuity = definitions["_native_continuity"]
    # The preceding five-boundary projection retains argument guards and ends
    # in this unconditional unavailability. No native positive may reach the
    # removed branches under the selected package source profile.
    if (not isinstance(continuity.body[-1], ast.Raise)
            or any(isinstance(item, (ast.Return, ast.Yield, ast.YieldFrom))
                   for item in ast.walk(continuity))):
        raise ContractError("ordinary native continuity is no longer a closed acquisition")
    node = definitions[name]
    lines = raw.splitlines(keepends=True)
    original = b"".join(lines[_projection_start(node)-1:node.end_lineno])
    require_equal("ordinary observation exact owner body", (len(original), hashlib.sha256(original).hexdigest()),
                  ORDINARY_COMPILER_OBSERVATION_OWNER_V1)
    tests = {ast.dump(ast.parse(value, mode="eval").body) for value in ORDINARY_COMPILER_OBSERVATION_REPOSITORY_IFS}
    branches = [item for item in ast.walk(node) if isinstance(item, ast.If) and ast.dump(item.test) in tests]
    if (len(branches) != len(tests) or {ast.dump(item.test) for item in branches} != tests
            or any(item.orelse for item in branches)):
        raise ContractError("ordinary observation repository branches changed")
    spans = sorted((item.lineno-1, item.end_lineno) for item in branches)
    if any(left[1] > right[0] for left, right in zip(spans, spans[1:])):
        raise ContractError("ordinary observation repository branches overlap")
    # Remove only these exact repository branches. All constructed filesystem
    # reads, compile calls, output writes/yield, exception timing and closing
    # comparisons retain their original code and order, including source-path
    # resolution and expected_current refusal after input acquisition.
    for first, end in reversed(spans):
        del lines[first:end]
    result = b"".join(lines)
    ast.parse(result)
    return result


def ordinary_compiler_projection(raw: bytes) -> bytes:
    """Keep every public/documented pure or constructed API; hold five repository acquisitions."""
    tree = ast.parse(raw)
    nodes = list(tree.body)
    lines = raw.splitlines(keepends=True)
    definition_types = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    indices = {}
    for index, node in enumerate(nodes):
        if isinstance(node, definition_types):
            indices[node.name] = index
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            indices.update({name:index for name in _projection_targets(node)})
    public = {node.name for node in nodes if isinstance(node, definition_types) and not node.name.startswith("_")}
    roots = public | ORDINARY_COMPILER_PRIVATE_APIS
    if len(public) != 39 or not roots | ORDINARY_COMPILER_BOUNDARIES <= indices.keys():
        raise ContractError("ordinary compiler public/source profile changed; receive the owner contract")
    selected = {indices[name] for name in roots}
    for index, node in enumerate(nodes):
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            if any(not name.startswith("_") for name in _projection_targets(node)):
                selected.add(index)
        elif not isinstance(node, definition_types):
            selected.add(index)
    boundaries = {}
    for name in ORDINARY_COMPILER_BOUNDARIES:
        node = nodes[indices[name]]
        if name == "_native_continuity":
            opening = [item for item in node.body if isinstance(item, ast.Assign)
                       and isinstance(item.value, ast.Call) and isinstance(item.value.func, ast.Name)
                       and item.value.func.id == "_native_static_owner_module_v1"
                       and _projection_targets(item) == {"owner", "owner_path", "owner_raw"}]
            if len(opening) != 1:
                raise ContractError("ordinary continuity acquisition boundary changed")
            first = opening[0].lineno
        else:
            first = node.body[0].lineno
        prefix = b"".join(lines[_projection_start(node)-1:first-1])
        message = ("native route producer is unavailable" if name == "_native_route_scope_module_v1"
                   else "native static source owner is unavailable or changed")
        boundaries[name] = prefix + ("    raise WorkGraphError(" + repr(message) + ")\n\n\n").encode()
    boundary_trees = {name:ast.parse(value) for name,value in boundaries.items()}

    def references(node):
        subject = boundary_trees[node.name] if isinstance(node, definition_types) and node.name in boundaries else node
        return {item.id for item in ast.walk(subject) if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Load)}

    while True:
        more = {indices[name] for index in selected for name in references(nodes[index]) if name in indices}
        if more <= selected:
            break
        selected |= more
    chunks = []
    for index,node in enumerate(nodes):
        if index not in selected:
            continue
        start = _projection_start(node)-1
        end = _projection_start(nodes[index+1])-1 if index+1<len(nodes) else len(lines)
        section = b"".join(lines[0 if index==0 else start:end])
        chunks.append(boundaries.get(getattr(node,"name",None),section))
    result = b"".join(chunks)
    ast.parse(result)
    result = _ordinary_compiler_observation_projection(result)
    result = _ordinary_compiler_envelope_projection(result)
    # The five unavailable acquisitions were the sole subprocess consumers.
    # Keep the full compiler import in its repository/source owner.
    generated = ast.parse(result)
    if (result.count(b"import subprocess\n") != 1
            or any((isinstance(item, ast.Name) and item.id == "subprocess")
                   or (isinstance(item, ast.Constant) and item.value == "subprocess")
                   for item in ast.walk(generated))):
        raise ContractError("ordinary compiler subprocess dependency regained a consumer")
    return result.replace(b"import subprocess\n", b"", 1)


def _ordinary_compiler_envelope_projection(raw: bytes) -> bytes:
    """Retain lazy native envelope entry; its closed acquisition never yields."""
    tree = ast.parse(raw)
    lines = raw.splitlines(keepends=True)
    definitions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    pins = {
        "_observe_native_sources_v2": (2426, "3bb1a7946a27c0a267628ba1452955e3304eed493990c30dd799d440ae0033ec"),
        "observe_native_run_v1": (641, "3b292fa86644d16ceb30163f52ca48622a3e65221146b7e38c223f8ec9828b08"),
    }
    for name, pin in pins.items():
        if name not in definitions:
            raise ContractError("ordinary compiler envelope owner is absent")
        node = definitions[name]
        part = b"".join(lines[_projection_start(node)-1:node.end_lineno])
        require_equal("ordinary compiler envelope exact source: " + name,
                      (len(part), hashlib.sha256(part).hexdigest()), pin)
    continuity = definitions.get("_native_continuity")
    if (continuity is None or not isinstance(continuity.body[-1], ast.Raise)
            or any(isinstance(node, (ast.Return, ast.Yield, ast.YieldFrom))
                   for node in ast.walk(continuity))):
        raise ContractError("ordinary compiler envelope acquisition is no longer closed")
    node = definitions["_observe_native_sources_v2"]
    entries = [item for item in node.body if isinstance(item, ast.With)]
    if len(entries) != 1:
        raise ContractError("ordinary compiler envelope entry changed")
    # Keep the None guard, private list creation, argument evaluation and actual
    # context entry. Its body and closing envelope checks cannot be reached.
    first = entries[0].body[0].lineno-1
    lines[first:node.end_lineno] = [
        b"        yield raw  # Existing acquisition above never yields in this package profile.\n",
    ]
    result = b"".join(lines)
    generated = ast.parse(result)
    generated_lines = result.splitlines(keepends=True)
    closed_profiles = {
        "_NATIVE_REQUIRE_VERIFICATION_EQUIVALENCE": (189, "d329f9d48c57a99591ac4ee9bfdb9a746f0804c32c93e18413d5e71b94f95c13"),
        "_NATIVE_COMBINED_CURRENT_PAIR_V1": (181, "aa0f9b15870492e5e3b0c36243e26477069c1b73f22b98fc38fae6fd3906cad1"),
    }
    declarations = [node for node in generated.body if isinstance(node, ast.Assign)
                    and _projection_targets(node) & closed_profiles.keys()]
    if len(declarations) != len(closed_profiles):
        raise ContractError("ordinary compiler envelope profile declarations changed")
    targets = {id(target) for node in declarations for target in node.targets}
    if any((isinstance(node, ast.Name) and node.id in closed_profiles and id(node) not in targets)
           or (isinstance(node, ast.Constant) and type(node.value) is str
               and any(name in node.value for name in closed_profiles)) for node in ast.walk(generated)):
        raise ContractError("ordinary compiler envelope profile regained a consumer")
    for node in sorted(declarations, key=lambda item: item.lineno, reverse=True):
        names = _projection_targets(node)
        if len(names) != 1:
            raise ContractError("ordinary compiler envelope profile shares an assignment")
        name = next(iter(names))
        part = b"".join(generated_lines[node.lineno-1:node.end_lineno])
        require_equal("ordinary compiler envelope exact profile: " + name,
                      (len(part), hashlib.sha256(part).hexdigest()), closed_profiles[name])
        del generated_lines[node.lineno-1:node.end_lineno]
    result = b"".join(generated_lines)
    ast.parse(result)
    return result


def ordinary_source_projections(root: Path, *, write: bool = False) -> None:
    """Check the actual source/Git discovery population, or explicitly regenerate it."""
    generated = {
        "route-ordinary.py": ordinary_route_projection(root),
        "route_request_policy.py": _manifest_source(root, ORDINARY_POLICY_OWNER),
    }
    directory = root / "skills/implementaudit/scripts"
    if directory.absolute() != directory.resolve(strict=True):
        raise ContractError("ordinary generated source directory traverses an alias")
    for name, raw in generated.items():
        path = directory / name
        if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
            raise ContractError(f"ordinary generated source is aliased: {name}")
        if write:
            path.write_bytes(raw)
            if os.name != "nt":
                path.chmod(0o755)
        if not path.is_file() or normalized_bytes(path) != raw:
            raise ContractError(f"ordinary generated source is absent or stale: {name}; run --write-ordinary-projections")


def source_skill_entries(root: Path) -> list[tuple[Path, bytes, int]]:
    skill_root = root / "skills/implementaudit"
    if skill_root.is_symlink():
        raise ContractError("package source root must not be a symlink: skills/implementaudit")
    tracked = set(
        git_output(root, "ls-files", "--", "skills/implementaudit").splitlines()
    )
    entries: list[tuple[Path, bytes, int]] = []
    for path in sorted(skill_root.rglob("*"), key=lambda value: value.as_posix()):
        if path.is_symlink():
            raise ContractError(
                f"package source member must not be a symlink: {path.relative_to(root).as_posix()}"
            )
        if not path.is_file():
            continue
        relative = PurePosixPath(path.relative_to(skill_root).as_posix())
        repo_relative = f"skills/implementaudit/{relative.as_posix()}"
        if repo_relative not in tracked:
            raise ContractError(
                f"untracked package member cannot bless its own inventory: {repo_relative}"
            )
        if blocked_path(relative):
            raise ContractError(f"blocked file selected for package: {relative.as_posix()}")
        mode = 0o755 if relative.parts and relative.parts[0] == "scripts" else 0o644
        entries.append((Path(relative.as_posix()), normalized_bytes(path), mode))
    if not entries or entries[0][0].as_posix() != "SKILL.md":
        if not any(path.as_posix() == "SKILL.md" for path, _data, _mode in entries):
            raise ContractError("governor SKILL.md is absent from package payload")
    return entries


def internal_skill_entries(root: Path) -> list[tuple[str, bytes, int]]:
    """Return canonical plugin members for the exact internal skill population."""
    tracked = set(git_output(root, "ls-files", "--", "skills").splitlines())
    entries: list[tuple[str, bytes, int]] = []
    for skill_name in EXPECTED_REQUIRED_SKILLS[1:]:
        relative = f"skills/{skill_name}/SKILL.md"
        if relative not in tracked:
            raise ContractError(
                f"untracked package member cannot bless its own inventory: {relative}"
            )
        path = root / relative
        if path.is_symlink() or not path.is_file():
            raise ContractError(f"required internal skill is missing or non-regular: {relative}")
        entries.append((relative, normalized_bytes(path), 0o644))
    return entries


def standalone_internal_procedure_entries(
    plugin_child_entries: list[tuple[str, bytes, int]],
) -> list[tuple[str, bytes, int]]:
    """Project child cognition without exposing standalone child SKILL.md files."""
    projections: list[tuple[str, bytes, int]] = []
    for source_name, source_data, _mode in plugin_child_entries:
        skill_name = PurePosixPath(source_name).parts[1]
        text = source_data.decode("utf-8")
        projected, count = re.subn(r"\A---\n.*?\n---\n+", "", text, count=1, flags=re.S)
        if count != 1:
            raise ContractError(f"internal skill frontmatter cannot be projected: {source_name}")
        projected = re.sub(
            r"\.\.[\\/]+implementaudit[\\/]+"
            r"((?:references|scripts|templates)[\\/]+[^`\r\n]+)",
            lambda match: "../" + match.group(1).replace("\\", "/"),
            projected,
        )
        projections.append((f"internal-procedures/{skill_name}.md", projected.encode("utf-8"), 0o644))
    return projections


def artifact_payload_entries(
    root: Path,
    role: str,
    contract: dict[str, Any],
) -> list[tuple[str, bytes, int]]:
    """Derive every non-inventory member for one artifact from canonical source."""
    ordinary_source_projections(root)
    # The source/Git discovery population retains the full existing claim
    # pair. Each archive gets its own explicitly derived ordinary pair and
    # the exact route source that binds those physical bytes.
    claim_pair = ordinary_claim_pair(root, role)
    route = ordinary_route_projection(root, artifact_role=role)
    skill_entries = []
    for path, data, mode in source_skill_entries(root):
        name = path.as_posix()
        if name == "scripts/host-runtime-view.py" and role == "canonical_plugin":
            continue
        if name == "references/repo-state-comparison.md" and role == "canonical_plugin":
            # This new constructor row applies only to the source/Git and
            # standalone populations; canonical has neither row nor executable.
            row = b'helper-route: scripts/host-runtime-view.py|R|granted-pro-profile|references/routing.md#captured-ordinary-procedures|-|<command> <source-roots> <data-roots> <repo>|no-runtime-grant\n'
            if data.count(row) != 1:
                raise ContractError("standalone constructor applicability row changed")
            data = data.replace(row, b"", 1)
        if name == "scripts/compile-work-graph.py":
            data = ordinary_compiler_projection(data)
        elif name == "scripts/route-ordinary.py":
            data = route
        elif name in {"scripts/claim-run.sh", "scripts/claim-run-rotation.py"}:
            data = claim_pair[path.name]
        skill_entries.append((path, data, mode))
    if any(path.name == "route-transaction.py" for path, _, _ in skill_entries):
        raise ContractError("full repository route owner cannot enter an ordinary package")
    child_entries = internal_skill_entries(root)
    # Only the packaged registry uses standard compact JSON. The readable
    # source registry and inventory representation remain unchanged; role
    # verification derives these same bytes and compares every parsed value.
    package_data = (json.dumps(load_json(root / CONTRACT_PATH), sort_keys=True,
                               separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")
    if role == "canonical_plugin":
        entries: list[tuple[str, bytes, int]] = [
            (
                ".codex-plugin/plugin.json",
                normalized_bytes(root / ".codex-plugin/plugin.json"),
                0o644,
            ),
            (
                ".claude-plugin/plugin.json",
                normalized_bytes(root / ".claude-plugin/plugin.json"),
                0o644,
            ),
            (
                ".claude-plugin/marketplace.json",
                normalized_bytes(root / ".claude-plugin/marketplace.json"),
                0o644,
            ),
            (PACKAGE_NAME, package_data, 0o644),
        ]
        entries.extend(
            (f"skills/implementaudit/{relative.as_posix()}", data, mode)
            for relative, data, mode in skill_entries
        )
        entries.extend(child_entries)
        return entries
    if role == "standalone_compatibility":
        entries = [(PACKAGE_NAME, package_data, 0o644)]
        entries.extend(
            (relative.as_posix(), data, mode) for relative, data, mode in skill_entries
        )
        entries.extend(standalone_internal_procedure_entries(child_entries))
        return entries
    raise ContractError(f"unknown artifact role: {role}")


def build_artifacts(root: Path, output_dir: Path, contract: dict[str, Any]) -> list[Path]:
    identity = source_identity(root)
    plugin_entries = artifact_payload_entries(root, "canonical_plugin", contract)
    plugin_inventory = inventory_bytes("canonical_plugin", contract, identity, plugin_entries)
    plugin_entries.append((INVENTORY_NAME, plugin_inventory, 0o644))

    standalone_entries = artifact_payload_entries(root, "standalone_compatibility", contract)
    standalone_inventory = inventory_bytes(
        "standalone_compatibility", contract, identity, standalone_entries
    )
    standalone_entries.append((INVENTORY_NAME, standalone_inventory, 0o644))

    zopfli_module = _BuildLocalZopfli(require_zopfli())
    plugin_path = output_dir / contract["generated_projections"]["canonical_plugin"]["artifact"]
    standalone_path = output_dir / contract["generated_projections"]["standalone_compatibility"]["artifact"]
    try:
        write_archive(plugin_path, plugin_entries, zopfli_module)
        write_archive(standalone_path, standalone_entries, zopfli_module)
    finally:
        zopfli_module.clear()
    verify_artifact(root, "canonical_plugin", plugin_path, contract)
    verify_artifact(root, "standalone_compatibility", standalone_path, contract)
    return [plugin_path, standalone_path]


def verify_artifact(
    root: Path,
    role: str,
    asset: Path,
    contract: dict[str, Any],
    require_clean_source: bool = False,
) -> None:
    if role not in EXPECTED_PROJECTIONS:
        raise ContractError(f"unknown artifact role: {role}")
    expected_name = contract["generated_projections"][role]["artifact"]
    if asset.name != expected_name:
        raise ContractError(f"{role} artifact name must be {expected_name}")
    try:
        zf = zipfile.ZipFile(asset)
    except (FileNotFoundError, zipfile.BadZipFile) as exc:
        raise ContractError(f"invalid or missing artifact: {asset}") from exc
    with zf:
        infos = zf.infolist()
        names = [info.filename for info in infos]
        if names != sorted(names):
            raise ContractError(f"{role} archive entries are not sorted")
        if len(names) != len(set(names)):
            raise ContractError(f"{role} archive contains duplicate paths")
        for info in infos:
            relative = PurePosixPath(info.filename)
            if relative.is_absolute() or ".." in relative.parts or "\\" in info.filename:
                raise ContractError(f"unsafe archive path: {info.filename}")
            if info.create_system != 3 or info.compress_type != zipfile.ZIP_DEFLATED:
                raise ContractError(f"non-canonical ZIP metadata: {info.filename}")
            if info.extra or info.comment:
                raise ContractError(f"unexpected ZIP metadata: {info.filename}")
            observed_mode = stat.S_IMODE(info.external_attr >> 16)
            observed_type = stat.S_IFMT(info.external_attr >> 16)
            if observed_type != stat.S_IFREG:
                raise ContractError(f"archive member is not a regular file: {info.filename}")
            expected_mode = 0o755 if (
                info.filename.startswith("scripts/")
                or info.filename.startswith("skills/implementaudit/scripts/")
            ) else 0o644
            if observed_mode != expected_mode:
                raise ContractError(f"mode mismatch for {info.filename}")
            if info.filename.endswith(".sh") and b"\r\n" in zf.read(info.filename):
                raise ContractError(f"shell script contains CRLF: {info.filename}")

        required_meta = {PACKAGE_NAME, INVENTORY_NAME}
        if not required_meta.issubset(names):
            raise ContractError(f"{role} artifact lacks package identity or inventory")
        embedded_contract = json.loads(zf.read(PACKAGE_NAME).decode("utf-8"))
        require_equal("embedded package contract", embedded_contract, contract)
        inventory = json.loads(zf.read(INVENTORY_NAME).decode("utf-8"))
        require_equal("inventory schema", inventory.get("schema"), contract["inventory_contract"]["format"])
        require_equal("inventory role", inventory.get("artifact_role"), role)
        for field in (
            "package_name",
            "runtime_version",
            "release_family",
            "public_governor",
            "required_skills",
            "internal_skills",
        ):
            require_equal(f"inventory {field}", inventory.get(field), contract[field])
        source = inventory.get("source")
        if not isinstance(source, dict) or set(source) != {"commit", "tree", "worktree_state"}:
            raise ContractError("inventory source binding is incomplete")
        if source["worktree_state"] not in {"clean", "dirty"}:
            raise ContractError("inventory worktree_state must be clean or dirty")
        if require_clean_source and source["worktree_state"] != "clean":
            raise ContractError("release/install artifact source binding is dirty")
        if not re.fullmatch(r"[0-9a-f]{40}", str(source["commit"])) or not re.fullmatch(
            r"[0-9a-f]{40}", str(source["tree"])
        ):
            raise ContractError("inventory commit/tree identity is malformed")
        require_equal("inventory source binding", source, source_identity(root))

        observed_members = []
        for name in names:
            if name == INVENTORY_NAME:
                continue
            data = zf.read(name)
            observed_members.append(
                {"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            )
        require_equal("inventory members", inventory.get("members"), observed_members)

        expected_entries = artifact_payload_entries(root, role, contract)
        expected_member_data = {
            name: data for name, data, _mode in expected_entries
        }
        require_equal(
            f"{role} source member population",
            sorted(name for name in names if name != INVENTORY_NAME),
            sorted(expected_member_data),
        )
        for name, expected_data in expected_member_data.items():
            require_equal(
                f"{role} source parity for {name}",
                zf.read(name),
                expected_data,
            )

        if role == "canonical_plugin":
            required = {
                ".codex-plugin/plugin.json",
                ".claude-plugin/plugin.json",
                ".claude-plugin/marketplace.json",
                "skills/implementaudit/SKILL.md",
            }
            if not required.issubset(names):
                raise ContractError("canonical plugin is missing a host manifest or governor")
            skill_names = sorted(
                PurePosixPath(name).parts[1]
                for name in names
                if len(PurePosixPath(name).parts) >= 3
                and PurePosixPath(name).parts[0] == "skills"
                and PurePosixPath(name).name == "SKILL.md"
            )
            require_equal(
                "canonical plugin skill population",
                skill_names,
                sorted(EXPECTED_REQUIRED_SKILLS),
            )
            for child in EXPECTED_REQUIRED_SKILLS[1:]:
                prefix = f"skills/{child}/"
                child_members = [name for name in names if name.startswith(prefix)]
                require_equal(
                    f"canonical plugin {child} member population",
                    child_members,
                    [f"{prefix}SKILL.md"],
                )
            expected_children = {
                name: data for name, data, _mode in internal_skill_entries(root)
            }
            for name, expected_data in expected_children.items():
                require_equal(
                    f"canonical plugin source parity for {name}",
                    zf.read(name),
                    expected_data,
                )
        else:
            if "SKILL.md" not in names or any(name.startswith("skills/") for name in names):
                raise ContractError("standalone projection must flatten the governor to archive root")
            if any(name.startswith(".codex-plugin/") or name.startswith(".claude-plugin/") for name in names):
                raise ContractError("standalone projection must exclude host plugin manifests")
            expected_procedures = sorted(
                f"internal-procedures/{name}.md" for name in EXPECTED_REQUIRED_SKILLS[1:]
            )
            observed_procedures = sorted(
                name for name in names if name.startswith("internal-procedures/")
            )
            require_equal(
                "standalone internal procedure population",
                observed_procedures,
                expected_procedures,
            )
            for name in observed_procedures:
                procedure = zf.read(name)
                if procedure.startswith(b"---\n"):
                    raise ContractError(
                        f"standalone internal procedure retains discoverable frontmatter: {name}"
                    )
                if re.search(rb"\.\.[\\/]+implementaudit[\\/]+", procedure):
                    raise ContractError(
                        f"standalone internal procedure retains plugin-relative owner path: {name}"
                    )
                for relative in re.findall(
                    r"`(\.\./(?:references|scripts|templates)/[^`]+)`",
                    procedure.decode("utf-8"),
                ):
                    resolved = posixpath.normpath(
                        posixpath.join(PurePosixPath(name).parent.as_posix(), relative)
                    )
                    if resolved not in names:
                        raise ContractError(
                            "standalone internal procedure reference is unreachable: "
                            f"{name} -> {relative}"
                        )
            expected_projection_entries = standalone_internal_procedure_entries(
                internal_skill_entries(root)
            )
            expected_projection_data = {
                name: data for name, data, _mode in expected_projection_entries
            }
            for name, expected_data in expected_projection_data.items():
                require_equal(
                    f"standalone internal procedure source parity for {name}",
                    zf.read(name),
                    expected_data,
                )

    enforce_budget_size(contract, role, asset.stat().st_size)


def enforce_budget_size(contract: dict[str, Any], role: str, size: int) -> None:
    budgets = contract["budgets"]
    if role not in budgets:
        raise ContractError(f"unknown artifact budget role: {role}")
    if size < 0:
        raise ContractError("artifact byte size must be non-negative")
    cap = budgets[role]["cap_bytes"]
    if size > cap:
        raise ContractError(f"{role} artifact exceeds reviewed cap: {size} > {cap} bytes")
    reserve = budgets[role]["reserve_bytes"]
    headroom = cap - size
    if headroom < reserve:
        raise ContractError(
            f"{role} artifact violates required reserve: {headroom} < {reserve} bytes "
            f"({size} bytes; reviewed cap {cap})"
        )


def installed_member_mode_matches(path: Path, expected_mode: int) -> bool:
    if os.name not in {"posix", "nt"}:
        raise ContractError(f"installed member permissions unsupported on platform: {os.name}")
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode):
        return False
    observed = stat.S_IMODE(metadata.st_mode)
    if os.name == "posix":
        return observed == expected_mode
    # Native Windows chmod represents read/write state, not POSIX execute or
    # owner/group/other bits. Exact logical ZIP modes remain checked separately.
    attributes = getattr(metadata, "st_file_attributes", None)
    return (
        expected_mode in {0o644, 0o755}
        and type(attributes) is int and attributes >= 0
        and not attributes & (stat.FILE_ATTRIBUTE_READONLY | stat.FILE_ATTRIBUTE_REPARSE_POINT)
        and observed & (stat.S_IREAD | stat.S_IWRITE) == (stat.S_IREAD | stat.S_IWRITE)
        and not observed & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX)
    )


def read_installed_inventory(target: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    if target.is_symlink() or not target.is_dir():
        raise ContractError("installed plugin target must be a real directory")
    inventory = load_json(target / INVENTORY_NAME)
    package = load_json(target / PACKAGE_NAME)
    if inventory.get("schema") != "implementaudit.package-inventory.v1":
        raise ContractError("installed plugin inventory schema is invalid")
    if inventory.get("artifact_role") != "canonical_plugin":
        raise ContractError("installed target is not the canonical plugin role")
    for field in (
        "package_name",
        "runtime_version",
        "release_family",
        "public_governor",
        "required_skills",
        "internal_skills",
    ):
        if inventory.get(field) != package.get(field):
            raise ContractError(f"installed package/inventory disagree on {field}")
    members = inventory.get("members")
    if not isinstance(members, list):
        raise ContractError("installed inventory members must be a list")
    expected_paths = {INVENTORY_NAME}
    for member in members:
        if not isinstance(member, dict) or set(member) != {"path", "bytes", "sha256"}:
            raise ContractError("installed inventory member shape is invalid")
        relative = PurePosixPath(str(member["path"]))
        if relative.is_absolute() or ".." in relative.parts:
            raise ContractError(f"unsafe installed inventory path: {relative}")
        expected_paths.add(relative.as_posix())
        path = target.joinpath(*relative.parts)
        if path.is_symlink() or not path.is_file():
            raise ContractError(f"installed plugin member missing or non-regular: {relative}")
        data = path.read_bytes()
        if len(data) != member["bytes"] or hashlib.sha256(data).hexdigest() != member["sha256"]:
            raise ContractError(f"installed plugin member identity mismatch: {relative}")
    observed_paths = {
        path.relative_to(target).as_posix()
        for path in target.rglob("*")
        if path.is_file() or path.is_symlink()
    }
    if observed_paths != expected_paths:
        extra = sorted(observed_paths - expected_paths)
        missing = sorted(expected_paths - observed_paths)
        raise ContractError(
            f"installed plugin population mismatch: missing={missing} extra={extra}"
        )
    for name in expected_paths:
        expected_mode = 0o755 if name.startswith("skills/implementaudit/scripts/") else 0o644
        if not installed_member_mode_matches(target / name, expected_mode):
            raise ContractError(f"installed plugin member mode mismatch: {name}")
    return package, inventory


def numeric_version(value: Any) -> tuple[int, ...]:
    text = str(value)
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", text):
        raise ContractError(f"runtime version is not numeric dotted form: {text!r}")
    return tuple(int(part) for part in text.split("."))


def install_plugin(
    root: Path,
    host: str,
    raw_host_root: str,
    raw_asset: str,
    contract: dict[str, Any],
    allow_downgrade: bool,
) -> None:
    if host not in {"codex", "claude"}:
        raise ContractError("plugin host must be codex or claude")
    host_root_requested = Path(raw_host_root).absolute()
    try:
        host_root = host_root_requested.resolve(strict=True)
    except FileNotFoundError as exc:
        raise ContractError("isolated host root does not exist") from exc
    if host_root_requested != host_root or host_root.is_symlink() or not host_root.is_dir():
        raise ContractError("isolated host root must be a real non-aliased directory")
    sentinel = host_root / ".implementaudit-isolated-host-root"
    if sentinel.is_symlink() or not sentinel.is_file():
        raise ContractError("isolated host root sentinel is missing")

    asset = Path(raw_asset).resolve(strict=True)
    verify_artifact(root, "canonical_plugin", asset, contract, require_clean_source=True)
    with zipfile.ZipFile(asset) as zf:
        incoming_inventory = json.loads(zf.read(INVENTORY_NAME).decode("utf-8"))
        incoming_package = json.loads(zf.read(PACKAGE_NAME).decode("utf-8"))

    standalone = host_root / "skills/implementaudit"
    if standalone.exists() or standalone.is_symlink():
        raise ContractError(
            "ambiguous same-identity plugin and standalone co-install is forbidden"
        )

    plugins_root = host_root / "plugins"
    plugins_root.mkdir(parents=True, exist_ok=True)
    if (
        plugins_root.is_symlink()
        or not plugins_root.is_dir()
        or plugins_root.resolve(strict=True) != plugins_root
    ):
        raise ContractError("isolated plugins transaction root must be a real non-aliased directory")
    target = plugins_root / "implementaudit"
    stage = plugins_root / f".implementaudit-stage-{os.getpid()}"
    backup = plugins_root / f".implementaudit-backup-{os.getpid()}"
    for transient in (stage, backup):
        if transient.exists() or transient.is_symlink():
            raise ContractError(f"stale install transaction path exists: {transient.name}")

    predecessor: tuple[dict[str, Any], dict[str, Any]] | None = None
    if target.exists() or target.is_symlink():
        predecessor = read_installed_inventory(target)
        prior_package, prior_inventory = predecessor
        prior_version = numeric_version(prior_package.get("runtime_version"))
        next_version = numeric_version(incoming_package.get("runtime_version"))
        prior_digest = hashlib.sha256((target / INVENTORY_NAME).read_bytes()).hexdigest()
        incoming_digest = hashlib.sha256(
            (json.dumps(incoming_inventory, indent=2, sort_keys=True) + "\n").encode("utf-8")
        ).hexdigest()
        if prior_digest == incoming_digest:
            print(
                "package-contract: plugin install idempotent "
                f"host={host} target={target} inventory_sha256={prior_digest}"
            )
            return
        if prior_version == next_version:
            raise ContractError(
                "same-version plugin source/package identity differs from the installed predecessor"
            )
        if prior_version > next_version and not allow_downgrade:
            raise ContractError(
                f"unauthorized downgrade rejected: {prior_package.get('runtime_version')} "
                f"-> {incoming_package.get('runtime_version')}"
            )

    fault = os.environ.get("IMPLEMENTAUDIT_INSTALL_FAULT", "")
    if fault not in {"", "before-swap", "during-swap", "remove-staged-member"}:
        raise ContractError(f"unknown install fault injection: {fault}")

    moved_predecessor = False
    installed_new = False
    try:
        stage.mkdir()
        with zipfile.ZipFile(asset) as zf:
            for info in zf.infolist():
                mode = 0o755 if info.filename.startswith("skills/implementaudit/scripts/") else 0o644
                metadata = info.external_attr >> 16
                if stat.S_IFMT(metadata) != stat.S_IFREG or stat.S_IMODE(metadata) != mode:
                    raise ContractError(f"noncanonical archive member mode: {info.filename}")
                Path(zf.extract(info, stage)).chmod(mode)
        read_installed_inventory(stage)
        if fault == "remove-staged-member":
            (stage / "skills/implementaudit/SKILL.md").unlink()
            read_installed_inventory(stage)
        if fault == "before-swap":
            raise ContractError("injected before-swap failure")
        if target.exists():
            target.rename(backup)
            moved_predecessor = True
        if fault == "during-swap":
            raise ContractError("injected during-swap failure")
        stage.rename(target)
        installed_new = True
        package, inventory = read_installed_inventory(target)
        if package != incoming_package or inventory != incoming_inventory:
            raise ContractError("post-swap package/inventory readback mismatch")
    except BaseException:
        if installed_new and target.exists():
            shutil.rmtree(target)
        if moved_predecessor and backup.exists():
            backup.rename(target)
        if stage.exists():
            shutil.rmtree(stage)
        raise
    if backup.exists():
        shutil.rmtree(backup)
    inventory_digest = hashlib.sha256((target / INVENTORY_NAME).read_bytes()).hexdigest()
    print(
        "package-contract: plugin staged-copy install ok "
        f"host={host} target={target} members={len(incoming_inventory['members']) + 1} "
        f"version={incoming_package['runtime_version']} "
        f"source_commit={incoming_inventory['source']['commit']} "
        f"source_tree={incoming_inventory['source']['tree']} "
        f"source_state={incoming_inventory['source']['worktree_state']} "
        f"inventory_sha256={inventory_digest} proof=staged-copy"
    )


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", default=".")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--build", metavar="OUTPUT_DIR")
    actions.add_argument("--write-ordinary-projections", action="store_true")
    actions.add_argument("--materialize-c02-source", metavar="FRESH_CHECKOUT")
    actions.add_argument("--materialize-or-source", metavar="FRESH_CHECKOUT")
    actions.add_argument(
        "--check-budget-size",
        nargs=2,
        metavar=("ROLE", "BYTES"),
    )
    actions.add_argument(
        "--verify-artifact",
        nargs=2,
        metavar=("ROLE", "PATH"),
    )
    actions.add_argument(
        "--install-plugin",
        nargs=3,
        metavar=("HOST", "HOST_ROOT", "ASSET"),
    )
    parser.add_argument("--allow-downgrade", action="store_true")
    parser.add_argument("--require-clean-source", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    root = Path(args.repo_root).resolve()
    try:
        contract = validate_contract(root)
        if args.write_ordinary_projections:
            ordinary_source_projections(root, write=True)
        if args.build:
            paths = build_artifacts(root, Path(args.build).resolve(), contract)
            for path in paths:
                print(f"package-contract: wrote {path}")
        elif args.materialize_c02_source or args.materialize_or_source:
            try:
                destination = args.materialize_c02_source or args.materialize_or_source
                materialize_c02_source(root, Path(destination), prospective_or=bool(args.materialize_or_source))
            except (OSError, subprocess.CalledProcessError) as exc:
                selection = "Prospective OR" if args.materialize_or_source else "C02"
                raise ContractError(f"{selection} source materialization could not be completed") from exc
        elif args.verify_artifact:
            role, raw_path = args.verify_artifact
            verify_artifact(
                root,
                role,
                Path(raw_path).resolve(),
                contract,
                require_clean_source=args.require_clean_source,
            )
        elif args.install_plugin:
            host, host_root, raw_asset = args.install_plugin
            install_plugin(
                root,
                host,
                host_root,
                raw_asset,
                contract,
                args.allow_downgrade,
            )
        elif args.check_budget_size:
            role, raw_size = args.check_budget_size
            if role not in contract["budgets"]:
                raise ContractError(f"unknown artifact budget role: {role}")
            try:
                size = int(raw_size)
            except ValueError as exc:
                raise ContractError(f"artifact byte size is not an integer: {raw_size}") from exc
            enforce_budget_size(contract, role, size)
    except ContractError as exc:
        print(f"package-contract: {exc}", file=sys.stderr)
        return 1
    print("package-contract: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
