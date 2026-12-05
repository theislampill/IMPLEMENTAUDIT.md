#!/usr/bin/env python3
"""Final actual presentation/retirement receiving. No source or external mutation."""
from pathlib import Path
import json,hashlib,subprocess,re
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PROPOSAL=BASE/"proposed-refresh"
READY=PROPOSAL/"deferred/ready-final"
REPO=Path("/tmp/spr-successor-20261205/IMPLEMENTAUDIT.md")
CANDIDATE="14e0a2ee387a482684011c270d3fbd62d2a24536"
TREE="10add80dd026b95bb15c5c4931fca5d66cb3c10c"
PARENT="f06af074163b33ac5364de6e07f87b6e91266240"
FROZEN="99658af477e2e17206f9fa044edaa20f4aa21a3b"
MAIN="0fd508bff44abfcbf1056b5bb717192c32768ece"
errors=[]
def req(v,msg):
 if not v:errors.append(msg)
 return bool(v)
def ident(b):
 if isinstance(b,str):b=b.encode()
 return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def read(path):return json.loads(path.read_text())
def git(*a):return subprocess.check_output(["git","-C",str(REPO),*a])
live=read(HERE/"FINAL-CURRENT-LIVE-READBACK.json")
ref=read(HERE/"PR333-HEAD-REF-READBACK.json")
ops=read(READY/"FINAL-PRESENTATION-OPERATIONS.json")
out={"schema":"spr.final-current-filing-receiving.v1","scope":"Actual final current presentations, superseded-PR retirement, proper issue states and exact unchanged source/registry. No repeated census, scientific review or workflow polling.","reviewer":"/root/filing_review","authorship_boundary":"This lane proposed the current summary wording at root request. This receipt independently reads actual publication/lifecycle effects and byte identities; it is not a separate nonauthor review of its own proposed wording. Original nonauthor conservation and substantive reviews retain their original scopes.","received_by":live["received_by"],"frozen_branch_ref_received_by":ref["received_by"],"subject":{"candidate":CANDIDATE,"tree":TREE,"parent":PARENT,"main":MAIN,"frozen_implementation":FROZEN}}
actuals={333:live["pr333"],340:live["pr340"],7442275159:live["handback"]}
out["final_three_postimages"]=[]
for r in ops["records"]:
 key=r.get("comment_id",r["number"]);a=actuals[key];b=a["body"].encode();expected=Path(r["mutation_fields"]["body_file"]).read_bytes()
 out["final_three_postimages"].append({"carrier":r["carrier"],"number":r["number"],"comment_id":r.get("comment_id"),"url":a.get("html_url",a.get("url")),**ident(b),"exact_complete_expected_postimage":req(b==expected and ident(b)==r["expected_postimage"],"final presentation mismatch "+str(key)),"no_retiring_issue_url":req("issues/308" not in a["body"],"retiring dependency "+str(key)),"no_unresolved_binding":req(not re.search(r"\{\{[A-Z0-9_]+\}\}",a["body"]),"unresolved binding "+str(key))})
p=live["pr333"];branch=ref["actual_ref"]
out["pr333_retirement"]={"state":p["state"],"draft":p["draft"],"merged":p["merged"],"closed_at":p["closed_at"],"head_ref":p["head"],"head_sha":p["head_sha"],"base_sha":p["base_sha"],"actual_ref":branch["ref"],"actual_ref_sha":branch["object"]["sha"],"actual_closed_without_merge":req(p["state"]=="closed" and not p["merged"] and p["closed_at"]=="2026-12-05T19:40:09Z","PR333 retirement state mismatch"),"head_frozen":req(p["head_sha"]==FROZEN and p["base_sha"]==MAIN,"PR333 head/base changed"),"head_branch_retained":req(branch["ref"]=="refs/heads/"+p["head"] and branch["object"]["sha"]==FROZEN and branch["object"]["type"]=="commit","frozen branch not retained"),"frozen_tree":git("rev-parse",FROZEN+"^{tree}").decode().strip()}
req(out["pr333_retirement"]["frozen_tree"]=="89b757ad045f5bd5c52c9b388f786b5fd4460ce2","frozen tree changed")
p=live["pr340"];c=live["commit"]
out["candidate"]={"state":p["state"],"draft":p["draft"],"merged":p["merged"],"head":p["head_sha"],"base":p["base_sha"],"public_commit":c["sha"],"public_tree":c["tree"]["sha"],"parents":[x["sha"] for x in c["parents"]],"actual_expected_candidate":req(p["state"]=="open" and p["draft"] and not p["merged"] and p["head_sha"]==CANDIDATE and p["base_sha"]==MAIN and c["sha"]==CANDIDATE and c["tree"]["sha"]==TREE and [x["sha"] for x in c["parents"]]==[PARENT],"candidate publication changed")}
out["main_unchanged"]=req(live["main"]["object"]["sha"]==MAIN,"main changed")
registry=live["registry"]["content"].encode();bound=(PROPOSAL/"bound/CURRENT.json").read_bytes()
out["registry_publication"]={**ident(registry),"exact_bound_metadata":req(registry==bound==git("show",CANDIDATE+":docs/maintenance/rlgwo-registry/CURRENT.json"),"published registry changed")}
reg=json.loads(registry);oldreg=json.loads(git("show",PARENT+":docs/maintenance/rlgwo-registry/CURRENT.json"))
keys=["identifier","ordinal","issue","url","title"]
mapping=lambda d:[{k:r[k] for k in keys} for r in d["records"]]
out["registry_mapping"]={"count":len(reg["records"]),"all70_tuples_unchanged":req(mapping(reg)==mapping(oldreg) and len(reg["records"])==70,"allocation mapping changed"),"gaps":reg["unallocated_gaps"],"high_water":reg["high_water"],"next_unreserved_candidate":reg["next_unreserved_candidate"],"pending_deletions":reg["pending_owner_deletions"],"completed_deletions":reg["completed_owner_deletions"]}
for k in ["schema","canonical_namespace_owner","current_issue_count","high_water","next_unreserved_candidate","unallocated_gaps"]:req(reg[k]==oldreg[k],"registry invariant changed "+k)
req(reg["pending_owner_deletions"]==[] and reg["completed_owner_deletions"][0]["http_status"]==410,"current deletion metadata stale")
out["proper_filings"]=[]
record_by_issue={r["issue"]:r for r in reg["records"]}
first=read(Path("/tmp/spr-successor-20261205/reviews/filing/fresh-four-filings-and-original-readback.json"))["sources"]
for n in [336,337,338,339]:
 a=live[f"issue{n}"];b=a["body"].encode();before=first[f"issue-{n}"]["issue"]["body"]
 state_ok=a["state"]==("closed" if n==336 else "open") and (a.get("state_reason")=="completed" if n==336 else a.get("state_reason") is None)
 body_ok=a["body"]==before if n==336 else a["body"].endswith(before)
 out["proper_filings"].append({"issue":n,"state":a["state"],"state_reason":a.get("state_reason"),"updated_at":a["updated_at"],**ident(b),"correct_reserved_state":req(state_ok,"proper state mismatch "+str(n)),"complete_governing_body_preserved":req(body_ok,"proper governing body changed "+str(n)),"actual_body_hash_matches_current_registry":req(ident(b)["sha256"]==record_by_issue[n]["body_sha256"],"current registry/body mismatch "+str(n))})
 if n in [337,338,339]:
  intended=(PROPOSAL/f"bound/issue-{n}.body.md").read_bytes()
  req(b==intended,"earlier proper summary changed "+str(n))
