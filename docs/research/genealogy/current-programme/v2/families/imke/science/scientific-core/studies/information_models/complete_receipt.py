"""Produce bounded research/read receipts and validate the authored accounting links."""
from pathlib import Path
from collections import Counter
import json,hashlib
R=Path(__file__).resolve().parent
W=R.parents[1]
A1='inputs/A1-Information-Science-Author-Subject-v2/A1-Author-Subject-v2/scientific-core/'
A2='inputs/A2-Conceptual-Models-Author-v4/A2-Conceptual-Models-Author-v4/'
Q='inputs/IMKE-Qualified-S-Inputs-Evidence-20261206/'
def write(n,o):(R/n).write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(path,scope):
 p=W/path
 return {'path':path,'sha256':sha(p),'bytes':p.stat().st_size,'read_scope':scope}
full=[
('received/programme/S-Scientific-Synthesis-Commission.md','Full governing commission; source routes and scientific/author/reviewer/delivery boundaries.'),
('received/programme/S-Input-Guide.md','Full receiving/source-route guide.'),
('inputs/governing-strengthened/06-Scientific-Standards-and-Qualification.md','Full strengthened scientific standard.'),
(Q+'IMKE-S-Admission-and-Receiving-Boundaries.md','Full definitive D boundaries.'),
(Q+'preserved/qualified/IMKE-A1-First-Scientific-Judgment.md','Full actual terminal judgment, including finding/correction scope and limits.'),
(Q+'preserved/qualified/IMKE-A1-Adversarial-Judgment.md','Full actual terminal judgment, including partial-input admission corrections and currentness/inquiry limits.'),
(Q+'IMKE-A2-v4-First-Scientific-Judgment.md','Full actual terminal judgment; accepted v3 scope, bounded v4 receiving and editorial residue distinctions.'),
(Q+'IMKE-A2-v4-Adversarial-Judgment.md','Full actual terminal judgment; actual menu/graph receiving and independent-reverse boundaries.'),
(A1+'research/database/Database-Systems-Research.md','Full disciplinary narrative including final W01/W02 sections; truncated tail was reread.'),
(A1+'research/retrieval/IR-REPORT.md','Full disciplinary narrative in chunks, with initial truncated section reread.'),
(A1+'research/archives/ARCHIVAL-SCIENCE-REPORT.md','Full disciplinary narrative in chunks.'),
(A1+'research/integration/INTERNAL-SYNTHESIS.md','Full composite narrative in chunks; opening segment reread after output truncation.'),
(A1+'research/integration/NOVELTY-AND-FAILED-HYPOTHESES.json','Full four composite novelty investigations, DB-16 criticism and inquiry continuation bounds.'),
(A2+'reports/01-FCA-and-Ontology.md','Full disciplinary narrative in chunks.'),
(A2+'reports/02-MDE-and-Graph-Transformation.md','Full disciplinary narrative in chunks; MDE transformation/lens/migration gap reread.'),
(A2+'reports/03-Model-Based-Diagnosis.md','Full disciplinary narrative in chunks.'),
(A2+'reports/04-Diagnosis-Frontier-Supplement.md','Full frontier supplement; distinct P11/P12/P13 output and primary-access ceilings.'),
(A2+'reports/05-Composite-Synthesis.md','Full composite narrative in chunks.'),
(A2+'reports/10-FCA-Bases-and-Exploration.md','Full continuation in two chunks, including bases/evaluators, exact exploration, unknown, changed context and graph port.'),
(A2+'reports/11-Graph-Repair-Continuation.md','Full continuation in two chunks, including exact local/global comparison and changed-context controls.'),
(A2+'reports/12-Receiving-Operations.md','Full continuation in two chunks, including partial module conflicts, source-specific maps, reverses and retained gaps.'),
(A2+'reports/13-Cost-Aware-Query-Control.md','Full cost-aware continuation received; cheap adaptive comparator tie and boundaries.'),
(A2+'reports/14-Continuation-Dispositions.md','Full continuation dispositions received.'),
(A2+'reports/15-Final-Scientific-Convergence.md','Full 608-line convergence narrative in five chunks; all 118 scoped receiving rationale families, no original-suite replay.'),
(A2+'reports/16-Bounded-FCA-Action-Convergence.md','Full 240-line bounded v4 report in two chunks; twelve operations, distinct carriers, inverse maps and optional weak-menu bound.')]
# Resolve exact narrative filenames rather than silently label a missing source read.
for i,(p,s) in enumerate(full):
 if not (W/p).exists() and '/research/retrieval/' in p:
  ms=list((W/(A1+'research/retrieval')).glob('*Research*.md'))
  if len(ms)==1:full[i]=(str(ms[0].relative_to(W)),s)
 if not (W/full[i][0]).exists() and '/research/archives/' in p:
  ms=list((W/(A1+'research/archives')).glob('*Research*.md'))
  if len(ms)==1:full[i]=(str(ms[0].relative_to(W)),s)
