#!/usr/bin/env python3
"""Validate the declared public A3 edition; this is not scientific acceptance."""
import argparse
import copy
import hashlib
import itertools
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

STATES = {
    'MATERIAL_RELATION',
    'NO_MATERIAL_RELATION_WITHIN_DECLARED_SCOPE',
    'UNRESOLVED_AFTER_EXAMINATION',
    'NOT_YET_EXAMINED',
}
PRIVATE_PATTERNS = {
    'absolute_workspace_or_agent_path': re.compile(r'/(?:workspace|root)/[^\s"\'<>]+'),
    'private_retrieval_identifier': re.compile(r'\bturn\d+(?:view|search|fetch|file|image)\d+\b'),
    'private_library_identifier': re.compile(r'\blibfile_[A-Za-z0-9_-]+\b'),
    'private_library_uri': re.compile(r'(?:oai-library|library-file|mcp-resource)://[^\s"\'<>]+'),
    'credential_shaped_assignment': re.compile(r'(?i)(?:api[_-]?key|access[_-]?token|password)\s*[:=]\s*["\'][A-Za-z0-9_\-/+]{16,}["\']'),
}

def load(path):
    return json.loads(Path(path).read_text())

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def ident(row):
    return row.get('id', row.get('property_id', row.get('source_id', row.get('candidate_id'))))

def locate(root, reference):
    file, _, pointer = reference.partition('#')
    path = PurePosixPath(file)
    if path.is_absolute() or '..' in path.parts:
        raise ValueError('Unsafe JSON locator: ' + reference)
    value = load(root / file)
    for token in pointer.strip('/').split('/') if pointer.strip('/') else []:
        token = token.replace('~1', '/').replace('~0', '~')
        value = value[int(token)] if isinstance(value, list) else value[token]
    return value

def normalized(row):
    status = row.get('status', row.get('state', ''))
    code = row.get('code', '')
    if status in STATES:
        return status
    if code == 'N' or 'NO_MATERIAL' in status:
        return 'NO_MATERIAL_RELATION_WITHIN_DECLARED_SCOPE'
    if code.startswith('U') or 'UNRESOLVED' in status:
        return 'UNRESOLVED_AFTER_EXAMINATION'
    if code in {'E', 'C', 'T'} or code.startswith('M-') or 'MATERIAL' in status:
        return 'MATERIAL_RELATION'
    return 'UNRECOGNIZED'

def privacy_scan(root):
    hits = []
    scanned = 0
    for path in sorted(root.rglob('*')):
        if not path.is_file() or path.suffix not in {'.json', '.md', '.py', '.txt'}:
            continue
        scanned += 1
        text = path.read_text()
        for name, pattern in PRIVATE_PATTERNS.items():
            if pattern.search(text):
                hits.append({'path': path.relative_to(root).as_posix(), 'pattern': name})
    return {
        'text_files_scanned': scanned,
        'patterns': list(PRIVATE_PATTERNS),
        'hits': hits,
        'scope': 'Bounded pattern scan, not exhaustive source-safety, rights, legal or scientific review.',
    }

