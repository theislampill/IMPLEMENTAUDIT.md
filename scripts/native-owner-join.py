#!/usr/bin/env python3
"""Pure join of a driver RESULT record and a native-job-owner record.

classify(result_bytes, owner_bytes, run_id, operation_id) returns one
classification. Either input may be None (absent).

classify_journal(journal_bytes, owner_bytes, run_id, operation_id) takes the
driver's JSONL journal instead: its single FINAL line is the RESULT. A journal
that is absent, empty, or whose lines carry no FINAL has an absent result. Any
torn, unparseable, non-object, duplicate-key or non-UTF-8 line, a last line
without its newline, more than one FINAL, or a FINAL that is not the last line
makes the result RECORD_INVALID. Nothing is reconstructed from the journal's
other records. Record contents are data:
nothing in them is executed or followed, and nothing is reconstructed as
success. Only RESULT_PRESENT_RETIRED permits a new attempt to proceed without
reconciliation; every other class requires reconciliation.

The driver RESULT (the FINAL line) must be one JSON object carrying at least:
  run_id, operation_id   non-empty strings
  status                 string
  unknown                list of strings (effects whose outcome is UNKNOWN)
  interrupted            bool
  operation              the owner operation binding the driver admitted (object)
  operation_sha256       sha256 hex of that binding's canonical bytes (the
                         canonical_v1 form of scripts/native-owner-binding.py:
                         sorted keys, compact separators, ASCII)
Optional, typed when present: journal_write_failures (non-negative integer; the
health driver's count of failed journal writes) and setup_uncertain (list of
strings; the rotation caller's setup-scope uncertainty, outside canonical
rotation mutations). A missing required field or a wrong type is
RECORD_INVALID; other fields are opaque.
The result is bound to the owner INSTANCE: its operation must equal the owner
record's "operation" binding byte for byte (canonical form) and its
operation_sha256 must be the sha256 of the owner's canonical binding, else
IDENTITY_MISMATCH. So a journal from one owner attempt never joins with the
record of another attempt that reused the same run/operation ids (owner_pid,
owner_creation_filetime and started_monotonic_ns differ).
A success status is also bound to the owner OPERATION KIND: the rotation
caller's CANONICAL_ROTATION_ROTATED only with the deterministic performance
profile, the health driver's COMPLETED_ONE_BOUNDED_ENTRY / STAGE_A_ONLY_COMPLETED
only with a null profile; otherwise IDENTITY_MISMATCH (wrong kind of driver).

The owner record is validated strictly against implementaudit.native-job-owner
v1, including its canonical byte form (sorted keys, compact separators, ASCII,
one trailing newline), so a torn or rewritten record is RECORD_INVALID. Under a
performance profile its measured_operation is checked for consistency: every
field typed and non-negative, bounds equal to the profile's constants, and
within_time (elapsed_ns <= 60_000_000_000), within_memory (aggregate Job peak
<= 201326592, false when unknown) and within_helper_memory (driver peak working
set <= 67108864, null exactly when that peak is null) equal to their
recomputation from the recorded numbers; any inconsistency is RECORD_INVALID.

DECISION (D7 review 2, finding 2): the measured results are performance
evidence, NOT a containment or reconciliation gate. A consistent within_*: false
does not change the classification or proceed_without_reconciliation. The output
carries them separately as measured_within_bounds: true/false, or null when
there is no valid profiled owner record or any measured value is unknown, so no
consumer can read a proceed as a performance pass.

Classes, first match wins: RECORD_INVALID, IDENTITY_MISMATCH,
UNKNOWN_NO_OWNER_RECORD, RETIREMENT_INCOMPLETE, RETIRED_RESULT_MISSING,
RESULT_PRESENT_FORCED_RETIRED, then for a retired, unforced run with a result:
  RESULT_UNKNOWN_EFFECTS_RETIRED  unknown or setup_uncertain is non-empty, or
                                  interrupted is true
  RESULT_NOT_COMPLETED_RETIRED    journal_write_failures > 0, or status is not
                                  a successful completion
  RESULT_PRESENT_RETIRED          status in SUCCESS_STATUSES (of the owner's
                                  operation kind), unknown == [],
                                  setup_uncertain == [], interrupted false,
                                  journal_write_failures == 0 (the only proceed
                                  class)
Content never raises: wrong types, deep nesting (RecursionError) and oversized
numbers are RECORD_INVALID.

CLI (writes nothing; prints one JSON object to stdout; exit 0 when classified,
2 on usage error):
  native-owner-join.py --run-id ID --operation-id ID (--result PATH | --result-journal PATH)
                       --owner-record PATH
A missing file is "absent"; any other unreadable path is RECORD_INVALID.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys

SCHEMA = "implementaudit.native-owner-join"
SCHEMA_VERSION = 1
OWNER_SCHEMA = "implementaudit.native-job-owner"
OWNER_SCHEMA_VERSION = 1
MAX_RECORD_BYTES = 16 * 1024 * 1024
MAX_JOURNAL_BYTES = 256 * 1024 * 1024

OWNER_KEYS = frozenset({
    "schema", "schema_version", "run_id", "operation_id", "owner", "job", "driver",
    "spawn_error", "cutoff", "timestamps", "FORCED", "RETIRED", "members",
    "unopened_members", "census", "census_errors", "peak_job_memory_bytes", "operation",
    "measured_operation"})
OPERATION_KEYS = frozenset({
    "schema", "run_id", "operation_id", "owner_pid", "owner_creation_filetime", "performance_profile",
    "started_monotonic_ns", "deadline_monotonic_ns", "cutoff_ms"})
DETERMINISTIC_PROFILE = "windows-deterministic-canonical-operation-v1"
PROFILES = frozenset({DETERMINISTIC_PROFILE})
# The constants scripts/native-job-owner.py adopts for each profile (its PROFILE_BOUNDS); a record must equal them.
PROFILE_BOUNDS = {DETERMINISTIC_PROFILE: {"time_ms": 60000, "memory_bytes": 201326592,
                                          "helper_peak_working_set_bytes": 67108864}}
DRIVER_PEAK_SOURCE = "GetProcessMemoryInfo"
MEASURED_KEYS = frozenset({"elapsed_ns", "elapsed_ms", "start_to_spawn_ns", "peak_job_memory_bytes", "bounds",
                           "within_time", "within_memory", "driver_process_peak", "within_helper_memory"})
DRIVER_PEAK_KEYS = frozenset({"peak_working_set_bytes", "peak_pagefile_bytes", "source", "observed_after_exit",
                              "error"})
OPERATION_SCHEMA = "implementaudit.native-owner-operation.v1"
RETIRED_KEYS = frozenset({"attested", "status", "reasons", "evidence"})
FORCED_KEYS = frozenset({
    "reason", "trigger", "requested_wall_ns", "requested_mono_ns", "offset_ms",
    "accounting_before", "terminate_returned", "terminate_error", "exit_code_used"})
FORCED_REASONS = frozenset({"CUTOFF", "RESIDUAL_MEMBERS_AFTER_DRIVER_EXIT", "DRIVER_NOT_IN_JOB"})
PROCEED_CLASS = "RESULT_PRESENT_RETIRED"
UNKNOWN_EFFECTS_CLASS = "RESULT_UNKNOWN_EFFECTS_RETIRED"
NOT_COMPLETED_CLASS = "RESULT_NOT_COMPLETED_RETIRED"
# The driver's (scripts/native-health-entry.py) only successful-completion statuses: main() exits 0 on exactly
# these (COMPLETED_ONE_BOUNDED_ENTRY for --scope full, STAGE_A_ONLY_COMPLETED for --scope stage-a-only,
# HEALTH_ONLY_COMPLETED for --scope health-only). Every
# other status (REFUSED*, STOPPED*, COMPLETED_WITH_INCOMPLETE_RETIREMENT, COMPLETED_WITH_INCOMPLETE_JOURNAL,
# STAGE_A_ONLY_* downgrades) is not.
# The deterministic rotation caller (scripts/native-rotation-entry.py) completes only with CANONICAL_ROTATION_ROTATED
# (exit 0). Its NOT_TRIGGERED / RECOVERED_PRIOR / VERIFIED_WINNER / REFUSED_* statuses are not completions here.
SUCCESS_STATUSES = frozenset({"COMPLETED_ONE_BOUNDED_ENTRY", "STAGE_A_ONLY_COMPLETED", "HEALTH_ONLY_COMPLETED",
                              "CANONICAL_ROTATION_ROTATED"})
# Each success status belongs to one driver kind, and each kind to one owner operation kind: the rotation caller
# runs only under the deterministic profile, the health driver only without a profile. A success status under the
# other kind's owner record is IDENTITY_MISMATCH (the wrong kind of driver for this owner operation).
SUCCESS_PROFILE = {"CANONICAL_ROTATION_ROTATED": DETERMINISTIC_PROFILE,
                   "COMPLETED_ONE_BOUNDED_ENTRY": None, "STAGE_A_ONLY_COMPLETED": None,
                   "HEALTH_ONLY_COMPLETED": None}
SHA256_HEX = re.compile(r"[0-9a-f]{64}\Z")


class Invalid(ValueError):
    pass


def _reject_constant(token):
    raise Invalid("non-finite number %s" % token)


def _no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise Invalid("duplicate key %r" % key)
        out[key] = value
    return out


def parse_object(data):
    """Exactly one JSON object, UTF-8, no duplicate keys, no NaN/Infinity."""
    if type(data) is not bytes:
        raise Invalid("record is not bytes")
    if len(data) > MAX_RECORD_BYTES:
        raise Invalid("record too large")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Invalid("not UTF-8: %s" % exc)
    try:
        obj = json.loads(text, object_pairs_hook=_no_duplicates, parse_constant=_reject_constant)
    except ValueError as exc:  # includes JSONDecodeError, Invalid and the int-digit limit
        raise Invalid("not one JSON value: %s" % exc)
    except RecursionError:  # nesting deeper than the decoder's recursion limit is content, not a crash
        raise Invalid("not one JSON value: nesting too deep")
    if type(obj) is not dict:
        raise Invalid("not a JSON object")
    return obj


def _identity(obj):
    run_id, operation_id = obj.get("run_id"), obj.get("operation_id")
    if type(run_id) is not str or type(operation_id) is not str or not run_id or not operation_id:
        raise Invalid("run_id/operation_id missing or not non-empty strings")
    return run_id, operation_id


def binding_canonical(binding):
    """The canonical bytes of an owner operation binding: identical to native-owner-binding.canonical_v1."""
    return json.dumps(binding, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def validate_result(data):
    """The result's facts the join decides on; raises Invalid when any is missing or mistyped."""
    obj = parse_object(data)
    identity = _identity(obj)
    status, unknown, interrupted = obj.get("status"), obj.get("unknown"), obj.get("interrupted")
    if type(status) is not str or not status:
        raise Invalid("status missing or not a non-empty string")
    if type(unknown) is not list or not all(type(u) is str for u in unknown):
        raise Invalid("unknown missing or not a list of strings")
    if type(interrupted) is not bool:
        raise Invalid("interrupted missing or not a bool")
    operation, digest = obj.get("operation"), obj.get("operation_sha256")
    if type(operation) is not dict:
        raise Invalid("operation binding missing or not an object")
    if type(digest) is not str or not SHA256_HEX.match(digest):
        raise Invalid("operation_sha256 missing or not a sha256 hex string")
    try:
        canonical = binding_canonical(operation)
    except (ValueError, RecursionError) as exc:
        raise Invalid("operation binding not serialisable: %s" % type(exc).__name__)
    # Optional, but typed when present: the health driver's count of failed journal writes, and the rotation
    # caller's setup-scope uncertainty (effects outside canonical rotation mutations, e.g. retained handles).
    failures = obj.get("journal_write_failures", 0)
    if type(failures) is not int or failures < 0:
        raise Invalid("journal_write_failures present but not a non-negative integer")
    setup_uncertain = obj.get("setup_uncertain", [])
    if type(setup_uncertain) is not list or not all(type(u) is str for u in setup_uncertain):
        raise Invalid("setup_uncertain present but not a list of strings")
    return {"identity": identity, "status": status, "unknown": unknown, "interrupted": interrupted,
            "operation": canonical, "operation_sha256": digest, "journal_write_failures": failures,
            "setup_uncertain": setup_uncertain}


