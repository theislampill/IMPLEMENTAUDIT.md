#!/usr/bin/env python3
"""Emit the exact author correction overlay; integration must check predecessor cells."""
import argparse,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--prefix',default='corrections/v3/native');args=ap.parse_args();prefix=args.prefix.rstrip('/')
jd=json.loads((H/'DIRECTIONAL-DISPOSITIONS.json').read_text());contracts=[];blocks=[];updates=[];residual=[]
def relocate(x):
    if isinstance(x,str):return x.replace('RESULTS.json#',prefix+'/RESULTS.json#')
    if isinstance(x,list):return [relocate(y) for y in x]
    if isinstance(x,dict):return {k:relocate(v) for k,v in x.items()}
    return x
for i,d in enumerate(jd['directions']):
    locator=f'{prefix}/DIRECTIONAL-DISPOSITIONS.json#/directions/{i}'
    if d['old_status']!='material' and d['new_status']=='material':
        s,t=d['source'],d['target']; kid=d['new_contract_id'];bid=d['new_block_id']
        c={'id':kid,'title':d['scientific_disposition_kind'].lower()+': '+d['direction'],'source_ids':[s],'target_ids':[t],'source_bindings':{s:d['actual_produced_value']},'target_bindings':{t:d['receiving_operation']},'member_pairs':[{'source':s,'target':t}],'carrier':d['carrier'],'map':d['interpretation_map'],'actual_receiving_output':relocate(d['actual_receiving_result']),'consequence':d['changed_consequence'],'guard':d['independent_premises'],'independent_premises':d['independent_premises'],'evidence':[locator,prefix+'/INPUTS.json',prefix+'/RESULTS.json',prefix+'/REPORT.md'],'source_locators':[d['source_native_receipt']['path']+'#'+d['source_native_receipt']['json_pointer'],d['receiver_native_receipt']['path']+'#'+d['receiver_native_receipt']['json_pointer']],'cheaper_sufficient_competitor':d['cheap_sufficient_alternative'],'limits_and_countercases':d['stronger_unresolved_or_excluded'],'reverse_rule':d['independent_opposite'],'resource_consequences':d['resource_consequences'],'reentry':d['reentry'],'genealogy':d['genealogy_rule'],'author_origin':'information_models','correction_finding':'IMKE-S-V2-QF01-R'}
        b={'id':bid,'status':'material','source_ids':[s],'target_ids':[t],'member_pairs':[{'source':s,'target':t}],'contract_ids':[kid],'rationale':d['changed_consequence'],'guard':d['independent_premises'],'evidence':[locator,prefix+'/RESULTS.json'],'exceptions':d['stronger_unresolved_or_excluded'],'reentry':d['reentry'],'author_origin':'information_models'}
        contracts.append(c);blocks.append(b)
        old={k:d['old_cell'][k] for k in ['status','block_id','contract_ids']}
        updates.append({'direction':d['direction'],'source':s,'target':t,'pair_id':d['old_cell']['pair_id'],'orientation':d['old_cell']['orientation'],'expected_old':old,'new':{'status':'material','block_id':bid,'contract_ids':[kid]},'evidence':locator})
    elif d['new_status']=='examined_unresolved':
        residual.append({'source':d['source'],'target':d['target'],'old_cell':d['old_cell'],'available_source_product':d['actual_produced_value'],'native_source_operation':d['source_operation'],'actual_source_interpretation':d['interpretation_map'],'native_receiver_requirement':d['native_receiver_requirement'],'scientific_stopping_ground':d['changed_consequence'],'result':relocate(d['actual_receiving_result']),'scope':d['causal_scope'],'evidence':locator,'positive_dictionary_absence_is_not_evidence':True})
for name,obj in [('new-contracts.json',{'schema':'IMKE-S-v3-native-new-contracts-1','contracts':contracts}),('new-material-blocks.json',{'schema':'IMKE-S-v3-native-new-blocks-1','blocks':blocks}),('integration-overlay.json',{'schema':'IMKE-S-v3-native-overlay-1','predecessor_subject':'IMKE-S-AUTHOR-20261207-v2','pair_cell_updates':updates,'explicit_residual_member_replacements':residual,'existing_material_controls':'Preserve all old material cells and contracts; received additional native roles are linked in the full directional dossier.','root_owned_independent_opposites':jd['root_owned_independent_opposites']})]:
    (H/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'new_contracts':len(contracts),'new_blocks':len(blocks),'pair_updates':len(updates),'specific_residual_replacements':len(residual)}))
