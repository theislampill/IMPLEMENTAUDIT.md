#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;BASE=ROOT/'deliverables/IMKE-S-AUTHOR-20261207-v2'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
I=load(OUT/'INPUTS.json');R=load(OUT/'RESULTS.json');claims=I['native_claims'];allrows=[];new=[]
old_residual_path=BASE/'scientific-core/corrections/qf01/corrected-residual-blocks.json';old_residual=load(old_residual_path);old_gaps={};old_residual_sha=sha(old_residual_path)
for bi,b in enumerate(old_residual['blocks']):
 for mi,m in enumerate(b['direction_argument']['members']):
  old_gaps[m['source']+'>'+m['target']]={'subject':'IMKE-S-AUTHOR-20261207-v2','path':'scientific-core/corrections/qf01/corrected-residual-blocks.json','sha256':old_residual_sha,'json_pointer':f'/blocks/{bi}/direction_argument/members/{mi}','block_id':b['id'],'interface_challenge':m['interface_challenge'],'missing_for_material':m['missing_for_material'],'causal_screening_scope':m['causal_screening_scope']}
guards=['Use the exact named finite carrier, question, scope, interpretation and actual supplied change.','A partial source product need not supply the receiver\'s independent premises or prove its whole mechanism.','Only the addressed receiver facet is asserted; no action authority, physical chronology, external truth or complete native system is inferred.','Genealogy and source-role boundaries are retained. A derived view/certificate is not another empirical observation.']
ceilings=['Finite scientific receiving only; no measured efficiency, efficacy, general update completeness or deployed implementation.','GTS-03 branch identity remains unknown; GTS-05 preserves hard validity without preserving its soft score.','CMP-05 provides premise lineage and scope, not contextual numerical closures.','Preserved A1/A2/A3 and accepted S science remain unchanged; independent terminal acceptance is separate.']
cheap='Read the small exact current source/table/tuple/relation or retain the original association; additional database, archival, modeling or FCA machinery is unnecessary for this finite question.'

# Every retained reverse U is explicit in this bounded population. A missing
# positive-map key is not the scientific reason or a default classification.
u={}
for a1 in ['DB-07','DB-12','CI-03','AR-12']:
 for g in ['GTS-01','GTS-02','GTS-03','GTS-04','GTS-05']:
  specific={'GTS-01':'L/K/R, a typed host/match and the applicable graph profile','GTS-02':'two typed graph matches and their overlap/deletion or guard-interference interpretation','GTS-03':'a typed rewrite fork and the declared relation used for joinability','GTS-04':'a graph input domain, rule relation and its closure/termination assumptions','GTS-05':'hard graph constraints and an interpreted repair/move relation'}[g]
  u[f'A1:{a1}>A2:{g}']='The actual A1 finite evidence/association/update/identity product is available and has been received at the explicit adjacent ports. It supplies no literal binding to '+specific+'. A generic before/after record or condition label is not that typed graph operand. Returning the A2 graph values would add no independent A1 product; arbitrary graph serialization is not an established interpretation.'
 for m in ['MDE-03']:
  u[f'A1:{a1}>A2:{m}']='The actual A1 forward observation/view and preservation criterion are available; no claim that they lack data is made. This record does not supply a bidirectional synchronization task with an interpreted get/put/complement binding or a distinct source-derived put-law operation. The forward-loss examples at MDE-01/02/07 cannot silently become a lawful lens or a specified backward update. This preserves the same genuine mapping boundary accepted for QF03\'s unbound lens return.'
for m in ['MDE-02','MDE-04','MDE-07']:
 u[f'A1:AR-02>A2:{m}']='AR-02 supplies the independent separation of authenticity, reliability, integrity, usability and factual truth. That criterion is acknowledged. The current source contains no additional old/new model mapping, migration edit, reference observation or defect beyond those already supplied by the A2 branch; the branch already preserves its own external-truth/authority ceiling. Relabeling its OP09 usability result as an A1 product would add no distinct reverse operation. A specified new quality-based criterion/counterexample and literal target binding could reopen this direction.'

