"""Relations the command-row grammar must keep, checked in memory.

Runs no declared command and reads no evidence. Each relation compares the
grammar with itself on related rows or states a class of rows it must refuse
or admit. The input-side relations add one component at a time to an admitted
row, so a part of the input that no decision reads shows as an admission.
usage: record-syntax-properties.py [generator.py]
"""
import itertools, os, random, re, shlex, sys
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


# 1. Field order is not meaning for balanced-quote fields. Every order of those fields reads the same.
for payload in ("evidence/build.log", '"evidence/a; scope: b"', "'evidence/owner's — b'", "'evidence/owner's — scope: b'", "\x60evidence/a - claim: b\x60", "'evidence/a b'"):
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

# 2. A quoted capture is one file name and its text is data. It closes at
# its first matching quote, where an apostrophe inside a word is data too,
# and nothing but blanks may follow. It never hides a field: every field
# written outside it is read, whichever quote the writer meant as the close.
REMAINDERS = [" extra", " && git push origin main", EM + "property: structural", " - scope: other", '"', "'", "\x60",
              " and 'evidence/other.log'", EM + 'claim: "ok"', "s", "x && git push origin main"]
REMAINDERS += [c for c in "xX0_-./:=|&<>()$#@!~%^*+,?[]{}\\"]
AMBIGUOUS = "ambiguous command metadata boundary"
OTHERS = [f for f in FIELDS if not f.startswith("capture:")]
def outside(row, fields):
    # Every field written outside the capture keeps its own value.
    admitted, detail = read(row)
    return not admitted or all(dict(detail[1]).get(f.split(": ")[0]) == f.split(": ")[1] for f in fields)
for quote, remainder, covered in itertools.product("\"'\x60", REMAINDERS, (True, False)):
    others = [f for f in OTHERS if covered or not f.startswith("coverage:")]
    for position in range(len(others) + 1):
        # Without a coverage field no later check can refuse the row by accident.
        fields = list(others)
        fields.insert(position, "capture: " + quote + "evidence/build.log" + quote + remainder)
        for ending in ("", "; claim: owners" + quote, "; claim: it" + quote + "s", "; owners" + quote, "; note" + quote + "s"):
            row = "check" + OUT + EM + "; ".join(fields) + ending
            expect(outside(row, others), "a quoted capture hid a field", row)
            if "claim:" in ending or position < len(others) or not ending:
                # A field always follows the first quote here, so no reading may admit the row.
                expect(read(row) == (False, AMBIGUOUS), "text after a closing capture quote was absorbed", row)
for quote, covered in itertools.product("\"'\x60", (True, False)):
    row = "check" + OUT + EM + "; ".join(f if not f.startswith("capture:") else "capture: " + quote + "evidence/build.log"
                                         for f in FIELDS if covered or not f.startswith("coverage:"))
    expect(read(row) == (False, AMBIGUOUS), "an unclosed capture quote was read", row)
# Label text inside a balanced quote is data.
LABELS = sorted(space["COMMAND_METADATA_NAMES"])
for quote, name, lead, mark in itertools.product("\"'\x60", LABELS, ("; ", EM, " - ", " ", "/"), (":", "=", " :")):
    for spelled in {name, name.replace("_", " "), name.replace("_", "-"), name.upper()}:
        tags = "check > evidence/build.log 2>&1" + EM + "property: structural; scope: app; capture: "
        inner = "evidence/a" + lead + spelled + mark + " b"
        admitted, detail = read(tags + quote + inner + quote + "; expected: exit 0")
        expect(admitted and detail[2] == inner and dict(detail[1])["expected"] == "exit 0", "a balanced quoted capture was not data", inner)
        # Behind an inner apostrophe another reading could end the name
        # earlier. A separator and label there would be a field of its own.
        inner = "evidence/owner's" + lead + spelled + mark + " b"
        row = tags + "'" + inner + "'; expected: exit 0"
        admitted, detail = read(row)
        if lead == "; ":
            expect((admitted, detail) == (False, AMBIGUOUS), "a field stood behind an inner apostrophe", row)
        else:
            expect(admitted and detail[2] == inner and dict(detail[1])["expected"] == "exit 0", "label text behind an apostrophe was not data", row)
        admitted, detail = read(tags + '"' + inner + '"; expected: exit 0')
        expect(admitted and detail[2] == inner, "another quote did not carry the apostrophe", inner)
        # The stray quote may stand after the field as well as before it.
        row = tags + "'evidence/a" + lead + spelled + mark + " owner's b'; expected: exit 0"
        expect(read(row)[0] == (lead != "; "), "a field before an inner apostrophe was misjudged", row)
for inner in ("evidence/owner's;log", "evidence/it's a - b; c's", "evidence/o'k"):
    admitted, detail = read("check > evidence/build.log 2>&1" + EM + "property: structural; scope: app; capture: '" + inner + "'; expected: exit 0")
    expect(admitted and detail[2] == inner and dict(detail[1])["expected"] == "exit 0", "an apostrophe inside a word was not data", inner)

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

# After a legacy boundary a canonical separator is name text only inside a
# quoted capture name that holds nothing the command could run before it.
# A quote in an earlier value never hides one. Whether the text before a
# separator runs the added command is decided here by another lexer. It
# reads a closed substitution as a word and an open one as no command.
LEGACY = "check - property: structural; scope: app; expected: exit 0; "
PUSH = " && git push origin main"
def words(command):
    # None when the text is no complete command.
    command = re.sub("\x60[^\x60]*\x60", "x", command)
    if "\x60" in command:
        return None
    try:
        return list(shlex.shlex(command, posix=True, punctuation_chars=True))
    except ValueError:
        return None
def runs(command):
    return "&&" in (words(command) or ())
