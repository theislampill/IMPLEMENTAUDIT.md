"""Relations the command-row grammar must keep, checked in memory.

Runs no declared command and reads no evidence. Each relation compares the
grammar with itself on related rows or states a class of rows it must refuse
or admit. The shell variable names are an independent copy of the manual's
list, so a name cannot leave the grammar unnoticed.
usage: record-syntax-properties.py [generator.py]
"""
import itertools, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "scripts/record-syntax.py"
module = {"__name__": "record_syntax", "__file__": str(source)}
exec(compile(source.read_text(encoding="utf-8"), str(source), "exec"), module)
space = {"re": re, "os": os, "Path": Path, "sys": sys}
for part in ("declarations", "tables", "actions", "phase_fields", "command_rows", "claims"):
    exec(compile(module[part], part, "exec"), space)


class Refused(Exception):
    pass


def refuse(message):
    raise Refused(message)


def read(row):
    """Return (admitted, detail). Detail is the reading or the refusal."""
    try:
        d = space["Declaration"](row, refuse)
        if d.fields.get("coverage", "").casefold() == "full":
            d.whole(refuse)
        return True, (d.command.strip(), tuple(sorted(d.fields.items())), d.capture)
    except Refused as error:
        return False, re.sub(r": .*", "", str(error), flags=re.S)


EM = " — "
OUT = " > evidence/build.log 2>&1"
FIELDS = ["property: structural", "scope: app", "coverage: full", "capture: evidence/build.log", "expected: exit 0"]
FULL = EM + "; ".join(FIELDS)
PRE = "set -o pipefail; check 2>&1 | tee evidence/build.log | "
failures = []


def expect(condition, relation, row):
    if not condition:
        failures.append(relation + ": " + row)


# 1. Field order is not meaning. Every order of the same fields reads the same.
for payload in ("evidence/build.log", '"evidence/a; scope: b"', "'evidence/owner's — scope: b'", "\x60evidence/a - claim: b\x60"):
    fields = [f if not f.startswith("capture:") else "capture: " + payload for f in FIELDS]
    target = payload.strip("\"'\x60") if payload != "evidence/build.log" else payload
    command = "check > " + ('"' + target + '"' if " " in target else target) + " 2>&1"
    base = read(command + EM + "; ".join(fields))
    expect(base[0] and base[1][2] == target, "quoted capture is read whole", command + EM + "; ".join(fields))
    for order in itertools.permutations(fields):
        row = command + EM + "; ".join(order)
        expect(read(row) == base, "field order changed the reading", row)
    # An earlier ASCII or semicolon separator reads the same fields: text
    # inside the quoted value never becomes the boundary.
    for lead in (" - ", "; "):
        row = command + lead + "; ".join(fields)
        expect(read(row) == base, "the separator changed the reading", row)

# 2. Nothing but blanks may follow a closing capture quote. No remainder is absorbed.
REMAINDERS = [" extra", " && git push origin main", EM + "property: structural", " - scope: other", "x", '"', "'", "\x60",
              " and 'evidence/other.log'", EM + 'claim: "ok"']
AMBIGUOUS = "ambiguous command metadata boundary"
for quote, remainder, covered in itertools.product("\"'\x60", REMAINDERS, (True, False)):
    for position in range(len(FIELDS) - (not covered)):
        # Without a coverage field no later check can refuse the row by accident.
        fields = [f for f in FIELDS if not f.startswith(("capture:", "coverage:") if not covered else "capture:")]
        fields.insert(position, "capture: " + quote + "evidence/build.log" + quote + remainder)
        if remainder == "x" and quote == "'":
            continue
        row = "check" + OUT + EM + "; ".join(fields)
        expect(read(row) == (False, AMBIGUOUS), "text after a closing capture quote was absorbed", row)
for quote, covered in itertools.product("\"'\x60", (True, False)):
    row = "check" + OUT + EM + "; ".join(f if not f.startswith("capture:") else "capture: " + quote + "evidence/build.log"
                                         for f in FIELDS if covered or not f.startswith("coverage:"))
    expect(read(row) == (False, AMBIGUOUS), "an unclosed capture quote was read", row)

# 3. A field never changes the command, and the command never changes a field.
for extra in ("", " --label 'note - property: fake'", ' "a; capture: b"', " -- x"):
    row = "check" + extra + OUT + FULL
    admitted, detail = read(row)
    expect(admitted and detail[0] == "check" + extra + OUT and detail[1] == read("check" + OUT + FULL)[1][1],
           "command text changed the fields", row)

# 4. A later separator cannot replace an earlier contract.
for tag in ("property: structural", "coverage: full", "capture: evidence/build.log", "expected: exit 0"):
    for lead in (" - ", "; "):
        row = "check" + OUT + lead + tag + FULL
        expect(not read(row)[0], "a superseded contract was replaced", row)

