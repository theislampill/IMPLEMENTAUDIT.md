"""Render a manually selected semantic port analysis; not a relation-discovery algorithm.
The explicit selections below are author judgments. Generated coverage is mechanical only.
"""
from pathlib import Path
import json,hashlib,itertools
from receiving_cases import CASES,receive
from db15_receiving import RETAINED_SOURCES,decorate_contract,decorate_block
R=Path(__file__).resolve().parent
A1=Path('inputs/A1-Information-Science-Author-Subject-v2/A1-Author-Subject-v2/scientific-core')
A3=Path('inputs/A3-L3-Frozen-Author-v3/A3-L3-author-v3')
a1=json.loads((A1/'research/integration/CANONICAL-CLAIMS.json').read_text())['claims']
a3=json.loads((A3/'model/properties.json').read_text())
A={x['id']:x for x in a1};B={x['id']:x for x in a3}
ALL1=list(A);ALL3=list(B)
def sel(s,pop):
    if s=='*':return list(pop)
    return s.split()

# Complete per-source scientific operands. These identify received examples, not newly run A studies.
# A3 receives the claim's scoped content, never the rejected universal that motivated it.
P1={
'DB-01':('same numeral with milliseconds versus seconds; object/role key distinguished from value equality','interpretation map and identity-sensitive answer','research/database/Database-Systems-Research.md#31-independence-does-not-choose-the-right-meaning'),
'DB-02':('constraint-valid date or authentic measurement record whose worldly assertion is false','separate internal-admissibility and external-evidence verdict','research/database/Database-Systems-Research.md#43-structural-consistency-does-not-establish-worldly-truth'),
'DB-03':('AB/AC projections of {(a,b1,c1),(a,b2,c2)} add two spurious join tuples; declared part→price permits a different lossless split','lossless-join condition and concrete failed decomposition','research/database/Database-Systems-Research.md#32-normalization-is-conditional-reconstruction-not-an-aesthetic-rule'),
'DB-04':('one expenditure 100 joined to two labels yields 200 under label-occurrence counting and 100 under expenditure-once counting','explicit counted unit and denominator/query interpretation','research/database/Database-Systems-Research.md#41-correct-execution-can-answer-the-wrong-question'),
'DB-05':('missing amount has permitted completions 0 and 10; threshold >5 is undecided','possible-world boundary on absence-based conclusions','research/database/Database-Systems-Research.md#42-unknown-absent-and-false-require-different-evidence'),
'DB-06':('two on-call transactions clear disjoint flags after reading one snapshot, violating the at-least-one invariant','state, schedule and invariant separated from snapshot coherence','research/database/Database-Systems-Research.md#51-transaction-correctness-is-a-family-of-obligations'),
'DB-07':('release-1 PASS joined by name to release-2 requirement; context join supplies no applicable observation','version/context-qualified evidence relation','research/database/Database-Systems-Research.md#52-when-recorded-and-when-valid-are-different-questions'),
'DB-08':('left-origin x and right-origin x both become union {x}; origin question is lost unless a tag is retained','question-specific loss witness and origin-residual repair','research/database/Database-Systems-Research.md#53-a-schema-transformation-can-preserve-values-and-lose-answers'),
'DB-09':('source locator, positive witness set, derivation and future-update dependency answer different questions','typed explanation choice and unsupported-use boundary','research/database/Database-Systems-Research.md#61-different-explanations-need-different-artifacts'),
'DB-10':('positive relational annotation laws do not automatically cover difference, aggregates or a natural-language summary','operator-domain qualification on a claimed explanation','research/database/Database-Systems-Research.md#62-difference-and-aggregation-are-substantive-extensions'),
'DB-11':('certain answers over mapping solutions differ from answers invariant across policy-selected repairs','explicit admissible-instance/conflict policy','research/database/Database-Systems-Research.md#71-mapping-semantics-determine-what-an-integrated-answer-means'),
'DB-12':('R={a}, S={} gives a in R EXCEPT S; insertion into S removes it despite no old positive witness of that row','negative/predicate dependency and selective-rederivation obligation','research/database/Database-Systems-Research.md#72-a-view-can-be-maintained-cheaply-only-with-the-right-changes'),
'DB-13':('direct read/scan is an available plan; setup, updates, calibration and checking belong to its comparison horizon','plan-space and all-in-cost input; no native measured benefit','research/database/Database-Systems-Research.md#81-physical-optimization-has-a-bounded-objective'),
'DB-14':('agreement with a versioned semantic-query reference can preserve its systematic error; upstream summary can change downstream filter quality','reference-relative versus task-relative evidence boundary','research/database/Database-Systems-Research.md#82-current-frameworks-change-the-cost-problem-and-the-guarantee'),
'DB-15':('two displayed derivations depend on the same event of probability .8; independence would falsely yield .96','shared-event identity and model-relative dependence correction','research/database/Database-Systems-Research.md#61-different-explanations-need-different-artifacts'),
'DB-16':('max(10,5)+1 equals max(10,4)+1 =11 although the second local branch improves','specific strictness counterexample; representative-preservation remains separate','research/database/Database-Systems-Research.md#9-a-scoped-analytical-challenge-to-pareto-composition'),
'IR-01':('humid-operation need differs from topical similarity to dry-success descriptions','explicit information need and separate relevance dimensions','research/retrieval/IR-REPORT.md#4-need-interaction-feedback-and-useful-surprise'),
'IR-02':('rank scores .1,.2,.7 and 27,37,87 give the same order','ranking/representation candidate without calibrated probabilities','research/retrieval/IR-REPORT.md#3-ranking-methods-what-their-mechanisms-can-and-cannot-establish'),
'IR-03':('provided vocabulary moves a decisive passage from rank 2 to 1; misleading expansion moves it to 3','attributed query change and information-added distinction','research/retrieval/IR-REPORT.md#9-executed-discriminators-and-what-they-actually-show'),
'IR-04':('two topical successes omit an adverse condition under a two-item budget; a less topical adverse passage changes support','selected evidence portfolio with dependence/omission rationale','research/retrieval/IR-REPORT.md#4-need-interaction-feedback-and-useful-surprise'),
'IR-05':('omitted-positive labels reverse AP comparison; a judged-only metric does not reconstruct systematically omitted positives','evaluated population, judgment process and unresolved-label burden','research/retrieval/IR-REPORT.md#5-evaluation-judgments-metrics-transfer-and-justified-outcomes'),
'IR-06':('topical nDCG@2 of 1 omits the required adverse fact, while .5912 includes it','ranking proxy separated from the declared consequential endpoint','research/retrieval/IR-REPORT.md#9-executed-discriminators-and-what-they-actually-show'),
'IR-07':('an exact received passage can lose its qualifier in an answer; support map binds actual claims to passages','evidence-use/support map with interpretation limits','research/continuation/OPTIMIZER-RECEIVING.md'),
'IR-08':('old method success with unknown/mismatched version or condition remains a candidate with unknown/failed applicability','task-sensitive applicability input without erasing historical validity','research/retrieval/IR-REPORT.md#10-scientific-worked-cases-beyond-the-arithmetic-fixture'),
'IR-09':('STOP and incomplete model are distinct; coverage of examined alternatives is not complete global feasibility','scoped residual uncertainty, stopping and precise reopening condition','research/continuation/INQUIRY-DECISION-MECHANISM.md'),
'IR-10':('finite D/T/STOP model yields D then T only on null with gain 53/25; competent posterior-aware table ties planner','conditional next-question policy and separately supplied forecasts/costs','research/continuation/INQUIRY-DECISION-MECHANISM.md'),
'AR-01':('byte-identical draft and approval are different activity/role occurrences','record occurrence identity and contextual relation','research/continuation/OPTIMIZER-RECEIVING.md'),
'AR-02':('genuine faulty laboratory log is evidence of what was observed/believed, without guaranteeing the measured proposition','distinct authenticity, reliability, usability and truth assessments','research/archives/ARCHIVAL-SCIENCE-REPORT.md#22-authenticity-is-not-a-single-quantity-called-trust'),
'AR-03':('appraisal chooses a population under declared future questions and may retain failed experience for diagnostic value','selection/omission rationale and reappraisal condition','research/archives/ARCHIVAL-SCIENCE-REPORT.md#3-appraisal-competing-answers-to-what-deserves-preservation'),
'AR-04':('original description and attributed later correction remain separate assertions; new name supplies a finding route','layered descriptive revision without independent corroboration','research/archives/ARCHIVAL-SCIENCE-REPORT.md#5-description-representation-and-current-automation'),
'AR-05':('unit/codebook context unavailable after creation cannot be reconstructed from an invented plausible label','capture-before-loss requirement for a named future question','research/archives/ARCHIVAL-SCIENCE-REPORT.md#4-time-custody-and-the-scope-of-recordkeeping'),
'AR-06':('120 milliseconds and 120 microseconds share bits but require different codebooks; known receiver knowledge may suffice','receiver/objective-specific interpretation dependency','research/archives/ARCHIVAL-SCIENCE-REPORT.md#6-preservation-means-maintaining-a-usable-relationship-to-meaning'),
'AR-07':('extraction retains symbols while losing which table value belongs to which row','objective-specific relation-preservation condition','research/archives/ARCHIVAL-SCIENCE-REPORT.md#6-preservation-means-maintaining-a-usable-relationship-to-meaning'),
'AR-08':('superseded approval remains historically authentic but does not decide current permitted use','historical account plus separate current-use assessment','research/archives/ARCHIVAL-SCIENCE-REPORT.md#22-authenticity-is-not-a-single-quantity-called-trust'),
'AR-09':('two histories share Method A passed but differ in humid support; method-only question is still determined','question-fiber collision and material distinction to reopen','research/archives/ARCHIVAL-SCIENCE-REPORT.md#7-a-precise-discriminator-for-economical-knowledge-retention'),
'AR-10':('distributed data and codebook require actual maintenance/access responsibility; central copy is a sufficient alternative','responsibility/access map over a stated horizon','research/archives/ARCHIVAL-SCIENCE-REPORT.md#4-time-custody-and-the-scope-of-recordkeeping'),
'AR-11':('institutional naming can omit a material attributed community perspective without making one contributor representative of everyone','declared scope, known omission and attribution-preserving alternative','research/archives/ARCHIVAL-SCIENCE-REPORT.md#5-description-representation-and-current-automation'),
'AR-12':('unchanged query over changed data differs from a prior issued report; snapshot may suffice for the historical question','dynamic subject and recreating-versus-rerunning distinction','research/archives/ARCHIVAL-SCIENCE-REPORT.md#6-preservation-means-maintaining-a-usable-relationship-to-meaning'),
'CI-01':('filter-before-top2 and ranked refill recover humid adverse/positive records; top2-then-filter misses both','applicability-qualified evidence set and retained unknowns','research/integration/INTERNAL-SYNTHESIS.md#2-selection-and-applicability-a-constructive-interaction-with-a-cheap-alternative'),
'CI-02':('three scoped history projections are injective on original domain despite missing literal author field; coarser summary collides','determination versus available decoder versus observed receiving','research/integration/INTERNAL-SYNTHESIS.md#3-preservation-relative-to-a-question-useful-composition-established-mathematics'),
'CI-03':('nine independent baseline edits show existing-positive-witness invalidation misses three changes; broader screen agrees at its admitted scope','change-screen result and bounded dependency/re-entry map','research/integration/INTERNAL-SYNTHESIS.md#4-selective-rederivation-requires-more-than-the-witnesses-of-yesterdays-answer'),
'CI-04':('feedback adds an attributed alternate description; later retrieval of that derived description is not a new witness','source-versus-description dependency and changed discovery route','research/integration/INTERNAL-SYNTHESIS.md#5-feedback-can-improve-description-without-manufacturing-independent-confirmation'),
}
assert set(P1)==set(A)
# Receiver operations are explicit interpretations of A3's actual ports. Each selected source
# supplies the case/operand above. No effect or human competence is inferred from a candidate.
T3={
'DSR-P01':('Use the source case as the candidate/comparator situation; evaluate the particular lost distinction or preserved output against the named task criterion, rather than adopting the intermediate source metric as fitness.','A complete artifact-in-use criterion, consequence values, comparable opportunities and actual task evidence remain independent.','A common artifact/use criterion for the source example'),
'DSR-P02':('Use the source counterexample or changed question to produce an old-frame/new-frame delta; retain the old failed objective and identify the new distinction that the candidate must represent.','The source supplies a discriminating surprise, not a measured co-evolution effect or permission to replace the objective.','An actual frame-revising surprise and preserved original task'),
'DSR-P03':('Classify the source result at its actual bearer: finite model, methodological constraint, inherited observation or observed receiving. Remove the inference to method efficacy/general transfer that the same evidence cannot support.','Independent causal rivals, target inclusion and efficacy observations remain open.','A shared claim/evidence comparison rather than merely a source title'),
'DSR-P04':('Instantiate a conditional prescription from the source operation and expose the exact changed assumption that blocks direct reuse; carry its adequate direct alternative into the receiving construction.','Available local operations, correspondence and target evaluation remain independent.','A source mechanism and receiving context with a stated changed premise'),
'DSR-P05':('Select the source-specific discriminator: check the actual equality/association/coverage/interpretation contrast in the source case before asking for a field effect; keep the study claim at that level.','Participant availability, new-system inclusion, inferential adequacy for a stronger claim and study cost remain independent.','A decision-changing uncertainty and an applicable evaluation instrument'),
'DSR-P06':('Use the attributed description/query revision as one versioned artifact/participant-feedback event in a proposed situated episode; distinguish that partial event from a demonstrated joint practice change.','Actual participant roles, practice, intervention sequence, outcomes and uncontrolled influences remain open.','A common participant–artifact–practice episode; generic case data alone is not a situated intervention trace'),
'DSR-P07':('Compare the proposed mechanism with the named A1 construction as actual prior intellectual content. Record the surviving delta and reject priority for a relabeling of the already received mechanism.','Wider-priority search and the complete target inheritance comparison remain independent.','A material candidate mechanism to compare with the received prior mechanism'),
'DSR-P08':('Receive the named operation and cheap substitute as concrete alternatives; exclude the source counterexample variant when its stated task constraint fails, without claiming global optimum outside that space.','Additional feasible alternatives, choice costs and implementation correspondence remain independent.','A common construction space with the source operation as a usable primitive or violated constraint'),
'DSR-P09':('Retain the source case, its interpretation and the actual limit of its derivation as a reconstructible rationale: a receiver can reopen the same operative premise instead of a free-standing conclusion.','Actual reader reconstruction, source access and general transparency benefit remain independent.','A consequential reasoning choice and recoverable evidence path'),
'DSR-P10':('Name the exact source uncertainty or cheap control as an inquiry option; preserve the distinction between a question already settled analytically and a different unperformed empirical comparison.','Outcome values, costs and choice of mandatory criteria remain independent; no unrelated cost totals are added.','A common decision whose ranking could change after the named uncertainty is resolved'),
'DSR-P11':('Use the source-defined input/evaluator/reference distinction to specify one element of a bounded generator/candidate trial, such as holding source evidence and criterion fixed while changing a query or summary.','An actual generator, baseline/candidate execution, externally anchored criterion and comparative observations remain independent; no autonomous improvement follows.','A concrete generator–candidate–evaluator arrangement admitting the source object'),
'VIS-P01':('Translate the source association, quantity, identity or epistemic distinction into a labelled table/legend constraint; reject a view that merges meanings which the source case separates.','Reader access, task abstraction and measured effectiveness remain independent.','Typed data and a representation task whose relation/meaning is specified'),
'VIS-P02':('Bind the source question and loss witness to the intended reader operation; distinguish a correct rendering of its values from an abstraction that answers the wrong question.','Current reader and domain validation remain independent.','An intended receiving question and candidate abstraction on the same objects'),
'VIS-P03':('Take the actual quantities/scale and comparison in the source case as an encoding task operand. This creates a candidate/evaluand; select no human-perception result unless its actual source task and population match.','No candidate proves lower error, current efficacy, speed, learning or a source-result transport.','Actual quantitative operands, comparison, display and reader profile; a general rule or provenance label is not such an operand'),
'VIS-P04':('Co-locate the actual source relation and its question in a keyed table so the receiver can perform its specified join, grouping, comparison or recomputation; report information equivalence to the full source.','Availability of that operation to the actual receiver and economic advantage remain independent.','A particular reconstructible relation and inference rule, not a generic assertion that a diagram would help'),
'VIS-P05':('Expose the source selection/query/filter or version state as a reversible view choice; compare selected and full states without presenting a different information set as a pure format gain.','Actual interface operations, navigation cost and observed discovery remain independent.','A source operation with inspectable alternative states and a reader goal'),
'VIS-P06':('Carry the source possible-world set, uncertainty bound or shared-event dependence into the displayed range/unknown or probability interpretation; do not plot unknown as zero or derived copies as independent.','Calibration, loss/threshold and actual receiver understanding remain independent.','A task-relevant uncertainty or dependence object; a cost/identity distinction alone does not determine a distribution'),
'VIS-P07':('Set the source output as the intermediate quantity and its stated receiving consequence as the endpoint; compare the adequate direct/table control under the same information.','Actual performance observations, outcome validity and complete cost remain independent.','A declared consequential endpoint and an information-comparable alternative'),
'VIS-P08':('Use the exact source context/denominator/identity distinction to test the claim implied by a caption or selected view; expose the misleading inference even when displayed values are literally correct.','Intent to deceive and actual reader error remain independent.','An explicit message using the source datum, with its scope and implied inference'),
'VIS-P09':('Map the source quantities/labels/associations to the specific grouping/description operation needed to inspect them, with a keyed text/table route; this is an operation requirement, not current accessibility success.','Reader modality/expertise, actual operation availability and current use remain independent.','Concrete semantic associations and a compatible accessible operation; a generic candidate is insufficient'),
'VIS-P10':('Use the source result/evidence kind to separate mathematical decoding, model response and human outcome; identify the extra recipient/modal correspondence needed before claiming transported efficacy.','Matched receiving experiment and actual intended-reader outcome remain independent.','An explicit source-result to receiving-population claim, not an untyped claim of general usability'),
'VIS-P11':('Compare the source coarsened/selected representation with its explicit alternative; the difference supplies a candidate inadequacy or a lost distinction, not a causal explanation of real behavior.','Cause, generality and empirical prevalence remain independent.','Actual observations or finite rows, a candidate abstraction and a material rival view'),
'VIS-P12':('Bind the source rows/versions, relevant query or filter and the interpreted claim into a reconstructible evidence-view state; preserve a route to omitted source context.','Source truth, current applicability and observed reconstruction remain independent.','A particular analytical view/filter state over identifiable source data'),
'KM-P01':('Receive the source identity, relation and interpretation route as a recoverable historical contribution; distinguish the requested reconstruction from its current usefulness.','Durable access, missing codebooks, actual reader performance and appropriate action remain independent.','A particular retained contribution and present recovery question'),
'KM-P02':('Use the explicit source case and its contrary variant as a worked articulation/practice operand; the receiver is asked to discriminate the stated condition, not merely repeat the conclusion.','Actual practice, skill under variation and reduction of expert dependence remain independent.','A specified example/rule and practice distinction; no human knowing is inferred from a stored account'),
'KM-P03':('Use the source-generated alternative description, representation or inquiry as an explicit candidate for conceptual combination; identify whether the output is new construction or articulation of already available content.','An actual common creation problem and observation of interaction remain independent.','A specified common creation problem, substantive source concept/experience and generation operation'),
'KM-P04':('Select the source distinction needed for the receiver task and retain its independent evidence/reopening path; omit irrelevant detail only when the declared question still determines the answer.','Receiver knowledge, actual cost and successful adaptation remain independent.','A receiver/task profile and the contribution it must diagnose, adapt or compare'),
'KM-P05':('Treat the source resource/location/context entry as a concrete directory or retrieval input for a declared technical analogue; request the codebook/expertise contribution at that route.','Competence, present availability, communication success and a human transactive-memory inference remain independent.','An actual source/expertise directory entry and compatible retrieval/communication route'),
'KM-P06':('Use the source context or interpretation mismatch to distinguish missing recipient resources from a false source claim; specify the missing codebook, operation or local condition to adapt.','Real transfer success and causal attribution remain independent.','A source practice/rationale and local recipient constraint linked by a substantive mapping'),
'KM-P07':('Receive the source anomaly and contrasting account as a specific diagnostic question for a shared inquiry; keep copied descriptions separate from independent observations.','An actual practice community, shared test opportunity and resulting joint explanation remain independent.','Substantive anomalous experience or rival account about a common practice problem'),
'KM-P08':('Keep the source failed variant and cheap alternative in the option set; use its scoped stop/uncertainty result to retain or defer exploration without deleting unexamined possibilities.','A real learning trajectory, feedback distribution and net exploration benefit remain independent.','Concrete candidate alternatives and a resource horizon'),
'KM-P09':('Map the source mechanism or counterexample to the exact receiving question; preserve the relation that survives the analogy and reject a substitution that loses its operative condition.','New target validity, discovery process and actual improvement remain independent.','A particular source mechanism and receiving design constraint; superficial vocabulary cannot supply the map'),
'KM-P10':('Compare the retained strong recommendation with the source counterexample or changed-scope condition; narrow its current use while retaining its source-valid history. Candidate alternatives motivate inquiry only.','Current observed utility/interference, rare-use effects, authorized change and complete renewal cost remain independent.','A retained recommendation and an applicable changed condition or scope-relevant evidence item'),
'KM-P11':('Use the source query/record/support/applicability object as an explicit input to a proposed technical experience selector, preserving source conditions and evaluator dependence.','Actual agent/traces, model version, held-out outcomes, interference and full cost remain independent.','A typed experience/retrieval/evaluation object; human modality evidence alone supplies no machine adapter'),
'KM-P12':('Use the source denominator, evidence-type or task-outcome distinction to delimit what an assistance comparison could establish, keeping assisted outcome and unsupported capability separate.','Actual workplace traces, worker agency, support withdrawal and durable learning evidence remain independent.','A particular assistance observation/question; generic records or formal values are not a workplace effect'),
'KM-P13':('Expose the source identity, conflict or interpretation mismatch as a manipulable shared constraint; preserve distinct local ends instead of merging incompatible meanings.','Actual participants, negotiation, authorized tradeoff and mutually acceptable outcome remain independent.','A concrete cross-practice consequence/representation and distinct ends'),
'KM-P14':('Use the source adverse result to distinguish failure of execution from a premise or criterion mismatch; formulate the changed-premise discriminator while preserving the original factual history.','An actual action-governing account, external observation and authorized normative revision remain independent.','A specific retained premise challenged by a source observation or conditional counterexample'),
'C-P01':('Receive the source operation and its applicability condition into a conditional reuse construction; compare selective reconstruction with full direct reading under the same task, preserving historical validity.','Current-operation reliability, common task/loss and whole-horizon costs remain independent.','A source mechanism, receiver operation and material changed assumption'),
'C-P02':('Use the source collision or selection/identity contrast to revise the representation question; reopen the specific needed distinction, and compare with a full labelled table.','Actual recipient comprehension, independent outcome criteria and constructive benefit remain independent.','A task-relevant representation contrast with actual data/relationship operands'),
'C-P03':('Use the source dependency, selection or historical/current distinction to identify exactly what a renewal decision must retain, reopen or stop using; compare direct recomputation and scoped correction.','Future demand, actual outcomes, reliable evaluation and all construction/maintenance/owner costs remain independent.','An identifiable knowledge item, changed premise/evidence and use horizon'),
}
assert set(T3)==set(B)
# Manual positive selections after source-semantic examination. '*' means every listed A1
# operand has the common receiving operation; it does not mean every receiver result passes.
F={
'DSR-P01':'*','DSR-P02':'*','DSR-P03':'*','DSR-P04':'*','DSR-P05':'*',
'DSR-P06':'IR-03 AR-04 AR-11 CI-04',
'DSR-P07':'*','DSR-P08':'*','DSR-P09':'*','DSR-P10':'*',
'DSR-P11':'DB-14 IR-02 IR-03 IR-05 IR-06 IR-07 IR-09 IR-10 AR-04 CI-01 CI-03 CI-04',
'VIS-P01':'DB-01 DB-02 DB-03 DB-04 DB-05 DB-06 DB-07 DB-08 DB-09 DB-10 DB-11 DB-12 DB-14 DB-15 DB-16 IR-01 IR-02 IR-03 IR-04 IR-05 IR-06 IR-07 IR-08 IR-09 IR-10 AR-01 AR-02 AR-03 AR-04 AR-05 AR-06 AR-07 AR-08 AR-09 AR-11 AR-12 CI-01 CI-02 CI-03 CI-04',
'VIS-P02':'*',
'VIS-P03':'DB-01 DB-03 DB-04 DB-05 DB-06 DB-07 DB-12 DB-15 DB-16 IR-02 IR-04 IR-05 IR-06 IR-10 AR-06 AR-07 AR-12 CI-01 CI-03',
'VIS-P04':'DB-01 DB-03 DB-04 DB-05 DB-06 DB-07 DB-08 DB-09 DB-10 DB-11 DB-12 DB-15 DB-16 IR-02 IR-04 IR-05 IR-06 IR-07 IR-08 IR-09 IR-10 AR-01 AR-04 AR-06 AR-07 AR-08 AR-09 AR-12 CI-01 CI-02 CI-03 CI-04',
'VIS-P05':'DB-04 DB-07 DB-08 DB-11 DB-12 IR-01 IR-02 IR-03 IR-04 IR-05 IR-07 IR-08 IR-09 IR-10 AR-04 AR-09 AR-12 CI-01 CI-02 CI-03 CI-04',
'VIS-P06':'DB-05 DB-11 DB-14 DB-15 IR-02 IR-05 IR-09 IR-10 AR-02 AR-03 CI-01 CI-02',
'VIS-P07':'*','VIS-P08':'*',
'VIS-P09':'DB-01 DB-03 DB-04 DB-05 DB-06 DB-07 DB-08 DB-09 DB-11 DB-12 DB-15 DB-16 IR-02 IR-04 IR-05 IR-06 IR-07 IR-10 AR-01 AR-04 AR-06 AR-07 AR-08 AR-09 AR-12 CI-01 CI-02 CI-03 CI-04',
'VIS-P10':'DB-01 DB-02 DB-04 DB-05 DB-07 DB-08 DB-09 DB-10 DB-13 DB-14 DB-15 IR-01 IR-02 IR-03 IR-05 IR-06 IR-07 IR-08 IR-09 IR-10 AR-01 AR-02 AR-04 AR-06 AR-07 AR-08 AR-09 AR-11 CI-02 CI-04',
'VIS-P11':'DB-01 DB-03 DB-04 DB-05 DB-07 DB-08 DB-09 DB-11 DB-12 DB-15 DB-16 IR-02 IR-03 IR-04 IR-05 IR-06 IR-07 AR-01 AR-04 AR-06 AR-07 AR-09 AR-11 AR-12 CI-01 CI-02 CI-03 CI-04',
'VIS-P12':'DB-01 DB-04 DB-06 DB-07 DB-08 DB-09 DB-10 DB-11 DB-12 IR-03 IR-04 IR-05 IR-07 IR-08 IR-09 AR-01 AR-04 AR-05 AR-06 AR-07 AR-08 AR-09 AR-10 AR-12 CI-01 CI-02 CI-03 CI-04',
'KM-P01':'DB-01 DB-02 DB-03 DB-04 DB-05 DB-06 DB-07 DB-08 DB-09 DB-10 DB-11 DB-12 DB-13 DB-14 DB-15 IR-01 IR-02 IR-03 IR-04 IR-05 IR-06 IR-07 IR-08 IR-09 IR-10 AR-01 AR-02 AR-03 AR-04 AR-05 AR-06 AR-07 AR-08 AR-09 AR-10 AR-11 AR-12 CI-01 CI-02 CI-03 CI-04',
'KM-P02':'*',
'KM-P03':'DB-01 DB-03 DB-08 DB-11 DB-12 IR-01 IR-03 IR-04 IR-10 AR-04 AR-07 AR-11 CI-01 CI-02 CI-03 CI-04',
'KM-P04':'*',
'KM-P05':'DB-01 DB-07 DB-09 IR-01 IR-02 IR-03 IR-08 IR-09 IR-10 AR-01 AR-06 AR-08 AR-10 CI-01 CI-02 CI-04',
'KM-P06':'DB-01 DB-02 DB-03 DB-07 DB-08 DB-11 DB-14 IR-01 IR-07 IR-08 AR-02 AR-04 AR-05 AR-06 AR-07 AR-08 AR-09 AR-10 AR-11 CI-02 CI-03 CI-04',
'KM-P07':'DB-02 DB-05 DB-07 DB-09 DB-11 DB-12 DB-15 IR-01 IR-03 IR-04 IR-05 IR-07 IR-08 AR-01 AR-02 AR-04 AR-08 AR-11 CI-03 CI-04',
'KM-P08':'*','KM-P09':'*','KM-P10':'*',
'KM-P11':'DB-01 DB-02 DB-04 DB-05 DB-07 DB-08 DB-09 DB-10 DB-11 DB-12 DB-13 DB-14 DB-15 IR-01 IR-02 IR-03 IR-04 IR-05 IR-06 IR-07 IR-08 IR-09 IR-10 AR-01 AR-02 AR-03 AR-04 AR-05 AR-06 AR-07 AR-08 AR-09 AR-12 CI-01 CI-02 CI-03 CI-04',
'KM-P12':'DB-02 DB-04 DB-07 DB-09 DB-13 DB-14 DB-15 IR-05 IR-06 IR-07 AR-02 AR-04',
'KM-P13':'DB-01 DB-03 DB-04 DB-06 DB-07 DB-08 DB-09 DB-11 IR-01 IR-03 IR-04 AR-01 AR-04 AR-06 AR-07 AR-11 CI-02 CI-04',
'KM-P14':'*','C-P01':'*','C-P02':'*','C-P03':'*',
}
assert set(F)==set(B)
P3={
'DSR-P01':('routing task: total time≤300 and expected misses≤2; the uniform fast and careful procedures each violate one constraint','a task-specific outcome vector and comparator requirement','scientific/dsr/DSR-Research-Report.md#6-executed-constructive-and-adverse-witnesses'),
'DSR-P02':('a .99 accuracy target remains failed at .95 even after speed is newly prioritized','explicit old/new frame and retained historical failure','scientific/dsr/DSR-Research-Report.md#6-executed-constructive-and-adverse-witnesses'),
'DSR-P03':('software and training change together; two causal models fit observed 10→6 but disagree off-diagonal','claim/evidence distinction and a missing discriminating observation','scientific/dsr/DSR-Research-Report.md#6-executed-constructive-and-adverse-witnesses'),
'DSR-P04':('type-sensitive routing is useful only with the supplied case-type distinction; changed workload can favor the simple careful procedure','conditional prescription and a changed-context counterindication','scientific/dsr/DSR-Research-Report.md#6-executed-constructive-and-adverse-witnesses'),
'DSR-P05':('post-construction evaluation can be formative; formal feasibility and field-effect questions require different evidence','evaluation-question/instrument specification','scientific/dsr/DSR-Research-Report.md#5-evaluation-what-the-episode-can-actually-tell-us'),
'DSR-P06':('joint artifact/practice change requires participant roles, interventions and an explicit trace; isolated method effect is not implied','situated episode requirements and uncontrolled-influence boundary','scientific/dsr/DSR-Research-Report.md#3-historical-development-without-a-single-forced-lineage'),
'DSR-P07':('known conditional routing is not a new scientific law; problem/solution knowledge and scope determine the contribution delta','prior-knowledge comparison and bounded novelty claim','scientific/dsr/DSR-Research-Report.md#8-contribution-and-the-contemporary-frontier'),
'DSR-P08':('fast/careful/routed alternatives and 101 type-blind mixtures form an explicit bounded candidate space','construction candidates, feasible-space limits and cheap alternative','scientific/dsr/DSR-Research-Report.md#6-executed-constructive-and-adverse-witnesses'),
'DSR-P09':('contemporaneous decisions, retrospective reconstruction, access limits and failures have different provenance','a reconstructible rationale specification rather than document count','scientific/dsr/properties.json#/properties/8'),
'DSR-P10':('one decision has unresolved questions, study options and costs; a cheap exact discriminator can settle a narrower claim','prioritized inquiry requirement and preserved residual uncertainty','scientific/dsr/properties.json#/properties/9'),
'DSR-P11':('a conceptual generator/evaluator scaffold has no observed autonomous improvement; an actual bounded trial remains required','untested candidate/evaluator research question','scientific/dsr/properties.json#/properties/10'),
'VIS-P01':('strict prerequisite versus useful-background edge changes whether a dependency/time join is contradictory','typed relation/encoding interpretation','scientific/vis/report.md#executed-finite-discriminators'),
'VIS-P02':('domain/task abstraction, encoding and implementation have different validity obligations','task-to-operation map and localized validity threat','scientific/vis/properties.json#/1'),
'VIS-P03':('candidate encoding is distinct from Heer–Bostock Experiment1A proportional-judgment observation','an untested display option or separately selected original-task observation','scientific/vis/transport-evidence.json'),
'VIS-P04':('dependency at time2 versus dependent event at time1 supplies a joined inconsistency on the shared identities','particular relation reconstruction operation','scientific/vis/report.md#executed-finite-discriminators'),
'VIS-P05':('selected short-runtime observations have failure fraction0 while full observations have1/3','explicit filter and alternative evidence-view state','scientific/vis/report.md#executed-finite-discriminators'),
'VIS-P06':('joint pairs (1,0),(3,2) and (1,2),(3,0) share marginals but yield P(A>B)=1 versus1/2','dependence-sensitive decision distinction','scientific/vis/report.md#executed-finite-discriminators'),
'VIS-P07':('perceptual extraction, insight, correct decision and sustained use are different outcomes','a consequential-outcome and matched-information requirement','scientific/vis/properties.json#/6'),
'VIS-P08':('values98 and100 give different geometric ratios under zero versus97 baseline','literal-value versus implied-message counterexample','scientific/vis/report.md#executed-finite-discriminators'),
'VIS-P09':('specified nonvisual grouping/description can reconstruct an entity/time/value association; Benthic local relation use does not establish global layout knowledge','candidate grouping operation and separately scoped inherited operation/limitation','scientific/vis/accessible-operation-evidence.json'),
'VIS-P10':('model spec checking, static chart QA, browser action and human use require distinct receiving tests','input-mode/population/task transfer boundary','scientific/vis/properties.json#/9'),
'VIS-P11':('selected equal summaries can hide different relation/shape structure; a rival representation exposes a candidate inadequacy','actual abstraction-loss question and alternative-view requirement','scientific/vis/properties.json#/10'),
'VIS-P12':('data identity, filter and annotation recover a selected view without certifying unrestricted source truth','source/view-state reconstruction contract','scientific/vis/properties.json#/11'),
'KM-P01':('historical retained contribution can be reachable but not currently usable; source route and interpretation are separate','contribution/bearer/recovery requirement','scientific/km/properties.json#/properties/0'),
'KM-P02':('accurately articulated rule and worked example do not establish skill under changed conditions','practice-relevant distinction and missing enactment premise','scientific/km/properties.json#/properties/1'),
'KM-P03':('existing concepts, experience and dialogue can generate candidates; new design does not identify conversion rather than construction','candidate-generation route with rival account','scientific/km/properties.json#/properties/2'),
'KM-P04':('producer, practitioner, novice and secondary-analyst uses can require different contextualization; sanitization can remove useful detail','receiver-specific question and contextualization requirement','scientific/km/properties.json#/properties/3'),
'KM-P05':('directory/resource routing is distinct from competence and successful communication; technical analogue must identify its own bearer','concrete source-route requirement for the declared source catalogue','scientific/km/properties.json#/properties/4'),
'KM-P06':('correctly recalled old rule may fail because recipient resources or conditions differ','source/recipient premise-comparison and capacity-gap question','scientific/km/properties.json#/properties/5'),
'KM-P07':('divergent practice accounts can motivate a diagnostic test; repeated agreement need not be independent evidence','anomaly/rival-account/test separation','scientific/km/properties.json#/properties/6'),
'KM-P08':('rapid convergence can remove alternatives useful under later change; exploration has a resource horizon','retained alternative and stopping/reopening requirement','scientific/km/properties.json#/properties/7'),
'KM-P09':('mechanism mapping can support recombination but superficial resemblance breaks transfer','relation-preserving analogy requirement and mismatch discriminator','scientific/km/properties.json#/properties/8'),
'KM-P10':('withdrawing active guidance differs from deleting its historical account; noisy evaluators can discard useful experience','renewal decision, historical retention and evaluator-dependence distinction','scientific/km/properties.json#/properties/9'),
'KM-P11':('technical memory selection depends on task distribution, representation, retriever and evaluator; successful-only corpus and task-shift limits remain','experience-selection/evaluation object and explicit transfer boundary','scientific/km/properties.json#/properties/10'),
'KM-P12':('assisted workplace outcome does not establish unsupported durable capability; selected worker groups and outages need their own evidence','assistance-versus-learning outcome and sampling distinction','scientific/km/properties.json#/properties/11'),
'KM-P13':('two parties can share syntax while a consequential constraint remains unrepresented','explicit shared-object dependency and conflicting ends','scientific/km/properties.json#/properties/12'),
'KM-P14':('an outcome mismatch may concern a governing premise rather than execution; factual discrepancy does not authorize objective change','premise-revision question with separate normative authority','scientific/km/properties.json#/properties/13'),
'C-P01':('unconditional cache1+50p, checked3+5p, fresh6; change probability differs from conditional numerical-error probability','conditional reuse mechanism and distinct loss-event requirements','scientific/composite/report.md#5-constructed-discriminator-adaptation-and-useful-recombination'),
'C-P02':('identical means A6/B7 support different optimal choices after tail penalty20; penalty10 admits common actionA','decision-specific representation distinction and common-action boundary','scientific/composite/report.md#4-constructed-discriminator-what-a-summary-must-preserve'),
'C-P03':('creation40+maintenance10 versus saving2 per use has break-even25; old history need not guide current action','use-horizon and renewal-cost requirement','scientific/composite/report.md#6-joint-compatibility-and-economical-retention'),
}
assert set(P3)==set(B)
# Reverse operations and independently selected sources. Cross-lineage outputs do not
# acquire formal theorem hypotheses merely by being quantitative or called evidence.
T1={
'DB-01':('Use the source receiving question/association as a protected query when choosing keys, roles or a representation; values that answer different source questions cannot be identified by byte/value equality.','Domain identity and query semantics remain independently supplied.','A specific identity-sensitive question or association that the proposed representation could lose'),
'DB-02':('Separate the source formal/model/observed claim from a worldly assertion when interpreting an integrity PASS; specify which additional evidence the latter needs.','Actual constraint theory and external truth evidence remain independent.','A concrete assertion whose justification could be wrongly inferred from integrity'),
'DB-03':('Treat the source relation/question as a preservation demand on a decomposition; reject a split that introduces source-forbidden associations or loses the required query.','A valid functional/multivalued dependency over the declared instance class and actual join proof remain independent.','A relational preservation target or association with actual schema meaning'),
'DB-04':('Bind counted entity, event, task outcome and context from the source before aggregating; distinguish repeated descriptions from distinct evaluations.','Exact language/set/bag/null semantics and source completeness remain independent.','A typed counted unit or derived-answer question; not an arbitrary outcome label'),
'DB-05':('Use the source unknown versus untested/candidate distinction to define allowed completions and what a negative answer would require; retain the missing observation rather than encode it as false.','Completeness or possible-world assumptions and actual external observations remain independent.','A precise missing value/evidence question and admissible alternatives'),
'DB-06':('Receive the source simultaneous-use or version-stability requirement as an application invariant; distinguish a common snapshot from preservation through intervening operations.','Transactions, schedule, isolation, failure model and actual coordination remain independent.','A concrete concurrent/snapshot-sensitive operation and invariant; a generic historical record is not a schedule'),
'DB-07':('Join the source finding to a later claim only on its actual task/receiver/version/condition, preserving observation time and historical interpretation separately.','Cross-version invariance or migration evidence remains independent.','An actual source finding/current question with explicit context dimensions'),
'DB-08':('Receive the source question or loss-function change as the query family to preserve across schema migration; retain a residual association when the merged output collides.','Transformation laws and a valid decoder remain independent.','A specific source-level question and its changed or preserved interpretation'),
'DB-09':('Select the explanation required by the source: event identity, causal support, value origin, argument or future dependency; reject treating one as a substitute for another.','The correct provenance construction and external factual warrant remain independent.','A named explanation question on a common derived object'),
'DB-10':('Translate the source operation into its actual algebraic demand: unordered union, counting, grouping, filtering/negation or ordered/semantic summarization; qualify which provenance law applies.','Applicable operator-domain theorem or extension remains independent; natural-language/visual operations do not inherit semiring laws.','An explicit operator with a claimed explanation; semantic similarity to aggregation is insufficient'),
'DB-11':('Preserve the source distinct perspectives/possible states as explicit alternatives when defining an integration or conflict policy; do not silently replace one question with another.','Mapping direction, constraint set, repair policy and warranted authority remain independent.','A substantive common object, different perspectives/states and declared answer policy'),
'DB-12':('Take the source changed question, condition or interpretation as a semantic dependency requiring reconsideration; distinguish changed answer from changed support under equal values.','Complete admitted edit class, observation of changes and correct delta/recompute rule remain independent.','An identified mutable premise of the actual derived answer'),
'DB-13':('Receive the source task endpoint, sufficient alternative and full use horizon into the physical/maintenance plan comparison; retain UNKNOWN for unmeasured costs.','Plan-space completeness, semantic equivalence and calibrated workload costs remain independent.','A concrete cost-bearing task/alternative rather than a thematic preference for economy'),
'DB-14':('Use the source evaluator and task distinctions to specify reference-relative versus consequential quality; model version, information and scoring must remain explicit.','Actual semantic-query reference protocol, calibration and end-to-end measurements remain independent.','An actual reference/task/outcome interface, not a human result transported by analogy'),
'DB-15':('Use source study/event/evaluator identity to determine whether repeated evidence is the same parent or separate observation before probability combination.','Calibrated base probabilities and dependence laws remain independent.','A common event/source identity used in a probabilistic or evidential combination'),
'DB-16':('Use the source task/loss or representation distinction as a concrete substitutability constraint or outcome dimension for the displayed plan comparison; changing it can invalidate the replacement even before metric dominance.','Actual feasible plans, metric aggregation, numerical dominance and strictness theorem remain independent.','A concrete source-derived semantic replacement/metric constraint on a specified plan; no whole-target proof demanded'),
'IR-01':('Turn the source receiving task into a relevance dimension: identify the exact condition, operation or counterexample whose recovery could change that question.','Relevance judgments and actual corpus coverage remain independent.','A specific receiver question, not a generic desire for useful knowledge'),
'IR-02':('Use the source task vocabulary, source-route form and operation needed as the query/representation comparison; retain direct lookup where its route is already known.','Index/model choice, actual retrieval observations and calibration remain independent.','A concrete query/corpus/representation mismatch or a known source route'),
'IR-03':('Receive the source anomaly or changed frame as an attributed query revision; distinguish additional expert/expected-answer information from procedure gain.','Correct interpretation, held-out discrimination and downstream utility remain independent.','A source-provided question change or discriminating anomaly'),
'IR-04':('Use source decisive distinctions and common-source dependencies to choose complementary items under the budget; preserve failure conditions rather than maximizing topical similarity.','Actual item judgments, coverage and a justified budget remain independent.','A material proposition or dependency that changes portfolio marginal value'),
'IR-05':('Define evaluation unit and judgment scope from the source claim, preserving unknown labels, selected populations and repeated occurrences separately.','Complete judgments or warranted sampling assumptions remain independent.','A specific evaluation population/label/denominator mismatch'),
'IR-06':('Receive the source consequential decision or learning/reuse outcome as the endpoint and compare retrieval configuration with the sufficient direct control.','Actual matched task observations and comprehensive cost remain independent.','A named downstream outcome with interpretable reference criteria'),
'IR-07':('Receive the source required relation, qualifier and reader operation into a support-linked context; inspect whether the answer actually uses the decisive condition.','Actual receiving performance, truth and action authority remain independent.','A particular claim/passage/association required for the output'),
'IR-08':('Use the source task/receiver/change condition to distinguish a relevant candidate from applicable precedent; preserve unknown applicability and historical validity.','Evidence for the current conditions and any transfer law remain independent.','A source/current comparison with material task or receiver conditions'),
'IR-09':('Use the source decision-changing uncertainty and sufficient alternative to define a scoped stop/reopen question; do not delete feasible alternatives merely because study stops.','Forecasts, constraints and costs needed for a numerical policy remain independent.','A named unresolved consequence and a useful next discriminator'),
'IR-10':('Receive the source loss event, candidate actions or inquiry consequence into the question-selection problem; keep supplied estimates separate from their acquisition cost.','Common task units, prior/likelihood/cost warrant and available actions remain independent.','An actual action/information consequence; unrelated operation counts cannot be pooled'),
'AR-01':('Use the source distinction between original observation, later interpretation and receiving occurrence to identify which record/activity role the retained artifact documents.','Actual creation/receipt/custody evidence remains independent.','An attributable occurrence or interpretive assertion rather than anonymous equal text'),
'AR-02':('Use the source claim/evidence and receiving-outcome distinctions to prevent authentic retention from becoming evidence of truth, competence or useful action.','Authenticity, reliability and current factual assessment remain independent.','A particular proposed use of a historical record'),
'AR-03':('Receive the source task, adverse case or expected reuse horizon as a declared preservation question/cost input; keep failures needed to challenge the retained lesson.','Mandate, unknown future uses, selection authority and actual burden remain independent.','A concrete future-use question, known omission or cost-relevant horizon'),
'AR-04':('Record the source revised interpretation/question as an attributed description layer with its evidence basis; preserve original wording and disagreement.','Factual support for the correction and actual discovery improvement remain independent.','An actual proposed interpretation or finding term with attribution'),
'AR-05':('Use the source reconstruction/evaluation need to name the premise that must be captured before it disappears, such as task condition, filter or original comparator.','Actual timely capture, availability and proportionate creator burden remain independent.','A specific future need for transient context'),
'AR-06':('Use the source reader task, modality or practice limitation to choose the required codebook, association or operation; unknown capability is not an absent trigger.','Actual dependency availability, receiver competence and current understanding remain independent.','A named receiving operation and its required interpretation resource'),
'AR-07':('Receive the source decision/relationship/operation as a fidelity criterion on the access-copy transformation; keep equal values distinct from preserved semantics.','Actual source/target comparison, transformation law and receiver performance remain independent.','A specified property that the transformed representation must preserve'),
'AR-08':('Use the source changed condition or renewal decision to add a current-use assessment while leaving the former observation and original scope intact.','Current applicability evidence and authority remain independent.','A historical contribution proposed for a current task with a material changed condition'),
'AR-09':('Receive the source question, loss-sensitive distinction or recovery operation as the question family tested against projection fibers; add or reopen only the needed distinction.','The declared history domain, decoder and actual use remain independent.','An actual receiving question, not a universal promise about unknown future tasks'),
'AR-10':('Use the source recovery route, reader modality and reuse horizon to assign which externally held record/dependency must remain available, considering a complete local copy.','A responsible holder, real agreement and access over time remain independent.','A concrete dependency/access need; a pointer is not an agreement'),
'AR-11':('Use the source distinct stakeholder ends or receiver limitations to identify a material omitted perspective, preserving attribution instead of treating one voice as universal.','Legitimate representation, factual warrant and any normative authority remain independent.','A specified affected perspective or representation gap'),
'AR-12':('Use the source reconstruction question to choose between fixed issued view and data/rule/filter state; rerun on changed data is not a historical replay.','Actual preserved dynamic state and execution availability remain independent.','A specific dynamic/view-state question and its relevant boundary'),
'CI-01':('Use the source action/question and changed scope to set the applicability predicate and decisive evidence before selection/refill; unknown is retained rather than silently excluded.','Actual candidate universe, applicability extraction and evidence use remain independent.','A material receiving criterion over an actual ranked source population'),
'CI-02':('Receive the source question, reader operation and missing context into a concrete handoff; test determination separately from available decoding and successful use.','Source truth, available decoder/access and actual receiver outcome remain independent.','A declared receiving question plus an interpretation/recovery operation'),
'CI-03':('Use the source revised question, outcome or current-use condition as a dependency change to reconsider the old answer/interpretation; keep historical evidence.','A complete change screen and a reliable recomputation operation remain independent.','An actual dependency delta, not mere later timestamp or changed label'),
'CI-04':('Receive the source substantive reframing or interpretation as an attributed correction; preserve its original evidence root when the new description is retrieved later.','Truth of the correction, actual improved discovery and independent corroboration remain independent.','A concrete feedback/description change with source attribution'),
}
assert set(T1)==set(A)
# Manually assessed reverse candidates. These sets are independent from F.
COMMON='DSR-P01 DSR-P02 DSR-P03 DSR-P04 DSR-P05 DSR-P07 DSR-P08 DSR-P09 DSR-P10 VIS-P01 VIS-P02 VIS-P07 VIS-P08 VIS-P10 VIS-P11 VIS-P12 KM-P01 KM-P04 KM-P06 KM-P08 KM-P09 KM-P10 KM-P11 KM-P13 KM-P14 C-P01 C-P02 C-P03'
REV={
'DB-01':COMMON+' VIS-P04 VIS-P06 VIS-P09 KM-P02 KM-P05',
'DB-02':COMMON+' DSR-P11 VIS-P03 VIS-P06 VIS-P09 KM-P02 KM-P07 KM-P12',
'DB-03':'DSR-P01 DSR-P02 DSR-P04 DSR-P05 DSR-P08 VIS-P01 VIS-P02 VIS-P04 VIS-P06 VIS-P11 VIS-P12 KM-P01 KM-P04 KM-P06 KM-P09 KM-P13 C-P01 C-P02',
'DB-04':COMMON+' VIS-P03 VIS-P04 VIS-P05 VIS-P06 VIS-P09 KM-P07 KM-P12',
'DB-05':COMMON+' DSR-P11 VIS-P03 VIS-P05 VIS-P06 VIS-P09 KM-P07 KM-P12',
'DB-06':'DSR-P01 DSR-P04 DSR-P05 DSR-P06 DSR-P08 VIS-P05 VIS-P12 KM-P01 KM-P04 KM-P06 KM-P10 KM-P11 KM-P13 C-P01 C-P03',
'DB-07':COMMON+' DSR-P06 DSR-P11 VIS-P03 VIS-P04 VIS-P05 VIS-P09 KM-P02 KM-P05 KM-P07 KM-P12',
'DB-08':COMMON+' VIS-P04 VIS-P05 VIS-P06 VIS-P09 KM-P02 KM-P03',
'DB-09':COMMON+' DSR-P06 DSR-P11 VIS-P03 VIS-P04 VIS-P05 VIS-P09 KM-P02 KM-P03 KM-P05 KM-P07 KM-P12',
'DB-10':'DSR-P03 DSR-P04 DSR-P05 DSR-P08 DSR-P09 VIS-P01 VIS-P04 VIS-P05 VIS-P06 VIS-P08 VIS-P11 VIS-P12 KM-P01 KM-P04 KM-P09 KM-P11 KM-P13 C-P01 C-P02',
'DB-11':COMMON+' DSR-P06 VIS-P04 VIS-P05 VIS-P06 KM-P03 KM-P07',
'DB-12':COMMON+' DSR-P06 DSR-P11 VIS-P04 VIS-P05 VIS-P06 VIS-P09 KM-P02 KM-P03 KM-P07',
'DB-13':COMMON+' DSR-P06 DSR-P11 VIS-P03 VIS-P04 VIS-P05 VIS-P06 VIS-P09 KM-P02 KM-P05 KM-P07 KM-P12',
'DB-14':'DSR-P01 DSR-P02 DSR-P03 DSR-P04 DSR-P05 DSR-P08 DSR-P09 DSR-P10 DSR-P11 VIS-P01 VIS-P02 VIS-P03 VIS-P05 VIS-P06 VIS-P07 VIS-P08 VIS-P10 VIS-P11 VIS-P12 KM-P01 KM-P04 KM-P06 KM-P07 KM-P10 KM-P11 KM-P12 KM-P14 C-P01 C-P02 C-P03',
'DB-15':'DSR-P03 DSR-P05 DSR-P06 DSR-P07 DSR-P09 DSR-P11 VIS-P03 VIS-P06 VIS-P07 VIS-P10 VIS-P12 KM-P01 KM-P03 KM-P07 KM-P10 KM-P11 KM-P12 KM-P14 C-P01 C-P03',
'DB-16':'DSR-P01 DSR-P02 DSR-P03 DSR-P04 DSR-P05 DSR-P08 DSR-P10 VIS-P01 VIS-P02 VIS-P04 VIS-P05 VIS-P06 VIS-P07 VIS-P08 VIS-P10 VIS-P11 VIS-P12 KM-P01 KM-P04 KM-P06 KM-P08 KM-P09 KM-P10 KM-P11 KM-P13 KM-P14 C-P01 C-P02 C-P03',
'IR-01':'*','IR-02':'*','IR-03':'*','IR-04':'*',
'IR-05':'DSR-P01 DSR-P03 DSR-P05 DSR-P07 DSR-P09 DSR-P10 DSR-P11 VIS-P01 VIS-P02 VIS-P03 VIS-P05 VIS-P06 VIS-P07 VIS-P08 VIS-P10 VIS-P11 VIS-P12 KM-P01 KM-P04 KM-P06 KM-P07 KM-P10 KM-P11 KM-P12 KM-P14 C-P01 C-P02 C-P03',
'IR-06':'*','IR-07':'*','IR-08':'*','IR-09':'*','IR-10':'*',
'AR-01':COMMON+' DSR-P06 DSR-P11 VIS-P03 VIS-P04 VIS-P05 VIS-P09 KM-P02 KM-P03 KM-P05 KM-P07 KM-P12',
'AR-02':COMMON+' DSR-P06 DSR-P11 VIS-P03 VIS-P04 VIS-P05 VIS-P06 VIS-P09 KM-P02 KM-P03 KM-P05 KM-P07 KM-P12',
'AR-03':'*','AR-04':'*','AR-05':'*','AR-06':'*','AR-07':'*','AR-08':'*','AR-09':'*',
'AR-10':'DSR-P01 DSR-P04 DSR-P06 DSR-P09 DSR-P10 VIS-P04 VIS-P05 VIS-P09 VIS-P10 VIS-P12 KM-P01 KM-P02 KM-P04 KM-P05 KM-P06 KM-P09 KM-P10 KM-P11 KM-P13 C-P01 C-P02 C-P03',
'AR-11':'DSR-P01 DSR-P02 DSR-P03 DSR-P04 DSR-P05 DSR-P06 DSR-P09 VIS-P01 VIS-P02 VIS-P03 VIS-P07 VIS-P08 VIS-P09 VIS-P10 VIS-P11 KM-P02 KM-P03 KM-P04 KM-P05 KM-P06 KM-P07 KM-P12 KM-P13 KM-P14 C-P01 C-P02 C-P03',
'AR-12':'DSR-P01 DSR-P02 DSR-P03 DSR-P04 DSR-P05 DSR-P06 DSR-P08 DSR-P09 VIS-P01 VIS-P02 VIS-P04 VIS-P05 VIS-P06 VIS-P07 VIS-P08 VIS-P11 VIS-P12 KM-P01 KM-P04 KM-P07 KM-P10 KM-P11 C-P01 C-P02 C-P03',
'CI-01':'*','CI-02':'*','CI-03':'*','CI-04':'*',
}
assert set(REV)==set(A)
# Author self-challenge after the first render. A criterion can be a real partial input,
# but arbitrary storage, numeric-looking labels, or an unspecified transaction cannot.
# These are population corrections to the shared adapter rule, not fixture exceptions.
def remove_members(mapping,target,removed,pop):
    mapping[target]=' '.join(x for x in sel(mapping[target],pop) if x not in removed.split())
