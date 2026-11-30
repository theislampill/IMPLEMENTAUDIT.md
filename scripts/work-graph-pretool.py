#!/usr/bin/env python3
"""One exact Codex PreToolUse comparison for the R0035 delegated DAG enqueue."""
from dataclasses import dataclass
from pathlib import PurePosixPath
import hashlib
import json
import re
import sys


MAX_EVENT_BYTES = 65536
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:@+\-]{0,255}")
DIGEST = re.compile(r"[0-9a-f]{64}")
OBJECT_FIELDS = (
    "controller_id", "claim_id", "explicit_run_root", "repository_identity",
    "git_common_directory_identity", "worktree_identity",
    "applicable_continuity_generation", "applicable_continuity_receipt",
)


@dataclass(frozen=True)
class Profile:
    """The exact task name reserved by the owner outside the host event."""

    task_name: str
    session_id: str
    worktree: str

    def __post_init__(self):
        path = PurePosixPath(self.worktree)
        if (not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", self.task_name)
                or not identifier(self.session_id) or path.anchor != "/"
                or str(path) != self.worktree or ".." in path.parts
                or any(ord(character) < 32 for character in self.worktree)):
            raise ValueError("expected an exact reserved task, owner session and POSIX worktree")


@dataclass(frozen=True)
class LaneMapping:
    """R0036 owner's reserved lane/node/task and request, before child creation."""

    node_id: str
    lane_id: str
    task_name: str
    arguments_digest: str
    effect_class: str
    dispatch_id: str
    input_digest: str