# 5. A display is closed. Unknown programs, launchers and code forms are refused, with or without a wrapper.
WRAPPERS = ["", "env ", "env -i ", "env A=1 ", "sudo ", "sudo -n ", "sudo A=1 -n ", "command ", "time -p ", "/usr/bin/env -- "]
REFUSED = ["stdbuf -oL cat", "nice cat", "ionice cat", "setsid cat", "busybox cat", "doas cat", "flock x cat", "xargs cat", "timeout 5 cat",
           "nohup cat", "exec cat", "eval cat", "builtin cat", "coproc cat", "source x", ". x", "sh -c cat", "bash -c cat", "sh", "bash -s",
           "python3", "python3 -", "python3 -c pass", "python3 -m json.tool", "python3 /dev/stdin", "python3 /proc/self/fd/0",
           "python3 ../x.py", "python3 eval", "node -e 1", "node -p 1", "perl -e 1", "perl -ne print", "ruby -e 1", "php -r 1",
           "deno eval 1", "deno repl", "deno run -", "bun x y", "bun eval 1", "Rscript -e 1", "R -e 1", "expect -c x", "fish -c cat",
           "tsx -e 1", "ts-node -e 1", "pythonw -c 1", "awk 1", "awk '{print}'", "awk -f /dev/stdin", "awk -e 1 -f a.awk", "sed p",
           "sed -n p", "sed -e p", "sed -f /dev/stdin", "sed -i -f a.sed",
           "awk -f a.awk -f b.awk", "sed -f a.sed -f b.sed", "deno eval tools/show.ts", "bun x tools/show.ts", "deno test tools/show.ts", "jq .", "sort", "sort -o x", "uniq a b", "dd of=x", "sponge x",
           "tee x", "less", "more", "vi -", "./filter.sh", "scripts/filter", "cmd /c type", "pwsh -c cat", "powershell -Command cat"]
ADMITTED = ["cat", "cat -n", "head -5", "tail -n 3", "grep -c ok", "egrep a", "fgrep a", "cut -c1-80", "fold -w 80", "nl", "rev", "tac",
            "tr a b", "wc -l", "python3 scripts/filter.py", "python3 -B -I scripts/filter.py --strict", "py -3 filter.py",
            "perl scripts/filter.pl", "node tools/show.js", "sh scripts/filter.sh", "bash -eu scripts/filter.sh", "deno run tools/show.ts",
            "awk -f scripts/c.awk", "awk -F, -v n=1 -f scripts/c.awk", "sed -n -f scripts/t.sed", "sed --file=scripts/t.sed"]
for wrapper in WRAPPERS:
    for stage in REFUSED:
        row = PRE + wrapper + stage + FULL
        expect(not read(row)[0], "a display outside the closed set was admitted", row)
    for stage in ADMITTED:
        row = PRE + wrapper + stage + FULL
        expect(read(row)[0], "a supported display was refused", row)

# 6. A wrapper never resolves an option as the program.
for prefix in ("sudo A=1 -n", "sudo -n A=1 -E", "env -i", "env -u X", "env A=1", "env - A=1", "command", "command -p", "time -p"):
    row = prefix + " check" + OUT + FULL
    expect(read(row)[0], "a resolved wrapper was refused", row)
    d = space["Declaration"](row, refuse)
    expect(d.stages[0].tool == "check", "a wrapper resolved the wrong program", row)
for prefix in ("env A=1 -i", "env - -i", "env -0", "sudo -- -n", "command -- -p", "env -x", "sudo -Z"):
    row = prefix + " check" + OUT + FULL
    d = space["Declaration"](row, refuse)
    expect(d.stages[0].tool is None, "an option was resolved as the program", row)

# 7. A saved status needs an ordinary scalar, in every expansion form.
special = """BASH BASHOPTS BASHPID BASH_ALIASES BASH_ARGC BASH_ARGV BASH_ARGV0 BASH_CMDS BASH_COMMAND BASH_COMPAT BASH_ENV
BASH_EXECUTION_STRING BASH_LINENO BASH_LOADABLES_PATH BASH_REMATCH BASH_SOURCE BASH_SUBSHELL BASH_VERSINFO BASH_VERSION
BASH_XTRACEFD CDPATH CHILD_MAX COLUMNS COMPREPLY COMP_CWORD COMP_KEY COMP_LINE COMP_POINT COMP_TYPE COMP_WORDBREAKS COMP_WORDS
COPROC DIRSTACK EMACS ENV EPOCHREALTIME EPOCHSECONDS EUID EXECIGNORE FCEDIT FIGNORE FUNCNAME FUNCNEST GLOBIGNORE GROUPS HISTCMD
HISTCONTROL HISTFILE HISTFILESIZE HISTIGNORE HISTSIZE HISTTIMEFORMAT HOME HOSTFILE HOSTNAME HOSTTYPE IGNOREEOF INPUTRC
INSIDE_EMACS LANG LC_ALL LC_COLLATE LC_CTYPE LC_MESSAGES LC_NUMERIC LC_TIME LINENO LINES MACHTYPE MAIL MAILCHECK MAILPATH
MAPFILE OLDPWD OPTARG OPTERR OPTIND OSTYPE PATH PIPESTATUS POSIXLY_CORRECT PPID PROMPT_COMMAND PROMPT_DIRTRIM PS0 PS1 PS2 PS3
PS4 PWD RANDOM READLINE_ARGUMENT READLINE_LINE READLINE_MARK READLINE_POINT REPLY SECONDS SHELL SHELLOPTS SHLVL SRANDOM
TIMEFORMAT TMOUT TMPDIR UID _ auto_resume histchars LC_IDENTIFICATION LC_X""".split()
for name in special + ["rc", "status", "EXIT_CODE", "code1", "_rc"]:
    ordinary = name in ("rc", "status", "EXIT_CODE", "code1", "_rc")
    for form in ("$" + name, "${" + name + "}", '"$' + name + '"', '"${' + name + '}"'):
        row = "check 2>&1 | tee evidence/build.log; " + name + "=${PIPESTATUS[0]}; exit " + form + FULL
        expect(read(row)[0] == ordinary, "a status carrier was misjudged", row)

if failures:
    for line in failures[:40]:
        sys.stderr.write(line.encode("ascii", "backslashreplace").decode() + "\n")
    raise SystemExit("record-syntax-properties: %d relation failures" % len(failures))
print("record-syntax-properties: ok")
