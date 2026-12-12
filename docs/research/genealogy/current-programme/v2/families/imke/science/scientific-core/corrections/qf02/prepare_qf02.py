"""Author preparation of the bounded QF02 evidence dossier. No A subject is modified."""
from pathlib import Path
import json, hashlib, copy

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'baseline/IMKE-S-AUTHOR-20261206-v1'
CORE=BASE/'scientific-core'
A3=BASE/'inputs/A3-L3-Frozen-Author-v3/A3-L3-author-v3'
A1=BASE/'inputs/A1-Information-Science-Author-Subject-v2/A1-Author-Subject-v2/scientific-core'
IK=CORE/'studies/information_knowledge'
def read(p): return json.loads(p.read_text())
def write(name,data): (HERE/name).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
claims={r['id']:r for r in read(CORE/'data/CANONICAL-POPULATION.json')['claims']}
contracts=read(IK/'contracts.json')
population=read(ROOT/'received-qualification/qualification-s-v1/directional/causal-populations.json')['finding_DQF02']['exact_current_population']
ids=[r['source'] for r in population]
old={c['source']:c for c in contracts if c['source'] in ids and c['target']=='A1:DB-15'}
opposites={c['target']:c for c in contracts if c['source']=='A1:DB-15' and c['target'] in ids}
write('QF02-BEFORE-CONTRACTS.json',{'manifest_sha256':'6dc6b881996e27becc773914bc1460761970dedce6bf84a03484ff3f1fa8def4','receiving':[old[s] for s in ids],'opposites':[opposites[s] for s in ids]})

vis=read(A3/'scientific/vis/analytical-results.json')['cases']
vis={c['id']:c for c in vis}
dsr=read(A3/'scientific/dsr/analytical-observations.json')['W03_underdetermination']
cases=read(A3/'scientific/dsr/cases.json')['cases']
w03=next(c for c in cases if c['case_id']=='DSR-W03')
assess=read(A3/'scientific/composite/matched-receivers/AUTHOR-ASSESSMENT.json')
source20=next(r for r in read(A3/'scientific/km/sources.json')['sources'] if r['id']=='KM-S20')
x01=read(IK/'finite-results.json')['cases'][0]
reuse=read(A3/'scientific/composite/study-inputs.json')
op={
 'W03':{'case':w03,'results':dsr},
 'VIS-P03-E01':read(A3/'scientific/vis/transport-evidence.json')['records'][0],
 'VIS-X02':vis['VIS-X02'], 'VIS-X03':vis['VIS-X03'], 'VIS-X05':vis['VIS-X05'],
 'S-IK-X01':x01,
 'KM-P07-native':claims['A3:KM-P07']['full_native_record'],
 'KM-P11-native':claims['A3:KM-P11']['full_native_record'],
 'KM-P12-study':source20,
 'C-W02-inputs':reuse,
 'C-W02-results':read(A3/'scientific/composite/study-results.json')['reuse'],
 'C-W06':{'study':assess['study'],'protocol_sha256':assess['protocol_sha256'],'oracle_sha256':assess['oracle_sha256'],
   'observations':[{k:r[k] for k in ['condition','format','response_path','response_sha256','input_utf8_bytes','cases_satisfying_all_required_criteria','cases']} for r in assess['observations']],
   'dependence_and_design_limits':assess['dependence_and_design_limits'],'finding':assess['finding'],'burden_finding':assess['burden_finding']},
 'DB-CASE-07':next(c for c in read(A1/'research/database/probe-results.json')['cases'] if c['id']=='DB-CASE-07'),
 'non_operand_discriminator':{'same_event':{'p':'4/5','union':'4/5'},'independent_events':{'p1':'4/5','p2':'4/5','union':'24/25'},
   'invariant_qualifications':['Post-construction evaluation can be formative.','A factual discrepancy does not authorize a normative objective change.','Lower use cost does not determine whole lifecycle cost.'],
   'kind':'Author-received reviewer countermodel, independently calculated; alternative event completions, not measured observations.'}
}
write('QF02-OPERANDS.json',op)

