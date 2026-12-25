#!/usr/bin/env python3
"""Deterministic canonical whole-pair projection and protected-state algebra.

Unknown source grammar, incomplete owners and semantic changes refuse. Native
admission, boundary authenticity and publication remain owned by claim-run.
"""
from __future__ import annotations
from collections.abc import Mapping, Sequence

import copy as _v2_copy_module
import hashlib as _v2_hashlib
import json as _v2_json_module
import re as _v2_re


class ProjectionV2Error(ValueError):
    """A complete source/projection contract could not be established."""


_V2_AUTHORITY = "NO_CURRENTNESS_AUTHORITY"
_V2_BODY_SCHEMA = "implementaudit.canonical-pair.v2"
_V2_TRANSITION_SCHEMA = "implementaudit.canonical-state-transition.v2"
_V2_NATIVE_RESUME_SCHEMA = "implementaudit.native-resume-transition.v1"
_V2_C02_SCHEMA = "implementaudit.c02-correction-transition.v1"
_V2_POINTER_SCHEMA = "implementaudit.typed-archive-pointer.v2"
_V2_OWNERS = {"STATE.md", "ROADMAP.md", "claim-run.sh", "WORK_GRAPH.json", "R0033/continuity"}
_V2_GROUP_OWNERS = {
    "STATE": {"identity": "claim-run.sh", "continuation": "STATE.md",
              "instructions": "STATE.md", "authorisations": "STATE.md",
              "terminal": "STATE.md", "andons": "STATE.md", "original_reds": "STATE.md",
              "non_verdicts": "STATE.md", "evidence_ceilings": "STATE.md", "steers": "STATE.md",
              "rollback": "STATE.md", "runtime_artifacts": "STATE.md",
              "pending_boundaries": "R0033/continuity"},
    "ROADMAP": {"frontier": "WORK_GRAPH.json", "obligations": "ROADMAP.md",
                "deferrals": "ROADMAP.md", "dependencies": "ROADMAP.md",
                "compensations": "ROADMAP.md", "planning": "ROADMAP.md"},
}
_V2_BODY_KEYS = {"schema_version", "role", "pair_id", "payload", "continuity", "history",
                 "archive_pointers", "artifact_refs", "transition"}
_V2_CONTINUITY_KEYS = {"projection_generation_id", "continuity_epoch", "invalidation_oid",
                       "predecessor_receipt_ref_oid", "expected_receipt_ref", "expected_receipt_schema",
                       "boundary", "reconciled"}
_V2_TRANSITION_KEYS = _V2_CONTINUITY_KEYS | {
    "schema_version", "boundary", "predecessor_generation_id", "predecessor_epoch",
    "transition_kind", "failed_transition_epoch", "failed_projection_generation_id", "failed_transition_receipt_ref_oid"}
_V2_MAP_KEYS = {"field", "owner", "source_kind", "source_id", "source_pointer", "source_sha256", "value_sha256"}
_V2_DESCRIPTOR_KEYS = {"role", "source_role", "source_pointer", "source_sha256", "source_bytes",
                        "blob_oid", "record_id", "record_sha256", "owner"}
_V2_POINTER_KEYS = _V2_DESCRIPTOR_KEYS | {"schema_version", "archive_ref", "archive_manifest_oid",
                                         "archive_manifest_sha256", "authority", "preparation_generation_id"}
# Compact archive-group profile: one reference per archive per body (canonical-pair.v3).
_V3_BODY_SCHEMA = "implementaudit.canonical-pair.v3"
_V3_GROUP_SCHEMA = "implementaudit.typed-archive-group.v1"
_V3_GROUP_POPULATION = "WHOLE_PAIR_AND_ALL_TYPED_HISTORY"
_V3_GROUP_KEYS = {"schema_version", "authority", "archive_ref", "archive_manifest_oid",
                  "archive_manifest_sha256", "preparation_generation_id", "population", "record_count"}
_V2_PREIMAGE_KEYS = {"schema_version", "authority_ceiling", "state_bytes", "roadmap_bytes", "bodies",
                     "payload", "owner_map", "artifacts", "source_hashes", "current_continuity",
                     "current_receipt_ref_oid", "archive_population", "protected_manifest"}
_V2_CANDIDATE_KEYS = {"schema_version", "authority_ceiling", "state_bytes", "roadmap_bytes", "payload",
                      "source_hashes", "owner_map", "artifact_refs", "predecessor_continuity", "transition",
                      "archive_pointers", "protected_manifest", "limits"}
# columns-v1 codec tables: the single ordered definition of eligible row fields and vocabularies.
_V4_KEY, _V4_ENCODING = "protected_row_encoding", "columns-v1"
# columns-v2 preserves all v1 rows and packs only these closed scalar envelopes.
_V5_ENCODING = "columns-v2"
_V5_ENVELOPES = {
    "continuity": "boundary continuity_epoch expected_receipt_ref expected_receipt_schema invalidation_oid "
                  "predecessor_receipt_ref_oid projection_generation_id reconciled".split(),
    "transition": "boundary continuity_epoch expected_receipt_ref expected_receipt_schema failed_projection_generation_id "
                  "failed_transition_epoch failed_transition_receipt_ref_oid invalidation_oid predecessor_epoch "
                  "predecessor_generation_id predecessor_receipt_ref_oid projection_generation_id reconciled "
                  "schema_version transition_kind".split(),
}
_V5_NULLABLE = {"invalidation_oid", "predecessor_receipt_ref_oid", "failed_projection_generation_id",
                "failed_transition_epoch", "failed_transition_receipt_ref_oid"}
_V4_ROW = "record_id status description scope evidence_refs "
_V4_I, _V4_T, _V4_G, _V4_D = [(columns.split(), {name: codes.split() for name, codes in enums.items()}) for columns, enums in (
    ("record_id issuer subject scope applicability status evidence_refs issued_epoch expires_at supersedes",
     {"applicability": "APPLIES DOES_NOT_APPLY UNRESOLVED", "status": "ACTIVE SATISFIED SUPERSEDED REVOKED EXPIRED AMBIGUOUS"}),
    ("record_id kind status scope evidence_refs", {"kind": "ONE_SHOT MARKER HANDOFF EXTERNAL_EFFECT",
                                                   "status": "PLANNED PENDING ISSUED CONSUMED BLOCKED CANCELLED NOT_GRANTED"}),
    (_V4_ROW, {"status": "OPEN BLOCKED DONE DEFERRED UNVERIFIED PRESERVED ACTIVE SATISFIED EXPIRED SUPERSEDED REVOKED UNRESOLVED"}),
    (_V4_ROW + "revisit_trigger", {"status": "DEFERRED READY DONE BLOCKED"}))]
_V4_KINDS = dict(zip("one_shots markers handoffs external_effects".split(), _V4_T[1]["kind"]))
_V4_LISTS = ([("STATE", name, None, _V4_I) for name in ("instructions", "authorisations")]
             + [("STATE", "terminal", name, _V4_T) for name in _V4_KINDS]
             + [("STATE", name, None, _V4_G) for name in "andons original_reds non_verdicts evidence_ceilings steers".split()]
             + [("ROADMAP", "obligations", None, _V4_G), ("ROADMAP", "deferrals", None, _V4_D)])
PROTECTED_EXPANSION_LIMIT = 67108864 // 12   # rotation source-memory admission / reserve
_V2_BOUNDARIES = {"host-reported-compaction", "new-session", "handoff-resume", "manual-resume",
                   "inferred-context-gap", "canonical-state-rotation"}
_V2_NATIVE_BOUNDARIES = _V2_BOUNDARIES - {"canonical-state-rotation"}
_V2_BOUNDARIES = _V2_BOUNDARIES | {"erroneous-invalidation-correction"}
_V2_HISTORY_KINDS = {"finding.closed", "andon.closed", "residual.terminal", "epoch.closed",
                      "instruction.satisfied", "phase.completed", "transition.closed",
                      "recovery.record", "artifact.historical"}


def _v2_require(condition: object, message: str) -> None:
    if not condition:
        raise ProjectionV2Error(message)


def _v2_object(value: object, keys: set[str], label: str) -> Mapping[str, object]:
    _v2_require(isinstance(value, Mapping) and set(value) == keys, label + " has missing or unknown fields")
    return value


def _v2_string(value: object, label: str, *, nullable: bool = False) -> None:
    if value is None and nullable:
        return
    _v2_require(type(value) is str and bool(value) and "\0" not in value, label + " must be a nonempty string")
    try:
        value.encode("utf-8", "strict")
    except UnicodeError as exc:
        raise ProjectionV2Error(label + " is not valid UTF-8") from exc


def _v2_enum(value: object, choices: set[str], label: str) -> None:
    _v2_require(type(value) is str and value in choices, label + " is outside its closed vocabulary")


def _v2_integer(value: object, label: str, minimum: int = 0) -> None:
    _v2_require(type(value) is int and value >= minimum, label + " must be an integer in range")


def _v2_list(value: object, label: str) -> Sequence[object]:
    _v2_require(type(value) in (list, tuple), label + " must be a sequence")
    return value


def _v2_strings(value: object, label: str) -> None:
    rows = _v2_list(value, label)
    for row in rows:
        _v2_string(row, label)
    _v2_require(len(set(rows)) == len(rows), label + " contains duplicates")


def _v2_digest(value: object, label: str, *, oid: bool = False, nullable: bool = False) -> None:
    if value is None and nullable:
        return
    pattern = r"(?:[0-9a-f]{40}|[0-9a-f]{64})" if oid else r"[0-9a-f]{64}"
    _v2_require(type(value) is str and _v2_re.fullmatch(pattern, value) is not None,
                label + " has an invalid digest")


def _v2_epoch(value: object) -> int:
    _v2_require(type(value) is str and _v2_re.fullmatch(r"G[0-9A-F]{4}", value) is not None,
                "epoch/generation must be exact uppercase Gxxxx")
    number = int(value[1:], 16)
    _v2_require(number > 0, "epoch/generation zero is outside the qualified grammar")
    return number


def _v2_next(value: str, increment: int = 1) -> str:
    number = _v2_epoch(value) + increment
    _v2_require(number <= 65535, "epoch/generation namespace exhausted")
    return "G%04X" % number


def _v2_data(value: object) -> object:
    if value is None or type(value) in (bool, int, str):
        if type(value) is str:
            _v2_require("\0" not in value, "NUL is not admitted in canonical JSON")
        return value
    if isinstance(value, Mapping):
        _v2_require(all(type(key) is str for key in value), "canonical JSON keys must be strings")
        return {key: _v2_data(child) for key, child in value.items()}
    if type(value) in (list, tuple):
        return [_v2_data(child) for child in value]
    raise ProjectionV2Error("canonical JSON excludes floats and unsupported values")


