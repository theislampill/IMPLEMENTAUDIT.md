#!/usr/bin/env python3
"""Author preparation: receive literal operands; never alter predecessor subjects."""
import argparse, hashlib, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument('--predecessor-package', type=Path, required=True)
ap.add_argument('--native-inputs', type=Path, required=True)
args = ap.parse_args()
P = args.predecessor_package.resolve()
C = P / 'scientific-core'
def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(rel, pointer=''):
    p = P / rel
    value = read(p)
    for part in pointer.split('/')[1:]:
        part = part.replace('~1','/').replace('~0','~')
        value = value[int(part)] if isinstance(value,list) else value[part]
    return {'path':rel,'sha256':sha(p),'json_pointer':pointer,'value':value}

native = read(args.native_inputs)
canon = read(C/'data/CANONICAL-POPULATION.json')
inv = read(C/'corrections/qf01/operand-inventory.json')
contracts = read(C/'data/DIRECTIONAL-CONTRACTS.json')['contracts']
out = {
 'schema':'IMKE-S-v3-residual-actual-operands-v1',
 'role':'Author scientific correction; not a terminal judgment',
 'predecessor':'IMKE-S-AUTHOR-20261207-v2',
 'frozen_native_lane_receipt':{'path':'corrections/v3/native/INPUTS.json','sha256':sha(args.native_inputs)},
 'native_records':{x['id']:x['full_native_record'] for x in canon['claims'] if x['id'].startswith(('A1:','A2:'))},
 'native_record_receipt':{'path':'scientific-core/data/CANONICAL-POPULATION.json','sha256':sha(C/'data/CANONICAL-POPULATION.json')},
 'producers':native['producers'],
 'inventory':[{k:v for k,v in x.items() if k in ['id','source','type','source_operation','actual_source_output','native_map','native_consequence','independent_premises','evidence_ceiling','source_bindings','native_status']} for x in inv['producers_and_constructions']],
 'inventory_receipt':{'path':'scientific-core/corrections/qf01/operand-inventory.json','sha256':sha(C/'corrections/qf01/operand-inventory.json')},
 'before_pairs':read(C/'data/PAIR-ACCOUNTING.json')['pairs'],
 'before_pairs_receipt':{'path':'scientific-core/data/PAIR-ACCOUNTING.json','sha256':sha(C/'data/PAIR-ACCOUNTING.json')},
 'cases':{
  'S_inputs':receipt('scientific-core/studies/information_models/construction-inputs.json'),
  'S_results':receipt('scientific-core/studies/information_models/construction-results.json','/cases'),
  'other_inputs':receipt('proposed-public-edition/parents/A2/experiments/composite_receiving/other_ports/inputs.json'),
  'other_results':receipt('proposed-public-edition/parents/A2/experiments/composite_receiving/other_ports/results.json','/constructions'),
  'diagnosis_inputs':receipt('proposed-public-edition/parents/A2/experiments/composite_receiving/diagnosis/inputs.json'),
  'diagnosis_results':receipt('proposed-public-edition/parents/A2/experiments/composite_receiving/diagnosis/results.json'),
  'graph_inputs':receipt('proposed-public-edition/parents/A2/experiments/composite_receiving/graph/inputs.json'),
  'query_cost':receipt('proposed-public-edition/parents/A2/experiments/query_cost/results.json'),
  'S12_K11':receipt('scientific-core/data/DIRECTIONAL-CONTRACTS.json','/contracts/'+str(next(i for i,x in enumerate(contracts) if x['id']=='S12-K11'))),
 },
 'source_preservation':'Every source is read-only; outputs are new bounded receiving operations. No predecessor suite is rerun.',
}
(HERE/'INPUTS.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'input_sha256':sha(HERE/'INPUTS.json'),'A1_A2_native_records':len(out['native_records']),'producers':len(out['producers']),'inventory':len(out['inventory'])}))
