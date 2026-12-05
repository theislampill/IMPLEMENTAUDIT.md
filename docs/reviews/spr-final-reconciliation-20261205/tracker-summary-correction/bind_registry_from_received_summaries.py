#!/usr/bin/env python3
"""Bind proposed documentary registry only after exact independently received summary postimages."""
from pathlib import Path
import json,hashlib,subprocess,difflib,datetime
HERE=Path(__file__).resolve().parent
BOUND=HERE/"bound"
REPO=Path("/tmp/spr-successor-20261205/IMPLEMENTAUDIT.md")
REF="f06af074163b33ac5364de6e07f87b6e91266240"
TARGET="docs/maintenance/rlgwo-registry/CURRENT.json"
def identity(b):
 if isinstance(b,str):b=b.encode()
 return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
proposal=json.loads((BOUND/"SUMMARY-REPLACEMENTS-BOUND.json").read_text())
live=json.loads((BOUND/"ISSUE-SUMMARY-LIVE-READBACK.json").read_text())
bykey={(x["carrier"],x["number"],x.get("comment_id")):x for x in live["records"]}
checks=[]
hashes={}
for r in proposal["records"]:
 if r["carrier"]!="issue":continue
 key=(r["carrier"],r["number"],r.get("comment_id"))
 got=bykey[key]
 expected=Path(r["postimage_file"]).read_bytes()
 actual=got["body"].encode("utf-8")
 assert actual==expected,(key,"actual live body differs from concrete proposed postimage")
 assert identity(actual)==r["expected_postimage"]
 checks.append({"carrier":r["carrier"],"number":r["number"],"comment_id":r.get("comment_id"),"url":got["url"],"updated_at":got.get("updated_at"),**identity(actual),"complete_body_exact":True})
 if r["carrier"]=="issue":hashes[r["number"]]=identity(actual)["sha256"]
timestamp=live["received_by"]
if timestamp.endswith(" UTC"):timestamp=datetime.datetime.strptime(timestamp,"%Y-%m-%d %H:%M:%S UTC").isoformat()+"Z"
assert datetime.datetime.fromisoformat(timestamp.replace("Z","+00:00")).utcoffset()==datetime.timedelta(0)
text=(BOUND/"CURRENT.json.awaiting-readback.template").read_text().replace("{{CURRENT_SUMMARY_READBACK_AT_UTC}}",timestamp)
for n in [337,338,339]:text=text.replace("{{ISSUE_"+str(n)+"_BODY_SHA256}}",hashes[n])
assert "{{" not in text
data=json.loads(text)
oldbytes=subprocess.check_output(["git","-C",str(REPO),"show",f"{REF}:{TARGET}"])
old=json.loads(oldbytes)
keyfields=["identifier","ordinal","issue","url","title"]
oldtuples=[{k:r[k] for k in keyfields} for r in old["records"]]
newtuples=[{k:r[k] for k in keyfields} for r in data["records"]]
assert oldtuples==newtuples and len(newtuples)==70
nonmetadata=lambda r:{k:v for k,v in r.items() if k not in ["state_at_receiving","body_sha256"]}
assert [nonmetadata(r) for r in old["records"]]==[nonmetadata(r) for r in data["records"]]
for k in ["schema","canonical_namespace_owner","current_issue_count","high_water","next_unreserved_candidate","unallocated_gaps","title_convention"]:assert old[k]==data[k],k
history=data["historical_receivings"][0]
for k in ["observed_at","source_census","publication_status","title_receiving","subsequent_verified_physical_filings","pending_owner_deletions"]:assert history[k]==old[k],k
assert data["pending_owner_deletions"]==[] and data["completed_owner_deletions"][0]["http_status"]==410
assert data["completed_owner_deletions"][0]["deletion_event_timestamp"] is None
changed=[]
for a,b in zip(old["records"],data["records"]):
 fields={k:{"before":a.get(k),"after":b.get(k)} for k in set(a)|set(b) if a.get(k)!=b.get(k)}
 if fields:changed.append({"identifier":a["identifier"],"issue":a["issue"],"fields":fields})
assert len(changed)==7
namespacepath="skills/implementaudit/references/identity-namespaces.json"
before_namespace=subprocess.check_output(["git","-C",str(REPO),"show",f"{REF}:{namespacepath}"])
current_namespace=(REPO/namespacepath).read_bytes()
assert before_namespace==current_namespace
out={"schema":"spr.current-tracker-metadata-bound-receiving.v1","scope":"Exact actual postimage receiving and documentary metadata conservation. This lane authored proposed wording; independent source review is a separate judgment.","source_preimage_commit":REF,"source_preimage":identity(oldbytes),"actual_summary_receiving_at":timestamp,"summary_postimages":checks,"namespace_path":namespacepath,"namespace_before":identity(before_namespace),"namespace_after":identity(current_namespace),"namespace_unchanged":True,"all70_identifier_ordinal_carrier_url_title_tuples_exact":True,"all_record_fields_except_receiving_state_and_body_hash_exact":True,"population_highwater_gaps_next_exact":True,"historical_receiving_fields_exact":True,"current_completed_deletion_http410":True,"actual_deletion_event_time_not_inferred":True,"seven_record_metadata_changes":changed,"new_registry":identity(text),"errors":[]}
(BOUND/"CURRENT.json").write_text(text)
(BOUND/"CURRENT.json.patch").write_text("".join(difflib.unified_diff(oldbytes.decode().splitlines(True),text.splitlines(True),fromfile="a/"+TARGET,tofile="b/"+TARGET)))
(BOUND/"BOUND-METADATA-CHECKS.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({"registry":identity(text),"checks":identity((BOUND/"BOUND-METADATA-CHECKS.json").read_bytes()),"timestamp":timestamp,"three_exact_actual_issue_postimages":True,"other_three_current_carriers":"Deferred for concrete successor/run and PR333 retirement","errors":[]},indent=2))

