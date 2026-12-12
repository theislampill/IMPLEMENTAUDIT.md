"""Structural validator for the A1/A3 author branch; not scientific qualification."""
from pathlib import Path
import json,hashlib,re,copy
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ROOTS={'A1':ROOT/'inputs/A1-Information-Science-Author-Subject-v2/A1-Author-Subject-v2/scientific-core', 'A3':ROOT/'inputs/A3-L3-Frozen-Author-v3/A3-L3-author-v3'}
A=[x['id'] for x in json.loads((ROOTS['A1']/'research/integration/CANONICAL-CLAIMS.json').read_text())['claims']]
B=[x['id'] for x in json.loads((ROOTS['A3']/'model/properties.json').read_text())]
VALID={'material','bounded_no_material','examined_unresolved','not_examined'}
LOC_CACHE={}
def locate(loc):
    if loc in LOC_CACHE:return LOC_CACHE[loc]
    try:
        line,s=loc.split(':',1);p,_,frag=s.partition('#');f=ROOTS[line]/p
        if not f.is_file():raise ValueError('missing file')
        if frag.startswith('/'):
            x=json.loads(f.read_text())
            for k in frag[1:].split('/'):
                k=k.replace('~1','/').replace('~0','~')
                x=x[int(k)] if isinstance(x,list) else x[k]
        elif frag:
            def slug(s):return re.sub(r'[^\w\- ]','',s.lower()).replace(' ','-')
            heads=[slug(re.sub(r'^#+\s*','',l)) for l in f.read_text().splitlines() if l.startswith('#')]
            if frag not in heads:raise ValueError('heading anchor missing: '+frag)
        LOC_CACHE[loc]=None
    except Exception as e:LOC_CACHE[loc]=str(e)
    return LOC_CACHE[loc]

def check(pairs,blocks,contracts,check_locators=True):
    errors=[];bp={b['id']:b for b in blocks};cp={c['id']:c for c in contracts}
    expected={(f'A1:{a}',f'A3:{b}') for a in A for b in B}
    got={(p['left'],p['right']) for p in pairs}
    if got!=expected or len(pairs)!=len(expected):errors.append('pair population/uniqueness')
    if len(bp)!=len(blocks) or len(cp)!=len(contracts):errors.append('duplicate block/contract ID')
    if len(contracts)!=3360:errors.append('directional contract population')
    directions=set()
    for p in pairs:
        if p['id']!=p['left']+'|'+p['right']:errors.append('pair ID')
        for name,s,t in [('forward',p['left'],p['right']),('reverse',p['right'],p['left'])]:
            z=p[name]
            if z['status'] not in VALID:errors.append('status enum')
            if len(z['contract_ids'])!=1:errors.append('contract cardinality');continue
            c=cp.get(z['contract_ids'][0]);b=bp.get(z['block_id'])
            if c is None or b is None:errors.append('missing relation reference');continue
            directions.add((s,t))
            if (c['source'],c['target'],c['status'],c['block_id'])!=(s,t,z['status'],z['block_id']):errors.append('contract type/status correspondence')
            if s not in b['source_ids'] or t not in b['target_ids'] or c['id'] not in b['member_contract_ids'] or b['status']!=c['status']:errors.append('block membership/status')
            rev=cp.get(c['reverse_contract_id'])
            if rev is None or (rev['source'],rev['target'],rev['reverse_contract_id'])!=(t,s,c['id']):errors.append('reverse integrity')
            if c['status']=='material' and (not c.get('actual_received_output') or not c.get('source_case_model') or not c.get('consequence')):errors.append('missing actual receiving product')
            if c['status']!='material' and c.get('actual_received_output') is not None:errors.append('unsupported nonmaterial output credit')
            if not all(c.get(k) for k in ['source_operand','receiving_operation','guard','independent_premises','adverse_or_nontrigger','cost_and_cheaper_alternative','reentry']):errors.append('missing scoped relation field')
            if check_locators:
                for key in ['source_locator','target_locator','source_case_locator']:
                    e=locate(c[key])
                    if e:errors.append(key+' '+c[key]+' '+e)
    if len(directions)!=3360:errors.append('directional coverage')
    for b in blocks:
        if not all(b.get(k) for k in ['source_ids','target_ids','rationale','guard','evidence','source_locators','exceptions','reentry']):errors.append('block scope')
        members=[cp.get(i) for i in b['member_contract_ids']]
        if any(c is None for c in members):errors.append('block dangling member');continue
        if {(c['source'],c['target']) for c in members}!={(s,t) for s in b['source_ids'] for t in b['target_ids']}:errors.append('block Cartesian membership')
    return sorted(set(errors))

pairs=json.loads((HERE/'pair-accounting.json').read_text());blocks=json.loads((HERE/'blocks.json').read_text());contracts=json.loads((HERE/'contracts.json').read_text())
errors=check(pairs,blocks,contracts)
controls=[]
p=copy.deepcopy(pairs);p.pop();controls.append(('missing pair',bool(check(p,blocks,contracts,False))))
c=copy.deepcopy(contracts);c[0]['reverse_contract_id']='absent';controls.append(('corrupt reverse',bool(check(pairs,blocks,c,False))))
c=copy.deepcopy(contracts);next(x for x in c if x['status']=='material')['actual_received_output']=None;controls.append(('material without receiving product',bool(check(pairs,blocks,c,False))))
p=copy.deepcopy(pairs);p[0]['forward']['status']='UNRECOGNIZED';controls.append(('invalid status',bool(check(p,blocks,contracts,False))))
b=copy.deepcopy(blocks);b[0]['source_ids']=[];controls.append(('missing block member',bool(check(pairs,b,contracts,False))))
finite=json.loads((HERE/'finite-results.json').read_text())
program_sha=hashlib.sha256((HERE/'finite_cases.py').read_bytes()).hexdigest()
if finite['program_sha256']!=program_sha:errors.append('finite source/result hash mismatch')
result={'scope':'Branch structural correspondence and exact locator existence; no semantic or independent qualification','pair_count':len(pairs),'direction_count':len(contracts),'block_count':len(blocks),'status_counts':{s:sum(c['status']==s for c in contracts) for s in sorted(VALID)},'errors':errors,'corrupted_copy_controls':[{'corruption':n,'rejected':v} for n,v in controls],'finite_program_matches_recorded_result':finite['program_sha256']==program_sha,'success':not errors and all(v for _,v in controls)}
(HERE/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
raise SystemExit(0 if result['success'] else 1)
