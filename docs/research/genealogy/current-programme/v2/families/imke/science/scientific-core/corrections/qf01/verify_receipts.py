#!/usr/bin/env python3
"""Exact receiving receipt check; finite values are source-bound, not author assertions."""
import argparse,json,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();B=a.baseline;O=a.out;cache={};count=0;files=set();errors=[]
def get(path):
 if path not in cache:
  b=path.read_bytes();cache[path]=(hashlib.sha256(b).hexdigest(),json.loads(b))
 return cache[path]
def ptr(x,s):
 for k in s.strip('/').split('/') if s.strip('/') else []:x=x[int(k)] if isinstance(x,list) else x[k.replace('~1','/').replace('~0','~')]
 return x
def visit(x):
 global count
 if isinstance(x,dict):
  if set(['path','sha256','json_pointer','value'])<=set(x):
   f=B/x['path'];h,v=get(f);count+=1;files.add(str(f.relative_to(B)))
   if h!=x['sha256']:errors.append('sha:'+x['path'])
   if ptr(v,x['json_pointer'])!=x['value']:errors.append('value:'+x['path']+'#'+x['json_pointer'])
  for v in x.values():visit(v)
 elif isinstance(x,list):
  for v in x:visit(v)
for n in ['operand-inventory.json','directional-deltas.json']:visit(json.loads((O/n).read_text()))
records=json.loads((O/'affected-native-records.json').read_text());routes={'A1':B/'inputs/A1-Information-Science-Author-Subject-v2/A1-Author-Subject-v2/scientific-core','A2':B/'inputs/A2-Conceptual-Models-Author-v4/A2-Conceptual-Models-Author-v4'}
for id,c in records.items():
 alias,route=c['native_locator'].split(':',1);rel,pointer=route.split('#',1);f=routes[alias]/rel;h,v=get(f)
 if h!=c['native_file_sha256']:errors.append('native-hash:'+id)
 if ptr(v,pointer)!=c['full_native_record']:errors.append('native-body:'+id)
d=json.loads((O/'directional-deltas.json').read_text());s=json.loads((O/'causal-screening.json').read_text());assert sum(b['new_material_count'] for b in s['blocks'])==len(d['directions'])==74
out={'status':'PASS' if not errors else 'FAIL','role':'author_preparation_receipt_check','embedded_receipts_verified':count,'distinct_receipt_files':len(files),'native_source_records_verified':len(records),'causal_recovered_members':74,'errors':errors,'scope':'Exact source bytes and selected values, complete A1/A2 native bodies, and causal/ledger membership reconciliation. No requalification or independent scientific judgment.'};(O/'RECEIPT-VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out));assert not errors
