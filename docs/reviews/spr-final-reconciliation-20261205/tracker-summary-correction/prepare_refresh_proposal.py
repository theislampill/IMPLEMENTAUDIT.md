#!/usr/bin/env python3
"""Prepare exact guarded proposals in scratch; does not edit repository or external state."""
from pathlib import Path
import copy,json,hashlib,re,subprocess,difflib
BASE=Path("/tmp/spr-successor-20261205/post-deletion-20261205/review")
OUT=BASE/"proposed-refresh"
OUT.mkdir(exist_ok=True)
SOURCE="f06af074163b33ac5364de6e07f87b6e91266240"
REPO=Path("/tmp/spr-successor-20261205/IMPLEMENTAUDIT.md")
PATH="docs/maintenance/rlgwo-registry/CURRENT.json"
URL="{{POST_DELETION_REPORT_URL}}"
READ="{{CURRENT_SUMMARY_READBACK_AT_UTC}}"
SAFE="https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/340#issuecomment-7442418747"
def hash(b):
 if isinstance(b,str):b=b.encode("utf-8")
 return hashlib.sha256(b).hexdigest()
def ident(b):
 if isinstance(b,str):b=b.encode("utf-8")
 return {"bytes":len(b),"sha256":hash(b)}
def write_json(name,v):
 (OUT/name).write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n")
rows={r["number"]:r for n in range(1,5) for r in json.loads((BASE/f"CENSUS-PAGE-{n}.json").read_text())}
live=json.loads((BASE/"SURVIVING-FILINGS-REFERENCES-AND-ARCHIVE-READBACK.json").read_text())["records"]
hand=next(c for c in live["comments-339"]["data"] if c["id"]==7442275159)
report=BASE/"POST-DELETION-REVIEW.md"
assert ident(report.read_bytes())=={"bytes":17637,"sha256":"50dae93db5e7a57c451776f2977ccb359b288c4f024382aff66adffb181f7782"}
def one_line(body,prefix):
 matches=[l for l in body.splitlines() if l.startswith(prefix)]
 assert len(matches)==1,(prefix,len(matches))
 return matches[0]
def common(end):
 return ("The clean SSD-L1 receiving owner is #336. **Post-deletion receiving PASS:** the owner deleted #308; independent GitHub receiving returned **HTTP 410 — “This issue was deleted”** at **2026-12-05 18:31:47 UTC**. The complete census received by **18:32:15 UTC** confirms absence, sole normalized R-002D/#336 (CLOSED/completed), all 70 allocations and the three complete OPEN SPR filings; current references and immutable custody survive. "
 +f"[Complete post-deletion receipt]({URL}) · [Preserved earlier deletion-safety review]({SAFE}). "+end)
changes=[]
for n in [333,337,338,339]:
 body=rows[n]["body"]
 find=one_line(body,"The clean SSD-L1 receiving owner is #336.")
 end="The qualified implementation and its complete evidence history below retain their original subject." if n==333 else "The complete governing text, binding index and historical formulation below remain unchanged."
 replacements=[{"find":find,"replace":common(end),"expected_occurrences":1}]
 if n in [337,338,339]:
  find_current=one_line(body,"**Sole current integration proposal:")
  replace_current="**Sole current integration proposal: [draft PR #340](https://github.com/theislampill/IMPLEMENTAUDIT.md/pull/340).** Its current head and current qualification handback bind the actual successor. **Preserved historical baseline:** `f06af074163b33ac5364de6e07f87b6e91266240`, tree `0aa988c712c2fe59303a69e74221e22e23400dc0`; its canonical attempt failed and does not qualify a successor. PR #333 remains frozen implementation/qualification history at `99658af`; standalone integration of its old head is superseded."
  replacements.append({"find":find_current,"replace":replace_current,"expected_occurrences":1})
  find_qualification=one_line(body,"Fresh independent review gives separate technical PASS")
  replace_qualification="Fresh independent review gives separate technical PASS to R-0046, R-0047 and R-0048 and their combined SPR implementation. The historical correction runs [47547297965](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47547297965) and [47548464672](https://github.com/theislampill/IMPLEMENTAUDIT.md/actions/runs/47548464672) completed/failure and remain preserved at their actual subjects. PR #340's actual successor requires its own terminal canonical receiving. **All three accepting decisions, integration authorization and closures remain reserved to the owner. This order stays OPEN.**"
  replacements.append({"find":find_qualification,"replace":replace_qualification,"expected_occurrences":1})
 if n==333:
  find2=one_line(body,"The clean SSD-L1 [#336]")
  prefix=find2.split(" The owner will manually delete",1)[0]
  assert prefix!=find2
  replace2=prefix+" The owner has deleted the polluted former carrier. "+f"[Independent post-deletion receiving]({URL}) confirms explicit HTTP 410, complete census absence, sole normalized R-002D/#336, intact proper filings/custody and surviving maintained references. The [prior safe-to-delete review]({SAFE}) retains its distinct earlier cutoff. This current receipt supersedes the earlier pending-deletion instructions; it changes no original SSD accepting act and supplies no SPR accepting, integration or closure authority."
  replacements.append({"find":find2,"replace":replace2,"expected_occurrences":1})
 changes.append({"carrier":"pull_request" if n==333 else "issue","number":n,"expected_preimage":ident(body),"replacements":replacements})