def _v2_canonical(value: object) -> bytes:
    try:
        return _v2_json_module.dumps(_v2_data(value), sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode("utf-8", "strict")
    except (UnicodeError, TypeError, OverflowError, RecursionError) as exc:
        raise ProjectionV2Error("value cannot be encoded as canonical JSON") from exc


def _v2_sha(raw: bytes) -> str:
    return _v2_hashlib.sha256(raw).hexdigest()


def _v2_blob(raw: bytes, algorithm: str = "sha1") -> str:
    return _v2_hashlib.new(algorithm, b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def _v2_clone(value: object) -> object:
    return _v2_copy_module.deepcopy(value)


def _v2_same(left: object, right: object) -> bool:
    if type(left) is dict and type(right) is dict:
        return left.keys() == right.keys() and all(_v2_same(v, right[k]) for k, v in left.items())
    if type(left) in (str, int, bool, bytes):
        return type(left) is type(right) and left == right
    if isinstance(left, Mapping) and isinstance(right, Mapping):
        return set(left) == set(right) and all(_v2_same(left[key], right[key]) for key in left)
    if type(left) is not type(right):
        return False
    if type(left) in (list, tuple):
        return len(left) == len(right) and all(_v2_same(a, b) for a, b in zip(left, right))
    return left == right


def _v2_pointer_escape(value: str) -> str:
    return value.replace("~", "~0").replace("/", "~1")


def _v2_leaves(value: object, pointer: str):
    if isinstance(value, Mapping) and value:
        for key in sorted(value):
            yield from _v2_leaves(value[key], pointer + "/" + _v2_pointer_escape(key))
    elif type(value) in (list, tuple) and value:
        for index, child in enumerate(value):
            yield from _v2_leaves(child, pointer + "/" + str(index))
    else:
        yield pointer, value


def _v2_safe_path(value: object) -> None:
    _v2_string(value, "artifact locator")
    _v2_require(not any(char in value for char in "\\:\r\n\t")
                and all(part not in ("", ".", "..") for part in value.split("/")),
                "artifact locator is not a contained relative POSIX path")


def _v2_records(value: object, keys: set[str], label: str) -> Sequence[Mapping[str, object]]:
    rows = _v2_list(value, label)
    seen = set()
    for row in rows:
        _v2_object(row, keys, label)
        _v2_string(row["record_id"], label + " record_id")
        _v2_require(row["record_id"] not in seen, label + " record_id duplicated")
        seen.add(row["record_id"])
        if "evidence_refs" in row:
            _v2_strings(row["evidence_refs"], label + " evidence_refs")
    return rows


def _v2_instruction_rows(value: object) -> None:
    columns, codes = _V4_I
    for row in _v2_records(value, set(columns), "instruction"):
        for key in ("issuer", "subject", "scope"):
            _v2_string(row[key], "instruction " + key)
        _v2_enum(row["applicability"], codes["applicability"], "applicability")
        _v2_enum(row["status"], codes["status"], "instruction status")
        _v2_epoch(row["issued_epoch"])
        _v2_string(row["expires_at"], "instruction expires_at", nullable=True)
        _v2_strings(row["supersedes"], "instruction supersedes")


def _v2_general_rows(value: object, *, deferred: bool = False) -> None:
    columns, codes = _V4_D if deferred else _V4_G
    for row in _v2_records(value, set(columns), "protected record"):
        _v2_enum(row["status"], codes["status"], "protected status")
        for key in columns[2:4] + columns[5:]:    # description, scope[, revisit_trigger]
            _v2_string(row[key], "protected " + key)


def _v2_acyclic(edges: Mapping[str, Sequence[str]], label: str) -> None:
    """Check a closed relation without imposing a recursive depth/census cap."""
    incoming = {record_id: 0 for record_id in edges}
    for targets in edges.values():
        for target in targets:
            incoming[target] += 1
    ready = [record_id for record_id, count in incoming.items() if count == 0]
    visited = 0
    while ready:
        record_id = ready.pop()
        visited += 1
        for target in edges[record_id]:
            incoming[target] -= 1
            if incoming[target] == 0:
                ready.append(target)
    _v2_require(visited == len(edges), label + " contains a cycle")


def _v2_relations(payload: Mapping[str, object]) -> None:
    """Bind relational fields to the complete typed protected populations."""
    records = {}
    pending = [payload]
    while pending:
        value = pending.pop()
        if isinstance(value, Mapping):
            if "record_id" in value:
                _v2_require(value["record_id"] not in records, "protected record identity is ambiguous")
                records[value["record_id"]] = value
            pending.extend(value.values())
        elif type(value) in (list, tuple):
            pending.extend(value)
    state, roadmap = payload["STATE"], payload["ROADMAP"]
    instruction_rows = list(state["instructions"]["value"]) + list(state["authorisations"]["value"])
    instructions = {row["record_id"]: row for row in instruction_rows}
    supersession = {}
    for record_id, row in instructions.items():
        _v2_require(set(row["supersedes"]) <= set(instructions), "supersession target is not an instruction/authorisation record")
        _v2_require(record_id not in row["supersedes"], "instruction/authorisation supersedes itself")
        supersession[record_id] = row["supersedes"]
    _v2_acyclic(supersession, "supersession")
    compensations = {row["record_id"]: row for row in roadmap["compensations"]["value"]}
    compensation_edges = {}
    for record_id, row in compensations.items():
        subject = row["for_record"]
        _v2_require(subject in records and subject != record_id, "compensation subject is missing or self-referential")
        compensation_edges[record_id] = [subject] if subject in compensations else []
    _v2_acyclic(compensation_edges, "compensation")
    action = roadmap["planning"]["value"]["action_selection"]
    _v2_require(not set(action["selected"]) & set(action["omitted"]), "action is both selected and omitted")


def _v2_pending_rows(value: object) -> None:
    rows = _v2_list(value, "pending boundaries")
    keys = {"boundary_id", "boundary_kind", "owner", "original_evidence_ref", "original_evidence_locator",
            "physical_source", "observation", "reservation", "result", "consumption", "uncovered_successors",
            "historical_refusal", "currentness", "selected_occurrence_id", "prior_occurrence_ids", "retry",
            "completed", "audit_state_required"}
    seen = set()
    for row in rows:
        _v2_object(row, keys, "pending boundary")
        _v2_string(row["boundary_id"], "boundary_id")
        _v2_require(row["boundary_id"] not in seen, "boundary_id duplicated")
        seen.add(row["boundary_id"])
        _v2_enum(row["boundary_kind"], _V2_BOUNDARIES, "boundary kind")
        _v2_require(row["owner"] == "R0033/continuity", "pending boundary owner changed")
        _v2_string(row["original_evidence_ref"], "original evidence ref")
        _v2_safe_path(row["original_evidence_locator"])
        source = _v2_object(row["physical_source"], {"file_identity", "offset", "byte_length", "sha256", "ordinal", "source_binding"}, "physical source")
        _v2_safe_path(source["file_identity"])
        _v2_require(source["file_identity"] == row["original_evidence_locator"], "physical source locator changed")
        for key, minimum in (("offset", 0), ("byte_length", 1), ("ordinal", 1)):
            _v2_integer(source[key], "physical " + key, minimum)
        _v2_digest(source["sha256"], "physical source slice")
        _v2_digest(source["source_binding"], "physical source binding")
        observation = _v2_object(row["observation"], {"scope", "cutoff", "boundary_ids"}, "observation")
        _v2_string(observation["scope"], "observation scope")
        _v2_integer(observation["cutoff"], "observation cutoff")
        _v2_strings(observation["boundary_ids"], "observed boundary ids")
        _v2_require(row["boundary_id"] in observation["boundary_ids"], "boundary missing from its observation")
        reservation = _v2_object(row["reservation"], {"state", "owner_ref"}, "reservation")
        _v2_enum(reservation["state"], {"UNRESERVED", "RESERVED", "RELEASED"}, "reservation state")
        _v2_string(reservation["owner_ref"], "reservation owner", nullable=reservation["state"] != "RESERVED")
        result = _v2_object(row["result"], {"state", "original_response_sha256", "returned_response_sha256"}, "boundary result")
        _v2_enum(result["state"], {"PENDING", "FAILED", "SUCCEEDED"}, "boundary result")
        for key in ("original_response_sha256", "returned_response_sha256"):
            _v2_digest(result[key], key, nullable=True)
        consumption = _v2_object(row["consumption"], {"state", "witness", "covered_boundary_ids"}, "consumption")
        _v2_enum(consumption["state"], {"PENDING", "ACCEPTED", "REFUSED"}, "consumption state")
        _v2_strings(consumption["covered_boundary_ids"], "consumed boundary ids")
        _v2_require(set(consumption["covered_boundary_ids"]) <= set(observation["boundary_ids"]), "consumption exceeds observation")
        if consumption["state"] == "ACCEPTED":
            _v2_require(result["state"] == "SUCCEEDED" and bool(consumption["covered_boundary_ids"]),
                        "reservation or failed result cannot consume a boundary")
            witness = _v2_object(consumption["witness"], {"evidence_ref", "sha256", "observation_scope", "cutoff", "boundary_ids"}, "accepted witness")
            _v2_string(witness["evidence_ref"], "accepted witness evidence")
            _v2_digest(witness["sha256"], "accepted witness digest")
            _v2_integer(witness["cutoff"], "witness cutoff")
            _v2_strings(witness["boundary_ids"], "witness boundary ids")
            _v2_require(witness["observation_scope"] == observation["scope"] and witness["cutoff"] == observation["cutoff"]
                        and witness["boundary_ids"] == consumption["covered_boundary_ids"], "accepted witness scope changed")
        else:
            _v2_require(consumption["witness"] is None and consumption["covered_boundary_ids"] == [],
                        "unaccepted consumption has a witness or covered population")
        _v2_strings(row["uncovered_successors"], "uncovered successors")
        _v2_require(not set(row["uncovered_successors"]) & set(consumption["covered_boundary_ids"]), "covered successor also uncovered")
        refusal = _v2_object(row["historical_refusal"], {"state", "evidence_ref", "original_prefix_cutoff"}, "historical refusal")
        _v2_enum(refusal["state"], {"NONE", "PRESERVED", "ORIGINAL_PREFIX_REQUIRED"}, "historical refusal state")
        _v2_string(refusal["evidence_ref"], "historical refusal evidence", nullable=refusal["state"] == "NONE")
        if refusal["original_prefix_cutoff"] is not None:
            _v2_integer(refusal["original_prefix_cutoff"], "original prefix cutoff")
        _v2_require(refusal["state"] != "ORIGINAL_PREFIX_REQUIRED" or refusal["original_prefix_cutoff"] is not None,
                    "original-prefix refusal lost its cutoff")
        current = _v2_object(row["currentness"], {"state", "epoch"}, "pending currentness")
        _v2_enum(current["state"], {"CURRENT", "UNRESOLVED"}, "pending currentness state")
        if current["epoch"] is not None:
            _v2_epoch(current["epoch"])
        _v2_require(current["state"] != "CURRENT" or current["epoch"] is not None, "currentness lacks a bound epoch")
        _v2_string(row["selected_occurrence_id"], "selected occurrence")
        _v2_strings(row["prior_occurrence_ids"], "prior occurrences")
        retry = _v2_object(row["retry"], {"state", "original_occurrence_id", "supported_evidence_ref"}, "retry")
        _v2_enum(retry["state"], {"NONE", "ORIGINAL_OCCURRENCE", "SUPPORTED_RETRY"}, "retry state")
        _v2_string(retry["original_occurrence_id"], "retry original occurrence", nullable=retry["state"] == "NONE")
        _v2_string(retry["supported_evidence_ref"], "retry evidence", nullable=retry["state"] != "SUPPORTED_RETRY")
        if retry["state"] == "SUPPORTED_RETRY":
            retained = [row["selected_occurrence_id"], *row["prior_occurrence_ids"]]
            _v2_require(retry["original_occurrence_id"] in retained,
                        "supported retry lacks its retained original occurrence")
        _v2_require(type(row["completed"]) is bool and type(row["audit_state_required"]) is bool, "pending booleans must be exact")
        _v2_require(not (row["completed"] and row["boundary_kind"] == "host-reported-compaction") or row["audit_state_required"],
                    "completed host compaction must retain audit-state requirement, even when epoch/currentness unresolved")
    for row in rows:
        _v2_require(set(row["observation"]["boundary_ids"]) <= seen and set(row["uncovered_successors"]) <= seen,
                    "pending observation names an unmapped boundary")


def _v2_payload_schema(payload: object) -> None:
    _v2_object(payload, {"STATE", "ROADMAP"}, "protected pair payload")
    _v2_canonical(payload)
    native = [isinstance(payload[role], Mapping) and "native_guards" in payload[role] for role in ("STATE", "ROADMAP")]
    _v2_require(native[0] == native[1], "native guard profiles must bind the complete pair")
    for role, groups in _V2_GROUP_OWNERS.items():
        owners = dict(groups, native_guards=role + ".md") if native[0] else dict(groups)
        if role == "STATE" and "native_episode" in payload[role]:
            owners["native_episode"] = "R0033/continuity"
        _v2_object(payload[role], set(owners), role + " payload")
        for name, owner in owners.items():
            group = _v2_object(payload[role][name], {"owner", "value"}, name)
            _v2_require(group["owner"] == owner, name + " native owner mismatch")
        if native[0]:
            profile = _v2_object(payload[role]["native_guards"]["value"], {"schema_version", "lines"}, "native guard profile")
            _v2_require(profile["schema_version"] == "implementaudit.native-guard-profile.v1", "native guard schema mismatch")
            lines = _v2_list(profile["lines"], "native guard lines")
            _v2_require(bool(lines) and all(type(line) is str and not any(c in line for c in "\r\n\0")
                        and not any(0xD800 <= ord(c) <= 0xDFFF for c in line) for line in lines),
                        "native guards require exact nonempty line population")
            _v2_require(not any(_v2_re.search(r"current\s+epoch\s*:", line, _v2_re.I) for line in lines),
                        "live native epoch is derived only from effective continuity")
    if "native_episode" in payload["STATE"]:
        _v2_native_reference(payload["STATE"]["native_episode"]["value"])
    state = {key: group["value"] for key, group in payload["STATE"].items()}
    roadmap = {key: group["value"] for key, group in payload["ROADMAP"].items()}
    identity = _v2_object(state["identity"], {"controller_id", "claim_id", "run_root_identity", "audit_object", "candidate", "tree", "package", "pull_request", "release"}, "identity")
    for key in identity:
        _v2_string(identity[key], "identity " + key, nullable=key in {"pull_request", "release"})
    _v2_require(_v2_re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", identity["controller_id"]) is not None,
                "controller identity cannot form an exact ref")
    _v2_digest(identity["candidate"], "candidate", oid=True)
    _v2_digest(identity["tree"], "tree", oid=True)
    continuation = _v2_object(state["continuation"], {"phase", "status", "next_action", "route", "last_check"}, "continuation")
    for key in ("phase", "next_action", "last_check"):
        _v2_string(continuation[key], "continuation " + key)
    _v2_require(not any(char in continuation["next_action"] for char in "\r\n\t|"), "next action cannot be represented exactly in the frame/receipt")
    statuses = {"open", "READY_TO_DISPATCH", "IN_PHASE", "PAUSED", "BLOCKED", "INTERRUPTED", "DONE"} if native[0] else {"DONE", "ACTIVE", "READY", "BLOCKED"}
    _v2_enum(continuation["status"], statuses, "continuation status")
    if native[0]:
        lines = state["native_guards"]["lines"]
        for label, value in (("Status", continuation["status"]), ("Next action", continuation["next_action"])):
            near = [line for line in lines if _v2_re.match(r"\s*\|\s*" + label.replace(" ", r"\s+") + r"\s*(?:\||:)", line, _v2_re.I)]
            _v2_require(near == ["| " + label + " | " + value + " |"], "native " + label + " must be one exact protected mirror")
    _v2_enum(continuation["route"], {"ordinary", "recovery", "handoff"}, "continuation route")
    _v2_instruction_rows(state["instructions"])
    _v2_instruction_rows(state["authorisations"])
    terminal = _v2_object(state["terminal"], set(_V4_KINDS), "terminal")
    columns, codes = _V4_T
    for group, kind in _V4_KINDS.items():
        for row in _v2_records(terminal[group], set(columns), "terminal record"):
            _v2_require(row["kind"] == kind, "terminal record kind mismatch")
            _v2_enum(row["status"], codes["status"], "terminal status")
            _v2_string(row["scope"], "terminal scope")
    for group in ("andons", "original_reds", "non_verdicts", "evidence_ceilings", "steers"):
        _v2_general_rows(state[group])
    rollback = _v2_object(state["rollback"], {"status", "target", "conditions", "evidence_refs"}, "rollback")
    _v2_enum(rollback["status"], {"AVAILABLE", "PENDING", "BLOCKED", "COMPLETED", "UNAVAILABLE"}, "rollback status")
    _v2_string(rollback["target"], "rollback target", nullable=True)
    _v2_strings(rollback["conditions"], "rollback conditions")
    _v2_strings(rollback["evidence_refs"], "rollback evidence")
    _v2_strings(state["runtime_artifacts"], "runtime artifacts")
    _v2_pending_rows(state["pending_boundaries"])
    frontier = _v2_object(roadmap["frontier"], {"DONE", "ACTIVE", "READY", "BLOCKED"}, "frontier")
    nodes = []
    for population in frontier.values():
        _v2_strings(population, "frontier nodes")
        nodes.extend(population)
    _v2_require(len(nodes) == len(set(nodes)), "frontier node occurs in more than one state")
    _v2_general_rows(roadmap["obligations"])
    _v2_general_rows(roadmap["deferrals"], deferred=True)
    for row in _v2_records(roadmap["dependencies"], {"record_id", "source", "target", "status", "evidence_refs"}, "dependency"):
        _v2_string(row["source"], "dependency source")
        _v2_string(row["target"], "dependency target")
        _v2_require(row["source"] in nodes and row["target"] in nodes, "dependency frontier node missing")
        _v2_enum(row["status"], {"OPEN", "SATISFIED", "BLOCKED", "INVALIDATED"}, "dependency status")
    for row in _v2_records(roadmap["compensations"], {"record_id", "for_record", "status", "description", "evidence_refs"}, "compensation"):
        _v2_string(row["for_record"], "compensation subject")
        _v2_string(row["description"], "compensation description")
        _v2_enum(row["status"], {"PENDING", "READY", "DONE", "BLOCKED"}, "compensation status")
    planning = _v2_object(roadmap["planning"], {"goal", "action_selection", "scope_boundaries", "baseline_ref"}, "planning")
    _v2_string(planning["goal"], "planning goal")
    _v2_string(planning["baseline_ref"], "planning baseline")
    _v2_strings(planning["scope_boundaries"], "scope boundaries")
    action = _v2_object(planning["action_selection"], {"selected", "omitted", "rationale"}, "action selection")
    _v2_strings(action["selected"], "selected actions")
    _v2_strings(action["omitted"], "omitted actions")
    _v2_string(action["rationale"], "action rationale")
    _v2_relations(payload)


def validate_protected_payload_v2(payload: Mapping[str, object],
                                  owner_map: Sequence[Mapping[str, object]]) -> dict[str, object]:
    """Validate complete typed groups and one owner/value row for every leaf.

    Whole-file hashes are checked by parse_canonical_pair_v2, which has their
    bytes. This standalone validator grants no source authenticity/currentness.
    """
    _v2_payload_schema(payload)
    expected = {}
    for role in ("STATE", "ROADMAP"):
        for name, group in payload[role].items():
            for pointer, value in _v2_leaves(group, "/payload/" + _v2_pointer_escape(name)):
                expected["/" + role + pointer] = (role, pointer, group["owner"], _v2_sha(_v2_canonical(value)))
    rows = _v2_list(owner_map, "owner map")
    seen = set()
    hashes = {}
    for row in rows:
        _v2_object(row, _V2_MAP_KEYS, "owner map row")
        _v2_string(row["field"], "owner map field")
        _v2_require(row["field"] not in seen and row["field"] in expected, "owner map is duplicate, missing or extra")
        seen.add(row["field"])
        role, pointer, owner, value_hash = expected[row["field"]]
        _v2_require(row["source_kind"] == "PAIR" and row["source_id"] == role and row["source_pointer"] == pointer
                    and row["owner"] == owner and row["value_sha256"] == value_hash, "owner map leaf binding mismatch")
        _v2_digest(row["source_sha256"], "owner source hash")
        _v2_require(role not in hashes or hashes[role] == row["source_sha256"], "one source has conflicting full-file hashes")
        hashes[role] = row["source_sha256"]
    _v2_require(seen == set(expected), "owner map omits a protected leaf")
    return {"schema_version": "implementaudit.protected-payload-validation.v2", "authority_ceiling": _V2_AUTHORITY,
            "payload": _v2_clone(payload), "owner_map": sorted(_v2_clone(list(rows)), key=lambda row: row["field"]),
            "leaf_count": len(expected)}


def _v2_receipt_ref(controller: str, epoch: str) -> str:
    return "refs/implementaudit/continuity-receipts/" + controller + "/" + epoch


def _v2_receipt_token(value: object, controller: str, *, epoch: str | None = None,
                       nullable: bool = False) -> str | None:
    if value is None and nullable:
        return None
    _v2_require(type(value) is str and value.count("@") == 1, "receipt token must be exact ref@oid")
    ref, oid = value.split("@")
    _v2_digest(oid, "receipt token object", oid=True)
    prefix = "refs/implementaudit/continuity-receipts/" + controller + "/"
    _v2_require(ref.startswith(prefix), "receipt token controller scope mismatch")
    token_epoch = ref[len(prefix):]
    _v2_epoch(token_epoch)
    _v2_require(epoch is None or token_epoch == epoch, "receipt token epoch scope mismatch")
    return token_epoch


def _v2_continuity(value: object, controller: str) -> None:
    _v2_object(value, _V2_CONTINUITY_KEYS, "predecessor continuity")
    _v2_epoch(value["projection_generation_id"])
    number = _v2_epoch(value["continuity_epoch"])
    _v2_digest(value["invalidation_oid"], "predecessor invalidation", oid=True, nullable=number == 1)
    previous = _v2_receipt_token(value["predecessor_receipt_ref_oid"], controller, nullable=number == 1)
    _v2_require(previous is None or _v2_epoch(previous) < number, "predecessor receipt does not precede source epoch")
    if value["boundary"] == "ordinary-progress":
        # A receipted edit is not a native event or an admissible pending boundary.
        _v2_require(previous is not None and _v2_epoch(previous) + 1 == number
                    and (value["expected_receipt_schema"] == "implementaudit.continuity-receipt.v2"
                         or number >= 3)  # G0001 is initial; G0002 is the earliest migration.
                    and value["projection_generation_id"] == value["continuity_epoch"],
                    "ordinary progress requires an immediate typed predecessor")
    else:
        _v2_enum(value["boundary"], _V2_BOUNDARIES, "source continuity boundary")
    _v2_require(value["reconciled"] is True, "source reconciliation must be an explicit true fact")
    _v2_enum(value["expected_receipt_schema"], {"implementaudit.continuity-receipt.v2", "implementaudit.continuity-receipt.v3"}, "receipt schema")
    _v2_require(value["expected_receipt_ref"] == _v2_receipt_ref(controller, value["continuity_epoch"]), "receipt ref scope mismatch")


def _v2_transition(value: object, current: Mapping[str, object], controller: str,
                    receipt_oid: str | None = None) -> None:
    _v2_object(value, _V2_TRANSITION_KEYS, "successor transition")
    if value["transition_kind"] == "ordinary-progress":
        _v2_require(value["schema_version"] == "implementaudit.ordinary-progress-transition.v1"
                    and value["boundary"] == "ordinary-progress"
                    and current["expected_receipt_schema"] == "implementaudit.continuity-receipt.v3",
                    "ordinary progress requires a migrated predecessor and distinct provenance")
    elif value["transition_kind"] == "c02-correction":
        _v2_require(value["schema_version"] == _V2_C02_SCHEMA
                    and value["boundary"] == "erroneous-invalidation-correction"
                    and current["expected_receipt_schema"] == "implementaudit.continuity-receipt.v3",
                    "C02 requires its distinct owner transition and migrated predecessor")
    elif value["transition_kind"] == "native-resume":
        _v2_require(value["schema_version"] == _V2_NATIVE_RESUME_SCHEMA
                    and current["expected_receipt_schema"] == "implementaudit.continuity-receipt.v3",
                    "native resume requires the original native boundary and migrated predecessor")
        _v2_enum(value["boundary"], _V2_NATIVE_BOUNDARIES, "native resume boundary")
    else:
        _v2_require(value["schema_version"] == _V2_TRANSITION_SCHEMA and value["boundary"] == "canonical-state-rotation",
                    "successor schema/boundary mismatch")
        _v2_enum(value["transition_kind"], {"rotation", "recovery"}, "transition kind")
    _v2_require(value["reconciled"] is True, "transition reconciliation must be owner-supplied true")
    recovery = value["transition_kind"] == "recovery"
    _v2_require(value["predecessor_generation_id"] == current["projection_generation_id"]
                and value["predecessor_epoch"] == current["continuity_epoch"], "successor predecessor mismatch")
    for field, source in (("projection_generation_id", "projection_generation_id"), ("continuity_epoch", "continuity_epoch")):
        _v2_require(value[field] == _v2_next(current[source], 2 if recovery else 1), "successor skips or reuses a generation/epoch")
    _v2_require(value["failed_transition_epoch"] == (_v2_next(current["continuity_epoch"]) if recovery else None)
                and value["failed_projection_generation_id"] == (_v2_next(current["projection_generation_id"]) if recovery else None),
                "recovery lacks the exact separately recorded failed allocation")
    _v2_digest(value["invalidation_oid"], "successor invalidation", oid=True)
    _v2_require(value["invalidation_oid"] != current["invalidation_oid"], "successor reuses old invalidation")
    failed_receipt = value["failed_transition_receipt_ref_oid"]
    _v2_require(recovery or failed_receipt is None, "non-recovery transition cannot name a failed receipt")
    if failed_receipt is not None:
        _v2_receipt_token(failed_receipt, controller, epoch=value["failed_transition_epoch"])
        _v2_require(value["predecessor_receipt_ref_oid"] == failed_receipt,
                    "recovery predecessor is not the exact actual failed receipt token")
    else:
        _v2_receipt_token(value["predecessor_receipt_ref_oid"], controller, epoch=current["continuity_epoch"])
        if receipt_oid is not None:
            _v2_require(value["predecessor_receipt_ref_oid"] == receipt_oid, "successor fabricates/substitutes predecessor receipt")
    _v2_require(value["expected_receipt_ref"] == _v2_receipt_ref(controller, value["continuity_epoch"])
                and value["expected_receipt_schema"] == "implementaudit.continuity-receipt.v3", "successor receipt expectation mismatch")


def _v2_effective(body: Mapping[str, object]) -> dict[str, object]:
    source = body["transition"] if body["transition"] is not None else body["continuity"]
    return {key: _v2_clone(source[key]) for key in _V2_CONTINUITY_KEYS}


def _v2_render(body: Mapping[str, object], action: str, identity: Mapping[str, object]) -> bytes:
    current = _v2_effective(body)
    text = ("# IMPLEMENTAUDIT " + body["role"].title() + "\n\nCurrent epoch: " + current["continuity_epoch"]
            + "\nCanonical projection generation: " + current["projection_generation_id"]
            + "\n\n| Field | Value |\n|---|---|\n| Next action | " + action + " |\n\n"
            + "## Context epochs and instruction applicability\n\n"
            + "| Epoch | Boundary provenance | Established at | Repo identity | Reconciled | Notes |\n"
            + "|---|---|---|---|---|---|\n| " + current["continuity_epoch"] + " | " + current["boundary"]
            + " | not measured | `" + identity["candidate"] + "` / `" + identity["tree"]
            + "` | yes | exact source facts |\n\n```json\n")
    return text.encode("utf-8") + _v2_canonical(_v5_wire_body(body)) + b"\n```\n"


def _v2_load_body(raw: object, role: str) -> Mapping[str, object]:
    _v2_require(type(raw) is bytes and b"\r" not in raw and not raw.startswith(b"\xef\xbb\xbf"),
                "canonical source must be BOM-free UTF-8 LF bytes")
    try:
        text = raw.decode("utf-8", "strict")
    except UnicodeError as exc:
        raise ProjectionV2Error("canonical source is not UTF-8") from exc
    lines = text.split("\n")
    _v2_require(len(lines) == 19 and lines[15] == "```json" and lines[17:] == ["```", ""],
                "unsupported or incomplete canonical whole-file grammar")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            _v2_require(key not in result, "duplicate canonical JSON key")
            result[key] = value
        return result
    def forbidden(_):
        raise ProjectionV2Error("canonical JSON does not admit floats/constants")
    try:
        body = _v2_json_module.loads(lines[16], object_pairs_hook=unique, parse_float=forbidden, parse_constant=forbidden)
    except (ValueError, RecursionError) as exc:
        raise ProjectionV2Error("canonical JSON body is invalid") from exc
    _v2_object(body, _V2_BODY_KEYS | ({_V4_KEY} & set(body) if isinstance(body, dict) else set()), "canonical body")
    _v2_require(body.get(_V4_KEY, _V4_ENCODING) in (_V4_ENCODING, _V5_ENCODING), "UNKNOWN_PROTECTED_ROW_ENCODING: " + role)
    _v2_require(body["schema_version"] in (_V2_BODY_SCHEMA, _V3_BODY_SCHEMA) and body["role"] == role, "canonical schema/role mismatch")
    _v2_string(body["pair_id"], "pair identity")
    _v2_require(_v2_canonical(body).decode("utf-8") == lines[16], "JSON body is not canonical exact bytes")
    return body


def _v5_wire_body(body):
    if body.get(_V4_KEY) != _V5_ENCODING:
        return body
    wire = dict(body)
    for name, columns in _V5_ENVELOPES.items():
        value = body[name]
        if name == "transition" and value is None:
            continue
        _v2_object(value, set(columns), "compact " + name)
        wire[name] = [value[column] for column in columns]
    return wire


def _v5_envelope_charge(bodies):
    charge = 0
    for role, body in bodies.items():
        for name, columns in _V5_ENVELOPES.items():
            value = body[name]
            if name == "transition" and value is None:
                continue
            where = role + " /" + name
            _v2_require(type(value) is list and len(value) == len(columns), "PROTECTED_ENVELOPE_WIDTH: " + where)
            for column, item in zip(columns, value):
                _v2_require(type(item) is bool if column == "reconciled" else
                            type(item) is str or item is None and column in _V5_NULLABLE,
                            "PROTECTED_ENVELOPE_TYPE: " + where + "/" + column)
                charge += len(column) + 3
    return charge


def _v5_semantic_bodies(bodies):
    # Caller has charged both complete wire files and every expansion first.
    if bodies["STATE"].get(_V4_KEY) != _V5_ENCODING:
        return bodies
    return {role: dict(body, **{name: None if body[name] is None else dict(zip(columns, body[name]))
                               for name, columns in _V5_ENVELOPES.items()}) for role, body in bodies.items()}


def _v4_intake(bodies, wire_bytes, limit):
    # Absent profile keeps incumbent intake. Compact profiles charge all row and
    # envelope expansion before allocation; semantic validators remain unchanged.
    payload = {role: body["payload"] for role, body in bodies.items()}
    present = {_V4_KEY in body for body in bodies.values()}
    if present == {False}:
        return payload
    _v2_require(present == {True} and len({body[_V4_KEY] for body in bodies.values()}) == 1,
                "MIXED_PROTECTED_ROW_ENCODING")
    _v2_require(len({body["schema_version"] for body in bodies.values()}) == 1, "mixed canonical-pair v2/v3 bodies refused")
    for role, groups in _V2_GROUP_OWNERS.items():
        owners = dict(groups, native_guards=role + ".md", **{"native_episode": "R0033/continuity"} if role == "STATE" else {})
        found = payload[role]
        _v2_require(isinstance(found, Mapping) and set(groups) <= set(found) <= set(owners), "PROTECTED_GROUP_PLACEMENT: " + role)
        for name, group in found.items():
            _v2_require(isinstance(group, Mapping) and set(group) == {"owner", "value"} and group["owner"] == owners[name],
                        "PROTECTED_GROUP_OWNER: %s %s" % (role, name))
    lists, charge = [], wire_bytes
    if bodies["STATE"][_V4_KEY] == _V5_ENCODING:
        charge += _v5_envelope_charge(bodies)
    for role, group, sub, (columns, codes) in _V4_LISTS:
        rows, where = payload[role][group]["value"], "%s /payload/%s/value/" % (role, group)
        if sub:
            _v2_require(isinstance(rows, Mapping) and set(rows) == set(_V4_KINDS), "PROTECTED_ROW_REPRESENTATION: " + where)
            rows, where = rows[sub], where + sub + "/"
        _v2_require(type(rows) is list, "PROTECTED_ROW_REPRESENTATION: " + where)
        for index, row in enumerate(rows):
            at = where + str(index)
            _v2_require(type(row) is list, "PROTECTED_ROW_REPRESENTATION: " + at)
            _v2_require(len(row) == len(columns), "PROTECTED_ROW_WIDTH: " + at)
            for column, value in zip(columns, row):
                charge += len(column) + 3
                if column in codes:
                    _v2_require(type(value) is int and 0 <= value < len(codes[column]), "PROTECTED_COLUMN_CODE: " + at)
                    charge += len(codes[column][value]) + 2 - len(str(value))
                else:
                    _v2_require(type(value) is list and all(type(item) is str for item in value)
                                if column in ("evidence_refs", "supersedes") else
                                type(value) is str or value is None and column == "expires_at",
                                "PROTECTED_COLUMN_TYPE: " + at + " " + column)
            _v2_require(not sub or codes["kind"][row[1]] == _V4_KINDS[sub], "PROTECTED_TERMINAL_KIND: " + at)
        lists.append(rows)
    _v2_require(charge <= limit, "PROTECTED_EXPANSION_BOUND: %d > %d" % (charge, limit))
    expanded, lists = _v2_clone((payload, lists))   # one deep copy keeps the resolved lists inside it
    for rows, (_role, _group, _sub, (columns, codes)) in zip(lists, _V4_LISTS):
        rows[:] = [{c: codes[c][v] if c in codes else v for c, v in zip(columns, row)} for row in rows]
    _v2_require(_v2_canonical(encode_protected_rows_v1(expanded)) == _v2_canonical(payload), "NONCANONICAL_PROTECTED_ROW_ENCODING")
    return expanded


def encode_protected_rows_v1(payload):
    """Validated keyed payload -> columns-v1 wire; rechecks row keys and enums only."""
    wire = _v2_clone(payload)
    for role, group, sub, (columns, codes) in _V4_LISTS:
        rows = wire[role][group]["value"]
        rows = rows[sub] if sub else rows
        _v2_require(all(isinstance(row, Mapping) and set(row) == set(columns) for row in rows),
                    "PROTECTED_ROW_REPRESENTATION: " + group)
        _v2_require(all(row[c] in codes[c] for row in rows for c in codes), "PROTECTED_COLUMN_CODE: " + group)
        rows[:] = [[codes[c].index(row[c]) if c in codes else row[c] for c in columns] for row in rows]
    return wire


def _v2_history(value: object) -> None:
    for row in _v2_records(value, {"record_id", "record_kind", "owner", "status", "payload"}, "typed history"):
        _v2_enum(row["record_kind"], _V2_HISTORY_KINDS, "history kind")
        _v2_enum(row["owner"], _V2_OWNERS, "history owner")
        _v2_enum(row["status"], {"PRESERVED", "CLOSED", "SATISFIED", "EXPIRED", "SUPERSEDED"}, "history status")
        data = _v2_object(row["payload"], {"text", "evidence_refs", "original_scope", "current_applicability", "historical_refusal"}, "history payload")
        _v2_string(data["text"], "history text")
        _v2_strings(data["evidence_refs"], "history evidence")
        _v2_string(data["original_scope"], "history original scope")
        _v2_enum(data["current_applicability"], {"UNCHANGED", "INVALIDATED_CURRENT_USE"}, "history current applicability")
        _v2_string(data["historical_refusal"], "history refusal", nullable=data["current_applicability"] == "UNCHANGED")


def _v2_archive_pointer(row: object, controller: str) -> None:
    _v2_object(row, _V2_POINTER_KEYS, "typed archive pointer")
    _v2_require(row["schema_version"] == _V2_POINTER_SCHEMA and row["authority"] == "ARCHIVED_ONLY_HISTORY", "archive pointer authority/schema mismatch")
    _v2_enum(row["source_role"], {"STATE", "ROADMAP"}, "archive source role")
    _v2_enum(row["role"], {"STATE_PREIMAGE", "ROADMAP_PREIMAGE", "HISTORY_RECORD"}, "archive record role")
    _v2_enum(row["owner"], _V2_OWNERS, "archive record owner")
    _v2_string(row["record_id"], "archive record identity")
    _v2_epoch(row["preparation_generation_id"])
    _v2_require(row["archive_ref"] == "refs/implementaudit/state-archives/" + controller + "/" + row["preparation_generation_id"],
                "archive ref is not the exact prepared generation scope")
    for key in ("source_sha256", "record_sha256", "archive_manifest_sha256"):
        _v2_digest(row[key], key)
    for key in ("blob_oid", "archive_manifest_oid"):
        _v2_digest(row[key], key, oid=True)
    _v2_integer(row["source_bytes"], "archive source bytes", 1)
    if row["role"] == "HISTORY_RECORD":
        _v2_require(type(row["source_pointer"]) is str and _v2_re.fullmatch(r"/history/(?:0|[1-9][0-9]*)", row["source_pointer"]) is not None,
                    "history source pointer is not exact")
    else:
        _v2_require(row["role"] == row["source_role"] + "_PREIMAGE" and row["source_pointer"] == ""
                    and row["record_id"] == row["source_role"] + ".md" and row["owner"] == row["record_id"]
                    and row["record_sha256"] == row["source_sha256"], "whole-pair archive descriptor mismatch")


def _v3_is_group(row: object) -> bool:
    return isinstance(row, Mapping) and row.get("schema_version") == _V3_GROUP_SCHEMA


def _v3_archive_group(row: object, controller: str) -> None:
    """Structure only: parse never establishes a group; Expand over a verified archive does."""
    _v2_object(row, _V3_GROUP_KEYS, "typed archive group")
    _v2_require(row["schema_version"] == _V3_GROUP_SCHEMA and row["authority"] == "ARCHIVED_ONLY_HISTORY"
                and row["population"] == _V3_GROUP_POPULATION, "archive group authority/schema/population mismatch")
    _v2_epoch(row["preparation_generation_id"])
    _v2_require(row["archive_ref"] == "refs/implementaudit/state-archives/" + controller + "/" + row["preparation_generation_id"],
                "archive group ref is not the exact prepared generation scope")
    _v2_digest(row["archive_manifest_sha256"], "archive_manifest_sha256")
    _v2_digest(row["archive_manifest_oid"], "archive_manifest_oid", oid=True)
    _v2_integer(row["record_count"], "archive group record count", 2)


def _expand_archive_group_v1(group: Mapping[str, object], archived_preimage: Mapping[str, object]) -> list[dict[str, object]]:
    """Expand(group, verified archive source) -> the incumbent v2 pointer population.

    Pure: the caller must have verified the archive and supply its parsed source
    preimage. Direct population only; earlier archives are never reimported.
    Semantics are frozen for typed-archive-group.v1 by the committed golden
    fixtures/canonical-state-rotation/v3/expand-golden.json (source repo); changing any row
    requires a new group schema version, never a silent reader change.
    """
    controller = archived_preimage["payload"]["STATE"]["identity"]["value"]["controller_id"]
    _v3_archive_group(group, controller)
    _v2_require(group["preparation_generation_id"] == _v2_next(archived_preimage["current_continuity"]["projection_generation_id"]),
                "archive group generation is not the archived source's exact successor")
    population = archived_preimage["archive_population"]
    _v2_require(group["record_count"] == len(population), "archive group record count differs from the direct population")
    rows = [{**_v2_clone(entry), "schema_version": _V2_POINTER_SCHEMA, "archive_ref": group["archive_ref"],
             "archive_manifest_oid": group["archive_manifest_oid"], "archive_manifest_sha256": group["archive_manifest_sha256"],
             "preparation_generation_id": group["preparation_generation_id"], "authority": "ARCHIVED_ONLY_HISTORY"}
            for entry in population]
    _v2_require(len({(row["source_role"], row["source_pointer"]) for row in rows}) == len(rows), "duplicate direct archive member")
    for row in rows:
        _v2_archive_pointer(row, controller)
    return rows


def _v2_existing_archives(bodies: Mapping[str, object], controller: str) -> list[dict[str, object]]:
    schemas = {bodies[role]["schema_version"] for role in ("STATE", "ROADMAP")}
    _v2_require(len(schemas) == 1, "mixed canonical-pair v2/v3 bodies refused")
    grouped = schemas == {_V3_BODY_SCHEMA}
    population = {}
    for role in ("STATE", "ROADMAP"):
        rows = _v2_list(bodies[role]["archive_pointers"], "existing archives")
        seen = set()
        for row in rows:
            if grouped and _v3_is_group(row):
                _v3_archive_group(row, controller)
            else:
                _v2_archive_pointer(row, controller)
            identity = _v2_canonical(row)
            _v2_require(identity not in seen, "duplicate existing archive within one source")
            seen.add(identity)
            population[identity] = _v2_clone(row)
    if grouped:
        _v2_require(_v2_canonical(bodies["STATE"]["archive_pointers"]) == _v2_canonical(bodies["ROADMAP"]["archive_pointers"]),
                    "paired archive references disagree")
        group_refs = [row["archive_ref"] for row in population.values() if _v3_is_group(row)]
        _v2_require(group_refs, "v3 pair without an archive group refused")
        _v2_require(len(set(group_refs)) == len(group_refs), "conflicting archive groups for one archive")
        _v2_require(all(row["archive_ref"] not in group_refs for row in population.values() if not _v3_is_group(row)),
                    "archive represented both as a group and as expanded pointers")
    return [population[key] for key in sorted(population)]


def _v2_artifact_refs(bodies: Mapping[str, object], controller: str, current: Mapping[str, object]) -> list[dict[str, object]]:
    refs = {}
    roles = {"CONTINUITY_RECEIPT": [], "WORK_GRAPH": [], "EVIDENCE": []}
    for role in ("STATE", "ROADMAP"):
        for row in _v2_list(bodies[role]["artifact_refs"], "artifact declarations"):
            _v2_object(row, {"artifact_id", "owner", "role", "locator", "object_format"}, "artifact declaration")
            _v2_string(row["artifact_id"], "artifact identity")
            _v2_require(_v2_re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", row["artifact_id"]) is not None,
                        "artifact identity cannot form an exact owner field")
            _v2_require(row["artifact_id"] not in refs, "duplicate artifact declaration")
            _v2_enum(row["owner"], _V2_OWNERS, "artifact owner")
            _v2_enum(row["role"], set(roles), "artifact role")
            _v2_enum(row["object_format"], {"sha1", "sha256"}, "artifact object format")
            if row["role"] == "CONTINUITY_RECEIPT":
                _v2_require(row["owner"] == "claim-run.sh" and row["locator"] == current["expected_receipt_ref"], "receipt artifact owner/ref mismatch")
            else:
                _v2_safe_path(row["locator"])
                if row["role"] == "WORK_GRAPH":
                    _v2_require(row["owner"] == "WORK_GRAPH.json" and row["locator"] == "WORK_GRAPH.json", "WORK_GRAPH owner/locator mismatch")
            refs[row["artifact_id"]] = _v2_clone(row)
            roles[row["role"]].append(row["artifact_id"])
    _v2_require(len(roles["CONTINUITY_RECEIPT"]) == len(roles["WORK_GRAPH"]) == 1, "exactly one receipt and WORK_GRAPH dependency required")
    return [refs[key] for key in sorted(refs)]


def _v2_check_references(value: object, ids: set[str]) -> None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            if key == "evidence_refs":
                _v2_strings(child, "evidence references")
                _v2_require(set(child) <= ids, "undeclared evidence dependency")
            elif key in {"evidence_ref", "original_evidence_ref", "supported_evidence_ref"} and child is not None:
                _v2_require(type(child) is str and child in ids, "undeclared singular evidence dependency")
            _v2_check_references(child, ids)
    elif type(value) in (list, tuple):
        for child in value:
            _v2_check_references(child, ids)


def _v2_receipt(raw: bytes, current: Mapping[str, object], identity: Mapping[str, object],
                hashes: Mapping[str, str], action: str) -> None:
    _v2_require(type(raw) is bytes and raw.endswith(b"\n") and raw.count(b"\n") == 1 and b"\r" not in raw and b"\0" not in raw,
                "receipt is not exact single-LF native wire bytes")
    try:
        fields = raw[:-1].decode("utf-8", "strict").split("\t")
    except UnicodeError as exc:
        raise ProjectionV2Error("receipt is not UTF-8") from exc
    schema = current["expected_receipt_schema"]
    _v2_require(fields[0] == schema, "receipt schema changed")
    if schema == "implementaudit.continuity-receipt.v2":
        _v2_require(len(fields) == 12, "v2 receipt field population mismatch")
        _v2_digest(fields[2], "controller object", oid=True)
        _v2_require(fields[1] == identity["controller_id"] and fields[3] == identity["claim_id"]
                    and fields[4] == identity["candidate"] and fields[5] == identity["tree"]
                    and fields[6] == hashes["STATE"] and fields[7] == hashes["ROADMAP"]
                    and fields[8] == (current["invalidation_oid"] or "none") and fields[9] == current["boundary"]
                    and fields[10] == current["continuity_epoch"] and fields[11] == action, "v2 receipt source binding mismatch")
    else:
        _v2_require(len(fields) == 14, "v3 receipt field population mismatch")
        _v2_require(fields[1] == identity["controller_id"] and fields[2] == identity["claim_id"]
                    and fields[3] == identity["run_root_identity"] and fields[4] == current["continuity_epoch"]
                    and fields[5] == current["invalidation_oid"] and fields[8] == hashes["STATE"]
                    and fields[9] == hashes["ROADMAP"] and fields[12] == action
                    and fields[13] == current["predecessor_receipt_ref_oid"], "v3 receipt source binding mismatch")
        _v2_require(fields[6] == "refs/implementaudit/current-generations/" + identity["controller_id"],
                    "v3 receipt pointer ref role/controller mismatch")
        _v2_digest(fields[7], "v3 pointer object", oid=True)
        _v2_digest(fields[10], "v3 protected manifest")
        _v2_digest(fields[11], "v3 archive manifest")


def _v2_population(bodies: Mapping[str, object], raw: Mapping[str, bytes]) -> list[dict[str, object]]:
    whole, history = [], []
    for role in ("STATE", "ROADMAP"):
        common = {"source_role": role, "source_sha256": _v2_sha(raw[role]), "source_bytes": len(raw[role]), "blob_oid": _v2_blob(raw[role])}
        whole.append({**common, "role": role + "_PREIMAGE", "source_pointer": "", "record_id": role + ".md",
                      "record_sha256": common["source_sha256"], "owner": role + ".md"})
        for index, row in enumerate(bodies[role]["history"]):
            history.append({**common, "role": "HISTORY_RECORD", "source_pointer": "/history/" + str(index),
                            "record_id": row["record_id"], "record_sha256": _v2_sha(_v2_canonical(row)), "owner": row["owner"]})
    return whole + history



# Generated unchanged from the existing R0033 frozen export contract.
NATIVE_EPISODE_CONTRACT_SHA256 = 'cc2e4ae5639abb6d4636bcb95f70b2f0f0b1ba6d288e11a223cec10151277515'
# Exact earlier generations stay readable for exports outside their successors' additions.
NATIVE_EPISODE_HISTORICAL_CONTRACTS = {'17a0b4f6ee7590f010d43fe267d25af52c946111a298653e321767beae2088bb':
    ('codex-app-server-stable-owned-stdio-window-v2',)}
def _v2_validate_native_export(value):
    import hashlib, json, re
    from datetime import datetime
    _v2_require(type(value) is dict and value.get("schema") ==
                "implementaudit.native-episode-export.v1", "native export profile required")
    MAX_TOTAL = 2 * 1024 * 1024

    def require(condition, reason):
        if not condition:
            raise ValueError(reason)

    def canonical(value):
        return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()

    def digest(raw):
        return hashlib.sha256(raw).hexdigest()

    def closed(value, keys, reason):
        require(isinstance(value, dict) and set(value) == set(keys), reason)
        return value

    def before(first, second):
        require(datetime.fromisoformat(first['timestamp'].replace('Z', '+00:00')) < datetime.fromisoformat(second['timestamp'].replace('Z', '+00:00')), 'OBSERVATION_ORDER')
        if first['path'] == second['path']:
            require(first['locator']['offset'] + first['locator']['bytes'] <= second['locator']['offset'], 'SOURCE_RECORD_ORDER')

    NONPROTECTED_PROFILE = 'codex-app-bounded-public-nonprotected-v1'

    OWNED_STDIO_PROFILE = 'codex-app-server-0.153.4-owned-stdio-candidate-v1'

    WINDOW_PROFILE_V2 = 'codex-app-server-stable-owned-stdio-window-v2'

    def _episode_export_pin(value):
        closed(value, ('path', 'bytes', 'sha256'), 'EPISODE_EXPORT_PIN_SHAPE')
        require(isinstance(value['path'], str) and 0 < len(value['path']) <= 4096 and (type(value['bytes']) is int) and (0 < value['bytes'] <= MAX_TOTAL) and isinstance(value['sha256'], str) and re.fullmatch('[0-9a-f]{64}', value['sha256']), 'EPISODE_EXPORT_PIN_BINDING')

    def _episode_export_scope(value):
        require(isinstance(value, list) and len(value) <= 4096, 'EPISODE_EXPORT_SCOPE_BOUND')
        seen = set()
        for row in value:
            closed(row, ('id', 'version', 'kind'), 'EPISODE_EXPORT_SCOPE_SHAPE')
            require(isinstance(row['id'], str) and 0 < len(row['id']) <= 256 and (row['id'] not in seen) and (type(row['version']) is int) and (row['version'] > 0) and (row['kind'] in ('COMPLETED_RESUMED_BOUNDARY', 'AMBIGUOUS_MARKER_GROUP', 'UNRESOLVED_RESUME_OBSERVATION', 'UNRESOLVED_SIGNAL')), 'EPISODE_EXPORT_SCOPE_BINDING')
            seen.add(row['id'])

    def _episode_export_path(value):
        require(isinstance(value, str) and 0 < len(value) <= 4096 and ('\x00' not in value) and (re.match('^(?:[A-Za-z]:[\\\\/]|/[^/])', value) is not None) and all((part not in ('.', '..') and '~' not in part for part in re.split('[\\\\/]', value))), 'EPISODE_EXPORT_SOURCE_PATH')

    def _episode_export_physical(value):
        closed(value, ('device', 'inode'), 'EPISODE_EXPORT_SOURCE_PHYSICAL_SHAPE')
        require(all((type(item) is int and item > 0 for item in value.values())), 'EPISODE_EXPORT_SOURCE_PHYSICAL_BINDING')

    def _episode_export_locator(value):
        closed(value, ('offset', 'bytes', 'sha256', 'embedded_ordinal', 'physical_line'), 'EPISODE_EXPORT_SOURCE_LOCATOR_SHAPE')
        require(type(value['offset']) is int and value['offset'] >= 0 and (type(value['bytes']) is int) and (0 < value['bytes'] <= 256 * 1024) and isinstance(value['sha256'], str) and re.fullmatch('[0-9a-f]{64}', value['sha256']) and (type(value['embedded_ordinal']) is int) and (value['embedded_ordinal'] >= 0) and (value['physical_line'] is None or (type(value['physical_line']) is int and value['physical_line'] > 0)), 'EPISODE_EXPORT_SOURCE_LOCATOR_BINDING')

    def _episode_export_source(value, role, episode, opening_digest):
        closed(value, ('path', 'physical', 'metadata', 'metadata_payload_digest', 'history_start_ordinal', 'allowed_ranges', 'canonical_open_binding_digest'), 'EPISODE_EXPORT_SOURCE_SHAPE')
        _episode_export_path(value['path'])
        _episode_export_physical(value['physical'])
        _episode_export_locator(value['metadata'])
        identity = episode['parent_identity'] if role == 'parent' else episode['actual_child_identity']
        require(value['path'].endswith('-' + identity['thread_id'] + '.jsonl') and value['metadata']['offset'] == value['metadata']['embedded_ordinal'] == 0 and (value['metadata']['physical_line'] == 1) and (value['history_start_ordinal'] == (0 if role == 'parent' else 1)) and (value['canonical_open_binding_digest'] == opening_digest) and isinstance(value['metadata_payload_digest'], str) and re.fullmatch('[0-9a-f]{64}', value['metadata_payload_digest']), 'EPISODE_EXPORT_SOURCE_IDENTITY_BINDING')
        ranges = value['allowed_ranges']
        require(isinstance(ranges, list) and 0 < len(ranges) <= 64, 'EPISODE_EXPORT_SOURCE_RANGE_BOUND')
        end = 0
        for window in ranges:
            closed(window, ('offset', 'bytes'), 'EPISODE_EXPORT_SOURCE_RANGE_SHAPE')
            require(type(window['offset']) is int and window['offset'] == end and (type(window['bytes']) is int) and (0 < window['bytes'] <= MAX_TOTAL), 'EPISODE_EXPORT_SOURCE_RANGE_BINDING')
            end += window['bytes']
        require(value['metadata']['bytes'] <= end <= 64 * MAX_TOTAL, 'EPISODE_EXPORT_SOURCE_RANGE_BOUND')
        return end

    def _episode_export_route_binding(owner, episode):
        route = closed(owner['canonical_route'], ('controller_id', 'controller_record_oid', 'ref', 'record_oid',
            'record_identity', 'decision', 'classification', 'route_transaction_id', 'obligation_id', 'route_state'),
            'EPISODE_EXPORT_CANONICAL_ROUTE_SHAPE')
        scope = closed(owner['host_and_scope'], ('host_id', 'host_session_id', 'host_binding_generation', 'host_correlation_id',
            'continuity_generation', 'continuity_receipt', 'obligation_id', 'route_transaction_id', 'controller_id',
            'claim_id', 'explicit_run_root'), 'EPISODE_EXPORT_HOST_SCOPE_SHAPE')
        require(isinstance(route['controller_id'], str) and re.fullmatch('[a-z0-9][a-z0-9-]{0,47}', route['controller_id']) and
            route['ref'] == 'refs/implementaudit/route-decisions/' + route['controller_id'] and
            all(isinstance(route[key], str) and re.fullmatch('[0-9a-f]{40}(?:[0-9a-f]{24})?', route[key])
                for key in ('controller_record_oid', 'record_oid')) and route['decision'] == 'REQUIRED' and
            route['classification'] in ('MECHANICALLY_REQUIRED', 'JUDGEMENT_REQUIRED') and
            route['route_state'] in ('OPEN', 'RETURNED', 'SATISFIED'), 'EPISODE_EXPORT_CANONICAL_ROUTE_BINDING')
        for item in (route['record_identity'], route['route_transaction_id'], route['obligation_id'], scope['host_correlation_id']):
            require(isinstance(item, str) and re.fullmatch('sha256:[0-9a-f]{64}', item), 'EPISODE_EXPORT_ROUTE_DIGEST_SHAPE')
        require(all(scope[key] == route[key] for key in ('controller_id', 'route_transaction_id', 'obligation_id')) and
            scope['host_id'] == 'codex' and scope['host_session_id'] == episode['parent_identity']['thread_id'] and
            all(isinstance(scope[key], str) and re.fullmatch('G[0-9A-F]{4}', scope[key])
                for key in ('host_binding_generation', 'continuity_generation')) and
            isinstance(scope['claim_id'], str) and re.fullmatch('[0-9a-f]{32}', scope['claim_id']),
            'EPISODE_EXPORT_ROUTE_SCOPE_BINDING')
        receipt_prefix = 'refs/implementaudit/continuity-receipts/' + scope['controller_id'] + '/' + scope['continuity_generation'] + '@'
        require(isinstance(scope['continuity_receipt'], str) and
            re.fullmatch(re.escape(receipt_prefix) + '[0-9a-f]{40}(?:[0-9a-f]{24})?', scope['continuity_receipt']),
            'EPISODE_EXPORT_CONTINUITY_RECEIPT_BINDING')
        _episode_export_path(scope['explicit_run_root'])

    def _episode_export_code_pins(pins):
        required = {'implementaudit/SKILL.md', 'audit-state/SKILL.md',
            'implementaudit/references/child-agents.md', 'implementaudit/references/continuity.md'}
        required.update('implementaudit/scripts/' + name for name in (
            'compaction-audit-pending.py', 'compaction-result-observation.py',
            'compaction-source-owner-codex-app.py', 'codex-recovery-native-reader.py',
            'bounded_file_custody.py', 'bounded_native_reader.py', 'bounded_source_owner.py',
            'host-session-binding.py', 'route-transaction.py',
            'compaction-prior-protocol.py', 'compaction-prior-mcp.py'))
        require(type(pins) is dict and len(pins) == len(required) and
            all(type(key) is str and 0 < len(key) <= 256 and type(item) is str and
                re.fullmatch('[0-9a-f]{64}', item) for key, item in pins.items()),
            'EPISODE_EXPORT_CODE_PIN_SHAPE')
        normalized = {key.replace('\\', '/') for key in pins}
        require(normalized == required and len(normalized) == len(pins), 'EPISODE_EXPORT_CODE_PIN_POPULATION')

    def validate_frozen_episode_export_v1(value):
        if isinstance(value, dict) and value.get('schema') == 'implementaudit.ordinary-episode-export.v1':
            return validate_ordinary_episode_export_v1(value)
        'Validate a captured projection only. No filesystem, native RPC or refresh.\n\n    This function does not authenticate caller-authored facts. The collector\n    must separately pin this owner and the fixed producer acquisition path.\n    '
        closed(value, ('schema', 'status', 'reason_code', 'owner', 'episode', 'pending', 'lifecycle', 'occurrences', 'custody', 'export_digest', 'authority_ceiling'), 'EPISODE_EXPORT_SHAPE')
        require(len(canonical(value)) <= MAX_TOTAL and value['schema'] == 'implementaudit.native-episode-export.v1' and (value['authority_ceiling'] == 'NONE') and (value['status'] in ('AVAILABLE', 'UNAVAILABLE')), 'EPISODE_EXPORT_BOUND')
        require(value['export_digest'] == digest(canonical({key: item for key, item in value.items() if key != 'export_digest'})), 'EPISODE_EXPORT_DIGEST')
        if value['status'] == 'UNAVAILABLE':
            require(value['reason_code'] in ('FIXED_SELECTION_UNBOUND', 'CANONICAL_EPISODE_ABSENT', 'PENDING_STATE_ABSENT', 'SELECTED_ASSIGNMENT_ABSENT', 'ADMITTED_JOIN_ABSENT') and all((value[key] is None for key in ('owner', 'episode', 'pending', 'lifecycle', 'occurrences', 'custody'))), 'EPISODE_EXPORT_ABSENCE_SHAPE')
            return value
        require(value['reason_code'] is None, 'EPISODE_EXPORT_PRESENT_REASON')
        owner = closed(value['owner'], ('profile_id', 'issuer_id', 'policy_digest', 'code_pins', 'canonical_opening_digest', 'canonical_route', 'host_and_scope'), 'EPISODE_EXPORT_OWNER_SHAPE')
        issuers = {NONPROTECTED_PROFILE: 'codex-app-canonical-episode-public-source-v1', OWNED_STDIO_PROFILE: 'codex-owned-stdio-canonical-episode-public-source-v1', WINDOW_PROFILE_V2: 'codex-owned-stdio-canonical-episode-public-source-v1'}
        require(owner['profile_id'] in issuers and owner['issuer_id'] == issuers[owner['profile_id']], 'EPISODE_EXPORT_OWNER_BINDING')
        _episode_export_code_pins(owner['code_pins'])
        episode = closed(value['episode'], ('parent_identity', 'actual_child_identity', 'assignment_identity', 'obligation_digest', 'observation_id', 'covered_boundary_versions', 'result_digest', 'acceptance_digest', 'Q_digest', 'E_digest'), 'EPISODE_EXPORT_EPISODE_SHAPE')
        parent = closed(episode['parent_identity'], ('thread_id', 'agent_path'), 'EPISODE_EXPORT_PARENT_SHAPE')
        child = closed(episode['actual_child_identity'], ('thread_id', 'parent_thread_id', 'agent_path'), 'EPISODE_EXPORT_CHILD_SHAPE')
        require(all((isinstance(item, str) and 0 < len(item) <= 256 for item in (*parent.values(), *child.values()))) and child['parent_thread_id'] == parent['thread_id'] and (child['thread_id'] != parent['thread_id']) and child['agent_path'].startswith(parent['agent_path'] + '/'), 'EPISODE_EXPORT_PARENT_CHILD_BINDING')
        _episode_export_route_binding(owner, episode)
        require(isinstance(owner['canonical_opening_digest'], str) and re.fullmatch('sha256:[0-9a-f]{64}', owner['canonical_opening_digest']), 'EPISODE_EXPORT_CANONICAL_OPENING_DIGEST')
        for item in (owner['policy_digest'], *(episode[key] for key in ('assignment_identity', 'obligation_digest', 'observation_id', 'result_digest', 'acceptance_digest', 'Q_digest', 'E_digest'))):
            require(isinstance(item, str) and re.fullmatch('[0-9a-f]{64}', item), 'EPISODE_EXPORT_DIGEST_SHAPE')
        _episode_export_scope(episode['covered_boundary_versions'])
        require(episode['covered_boundary_versions'] and all((row['kind'] == 'COMPLETED_RESUMED_BOUNDARY' for row in episode['covered_boundary_versions'])), 'EPISODE_EXPORT_REAL_BOUNDARY_REQUIRED')
        pending = closed(value['pending'], ('revision', 'observations', 'assignment_scope', 'covered_scope', 'pending_scope'), 'EPISODE_EXPORT_PENDING_SHAPE')
        require(type(pending['revision']) is int and pending['revision'] >= 0 and isinstance(pending['observations'], list) and (len(pending['observations']) <= 4096), 'EPISODE_EXPORT_PENDING_BOUND')
        for field in ('assignment_scope', 'covered_scope', 'pending_scope'):
            _episode_export_scope(pending[field])
        require(pending['covered_scope'] == episode['covered_boundary_versions'] and all((row in pending['assignment_scope'] for row in pending['covered_scope'])), 'EPISODE_EXPORT_COVERAGE_BINDING')
        observations = {}
        for row in pending['observations']:
            closed(row, ('id', 'kind', 'version', 'consumed_version', 'assignment_children'), 'EPISODE_EXPORT_PENDING_ROW_SHAPE')
            _episode_export_scope([{key: row[key] for key in ('id', 'kind', 'version')}])
            require(row['id'] not in observations and type(row['consumed_version']) is int and (0 <= row['consumed_version'] <= row['version']) and isinstance(row['assignment_children'], list) and (len(row['assignment_children']) <= 64) and (len(set(row['assignment_children'])) == len(row['assignment_children'])) and all((isinstance(item, str) and item for item in row['assignment_children'])), 'EPISODE_EXPORT_PENDING_ROW_BINDING')
            observations[row['id']] = row
        require(all(row['id'] in observations and observations[row['id']]['kind'] == row['kind'] and
            observations[row['id']]['version'] >= row['version'] for row in pending['assignment_scope']),
            'EPISODE_EXPORT_ASSIGNED_OBSERVATION_BINDING')
        require(pending['pending_scope'] == [{key: row[key] for key in ('id', 'version', 'kind')} for row in pending['observations'] if row['version'] > row['consumed_version']] and all((row['id'] in observations and observations[row['id']]['consumed_version'] >= row['version'] for row in pending['covered_scope'])), 'EPISODE_EXPORT_CONSUMPTION_BINDING')
        lifecycle = closed(value['lifecycle'], ('result', 'acceptance', 'join', 'h0', 'source_terminal_release'), 'EPISODE_EXPORT_LIFECYCLE_SHAPE')
        require(lifecycle['result'] == {'status': 'SUCCEEDED', 'return_digest': episode['result_digest']} and lifecycle['acceptance'] == {'status': 'ACCEPTED_EXACT_RESULT', 'digest': episode['acceptance_digest']} and (lifecycle['join'] == {'status': 'JOINED_EVIDENCE_ONLY', 'covered': episode['covered_boundary_versions'], 'pending_consumed': True}), 'EPISODE_EXPORT_RESULT_ACCEPTANCE_JOIN_BINDING')
        h0 = closed(lifecycle['h0'], ('status', 'stage_receipts'), 'EPISODE_EXPORT_H0_SHAPE')
        require(h0['status'] in ('NOT_RECORDED', 'RECORDED') and isinstance(h0['stage_receipts'], dict) and (set(h0['stage_receipts']) == (set() if h0['status'] == 'NOT_RECORDED' else {'LOAD', 'USE', 'DISPOSE'})) and all((isinstance(item, str) and re.fullmatch('sha256:[0-9a-f]{64}', item) for item in h0['stage_receipts'].values())) and (len(set(h0['stage_receipts'].values())) == len(h0['stage_receipts'])), 'EPISODE_EXPORT_H0_BINDING')
        release = closed(lifecycle['source_terminal_release'], ('status', 'digest'), 'EPISODE_EXPORT_RELEASE_SHAPE')
        require(release['status'] == 'SOURCE_OWNER_VALIDATED' and isinstance(release['digest'], str) and re.fullmatch('[0-9a-f]{64}', release['digest']), 'EPISODE_EXPORT_RELEASE_BINDING')
        occurrences = closed(value['occurrences'], ('schema', 'observation_id', 'actual_child_identity', 'covered_boundary_versions', 'source_cutoff', 'occurrences', 'authority_ceiling'), 'EPISODE_EXPORT_OCCURRENCES_SHAPE')
        require(occurrences['schema'] == 'implementaudit.compaction-selected-occurrences.v1' and occurrences['observation_id'] == episode['observation_id'] and (occurrences['actual_child_identity'] == child) and (occurrences['covered_boundary_versions'] == episode['covered_boundary_versions']) and (occurrences['authority_ceiling'] == 'NONE') and isinstance(occurrences['occurrences'], list) and (3 <= len(occurrences['occurrences']) <= 256), 'EPISODE_EXPORT_OCCURRENCES_BINDING')
        for row in occurrences['occurrences']:
            closed(row, ('population', 'attempt_class', 'semantic', 'observation_id', 'completion', 'records'), 'EPISODE_EXPORT_OCCURRENCE_SHAPE')
            require((row['population'], row['attempt_class'], row['semantic']) in {('CURRENT', 'ORIGINAL', semantic) for semantic in ('LOAD', 'EXCHANGE', 'BIND')} | {('PRIOR', 'ORIGINAL', semantic) for semantic in ('LOAD', 'EXCHANGE', 'BIND')} | {('PRIOR', 'RETRY', 'BIND')} and row['completion'] == 'COMPLETED' and isinstance(row['observation_id'], str) and re.fullmatch('[0-9a-f]{64}', row['observation_id']), 'EPISODE_EXPORT_OCCURRENCE_CLASSIFICATION')
            closed(row['records'], ('call', 'result'), 'EPISODE_EXPORT_OCCURRENCE_PAIR')
            require(all((isinstance(row['records'][part], dict) and row['records'][part] for part in ('call', 'result'))), 'EPISODE_EXPORT_OCCURRENCE_COMPLETION')
            for pin in row['records'].values():
                closed(pin, ('path', 'physical', 'role', 'locator', 'timestamp', 'message_or_call_id'), 'EPISODE_EXPORT_RECORD_PIN_SHAPE')
                locator = closed(pin['locator'], ('offset', 'bytes', 'sha256', 'embedded_ordinal', 'physical_line'), 'EPISODE_EXPORT_RECORD_LOCATOR_SHAPE')
                physical = closed(pin['physical'], ('device', 'inode'), 'EPISODE_EXPORT_RECORD_PHYSICAL_SHAPE')
                require(pin['role'] == 'child' and isinstance(pin['path'], str) and (0 < len(pin['path']) <= 4096) and all((type(item) is int and item >= 0 for item in physical.values())) and (type(locator['offset']) is int) and (locator['offset'] >= 0) and (type(locator['bytes']) is int) and (0 < locator['bytes'] <= 256 * 1024) and (type(locator['embedded_ordinal']) is int) and (locator['embedded_ordinal'] >= 1) and (locator['physical_line'] is None or (type(locator['physical_line']) is int and locator['physical_line'] >= 1)) and isinstance(locator['sha256'], str) and re.fullmatch('[0-9a-f]{64}', locator['sha256']) and all((isinstance(pin[key], str) and pin[key] for key in ('timestamp', 'message_or_call_id'))), 'EPISODE_EXPORT_RECORD_PIN_BINDING')
            before(row['records']['call'], row['records']['result'])
        require({row['semantic'] for row in occurrences['occurrences'] if row['population'] == 'CURRENT'} == {'LOAD', 'EXCHANGE', 'BIND'} and all((row['observation_id'] == episode['observation_id'] for row in occurrences['occurrences'] if row['population'] == 'CURRENT')), 'EPISODE_EXPORT_CURRENT_OCCURRENCES')
        custody = closed(value['custody'], ('candidate', 'qualification', 'episode', 'attestation', 'source_cutoffs'), 'EPISODE_EXPORT_CUSTODY_SHAPE')
        for key in ('candidate', 'qualification', 'episode', 'attestation'):
            _episode_export_pin(custody[key])
        require(custody['qualification']['sha256'] == episode['Q_digest'] and custody['episode']['sha256'] == episode['E_digest'], 'EPISODE_EXPORT_CUSTODY_BINDING')
        cuts = closed(custody['source_cutoffs'], ('parent', 'child', 'compaction_cutoff', 'hold_history'), 'EPISODE_EXPORT_CUTOFF_SHAPE')
        parent_limit = _episode_export_source(cuts['parent'], 'parent', episode, owner['canonical_opening_digest'])
        child_limit = _episode_export_source(cuts['child'], 'child', episode, owner['canonical_opening_digest'])
        require(cuts['parent']['path'] != cuts['child']['path'] and cuts['parent']['physical'] != cuts['child']['physical'], 'EPISODE_EXPORT_SOURCE_PHYSICAL_ALIAS')
        compact = closed(cuts['compaction_cutoff'], ('path', 'task_id', 'session_id', 'sessions_root', 'physical', 'session_meta_sha256', 'prefix_bytes', 'prefix_sha256', 'provenance', 'native_producer_runtime_equivalence'), 'EPISODE_EXPORT_COMPACTION_CUTOFF_SHAPE')
        _episode_export_path(compact['sessions_root'])
        _episode_export_physical(compact['physical'])
        root = compact['sessions_root'].replace('\\', '/').rstrip('/') + '/'
        require(compact['path'] == cuts['parent']['path'] and compact['physical'] == cuts['parent']['physical'] and (compact['task_id'] == compact['session_id'] == parent['thread_id']) and all((cuts[role]['path'].replace('\\', '/').startswith(root) for role in ('parent', 'child'))) and (compact['session_meta_sha256'] == cuts['parent']['metadata']['sha256']) and (type(compact['prefix_bytes']) is int) and (cuts['parent']['metadata']['bytes'] <= compact['prefix_bytes'] <= parent_limit) and isinstance(compact['prefix_sha256'], str) and re.fullmatch('[0-9a-f]{64}', compact['prefix_sha256']) and (compact['provenance'] == 'HOST_STORE_OWNER_REGISTERED_PHYSICAL_NATIVE_SESSION_PREFIX') and (compact['native_producer_runtime_equivalence'] == 'UNVERIFIED'), 'EPISODE_EXPORT_COMPACTION_CUTOFF_BINDING')
        held = closed(cuts['hold_history'], ('path', 'physical', 'prefix_bytes', 'prefix_sha256', 'physical_records', 'history_start_ordinal', 'host_producer_authenticated', 'original_bind'), 'EPISODE_EXPORT_HOLD_CUTOFF_SHAPE')
        _episode_export_physical(held['physical'])
        require(held == occurrences['source_cutoff'] and held['path'] == cuts['child']['path'] and (held['physical'] == cuts['child']['physical']) and (type(held['prefix_bytes']) is int) and (cuts['child']['metadata']['bytes'] < held['prefix_bytes'] <= min(MAX_TOTAL, child_limit)) and isinstance(held['prefix_sha256'], str) and re.fullmatch('[0-9a-f]{64}', held['prefix_sha256']) and (type(held['physical_records']) is int) and (held['physical_records'] >= 2) and (held['history_start_ordinal'] == 1) and (held['host_producer_authenticated'] is False), 'EPISODE_EXPORT_FIXED_CUTOFF_BINDING')
        current_rows = [row for row in occurrences['occurrences'] if row['population'] == 'CURRENT']
        require(len(current_rows) == 3 and held['original_bind'] == next((row['records'] for row in current_rows if row['semantic'] == 'BIND')), 'EPISODE_EXPORT_ORIGINAL_BIND_CUTOFF')
        offsets = set()
        ordered_records = []
        for row in occurrences['occurrences']:
            for pin in row['records'].values():
                locator = pin['locator']
                require(pin['path'] == held['path'] and pin['physical'] == held['physical'] and (cuts['child']['metadata']['bytes'] <= locator['offset']) and (locator['offset'] + locator['bytes'] <= held['prefix_bytes']) and (locator['embedded_ordinal'] < held['physical_records']) and (locator['physical_line'] in (None, locator['embedded_ordinal'] + 1)) and (locator['offset'] not in offsets), 'EPISODE_EXPORT_OCCURRENCE_SOURCE_RANGE_OR_IDENTITY')
                offsets.add(locator['offset'])
                ordered_records.append(pin)
        ordered_records.sort(key=lambda pin: pin['locator']['offset'])
        for prior, current in zip(ordered_records, ordered_records[1:]):
            before(prior, current)
            require(prior['locator']['embedded_ordinal'] < current['locator']['embedded_ordinal'],
                'EPISODE_EXPORT_RECORD_ORDINAL_ORDER')
        return value
    return validate_frozen_episode_export_v1(value)


# Additive historical mechanical profile. Its source hash is an independently
# reviewed CAP writer identity, never a manifest or a caller-selected evaluator.
NATIVE_CHECKPOINT_WRITER_SHA256 = '4337c48a50bb96b7a96394758b75e92bf72ee36aa91eeb9b15071e7f882c2b2e'
NATIVE_CHECKPOINT_HISTORICAL_WRITERS = ('8179efcd7ee6fbda6d1655918f8944a1b92ffd9563c9d806d6c385bcd54c942e',)
NATIVE_CHECKPOINT_PROFILE = 'implementaudit.protected-native-checkpoints-reference.v1'
NATIVE_CHECKPOINT_COMPACT_PROFILE = 'implementaudit.protected-native-checkpoints-reference.v2'
NATIVE_CHECKPOINT_FILES = {name: ('dg18-native-' + name.lower(), 'native-' + name.lower() + '.json')
                         for name in ('export', 'capture', 'facts', 'W0', 'K1', 'K2', 'K3')}


def read_retained_dg18_discharge_v1(claim, context, denial_oid):
    """Receive one completed D obligation, without live native/store currentness.

    The canonical denial ref remains present. This pure historical proof only
    discharges that original operation; ordinary CLAIM admission/CAS guards
    still govern every new writer and no native sender permission is returned.
    """
    import hashlib
    repo = context['repo']
    ref = 'refs/implementaudit/dg18-maintenance-denials/' + context['controller']
    def blob(oid):
        _v2_require(type(oid) is str and len(oid) == 40 and
            all(c in '0123456789abcdef' for c in oid) and
            claim.git(repo, 'cat-file', '-t', oid).strip() == b'blob' and
            0 < int(claim.git(repo, 'cat-file', '-s', oid)) <= 2 * 1024 * 1024,
            'discharge retained blob bound')
        claim.require_anchor(context, oid)
        return claim.read_blob(repo, oid)
    _v2_require(claim.read_ref(repo, ref) == denial_oid, 'discharge discovery changed')
    terminal = claim.decode_json(blob(denial_oid))
    if terminal.get('schema') == 'implementaudit.dg18-maintenance-denial.v1':
        return None
    _v2_object(terminal, {'schema','authority_ceiling','original_denial_oid','operation','release_record'}, 'discharge terminal')
    _v2_require(terminal['schema'] == 'implementaudit.dg18-maintenance-denial.v2' and
        terminal['authority_ceiling'] == 'NONE', 'discharge terminal authority')
    original = claim.decode_json(blob(terminal['original_denial_oid']))
    _v2_object(original, {'schema','authority_ceiling','operation_id','owner','original_w0','selection_sha256',
        'writer_sha256','original_R0','controller_oid','w0_digest'}, 'discharge original denial')
    _v2_require(original['schema'] == 'implementaudit.dg18-maintenance-denial.v1' and
        original['authority_ceiling'] == 'NONE', 'discharge original denial authority')
    operation = terminal['operation']
    _v2_object(operation, {'schema','registry_id','operation_id','owner','writer_sha256','selection_sha256',
        'original_w0','state','history','governor_context_evidence','delegated_cause','effect_entitlement',
        'interval_guard','authority_ceiling','record_digest','health_spend','effects'}, 'discharge operation')
    _v2_require(type(operation) is dict and operation.get('schema') == 'implementaudit.dg18-maintenance-operation.v5' and
        operation.get('state') == 'D_HELD' and operation.get('authority_ceiling') == operation.get('effect_entitlement') == 'NONE' and
        operation['registry_id'] == 'DG18-POST-D-MAINTENANCE' and operation['interval_guard'] == 'NOT_IMPLEMENTED' and
        operation['governor_context_evidence'] == operation['delegated_cause'] == 'UNPROVED' and
        operation.get('writer_sha256') == NATIVE_CHECKPOINT_WRITER_SHA256 and
        operation.get('record_digest') == _v2_sha(_v2_canonical({k:v for k,v in operation.items() if k != 'record_digest'})),
        'discharge operation authority or identity')
    _v2_require(all(operation[key] == original[key] for key in
        ('operation_id','original_w0','selection_sha256','writer_sha256')) and
        operation['owner'] == original['owner']['pending_owner'], 'discharge original operation changed')
    owner = original['owner']
    _v2_object(owner, {'repository','controller','claim_id','run_root_identity','explicit_run_root','pending_owner'}, 'discharge canonical owner')
    _v2_require(operation['operation_id'] == 'sha256:' + _v2_sha(_v2_canonical({key:operation[key] for key in
        ('registry_id','owner','writer_sha256','selection_sha256','original_w0')})) and
        type(operation['history']) is list and [row.get('state') for row in operation['history']] ==
        ['ARMED','C_JOINED','D_HELD'], 'discharge original operation history')
    _v2_require(owner['repository'] == str(repo) and owner['controller'] == context['controller'] and
        owner['claim_id'] == context['claim_id'] and owner['explicit_run_root'] == str(context['run_root']),
        'discharge canonical owner changed')
    cells = operation.get('effects')
    _v2_require(type(cells) is list and 1 <= len(cells) <= 7, 'discharge cell bound')
    order = ('B1_BOUND','HEALTH_PROVED','ROTATION_SPENT','ROTATED','RECEIVED','AUDIT_READY','RELEASED')
    kinds = [cell.get('kind') for cell in cells]
    _v2_require(len(set(kinds)) == len(kinds) and all(k in order for k in kinds) and
        kinds == list(order), 'discharge cell order')
    for cell in cells:
        _v2_object(cell, {'schema','kind','operation_id','original_w0_sha256','k3_sha256','selection_sha256',
            'pending_before_sha256','pending_before_revision','operands','authority_ceiling','record_digest'}, 'discharge cell')
        _v2_require(cell['schema'] == 'implementaudit.dg18-maintenance-effect.v1' and
            cell.get('authority_ceiling') == 'NONE' and cell.get('operation_id') == operation['operation_id'] and
            cell.get('selection_sha256') == operation['selection_sha256'] and cell.get('original_w0_sha256') ==
            operation['original_w0']['sha256'] and cell.get('record_digest') == _v2_sha(_v2_canonical(
            {k:v for k,v in cell.items() if k != 'record_digest'})), 'discharge cell changed')
    by_kind = {cell['kind']:cell for cell in cells}
    spent = operation['health_spend']
    _v2_object(spent, {'schema','effect','disposition','delivery','operation_id','original_w0_sha256','k3_sha256',
        'selection_sha256','lifetime_sha256','pending_before_sha256','pending_before_revision','request',
        'authority_ceiling','record_digest'}, 'discharge health spend')
    _v2_require(spent['schema'] == 'implementaudit.dg18-health-spend.v1' and spent['effect'] == 'HEALTH_TURN' and
        spent['disposition'] == 'SPENT_BEFORE_QUEUE' and spent['delivery'] == 'UNKNOWN' and spent['authority_ceiling'] == 'NONE' and
        spent['operation_id'] == operation['operation_id'] and spent['original_w0_sha256'] == operation['original_w0']['sha256'] and
        spent['selection_sha256'] == operation['selection_sha256'] and spent['record_digest'] == _v2_sha(_v2_canonical(
        {k:v for k,v in spent.items() if k != 'record_digest'})), 'discharge health spend changed')
    request = spent['request']
    _v2_object(request, {'wire_bytes','wire_sha256','rpc_id','method','thread_id','model','params_sha256'}, 'discharge spent request')
    _v2_require(request['method'] == 'turn/start' and type(request['wire_bytes']) is int and
        0 < request['wire_bytes'] <= 256 * 1024 and type(request['rpc_id']) is int and request['rpc_id'] > 0 and
        all(type(request[k]) is str and request[k] for k in ('thread_id','model')), 'discharge spent request bound')
    for key in ('wire_sha256','params_sha256'):
        _v2_digest(request[key], 'discharge request digest')
    health,rotation,rotated,received = (by_kind[k] for k in ('HEALTH_PROVED','ROTATION_SPENT','ROTATED','RECEIVED'))
    _v2_require(health['operands']['health_spend_digest'] == spent['record_digest'] and
        all(health['operands'][k] == rotation['operands'][k] for k in ('ready_oid','grant_oid','reservation_id')) and
        rotated['operands']['rotation_spend_digest'] == rotation['record_digest'] and
        received['operands']['rotated_digest'] == rotated['record_digest'], 'discharge accepted health or receiving lineage changed')
    release = by_kind['RELEASED']['operands']
    _v2_object(release, {'claim_sha256','receipt_token','pointer_oid','epoch_oid','audit_ready_digest','opening_digest',
        'route_record_oid','route_satisfaction','D','child_id','return_digest','acceptance_digest','join_sha256',
        'episode_closure_sha256','pending_scope_sha256','state_sha256','roadmap_sha256','release_record'}, 'discharge release')
    pin = terminal['release_record']
    _v2_object(pin, {'blob_oid','bytes','sha256'}, 'discharge artifact pin')
    raw = blob(pin['blob_oid'])
    _v2_require(0 < pin['bytes'] <= 2 * 1024 * 1024 and len(raw) == pin['bytes'] and
        hashlib.sha256(raw).hexdigest() == pin['sha256'] and release.get('release_record') == pin,
        'discharge artifact bytes changed')
    proof = claim.decode_json(raw)
    _v2_object(proof, {'schema','authority_ceiling','operation_id','original_denial_oid','release_operands',
        'accepted_export','assignment','D_observation','reentry'}, 'discharge artifact')
    _v2_require(proof['schema'] == 'implementaudit.dg18-d-discharge.v1' and proof['authority_ceiling'] == 'NONE' and
        proof['operation_id'] == operation['operation_id'] and proof['original_denial_oid'] == terminal['original_denial_oid'] and
        proof['release_operands'] == {k:v for k,v in release.items() if k != 'release_record'},
        'discharge artifact operation changed')
    exported = proof['accepted_export']
    _v2_validate_native_export(exported)
    d, assignment = release['D'], proof['assignment']
    _v2_object(assignment, {'child_id','scope','return','accepted','join'}, 'discharge assignment')
    _v2_object(proof['D_observation'], {'id','kind','version','consumed_version','proof'}, 'discharge D observation')
    _v2_require(exported['status'] == 'AVAILABLE' and exported['owner']['canonical_opening_digest'] == release['opening_digest'] and
        exported['owner']['host_and_scope']['continuity_receipt'] == release['receipt_token'] and
        exported['owner']['host_and_scope']['controller_id'] == context['controller'] and
        exported['owner']['host_and_scope']['claim_id'] == context['claim_id'] and
        exported['owner']['host_and_scope']['explicit_run_root'] == str(context['run_root']) and
        exported['episode']['actual_child_identity']['thread_id'] == assignment['child_id'] == release['child_id'] and
        exported['episode']['covered_boundary_versions'] == assignment['scope'] == [d] and
        exported['episode']['result_digest'] == assignment['return']['return_digest'] == release['return_digest'] and
        exported['episode']['acceptance_digest'] == _v2_sha(_v2_canonical(assignment['accepted'])) == release['acceptance_digest'] and
        _v2_sha(_v2_canonical(assignment['join'])) == release['join_sha256'] and
        exported['lifecycle']['join']['pending_consumed'] is True and
        proof['D_observation']['consumed_version'] == d['version'] and
        all(proof['D_observation'][key] == d[key] for key in ('id','kind','version')),
        'discharge accepted D closure changed')
    closure = {k:exported[k] for k in ('episode','occurrences','custody')} | {'lifecycle':{
        k:exported['lifecycle'][k] for k in ('result','acceptance','join','source_terminal_release')}}
    _v2_require(_v2_sha(_v2_canonical(closure)) == release['episode_closure_sha256'] and
        release['audit_ready_digest'] == by_kind['AUDIT_READY']['record_digest'] and
        by_kind['AUDIT_READY']['operands']['received_digest'] == by_kind['RECEIVED']['record_digest'] and
        release['D'] == by_kind['AUDIT_READY']['operands']['D'], 'discharge accepted lineage changed')
    reentry = proof['reentry']
    _v2_object(reentry, {'scope','opening','binding','current_controller'}, 'discharge reentry')
    route, opening = reentry['scope']['route'], reentry['opening']
    _v2_require(route['decision'] == 'REQUIRED' and route['route_state'] == 'SATISFIED' and
        route['record_oid'] == release['route_record_oid'] and reentry['scope']['satisfaction'] is not None and
        reentry['scope']['satisfaction'] == release['route_satisfaction'] and opening['selected_child_role'] == 'audit-state' and
        all(opening[k] == by_kind['AUDIT_READY']['operands'][k] for k in ('opening_digest','open_record_oid','open_record_identity')) and
        _v2_sha(_v2_canonical(opening['host_and_scope'])) == by_kind['AUDIT_READY']['operands']['host_and_scope_sha256'] and
        opening['host_and_scope']['continuity_receipt'] == reentry['binding']['applicable_continuity_receipt'] ==
        reentry['current_controller']['continuity_receipt'] == release['receipt_token'] and
        all(cell['operands']['claim_sha256'] == release['claim_sha256'] for cell in cells), 'discharge accepted reentry changed')
    receipt_ref, receipt_oid = claim.split_receipt_token(context, release['receipt_token'])
    blob(receipt_oid)
    receipt = claim.read_receipt(context, release['receipt_token'])
    pointer = claim.validate_pointer(context, claim.decode_json(blob(release['pointer_oid'])))
    claim.receipt_matches_pointer(context, receipt, pointer, release['pointer_oid'])
    epoch_ref = claim.epoch_ref(context,pointer['continuity_epoch'])
    publication_ref = claim.publication_ref(context,pointer['continuity_epoch'])
    epoch_oid = claim.read_ref(repo,epoch_ref)
    publication_oid = claim.read_ref(repo,publication_ref)
    blob(epoch_oid); blob(publication_oid)
    epoch, actual_epoch = claim.read_epoch(context,pointer['continuity_epoch'])
    publication, actual_publication = claim.read_publication(context,epoch,actual_epoch)
    prepared = epoch['prepared']
    b1 = by_kind['B1_BOUND']['operands']
    _v2_require(actual_epoch == release['epoch_oid'] and actual_publication == publication_oid and
        publication['pointer_oid'] == release['pointer_oid'] and pointer['archive_manifest_sha256'] == prepared['archive_manifest_sha256'] and
        all(release[k] == pointer[k] for k in ('state_sha256','roadmap_sha256')) and
        all(release[k] == by_kind['RECEIVED']['operands'][k] for k in ('receipt_token','pointer_oid','epoch_oid')),
        'discharge original R2 changed')
    _v2_require(all(cell['operands'][key] == pointer[key] for cell in (rotated,received) for key in
        ('state_sha256','roadmap_sha256','protected_manifest_sha256','archive_manifest_sha256')) and
        rotated['operands']['archive_manifest_oid'] == prepared['archive_manifest_oid'],
        'discharge receiving projection hashes changed')
    _v2_require(b1['original_R0'] == original['original_R0'] and b1['controller'] == context['controller'] and
        b1['claim_id'] == context['claim_id'] and b1['run_root_identity'] == context['run_root_identity'] and
        b1['receipt_ref']+'@'+b1['predicted_receipt_oid'] == prepared['predecessor']['receipt_ref']+'@'+
        prepared['predecessor']['receipt_oid'] == rotated['operands']['predecessor_receipt'], 'discharge original B1 successor changed')
    pair, guards = claim._verify_generation_with_retention_v1(context, pointer, prepared)
    native = pair['protected_manifest']['PRESERVED_PAYLOAD']['native_episode']
    w0,k3 = native['values']['W0'],native['values']['K3']
    _v2_require(k3['boundaries'][1]['scope'] == d and k3['boundaries'][1]['proof'] == proof['D_observation']['proof'] and
        w0['owner'] == operation['owner'] and w0['checkpoint_digest'] == original['w0_digest'] and
        w0['current_controller']['continuity_receipt'] == original['original_R0'] and
        w0['current_controller']['controller_record_oid'] == original['controller_oid'] and
        w0['selection_sha256'] == original['selection_sha256'] and w0['current_controller']['claim_id'] == context['claim_id'] and
        w0['current_controller']['explicit_run_root'] == str(context['run_root']) and
        any(row['field'].startswith('/native_episode/W0/') and row['source_sha256'] == original['original_w0']['sha256'] for row in native['owner_map']) and
        any(row['field'].startswith('/native_episode/K3/') and row['source_sha256'] == by_kind['RELEASED']['k3_sha256'] for row in native['owner_map']),
        'discharge original W0/K3/D changed')
    _v2_require(spent['lifetime_sha256'] == _v2_sha(_v2_canonical(w0['lifetime'])) and
        request['thread_id'] == w0['owner']['session_id'] and
        all(cell['k3_sha256'] == spent['k3_sha256'] for cell in cells), 'discharge health original lifetime changed')
    for row,stage in zip(operation['history'], ('W0','K2','K3')):
        _v2_object(row, {'state','checkpoint','checkpoint_sha256','checkpoint_digest','pending_state_sha256',
            'pending_revision','pending_scope'}, 'discharge operation history row')
        captured = native['values'][stage]
        _v2_require(row['checkpoint'] == stage and row['checkpoint_digest'] == captured['checkpoint_digest'] and
            row['pending_state_sha256'] == captured['source_state_sha256'] and
            any(item['field'].startswith('/native_episode/'+stage+'/') and item['source_sha256'] == row['checkpoint_sha256']
                for item in native['owner_map']), 'discharge original history checkpoint changed')
    expected = {ref:denial_oid, receipt_ref:receipt_oid, epoch_ref:epoch_oid, publication_ref:publication_oid,
        prepared['archive_ref']:prepared['archive_manifest_oid'], **guards}
    _v2_require(claim.read_refs(repo,expected) == expected, 'discharge retained references changed')
    return {'schema':'implementaudit.dg18-maintenance-discharge.v1','status':'DG18_MAINTENANCE_DISCHARGED',
        'operation_id':operation['operation_id'],'D':d,'denial_oid':denial_oid,'release_digest':by_kind['RELEASED']['record_digest'],
        'receipt_token':release['receipt_token'],'authority_ceiling':'NONE','canonical_currentness':'NONE','effect_entitlement':'NONE'}


def _v2_checkpoint_material(checkpoints, writer=None):
    """Pure DERIVE from exact write-once CAP receipts; no live owner or I/O.

    This retains mechanical evidence. The record has no entitled governor
    context/delegated-cause witness, and this projection cannot manufacture one.
    """
    import base64
    writer = NATIVE_CHECKPOINT_WRITER_SHA256 if writer is None else writer
    _v2_require(writer in (NATIVE_CHECKPOINT_WRITER_SHA256, *NATIVE_CHECKPOINT_HISTORICAL_WRITERS), 'checkpoint writer admission')
    stages = ('W0', 'K1', 'K2', 'K3')
    _v2_require(type(checkpoints) is dict and set(checkpoints) == set(stages), 'checkpoint denominator')
    records, states = [], []
    expected_keys = {'schema', 'checkpoint', 'owner', 'code_pins', 'selection_sha256', 'lifetime', 'binding',
        'current_controller', 'episode_binding', 'source_cutoff', 'boundaries', 'pending_state_bytes_b64',
        'source_state_sha256', 'export', 'custody_documents', 'observed_wall_ns', 'observed_monotonic_ns',
        'previous_checkpoint_sha256', 'captured_currentness', 'governor_context_evidence', 'delegated_cause',
        'authority_ceiling', 'checkpoint_digest'}
    for index, stage in enumerate(stages):
        raw = checkpoints[stage]
        _v2_require(type(raw) is bytes and 0 < len(raw) <= 1024 * 1024, 'typed checkpoint file byte bound')
        record = _v2_native_json(raw)
        _v2_object(record, expected_keys, 'retained CAP checkpoint')
        _v2_require(record['schema'] == 'implementaudit.native-checkpoint.v1' and record['checkpoint'] == stage and
            record['captured_currentness'] == 'VALIDATED_DURING_CAPTURE' and record['authority_ceiling'] == 'NONE' and
            record['governor_context_evidence'] == record['delegated_cause'] == 'UNPROVED', 'checkpoint authority floor')
        _v2_require(record['checkpoint_digest'] == _v2_sha(_v2_canonical({k: v for k, v in record.items()
                    if k != 'checkpoint_digest'})) and record['previous_checkpoint_sha256'] ==
                    (None if index == 0 else _v2_sha(checkpoints[stages[index - 1]])), 'checkpoint exact byte chain')
        pins = record['code_pins']
        _v2_require(type(pins) is dict and {k.replace('\\', '/'): v for k, v in pins.items()}.get(
            'implementaudit/scripts/compaction-audit-pending.py') == writer,
            'checkpoint writer was not independently admitted')
        for key in ('observed_wall_ns', 'observed_monotonic_ns'):
            _v2_integer(record[key], 'checkpoint clock', 1)
        try:
            state_raw = base64.b64decode(record['pending_state_bytes_b64'], validate=True)
        except (ValueError, TypeError) as error:
            raise ProjectionV2Error('checkpoint pending wire') from error
        _v2_require(_v2_sha(state_raw) == record['source_state_sha256'], 'checkpoint pending bytes changed')
        state = _v2_native_json(state_raw)
        _v2_require(state.get('schema') == 'implementaudit.compaction-audit-pending.v1' and
            state.get('session_id') == record['owner']['session_id'] and state.get('source') == record['source_cutoff'] and
            state.get('source_problem') is None and type(state.get('observations')) is dict and
            type(state.get('assignments')) is dict, 'checkpoint pending owner binding')
        complete = sorted((row for row in state['observations'].values() if row.get('kind') == 'COMPLETED_RESUMED_BOUNDARY'),
                          key=lambda row: row['proof']['resume']['offset'])
        _v2_require(not any(row.get('kind') == 'AMBIGUOUS_MARKER_GROUP' for row in state['observations'].values()) and
                    len(complete) == (0, 1, 1, 2)[index] and len(record['boundaries']) == len(complete),
                    'checkpoint exact C/D census')
        for captured, row in zip(record['boundaries'], complete):
            proof = row['proof']
            _v2_require(row['id'] == 'boundary-' + _v2_sha(_v2_canonical(proof)) and captured['proof'] == proof and
                captured['scope'] == {key: row[key] for key in ('id', 'kind', 'version')} and
                captured['source_bytes'] == proof['resume']['offset'] + proof['resume']['bytes'] and
                captured['compaction_turn'] is None and captured['compaction_turn_evidence'] ==
                'NOT_EXPOSED_BY_EXISTING_CAP_PROOF', 'checkpoint boundary origin')
        if index == 0:
            _v2_require(record['episode_binding'] is None and record['export'] is None and
                record['custody_documents'] == {} and state['assignments'] == {} and state['active_child'] is None,
                'original W0 is not pre-C')
        else:
            for key in ('owner', 'code_pins', 'selection_sha256', 'lifetime', 'binding', 'current_controller'):
                _v2_require(record[key] == records[0][key], 'checkpoint original witness replaced')
            _v2_require(record['observed_monotonic_ns'] > records[-1]['observed_monotonic_ns'] and
                record['source_cutoff']['prefix_bytes'] >= records[-1]['source_cutoff']['prefix_bytes'] and
                records[0]['source_cutoff']['prefix_bytes'] <= complete[0]['proof']['markers'][0]['offset'],
                'checkpoint original interval order')
            for key in ('path', 'task_id', 'session_id', 'session_meta_sha256', 'physical', 'sessions_root'):
                _v2_require(record['source_cutoff'][key] == records[0]['source_cutoff'][key], 'checkpoint source replaced')
            _v2_validate_native_export(record['export'])
            episode = record['episode_binding']
            _v2_require(episode['canonical_route_currentness'] == 'VALIDATED_AT_READ' and
                episode['host_and_scope']['continuity_receipt'] == record['current_controller']['continuity_receipt'] and
                episode['host_and_scope']['host_binding_generation'] == record['binding']['binding_generation'],
                'checkpoint original route binding')
            if index == 1:
                _v2_require(episode['route_current']['route_state'] == 'OPEN' and record['export']['status'] == 'UNAVAILABLE'
                    and complete[0]['consumed_version'] == 0, 'checkpoint original OPEN')
            else:
                exported = record['export']
                _v2_require(exported['status'] == 'AVAILABLE' and exported['owner']['code_pins'] == pins and
                    exported['owner']['canonical_opening_digest'] == episode['opening_digest'] == records[1]['episode_binding']['opening_digest'] and
                    exported['owner']['host_and_scope'] == episode['host_and_scope'] == records[1]['episode_binding']['host_and_scope'] and
                    exported['owner']['canonical_route'] == episode['route_current'] and
                    record['boundaries'][0] == records[1]['boundaries'][0] and
                    exported['pending']['revision'] == state['revision'] and
                    exported['pending']['covered_scope'] == [record['boundaries'][0]['scope']] and
                    {row['id'] for row in exported['pending']['observations']} == set(state['observations']),
                    'checkpoint accepted closure or pending population')
                for row in exported['pending']['observations']:
                    original = state['observations'][row['id']]
                    _v2_require(all(row[k] == original[k] for k in ('id', 'kind', 'version', 'consumed_version')),
                                'checkpoint pending meaning changed')
                if index == 3:
                    previous_export = records[2]['export']
                    _v2_require(all(exported[key] == previous_export[key] for key in ('episode', 'occurrences', 'custody')) and
                        all(exported['lifecycle'][key] == previous_export['lifecycle'][key] for key in
                            ('result', 'acceptance', 'join', 'source_terminal_release')), 'original C closure replaced')
                    d = record['boundaries'][1]['scope']
                    _v2_require(episode['route_current']['route_state'] == 'SATISFIED' and
                        d in exported['pending']['pending_scope'] and complete[1]['consumed_version'] == 0 and
                        complete[0]['proof']['resume']['offset'] + complete[0]['proof']['resume']['bytes'] <=
                        complete[1]['proof']['markers'][0]['offset'], 'checkpoint D not later and pending')
                _v2_object(record['custody_documents'], {'candidate', 'qualification', 'episode', 'attestation'}, 'checkpoint custody')
                for name, document in record['custody_documents'].items():
                    _v2_object(document, {'pin', 'bytes_b64'}, 'checkpoint custody document')
                    try:
                        wire = base64.b64decode(document['bytes_b64'], validate=True)
                    except (ValueError, TypeError) as error:
                        raise ProjectionV2Error('checkpoint custody wire') from error
                    _v2_require(document['pin'] == exported['custody'][name] and len(wire) == document['pin']['bytes'] and
                                _v2_sha(wire) == document['pin']['sha256'], 'checkpoint custody bytes changed')
        records.append(record)
        states.append(state)
    last, state = records[-1], states[-1]
    assignments = {}
    for child, assignment in state['assignments'].items():
        result, joined = assignment.get('return') or {}, assignment.get('join') or {}
        assignments[child] = {'source_assignment_sha256': _v2_sha(_v2_canonical(assignment)), 'scope': assignment['scope'],
            'native_lifecycle': assignment.get('native_lifecycle', 'NOT_RECORDED'),
            'reservation_request': assignment.get('reservation_request', {}), 'observations': assignment.get('observations', {}),
            'return_state': result.get('status', 'NOT_RECORDED'), 'return_digest': result.get('return_digest'),
            'join_state': joined.get('status', 'NOT_RECORDED'), 'joined_scope': joined.get('covered', []),
            'hold_failures': assignment.get('hold_failures', {}), 'hold_refusals': assignment.get('hold_refusals', {})}
    accepted = assignments.get(last['export']['episode']['actual_child_identity']['thread_id'])
    _v2_require(type(accepted) is dict and accepted['return_state'] == 'SUCCEEDED' and
        accepted['return_digest'] == last['export']['episode']['result_digest'] and
        accepted['join_state'] == 'JOINED_EVIDENCE_ONLY' and
        accepted['joined_scope'] == last['export']['pending']['covered_scope'], 'checkpoint accepted assignment changed')
    facts = {'schema': 'implementaudit.native-owner-facts.v1', 'export_digest': last['export']['export_digest'],
        'pending_revision': state['revision'], 'observation_proofs': state['observations'], 'assignments': assignments,
        'custody_documents': last['custody_documents'], 'uncertainty': {'source_problem': state['source_problem'],
            'governor_context_evidence': 'UNPROVED', 'delegated_cause': 'UNPROVED',
            'compaction_turn': 'NOT_EXPOSED_BY_EXISTING_CAP_PROOF'},
        'source_state_sha256': last['source_state_sha256'], 'authority_ceiling': 'NONE'}
    capture = {'schema': 'implementaudit.native-checkpoint-capture.v1', 'C': last['boundaries'][0]['scope'],
        'D': last['boundaries'][1]['scope'], 'boundaries': last['boundaries'],
        'checkpoint_digests': {stage: record['checkpoint_digest'] for stage, record in zip(stages, records)},
        'original_W0_source_cutoff': records[0]['source_cutoff'], 'governor_context_evidence': 'UNPROVED',
        'delegated_cause': 'UNPROVED', 'original13520_14114_credit': False, 'authority_ceiling': 'NONE'}
    return {**checkpoints, 'export': _v2_canonical(last['export']), 'capture': _v2_canonical(capture),
            'facts': _v2_canonical(facts)}


def _v2_owned_native_checkpoints(payload, artifacts, refs):
    reference = payload['STATE']['native_episode']['value']
    _v2_native_reference(reference)
    identifiers = (reference['artifacts'] if reference['schema_version'] == NATIVE_CHECKPOINT_PROFILE
                   else {name: row[0] for name, row in NATIVE_CHECKPOINT_FILES.items()})
    by_id = {row['artifact_id']: row for row in refs}
    raw = {}
    for name, identifier in identifiers.items():
        _v2_require(identifier in by_id and by_id[identifier]['owner'] == 'R0033/continuity' and
                    by_id[identifier]['role'] == 'EVIDENCE', 'unentitled native checkpoint artifact')
        raw[name] = artifacts[identifier]
    derived = _v2_checkpoint_material({stage: raw[stage] for stage in ('W0', 'K1', 'K2', 'K3')}, reference['contract_sha256'])
    _v2_require(raw == derived, 'native material differs from CAP-owned checkpoint derivation')
    values = {name: _v2_native_json(wire) for name, wire in raw.items()}
    scope = values['export']['owner']['host_and_scope']
    identity = payload['STATE']['identity']['value']
    original = values['W0']
    repository = original['owner']['repository']
    relative = identity['run_root_identity']
    _v2_require(type(repository) is str and type(relative) is str and '\\' not in relative and ':' not in relative and
        all(part not in ('', '.', '..') for part in relative.split('/')) and
        all(scope[key] == original['current_controller'][key] == original['binding'][key] == identity[key]
            for key in ('controller_id', 'claim_id')) and original['owner']['controller'] == identity['controller_id'] and
        repository == original['current_controller']['repository_identity'] == original['binding']['repository_identity'] and
        original['current_controller']['explicit_run_root'] == original['binding']['explicit_run_root'] == scope['explicit_run_root'] and
        scope['explicit_run_root'].replace('\\', '/') == repository.replace('\\', '/').rstrip('/') + '/' + relative,
        'native checkpoints belong to another canonical owner')
    maps = []
    for name, value in values.items():
        source_digest = _v2_sha(raw[name])
        for pointer, leaf in _v2_leaves(value, ''):
            maps.append({'field': '/native_episode/' + name + pointer, 'owner': 'R0033/continuity',
                'source_kind': 'ARTIFACT', 'source_id': identifiers[name], 'source_pointer': pointer,
                'source_sha256': source_digest, 'value_sha256': _v2_sha(_v2_canonical(leaf))})
    return {'profile': reference['schema_version'], 'authority_ceiling': 'NONE', 'values': values,
            'owner_map': sorted(maps, key=lambda row: row['field']), 'protected_leaf_count': len(maps),
            'governor_context_evidence': 'UNPROVED', 'delegated_cause': 'UNPROVED'}


# Inserted into the existing projection owner by build_proposal.py.
# This reference owns no pending store, selection, currentness, or native call.
def _v2_native_reference(value):
    if type(value) is dict and value.get("schema_version") in (NATIVE_CHECKPOINT_PROFILE, NATIVE_CHECKPOINT_COMPACT_PROFILE):
        legacy = value["schema_version"] == NATIVE_CHECKPOINT_PROFILE
        _v2_object(value, {"schema_version", "contract_sha256"} | ({"artifacts"} if legacy else set()),
                   "native checkpoint reference")
        _v2_require(value["contract_sha256"] in (NATIVE_CHECKPOINT_WRITER_SHA256, *NATIVE_CHECKPOINT_HISTORICAL_WRITERS),
                    "native checkpoint contract or denominator")
        if legacy:
            _v2_require(type(value["artifacts"]) is dict and set(value["artifacts"]) == set(NATIVE_CHECKPOINT_FILES),
                        "native checkpoint contract or denominator")
            names = list(value["artifacts"].values())
            _v2_require(all(type(name) is str and _v2_re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) for name in names)
                        and len(set(names)) == len(names), "native checkpoint artifact identities")
        return
    _v2_object(value, {"schema_version", "export_artifact_id", "capture_artifact_id",
                      "facts_artifact_id", "contract_sha256"}, "native episode reference")
    _v2_require(value["schema_version"] == "implementaudit.protected-native-episode-reference.v1"
                and value["contract_sha256"] in (NATIVE_EPISODE_CONTRACT_SHA256, *NATIVE_EPISODE_HISTORICAL_CONTRACTS),
                "unknown native episode profile or owner contract")
    names = [value[key] for key in ("export_artifact_id", "capture_artifact_id", "facts_artifact_id")]
    _v2_require(len(set(names)) == 3 and all(type(name) is str and
                _v2_re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) for name in names),
                "native episode artifact identities must be distinct")