def validate(root, hashes=True):
    errors = []
    def require(test, code, detail):
        if not test:
            errors.append(code + ': ' + str(detail))
    try:
        data = {name: load(root / 'model' / (name + '.json')) for name in [
            'properties', 'sources', 'candidates', 'profiles', 'predicates', 'attributes',
            'relations', 'summary', 'pair-population',
        ]}
        props, sources, candidates = (data[name] for name in ['properties', 'sources', 'candidates'])
        profiles, predicates, attributes = (data[name] for name in ['profiles', 'predicates', 'attributes'])
        relations, summary = data['relations'], data['summary']
        for name in ['properties', 'sources', 'candidates', 'profiles', 'predicates', 'attributes', 'relations']:
            ids = [row['id'] for row in data[name]]
            require(len(ids) == len(set(ids)), 'IDENTITY', name)
        property_index = {row['id']: row for row in props}
        source_ids = {row['id'] for row in sources}
        profile_ids = {row['id'] for row in profiles}
        predicate_ids = {row['id'] for row in predicates}
        for row in props:
            raw = locate(root, row['record_locator'])
            require(ident(raw) == row['id'] and raw['title'] == row['title'], 'PROPERTY_CORRESPONDENCE', row['id'])
            require(bool(row['discipline_membership']) and len(row['discipline_membership']) == len(set(row['discipline_membership'])), 'MEMBERSHIP', row['id'])
            require(set(row['source_ids']) <= source_ids, 'SOURCE_REFERENCE', row['id'])
            require(set(row['profile_ids']) <= profile_ids, 'PROFILE_REFERENCE', row['id'])
            require(set(row['predicate_ids']) <= predicate_ids, 'PREDICATE_REFERENCE', row['id'])
            require(row['independent_qualification'] == 'PENDING_D', 'QUALIFICATION_STATE', row['id'])
        for row in sources:
            raw = locate(root, row['record_locator'])
            require(ident(raw) == row['id'] and raw['title'] == row['title'], 'SOURCE_IDENTITY', row['id'])
            require(row['access'] == raw.get('access_status', raw.get('access')) and row['inspected'] == raw.get('inspected', raw.get('actual_read_scope', raw.get('received_parts'))), 'SOURCE_ACCESS_CORRESPONDENCE', row['id'])
            require(isinstance(row['url'], str) and row['url'].startswith(('https://', 'http://')), 'SOURCE_URL', row['id'])
        for row in candidates:
            require(ident(locate(root, row['record_locator'])) == row['id'], 'CANDIDATE_CORRESPONDENCE', row['id'])
            representative = row.get('canonical_representative')
            require(representative in property_index or (not representative and bool(row.get('rationale'))), 'CANDIDATE_MAPPING', row['id'])
            require(row['rejected_statement_is_true_premise'] is False, 'REJECTED_PREMISE', row['id'])
        for group in [profiles, predicates, attributes]:
            for row in group:
                locate(root, row['record_locator'])
                if row.get('assessment_contract'):
                    locate(root, row['assessment_contract'])
        expected = {tuple(sorted((left['id'], right['id']))) for left, right in itertools.combinations(props, 2)
                    if any(a != b for a in left['discipline_membership'] for b in right['discipline_membership'])}
        declared = data['pair-population']['pairs']
        require(len(declared) == len({tuple(pair) for pair in declared}) and {tuple(pair) for pair in declared} == expected, 'PAIR_POPULATION', 'Derived membership set')
        expected_directions = {(a, b) for a, b in expected} | {(b, a) for a, b in expected}
        directions = [(row['source'], row['target']) for row in relations]
        require(len(directions) == len(set(directions)) and set(directions) == expected_directions, 'DIRECTION_POPULATION', 'Missing, extra or duplicated direction')
        for row in relations:
            require(row['source'] in property_index and row['target'] in property_index and row['source'] != row['target'], 'RELATION_ENDPOINT', row['id'])
            require(row['status'] in STATES, 'RELATION_STATUS', row['id'])
            require(set(row['source_ids']) <= source_ids, 'SOURCE_REFERENCE', row['id'])
            require(set(row['profile_ids']) <= profile_ids, 'PROFILE_REFERENCE', row['id'])
            raw = locate(root, row['detail_locator'])
            require(raw['source'] == row['source'] and raw['target'] == row['target'] and normalized(raw) == row['status'], 'RELATION_CORRESPONDENCE', row['id'])
            if row.get('rule_locator'):
                locate(root, row['rule_locator'])
            if row['status'] == 'MATERIAL_RELATION':
                require(bool(row['operation_or_rationale']) and bool(row['source_output']) and bool(row['guard']), 'MATERIAL_BINDING', row['id'])
            if row['status'] == 'NO_MATERIAL_RELATION_WITHIN_DECLARED_SCOPE':
                require(bool(row['operation_or_rationale']) and bool(row['guard']), 'NEGATIVE_SCOPE', row['id'])
            if row['status'] == 'UNRESOLVED_AFTER_EXAMINATION':
                require(bool(row['discriminator']), 'UNRESOLVED_DISCRIMINATOR', row['id'])
        counts = Counter(row['status'] for row in relations)
        require({status: counts.get(status, 0) for status in sorted(STATES)} == summary['direction_status_counts'], 'STATUS_PARTITION', 'Summary disagreement')
        require(counts.get('NOT_YET_EXAMINED', 0) == 0, 'UNEXAMINED_SLOT', 'Author state')
        for key, value in [('canonical_properties', len(props)), ('candidate_records', len(candidates)), ('source_records', len(sources)), ('profiles', len(profiles)), ('predicates', len(predicates)), ('attribute_definitions', len(attributes)), ('eligible_unordered_pairs', len(expected)), ('directed_slots', len(relations))]:
            require(summary[key] == value, 'POPULATION_COUNT', key)
        table = (root / 'PROPERTY-INDEX.md').read_text()
        for row in props:
            require(table.count('| ' + row['id'] + ' |') == 1 and row['title'] in table, 'HUMAN_INDEX_CORRESPONDENCE', row['id'])
        dsr = load(root / 'scientific/dsr/cross-vis-relations.json')
        for field, receipt in dsr['input_snapshots'].items():
            require(sha(root / ('scientific/' + field + '/properties.json')) == receipt['sha256'], 'CROSS_INPUT_IDENTITY', field)
        km = load(root / 'scientific/km/cross-dsr-relations.json')
        for file, digest in km['input_hashes'].items():
            require(sha(root / file.replace('work/', 'scientific/', 1)) == digest, 'CROSS_INPUT_IDENTITY', file)
        vis = load(root / 'scientific/vis/cross-km-relations.json')
        for receipt in vis['input_receipts']:
            require(sha(root / ('scientific/' + receipt['lineage'].lower() + '/properties.json')) == receipt['sha256'], 'CROSS_INPUT_IDENTITY', receipt['lineage'])
        require(summary['formal_D_qualification'] == 'PENDING' and summary['public_delivery'] == 'UNPUBLISHED' and summary['native_effects'] == 'NONE', 'STATE_SEPARATION', 'Unexpected acceptance or effect claim')
        if hashes:
            manifest = load(root / 'PUBLIC-MANIFEST.json')
            require(manifest['subject_id'] == summary['subject_id'], 'SUBJECT_IDENTITY', 'Manifest')
            names = []
            for item in manifest['members']:
                name = item['path']
                posix = PurePosixPath(name)
                require(not posix.is_absolute() and '..' not in posix.parts and name != 'PUBLIC-MANIFEST.json', 'MANIFEST_PATH', name)
                names.append(name)
                file = root / name
                require(file.is_file() and not file.is_symlink(), 'MANIFEST_MEMBER', name)
                if file.is_file():
                    require(file.stat().st_size == item['bytes'] and sha(file) == item['sha256'], 'HASH_MISMATCH', name)
            actual = {file.relative_to(root).as_posix() for file in root.rglob('*') if file.is_file() and file.name != 'PUBLIC-MANIFEST.json'}
            require(len(names) == len(set(names)) and set(names) == actual, 'MANIFEST_COVERAGE', sorted(actual.symmetric_difference(names)))
            transforms = load(root / 'PUBLIC-TRANSFORMATIONS.json')
            for item in transforms['public_files']:
                require(sha(root / item['public_path']) == item['public_sha256'], 'TRANSFORMATION_IDENTITY', item['public_path'])
            require(transforms['invariants']['normalized_model_records_unchanged'] is True, 'SCIENCE_CORRESPONDENCE', 'Model projection')
    except Exception as exc:
        errors.append('READ_OR_SCHEMA_ERROR: ' + repr(exc))
    scan = privacy_scan(root)
    for hit in scan['hits']:
        errors.append('PRIVATE_PATTERN: ' + hit['path'] + ': ' + hit['pattern'])
    return errors, scan

