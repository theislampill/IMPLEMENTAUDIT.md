#!/usr/bin/env bash
set -euo pipefail

fail() {
  printf 'check-installed-payload-self-contained: %s\n' "$*" >&2
  exit 1
}

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
scan_root="$repo_root"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --scan-root)
      [ "$#" -ge 2 ] || fail "--scan-root requires a directory"
      scan_root="$2"
      shift 2
      ;;
    *)
      fail "unknown argument: $1"
      ;;
  esac
done

cd "$scan_root"

if command -v python >/dev/null 2>&1; then
  py_cmd=(python)
elif command -v python3 >/dev/null 2>&1; then
  py_cmd=(python3)
elif command -v py >/dev/null 2>&1; then
  py_cmd=(py -3)
else
  fail "python, python3, or py -3 is required"
fi

"${py_cmd[@]}" - <<'PY'
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath

root = Path.cwd()
skills = root / "skills"
if not skills.is_dir():
    raise SystemExit("skills/ directory is required")

repo_only_pattern = re.compile(
    r"(fixtures/[\w./-]+|tests/[\w./-]+|scripts/check-[\w./-]+|skills/implementaudit/scripts/[\w./-]+)"
)

violations: list[str] = []
route_owner = skills / "implementaudit/references/repo-state-comparison.md"
inventory_owner = skills / "implementaudit/IMPLEMENTAUDIT_INVENTORY.json"


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate JSON key")
        value[key] = item
    return value


def invalid_constant(_value):
    raise ValueError("non-JSON numeric constant")


def inventory_json(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_constant=invalid_constant)


def member_path(member):
    if not isinstance(member, str):
        raise ValueError("member path is not a string")
    relative = PurePosixPath(member)
    if (not member or relative.is_absolute() or relative.as_posix() != member
            or ".." in relative.parts or not relative.parts or chr(92) in member
            or member.strip() != member or any(ord(char) < 32 or ord(char) == 127 for char in member)):
        raise ValueError("unsafe member path")
    return relative


def physical_identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_inventory_member(member):
    relative = member_path(member)
    target, chain = root, []
    parts = ("skills", "implementaudit", *relative.parts)
    for index, part in enumerate(parts):
        target = target / part
        info = target.lstat()
        if (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400
                or (index < len(parts) - 1 and not stat.S_ISDIR(info.st_mode))):
            raise ValueError("member physical ancestor is not an ordinary directory")
        chain.append((target, physical_identity(info)))
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or not target.resolve().is_relative_to((skills / "implementaudit").resolve())):
        raise ValueError("member is not a contained single-link ordinary file")
    with target.open("rb") as stream:
        if physical_identity(os.fstat(stream.fileno())) != chain[-1][1]:
            raise ValueError("member changed before read")
        raw = stream.read()
        if physical_identity(os.fstat(stream.fileno())) != chain[-1][1]:
            raise ValueError("member changed during read")
    if any(physical_identity(path.lstat()) != before for path, before in chain):
        raise ValueError("member physical chain changed during read")
    return raw