def _count(value):
    """A non-negative JSON integer (never a bool)."""
    return type(value) is int and value >= 0


def _positive_or_null(value):
    return value is None or (type(value) is int and value > 0)


def validate_measured(profile, measured, record_peak_job):
    """Consistency of the owner's measured_operation with its own numbers and the profile's constants.

    Returns measured_within_bounds: True/False, or None when a measured value is unknown. Raises Invalid on any
    wrong type, negative value, bound differing from the profile's constants, or recorded predicate that does not
    equal its recomputation. Performance evidence only: it is not a containment or reconciliation gate."""
    if type(measured) is not dict or set(measured) != MEASURED_KEYS:
        raise Invalid("measured_operation has the wrong shape")
    bounds = measured["bounds"]
    expected = PROFILE_BOUNDS[profile]
    if type(bounds) is not dict or set(bounds) != set(expected) \
            or not all(type(bounds[k]) is int and bounds[k] == v for k, v in expected.items()):
        raise Invalid("measured_operation bounds differ from the profile's constants")
    elapsed, peak_job = measured["elapsed_ns"], measured["peak_job_memory_bytes"]
    spawn = measured["start_to_spawn_ns"]
    if not _count(elapsed) or type(measured["elapsed_ms"]) is not int \
            or measured["elapsed_ms"] != elapsed // 1_000_000 \
            or not (spawn is None or (_count(spawn) and spawn <= elapsed)) \
            or not (peak_job is None or _count(peak_job)) or peak_job != record_peak_job \
            or type(record_peak_job) is bool:
        raise Invalid("measured_operation elapsed/spawn/peak values are mistyped, negative or inconsistent")
    peak = measured["driver_process_peak"]
    if type(peak) is not dict or set(peak) != DRIVER_PEAK_KEYS:
        raise Invalid("measured_operation driver_process_peak has the wrong shape")
    working_set, error = peak["peak_working_set_bytes"], peak["error"]
    if not _positive_or_null(working_set) or not _positive_or_null(peak["peak_pagefile_bytes"]) \
            or (working_set is None) != (peak["peak_pagefile_bytes"] is None) \
            or (working_set is None) == (error is None) \
            or not (error is None or type(error) is str or type(error) is int) \
            or type(peak["observed_after_exit"]) is not bool \
            or (working_set is not None and peak["observed_after_exit"] is not True) \
            or type(peak["source"]) is not str or peak["source"] != DRIVER_PEAK_SOURCE:
        raise Invalid("measured_operation driver_process_peak values are mistyped or inconsistent")
    within_time = elapsed <= expected["time_ms"] * 1_000_000
    within_memory = peak_job is not None and peak_job <= expected["memory_bytes"]
    within_helper = None if working_set is None else working_set <= expected["helper_peak_working_set_bytes"]
    for key, value in (("within_time", within_time), ("within_memory", within_memory),
                       ("within_helper_memory", within_helper)):
        recorded = measured[key]
        if not (recorded is None or type(recorded) is bool) or recorded is not value:
            raise Invalid("measured_operation %s differs from its recomputation from the recorded numbers" % key)
    if peak_job is None or working_set is None:
        return None
    return within_time and within_memory and within_helper


