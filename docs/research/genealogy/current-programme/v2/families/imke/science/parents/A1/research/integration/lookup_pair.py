#!/usr/bin/env python3
"""Recover a directional claim pair and its separately assessed reverse. Stdlib only."""
from pathlib import Path
import json,argparse
p=Path(__file__).resolve().parent
a=argparse.ArgumentParser();a.add_argument('source');a.add_argument('target');args=a.parse_args()
claims={x['id']:x for x in json.loads((p/'CANONICAL-CLAIMS.json').read_text())['claims']}
blocks={x['id']:x for x in json.loads((p/'PAIR-BLOCKS.json').read_text())['blocks']}
pairs={(x['source_id'],x['target_id']):x for x in json.loads((p/'PAIR-LEDGER.json').read_text())['records']}
for src,dst in [(args.source,args.target),(args.target,args.source)]:
 if src not in claims or dst not in claims:raise SystemExit('Unknown claim identity')
 if (src,dst) not in pairs:
  print(json.dumps({'source':src,'target':dst,'eligible':False,'reason':'Same identity or no differing constituent memberships; selected within-field relations are separately recorded.'},indent=2));continue
 row=pairs[(src,dst)];block=blocks[row['block_id']]
 print(json.dumps({'source':claims[src],'target':claims[dst],'directional_disposition':row,'semantic_block':block},indent=2,ensure_ascii=False))
