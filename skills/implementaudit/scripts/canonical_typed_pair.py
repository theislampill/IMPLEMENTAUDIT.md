#!/usr/bin/env python3
"""Pure typed-pair preparation for the claim-run typed publication owner.

Explicit structured facts in; exact frame, owner-map, WORK_GRAPH, native-view
and predicted v2 receipt bytes out. This module performs no I/O and owns no
ref, lock, file or currentness authority. claim-run supplies observed bytes
and ref values plus the already pinned projection and compiler modules, and
keeps every effect. Nothing is inferred from prose; absent groups refuse.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re

FACTS_SCHEMA = "implementaudit.typed-pair-facts.v1"
PROGRESS = "ordinary-progress"
CANDIDATE_SCHEMA = "implementaudit.typed-pair-candidate.v1"
INTENT_SCHEMA = "implementaudit.typed-pair-publication.v2"
LEGACY_INTENT_SCHEMA = "implementaudit.typed-pair-publication.v1"
OWNER_MAP_SCHEMA = "implementaudit.rotation-owner-map.v2"
BODY_SCHEMA = "implementaudit.canonical-pair.v2"
RECEIPT_V2 = "implementaudit.continuity-receipt.v2"
GUARD_SCHEMA = "implementaudit.native-guard-profile.v1"
BOUND_SCHEMA = "implementaudit.controller-initialization-bound.v1"
AUTHORITY = "NO_CURRENTNESS_AUTHORITY"
MAX_FACTS_BYTES = 1024 * 1024
MAX_FRAME_BYTES = 16 * 1024 * 1024
NATIVE_BOUNDARIES = frozenset({"host-reported-compaction", "new-session", "handoff-resume",
                               "manual-resume", "inferred-context-gap"})
NATIVE_STATUSES = frozenset({"open", "READY_TO_DISPATCH", "IN_PHASE", "PAUSED", "BLOCKED",
                             "INTERRUPTED", "DONE"})
STATE_GROUPS = ("instructions", "authorisations", "terminal", "andons", "original_reds", "non_verdicts",
                "evidence_ceilings", "steers", "rollback", "pending_boundaries", "continuation")
ROADMAP_GROUPS = ("obligations", "deferrals", "dependencies", "compensations", "planning")
DERIVED_GROUPS = {"STATE": ("identity", "runtime_artifacts", "native_guards", "native_episode"),
                  "ROADMAP": ("frontier", "native_guards")}
IDENTITY_FACTS = ("audit_object", "package", "pull_request", "release")
DERIVED_TOP = frozenset({"continuity", "transition", "frontier", "runtime_artifacts", "owner_map",
                         "archive_pointers", "artifact_refs", "receipt", "native_guards", "payload",
                         "bodies", "manifest"})
EVIDENCE_OWNERS = ("STATE.md", "ROADMAP.md", "R0033/continuity")
NATIVE_CHECKPOINT_NAMES = ("export", "capture", "facts", "W0", "K1", "K2", "K3")
NATIVE_OWNED_FILES = tuple("native-" + name.lower() + ".json" for name in NATIVE_CHECKPOINT_NAMES)
RESERVED_ARTIFACTS = ("receipt", "work_graph") + tuple("dg18-native-" + name.lower() for name in NATIVE_CHECKPOINT_NAMES)
OWNED_FILES = ("WORK_GRAPH.json", "owner-map.json", "ROADMAP.md", "STATE.md")
HINT_FILES = (".claimed", ".controller")
CONTROLLER_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,47}\Z")
OID_RE = re.compile(r"[0-9a-f]{40}\Z")
SHA_RE = re.compile(r"[0-9a-f]{64}\Z")
EPOCH_RE = re.compile(r"G(?!0000)[0-9A-F]{4}\Z")
DRIFT_CODES = frozenset({"HEAD_DRIFT", "CONTROLLER_DRIFT", "INVALIDATION_DRIFT", "TARGET_EPOCH_NOT_NEXT",
                         "PREDECESSOR_NOT_CURRENT_OR_NOT_STALE_BY_ONE_INVALIDATION", "NOT_ACTIVATED"})


class TypedPairRefusal(ValueError):
    """A complete typed candidate could not be established from explicit facts."""

    def __init__(self, code, detail=""):
        self.code = code
        super().__init__(code + (": " + detail if detail else ""))


def _refuse(code, detail=""):
    raise TypedPairRefusal(code, detail)


def _need(condition, code, detail=""):
    if not condition:
        _refuse(code, detail)


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def blob_oid(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def _clone(value):
    return copy.deepcopy(value)


def _canonical(chp, value):
    return chp._v2_canonical(value)


def next_epoch(epoch):
    _need(type(epoch) is str and EPOCH_RE.fullmatch(epoch) is not None, "FACTS_SCHEMA", "epoch grammar")
    number = int(epoch[1:], 16) + 1
    _need(number <= 0xFFFF, "TARGET_EPOCH_NOT_NEXT", "epoch namespace exhausted")
    return "G%04X" % number


def previous_epoch(epoch):
    _need(type(epoch) is str and EPOCH_RE.fullmatch(epoch) is not None, "FACTS_SCHEMA", "epoch grammar")
    number = int(epoch[1:], 16) - 1
    _need(number >= 1, "TARGET_EPOCH_NOT_NEXT", "UPDATE requires a receipted predecessor epoch")
    return "G%04X" % number


def receipt_ref(controller, epoch):
    return "refs/implementaudit/continuity-receipts/" + controller + "/" + epoch


# ---------------------------------------------------------------- facts input

def _keys(value, required, optional, label):
    _need(type(value) is dict, "FACTS_SCHEMA", label + " must be an object")
    missing = sorted(set(required) - set(value))
    _need(not missing, "FACTS_SCHEMA", label + " missing " + ",".join(missing))
    extra = sorted(set(value) - set(required) - set(optional))
    _need(not extra, "FACTS_SCHEMA", label + " has unknown fields " + ",".join(extra))
    return value


def _line(value, label):
    _need(type(value) is str and not any(c in value for c in "\r\n\0")
          and not any(0xD800 <= ord(c) <= 0xDFFF for c in value),
          "NATIVE_LINE_FORBIDDEN", label + " is not one exact LF-free line")
    _need(re.search(r"current\s+epoch\s*:", value, re.I) is None,
          "NATIVE_LINE_FORBIDDEN", label + " substitutes the live epoch")
    return value


def _edits(value, role):
    _need(type(value) is list, "FACTS_SCHEMA", role + " native_line_edits must be a list")
    seen = set()
    for edit in value:
        _need(type(edit) is dict and edit.get("op") in ("replace", "insert_after", "delete"),
              "FACTS_SCHEMA", role + " native line edit op")
        if edit["op"] == "delete":
            _keys(edit, ("op", "index", "expected_line"), (), role + " native line edit")
        else:
            _keys(edit, ("op", "index", "expected_line", "line"), (), role + " native line edit")
            _line(edit["line"], role + " native line edit")
        _need(type(edit["index"]) is int and edit["index"] >= 0, "FACTS_SCHEMA", role + " native line index")
        _need(type(edit["expected_line"]) is str, "FACTS_SCHEMA", role + " expected line")
        _need(edit["index"] not in seen, "NATIVE_LINE_EDIT_CONFLICT", role + " index " + str(edit["index"]))
        seen.add(edit["index"])
    return value


def parse_facts(raw, compiler):
    """Strict canonical facts; derived fields and absent groups refuse."""
    _need(type(raw) is bytes, "FACTS_SCHEMA", "facts must be bytes")
    _need(len(raw) <= MAX_FACTS_BYTES, "FACTS_TOO_LARGE")
    try:
        value = compiler.decode_strict_json_bytes(raw, "typed-pair facts")
        exact = compiler.canonical_json_v1(value)
    except compiler.WorkGraphError as exc:
        _refuse("FACTS_SCHEMA", str(exc))
    _need(raw in (exact, exact + b"\n"), "FACTS_SCHEMA", "facts are not canonical JSON bytes")
    _need(type(value) is dict and value.get("schema") == FACTS_SCHEMA, "FACTS_SCHEMA", "unknown facts schema")
    kind = value.get("kind")
    _need(kind in ("INITIAL", "UPDATE"), "FACTS_SCHEMA", "kind must be INITIAL or UPDATE")
    supplied = sorted(set(value) & DERIVED_TOP)
    _need(not supplied, "DERIVED_GROUP_SUPPLIED", ",".join(supplied))
    if kind == "INITIAL":
        required = ("schema", "controller", "kind", "expected", "pair_id", "identity", "groups",
                    "history", "work_graph", "evidence")
        _need("groups" in value, "GROUP_ABSENT", "groups")
        _need(value.get("work_graph") not in (None, "UNCHANGED"), "WORK_GRAPH_ABSENT")
        expected_keys = ("claim_id", "run_root_identity", "head", "tree", "controller_oid",
                         "activation_binding_oid", "invalidation_oid", "target_epoch", "boundary")
    else:
        _need("pair_id" not in value, "PAIR_ID_CHANGED", "UPDATE preserves the predecessor pair identity")
        required = ("schema", "controller", "kind", "expected", "changes", "work_graph", "evidence")
        _need("work_graph" in value, "WORK_GRAPH_ABSENT", "UPDATE states a graph or UNCHANGED explicitly")
        expected_keys = ("claim_id", "run_root_identity", "head", "tree", "controller_oid",
                         "predecessor_receipt", "invalidation_oid", "target_epoch", "boundary")
    if "protected_row_encoding" in value:
        _need(kind == "INITIAL", "PROTECTED_ROW_ENCODING_DOWNGRADE",
              "UPDATE inherits the verified predecessor row profile")
        _need(value["protected_row_encoding"] in ("columns-v1", "columns-v2"), "UNKNOWN_PROTECTED_ROW_ENCODING")
    _keys(value, required, ("native_line_edits", "native_episode", "protected_row_encoding"), "facts")
    if "native_episode" in value:
        _need(kind == "UPDATE" and value["native_episode"] == "DERIVE", "DERIVED_GROUP_SUPPLIED",
              "native_episode accepts only UPDATE intent DERIVE")
    _need(type(value["controller"]) is str and CONTROLLER_RE.fullmatch(value["controller"]) is not None,
          "FACTS_SCHEMA", "controller identity")
    expected = _keys(value["expected"], expected_keys, (), "expected")
    for key in ("claim_id", "run_root_identity", "boundary"):
        _need(type(expected[key]) is str and expected[key], "FACTS_SCHEMA", "expected " + key)
    for key in ("head", "tree", "controller_oid") + (("activation_binding_oid",) if kind == "INITIAL" else ()):
        _need(type(expected[key]) is str and OID_RE.fullmatch(expected[key]) is not None,
              "FACTS_SCHEMA", "expected " + key)
    _need(expected["invalidation_oid"] is None or (type(expected["invalidation_oid"]) is str
          and OID_RE.fullmatch(expected["invalidation_oid"]) is not None), "FACTS_SCHEMA", "expected invalidation")
    _need(type(expected["target_epoch"]) is str and EPOCH_RE.fullmatch(expected["target_epoch"]) is not None,
          "FACTS_SCHEMA", "expected target_epoch")
    if expected["boundary"] == PROGRESS:
        _need(kind == "UPDATE" and "native_episode" not in value and _has_progress_input(value),
              "PROGRESS_SCOPE", "requires explicit changes without a native episode")
    else:
        _need(expected["boundary"] in NATIVE_BOUNDARIES, "FACTS_SCHEMA", "expected boundary is not native")
    if kind == "INITIAL":
        _need(expected["target_epoch"] == "G0001", "TARGET_EPOCH_NOT_NEXT", "INITIAL publishes G0001")
        _need(type(value["pair_id"]) is str and value["pair_id"], "FACTS_SCHEMA", "pair_id")
        identity = value["identity"]
        _need(type(identity) is dict, "FACTS_SCHEMA", "identity must be an object")
        derived = sorted(set(identity) - set(IDENTITY_FACTS))
        _need(not derived, "DERIVED_GROUP_SUPPLIED", "identity." + ",".join(derived))
        _keys(identity, IDENTITY_FACTS, (), "identity")
        groups = value["groups"]
        _need(type(groups) is dict, "GROUP_ABSENT", "groups")
        _need(set(groups) <= {"STATE", "ROADMAP"}, "FACTS_SCHEMA", "groups role")
        for role, names in (("STATE", STATE_GROUPS), ("ROADMAP", ROADMAP_GROUPS)):
            _need(type(groups.get(role)) is dict, "GROUP_ABSENT", role)
            derived = sorted(set(groups[role]) & set(DERIVED_GROUPS[role]))
            _need(not derived, "DERIVED_GROUP_SUPPLIED", role + "." + ",".join(derived))
            absent = [name for name in names if groups[role].get(name) is None]
            _need(not absent, "GROUP_ABSENT", role + "." + (absent[0] if absent else ""))
            _need(set(groups[role]) == set(names), "FACTS_SCHEMA", role + " groups have unknown members")
        history = _keys(value["history"], ("STATE", "ROADMAP"), (), "history")
        for role in ("STATE", "ROADMAP"):
            _need(type(history[role]) is list, "GROUP_ABSENT", role + " history")
        _need(type(value["work_graph"]) is dict, "WORK_GRAPH_ABSENT")
        _need(type(value["evidence"]) is list, "FACTS_SCHEMA", "INITIAL evidence must be an explicit list")
        for row in value["evidence"]:
            _keys(row, ("artifact_id", "owner", "locator", "sha256"), (), "evidence")
            _need(row["artifact_id"] not in RESERVED_ARTIFACTS and row["locator"] not in NATIVE_OWNED_FILES,
                  "DERIVED_GROUP_SUPPLIED", row["artifact_id"])
    else:
        _need(type(expected["predecessor_receipt"]) is str and expected["predecessor_receipt"].count("@") == 1,
              "FACTS_SCHEMA", "expected predecessor_receipt")
        _need(type(value["changes"]) is list, "FACTS_SCHEMA", "changes must be an explicit list")
        _need(value["work_graph"] == "UNCHANGED" or type(value["work_graph"]) is dict,
              "FACTS_SCHEMA", "work_graph must be an object or UNCHANGED")
        _need(value["evidence"] == "UNCHANGED" or type(value["evidence"]) is list,
              "FACTS_SCHEMA", "evidence must be UNCHANGED or an explicit op list")
        for change in value["changes"]:
            _need(type(change) is dict and change.get("op") in ("replace", "append"), "FACTS_SCHEMA", "change op")
            optional = () if change["op"] == "replace" else ("expected_sha256",)
            required = ("op", "pointer", "value") + (("expected_sha256",) if change["op"] == "replace" else ())
            _keys(change, required, optional, "change")
            _need(type(change["pointer"]) is str and change["pointer"].startswith("/"), "FACTS_SCHEMA", "change pointer")
        if type(value["evidence"]) is list:
            for row in value["evidence"]:
                _need(type(row) is dict and row.get("op") in ("add", "replace"), "FACTS_SCHEMA", "evidence op")
                if row["op"] == "add":
                    _keys(row, ("op", "artifact_id", "owner", "locator", "sha256"), (), "evidence add")
                    _need(row["artifact_id"] not in RESERVED_ARTIFACTS and row["locator"] not in NATIVE_OWNED_FILES,
                  "DERIVED_GROUP_SUPPLIED", row["artifact_id"])
                else:
                    _keys(row, ("op", "artifact_id", "expected_sha256", "sha256"), (), "evidence replace")
                    _need(row["artifact_id"] not in RESERVED_ARTIFACTS, "DERIVED_GROUP_SUPPLIED", row["artifact_id"])
    edits = value.get("native_line_edits", {"STATE": [], "ROADMAP": []})
    _need(type(edits) is dict and set(edits) <= {"STATE", "ROADMAP"}, "FACTS_SCHEMA", "native_line_edits roles")
    for role, rows in edits.items():
        _edits(rows, role)
    return value


# ------------------------------------------------------- native guard profiles

def _q(text):
    return re.sub(r"^[ \t`]+|[ \t`]+$", "", text)


def native_lines(raw, label):
    """Exact native file lines minus live-epoch lines (RCP:330 grammar)."""
    _need(type(raw) is bytes and b"\r" not in raw and not raw.startswith(b"\xef\xbb\xbf"),
          "NATIVE_LINE_FORBIDDEN", label + " must be BOM-free LF UTF-8")
    try:
        text = raw.decode("utf-8", "strict")
    except UnicodeError:
        _refuse("NATIVE_LINE_FORBIDDEN", label + " is not UTF-8")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return [line for line in lines if re.match(r"^\s*Current epoch\s*:", line, re.I) is None]


def apply_line_edits(lines, edits, role):
    result = list(lines)
    for edit in sorted(edits, key=lambda row: row["index"], reverse=True):
        index = edit["index"]
        _need(index < len(lines) and lines[index] == edit["expected_line"],
              "NATIVE_LINE_EDIT_STALE", role + " line " + str(index))
        if edit["op"] == "replace":
            result[index] = edit["line"]
        elif edit["op"] == "insert_after":
            result.insert(index + 1, edit["line"])
        else:
            del result[index]
    return result


def _section_rows(lines, name):
    """RCP:339-353 Current phase section grammar: (section count, matching indexes)."""
    active, sections, found = False, 0, []
    for index, line in enumerate(lines):
        if line.startswith("## "):
            active = line[3:].strip().lower() == "current phase"
            sections += int(active)
            continue
        columns = line.split("|")
        if active and len(columns) >= 2 and not columns[0].strip():
            if columns[1].strip(" \t\r\n\v\f`") == name:
                found.append(index)
    return sections, found


def _global_rows(lines, name):
    return [index for index, line in enumerate(lines)
            if re.match(r"^\|\s*" + name + r"\s*\|", line, re.I) is not None]


def check_mirrors(lines, continuation):
    """CHP:406-410 plus RCP:337-361 pre-pointer mirrors, exactly."""
    for name, value in (("Status", continuation["status"]), ("Next action", continuation["next_action"]),
                        ("Phase", continuation["phase"])):
        exact = "| " + name + " | " + value + " |"
        rows = [lines[index] for index in _global_rows(lines, name)]
        _need(rows == [exact], "MIRROR_ROW_NOT_UNIQUE", name)
        sections, found = _section_rows(lines, name)
        _need(sections == 1, "MIRROR_ROW_NOT_UNIQUE", "one Current phase section required")
        _need([lines[index] for index in found] == [exact], "MIRROR_ROW_NOT_UNIQUE", name + " in Current phase")
        if name != "Phase":
            near = [line for line in lines if re.match(r"\s*\|\s*" + name.replace(" ", r"\s+") + r"\s*(?:\||:)",
                                                       line, re.I)]
            _need(near == [exact], "MIRROR_ROW_NOT_UNIQUE", name + " projection mirror")


def substitute_mirror(lines, name, old, new):
    rows = _global_rows(lines, name)
    _need(len(rows) == 1 and lines[rows[0]] == "| " + name + " | " + old + " |",
          "MIRROR_ROW_NOT_UNIQUE", name)
    result = list(lines)
    result[rows[0]] = "| " + name + " | " + new + " |"
    return result


def check_epoch_row(lines, epoch, boundary):
    rows = [line.split("|") for line in lines if line.startswith("|")]
    rows = [columns for columns in rows if len(columns) >= 3 and _q(columns[1]) == epoch]
    _need(len(rows) == 1, "EPOCH_ROW_REQUIRED", epoch + " rows=" + str(len(rows)))
    _need(_q(rows[0][2]) == boundary, "EPOCH_ROW_BOUNDARY_MISMATCH", epoch)


def check_native(state_raw):
    """Pre-activation mirror grammar check of an authored native STATE.md."""
    lines = native_lines(state_raw, "STATE.md")
    values = {}
    for name in ("Status", "Next action", "Phase"):
        rows = _global_rows(lines, name)
        _need(len(rows) == 1, "MIRROR_ROW_NOT_UNIQUE", name)
        match = re.fullmatch(r"\| " + name + r" \| (.+) \|", lines[rows[0]])
        _need(match is not None and match.group(1).strip() == match.group(1) and "|" not in match.group(1),
              "MIRROR_ROW_NOT_UNIQUE", name + " is not the exact mirror grammar")
        values[name] = match.group(1)
    continuation = {"status": values["Status"], "next_action": values["Next action"], "phase": values["Phase"]}
    check_mirrors(lines, continuation)
    return {"schema": "implementaudit.typed-pair-native-check.v1", "verdict": "MIRRORS_EXACT",
            "continuation": continuation}


def native_views(epoch, profiles):
    """RCP:282-284 pre-pointer native validation views."""
    return {"STATE": ("\n".join(["Current epoch: " + epoch] + profiles["STATE"]) + "\n").encode("utf-8"),
            "ROADMAP": ("\n".join(profiles["ROADMAP"]) + "\n").encode("utf-8")}


# ------------------------------------------------- rendering and owner rows

def render_frames(bodies, chp):
    action = bodies["STATE"]["payload"]["continuation"]["value"]["next_action"]
    identity = bodies["STATE"]["payload"]["identity"]["value"]
    present = {"protected_row_encoding" in bodies[role] for role in ("STATE", "ROADMAP")}
    if present != {False}:
        _need(present == {True}, "MIXED_PROTECTED_ROW_ENCODING")
        profiles = tuple(bodies[role]["protected_row_encoding"] for role in ("STATE", "ROADMAP"))
        _need(all(profile in ("columns-v1", "columns-v2") for profile in profiles),
              "UNKNOWN_PROTECTED_ROW_ENCODING")
        _need(profiles[0] == profiles[1], "MIXED_PROTECTED_ROW_ENCODING")
        _need(len({body["schema_version"] for body in bodies.values()}) == 1, "UNKNOWN_PAIR_SCHEMA",
              "mixed canonical-pair v2/v3 bodies refused")
        payload = {role: bodies[role]["payload"] for role in ("STATE", "ROADMAP")}
        try:
            chp._v2_payload_schema(payload)
            encoded = chp.encode_protected_rows_v1(payload)
        except chp.ProjectionV2Error as exc:
            _refuse("PARSE_REFUSED", str(exc))
        bodies = {role: dict(body, payload=encoded[role]) for role, body in bodies.items()}
    return {role: chp._v2_render(bodies[role], action, identity) for role in ("STATE", "ROADMAP")}


def build_owner_map(bodies, frames, artifacts, chp):
    rows = []
    for role in ("STATE", "ROADMAP"):
        for name, group in bodies[role]["payload"].items():
            for pointer, value in chp._v2_leaves(group, "/payload/" + chp._v2_pointer_escape(name)):
                rows.append({"field": "/" + role + pointer, "owner": group["owner"], "source_kind": "PAIR",
                             "source_id": role, "source_pointer": pointer, "source_sha256": sha256(frames[role]),
                             "value_sha256": sha256(chp._v2_canonical(value))})
        for ref in bodies[role]["artifact_refs"]:
            digest = sha256(artifacts[ref["artifact_id"]])
            rows.append({"field": "/artifacts/" + ref["artifact_id"], "owner": ref["owner"],
                         "source_kind": "ARTIFACT", "source_id": ref["artifact_id"], "source_pointer": "",
                         "source_sha256": digest, "value_sha256": digest})
    return sorted(rows, key=lambda row: row["field"])


def owner_map_bytes(rows, chp):
    return chp._v2_canonical({"schema": OWNER_MAP_SCHEMA, "owner_map": rows}) + b"\n"


def predict_receipt(identity, controller_oid, frames, continuity, action):
    """SH:308 v2 receipt bytes; every field is known before the receipt exists."""
    fields = [RECEIPT_V2, identity["controller_id"], controller_oid, identity["claim_id"], identity["candidate"],
              identity["tree"], sha256(frames["STATE"]), sha256(frames["ROADMAP"]),
              continuity["invalidation_oid"] or "none", continuity["boundary"], continuity["continuity_epoch"], action]
    _need(all(type(item) is str and item and not any(ord(c) < 32 or ord(c) == 127 for c in item)
              for item in fields), "NEXT_ACTION_UNREPRESENTABLE", "receipt wire field")
    return ("\t".join(fields) + "\n").encode("utf-8")


def awk_next_action(state_raw, epoch, boundary, head, tree):
    """Exact simulation of the SH:306/328 awk extraction (last match wins)."""
    ce, action, ok = None, None, False
    text = state_raw.decode("utf-8")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for line in lines:
        fields = re.split(r"(?<!\\)\|", line)
        column = lambda number: fields[number - 1] if len(fields) >= number else ""
        if line.startswith("Current epoch:"):
            ce = line
        if _q(column(2)) == "Next action":
            action = _q(column(3))
        if (_q(column(2)) == epoch and _q(column(3)) == boundary and _q(column(6)) == "yes"
                and head in column(5) and tree in column(5)):
            ok = True
    if (ce == "Current epoch: " + epoch and ok and action not in (None, "", "-")
            and action.lower() not in ("none", "pending")):
        return action
    return None


# ------------------------------------------------------------- work graph

def work_graph(value, compiler, *, raw=None):
    """Canonical serialization plus pinned-compiler validation; frontier derived."""
    try:
        if raw is None:
            raw = compiler.canonical_json_v1(value) + b"\n"
        projection = compiler.compile_frontier_projection(raw)
        graph = compiler.decode_strict_json_bytes(raw, "WORK_GRAPH.json")
    except compiler.WorkGraphError as exc:
        _refuse("WORK_GRAPH_INVALID", str(exc))
    ids = [cell["id"] for cell in graph["cells"]]
    blocked = sorted(projection["blocked_summary"])
    frontier = {"ACTIVE": list(projection["active"]), "READY": list(projection["ready"]), "BLOCKED": blocked}
    taken = set(frontier["ACTIVE"]) | set(frontier["READY"]) | set(blocked)
    frontier["DONE"] = sorted(set(ids) - taken)
    counts = projection["counts"]
    _need(all(len(frontier[state]) == counts[state] for state in ("DONE", "ACTIVE", "READY", "BLOCKED"))
          and sum(counts.values()) == projection["population"] == len(ids), "FRONTIER_MISMATCH")
    return raw, frontier, projection


# --------------------------------------------------------- JSON pointer ops

def _tokens(pointer):
    return [part.replace("~1", "/").replace("~0", "~") for part in pointer.split("/")[1:]]


def _resolve(document, tokens, pointer):
    parent, key, current = None, None, document
    for token in tokens:
        parent, key = current, token
        if type(current) is dict:
            _need(token in current, "CAS_LEAF_MISMATCH", pointer + " does not resolve")
            current = current[token]
        elif type(current) is list:
            _need(re.fullmatch(r"0|[1-9][0-9]*", token) is not None and int(token) < len(current),
                  "CAS_LEAF_MISMATCH", pointer + " does not resolve")
            key = int(token)
            current = current[key]
        else:
            _refuse("CAS_LEAF_MISMATCH", pointer + " does not resolve")
    return parent, key, current


def _change_scope(pointer):
    tokens = _tokens(pointer)
    _need(len(tokens) >= 2 and tokens[0] in ("STATE", "ROADMAP"), "FACTS_SCHEMA", pointer)
    role = tokens[0]
    if tokens[1] == "history":
        _need(len(tokens) == 2, "HISTORY_NOT_APPEND_ONLY", pointer)
        return role, "history", tokens
    _need(tokens[1] == "payload" and len(tokens) >= 4 and tokens[3] == "value", "FACTS_SCHEMA", pointer)
    group = tokens[2]
    if group == "identity":
        _need(len(tokens) == 5 and tokens[4] in IDENTITY_FACTS, "DERIVED_GROUP_SUPPLIED", pointer)
        return role, group, tokens
    _need(group not in DERIVED_GROUPS[role], "DERIVED_GROUP_SUPPLIED", pointer)
    _need(group in (STATE_GROUPS if role == "STATE" else ROADMAP_GROUPS), "FACTS_SCHEMA", pointer)
    return role, group, tokens


def apply_changes(bodies, changes, chp):
    changed = []
    for change in changes:
        role, group, tokens = _change_scope(change["pointer"])
        parent, key, current = _resolve(bodies[role], tokens[1:], change["pointer"])
        if group == "history":
            _need(change["op"] == "append" and "expected_sha256" not in change, "HISTORY_NOT_APPEND_ONLY",
                  change["pointer"])
        if "expected_sha256" in change or change["op"] == "replace":
            _need(change.get("expected_sha256") == sha256(_canonical(chp, current)), "CAS_LEAF_MISMATCH",
                  change["pointer"])
        if change["op"] == "replace":
            parent[key] = _clone(change["value"])
        else:
            _need(type(current) is list, "CAS_LEAF_MISMATCH", change["pointer"] + " is not a list")
            _need(group == "history" or "expected_sha256" in change, "CAS_LEAF_MISMATCH",
                  change["pointer"] + " append requires expected_sha256")
            current.append(_clone(change["value"]))
        changed.append(change["pointer"])
    return changed


# ---------------------------------------------------------------- builders

def _refs_for(controller, epoch, evidence):
    state = [{"artifact_id": "receipt", "owner": "claim-run.sh", "role": "CONTINUITY_RECEIPT",
              "locator": receipt_ref(controller, epoch), "object_format": "sha1"}]
    roadmap = [{"artifact_id": "work_graph", "owner": "WORK_GRAPH.json", "role": "WORK_GRAPH",
                "locator": "WORK_GRAPH.json", "object_format": "sha1"}]
    for row in sorted(evidence, key=lambda item: item["artifact_id"]):
        _need(row["owner"] in EVIDENCE_OWNERS, "FACTS_SCHEMA", "evidence owner")
        ref = {"artifact_id": row["artifact_id"], "owner": row["owner"], "role": "EVIDENCE",
               "locator": row["locator"], "object_format": "sha1"}
        (roadmap if row["owner"] == "ROADMAP.md" else state).append(ref)
    return {"STATE": state, "ROADMAP": roadmap}


def _continuity(controller, epoch, invalidation, predecessor_token, boundary):
    return {"projection_generation_id": epoch, "continuity_epoch": epoch,
            "invalidation_oid": invalidation, "predecessor_receipt_ref_oid": predecessor_token,
            "expected_receipt_ref": receipt_ref(controller, epoch),
            "expected_receipt_schema": RECEIPT_V2, "boundary": boundary, "reconciled": True}


def _check_files(files, allowed, declared, label):
    """Every current run file is in its allowed set; undeclared files refuse."""
    for path, raw in sorted(files.items()):
        if path in HINT_FILES:
            continue  # claim custody hints: discover/claim-run already bind them
        if path in allowed:
            _need(sha256(raw) in allowed[path], "FOREIGN_RUN_FILE", label + " " + path)
        elif path in declared:
            _need(sha256(raw) in declared[path], "FOREIGN_RUN_FILE", label + " " + path)
        else:
            _need(not path.endswith(".md"), "UNDECLARED_MARKDOWN", path)
            _refuse("FOREIGN_RUN_FILE", "undeclared " + path)
    for path in sorted(declared):
        _need(path in files, "FOREIGN_RUN_FILE", "declared run file absent: " + path)


def _initial(facts, obs, chp, compiler):
    binding = obs.get("binding")
    _need(binding is not None, "NOT_ACTIVATED", "no activation binding")
    record = binding["record"]
    _need(type(record) is dict and record.get("schema") == BOUND_SCHEMA
          and record.get("controller_oid") == obs["controller_oid"], "NOT_ACTIVATED", "binding/controller mismatch")
    _need(facts["expected"]["activation_binding_oid"] == binding["oid"], "NOT_ACTIVATED", "binding changed")
    # G7: the typed identity binds the subject the root was initialized against.
    init = obs.get("initialization")
    _need(type(init) is dict and type(init.get("guards")) is dict, "NOT_ACTIVATED", "initialization record")
    _need(init["guards"].get("HEAD") == obs["head"] and init.get("source_tree") == obs["tree"], "HEAD_DRIFT",
          "HEAD or tree differs from the initialization record")
    _need(not obs["receipts"], "RECEIPT_EXISTS", ",".join(sorted(obs["receipts"])))
    controller, epoch = facts["controller"], "G0001"
    invalidation = obs["invalidation"]
    if invalidation is not None:
        _need(invalidation["boundary"] in NATIVE_BOUNDARIES
              and facts["expected"]["boundary"] == invalidation["boundary"], "INVALIDATION_DRIFT", "boundary")
    boundary = facts["expected"]["boundary"]
    population = {row["path"]: row["sha256"] for row in record["run_population"]["files"]}
    preimage = obs["preimage"]
    for name in ("STATE.md", "ROADMAP.md"):
        _need(sha256(preimage[name]) == population.get(name), "FOREIGN_RUN_FILE", name + " preimage")
    prior = obs["prior_candidates"]
    evidence = {row["locator"]: row for row in facts["evidence"]}
    _need(len(evidence) == len(facts["evidence"]), "FACTS_SCHEMA", "duplicate evidence locator")
    allowed = {}
    for name in OWNED_FILES:
        _need(name in ("STATE.md", "ROADMAP.md") or name not in population, "FOREIGN_RUN_FILE",
              name + " existed at activation")
        allowed[name] = {digest for candidate in prior for path, digest in candidate.items() if path == name}
        if name in population:
            allowed[name].add(population[name])
    declared = {}
    for path, digest in population.items():
        if path in HINT_FILES or path in OWNED_FILES:
            continue
        _need(path in evidence, "UNDECLARED_MARKDOWN" if path.endswith(".md") else "FOREIGN_RUN_FILE",
              "activated file not declared as evidence: " + path)
        declared[path] = {digest}
    for path in evidence:
        _need(path in population and path not in HINT_FILES and path not in OWNED_FILES, "FOREIGN_RUN_FILE",
              "declared evidence was not activated: " + path)
    _check_files(obs["files"], allowed, declared, "INITIAL")
    artifacts = {}
    for path, row in evidence.items():
        raw = obs["files"][path]
        _need(row["sha256"] == sha256(raw), "EVIDENCE_SHA256_MISMATCH", row["artifact_id"])
        artifacts[row["artifact_id"]] = raw
    groups = facts["groups"]
    payload = {"STATE": {}, "ROADMAP": {}}
    for role, names in (("STATE", STATE_GROUPS), ("ROADMAP", ROADMAP_GROUPS)):
        for name in names:
            payload[role][name] = {"owner": chp._V2_GROUP_OWNERS[role][name], "value": _clone(groups[role][name])}
    payload["STATE"]["identity"] = {"owner": "claim-run.sh", "value": dict(
        controller_id=controller, claim_id=obs["claim_id"], run_root_identity=obs["run_root_identity"],
        candidate=obs["head"], tree=obs["tree"], **{key: facts["identity"][key] for key in IDENTITY_FACTS})}
    edits = facts.get("native_line_edits", {})
    profiles = {}
    for role in ("STATE", "ROADMAP"):
        base = native_lines(preimage[role + ".md"], role + ".md")
        profiles[role] = apply_line_edits(base, edits.get(role, []), role)
    refs = _refs_for(controller, epoch, facts["evidence"])
    graph_raw, frontier, _ = work_graph(facts["work_graph"], compiler)
    artifacts["work_graph"] = graph_raw
    bodies = {role: {"schema_version": BODY_SCHEMA, "role": role, "pair_id": facts["pair_id"],
                     "payload": payload[role],
                     "continuity": _continuity(controller, epoch, invalidation and invalidation["oid"], None, boundary),
                     "history": _clone(facts["history"][role]), "archive_pointers": [],
                     "artifact_refs": refs[role], "transition": None} for role in ("STATE", "ROADMAP")}
    if "protected_row_encoding" in facts:
        for body in bodies.values():
            body["protected_row_encoding"] = facts["protected_row_encoding"]
    predecessor = {"kind": "ACTIVATION_BINDING", "reference": binding["oid"],
                   "state_sha256": sha256(preimage["STATE.md"]), "roadmap_sha256": sha256(preimage["ROADMAP.md"]),
                   "owner_map_sha256": None}
    files_before = {"STATE.md": preimage["STATE.md"], "ROADMAP.md": preimage["ROADMAP.md"]}
    return _finish(facts, obs, chp, bodies, profiles, frontier, artifacts, epoch, boundary, predecessor,
                   files_before, allowed, [], [])


def _parse_predecessor(obs, pred, rcs):
    try:
        index = json.loads(pred["owner_map"].decode("utf-8"))
    except (UnicodeError, ValueError):
        _refuse("PREDECESSOR_NOT_CURRENT_OR_NOT_STALE_BY_ONE_INVALIDATION", "owner map is not JSON")
    _need(type(index) is dict and set(index) == {"schema", "owner_map"} and index["schema"] == OWNER_MAP_SCHEMA,
          "PREDECESSOR_NOT_CURRENT_OR_NOT_STALE_BY_ONE_INVALIDATION", "owner map schema")
    try:
        parsed = rcs._parse(pred["state"], pred["roadmap"], index["owner_map"], pred["artifacts"],
                            expansion_limit=rcs._protected_expansion_limit_v1(pred["owner_map"], pred["artifacts"]))
    except rcs.RotationError as exc:
        _refuse("PARSE_REFUSED", "predecessor: " + str(exc))
    receipt = pred["receipt"]
    ref, oid = pred["receipt_token"].split("@")
    synthesized = {"controller": obs["controller"], "claim_id": obs["claim_id"],
                   "run_root_identity": obs["run_root_identity"], "controller_oid": receipt["controller_oid"],
                   "receipt_ref": ref, "receipt_oid": oid, "receipt_schema": receipt["schema"],
                   "projection_generation_id": receipt["continuity_epoch"],
                   "continuity_epoch": receipt["continuity_epoch"], "invalidation_oid": receipt["invalidation_oid"],
                   "pointer_ref": "refs/implementaudit/current-generations/" + obs["controller"],
                   "pointer_oid": None, "migration_marker_oid": None, "head": receipt["head"],
                   "tree": receipt["tree"], "exact_next_action": receipt["exact_next_action"],
                   "state_sha256": receipt["state_sha256"], "roadmap_sha256": receipt["roadmap_sha256"],
                   "state_path": obs["run_root_identity"] + "/STATE.md",
                   "roadmap_path": obs["run_root_identity"] + "/ROADMAP.md"}
    try:
        rcs._validate_predecessor_binding(parsed, synthesized)
    except rcs.RotationError as exc:
        _refuse("PREDECESSOR_NOT_CURRENT_OR_NOT_STALE_BY_ONE_INVALIDATION", str(exc))
    _need(all(body["transition"] is None and body["archive_pointers"] == [] for body in parsed["bodies"].values()),
          "POINTER_OR_MARKER_PRESENT", "predecessor is not a pre-pointer typed pair")
    _need(all("native_guards" in parsed["payload"][role] for role in ("STATE", "ROADMAP")),
          "PREDECESSOR_NOT_CURRENT_OR_NOT_STALE_BY_ONE_INVALIDATION", "predecessor lacks native guard profiles")
    return parsed, index["owner_map"]


def _has_progress_input(facts):
    return bool(facts.get("changes") or isinstance(facts.get("work_graph"), dict)
                or (isinstance(facts.get("evidence"), list) and facts["evidence"]))


def require_progress_change(before, after, old_artifacts, artifacts):
    _need(before != after or old_artifacts != artifacts, "PROGRESS_UNCHANGED")


def _progress_call(fn, *args):
    try:
        return fn(*args)
    except ValueError as exc:
        raise TypedPairRefusal(str(exc)) from exc


def migrated_event(facts, chp):
    return _progress_call(chp.migrated_event, facts)


def render_migrated_progress(preimage, draft, transition, facts, chp, limit):
    return _progress_call(chp.render_migrated_progress, preimage, draft, transition, facts, limit)


def migrated_progress_payload(preimage, facts, chp):
    return _progress_call(chp.migrated_progress_payload, preimage, facts)


def progress_invalidation(facts, obs):
    """Derive claim-owned publication provenance, never a native occurrence.

    Called after strict facts decoding. A retry still presents the original
    predecessor and invalidation. Only its own T2 intent can explain drift.
    """
    expected, pred = facts["expected"], obs.get("predecessor")
    _need(facts["kind"] == "UPDATE" and expected["boundary"] == PROGRESS
          and facts["controller"] == obs["controller"] and "native_episode" not in facts
          and _has_progress_input(facts), "PROGRESS_SCOPE")
    _need(pred is not None and pred["receipt_token"] == expected["predecessor_receipt"]
          and next_epoch(pred["receipt"]["continuity_epoch"]) == expected["target_epoch"],
          "PROGRESS_PREDECESSOR_DRIFT")
    prior = pred["receipt"]["invalidation_oid"]
    prior = None if prior == "none" else prior
    _need(expected["invalidation_oid"] == prior, "INVALIDATION_DRIFT", "progress predecessor")
    digest = sha256(obs["facts_raw"])
    raw = ("\t".join(("implementaudit.continuity-invalidation.v1", obs["controller"],
                      obs["controller_oid"], obs["claim_id"], PROGRESS, "progress-" + digest)) + "\n").encode()
    live, pending = obs["invalidation"], obs["pending_intent"]
    if pending is None:
        _need((None if live is None else live["oid"]) == prior, "INVALIDATION_DRIFT", "progress preempted")
    else:
        _need(live is not None and live["boundary"] == pending["boundary"] == PROGRESS
              and live["oid"] == pending["invalidation_oid"] == blob_oid(raw)
              and pending["candidate"]["facts_sha256"] == digest,
              "INVALIDATION_DRIFT", "unresolved publication or superseding event")
    return raw


def _update(facts, obs, chp, rcs, compiler):
    pred = obs.get("predecessor")
    code = "PREDECESSOR_NOT_CURRENT_OR_NOT_STALE_BY_ONE_INVALIDATION"
    _need(pred is not None, code, "predecessor receipt is absent")
    receipt = pred["receipt"]
    _need(facts["expected"]["predecessor_receipt"] == pred["receipt_token"], code, "predecessor receipt changed")
    _need(receipt["schema"] == RECEIPT_V2, "POINTER_OR_MARKER_PRESENT", "predecessor receipt is not v2")
    _need(receipt["controller_oid"] == obs["controller_oid"], "CONTROLLER_DRIFT", "predecessor controller")
    _need(sha256(pred["state"]) == receipt["state_sha256"] and sha256(pred["roadmap"]) == receipt["roadmap_sha256"],
          code, "predecessor bytes differ from their receipt")
    if facts["expected"]["boundary"] == PROGRESS:
        invalidation = {"boundary": PROGRESS, "oid": blob_oid(progress_invalidation(facts, obs))}
    else:
        invalidation = obs["invalidation"]
        _need(invalidation is not None and receipt["invalidation_oid"] != invalidation["oid"],
              "BOUNDARY_ALREADY_CONSUMED", "no fresh native invalidation after the predecessor receipt")
        _need(invalidation["boundary"] in NATIVE_BOUNDARIES
              and facts["expected"]["boundary"] == invalidation["boundary"], "INVALIDATION_DRIFT", "boundary")
    epoch = next_epoch(receipt["continuity_epoch"])
    _need(facts["expected"]["target_epoch"] == epoch, "TARGET_EPOCH_NOT_NEXT", epoch)
    _need(obs["target_receipt_oid"] is None, "EPOCH_ALREADY_RECEIPTED", epoch)
    parsed, old_rows = _parse_predecessor(obs, pred, rcs)
    bodies = _clone(parsed["bodies"])
    for role in ("STATE", "ROADMAP"):
        bodies[role]["payload"] = _clone(parsed["payload"][role])
    identity = bodies["STATE"]["payload"]["identity"]["value"]
    _need(identity["controller_id"] == obs["controller"] and identity["claim_id"] == obs["claim_id"]
          and identity["run_root_identity"] == obs["run_root_identity"], "CONTROLLER_DRIFT", "predecessor identity")
    old_continuation = _clone(bodies["STATE"]["payload"]["continuation"]["value"])
    progress = invalidation["boundary"] == PROGRESS
    if progress:
        before = sha256(_canonical(chp, bodies))
    changed = apply_changes(bodies, facts["changes"], chp)
    if progress:
        after = sha256(_canonical(chp, bodies))
    identity = bodies["STATE"]["payload"]["identity"]["value"]
    if (identity["candidate"], identity["tree"]) != (obs["head"], obs["tree"]):
        identity.update(candidate=obs["head"], tree=obs["tree"])
        changed += ["/STATE/payload/identity/value/candidate", "/STATE/payload/identity/value/tree"]
    old_ids = {row["artifact_id"]: row for body in parsed["bodies"].values() for row in body["artifact_refs"]}
    by_locator = {row["locator"]: row for row in old_ids.values() if row["role"] != "CONTINUITY_RECEIPT"}
    old_digest = {row["source_id"]: row["source_sha256"] for row in old_rows if row["source_kind"] == "ARTIFACT"}
    artifacts = {key: value for key, value in pred["artifacts"].items() if old_ids[key]["role"] != "CONTINUITY_RECEIPT"}
    if progress:
        prior_artifacts = dict(artifacts)
    declared = {row["locator"]: {old_digest[row["artifact_id"]]} for row in by_locator.values()
                if row["role"] == "EVIDENCE"}
    graph_ref = next(row for row in old_ids.values() if row["role"] == "WORK_GRAPH")
    _need(graph_ref["locator"] == "WORK_GRAPH.json", "FOREIGN_RUN_FILE", "WORK_GRAPH locator")
    for body in bodies.values():
        for ref in body["artifact_refs"]:
            if ref["role"] == "CONTINUITY_RECEIPT":
                ref["locator"] = receipt_ref(facts["controller"], epoch)
    if facts["evidence"] != "UNCHANGED":
        for op in facts["evidence"]:
            if op["op"] == "add":
                _need(op["artifact_id"] not in old_ids and op["locator"] not in by_locator
                      and op["locator"] not in OWNED_FILES and op["locator"] not in HINT_FILES,
                      "FACTS_SCHEMA", "evidence add collides: " + op["artifact_id"])
                for role, rows in _refs_for(facts["controller"], epoch, [op]).items():
                    for row in rows[1:]:
                        bodies[role]["artifact_refs"].append(row)
                declared[op["locator"]] = {op["sha256"]}
                raw = obs["files"].get(op["locator"])
                _need(raw is not None and sha256(raw) == op["sha256"], "EVIDENCE_SHA256_MISMATCH", op["artifact_id"])
                artifacts[op["artifact_id"]] = raw
                changed.append("/artifacts/" + op["artifact_id"])
            else:
                row = old_ids.get(op["artifact_id"])
                _need(row is not None and row["role"] == "EVIDENCE", "FACTS_SCHEMA", "replace names no evidence")
                _need(op["expected_sha256"] == old_digest[op["artifact_id"]], "CAS_LEAF_MISMATCH",
                      "/artifacts/" + op["artifact_id"])
                raw = obs["files"].get(row["locator"])
                _need(raw is not None and sha256(raw) == op["sha256"], "EVIDENCE_SHA256_MISMATCH", op["artifact_id"])
                declared[row["locator"]] = {op["sha256"]}
                artifacts[op["artifact_id"]] = raw
                changed.append("/artifacts/" + op["artifact_id"])
    for locator, digests in declared.items():
        artifact_id = next(key for key, row in {**old_ids, **{
            row["artifact_id"]: row for body in bodies.values() for row in body["artifact_refs"]}}.items()
            if row["locator"] == locator)
        raw = obs["files"].get(locator)
        _need(raw is not None and sha256(raw) in digests, "FOREIGN_RUN_FILE", locator)
        artifacts[artifact_id] = raw
    allowed = {"STATE.md": {sha256(pred["state"])}, "ROADMAP.md": {sha256(pred["roadmap"])},
               "owner-map.json": {sha256(pred["owner_map"])},
               "WORK_GRAPH.json": {sha256(pred["artifacts"][graph_ref["artifact_id"]])}}
    for candidate in obs["prior_candidates"]:
        for path, digest in candidate.items():
            if path in allowed:
                allowed[path].add(digest)
    if facts.get("native_episode") == "DERIVE":
        _need("native_episode" not in bodies["STATE"]["payload"], "NATIVE_EPISODE_ALREADY_PUBLISHED")
        for path in NATIVE_OWNED_FILES:
            _need(path not in by_locator, "FOREIGN_RUN_FILE", "native derived locator already declared")
            allowed[path] = {candidate[path] for candidate in obs["prior_candidates"] if path in candidate}
    _check_files(obs["files"], allowed, declared, "UPDATE")
    if facts["work_graph"] == "UNCHANGED":
        graph_raw, frontier, _ = work_graph(None, compiler, raw=pred["artifacts"][graph_ref["artifact_id"]])
        _need(frontier == bodies["ROADMAP"]["payload"]["frontier"]["value"], "FRONTIER_MISMATCH",
              "unchanged graph differs from the predecessor frontier")
    else:
        graph_raw, frontier, _ = work_graph(facts["work_graph"], compiler)
        changed.append("/ROADMAP/payload/frontier")
    artifacts[graph_ref["artifact_id"]] = graph_raw
    if progress:
        require_progress_change(before, after, prior_artifacts, artifacts)
    edits = facts.get("native_line_edits", {})
    profiles = {}
    for role in ("STATE", "ROADMAP"):
        base = list(parsed["payload"][role]["native_guards"]["value"]["lines"])
        profiles[role] = apply_line_edits(base, edits.get(role, []), role)
        if edits.get(role):
            changed.append("/" + role + "/payload/native_guards")
    continuation = bodies["STATE"]["payload"]["continuation"]["value"]
    for key, name in (("status", "Status"), ("next_action", "Next action"), ("phase", "Phase")):
        if type(continuation.get(key)) is str and continuation[key] != old_continuation[key]:
            profiles["STATE"] = substitute_mirror(profiles["STATE"], name, old_continuation[key], continuation[key])
            changed.append("/STATE/payload/native_guards")
    old_history = {role: _clone(parsed["bodies"][role]["history"]) for role in ("STATE", "ROADMAP")}
    known = set()
    pending = [parsed["payload"], old_history]
    while pending:
        value = pending.pop()
        if type(value) is dict:
            if "record_id" in value:
                known.add(value["record_id"])
            pending.extend(value.values())
        elif type(value) is list:
            pending.extend(value)
    for role in ("STATE", "ROADMAP"):
        history = bodies[role]["history"]
        _need(_canonical(chp, history[:len(old_history[role])]) == _canonical(chp, old_history[role]),
              "HISTORY_NOT_APPEND_ONLY", role)
        for row in history[len(old_history[role]):]:
            _need(type(row) is dict and row.get("record_id") not in known, "HISTORY_NOT_APPEND_ONLY",
                  role + " record identity reused")
            known.add(row["record_id"])
    for body in bodies.values():
        body["continuity"] = _continuity(facts["controller"], epoch, invalidation["oid"], pred["receipt_token"],
                                         invalidation["boundary"])
    warnings = []
    for role in ("STATE", "ROADMAP"):
        typed = [pointer for pointer in changed if pointer.startswith("/" + role + "/payload/")
                 and not pointer.startswith(("/STATE/payload/continuation", "/STATE/payload/identity",
                                             "/ROADMAP/payload/frontier", "/" + role + "/payload/native_guards"))]
        if typed and not edits.get(role):
            warnings.append("UNPAIRED_TYPED_CHANGE: " + role + " " + ",".join(sorted(set(typed))))
    predecessor = {"kind": "RECEIPT", "reference": pred["receipt_token"], "state_sha256": sha256(pred["state"]),
                   "roadmap_sha256": sha256(pred["roadmap"]), "owner_map_sha256": sha256(pred["owner_map"])}
    files_before = {"STATE.md": pred["state"], "ROADMAP.md": pred["roadmap"], "owner-map.json": pred["owner_map"],
                    "WORK_GRAPH.json": pred["artifacts"][graph_ref["artifact_id"]]}
    previous = {"rows": old_rows, "changed": changed, "artifacts": {key: value for key, value in pred["artifacts"].items()
                                                                     if key in old_ids and old_ids[key]["role"] != "CONTINUITY_RECEIPT"}}
    return _finish(facts, obs, chp, bodies, profiles, frontier, artifacts, epoch, invalidation["boundary"],
                   predecessor, files_before, allowed, warnings, previous)


def _check_predecessor_equality(previous, rows):
    covered = list(previous["changed"])
    current = {row["field"]: row for row in rows}
    keys = ("field", "owner", "source_kind", "source_id", "source_pointer", "value_sha256")
    for row in previous["rows"]:
        field = row["field"]
        if row["source_kind"] == "ARTIFACT":
            if field in covered or field == "/artifacts/receipt" or row["source_id"] not in previous["artifacts"]:
                continue
        if field.startswith(("/STATE/payload/runtime_artifacts",)) or any(
                field == pointer or field.startswith(pointer + "/") for pointer in covered):
            continue
        if row["source_kind"] == "ARTIFACT" and current.get(field, {}).get("owner") == "WORK_GRAPH.json":
            if "/ROADMAP/payload/frontier" in covered:
                continue
        _need(field in current and all(current[field][key] == row[key] for key in keys),
              "PREDECESSOR_EQUALITY", field)


def _finish(facts, obs, chp, bodies, profiles, frontier, artifacts, epoch, boundary, predecessor,
            files_before, allowed, warnings, previous):
    controller = facts["controller"]
    state_payload = bodies["STATE"]["payload"]
    native_files = {}
    if facts.get("native_episode") == "DERIVE":
        _need(facts["kind"] == "UPDATE" and "native_episode" not in state_payload,
              "NATIVE_EPISODE_ALREADY_PUBLISHED")
        checkpoints = obs.get("native_checkpoints")
        _need(type(checkpoints) is dict, "NATIVE_CHECKPOINT_OWNER_ABSENT")
        try:
            material = chp._v2_checkpoint_material(checkpoints)
            last = chp._v2_native_json(checkpoints["K3"])
        except (chp.ProjectionV2Error, KeyError, TypeError, ValueError) as exc:
            _refuse("NATIVE_CHECKPOINTS_REFUSED", str(exc))
        current = last["current_controller"]
        _need(current["controller_id"] == controller and current["claim_id"] == obs["claim_id"]
              and current["explicit_run_root"] == obs.get("native_checkpoint_run_root")
              and current["continuity_receipt"] == obs["predecessor"]["receipt_token"],
              "NATIVE_CHECKPOINT_PREDECESSOR_MISMATCH")
        for name in NATIVE_CHECKPOINT_NAMES:
            identifier, path = chp.NATIVE_CHECKPOINT_FILES[name]
            _need(identifier not in artifacts and len(material[name]) <= 1024 * 1024,
                  "NATIVE_CHECKPOINT_ARTIFACT_BOUND_OR_COLLISION", name)
            artifacts[identifier] = material[name]
            native_files[path] = material[name]
            bodies["STATE"]["artifact_refs"].append({"artifact_id": identifier, "owner": "R0033/continuity",
                "role": "EVIDENCE", "locator": path, "object_format": "sha1"})
        state_payload["native_episode"] = {"owner": "R0033/continuity", "value": {
            "schema_version": chp.NATIVE_CHECKPOINT_COMPACT_PROFILE,
            "contract_sha256": chp.NATIVE_CHECKPOINT_WRITER_SHA256}}
        warnings.append("NATIVE_CHECKPOINTS_MECHANICAL_ONLY: governor context and delegated cause remain UNPROVED")
    continuation = state_payload["continuation"]["value"]
    _need(type(continuation) is dict and set(continuation) == {"phase", "status", "next_action", "route", "last_check"},
          "GROUP_ABSENT", "STATE.continuation fields")
    _need(continuation["status"] in NATIVE_STATUSES, "STATUS_VOCABULARY", str(continuation["status"]))
    _need(type(continuation["next_action"]) is str and continuation["next_action"]
          and not any(c in continuation["next_action"] for c in "\r\n\t|"), "NEXT_ACTION_UNREPRESENTABLE")
    _need(type(continuation["phase"]) is str and continuation["phase"] and "|" not in continuation["phase"],
          "MIRROR_ROW_NOT_UNIQUE", "Phase value")
    for role in ("STATE", "ROADMAP"):
        _need(profiles[role], "NATIVE_LINE_FORBIDDEN", role + " profile is empty")
        for index, line in enumerate(profiles[role]):
            _line(line, role + " profile line " + str(index))
    check_mirrors(profiles["STATE"], continuation)
    check_epoch_row(profiles["STATE"], epoch, boundary)
    for role in ("STATE", "ROADMAP"):
        bodies[role]["payload"]["native_guards"] = {"owner": role + ".md", "value": {
            "schema_version": GUARD_SCHEMA, "lines": list(profiles[role])}}
    bodies["ROADMAP"]["payload"]["frontier"] = {"owner": "WORK_GRAPH.json", "value": frontier}
    nodes = {node for population in frontier.values() for node in population}
    dependencies = bodies["ROADMAP"]["payload"]["dependencies"]["value"]
    _need(type(dependencies) is list, "GROUP_ABSENT", "ROADMAP.dependencies")
    for row in dependencies:
        _need(type(row) is dict and row.get("source") in nodes and row.get("target") in nodes,
              "DEPENDENCY_NODE_UNKNOWN", str(type(row) is dict and row.get("record_id")))
    ids = sorted({row["artifact_id"] for body in bodies.values() for row in body["artifact_refs"]})
    state_payload["runtime_artifacts"] = {"owner": "STATE.md", "value": ids}
    frames = render_frames(bodies, chp)
    for role in ("STATE", "ROADMAP"):
        _need(len(frames[role]) <= MAX_FRAME_BYTES, "FRAME_TOO_LARGE", role)
    identity = state_payload["identity"]["value"]
    continuity = bodies["STATE"]["continuity"]
    receipt = predict_receipt(identity, obs["controller_oid"], frames, continuity, continuation["next_action"])
    extracted = awk_next_action(frames["STATE"], epoch, boundary, identity["candidate"], identity["tree"])
    _need(extracted == continuation["next_action"], "RECEIPT_EXTRACTION_MISMATCH", repr(extracted))
    complete = dict(artifacts, receipt=receipt)
    _need(set(complete) == set(ids), "FACTS_SCHEMA", "artifact byte population differs from declarations")
    rows = build_owner_map(bodies, frames, complete, chp)
    owner_raw = owner_map_bytes(rows, chp)
    try:
        parsed = chp._v2_parse(frames["STATE"], frames["ROADMAP"], rows, complete,
                              chp.PROTECTED_EXPANSION_LIMIT - len(owner_raw) - sum(map(len, complete.values())))
    except chp.ProjectionV2Error as exc:
        _refuse("PARSE_REFUSED", str(exc))
    if previous:
        _check_predecessor_equality(previous, rows)
    receipt_oid = blob_oid(receipt)
    predecessor_view = {
        "controller": controller, "claim_id": obs["claim_id"], "run_root_identity": obs["run_root_identity"],
        "controller_oid": obs["controller_oid"], "receipt_ref": receipt_ref(controller, epoch),
        "receipt_oid": receipt_oid, "receipt_schema": RECEIPT_V2, "projection_generation_id": epoch,
        "continuity_epoch": epoch, "invalidation_oid": continuity["invalidation_oid"] or "none",
        "pointer_ref": "refs/implementaudit/current-generations/" + controller, "pointer_oid": None,
        "migration_marker_oid": None, "head": obs["head"], "tree": obs["tree"],
        "exact_next_action": continuation["next_action"], "state_sha256": sha256(frames["STATE"]),
        "roadmap_sha256": sha256(frames["ROADMAP"]), "state_path": obs["run_root_identity"] + "/STATE.md",
        "roadmap_path": obs["run_root_identity"] + "/ROADMAP.md"}
    preview = {"schema": "implementaudit.pre-pointer-guard-read.v1", "predecessor": predecessor_view,
               "owner_map_sha256": sha256(owner_raw),
               "artifacts": {key: sha256(value) for key, value in sorted(complete.items())}}
    if obs.get("projection") is not None:
        try:
            obs["projection"]._validate_predecessor_binding(parsed, predecessor_view)
        except obs["projection"].RotationError as exc:
            _refuse("PARSE_REFUSED", "preview binding: " + str(exc))
    files = {"STATE.md": frames["STATE"], "ROADMAP.md": frames["ROADMAP"], "owner-map.json": owner_raw,
             "WORK_GRAPH.json": complete["work_graph"] if "work_graph" in complete else
             complete[next(row["artifact_id"] for body in bodies.values() for row in body["artifact_refs"]
                           if row["role"] == "WORK_GRAPH")]}
    files.update(native_files)
    views = native_views(epoch, profiles)
    manifest = {
        "schema": CANDIDATE_SCHEMA, "authority_ceiling": AUTHORITY, "kind": facts["kind"],
        "controller": controller, "claim_id": obs["claim_id"], "run_root_identity": obs["run_root_identity"],
        "controller_oid": obs["controller_oid"], "target_epoch": epoch,
        "invalidation_oid": continuity["invalidation_oid"], "boundary": boundary, "head": obs["head"],
        "tree": obs["tree"], "facts_sha256": sha256(obs["facts_raw"]), "predecessor": predecessor,
        "files": [{"path": path, "bytes": len(raw), "sha256": sha256(raw), "blob_oid": blob_oid(raw)}
                  for path, raw in sorted(files.items())],
        "artifacts": {key: {"sha256": sha256(value), "blob_oid": blob_oid(value)}
                      for key, value in sorted(artifacts.items())},
        "predicted_receipt_oid": receipt_oid, "predicted_receipt_sha256": sha256(receipt),
        "native_views": {role: sha256(raw) for role, raw in views.items()},
        "sources": obs["sources"], "pre_pointer_guard_preview": preview, "warnings": sorted(warnings)}
    manifest_raw = _canonical(chp, manifest)
    return {"kind": facts["kind"], "target_epoch": epoch, "files": files, "write_order": sorted(native_files) + list(OWNED_FILES),
            "receipt": receipt, "receipt_oid": receipt_oid, "native_views": views, "artifacts": artifacts,
            "manifest": manifest, "manifest_bytes": manifest_raw, "manifest_sha256": sha256(manifest_raw),
            "preview": preview, "preview_sha256": sha256(_canonical(chp, preview)), "predecessor": predecessor,
            "files_before": files_before, "allowed": allowed, "warnings": sorted(warnings), "bodies": bodies}


def prepare(facts_raw, observed, *, projection, compiler):
    """Return exact candidate bytes and manifest, or refuse with one code."""
    chp = projection._hot_projection_module
    facts = parse_facts(facts_raw, compiler)
    obs = dict(observed, facts_raw=facts_raw, projection=projection)
    _need(facts["controller"] == obs["controller"], "CONTROLLER_DRIFT", "controller")
    _need(obs["pointer_oid"] is None and obs["marker_oid"] is None, "POINTER_OR_MARKER_PRESENT")
    expected = facts["expected"]
    live = None if obs["invalidation"] is None else obs["invalidation"]["oid"]
    for key, value, code in (("controller_oid", obs["controller_oid"], "CONTROLLER_DRIFT"),
                             ("claim_id", obs["claim_id"], "CONTROLLER_DRIFT"),
                             ("run_root_identity", obs["run_root_identity"], "CONTROLLER_DRIFT"),
                             ("head", obs["head"], "HEAD_DRIFT"), ("tree", obs["tree"], "HEAD_DRIFT"),
                             ("invalidation_oid", live, "INVALIDATION_DRIFT")):
        # Ordinary publication checks the pre-T2 revision or its exact retained intent in _update.
        if key == "invalidation_oid" and (facts["kind"] == "INITIAL" or expected["boundary"] == PROGRESS):
            continue
        _need(expected[key] == value, code, key)
    if facts["kind"] == "INITIAL":
        if obs.get("binding") is not None and not obs["receipts"]:
            _need(expected["invalidation_oid"] == live, "INVALIDATION_DRIFT", "invalidation_oid")
        return _initial(facts, obs, chp, compiler)
    return _update(facts, obs, chp, projection, compiler)


# -------------------------------------------------------------- intent record

_INTENT_KEYS = {"schema", "controller", "claim_id", "run_root_identity", "controller_oid", "kind", "target_epoch",
                "invalidation_oid", "boundary", "head", "tree", "predecessor", "candidate", "sources",
                "supersedes_intent_oid", "authority_ceiling"}
_INTENT_PREDECESSOR_KEYS = {"kind", "reference", "state_sha256", "roadmap_sha256", "state_blob", "roadmap_blob",
                            "owner_map_blob", "artifact_blobs"}
_INTENT_CANDIDATE_KEYS = {"facts_sha256", "manifest_sha256", "predicted_receipt_oid", "guard_preview_sha256",
                          "files", "artifact_blobs"}
_INTENT_LEGACY_SOURCES = {"claim_sha256", "module_sha256", "projection_sha256", "compiler_sha256"}
_INTENT_ADMISSION_SOURCES = {"compiler_bytes", "compiler_admission_sha256"}
_INTENT_SELECTION_SOURCES = {"compiler_selection", "compiler_admission_path", "compiler_admission_blob",
                             "compiler_owner_sha256", "compiler_owner_blob"}


def intent_record(candidate, *, predecessor_artifacts, supersedes):
    """Retained publication intent: evidence only, never a currentness store."""
    manifest = candidate["manifest"]
    before = candidate["files_before"]
    predecessor = dict(candidate["predecessor"])
    predecessor.pop("owner_map_sha256")
    predecessor.update(state_blob=blob_oid(before["STATE.md"]), roadmap_blob=blob_oid(before["ROADMAP.md"]),
                       owner_map_blob=blob_oid(before["owner-map.json"]) if "owner-map.json" in before else None,
                       artifact_blobs={key: blob_oid(raw) for key, raw in sorted(predecessor_artifacts.items())})
    return {"schema": INTENT_SCHEMA, "controller": manifest["controller"], "claim_id": manifest["claim_id"],
            "run_root_identity": manifest["run_root_identity"], "controller_oid": manifest["controller_oid"],
            "kind": manifest["kind"], "target_epoch": manifest["target_epoch"],
            "invalidation_oid": manifest["invalidation_oid"], "boundary": manifest["boundary"],
            "head": manifest["head"], "tree": manifest["tree"], "predecessor": predecessor,
            "candidate": {"facts_sha256": manifest["facts_sha256"], "manifest_sha256": candidate["manifest_sha256"],
                          "predicted_receipt_oid": candidate["receipt_oid"],
                          "guard_preview_sha256": candidate["preview_sha256"], "files": manifest["files"],
                          "artifact_blobs": {key: row["blob_oid"] for key, row in manifest["artifacts"].items()}},
            "sources": manifest["sources"], "supersedes_intent_oid": supersedes,
            "authority_ceiling": AUTHORITY}


def check_intent_record(record, controller, claim_id, run_root_identity, epoch):
    """Closed-schema check of a retained intent; refuses rather than repairs."""
    _need(type(record) is dict and set(record) == _INTENT_KEYS
          and record["schema"] in (INTENT_SCHEMA, LEGACY_INTENT_SCHEMA)
          and record["authority_ceiling"] == AUTHORITY, "INTENT_MALFORMED", "schema")
    _need(record["controller"] == controller and record["claim_id"] == claim_id
          and record["run_root_identity"] == run_root_identity and record["target_epoch"] == epoch
          and record["kind"] in ("INITIAL", "UPDATE"), "INTENT_MALFORMED", "identity")
    sources = record["sources"]
    legacy = record["schema"] == LEGACY_INTENT_SCHEMA
    _need(type(sources) is dict, "INTENT_MALFORMED", "sources")
    allowed = (_INTENT_LEGACY_SOURCES, _INTENT_LEGACY_SOURCES | _INTENT_ADMISSION_SOURCES) if legacy else (
        _INTENT_LEGACY_SOURCES | _INTENT_ADMISSION_SOURCES | _INTENT_SELECTION_SOURCES,)
    _need(set(sources) in allowed, "INTENT_MALFORMED", "source fields")
    hashes = _INTENT_LEGACY_SOURCES | ({"compiler_admission_sha256"} if "compiler_bytes" in sources else set())
    if not legacy:
        hashes |= {"compiler_owner_sha256"}
    _need(all(type(sources[key]) is str and SHA_RE.fullmatch(sources[key]) is not None for key in hashes),
          "INTENT_MALFORMED", "source hashes")
    # Allocation is selected by the retained admission version, never by a
    # current default or caller byte claim. Historical v1/v2 remain 262144.
    compiler_limit = 262144
    if not legacy:
        selection, path = sources["compiler_selection"], sources["compiler_admission_path"]
        _need(type(selection) is dict and "manifest" in selection
              and type(selection.get("schema")) is str
              and selection["schema"] in ("implementaudit.typed-compiler-admission.v2",
                                          "implementaudit.typed-compiler-admission.v3")
              and type(path) is str and 0 < len(path) <= 2048 and not any(c in path for c in "\r\n\0"),
              "INTENT_MALFORMED", "compiler selection")
        if selection["schema"] == "implementaudit.typed-compiler-admission.v3":
            compiler_limit = 524288
        _need(selection.get("bytes") == sources["compiler_bytes"]
              and selection.get("sha256") == sources["compiler_sha256"],
              "INTENT_MALFORMED", "compiler selection identity")
    if "compiler_bytes" in sources:
        _need(type(sources["compiler_bytes"]) is int and 0 < sources["compiler_bytes"] <= compiler_limit,
              "INTENT_MALFORMED", "compiler bytes")
    if not legacy:
        selected_oids = [sources["compiler_admission_blob"], sources["compiler_owner_blob"],
                         selection.get("source_blob")]
        manifest = selection["manifest"]
        if manifest is not None:
            _need(type(manifest) is dict, "INTENT_MALFORMED", "compiler manifest")
            selected_oids.append(manifest.get("blob_oid"))
        _need(all(type(oid) is str and OID_RE.fullmatch(oid) is not None for oid in selected_oids),
              "INTENT_MALFORMED", "compiler source oids")
        # This pure schema check confers no source authority. CLAIM separately
        # verifies the complete selection and its retained Git blobs. Legacy
        # records remain historical evidence, never current retry admission.
    predecessor, candidate = record["predecessor"], record["candidate"]
    _need(type(predecessor) is dict and set(predecessor) == _INTENT_PREDECESSOR_KEYS
          and type(candidate) is dict and set(candidate) == _INTENT_CANDIDATE_KEYS, "INTENT_MALFORMED", "sections")
    oids = [predecessor["state_blob"], predecessor["roadmap_blob"], candidate["predicted_receipt_oid"],
            *predecessor["artifact_blobs"].values(), *candidate["artifact_blobs"].values(),
            *(row["blob_oid"] for row in candidate["files"])]
    if predecessor["owner_map_blob"] is not None:
        oids.append(predecessor["owner_map_blob"])
    if record["supersedes_intent_oid"] is not None:
        oids.append(record["supersedes_intent_oid"])
    _need(all(type(oid) is str and OID_RE.fullmatch(oid) is not None for oid in oids), "INTENT_MALFORMED", "oids")
    _need(all(type(row) is dict and set(row) == {"path", "bytes", "sha256", "blob_oid"}
              and row["path"] in OWNED_FILES + (() if legacy else NATIVE_OWNED_FILES) for row in candidate["files"]), "INTENT_MALFORMED", "files")
    native_paths = {row["path"] for row in candidate["files"]} & set(NATIVE_OWNED_FILES)
    if native_paths:
        _need(native_paths == set(NATIVE_OWNED_FILES) and
              all("dg18-native-" + name.lower() in candidate["artifact_blobs"] for name in NATIVE_CHECKPOINT_NAMES),
              "INTENT_MALFORMED", "incomplete native derived file population")
    return record


def check_progress_binding(intent, receipt, receipt_oid, predecessor, invalidation):
    """Join an already schema-checked intent to its actual v2 receipt and event."""
    code = "PROGRESS_BINDING_MISMATCH"
    _need(intent is not None and intent["schema"] == INTENT_SCHEMA and intent["kind"] == "UPDATE"
          and intent["boundary"] == receipt["boundary"] == PROGRESS
          and all(intent[k] == receipt[k] for k in ("head", "tree", "controller_oid", "invalidation_oid"))
          and intent["predecessor"]["kind"] == "RECEIPT"
          and intent["predecessor"]["reference"] == predecessor, code)
    candidate = intent["candidate"]
    _need(candidate["predicted_receipt_oid"] == receipt_oid
          and SHA_RE.fullmatch(candidate["facts_sha256"])
          and invalidation == {"boundary": PROGRESS, "oid": receipt["invalidation_oid"],
                               "event": "progress-" + candidate["facts_sha256"]}, code)
    files = {row["path"]: row["sha256"] for row in candidate["files"]}
    _need(len(files) == len(candidate["files"]) and set(OWNED_FILES) <= files.keys()
          and files["STATE.md"] == receipt["state_sha256"]
          and files["ROADMAP.md"] == receipt["roadmap_sha256"], code)


def intent_oids(record):
    """Every object an intent retains (anchored by the owner's retention refs)."""
    predecessor, candidate = record["predecessor"], record["candidate"]
    oids = {predecessor["state_blob"], predecessor["roadmap_blob"], *predecessor["artifact_blobs"].values(),
            *candidate["artifact_blobs"].values(), *(row["blob_oid"] for row in candidate["files"])}
    if predecessor["owner_map_blob"] is not None:
        oids.add(predecessor["owner_map_blob"])
    if record["schema"] == INTENT_SCHEMA:
        sources = record["sources"]
        selection = sources["compiler_selection"]
        oids.update((selection["source_blob"], sources["compiler_admission_blob"], sources["compiler_owner_blob"]))
        if selection["manifest"] is not None:
            oids.add(selection["manifest"]["blob_oid"])
    return sorted(oids)
