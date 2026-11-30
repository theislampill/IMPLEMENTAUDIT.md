"""Authenticate omitted DG16 fixture files without restoring them to a checkout."""

from functools import lru_cache
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from types import MappingProxyType


BASE = "a0c3542409e393461b164c90198c38b17c1c6a62"
DONOR = "3dff0b36dde110c9922f41d5186ce90af22e5cd7"
HISTORY = ":(top,glob)test-support/*-history/**"
FILE_LIMIT = 1024**2
ARCHIVE_LIMIT = 8 * FILE_LIMIT


def _history_path(name):
    path = PurePosixPath(name)
    return (
        str(path) == name and len(path.parts) >= 3
        and path.parts[0] == "test-support" and path.parts[1].endswith("-history")
        and ".." not in path.parts and not any(mark in name for mark in ("\\", ":", "\0"))
    )


def _git(root, *args):
    try:
        return subprocess.run(
            ["git", "--no-replace-objects", "-C", str(root), *args],
            env={**os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1",
                 "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull},
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20, check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError(
            f"retained fixture requires local Git objects for {BASE} and {DONOR}"
        ) from error


def _entry(root, name):
    row = _git(root, "--literal-pathspecs", "ls-tree", "--full-tree", "-lz", DONOR, "--", name)
    match = re.fullmatch(rb"(100644|100755) blob ([a-f0-9]{40}) +([0-9]{1,8})\t([^\0]+)\0", row)
    if match is None or match[4] != name.encode("utf-8"):
        raise ValueError(f"retained fixture is not an exact regular Git tree member: {name}")
    return int(match[1][-3:], 8), match[2].decode("ascii"), int(match[3])


@lru_cache(maxsize=1)
def _archive(root):
    paths = _git(root, "diff-tree", "--no-commit-id", "--no-renames", "-r",
                 "--diff-filter=A", "--name-only", "-z", BASE, DONOR, "--", HISTORY).split(b"\0")
    if paths[-1] or not 1 <= len(paths) - 1 <= 64:
        raise ValueError("retained fixture path population differs from its archive bound")
    files = {}
    size = 0
    for path in paths[:-1]:
        name = path.decode("utf-8")
        if not _history_path(name) or name in files:
            raise ValueError(f"unexpected retained fixture path: {name}")
        mode, oid, byte_count = _entry(root, name)
        size += byte_count
        if not 0 < byte_count <= FILE_LIMIT or size > ARCHIVE_LIMIT:
            raise ValueError(f"retained fixture byte bound exceeded: {name}")
        raw = _git(root, "cat-file", "blob", oid)
        header = f"blob {len(raw)}\0".encode("ascii")
        if len(raw) != byte_count or hashlib.sha1(header + raw).hexdigest() != oid:
            raise ValueError(f"retained fixture does not match exact Git blob: {name}")
        files[name] = raw, mode
    return MappingProxyType(files)


def prime_omitted_history(root):
    """Open only fixed donor objects before tests install a subprocess fence."""
    root = Path(root).resolve()
    if (root / ".git").exists():
        _archive(root)


def read_omitted_history(root, name, expected_sha256=None):
    """Read a donor addition by exact path, with optional original selector pin."""
    root = Path(root).resolve()
    if not _history_path(name) or not (root / ".git").exists():
        raise FileNotFoundError(root / name)
    raw_mode = _archive(root).get(name)
    if raw_mode is None:
        raise FileNotFoundError(root / name)
    raw, mode = raw_mode
    if expected_sha256 is not None and hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError(f"selected retained fixture digest differs: {name}")
    return raw, mode