ns="skills/implementaudit/references/identity-namespaces.json"
nb=git("show",PARENT+":"+ns);na=git("show",CANDIDATE+":"+ns)
out["namespace"]={"before":ident(nb),"after":ident(na),"unchanged":req(nb==na,"namespace changed")}
changed=git("diff","--name-only",PARENT,CANDIDATE).decode().splitlines()
out["candidate_changed_paths_over_failed_f06"]=changed
req(set(changed)=={"docs/maintenance/R0035-PORTABLE-VERIFIER.md","docs/maintenance/rlgwo-registry/CURRENT.json","scripts/portal-event-capture.py","tests/work-graph-verifier-cases.py"},"unexpected source delta")
out["local_source"]={"observed":live["local"],"head":git("rev-parse","HEAD").decode().strip(),"tree":git("rev-parse","HEAD^{tree}").decode().strip(),"status_porcelain":git("status","--porcelain").decode()}
req(out["local_source"]["head"]==CANDIDATE and out["local_source"]["tree"]==TREE and out["local_source"]["status_porcelain"]=="","local candidate changed/dirty")
paths=set()
for a in [live["pr333"],live["pr340"],live["handback"]]:
 paths.update(re.findall(r"https://github\.com/theislampill/IMPLEMENTAUDIT\.md/blob/"+CANDIDATE+r"/([^\s)]+)",a["body"]))
out["new_candidate_link_targets"]=[]
for path in sorted(paths):
 target=path.split("#",1)[0];data=git("show",CANDIDATE+":"+target)
 out["new_candidate_link_targets"].append({"path":target,**ident(data),"exists_at_exact_published_tree":True})
out["six_stale_current_summary_findings"]=[{"carrier":n,"disposition":"RESOLVED / PASS"} for n in ["PR333 body","PR340 body","issue337 current prefix","issue338 current prefix","issue339 current prefix","issue339/comment7442275159"]]
out["reused_census_boundary"]={"actual_deletion_observed_at":"2026-12-05T18:31:47Z","explicit_response":"HTTP410 This issue was deleted","full_census_received_window":"2026-12-05T18:32:13Z through18:32:15Z","records":338,"issues":172,"pull_requests":166,"standalone_normalized_R_issues":70,"scope":"Prior complete census retained unchanged and reused. This final focused receiving does not claim another complete census at its later cutoff."}
out["canonical_boundary"]={"run_id":47559874588,"attempt":1,"head":CANDIDATE,"observed_status":"in_progress","observation_time":"2026-12-05T19:32:52Z","judgment":"NONVERDICT for terminal qualification; retained first-run receipt reused. No workflow polling or terminal PASS inferred."}
out["authority_boundary"]="Only the owner-directed superseded PR333 was observed closed without merge. SSD336's prior completed scope remains. All3 SPR issues remain open; acceptance, integration and proper-issue closures remain owner-reserved."
out["errors"]=errors
out["final_filing_and_current_tracker_verdict"]="PASS — all six stale current-summary findings resolved; actual deletion, custody, numbering and surviving references remain supported; no further filing/registry correction required." if not errors else "NEEDS_REVISION"
(HERE/"FINAL-CURRENT-CHECKS.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({"verdict":out["final_filing_and_current_tracker_verdict"],"errors":errors,"three_postimages":out["final_three_postimages"],"retirement":out["pr333_retirement"],"checks":ident((HERE/"FINAL-CURRENT-CHECKS.json").read_bytes())},indent=2))
if errors:raise SystemExit(1)

