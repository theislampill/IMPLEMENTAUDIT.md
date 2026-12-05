#!/usr/bin/env python3
"""Read-only immutable-object applicability comparison; never runs project tests."""
import datetime
import hashlib
import json
import pathlib
import re
import subprocess

REPO = pathlib.Path('/tmp/spr-successor-20261205/IMPLEMENTAUDIT.md')
OUT = pathlib.Path('/tmp/spr-successor-20261205/reviews/whole')
FROZEN = '99658af477e2e17206f9fa044edaa20f4aa21a3b'
FILING = 'f0ea4d3bd11fa3cf8fe676d9a0373327ebfeb458'
FINAL = 'aa7c7f9492f4045d543f2363a98e5cd2a11e1fe0'
MAIN = '0fd508bff44abfcbf1056b5bb717192c32768ece'
ARCHIVE = '9c7fc83b0d8e381610f29b7d6d872a07a1257ba0'
PREFIX = 'docs/reviews/spr-successor-final-20261205'

def git(*args):
    return subprocess.check_output(['git', '-C', str(REPO), *args])

def content(subject, path):
    return git('show', f'{subject}:{path}')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def leaves(subject, prefix=''):
    values = {}
    for record in git('ls-tree', '-rz', subject, '--', prefix or '.').split(b'\0'):
        if not record:
            continue
        metadata, name = record.split(b'\t', 1)
        mode, kind, oid = metadata.decode().split()
        values[name.decode()] = {'mode': mode, 'type': kind, 'oid': oid}
    return values

def differences(before, after, prefix=''):
    old, new = leaves(before, prefix), leaves(after, prefix)
    return [{'path': p, 'before': old.get(p), 'after': new.get(p)}
            for p in sorted(set(old) | set(new)) if old.get(p) != new.get(p)]

def identity(subject):
    return {'object': subject, 'type': git('cat-file', '-t', subject).decode().strip(),
            'tree': git('rev-parse', f'{subject}^{{tree}}').decode().strip()}

result = {
    'reviewer': '/root/whole_result_review',
    'observed_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'method': 'Immutable Git tree/blob/mode and SHA-256 comparison; no research, behavior, project test or CI reruns.',
    'subjects': {k: identity(v) for k, v in [('frozen_implementation', FROZEN), ('initial_filing', FILING), ('corrected_staged_tree', FINAL), ('observed_main', MAIN)]},
    'skill_sources': {
        'frozen_count': len(leaves(FROZEN, 'skills')),
        'initial_filing_count': len(leaves(FILING, 'skills')),
        'corrected_count': len(leaves(FINAL, 'skills')),
        'filing_to_corrected_differences': differences(FILING, FINAL, 'skills'),
        'frozen_to_corrected_differences': differences(FROZEN, FINAL, 'skills'),
    },
    'all_filing_to_corrected_differences': differences(FILING, FINAL),
    'retained_scientific_and_behavioral_scopes': {},
    'original_review_preservation': [],
    'registry_review_input_comparison': [],
    'actual_semantic_owners': [],
}

for prefix in [
    'docs/research/genealogy/current-programme/v1/families/spr/current',
    'docs/research/native-receiving/spr-current-20261205',
    'docs/reviews/spr-current-20261205',
    '.github/workflows',
]:
    result['retained_scientific_and_behavioral_scopes'][prefix] = {
        'frozen_leaves': len(leaves(FROZEN, prefix)),
        'corrected_leaves': len(leaves(FINAL, prefix)),
        'differences': differences(FROZEN, FINAL, prefix),
    }

for name in ['WHOLE-RESULT-REVIEW.md', 'CRITERION-EVIDENCE-MATRIX.json', 'immutable-checks.json', 'REVIEW-MANIFEST.json', 'verify_received.py']:
    actual = content(FINAL, f'{PREFIX}/whole-result/{name}')
    local = (OUT / name).read_bytes()
    result['original_review_preservation'].append({
        'file': name, 'bytes': len(actual), 'sha256': sha(actual),
        'equals_final_independent_original': actual == local,
    })