remove_members(F,'VIS-P03','DB-07 DB-12 AR-12',ALL1)
remove_members(F,'VIS-P04','DB-10 IR-09',ALL1)
remove_members(F,'C-P02','DB-13 DB-16 IR-09 AR-10',ALL1)
REV['DB-03']='DSR-P01 DSR-P04 VIS-P01 VIS-P02 VIS-P04 VIS-P06 VIS-P11 VIS-P12 KM-P13 C-P01 C-P02'
REV['DB-06']='VIS-P12'
REV['DB-10']='DSR-P04 DSR-P08 VIS-P01 VIS-P04 VIS-P05 VIS-P06 VIS-P08 VIS-P11 VIS-P12 KM-P11 C-P01 C-P02'
remove_members(REV,'DB-15','DSR-P07 DSR-P11 KM-P03',ALL3)
# A revised query/description consumes a substantive change. It does not follow merely
# because any text could have been a search string or any theorem could be stored.
REV['IR-02']='DSR-P02 DSR-P04 VIS-P01 VIS-P02 VIS-P04 VIS-P05 VIS-P09 VIS-P10 VIS-P11 VIS-P12 KM-P01 KM-P04 KM-P05 KM-P06 KM-P07 KM-P09 KM-P10 KM-P11 KM-P13 C-P01 C-P02 C-P03'
REV['AR-04']='DSR-P02 DSR-P03 DSR-P04 VIS-P01 VIS-P02 VIS-P04 VIS-P05 VIS-P06 VIS-P08 VIS-P09 VIS-P10 VIS-P11 VIS-P12 KM-P04 KM-P06 KM-P07 KM-P10 KM-P12 KM-P13 KM-P14 C-P01 C-P02 C-P03'
REV['CI-04']=REV['AR-04']+' KM-P03'
REV['AR-11']='DSR-P01 DSR-P02 DSR-P06 VIS-P02 VIS-P03 VIS-P07 VIS-P09 VIS-P10 KM-P02 KM-P04 KM-P05 KM-P06 KM-P07 KM-P12 KM-P13 KM-P14 C-P02'
REV['AR-12']='DSR-P02 DSR-P04 DSR-P06 DSR-P09 VIS-P05 VIS-P06 VIS-P08 VIS-P11 VIS-P12 KM-P10 KM-P11 C-P02'
remove_members(REV,'DB-15','KM-P01',ALL3)
# QF02: final source selection follows sixteen separately authored receiving decisions.
# Old products and their material labels remain recoverable in the correction dossier.
REV['DB-15']=' '.join(RETAINED_SOURCES)

