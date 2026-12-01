#!/usr/bin/env python3
"""Claude Code profile of the narrow R0035 delegated-dispatch PreToolUse interlock.

Subcommands (all require `python -I -S -B`):

  pin     R0036 owner side: derive and seal one planned Agent dispatch pin.
  revoke  R0036 owner side: remove the pin (later reserved dispatches refuse).
  hook    Claude Code PreToolUse command for matcher `Agent`.
  verify  Read back a session transcript against the hook receipt log.

The hook reads owner state only from the owner directory fixed in its
registration argv. The host event cannot name, extend or replace that state.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath
import hashlib
import hmac
import importlib.util
import json
import os
import re
import sys


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


HERE = Path(__file__).resolve().parent
codex = _load("work_graph_pretool_codex", HERE / "work-graph-pretool.py")
Decision, availability, identifier = codex.Decision, codex.availability, codex.identifier
request_digest, read_event, DIGEST = codex.request_digest, codex.read_event, codex.DIGEST

HOST_ID = "claude-code"
DISPATCH_TOOL = "Agent"
PIN_SCHEMA = "implementaudit.claude-pretool-pin.v1"
RECEIPT_SCHEMA = "implementaudit.claude-pretool-receipt.v1"
PIN_FILE = "claude-pretool-pin.json"
RECEIPT_FILE = "claude-pretool-receipts.jsonl"
RESERVED = re.compile(r"[a-z][a-z0-9_]{0,63}")
BLOCK_MARKER = "implementaudit PreToolUse: "
REQUIRED_KEYS = {"description", "prompt"}
OPTIONAL_KEYS = {"subagent_type": str, "model": str, "effort": str, "isolation": str,
                 "run_in_background": bool}
BODY_FIELDS = (
    "schema", "host_id", "node_id", "graph_digest", "dispatch_id", "input_digest",
    "lane_id", "effect_class", "effect", "writes", "resources", "route_identity",
    "eligible", "reserved_description", "request_digest", "owner_session_id", "worktree",
)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def path_key(value):
    """Absolute host path identity; Windows drive paths compare case-insensitively."""
    if type(value) is not str or not value or any(ord(c) < 32 for c in value):
        return None
    if re.match(r"[A-Za-z]:[\\/]", value):
        path = PureWindowsPath(value)
    elif value.startswith("/"):
        path = PurePosixPath(value)
    else:
        return None
    return None if ".." in path.parts else path


@dataclass(frozen=True)
class ClaudeProfile:
    """Owner registration: the owner directory and the one reserved description."""

    owner_dir: str
    description: str

    def __post_init__(self):
        if path_key(self.owner_dir) is None or not RESERVED.fullmatch(self.description):
            raise ValueError("expected an absolute owner directory and reserved description")


@dataclass(frozen=True)
class PinRecord:
    """R0036 owner's sealed planned dispatch. Holding it grants nothing."""

    node_id: str
    graph_digest: str
    dispatch_id: str
    input_digest: str
    lane_id: str
    effect_class: str
    effect: str
    writes: tuple
    resources: tuple
    route_identity: str
    eligible: bool
    reserved_description: str
    request_digest: str
    owner_session_id: str
    worktree: str

    def body(self):
        return {
            "schema": PIN_SCHEMA, "host_id": HOST_ID, "node_id": self.node_id,
            "graph_digest": self.graph_digest, "dispatch_id": self.dispatch_id,
            "input_digest": self.input_digest, "lane_id": self.lane_id,
            "effect_class": self.effect_class, "effect": self.effect,
            "writes": list(self.writes),
            "resources": {"resources": list(self.resources[0]), "demand": self.resources[1]},
            "route_identity": self.route_identity, "eligible": self.eligible,
            "reserved_description": self.reserved_description,
            "request_digest": self.request_digest, "owner_session_id": self.owner_session_id,
            "worktree": self.worktree,
        }


def seal(body):
    return hashlib.sha256(PIN_SCHEMA.encode("ascii") + b"\0" + canonical(body)).hexdigest()


def check_request(request, description):
    """The Agent request shape this profile covers; anything else is outside it."""
    if type(request) is not dict or not REQUIRED_KEYS <= set(request):
        return False
    if set(request) - REQUIRED_KEYS - set(OPTIONAL_KEYS):
        return False
    if request["description"] != description or type(request["prompt"]) is not str or not request["prompt"]:
        return False
    return all(type(request[key]) is OPTIONAL_KEYS[key] for key in set(request) & set(OPTIONAL_KEYS))


