#!/usr/bin/env python3
"""Bounded read-only receiving of actual #308 deletion and surviving tracker references."""
from pathlib import Path
import json, hashlib, re, subprocess
HERE=Path(__file__).resolve().parent
PRIOR=Path("/tmp/spr-successor-20261205/reviews/filing")
REPO=Path("/tmp/spr-successor-20261205/IMPLEMENTAUDIT.md")
SOURCE="f06af074163b33ac5364de6e07f87b6e91266240"
TREE="0aa988c712c2fe59303a69e74221e22e23400dc0"
ARCHIVE="9c7fc83b0d8e381610f29b7d6d872a07a1257ba0"
CUSTODY="ce7cd7dc8b8bab65224af265c95ec3612be43641"
MAIN="0fd508bff44abfcbf1056b5bb717192c32768ece"
errors=[]
def load(name,root=HERE):return json.loads((root/name).read_text())
def identity(b):
 if isinstance(b,str):b=b.encode("utf-8")
 return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def req(v,msg):
 if not v:errors.append(msg)
 return bool(v)
def git(*args):return subprocess.check_output(["git","-C",str(REPO),*args])
def blob(ref,path):return git("show",f"{ref}:{path}")
subject=load("INITIAL-ABSENCE-AND-SUBJECT-READBACK.json")
receipt=load("SURVIVING-FILINGS-REFERENCES-AND-ARCHIVE-READBACK.json")
records=receipt["records"]
tree_receipt=load("ARCHIVE-TREE-AND-SOURCE-REFERENCE-READBACK.json")
pages=[load(f"CENSUS-PAGE-{n}.json") for n in range(1,5)]
rows=[r for page in pages for r in page]
by_number={r["number"]:r for r in rows}
metadata=load("CENSUS-RECEIVING-METADATA.json")
out={"schema":"independent-spr-post-deletion-receiving.v1","reviewer":"/root/filing_review","scope":"Actual tracker deletion, complete physical identity census, unchanged surviving filings and maintained archive/reference receiving only. No source, GitHub or lifecycle mutation and no repeated science/qualification.","source_commit":SOURCE,"source_tree":TREE,"archive_commit":ARCHIVE,"evidence_commit":CUSTODY,"observed_windows":{"absence":subject["observed_end"],"census":[p["observed_start"]+" / "+p["observed_end"] for p in metadata["pages"]],"filings_and_archives":receipt["observed_end"],"archive_tree_and_source":tree_receipt["observed_end"]}}
deleted=subject["deleted308"]
out["deletion"]={"error_response":deleted,"explicit_http_410_deleted":req(deleted.get("error_data",{}).get("status")=="410" and deleted.get("error_data",{}).get("message")=="This issue was deleted","308 not explicitly deleted"),"same_connection_successful_reads":["PR333","PR340","main"],"absent_from_complete_census":req(308 not in by_number,"308 remains in census"),"deletion_timestamp":"Not inferred; only owner report plus actual independent observation cutoff supplied."}
out["census"]={"pages":[len(p) for p in pages],"records":len(rows),"unique_record_numbers":len(by_number),"issues":sum("pull_request" not in r for r in rows),"pull_requests":sum("pull_request" in r for r in rows),"terminal_short_page":len(pages[-1])<100,"all_full_bodies_retained":True,"page_files":[{"name":f"CENSUS-PAGE-{n}.json",**identity((HERE/f"CENSUS-PAGE-{n}.json").read_bytes())} for n in range(1,5)]}
req(len(rows)==len(by_number),"duplicate census records")
req(all(len(p)==100 for p in pages[:-1]) and len(pages[-1])<100,"census pagination incomplete")
normalized=[]
pr_titles=[]
for r in rows:
 m=re.match(r"^(R-[0-9A-Fa-f]{4})\b",r["title"])
 if not m:continue
 v={"identifier":m.group(1).upper(),"ordinal":int(m.group(1)[2:],16),"issue_or_pr":r["number"],"state":r["state"],"state_reason":r.get("state_reason"),"title":r["title"]}
 (pr_titles if "pull_request" in r else normalized).append(v)
