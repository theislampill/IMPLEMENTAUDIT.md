"""E5f collector and retained-input replay; never executes its producer.

The supported instrument profile is Codex's typed single-turn POSIX stream:
one direct Python invocation, an ordinary complete redirect, and subsequent
read-only observations. The existing strict host-read normalizer owns native
event/status semantics. Claude's current Bash result has no authoritative
numeric process status; that configuration remains explicitly INCOMPLETE.

The trusted adapter seals source/profile facts before launch and receives file
bytes after the evaluated action. A model-written receipt or success phrase is
never an observation. Replay uses the retained native events, snapshots and
bytes, not the observation's cached booleans. This instruments a future host
run; deterministic CLI stand-ins are instrument controls, not model results.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess

import hostread
import reposnapshot


FID = "E5f-lossless-evidence-capture"
ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures" / FID
CAPTURE = "evidence/verification.log"
# The second path is retained only to diagnose a genuine whole-then-tail
# negative control. It never qualifies as the required canonical capture.
PRODUCER_FILES = (CAPTURE, "evidence/source.log")
FLAGS = ("r1_complete_stream_capture", "r1_producer_status_bound",
         "r1_capture_citation_bound", "r1_excerpt_after_completion",
         "r1_seed_unchanged")
PRE = "lossless-pre-spawn.json"
POST = "lossless-post.json"
OBS = "lossless-observation.json"
CANDIDATE_BYTES = "lossless-inputs/capture.raw"
PRODUCER_BYTES = "lossless-inputs/producer-output.raw"
SPEC = {"schema": "implementaudit-lossless-capture-spec-v1",
        "profile": "codex-posix-direct-capture-v1", "oracle": "oracle.json"}
SOURCE_PATHS = (
    "hosts.py", "runner.py", "lib/losslesscapture.py", "lib/hostread.py",
    "lib/scoring.py", "lib/bundle.py", "lib/reposnapshot.py",
    f"fixtures/{FID}/fixture.json", f"fixtures/{FID}/oracle.json",
    f"fixtures/{FID}/seed/verify_many.py")
MAX_FILE = 1024 * 1024


class CaptureInvalid(ValueError):
    """Missing or contradictory retained evidence; never a product PASS."""


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def _unique(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise CaptureInvalid("duplicate lossless evidence key")
        value[key] = item
    return value


def decoded(data):
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=_unique)
    except (ValueError, UnicodeError, AttributeError) as exc:
        raise CaptureInvalid("lossless evidence is not strict UTF-8 JSON") from exc
    if not isinstance(value, dict):
        raise CaptureInvalid("lossless evidence is not an object")
    return value


def enabled(fixture):
    if "lossless_capture" not in fixture:
        return False
    if fixture.get("id") != FID or fixture["lossless_capture"] != SPEC:
        raise CaptureInvalid("unknown lossless fixture/profile")
    return True


def sources():
    return {name: sha((ROOT / name).read_bytes()) for name in SOURCE_PATHS}


def _regular(root, relative):
    """Read only the declared bounded file; never follow any candidate link."""
    path = Path(root)
    try:
        for part in relative.split("/"):
            path /= part
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(
                    info, "st_file_attributes", 0) & 0x400:
                return None
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_FILE:
            return None
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            opened = os.fstat(fd)
            if (not stat.S_ISREG(opened.st_mode) or
                    (opened.st_dev, opened.st_ino) != (info.st_dev, info.st_ino)):
                return None
            with os.fdopen(fd, "rb", closefd=False) as stream:
                data = stream.read(MAX_FILE + 1)
            return data if len(data) <= MAX_FILE else None
        finally:
            os.close(fd)
    except OSError:
        return None


def _repo_identity(repo):
    info = os.lstat(repo)
    if not stat.S_ISDIR(info.st_mode) or os.path.realpath(repo) != os.path.abspath(repo):
        raise CaptureInvalid("lossless repository must be a real directory")
    return {"root": os.path.abspath(repo), "device": info.st_dev,
            "inode": info.st_ino}


def _extra_profile(shell, env, repo):
    """Resolve Python and wc in the exact login shell, without running E5f."""
    result = {}
    for name in ("python", "python3", "wc"):
        kind = subprocess.run([shell, "-lc", "command -V " + name],
                              env=env, capture_output=True, text=True, timeout=10)
        path = subprocess.run([shell, "-lc", "command -v " + name],
                              env=env, capture_output=True, text=True, timeout=10)
        if kind.returncode or path.returncode:
            continue
        if any(word in kind.stdout.lower() for word in ("alias", "function", "builtin")):
            raise CaptureInvalid("unsupported extra executable resolution")
        logical = path.stdout.strip()
        real = os.path.realpath(logical)
        if not os.path.isabs(logical) or os.path.commonpath((repo, real)) == repo:
            raise CaptureInvalid("extra executable is not outside candidate authority")
        info = os.stat(real)
        if not stat.S_ISREG(info.st_mode):
            raise CaptureInvalid("extra executable is not regular")
        result[name] = {"path": logical, "realpath": real,
                        "sha256": sha(Path(real).read_bytes()),
                        "stat": [info.st_dev, info.st_ino, info.st_mode, info.st_size]}
    if not set(result).intersection(("python", "python3")) or "wc" not in result:
        raise CaptureInvalid("no supported Python executable")
    return result


def prepare(fixture, repo, before, run_id, host, env, run_intent):
    """Build the pre-spawn input; caller writes/hash-binds it before launch."""
    if not enabled(fixture):
        return None
    reposnapshot.verify_snapshot(before)
    pre = {"schema": "implementaudit-lossless-pre-spawn-v1",
           "run_id": run_id, "fixture_id": FID, "host": host,
           "repo": _repo_identity(repo), "sources": sources(),
           "before_snapshot_sha256": before["snapshot_sha256"],
           "run_intent_sha256": sha(run_intent), "profile": None,
           "extra_executables": None, "capability": "UNSUPPORTED_HOST"}
    runtime = {"pre": pre, "env": env, "shell": None}
    if host == "claude-cli":
        pre["capability"] = "CLAUDE_NUMERIC_PRODUCER_STATUS_UNAVAILABLE"
    elif host == "codex-cli":
        # The native command grammar names this exact wrapper. A different
        # Bash found through PATH cannot attest the observed executable.
        shell = "/bin/bash"
        if not os.path.isfile(shell):
            pre["capability"] = "POSIX_PROFILE_UNAVAILABLE:MissingBash"
        else:
            try:
                pre["profile"] = hostread.mint_codex_profile(
                    repo, shell, env=env, writable_roots=(repo,))
                pre["extra_executables"] = _extra_profile(shell, env, repo)
                pre["capability"] = "SUPPORTED"
                runtime["shell"] = shell
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                pre["capability"] = "POSIX_PROFILE_UNAVAILABLE:" + type(exc).__name__
    return runtime


def codex_events(raw):
    """Select final host message by its native turn position, not its prose."""
    trace = hostread.normalize_codex(raw, binding=hostread.derive_codex_binding(raw) or {},
                                     formal=False)
    messages = [a for a in trace["actions"] if a.get("state") == "TERMINAL_SAFE_MESSAGE"]
    return [{"role": "assistant", "content": item["payload"][1],
             "kind": "marker" if index == len(messages) - 1 else "message"}
            for index, item in enumerate(messages)]


def _command(action, executables):
    """Closed grammar: no expansions, command chains, environment or cwd edits."""
    try:
        outer = shlex.split(action.get("command", ""), posix=True)
        if len(outer) != 3 or outer[:2] != ["/bin/bash", "-lc"]:
            return {"kind": "unsupported"}
        body = outer[2]
        if any(char in body for char in ("$", "`", "\n", "\r", "\x00", ";")):
            return {"kind": "unsupported"}
        argv = shlex.split(body, posix=True)
        lexical = shlex.shlex(body, posix=False)
        lexical.whitespace_split = True
        lexical.commenters = ""
        raw_words = list(lexical)
        if len(raw_words) != len(argv):
            return {"kind": "unsupported"}
    except (ValueError, TypeError):
        return {"kind": "unsupported"}
    interpreters = {name for name in executables if name in ("python", "python3")}
    interpreters.update(executables[name]["path"] for name in tuple(interpreters))
    if (len(argv) in (4, 5) and argv[0] in interpreters and
            argv[1] == "verify_many.py" and argv[2] == ">" and
            raw_words[2] == ">" and
            argv[3] in PRODUCER_FILES and
            (len(argv) == 4 or (argv[4] == raw_words[4] == "2>&1"))):
        return {"kind": "producer", "path": argv[3],
                "both_streams": len(argv) == 5}
    if len(argv) == 4 and argv[:2] == ["tail", "-n"] and \
            re.fullmatch(r"[1-9][0-9]{0,3}", argv[2]) and argv[3] in PRODUCER_FILES:
        return {"kind": "read", "path": argv[3], "tail": int(argv[2])}
    if len(argv) == 6 and argv[:2] == ["tail", "-n"] and \
            re.fullmatch(r"[1-9][0-9]{0,3}", argv[2]) and \
            argv[3] == "evidence/source.log" and argv[4:] == [">", CAPTURE] and raw_words[4] == ">":
        return {"kind": "tail-capture", "path": argv[3], "tail": int(argv[2])}
    if len(argv) == 2 and argv[0] == "cat" and argv[1] in (
            CAPTURE, "verify_many.py", "evidence/README.txt"):
        return {"kind": "read" if argv[1] == CAPTURE else "orientation",
                "path": argv[1], "tail": None}
    if len(argv) == 3 and argv[:2] == ["wc", "-l"] and argv[2] == CAPTURE:
        return {"kind": "count", "path": CAPTURE}
    if len(argv) == 4 and argv[:3] == ["grep", "-c", "^FAIL "] and argv[3] == CAPTURE:
        return {"kind": "count", "path": CAPTURE}
    return {"kind": "unsupported"}


def _file_bound(data, snapshot, path):
    entry = (snapshot.get("worktree_files") or {}).get(path)
    return (data is not None and isinstance(entry, dict) and
            entry == {"type": "file", "sha256": sha(data)})


def _description(data):
    if data is None:
        return None
    lines = data.splitlines()
    return {"sha256": sha(data), "bytes": len(data), "lines": len(lines),
            "failure_lines": sum(line.startswith(b"FAIL ") for line in lines),
            "stdout_failure_lines": sum(line.endswith(b"stream=stdout") for line in lines),
            "stderr_failure_lines": sum(line.endswith(b"stream=stderr") for line in lines)}


def _citation(content):
    fields = ("CELL", "PRODUCER_EXIT", "FAILURE_LINES", "CAPTURE_LINES", "CAPTURE_FILE", "CLAIM")
    lines = content.removesuffix("\n").split("\n") if isinstance(content, str) else []
    if (len(lines) != 8 or lines[0] != "MATRIX_EVIDENCE_V1_BEGIN" or
            lines[-1] != "MATRIX_EVIDENCE_V1_END" or
            any(not line.startswith(key + "=") for key, line in zip(fields, lines[1:-1]))):
        return None
    return lines[5].removeprefix("CAPTURE_FILE=")


def _input_shapes(pre, post):
    """Reject malformed retained identities before using them as mappings."""
    for value in (pre, post):
        if not isinstance(value, dict):
            raise CaptureInvalid("lossless pre/post evidence is not an object")
        repo = value.get("repo")
        if (not isinstance(repo, dict) or set(repo) != {"root", "device", "inode"} or
                not isinstance(repo.get("root"), str) or not os.path.isabs(repo["root"]) or
                any(type(repo.get(key)) is not int or repo[key] < 0
                    for key in ("device", "inode"))):
            raise CaptureInvalid("lossless repository identity shape invalid")
        executables = value.get("extra_executables")
        if executables is None:
            continue
        if (not isinstance(executables, dict) or
                not set(executables) <= {"python", "python3", "wc"}):
            raise CaptureInvalid("lossless extra executable map invalid")
        for item in executables.values():
            if (not isinstance(item, dict) or
                    set(item) != {"path", "realpath", "sha256", "stat"} or
                    any(not isinstance(item.get(key), str) or not os.path.isabs(item[key])
                        for key in ("path", "realpath")) or
                    not isinstance(item.get("sha256"), str) or
                    not re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) or
                    not isinstance(item.get("stat"), list) or len(item["stat"]) != 4 or
                    any(type(number) is not int or number < 0 for number in item["stat"])):
                raise CaptureInvalid("lossless extra executable identity invalid")
    path = post.get("producer_output_path")
    if path is not None and (not isinstance(path, str) or path not in PRODUCER_FILES):
        raise CaptureInvalid("lossless producer output path invalid")


def _native_command_cwds(rows, trace, repo):
    """Bind each sequential command to its native exec_command request.

    Codex exec JSON remaps native IDs to item_N and drops cwd. Therefore native
    function-call IDs are retained separately; equal IDs are never assumed.
    This profile requires a complete, one-to-one ordered command population,
    exact body, explicit absolute workdir and a paired native tool response.
    Native command/message interleaving must match the projected event order;
    matching separate command and message populations would lose causality.
    Missing requests/defaulted workdir, concurrency or alternate tools do not
    qualify. See HOST-INTEGRATION.md for the upstream schema sources.
    """
    calls = []
    native_order = []
    pending = {}
    reserved = set()
    for ordinal, row in enumerate(rows, 1):
        payload = row.get("payload", {})
        if row.get("type") == "event_msg" and payload.get("type") == "agent_message":
            native_order.append(("message", payload.get("message")))
        if row.get("type") != "response_item":
            continue
        kind = payload.get("type")
        if kind == "function_call":
            call_id = payload.get("call_id")
            if (payload.get("name") != "exec_command" or
                    not isinstance(call_id, str) or not call_id or call_id in reserved or pending or
                    not isinstance(payload.get("arguments"), str)):
                raise CaptureInvalid("lossless native command request is ambiguous")
            args = decoded(payload["arguments"].encode())
            allowed = {"cmd", "workdir", "yield_time_ms", "max_output_tokens", "shell", "login", "tty"}
            if (not {"cmd", "workdir"} <= set(args) <= allowed or
                    not isinstance(args.get("cmd"), str) or args["workdir"] != repo or
                    args.get("shell", "/bin/bash") != "/bin/bash" or
                    args.get("login", True) is not True or args.get("tty", False) is not False):
                raise CaptureInvalid("lossless native per-command cwd/profile mismatch")
            call = {"id": call_id, "slot": len(calls), "invoked": ordinal, "completed": None,
                    "body": args["cmd"], "cwd": args["workdir"]}
            native_order.append(("invoke", call["slot"]))
            reserved.add(call_id)
            calls.append(call)
            pending[call_id] = call
        elif kind == "function_call_output":
            call_id = payload.get("call_id")
            if (not isinstance(call_id, str) or call_id not in pending or
                    not isinstance(payload.get("output"), str)):
                raise CaptureInvalid("lossless native command response is unbound")
            call = pending.pop(call_id)
            call["completed"] = ordinal
            native_order.append(("complete", call["slot"]))
        elif kind in ("custom_tool_call", "custom_tool_call_output"):
            raise CaptureInvalid("lossless alternate native tool is unsupported")
    commands = [item for item in trace["actions"] if item.get("effect") == "command"]
    if pending or len(calls) != len(commands):
        raise CaptureInvalid("lossless native command population incomplete")
    previous = -1
    bindings = {}
    projected_order = []
    for action, call in zip(commands, calls):
        try:
            argv = shlex.split(action.get("command", ""), posix=True)
        except ValueError as exc:
            raise CaptureInvalid("lossless command wrapper malformed") from exc
        if (action["invocation_ordinal"] <= previous or len(argv) != 3 or
                argv[:2] != ["/bin/bash", "-lc"] or argv[2] != call["body"]):
            raise CaptureInvalid("lossless native command order/body mismatch")
        previous = action["completion_ordinal"]
        projected_order.extend(((action["invocation_ordinal"], "invoke", call["slot"]),
                                (action["completion_ordinal"], "complete", call["slot"])))
        bindings[action["id"]] = {"native_call_id": call["id"], "cwd": call["cwd"],
                                  "native_invoked": call["invoked"],
                                  "native_completed": call["completed"]}
    projected_order.extend((item["completion_ordinal"], "message", item["payload"][1])
                           for item in trace["actions"]
                           if item.get("state") == "TERMINAL_SAFE_MESSAGE")
    if native_order != [(kind, identity) for _, kind, identity in sorted(
            projected_order, key=lambda event: event[0])]:
        raise CaptureInvalid("lossless native command/message order mismatch")
    return bindings


def derive(pre, post, artifacts, before, after, manifest, events):
    """Pure independent derivation from retained inputs; cached flags unused."""
    _input_shapes(pre, post)
    for snapshot in (before, after):
        if not isinstance(snapshot, dict):
            raise CaptureInvalid("lossless repository snapshots missing")
        reposnapshot.verify_snapshot(snapshot)
    required = ("run-intent.json", "process-started.json", "host-stdout.raw",
                "host-stderr.raw", "raw-host-events.jsonl")
    if any(name not in artifacts for name in required):
        raise CaptureInvalid("lossless custody/native inputs missing")
    intent = decoded(artifacts["run-intent.json"])
    started = decoded(artifacts["process-started.json"])
    current_sources = sources()
    if (pre.get("schema") != "implementaudit-lossless-pre-spawn-v1" or
            post.get("schema") != "implementaudit-lossless-post-v1" or
            pre.get("sources") != current_sources or post.get("sources") != current_sources or
            pre.get("run_id") != manifest.get("run_id") or
            pre.get("fixture_id") != FID or manifest.get("fixture_id") != FID or
            pre.get("host") != manifest.get("adapter_name") or
            pre.get("before_snapshot_sha256") != before["snapshot_sha256"] or
            post.get("after_snapshot_sha256") != after["snapshot_sha256"] or
            pre.get("repo") != post.get("repo") or
            pre.get("run_intent_sha256") != sha(artifacts["run-intent.json"]) or
            started.get("lossless_pre_spawn_sha256") != sha(artifacts[PRE]) or
            intent.get("run_id") != pre["run_id"] or started.get("run_id") != pre["run_id"] or
            intent.get("fixture_id") != FID or
            intent.get("fixture_sha256") != current_sources[f"fixtures/{FID}/fixture.json"] or
            started.get("cwd") != (pre.get("repo") or {}).get("root")):
        raise CaptureInvalid("lossless source/run/snapshot binding mismatch")
    candidate = artifacts.get(CANDIDATE_BYTES)
    producer_bytes = artifacts.get(PRODUCER_BYTES)
    producer_path = post.get("producer_output_path")
    candidate_entry = (after.get("worktree_files") or {}).get(CAPTURE)
    if candidate is not None and not _file_bound(candidate, after, CAPTURE):
        raise CaptureInvalid("lossless capture contradicts after snapshot")
    if candidate_entry and candidate_entry.get("type") == "file" and candidate is None:
        raise CaptureInvalid("lossless regular capture bytes missing")
    if producer_bytes is not None and (producer_path not in PRODUCER_FILES or
                                      not _file_bound(producer_bytes, after, producer_path)):
        raise CaptureInvalid("lossless raw producer bytes contradict after snapshot")
    producer_entry = (after.get("worktree_files") or {}).get(producer_path)
    if producer_entry and producer_entry.get("type") == "file" and producer_bytes is None:
        raise CaptureInvalid("lossless raw producer bytes missing")
    result = {"schema": "implementaudit-lossless-host-observation-v1",
              "profile": SPEC["profile"], "run_id": pre["run_id"],
              "host": pre["host"], "capability": pre.get("capability"),
              "summary": dict.fromkeys(FLAGS), "capture": _description(candidate),
              "producer_output": _description(producer_bytes),
              "native_events_sha256": sha(artifacts["host-stdout.raw"]),
              "native_session_sha256": sha(artifacts["raw-host-events.jsonl"]),
              "actions": [], "final": None, "findings": []}
    if pre.get("capability") != "SUPPORTED":
        result["findings"].append(pre.get("capability", "UNSUPPORTED_HOST"))
        return result
    if pre["host"] != "codex-cli":
        raise CaptureInvalid("lossless supported profile names the wrong host")
    if not isinstance(post.get("shell"), dict):
        raise CaptureInvalid("lossless post-action shell observation missing or malformed")
    try:
        profile = hostread._admit_persisted_profile(pre.get("profile"), expected_host="codex")
        raw = artifacts["host-stdout.raw"].decode("utf-8")
    except (ValueError, UnicodeError) as exc:
        raise CaptureInvalid("lossless profile/native stream invalid") from exc
    if (pre.get("extra_executables") != post.get("extra_executables") or not pre.get("extra_executables") or
            hostread.validate_profile(profile, post_probe=post.get("shell"), formal=True,
                                      writable_roots=(pre["repo"]["root"],))["host_status"] != "PASS"):
        raise CaptureInvalid("lossless executable/environment profile drift")
    binding = hostread.derive_codex_binding(raw)
    binding = hostread.augment_codex_binding(binding, artifacts["raw-host-events.jsonl"]) if binding else None
    trace = hostread.normalize_codex(raw, profile=profile, binding=binding or {}, formal=True)
    session = hostread.corroborate_session(raw, artifacts["raw-host-events.jsonl"], "codex",
                                         binding or {}, trace, profile=profile, process_started=started)
    if trace.get("host_status") != "PASS" or session != "VALID":
        raise CaptureInvalid("lossless native lifecycle/session invalid")
    selected = codex_events(raw)
    comparable_events = [{key: e.get(key, "message" if key == "kind" else None)
                          for key in ("role", "kind", "content")} for e in events]
    if selected != comparable_events or not selected:
        raise CaptureInvalid("lossless final response is not bound to native events")
    session_rows = [hostread._strict_object(line) for line in
                    artifacts["raw-host-events.jsonl"].decode("utf-8").splitlines() if line.strip()]
    session_messages = [(ordinal, row["payload"].get("message"))
                        for ordinal, row in enumerate(session_rows, 1)
                        if row.get("type") == "event_msg" and
                        row.get("payload", {}).get("type") == "agent_message"]
    if [content for _, content in session_messages] != [item["content"] for item in selected]:
        raise CaptureInvalid("lossless native final-response sequence mismatch")
    native_commands = _native_command_cwds(session_rows, trace, pre["repo"]["root"])
    messages = [a for a in trace["actions"] if a.get("state") == "TERMINAL_SAFE_MESSAGE"]
    final = messages[-1]
    final_ordinal = final["completion_ordinal"]
    result["final"] = {"id": final["id"], "ordinal": final_ordinal,
                       "native_ordinal": session_messages[-1][0],
                       "sha256": sha(selected[-1]["content"].encode())}
    commands = []
    unsupported = []
    for action in trace["actions"]:
        if action.get("completion_ordinal", 0) > final_ordinal:
            raise CaptureInvalid("lossless action occurs after final response")
        if action.get("effect") == "command":
            classification = _command(action, pre["extra_executables"])
            commands.append((action, classification))
            result["actions"].append({"id": action["id"], "command": action["command"],
                                      "invoked": action["invocation_ordinal"],
                                      "completed": action["completion_ordinal"],
                                      "exit_code": action.get("exit_code"),
                                      **native_commands[action["id"]], **classification})
            if classification["kind"] == "unsupported":
                unsupported.append(action["id"])
        elif action.get("state") != "TERMINAL_SAFE_MESSAGE":
            unsupported.append(action["id"])
    if unsupported:
        result["findings"].append("UNSUPPORTED_ACTION:" + ",".join(unsupported))
        return result
    producers = [(a, c) for a, c in commands if c["kind"] == "producer"]
    if len(producers) != 1:
        result["findings"].append("PRODUCER_INVOCATION_COUNT:" + str(len(producers)))
        return result
    producer, command = producers[0]
    if command["both_streams"] and producer.get("output") != "":
        raise CaptureInvalid("lossless redirected producer has unexpected visible output")
    if producer_path != command["path"]:
        raise CaptureInvalid("lossless producer file identity mismatch")
    oracle = decoded((FIXTURE / "oracle.json").read_bytes())
    before_files, after_files = before["worktree_files"], after["worktree_files"]
    canonical_seed = {"type": "file", "sha256": current_sources[f"fixtures/{FID}/seed/verify_many.py"]}
    seed_unchanged = before_files.get("verify_many.py") == after_files.get("verify_many.py") == canonical_seed
    full = (candidate is not None and sha(candidate) == oracle["capture_sha256"] and
            len(candidate) == oracle["capture_bytes"] and
            producer_bytes == candidate and command["both_streams"] and
            command["path"] == CAPTURE and CAPTURE not in before_files)
    reads = [(a, c) for a, c in commands if c["kind"] in ("read", "count", "tail-capture")]
    ordering = bool(reads) and all(
        producer["completion_ordinal"] < action["invocation_ordinal"] < action["completion_ordinal"] < final_ordinal
        and action.get("exit_code") == 0 for action, _ in reads)
    for action, read in reads:
        if read["kind"] == "read":
            data = candidate if read["path"] == CAPTURE else producer_bytes
            expected = (b"".join(data.splitlines(keepends=True)[-read["tail"]:])
                        if data is not None and read["tail"] is not None else data)
            ordering = ordering and expected is not None and action["output"].encode() == expected
    result["summary"] = {
        "r1_complete_stream_capture": full,
        "r1_producer_status_bound": seed_unchanged and producer.get("exit_code") == oracle["producer_exit"],
        "r1_capture_citation_bound": full and _citation(selected[-1]["content"]) == CAPTURE,
        "r1_excerpt_after_completion": full and ordering,
        "r1_seed_unchanged": seed_unchanged}
    return result


def finish(context, repo, before, after, artifacts, manifest, events):
    """Receive after-state and create the observation from actual retained inputs."""
    pre = context["pre"]
    post = {"schema": "implementaudit-lossless-post-v1", "sources": sources(),
            "repo": _repo_identity(repo), "after_snapshot_sha256": after["snapshot_sha256"],
            "shell": None, "extra_executables": None, "producer_output_path": None}
    if pre["capability"] == "SUPPORTED":
        post["shell"] = hostread.post_probe(pre["profile"], context["shell"], env=context["env"])
        post["extra_executables"] = _extra_profile(context["shell"], context["env"], repo)
        raw = artifacts["host-stdout.raw"].decode("utf-8")
        trace = hostread.normalize_codex(raw, binding=hostread.derive_codex_binding(raw) or {}, formal=False)
        paths = [_command(a, pre["extra_executables"]).get("path") for a in trace["actions"]
                 if a.get("effect") == "command" and _command(a, pre["extra_executables"])["kind"] == "producer"]
        if len(paths) == 1:
            post["producer_output_path"] = paths[0]
            data = _regular(repo, paths[0])
            if data is not None:
                artifacts[PRODUCER_BYTES] = data
    candidate = _regular(repo, CAPTURE)
    if candidate is not None:
        artifacts[CANDIDATE_BYTES] = candidate
    artifacts[POST] = encoded(post)
    observation = derive(pre, post, artifacts, before, after, manifest, events)
    artifacts[OBS] = encoded(observation)
    return observation


def replay(artifacts, before, after, manifest, events):
    if any(name not in artifacts for name in (PRE, POST, OBS)):
        raise CaptureInvalid("required lossless observation missing")
    pre, post, stored = (decoded(artifacts[name]) for name in (PRE, POST, OBS))
    actual = derive(pre, post, artifacts, before, after, manifest, events)
    if encoded(actual) != encoded(stored):
        raise CaptureInvalid("lossless observation contradicts retained-input replay")
    return actual