partial=[
(A1+'research/integration/CANONICAL-CLAIMS.json','All 42 canonical entries: identities, evolved statements, bearer/inputs/outputs, assumptions, costs, source/profile/predicate routes and limits. Original candidate/history context received through narratives and terminal corrections; no claim every archived candidate JSON was read in full.'),
(A2+'data/registry.json','All 46 canonical properties: original/evolved statements, bearer/inputs/outputs, assumptions, cheap alternatives/costs, profiles/predicates/source IDs, evidence ceilings and received correction fields. Not a claim that every source/candidate/attribute/history entry in this large registry was read line-by-line.'),
(A1+'research/integration/CONFIGURATIONS.json','All seven configuration records received; cycles and other separate top-level fields not claimed fully reread.'),
(A1+'research/integration/OPERATIVE-INTAKE.json','All six candidates: exact current-consumer questions, alternatives, discriminators, limits and reopening conditions; common neutral authority and three-delivery conditions received.'),
(A2+'data/novelty-ledger.json','All ten entries: original claim, canonical IDs, status, argument, adverse result, novelty/external-benefit boundaries; initial whole-entry output was truncated, followed by complete selected-field read. Not all detailed nested histories re-read.'),
(A2+'data/composition-model.json','All nine configuration objectives, selected semantic prerequisites, information effect, cheap controls and whole-configuration boundaries. Not every link/status record re-read.'),
(A2+'data/engineering-intake.json','All nine opportunity titles, triggers, sufficient controls, nonadoption conditions, evidence ceilings and neutral implementation disposition. Not every expanded continuation field re-read.')]
read={'role':'S author-support A1↔A2, not an independent S reviewer','reader':'/root/information_models','date':'2026-12-06','complete_or_full_narrative_reads':[receipt(*x) for x in full],'selected_semantic_reads':[receipt(*x) for x in partial],'frozen_subjects':{'A1':'A1-L1-AUTHOR-20261206-v2 / A1-FREEZE-20261206-v2-c50b2fc75d8d','A2':'IMKE-A2-AUTHOR-20261206-v4'},'aggregate_report_boundary':'The large assembled complete reports duplicate canonical records/narratives; this receipt claims the source routes listed, not line-by-line reading of all duplicate aggregate report bytes. Root separately receives full composite/governing/delivery routes.','unread_not_promoted':'No missing full primary algorithm, source proof, publication source, native consumer or external observation is claimed received by writing an S adapter.','input_mutation':'None by this branch; writes restricted to work/information_models.'}
write('read-scope.json',read)

sources=json.loads((R/'sources.json').read_text())
for s in sources:
 s['access_date']='2026-12-06'
 if s['id']=='S12-SRC-03':
  s['access']='Primary abstract/metadata and selected full-PDF text: pp.346 diagnosis definitions; pp.352–354 diagnosis construction, Definition24 and Propositions25–29 with their stated relational/endogenous-tuple and denial-constraint scope.'
  s['primary_pdf_url']='https://drops.dagstuhl.de/storage/00lipics/lipics-vol031-icdt2015/LIPIcs.ICDT.2015.342/LIPIcs.ICDT.2015.342.pdf'
  s['additional_refs']=['turn372790210view1','turn831236603view1']
  s['limit']='Selected exact definitions/statement scope received, not every proof or complexity section. S12-C03 is a propositional assertion-bundle construction; no claim of reproducing the paper’s whole relational reduction.'
 if s['id']=='S12-SRC-02':s['additional_refs']=['turn372790210view3']
