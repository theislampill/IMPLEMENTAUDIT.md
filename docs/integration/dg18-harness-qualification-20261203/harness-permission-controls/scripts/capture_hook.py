#!/usr/bin/env python3
"""Capture only test-session hook data in the task-owned sandbox."""
import datetime
import json
import os
from pathlib import Path
import sys

case = sys.argv[1]
payload = json.load(sys.stdin)
record = {"case": case, "received_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "namespace_pid": os.getpid(), "parent_namespace_pid": os.getppid(), "payload": payload}
with (Path("/lab/outputs") / (case + ".hooks.jsonl")).open("a") as file:
    file.write(json.dumps(record, sort_keys=True) + "\n")