def validate_owner(data):
    """(identity, attested, forced, canonical binding, performance profile, measured_within_bounds); raises Invalid."""
    obj = parse_object(data)
    try:
        canonical = (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                                allow_nan=False) + "\n").encode("ascii")
    except (ValueError, RecursionError) as exc:
        raise Invalid("owner record not serialisable: %s" % type(exc).__name__)
    if data != canonical:
        raise Invalid("owner record is not in canonical byte form")
    if set(obj) != OWNER_KEYS:
        raise Invalid("owner record keys differ from the v1 schema")
    if obj["schema"] != OWNER_SCHEMA or type(obj["schema_version"]) is not int \
            or obj["schema_version"] != OWNER_SCHEMA_VERSION:
        raise Invalid("owner record schema/version not recognised")
    identity = _identity(obj)
    operation = obj["operation"]
    if type(operation) is not dict or set(operation) != OPERATION_KEYS \
            or operation["schema"] != OPERATION_SCHEMA \
            or (operation["run_id"], operation["operation_id"]) != identity \
            or not all(type(operation[k]) is int for k in
                       ("owner_pid", "started_monotonic_ns", "deadline_monotonic_ns", "cutoff_ms")) \
            or operation["deadline_monotonic_ns"] - operation["started_monotonic_ns"] \
            != operation["cutoff_ms"] * 1_000_000:
        raise Invalid("operation binding has the wrong shape or disagrees with the record")
    profile = operation["performance_profile"]
    if (operation["owner_creation_filetime"] is not None and type(operation["owner_creation_filetime"]) is not int) \
            or (profile is not None and (type(profile) is not str or profile not in PROFILES)):
        raise Invalid("operation owner identity or performance profile not recognised")
    record_peak_job = obj["peak_job_memory_bytes"]
    if not (record_peak_job is None or _count(record_peak_job)):
        raise Invalid("peak_job_memory_bytes is not null or a non-negative integer")
    measured, within_bounds = obj["measured_operation"], None
    if profile is None:
        if measured is not None:
            raise Invalid("measured_operation present without a performance profile")
    else:
        within_bounds = validate_measured(profile, measured, record_peak_job)
    retired = obj["RETIRED"]
    if type(retired) is not dict or set(retired) != RETIRED_KEYS:
        raise Invalid("RETIRED has the wrong shape")
    attested, status, reasons = retired["attested"], retired["status"], retired["reasons"]
    if type(attested) is not bool or type(reasons) is not list \
            or not all(type(r) is str for r in reasons) or type(retired["evidence"]) is not dict:
        raise Invalid("RETIRED fields have the wrong types")
    if attested != (status == "RETIRED") or attested != (reasons == []) \
            or status not in ("RETIRED", "INCOMPLETE"):
        raise Invalid("RETIRED attested/status/reasons are inconsistent")
    forced = obj["FORCED"]
    if forced is not None:
        if type(forced) is not dict or set(forced) != FORCED_KEYS:
            raise Invalid("FORCED has the wrong shape")
        if type(forced["reason"]) is not str or forced["reason"] not in FORCED_REASONS \
                or type(forced["terminate_returned"]) is not bool:
            raise Invalid("FORCED reason/terminate_returned not recognised")
    for key, kind in (("owner", dict), ("job", dict), ("cutoff", dict), ("timestamps", dict),
                      ("members", list), ("unopened_members", list), ("census", dict),
                      ("census_errors", list)):
        if type(obj[key]) is not kind:
            raise Invalid("%s has the wrong type" % key)
    for key in ("driver", "spawn_error"):
        if obj[key] is not None and type(obj[key]) is not dict:
            raise Invalid("%s has the wrong type" % key)
    return identity, attested, forced is not None, binding_canonical(operation), profile, within_bounds