hidden = 0
for value, name, close in itertools.product(("claim: 'a", 'claim: "a', "claim: it's", "claim: a", 'claim: "a b"', "claim: \x60a", ""),
                                            ('"b\'', "'b\"", "'b's", '"b"', "'b'", "\x60b\x60", "'b", '"b', "\x60b", "'b c's d"),
                                            ('"', "'", "\x60", "", "s'")):
    row = LEGACY + (value + "; " if value else "") + "capture: " + name + PUSH + FULL + close
    if runs(row[:row.index(FULL)]):
        hidden += 1
        admitted, detail = read(row)
        expect(not admitted or PUSH.strip() in detail[0], "a separator hid a command", row)
expect(hidden >= 60, "the hidden command relation lost its rows", str(hidden))
# Outside a quote an escaped operator in a tail is refused, in the first value and after a closed quote.
for value in ("a\\$(reboot)", "a\\| sh", "a\\&\\& git push", "a\\> x", "a\\< x", '"; scope: "\\$(reboot)"', "'a' \\| sh"):
    expect(read("check - claim: " + value) == (False, AMBIGUOUS), "an escaped operator outside a quote was read as text", value)
# Inside a quote that the whole tail still holds, the same text is data.
expect(read('check - claim: ok; scope: "\\$(reboot)"')[0], "an escaped operator inside a quote was refused", 'scope: "\\$(reboot)"')
# A substitution that the whole tail leaves inside double quotes is live, whatever quote the field shows.
for tail, twin in (("property: structural; scope: app; expected: \"'$(reboot)'\"", "property: structural; scope: app; expected: \"'literal'\""),
                   ("property: structural; scope: app; claim: \"a; expected: '$(reboot)'\"", "property: structural; scope: app; expected: '$(reboot)'"),
                   ('capture: "evidence/$(reboot)"; expected: ok', 'capture: "evidence/build.log"; expected: ok')):
    expect(read("check" + EM + tail) == (False, AMBIGUOUS), "a substitution inside double quotes in a tail was read as text", tail)
    expect(read("check" + EM + twin)[0], "a tail with no live substitution was refused", twin)
# A redirect with no word records nothing, also where another redirect follows it.
for command, want in (("check > $OUT/log 2>&1", True), ("check > $OUT/log <<< foo", True), ("check > $OUT/log >", False),
                      ("check > $OUT/log > 2>&1", False), ("check > $OUT/log > >", False), ("check > $OUT/log 2> >&1", False)):
    role = space["Declaration"](command + EM + "capture: $OUT/log; expected: passes", refuse).historical()
    expect(role is want, "an incomplete redirect decided the recorder role", command)
# A capture name states a contract, so a live separator inside one never becomes the boundary.
for row in ("check - claim: \"row; capture: 'x\"" + PUSH + EM + "property: structural; scope: app; expected: all owners'",
            "check - claim: a; capture: 'b's" + PUSH + EM + "scope: z'",
            "check - scope: app; capture: 'x'evidence/build.log" + PUSH + EM + "scope: z'",
            "check - claim: ; scope: $(reboot); claim: owners'; capture: 's - scope: t" + PUSH + EM + "scope: z'"):
    expect(read(row) == (False, AMBIGUOUS), "a live separator replaced a capture name", row)
for text in (" $(reboot)", " $HOME", " > /etc/x", " | sh", "; reboot", " \x60reboot\x60", " & reboot", " (reboot)", " < x", " \\", " *"):
    row = LEGACY + "capture: 'b's" + text + EM + "scope: log'"
    refusal = "unresolved command quoting before evidence tags" if "\x60" in text else AMBIGUOUS
    expect(read(row) == (False, refusal), "a capture name ran text before its separator", row)
# The same separator is data wherever no reading can run it.
for row, name in ((LEGACY + "capture: 'evidence/owner's" + EM + "scope: log'", "evidence/owner's" + EM + "scope: log"),
                  (LEGACY + "capture: 'evidence/a b's c" + EM + "scope: log'", "evidence/a b's c" + EM + "scope: log"),
                  (LEGACY + "capture:'evidence/owner's" + EM + "scope: log'", "evidence/owner's" + EM + "scope: log"),
                  (LEGACY + 'capture: "evidence/a' + EM + 'scope: b"', "evidence/a" + EM + "scope: b"),
                  (LEGACY + "capture: \x60evidence/a" + EM + "scope: b\x60", "evidence/a" + EM + "scope: b"),
                  (LEGACY + "capture: 'evidence/a" + EM + "scope: owner's'", "evidence/a" + EM + "scope: owner's"),
                  (LEGACY + "claim: all owners' rows; capture: \"evidence/a" + EM + 'scope: b"', "evidence/a" + EM + "scope: b"),
                  (LEGACY + 'claim: issue #5 closed; capture: "evidence/a' + EM + 'scope: b"', "evidence/a" + EM + "scope: b"),
                  (LEGACY + "capture: 'evidence/b's #" + EM + "scope: log'", "evidence/b's #" + EM + "scope: log"),
                  (LEGACY + 'capture: "evidence/a' + EM + 'scope: b"; claim: \x60ok\x60 shown', "evidence/a" + EM + "scope: b"),
                  ('check > "evidence/owner\'s' + EM + 'scope: log" 2>&1 - property: structural; scope: app; coverage: full; capture: '
                   "'evidence/owner's" + EM + "scope: log'; expected: exit 0", "evidence/owner's" + EM + "scope: log")):
    admitted, detail = read(row)
    expect(admitted and detail[2] == name and detail[0].startswith("check") and " - " not in detail[0],
           "a separator inside a capture name was not data", row)
# The same relation over rows no one chose. The canonical boundary is the
# first separator that ends a complete command, and an admitted reading
# keeps every command before it. The sequence is fixed by its seed.
SEPARATOR = re.compile(r"\s+\u2014\s+(?=(?:" + space["COMMAND_METADATA_TAGS"] + r")\s*[:=])", re.I)
ATOMS = ["a", "b c", "it's", "owners'", "'", '"', "\x60", "'x'", '"y"', "\x60z\x60", '"a $x"', '"a\\""', '\\"', "\\'", "$x",
         PUSH.strip(), "|| git push", "| sh", EM + "scope: s", EM + "claim: c", " - scope: t",
         "; capture: ", "; claim: ", "; expected: ", "; coverage: full", "; scope: ", "capture: ", "evidence/build.log", "#", " ", " ", "'s", 's"',
         "$(reboot)", "\\"]
