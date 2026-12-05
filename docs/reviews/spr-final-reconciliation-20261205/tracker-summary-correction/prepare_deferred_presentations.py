#!/usr/bin/env python3
"""Prepare the remaining three guarded current presentations; no external/source mutation."""
from pathlib import Path
import json,hashlib,re
HERE=Path(__file__).resolve().parent
BOUND=HERE/"bound"
OUT=HERE/"deferred";OUT.mkdir(exist_ok=True)
proposal=json.loads((BOUND/"SUMMARY-REPLACEMENTS-BOUND.json").read_text())
by={(r["carrier"],r["number"]):r for r in proposal["records"]}
SHA="{{SUCCESSOR_SHA}}";TREE="{{SUCCESSOR_TREE}}";PARENT="{{SUCCESSOR_PARENT_SHA}}"
RUN="{{SUCCESSOR_CANONICAL_RUN_ID}}";ATTEMPT="{{SUCCESSOR_CANONICAL_ATTEMPT}}";STATUS="{{SUCCESSOR_CANONICAL_OBSERVED_STATUS}}";TIME="{{SUCCESSOR_CANONICAL_OBSERVED_AT_UTC}}"
RECEIVING="{{CANONICAL_RECEIVING_DISPOSITION}}"
FOCUSED="{{PORTAL_FOCUSED_RECEIVING_TEXT}}";REVIEW="{{SUCCESSOR_SOURCE_AND_FOCUSED_REVIEW_URL}}"
POST="https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/8bdee48b8d722c76012e871d21164f6283ec89e1/docs/reviews/spr-final-reconciliation-20261205/post-deletion/POST-DELETION-REVIEW.md"
RUNURL=f"https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/{RUN}"
F06="f06af074163b33ac5364de6e07f87b6e91266240"
def ident(s):
 if isinstance(s,str):s=s.encode()
 return {"bytes":len(s),"sha256":hashlib.sha256(s).hexdigest()}
def replace_line(b,prefix,new):
 lines=[l for l in b.splitlines() if l.startswith(prefix)]
 assert len(lines)==1,(prefix,len(lines))
 assert b.count(lines[0])==1
 return b.replace(lines[0],new,1)
def candidate_links(b):
 return b.replace("/blob/"+F06+"/","/blob/"+SHA+"/")
