#!/usr/bin/env python3
"""Resolve one governed child against an exact IMPLEMENTAUDIT package layout."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath


CHILDREN = ("audit-state", "audit-assess", "audit-implement", "audit-andon")
INVENTORY = "IMPLEMENTAUDIT_INVENTORY.json"
PACKAGE = "IMPLEMENTAUDIT_PACKAGE.json"
# Bounded input reads, not a replacement for the package owner's build budget.
METADATA_LIMIT = 1024 * 1024
PAYLOAD_LIMIT = 32 * 1024 * 1024


def fail(message: str) -> "NoReturn":
    raise SystemExit(f"resolve-internal-skill: {message}")


def physical_directories(path: Path) -> None:
    for parent in path.parents:
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            fail("verified standalone ancestor is not a physical directory")


def file_identity(info: os.stat_result) -> tuple:
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_regular(path: Path, limit: int) -> tuple[bytes, tuple]:
    """Capture one bounded regular file; refuse aliases and read-time drift."""
    physical_directories(path)
    before = path.lstat()
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or getattr(before, "st_file_attributes", 0) & 0x400
            or before.st_size > limit):
        fail(f"standalone member is unsafe or exceeds its read bound: {path.name}")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        # Windows path and descriptor ctime may use different native fields.
        if file_identity(before)[:-1] != file_identity(opened)[:-1]:
            fail(f"standalone member changed before capture: {path.name}")
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    current = path.lstat()
    if (file_identity(opened) != file_identity(after)
            or file_identity(before) != file_identity(current)
            or len(raw) != before.st_size):
        fail(f"standalone member changed during capture: {path.name}")
    return raw, file_identity(current)


def unique_object(pairs: list[tuple]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            fail(f"duplicate standalone metadata key: {key}")
        result[key] = value
    return result


def package_population(root: Path, expected: set[str]) -> dict[str, tuple]:
    """Enumerate only this selected package; never search for another skill."""
    observed = set()
    directories = {}
    allowed_directories = {"."}
    for name in expected:
        allowed_directories.update(parent.as_posix() for parent in PurePosixPath(name).parents)

    def traversal_error(error: OSError) -> None:
        fail("standalone package directory cannot be inspected")

    for directory, names, files in os.walk(root, followlinks=False, onerror=traversal_error):
        parent = Path(directory)
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            fail("standalone package directory is aliased")
        directories[str(parent)] = file_identity(info)
        for name in names:
            child = parent / name
            info = child.lstat()
            if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                fail("standalone package directory is aliased")
            if child.relative_to(root).as_posix() not in allowed_directories:
                fail("standalone package contains an undeclared directory")
        for name in files:
            relative = (parent / name).relative_to(root).as_posix()
            if relative not in expected:
                fail(f"standalone package contains an undeclared member: {relative}")
            observed.add(relative)
    if observed != expected:
        fail("standalone package member population is incomplete")
    return directories


def verify_standalone(governor: Path, expected_digest: str) -> None:
    """Verify a received standalone selection, not provenance or child delivery.

    The caller obtains expected_digest from the independently verified selected
    artifact. Reading the installed inventory to invent that expectation would
    only check self-consistency and is not this selection contract.
    """
    if not re.fullmatch(r"[0-9a-f]{64}", expected_digest):
        fail("expected inventory SHA-256 must be 64 lowercase hexadecimal digits")
    root = governor.parent
    executing = Path(__file__).absolute()
    physical_directories(executing)
    if executing != root / "scripts" / "resolve-internal-skill.py" or executing.is_symlink():
        fail("executing resolver is not in the selected standalone package")
    raw, inventory_identity = read_regular(root / INVENTORY, METADATA_LIMIT)
    if hashlib.sha256(raw).hexdigest() != expected_digest:
        fail("standalone inventory differs from the independently received selection")
    inventory = json.loads(raw, object_pairs_hook=unique_object,
                           parse_constant=lambda value: fail("non-JSON inventory constant"))
    if not isinstance(inventory, dict) or inventory.get("schema") != "implementaudit.package-inventory.v1":
        fail("standalone inventory schema is invalid")
    if inventory.get("artifact_role") != "standalone_compatibility":
        fail("pinned inventory is not a standalone compatibility projection")
    source = inventory.get("source")
    if (not isinstance(source, dict) or set(source) != {"commit", "tree", "worktree_state"}
            or any(not isinstance(source[k], str) or not re.fullmatch(r"[0-9a-f]{40}", source[k])
                   for k in ("commit", "tree"))
            or source["worktree_state"] not in {"clean", "dirty"}):
        fail("standalone source binding is incomplete")
    members = inventory.get("members")
    if not isinstance(members, list) or not members:
        fail("standalone inventory members are missing")
    selected = {}
    total = 0
    for member in members:
        if not isinstance(member, dict) or set(member) != {"path", "bytes", "sha256"}:
            fail("standalone inventory member shape is invalid")
        name = member["path"]
        if (not isinstance(name, str) or not name or "\\" in name or ":" in name or "\x00" in name
                or PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts
                or PurePosixPath(name).as_posix() != name or name in {".", INVENTORY}
                or name in selected):
            fail("standalone inventory path is unsafe or duplicated")
        if (type(member["bytes"]) is not int or not 0 <= member["bytes"] <= PAYLOAD_LIMIT
                or not isinstance(member["sha256"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", member["sha256"])):
            fail("standalone member identity is invalid")
        total += member["bytes"]
        if total > PAYLOAD_LIMIT:
            fail("standalone payload exceeds its bounded reader")
        selected[name] = member
    allowed_roots = {PACKAGE, "SKILL.md", "references", "scripts", "templates", "internal-procedures"}
    expected_children = {f"internal-procedures/{child}.md" for child in CHILDREN}
    if any(PurePosixPath(name).parts[0] not in allowed_roots
           or (name.startswith("internal-procedures/") and name not in expected_children)
           for name in selected):
        fail("standalone inventory contains a foreign layout or child")
    required = {PACKAGE, "SKILL.md", "scripts/resolve-internal-skill.py"}
    required.update(f"internal-procedures/{child}.md" for child in CHILDREN)
    if not required <= set(selected):
        fail("standalone inventory omits a required package member")
    expected_paths = set(selected) | {INVENTORY}
    directories = package_population(root, expected_paths)
    captured = {}
    package_raw = b""
    for name, member in selected.items():
        data, identity = read_regular(root / name, member["bytes"])
        if len(data) != member["bytes"] or hashlib.sha256(data).hexdigest() != member["sha256"]:
            fail(f"standalone member differs from the selected inventory: {name}")
        captured[name] = identity
        if name == PACKAGE:
            package_raw = data
    package = json.loads(package_raw, object_pairs_hook=unique_object,
                         parse_constant=lambda value: fail("non-JSON package constant"))
    if (not isinstance(package, dict) or type(package.get("schema_version")) is not int
            or package["schema_version"] != 1):
        fail("standalone package schema is invalid")
    for field in ("package_name", "runtime_version", "release_family", "public_governor",
                  "required_skills", "internal_skills"):
        if inventory.get(field) != package.get(field):
            fail(f"standalone package/inventory disagree on {field}")
    if (package.get("logical_package") != "IMPLEMENTAUDIT_PLUGIN"
            or package.get("package_name") != "implementaudit"
            or package.get("public_governor") != "implementaudit"
            or package.get("public_entrypoint") != "/implementaudit"
            or package.get("required_skills") != ["implementaudit", *CHILDREN]):
        fail("standalone semantic population is not the canonical five skills")
    if (not isinstance(package.get("runtime_version"), str)
            or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", package["runtime_version"])
            or not isinstance(package.get("release_family"), str) or not package["release_family"]):
        fail("standalone package version identity is invalid")
    policy = [{"name": name, "maintainer_only": name == "audit-implement",
               "directly_invocable": name == "audit-andon"} for name in CHILDREN]
    for child_policy in (package.get("internal_skills"), inventory.get("internal_skills")):
        if (child_policy != policy or any(
                type(row.get("maintainer_only")) is not bool
                or type(row.get("directly_invocable")) is not bool for row in child_policy)):
            fail("standalone child entry policy is not canonical")
    # Re-read identities/population, including the inventory, before returning
    # a path. This is a bounded observation, never a lease over a later load.
    if package_population(root, expected_paths) != directories:
        fail("standalone directory population changed during verification")
    for name, identity in {INVENTORY: inventory_identity, **captured}.items():
        physical_directories(root / name)
        if file_identity((root / name).lstat()) != identity:
            fail(f"standalone member changed after capture: {name}")


def exact_files(directory: Path, suffix: str) -> dict[str, Path]:
    if directory.is_symlink() or not directory.is_dir():
        return {}
    result: dict[str, Path] = {}
    for path in directory.iterdir():
        if path.suffix != suffix:
            continue
        if path.is_symlink():
            fail(f"standalone child entry must not be a symlink: {path.name}")
        if path.is_file():
            result[path.stem] = path
    return result


def canonical_children(governor: Path) -> dict[str, Path]:
    skill_root = governor.parent.parent
    if skill_root.name != "skills":
        return {}
    result: dict[str, Path] = {}
    for name in CHILDREN:
        directory = skill_root / name
        if directory.is_symlink():
            fail(f"canonical child directory must not be a symlink: {name}")
        path = directory / "SKILL.md"
        if path.is_file() and not path.is_symlink():
            result[name] = path
    observed = set()
    for path in skill_root.glob("*/SKILL.md"):
        if path.parent.name == "implementaudit":
            continue
        if path.is_symlink() or path.parent.is_symlink():
            fail(f"canonical child entry must not be a symlink: {path.parent.name}")
        if path.is_file():
            observed.add(path.parent.name)
    if not observed:
        return {}
    if observed != set(CHILDREN):
        fail(
            "canonical child population is not exact: "
            f"expected={list(CHILDREN)} observed={sorted(observed)}"
        )
    return result


def standalone_children(governor: Path) -> dict[str, Path]:
    directory = governor.parent / "internal-procedures"
    observed = exact_files(directory, ".md")
    if not observed and not directory.exists() and not directory.is_symlink():
        return {}
    if set(observed) != set(CHILDREN):
        fail(
            "standalone child population is not exact: "
            f"expected={list(CHILDREN)} observed={sorted(observed)}"
        )
    return observed


def ambiguous_host_peer(governor: Path) -> Path | None:
    skill_dir = governor.parent
    if skill_dir.name != "implementaudit" or skill_dir.parent.name != "skills":
        return None
    parent = skill_dir.parent.parent
    if parent.name == "implementaudit" and parent.parent.name == "plugins":
        host_root = parent.parent.parent
        peer = host_root / "skills" / "implementaudit" / "SKILL.md"
    else:
        host_root = parent
        peer = host_root / "plugins" / "implementaudit" / "skills" / "implementaudit" / "SKILL.md"
    return peer if peer.is_file() or peer.is_symlink() else None


def verify_package_layout(governor: Path, expected_inventory_sha256: str | None = None) -> dict[str, Path]:
    """Verify the complete selected population and precedence without choosing a child."""
    requested = governor.absolute()
    if expected_inventory_sha256 is not None:
        physical_directories(requested)
    if requested.is_symlink() or requested.parent.is_symlink():
        fail("governor and its directory must not be symlinks")
    if requested.parent.parent.name == "skills" and requested.parent.parent.is_symlink():
        fail("package skills directory must not be a symlink")
    try:
        governor = requested.resolve(strict=True)
    except OSError as exc:
        fail(f"governor is missing: {exc}")
    if not governor.is_file() or governor.name != "SKILL.md":
        fail("governor must be a real SKILL.md file")
    aliased = governor.parent.name != "implementaudit"
    if aliased and expected_inventory_sha256 is None:
        fail("governor directory identity is not implementaudit; a complete standalone host alias requires --expected-inventory-sha256 (see references/routing.md)")
    if expected_inventory_sha256 is not None:
        verify_standalone(governor, expected_inventory_sha256)
    peer = ambiguous_host_peer(governor)
    if peer is not None:
        fail(f"ambiguous plugin/standalone precedence: {peer}")

    standalone = standalone_children(governor)
    if expected_inventory_sha256 is not None and not standalone:
        fail("verified selection requires the complete standalone child population")
    if expected_inventory_sha256 is not None:
        # Only exact reserved peers are checked. Hashed siblings, target
        # checkouts and discovery order can never supply a missing child.
        containers = [governor.parent.parent]
        if containers[0].name == "remote-skills" and containers[0].parent.name == "skills":
            containers.append(containers[0].parent)
        for container in containers:
            peers = [container / name for name in ("implementaudit", *CHILDREN)
                     if container / name != governor.parent]
            if any(path.exists() or path.is_symlink() for path in peers):
                fail("ambiguous aliased standalone and canonical skill population")
            if container.name == "skills":
                peer = container.parent / "plugins" / "implementaudit"
                if peer.exists() or peer.is_symlink():
                    fail("ambiguous aliased standalone and canonical plugin precedence")
    if standalone and governor.parent.parent.name == "skills":
        # A standalone host may have unrelated user skills. Reserved child
        # siblings, including incomplete or dangling peers, are competing
        # IMPLEMENTAUDIT populations and cannot silently lose precedence.
        siblings = [governor.parent.parent / name for name in CHILDREN]
        if any(path.exists() or path.is_symlink() for path in siblings):
            fail("ambiguous canonical/standalone child populations")
    selected = standalone if standalone else canonical_children(governor)
    if not selected:
        fail("executing package layout is missing or incomplete")
    return selected


def resolve(governor: Path, child: str, expected_inventory_sha256: str | None = None) -> Path:
    if child not in CHILDREN:
        fail(f"unknown child: {child}")
    selected = verify_package_layout(governor, expected_inventory_sha256)
    path = selected[child].resolve(strict=True)
    if path != selected[child]:
        fail("selected child escaped the exact package-local path")
    print(path)
    return path


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--governor", required=True)
    parser.add_argument("--child", required=True, choices=CHILDREN)
    parser.add_argument("--expected-inventory-sha256", help="independently received selected standalone inventory SHA-256; required for a host-assigned outer directory alias")
    args = parser.parse_args(argv)
    try:
        resolve(Path(args.governor), args.child, args.expected_inventory_sha256)
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        fail(f"selected package cannot be safely inspected: {type(exc).__name__}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
