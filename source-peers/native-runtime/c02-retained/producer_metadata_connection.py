"""Receive a pinned producer's root-thread metadata on one supplied connection."""
import json

from retained_connection import RetainedConnection, _absolute, _fields, _number, _require, _unique
from single_turn_connection import _check_scalar_strings, _int64


_CORE_THREAD = "cliVersion createdAt cwd ephemeral id modelProvider preview projectId sessionId source status turns updatedAt"
_CORE_ALLOCATION = "thread cwd model modelProvider approvalPolicy approvalsReviewer sandbox"
_THREAD = frozenset((_CORE_THREAD + " threadSource forkedFromId attachedToThreadId parentThreadId agentNickname"
                     " agentRole canAcceptDirectInput environments extra model reasoningEffort historyMode originator"
                     " daybreakEnabled recencyAt section sectionEnteredAt gitInfo name").split())
_ALLOCATION = (_CORE_ALLOCATION + " serviceTier disabledPluginIds instructionSources runtimeWorkspaceRoots"
               " activePermissionProfile reasoningEffort multiAgentMode")
_STABLE = "cwd source threadSource historyMode model modelProvider reasoningEffort cliVersion projectId environments"


def _pick(obj, keys):
    return {k: obj[k] for k in keys.split()}


def _freeze(value):
    """Keep object order immaterial, sequence order material, and null distinct from absence."""
    if type(value) is dict:
        return frozenset((key, _freeze(item)) for key, item in value.items())
    if type(value) is list:
        return tuple(_freeze(item) for item in value)
    return value


def _name(value):
    return type(value) is str and 0 < len(value) <= 512


def _path(value):
    return _absolute(value) and len(value) <= 4096


def _text_or_null(value):
    return value is None or type(value) is str


def _roots(value, workspace):
    return value == [] or value == [workspace]


def _check_environment(envs, workspace):
    _require(type(envs) is list and len(envs) <= 1, "unsupported loaded environments")
    if envs:
        env = envs[0]
        _require(_fields(env, "environmentId cwd runtimeWorkspaceRoots") and _name(env["environmentId"])
                 and env["cwd"] == workspace and _roots(env["runtimeWorkspaceRoots"], workspace),
                 "unsupported environment descriptor")


def _check_display(t):
    _require(all(_int64(t[k]) for k in ("createdAt", "updatedAt"))
             and all(t[k] is None or _int64(t[k]) for k in ("recencyAt", "sectionEnteredAt")),
             "thread clocks outside int64")
    _require(type(t["preview"]) is str and _text_or_null(t["name"]), "invalid display text")
    section = t["section"]
    if section is None:
        _require(t["sectionEnteredAt"] is None, "section entry time without section")
    else:
        _require(_fields(section, "id name appearance") and _name(section["id"])
                 and type(section["name"]) is str, "invalid section")
        appearance = section["appearance"]
        _require(appearance is None or (_fields(appearance, "icon color")
                 and all(_text_or_null(v) for v in appearance.values())), "invalid section appearance")
    git = t["gitInfo"]
    _require(git is None or (_fields(git, "sha branch originUrl")
             and all(_text_or_null(v) for v in git.values())), "invalid git metadata")


def _core_thread(t, workspace):
    _require(type(t) is dict and t.keys() - {"path"} == _THREAD, "unsupported producer thread fields")
    _require(all(_name(t[k]) for k in ("id", "sessionId", "model", "modelProvider", "cliVersion"))
             and all(t[k] is None or _name(t[k]) for k in ("projectId", "originator", "reasoningEffort")),
             "invalid thread descriptor")
    _require(t.get("path") is None or _path(t["path"]), "invalid reported path")
    _require(t["source"] in ("cli", "vscode", "exec", "appServer") and t["threadSource"] in (None, "user")
             and t["canAcceptDirectInput"] is True and all(t[k] is None for k in
             ("forkedFromId", "attachedToThreadId", "parentThreadId", "agentNickname", "agentRole")),
             "unsupported thread source or lineage")
    _require(t["historyMode"] in ("legacy", "paginated") and (t["extra"] is None or t["extra"] == {})
             and (t["daybreakEnabled"] is None or type(t["daybreakEnabled"]) is bool), "unsupported thread config")
    _check_environment(t["environments"], workspace)
    _check_display(t)
    core = _pick(t, _CORE_THREAD)
    if "path" in t:
        core["path"] = t["path"]
    return core