def journal_final(journal):
    """The single FINAL line of a driver journal, None when no FINAL was written; raises Invalid.

    Only whole, newline-terminated lines count; every line must parse as one JSON object."""
    if isinstance(journal, Invalid):
        raise journal
    if journal is None or journal == b"":
        return None
    if type(journal) is not bytes:
        raise Invalid("journal is not bytes")
    if len(journal) > MAX_JOURNAL_BYTES:
        raise Invalid("journal too large")
    if not journal.endswith(b"\n"):
        raise Invalid("journal ends with a torn line")
    lines = journal[:-1].split(b"\n")
    finals = []
    for index, line in enumerate(lines):
        try:
            obj = parse_object(line)
        except Invalid as exc:
            raise Invalid("journal line %d: %s" % (index + 1, exc))
        if obj.get("kind") == "FINAL":
            finals.append(index)
    if not finals:
        return None
    if len(finals) > 1:
        raise Invalid("journal has %d FINAL lines" % len(finals))
    if finals[0] != len(lines) - 1:
        raise Invalid("journal FINAL is not the last line")
    return lines[finals[0]]


# Never raise on record content: every content-reachable failure is Invalid by an explicit type check. This net
# only keeps the contract if a check were ever missed; its reason names the escaped type so a test can see it.
UNEXPECTED = "UNEXPECTED_CONTENT_EXCEPTION:"