def _v2_native_json(raw):
    def unique(pairs):
        value = dict(pairs)
        _v2_require(len(value) == len(pairs), "duplicate native owner artifact key")
        return value
    def forbidden(_):
        raise ProjectionV2Error("native owner artifacts cannot contain floats/constants")
    _v2_require(type(raw) is bytes and 0 < len(raw) <= 2*1024*1024,
                "native owner artifact byte bound")
    try:
        return _v2_json_module.loads(raw, object_pairs_hook=unique,
                                    parse_float=forbidden, parse_constant=forbidden)
    except (ValueError, UnicodeError) as error:
        raise ProjectionV2Error("native owner artifact JSON refused") from error


def _v2_owned_native(payload, artifacts, refs):
    group = payload["STATE"].get("native_episode")
    if group is None:
        return None
    if group["value"].get("schema_version") in (NATIVE_CHECKPOINT_PROFILE, NATIVE_CHECKPOINT_COMPACT_PROFILE):
        return _v2_owned_native_checkpoints(payload, artifacts, refs)
    reference = group["value"]
    _v2_native_reference(reference)
    by_id = {row["artifact_id"]: row for row in refs}
    values, maps = {}, []
    for kind, field in (("export", "export_artifact_id"), ("capture", "capture_artifact_id"),
                        ("facts", "facts_artifact_id")):
        name = reference[field]
        _v2_require(name in by_id and by_id[name]["owner"] == "R0033/continuity"
                    and by_id[name]["role"] == "EVIDENCE", "unentitled native owner artifact")
        raw = artifacts[name]
        values[kind] = _v2_native_json(raw)
        source_digest = _v2_sha(raw)
        for pointer, value in _v2_leaves(values[kind], ""):
            maps.append({"field": "/native_episode/"+kind+pointer, "owner": "R0033/continuity",
                "source_kind": "ARTIFACT", "source_id": name, "source_pointer": pointer,
                "source_sha256": source_digest, "value_sha256": _v2_sha(_v2_canonical(value))})
    exported, capture, facts = values["export"], values["capture"], values["facts"]
    try:
        _v2_validate_native_export(exported)
    except (ValueError, KeyError, TypeError) as error:
        raise ProjectionV2Error("existing R0033 frozen export refused: "+str(error)) from error
    _v2_require(exported["status"] != "AVAILABLE" or exported["owner"]["profile_id"] not in
                NATIVE_EPISODE_HISTORICAL_CONTRACTS.get(reference["contract_sha256"], ()),
                "native export profile postdates its referenced owner contract")
    _v2_require(exported["status"] == "AVAILABLE", "accepted native export absent")
    _v2_object(capture, {"boundaries", "C", "D", "H0_currentness_checkpoints",
                         "original13520_14114_credit", "authority_ceiling"}, "native C/D capture")
    _v2_require(capture["original13520_14114_credit"] is False and capture["authority_ceiling"] == "NONE"
                and capture["C"] != capture["D"] and exported["pending"]["covered_scope"] == [capture["C"]]
                and capture["D"] in exported["pending"]["pending_scope"], "C only coverage or D survival changed")
    _v2_require(type(capture["boundaries"]) is list and
                [row.get("label") for row in capture["boundaries"]] == ["C", "D"], "exact C/D originals required")
    checkpoints = capture["H0_currentness_checkpoints"]
    _v2_require(type(checkpoints) is list and len(checkpoints) == 3, "native C/D checkpoints required")
    previous = -1
    for checkpoint in checkpoints:
        _v2_object(checkpoint, {"binding", "receipt", "opening_digest", "observed_wall_ns", "observed_monotonic_ns"},
                   "native C/D checkpoint")
        _v2_require(type(checkpoint["binding"]) is dict and checkpoint["binding"] == checkpoints[0]["binding"]
                    and checkpoint["receipt"] == exported["owner"]["host_and_scope"]["continuity_receipt"]
                    and checkpoint["opening_digest"] == exported["owner"]["canonical_opening_digest"],
                    "native C/D original H0/currentness binding changed")
        _v2_integer(checkpoint["observed_wall_ns"], "native checkpoint wall time", 1)
        _v2_integer(checkpoint["observed_monotonic_ns"], "native checkpoint monotonic time", previous+1)
        previous = checkpoint["observed_monotonic_ns"]
    _v2_object(facts, {"schema", "export_digest", "pending_revision", "observation_proofs",
                       "assignments", "custody_documents", "uncertainty", "source_state_sha256", "authority_ceiling"}, "native owner facts")
    _v2_require(facts["schema"] == "implementaudit.native-owner-facts.v1"
                and facts["authority_ceiling"] == "NONE" and facts["export_digest"] == exported["export_digest"]
                and facts["pending_revision"] == exported["pending"]["revision"], "native owner fact binding changed")
    _v2_require(type(facts["observation_proofs"]) is dict and
                set(facts["observation_proofs"]) == {row["id"] for row in exported["pending"]["observations"]},
                "native observation denominator changed")
    _v2_require(type(facts["assignments"]) is dict and type(facts["uncertainty"]) is dict,
                "native reservation/failure/unknown population required")
    _v2_digest(facts["source_state_sha256"], "native original state digest")
    for row in exported["pending"]["observations"]:
        proof = facts["observation_proofs"][row["id"]]
        _v2_require(type(proof) is dict and all(proof.get(key) == row[key]
            for key in ("id", "kind", "version", "consumed_version")) and type(proof.get("proof")) is dict,
            "native original observation meaning changed")
        if row['kind'] in ('COMPLETED_RESUMED_BOUNDARY', 'AMBIGUOUS_MARKER_GROUP'):
            # Existing compaction-audit-pending.refresh identity formula, unchanged.
            _v2_require(row['id'] == 'boundary-'+_v2_sha(_v2_canonical(proof['proof'])),
                        "native boundary ID differs from original physical proof")
        _v2_require(all(child in facts["assignments"] for child in row["assignment_children"]),
                    "native assigned child population omitted")
    for child, assignment in facts["assignments"].items():
        _v2_string(child, "native assignment child")
        _v2_object(assignment, {"source_assignment_sha256", "scope", "native_lifecycle", "reservation_request",
            "observations", "return_state", "return_digest", "join_state", "joined_scope", "hold_failures", "hold_refusals"},
            "native assignment facts")
        _v2_digest(assignment["source_assignment_sha256"], "native assignment original digest")
        _v2_require(type(assignment["scope"]) is list and type(assignment["observations"]) is dict
                    and type(assignment["hold_failures"]) is dict and type(assignment["hold_refusals"]) is dict,
                    "native assignment pending/refusal populations required")
    selected_child = exported["episode"]["actual_child_identity"]["thread_id"]
    _v2_require(selected_child in facts["assignments"], "accepted native assignment omitted")
    accepted = facts["assignments"][selected_child]
    _v2_require(accepted["return_state"] == "SUCCEEDED" and accepted["return_digest"] == exported["episode"]["result_digest"]
                and accepted["join_state"] == "JOINED_EVIDENCE_ONLY" and accepted["joined_scope"] == exported["pending"]["covered_scope"],
                "native accepted result and assignment relation changed")
    _v2_object(facts["custody_documents"], {"candidate", "qualification", "episode", "attestation"}, "native retained custody documents")
    import base64
    for name, document in facts["custody_documents"].items():
        _v2_object(document, {"pin", "bytes_b64"}, "native exact custody document")
        _v2_require(document["pin"] == exported["custody"][name], "native custody document belongs to another export")
        try:
            raw = base64.b64decode(document["bytes_b64"], validate=True)
        except (ValueError, TypeError) as error:
            raise ProjectionV2Error("native custody document wire refused") from error
        _v2_require(len(raw) == document["pin"]["bytes"] and _v2_sha(raw) == document["pin"]["sha256"],
                    "native custody document exact bytes changed")
    for boundary in capture["boundaries"]:
        _v2_object(boundary, {"label", "compaction_turn", "resume_turn", "summary", "source_bytes", "source_sha256"},
                   "native original C/D boundary")
        selected = capture[boundary["label"]]
        _v2_require(selected["id"] in facts["observation_proofs"], "native boundary original absent")
        original = facts["observation_proofs"][selected["id"]]["proof"]
        _v2_require(type(boundary["summary"]) is dict and boundary["summary"]
                    and all(original.get(key) == value for key, value in boundary["summary"].items())
                    and original.get("resume_turn") == boundary["resume_turn"], "native C/D physical proof changed")
        _v2_require(original.get("source", {}).get("path") == exported["custody"]["source_cutoffs"]["parent"]["path"]
                    and original["source"]["physical"] == exported["custody"]["source_cutoffs"]["parent"]["physical"],
                    "native C/D original physical source changed")
        _v2_integer(boundary["source_bytes"], "native original source length", 1)
        _v2_digest(boundary["source_sha256"], "native original source hash")
    for key in ("controller_id", "claim_id"):
        _v2_require(exported["owner"]["host_and_scope"][key] == payload["STATE"]["identity"]["value"][key],
                    "native export belongs to another canonical owner")
    return {"profile": reference["schema_version"], "authority_ceiling": "NONE",
            "values": values, "owner_map": sorted(maps, key=lambda row: row["field"]),
            "protected_leaf_count": len(maps)}


