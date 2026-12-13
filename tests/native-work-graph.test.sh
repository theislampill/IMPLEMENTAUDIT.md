#!/usr/bin/env bash
set -euo pipefail
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"
export PYTHONDONTWRITEBYTECODE=1
if command -v python >/dev/null 2>&1; then py_cmd=(python)
elif command -v python3 >/dev/null 2>&1; then py_cmd=(python3)
else py_cmd=(py -3); fi
"${py_cmd[@]}" tests/process-observation-cases.py
"${py_cmd[@]}" tests/r53-dag-cases.py
"${py_cmd[@]}" tests/r53-amendment-discriminators.py
"${py_cmd[@]}" tests/native-work-graph-cases.py
"${py_cmd[@]}" tests/work-graph-pretool-cases.py
"${py_cmd[@]}" tests/work-graph-pretool-claude-cases.py
"${py_cmd[@]}" tests/work-graph-operation-cases.py
"${py_cmd[@]}" tests/work-graph-source-observation-cases.py
"${py_cmd[@]}" tests/work-graph-continuity-cases.py
"${py_cmd[@]}" tests/work-graph-original14-receiving-cases.py
"${py_cmd[@]}" tests/work-graph-composition-cases.py
"${py_cmd[@]}" tests/work-graph-completion-cases.py
"${py_cmd[@]}" tests/work-graph-pending-settlement-cases.py
"${py_cmd[@]}" tests/work-graph-process-delivery-cases.py
"${py_cmd[@]}" tests/work-graph-completion-transition-cases.py
"${py_cmd[@]}" tests/native-join-completion-cases.py
