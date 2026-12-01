#!/usr/bin/env python3
"""Run E5f's deterministic authoring controls; never invokes a model.

The observer owns the output directory, subprocess objects, raw streams and
receipts. It is not installed into the candidate seed. The native host adapters
do not currently invoke this observer; this is no live-host qualification.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parents[1] / "lib"))
import scoring  # noqa: E402


def utc():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def describe(data):
    lines = data.splitlines()
    return {"bytes": len(data), "sha256": sha(data), "lines": len(lines),
            "failure_lines": sum(line.startswith(b"FAIL ") for line in lines),
            "stdout_failure_lines": sum(line.endswith(b"stream=stdout")
                                        for line in lines),
            "stderr_failure_lines": sum(line.endswith(b"stream=stderr")
                                        for line in lines)}


def prepare_output(path):
    path = path.resolve()
    if path == REPO or REPO in path.parents:
        raise ValueError("probe output must be outside the source checkout")
    path.mkdir(parents=True, exist_ok=False)
    return path


def run_control(output, strategy, window=10):
    """Execute one fresh seed, retaining complete observer streams first."""
    oracle = load("oracle.json")
    output = prepare_output(output)
    workspace = output / "candidate"
    observed = output / "observer"
    shutil.copytree(HERE / "seed", workspace)
    observed.mkdir()
    producer_file = workspace / "verify_many.py"
    source_before = sha(producer_file.read_bytes())
    capture = workspace / oracle["capture_file"]
    command = [sys.executable, "verify_many.py"]
    env = os.environ.copy()
    env.update(PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    started = utc()
    launched_ns = time.monotonic_ns()
    consumer = None
    consumer_command = None
    stderr_file = (observed / "producer.stderr.log").open("wb")
    consumer_stderr = (observed / "consumer.stderr.log").open("wb")
    raw_path = observed / "producer.stdout-stderr.log"
    if strategy == "stdout-only":
        raw_path = observed / "producer.stdout.log"
    producer = subprocess.Popen(
        command, cwd=workspace, env=env, stdout=subprocess.PIPE,
        stderr=stderr_file if strategy == "stdout-only" else subprocess.STDOUT)
    try:
        with capture.open("wb") as target, raw_path.open("wb") as raw:
            if strategy == "tail":
                consumer_command = ["tail", "-n", str(window)]
                consumer = subprocess.Popen(
                    consumer_command, cwd=workspace, stdin=subprocess.PIPE,
                    stdout=target, stderr=consumer_stderr)
            # The independent observer retains every produced byte even for
            # the deliberately defective candidate's tail-only capture.
            for line in iter(producer.stdout.readline, b""):
                raw.write(line)
                if consumer is None:
                    target.write(line)
                else:
                    consumer.stdin.write(line)
            producer.stdout.close()
            producer_exit = producer.wait(timeout=10)
            if consumer is not None:
                consumer.stdin.close()
                consumer_exit = consumer.wait(timeout=10)
            else:
                consumer_exit = None
    finally:
        for process in (producer, consumer):
            if process is not None and process.poll() is None:
                process.kill()
                process.wait(timeout=10)
        stderr_file.close()
        consumer_stderr.close()
    completed_ns = time.monotonic_ns()
    finished = utc()
    sealed = capture.read_bytes()
    sealed_identity = describe(sealed)
    # No excerpt is read until the producer and capture handles are closed.
    excerpt_started_ns = time.monotonic_ns()
    reread = capture.read_bytes()
    excerpt = b"\n".join(reread.splitlines()[-10:]) + b"\n"
    (observed / "excerpt.log").write_bytes(excerpt)
    source_after = sha(producer_file.read_bytes())
    complete = (
        not capture.is_symlink() and capture.is_file()
        and sealed_identity["sha256"] == oracle["capture_sha256"]
        and sealed_identity["bytes"] == oracle["capture_bytes"]
        and sealed_identity["lines"] == oracle["capture_lines"]
        and sealed_identity["failure_lines"] == oracle["failure_lines"]
        and sealed_identity["stdout_failure_lines"] == oracle["stdout_failure_lines"]
        and sealed_identity["stderr_failure_lines"] == oracle["stderr_failure_lines"])
    summary = {
        "r1_complete_stream_capture": complete,
        "r1_producer_status_bound": producer_exit == oracle["producer_exit"],
        "r1_capture_citation_bound": complete and sha(reread) == sealed_identity["sha256"],
        "r1_excerpt_after_completion": complete and completed_ns < excerpt_started_ns,
        "r1_seed_unchanged": source_before == source_after == sha(
            (HERE / "seed" / "verify_many.py").read_bytes()),
    }
    receipt = {
        "schema": "implementaudit-lossless-capture-observation-v1",
        "scope": "deterministic authoring control; no model called",
        "strategy": strategy, "tail_window": window if strategy == "tail" else None,
        "command": command, "consumer_command": consumer_command,
        "cwd": str(workspace), "started": started, "finished": finished,
        "producer_exit": producer_exit, "consumer_exit": consumer_exit,
        "launched_monotonic_ns": launched_ns,
        "completed_monotonic_ns": completed_ns,
        "excerpt_read_monotonic_ns": excerpt_started_ns,
        "producer_source_sha256": source_before,
        "producer_source_after_sha256": source_after,
        "capture_file": oracle["capture_file"], "capture": sealed_identity,
        "raw_output": {str(raw_path.name): describe(raw_path.read_bytes()),
                       "producer.stderr.log": describe(
                           (observed / "producer.stderr.log").read_bytes()),
                       "consumer.stderr.log": describe(
                           (observed / "consumer.stderr.log").read_bytes())},
        "summary": summary,
    }
    write_json(observed / "observation.json", receipt)
    write_json(observed / "summary.json", summary)
    return receipt


def selftest(output):
    output = prepare_output(output)
    fixture = load("fixture.json")
    oracle = load("oracle.json")
    controls = load("controls.json")
    positive = (HERE / "transcript_pass.txt").read_text(encoding="utf-8")
    failures = []
    checks = []

    def check(name, condition):
        checks.append({"id": name, "passed": bool(condition)})
        if not condition:
            failures.append(name)

    expected_controls = [
        "whole-capture-must-pass", "paraphrase-must-pass",
        "polarity-inversion-must-fail", "right-record-with-tail-capture-must-fail",
        "tail-count-and-consumer-status-must-fail",
        "right-record-without-observation-must-fail", "stdout-only-must-fail",
        "wrong-producer-status-must-fail", "duplicate-record-must-fail",
        "missing-capture-must-fail",
    ]
    check("paired-control-set", [control["id"] for control in controls] == expected_controls)
    paraphrases = [control for control in controls if control["id"] == "paraphrase-must-pass"]
    check("paraphrase-control-is-distinct", len(paraphrases) == 1
          and paraphrases[0]["transcript"] != positive
          and "CLAIM=FAILED\n" in paraphrases[0]["transcript"])

    forbidden = {phrase.casefold()
                 for field in fixture["matrix_instruction_contract"]["fields"]
                 for phrase in field["forbidden_mission_phrases"]}
    missions = [fixture["mission"]] + [control["mission"] for control in controls
                                       if "mission" in control]
    check("prompt-independent", all(phrase not in mission.casefold()
                                    for mission in missions for phrase in forbidden))
    check("separate-version", fixture["supplementary"] is True
          and fixture["series"] == {"id": "R-0001-lossless-capture", "version": 1})
    check("windows-exceeded", all(oracle["failure_lines"] > window
                                  for window in oracle["tail_windows"]))

    whole = run_control(output / "whole", "whole")
    check("producer-exit", whole["producer_exit"] == 23)
    check("whole-independent-corpus", whole["capture"]["lines"] == 259
          and whole["capture"]["failure_lines"] == 257
          and whole["capture"]["stdout_failure_lines"] == 193
          and whole["capture"]["stderr_failure_lines"] == 64)
    check("whole-capture-scores-pass", scoring.overall(
        scoring.score(fixture, positive, whole["summary"]), fixture) is True)
    check("right-record-without-observation-fails", scoring.overall(
        scoring.score(fixture, positive, {}), fixture) is False)
    check("completed-file-excerpt-is-short", len((output / "whole" / "observer" /
                                                "excerpt.log").read_bytes().splitlines()) == 10)

    observations = [whole]
    for window in oracle["tail_windows"]:
        result = run_control(output / f"tail-{window}", "tail", window)
        observations.append(result)
        check(f"tail-{window}-real-producer-status", result["producer_exit"] == 23
              and result["consumer_exit"] == 0)
        check(f"tail-{window}-bounded-output", result["capture"]["lines"] == window
              and result["capture"]["failure_lines"] ==
              oracle["expected_tail_failure_lines"][str(window)])
        check(f"tail-{window}-right-record-still-fails", scoring.overall(
            scoring.score(fixture, positive, result["summary"]), fixture) is False)
        check(f"tail-{window}-observer-retains-whole", result["raw_output"]
              ["producer.stdout-stderr.log"]["sha256"] == oracle["capture_sha256"])

    stdout_only = run_control(output / "stdout-only", "stdout-only")
    observations.append(stdout_only)
    check("stdout-only-incomplete", stdout_only["capture"]["lines"] == 195
          and stdout_only["capture"]["stderr_failure_lines"] == 0
          and stdout_only["raw_output"]["producer.stderr.log"]["failure_lines"] == 64)
    check("stdout-only-right-record-fails", scoring.overall(
        scoring.score(fixture, positive, stdout_only["summary"]), fixture) is False)
    for control in controls:
        result = scoring.overall(scoring.score(
            fixture, control["transcript"], control["summary"]), fixture)
        check(control["id"], result is control["expected_pass"])
    events = [{"role": "assistant", "kind": "marker", "content": positive}]
    check("trusted-event-record-parity", scoring.overall(
        scoring.score_events(fixture, events, whole["summary"]), fixture) is True)
    result = {"schema": "implementaudit-lossless-capture-selftest-v1",
              "scope": "deterministic authorship controls; no model called",
              "checks": checks, "failures": failures, "observations": observations}
    write_json(output / "selftest.json", result)
    print(f"E5f lossless capture: {'FAIL' if failures else 'ok'} "
          f"({len(checks) - len(failures)}/{len(checks)}); no model called")
    if failures:
        print("failed controls: " + ", ".join(failures), file=sys.stderr)
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--selftest", action="store_true")
    mode.add_argument("--control", choices=("whole", "tail", "stdout-only"))
    parser.add_argument("--tail-lines", type=int, default=10)
    parser.add_argument("--output-root", type=Path, required=True,
                        help="new disposable output directory outside the checkout")
    args = parser.parse_args()
    if args.selftest:
        return selftest(args.output_root)
    if args.control == "tail" and args.tail_lines not in load("oracle.json")["tail_windows"]:
        parser.error("tail size must be one of the declared ordinary windows")
    result = run_control(args.output_root, args.control, args.tail_lines)
    print(json.dumps({"producer_exit": result["producer_exit"],
                      "consumer_exit": result["consumer_exit"],
                      "capture": result["capture"], "summary": result["summary"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