def reproduce(root):
    checks = []
    with tempfile.TemporaryDirectory(prefix='a3-public-reproduce-') as directory:
        for field, script, expected in [('dsr', 'analytical_probe.py', 'analytical-observations.json'), ('vis', 'analytical_cases.py', 'analytical-results.json'), ('composite', 'run-studies.py', 'study-results.json')]:
            dest = Path(directory) / field
            dest.mkdir()
            shutil.copy2(root / 'scientific' / field / script, dest / script)
            args = [sys.executable, str(dest / script)]
            if field == 'dsr':
                args.append(str(dest / expected))
            if field == 'composite':
                shutil.copy2(root / 'scientific/composite/study-inputs.json', dest / 'study-inputs.json')
            process = subprocess.run(args, capture_output=True, text=True, cwd=dest, timeout=30)
            same = process.returncode == 0 and (dest / expected).exists()
            if same:
                actual = load(dest / expected)
                previous = load(root / 'scientific' / field / expected)
                if field == 'composite':
                    actual.pop('runtime', None)
                    previous.pop('runtime', None)
                same = actual == previous
            checks.append({'study': field, 'exit_code': process.returncode, 'scientific_result_matches': same, 'scope': 'Exact finite-model reproduction; not empirical efficacy or scientific acceptance'})
        # Recheck the retained observations, never launch participants or regenerate model responses.
        matched_source = root / 'scientific/composite/matched-receivers'
        if matched_source.is_dir():
            matched_dest = Path(directory) / 'matched-receivers'
            shutil.copytree(matched_source, matched_dest)
            process = subprocess.run([sys.executable, str(matched_dest / 'recheck-matched.py')], capture_output=True, text=True, cwd=matched_dest, timeout=30)
            generated = matched_dest / 'observation-recheck.json'
            same = process.returncode == 0 and generated.is_file()
            if same:
                same = load(generated) == load(matched_source / 'observation-recheck.json') and load(generated).get('status') == 'PASS'
            checks.append({'study': 'matched-receivers', 'exit_code': process.returncode, 'scientific_result_matches': same, 'operation': 'RECHECK_RETAINED_OBSERVED_RESPONSES', 'model_responses_rerun': False, 'scope': 'Rechecks retained input/response identities, content matching, finite oracle arithmetic and selected response fields. Does not regenerate model behavior or independently judge every author-scored semantic criterion.'})
        else:
            checks.append({'study': 'matched-receivers', 'exit_code': None, 'scientific_result_matches': False, 'operation': 'RECHECK_RETAINED_OBSERVED_RESPONSES', 'model_responses_rerun': False, 'scope': 'Required retained matched receiving study is missing from this successor edition.'})
    return checks

