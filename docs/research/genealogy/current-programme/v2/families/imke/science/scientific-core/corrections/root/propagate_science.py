#!/usr/bin/env python3
"""Propagate the focused scientific corrections; does not alter admitted A sources."""
import argparse,json
from pathlib import Path

ROOT_REF='corrections/root/DEVELOPMENTAL-RECONSIDERATION.md'
CANDIDATES={
'S-N01':('RESULT_PRESERVED_SCOPE_ENRICHED','QF01 makes the existing occurrence-defined formal context available, while QF03 adds a separately supplied design-policy context. Neither repairs an open-corpus no-hit into an exhaustive counterexample oracle. The original ranked-retrieval counterexample and its unknown-incidence control remain unchanged.',['QF01','QF03'],[]),
'S-N02':('RESULT_PRESERVED_RECEIVING_REFINED','The existing source-root conflict/repair construction remains valid. QF02 now requires an actual same-root or event relation before a qualitative counting/dependence restriction is received; evaluation purpose, authority and lifecycle cost cannot supply that relation.',['QF02'],[]),
'S-N03':('RESULT_PRESERVED_NEW_PARTIAL_CONTEXT_RECEIVING','The two equal-content occurrences now form the explicit Approved context for FCA-01. A singleton modeled extent is useful even though it supplies no new external approval event. The original lens-law/history counterexample remains unchanged.',['QF01'],['A2:FCA-01']),
'S-N04':('RESULT_PRESERVED_NATIVE_COUNTERPARTS_RECEIVED','The admitted A2 relational outputs and actual H/pi/q tables supply additional consequential losses and sufficient decoders to information preservation. Their carrier-specific meaning is retained; association cannot be recovered from an absent relation.',['QF01'],['A2:FCA-06']),
'S-N05':('RESULT_PRESERVED_STATISTIC_DEPENDENCE_CLARIFIED','The duplicate-root probability construction remains unchanged. The corrected DB-15 contracts distinguish roots, events and logical/conditional-error relations. S-V2-R01 shows that expected counts need only the supplied marginals, whereas the changed any-error question differs across three explicit joint completions. No numerical calibration is demanded for a sufficient qualitative restriction.',['QF02','QF01'],['A2:DIA-P11','A3:DSR-P08']),
'S-N06':('AFFECTED_RECONSIDERATION_RESULT_UNCHANGED','Evidence withdrawal still enlarges a compatible nonempty population and can shrink its common-action set under fixed complete menus. None of the three corrections reverses that inclusion argument. Shared-root constraints and newly received criteria remain separately bound; the original finite witness and analytical FCA incidence are preserved.',['QF01','QF02','QF03'],[]),
'S-N07':('RESULT_PRESERVED_NEW_POLICY_CARRIER_BRANCH','QF03 receives literal A3 policy identities and actual acceptability criteria into A2. Routing is feasible in both supplied workloads, although no displayed policy is cost optimal in both. QF01 also shows that the existing relational bit suffices for the exact supplied formal menu while losing host identity; the existing HostY bit preserves the joint task. This is a bounded additional common-action/representation branch; the existing action-cover theorem, observation obstruction and nonunique-maximal-compression examples remain unchanged.',['QF03'],['A3:DSR-P08']),
'S-N08':('RESULT_PRESERVED_NEW_CRITERION_RELATIVE_INQUIRY','For the admitted two-workload policy table, routing already meets feasibility. Under cost minimization, a perfect workload query with independent prior p=P(N=10) and cost c changes the selected policy and has gross expected saving4p relative to the fixed common-feasible routing baseline, hence that comparison has net benefit iff4p>c. An optimal no-query reading requires0<p<1 and feasibility on every retained workload; with trusted p=1, careful is already available without a query. The prior, query reliability and acquisition burden are not supplied by A3. The original four-world entropy/value discriminator remains unchanged.',['QF03'],['A3:DSR-P08']),
'S-N09':('TOTAL_MAP_DERIVATION_PRESERVED_PARTIAL_DECODER_SCOPE_ADDED','S-V2-R02 receives A2 OP09: the migrated representation determines ADA/LIN but the old renderer is undefined. An available partial decoder must be defined on the reached image and return the protected answers. The original total deterministic continuation theorem is unchanged; partial enabledness, complete dependency semantics and arbitrary future operations remain separate.',['QF01'],['A2:MDE-04','A2:DIA-P13']),
'S-N10':('MECHANISM_EXTENDED_BY_ACTUAL_VERSION_AND_CRITERION_CASES','S-V2-R02 distinguishes changed diagnosis under a fixed observation, unchanged migration answer with unavailable old decoder, and a routing policy whose feasibility survives while cost optimality changes. The OP09 affected list is received conditionally, without inventing a complete dependency graph. OP02 also supplies the old-closure plus membership-bit decoder that recovers all16 updated answers after the supplied row addition, with3 changed and13 retained; this is not arbitrary-edit completeness. The original record-supported selective-reopening witness remains valid at its narrower scope.',['QF01','QF03'],['A2:DIA-P13','A2:MDE-04','A3:DSR-P08']),
'S-N11':('RESULT_PRESERVED_UNIT_AND_SHARED_WITNESS_BOUNDARIES_SHARPENED','QF02 binds each retained contribution to an actual response, episode, row, case or shared-source occurrence. Multiple criteria on one response do not become independent response trials; an exact common-root restriction does not impute omitted outcomes. The original evaluation reversal,64 completions and weighting alternative remain unchanged.',['QF02'],[]),
'S-N12':('CONFIGURATION_RETAINED_NO_NEW_PROPERTY','The pairwise-versus-triple common-witness obstruction remains unchanged. New policy/model compositions have one explicitly bound carrier and criterion; a collection of positive pairwise entries still does not prove a higher-order common witness or irreducible three-lineage result.',['QF01','QF02','QF03'],[]),
'S-N13':('FEASIBILITY_FIRST_RESULT_PRESERVED_COST_BRANCH_ENRICHED','The native W01/W05 policy values preserve all setup/per-item costs and show that an admissible selection can change with workload. At10 tasks careful cost80 beats routing84 while both satisfy the stated constraints. This does not establish global optimality beyond the three policies or an operational saving. The original answer-changing cheap-candidate exclusion is unchanged.',['QF03'],['A3:DSR-P08']),
'S-N14':('RESULT_PRESERVED_ACTUAL_MIGRATION_DECODER_ADDED','The actual OP09 old renderer is undefined on both migrated rows even though the new decoder returns ADA/LIN. The actual relational feature needs the additional HostY bit to distinguish GY from GZ for the host question. These add concrete available/absent decoder branches to the original codebook example, without a cold-receiver efficacy claim.',['QF01'],['A2:MDE-04','A2:FCA-06']),
'S-N15':('BOUNDED_COMPONENT_DEVELOPED_STRONGER_CLAIM_REMAINS_UNRESOLVED','QF03 now supplies a real finite return component: A3 policy/criterion values enter an A2 context, question or common-action test and can yield a criterion-relative next inquiry. This is more than the old copied A2 return. The separate supplied OP02 closure maintenance decoder realizes another bounded update component. It still supplies no new external observation, longitudinal comparison, independently judged research-generation outcome or evidence of general net self-improvement.',['QF01','QF02','QF03'],['A3:DSR-P08']),
'S-N16':('CONDITIONAL_RELATION_PRESERVED_STRONGER_UNIVERSAL_CLAIM_REJECTED','The actual A3 shared-study and response-unit branches restrict confidence and counting; they do not merge human interpretation, LLM response and durable learning into one efficacy mechanism. QF02 preserves their distinct populations and limits. The original refusal of a universal receiver form remains justified.',['QF02'],[])
}
CONFIGS={
'S-CFG01':'Receive the actual OP09 or OP05 packet through the stated small decoder; compare direct source reading. A2 supplied values suffice for this partial operation without a general modeling platform.',
'S-CFG02':'The newly available two-occurrence and design-policy contexts are finite receiving cases. They add no exhaustive Web oracle or new observed counterexample. Retain the original counterexample-led route and its corpus limit.',
'S-CFG03':'Use actual source roots and logical event constraints from corrected DB-15 members. A purpose/authority/cost distinction cannot instantiate evidence dependence. Preserve the original conflict/repair construction and independently warranted assertion interpretation.',
'S-CFG04':'The A3 policy table yields a common feasible routing action across the two workloads, but no common cheapest displayed feasible policy. The required criterion changes the useful representation; three-row inspection remains sufficient.',
'S-CFG05':'Under feasibility alone no workload query is needed for the supplied pair of possibilities. Under cost minimization an independently specified perfect query yields benefit4p-c relative to fixed common-feasible routing on retained H={100,10}. This is an optimal no-query comparison only with0<p<1 and feasibility across retained H; trusted p=1 permits careful without inquiry. Missing prior/query reliability/cost remains unresolved.',
'S-CFG06':'Selective reopening now receives actual model-version, field/decoder and criterion changes. Validate the changed predicate and the supplied dependency receipt; do not withdraw unrelated valid science or infer completeness from a short dependency list.',
'S-CFG07':'Add the actual partial-decoder availability test on OP09. Preserve the total-map continuation proof and explicit limits for partial operations; a decoder repair is not a proof of every subsequent migration.',
'S-CFG08':'Bind exact experimental/analytical units and the requested statistic. Retain common-root restrictions and conditional-error relations; expected-count receiving does not demand independence. Joint-event questions need their own sufficient information.',
'S-CFG09':'Keep real visual/workplace/model response populations separate and preserve the actual supplied observation units. No new visual encoding, field efficacy or human/LLM interchangeability is established by a corrected dependence adapter.',
'S-CFG10':'Optional composition: information retains actual criterion/version/decoder routes; A2 receives the finite context/action question; A3 supplies named policies and constraints. Every interface needs the exact map. Direct tables/notes substitute, so no irreducible three-lineage property is claimed.',
'S-CFG11':'Recompare the adequate direct method under the changed task. Include A3 routing setup65 and per-item overhead0.2, acquisition cost for new joint information or workload query, and ongoing mapping/maintenance. No pooling of unrelated stipulated resource units.'
}
INQUIRIES={
'SQ01':'Concrete occurrence and policy contexts are now available. Finite incidence/closure is useful within its stated interpretation; external category adequacy and open-corpus completeness are not supplied.',
'SQ02':'Actual diagnosis-version, migration-decoder and workload-criterion changes distinguish answer currentness, decoding availability and retained feasibility. Stop only at the unestablished specific external binding.',
'SQ03':'QF01 recovers current A2 representations and exact decoder/loss operands; QF03 adds policy criterion receiving. Original graph/lens results remain; missing policy-to-graph maps are not invented.',
'SQ04':'Actual common-root/logical-event restrictions replace generic relabeling. Expected count and joint-event risk require different information. Policy workload inquiry is conditional on independently supplied prior, cost and observation reliability.',
'SQ05':'Eleven QF03 reverse branches now have separately supplied A3 products and actual new S receiver operations; eight retain particular mapping gaps. All nineteen old copied products are withdrawn and all forwards preserved.',
'SQ06':'Known finite decoders and native observation units enable useful scoped receiving. Actual cold interpretation, accessible display, learning and field performance are separate unperformed investigations.',
'SQ07':'New optional information/model/design compositions have exact carrier/criterion requirements and direct substitutes. The existing joint-witness counterexample still blocks a pairwise-to-higher-order inference.',
'SQ08':'A bounded feedback component is now constructed. General recursive research improvement remains unresolved because no new longitudinal/independent outcome comparison or measured all-in burden is supplied.'
}

