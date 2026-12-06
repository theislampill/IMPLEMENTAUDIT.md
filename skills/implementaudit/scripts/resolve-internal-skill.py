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


def read_regular(path: Path, limit: int, *, strict_identity: bool = False) -> tuple[bytes, tuple]:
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
        if (file_identity(before)[:-1] != file_identity(opened)[:-1]
                or (strict_identity and file_identity(before) != file_identity(opened))):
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


def _capture_standalone(governor: Path, expected_digest: str | None, *, delivery: bool = False):
    """Verify a received standalone selection, not provenance or child delivery.

    The caller obtains expected_digest from the independently verified selected
    artifact. Reading the installed inventory to invent that expectation would
    only check self-consistency and is not this selection contract.
    """
    if expected_digest is not None and not re.fullmatch(r"[0-9a-f]{64}", expected_digest):
        fail("expected inventory SHA-256 must be 64 lowercase hexadecimal digits")
    root = governor.parent
    executing = Path(__file__).absolute()
    physical_directories(executing)
    if executing != root / "scripts" / "resolve-internal-skill.py" or executing.is_symlink():
        fail("executing resolver is not in the selected standalone package")
    raw, inventory_identity = read_regular(root / INVENTORY, METADATA_LIMIT, strict_identity=delivery)
    if expected_digest is not None and hashlib.sha256(raw).hexdigest() != expected_digest:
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
        data, identity = read_regular(root / name, member["bytes"], strict_identity=delivery)
        if len(data) != member["bytes"] or hashlib.sha256(data).hexdigest() != member["sha256"]:
            fail(f"standalone member differs from the selected inventory: {name}")
        captured[name] = (data, identity)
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
    if delivery:
        _delivery_identity(package, inventory, captured)
    # Re-read identities/population, including the inventory, before returning
    # a path. This is a bounded observation, never a lease over a later load.
    if package_population(root, expected_paths) != directories:
        fail("standalone directory population changed during verification")
    for name, (_, identity) in {INVENTORY: (raw, inventory_identity), **captured}.items():
        physical_directories(root / name)
        if file_identity((root / name).lstat()) != identity:
            fail(f"standalone member changed after capture: {name}")

    return {INVENTORY: (raw, inventory_identity), **captured}, directories, expected_paths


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


def _prepare_layout(governor: Path, expected_inventory_sha256: str | None = None) -> Path:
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
    return governor


def _select_layout(governor: Path, expected_inventory_sha256: str | None = None) -> dict[str, Path]:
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



def verify_standalone(governor: Path, expected_digest: str) -> None:
    if not isinstance(expected_digest, str):
        fail("expected inventory SHA-256 must be 64 lowercase hexadecimal digits")
    _capture_standalone(governor, expected_digest)


def verify_package_layout(governor: Path, expected_inventory_sha256: str | None = None) -> dict[str, Path]:
    """Preserve the public mapping/CLI contract; selection grants no delivery."""
    governor = _prepare_layout(governor, expected_inventory_sha256)
    if expected_inventory_sha256 is not None:
        verify_standalone(governor, expected_inventory_sha256)
    return _select_layout(governor, expected_inventory_sha256)


def _frontmatter_identity(raw: bytes, label: str) -> tuple[str, str]:
    text = raw.decode("utf-8", "strict")
    frontmatter = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
    if frontmatter is None:
        fail(f"{label} has no exact YAML frontmatter")
    name = re.search(r'^name:\s*([^\s"]+)\s*$', frontmatter.group(1), re.MULTILINE)
    version = re.search(r'^\s+version:\s*"([^"]+)"\s*$', frontmatter.group(1), re.MULTILINE)
    if name is None or version is None:
        fail(f"{label} frontmatter has no exact name/version identity")
    return name.group(1), version.group(1)


def _delivery_identity(package, inventory, captured):
    """Additional R0033 delivery predicates over this owner's captured bytes."""
    package_keys = {"schema_version", "logical_package", "package_name", "description", "publisher",
        "marketplace", "runtime_version", "release_family", "public_governor", "public_entrypoint",
        "required_skills", "internal_skills", "shared_resource_roots", "host_manifests",
        "generated_projections", "inventory_contract", "budgets", "budget_revision",
        "budget_history", "generic_activegraph_dependency"}
    inventory_keys = {"schema", "artifact_role", "package_name", "runtime_version", "release_family",
        "public_governor", "required_skills", "internal_skills", "source", "members"}
    if set(package) != package_keys or set(inventory) != inventory_keys:
        fail("standalone package/inventory schema or role is not exact")
    if (package["generated_projections"] != {
            "canonical_plugin": {"artifact": "IMPLEMENTAUDIT.plugin.zip", "layout": "plugin-root"},
            "standalone_compatibility": {"artifact": "IMPLEMENTAUDIT.skill", "layout": "flattened-skill"}}
            or package["inventory_contract"] != {"format": "implementaudit.package-inventory.v1",
                "sort": "utf8-posix-path", "fields": ["path", "bytes", "sha256"],
                "source_binding": ["commit", "tree", "worktree_state"]}):
        fail("standalone package projection/inventory identity contract differs")
    governor_name, version = _frontmatter_identity(captured["SKILL.md"][0], "governor")
    if governor_name != "implementaudit" or package["runtime_version"] != version or package["release_family"] != "v" + version + ".0":
        fail("standalone package/child identity disagrees with the executing governor")
    folded = set()
    for row in inventory["members"]:
        name = row["path"]
        if name.casefold() in folded or any(ord(c) < 32 for c in name) or any(p in {"", ".", ".."} for p in name.split("/")):
            fail("standalone inventory member path/bytes/digest is not exact")
        folded.add(name.casefold())
    for name in CHILDREN:
        child = captured[f"internal-procedures/{name}.md"][0]
        child.decode("utf-8", "strict")
        if child.startswith((b"---\n", b"---\r\n")):
            fail("standalone procedure retains discoverable YAML frontmatter")


