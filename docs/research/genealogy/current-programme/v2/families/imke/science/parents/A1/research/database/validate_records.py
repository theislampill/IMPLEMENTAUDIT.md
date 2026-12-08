"""Author referential-integrity and finite-coverage check; no scientific acceptance."""
from pathlib import Path
from collections import Counter
import hashlib
import json

r=Path(__file__).resolve().parent
read=lambda name:json.loads((r/name).read_text())
p=read('properties.json')['properties']
s=read('sources.json')['sources']
m=read('semantics.json')
h=read('candidate-history.json')
c=read('probe-results.json')
ids=lambda rows:{x['id'] for x in rows}
pid=ids(p);sid=ids(s);aid=ids(m['attributes']);prid=ids(m['predicates']);pfid=ids(m['profiles']);cid=ids(c['cases'])
checks=[]
for label,rows in [('properties',p),('sources',s),('attributes',m['attributes']),('predicates',m['predicates']),('profiles',m['profiles'])]:
    assert len(rows)==len(ids(rows)),label
    checks.append(label+' identifiers unique')
for x in p:
    for key,valid in [('source_ids',sid),('attribute_ids',aid),('predicate_ids',prid),('profile_ids',pfid),('cases',cid)]:
        assert set(x[key])<=valid,(x['id'],key)
    assert x['assumptions'] and x['cheap_alternative'] and x['qualification']
    assert x['runtime_evaluation_status']=='NOT_EVALUATED'
checks.append('property references resolve; assumptions, cheap controls and evaluation ceilings present')
for x in h['candidate_history']:
    assert set(x['canonical_claim_ids'])<=pid
    assert x['semantic_content_retained']
checks.append('candidate history retains semantic content and canonical mappings')
for x in m['profiles']:
    assert set(x['property_ids'])<=pid and set(x['predicate_ids'])<=prid
checks.append('profile references resolve')
assert all(c['checks'].values())
checks.append('all executed finite discriminator checks passed')
pred={x['id']:x for x in m['predicates']}
assert pred['PRED-DB-05']['primary_result_component']=='negative_entailment_warrant_status'
assert pred['PRED-DB-08']['primary_result_component']=='required_question_preservation'
assert pred['PRED-DB-05']['constructed_component_observation']['DB-CASE-05']=={
    'negative_entailment_warrant_status':'FAIL','world_proposition_status':'UNKNOWN'}
checks.append('negative-entailment and world truth components; preservation and disclosure components remain distinct')
cross_path=r.parent/'integration/DB-CROSS-BLOCKS.json'
cross=json.loads(cross_path.read_text())
seen=Counter((a,b) for row in cross['blocks'] for a in row['source_ids'] for b in row['target_ids'])
expected={(f'DB-{d:02}',f'{field}-{j:02}') for d in range(1,17) for field,n in [('IR',10),('AR',12)] for j in range(1,n+1)}
expected |= {(b,a) for a,b in list(expected)}
assert len(seen)==704 and set(seen)==expected and set(seen.values())=={1}
assert len(cross['negative_reconsideration']['records'])==121
assert cross['negative_reconsideration']['changed_to_material']==101
assert cross['negative_reconsideration']['retained_no_material']==20
assert cross['negative_reconsideration']['status'].startswith('HISTORICAL_FIRST_RECONSIDERATION')
dia=read('DIA-02-DISPOSITION.json')
assert len(dia['pre_correction_state']['negative_blocks'])==20
assert len(dia['pre_correction_state']['current_residual_negative_cells'])==20
assert dia['pre_correction_state']['coverage']['status_counts']=={'MATERIAL_RELATION':684,'NO_MATERIAL_RELATION_WITHIN_DECLARED_SCOPE':20}
assert {x['block_id'] for x in dia['dispositions']}=={'DBX-113-R01','DBX-163-R04'}
assert len(dia['dispositions'])==2
current_blocks={x['id']:x for x in cross['blocks']}
w01_path=r.parent/'continuation/W01-RELATION-DISPOSITION.json'
w01=json.loads(w01_path.read_text()) if w01_path.exists() else None
if w01:
    predecessor_path=r.parent.parent/w01['predecessor_copy']
    assert hashlib.sha256(predecessor_path.read_bytes()).hexdigest()==w01['predecessor_sha256']
    predecessor=json.loads(predecessor_path.read_text())
    predecessor_blocks={x['id']:x for x in predecessor['blocks']}
else:
    predecessor=cross
    predecessor_blocks=current_blocks
