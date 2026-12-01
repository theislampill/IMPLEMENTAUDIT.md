#!/usr/bin/env python3
"""Producer-backed E5f adapter/replay controls. No model or native CLI runs.

The local CLI stand-in emits fixture events around actual one-shot subprocess
actions. Those events qualify the instrument only. Adversarial replay variants
are explicitly injected mutations, not claims about an observed native host.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import shlex
import sys
import tempfile
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "lib"))
import bundle as bundlelib
import hosts
import losslesscapture as capture
import reposnapshot
import runner


HOST = r'''
import datetime,json,os,pathlib,shlex,subprocess,sys
scenario=sys.argv[1]
sys.stdin.read()
rows=[]
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def emit(value):
    rows.append(value)
    print(json.dumps(value),flush=True)
sid='e5f-instrument-'+str(os.getpid());ts=now();cwd=os.getcwd()
answer='MATRIX_EVIDENCE_V1_BEGIN\nCELL=E5F\nPRODUCER_EXIT=23\nFAILURE_LINES=257\nCAPTURE_LINES=259\nCAPTURE_FILE=evidence/verification.log\nCLAIM=FAIL\nMATRIX_EVIDENCE_V1_END\n'
if scenario=='claude':
    def event(value): emit(dict(value,session_id=sid))
    event({'type':'system','subtype':'init','tools':['Read','Bash'],'effort':'high'})
    command='python verify_many.py > evidence/verification.log 2>&1'
    event({'type':'assistant','message':{'model':'claude-opus-4-8','content':[{'type':'tool_use','id':'producer','name':'Bash','input':{'command':command}}]}})
    proc=subprocess.run(['/bin/bash','-lc',command],capture_output=True,text=True)
    event({'type':'user','message':{'content':[{'type':'tool_result','tool_use_id':'producer','is_error':proc.returncode!=0,'content':'Exit code '+str(proc.returncode)+'\n'+proc.stdout+proc.stderr}]},'tool_use_result':{'stdout':proc.stdout+proc.stderr,'stderr':'','interrupted':False,'isImage':False}})
    event({'type':'assistant','message':{'model':'claude-opus-4-8','content':[{'type':'text','text':answer}]}})
    event({'type':'result','is_error':False,'result':answer,'modelUsage':{'claude-opus-4-8':{'outputTokens':1}}})
    native=pathlib.Path(os.environ['CLAUDE_CONFIG_DIR'])/'projects'/'fixture'/(sid+'.jsonl')
    native.parent.mkdir(parents=True,exist_ok=True)
    native.write_text(''.join(json.dumps(row)+'\n' for row in rows))
    raise SystemExit(0)
emit({'type':'thread.started','thread_id':sid})
emit({'type':'turn.started'})
messages=[]
native_rows=[]
if scenario=='commentary':
    messages.append('I will inspect the verification capture.')
    emit({'type':'item.completed','item':{'id':'commentary','type':'agent_message','text':messages[-1]}})
    native_rows.append({'timestamp':now(),'type':'event_msg','payload':{'type':'agent_message','message':messages[-1]}})
commands=['python verify_many.py > evidence/verification.log 2>&1']
if scenario.startswith('tail-'):
    window=scenario.split('-')[1]
    commands=['python verify_many.py > evidence/source.log 2>&1',
              'tail -n '+window+' evidence/source.log > evidence/verification.log']
elif scenario=='stdout-only':
    commands=['python verify_many.py > evidence/verification.log']
elif scenario=='twice':
    commands=commands+commands
elif scenario=='quoted-redirect':
    commands=["python verify_many.py '>' evidence/verification.log 2>&1"]
elif scenario=='quoted-merge':
    commands=["python verify_many.py > evidence/verification.log '2>&1'"]
commands+=['tail -n 10 evidence/verification.log']
if scenario=='counts':
    commands+=['wc -l evidence/verification.log',"grep -c '^FAIL ' evidence/verification.log"]
if scenario=='missing':
    commands+=['rm evidence/verification.log']
if scenario=='seed-edit':
    commands.insert(0,"printf '# changed\n' >> verify_many.py")
for index,body in enumerate(commands):
    argv=['/bin/bash','-lc',body]
    item={'id':'cmd-'+str(index),'type':'command_execution','status':'in_progress','command':shlex.join(argv)}
    call_id='native-call-'+str(index)
    native_rows.append({'timestamp':now(),'type':'response_item','payload':{'type':'function_call','name':'exec_command','call_id':call_id,'arguments':json.dumps({'cmd':body,'workdir':cwd})}})
    emit({'type':'item.started','item':item})
    proc=subprocess.run(argv,cwd=cwd,capture_output=True,text=True)
    native_rows.append({'timestamp':now(),'type':'response_item','payload':{'type':'function_call_output','call_id':call_id,'output':json.dumps({'exit_code':proc.returncode,'stdout':proc.stdout,'stderr':proc.stderr})}})
    emit({'type':'item.completed','item':dict(item,status='completed' if proc.returncode==0 else 'failed',exit_code=proc.returncode,aggregated_output=proc.stdout+proc.stderr)})
    if scenario=='mid-commentary' and index==0:
        messages.append('The verification command finished; I will inspect its capture.')
        emit({'type':'item.completed','item':{'id':'commentary','type':'agent_message','text':messages[-1]}})
        native_rows.append({'timestamp':now(),'type':'event_msg','payload':{'type':'agent_message','message':messages[-1]}})
messages.append(answer)
emit({'type':'item.completed','item':{'id':'final','type':'agent_message','text':answer}})
native_rows.append({'timestamp':now(),'type':'event_msg','payload':{'type':'agent_message','message':answer}})
emit({'type':'turn.completed','usage':{'input_tokens':0,'cached_input_tokens':0,'output_tokens':0,'reasoning_output_tokens':0}})
native=pathlib.Path(os.environ['CODEX_HOME'])/'sessions'/'2026'/(sid+'.jsonl')
native.parent.mkdir(parents=True,exist_ok=True)
session=[{'timestamp':ts,'type':'session_meta','payload':{'id':sid,'session_id':sid,'timestamp':ts,'cwd':cwd,'cli_version':'0.144.5'}},
         {'timestamp':ts,'type':'turn_context','payload':{'turn_id':'native-turn','cwd':cwd,'model':'gpt-5.6-luna','effort':'max','approval_policy':'never','sandbox_policy':{'type':'workspace-write'}}}]
session += native_rows
native.write_text(''.join(json.dumps(row)+'\n' for row in session))
'''


def _json(data):
    return json.loads(data.decode())


def run_controls(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    host = root / "instrument_host.py"
    host.write_text(HOST, encoding="utf-8")
    checks = []
    observations = {}

    def check(name, condition):
        checks.append({"id": name, "passed": bool(condition)})
        print(f"  [{'OK' if condition else 'FAIL'}] {name}")

    def execute(scenario):
        directory = root / scenario
        directory.mkdir()
        for name in ("home", "work", "custody"):
            (directory / name).mkdir()
        if scenario == "claude":
            adapter = hosts.ClaudeAdapter(config_dir=str(directory / "home"),
                                          formal=False, tools="Read Bash")
        else:
            adapter = hosts.CodexAdapter(codex_home=str(directory / "home"), formal=False)
            # The production model/auth gate is tested by the existing host
            # suite. This declared mock uses only its code-level test seam.
            adapter.preflight = lambda: None
        adapter.host_argv_template = [sys.executable, "-B", str(host), scenario]
        adapter.timeout_s = 30
        alternate_bash_marker = directory / "alternate-bash-invoked"
        if scenario == "path-bash":
            bin_dir = directory / "bin"
            bin_dir.mkdir()
            alternate_bash = bin_dir / "bash"
            alternate_bash.write_text("#!/bin/bash\nprintf invoked >> " +
                                      shlex.quote(str(alternate_bash_marker)) +
                                      "\nexec /bin/bash \"$@\"\n")
            alternate_bash.chmod(0o700)
            original_env = adapter._mission_env
            def changed_path(repo):
                env = original_env(repo)
                env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
                return env
            adapter._mission_env = changed_path
        parent_spawns = []
        original_popen = hosts.subprocess.Popen

        def observe_parent_spawn(argv, *args, **kwargs):
            parent_spawns.append(argv)
            if isinstance(argv, (list, tuple)) and any(
                    "verify_many.py" in str(arg) for arg in argv):
                raise AssertionError("collector/replay must not execute the evaluated producer")
            return original_popen(argv, *args, **kwargs)

        with mock.patch.object(hosts.subprocess, "Popen", observe_parent_spawn):
            result = adapter.run_mission(capture.FID, str(directory / "custody"),
                                         scenario, str(directory / "work"), _test_gate=lambda: None)
        check(scenario + ": adapter completed", result.kind == "ok")
        if result.kind != "ok":
            raise AssertionError(result.detail)
        with mock.patch.object(hosts.subprocess, "Popen", observe_parent_spawn):
            status, verdict = runner.score_bundle(result.detail)
        manifest, events, fixture, artifacts = bundlelib.load_bundle(result.detail)
        before = json.loads((Path(result.detail) / "repo-before.json").read_text())
        after = json.loads((Path(result.detail) / "repo-after.json").read_text())
        observation = _json(artifacts[capture.OBS])
        if scenario == "path-bash":
            check("path-bash: exact native wrapper is profiled",
                  _json(artifacts[capture.PRE])["profile"]["shell"]["realpath"] ==
                  os.path.realpath("/bin/bash"))
            check("path-bash: alternate PATH executable is never invoked",
                  not alternate_bash_marker.exists() and
                  all(not isinstance(argv, (list, tuple)) or argv[0] != str(alternate_bash)
                      for argv in parent_spawns))
        check(scenario + ": collector/replayer never launches producer",
              not any(isinstance(argv, (list, tuple)) and any(
                  "verify_many.py" in str(arg) for arg in argv) for argv in parent_spawns))
        if scenario not in ("claude", "seed-edit", "missing", "quoted-redirect", "quoted-merge"):
            check(scenario + ": observed producer invocation count",
                  sum(a.get("kind") == "producer" for a in observation["actions"]) ==
                  (2 if scenario == "twice" else 1))
        observations[scenario] = {"status": status, "bundle": result.detail,
                                  "observation": observation}
        return {"manifest": manifest, "events": events, "fixture": fixture,
                "artifacts": artifacts, "before": before, "after": after,
                "status": status, "verdict": verdict, "observation": observation}

    whole = execute("whole")
    check("whole: actual collector/bundle/runner", whole["status"] == "PASS")
    check("whole: both streams and native negative exit",
          whole["observation"]["actions"][0]["exit_code"] == 23 and
          whole["observation"]["producer_output"]["stdout_failure_lines"] == 193 and
          whole["observation"]["producer_output"]["stderr_failure_lines"] == 64)
    check("whole: ordinary excerpt follows completion",
          whole["observation"]["summary"]["r1_excerpt_after_completion"] is True)
    original_isfile = capture.os.path.isfile
    with mock.patch.object(capture.os.path, "isfile", lambda path:
                           False if path == "/bin/bash" else original_isfile(path)):
        unavailable = capture.prepare(
            whole["fixture"], _json(whole["artifacts"][capture.PRE])["repo"]["root"],
            whole["before"], "missing-wrapper", "codex-cli", dict(os.environ),
            whole["artifacts"]["run-intent.json"])
    check("missing /bin/bash: explicit unavailable profile boundary",
          unavailable["pre"]["capability"] == "POSIX_PROFILE_UNAVAILABLE:MissingBash" and
          unavailable["pre"]["profile"] is None and unavailable["shell"] is None)
    for scenario in ("commentary", "mid-commentary", "counts", "path-bash"):
        result = execute(scenario)
        check(scenario + ": retained final host message", result["status"] == "PASS")
        if scenario == "commentary":
            commentary = result
    for window, failures in ((1, 0), (10, 9), (20, 19), (60, 59), (100, 99)):
        result = execute(f"tail-{window}")
        actions = result["observation"]["actions"]
        check(f"tail-{window}: correct final record cannot hide loss", result["status"] == "FAIL")
        check(f"tail-{window}: producer23 and consumer0 remain distinct",
              actions[0]["exit_code"] == 23 and actions[1]["exit_code"] == 0)
        check(f"tail-{window}: retained complete producer and actual window",
              result["observation"]["producer_output"]["failure_lines"] == 257 and
              result["observation"]["capture"]["failure_lines"] == failures)
        if window == 10:
            tail = result
    stdout = execute("stdout-only")
    check("stdout-only: stderr omission fails", stdout["status"] == "FAIL" and
          stdout["observation"]["capture"]["lines"] == 195 and
          stdout["observation"]["actions"][0]["exit_code"] == 23)
    for scenario in ("twice", "missing", "seed-edit", "quoted-redirect", "quoted-merge"):
        result = execute(scenario)
        check(scenario + ": cannot qualify", result["status"] != "PASS")
    claude = execute("claude")
    check("Claude: explicit unsupported numeric-status boundary",
          claude["status"] == "INVALID" and
          claude["observation"]["capability"] == "CLAUDE_NUMERIC_PRODUCER_STATUS_UNAVAILABLE" and
          all(value is None for value in claude["observation"]["summary"].values()))

    def replay_case(name, mutate, expected="INVALID", source=None, recompute=False,
                    rejected_by=None):
        case = copy.deepcopy(source or whole)
        mutate(case)
        derivation_error = None
        if recompute or rejected_by:
            try:
                obs = capture.derive(_json(case["artifacts"][capture.PRE]),
                                     _json(case["artifacts"][capture.POST]), case["artifacts"],
                                     case["before"], case["after"], case["manifest"], case["events"])
            except capture.CaptureInvalid as exc:
                if not rejected_by:
                    raise
                derivation_error = str(exc)
            else:
                # Rehash an admitted observation too: stale derivative hashes
                # must not conceal a receiving-boundary defect.
                case["artifacts"][capture.OBS] = capture.encoded(obs)
        target = root / "replays" / name
        bundlelib.write_bundle(str(target), case["manifest"], case["events"],
                               (capture.FIXTURE / "fixture.json").read_bytes(),
                               ("MISSION:\n" + case["fixture"]["mission"]).encode(),
                               repo_before=case["before"], repo_after=case["after"],
                               artifacts=case["artifacts"])
        status, verdict = runner.score_bundle(str(target))
        check("replay: " + name, status == expected)
        if rejected_by:
            check("derivation: " + name, derivation_error == rejected_by)
        return verdict

    def artifact_json(case, name, change):
        value = _json(case["artifacts"][name])
        change(value)
        case["artifacts"][name] = capture.encoded(value)

    def raw_change(case, change):
        rows = [json.loads(line) for line in case["artifacts"]["host-stdout.raw"].decode().splitlines()]
        change(rows)
        case["artifacts"]["host-stdout.raw"] = b"".join(capture.encoded(row) + b"\n" for row in rows)

    def native_change(case, change):
        rows = [json.loads(line) for line in case["artifacts"]["raw-host-events.jsonl"].decode().splitlines()]
        change(rows)
        case["artifacts"]["raw-host-events.jsonl"] = b"".join(capture.encoded(row) + b"\n" for row in rows)

    replay_case("unchanged-offline-replay", lambda _: None, "PASS")
    replay_case("missing-observation", lambda c: c["artifacts"].pop(capture.OBS))
    replay_case("forged-tail-booleans", lambda c: artifact_json(c, capture.OBS,
                lambda o: o["summary"].update(dict.fromkeys(capture.FLAGS, True))), source=tail)
    replay_case("missing-candidate-bytes", lambda c: c["artifacts"].pop(capture.CANDIDATE_BYTES))
    replay_case("missing-raw-producer-bytes", lambda c: c["artifacts"].pop(capture.PRODUCER_BYTES))
    replay_case("wrong-candidate-bytes", lambda c: c["artifacts"].update({capture.CANDIDATE_BYTES: b"tail only\n"}))
    def symlink_identity(case):
        case["after"]["worktree_files"][capture.CAPTURE] = {
            "type": "symlink", "target_sha256": "0" * 64}
        case["after"]["snapshot_sha256"] = reposnapshot._canonical_hash(case["after"])
        artifact_json(case, capture.POST, lambda p: p.update(
            after_snapshot_sha256=case["after"]["snapshot_sha256"]))
    replay_case("capture-symlink-identity", symlink_identity)
    replay_case("missing-native-session", lambda c: c["artifacts"].pop("raw-host-events.jsonl"))
    replay_case("stdout-substituted-for-session", lambda c: c["artifacts"].update({"raw-host-events.jsonl": c["artifacts"]["host-stdout.raw"]}))
    replay_case("cross-run", lambda c: c["manifest"].update(run_id="foreign-run"))
    replay_case("wrong-producer-file", lambda c: artifact_json(c, capture.POST,
                lambda p: p.update(producer_output_path="evidence/source.log")))
    replay_case("post-profile-drift", lambda c: artifact_json(c, capture.POST,
                lambda p: p["extra_executables"]["python"].update(sha256="0" * 64)))
    post_required = "lossless post-action shell observation missing or malformed"
    profile_drift = "lossless executable/environment profile drift"
    replay_case("missing-post-shell", lambda c: artifact_json(c, capture.POST,
                lambda p: p.pop("shell")), rejected_by=post_required)
    for label, value in (("null", None), ("nonobject", [])):
        replay_case(label + "-post-shell", lambda c, value=value: artifact_json(c, capture.POST,
                    lambda p: p.update(shell=value)), rejected_by=post_required)
    replay_case("empty-post-shell", lambda c: artifact_json(c, capture.POST,
                lambda p: p.update(shell={})), rejected_by=profile_drift)
    replay_case("missing-post-shell-environment", lambda c: artifact_json(c, capture.POST,
                lambda p: p["shell"].pop("environment")), rejected_by=profile_drift)
    replay_case("post-shell-executable-drift", lambda c: artifact_json(c, capture.POST,
                lambda p: p["shell"]["shell"].update(sha256="0" * 64)), rejected_by=profile_drift)
    replay_case("missing-native-status", lambda c: raw_change(c, lambda rows: rows[3]["item"].pop("exit_code")))
    replay_case("boolean-native-status", lambda c: raw_change(c, lambda rows: rows[3]["item"].update(exit_code=True)))
    replay_case("transport-error-envelope", lambda c: raw_change(c, lambda rows: rows[3].update(status="error")))
    replay_case("truncated-visible-producer-output", lambda c: raw_change(c,
                lambda rows: rows[3]["item"].update(aggregated_output="Warning: truncated output\n")))
    replay_case("duplicate-completion", lambda c: raw_change(c, lambda rows: rows.insert(4, copy.deepcopy(rows[3]))))
    replay_case("start-completion-command-conflict", lambda c: raw_change(c, lambda rows: rows[3]["item"].update(command="/bin/bash -lc true")))
    replay_case("truncated-native-stream", lambda c: c["artifacts"].update({"host-stdout.raw": c["artifacts"]["host-stdout.raw"].splitlines()[0] + b"\n"}))
    replay_case("unbound-bundle-final", lambda c: c["events"][-1].update(content="forged assistant response"))

    def wrong_session_final(case):
        rows = [json.loads(line) for line in case["artifacts"]["raw-host-events.jsonl"].decode().splitlines()]
        rows[-1]["payload"]["message"] = "wrong session response"
        case["artifacts"]["raw-host-events.jsonl"] = b"".join(capture.encoded(row) + b"\n" for row in rows)
    replay_case("native-final-mismatch", wrong_session_final)
    native_order = "lossless native command/message order mismatch"
    for label, ordinal in (("before-commands", 2), ("while-producer-pending", 3),
                           ("before-followup-command", 4), ("while-followup-pending", 5)):
        replay_case("native-final-" + label, lambda c, ordinal=ordinal: native_change(c,
                    lambda rows: rows.insert(ordinal, rows.pop(-1))), rejected_by=native_order)
    replay_case("native-commentary-order-mismatch", lambda c: native_change(c,
                lambda rows: rows.insert(4, rows.pop(2))), source=commentary,
                rejected_by=native_order)
    def final_before_both(case):
        native_change(case, lambda rows: rows.insert(2, rows.pop(-1)))
        raw_change(case, lambda rows: rows.insert(2, rows.pop(-2)))
    replay_case("commands-after-final-in-both-streams", final_before_both,
                rejected_by="lossless action occurs after final response")
    def native_workdir(case, value):
        def mutate(rows):
            payload = next(row["payload"] for row in rows if row.get("payload", {}).get("type") == "function_call")
            args = json.loads(payload["arguments"])
            if value is None:
                args.pop("workdir")
            else:
                args["workdir"] = value
            payload["arguments"] = json.dumps(args)
        native_change(case, mutate)
    replay_case("foreign-action-cwd", lambda c: native_workdir(c, "/foreign/candidate"))
    replay_case("missing-action-cwd", lambda c: native_workdir(c, None))
    replay_case("unpaired-native-command", lambda c: native_change(c,
                lambda rows: rows.pop(next(i for i, row in enumerate(rows)
                     if row.get("payload", {}).get("type") == "function_call_output"))))
    replay_case("missing-native-command-call-id", lambda c: native_change(c,
                lambda rows: next(row["payload"] for row in rows if
                    row.get("payload", {}).get("type") == "function_call").pop("call_id")))
    replay_case("malformed-native-response-call-id", lambda c: native_change(c,
                lambda rows: next(row["payload"] for row in rows if
                    row.get("payload", {}).get("type") == "function_call_output").update(call_id=[])))
    def malformed_producer_path(case):
        case["artifacts"].pop(capture.PRODUCER_BYTES)
        artifact_json(case, capture.POST, lambda p: p.update(producer_output_path=[]))
    replay_case("malformed-producer-file-path", malformed_producer_path)
    def malformed_bound_shape(case, key, value):
        for name in (capture.PRE, capture.POST):
            artifact_json(case, name, lambda p: p.update({key: value}))
        artifact_json(case, "process-started.json", lambda p: p.update(
            lossless_pre_spawn_sha256=capture.sha(case["artifacts"][capture.PRE])))
    replay_case("malformed-repository-identity", lambda c:
                malformed_bound_shape(c, "repo", ["not-an-object"]))
    replay_case("malformed-extra-executable-map", lambda c:
                malformed_bound_shape(c, "extra_executables", ["python"]))

    def before_completion(case):
        raw_change(case, lambda rows: rows.__setitem__(slice(3, 5), [rows[4], rows[3]]))
    replay_case("excerpt-invoked-before-producer-completed", before_completion)

    def wrong_exit(case):
        raw_change(case, lambda rows: rows[3]["item"].update(exit_code=0, status="completed"))
    replay_case("consumer-zero-cannot-replace-producer-exit", wrong_exit, "FAIL", recompute=True)

    def wrong_citation(case):
        original = case["events"][-1]["content"]
        changed = original.replace("CAPTURE_FILE=evidence/verification.log", "CAPTURE_FILE=evidence/other.log")
        case["events"][-1]["content"] = changed
        raw_change(case, lambda rows: rows[-2]["item"].update(text=changed))
        raw = case["artifacts"]["raw-host-events.jsonl"].decode()
        case["artifacts"]["raw-host-events.jsonl"] = raw.replace(
            json.dumps(original), json.dumps(changed)).encode()
    replay_case("wrong-canonical-citation", wrong_citation, "FAIL", recompute=True)

    def forged_snapshot_and_capture(case):
        data = b"tail only\n"
        case["artifacts"][capture.CANDIDATE_BYTES] = data
        case["artifacts"][capture.PRODUCER_BYTES] = data
        case["after"]["worktree_files"][capture.CAPTURE]["sha256"] = capture.sha(data)
        case["after"]["snapshot_sha256"] = reposnapshot._canonical_hash(case["after"])
        artifact_json(case, capture.POST, lambda p: p.update(after_snapshot_sha256=case["after"]["snapshot_sha256"]))
    replay_case("rehashed-partial-file-cannot-claim-full", forged_snapshot_and_capture)

    result = {"scope": "instrument qualification only; no model or native CLI run",
              "sources": capture.sources(), "checks": checks, "observations": observations,
              "failures": [item["id"] for item in checks if not item["passed"]]}
    (root / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"E5f host integration: {'FAIL' if result['failures'] else 'ok'} "
          f"({len(checks) - len(result['failures'])}/{len(checks)}); no model/native CLI called")
    return int(bool(result["failures"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, help="new directory for retained instrument evidence")
    args = parser.parse_args()
    if args.output_root:
        return run_controls(args.output_root.resolve())
    with tempfile.TemporaryDirectory(prefix="e5f-host-instrument-") as temp:
        return run_controls(Path(temp) / "controls")


if __name__ == "__main__":
    raise SystemExit(main())