# These are individually authored scientific decisions. They are not discovered by a template.
spec={
 'DSR-P03':dict(kind='shared_fit_roots',carrier='The two stipulated W03 observations (S,T,Y)=(0,0,10),(1,1,6), and the software/training model fits to those same rows.',
   source_operand='W03 supplies Y=10−4S and Y=10−4T, both fitted to the identical before/after observations; the software-only discriminator predicts 6 versus 10 and is explicitly unobserved.',
   operation='Bind each fitted-model statement to the W03 observation array. Group the four model/row fit cells by the two observation rows before treating fits as corroboration; retain the unobserved off-diagonal row as a proposed discriminator.',
   consequence='Two compatible explanations of one before/after contrast provide no second independent intervention observation; neither causal effect becomes identified by counting model fits.',
   premise='The W03 carrier and formula interpretations are supplied and exact. A scientifically justified off-diagonal intervention, observation error model, and any probabilities remain independent.',
   alternative='Read the two observation rows and the two formulas directly; no provenance platform or new experiment is required for this restriction.',
   reentry='A genuinely additional observation, a changed row-to-event map, or an explicitly justified error model would reopen the evidence-combination claim.',
   provenance=['A3:scientific/dsr/cases.json#DSR-W03','A3:scientific/dsr/analytical-observations.json#/W03_underdetermination'],
   note='The old intervention-distinction phrase was insufficient. This repaired branch uses the actual shared observations behind the two fitted claims; it does not equate confounding with a calibrated dependence coefficient.'),
 'DSR-P05':dict(kind='unresolved',carrier='The received purpose/setting/timing evaluation episode and its instrument distinction.',
   source_operand='Post-construction evaluation can be formative; a formal feasibility question and a field-effect question require different evidence.',
   operation='Check whether the actual purpose/timing output determines an event identity, common-root relation, or conditional/joint restriction. It does not: the same output holds in both same-event and independent-event completions.',
   consequence='Withdraw this DB-15 material credit. Preserve the evaluation question and instrument as real contributions at DB-14 and IR-06 and in S-IK-X01; DB-15→DSR-P05 remains separately material.',
   premise='Any future positive needs an actual selected source event/evaluator/root or dependence restriction bound to the combination. It need not estimate a probability or prove the entire receiver.',
   alternative='Use the evaluation-purpose note directly for choosing an evaluation; use the existing DB-15 event table for the independence question.',
   reentry='A source-selected actual event/root or conditional-law operand changes the named combination; a new purpose label or generic author/evaluator caveat does not.',
   provenance=['A3:scientific/dsr/properties.json#/properties/4','A3:scientific/dsr/cases.json#DSR-W08'],
   note='W01 mean-versus-any-error analysis may support a distinct S construction. It does not retroactively make this purpose/timing adapter correct.'),
 'DSR-P06':dict(kind='joint_intervention_root',carrier='W03 before/after ensemble: software and training both change on the same after-row with outcome 6.',
   source_operand='The native situated-intervention countermodel records the paired interventions and one resulting before/after contrast, rather than two isolated interventions.',
   operation='Bind software-change and training-change descriptors to the same after-observation row before combining them as confirmations. Keep two intervention components and one joint contrast as distinct units.',
   consequence='Reject counting the software and training labels as two independent successful intervention trials. The isolated software effect remains underdetermined; no organizational intervention is newly observed.',
   premise='The literal W03 row association is fixed. A sampling model or a justified separate intervention is additional; merely distinct intervention labels do not supply it.',
   alternative='Retain the original two-row joint-intervention table.',
   reentry='A separately obtained intervention/outcome record or changed association may change the common-root restriction.',
   provenance=['A3:scientific/dsr/cases.json#DSR-W03','A3:scientific/dsr/properties.json#/properties/5'],
   note='An explicit row binding replaces the old artifact/practice distinction; no causal identification or statistical-independence theorem is inferred.'),
 'DSR-P09':dict(kind='trace_root',carrier='The W03 case report, its explicit artifact pointer, and the W03 analytical-observation record.',
   source_operand='cases.json labels DSR-W03 and points to analytical-observations.json#/W03_underdetermination; both carry the same stipulated before/after values and unobserved discriminator.',
   operation='Follow the native claim-to-evidence pointer and treat the prose case and JSON calculation as two representations of one constructed W03 witness, not two independently collected data sources.',
   consequence='A separately retrievable, reconstructible report does not supply a second corroborating observation. The off-diagonal prediction remains unobserved across both representations.',
   premise='The native artifact pointer is accurate and the two records agree. It does not establish the accuracy of a hypothetical worldly intervention or eliminate all evaluator error.',
   alternative='One short link to the original two-row witness suffices; no exhaustive rationale capture is required.',
   reentry='A genuinely different source occurrence, corrected pointer, or discrepancy between the linked records requires re-receiving.',
   provenance=['A3:scientific/dsr/cases.json#DSR-W03/artifact','A3:scientific/dsr/analytical-observations.json#/W03_underdetermination','A3:scientific/dsr/properties.json#/properties/8'],
   note='This uses an actual native link, not the generic origin/timing phrase. It shares W03 with DSR-P03 and DSR-P06 and adds no independent empirical support.'),
 'VIS-P03':dict(kind='inherited_experiment_root',carrier='VIS-P03-E01, the inherited Heer–Bostock Experiment 1A observation, and its recorded participation scope.',
   source_operand='E01 identifies VIS-S10, Experiment 1A, 82 MTurk participants, seven encoding types with ten charts each, requested 50 responses per chart, and overlapping participation.',
   operation='Bind this inherited comparison and its restatement to the same Experiment 1A root. Preserve participant versus chart-response units and the explicit participation-overlap warning before any independent-corroboration claim.',
   consequence='The A3 inherited record and S restatement are not replications. Requested responses per chart do not become that many independent people; the record supplies no participant-level covariance or new comparison.',
   premise='The admitted E01 source receipt is accurately scoped. Actual participant/response mapping and any joint error calibration would require raw study evidence not newly received here.',
   alternative='One source-linked experiment note with participant and response units is sufficient.',
   reentry='A new empirical comparison or actual participant-overlap data can refine the restriction; a candidate encoding alone cannot.',
   provenance=['A3:scientific/vis/transport-evidence.json#/records/0'],
   note='No fresh primary-paper review or raw-data reanalysis is claimed. This is received source identity/overlap, not a new human effect.'),
 'VIS-P06':dict(kind='joint_worlds',carrier='VIS-X02 aligned pairs (1,0),(3,2) and opposed pairs (1,2),(3,0), equally weighted within each model.',
   source_operand='The exact pairings preserve both marginals while P(A>B) is 1 in aligned and 1/2 in opposed.',
   operation='Receive each joint pair list and evaluate the event A>B under its declared uniform finite measure; compare the result with the 3/4 decision threshold.',
   consequence='The aligned model selects A; the opposed model does not. Marginals alone do not select one result. This is an existing exact positive control.',
   premise='Within-model worlds have their supplied equal weights and the comparison/threshold are the stated task. No empirical calibration or actual reader advantage follows.',
   alternative='The two-row joint table or explicit probabilities suffice.',
   reentry='A changed pairing, weights, task event or threshold requires recomputation.',
   provenance=['A3:scientific/vis/analytical-results.json#VIS-X02'],note='Positive control retained, now with the actual arrays received rather than merely the words dependence structure.'),
 'VIS-P07':dict(kind='truth_event_partition',carrier='VIS-X03 exhaustive paired binary-response rows with truth=1, faithful response, distorted response, introduced error and corrected error.',
   source_operand='The actual truth table separates a changed wrong→right answer from a changed right→wrong answer; both trigger any-change.',
   operation='Import the event predicates H=introduced error, C=corrected error and D=response change. Verify rowwise D=H∨C and H∧C=false, and E_new=E_old+H−C. This constrains any probability model subsequently placed on these same paired rows.',
   consequence='An any-change probability cannot be substituted for new-error or harm probability. The receiver retains P(D)=P(H)+P(C) and P(E_new)=P(E_old)+P(H)−P(C) without assigning missing probabilities.',
   premise='The binary truth and the paired cases have the supplied meanings; no empirical frequency measure is assigned to the four logically possible rows.',
   alternative='Use the four-row truth table and a truth-sensitive paired score; no larger visualization is required.',
   reentry='Different truth labels, multiclass/error semantics or empirical sampling require a new event mapping.',
   provenance=['A3:scientific/vis/analytical-results.json#VIS-X03','A3:scientific/vis/properties.json#/6'],
   note='The old extraction/decision endpoint phrase is withdrawn as dependence evidence. This is an explicit alternate native analytical instrument branch.'),
 'VIS-P10':dict(kind='truth_event_transfer',carrier='The same native VIS-X03 paired cases; the transported metric is any-answer-change and the intended claim is introduced error.',
   source_operand='VIS-P10 explicitly includes the adverse case where a changed answer becomes more correct; VIS-X03 provides that actual paired row (faithful=0, distorted=1, truth=1).',
   operation='Map source any-change and target introduced-error events on the actual paired table. The wrong→right row belongs to change but not introduced error, so reject the proposed identity before transporting a probability or confidence summary.',
   consequence='A transported change metric cannot stand for deception harm; retain the event-partition constraint and require a truth-sensitive target score. No new human/model modality effect or transfer success is asserted.',
   premise='The target claim truly concerns introduced error with this paired truth definition. Actual receiver/modalities, outcome frequencies and causal effect remain independently unobserved.',
   alternative='Add truth-sensitive paired scoring using the existing table; exact text data can suffice.',
   reentry='A different metric, reference truth, receiver, task or error event must be rebound.',
   provenance=['A3:scientific/vis/analytical-results.json#VIS-X03','A3:scientific/vis/properties.json#/9'],
   note='The mode-name distinction itself is not event dependence. This explicit metric-transfer branch shares one witness with VIS-P07 and is not a second experiment.'),
 'VIS-P12':dict(kind='selected_view_roots',carrier='VIS-X05 rows a(success,.4), b(success,.5), c(failure,2.0), with the literal filter runtime<1.',
   source_operand='The reconstructed selected view contains a,b; the original table contains a,b,c. Selected failure rate is 0, whole-table failure rate is 1/3.',
   operation='Map selected rows back to their original IDs and condition the summary on the filter. Combine selected view and full table by occurrence identity: a,b do not become new observations.',
   consequence='Five description occurrences across view and source represent three source rows. Zero selected failures cannot independently corroborate zero population failures; the full-table descriptive rate remains 1/3.',
   premise='The source IDs, complete three-row domain and filter are correct. Distinct IDs alone do not establish independent sampling or calibrated deployment probabilities.',
   alternative='A three-row source table plus the filter and counts is sufficient.',
   reentry='Changed source rows, filter, identity map, target population or sample mechanism reopens the inference.',
   provenance=['A3:scientific/vis/analytical-results.json#VIS-X05'],
   note='This actual selected-to-source mapping replaces the old generic selected-view distinction.'),
 'KM-P07':dict(kind='common_source_rival',carrier='The native qualitative contrast between agreeing practice accounts copied from common sources and accounts with distinct diagnostic observations.',
   source_operand='The source explicitly supplies common sources as an alternative explanation of agreement and a shared diagnostic test as an inquiry option; it supplies no numeric confidence or established independent sample.',
   operation='Keep a common-source completion in the receiving explanation set when only agreement is supplied. An independence-based corroboration claim is unsupported until additional origin/test evidence excludes that completion.',
   consequence='Repeated agreement alone is not credited as independent confirmation. Known shared roots can be grouped; merely different tellers are not proof of conditionally independent errors.',
   premise='Actual origin relationships and test opportunities require source-sensitive inquiry. Different roots, if later known, still do not by themselves entail independent errors.',
   alternative='A qualitative common-source warning and one targeted independent diagnostic question suffice; no calibration is needed.',
   reentry='New observations or a justified origin/error model may alter corroboration.',
   provenance=['A3:scientific/km/properties.json#/properties/6'],
   note='Positive qualitative control retained. Account symbols would be logical roles, not invented empirical witnesses.'),
 'KM-P10':dict(kind='unresolved',carrier='The current guidance/history distinction and the received weak-evaluator caution.',
   source_operand='Retiring active guidance does not require erasing its history; a weak evaluator can delete useful experience.',
   operation='Inspect whether the current product supplies a specific retained/deleted record, evaluator occurrence, shared evidence relation or conditional error law. Its current distinction supplies none of those bound operands.',
   consequence='Withdraw separate DB-15 material credit at this direct interface, while retaining the real renewal/historical-preservation contribution and the adverse evaluator finding at its source scope.',
   premise='A future positive may be only a qualitative dependence restriction, but it must be bound to an actual selection/evaluation product; a citation or the word evaluator alone is insufficient.',
   alternative='A conditional/dormant guidance note with retained history suffices for renewal; use an actual event/root note for DB-15.',
   reentry='Receive an actual selected/deleted assessment trace or explicitly bound same-evaluator relation; do not infer all evaluator errors are correlated from low quality alone.',
   provenance=['A3:scientific/km/properties.json#/properties/9','A3:scientific/km/sources.json#KM-S21'],
   note='The native weak-evaluator adverse evidence is not rejected. Unknown correlation and missing record-level binding remain different from low evaluator quality.'),
 'KM-P11':dict(kind='selection_condition',carrier='A3 success-selection/evaluator constraint instantiated on the already supplied S-IK-X01 twelve stipulated A/B episode rows.',
   source_operand='The native technical-memory property distinguishes success-only, mixed-outcome and raw-trace selection; S-IK-X01 already supplies A-success selection e01–e09 from e01–e12.',
   operation='Set the existing selection event S={A=1}, retain episode identity, and compare P(A∩S) with P(A)P(S) under the explicit uniform finite descriptive measure. Reuse of the selected success is not an independent corroboration of that same success.',
   consequence='P(A)=P(S)=3/4; P(A∩S)=3/4 differs from 9/16; P(A|S)=1 while the full-domain rate is 3/4. A success-selected report is conditional evidence, not a new independent test.',
   premise='The finite rows, complete domain and stipulated uniform descriptive measure are given; real evaluator error, task shift, deployment calibration and independent held-out outcomes are separate.',
   alternative='Directly read the twelve-row table and the filter; a new memory system or experiment is unnecessary.',
   reentry='Changed selection, held-out observations, altered task domain or a supplied conditional-independence model reopens the relevant restriction.',
   provenance=['A3:scientific/km/properties.json#/properties/10','S:studies/information_knowledge/finite-results.json#S-IK-X01'],
   note='New S receiving calculation on preserved S operands, not a new A3 empirical result. The A3 property supplies the selection distinction; S supplies this explicit interpretation and finite carrier.'),
 'KM-P12':dict(kind='workplace_units',carrier='KM-S20/QJE workplace study as admitted: 5,172 customer-support workers, repeated chats and selected/noisy outage evidence.',
   source_operand='The source identifies one workplace study and distinguishes worker, chat, assistance-availability and outage outcome units.',
   operation='Bind the received A3 workplace finding and its S restatement to KM-S20. Keep chat records nested within the named worker/study units when evaluating an independent corroboration claim; no raw worker/chat identifiers are invented.',
   consequence='Multiple summaries are still one inherited study; repeated chats do not automatically become new workers or independent studies. Assistance and unsupported learning remain distinct endpoints.',
   premise='The admitted study-level receipt is accurate. Actual overlap counts, cluster/error dependence and unavailable worker-level outcomes remain unknown.',
   alternative='One study-root note with worker/chat distinctions and the outage qualification suffices.',
   reentry='An independently obtained study, actual cluster IDs, changed study version or new unsupported-use evidence can change the combination.',
   provenance=['A3:scientific/km/sources.json#KM-S20','A3:scientific/km/properties.json#/properties/11'],
   note='This re-receives the already meaningful worker/chat/study distinction; it does not repeat the workplace investigation or estimate an effect.'),
 'KM-P14':dict(kind='unresolved',carrier='The empirical-premise challenge versus authorized normative-goal change distinction.',
   source_operand='A factual discrepancy may motivate an alternative account but does not itself authorize replacing an objective.',
   operation='Check whether that distinction restricts the current DB-15 event/root model. Same-event and independent-event completions preserve the source distinction, so no such restriction is supplied.',
   consequence='Withdraw material credit in the DB-15 direction. Preserve the premise-revision, authority and historical-account science at its supported receiving destinations; retain the independent DB-15→KM-P14 counterexample contribution.',
   premise='Authority and validity are separate from stochastic independence. A future dependence claim needs a concrete source-supported event/root/error relation.',
   alternative='Use the source note directly to distinguish empirical revisions and normative choices.',
   reentry='An actual premise test with a bound evidence-root or conditional-event product may contribute; objective authority alone will not.',
   provenance=['A3:scientific/km/properties.json#/properties/13'],
   note='No authority is acquired or normative objective changed by this scientific correction.'),
 'C-P01':dict(kind='conditional_error',carrier='C-W02 finite reuse model with event C=relevant change and E=numerically incorrect cached answer.',
   source_operand='The source explicitly distinguishes p=P(C) from q=P(E|C), and assumes no incorrect cached answer on the unchanged relevant version in the numerical-error sensitivity.',
   operation='Use the conditional product P(E∩C)=P(C)P(E|C), not an independence assumption or substitution q=1. Under the stated unchanged-correct premise, P(E)=pq and numerical-error cache loss is 1+50pq.',
   consequence='At supplied p=1/5,q=1/5, error probability is 1/25 and cache cost 3 versus checked 4 and fresh 6; q=1 instead gives cache cost 11. The different loss event can change the policy.',
   premise='The unchanged-correct assumption, supplied p/q, loss 50, exact check and stable snapshot are independent premises. If unchanged answers can be wrong, add P(E|¬C)(1−p). No conditional independence is presumed.',
   alternative='Directly use the source three-policy cost table or fresh calculation.',
   reentry='Changed loss event, check errors, q, p, unchanged error probability or cost horizon requires reconsideration.',
   provenance=['A3:scientific/composite/properties.json#/0','A3:scientific/composite/study-inputs.json','A3:scientific/composite/study-results.json#/reuse'],
   note='Positive conditional-error control retained; lifecycle cost coefficients are not themselves event dependence.'),
 'C-P03':dict(kind='matched_context_roots',carrier='The actual retained C-W06 responses R17, R29 and R43, each scored on fixed criteria A–H by the author.',
   source_operand='C-P03 explicitly cites the bounded C-W06 receiving evidence: three fresh contexts, eight fixed correlated tasks, one occurrence per format, shared model family and common content/oracle.',
   operation='Group each A–H score vector by its actual response occurrence; bind the shared oracle/content and model-family qualification before any independent-trial or format-effect inference.',
   consequence='There are three response occurrences and 24 criterion judgments, not 24 independent receiver trials. Each form passed 8/8 at the predeclared scope; shared model family and one occurrence per form leave population dependence and general format superiority/equivalence unestablished.',
   premise='The preserved author assessment and occurrence receipts are accurately received. Fresh contexts are distinct occurrences, but do not establish independent errors. No new participant run or raw scoring requalification is performed.',
   alternative='A three-row table of response IDs, criteria and limitations suffices; ordinary prose remains the observed sufficient cheaper encoded-input comparator.',
   reentry='Actual replication with a defensible design/error model, new receiver type or changed criterion can alter inference; more descriptions of these same responses cannot.',
   provenance=['A3:scientific/composite/properties.json#/2/bounded_receiving_evidence','A3:scientific/composite/matched-receivers/AUTHOR-ASSESSMENT.json','A3:scientific/composite/matched-receivers/PROTOCOL.json'],
   note='Explicit replacement by a distinct native branch. The old break-even/lifecycle output is false as DB-15 evidence and remains preserved in QF02-BEFORE-CONTRACTS.json; its valid cost science is retained at DB-13 and IR-10.')
}

