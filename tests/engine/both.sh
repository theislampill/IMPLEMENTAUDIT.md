#!/usr/bin/env bash
# All engine test files on this system, side by side. usage: tests/engine/both.sh SCRATCH
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; py="$(command -v python3 || command -v python)"; [ -n "${WINDIR:-}" ] && py=python
"$py" -X utf8 "$here/flow.py" "$1" > "$1/flow.txt" 2>&1 & a=$!
"$py" -X utf8 "$here/groups.py" "$1" > "$1/groups.txt" 2>&1 & b=$!
"$py" -X utf8 "$here/old_cases.py" "$1" > "$1/old.txt" 2>&1 & c=$!
"$py" -X utf8 "$here/attacks.py" "$1" > "$1/attacks.txt" 2>&1 & d=$!
"$py" -X utf8 "$here/more_cases.py" "$1" > "$1/more.txt" 2>&1 & e=$!
wait $a; x=$?; wait $b; y=$?; wait $c; z=$?; wait $d; w=$?; wait $e; v=$?
cat "$1/flow.txt" "$1/groups.txt" "$1/old.txt" "$1/attacks.txt" "$1/more.txt"; exit $((x | y | z | w | v))