STARTS = ["check - property: structural; ", "check > evidence/build.log 2>&1 - property: structural; scope: app; ", "check - claim: ",
          "check - scope: ", "check; expected: exit 0; ", "check - scope: app; capture: ", "echo ok" + EM + "scope: "]
# Direct F-3 quote-parity inversion and quote-polarity smuggling controls.
for bad_f3 in (
    'echo ok > evidence/build.log 2>&1' + EM + 'property: structural; scope: "a $x" && git push "; coverage: full; capture: evidence/build.log; expected: exit 0',
    r'echo ok > evidence/build.log 2>&1' + EM + r'property: structural; scope: "a\"" && git push "; coverage: full; capture: evidence/build.log; expected: exit 0',
    r'echo ok > evidence/build.log 2>&1' + EM + r'property: structural; scope: \" && git push "; coverage: full; capture: evidence/build.log; expected: exit 0',
    'echo ok > "b' + EM + 'property: behavioral" 2>&1 - property: structural; scope: "a $x" && git push " ; coverage: full; capture: "b' + EM + 'property: behavioral"; expected: exit 0',
    r'echo ok > "b' + EM + r'property: behavioral" 2>&1 - property: structural; scope: "a\"" && git push " ; coverage: full; capture: "b' + EM + r'property: behavioral"; expected: exit 0',
    'echo ok - scope: "a $x" && git push " ; capture: "b' + EM + 'property: behavioral"; expected: exit 0',
    'make - scope: "x; capture: " deploy' + EM + 'property: behavioral"; expected: exit 0',
    "make - capture: 'a'b deploy" + EM + "property: behavioral'; expected: exit 0",
    r'echo ok' + EM + r'scope: \| sh',
):
    expect(read(bad_f3) == (False, AMBIGUOUS), "quote-role mismatch or metadata operator inversion was admitted", bad_f3)
chance, judged = random.Random(70), 0
for _ in range(60000):
    row = chance.choice(STARTS) + "".join(chance.choice(ATOMS) for _ in range(chance.randint(2, 9)))
    if not any(op in row for op in (PUSH.strip(), "|| git push", "| sh")):
        row += chance.choice(["", PUSH + EM + "scope: z" + chance.choice(["", "'", '"', "\x60"])])
    admitted, detail = read(row)
    if not admitted:
        continue
    for separator in SEPARATOR.finditer(row):
        before = words(row[:separator.start()])
        if before is not None:
            judged += 1
            cmd_words = words(detail[0]) or ()
            for op in ("&&", "||", "|"):
                expect(op not in before or op in cmd_words, "an admitted reading dropped a command", row)
            expect("&&" not in before or PUSH.strip() in detail[0], "an admitted reading dropped the pushed command", row)
            break
    for k, v in detail[1]:
        if k == "capture" and len(v) >= 2 and v[0] in "'\"\x60" and v[-1] == v[0]:
            continue
        if v not in space["_COMMAND_TAIL_TEMPLATE_ENUMS"].values() and any(op in v for op in ("&&", "||", "|")):
            vt = words(v)
            expect(vt is None or not any(op in vt for op in ("&&", "||", "|")), "unquoted operator survived metadata check", row)
expect(judged >= 900, "the drawn rows judged too few readings", str(judged))
# Outside a decided capture name it stays a candidate, so its tail must read as a command.
for row in (LEGACY + 'claim: "a' + EM + 'scope: b"; expected: owner\'s rows', LEGACY + "claim: all owners' rows" + EM + "scope: app"):
    expect(read(row) == (False, "unresolved command quoting before evidence tags"), "an unreadable tail was not named", row)

# 5. A display is closed. A listed filter or a runner with one fixed script
# file inside the tree is admitted, named plainly or from a system directory.
FILTERS = "cat cut egrep fgrep fold grep head nl rev tac tail tr wc".split()
expect(sorted(space["_FILTER"]) == FILTERS, "the filter set changed", repr(sorted(space["_FILTER"])))
ADMITTED = ["cat", "cat -n", "head -5", "tail -n 3", "grep -c ok", "egrep a", "fgrep a", "cut -c1-80", "fold -w 80", "nl", "rev", "tac",
            "tr a b", "wc -l", "grep $PATTERN", "cat notes.txt", "/usr/bin/tail -1", "/bin/cat",
            "python3 scripts/filter.py", "python3 -B -I scripts/filter.py --strict", "py -3 filter.py", "/usr/bin/python3.12 scripts/filter.py",
            "perl scripts/filter.pl", "node tools/show.js", "sh scripts/filter.sh", "bash -eu scripts/filter.sh", "deno run tools/show.ts",
            "awk -f scripts/c.awk", "awk -F, -f c.awk", "awk -v n=1 -f c.awk", "sed -f scripts/t.sed", "sed -n -f scripts/t.sed",
            "sed --file=scripts/t.sed", "gawk -f c.awk"]
REFUSED = ["stdbuf -oL cat", "nice cat", "ionice cat", "setsid cat", "busybox cat", "doas cat", "flock x cat", "xargs cat", "timeout 5 cat",
           "nohup cat", "exec cat", "eval cat", "builtin cat", "coproc cat", "source x", ". x", "sh -c cat", "bash -c cat", "sh", "bash -s",
           "python3", "python3 -", "python3 -c pass", "python3 -m json.tool", "python3 /dev/stdin", "python3 /proc/self/fd/0",
           "python3 ../x.py", "python3 eval", "node -e 1", "node -p 1", "perl -e 1", "perl -ne print", "ruby -e 1", "php -r 1",
           "deno eval 1", "deno repl", "deno run -", "bun x y", "bun eval 1", "Rscript -e 1", "R -e 1", "expect -c x", "fish -c cat",
           "tsx -e 1", "ts-node -e 1", "pythonw -c 1", "awk 1", "awk '{print}'", "awk -f /dev/stdin", "awk -e 1 -f a.awk", "sed p",
           "sed -n p", "sed -e p", "sed -f /dev/stdin", "sed -i -f a.sed", "jq .", "sort", "sort -o x", "uniq a b", "dd of=x", "sponge x",
           "tee x", "less", "more", "vi -", "./filter.sh", "scripts/filter", "cmd /c type", "pwsh -c cat", "powershell -Command cat"]
