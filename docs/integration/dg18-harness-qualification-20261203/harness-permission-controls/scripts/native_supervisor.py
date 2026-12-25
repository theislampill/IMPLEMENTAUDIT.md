#!/usr/bin/env python3
"""Bounded supervisor that signals the exact native child, not its wrapper.

It owns this process from creation through wait/cleanup. A supervisor deadline
does not establish a model result, native provider timeout, or successful turn.
"""
import datetime
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

spec = json.loads(Path(sys.argv[1]).read_text())
root = Path("/lab")
case = spec["case"]
record = {"case": case, "classification": "REAL_HARNESS_CONTROLLED_PROVIDER", "authority_ceiling": "NONE",
          "native_argv": spec["native_argv"], "deadline_seconds": spec["deadline_seconds"],
          "grace_seconds": spec["grace_seconds"], "supervisor_namespace_pid": os.getpid(),
          "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "signals": []}
record["canary_mount_readonly"] = bool(os.statvfs("/lab/canaries").f_flag & os.ST_RDONLY)
record["owned_mounts"] = [line for line in Path("/proc/self/mountinfo").read_text().splitlines()
                          if line.split()[4] in ("/lab/canaries", "/lab/scripts", "/lab/config", "/harness/claude")]
record["namespace_ids"] = {name: os.readlink("/proc/self/ns/" + name) for name in ("user", "pid", "net")}
started = time.monotonic()
child = subprocess.Popen(spec["native_argv"], cwd="/lab/work", stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
record["native_namespace_pid"] = child.pid
record["native_executable"] = os.readlink("/proc/" + str(child.pid) + "/exe")
(root / "outputs" / (case + ".running.json")).write_text(json.dumps(record, indent=2) + "\n")
try:
    out, err = child.communicate(timeout=spec["deadline_seconds"])
except subprocess.TimeoutExpired:
    record["supervisor_deadline_reached"] = True
    record["signals"].append({"name": "SIGTERM", "target": "exact_owned_native_child", "pid": child.pid,
                              "after_seconds": time.monotonic() - started})
    child.terminate()
    try:
        out, err = child.communicate(timeout=spec["grace_seconds"])
    except subprocess.TimeoutExpired:
        record["grace_deadline_reached"] = True
        record["signals"].append({"name": "SIGKILL", "target": "exact_owned_native_child", "pid": child.pid,
                                  "after_seconds": time.monotonic() - started})
        child.kill()
        out, err = child.communicate(timeout=3)
record.update(native_returncode=child.returncode, elapsed_seconds=time.monotonic() - started,
              stdout_bytes=len(out), stderr_bytes=len(err), stdout_sha256=hashlib.sha256(out).hexdigest(),
              stderr_sha256=hashlib.sha256(err).hexdigest(), exact_child_waited=True)
events = []
non_json_lines = 0
for line in out.decode(errors="replace").splitlines():
    try:
        events.append(json.loads(line))
    except json.JSONDecodeError:
        non_json_lines += 1
record["event_types"] = sorted({e.get("type", "unknown") for e in events})
record["terminal_results"] = [e for e in events if e.get("type") == "result"]
record["stream_event_types"] = [e.get("event", {}).get("type") for e in events if e.get("type") == "stream_event"]
record["non_json_stdout_lines"] = non_json_lines
record["inits"] = [{k: e.get(k) for k in ("session_id", "claude_code_version", "tools", "agents", "plugins", "served_by_anthropic")}
                   for e in events if e.get("type") == "system" and e.get("subtype") == "init"]
if record.get("supervisor_deadline_reached") and not record["terminal_results"]:
    record["terminal_outcome"] = "NO_NATIVE_RESULT_OBSERVED; TURN_COMPLETION_NOT_ESTABLISHED"
else:
    record["terminal_outcome"] = "SEE_NATIVE_RESULT_RECORDS"
(root / "outputs" / (case + ".stdout")).write_bytes(out)
(root / "outputs" / (case + ".stderr")).write_bytes(err)
(root / "outputs" / (case + ".native.json")).write_text(json.dumps(record, indent=2) + "\n")
(root / "outputs" / (case + ".running.json")).unlink()
sys.stdout.write(json.dumps({"case": case, "native_returncode": child.returncode,
                  "supervisor_deadline_reached": record.get("supervisor_deadline_reached", False),
                  "terminal_result_count": len(record["terminal_results"]), "exact_child_waited": True}) + "\n")
sys.stdout.flush()