items=[]
# PR333 body+closed state is one atomic metadata mutation after exact subject guards.
r=by[("pull_request",333)];b=Path(r["postimage_file"]).read_text()
b=b.replace("## Current successor handback — 5 December 2026","## Superseded PR — retained implementation and qualification history",1)
b=replace_line(b,"**Sole current integration proposal:",f"**Sole current integration proposal: [draft PR #340](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/340), commit `{SHA}`, tree `{TREE}`.** PR #333 is CLOSED without merge as superseded, under the owner's retirement directive. Its frozen head `99658af477e2e17206f9fa044edaa20f4aa21a3b`, complete tree `89b757ad045f5bd5c52c9b388f786b5fd4460ce2` and full implementation/qualification history remain intact. Closing this historical proposal supplies no SPR acceptance, integration authorization or work-order closure.")
b=replace_line(b,"Fresh independent review gives separate technical PASS",f"Fresh independent review gives separate technical PASS to R-0046, R-0047 and R-0048 and their combined SPR implementation. Correction runs [47547297965](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47547297965) and [47548464672](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47548464672) remain completed/failure on their actual subjects. The current candidate's [canonical occurrence {RUN}]({RUNURL}), attempt {ATTEMPT}, was observed **{STATUS}** at **{TIME}**. {RECEIVING} **All three accepting decisions, integration authorization and closures remain reserved to the owner. This PR's retirement is supersession without merge, not an accepting act.**")
b=replace_line(b,"The sole current integration proposal is the complete corrected",f"The sole current integration proposal is the complete corrected [draft PR #340](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/340), exact commit `{SHA}`, tree `{TREE}`, into unchanged main0fd after its own required qualification and the owner's separate accepting decisions and integration authorization. The earlier standalone-PR333 proposal is superseded; this PR is retired CLOSED without merge while its frozen source and historical qualification remain accessible. Any changed candidate head/base reopens only affected evidence uses.")
b=candidate_links(b)
assert "PR333 stays OPEN" not in b
items.append({"carrier":"pull_request","number":333,"expected_preimage":r["expected_preimage"],"required_state_before":"open","required_head_before":"99658af477e2e17206f9fa044edaa20f4aa21a3b","required_base_before":"0fd508bff44abfcbf1056b5bb717192c32768ece","required_merged_before":False,"mutation_fields":{"state":"closed","body_template_file":"pull_request-333.body.md.template"},"required_after":{"state":"closed","merged":False,"head_sha":"99658af477e2e17206f9fa044edaa20f4aa21a3b"},"body":b})
# PR340: current four-file successor, both failed predecessors, actual later occurrence.
r=by[("pull_request",340)];b=Path(r["postimage_file"]).read_text()
b=replace_line(b,"SPR's implementation was filed under the SSD carrier.","SPR's implementation was filed under the SSD carrier. The owner commissioned three complete proper SPR work orders, a clean SSD replacement, lossless historical custody, correct numbering and surviving current references. The inherited identity/helper failures, the later historical-denial checker failure and the subsequent portal admitted-source-contract failure are retained with their bounded repairs. The owner has now deleted the polluted physical carrier, and complete independent post-deletion receiving passes.")
b=replace_line(b,"**Sole current integration candidate:**",f"**Sole current integration candidate:** `{SHA}`  ")
b=replace_line(b,"**Complete tree:**",f"**Complete tree:** `{TREE}`  ")
b=replace_line(b,"**Parent:**",f"**Parent:** `{PARENT}`  ")
b=replace_line(b,"This complete corrected branch includes", "This complete corrected branch includes the qualified SPR implementation, the already integrated DRF/SSS contributions, the original filing correction and bounded source/reference/receiving repairs. [PR333](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/333) is CLOSED without merge as superseded, frozen at `99658af477e2e17206f9fa044edaa20f4aa21a3b`, tree `89b757ad045f5bd5c52c9b388f786b5fd4460ce2`, preserving its complete implementation and qualification evidence. Its retirement accepts or closes none of the three proper SPR work orders.")
b=replace_line(b,"- Reconcile 70 allocated identities","- Preserve all 70 identity/ordinal/carrier/title mappings through R-0048, genuine unallocated R-003E/R-0042 and next candidate R-0049. Refresh only the seven changed receiving-metadata records, the actual 338-record post-deletion census and observed deletion of #308; retain the original census and frozen f06 registry occurrence in explicit history. The sole physical normalized R-002D owner is completed #336.")
line=next(l for l in b.splitlines() if l.startswith("- Correct the claim checker's misreading"))
b=b.replace(line,line+"\n- Close the actual portal admitted-source dependency with an additive V4 profile, preserving V1–V3 and the complete 49-slot invocation plan. Update the existing fixture and companion explanation; retain source-drift refusal for all six pinned sources.",1)
b=replace_line(b,"SPR scientific/product semantics are unchanged","SPR scientific/product semantics remain unchanged from the qualified implementation. Packaged identity-namespace/resolver differences retain their earlier reviewed scope. Historical f06 supplied the narrow claim-checker/test-wrapper repair; the current successor adds the bounded portal source-contract/fixture/companion repair and documentary current-tracker reconciliation. It adds no archive exemption, authority, workflow or budget increase, and it does not overwrite historical source contracts.")
line=next(l for l in b.splitlines() if l.startswith("The identity/helper repairs have"))
b=b.replace(line,"Preserved earlier focused evidence: "+line+"\n\n"+f"Current successor source and focused receiving: {FOCUSED} [Complete source/focused receipt]({REVIEW}).",1)
b=replace_line(b,"**Required successor occurrence:**",f"**Preserved f06 occurrence:** [47548464672](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47548464672) completed/failure because the portal helper rejected current test bytes outside its admitted source contract. The additive V4 repair preserves this failure and the existing historical profiles.\n\n**Required actual successor occurrence:** [{RUN}]({RUNURL}), attempt {ATTEMPT}, head `{SHA}`, observed **{STATUS}** at **{TIME}**. {RECEIVING} The successful frozen run47519602657 still qualifies its actual99658/tree89b subject and is not credited to changed bytes.")
b=candidate_links(b)
items.append({"carrier":"pull_request","number":340,"expected_preimage":r["expected_preimage"],"required_state_before":"open","required_head_before":SHA,"required_base_before":"0fd508bff44abfcbf1056b5bb717192c32768ece","required_merged_before":False,"mutation_fields":{"body_template_file":"pull_request-340.body.md.template"},"required_after":{"state":"open","draft":True,"merged":False,"head_sha":SHA},"body":b})
# Current combined handback: update only the mutable current summary, retaining old occurrences as history.
r=by[("issue_comment",339)];b=Path(r["postimage_file"]).read_text()
b=replace_line(b,"The sole current integration proposal is",f"The sole current integration proposal is **[draft PR #340](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/340)** at exact commit **`{SHA}`**, complete tree **`{TREE}`**, based on unchanged main `0fd508bff44abfcbf1056b5bb717192c32768ece`. The filing branch is `pro/spr-filing-correction-20261205`; the actual commit parent is `{PARENT}`. Frozen f06/tree0aa and 2cba/treeaa7 retain their actual failed canonical occurrences. The new candidate is bound by its own source/focused receiving and canonical occurrence.")
b=replace_line(b,"**[PR #333]", "**[PR #333](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/333) is CLOSED without merge as superseded, retaining frozen `99658af477e2e17206f9fa044edaa20f4aa21a3b`, tree `89b757ad045f5bd5c52c9b388f786b5fd4460ce2`, and its complete implementation/qualification history.** This owner-directed retirement closes only the superseded PR. No SPR accepting act, integration or proper-work-order closure follows.")
b=replace_line(b,"- **Corrected candidate A6-P:",f"- **Corrected candidate A6-P:** {RECEIVING}")
b=replace_line(b,"The [complete fresh independent whole-result report]",f"The [complete fresh independent whole-result report](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/333#issuecomment-7442140972) and [all 27 criterion/evidence entries](https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/{SHA}/docs/reviews/spr-successor-final-20261205/whole-result/CRITERION-EVIDENCE-MATRIX.json) retain the separate three-constituent and whole-result technical judgments. The [preceding aa7 applicability receipt](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/340#issuecomment-7442141252), [earlier source review](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/340#issuecomment-7442141594) and [original filing successor report](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/340#issuecomment-7442141992) retain their exact historical subjects and verdicts. Current successor source/focused receiving: {FOCUSED} [Complete current receipt]({REVIEW}). The final source adds the bounded portal dependency repair and documentary tracker reconciliation over failed f06; no new SPR scientific/product repair or repeated unaffected campaign is claimed.")
b=replace_line(b,"The qualified frozen occurrence",f"The qualified frozen occurrence [47519602657](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47519602657) and its [independent terminal PASS](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/333#issuecomment-7440888408) remain valid for99658. Correction run [47547297965](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47547297965) failed on the historical-denial checker; run [47548464672](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47548464672) then failed on the portal admitted-source dependency. Their exact records and earlier focused successes remain, without promoting them to complete qualification. The actual successor canonical occurrence is **[{RUN}]({RUNURL})**, attempt {ATTEMPT}, head `{SHA}`, observed **{STATUS}** at **{TIME}**. {RECEIVING} No prior occurrence is silently relabeled.")
b=replace_line(b,"The [full final failure/repair/applicability judgments]",f"The [preserved claim-repair applicability judgment](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/340#issuecomment-7442315578) remains bound to its historical two-file subject. The [pre-deletion evidence custody](https://github.com/theislampill/IMPLEMENTAUDIT.md/tree/ce7cd7dc8b8bab65224af265c95ec3612be43641/docs/reviews/spr-successor-receipts-20261205) and [actual-deletion/failed-f06 evidence custody](https://github.com/theislampill/IMPLEMENTAUDIT.md/tree/8bdee48b8d722c76012e871d21164f6283ec89e1/docs/reviews/spr-final-reconciliation-20261205) preserve the complete reports and raw records at their own occurrences. These custody commits are separate from the proposed integration candidate `{SHA}`. The current post-deletion and source/focused receipts supersede stale current-status wording while retaining those historical bytes.")
b=candidate_links(b)
items.append({"carrier":"issue_comment","number":339,"comment_id":7442275159,"expected_preimage":r["expected_preimage"],"mutation_fields":{"body_template_file":"issue_comment-339-7442275159.body.md.template"},"required_before":"Both PR body updates and PR333 closed/unmerged readback completed; all three SPR issues remain open","body":b})
for r in items:
 assert "Actual deletion is unobserved" not in r["body"] and "observed in progress" not in r["body"]
 assert "issues/308" not in r["body"]
 name=r["mutation_fields"]["body_template_file"];(OUT/name).write_text(r["body"]);r["template_identity"]=ident(r["body"])
 r["required_bindings"]=sorted(set(re.findall(r"\{\{([A-Z0-9_]+)\}\}",r["body"])))
 r["postimage_maximum_rule"]="After actual binding, require less than65536UTF8bytes and no unresolved tokens; read back complete body exactly."
 del r["body"]
