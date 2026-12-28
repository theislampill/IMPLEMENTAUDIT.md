#!/usr/bin/env bash
# Both engine test files on this system, side by side. usage: tests/engine/both.sh SCRATCH
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; py="$(command -v python3 || command -v python)"; [ -n "${WINDIR:-}" ] && py=python
"$py" -X utf8 "$here/flow.py" "$1" > "$1/flow.txt" 2>&1 & a=$!
"$py" -X utf8 "$here/groups.py" "$1" > "$1/groups.txt" 2>&1 & b=$!
wait $a; x=$?; wait $b; y=$?
cat "$1/flow.txt" "$1/groups.txt"; exit $((x | y))
