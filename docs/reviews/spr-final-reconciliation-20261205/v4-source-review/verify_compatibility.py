#!/usr/bin/env python3
"""Independent bounded source-contract checks; no portal execution or repo edits."""
import ast
import copy
import datetime
import hashlib
import json
import pathlib
import stat
import subprocess
import sys
import tempfile
import types

sys.dont_write_bytecode = True
REPO = pathlib.Path('/tmp/spr-successor-20261205/IMPLEMENTAUDIT.md')
OUT = pathlib.Path('/tmp/spr-successor-20261205/portal-contract-repair-20261205/review')
BASE = 'f06af074163b33ac5364de6e07f87b6e91266240'
LEGACY = '2cba21af9ea660143a6ffa2404bef046ad19eb5a'
HELPER = 'scripts/portal-event-capture.py'
TEST = 'tests/docs-portal.test.sh'
CLAIMS = 'scripts/check-public-claim-boundaries.sh'
CHANGED = [HELPER, 'tests/work-graph-verifier-cases.py', 'docs/maintenance/R0035-PORTABLE-VERIFIER.md']

def git(*args):
    return subprocess.check_output(['git', '-C', str(REPO), *args])

def sha(data):
    return hashlib.sha256(data).hexdigest()

def frozen(commit, path):
    return git('show', f'{commit}:{path}')

def loaded(name, data):
    module = types.ModuleType(name)
    module.__file__ = str(OUT / (name + '.py'))
    module._CAPTURE_SOURCE = data
    exec(compile(data, module.__file__, 'exec'), module.__dict__)
    return module

def functions(data):
    return {node.name: ast.dump(node, include_attributes=False)
            for node in ast.parse(data).body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}

old_bytes = frozen(BASE, HELPER)
source_before = {p: (REPO / p).read_bytes() for p in CHANGED}
patch = git('diff', '--binary', BASE, '--')
changed_paths = git('diff', '--name-only', BASE, '--').decode().splitlines()
assert sorted(changed_paths) == sorted(CHANGED), changed_paths
old = loaded('portal_compat_baseline_owner', old_bytes)
new = loaded('portal_compat_successor_owner', source_before[HELPER])
old_ast, new_ast = functions(old_bytes), functions(source_before[HELPER])
assert old_ast == new_ast
assert old.CURRENT_PROFILE == 'DOCS_PORTAL_TEST_V3' and new.CURRENT_PROFILE == 'DOCS_PORTAL_TEST_V4'
assert set(new.SOURCE_CONTRACTS) == set(old.SOURCE_CONTRACTS) | {new.CURRENT_PROFILE}
for key in old.SOURCE_CONTRACTS:
    assert new.SOURCE_CONTRACTS[key] == old.SOURCE_CONTRACTS[key], key
    assert new.PROFILE_LIMITS[key] == old.PROFILE_LIMITS[key], key
    assert (key in new.PACKED_PROFILES) == (key in old.PACKED_PROFILES), key
for name in ['ENV', 'NODE', 'SOURCES', 'SOURCE_PINS', 'COMPOSED_SOURCE_PINS', 'LIMITS', 'PACKED_MEMBER_LIMIT']:
    assert getattr(new, name) == getattr(old, name), name
assert new.CURRENT_PROFILE in new.PACKED_PROFILES
assert new.PROFILE_LIMITS[new.CURRENT_PROFILE] == old.PROFILE_LIMITS[old.CURRENT_PROFILE]
assert new.profile() == old.profile()
assert len(new.profile()) == 49

common = {p: frozen(BASE, p) for p in new.SOURCE_CONTRACTS[new.CURRENT_PROFILE]}
previous = {p: frozen(LEGACY, p) for p in old.SOURCE_CONTRACTS[old.CURRENT_PROFILE]}
for p, expected in old.SOURCE_CONTRACTS[old.CURRENT_PROFILE].items():
    assert sha(previous[p]) == expected, p
for p, expected in new.SOURCE_CONTRACTS[new.CURRENT_PROFILE].items():
    assert sha(common[p]) == expected, p