bindings={
"SUCCESSOR_SHA":"Actual published candidate commit; verify PR340 head matches.",
"SUCCESSOR_TREE":"Actual complete published tree, independently received.",
"SUCCESSOR_PARENT_SHA":"Actual published parent; preserve failed f06 occurrence.",
"SUCCESSOR_CANONICAL_RUN_ID":"Actual existing successor workflow run ID; no invented ID.",
"SUCCESSOR_CANONICAL_ATTEMPT":"Actual run attempt.",
"SUCCESSOR_CANONICAL_OBSERVED_STATUS":"Actual observed status/conclusion, e.g. in_progress or completed/success; no projected result.",
"SUCCESSOR_CANONICAL_OBSERVED_AT_UTC":"Actual receiving time for that observation.",
"CANONICAL_RECEIVING_DISPOSITION":"Exact current A6-P/terminal receiving disposition and limits. Keep pending when no terminal receiving exists; a workflow status alone is not accepting authority.",
"PORTAL_FOCUSED_RECEIVING_TEXT":"Actual bounded source/portal-only qualification result and material limits; obtain from its received evidence, not an expectation.",
"SUCCESSOR_SOURCE_AND_FOCUSED_REVIEW_URL":"Actual accessible complete independent source/focused receipt."
}
out={"schema":"spr.deferred-current-presentation.v1","status":"PROPOSAL_ONLY; root binds actual publication/run/receiving values. No mutation performed.","repository":"theislampill/IMPLEMENTAUDIT.md","required_bindings":bindings,"sequence":["Verify actual candidate/tree/parent, unchanged main/base and actual canonical occurrence; bind only observed evidence values.","Freshly verify PR333 complete body preimage, open/unmerged state and exact99658 head. In one update_pull_request call set body and state=closed; do not change head/base/title or delete the branch.","Read back PR333 full body and actual closed/unmerged/frozen-head result. Preserve actual closed_at; do not invent it.","Freshly guard PR340 body preimage and actual new head/base; update only body and verify full readback/open/draft/unmerged state.","Freshly guard and update339/comment7442275159 only after those actual results; read back full comment. All3 proper issue bodies stay unchanged and OPEN.","Receive the three current presentation changes and retirement separately; do not repeat the complete census or touch the registry's three issue-body hashes."],"records":items,"scope_boundary":"The three proper issue current bodies and final documentary registry are already independently received. These deferred PR/comment updates do not feed back into their body hashes. All SPR accepting decisions/integration/proper-issue closures remain owner-reserved."}
(OUT/"DEFERRED-REPLACEMENTS.json").write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n")
print(json.dumps({"records":[{"carrier":r["carrier"],"number":r["number"],"comment_id":r.get("comment_id"),"template":r["mutation_fields"]["body_template_file"],**r["template_identity"]} for r in items],"structured":ident((OUT/"DEFERRED-REPLACEMENTS.json").read_bytes())},indent=2))

