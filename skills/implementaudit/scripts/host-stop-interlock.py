#!/usr/bin/env python3
"""Read Stop attribution; refuse unsupported host-effect acceptance."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import time
import types
from pathlib import Path



RESULT_SCHEMA = "implementaudit.host-stop-interlock-result.v1"


HOST_NAMESPACE = "codex"


STORE_DIRECTORY = "host-session-binding-v1"


MAX_INPUT_BYTES = 65536


MAX_PROXIMAL_SELECTION_BYTES = 131072


MAX_IDENTIFIER_BYTES = 1024


MAX_IGNORED_TEXT = 4096


REQUIRED_EVENT_KEYS = {
    "session_id",
    "turn_id",
    "hook_event_name",
    "stop_hook_active",
    "last_assistant_message",
}


OPTIONAL_EVENT_KEYS = {"cwd", "transcript_path", "model", "permission_mode", "abnormality_cognition"}


IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:@+\-]{0,1023}")


class InterlockUnavailable(RuntimeError):
    """The Stop event cannot be safely translated into an owner result."""


def unique_object(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise InterlockUnavailable("hook input contains a duplicate JSON member")
    return value


def exact_identifier(value, label):
    if (
        not isinstance(value, str)
        or len(value.encode("utf-8")) > MAX_IDENTIFIER_BYTES
        or IDENTIFIER.fullmatch(value) is None
    ):
        raise InterlockUnavailable(f"invalid {label}")
    return value


def ignored_text(value, label):
    if (
        not isinstance(value, str)
        or len(value.encode("utf-8")) > MAX_IGNORED_TEXT
        or any(ord(character) < 32 for character in value)
    ):
        raise InterlockUnavailable(f"invalid {label}")


def assistant_message(value):
    if (
        not isinstance(value, str)
        or not value
        or len(value.encode("utf-8")) > MAX_INPUT_BYTES
        or any(ord(character) < 32 and character not in "\t\r\n" for character in value)
    ):
        raise InterlockUnavailable("invalid last_assistant_message")
    return value


def read_event(raw = None):
    if raw is None:
        raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise InterlockUnavailable("hook input is oversized")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise InterlockUnavailable("hook input is malformed") from error
    if (
        not isinstance(value, dict)
        or not REQUIRED_EVENT_KEYS.issubset(value)
        or not set(value).issubset(REQUIRED_EVENT_KEYS | OPTIONAL_EVENT_KEYS)
    ):
        raise InterlockUnavailable("hook input has the wrong shape")
    if value["hook_event_name"] != "Stop":
        raise InterlockUnavailable("hook event is foreign")
    exact_identifier(value["session_id"], "session_id")
    exact_identifier(value["turn_id"], "turn_id")
    if type(value["stop_hook_active"]) is not bool:
        raise InterlockUnavailable("invalid stop_hook_active")
    if value["last_assistant_message"] is not None:
        assistant_message(value["last_assistant_message"])
    for key in {"cwd", "transcript_path", "model", "permission_mode"} & set(value):
        if key == "transcript_path" and value[key] is None:
            continue
        ignored_text(value[key], key)
    return value


def exact_installed_path(raw, *, directory):
    """Use the recovery input adapter's physical, non-aliased path contract."""
    if (not isinstance(raw, str) or not raw or len(raw) > 4096
            or any(ord(character) < 32 for character in raw)):
        raise InterlockUnavailable("installed path is unavailable")
    path = Path(raw)
    if not path.is_absolute():
        raise InterlockUnavailable("installed path is not absolute")
    try:
        resolved = path.resolve(strict=True)
        info = path.stat()
    except (OSError, RuntimeError) as error:
        raise InterlockUnavailable("installed path is unavailable") from error
    if (os.path.normcase(str(path)) != os.path.normcase(str(resolved))
            or path.is_symlink()
            or getattr(info, "st_file_attributes", 0) & 0x400
            or (not stat.S_ISDIR(info.st_mode) if directory
                else not stat.S_ISREG(info.st_mode))):
        raise InterlockUnavailable("installed path is aliased or unsafe")
    return path