def _v2_native_applicability(native_episode, current):
    scope = native_episode["values"]["export"]["owner"]["host_and_scope"]
    exact = scope["continuity_generation"] == current["continuity_epoch"]
    return {"historical_scope": "PRESERVED_EXACT_ACCEPTED_EXPORT",
            "current_use": "SAME_EPOCH_REQUIRES_SEPARATE_OWNER_READ" if exact else "INAPPLICABLE_AFTER_CONTINUITY_CHANGE",
            "pending_consumption_authority": "NONE", "producer_authentication_by_projection": False}


def _v2_manifest(payload, rows, source_hashes, current, receipt_oid, transition, refs, output_hashes, archives, native_episode=None):
    result = {"PRESERVED_PAYLOAD": {"payload": _v2_clone(payload), "owner_map": _v2_clone(rows), "source_hashes": _v2_clone(source_hashes)},
            "MONOTONIC_TRANSITION": _v2_clone(transition),
            "DERIVED_BINDINGS": {"authority_ceiling": _V2_AUTHORITY, "predecessor_continuity": _v2_clone(current),
                                 "current_receipt_ref_oid": receipt_oid, "artifact_refs": _v2_clone(refs),
                                 "state_sha256": output_hashes["STATE"], "roadmap_sha256": output_hashes["ROADMAP"]},
            "ARCHIVED_ONLY_HISTORY": _v2_clone(archives)}
    if native_episode is not None:
        result["PRESERVED_PAYLOAD"]["native_episode"] = native_episode
        result["DERIVED_BINDINGS"]["native_episode_applicability"] = _v2_native_applicability(native_episode, transition or current)
    return result