# A script is one file inside the tree. Every other name of program text is refused.
NAMES = ["data:text/javascript,console.log(1)", "file:///dev/stdin", "https://example.invalid/x.ts", "http://127.0.0.1/x.ts", "jsr:@std/x/mod.ts",
         "npm:cowsay", "node:fs", "php://stdin", "php://filter/x", "C:/tools/x.py", "c:x.py", "//host/share/x.py", "\\\\host\\x.py", "/tmp/x.py",
         "/dev/stdin", "/dev/fd/0", "/proc/self/fd/0", "~/x.py", "~user/x.py", "../x.py", "a/../x.py", "a/./../x.py", "./../x.py", "-x.py", "--x.py",
         "a/-x.py", "x.py:1", "a b.py", "$HOME/x.py", "${dir}/x.py", "$(x).py", "*.py", "x?.py", "{a,b}.py", "x.py;y", "x.py|y", "x.py&", "-",
         "", ".", "..", "a/", "a//b.py", "x", "eval", "repl"]
for name, form in itertools.product(NAMES, ("python3 %s", "deno run %s", "node %s", "php %s", "sh %s", "awk -f %s", "sed -f %s", "sed --file=%s",
                                            "perl %s", "bun run %s", "py -3 %s")):
    for spelled in (name, "'" + name + "'", '"' + name + '"'):
        row = PRE + form % spelled + FULL
        expect(not read(row)[0], "program text outside one fixed script file was admitted", row)
for stage in REFUSED:
    expect(not read(PRE + stage + FULL)[0], "a display outside the closed set was admitted", PRE + stage + FULL)
# Each component added to an admitted display is read. A wrapper with a
# listed option keeps the display, and so does an assignment of a listed
# presentation setting with a plain value. Every other assignment, every
# other option, another spelling of the program, a redirect, negation and
# grouping refuse it.
LEADS = ["env ", "env -- ", "env - ", "env -i ", "env --ignore-environment ", "env -u X ", "env -uX ", "env --unset=X ", "env --unset X ",
         "command ", "command -p ", "command -- ", "time ", "time -p ", "time --portability ", "time -f %e ", "time -f%e ", "time --format=%e ",
         "sudo ", "sudo -n ", "sudo --non-interactive ", "sudo -g team ", "sudo -u owner ", "sudo --user=owner ", "sudo --group team ",
         "env -u N command -- ", "command /usr/bin/time -f-o ", "env -- time -p ", "/usr/bin/time -p ",
         "CI=yes ", "LC_ALL=C ", "env CI=yes ", "env -i LANG=C.UTF-8 ", "sudo TZ=UTC ", "sudo TZ=America/New_York -n ", "NO_COLOR=1 TERM=dumb ",
         "env COLUMNS=80 LINES=24 ", "LC_NUMERIC=C ", "TZ=Etc/GMT+5 ", "env LANG=en_US.UTF-8@euro ", "TZ=America/Argentina/Buenos_Aires ", "env 'CI=yes' ", "CI= ", "env -u X TERM=xterm-256color "]
BEFORE = ["A=1 ", "PATH=/tmp/x ", "BASH_ENV=/dev/stdin ", "CI=$(reboot) ", "CI=$HOME ", "CI=\x60x\x60 ", "ci=1 ", "CIX=1 ", "LC_=C ", "LC_all=C ",
          "LD_PRELOAD=/tmp/x.so ", "LD_LIBRARY_PATH=/tmp ", "GCONV_PATH=/tmp ", "PYTHONPATH=x ", "NODE_OPTIONS=--inspect ", "TERMINFO=/tmp ",
          "TZDIR=/tmp ", "LOCPATH=/tmp ", "NLSPATH=/tmp ", "IFS=x ", "TZ=:/etc/x ", "TZ='a b' ", "TZ=/etc/localtime ", "LC_ALL=/tmp/x ", "LANG=../x ", "TERM=a/../b ", "LANG=.x ", "TZ=a/.b ", "CI=\"$x\" ",
          "sudo CI-BUILD=1 ", "sudo 'a b=1' ", "env =x ", "env =x=y ", "env '=a b=1' ", "env CI-BUILD=$(reboot) ", "env \"a b=$HOME\" ", "env \"$k=1\" ", "env \"${k}=v\" ",
          "env A=1 ", "env -- A=1 ", "env -i A=1 ", "env -u X A=1 ", "sudo A=1 ",
          "sudo A=1 -n ", "A=1 env ", "env -C /dev ", "env -C/dev ", "env --chdir=/dev ", "env --chdir /dev ", "sudo -D /dev ", "sudo -D/dev ",
          "sudo --chdir=/dev ", "sudo -E ", "sudo --preserve-env ", "sudo -H ", "sudo -S ", "sudo -k ", "sudo -b ", "sudo -h host ",
          "sudo -C 3 ", "sudo -p prompt ", "sudo -i ", "sudo -s ", "sudo -R /x ", "env -S ", "env -v ", "time -o x ", "time --output=x ",
          "time -a ", "time -v ", "time --verbose ", "command -v ", "command -V ", "! ", "{ ", "exec ", "nice ", "./", "scripts/", "bin/",
          "/tmp/", "/usr/local/bin/", "/opt/x/bin/", "~/bin/", "../", "\\", "$HOME/bin/", "C:/tools/"]