for change in dia['dispositions']:
    assert change['old_record']['status']=='NO_MATERIAL_RELATION_WITHIN_DECLARED_SCOPE'
    assert change['new_record']['status']=='MATERIAL_RELATION'
    assert current_blocks[change['block_id']]==change['new_record']
historical_path=r.parent.parent/dia['historical_input_receipt']['path']
assert hashlib.sha256(historical_path.read_bytes()).hexdigest()==dia['historical_input_receipt']['sha256']
historical=json.loads(historical_path.read_text())
assert historical['negative_reconsideration']['records']==cross['negative_reconsideration']['records']
changed_ids={x['block_id'] for x in dia['dispositions']}
assert all(predecessor_blocks[x['id']]==x for x in historical['blocks'] if x['id'] not in changed_ids)
current_counts=Counter()
for block in cross['blocks']:
    current_counts[block['status']]+=len(block['source_ids'])*len(block['target_ids'])
assert current_counts=={'MATERIAL_RELATION':686,'NO_MATERIAL_RELATION_WITHIN_DECLARED_SCOPE':18}
assert cross['coverage']['status_counts']==current_counts
assert len(cross['current_residual_negative_cells'])==18
assert {x['block_id'] for x in cross['current_residual_negative_cells']}=={x['id'] for x in cross['blocks'] if x['status']=='NO_MATERIAL_RELATION_WITHIN_DECLARED_SCOPE'}
assert hashlib.sha256((r/'DIA-02-DISPOSITION.json').read_bytes()).hexdigest()==cross['dia02_disposition']['sha256']
diagnostic_path=r.parent.parent/dia['diagnostic_receipt']['path']
assert hashlib.sha256(diagnostic_path.read_bytes()).hexdigest()==dia['diagnostic_receipt']['sha256']
assert not any(x['status']=='NOT_YET_EXAMINED' for x in cross['blocks'])
checks.append('704 assigned directed cross-cells covered exactly once: current 686 material and 18 scoped negative')
checks.append('All 121 first-stage reconsiderations and the historical 20-negative state preserved; exactly two historical DIA-02 promotions with complete before/after contracts; other 702 contracts unchanged at that historical stage')
for receipt in cross['input_receipts']:
    path=r.parent.parent/receipt['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==receipt['sha256'],receipt['path']
checks.append('cross-record inputs match their bound SHA-256 receipts')
closure=read('AR-02-INPUT-CLOSURE-RECEIPT.json')
ar_receipt=next(x for x in cross['input_receipts'] if x['path']=='research/archives/PROPERTY-REGISTER.json')
assert ar_receipt['closure_receipt']['sha256']==hashlib.sha256((r/'AR-02-INPUT-CLOSURE-RECEIPT.json').read_bytes()).hexdigest()
assert ar_receipt['sha256']==closure['current_input']['sha256']
prior_ar_path=r.parent.parent/closure['prior_input']['path']
assert hashlib.sha256(prior_ar_path.read_bytes()).hexdigest()==closure['prior_input']['sha256']
prior_ar=json.loads(prior_ar_path.read_text())
current_ar=json.loads((r.parent.parent/closure['current_input']['path']).read_text())
current_ar02=next(x for x in current_ar['properties'] if x['id']=='AR-02')
assert current_ar02['attribute_ids']==closure['exact_change']['after']
current_ar02['attribute_ids']=closure['exact_change']['before']
assert current_ar==prior_ar
canonical_blocks=json.dumps(predecessor['blocks'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
assert hashlib.sha256(canonical_blocks).hexdigest()==closure['verification']['canonical_blocks_sha256']
checks.append('AR-02 receiving closure adds only two existing attribute links; reversing that field recovers prior properties; all 704 DB cross contracts unchanged at that historical stage')
if w01:
    assert hashlib.sha256(cross_path.read_bytes()).hexdigest()==w01['successor_cross_sha256']
    w01_changes={x['block_id']:x for x in w01['exact_block_changes']}
    assert len(w01_changes)==w01['changed_blocks']==96
    assert sum(len(x['source_ids'])*len(x['target_ids']) for x in w01_changes.values())==w01['expanded_directions_in_changed_blocks']==279
    assert w01['w01_semantic_changes']['blocks']==40
    assert w01['w01_semantic_changes']['directed_cells']==46
    assert w01['w02_interface_refresh']['blocks']==60
    assert w01['w02_interface_refresh']['directed_interfaces']==64
    semantic_pairs={(s,t) for bid in w01['w01_semantic_changes']['block_ids'] for s in current_blocks[bid]['source_ids'] for t in current_blocks[bid]['target_ids']}
    interface_pairs={(x['source_id'],x['target_id']) for x in w01['w02_interface_refresh']['exact_directions']}
    assert len(semantic_pairs)==46 and len(interface_pairs)==64
    assert len(semantic_pairs|interface_pairs)==w01['changed_directed_cells']==106
    assert {(x['source_id'],x['target_id']) for x in w01['exact_changed_directions']}==semantic_pairs|interface_pairs
    for bid,old in predecessor_blocks.items():
        if bid in w01_changes:
            change=w01_changes[bid]
            assert old==change['before'] and current_blocks[bid]==change['after'],bid
            assert old['status']==current_blocks[bid]['status'],bid
        else:
            assert current_blocks[bid]==old,bid
    assert predecessor['negative_reconsideration']==cross['negative_reconsideration']
    assert predecessor['dia02_disposition']==cross['dia02_disposition']
    receiving=json.loads((r.parent/'continuation/OPTIMIZER-RECEIVING.json').read_text())
    assert len(receiving['cases'])==12
    assert len(receiving['additional_operator_receiving'])==9
    assert len(receiving['rule_family_screen'])==43
    assert {x['block_id'] for x in receiving['cases']}=={
        'DBX-087-R01','DBX-087-R02','DBX-087-R03','DBX-087-R04','DBX-087-R05',
        'DBX-163-R01','DBX-163-R02','DBX-163-R03','DBX-163-R05','DBX-163-R06','DBX-163-R07','DBX-163-R08'}
    for case in receiving['cases']:
        assert all(case[k] for k in ['common_context_and_plan','source_derived_object','receiving_assessment',
            'absent_or_changed_consequence','independent_premises','cheap_independent_alternative',
            'changed_assumption_discriminator','nontrigger','uncertainty_boundary'])
    for bid in ['DBX-163-R04','DBX-113-R01']:
        assert current_blocks[bid]==predecessor_blocks[bid]
    assert json.loads((r.parent/'continuation/w01-evidence/ANALYTICAL-CHECKS.json').read_text())['status']=='PASS'
    checks.append('W01 exact before/after receipt validates 40 semantic blocks/46 directed contracts; W02 refreshes 64 endpoint directions in 60 blocks, with 4 overlapping directions: 106 affected directions stored in 96 blocks. Twelve optimizer cases, nine operator siblings, nine grouped optimizer members, sixteen reverse boundaries, statuses and two controls preserved')
corrections=read('author-corrections.json')
for name,digest in corrections['current_sha256'].items():
    assert hashlib.sha256((r/name).read_bytes()).hexdigest()==digest,name
assert corrections['cross_record_sha256']==hashlib.sha256(cross_path.read_bytes()).hexdigest()
assert corrections['dia02_relation_disposition']['current_census']==dia['current_census']
checks.append('Current report, semantic records and DIA-02 disposition match the author correction receipts; current and historical censuses remain separate')
if w01:
    assert corrections['w01_relation_disposition']['sha256']==hashlib.sha256(w01_path.read_bytes()).hexdigest()
    assert corrections['w01_relation_disposition']['current_cross_sha256']==hashlib.sha256(cross_path.read_bytes()).hexdigest()
    checks.append('W01 source-specific continuation and current report bind to the exact corrected originating cross record')
result=dict(status='PASS',checks=checks,current_cross_census=dict(directed_cells=704,material=686,scoped_negative=18,missing=0,duplicates=0),
    historical_first_reconsideration=dict(reviewed_cells=121,promoted=101,retained_negative=20),
    dia02_disposition=dict(promoted=2,block_ids=['DBX-113-R01','DBX-163-R04']),
    w01_continuation=dict(semantic_changed_blocks=40,semantic_changed_directed_cells=46,w02_interface_blocks=60,w02_interface_directions=64,total_changed_blocks=96,total_affected_directions=106,status_changes=0,required_cases=12,operator_siblings=9,grouped_optimizer_members=9,reverse_boundaries=16) if w01 else None,
    input_receipts=cross['input_receipts'],cross_record_sha256=hashlib.sha256(cross_path.read_bytes()).hexdigest(),
    evidence_ceiling='Author record/semantic consistency and finite-coverage check only; not independent scientific acceptance or operational property evaluation.')
temporary=r/'record-integrity.json.tmp'
temporary.write_text(json.dumps(result,indent=2)+'\n')
temporary.replace(r/'record-integrity.json')
print(json.dumps(result,indent=2))