def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def propagate(core):
 d=Path(core)/'data';read=lambda n:json.loads((d/n).read_text())
 c=read('S-CANDIDATES.json')
 for r in c['candidates']:
  status,result,findings,parents=CANDIDATES[r['id']]
  r['parents']=list(dict.fromkeys(r['parents']+parents))
  r['focused_continuation']={'status':status,'findings':findings,'scientific_reconsideration':result,'evidence':[ROOT_REF]+['corrections/'+f.lower()+'/REPORT.md' for f in findings], 'source_evidence_ceiling':'Admitted parent constructed/scoped observations retain their original ceilings; new S receiving is not an independent external observation.', 'stronger_property_or_native_effect':'NOT_ESTABLISHED_BY_THIS_CORRECTION'}
  if r['id']=='S-N15':r['disposition']='EXAMINED_UNRESOLVED_STRONGER_CAPABILITY'
 c['schema']='IMKE-S-candidates-v2';c['focused_continuation']='All16 reconsidered against actual QF01–QF03 corrected science; no predetermined new property count.';write(d/'S-CANDIDATES.json',c)
 cfg=read('CONFIGURATIONS.json')
 for r in cfg['configurations']:
  r['focused_continuation']={'actual_changed_or_preserved_operation':CONFIGS[r['id']],'evidence':ROOT_REF,'claim_limit':'Scoped optional configuration, not a newly qualified native capability or universal necessity.'}
 cfg['schema']='IMKE-S-configurations-v2';write(d/'CONFIGURATIONS.json',cfg)
 iq=read('INQUIRY-COVERAGE.json')
 for r in iq['inquiries']:r['focused_continuation']={'result':INQUIRIES[r['id']],'evidence':ROOT_REF,'status':'AFFECTED_SCIENTIFIC_RECONSIDERATION_COMPLETE_AT_STATED_SCOPE'}
 iq['stopping_reason']='The actual affected causal populations were received:504 information/model unresolved blocks (3533 current U members),16 DB15 members and19 DSRP08 reverse members, including the independently assessed opposites. Concrete existing source products were inventoried and meaningful newly available compositions developed. Remaining member gaps are named in correction dossiers; no inference from absent positive membership to absent output, no whole-receiver demand, no claim of universal research saturation.'
 iq['search_change_account']='The corrections add concrete scientific receiving and bounded developmental constructions. Preserved prior-art findings suffice for these elementary scoped claims; no new worldwide novelty or general empirical capability is asserted and no broad campaign is repeated.';write(d/'INQUIRY-COVERAGE.json',iq)
 sb=read('SEMANTIC-BRIDGE.json')
 additions={
 'SB01':'QF02 requires an actual event/source relation; purpose, authority and cost do not establish it.',
 'SB02':'QF01 binds draft-event/approval-event and Approved incidence; QF03 binds the literal policy objects and defined threshold attributes. These are modeled contexts with independently specified dictionaries.',
 'SB03':'A newly defined finite question can guide inquiry; no-hit remains distinct from a proved negative or complete oracle.',
 'SB04':'QF01 receives actual A2 uncertain candidate populations and joint support, retaining missing menus/unknown distinctions. Independence is not manufactured from labels.',
 'SB05':'QF03 receives A3 policy criteria on their actual policy carrier. No policy-to-graph rule/match mapping is supplied for the eight unresolved reverse ports.',
 'SB06':'QF01 actual OP05 and OP09 yield available decoder and failure witnesses. S-V2-R02 makes domain availability of a partial decoder explicit.',
 'SB07':'S-V2-R02 distinguishes changed answer, unavailable old decoder and changed cost optimum. The actual affected-dependency receipt remains conditional on completeness.',
 'SB08':'QF02 keeps response/event identity, common roots, paired logical events and the chosen statistic distinct. S-V2-R01 expected-count arithmetic survives missing joint calibration; its changed any-error question does not.',
 'SB09':'QF03 workload query changes cost-optimal choice but not the existence of common feasibility; the independent retained H,p,c and observation premises bound the4p-c comparison against fixed routing. A degenerate prior can change the no-query baseline.',
 'SB10':'QF02 uses actual native visual/workplace/response units for qualitative restrictions, preserving original observation scope and receiver-specific evidence ceilings.'}
 for r in sb['bridges']:r['focused_continuation']={'receiving_correction':additions[r['id']],'evidence':ROOT_REF}
 write(d/'SEMANTIC-BRIDGE.json',sb)
 sd=read('SOURCE-DEPENDENCE.json')
 sd['groups'] += [
  {'id':'SD-V2-01','claim_members':['A1:DB-15','A2:DIA-P11','A3:DSR-P08'],'shared_root':'Admitted finite stipulated probability/policy cases plus S-authored receiving alternatives','consequence':'Recomputed or projected model values are not independent empirical replications. Root R01 joint completions are hypothetical alternatives with shared marginal premises.','evidence':['corrections/root/dependence-question-inputs.json','corrections/root/dependence-question-results.json']},
  {'id':'SD-V2-02','claim_members':['A3:DSR-P08','A2:FCA-01','A2:CMP-02','A2:DIA-P07'],'shared_root':'The one DSR-W01/W05 policy family supports several distinct receiving operations.','consequence':'Eleven new reverse contracts do not constitute eleven independent observations or eleven discovered general properties.','evidence':['corrections/qf03/policy-inputs.json','corrections/qf03/policy-results.json']},
  {'id':'SD-V2-03','claim_members':['A3:VIS-P07','A3:VIS-P10','A3:C-P01','A1:DB-15'],'shared_root':'The exact corrected member dossiers identify shared paired truth rows and common-source branches.','consequence':'Keep the actual truth/event restriction; do not count use by several properties as independent corroboration.','evidence':['corrections/qf02/QF02-MEMBER-DISPOSITIONS.json']}]
 write(d/'SOURCE-DEPENDENCE.json',sd)
 docs=read('DOCUMENTATION-DISPOSITIONS.json')
 docnotes={
 'DOC-S01':'All11 traditions and13 inherited internal results retain their source memberships. Additional S receiving is not new historical disciplinary origin.',
 'DOC-S02':'Expose corrected live contracts plus recoverable v1 withdrawals, exact final manifests, complete A source routes, public projection and focused source-reading limits.',
 'DOC-S03':'Add task-relative currentness, actual partial decoder availability, statistic-relative dependence and the bounded design-to-model feedback component; keep stronger native/empirical/recursive claims unresolved.',
 'DOC-S04':'Same B1–B3 receive the corrected scientific core plus both later terminal judgments. Preserve3RLGWOs,4scopes,S inL3 and all later C/D responsibilities.',
 'DOC-S05':'Retain both v1 adverse terminal judgments and every old false product. Distinguish withdrawal of a product from retention of a relationship through a new justified branch.',
 'DOC-S06':'Preserve full setup/acquisition/interpretation/maintenance costs, direct-table substitutes and evidence-archive versus runtime-budget distinction.',
 'DOC-A2-ED01':'Unchanged nonblocking later publication obligation. No A2 source wording edited in this successor.',
 'DOC-A2-ED02':'Unchanged nonblocking later publication obligation. No historical A2 labels edited or constituent qualification reopened.'}
 for r in docs['dispositions']:
  r['focused_continuation']={'disposition':docnotes[r['id']],'status':'PREPARED_UNPUBLISHED_NOT_NATIVE_DELIVERY','evidence':ROOT_REF}
 docs['schema']='IMKE-S-doc-dispositions-v2';write(d/'DOCUMENTATION-DISPOSITIONS.json',docs)
 intake=read('NEUTRAL-INTAKE.json');cm={r['id']:r for r in c['candidates']}
 for r in intake['S_opportunities']:
  z=cm[r['scientific_candidate']];r['parents']=z['parents'];r['focused_continuation']=z['focused_continuation']
  r['scientific_disposition']=z['disposition']
  r['current_opportunity']=z['focused_continuation']['scientific_reconsideration']
  r['complete_linked_scientific_inputs']=['data/CANONICAL-POPULATION.json','data/INPUT-LOCK.json','data/DIRECTIONAL-CONTRACTS.json','data/RELATION-BLOCKS.json','data/S-CANDIDATES.json','corrections/QF-DISPOSITIONS.json',ROOT_REF,'methods/receive_inputs.py']
  r['current_qualification']='AUTHOR_CORRECTED_V2; SAME_TWO_EXISTING_FUNCTIONS_TERMINAL_JUDGMENTS_REQUIRED'
 intake['schema']='IMKE-S-neutral-B-intake-v2'
 intake['governance']['readiness']='Complete corrected author science and neutral preparation; own-lineage preparation remains permitted. Final S-dependent receiving readiness awaits both existing independent functions on this exact v2 core.'
 intake['full_input_rule']='Every inherited trace retains its complete native record/locator and unchanged source-root package. Correction summaries are navigation only; B1–B3 receive the full linked scientific inputs, the v1 review history and both eventual v2 terminal judgments.'
 write(d/'NEUTRAL-INTAKE.json',intake)
 return {'candidates_reconsidered':len(c['candidates']),'configurations_reconsidered':len(cfg['configurations']),'inquiry_families':len(iq['inquiries']),'documentation_dispositions':len(docs['dispositions']),'inherited_traces_preserved':len(intake['base_and_internal_opportunities']),'S_opportunities_updated':len(intake['S_opportunities'])}

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('core',type=Path);a=ap.parse_args();print(json.dumps(propagate(a.core),indent=2))