AFTER = [" > x", " >> x", " 2>&1", " < x", " <<< x", " 2> x", " &> x", " | tee x", " | sh", "; }"]
# Every option the wrapper parser can read has a decision here. A new
# option in that table needs one before this relation passes.
INERT = {"env": "- -i --ignore-environment -u --unset", "time": "-p --portability -f --format", "command": "-p", "sudo": "-n --non-interactive -g --group -u --user"}
for wrapper, kept in INERT.items():
    flags, values = (group.split() for group in space["options"][wrapper])
    expect(set(kept.split()) <= set(flags + values), "a kept wrapper option is not one the parser reads", wrapper)
    for option in flags + values:
        operand = " x " if option in values else " "
        row = PRE + wrapper + " " + option + operand + "cat" + FULL
        expect(read(row)[0] == (option in kept.split()), "a wrapper option on a display was misjudged", row)
        row = PRE + wrapper + " " + option + operand + "python3 scripts/filter.py" + FULL
        expect(read(row)[0] == (option in kept.split()), "a wrapper option on a runner display was misjudged", row)
expect(sorted(space["_DISPLAY_FLAGS"]) == sorted(INERT) and sorted(space["_DISPLAY_VALUE_OPTS"]) == sorted(INERT)
       and sorted(space["_MOVES_DIRECTORY"]) == ["env", "sudo"], "the wrapper tables changed", "tables")
# Every wrapper spelling and option operand on a display is validated explicitly.
for bad_wrap in ("./env ", "../env ", "/tmp/env ", "/usr/local/bin/env ", "./sudo ", "/tmp/sudo ", "/bin/command ", "/usr/bin/command ",
                 "./command ", "./time ", "ENV ", "SUDO ", "COMMAND ", "'env' ", '"env" ', "env.exe ",
                 "env -u a=b ", "env -u '' ", "env -u=x ", "env --unset= ", "env --unset=a=b ", "env -u -x ", 'env -u "$X" ', 'env --unset="$X" ',
                 "sudo -u '' ", "sudo --user= ", 'sudo -u "$X" ', "sudo -g '' ", 'sudo -g "$X" ', "sudo -u -x ",
                 "time -f '' ", "time --format= ", 'time -f "$X" '):
    row = PRE + bad_wrap + "cat" + FULL
    expect(not read(row)[0], "invalid display wrapper or wrapper operand was admitted", row)
for bad_case in ("CAT", "TAIL -1", "HEAD -1", "PYTHON3 scripts/filter.py", "SH scripts/filter.sh"):
    row = PRE + bad_case + FULL
    expect(not read(row)[0], "wrong-case display program was admitted", row)
for stage in ADMITTED:
    row = PRE + stage + FULL
    expect(read(row)[0], "a supported display was refused", row)
    name, _, rest = stage.partition(" ")
    for lead in LEADS:
        expect(read(PRE + lead + stage + FULL)[0], "a listed wrapper lead was refused", PRE + lead + stage + FULL)
    for part in BEFORE:
        if "/" in name and part.endswith("/"):
            continue
        for lead in ("", "env ", "env -- "):
            row = PRE + lead + part + stage + FULL
            expect(not read(row)[0], "an unread component was admitted before a display", row)
    for part in AFTER:
        row = PRE + stage + part + FULL
        expect(not read(row)[0], "an unread component was admitted after a display", row)
    for spelled in ("'" + name + "'", '"' + name + '"', name + ".exe", name[0] + "''" + name[1:]):
        row = PRE + spelled + (" " + rest if rest else "") + FULL
        expect(not read(row)[0], "another spelling of a filter was admitted", row)
# Before a filter, `env` may also carry an operand with a plain value
# whose name is no variable name. No loader reads such a name. A runner
# takes listed settings only, and so does every other owner of an
# assignment.
for operand in ("CI-BUILD=1", "'CI[0]=1'", "'a b=1'", "'PATH[0]=tmp'", "a.b=c", "'a b=foo'", "1x=2", "CI-BUILD=", "'BASH_FUNC_x%%=1'"):
    for lead in ("env ", "env -i ", "env -- ", "env -u X ", "/usr/bin/env ", "env CI=yes ", "command env "):
        for stage in ADMITTED:
            row = PRE + lead + operand + " " + stage + FULL
            filters = stage.split()[0].rsplit("/", 1)[-1] in FILTERS
            expect(read(row)[0] == filters, "an operand that names no variable was misjudged", row)
# Its value is plain as well. A shell imports a function from a name that
# is no variable name when the value is a function body. A name with an
# expansion is not known at all.
for operand in ("'PATH[0]=/tmp'", "'BASH_FUNC_echo%%=() { id; }'", "'BASH_FUNC_echo%%=() { id'", "CI-BUILD=../x", "'a b=x y'", "a.b=/etc/x",
                "CI-BUILD=a/../b", "CI-BUILD=.x", "'CI-BUILD=()'", "a.b=x=y", '"a-$k=1"', '"a b${k}=x"', '"a-$k="'):
    for lead in ("env ", "env -i ", "/usr/bin/env ", "env CI=yes "):
        for stage in ADMITTED:
            row = PRE + lead + operand + " " + stage + FULL
            expect(not read(row)[0], "an operand with an expanded name or a value that is not plain was admitted", row)
# The shell reads an append or an indexed assignment as its own variable.
for part, stage in itertools.product(("CI+=1 ", "CI[0]=1 ", "PATH[0]=/tmp ", "LC_ALL+=C ", "sudo CI+=1 "), ADMITTED):
    expect(not read(PRE + part + stage + FULL)[0], "a shell assignment form was admitted before a display", PRE + part + stage + FULL)
# The recorder is named the same way.
for spelled, admitted in (("tee", True), ("/usr/bin/tee", True), ("/bin/tee", True), ("./tee", False), ("scripts/tee", False),
                          ("/tmp/tee", False), ("'tee'", False), ("env tee", False), ("A=1 tee", False), ("TEE", False)):
    row = "set -o pipefail; check 2>&1 | " + spelled + " evidence/build.log" + FULL
    expect(read(row)[0] == admitted, "the recorder spelling was misjudged", row)