opposite_reasons={
 'DSR-P03':'The supplied same-event .8 versus invalid .96 counterexample is an actual rival/claim-support discriminator; it changes which confidence conclusion the DSR claim map can support. It is not the return of DSR W03.',
 'DSR-P05':'A1 supplies the concrete same-root versus independent-root evaluation question and numerical discriminator .8 versus .96. DSR-P05 receives an evaluand/comparison/inference limit; participant recruitment and field inference remain independent.',
 'DSR-P06':'The .8/.96 counterexample supplies no actual participant/practice/intervention sequence for a situated ensemble. A future trace might receive it, but the currently declared direct operation remains unresolved.',
 'DSR-P09':'A1 supplies the actual common-root assumption, calculation and rejected alternative for a reconstructible rationale. The rationale can now identify why .96 fails and what source change would reopen it; no general transparency efficacy is inferred.',
 'VIS-P03':'A1 supplies the numerical quantity and required common-root caption for an encoding candidate: .8 rather than .96. That is a concrete display task without an observed perceptual advantage.',
 'VIS-P06':'A1 supplies a different finite dependence case, duplicate derivations of one event. The uncertainty receiver excludes .96 and retains .8 for this model; this is not inferred by reversing VIS-X02.',
 'VIS-P07':'A1 supplies a concrete correct answer and erroneous comparison for an evaluation endpoint concerning evidence confidence. The criterion cannot credit .96 for shared E; no reader-performance result is claimed.',
 'VIS-P10':'The A1 event model supplies a condition for transfer of the displayed probability: a receiver preserving common root must preserve .8. A different model/independent event does not inherit that answer. Actual modality performance remains open.',
 'VIS-P12':'The A1 source has an event-dependence result but no actual rendered/filter/view-state reconstruction at this declared interface. The current direct direction remains unresolved; this does not negate the opposite VIS-X05 source-view contribution.',
 'KM-P07':'The A1 counterexample supplies an actual rival to treating agreement as independent support and an explicit diagnostic common-root question. It does not establish a practice community or its observed success.',
 'KM-P10':'The actual invalid .96 extension can be withdrawn from current guidance while the source-valid .8 result and reason remain. This is a specific renewal candidate; it does not establish utility or authorize deletion.',
 'KM-P11':'A1 supplies a concrete conditional experience record, common-root context and .8/.96 discriminator. A selector can retain it as a candidate memory item; no observed technical-memory gain is asserted.',
 'KM-P12':'The existing forward contract explicitly binds DB-15 to KM-S20 study summaries and repeated worker chats. The root principle prevents summary/worker pseudoreplication while the .8 number remains a separate illustrative A1 model, not a workplace estimate.',
 'KM-P14':'The .8/.96 calculation is a real counterexample to the empirical independence premise and a changed-premise test. It supplies no authority to change goals; this direction is independent of the failed normative-distinction→DB-15 transfer.',
 'C-P01':'A1 supplies a conditional source result and a receiver requirement to preserve or reassess common-event identity. That selects a concrete reuse condition; it does not prove a cost advantage or reuse reliability.',
 'C-P03':'The invalid .96 rule can be excluded from active guidance while the historical calculation and common-root premise are retained. That is a specific renewal input; its real lifecycle value remains unmeasured.'}