def parse_canonical_pair_v2(state_bytes: bytes, roadmap_bytes: bytes, *,
                             owner_map: Sequence[Mapping[str, object]], artifacts: Mapping[str, bytes]) -> dict[str, object]:
    """Parse all bytes or refuse; validate external owner/artifact denominator.

    The WORK_GRAPH dependency is preserved as exact owner-bound bytes. Its
    native schema/frontier interpretation remains a separate owner qualification.
    """
    return _v2_parse(state_bytes, roadmap_bytes, owner_map, artifacts, PROTECTED_EXPANSION_LIMIT)


def _v2_wire_pair(state_bytes, roadmap_bytes, expansion_limit):
    # Shared wire/semantic intake only; owner-map, artifacts and archive custody
    # remain mandatory in the surrounding owner before a derivative is served.
    raw = {"STATE": state_bytes, "ROADMAP": roadmap_bytes}
    bodies = {role: _v2_load_body(data, role) for role, data in raw.items()}
    payload = _v4_intake(bodies, len(state_bytes) + len(roadmap_bytes), expansion_limit)
    bodies = _v5_semantic_bodies(bodies)
    _v2_payload_schema(payload)
    identity = payload["STATE"]["identity"]["value"]
    controller = identity["controller_id"]
    action = payload["STATE"]["continuation"]["value"]["next_action"]
    _v2_require(bodies["STATE"]["pair_id"] == bodies["ROADMAP"]["pair_id"]
                and _v2_same(bodies["STATE"]["continuity"], bodies["ROADMAP"]["continuity"])
                and _v2_same(bodies["STATE"]["transition"], bodies["ROADMAP"]["transition"]), "whole-pair identity/continuity mismatch")
    for role, body in bodies.items():
        _v2_continuity(body["continuity"], controller)
        if body["transition"] is not None:
            _v2_transition(body["transition"], body["continuity"], controller)
        _v2_history(body["history"])
        _v2_require(_v2_render(body, action, identity) == raw[role], "canonical frame or identity-bearing mirror changed")
    return raw, bodies, payload


