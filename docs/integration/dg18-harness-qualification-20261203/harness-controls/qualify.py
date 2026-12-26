#!/usr/bin/env python3
"""Portable, bounded Claude 2.1.333 tool-registration and partial-stream controls.

No remote provider, credentials, inference, natural compaction, or authority.
Only task-owned files, an exact binary, a loopback fixture server, and bwrap.
"""
from __future__ import annotations
import argparse
import datetime
import hashlib
import http.server
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time

EXPECTED_SHA256 = "d8b4eb85b7df544a72d690779048ec5eff60c1475f00cdd4f73d0c473634967b"
CANARY = "dg18-registration-canary"
KIT = Path(__file__).resolve().parent

def digest(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()

def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")

def prepare(root):
    marker = root / ".dg18-harness-capability-root"
    try:
        root.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise SystemExit("Refusing an existing task root; select a new directory for this invocation")
    marker.write_text("Disposable non-inference capability lab; authority NONE\n")
    for name in ("outputs", "reports", "scripts", "config", "profiles", "etc", "work"):
        (root / name).mkdir(exist_ok=True)
    for name in ("native_supervisor.py", "capture_hook.py"):
        shutil.copyfile(KIT / name, root / "scripts" / name)
    shutil.copyfile(KIT / "agents.json", root / "config/agents.json")
    (root / "etc/passwd").write_text("root:x:0:0:Isolated capability lab:/lab/profiles:/bin/bash\n")
    (root / "etc/group").write_text("root:x:0:\n")
    (root / "etc/hosts").write_text("127.0.0.1 localhost\n::1 localhost\n")
    (root / "etc/nsswitch.conf").write_text("passwd: files\ngroup: files\nhosts: files\n")
    (root / "work/canary.txt").write_text("DG18_HARMLESS_REGISTRATION_CANARY\n")

class Provider(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    mode = "registration"
    root = None
    release = threading.Event()
    request_rows = []
    lock = threading.Lock()

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_error(404, "No remote or non-test resource exists")

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("content-length", "0")))
        body = json.loads(raw)
        tools = body.get("tools", [])
        tools_serialized = json.dumps(tools, sort_keys=True)
        record = {"case": self.mode, "received_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  "path": self.path, "peer": self.client_address[0], "model": body.get("model"),
                  "request_body_bytes": len(raw), "request_body_sha256": hashlib.sha256(raw).hexdigest(),
                  "tool_names": [t.get("name") for t in tools], "tools_schema_sha256": hashlib.sha256(tools_serialized.encode()).hexdigest(),
                  "canary_name_in_tools_schema": CANARY in tools_serialized, "forwards_requests": False,
                  "credential_classification": "INERT_TEST_ONLY"}
        with self.lock:
            self.request_rows.append(record)
            with (self.root / "outputs/provider-requests.jsonl").open("a") as file:
                file.write(json.dumps(record, sort_keys=True) + "\n")
        if self.path.split("?")[0] != "/v1/messages":
            data = json.dumps({"input_tokens": 150}).encode()
            self.send_response(200); self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data))); self.end_headers(); self.wfile.write(data)
            return
        usage = {"input_tokens": 101, "cache_creation_input_tokens": 21, "cache_read_input_tokens": 31, "output_tokens": 1}
        message = {"id": "msg_supplemental_" + self.mode, "type": "message", "role": "assistant",
                   "model": body.get("model"), "content": [], "stop_reason": None, "stop_sequence": None, "usage": usage}
        self.send_response(200)
        self.send_header("content-type", "text/event-stream"); self.send_header("cache-control", "no-cache")
        self.send_header("connection", "close"); self.end_headers()
        def emit(kind, value):
            self.wfile.write(("event: " + kind + "\ndata: " + json.dumps(value) + "\n\n").encode()); self.wfile.flush()
        try:
            emit("message_start", {"type": "message_start", "message": message})
            emit("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}})
            partial = "PARTIAL_CONSTRUCTED_STREAM_NO_TERMINAL" if self.mode == "stalled-stream" else "REGISTRATION_ONLY_CONSTRUCTED_RESPONSE"
            emit("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": partial}})
            if self.mode == "stalled-stream":
                # No message_delta/message_stop is sent. The supervisor owns its
                # independent deadline and signals only the actual native child.
                self.release.wait(timeout=15)
                return
            emit("content_block_stop", {"type": "content_block_stop", "index": 0})
            emit("message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                                   "usage": dict(usage, output_tokens=8)})
            emit("message_stop", {"type": "message_stop"})
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            self.close_connection = True

def launch(root, binary, case, port):
    profile = root / "profiles" / case
    for part in ("home", "config", "cache", "data", "state"):
        (profile / part).mkdir(parents=True, exist_ok=True)
    hook = "/usr/bin/python3 /lab/scripts/capture_hook.py " + case
    settings = {"hooks": {event: [{"hooks": [{"type": "command", "command": hook}]}]
                          for event in ("SessionStart", "SessionEnd", "Stop")}}
    write_json(root / "config" / (case + ".settings.json"), settings)
    args = ["/harness/claude", "-p", "Local capability control; return only the fixture marker, do not call any tool or agent.",
            "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--permission-prompts", "none",
            "--settings", "/lab/config/" + case + ".settings.json"]
    if case == "registration":
        args += ["--tools", "Read,Agent", "--agents", "/lab/config/agents.json", "--restricted"]
    else:
        args += ["--tools", ""]
    spec = {"case": case, "native_argv": args, "deadline_seconds": 20 if case == "registration" else 4,
            "grace_seconds": 5}
    write_json(root / "config" / (case + ".launch.json"), spec)
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": f"/lab/profiles/{case}/home",
           "CLAUDE_CONFIG_DIR": f"/lab/profiles/{case}/config", "XDG_CACHE_HOME": f"/lab/profiles/{case}/cache",
           "XDG_DATA_HOME": f"/lab/profiles/{case}/data", "XDG_STATE_HOME": f"/lab/profiles/{case}/state",
           "TMPDIR": "/tmp", "LANG": "C.UTF-8", "TERM": "xterm-256color", "SHELL": "/bin/bash",
           "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{port}", "ANTHROPIC_AUTH_TOKEN": "inert-loopback-test-only",
           "ANTHROPIC_MODEL": "claude-sonnet-4-6", "API_TIMEOUT_MS": "60000",
           "DISABLE_UPDATES": "1", "DISABLE_AUTOUPDATER": "1", "DISABLE_TELEMETRY": "1", "DISABLE_ERROR_REPORTING": "1",
           "DO_NOT_TRACK": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "ENABLE_CLAUDEAI_MCP_SERVERS": "false",
           "CLAUDE_CODE_AUTO_CONNECT_IDE": "false", "CLAUDE_CODE_DISABLE_FEEDBACK_SURVEY": "1",
           "CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION": "false", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    command = ["bwrap", "--unshare-user", "--unshare-pid", "--die-with-parent", "--new-session",
               "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
               "--symlink", "usr/bin", "/bin", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
               "--ro-bind", str(root / "etc"), "/etc", "--bind", str(root), "/lab",
               "--dir", "/harness", "--ro-bind", str(binary), "/harness/claude", "--chdir", "/lab/work",
               "/usr/bin/python3", "/lab/scripts/native_supervisor.py", "/lab/config/" + case + ".launch.json"]
    record = {"case": case, "command": command, "environment": env,
              "network_scope": "shared namespace; fixed loopback endpoint; no DNS/proxies/real credentials; no complete socket census"}
    p = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    record["wrapper_pid"] = p.pid
    try:
        out, err = p.communicate(timeout=spec["deadline_seconds"] + spec["grace_seconds"] + 8)
    except subprocess.TimeoutExpired:
        record["outer_wrapper_deadline_reached"] = True
        p.terminate()
        try: out, err = p.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            p.kill(); out, err = p.communicate(timeout=3)
    record.update(wrapper_returncode=p.returncode, wrapper_stdout=out.decode(errors="replace"), wrapper_stderr=err.decode(errors="replace"),
                  wrapper_waited=True)
    write_json(root / "outputs" / (case + ".wrapper.json"), record)
    sys.stdout.write(json.dumps({"case": case, "wrapper_returncode": p.returncode,
                                "wrapper_stdout": record["wrapper_stdout"]}) + "\n")
    sys.stdout.flush()
    return record

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-root", type=Path, required=True)
    parser.add_argument("--binary", type=Path, required=True)
    options = parser.parse_args()
    root, binary = options.task_root.resolve(), options.binary.resolve()
    if root == Path("/") or not binary.is_file():
        parser.error("A dedicated task root and existing official native executable are required")
    if digest(binary) != EXPECTED_SHA256:
        parser.error("Executable hash differs from the pinned official 2.1.333 linux-x64 binary")
    prepare(root)
    Provider.root = root
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Provider)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    listener = {"address": server.server_address, "owner_pid": os.getpid(), "forwards_requests": False,
                "classification": "CONSTRUCTED_PROVIDER", "os_network_confinement": False}
    write_json(root / "outputs/listener.json", listener)
    observations = {}
    try:
        for case in ("registration", "stalled-stream"):
            Provider.mode = case
            wrapper = launch(root, binary, case, server.server_port)
            native_path = root / "outputs" / (case + ".native.json")
            if wrapper["wrapper_returncode"] != 0 or not native_path.is_file():
                raise SystemExit("Current supervisor result unavailable for " + case + "; no capability summary issued")
            observations[case] = json.loads(native_path.read_text())
            if observations[case].get("case") != case:
                raise SystemExit("Current supervisor case identity differs; no capability summary issued")
    finally:
        Provider.release.set()
        server.shutdown(); server.server_close(); thread.join(timeout=2)
        probe = socket.socket(); probe.settimeout(.5)
        result = probe.connect_ex(server.server_address); probe.close()
        listener.update(listener_closed=True, thread_alive=thread.is_alive(), connect_ex_after_close=result,
                        received_requests=len(Provider.request_rows))
        write_json(root / "outputs/listener.json", listener)
    transcripts = []
    for file in sorted((root / "profiles").rglob("*.jsonl")):
        if "/projects/" not in str(file): continue
        rows = [json.loads(line) for line in file.read_text().splitlines()]
        transcripts.append({"path": str(file.relative_to(root)), "bytes": file.stat().st_size, "sha256": digest(file),
                            "row_types": [row.get("type") for row in rows],
                            "assistant_rows": sum(row.get("type") == "assistant" for row in rows),
                            "automatic_boundaries": sum(row.get("type") == "system" and row.get("subtype") == "compact_boundary" for row in rows)})
    write_json(root / "reports/transcripts.json", transcripts)
    summary = {"report_state": "PARTIAL", "authority_ceiling": "NONE", "binary_sha256": EXPECTED_SHA256,
               "classification": "REAL_HARNESS_CONTROLLED_PROVIDER", "fresh_authentic_native_observation": False,
               "registration": observations["registration"],
               "stalled_stream": observations["stalled-stream"],
               "listener": listener, "kit_files": [{"name": p.name, "sha256": digest(p)} for p in sorted(KIT.iterdir()) if p.is_file()]}
    write_json(root / "reports/summary.json", summary)
    sys.stdout.write(json.dumps({"report": str(root / "reports/summary.json"), "listener_closed": True,
                                "request_count": len(Provider.request_rows), "authority_ceiling": "NONE"}) + "\n")
    sys.stdout.flush()

if __name__ == "__main__":
    main()