def path_present(path):
    """Only a definite missing path is absence; custody errors refuse."""
    try:
        os.lstat(path)
    except FileNotFoundError:
        return False
    return True


def plugin_store():
    """Bind H0 to both physical owner components, never a flattened name."""
    if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
        raise InterlockUnavailable("isolated fixed hook invocation required")
    script = exact_installed_path(str(Path(__file__).absolute()), directory=False)
    root = exact_installed_path(os.environ.get("PLUGIN_ROOT"), directory=True)
    if root != script.parents[3]:
        raise InterlockUnavailable("PLUGIN_ROOT differs from executing handler")
    plugin, marketplace, cache, plugins = (
        root.parent, root.parent.parent, root.parent.parent.parent,
        root.parent.parent.parent.parent,
    )
    if cache.name != "cache" or plugins.name != "plugins":
        raise InterlockUnavailable("installed cache identity is invalid")
    if not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name)
               for name in (marketplace.name, plugin.name)):
        raise InterlockUnavailable("installed owner component is invalid")
    # Same owner mapping as codex-recovery-prompt-input.py. Flattened native
    # names can collide; the physical marketplace/plugin pair is the H0 authority key.
    owner_data = plugins / "data" / marketplace.name / plugin.name
    native_data = plugins / "data" / (plugin.name + "-" + marketplace.name)
    raw_data = os.environ.get("PLUGIN_DATA")
    if raw_data not in (str(owner_data), str(native_data)):
        raise InterlockUnavailable("PLUGIN_DATA differs from physical owner")
    def optional_directory(path):
        # Plugin data may not exist yet. Validate the existing physical
        # ancestor; create and enumerate nothing.
        ancestor = path
        while not path_present(ancestor):
            parent = ancestor.parent
            if parent == ancestor:
                raise InterlockUnavailable("installed data ancestor is unavailable")
            ancestor = parent
        exact_installed_path(str(ancestor), directory=True)
        try:
            resolved = path.resolve(strict=False)
        except (OSError, RuntimeError) as error:
            raise InterlockUnavailable("installed data path is unavailable") from error
        if os.path.normcase(str(path)) != os.path.normcase(str(resolved)):
            raise InterlockUnavailable("installed data path is aliased")
        return path

    optional_directory(Path(raw_data))
    return optional_directory(owner_data / STORE_DIRECTORY)


def json_result(
    result, label, *, permit_stderr = False
):
    if (
        (result.stderr and not permit_stderr)
        or not result.stdout.endswith("\n")
        or "\n" in result.stdout[:-1]
    ):
        raise InterlockUnavailable(f"{label} returned an invalid result")
    try:
        value = json.loads(result.stdout, object_pairs_hook=unique_object)
    except (TypeError, json.JSONDecodeError) as error:
        raise InterlockUnavailable(f"{label} returned malformed JSON") from error
    if not isinstance(value, dict):
        raise InterlockUnavailable(f"{label} returned the wrong shape")
    return value


def stop_event_id(event, binding):
    identity = {
        "schema": "implementaudit.codex-stop-event.v1",
        "host_id": HOST_NAMESPACE,
        "host_session_id": event["session_id"],
        "turn_id": event["turn_id"],
        "binding_generation": binding["binding_generation"],
        "continuity_generation": binding["applicable_continuity_generation"],
        "continuity_receipt": binding["applicable_continuity_receipt"],
        "last_assistant_message_digest": "sha256:"
        + hashlib.sha256(event["last_assistant_message"].encode("utf-8")).hexdigest(),
    }
    digest = hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return f"codex-stop-v1-{digest}"


