#!/usr/bin/env python3
"""Serialize individually reasoned QF03 dispositions; not a status classifier."""
import json, hashlib
from pathlib import Path
W=Path(__file__).resolve().parent
def read(n):return json.loads((W/n).read_text())
def write(n,x):(W/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
received=read('baseline-receipt.json'); results=read('policy-results.json')
oldblock=received['old_block']; oldpairs={x['left']:x for x in received['old_pairs']}
dossiers={x['id']:x for x in received['old_a2_dossiers']}
native={x['id']:x for x in received['native_claims']}

# Product, literal adapter/operation, consequential change, independent receiver
# premises, sufficient comparator. These are authored semantic judgments.
POSITIVE={
'FCA-01':(
 'The actual three A3 policy configurations and W01/W05 outcomes, with separate time and expected-miss-rate requirements.',
 'Use literal policy IDs as G and the explicitly interpreted predicates time_ok and expected_miss_rate_ok as M. Form binary incidence from supplied outcomes; compute the joint intent extent.',
 'The complete W100 joint extent is {typed_routing}; at W10 it is {uniform_careful,typed_routing}. Closure receives an additional real modeled object/criterion carrier, rather than its old {XX,XY} result being returned.',
 'Finite policy enumeration and incidence meanings are explicit; completeness covers these three policies only. External population, new classification performance and economical need for a lattice remain independent.',
 'Scan the three source rows for the two predicates.'),
'FCA-02':(
 'uniform_fast in the actual W100 A3 model has time 100 and expected misses 4.9: time_ok=true, expected_miss_rate_ok=false.',
 'On the new fixed three-policy universe, begin with the incomplete example context containing typed_routing only and empty accepted theory. Ask the unaccepted candidate time_ok=>expected_miss_rate_ok; receive the existing uniform_fast row as counterexample.',
 'The offered implication is refuted and that example is added. This is a genuine source-provided rejecting row, not a newly acquired physical observation or an oracle accepting a false rule before a silent universe change.',
 'Fixed interpreted dictionary, admissible policy identities and the query/theory contract are independent. This single received counterexample does not supply a complete truthful external oracle or complete learned theory.',
 'Inspect the uniform_fast row directly; no exploration controller is needed for one implication.'),
'FCA-04':(
 'A3 supplies the two modeled requirements and outcome values which distinguish feasible typed_routing from time-feasible but error-infeasible uniform_fast.',
 'Scale the W100 context by the time_ok predicate. Its target extents have source-closed preimages (all policies and {uniform_fast,typed_routing}); compare the resulting fiber with the required feasibility question, then refine with expected_miss_rate_ok.',
 'The coarse scale is closure-compatible but loses the F/R feasibility distinction. The two-predicate refinement restores it. Both the source interpretation and an actual lost-distinction witness are supplied.',
 'The thresholds are crisp predicates of stipulated expectations, not fuzzy grades or event observations. Task adequacy remains separate from continuity; no real measurement validity is imported.',
 'An explicit threshold/lookup table with the three rows suffices.'),
'FCA-05':(
 'Actual A3 constraints specify which policy distinctions must survive: F versus R for expected-miss feasibility and C versus R for time feasibility in W100.',
 'Receive q=joint modeled feasibility and compare all four subsets of the two supplied predicates on the same complete three-policy context.',
 'Neither time_ok nor expected_miss_rate_ok alone preserves q; both do. The omitted-case ledger is explicit and minimum adequacy is only within this supplied two-column dictionary.',
 'Choosing the task, equal inputs and the dictionary are independent. Predicate observation, basis/evaluator burden and future workload costs are not measured. The selected context is not an observation of a deployed policy.',
 'Store the computed feasibility bit or scan the full three-row table; these can be sufficient and less burdensome.'),
'MDE-05':(
 'A3 provides the finite construction space {uniform_fast,uniform_careful,typed_routing}, time/error requirements and quality vectors at W100/W10.',
 'Specify a finite design variable policy_id with literal identity to the supplied configuration, filter by both constraints, and compare time as the declared secondary objective only among feasible policies.',
 'The receiving candidate set is {R} at W100 and {C,R} at W10; within the three candidates, the cost-minimal choice changes R->C. At W10 C also has lower expected misses (.029 versus .11).',
 'The finite model and objective order are explicit S receiving choices; no new learned generator, arbitrary routing-to-graph mapping, source candidate discovery, external utility or globally exhaustive design space is claimed.',
 'Enumerate the same three candidate rows directly; the receiving model supplies no demonstrated search advantage.'),
'DIA-P07':(
 'A3 supplies workload-indexed feasible policy menus and actual stipulated costs: R costs 255/84, while feasible C costs 80 at W10. Thus changing the workload distinction can change the selected policy and saves four modeled units only at W10.',
 'For the explicitly new S task of choosing before workload identity is revealed, receive H={W100,W10} and literal policy actions. Compare no-query common-feasible R with a stipulated perfect workload query, retaining unknown full query cost c and optional prior p=P(W10).',
 'Feasibility alone already admits R. For a cost-minimal objective, the conditional expected processing saving is 4p; net saving is 4p-c, positive iff c<4p. Without a prior, no positive-cost query strictly improves processing-plus-query cost in both workloads because W100 saves zero.',
 'The uncertain-workload question and pre-revelation commitment are new S construction, not an inherited source episode. The 4p-c expression compares with fixed common-feasible R while both workloads remain live (e.g. 0<p<1). A trusted degenerate prior that removes a workload permits its best policy without inquiry and has zero processing value of perfect information. Query availability/reliability, any p, full nonnegative cost c and extra realization/maintenance effects remain independent. Type labels remain available to all policies during processing.',
 'Use R when only the modeled common-feasibility question matters, or consult the two-row policy table if workload is already known. A small conditional comparison suffices; no entropy optimizer is needed.'),
'CMP-01':(
 'A3 independently supplies q=feasibility under its two concrete requirements and policies F/R sharing time_ok=true but with different q.',
 'Set H to the three literal W100 policy IDs, pi to time_ok and q to joint feasibility. Compute q on each pi-fiber and then on the two-predicate refinement.',
 'The pi=true fiber {F,R} has both false/true q; exact feasibility cannot factor through this time-only view. Adding the supplied expected-miss predicate resolves the collision on this carrier.',
 'Total maps, shared identities and fixed question are supplied. Model validity, broader policy coverage, available external measurements and any general minimality claim remain independent.',
 'The three-row answer table witnesses the same collision.'),
'CMP-02':(
 'The A3 modeled policy outcome tables supply complete feasible menus within the three named policies: W100 {R}, W10 {C,R}; their cost-optimal menus are {R} and {C}.',
 'In the explicit new S question of one parameterized policy across both workload possibilities, intersect identical policy choices under first the feasibility criterion and then the cost-minimal criterion.',
 'The common feasible set is {R}; the common cost-optimal set is empty. Unique workload identification is unnecessary for modeled feasibility but the more selective cost objective requires a distinction or a different stated compromise.',
 'The policy choice itself is the action; it is not a task-instance event, ground graph move or physical safety authorization. Menus are complete only for three named policies. H, semantics, availability and the criterion are explicit; external execution and global optimum remain separate.',
 'Intersect the two finite menu rows directly.'),
'CMP-03':(
 'A3 provides the same three concrete policy candidates, both workload outcome tables and explicit criteria to the comparison task.',
 'Hold the policy task and all six source rows fixed; compare the context/extent and finite-choice receiving route with a direct six-row feasible/cost-minimum scan.',
 'Both routes return identical feasible sets and cost-minimal choices. This is an actual sufficient-configuration/necessity counterexample for adding a lattice/basis/generator stack to this task, while its meaning and information are retained.',
 'Same information and same output contract are essential. Extensional equality is not reader/usability equality; no source claims that a full five-discipline composition was necessary. Relative practical burden remains unmeasured.',
 'The direct six-row table is the competent sufficient configuration.'),
'CMP-04':(
 'A3 actual typed_routing configuration at W100 has total time 255 and expected misses 1.1, satisfying both requirements. Uniform F meets only time; uniform C meets only expected-error requirement.',
 'Use one policy variable with the literal candidate identities and evaluate both predicates on that same assignment. Receive typed_routing as a supplied common witness, retaining the separate failures of F/C.',
 'One concrete joint assignment exists although neither uniform policy is a joint witness. This changes the receiver from a merely promised criterion to a computed common configuration; it does not assert that separate witnesses compose.',
 'The same workload, constraint meanings and policy identity must be used in both predicates. Source model premises, classification capability and cost boundary remain independent; no irreducibly three-lineage result or global design optimum follows.',
 'A three-row joint truth table supplies the witness.'),
'CMP-06':(
 'A3 W01/W05 provide the same policy configurations under two explicitly modeled workload specifications. With the expected-error-rate threshold fixed at .02, only uniform_careful/time_ok changes binary incidence.',
 'Construct versioned contexts W100 and W10 using the same dictionary; compare all six cells and four subset closures, then re-evaluate feasible and cost-minimal candidate outputs under the changed supplied input.',
 'The changed cell is C.time_ok false->true. Closures of empty seed and {expected_miss_rate_ok} gain time_ok. R stays feasible, but the cost-minimal choice changes R->C. A concrete maintenance/feedback component is thus available without a self-improvement inference.',
 'This is a modeled version transition, not an observed temporal update or new warranted world evidence. Dictionary meaning and full finite dependencies are supplied; learned attribute invention, graph compilation, external conceptual adequacy and net recursive benefit remain unresolved.',
 'Recompute four small closure answers or scan the three current policy rows; selective machinery has no measured cost advantage.')}

UNRESOLVED={
'ONT-05':(
 'The source policy criteria and outcomes do not supply a versioned ontology, a signature/query-class map, a module extraction or an additional full-theory conflict over the receiving axiom identities.',
 'The old necessary-conflict/hitting constraint remains a valid A2 contribution to A3 search. Calling policy infeasibility a module conflict adds no valid removal constraint to that A2 carrier.',
 'Provide an independently justified ontology/signature/query encoding of a design criterion and show the resulting preservation or exclusion consequence; retain extractor hypotheses.',
 'Inspect the known A2 conflict or use the source policy table without ontology extraction.'),
'MDE-03':(
 'W01/W05 are configuration/outcome records, not an independently supplied edit/correspondence/complement or putback policy on the existing get(x,y)=x lens carrier.',
 'The old A2 complement/round-trip result was returned unchanged. A workload change does not alone determine how hidden y is updated or preserved.',
 'Provide the actual related models, a meaningful edit/correspondence, retained complement and chosen update policy; then calculate a changed lawful repair or information-loss consequence.',
 'Store both coordinates or directly replace the authoritative field under the existing simple law.'),
'GTS-01':(
 'A3 supplies no graph L/K/R, host, typed match, guard or mapping from its routing requirements to the delete-a graph application.',
 'The already known dangling obstruction and remove-edge variant are exactly the A2 forward result. Neither generic feasibility terminology nor routing numeric values change that graph derivation.',
 'Supply an actual independently justified A3 design candidate/criterion on these graph identities with an explicit match/constraint map and changed application or rejection consequence.',
 'Inspect the one graph and rule directly; preserve the valid remove-edge-before-delete construction.'),
'GTS-02':(
 'No routing-policy object is identified with the existing rule matches, read/write footprints, residual matches or NAC context.',
 'Returning the A2 increment/double or occupancy conflict adds no independent A3 independence criterion; resource constraints alone do not define graph commutation.',
 'Supply concrete concurrent construction steps and their guards/footprints under the exact rewriting profile, and show a changed residual or conflict result.',
 'Evaluate the two existing short execution orders directly.'),
'GTS-05':(
 'The source routing goal is not a progress predicate on the A2 typed rewrite carrier with supplied rules and allowed paths.',
 'The no-progress example and preservation/establishment distinction remain valid forward search feedback. Relabeling the same example does not introduce an independent receiving goal.',
 'Supply an actual A3 outcome criterion mapped to the existing pre/post graph predicates and evaluate which permitted application attains or fails it.',
 'Enumerate the existing reachable endpoints and compare the explicitly supplied graph goal.'),
'GTS-06':(
 'The W01/W05 policy costs do not supply occurrence predicates, weights, allowed graph moves or an objective decoder for states XX/XY/YX/YY.',
 'The legal initial-worsening path and attained YY optimum were already supplied by A2. A new cost table on a different carrier cannot silently change their score or rank.',
 'Provide an independent A3 goal or cost criterion with a literal graph-state/match mapping, then compute a changed path/choice or a meaningful new bound under it.',
 'Use the existing four-endpoint graph score table and legal moves.'),
'DIA-P03':(
 'A failed policy is not automatically a conflict over normality assumptions in the supplied diagnostic SD/OBS/component vocabulary; no such encoding or conflict oracle is supplied.',
 'The conflict/hitting-set theorem and corrected-pruning boundary remain the original A2 forward operand. Returning them does not constrain the A2 diagnosis set through new A3 content.',
 'Supply the actual source design failure as a justified conflict in a declared diagnostic vocabulary, retain oracle/pruning/coverage premises, and compute the changed candidate constraint.',
 'Inspect the existing conflict family and enumerate its hitting sets directly.'),
'DIA-P10':(
 'A3 policy alternatives are not mapped to an actual A2 candidate explanation, intervention, required postcondition and postrepair observation.',
 'The existing axiom-deletion/entailment and two-gate repair examples are valid forward construction evidence; an unchanged returned example is no new diagnosis-driven repair.',
 'Supply an independently proposed repair or intended outcome on the diagnosed carrier, its action semantics and a changed predicted/checked consequence. Do not treat policy selection as an observed repair.',
 'Use the small hypothesis-observation-action table and direct reversible correction where its actual task permits.')}
assert len(POSITIVE)==11 and len(UNRESOLVED)==8
assert set(POSITIVE)|set(UNRESOLVED)=={x.split(':')[1] for x in oldblock['target_ids']}

BASE_PREMISES=[
 'Inherited A3 values are stipulated analytical quantities; expected misses do not bound each realized run.',
 'Policy identities are fixed parameterized configurations. No policy is identified with an A2 graph node, rule/match, axiom or fault assignment without a further supplied map.',
 'The new S receiving task specifies its purpose and the literal dictionary; these are not inherited observations or independent terminal qualification.',
 'Source setup cost 65 and routing cost .2 per item are retained. Real interpretation, integration, acquisition, checking, maintenance, opportunity and owner costs remain unmeasured; no net operational saving follows.',
 'Enumeration contains exactly three named policies at two source workloads. The 101 inherited type-blind comparisons remain source evidence and are not rerun or expanded into global optimality.'
]
source_files=received['files']
source_product_files=[x for x in source_files if '/scientific/dsr/' in x['path']]
qreceipt=read('qualification-receipt.json')
directions=[];contracts=[]
for target in oldblock['target_ids']:
    pid=target.split(':')[1]; old=next(x for x in oldblock['member_bindings'] if x['a2_id']==target); dossier=dossiers[target]
    assert old['receiver_output']['established_or_constraining_content']==dossier['derived_or_received_consequence']
    record={'id':'A3:DSR-P08->'+target,'pair_id':oldpairs[target]['id'],'source':'A3:DSR-P08','target':target,'orientation':'reverse',
       'old_status':'material','old_block_id':oldblock['id'],'old_contract_ids':oldpairs[target]['reverse']['contract_ids'],
       'old_claim_disposition':'WITHDRAWN_UNSUPPORTED_SEPARATE_REVERSE_PRODUCT',
       'old_member_identity':{'block_id':oldblock['id'],'a2_id':target,'member_index':oldblock['target_ids'].index(target)},
       'old_receiving_member':old,'causal_copy_check':{'a2_content':dossier['derived_or_received_consequence'],'a3_labeled_output':old['receiver_output']['established_or_constraining_content'],'identical':True},
       'new_status':'material' if pid in POSITIVE else 'examined_unresolved',
       'new_block_id':'MK-QF03-DSR-P08-R-M' if pid in POSITIVE else 'MK-QF03-DSR-P08-R-U',
       'source_product_provenance':source_product_files,'source_native_locator':native['A3:DSR-P08']['native_locator'],
       'receiver_native_locator':native[target]['native_locator'],'receiver_native_file_sha256':native[target]['native_file_sha256'],
       'receiver_inputs':native[target]['full_native_record']['inputs'],
       'receiver_outputs':native[target]['full_native_record']['outputs'],
       'source_values_pointer':'policy-inputs.json#/frozen_A3_observations',
       'actual_case_id':'QF03-POLICY-RECEIVING-v2' if pid in POSITIVE else None,
       'canonical_evidence_path':'corrections/qf03/policy-results.json#/'+pid if pid in POSITIVE else 'corrections/qf03/directional-deltas.json#'+pid,
       'carrier':'Three literal parameterized policies and source workload specifications W100/W10; each target-specific port is stated below.',
       'inherited_vs_new':'A3 DSR-W01/W05 candidates, outcomes, criteria and adverse small-workload result are inherited. The finite receiving contexts/questions/operators below are explicitly new S constructions.',
       'opposite':{'id':target+'->A3:DSR-P08','old_status':oldpairs[target]['forward']['status'],'new_status':oldpairs[target]['forward']['status'],
          'unchanged_pair_record':oldpairs[target]['forward'],'source_product':dossier['actual_operand'],
          'receiving_operation':'Receive this existing A2 candidate, constraint or failed variant into DSR-P08 ConstructionSpace/SearchFeedback.',
          'changed_consequence':dossier['derived_or_received_consequence'],
          'independent_premises':dossier['independent_premises'],'sufficient_cheap_alternative':dossier['cheaper_alternative'],
          'rationale':'The A2 source supplies the stated concrete result to A3 search. This direction is established independently of whether A3 supplies a further return; withdrawing the echo leaves this forward unchanged.'},
       'evidence_ceiling':results['ceiling'],'authority':'S author scientific correction; not independent judgment, native implementation, publication or acceptance.'}
    if pid in POSITIVE:
        product,op,conseq,prem,cheap=POSITIVE[pid]
        cid='MK-QF03-R-'+pid
        record.update({'actual_source_product':product,'interpretation_mapping_and_receiving_operation':op,
            'actual_output':results[pid],'actual_output_pointer':'policy-results.json#/'+pid,
            'changed_consequence':conseq,'independent_premises':BASE_PREMISES+[prem],
            'sufficient_cheap_alternative':cheap,'new_contract_ids':[cid],
            'reentry':'Change in workload, criterion, policy identity, supplied outcome, type-recognition assumption, dictionary, query contract or real total cost requires the affected receiving calculation; unchanged source mathematics remains valid.',
            'branch_reconciliation':'Pair-level material is retained through a NEW independently sourced receiving branch. The old copied-A2-product branch is withdrawn, not repaired by relabeling.'})
        contracts.append({'id':cid,'source':record['source'],'target':target,'source_product':product,
            'carrier':record['carrier'],'interpretation_mapping':op,'receiving_operation':op,'actual_output':results[pid],
            'changed_consequence':conseq,'independent_premises':record['independent_premises'],'cheaper_alternative':cheap,
            'source_locators':[x['path'] for x in source_product_files]+[record['receiver_native_locator']],
            'source_hash_receipt':'baseline-receipt.json#/files','evidence':'corrections/qf03/policy-results.json#/'+pid,
            'ceiling':record['evidence_ceiling'],'reentry':record['reentry'],
            'status':'author_analytical_contract_not_independent_acceptance'})
    else:
        missing,reason,reentry,cheap=UNRESOLVED[pid]
        record.update({'actual_source_product':'The independent DSR-W01/W05 policy/cost/criterion products exist, but no compatible target-specific adapter is supplied for this receiving port.',
          'interpretation_mapping_and_receiving_operation':None,'missing_mapping_or_operation':missing,
          'actual_output':None,'changed_consequence':'No additional A3-supplied consequence established on this A2 receiver. '+reason,
          'independent_premises':BASE_PREMISES+[dossier['independent_premises']],
          'sufficient_cheap_alternative':cheap,'new_contract_ids':[],'reentry':reentry,
          'branch_reconciliation':'The demonstrated echoed product is rejected as evidence for separate reverse credit. The pair remains examined-unresolved, not a universal no-contribution result.'})
    directions.append(record)

write('directional-deltas.json',{'schema':'IMKE-S-QF03-directions-v2','role':'S coauthor findings, not terminal qualification',
 'population':{'old_block':oldblock['id'],'members':19,'old_material':19,'new_material':11,'new_examined_unresolved':8,'old_copied_product_claims_withdrawn':19,'opposites_changed':0},
 'qualification_receipt':qreceipt,'cause':'partial_result derives every DSR-P08 reverse established content from the A2 dossier; changing the direction selects a generic return description but supplies no additional source product.',
 'directions':directions,'contracts':contracts,
 'preserved_control':{'pair':received['nonworsening_control_pair'],'reason':'C-P02 receives the independently constructed nonworsening criterion on the existing A2 ground action carrier; the stricter intersection differs. It is not withdrawn by a blanket reverse rule. Existing source, action-cover derivation and nonworsening result are retained unchanged.'}})
print(json.dumps({'directions':len(directions),'material':len(POSITIVE),'examined_unresolved':len(UNRESOLVED),'contracts':len(contracts),'old_echoes_withdrawn':19}))