def evidence_key(s,t):return s+'>'+t
def row(s,t,p,reverse=False):
 before=p['opposite_before_cell'] if reverse else p['before_cell'];native=p['native_owned_opposite'] if reverse else p['native_owned_incoming'];root=p['root_owned_opposite'] if reverse else p['root_owned_incoming'];key=evidence_key(s,t)
 r={'source':s,'target':t,'direction':key,'pair_id':p['pair_id'],'orientation':'forward' if reverse else 'reverse','before_cell':before,'source_native_locator':claims[s]['native_locator'],'target_native_locator':claims[t]['native_locator'],'source_native_record':claims[s]['full_native_record'],'target_native_record':claims[t]['full_native_record'],'finding':'IMKE-S-V2-QF01-R'}
 if key in old_gaps:r['previous_active_residual']=old_gaps[key]
 if before['status']=='material':
  r.update(new_status='material',disposition='PRESERVE_EXISTING_ACCEPTED_BINDING',contract_ids=before['contract_ids'],reason='Existing independently supported material scientific binding is preserved unchanged; this propagation does not requalify or recount it.')
 elif native:
  r.update(new_status=native['new_status'],disposition='PRESERVE_NATIVE_LANE_OWNED_BINDING',native_lane_direction=native['id'],full_native_lane_disposition='corrections/qf01_residual/native_receiving/DIRECTIONAL-DISPOSITIONS.json',reason='Exact same direction is already handled by the native-input lane. Its full receiving operation and independent source role are preserved; no duplicate contract is installed.')
 elif root:
  r.update(new_status=root['new_status'],disposition='PRESERVE_ROOT_OWNED_BINDING',root_direction=root['id'],reason='Preserve the root\'s independently authored actual operation; do not duplicate it here.')
 elif reverse and key in u:
  assert key not in R['independent_reverse_operations']
  r.update(new_status='examined_unresolved',disposition='EXPLICIT_INDEPENDENT_REVERSE_ASSESSMENT',available_source_product={'source':s,'native_inputs_and_output_roles':claims[s]['full_native_record'],'actual_finite_sources':'INPUTS.json#/A1_reverse_operands'},unestablished_receiving_binding=u[key],stopping='This is a precise unestablished typed receiving task/map, not an inference from absence in a positive list or a demand that a partial source prove a whole receiver.',cheap_alternative='Use the available direct source operation at its supported scope; no extra graph/lens machinery is warranted by an unbound receiving task.')
 else:
  ops=R['independent_reverse_operations'] if reverse else R['incoming_operations']
  if key not in ops:raise ValueError('Unclassified direction; no default absence allowed: '+key)
  op=ops[key];n=len(new)+1;kid=f'V3-CP-K{n:03d}';bid=f'V3-CP-B{n:03d}'
  source_product=op.get('source_product',R['source_role_receipts'].get(s))
  if s in ['A2:FCA-01','A2:FCA-02','A2:FCA-03','A2:FCA-05','A2:CMP-06'] and t=='A1:IR-08':independent='C01/C02 record IDs, version fields, rank/refill and observed/unknown incidence are independent A1/S inputs. The A2 source supplies the precise question, row criterion, view-omission or completion/refinement product stated here.'
  elif s=='A2:CMP-05':independent='Only the actual premise DAG/leaf scope is attributed to this source. Any numerical closure comparison remains an independent OP02 product and is excluded from this dispatch.'
  elif s.startswith('A2:'):independent=I['source_dossiers'].get(s,{}).get('independent_premises',['Exact OP09 rows, interpretation and current receiving task remain separately supplied.'])
  else:independent='The A1 source is the exact finite construction named in the operation. The target contributes its native receiving criterion; no A2 output is returned unchanged as an A1 product.'
  r.update(new_status='material',disposition='ACTUAL_SCOPED_PARTIAL_RECEIVING',contract_id=kid,block_id=bid,
   actual_source_product=source_product,source_role=op.get('source_role',op.get('source_product')),
   native_receiving_requirement={'inputs':claims[t]['full_native_record'].get('inputs'),'outputs':claims[t]['full_native_record'].get('outputs'),'mechanism':claims[t]['full_native_record'].get('mechanism',claims[t]['full_native_record'].get('constructive_mechanism'))},
   interpretation_map='Retain the literal native object/record IDs, query/predicate meanings and formal scope/transition identities. New receipt rows name those exact values; they do not invent a physical event or external observation.',
   actual_receiving_operation=op['operation'],receiver_output=op,
   changed_consequence=op.get('changed_consequence',op.get('consequence')),
   independent_premises=guards+(independent if isinstance(independent,list) else [independent]),sufficient_cheap_alternative=cheap,
   resource_consequences=['Retain only the question, relevant data/scope, interpretation and source/support receipts needed by the finite receiver.','Exact table comparisons, joins, small maps or relation scans are the actual added operations.','Maintaining these records has acquisition/checking/storage costs; no empirical or lifecycle saving is inferred.'],
   evidence=['corrections/qf01_residual/currentness_extension/INPUTS.json','corrections/qf01_residual/currentness_extension/RESULTS.json','corrections/qf01_residual/currentness_extension/SOURCE-RECEIPTS.json'],
   result_pointer=('RESULTS.json#/independent_reverse_operations/' if reverse else 'RESULTS.json#/incoming_operations/')+key,
   stronger_unresolved=ceilings,genealogy=op.get('genealogy','The unchanged native OP/graph construction and earlier currentness receiving are common roots across these distinct destinations. No extra experiment or novelty count.'),novelty='Useful bounded receiving compositions and source constraints; no wider-scientific priority claim.')
  new.append(r)
 return r