def consume_proximal_selection(
    store,
    event,
    binding,
    binding_core,
    selection,
):
    """Mechanical custody API only; native Stop never calls this operation."""
    command = [
        sys.executable, str(binding_core), "--store", str(store),
        "consume-proximal-action", "--host-id", HOST_NAMESPACE,
        "--host-session-id", event["session_id"],
        "--binding-generation", binding["binding_generation"],
        "--controller-id", binding["controller_id"],
        "--claim-id", binding["claim_id"],
        "--explicit-run-root", binding["explicit_run_root"],
        "--repository-identity", binding["repository_identity"],
        "--git-common-directory-identity", binding["git_common_directory_identity"],
        "--worktree-identity", binding["worktree_identity"],
        "--continuity-generation", binding["applicable_continuity_generation"],
        "--continuity-receipt", binding["applicable_continuity_receipt"],
        "--event-id", stop_event_id(event, binding),
        "--turn-id", event["turn_id"],
    ]
    canonical = json.dumps(
        selection, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    if len(canonical.encode("utf-8")) > MAX_PROXIMAL_SELECTION_BYTES:
        raise InterlockUnavailable("proximal action selection transport is oversized")
    result = run_binding_core(binding_core, command[2:], input_text=canonical)
    value = json_result(result, "proximal action consumption")
    if result.returncode != 0 or value.get("status") != "PROXIMAL_ACTION_CONSUMED":
        raise InterlockUnavailable("proximal action selection was not consumed")
    return value


BINDING_CORE_SHA256 = 'd184cf726818127e2da6ed1123bb8485de9a4c4a9ef7f5c9c3c1bad778c44505'
MAX_CORE_BYTES = 131072


def emit(payload):
    if len(sys.argv) > 1 and sys.argv[1] == "--codex-stop-policy":
        # Codex StopCommandOutputWire denies unknown fields. Proof metadata
        # stays in private receipts, never in the native response.
        permitted = {"decision", "reason", "systemMessage"}
        print(json.dumps({key: value for key, value in payload.items() if key in permitted},
                         sort_keys=True, separators=(",", ":")))
        return
    value = {"schema": RESULT_SCHEMA, **payload, "host_activation_proven": False,
             "enforcement_available": False, "effect_accepted": False}
    print(json.dumps(value, sort_keys=True, separators=(",", ":")))


def load_pinned_owner(path, expected_path, expected_sha256, maximum):
    """Compile exactly one buffer selected by this owner's fixed source pin."""
    if path != expected_path:
        raise InterlockUnavailable("foreign binding source member")
    nodes = []
    for node in (path, *path.parents):
        info = node.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise InterlockUnavailable("aliased binding source")
        nodes.append((node, info))
    selected = nodes[0][1]
    if not stat.S_ISREG(selected.st_mode) or selected.st_nlink != 1 or selected.st_size > maximum:
        raise InterlockUnavailable("unsafe binding source")

    def common(info):
        # Windows has a creation time as st_ctime for a path and, from CPython
        # 3.12, a change time for an open file. Compare it only within one kind.
        return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
                info.st_size, info.st_mtime_ns)

    def identity(info):
        return (*common(info), info.st_ctime_ns)

    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                 | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as handle:
        before = os.fstat(handle.fileno())
        if common(before) != common(selected):
            raise InterlockUnavailable("binding source changed before capture")
        raw = handle.read(maximum + 1)
        after = os.fstat(handle.fileno())
        if identity(before) != identity(after) or identity(path.lstat()) != identity(selected):
            raise InterlockUnavailable("binding source changed during capture")
        for node, observed in nodes[1:]:
            current = node.lstat()
            if ((current.st_dev, current.st_ino, current.st_mode) !=
                    (observed.st_dev, observed.st_ino, observed.st_mode)
                    or getattr(current, "st_file_attributes", 0) & 0x400):
                raise InterlockUnavailable("binding source ancestor changed during capture")
    if (len(raw) > maximum or before.st_size != len(raw)
            or hashlib.sha256(raw).hexdigest() != expected_sha256):
        raise InterlockUnavailable("binding source differs from selected owner")
    module = types.ModuleType("r003a_stop_binding_core")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    return module