def _delivery_namespace(governor: Path, pin):
    selected = _select_layout(governor, pin)
    if all(path.parent == governor.parent / "internal-procedures" for path in selected.values()):
        if any((governor.parent / name).exists() or (governor.parent / name).is_symlink()
               for name in ("skills", "hooks", ".codex-plugin", ".claude-plugin")):
            fail("standalone delivery contains canonical discovery or hook topology")
        if any((governor.parent.parent / name / "SKILL.md").exists()
               or (governor.parent.parent / name / "SKILL.md").is_symlink() for name in CHILDREN):
            fail("standalone delivery has an ambiguous canonical child peer")
        directory = governor.parent / "internal-procedures"
        physical_directories(directory / "audit-state.md")
        if set(path.name for path in directory.iterdir()) != {name + ".md" for name in CHILDREN}:
            fail("standalone delivery procedure population is not exact")
    return tuple((name, str(selected[name].absolute())) for name in CHILDREN)


def capture_package_layout(governor: Path, expected_inventory_sha256=None, selected_child=None):
    """Capture exact selected material. No authority, currentness, or lease."""
    if selected_child is not None and selected_child not in CHILDREN:
        fail("governed child route is outside the closed population")
    governor = _prepare_layout(governor, expected_inventory_sha256)
    root = governor.parent
    material, directories, expected_paths = {}, {}, set()
    if expected_inventory_sha256 is not None:
        material, directories, expected_paths = _capture_standalone(governor, expected_inventory_sha256, delivery=True)
    namespace = _delivery_namespace(governor, expected_inventory_sha256)
    standalone = all(Path(path).parent == root / "internal-procedures" for _, path in namespace)
    if standalone and expected_inventory_sha256 is None:
        # Existing unaliased compatibility observation, not an invented
        # independent inventory expectation or installed-selection proof.
        material, directories, expected_paths = _capture_standalone(governor, None, delivery=True)
    paths = {str(root / name): capture for name, capture in material.items()}
    for path in (governor, root / "scripts/resolve-internal-skill.py"):
        if str(path) not in paths:
            paths[str(path)] = read_regular(path, PAYLOAD_LIMIT, strict_identity=True)
    governor_name, version = _frontmatter_identity(paths[str(governor)][0], "governor")
    if governor_name != "implementaudit":
        fail("executing governor identity is not implementaudit")
    child_path, child_raw = None, None
    if selected_child is not None:
        child_path = dict(namespace)[selected_child]
        if child_path not in paths:
            paths[child_path] = read_regular(Path(child_path), PAYLOAD_LIMIT, strict_identity=True)
        child_raw = paths[child_path][0]
        if not standalone and _frontmatter_identity(child_raw, "governed child") != (selected_child, version):
            fail("resolved child frontmatter identity/version disagrees with the executing governor")
    names = ("SKILL.md", "scripts/resolve-internal-skill.py", *((PACKAGE, INVENTORY) if standalone else ()))
    identities = tuple((Path(name).name, "sha256:" + hashlib.sha256(paths[str(root/name)][0]).hexdigest()) for name in names)
    return (str(governor), expected_inventory_sha256, selected_child, child_path, child_raw,
            tuple((path, data, identity) for path,(data,identity) in sorted(paths.items())), identities,
            namespace, tuple(sorted(directories.items())), tuple(sorted(expected_paths)), standalone)


def close_package_capture(capture):
    """Close the original immutable capture; a fresh subject cannot replace it."""
    governor, pin, child, child_path, child_raw, material, identities, namespace, directories, expected_paths, standalone = capture
    governor = _prepare_layout(Path(governor), pin)
    if _delivery_namespace(governor, pin) != namespace:
        fail("child delivery namespace selected a different role or path")
    for path, raw, identity in material:
        if read_regular(Path(path), len(raw), strict_identity=True) != (raw, identity):
            fail("child delivery identity input changed before delivery")
    if standalone and package_population(governor.parent, set(expected_paths)) != dict(directories):
        fail("standalone directory population changed during verification")
    if _delivery_namespace(governor, pin) != namespace:
        fail("standalone delivery namespace changed before delivery")


def capture_wire(capture):
    """Bounded internal stdout representation; public CLI remains one path."""
    import base64
    governor,pin,child,path,raw,material,identities,namespace,directories,expected,standalone=capture
    return {"schema":"implementaudit.resolver-capture.v1", "governor":governor,"pin":pin,"child":child,"path":path,
        "raw":None if raw is None else base64.b64encode(raw).decode("ascii"),
        "material":[[p,base64.b64encode(data).decode("ascii"),list(identity)] for p,data,identity in material],
        "identities":list(identities),"namespace":list(namespace),"directories":list(directories),
        "expected_paths":list(expected),"standalone":standalone}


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