def self_test(root):
    controls = []
    trials = [
        ('missing direction', 'model/relations.json', lambda value: value.pop(), 'DIRECTION_POPULATION'),
        ('overstated access', 'model/sources.json', lambda value: value[0].update(access='FABRICATED_FULL_TEXT_ACCESS'), 'SOURCE_ACCESS_CORRESPONDENCE'),
    ]
    for name, file, mutate, code in trials:
        with tempfile.TemporaryDirectory(prefix='a3-public-control-') as directory:
            dest = Path(directory) / 'subject'
            shutil.copytree(root, dest)
            data = load(dest / file)
            mutate(data)
            (dest / file).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
            errors, _ = validate(dest, hashes=False)
            controls.append({'control': name, 'isolated_invariant': code, 'hash_checks': False, 'detected': any(error.startswith(code + ':') for error in errors)})
    with tempfile.TemporaryDirectory(prefix='a3-public-control-') as directory:
        dest = Path(directory) / 'subject'
        shutil.copytree(root, dest)
        (dest / 'A3-Knowledge-Design-Research.md').write_text((dest / 'A3-Knowledge-Design-Research.md').read_text() + '\nDELIBERATE ALTERATION\n')
        errors, _ = validate(dest)
        controls.append({'control': 'altered public report', 'isolated_invariant': 'HASH_MISMATCH', 'hash_checks': True, 'detected': any(error.startswith('HASH_MISMATCH:') for error in errors)})
    return controls

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', nargs='?', default='.')
    parser.add_argument('--reproduce', action='store_true')
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--output')
    args = parser.parse_args()
    root = Path(args.root).resolve()
    errors, scan = validate(root)
    result = {'status': 'PASS' if not errors else 'FAIL', 'scope': 'Recovery, public manifest, declared scientific identities, source/access correspondence, population and bounded private-locator scan; no independent review or publication acceptance', 'errors': errors, 'source_safety_pattern_scan': scan}
    if args.reproduce:
        result['reproduction'] = reproduce(root)
    if args.self_test:
        result['corrupted_copy_controls'] = self_test(root)
    okay = not errors and all(item['scientific_result_matches'] for item in result.get('reproduction', [])) and all(item['detected'] for item in result.get('corrupted_copy_controls', []))
    result['status'] = 'PASS' if okay else 'FAIL'
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.output:
        output = Path(args.output).resolve()
        if root == output or root in output.parents:
            raise SystemExit('Write validation receipts outside the immutable public edition.')
        output.write_text(text + '\n')
    sys.exit(0 if okay else 1)