def load_binding_core(path):
    return load_pinned_owner(path, Path(__file__).absolute().parent / "host-session-binding.py",
                             BINDING_CORE_SHA256, MAX_CORE_BYTES)


def run_binding_core(path, arguments, *, input_text = ""):
    module = load_binding_core(path)
    return run_owner_module(module, path, arguments, input_text=input_text)


def run_owner_module(module, path, arguments, *, input_text = ""):
    output = io.StringIO()
    old_argv, old_stdin = sys.argv, sys.stdin
    try:
        sys.argv = [str(path), *arguments]
        sys.stdin = io.TextIOWrapper(io.BytesIO(input_text.encode("utf-8")), encoding="utf-8")
        with contextlib.redirect_stdout(output):
            try:
                code = module.main()
            except SystemExit as error:
                code = error.code
    finally:
        sys.argv, sys.stdin = old_argv, old_stdin
    return subprocess.CompletedProcess(arguments, code, output.getvalue(), "")


def main():
    try:
        if len(sys.argv) > 1 and sys.argv[1] == "--codex-stop-policy":
            if len(sys.argv) != 4:
                raise InterlockUnavailable("selected Stop requires policy and digest")
            return selected_codex_stop(Path(sys.argv[2]), sys.argv[3])
        event = read_event()
        store = plugin_store()
        if not path_present(store):
            emit({"status": "UNBOUND", "disposition": "NO_ACTIVE_AUDIT_OBJECT",
                  "active_audit_object": False})
            return 0
        result = run_binding_core(Path(__file__).absolute().parent / "host-session-binding.py",
            ["--store", str(store), "lookup", "--host-id", HOST_NAMESPACE,
             "--host-session-id", event["session_id"]])
        value = json_result(result, "host binding lookup")
        if result.returncode == 0 and value.get("status") == "UNBOUND":
            emit({"status": "UNBOUND", "disposition": "NO_ACTIVE_AUDIT_OBJECT",
                  "active_audit_object": False})
            return 0
        # No issuer/grant verifier is selected for this host. Attribution,
        # purpose labels, reentry flags and old receipts authorize no effect.
        # Call no route, compiler, disposition, consumption or lifecycle owner here.
        raise InterlockUnavailable("UNSUPPORTED_HOST_EFFECT_AUTHENTICATION")
    except (InterlockUnavailable, OSError, RuntimeError, KeyError, TypeError, ValueError,
            subprocess.SubprocessError) as error:
        emit({"status": "UNAVAILABLE", "decision": "block", "disposition": "BLOCK",
              "active_audit_object": None, "reason": str(error)})
    return 0


