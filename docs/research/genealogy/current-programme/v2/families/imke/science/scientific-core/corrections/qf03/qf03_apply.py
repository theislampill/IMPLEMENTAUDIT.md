#!/usr/bin/env python3
"""Focused QF03 integration. Uses explicit authored evidence, never generic echoes.

At final location scientific-core/corrections/qf03/, call apply_overlay(core).
Only the models_knowledge branch's 19 reverse records/blocks are corrected here.
Root must regenerate global ledgers/public correspondence/manifests afterwards.
"""
import copy, hashlib, json
from pathlib import Path
HERE=Path(__file__).resolve().parent

def load_delta():return json.loads((HERE/'directional-deltas.json').read_text())

def receiver_result(pid):
    """Replacement for the causal partial_result DSR-P08 reverse branch.

    No A2 consequence is accepted as its own independently supplied A3 product.
    An unsupported member yields None, and the overlay narrows its status.
    """
    target=pid if pid.startswith('A2:') else 'A2:'+pid
    matches=[x for x in load_delta()['directions'] if x['target']==target]
    if not matches:return None
    d=matches[0]
    if d['new_status']!='material':return None
    required=['actual_source_product','interpretation_mapping_and_receiving_operation','actual_output','changed_consequence']
    if not all(d.get(k) for k in required):raise ValueError('Incomplete actual QF03 receiving product: '+target)
    if d['changed_consequence']==d['causal_copy_check']['a2_content']:
        raise ValueError('Unchanged A2 consequence cannot establish independent A3 return')
    return {'type':'Independently supplied A3 policy product received by a new S analytical operation',
            'carrier_binding':d['carrier'],'established_or_constraining_content':d['changed_consequence'],
            'actual_source_product':d['actual_source_product'],'actual_output':d['actual_output'],
            'receiving_use':d['interpretation_mapping_and_receiving_operation'],
            'independent_requirements_retained':d['independent_premises'],
            'comparison_retained':d['sufficient_cheap_alternative'],
            'source_evidence':d['canonical_evidence_path'],
            'result_scope':d['evidence_ceiling']}

def member(d):
    return {'a2_id':d['target'],
      'semantic_binding_ref':'corrections/qf03/directional-deltas.json#id='+d['id'],
      'old_a2_semantic_binding_preserved':'studies/models_knowledge/a2-semantic-bindings.json#id='+d['target'],
      'old_product_disposition':d['old_claim_disposition'],
      'actual_operand':d['actual_source_product'],
      'a2_task_operation':d['interpretation_mapping_and_receiving_operation'],
      'consequence_or_discriminator':d['changed_consequence'],
      'independent_premises':d['independent_premises'],
      'cheaper_alternative':d['sufficient_cheap_alternative'],
      'contract_id':d['new_contract_ids'][0] if d['new_contract_ids'] else None,
      'receiver_output':receiver_result(d['target']),
      'missing_receiving_operation':d.get('missing_mapping_or_operation'),
      'reentry':d['reentry'],'source_evidence_ceiling':d['evidence_ceiling']}