def _core_allocation(obj, workspace):
    _require(_fields(obj, _ALLOCATION), "unsupported producer allocation fields")
    t = obj["thread"]
    result = _pick(obj, _CORE_ALLOCATION)
    result["thread"] = _core_thread(t, workspace)
    _require(all(obj[k] == t[k] for k in ("model", "modelProvider", "reasoningEffort")),
             "allocation model or effort disagrees")
    _require((obj["serviceTier"] is None or _name(obj["serviceTier"]))
             and obj["multiAgentMode"] == "explicitRequestOnly", "unsupported allocation configuration")
    for key, predicate in (("disabledPluginIds", _name), ("instructionSources", _path)):
        values = obj[key]
        _require(type(values) is list and len(values) <= 64 and all(predicate(v) for v in values),
                 "invalid allocation descriptors")
    roots = obj["runtimeWorkspaceRoots"]
    envs = t["environments"]
    _require(_roots(roots, workspace) and (not envs or roots == envs[0]["runtimeWorkspaceRoots"]),
             "unsupported or inconsistent allocation roots")
    profile = obj["activePermissionProfile"]
    _require(profile is None or profile == {"id": ":read-only", "extends": None},
             "unsupported active permission profile")
    return result


def _check_read_state(state):
    if state is None:
        return
    _require(_fields(state, "revision firstUnread") and _name(state["revision"]), "invalid read state")
    pos = state["firstUnread"]
    _require(pos is None or pos == {"type": "threadStart"} or
             (_fields(pos, "type turnId") and pos["type"] == "turn" and _name(pos["turnId"])),
             "unsupported unread position")


class ProducerMetadataConnection(RetainedConnection):
    """Use the retained sender, reader and token with the bounded producer metadata profile."""

    def __init__(self, process, workspace, *, frame_limit=256*1024, capture_limit=2*1024*1024,
                 request_limit=64, request_seconds=5, lifetime_seconds=120, cleanup_seconds=1):
        self._first_thread = None
        self._stable = None
        super().__init__(process, workspace, frame_limit=frame_limit, capture_limit=capture_limit,
                         request_limit=request_limit, request_seconds=request_seconds,
                         lifetime_seconds=lifetime_seconds, cleanup_seconds=cleanup_seconds)

    def _accept_half(self, thread, req):
        # Called only after the base has accepted a new reply or announcement.
        # A later idle notification may occupy this same read and pending slot.
        view = _freeze(thread)
        if req.answer is None or req.announced is None:
            self._first_thread = view
            return
        _require(not req.done and req.answer == req.announced and self._first_thread == view,
                 "allocation announcement disagrees")
        self._stable = _freeze(_pick(thread, _STABLE))
        self._identity = req.answer
        self._allocated = req.done = True
        self._first_thread = None

    @staticmethod
    def _decode_frame(frame):
        _require(b"\r" not in frame, "expected LF framing")
        obj = json.loads(frame.decode("utf-8"), object_pairs_hook=_unique,
                         parse_float=_number, parse_constant=_number)
        _require(type(obj) is dict, "expected object envelope")
        _check_scalar_strings(obj)
        if "jsonrpc" in obj:
            _require(obj.pop("jsonrpc") == "2.0", "unsupported RPC version")
        emitted = None
        if "emittedAtMs" in obj:
            _require(_fields(obj, "method params emittedAtMs") and _int64(obj["emittedAtMs"]),
                     "invalid notification timestamp")
            emitted = obj.pop("emittedAtMs")
        return obj, emitted

    def _frame(self, frame):
        obj, _ = self._decode_frame(frame)
        self._dispatch_metadata(obj)

    def _dispatch_metadata(self, obj):
        req = self._pending
        if _fields(obj, "method params"):
            if obj["method"] == "thread/started":
                _require(_fields(obj["params"], "thread"), "invalid allocation announcement")
                t = obj["params"]["thread"]
                params = {"thread": _core_thread(t, self._workspace)}
                super()._notification({"method": obj["method"], "params": params}, req)
                self._accept_half(t, req)
            else:
                super()._notification(obj, req)
            return
        _require(_fields(obj, "id result") or _fields(obj, "id error"), "unsupported server envelope")
        if req is None or "error" in obj:
            super()._reply(obj, req)
            return
        result = obj["result"]
        if req.method == "thread/start":
            projected = _core_allocation(result, self._workspace)
            super()._reply({"id": obj["id"], "result": projected}, req)
            self._accept_half(result["thread"], req)
        elif req.method == "thread/read":
            _require(_fields(result, "thread readState"), "unsupported producer read result")
            t = result["thread"]
            core = _core_thread(t, self._workspace)
            _check_read_state(result["readState"])
            _require(_freeze(_pick(t, _STABLE)) == self._stable, "read configuration changed")
            super()._reply({"id": obj["id"], "result": {"thread": core}}, req)
        else:
            if req.method == "initialize" and type(result) is dict and "codexHome" in result:
                _require(_path(result["codexHome"]), "invalid reported home path")
            super()._reply(obj, req)
