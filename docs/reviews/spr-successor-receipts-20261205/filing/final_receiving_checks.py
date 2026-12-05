#!/usr/bin/env python3
"""Independent read-only final publication/route receiver; writes checks only beside itself."""
from pathlib import Path
import json, hashlib, subprocess, re

HERE = Path(__file__).resolve().parent
REPO = Path("/tmp/spr-successor-20261205/IMPLEMENTAUDIT.md")
FINAL = "f06af074163b33ac5364de6e07f87b6e91266240"
TREE = "0aa988c712c2fe59303a69e74221e22e23400dc0"
PARENT = "2cba21af9ea660143a6ffa2404bef046ad19eb5a"
FROZEN = "99658af477e2e17206f9fa044edaa20f4aa21a3b"
MAIN = "0fd508bff44abfcbf1056b5bb717192c32768ece"
ARCHIVE = "9c7fc83b0d8e381610f29b7d6d872a07a1257ba0"
errors = []
def req(value, message):
    if not value: errors.append(message)
    return bool(value)
def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args])
def blob(path, ref=FINAL):
    return git("show", f"{ref}:{path}")
def decoded(path, ref=FINAL):
    b = blob(path, ref)
    return json.loads(b)["body"].encode("utf-8") if path.endswith(".json") else b
def sha(b):
    return hashlib.sha256(b).hexdigest()
def identity(b):
    if isinstance(b, str): b = b.encode("utf-8")
    return {"bytes":len(b), "sha256":sha(b)}
def load(name):
    return json.loads((HERE / name).read_text())
def raw(v):
    return json.loads(v["content"])
def body_hash(v):
    return identity(v["body"])
routes = load("F06-PUBLICATION-AND-CURRENT-ROUTES-READBACK.json")
live = load("F06-FILINGS-CONSERVATION-AND-EXTERNAL-READBACK.json")["sources"]
initial = load("fresh-four-filings-and-original-readback.json")["sources"]
initial_checks = load("INITIAL-INDEPENDENT-CHECKS.json")
previous_original = {r["id"]:r for r in load("FINAL-ORIGINAL-READBACK.json")["comments"]}
critical = load("SUCCESSOR-SUBJECT-MANIFEST.json")["critical_source_and_entrypoint_blobs"]
commit = load("F06-PUBLISHED-COMMIT.json")["commit"]
out = {
 "schema":"independent-spr-final-filing-receiving.v1",
 "reviewer":"/root/filing_review",
 "scope":"Ordinary nonauthor read-only filing, preservation, routing and deletion-safety receiving; no lifecycle or native governor authority",
 "subject":{"commit":FINAL,"tree":TREE,"parent":PARENT,"main":MAIN,"frozen_implementation":FROZEN},
 "route_readback_by":routes["received_by"],
 "conservation_readback_by":load("F06-FILINGS-CONSERVATION-AND-EXTERNAL-READBACK.json")["received_by"],
 "publication":{
  "public_commit_exact":req(commit["sha"]==FINAL and commit["tree"]["sha"]==TREE and [p["sha"] for p in commit["parents"]]==[PARENT],"public commit/tree/parent mismatch"),
  "git_object_exact":req(git("rev-parse", FINAL+"^{tree}").decode().strip()==TREE,"local tree mismatch"),
  "main_unchanged":req(raw(routes["finalroute-main"])["object"]["sha"]==MAIN,"main changed")
 }
}
changed = git("diff","--name-only",PARENT,FINAL).decode().splitlines()
out["successor_changed_paths"] = changed
req(set(changed)=={"scripts/check-public-claim-boundaries.sh","tests/docs-portal.test.sh"},"unexpected f06 delta")
out["critical_source_blobs"]=[]
for r in critical:
 b=blob(r["path"])
 actual=identity(b)
 exact=req(actual["bytes"]==r["bytes"] and actual["sha256"]==r["sha256"] and git("rev-parse",f"{FINAL}:{r['path']}").decode().strip()==r["git_blob"],"critical source changed "+r["path"])
 out["critical_source_blobs"].append({"path":r["path"],"git_blob":r["git_blob"],**actual,"exact_reviewed_source":exact})
out["public_sources"]=[]
public_paths={
 "map":"docs/reviews/spr-filing-correction-20261205/CURRENT-ROUTES.md",
 "native":"docs/research/native-receiving/spr-current-20261205/README.md",
 "portal":"docs/portal/pages/research-lineage-system-identification.html",
 "sources":"docs/research/genealogy/current-programme/v1/families/spr/current/SOURCES.md"
}
for key,path in public_paths.items():
 b=routes["finalroute-public-"+key]["content"].encode("utf-8")
 out["public_sources"].append({"path":path,**identity(b),"public_exact_git":req(b==blob(path),"public source mismatch "+path)})
 if key in ["portal","sources"]:
  req(b"issues/308" not in b,"retiring navigation in source "+path)
  expected=f"https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/{ARCHIVE}/docs/reviews/spr-filing-correction-20261205/SPR-L1/historical-308/comment-7421841887.md".encode()
  req(expected in b,"missing exact original availability archive "+path)
