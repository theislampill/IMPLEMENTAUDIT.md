#!/usr/bin/env python3
"""Bind each native source role independently to the actual context-view result."""
import hashlib,json
from pathlib import Path
P=Path(__file__).resolve().parent
read=lambda n:json.loads((P/n).read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 i=read('INPUTS.json');r=read('RESULTS.json');before={x['left']:x for x in i['before_pairs']};rs=sha(P/'RESULTS.json');out=[]
 inv={}
 for entry in i['inventory']:
  for binding in entry['source_bindings']:
   inv.setdefault(binding['source'],[]).append({'construction':entry['id'],'source':binding['source'],'literal_binding':binding['binding'],'accepted_contract':binding['contract']})
 expected={'A1:'+x for x in ['DB-07','IR-02','IR-05','IR-07','IR-08','AR-08','CI-01','DB-05','IR-09','DB-13','IR-10']}
 assert set(r['forward_receiving'])==set(inv)==expected
 premises=[
  'The literal S C01/C02 row identities, their version/snapshot/reversible interpretations, fixed ranking and current-scope definition are retained. No strings alone establish a new identification.',
  'H_boolean contains exactly the two already supplied C02 completions on r2,r4,r5; their r5 values are formal alternatives, not newly observed positive/negative evidence or exhaustive external worlds.',
  'H_evidence contains the actual C01/C02 partial input states. q_evidence is a warranted-status function with FALSE/UNKNOWN on this H; q_boolean is a different total Boolean function on H_boolean.',
  'The independent A2 CMP01 criterion applies to nonempty H and total pi/q with common interpreted identities. A partial source need not supply the whole receiver or prove external adequacy.',
  'Real observation completeness, physical chronology, temporal applicability, operational authority, acquisition forecasts and total lifecycle costs remain independent; none is manufactured by the finite result.'
 ]
 cheap='Read the literal selected and available rows directly. The two C02 completion/answer rows and one shared-view comparison suffice; the actual r3 record is a direct counterexample when available. A general factorization tool, lattice, learned model or new search is unnecessary.'
 limits='One bounded new receiving construction from preserved S data. Shared genealogy is retained across 11 source roles and the separately justified native-criterion uses; no independent evidence multiplication, new universal theorem, external-world certainty, empirical benefit, authority or irreversible action is claimed.'
 for n,(source,v) in enumerate(r['forward_receiving'].items(),1):
  assert all(x['source']==source for x in inv[source])
  d={'id':'CV-F'+str(n).zfill(2),'finding':'IMKE-S-V2-QF01-R','source':source,'target':'A2:CMP-01','old_status':before[source]['forward']['status'],'new_status':'material','before_cell':before[source]['forward'],
   'source_native':i['native_records'][source],'target_native':i['native_records']['A2:CMP-01'],
   'actual_source_product':{'native_owned_bindings':inv[source],'produced_value':v['literal_source_operand'],'source_role':v['source_owned_role']},
   'source_role':v['source_owned_role'],'carrier':i['carrier_definitions'],
   'interpretation_mapping':{'source_role':v['CMP01_partial_port'],'independent_other_arguments':'The other literal question, carrier, incidence, ranking/selection and factorization premises are explicitly supplied in INPUTS and the other source bindings; they are not credited to this source.'},
   'receiving_operation':v['receiving_operation'],'receiver_output':v['actual_output'],'changed_consequence':v['changed_consequence'],
   'result_pointer':'/forward_receiving/'+source,'result_path':'corrections/v3/context_view/RESULTS.json','result_sha256':rs,
   'independent_premises':premises,'sufficient_cheap_alternative':cheap,'resource_consequences':'Two Boolean completion states, two actual evidence states and finite selection/fiber comparisons. Source recovery, interpretation, construction, review and maintenance are separate costs; no net saving or acquisition cost is estimated.',
   'source_receipts':i['source_receipts'],'evidence_ceiling':limits,'novelty':'New scoped receiving route relative to the inspected S record; underlying factorization, incomplete-context and selection mechanisms are inherited.',
   'opposite':'Separately assessed below; no reverse is inferred from this forward result.'}
  out.append(d)
 for n,(target,v) in enumerate(r['reverse_receiving'].items(),1):
  status=v.get('status','material');d={'id':'CV-R'+str(n).zfill(2),'finding':'IMKE-S-V2-QF01-R','source':'A2:CMP-01','target':target,'old_status':before[target]['reverse']['status'],'new_status':status,'before_cell':before[target]['reverse'],
   'source_native':i['native_records']['A2:CMP-01'],'target_native':i['native_records'][target],
   'actual_source_product':{'independently_supplied_native_criterion':i['native_records']['A2:CMP-01']['full_native_record']['evolved_statement'],'native_receiving_mechanism':i['native_records']['A2:CMP-01']['full_native_record']['mechanism'],'distinct_from_returned_source_values':'This is the native A2 theorem/criterion supplied before the present receiving. The A1 rows are independent case arguments, not reclassified as an independently produced A2 observation.'},
   'source_role':'Independent question-sufficiency feasibility/constraint criterion','carrier':i['carrier_definitions'],
   'receiving_operation':v.get('distinct_A1_receiving_operation',v.get('actual_operation')),'receiver_output':v['actual_output'],
   'changed_consequence':v.get('changed_consequence','No separate reverse credit is admitted: '+v.get('specific_missing_binding','')),
   'result_pointer':'/reverse_receiving/'+target,'result_path':'corrections/v3/context_view/RESULTS.json','result_sha256':rs,
   'independent_premises':premises+['The A1 native receiver duty must actually consume the independently supplied criterion; returning its own original FALSE/UNKNOWN, ranking or context predicate is not a new contribution.'],
   'sufficient_cheap_alternative':cheap,'source_receipts':i['source_receipts'],'evidence_ceiling':limits,
   'resource_consequences':'Direct two-row claim/certificate/action-feasibility checks; no model fitting, acquisition, quota expenditure, measured benefit or whole lifecycle estimate.',
   'interpretation_mapping':('The exact named A1 receiving operation in this record applies the independent native criterion to the same explicitly typed formal input; no additional source observation or temporal meaning is supplied.' if status=='material' else v['specific_missing_binding'])}
  if status!='material':d.update({'scientific_stopping_ground':v['specific_missing_binding'],'specific_unresolved_reason':v['specific_missing_binding'],'available_H_pi_q_acknowledged':True})
  out.append(d)
 assert len(out)==22 and sum(x['new_status']=='material' for x in out)==19
 value={'schema':'IMKE-S-v3-context-view-directions-1','role':'Author correction, not independent scientific qualification','population':{'directions':22,'forward_material':11,'reverse_material':8,'reverse_examined_unresolved':3,'previous_material_controls':0,'new_material':19},'directions':out,'source_attribution_check':'All eleven forward source IDs exactly match their own literal accepted inventory bindings; no default producer selector or whole-receiver demand is used.','causal_scope':'Actual C01/C02 source-owned products at CMP01 and independently reasoned reverse ports only. Other target/source combinations are not classified by this file.'}
 (P/'DIRECTIONAL-DISPOSITIONS.json').write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n');print(json.dumps(value['population']))
if __name__=='__main__':main()
