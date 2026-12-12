#!/usr/bin/env python3
"""Verify or recover the complete original public edition from this logical edition.

This is byte restoration, not a scientific experiment. Decode any separate
physical storage edition to its complete logical tree before using this tool.
"""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json


def sha(b):
    return hashlib.sha256(b).hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def safe(root, relative):
    part = PurePosixPath(relative)
    if not relative or part.is_absolute() or '..' in part.parts:
        raise ValueError('Unsafe member path')
    path = root / relative
    if path.is_symlink() or not path.is_file():
        raise ValueError('Missing regular member: ' + relative)
    return path


def parent_at(value, pointer):
    parts = pointer.strip('/').split('/')
    for raw in parts[:-1]:
        key = raw.replace('~1', '/').replace('~0', '~')
        value = value[int(key)] if isinstance(value, list) else value[key]
    key = parts[-1].replace('~1', '/').replace('~0', '~')
    return value, int(key) if isinstance(value, list) else key


def recover_member(root, relative, change):
    current = safe(root, relative).read_bytes()
    if change is None:
        return current
    expected = change.get('current_sha256')
    if expected is not None and sha(current) != expected:
        raise ValueError('Changed successor member: ' + relative)
    if change['kind'] == 'original_copy':
        return safe(root, change['stored_original']).read_bytes()
    if change['kind'] == 'json_fields':
        value = json.loads(current)
        if encoded(value) != current:
            raise ValueError('Unexpected JSON serialization: ' + relative)
        for op in reversed(change['operations']):
            parent, key = parent_at(value, op['pointer'])
            if parent[key] != op['after']:
                raise ValueError('Inverse preimage mismatch: ' + relative + op['pointer'])
            parent[key] = op['before']
        return encoded(value)
    if change['kind'] == 'text':
        value = current.decode('utf-8')
        for op in reversed(change['operations']):
            if value.count(op['after']) != op['count']:
                raise ValueError('Inverse text occurrence mismatch: ' + relative)
            if op.get('position') == 'prefix' and not value.startswith(op['after']):
                raise ValueError('Inverse prefix mismatch: ' + relative)
            value = value.replace(op['after'], op['before'])
        return value.encode('utf-8')
    raise ValueError('Unknown inverse operation')


def verify_current(root, expected_manifest=None):
    data = safe(root, 'PUBLIC-MANIFEST.json').read_bytes()
    if expected_manifest is not None and sha(data) != expected_manifest:
        raise ValueError('Logical manifest differs from supplied external identity')
    value = json.loads(data)
    names = [r['path'] for r in value['files']]
    if len(set(names)) != len(names):
        raise ValueError('Duplicate manifest names')
    actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    if actual != set(names) | {'PUBLIC-MANIFEST.json'}:
        raise ValueError('Current logical population differs; restore logical edition first')
    for row in value['files']:
        b = safe(root, row['path']).read_bytes()
        if len(b) != row['bytes'] or sha(b) != row['sha256']:
            raise ValueError('Current manifest mismatch: ' + row['path'])
    return sha(data), len(actual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--expected-manifest-sha256')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--verify-only', action='store_true')
    group.add_argument('--out', type=Path, help='Create the exact original in a new directory outside the logical edition')
    args = parser.parse_args()
    root = args.root.resolve()
    current_manifest, current_count = verify_current(root, args.expected_manifest_sha256)
    plan = json.loads(safe(root, 'publication-history/INVERSE.json').read_bytes())
    original_manifest_bytes = safe(root, plan['original_manifest']['stored_path']).read_bytes()
    if sha(original_manifest_bytes) != plan['original_manifest']['sha256']:
        raise ValueError('Original manifest mismatch')
    original = json.loads(original_manifest_bytes)
    rows = original['files'] + [{
        'path': 'PUBLIC-MANIFEST.json',
        'bytes': len(original_manifest_bytes),
        'sha256': sha(original_manifest_bytes),
    }]
    changes = {r['path']: r for r in plan['changed_original_members']}
    out = args.out.resolve() if args.out else None
    if out is not None:
        if out.exists() or out == root or root in out.parents:
            raise ValueError('Output must be a new directory outside the logical edition')
    # Check every inverse before creating any requested output.
    for row in rows:
        b = recover_member(root, row['path'], changes.get(row['path']))
        if len(b) != row['bytes'] or sha(b) != row['sha256']:
            raise ValueError('Original reconstruction mismatch: ' + row['path'])
    if out is not None:
        out.mkdir(parents=True)
        for row in rows:
            b = recover_member(root, row['path'], changes.get(row['path']))
            target = out / row['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as f:
                f.write(b)
    print(json.dumps({
        'operation': 'EXACT_ORIGINAL_PUBLIC_BYTE_RESTORATION' if out else 'EXACT_ORIGINAL_PUBLIC_INVERSE_VERIFICATION',
        'current_logical_manifest_sha256': current_manifest,
        'current_logical_files': current_count,
        'original_manifest_sha256': sha(original_manifest_bytes),
        'original_files': len(rows),
        'original_bytes': sum(r['bytes'] for r in rows),
        'all_original_rows_match': True,
        'output': str(out) if out else None,
        'scientific_experiments_executed': 0,
    }))


if __name__ == '__main__':
    main()