write('sources.json',sources)

corrections=[
{'id':'S12-REV-01','stage':'author interface challenge before handoff','affected':['A1:DB-02→A2:ONT-04','A1:DB-11→A2:ONT-04'],'before':'Provisional material membership in S12-K15.','after':'examined_unresolved; material membership removed.','reason':'C03 supplies a single propositional theory and a selected subtheory, not versioned paired ontologies and an actual alignment map. Shared vocabulary or removal policy does not supply that missing scientific operation. A concrete partial alignment witness could suffice; a whole alignment theorem is not demanded.'},
{'id':'S12-REV-02','stage':'author interface challenge before handoff','affected':['A1:IR-09→A2:FCA-03'],'before':'Provisional material membership in S12-K09.','after':'examined_unresolved; explicitly excluded member.','reason':'An incomplete stopping/coverage receipt does not alone identify a signed cell or constrain the completion family. The other actual partial-context source routes remain material; the stop receipt remains material to FCA-02/CMP-06 status and continuation receiving.'},
{'id':'S12-REV-03','stage':'author wording correction before handoff','affected':['S12-K21 target A2:CMP-03'],'before':'Broad adequate-baseline/necessity phrasing could imply generic cost relevance.','after':'Exact equal-root comparison of the already adequate tagged alternatives; local strictness supplies no strict-root-benefit or machinery-necessity premise.','reason':'Actual root value 11 versus 11 is received; no arbitrary cost/constraint label can establish a material relationship.'},
{'id':'S12-REV-04','stage':'construction clarification before handoff','affected':['S12-C03','S12-C06'],'before':'Conflicts explicitly listed and one aggregate Boolean stated directly.','after':'C03 derives minimal conflicts from all four valuations of explicit root formulas; C06 calculates strict-root propagation across the supplied plans.','reason':'Calculations should derive their finite answers from operands. This refinement changes no scientific conclusion and is not an independent experiment.'}]
write('corrections.json',corrections)

casecosts={
'S12-C01':{'finite_sizes':{'ranked_records':5,'current_rows':4,'refill_rows':2},'reported_operation_count':{'direct_scan_row_visits':4},'other_burdens':['Attribute interpretation and signed evidence validation','Scope/version acquisition','Rank construction and retrieval may be unnecessary for the direct known store','No external-corpus coverage or acquisition cost measured']},
'S12-C02':{'finite_sizes':{'unknown_binary_cells':1,'admissible_completions':2},'other_burdens':['Obtain missing primary observation if required','Completion constraints must incorporate all known background','No probability or expert cost is inferred']},
'S12-C03':{'finite_sizes':{'roots':3,'valuations':4,'root_subsets':8,'record_occurrences':4,'minimal_conflicts':2,'minimal_repairs':2},'other_burdens':['Maintain assertion-to-record roots and derivative attribution','Full conflict acquisition can dominate enumeration','Retaining original records costs storage and maintenance','These sizes are not timings or primitive-operation counts']},
'S12-C04':{'finite_sizes':{'occurrences':2,'lens_source_states':4,'lens_view_states':2},'other_burdens':['Capture activity/role evidence','Maintain complement and update policy','Validate intended meaning separately from equations','One-direction export may suffice']},
'S12-C05':{'finite_sizes':{'original_tuples':2,'rejoined_tuples':4,'spurious_tuples':2},'other_burdens':['Preserve condition/observation key','Validate mapping/constraints','Original relation is an adequate cheap control']},
'S12-C06':{'finite_sizes':{'plans':3,'semantically_feasible_plans':2},'other_burdens':['Costs and max-path aggregator stipulated','Measure preparation, upkeep, correction and actual outcomes before economic adoption','No optimization implementation was run']},
'S12-C07':{'finite_sizes':{'hypotheses':2,'display_routes_for_shared_event':2},'other_burdens':['Acquire/calibrate likelihoods and prior','Warrant conditional independence for distinct events','Maintain shared-source identity; different root IDs do not prove independence']},
'S12-C08':{'finite_sizes':{'codes':2,'explicit_decoders':2},'other_burdens':['Retain codebook/version and interpretation continuity','Missing decoder is an unresolved interpretation problem','No reconstruction or inference cost is measured']}}
write('resource-account.json',{'class':'Finite carrier sizes, one actual row-visit count and unmeasured full-burden dimensions; not empirical timings.','cases':casecosts,'inherited_continuation_controls':{'FCA':'A2 supplies exact operation vectors including extraction/index/order-certification costs; counts do not create a wall-clock break-even.','graph':'A2 four-endpoint control shares allowed moves and information; published large solver resource failures are not impossibility theorems.'}})