def request_digest(request):
    """Opaque request identity. Child prose provides no owner evidence."""
    canonical = json.dumps(request, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Observation:
    """Existing owners' graph, compiler selection and R003A record, in process."""

    graph: dict
    selection: dict
    binding: dict
    turn_id: str
    lane: LaneMapping


@dataclass(frozen=True)
class Pin:
    node_id: str
    session_id: str
    turn_id: str
    binding_generation: str
    worktree: str
    object_identity: tuple
    lane: LaneMapping
    graph_digest: str
    input_digest: str
    route_identity: tuple
    writes: tuple
    resources: tuple
    effect: str
    eligible: bool


@dataclass(frozen=True)
class Decision:
    outcome: str
    reason: str
    authority = "NONE"


def identifier(value):
    return type(value) is str and IDENTIFIER.fullmatch(value) is not None


def capture_pin(profile, node_id, observation):
    """Extract comparison inputs from existing owner results. This issues no grant."""
    graph, selection, binding = observation.graph, observation.selection, observation.binding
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
        lane = observation.lane
        if (not isinstance(lane, LaneMapping) or lane.node_id != node_id
                or lane.task_name != profile.task_name or not identifier(lane.lane_id)
                or not DIGEST.fullmatch(lane.arguments_digest)
                or not DIGEST.fullmatch(lane.dispatch_id)
                or lane.dispatch_id != selection["dispatch_id"]
                or lane.input_digest != node["input_digest"]):
            raise ValueError("incomplete R0036 lane mapping")
        active = graph["binding"]
        if (not DIGEST.fullmatch(graph["digest"]) or not DIGEST.fullmatch(node["input_digest"])
                or selection["inputs"].get(node_id, node["input_digest"]) != node["input_digest"]):
            raise ValueError("contradictory node mapping")
        if active["acquisition"] == "NATIVE_CONTINUITY_VERIFIED":
            comparisons = (
                ("controller", "controller_id"), ("claim", "claim_id"),
                ("epoch", "applicable_continuity_generation"),
                ("receipt", "applicable_continuity_receipt"),
            )
            if any(active[field] != binding[key] for field, key in comparisons):
                raise ValueError("R003A disagrees with native graph binding")
        elif active["acquisition"] != "CONSTRUCTED_FILESYSTEM":
            raise ValueError("graph source acquisition unavailable")
        if (binding["host_id"] != "codex" or binding["status"] != "ACTIVE"
                or not re.fullmatch(r"G[0-9A-F]{4}", binding["binding_generation"])
                or binding["host_session_id"] != profile.session_id
                or binding["worktree_identity"] != profile.worktree or not identifier(observation.turn_id)
                or any(type(binding[field]) is not str or not binding[field] for field in OBJECT_FIELDS)):
            raise ValueError("exact active R003A binding required")
        facts = graph["context"]["route_facts"]
        if graph["schema"] == "implementaudit.native-work-graph.v2":
            route = graph["route_scope"]
            host = route["host"]
            if (host["host_id"], host["host_session_id"], host["host_binding_generation"]) != (
                binding["host_id"], binding["host_session_id"], binding["binding_generation"]
            ):
                raise ValueError("route-to-host binding changed")
            route_identity = (route["digest"],)
        elif active["acquisition"] == "CONSTRUCTED_FILESYSTEM":
            route_identity = tuple(sorted((fact["scope"], fact["generation"], fact["status"],
                                           fact["obligation"], fact["satisfaction"]) for fact in facts))
        else:
            raise ValueError("owner route observation unavailable")
        eligible = (
            node["kind"] == "TASK" and node["state"] == "READY" and not node["blocked_reasons"]
            and node["authorization"] == "PERMITTED"
            and selection["placements"].get(node_id) == "DELEGATED_EXECUTOR_CANDIDATE"
        )
        return Pin(
            node_id, binding["host_session_id"], observation.turn_id, binding["binding_generation"], binding["worktree_identity"],
            tuple(binding[field] for field in OBJECT_FIELDS), lane, graph["digest"], node["input_digest"],
            route_identity, tuple(node["writes"]), (tuple(node["resources"]), node["resource_demand"]),
            node["effect"], eligible,
        )
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError("incomplete owner observation") from error


def availability(reason):
    """An unavailable observation carries no execution or prevention credit."""
    return Decision("UNAVAILABLE", reason)


def compare(profile, event, expected, current):
    """Compare only a trusted owner's selected in-memory observation and pin.

    Constructed observations can exercise this pure comparator. Its caller owns
    acquisition and host authentication. No event field supplies either input.
    """
    if event.get("hook_event_name") != "PreToolUse":
        return availability("NOT_A_PRETOOLUSE_EVENT")
    if event.get("tool_name") != "spawn_agent":
        return Decision("OUTSIDE_SCOPE", "UNBOUND_TOOL")
    request = event.get("tool_input")
    if type(request) is not dict:
        return availability("INVALID_HOOK_EVENT")
    if (request.get("task_name") != profile.task_name
            or event.get("session_id") != profile.session_id):
        return Decision("OUTSIDE_SCOPE", "UNBOUND_TASK")
    if event.get("cwd") != profile.worktree:
        return Decision("DENY", "FOREIGN_WORKTREE")
    optional = {"agent_type", "model", "reasoning_effort", "fork_turns"}
    if (set(request) - ({"task_name", "message"} | optional)
            or type(request.get("message")) is not str or not request["message"]
            or any(type(request[key]) is not str for key in optional & set(request))):
        return Decision("DENY", "REQUEST_OUTSIDE_PROFILE")
    if not identifier(event.get("tool_use_id")):
        return Decision("DENY", "INVALID_REQUEST_ID")
    if not isinstance(expected, Pin) or not isinstance(current, Pin):
        return availability("OWNER_OBSERVATION_UNAVAILABLE")
    if (event.get("session_id"), event.get("turn_id")) != (current.session_id, current.turn_id) or "agent_id" in event:
        return Decision("DENY", "FOREIGN_EXECUTOR")
    if (expected.session_id, expected.turn_id) != (current.session_id, current.turn_id):
        return Decision("DENY", "FOREIGN_EXECUTOR")
    if event.get("cwd") != current.worktree:
        return Decision("DENY", "FOREIGN_WORKTREE")
    if expected.node_id != current.node_id:
        return Decision("DENY", "FOREIGN_NODE")
    if expected.binding_generation != current.binding_generation:
        return Decision("DENY", "STALE_BINDING")
    if expected.object_identity != current.object_identity:
        return Decision("DENY", "FOREIGN_BINDING")
    if (expected.lane.lane_id != current.lane.lane_id
            or expected.lane.task_name != current.lane.task_name
            or current.lane.task_name != profile.task_name):
        return Decision("DENY", "FOREIGN_EXECUTOR_TASK")
    if (expected.lane.arguments_digest != current.lane.arguments_digest
            or current.lane.arguments_digest != request_digest(request)):
        return Decision("DENY", "REQUEST_OUTSIDE_PROFILE")
    if expected.route_identity != current.route_identity:
        return Decision("DENY", "STALE_ROUTE")
    if expected.writes != current.writes:
        return Decision("DENY", "WRITER_CUSTODY_CHANGED")
    if expected.resources != current.resources:
        return Decision("DENY", "RESOURCE_CUSTODY_CHANGED")
    if (expected.lane.effect_class != "DAG_DISPATCH" or current.lane.effect_class != "DAG_DISPATCH"
            or expected.effect != "READ_ONLY" or current.effect != "READ_ONLY"
            or expected.writes or current.writes):
        return Decision("DENY", "EFFECT_OUTSIDE_PROFILE")
    if not expected.eligible or not current.eligible:
        return Decision("DENY", "NODE_NOT_ELIGIBLE")
    if ((expected.graph_digest, expected.input_digest, expected.lane.dispatch_id)
            != (current.graph_digest, current.input_digest, current.lane.dispatch_id)):
        return Decision("DENY", "STALE_GRAPH")
    return Decision("CONTINUE", "MATCHING_DAG_DISPATCH_REQUEST")


def strict_object(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("duplicate event member")
    return value


def reject_constant(_value):
    raise ValueError("non-JSON event value")


def read_event(raw):
    if len(raw) > MAX_EVENT_BYTES:
        raise ValueError("oversized event")
    event = json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object, parse_constant=reject_constant)
    if type(event) is not dict or not identifier(event.get("tool_name")):
        raise ValueError("malformed event")
    return event


def decide_event(profile, raw, *, expected=None, current=None):
    """Parse the host wire and compare pins from a trusted in-process producer."""
    try:
        event = read_event(raw)
    except (ValueError, RecursionError):
        return availability("INVALID_HOOK_EVENT")
    return compare(profile, event, expected, current)


def wire_reply(decision):
    reason = f"implementaudit PreToolUse: {decision.reason}"
    if decision.outcome == "DENY" or decision.reason == "OWNER_OBSERVATION_UNAVAILABLE":
        return 2, "", reason
    if decision.outcome == "UNAVAILABLE":
        # Without a known covered request, report the absence of a decision.
        return 0, json.dumps({"systemMessage": reason}), ""
    return 0, "", ""


def main(args):
    try:
        if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
            raise ValueError("expected isolated startup")
        profile = Profile(*args)
        # Current stock R003A cannot authenticate native hook provenance.
        # Until the host/audit owners can provide it, no CLI path gets a pin.
        decision = decide_event(profile, sys.stdin.buffer.read(MAX_EVENT_BYTES + 1))
    except (ValueError, TypeError, OSError):
        decision = availability("HOOK_CONFIGURATION_UNAVAILABLE")
    code, stdout, stderr = wire_reply(decision)
    if stdout:
        print(stdout)
    if stderr:
        print(stderr, file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
