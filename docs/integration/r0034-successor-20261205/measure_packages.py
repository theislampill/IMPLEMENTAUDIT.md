#!/usr/bin/env python3
"""Read exact ZIP members; no product build, rewrite or budget change.

Usage: measure_packages.py --normal-plugin PATH --normal-standalone PATH
       --expanded-plugin PATH --expanded-standalone PATH --output DIRECTORY
Each archive is measured as received. Expanded archives are diagnostic only.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import zipfile


def measure(path):
    raw = path.read_bytes()
    rows = []
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        offsets = [item.header_offset for item in entries] + [archive.start_dir]
        for index, item in enumerate(entries):
            name_bytes = item.filename.encode('utf-8' if item.flag_bits & 0x800 else 'cp437')
            local_overhead = offsets[index + 1] - item.header_offset - item.compress_size
            central_overhead = 46 + len(name_bytes) + len(item.extra) + len(item.comment)
            content = archive.read(item)
            rows.append({
                'member': item.filename, 'raw_bytes': item.file_size,
                'compressed_bytes': item.compress_size,
                'local_overhead_bytes': local_overhead,
                'central_overhead_bytes': central_overhead,
                'contribution_bytes': item.compress_size + local_overhead + central_overhead,
                'sha256': hashlib.sha256(content).hexdigest(),
            })
    global_overhead = len(raw) - sum(row['contribution_bytes'] for row in rows)
    if global_overhead != 22:
        raise ValueError('Unexpected end-of-archive overhead; inspect this archive format')
    return {'filename': path.name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'members': rows, 'global_overhead_bytes': global_overhead}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('normal-plugin', 'normal-standalone', 'expanded-plugin', 'expanded-standalone'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = {'schema': 'r0034.exact-member-accounting.v1',
              'cap_bytes_per_role': 655360, 'reserve_bytes_per_role': 2000, 'roles': {}}
    flat = []
    for role in ('plugin', 'standalone'):
        normal = measure(getattr(args, 'normal_' + role))
        expanded = measure(getattr(args, 'expanded_' + role))
        prior = {row['member']: row for row in normal['members']}
        after = {row['member']: row for row in expanded['members']}
        deltas = []
        for member in sorted(prior.keys() | after.keys()):
            before, current = prior.get(member), after.get(member)
            kind = ('ADDED' if before is None else 'REMOVED' if current is None else
                    'UNCHANGED' if before['sha256'] == current['sha256'] else 'MODIFIED')
            row = {'role': role, 'member': member, 'change': kind}
            for key in ('raw_bytes', 'compressed_bytes', 'local_overhead_bytes',
                        'central_overhead_bytes', 'contribution_bytes'):
                row['normal_' + key] = before[key] if before else 0
                row['expanded_' + key] = current[key] if current else 0
                row['delta_' + key] = row['expanded_' + key] - row['normal_' + key]
            deltas.append(row)
            flat.append(row)
        delta = expanded['bytes'] - normal['bytes']
        assert sum(row['delta_contribution_bytes'] for row in deltas) == delta
        result['roles'][role] = {'normal': normal, 'expanded_diagnostic': expanded,
            'delta_bytes': delta, 'normal_margin_after_reserve': 653360 - normal['bytes'],
            'expanded_shortfall_with_reserve': expanded['bytes'] - 653360, 'deltas': deltas}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'PACKAGE-ACCOUNTING.json').write_text(json.dumps(result, indent=2) + '\n')
    with (args.output / 'PACKAGE-MEMBERS.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(flat)
    print(json.dumps({role: {key: value for key, value in data.items()
                            if key not in ('normal', 'expanded_diagnostic', 'deltas')}
                      for role, data in result['roles'].items()}, indent=2))


if __name__ == '__main__':
    main()