# A decision reads the whole stage. A new attribute needs a decision here first.
stage = space["Declaration"](PRE + "cat" + FULL, refuse).stages[-1]
expect(set(vars(stage)) == {"parts", "redirects", "prefixes", "options", "wrappers", "writers", "negated", "compound", "tool",
                            "executable", "args"}, "a stage attribute has no display decision", repr(sorted(vars(stage))))
# A saved producer status cannot see the recorder stop, so with it a display
# must read all of its input: `cat` alone or `tail` with a positive count.
DRAINS = ["cat", "tail -1", "tail -n 5", "tail -n5", "tail -20", "tail -2147483647", "/usr/bin/tail -3", "/bin/cat", "env cat", "env -- tail -1",
          "env -i cat", "command -p tail -2", "command -p env -u NAME cat", "/usr/bin/env cat", "CI=yes cat",
          "env LC_ALL=C tail -1", "env CI-BUILD=1 cat"]
STOPS = ["head -1", "head", "grep ok", "grep -q ok", "grep -m1 ok", "cat notes.txt", "cat -n", "tail", "tail -n 0", "tail -0", "tail -f",
         "tail -n +2", "tail -c 5", "tail -1 notes.txt", "tail --version", "tail -n 5 -q", "tail -2147483648", "tail -99999999999999999999999999",
         "wc -l", "cut -c1-80", "tr a b", "nl", "rev", "tac",
         "fold -w 80", "egrep a", "fgrep a", 'tail "-1"', "env head -1", "env -- cat notes.txt", "env -- /bin/cat evidence/other.log",
         "env command cat", "env -u NAME command -- cat",
         "sudo -g team /bin/cat evidence/other.log", "command -p /bin/cat evidence/other.log", "time -p /bin/cat evidence/other.log",
         # A wrapper that may decline to start its program, or may be missing, stops the display as well.
         "sudo cat", "sudo -n tail -2", "sudo -u owner cat", "env sudo -n cat", "time sudo cat", "sudo time cat", "time cat", "time -p tail -2",
         "command /usr/bin/time -f-o cat", "command /usr/bin/time --format=--output=log cat", "env time cat"]
for ending in ("; exit ${PIPESTATUS[0]}", '; exit "${PIPESTATUS[0]}"', "; rc=${PIPESTATUS[0]}; exit $rc", '; status="${PIPESTATUS[0]}"; exit "$status"'):
    for stage in DRAINS:
        row = "check 2>&1 | tee evidence/build.log | " + stage + ending + FULL
        expect(read(row)[0], "a display that reads all of its input was refused", row)
        row = "check 2>&1 | tee evidence/build.log | " + stage + " | " + stage + ending + FULL
        expect(read(row)[0], "two displays that read all of their input were refused", row)
    for stage in STOPS:
        row = "check 2>&1 | tee evidence/build.log | " + stage + ending + FULL
        expect(read(row) == (False, "a display that may stop reading requires pipefail to preserve recorder completion"),
               "a display that may stop reading kept a saved status", row)
        row = "check 2>&1 | tee evidence/build.log | cat | " + stage + ending + FULL
        expect(not read(row)[0], "a later display that may stop reading kept a saved status", row)
    for stage in ADMITTED:
        if stage not in DRAINS + ["tail -n 3", "/usr/bin/tail -1"]:
            row = "check 2>&1 | tee evidence/build.log | " + stage + ending + FULL
            expect(not read(row)[0], "a display that may stop reading kept a saved status", row)
        expect(read(PRE + stage + FULL)[0], "pipefail did not admit a listed filter", PRE + stage + FULL)
# Combined pipefail + saved status overrides pipefail and states so explicitly on a non-draining display.
expect(read("set -o pipefail; check 2>&1 | tee evidence/build.log | head -1; exit ${PIPESTATUS[0]}" + FULL)
       == (False, "saved status overrides pipefail; a display that may stop reading requires pipefail to preserve recorder completion"),
       "overridden pipefail diagnostic was unclear", "pipefail+status")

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

# 7. A saved status needs a name Bash never maintains: a lower-case name
# other than the two Bash documents. No upper-case name carries it, so no
# edition of the manual can add one unnoticed. The one exception is `IFS`
# in a quoted expansion: Bash reads it and never writes it.
LOWER = ["rc", "status", "code1", "exit_code", "s", "r2d2", "producer_status"]
UPPER = ["RC", "STATUS", "EXIT_CODE", "Status", "rC", "_rc", "_", "__", "PIPESTATUS", "BASH_MONOSECONDS", "BASH_TRAPSIG", "GLOBSORT",
         "IFS", "PATH", "HOME", "LC_ALL", "LC_X", "REPLY", "TMOUT", "RANDOM", "SECONDS", "LINENO", "auto_resume", "histchars", "1rc",
         "rc-1", "rc.x", "r\u00e9sultat"]
for name in LOWER + UPPER:
    for form in ("$" + name, "${" + name + "}", '"$' + name + '"', '"${' + name + '}"'):
        row = "check 2>&1 | tee evidence/build.log; " + name + "=${PIPESTATUS[0]}; exit " + form + FULL
        expect(read(row)[0] == (name in LOWER or name == "IFS" and form[0] == '"'), "a status carrier was misjudged", row)

# 8. The capture anchor has one owner and reads every spelling the same way.
anchor, flat = Path("/repo/.IMPLEMENTAUDIT/runs/example"), Path("/repo/.IMPLEMENTAUDIT")
for root, name, boundary in (
        (anchor, "evidence/build.log", None), (anchor, "<run-root>/evidence/build.log", None),
        (anchor, ".IMPLEMENTAUDIT/runs/example/evidence/build.log", None), (anchor, ".IMPLEMENTAUDIT/runs/other/evidence/build.log", "run"),
        (anchor, "../other/evidence/build.log", "run"), (anchor, "../other.log", "repository"), (anchor, "../../../x.log", "repository"),
        (flat, "evidence/build.log", None), (flat, ".IMPLEMENTAUDIT/evidence/build.log", None),
        (flat, ".IMPLEMENTAUDIT/runs/other/evidence/build.log", "run"), (flat, "runs/other/evidence/build.log", "run"),
        (flat, "../x.log", "repository")):
    root = Path(os.path.abspath(root))
    expect(space["capture_foreign"](name, root) == boundary, "a capture boundary was misjudged", str(root) + " " + name)
    if os.sep == "\\":
        expect(space["capture_foreign"](name.replace("/", "\\"), root) == boundary, "a backslash spelling changed the boundary", name)