def selected_disposition(policy, run_root):
    """Select an explicit record consumer; never infer or downgrade a claim."""
    if policy["schema"] == "implementaudit.codex-stop-policy.v1":
        if "disposition" in policy:
            raise InterlockUnavailable("v1 Stop policy permits only nonterminal yield")
        return "NONTERMINAL_YIELD", None
    selected = policy.get("disposition")
    if not isinstance(selected, dict) or selected.get("kind") not in {
            "NONTERMINAL_YIELD", "TERMINAL_CLOSURE", "AUDITED_HANDOFF"}:
        raise InterlockUnavailable("missing exact Stop disposition")
    kind = selected["kind"]
    if kind == "NONTERMINAL_YIELD":
        if set(selected) != {"kind"}:
            raise InterlockUnavailable("yield cannot consume a terminal or handoff record")
        return kind, None
    if set(selected) != {"kind", "record", "sha256"} or not isinstance(selected["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", selected["sha256"]):
        raise InterlockUnavailable("terminal or handoff record must be exactly pinned")
    record = exact_installed_path(selected["record"], directory=False)
    try:
        record.relative_to(run_root)
    except ValueError as error:
        raise InterlockUnavailable("disposition record is outside the selected run") from error
    return kind, (record, selected["sha256"])


def selected_v3_dispositions(policy, run_root):
    rows = policy.get("dispositions")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 3 or "disposition" in policy:
        raise InterlockUnavailable("invalid v3 Stop disposition list")
    candidates = dict(selected_disposition({"schema": "implementaudit.codex-stop-policy.v2",
                                           "disposition": row}, run_root) for row in rows)
    if len(candidates) != len(rows):
        raise InterlockUnavailable("duplicate v3 Stop disposition")
    return [(kind, candidates[kind]) for kind in
            ("NONTERMINAL_YIELD", "AUDITED_HANDOFF", "TERMINAL_CLOSURE") if kind in candidates]


def selected_codex_stop(policy_path, expected_digest):
    """Task-selected native hook transport; receipts need independent host receiving.

    The exact command/policy must be reviewed and trusted by Codex. This function
    cannot grant that trust, authenticate a caller-supplied JSON event, or mint
    lifecycle/currentness authority. Only the host consumes its Stop response.
    """
    if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
        raise InterlockUnavailable("isolated fixed hook invocation required")
    policy_path = exact_installed_path(str(policy_path), directory=False)
    selected = policy_path.lstat()
    fd = os.open(policy_path, os.O_RDONLY | getattr(os, "O_BINARY", 0)
                 | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as handle:
        before = os.fstat(handle.fileno())
        if not stat.S_ISREG(before.st_mode) or (before.st_dev, before.st_ino) != (selected.st_dev, selected.st_ino):
            raise InterlockUnavailable("selected Stop policy changed before capture")
        raw_policy = handle.read(MAX_PROXIMAL_SELECTION_BYTES + 1)
        after = os.fstat(handle.fileno())
        identity = lambda info: (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
                                 info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        if identity(before) != identity(after) or identity(policy_path.lstat()) != identity(selected):
            raise InterlockUnavailable("selected Stop policy changed during capture")
    if (len(raw_policy) > MAX_PROXIMAL_SELECTION_BYTES
            or hashlib.sha256(raw_policy).hexdigest() != expected_digest):
        raise InterlockUnavailable("selected Stop policy differs")
    policy = json.loads(raw_policy, object_pairs_hook=unique_object)
    v3 = policy.get("schema") == "implementaudit.codex-stop-policy.v3"
    if not v3 and policy.get("schema") not in {"implementaudit.codex-stop-policy.v1", "implementaudit.codex-stop-policy.v2"}:
        raise InterlockUnavailable("unsupported Stop policy")
    raw_event = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
    if len(raw_event) > MAX_INPUT_BYTES:
        raise InterlockUnavailable("hook input is oversized")
    selection = json.loads(raw_event.decode("utf-8"), object_pairs_hook=unique_object)
    if not isinstance(selection, dict):
        raise InterlockUnavailable("hook input has the wrong shape")
    if selection.get("session_id") != policy["session_id"]:
        emit({"status": "UNBOUND", "disposition": "NO_SELECTED_TASK"})
        return 0
    evidence = exact_installed_path(policy["evidence_directory"], directory=True)
    ingress = evidence / ("input-" + hashlib.sha256(raw_event).hexdigest() + ".json")
    with ingress.open("xb") as handle:
        handle.write(raw_event); handle.flush(); os.fsync(handle.fileno())
    event = read_event(raw_event)
    if event.get("cwd") != policy["cwd"]:
        raise InterlockUnavailable("Stop working directory differs from selected task")
    store = exact_installed_path(policy["binding_store"], directory=True)
    binding_core = exact_installed_path(policy["binding_owner"], directory=False)
    native_owner = load_pinned_owner(binding_core, binding_core,
        policy["binding_owner_sha256"], MAX_CORE_BYTES)
    flags = []
    if v3 and getattr(native_owner, "ATTEMPT_SCHEMA", None) == "implementaudit.host-session-binding-attempt.v1":
        flags.append("--stop-activation-fallback")
    looked_up = run_owner_module(native_owner, binding_core, ["--store", str(store), "lookup",
        "--host-id", HOST_NAMESPACE, "--host-session-id", event["session_id"], *flags])
    bound = json_result(looked_up, "selected Stop binding")
    binding = bound.get("binding")
    if flags and looked_up.returncode == 0 and bound == {
            "schema": "implementaudit.host-session-binding-result.v1",
            "status": "ACTIVATION_FAILED", "enforcement_available": False}:
        emit({"systemMessage": "IMPLEMENTAUDIT: HOST_NATIVE_STOP_ENFORCEMENT=UNAVAILABLE; "
              "first activation was refused; normative validator fallback applies."})
        return 0
    if looked_up.returncode != 0 or bound.get("status") != "BOUND" or not isinstance(binding, dict):
        raise InterlockUnavailable("selected Stop has no active exact binding")
    expected = policy["binding"]
    if v3:
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                native_owner.validate_record(expected, HOST_NAMESPACE, event["session_id"])
            except (AttributeError, SystemExit, TypeError) as error:
                raise InterlockUnavailable("selected Stop has invalid expected binding") from error
        if binding != expected or binding.get("status") != "ACTIVE":
            raise InterlockUnavailable("selected Stop binding differs from the expected active record")
    else:
        for field, value in expected.items():
            if binding.get(field) != value:
                raise InterlockUnavailable("selected Stop binding differs: " + field)
    run_root = exact_installed_path(binding["explicit_run_root"], directory=True)
    candidates = selected_v3_dispositions(policy, run_root) if v3 else [selected_disposition(policy, run_root)]
    helper = exact_installed_path(policy["validator"], directory=False)
    if os.name != "nt":
        raise InterlockUnavailable("selected native qualification requires the Windows custody owner")
    custody_path = Path(__file__).absolute().with_name("canonical_custody.py")
    custody = load_pinned_owner(custody_path, custody_path,
        '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 48070)
    event_digest = hashlib.sha256(json.dumps(event, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False).encode("utf-8")).hexdigest()
    response_dir = run_root / "evidence" / "native-stop-responses"
    response_dir.mkdir(parents=True, exist_ok=True)
    exact_installed_path(str(response_dir), directory=True)
    response = response_dir / (event_digest + ".md")
    text = event["last_assistant_message"] or ""
    with response.open("xb") as handle:
        handle.write(text.encode("utf-8")); handle.flush(); os.fsync(handle.fileno())
    result = output = validator_error = disposition = None
    trials = []
    try:
        deadline = time.monotonic() + policy["timeout_seconds"] if v3 else None
        accepted = []
        for disposition, pin in candidates:
            result = None
            remaining = deadline - time.monotonic() if v3 else None
            if v3 and remaining <= 0:
                raise subprocess.TimeoutExpired("selected Stop record owner", policy["timeout_seconds"])
            trial_policy = dict(policy, timeout_seconds=remaining) if v3 else policy
            result = selected_record_verdict(trial_policy, run_root, helper, custody, response, disposition, pin)
            if v3:
                trials.append({"kind": disposition, "exit": result.returncode,
                               "stdout": result.stdout, "stderr": result.stderr})
                if result.stderr.startswith(OWNER_TIMEOUT_PREFIX):
                    raise subprocess.TimeoutExpired("selected Stop record owner", policy["timeout_seconds"])
                if result.returncode not in (0, 1):
                    raise InterlockUnavailable("unexpected lifecycle owner exit")
            if result.returncode == 0:
                output = json_result(result, "lifecycle disposition")
                if output.get("record_disposition") != disposition:
                    raise InterlockUnavailable("lifecycle owner returned another disposition")
                accepted.append((disposition, pin, result, output))
        if v3:
            if len(accepted) != 1:
                disposition = result = None
                raise InterlockUnavailable("v3 requires exactly one validated disposition")
            disposition, pin, result, output = accepted[0]
            if disposition != candidates[-1][0]:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired("selected Stop record owner", policy["timeout_seconds"])
                result = selected_record_verdict(dict(policy, timeout_seconds=remaining), run_root, helper,
                                                 custody, response, disposition, pin)
                if result.returncode or json_result(result, "lifecycle disposition") != output:
                    raise InterlockUnavailable("selected disposition changed during validation")
            if time.monotonic() > deadline:
                raise subprocess.TimeoutExpired("selected Stop record owner", policy["timeout_seconds"])
    except (InterlockUnavailable, OSError, RuntimeError, KeyError, TypeError, ValueError,
            subprocess.SubprocessError) as error:
        # Record failure without private exception text or argv.
        validator_error = {"type": type(error).__name__, "phase": "record_validation"}
        output = None
        if result is None:
            def partial_text(value):
                if isinstance(value, bytes):
                    return value[:MAX_INPUT_BYTES].decode("utf-8", errors="replace")
                return value[:MAX_INPUT_BYTES] if isinstance(value, str) else ""
            result = subprocess.CompletedProcess([], None,
                partial_text(getattr(error, "stdout", None)),
                partial_text(getattr(error, "stderr", None)))
    receipt = {"schema": "implementaudit.codex-stop-observation.v2" if v3 else "implementaudit.codex-stop-observation.v1",
        "event": event, "event_sha256": event_digest, "policy_sha256": expected_digest,
        "binding": binding, "validator_exit": result.returncode,
        "validator_accepted": validator_error is None and result.returncode == 0,
        "validator_stdout": result.stdout, "validator_stderr": result.stderr,
        "record_disposition": output, "selected_disposition": disposition,
        "host_execution_authenticated": False,
        "acceptance": "REQUIRES_INDEPENDENT_NATIVE_HOOK_AND_CONTINUATION_RECEIVING"}
    if v3:
        receipt["disposition_trials"] = trials
    if validator_error is not None:
        receipt["validator_error"] = validator_error
    with (evidence / (event_digest + ".json")).open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, sort_keys=True, ensure_ascii=False); handle.write("\n")
        handle.flush(); os.fsync(handle.fileno())
    if validator_error is not None or result.returncode:
        emit({"decision": "block", "reason": block_reason(evidence / (event_digest + ".json"),
                                                          validator_error, result.stderr)})
    else:
        scope = "; parent remains open" if disposition == "NONTERMINAL_YIELD" else "; selected record only"
        emit({"systemMessage": "IMPLEMENTAUDIT: existing owner accepted " + disposition + scope + ". Native receipt awaits independent receiving: "
              + str(evidence / (event_digest + ".json"))})
    return 0


OWNER_TIMEOUT_PREFIX = "validate-run-root: OWNER_TIMEOUT: "


def block_reason(receipt_path, validator_error, validator_stderr):
    """Fixed block text; an owner that did not finish is not a refused record."""
    # Both outcomes block. A record has nothing to correct when its owner
    # never completed.
    unfinished = ((validator_error or {}).get("type") == "TimeoutExpired"
                  or (validator_error is None and isinstance(validator_stderr, str)
                      and validator_stderr.startswith(OWNER_TIMEOUT_PREFIX)))
    if unfinished:
        return ("IMPLEMENTAUDIT DG10: the existing lifecycle owner did not complete within its fixed bound (OWNER_TIMEOUT); "
                "no disposition exists and the record itself was not refused. Read the exact native Stop receipt "
                + str(receipt_path) + "; preserve all obligations, do not alter the record to obtain a disposition, "
                "and report the owner timeout before another Stop.")
    return ("IMPLEMENTAUDIT DG10: the existing lifecycle owner refused this turn disposition. Read the exact native Stop receipt "
            + str(receipt_path) + "; preserve all obligations and correct the actual refusal before another Stop.")


def windows_owner(command, *, cwd, env, timeout, **_):
    # Contain the owner before start. File output avoids inherited pipe waits.
    # Complete only with an empty job and cleanup of its unchanged directory.
    import ctypes, shutil, tempfile, time
    long, handle = ctypes.c_ulong, ctypes.c_void_p
    kernel = ctypes.WinDLL("kernel32"); kernel.CreateJobObjectW.restype = handle
    job = handle(kernel.CreateJobObjectW(None, None)); process = home = None
    limits = (long * (20 + 2 * ctypes.sizeof(handle)))(); limits[4] = 0x2000  # KILL_ON_JOB_CLOSE; no breakaway.
    try:
        if not (job and kernel.SetInformationJobObject(job, 9, limits, ctypes.sizeof(limits))):
            raise InterlockUnavailable("Windows owner containment unavailable")
        home = tempfile.mkdtemp(); made = os.lstat(home)
        env = env | dict.fromkeys(("TMPDIR", "TMP", "TEMP"), home)
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            process = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                       stdout=out, stderr=err, creationflags=4)  # CREATE_SUSPENDED
            owned = handle(int(process._handle))
            if not kernel.AssignProcessToJobObject(job, owned):
                raise InterlockUnavailable("Windows owner containment unavailable")
            deadline = time.monotonic() + timeout; count = (long * 12)()
            ctypes.WinDLL("ntdll").NtResumeProcess(owned)
            try:
                process.wait(timeout)
                # Active-process count[10] must reach zero inside the same bound.
                while not kernel.QueryInformationJobObject(job, 1, count, 48, None) or count[10]:
                    if time.monotonic() > deadline:
                        raise subprocess.TimeoutExpired(command, timeout)
                    time.sleep(0.01)
            except subprocess.TimeoutExpired as error:
                kernel.TerminateJobObject(job, 1)
                out.seek(0); err.seek(0); error.stdout, error.stderr = out.read(), err.read()
                raise
            out.seek(0); err.seek(0)
            result = subprocess.CompletedProcess(command, process.returncode,
                *(io.TextIOWrapper(io.BytesIO(stream.read()), encoding="utf-8").read() for stream in (out, err)))
    finally:
        try:
            kernel.TerminateJobObject(job, 1)
            if process:
                if process.poll() is None:
                    process.kill()
                process.wait(2)
        finally:
            kernel.CloseHandle(job)
            deadline = time.monotonic() + 2
            while home and time.monotonic() < deadline:
                try:
                    info = os.lstat(home)
                    if info.st_file_attributes & 0x400 or not os.path.samestat(info, made):
                        break
                except (OSError, ValueError, NameError):
                    break
                shutil.rmtree(home, ignore_errors=True)
                time.sleep(0.01)
    if os.path.lexists(home):
        raise InterlockUnavailable("Windows owner containment unavailable")
    return result


def selected_record_verdict(policy, run_root, helper, custody, response,
                            disposition, record_binding):
    """Execute the existing record owner with custody; grant no native authority."""
    # No block-count escape, fallback or stop_hook_active exemption.
    command = [policy["bash"], str(helper), "--turn-disposition", disposition,
               str(run_root), "--response-record", str(response)]
    if record_binding is not None:
        command += ["--closure-record" if disposition == "TERMINAL_CLOSURE" else "--handoff-packet",
                    str(record_binding[0])]
    with contextlib.ExitStack() as stack:
        directory = stack.enter_context(custody.Directory(helper.parent))
        held = stack.enter_context(custody.File(directory, helper.name, maximum=1024 * 1024))
        if hashlib.sha256(held.read()).hexdigest() != policy["validator_sha256"]:
            raise InterlockUnavailable("selected lifecycle owner differs")
        record_held = None
        if record_binding is not None:
            record_path, record_digest = record_binding
            record_directory = stack.enter_context(custody.Directory(record_path.parent))
            record_held = stack.enter_context(custody.File(record_directory, record_path.name,
                                                          maximum=1_000_000))
            if hashlib.sha256(record_held.read()).hexdigest() != record_digest:
                raise InterlockUnavailable("selected disposition record differs")
        run = windows_owner if os.name == "nt" else subprocess.run
        result = run(command, cwd=policy["binding"]["repository_identity"],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
            timeout=policy["timeout_seconds"], env=os.environ | {"PATH": policy["path"]})
        held.verify()
        if record_held is not None:
            record_held.verify()
    return result


if __name__ == "__main__":
    raise SystemExit(main())