WORKPLACE_MAP={
'DB-02':'Internal validity of the workplace trace does not identify a durable unsupported-learning effect. Preserve the separate design/evidence question.',
'DB-04':'Use worker, chat and outage observation as distinct counted units. A repeated chat row must not silently become another worker in the reported population.',
'DB-07':'Join a productivity or outage finding to the actual assistance-availability condition and worker/chat context; an assisted-period finding does not fill an unsupported-period outcome.',
'DB-09':'A citation to the workplace paper is a source route, not an additional participant observation or causal identification argument.',
'DB-13':'Keep suggestion creation, worker checking, failure and maintenance costs distinct from the observed per-task productivity outcome; no new all-in workplace gain is calculated.',
'DB-14':'Separate an assistant model/reference score from the study’s worker productivity and quality endpoints; neither becomes unsupported capability by matching the other.',
'DB-15':'Multiple summaries of the same workplace study and repeated chats from one source must retain their actual dependence. They are not new independent studies or workers.',
'IR-05':'The outage subset may contain a different task mix. Unknown outcomes for unobserved or differently selected chats remain unresolved rather than invented labels.',
'IR-06':'Keep the supported productivity endpoint separate from the unsupported-learning endpoint. A favorable score on the former is not a result on the latter.',
'IR-07':'The receiving summary must preserve the source’s noisy and selection-sensitive outage qualification when discussing learning.',
'AR-02':'Authentic operational logs can document assistance use without proving durable unsupported capability; keep authenticity and the learning inference separate.',
'AR-04':'A new summary or description of the workplace finding is derivative of that same study. Its clearer wording is not independent corroboration of learning.',
}