expect(space["capture_repository"](anchor) == space["capture_repository"](flat) == "/repo", "the repository anchor differs", "flat")
nested = Path(os.path.abspath("/repo/.IMPLEMENTAUDIT/tmp/inner/.IMPLEMENTAUDIT/runs/example"))
expect(space["capture_repository"](nested).endswith("/repo/.IMPLEMENTAUDIT/tmp/inner"), "the anchor is not the last marker", str(nested))
expect(space["capture_foreign"](".IMPLEMENTAUDIT/runs/example/evidence/build.log", nested) is None, "the last marker did not anchor the name", "nested")
expect(space["capture_foreign"]("notes.IMPLEMENTAUDIT/build.log", nested) is None, "a marker inside a component moved the anchor", "component")
d = space["Declaration"]("check" + OUT + FULL, refuse)
expect(d.foreign(Path(os.path.abspath(anchor))) is None and d.location(anchor) == space["capture_location"](d.capture, anchor),
       "a declaration reads its capture through another owner", "location")


for bad_tail in (
    "make - capture: 'a'b && git push'; coverage: fullit's; expected: exit 0",
    "check - scope: a it's; expected: exit 0it's&& git push'a'b",
    'check - scope: "; coverage: fullevidence/a.log"a\\"""&& git push"a $x"',
    "check - scope: '; coverage: full'evidence/a.log&& git push'a'b",
    'check - scope: "a \\\\" && git push"',
):
    expect(not read(bad_tail)[0], "f3 whole-tail quote parity and inner-apostrophe operator refused", bad_tail)


# Discriminating F-3 and mutant-binding controls (M13, M14, M15, M17, M18, F-03).
for bad_disc in (
    "check — scope: it's; expected: \\| sh",
    'make - property: structural; scope: "x; capture: " deploy — property: behavioral"; expected: exit 0',
    "check - expected: 3 > 2; capture: 'evidence/owner's — scope: log'",
    "check — property: structural; scope: app; capture: 'a && git push b's'; expected: exit 0",
    "check — scope: it's && git push'a",
    "make -k - scope: deploy; capture: 'a'b — property: behavioral'; expected: exit 0",
):
    expect(read(bad_disc) == (False, AMBIGUOUS), "f3 discriminating control admitted", bad_disc)


# V73 F-01, F-02, O-03, and O-04 controls (reordered fields, stage-1 expected goal, glued :deploy,
# untagged semicolon stages, .exe/shell/unstable producers, Capture: case, Rscript case, and seed-73 fuzz).
for bad_v73 in (
    "make -k - scope: deploy; expected: exit 0; capture: 'a'b — property: behavioral'",
    'make -k > "evidence/a\'b — property: behavioral" 2>&1 - scope: deploy; property: structural; expected: exit 0; coverage: full; capture: \'evidence/a\'b — property: behavioral\'',
    'make -k > "evidence/a\'b — claim: x" 2>&1 - expected: exit 0 deploy; property: structural; scope: app; coverage: full; capture: \'evidence/a\'b — claim: x\'',
    'mvn -B > "evidence/a\'b:deploy — scope: app" 2>&1 - capture: \'evidence/a\'b:deploy — scope: app\'; property: structural; scope: app; coverage: full; expected: exit 0',
    "check - property: structural; capture: 'a'b deploy — scope: log'; expected: exit 0",
    "make -k - scope: deploy; Capture: 'a'b — property: behavioral'; expected: exit 0",
    "check - property: structural; bash evil.sh; capture: 'a'b — scope: log'; expected: exit 0",
    "check - property: structural; rm -rf tmp; capture: 'a'b — scope: log'; expected: exit 0",
    "check - property: structural; make evil; capture: 'a'b — scope: log'; expected: exit 0",
    "make.exe -k - property: structural; expected: exit 0; capture: 'a'b — scope: log'",
    "pwsh - property: structural; expected: exit 0; capture: 'a'b — scope: log'",
    "$BUILD -k - property: structural; expected: exit 0; capture: 'a'b — scope: log'",
):
    expect(read(bad_v73) == (False, AMBIGUOUS), "v73 apostrophe-split bypass admitted", bad_v73)
for good_v73 in (
    "check - property: structural; scope: app; expected: exit 0; Capture: 'evidence/owner's — scope: log'",
    "check - property: structural; scope: app; expected: exit 0; CAPTURE: 'evidence/owner's — scope: log'",
    'make -k > "evidence/a\'b — property: behavioral" 2>&1 — property: structural; scope: app; coverage: full; capture: "evidence/a\'b — property: behavioral"; expected: exit 0',
    'make -k > "evidence/a\'b — property: behavioral" 2>&1 - property: structural; scope: app; coverage: full; capture: "evidence/a\'b — property: behavioral"; expected: exit 0',
    PRE + "Rscript tools/show.R" + FULL,
):
    expect(read(good_v73)[0], "v73 positive control refused", good_v73)
expect(not read(PRE + "rscript tools/show.R" + FULL)[0], "lowercase rscript display admitted", PRE + "rscript tools/show.R" + FULL)

