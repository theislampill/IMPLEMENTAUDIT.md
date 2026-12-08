#!/usr/bin/env python3
"""Prepare bounded AR-08 receiving from unchanged admitted inputs.

No qualified construction is rerun. This script selects literal source operands,
records complete source-role decisions, and prepares new S receiving instruments.
There is deliberately no default disposition for an unlisted source.
"""
from pathlib import Path
import json, hashlib, copy

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
BASE = ROOT/'deliverables/IMKE-S-AUTHOR-20261207-v2'
C = BASE/'scientific-core'
Q = ROOT/'received-qualification-v2/qualification-s-v2'
def load(p): return json.loads(p.read_text())
def write(name, obj): (OUT/name).write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n')
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def pointer(obj, ptr):
    for k in ptr.strip('/').split('/') if ptr else []:
        k=k.replace('~1','/').replace('~0','~')
        obj=obj[int(k)] if isinstance(obj,list) else obj[k]
    return obj
def receipt(path, ptr):
    p=BASE/path
    return {'path':path,'sha256':digest(p),'json_pointer':ptr,'value':pointer(load(p),ptr)}

claims={x['id']:x for x in load(C/'data/CANONICAL-POPULATION.json')['claims']}
inv=load(C/'corrections/qf01/operand-inventory.json')['producers_and_constructions']
producers={x['source']:x for x in inv if x.get('source','').startswith('A2:')}
front=load(Q/'directional/QF01-AR08-PRODUCER-FRONTIER.json')['records']
assert len(producers)==45 and {x['source'] for x in front}==set(producers)
op_path='proposed-public-edition/parents/A2/experiments/composite_receiving/other_ports/results.json'
graph_path='proposed-public-edition/parents/A2/experiments/composite_receiving/graph/inputs.json'
audit_path='proposed-public-edition/parents/A2/data/composite-receiving-audit.json'
op=load(BASE/op_path)['constructions']
graph=load(BASE/graph_path)
aud=load(BASE/audit_path)['constructions']
native_a1='proposed-public-edition/parents/A1/research/integration/CANONICAL-CLAIMS.json'
native_a2='proposed-public-edition/parents/A2/data/registry.json'

source_receipts=[]
for sid in ['A1:AR-08']+sorted(producers):
    cc=claims[sid]; path=native_a1 if sid.startswith('A1:') else native_a2
    ptr=cc['native_locator'].split('#',1)[1]
    r=receipt(path,ptr)
    assert r['value']==cc['full_native_record'],sid
    r['claim_id']=sid; source_receipts.append(r)
for k in ['OP01','OP02','OP05','OP08','OP09','OP14']:
    source_receipts.append(receipt(op_path,'/constructions/'+k))
for ptr in ['/fork','/repair']:
    source_receipts.append(receipt(graph_path,ptr))
for k in ['GR-CMP-V3-01','GR-CMP-V3-02','GR-CMP-V3-03','GR-CMP-V3-04','GR-CMP-V3-05']:
    i=next(i for i,x in enumerate(aud) if x['id']==k)
    source_receipts.append(receipt(audit_path,'/constructions/'+str(i)))
source_receipts.append(receipt('scientific-core/studies/information_models/construction-inputs.json','/C01'))
source_receipts.append(receipt('scientific-core/studies/information_models/construction-results.json','/cases/S12-C01'))
write('source-receipts.json',{'role':'Actual native and unchanged S values used by this author correction; no new paper access or constituent qualification.','receipts':source_receipts})