def apply_records(pairs,blocks,contracts,rowstats,meta):
    """Mutate supplied current branch objects, preserving all unrelated records."""
    delta=load_delta(); ds=delta['directions']; lookup={x['pair_id']:x for x in ds}
    before=copy.deepcopy(pairs); before_contracts=copy.deepcopy(contracts)
    old_control=copy.deepcopy(next(x for x in pairs if x['id']=='A2:FCA-01|A3:C-P02'))
    for pair in pairs:
        if pair['id'] not in lookup:continue
        d=lookup[pair['id']]
        assert pair['forward']==d['opposite']['unchanged_pair_record']
        assert pair['reverse']['status'] in [d['old_status'],d['new_status']]
        pair['reverse']={'status':d['new_status'],'block_id':d['new_block_id'],'contract_ids':d['new_contract_ids']}
    # Superseded exact block is preserved in the immutable baseline receipt.
    retired={'MK-B-DSR-P08-R-M','MK-QF03-DSR-P08-R-M','MK-QF03-DSR-P08-R-U'}
    blocks[:]=[b for b in blocks if b['id'] not in retired]
    # A replay using the corrected material_members selection places the eight
    # narrowed members in the generator's original U block before this overlay.
    # Move those exact records to their explicit corrected block, rather than
    # leaving duplicate membership in both old and new blocks.
    affected_targets={d['target'] for d in ds}
    for b in blocks:
        if b.get('direction')=='A3→A2' and b.get('source_ids')==['A3:DSR-P08']:
            b['target_ids']=[x for x in b['target_ids'] if x not in affected_targets]
            b['member_bindings']=[x for x in b['member_bindings'] if x['a2_id'] not in affected_targets]
    blocks[:]=[b for b in blocks if b['source_ids'] and b['target_ids']]
    for status,suffix in [('material','M'),('examined_unresolved','U')]:
        selected=[d for d in ds if d['new_status']==status]
        blocks.append({'id':'MK-QF03-DSR-P08-R-'+suffix,'direction':'A3→A2','status':status,
          'source_ids':['A3:DSR-P08'],'target_ids':[d['target'] for d in selected],
          'rationale':'Receive independently supplied DSR-W01/W05 policy products through the exact new S member operations, or retain the particular missing carrier map.',
          'direction_argument':'Resolve the actual A3 product, literal mapping, receiving output and changed consequence separately for each member; do not return unchanged A2 content.',
          'guard':'An additional source product and consequential target operation are required. Source completion of the whole receiver is not required.',
          'disposition_argument':'All nineteen old echo products are withdrawn; new scoped constructions support eleven material returns and eight current unresolved ports.',
          'evidence':['corrections/qf03/directional-deltas.json','corrections/qf03/policy-inputs.json','corrections/qf03/policy-results.json'],
          'source_locators':[d['source_native_locator'] for d in selected[:1]]+[d['receiver_native_locator'] for d in selected],
          'member_bindings':[member(d) for d in selected],
          'reentry':'Member-specific missing adapter/criterion, changed workload/identity/dictionary or evidence cost; see retained reentry fields.',
          'exceptions':'No whole-target qualification, empirical effect, global policy optimum or unlisted source mapping.',
          'binding_resolution':'Full member-specific products, premises and alternatives in corrections/qf03/directional-deltas.json; original A2 dossiers remain historical source material.',
          'author_note':'S author correction; independent terminal acceptance remains separate.'})
    newids={x['id'] for x in delta['contracts']}
    contracts[:]=[c for c in contracts if c['id'] not in newids]+copy.deepcopy(delta['contracts'])
    # MK-C07 remains valid for its other uses; its generic return is narrowed.
    c07=next(c for c in contracts if c['id']=='MK-C07')
    c07['qf03_scope_correction']={
      'retained':'All existing A2-to-A3 candidate/constraint/failed-variant forwards and separately supported uses.',
      'withdrawn':'The DSR-P08 reverse claim cannot be established by returning the A2 result unchanged.',
      'replacement':'The eleven distinct reverse products use MK-QF03-R-* contracts; eight target-specific adapters remain unresolved.',
      'evidence':'corrections/qf03/directional-deltas.json'}
    counts={s:sum(p[d]['status']==s for p in pairs for d in ['forward','reverse'])
            for s in ['material','examined_unresolved','bounded_no_material','not_examined']}
    meta['direction_status_counts']=counts
    meta['QF03_correction']={'affected_directions':19,'withdrawn_old_products':19,'replacement_material':11,'examined_unresolved':8,
                            'evidence':'corrections/qf03/directional-deltas.json'}
    row=next(r for r in rowstats if r['a3_id']=='A3:DSR-P08')
    row['reverse']={s:sum(p['reverse']['status']==s for p in pairs if p['right']=='A3:DSR-P08')
                    for s in ['material','examined_unresolved','bounded_no_material']}
    row['reverse']={s:n for s,n in row['reverse'].items() if n}
    after_byid={x['id']:x for x in pairs}
    for old in before:
        new=after_byid[old['id']]
        assert old['forward']==new['forward']
        if old['id'] not in lookup:assert old==new
    assert next(p for p in pairs if p['id']=='A2:FCA-01|A3:C-P02')==old_control
    assert len(pairs)==1840
    for p in pairs:
        for dr in ['forward','reverse']:
            b=next(b for b in blocks if b['id']==p[dr]['block_id'])
            assert p[dr]['status']==b['status']
    reverse_members=[target for b in blocks if b.get('direction')=='A3→A2' and b.get('source_ids')==['A3:DSR-P08'] for target in b['target_ids']]
    assert len(reverse_members)==46 and len(set(reverse_members))==46
    return {'pairs':len(pairs),'direction_status_counts':counts,'changed_reverse_records':19,
            'all_forward_records_unchanged':True,'all_other_pair_records_unchanged':True,
            'C_P02_FCA01_control_unchanged':True,'source_product_claims_withdrawn':19}