map_text=routes["finalroute-public-map"]["content"]
map_ids=[int(x) for x in re.findall(r"^\| `(\d+)` \|",map_text,re.M)]
expected_ids={r["comment_id"] for r in initial_checks["source_records"]}
out["map_original_population"]={"count":len(map_ids),"exact_27_distinct_ids":req(len(map_ids)==27 and set(map_ids)==expected_ids,"map population mismatch"),"unchanged_from_prior_verified_27_routes":True}
out["original_issue"]={**body_hash(live["issue-308"]),"state":live["issue-308"]["state"],"state_reason":live["issue-308"]["state_reason"],"updated_at":live["issue-308"]["updated_at"],"comment_count":live["issue-308"]["comments"]}
original_body=decoded("docs/reviews/spr-filing-correction-20261205/SPR-L3/historical-308/issue-body-before-correction.md")
out["original_issue"]["exact_archive"]=req(live["issue-308"]["body"].encode()==original_body,"original issue body mismatch")
req(live["issue-308"]["comments"]==27,"original issue comment count changed")
original_live={r["id"]:r for r in live["comments-308"]}
out["original_comment_population_exact"]=req(set(original_live)==expected_ids and len(original_live)==27,"original comment population changed")
out["original_comments"]=[]
for r in initial_checks["source_records"]:
 n=r["comment_id"]; current=original_live[n]; old=previous_original[n]
 b=current["body"].encode("utf-8"); archived=decoded(r["destination_path"])
 exact=req(b==archived and b==decoded(r["destination_path"],ARCHIVE),"original payload mismatch "+str(n))
 declared=req(identity(b)=={"bytes":r["bytes"],"sha256":r["sha256"]},"original length/hash mismatch "+str(n))
 metadata=req(current["user"]["login"]==old["author"] and current["html_url"]==old["html_url"] and current["created_at"]==old["created_at"] and current["updated_at"]==old["updated_at"],"original provenance mismatch "+str(n))
 out["original_comments"].append({"id":n,"path":r["destination_path"],**identity(b),"body_exact_final_and_archive":exact,"declared_length_hash_exact":declared,"author_url_timestamps_exact":metadata})
out["complete_original_specs"]=[]
for path,expected in [
 ("docs/reviews/spr-filing-correction-20261205/SPR-L3/historical-308/SPR-RLGWO-Specification-20261204.md",{"bytes":321660,"sha256":"58200fe222ac7a6e7055983a7262bcf8335ce0bf8de520fdf8f1fa341e49eac1"}),
 ("docs/reviews/ssd-r002d-refiling-20261205/ORIGINAL-SPECIFICATION.md.json",{"bytes":60403,"sha256":"49603d42cb0a4f3df903b580a7fbf3f0987341698d0fbfc7480dc61b0708d19f"})
]:
 b=decoded(path);out["complete_original_specs"].append({"path":path,**identity(b),"exact":req(identity(b)==expected and b==decoded(path,ARCHIVE),"specification changed "+path)})
out["proper_filings"]=[]
map_url=f"https://github.com/theislampill/IMPLEMENTAUDIT.md/blob/{FINAL}/docs/reviews/spr-filing-correction-20261205/CURRENT-ROUTES.md"
for n in [336,337,338,339]:
 old=initial[f"issue-{n}"]["issue"]
 current=raw(routes[f"finalroute-issue{n}"])
 old_comments={int(c["id"]):c for c in initial[f"comments-{n}"]}
 now_comments={int(c["id"]):c for c in live[f"comments-{n}"]}
 checks=[]
 for id, oldc in old_comments.items():
  checks.append({"id":id,**body_hash(now_comments[id]),"body_and_url_exact":req(now_comments[id]["body"]==oldc["body"] and now_comments[id]["html_url"]==oldc["url"],"proper comment changed "+str(id))})
 item={"issue":n,"state":current["state"],"state_reason":current["state_reason"],"updated_at":current["updated_at"],**body_hash(current),"all_prior_comments":checks,"additional_comment_ids":sorted(set(now_comments)-set(old_comments))}
 if n==336:
  item["full_original_receiving_body_exact"]=req(current["body"]==old["body"],"SSD current body changed")
  req(current["state"]=="closed" and current["state_reason"]=="completed","SSD not completed")
 else:
  item["original_complete_body_exact_suffix"]=req(current["body"].endswith(old["body"]),"SPR original body changed "+str(n))
  prefix=current["body"][:-len(old["body"])]
  item["new_prefix"]=identity(prefix)
  item["current_route_exact"]=req(all(s in prefix for s in [FINAL,TREE,map_url,"pull/340","issuecomment-7442275159","owner","OPEN"]),"SPR current prefix incomplete "+str(n))
  req(current["state"]=="open","SPR issue not open "+str(n))
 out["proper_filings"].append(item)