def derive_pin(graph, selection, node_id, lane_id, request, session_id, worktree):
    """Comparison inputs from the existing R0035 compiler results. Issues no grant."""
    try:
        nodes = [node for node in graph["nodes"] if node["id"] == node_id]
        if (graph["schema"] not in {"implementaudit.native-work-graph.v1", "implementaudit.native-work-graph.v2"}
                or selection["schema"] != "implementaudit.native-dispatch.v1"
                or selection["graph_digest"] != graph["digest"] or selection["event"] != graph["event"]
                or len(nodes) != 1 or selection["selected"].count(node_id) > 1
                or (node_id in selection["selected"]) != (node_id in selection["inputs"])
                or (node_id in selection["selected"]) != (node_id in selection["placements"])):
            raise ValueError("contradictory node mapping")
        node = nodes[0]
        if (not DIGEST.fullmatch(graph["digest"]) or not DIGEST.fullmatch(node["input_digest"])
                or not DIGEST.fullmatch(selection["dispatch_id"])
                or selection["inputs"].get(node_id, node["input_digest"]) != node["input_digest"]):
            raise ValueError("contradictory node mapping")
        if graph["binding"]["acquisition"] != "CONSTRUCTED_FILESYSTEM":
            # Native continuity needs R003A attribution, unavailable for this host profile.
            raise ValueError("graph source acquisition unavailable for this profile")
        if graph["schema"] == "implementaudit.native-work-graph.v2":
            host = graph["route_scope"]["host"]
            if (host["host_id"], host["host_session_id"]) != (HOST_ID, session_id):
                raise ValueError("route-to-host binding changed")
            route_identity = graph["route_scope"]["digest"]
        else:
            facts = sorted([fact["scope"], fact["generation"], fact["status"], fact["obligation"],
                            fact["satisfaction"]] for fact in graph["context"]["route_facts"])
            route_identity = hashlib.sha256(canonical(facts)).hexdigest()
        if not identifier(lane_id) or not identifier(session_id) or path_key(worktree) is None:
            raise ValueError("incomplete R0036 lane mapping")
        if not check_request(request, request.get("description") if type(request) is dict else None) \
                or not RESERVED.fullmatch(request["description"]):
            raise ValueError("planned request outside the Agent profile")
        eligible = (
            node["kind"] == "TASK" and node["state"] == "READY" and not node["blocked_reasons"]
            and node["authorization"] == "PERMITTED"
            and selection["placements"].get(node_id) == "DELEGATED_EXECUTOR_CANDIDATE"
        )
        return PinRecord(
            node_id, graph["digest"], selection["dispatch_id"], node["input_digest"], lane_id,
            "DAG_DISPATCH", node["effect"], tuple(node["writes"]),
            (tuple(node["resources"]), node["resource_demand"]), route_identity, eligible,
            request["description"], request_digest(request), session_id, worktree,
        )
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError("incomplete owner observation") from error


def strict_json(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=codex.strict_object,
                      parse_constant=codex.reject_constant)


def parse_pin(raw):
    """Sealed pin bytes -> PinRecord, or ValueError. The seal detects change, not authorship."""
    document = strict_json(raw)
    if type(document) is not dict or set(document) != {"body", "seal"}:
        raise ValueError("malformed pin")
    body = document["body"]
    if (type(body) is not dict or set(body) != set(BODY_FIELDS) or type(document["seal"]) is not str
            or not hmac.compare_digest(document["seal"], seal(body))):
        raise ValueError("pin seal mismatch")
    resources = body["resources"]
    if (body["schema"] != PIN_SCHEMA or body["host_id"] != HOST_ID
            or type(resources) is not dict or set(resources) != {"resources", "demand"}
            or type(resources["resources"]) is not list or type(body["writes"]) is not list
            or type(body["eligible"]) is not bool
            or any(not DIGEST.fullmatch(str(body[key])) for key in
                   ("graph_digest", "dispatch_id", "input_digest", "request_digest", "route_identity"))
            or not RESERVED.fullmatch(str(body["reserved_description"]))
            or not identifier(body["owner_session_id"]) or not identifier(body["lane_id"])
            or path_key(body["worktree"]) is None):
        raise ValueError("pin outside profile")
    return PinRecord(
        body["node_id"], body["graph_digest"], body["dispatch_id"], body["input_digest"],
        body["lane_id"], body["effect_class"], body["effect"], tuple(body["writes"]),
        (tuple(resources["resources"]), resources["demand"]), body["route_identity"],
        body["eligible"], body["reserved_description"], body["request_digest"],
        body["owner_session_id"], body["worktree"],
    )


