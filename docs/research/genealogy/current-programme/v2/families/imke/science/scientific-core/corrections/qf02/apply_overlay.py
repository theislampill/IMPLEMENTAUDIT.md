"""Install only the authored QF02 IK replacements into a prepared successor core.

Usage: python apply_overlay.py /absolute/path/to/scientific-core
The caller must also deliver this complete correction directory at
scientific-core/corrections/qf02. Root owns aggregate propagation and freezing.
No inputs, constituent science, reviews or canonical target are modified.
"""
from pathlib import Path
import json, shutil, sys
from collections import Counter

HERE=Path(__file__).resolve().parent
def load(p): return json.loads(p.read_text())
def dump(p,x): p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def apply_overlay(core):
    core=Path(core).resolve(); ik=core/'studies/information_knowledge'
    assert ik.is_dir(),ik
    before=load(HERE/'QF02-BEFORE-CONTRACTS.json')
    expected={c['id']:c for c in before['receiving']}
    replacement=load(HERE/'QF02-REPLACEMENT-CONTRACTS.json')
    original=load(ik/'contracts.json'); byid={r['id']:r for r in original}
    for r in replacement:
        assert byid[r['id']]==expected[r['id']] or byid[r['id']]==r, 'Unexpected unreceived edit: '+r['id']
    for r in replacement: byid[r['id']]=r
    result=[byid[r['id']] for r in original]
    dump(ik/'contracts.json',result)
    for name,repl in [('pair-accounting.json','QF02-REPLACEMENT-PAIRS.json'),('blocks.json','QF02-REPLACEMENT-BLOCKS.json')]:
        rows=load(ik/name); changes={r['id']:r for r in load(HERE/repl)}
        assert set(changes)<=set(r['id'] for r in rows)
        dump(ik/name,[changes.get(r['id'],r) for r in rows])
    for name in ['receiving_cases.py','build_pair_accounting.py','db15_receiving.py']:
        shutil.copyfile(HERE/name,ik/name)
    pairs=load(ik/'pair-accounting.json'); summary=load(ik/'pair-summary.json')
    summary['statuses']=dict(Counter(c['status'] for c in result))
    summary['same_status_both_directions']=sum(p['forward']['status']==p['reverse']['status'] for p in pairs)
    summary['different_status_both_directions']=sum(p['forward']['status']!=p['reverse']['status'] for p in pairs)
    summary['QF02_correction']='corrections/qf02/QF02-REPLAY-RECONCILIATION.json'
    dump(ik/'pair-summary.json',summary)
    # Only additive lane-specific notes touch shared root files. These preserve
    # other correction lanes and all inherited native claim content.
    propagation=load(HERE/'QF02-PROPAGATION.json')
    for filename,field,notes in [
       ('S-CANDIDATES.json','candidates',propagation['candidates']),
       ('CONFIGURATIONS.json','configurations',propagation['configurations']),
       ('INQUIRY-COVERAGE.json','inquiries',propagation['inquiries']),
       ('DOCUMENTATION-DISPOSITIONS.json','dispositions',propagation['documentation'])]:
        path=core/'data'/filename
        d=load(path)
        for r in d[field]:
            if r['id'] in notes:r['QF02_reconsideration']=notes[r['id']]
        dump(path,d)
    path=core/'data/SOURCE-DEPENDENCE.json'; d=load(path)
    new={r['id']:r for r in propagation['source_dependence_groups']}
    d['groups']=[new.pop(r['id'],r) for r in d['groups']]+list(new.values())
    dump(path,d)
    path=core/'data/NEUTRAL-INTAKE.json'; d=load(path)
    members=load(HERE/'QF02-MEMBER-DISPOSITIONS.json')['members']; mm={m['source']:m for m in members}
    for r in d['base_and_internal_opportunities']:
        claim=r['scientific_claim']
        if claim in mm:
            m=mm[claim];r['QF02_receiving_disposition']={'direction':claim+' -> A1:DB-15','status':m['new_status'],'consequence':m['changed_consequence'],'source_retained':True,'full_route':'corrections/qf02/QF02-MEMBER-DISPOSITIONS.json#'+m['id']}
        elif claim=='A1:DB-15':
            r['QF02_receiving_disposition']={'instruction':'Receive the sixteen source-specific dispositions; purpose, authority, cost, roots, event predicates and conditional laws are distinct. Qualitative common-source restrictions require no numerical calibration.','full_route':'corrections/qf02/REPORT.md'}
    for r in d['S_opportunities']:
        candidate=r['scientific_candidate']
        if candidate in propagation['candidates']:r['QF02_reconsideration']=propagation['candidates'][candidate]
    assert len(d['base_and_internal_opportunities'])==128 and len(d['S_opportunities'])==16
    dump(path,d)
    return {'receiving_contracts_replaced':16,'pair_statuses_changed':3,'independently_assessed_opposites_preserved':16,'inherited_intake_traces':128,'S_opportunities':16,'independent_acceptance':False}
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit(__doc__)
    print(json.dumps(apply_overlay(sys.argv[1]),indent=2))