body=rows[340]["body"]
find=one_line(body,"**Independent final PASS: #308 is safe")
replace=f"**Post-deletion receiving PASS: the owner has deleted #308.** Independent GitHub receiving returned **HTTP 410 — “This issue was deleted”** at **2026-12-05 18:31:47 UTC**. The complete 338-record census received by **18:32:15 UTC** confirms absence, #336 as the sole normalized R-002D issue (CLOSED/completed), all 70 allocations, the three complete OPEN SPR filings and surviving current references and archives. [Complete independent post-deletion receipt]({URL}) · [Preserved pre-deletion safety review]({SAFE}). These tracker/custody observations do not accept, integrate or close SPR, and neither main merge nor a change to PR333's frozen head was required for the deletion."
changes.append({"carrier":"pull_request","number":340,"expected_preimage":ident(body),"replacements":[{"find":find,"replace":replace,"expected_occurrences":1}]})
find=one_line(hand["body"],"**PASS — #308 is safe for the owner's manual deletion.")
replace=f"**Post-deletion receiving PASS — the owner has deleted #308.** Independent GitHub GET returned **HTTP 410 — “This issue was deleted”** at **2026-12-05 18:31:47 UTC**. The complete census received by **18:32:15 UTC** contains 338 distinct records (172 issues and 166 PRs), excludes #308, and verifies #336 as the sole physical normalized R-002D issue, CLOSED/completed. All 70 allocations, the three complete OPEN SPR filings, preserved original custody and maintained references pass. [Complete independent post-deletion report, checks and raw receipts]({URL}) · [Preserved earlier safe-to-delete review]({SAFE}). The actual deletion observation supersedes the former pending308 annotation; all SPR accepting decisions, integration authorization and closures remain owner-reserved."
changes.append({"carrier":"issue_comment","number":339,"comment_id":7442275159,"expected_preimage":ident(hand["body"]),"replacements":[{"find":find,"replace":replace,"expected_occurrences":1}]})
for item in changes:
 body=hand["body"] if item["carrier"]=="issue_comment" else rows[item["number"]]["body"]
 after=body
 for r in item["replacements"]:
  assert after.count(r["find"])==1
  after=after.replace(r["find"],r["replace"],1)
 assert "Actual deletion is unobserved" not in after
 assert "actual deletion effect has not been observed" not in after
 assert "Actual deletion has not been observed" not in after
 assert "actual absence and physical identity uniqueness remain unobserved" not in after
 assert "issues/308" not in after
 if item["number"] in [337,338,339] and item["carrier"]=="issue":
  prior=json.loads((Path("/tmp/spr-successor-20261205/reviews/filing")/"fresh-four-filings-and-original-readback.json").read_text())["sources"][f"issue-{item['number']}"]["issue"]["body"]
  assert after.endswith(prior)
 name=f"{item['carrier']}-{item['number']}"+(f"-{item['comment_id']}" if "comment_id" in item else "")+".body.md.template"
 (OUT/name).write_text(after)
 item.update(postimage_template_file=name,postimage_template=ident(after),report_url_occurrences=after.count(URL),postimage_bytes_with_256_byte_report_url=len(after.encode())+after.count(URL)*(256-len(URL.encode())))
 assert item["postimage_bytes_with_256_byte_report_url"]<65536
 item["preservation"]="Only listed current lifecycle paragraphs change; all other body bytes remain exact."