registry_review = json.loads(content(FINAL, f'{PREFIX}/registry/FINAL-REVIEW.json'))
result['received_registry_review'] = {
    'path': f'{PREFIX}/registry/FINAL-REVIEW.json',
    'sha256': sha(content(FINAL, f'{PREFIX}/registry/FINAL-REVIEW.json')),
    'verdict': registry_review['verdict'],
    'canonical_correction_qualification': registry_review['canonical_correction_qualification'],
    'passed_new_focused_commands': registry_review['passed_new_focused_commands'],
    'accepting_authority': registry_review['accepting_authority'],
}
for path, expected in registry_review['final_reviewed_working_delta']['paths'].items():
    actual = content(FINAL, path)
    result['registry_review_input_comparison'].append({
        'path': path, 'expected_sha256': expected, 'actual_sha256': sha(actual),
        'equal': sha(actual) == expected, 'bytes': len(actual),
    })

readme_path = 'docs/research/native-receiving/spr-current-20261205/README.md'
readme = content(FINAL, readme_path).decode()
new_link = '[The current receiving routes and exact relocation map](../../../reviews/spr-filing-correction-20261205/CURRENT-ROUTES.md) resolve'
old_link = '[The relocation manifest](../../../reviews/spr-filing-correction-20261205/RELOCATION-MANIFEST.json) resolves'
assert readme.count(new_link) == 1
reconstructed_reviewed_readme = readme.replace(new_link, old_link).encode()
expected_readme_sha = registry_review['final_reviewed_working_delta']['paths'][readme_path]
assert sha(reconstructed_reviewed_readme) == expected_readme_sha
result['later_readme_delta'] = {
    'path': readme_path, 'old_link': old_link, 'new_link': new_link,
    'reversing_exact_single_link_change_recovers_registry_reviewed_sha256': expected_readme_sha,
    'no_other_readme_change_after_registry_review': True,
}

for path in [
    'skills/implementaudit/SKILL.md',
    'skills/implementaudit/references/planning-depth.md',
    'skills/implementaudit/references/phase-design.md',
    'skills/implementaudit/references/audit-playbook.md',
    'skills/implementaudit/references/transcript-contract.md',
    'skills/audit-assess/SKILL.md',
]:
    frozen, final = content(FROZEN, path), content(FINAL, path)
    result['actual_semantic_owners'].append({
        'path': path, 'bytes': len(final), 'sha256': sha(final),
        'equal_to_frozen': frozen == final,
    })

route_path = 'docs/reviews/spr-filing-correction-20261205/CURRENT-ROUTES.md'
routes = content(FINAL, route_path).decode()
archive_links = re.findall(r'https://github\.com/theislampill/IMPLEMENTAUDIT\.md/blob/([0-9a-f]{40})/([^\s)]+)', routes)
bindings = []
for commit, path in archive_links:
    prior, retained = content(commit, path), content(FINAL, path)
    bindings.append({'archive_commit': commit, 'path': path, 'bytes': len(prior),
                     'sha256': sha(prior), 'equal_to_corrected_tree': prior == retained})
result['current_routes'] = {'path': route_path, 'sha256': sha(routes.encode()),
                            'archive_payload_bindings': bindings}

assert result['skill_sources']['filing_to_corrected_differences'] == []
assert {row['path'] for row in result['skill_sources']['frozen_to_corrected_differences']} == {
    'skills/implementaudit/references/identity-namespaces.json',
    'skills/implementaudit/scripts/resolve-durable-identity.py',
}
assert all(row['equals_final_independent_original'] for row in result['original_review_preservation'])
assert all(row['equal_to_frozen'] for row in result['actual_semantic_owners'])
assert len(bindings) == 27 and all(row['equal_to_corrected_tree'] for row in bindings)
result['all_assertions_passed'] = True
result['receiving_errors'] = ['First reviewer comparison invocation supplied an empty Git pathspec for the whole-tree inventory and exited before producing a result. The read-only comparator now uses the valid dot pathspec. A later reverse-link comparison initially omitted the accompanying resolves/resolve grammar change and correctly refused its equality assertion; the exact quoted link plus verb reproduces the reviewed hash. These were reviewer receiving errors, not repository source or project behavior failures. No project source changed.']
(OUT / 'FINAL-APPLICABILITY-CHECKS.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({
    'skill_sources': result['skill_sources'],
    'filing_to_corrected_changed_path_count': len(result['all_filing_to_corrected_differences']),
    'retained_scientific_and_behavioral_scopes': result['retained_scientific_and_behavioral_scopes'],
    'prior_review_all_exact': all(x['equals_final_independent_original'] for x in result['original_review_preservation']),
    'registry_review_mismatches': [x for x in result['registry_review_input_comparison'] if not x['equal']],
    'semantic_owner_files_exact': len(result['actual_semantic_owners']),
    'archive_links_exact': len(bindings),
    'all_assertions_passed': True,
}, indent=2))