inq={'scope':'A1↔A2 directional scientific interface investigation, bounded finite constructions and proportionate novelty search.','initial_map':'INITIAL-BRANCH-MAP.md','branches':[
{'id':'S12-I01','question':'Does qualified ranked refill provide a sufficient implication oracle, and what does the implication contribute back?','disposition':'BOUNDED_RESOLVED_WITH_COUNTEREXAMPLE_AND_CONSTRUCTIVE_REVERSE','evidence':['S12-C01','S12-C02','S12-K08','S12-K09','S12-K10'],'remaining':'External population membership, attribute measurement, no-hit completeness and acquisition cost.','cheap_control':'Four-row scan or one missing-cell inspection.'},
{'id':'S12-I02','question':'Can a diagnostic assumption repair preserve the historical record and duplicated-source dependence?','disposition':'BOUNDED_CONSTRUCTIVE_COMPOSITION','evidence':['S12-C03','S12-C07','S12-K14','S12-K15','S12-K16','S12-K17','S12-K18','S12-K19'],'remaining':'True physical cause, selected repair criterion, outcome, complete conflicts beyond the finite carrier and likelihood calibration.','cheap_control':'Four valuations, eight subsets, direct root map.'},
{'id':'S12-I03','question':'Which role distinctions survive compact representation or lawful synchronization?','disposition':'BOUNDED_POSITIVE_PRESERVATION_AND_ADVERSE_EVENT_INFERENCE','evidence':['S12-C04','S12-K01','S12-K02','S12-K03','S12-K04','S12-K05'],'remaining':'Independent historical role/authenticity evidence and future questions.','cheap_control':'Two attributed record rows or one-direction export.'},
{'id':'S12-I04','question':'Does mathematical determinacy supply an available correctly interpreted decoder?','disposition':'DISTINCTION_ESTABLISHED_ON_EXPLICIT_CODEBOOKS','evidence':['S12-C08','S12-K06','S12-K07'],'remaining':'Recovery of a genuinely missing historical interpretation.','cheap_control':'Retain the two-entry codebook or original role field.'},
{'id':'S12-I05','question':'Can an otherwise correct model operation inherit a relational association error?','disposition':'BOUNDED_COUNTEREXAMPLE_AND_SPECIFIC_REVERSE_DISCRIMINATOR','evidence':['S12-C05','S12-K11','S12-K12','S12-K13'],'remaining':'Real acquisition fault causes, warranted general dependencies and external model adequacy.','cheap_control':'Keep the original two-row relation.'},
{'id':'S12-I06','question':'How do semantic feasibility and non-strict root cost combine in a design choice?','disposition':'BOUNDED_SCOPED_COMPOSITION_NO_EMPIRICAL_GAIN','evidence':['S12-C06','S12-K20','S12-K21','S12-K22','S12-K23'],'remaining':'Actual workload/cost calibration, other outcomes and total lifecycle benefit.','cheap_control':'Three-plan table and one named-query scan.'},
{'id':'S12-I07','question':'What actual changed model operands can A1 currentness receive?','disposition':'INHERITED_OPERANDS_RECEIVED_WITH_NEW_CROSS_LINEAGE_CONTRACTS','evidence':['S12-K24','S12-K25','S12-K26'],'remaining':'Unknown edits, arbitrary sequence closure, evidence-loss polarity and language changes. Root owns the stronger three-way work.','cheap_control':'Direct closure or four-endpoint recomputation.'},
{'id':'S12-I08','question':'Which remaining canonical pair directions have an actual native receiving map?','disposition':'COMPLETE_SOURCE_SPECIFIC_INTERFACE_CHALLENGE_ACCOUNTING_WITH_EXPLICIT_UNRESOLVED_FRONTIER','evidence':['pair-accounting.json','blocks.json','contracts.json','corrections.json'],'remaining':'Each residual block records native outputs/inputs, a proposed partial route and exact reentry discriminator. No unresolved direction is treated as a no-relation theorem.','cheap_control':'A single actual partial operand and corresponding consequence can resolve one direction; no blanket rerun or whole-target proof is demanded.'}],
'novelty_search':{'source_log':'search-log.json','access_and_attribution':'sources.json','result':'Close prior art found for generic exploration/retrieval and database repair/diagnosis; known mathematical ancestry retained. Wider novelty is unclaimed.','bound':'A proportionate targeted search for the claims actually advanced, not an exhaustive priority proof.'},'stopping_reason':'The eight finite scientific questions have decisive calculations or a clearly delimited open premise; further benchmarks would not support a claim currently advanced. Residual pair interfaces retain concrete successor routes rather than being declared absent.','review_boundary':'Author challenges and validation do not replace D-coordinated independent S functions or their same-final-core judgments.'}
write('inquiry.json',inq)

