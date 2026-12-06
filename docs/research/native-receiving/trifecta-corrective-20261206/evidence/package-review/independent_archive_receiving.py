#!/usr/bin/env python3
"""Read-only census of the coordinator's exact two archives; no producer import."""
import hashlib
import json
import os
import posixpath
import re
import stat
import subprocess
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

BASE = Path('/workspace/scratch/28f6f8f7c32b')
REPO = BASE / 'IMPLEMENTAUDIT.md'
OUT = BASE / 'evidence/package-review'
ARTIFACTS = BASE / 'evidence/focused-package/artifacts'
COMMIT = '39ce32cf715c2d4efee484d595a1e8fd58399bfb'
TREE = 'aa237b088433c4a2aaa0feaaa0c7a0789cff558e'
METADATA = ('package/implementaudit-package.json', '.codex-plugin/plugin.json',
            '.claude-plugin/plugin.json', '.claude-plugin/marketplace.json')
CHILDREN = ('audit-state', 'audit-assess', 'audit-implement', 'audit-andon')
TEXT_SUFFIXES = {'.md', '.txt', '.sh', '.json', '.yaml', '.yml'}
INVENTORY = 'IMPLEMENTAUDIT_INVENTORY.json'
PACKAGE = 'IMPLEMENTAUDIT_PACKAGE.json'
EXPECTED_ASSETS = {
    'canonical_plugin': ('IMPLEMENTAUDIT.plugin.zip', 600003,
        'c3e0c56075243aa85129a4498f7c2055d4313476e645d21d22e2969da3b7430d'),
    'standalone_compatibility': ('IMPLEMENTAUDIT.skill', 595417,
        '1e64a0f69d1e8cc822d003c0d18a85da82c78d1d6e4b6b2cd68030f5cb96b665'),
}
FAILURES = []


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(condition, label):
    if not condition:
        FAILURES.append(label)


def git(*args):
    return subprocess.check_output(['git', '--no-optional-locks', *args], cwd=REPO)


def file_row(path):
    data = path.read_bytes()
    return {'path': str(path), 'bytes': len(data), 'sha256': sha(data)}


def source_snapshot():
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute():
        index = REPO / index
    refs = git('for-each-ref', '--format=%(refname) %(objectname)')
    return {
        'commit': git('rev-parse', 'HEAD').decode().strip(),
        'tree': git('rev-parse', 'HEAD^{tree}').decode().strip(),
        'branch': git('symbolic-ref', '-q', 'HEAD').decode().strip(),
        'status_porcelain_all': git('status', '--porcelain=v1', '--untracked-files=all').decode(),
        'index_sha256': sha(index.read_bytes()),
        'refs_sha256': sha(refs),
        'ref_count': len(refs.splitlines()),
    }


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def normalized(path, data):
    return data.replace(b'\r\n', b'\n') if Path(path).suffix.lower() in TEXT_SUFFIXES else data


def project_child(data):
    # Independently apply the declared projection: remove the first YAML block,
    # then relocate shared owner references while retaining the entire body.
    text = data.decode('utf-8')
    lines = text.splitlines(keepends=True)
    if not lines or lines[0] != '---\n':
        raise ValueError('child lacks the initial YAML boundary')
    closing = next(i for i in range(1, len(lines)) if lines[i] == '---\n')
    body = ''.join(lines[closing + 1:]).lstrip('\n')
    return re.sub(r'\.\.[\\/]+implementaudit[\\/]+((?:references|scripts|templates)[\\/]+[^`\r\n]+)',
                  lambda m: '../' + m.group(1).replace('\\', '/'), body).encode('utf-8')