def _v2_parse(state_bytes, roadmap_bytes, owner_map, artifacts, expansion_limit):
    # Internal: owner paths pass their remaining aggregate budget.
    raw, bodies, payload = _v2_wire_pair(state_bytes, roadmap_bytes, expansion_limit)
    identity = payload["STATE"]["identity"]["value"]
    controller = identity["controller_id"]
    action = payload["STATE"]["continuation"]["value"]["next_action"]
    current = _v2_effective(bodies["STATE"])
    refs = _v2_artifact_refs(bodies, controller, current)
    ids = {row["artifact_id"] for row in refs}
    _v2_require(isinstance(artifacts, Mapping) and set(artifacts) == ids and all(type(value) is bytes for value in artifacts.values()),
                "complete declared artifact byte population required")
    _v2_require(set(payload["STATE"]["runtime_artifacts"]["value"]) == ids, "runtime artifact population omits a declared dependency")
    _v2_check_references(payload, ids)
    for body in bodies.values():
        _v2_check_references(body["history"], ids)
    rows = _v2_list(owner_map, "complete owner map")
    for row in rows:
        _v2_object(row, _V2_MAP_KEYS, "complete owner row")
        _v2_enum(row["source_kind"], {"PAIR", "ARTIFACT"}, "owner source kind")
    pair_rows = [row for row in rows if row["source_kind"] == "PAIR"]
    checked = validate_protected_payload_v2(payload, pair_rows)
    hashes = {role: _v2_sha(data) for role, data in raw.items()}
    _v2_require(all(row["source_sha256"] == hashes[row["source_id"]] for row in pair_rows), "owner rows do not bind complete source bytes")
    expected_artifacts = {}
    for ref in refs:
        artifact_id = ref["artifact_id"]
        digest = _v2_sha(artifacts[artifact_id])
        expected_artifacts[artifact_id] = {"field": "/artifacts/" + artifact_id, "owner": ref["owner"], "source_kind": "ARTIFACT",
                                           "source_id": artifact_id, "source_pointer": "", "source_sha256": digest, "value_sha256": digest}
    artifact_rows = [row for row in rows if row["source_kind"] == "ARTIFACT"]
    _v2_require(len(artifact_rows) == len(expected_artifacts) and all(type(row["source_id"]) is str and row["source_id"] in expected_artifacts
                and _v2_same(row, expected_artifacts[row["source_id"]]) for row in artifact_rows)
                and len({row["source_id"] for row in artifact_rows}) == len(expected_artifacts), "artifact owner denominator/binding mismatch")
    by_id = {row["artifact_id"]: row for row in refs}
    for pending in payload["STATE"]["pending_boundaries"]["value"]:
        artifact_id = pending["original_evidence_ref"]
        evidence = artifacts[artifact_id]
        source = pending["physical_source"]
        _v2_require(by_id[artifact_id]["role"] == "EVIDENCE" and by_id[artifact_id]["locator"] == pending["original_evidence_locator"]
                    and source["source_binding"] == _v2_sha(evidence)
                    and source["offset"] + source["byte_length"] <= len(evidence)
                    and source["sha256"] == _v2_sha(evidence[source["offset"]:source["offset"] + source["byte_length"]]),
                    "pending physical source bytes/locator mismatch")
        witness = pending["consumption"]["witness"]
        if witness is not None:
            evidence_id = witness["evidence_ref"]
            reference = by_id[evidence_id]
            _v2_require(reference["role"] == "EVIDENCE" and reference["owner"] == pending["owner"],
                        "accepted witness must bind the pending owner's evidence")
            _v2_require(witness["sha256"] == _v2_sha(artifacts[evidence_id]), "accepted witness artifact bytes mismatch")
        retry = pending["retry"]
        if retry["state"] == "SUPPORTED_RETRY":
            reference = by_id[retry["supported_evidence_ref"]]
            _v2_require(reference["role"] == "EVIDENCE" and reference["owner"] == pending["owner"],
                        "supported retry must bind the pending owner's evidence")
    receipt_ref = next(row for row in refs if row["role"] == "CONTINUITY_RECEIPT")
    receipt_bytes = artifacts[receipt_ref["artifact_id"]]
    _v2_receipt(receipt_bytes, current, identity, hashes, action)
    receipt_oid = receipt_ref["locator"] + "@" + _v2_blob(receipt_bytes, receipt_ref["object_format"])
    sorted_rows = sorted(_v2_clone(list(rows)), key=lambda row: row["field"])
    old_archives = _v2_existing_archives(bodies, controller)
    # Freshly decoded values and leaf rows belong to this manifest alone.
    native_episode = _v2_owned_native(payload, artifacts, refs)
    manifest = _v2_manifest(payload, sorted_rows, hashes, current, receipt_oid, bodies["STATE"]["transition"], refs, hashes, old_archives, native_episode)
    return {"schema_version": "implementaudit.canonical-pair-preimage.v2", "authority_ceiling": _V2_AUTHORITY,
            "state_bytes": state_bytes, "roadmap_bytes": roadmap_bytes, "bodies": _v2_clone(bodies),
            "payload": checked["payload"], "owner_map": sorted_rows, "artifacts": _v2_clone(dict(artifacts)),
            "source_hashes": hashes, "current_continuity": current, "current_receipt_ref_oid": receipt_oid,
            "archive_population": _v2_population(bodies, raw), "protected_manifest": manifest}