inputs={
 'schema':'IMKE-S-V3-CURRENTNESS-RECEIVING-INPUTS-1',
 'source_subject':'IMKE-S-AUTHOR-20261207-v2',
 'source_core_manifest_sha256':'459e2bf54c2e84b6097cd37d0f8b59ff604b4b72905d29f85bf89d0eb3d4e4cf',
 'source_values':{k:op[k] for k in ['OP01','OP02','OP05','OP08','OP09','OP14']},
 'fork':graph['fork'],'repair':graph['repair'],
 'graph_constructions':{x['id']:x['definition'] for x in aud if x['id'] in ['GR-CMP-V3-01','GR-CMP-V3-02','GR-CMP-V3-03','GR-CMP-V3-04','GR-CMP-V3-05']},
 'A1_C01':load(C/'studies/information_models/construction-inputs.json')['C01'],
 'A1_C01_result':load(C/'studies/information_models/construction-results.json')['cases']['S12-C01'],
 'receiving_purpose':'For the stated formal update or versioned scientific record, assess reuse of the old answer for the same named predicate on the explicitly supplied new scope. This is an S receiving task; no physical event, external authority or native deployment is inferred.',
 'authority_facet':'UNTRIGGERED: no action-permission claim is made.',
 'genealogy':'The original OP01/02/05/08/09/14 and graph constructions remain the shared roots. Multiple receiving destinations add neither empirical observations nor novelty counts.'
}
write('receiving-inputs.json', inputs)