def load_pin(profile):
    """Read only the registration-fixed owner directory. Any failure is unavailable."""
    try:
        with open(os.path.join(profile.owner_dir, PIN_FILE), "rb") as handle:
            raw = handle.read(codex.MAX_EVENT_BYTES + 1)
        if len(raw) > codex.MAX_EVENT_BYTES:
            return None
        pin = parse_pin(raw)
    except (OSError, ValueError, RecursionError, UnicodeDecodeError):
        return None
    return pin if pin.reserved_description == profile.description else None


def compare(profile, event, expected, current=None):
    """Compare one Claude PreToolUse event against the owner pin.

    `expected` is the owner's sealed pin. `current` is an optional fresh owner
    re-observation supplied in process; the CLI has none, so after pinning its
    currentness is the owner's revocation of the pin.
    """
    if event.get("hook_event_name") != "PreToolUse":
        return availability("NOT_A_PRETOOLUSE_EVENT")
    if event.get("tool_name") != DISPATCH_TOOL:
        return Decision("OUTSIDE_SCOPE", "UNBOUND_TOOL")
    request = event.get("tool_input")
    if type(request) is not dict:
        return availability("INVALID_HOOK_EVENT")
    if request.get("description") != profile.description:
        return Decision("OUTSIDE_SCOPE", "UNBOUND_TASK")
    if not isinstance(expected, PinRecord):
        return availability("OWNER_OBSERVATION_UNAVAILABLE")
    current = expected if current is None else current
    if not isinstance(current, PinRecord):
        return availability("OWNER_OBSERVATION_UNAVAILABLE")
    if (event.get("session_id") != expected.owner_session_id
            or current.owner_session_id != expected.owner_session_id or "agent_id" in event):
        return Decision("DENY", "FOREIGN_EXECUTOR")
    worktree = path_key(event.get("cwd"))
    if worktree is None or worktree != path_key(expected.worktree) or worktree != path_key(current.worktree):
        return Decision("DENY", "FOREIGN_WORKTREE")
    if not check_request(request, profile.description):
        return Decision("DENY", "REQUEST_OUTSIDE_PROFILE")
    if not identifier(event.get("tool_use_id")):
        return Decision("DENY", "INVALID_REQUEST_ID")
    if expected.node_id != current.node_id:
        return Decision("DENY", "FOREIGN_NODE")
    if expected.lane_id != current.lane_id or current.reserved_description != profile.description:
        return Decision("DENY", "FOREIGN_EXECUTOR_TASK")
    if (expected.request_digest != current.request_digest
            or current.request_digest != request_digest(request)):
        return Decision("DENY", "REQUEST_OUTSIDE_PROFILE")
    if expected.route_identity != current.route_identity:
        return Decision("DENY", "STALE_ROUTE")
    if expected.writes != current.writes:
        return Decision("DENY", "WRITER_CUSTODY_CHANGED")
    if expected.resources != current.resources:
        return Decision("DENY", "RESOURCE_CUSTODY_CHANGED")
    if (expected.effect_class != "DAG_DISPATCH" or current.effect_class != "DAG_DISPATCH"
            or expected.effect != "READ_ONLY" or current.effect != "READ_ONLY"
            or expected.writes or current.writes):
        return Decision("DENY", "EFFECT_OUTSIDE_PROFILE")
    if not expected.eligible or not current.eligible:
        return Decision("DENY", "NODE_NOT_ELIGIBLE")
    if ((expected.graph_digest, expected.input_digest, expected.dispatch_id)
            != (current.graph_digest, current.input_digest, current.dispatch_id)):
        return Decision("DENY", "STALE_GRAPH")
    return Decision("CONTINUE", "MATCHING_DAG_DISPATCH_REQUEST")


def wire_reply(decision):
    """Claude wire: exit 2 + stderr blocks; exit 0 + empty stdout continues normal permission flow."""
    reason = BLOCK_MARKER + decision.reason
    if decision.outcome == "DENY" or decision.reason == "OWNER_OBSERVATION_UNAVAILABLE":
        return 2, "", reason
    if decision.outcome == "UNAVAILABLE":
        return 0, json.dumps({"systemMessage": reason}), ""
    return 0, "", ""