reg=json.loads(blob(SOURCE,"docs/maintenance/rlgwo-registry/CURRENT.json"))
expected={r["identifier"]:r["issue"] for r in reg["records"]}
actual={r["identifier"]:r["issue_or_pr"] for r in normalized}
missing=sorted(set(expected)-set(actual));extra=sorted(set(actual)-set(expected))
mismatch=[{"identifier":k,"expected":expected[k],"actual":actual[k]} for k in expected.keys()&actual.keys() if expected[k]!=actual[k]]
ids={r["ordinal"] for r in normalized}
out["numbering"]={"standalone_normalized_issues":len(normalized),"distinct_identifiers":len(actual),"distinct_ordinals":len(ids),"sole_physical_R002D":[r["issue_or_pr"] for r in normalized if r["identifier"]=="R-002D"],"complete_registry_mapping_exact":req(len(normalized)==len(actual)==len(expected)==70 and not missing and not extra and not mismatch,"registry/physical identity mismatch"),"high_water_ordinal":max(ids),"high_water_identifier":f"R-{max(ids):04X}","gaps":[f"R-{n:04X}" for n in range(1,max(ids)+1) if n not in ids],"next_unreserved_candidate":f"R-{max(ids)+1:04X}","PR_title_hits_excluded":pr_titles,"records":normalized,"missing":missing,"extra":extra,"mismatches":mismatch}
req(out["numbering"]["sole_physical_R002D"]==[336],"R002D not sole336")
req(out["numbering"]["gaps"]==["R-003E","R-0042"] and out["numbering"]["next_unreserved_candidate"]=="R-0049","gap/next identity changed")
old=load("fresh-four-filings-and-original-readback.json",PRIOR)["sources"]
pre=load("F06-FILINGS-CONSERVATION-AND-EXTERNAL-READBACK.json",PRIOR)["sources"]
out["proper_filings"]=[]
for n in [336,337,338,339]:
 now=by_number[n];old_body=old[f"issue-{n}"]["issue"]["body"]
 oldcomments={c["id"]:c for c in old[f"comments-{n}"]}
 current=records[f"comments-{n}"]["data"];comment_by_id={c["id"]:c for c in current}
 item={"issue":n,"url":now["html_url"],"state":now["state"],"state_reason":now.get("state_reason"),"updated_at":now["updated_at"],**identity(now["body"]),"full_previously_reviewed_body_exact":req(now["body"]==old_body if n==336 else now["body"].endswith(old_body),"governing body changed "+str(n)),"current_comment_count":len(current),"prior_comments":[]}
 for id,c in oldcomments.items():
  got=comment_by_id.get(id)
  item["prior_comments"].append({"id":id,**(identity(got["body"]) if got else {}),"unchanged":req(got is not None and got["body"]==c["body"] and got["html_url"]==c["url"],"binding comment changed "+str(id))})
 item["additional_comment_ids"]=sorted(set(comment_by_id)-set(oldcomments))
 if n==336:req(now["state"]=="closed" and now.get("state_reason")=="completed","336 not completed")
 else:req(now["state"]=="open" and now["title"].startswith({337:"R-0046",338:"R-0047",339:"R-0048"}[n]),"SPR identity/state changed "+str(n))
 out["proper_filings"].append(item)
retiring=re.compile(r"(?:https?://[^\s<>()]*issues/308\b|/issues/308\b)",re.I)
out["current_body_retiring_url_hits"]=[{"number":r["number"],"matches":retiring.findall(r.get("body") or "")} for r in rows if retiring.search(r.get("body") or "")]
req(not out["current_body_retiring_url_hits"],"retiring URL in surviving current body")
out["literal_308_body_contexts"]=[{"number":r["number"],"lines":[l for l in (r.get("body") or "").splitlines() if "#308" in l]} for r in rows if "#308" in (r.get("body") or "")]
out["current_comment_retiring_url_hits"]=[]
for n in [336,337,338,339]:
 for c in records[f"comments-{n}"]["data"]:
  if retiring.search(c["body"]):out["current_comment_retiring_url_hits"].append({"issue":n,"comment":c["id"]})
req(not out["current_comment_retiring_url_hits"],"retiring URL in proper filing comment")
out["maintained_external_postimages"]=[]
for id in [7438108755,7438109031,7438120390,7438120792,7432674593,7308348011]:
 c=records[f"external-{id}"]["data"];p=pre[f"external-{id}"]
 out["maintained_external_postimages"].append({"id":id,"url":c["html_url"],**identity(c["body"]),"exact_prior_postimage":req(c["body"]==p["body"],"external postimage changed "+str(id)),"no_retiring_URL":req(not retiring.search(c["body"]),"external retiring URL "+str(id))})
out["pr330_current_body"]={**identity(by_number[330]["body"]),"exact_prior_postimage":req(by_number[330]["body"]==pre["pr330"]["body"],"PR330 postimage changed")}
out["current_pr_subjects"]=[]
for n,head in [(333,"99658af477e2e17206f9fa044edaa20f4aa21a3b"),(340,SOURCE)]:
 v=subject[f"pr{n}"]
 out["current_pr_subjects"].append({"number":n,"head":v["head_sha"],"base":v["base_sha"],"state":v["state"],"draft":v["draft"],"merged":v["merged"],"current_body":identity(v["body"]),"exact_received_head":req(v["head_sha"]==head and v["base_sha"]==MAIN,"PR head/base changed "+str(n))})