# Every U reason below is an affirmative source-role inspection. Missing a key
# raises, rather than constructing an absence claim from nonmembership.
unresolved={
 'CMP-03':('The eight EX-C04 alternatives and same-information direct table are available. They compare configurations under one fixed task; they contain no ordered change from a previously valid configuration record to a stated new-use request.','A named revised task/conditions and an actual proposed reuse of a specified earlier result, with its interpretation preserved.'),
 'CMP-04':('The pairwise witnesses and joint contradiction for x=y, y=z, x!=z are available simultaneously. No constraint is supplied as an earlier valid record subsequently superseded; ordering the three constraints in time would be a new premise.','An actual constraint revision and the particular historical result whose present use is proposed.'),
 'DIA-P01':('The weak and strong candidate sets are available, with exact model labels. They are alternative fault-model scopes, not a supplied update selecting one after the other or a recorded prior diagnosis proposed for that new scope.','A stated model revision/reuse request; the existing two sets alone are not a chronology.'),
 'DIA-P02':('Weak/strong diagnosis-admission results are available. Their different admission conditions are simultaneous alternatives; no actual old-to-new admission update with a proposed current-use record is supplied by this producer.','A received admission-change event or explicit current reuse binding, without conflating the two fault semantics.'),
 'DIA-P03':('The complete subset-minimal set and the larger all-compatible weak set are available. Different answer classes are not themselves earlier/later versions of a diagnosis record.','A specified change of requested answer class and an earlier result actually proposed for that present request.'),
 'DIA-P04':('The exact five-hypothesis posterior and ranking are available for one supplied probabilistic model. No updated prior/likelihood or later posterior is present in this branch.','A later probabilistic-model or task change and the old ranking proposed for reuse under it.'),
 'DIA-P05':('Trusted-sensor and revisable-sensor alternatives, including the stipulated actual S fault, are available. The trusted interpretation is misspecified in that construction; the packet does not present it as a formerly valid record followed by an accepted model revision.','An explicit revision/use sequence or an independently warranted current interpretation; a false assumption is not made historically valid by relabeling it old.'),
 'DIA-P06':('The actual is_both yes/no partition is available on a fixed hypothesis domain. It supplies a question, but no changed context or prior answer being transferred to a later use.','A versioned observation/model or task update with an actual historical answer to receive.'),
 'DIA-P07':('The exact-identification question q(h)=h and the fault-state carrier are available. Their stricter purpose is not supplied as a later replacement of a historically used detection result.','A recorded old-use/new-use comparison; merely ordering two task definitions would add a premise.'),
 'DIA-P08':('The complete-for-subset-minimal coverage receipt is available. It qualifies one run/output class and is not itself a new revision of the modeled problem or evidence.','A named later problem/coverage change and actual reuse of the earlier receipt.'),
 'DIA-P09':('The healthy/both_failed masking counterexample has the same observed output under alternative fault states. The alternatives are not sequential states of an observed or formally executed update.','A stated change and recorded before/after interpretation; the masking result remains fully available at its own receiver.'),
 'DIA-P10':('The proposed intermediate-wire view and its analytical values 1/0 are available. The source labels this a representation candidate; it contains no performed sensor installation or adopted revised view.','An actual adopted/constructed view transition and the old result being reused, while preserving that the current source is a proposal.'),
 'DIA-P11':('The joint support, marginals and summary counterexample are available under the same probability model. Marginal and joint descriptions have shared conditions; neither is supplied as a later observation or revision of the other.','A new model/evidence condition and current reuse request; no independence or time ordering is inferred.'),
 'DIA-P12':('The normality-boundary witness and its normal/abnormal laws are available. They are competing condition hypotheses at fixed input 0, not a supplied version-update episode.','A bound normality-model revision or changed observation with a prior result proposed for current use.'),
 'FCA-03':('Both compatible completions of the unknown A cell and their opposite implication values are available. No completion has been received as the actual replacement of the partial row; choosing one would erase uncertainty.','An actual new cell observation or explicitly stipulated context update, retaining the original partial-row status.'),
 'FCA-04':('The f/o scale, incident image and distinct required inquiries are available. These are alternative objects under one scale; the source does not supply a chronological scale replacement or a prior incident answer now proposed as a distinct factual record.','An actual change/reuse binding for that scale. The existing loss of distinction remains material at its already credited question-preservation receiver.'),
 'GTS-07':('The typed triple structure, source/target projections and functionality condition are available. No concrete admitted triple language or before/after correspondence transaction is instantiated here.','A concrete triple/change receipt and a stated present reconstruction use; positional projections alone do not supply an event.'),
 'MDE-05':('The four feasible placements and two exact objective scores are available under fixed constraints. The alternatives are not a supplied allocation deployment history or a later changed requirement.','A stated constraint/objective revision and the prior configuration result proposed for present use.'),
 'MDE-06':('The same-information table comparison and unknown lifecycle costs are available. A comparison under one fixed workload is not a later change in operating conditions; no lifecycle measurement is invented.','A specified later workload/cost/interpretation condition and an actual prior comparison proposed for reuse.'),
 'ONT-01':('The intended f/o conceptual commitments and the incompatible equivalence are available. This is a static interpretation/countermodel comparison; no formerly valid equivalence followed by an ontology revision is supplied.','A bound ontology or interpretation change and a historical assertion actually proposed for current reuse.'),
 'ONT-02':('Both Sensor/Device models and their opposite Fault_s values are available. They express open-world alternatives at the same theory, not old and current truth values.','An explicit theory/evidence revision and a prior entailed or unknown result whose present use is at issue.'),
 'ONT-03':('The existential competency question and T-versus-empty-module answers are available. The conditional module is a selected representation, not a supplied current theory replacing T in a revision transaction.','An actual replacement/use request with protected query scope; assigning dates to T and M would add unreceived premises.'),
 'ONT-04':('The directed weaker Incident map and the excluded f/o countermodels are available. A vocabulary correspondence is not an executed ontology update or a recorded later authoritative interpretation.','An explicit map-version/reuse change and the current task; external authority is only needed if claimed.'),
 'ONT-05':('The conditional empty module and its protected-query ceiling are available. Their static preservation failure does not establish that a historical theory was later superseded by this module.','An actual module replacement/reuse binding and the named current question; no blanket whole-ontology theorem is required.'),
 'ONT-06':('The evolution framework and protected-query requirements are available. The admitted continuation supplies no concrete ONT-06 old/new transaction and intended invariant for these selected cases.','That literal version transaction and protected interpretation, not a complete ontology-evolution theory.'),
 'ONT-07':('The learning/provenance framework is available, but no inspected learned candidate is bound to these f/o, closure, graph or migrated-row questions. There is no received old/new candidate-validation record.','A literal candidate with source label and a scoped revision/validation operation; it must not be fabricated from matching terminology.')
}

