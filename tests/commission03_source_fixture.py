"""Exact physical Commission03 fixtures; no Git, network or shipping fallback."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat

COMMIT = "e412a60b59ce3d1ebdece4c59c7fba9d8f0e4490"
MANIFEST = 'test-support/dg18-complementary-test-history/commission03/MANIFEST.json'
MANIFEST_SHA256 = 'cab05dfd6fccd1d623aa050fcaa2c2df27900679ba21fd05dabd3f36a362a0a3'
FILE_LIMIT = 1024 ** 2
POPULATION_LIMIT = 128
TOTAL_LIMIT = 8 * FILE_LIMIT


def _path(name):
    if type(name) is not str:
        raise ValueError("historical fixture member must be a literal repository path")
    path = PurePosixPath(name)
    if (not name or not path.parts or str(path) != name or path.is_absolute() or ".." in path.parts
            or any(mark in name for mark in ("\\", ":", "\0", "\n", "\r"))):
        raise ValueError("historical fixture member must be a literal repository path")
    return name


def _physical(root, name, limit):
    path = Path(root) / _path(name)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= limit:
        raise ValueError("historical fixture must be a bounded ordinary single-link file")
    raw = path.read_bytes()
    if len(raw) != info.st_size:
        raise ValueError("historical fixture byte count changed")
    return raw, stat.S_IMODE(info.st_mode)


def _manifest(root):
    raw, _ = _physical(root, MANIFEST, 128 * 1024)
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError("historical fixture manifest identity differs")
    record = json.loads(raw)
    if record.get('schema') != 'dg18.commission03-test-history.v1' or record.get('source_commit') != COMMIT:
        raise ValueError("historical fixture context differs")
    rows = record['files']
    if not 1 <= len(rows) <= POPULATION_LIMIT or sum(row['bytes'] for row in rows) > TOTAL_LIMIT:
        raise ValueError("historical fixture population exceeds its bound")
    files = {row['logical_path']: row for row in rows}
    if len(files) != len(rows):
        raise ValueError("historical fixture has duplicate logical members")
    return record, files


def read_members(root, names):
    """Receive the requested exact logical population from bound physical fixtures."""
    _, files = _manifest(root)
    names = tuple(sorted({_path(name) for name in names}))
    if not 1 <= len(names) <= POPULATION_LIMIT or any(name not in files for name in names):
        raise ValueError("historical fixture requested population differs")
    result = {}
    for name in names:
        row = files[name]
        raw, observed_mode = _physical(root, row['physical_path'], FILE_LIMIT)
        mode = int(row['mode'], 8)
        if (len(raw), hashlib.sha256(raw).hexdigest()) != (row['bytes'], row['sha256']):
            raise ValueError("historical fixture member identity differs: " + name)
        if os.name != 'nt' and observed_mode != mode:
            raise ValueError("historical fixture member mode differs: " + name)
        result[name] = raw, mode
    return result


def read_group(root, group):
    record, _ = _manifest(root)
    if group not in record['groups']:
        raise ValueError("unknown historical fixture group")
    return read_members(root, record['groups'][group])


def materialize(root, destination, names):
    """Write only the caller's bounded test-owned destination."""
    destination = Path(destination)
    for name, (raw, mode) in read_members(root, names).items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        path.chmod(mode)
    return destination
