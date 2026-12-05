#!/usr/bin/env python3
"""Independent read-only publication-subject source/archive receiving; no tests."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path('/home/agent/r0034-recovered/api-source')
OUT = Path('/workspace/scratch/34f8ffa007da/projection-review')
ARTIFACTS = Path('/workspace/scratch/34f8ffa007da/recovery-after-outage/api-publication/artifacts')
COMMIT = '2ff3c94fe495a7ed2d399973f249eb06541c74be'
TREE = '01ac1ebb3c96f9cf4be177eda5db40c6368eab9d'
PARENT = 'b627ef29dceb92b506a9f2c2628d8b1b195e9238'
BASE_COMMIT = '1de9ced29e9e61ab150ad0000392a53baa10ef02'
EXPECTED_ARCHIVES = {
    'IMPLEMENTAUDIT.plugin.zip': (652491, '009e9622b50d22197d71e1a9a470eab5d610ee51deb5b0a749fe0eee621e4718', 'canonical_plugin', 'skills/implementaudit/'),
    'IMPLEMENTAUDIT.skill': (652874, '5cec2977910e992ecec64e77fb2848607668a78c08b7b4957b503bc9c89fa357', 'standalone_compatibility', ''),
}

def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])

def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def object_sha1(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def state():
    return {'commit': git('rev-parse', 'HEAD').decode().strip(),
            'tree': git('rev-parse', 'HEAD^{tree}').decode().strip(),
            'status': git('status', '--porcelain').decode()}

def zip_metadata(info):
    return {'date_time': list(info.date_time), 'compression': info.compress_type,
            'file_size': info.file_size, 'create_system': info.create_system,
            'create_version': info.create_version, 'extract_version': info.extract_version,
            'flag_bits': info.flag_bits, 'internal_attr': info.internal_attr,
            'external_attr': info.external_attr, 'extra_hex': info.extra.hex(),
            'comment_hex': info.comment.hex()}

before = state()
assert before == {'commit': COMMIT, 'tree': TREE, 'status': ''}
commit_raw, tree_raw = git('cat-file', 'commit', COMMIT), git('cat-file', 'tree', TREE)
assert object_sha1('commit', commit_raw) == COMMIT
assert object_sha1('tree', tree_raw) == TREE
headers = commit_raw.split(b'\n\n', 1)[0].splitlines()
assert [line[5:].decode() for line in headers if line.startswith(b'tree ')] == [TREE]
assert [line[7:].decode() for line in headers if line.startswith(b'parent ')] == [PARENT]
(OUT / 'PUBLICATION-COMMIT.raw').write_bytes(commit_raw)
(OUT / 'PUBLICATION-ROOT-TREE.raw').write_bytes(tree_raw)

source_receipt = json.loads((OUT / 'RECEIPT.json').read_text())
source_rows = []
for collection, prefix in (('received_files', 'received'), ('source_owners', 'owners')):
    for relative, pin in source_receipt[collection].items():
        raw, retained = (ROOT / relative).read_bytes(), (OUT / prefix / relative).read_bytes()
        assert identity(retained) == {key: pin[key] for key in ('bytes', 'sha256')}
        assert raw == retained == git('show', COMMIT + ':' + relative), relative
        mode = oct((ROOT / relative).stat().st_mode & 0o777)
        if collection == 'received_files':
            assert mode == pin['mode'], relative
        source_rows.append({'path': relative, **identity(raw), 'mode_observed': mode,
                            'exact_retained_and_committed_bytes': True})

baseline = json.loads((OUT / 'PUBLICATION-BASELINE-1DE.json').read_text())
assert baseline['source'] == {'commit': BASE_COMMIT, 'tree': TREE, 'status': ''}
archive_rows = []
for previous in baseline['archives']:
    name = previous['artifact']
    size, digest, role, prefix = EXPECTED_ARCHIVES[name]
    old_raw, new_raw = Path(previous['path']).read_bytes(), (ARTIFACTS / name).read_bytes()
    assert identity(old_raw) == {key: previous[key] for key in ('bytes', 'sha256')}
    assert identity(new_raw) == {'bytes': size, 'sha256': digest}
    with zipfile.ZipFile(io.BytesIO(old_raw)) as old, zipfile.ZipFile(io.BytesIO(new_raw)) as new:
        old_names, new_names = old.namelist(), new.namelist()
        assert old_names == new_names
        assert len(new_names) == len(set(new_names)) == len(previous['members'])
        assert old.comment == new.comment
        old_inventory_raw = old.read('IMPLEMENTAUDIT_INVENTORY.json')
        new_inventory_raw = new.read('IMPLEMENTAUDIT_INVENTORY.json')
        old_inventory, new_inventory = json.loads(old_inventory_raw), json.loads(new_inventory_raw)
        assert old_inventory == previous['inventory']
        assert old_inventory_raw.count(BASE_COMMIT.encode()) == 1
        assert new_inventory_raw == old_inventory_raw.replace(BASE_COMMIT.encode(), COMMIT.encode(), 1)
        assert new_inventory['source'] == {'commit': COMMIT, 'tree': TREE, 'worktree_state': 'clean'}
        assert new_inventory['schema'] == 'implementaudit.package-inventory.v1'
        assert new_inventory['artifact_role'] == role
        indexed = {row['path']: row for row in new_inventory['members']}
        assert len(indexed) == len(new_inventory['members'])
        assert set(indexed) == set(new_names) - {'IMPLEMENTAUDIT_INVENTORY.json'}
        members = []
        changed = []
        for name_in_zip in new_names:
            old_member, new_member = old.read(name_in_zip), new.read(name_in_zip)
            old_info, new_info = old.getinfo(name_in_zip), new.getinfo(name_in_zip)
            assert zip_metadata(old_info) == zip_metadata(new_info), name_in_zip
            current = identity(new_member)
            if new_member != old_member:
                changed.append(name_in_zip)
                assert name_in_zip == 'IMPLEMENTAUDIT_INVENTORY.json'
            else:
                assert name_in_zip != 'IMPLEMENTAUDIT_INVENTORY.json'
            if name_in_zip in indexed:
                assert {key: indexed[name_in_zip][key] for key in ('bytes', 'sha256')} == current
            members.append({'path': name_in_zip, **current,
                            'mode': oct((new_info.external_attr >> 16) & 0o7777),
                            'bytes_equal_to_1de': new_member == old_member,
                            'zip_metadata_equal_to_1de': True,
                            'inventory_row_matches': name_in_zip in indexed})
        assert changed == ['IMPLEMENTAUDIT_INVENTORY.json']
        selected = []
        for script in ('compile-work-graph.py', 'claim-run-rotation.py', 'claim-run.sh'):
            retained = OUT / 'generated/selected'
            if script != 'compile-work-graph.py':
                retained /= role
            retained /= script
            path_in_zip = prefix + 'scripts/' + script
            assert new.read(path_in_zip) == retained.read_bytes()
            selected.append({'path': path_in_zip, **identity(retained.read_bytes()),
                             'exact_original_independent_review_bytes': True})
        archive_rows.append({'artifact': name, **identity(new_raw), 'members_count': len(new_names),
                             'inventory': identity(new_inventory_raw), 'inventory_source': new_inventory['source'],
                             'baseline_1de_archive': {key: previous[key] for key in ('bytes', 'sha256')},
                             'inventory_only_exact_commit_substitution': True, 'changed_members': changed,
                             'noninventory_equal_member_count': len(new_names) - 1,
                             'cap': 655360, 'required_reserve': 2000, 'headroom_to_cap': 655360 - len(new_raw),
                             'margin_after_required_reserve': 653360 - len(new_raw),
                             'members': members, 'selected_script_receiving': selected})

after = state()
assert after == before
result = {
    'report_state': 'FINAL', 'disposition': 'PASS_WITHIN_PUBLISHED_SUBJECT_SOURCE_AND_COMPLETE_ARTIFACT_RECEIVING_SCOPE',
    'source_before': before, 'source_after': after, 'source_unchanged': True,
    'source_objects': {
        'commit': {'oid': COMMIT, **identity(commit_raw), 'raw_capture': 'PUBLICATION-COMMIT.raw', 'parents': [PARENT]},
        'root_tree': {'oid': TREE, **identity(tree_raw), 'raw_capture': 'PUBLICATION-ROOT-TREE.raw'},
        'git_object_ids_independently_recomputed': True,
        'complete_tree_equal_to_1de': True,
    },
    'source_rows': source_rows, 'archives': archive_rows,
    'total_members_received': sum(row['members_count'] for row in archive_rows),
    'substantive_members_byte_identical_to_1de': sum(row['noninventory_equal_member_count'] for row in archive_rows),
    'inventory_changes': 'Only the exact old source commit string is replaced with the new source commit in each inventory.',
    'historical_source_subjects': {
        '1de9ced29e9e61ab150ad0000392a53baa10ef02': 'PUBLICATION-BASELINE-1DE.json; archive identities apply only to that subject',
        'eb26c363f3c30515b7e1a093169911297cc19f71': 'ARTIFACT-RECEIPT.json; archive identities apply only to that historical subject'},
    'behavior_tests_rerun': False, 'prior_finite_tests_repeated': False,
    'product_mutation': False, 'native_constructor': False,
    'installed_or_operational_qualification': False, 'whole_order_acceptance': False,
}
p = OUT / 'PUBLICATION-RECEIPT.json'
p.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
assert json.loads(p.read_text()) == result
summary = {'receipt': p.name, **identity(p.read_bytes()), 'source': before,
           'members_received': result['total_members_received'],
           'noninventory_members_byte_identical': result['substantive_members_byte_identical_to_1de'],
           'archives': [{key: row[key] for key in ('artifact', 'bytes', 'sha256', 'members_count', 'inventory', 'inventory_source', 'margin_after_required_reserve', 'changed_members')}
                        for row in archive_rows], 'source_objects': result['source_objects']}
print(json.dumps(summary, indent=2, sort_keys=True))