positive_specs={
 'FCA-01':('RECONCILE_PERFORMED','Snapshot implication after the corrupt row','OP01','The source supplies the actual original and expanded interpreted incidence. Evaluate Snapshot⇒Reversible in each received scope; preserve its original four-row truth and reject current reuse on the five-row scope because remote_corrupt_snapshot is a counterexample.','A direct five-row implication scan; no lattice or oracle is needed.'),
 'FCA-02':('RECONCILE_PERFORMED','Versioned closure answer','OP02','Receive actual C_K1 and C_K2 answers under the same seed dictionary. Historical C_K1(ac)=abcd remains true at K1; the explicitly requested K2 answer is abc. Preserve both rather than overwrite or reuse the old answer.','Read the two supplied closure-table cells, or compare all sixteen rows when all answers are requested.'),
 'FCA-05':('RECONCILE_PERFORMED','Current use of the selected old closure view','OP02','The old closure-view carrier is available but merges ac with acd although their K2 answers differ. Receive its actual nine lost pairs at the current request; preserve the old view for K1 and select the already supplied refinement/direct table for K2.','Use the sixteen-row current table or retain the original seed; no compact-view stack is necessary.'),
 'CMP-06':('RECONCILE_PERFORMED','Revision trace and affected closure answers','OP02','Receive u_abc and the typed context revision. Link the invalidated abc⇒d candidate and the three changed answers to K2 while retaining their K1 scope; do not rewrite the old history as false.','One row-subset test and the declared intersection decoder, or the direct current answer table.'),
 'MDE-02':('RECONCILE_PERFORMED','Current decoder after schema transformation','OP09','Receive T and the actual old/new query interpretation. The mathematical answer survives, but the old expression is undefined on both new records; the current interpreter must use display_name.','A direct renderer field edit and two-row check.'),
 'MDE-07':('RECONCILE_PERFORMED','Finite validation receipt at current use','OP09','Receive the actual two-record validation scope, repaired outputs ADA/LIN and adverse old-renderer result. Preserve old successful observations for old-schema rows; they do not validate the same expression on migrated rows.','Read the retained two paired observations and failure receipt; no new validation campaign.'),
 'CMP-05':('BOUNDED_LEAD_RECEIVED','Current certificate premise scope','OP14','Receive the actual premise DAG. Old agreement/factorization leaves are {K1}; the changed-scope certificate has leaves {K1,u_abc}. An old receipt is not evidence that a K2 evaluation was performed. Require a K2 receipt or an explicit reuse proof while preserving the old certificate. This does not infer that every old numerical answer changed.','A small premise ledger and scope comparison; numerical recomputation is a separate input.'),
 'GTS-01':('BOUNDED_LEAD_RECEIVED','Source/result scope of an actual modeled step','GR-CMP-V3-01','Receive the actual GX --rY--> GY derivation as an oriented formal change, not an external event. Bind the historical D(GX)=true receipt to GX; evaluate the same independently supplied D predicate at the supplied successor GY=false for the stated successor-use task.','Read the exact source/result IDs and two predicate values; no graph engine or archival platform is needed.'),
 'GTS-02':('BOUNDED_LEAD_RECEIVED','Residual application after an interfering step','GR-CMP-V3-02','Receive rZ enabled at GX and disabled after rY yields GY. Preserve the old applicability certificate as a fact about GX; reject its reuse as a current enabled-match certificate at GY. Formal enabledness is distinct from external action authority.','Check the single consumed host(m,x) edge or read the two retained residual-check values.'),
 'GTS-04':('BOUNDED_LEAD_RECEIVED','Current membership in a restricted domain','GR-CMP-V3-04','Receive the explicit D={GX} and closure-failure witness GX→GY. A correct historical membership record cannot establish current membership at GY; the receiver retains the old proof and records failure of the current domain premise.','A two-ID membership comparison; no confluence prover.'),
 'MDE-01':('CAUSAL_NEIGHBOR_RECEIVED','The protected question determines current-use assessment','OP08','Receive the actual first-coordinate and complement purposes as the present protected questions. On the independently supplied native bad_put update (1,2)→(1,0), the first-coordinate question permits unchanged answer reuse while the complement question rejects it. The purpose producer need not supply the update itself; its question changes the receiver consequence.','Name the protected coordinate and compare the two retained tuples; no abstraction framework is necessary.'),
 'MDE-03':('CAUSAL_NEIGHBOR_RECEIVED','Complement answer after an actual bad_put update','OP08','Receive the literal update (1,2)→(1,0) and the already defined second-coordinate question. The old answer 2 remains valid for the input; current answer 0 refutes unchanged reuse. First-coordinate value 1 is preserved, showing that currentness is question-relative.','Read the two tuples and named coordinate; no lens engine or repeated law suite.'),
 'FCA-06':('CAUSAL_NEIGHBOR_RECEIVED','Relational attribute after the supplied step','OP05','Receive the interpreted exists-witnessedStep.HostY bit: GX=true, GY=false. With the independently supplied rY step GX→GY, the old relational answer cannot be reused for the current successor state. This is a current semantic availability predicate, not physical executability or authorization.','One relation-row scan on the supplied finite relation, or the already available two bit values.'),
 'GTS-03':('CAUSAL_NEIGHBOR_RECEIVED','Currentness with two retained formal successors','GR-CMP-V3-03','Receive the two actual irreducible fork endpoints GY/GZ and the fixed host dictionary. After the supplied fork, the historical HostX answer is false at every retained successor, while current HostY remains unknown until branch identity is supplied. Do not fabricate a chosen current endpoint.','Read the two endpoint rows; no joinability rerun or external observation.'),
 'GTS-05':('CAUSAL_NEIGHBOR_RECEIVED','A preserved current condition after a legal move','GR-CMP-V3-05','Receive the actual hard-valid carrier and the supplied legal XX→YX move. HardValid remains true on the supplied successor, so the explicit current factual-use check succeeds. That success does not preserve the soft score (2→3), prove progress, or create authority.','Read the received move/hard-validity row and the two state records; no repair search or score recomputation.')
}
controls={'CMP-02','DIA-P13','GTS-06','MDE-04'}
assert len(unresolved)==26 and len(positive_specs)==15
assert set('A2:'+k for k in set(unresolved)|set(positive_specs)|controls)==set(producers)
assert not (set(unresolved)&set(positive_specs))

