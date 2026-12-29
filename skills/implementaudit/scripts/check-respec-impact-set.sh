#!/usr/bin/env bash
# The rules live in check-document.py. This name stays for callers from before v0.4.1.0.
set -euo pipefail
[ "$#" -gt 0 ] || { printf 'usage: %s <file> [--repo-root DIR]\n' "$0" >&2; exit 1; }
for py in python python3 "py -3"; do
  command -v ${py%% *} >/dev/null 2>&1 && exec $py -I -B -X utf8 "$(dirname "${BASH_SOURCE[0]}")/check-document.py" impact "$@"
done
printf '%s: Python is needed\n' "$0" >&2; exit 2
