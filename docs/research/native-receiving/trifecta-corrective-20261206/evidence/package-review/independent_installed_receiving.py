#!/usr/bin/env python3
"""Receive every installed file and mode from the four explicit fresh copies."""
import json
import os
import stat
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from independent_archive_receiving import OUT, ARTIFACTS, file_row, sha, source_snapshot

failures = []


def check(condition, label):
    if not condition:
        failures.append(label)


def walk(root):
    files, dirs = {}, {'.'}
    check(root.is_dir() and not root.is_symlink(), 'regular directory ' + str(root))
    for parent, children, filenames in os.walk(root, followlinks=False):
        for child in children:
            path = Path(parent) / child
            relative = path.relative_to(root).as_posix()
            dirs.add(relative)
            check(stat.S_ISDIR(path.lstat().st_mode), 'nonlinked directory ' + str(path))
        for name in filenames:
            path = Path(parent) / name
            relative = path.relative_to(root).as_posix()
            mode = path.lstat().st_mode
            check(stat.S_ISREG(mode), 'regular nonlinked installed file ' + str(path))
            if stat.S_ISREG(mode):
                data = path.read_bytes()
                files[relative] = {'path': relative, 'bytes': len(data), 'sha256': sha(data),
                                   'mode': format(stat.S_IMODE(mode), '04o')}
    return files, dirs


def expected_dirs(names):
    return {'.'} | {str(parent) for name in names for parent in PurePosixPath(name).parents}


def main():
    report = {'scope': 'Actual installed-member census, not native provider proof or acceptance',
              'started_utc': datetime.now(timezone.utc).isoformat(), 'failures': failures,
              'copies': []}
    try:
        archive_census = json.loads((OUT / 'ARCHIVE-CENSUS.json').read_text())
        check(archive_census['status'] == 'PASS', 'prerequisite archive census')
        target_receipt = json.loads((OUT / 'ISOLATED-TARGETS.json').read_text())
        archives = {r['role']: r for r in archive_census['artifacts']}
        required_commands = ['checksum-check', 'strict-plugin', 'strict-standalone']
        required_commands += ['copy-' + r['route'] for r in target_receipt['targets']]
        report['commands'] = []
        for name in required_commands:
            result = json.loads((OUT / 'logs' / (name + '.json')).read_text())
            check(result['exit_code'] == 0 and not result['timeout'], 'successful required command ' + name)
            report['commands'].append({'name': name, **result})
        for route in target_receipt['targets']:
            archive_row = archives[route['role']]
            archive = Path(archive_row['path'])
            check(file_row(archive)['sha256'] == archive_row['sha256'], 'unchanged input archive ' + route['route'])
            target, host_root = Path(route['target']), Path(route['root'])
            actual, actual_dirs = walk(target)
            with zipfile.ZipFile(archive) as z:
                expected = {}
                for info in z.infolist():
                    data = z.read(info)
                    expected[info.filename] = {'path': info.filename, 'bytes': len(data),
                        'sha256': sha(data), 'mode': format(stat.S_IMODE(info.external_attr >> 16), '04o')}
                    check((target / info.filename).read_bytes() == data,
                          'actual installed byte parity ' + route['route'] + '/' + info.filename)
                check(actual == expected, 'whole installed population/size/hash/mode ' + route['route'])
                check(actual_dirs == expected_dirs(expected), 'installed directory population ' + route['route'])
            # Check the entire disposable root, including siblings and transaction paths.
            root_files, root_dirs = walk(host_root)
            target_prefix = target.relative_to(host_root).as_posix()
            expected_root_files = {target_prefix + '/' + name for name in expected}
            if route['role'] == 'canonical_plugin':
                expected_root_files.add('.implementaudit-isolated-host-root')
                sentinel = host_root / '.implementaudit-isolated-host-root'
                check(sentinel.read_bytes() == b'Disposable independent package-receiving root; file-copy evidence only.\n',
                      'preserved isolated sentinel ' + route['route'])
            check(set(root_files) == expected_root_files, 'no unexpected root files ' + route['route'])
            check(root_dirs == expected_dirs(expected_root_files), 'no staged/backup/root directory residue ' + route['route'])
            inventory = json.loads((target / 'IMPLEMENTAUDIT_INVENTORY.json').read_text())
            report['copies'].append({**route, 'installed_members': list(actual.values()),
                'installed_member_count': len(actual), 'installed_directories': sorted(actual_dirs),
                'all_member_bytes_and_modes_equal_archive': actual == expected,
                'source_binding': inventory['source'], 'inventory_sha256': sha((target / 'IMPLEMENTAUDIT_INVENTORY.json').read_bytes()),
                'no_unexpected_or_transaction_residue': set(root_files) == expected_root_files and
                    root_dirs == expected_dirs(expected_root_files)})
        temporary = Path(target_receipt['temporary_root'])
        check(temporary.is_dir() and not temporary.is_symlink() and not list(temporary.iterdir()),
              'empty isolated temporary root after all helper returns')
        report['isolated_temporary_root_empty'] = not list(temporary.iterdir())
        report['artifacts_after'] = [file_row(ARTIFACTS / name) for name in
            ('CHECKSUMS.txt', 'IMPLEMENTAUDIT.plugin.zip', 'IMPLEMENTAUDIT.skill')]
        before_artifacts = [archive_census['checksums'], *archive_census['artifacts']]
        for row in report['artifacts_after']:
            before = next(r for r in before_artifacts if r['path'] == row['path'])
            check((row['bytes'], row['sha256']) == (before['bytes'], before['sha256']),
                  'final immutable artifact ' + row['path'])
        report['source_after'] = source_snapshot()
        check(report['source_after'] == archive_census['source_before'], 'final source/index/ref preservation')
        (OUT / 'SOURCE-AFTER.json').write_text(json.dumps(report['source_after'], indent=2, sort_keys=True) + '\n')
    except Exception as exc:
        failures.append(type(exc).__name__ + ': ' + str(exc))
    report['status'] = 'PASS' if not failures else 'FAIL_OR_INCOMPLETE'
    report['finished_utc'] = datetime.now(timezone.utc).isoformat()
    (OUT / 'INSTALLED-CENSUS.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': report['status'], 'failures': failures,
                      'copies': [{k: r[k] for k in ('route', 'installed_member_count',
                          'all_member_bytes_and_modes_equal_archive', 'no_unexpected_or_transaction_residue')}
                                 for r in report['copies']], 'source_after': report.get('source_after')}, indent=2))
    return 0 if not failures else 1


if __name__ == '__main__':
    sys.exit(main())