out["main_unchanged"]=req(json.loads(subject["main"]["content"])["object"]["sha"]==MAIN,"main changed")
paths={
 "current-map":(SOURCE,"docs/reviews/spr-filing-correction-20261205/CURRENT-ROUTES.md"),
 "relocation-manifest":(ARCHIVE,"docs/reviews/spr-filing-correction-20261205/RELOCATION-MANIFEST.json"),
 "original-issue":(ARCHIVE,"docs/reviews/spr-filing-correction-20261205/SPR-L3/historical-308/issue-body-before-correction.md"),
 "original-availability":(ARCHIVE,"docs/reviews/spr-filing-correction-20261205/SPR-L1/historical-308/comment-7421841887.md"),
 "ssd-specification":(ARCHIVE,"docs/reviews/ssd-r002d-refiling-20261205/ORIGINAL-SPECIFICATION.md.json")
}
out["surviving_public_archive_and_map"]=[]
for key,(ref,path) in paths.items():
 v=records[key]["data"];b=v.encode("utf-8")
 out["surviving_public_archive_and_map"].append({"kind":key,"url":records[key]["url"],**identity(b),"exact_pinned_git":req(b==blob(ref,path),"public archive/map changed "+key)})
v=records["final-report-manifest"]["data"].encode()
out["published_pre_deletion_receiving_manifest"]={**identity(v),"exact_reviewed_manifest":req(v==(PRIOR/"FINAL-ASSET-MANIFEST.json").read_bytes(),"custody manifest changed"),"evidence_commit":CUSTODY}
tree=json.loads(tree_receipt["records"]["archive-tree"]["content"])
req(tree.get("truncated") is False,"archive tree truncated")
entries={r["path"]:r for r in tree["tree"]}
out["all_27_archived_comment_objects"]=[]
for r in load("INITIAL-INDEPENDENT-CHECKS.json",PRIOR)["source_records"]:
 path=r["destination_path"];v=entries.get(path);expected_blob=git("rev-parse",f"{ARCHIVE}:{path}").decode().strip()
 out["all_27_archived_comment_objects"].append({"id":r["comment_id"],"path":path,"expected_git_blob":expected_blob,"public_object_exact":req(v is not None and v.get("type")=="blob" and v["sha"]==expected_blob and v["size"]==len(blob(ARCHIVE,path)),"archive object unavailable/changed "+path)})
maptext=records["current-map"]["data"]
mapids=[int(x) for x in re.findall(r"^\| `(\d+)` \|",maptext,re.M)]
out["map_27_exact"]=req(len(mapids)==27 and set(mapids)=={x["id"] for x in out["all_27_archived_comment_objects"]},"map original population changed")
out["public_source_routes"]=[]
for key,path in [("portal","docs/portal/pages/research-lineage-system-identification.html"),("sources","docs/research/genealogy/current-programme/v1/families/spr/current/SOURCES.md")]:
 v=tree_receipt["records"][key]["content"];expected=f"https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/{ARCHIVE}/docs/reviews/spr-filing-correction-20261205/SPR-L1/historical-308/comment-7421841887.md"
 out["public_source_routes"].append({"path":path,**identity(v),"exact_f06_git":req(v.encode()==blob(SOURCE,path),"public source changed "+path),"surviving_availability_route":req(expected in v and not retiring.search(v),"source route failed "+path)})
stale=[]
for n in [333,337,338,339,340]:
 b=by_number[n]["body"]
 lines=[l for l in b.splitlines() if re.search(r"actual deletion (?:is unobserved|has not been observed)|deletion effect has not been observed|actual absence and physical identity uniqueness remain unobserved",l,re.I)]
 if lines:stale.append({"carrier":f"{'PR' if 'pull_request' in by_number[n] else 'issue'}{n}","preimage":identity(b),"lines":lines})
c=next(c for c in records["comments-339"]["data"] if c["id"]==7442275159)
lines=[l for l in c["body"].splitlines() if "Actual deletion has not been observed" in l]
if lines:stale.append({"carrier":"issue339/comment7442275159","preimage":identity(c["body"]),"lines":lines})
out["current_status_refresh_required"]=stale
out["frozen_registry_pre_effect_annotation"]={"observed_at":reg["observed_at"],"publication_status":reg["publication_status"],"pending_owner_deletions":reg["pending_owner_deletions"],"disposition":"Retain immutable f06 snapshot as its prior occurrence; supersede pending308 statement through the dated post-deletion reconciliation. Current allocation mappings are correct; no new allocation or semantic identity repair follows."}
out["errors"]=errors
out["actual_deletion_identity_content_and_reference_verdict"]="PASS" if not errors else "NEEDS_REVISION"
out["current_mutable_lifecycle_summary_verdict"]="NEEDS_REVISION: refresh the six current summaries with actual post-deletion receiving" if stale else "PASS"
out["reserved_and_excluded"]=["No SPR acceptance, integration authorization or closure","PR333 is observed open/draft/unmerged; requested superseded retirement is not performed by this reviewer","Run47548464672 failure and portal source repair are handled in the separate qualification lane; no run polling or product/science rerun here"]
(HERE/"POST-DELETION-CHECKS.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({"verdict":out["actual_deletion_identity_content_and_reference_verdict"],"errors":errors,"census":{k:v for k,v in out["census"].items() if k!="page_files"},"normalized_issues":len(normalized),"status_refresh_count":len(stale),"checks":identity((HERE/"POST-DELETION-CHECKS.json").read_bytes())},indent=2))
if errors:raise SystemExit(1)

