"""Affected generator replay against an immutable v1 source; writes only this lane.

This is a preparation replay, not an A1/A2/A3 study rerun. The live portable replay
is check_qf02.py; apply_overlay.py installs the authored corrections.
"""
from pathlib import Path
import json, shutil, subprocess, sys, difflib, hashlib

HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE.parents[1]/'baseline/IMKE-S-AUTHOR-20261206-v1'
IK=BASE/'scientific-core/studies/information_knowledge'
def exact(s,old,new):
    assert s.count(old)==1, (old[:100],s.count(old))
    return s.replace(old,new)

src=(IK/'receiving_cases.py').read_text()
new='from db15_receiving import receive_db15\n\n'+src
new=exact(new,'    q,u,w,a,k,d=CASES[source]','    if target == "A1:DB-15":\n        return receive_db15(source,target,locator)\n    q,u,w,a,k,d=CASES[source]')
bad=next(l for l in src.splitlines() if l.lstrip().startswith("'DB-15':({'evidence_combination_question'"))
new=exact(new,bad+'\n','')
(HERE/'receiving_cases.py').write_text(new)

src2=(IK/'build_pair_accounting.py').read_text()
new2=exact(src2,'from receiving_cases import CASES,receive','from receiving_cases import CASES,receive\nfrom db15_receiving import RETAINED_SOURCES,decorate_contract,decorate_block')
new2=exact(new2,"remove_members(REV,'DB-15','KM-P01',ALL3)","remove_members(REV,'DB-15','KM-P01',ALL3)\n# QF02: final source selection follows sixteen separately authored receiving decisions.\n# Old products and their material labels remain recoverable in the correction dossier.\nREV['DB-15']=' '.join(RETAINED_SOURCES)")
new2=exact(new2,'        contracts.append(c);members.append(cid);directions[(src,dst)]',
                      '        c=decorate_contract(c)\n        contracts.append(c);members.append(cid);directions[(src,dst)]')
new2=exact(new2,'    blocks.append(block)','    blocks.append(decorate_block(block))')
(HERE/'build_pair_accounting.py').write_text(new2)
diff=''.join(difflib.unified_diff(src.splitlines(True),new.splitlines(True),fromfile='v1/receiving_cases.py',tofile='v2/receiving_cases.py'))
diff+=''.join(difflib.unified_diff(src2.splitlines(True),new2.splitlines(True),fromfile='v1/build_pair_accounting.py',tofile='v2/build_pair_accounting.py'))
(HERE/'QF02-GENERATOR-PATCH.diff').write_text(diff)

replay=HERE/'_replay'; replay.mkdir(exist_ok=True)
for f in ['receiving_cases.py','build_pair_accounting.py','db15_receiving.py','QF02-MEMBER-DISPOSITIONS.json','QF02-OPERANDS.json']:
    shutil.copyfile(HERE/f,replay/f)
r=subprocess.run([sys.executable,str(replay/'build_pair_accounting.py')],cwd=BASE,capture_output=True,text=True)
if r.returncode: raise RuntimeError(r.stderr)
members=json.loads((HERE/'QF02-MEMBER-DISPOSITIONS.json').read_text())['members']
allowed={'IK:'+m['source']+'>A1:DB-15' for m in members}
receipt={'kind':'AFFECTED_SOURCE_GENERATOR_REPLAY_NOT_CONSTITUENT_REINVESTIGATION','stdout':r.stdout.strip(),'files':{},'all_opposite_contracts_unchanged':True}
for filename,key in [('contracts.json','id'),('pair-accounting.json','id'),('blocks.json','id')]:
    before=json.loads((IK/filename).read_text()); after=json.loads((replay/filename).read_text())
    bm={r[key]:r for r in before}; am={r[key]:r for r in after}
    changed=[k for k in sorted(bm.keys()|am.keys()) if bm.get(k)!=am.get(k)]
    receipt['files'][filename]={'before_count':len(before),'after_count':len(after),'changed_ids':changed,'new_ids':sorted(am.keys()-bm.keys()),'removed_ids':sorted(bm.keys()-am.keys())}
    if filename=='contracts.json':
        assert set(changed)==allowed,changed
        replacement=[am[k] for k in changed]
        (HERE/'QF02-REPLACEMENT-CONTRACTS.json').write_text(json.dumps(replacement,indent=2,ensure_ascii=False)+'\n')
        deltas=json.loads((HERE/'QF02-DIRECTIONAL-DELTAS.json').read_text())
        for d in deltas:
            updated=am[d['old_contract_id']]
            d['actual_received_output']=updated['actual_received_output']
            d['actual_receiving_analysis']=updated['QF02_receiving_analysis']
            d['replacement_contract_route']='QF02-REPLACEMENT-CONTRACTS.json#'+d['old_contract_id']
        (HERE/'QF02-DIRECTIONAL-DELTAS.json').write_text(json.dumps(deltas,indent=2,ensure_ascii=False)+'\n')
        for m in members: assert bm[m['opposite']['contract_id']]==am[m['opposite']['contract_id']]
    if filename=='pair-accounting.json':
        # Only three classifications change; thirteen receiving products are repaired without relabeling their statuses.
        assert len(changed)==3,changed
        pairs=[am[k] for k in changed]
        (HERE/'QF02-REPLACEMENT-PAIRS.json').write_text(json.dumps(pairs,indent=2)+'\n')
    if filename=='blocks.json':
        assert set(changed)=={'IK-A3-DB-15-material','IK-A3-DB-15-examined_unresolved'}
        (HERE/'QF02-REPLACEMENT-BLOCKS.json').write_text(json.dumps([am[k] for k in changed],indent=2,ensure_ascii=False)+'\n')
receipt['semantic_operands_unchanged']=json.loads((IK/'semantic-operands.json').read_text())==json.loads((replay/'semantic-operands.json').read_text())
assert receipt['semantic_operands_unchanged']
receipt['before_summary']=json.loads((IK/'pair-summary.json').read_text())
receipt['after_summary']=json.loads((replay/'pair-summary.json').read_text())
receipt['new_selection']=[m['source'] for m in members if m['new_status']=='material']
(HERE/'QF02-REPLAY-RECONCILIATION.json').write_text(json.dumps(receipt,indent=2)+'\n')
# Deliver only the affected products, not redundant complete generated ledgers.
shutil.rmtree(replay)
print(json.dumps({'changed_contracts':len(allowed),'changed_pair_statuses':3,'unchanged_opposites':16,'after_summary':receipt['after_summary']},indent=2))