def receive_wrapper_evidence():
    manifest_path = BASE / 'evidence/metadata-wrapper-review/WRAPPER-REVIEW-MANIFEST.json'
    manifest = json.loads(manifest_path.read_text())
    rows = manifest['source'] + manifest['evidence'] + manifest['previous_frozen_report_and_manifest']
    rows += [manifest['received_author_log']]
    verified = []
    for row in rows:
        observed = file_row(BASE / row['path'])
        check((observed['bytes'], observed['sha256']) == (row['bytes'], row['sha256']),
              'wrapper receipt binding: ' + row['path'])
        verified.append(observed)
    evidence = json.loads((BASE / 'evidence/metadata-wrapper-review/wrapper-results.json').read_text())
    observations = evidence['observations']
    old = [r for r in observations if r['wrapper'] == 'old']
    current = [r for r in observations if r['wrapper'] == 'candidate']
    check(len(old) == 16 and len(current) == 60, 'wrapper received observation counts')
    check(all(r['source_before'] == r['source_after'] for r in observations),
          'wrapper all received source/index comparisons')
    reasons = {'symlink': 'must not be a symlink', 'ignored': 'untracked',
               'untracked': 'untracked', 'directory': 'missing or non-regular',
               'fifo': 'missing or non-regular'}
    for row in current:
        outcome = row['outcome']
        label = '/'.join((row['metadata_path'], row['kind'], row['route']))
        check(outcome['exit'] != 0 and not outcome['timeout'], 'wrapper prompt refusal ' + label)
        check(row['before'] == row['after'], 'wrapper unchanged output snapshots ' + label)
        check(row['metadata_path'] in outcome['stderr'] and
              reasons[row['kind']] in outcome['stderr'], 'wrapper attributed refusal ' + label)
        check('scripts/package-contract.py --build' in outcome['stderr'], 'wrapper guarded call ' + label)
        check('+ bash scripts/check-package-contract.sh' not in outcome['stderr'] and
              '+ bash scripts/write-release-checksums.sh' not in outcome['stderr'],
              'wrapper excluded later/preflight calls ' + label)
    return {
        'scope': 'Receipt validation of another independent reviewer\'s retained probes; no rerun',
        'manifest': file_row(manifest_path), 'bound_files': verified,
        'old_observation_count': len(old), 'successor_refusal_count': len(current),
        'successor_kinds': dict(Counter(r['kind'] for r in current)),
        'successor_routes': dict(Counter(r['route'] for r in current)),
        'all_76_source_and_index_receipts_equal': all(r['source_before'] == r['source_after'] for r in observations),
        'all_60_successor_output_snapshots_equal': all(r['before'] == r['after'] for r in current),
        'old_timeouts': sum(r['outcome']['timeout'] for r in old),
    }


