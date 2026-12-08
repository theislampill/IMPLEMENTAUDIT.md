#!/usr/bin/env python3
"""Check local public-candidate recovery; no scientific or publication verdict."""
import json,hashlib,sys,itertools
from pathlib import Path,PurePosixPath
R=Path(__file__).resolve().parent
def main():
    errors=[];m=json.loads((R/'PUBLIC-MANIFEST.json').read_text());seen=set()
    for x in m['files']:
        p=x['path'];q=PurePosixPath(p)
        if q.is_absolute() or '..' in q.parts or p in seen or str(q)!=p:errors.append('unsafe_or_duplicate_path:'+p);continue
        seen.add(p);f=R/p
        if not f.is_file() or f.is_symlink():errors.append('missing_or_link:'+p);continue
        if f.stat().st_size!=x['bytes'] or hashlib.sha256(f.read_bytes()).hexdigest()!=x['sha256']:errors.append('byte_identity:'+p)
    actual={p.relative_to(R).as_posix() for p in R.rglob('*') if p.is_file() and p.name!='PUBLIC-MANIFEST.json'}
    if seen!=actual:errors.append('inventory_mismatch')
    d=json.loads((R/'data/registry.json').read_text());rel=json.loads((R/'data/relations.json').read_text())
    ids=[x['id'] for k,v in d.items() if isinstance(v,list) for x in v if isinstance(x,dict) and 'id' in x]
    if len(ids)!=len(set(ids)):errors.append('duplicate_record_id')
    props={p['id']:p for p in d['properties']}
    for c in d['candidates']:
        if not c['representative_ids'] or not set(c['representative_ids'])<=set(props):errors.append('candidate_route:'+c['id'])
    pairs={tuple(sorted((a,b))) for a,b in itertools.combinations(props,2) if any(x!=y for x in props[a]['disciplines'] for y in props[b]['disciplines'])}
    if pairs!={tuple(p['members']) for p in rel['eligible_pairs']}:errors.append('pair_universe')
    expected={(a,b) for a,b in pairs}|{(b,a) for a,b in pairs}
    if expected!={(p['source_id'],p['target_id']) for p in rel['directions']}:errors.append('direction_universe')
    status=json.loads((R/'EDITION-STATUS.json').read_text())
    if status['publication_authorized'] or status['destination_delivery']!='NOT_PERFORMED':errors.append('unexpected_publication_claim')
    print(json.dumps({'status':'PASS' if not errors else 'FAIL','errors':errors,'members':len(seen),'properties':len(props),'eligible_pairs':len(pairs),'directions':len(expected),'scope':'Local byte/reference recovery only. Independent scientific/public fidelity/source-safety and publication authority remain pending.'},indent=2))
    return bool(errors)
if __name__=='__main__':raise SystemExit(main())