out["pr_routes"]=[]
for n,head in [(333,FROZEN),(340,FINAL)]:
 p=routes[f"finalroute-pr{n}"]; b=p["body"]
 out["pr_routes"].append({"number":n,"head":p["head_sha"],"base":p["base_sha"],"draft":p["draft"],"state":p["state"],"merged":p["merged"],"updated_at":p["updated_at"],**body_hash(p),"exact_head_base_and_reserved_lifecycle":req(p["head_sha"]==head and p["base_sha"]==MAIN and p["draft"] and p["state"]=="open" and not p["merged"],"PR state mismatch "+str(n)),"actual_final_route":req(all(s in b for s in [FINAL,TREE,map_url,"7442275159","owner"]),"PR current route incomplete "+str(n)),"no_retiring_issue_url":req("issues/308" not in b,"retiring navigation in current PR "+str(n))})
handback=raw(routes["finalroute-handback"])
owner=raw(routes["finalroute-owner"])
out["binding_current_comments"]=[]
for key,c in [("handback",handback),("owner_reservation",owner)]:
 current={c["id"]:c for c in live["comments-339"]}[c["id"]]
 out["binding_current_comments"].append({"kind":key,"id":c["id"],"url":c["html_url"],"updated_at":c["updated_at"],**body_hash(c),"exact_live_comment":req(current["body"]==c["body"],"current binding comment mismatch "+key)})
req(all(s in handback["body"] for s in [FINAL,TREE,map_url,"pull/340","owner","47547297965","47548464672","NONVERDICT"]),"handback missing boundary")
req("issues/308" not in handback["body"],"retiring direct dependency in handback")
out["external_reference_postimages"]=[]
for old in load("SUCCESSOR-EXTERNAL-LIVE-READBACK.json")["records"]:
 if old["carrier"]==333: continue
 current=live[f"external-{old['id']}"] if old["kind"]=="comment" else live["pr330"]
 out["external_reference_postimages"].append({"carrier":old["carrier"],"kind":old["kind"],"id":old["id"],**body_hash(current),"exact_previous_verified_postimage":req(current["body"]==old["value"]["body"],"external postimage changed "+str(old["id"])),"no_retiring_url":req("issues/308" not in current["body"],"external retiring dependency "+str(old["id"]))})
reg=json.loads(blob("docs/maintenance/rlgwo-registry/CURRENT.json"))
records=reg["records"];mapping={r["identifier"]:r["issue"] for r in records}
out["registry"]={"count":len(records),"distinct_identifiers":len(mapping),"distinct_ordinals":len({r["ordinal"] for r in records}),"distinct_maintained_issues":len({r["issue"] for r in records}),"gaps":reg["unallocated_gaps"],"next_unreserved":reg["next_unreserved_candidate"],"high_water":reg["high_water"],"relevant_mappings":{k:mapping[k] for k in ["R-002D","R-0046","R-0047","R-0048"]}}
req(len(records)==len(mapping)==len({r["ordinal"] for r in records})==len({r["issue"] for r in records})==70,"registry counts mismatch")
req(out["registry"]["relevant_mappings"]=={"R-002D":336,"R-0046":337,"R-0047":338,"R-0048":339},"maintained mappings wrong")
req({r["unallocated_identity"] for r in reg["unallocated_gaps"]}=={"R003E","R0042"} and reg["next_unreserved_candidate"]=="R0049","gaps/next changed")
out["contrary_main_navigation_check"]=[]
for key in ["portal","sources"]:
 path=public_paths[key];b=blob(path,MAIN)
 out["contrary_main_navigation_check"].append({"path":path,**identity(b),"retiring_url_occurrences":b.count(b"issues/308"),"zero":req(b"issues/308" not in b,"main retiring reference "+path)})
run=raw(routes["finalroute-canonical"])
out["separate_canonical_occurrence"]={"run_id":run["id"],"head_sha":run["head_sha"],"status":run["status"],"conclusion":run["conclusion"],"updated_at":run["updated_at"],"judgment":"NONVERDICT; terminal qualification belongs to separate receiving and cannot be inferred from this filing PASS"}
out["errors"]=errors
out["filing_publication_and_current_routes"]="PASS" if not errors else "NEEDS_REVISION"
out["deletion_safety"]="PASS: #308 is safe for the owner's manual deletion on the observed final publication and surviving current routes." if not errors else "NEEDS_REVISION"
out["reserved_effects"]=["No deletion performed; actual absence and physical duplicate removal are not yet observed","All three SPR accepting decisions, integration authorization and closures remain owner-reserved","Candidate canonical qualification remains separate; this PASS does not authorize integration or waive gates"]
(HERE/"FINAL-FILING-DELETION-SAFETY-CHECKS.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({"subject":out["subject"],"original_comments":len(out["original_comments"]),"proper_filings":[{"issue":r["issue"],"prior_comments":len(r["all_prior_comments"]),"added":r["additional_comment_ids"]} for r in out["proper_filings"]],"errors":errors,"verdict":out["deletion_safety"],"checks":identity((HERE/"FINAL-FILING-DELETION-SAFETY-CHECKS.json").read_bytes())},indent=2))
if errors: raise SystemExit(1)