def verify_native_sources(core):
    root=Path(core).resolve().parent
    receipt=json.loads((HERE/'baseline-receipt.json').read_text())
    verified=[]
    for f in receipt['files']:
        if not f['path'].startswith('inputs/'):continue
        path=root/f['path'];actual=hashlib.sha256(path.read_bytes()).hexdigest()
        assert actual==f['sha256'],str(path)+' source digest mismatch'
        verified.append({'path':f['path'],'sha256':actual})
    return verified

def correct_generator_text(original):
    """Install just the causal correction, preserving any unrelated source edits."""
    if 'from qf03_apply import receiver_result as qf03_receiver_result' in original:
        assert 'qf03_apply_records(pairs,blocks,qf03_contracts,rowstats,meta)' in original
        assert "return qf03_receiver_result(pid)" in original
        return original
    definition='def partial_result(aid,pid,direction):\n'
    assert original.count(definition)==1,'Cannot locate the exact causal product function'
    new=original.replace(definition,
        "# QF03: independent A3 products are supplied by the focused corrected receiver.\n"
        "import sys\nsys.path.insert(0,str(BASE/'corrections/qf03'))\n"
        "from qf03_apply import receiver_result as qf03_receiver_result, apply_records as qf03_apply_records\n\n"
        "def partial_result(aid,pid,direction):\n"
        "    if aid=='DSR-P08' and direction=='reverse':\n"
        "        return qf03_receiver_result(pid)\n")
    anchor="for filename,obj in [('pair-accounting.json'"
    assert new.count(anchor)==1,'Cannot locate final accounting serialization'
    return new.replace(anchor,
        "# Apply exact QF03 classifications, products and contracts after compacting.\n"
        "qf03_contracts=list(CONTRACTS.values())\n"
        "qf03_apply_records(pairs,blocks,qf03_contracts,rowstats,meta)\n"
        "CONTRACTS={x['id']:x for x in qf03_contracts}\n"
        "counts=meta['direction_status_counts']\n\n"+anchor)

def install_generator_correction(core):
    path=Path(core)/'studies/models_knowledge/build_accounting.py'
    old=path.read_text();new=correct_generator_text(old)
    if old!=new:path.write_text(new)
    return {'installed':True,'changed_this_call':old!=new,
            'path':'studies/models_knowledge/build_accounting.py',
            'sha256':hashlib.sha256(new.encode()).hexdigest()}

def apply_overlay(core):
    core=Path(core).resolve();branch=core/'studies/models_knowledge'
    verified=verify_native_sources(core)
    generator_receipt=install_generator_correction(core)
    names=['pair-accounting.json','blocks.json','contracts.json','row-summary.json','a2-semantic-bindings.json']
    objs={n:json.loads((branch/n).read_text()) for n in names}
    meta=objs['pair-accounting.json']['metadata']
    result=apply_records(objs['pair-accounting.json']['pairs'],objs['blocks.json']['blocks'],
        objs['contracts.json']['contracts'],objs['row-summary.json']['rows'],meta)
    selection_path=branch/'material_members.json'
    selection=json.loads(selection_path.read_text());old_selection=copy.deepcopy(selection)
    old_reverse=selection['DSR-P08']['reverse']
    selection['DSR-P08']['reverse']=' '.join(d['target'].split(':')[1] for d in load_delta()['directions'] if d['new_status']=='material')
    assert len(selection['DSR-P08']['reverse'].split())==11
    for aid in selection:
        if aid!='DSR-P08':assert selection[aid]==old_selection[aid]
        else:assert selection[aid]['forward']==old_selection[aid]['forward']
    selection_path.write_text(json.dumps(selection,ensure_ascii=False,indent=2)+'\n')
    for n,obj in objs.items():
        obj['metadata']=copy.deepcopy(meta)
        (branch/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    result['verified_unchanged_native_source_files']=verified
    result['causal_generator_correction']=generator_receipt
    result['material_selection_correction']={'path':'studies/models_knowledge/material_members.json',
       'old_reverse_count_this_call':len(old_reverse.split()),'current_reverse_count':11,
       'all_other_selections_unchanged':True,'original_nineteen_preserved_in':'corrections/qf03/baseline-receipt.json'}
    return result

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('scientific_core',type=Path);a=p.parse_args()
    print(json.dumps(apply_overlay(a.scientific_core),ensure_ascii=False,indent=2))