for p in I['population']:
 f=row(p['source'],p['target'],p);rev=row(p['target'],p['source'],p,True);f['opposite_assessment']={'direction':rev['direction'],'status':rev['new_status'],'disposition':rev['disposition']};rev['opposite_assessment']={'direction':f['direction'],'status':f['new_status'],'disposition':f['disposition']};allrows.extend([f,rev])
assert len(allrows)==136 and len({x['direction'] for x in allrows})==136
assert len(new)==72 and sum(x['new_status']=='examined_unresolved' for x in allrows)==27
save('DIRECTIONAL-DISPOSITIONS.json',{'schema':'IMKE-S-V3-CURRENTNESS-PORT-DISPOSITIONS-1','scope':'Sixty consequence-driven incoming positions from fifteen already performed currentness products to DB07/DB12/CI03/AR12, plus five actual C01/C02→IR08 and three actual migration→AR02 positions; opposites assessed independently.','directions':allrows,'counts':{'directed_positions':136,'new_material':len(new),'new_incoming_material':51,'new_reverse_material':21,'preserved_old_material':30,'preserved_native_owned_material':7,'remaining_independent_reverse_unresolved':27},'stopping':'Each native facet receives an actual scoped operation or an explicit unestablished typed binding. Input values are acknowledged even in U cases. There is no fallback inference from lack of a positive-list record. This bounded propagation does not assert absence of all future contributions or repeat the entire relationship population.'})
contracts=[];blocks=[];updates=[]
for d in new:
 c={k:v for k,v in d.items() if k not in ['source_native_record','target_native_record','before_cell','pair_id','orientation']};c['id']=d['contract_id'];c['status']='material';contracts.append(c)
 blocks.append({'id':d['block_id'],'status':'material','source_ids':[d['source']],'target_ids':[d['target']],'member_pairs':[{'source':d['source'],'target':d['target']}],'contract_ids':[d['contract_id']],'rationale':d['changed_consequence'],'guard':d['independent_premises'],'evidence':d['evidence'],'exceptions':d['stronger_unresolved'],'reentry':'Changed source carrier, scope, interpretation, native receiving task or missing typed map reopens only the affected operation.'})
 updates.append({'source':d['source'],'target':d['target'],'pair_id':d['pair_id'],'orientation':d['orientation'],'expected_before':d['before_cell'],'after':{'status':'material','block_id':d['block_id'],'contract_ids':[d['contract_id']]}})
save('new-contracts.json',contracts);save('new-material-blocks.json',blocks);save('integration-overlay.json',{'updates':updates,'finding':'IMKE-S-V2-QF01-R','full_population':'DIRECTIONAL-DISPOSITIONS.json','preservation':'Existing accepted/core bindings and native-lane-owned directions are preserved without duplicate installation.'})
print(json.dumps({'new_contracts':len(contracts),'new_updates':len(updates),'explicit_U':len(u),'all_dispositions':len(allrows)}))