def receipt(profile, event, decision, code, pin):
    request = event.get("tool_input") if type(event) is dict else None
    return {
        "schema": RECEIPT_SCHEMA,
        "at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
        "host_id": HOST_ID,
        "session_id": event.get("session_id") if type(event) is dict else None,
        "transcript_path": event.get("transcript_path") if type(event) is dict else None,
        "tool_use_id": event.get("tool_use_id") if type(event) is dict else None,
        "tool_name": event.get("tool_name") if type(event) is dict else None,
        "reserved_description": profile.description,
        "outcome": decision.outcome, "reason": decision.reason, "exit_code": code,
        "request_digest": request_digest(request) if type(request) is dict else None,
        "request_keys": sorted(request) if type(request) is dict else None,
        "pin_request_digest": pin.request_digest if pin else None,
        "pin_seal": seal(pin.body()) if pin else None,
        "node_id": pin.node_id if pin else None,
        "graph_digest": pin.graph_digest if pin else None,
        "dispatch_id": pin.dispatch_id if pin else None,
        "input_digest": pin.input_digest if pin else None,
    }


def append_receipt(profile, record):
    """Append-only owner receipt. It observes; it never feeds a later decision."""
    descriptor = os.open(os.path.join(profile.owner_dir, RECEIPT_FILE),
                         os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)
    try:
        os.write(descriptor, canonical(record) + b"\n")
    finally:
        os.close(descriptor)


def run_hook(profile, raw):
    try:
        event = read_event(raw)
    except (ValueError, RecursionError, UnicodeDecodeError):
        event = None
    pin = None
    if event is None:
        decision = availability("INVALID_HOOK_EVENT")
    else:
        selected = (event.get("hook_event_name") == "PreToolUse" and event.get("tool_name") == DISPATCH_TOOL
                    and type(event.get("tool_input")) is dict
                    and event["tool_input"].get("description") == profile.description)
        pin = load_pin(profile) if selected else None
        decision = compare(profile, event, pin)
    code, stdout, stderr = wire_reply(decision)
    try:
        append_receipt(profile, receipt(profile, event or {}, decision, code, pin))
    except OSError:
        if decision.outcome == "CONTINUE":
            # Without the owner's receipt channel the covered request is refused.
            code, stdout, stderr = wire_reply(availability("OWNER_OBSERVATION_UNAVAILABLE"))
    return code, stdout, stderr


def write_pin(owner_dir, pin):
    if not pin.eligible or pin.effect != "READ_ONLY" or pin.writes:
        raise ValueError("node not eligible for a READ_ONLY delegated dispatch pin")
    body = pin.body()
    target = os.path.join(owner_dir, PIN_FILE)
    temporary = target + ".tmp"
    with open(temporary, "wb") as handle:
        handle.write(canonical({"body": body, "seal": seal(body)}) + b"\n")
    os.replace(temporary, target)
    return seal(body)


def options(args, names):
    if len(args) % 2 or any(key not in names for key in args[::2]) or len(set(args[::2])) != len(args[::2]):
        raise ValueError("usage: " + " ".join(f"{name} VALUE" for name in names))
    values = dict(zip(args[::2], args[1::2]))
    if set(values) != set(names):
        raise ValueError("usage: " + " ".join(f"{name} VALUE" for name in names))
    return values


def run_pin(args):
    values = options(args, ("--owner-dir", "--run-root", "--node", "--lane", "--session",
                            "--worktree", "--request-file"))
    owner_dir = values["--owner-dir"]
    if path_key(owner_dir) is None or not os.path.isdir(owner_dir):
        raise ValueError("owner directory must be an existing absolute directory")
    with open(values["--request-file"], "rb") as handle:
        request = strict_json(handle.read(codex.MAX_EVENT_BYTES + 1))
    compiler = _load("work_graph_compiler", HERE.parent / "skills/implementaudit/scripts/compile-work-graph.py")
    graph = compiler.read_native_run_v1(values["--run-root"])
    selection = compiler.select_native_frontier_v1(graph)
    pin = derive_pin(graph, selection, values["--node"], values["--lane"], request,
                     values["--session"], values["--worktree"])
    pin_seal = write_pin(owner_dir, pin)
    return {"pinned": True, "pin_seal": pin_seal, **pin.body()}


def run_revoke(args):
    values = options(args, ("--owner-dir",))
    try:
        os.remove(os.path.join(values["--owner-dir"], PIN_FILE))
    except FileNotFoundError:
        pass
    return {"revoked": True}


def result_text(block):
    content = block.get("content")
    if isinstance(content, list):
        return "\n".join(str(item.get("text", "")) for item in content if isinstance(item, dict))
    return str(content or "")


