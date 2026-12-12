#!/usr/bin/env python3
"""Bounded, read-only author check of public identity and navigation repairs.

No scientific suite, solver, reproduction script, network, or independent review
is invoked. All evidence is local bytes and already supplied structured values.
The default root supports copying this script to the public packet root.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

V2_SUBJECT = "IMKE-A2-AUTHOR-20261206-v2"
V2_CORE_SHA = "57afab7ae35d3f3ed38a74e8e2e7cc69ca41fb885a6d24f1a39d2ebc38bd5812"
V2_CORE_BYTES = 42049
ACCESS = "ACCESS-LIMITS.md#prior-subject-and-review-evidence"
ROUTES = ["EDITION-STATUS.json", "PUBLIC-MANIFEST.json", "data/three-delivery-handback.json",
          "REVIEW-STATUS.md", "data/convergence-dispositions.json", ACCESS]
CURRENT = {
    "data/composition-model.json": [("metadata", "identity", "locator")],
    "data/documentation-dispositions.json": [("metadata", "final_identity_locator")],
    "data/engineering-intake.json": [("metadata", "final_identity", "locator"),
                                    ("metadata", "underlying_routes", "freeze")],
    "data/novelty-ledger.json": [("metadata", "identity", "locator")],
    "data/three-delivery-handback.json": [("identity",)],
}
HISTORICAL = {
    ("metadata", "identity_source"): ("FREEZE.json", None, "PRIVATE"),
    ("metadata", "core_digest_source"): ("FREEZE.json", "/core_manifest_sha256", "PRIVATE"),
    ("metadata", "public_digest_source"): ("FREEZE.json", "/public_edition/manifest_sha256", "PRIVATE"),
    ("root_binding", "core_identity"): ("FREEZE.json", None, "PRIVATE"),
    ("root_binding", "public_identity"): ("FREEZE.json", "/public_edition", "PRIVATE"),
    ("root_binding", "checks"): ("validation/", None, "PRIVATE"),
    ("root_binding", "preservation"): ("reviews/PRESERVATION-RECEIPT.json", None, "PRIVATE"),
    ("root_binding", "received_D"): ("reviews/D-RECEIVING.json", None, "PRIVATE"),
    ("root_binding", "review_archive"): ("inputs/IMKE-D-Review-Evidence-20261206.zip", None, "PRIVATE"),
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def get(value, parts, default=None):
    try:
        for key in parts:
            value = value[int(key)] if isinstance(value, list) else value[key]
        return value
    except (KeyError, IndexError, TypeError, ValueError):
        return default


def ptr(parts):
    return "/" + "/".join(str(x).replace("~", "~0").replace("/", "~1") for x in parts)


def walk(value, parts=()):
    yield parts, value
    if isinstance(value, dict):
        for key, item in value.items():
            yield from walk(item, parts + (key,))
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from walk(item, parts + (i,))


def nonlocal_private(obj):
    return (isinstance(obj, dict) and obj.get("local_member") is False
            and obj.get("availability") == "WITHHELD_FROM_THIS_PUBLIC_EDITION"
            and obj.get("public_access_note") == ACCESS)


def historical_ok(obj, member, pointer, visibility="PRIVATE"):
    return (isinstance(obj, dict)
            and obj.get("reference_type") == "HISTORICAL_" + visibility + "_MEMBER"
            and obj.get("subject_id") == V2_SUBJECT
            and obj.get("member") == member
            and obj.get("json_pointer") == pointer
            and obj.get("local_member") is False
            and obj.get("availability") == ("WITHHELD_FROM_THIS_PUBLIC_EDITION" if visibility == "PRIVATE" else "NOT_INCLUDED_IN_THIS_PUBLIC_EDITION")
            and obj.get("public_access_note") == ACCESS)


class Audit:
    def __init__(self, root, author_root=None):
        self.root = root.resolve()
        self.author_root = author_root.resolve() if author_root else None
        self.checks = []
        self.receipts = {}
        self.cache = {}

    def check(self, ident, ok, evidence, details=None):
        item = {"id": ident, "status": "PASS" if ok else "FAIL", "evidence": evidence}
        if details is not None:
            item["details"] = details
        self.checks.append(item)

    def read(self, member, author=False):
        prefix = "author:" if author else "public:"
        key = prefix + member
        if key in self.cache:
            return self.cache[key]
        base = self.author_root if author else self.root
        path = (base / member).resolve() if base else None
        if path is None or not path.is_relative_to(base) or not path.is_file():
            self.check("member_present:" + key, False, member, "Required local member missing or outside packet")
            return None
        raw = path.read_bytes()
        self.cache[key] = raw
        self.receipts[key] = {"member": member, "scope": "author" if author else "public", "bytes": len(raw), "sha256": sha(raw)}
        return raw

    def json(self, member, author=False):
        raw = self.read(member, author)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (ValueError, UnicodeDecodeError) as exc:
            self.check("json_parse:" + member, False, member, str(exc))
            return None

    def text(self, member):
        raw = self.read(member)
        return raw.decode("utf-8") if raw is not None else ""

    def run(self):
        status = self.json("EDITION-STATUS.json") or {}
        manifest = self.json("PUBLIC-MANIFEST.json") or {}
        records = manifest.get("files", [])
        listed = {r.get("path"): r for r in records if isinstance(r, dict)}
        self.check("current_manifest_subject", bool(status.get("edition_id")) and manifest.get("edition_id") == status.get("edition_id"),
                   ["EDITION-STATUS.json#/edition_id", "PUBLIC-MANIFEST.json#/edition_id"])
        self.check("manifest_unique_members", len(listed) == len(records) and None not in listed,
                   "PUBLIC-MANIFEST.json#/files")
        integrity = []
        for member, entry in sorted(listed.items(), key=lambda x: str(x[0])):
            if not isinstance(member, str):
                continue
            raw = self.read(member)
            if raw is None or len(raw) != entry.get("bytes") or sha(raw) != entry.get("sha256"):
                integrity.append(member)
        self.check("listed_member_byte_identities", not integrity, "PUBLIC-MANIFEST.json#/files", {"mismatches": integrity, "checked_count": len(listed)})
        actual = {str(p.relative_to(self.root)) for p in self.root.rglob("*") if p.is_file() and p.name != "PUBLIC-MANIFEST.json"}
        self.check("exact_public_inventory", actual == set(listed), "PUBLIC-MANIFEST.json#/files",
                   {"unlisted": sorted(actual-set(listed)), "listed_but_absent": sorted(set(listed)-actual)})

        # Current public paths are resolved against THIS packet and its inventory.
        unresolved_routes = []
        for route in ROUTES:
            member, _, anchor = route.partition("#")
            ok = (member == "PUBLIC-MANIFEST.json" or member in listed) and (self.root/member).is_file()
            if anchor:
                text = self.text(member)
                anchors = {re.sub(r"[^a-z0-9 _-]", "", m.lower()).replace(" ", "-")
                           for m in re.findall(r"^#{1,6}\s+(.+)$", text, flags=re.M)}
                ok = ok and (anchor in anchors or 'id="'+anchor+'"' in text)
            if not ok:
                unresolved_routes.append(route)
        self.check("current_public_navigation_targets", not unresolved_routes, ROUTES, unresolved_routes)

        docs = {}
        for member in sorted(set(CURRENT) | {"data/composite-receiving-diagnosis.json", "data/continuation-dispositions.json", "data/continuation-change-map.json", "data/convergence-dispositions.json"}):
            docs[member] = self.json(member) or {}
        locator_failures = []
        for member, paths in CURRENT.items():
            for path in paths:
                if get(docs[member], path) != "EDITION-STATUS.json":
                    locator_failures.append(member + "#" + ptr(path))
        self.check("allowlisted_current_status_locators", not locator_failures, list(CURRENT), locator_failures)
        identity_bindings = [
            ("data/composition-model.json", ("metadata", "identity", "subject_id")),
            ("data/documentation-dispositions.json", ("metadata", "subject_id")),
            ("data/engineering-intake.json", ("metadata", "final_identity", "subject_id")),
            ("data/three-delivery-handback.json", ("subject_id",)),
        ]
        identity_failures = [m+"#"+ptr(p) for m,p in identity_bindings if get(docs[m],p) != status.get("author_subject_id")]
        e = docs["data/engineering-intake.json"]
        if get(e,("metadata","final_identity","edition_id")) != status.get("edition_id"):
            identity_failures.append("data/engineering-intake.json#/metadata/final_identity/edition_id")
        self.check("current_public_identity_bindings", bool(status.get("author_subject_id")) and not identity_failures,
                   ["EDITION-STATUS.json"]+[m+"#"+ptr(p) for m,p in identity_bindings], identity_failures)

        dia = docs["data/composite-receiving-diagnosis.json"]
        old = [x for x in dia.get("source_receipts", []) if x.get("sha256") == V2_CORE_SHA]
        old_ok = (len(old)==1 and old[0].get("path")=="CORE-MANIFEST.json" and old[0].get("bytes")==V2_CORE_BYTES
                  and old[0].get("subject_id")==V2_SUBJECT and old[0].get("reference_scope")=="HISTORICAL_PRIVATE"
                  and nonlocal_private(old[0]))
        self.check("historical_v2_core_receipt", old_ok, "data/composite-receiving-diagnosis.json#/source_receipts", old)
        hist = docs["data/continuation-dispositions.json"]
        self.check("historical_subject_not_rebased", get(hist,("metadata","subject_id"))==V2_SUBJECT and get(hist,("root_binding","subject_id"))==V2_SUBJECT,
                   "data/continuation-dispositions.json#/metadata/subject_id")
        historical_failures = [ptr(p) for p,(m,q,v) in HISTORICAL.items() if not historical_ok(get(hist,p),m,q,v)]
        work = next((x for x in hist.get("dispositions",[]) if x.get("work_id")=="A2-W05"),{})
        evidence = work.get("evidence",[])
        expected_work = [("FREEZE.json","PRIVATE"),("CORE-MANIFEST.json","PRIVATE"),("MANIFEST.json","PRIVATE"),("public-edition/PUBLIC-MANIFEST.json","PUBLIC")]
        for member, visibility in expected_work:
            if sum(historical_ok(x,member,None,visibility) for x in evidence)!=1:
                historical_failures.append("A2-W05/evidence/"+member)
        self.check("historical_nonlocal_member_and_field_references", not historical_failures,
                   "data/continuation-dispositions.json", historical_failures)
        navigation_failures = []
        for member in ("data/continuation-dispositions.json", "data/continuation-change-map.json"):
            nav=docs[member].get("current_public_navigation",{})
            for key, expected in (("edition_status", "EDITION-STATUS.json"), ("public_inventory", "PUBLIC-MANIFEST.json"),
                                  ("three_deliveries", "data/three-delivery-handback.json"), ("review_status", "REVIEW-STATUS.md"),
                                  ("finding_dispositions", "data/convergence-dispositions.json"), ("historical_access", ACCESS)):
                if nav.get(key)!=expected:
                    navigation_failures.append(member+"#/current_public_navigation/"+key)
        self.check("historical_and_current_navigation_separated", not navigation_failures,
                   ["data/continuation-dispositions.json", "data/continuation-change-map.json"], navigation_failures)

        # Check actual structured pointers, not prose quotations of old defects.
        pointer_failures=[]; digest_path_failures=[]; path_receipts=[]; private_digest_refs=[]
        pointer_count=0
        for member in sorted(x for x in listed if isinstance(x,str) and x.endswith(".json")):
            data=docs.get(member)
            if data is None:
                data=self.json(member)
            if data is None:
                continue
            for path,value in walk(data):
                if isinstance(value,dict) and value.get("sha256")==V2_CORE_SHA and isinstance(value.get("path"),str):
                    path_receipts.append(member+"#"+ptr(path))
                    if value["path"].rsplit("/",1)[-1]!="CORE-MANIFEST.json" or value.get("bytes")!=V2_CORE_BYTES:
                        digest_path_failures.append(member+"#"+ptr(path))
                if isinstance(value,dict) and isinstance(value.get("sha256"),str) and not member.startswith("experiments/"):
                    for field in ("path","relative_path","member","file","judgment"):
                        source=value.get(field)
                        if isinstance(source,str) and re.match(r"(?:reviews/|inputs/IMKE-|history/)",source):
                            private_digest_refs.append(member+"#"+ptr(path+(field,)))
                            if not nonlocal_private(value):
                                digest_path_failures.append(member+"#"+ptr(path+(field,)))
                        if isinstance(source,str) and source.startswith("ACCESS-LIMITS.md"):
                            digest_path_failures.append(member+"#"+ptr(path+(field,)))
                if isinstance(value,str):
                    for match in re.finditer(r"EDITION-STATUS\.json(?::([A-Za-z_][A-Za-z0-9_.]*)|#(/[A-Za-z0-9_~./-]+))",value):
                        pointer_count+=1
                        parts=match.group(1).split(".") if match.group(1) else [x.replace("~1","/").replace("~0","~") for x in match.group(2).lstrip("/").split("/")]
                        missing=object()
                        if get(status,parts,missing) is missing:
                            pointer_failures.append({"source":member+"#"+ptr(path),"locator":match.group(0)})
        self.check("no_hash_bound_referent_relabelling", not digest_path_failures and len(path_receipts)>=1,
                   {"old_core_path_receipts":path_receipts,"withheld_private_digest_refs":private_digest_refs}, digest_path_failures)
        self.check("actual_current_status_fields_resolve", not pointer_failures,
                   "All structured public JSON field locators into EDITION-STATUS.json", {"field_locator_count":pointer_count,"unresolved":pointer_failures})

        r14=self.text("reports/14-Continuation-Dispositions.md")
        r15=self.text("reports/15-Final-Scientific-Convergence.md")
        body=self.text("A2-Public-Scientific-Edition.md")
        chapter_members=sorted(m for m in listed if isinstance(m,str) and m.startswith("reports/") and m.endswith(".md"))
        chapter_failures=[]
        for member in chapter_members:
            chapter=self.text(member).strip()
            if not chapter or body.count(chapter)!=1:
                chapter_failures.append(member)
        self.check("corrected_chapters_in_compiled_body", bool(chapter_members) and not chapter_failures,
                   ["A2-Public-Scientific-Edition.md"]+chapter_members,
                   {"checked_chapter_count":len(chapter_members),"mismatches":chapter_failures})
        paragraph=next((p for p in r15.split("\n\n") if V2_CORE_SHA in p and "whose" in p),"")
        receipt_text_ok=(V2_SUBJECT in paragraph and "`CORE-MANIFEST.json`" in paragraph and "PUBLIC-MANIFEST.json" not in paragraph
                         and V2_CORE_SHA in paragraph and ("42,049" in paragraph or "42049" in paragraph)
                         and "historical private" in paragraph.lower() and "withheld" in paragraph.lower())
        self.check("historical_v2_core_prose_identity", receipt_text_ok,
                   ["reports/15-Final-Scientific-Convergence.md","A2-Public-Scientific-Edition.md"],paragraph)
        delivery=[p for p in r14.split("\n\n") if "Current" in p and "delivery status" in p]
        self.check("delivery_navigation_resolves_by_role", bool(delivery) and all("`data/three-delivery-handback.json`" in p and "THREE-DELIVERY-HANDBACK.md" not in p for p in delivery),
                   "reports/14-Continuation-Dispositions.md",delivery)
        findings=[p for p in r15.split("\n\n") if "gives finding-by-finding routes" in p]
        self.check("finding_navigation_resolves_by_role", bool(findings) and all("`data/convergence-dispositions.json` gives finding-by-finding routes" in p for p in findings),
                   "reports/15-Final-Scientific-Convergence.md",findings)

        # Optional private correspondence establishes author/public byte mapping;
        # public-only use reports this evidence as unavailable, never fabricated.
        if self.author_root is None:
            self.checks.append({"id":"private_correspondence","status":"UNAVAILABLE",
                                "evidence":"No --author-root supplied; private correspondence is withheld from the public packet.",
                                "effect":"Public local identity/navigation checks remain evaluable; private-to-public fidelity is not certified by this run."})
        else:
            corr=self.json("publication/PUBLIC-CORRESPONDENCE.json",True) or {}
            cfail=[]; mapped={}; experiment_changes=[]
            for r in corr.get("member_correspondence",[]):
                pm=r.get("private_member"); um=r.get("public_member")
                if not isinstance(pm,str) or not isinstance(um,str):
                    cfail.append("malformed correspondence row"); continue
                a=self.read(pm,True); b=self.read(um)
                if a is None or b is None or sha(a)!=r.get("private_sha256") or sha(b)!=r.get("public_sha256"):
                    cfail.append(um)
                mapped[um]=pm
                if pm.startswith("experiments/") and a!=b:
                    experiment_changes.append(pm)
            for r in corr.get("public_only_derived_members",[]):
                member=r.get("public_member")
                if not isinstance(member,str):
                    cfail.append("malformed derived member"); continue
                raw=self.read(member)
                if raw is None or sha(raw)!=r.get("public_sha256"):
                    cfail.append(member)
            manifest_raw=self.read("PUBLIC-MANIFEST.json")
            binding_ok=(corr.get("author_subject_id")==status.get("author_subject_id") and corr.get("edition_id")==status.get("edition_id")
                        and manifest_raw is not None and corr.get("public_manifest_sha256")==sha(manifest_raw))
            affected={"data/composite-receiving-diagnosis.json","data/continuation-dispositions.json","data/continuation-change-map.json",
                      "reports/14-Continuation-Dispositions.md","reports/15-Final-Scientific-Convergence.md"}
            self.check("private_public_correspondence_current_identity", binding_ok and not cfail and affected<=set(mapped),
                       "author:publication/PUBLIC-CORRESPONDENCE.json",{"mismatches":cfail,"missing_affected":sorted(affected-set(mapped))})
            self.check("copied_experimental_evidence_unchanged", not experiment_changes,
                       "author:publication/PUBLIC-CORRESPONDENCE.json#/member_correspondence",{"changed_members":experiment_changes,"compared_experiment_members":sum(p.startswith("experiments/") for p in mapped.values())})
        return {
            "schema":"A2-author-public-fidelity-check-1",
            "role":"BOUNDED_AUTHOR_CROSS_FILE_CHECK_NOT_INDEPENDENT_REVIEW",
            "status":"FAIL" if any(x["status"]=="FAIL" for x in self.checks) else "PASS",
            "subject":{"edition_id":status.get("edition_id"),"author_subject_id":status.get("author_subject_id")},
            "evidence_ceiling":"Read-only local byte, referent and navigation checks for the bounded v4 public-fidelity repair. No scientific suite, literature assessment, independent function, current native consumer assessment, publication or scientific qualification performed.",
            "checks":self.checks,
            "input_hashes":[self.receipts[k] for k in sorted(self.receipts)],
        }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument("--author-root",type=Path)
    args=parser.parse_args()
    result=Audit(args.root,args.author_root).run()
    print(json.dumps(result,indent=2,sort_keys=True,ensure_ascii=False))
    return 0 if result["status"]=="PASS" else 1


if __name__=="__main__":
    sys.exit(main())