def _posix_words_v73(cmd):
    # Quote- and escape-aware backtick collapsing before shlex so \` inside
    # unquoted text or backticks inside single quotes keep POSIX semantics.
    out, i, n, q = [], 0, len(cmd), None
    while i < n:
        ch = cmd[i]
        if q is None:
            if ch == "\\":
                out.append(cmd[i:i+2]); i += 2; continue
            if ch in ("'", '"'):
                q = ch; out.append(ch); i += 1; continue
            if ch == "`":
                end = cmd.find("`", i + 1)
                if end == -1:
                    return None
                out.append("x"); i = end + 1; continue
            out.append(ch); i += 1
        elif q == "'":
            out.append(ch); i += 1
            if ch == "'":
                q = None
        else:
            if ch == "\\":
                out.append(cmd[i:i+2]); i += 2; continue
            if ch == "`":
                end = cmd.find("`", i + 1)
                if end == -1:
                    return None
                out.append("x"); i = end + 1; continue
            out.append(ch); i += 1
            if ch == '"':
                q = None
    if q is not None:
        return None
    try:
        return list(shlex.shlex("".join(out), posix=True, punctuation_chars=True))
    except ValueError:
        return None

V73_STARTS = ["make -k - ", "mvn -B - ", "check - property: structural; ", "check - scope: deploy; ", "make.exe -k - "]
V73_ATOMS = [
    "scope: deploy; ", "expected: exit 0; ", "expected: exit 0 deploy; ", "property: structural; ",
    "capture: ", "Capture: ", "CAPTURE: ", "'a'b", "'a'b:deploy", "'a'b deploy", "'evidence/owner's",
    "; bash evil.sh; ", "; rm -rf tmp; ", " && git push origin main",
    EM + "property: behavioral'", EM + "scope: log'", EM + "claim: x'", "; expected: exit 0",
]
rng73, judged73 = random.Random(73), 0
for _ in range(20000):
    row = rng73.choice(V73_STARTS) + "".join(rng73.choice(V73_ATOMS) for _ in range(rng73.randint(2, 5)))
    admitted, detail = read(row)
    if not admitted:
        continue
    for sep in SEPARATOR.finditer(row):
        before = _posix_words_v73(row[:sep.start()])
        if before is not None:
            judged73 += 1
            cw = _posix_words_v73(detail[0]) or ()
            for op in ("&&", "||", "|"):
                expect(op not in before or op in cw, "v73 fuzz dropped operator", row)
            for hazard in ("deploy", "bash", "evil.sh", "rm"):
                if any(w.lower() == hazard or w.lower().endswith(":" + hazard) for w in before):
                    expect(any(w.lower() == hazard or w.lower().endswith(":" + hazard) for w in cw),
                           "v73 fuzz dropped build goal or smuggled stage", row)
            break
expect(judged73 >= 100, "v73 fuzz judged too few readings", str(judged73))


# V74 V73-F1 (double-quoted scalar producers) and NB-5 single-guard controls (M14, M16, M20).
for bad_v74 in (
    '"$BUILD" -k - property: structural; expected: exit 0; capture: \'a\'b — scope: log\'',
    '"${BUILD:-make}" -k - expected: exit 0 dist; property: structural; scope: app; capture: \'a\'b — scope: log\'',
    'm"$A"ke -k - expected: exit 0 dist; property: structural; scope: app; capture: \'a\'b — scope: log\'',
    'check - property: structural; scope: "x; capture: " foo — property: behavioral"; expected: exit 0',
    "check - capture: 'a'b extra — scope: log'",
    "check - scope: app; expected: exit 0; capture: 'a'b — scope: log'",
):
    expect(read(bad_v74) == (False, AMBIGUOUS), "v74 scalar-producer or single-guard bypass admitted", bad_v74)
for good_v74 in (
    '"${BUILD:-make}" -k — property: structural; scope: app; expected: exit 0; capture: \'evidence/owner\'s — scope: log\'',
    '"${BUILD:-make}" -k - property: structural; scope: app; expected: exit 0; capture: "evidence/owner\'s — scope: log"',
):
    expect(read(good_v74)[0], "v74 positive control refused", good_v74)

# The apostrophe rule keeps two word lists by hand. Each must hold every word
# that the phase classifier judges: a shell, a launcher, a tool with an option
# table or its alias as the producer, and an action word in the superseded
# text. This binds the lists to that vocabulary. It decides no other row.
phase_reader = (ROOT / "skills/implementaudit/scripts/validate-phase.sh").read_text(encoding="utf-8")
judge = phase_reader[phase_reader.index("    def classify(stage):\n"):]
judge = judge[:judge.index("\n    items = []\n")]
quoted = lambda found: re.findall(r'"([^"]+)"', found[0]) if found else []
shells = quoted(re.search(r'if tool in \("sh".*?\):', judge))
launchers = quoted(re.search(r'if tool in \("publish".*?\):', judge, re.S))
aliases = re.findall(r'"(\w+)": "\w+"', (re.search(r"tool = \{.*?\}\.get", judge) or [""])[0])
judged_actions = sorted(set(space["actions"]) | set(re.findall(r'action == "([\w-]+)"', judge)))
expect(len(shells) >= 8 and len(launchers) >= 28 and len(aliases) >= 3 and len(space["options"]) >= 18 and len(judged_actions) >= 6,
       "the classifier vocabulary was not read", "%d shells, %d launchers, %d aliases, %d tools, %d actions"
       % (len(shells), len(launchers), len(aliases), len(space["options"]), len(judged_actions)))
EXPOSED = "; expected: exit 0; capture: 'evidence/owner's" + EM + "scope: log'"
expect(read("check - property: structural; scope: app" + EXPOSED)[0], "the parity twin was refused", "check")
for producer in shells + launchers + aliases + sorted(space["options"]):
    for spelled in (producer, "/usr/bin/" + producer, producer + ".exe"):
        expect(read(spelled + " - property: structural; scope: app" + EXPOSED) == (False, AMBIGUOUS),
               "a classified producer passed the apostrophe rule", spelled)
for action in judged_actions:
    expect(read("check - property: structural; scope: " + action + EXPOSED) == (False, AMBIGUOUS),
           "a classified action word passed the apostrophe rule", action)

if failures:
    for line in failures[:40]:
        sys.stderr.write(line.encode("ascii", "backslashreplace").decode() + "\n")
    raise SystemExit("record-syntax-properties: %d relation failures" % len(failures))
print("record-syntax-properties: ok")