# Names of the actual admitted input ports. These are partial fillings, never claims
# that every field of a receiver input packet has been supplied.
PORT3={
'DSR-P01':'PurposeContext.task/constraint priorities; OutcomeComparison.candidate/baseline/outcome vector',
'DSR-P02':'ConstructiveFeedback.surprise/contradiction/source and the affected Frame.assumptions',
'DSR-P03':'ClaimSet and EvidenceAndRivals.scope/observations/alternative account',
'DSR-P04':'SourceDesignKnowledge.mechanism/context/evidence/limits',
'DSR-P05':'EvaluationQuestion.claim/bearer/criterion/comparator/uncertainty',
'DSR-P06':'SituatedEnsemble.artifact versions/feedback; participant practice remains unfilled',
'DSR-P07':'PriorKnowledgeComparison.known solution/candidate change/search boundary',
'DSR-P08':'ConstructionSpace.available principles/interfaces/constraints/known alternatives',
'DSR-P09':'ActualResearchTrace.evidence/failures/access limits/reconstruction',
'DSR-P10':'InquiryPortfolio.questions/decision effects/existing evidence',
'DSR-P11':'BoundedDesignTrial.task/baseline/external criteria; no generated trial result',
'VIS-P01':'typed data/domain relation meaning/task distinction',
'VIS-P02':'domain need/candidate abstraction',
'VIS-P03':'quantities and scale/required comparison; no tested encoding or reader effect',
'VIS-P04':'same facts/inference rules; keyed table is the declared candidate layout',
'VIS-P05':'data/available operations/reader goals for selection or revision',
'VIS-P06':'uncertainty model/dependence/task threshold at the supplied source scope',
'VIS-P07':'claimed outcome/task information/comparator',
'VIS-P08':'data/context and the interpretation claim to check',
'VIS-P09':'data semantics/required operations; reader modality and skill remain independent',
'VIS-P10':'source result/actual input and a reference question at its original scope',
'VIS-P11':'observations/summary or model/task-relevant alternatives',
'VIS-P12':'data identity/view or filter state/annotation and claim scope',
'KM-P01':'Past decision or action record/Current question and context',
'KM-P02':'Articulated account/Relevant examples; no observed practice gain',
'KM-P03':'Existing concepts or materials/Unresolved problem or opportunity',
'KM-P04':'Source contribution and concrete contextualization need',
'KM-P05':'Problem or topic/source or dependency route requirement',
'KM-P06':'Source practice or rationale and the specific local mismatch',
'KM-P07':'Anomalous observations or different account; shared test remains separate',
'KM-P08':'Alternative candidates/feedback and resource horizon',
'KM-P09':'Prior solution/mechanism mapping/current constraint',
'KM-P10':'Retained contribution and scope-relevant adverse evidence',
'KM-P11':'Query or abstract experience/retrieval or evaluation configuration',
'KM-P12':'Outcome and availability-data interpretation; no new workplace observation',
'KM-P13':'Shared manipulable representation/differences or dependencies',
'KM-P14':'Alternative frame or challenged action-governing premise',
'C-P01':'source claim/rationale/evidence/scope and sufficient alternative',
'C-P02':'task-relevant distinction/current abstraction/alternative representation',
'C-P03':'existing claim/versioned experience/new evidence/cost or re-entry condition',
}
assert set(PORT3)==set(B)
PORT1={
'DB-01':'identity or role schema/query interpretation', 'DB-02':'proposed external assertion and its independent-evidence requirement',
'DB-03':'schema relation and required query association; dependency theory remains separate',
'DB-04':'intended result specification/counted unit', 'DB-05':'partial-instance question/allowed alternatives',
'DB-06':'version-stability invariant for reconstructing the selected evidence view; schedule remains separate',
'DB-07':'context or version dimensions/join predicate', 'DB-08':'required questions and source relation',
'DB-09':'requested explanation type/input identity', 'DB-10':'actual query or transformation operator/expected explanation',
'DB-11':'alternative interpretations/qualified answer policy', 'DB-12':'semantic dependencies and changed premise',
'DB-13':'workload/quality criterion/candidate alternative/cost horizon', 'DB-14':'quality or reference criterion/validation case',
'DB-15':'base-event or evaluator identity/possible dependence', 'DB-16':'semantic replacement constraint/metric meaning',
'IR-01':'Task and current question/candidate content and context', 'IR-02':'Query/corpus or known-route representation question',
'IR-03':'Received evidence or feedback/allowed question revision', 'IR-04':'Relevance dimension/overlap or source dependence',
'IR-05':'Judgment population/metric specification or unresolved labels', 'IR-06':'Common task/judgments/configuration consequence',
'IR-07':'Task-required support/actual relation or qualifier', 'IR-08':'Task and item context/material unknown field',
'IR-09':'Task alternatives and consequences/residual uncertainty/reopen criterion',
'IR-10':'Terminal alternatives/consequences or information-action question',
'AR-01':'Creation or receipt role/attributed interpretive assertion', 'AR-02':'Independent factual-evidence or receiver-use distinction',
'AR-03':'Potential questions/known omission/relevant cost or perspective', 'AR-04':'Attributable alternative interpretation/evidence for claim',
'AR-05':'Present or future use hypothesis/specific context capture need', 'AR-06':'Question/objective/receiver operation or dependency',
'AR-07':'Required properties/receiver question for the transformation', 'AR-08':'Later change/present task/current-use evidence',
'AR-09':'Target question/source-context distinction', 'AR-10':'Access need/dependency location or horizon requirement',
'AR-11':'Known omission/attributed perspective or scope limit', 'AR-12':'Required behavior/view-state observation question',
'CI-01':'Task/applicability criterion/decisive candidate-evidence requirement', 'CI-02':'Question family/interpretation or recovery operation',
'CI-03':'New receiving need or changed interpretation/outcome dependency', 'CI-04':'Proposed descriptive change/evidential root/receiving task',
}
assert set(PORT1)==set(A)
# A scoped negative is narrower than all future possible construction. Here the current
# source theorem does not decide the named human/episode endpoint and no data/route is supplied.
NEG_FORWARD={('DB-16','DSR-P06'),('DB-16','KM-P05'),('DB-16','KM-P07'),('DB-16','KM-P12')}
NEG_REVERSE={('DSR-P11','DB-03'),('DSR-P11','DB-06'),('DSR-P11','DB-10')}
# Negative contracts explicitly leave the source's question/criticism available elsewhere.
blocks=[];contracts=[];directions={}
def loc1(k):return f"A1:research/integration/CANONICAL-CLAIMS.json#/claims/{ALL1.index(k)}"
def loc3(k):return 'A3:'+B[k]['record_locator']
def make_block(source_lineage,target_lineage,target,source_ids,status,operation,independent,missing,ports):
    if not source_ids:return
    bid=f"IK-{source_lineage}-{target}-{status}"
    members=[]
    for source in source_ids:
        cid=f"IK:{source_lineage}:{source}>{target_lineage}:{target}"
        v,out,case=ports[source]
        src=source_lineage+':'+source;dst=target_lineage+':'+target
        if status=='material':
            actual_output,consequence=receive(src,dst,source_lineage+':'+case)
            if src=='A1:AR-01' and dst=='A3:DSR-P01':
                actual_output['actual_artifact_candidate']='An approval-answering artifact that identifies records by content bytes alone'
                actual_output['actual_fitness_criterion']='Distinguish the approval occurrence from a byte-identical draft occurrence'
                actual_output['actual_partial_fitness_judgment']='UNFIT on that identity criterion in the supplied two-occurrence case; unrelated fitness criteria remain independently open'
                consequence='The content-only approval-answering candidate is rejected at the stated criterion because it maps the byte-identical draft and approval occurrences to the same answer. Retaining the activity role is a sufficient local candidate repair, without proving full artifact fitness.'
            if src=='A1:DB-16' and dst=='A3:DSR-P02':
                actual_output['actual_old_frame']='Strict improvement of a subplan is expected to give strict improvement at the composed root'
                actual_output['actual_revised_frame']='The displayed plateau permits equal root cost; retain the independently qualified adequate-representative objective instead of asserting strict gain'
                actual_output['preserved_original_root_values']=[11,11]
                consequence='The frame changes from mandatory strict root gain to a qualified representative-preservation question after both root values compute to 11. The root objective and original failed strictness claim remain visible; the weaker proposition is not proved merely by reframing.'
            if target_lineage=='A3' and target=='KM-P12':
                actual_output['actual_target_case']='A3 KM-S20/QJE workplace-study scope as received in scientific/km/report.md: 5172 customer-support workers; assisted productivity and noisy, potentially selected outage evidence. No raw workplace data reanalysis.'
                actual_output['target_case_mapping']=WORKPLACE_MAP[source]
                consequence=WORKPLACE_MAP[source]
            argument=f"Available source operand: {v}. Produced content: {out}. Receiving operation: {operation}"
            guard=f"The receiver explicitly addresses this source case and question, or an identity-preserving interpretation of it; the correspondence and stated source assumptions are retained. {missing}."
            contrary='If the receiving task does not consume this distinction, omit the interface. If only an encoding/correction/policy candidate is available, it supplies an evaluand or option and never an observed benefit. Changing the task, adding private labels, or treating a duplicate as an independent occurrence invalidates the comparison.'
        elif status=='examined_unresolved':
            argument=f"Examined available operand: {v}; output is {out}. Proposed receiving operation would be: {operation} The supplied source does not currently bind the following common object/operation needed to evaluate that transfer: {missing}. A formal statement that it might help is not a supplied adapter. This is a bounded unresolved interface, not a claim of impossibility or a demand that the source prove the whole receiver."
            consequence='The source remains reusable at its own scope and through the separately recorded material directions; this additional direct transfer is not credited as established.'
            guard='The unresolved question concerns the current declared source operand and receiving operation, not arbitrary future constructions.'
            contrary='Supply a concrete partial map/operation on the same bearer and reassess. If that map consumes only a proper part of the source, full receiver proof is still not required.'
        else:
            argument=f"The selected source content is {out}: {v}. At this bounded endpoint, it is not consumed by {target}’s actual operation. The named theorem/hypothesis provides neither the required episode/source-directory/workplace object nor the formal law required at that endpoint. Renaming it evidence or a criterion supplies no such operand. Other material roles of the same source remain retained."
            consequence='No material direct relation at this particular operation; this does not prohibit later constructions or erase the source counterexample.'
            guard='Only the stated current output and endpoint are compared; generic inspiration, arbitrary storage of any theorem and newly invented adapters are outside this negative claim.'
            contrary='A specific common carrier and source-supported partial receiving operation would defeat this scoped negative and trigger affected reassessment.'
        c={'id':cid,'source':src,'target':dst,'status':status,'block_id':bid,
            'source_locator':loc1(source) if source_lineage=='A1' else loc3(source),
            'target_locator':loc1(target) if target_lineage=='A1' else loc3(target),
            'source_case_locator':source_lineage+':'+case,'source_operand':v,'source_output':out,
            'supplied_receiver_port':(PORT3 if target_lineage=='A3' else PORT1)[target],
            'admitted_receiver_inputs':B[target]['inputs'] if target_lineage=='A3' else A[target]['inputs'],
            'carrier_map':'Literal reuse of the specified source case/claim as the declared evaluation, representation or reuse object; any transfer to another bearer needs its stated interpretation map.',
            'receiving_operation':operation,'argument':argument,'consequence':consequence,
            'guard':guard,'independent_premises':independent,'adverse_or_nontrigger':contrary,
            'cost_and_cheaper_alternative':'A short source-linked note, labelled table or direct read can perform the same receiving step. No implementation, measured savings, human efficacy or universal workflow need is established. Construction, source recovery, context, interpretation, validation, failed alternatives, review, maintenance and owner effort remain separate unmeasured costs unless the finite case explicitly counts a narrow operation.',
            'evidence_kind':'AUTHOR_SEMANTIC_DERIVATION_FROM_QUALIFIED_INPUTS','evidence_ceiling':'Conditional partial receiving, finite constructions or inherited source result only; not a new empirical observation or terminal scientific qualification.',
            'reentry':contrary if status!='material' else 'Reassess if the source’s meaning, carrier, question, scope, occurrence type, independent premises or adequate alternative changes.',
            'reverse_contract_id':f"IK:{target_lineage}:{target}>{source_lineage}:{source}"}
        if status=='material':
            c['actual_received_output']=actual_output
            c['source_case_model']={'question':CASES[src][0],'unsupported_extension':CASES[src][1],'supported_result':CASES[src][2],'candidate_or_alternative':CASES[src][3],'needed_distinction':CASES[src][4],'discriminator':CASES[src][5]}
            c['actual_output_status']='AUTHOR_CONSTRUCTED_PARTIAL_SCIENTIFIC_PRODUCT; not observed receiving efficacy or complete receiver output'
            c['IK-F01_disposition']='Audited by applying the explicit source-case model to an endpoint-specific operation; the resulting object and concrete consequence are above. Scope is literal source case unless a separate target-case map is recorded.'
        else:
            c['actual_received_output']=None
            c['IK-F01_disposition']='No material received output is credited at this declared direct interface. The precise missing operation is in argument and the source retains its other contributions.'
        c=decorate_contract(c)
        contracts.append(c);members.append(cid);directions[(src,dst)]={'status':status,'block_id':bid,'contract_ids':[cid]}
    block={'id':bid,'source_ids':[source_lineage+':'+x for x in source_ids],'target_ids':[target_lineage+':'+target],
      'status':status,'direction_argument':operation,'rationale':f"Single receiving endpoint {target}; each explicit source member resolves its own operand, case, source-output, guard and reverse record. The common operation is {operation}",
      'guard':missing,'evidence':['qualified input reports and canonical port records','finite-results.json#S-IK-X01','finite-results.json#S-IK-X02'],
      'source_locators':[loc1(x) if source_lineage=='A1' else loc3(x) for x in source_ids],
      'exceptions':'All sources not in this explicit member list are independently enumerated in the sibling material/unresolved/negative block for the same target, where present. No status is inherited from the opposite direction.',
      'member_contract_ids':members,'reentry':'A demonstrated missing partial operand or faulty type rule reopens every member generated under that rule; no example list caps the causal population.',
      'scientific_scope':'Unequal-depth semantic port analysis. Every canonical member meaning and its recipient operation was screened; selected constructive configurations receive deeper finite analysis. Census is not proof of scholarly correctness.'}
    blocks.append(decorate_block(block))
