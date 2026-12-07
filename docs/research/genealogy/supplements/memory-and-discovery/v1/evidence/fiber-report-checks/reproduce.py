"""Portable, standard-library-only replay of the pinned fiber report function.

Run with Python 3.10+ from any working directory. No network, LLM, scientific
simulation, full ScienceClaw execution, or IMPLEMENTAUDIT execution occurs.
Upstream source and bundled inputs are verified before loading or replay.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
PINNED_COMMIT = 'fd48c2fbe1f245abd1859a208edf6ec97cfb59a4'
PINNED_SOURCE_SHA256 = '787f737371f3bcab13fe2cb3dd8dbe43e13497e8ca07126d53064be4a10831a4'
ORIGINAL_ANGLES = [12, 18, 24, 31, 37, 43, 51, 58, 64, 72, 81, 93]
FORMULAS = {
    'strain': 'x = 0.01*i; i = 0,...,10; rounded to 5 decimal places',
    'original': 'stress = 2.5 + 118*x + 14*x*x; rounded to 5 decimal places',
    'constant': 'stress = 2.5',
    'symmetric': 'stress = 2.5 + 0.01*((i-5)**2 - 10); rounded to 5 decimal places',
    'original_angles_degrees': ORIGINAL_ANGLES,
    'isotropic_angles_degrees': list(range(0, 180, 15)),
    'length': '42 + 1.8*j + 4*sin(j); j = 1,...,12; rounded to 4 decimal places',
    'branch_degree': '1 + (j % 4); j = 1,...,12',
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data).hexdigest()


def csv_bytes(rows: list[dict]) -> bytes:
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode('utf-8')


def expected_inputs(case: dict) -> dict[str, bytes]:
    angles = list(range(0, 180, 15)) if case['case'] == 'isotropic-angles' else ORIGINAL_ANGLES
    fibers = [dict(fiber_id=j, orientation_deg=round(theta, 4),
                   length_um=round(42.0 + 1.8*j + 4.0*math.sin(j), 4),
                   branch_degree=1 + (j % 4))
              for j, theta in enumerate(angles, 1)]
    stress = []
    for i in range(11):
        x = i * 0.01
        if case['response_rule'] == 'original':
            y = 2.5 + 118*x + 14*x*x
        elif case['response_rule'] == 'constant':
            y = 2.5
        elif case['response_rule'] == 'symmetric':
            y = 2.5 + 0.01*((i-5)**2 - 10)
        else:
            raise RuntimeError('Unknown response formula')
        stress.append(dict(strain=round(x, 5), stress_kpa=round(y, 5)))
    return {'fiber_network_synthetic.csv': csv_bytes(fibers),
            'fiber_stress_strain_synthetic.csv': csv_bytes(stress)}


def verify_source(provenance: dict) -> dict[str, str]:
    require(provenance['upstream_commit'] == PINNED_COMMIT, 'Unexpected upstream commit')
    result = {}
    for entry in provenance['source_files']:
        data = (ROOT / entry['path']).read_bytes()
        require(sha256(data) == entry['sha256'], 'Source SHA-256 mismatch: ' + entry['path'])
        require(git_blob_sha(data) == entry['git_blob_sha'], 'Source Git blob mismatch: ' + entry['path'])
        result[entry['path']] = sha256(data)
    require(result['upstream/categoryscienceclaw/discovery_reports.py'] == PINNED_SOURCE_SHA256,
            'Unexpected reporting source')
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'replay-results.json',
                        help='Result JSON destination (default: replay-results.json beside this script)')
    args = parser.parse_args()
    provenance = json.loads((ROOT / 'provenance.json').read_text(encoding='utf-8'))
    source_before = verify_source(provenance)

    for case in provenance['cases']:
        formulas = expected_inputs(case)
        for entry in case['inputs']:
            path = ROOT / entry['path']
            data = path.read_bytes()
            require(sha256(data) == entry['sha256'], 'Input hash mismatch: ' + entry['path'])
            require(data == formulas[path.name], 'Input/formula mismatch: ' + entry['path'])

    # These three bundled upstream Python files use only the Python standard
    # library. Normal import executes their unchanged declarations; the probe
    # invokes only the report function below, never the full pipeline.
    sys.path.insert(0, str(ROOT / 'upstream'))
    from categoryscienceclaw.discovery_reports import _build_fiber

    results = []
    for case in provenance['cases']:
        run = ROOT / 'cases' / case['case'] / 'biomechanics_fiber_network'
        report = _build_fiber(run, {})
        diagnostics = report['candidate_models'][1]['diagnostics']
        gate = report['model_selection_gate']
        observed = dict(orientation_order=report['deeper_analysis']['orientation_order_parameter'],
                        stiffness=diagnostics['slope'], rss=diagnostics['rss'],
                        aic_delta=gate['scores']['delta_rejected_minus_accepted'],
                        gate=gate['decision'], model_status=report['candidate_models'][1]['status'])
        require(observed == case['expected'], 'Replay differs from reviewed reference: ' + case['case'])
        results.append(dict(case=case['case'], response_rule=case['response_rule'],
                            observed=observed, matches_reviewed_reference=True,
                            inputs=case['inputs'], report=report))
        print(json.dumps(dict(case=case['case'], **observed), sort_keys=True))

    require(results[0]['report']['model_selection_gate']['scores'] ==
            results[1]['report']['model_selection_gate']['scores'],
            'Changing orientations changed the reported AIC comparison')
    require(results[3]['observed']['rss'] > 0, 'Symmetric control has degenerate zero RSS')
    require(verify_source(provenance) == source_before, 'Replay modified upstream source')
    payload = dict(scope='Bounded unchanged upstream report-function replay; not full platform or scientific replication',
                   upstream_commit=PINNED_COMMIT,
                   source_hashes_before=source_before, source_hashes_after=source_before,
                   input_formulas=FORMULAS, all_four_match_reviewed_reference=True, results=results)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print('PASS: four bounded source-function conditions; exact source and input identities verified.')


if __name__ == '__main__':
    main()
