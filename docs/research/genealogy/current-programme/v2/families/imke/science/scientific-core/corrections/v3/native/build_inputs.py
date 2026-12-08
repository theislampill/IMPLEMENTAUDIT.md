#!/usr/bin/env python3
"""Receive already admitted native values; never edit a qualified or frozen input."""
import argparse,hashlib,json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--predecessor-package',type=Path,required=True,help='Exact received IMKE-S-AUTHOR-20261207-v2 package root, with public native parents present.')
args=ap.parse_args()
V2=args.predecessor_package.resolve()
C=V2/'scientific-core'

def read(path): return json.loads(path.read_text())
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def point(v,pointer):
    for bit in pointer.strip('/').split('/') if pointer else []:
        bit=bit.replace('~1','/').replace('~0','~')
        v=v[int(bit)] if isinstance(v,list) else v[bit]
    return v
def receipt(path,pointer):
    p=V2/path
    return {'path':path,'json_pointer':pointer,'sha256':sha(p),'value':point(read(p),pointer)}

native=[]
for family,path,key in [('A1','proposed-public-edition/parents/A1/research/integration/CANONICAL-CLAIMS.json','claims'),('A2','proposed-public-edition/parents/A2/data/registry.json','properties')]:
    values=read(V2/path)[key]
    for i,v in enumerate(values):
        if family=='A2' or v['id'] in ['DB-01','DB-07','AR-01','AR-06','AR-07','AR-09','CI-02']:
            native.append({'claim_id':family+':'+v['id'],**receipt(path,f'/{key}/{i}')})

inventory=read(C/'corrections/qf01/operand-inventory.json')['producers_and_constructions']
producers=[]
for p in inventory:
    if p.get('source','').startswith('A2:'):
        keep=['id','source','source_operation','actual_source_output','independent_arguments','native_map','native_consequence','independent_premises','evidence_ceiling','construction_ids','native_status','finite_receivings']
        item={k:p[k] for k in keep if k in p}
        item['native_role_receipt']={k:p['native_receipt'][k] for k in ['path','sha256','json_pointer']}
        item['native_role_receipt']['value']=point(read(V2/p['native_receipt']['path']),p['native_receipt']['json_pointer'])
        assert sha(V2/p['native_receipt']['path'])==p['native_receipt']['sha256']
        item['finite_native_receipts']=[]
        for f in p['finite_receivings']:
            r=receipt(f['source_path'],f['pointer'])
            assert r['sha256']==f['source_sha256']
            rv=r['value']
            assert rv.get('domain',rv.get('H'))==f['carrier']
            assert rv.get('pi',rv.get('projection'))==f['projection']
            assert rv.get('q',rv.get('question'))==f['question']
            item['finite_native_receipts'].append(r)
        producers.append(item)

s_receipts=[receipt('scientific-core/studies/information_models/construction-inputs.json','/'+k) for k in ['C04','C05','C06']]
s_receipts += [receipt('scientific-core/studies/information_models/construction-results.json','/cases/'+k) for k in ['S12-C04','S12-C05','S12-C06','S12-C08']]
constructed=read(C/'corrections/qf01/constructive-receiving-results.json')['cases']
for i,x in enumerate(constructed):
    if x['id']=='QF01_C02':s_receipts.append(receipt('scientific-core/corrections/qf01/constructive-receiving-results.json',f'/cases/{i}'))
native_cases={k:receipt('proposed-public-edition/parents/A2/experiments/composite_receiving/other_ports/results.json','/constructions/'+k) for k in ['OP01','OP02','OP08','OP09','OP14']}
native_cases['diagnosis']=receipt('proposed-public-edition/parents/A2/experiments/composite_receiving/diagnosis/results.json','/cache_receiving')
native_cases['migration_old_models']=receipt('proposed-public-edition/parents/A2/experiments/composite_receiving/other_ports/inputs.json','/migration_old_models_literal')
orig_contracts=read(C/'data/DIRECTIONAL-CONTRACTS.json')['contracts']
contracts=[x for x in orig_contracts if x['id'] in ['S12-K01','S12-K02','S12-K04','S12-K06','S12-K07','S12-K08','S12-K11','S12-K20','S12-K21','S12-K22']]
allpairs=read(C/'data/PAIR-ACCOUNTING.json')['pairs']
pairs=[x for x in allpairs if x['left'] in ['A1:DB-01','A1:DB-07','A1:AR-01','A1:AR-06','A1:AR-07','A1:AR-09','A1:CI-02'] and x['right'].startswith('A2:')]
out={'schema':'IMKE-S-v3-native-receiving-inputs-1','predecessor_subject':'IMKE-S-AUTHOR-20261207-v2','predecessor_core_manifest_sha256':sha(C/'SCIENCE-MANIFEST.json'),'receiving_scope':'Actual scientific-role and native query/context/decoder inputs for the residual QF01 cause; no constituent experiment or terminal qualification repeated.','native_records':native,'producers':producers,'S_receipts':s_receipts,'native_cases':native_cases,'preserved_contracts':contracts,'prior_pairs':pairs,'operand_inventory_receipt':{'path':'scientific-core/corrections/qf01/operand-inventory.json','sha256':sha(C/'corrections/qf01/operand-inventory.json')},'occurrence_source_bindings':[x for x in inventory if x['id'] in ['QF01_INVENTORY_S12-C04','QF01_INVENTORY_S12-C08']]}
(HERE/'INPUTS.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'native_properties':len(native),'A2_producers':len(producers),'finite_native_receipts':sum(len(x['finite_native_receipts']) for x in producers),'S_receipts':len(s_receipts),'input_sha256':sha(HERE/'INPUTS.json')}))