pairs=json.loads((R/'pair-accounting.json').read_text());blocks={b['id']:b for b in json.loads((R/'blocks.json').read_text())};contracts={c['id']:c for c in json.loads((R/'contracts.json').read_text())}
ports={x['id']:x for x in json.loads((R/'endpoint-ports.json').read_text())['endpoints']}
errors=[]; directions=set()
for row in pairs:
 if row['id']!=row['left']+'|'+row['right']:errors.append('bad pair id '+row['id'])
 for d,s,t in [('forward',row['left'],row['right']),('reverse',row['right'],row['left'])]:
  cell=row[d];directions.add((s,t));b=blocks.get(cell['block_id'])
  if not b or {'source':s,'target':t} not in b['member_pairs']:errors.append('missing block member '+s+'→'+t)
  if b and b['status']!=cell['status']:errors.append('status mismatch '+s+'→'+t)
  if cell['status']=='material' and not cell['contract_ids']:errors.append('missing material contract '+s+'→'+t)
  for c in cell['contract_ids']:
   cc=contracts.get(c)
   if not cc or {'source':s,'target':t} not in cc['member_pairs']:errors.append('missing contract member '+s+'→'+t)
   elif not cc['source_bindings'].get(s) or not cc['target_bindings'].get(t):errors.append('missing per-member semantics '+s+'→'+t)
  if cell['status']=='examined_unresolved':
   found=[x for x in b['direction_argument']['members'] if x['source']==s and x['target']==t]
   if len(found)!=1 or not found[0]['missing_for_material']:errors.append('bad unresolved challenge '+s+'→'+t)
if len(pairs)!=1932 or len(directions)!=3864:errors.append('population count')
if len([x for x in ports if x.startswith('A1:')])!=42 or len([x for x in ports if x.startswith('A2:')])!=46:errors.append('endpoint count')
write('validation.json',{'result':'PASS' if not errors else 'FAIL','errors':errors,'checks':['Exact 42×46 pair identity and 3,864 separate directions','Every cell resolves to one explicit block membership with matching status','Every material contract carries the member and per-source/per-target receiving semantics','Every unresolved member carries an individual actual-port challenge and reentry gap','All read receipts have current source file hashes'],'status_counts':dict(Counter(x[d]['status'] for x in pairs for d in ['forward','reverse'])),'scientific_limit':'Structural/accounting validation checks reference integrity, not correctness of every scientific judgment or independent acceptance.'})
print(json.dumps({'result':'PASS' if not errors else 'FAIL','errors':errors,'read_receipts':len(full)+len(partial),'pairs':len(pairs),'directions':len(directions)},indent=2))