members=[]
for source in ids:
 sid=source.split(':')[1]; s=spec[sid]; o=opposites[source]
 status='examined_unresolved' if s['kind']=='unresolved' else 'material'
 destinations=[{'target':c['target'],'contract_id':c['id'],'source_operand':c['source_operand'],'actual_received_output':c.get('actual_received_output')} for c in contracts if c['source']==source and c['status']=='material' and c['target'] in ['A1:DB-13','A1:DB-14','A1:IR-06','A1:IR-10','A1:AR-08','A1:CI-03']]
 m={'id':f'QF02-{sid}','source':source,'target':'A1:DB-15','old_status':'material','new_status':status,
    'pair_id':'A1:DB-15|'+source,'orientation':'reverse','old_block_id':'IK-A3-DB-15-material',
    'new_block_id':'IK-A3-DB-15-'+status,
    'product_action':('WITHDRAW_UNSUPPORTED_SEPARATE_CREDIT' if status=='examined_unresolved' else 'RETAIN_POSITIVE_CONTROL_WITH_ACTUAL_OPERANDS' if sid in ['VIS-P06','KM-P07','C-P01'] else 'WITHDRAW_OLD_PRODUCT_AND_REPLACE_WITH_BOUND_SOURCE_BRANCH'),
    'operation_kind':s['kind'],'carrier':s['carrier'],'actual_source_operand':s['source_operand'],
    'interpretation_mapping':s['operation'],'receiving_operation':s['operation'],'changed_consequence':s['consequence'],
    'independent_premises':s['premise'],'cheap_alternative':s['alternative'],'reentry':s['reentry'],
    'provenance':s['provenance'],'original_product_disposition':s['note'],
    'native_property_locator':claims[source]['native_locator'],'native_record_sha256':claims[source]['native_file_sha256'],
    'old_contract_id':old[source]['id'],'old_product':old[source]['actual_received_output'],
    'evidence_ceiling':'Literal admitted native case or explicitly stated S finite construction; no new empirical calibration, participant trial, general efficacy, scientific priority or independent terminal acceptance.',
    'resource_consequences':'Uses existing records and bounded arithmetic only. Source recovery, checking, mapping, coordination, preparation, later review and maintenance still cost resources; no measured owner saving or runtime budget increase.',
    'appropriate_other_receivers_preserved':destinations,
    'opposite':{'source':'A1:DB-15','target':source,'old_status':o['status'],'new_status':o['status'],'contract_id':o['id'],'independent_reason':opposite_reasons[sid],
      'actual_source_operand':o['source_operand'],'receiving_operation':o['receiving_operation'],'actual_received_output':o.get('actual_received_output'),'independent_premises':o['independent_premises'],'cheap_alternative':o['cost_and_cheaper_alternative']}}
 members.append(m)
