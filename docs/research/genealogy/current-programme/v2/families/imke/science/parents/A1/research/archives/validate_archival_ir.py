# SCIENTIFIC READING VIEW — prepared 7 December 2026.
# Restore the complete logical tree before executing this instrument.
# The body differs only by the declared extra final LF bytes; no instrument was run.
# Exact bytes: validate_archival_ir.py.gz; descriptor: validate_archival_ir.py.storage.json
# Restoration guide: ../../../../SCIENTIFIC_DATA.md
# SCIENTIFIC_BODY_BEGIN_d25f69c97ee4a26e
#!/usr/bin/env python3
"""Validate authored AR/IR directional census; requires sibling retrieval/integration data."""
import copy
import hashlib
import json
from pathlib import Path
BASE = Path(__file__).resolve().parent
ROOT = BASE.parent.parent
CROSS = BASE.parent / "integration" / "AR-IR-CROSS-BLOCKS.json"
AR = BASE / "PROPERTY-REGISTER.json"
IR = BASE.parent / "retrieval" / "properties.json"

def validate(x, expected):
    errors, seen, counts = [], [], {}
    for block in x["blocks"]:
        cells = {(s,t) for s in block["source_ids"] for t in block["target_ids"]}
        members = [(m["source_id"],m["target_id"]) for m in block["member_specific_interfaces"]]
        if len(members) != len(set(members)) or set(members) != cells:
            errors.append(block["id"] + ": member/Cartesian mismatch")
        if any(m["status"] != block["status"] or not m["contract"] for m in block["member_specific_interfaces"]):
            errors.append(block["id"] + ": status/contract mismatch")
        seen.extend(cells)
        counts[block["status"]] = counts.get(block["status"],0) + len(cells)
    if set(seen) != expected: errors.append("population mismatch")
    if len(seen) != len(set(seen)): errors.append("duplicate directed slot")
    c = x["census"]
    if c["directed_slots"] != len(expected) or c["covered_directed_slots"] != len(seen):
        errors.append("reported census mismatch")
    for field,status in [
        ("material","MATERIAL_RELATION"),
        ("no_material_within_declared_scope","NO_MATERIAL_RELATION_WITHIN_DECLARED_SCOPE"),
        ("unresolved_after_examination","UNRESOLVED_AFTER_EXAMINATION"),
        ("not_yet_examined","NOT_YET_EXAMINED"),
    ]:
        if c[field] != counts.get(status,0): errors.append("reported status count mismatch: " + field)
    return errors, counts

def main():
    x = json.loads(CROSS.read_text())
    ar = json.loads(AR.read_text())["properties"]
    ir = json.loads(IR.read_text())
    expected = {(a["id"],i["id"]) for a in ar for i in ir} | {(i["id"],a["id"]) for a in ar for i in ir}
    errors, counts = validate(x,expected)
    controls = []
    for label, mutator in [
        ("removed_block",lambda y:y["blocks"].pop()),
        ("duplicated_block",lambda y:y["blocks"].append(copy.deepcopy(y["blocks"][0]))),
        ("removed_member_interface",lambda y:y["blocks"][0]["member_specific_interfaces"].pop()),
        ("false_reported_material_count",lambda y:y["census"].__setitem__("material",y["census"]["material"]+1)),
    ]:
        changed = copy.deepcopy(x); mutator(changed)
        failures,_ = validate(changed,expected)
        controls.append({"mutation":label,"detected":bool(failures),"errors":failures[:2]})
    hashes = []
    for source in x["input_subjects"]:
        actual = hashlib.sha256((ROOT/source["path"]).read_bytes()).hexdigest()
        hashes.append({"path":source["path"],"matches_received_subject":actual == source["sha256"]})
    result = {
        "scope":"AR/IR directional census and exact member contracts; structural only",
        "errors":errors,"counts":counts,"corrupted_copy_controls":controls,
        "input_subject_checks":hashes,
        "result":"PASS" if not errors and all(c["detected"] for c in controls) and all(s["matches_received_subject"] for s in hashes) else "FAIL",
        "independent_scientific_review":False
    }
    (BASE/"CROSS-VALIDATION.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())

# SCIENTIFIC_BODY_END_d25f69c97ee4a26e
