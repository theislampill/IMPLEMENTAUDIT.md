#!/usr/bin/env python3
"""Current explicit receiving-register consumer; no family fallback classifier."""
import argparse,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'methods'))
from receiving_registry import validate
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--global-core',type=Path,default=root)
ap.add_argument('--correction-dir',type=Path,help='Accepted for predecessor command compatibility; no selected-positive overlay is used to infer decisions.')
ap.add_argument('--baseline',type=Path,help='Legacy spelling: only this current package is a valid receiving baseline; exact former author utilities remain in the v2 dependency.')
ap.add_argument('--output-dir','--out',dest='output_dir',type=Path,required=True)
a=ap.parse_args();r,pairs=validate(a.global_core);a.output_dir.mkdir(parents=True,exist_ok=True)
if a.baseline and a.baseline.resolve()!=a.global_core.resolve().parent:raise ValueError('This current explicit-register consumer cannot regenerate a different historical subject; use its exact preserved dependency for historical authoring.')
(a.output_dir/'pair-accounting.json').write_text(json.dumps(pairs,ensure_ascii=False,indent=2)+'\n')
blocks=json.loads((a.global_core/'data/RELATION-BLOCKS.json').read_text())['blocks'];contracts=json.loads((a.global_core/'data/DIRECTIONAL-CONTRACTS.json').read_text())['contracts']
bids={p[o]['block_id'] for p in pairs for o in ['forward','reverse']};cids={c for p in pairs for o in ['forward','reverse'] for c in p[o]['contract_ids']}
(a.output_dir/'blocks.json').write_text(json.dumps([b for b in blocks if b['id'] in bids],ensure_ascii=False,indent=2)+'\n')
(a.output_dir/'contracts.json').write_text(json.dumps([c for c in contracts if c['id'] in cids],ensure_ascii=False,indent=2)+'\n')
(a.output_dir/'CURRENT-GENERATOR-REPLAY.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