def classify_journal(journal_bytes, owner_bytes, run_id, operation_id):
    """classify() with the driver journal as the RESULT source. Never writes, never raises on content."""
    try:
        final = journal_final(journal_bytes)
    except Invalid as exc:
        return _classify("invalid", None, ["result: %s" % exc], owner_bytes, run_id, operation_id)
    except Exception as exc:
        return _classify("invalid", None, ["result: " + UNEXPECTED + type(exc).__name__], owner_bytes, run_id,
                         operation_id)
    if final is None:
        return _classify("absent", None, [], owner_bytes, run_id, operation_id)
    return classify(final, owner_bytes, run_id, operation_id)


def classify(result_bytes, owner_bytes, run_id, operation_id):
    """Return the join classification. Never writes, never raises on record content."""
    reasons = []
    result_state, result = "absent", None
    if result_bytes is not None:
        try:
            result = validate_result(result_bytes)
            result_state = "valid"
        except Invalid as exc:
            result_state = "invalid"
            reasons.append("result: %s" % exc)
        except Exception as exc:
            result_state = "invalid"
            reasons.append("result: " + UNEXPECTED + type(exc).__name__)
    return _classify(result_state, result, reasons, owner_bytes, run_id, operation_id)


def _classify(result_state, result, reasons, owner_bytes, run_id, operation_id):
    expected = (run_id, operation_id)
    result_identity = result["identity"] if result is not None else None
    owner_state, owner_identity, owner_operation = "absent", None, None
    owner_attested = owner_forced = owner_profile = measured_within_bounds = None
    if owner_bytes is not None:
        try:
            (owner_identity, owner_attested, owner_forced, owner_operation, owner_profile,
             measured_within_bounds) = validate_owner(owner_bytes)
            owner_state = "valid"
        except Invalid as exc:
            owner_state = "invalid"
            reasons.append("owner: %s" % exc)
        except Exception as exc:
            owner_state = "invalid"
            reasons.append("owner: " + UNEXPECTED + type(exc).__name__)
    if owner_state != "valid":
        owner_identity = owner_attested = owner_forced = owner_operation = owner_profile = None
        measured_within_bounds = None
    binding_mismatch = (result is not None and owner_operation is not None
                        and (result["operation"] != owner_operation
                             or result["operation_sha256"] != hashlib.sha256(owner_operation).hexdigest()))
    # A success status is only a success of its own driver kind under its own owner operation kind.
    kind_mismatch = (result is not None and owner_state == "valid" and result["status"] in SUCCESS_PROFILE
                     and SUCCESS_PROFILE[result["status"]] != owner_profile)

    if "invalid" in (result_state, owner_state):
        classification = "RECORD_INVALID"
    elif (result_identity not in (None, expected)) or (owner_identity not in (None, expected)):
        classification = "IDENTITY_MISMATCH"
        reasons.append("expected %r, result %r, owner %r" % (expected, result_identity, owner_identity))
    elif binding_mismatch:
        classification = "IDENTITY_MISMATCH"
        reasons.append("result operation binding (or its sha256) differs from the owner record's binding")
    elif kind_mismatch:
        classification = "IDENTITY_MISMATCH"
        reasons.append("result status %r is a success of a different driver kind than this owner operation "
                       "(performance_profile %r)" % (result["status"], owner_profile))
    elif owner_state == "absent":
        classification = "UNKNOWN_NO_OWNER_RECORD"
    elif not owner_attested:
        classification = "RETIREMENT_INCOMPLETE"
    elif result_state == "absent":
        classification = "RETIRED_RESULT_MISSING"
    elif owner_forced:
        classification = "RESULT_PRESENT_FORCED_RETIRED"
    elif result["unknown"] or result["interrupted"] or result["setup_uncertain"]:
        classification = UNKNOWN_EFFECTS_CLASS
        reasons.append("result reports unknown=%r interrupted=%r setup_uncertain=%r"
                       % (result["unknown"], result["interrupted"], result["setup_uncertain"]))
    elif result["journal_write_failures"]:
        classification = NOT_COMPLETED_CLASS
        reasons.append("result reports %d journal write failure(s): its journal is incomplete"
                       % result["journal_write_failures"])
    elif result["status"] not in SUCCESS_STATUSES:
        classification = NOT_COMPLETED_CLASS
        reasons.append("result status %r is not a successful completion" % result["status"][:200])
    else:
        classification = PROCEED_CLASS
    proceed = classification == PROCEED_CLASS
    return {
        "schema": SCHEMA, "schema_version": SCHEMA_VERSION,
        "run_id": run_id, "operation_id": operation_id,
        "classification": classification,
        "proceed_without_reconciliation": proceed,
        "reconciliation_required": not proceed,
        "result_record": result_state, "owner_record": owner_state,
        "owner_forced": owner_forced, "owner_attested": owner_attested,
        # Performance evidence, never a proceed condition: true/false from a consistent measured_operation, null
        # without a valid profiled owner record or when a measured value is unknown.
        "measured_within_bounds": measured_within_bounds,
        "reasons": reasons,
    }


def read_optional(path, limit=MAX_RECORD_BYTES):
    """bytes, None when the file does not exist, or Invalid for any other failure."""
    try:
        with open(path, "rb") as handle:
            data = handle.read(limit + 1)
    except FileNotFoundError:
        return None
    except OSError as exc:
        return Invalid("unreadable: %s" % exc.__class__.__name__)
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(prog="native-owner-join.py")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--operation-id", required=True)
    result = parser.add_mutually_exclusive_group(required=True)
    result.add_argument("--result")
    result.add_argument("--result-journal")
    parser.add_argument("--owner-record", required=True)
    opts = parser.parse_args(argv)
    owner = read_optional(opts.owner_record)
    # an unreadable existing path is presented to classify as non-record bytes
    owner = b"" if isinstance(owner, Invalid) else owner
    if opts.result_journal is not None:
        out = classify_journal(read_optional(opts.result_journal, MAX_JOURNAL_BYTES), owner,
                               opts.run_id, opts.operation_id)
    else:
        data = read_optional(opts.result)
        out = classify(b"" if isinstance(data, Invalid) else data, owner, opts.run_id, opts.operation_id)
    sys.stdout.write(json.dumps(out, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