assert {p for p in common if common[p] != previous[p]} == {TEST, CLAIMS}
assert {p for p in new.SOURCE_CONTRACTS[new.CURRENT_PROFILE]
        if new.SOURCE_CONTRACTS[new.CURRENT_PROFILE][p] != old.SOURCE_CONTRACTS[old.CURRENT_PROFILE][p]} == {TEST, CLAIMS}

def specimen(root, test, claims, helper):
    values = dict(common)
    values[TEST], values[CLAIMS], values[HELPER] = test, claims, helper
    for p, data in values.items():
        target = root / p
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        mode = int(git('ls-tree', BASE, '--', p).decode().split()[0], 8) & 0o777
        target.chmod(mode)
    return values

results = []
request_results = []
with tempfile.TemporaryDirectory(prefix='portal-source-compat-', dir=OUT) as temporary:
    top = pathlib.Path(temporary)
    combinations = [
        ('legacy_pair', previous[TEST], previous[CLAIMS], 'DOCS_PORTAL_TEST_V3'),
        ('reviewed_current_pair', common[TEST], common[CLAIMS], 'DOCS_PORTAL_TEST_V4'),
        ('legacy_test_current_claim_checker', previous[TEST], common[CLAIMS], None),
        ('current_test_legacy_claim_checker', common[TEST], previous[CLAIMS], None),
    ]
    for name, test, claims, expected in combinations:
        root = top / name
        specimen(root, test, claims, source_before[HELPER])
        try:
            selected, observations = new.observed_sources(root)
        except new.CaptureError as error:
            assert expected is None, (name, str(error))
            assert str(error) == 'unsupported portal source contract: ' + CLAIMS
            results.append({'case': name, 'expected': 'REFUSE', 'observed': 'REFUSE', 'diagnostic': str(error),
                            'test_sha256': sha(test), 'claim_checker_sha256': sha(claims)})
        else:
            assert selected == expected and expected is not None, (name, selected, expected)
            results.append({'case': name, 'expected': expected, 'observed': selected,
                            'sources': observations})

    # Constructed qualifier/mapping metadata deliberately tests only prepare /
    # validate_request compatibility. It is no full-run or native credential.
    command = 'bash tests/docs-portal.test.sh\n'
    mapping = {'nodes': [{'id': old.NODE, 'kind': 'TEST', 'source': command,
                         'source_sha256': sha(command.encode()), 'command': ['bash', TEST]}],
               'digest': '0' * 64, 'registry_sha256': '0' * 64}

    def prepared_request(owner, root, destination, values):
        source = {'head': '0' * 40, 'tree': '0' * 40,
                  'tracked_source_digest': '0' * 64, 'status_digest': '0' * 64,
                  'members': {p: {'kind': 'FILE', 'sha256': sha(data)} for p, data in values.items()}}
        request = owner.prepare(destination, root, mapping, source)
        assert owner.validate_request(request) == request
        return request

    legacy_root = top / 'pre_repair_request_source'
    legacy_values = specimen(legacy_root, previous[TEST], previous[CLAIMS], old_bytes)
    legacy_request = prepared_request(old, legacy_root, top / 'pre_repair_request', legacy_values)
    legacy_encoded = old.encode(legacy_request)
    assert new.validate_request(legacy_request) == legacy_request
    assert old.encode(legacy_request) == legacy_encoded
    (OUT / 'PRE-REPAIR-V3-CONSTRUCTED-REQUEST.json').write_bytes(legacy_encoded)
    request_results.append({'case': 'pre_repair_v3_prepared_request', 'baseline_validator': 'PASS',
                            'successor_validator': 'PASS', 'bytes_unchanged': True,
                            'request_sha256': sha(legacy_encoded)})

    current_root = top / 'successor_request_source'
    current_values = specimen(current_root, common[TEST], common[CLAIMS], source_before[HELPER])
    current_request = prepared_request(new, current_root, top / 'successor_request', current_values)
    current_encoded = new.encode(current_request)
    (OUT / 'SUCCESSOR-V4-CONSTRUCTED-REQUEST.json').write_bytes(current_encoded)
    request_results.append({'case': 'successor_v4_prepared_request', 'successor_validator': 'PASS',
                            'request_sha256': sha(current_encoded)})

    for name, request, changed_profile in [
        ('legacy_request_relabelled_v4', legacy_request, 'DOCS_PORTAL_TEST_V4'),
        ('current_request_relabelled_v3', current_request, 'DOCS_PORTAL_TEST_V3'),
    ]:
        bad = copy.deepcopy(request)
        bad['profile'] = changed_profile
        try:
            new.validate_request(bad)
        except new.CaptureError as error:
            assert str(error) == 'stale portal producer/checker/test contract'
            request_results.append({'case': name, 'successor_validator': 'REFUSE', 'diagnostic': str(error)})
        else:
            raise AssertionError('Profile relabelling was accepted: ' + name)