proposal={"schema":"spr.post-deletion-summary-replacements.v1","status":"PROPOSAL_ONLY; no GitHub mutation performed","preimage_source":"Complete retained post-deletion census and independent comment receiving","required_binding":{"POST_DELETION_REPORT_URL":"Actual published complete post-deletion report URL; resolve before any external write. Do not publish the token."},"apply_rule":"Freshly read each carrier and require the exact preimage byte length and SHA-256, then require each exact find string once; resolve the URL and apply only these replacements. Preserve and read back each full postimage. If a guard differs, review its real intervening delta instead of overwriting.","records":changes}
write_json("SUMMARY-REPLACEMENTS.json",proposal)
oldbytes=subprocess.check_output(["git","-C",str(REPO),"show",f"{SOURCE}:{PATH}"])
old=json.loads(oldbytes);new=copy.deepcopy(old)
new["observed_at"]=READ
new["source_census"]={"complete_records":338,"issues":172,"pull_requests":166,"pages":[100,100,100,38],"observed_from":"2026-12-05T18:32:13Z","observed_through":"2026-12-05T18:32:15Z","scope":"Complete post-deletion raw REST collection; every issue/PR body and each page receiving window retained. Polluted issue308 is absent. All70 standalone normalized issues match the retained allocation mapping; PR335's R-0034 title is a PR reference, not an extra work-order allocation.","post_deletion_report_url":URL,"report_bytes":17637,"report_sha256":"50dae93db5e7a57c451776f2977ccb359b288c4f024382aff66adffb181f7782"}
record_changes=[]
for r in new["records"]:
 got=rows[r["issue"]];before=copy.deepcopy(r)
 r["state_at_receiving"]=got["state"]
 r["body_sha256"]=hash(got["body"])
 if r["issue"] in [337,338,339]:r["body_sha256"]="{{ISSUE_"+str(r["issue"])+"_BODY_SHA256}}"
 assert r["title"]==got["title"]
 fields={k:{"before":before.get(k),"after":r[k]} for k in r if r.get(k)!=before.get(k)}
 if fields:record_changes.append({"identifier":r["identifier"],"issue":r["issue"],"metadata_changes":fields})
new["publication_status"]="All three complete OPEN SPR filings received: R0046/#337, R0047/#338, R0048/#339. 70 allocated identities, high-water72, preserved unallocated gapsR003E/R0042; next unreserved candidateR0049. The owner manually deleted polluted issue308; independent HTTP410 receiving and the complete post-deletion census confirm absence, sole physical normalized R002D/#336 CLOSED/completed, intact proper filings/custody and surviving current references. Separate correction source is not merged or installed. All three SPR accepting decisions, integration authorization and closures remain owner-reserved."
new["title_receiving"]="All70 current standalone normalized issue titles and their identifier/ordinal/carrier mappings were verified against the complete post-deletion census received2026-12-05T18:32:13Z through18:32:15Z. Later current-summary receiving is separately bound below."
new["subsequent_verified_physical_filings"]=[]
new["pending_owner_deletions"]=[]
new["completed_owner_deletions"]=[{"issue":308,"replaced_by":336,"identifier":"R-002D","actor":"Commissioning owner; manual deletion reported","state":"Deleted; independently observed","independently_observed_at":"2026-12-05T18:31:47Z","http_status":410,"response_message":"This issue was deleted","deletion_event_timestamp":None,"timestamp_scope":"The actual deletion-event timestamp was not supplied; this is the independent observation time.","census_absence_received_by":"2026-12-05T18:32:15Z","sole_current_maintained_identity_carrier":336,"post_deletion_report_url":URL,"post_deletion_report_sha256":"50dae93db5e7a57c451776f2977ccb359b288c4f024382aff66adffb181f7782"}]
new["current_summary_receiving"]={"received_at":READ,"scope":"Only current lifecycle summaries were refreshed after the complete census. Original governing bodies and binding history remain unchanged. The body_sha256 values for issues337/338/339 bind their actual postimages after exact readback; other record metadata is from the retained complete census.","post_deletion_report_url":URL,"issue_body_sha256":{"337":"{{ISSUE_337_BODY_SHA256}}","338":"{{ISSUE_338_BODY_SHA256}}","339":"{{ISSUE_339_BODY_SHA256}}"}}
new["historical_receivings"]=[{"scope":"Immutable pre-deletion registry occurrence; this historical source census and pending annotation are superseded for current tracker state by the post-deletion receiving above.","source_commit":SOURCE,"source_path":PATH,"source_url":f"https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/{SOURCE}/{PATH}",**ident(oldbytes),"observed_at":old["observed_at"],"source_census":old["source_census"],"publication_status":old["publication_status"],"title_receiving":old["title_receiving"],"subsequent_verified_physical_filings":old["subsequent_verified_physical_filings"],"pending_owner_deletions":old["pending_owner_deletions"]}]
# Exact identity and immutable entry metadata conservation; only observed state/hash fields may change.
immutable=["identifier","ordinal","issue","url","title"]
assert all(all(a[k]==b[k] for k in immutable) for a,b in zip(old["records"],new["records"]))
for a,b in zip(old["records"],new["records"]):
 assert {k:v for k,v in a.items() if k not in ["state_at_receiving","body_sha256"]}=={k:v for k,v in b.items() if k not in ["state_at_receiving","body_sha256"]}