def inventory_scan_projection():
    raw = read_inventory_member("IMPLEMENTAUDIT_INVENTORY.json")
    value = inventory_json(raw)
    if (not isinstance(value, dict) or value.get("schema") != "implementaudit.package-inventory.v1"
            or value.get("artifact_role") != "standalone_compatibility"
            or value.get("package_name") != "implementaudit" or value.get("public_governor") != "implementaudit"):
        raise ValueError("foreign inventory identity")
    source = value.get("source")
    if (not isinstance(source, dict) or set(source) != {"commit", "tree", "worktree_state"}
            or any(not isinstance(source[key], str) or not re.fullmatch(r"[0-9a-f]{40}", source[key])
                   for key in ("commit", "tree"))
            or source["worktree_state"] not in {"clean", "dirty"}):
        raise ValueError("invalid inventory source binding")
    members = value.get("members")
    if not isinstance(members, list):
        raise ValueError("inventory members are not a list")
    seen, exempt, package_raw = set(), set(), None
    for row in members:
        if (not isinstance(row, dict) or set(row) != {"path", "bytes", "sha256"}
                or type(row["bytes"]) is not int or row["bytes"] < 0
                or not isinstance(row["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", row["sha256"])):
            raise ValueError("invalid inventory member shape")
        member = row["path"]
        relative = member_path(member)
        if member in seen or member == "IMPLEMENTAUDIT_INVENTORY.json":
            raise ValueError("duplicate or self-referential inventory member")
        if (relative.parts[0] not in {"scripts", "references", "templates", "internal-procedures"}
                and member not in {"SKILL.md", "IMPLEMENTAUDIT_PACKAGE.json"}):
            raise ValueError("foreign standalone member path")
        seen.add(member)
        data = read_inventory_member(member)
        if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError("inventory member identity mismatch")
        if member == "IMPLEMENTAUDIT_PACKAGE.json":
            package_raw = data
        if re.fullmatch(r"scripts/check-[\w./-]+", member):
            exempt.add(member)
    if [row["path"] for row in members] != sorted(seen):
        raise ValueError("inventory members are not in canonical order")
    observed = {path.relative_to(skills / "implementaudit").as_posix()
                for path in (skills / "implementaudit").rglob("*") if path.is_file() or path.is_symlink()}
    if observed != seen | {"IMPLEMENTAUDIT_INVENTORY.json"}:
        raise ValueError("inventory member population mismatch")
    if package_raw is None:
        raise ValueError("embedded package identity is missing")
    package = inventory_json(package_raw)
    fields = ("package_name", "runtime_version", "release_family", "public_governor",
              "required_skills", "internal_skills")
    if (not isinstance(package, dict) or any(field not in value or field not in package
            or value[field] != package[field] for field in fields)
            or package.get("inventory_contract", {}).get("format") != "implementaudit.package-inventory.v1"):
        raise ValueError("inventory and embedded package identity disagree")

    # Locate exact JSON value spans. Other fields, repeated strings and bytes
    # on the same line retain the original lexical scan and line numbers.
    text, spans, decoder = raw.decode("utf-8"), [], json.JSONDecoder()

    def whitespace(index):
        while index < len(text) and text[index] in " \t\r\n":
            index += 1
        return index

    def visit(index, pointer):
        index = whitespace(index)
        if text[index] == "{":
            index = whitespace(index + 1)
            while text[index] != "}":
                key, index = decoder.raw_decode(text, index)
                index = visit(whitespace(index) + 1, (*pointer, key))
                index = whitespace(index)
                if text[index] == "}":
                    break
                index = whitespace(index + 1)
            return index + 1
        if text[index] == "[":
            index, number = whitespace(index + 1), 0
            while text[index] != "]":
                index = whitespace(visit(index, (*pointer, number)))
                number += 1
                if text[index] == "]":
                    break
                index = whitespace(index + 1)
            return index + 1
        item, end = decoder.raw_decode(text, index)
        if (len(pointer) == 3 and pointer[0] == "members" and type(pointer[1]) is int
                and pointer[2] == "path" and isinstance(item, str) and item in exempt):
            spans.append((index, end))
        return end

    if whitespace(visit(0, ())) != len(text) or len(spans) != len(exempt):
        raise ValueError("inventory path-token selection disagrees")
    projected, cursor = [], 0
    for start, end in spans:
        projected.extend((text[cursor:start], " " * (end - start)))
        cursor = end
    projected.append(text[cursor:])
    return raw, "".join(projected)


inventory_projection = None
if inventory_owner.exists() or inventory_owner.is_symlink():
    try:
        inventory_projection = inventory_scan_projection()
    except (OSError, ValueError, TypeError, AttributeError, RecursionError) as error:
        violations.append(f"{inventory_owner.as_posix()}: invalid packaged inventory: {error}")

for path in sorted(skills.rglob("*")):
    if not path.is_file():
        continue
    try:
        if path == inventory_owner and inventory_projection is not None:
            if read_inventory_member("IMPLEMENTAUDIT_INVENTORY.json") != inventory_projection[0]:
                violations.append(f"{path.as_posix()}: invalid packaged inventory: changed before scan")
                continue
            lines = inventory_projection[1].splitlines()
        else:
            lines = path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        continue
    except (OSError, ValueError) as error:
        if path != inventory_owner:
            raise
        violations.append(f"{path.as_posix()}: invalid packaged inventory: {error}")
        continue
    for lineno, line in enumerate(lines, 1):
        if path == route_owner and line.startswith("helper-route: "):
            # A declared full member identity is metadata, not a repo command.
            # Exempt only this first field, after validating its exact governed
            # path. Every other field retains the original reference scan.
            fields = line.split("|")
            member = fields[0].removeprefix("helper-route: ")
            relative = PurePosixPath(member)
            valid = (len(fields) == 7 and fields[1] in {"A", "R", "O", "S", "I"}
                     and all(field.strip() for field in fields)
                     and member.startswith("scripts/") and len(relative.parts) > 1
                     and chr(92) not in member and relative.as_posix() == member
                     and ".." not in relative.parts and member.strip() == member)
            if not valid:
                violations.append(f"{path.as_posix()}:{lineno}: invalid packaged helper declaration: {member}")
                continue
            target = root
            try:
                for part in ("skills", "implementaudit", *relative.parts):
                    target = target / part
                    info = target.lstat()
                    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                        valid = False
                valid = (valid and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                         and target.resolve().is_relative_to((skills / "implementaudit").resolve()))
            except (OSError, ValueError):
                valid = False
            if not valid:
                violations.append(f"{path.as_posix()}:{lineno}: invalid packaged helper declaration: {member}")
                continue
            line = line[len(fields[0]):]
        normalized_line = line.replace("\\", "/")
        if not repo_only_pattern.search(normalized_line):
            continue
        lower = line.lower()
        if "skills/implementaudit/scripts/" in normalized_line:
            if "source repo" not in lower:
                violations.append(
                    f"{path.as_posix()}:{lineno}: repo-only path reference "
                    f"without 'source repo' label: {line.strip()[:120]}"
                )
            if "installed payload" in lower:
                violations.append(
                    f"{path.as_posix()}:{lineno}: installed payload must not "
                    f"use source repo skills/scripts path: {line.strip()[:120]}"
                )
            continue
        if "source repo" not in lower and "repo-side" not in lower:
            violations.append(
                f"{path.as_posix()}:{lineno}: repo-only path reference "
                f"without 'source repo' label: {line.strip()[:120]}"
            )

if violations:
    sys.stderr.write("\n".join(violations) + "\n")
    raise SystemExit(1)

sys.stdout.write("check-installed-payload-self-contained: ok\n")
PY