def _v2_revalidate(preimage: object, expansion_limit=PROTECTED_EXPANSION_LIMIT) -> dict[str, object]:
    _v2_object(preimage, _V2_PREIMAGE_KEYS, "preimage")
    expected = _v2_parse(preimage["state_bytes"], preimage["roadmap_bytes"], preimage["owner_map"], preimage["artifacts"], expansion_limit)
    _v2_require(_v2_same(preimage, expected), "preimage metadata was omitted, changed or not derived from exact source bytes")
    return expected


def _v2_derive(preimage, transition, archive_pointers, max_state_bytes, max_roadmap_bytes, profile="pointer-v2"):
    _v2_integer(max_state_bytes, "STATE output byte limit", 1)
    _v2_integer(max_roadmap_bytes, "ROADMAP output byte limit", 1)
    controller = preimage["payload"]["STATE"]["identity"]["value"]["controller_id"]
    current = preimage["current_continuity"]
    if transition is not None:
        _v2_transition(transition, current, controller, preimage["current_receipt_ref_oid"])
        _v2_require(transition["transition_kind"] != "ordinary-progress",
                    "ordinary progress must be derived from its retained typed edits")
    preparation = _v2_next(current["projection_generation_id"])
    supplied = _v2_list(archive_pointers, "new archive pointer population")
    expected = {(row["source_role"], row["source_pointer"]): row for row in preimage["archive_population"]}
    indexed, anchor = {}, None
    for row in supplied:
        _v2_archive_pointer(row, controller)
        identity = (row["source_role"], row["source_pointer"])
        _v2_require(identity in expected and identity not in indexed
                    and _v2_same({key: row[key] for key in _V2_DESCRIPTOR_KEYS}, expected[identity]), "archive population is not the exact complete source/history denominator")
        _v2_require(row["preparation_generation_id"] == preparation, "archive preparation generation mismatch")
        row_anchor = (row["archive_ref"], row["archive_manifest_oid"], row["archive_manifest_sha256"], row["preparation_generation_id"])
        _v2_require(anchor is None or anchor == row_anchor, "new archive pointers have conflicting anchors")
        anchor = row_anchor
        indexed[identity] = _v2_clone(row)
    _v2_require(set(indexed) == set(expected), "archive pointers omit a whole source or removed typed history item")
    new_pointers = [indexed[(row["source_role"], row["source_pointer"])] for row in preimage["archive_population"]]
    existing = _v2_existing_archives(preimage["bodies"], controller)
    if profile == "group-v1":
        group = {"schema_version": _V3_GROUP_SCHEMA, "authority": "ARCHIVED_ONLY_HISTORY", "archive_ref": anchor[0],
                 "archive_manifest_oid": anchor[1], "archive_manifest_sha256": anchor[2],
                 "preparation_generation_id": anchor[3], "population": _V3_GROUP_POPULATION,
                 "record_count": len(new_pointers)}
        _v2_require(_v2_same(_expand_archive_group_v1(group, preimage), new_pointers),
                    "archive group does not expand to the exact incumbent population")
        _v2_require(all(row["archive_ref"] != group["archive_ref"] for row in existing), "archive group duplicates a retained archive")
        archives, body_schema = existing + [group], _V3_BODY_SCHEMA
    else:
        _v2_require(profile == "pointer-v2", "unknown archive representation profile")
        _v2_require(preimage["bodies"]["STATE"]["schema_version"] == _V2_BODY_SCHEMA,
                    "grouped pair cannot be re-expanded into v2 pointers")
        archives, body_schema = existing + new_pointers, _V2_BODY_SCHEMA
    bodies = _v2_clone(preimage["bodies"])
    for body in bodies.values():
        body["schema_version"] = body_schema
    return _emit_pair(preimage, bodies, transition, archives, preimage["payload"], max_state_bytes, max_roadmap_bytes)