# Reverse reasoning is source-role specific: the old C01 version filter is a
# genuine input to FCA's already established context operations. It does not
# become a graph rule, lens operation or renderer through relabeling.
reverse_limit={
 'CMP':'C01 supplies record IDs, versions, roots and a current-scope filter. It does not supply the target\'s specific configuration objective, shared constraint assignment or independent current-use calculation. Existing accepted CMP-02 is retained; the CMP-05 case below receives its genuine source-eligibility criterion separately.',
 'DIA':'C01\'s snapshot/reversibility rows have no supplied map to component identities, normal/fault models, observations, probabilities or diagnosis-query meanings. A version filter alone does not supply any of those typed diagnosis operands.',
 'FCA':'C01 supplies actual versioned snapshot/reversibility incidences. Existing FCA-01/02/05 context-version receiving is retained. No supplied map makes this source the specific unknown-cell completion, f/o scale or graph-step relation required by the other examined FCA ports.',
 'GTS':'C01\'s row/version product supplies neither typed graph L/K/R, a host/match map, selected graph domain, graph constraint nor correspondence-language interpretation. Returning the receiver\'s own GX/GY or repair values would add no independent A1 product.',
 'MDE':'C01\'s snapshot/reversibility version filter supplies no old/new model-schema interpretation, lens get/put law, renderer expression, allocation constraint or lifecycle comparison. The independently supplied A2 update cannot be relabeled as an additional A1 reverse result.',
 'ONT':'C01\'s Boolean row meanings and version labels are available, but no mapping to these ontology theories, competency signatures, vocabulary mappings, modules or learned candidate meanings is supplied. An arbitrary serialization as axioms would introduce an unreceived interpretation.'
}