for b in ALL3:
    m=set(sel(F[b],ALL1));assert m<=set(ALL1)
    n={a for a,t in NEG_FORWARD if t==b};assert not m&n
    u=set(ALL1)-m-n
    for st,ss in [('material',m),('examined_unresolved',u),('bounded_no_material',n)]:
        make_block('A1','A3',b,[x for x in ALL1 if x in ss],st,*T3[b],P1)
for a in ALL1:
    m=set(sel(REV[a],ALL3));assert m<=set(ALL3)
    n={b for b,t in NEG_REVERSE if t==a};assert not m&n
    u=set(ALL3)-m-n
    for st,ss in [('material',m),('examined_unresolved',u),('bounded_no_material',n)]:
        make_block('A3','A1',a,[x for x in ALL3 if x in ss],st,*T1[a],P3)
pairs=[]
for a,b in itertools.product(ALL1,ALL3):
    l,r='A1:'+a,'A3:'+b
    pairs.append({'id':l+'|'+r,'left':l,'right':r,'forward':directions[(l,r)],'reverse':directions[(r,l)]})
assert len(pairs)==1680 and len(directions)==3360 and len(contracts)==3360
for f,o in [('pair-accounting.json',pairs),('blocks.json',blocks),('contracts.json',contracts),('semantic-operands.json',{'A1':P1,'A3':P3})]:
    (R/f).write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n')
from collections import Counter
summary={'pairs':len(pairs),'directions':len(contracts),'blocks':len(blocks),'statuses':dict(Counter(c['status'] for c in contracts)),
 'same_status_both_directions':sum(p['forward']['status']==p['reverse']['status'] for p in pairs),
 'different_status_both_directions':sum(p['forward']['status']!=p['reverse']['status'] for p in pairs),
 'selection_is_author_judgment_not_mechanical_discovery':True,'all_inputs_retained':True,'terminal_independent_review':False}
(R/'pair-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