assert source_before == {p: (REPO / p).read_bytes() for p in CHANGED}
assert patch == git('diff', '--binary', BASE, '--')
assert git('diff', '--name-only', BASE, '--', 'skills') == b''

record = {
    'reviewer': '/root/whole_result_review',
    'observed_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'scope': 'Independent bounded contract compatibility and source acquisition only; no portal build/check, historical full-capture replay, scientific campaign or canonical execution.',
    'authority': 'NONE', 'verdict': 'PASS_BOUNDED_COMPATIBILITY',
    'base_commit': BASE, 'base_tree': git('rev-parse', BASE + '^{tree}').decode().strip(),
    'legacy_source_specimen_commit': LEGACY,
    'tracked_patch_bytes': len(patch), 'tracked_patch_sha256': sha(patch),
    'changed_paths': changed_paths,
    'source_files': [{'path': p, 'bytes': len(b), 'sha256': sha(b)} for p, b in source_before.items()],
    'function_and_class_ast_count': len(old_ast),
    'all_function_and_class_asts_equal': True,
    'function_and_class_names': sorted(old_ast),
    'historical_contracts_and_limits_exact': {p: {'source_contract': old.SOURCE_CONTRACTS[p],
                                               'limits': old.PROFILE_LIMITS[p],
                                               'packed': p in old.PACKED_PROFILES}
                                             for p in old.SOURCE_CONTRACTS},
    'new_profile': new.CURRENT_PROFILE,
    'new_profile_source_contract': new.SOURCE_CONTRACTS[new.CURRENT_PROFILE],
    'new_profile_limits_equal_v3': True,
    'changed_pins_only': [TEST, CLAIMS],
    'plan_equal': True, 'plan_slots': len(new.profile()),
    'plan_sha256': sha(new.encode(new.profile())),
    'acquisition_cases': results,
    'request_compatibility_scope': 'Fresh prepare/validate_request tests using actual old/new source bytes and explicitly constructed zero-digest qualifier/mapping metadata. No claim of actual historical campaign, full retained-record acceptance, source currentness beyond these fixtures, native admission or execution credentials.',
    'request_cases': request_results,
    'temporary_fixture_trees_removed': True,
    'sources_and_patch_unchanged_during_check': True,
    'all_skill_sources_unchanged': True,
    'remaining_gate': 'Existing --portal-only actual-capture and receiving controls, then actual final canonical qualification and independent terminal receiving.',
    'substantive_applicability': {'R0046': 'PASS_RETAINED', 'R0047': 'PASS_RETAINED', 'R0048': 'PASS_RETAINED', 'whole_result': 'PASS_RETAINED'},
    'owner_acceptance_integration_closure': 'RESERVED_ALL_THREE',
}
(OUT / 'REVIEWED-PORTAL-CONTRACT.patch').write_bytes(patch)
(OUT / 'COMPATIBILITY-CHECKS.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps({k: record[k] for k in ['verdict', 'tracked_patch_sha256', 'source_files',
      'function_and_class_ast_count', 'all_function_and_class_asts_equal', 'new_profile',
      'plan_slots', 'acquisition_cases', 'request_cases', 'sources_and_patch_unchanged_during_check']}, indent=2))