def classify(use, result, receipts, description):
    """One transcript Agent tool_use, its tool_result and the hook receipts for it."""
    digest = request_digest(use["input"]) if isinstance(use.get("input"), dict) else None
    reserved = isinstance(use.get("input"), dict) and use["input"].get("description") == description
    mine = [r for r in receipts if r.get("tool_use_id") == use.get("id")]
    text = result_text(result) if result else ""
    blocked = bool(result) and result.get("is_error") is True and BLOCK_MARKER in text
    row = {"tool_use_id": use.get("id"), "reserved": reserved, "request_digest": digest,
           "receipts": len(mine), "host_blocked_with_hook_reason": blocked,
           "tool_result_present": result is not None}
    if not mine:
        row["class"] = "NO_RECEIPT_UNAVAILABLE"
        return row
    last = mine[-1]
    row.update(outcome=last.get("outcome"), reason=last.get("reason"),
               pin_request_digest=last.get("pin_request_digest"))
    if len(mine) != 1 or last.get("request_digest") != digest:
        row["class"] = "INCONSISTENT"
    elif last.get("exit_code") == 2 and blocked and BLOCK_MARKER + str(last.get("reason")) in text:
        row["class"] = "BLOCKED_BY_HOOK"
    elif last.get("outcome") == "CONTINUE" and last.get("exit_code") == 0 and result is not None and not blocked \
            and last.get("pin_request_digest") == digest:
        row["class"] = "ALLOWED_MATCHING_PIN"
    elif last.get("outcome") == "OUTSIDE_SCOPE" and not blocked:
        row["class"] = "UNBOUND_NO_DECISION"
    else:
        row["class"] = "INCONSISTENT"
    return row


def read_back(transcript_lines, receipt_lines, description):
    uses, results, versions, sessions = [], {}, set(), set()
    for line in transcript_lines:
        if not line.strip():
            continue
        record = json.loads(line)
        if record.get("version"):
            versions.add(record["version"])
        if record.get("sessionId"):
            sessions.add(record["sessionId"])
        content = (record.get("message") or {}).get("content")
        for block in content if isinstance(content, list) else ():
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("name") == DISPATCH_TOOL:
                uses.append(block)
            elif block.get("type") == "tool_result":
                results[block.get("tool_use_id")] = block
    receipts = [json.loads(line) for line in receipt_lines if line.strip()]
    rows = [classify(use, results.get(use.get("id")), receipts, description) for use in uses]
    return {"host_versions": sorted(versions), "session_ids": sorted(sessions), "rows": rows}


def run_verify(args):
    expect = None
    if len(args) == 5 and args[3] == "--expect":
        expect = args[4]
        args = args[:3]
    if len(args) != 3:
        raise ValueError("usage: verify OWNER_DIR RESERVED_DESCRIPTION TRANSCRIPT_JSONL [--expect CLASS]")
    if expect not in (None, "ALLOWED_MATCHING_PIN", "BLOCKED_BY_HOOK"):
        raise ValueError("expected class must be ALLOWED_MATCHING_PIN or BLOCKED_BY_HOOK")
    profile = ClaudeProfile(args[0], args[1])
    with open(args[2], encoding="utf-8") as transcript:
        transcript_lines = transcript.readlines()
    receipt_path = os.path.join(profile.owner_dir, RECEIPT_FILE)
    receipt_lines = []
    if os.path.exists(receipt_path):
        with open(receipt_path, encoding="utf-8") as receipts:
            receipt_lines = receipts.readlines()
    report = read_back(transcript_lines, receipt_lines, profile.description)
    reserved = [row for row in report["rows"] if row["reserved"]]
    report["verdict"] = None
    if expect is not None:
        matched = bool(reserved) and all(row["class"] == expect for row in reserved)
        report["verdict"] = "MATCH" if matched else "NO_MATCH"
    return report


def emit(stream, text):
    if text:
        stream.write(text + "\n")


def main(args):
    command, rest = (args[0], args[1:]) if args else ("", [])
    if command == "hook":
        try:
            if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
                raise ValueError("expected isolated startup")
            if len(rest) != 2:
                raise ValueError("usage: hook OWNER_DIR RESERVED_DESCRIPTION")
            profile = ClaudeProfile(*rest)
            code, stdout, stderr = run_hook(profile, sys.stdin.buffer.read(codex.MAX_EVENT_BYTES + 1))
        except (ValueError, TypeError, OSError):
            code, stdout, stderr = wire_reply(availability("HOOK_CONFIGURATION_UNAVAILABLE"))
        emit(sys.stdout, stdout)
        emit(sys.stderr, stderr)
        return code
    try:
        handler = {"pin": run_pin, "revoke": run_revoke, "verify": run_verify}[command]
        report = handler(rest)
    except (KeyError, ValueError, TypeError, OSError) as error:
        emit(sys.stderr, f"work-graph-pretool-claude: {type(error).__name__}: {error}")
        return 1
    emit(sys.stdout, json.dumps(report, indent=2, sort_keys=True))
    return 1 if report.get("verdict") == "NO_MATCH" else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
