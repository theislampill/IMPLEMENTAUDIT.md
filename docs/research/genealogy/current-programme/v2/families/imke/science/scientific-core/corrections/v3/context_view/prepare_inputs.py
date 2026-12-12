#!/usr/bin/env python3
"""Receive literal C01/C02 inputs and native ports; write only this author lane."""
import argparse,hashlib,json
from pathlib import Path

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def main():
 a=argparse.ArgumentParser();a.add_argument('--baseline',type=Path,required=True);a.add_argument('--output',type=Path,default=Path(__file__).parent);p=a.parse_args();b=p.baseline/'scientific-core';out=p.output;out.mkdir(parents=True,exist_ok=True)
 ids=['A1:'+s for s in ['DB-07','IR-02','IR-05','IR-07','IR-08','AR-08','CI-01','DB-05','IR-09','DB-13','IR-10']]
 canon=read(b/'data/CANONICAL-POPULATION.json')['claims'];pairs=read(b/'data/PAIR-ACCOUNTING.json')['pairs'];inv=read(b/'corrections/qf01/operand-inventory.json')['producers_and_constructions'];con=read(b/'studies/information_models/construction-inputs.json');res=read(b/'studies/information_models/construction-results.json')
 recs=[]
 for rel,ptr in [('data/CANONICAL-POPULATION.json','/claims'),('data/PAIR-ACCOUNTING.json','/pairs'),('corrections/qf01/operand-inventory.json','/producers_and_constructions'),('studies/information_models/construction-inputs.json','/C01/records'),('studies/information_models/construction-results.json','/cases'),('studies/information_models/constructions.py','C01/C02 actual selection and completion definitions')]:recs.append({'path':'scientific-core/'+rel,'sha256':sha(b/rel),'json_pointer_or_scope':ptr})
 value={'schema':'IMKE-S-v3-context-view-inputs-1','role':'Bounded author receiving from literal existing S C01/C02; no native investigation rerun',
  'baseline_subject':'IMKE-S-AUTHOR-20261207-v2','baseline_core_manifest_sha256':sha(b/'SCIENCE-MANIFEST.json'),
  'records':con['C01']['records'],'original_C01':res['cases']['S12-C01'],'original_C02':res['cases']['S12-C02'],
  'inventory':[{**x,'source_bindings':[s for s in x['source_bindings'] if s['source'] in ids]} for x in inv if x['id'] in ['QF01_INVENTORY_S12-C01','QF01_INVENTORY_S12-C02']],
  'native_records':{x['id']:{'canonical_pointer':'/claims/'+str(i),'native_locator':x['native_locator'],'native_file_sha256':x['native_file_sha256'],'full_native_record':x['full_native_record']} for i,x in enumerate(canon) if x['id'] in ids+['A2:CMP-01']},
  'before_pairs':[x for x in pairs if x['left'] in ids and x['right']=='A2:CMP-01'],'source_receipts':recs,
  'carrier_definitions':{'H_boolean':'The exact two C02 finite completions already supplied: remove unavailable r3 from current version-2 rows and replace the one unknown reversible(r5) cell by the supplied False or True completion. These are formal compatible completions of represented rows, not new observations or complete external worlds.',
   'H_evidence':'The two actually supplied partial evidence states C01 and C02. q_evidence returns warranted FALSE when an actual available negative row is present, otherwise UNKNOWN on the existing undecided r5. Missing r3 is never assigned a false world-proposition value.',
   'pi':'The actual fixed ranking, version-2 qualification and top-two refill select the full literal rows r2,r4 on every displayed state. The selected rows include all their existing fields, not IDs alone.',
   'q_boolean':'Every snapshot in this complete finite represented current context is reversible. Same predicate on both native completions.',
   'q_evidence':'The warranted status of that same implication on the supplied partial represented evidence; codomain explicitly {FALSE,UNKNOWN} on H_evidence.',
   'separation':'The Boolean world-model question and evidence-status question are distinct total maps on distinct nonempty carriers. Neither is a universal external-world closure or an authority result.'}}
 assert len(value['before_pairs'])==11 and len(value['native_records'])==12
 write(out/'INPUTS.json',value);print(json.dumps({'source_roles':len(ids),'native_records':12,'receipts':len(recs)}))
if __name__=='__main__':main()