def main():
    report = {'scope': 'Independent exact-artifact read-only census; no build or acceptance',
              'started_utc': datetime.now(timezone.utc).isoformat(), 'failures': FAILURES}
    try:
        report['source_before'] = source_snapshot()
        save('SOURCE-BEFORE.json', report['source_before'])
        check(report['source_before']['commit'] == COMMIT, 'source commit')
        check(report['source_before']['tree'] == TREE, 'source tree')
        check(report['source_before']['status_porcelain_all'] == '', 'clean source')
        # Derive source population from immutable Git tree, then compare actual bytes.
        tree_entries = {}
        for raw in git('ls-tree', '-r', '-z', COMMIT).split(b'\0'):
            if not raw:
                continue
            metadata, pathname = raw.split(b'\t', 1)
            mode, kind, oid = metadata.decode().split()
            tree_entries[pathname.decode()] = (mode, kind, oid)
        governor = sorted(p for p in tree_entries if p.startswith('skills/implementaudit/'))
        selected = sorted(set(governor) | set(METADATA) | {f'skills/{n}/SKILL.md' for n in CHILDREN})
        request = ''.join(tree_entries[p][2] + '\n' for p in selected).encode()
        stream = subprocess.check_output(['git', '--no-optional-locks', 'cat-file', '--batch'],
                                         cwd=REPO, input=request)
        committed, cursor = {}, 0
        source_rows = []
        for pathname in selected:
            end = stream.index(b'\n', cursor)
            oid, kind, size = stream[cursor:end].decode().split()
            size = int(size)
            data = stream[end + 1:end + 1 + size]
            cursor = end + 1 + size + 1
            mode, tree_kind, tree_oid = tree_entries[pathname]
            check(kind == tree_kind == 'blob' and oid == tree_oid, 'Git object type ' + pathname)
            check(mode in ('100644', '100755'), 'Git regular mode ' + pathname)
            path = REPO / pathname
            path_stat = path.lstat()
            check(stat.S_ISREG(path_stat.st_mode), 'live regular nonlink ' + pathname)
            check(path.read_bytes() == data, 'live/committed bytes ' + pathname)
            committed[pathname] = normalized(pathname, data)
            source_rows.append({'path': pathname, 'git_blob': oid, 'git_mode': mode,
                                'bytes': len(data), 'sha256': sha(data),
                                'projected_sha256': sha(committed[pathname]),
                                'live_regular_nonlink': stat.S_ISREG(path_stat.st_mode)})
        check(cursor == len(stream), 'complete Git batch consumption')
        live_governor = []
        for directory, dirs, files in os.walk(REPO / 'skills/implementaudit', followlinks=False):
            for name in dirs:
                check(not (Path(directory) / name).is_symlink(), 'governor linked directory')
            for name in files:
                live_governor.append((Path(directory) / name).relative_to(REPO).as_posix())
        check(sorted(live_governor) == governor, 'live governor exact tracked population')
        report['source_members'] = source_rows
        report['source_counts'] = {'governor': len(governor), 'metadata': len(METADATA),
                                   'internal_child_sources': len(CHILDREN), 'total': len(selected)}
        report['required_metadata_admission'] = [r for r in source_rows if r['path'] in METADATA]
        contract = json.loads(committed[METADATA[0]])
        check(contract['required_skills'] == ['implementaudit', *CHILDREN], 'five skill contract')
        check(contract['budget_revision']['revision'] == 6, 'budget revision 6')
        budget_approval = REPO / contract['budget_revision']['owner_approval']['path']
        check(sha(budget_approval.read_bytes()) == contract['budget_revision']['owner_approval']['sha256'],
              'budget approval binding')
        report['budget_approval'] = file_row(budget_approval)
        report['wrapper_evidence_received'] = receive_wrapper_evidence()
        report['build_receipt'] = file_row(BASE / 'evidence/focused-package/BUILD-RECEIPT.json')
        report['build_log'] = file_row(BASE / 'evidence/focused-package/build.log')
        report['artifacts'] = []
        checksum_lines = []
        for role, (filename, frozen_size, frozen_hash) in EXPECTED_ASSETS.items():
            archive = ARTIFACTS / filename
            check(stat.S_ISREG(archive.lstat().st_mode), 'artifact regular nonlink ' + role)
            asset_row = file_row(archive)
            check(asset_row['bytes'] == frozen_size and asset_row['sha256'] == frozen_hash,
                  'coordinator artifact binding ' + role)
            checksum_lines.append(f"sha256  {asset_row['sha256']}  {filename}\n")
            expected = {PACKAGE: (committed[METADATA[0]], 0o644, METADATA[0])}
            if role == 'canonical_plugin':
                for pathname in METADATA[1:]:
                    expected[pathname] = (committed[pathname], 0o644, pathname)
            for pathname in governor:
                relative = pathname.removeprefix('skills/implementaudit/')
                member = pathname if role == 'canonical_plugin' else relative
                expected[member] = (committed[pathname], 0o755 if relative.startswith('scripts/') else 0o644,
                                    pathname)
            for child in CHILDREN:
                pathname = f'skills/{child}/SKILL.md'
                if role == 'canonical_plugin':
                    expected[pathname] = (committed[pathname], 0o644, pathname)
                else:
                    expected[f'internal-procedures/{child}.md'] = (project_child(committed[pathname]),
                                                                 0o644, pathname + ' [projection]')
            inventory_fields = ('package_name', 'runtime_version', 'release_family',
                                'public_governor', 'required_skills', 'internal_skills')
            expected_inventory = {field: contract[field] for field in inventory_fields}
            expected_inventory.update({
                'schema': 'implementaudit.package-inventory.v1', 'artifact_role': role,
                'source': {'commit': COMMIT, 'tree': TREE, 'worktree_state': 'clean'},
                'members': [{'path': name, 'bytes': len(data), 'sha256': sha(data)}
                            for name, (data, _, _) in sorted(expected.items())],
            })
            expected_inventory_bytes = (json.dumps(expected_inventory, indent=2, sort_keys=True) + '\n').encode()
            expected[INVENTORY] = (expected_inventory_bytes, 0o644, '[generated inventory]')
            member_rows = []
            with zipfile.ZipFile(archive) as z:
                infos = z.infolist()
                names = [i.filename for i in infos]
                check(names == sorted(set(names)), 'sorted unique members ' + role)
                check(names == sorted(expected), 'complete source-derived population ' + role)
                check(not z.comment, 'no archive comment ' + role)
                for info in infos:
                    name = info.filename
                    path = PurePosixPath(name)
                    check(not path.is_absolute() and '..' not in path.parts and '\\' not in name and
                          str(path) == name and not info.is_dir(), 'safe regular-member path ' + name)
                    metadata = info.external_attr >> 16
                    check(stat.S_ISREG(metadata), 'ZIP regular member ' + name)
                    check(info.create_system == 3 and info.compress_type == zipfile.ZIP_DEFLATED and
                          info.create_version == 20 and info.extract_version == 20 and
                          not info.extra and not info.comment and info.internal_attr == 0,
                          'canonical ZIP metadata ' + name)
                    data = z.read(info)  # Reads every actual member and validates its ZIP CRC.
                    mode = stat.S_IMODE(metadata)
                    parity = name in expected and data == expected[name][0]
                    check(parity, 'complete projected-source byte parity ' + name)
                    check(name in expected and mode == expected[name][1], 'canonical mode ' + name)
                    check(not name.endswith('.sh') or b'\r\n' not in data, 'shell LF ' + name)
                    if name.startswith('internal-procedures/'):
                        check(not data.startswith(b'---\n'), 'nondiscoverable procedure ' + name)
                        check(not re.search(rb'\.\.[\\/]+implementaudit[\\/]+', data),
                              'relocated procedure references ' + name)
                        for ref in re.findall(r'`(\.\./(?:references|scripts|templates)/[^`]+)`', data.decode()):
                            resolved = posixpath.normpath(posixpath.join(path.parent.as_posix(), ref))
                            check(resolved in names, 'reachable projected reference ' + name + ' -> ' + ref)
                    member_rows.append({'path': name, 'bytes': len(data), 'sha256': sha(data),
                                        'compressed_bytes': info.compress_size, 'mode': format(mode, '04o'),
                                        'crc32': format(info.CRC, '08x'), 'timestamp': list(info.date_time),
                                        'source': expected.get(name, (None, None, '[unexpected]'))[2],
                                        'source_parity': parity})
                inventory = json.loads(z.read(INVENTORY))
                check(inventory == expected_inventory, 'whole generated inventory content ' + role)
                check(len(inventory['members']) + 1 == len(names), 'inventory excludes exactly itself ' + role)
                if role == 'canonical_plugin':
                    check(sorted(n for n in names if n.endswith('/SKILL.md')) ==
                          sorted(f'skills/{n}/SKILL.md' for n in ['implementaudit', *CHILDREN]),
                          'exact five discoverable skills')
                    for manifest in METADATA[1:3]:
                        check(json.loads(z.read(manifest)).get('skills') == './skills/',
                              'host shared skills root ' + manifest)
                else:
                    check('SKILL.md' in names and not any(n.startswith(('skills/', '.codex-plugin/', '.claude-plugin/'))
                                                        for n in names), 'flattened standalone topology')
                    check(sorted(n for n in names if n.startswith('internal-procedures/')) ==
                          sorted(f'internal-procedures/{c}.md' for c in CHILDREN), 'four internal procedures')
                asset_row['inventory_sha256'] = sha(z.read(INVENTORY))
                asset_row['source_binding'] = inventory['source']
            budget = contract['budgets'][role]
            check((budget['cap_bytes'], budget['reserve_bytes']) == (655360, 2000), 'governed budget ' + role)
            asset_row.update({'role': role, 'members': member_rows, 'member_count': len(member_rows),
                              'inventory_member_count': len(expected_inventory['members']),
                              'cap_bytes': budget['cap_bytes'], 'reserve_bytes': budget['reserve_bytes'],
                              'headroom_bytes': budget['cap_bytes'] - asset_row['bytes'],
                              'margin_after_reserve_bytes': budget['cap_bytes'] - budget['reserve_bytes'] - asset_row['bytes'],
                              'uncompressed_member_bytes': sum(r['bytes'] for r in member_rows)})
            check(asset_row['margin_after_reserve_bytes'] >= 0, 'required reserve ' + role)
            report['artifacts'].append(asset_row)
        manifest = ARTIFACTS / 'CHECKSUMS.txt'
        expected_checksums = ''.join(sorted(checksum_lines, key=lambda line: line.split()[-1])).encode()
        check(manifest.read_bytes() == expected_checksums, 'exact two-line supplied checksum manifest')
        report['checksums'] = file_row(manifest)
        check(report['checksums']['sha256'] == 'f153d419d1f5ea7966c64bdc9a37ac7716334db98171bfa7adf9785e4e9b665c',
              'coordinator checksum-manifest binding')
        report['source_after'] = source_snapshot()
        check(report['source_after'] == report['source_before'], 'census source/index/ref preservation')
    except Exception as exc:
        FAILURES.append(type(exc).__name__ + ': ' + str(exc))
    report['status'] = 'PASS' if not FAILURES else 'FAIL_OR_INCOMPLETE'
    report['finished_utc'] = datetime.now(timezone.utc).isoformat()
    save('ARCHIVE-CENSUS.json', report)
    print(json.dumps({'status': report['status'], 'failures': FAILURES,
                      'source_counts': report.get('source_counts'),
                      'artifacts': [{k: row[k] for k in ('role', 'bytes', 'sha256', 'member_count',
                         'inventory_member_count', 'headroom_bytes', 'margin_after_reserve_bytes')}
                                    for row in report.get('artifacts', [])]}, indent=2))
    return 0 if not FAILURES else 1


if __name__ == '__main__':
    sys.exit(main())