rows=[]; gains=[]; opposite_gains=[]
for x in sorted(front,key=lambda z:z['source']):
    sid=x['source']; key=sid[3:]; prod=producers[sid]
    row={'source':sid,'target':'A1:AR-08','direction':sid+'>A1:AR-08','before':x['current_edge'],
         'native_source':{'locator':claims[sid]['native_locator'],'record':claims[sid]['full_native_record']},
         'actual_source_product':copy.deepcopy(prod['actual_source_output']),
         'source_operation':prod['source_operation'],
         'case_receipts':copy.deepcopy(prod.get('case_receipts',[])),
         'examined_source_role':prod['native_map'],
         'historical_residual':x.get('residual_member'),
         'authority_facet':'No operational authority claim; this facet is untriggered, not an unmet premise of the factual comparison.'}
    if key in unresolved:
        reason,missing=unresolved[key]
        row.update(status='examined_unresolved',decision_basis='EXPLICIT_NATIVE_ROLE_ASSESSMENT',
                   source_values_acknowledged=reason,unestablished_binding=missing,
                   stopping='This exact supplied product lacks the stated change/reuse binding; the product itself is not called absent. No positive-dictionary test is used. Reopen if the named binding is supplied.',
                   cheap_alternative='Use the existing native finite table/criterion for its original question; no new currentness mechanism is needed in the absence of the stated changed-use task.')
    elif key in controls:
        row.update(status='material',decision_basis='PRESERVE_ACCEPTED_V2_BINDING',
                   current_contract_ids=x['current_edge']['contract_ids'],
                   stopping='Accepted existing currentness relation is preserved unchanged. Its precise scope is the current contract; no repetition or new positive credit.')
    else:
        kind,title,evidence,operation,cheap=positive_specs[key]
        n=len(gains)+1; kid=f'V3-AR08-K{n:03d}';bid=f'V3-AR08-B{n:03d}'
        row.update(status='material',decision_basis=kind,title=title,contract_id=kid,block_id=bid,
                   source_evidence_key=evidence,interpretation_map='Identity on the native object/state IDs and supplied predicate/question meanings; the before/after relation is only the explicit formal update or version change recorded in the source. No unobserved real-world event is introduced.',
                   receiving_operation=operation,cheap_alternative=cheap,
                   receiving_output_ref='receiving-results.json#/directions/'+sid.replace('~','~0').replace('/','~1'),
                   independent_premises=['The named input and successor scopes, object identities and predicate meanings are retained exactly.','This is the explicitly stated modeled present-use question; world adequacy and external action authority remain separate.','Other producers\' supplied predicates/transition or numerical comparison remain independently attributed where used.'],
                   resource_consequences='A few retained table cells, scope labels or dependency links suffice. Reuse checks incur lookup/recording work; no empirical runtime, memory or lifecycle benefit is inferred.',
                   evidence_ceiling=['Bounded formal receiving on already supplied source values.','No real historical event, empirical truth, general update completeness, automatic execution or authority.','Shared OP/graph constructions remain one genealogy, not multiple independent discoveries.'],
                   stopping='Actual scoped input, interpreted operation and changed/reaffirmed consequence are supplied. Stronger missing mappings or external outcomes are preserved separately; no full-receiver proof is demanded.')
        gain=copy.deepcopy(row);gain.pop('historical_residual',None);gain.pop('native_source',None)
        gains.append(gain)
    opp=x['opposite_current_edge']
    if key=='CMP-05':
        opposite={'source':'A1:AR-08','target':sid,'direction':'A1:AR-08>'+sid,'before':opp,'status':'material',
          'decision_basis':'INDEPENDENT_SOURCE_CRITERION_RECEIVED','contract_id':'V3-AR08-RK001','block_id':'V3-AR08-RB001',
          'actual_source_product':'Unchanged S12-C01 A1 versioned records r1…r5, including version 1 old-success, version 2 new-success/current-failure/non-snapshot/unmeasured, and AR-08\'s independently supplied historical/current-use separation.',
          'carrier':'The actual C01 evidence records and their literal id/version/root/reversible fields; these are authored model records, not measured observations.',
          'interpretation_map':'Identity from each C01 record id/root to a premise-source node in CMP-05\'s native source/observation-identity ledger. Version 2 is the already supplied current question. No map to the A2 K1/u_abc nodes is invented.',
          'receiving_operation':'Build a source-eligibility ledger for the existing current Snapshot⇒Reversible question. Keep r1/old-success in history but exclude it from the current confirmation premises; retain r2/r3/r4/r5 as current-scope records, with r5 unknown and therefore not a positive incidence. Record the true current counterexample r3 separately from the incomplete top-k sample.',
          'changed_consequence':'The unfiltered five-record premise population becomes four current-scope records, only three with known reversibility, while old-success remains historically available. The receiver may not count old-success as current corroboration or turn the unknown row into confirmation. This adds a current-scope constraint to the evidence ledger without manufacturing a new empirical root.',
          'independent_premises':['Use C01\'s actual current-version question and literal field meanings.','CMP-05 still requires explicit inference dependencies to infer dependence of derived claims; distinct root labels do not establish statistical independence.','The existing C01 r3 counterexample and old/new statuses are authored evidence, not new measurements.'],
          'cheap_alternative':'A five-row premise ledger and version/unknown filter; no provenance platform or new source inquiry.',
          'receiving_output_ref':'receiving-results.json#/reverse_CMP05',
          'evidence_ceiling':['No A2 product is returned unchanged as an A1 contribution.','No independent empirical confirmation, completeness beyond C01, or scientific novelty claim.'],
          'genealogy':'S12-C01 supplies this A1 source product; the opposite CMP-05→AR-08 uses the distinct A2 OP14 K1/u_abc ledger.',
          'resource_consequences':'Five record inspections plus explicit history retention; no measured economic gain.'}
        opposite_gains.append(opposite)
    elif opp['status']=='material':
        opposite={'source':'A1:AR-08','target':sid,'before':opp,'status':'material','decision_basis':'PRESERVE_INDEPENDENT_ACCEPTED_OPPOSITE','current_contract_ids':opp['contract_ids'],'reason':'Retain the existing independently supplied A1 version/currentness criterion and its actual receiving consequence. The incoming disposition did not generate this reverse.'}
    else:
        family=key.split('-')[0]
        opposite={'source':'A1:AR-08','target':sid,'before':opp,'status':'examined_unresolved','decision_basis':'INDEPENDENT_A1_SOURCE_ROLE_ASSESSMENT','actual_source_product':'S12-C01 versioned snapshot/reversibility records and AR-08 current-use criterion; values exist and are acknowledged.','reason':reverse_limit[family],'native_receiver_inputs':claims[sid]['full_native_record'].get('inputs',[]),'stopping':'No independently supplied A1 product is mapped to a distinct consequential operation in this exact receiver. Incoming A2 values are not re-exported as an independent reverse result. This does not claim no future mapping is possible.'}
    row['opposite']=opposite
    rows.append(row)

