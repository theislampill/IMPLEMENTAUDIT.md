#!/usr/bin/env python3
"""Run the canonical verify-package registry in parts, then join them exactly.

scripts/verify-package.sh stays the only registry. This program never lists a
test: it maps the registry's bytes with the existing verifier compiler, gives
each part a subset of those nodes in registry order, runs that subset through
the existing stream runner, and accepts the whole only when the parts together
executed every node exactly once for the same source, registry and attempt.

  plan  [--parts N]                 print the allocation and the job matrix
  run   --part I --parts N --out D  run one part, leaving D/receipt-I.json
  join  --parts N --receipts D      accept or refuse the complete population

A joined result means that every registered command has one zero-exit record,
in one of the parts, and that the files matched the commit exactly when each
part began and ended. The prelude and the final diff check run in every part.
It does not show a change that was undone in between, or that nothing inside a
command was skipped. It does not replace the serial run: the registry graph
makes no claim that commands are independent.

Measured durations in .github/verify-package-durations.json only balance the
parts. A missing, stale or foreign duration cannot add, drop or repeat a node.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time

# Loading the compiler must not leave a cached file inside the package.
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = "scripts/verify-package.sh"
COMPILER = "skills/implementaudit/scripts/compile-work-graph.py"
RUNNER = "scripts/run-work-graph-verifier.sh"
DURATIONS = ".github/verify-package-durations.json"
SCHEMA = "implementaudit.verify-package-part.v1"
DEFAULT_SECONDS = 30
MAXIMUM_PARTS = 20
RECEIPT_FIELDS = {"schema", "commit", "tree", "registry_sha256", "graph_digest", "run", "parts",
                  "part", "allocated", "trace", "exit", "elapsed_seconds"}
RUN_VARIABLES = ("GITHUB_REPOSITORY", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT")


class Refusal(Exception):
    pass


def require(condition, message):
    if not condition:
        raise Refusal(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def compiler(root):
    spec = importlib.util.spec_from_file_location("partition_compiler", root / COMPILER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def mapped(root):
    """The registry graph, checked against the tests actually on disk."""
    raw = (root / REGISTRY).read_bytes()
    tests = sorted(p.relative_to(root).as_posix() for p in (root / "tests").glob("*.test.sh"))
    owner = compiler(root)
    try:
        graph = owner.compile_verifier_graph_v1(raw, tests, {"scope": "partitioned-registry"})
        owner.verifier_command_stream_v1(graph, raw)
    except owner.WorkGraphError as error:
        raise Refusal(str(error)) from error
    return raw, graph


def commands(graph):
    """Nodes that exactly one part must execute."""
    return [node["id"] for node in graph["nodes"] if node["kind"] in ("TEST", "CHECK")]


def durations(root):
    try:
        value = json.loads((root / DURATIONS).read_bytes())["seconds"]
        return {k: float(v) for k, v in value.items() if type(v) in (int, float) and 0 <= v < 86400}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def allocate(graph, parts, seconds):
    """Longest first onto the least loaded part; ties resolve by position."""
    ids = commands(graph)
    require(type(parts) is int and 1 <= parts <= min(MAXIMUM_PARTS, len(ids)), "unsupported part count")
    position = {name: index for index, name in enumerate(ids)}
    load, chosen = [0.0] * parts, [[] for _ in range(parts)]
    for name in sorted(ids, key=lambda n: (-seconds.get(n, DEFAULT_SECONDS), position[n])):
        target = min(range(parts), key=lambda i: (load[i], len(chosen[i]), i))
        load[target] += seconds.get(name, DEFAULT_SECONDS)
        chosen[target].append(name)
    for part in chosen:
        part.sort(key=position.__getitem__)
    require(sorted(sum(chosen, [])) == sorted(ids) and all(chosen), "allocation lost or repeated a node")
    return chosen, load


def useful_parts(graph, seconds):
    """Fewest parts after which the longest single command decides the time."""
    longest = max(seconds.get(name, DEFAULT_SECONDS) for name in commands(graph))
    limit = min(MAXIMUM_PARTS, len(commands(graph)))
    for parts in range(1, limit + 1):
        if max(allocate(graph, parts, seconds)[1]) <= longest * 1.05:
            return parts
    return limit


def identity(root):
    def git(*arguments):
        return subprocess.check_output(["git", "-C", str(root), *arguments], text=True).strip()
    return dict(commit=git("rev-parse", "HEAD"), tree=git("rev-parse", "HEAD^{tree}"),
                run={name: os.environ.get(name, "") for name in RUN_VARIABLES})


def require_source(root, commit, when):
    """The files on disk and the index are exactly this commit's files.

    Bytes are hashed as they stand, because Git's own comparison forgives line
    endings. A fresh index lists new files, so no index flag can hide one.
    Ignored build output is not source.
    """
    def git(*arguments, **options):
        return subprocess.check_output(["git", "-C", str(root), *arguments], **options).decode("utf-8", "surrogateescape")

    def rows(text):
        return dict(reversed(row.split("\t", 1)) for row in text.split("\0") if row)
    tracked = {name: tuple(entry.split()[::2]) for name, entry in rows(git("ls-tree", "-r", "-z", commit)).items()}
    staged = [row.split("\t", 1) for row in git("ls-files", "--stage", "-z").split("\0") if row]
    changed = []
    if sorted((name, *entry.split()) for entry, name in staged) != sorted((n, m, o, "0") for n, (m, o) in tracked.items()):
        changed.append("the index")
    for name, (mode, expected) in tracked.items():
        path = root / os.fsdecode(name.encode("utf-8", "surrogateescape"))
        try:
            status = path.lstat()
            if stat.S_ISLNK(status.st_mode):
                actual, data = "120000", os.fsencode(os.readlink(path))
            elif stat.S_ISREG(status.st_mode):
                actual, data = "100755" if status.st_mode & stat.S_IXUSR else "100644", path.read_bytes()
            else:
                changed.append(name)
                continue
        except OSError:
            changed.append(name)
            continue
        algorithm = hashlib.sha1 if len(expected) == 40 else hashlib.sha256
        if actual != mode or algorithm(b"blob %d\0" % len(data) + data).hexdigest() != expected:
            changed.append(name)
    with tempfile.TemporaryDirectory(prefix="verify-package-index-") as held:
        environment = dict(os.environ, GIT_INDEX_FILE=str(Path(held) / "index"))
        git("read-tree", commit, env=environment)
        changed += git("ls-files", "--others", "--exclude-standard", "-z", env=environment).split("\0")[:-1]
    require(not changed, "source differs from the commit %s: %s" % (when, "; ".join(changed[:5])))


def strict_json(data):
    """JSON in which a repeated key or a number that is not finite refuses."""
    def single(pairs):
        value = dict(pairs)
        if len(value) != len(pairs):
            raise ValueError("repeated key")
        return value

    def finite(text):
        value = float(text)
        if not math.isfinite(value):
            raise ValueError("number is not finite")
        return value
    return json.loads(data, object_pairs_hook=single, parse_float=finite, parse_constant=finite)


def part_stream(graph, allocated, part, parts):
    """PRELUDE, the allocated nodes, the diff check, and a marker for a part.

    The canonical success line belongs to the complete registry, so a part
    must never print it.
    """
    wanted = set(allocated)
    frames = []
    for node in graph["nodes"]:
        source = node["source"]
        if node["kind"] == "TERMINAL":
            source = "printf 'verify-package part %d/%d: ok\\n'\n" % (part + 1, parts)
        elif node["kind"] in ("TEST", "CHECK") and node["id"] not in wanted:
            continue
        frames.append((node["id"], source))
    return frames, b"".join(i.encode() + b"\0" + s.encode() + b"\0" for i, s in frames)


def run_part(root, part, parts, output):
    before = identity(root)
    require_source(root, before["commit"], "before the part ran")
    raw, graph = mapped(root)
    require(0 <= part < parts, "unknown part")
    allocated = allocate(graph, parts, durations(root))[0][part]
    frames, stream = part_stream(graph, allocated, part, parts)
    output.mkdir(parents=True, exist_ok=True)
    receipt = output / ("receipt-%d.json" % part)
    require(not receipt.exists(), "a receipt for this part already exists")
    with tempfile.TemporaryDirectory(prefix="verify-package-part-") as held:
        stream_path, trace_path = Path(held) / "stream.bin", Path(held) / "trace.tsv"
        stream_path.write_bytes(stream)
        started = time.monotonic()
        status = subprocess.run(["bash", RUNNER, str(stream_path), str(trace_path), str(len(frames)),
                                 digest(stream)], cwd=root).returncode
        elapsed = time.monotonic() - started
        trace = trace_path.read_text().splitlines() if trace_path.exists() else []
    if status == 0:
        require(identity(root) == before and (root / REGISTRY).read_bytes() == raw,
                "source identity changed while the part ran")
        require_source(root, before["commit"], "after the part ran")
    receipt.write_text(json.dumps(dict(
        before, schema=SCHEMA, registry_sha256=digest(raw), graph_digest=graph["digest"], parts=parts,
        part=part, allocated=allocated, trace=trace, exit=status, elapsed_seconds=round(elapsed, 1)),
        indent=1, sort_keys=True) + "\n")
    return status


def join(root, parts, receipts, needed):
    """Return the total serial seconds, or refuse.

    The caller hands over every needed job result: a cancelled, skipped or
    failed part refuses even when a receipt from it is present.
    """
    require(needed == "success", "a part did not finish successfully: " + repr(needed))
    raw, graph = mapped(root)
    allocation = allocate(graph, parts, durations(root))[0]
    here = identity(root)
    # Every delivery stays in the folder of its own artifact. Merging them first
    # would let one file silently replace another of the same name.
    sources = {part: receipts / ("receipt-%s-%d" % (here["run"]["GITHUB_RUN_ATTEMPT"], part)) for part in range(parts)}
    require(sorted(p.name for p in receipts.iterdir()) == sorted(p.name for p in sources.values()),
            "missing or foreign part delivery")
    for part, source in sources.items():
        require(stat.S_ISDIR(source.lstat().st_mode) and [p.name for p in source.iterdir()] == ["receipt-%d.json" % part],
                "delivery %d does not hold exactly its own receipt" % part)
        status = (source / ("receipt-%d.json" % part)).lstat()
        require(stat.S_ISREG(status.st_mode) and status.st_nlink == 1, "receipt %d is a link or not a file" % part)
    executed, total = [], 0.0
    for part in range(parts):
        try:
            value = strict_json((sources[part] / ("receipt-%d.json" % part)).read_bytes())
        except ValueError as error:
            raise Refusal("unreadable receipt for part %d" % part) from error
        require(isinstance(value, dict) and set(value) == RECEIPT_FIELDS, "malformed receipt for part %d" % part)
        expected = dict(here, schema=SCHEMA, registry_sha256=digest(raw), graph_digest=graph["digest"],
                        parts=parts, part=part, allocated=allocation[part])
        for field, wanted in expected.items():
            require(value[field] == wanted and type(value[field]) is type(wanted),
                    "part %d has a different %s" % (part, field))
        require(type(value["exit"]) is int and value["exit"] == 0, "part %d did not pass" % part)
        frames = part_stream(graph, allocation[part], part, parts)[0]
        lines = [name + "\t" + state for name, _ in frames for state in ("START", "PASS")]
        require(value["trace"] == lines, "part %d has an incomplete, repeated or reordered trace" % part)
        require(type(value["elapsed_seconds"]) in (int, float) and value["elapsed_seconds"] >= 0,
                "part %d has no elapsed time" % part)
        executed += [line[:-5] for line in value["trace"]
                     if line.endswith("\tPASS") and line.startswith("COMMAND:")]
        total += value["elapsed_seconds"]
    require(len(executed) == len(set(executed)) and set(executed) == set(commands(graph)),
            "the parts did not execute every registered command exactly once")
    status = subprocess.run(["git", "diff", "--check"], cwd=root).returncode
    require(status == 0, "final diff check failed")
    return len(executed), total


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    actions = parser.add_subparsers(dest="action", required=True)
    plan = actions.add_parser("plan")
    plan.add_argument("--parts", type=int)
    run = actions.add_parser("run")
    run.add_argument("--part", type=int, required=True)
    run.add_argument("--parts", type=int, required=True)
    run.add_argument("--out", type=Path, required=True)
    joined = actions.add_parser("join")
    joined.add_argument("--parts", type=int, required=True)
    joined.add_argument("--receipts", type=Path, required=True)
    joined.add_argument("--needed", required=True)
    options = parser.parse_args(argv)
    root = options.repo_root.resolve()
    try:
        if options.action == "run":
            return run_part(root, options.part, options.parts, options.out.resolve())
        if options.action == "join":
            count, total = join(root, options.parts, options.receipts.resolve(), options.needed)
            print("verify-package: ok (%d commands in %d parts; %.1f minutes of serial work)"
                  % (count, options.parts, total / 60))
            return 0
        graph = mapped(root)[1]
        seconds = durations(root)
        parts = useful_parts(graph, seconds) if options.parts is None else options.parts
        chosen, load = allocate(graph, parts, seconds)
        for index, names in enumerate(chosen):
            print("part %d: %.1f expected minutes, %d commands" % (index, load[index] / 60, len(names)),
                  file=sys.stderr)
        guessed = [name for name in commands(graph) if name not in seconds]
        if guessed:
            print("::warning::%d of %d commands have no measured time in %s and count as %d seconds: %s"
                  % (len(guessed), len(commands(graph)), DURATIONS, DEFAULT_SECONDS, ", ".join(guessed[:5])),
                  file=sys.stderr)
        print("parts=%d" % parts)
        print("matrix=" + json.dumps(list(range(parts))))
        return 0
    except (Refusal, OSError, subprocess.CalledProcessError) as error:
        print("partition-verify-package: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