write('QF02-MEMBER-DISPOSITIONS.json',{'finding':'QF02','status':'AUTHOR_CORRECTED_PENDING_EXISTING_INDEPENDENT_FUNCTIONS','causal_population':ids,'material_after':sum(m['new_status']=='material' for m in members),'unresolved_after':sum(m['new_status']=='examined_unresolved' for m in members),'members':members})
write('QF02-DIRECTIONAL-DELTAS.json',[{k:m[k] for k in ['source','target','pair_id','orientation','old_block_id','new_block_id','old_contract_id','old_status','new_status','product_action','carrier','actual_source_operand','interpretation_mapping','receiving_operation','changed_consequence','independent_premises','cheap_alternative','reentry','provenance','original_product_disposition','opposite']} for m in members])

read_paths=[
 CORE/'data/CANONICAL-POPULATION.json',IK/'receiving_cases.py',IK/'build_pair_accounting.py',IK/'contracts.json',IK/'pair-accounting.json',IK/'finite-results.json',IK/'REPORT.md',IK/'inquiry.json',IK/'neutral-intake.json',
 A3/'scientific/dsr/cases.json',A3/'scientific/dsr/analytical-observations.json',A3/'scientific/dsr/properties.json',
 A3/'scientific/vis/analytical-results.json',A3/'scientific/vis/transport-evidence.json',A3/'scientific/vis/properties.json',
 A3/'scientific/km/properties.json',A3/'scientific/km/sources.json',
 A3/'scientific/composite/properties.json',A3/'scientific/composite/study-inputs.json',A3/'scientific/composite/study-results.json',
 A3/'scientific/composite/matched-receivers/AUTHOR-ASSESSMENT.json',A3/'scientific/composite/matched-receivers/PROTOCOL.json',
 A1/'research/database/probe-results.json',A1/'research/database/Database-Systems-Research.md',
 ROOT/'received-qualification/qualification-s-v1/directional/IMKE-S-Focused-Continuation-Order.md',
 ROOT/'received-qualification/qualification-s-v1/directional/DIRECTIONAL-FIRST-FUNCTION-CONTRIBUTION.md',
 ROOT/'received-qualification/qualification-s-v1/directional/causal-populations.json',
 ROOT/'received-qualification/qualification-s-v1/directional/independent-receiving-witnesses.json',
 ROOT/'received-qualification/qualification-s-v1/first/IMKE-S-First-Scientific-Judgment.md',
 ROOT/'received-qualification/qualification-s-v1/adversary/IMKE-S-Adversarial-Scientific-Judgment.md']
write('QF02-SOURCE-READ-SCOPES.json',{'scope':'Complete focused continuation order; QF02 sections and exact populations; all sixteen native records and both directions; listed case sections/fields. Large result files were received selectively for the stated operands, not claimed wholly reread or independently requalified. No new primary-paper reading or empirical result.',
 'sources':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in read_paths],
 'read_limitations':['C-W06: occurrence metadata, score vectors and dependence/design limits received from the qualified author assessment; no fresh independent rescoring of raw responses.','KM-S20 and VIS-P03-E01: admitted source receipts, not newly read primary papers or raw data.','KM-P11 conditional calculation: existing S stipulated rows, not an A3 participant dataset.','A1/A2/A3 remain immutable and their six terminal judgments are not reopened.']})
print('Prepared',len(members),'members:',sum(m['new_status']=='material' for m in members),'M,',sum(m['new_status']=='examined_unresolved' for m in members),'U; all 16 opposites separately assessed.')