def _progress_fields(value, names, label):
    _v2_require(type(value) is dict, "FACTS_SCHEMA")
    return _v2_object(value, set(names), label)


def migrated_event(facts):
    """Canonical fact binding for replay by the immutable generation reader."""
    _progress_fields(facts, ("schema", "controller", "kind", "expected", "changes", "work_graph", "evidence"), "progress")
    e = _progress_fields(facts["expected"], ("claim_id", "controller_oid", "head", "tree", "run_root_identity",
                                  "predecessor_receipt", "invalidation_oid", "target_epoch", "boundary"), "expected")
    _v2_require(type(e["controller_oid"]) is str and _v2_re.fullmatch("[0-9a-f]{40}", e["controller_oid"])
          and type(facts["changes"]) is list, "PROGRESS_SCOPE")
    for change in facts["changes"]:
        _progress_fields(change, ("op", "pointer", "expected_sha256", "value"), "progress change")
        _v2_require(type(change["pointer"]) is str and change["pointer"].startswith("/"), "PROGRESS_SCOPE")
    raw = _v2_canonical(facts)
    _v2_require(len(raw) <= 1024 * 1024, "FACTS_TOO_LARGE")
    return ("\t".join(("implementaudit.continuity-invalidation.v1", facts["controller"],
                      e["controller_oid"], e["claim_id"], "ordinary-progress", "managed-" + _v2_sha(raw))) + "\n").encode()


def migrated_progress_payload(preimage, facts):
    """Apply explicit leaf edits to a verified v3 source without changing its custody.

    The claim owner checks controller_oid and live refs. No grant, native
    observation, graph transition or artifact replacement is derived here.
    """
    current = preimage["current_continuity"]
    source = preimage["payload"]
    identity = source["STATE"]["identity"]["value"]
    expected = facts["expected"]
    _v2_require(facts["schema"] == "implementaudit.typed-pair-facts.v1" and facts["kind"] == "UPDATE"
          and facts["controller"] == identity["controller_id"]
          and current["expected_receipt_schema"] == "implementaudit.continuity-receipt.v3"
          and expected["boundary"] == "ordinary-progress" and facts["changes"]
          and facts["work_graph"] == facts["evidence"] == "UNCHANGED"
          and "native_episode" not in facts and "native_line_edits" not in facts,
          "PROGRESS_SCOPE")
    _v2_require(expected["predecessor_receipt"] == preimage["current_receipt_ref_oid"]
          and expected["invalidation_oid"] == current["invalidation_oid"]
          and expected["target_epoch"] == _v2_next(current["continuity_epoch"])
          and expected["claim_id"] == identity["claim_id"]
          and expected["run_root_identity"] == identity["run_root_identity"]
          and (expected["head"], expected["tree"]) == (identity["candidate"], identity["tree"]),
          "PROGRESS_PREDECESSOR_DRIFT")
    payload = _v2_clone(source)
    old = source["STATE"]["continuation"]["value"]
    new = payload["STATE"]["continuation"]["value"]
    selected = payload["ROADMAP"]["planning"]["value"]["action_selection"]["selected"]
    mirror = None
    seen = set()
    for change in facts["changes"]:
        path, value = change["pointer"], change["value"]
        match = _v2_re.fullmatch(
            r"/(?:STATE/payload/continuation/value/(next_action|last_check|status|phase)"
            r"|ROADMAP/payload/(obligations|deferrals)/value/(0|[1-9][0-9]*)/(status|description)"
            r"|ROADMAP/payload/planning/value/action_selection/selected/(0|[1-9][0-9]*))", path)
        _v2_require(match and change["op"] == "replace" and path not in seen, "PROGRESS_SCOPE")
        _v2_require(type(value) is str and not _v2_re.search(r"[|\t\r\n\x00\ud800-\udfff]|current\s+epoch\s*:", value, _v2_re.I),
                    "NATIVE_LINE_FORBIDDEN")
        seen.add(path)
        key, group, index, field, slot = match.groups()
        if slot is not None:
            # Only an explicitly reviewed mirror can follow the changed action.
            _v2_require(old["next_action"] in selected and str(selected.index(old["next_action"])) == slot,
                        "CAS_LEAF_MISMATCH")
            parent, key = selected, int(slot)
            mirror = value
        elif group:
            rows = payload["ROADMAP"][group]["value"]
            _v2_require(len(index) <= len(str(len(rows))) and int(index) < len(rows), "CAS_LEAF_MISMATCH")
            parent, key = rows[int(index)], field
            _v2_require(key in parent, "CAS_LEAF_MISMATCH")
        else:
            parent = new
            _v2_require(key in parent, "CAS_LEAF_MISMATCH")
        _v2_require(_v2_sha(_v2_canonical(parent[key])) == change["expected_sha256"],
                    "CAS_LEAF_MISMATCH")
        parent[key] = value
    _v2_require(payload != source, "PROGRESS_UNCHANGED")
    if mirror is not None:
        _v2_require(mirror == new["next_action"] != old["next_action"], "PROGRESS_SCOPE")
    if "native_guards" in payload["STATE"]:
        lines = payload["STATE"]["native_guards"]["value"]["lines"]
        for key, label in (("next_action", "Next action"), ("status", "Status"),
                           ("phase", "Phase"), ("last_check", "Last check")):
            if old[key] == new[key]:
                continue
            rows = [i for i, line in enumerate(lines) if _v2_re.match(r"^\|\s*" + label + r"\s*\|", line, _v2_re.I)]
            if rows or key in ("next_action", "status"):
                _v2_require(len(rows) == 1 and lines[rows[0]] == "| " + label + " | " + old[key] + " |",
                            "MIRROR_ROW_NOT_UNIQUE")
                lines[rows[0]] = "| " + label + " | " + new[key] + " |"
    _v2_payload_schema(payload)
    return payload


def render_migrated_progress(preimage, draft, transition, facts, limit):
    """Reconstruct an edited successor from the verified, unchanged archival draft."""
    _v2_require(draft["transition"] is None and transition["transition_kind"] == "ordinary-progress"
                and transition["invalidation_oid"] == _v2_blob(migrated_event(facts)), "PROGRESS_BINDING_MISMATCH")
    _v2_verify(preimage, draft, limit)
    current = preimage["current_continuity"]
    _v2_transition(transition, current, facts["controller"], preimage["current_receipt_ref_oid"])
    payload = migrated_progress_payload(preimage, facts)
    _, bodies, _ = _v2_wire_pair(draft["state_bytes"], draft["roadmap_bytes"], limit)
    encoded = encode_protected_rows_v1(payload) if _V4_KEY in bodies["STATE"] else payload
    for role, body in bodies.items():
        body["payload"] = encoded[role]
    return _emit_pair(preimage, bodies, transition, draft["archive_pointers"], payload,
                      **draft["limits"], edit_limit=limit)


def _emit_pair(preimage, bodies, transition, archives, payload, max_state_bytes, max_roadmap_bytes, *, edit_limit=None):
    current = preimage["current_continuity"]
    controller = payload["STATE"]["identity"]["value"]["controller_id"]
    effective = transition if transition is not None else current
    for body in bodies.values():
        body["history"] = []
        body["archive_pointers"] = _v2_clone(archives)
        body["continuity"] = _v2_clone(current)
        body["transition"] = _v2_clone(transition)
        for ref in body["artifact_refs"]:
            if ref["role"] == "CONTINUITY_RECEIPT":
                ref["locator"] = effective["expected_receipt_ref"]
    action = payload["STATE"]["continuation"]["value"]["next_action"]
    identity = payload["STATE"]["identity"]["value"]
    raw = {role: _v2_render(body, action, identity) for role, body in bodies.items()}
    _v2_require(len(raw["STATE"]) <= max_state_bytes and len(raw["ROADMAP"]) <= max_roadmap_bytes,
                "complete protected projection exceeds caller/calibration byte limits")
    refs = _v2_artifact_refs(bodies, controller, effective)
    output_hashes = {role: _v2_sha(data) for role, data in raw.items()}
    rows, hashes = preimage["owner_map"], preimage["source_hashes"]
    if edit_limit is not None:
        _, _, decoded = _v2_wire_pair(raw["STATE"], raw["ROADMAP"], edit_limit)
        _v2_require(_v2_same(payload, decoded), "PROGRESS_ROUNDTRIP")
        hashes, rows = output_hashes, _v2_clone(rows)
        values = dict(_v2_leaves({k: {"payload": v} for k, v in payload.items()}, ""))
        for row in rows:
            if row["source_kind"] == "PAIR":
                row["source_sha256"] = hashes[row["source_id"]]
                row["value_sha256"] = _v2_sha(_v2_canonical(values[row["field"]]))
        validate_protected_payload_v2(payload, [r for r in rows if r["source_kind"] == "PAIR"])
    native = preimage["protected_manifest"]["PRESERVED_PAYLOAD"].get("native_episode")
    if native is not None:
        native = dict(native, values=_v2_clone(native["values"]),
                      owner_map=[row.copy() for row in native["owner_map"]])
    return {"schema_version": "implementaudit.canonical-pair-candidate.v2", "authority_ceiling": _V2_AUTHORITY,
            "state_bytes": raw["STATE"], "roadmap_bytes": raw["ROADMAP"], "payload": _v2_clone(payload),
            "source_hashes": _v2_clone(hashes), "owner_map": _v2_clone(rows),
            "artifact_refs": refs, "predecessor_continuity": _v2_clone(current), "transition": _v2_clone(transition),
            "archive_pointers": archives,
            "protected_manifest": _v2_manifest(payload, rows, hashes, current,
                                                preimage["current_receipt_ref_oid"], transition, refs, output_hashes, archives, native),
            "limits": {"max_state_bytes": max_state_bytes, "max_roadmap_bytes": max_roadmap_bytes}}


def derive_hot_pair_v2(preimage: Mapping[str, object], *, transition: Mapping[str, object] | None,
                        archive_pointers: Sequence[Mapping[str, object]], max_state_bytes: int,
                        max_roadmap_bytes: int, profile: str = "pointer-v2") -> dict[str, object]:
    """Deterministically preserve all protected fields; compact only typed history.

    None is an F2 draft with no successor envelope. Non-None transitions must be
    supplied after owner admission and archive anchoring; this pure function
    verifies their algebra, never their native authority or ref currentness.
    """
    return _v2_derive(_v2_revalidate(preimage), transition, archive_pointers, max_state_bytes, max_roadmap_bytes, profile)


def verify_projection_equivalence_v2(preimage: Mapping[str, object], candidate: Mapping[str, object]) -> dict[str, object]:
    """Recompute the full result from exact source bytes; reject every omission.

    Immutable-preimage custody is the caller's responsibility. This checks no
    caller PASS bit, performs no model summary, and creates no authority.
    """
    return _v2_verify(preimage, candidate, PROTECTED_EXPANSION_LIMIT)


def _v2_verify(preimage, candidate, expansion_limit):
    checked = _v2_revalidate(preimage, expansion_limit)
    _v2_object(candidate, _V2_CANDIDATE_KEYS, "candidate")
    limits = _v2_object(candidate["limits"], {"max_state_bytes", "max_roadmap_bytes"}, "candidate limits")
    pointers = _v2_list(candidate["archive_pointers"], "candidate archives")
    count = len(checked["archive_population"])
    if pointers and _v3_is_group(pointers[-1]):
        selected, profile = _expand_archive_group_v1(pointers[-1], checked), "group-v1"
    else:
        _v2_require(len(pointers) >= count, "candidate omits exact retrieval pointers")
        selected, profile = pointers[-count:], "pointer-v2"
    expected = _v2_derive(checked, candidate["transition"], selected, limits["max_state_bytes"], limits["max_roadmap_bytes"], profile)
    _v2_require(_v2_same(candidate, expected), "whole-field projection omission, semantic change or derived binding mismatch")
    return {"schema_version": "implementaudit.projection-equivalence.v2", "authority_ceiling": _V2_AUTHORITY,
            "equivalent": True, "protected_leaf_count": len([row for row in checked["owner_map"] if row["source_kind"] == "PAIR"]),
            "source_hashes": _v2_clone(checked["source_hashes"])}


def render_canonical_model_view_v1(preimage, role):
    """Render one fully verified role with local columns and spelled-out enums.

    This derivative binds exact wire bytes and grants no currentness. The
    caller retains its existing pointer/receipt and closing-currentness gates.
    """
    return _v2_model_view(preimage, role, PROTECTED_EXPANSION_LIMIT)


def _v2_model_view(preimage, role, expansion_limit):
    checked = _v2_revalidate(preimage, expansion_limit)
    return _v2_render_model_view(checked["bodies"], checked["payload"], checked["source_hashes"], role)


def _v2_model_view_pair(state_bytes, roadmap_bytes, role, expansion_limit):
    # Internal display route after the owner has verified the exact pair. This
    # does not validate artifact/owner-map custody or create a currentness token.
    raw, bodies, payload = _v2_wire_pair(state_bytes, roadmap_bytes, expansion_limit)
    return _v2_render_model_view(bodies, payload, {name: _v2_sha(data) for name, data in raw.items()}, role)


def _v2_render_model_view(bodies, payload, hashes, role):
    _v2_enum(role, {"STATE", "ROADMAP"}, "model-view role")
    body = dict(bodies[role], payload=_v2_clone(payload[role]))
    for owner_role, group, sub, (columns, _codes) in _V4_LISTS:
        if owner_role != role:
            continue
        rows = body["payload"][group]["value"]
        rows = rows[sub] if sub else rows
        if rows:
            rows[:] = [list(columns)] + [[row[column] for column in columns] for row in rows]
    return _v2_canonical({"schema": "implementaudit.canonical-model-view.v1",
                          "authority_ceiling": _V2_AUTHORITY,
                          "source_sha256": hashes[role], "body": body}) + b"\n"