assert len(new["records"])==70 and new["schema"]==old["schema"]
assert new["unallocated_gaps"]==old["unallocated_gaps"] and new["high_water"]==old["high_water"] and new["next_unreserved_candidate"]==old["next_unreserved_candidate"]
rendered=json.dumps(new,indent=2,ensure_ascii=False)+"\n"
(OUT/"CURRENT.json.template").write_text(rendered)
diff="".join(difflib.unified_diff(oldbytes.decode().splitlines(True),rendered.splitlines(True),fromfile="a/"+PATH,tofile="b/"+PATH))
(OUT/"CURRENT.json.patch.template").write_text(diff)
ops=[]
for k in new:
 if k=="records":continue
 if new[k]!=old.get(k):ops.append({"op":"replace" if k in old else "add","path":"/"+k,"value":new[k]})
for i,(a,b) in enumerate(zip(old["records"],new["records"])):
 for k in ["state_at_receiving","body_sha256"]:
  if a.get(k)!=b.get(k):ops.append({"op":"replace","path":f"/records/{i}/{k}","value":b[k]})
write_json("CURRENT-METADATA-OPERATIONS.json",{"status":"PROPOSAL_ONLY; unresolved tokens must not be published","target":PATH,"expected_f06_preimage":ident(oldbytes),"required_bindings":["POST_DELETION_REPORT_URL","CURRENT_SUMMARY_READBACK_AT_UTC","ISSUE_337_BODY_SHA256","ISSUE_338_BODY_SHA256","ISSUE_339_BODY_SHA256"],"operations":ops})
checks={"source":SOURCE,"source_file":PATH,"source_preimage":ident(oldbytes),"proposed_template":ident(rendered),"schema_unchanged":True,"all70_mapping_and_title_tuples_unchanged":True,"all_record_fields_except_observed_state_and_body_hash_unchanged":True,"allocation_count_highwater_gaps_next_unchanged":True,"original_source_census_preserved_exact":new["historical_receivings"][0]["source_census"]==old["source_census"],"original_source_blob_preserved_by_exact_f06_reference":True,"historical_pending_entry_preserved_exact":new["historical_receivings"][0]["pending_owner_deletions"]==old["pending_owner_deletions"],"current_pending_deletions_empty":True,"state_metadata_changes_from_census":record_changes,"top_level_keys_changed":[k for k in new if new[k]!=old.get(k)],"mutable_summary_carriers":len(changes),"all_exact_replacement_occurrences_verified":True,"all3_full_governing_bodies_preserved":True,"all6_proposed_bodies_fit_65536_bytes_even_with_256_byte_report_URL":True,"final_report_unchanged":ident(report.read_bytes()),"not_claimed":"These are proposed bytes with explicit unresolved evidence bindings, not actual GitHub postimages or a new independent nonauthor review of wording authored in this proposal."}
write_json("PROPOSAL-CHECKS.json",checks)
print(json.dumps({"carriers":[{"type":x["carrier"],"number":x["number"],"comment_id":x.get("comment_id"),"postimage_template":x["postimage_template"],"max_bytes":x["postimage_bytes_with_256_byte_report_url"]} for x in changes],"registry_preimage":ident(oldbytes),"registry_template":ident(rendered),"changed_records":len(record_changes),"changed_top_level":checks["top_level_keys_changed"]},indent=2))