# CMP-01 is not hidden by the producer inventory. It is a receiver/common
# mathematical foundation, and has no distinct changed-scope product here.
cmp01={'source':'A2:CMP-01','target':'A1:AR-08','status':'examined_unresolved','scope_role':'NONPRODUCER_BOUNDARY',
 'available_product':claims['A2:CMP-01']['full_native_record'],
 'reason':'Its generic question-relative factorization criterion is available. It supplies no additional named version transaction or result beyond the specific endpoint products received above. The ability to apply that criterion is not itself evidence that a historical/current-use comparison has been performed.',
 'reentry':'A distinct CMP-01 produced counterexample/criterion with a named currentness receiving operation, independently of the already credited endpoint products.'}
write('causal-population.json',{'schema':'IMKE-S-V3-AR08-CAUSAL-POPULATION-1','selection_rule':'All 45 actual A2 endpoint producers already inventoried against AR-08, plus the explicitly handled CMP-01 nonproducer boundary. Every source has an explicit scientific role judgment; no fallback from absence in a positive list.','records':rows,'nonproducer_boundary':cmp01,'counts':{'producers':45,'new_incoming_material':15,'preserved_incoming_material':4,'remaining_incoming_unresolved':26,'new_independent_reverse_material':1},'stop':'All received producers were inspected for an actual oriented update, version delta, premise-scope difference or independently stated current-use question. A partial source may supply a question or predicate while the actual update is an independently supplied native operand. Positive and remaining-U judgments are total and disjoint explicit assignments. The screen has no unclassified default; unmatched future operands require examination.'})
write('directional-deltas.json',{'finding':'IMKE-S-V2-QF01-R','author_role':'S author currentness correction; not independent qualification','directions':gains+opposite_gains,'accepted_controls_preserved':sorted('A2:'+s+'>A1:AR-08' for s in controls),'summary':{'incoming_U_to_M':len(gains),'independent_reverse_U_to_M':len(opposite_gains),'incoming_remaining_U':26,'unchanged_incoming_M':4}})
print(json.dumps({'native_receipts':len(source_receipts),'forward_gains':len(gains),'reverse_gains':len(opposite_gains),'unresolved_source_roles':len(unresolved)}))
